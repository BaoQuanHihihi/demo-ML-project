# backend/models/

Thư mục này **không chứa model trong git**. Mọi file ở đây (trừ README này) đều bị `.gitignore` bỏ qua.

## Cần đặt gì vào đây

Model LightGBM 33 đặc trưng của ML-project-20261: **seed 0** của run `runs/lgbm/20261222-1054_lgbm_e9da166`. Thư
mục `runs/` cũng không có trên GitHub, nên phải copy từ máy đã huấn luyện.

```bash
# chạy từ gốc repo demo-ML-project, sửa đường dẫn tới ML-project-20261 nếu cần
RUN=../ML-project-20261/runs/lgbm/20261222-1054_lgbm_e9da166/seed_0
mkdir -p backend/models/lightgbm-33
cp $RUN/model.txt $RUN/training_summary.json backend/models/lightgbm-33/
```

Kết quả mong đợi:

```
backend/models/lightgbm-33/
├── model.txt                # BẮT BUỘC (~30 MB), LightGBM ghi bằng save_model
└── training_summary.json    # không bắt buộc: số vòng, điểm val, gain từng đặc trưng
```

Đường dẫn đổi được bằng biến môi trường `MODEL_DIR` (mặc định `models/lightgbm-33`, tính từ `backend/`).

## Backend kiểm tra gì khi khởi động

`model.txt` phải có đúng 33 đặc trưng theo đúng thứ tự, 10 lớp và **139 vòng boosting**. Lệch thì backend dừng và báo
rõ chỗ lệch, để không chạy nhầm bản top-8 hay seed khác.

Muốn chuyển sang run hoặc seed khác, sửa `EXPECTED_BEST_ITERATION` trong `backend/app/services/model_service.py`,
`RUNS` trong `scripts/export_lib/sources.py` và `DEPLOYED_SEED` trong `scripts/export_lib/constants.py`, rồi chạy
`make samples` để số liệu trang Kết quả khớp model mới.
