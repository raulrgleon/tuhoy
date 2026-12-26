import json,html,re,subprocess,concurrent.futures,urllib.parse
def audit(url):
 problems=[]
 try:
  t=subprocess.check_output(['curl','-fsS','--max-time','9',url],stderr=subprocess.DEVNULL).decode()
  if re.findall(r'<link rel="canonical" href="([^"]*)"',t)!=[url]:problems.append('URL canónica')
  if t.count('<h1')!=1:problems.append('titular principal')
  if not re.search(r'<meta name="description" content="[^"]+"',t):problems.append('descripción')
  if not re.search(r'<meta property="og:image" content="https://',t):problems.append('imagen')
  if re.search(r'<meta name="robots"[^>]*noindex',t,re.I):problems.append('noindex')
  if not re.search('<title>[^<]+</title>',t):problems.append('título SEO')
  schemas=[json.loads(x) for x in re.findall(r'<script type="application/ld\+json">(.*?)</script>',t,re.S)]
  if not any(x.get('@type') in ('Article','NewsArticle') for x in schemas):problems.append('datos de artículo')
  if 'th-origen-articulo' not in t:problems.append('formulario')
 except ValueError:problems.append('JSON inválido')
 except Exception:problems.append('sin respuesta válida')
 return url,problems
def health(news):
 urls=[v.text for v in news.findall('.//{*}loc') if re.fullmatch('https://tuhoy.com/[a-z0-9-]+/',v.text or '')][:6]
 if not urls:return 'Sin noticias recientes para comprobar.'
 with concurrent.futures.ThreadPoolExecutor(2) as pool:checks=list(pool.map(audit,urls))
 bad=[(url,p) for url,p in checks if p]
 return f'<h2>Control SEO de noticias</h2><b>{len(urls)-len(bad)} de {len(urls)} sin incidencias detectadas</b><p>Últimos enlaces del mapa de noticias. Se comprueban ocho señales de página y suscripción. La indexación en Google se consulta por separado.</p>'+''.join('<p><a href="'+html.escape(u)+'" rel="noreferrer">'+html.escape(u.split('/')[-2])+'</a> · '+', '.join(p)+'</p>' for u,p in bad)
