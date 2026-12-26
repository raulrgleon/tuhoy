import sys,os,json,html,datetime as dt,urllib.request as u,collections,subprocess as sp,xml.etree.ElementTree as ET,tempfile,fcntl
from zoneinfo import ZoneInfo
from pathlib import Path
base=Path(__file__).resolve().parent
os.chdir(base)
os.umask(0o077)
lock=open('build.lock','a')
fcntl.flock(lock,fcntl.LOCK_EX)
root=Path.home()/'tuhoy'
sys.path.insert(0,str(root/'scripts'))
import writer,daily_edition as d
def save(path,text):
 with tempfile.NamedTemporaryFile('w',dir=base,delete=False) as f:f.write(text)
 os.replace(f.name,path)
def read(path):return json.loads(Path(path).read_text())
E=lambda s:html.escape(str(s))
tz=ZoneInfo('America/Chicago')
now=dt.datetime.now(tz);start=(now-dt.timedelta(days=29)).replace(hour=0,minute=0,second=0,microsecond=0)
raw=sys.stdin.read() if '--receive' in sys.argv else ''
cf=json.loads(raw) if raw else read('traffic.json')
days=cf['days'];assert len(days)==30
env=writer.load_env()
g=d.Ghost(env['GHOST_URL'],env['GHOST_ADMIN_API_KEY'])
members=g.get('/members/?limit=all')[1]['members']
sub=[m for m in members if m['subscribed']]
added=sum(dt.datetime.fromisoformat(m['created_at'])>=start for m in sub)
def meta(k,fields):
 try:
  url='https://graph.facebook.com/v23.0/'+env[k]+fields
  return json.load(u.urlopen(u.Request(url,headers={'Authorization':'Bearer '+env['FB_PAGE_TOKEN']}),timeout=10))
 except Exception:return {}
fb=meta('FB_PAGE_ID','?fields=followers_count');ig=meta('IG_USER_ID','?fields=followers_count,media_count')
media=meta('IG_USER_ID','/media?fields=like_count,comments_count,timestamp&limit=100').get('data',[])
def popular(k):
 c=collections.Counter()
 for x in days:c.update(x[k])
 return c
def dateof(v):
 t=v.get('fecha') or v.get('created_at') or ''
 if len(t)>10:
  t=dt.datetime.fromisoformat(t).astimezone(tz).date().isoformat()
 return start.date().isoformat()<=t[:10]<=now.date().isoformat()
channels=popular('channel')
nets=[]
for n,f in [('Facebook','fb_queue'),('Instagram','ig_queue'),('X','x_queue'),('Threads','buffer-threads'),('YouTube','buffer-youtube'),('TikTok','buffer_tiktok'),('WhatsApp','wa_queue')]:
 z=read(root/'data'/(f+'.json'))
 a=z.get('historial',list(z.get('items',{}).values()))
 a=[v for v in a if dateof(v)]
 if f.startswith('buffer'):a=[v for v in a if v['status']=='sent']
 label={'X':'en cola o historial','WhatsApp':'preparados por correo','Instagram':'con ID de publicación','Facebook':'con ID de publicación'}.get(n,'marcados como enviados')
 if n=='Facebook':a=[v for v in a if v.get('fb_id')]
 if n=='Instagram':a=[v for v in a if v.get('ig_id')]
 nets.append((n,channels[n],len(a),label,{'Facebook':fb,'Instagram':ig}.get(n,{}).get('followers_count','—')))
total=sum(x['visits'] for x in days)
last=sum(x['visits'] for x in days[-8:-1])
prev=sum(x['visits'] for x in days[-15:-8])
peak=max(1,max(x['visits'] for x in days))
def bars(key):
 labels={'US':'Estados Unidos','MX':'México','CA':'Canadá','AU':'Australia','CN':'China','mobile':'Móvil','desktop':'Ordenador','tablet':'Tableta'}
 return ''.join(f'<li><b>{E(labels.get(k,k))}</b><span>{v} · {v/max(total,1):.1%}</span><i style="width:{v*100/max(total,1):.2f}%"></i></li>' for k,v in popular(key).most_common(9))
def card(k,v,t):
 return f'<section><small>{E(k)}</small><strong>{E(v)}</strong>{E(t)}</section>'
doc=Path('layout.html').read_text()
def put(k,v):
 global doc
 doc=doc.replace('@@'+k+'@@',v)
put('date',E(now.strftime('%d/%m/%Y · %H:%M')))
put('cf',E(cf['at']))
put('cards',card('Visitas · 30 días',('≈ ' if any(x['sample'] for x in days) else '')+f'{total:,}'.replace(',','.'),days[0]['day']+' a '+days[-1]['day'])+card('Último día parcial',days[-1]['visits'],days[-1]['day'])+card('7 días completos',last,f'{prev} en los 7 anteriores')+card('Boletín activo',len(sub),f'{added} altas aún activas en 30 días'))
put('chart',''.join(f'<div title="{x["day"]} · {x["visits"]}"><span>{x["visits"]}</span><b style="height:{max(1,x["visits"]*125/peak):.1f}px"></b><small>{x["day"][-2:]}</small></div>' for x in days))
for k in ('country','channel','device'):put(k,bars(k))
put('nets',''.join('<tr>'+''.join(f'<td>{E(x)}</td>' for x in row)+'</tr>' for row in nets))
put('ig',f'Últimas {len(media)} publicaciones de Instagram · {sum(m.get("like_count",0) for m in media)} me gusta y {sum(m.get("comments_count",0) for m in media)} comentarios visibles.' if media else 'Interacciones de Instagram sin datos.')
parts=[]
for path,v in popular('path').most_common(6):
 if not __import__('re').fullmatch('/[a-z0-9-]{12,}/',path):continue
 parts.append(f'<li><a href="https://tuhoy.com{E(path)}" rel="noreferrer">{E(path.strip("/").replace("-"," ").capitalize())}</a> <b>{int(v)}</b></li>')
put('paths',''.join(parts))
try:
 def xml(p):return ET.fromstring(sp.check_output(['curl','-fsSL','--max-time','12','https://tuhoy.com/'+p]))
 news=xml('noticias-google/');posts=xml('sitemap-posts.xml')
 old=sum(now-dt.datetime.fromisoformat(r.text)>dt.timedelta(hours=48) for r in news.findall('.//{*}publication_date'))
 put('news',f'{len(posts)} artículos en el mapa general · {len(news)} noticias en el mapa de News · {old} con más de 48 horas.')
except Exception:put('news','No se pudieron consultar los mapas.')
try:
 from medicion import conversiones
 bloque=conversiones(cf,sub,now)
except Exception as exc:
 print('Conversiones no disponibles',type(exc).__name__,file=sys.stderr)
 bloque='<section>Conversiones no disponibles. Verificar la captura de Ghost.</section>'
doc=doc.replace('<section><h2>Visitas por día',bloque+'<section><h2>Visitas por día')
try:
 from salud import health
 if 'news' in globals():doc=doc.replace('</html>','<section>'+health(news)+'</section></html>')
except Exception as exc:print('Sin auditoría SEO',type(exc).__name__,file=sys.stderr)
try:
 from crecimiento import panel
 doc=panel(doc)
except Exception as exc:print('Sin lectura de Google',type(exc).__name__,file=sys.stderr)
assert '@@' not in doc
if raw:save('traffic.json',raw)
save('index.html',doc)
if now.weekday()==0:
 save('semana-'+now.strftime('%G-%V')+'.html',doc)
if '--print' in sys.argv:print(doc)
