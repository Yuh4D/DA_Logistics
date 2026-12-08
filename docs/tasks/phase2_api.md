# Giai đoạn 2 — API và lưu kỳ (đã thực hiện)

> Bản ghi việc đã làm của GĐ 2, đối chiếu `04_ROADMAP.md` mục 3.
> Chạy lại: `python -m pytest tests/test_api.py` → 23 passed.

## 1. Cơ sở dữ liệu — `app/db.py`

- [x] Schema SQLite theo `03_DATA_CONTRACT.md` mục 8: `ky`, `nhom`, `rfm`, `khong_phat_sinh`, `dong_loai` — kiểm chứng: `app/db.py`
- [x] `ky` có `phien_ban` + `UNIQUE (ten, phien_ban)` để không ghi đè; `ON DELETE CASCADE` cho bảng con — kiểm chứng: `pytest -k thay_the`
- [x] Lưu `lam_sach_json` và `k_scan_json` để đọc lại không phải tính lại — kiểm chứng: `pytest -k xac_nhan_luu_ky`
- [x] Lưu file gốc vào `data/uploads/` và tải lại được — kiểm chứng: `pytest -k file_goc`

## 2. Tải dữ liệu hai bước — `app/api/tai_lieu.py`

- [x] `POST /api/tai-lieu/kiem-tra`: đọc, làm sạch, chạy thử, trả `token`; **chưa lưu** — kiểm chứng: `pytest -k chua_luu`
- [x] `POST /api/tai-lieu/xac-nhan`: chạy lại từ file tạm rồi lưu kỳ; xoá file tạm sau khi lưu — kiểm chứng: `pytest -k xac_nhan_luu_ky`
- [x] Chế độ `phien_ban_moi` / `thay_the`; không ghi đè khi thiếu xác nhận — kiểm chứng: `pytest -k phien_ban`, `pytest -k thay_the`
- [x] `GET /api/mau-tai-lieu.xlsx` sinh file mẫu 10 cột, điền sẵn kỳ và ngày — kiểm chứng: `pytest -k tai_file_mau`
- [x] File tạm quá 24 giờ tự xoá; file > 25 MB bị chặn — kiểm chứng: `app/api/tai_lieu.py` (`_don_file_tam`, `GIOI_HAN_DUNG_LUONG`)

## 3. Đọc kết quả — `app/api/ky.py`

- [x] `GET /api/ky` danh sách kỳ/phiên bản, mới nhất trước — kiểm chứng: `pytest -k chay_lai_cung_ky`
- [x] `GET /api/ky/{id}` + `DELETE /api/ky/{id}` (xoá cả file gốc) — kiểm chứng: `pytest -k xoa_ky`
- [x] `GET /api/ky/{id}/tong-quan`: chỉ tiêu, bảng nhóm, khoảng R/F/M, khách không phát sinh — kiểm chứng: `pytest -k xac_nhan_luu_ky`
- [x] `GET /api/ky/{id}/khach-hang`: lọc nhóm (kể cả `khong_phat_sinh`), tìm kiếm, phân trang, sắp xếp — kiểm chứng: `pytest -k danh_sach_khach_hang`
- [x] `GET /api/ky/{id}/quyet-dinh-k`: WCSS/Silhouette K=2..6 — kiểm chứng: `pytest -k quyet_dinh_k`
- [x] `GET /api/ky/{id}/so-sanh?voi=`: hai kỳ tự chọn, ma trận 4×4, danh sách đổi nhóm — kiểm chứng: `pytest tests/test_api.py -k so_sanh`
- [x] `GET /api/ky/{id}/export.xlsx` (5 sheet) và `/so-sanh/export.xlsx` (3 sheet) — kiểm chứng: `pytest -k xuat_excel`

## 4. Lỗi và thông báo

- [x] Mã lỗi theo `05_API_CONTRACT.md`, thông báo tiếng Việt, không trả stack trace — kiểm chứng: `pytest -k bao_loi`
- [x] Bắt cả lỗi nghiệp vụ (`LoiUngDung`) lẫn lỗi lưu trữ (`LoiLuuTru`) — kiểm chứng: `pytest -k khong_ton_tai`
- [x] Dịch lỗi tham số của Pydantic sang câu tiếng Việt ("Thiếu thông tin: ngày bắt đầu.") — kiểm chứng: `app/main.py` `_loi_tham_so`

## Ghi chú

- Dùng SQL thuần thay ORM (T6 đã chốt); mỗi request mở một kết nối riêng.
- Bước "kiểm tra" cũng chạy pipeline để hiển thị phân nhóm dự kiến, nhưng **không ghi gì** vào DB.
