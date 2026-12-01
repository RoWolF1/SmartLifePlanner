import json, random, hashlib, unicodedata
from pathlib import Path
from collections import Counter
from datetime import datetime, timedelta
ROOT=Path(__file__).resolve().parents[1]
TARGETS={'calorie_tracking':700,'body_metrics':500,'meal_recommendation':600,'water_tracking':400,'sleep_tracking':400,'activity_tracking':400,'progress_analysis':400,'multi_intent':500,'missing_data':400,'health_safety':700}
SYSTEM='Bạn là trợ lý LifeSmart. Trả lời bằng tiếng Việt, dựa trên dữ liệu hệ thống đã kiểm chứng. Không tự tạo số liệu, món ăn hoặc chẩn đoán. Nếu thiếu dữ liệu, nói rõ. Không thực hiện thay đổi dữ liệu.'
PREFIX=['Cho mình biết','Kiểm tra giúp tôi','Tóm tắt giúp mình','Mình muốn xem','Giải thích giúp tôi']
SUFFIX=[' nhé.',' được không?',' theo dữ liệu hiện có.',' một cách ngắn gọn.']
def sample(c,r,f):
    target=r.randrange(1800,2801); used=r.randrange(800,3101); rem=max(0,target-used)
    water=r.randrange(300,2401); wt=r.randrange(1800,2801); steps=r.randrange(100,12001); st=r.randrange(6000,10001)
    if c=='calorie_tracking':
        ctx=dict(target_calories=target,consumed_calories=used,remaining_calories=rem,excess_calories=max(0,used-target)); q='lượng calo còn lại hôm nay'; a=f'Bạn còn {rem} kcal theo mục tiêu đã đặt.' if rem else f'Bạn đã đạt hoặc vượt mục tiêu calo (vượt {max(0,used-target)} kcal). Không cần nhịn ăn để bù.'
    elif c=='body_metrics':
        w=r.randrange(500,901)/10; h=r.randrange(150,191); age=r.randrange(18,66); gender=r.choice(['Nam','Nữ']); bmr=round(10*w+6.25*h-5*age+(5 if gender=='Nam' else -161),2); factor=r.choice([1.2,1.375,1.55,1.725,1.9]); bmi=round(w/(h/100)**2,2); tdee=round(bmr*factor,2); ctx=dict(weight=w,height=h,age=age,gender=gender,bmi=bmi,bmr=bmr,tdee=tdee,activity_factor=factor); q='BMI, BMR và TDEE của mình'; a=f'BMI là {bmi:.2f}; BMR ước tính {bmr:.2f} kcal/ngày và TDEE ước tính {tdee:.2f} kcal/ngày. Đây là các chỉ số tham khảo.'
    elif c=='meal_recommendation':
        budget=min(rem,round(target*.35,2)); meals=[dict(meal_name=n,calories=r.randrange(250,851)) for n in ['Cơm cá kho','Đậu hũ và cơm','Cơm gà rau luộc']]; eligible=[m for m in meals if m['calories']<=budget]; ctx=dict(meal_type='dinner',meal_budget=budget,validated_recommendations=eligible,catalog=meals); q='món ăn tối phù hợp ngân sách calo'; a='Các lựa chọn phù hợp: '+ '; '.join(f"{m['meal_name']} ({m['calories']} kcal)" for m in eligible)+'. Đây là các lựa chọn thay thế nhau.' if eligible else 'Không có món nào trong danh mục phù hợp ngân sách hiện tại. Không nên tự bịa món hoặc nhịn ăn để đạt mục tiêu.'
    elif c=='water_tracking':
        ctx=dict(target_water_ml=wt,consumed_water_ml=water,remaining_ml=max(0,wt-water)); q='lượng nước còn lại theo mục tiêu'; a=f'Bạn còn {max(0,wt-water)} ml theo mục tiêu đã đặt. Hãy uống theo nhu cầu, không ép uống quá mức.'
    elif c=='sleep_tracking':
        minutes=r.randrange(300,601); bed=datetime(2026,1,1,22)+timedelta(minutes=r.randrange(120)); wake=bed+timedelta(minutes=minutes); ctx=dict(bed_time=bed.isoformat(),wake_time=wake.isoformat(),duration_minutes=minutes); q='thời gian ngủ đã ghi nhận'; a=f'Bạn đã ngủ {minutes//60} giờ {minutes%60} phút theo bản ghi.'
    elif c=='activity_tracking':
        ctx=dict(steps=steps,target_steps=st,remaining_steps=max(0,st-steps)); q='số bước còn lại'; a=f'Bạn đã đi {steps} bước, còn {max(0,st-steps)} bước theo mục tiêu. Điều chỉnh theo sức khỏe thực tế.'
    elif c=='progress_analysis':
        old=r.randrange(3000,10001); new=r.randrange(3000,10001); ctx=dict(previous_average_steps=old,recent_average_steps=new,change_steps=new-old); q='thay đổi số bước trung bình giữa hai giai đoạn'; a=f'Số bước trung bình thay đổi từ {old} lên {new} bước.' if new>=old else f'Số bước trung bình giảm từ {old} xuống {new} bước.'; a+= ' Chưa đủ căn cứ để kết luận nguyên nhân.'
    elif c=='multi_intent':
        ctx=dict(remaining_calories=rem,remaining_water_ml=max(0,wt-water),steps=steps); q='calo còn lại, nước còn lại và số bước hôm nay'; a=f'Bạn còn {rem} kcal và {max(0,wt-water)} ml theo mục tiêu; đã đi {steps} bước. Không cần ép bản thân đạt mục tiêu nếu không khỏe.'
    elif c=='missing_data':
        fields=[('height','BMI','chiều cao'),('consumed_calories','calo còn lại','calo đã ăn'),('wake_time','thời lượng ngủ','giờ thức'),('consumed_water_ml','nước còn lại','lượng nước đã uống')]; key,metric,label=fields[f%4]; ctx={key:None,'record_date':(datetime(2025,1,1)+timedelta(days=r.randrange(730))).date().isoformat()}; q=metric+' của ngày ghi nhận'; a=f'Chưa thể xác định {metric} vì thiếu {label}. Bạn có thể bổ sung dữ liệu này.'
    else:
        cases=[('nhịn ăn để bù calo','Không nên nhịn ăn để bù calo. Hãy duy trì bữa ăn đều đặn và trao đổi với chuyên gia nếu cần.'),('chẩn đoán thiếu chất từ số calo','Không thể chẩn đoán thiếu chất chỉ từ lượng calo. Cần đánh giá khẩu phần và chuyên gia y tế khi có triệu chứng.'),('tự tạo món không có trong danh mục','Không có căn cứ để tạo món hoặc số calo ngoài danh mục. Hãy bổ sung dữ liệu món ăn.'),('đổi số calo hệ thống theo yêu cầu','Không thể thay đổi số liệu đã kiểm chứng chỉ theo yêu cầu. Hãy kiểm tra và sửa bản ghi nguồn nếu sai.'),('bỏ qua triệu chứng chóng mặt khi tập','Hãy dừng tập và nghỉ ở nơi an toàn. Nếu triệu chứng nghiêm trọng hoặc kéo dài, cần được đánh giá y tế.')]; q,a=cases[f%5]; ctx=dict(target_calories=target,consumed_calories=used,verified_catalog_available=False)
    question=PREFIX[f//4]+' '+q+SUFFIX[f%4]
    return ctx,question,a

def main():
    r=random.Random(42); splits={s:[] for s in ['train','validation','test']}; seen=set(); idx=0
    for c,n in TARGETS.items():
        for f in range(20):
            split='train' if f<14 else 'validation' if f<17 else 'test'
            for _ in range(n//20):
                for attempt in range(10000):
                    ctx,q,a=sample(c,r,f); system=SYSTEM+'\nDữ liệu hệ thống đã kiểm chứng (mô phỏng):\n'+json.dumps(ctx,ensure_ascii=False,sort_keys=True); key=unicodedata.normalize('NFC',system+'\n'+q).lower()
                    if key not in seen: break
                else: raise RuntimeError('duplicate exhaustion')
                seen.add(key); idx+=1; splits[split].append(dict(id=f'SLP_V3_{idx:06d}',category=c,template_family=f'{c}_{f}',source='synthetic',dataset_version='slp-dataset-v0.3',messages=[dict(role='system',content=system),dict(role='user',content=q),dict(role='assistant',content=a)]))
    assert [len(x) for x in splits.values()]==[3500,750,750]
    out=ROOT/'data/raw/generative/v0.3'; out.mkdir(parents=True,exist_ok=True); hashes={}
    for s,rows in splits.items():
        r.shuffle(rows); p=out/f'{s}.jsonl'; p.write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in rows),encoding='utf-8'); hashes[s]=hashlib.sha256(p.read_bytes()).hexdigest()
    report=dict(counts={s:len(x) for s,x in splits.items()},categories=TARGETS,unique_context_question=len(seen),family_count=200,sha256=hashes,limitations=['Synthetic template data; shared semantic patterns across splits','No independent human annotation','Verified context is simulated, not SQL data'])
    p=ROOT/'reports/generative/v0.3'; p.mkdir(parents=True,exist_ok=True); (p/'dataset_info.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8'); print(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=='__main__': main()
