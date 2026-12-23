# 07 — Kiểm thử và chạy demo

## 1. Chiến lược kiểm thử

Mục tiêu độ phủ ≥ 80% cho `backend/app` và phần logic frontend (`lib/`, hook, hàm xử lý dữ liệu).
Viết test trước khi cài đặt (TDD).

### Backend (`pytest`)

| Nhóm | Nội dung chính |
|---|---|
| `tests/unit/test_model_service.py`, `test_model_inference.py` | Từ chối model sai đặc trưng / sai số lớp / sai nguồn; xác suất khớp pipeline sklearn gốc; tổng = 1; bất biến SHAP `bias + Σ = raw`; `softmax(raw) = proba`; top-k và `others_contribution` đúng |
| `tests/unit/test_flow_predictor.py`, `test_lightgbm_service.py` | Phần dùng chung (softmax, top-k); LightGBM tạm cất vẫn nạp được và ra đúng confusion matrix của nó |
| `tests/unit/test_repair.py` | Giá trị biên của từng phép sửa ở mục 4.2 của [03](03-model-and-data.md), thứ tự các phép, không sửa đầu vào |
| `tests/unit/test_repair_reference.py` | Chạy thẳng `src/repair.py` của ML-project-20261 và so từng giá trị trên luồng biên và 20.000 luồng ngẫu nhiên (skip khi không có dự án đó) |
| `tests/unit/test_raw_netflow.py` | Kiểm tra từng ô ở mục 4.1 (thiếu cột liệt kê đủ, thừa cột bỏ qua, âm / NaN / inf / vượt giới hạn → lỗi); `transforms` và lý do; nhãn `Attack`; hàm thuần |
| `tests/unit/test_batch_parse.py`, `test_batch_metrics.py` | Header thiếu cột → 422 trước khi đọc dữ liệu; cột thừa bỏ qua; nhãn `Attack`; loại dòng lỗi; > 50% lỗi → 422; accuracy/macro-F1 khớp sklearn |
| `tests/api/test_predict.py`, `test_samples.py`, `test_meta.py`, `test_batch.py` | Hợp đồng raw: 33 trường, `processed_features`/`transforms`, waterfall `value` raw + `processed_value`, giá trị gợi ý trong `/api/meta`, batch (file mẫu khớp tính độc lập; dòng mẫu khớp `pred` đã xuất) |
| `tests/api/` | Mỗi endpoint: ca thành công, 400/404/413/422, định dạng lỗi chung |
| `tests/api/test_report.py` | Số trong `report.json` khớp số tham chiếu ở mục 6 của [03](03-model-and-data.md); tổng confusion matrix |
| `tests/unit/test_stream_service.py`, `tests/api/test_stream.py` | F4: cùng seed → cùng 100 sự kiện đầu ở mọi tốc độ; hai chế độ lấy mẫu đúng phân bố; giới hạn tốc độ; heartbeat; client ngắt → dừng ≤ 1 s, kể cả khi dự đoán đang kẹt; dự đoán không chặn event loop. Gọi thẳng ASGI qua `tests/asgi_stream.py` vì `TestClient` không đọc được luồng vô hạn |
| `tests/scripts/test_export_*.py` | Xuất `model.json` từ pipeline sklearn; hàm thuần của `scripts/export_samples.py` (chia hạn mức, rút mẫu, tìm dòng gốc, miền giá trị, report, tự kiểm tra, ghi tất định); test `export` chạy lại cả script trên CSV gốc → file giống hệt `backend/data/` |

- Test cần model thật đánh dấu `@pytest.mark.model`; tự **bỏ qua** (skip) khi chưa tạo model, để CI không có
  model vẫn chạy phần còn lại. `@pytest.mark.export` cần thêm CSV gốc và mất 30–40 giây.
- Dùng `httpx.AsyncClient` / `TestClient` của FastAPI cho test API.

### Frontend (Vitest + Testing Library)

- Hàm thuần: định dạng số, ánh xạ màu lớp, dựng dữ liệu waterfall, chuẩn hóa confusion matrix.
- Component: form validate và đánh dấu đúng trường; bảng lọc/phân trang; các trạng thái tải/lỗi/rỗng
  (mock API bằng MSW).
- F4: bộ đệm vòng, gom số liệu, hook `useFlowStream` và trang Giám sát (thay `EventSource` bằng
  `src/test/fakeEventSource.ts`).

### E2E — các luồng quan trọng

Chưa có bộ test E2E tự động; bấm tay các luồng này trước buổi demo.

1. Lấy mẫu DDoS → Phân loại → thấy lớp dự đoán và biểu đồ SHAP.
2. Dùng `batch_small.csv` → thấy confusion matrix và chỉ số.
3. Trang Kết quả hiển thị đúng macro-F1 `0.5099`.
4. Trang Giám sát: Bắt đầu → số đếm chạy → bấm một cảnh báo → thấy chi tiết → Tạm dừng → Đặt lại.

## 2. Hiệu năng (đo trên máy demo)

| Thao tác | Ngưỡng |
|---|---|
| `POST /api/predict` (có SHAP) | < 300 ms |
| `POST /api/batch` 5,000 dòng | < 5 s |
| Khởi động backend (nạp model) | < 10 s |

Test đo hai ngưỡng đầu chỉ đúng khi máy rảnh: chạy song song với việc nặng khác thì `/api/predict` có thể vượt 300 ms và
test báo hỏng.

## 3. Chạy demo

```bash
# một lần (trước đó tạo model bằng `make model`, xem mục 2 của README ở gốc repo)
cd backend && uv sync && cd ../frontend && pnpm install && cd ..

# mỗi lần demo
make dev            # backend :8000 + frontend :5173
```

Bản demo cuối nên chạy bằng build production của frontend (`pnpm build && pnpm preview`, hoặc để FastAPI phục
vụ `frontend/dist`) để tránh độ trễ của dev server.

## 4. Checklist ngày bảo vệ

- [ ] Rút dây mạng/tắt Wi-Fi và chạy thử toàn bộ kịch bản (mục 6 của [01](01-overview.md)).
- [ ] Khởi động backend + frontend **trước** khi vào phòng; mở sẵn tab trang Kết quả.
- [ ] Đã mở thử trước vài mẫu của các lớp sẽ trình bày.
- [ ] Độ phân giải 1280×720, zoom trình duyệt 110–125%, chế độ sáng.
- [ ] Tắt thông báo hệ thống, chế độ "Không làm phiền".
- [ ] Có **video quay sẵn** toàn bộ kịch bản làm phương án dự phòng.
- [ ] Sạc đầy pin / cắm sạc; có sẵn bộ chuyển HDMI.
