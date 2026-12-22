# demo-ML-project — Web demo phân loại tấn công mạng IoT

Web demo cho đồ án **phân loại 10 lớp lưu lượng NetFlow** (Benign, Scanning, XSS, DDoS, Password, DoS,
Injection, Backdoor, MITM, Ransomware) trên bộ dữ liệu **NF-ToN-IoT-v2**. Mô hình là **LightGBM dùng đủ 33 đặc
trưng**, huấn luyện ở repo [**ML-project-20261**](https://github.com/BaoQuanHihihi/ML-project-20261).

Tính năng (ứng với 4 mục trên thanh bên):

- **Mẫu đơn lẻ**: nhập một luồng NetFlow gốc (hoặc lấy mẫu từ tập test) → lớp dự đoán, xác suất 10 lớp, các
  giá trị nProbe ghi sai đã được sửa, giải thích TreeSHAP cục bộ.
- **Phân tích hàng loạt**: tải CSV NetFlow lên → bảng dự đoán, phân bố lớp, chỉ số nếu file có nhãn; lọc theo lớp, xem SHAP từng dòng, tải kết quả CSV.
- **Giám sát**: phát lại luồng của tập test ở 1–50 luồng/giây, model dự đoán thật; số đếm, biểu đồ 60 giây và danh sách cảnh báo (bấm để xem SHAP).
- **Kết quả**: chỉ số trên tập test qua 5 seed, so sánh 4 model ở 33 và 8 đặc trưng, F1 từng lớp, confusion matrix.

Đặc tả chi tiết: [`docs/`](docs/README.md).

## Công nghệ

| Phần | Công nghệ |
|---|---|
| Backend | Python 3.14, FastAPI, LightGBM 4.7, pandas, quản lý bằng `uv` |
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

Model **không có trên GitHub** (cả hai repo đều gitignore). Lấy từ máy đã chạy ML-project-20261, thư mục
`runs/lgbm/20261222-1054_lgbm_e9da166/seed_0/`:

```bash
# chạy từ gốc repo này, sửa đường dẫn tới ML-project-20261 nếu cần
RUN=../ML-project-20261/runs/lgbm/20261222-1054_lgbm_e9da166/seed_0
mkdir -p backend/models/lightgbm-33
cp $RUN/model.txt $RUN/training_summary.json backend/models/lightgbm-33/
```

Kết quả:

```
backend/models/lightgbm-33/
├── model.txt                # BẮT BUỘC (~30 MB)
└── training_summary.json    # để đối chiếu, backend không đọc
```

Chi tiết: [`backend/models/README.md`](backend/models/README.md). Chạy web **không cần** có ML-project-20261 trên
máy: phép sửa dữ liệu nằm trong backend, dữ liệu mẫu và số liệu trang Kết quả đã có sẵn trong `backend/data/`.

## 3. Cấu hình

Chạy được ngay với cấu hình mặc định. Muốn đổi thì sao chép `backend/.env.example` thành `backend/.env`:

| Biến | Mặc định | Ý nghĩa |
|---|---|---|
| `MODEL_DIR` | `models/lightgbm-33` | Thư mục chứa `model.txt` (tương đối từ `backend/`) |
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
| Backend báo không tìm thấy `model.txt` / `make dev` dừng ở `check-model` | Chưa copy model vào `backend/models/lightgbm-33/` |
| Backend báo sai số vòng boosting hoặc sai đặc trưng | Copy nhầm seed khác hoặc bản top-8; lấy lại `seed_0` của đúng run ở mục 2 |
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

- Mục **Giám sát** là **mô phỏng**: phát lại các dòng của tập test (đã bỏ trùng, không có thời gian thực), không bắt
  gói tin từ mạng. Tỷ lệ đúng ở đó chỉ tính trên các luồng đã phát, và ở chế độ "Cân bằng lớp" không so được với chỉ
  số ở trang Kết quả.
- Số liệu trang Giám sát mất khi rời trang. Trang không có ô chọn `seed`, nên mỗi lần bắt đầu là một chuỗi luồng khác.
- Ứng dụng chỉ chạy cục bộ (localhost), không có xác thực người dùng.
