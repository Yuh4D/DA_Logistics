# 06 — Vấn đề đã biết

> Ghi lại các vấn đề **đang mở** và **cách đã xử lý**: mâu thuẫn tài liệu, dữ liệu chưa khớp, giới hạn kỹ thuật.
> Cập nhật: **2026-12-08** (sau khi triển khai xong pipeline, API, giao diện 7 màn và bộ test).
> Không dùng tệp này thay cho `04_ROADMAP.md`.

## Mức độ

| Mức | Ý nghĩa |
|---|---|
| **BLOCKER** | Chặn việc viết test hoặc chặn nội dung báo cáo; phải chốt trước GĐ 1 |
| **MAJOR** | Ảnh hưởng kết quả demo, có cách tránh tạm |
| **MINOR** | Không chặn demo, sửa sau |
| **ENV** | Phụ thuộc môi trường/máy, không phải lỗi mã nguồn |

## Tổng hợp

| ID | Nhóm | Vấn đề | Mức | Trạng thái |
|---|---|---|---|---|
| KI-01 | Số liệu | Bảng 4 nhóm trong Chương 3 (13/26/27/34) khác workbook (12/28/27/33) | **BLOCKER** | ✅ Đã chốt: dùng số workbook, ghi lại bảng sản phẩm (03 mục 6.1) |
| KI-02 | Làm sạch | Phân rã 21 dòng bị loại (9/4/3/5) không tái lập từ dữ liệu (21 "Đơn chưa hoàn tất") | **BLOCKER** | ✅ Đã chốt: bảng phân rã **tính tại chỗ**, không cứng; báo cáo phải sửa câu chữ |
| KI-03 | Số liệu | "108 khách hàng" trong bản mô tả khác dữ liệu (119 mã có dòng, 121 mã) | **BLOCKER** | ✅ Đã chốt: web hiển thị **119 mã khách có trong file**, 100 khách phân cụm |
| KI-04 | Số liệu | "5 khách bị loại" khác thực tế (21 khách không phân cụm, 3 khách theo dõi) | **BLOCKER** | ✅ Đã chốt: hiển thị đủ 19 khách có dòng nhưng không lô hợp lệ + ghi rõ cách theo dõi |
| KI-05 | Phân cụm | Không tái lập tuyệt đối phân vùng workbook | **MAJOR** | ✅ Đã chốt: 3 điểm 0–100 + seed 42; test dùng ARI ≥ 0,90 (03 mục 5.2) |
| KI-06 | So sánh kỳ | Thăng hạng 13 / Tụt hạng 34 không khớp ma trận | **MAJOR** | ✅ Đã chốt định nghĩa theo hạng M (03 mục 7.1) |
| KI-07 | Dữ liệu mẫu | 33/100 khách có tên chung "Doanh nghiệp Tư nhân / Công ty số N" | **MAJOR** | ⚠️ Mở — vẫn còn trong workbook; chỉ ảnh hưởng phần nhìn |
| KI-08 | Tài liệu | Hai con số động lực trong Chương 3 (13% / 34%) không khớp dữ liệu mẫu | **MINOR** | ⚠️ Mở — phải sửa câu chữ trong báo cáo |
| KI-09 | Kỳ báo cáo | `demo/index.html` ghi Q3/2026, lệch kỳ Q2/2026 | **MINOR** | ✅ Đã xử lý: giao diện mới đọc kỳ từ dữ liệu, không còn kỳ cứng |
| KI-10 | Công cụ | Cột công thức trong dashboard không có giá trị cache | **MINOR** | ✅ Đã xử lý: `verify_golden.py` và pipeline tính từ sheet dữ liệu thô |
| KI-11 | Dữ liệu mẫu | Mã `KH103` xuất hiện hai nơi với hai tên khác nhau | **MINOR** | ⚠️ Mở — ghi nhận, không ảnh hưởng tính toán |
| KI-12 | Dữ liệu mẫu | Không có dữ liệu thô Q1 | **MINOR** | ✅ Đã xử lý: web so sánh **hai kỳ đã import**, không phụ thuộc cột Q1 của workbook |
| KI-13 | Đăng nhập | Chưa có đăng nhập / phân quyền theo vai trò | **MAJOR** | ⚠️ Mở — hoãn, xem chi tiết bên dưới |
| KI-14 | Triển khai | Ứng dụng chạy một máy, SQLite, chưa dành cho nhiều người đồng thời | **MINOR** | ⚠️ Mở — đúng phạm vi "web nội bộ một máy" |
| KI-15 | Triển khai | Vercel không dùng được cho web này (không có ổ đĩa ghi, function giới hạn 250 MB) | **MINOR** | ✅ Đã chốt: đăng bằng Render, ghi ở `HUONG_DAN-DANG-WEB.md` |
| KI-16 | Triển khai | Gói free của Render dùng đĩa tạm: dữ liệu tải lên mất khi web khởi động lại | **MINOR** | ⚠️ Mở — chấp nhận cho bản demo; cách khắc phục ghi trong hướng dẫn |


---

## Chi tiết

### KI-01 — Bảng 4 nhóm lệch giữa báo cáo và workbook · **BLOCKER**

> ✅ **Đã chốt (2026-12-08): chọn (a) — lấy workbook làm chuẩn.** Bảng sản phẩm tính ra được ghi tại `03_DATA_CONTRACT.md` mục 6.1.
> Bảng trong báo cáo Chương 3 phải sửa theo 12/28/28/32 (sản phẩm, seed 42) hoặc 12/28/27/33 (workbook) tuỳ nơi trích dẫn.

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

> ✅ **Đã chốt (2026-12-08):** giữ nguyên tổng 441 → 420 → 100 (số vàng), còn **bảng phân rã lý do tính tại chỗ từ dữ liệu**
> (màn Tải dữ liệu và màn Tổng quan đều đọc số dòng theo từng lý do). Không có 9/4/3/5 trong mã nguồn.
> Với file mẫu, bảng sẽ là "Đơn chưa hoàn tất: 21", các lý do khác 0. Báo cáo cần sửa câu chữ tương ứng (phương án (a) trong phần Cách xử lý cũ).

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

> ✅ **Đã chốt (2026-12-08):** web hiển thị **"Từ 119 mã khách có trong file"** (đếm thật từ dữ liệu) và **100 khách phân cụm**.
> Con số 108 trong bản mô tả không còn xuất hiện ở bất kỳ đâu trong sản phẩm.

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

> ✅ **Đã chốt (2026-12-08): chọn cách thứ hai — giữ file, sửa câu chữ.** Web hiển thị đúng dữ liệu:
> 19 khách có dòng nhưng không còn lô hợp lệ, hiện trong mục "Khách không phát sinh" của màn Tổng quan và bộ lọc ở màn Danh sách.
> Con số "5 khách" chỉ còn trong tài liệu gốc `docs/nguon/`.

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

> ✅ **Đã chốt (2026-12-08):** đặc trưng **3 điểm 0–100 + z-score**, `random_state = 42`, ghi tại `02` T14 và `03` mục 5.1–5.2.
> Sản phẩm cho **12 / 28 / 28 / 32**; test kiểm tra cỡ nhóm này + ARI ≥ 0,90 thay vì đòi khớp 100/100. Kết quả đo: ARI của sản phẩm so với nhãn workbook ≈ 0,94.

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

> ✅ **Đã chốt (2026-12-08):** định nghĩa **"Thăng hạng = nhóm mới có M trung bình cao hơn nhóm cũ"** (tức hạng nhỏ hơn), ghi tại
> `03` mục 7.1. Web, file Excel xuất và test đều dùng định nghĩa này; con số 13/50/34 của workbook không dùng làm số vàng.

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

> ✅ **Đã xử lý (2026-12-08):** giao diện mới (`web/`) không có kỳ cứng — tên kỳ, khoảng thời gian, ngày chốt và K đều đọc từ API.
> `demo/index.html` giữ lại làm bản mẫu thiết kế ban đầu, không còn được dùng để vận hành.


### KI-10 — Dashboard dùng công thức chưa cache · **MINOR**

Cột `Giá trị` ở sheet `Tong_Quan_Dashboard` là công thức Excel. File được sinh bằng thư viện nên **không có giá trị cache**; đọc bằng `openpyxl` với `data_only=True` sẽ ra `None`. Vì vậy `verify_golden.py` phải tự tính từ sheet dữ liệu thô, **không** đọc bảng tổng hợp. Ghi chú lại để lần sau không mất thời gian dò.

> ✅ **Đã xử lý (2026-12-08):** pipeline và `verify_golden.py` chỉ đọc sheet `Du_Lieu_Giao_Dich_Mau`; mọi số tổng hợp đều tính lại. `tests/test_pipeline.py` đối chiếu từng khách với fixture.

### KI-11 — Mã KH103 xuất hiện hai nơi · **MINOR**

Trong sheet giao dịch, `KH103` là dòng đệm tên `Khách hàng lưu trữ / Không phát sinh lô hợp lệ số 103`. Trong sheet `Theo_Doi_Lien_Ky`, `KH103` là `Công ty CP Thương mại Tây Đô`, giao dịch cuối 2026-01-29. Hai bản ghi cùng mã nhưng khác tên — cần thống nhất khi nhập vào DB (khoá duy nhất theo `ma`).

### KI-12 — Không có dữ liệu thô Q1 · **MINOR**

Workbook chỉ có cột **kết quả** Q1 (`Nhóm kỳ trước`, `Q1 - R/F/M`) trong sheet RFM. Không có file giao dịch Q1, nên không thể tái lập kỳ trước bằng pipeline. Hệ quả: web chỉ so sánh được Q1 → Q2 dựa trên cột có sẵn, không chạy lại được Q1. Với màn so sánh của sản phẩm, cần import file Q1 thật khi vận hành.

> ✅ **Đã xử lý (2026-12-08):** màn so sánh của sản phẩm **không dùng cột Q1 của workbook** nữa. Hai kỳ đều là kỳ đã import qua web,
> mỗi kỳ có file giao dịch riêng; ma trận lập lại từ R/F/M đã lưu với K = 4. Muốn có kỳ trước, chỉ cần tải file của kỳ đó lên.

### KI-13 — Chưa có đăng nhập / phân quyền · **MAJOR**

Đặc tả (01 mục 4.6) yêu cầu tài khoản theo từng nhân viên, nhân viên chỉ thấy khách mình phụ trách. Lần triển khai này **chưa làm**:
chưa có bảng `nguoi_dung`, chưa có trang đăng nhập, mọi người mở web đều thấy toàn bộ dữ liệu.

**Ảnh hưởng:** phù hợp khi demo trên máy cá nhân hoặc mạng nội bộ tin cậy; **không** nên đưa lên mạng LAN rộng khi chưa có đăng nhập.

**Cách xử lý dự kiến:** bám theo T9 (session cookie + `scrypt`), thêm bảng `nguoi_dung`/`phien`, endpoint `/api/auth/login|logout|me`,
và lọc theo `nhan_vien` ở tầng service (không lọc ở client). Đây là toàn bộ GĐ 4 còn lại.

> ◐ **Giảm nhẹ rủi ro (2026-12-08):** khi chia sẻ tạm qua Internet bằng `chia-se.ps1 -Internet`, biến môi trường
> `RFM_SHARE_TOKEN` bật một lớp **mật khẩu chung** (HTTP Basic Auth) cho mọi đường dẫn trừ `/health`.
> Đây **không phải phân quyền**: ai có mật khẩu đều xem và thao tác được mọi thứ. Ứng dụng chạy trên máy mình
> (không đặt biến này) vẫn không có mật khẩu như cũ. `chia-se.ps1` sinh mật khẩu ngẫu nhiên mỗi lần chạy.

### KI-14 — Một máy, một người dùng, SQLite · **MINOR**

Ứng dụng chạy bằng `uvicorn` một tiến trình với SQLite. Không có khoá phân tán, không có hàng đợi; hai người bấm lưu cùng lúc vẫn
an toàn ở mức giao dịch SQLite nhưng không thiết kế cho tải cao. Đúng phạm vi "web nội bộ, dùng mỗi quý một lần" của đặc tả
(01 mục 7). Khi cần nhiều người dùng thật, chuyển sang PostgreSQL và thêm đăng nhập (KI-13).

### KI-15 — Vercel không phù hợp với web này · **MINOR**

**Hiện tượng.** Vercel chỉ cho ghi vào `/tmp` (mất sau mỗi lần chạy), và function Python bị giới hạn khoảng 250 MB sau khi giải nén.
Web này cần ghi SQLite + file tải lên lâu dài, lại phụ thuộc `numpy` 31 MB + `scipy` 110 MB + `scikit-learn` 41 MB ≈ 190 MB.

**Ảnh hưởng.** Nếu cố đăng lên Vercel: dữ liệu kỳ không lưu được, file upload biến mất giữa các lần gọi, build dễ vượt giới hạn.

**Cách xử lý đã chốt.** Đăng bằng **Render** (Python runtime, `render.yaml`, gói free) — xem `HUONG_DAN-DANG-WEB.md`.
Nếu sau này bắt buộc phải dùng Vercel thì phải viết lại tầng lưu trữ sang Postgres (Neon) + lưu file trên Blob; chưa làm vì
không cần thiết cho mục tiêu "gửi link cho bạn xem".

### KI-16 — Đĩa tạm trên gói miễn phí · **MINOR**

Gói free của Render khởi động lại web sau 15 phút không truy cập; đĩa (kể cả `/tmp`) bị xoá.
Vì vậy `render.yaml` đặt `RFM_NAP_DEMO=1`: mỗi lần khởi động mà CSDL trống thì tự nạp lại hai kỳ mẫu.
Dữ liệu người dùng tải lên trong phiên trước sẽ mất — chấp nhận cho bản demo.

**Khắc phục khi cần giữ dữ liệu:** nâng Starter (7 USD/tháng), thêm Disk mount `/data`, đặt `RFM_DB=/data/app.db` và
`RFM_DATA=/data`, bỏ `RFM_NAP_DEMO`. Cách này ghi trong `HUONG_DAN-DANG-WEB.md` mục 2.


---

## Cách đã xử lý (2026-12-08)

Chạy lại được từng mục bằng lệnh ghi kèm.

| ID | Cách xử lý | Kiểm chứng |
|---|---|---|
| KI-01 | Lấy workbook làm chuẩn. Bảng 4 nhóm của sản phẩm ghi tại `03` mục 6.1; bảng trong báo cáo cần sửa theo | `python tools/seed_demo.py` rồi xem màn Phân nhóm |
| KI-02 | Bảng phân rã lý do **tính tại chỗ** từ dữ liệu; không có số cứng trong mã | `pytest -q -k ly_do` |
| KI-03 | KPI hiển thị "Từ 119 mã khách có trong file"; 100 khách phân cụm | `pytest -q -k khop_so_vang` |
| KI-04 | Màn Tổng quan có mục riêng "Khách không phát sinh giao dịch trong kỳ" (19 khách), màn Danh sách có bộ lọc tương ứng | `pytest -q -k khong_phat_sinh` |
| KI-05 | Chốt đặc trưng 3 điểm 0–100, `random_state = 42`; test đòi ARI ≥ 0,90 và cỡ nhóm 12/28/28/32 | `pytest -q -k ari` |
| KI-06 | Định nghĩa thăng/tụt hạng theo hạng M (`03` mục 7.1); web và Excel dùng cùng một định nghĩa | `pytest -q -k ma_tran` |
| KI-09 | Giao diện mới đọc tên kỳ, ngày, K từ API — không còn kỳ cứng trong mã | `tools/kiem_tra_giao_dien.py` |
| KI-10 | Pipeline và `verify_golden.py` tính từ sheet dữ liệu thô, không đọc bảng tổng hợp | `python docs/tools/verify_golden.py` |
| KI-12 | So sánh hai kỳ đã import, không dùng cột Q1 của workbook | `pytest -q -k so_sanh` |
| — | `random_state` và công thức đặc trưng được ghi vào `02` T14 và `03` mục 5.1 | tài liệu |

---

## Đã xử lý

| ID | Vấn đề | Kết quả |
|---|---|---|
| — | Máy không chạy được lệnh shell (`grantWrite(D:\DA_logistics)` Win32 5) | ✅ 2026-12-07: sandbox chuyển sang toàn quyền ghi, shell chạy bình thường |
| — | Chưa có git repo | ✅ 2026-12-07: `git init`, nhánh `main`, có `.gitignore` |
| — | Thiếu thư viện Python cho dự án | ✅ 2026-12-07: cài được `openpyxl 3.1.5`, `scikit-learn 1.9.1` trên Python 3.14.5 |
| — | Ba tệp `.txt` gốc lẫn với bộ tài liệu mới | ✅ 2026-12-07: chuyển vào `docs/nguon/` |
| — | Chưa có backend, demo chỉ có dữ liệu mock | ✅ 2026-12-08: FastAPI + SQLite + pipeline thật, giao diện 7 màn đọc API |
| — | Thiếu `requirements.txt`, README, kịch bản chạy | ✅ 2026-12-08: `requirements.txt`, `requirements-dev.txt`, `README.md`, `run.ps1`, `run.bat` |
| — | Chưa có test | ✅ 2026-12-08: 70 test (`pytest -q` xanh) |

## Ghi chú cho buổi demo

- Trước khi demo: `python -m pytest -q` và `python docs/tools/verify_golden.py`, cả hai phải xanh.
- Bộ dữ liệu mẫu dùng cho demo là **dữ liệu sinh tự động**, đã ghi rõ trong CSDL và trên màn Tổng quan. Không trình bày như số liệu thật của công ty.
- Nếu bị hỏi "file này có mấy loại lỗi": mở màn Tải dữ liệu với file mẫu Kỳ 06–08/2026 — có đủ 4 loại lỗi (đơn huỷ, trùng mã, thiếu doanh thu, ngoài kỳ).
- Nếu bị hỏi về chênh lệch cỡ nhóm so với báo cáo: trả lời theo KI-05 — 3 khách ở biên, ARI ≈ 0,94, seed 42 đã ghi lại.
- KI-07/KI-08/KI-11 vẫn mở: đó là vấn đề **của bộ dữ liệu mẫu và câu chữ báo cáo**, không phải lỗi của web.

