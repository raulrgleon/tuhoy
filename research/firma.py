from emitir import *
import os
os.umask(0o077)
ref=sys.argv[1]
if not re.fullmatch('[A-Z0-9-]{6,40}',ref):sys.exit('Referencia inválida')
with open(base/'lock','a') as lock:
 fcntl.flock(lock,fcntl.LOCK_EX)
 p=base/'salida'/('voz-'+digest(ref)[:16]+'.json')
 if not p.exists():sys.exit('Aún no hay texto listo para la firma.')
 d=read(p);x=ficha(d)
 if not x or d['status']!='Esperando firma':sys.exit('No hay una autorización pendiente y vigente.')
 raw=statement(d,x)
 if len(sys.argv)==2:sys.stdout.buffer.write(raw)
 else:
  sig=base/'firmas'/(sha(raw)+'.sig')
  if confirmed(d):sys.exit('Firma ya registrada.')
  payload=sys.stdin.read(4100)
  if len(payload)>4096 or not payload.startswith('-----BEGIN SSH SIGNATURE-----'):sys.exit('Formato de firma inválido')
  save(sig,payload)
  if not confirmed(d):
   sig.unlink();sys.exit('La firma no corresponde a la versión o a la persona registrada.')
  print('Firma verificada. La publicación queda sujeta a los controles automáticos de privacidad y contraste.')
