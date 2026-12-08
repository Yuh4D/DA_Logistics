# 03 — Hợp đồng dữ liệu

> Tài liệu chuẩn về **dữ liệu vào, công thức tính, dữ liệu lưu**.
> Mọi con số ở đây lấy từ `docs/fixtures/golden.json`, sinh trực tiếp từ `data/du-lieu-mau-Q2-2026.xlsx`.
> Kỳ báo cáo: **Q2/2026** · Ngày phân tích: **2026-06-30**.

## 1. File Excel đầu vào

### 1.1. Bố cục

File do người dùng tải lên là workbook `.xlsx`, một sheet dữ liệu giao dịch. Workbook mẫu dùng trong dự án có bố cục **không** phải bảng thuần:

| Vị trí | Nội dung |
|---|---|
| Dòng 1 | Tiêu đề lớn của bảng tính (văn bản, bỏ qua) |
| Dòng 2 | Ghi chú mô tả (văn bản, bỏ qua) |
| Dòng 3 | Trống |
| **Dòng 4** | **Dòng tiêu đề cột** (10 cột, xem 1.2) |
| Dòng 5 … 445 | 441 dòng giao dịch |
| Dòng 446 | Dòng `Tổng cộng` — **phải bỏ qua khi đọc** |

> Quy tắc đọc: tìm dòng tiêu đề bằng cách **dò dòng đầu tiên chứa đủ các cột bắt buộc**, không hard-code số dòng. File thật của người dùng có thể không có 3 dòng trang trí.

### 1.2. Mười cột (thứ tự không bắt buộc, tên cột thì bắt buộc)

| # | Tên cột | Kiểu | Bắt buộc | Ghi chú |
|---|---|---|---|---|
| 1 | Mã khách hàng | chuỗi | ✅ | Khoá gộp; dạng `KH001` |
| 2 | Tên khách hàng | chuỗi | ✅ | Dùng để hiển thị |
| 3 | Nhân viên phụ trách | chuỗi | ✅ | Dùng để phân quyền "nhân viên chỉ xem khách mình" |
| 4 | Kỳ báo cáo | chuỗi | ✅ | Dạng `Q2/2026`; dùng để kiểm tra file đúng kỳ |
| 5 | Mã vận đơn | chuỗi | ✅ | Khoá chống trùng; dạng `UIL2600001` |
| 6 | Ngày hoàn thành | ngày | ✅ | Chấp nhận `yyyy-mm-dd` và `dd/mm/yyyy` |
| 7 | Nhóm dịch vụ | chuỗi | ✅ | Một trong 6 nhóm dịch vụ (4 giá trị đang xuất hiện + 2 khác) |
| 8 | Doanh thu thuần (VNĐ) | số nguyên | ✅ | Đơn vị **đồng**, chưa VAT. Không nhận âm hoặc 0 |
| 9 | Trạng thái đơn | chuỗi | ✅ | `Hoàn tất` là giá trị hợp lệ duy nhất |
| 10 | Ghi chú làm sạch dữ liệu | chuỗi | ➖ | File mẫu có; file thật có thể không có. Chỉ để giải thích |

> **Khác biệt so với bản mô tả:** `nguon/ban-mo-ta.txt` ghi 6 cột. Bộ 10 cột ở trên là **chuẩn import** vì đó là bộ workbook thực tế đang có, và 4 cột thêm (tên, nhân viên, kỳ, ghi chú) đều cần cho màn danh sách và phân quyền.

## 2. Quy tắc làm sạch

### 2.1. Sáu quy tắc hợp đồng

Áp lần lượt, theo thứ tự; mỗi dòng thô chỉ tính ở lý do đầu tiên khớp:

| # | Quy tắc | Điều kiện loại |
|---|---|---|
| 0 | Sai kỳ báo cáo | `Kỳ báo cáo` không rỗng và khác kỳ đang chọn (so sau khi chuẩn hoá: `Quý 3/2026`, `Q3-2026`, `Q3/2026` là một) |
| 1 | Đơn chưa hoàn tất | `Trạng thái đơn` ≠ `Hoàn tất` (ví dụ `Đã hủy`, `Nháp`, `Đang xử lý`) |
| 2 | Ngoài khoảng thời gian của kỳ | `Ngày hoàn thành` nằm ngoài `[ngày bắt đầu, ngày kết thúc]` của kỳ |
| 3 | Trùng mã vận đơn | `Mã vận đơn` đã xuất hiện ở dòng **đã được giữ** trước đó |
| 4 | Thiếu hoặc sai số liệu | Thiếu `Mã khách hàng`, `Ngày hoàn thành` rỗng/không đọc được, hoặc `Doanh thu thuần` không phải số dương |
| 5 | Mã khách nội bộ / thử nghiệm | Mã khách thuộc danh sách cấu hình (`RFM_MA_NOI_BO`, mặc định rỗng) |

> Quy tắc 1, 3, 4, 5 là **bốn quy tắc gốc** của hợp đồng và giữ nguyên thứ tự tương đối.
> Quy tắc 0 và 2 được bổ sung khi triển khai luồng chọn kỳ: người dùng khai báo kỳ và khoảng thời gian,
> nên file lẫn dòng của kỳ khác hoặc ngoài khoảng phải bị loại và báo rõ số lượng.
> Nếu **không dòng nào** trong file khớp kỳ đang chọn → chặn hẳn bằng lỗi `FILE_SAI_KY` (không lưu kỳ rỗng).

Sau đó: khách không còn dòng hợp lệ nào → **loại khỏi bước phân cụm**, nhưng **giữ lại với nhãn "không phát sinh"** theo quyết định nghiệp vụ số 4.

### 2.2. Kết quả trên dữ liệu mẫu

| Chỉ tiêu | Giá trị |
|---|---|
| Tổng dòng thô (bỏ dòng `Tổng cộng`) | **441** |
| Dòng hợp lệ | **420** |
| Dòng bị loại | **21** |
| Khách hàng đưa vào phân cụm | **100** |

Phân rã 21 dòng bị loại **theo đúng dữ liệu mẫu** (cột `Ghi chú làm sạch dữ liệu`):

| Lý do ghi trong file | Số dòng |
|---|---|
| `Hợp lệ` | 420 |
| `Không phát sinh lô hợp lệ trong kỳ` | 19 |
| `Loại khi làm sạch (Đơn hủy)` | 1 |
| `Loại khi làm sạch (Chưa hoàn tất)` | 1 |

> ⚠️ **Cần chốt — xem `06_KNOWN_ISSUES.md` KI-02.** Báo cáo Chương 3 ghi 21 dòng bị loại chia thành *9 đơn huỷ + 4 trùng mã + 3 thiếu ngày/doanh thu + 5 mã nội bộ*. Dữ liệu mẫu **không** chứa trùng mã vận đơn, không chứa mã nội bộ, và có 19 dòng thuộc diện "khách không phát sinh". Vì vậy con số 9/4/3/5 **không tái lập được từ file mẫu**.
> Tổng (441 → 420 → 100 khách) thì **khớp** và là số vàng. Chỉ bảng phân rã lý do là lệch.

### 2.3. Khách hàng không phân cụm

| Nhóm | Số khách | Danh sách | Có dòng trong file? |
|---|---|---|---|
| Không có dòng nào trong kỳ | 2 | `KH101`, `KH102` | Không |
| Có dòng nhưng đều bị loại | 19 | `KH103` … `KH121` | Có, doanh thu 0, trạng thái `Đã hủy` |
| **Tổng** | **21** | | |

Sheet `Theo_Doi_Lien_Ky` chỉ liệt kê **3 khách** (`KH101`, `KH102`, `KH103`) kèm số ngày chưa phát sinh 163 / 145 / 152. 18 khách còn lại chỉ là dòng đệm trong sheet giao dịch.

> ⚠️ **Cần chốt — KI-04.** Bản mô tả ghi "5 khách bị loại"; thực tế là 21 khách không phân cụm và 3 khách được theo dõi. Cần chốt web hiển thị con số nào.

## 3. Gộp theo khách và tính RFM

Với mỗi khách còn dòng hợp lệ:

| Chỉ số | Công thức | Ví dụ KH001 |
|---|---|---|
| **R** (Recency) | `ngày phân tích − ngày hoàn thành gần nhất`, đơn vị **ngày** | 30/06 − 25/06 = **5** |
| **F** (Frequency) | số lô hàng hợp lệ trong kỳ | **7** |
| **M** (Monetary) | tổng `Doanh thu thuần` trong kỳ, đơn vị **đồng** | **1.150.700.000** |

Tổng hợp toàn kỳ (100 khách, 420 lô):

| Chỉ tiêu | Giá trị |
|---|---|
| Tổng doanh thu thuần | **31.940.000.000 đ** (31,94 tỷ) |
| R trung bình | 38,15 ngày |
| F trung bình | 4,20 lô |
| M trung bình | 319.400.000 đ |
| Khoảng R | 4 – 83 ngày |
| Khoảng F | 1 – 8 lô |
| Khoảng M | 90.600.000 – 1.150.700.000 đ |

## 4. Điểm chuẩn hoá 0–100

Đã **kiểm chứng ngược** trên 100 khách: công thức dưới đây tái lập đúng cột điểm trong workbook, lệch tối đa 0,07 điểm (do làm tròn).

```
maxR, minR  = 83, 4            (theo dữ liệu kỳ)
maxF, minF  = 8, 1
maxLn, minLn = ln(max M), ln(min M)

điểm_R = (maxR − R) / (maxR − minR) × 100      ← R nhỏ = tốt = điểm cao
điểm_F = (F − minF) / (maxF − minF) × 100      ← F lớn = tốt = điểm cao
điểm_M = (ln M − minLn) / (maxLn − minLn) × 100 ← M lớn = tốt = điểm cao

điểm_RFM = 0,30 × điểm_R + 0,35 × điểm_F + 0,35 × điểm_M
```

Lưu ý ba điểm dễ sai:

1. **R dùng phép nghịch** (max trừ đi), F và M dùng phép thuận. Cả ba đều theo hướng "điểm cao = khách tốt".
2. **M lấy logarit tự nhiên trước khi chuẩn hoá**, không phải M thô. Nếu dùng M thô thì điểm sẽ dồn về 0 cho gần hết khách.
3. **Min/max tính trong chính kỳ đang xét**, không dùng hằng số cố định. Vì vậy điểm giữa hai kỳ chỉ so sánh được về xu hướng, không so sánh tuyệt đối.

Kiểm chứng mẫu:

| Khách | R | F | M | điểm_R | điểm_F | điểm_M | điểm_RFM |
|---|---|---|---|---|---|---|---|
| KH001 | 5 | 7 | 1.150.700.000 | 98,7 | 85,7 | 100,0 | **94,6** |
| KH002 | 8 | 6 | 1.100.700.000 | 94,9 | 71,4 | 98,3 | **87,9** |
| KH003 | 4 | 8 | 970.700.000 | 100,0 | 100,0 | 93,3 | **97,7** |

## 5. Phân cụm K-Means

### 5.1. Tham số

| Tham số | Giá trị | Trạng thái |
|---|---|---|
| Thuật toán | `sklearn.cluster.KMeans` | Đã chốt (chương 3) |
| Khởi tạo | `init="k-means++"` | Đã chốt |
| Số lần khởi tạo | `n_init=10` | Đã chốt |
| K mặc định | 4 | Đã chốt |
| K cho phép thử | 2 – 6 | Đã chốt |
| `random_state` | **42** | Đã chốt (KI-05) |
| Đặc trưng đưa vào | **3 điểm 0–100** (`diem_r`, `diem_f`, `diem_m`) | Đã chốt (KI-05) |
| Chuẩn hoá | `StandardScaler` (z-score) | Đã chốt |

### 5.2. Phương án đã chọn và kết quả thực tế

Chốt **phương án B — 3 điểm 0–100 + z-score, `random_state = 42`**, vì đây là biến thể duy nhất
khớp cỡ nhóm của workbook ở mức gần đúng và cũng là đầu vào đã kiểm chứng ở mục 4.

Kết quả sản phẩm trên workbook mẫu (K = 4):

| | Phương án A — theo Chương 3 | **Phương án B — theo workbook (đang dùng)** |
|---|---|---|
| Đặc trưng | R thô, `ln(1+F)`, `ln(M)` | **3 điểm 0–100** |
| Chuẩn hoá | Z-score | **Z-score** |
| Cỡ nhóm (K = 4) | 12 / 28 / 28 / 32 | **12 / 28 / 28 / 32** |
| Khớp phân vùng workbook | ARI ≈ 0,91 | **ARI ≈ 0,94** |
| Cỡ nhóm của workbook | 12 / 28 / 27 / 33 | 12 / 28 / 27 / 33 |

Kết luận: với seed 42, sản phẩm cho **12 / 28 / 28 / 32**, lệch 3 khách ở biên so với workbook
(ARI ≈ 0,94). Không seed nào trong khoảng 0–1000 tái lập 100% phân vùng workbook — nghĩa là workbook
được sinh bằng một cấu hình chưa được ghi lại. Vì vậy:

- **Cỡ nhóm chính xác không phải số vàng.** Test chỉ đòi: đúng 4 nhóm, tổng 100 khách, cỡ nhóm cố định
  theo seed (12/28/28/32) để phát hiện lệch, và **ARI ≥ 0,90** so với nhãn trong fixture.
- Số vàng còn lại (441 → 420 dòng, 100 khách, 31,94 tỷ, R/F/M từng khách) thì **khớp tuyệt đối**.
- Nếu cần báo cáo khớp đúng 12/28/27/33, phải sinh lại cột nhóm trong workbook theo kết quả của sản phẩm
  (đề xuất đã ghi ở KI-01).

### 5.3. Đặt tên nhóm động

K-Means chỉ trả về số cụm, không trả tên. Quy tắc đặt tên **cố định**:

1. Tính M trung bình của từng cụm.
2. Sắp các cụm theo M trung bình **giảm dần**.
3. Gán tên theo thứ tự:

| Hạng theo M | K=4 | K=3 | K=5 |
|---|---|---|---|
| 1 | Khách hàng chiến lược | Nhóm giá trị & tần suất cao | Khách hàng chiến lược chủ lực |
| 2 | Khách hàng trung thành tiềm năng | Nhóm tăng trưởng & phổ thông | Khách hàng trung thành / Bán chéo |
| 3 | Khách hàng có nguy cơ rời bỏ | Nhóm ngủ đông / Nguy cơ rời bỏ | Nhóm tăng trưởng |
| 4 | Khách hàng ít hoạt động | — | Nhóm ngủ đông |
| 5 | — | — | Nhóm rời bỏ / Mất |

Với K khác 3/4/5, dùng nhãn trung tính `Nhóm 1` … `Nhóm K` kèm mô tả R/F/M trung bình, **không** ép về bộ tên cố định.

## 6. Bốn nhóm mặc định (K = 4)

Số liệu **theo workbook** — nguồn chuẩn hiện tại:

| Nhóm | Số KH | R TB (ngày) | F TB (lô) | M TB (đồng) | Doanh thu (tỷ) | Tỷ trọng DT |
|---|---|---|---|---|---|---|
| Khách hàng trung thành tiềm năng | 28 | 21,29 | 5,86 | 399.985.714 | 11,20 | 35,06 % |
| Khách hàng chiến lược | 12 | 9,50 | 6,00 | 900.700.000 | 10,81 | 33,84 % |
| Khách hàng có nguy cơ rời bỏ | 27 | 66,48 | 3,78 | 217.303.704 | 5,87 | 18,37 % |
| Khách hàng ít hoạt động | 33 | 39,70 | 2,48 | 123.175.758 | 4,06 | 12,73 % |
| **Tổng** | **100** | **38,15** | **4,20** | **319.400.000** | **31,94** | **100 %** |

### 6.1. Số liệu sản phẩm tính ra (seed 42)

Đây là con số **web hiển thị** khi nạp workbook mẫu với kỳ 01/04–30/06/2026, ngày chốt 30/06/2026:

| Nhóm | Số KH | R TB (ngày) | F TB (lô) | M TB (đồng) | Tỷ trọng DT |
|---|---|---|---|---|---|
| Khách hàng chiến lược | 12 | 10,5 | 6,0 | 900,7 triệu | 33,84 % |
| Khách hàng trung thành tiềm năng | 28 | 22,3 | 5,9 | 400,0 triệu | 35,06 % |
| Khách hàng có nguy cơ rời bỏ | 28 | 67,6 | 3,8 | 213,5 triệu | 18,72 % |
| Khách hàng ít hoạt động | 32 | 39,8 | 2,5 | 123,6 triệu | 12,38 % |
| **Tổng** | **100** | **39,2** | **4,2** | **319,4 triệu** | **100 %** |

> Số tổng (100 khách, 420 lô, 31,94 tỷ) khớp tuyệt đối với workbook và fixture. Hai nhóm giữa lệch 1 khách
> so với workbook (28/32 thay vì 27/33) — xem 5.2 và KI-05. Bảng 6.1 được ghi lại bằng cách chạy
> `python tools/thu_pipeline.py` và đối chiếu `pytest`.
>
> Luồng phân nhóm khi so sánh hai kỳ: **luôn lập lại với K = 4** cho cả hai kỳ,
> để ma trận dịch chuyển cùng thang 4 nhóm (xem mục 7).

## 7. Ma trận dịch chuyển 4 nhóm

Hàng = nhóm kỳ trước, cột = nhóm kỳ này. Chỉ đối chiếu khách có mã ở **cả hai** kỳ.
Khách chỉ có ở một kỳ được ghi thành hàng/cột riêng ngoài ma trận 4×4.

Ma trận của workbook mẫu (Q1 → Q2/2026, dùng đối chiếu):

| Q1 ↓ / Q2 → | Chiến lược | Trung thành | Nguy cơ | Ít hoạt động | Tổng |
|---|---|---|---|---|---|
| Chiến lược | 4 | 8 | 11 | 0 | 23 |
| Trung thành tiềm năng | 20 | 4 | 16 | 3 | 43 |
| Nguy cơ rời bỏ | 0 | 0 | 0 | 5 | 5 |
| Ít hoạt động | 4 | 0 | 0 | 22 | 26 |
| *Không phát sinh (Q1)* | 0 | 0 | 0 | 3 | 3 |
| **Tổng** | **28** | **12** | **27** | **33** | **100** |

Cột "Biến động dịch chuyển" trong workbook ghi: Thăng hạng 13 · Giữ nguyên 50 · Tụt hạng 34 · Mới phát sinh trong kỳ 3.

### 7.1. Định nghĩa "thăng hạng / tụt hạng" (chốt KI-06)

Sản phẩm định nghĩa theo **thứ hạng M trung bình của nhóm**, đúng như đề xuất ở KI-06:

- Hạng 1 = nhóm có M trung bình cao nhất.
- **Thăng hạng**: hạng mới **nhỏ hơn** hạng cũ (nhóm mới có M trung bình cao hơn).
- **Tụt hạng**: hạng mới **lớn hơn** hạng cũ.
- **Giữ nguyên**: cùng hạng.
- **Mới phát sinh / không phát sinh**: khách chỉ có ở một kỳ — không tính vào ma trận.

Định nghĩa này khớp tuyệt đối với ma trận và là định nghĩa duy nhất được dùng trên web,
trong file Excel xuất ra và trong test. Con số 13/50/34 của workbook không tái lập được bằng định nghĩa này
(đếm theo ma trận: 24 khách đi lên), nên **không dùng** làm số vàng.

## 8. Schema SQLite (đã triển khai)

Khác bản đề xuất ban đầu: bảng `rfm` lưu cả tên khách và tên nhóm để đọc lại không cần nối bảng;
bảng `ky` có `phien_ban` để không ghi đè; thêm `dong_loai` và `khong_phat_sinh`.

```sql
-- Mỗi dòng là một phiên bản kết quả của một kỳ.
CREATE TABLE ky (
  id            INTEGER PRIMARY KEY AUTOINCREMENT,
  ten           TEXT NOT NULL,                -- 'Kỳ 09–11/2026', 'Q2/2026'
  phien_ban     INTEGER NOT NULL DEFAULT 1,   -- chạy lại cùng tên kỳ → v2, v3…
  ngay_bat_dau  TEXT NOT NULL,                -- ISO
  ngay_ket_thuc TEXT NOT NULL,
  ngay_phan_tich TEXT NOT NULL,
  k             INTEGER NOT NULL DEFAULT 4,
  so_khach, so_lo, tong_dong_tho, dong_hop_le, dong_bi_loai,
  so_khach_khong_phat_sinh, tong_doanh_thu, r_tb, f_tb, m_tb,
  file_nguon    TEXT,                         -- tên file người dùng nộp
  file_sha256   TEXT,                         -- phát hiện nộp lại cùng file
  file_luu      TEXT,                         -- tên file gốc trong data/uploads
  lam_sach_json TEXT,                         -- tóm tắt làm sạch (bị loại theo lý do)
  k_scan_json   TEXT,                         -- WCSS/Silhouette K=2..6
  ghi_chu       TEXT,
  tao_luc       TEXT NOT NULL,
  UNIQUE (ten, phien_ban)
);

CREATE TABLE nhom (        -- bảng nhóm của từng kỳ, tên gán động theo hạng M
  ky_id, so_thu_tu, ten, so_kh, r_tb, f_tb, m_tb, doanh_thu, ty_trong_dt
);

CREATE TABLE rfm (         -- chỉ số + nhóm + cảnh báo của từng khách trong từng kỳ
  ky_id, ma, ten, nhan_vien, ngay_gan_nhat, r, f, m,
  diem_r, diem_f, diem_m, diem_tong,
  nhom_thu_tu, nhom_ten, canh_bao,
  UNIQUE (ky_id, ma)
);

CREATE TABLE khong_phat_sinh (  -- khách có dòng nhưng không còn lô hợp lệ, vẫn theo dõi
  ky_id, ma, ten, nhan_vien, so_dong_tho, ly_do
);

CREATE TABLE dong_loai (        -- chi tiết từng dòng bị loại khi làm sạch
  ky_id, dong_so, ly_do, ma_khach, ma_van_don, chi_tiet
);
```

Xoá một kỳ sẽ xoá theo (ON DELETE CASCADE) cả nhóm, rfm, khách không phát sinh và dòng bị loại.
Bảng `nguoi_dung`, `phien`, `phan_hoi` của bản đề xuất **chưa tạo** vì chưa làm đăng nhập (KI-13).

## 9. Số vàng

Nguồn duy nhất: `docs/fixtures/golden.json`. Tệp đó chứa thêm 100 bản ghi khách hàng (R, F, M, nhóm) để test so từng dòng.

Bảng tóm tắt để đọc nhanh:

| Kiểm tra | Giá trị đúng |
|---|---|
| Tổng dòng thô (không tính dòng `Tổng cộng`) | 441 |
| Dòng hợp lệ | 420 |
| Số khách phân cụm | 100 |
| Tổng doanh thu thuần | 31.940.000.000 |
| Số nhóm | 4 |
| Cỡ nhóm trong workbook | 12 / 28 / 27 / 33 |
| Cỡ nhóm sản phẩm tính ra (seed 42) | 12 / 28 / 28 / 32 |
| Khách không phát sinh (theo dõi) | KH101, KH102, KH103 |

Kiểm chứng tự động: `python -m pytest -q` (70 test) — trong đó `tests/test_pipeline.py` đối chiếu
từng khách với fixture và ARI với nhãn workbook.

## 10. Cập nhật fixture

Fixture **không sửa bằng tay**. Khi cần đổi:

1. Sửa tài liệu này và/hoặc `02_TECH_DECISIONS.md` trước.
2. Chạy `python docs/tools/gen_golden.py` để sinh lại từ workbook.
3. Chạy `python docs/tools/verify_golden.py` — phải PASS.
4. Cập nhật các bảng số trong `01_SPEC.md` và `03` (tệp này) nếu có trích dẫn.
