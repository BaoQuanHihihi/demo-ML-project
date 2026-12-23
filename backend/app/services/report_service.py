"""`GET /api/report`: nạp `report.json` (sinh bằng `make samples`) một lần lúc khởi động."""

import json
from pathlib import Path
from typing import Any

from app.services.data_files import require_file, require_keys

REPORT_SECTIONS = (
    "meta",
    "headline",
    "training",
    "comparison",
    "per_class",
    "confusion_matrix",
    "shap_ranking",
)


def load_report(path: Path) -> dict[str, Any]:
    payload = json.loads(require_file(path).read_text(encoding="utf-8"))
    require_keys(payload, REPORT_SECTIONS, path)
    return payload
