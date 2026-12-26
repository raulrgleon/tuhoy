from especiales import *
os.umask(0o077)
with open(base/'lock','a') as lock:
 fcntl.flock(lock,fcntl.LOCK_EX)
 x=json.loads(sys.stdin.read(50001))
 ref=x.get('referencia_consentimiento','')
 if not re.fullmatch('[A-Z0-9-]{6,40}',ref):sys.exit('Falta una referencia de consentimiento válida.')
 p=base/'entrada'/(digest(ref)+'.json')
 if x.get('revocado') is True and p.exists():
  write(p,dict(revocado=True));panel(read(root/'radar.json'));print('Retirado de la mesa. Revisar copias locales previamente descargadas.')
 elif p.exists():sys.exit('Referencia ya registrada.')
 elif not re.fullmatch('ssh-ed25519 [A-Za-z0-9+/]{68}',x.get('clave_publica','')):sys.exit('Se requiere la clave pública Ed25519 de la persona identificada, sin comentario.')
 elif not authorized(x) or set(x)!=set(read(base/'plantilla.json')):sys.exit('Ficha incompleta. Revisa permisos, verificación, extensión y anonimización.')
 else:
  write(p,x);print('Recibido para la preparación del texto y solicitud de firma.')
