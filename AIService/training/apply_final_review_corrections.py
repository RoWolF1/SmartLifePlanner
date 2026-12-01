"""Apply three explicitly approved text corrections; dry run by default."""
import argparse
import csv
import hashlib
import json
import re
import shutil
import unicodedata
from datetime import datetime
from pathlib import Path

EXPECTED_SHA = 'b9ef684a194d79439a29ea7cd8eb1a923456800033ffec4ce63d83b90c384899'
CHANGES = {
    'FINAL_bmi_query_003': ('Em muốn xem chỉ số dùng để đối chiếu thể trọng với tầm vóc của mình.', 'Em muốn biết chỉ số khối cơ thể phản ánh thể trọng so với chiều cao của mình là bao nhiêu?'),
    'FINAL_general_question_017': ('Chất béo không bão hòa (MUFA) có lợi ích gì?', 'Chất béo không bão hòa đơn (MUFA) có lợi ích gì?'),
    'FINAL_water_consumed_018': ('Tôi muốn biết lượng chất lỏng đã ghi nhận trong ngày, không tính phần dự định uống.', 'Tôi muốn biết lượng nước đã uống được ghi nhận trong ngày, không tính phần dự định uống.'),
}

def require(condition, message):
    if not condition:
        raise ValueError(message)

def normalize(text):
    text = unicodedata.normalize('NFD', text.lower().replace('đ', 'd'))
    return ' '.join(re.sub(r'[^\w\s]', ' ', ''.join(c for c in text if not unicodedata.combining(c))).split())

def read_csv(path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--apply', action='store_true')
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1] / 'data/benchmark/intent_independent'
    final = root / 'final'
    candidate = final / 'final_candidate.csv'
    review = root / 'review/final/final_human_review.csv'
    require(hashlib.sha256(candidate.read_bytes()).hexdigest() == EXPECTED_SHA, 'Candidate SHA mismatch: stop; do not reapply blindly.')
    rows = read_csv(candidate)
    reviews = read_csv(review)
    c = {r['sample_id']: r for r in rows}
    r = {x['sample_id']: x for x in reviews}
    require(len(rows) == len(c) == len(reviews) == len(r) == 550 and c.keys() == r.keys(), 'Candidate/review ID mismatch')
    fields = ('text','sample_type','intent','secondary_intent','language_style','expected_action')
    for k in c:
        require(all(c[k][f] == r[k][f] for f in fields), f'Stale review: {k}')
    require({k for k in r if r[k]['ai_proposal'] == 'revise_sample'} == set(CHANGES), 'Unexpected revision set')
    for k,(old,new) in CHANGES.items():
        require(c[k]['text'] == old and r[k]['suggested_text'] == new, f'Approved text mismatch: {k}')
    paths = {t: final/'questions'/f'{t}_questions.json' for t in ('single','multi','ambiguous','ood')}
    data = {t: json.loads(p.read_text(encoding='utf-8-sig')) for t,p in paths.items()}
    seen = set()
    for t, items in data.items():
        require(isinstance(items,list) and len(items) == (400 if t == 'single' else 50), f'Invalid count: {t}')
        for item in items:
            k = item['sample_id']
            require(k in c and k not in seen and c[k]['sample_type'] == t, f'Invalid ID: {k}')
            seen.add(k)
            require(item['text'] == c[k]['text'], f'JSON/candidate mismatch: {k}')
            for field in fields[1:]:
                if field in item and item[field] not in (None, ''):
                    require(item[field] == c[k][field], f'Metadata mismatch: {k}/{field}')
            if k in CHANGES:
                item['text'] = CHANGES[k][1]
                if 'review_status' in item: item['review_status'] = 'pending'
                if 'reviewer' in item: item['reviewer'] = ''
                print('[REPLACE]', k)
    require(seen == set(c), 'Missing IDs')
    texts = [normalize(x['text']) for items in data.values() for x in items]
    require(len(texts) == len(set(texts)) == 550 and all(texts), 'Duplicate or empty normalized text')
    if not args.apply:
        print('[PASS] Dry run: 3 corrections validated; no files changed')
        return
    backup = final/'questions'/('human_review_backup_'+datetime.now().strftime('%Y%m%d_%H%M%S_%f'))
    backup.mkdir()
    for p in [*paths.values(),candidate,review]:
        shutil.copy2(p, backup/p.name)
    p = paths['single']
    tmp = p.with_suffix('.human_review.tmp')
    tmp.write_text(json.dumps(data['single'],ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    tmp.replace(p)
    print('[PASS] 3 corrections applied; 550 IDs preserved')
    print('Backup:',backup)
    print('[PENDING] Rebuild candidate, rerun audits, regenerate review tables. Old review is stale.')

if __name__ == '__main__':
    main()
