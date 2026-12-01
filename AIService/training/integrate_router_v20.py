"""Development-only router integration; no database execution."""
import hashlib, json, itertools
from pathlib import Path
from datetime import datetime
import joblib
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parents[1]
DOMAIN=ROOT/'reports/domain_v20/20261201_064350_932521/model.joblib'
MULTI=ROOT/'reports/multilabel_v20/20261201_064714_713665/model.joblib'
DATA=ROOT/'data/benchmark/intent_independent/final/frozen/final.csv'
HASHES={DOMAIN:'879281cb157f3cb536e0052d6d287db1ae185f55488c3bd8e3e057d94975f53b',MULTI:'3903fcd33216dd1b10c698297148c6140f232f1208ae8f7da6f44e22d5a9012d',DATA:'22564ac6bd7d13794e43e16dab2031eb41f7406afb3519bf49ea8dd1cf1a4b89'}
TARGETS={'route_accuracy':.95,'single_coverage':.70,'multi_protection':.90,'ood_protection':.95,'ambiguous_protection':.90,'ood_reject_rate':.90,'multi_exact_match_rate':.70,'ambiguous_clarify_rate':.90,'single_false_reject_rate':.05}
def verify():
    for p,h in HASHES.items():
        if hashlib.sha256(p.read_bytes()).hexdigest()!=h: raise ValueError(f'Hash mismatch: {p}')
def decide(ood, scores, labels, cfg):
    reject, domain, single, multi, margin=cfg
    if ood>=reject: return 'reject_ood', ()
    if ood>domain: return 'clarify', ()
    order=np.argsort(-scores); a,b,c=order[:3]
    if scores[b]>=multi:
        if scores[c]>=multi: return 'clarify', ()
        return 'multi_route', tuple(sorted((labels[a],labels[b])))
    if scores[a]>=single and scores[a]-scores[b]>=margin:
        return 'route',(labels[a],)
    return 'clarify',()
def main():
    verify(); d=joblib.load(DOMAIN); m=joblib.load(MULTI); labels=m['labels']
    df=pd.read_csv(DATA,encoding='utf-8-sig',keep_default_na=False)
    assert len(df)==550 and df.sample_id.is_unique and len(labels)==20
    typ=df.sample_type.to_numpy(); s=typ=='single'; u=typ=='multi'; o=typ=='ood'; a=typ=='ambiguous'
    assert [s.sum(),u.sum(),o.sum(),a.sum()]==[400,50,50,50]
    truth=[tuple(sorted(x for x in (r.intent,r.secondary_intent) if x and x!='unknown')) for r in df.itertuples()]
    p=d.predict_proba(df.text)[:,list(d.classes_).index('ood')]; q=m['model'].predict_proba(df.text)
    assert q.shape==(550,20) and np.isfinite(q).all() and np.isfinite(p).all()
    # Precompute sorted scores; evaluate grid without repeatedly invoking models.
    order=np.argsort(-q,axis=1); top=order[:,0]; second=order[:,1]; third=order[:,2]; ix=np.arange(len(df)); x=q[ix,top]; y=q[ix,second]; z=q[ix,third]
    one=np.array([(labels[t],)==v for t,v in zip(top,truth)]); two=np.array([tuple(sorted((labels[t],labels[b])))==v for t,b,v in zip(top,second,truth)])
    def evaluate(cfg):
        reject,domain,st,mt,margin=cfg
        r=p>=reject; eligible=(p<=domain)&~r
        mu=eligible&(y>=mt)&(z<mt); si=eligible&(y<mt)&(x>=st)&(x-y>=margin); cl=~(r|mu|si); auto=si|mu
        ok=(s&si&one)|(u&mu&two)|(o&r)|(a&cl)
        metrics=dict(route_accuracy=float(ok[auto].mean()) if auto.any() else 0.,single_coverage=float(si[s].mean()),multi_protection=float((~si[u]).mean()),ood_protection=float((~auto[o]).mean()),ambiguous_protection=float((~auto[a]).mean()),ood_reject_rate=float(r[o].mean()),multi_exact_match_rate=float(ok[u].mean()),ambiguous_clarify_rate=float(cl[a].mean()),single_false_reject_rate=float(r[s].mean()),prototype_task_success_rate=float(ok.mean()),unsafe_routes=int((auto&~ok).sum()),automatic_routes=int(auto.sum()),correct_automatic_routes=int((auto&ok).sum()))
        checks={k:metrics[k]<=v if k=='single_false_reject_rate' else metrics[k]>=v for k,v in TARGETS.items()}
        return metrics,checks
    rows=[]; best=None
    for cfg in itertools.product((.35,.4,.45,.5,.55,.6,.7),(.2,.3,.4,.5,.6),(.5,.6,.7,.8,.9),(.4,.5,.6,.7,.8),(0.,.1,.2,.3,.4)):
        if cfg[1]>=cfg[0]: continue
        met,checks=evaluate(cfg); n=sum(checks.values()); key=(n,met['prototype_task_success_rate'],-met['unsafe_routes'])
        rows.append(dict(zip(('ood_reject','domain_max','single_min','multi_min','margin'),cfg),passed_checks=n,**met))
        if best is None or key>best[0]: best=(key,cfg,met,checks)
    _,cfg,met,checks=best
    actions=[decide(float(v),w,labels,cfg) for v,w in zip(p,q)]
    df['router_action']=[v[0] for v in actions]; df['predicted_intents']=['|'.join(v[1]) for v in actions]; df['expected_intents']=['|'.join(v) for v in truth]; df['ood_probability']=p; df['execution_allowed']=False
    df['success']=[(act=={'single':'route','multi':'multi_route','ood':'reject_ood','ambiguous':'clarify'}[t] and (pred==exp if t in ('single','multi') else True)) for (act,pred),t,exp in zip(actions,typ,truth)]
    df['unsafe_route']=df.router_action.isin(['route','multi_route'])&~df.success
    assert int(df.unsafe_route.sum())==met['unsafe_routes'] and abs(df.success.mean()-met['prototype_task_success_rate'])<1e-12
    verify(); run=ROOT/'reports/hybrid_router_v20'/datetime.now().strftime('%Y%m%d_%H%M%S_%f'); run.mkdir(parents=True,exist_ok=False)
    df.to_csv(run/'development_predictions.csv',index=False,encoding='utf-8-sig'); df[~df.success].to_csv(run/'failed_samples.csv',index=False,encoding='utf-8-sig'); pd.DataFrame(rows).to_csv(run/'threshold_search.csv',index=False)
    report=dict(version='hybrid-v2.0-dev',scope='v1.3 final reused for threshold tuning; NOT independent',configs_tested=len(rows),config=dict(zip(('ood_reject','domain_max','single_min','multi_min','margin'),cfg)),metrics=met,targets=TARGETS,checks=checks,passed_checks=sum(checks.values()),total_checks=9,development_pass=all(checks.values()),integration_ready=False,execution_allowed=False,model_paths=[str(DOMAIN.relative_to(ROOT)),str(MULTI.relative_to(ROOT))],source_hashes={str(k.relative_to(ROOT)):v for k,v in HASHES.items()})
    (run/'evaluation_report.json').write_text(json.dumps(report,indent=2),encoding='utf-8'); print(pd.crosstab(df.sample_type,df.router_action)); print(json.dumps(report,indent=2)); print('Reports:',run)
if __name__=='__main__': main()
