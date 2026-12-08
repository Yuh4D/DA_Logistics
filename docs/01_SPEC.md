# 01 — Đặc tả dự án

> Tài liệu chuẩn về **làm cái gì**. Công nghệ ở `02`, dữ liệu ở `03`, thứ tự làm ở `04`.
> Nguồn gốc: `nguon/ban-mo-ta.txt`, `nguon/cau-tra-loi.txt`, `nguon/bao-cao-chuong-3.txt`.

## 1. Bối cảnh và vấn đề

Công ty CP Logistics U&I hiện đánh giá khách hàng bằng **điểm CRM do Sales tự chấm (thang 1–5)**, dựa trên nhận định chủ quan về mức độ hợp tác, tiềm năng và độ tin cậy. Cùng một khách hàng có thể nhận điểm khác nhau tuỳ người chấm, và điểm ít được cập nhật theo biến động giao dịch thực tế.

Trong khi đó, dữ liệu vận đơn thật (số lô, ngày hoàn thành, doanh thu thuần) **chưa được khai thác để phân loại khách hàng**. Hệ quả:

- Không phân biệt được khách hàng quan trọng thật sự với khách hàng chỉ đông về số lượng.
- Không phát hiện sớm khách hàng đang giảm hoạt động.
- Kế hoạch chăm sóc (quy trình QT05/KD) áp dụng tương đối đồng đều, chưa phân hoá theo giá trị và tình trạng từng nhóm.
- Không đo được khách hàng đã dịch chuyển nhóm giữa các quý, nên không biết hoạt động chăm sóc có hiệu quả hay không.

## 2. Mục tiêu

Xây dựng **web nội bộ** cho Phòng Kinh doanh: nhân viên tải file Excel giao dịch lên, hệ thống làm sạch dữ liệu, tính RFM, phân nhóm bằng K-Means, hiển thị kết quả và so sánh giữa các quý.

Ba kết quả phải đạt:

1. **Phân nhóm khách quan, tái lập được** — mọi con số tính từ dữ liệu, không nhập tay, không minh hoạ.
2. **Theo dõi được dịch chuyển giữa các quý** — mỗi quý lưu thành một kỳ riêng, không ghi đè kỳ cũ.
3. **Dùng được bởi người không biết lập trình** — tải file, bấm nút, đọc kết quả, xuất Excel.

## 3. Người dùng và vai trò

| Vai trò | Việc họ làm trên web | Phạm vi dữ liệu được thấy |
|---|---|---|
| Nhân viên KD-DVKH / CR | Xem nhóm khách phụ trách, ghi phản hồi sau khi liên hệ | Khách hàng mình phụ trách |
| Trưởng phòng Kinh doanh | Xem toàn bộ, so sánh kỳ, xuất Excel | Toàn bộ khách hàng |

Đặc điểm chung: **không biết lập trình**, dùng **mỗi quý một lần** khi rà soát khách hàng. Vì vậy giao diện phải tự giải thích, không dùng thuật ngữ kỹ thuật, và mọi thao tác phải xong trong vài cú bấm.

## 4. Phạm vi

Quy ước: **[CB]** mức cơ bản — bắt buộc để bảo vệ; **[NC]** mức nâng cao — làm sau nếu còn thời gian.

### 4.1. Tải và làm sạch dữ liệu — [CB]

- Tải lên một file Excel giao dịch trong quý.
- Tự làm sạch theo bộ quy tắc ở `03_DATA_CONTRACT.md` mục 3.
- Hiện bảng thống kê số dòng bị loại **theo từng lý do** để người dùng đối chiếu.
- Chặn file sai cấu trúc kèm thông báo tiếng Việt chỉ rõ thiếu cột nào.

### 4.2. Tính RFM và phân nhóm — [CB]

- Gộp giao dịch theo khách, tính R / F / M theo ngày phân tích của kỳ.
- Chuẩn hoá và chạy K-Means, mặc định K = 4.
- Quét thử K = 2..6, hiện bảng WCSS + Silhouette và hai biểu đồ Elbow / Silhouette.
- Cho người dùng đổi K; **nhãn nhóm gán động** theo đặc trưng tâm cụm sau khi chạy, không áp cứng 4 tên cũ.
- Hiện bảng đặc điểm từng nhóm: số khách, R/F/M trung bình, tỷ trọng doanh thu.

### 4.3. Danh sách khách hàng — [CB]

- Bảng khách hàng kèm R, F, M thô (ngày / lô / đồng) và nhãn nhóm.
- Lọc theo nhóm, tìm theo mã hoặc tên, phân trang.
- Xuất Excel đủ cột.
- Gợi ý chăm sóc cho từng nhóm: **do nhóm báo cáo viết, không phải web tự sinh**.

### 4.4. So sánh giữa các kỳ — [CB]

- **Người dùng tự chọn cả hai kỳ** (kỳ hiện tại và kỳ muốn so sánh), không mặc định lấy lần phân tích gần nhất.
- Bảng so sánh R/F/M trung bình giữa hai kỳ, **kèm mức tăng/giảm** và hướng chuyển biến.
- Hai kỳ **luôn được lập lại phân nhóm với cùng K = 4** trước khi dựng ma trận, kể cả khi một kỳ đã phân tích với K khác.
- **Chỉ đối chiếu những khách có mã xuất hiện ở cả hai kỳ**; khách chỉ có ở một kỳ ghi thành hàng/cột riêng ngoài ma trận.
- **Ma trận dịch chuyển 4 nhóm**: hàng là nhóm kỳ trước, cột là nhóm kỳ này.
- Danh sách khách đổi nhóm, kèm nhóm hai kỳ, chỉ số thô R/F/M hai kỳ và nhân viên phụ trách.
- Xuất Excel kết quả so sánh.

### 4.9. Tải dữ liệu có xem trước — [CB]

- Mục **"Quản lý dữ liệu / Tải dữ liệu"** trên thanh menu.
- Nhận `.xlsx`, `.xls`, `.csv`; tải được **file Excel mẫu** đúng 10 cột để người dùng nhập liệu.
- Khai báo khi tải: **tên kỳ, ngày bắt đầu, ngày kết thúc, ngày chốt RFM, số cụm K**.
- Kiểm tra cấu trúc file, tên cột, định dạng ngày và số **trước khi xử lý**; báo lỗi tiếng Việt chỉ rõ thiếu cột nào / sai ở đâu.
- Báo cáo **số dòng hợp lệ, số dòng bị loại theo từng lý do, số dòng trùng mã, số dòng thiếu dữ liệu**, số khách không phát sinh.
- **Hiển thị kết quả làm sạch trước khi xác nhận** (kèm vài dòng mẫu đã đọc và vài dòng bị loại).
- Người dùng bấm **xác nhận** thì hệ thống mới chạy RFM + K-Means và lưu kết quả.

### 4.10. Lưu trữ theo kỳ, phiên bản và lịch sử — [CB]

- Lưu đủ: **file dữ liệu gốc**, kết quả làm sạch (kèm chi tiết dòng bị loại), chỉ số R/F/M từng khách, kết quả phân nhóm, số cụm K, các chỉ số tổng hợp và RFM bình quân.
- Xem lại, tải xuống (Excel + file gốc) và **dùng lại kết quả đã lưu để so sánh** với kỳ khác.
- **Không ghi đè kết quả cũ khi chạy lại một kỳ**: mỗi lần chạy là một **phiên bản** (v1, v2…), hoặc người dùng chủ động chọn thay thế phiên bản mới nhất.
- Có màn **lịch sử các lần phân tích** liệt kê mọi kỳ/phiên bản kèm thời điểm, file nguồn, số khách, doanh thu.
- Dữ liệu các kỳ **độc lập**: xoá kỳ này không ảnh hưởng kỳ khác.

### 4.11. Phạm vi giao diện

Bảy màn: Tổng quan kỳ · Phân nhóm khách hàng · Danh sách khách hàng · Chọn số cụm K · So sánh giữa các kỳ · Quản lý dữ liệu / Tải dữ liệu · Lưu trữ &amp; lịch sử.
`demo/index.html` (5 màn, dữ liệu mock) giữ làm bản mẫu thiết kế ban đầu, **không** dùng để vận hành.

### 4.5. Khách không phát sinh giao dịch trong kỳ — [CB]

- Loại khỏi bước chạy K-Means của kỳ đó (thiếu dữ liệu để tính R/F/M chuẩn xác).
- **Vẫn giữ trong danh sách theo dõi** với nhãn "không phát sinh" và cảnh báo biến động.

### 4.6. Đăng nhập và phân quyền — [CB]

- Tài khoản theo **từng nhân viên / vai trò**, không dùng một tài khoản chung.
- Nhân viên chỉ thấy khách mình phụ trách; quản lý thấy tổng thể.

### 4.7. Phản hồi chăm sóc — [NC]

- Ô ghi phản hồi sau khi nhân viên liên hệ khách, gắn với khách và nhân viên.

### 4.8. Xuất báo cáo — [CB] Excel / [NC] PDF

- Xuất Excel đủ cột là ưu tiên, theo quy định cột ở `nguon/ban-mo-ta.txt` và sheet `Tham_Chieu_K3_K5_Xuat_DL` của workbook.
- In / xuất PDF chỉ làm thêm nếu còn thời gian (phục vụ in báo cáo tổng hợp cho buổi họp rà soát).

## 5. Quyết định nghiệp vụ đã chốt

Trích từ `nguon/cau-tra-loi.txt`, không bàn lại:

| # | Quyết định |
|---|---|
| 1 | **K mặc định = 4.** Nếu người dùng đổi K thì nhãn nhóm gán **động** theo đặc trưng tâm cụm R/F/M, không áp cứng 4 tên cũ. |
| 2 | **So sánh kỳ:** tổng quan dùng **điểm 0–100**, chi tiết từng khách dùng **số thô**. |
| 3 | **Ma trận dịch chuyển dùng 4 nhóm**, đồng bộ toàn bộ Chương 3. Bảng 3 nhóm trong báo cáo là bản minh hoạ sơ bộ, phải sửa. |
| 4 | **Khách không phát sinh lô trong kỳ:** loại khỏi K-Means, nhưng vẫn theo dõi với nhãn "không phát sinh". |
| 5 | **Đăng nhập theo từng nhân viên / vai trò**, không dùng tài khoản chung. |
| 6 | **Xuất Excel đủ cột là ưu tiên**; in/PDF làm sau nếu còn thời gian. |

## 6. Tiêu chí hoàn thành

Mức đánh giá dùng cho buổi bảo vệ:

| Mức | Điều kiện |
|---|---|
| **Tối thiểu để bảo vệ** | Tải được file Excel mẫu → ra đúng 420 lô, 100 khách, 31,94 tỷ; ra bảng 4 nhóm; xem được danh sách khách và xuất Excel; so sánh được hai kỳ tự chọn với ma trận dịch chuyển 4 nhóm. |
| **Tốt** | Thêm đổi được K, có biểu đồ Elbow/Silhouette, có ghi chú/gợi ý chăm sóc theo nhóm, lưu kết quả theo kỳ có phiên bản. |
| **Xuất sắc** | Lưu được nhiều kỳ liên tiếp, so sánh 3 kỳ trở lên, xuất PDF báo cáo tổng hợp. |

### 6.1. Hợp đồng kiểm thử (đã chạy được)

Bổ sung sau yêu cầu chỉnh sửa của người dùng (mục 4.4, 4.9, 4.10):

| Kiểm tra | Cách chứng minh |
|---|---|
| File mẫu ra đúng 441 → 420 dòng, 100 khách, 31,94 tỷ | `pytest tests/test_pipeline.py` |
| R/F/M và điểm 0–100 từng khách khớp fixture | `pytest tests/test_pipeline.py` |
| K-Means 4 nhóm, tên nhóm gán động, chạy hai lần cùng kết quả | `pytest tests/test_pipeline.py` |
| So sánh: chỉ khách chung, ma trận 4×4 cộng đúng tổng, đúng hướng thăng/tụt | `pytest tests/test_compare.py` |
| Tải dữ liệu: chặn thiếu cột, sai kỳ, file rỗng; báo số dòng theo lý do | `pytest tests/test_cleaning.py` |
| Xem trước trước khi lưu; chưa xác nhận thì chưa có kỳ | `pytest tests/test_api.py -k kiem_tra_tra_ve` |
| Chạy lại cùng kỳ tạo v2, không ghi đè bản cũ | `pytest tests/test_api.py -k phien_ban` |
| Xuất Excel kỳ và xuất Excel so sánh mở được, đúng cấu trúc | `pytest tests/test_api.py -k xuat_excel` |
| Bảy màn hiển thị đúng, không lỗi console | `python tools/kiem_tra_giao_dien.py 8000` |

## 7. Ngoài phạm vi

- Kết nối trực tiếp CRM / ONP / WMS / TMS / phần mềm kế toán. Dữ liệu vào vẫn là file Excel do người dùng tải lên.
- Tự động gửi email / tin nhắn chăm sóc khách hàng.
- Dự báo doanh thu, học máy nâng cao ngoài K-Means.
- Triển khai Internet công khai, chịu tải nhiều người dùng đồng thời.
- App mobile.
- **Đăng nhập và phân quyền theo vai trò (4.6): chưa làm** — xem `06_KNOWN_ISSUES.md` KI-13.

## 8. Mâu thuẫn đã chốt

Bốn mâu thuẫn dưới đây đã được xử lý trong lần triển khai 2026-12-08 (chi tiết cách xử lý ở `06_KNOWN_ISSUES.md`):

| Mã | Mâu thuẫn | Cách chốt |
|---|---|---|
| KI-01 | Bảng 4 nhóm trong báo cáo (13/26/27/34) khác workbook (12/28/27/33) | Lấy workbook làm chuẩn; bảng sản phẩm ghi ở `03` mục 6.1 |
| KI-02 | Quy tắc làm sạch mô tả (9/4/3/5 dòng) khác dữ liệu thật (21 dòng) | Bảng phân rã tính tại chỗ; tổng 441 → 420 → 100 giữ nguyên |
| KI-03 | Số khách 108 trong bản mô tả khác dữ liệu (119 có dòng) | Web hiển thị 119 mã có trong file, 100 khách phân cụm |
| KI-04 | "5 khách bị loại" khác thực tế (19 khách có dòng bị loại) | Giữ file, hiển thị đầy đủ 19 khách "không phát sinh" |

Các mục còn mở (KI-07, KI-08, KI-11) là vấn đề của **bộ dữ liệu mẫu và câu chữ báo cáo**, không chặn việc vận hành web.
