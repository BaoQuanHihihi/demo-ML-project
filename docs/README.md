# Đặc tả ứng dụng demo-ML-project

Bộ tài liệu này là **nguồn chân lý** của ứng dụng: khi code và tài liệu lệch nhau thì sửa một trong hai
cho khớp, không để lệch.

| File | Nội dung |
|---|---|
| [01-overview.md](01-overview.md) | Mục tiêu, người dùng, phạm vi, ràng buộc, mức ưu tiên, kịch bản demo |
| [02-architecture.md](02-architecture.md) | Kiến trúc, công nghệ, cấu trúc thư mục, cấu hình, luồng dữ liệu |
| [03-model-and-data.md](03-model-and-data.md) | Mô hình, 33 đặc trưng, sửa lỗi nProbe, định dạng đầu vào, dữ liệu mẫu, chỉ số |
| [04-features.md](04-features.md) | Đặc tả từng tính năng F1–F5 kèm tiêu chí chấp nhận |
| [05-api.md](05-api.md) | Hợp đồng REST/SSE: endpoint, schema, mã lỗi |
| [06-ui.md](06-ui.md) | Trang, bố cục, thành phần giao diện, biểu đồ |
| [07-testing-and-demo.md](07-testing-and-demo.md) | Kiểm thử, chạy demo, checklist ngày bảo vệ |

## Thuật ngữ

| Thuật ngữ | Nghĩa |
|---|---|
| **Luồng (flow)** | Một bản ghi NetFlow: thống kê một kết nối mạng (byte, gói, cờ TCP, thời lượng…) |
| **Dòng test** | Một dòng sau khi ML-project-20261 bỏ trùng theo 33 đặc trưng + nhãn; `flow_count` = số luồng của CSV gốc trùng với nó |
| **Macro-F1** | Trung bình F1 của 10 lớp, mỗi lớp trọng số như nhau; là chỉ số chính của đồ án |
| **Seed** | Mỗi cấu hình được huấn luyện 5 lần với seed 0–4; bảng kết quả ghi trung bình ± độ lệch chuẩn |
| **Top-8** | 8 đặc trưng ML-project-20261 chọn theo TreeSHAP của LightGBM; Logistic regression được huấn luyện lại với riêng 8 đặc trưng này |
| **Sửa lỗi nProbe** | 5 phép sửa các giá trị công cụ xuất NetFlow ghi sai (tràn số, rác bộ nhớ), áp trước khi huấn luyện và trước khi dự đoán |
| **SHAP contribution** | Đóng góp của một đặc trưng vào raw score (logit) của một lớp, bằng hệ số × giá trị đã chuẩn hóa |
| **ML-project-20261** | Repo nghiên cứu chứa pipeline, các lần huấn luyện và dữ liệu đã xử lý |
