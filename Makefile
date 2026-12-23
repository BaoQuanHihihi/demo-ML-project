.PHONY: dev backend frontend test model samples types check-model

MODEL_FILE := backend/models/logreg-33/model.json

check-model:
	@test -f $(MODEL_FILE) || (echo "Thiếu $(MODEL_FILE) — xem backend/models/README.md"; exit 1)

# --timeout-graceful-shutdown: /api/stream phát vô hạn, không có thời hạn thì Ctrl+C và --reload treo khi còn trang đang nghe
backend: check-model
	cd backend && uv run uvicorn app.main:app --reload --port 8000 --timeout-graceful-shutdown 1

frontend:
	cd frontend && pnpm dev

# Chạy song song backend + frontend; Ctrl+C dừng cả hai
dev: check-model
	@trap 'kill 0' INT TERM; \
	$(MAKE) backend & \
	$(MAKE) frontend & \
	wait

test:
	cd backend && uv run pytest
	cd frontend && pnpm test

# Xuất model Logistic regression từ ML-project-20261 (chỉ đọc) thành $(MODEL_FILE)
model:
	cd backend && PYTHONDONTWRITEBYTECODE=1 uv run python ../scripts/export_logreg.py $(if $(ML_PROJECT),--ml-project "$(abspath $(ML_PROJECT))")

# Xuất dữ liệu mẫu + số liệu báo cáo từ ML-project-20261 (chỉ đọc) vào backend/data/
# (project ở chỗ khác: `make samples ML_PROJECT=/đường/dẫn/ML-project-20261`)
samples: check-model
	cd backend && PYTHONDONTWRITEBYTECODE=1 uv run python ../scripts/export_samples.py $(if $(ML_PROJECT),--ml-project "$(abspath $(ML_PROJECT))")

# Sinh kiểu TypeScript từ OpenAPI (backend phải đang chạy; cổng khác 8000: `make types API_URL=http://localhost:8001`).
API_URL ?= http://localhost:8000
# openapi-typescript 7.x cần JS API của TypeScript 5 (TS 7 của frontend không còn `ts.factory`)
# → chạy qua dlx với typescript 5 ghim riêng, không ảnh hưởng TS của dự án.
OPENAPI_TS := pnpm dlx --package=openapi-typescript@7.13.0 --package=typescript@5.9.3 openapi-typescript
types:
	cd frontend && $(OPENAPI_TS) $(API_URL)/openapi.json -o src/types/api.ts
