(()=>{'use strict';
const by=id=>document.getElementById(id);
const put=(id,v)=>{const e=by(id);if(e)e.textContent=v;};
const fmt=n=>Number(n).toLocaleString('vi-VN',{maximumFractionDigits:1});
const valid=n=>typeof n==='number'&&Number.isFinite(n);
const reset=()=>{put('v6Energy','Chưa đủ dữ liệu');put('v6Sleep','Chưa ghi nhận');put('v6Status','Đăng nhập để xem dữ liệu cá nhân.');};
if(typeof lsRenderHome==='function'){const old=lsRenderHome;lsRenderHome=function(d){const r=old.apply(this,arguments);if(!d||!getToken()){reset();return r;}put('v6Status','Tổng hợp theo quy tắc từ dữ liệu hiện tại, không phải chẩn đoán.');put('v6Energy',valid(d.targetCalories)&&d.targetCalories>0&&valid(d.caloriesConsumed)?(d.caloriesConsumed>d.targetCalories?'Vượt '+fmt(d.caloriesConsumed-d.targetCalories):'Còn '+fmt(d.targetCalories-d.caloriesConsumed))+' kcal':'Chưa đủ dữ liệu');put('v6Sleep',valid(d.latestSleep?.durationMinutes)?fmt(d.latestSleep.durationMinutes/60)+' giờ':'Chưa ghi nhận');return r;};}
if(typeof lsResetHome==='function'){const old=lsResetHome;lsResetHome=function(){const r=old.apply(this,arguments);reset();return r;};}
by('v6Chat')?.addEventListener('click',()=>{if(by('chatWindow')?.style.display!=='flex')toggleChatWindow();});
const modal=by('modalDetailedNutrition');if(modal){const sync=()=>{const data=typeof currentDayPlanData!=='undefined'?currentDayPlanData:null;const m=data?.macro;put('v6TargetCalories',valid(data?.targetCalories)?fmt(data.targetCalories)+' kcal':'—');for(const [id,key] of [['v6TargetCarbs','targetCarbs'],['v6TargetFat','targetFat'],['v6TargetProtein','targetProtein']])put(id,valid(m?.[key])?fmt(m[key])+'g':'—');};new MutationObserver(sync).observe(modal,{attributes:true,attributeFilter:['style','class']});sync();}
reset();})();
