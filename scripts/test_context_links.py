import unittest
from unittest.mock import Mock
from context_links import enrich

class Archive(unittest.TestCase):
    def setUp(self):
        self.post=dict(title='China y la tregua comercial <anterior>',status='published',visibility='public',slug='ejemplo',published_at='2025-01-01T12:00:00Z')
        self.body='<p>Nota</p><h2>Fuentes</h2>'
    def call(self,**kw):
        g=Mock()
        g.get.return_value=(200,dict(posts=[dict(self.post,**kw)]))
        return enrich(g,'China amplía la tregua comercial con Canadá','',self.body)
    def test_safe(self):
        x=self.call()
        self.assertIn('&lt;anterior&gt;',x)
        self.assertLess(x.index('https://tuhoy.com/ejemplo/'),x.index('Fuentes'))
    def test_skip(self):
        for k,v in [('slug','../admin'),('visibility','members'),('status','draft'),('canonical_url','other'),('title','Canadá pierde una final'),('published_at','2099-01-01T00:00:00Z')]:
            self.assertEqual(self.call(**{k:v}),self.body)
    def test_failure(self):
        g=Mock()
        g.get.side_effect=TimeoutError()
        self.assertEqual(enrich(g,'a','b',self.body,Mock()),self.body)
