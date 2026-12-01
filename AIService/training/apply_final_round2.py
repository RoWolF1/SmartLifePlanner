import csv,json,shutil,unicodedata,re
from pathlib import Path
from datetime import datetime
from collections import Counter
import argparse

def norm(s):
    s=unicodedata.normalize('NFD',s.lower().replace('đ','d'))
    return ' '.join(re.sub(r'[^\w\s]',' ',''.join(c for c in s if not unicodedata.combining(c))).split())

def read_csv(p):
    with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))

def require(ok,msg):
    if not ok:raise ValueError(msg)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--apply',action='store_true')
    args=parser.parse_args()
    root=Path(__file__).resolve().parents[1]/'data/benchmark/intent_independent'
    final=root/'final'; q=final/'questions'
    review=read_csv(root/'review/final/final_human_review_round2.csv')
    candidate=read_csv(final/'final_candidate.csv')
    r={x['sample_id']:x for x in review}; c={x['sample_id']:x for x in candidate}
    require(len(review)==len(r)==len(candidate)==len(c)==550 and r.keys()==c.keys(),'ID/count mismatch')
    fields=['text','sample_type','intent','secondary_intent','language_style','expected_action']
    for k in c:
        require(all(r[k][f]==c[k][f] for f in fields),f'Stale review: {k}')
    changes={k:x['replacement_text'].strip() for k,x in r.items() if x['proposal']=='replace'}
    require(len(changes)==37 and all(changes.values()),'Expected 37 nonempty replacements')
    require(not any(x['replacement_text'].strip() for x in review if x['proposal']!='replace'),'Unexpected replacement')
    paths={t:q/f'{t}_questions.json' for t in ['single','multi','ambiguous','ood']}
    data={t:json.loads(p.read_text(encoding='utf-8-sig')) for t,p in paths.items()}
    seen=set(); touched=set()
    for t,rows in data.items():
        require(isinstance(rows,list),f'Expected JSON list: {t}')
        require(len(rows)==(400 if t=='single' else 50),f'Wrong count: {t}')
        for x in rows:
            k=x['sample_id']; require(k in c and k not in seen and c[k]['sample_type']==t,f'Invalid ID: {k}');seen.add(k)
            require(x['text']==c[k]['text'],f'JSON/candidate mismatch: {k}')
            if k in changes:
                new=changes[k]; require(norm(new)!=norm(x['text']),f'Unchanged: {k}')
                if c[k]['language_style']=='accent_free':require(new.isascii(),f'Non-ASCII: {k}')
                x['text']=new;touched.add(t);print('[REPLACE]',k)
    require(seen==set(c),'Missing IDs')
    texts=[norm(x['text']) for rows in data.values() for x in rows]
    require(len(texts)==len(set(texts))==550 and all(texts),'Duplicate/empty normalized text')
    if not args.apply:
        print('[PASS] Dry run: 37 replacements validated; no files changed');return
    backup=q/('round2_backup_'+datetime.now().strftime('%Y%m%d_%H%M%S_%f'));backup.mkdir()
    for t,p in paths.items():shutil.copy2(p,backup/p.name)
    shutil.copy2(final/'final_candidate.csv',backup/'final_candidate.csv')
    for t in touched:
        p=paths[t];tmp=p.with_suffix('.tmp');tmp.write_text(json.dumps(data[t],ensure_ascii=False,indent=2)+'\n',encoding='utf-8');tmp.replace(p)
    print('[PASS] 37 replacements applied; human review pending');print('Backup:',backup)
if __name__=='__main__':main()
