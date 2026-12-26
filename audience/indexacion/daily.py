from buscar import *
import xml.etree.ElementTree as et,subprocess,concurrent.futures as cf,collections
a=token()
pool=[(e.findtext('{*}lastmod')[:10],e.findtext('{*}loc')) for e in et.fromstring(subprocess.check_output(['curl','-fsSL','--retry','2','--max-time','30','https://tuhoy.com/sitemap-posts.xml']))]

import time,threading
D=Path(__file__).parent/'diario'/dt.datetime.now(ZoneInfo('America/Chicago')).date().isoformat()
D.mkdir(parents=True,exist_ok=True)
if not pool or len(set(u for _,u in pool))!=len(pool) or any(not url.startswith(site) for _,url in pool):raise ValueError('Mapa no válido')
from seguimiento import elegir,resumen
pool=elegir(pool,dt.date.today().toordinal())
if (D/'pool').exists():pool=json.loads((D/'pool').read_text())
else:(D/'pool').write_text(json.dumps(pool))
print(len(pool),flush=True)
lock=threading.Lock()
gate=threading.Lock()
out=D/'results'
done={json.loads(x)['url'] for x in out.read_text().splitlines()} if out.exists() else set()
def inspect(pair):
 stamp,url=pair
 if url in done or not url.startswith('https://tuhoy.com/'):return
 req=u.Request('https://searchconsole.googleapis.com/v1/urlInspection/index:inspect',headers={'Content-Type':'application/json','Authorization':'Bearer '+a},data=json.dumps(dict(siteUrl='https://tuhoy.com/',inspectionUrl=url,languageCode='es')).encode())

 for i in range(3):
  time.sleep(.65+i*3)
  with gate:time.sleep(.5)
  try:
   v=json.load(u.urlopen(req,timeout=25))['inspectionResult']['indexStatusResult']
   with lock:
    with out.open('a') as f:print(json.dumps(dict(url=url,date=stamp,**v)),file=f)
   return
  except Exception as e:
   print(type(e).__name__,getattr(e,'code',''),flush=True)
   if getattr(e,'code',0) in [403,429,401]:os._exit(2)
with cf.ThreadPoolExecutor(10) as ex:list(ex.map(inspect,pool))

from report import report
report(D)

print(resumen(D))
