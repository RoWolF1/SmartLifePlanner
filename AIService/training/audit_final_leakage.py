import csv
import hashlib
import json
import re
import unicodedata
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'data'
FINAL = DATA / 'benchmark/intent_independent/final/final_candidate.csv'
OUT = ROOT / 'reports/intent_independent/final_leakage'

def canonical(text):
    text = unicodedata.normalize('NFD', text.lower().replace('đ', 'd'))
    text = ''.join(c for c in text if not unicodedata.combining(c))
    return ' '.join(re.sub(r'[^a-z0-9]+', ' ', text).split())

def read(path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        # DictReader treats a leading blank line as an empty header.
        reader = csv.reader(f, strict=True)
        fields = next((row for row in reader if any(c.strip() for c in row)), [])
        fields = [c.strip().lstrip("\ufeff").lower() for c in fields]
        if not fields or len(set(fields)) != len(fields):
            raise ValueError(f"Invalid CSV header: {path}: {fields}")
        rows = []
        for row in reader:
            if not any(c.strip() for c in row):
                continue
            if len(row) != len(fields):
                raise ValueError(f"Invalid CSV row: {path}:{reader.line_num}")
            item = dict(zip(fields, row))
            item["__source_line__"] = reader.line_num
            rows.append(item)
        return fields, rows

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    _, final = read(FINAL)
    assert len(final) == 550
    assert len({r['sample_id'] for r in final}) == 550
    assert all(canonical(r['text']) for r in final)
    paths = [DATA / 'raw/intents.csv', DATA / 'processed/intents_clean.csv', DATA / 'benchmark/intent/benchmark.csv', DATA / 'benchmark/intent_independent/development/development.csv']
    for version in ('intent_v2','intent_v21','intent_v22','intent_v23','intent_v2_backup'):
        paths.append(DATA / 'raw' / version / 'intents.csv')
        paths.extend(DATA / 'processed' / version / (split + '.csv') for split in ('train','validation','test'))
    paths.append(DATA / 'raw/intent_v23/new_samples.csv')
    index = defaultdict(list)
    inventory = []
    for path in paths:
        rel = str(path.relative_to(ROOT))
        if not path.is_file():
            raise FileNotFoundError(rel)
        fields, rows = read(path)
        col = next((c for c in ('text','question','utterance','sentence','input','query') if c in fields), None)
        if col is None:
            raise ValueError(f'Unknown text column: {rel}: {fields}')
        if not rows or any(not canonical(r.get(col) or '') for r in rows):
            raise ValueError(f'Empty source rows or text: {rel}')
        for i, r in enumerate(rows, 2):
            t = r[col]
            index[canonical(t)].append((rel, r["__source_line__"], t))
        inventory.append({'path': rel, 'rows': len(rows), 'text_column': col, 'sha256': digest(path)})
        print(f'[READ] {rel}: {len(rows)}')
    hits = []
    for r in final:
        for source, line, text in index.get(canonical(r['text']), []):
            hits.append({'sample_id':r['sample_id'], 'final_text':r['text'], 'source':source,'source_line':line,'source_text':text,'match_type':'exact' if r['text']==text else 'normalized'})
    with (OUT/'exact_matches.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=['sample_id','final_text','source','source_line','source_text','match_type']); w.writeheader(); w.writerows(hits)
    report={'candidate_sha256':digest(FINAL),'source_files':inventory,'source_rows':sum(x['rows'] for x in inventory),'unique_normalized_source_texts':len(index),'matched_final_samples':len({r['sample_id'] for r in hits}),'match_pairs':len(hits),'exact_leakage_passed':not hits,'near_duplicate_review_completed':False,'human_review_completed':False}
    (OUT/'exact_leakage_report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print('Source files:',len(inventory)); print('Source rows:',report['source_rows']); print('Unique normalized source texts:',len(index)); print('Matched final samples:',report['matched_final_samples']); print('Match pairs:',len(hits)); print('[PASS] Exact leakage check' if not hits else '[FAIL] Exact leakage check'); print('Reports:',OUT)
    if hits: raise SystemExit(1)

if __name__ == '__main__':
    main()
