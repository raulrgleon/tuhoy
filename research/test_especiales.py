import unittest,tempfile
from unittest.mock import patch
import especiales as m
from especiales import *
class Tests(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
  p=patch.object(m,'base',Path(self.temp.name));p.start();self.addCleanup(p.stop)
  for k in ['entrada','salida']:(m.base/k).mkdir()
  self.path=m.base/'entrada'/'test.json'
  self.sample=dict(adulto=True,identidad_verificada=True,consentimiento_web=True,consentimiento_redes=True,permiso_procesamiento_ia=True,anonimizado=True,revision_editorial=True,revocado=False,referencia_consentimiento='TEST-123',valido_hasta='2099-12-31',testimonio='Ejemplo de prueba. '*20,contraste='Contraste ficticio. '*10)
 def test_denied(self):
  for key,val in self.sample.items():
   if isinstance(val,bool):
    write(self.path,dict(self.sample,**{key:not val}))
    with patch.object(m,'produce') as prod:historias();prod.assert_not_called()
 def test_expired(self):self.assertFalse(authorized(dict(self.sample,valido_hasta='2001-01-01')))
 def test_contacts(self):self.assertFalse(authorized(dict(self.sample,testimonio=self.sample['testimonio']+' alguien@example.org')))
 def test_revoke(self):
  write(self.path,self.sample)
  def fake(dst,section,docs,prompt):write(dst,dict(section=section,status='revisar',sources=[]))
  with patch.object(m,'produce',side_effect=fake) as prod:
   historias();historias();self.assertEqual(prod.call_count,1)
  d=read(next((m.base/'salida').glob('*')))
  self.assertTrue(visible(d));write(self.path,dict(self.sample,revocado=True));self.assertFalse(visible(d))
 def test_pair(self):
  x=dict(name='Registro Federal · IRS',title='Example document',url='A',fresh=True)
  self.assertFalse(list(pairs([x,x])))
  self.assertFalse(list(pairs([x,dict(x,title='Example document; Correction',url='B',fresh=False)])))
  self.assertEqual(len(list(pairs([x,dict(x,title='Example document; Correction',url='B')]))),1)
 def test_host(self):
  with self.assertRaises(ValueError):document(dict(url='https://example.com/'))
