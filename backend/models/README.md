# backend/models/

Thư mục này **không chứa model trong git**. Mọi file ở đây (trừ README này) đều bị `.gitignore` bỏ qua.

| Thư mục | Model | Trạng thái |
|---|---|---|
| `logreg-33/` | Logistic regression 33 đặc trưng | **đang chạy** |
| `lightgbm-33/` | LightGBM 33 đặc trưng | tạm cất, backend không nạp |

## Tạo model Logistic regression

Model là **seed 0** của run `runs/logreg/20261222-1051_logreg_e9da166` trong ML-project-20261. Cần máy có dự án đó kèm
thư mục `runs/` (không có trên GitHub):

```bash
# chạy từ gốc repo demo-ML-project; project ở chỗ khác: make model ML_PROJECT=/đường/dẫn/ML-project-20261
make model
```

Lệnh này đọc `model.joblib` rồi ghi `backend/models/logreg-33/model.json` (~12 KB): trung bình và độ lệch chuẩn của
StandardScaler, hệ số, bias. Backend chỉ đọc file JSON này, không mở pickle.

Máy không có ML-project-20261 thì chép file `model.json` từ máy đã tạo vào `backend/models/logreg-33/`. Thư mục Google
Drive ở dưới hiện chỉ có LightGBM.

Đường dẫn đổi được bằng biến môi trường `MODEL_DIR` (mặc định `models/logreg-33`, tính từ `backend/`).

## Backend kiểm tra gì khi khởi động

`model.json` phải đúng loại (`logreg`, biến đổi `log1p`), đúng run và seed ở trên, đủ 33 đặc trưng theo đúng thứ tự,
10 lớp, và mọi tham số là số hữu hạn. Lệch thì backend dừng và báo rõ chỗ lệch, để không chạy nhầm bản top-8.

Muốn chuyển sang run hoặc seed khác, sửa `EXPECTED_SOURCE` trong `backend/app/services/model_service.py`, `RUNS` trong
`scripts/export_lib/sources.py` và `DEPLOYED_SEED` trong `scripts/export_lib/constants.py`, rồi chạy `make model` và
`make samples` để số liệu trang Kết quả khớp model mới.

## Chuyển lại LightGBM

Web chỉ chạy một model. Bản LightGBM hoàn chỉnh cuối cùng (backend, giao diện, dữ liệu, tài liệu) là commit `e10b09e`:

```bash
git switch -c lightgbm e10b09e     # về lại Logistic regression: git switch main
make dev
```

Nhánh chính vẫn giữ các phần riêng của LightGBM, có test, nhưng web không dùng:

- `backend/app/services/lightgbm_service.py`: nạp model và TreeSHAP
- `backend/data/lightgbm-33/report.json`: số liệu trang Kết quả
- `frontend/src/features/report/lightgbm/`: bảng theo seed và đường macro-F1 theo k

Máy chưa có `lightgbm-33/model.txt` thì tải từ
[Google Drive](https://drive.google.com/drive/folders/1c43tT1wDRc09fJZBOnR5h750y_vuO0HW):

```bash
DEST=backend/models/lightgbm-33
URL="https://drive.usercontent.google.com/download?export=download&confirm=t&id="
mkdir -p $DEST
curl -fL -o $DEST/model.txt "${URL}1ZXlnu-7rxfCdmXjBCqMxp95K8Lck7dQD"
curl -fL -o $DEST/training_summary.json "${URL}1VFtj926A3D92Xp50W5ZREi4uD6qcPAvt"
```

SHA-256 của `model.txt`: `9a135774bee7f481e5791668a989385c155a63003e366557b63cd9d50f4abe4f`.
