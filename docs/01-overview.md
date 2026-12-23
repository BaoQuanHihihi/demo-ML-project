# 01 — Tổng quan

## 1. Bối cảnh

Đồ án (repo ML-project-20261) xây dựng bộ phân loại **10 lớp** lưu lượng mạng IoT trên **NF-ToN-IoT-v2**
(16,94 triệu luồng NetFlow), so sánh LightGBM, Random Forest, MLP và Logistic regression, giải thích và chọn đặc
trưng bằng TreeSHAP. Mô hình chạy trong demo là **LightGBM với đủ 33 đặc trưng**, cấu hình có macro-F1 test cao nhất.

Repo `demo-ML-project` là **web demo** phục vụ báo cáo cuối kỳ: cho hội đồng *thấy* mô hình hoạt động,
*hiểu* vì sao nó quyết định như vậy và *đánh giá* nó tốt/kém ở đâu.

## 2. Mục tiêu

Web phải trả lời được 3 câu hỏi trong 3–5 phút trình bày:

1. **Mô hình làm được gì?** Đưa vào một luồng mạng → ra loại tấn công.
2. **Vì sao nó quyết định vậy?** Giải thích cục bộ bằng TreeSHAP.
3. **Tốt đến đâu, kém ở đâu?** Số liệu trên tập test, so sánh 4 model ở 33 và 8 đặc trưng, hạn chế.

## 3. Người dùng

| Người dùng | Nhu cầu |
|---|---|
| Sinh viên trình bày (người điều khiển demo) | Thao tác nhanh, ít gõ, kết quả ổn định, không lỗi giữa chừng |
| Hội đồng / giảng viên (người xem) | Hiểu ngay kết quả bằng hình ảnh; thấy số liệu trung thực; có thể yêu cầu thử một ca bất kỳ |
| Người đọc repo sau này | Clone về, đọc README, chạy được với model của ML-project-20261 |

## 4. Phạm vi

### Trong phạm vi

| Mã | Tính năng | Mức ưu tiên |
|---|---|---|
| F1 | Phân loại một luồng + giải thích SHAP cục bộ | **MVP** |
| F2 | Trang kết quả mô hình (chỉ số, F1 từng lớp, confusion matrix, 4 model × 33/8 đặc trưng, SHAP toàn cục) | **MVP** |
| F3 | Phân loại hàng loạt từ CSV | **MVP** |
| F4 | Giám sát mô phỏng (phát lại tập test qua SSE) | Nên có — đã làm |
| F5 | What-if: thay đổi một đặc trưng, xem xác suất thay đổi | Tùy chọn — **chưa làm** |

Chi tiết: [04-features.md](04-features.md).

### Ngoài phạm vi

- Bắt gói tin/NetFlow thật từ card mạng; tích hợp nProbe.
- Huấn luyện lại mô hình trên web (huấn luyện thuộc ML-project-20261).
- Đăng nhập, phân quyền, nhiều người dùng, lưu lịch sử vào cơ sở dữ liệu.
- Triển khai công khai trên Internet.
- Dự đoán bằng model khác LightGBM trên web (3 model còn lại chỉ xuất hiện ở bảng so sánh của trang Kết quả).

## 5. Ràng buộc

- **Chạy cục bộ, không cần Internet** trong lúc demo (font, icon, thư viện biểu đồ đều đóng gói sẵn).
- **Không commit model**; người dùng tự tải `seed_0` của `runs/lgbm/20261222-1054_lgbm_e9da166` từ
  [Google Drive](https://drive.google.com/drive/folders/1c43tT1wDRc09fJZBOnR5h750y_vuO0HW) (cách làm: `backend/models/README.md`).
- **Dữ liệu vào phải được sửa đúng như lúc huấn luyện**: backend có bản port của `src/repair.py`, có test chạy thẳng
  bản gốc để đối chiếu ([03](03-model-and-data.md) mục 4.2).
- **Chỉ dùng dữ liệu tập test** để lấy mẫu/đánh giá trên web (tập train làm số liệu đẹp giả tạo).
- **Trung thực về số liệu**: hiển thị cả lớp yếu, ghi rõ chỗ nào là mô phỏng.
- Máy demo: macOS Apple Silicon, 16 GB RAM (cấu hình đã huấn luyện mô hình).

## 6. Kịch bản demo (~5 phút)

1. **Trang Kết quả (30 s)** — bài toán, dữ liệu, thẻ chỉ số: macro-F1 0,7682 ± 0,0020 qua 5 seed, trong khi
   luôn đoán lớp đông nhất chỉ được 0,0421; LightGBM cao hơn Random Forest, MLP và Logistic regression.
2. **Phân loại một luồng (1.5 phút)** — bấm "Lấy mẫu DDoS" → dự đoán đúng, xác suất ~1, waterfall SHAP
   chỉ ra các đặc trưng quyết định. Mẫu nào có giá trị nProbe ghi sai thì chỉ luôn khối "Sửa lỗi nProbe đã áp dụng".
3. **Ca phân loại sai (1 phút)** — bấm "Lấy mẫu bị phân loại sai" (vd Scanning → Benign) → SHAP cho thấy vì sao,
   liên hệ hạn chế (Scanning F1 0,62, DoS F1 0,43).
4. **CSV (1 phút)** — tải CSV mẫu lên → phân bố lớp, accuracy, macro-F1, confusion matrix.
5. **Kết (30 s)** — quay lại trang Kết quả: 33 so với 8 đặc trưng (−0,0200 macro-F1), đường macro-F1 theo k.

## 7. Tiêu chí thành công

- Toàn bộ kịch bản trên chạy trơn tru trên máy demo, không cần Internet.
- Mỗi thao tác chính phản hồi < 1 s (một luồng), < 5 s (CSV 5.000 dòng).
- Số liệu hiển thị trên web khớp số liệu trong bảng kết quả của ML-project-20261.
