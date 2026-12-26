import json,csv,os
from pathlib import Path
base=Path(__file__).resolve().parent
def objetivos():
 return {x['URL']:x['Prioridad'] for x in csv.DictReader((base/'revision277.csv').open(encoding='utf-8-sig'))}
def elegir(pool,day):
 target=objetivos()
 if len(pool)<=1000:return pool
 first=pool[:200]+[p for p in pool[200:] if p[1] in target]
 others=[p for p in pool[200:] if p[1] not in target]
 limit=1000-len(first)
 start=day*limit%len(others)
 return first+(others[start:]+others[:start])[:limit]
def resumen(folder):
 rows={x['url']:x for x in map(json.loads,(folder/'results').read_text().splitlines())}
 targets=objetivos()
 changed={x['url']:x['updated_at'] for x in [json.loads(p.read_text()) for p in (base/'fase2').glob('after-*.json')]}
 out={}
 for name,group in [('auditados',targets),('editados',changed)]:
  valid=[rows[u] for u in group if u in rows]
  out[name]=dict(total=len(group),consultados=len(valid),indexados=sum(x.get('verdict')=='PASS' for x in valid))
 out['nuevos_rastreos_de_editados']=sum(x.get('lastCrawlTime','')[:19]>changed[x['url']][:19] for x in valid)
 tmp=folder/'recuperacion.tmp'
 tmp.write_text(json.dumps(out,ensure_ascii=False,indent=2))
 os.replace(tmp,folder/'recuperacion.json')
 return out
