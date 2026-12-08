from fastapi.testclient import TestClient
from app.main import app
from app.security import redact,hash_password,verify_password
from app.simulation import SCENARIOS,generate
from app.rag import embed
from datetime import datetime,timezone
import math

def test_units():
    assert verify_password('strong-test-password',hash_password('strong-test-password'))
    assert 'abc123' not in redact('token=abc123')
    assert abs(math.sqrt(sum(x*x for x in embed('database timeout')))-1)<1e-8
    for key in SCENARIOS:
        t=datetime(2025,1,1,tzinfo=timezone.utc)
        assert generate(key,4,t)==generate(key,4,t)
        assert any(x['level']=='ERROR' for x in generate(key,4,t)['logs'])

def test_end_to_end():
    with TestClient(app) as c:
        def user(email):
            r=c.post('/api/auth/register',json={'email':email,'password':'very-strong-password'}); assert r.status_code==201,r.text; return {'Authorization':'Bearer '+r.json()['access_token']}
        a=user('alice@example.test'); b=user('bob@example.test')
        assert c.get('/api/incidents').status_code==401
        assert c.get('/api/users',headers=a).status_code==403
        assert c.post('/api/auth/login',json={'email':'alice@example.test','password':'very-strong-password'}).status_code==200
        d=c.post('/api/documents',headers=a,files={'file':('private.txt',b'rare confidential pool evidence token=verysecret')}); assert d.status_code==201,d.text; did=d.json()['id']
        assert c.get(f'/api/documents/{did}',headers=b).status_code==404
        assert all(x['document_id']!=did for x in c.get('/api/search?q=rare confidential pool evidence',headers=b).json())
        assert 'verysecret' not in c.get(f'/api/documents/{did}',headers=a).text
        assert c.post('/api/documents',headers=a,files={'file':('bad.exe',b'bad')}).status_code==422
        i=c.post('/api/incidents',headers=a,json={'scenario':'pool_exhaustion','seed':42}); assert i.status_code==201,i.text; iid=i.json()['id']; path=f'/api/incidents/{iid}'
        assert c.get(path,headers=b).status_code==404
        assert c.get(path+'/logs?level=ERROR',headers=a).json()
        assert c.post(path+'/logs',headers=a,files={'file':('extra.json',b'[{"message":"WARN token=secret123"}]')}).json()['added']==1
        assert c.post(path+'/actions',headers=a).status_code==409
        r=c.post(path+'/investigate',headers=a); assert r.status_code==200,r.text; r=r.json(); assert len(r['steps'])==9; assert r['hypotheses'][0]['cause']=='Database connection pool exhaustion'; assert all(x in {e['id'] for e in r['evidence']} for h in r['hypotheses'] for x in h['evidence_ids']); assert any(e['kind']=='document' for e in r['evidence'])
        q=c.post(path+'/assistant',headers=a,json={'question':'Which logs support this?'}); assert q.json()['references']
        action=c.post(path+'/actions',headers=a).json()['id']; ap=f'/api/actions/{action}/decision'; assert c.post(ap,headers=b,json={'approve':True}).status_code==404
        assert c.post(ap,headers=a,json={'approve':True}).status_code==200
        assert c.post(ap,headers=a,json={'approve':True}).status_code==409
        assert c.get(path,headers=a).json()['status']=='resolved'
        for fmt in ['pdf','md','json']:
            res=c.get(path+'/report?format='+fmt,headers=a); assert res.status_code==200; assert res.content
            if fmt=='pdf': assert res.content.startswith(b'%PDF')
        ev=c.post('/api/evaluation',headers=a); assert ev.status_code==200,ev.text; assert ev.json()['results'][-1]['root_cause_accuracy']==1; assert c.get('/api/evaluation',headers=b).json() is None
        assert c.get('/').status_code==200
        assert c.get('/metrics').status_code==200
        import json
        from pathlib import Path
        Path(os.getenv('BENCHMARK_OUT','/tmp/incidentiq-benchmark.json')).write_text(json.dumps(ev.json(),indent=2))
import os
