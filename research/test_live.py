import unittest,tempfile
from unittest.mock import Mock,patch
from publicar import *
import publicar
class TestLive(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory()
  base=Path(self.temp.name)
  self.addCleanup(self.temp.cleanup)
  self.root=base/'tuhoy-research/state'
  self.root.mkdir(parents=True)
  patcher=patch.object(publicar,'root',self.root);patcher.start();self.addCleanup(patcher.stop)
  self.g=Mock()
  self.g.get.return_value=(200,dict(posts=[dict(slug='otra',title='Otra nota')]))
  self.g.upload_image.return_value='https://example.com/cover.png'
  self.g.post_json.return_value=(201,dict(posts=[dict(status='published',url='https://example.com/',id='fake')]))
  from sample_data import example
  self.d=example()
  self.data={'items':[dict(x,fresh=True) for x in self.d['sources']]}
  self.check=Mock()
 def test_duplicate(self):
  self.g.get.return_value[1]['posts'][0]['title']=self.d['article']['headline']
  publish(self.g,self.d,self.data,self.check)
  self.g.upload_image.assert_not_called();self.g.post_json.assert_not_called()
 def test_uncertain(self):
  self.g.post_json.side_effect=TimeoutError
  with self.assertRaises(TimeoutError):publish(self.g,self.d,self.data,self.check)
  self.assertIn('Envío iniciado',self.check.call_args.args[0])
 def test_no_social(self):
  self.d['redes']={}
  publish(self.g,self.d,self.data,self.check)
  self.g.post_json.assert_not_called()
 def test_queue(self):
  publish(self.g,self.d,self.data,self.check)
  post=self.g.post_json.call_args.args[1]['posts'][0]
  self.assertNotIn(self.d['article']['pendiente'],post['html'])
  post.update(seccion=self.d['section'],id='fake',url='https://example.com/'+post['slug']+'/',plaintext=self.d['article']['body'])
  import runpy
  q=runpy.run_path(str(scripts_dir/'x_posts.py'))['compose'].__globals__
  q['ROOT']=self.root.parent.parent/'tuhoy'
  with patch.object(writer,'chat',return_value='{"tweets":[]}'):
   out=q['compose']([post],1)
  self.assertEqual(out[0]['texto'],self.d['redes']['texto'])
  self.assertEqual(out[0]['tiktok'],self.d['redes']['video'])
  self.assertEqual(len(out),1)
if __name__=='__main__':unittest.main()
