# Giai đoạn 4 — Đăng nhập, phân quyền, xuất Excel

> Bản ghi việc đã làm của GĐ 4, đối chiếu `04_ROADMAP.md` mục 3.
> **Trạng thái:** ◐ xuất Excel xong; đăng nhập/phân quyền chưa làm (KI-13).

## 1. Đăng nhập và phân quyền — chưa làm

- [ ] Chốt cơ chế đăng nhập (T9: session cookie hay JWT)
- [ ] Bảng `nguoi_dung`, `phien`; mật khẩu băm `scrypt`
- [ ] `POST /api/auth/login`, `POST /api/auth/logout`, `GET /api/auth/me`
- [ ] Lọc dữ liệu theo vai trò ở tầng service: nhân viên chỉ thấy khách mình phụ trách
- [ ] Trang đăng nhập + chặn route khi chưa đăng nhập
- [ ] [NC] Ô ghi phản hồi chăm sóc, gắn với khách và nhân viên
- [ ] [NC] In / xuất PDF báo cáo tổng hợp

Lý do hoãn: yêu cầu chỉnh sửa của người dùng tập trung vào luồng tải dữ liệu – lưu trữ – so sánh.
Đăng nhập chỉ có ý nghĩa khi web chạy trong mạng nội bộ nhiều người, hiện chưa tới bước đó.
Ghi tại `06_KNOWN_ISSUES.md` KI-13 để không quên.

## 2. Xuất Excel — đã làm

- [x] Xuất kết quả một kỳ: `GET /api/ky/{id}/export.xlsx`, 5 sheet (`TONG_QUAN`, `RFM_CHI_TIET`, `LAM_SACH`, `CHON_K`, `KHONG_PHAT_SINH`) — kiểm chứng: `pytest -k xuat_excel_ket_qua_ky`
- [x] Đủ cột theo quy định: mã, tên, nhân viên, ngày GD gần nhất, R, F, M, ba điểm, điểm tổng, nhóm, hạng, cảnh báo — kiểm chứng: `app/services/export_excel.py`
- [x] File xuất mở được bằng openpyxl, đúng số dòng, đúng định dạng số — kiểm chứng: `pytest -k xuat_excel_ket_qua_ky`
- [x] Xuất kết quả so sánh hai kỳ: 3 sheet (`SO_SANH_RFM`, `MA_TRAN_DICH_CHUYEN`, `KHACH_DOI_NHOM`) — kiểm chứng: `pytest -k xuat_excel_so_sanh`
- [x] Xuất file Excel mẫu nhập liệu 10 cột + sheet hướng dẫn — kiểm chứng: `pytest -k tai_file_mau`
- [x] Tên file tải về giữ dấu tiếng Việt (`filename*=UTF-8''…`) — kiểm chứng: `app/api/ky.py` `_tra_file`

## 3. Việc còn lại

1. Đăng nhập theo vai trò (T9) — là toàn bộ phần còn thiếu của GĐ 4.
2. [NC] Phản hồi chăm sóc và xuất PDF.

## 4. Chia sẻ tạm khi chưa có đăng nhập — đã làm

- [x] `chia-se.ps1` mở chế độ cùng mạng (bind `0.0.0.0`, in địa chỉ LAN) — kiểm chứng: `.\chia-se.ps1 -Port 8125` rồi `curl http://192.168.1.72:8125/` → 200
- [x] `chia-se.ps1 -Internet` dựng đường hầm Cloudflare, in link công khai + mật khẩu — kiểm chứng: chạy thật, `curl` link công khai không có mật khẩu → 401, có mật khẩu → 200
- [x] Lớp mật khẩu chung qua `RFM_SHARE_TOKEN` (Basic Auth), `/health` để mở cho script kiểm tra — kiểm chứng: `pytest -k mat_khau_chia_se`
- [x] Tài liệu cách chia sẻ và cảnh báo đây **không phải** phân quyền — kiểm chứng: `README.md` mục 9, `06_KNOWN_ISSUES.md` KI-13
