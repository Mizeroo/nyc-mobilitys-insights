import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from app.__main__ import app
def test_health_endpoint():
    client=app.test_client();r=client.get('/api/health')
    assert r.status_code==200 and r.json['status']=='ok'
