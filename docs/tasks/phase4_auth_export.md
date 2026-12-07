# Giai đoạn 4 — Đăng nhập, phân quyền, xuất Excel

> Phân rã từ [`04_ROADMAP.md`](../04_ROADMAP.md) mục 3, Giai đoạn 4.
> **Mục tiêu:** mỗi nhân viên đăng nhập bằng tài khoản riêng, chỉ thấy khách mình phụ trách; xuất được Excel đủ cột.
> **Phụ thuộc:** Giai đoạn 3.
> **Trạng thái:** chưa bắt đầu.

## 1. Phạm vi

| Nội dung | Mức |
|---|---|
| Tài khoản theo từng nhân viên / vai trò | [CB] |
| Nhân viên chỉ thấy khách mình phụ trách | [CB] |
| Xuất Excel đủ cột | [CB] |
| Ghi phản hồi chăm sóc | [NC] |
| In / xuất PDF báo cáo | [NC] |

## 2. Việc cần làm

### 2.1. Xác thực

- [ ] Chốt T9: session cookie hay JWT → ghi vào `02_TECH_DECISIONS.md`
- [ ] Bảng `nguoi_dung`, `phien` (schema ở `03_DATA_CONTRACT.md` mục 8)
- [ ] Băm mật khẩu bằng `scrypt` (thư viện chuẩn `hashlib`) hoặc `bcrypt`
- [ ] `POST /api/auth/login` — kiểm tra mật khẩu, tạo phiên, đặt cookie `HttpOnly`, `SameSite=Lax`
- [ ] `POST /api/auth/logout` — huỷ phiên
- [ ] `GET /api/auth/me` — trả người dùng + vai trò
- [ ] Lệnh tạo tài khoản đầu tiên: `python -m app.cli tao-tai-khoan --ten ... --vai-tro quan_ly`
- [ ] Không có đường dẫn nào tự đăng ký công khai

**Test**
- [ ] `test_sai_mat_khau` → 401 `SAI_DANG_NHAP`
- [ ] `test_dang_nhap_thanh_cong` → 200, cookie đặt, `/me` trả đúng vai trò
- [ ] `test_chua_dang_nhap` → mọi endpoint `/api/ky` trả 401 `CHUA_DANG_NHAP`
- [ ] `test_mat_khau_luu_dang_bam`: cột `mat_khau_hash` không chứa mật khẩu gốc

### 2.2. Phân quyền dữ liệu

- [ ] Nhân viên: mọi truy vấn `/khach-hang` lọc `nhan_vien == ho_ten` của người dùng — **ở server**
- [ ] Nhân viên: `/tong-quan` chỉ tính trên khách mình phụ trách (ghi rõ trong `05_API_CONTRACT.md`)
- [ ] Quản lý: thấy toàn bộ
- [ ] Truy cập khách ngoài phạm vi → 403 `KHONG_CO_QUYEN`, không phải 404

**Test**
- [ ] `test_nhan_vien_chi_thay_khach_minh`: đăng nhập hai vai trò, số khách trả về khác nhau
- [ ] `test_nhan_vien_khong_xem_duoc_tong_quan_cong_ty`
- [ ] `test_quan_ly_thay_du_100_khach`

### 2.3. Giao diện đăng nhập

- [ ] Trang `/dang-nhap`: ô tên đăng nhập, mật khẩu, thông báo lỗi tiếng Việt
- [ ] Chưa đăng nhập vào bất kỳ màn nào → chuyển về `/dang-nhap`
- [ ] Header hiện tên người dùng + nút đăng xuất
- [ ] Ẩn menu quản lý với vai trò nhân viên

### 2.4. Xuất Excel

- [ ] `GET /api/ky/{id}/export.xlsx` dùng `openpyxl`
- [ ] Cột theo quy định sheet `Tham_Chieu_K3_K5_Xuat_DL` trong workbook: mã KH, tên, nhân viên, ngày GD gần nhất, R, F, M, điểm R/F/M/tổng, nhóm, nhóm kỳ trước, biến động
- [ ] Một sheet dữ liệu + một sheet bảng tổng hợp 4 nhóm
- [ ] Định dạng số: doanh thu là số nguyên có phân cách nghìn, ngày `dd/mm/yyyy`
- [ ] Đóng băng dòng tiêu đề, bật autofilter
- [ ] Nhân viên xuất chỉ chứa khách mình phụ trách

**Test**
- [ ] `test_xuat_excel_mo_duoc`: tạo file, mở lại bằng `openpyxl`, số dòng = 100 + tiêu đề
- [ ] `test_xuat_excel_tong_doanh_thu`: dòng tổng khớp 31.940.000.000
- [ ] `test_xuat_excel_theo_vai_tro`: nhân viên xuất thiếu khách của người khác

### 2.5. [NC] Phản hồi chăm sóc

- [ ] Bảng `phan_hoi`; `GET`/`POST /api/khach-hang/{ma}/phan-hoi`
- [ ] Ô ghi phản hồi ở màn danh sách khách
- [ ] Phản hồi gắn với người dùng đang đăng nhập và thời điểm

### 2.6. [NC] In / xuất PDF

- [ ] Chỉ làm nếu còn thời gian sau khi Mốc 3 đạt
- [ ] In báo cáo tổng hợp từ trình duyệt (`@media print`) trước, PDF thật làm sau

## 3. Cách kiểm chứng

```powershell
# tạo hai tài khoản
python -m app.cli tao-tai-khoan --ten an.nv --vai-tro nhan_vien --ho-ten "Nguyễn Minh Anh"
python -m app.cli tao-tai-khoan --ten truong.phong --vai-tro quan_ly

# đăng nhập, so phạm vi dữ liệu
curl.exe -c cookies.txt -X POST -d "{\"ten_dang_nhap\":\"an.nv\",\"mat_khau\":\"...\"}" `
  -H "Content-Type: application/json" http://127.0.0.1:8000/api/auth/login
curl.exe -b cookies.txt http://127.0.0.1:8000/api/ky/1/khach-hang?moi_trang=100
```

**Điều kiện xong:** hai tài khoản khác vai trò thấy hai phạm vi dữ liệu khác nhau; file Excel tải về mở được bằng Excel và đúng số.

## 4. Rủi ro

| Rủi ro | Cách tránh |
|---|---|
| Lọc quyền ở client, server trả hết | Test phải gọi thẳng API, không qua giao diện |
| Cookie không đặt được qua `file://` | Giai đoạn này phải chạy web qua `http://127.0.0.1:8000`, không mở file trực tiếp |
| Mật khẩu lộ trong log | Không log body của `/api/auth/login` |
| Excel xuất ra lệch số vàng | Test mở lại file bằng `openpyxl` và cộng dòng, không tin mắt |
