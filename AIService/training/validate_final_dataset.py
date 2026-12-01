import csv, hashlib, json, unicodedata, re, argparse
from pathlib import Path
from collections import Counter
ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'data/benchmark/intent_independent'
C=BASE/'final/final_candidate.csv'; R=BASE/'review/final_synced'; A=ROOT/'reports/intent_independent/final_leakage'
SHA='22564ac6bd7d13794e43e16dab2031eb41f7406afb3519bf49ea8dd1cf1a4b89'
def require(ok,msg):
    if not ok: raise ValueError(msg)
def read(p):
    with p.open(encoding='utf-8-sig',newline='') as f: return list(csv.DictReader(f))
def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def norm(s):
    s=unicodedata.normalize('NFD',s.lower().replace('đ','d'))
    return ' '.join(re.sub(r'[^\w\s]',' ',''.join(c for c in s if unicodedata.category(c)!='Mn')).split())
def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--approve',action='store_true'); ap.add_argument('--reviewer',default=''); args=ap.parse_args()
    require(digest(C)==SHA,'Candidate hash mismatch'); rows=read(C); ids={r['sample_id']:r for r in rows}
    require(len(rows)==len(ids)==550,'Sample count/IDs'); require(len({norm(r['text']) for r in rows})==550,'Duplicate text')
    require(Counter(r['sample_type'] for r in rows)=={'single':400,'multi':50,'ambiguous':50,'ood':50},'Type counts')
    singles=Counter(r['intent'] for r in rows if r['sample_type']=='single'); require(len(singles)==20 and set(singles.values())=={20},'Intent balance')
    require(set(singles)==set('activity_tracking bmi_query bmr_query calorie_consumed calorie_remaining calorie_target daily_planning food_logging general_question meal_recommendation progress_analysis sleep_bedtime sleep_duration sleep_score sleep_waketime tdee_query water_consumed water_remaining weight_prediction weight_query'.split()),'Intent vocabulary')
    for r in rows:
        t=r['sample_type']; i=r['intent']; j=r['secondary_intent']; require(bool(r['text'].strip()) and bool(r['author'].strip()),'Empty text/author')
        require(r['expected_action']=={'single':'route','multi':'multi_route','ambiguous':'clarify','ood':'reject_ood'}[t],r['sample_id']+' action')
        require((i in singles and not j) if t=='single' else (i in singles and j in singles and i!=j) if t=='multi' else (i=='unknown' and not j),r['sample_id']+' labels')
        require(r['language_style'] in {'natural','accent_free','typo','abbreviation','complex'},'Style')
    for name in ['exact_leakage_report','near_duplicate_report','targeted_leakage_report']:
        d=json.loads((A/(name+'.json')).read_text(encoding='utf-8-sig')); require(d['candidate_sha256']==SHA,name+' hash')
        if name.startswith('exact'): require(d['exact_leakage_passed'] and d['match_pairs']==0,'Exact leakage')
        elif name.startswith('targeted'): require(d['exact_passed'] and d['exact_pairs']==d['flagged_pairs']==0,'Targeted leakage')
        else: require(d['external_flagged_pairs']==111 and d['internal_flagged_pairs']==12,'Near counts')
        for s in d.get('source_files',[]): require(digest(ROOT/s['path'].replace('\\','/'))==s['sha256'],'Source changed: '+s['path'])
    tables={}
    for kind,count in [('sample',550),('external',111),('internal',12)]:
        rr=read(R/f'reconciled_{kind}_review.csv'); require(len(rr)==count and all(r['candidate_sha256']==SHA for r in rr),kind+' count/hash')
        if kind=='sample':
            require({r['sample_id'] for r in rr}==set(ids), 'Review IDs')
            for r in rr: require(all(r[k]==ids[r['sample_id']][k] for k in ['text','sample_type','intent','secondary_intent','expected_action','language_style','author']),'Sample review mismatch')
        else:
            orig=read(A/f'near_{kind}_matches.csv'); keys=['sample_id','final_text','other_id','other_text','source','source_line']
            key=lambda r:tuple(r[k] for k in keys)
            require(Counter(map(key,rr))==Counter(map(key,orig)),kind+' pair mismatch')
            for r in rr:
                require(ids[r['sample_id']]['text']==r['final_text'],'Pair text mismatch')
                if kind=='internal': require(ids[r['other_id']]['text']==r['other_text'],'Internal other text mismatch')
        tables[kind]=rr
    print('[PASS] Candidate, labels, audit hashes and 673 review records')
    if not args.approve: print('DRY RUN: no files modified'); return
    require(bool(args.reviewer.strip()),'Reviewer required')
    out=R/'validated'; require(not out.exists(),'Validated directory already exists; do not overwrite'); out.mkdir()
    for kind,rr in tables.items():
        for r in rr:
            r.update(human_decision='keep_sample' if kind=='sample' else 'keep_pair',human_reviewer=args.reviewer,review_status='approved')
            r['human_notes']=(r.get('human_notes','')+' | Batch acceptance by project user; residual overlap accepted; not independent manual annotation.').strip(' |')
            if kind=='sample': r['reviewer']=args.reviewer
        with (out/f'{kind}_approved.csv').open('w',encoding='utf-8-sig',newline='') as f:
            w=csv.DictWriter(f,fieldnames=list(rr[0])); w.writeheader(); w.writerows(rr)
    report={'candidate_sha256':SHA,'technical_validation_passed':True,'batch_approval':True,'reviewer':args.reviewer,'samples':550,'external_pairs':111,'internal_pairs':12,'independent_manual_annotation':False,'semantic_independence_proven':False,'final_evaluation_run':False}
    (out/'validation_report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print('[PASS] Batch approval recorded:',out); print('FREEZE: PENDING; final evaluation NOT RUN')
if __name__=='__main__': main()
