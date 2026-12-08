# Giai đoạn 5 — Tải dữ liệu, so sánh, lịch sử (đã thực hiện)

> Phân rã từ yêu cầu chỉnh sửa bổ sung của người dùng (`01_SPEC.md` mục 4.4, 4.9, 4.10, 4.11).
> **Mục tiêu:** vận hành trọn quy trình từ dữ liệu thô đến so sánh giữa các kỳ mà không cần Excel thủ công.
> Chạy lại: `python -m pytest -q` (70 test) và `python tools/kiem_tra_giao_dien.py 8123`.

## 1. Menu và màn tải dữ liệu

- [x] Thêm mục "Quản lý dữ liệu / Tải dữ liệu" trên thanh menu — kiểm chứng: ảnh `tools/anh/tai-du-lieu.png`
- [x] Nhận `.xlsx`, `.xls`, `.csv`; chặn đuôi khác kèm thông báo tiếng Việt — kiểm chứng: ảnh `tai-du-lieu-loi.png`, `pytest -k thieu_cot`
- [x] Tải được file Excel mẫu chuẩn 10 cột, điền sẵn tên kỳ và khoảng ngày — kiểm chứng: `pytest -k tai_file_mau`
- [x] Khai báo tên kỳ, ngày bắt đầu, ngày kết thúc, ngày chốt RFM, số cụm K, ghi chú — kiểm chứng: form bước 1
- [x] Gợi ý chọn kỳ đã có (datalist) để chạy lại thành phiên bản mới — kiểm chứng: `web/app.js` `veFormTaiLieu`

## 2. Kiểm tra và xem trước

- [x] Báo số dòng thô, số dòng hợp lệ, số dòng bị loại theo từng lý do (kể cả trùng mã, thiếu số liệu) — kiểm chứng: ảnh `tai-du-lieu-kiem-tra.png`
- [x] Hiện vài dòng đã đọc và vài dòng bị loại để đối chiếu với file — kiểm chứng: ảnh `tai-du-lieu-kiem-tra.png`
- [x] Hiện phân nhóm dự kiến với K đã chọn (chạy thử, chưa lưu) — kiểm chứng: `pytest -k chua_luu`
- [x] Cảnh báo khi file đã từng được dùng, khi kỳ đã có phiên bản — kiểm chứng: `pytest -k kiem_tra_sau_khi_da_co_ky`
- [x] Không ghi gì vào CSDL cho tới khi người dùng xác nhận — kiểm chứng: `pytest -k chua_luu`

## 3. Xác nhận, lưu trữ, phiên bản

- [x] Xác nhận mới chạy RFM + K-Means và lưu kỳ — kiểm chứng: `pytest -k xac_nhan_luu_ky`
- [x] Lưu file gốc, tóm tắt làm sạch, chi tiết dòng bị loại, R/F/M từng khách, bảng nhóm, K, chỉ số tổng hợp, kết quả quét K — kiểm chứng: `pytest -k xac_nhan_luu_ky`, `pytest -k file_goc`
- [x] Chạy lại cùng tên kỳ tạo phiên bản v2, v3… — không ghi đè — kiểm chứng: `pytest -k chay_lai_cung_ky`
- [x] Có lựa chọn "thay thế phiên bản mới nhất", chỉ khi người dùng chọn rõ — kiểm chứng: `pytest -k thay_the`
- [x] Xoá kỳ không ảnh hưởng kỳ khác; xoá luôn file gốc — kiểm chứng: `pytest -k xoa_ky`
- [x] Màn Lưu trữ & lịch sử: bảng kỳ/phiên bản, thời điểm, file nguồn, tải Excel, tải file gốc, xoá — kiểm chứng: ảnh `luu-tru.png`

## 4. So sánh hai kỳ

- [x] Chọn kỳ hiện tại và kỳ muốn so sánh (không mặc định lấy lần gần nhất) — kiểm chứng: `pytest -k so_sanh_hai_ky_tu_chon`
- [x] Bảng RFM bình quân hai kỳ kèm mức tăng/giảm và hướng chuyển biến — kiểm chứng: `pytest -k trung_binh_rfm`
- [x] Bảng tổng hợp từng kỳ (khách, lô, doanh thu, R/F/M bình quân) — kiểm chứng: `pytest -k so_sanh_hai_ky_tu_chon`
- [x] Ma trận dịch chuyển 4×4, luôn lập lại với K=4 cho cả hai kỳ — kiểm chứng: `pytest -k ma_tran`, `pytest -k canh_bao_khi_mot_ky_dung_k_khac_4`
- [x] Chỉ đối chiếu khách có mã ở cả hai kỳ; khách một kỳ ghi riêng — kiểm chứng: `pytest -k chi_doi_chieu`
- [x] Danh sách khách đổi nhóm kèm R/F/M hai kỳ và nhân viên phụ trách — kiểm chứng: `pytest -k danh_sach_doi_nhom`
- [x] Xuất Excel kết quả so sánh — kiểm chứng: `pytest -k xuat_excel_so_sanh`

## Ghi chú

- Hai kỳ demo được sinh bằng `tools/seed_demo.py`, ghi rõ là dữ liệu mẫu trong CSDL; không trình bày như số liệu thật.
- Số liệu trong ảnh chụp là của dữ liệu demo nên không dùng làm số vàng; số vàng vẫn nằm ở `docs/fixtures/golden.json`.
