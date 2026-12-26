import html,datetime as dt,json,re
from pathlib import Path
def panel(doc):
 f=Path(__file__).resolve().parent.parent/'gsc'/'datos.json'
 if not f.exists():return doc.replace('Google · Corte manual','Google · Corte manual pendiente de conexión')
 data=json.loads(f.read_text())
 def totals(k):
  if not data[k]:return 'Sin filas de rendimiento'
  r=data[k][0]
  return f"{r['clicks']:.0f} clics · {r['impressions']:.0f} impresiones · CTR {r['ctr']:.1%} · posición media {r['position']:.1f}"
 e=html.escape
 lag=(dt.date.today()-dt.date.fromisoformat(data['at'])).days
 out='<h2>Google · Search Console</h2><small>'+e(data['fromDate']+' a '+data['toDate'])+' · Web · 28 días</small><p><b>'+totals('summary')+'</b></p><p>28 días anteriores · '+totals('previous')+'</p>'
 if lag>1:out+='<b>Última sincronización '+e(data['at'])+'. Revisar conexión.</b>'
 home=next((r for r in data['page'] if r['keys']==['https://tuhoy.com/']),None)
 if home:out+=f"<p>Portada · {home['clicks']:.0f} clics y {home['impressions']:.0f} impresiones.</p>"
 out+='<h3>Consultas visibles</h3><ul>'
 for r in data['query'][:6]:
  out+='<li>'+e(r['keys'][0])+f"<b>{r['clicks']:.0f} clics / {r['impressions']:.0f} impr.</b></li>"
 out+='</ul><h3>Páginas que conviene revisar</h3>'
 pages=[r for r in data['page'] if r['impressions']>=5 and r['ctr']<.05 and re.fullmatch('https://tuhoy.com/[a-z0-9/-]+',r['keys'][0])]
 for r in pages[:5]:
  url=r['keys'][0];out+='<p><a rel="noreferrer" href="'+e(url)+'">'+e(url[18:].strip('/').replace('-',' '))+'</a>'+f" · {r['impressions']:.0f} impresiones · CTR {r['ctr']:.1%} · posición {r['position']:.1f}</p>"
 if not pages:out+='<p>Sin páginas con cinco impresiones o más y menos del 5 % de clics en la muestra.</p>'
 out+='<p>Google puede omitir consultas de poco volumen. Los datos de rendimiento no indican cuántas páginas están indexadas.</p>'
 out+='<h3>Lectura de mapas por Google</h3>'
 for m in data.get('maps',[]):
  out+='<p><b>'+e(m['path'])+'</b> · '+e(m['last'] or 'Sin fecha')+'<br>Direcciones leídas por Google · '+str(m['sent'] if m['sent'] is not None else '—')+' · En el sitio · '+str(m['live'] if m['live'] is not None else '—')+'</p>'
  if m['problems']:out+='<p><b>Alerta · '+e(' · '.join(m['problems']))+'</b></p>'
 if not data.get('maps'):out+='<p>Alerta · Sin respuesta del informe de mapas.</p>'
 out+='<p>La lectura del mapa no confirma la indexación. La edición puede añadir noticias después de la última descarga de Google.</p>'
 if data.get('inspection'):
  checks=data['inspection'];ok=sum(x['indexed'] is True for x in checks);valid=sum(x['indexed'] is not None for x in checks)
  out+=f'<h3>Inspección de Google</h3><p>{ok} con veredicto positivo en {valid} consultas válidas. Muestra de secciones y noticias, sin extrapolar al sitio.</p>'
  for x in checks:
   out+='<p><a rel="noreferrer" href="'+e(x['url'])+'">'+e(x['url'][18:].strip('/').replace('-',' '))+'</a> · '+e(x['estado'])+(' · '+e(x['crawl']) if x['crawl'] else '')+'</p>'
 return re.sub('<h2>Google · Corte manual</h2>.*?(?=<h2>Mapas de TuHoy)',lambda m:out,doc,flags=re.S)
