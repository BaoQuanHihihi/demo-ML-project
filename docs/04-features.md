# 04 — Đặc tả tính năng

Mỗi tính năng gồm: mục đích, luồng thao tác, quy tắc, tiêu chí chấp nhận (AC). Endpoint chi tiết ở
[05-api.md](05-api.md), giao diện ở [06-ui.md](06-ui.md).

---

## F1 — Phân loại một luồng + giải thích SHAP (MVP)

**Mục đích:** nhận một luồng **NetFlow gốc** (33 trường như CSV NF-ToN-IoT-v2), cho thấy giá trị nào nProbe ghi sai và
được sửa, rồi trả lời "đây là loại gì, vì sao".

### Luồng thao tác

1. Người dùng chọn cách nạp dữ liệu vào form:
   - **Lấy mẫu theo lớp**: chọn lớp (10 nút/ô chọn) → backend trả một dòng test ngẫu nhiên của lớp đó.
   - **Lấy mẫu bị phân loại sai**: (tùy chọn lọc theo lớp thật) → dòng test có `pred ≠ target`.
   - **Lấy mẫu ngẫu nhiên** (mọi lớp).
   - **Nhập tay**: sửa trực tiếp bất kỳ trường nào (giá trị như trong CSV gốc).
2. Bấm **Phân loại**.
3. Hiển thị:
   - Lớp dự đoán + độ tin cậy (xác suất lớn nhất), màu theo lớp; nhãn "Tấn công"/"Bình thường".
   - Nếu mẫu lấy từ test: **nhãn thật**, dấu ✓/✗, `row_id`, `flow_count` ("đại diện cho N luồng trong CSV gốc").
   - Biểu đồ cột ngang xác suất 10 lớp, sắp giảm dần.
   - Khối **"Sửa lỗi nProbe đã áp dụng"** (từ `transforms` của `/api/predict`): mỗi trường bị đổi giá trị hiện
     `giá trị gốc → giá trị model thấy` kèm lý do (vd `FLOW_DURATION_MILLISECONDS 4294405 → 562` vì thời lượng tràn
     uint32). Không có trường nào bị đổi thì ghi rõ như vậy.
   - **Waterfall SHAP** cho lớp đang xem: bias → top 8 đặc trưng → "các đặc trưng khác" → raw score; ghi rõ đơn vị
     logit. Nhãn mỗi thanh là giá trị **raw** như đã nhập, kèm `→ giá trị đã sửa` chỉ khi hai giá trị khác nhau
     (`ICMP_TYPE = 2048 → 0`). "Các đặc trưng khác" đếm trên **33** đặc trưng.
   - Bộ chọn "Giải thích cho lớp": mặc định lớp dự đoán; khi sai, gợi ý chọn lớp thật.

### Quy tắc

- Form ghi rõ **"Dữ liệu NetFlow gốc (NF-ToN-IoT-v2)"** và có 33 trường (`FEATURE_NAMES`, [03](03-model-and-data.md) mục 3),
  chia 2 nhóm: **Mã / cờ** (8, combobox có tìm kiếm, giá trị lấy từ `/api/meta`) và **Số đo** (25, ô số).
  - Combobox liệt kê đúng các giá trị đã thấy ở train, dạng `6 · TCP` hoặc chỉ số khi không có nhãn (`7.178`); số bên
    phải là số dòng train có giá trị đó.
  - Gõ được giá trị khác ngoài danh sách ("Dùng giá trị N (chưa thấy ở train)"); server vẫn dự đoán và trả cảnh báo.
- Mỗi trường có tooltip giải thích ý nghĩa (từ bảng mục 3 của [03](03-model-and-data.md)).
- Giá trị ngoài khoảng p1–p99 của train: viền cảnh báo vàng (vẫn cho gửi).
- Giá trị sẽ bị sửa vì `FLOW_DURATION_MILLISECONDS` tràn số hoặc `ICMP_TYPE` của luồng không phải ICMP: ghi chú màu xám cho biết
  sẽ sửa thành gì, **thay cho** hai cảnh báo trên. Thống kê train tính trên giá trị đã sửa, nên so giá trị gốc với nó sẽ
  báo sai (69% dòng test có thời lượng tràn số).
- Sửa tay bất kỳ trường nào sau khi lấy mẫu → bỏ nhãn thật (không còn là mẫu test nguyên vẹn), hiển thị
  "đã chỉnh sửa".
- Lỗi validate hiển thị ngay dưới trường tương ứng.

### Tiêu chí chấp nhận

- AC1.1 Lấy mẫu lớp X luôn trả dòng có `target = X` từ tập test.
- AC1.2 Xác suất trả về khớp `booster.predict` gọi trực tiếp (sai số ≤ 1e-6) và tổng = 1.
- AC1.3 `bias + Σ đóng góp = raw score` của lớp được giải thích (sai số ≤ 1e-6).
- AC1.4 Lấy mẫu bị phân loại sai luôn trả dòng có `pred ≠ target`.
- AC1.5 Phản hồi < 300 ms cho một luồng (đo tại backend, máy demo).
- AC1.6 Thiếu trường / sai kiểu / số âm / vượt giới hạn của trường → 422 nêu đúng tên trường; giao diện đánh dấu đúng ô.
- AC1.7 Khối "Sửa lỗi nProbe đã áp dụng" liệt kê đúng các `transforms` của response; waterfall hiện giá trị raw, kèm
  giá trị đã sửa khi khác.

---

## F2 — Kết quả mô hình (MVP)

**Mục đích:** số liệu đánh giá trung thực, khớp bảng kết quả của ML-project-20261; cho thấy LightGBM hơn các model khác ở
đâu và bỏ bớt đặc trưng thì mất bao nhiêu.

### Nội dung (đọc từ `report.json`, không tính lại khi chạy)

1. **Thẻ chỉ số**: macro-F1 và macro-recall (trung bình 5 seed, ± độ lệch chuẩn, kèm mốc "luôn đoán lớp đông nhất"),
   macro-F1 của đúng model đang chạy (seed 0), số đặc trưng.
2. **So sánh model**: LightGBM, Random Forest, MLP, Logistic regression ở 33 đặc trưng và top-8, kèm Δ; liệt kê tên 8 đặc trưng.
3. **F1 / recall từng lớp** của LightGBM ở 33 và top-8; tô vàng lớp yếu (F1 < 0.8) và ghi chú Backdoor chỉ có 24
   dòng test.
4. **Confusion matrix** 10×10 của model đang chạy: chuyển đổi số tuyệt đối ↔ chuẩn hóa theo hàng (recall). Hover ô →
   "Thật: A, Dự đoán: B, n = …".
5. **Kết quả từng seed**: số vòng boosting, macro-F1 val và test; đánh dấu seed đang chạy.
6. **Macro-F1 theo số đặc trưng k** (3 → 33, số **val**), thanh sai số là độ lệch chuẩn; đánh dấu k = 8.
7. **Độ quan trọng đặc trưng**: cột ngang mean |SHAP| của 33 đặc trưng, kèm % gain; ghi rõ SHAP lấy từ lần huấn luyện
   trước, gain lấy từ model đang chạy.

### Tiêu chí chấp nhận

- AC2.1 Mọi con số trên trang khớp bảng kết quả của ML-project-20261 (đối chiếu trong test).
- AC2.2 Confusion matrix: tổng ô = 207.620; macro-F1 tính từ nó bằng điểm test của seed 0.
- AC2.3 Trang tải < 1 s (một request `GET /api/report`).

---

## F3 — Phân loại hàng loạt từ CSV (MVP)

**Mục đích:** chạy mô hình trên nhiều luồng; nếu có nhãn thì tự tính chỉ số.

### Luồng thao tác

1. Kéo-thả hoặc chọn file `.csv` (có sẵn `batch_small.csv` / `batch_mixed.csv` trong `backend/data/samples/`,
   [03](03-model-and-data.md) mục 5). Chỉ có một định dạng đầu vào, **không có bước chọn định dạng**; vùng thả ghi:
   "CSV NetFlow gốc, cần đủ 33 cột đặc trưng" (cột thừa tự bỏ qua; cột `Attack` tùy chọn làm nhãn thật).
2. Chọn file xong là tự phân loại ngay, không có nút riêng.
3. Kết quả:
   - Tóm tắt: số dòng hợp lệ / bị loại (kèm lý do, tối đa 20 dòng lỗi đầu tiên), thời gian xử lý.
   - Phân bố lớp dự đoán (biểu đồ cột).
   - Nếu có nhãn (cột `Attack`): hai thẻ **Accuracy** và **Macro-F1 theo luồng** (mỗi dòng raw là một luồng),
     confusion matrix.
   - Thiếu cột bắt buộc: không có kết quả, hiện thông báo và **danh sách tên các cột thiếu**.
   - Bảng kết quả phân trang (50 dòng/trang): `#`, lớp dự đoán, độ tin cậy, nhãn thật (nếu có), ✓/✗;
     lọc theo lớp dự đoán (chỉ liệt kê các lớp có trong file), kết hợp được với "chỉ dòng sai".
   - Bấm một dòng → hộp thoại chi tiết như F1 (xác suất, sửa lỗi nProbe, waterfall SHAP, đổi lớp cần giải thích): gọi
     `POST /api/predict` với 33 giá trị raw của dòng (`rows[].features`), không đọc lại file ở trình duyệt.
   - Nút **Tải CSV kết quả** (sinh ở frontend, tên `<tên file>_results.csv`): **mọi** dòng hợp lệ, không theo bộ lọc;
     cột `#`, `pred_class`, `confidence`, `true_class` và `correct` (khi có nhãn), `prob_<lớp>` cho 10 lớp.

### Quy tắc

- Giới hạn: `MAX_UPLOAD_MB` (20 MB), `MAX_BATCH_ROWS` (50,000 dòng). Vượt → 413 với thông báo rõ.
- Header được kiểm tra trước khi đọc dữ liệu: thiếu cột bắt buộc → 422 ngay, liệt kê **đủ** các cột thiếu.
- Dòng dữ liệu nhiều ô hơn dòng tiêu đề (vd dấu phẩy thừa cuối dòng) → 422, vì không biết chắc ô nào thuộc cột nào.
- Dòng lỗi (không phải số, số âm, vượt giới hạn của trường, nhãn `Attack` lạ) **bị loại riêng**, không làm hỏng
  cả file. Nếu > 50% dòng lỗi → trả 422 (khả năng sai định dạng file).
- Không ghi file upload xuống đĩa; xử lý trong bộ nhớ, trả kết quả trong response (không lưu lịch sử).

### Tiêu chí chấp nhận

- AC3.1 `batch_small.csv` → accuracy và macro-F1 theo luồng khớp giá trị tính độc lập trong test.
- AC3.2 Dòng gốc của toàn bộ 207.620 dòng test, sau khi backend sửa, **trùng từng giá trị** với `dataset.parquet` của
  ML-project-20261 (kiểm tra trong `make samples`; [03](03-model-and-data.md) mục 5).
- AC3.3 5,000 dòng xử lý < 5 s.
- AC3.4 File thiếu cột → 422 liệt kê đủ các cột thiếu; giao diện hiện danh sách tên cột đó.

---

## F4 — Giám sát mô phỏng (Nên có)

**Mục đích:** minh họa IDS hoạt động liên tục. **Là mô phỏng**: phát lại các dòng của tập test (đã bỏ trùng,
không có thời gian thực) — giao diện luôn hiện nhãn "Phát lại mô phỏng từ tập test".

### Luồng thao tác

1. Chọn **chế độ lấy mẫu**:
   - *Lưu lượng thực*: rút dòng với xác suất ∝ `flow_count` (số luồng của CSV gốc trùng với dòng đó).
   - *Cân bằng lớp*: mỗi lớp xác suất như nhau (dễ thấy đủ 10 lớp khi trình diễn), trong lớp thì mọi dòng như nhau.
2. Chọn **tốc độ**: 1 / 5 / 20 / 50 luồng/giây.
3. **Bắt đầu / Tạm dừng / Đặt lại**.
4. Màn hình cập nhật liên tục:
   - Bộ đếm theo lớp dự đoán; tổng luồng; số cảnh báo (dự đoán ≠ Benign); tỷ lệ đúng tới hiện tại.
   - Timeline (cửa sổ 60 giây gần nhất): cột chồng theo lớp mỗi giây.
   - Danh sách cảnh báo mới nhất (tối đa 50): thời điểm, lớp dự đoán, độ tin cậy, nhãn thật, ✓/✗;
     bấm → chi tiết như F1.

### Quy tắc

- **Tạm dừng** đóng kết nối, giữ số liệu; bắt đầu lại thì mở kết nối mới và đếm tiếp. **Đặt lại** đóng kết nối và xóa
  hết. Đổi **tốc độ** giữ số liệu; đổi **chế độ** thì đếm lại từ 0, vì hai chế độ khác phân bố nên tỷ lệ không cộng dồn
  được.
- Ô **Seed** (chỉ chữ số, để trống = ngẫu nhiên) khóa khi đang phát. Đổi seed thì đếm lại từ 0; **Đặt lại** giữ seed
  nên bắt đầu lại ra đúng chuỗi cũ. Khi có seed, mỗi kết nối mới (chạy tiếp, đổi tốc độ, nối lại) gửi `skip` = số luồng
  đã đếm để nối tiếp chuỗi, không phát lại từ đầu; trình duyệt không được tự nối lại bằng URL cũ.
- Danh sách cảnh báo **đứng yên khi rê chuột hoặc focus** vào nó (số đếm vẫn chạy), để bấm trúng dòng cần xem.
- Chi tiết cảnh báo: `GET /api/samples/{row_id}` lấy 33 giá trị của dòng test, rồi `POST /api/predict` như F1.

- Truyền bằng **SSE** (`GET /api/stream?mode=&rate=&seed=&skip=`); mỗi sự kiện là một luồng đã dự đoán.
  Backend dự đoán **thật** từng lô nhỏ (không dùng cột `pred` dựng sẵn) để đúng tinh thần "giám sát".
- `seed` cố định → cùng chuỗi luồng, ở tốc độ nào cũng vậy (để diễn tập trước buổi bảo vệ cho chắc).
- Backend bị kẹt (vd đang xử lý CSV lớn) → chỉ phát bù tối đa 1 giây, phần trễ hơn bỏ nhịp chứ không dồn sự kiện.
- Đóng tab / bấm Dừng → backend ngừng phát (phát hiện client ngắt kết nối).
- Tốc độ > `STREAM_MAX_RATE` → bị giới hạn về mức tối đa.

### Tiêu chí chấp nhận

- AC4.1 Ở 50 luồng/giây, giao diện không giật (≥ 30 fps), bộ nhớ trình duyệt không tăng liên tục
  (giữ cửa sổ dữ liệu cố định).
- AC4.2 Cùng `seed` → cùng chuỗi 100 sự kiện đầu.
- AC4.3 Ngắt kết nối → backend dừng vòng phát trong ≤ 1 s.

---

## F5 — What-if (Tùy chọn, chưa làm)

**Mục đích:** cho thấy mô hình nhạy với đặc trưng nào.

- Trong màn hình F1, chọn một đặc trưng số → thanh trượt từ p1 đến p99 (thang log nếu phân bố lệch).
- Kéo thanh → gọi `POST /api/predict/sweep` một lần (20–50 điểm), vẽ đường xác suất của từng lớp theo giá trị
  đặc trưng; đánh dấu giá trị hiện tại.
- Với đặc trưng dạng mã: biểu đồ cột xác suất lớp dự đoán cho các giá trị phổ biến nhất (≤ 20).

### Tiêu chí chấp nhận

- AC5.1 Điểm trên đường tại giá trị hiện tại trùng xác suất của F1.
- AC5.2 Một lần quét 50 điểm < 500 ms.
