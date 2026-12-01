import json
import shutil
from pathlib import Path

p = Path("data/benchmark/intent_independent/final/questions/single_questions.json")
q = json.loads(p.read_text(encoding="utf-8-sig"))
fix = {'FINAL_bmr_query_009': 'co the minh tieu hao bao nhieu kcal de duy tri su song khi nghi ngoi hoan toan', 'FINAL_sleep_bedtime_009': 'nhat ky ghi nhan minh chim vao giac ngu luc nao toi qua', 'FINAL_sleep_waketime_009': 'he thong luu moc gio minh tinh giac hom nay la bao nhieu'}
assert len(q) == 400
assert len({x["sample_id"] for x in q}) == 400
assert set(fix).issubset({x["sample_id"] for x in q})
for x in q:
    if x["sample_id"] in fix:
        assert x["language_style"] == "accent_free"
        assert x["intent"] == x["sample_id"][6:-4]
        x["text"] = fix[x["sample_id"]]
        print("[FIX]", x["sample_id"])
assert len({x["text"] for x in q}) == 400
backup = p.with_name("single_questions_before_dedup.json")
if not backup.exists():
    shutil.copy2(p, backup)
tmp = p.with_suffix(".tmp")
tmp.write_text(json.dumps(q, ensure_ascii=False, indent=4), encoding="utf-8")
tmp.replace(p)
print("[PASS] 400 single questions preserved")
