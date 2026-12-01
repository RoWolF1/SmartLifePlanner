"""Train a domain baseline. Old final v1.3 is development-only for v2.0."""
import hashlib
import json
import unicodedata
from pathlib import Path
from datetime import datetime
import re
import joblib
import pandas as pd
from sklearn.pipeline import Pipeline, FeatureUnion
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report, confusion_matrix

ROOT = Path(__file__).resolve().parents[1]
TRAIN = ROOT / 'data/processed/intent_v22/train.csv'
DEV = ROOT / 'data/benchmark/intent_independent/development/development.csv'
OLD = ROOT / 'data/benchmark/intent_independent/final/frozen/final.csv'
EXPECTED = '22564ac6bd7d13794e43e16dab2031eb41f7406afb3519bf49ea8dd1cf1a4b89'
# Authored synthetic hard negatives: not real user observations.
NEG = {
 'technology': ['Cài driver cho card đồ họa','Máy tính bị màn hình xanh','Sửa lỗi kết nối SQL Server','Kiểm tra dung lượng ổ cứng','Tính thời lượng pin laptop','Xem mức tiêu thụ điện của CPU','Đếm số bước trong thuật toán sắp xếp','Lập lịch chạy tác vụ Windows','Phân tích tiến độ tải tệp','Tạo bảng trong cơ sở dữ liệu','Đổi mật khẩu wifi','Viết hàm Python đọc JSON','Cấu hình máy chủ web','Kiểm tra bộ nhớ RAM','Khôi phục tệp đã xóa','Tắt thông báo ứng dụng'],
 'finance': ['Tính lãi suất tiền gửi','Kiểm tra số dư tài khoản ngân hàng','Dự báo giá cổ phiếu tháng sau','Phân tích lợi nhuận cửa hàng','Lập kế hoạch trả nợ','Tính số tiền còn thiếu để mua xe','Theo dõi chi tiêu gia đình','Tính mức thuế thu nhập','Thống kê doanh số bán hàng','So sánh tỷ giá ngoại tệ','Tính tiền điện tháng này','Đánh giá tiến độ thu hồi công nợ','Tính chi phí xây nhà','Đọc báo cáo tài chính','Tìm hiểu bảo hiểm xe máy','Lập ngân sách mua máy tính'],
 'travel': ['Lập lịch trình tham quan Đà Nẵng','Tìm chuyến bay đi Huế','Tính thời gian đi tàu','Đặt phòng khách sạn','Kiểm tra số ghế còn trống','Tìm đường đến sân bay','Tính quãng đường giữa hai thành phố','Xem giá vé xe khách','Lên kế hoạch du lịch Nhật Bản','Tìm địa điểm chụp ảnh','Đổi vé tàu hỏa','Xin visa du lịch','Tìm bãi đỗ xe','Kiểm tra giờ mở cửa bảo tàng','Tính hành lý còn được mang','Đọc bản đồ tuyến xe buýt'],
 'education': ['Giải phương trình bậc hai','Tính diện tích hình tròn','Phân tích bài thơ','Dịch đoạn văn sang tiếng Anh','Lập lịch ôn thi lập trình','Tính điểm trung bình học kỳ','Đếm số bước chứng minh định lý','Giải bài tập ma trận','Tóm tắt lịch sử nhà Trần','Viết chương trình tính giai thừa','Giải thích định luật Newton','Kiểm tra ngữ pháp tiếng Anh','Tính xác suất tung xúc xắc','Vẽ sơ đồ mạch điện','Tìm nghiệm của đa thức','Tính số tín chỉ còn thiếu'],
 'entertainment': ['Tìm phim hoạt hình hay','Hướng dẫn vượt màn chơi','Tính điểm xếp hạng trong game','Dự đoán kết quả trận đấu điện tử','Lập lịch phát sóng livestream','Tìm lời giải ô chữ','Đổi trang phục nhân vật game','Kiểm tra số lượt chơi còn lại','Tìm tên bài hát','Hướng dẫn chơi cờ vua','Chỉnh màu ảnh phong cảnh','Tạo hiệu ứng video','Tìm truyện trinh thám','Phân tích cốt truyện bộ phim','Tính sát thương nhân vật','Đếm số nhiệm vụ đã hoàn thành trong game'],
 'household': ['Tính lượng nước cần đổ vào hồ cá','Kiểm tra mực nước bồn chứa','Tính khối lượng xi măng xây tường','Lập lịch tưới cây tự động','Tính điện năng máy giặt tiêu thụ','Đo chiều cao tủ gỗ','Tính lượng sơn còn thiếu','Kiểm tra cân nặng kiện hàng','Dự báo sản lượng thu hoạch lúa','Tính thể tích bể bơi','Theo dõi tiến độ sửa nhà','Đo thời gian sạc xe điện','Tính lượng xăng đã dùng','Chọn kích thước rèm cửa','Tính áp suất đường ống','Tìm cách vệ sinh bàn phím']
}
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def norm(s):
    s=unicodedata.normalize('NFD',str(s).lower().replace('đ','d'))
    return ' '.join(re.findall(r'\w+', ''.join(c for c in s if not unicodedata.combining(c))))
def read(p): return pd.read_csv(p,encoding='utf-8-sig',keep_default_na=False)
def main():
    if sha(OLD)!=EXPECTED: raise ValueError('Frozen dataset hash mismatch')
    hashes={str(p.relative_to(ROOT)):sha(p) for p in (TRAIN,DEV,OLD)}
    train,dev,old=map(read,(TRAIN,DEV,OLD))
    assert len(train)==4200 and len(dev)==220 and len(old)==550
    assert old.sample_type.value_counts().to_dict()=={'single':400,'multi':50,'ambiguous':50,'ood':50}
    rows=[(t,'in_domain','intent_v22_train') for t in train.text]
    rows += [(r.text,'ood' if r.sample_type=='ood' else 'in_domain','old_development') for r in dev.itertuples() if r.sample_type in ('single','multi','ood')]
    for group,items in NEG.items():
        for t in items:
            for v in (t, 'Cho tôi biết cách '+t.lower(), 'Giúp mình '+t.lower(),norm(t)):
                rows.append((v,'ood','synthetic_'+group))
    df=pd.DataFrame(rows,columns=['text','label','source'])
    df['key']=df.text.map(norm)
    blocked=set(old.text.map(norm))
    df=df[~df.key.isin(blocked)&df.key.ne('')].copy()
    conflict=df.groupby('key').label.nunique()
    df=df[~df.key.isin(conflict[conflict>1].index)].drop_duplicates('key')
    assert set(df.label)=={'in_domain','ood'}
    model=Pipeline([('features',FeatureUnion([('word',TfidfVectorizer(strip_accents='unicode',ngram_range=(1,2),sublinear_tf=True)),('char',TfidfVectorizer(analyzer='char',strip_accents='unicode',ngram_range=(2,5),sublinear_tf=True))])),('classifier',LogisticRegression(C=5,class_weight='balanced',max_iter=2000,random_state=42))])
    print('Training counts:',df.label.value_counts().to_dict(),flush=True)
    model.fit(df.text,df.label)
    pred=old.copy()
    pred['domain_prediction']=model.predict(old.text)
    pred['ood_probability']=model.predict_proba(old.text)[:,list(model.classes_).index('ood')]
    pred['domain_expected']=pred.sample_type.map({'single':'in_domain','multi':'in_domain','ood':'ood','ambiguous':'unscored'})
    scored=pred[pred.domain_expected!='unscored']
    report=classification_report(scored.domain_expected,scored.domain_prediction,output_dict=True,zero_division=0)
    cm=confusion_matrix(scored.domain_expected,scored.domain_prediction,labels=['in_domain','ood']).tolist()
    for p in (TRAIN,DEV,OLD):
        assert sha(p)==hashes[str(p.relative_to(ROOT))]
    run=ROOT/'reports/domain_v20'/datetime.now().strftime('%Y%m%d_%H%M%S_%f')
    run.mkdir(parents=True,exist_ok=False)
    joblib.dump(model,run/'model.joblib')
    df.to_csv(run/'training_data.csv',index=False,encoding='utf-8-sig')
    pred.to_csv(run/'development_predictions.csv',index=False,encoding='utf-8-sig')
    result={'version':'domain-v2.0-baseline','training_counts':df.label.value_counts().to_dict(),'source_hashes':hashes,'model_sha256':sha(run/'model.joblib'),'evaluation_scope':'old final v1.3 reused as v2.0 development; NOT independent','scored_samples':len(scored),'ambiguous_unscored':50,'confusion_matrix_labels':['in_domain','ood'],'confusion_matrix':cm,'classification_report':report,'synthetic_negatives':True,'integration_ready':False}
    (run/'evaluation_report.json').write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding='utf-8')
    print(json.dumps(result,indent=2,ensure_ascii=False)); print('Reports:',run)
if __name__=='__main__': main()
