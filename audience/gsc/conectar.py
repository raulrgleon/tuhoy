from buscar import *
import secrets,http.server,hashlib
os.umask(0o077)
host='127.0.0.1:46821'
origin='http://'+host
url=origin+'/callback'
state=secrets.token_urlsafe(32);nonce=secrets.token_urlsafe(20);v=secrets.token_urlsafe(48)
scope='https://www.googleapis.com/auth/webmasters.readonly'
def store(obj,name):
 p=here/name;tmp=p.with_suffix('.tmp');tmp.write_text(json.dumps(obj));tmp.replace(p)
class Handler(http.server.BaseHTTPRequestHandler):
 def log_message(self,*args):pass
 def reply(self,msg):
  self.send_response(200);self.send_header('Content-Type','text/html;charset=utf-8');self.send_header('Cache-Control','no-store');self.send_header('Referrer-Policy','same-origin');self.send_header('Content-Security-Policy',"default-src 'none';form-action 'self';frame-ancestors 'none'");self.end_headers();self.wfile.write(msg.encode())
 def do_GET(self):
  if self.headers.get('Host')!=host:return self.send_error(403)
  if self.path=='/'+nonce:
   return self.reply('<title>TuHoy · DNET</title><h1>TuHoy Search DNET</h1><form method="post" autocomplete="off"><label>Cliente <input type="password" name="cid" required></label><label>Secreto <input type="password" name="cs" required></label><button>Guardar en DNET</button></form>')
  if self.path=='/autorizar':
   client=json.loads((here/'app.json').read_text())
   params=dict(client_id=client['cid'],scope=scope,response_type='code',access_type='offline',prompt='consent',state=state,redirect_uri=url,code_challenge=b(hashlib.sha256(v.encode()).digest()).decode(),code_challenge_method='S256')
   self.send_response(302);self.send_header('Location','https://accounts.google.com/o/oauth2/v2/auth?'+up.urlencode(params));self.end_headers();return
  if self.path.startswith('/callback?'):
   args=up.parse_qs(up.urlsplit(self.path).query)
   if args.get('state')!=[state] or not args.get('code'):return self.reply('Autorización no completada')
   client=json.loads((here/'app.json').read_text())
   payload=dict(client_id=client['cid'],client_secret=client['cs'],code=args['code'][0],redirect_uri=url,grant_type='authorization_code',code_verifier=v)
   try:
    data=json.load(u.urlopen('https://oauth2.googleapis.com/token',up.urlencode(payload).encode(),timeout=20))
    assert data['scope']==scope and data['refresh_token'] and api(data['access_token'])['siteUrl']==site
    store(dict(refresh=data['refresh_token']),'autorizado.json')
    self.reply('TuHoy conectado con acceso de lectura confirmado.');self.server.done=True
   except Exception:self.reply('No se pudo validar el acceso.')
   return
  self.send_error(404)
 def do_POST(self):
  if self.headers.get('Host')!=host or self.headers.get('Origin')!=origin or self.path!='/'+nonce:return self.send_error(403)
  fields=up.parse_qs(self.rfile.read(min(int(self.headers['Content-Length']),1024)).decode())
  cid=fields.get('cid',[''])[0].strip();cs=fields.get('cs',[''])[0].strip()
  if not cid.endswith('.apps.googleusercontent.com') or not cs.startswith('GOCSPX-'):return self.reply('Revisar formato.')
  store(dict(cid=cid,cs=cs),'app.json')
  self.reply('<a href="/autorizar">Autorizar lectura de Search Console</a>')
http.server.HTTPServer.allow_reuse_address=True;server=http.server.HTTPServer(('127.0.0.1',46821),Handler);server.timeout=5;server.done=False
print(origin+'/'+nonce,flush=True)
stop=time.time()+1200
while not server.done and time.time()<stop:server.handle_request()
