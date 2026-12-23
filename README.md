# demo-ML-project — Web demo phân loại tấn công mạng IoT

Web demo cho đồ án **phân loại 10 lớp lưu lượng NetFlow** trên bộ dữ liệu **NF-ToN-IoT-v2**. Mô hình là **Logistic regression dùng đủ
33 đặc trưng**, huấn luyện ở repo [**ML-project-20261**](https://github.com/BaoQuanHihihi/ML-project-20261).

Tính năng (ứng với 4 mục trên thanh bên):

- **Mẫu đơn lẻ**: nhập một luồng NetFlow gốc (hoặc lấy mẫu từ tập test) → lớp dự đoán, xác suất 10 lớp, các
  giá trị nProbe ghi sai đã được sửa, giải thích SHAP cục bộ.
- **Phân tích hàng loạt**: tải CSV NetFlow lên → bảng dự đoán, phân bố lớp, chỉ số nếu file có nhãn; lọc theo lớp, xem SHAP từng dòng, tải kết quả CSV.
- **Giám sát**: phát lại luồng của tập test ở 1–50 luồng/giây, model dự đoán thật; số đếm, biểu đồ 60 giây và danh sách cảnh báo (bấm để xem SHAP).
- **Kết quả**: chỉ số của Logistic regression trên tập test, 33 so với 8 đặc trưng, F1 từng lớp, confusion matrix, hệ số.

Đặc tả chi tiết: [`docs/`](docs/README.md).

## Công nghệ

| Phần | Công nghệ |
|---|---|
| Backend | Python 3.14, FastAPI, numpy, pandas, quản lý bằng `uv` |
| Frontend | React 19, TypeScript, Vite 8, Tailwind CSS v4, shadcn/ui, quản lý bằng `pnpm` |

## 1. Yêu cầu hệ thống

| Công cụ | Phiên bản | Ghi chú |
|---|---|---|
| [uv](https://docs.astral.sh/uv/getting-started/installation/) | 0.9 trở lên | Tự tải Python 3.14 khi chạy `uv sync`, không cần cài Python riêng |
| [Node.js](https://nodejs.org/) | 22.12 trở lên (LTS) | Vite 8 yêu cầu |
| [pnpm](https://pnpm.io/installation) | 10 trở lên | `npm install -g pnpm` hoặc `corepack enable` |
| `make` | tùy chọn | Có sẵn trên macOS/Linux; trên Windows chạy các lệnh ở mục 4 bằng tay |

Đã kiểm chứng trên macOS arm64. Chạy hoàn toàn offline sau khi cài xong.

## 2. Chuẩn bị model

Model **không có trên GitHub**. Tạo từ ML-project-20261 (cần có thư mục `runs/`, đặt cạnh repo này hoặc trong
`../myGithub/`):

```bash
make model        # ghi backend/models/logreg-33/model.json (~12 KB)
```

Không có ML-project-20261 thì chép `model.json` từ máy đã tạo vào `backend/models/logreg-33/`. Khi đã có file này, chạy
web **không cần** ML-project-20261: phép sửa dữ liệu nằm trong backend, dữ liệu mẫu và số liệu trang Kết quả có sẵn
trong `backend/data/`.

Bản LightGBM trước đây được tạm cất, không bị xóa. Cách dùng lại: [`backend/models/README.md`](backend/models/README.md).

## 3. Cấu hình

Chạy được ngay với cấu hình mặc định. Muốn đổi thì sao chép `backend/.env.example` thành `backend/.env`:

| Biến | Mặc định | Ý nghĩa |
|---|---|---|
| `MODEL_DIR` | `models/logreg-33` | Thư mục chứa `model.json` (tương đối từ `backend/`) |
| `DATA_DIR` | `data` | Dữ liệu mẫu và `report.json` |
| `CORS_ORIGINS` | `http://localhost:5173` | Chỉ cần khi không dùng proxy của Vite |
| `MAX_UPLOAD_MB` / `MAX_BATCH_ROWS` | `20` / `50000` | Giới hạn file CSV ở trang Phân tích hàng loạt |

Frontend không cần cấu hình: `/api` được Vite proxy sang `http://localhost:8000` (`frontend/vite.config.ts`).

## 4. Cài đặt và chạy

```bash
# Cài phụ thuộc (một lần)
cd backend && uv sync && cd ..
cd frontend && pnpm install && cd ..

# Chạy (macOS/Linux)
make dev                                  # backend :8000 + frontend :5173, Ctrl+C dừng cả hai
```

Không có `make` (Windows): mở hai terminal.

```bash
# Terminal 1
cd backend && uv run uvicorn app.main:app --port 8000
# Terminal 2
cd frontend && pnpm dev
```

Mở <http://localhost:5173>. Kiểm tra backend: <http://localhost:8000/api/health> (Swagger:
<http://localhost:8000/docs>). File CSV để thử trang Phân tích hàng loạt: `backend/data/samples/`.

Bản build production của frontend: `cd frontend && pnpm build && pnpm preview` (vẫn proxy `/api` sang :8000).

## 5. Kiểm thử

```bash
make test        # = cd backend && uv run pytest ; cd frontend && pnpm test
```

Test cần model thật hoặc cần ML-project-20261 trên máy sẽ tự bỏ qua (skip) khi thiếu. Test đánh dấu `export` chạy
lại toàn bộ bước sinh dữ liệu trên CSV gốc 2,7 GB, mất khoảng 30–40 giây; bỏ qua bằng `uv run pytest -m "not export"`.

## 6. Lỗi thường gặp

| Hiện tượng | Cách xử lý |
|---|---|
| Backend báo không tìm thấy `model.json` / `make dev` dừng ở `check-model` | Chưa tạo model ở `backend/models/logreg-33/` (mục 2) |
| Backend báo sai nguồn model hoặc sai đặc trưng | File model không đúng bản (seed khác hoặc top-8); tạo lại theo mục 2 |
| Trang web báo lỗi kết nối API | Backend chưa chạy ở cổng 8000 |
| `pnpm dev` báo lỗi phiên bản Node | Nâng Node lên 22.12+ |

## 7. Cấu trúc

```
backend/    FastAPI: app/api (router theo tính năng) · app/schemas · app/services · models/ (gitignored) · data/
frontend/   React: src/features/{predict,batch,live,report,health} · src/components/{ui,layout} · src/lib · src/types
scripts/    sinh lại dữ liệu mẫu & số liệu báo cáo từ ML-project-20261 (`make samples`)
docs/       đặc tả ứng dụng
```

`make samples` cần ML-project-20261 có đủ `data/raw/NF-ToN-IoT-v2.csv`, `data/processed/` và `runs/`. Script tìm
thư mục đó ở cạnh repo này hoặc trong `../myGithub/`; ở chỗ khác thì chạy `make samples ML_PROJECT=<đường dẫn>`.

## 8. Hạn chế

- Logistic regression là mô hình tuyến tính, macro-F1 test chỉ 0,5099. Scanning, DoS và Backdoor phần lớn bị đoán thành
  Benign.
- Mục **Giám sát** là **mô phỏng**: phát lại các dòng của tập test (đã bỏ trùng, không có thời gian thực), không bắt
  gói tin từ mạng. Tỷ lệ đúng ở đó chỉ tính trên các luồng đã phát và **không so được với chỉ số ở trang Kết quả**, ở cả
  hai chế độ: "Cân bằng lớp" rút đều 10 lớp, còn "Lưu lượng thực" rút dòng theo `flow_count`. Tính trên toàn bộ tập
  test, accuracy là 74,0% khi mỗi dòng đếm một lần, nhưng chỉ khoảng 53,7% khi nhân trọng số `flow_count`.
- Tập test được chia ngẫu nhiên theo từng luồng, nên luồng của cùng một đợt tấn công có thể nằm ở cả train và test. Điểm
  có thể lạc quan so với khi chạy trên một mạng khác.
- Số liệu trang Giám sát mất khi rời trang. Muốn chạy lại đúng một chuỗi luồng thì nhập ô **Seed** trước khi bắt đầu.
- Ứng dụng chỉ chạy cục bộ (localhost), không có xác thực người dùng.
