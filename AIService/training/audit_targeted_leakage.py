import ast,csv,hashlib,json,re,unicodedata
from pathlib import Path
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
ROOT=Path(__file__).resolve().parents[1]
C=ROOT/'data/benchmark/intent_independent/final/final_candidate.csv'
S=ROOT/'training/test_router_v13.py'
O=ROOT/'reports/intent_independent/final_leakage'
def norm(s):
    s=unicodedata.normalize('NFD',s.lower().replace('đ','d'))
    return ' '.join(re.sub(r'[^\w\s]',' ',''.join(c for c in s if unicodedata.category(c)!='Mn')).split())
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    tree=ast.parse(S.read_text(encoding='utf-8-sig'))
    cases=[ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='TEST_CASES' for t in n.targets)]
    if len(cases)!=1 or len(cases[0])!=18: raise ValueError('Expected 18 targeted cases')
    cases=cases[0]
    with C.open(encoding='utf-8-sig',newline='') as f: rows=list(csv.DictReader(f))
    if len(rows)!=550 or len({r['sample_id'] for r in rows})!=550: raise ValueError('Invalid candidate')
    a=[norm(r['text']) for r in rows]; b=[norm(r['text']) for r in cases]
    scores=[]
    for analyzer,ngram in [('word',(1,2)),('char',(2,5))]:
        v=TfidfVectorizer(analyzer=analyzer,ngram_range=ngram)
        m=v.fit_transform(a+b); scores.append(cosine_similarity(m[:len(a)],m[len(a):]))
    matches=[]; exact=0
    for i,r in enumerate(rows):
        for j,t in enumerate(cases):
            e=a[i]==b[j]; exact+=int(e); w,c=(float(m[i,j]) for m in scores)
            if e or max(w,c)>=.65: matches.append(dict(sample_id=r['sample_id'],final_text=r['text'],targeted_id=t['id'],targeted_text=t['text'],exact=e,word_similarity=w,char_similarity=c,max_similarity=max(w,c),review_status='pending'))
    O.mkdir(parents=True,exist_ok=True)
    fields=['sample_id','final_text','targeted_id','targeted_text','exact','word_similarity','char_similarity','max_similarity','review_status']
    with (O/'targeted_matches.csv').open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=fields); writer.writeheader(); writer.writerows(sorted(matches,key=lambda r:r['max_similarity'],reverse=True))
    report=dict(candidate_sha256=sha(C),targeted_source_sha256=sha(S),targeted_cases=len(cases),comparisons=len(a)*len(b),exact_pairs=exact,flagged_pairs=len(matches),flagged_samples=len({r['sample_id'] for r in matches}),exact_passed=exact==0,semantic_review_completed=False,scope='test_router_v13.py only; separate TF-IDF corpus')
    (O/'targeted_leakage_report.json').write_text(json.dumps(report,indent=2),encoding='utf-8'); print(json.dumps(report,indent=2))
if __name__=='__main__': main()
