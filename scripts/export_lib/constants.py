"""Hằng số của bước sinh dữ liệu: model được phục vụ, kích thước mẫu và seed (docs/03-model-and-data.md)."""

SEED = 42

BATCH_SMALL_ROWS = 1_000
BATCH_MIXED_ROWS = 5_000

# Seed đầu tiên của run, cũng là seed duy nhất dùng khi tinh chỉnh. Chọn trước, không chọn theo điểm test.
DEPLOYED_SEED = 0

METRIC_TOLERANCE = 1e-9  # số tính lại từ confusion matrix phải trùng metrics.json
