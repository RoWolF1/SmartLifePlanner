from pathlib import Path
from datetime import datetime
from copy import deepcopy
import json
from app.schemas import RecommendationRequest
from app.hybrid.meal_service import recommend_meals_hybrid
from app.hybrid.output_validator import validate_recommendation_output
from app.hybrid.safety_guardrails import validate_meal_request

BASE = dict(message='Gợi ý bữa tối', profile=dict(user_id=1,age=21,gender='Nam',height=173,weight=60,activity_level='Vận động vừa',goal='Giảm cân',bmi=20.05,bmr=1581.25,tdee=2450.94,target_calories=1951),meal_type='dinner',target_date='2026-12-01',consumed_calories=1351,meals=[dict(meal_id=i,meal_name=n,meal_type=t,calories=c) for i,n,t,c in [(1,'Cá kho','dinner',440),(2,'Đậu hũ','dinner',320),(3,'Cơm thịt','dinner',850),(4,'Bánh mì','breakfast',200)]])
def main():
    req=RecommendationRequest.model_validate(BASE)
    results=[]
    def test(name, fn, reject=False):
        try:
            fn()
            passed=not reject
            detail='Returned normally'
        except ValueError as e:
            passed=reject; detail=str(e)
        except Exception as e:
            passed=False; detail=repr(e)
        results.append(dict(test=name,passed=passed,detail=detail)); print('[PASS]' if passed else '[FAIL]',name,detail)
    def ensure(ok):
        if not ok: raise AssertionError('Unexpected result')
    def run(**changes):
        return recommend_meals_hybrid(req.model_copy(update=changes))
    test('budget and catalog filter',lambda: ensure(run()['meal_budget']==600 and {m['meal_id'] for m in run()['recommendations']}=={1,2}))
    test('zero remaining',lambda: ensure(run(consumed_calories=1951)['recommendations']==[]))
    test('over target',lambda: ensure(run(consumed_calories=2000)['recommendations']==[]))
    test('empty catalog',lambda: ensure(run(meals=[])['recommendations']==[]))
    test('top k',lambda: ensure(len(run(top_k=1)['recommendations'])==1))
    for name, changes in [('negative consumption',dict(consumed_calories=-1)),('nonfinite consumption',dict(consumed_calories=float('nan'))),('invalid meal type',dict(meal_type='other')),('duplicate ID',dict(meals=req.meals+[req.meals[0]])),('invalid age',dict(profile=req.profile.model_copy(update={'age':17}))),('invalid meal calories',dict(meals=[req.meals[0].model_copy(update={'calories':0})]))]:
        test(name,lambda changes=changes: validate_meal_request(req.model_copy(update=changes)),True)
    try: good=run()
    except Exception: good=None
    for name, field, value in [('wrong remaining','remaining_calories',999),('wrong budget','meal_budget',999)]:
        def corrupt(field=field,value=value):
            if good is None: raise RuntimeError('Baseline unavailable')
            bad=deepcopy(good); bad[field]=value; validate_recommendation_output(req,bad)
        test(name,corrupt,True)
    for name,field,value in [('invented meal','meal_id',999),('changed calories','calories',999),('invalid score','score',float('nan'))]:
        def corrupt(field=field,value=value):
            if not good or not good['recommendations']: raise RuntimeError('Baseline unavailable')
            bad=deepcopy(good); bad['recommendations'][0][field]=value; validate_recommendation_output(req,bad)
        test(name,corrupt,True)
    out=Path(__file__).resolve().parents[1]/'reports'/'hybrid_services'/datetime.now().strftime('%Y%m%d_%H%M%S_%f'); out.mkdir(parents=True)
    passed=sum(r['passed'] for r in results)
    (out/'evaluation_report.json').write_text(json.dumps(dict(passed=passed,total=len(results),synthetic_tests=True,api_integrated=False,tests=results),ensure_ascii=False,indent=2),encoding='utf-8')
    print(f'Passed {passed}/{len(results)}; Reports: {out}')
    if passed!=len(results): raise SystemExit(1)
if __name__=='__main__': main()
