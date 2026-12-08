from types import SimpleNamespace
from fastapi.testclient import TestClient
from sqlalchemy import select
from app.main import app
from app.db import Session,User
from app.simulation import SCENARIOS,generate
from app.investigation import investigate
from app.rag import ingest,search
from app.security import token,hash_password
import pytest, uuid

def account(role='engineer'):
    with Session() as db:
        u=User(email=f'{uuid.uuid4().hex}@example.test',password=hash_password('strong-password-123'),role=role); db.add(u); db.commit(); return u.id,{'Authorization':'Bearer '+token(u)}

@pytest.mark.parametrize('scenario',list(SCENARIOS))
def test_scenario_evidence(scenario):
    with TestClient(app):
        uid,_=account(); service,_,_,_,cause,_=SCENARIOS[scenario]
        with Session() as db:
            r=investigate(db,uid,SimpleNamespace(telemetry=generate(scenario,19),service=service,title='Degradation'),use_llm=False,graph=False)
            assert r['sufficiency']=='corroborated hypothesis'
            assert r['hypotheses'][0]['cause']==cause
            assert len(r['steps'])==9 and r['timeline']

def test_insufficient_evidence():
    with TestClient(app):
        uid,_=account()
        with Session() as db:
            r=investigate(db,uid,SimpleNamespace(telemetry={'logs':[],'metrics':[],'deployments':[]},service='payment',title='Unknown'),use_llm=False,graph=False)
            assert r['hypotheses']==[] and r['sufficiency']=='insufficient evidence' and r['recommendation']=='diagnostic'

def test_permissions_versions_and_roles():
    with TestClient(app) as c:
        uid,admin=account('admin'); _,viewer=account('viewer'); _,eng=account()
        assert c.get('/api/users',headers=admin).status_code==200
        assert c.post('/api/incidents',headers=viewer,json={'scenario':'pool_exhaustion'}).status_code==403
        assert c.post('/api/documents',headers=eng,data={'visibility':'shared'},files={'file':('x.txt',b'shared text')}).status_code==403
        for text in [b'obsolete sentinel qqq',b'current sentinel zzz']:
            r=c.post('/api/documents',headers=admin,data={'visibility':'shared'},files={'file':('versioned.txt',text)}); assert r.status_code==201,r.text
        rows=c.get('/api/search?q=sentinel',headers=viewer).json(); assert any(r['version']==2 for r in rows); assert not any(r['version']==1 for r in rows)
        assert c.get('/api/documents/'+str(r.json()['id']),headers=viewer).status_code==200
        target=next(u['id'] for u in c.get('/api/users',headers=admin).json() if u['role']=='viewer')
        assert c.put(f'/api/users/{target}',headers=admin,json={'role':'engineer'}).status_code==200

def test_stale_approval_and_rejection():
    with TestClient(app) as c:
        _,h=account(); i=c.post('/api/incidents',headers=h,json={'scenario':'deadlock'}).json()['id']; path=f'/api/incidents/{i}'
        assert c.post(path+'/investigate',headers=h).status_code==200
        a=c.post(path+'/actions',headers=h).json()['id']; assert c.post(path+'/investigate',headers=h).status_code==200
        assert c.post(f'/api/actions/{a}/decision',headers=h,json={'approve':True}).status_code==409
        b=c.post(path+'/actions',headers=h).json()['id']; assert c.post(f'/api/actions/{b}/decision',headers=h,json={'approve':False}).json()['status']=='rejected'
        assert c.get(path,headers=h).json()['status']=='open'
        d=c.post(path+'/actions',headers=h).json()['id']; assert c.post(f'/api/actions/{d}/decision',headers=h,json={'approve':True}).json()['status']=='executed'
        assert c.get(path,headers=h).json()['status']=='open'; assert c.post(path+'/resolve',headers=h).status_code==200

def test_dashboard_filters_and_idempotent_proposal():
    with TestClient(app) as c:
        _,h=account(); i=c.post('/api/incidents',headers=h,json={'scenario':'pool_exhaustion','seed':42}).json(); path=f'/api/incidents/{i["id"]}'
        d=c.get('/api/dashboard',headers=h).json(); health={s['name']:s['health'] for s in d['services']}
        assert health['payment']=='degraded' and health['order']=='at risk' and health['gateway']=='at risk' and health['database']=='healthy'
        assert d['mttr_seconds'] is None and d['active']==1
        rows=c.get(path+'/logs',headers=h,params={'service':'payment','level':'ERROR'}).json(); assert rows and all(x['service']=='payment' and x['level']=='ERROR' for x in rows)
        t=rows[0]['timestamp']; filt=c.get(path+'/logs',headers=h,params={'service':'payment','level':'ERROR','start':t,'end':t}).json(); assert filt and all(x['timestamp']==t for x in filt)
        assert c.get(path+'/logs',headers=h,params={'start':'2026-01-02T00:00:00Z','end':'2026-01-01T00:00:00Z'}).status_code==422
        assert c.post(path+'/investigate',headers=h).status_code==200
        a=c.post(path+'/actions',headers=h).json(); b=c.post(path+'/actions',headers=h).json(); assert a['id']==b['id']
        assert c.post(f'/api/actions/{a["id"]}/decision',headers=h,json={'approve':True}).status_code==200
        d=c.get('/api/dashboard',headers=h).json(); assert all(s['health']=='healthy' for s in d['services']) and d['resolved']==1 and d['investigated']==1 and d['mttr_seconds']>=0

def test_version_changed_service_and_login_audit():
    with TestClient(app) as c:
        email=f'{uuid.uuid4().hex}@example.test'; credentials={'email':email,'password':'strong-password-123'}
        r=c.post('/api/auth/register',json=credentials); assert r.status_code==201
        h={'Authorization':'Bearer '+r.json()['access_token']}
        for service,text in [('payment',b'oldversion uniquely obsolete quasar'),('auth',b'newversion uniquely current quasar')]:
            assert c.post('/api/documents',headers=h,data={'service':service},files={'file':('moved.txt',text)}).status_code==201
        rows=c.get('/api/search',headers=h,params={'q':'oldversion quasar','service':'payment'}).json(); assert not any(x['source']=='moved.txt' for x in rows)
        assert c.post('/api/auth/login',json=credentials).status_code==200
        assert any(a['event']=='signed_in' for a in c.get('/api/audit',headers=h).json())
        assert c.get('/app.js').headers['cache-control']=='no-store'
