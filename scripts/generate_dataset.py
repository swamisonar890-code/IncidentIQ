"""Synthetic historical and evaluation splits. Labels are never read by the application."""
import sys,json,argparse
from pathlib import Path
from datetime import datetime,timedelta,timezone
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'backend'))
from app.simulation import SCENARIOS,generate,corpus,SERVICES,EDGES

def main():
    p=argparse.ArgumentParser(); p.add_argument('--output',type=Path,default=Path('datasets')); args=p.parse_args(); out=args.output; out.mkdir(parents=True,exist_ok=True)
    for d in ['knowledge','evaluation']: (out/d).mkdir(exist_ok=True)
    base=datetime(2025,1,1,tzinfo=timezone.utc); keys=list(SCENARIOS); deployments=[]
    with (out/'logs.jsonl').open('w') as logs,(out/'metrics.jsonl').open('w') as metrics,(out/'historical_incidents.jsonl').open('w') as incidents:
        for i in range(110):
            key=keys[i%10]; t=base+timedelta(days=i); service=SCENARIOS[key][0]; telemetry=generate(key,1000+i,t); ident=f'H{i:03}'
            for l in telemetry['logs']: logs.write(json.dumps({'incident_id':ident,**l})+'\n')
            for m in telemetry['metrics']: metrics.write(json.dumps({'incident_id':ident,**m})+'\n')
            incidents.write(json.dumps({'id':ident,'service':service,'start':t.isoformat(),'synthetic':True,'cause':SCENARIOS[key][4]})+'\n')
            deployments.append({'incident_id':ident,'service':service,'timestamp':(t-timedelta(hours=1)).isoformat(),'version':f'v1.{i//10}.{i%10}','synthetic':True,'status':'completed'}); deployments.extend({'incident_id':ident,**x} for x in telemetry['deployments'])
    (out/'deployments.json').write_text(json.dumps(deployments,indent=2)); (out/'topology.json').write_text(json.dumps({'services':SERVICES,'edges':EDGES}))
    for name,service,text in corpus(): (out/'knowledge'/('runbook-'+name)).write_text(text)
    for j in range(12):
        service=SERVICES[j%7]; (out/'knowledge'/f'runbook-operational-{j:02}.md').write_text(f'# Operational procedure {j+1}: {service}\nCapture baseline metrics, examine request failures, record affected dependencies, request a second operator review and verify recovery in a sandbox.')
    for j in range(35):
        service=SERVICES[j%7]; topic=['health checks','latency budgets','deployment gates','logging','dependency contracts'][j%5]; (out/'knowledge'/f'doc-{j:02}.md').write_text(f'# {service}: {topic}\nSynthetic service documentation. Track timestamped measurements, compare a healthy baseline with observed behavior and record evidence references. Service dependencies: '+', '.join(b for a,b in EDGES if a==service))
    with (out/'evaluation'/'observations.jsonl').open('w') as obs,(out/'evaluation'/'labels.jsonl').open('w') as labels:
        for j in range(50):
            key=keys[j%10]; v=SCENARIOS[key]; ident=f'E{j:03}'; obs.write(json.dumps({'id':ident,'service':v[0],'telemetry':generate(key,j,base+timedelta(days=500+j))})+'\n'); labels.write(json.dumps({'id':ident,'expected_cause':v[4],'relevant_source':v[3]+'.md'})+'\n')
    print('Generated 13,200 logs, 110 historical incidents, 35 docs, 22 runbooks,',len(deployments),'deployments, 50 evaluation cases')
if __name__=='__main__': main()
