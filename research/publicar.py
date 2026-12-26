from editor import *
from preparar import social_copy
def dispatch(mode,data):
 path=root/(str(now.date())+'-'+mode+'-auto.json')
 if not path.exists():return
 d=json.loads(path.read_text())
 if d.get('status')!='Preparado' or d['section']!=slots[mode]:return
 if now.hour!={'guia':9,'pulso':20,'cifras':15}[mode]:return
 env=writer.load_env()
 g=daily.Ghost(env['GHOST_URL'],env['GHOST_ADMIN_API_KEY'])
 def checkpoint(status,**kw):
  d.update(status=status,**kw);save(path,json.dumps(d,ensure_ascii=False))
 publish(g,d,data,checkpoint)
def publish(g,d,data,checkpoint,*,story=None,guard=None):
 a=d['article'];title=a['headline'];deck=a['deck'];slug=daily.seo_slug(title)
 row=d['redes'];section=d['section']
 if social_copy.review_row(dict(title=title,custom_excerpt=deck,plaintext=a['body']),row)[1]:return checkpoint('Retenido en redes')
 urls={x['url'] for x in d['sources'] if x.get('url')}
 if story and (guard is None or not guard()):return checkpoint('Sin permiso vigente')
 if not story and (not urls or not urls<={x['url'] for x in data['items'] if x['fresh']}):return checkpoint('Fuentes desactualizadas')
 code,r=g.get('/posts/?limit=100&order=published_at%20desc&fields=title,slug,html,published_at&formats=html')
 if code!=200 or not r.get('posts'):raise RuntimeError('Ghost')
 count=0
 for p in r['posts']:
  if p.get('published_at') and datetime.fromisoformat(p['published_at'].replace('Z','+00:00')).astimezone(now.tzinfo).date()==now.date():count+=1
  if p['slug']==slug or any(daily.similar(p['title'],t) for t in [title]+[x['title'] for x in d['sources'] if x.get('title')]) or any(u in html.unescape(p.get('html') or '') for u in urls):
   return checkpoint('Omitido por coincidencia en Ghost')
 if count>=15:return checkpoint('Límite diario')
 e=html.escape
 body=''.join('<p>'+e(p.strip())+'</p>' for p in a['body'].split('\n') if p.strip())
 if story:body+='<p><em>Testimonio anonimizado y publicado con autorización de la persona protagonista.</em></p>'
 else:body+='<h3>Fuentes</h3><ul>'+''.join(f"""<li><a href="{e(x['url'])}">{e(x['name'])}</a> · {e(x['date'])}</li>""" for x in d['sources'])+'</ul>'
 if not story:
  body=daily.context_links.enrich(g,title,deck,body)
  if section==slots['pulso']:body+='<p><a href="https://tuhoy.com/cuba/">Más noticias de Cuba</a></p>'
  elif section==slots['guia']:body+='<p><a href="https://tuhoy.com/tag/inmigracion/">Más noticias sobre inmigración</a></p>'
 tags=[section] if story else [section,'Cuba' if section==slots['pulso'] else 'Estados Unidos']
 if section==slots['guia']:tags.append('Inmigración')
 tags.append(daily.IA_TAG)
 img=daily.editorial_graphic(title)
 if not img:return checkpoint('Sin ilustración')
 blob,filename,mime,caption=img
 checkpoint('Preparando portada')
 image=g.upload_image(blob,slug+'.png',mime)
 if not image:raise RuntimeError('Imagen')
 post=dict(title=title,slug=slug,html=body,custom_excerpt=deck,meta_title=daily.seo_meta_title(title),meta_description=daily.smart_cut(deck,155),tags=[dict(name=t) for t in tags],feature_image=image,feature_image_caption=caption,feature_image_alt=title,status='published',visibility='public',featured=False)
 save(root/('redes-'+slug+'.json'),json.dumps(dict(title=title,deck=deck,row=row,permiso=story),ensure_ascii=False))
 if guard and not guard():return checkpoint('Sin permiso vigente')
 checkpoint('Envío iniciado. Comprobar Ghost antes de repetir',slug=slug,image=image)
 code,r=g.post_json('/posts/?source=html',dict(posts=[post]))
 if code not in (200,201) or r['posts'][0]['status']!='published':raise RuntimeError('Publicación')
 checkpoint('Publicado',url=r['posts'][0]['url'],ghost_id=r['posts'][0]['id'])
