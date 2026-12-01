import argparse, csv, hashlib, json, shutil, unicodedata, re
from pathlib import Path
from datetime import datetime

p=argparse.ArgumentParser(); p.add_argument('--apply',action='store_true'); args=p.parse_args()
root=Path('data/benchmark/intent_independent'); final=root/'final'; review=root/'review/final_synced'
sha='92970b86e3a3e9cdf4e174dcab4228aeb89aef97c9a35fbd6a1c7650c4704219'
def read(path):
    with path.open(encoding='utf-8-sig',newline='') as f: return list(csv.DictReader(f))
def require(ok,msg):
    if not ok: raise ValueError(msg)
def norm(s):
    s=unicodedata.normalize('NFD',s.lower().replace('đ','d')); return ' '.join(re.sub(r'[^\w\s]',' ',''.join(c for c in s if not unicodedata.combining(c))).split())
candidate=final/'final_candidate.csv'; require(hashlib.sha256(candidate.read_bytes()).hexdigest()==sha,'Candidate hash mismatch')
rows=read(candidate); changes=read(review/'batch_proposed_changes.csv'); samples=read(review/'batch_sample_review.csv'); external=read(review/'batch_external_review.csv')
require(len(rows)==len(samples)==550 and len(changes)==44 and len(external)==274,'Unexpected row counts')
require(all(r['candidate_sha256']==sha for r in changes+samples+external),'Review hash mismatch')
byid={r['sample_id']:r for r in rows}; require(len(byid)==550,'Duplicate IDs')
require(all(all(r[k]==byid[r['sample_id']][k] for k in rows[0]) for r in samples+changes),'Review content mismatch')
updates={r['sample_id']:r['suggested_text'] for r in changes}; require(len(updates)==44 and all(v.strip() for v in updates.values()),'Invalid changes')
require({r['sample_id'] for r in samples if r['batch_proposal']=='revise_sample'}==set(updates),'Proposal mismatch')
texts=[norm(updates.get(r['sample_id'],r['text'])) for r in rows]; require(len(set(texts))==550,'Normalized duplicate after changes')
files=['single_questions.json','multi_questions.json','ambiguous_questions.json','ood_questions.json']; staged={}; seen=set()
for name in files:
    path=final/'questions'/name; data=json.loads(path.read_text(encoding='utf-8-sig'))
    for r in data:
        sid=r['sample_id']; require(sid in byid and sid not in seen,'Invalid question ID: '+sid); seen.add(sid)
        require(r['text']==byid[sid]['text'],'Question text mismatch: '+sid)
        if sid in updates:
            r['text']=updates[sid]
            if 'review_status' in r: r['review_status']='pending'
            if 'reviewer' in r: r['reviewer']=''
    staged[path]=data
require(seen==set(byid),'Question ID coverage mismatch')
print('[PASS] 550 samples, 44 changes, zero normalized duplicates')
if not args.apply:
    print('DRY RUN: no files modified'); raise SystemExit(0)
backup=final/'questions'/('batch_backup_'+datetime.now().strftime('%Y%m%d_%H%M%S_%f')); backup.mkdir()
for path in staged: shutil.copy2(path,backup/path.name)
shutil.copy2(candidate,backup/candidate.name)
for path,data in staged.items():
    tmp=path.with_suffix('.tmp'); tmp.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8'); tmp.replace(path)
record={'candidate_sha256':sha,'approved_by':'project_user (chat confirmation)','keep_samples':506,'revised_samples':44,'external_review_completed':False,'human_review_completed':False,'changes':changes}
(backup/'batch_approval.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf-8')
print('[PASS] Applied 44 changes. Backup:',backup)
print('Rebuild candidate and rerun all leakage audits before approval.')
