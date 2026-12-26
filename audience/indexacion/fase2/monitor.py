import datetime as dt, json, pathlib,requests,sys
P=pathlib.Path(__file__).parent
now=dt.datetime.now(dt.timezone.utc)
state={'time':now.isoformat()}
for name,port in [('primary',20241),('tcp',20341)]:
 try:state[name]=requests.get('http://127.0.0.1:%d/ready'%port,timeout=3).json()['readyConnections']
 except Exception:state[name]=0
for path,marker in [('robots.txt','Sitemap:'),('sitemap.xml','<sitemapindex')]:
 try:
  response=requests.get('https://tuhoy.com/'+path,timeout=8)
  state[path]=response.status_code if marker in response.text else -response.status_code
 except Exception:state[path]=0
ok=state['primary'] and state['tcp'] and state['robots.txt']==state['sitemap.xml']==200
state['ok']=bool(ok)
with (P/('salud-'+now.strftime('%Y-%m')+'.jsonl')).open('a') as f:print(json.dumps(state),file=f)
print(json.dumps(state))
if not ok:sys.exit(1)
