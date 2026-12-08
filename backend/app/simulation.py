from datetime import datetime, timezone, timedelta
import random
SERVICES=['gateway','auth','payment','order','inventory','notification','database']
EDGES=[('gateway','auth'),('gateway','order'),('order','payment'),('order','inventory'),('order','notification'),('payment','database'),('auth','database'),('inventory','database')]
# Evidence descriptions are scenario fixtures, never passed as ground truth to investigators.
SCENARIOS={
 'pool_exhaustion':('payment','ConnectionPoolTimeout: all database connections in use','db_pool_used_pct','Database pool tuning','Database connection pool exhaustion','restart'),
 'memory_leak':('order','OutOfMemoryError: heap allocation failed','memory_pct','Heap growth runbook','Memory exhaustion','restart'),
 'api_timeout':('gateway','UpstreamTimeout: request deadline exceeded','latency_ms','Upstream latency runbook','Upstream request timeout','diagnostic'),
 'unavailable':('inventory','ConnectionRefused: upstream service unavailable','error_pct','Service availability runbook','Service unavailable','restart'),
 'failed_deployment':('auth','StartupError: incompatible release schema','error_pct','Release rollback runbook','Incompatible deployment','rollback'),
 'high_cpu':('notification','WorkerOverloaded: CPU saturation','cpu_pct','CPU saturation runbook','CPU saturation','scale'),
 'dependency_failure':('order','DependencyError: inventory request failed','error_pct','Dependency isolation runbook','Dependency failure','diagnostic'),
 'deadlock':('payment','DeadlockDetected: transaction aborted','db_lock_wait_ms','Transaction lock runbook','Database deadlock','diagnostic'),
 'configuration':('auth','ConfigError: required issuer setting invalid','error_pct','Configuration validation runbook','Invalid configuration','rollback'),
 'cascade':('gateway','CircuitBreakerOpen: multiple downstream failures','error_pct','Cascading failure runbook','Cascading dependency failure','diagnostic'),
}
BASE={'cpu_pct':25,'memory_pct':42,'latency_ms':80,'error_pct':0.5,'db_pool_used_pct':35,'db_lock_wait_ms':5}

def now(): return datetime.now(timezone.utc).isoformat()
def generate(key,seed=42,start=None,count=120):
    service,error,metric,_,_,_=SCENARIOS[key]; rng=random.Random(seed)
    start=start or datetime.now(timezone.utc)-timedelta(minutes=20)
    logs=[]; metrics=[]
    for i in range(count):
        t=(start+timedelta(seconds=i*10)).isoformat(); bad=i>=count//2
        s=service if i%3==0 else rng.choice(SERVICES)
        failed=bad and s==service
        logs.append({'id':f'L{i+1}','timestamp':t,'service':s,'level':'ERROR' if failed else 'INFO','message':error if failed else 'Request completed successfully'})
    for i in range(20):
        for s in SERVICES:
            values={k:round(v*rng.uniform(.85,1.15),2) for k,v in BASE.items()}
            if i>=10 and s==service:
                values[metric]=round(rng.uniform(85,99) if metric.endswith('pct') else rng.uniform(1500,3000),2)
                values['error_pct']=round(rng.uniform(12,25),2)
                if metric=='error_pct': values[metric]=round(rng.uniform(55,90),2)
            metrics.append({'id':f'M{i}-{s}','timestamp':(start+timedelta(minutes=i)).isoformat(),'service':s,**values})
    deployments=[{'id':'D1','service':service,'timestamp':(start+timedelta(minutes=8)).isoformat(),'version':'v2.4.1','change':'application release','status':'failed' if key=='failed_deployment' else 'completed'}] if key in ('failed_deployment','configuration') else []
    return {'logs':logs,'metrics':metrics,'deployments':deployments,'synthetic':True}

def corpus():
    for key,(service,error,metric,title,cause,action) in SCENARIOS.items():
        yield title+'.md',service,f'{title}. Symptoms: {error}. Inspect {metric} against the healthy baseline. Hypothesis: {cause}. Verify using independent diagnostics. Suggested sandbox action: {action}. Do not treat correlation as proof.'
