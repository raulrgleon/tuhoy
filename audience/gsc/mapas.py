import datetime as dt,subprocess,xml.etree.ElementTree as et
def monitor(response):
 out=[]
 maps={s['path']:s for s in response.get('sitemap',[])}
 for path in ('sitemap-posts.xml','sitemap-tags.xml','noticias-google/'):
  url='https://tuhoy.com/'+path
  data=maps.get(url,{})
  last=data.get('lastDownloaded','')[:10]
  sent=next((int(r['submitted']) for r in data.get('contents',[]) if r['type']=='web'),None)
  problems=[]
  if not last:problems.append('Falta lectura de Google')
  if int(data.get('errors',0)):problems.append('Error en Search Console')
  if last and path!='sitemap-tags.xml' and (dt.date.today()-dt.date.fromisoformat(last)).days>7:problems.append('Más de siete días sin lectura')
  live=None
  try:
   xml=et.fromstring(subprocess.check_output(['curl','-fsSL','--max-time','9',url],stderr=subprocess.DEVNULL))
   locs=xml.findall('{*}url/{*}loc')
   live=len(locs)
   if not live or len({n.text for n in locs})!=live:problems.append('Mapa vacío o con duplicados')
   if path=='sitemap-posts.xml' and sent!=None and live-sent>50:problems.append('Más de 50 noticias de diferencia')
  except Exception:problems.append('Fallo al leer el XML público')
  out.append(dict(path=path,last=last,sent=sent,live=live,problems=problems))
 return out
