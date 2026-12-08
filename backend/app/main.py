import io, os, re, json, csv, time, logging
from datetime import datetime, timezone
from pathlib import Path
from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends, HTTPException, UploadFile, File, Form, Query, Request
from fastapi.responses import Response, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from prometheus_client import Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST
from .db import Base,engine,db_session,User,Incident,Document,Chunk,Action,Audit,Evaluation
from .security import hash_password,verify_password,token,current_user,engineer,redact,Limiter
from .simulation import SERVICES, EDGES, SCENARIOS, generate, corpus, now
from .rag import ingest,extract,search,permitted
from .investigation import investigate
from .evaluation import benchmark

@asynccontextmanager
async def lifespan(app):
    if os.getenv('AUTO_CREATE_SCHEMA','1')=='1': Base.metadata.create_all(engine)
    yield
app=FastAPI(title='IncidentIQ',version='0.2.0',lifespan=lifespan)
limiter=Limiter(); requests=Counter('incidentiq_requests_total','HTTP requests',['method','status']); latency=Histogram('incidentiq_request_seconds','Request latency')
@app.middleware('http')
async def middleware(request:Request,call_next):
    start=time.monotonic()
    if request.url.path.startswith('/api/') and not limiter.allow((request.client.host if request.client else 'local',request.url.path.startswith('/api/auth/')),30 if request.url.path.startswith('/api/auth/') else 240):
        response=JSONResponse({'detail':'Rate limit exceeded'},429)
    else: response=await call_next(request)
    requests.labels(request.method,str(response.status_code)).inc(); latency.observe(time.monotonic()-start)
    response.headers['X-Content-Type-Options']='nosniff'; response.headers['X-Frame-Options']='DENY'; response.headers['Referrer-Policy']='no-referrer'
    if request.url.path.startswith('/api/') or request.url.path in ('/','/app.js','/style.css'): response.headers['Cache-Control']='no-store'
    return response
@app.get('/health')
def health(): return {'status':'ok'}
@app.get('/metrics',include_in_schema=False)
def metrics(): return Response(generate_latest(),media_type=CONTENT_TYPE_LATEST)
class Credentials(BaseModel):
    email:str=Field(min_length=3,max_length=254)
    password:str=Field(min_length=12,max_length=128)
class Simulation(BaseModel):
    scenario:str
    seed:int=Field(default=42,ge=0,le=2**31-1)
class Question(BaseModel): question:str=Field(min_length=2,max_length=1000)
class Decision(BaseModel): approve:bool
class Role(BaseModel): role:str

def audit(db,u,event,detail): db.add(Audit(actor=u.id,event=event,detail=detail,created=now()))
def incident(db,u,i):
    item=db.scalar(select(Incident).where(Incident.id==i,Incident.owner==u.id))
    if not item: raise HTTPException(404,'Incident not found')
    return item
def lock_incident(db,u,i):
    # Acquire a write lock before reading mutable incident state. The no-op UPDATE
    # serializes writers on SQLite and takes a row-level lock on PostgreSQL.
    changed=db.execute(update(Incident).where(Incident.id==i,Incident.owner==u.id).values(status=Incident.status)).rowcount
    if not changed: raise HTTPException(404,'Incident not found')
    return db.scalar(select(Incident).where(Incident.id==i,Incident.owner==u.id).execution_options(populate_existing=True))
def brief(i): return {k:getattr(i,k) for k in ['id','title','service','severity','status','created','resolved']}
def full(i): return {**brief(i),'telemetry':i.telemetry,'investigation':i.investigation}
def docinfo(d): return {k:getattr(d,k) for k in ['id','name','service','version','visibility']}
def actioninfo(a): return {k:getattr(a,k) for k in ['id','incident_id','kind','status','result']}
@app.post('/api/auth/register',status_code=201)
def register(data:Credentials,db:Session=Depends(db_session)):
    email=data.email.strip().lower()
    if not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+',email): raise HTTPException(422,'Invalid email')
    u=User(email=email,password=hash_password(data.password),role='engineer'); db.add(u)
    try:
        db.flush()
        for name,service,text in corpus(): ingest(db,u.id,name,text,service)
        audit(db,u,'registered','Account created'); db.commit()
    except IntegrityError: db.rollback(); raise HTTPException(409,'Account already exists')
    return {'access_token':token(u),'role':u.role,'email':u.email}
@app.post('/api/auth/login')
def login(data:Credentials,db:Session=Depends(db_session)):
    u=db.scalar(select(User).where(User.email==data.email.strip().lower()))
    if not u or not verify_password(data.password,u.password): raise HTTPException(401,'Invalid credentials')
    audit(db,u,'signed_in','Account signed in'); db.commit()
    return {'access_token':token(u),'role':u.role,'email':u.email}
@app.get('/api/me')
def me(u=Depends(current_user)): return {'email':u.email,'role':u.role,'id':u.id}
@app.get('/api/scenarios')
def scenarios(u=Depends(current_user)): return [{'key':k,'service':v[0],'label':k.replace('_',' ').title()} for k,v in SCENARIOS.items()]
@app.post('/api/incidents',status_code=201)
def simulate(data:Simulation,u=Depends(engineer),db:Session=Depends(db_session)):
    if data.scenario not in SCENARIOS: raise HTTPException(422,'Unknown scenario')
    service=SCENARIOS[data.scenario][0]; i=Incident(owner=u.id,title=f'{service.title()} service degradation',service=service,severity='SEV-2',status='open',created=now(),telemetry=generate(data.scenario,data.seed)); db.add(i); db.flush(); audit(db,u,'simulation',str(i.id)); db.commit(); return full(i)
@app.get('/api/incidents')
def incidents(u=Depends(current_user),db:Session=Depends(db_session)): return [brief(i) for i in db.scalars(select(Incident).where(Incident.owner==u.id).order_by(Incident.id.desc())).all()]
@app.get('/api/incidents/{i}')
def detail(i:int,u=Depends(current_user),db:Session=Depends(db_session)): return full(incident(db,u,i))
@app.post('/api/incidents/{i}/investigate')
def run(i:int,u=Depends(engineer),db:Session=Depends(db_session)):
    item=lock_incident(db,u,i)
    if item.status!='open': raise HTTPException(409,'Incident is resolved')
    result=investigate(db,u.id,item); item.investigation=result; db.execute(update(Action).where(Action.incident_id==i,Action.status=='pending').values(status='rejected',result='Invalidated by new investigation')); audit(db,u,'investigation',str(i)); db.commit(); return result
@app.get('/api/incidents/{i}/logs')
def logs(i:int,level:str='',service:str='',q:str=Query('',max_length=1000),start:datetime|None=None,end:datetime|None=None,u=Depends(current_user),db:Session=Depends(db_session)):
    def utc(t): return t.replace(tzinfo=timezone.utc) if t.tzinfo is None else t.astimezone(timezone.utc)
    if start and end and utc(start)>utc(end): raise HTTPException(422,'Start time must precede end time')
    def matches(x):
        if (level and x['level']!=level) or (service and x['service']!=service) or q.lower() not in x['message'].lower(): return False
        if start or end:
            try: t=utc(datetime.fromisoformat(x['timestamp']))
            except (ValueError,TypeError): return False
            return (not start or t>=utc(start)) and (not end or t<=utc(end))
        return True
    return [x for x in incident(db,u,i).telemetry['logs'] if matches(x)]
@app.post('/api/incidents/{i}/logs')
def upload_logs(i:int,file:UploadFile=File(...),u=Depends(engineer),db:Session=Depends(db_session)):
    raw=file.file.read(1_000_001)
    if len(raw)>1_000_000: raise HTTPException(413,'File too large')
    item=lock_incident(db,u,i)
    if item.status!='open': raise HTTPException(409,'Incident is resolved')
    try:
        s=raw.decode('utf-8-sig'); ext=(file.filename or '').rsplit('.',1)[-1].lower()
        if ext=='json': rows=json.loads(s)
        elif ext=='csv': rows=list(csv.DictReader(io.StringIO(s)))
        elif ext in ('txt','log'): rows=[{'message':x} for x in s.splitlines() if x.strip()]
        else: raise ValueError('Unsupported format')
        if not isinstance(rows,list) or not 1<=len(rows)<=5000: raise ValueError('Expected 1 to 5000 log rows')
        existing=item.telemetry['logs']; added=[]
        if len(existing)+len(rows)>10000: raise HTTPException(413,'Incident log capacity exceeded (10000 rows)')
        for n,r in enumerate(rows):
            if not isinstance(r,dict) or not isinstance(r.get('message'),str) or not r['message'].strip(): raise ValueError('Expected nonempty log message')
            stamp=datetime.fromisoformat(r.get('timestamp') or now())
            stamp=stamp.replace(tzinfo=timezone.utc) if stamp.tzinfo is None else stamp.astimezone(timezone.utc)
            msg=redact(r['message'])[:2000]; level=str(r.get('level','ERROR' if re.search(r'error|exception|fail',msg,re.I) else 'WARN' if 'warn' in msg.lower() else 'INFO')).upper()
            service=str(r.get('service',item.service)); added.append({'id':f'L{len(existing)+n+1}','message':msg,'level':level if level in ['ERROR','WARN','INFO'] else 'INFO','service':service if service in SERVICES else item.service,'timestamp':stamp.isoformat()})
    except (ValueError,KeyError,TypeError,AttributeError) as e: raise HTTPException(422,'Invalid log file') from e
    item.telemetry={**item.telemetry,'logs':existing+added}; item.investigation=None; db.execute(update(Action).where(Action.incident_id==i,Action.status=='pending').values(status='rejected',result='Invalidated by updated evidence')); audit(db,u,'logs_uploaded',str(i)); db.commit(); return {'added':len(added)}
@app.get('/api/documents')
def documents(u=Depends(current_user),db:Session=Depends(db_session)): return [docinfo(d) for d in db.scalars(select(Document).where(permitted(u.id)).order_by(Document.id.desc()))]
@app.post('/api/documents',status_code=201)
def upload(file:UploadFile=File(...),service:str=Form('all'),visibility:str=Form('private'),u=Depends(engineer),db:Session=Depends(db_session)):
    if service not in SERVICES+['all'] or visibility not in ['private','shared']: raise HTTPException(422,'Invalid metadata')
    if visibility=='shared' and u.role!='admin': raise HTTPException(403,'Only admins may share documents')
    raw=file.file.read(2_000_001)
    if len(raw)>2_000_000: raise HTTPException(413,'File too large')
    name=Path((file.filename or 'document.txt').replace(chr(92),'/')).name[:180]
    try: d=ingest(db,u.id,name,extract(name,raw),service,visibility); audit(db,u,'document_uploaded',str(d.id)); db.commit()
    except IntegrityError: db.rollback(); raise HTTPException(409,'Version conflict; retry')
    except Exception as e:
        db.rollback(); logging.getLogger(__name__).warning('Document ingestion failed: %s',type(e).__name__); raise HTTPException(422,'Unable to ingest document') from e
    return docinfo(d)
@app.get('/api/documents/{id}')
def document(id:int,u=Depends(current_user),db:Session=Depends(db_session)):
    d=db.scalar(select(Document).where(Document.id==id,permitted(u.id)))
    if not d: raise HTTPException(404,'Document not found')
    return {**docinfo(d),'chunks':[{'id':f'C{c.id}','text':c.text} for c in db.scalars(select(Chunk).where(Chunk.document_id==id).order_by(Chunk.position))]}
@app.get('/api/search')
def retrieve(q:str=Query(min_length=2,max_length=1000),service:str|None=None,u=Depends(current_user),db:Session=Depends(db_session)): return search(db,u.id,redact(q),service)
@app.post('/api/incidents/{i}/assistant')
def assistant(i:int,data:Question,u=Depends(current_user),db:Session=Depends(db_session)):
    item=incident(db,u,i); result=item.investigation
    if not result: raise HTTPException(409,'Run investigation first')
    q=redact(data.question).lower(); terms=set(re.findall(r'\w+',q)); ev=sorted(result['evidence'],key=lambda e:-len(terms&set(re.findall(r'\w+',e['text'].lower()))))
    if any(w in q for w in ['deploy','changed','release']): ev=[e for e in ev if e['kind']=='deployment']
    elif any(w in q for w in ['log','exception']): ev=[e for e in ev if e['kind']=='log']
    elif any(w in q for w in ['runbook','prevent','procedure']): ev=[e for e in ev if e['kind']=='document']
    else: ev=ev[:5]
    return {'answer':('Evidence from this investigation: '+ '; '.join(e['text'][:220] for e in ev[:4])) if ev else 'No matching evidence in this incident.','references':[e['id'] for e in ev[:4]],'mode':'extractive evidence assistant'}
@app.get('/api/actions')
def actions(u=Depends(current_user),db:Session=Depends(db_session)): return [actioninfo(a) for a in db.scalars(select(Action).where(Action.owner==u.id).order_by(Action.id.desc()))]
@app.post('/api/incidents/{i}/actions',status_code=201)
def propose(i:int,u=Depends(engineer),db:Session=Depends(db_session)):
    item=lock_incident(db,u,i)
    if not item.investigation or item.status!='open': raise HTTPException(409,'Open investigated incident required')
    pending=db.scalar(select(Action).where(Action.incident_id==i,Action.owner==u.id,Action.status=='pending'))
    if pending: return actioninfo(pending)
    a=Action(incident_id=i,owner=u.id,kind=item.investigation['recommendation']); db.add(a); db.flush(); audit(db,u,'action_proposed',str(a.id)); db.commit(); return actioninfo(a)
@app.post('/api/actions/{id}/decision')
def decide(id:int,data:Decision,u=Depends(engineer),db:Session=Depends(db_session)):
    a=db.scalar(select(Action).where(Action.id==id,Action.owner==u.id))
    if not a: raise HTTPException(404,'Action not found')
    item=lock_incident(db,u,a.incident_id)
    db.refresh(a)
    status='executed' if data.approve else 'rejected'
    if data.approve and item.status!='open': raise HTTPException(409,'Incident already resolved')
    result='Sandbox diagnostic recorded; human verification needed' if a.kind=='diagnostic' else 'Sandbox state transition recorded; no infrastructure contacted'
    if not data.approve: result='Rejected by operator'
    changed=db.execute(update(Action).where(Action.id==id,Action.status=='pending').values(status=status,result=result)).rowcount
    if not changed: raise HTTPException(409,'Action already decided')
    if data.approve and a.kind!='diagnostic':
        changed_incident=db.execute(update(Incident).where(Incident.id==item.id,Incident.status=='open').values(status='resolved',resolved=now())).rowcount
        if not changed_incident: db.rollback(); raise HTTPException(409,'Incident already resolved')
        db.execute(update(Action).where(Action.incident_id==item.id,Action.status=='pending').values(status='rejected',result='Incident already resolved'))
    audit(db,u,'action_'+status,str(id)); db.commit(); db.refresh(a); return actioninfo(a)
@app.post('/api/incidents/{i}/resolve')
def resolve(i:int,u=Depends(engineer),db:Session=Depends(db_session)):
    item=lock_incident(db,u,i)
    if item.status!='open' or not item.investigation: raise HTTPException(409,'Open investigated incident required')
    item.status='resolved'; item.resolved=now(); db.execute(update(Action).where(Action.incident_id==i,Action.status=='pending').values(status='rejected',result='Incident manually resolved')); audit(db,u,'manual_resolution',str(i)); db.commit(); return brief(item)
@app.get('/api/incidents/{i}/report')
def report(i:int,format:str='md',u=Depends(current_user),db:Session=Depends(db_session)):
    item=incident(db,u,i); r=item.investigation
    if not r: raise HTTPException(409,'Run investigation first')
    data={'incident':brief(item),'investigation':r,'resolution':[actioninfo(a) for a in db.scalars(select(Action).where(Action.incident_id==i,Action.owner==u.id))],'impact':'Synthetic service degradation; business impact not measured'}
    lines=[f'# IncidentIQ | Incident {i}',f'{item.title} | {item.severity} | {item.status}',f'Created: {item.created}; resolved: {item.resolved or "not resolved"}',data['impact'],f'Evidence assessment: {r["sufficiency"]}','## Hypotheses (not confirmed)']+[f'- {h["cause"]} [{", ".join(h["evidence_ids"])}] — {h["verification"]}' for h in r['hypotheses']]+['## Timeline']+[f'- {t["timestamp"]}: {t["event"]} [{t["source"]}]' for t in r.get('timeline',[])]+['## Evidence']+[f'- [{e["id"]}] {e["source"]}: {e["text"]}' for e in r['evidence']]+['## Resolution and follow-up',str(data['resolution']),f'Recommended action: {r["recommendation"]}. Validate in sandbox; monitor recurrence.',r['limitations']]
    if format=='json': content=json.dumps(data,indent=2).encode(); media='application/json'
    elif format=='md': content='\n\n'.join(lines).encode(); media='text/markdown'
    elif format=='pdf':
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
        from reportlab.lib.styles import getSampleStyleSheet
        from xml.sax.saxutils import escape
        out=io.BytesIO(); styles=getSampleStyleSheet(); SimpleDocTemplate(out).build([p for line in lines for p in (Paragraph(escape(line),styles['BodyText']),Spacer(1,8))]); content=out.getvalue(); media='application/pdf'
    else: raise HTTPException(422,'Unsupported report format')
    return Response(content,media_type=media,headers={'Content-Disposition':f'attachment; filename="incident-{i}.{format}"'})
@app.get('/api/dashboard')
def dashboard(u=Depends(current_user),db:Session=Depends(db_session)):
    items=list(db.scalars(select(Incident).where(Incident.owner==u.id).order_by(Incident.id.desc())))
    active=[i for i in items if i.status=='open']; failed={i.service for i in active}; impacted=set(failed)
    while True:
        before=len(impacted); impacted.update(a for a,b in EDGES if b in impacted)
        if len(impacted)==before: break
    latest=items[0].telemetry if items else {'metrics':[],'deployments':[]}
    durations=[(datetime.fromisoformat(i.resolved)-datetime.fromisoformat(i.created)).total_seconds() for i in items if i.resolved]
    return {'services':[{'name':s,'health':'degraded' if s in failed else 'at risk' if s in impacted else 'healthy'} for s in SERVICES],'edges':EDGES,'active':len(active),'resolved':len(items)-len(active),'investigated':sum(i.investigation is not None for i in items),'mttr_seconds':round(sum(durations)/len(durations),1) if durations else None,'incidents':[brief(i) for i in items],'metrics':latest['metrics'],'deployments':latest['deployments']}
@app.post('/api/evaluation')
def evaluate(u=Depends(engineer),db:Session=Depends(db_session)):
    result=benchmark(db,u.id); db.add(Evaluation(owner=u.id,result=result)); db.commit(); return result
@app.get('/api/evaluation')
def evaluations(u=Depends(current_user),db:Session=Depends(db_session)):
    e=db.scalar(select(Evaluation).where(Evaluation.owner==u.id).order_by(Evaluation.id.desc())); return e.result if e else None
@app.get('/api/audit')
def audits(u=Depends(current_user),db:Session=Depends(db_session)): return [{'event':a.event,'detail':a.detail,'created':a.created} for a in db.scalars(select(Audit).where(Audit.actor==u.id).order_by(Audit.id.desc()).limit(100))]
@app.get('/api/users')
def users(u=Depends(current_user),db:Session=Depends(db_session)):
    if u.role!='admin': raise HTTPException(403,'Admin required')
    return [{'id':x.id,'email':x.email,'role':x.role} for x in db.scalars(select(User))]
@app.put('/api/users/{id}')
def set_role(id:int,data:Role,u=Depends(current_user),db:Session=Depends(db_session)):
    if u.role!='admin': raise HTTPException(403,'Admin required')
    if data.role not in ['admin','engineer','viewer'] or id==u.id: raise HTTPException(422,'Invalid role change')
    x=db.get(User,id)
    if not x: raise HTTPException(404,'User not found')
    x.role=data.role; audit(db,u,'role_changed',str(id)); db.commit(); return {'role':x.role}
static=Path(os.getenv('FRONTEND_DIR',str(Path(__file__).resolve().parents[2]/'frontend'/'public')))
if static.is_dir(): app.mount('/',StaticFiles(directory=static,html=True),name='frontend')
