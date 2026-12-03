# BÁO CÁO HOÀN THÀNH NHIỆM VỤ
## Hoàn thiện quy trình gợi ý thực đơn cá nhân hóa – Meal Plan V2

**Dự án:** SmartLifePlanner – Life Smart  
**Ngày thực hiện:** 04/12/2026  
**Nhánh phát triển:** `feature/hybrid-ai-v0.3`

## 1. Mục tiêu

Hoàn thiện gợi ý thực đơn dựa trên dữ liệu món ăn, thông tin người dùng, mục tiêu năng lượng, ngân sách và tiêu chí cá nhân hóa. Trả về kết quả phù hợp khi có dữ liệu đáp ứng điều kiện và thông báo rõ ràng khi không tìm được thực đơn.

## 2. Công việc đã thực hiện

- Kiểm tra quy tắc gợi ý hiện có và dữ liệu SQL Server.
- Sử dụng mục tiêu calo từ hồ sơ, hỗ trợ tùy chỉnh mục tiêu, ngân sách, ưu tiên và từ khóa cần tránh.
- Hỗ trợ khẩu phần 1, 1.5 và 2; tính năng lượng và chi phí tương ứng.
- Lưu thực đơn và tiêu chí cá nhân hóa; đồng bộ nhật ký ăn uống.
- Xử lý trường hợp không tìm được thực đơn và giữ nguyên kế hoạch cũ.

Commit phiên bản trước: `beb4bcb` – Complete Task 10 personalized meal plan generator (đã push theo log người dùng). Chưa xác nhận commit/push riêng cho V2.

## 3. Quy trình hoạt động

1. Người dùng mở chức năng tạo thực đơn.
2. Tiếp nhận mục tiêu calo, ngân sách, ưu tiên và từ khóa cần tránh.
3. Truy xuất món đang hoạt động, lọc theo điều kiện.
4. Xem xét tổ hợp ba bữa và khẩu phần.
5. Chọn kết quả theo tiêu chí và giới hạn ngân sách.
6. Lưu vào `DailyMeals`, hiển thị năng lượng, chi phí và dinh dưỡng ước tính.
7. Nếu không có kết quả phù hợp, thông báo và giữ thực đơn cũ.

## 4. Cập nhật cơ sở dữ liệu

| Trường | Chức năng |
|---|---|
| PortionUnits | Đơn vị khẩu phần |
| PlanTargetCalories | Mục tiêu năng lượng |
| PlanBudget | Ngân sách tối đa |
| PlanAvoidFoods | Từ khóa cần tránh |
| PlanFocus | Tiêu chí ưu tiên |
| IsEaten | Trạng thái đã ăn (trường hiện có) |

Quy đổi: 2, 3, 4 đơn vị tương ứng 1, 1.5, 2 khẩu phần.

- `TotalCalories = Calories * PortionUnits / 2`
- `TotalPrice = Price * PortionUnits / 2`

### 4.1. Chuẩn bị và cập nhật schema

![Hình 05 – Tệp tổng hợp mã nguồn phục vụ nâng cấp V2.](images/05_223506.png)

*Hình 05. Tệp tổng hợp mã nguồn phục vụ nâng cấp V2.*

![Hình 06 – Lỗi Invalid column name khi chạy migration ban đầu.](images/06_223922.png)

*Hình 06. Lỗi Invalid column name khi chạy migration ban đầu.*

![Hình 07 – Migration thành công; dữ liệu cũ có PortionUnits = 2.](images/07_224014.png)

*Hình 07. Migration thành công; dữ liệu cũ có PortionUnits = 2.*

![Hình 08 – Lỗi cổng 5260 đang được sử dụng khi khởi chạy.](images/08_224509.png)

*Hình 08. Lỗi cổng 5260 đang được sử dụng khi khởi chạy.*

## 5. Kết quả kiểm thử thực tế

### 5.1. Kiểm tra dữ liệu và quy tắc gợi ý

Ban đầu truy vấn nhầm database master, sau đó chuyển sang SmartLifePlanner và truy vấn thành công.

| Bữa | Số món | Calo thấp nhất | Calo cao nhất |
|---|---:|---:|---:|
| Sáng | 10 | 290 | 480 |
| Trưa | 10 | 380 | 620 |
| Tối | 9 | 320 | 440 |
| Tổng | 29 | | |

Thử tổ hợp khẩu phần cố định cho kết quả đầu 1.540 kcal, chênh 911 kcal so với mục tiêu 2.451. Khi cho phép thay đổi khẩu phần, kết quả đầu đạt 2.165 kcal trong ngân sách 120.000 đồng. Đây là thử nghiệm SQL, không đồng nhất với kết quả thuật toán trên web.

![Hình 01 – Lỗi truy vấn ban đầu do đang chọn database master.](images/01_222636.png)

*Hình 01. Lỗi truy vấn ban đầu do đang chọn database master.*

![Hình 02 – Thống kê 29 món đang hoạt động theo loại bữa.](images/02_222749.png)

*Hình 02. Thống kê 29 món đang hoạt động theo loại bữa.*

![Hình 03 – Thử tổ hợp ba bữa với khẩu phần cố định; tối đa trong kết quả là 1.540 kcal.](images/03_222915.png)

*Hình 03. Thử tổ hợp ba bữa với khẩu phần cố định; tối đa trong kết quả là 1.540 kcal.*

![Hình 04 – Thử tổ hợp có điều chỉnh khẩu phần; kết quả đầu 2.165 kcal, 120.000 đồng.](images/04_222958.png)

*Hình 04. Thử tổ hợp có điều chỉnh khẩu phần; kết quả đầu 2.165 kcal, 120.000 đồng.*

### 5.2. Tạo thực đơn cá nhân hóa

Mục tiêu 2.451 kcal, ngân sách 120.000 đồng.

| Bữa | Món | Khẩu phần | kcal | Chi phí (đ) |
|---|---|---:|---:|---:|
| Sáng | Xôi xéo chà bông | 1.5 | 675 | 30.000 |
| Trưa | Cơm gà xối mỡ & dưa chuột | 1.5 | 930 | 52.500 |
| Tối | Đậu hũ sốt cà chua & rau luộc | 1.5 | 480 | 37.500 |
| Tổng | | | 2.085 | 120.000 |

Đạt 85,07% mục tiêu, thiếu 366 kcal. PASS về tạo đủ ba bữa và không vượt ngân sách; chưa đạt sát mục tiêu năng lượng.

![Hình 09 – Giao diện tổng hợp thực đơn 2.085 kcal.](images/09_224827.png)

*Hình 09. Giao diện tổng hợp thực đơn 2.085 kcal.*

![Hình 10 – Chi tiết ba bữa và khẩu phần của thực đơn 2.085 kcal.](images/10_224832.png)

*Hình 10. Chi tiết ba bữa và khẩu phần của thực đơn 2.085 kcal.*

### 5.3. Lọc món cần tránh

Nhập từ khóa `bò`, mục tiêu 2.451 kcal và ngân sách 120.000 đồng. Kết quả mẫu không có tên món chứa từ khóa cần tránh. PASS trong phạm vi mẫu; không chứng minh an toàn dị ứng.

![Hình 11 – Thiết lập mục tiêu 2.451 kcal, ngân sách 120.000 đồng, tránh từ khóa bò.](images/11_225011.png)

*Hình 11. Thiết lập mục tiêu 2.451 kcal, ngân sách 120.000 đồng, tránh từ khóa bò.*

![Hình 12 – Kết quả thực đơn với bộ tiêu chí đã chọn.](images/12_225028.png)

*Hình 12. Kết quả thực đơn với bộ tiêu chí đã chọn.*

### 5.4. Ngân sách không đủ

Với ngân sách 50.000 đồng, hệ thống thông báo không tìm được thực đơn và giữ nguyên kế hoạch cũ. PASS.

![Hình 13 – Thông báo không tìm được thực đơn với ngân sách 50.000 đồng; giữ thực đơn cũ.](images/13_225043.png)

*Hình 13. Thông báo không tìm được thực đơn với ngân sách 50.000 đồng; giữ thực đơn cũ.*

### 5.5. Thực đơn sau thay đổi và lưu SQL Server

| Bữa | Món | Khẩu phần | kcal | Chi phí (đ) |
|---|---|---:|---:|---:|
| Sáng | Bánh mì ốp la | 1 | 390 | 25.000 |
| Trưa | Cơm đậu phụ sốt cà | 1.5 | 675 | 45.000 |
| Tối | Cơm trứng và rau luộc | 1.5 | 645 | 45.000 |
| Tổng | | | 1.710 | 115.000 |

SQL xác nhận UserId = 2, PlanDate = 2026-12-04:

| DailyMealId | MealId | PortionUnits | PlanTargetCalories | PlanBudget |
|---:|---:|---:|---:|---:|
| 51 | 21 | 2 | 2451 | 120000 |
| 52 | 25 | 3 | 2451 | 120000 |
| 53 | 33 | 3 | 2451 | 120000 |

PlanAvoidFoods = `bò`, PlanFocus = `Balanced`. PASS lưu thực đơn và tiêu chí.

![Hình 14 – Thực đơn sau thay đổi: 1.710 kcal, 115.000 đồng.](images/14_225101.png)

*Hình 14. Thực đơn sau thay đổi: 1.710 kcal, 115.000 đồng.*

![Hình 19 – SQL xác nhận lưu khẩu phần và các tiêu chí cá nhân hóa.](images/19_225315.png)

*Hình 19. SQL xác nhận lưu khẩu phần và các tiêu chí cá nhân hóa.*

![Hình 20 – JOIN DailyMeals và Meals xác nhận calo từng bữa.](images/20_225353.png)

*Hình 20. JOIN DailyMeals và Meals xác nhận calo từng bữa.*

### 5.6. Nhật ký ăn uống và phân tích

Khi đánh dấu đủ ba bữa, tổng calo thực tế là 1.710 kcal. Khi bỏ đánh dấu, tổng về 0 kcal. PASS tại thời điểm thao tác. Trang phân tích được mở để kiểm tra lịch sử; chưa xác nhận đầy đủ đồng bộ sau tải lại.

![Hình 15 – Nhật ký ăn uống trước khi đánh dấu.](images/15_225112.png)

*Hình 15. Nhật ký ăn uống trước khi đánh dấu.*

![Hình 16 – Đánh dấu đủ ba bữa: 1.710 kcal.](images/16_225208.png)

*Hình 16. Đánh dấu đủ ba bữa: 1.710 kcal.*

![Hình 17 – Bỏ đánh dấu: tổng thực tế trở về 0 kcal.](images/17_225218.png)

*Hình 17. Bỏ đánh dấu: tổng thực tế trở về 0 kcal.*

![Hình 18 – Trang phân tích sức khỏe và lịch sử.](images/18_225239.png)

*Hình 18. Trang phân tích sức khỏe và lịch sử.*

### 5.7. Kiểm tra API

Các request thực đơn, cập nhật nhật ký và thống kê được quan sát trả HTTP 200. Response khi đánh dấu bữa sáng:

```json
{"success":true,"isEaten":true,"totalConsumed":390}
```

SQL xác nhận bữa sáng đã được lưu trạng thái IsEaten = 1 tại thời điểm kiểm tra. PASS.

![Hình 21 – Network: các request cập nhật và thống kê trả HTTP 200.](images/21_225445.png)

*Hình 21. Network: các request cập nhật và thống kê trả HTTP 200.*

![Hình 22 – Response JSON xác nhận bữa sáng đã ăn, totalConsumed = 390.](images/22_225548.png)

*Hình 22. Response JSON xác nhận bữa sáng đã ăn, totalConsumed = 390.*

![Hình 23 – SQL xác nhận IsEaten = 1 cho bữa sáng.](images/23_225617.png)

*Hình 23. SQL xác nhận IsEaten = 1 cho bữa sáng.*

### 5.8. Kiểm tra tải lại trang

Trước tải lại, giao diện hiển thị 1.710 kcal. Sau tải lại, giao diện hiển thị 0 kcal; SQL ghi nhận IsEaten = 0, 1, 1, tương ứng 1.320 kcal đã ăn. FAIL về khôi phục trạng thái; chưa xác định nguyên nhân gốc. Network còn ghi nhận `run-ml-prediction` trả 404, ngoài phạm vi chức năng gợi ý thực đơn.

![Hình 24 – Đánh dấu cả ba bữa; tổng 1.710 kcal và các request Network.](images/24_225710.png)

*Hình 24. Đánh dấu cả ba bữa; tổng 1.710 kcal và các request Network.*

![Hình 25 – Sau tải lại, giao diện hiển thị 0 kcal; có request dự đoán trả 404.](images/25_230127.png)

*Hình 25. Sau tải lại, giao diện hiển thị 0 kcal; có request dự đoán trả 404.*

![Hình 26 – SQL sau tải lại: IsEaten lần lượt 0, 1, 1; tổng đã ăn trong DB 1.320 kcal.](images/26_230330.png)

*Hình 26. SQL sau tải lại: IsEaten lần lượt 0, 1, 1; tổng đã ăn trong DB 1.320 kcal.*

## 6. Tổng hợp kết quả

| STT | Hạng mục | Kết quả |
|---:|---|---|
| 1 | Truy xuất món ăn | PASS |
| 2 | Tạo đủ ba bữa | PASS |
| 3 | Cá nhân hóa mục tiêu calo | PASS |
| 4 | Giới hạn ngân sách | PASS |
| 5 | Lọc từ khóa trong mẫu | PASS |
| 6 | Điều chỉnh khẩu phần | PASS |
| 7 | Tính tổng năng lượng | PASS |
| 8 | Tính tổng chi phí | PASS |
| 9 | Lưu thực đơn SQL Server | PASS |
| 10 | Thông báo không tìm được thực đơn | PASS |
| 11 | Giữ thực đơn cũ | PASS |
| 12 | Đồng bộ nhật ký tại thời điểm thao tác | PASS |
| 13 | Đánh dấu đã ăn | PASS |
| 14 | Khôi phục trạng thái sau F5 | FAIL |
| 15 | Thiếu dữ liệu nguồn | Chưa kiểm thử |

Tổng: 13/15 hạng mục đạt (86,67%), 1 lỗi, 1 chưa kiểm thử. Đây là thống kê hạng mục kiểm thử, không phải tỷ lệ chính xác của mô hình.

## 7. Hạn chế và hướng phát triển

- Kho món ăn còn hạn chế; kết quả chưa luôn sát mục tiêu năng lượng.
- Carbs, Protein, Fat là ước tính theo tỷ lệ 50/25/25, không phải thành phần thực tế từng món.
- Lọc từ khóa không bảo đảm an toàn dị ứng.
- Chưa khôi phục chính xác trạng thái đã ăn sau F5; tạm hoãn xử lý theo phạm vi nhiệm vụ.
- Chưa kiểm thử riêng trường hợp thiếu dữ liệu nguồn; cần bổ sung.
- Cần mở rộng dữ liệu và cải thiện tối ưu đa tiêu chí.

## 8. Kết luận

Meal Plan V2 cơ bản hoàn thành chức năng chính: tạo thực đơn dựa trên dữ liệu món ăn, mục tiêu calo, ngân sách và tiêu chí người dùng; lưu SQL Server và thông báo khi không tìm được kết quả. Các hạn chế được ghi nhận minh bạch để tiếp tục phát triển.

**Trạng thái: Cơ bản hoàn thành chức năng chính, chưa hoàn tất toàn bộ kiểm thử.**

**Minh chứng:** 26 ảnh chụp thực tế, được đặt cạnh nội dung tương ứng. Không đưa ảnh đăng nhập GitHub vào vì không thuộc kiểm thử Meal Plan V2.
