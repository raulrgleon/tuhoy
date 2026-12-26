from radar import *
e=html.escape
def ref(x):
 return f"""<p><small>{e(x['name'])} · {e(x['date'])}</small><br><a rel="noreferrer" href="{e(x['url'])}">{e(x['title'])}</a></p>"""
def render(data):
 rows=data['items']
 out=['''<!doctype html><html lang=es><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>TuHoy · Mesa de investigación</title><style>body{max-width:850px;margin:4vw auto;padding:18px;background:#f6f4ee;color:#182935;font:17px/1.55 system-ui}header,small,summary{color:#03665c;font-weight:650}h1,h2{font:700 2.1em/1.12 Georgia;margin:16px 0}h2{font-size:1.6em}section,details{border-top:2px solid #173440;padding:18px;background:white;margin:16px 0}summary{cursor:pointer}a{color:#125679}aside{padding:15px;background:#edf6f3}article{white-space:pre-line;font:19px/1.55 Georgia}</style><header>TuHoy　/　MESA PRIVADA</header><h1>Investigación y edición</h1>''',e(data['time'][:16].replace('T',' '))+' · Chicago · El estado de cada nota figura abajo']
 for f in sorted(root.glob('20*.json'),reverse=True)[:12]:
  d=json.loads(f.read_text());a=d.get('article')
  out.append('<section><small>'+e(d['section']+' · '+f.name[:10]+' · '+d['status'])+'</small>')
  if a:
   out.append('<h2>'+e(a['headline'])+'</h2><b>'+e(a['deck'])+'</b><article>\n'+e(a['body'])+'</article><aside><b>Redes</b>　'+e(a['social'])+'<p><b>Por investigar</b>　'+e(a['pendiente'])+'</p></aside>')
  if d.get('url'):out.append('<p><a href="'+e(d['url'])+'">Leer en TuHoy</a></p>')
  if d.get('redes'):
   out.append('<details><summary>Textos preparados para redes</summary>')
   for key,name in zip(['texto','facebook','threads','instagram','video','youtube','whatsapp'],['X','Facebook','Threads','Instagram','TikTok','YouTube','WhatsApp']):
    out.append('<p><b>'+name+'</b>　'+e(d['redes'][key])+'</p>')
   out.append('</details>')
  if d.get('issues'):out.append('<p>Afirmaciones pendientes de contrastar</p>'+e(' / '.join(d['issues'])))
  out.extend(map(ref,d['sources']));out.append('</section>')
 out.append('<h2>El pulso de Cuba</h2>Las pistas de prensa requieren contraste. Los boletines mensuales se muestran por fecha de publicación.')
 for k in themes:
  a=[x for x in rows if x['cuba'] and k in x['tags']]
  out.append('<details open><summary>'+k+' · '+str(len(a))+'</summary>'+(''.join(map(ref,a)) or 'Sin novedades detectadas en las fuentes consultadas.')+'</details>')
 for x in rows:
  if x['name']=='Banco Mundial':out.append('<section><a href="'+e(x['url'])+'">Banco Mundial · Población de Cuba por año</a><p>'+e(x['text'])+'</p></section>')
 out.append('<h2>Fuentes y documentos</h2>Registros dentro del plazo de consulta. Los avisos del Registro Federal pueden ser propuestas. NOAA se usa solo como referencia editorial.')
 for n,(status,count) in data['status'].items():
  out.append('<details><summary>'+e(n+' · '+status+' · '+str(count))+'</summary>'+''.join(ref(x) for x in rows if x['name']==n)+'</details>')
 save(root/'index.html',''.join(out)+'</html>')
if __name__=='__main__':render(json.loads((root/'radar.json').read_text()))
