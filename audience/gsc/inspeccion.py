import subprocess,xml.etree.ElementTree as et,re
def inspect(access,today):
 import urllib.request as u,json,datetime as dt
 site='https://tuhoy.com/'
 urls=[site+p for p in ('cuba/','venezuela/','tag/inmigracion/','tag/tuhoy-investiga/')]
 xml=et.fromstring(subprocess.check_output(['curl','-fsSL','--max-time','10',site+'sitemap-posts.xml']))
 pool=[]
 for entry in xml:
  link=entry.findtext('{*}loc','')
  if not re.fullmatch(r'https://tuhoy\.com/[a-z0-9-]+/',link):continue
  stamp=entry.findtext('{*}lastmod','')[:10]
  if stamp and 7<=(today-dt.date.fromisoformat(stamp)).days<=28:pool.append(link)
 if pool:
  start=(today.toordinal()*4)%len(pool)
  urls+=(pool[start:]+pool[:start])[:4]
 results=[]
 for url in urls:
  try:
   req=u.Request('https://searchconsole.googleapis.com/v1/urlInspection/index:inspect',headers={'Content-Type':'application/json','Authorization':'Bearer '+access},data=json.dumps(dict(siteUrl=site,inspectionUrl=url,languageCode='es')).encode())
   obj=json.load(u.urlopen(req,timeout=10))['inspectionResult']['indexStatusResult']
   results.append(dict(url=url,estado=obj.get('coverageState','Sin estado'),indexed=obj.get('verdict')=='PASS',crawl=obj.get('lastCrawlTime','')[:10]))
  except Exception:results.append(dict(url=url,estado='Consulta no disponible',indexed=None,crawl=''))
 return results
