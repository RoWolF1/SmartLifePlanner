"""Read-only lexical similarity audit; no router inference or automatic deletion."""
import csv
import json
from pathlib import Path
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from training.audit_final_leakage import ROOT, FINAL, OUT, canonical, read, digest

THRESHOLD = 0.65

def scores(corpus, queries):
    matrices = []
    for analyzer, ngrams in [('word', (1, 2)), ('char', (2, 5))]:
        vectorizer = TfidfVectorizer(analyzer=analyzer, ngram_range=ngrams, token_pattern=r'(?u)\b\w+\b', dtype=np.float32, sublinear_tf=True)
        source = vectorizer.fit_transform(corpus)
        target = vectorizer.transform(queries)
        matrices.append((cosine_similarity(target, source), cosine_similarity(target)))
    return matrices

def main():
    report = json.loads((OUT / 'exact_leakage_report.json').read_text(encoding='utf-8'))
    if not report['exact_leakage_passed'] or digest(FINAL) != report['candidate_sha256']:
        raise ValueError('Run exact audit on current candidate first')
    _, rows = read(FINAL)
    if len(rows) != 550 or len({r['sample_id'] for r in rows}) != 550:
        raise ValueError('Invalid candidate count or IDs')
    index = {}
    for item in report['source_files']:
        path = ROOT / item['path']
        if digest(path) != item['sha256']:
            raise ValueError(f'Source changed: {path}')
        _, source = read(path)
        if len(source) != item['rows']:
            raise ValueError(f'Source row count changed: {path}')
        for r in source:
            t = r[item['text_column']]
            index.setdefault(canonical(t), (t, item['path'], r['__source_line__']))
    corpus = list(index)
    queries = [canonical(r['text']) for r in rows]
    if len(corpus) != report['unique_normalized_source_texts'] or len(set(queries)) != 550 or set(queries) & set(corpus):
        raise ValueError('Exact audit inconsistent')
    (word, wi), (char, ci) = scores(corpus, queries)
    fields = ['sample_id','final_text','other_id','other_text','source','source_line','word_similarity','char_similarity','max_similarity','risk','review_status','review_notes']
    def record(i, other_id, text, source, line, w, c):
        s = float(max(w,c))
        return dict(zip(fields,[rows[i]['sample_id'],rows[i]['text'],other_id,text,source,line,round(float(w),6),round(float(c),6),round(s,6),'very_high' if s>=.9 else 'high' if s>=.8 else 'medium' if s>=THRESHOLD else 'low','pending','']))
    external, internal, nearest = [], [], []
    combined = np.maximum(word,char)
    for i in range(len(rows)):
        order = np.argsort(-combined[i], kind='stable')
        for j in order:
            t, path, line = index[corpus[j]]
            if combined[i,j] >= THRESHOLD:
                external.append(record(i,'',t,path,line,word[i,j],char[i,j]))
            else:
                break
        for j in order[:3]:
            t,path,line = index[corpus[j]]
            nearest.append(record(i,'',t,path,line,word[i,j],char[i,j]))
        for j in range(i+1,len(rows)):
            if max(wi[i,j],ci[i,j]) >= THRESHOLD:
                internal.append(record(i,rows[j]['sample_id'],rows[j]['text'],'final_candidate.csv','',wi[i,j],ci[i,j]))
    for name, data in [('near_external_matches.csv',external),('near_internal_matches.csv',internal),('near_top3.csv',nearest)]:
        with (OUT/name).open('w',encoding='utf-8-sig',newline='') as f:
            writer=csv.DictWriter(f,fieldnames=fields); writer.writeheader(); writer.writerows(data)
    result = {'candidate_sha256':digest(FINAL),'source_files':report['source_files'],'threshold':THRESHOLD,'score_rule':'max(word, char)','external_comparisons':len(rows)*len(corpus),'internal_comparisons':len(rows)*(len(rows)-1)//2,'external_flagged_pairs':len(external),'external_flagged_samples':len({r['sample_id'] for r in external}),'internal_flagged_pairs':len(internal),'risk_counts':{risk:sum(r['risk']==risk for r in external+internal) for risk in ['very_high','high','medium']},'near_duplicate_review_completed':False,'human_review_completed':False}
    (OUT/'near_duplicate_report.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({k:v for k,v in result.items() if k!='source_files'},indent=2))
    print('[DONE] Screening completed; human review pending')

if __name__ == '__main__':
    main()
