from types import SimpleNamespace
from time import perf_counter
from .simulation import SCENARIOS,generate
from .rag import search
from .investigation import investigate

def benchmark(db,owner):
    results=[]
    for mode in ('vector','hybrid','agentic'):
        hits=precision=rr=correct=valid=claims=0; start=perf_counter()
        for key,(service,error,metric,title,cause,action) in SCENARIOS.items():
            for seed in range(5):
                telemetry=generate(key,seed); query=' '.join(sorted({l['message'] for l in telemetry['logs'] if l['level']=='ERROR' and l['service']==service}))
                docs=search(db,owner,query,service,5,'vector' if mode=='vector' else 'hybrid'); positions=[j+1 for j,d in enumerate(docs) if d['source']==title+'.md']; hits+=bool(positions); precision+=len(positions)/5; rr+=1/min(positions) if positions else 0
                if mode=='agentic':
                    r=investigate(db,owner,SimpleNamespace(telemetry=telemetry,service=service,title='Service degradation'),use_llm=False,graph=False); correct+=bool(r['hypotheses'] and r['hypotheses'][0]['cause']==cause); ids={e['id'] for e in r['evidence']}
                    for h in r['hypotheses']: claims+=1; valid+=bool(h['evidence_ids']) and all(i in ids for i in h['evidence_ids'])
        results.append({'mode':mode,'scenarios':50,'recall_at_5':hits/50,'precision_at_5':round(precision/50,8),'mrr':rr/50,'root_cause_accuracy':correct/50 if mode=='agentic' else None,'citation_id_validity':valid/claims if claims else None,'mean_latency_ms':round((perf_counter()-start)*1000/50,2)})
    return {'results':results,'limitations':'Synthetic known-signature cases, not independent generalization; citation ID validity is not semantic faithfulness. Standalone LLM and answer-level comparisons not run.'}
