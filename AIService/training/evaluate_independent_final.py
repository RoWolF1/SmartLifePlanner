"""Evaluate frozen v1.3 without changing the development evaluator or models."""
import csv
import hashlib
import json
from pathlib import Path
from collections import Counter

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / 'data/benchmark/intent_independent'
FROZEN = BASE / 'final/frozen'
REVIEW = BASE / 'review/final_synced/validated'
AUDIT = ROOT / 'reports/intent_independent/final_leakage'
ROUTER = ROOT / 'reports/hybrid_router_v13/frozen'
OUT = ROOT / 'reports/hybrid_router_v13/final'
EXPECTED = '22564ac6bd7d13794e43e16dab2031eb41f7406afb3519bf49ea8dd1cf1a4b89'
MODELS = {
'app/hybrid/intent_router_v13.py':'F2E3FD80E4AE43450C9546C6A39A6C7E2B47975C5BE84A44F2FF4F62DAC53D85',
'app/hybrid/text_preprocessing.py':'9725E94D5420553FCAB1702EDD63B7309467AA0E7619C2F50E7C1CBDD82DF1D6',
 'training/evaluate_hybrid_router_v13.py':'9A5815077FAB0E1F25A06BF09A5147D90A5E214BD54E7D1C5692AA96C20A5331',
'models/intent_v22/model.joblib':'7C009D6F9B4A30A35D379DEBCC13FD20D9CEF5F009F0908C2D9D9F8181B09946',
'models/intent_calibrated/model.joblib':'40E6D93A1B49302D851AE0D104D387DD7F39991C8373D37D14EAB6C3E8EE9CAD',
'app/hybrid/intent_router_v11.py':'DD621E5A47EE2A10641D18920BAE2560C6BAA797D97B1E69C2E540BEAEA11DD8'}

def require(ok, msg):
    if not ok: raise RuntimeError(msg)

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def read_json(p): return json.loads(p.read_text(encoding='utf-8-sig'))
def rows(p):
    with p.open(encoding='utf-8-sig', newline='') as f: return list(csv.DictReader(f))

def verify():
    sources = {'final.csv': BASE/'final/final_candidate.csv'}
    for n in ['sample_approved.csv','external_approved.csv','internal_approved.csv','validation_report.json']: sources[n]=REVIEW/n
    for n in ['exact_leakage_report.json','near_duplicate_report.json','targeted_leakage_report.json']: sources[n]=AUDIT/n
    expected_names = set(sources)|{'freeze_manifest.json'}
    hashes = rows(FROZEN/'file_hashes.csv')
    require(len(hashes)==9 and {r['File'] for r in hashes}==expected_names,'Frozen hash inventory mismatch')
    for r in hashes: require(sha(FROZEN/r['File'])==r['SHA256'].lower(), 'Frozen hash mismatch: '+r['File'])
    for n,p in sources.items(): require(sha(FROZEN/n)==sha(p),'Source copy mismatch: '+n)
    require(sha(FROZEN/'final.csv')==EXPECTED,'Dataset SHA mismatch')
    m=read_json(FROZEN/'freeze_manifest.json'); v=read_json(FROZEN/'validation_report.json')
    require(m['frozen'] is True and m['frozen_sha256']==EXPECTED and m['candidate_sha256']==EXPECTED and m['samples']==550 and m['batch_approval'] is True and m['final_evaluation_run'] is False,'Manifest mismatch')
    require(v['candidate_sha256']==EXPECTED and v['technical_validation_passed'] is True and v['batch_approval'] is True,'Approval mismatch')
    for n,c in [('sample_approved.csv',550),('external_approved.csv',111),('internal_approved.csv',12)]:
        r=rows(FROZEN/n); require(len(r)==c and all(x['review_status']=='approved' and x['candidate_sha256']==EXPECTED for x in r),'Review mismatch: '+n)
    for n in ['exact_leakage_report.json','near_duplicate_report.json','targeted_leakage_report.json']: require(read_json(FROZEN/n)['candidate_sha256']==EXPECTED,'Audit mismatch: '+n)
    require(read_json(FROZEN/'exact_leakage_report.json')['exact_leakage_passed'] is True and read_json(FROZEN/'targeted_leakage_report.json')['exact_passed'] is True,'Leakage check failed')
    d=rows(FROZEN/'final.csv'); require(len(d)==550 and len({r['sample_id'] for r in d})==550 and Counter(r['sample_type'] for r in d)=={'single':400,'multi':50,'ambiguous':50,'ood':50},'Dataset structure mismatch')
    for p,h in MODELS.items(): require(sha(ROOT/p)==h.lower(),'Model/code hash mismatch: '+p)
    print('[PASS] Dataset hashes 9/9, source copies 8/8, model/code hashes 6/6')

def main():
    verify()
    require(not OUT.exists(),'Final output directory already exists; do not overwrite')
    # Reuse the exact verified development evaluator in memory; never edit it.
    p=ROOT/'training/evaluate_hybrid_router_v13.py'
    src=p.read_text(encoding='utf-8-sig')
    replacements={
      '"development/development.csv"':'"final/frozen/final.csv"',
      '"reports/hybrid_router_v13"':'"reports/hybrid_router_v13/final"',
      'assert len(df) == 220':'assert len(df) == 550',
      '"single": 160':'"single": 400', '"multi": 20':'"multi": 50', '"ood": 20':'"ood": 50', '"ambiguous": 20':'"ambiguous": 50',
      'Development dataset loaded':'Frozen final dataset loaded',
      'Evaluated {index + 1}/220':'Evaluated {index + 1}/550',
      '"development_predictions.csv"':'"final_predictions.csv"',
      '"dataset": "development"':'"dataset": "final_frozen"',
      '"development_criteria_pass"':'"final_criteria_pass"',
      '"human_review_completed": False':'"batch_approval": True,\n        "independent_manual_annotation": False,\n        "semantic_independence_proven": False,\n        "candidate_sha256": "'+EXPECTED+'",',
      '"final_dataset_used": False':'"final_dataset_used": True',
      '"independent_final_test": False':'"independent_final_test": True',
      '[PENDING] Independent final test':'[DONE] Frozen final test; semantic independence not proven',
    }
    # Avoid a duplicate comma after replacing the review flag.
    replacements['"human_review_completed": False']=replacements['"human_review_completed": False'].rstrip(',')
    for a,b in replacements.items():
        require(src.count(a)==1,'Unexpected evaluator source pattern: '+a)
        src=src.replace(a,b)
    code=compile(src,str(p),'exec')
    import matplotlib
    matplotlib.use('Agg')
    scope={'__file__':str(p),'__name__':'final_evaluator'}
    exec(code,scope)
    scope['main']()
    verify()
    report=read_json(OUT/'evaluation_report.json')
    require(report['metrics']['total_samples']==550 and report['total_checks']==9,'Unexpected report')
    report['post_evaluation_integrity_passed']=True
    report['model_code_sha256']={k:v.lower() for k,v in MODELS.items()}
    report['final_evaluation_run']=True
    report['limitations'].append('AI-assisted dataset with batch approval; semantic independence not proven')
    (OUT/'evaluation_report.json').write_text(json.dumps(report,ensure_ascii=False,indent=4),encoding='utf-8')
    print('[PASS] Post-evaluation integrity')
    print('Final acceptance:', 'PASS' if report['final_criteria_pass'] else 'FAIL')

if __name__=='__main__': main()
