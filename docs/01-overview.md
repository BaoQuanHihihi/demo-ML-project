# 01 — Tổng quan

## 1. Bối cảnh

Đồ án (repo ML-project-20261) xây dựng bộ phân loại **10 lớp** lưu lượng mạng IoT trên **NF-ToN-IoT-v2**
(16,94 triệu luồng NetFlow), so sánh LightGBM, Random Forest, MLP và Logistic regression, giải thích và chọn đặc
trưng bằng TreeSHAP. Mô hình chạy trong demo là **Logistic regression với đủ 33 đặc trưng**.
Bản demo LightGBM trước đó được tạm cất (`backend/models/README.md`); web chỉ chạy và chỉ hiện một model.

Repo `demo-ML-project` là **web demo** phục vụ báo cáo cuối kỳ: cho hội đồng *thấy* mô hình hoạt động,
*hiểu* vì sao nó quyết định như vậy và *đánh giá* nó tốt/kém ở đâu.

## 2. Mục tiêu

Web phải trả lời được 3 câu hỏi trong 3–5 phút trình bày:

1. **Mô hình làm được gì?** Đưa vào một luồng mạng → ra loại tấn công.
2. **Vì sao nó quyết định vậy?** Giải thích cục bộ bằng SHAP.
3. **Tốt đến đâu, kém ở đâu?** Số liệu trên tập test, 33 so với 8 đặc trưng, hạn chế.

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
| F2 | Trang kết quả mô hình (chỉ số, F1 từng lớp, confusion matrix, 33/8 đặc trưng, SHAP và hệ số toàn cục) | **MVP** |
| F3 | Phân loại hàng loạt từ CSV | **MVP** |
| F4 | Giám sát mô phỏng (phát lại tập test qua SSE) | Nên có — đã làm |
| F5 | What-if: thay đổi một đặc trưng, xem xác suất thay đổi | Tùy chọn — **chưa làm** |

Chi tiết: [04-features.md](04-features.md).

### Ngoài phạm vi

- Bắt gói tin/NetFlow thật từ card mạng; tích hợp nProbe.
- Huấn luyện lại mô hình trên web (huấn luyện thuộc ML-project-20261).
- Đăng nhập, phân quyền, nhiều người dùng, lưu lịch sử vào cơ sở dữ liệu.
- Triển khai công khai trên Internet.
- Dự đoán hoặc so sánh với model khác Logistic regression trên web.

## 5. Ràng buộc

- **Chạy cục bộ, không cần Internet** trong lúc demo (font, icon, thư viện biểu đồ đều đóng gói sẵn).
- **Không commit model**; người dùng tạo bằng `make model` từ `seed_0` của
  `runs/logreg/20261222-1051_logreg_e9da166` (cách làm: `backend/models/README.md`).
- **Dữ liệu vào phải được sửa đúng như lúc huấn luyện**: backend có bản port của `src/repair.py`, có test chạy thẳng
  bản gốc để đối chiếu ([03](03-model-and-data.md) mục 4.2).
- **Chỉ dùng dữ liệu tập test** để lấy mẫu/đánh giá trên web (tập train làm số liệu đẹp giả tạo).
- **Trung thực về số liệu**: hiển thị cả lớp yếu, ghi rõ chỗ nào là mô phỏng.
- Máy demo: macOS Apple Silicon, 16 GB RAM (cấu hình đã huấn luyện mô hình).

## 6. Kịch bản demo (~5 phút)

1. **Trang Kết quả (30 s)** — bài toán, dữ liệu, thẻ chỉ số: macro-F1 0,5099, trong khi luôn đoán lớp đông nhất
   chỉ được 0,0421.
2. **Phân loại một luồng (1.5 phút)** — bấm "Lấy mẫu DDoS" → thường dự đoán đúng (recall DDoS 0,92), waterfall SHAP
   chỉ ra các đặc trưng quyết định. Mẫu nào có giá trị nProbe ghi sai thì chỉ luôn khối "Sửa lỗi nProbe đã áp dụng".
3. **Ca phân loại sai (1 phút)** — bấm "Lấy mẫu bị phân loại sai" (vd Scanning → Benign) → SHAP cho thấy vì sao,
   liên hệ hạn chế của mô hình tuyến tính (Scanning F1 0,24, DoS F1 0,21).
4. **CSV (1 phút)** — tải CSV mẫu lên → phân bố lớp, accuracy, macro-F1, confusion matrix.
5. **Kết (30 s)** — quay lại trang Kết quả: 33 so với 8 đặc trưng (−0,2062 macro-F1), đặc trưng nào có hệ số mạnh nhất.

## 7. Tiêu chí thành công

- Toàn bộ kịch bản trên chạy trơn tru trên máy demo, không cần Internet.
- Mỗi thao tác chính phản hồi < 1 s (một luồng), < 5 s (CSV 5.000 dòng).
- Số liệu hiển thị trên web khớp số liệu trong bảng kết quả của ML-project-20261.
