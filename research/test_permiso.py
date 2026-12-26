from unittest import TestCase
from unittest.mock import patch,Mock
import tempfile,subprocess
from emitir import *
import permiso,publicar
class Firma(TestCase):
 def setUp(self):
  t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);b=Path(t.name);self.b=b
  for folder in ['firmas','entrada','salida']:(b/folder).mkdir()
  for ob,key in [(permiso,'BASE'),(publicar,'root')]:
   pt=patch.object(ob,key,b);pt.start();self.addCleanup(pt.stop)
  key=b/'key'
  subprocess.run(['ssh-keygen','-q','-t','ed25519','-N','','-f',str(key)],check=True)
  self.x={k:True for k in read(Path(__file__).parent/'mesa'/'plantilla.json')}
  self.x.update(referencia_consentimiento='TEST-123',valido_hasta='2099-12-31',revocado=False,clave_publica=' '.join((b/'key.pub').read_text().split()[:2]))
  self.p=b/'entrada'/'test.json';write(self.p,self.x)
  from sample_data import example
  self.d=example()
  self.d.update(section=STORY,version=sha(self.p.read_bytes()),sources=[dict(name='Testimonio')])
  raw=statement(self.d,self.x);f=b/'firmas'/sha(raw);f.write_bytes(raw)
  subprocess.run(['ssh-keygen','-Y','sign','-q','-f',str(key),'-n','tuhoy-consentimiento',str(f)],check=True)
 def test_edits(self):
  self.assertTrue(confirmed(self.d));self.d['redes']['texto']+='!';self.assertFalse(confirmed(self.d))
 def test_revoked(self):
  self.assertTrue(confirmed(self.d));write(self.p,{'revocado':True});self.assertFalse(confirmed(self.d))
 def test_no_signature(self):
  for p in (self.b/'firmas').glob('*.sig'):p.unlink()
  self.assertFalse(confirmed(self.d))
 def test_post(self):
  g=Mock();g.get.return_value=200,dict(posts=[dict(title='Otra',slug='otra')])
  g.upload_image.return_value='https://example.com/demo.png'
  g.post_json.return_value=201,dict(posts=[dict(id='fake',url='https://example.com/',status='published')])
  publish(g,self.d,{},Mock(),story='voz-0000000000000000',guard=lambda:confirmed(self.d))
  post=g.post_json.call_args.args[1]['posts'][0]
  self.assertNotIn('TEST-123',post['html']);self.assertNotIn('Estados Unidos',[t['name'] for t in post['tags']])
