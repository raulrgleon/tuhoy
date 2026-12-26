import json,hashlib,re,subprocess,tempfile,os
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo
BASE=Path(__file__).resolve().parent/'mesa'
if Path(__file__).resolve().parent.name=='research':BASE=Path(os.environ.get('TUHOY_RESEARCH_DIR',Path.home()/'tuhoy-research'))/'mesa'
STORY='Historias de nuestra gente'
def today():return datetime.now(ZoneInfo('America/Chicago')).date().isoformat()
def sha(raw):return hashlib.sha256(raw).hexdigest()
def ficha(d):
 v=d['version']
 for p in (BASE/'entrada').glob('*.json'):
  if p.is_symlink():continue
  raw=p.read_bytes()
  if sha(raw)!=v:continue
  x=json.loads(raw)
  if x.get('revocado') is not False or x['valido_hasta']<today():return
  if not all(x.get(k) is True for k in ('adulto','identidad_verificada','consentimiento_web','consentimiento_redes','permiso_procesamiento_ia','anonimizado')):return
  if not re.fullmatch(r'ssh-ed25519 [A-Za-z0-9+/]{68}',x.get('clave_publica','')):return
  return x
def statement(d,x):
 a=d['article']
 return ('TuHoy · Autorización de publicación\nDeclaro ser mayor de edad y protagonista del testimonio. Autorizo a TuHoy a publicar esta versión anonimizada en la web, con ilustración editorial, y divulgarla en sus canales y boletín, incluidos los textos siguientes con el enlace a la noticia. Puedo retirar mi autorización para futuros envíos. La retirada no borra copias ya difundidas.\n'+json.dumps(dict(ficha=d['version'],referencia=x['referencia_consentimiento'],hasta=x['valido_hasta'],seccion=d['section'],titular=a['headline'],entrada=a['deck'],texto=a['body'],redes={k:v for k,v in d['redes'].items() if isinstance(v,str)}),ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode()
def confirmed(d):
 try:
  if d['section']!=STORY:return False
  x=ficha(d)
  if not x:return False
  raw=statement(d,x);sig=BASE/'firmas'/(sha(raw)+'.sig')
  if not sig.is_file() or sig.is_symlink() or sig.stat().st_size>4096:return False
  with tempfile.NamedTemporaryFile() as f:
   f.write(('persona '+x['clave_publica']+'\n').encode());f.flush()
   return subprocess.run(['/usr/bin/ssh-keygen','-Y','verify','-f',f.name,'-I','persona','-n','tuhoy-consentimiento','-s',str(sig)],input=raw,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=5).returncode==0
 except Exception:return False
def social_ok(post):
 try:
  ref=post.get('permiso')
  if not ref:return post.get('seccion')!=STORY
  if not re.fullmatch('voz-[0-9a-f]{16}',ref):return False
  d=json.loads((BASE/'salida'/(ref+'.json')).read_text())
  if d.get('ghost_id')!=post['id'] or d['status']!='Publicado' or not confirmed(d):return False
  return all(post.get('tiktok' if k=='video' else k)==v for k,v in d['redes'].items() if isinstance(v,str))
 except Exception:return False
