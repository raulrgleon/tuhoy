import collections,csv,json,sys,os
from pathlib import Path
def report(d):
 pool=dict((url,date) for date,url in json.loads((d/'pool').read_text()))
 results={x['url']:x for x in map(json.loads,(d/'results').read_text().splitlines())}
 if set(results)!=set(pool):raise RuntimeError('Inspección incompleta')
 bots=json.loads((d/'bots').read_text()) if (d/'bots').exists() else []
 links=json.loads((d/'links').read_text()) if (d/'links').exists() else {}
 c=collections.Counter(); groups={}
 with (d/'articulos.csv.tmp').open('w',encoding='utf-8-sig') as f:
  w=csv.writer(f);w.writerow(['URL','Última modificación UTC','Indexada','Cobertura Google','Último rastreo Google UTC','Obtención','Canónica de Google','Página de archivo (1 = portada)','Googlebot web en Ghost UTC','Googlebot Imágenes en Ghost UTC'])
  for url,date in pool.items():
   r=results[url];status=r['coverageState'];c[status]+=1
   groups.setdefault(date[:7],collections.Counter())[status]+=1
   w.writerow([url,date,'Sí' if r['verdict']=='PASS' else 'No',status,r.get('lastCrawlTime'),r.get('pageFetchState'),r.get('googleCanonical'),','.join(map(str,links.get(url,[])))]+[max((t for t,a,k,code,p in bots if a==agent and 'https://tuhoy.com'+p==url),default='') for agent in ['web','image']])
 os.replace(d/'articulos.csv.tmp',d/'articulos.csv')
 summary=dict(total=len(pool),indexadas=sum(x['verdict']=='PASS' for x in results.values()),estados=c,modificacion=groups)
 (d/'resumen.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2))
 print(json.dumps(summary,ensure_ascii=False))
if __name__=='__main__':report(Path(sys.argv[1]))
