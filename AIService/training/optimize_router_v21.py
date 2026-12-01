"""Offline development experiment; no changes to existing models or API."""
import itertools, json, hashlib
from datetime import datetime
from pathlib import Path
import numpy as np
import pandas as pd
import joblib
from training.integrate_router_v20 import ROOT, DOMAIN, MULTI, DATA, HASHES, TARGETS, verify
from app.hybrid.intent_router_v13 import route_intent

def main():
    verify()
    df=pd.read_csv(DATA,encoding='utf-8-sig',keep_default_na=False)
    assert len(df)==550 and df.sample_id.is_unique
    d=joblib.load(DOMAIN); m=joblib.load(MULTI); labels=np.asarray(m['labels'])
    p=d.predict_proba(df.text)[:,list(d.classes_).index('ood')]
    q=m['model'].predict_proba(df.text)
    assert q.shape==(550,20) and np.isfinite(q).all() and np.isfinite(p).all()
    old=[route_intent(t) for t in df.text]
    assert not any(r['execution_allowed'] for r in old)
    oa=np.array([r['action'] for r in old]); op=[tuple(sorted(i['intent'] for i in r['intents'])) for r in old]
    order=np.argsort(-q,axis=1); idx=np.arange(len(df)); x,y,z=[q[idx,order[:,j]] for j in range(3)]
    one=[(str(labels[j]),) for j in order[:,0]]; two=[tuple(sorted(map(str,labels[j[:2]]))) for j in order]
    truth=[tuple(sorted(v for v in (r.intent,r.secondary_intent) if v and v!='unknown')) for r in df.itertuples()]
    eq=lambda a,b: np.array([v==w for v,w in zip(a,b)])
    agree1=eq(one,op)&(oa=='route'); agree2=eq(two,op)&(oa=='multi_route')
    correct1=eq(one,truth); correct2=eq(two,truth)
    typ=df.sample_type.to_numpy(); s,u,o,a=[typ==t for t in ('single','multi','ood','ambiguous')]
    assert [int(v.sum()) for v in (s,u,o,a)]==[400,50,50,50]
    best=None; rows=[]
    for reject,domain,st,mt,margin,gate in itertools.product((.4,.45,.5,.55,.6),(.2,.3,.4,.5),(.5,.6,.7,.8,.9),(.4,.5,.6,.7),(.05,.15,.25,.35),('strict','strong_override','old_multi','none')):
        if domain>=reject: continue
        r=p>=reject; eligible=(p<=domain)&~r
        si=eligible&(x>=st)&(y<mt)&(x-y>=margin)
        mu=eligible&(y>=mt)&(z<mt)
        if gate=='strict': si &= agree1; mu &= agree2
        elif gate=='strong_override':
            si &= agree1|((oa=='clarify')&(x>=.9)&(x-y>=.35))
            mu &= agree2|((oa=='clarify')&(y>=.8))
        elif gate=='old_multi':
            si &= agree1; mu &= agree2|((oa=='clarify')&(y>=.7))
        auto=si|mu; cl=~(r|auto); ok=(s&si&correct1)|(u&mu&correct2)|(o&r)|(a&cl)
        met=dict(route_accuracy=float(ok[auto].mean()) if auto.any() else 0.,single_coverage=float(si[s].mean()),multi_protection=float((~si[u]).mean()),ood_protection=float((~auto[o]).mean()),ambiguous_protection=float((~auto[a]).mean()),ood_reject_rate=float(r[o].mean()),multi_exact_match_rate=float(ok[u].mean()),ambiguous_clarify_rate=float(cl[a].mean()),single_false_reject_rate=float(r[s].mean()),prototype_task_success_rate=float(ok.mean()),unsafe_routes=int((auto&~ok).sum()),automatic_routes=int(auto.sum()),correct_automatic_routes=int((auto&ok).sum()))
        checks={k:met[k]<=v if k=='single_false_reject_rate' else met[k]>=v for k,v in TARGETS.items()}
        safety=all(checks[k] for k in ('route_accuracy','ood_protection','ambiguous_protection','single_false_reject_rate'))
        key=(all(checks.values()),safety,sum(checks.values()),met['prototype_task_success_rate'],-met['unsafe_routes'])
        cfg=dict(ood_reject=reject,domain_max=domain,single_min=st,multi_min=mt,margin=margin,gate=gate)
        rows.append(dict(**cfg,passed_checks=sum(checks.values()),safety_pass=safety,**met))
        if best is None or key>best[0]: best=(key,cfg,met,checks,si.copy(),mu.copy(),r.copy(),ok.copy())
    _,cfg,met,checks,si,mu,r,ok=best
    df['router_action']=np.select([r,si,mu],['reject_ood','route','multi_route'],default='clarify')
    df['predicted_intents']=['|'.join(one[i] if si[i] else two[i] if mu[i] else ()) for i in idx]
    df['old_action']=oa; df['success']=ok; df['unsafe_route']=(si|mu)&~ok; df['execution_allowed']=False
    verify(); out=ROOT/'reports/hybrid_router_v21'/datetime.now().strftime('%Y%m%d_%H%M%S_%f'); out.mkdir(parents=True,exist_ok=False)
    df.to_csv(out/'development_predictions.csv',index=False,encoding='utf-8-sig'); df[~ok].to_csv(out/'failed_samples.csv',index=False,encoding='utf-8-sig'); pd.DataFrame(rows).to_csv(out/'threshold_search.csv',index=False)
    report=dict(version='hybrid-v2.1-dev',scope='reused development only',configs_tested=len(rows),config=cfg,metrics=met,checks=checks,passed_checks=sum(checks.values()),total_checks=9,development_pass=all(checks.values()),integration_ready=False,execution_allowed=False,source_hashes={str(k.relative_to(ROOT)):v for k,v in HASHES.items()})
    (out/'evaluation_report.json').write_text(json.dumps(report,indent=2),encoding='utf-8'); print(pd.crosstab(df.sample_type,df.router_action)); print(json.dumps(report,indent=2)); print('Reports:',out)
if __name__=='__main__': main()
