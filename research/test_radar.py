import unittest
from unittest.mock import patch
from editor import *
class Check(unittest.TestCase):
 def test_stale(self):
  with patch('radar.get',return_value='<rss><item><title>OLD</title><link>https://www.cibercuba.com/x</link><pubDate>2000-01-01</pubDate></item></rss>'):
   self.assertEqual(fetch('CiberCuba')[0],[])
 def test_host(self):
  with patch('radar.get',return_value='<rss><item><title>Fake</title><link>https://www.cibercuba.com.fake.org/x</link><pubDate>'+now.isoformat()+'</pubDate></item></rss>'):
   self.assertEqual(fetch('CiberCuba')[1],'Sin registros válidos')
 def test_network(self):
  with patch('radar.get',side_effect=TimeoutError):self.assertEqual(fetch('USCIS'),([], 'TimeoutError'))
 def test_match(self):
  a=dict(fresh=True,name='14ymedio',tags=['Precios'],url='a',date='2026',cuba=True)
  b=dict(a,name='CiberCuba',url='b')
  self.assertFalse(choose([a,a],'pulso',set()))
  self.assertFalse(choose([a,b],'pulso',{'a'}))
  self.assertEqual(len(choose([a,b],'pulso',set())),2)
if __name__=='__main__':unittest.main()
