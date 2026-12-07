# Bàn giao — Web phân khúc khách hàng RFM (U&I Logistics)

> ⚠️ **Tệp này là bàn giao của phiên cũ, đã được thay thế.** Trạng thái hiện tại nằm ở
> [`docs/00_INDEX.md`](docs/00_INDEX.md); các điểm còn treo ở [`docs/06_KNOWN_ISSUES.md`](docs/06_KNOWN_ISSUES.md).
> Hai điểm trong tệp này **không còn đúng**: kỳ báo cáo đã chốt là **Q2/2026** (mục 5), và ba tệp `.txt` đã chuyển vào `docs/nguon/`.

Tệp này tóm tắt toàn bộ bối cảnh của một phiên làm việc trước, để session mới trong workspace này tiếp tục mà không cần đọc lại lịch sử chat.

## 1. Mục tiêu

Web nội bộ cho Phòng Kinh doanh công ty CP Logistics U&I: nhân viên tải file Excel giao dịch lên, hệ thống làm sạch dữ liệu, tính RFM, phân nhóm bằng K-Means, hiển thị kết quả và so sánh giữa các quý. Đây là sản phẩm minh hoạ cho khoá luận:

> Phân tích thực trạng quản trị khách hàng và đề xuất mô hình phân khúc khách hàng theo RFM kết hợp K-Means.

Người dùng: nhân viên KD-DVKH, CR, Trưởng phòng Kinh doanh — không biết lập trình, mỗi quý dùng một lần.

## 2. Trạng thái hiện tại

| Hạng mục | Trạng thái |
|---|---|
| Bản mô tả yêu cầu | Có — `docs/ban-mo-ta.txt` |
| Báo cáo chương 3 (phương pháp) | Có — `docs/bao-cao-chuong-3.txt` |
| Câu trả lời chốt nghiệp vụ | Có — `docs/cau-tra-loi.txt` |
| Dữ liệu mẫu | Có — `data/du-lieu-mau-Q2-2026.xlsx` |
| Giao diện demo (tĩnh) | Có — `demo/index.html`, 5 màn, dữ liệu hardcode |
| Backend / tính toán thật | **Chưa có** — bước tiếp theo |

## 3. Quyết định đã chốt (theo `docs/cau-tra-loi.txt`)

1. **K mặc định = 4.** Nếu cho người dùng đổi K, nhãn nhóm phải gán **động** theo đặc trưng tâm cụm R/F/M sau khi chạy, không áp cứng 4 tên cũ.
2. **So sánh kỳ:** bảng/biểu đồ tổng quan dùng **điểm chuẩn hoá 0–100**; màn chi tiết từng khách hiển thị **số thô** (ngày / lô / đồng) để đối chiếu giao dịch.
3. **Ma trận dịch chuyển: 4 nhóm** (đồng bộ toàn Chương 3; bảng 3 nhóm trong báo cáo là bản minh hoạ sơ bộ, phải sửa).
4. **Khách không phát sinh lô trong kỳ:** loại khỏi bước chạy K-Means của kỳ đó, nhưng **vẫn giữ trong danh sách theo dõi** với nhãn "không phát sinh" và cảnh báo biến động.
5. **Đăng nhập:** tài khoản theo từng nhân viên / vai trò (nhân viên chỉ xem khách phụ trách, quản lý xem tổng thể). Không dùng một tài khoản chung.
6. **Xuất Excel** đủ các cột là ưu tiên; in/xuất PDF chỉ làm sau nếu còn thời gian.

## 4. Dữ liệu mẫu — `data/du-lieu-mau-Q2-2026.xlsx`

Workbook 5 sheet (có công thức và biểu đồ sẵn):

| Sheet | Nội dung |
|---|---|
| `Tong_Quan_Dashboard` | Chỉ tiêu tổng hợp, bảng 4 nhóm, so sánh kỳ, ma trận dịch chuyển |
| `Du_Lieu_Giao_Dich_Mau` | **441 dòng giao dịch thô** của 108 khách; 21 dòng bị loại khi làm sạch |
| `RFM_Phan_Nhom_Q2` | 100 khách: R/F/M thô, điểm 0–100, nhóm K=4, nhóm kỳ trước, biến động, cảnh báo |
| `Theo_Doi_Lien_Ky` | 3 khách KH101–KH103 không phát sinh lô trong kỳ, vẫn theo dõi |
| `Tham_Chieu_K3_K5_Xuat_DL` | Quy tắc đặt tên nhóm cho K=3/K=5 + quy định cột xuất Excel |

Cột của sheet giao dịch (10 cột, **nhiều hơn 6 cột trong bản mô tả** — lấy bộ này làm chuẩn import):

```
Mã khách hàng | Tên khách hàng | Nhân viên phụ trách | Kỳ báo cáo |
Mã vận đơn | Ngày hoàn thành | Nhóm dịch vụ | Doanh thu thuần (VNĐ) |
Trạng thái đơn | Ghi chú làm sạch dữ liệu
```

Số liệu chuẩn để kiểm tra: 441 dòng → 420 lô hợp lệ, 108 khách → 100 khách phân cụm, tổng doanh thu thuần ~31,94 tỷ VNĐ; 13 / 26 / 27 / 34 khách theo 4 nhóm.

## 5. Cần thống nhất ngay — kỳ báo cáo

- Bản mô tả và demo đang ghi **Q3/2026**, kỳ 01/09–30/11/2026, ngày phân tích 01/12/2026.
- Workbook dữ liệu lại là **Q2/2026**, dữ liệu tháng 4–6/2026, ngày chốt 2026-06-30.
- Bảng so sánh trong workbook là **Q1/2026 vs Q2/2026**; trong báo cáo cũng vậy.

Phải chọn một: đổi demo/nhãn sang Q2/2026 (khớp dữ liệu), hoặc sinh lại dữ liệu cho Q3/2026. Nếu không, màn so sánh sẽ lệch ngay khi mở.

## 6. Giao diện demo

`demo/index.html` — một tệp duy nhất, mở bằng trình duyệt, không cần mạng, không cần cài đặt. Năm màn: Tổng quan kỳ · Phân nhóm · Danh sách khách · Chọn K · So sánh kỳ. `Ctrl+P` in ra được cả 5 màn.

Số liệu trong demo là **mock**, lấy từ bản mô tả, chưa nối dữ liệu thật. Các nút Xuất Excel / Lưu phản hồi chỉ hiện thông báo.

## 7. Việc tiếp theo

**P0 — chốt trước khi code**
- Chốt kỳ Q2 hay Q3 (mục 5).
- Chốt stack: đề xuất FastAPI + scikit-learn + pandas/openpyxl + SQLite cho backend, React + Vite + TypeScript cho frontend. Chưa được xác nhận.
- Chốt deadline buổi demo và mức độ: chỉ giao diện, hay phải chạy ra đúng số.

**P1 — làm được ngay**
- Bộ test vàng từ workbook: 441 → 420 dòng, 100 khách, 31,94 tỷ, bảng 4 nhóm, KH101–103 nằm ngoài phân cụm.
- API đọc Excel, làm sạch, tính RFM, chạy K-Means, lưu kỳ.
- Thay dữ liệu mock trong demo bằng API.

**P2 — sau khi có dữ liệu thật**
- Đăng nhập theo vai trò, gắn phản hồi với nhân viên.
- Xuất Excel theo quy định ở sheet `Tham_Chieu_K3_K5_Xuat_DL`.
- So sánh đa kỳ, biểu đồ dịch chuyển.

## 8. Lưu ý khi làm trong workspace này

- Đây là dự án **độc lập** với repo Comink; không áp dụng quy tắc Clean Architecture của Comink.
- Không bịa số liệu: mọi con số hiển thị phải tính từ dữ liệu hoặc lấy từ workbook.
- Khi sửa UI, giữ đúng 5 màn hiện có trước khi thêm màn mới.
