from pathlib import Path
import datetime as dt,json,collections,html,re
E=lambda x:html.escape(str(x))
def conversiones(cf,sub,now):
 c=json.loads(Path('/var/lib/tuhoy-conversiones/resumen.json').read_text())
 end=min(c['at'][:10],cf['at'][:10])
 days=[x for x in cf['days'] if x['day']<end]
 if len(days)<14:return '<section>Faltan días coincidentes de Ghost y Cloudflare.</section>'
 def stats(days):
  low=days[0]['day'];high=days[-1]['day']
  events=[e for e in c['events'] if low<=e[0][:10]<=high]
  k=collections.Counter()
  for _,kind,_,_,_,n in events:k[kind]+=n
  v=sum(x['visits'] for x in days)
  rate=('≈ '+f"{k['Alta']/v*100:.2f}".replace('.',',')+' %') if v else 'Sin base'
  return events,k,v,rate
 events,k,v,rate=stats(days)
 out=['<section><h2>Del lector al boletín</h2><small>'+days[0]['day']+' a '+days[-1]['day']+' · '+str(len(days))+' días completos en Chicago</small>']
 out.append('<table><thead><tr><th>Periodo</th><th>Visitas</th><th>Altas</th><th>Reactivaciones</th><th>Bajas</th><th>Altas / visitas</th></tr></thead><tbody>')
 after=[x for x in days if x['day']>='2026-12-26']
 windows=[('Periodo completo',days),('Últimos 7 días',days[-7:]),('7 anteriores',days[-14:-7])]
 if after:windows.append(('Desde el cambio',after))
 for label,window in windows:
  _,w,total,r=stats(window)
  out.append('<tr>'+''.join('<td>'+E(z)+'</td>' for z in [label,total,w['Alta'],w['Reactivación'],w['Baja'],r])+'</tr>')
 out.append('</tbody></table><p>Ghost registra la primera suscripción al boletín, las reactivaciones y las bajas. La proporción usa visitas estimadas de Cloudflare. No identifica personas únicas ni mide la conversión de un formulario concreto.</p>')
 gap=now.replace(tzinfo=None)-dt.datetime.fromisoformat(cf['at'])
 if gap>dt.timedelta(hours=24):out.append('<p><b>Tráfico pendiente de actualizar desde el Mac.</b> Los periodos terminan en el último día completo compartido.</p>')
 if now.replace(tzinfo=None)-dt.datetime.fromisoformat(c['at'])>dt.timedelta(hours=2):out.append('<p><b>Retraso en los datos de Ghost.</b></p>')
 out.append('<small>Ghost · '+E(c['at'])+' · Últimos 30 días hasta ese corte</small>')
 last=(dt.date.fromisoformat(c['at'][:10])-dt.timedelta(days=29)).isoformat()
 recent=collections.Counter()
 for stamp,kind,_,_,_,n in c['events']:
  if last<=stamp[:10]:recent[kind]+=n
 out.append('<p>'+str(recent['Alta'])+' altas · '+str(recent['Reactivación'])+' reactivaciones · '+str(recent['Baja'])+' bajas</p></section>')
 channel=collections.Counter();articles=collections.Counter()
 for stamp,kind,ch,a,t,n in events:
  if kind!='Alta':continue
  channel[ch]+=n
  if re.fullmatch('[a-z0-9-]+',a):articles[(a,t)]+=n
 labels=collections.Counter()
 for m in sub:
  matches={l['name'] for l in m.get('labels',[]) if l['name'] in ('th-origen-portada','th-origen-articulo','th-origen-seccion')}
  labels[next(iter(matches)) if len(matches)==1 else 'otros']+=1
 out.append('<div class=two><section><h2>Origen de las altas</h2><ul>')
 for key,n in channel.most_common():out.append('<li>'+E(key)+'<b>'+str(n)+'</b></li>')
 out.append('</ul><p>'+str(sum(articles.values()))+' de '+str(k['Alta'])+' altas vinculadas a artículos durante el periodo completo. Solo se atribuyen si Ghost relaciona el registro con la suscripción en la misma hora.</p>')
 for (a,t),n in articles.most_common(8):out.append('<p><a href="https://tuhoy.com/'+a+'/" rel="noreferrer">'+E(a.replace('-',' ').capitalize())+'</a> · '+E(t)+' · '+str(n)+'</p>')
 out.append('</section><section><h2>Formulario de origen</h2><small>Suscripciones activas · Desde el 25 de diciembre de 2026</small><ul>')
 for key,title in [('th-origen-portada','Portada'),('th-origen-articulo','Artículo'),('th-origen-seccion','Sección'),('otros','Sin etiqueta única o anteriores')]:
  out.append('<li>'+title+'<b>'+str(labels[key])+'</b></li>')
 out.append('</ul><p>Se cuenta la etiqueta guardada por Ghost. El portal y otros métodos de alta pueden carecer de ella.</p></section></div>')
 lost=max(0,(v+99)//100-k['Alta'])
 note=f'Para el 1 % con {v} visitas hacen falta {(v+99)//100} altas. Faltan {lost}.' if v else 'Sin visitas para calcular el objetivo.'
 if v and not lost:note='Se alcanzó el 1 % en el periodo completo.'
 out.append('<section><h2>Objetivo del boletín · 1 %</h2><p>'+note+'</p><p>Medición con días completos disponibles.</p></section>')
 return ''.join(out)
