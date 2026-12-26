from medicion import *
from unittest.mock import patch
now=dt.datetime(2026,12,25,16)
days=[dict(day=(now-dt.timedelta(days=i)).date().isoformat(),visits=10) for i in range(29,-1,-1)]
cf=dict(at='2026-12-25 16:00',days=days)
events=[['2026-12-24 01:00','Alta','Google','una-nota','cuba',1],['2026-12-24 02:00','Baja','-','','',1],['2026-12-23 02:00','Reactivación','-','','',1],['2026-12-25 13:00','Alta','Facebook','','',1]]
with patch.object(Path,'read_text',return_value=json.dumps(dict(at=cf['at'],events=events))):
 d=conversiones(cf,[],now)
 assert '290</td><td>1</td><td>1</td><td>1</td><td>≈ 0,34 %' in d
 assert '1 de 1 altas' in d and '2 altas · 1 reactivaciones' in d
 assert 'una-nota' in d and 'Facebook' not in d
 for day in days:day['visits']=0
 assert 'Sin base' in conversiones(cf,[],now)
 assert 'pendiente de actualizar' in conversiones(cf,[],now+dt.timedelta(days=3))
print('OK')
