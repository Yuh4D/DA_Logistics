# 06 — Vấn đề đã biết

> Ghi lại các vấn đề **đang mở**: mâu thuẫn tài liệu, dữ liệu chưa khớp, giới hạn kỹ thuật.
> Cập nhật: **2026-12-07** (phiên dựng bộ tài liệu spec-driven).
> Không dùng tệp này thay cho `04_ROADMAP.md`.

## Mức độ

| Mức | Ý nghĩa |
|---|---|
| **BLOCKER** | Chặn việc viết test hoặc chặn nội dung báo cáo; phải chốt trước GĐ 1 |
| **MAJOR** | Ảnh hưởng kết quả demo, có cách tránh tạm |
| **MINOR** | Không chặn demo, sửa sau |
| **ENV** | Phụ thuộc môi trường/máy, không phải lỗi mã nguồn |

## Tổng hợp

| ID | Nhóm | Vấn đề | Mức |
|---|---|---|---|
| KI-01 | Số liệu | Bảng 4 nhóm trong Chương 3 (13/26/27/34) khác workbook (12/28/27/33) | **BLOCKER** |
| KI-02 | Làm sạch | Phân rã 21 dòng bị loại (9/4/3/5) không tái lập được từ dữ liệu (1/1/19) | **BLOCKER** |
| KI-03 | Số liệu | "108 khách hàng" trong bản mô tả khác dữ liệu (119 mã có dòng, 121 mã tổng) | **BLOCKER** |
| KI-04 | Số liệu | "5 khách bị loại" khác thực tế (21 khách không phân cụm, 3 khách theo dõi) | **BLOCKER** |
| KI-05 | Phân cụm | Không tái lập tuyệt đối phân vùng workbook; thiếu `random_state` và công thức đặc trưng | **MAJOR** |
| KI-06 | So sánh kỳ | Thăng hạng 13 / Tụt hạng 34 không khớp ma trận dịch chuyển (24 khách đi lên) | **MAJOR** |
| KI-07 | Dữ liệu mẫu | 33/100 khách có tên chung "Doanh nghiệp Tư nhân / Công ty số N" | **MAJOR** |
| KI-08 | Tài liệu | Hai con số động lực trong Chương 3 (13% / 34%) không khớp dữ liệu mẫu | **MINOR** |
| KI-09 | Kỳ báo cáo | `demo/index.html` ghi Q3/2026, lệch kỳ Q2/2026 đã chốt | **MINOR** |
| KI-10 | Công cụ | Cột "Giá trị" ở dashboard là công thức chưa cache → đọc bằng thư viện ra rỗng | **MINOR** |
| KI-11 | Dữ liệu mẫu | Mã `KH103` xuất hiện hai nơi với hai tên khác nhau | **MINOR** |
| KI-12 | Dữ liệu mẫu | Không có dữ liệu thô Q1, chỉ có cột kết quả Q1 trong sheet RFM | **MINOR** |

---

## Chi tiết

### KI-01 — Bảng 4 nhóm lệch giữa báo cáo và workbook · **BLOCKER**

**Hiện tượng.** Hai bảng không thể cùng đúng:

| Nhóm | Báo cáo Ch.3 (`nguon/ban-mo-ta.txt` mục 6) | Workbook (`RFM_Phan_Nhom_Q2`) |
|---|---|---|
| Khách hàng chiến lược | 13 khách · R 6 · F 13,0 · M 1,20 tỷ · 48,8 % | **12 khách · R 9,50 · F 6,00 · M 0,90 tỷ · 33,84 %** |
| Trung thành tiềm năng | 26 khách · R 18 · F 5,0 · M 0,41 tỷ · 33,4 % | **28 khách · R 21,29 · F 5,86 · M 0,40 tỷ · 35,06 %** |
| Có nguy cơ rời bỏ | 27 khách · R 49 · F 2,6 · M 0,16 tỷ · 13,5 % | **27 khách · R 66,48 · F 3,78 · M 0,22 tỷ · 18,37 %** |
| Ít hoạt động | 34 khách · R 76 · F 1,5 · M 0,04 tỷ · 4,3 % | **33 khách · R 39,70 · F 2,48 · M 0,12 tỷ · 12,73 %** |

Chỉ có tổng (100 khách, 31,94 tỷ) là khớp nhau.

**Ảnh hưởng.** Nếu để nguyên, màn "Phân nhóm" sẽ hiển thị một bảng, báo cáo bảo vệ một bảng khác — hội đồng chỉ cần so hai chỗ là thấy. Đây cũng là mục chặn việc viết test GĐ 1.

**Cách xử lý.** Chọn một trong hai:

- **(a) Lấy workbook làm chuẩn** → sửa bảng trong Chương 3 thành 12/28/27/33 và các số R/F/M tương ứng. Nhanh, không phải sinh lại dữ liệu. Rủi ro: nếu bảng cũ đã in trong bản nộp thì phải sửa bản nộp.
- **(b) Lấy báo cáo làm chuẩn** → phải chạy lại pipeline cho ra đúng 13/26/27/34, rồi sinh lại cột nhóm trong workbook. Khó hơn vì cỡ nhóm phụ thuộc `random_state`; không có gì bảo đảm ra đúng 13/26/27/34.

**Đề xuất:** (a). Bảng trong báo cáo là bản nháp; workbook là thứ có thể tính lại và kiểm chứng. Ghi lại `random_state` đã dùng để từ nay về sau tái lập được.

---

### KI-02 — Phân rã dòng bị loại không tái lập được · **BLOCKER**

**Hiện tượng.** Báo cáo ghi 441 dòng thô, loại 21 dòng gồm *9 đơn huỷ + 4 trùng mã vận đơn + 3 thiếu ngày/doanh thu + 5 dòng mã nội bộ*. Nhưng cột `Ghi chú làm sạch dữ liệu` trong file chỉ có:

| Lý do | Số dòng |
|---|---|
| `Không phát sinh lô hợp lệ trong kỳ` | 19 |
| `Loại khi làm sạch (Đơn hủy)` | 1 |
| `Loại khi làm sạch (Chưa hoàn tất)` | 1 |

**Không có** dòng nào mang lý do trùng mã vận đơn, thiếu ngày, doanh thu không hợp lệ, hay mã nội bộ. Kiểm chứng: 441 mã vận đơn đều duy nhất, mọi dòng đều có ngày và doanh thu.

**Ảnh hưởng.** Màn "Tải dữ liệu" phải hiện bảng đếm theo từng lý do. Nếu code cứng 9/4/3/5 thì hiển thị sai ngay với file mẫu chuẩn; nếu hiện đúng dữ liệu thì bảng sẽ là 21/0/0/0 và lệch báo cáo.

**Cách xử lý.**
1. Con số **tổng** (441 → 420 → 100 khách) giữ nguyên — đây là số vàng, đã kiểm chứng.
2. Bảng **phân rã** phải tính tại chỗ từ dữ liệu, không cứng.
3. Sửa câu trong Chương 3 cho khớp dữ liệu, **hoặc** sinh lại file mẫu có đủ 4 loại lỗi (khi đó phải bảo đảm tổng vẫn là 21 dòng bị loại).

**Đề xuất:** sinh lại file mẫu có đủ 4 lỗi, vì một sản phẩm "làm sạch dữ liệu" mà file mẫu không có lỗi trùng mã / thiếu ngày thì không chứng minh được tính năng. Tổng 21 dòng bị loại giữ nguyên.

---

### KI-03 — Số khách hàng không khớp · **BLOCKER**

| Nguồn | Số khách |
|---|---|
| `nguon/ban-mo-ta.txt` | 108 khách hàng thô |
| `nguon/bao-cao-chuong-3.txt` | 108 khách hàng thô |
| Dữ liệu thật | **119 mã** có dòng trong file; **121 mã** tổng cộng (KH001–KH121) |
| Phân cụm | 100 khách |

**Ảnh hưởng.** Câu "441 dòng của 108 khách" xuất hiện nhiều lần trong báo cáo. Con số đúng tính từ file là 119 (không kể `KH101`, `KH102` không có dòng nào).

**Cách xử lý.** Sửa thành 119, hoặc bỏ con số tổng khách khỏi phần mô tả dữ liệu và chỉ nêu 100 khách đưa vào phân cụm. Không nên để hai con số mâu thuẫn trong cùng một chương.

---

### KI-04 — "5 khách bị loại" khác thực tế · **BLOCKER**

**Hiện tượng.**

- Báo cáo: *"5 khách hàng không còn lô hàng hợp lệ nào trong kỳ nên không đưa vào phân tích"*.
- Thực tế: **21 khách** không được phân cụm — 2 khách không có dòng nào (`KH101`, `KH102`) + 19 khách có dòng nhưng đều bị loại (`KH103`–`KH121`).
- Sheet `Theo_Doi_Lien_Ky` chỉ liệt kê **3 khách** (`KH101`, `KH102`, `KH103`).

**Ảnh hưởng.** Quyết định nghiệp vụ số 4 nói khách không phát sinh *vẫn được theo dõi*. Nếu web chỉ theo dõi 3 khách thì 18 khách còn lại biến mất không dấu vết.

**Cách xử lý.** Chốt: theo dõi **3 khách có dữ liệu lịch sử thật** (`KH101`–`KH103`) và **loại hẳn** 18 dòng đệm `KH104`–`KH121` khỏi file mẫu, vì đó là dòng tạo cho đủ 441 chứ không phải khách thật. Khi đó:

- Tổng dòng thô giảm còn 423 → phải bù 18 dòng lỗi khác để giữ tổng 441, hoặc chấp nhận đổi số vàng.
- Hoặc giữ nguyên file và nói rõ trong báo cáo "21 khách không phân cụm, trong đó 3 khách được theo dõi liên kỳ".

**Đề xuất:** chọn cách thứ hai (giữ file, sửa câu chữ) để không phải đổi số vàng.

---

### KI-05 — Phân cụm không tái lập tuyệt đối · **MAJOR**

**Hiện tượng.** Đã thử 6 biến thể đặc trưng × 1000 seed. Không tổ hợp nào tái lập **chính xác** phân vùng trong workbook:

| Biến thể | ARI tốt nhất so với workbook | Cỡ nhóm |
|---|---|---|
| R thô, `ln(1+F)`, `ln(M)` + z-score (theo Chương 3) | 0,9117 | 12 / 28 / 28 / 32 |
| 3 điểm 0–100 + z-score | **0,9402** | **12 / 27 / 28 / 33 (khớp)** |
| R, F, M thô + z-score | 0,8579 | 12 / 28 / 30 / 30 |
| 3 điểm 0–100, không chuẩn hoá | 0,9117 | 12 / 28 / 28 / 32 |

ARI 0,94 trên 100 khách nghĩa là khoảng **3 khách ở biên** bị xếp khác. Cỡ nhóm khớp hoàn toàn khi dùng **3 điểm 0–100**.

**Nguyên nhân.** Workbook không ghi lại `random_state`, phiên bản `scikit-learn`, hay đúng công thức đặc trưng đã dùng.

**Ảnh hưởng.** Test "chạy ra đúng số vàng" không thể đòi khớp từng khách nếu không biết seed.

**Cách xử lý.** Chốt ngay trong `02_TECH_DECISIONS.md`:

1. Đặc trưng: **3 điểm 0–100** (phương án B) — vì đây là biến thể duy nhất khớp cỡ nhóm workbook.
2. `random_state = 42`.
3. Ghi lại phiên bản `scikit-learn`.

Test vàng khi đó kiểm tra: **cỡ nhóm khớp tuyệt đối** + **ARI ≥ 0,90** so với nhãn trong fixture, thay vì đòi khớp 100/100.

---

### KI-06 — Thăng hạng / Tụt hạng không khớp ma trận · **MAJOR**

**Hiện tượng.** Cột `Biến động dịch chuyển` trong workbook ghi: Thăng hạng **13**, Giữ nguyên **50**, Tụt hạng **34**, Mới phát sinh **3**.

Nhưng ma trận Q1 → Q2 cho thấy số khách đi lên nhiều hơn thế:

| Q1 ↓ / Q2 → | Chiến lược | Trung thành | Nguy cơ | Ít hoạt động |
|---|---|---|---|---|
| Chiến lược (23) | 4 | 8 | 11 | 0 |
| Trung thành (43) | **20** | 4 | 16 | 3 |
| Nguy cơ (5) | 0 | 0 | 0 | 5 |
| Ít hoạt động (26) | **4** | 0 | 0 | 22 |

Đi lên theo thứ hạng M: 20 + 4 = **24** khách, không phải 13.

**Hệ quả.** Một trong hai bảng sai, hoặc cột `Biến động` tính theo một định nghĩa khác (ví dụ chỉ tính khi đổi từ nhóm xấu lên nhóm tốt liền kề).

**Cách xử lý.** Chốt định nghĩa rồi tính lại: *"Thăng hạng = nhóm mới có M trung bình cao hơn nhóm cũ"* là định nghĩa đơn giản nhất và khớp ma trận. Ghi định nghĩa vào `03_DATA_CONTRACT.md` mục 7.

---

### KI-07 — 33% khách có tên chung · **MAJOR**

`KH068`–`KH100` (33 khách) mang tên `Doanh nghiệp Tư nhân / Công ty số 68` … `Công ty số 100`. Chỉ 67 khách đầu có tên doanh nghiệp thật.

**Ảnh hưởng.** Màn danh sách khách và màn so sánh kỳ sẽ có một phần ba dòng trông như dữ liệu giả. Người xem dễ kết luận cả bộ dữ liệu là bịa.

**Cách xử lý.** Đổi 33 tên thành tên doanh nghiệp Việt Nam thật (có thể sinh theo ngành nghề). Không ảnh hưởng số vàng vì tên không tham gia tính toán.

---

### KI-08 — Hai con số động lực trong Chương 3 · **MINOR**

Câu *"khoảng 13% khách hàng tạo ra gần một nửa doanh thu của quý, còn khoảng 34% khách hàng chỉ phát sinh 1–2 lô hàng"* được dẫn là "số liệu thống kê tại công ty". Đo trên dữ liệu mẫu:

| Phát biểu | Dữ liệu mẫu |
|---|---|
| 13 % khách tạo ra gần một nửa doanh thu | top 13 % chiếm **35,4 %** doanh thu |
| 34 % khách chỉ 1–2 lô | **18 %** khách có F ≤ 2 |

**Cách xử lý.** Nếu là số liệu thật của công ty thì ghi rõ nguồn (báo cáo nào, kỳ nào) để không bị đối chiếu với workbook. Nếu lấy từ workbook mẫu thì phải sửa thành 35 % và 18 %.

---

### KI-09 — Demo ghi Q3/2026 · **MINOR**

`demo/index.html` hiển thị "Q3/2026", kỳ 01/09–30/11/2026, ngày phân tích 01/12/2026; workbook và quyết định hiện tại là **Q2/2026**, ngày phân tích **2026-06-30**. Việc sửa nằm trong checklist GĐ 3.

### KI-10 — Dashboard dùng công thức chưa cache · **MINOR**

Cột `Giá trị` ở sheet `Tong_Quan_Dashboard` là công thức Excel. File được sinh bằng thư viện nên **không có giá trị cache**; đọc bằng `openpyxl` với `data_only=True` sẽ ra `None`. Vì vậy `verify_golden.py` phải tự tính từ sheet dữ liệu thô, **không** đọc bảng tổng hợp. Ghi chú lại để lần sau không mất thời gian dò.

### KI-11 — Mã KH103 xuất hiện hai nơi · **MINOR**

Trong sheet giao dịch, `KH103` là dòng đệm tên `Khách hàng lưu trữ / Không phát sinh lô hợp lệ số 103`. Trong sheet `Theo_Doi_Lien_Ky`, `KH103` là `Công ty CP Thương mại Tây Đô`, giao dịch cuối 2026-01-29. Hai bản ghi cùng mã nhưng khác tên — cần thống nhất khi nhập vào DB (khoá duy nhất theo `ma`).

### KI-12 — Không có dữ liệu thô Q1 · **MINOR**

Workbook chỉ có cột **kết quả** Q1 (`Nhóm kỳ trước`, `Q1 - R/F/M`) trong sheet RFM. Không có file giao dịch Q1, nên không thể tái lập kỳ trước bằng pipeline. Hệ quả: web chỉ so sánh được Q1 → Q2 dựa trên cột có sẵn, không chạy lại được Q1. Với màn so sánh của sản phẩm, cần import file Q1 thật khi vận hành.

---

## Đã xử lý

| ID | Vấn đề | Kết quả |
|---|---|---|
| — | Máy không chạy được lệnh shell (`grantWrite(D:\DA_logistics)` Win32 5) | ✅ 2026-12-07: sandbox chuyển sang toàn quyền ghi, shell chạy bình thường |
| — | Chưa có git repo | ✅ 2026-12-07: `git init`, nhánh `main`, có `.gitignore` |
| — | Thiếu thư viện Python cho dự án | ✅ 2026-12-07: cài được `openpyxl 3.1.5`, `scikit-learn 1.9.1` trên Python 3.14.5 |
| — | Ba tệp `.txt` gốc lẫn với bộ tài liệu mới | ✅ 2026-12-07: chuyển vào `docs/nguon/` |

## Ghi chú cho buổi demo

- Mọi con số hiển thị phải khớp `docs/fixtures/golden.json`; trước khi demo chạy lại `python docs/tools/verify_golden.py`.
- Nếu KI-01 chưa chốt, **không** mở màn "Phân nhóm" trước hội đồng — đó là chỗ lệch dễ thấy nhất.
- Chuẩn bị sẵn câu trả lời cho KI-02 nếu bị hỏi "file này có mấy loại lỗi".
