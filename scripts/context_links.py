"""One dated archive reference at most. Never block an edition on a lookup."""
import html
import re
from collections import Counter
from datetime import datetime, timezone

ARCHIVE = ("/posts/?limit=all&filter=status:published%2Bvisibility:public"
           "%2Btag:-hash-revisar%2Btag:-hash-resumen-automatico%2Btag:-historias-de-nuestra-gente"
           "&fields=title,slug,published_at,status,visibility,canonical_url")
STOP = set("""concentran registra rompe racha personas entidades casi riesgo piden dejan frenar denuncia denuncian tormentas tormenta efecto presidente senado congreso aprueba impulsa veto viajes complican complica trump centro este amenaza seis confirma mantiene para como desde sobre antes tras hasta entre fuera contra bajo estos estas nueva nuevo nuevos
nuevas otra otro todos cada donde cuando según este esta años después ahora vuelve puede podría
será tiene primera primer hace dice deja menos cifra miles millones mayor estados unidos cuba
cubanos cubanas cubano cubana venezuela país gobierno mundo parte caso casos días horas mientras
también busca tras anuncia cambia pide abre llega siguen más solo sigue semana hoy sube baja
antes tres cuatro cinco siete diez norte sur abril junio julio enero febrero marzo mayo agosto
septiembre octubre noviembre diciembre""".split())

def words(text):
    return set(re.findall(r'[a-záéíóúñü]{4,}',text.casefold())) - STOP

def pick(rows, title, deck, body):
    lead = words(title)
    context = lead | words(deck)
    text = context | words(html.unescape(re.sub('<[^>]*>', ' ', body))[:1800])
    pool = []
    for p in rows:
        if (p.get('status') != 'published' or p.get('visibility') != 'public'
                or p.get('canonical_url') or not re.fullmatch('[a-z0-9-]+',p.get('slug') or '')
                or p['slug'].startswith('correo-') or not p.get('published_at') or not p.get('title')):
            continue
        t = words(p['title'])
        pool.append((t,p))
    freq = Counter(w for t,_ in pool for w in t)
    best = None
    for t,p in pool:
        common = t & text
        if (len(t & lead)<3 or len(t & context)<3 or len(common)<3 or len(common)<.45*len(t)
                or len(t & lead)>=.8*max(len(t),len(lead)) or not any(freq[w]<=max(3,len(pool)//60) for w in t & lead)):
            continue
        score = len(common)+2*len(t & lead)+len(t & context)
        if not best or score>best[0]:
            best = score,p
    return best[1] if best else None

def enrich(ghost,title,deck,body,log=print):
    try:
        if 'https://tuhoy.com/' in body:
            return body
        code,data = ghost.get(ARCHIVE)
        if code!=200:
            return body
        p=pick(data['posts'],title,deck,body)
        if not p:
            return body
        date=datetime.fromisoformat(p['published_at'].replace('Z','+00:00'))
        if date>=datetime.now(timezone.utc):
            return body
        ref=(f'<p>Del archivo de TuHoy ({date:%d/%m/%Y}) · '
             f'<a href="https://tuhoy.com/{p["slug"]}/">{html.escape(p["title"])}</a></p>')
        pos=re.search(r'<h[23][^>]*>Fuentes?\b|<p>(?:<strong>)?Fuentes?:',body,re.I)
        i=pos.start() if pos else len(body)
        return body[:i]+ref+body[i:]
    except Exception as exc:
        log('Archivo no disponible '+type(exc).__name__)
        return body
