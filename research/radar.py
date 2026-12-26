import re,json,html,gzip,os,sys,urllib.request as web,xml.etree.ElementTree as ET
from urllib.parse import urljoin,urlsplit
from pathlib import Path
from datetime import datetime,timezone,timedelta
from zoneinfo import ZoneInfo
from email.utils import parsedate_to_datetime
from concurrent.futures import ThreadPoolExecutor
now=datetime.now(ZoneInfo("America/Chicago"))
root=Path('state')
fr='https://www.federalregister.gov/api/v1/documents.json?conditions%5Bagencies%5D%5B%5D='
feeds={'USCIS':'https://www.uscis.gov/es/noticias/alertas',
'Registro Federal · IRS':fr+'internal-revenue-service&per_page=10&order=newest',
'Registro Federal · USDA':fr+'agriculture-department&per_page=10&order=newest',
'Censo':'https://www.census.gov/economic-indicators/indicator.xml',
'NOAA':'https://www.nhc.noaa.gov/index-at.xml',
'ONEI':'https://www.onei.gob.cu/estadisticas-por-tema/precios/publicaciones/',
'14ymedio':'https://www.14ymedio.com/rss/','CiberCuba':'https://www.cibercuba.com/rss.xml',
'ONU':'https://news.un.org/feed/subscribe/es/news/all/rss.xml',
'Banco Mundial':'https://api.worldbank.org/v2/country/CUB/indicator/SP.POP.TOTL?format=json&per_page=8'}
for key,name in zip(['cpi','empsit','realer'],['precios','empleo','salarios reales']):
 feeds['BLS · '+name]='https://www.bls.gov/feed/'+key+'.rss'
themes={'Electricidad':'apag[oó]n|el[eé]ctric|energ[eé]tic|termoel','Divisas':'divisa|d[oó]lar|euro\\b|cambiari|mercado informal','Ingresos':'pensi[oó]n|jubilad|salario','Transporte':'transporte|combustible|gasolina|guagua|gas[oó]leo','Alimentos':'alimento|comida|arroz|libreta|canasta|hambre|pan\\b','Precios':'precios|inflaci[oó]n|carest[ií]a'}
def clean(t):
 return ' '.join(re.sub('<[^>]*>',' ',html.unescape(t or '')).split())
def get(url):
 with web.urlopen(web.Request(url,headers={'User-Agent':'TuHoyBot/1.0 (+https://tuhoy.com/)'}),timeout=16) as r:
  b=r.read(3500000)
 return (gzip.decompress(b) if b.startswith(b'\x1f\x8b') else b).decode('utf-8-sig')
def parse(n,u,s):
 if n=='USCIS':
  for row in s.split('class="views-row')[1:]:
   m=re.search(r'<a href="([^"]+)".*?>(.*?)</a>.*?datetime="([^"]+)".*?field-body"><div[^>]*>(.*?)</div>',row,re.S)
   if m: yield m[1],m[2],m[3],m[4]
 elif n.startswith('Registro'):
  for a in json.loads(s)['results']:
   yield a['html_url'],a['title'],a['publication_date'],a['type']+' · '+(a['abstract'] or '')
 elif n=='ONEI':
  for url,d,t in re.findall(r'publication-item" href="([^"]+)">\s*<small>(.*?)</small>\s*<strong>(.*?)</strong>',s):
   day,month,year=d.split(' de ')
   yield url,t,'%s-%02d-%02d'%(year,1+'enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre'.split().index(month),int(day)),'Ficha del boletín. Comprobar las tablas antes de citar cifras.'
 elif n=='Banco Mundial':
  a=[x for x in json.loads(s)[1] if x['value']]
  yield 'https://data.worldbank.org/indicator/SP.POP.TOTL?locations=CU','Población de Cuba · serie histórica',a[0]['date']+'-12-31',' · '.join(x['date']+' → '+str(x['value']) for x in a)
 else:
  tree=ET.fromstring(s)
  for x in tree.findall('.//{*}item')+tree.findall('.//{*}entry'):
   def val(k): return x.findtext('{*}'+k) or ''
   yield val('link') or (x.find('{*}link').get('href') if x.find('{*}link') is not None else u),val('title'),val('pubDate') or val('updated'),val('description') or val('content')
def fetch(n):
 u=feeds[n];rows={}
 try:
  for url,t,d,b in parse(n,u,get(u)):
   url=urljoin(u,url);p=urlsplit(url)
   if p.scheme!='https' or p.hostname.removeprefix('www.')!=('data.worldbank.org' if n=='Banco Mundial' else urlsplit(u).hostname.removeprefix('www.')): continue
   try: dt=datetime.fromisoformat(d.replace('Z','+00:00'))
   except ValueError:
    try: dt=parsedate_to_datetime(d)
    except ValueError:continue
   dt=dt.astimezone(now.tzinfo) if dt.tzinfo else dt.replace(tzinfo=now.tzinfo)
   if dt>now+timedelta(minutes=5):continue
   t,b=clean(t),clean(b)[:1150]
   tags=[k for k,r in themes.items() if re.search(r,t,re.I)]
   cuba=n in ('14ymedio','CiberCuba','ONEI','Banco Mundial') or n=='ONU' and 'cuba' in (t+b).lower()
   age=(now-dt).total_seconds()/3600
   fresh=age<({'NOAA':3,'14ymedio':72,'CiberCuba':72,'ONU':96,'Banco Mundial':0}.get(n,24*35))
   rows.setdefault(url,dict(name=n,title=t,url=url,date=dt.date().isoformat(),text=b,tags=tags,cuba=cuba,fresh=fresh))
  if not rows:return [],'Sin registros válidos'
  return [x for x in rows.values() if x['fresh'] or n=='Banco Mundial'],'OK'
 except Exception as e:return [],type(e).__name__
def save(path,s):
 tmp=path.with_suffix('.tmp');tmp.write_text(s);tmp.replace(path)
def collect():
 data=dict(time=now.isoformat(),status={},items=[])
 with ThreadPoolExecutor(5) as pool:
  for n,(rows,status) in zip(feeds,pool.map(fetch,feeds)):
   data['status'][n]=[status,len(rows)]
   data['items']+=rows
 save(root/'radar.json',json.dumps(data,ensure_ascii=False))
 print(data['status'],flush=True)
 return data
if __name__=='__main__':collect()
