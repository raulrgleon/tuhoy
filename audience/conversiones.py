import datetime as dt,json,os,subprocess
from zoneinfo import ZoneInfo
from pathlib import Path
tz=ZoneInfo('America/Chicago')
now=dt.datetime.now(tz)
start=(now-dt.timedelta(days=65)).strftime('%Y-%m-%d')
# The query never selects an address, member ID, referring URL or free-form UTM value.
sql=f"""
START TRANSACTION READ ONLY;
WITH initial AS (
 SELECT member_id, MIN(created_at) AS first_date FROM members_subscribe_events WHERE subscribed=1 GROUP BY member_id
), events AS (
 SELECT DATE_FORMAT(s.created_at,'%Y-%m-%d %H:%i:00') AS moment,
 CASE WHEN s.subscribed=0 THEN 'Baja' WHEN s.created_at=i.first_date THEN 'Alta' ELSE 'Reactivación' END AS kind,
 CASE WHEN s.created_at!=i.first_date OR s.subscribed=0 THEN '-'
 WHEN LOWER(COALESCE(NULLIF(c.utm_source,''),c.referrer_source)) IN ('google','google.com','google search') THEN 'Google'
 WHEN LOWER(COALESCE(NULLIF(c.utm_source,''),c.referrer_source)) IN ('facebook','facebook.com','fb') THEN 'Facebook'
 WHEN LOWER(COALESCE(NULLIF(c.utm_source,''),c.referrer_source)) IN ('instagram','twitter','x','threads','youtube','whatsapp','tiktok') THEN 'Otras redes'
 WHEN COALESCE(c.utm_source,c.referrer_source,'')='' THEN 'Sin atribución' ELSE 'Otras fuentes' END AS canal,
 COALESCE(p.slug,'') AS article, COALESCE(t.slug,'') AS topic
 FROM members_subscribe_events s LEFT JOIN initial i ON i.member_id=s.member_id
 LEFT JOIN members_created_events c ON c.member_id=s.member_id AND s.created_at=i.first_date AND s.subscribed=1 AND ABS(TIMESTAMPDIFF(MINUTE,c.created_at,s.created_at))<=60
 LEFT JOIN posts p ON p.id=c.attribution_id AND c.attribution_type='post' AND p.status='published' AND p.visibility='public'
 LEFT JOIN posts_tags pt ON pt.post_id=p.id AND pt.sort_order=0
 LEFT JOIN tags t ON t.id=pt.tag_id AND t.visibility='public'
 WHERE s.created_at>='{start}'
)
SELECT moment,kind,canal,article,topic,COUNT(*) FROM events GROUP BY 1,2,3,4,5;
COMMIT;
"""
out=subprocess.run(['/usr/bin/docker','exec','-i',os.environ['TUHOY_MYSQL_CONTAINER'],'sh','-c','export MYSQL_PWD="$MYSQL_PASSWORD"; exec mysql --default-character-set=utf8mb4 -u"$MYSQL_USER" "$MYSQL_DATABASE" -N -B'],input=sql,capture_output=True,text=True,timeout=30,check=True)
rows=[]
for line in out.stdout.splitlines():
 stamp,k,c,a,t,n=line.split('\t')
 local=dt.datetime.fromisoformat(stamp).replace(tzinfo=dt.timezone.utc).astimezone(tz)
 rows.append([local.strftime('%Y-%m-%d %H:%M'),k,c,a,t,int(n)])
p=Path('/var/lib/tuhoy-conversiones/resumen.json')
tmp=p.with_suffix('.tmp')
tmp.write_text(json.dumps(dict(at=now.strftime('%Y-%m-%d %H:%M'),events=rows)))
tmp.chmod(0o640);tmp.replace(p)
