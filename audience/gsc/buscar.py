import sys,time,base64,json,urllib.parse as up,urllib.request as u,urllib.error as err,datetime as dt,os
from pathlib import Path
from cryptography.hazmat.primitives import serialization,hashes
from cryptography.hazmat.primitives.asymmetric import padding
from zoneinfo import ZoneInfo
here=Path(__file__).resolve().parent
site='https://tuhoy.com/'
base='https://www.googleapis.com/webmasters/v3/sites/'+up.quote(site,safe='')
def b(s):return base64.urlsafe_b64encode(s).rstrip(b'=')
def token():
 url='https://oauth2.googleapis.com/token'
 if (here/'autorizado.json').exists():
  app=json.loads((here/'app.json').read_text())
  fields=dict(client_id=app['cid'],client_secret=app['cs'],refresh_token=json.loads((here/'autorizado.json').read_text())['refresh'],grant_type='refresh_token')
  return json.load(u.urlopen(url,up.urlencode(fields).encode(),timeout=20))['access_token']
 raise RuntimeError('Falta autorización OAuth')
def api(access,path='',data=None):
 req=u.Request(base+path,headers={'Authorization':'Bearer '+access,'Content-Type':'application/json'},data=json.dumps(data).encode() if data else None)
 return json.load(u.urlopen(req,timeout=25))
def report(access):
 today=dt.datetime.now(ZoneInfo('America/Los_Angeles')).date()
 def query(start,end,dim=None,limit=500):
  data=dict(startDate=str(start),endDate=str(end),type='web',dataState='final',rowLimit=limit)
  if dim:data['dimensions']=[dim]
  return api(access,'/searchAnalytics/query',data).get('rows',[])
 end=today-dt.timedelta(days=3)
 start=end-dt.timedelta(days=27)
 prev=start-dt.timedelta(days=28)
 result=dict(at=str(today),fromDate=str(start),toDate=str(end),previous=query(prev,start-dt.timedelta(days=1)),summary=query(start,end),daily=query(prev,end,'date'))
 for field in ['page','query','country','device']:
  rows=query(start,end,field)
  result[field]=sorted(rows,key=lambda z:z['impressions'],reverse=True)[:100]
 try:
  from inspeccion import inspect
  result['inspection']=inspect(access,today)
 except Exception:result['inspection']=[]
 try:
  from mapas import monitor
  result['maps']=monitor(api(access,'/sitemaps'))
 except Exception:result['maps']=[]
 return result
if __name__=='__main__':
 os.umask(0o077)
 try:
  access=token()
  if api(access)['permissionLevel'] not in ['siteRestrictedUser','siteFullUser','siteOwner']:raise ValueError()
  sys.path.insert(0,str(here))
  result=report(access)
  p=here/'datos.json';temp=p.with_suffix('.tmp')
  temp.write_text(json.dumps(result,ensure_ascii=False));temp.replace(p)
  print(result['fromDate'],result['toDate'],result['summary'],len(result['page']))
 except err.HTTPError as ex:
  print('Google HTTP',ex.code);raise SystemExit(1)
