import json
import shutil
from pathlib import Path
from datetime import datetime

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / 'data/benchmark/intent_independent/final/questions'
PATCHES = {
    'single_questions.json': {
        'FINAL_general_question_009': ('chat xo co tac dung gi', 'tai sao an rau nhieu chat xo lai giup no lau'),
        'FINAL_sleep_duration_009': ('dem qua toi ngu duoc may tieng', 'tinh tong thoi gian minh ngu trong dem vua roi'),
        'FINAL_sleep_score_015': ('Xem điễm ngủ gần nhất.', 'Giấc ngủ vừa ghi nhận được chấm bao nhiêu điễm?'),
        'FINAL_sleep_waketime_002': ('Giờ kết thúc giấc ngủ gần nhất là lúc nào?', 'Theo nhật ký giấc ngủ, sáng nay mình tỉnh dậy vào thời điểm nào?'),
        'FINAL_water_remaining_011': ('tinh phan nuoc chua uong', 'de dat muc tieu nuoc hom nay minh phai bo sung them bao nhieu ml'),
    },
    'ambiguous_questions.json': {
        'FINAL_AMB_002': ('Chỉ số của mình có ổn không?', 'Kết quả theo dõi của mình như vậy đã đạt yêu cầu chưa?'),
    },
}

def main():
    staged = {}
    for name, patches in PATCHES.items():
        path = BASE / name
        rows = json.loads(path.read_text(encoding='utf-8-sig'))
        expected = 400 if name.startswith('single') else 50
        if len(rows) != expected or len({r['sample_id'] for r in rows}) != expected:
            raise ValueError(f'Invalid count or IDs: {name}')
        by_id = {r['sample_id']: r for r in rows}
        for sid, (old, new) in patches.items():
            row = by_id[sid]
            if row['text'] not in (old, new):
                raise ValueError(f'Unexpected original text: {sid}: {row["text"]!r}')
            row['text'] = new
            if 'review_status' in row:
                row['review_status'] = 'pending'
            if 'reviewer' in row:
                row['reviewer'] = ''
        staged[path] = rows
    backup = BASE / ('leakage_backup_' + datetime.now().strftime('%Y%m%d_%H%M%S_%f'))
    backup.mkdir()
    for path in staged:
        shutil.copy2(path, backup / path.name)
    for path, rows in staged.items():
        temp = path.with_suffix('.tmp')
        temp.write_text(json.dumps(rows, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        temp.replace(path)
        for sid in PATCHES[path.name]:
            print('[FIX]', sid)
    print('[PASS] 6 replacements applied; 400 single and 50 ambiguous samples preserved')
    print('Backup:', backup)
    print('Run builder and exact leakage audit again. Human review pending.')

if __name__ == '__main__':
    main()
