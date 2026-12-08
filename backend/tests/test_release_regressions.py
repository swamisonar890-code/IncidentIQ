"""Regression tests for concurrent writes and hostile/invalid log inputs."""
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
import json
from fastapi.testclient import TestClient
from app.main import app
from app.security import redact
from test_access_and_scenarios import account


def test_quoted_secrets_and_bearer_redaction():
    text='password="two secret words" token=abc123 Authorization: Bearer xyz789 "api_key": "key with spaces" access_token=hidden'
    cleaned=redact(text)
    for secret in ['two secret words','abc123','xyz789','key with spaces','hidden']:
        assert secret not in cleaned
    assert cleaned.count('[REDACTED]')==5


def test_log_validation_and_timezone_normalization():
    with TestClient(app) as c:
        _,h=account(); i=c.post('/api/incidents',headers=h,json={'scenario':'pool_exhaustion'}).json()['id']; path=f'/api/incidents/{i}'
        def upload(rows): return c.post(path+'/logs',headers=h,files={'file':('extra.json',json.dumps(rows).encode())})
        for invalid in [[],[{'message':'ok','timestamp':'not a date'}],[{'message':None}],[{'message':'  '}]]:
            assert upload(invalid).status_code==422
        assert upload([{'message':'custom password="private value"','timestamp':'2026-01-01T05:30:00+05:30'}]).json()['added']==1
        logs=c.get(path+'/logs',headers=h,params={'q':'custom','start':'2026-01-01T00:00:00Z','end':'2026-01-01T00:00:00Z'}).json()
        assert len(logs)==1 and logs[0]['timestamp']=='2026-01-01T00:00:00+00:00' and 'private value' not in logs[0]['message']


def parallel(n,fn):
    gate=Barrier(n)
    def work(index):
        gate.wait(timeout=10)
        return fn(index)
    with ThreadPoolExecutor(max_workers=n) as executor: return list(executor.map(work,range(n)))


def test_parallel_proposals_and_decisions():
    with TestClient(app) as c:
        _,h=account(); i=c.post('/api/incidents',headers=h,json={'scenario':'pool_exhaustion'}).json()['id']; path=f'/api/incidents/{i}'
        assert c.post(path+'/investigate',headers=h).status_code==200
        results=parallel(6,lambda _:c.post(path+'/actions',headers=h))
        assert all(r.status_code==201 for r in results),[r.text for r in results]
        ids={r.json()['id'] for r in results}; assert len(ids)==1
        a=ids.pop(); results=parallel(4,lambda _:c.post(f'/api/actions/{a}/decision',headers=h,json={'approve':True}))
        assert sorted(r.status_code for r in results)==[200,409,409,409]
        assert c.get(path,headers=h).json()['status']=='resolved'
        assert len(c.get('/api/actions',headers=h).json())==1


def test_parallel_log_uploads_preserve_all_rows():
    with TestClient(app) as c:
        _,h=account(); i=c.post('/api/incidents',headers=h,json={'scenario':'pool_exhaustion'}).json()['id']; path=f'/api/incidents/{i}'
        responses=parallel(5,lambda n:c.post(path+'/logs',headers=h,files={'file':('sample.txt',f'parallel marker {n}'.encode())}))
        assert all(r.status_code==200 for r in responses),[r.text for r in responses]
        logs=c.get(path+'/logs',headers=h,params={'q':'parallel marker'}).json()
        assert len(logs)==5 and len({l['id'] for l in logs})==5
        assert {l['message'] for l in logs}=={f'parallel marker {n}' for n in range(5)}
