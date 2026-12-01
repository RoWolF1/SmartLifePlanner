"""Fast multilabel baseline; old final is development, not independent test."""
import json, hashlib, random
from pathlib import Path
from datetime import datetime
import pandas as pd
import joblib
from sklearn.pipeline import FeatureUnion, Pipeline
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.multiclass import OneVsRestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import MultiLabelBinarizer
from sklearn.metrics import f1_score, accuracy_score
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
TRAIN=ROOT/'data/processed/intent_v22/train.csv'
DEV=ROOT/'data/benchmark/intent_independent/final/frozen/final.csv'
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p): return pd.read_csv(p,encoding='utf-8-sig',keep_default_na=False)
def main():
    hashes={p:sha(p) for p in (TRAIN,DEV)}
    assert hashes[DEV]=='22564ac6bd7d13794e43e16dab2031eb41f7406afb3519bf49ea8dd1cf1a4b89'
    tr,dev=read(TRAIN),read(DEV)
    assert len(tr)==4200 and len(dev)==550
    label=next((c for c in ('intent','label') if c in tr.columns),None)
    if label is None: raise ValueError(f'Unknown label column: {tr.columns.tolist()}')
    groups={k:list(g.text) for k,g in tr.groupby(label)}
    assert len(groups)==20 and set(groups)==set(dev.loc[dev.sample_type=='single','intent'])
    rng=random.Random(42); labels=sorted(groups)
    texts=list(tr.text); ys=[[x] for x in tr[label]]
    # Synthetic pairs sampled only from original training split.
    for i,a in enumerate(labels):
        for b in labels[i+1:]:
            for j in range(12):
                x,y=rng.choice(groups[a]),rng.choice(groups[b])
                if j%2: x,y=y,x
                texts.append(x.rstrip('?.!')+rng.choice([' và ', '; ', '. Đồng thời '])+y)
                ys.append([a,b])
    mlb=MultiLabelBinarizer(classes=labels); Y=mlb.fit_transform(ys)
    model=Pipeline([('features',FeatureUnion([('word',TfidfVectorizer(strip_accents='unicode',ngram_range=(1,2),sublinear_tf=True)),('char',TfidfVectorizer(analyzer='char',strip_accents='unicode',ngram_range=(2,5),sublinear_tf=True))])),('classifier',OneVsRestClassifier(LogisticRegression(C=5,class_weight='balanced',max_iter=1500,random_state=42),n_jobs=1))])
    print('Training:',len(texts),'samples',flush=True); model.fit(texts,Y)
    scored=dev[dev.sample_type.isin(['single','multi'])].copy()
    truth=mlb.transform([[r.intent]+([r.secondary_intent] if r.sample_type=='multi' else []) for r in scored.itertuples()])
    probs=model.predict_proba(scored.text); results=[]
    for t in (.4,.5,.6,.7,.8):
        pred=(probs>=t).astype(int)
        exact=(pred==truth).all(axis=1)
        single=scored.sample_type.to_numpy()=='single'; multi=~single
        results.append(dict(threshold=t,exact_match=float(exact.mean()),single_exact=float(exact[single].mean()),multi_exact=float(exact[multi].mean()),macro_f1=float(f1_score(truth,pred,average='macro',zero_division=0)),empty_rate=float((pred.sum(axis=1)==0).mean())))
    best=max(results,key=lambda r:(r['exact_match'],r['macro_f1']))
    pred=(probs>=best['threshold']).astype(int)
    scored['predicted_intents']=['|'.join(x) for x in mlb.inverse_transform(pred)]
    scored['exact_match']=(pred==truth).all(axis=1)
    for p,h in hashes.items(): assert sha(p)==h
    run=ROOT/'reports/multilabel_v20'/datetime.now().strftime('%Y%m%d_%H%M%S_%f'); run.mkdir(parents=True,exist_ok=False)
    joblib.dump({'model':model,'labels':labels,'threshold':best['threshold']},run/'model.joblib')
    scored.to_csv(run/'development_predictions.csv',index=False,encoding='utf-8-sig')
    report={'version':'multilabel-v2.0-baseline','single_training':len(tr),'synthetic_multi_training':len(texts)-len(tr),'scored_samples':len(scored),'threshold_results':results,'selected':best,'model_sha256':sha(run/'model.joblib'),'source_hashes':{str(p.relative_to(ROOT)):h for p,h in hashes.items()},'evaluation_scope':'v1.3 final reused for threshold selection; not independent','ood_and_ambiguous_not_scored':True,'integration_ready':False}
    (run/'evaluation_report.json').write_text(json.dumps(report,indent=2),encoding='utf-8'); print(json.dumps(report,indent=2)); print('Reports:',run)
if __name__=='__main__': main()
