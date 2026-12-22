# 05 — Hợp đồng API

- Gốc: `/api`. JSON UTF-8. Không xác thực (chạy cục bộ).
- OpenAPI tự sinh tại `/openapi.json`, giao diện thử tại `/docs`.
- Tên trường đặc trưng giữ **nguyên dạng NetFlow** (`IN_BYTES`…) để khớp dữ liệu; trường khác dùng
  `snake_case`.
- **Mọi đầu vào là NetFlow gốc (raw)**: 33 cột `FEATURE_NAMES`, giá trị như CSV gốc NF-ToN-IoT-v2
  ([03](03-model-and-data.md) mục 4). Backend tự sửa lỗi nProbe (`app/services/raw_netflow.py`, `repair.py`); giá trị đã sửa
  được trả lại trong `processed_features` để minh bạch.

## Định dạng lỗi chung

```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Dữ liệu đầu vào không hợp lệ",
    "details": [{ "field": "features.IN_BYTES", "issue": "phải ≥ 0", "value": -5 }]
  }
}
```

- `field`: đường dẫn chấm tới trường trong body hoặc tên tham số query (`features.IN_BYTES`, `top_k`, `cls`).
- `issue`: tiếng Việt cho các lỗi thường gặp (`thiếu trường bắt buộc`, `phải là số nguyên`, `phải là số`,
  `phải ≥ 0`, `phải ≤ 255`, `phải là số hữu hạn (không NaN/inf)`); loại khác giữ thông điệp của Pydantic.
- `value`: giá trị đã gửi (`null` khi thiếu trường; NaN/inf trả dạng chuỗi `"nan"`/`"inf"`).

| HTTP | `code` | Khi nào |
|---|---|---|
| 400 | `BAD_REQUEST` | Tham số query sai (vd `cls` không tồn tại, `seed` âm) — kèm `details` như 422 |
| 404 | `NOT_FOUND` | Không có mẫu thỏa điều kiện |
| 413 | `PAYLOAD_TOO_LARGE` | CSV vượt `MAX_UPLOAD_MB` / `MAX_BATCH_ROWS` |
| 422 | `VALIDATION_ERROR` | Thiếu cột/trường raw; giá trị sai (số âm, vượt giới hạn của trường…); > 50% dòng CSV lỗi |
| 503 | `MODEL_NOT_READY` | Model chưa nạp xong |
| 500 | `INTERNAL_ERROR` | Lỗi khác (chi tiết chỉ ghi log server) |

## Schema dùng chung

```ts
type ClassName = "Benign" | "Scanning" | "XSS" | "DDoS" | "Password"
               | "DoS" | "Injection" | "Backdoor" | "MITM" | "Ransomware";

// 33 trường raw, thứ tự cột CSV gốc (`FEATURE_NAMES`), tất cả bắt buộc; trường thừa bị bỏ qua.
// Mọi trường là số nguyên trừ L7_PROTO (số thập phân nDPI, vd 7.178). Giới hạn ở "Kiểm tra giá trị" bên dưới.
interface RawFlowFeatures {
  PROTOCOL: number; L7_PROTO: number; IN_BYTES: number; IN_PKTS: number; OUT_BYTES: number; OUT_PKTS: number;
  TCP_FLAGS: number; CLIENT_TCP_FLAGS: number; SERVER_TCP_FLAGS: number;
  FLOW_DURATION_MILLISECONDS: number; DURATION_IN: number; DURATION_OUT: number; MIN_TTL: number; MAX_TTL: number;
  LONGEST_FLOW_PKT: number; SHORTEST_FLOW_PKT: number;
  RETRANSMITTED_IN_BYTES: number; RETRANSMITTED_IN_PKTS: number;
  RETRANSMITTED_OUT_BYTES: number; RETRANSMITTED_OUT_PKTS: number;
  SRC_TO_DST_AVG_THROUGHPUT: number; DST_TO_SRC_AVG_THROUGHPUT: number;
  NUM_PKTS_UP_TO_128_BYTES: number; NUM_PKTS_128_TO_256_BYTES: number; NUM_PKTS_256_TO_512_BYTES: number;
  NUM_PKTS_512_TO_1024_BYTES: number; NUM_PKTS_1024_TO_1514_BYTES: number;
  TCP_WIN_MAX_IN: number; TCP_WIN_MAX_OUT: number; ICMP_TYPE: number;
  DNS_QUERY_TYPE: number; DNS_TTL_ANSWER: number; FTP_COMMAND_RET_CODE: number;
}

// Cùng 33 trường, giá trị thực đưa vào LightGBM (đã sửa lỗi nProbe)
type ProcessedFeatures = RawFlowFeatures;

// Một trường bị sửa (docs/03 mục 4.2)
interface TransformInfo {
  feature: string; raw_value: number; processed_value: number;
  rule: "flow_duration_wraparound" | "icmp_type_non_icmp" | "throughput_uint32_overflow"
      | "in_bytes_lower_bound" | "packet_histogram_rescale";
  reason: string;                 // tiếng Việt, vd "PROTOCOL=17, không phải ICMP / ICMPv6"
}

interface ClassProbability { class_id: number; class_name: ClassName; probability: number }

interface ShapExplanation {
  class_name: ClassName;          // lớp được giải thích
  unit: "logit";
  bias: number;                   // giá trị nền của lớp
  raw_score: number;              // = bias + Σ contribution
  top: { feature: string; value: number;          // value: giá trị RAW như đã gửi
         processed_value: number;                  // giá trị đã sửa đưa vào model (khác `value` khi có transform)
         contribution: number }[];                 // sắp theo |contribution| giảm
  others_contribution: number;    // tổng các đặc trưng ngoài top
}

interface Prediction {
  predicted: ClassProbability;    // lớp có xác suất cao nhất
  is_attack: boolean;             // predicted ≠ Benign
  probabilities: ClassProbability[];  // 10 phần tử, sắp giảm dần
  warnings: string[];             // vd giá trị mã / cờ chưa thấy ở train
}
```

## Endpoint

### `GET /api/health`
`200 {"status":"ok","model_loaded":true,"model":"lightgbm-33","best_iteration":139,"n_features":33}`

### `GET /api/meta`
Thông tin cho form: 33 cột (tên, kiểu, mô tả, giá trị gợi ý / miền giá trị), 10 lớp (id, tên, màu gợi ý).
Thứ tự `features` = thứ tự cột CSV gốc (`PROTOCOL` đứng đầu).
```ts
interface MetaResponse {
  model: string; best_iteration: number;
  domain_source: string;          // "data/processed/dataset.parquet (train)"
  n_train_rows: number;
  features: {                     // 33 cột, thứ tự FEATURE_NAMES
    name: string; kind: "code" | "numerical"; description: string;
    max_value: number;            // giới hạn trên khi validate
    values: { value: number;          // giá trị đã thấy ở train
              label: string | null;   // "TCP" · "SYN|ACK" · "A"…; null khi không có tên (vd L7_PROTO)
              count: number }[] | null;   // số dòng train có giá trị này; chỉ có ở kind = "code", tăng dần theo value
    range: { min: number; p1: number; p50: number; p99: number; max: number } | null;  // kind = "numerical", thống kê train
  }[];
  classes: { id: number; name: ClassName; color: string; is_attack: boolean }[];  // theo id
}
```
- `kind = "code"` có 8 trường: `PROTOCOL`, `L7_PROTO`, `TCP_FLAGS`, `CLIENT_TCP_FLAGS`, `SERVER_TCP_FLAGS`, `ICMP_TYPE`,
  `DNS_QUERY_TYPE`, `FTP_COMMAND_RET_CODE`. Kiểu này chỉ phục vụ form; với model cả 33 trường đều là số.
- `values` là gợi ý, không phải danh sách được phép: giá trị khác vẫn gửi được và nhận cảnh báo.
- Thống kê train tính trên giá trị **đã sửa** lỗi nProbe.

### `GET /api/samples`
Lấy một dòng từ tập test, trả **giá trị gốc của CSV** (33 trường, chưa sửa; [03](03-model-and-data.md) mục 5). Đưa thẳng
`features` vào `POST /api/predict` sẽ cho đúng dự đoán của dòng test đó.

| Query | Kiểu | Mặc định | Ý nghĩa |
|---|---|---|---|
| `cls` | ClassName | — | Lọc theo lớp thật |
| `misclassified` | bool | `false` | Chỉ lấy dòng có `pred ≠ target` |
| `seed` | int | ngẫu nhiên | Để tái lập |

`200`:
```json
{ "row_id": 10423, "features": { "PROTOCOL": 6, "L7_PROTO": 7.178, "...": 0 },   // RawFlowFeatures
  "true_class": "DDoS", "flow_count": 12 }
```
`flow_count`: số luồng của CSV gốc trùng với dòng này (cùng 33 giá trị sau khi sửa và cùng nhãn).
`404` nếu không có dòng thỏa. Cùng `seed` (và cùng bộ lọc) → cùng dòng.

### `GET /api/samples/{row_id}`
Đúng dòng test có `row_id` này, cùng dạng response với `GET /api/samples`. Trang Giám sát gọi khi bấm một cảnh báo,
vì sự kiện của `/api/stream` không kèm 33 giá trị. `404` nếu không có; `row_id` không phải số nguyên ≥ 0 → `422`.

### `POST /api/predict`
Body:
```json
{ "features": { "PROTOCOL": 6, "L7_PROTO": 7.178, "...": 0 },
  "explain": true, "explain_class": null, "top_k": 8 }
```
- `features`: `RawFlowFeatures` (33 trường raw). Trường thừa bị bỏ qua; **thiếu trường** → `422` liệt kê **đủ** các trường thiếu
  (`field = "features.<tên>"`, `issue = "thiếu trường bắt buộc"`). Giá trị sai (mục "Kiểm tra giá trị") → `422` liệt kê mọi trường
  sai theo thứ tự cột CSV gốc, kèm `value` đã gửi; chưa gọi model.
- `explain` (mặc định `true`): `false` → `explanation = null`, bỏ qua TreeSHAP (nhanh hơn ~10 lần).
- `explain_class`: `null` → giải thích lớp dự đoán.
- `top_k`: 1..33 (mặc định 8).
- `warnings`: một dòng cho mỗi trường dạng mã có giá trị **sau khi sửa** không có trong train (vẫn trả 200).
- `explanation.top[].value` là giá trị **raw** như đã gửi; `processed_value` là giá trị model nhìn thấy (bằng `value`
  trừ khi có transform).

`200`: `Prediction` + `processed_features` + `transforms` + `"explanation": ShapExplanation | null`.
```json
{ "predicted": { "class_id": 3, "class_name": "DDoS", "probability": 0.98 }, "is_attack": true,
  "probabilities": [ "..." ], "warnings": [],
  "processed_features": { "PROTOCOL": 6, "L7_PROTO": 7.178, "FLOW_DURATION_MILLISECONDS": 562, "...": 0 },
  "transforms": [
    { "feature": "FLOW_DURATION_MILLISECONDS", "raw_value": 4294405, "processed_value": 562,
      "rule": "flow_duration_wraparound", "reason": "thời lượng tràn uint32: 4,294,967 − x" } ],
  "explanation": { "class_name": "DDoS", "unit": "logit", "bias": 0.0, "raw_score": 0.0, "others_contribution": 0.0,
                   "top": [{ "feature": "L7_PROTO", "value": 7.178, "processed_value": 7.178, "contribution": 1.2 }] } }
```
- `processed_features`: 33 đặc trưng đúng thứ tự model, là thứ thực sự đưa vào LightGBM.
- `transforms`: các trường bị sửa, theo thứ tự đặc trưng; rỗng khi luồng không có giá trị lỗi. Ý nghĩa từng `rule` ở mục
  4.2 của [03](03-model-and-data.md).

#### Kiểm tra giá trị (dùng chung cho `/api/predict` và CSV `/api/batch`)
Theo [03](03-model-and-data.md) mục 4.1: mọi trường là số hữu hạn, `≥ 0`, không vượt giới hạn của trường; mọi trường
trừ `L7_PROTO` là số nguyên.

### `POST /api/predict/sweep` *(F5, chưa làm)*
Body: `{ "features": RawFlowFeatures, "feature": "TCP_WIN_MAX_IN", "values": [0, 1024, ...] }` (≤ 50 giá trị; `feature` là một trong 33 cột raw, giá trị raw)
`200`: `{ "feature": "...", "points": [{ "value": 0, "probabilities": number[10] }] }`

### `POST /api/batch`
`multipart/form-data`: `file` (CSV NetFlow **gốc**). Không còn tham số `format` (trường thừa trong form bị bỏ qua).

- **33 cột bắt buộc** (`FEATURE_NAMES`, [03](03-model-and-data.md) mục 4.1), thứ tự cột tùy ý, **cột thừa tự bỏ qua**. Header được kiểm tra **trước khi đọc dữ liệu**: thiếu cột → `422` ngay, `details` liệt kê **đủ**
  `{field, issue: "thiếu cột"}` theo thứ tự `FEATURE_NAMES`.
- Nhãn (tùy chọn) **chỉ** từ cột `Attack` (tên lớp, không phân biệt hoa thường). `target`, `flow_count`, `Label` là cột thừa.
- Mỗi dòng là **một luồng** → chỉ số tính theo luồng: accuracy và macro-F1.

Lỗi: `422` thiếu cột, cột bị lặp (`issue: "cột bị lặp"`), dòng dữ liệu nhiều ô hơn dòng tiêu đề, file không phải CSV, không có dòng dữ liệu, hoặc > 50% dòng lỗi (`details` = ≤ 20 `{row, reason}`);
`413` khi file > `MAX_UPLOAD_MB` hoặc > `MAX_BATCH_ROWS` dòng. Dòng lỗi lẻ không làm hỏng cả file: bị loại riêng và nằm trong
`rejected` (lý do **đầu tiên** của dòng, vd `IN_BYTES không phải số`, `MAX_TTL phải ≤ 255`,
`Attack không phải tên lớp hợp lệ`).

`200`:
```json
{
  "n_rows": 1000, "n_valid": 998, "n_rejected": 2,
  "rejected": [{ "row": 17, "reason": "IN_BYTES không phải số" }],
  "elapsed_ms": 412,
  "class_distribution": { "Benign": 301, "DDoS": 210 },
  "metrics": {
    "has_labels": true,
    "accuracy": 0.91, "macro_f1": 0.84,
    "per_class": [{ "class_name": "Benign", "precision": 0.95, "recall": 0.92, "f1": 0.93, "support": 301 }],
    "confusion_matrix": { "labels": ["Benign", "..."], "counts": [[0]] }
  },
  "rows": [{ "row": 0, "pred_class": "DDoS", "confidence": 0.99,
             "true_class": "DDoS", "probabilities": [0.0, "..."], "features": [6, 7.178, "..."] }]
}
```
- `metrics` = `null` khi file không có cột `Attack`.
- `row` (trong `rejected` và `rows`) là vị trí dòng dữ liệu trong file, tính từ 0 và không kể dòng tiêu đề; dòng bị
  loại không xuất hiện trong `rows` nên `row` có thể nhảy cách.
- Dòng có nhãn `Attack` không hợp lệ bị loại như dòng lỗi (không tính vào `metrics`).
- Macro-F1 trung bình trên các lớp có trong nhãn thật hoặc dự đoán; `confusion_matrix` luôn đủ 10×10;
  `class_distribution` bỏ lớp có 0 dòng dự đoán; `per_class` chỉ gồm lớp xuất hiện trong nhãn thật hoặc dự đoán.
- `rows[].features`: 33 giá trị **raw** của dòng (chưa sửa nProbe) theo thứ tự `FEATURE_NAMES`. Gắn lại tên cột rồi gửi
  vào `POST /api/predict` sẽ cho đúng xác suất của dòng đó (dùng cho phần xem chi tiết).
- `rows` trả đủ (≤ 50,000); phân trang/lọc làm ở frontend.

### `POST /api/batch/sample/{name}`
Chạy file mẫu có sẵn trong `backend/data/samples/` qua **cùng luồng xử lý** như `POST /api/batch`, không cần upload.
`name` ∈ whitelist `batch_small` (1,000 dòng) | `batch_mixed` (5,000 dòng); giá trị khác
→ `422` (`details[0].field = "name"`). Response giống `POST /api/batch`. Hai file là dòng gốc của CSV thuộc tập test
([03](03-model-and-data.md) mục 5) và có cột `Attack`, nên luôn có `metrics`.

### `GET /api/stream` *(F4, SSE)*
Query: `mode=traffic|balanced` (mặc định `balanced`), `rate` (số nguyên ≥ 1, mặc định 5; vượt `STREAM_MAX_RATE` thì bị hạ
về mức đó, không báo lỗi), `seed` (int ≥ 0; bỏ trống → mỗi lần một chuỗi khác), `skip` (int 0…10⁹, mặc định 0: bỏ qua từng này luồng đầu của
chuỗi; dùng cùng `seed` và `mode` để nối tiếp chỗ đã dừng, `seq` vẫn đếm từ 1). Tham số sai → 400.

Sự kiện:
```
event: flow
data: {"seq":42,"ts":"2026-12-21T10:00:01.234Z","row_id":881,"pred_class":"DDoS",
       "confidence":0.998,"true_class":"DDoS","is_attack":true}

event: heartbeat          (mỗi 15 s, giữ kết nối)
data: {}
```
- `seq`: thứ tự trong lần phát này, từ 1. `ts`: lúc phát (UTC, tới mili giây), không phải thời gian của luồng gốc.
- Kiểu TypeScript của `data`: `components["schemas"]["FlowEvent"]`. Sự kiện không kèm 33 giá trị đặc trưng
  (cần thì gọi `GET /api/samples/{row_id}`).
- Client dừng bằng cách đóng `EventSource`; backend phát hiện ngắt kết nối và dừng trong ≤ 1 s.

### `GET /api/report`
Trả nguyên `report.json` (sinh bằng `make samples`, nguồn và cách kiểm tra ở mục 6 của
[03](03-model-and-data.md)). Số đầy đủ độ chính xác; giao diện tự làm tròn.
```json
{
  "meta": { "model": "lightgbm-33", "run": "runs/lgbm/20261222-1054_lgbm_e9da166", "deployed_seed": 0,
            "class_names": ["Benign", "..."], "n_csv_rows": 16940496, "n_train_rows": 622857,
            "n_val_rows": 207619, "n_test_rows": 207620,
            "sources": { "lgbm_full": "runs/lgbm/20261222-1054_lgbm_e9da166", "...": "..." } },
  "headline": { "n_features": 33, "n_seeds": 5,
                "macro_f1": { "mean": 0.7682, "std": 0.0020 }, "macro_recall": { "mean": 0.7619, "std": 0.0025 },
                "train_seconds": { "mean": 86.5, "std": 8.7 }, "infer_seconds": { "mean": 3.9, "std": 0.9 },
                "majority_macro_f1": 0.0421 },
  "seeds": [{ "seed": 0, "best_iteration": 139, "val_macro_f1": 0.7902, "test_macro_f1": 0.7707, "deployed": true }],
  "comparison": { "top_features": ["L7_PROTO", "..."],
                  "rows": [{ "model": "LightGBM", "full": { "mean": 0.7682, "std": 0.0020 },
                             "top": { "mean": 0.7482, "std": 0.0026 } }] },
  "per_class": [{ "class_id": 0, "class_name": "Benign", "n_rows": 55323,
                  "f1_full": { "mean": 0.9487, "std": 0.0005 }, "f1_top": { "mean": 0.9448, "std": 0.0007 },
                  "recall_full": { "mean": 0.9423, "std": 0.0003 }, "recall_top": { "mean": 0.9403, "std": 0.0003 } }],
  "confusion_matrix": { "labels": ["Benign", "..."], "counts": [[0]] },
  "k_curve": [{ "k": 8, "macro_f1": { "mean": 0.7762, "std": 0.0042 } }],
  "shap_ranking": [{ "rank": 1, "feature": "L7_PROTO", "mean_abs_shap": 0.5029 }],
  "gain_importance": [{ "feature": "TCP_WIN_MAX_IN", "gain_pct": 20.07 }]
}
```
- `mean`, `std`: trung bình và độ lệch chuẩn qua các seed. `full` = 33 đặc trưng, `top` = 8 đặc trưng SHAP xếp đầu.
- `confusion_matrix`: của model đang chạy (`deployed_seed`), hàng = lớp thật, cột = lớp dự đoán.
- `infer_seconds`: thời gian dự đoán cả tập test, do ML-project-20261 đo.
- `k_curve` là số **val**; các chỉ số còn lại là số **test** (trừ `val_macro_f1`).
- `shap_ranking` và `k_curve` lấy từ một lần huấn luyện trước run đang chạy ([03](03-model-and-data.md) mục 6).
