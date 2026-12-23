# 02 — Kiến trúc

## 1. Tổng thể

```
┌──────────────────────────── Trình duyệt ─────────────────────────────┐
│ React + TS + Tailwind v4 + shadcn/ui  (Vite dev server :5173)        │
│   features/predict · batch · live · report                           │
└───────────────┬──────────────────────────────────────────────────────┘
                │ fetch /api/*  (JSON)
                │ (Vite proxy /api → :8000 khi phát triển)
┌───────────────▼──────────────────────────────────────────────────────┐
│ FastAPI (uvicorn :8000)                                              │
│   app/api/        router theo tính năng (mỏng: validate → gọi service)│
│   app/schemas/    Pydantic: hợp đồng vào/ra                          │
│   app/services/   model_service · sample_service · report_service ·  │
│                   batch_service · repair                             │
└──────┬─────────────────────────────┬─────────────────────────────────┘
       │ nạp 1 lần lúc khởi động     │ đọc file tĩnh
┌──────▼────────────────────┐  ┌─────▼─────────────────────────────────┐
│ backend/models/logreg-33   │  │ backend/data/  (commit)               │
│  model.json                │  │  test_samples.parquet · report.json · │
│                            │  │  feature_domains.json · samples/*.csv │
│  (gitignored, copy tay)    │  │  (sinh bằng scripts/export_samples.py)│
└────────────────────────────┘  └───────────────────────────────────────┘
```

## 2. Công nghệ

| Lớp | Lựa chọn | Ghi chú |
|---|---|---|
| Backend runtime | Python 3.14 | |
| Web framework | FastAPI + uvicorn | Tự sinh OpenAPI → sinh kiểu TS |
| Mô hình | Logistic regression, tính bằng numpy | Chỉ cần hệ số và scaler; `lightgbm` còn trong phụ thuộc cho phần tạm cất |
| Tiền xử lý | `app/services/repair.py` | Port 5 phép sửa nProbe của ML-project-20261, viết bằng numpy |
| Cấu hình | `pydantic-settings` | Đọc biến môi trường / `.env` |
| Quản lý gói Python | `uv` | |
| Frontend | React 19, TypeScript, Vite | |
| Style / UI | Tailwind CSS v4 (`@tailwindcss/vite`, không cần `tailwind.config.js`), shadcn/ui | |
| Biểu đồ | Recharts (shadcn `chart`) | Đóng gói cục bộ, chạy offline |
| Gọi API | `fetch` bọc trong `src/lib/api.ts` + TanStack Query | Cache, trạng thái loading/error |
| Định tuyến | React Router | 4 trang: `/predict`, `/batch`, `/live`, `/report` |
| Kiểu API | `openapi-typescript` sinh `src/types/api.ts` | Không gõ tay 33 trường ở 2 nơi |
| Quản lý gói JS | `pnpm` | |

## 3. Cấu trúc thư mục

```
demo-ML-project/
├── README.md · Makefile · .gitignore
├── docs/                       # đặc tả (bộ tài liệu này)
├── scripts/
│   ├── export_samples.py       # CSV gốc + dataset.parquet + runs/ của ML-project-20261 → backend/data/
│   └── export_lib/             # đọc nguồn, tìm dòng gốc, tự kiểm tra, dựng report
├── backend/
│   ├── pyproject.toml
│   ├── .env.example            # MODEL_DIR, DATA_DIR, CORS_ORIGINS…
│   ├── app/
│   │   ├── main.py             # create_app(): CORS, lifespan nạp model, đăng ký handler lỗi
│   │   ├── errors.py           # ApiError + exception handler theo định dạng lỗi chung
│   │   ├── config.py           # Settings (pydantic-settings)
│   │   ├── api/                # predict.py · batch.py · samples.py · report.py · stream.py ·
│   │   │                       # meta.py (gồm /health)
│   │   │                       # deps.py: lấy service từ app.state, chưa nạp → 503
│   │   ├── schemas/            # flow.py · prediction.py · batch.py · report.py · stream.py · common.py
│   │   └── services/           # model_service.py · flow_predictor.py · sample_service.py · batch_service.py · batch_parse.py ·
│   │                           # report_service.py · stream_service.py · raw_netflow.py · repair.py ·
│   │                           # predict_service.py · meta_service.py · feature_domains.py ·
│   │                           # catalog.py (hằng số đặc trưng/lớp) · data_files.py ·
│   │                           # lightgbm_service.py (tạm cất, không được import)
│   ├── models/                 # gitignored, chỉ commit README.md
│   ├── data/                   # mẫu test, miền giá trị, report.json, samples/ (commit, ~5 MB)
│   └── tests/                  # unit/ + api/ + scripts/
└── frontend/
    ├── package.json · vite.config.ts · components.json · tsconfig*.json
    └── src/
        ├── main.tsx · App.tsx · index.css     # @import "tailwindcss"; theme tokens
        ├── components/ui/                     # do shadcn sinh, không sửa tay
        ├── components/layout/                 # AppShell, Sidebar, Header
        ├── features/
        │   ├── predict/   # FlowForm, SamplePicker, ProbabilityChart, TransformsPanel, ShapWaterfall
        │   ├── batch/     # FileDrop, BatchResults, ResultsTable, ClassDistribution
        │   ├── live/      # useFlowStream, ringBuffer, Timeline, AlertList, AlertDialog
        │   ├── health/    # trạng thái model ở Header
        │   └── report/    # MetricCards, CompareTable, PerClassTable, ConfusionMatrix, TrainingInfo, ShapGlobal (lightgbm/: tạm cất)
        ├── lib/            # api.ts, utils.ts (cn), classColors.ts
        └── types/api.ts    # sinh tự động
```

Quy ước: **chia theo tính năng** ở cả hai phía — `app/api/predict.py` ↔ `src/features/predict/`.
File nguồn ≤ 400 dòng (trần 800), hàm < 50 dòng.

## 4. Backend

### 4.1 Phân lớp

- **api/**: chỉ nhận request, validate bằng Pydantic, gọi service, trả schema. Không chứa logic ML.
- **services/**: logic. `model_service` là nơi duy nhất tính điểm của model; phần dùng chung (softmax, top-k SHAP)
  ở `flow_predictor`. `lightgbm_service` đang tạm cất, không module nào của `app` import.
- **schemas/**: hợp đồng vào/ra; là nguồn sinh OpenAPI.

### 4.2 Vòng đời mô hình

- Nạp **một lần** trong `lifespan` của FastAPI: `load_model(…/model.json)`, bọc trong `ModelService`;
  cùng lúc nạp `feature_domains.json` và `test_samples.parquet` (thiếu → dừng, gợi ý `make samples`).
- Thiếu `model.json` → **dừng khởi động** với thông báo rõ ràng trỏ tới `backend/models/README.md`.
- Kiểm tra lúc khởi động: tên và thứ tự đặc trưng trong file đúng 33 đặc trưng ở
  [03-model-and-data.md](03-model-and-data.md) mục 3; 10 lớp; đúng run và seed; tham số hữu hạn. Lệch → dừng. Thứ
  tự lớp được kiểm tra ở bước `make samples` (mục 5 của [03](03-model-and-data.md)).
- Suy luận chỉ đọc các mảng numpy đã khóa ghi, nên gọi song song từ threadpool không cần khóa.
- `/api/stream` là endpoint async: dự đoán chạy qua `asyncio.to_thread`, event loop chỉ lo nhịp phát. Luồng phát không
  tự kết thúc, nên uvicorn cần `--timeout-graceful-shutdown` (đã đặt trong Makefile), nếu không Ctrl+C và `--reload` sẽ
  treo khi còn trang đang nghe.

### 4.3 Cấu hình (`app/config.py`)

| Biến | Mặc định | Ý nghĩa |
|---|---|---|
| `MODEL_DIR` | `models/logreg-33` | Thư mục chứa `model.json` |
| `DATA_DIR` | `data` | Dữ liệu mẫu và `report.json` |
| `CORS_ORIGINS` | `http://localhost:5173` | Chỉ cần khi không dùng proxy |
| `MAX_UPLOAD_MB` | `20` | Giới hạn file CSV |
| `MAX_BATCH_ROWS` | `50000` | Giới hạn số dòng CSV |
| `STREAM_MAX_RATE` | `50` | Số luồng/giây tối đa của `/api/stream`; yêu cầu cao hơn bị hạ về mức này |

Đường dẫn tương đối tính từ thư mục `backend/`.

### 4.4 Quan hệ với ML-project-20261

Lúc **chạy web**, backend không cần ML-project-20261: chỉ cần `model.json` và các file trong `backend/data/`. Phần dùng
chung duy nhất là 5 phép sửa nProbe, được **port** sang `app/services/repair.py` thay vì import, vì `src/repair.py`
nằm trong một dự án không đóng gói thành package và sửa trực tiếp DataFrame đầu vào.

Hai chỗ giữ cho bản port không lệch bản gốc:

- `tests/unit/test_repair_reference.py` nạp thẳng `src/repair.py` và so kết quả trên các luồng biên và luồng ngẫu nhiên.
- `make samples` chạy bản port trên **toàn bộ** CSV gốc và so với kết quả đã lưu của ML-project-20261.

Lúc **sinh lại dữ liệu** (`make samples`) và lúc chạy test đối chiếu thì cần ML-project-20261 nằm cạnh repo này
hoặc trong `../myGithub/`. Mọi truy cập đều chỉ đọc.

### 4.5 Xử lý lỗi

- Mọi lỗi trả về dạng thống nhất (xem [05-api.md](05-api.md)): `{"error": {"code", "message", "details"}}`.
- Lỗi validate (422) nêu rõ trường nào, giá trị nào.
- Lỗi không lường trước: log đầy đủ ở server, trả thông báo chung cho client (không lộ stack trace).

## 5. Frontend

- Bố cục: sidebar trái 4 mục (Mẫu đơn lẻ · Phân tích hàng loạt · Giám sát · Kết quả) + vùng nội dung.
- Gọi API qua TanStack Query; mọi màn hình có 3 trạng thái: đang tải / lỗi / có dữ liệu.
- Màu của 10 lớp cố định trong `lib/classColors.ts`, dùng thống nhất ở mọi biểu đồ.
- Phát triển: Vite proxy `/api` → `http://localhost:8000`. Không gọi URL tuyệt đối trong code.
- Chi tiết giao diện: [06-ui.md](06-ui.md).

## 6. Đồng bộ hợp đồng API

1. Sửa schema Pydantic ở backend.
2. Chạy backend, `make types` → cập nhật `frontend/src/types/api.ts`.
3. TypeScript báo lỗi chỗ nào dùng sai → sửa frontend.
4. Cập nhật [05-api.md](05-api.md) trong cùng commit.
