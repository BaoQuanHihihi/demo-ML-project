# 03 — Mô hình và dữ liệu

## 1. Mô hình LightGBM 33 đặc trưng

| Thuộc tính | Giá trị |
|---|---|
| Nguồn | `ML-project-20261/runs/lgbm/20261222-1054_lgbm_e9da166/seed_0/` |
| File backend nạp | `model.txt` (~30 MB, định dạng gốc của LightGBM, không phải pickle) |
| Bài toán | `multiclass`, 10 lớp |
| Đặc trưng | 33 cột, **tất cả là số**; model không có đặc trưng categorical |
| Số vòng boosting | **139** (dừng sớm theo macro-F1 val, chờ 100 vòng) → 139 × 10 = 1.390 cây |
| Siêu tham số chính | `learning_rate=0.05324`, `num_leaves=242`, `min_child_samples=50`, `subsample=0.998`, `colsample_bytree=0.9745`, `reg_lambda=0.24`, `min_child_weight=1.0`; không dùng trọng số lớp |
| Phiên bản | LightGBM 4.7.0, Python 3.14 |

`model.txt` được lưu ở vòng tốt nhất, nên `predict` và `pred_contrib` đều dùng hết số cây trong file, không cần truyền
`num_iteration`.

**Vì sao là seed 0.** Run này huấn luyện cùng cấu hình với 5 seed. Demo chỉ chạy được một model nên lấy seed 0, là seed
đã dùng khi tinh chỉnh tham số; chọn trước, không chọn theo điểm test. Seed 0 tình cờ có macro-F1 test cao nhất trong
5 seed (0,7707), nên trang Kết quả đặt trung bình 5 seed (0,7682 ± 0,0020) lên đầu và ghi riêng điểm của model đang chạy.

## 2. Lớp

| id | Lớp | Dòng test | F1 test (5 seed) |
|---|---|---|---|
| 0 | Benign | 55.323 | 0,9487 |
| 1 | Scanning | 4.771 | 0,6189 |
| 2 | XSS | 41.146 | 0,8385 |
| 3 | DDoS | 43.213 | 0,9726 |
| 4 | Password | 34.087 | 0,8317 |
| 5 | DoS | 1.566 | 0,4263 |
| 6 | Injection | 26.685 | 0,7430 |
| 7 | Backdoor | **24** | 0,6511 |
| 8 | MITM | 693 | 0,7841 |
| 9 | Ransomware | 112 | 0,8672 |

ML-project-20261 bỏ trùng 16.940.496 dòng CSV theo (33 đặc trưng đã sửa, nhãn), còn 1.038.096 dòng, rồi chia phân tầng
60/20/20 với seed 42: train 622.857, val 207.619, test **207.620**.

CSV gốc ghi nhãn chữ thường (`ddos`, chỉ `Benign` viết hoa); giao diện và API hiện tên ở bảng trên. Backdoor chỉ có 24
dòng test nên điểm của lớp này dao động mạnh, giao diện phải ghi chú chỗ đó.

## 3. 33 đặc trưng (đúng thứ tự trong `model.txt`)

Cột **Kiểu** chỉ quyết định cách hiện trên form: *mã* là ô chọn có danh sách giá trị đã thấy ở train, *số* là ô nhập số.
Với model thì cả hai đều là số.

| # | Đặc trưng | Kiểu | Ý nghĩa (NetFlow / nProbe) |
|---|---|---|---|
| 1 | `PROTOCOL` | mã | Số giao thức IP (6 = TCP, 17 = UDP, 1 = ICMP…) |
| 2 | `L7_PROTO` | mã | Giao thức tầng ứng dụng theo nDPI, số thập phân master.app (vd 7.178) |
| 3 | `IN_BYTES` | số | Số byte chiều src → dst; nâng lên cận dưới khi nhỏ hơn mức số gói cho phép |
| 4 | `IN_PKTS` | số | Số gói chiều src → dst |
| 5 | `OUT_BYTES` | số | Số byte chiều dst → src |
| 6 | `OUT_PKTS` | số | Số gói chiều dst → src |
| 7 | `TCP_FLAGS` | mã | OR tích lũy các cờ TCP của cả hai chiều |
| 8 | `CLIENT_TCP_FLAGS` | mã | OR tích lũy các cờ TCP phía client |
| 9 | `SERVER_TCP_FLAGS` | mã | OR tích lũy các cờ TCP phía server |
| 10 | `FLOW_DURATION_MILLISECONDS` | số | Thời lượng luồng (ms); giá trị tràn uint32 được sửa khi tiền xử lý |
| 11 | `DURATION_IN` | số | Thời lượng chiều src → dst (ms) |
| 12 | `DURATION_OUT` | số | Thời lượng chiều dst → src (ms) |
| 13 | `MIN_TTL` | số | TTL nhỏ nhất của các gói trong luồng |
| 14 | `MAX_TTL` | số | TTL lớn nhất của các gói trong luồng |
| 15 | `LONGEST_FLOW_PKT` | số | Kích thước gói lớn nhất (byte) |
| 16 | `SHORTEST_FLOW_PKT` | số | Kích thước gói nhỏ nhất (byte) |
| 17 | `RETRANSMITTED_IN_BYTES` | số | Số byte truyền lại chiều src → dst |
| 18 | `RETRANSMITTED_IN_PKTS` | số | Số gói truyền lại chiều src → dst |
| 19 | `RETRANSMITTED_OUT_BYTES` | số | Số byte truyền lại chiều dst → src |
| 20 | `RETRANSMITTED_OUT_PKTS` | số | Số gói truyền lại chiều dst → src |
| 21 | `SRC_TO_DST_AVG_THROUGHPUT` | số | Thông lượng src → dst (bps); sửa tràn uint32 khi thời lượng = 0 |
| 22 | `DST_TO_SRC_AVG_THROUGHPUT` | số | Thông lượng dst → src (bps); sửa tràn uint32 khi thời lượng = 0 |
| 23 | `NUM_PKTS_UP_TO_128_BYTES` | số | Số gói ≤ 128 byte |
| 24 | `NUM_PKTS_128_TO_256_BYTES` | số | Số gói 128–256 byte |
| 25 | `NUM_PKTS_256_TO_512_BYTES` | số | Số gói 256–512 byte |
| 26 | `NUM_PKTS_512_TO_1024_BYTES` | số | Số gói 512–1024 byte |
| 27 | `NUM_PKTS_1024_TO_1514_BYTES` | số | Số gói 1024–1514 byte |
| 28 | `TCP_WIN_MAX_IN` | số | Cửa sổ TCP lớn nhất chiều src → dst |
| 29 | `TCP_WIN_MAX_OUT` | số | Cửa sổ TCP lớn nhất chiều dst → src |
| 30 | `ICMP_TYPE` | mã | Loại × 256 + mã ICMP (2048 = echo request); đưa về 0 khi luồng không phải ICMP |
| 31 | `DNS_QUERY_TYPE` | mã | Loại truy vấn DNS (1=A, 28=AAAA, 12=PTR…; 0 = không phải DNS) |
| 32 | `DNS_TTL_ANSWER` | số | TTL của bản ghi DNS trả lời |
| 33 | `FTP_COMMAND_RET_CODE` | mã | Mã trả về của lệnh FTP (331, 530…; 0 = không phải FTP) |

Không dùng IP, cổng và các cột định danh khác của CSV gốc.

## 4. Định dạng đầu vào và tiền xử lý

**Đầu vào duy nhất là `raw`**: NetFlow gốc NF-ToN-IoT-v2, giá trị như lấy thẳng từ CSV gốc. Form F1, JSON
`/api/predict`, CSV F3 và mẫu lấy từ tập test đều ở dạng này. Đầu vào của model có **cùng 33 cột đó**, chỉ khác ở những
giá trị nProbe ghi sai đã được sửa (mục 4.2).

```
raw (33 cột, như CSV gốc) ──raw_netflow.convert_raw──▶ processed (33 cột, đã sửa) ──▶ LightGBM
                                    └─▶ transforms (trường nào bị đổi, vì sao) + dòng lỗi
```

### 4.1 Cột bắt buộc và kiểm tra giá trị

**33 cột bắt buộc** là 33 đặc trưng ở mục 3, đúng tên cột của CSV gốc (`catalog.FEATURE_NAMES`).

- **Thiếu cột** (header CSV / trường JSON) → lỗi **ngay, trước mọi xử lý khác**, liệt kê **đủ** các cột thiếu
  (`MissingColumnsError` → `422`).
- **Thừa cột → bỏ qua**, không cảnh báo (IP, cổng, `Label`, `DNS_QUERY_ID`…; JSON: `extra="ignore"`). Thứ tự cột đầu
  vào không quan trọng.

Kiểm tra từng ô (ô đọc từ chuỗi CSV hoặc số JSON; khoảng trắng hai đầu bỏ qua). Mỗi trường báo điều kiện **đầu
tiên** bị vi phạm theo thứ tự trong bảng; một dòng lỗi liệt kê **mọi** trường lỗi của nó (thứ tự `FEATURE_NAMES`):

| Điều kiện | Áp dụng | Lý do lỗi |
|---|---|---|
| Đọc được thành số (rỗng, `abc`, `nan` → lỗi) | mọi cột | `không phải số` |
| Hữu hạn (`inf`, `-inf` → lỗi) | mọi cột | `không hữu hạn` |
| `≥ 0` | mọi cột | `phải ≥ 0` |
| Số nguyên | mọi cột trừ `L7_PROTO` | `phải là số nguyên` |
| ≤ giới hạn của trường | mọi cột, theo bảng dưới | `phải ≤ …` |

| Giới hạn trên | Trường |
|---|---|
| 255 | `PROTOCOL`, 3 cột cờ TCP, `MIN_TTL`, `MAX_TTL` |
| 65.535 | `L7_PROTO`, `LONGEST_FLOW_PKT`, `SHORTEST_FLOW_PKT`, `TCP_WIN_MAX_*`, `ICMP_TYPE`, `DNS_QUERY_TYPE`, `FTP_COMMAND_RET_CODE` |
| 2³¹ − 1 | các cột đếm gói (`*_PKTS`, `NUM_PKTS_*`) |
| 2³² − 1 | các cột còn lại (byte, thời lượng, thông lượng, `DNS_TTL_ANSWER`) |

Các giới hạn này theo bề rộng trường NetFlow; toàn bộ CSV gốc nằm trong đó. Riêng cột đếm gói chặn ở 2³¹ − 1 để phép
co histogram ở mục 4.2 không tràn `int64`.

Dòng lỗi: CSV → **loại riêng** dòng đó (kèm lý do, không làm hỏng cả file); JSON → `422`.

### 4.2 Sửa lỗi nProbe (= `src/repair.py` của ML-project-20261)

Model được huấn luyện trên dữ liệu đã qua 5 phép sửa dưới đây, nên luồng raw phải đi qua **đúng** các phép này, **đúng
thứ tự** này. Bỏ qua chúng thì API vẫn chạy và vẫn trả kết quả, nhưng model nhận giá trị nó chưa từng thấy khi học.

| # | Mã `rule` | Khi nào | Sửa thành | Số dòng CSV gốc bị sửa |
|---|---|---|---|---|
| 1 | `flow_duration_wraparound` | `FLOW_DURATION_MILLISECONDS` trong [4.174.967, 4.294.967] (thời lượng âm bị tràn uint32) | `4.294.967 − x` | 3.127.422 |
| 2 | `icmp_type_non_icmp` | `PROTOCOL` không phải 1 hoặc 58 mà `ICMP_TYPE ≠ 0` (rác bộ nhớ) | `0` | 262.689 |
| 3 | `throughput_uint32_overflow` | Thời lượng một chiều = 0 và thông lượng đúng bằng (byte × 8000) mod 2³² nhưng không chia hết cho 8000 | `byte × 8000` | 221 |
| 4 | `in_bytes_lower_bound` | `IN_BYTES < IN_PKTS × max(SHORTEST_FLOW_PKT, 20)` | cận dưới đó | 66.652 |
| 5 | `packet_histogram_rescale` | Tổng 5 cột `NUM_PKTS_*` > `IN_PKTS + OUT_PKTS` | co theo tỷ lệ về đúng tổng số gói, phần dư dồn vào cột lớn nhất | 96.818 |

Phép 3 đứng trước phép 4 vì thông lượng phải tính từ `IN_BYTES` gốc. Mỗi cột chỉ do một phép sửa đổi giá trị
(`repair.RULE_BY_COLUMN`), nên nhìn cột bị đổi là biết phép nào.

Mỗi trường **bị đổi giá trị** sinh một `Transform` (`feature`, `raw_value`, `processed_value`, `rule`, `reason` tiếng
Việt, vd `ICMP_TYPE: 2048 → 0` vì `PROTOCOL=17, không phải ICMP / ICMPv6`). Giá trị không đổi thì không có transform.

`convert_raw(frame)` là hàm thuần (không sửa `frame`), trả kết quả đóng băng: bảng đã sửa của các dòng hợp lệ, giá trị gốc
đã đọc thành số, `transforms` từng dòng, vị trí gốc và danh sách dòng lỗi.

Ngoài 5 phép này không có bước nào khác: không mã hóa `L7_PROTO`, không chuẩn hóa, không đưa cờ TCP về 0 khi luồng không
phải TCP.

### 4.3 Nhãn (tùy chọn, cho CSV)

Chỉ cột **`Attack`** của dữ liệu gốc, bỏ khoảng trắng hai đầu và không phân biệt hoa thường (`benign` → `Benign`,
`ddos` → `DDoS`; `raw_netflow.attack_class_ids`). Giá trị không phải tên lớp → dòng lỗi. `Label` (nhị phân) bị bỏ qua
như cột thừa. Mỗi dòng CSV là **một luồng**, nên chỉ số của CSV là macro-F1 theo luồng.

### 4.4 Giá trị chưa từng thấy

Với 8 trường dạng mã, giá trị không có trong tập train **không** làm lỗi, LightGBM vẫn dự đoán, nhưng response kèm
`warnings` nêu rõ trường và giá trị. Tập giá trị đã thấy lấy từ `feature_domains.json` (mục 5). Kiểm tra trên giá trị **đã
sửa** (cái model nhìn thấy), vì thế `ICMP_TYPE` rác của luồng TCP (đã về 0) không bị cảnh báo.

## 5. Dữ liệu sinh sẵn — `backend/data/` (có commit)

Sinh bằng `make samples` (`scripts/export_samples.py` + `scripts/export_lib/`), đọc ML-project-20261 **chỉ đọc**, cần
model đã copy. Mất khoảng 30 giây vì phải quét CSV gốc 2,7 GB. Chạy lại → file **giống hệt từng byte** (seed 42).

| File | Nội dung | Kích thước |
|---|---|---|
| `test_samples.parquet` | Toàn bộ 207.620 dòng test ở dạng **raw**: `row_id` + 33 đặc trưng + `target` + `flow_count` (số luồng của CSV gốc trùng với dòng này) + `pred` (dự đoán của model đang chạy) | 4,1 MB |
| `feature_domains.json` | Thống kê **train**: trường mã → `values: [{value, label, count}]` (giá trị đã thấy, tăng dần); trường số → `min, p1, p50, p99, max` | 38 KB |
| `report.json` | Số liệu trang F2 (mục 6) | 18 KB |
| `samples/batch_small.csv` | 1.000 dòng, chia **đều theo lớp** (108–109 dòng/lớp; Backdoor chỉ có 24 dòng nên lấy hết) | 120 KB |
| `samples/batch_mixed.csv` | 5.000 dòng, giữ **tỷ lệ lớp của tập test**: Benign 1.332 · DDoS 1.041 · XSS 991 · Password 821 · Injection 642 · Scanning 115 · DoS 38 · MITM 17 · Ransomware 3 · Backdoor 0 (tỷ lệ của lớp này chưa tới 1 dòng) | 615 KB |

Hai CSV mẫu có 33 cột đặc trưng + `Label` + `Attack` + `row_id`; ba cột cuối không đi vào model.

**Mẫu là dòng thật của CSV gốc.** `dataset.parquet` của ML-project-20261 chỉ giữ giá trị đã sửa, nên script đọc lại CSV
gốc, sửa từng dòng bằng chính code của backend, rồi khớp theo (33 đặc trưng, nhãn) để lấy **dòng gốc xuất hiện đầu tiên**.
Nhờ vậy mẫu test trên web còn nguyên lỗi nProbe và cho thấy bước sửa hoạt động.

Script **tự kiểm tra trước khi ghi**, lệch → in chỗ lệch, thoát mã 1, không ghi file:

1. Tổng số dòng CSV và số dòng mỗi phép sửa đã đổi trùng `prepare_summary.json`, trên cả 16.940.496 dòng.
2. Mọi dòng test tìm được dòng gốc; giá trị sau khi sửa trùng `dataset.parquet`; số dòng trùng khớp `dup_count`.
3. Confusion matrix tính lại bằng `model.txt` đã copy trùng **từng ô** với `metrics.json` của seed 0.
4. Macro-F1 từng seed của cả 8 run tính lại từ confusion matrix trùng `metrics.json`.
5. Bảng SHAP và gain nói về đúng 33 đặc trưng; bộ top-8 đúng là 8 hạng đầu của SHAP.
6. Hai CSV mẫu đọc lại từ đúng chuỗi sẽ ghi cho lại đúng dòng test theo `row_id`.

Không lấy dòng nào từ train/val cho các file mẫu; `feature_domains.json` chỉ là thống kê train.

## 6. Số liệu báo cáo — `report.json`

Lấy từ output của ML-project-20261, **không chép tay**. Tên run được ghim trong `scripts/export_lib/sources.py`.

| Phần | Nguồn trong ML-project-20261 |
|---|---|
| `headline`, `seeds`, `per_class`, `confusion_matrix` (33 đặc trưng) | `runs/lgbm/20261222-1054_lgbm_e9da166` |
| `per_class` (top-8) | `runs/lgbm/20261222-1108_lgbm_e9da166` |
| `comparison` | 8 run của LightGBM, Random Forest, MLP, Logistic regression ở 33 và 8 đặc trưng |
| `k_curve`, `shap_ranking` | `runs/shap/20261220-2319_shap_4236f5c` |
| `gain_importance` | `training_summary.json` của model đang chạy |
| Số dòng CSV / train / val / test | `data/processed/prepare_summary.json` |

Macro-F1 test (trung bình ± độ lệch chuẩn, 5 seed):

| Model | 33 đặc trưng | Top-8 |
|---|---|---|
| LightGBM | **0,7682 ± 0,0020** | 0,7482 ± 0,0026 |
| Random Forest | 0,7503 ± 0,0025 | 0,7433 ± 0,0020 |
| MLP | 0,7243 ± 0,0040 | 0,6876 ± 0,0118 |
| Logistic regression | 0,5099 | 0,3037 |
| Luôn đoán lớp đông nhất | 0,0421 | |

Hai điều phải nói rõ trên giao diện:

- `k_curve` là số **val**, không phải test.
- Bảng SHAP và đường theo k được tính từ một lần huấn luyện LightGBM **trước** run đang chạy, trên mẫu lấy từ tập
  train. Chúng giải thích vì sao chọn 8 đặc trưng đó, không phải giải thích đúng model trong demo. Cột gain thì lấy từ
  chính model đang chạy.

Cấu trúc khóa: xem `GET /api/report` trong [05-api.md](05-api.md).

## 7. Giải thích bằng TreeSHAP

```python
contrib = booster.predict(X, pred_contrib=True)         # X: (n, 33) float64
contrib = contrib.reshape(len(X), 10, 33 + 1)           # [:, c, :33] đóng góp; [:, c, 33] bias
raw = booster.predict(X, raw_score=True)                # (n, 10)
```

- **Bất biến** (kiểm tra trong test): `contrib[i, c, :].sum() ≈ raw[i, c]` (sai số ≤ 1e-6);
  `softmax(raw[i]) ≈ predict_proba[i]`.
- Đơn vị là **logit** (raw margin), không phải xác suất. Giao diện ghi rõ.
- Mặc định giải thích **lớp được dự đoán**; cho phép chọn lớp khác (vd lớp thật khi dự đoán sai).
- Trả về top-k (mặc định 8) đặc trưng theo |đóng góp|, phần còn lại gộp thành "33 − k đặc trưng khác". Số 8 này là số
  dòng hiện trên biểu đồ, không liên quan tới bộ top-8 của ML-project-20261.
