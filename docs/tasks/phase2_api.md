# Giai đoạn 2 — API và lưu kỳ

> Phân rã từ [`04_ROADMAP.md`](../04_ROADMAP.md) mục 3, Giai đoạn 2.
> **Mục tiêu:** giao diện lấy được dữ liệu thật qua HTTP; mỗi kỳ lưu riêng, không ghi đè kỳ cũ.
> **Phụ thuộc:** Giai đoạn 1 — phép tính phải khớp số vàng trước khi bọc vào API.
> **Trạng thái:** chưa bắt đầu.

## 1. Phạm vi

Bọc bốn service của GĐ 1 vào FastAPI, thêm SQLite để lưu kỳ, và trả đủ dữ liệu cho 5 màn giao diện.

**Ngoài phạm vi:** xác thực, phân quyền (GĐ 4), xuất Excel (GĐ 4), thay đổi giao diện (GĐ 3).

## 2. Việc cần làm

### 2.1. Cơ sở dữ liệu

- [ ] `app/db.py`: mở SQLite từ `APP_DB`, bật `PRAGMA foreign_keys = ON`
- [ ] Tạo bảng theo schema `03_DATA_CONTRACT.md` mục 8 — **trừ** `nguoi_dung`, `phien`, `phan_hoi` (để GĐ 4)
- [ ] Hàm `khoi_tao_db()` chạy idempotent khi khởi động
- [ ] Không commit `app.db` (đã có trong `.gitignore`)

### 2.2. Import kỳ

- [ ] `POST /api/ky/import` nhận `multipart/form-data`: `file`, `ten_ky`, `ngay_phan_tich`, `k`
- [ ] Lưu file gốc vào `uploads/` kèm `sha256`; nếu trùng `sha256` thì báo `KY_DA_TON_TAI`
- [ ] Chạy pipeline GĐ 1 trong bộ nhớ, **không** sửa file Excel
- [ ] Ghi `ky`, `khach_hang`, `nhom`, `rfm` trong **một transaction** (lỗi giữa chừng thì không để kỳ nửa vời)
- [ ] Cập nhật `khach_hang.trang_thai = 'khong_phat_sinh'` cho khách không có lô hợp lệ
- [ ] Trả response theo `05_API_CONTRACT.md` mục 2.2, gồm `lam_sach.theo_ly_do`

### 2.3. Đọc kết quả

- [ ] `GET /api/ky` — danh sách kỳ, mới nhất trước
- [ ] `GET /api/ky/{id}` — thông tin kỳ, 404 → `KY_KHONG_TON_TAI`
- [ ] `GET /api/ky/{id}/tong-quan` — chỉ tiêu + bảng K nhóm
- [ ] `GET /api/ky/{id}/khach-hang` — lọc `nhom`, `q`, phân trang `trang`/`moi_trang`, trả `tong`
- [ ] `GET /api/ky/{id}/khach-hang/{ma}` — chi tiết một khách
- [ ] `GET /api/ky/{id}/quyet-dinh-k` — bảng WCSS/Silhouette K=2..6
- [ ] `GET /api/ky/{id}/so-sanh` — so với kỳ liền trước; chưa có kỳ trước → `KHONG_DU_KY_TRUOC`
- [ ] `DELETE /api/ky/{id}` — xoá kỳ và dữ liệu liên quan

### 2.4. Mã lỗi và xử lý lỗi

- [ ] `app/api/errors.py`: exception nghiệp vụ → response `{ma_loi, thong_bao}`
- [ ] Thông báo tiếng Việt, không lộ stack trace
- [ ] Mọi endpoint khai báo `response_model` bằng Pydantic

**Test tích hợp**
- [ ] `test_import_file_mau`: import → 201, `lam_sach.dong_hop_le == 420`, `so_khach_phan_cum == 100`
- [ ] `test_import_lan_hai`: import cùng file → 409 `KY_DA_TON_TAI`
- [ ] `test_tong_quan`: `tong_doanh_thu == 31_940_000_000`, 4 nhóm
- [ ] `test_khach_hang_phan_trang`: `moi_trang=50` → `len(du_lieu) == 50`, `tong == 100`
- [ ] `test_loc_nhom`: lọc nhóm hạng 1 → đúng số khách của nhóm đó
- [ ] `test_ky_khong_ton_tai`: `/api/ky/999/tong-quan` → 404
- [ ] `test_so_sanh`: có đủ ma trận và danh sách đổi nhóm
- [ ] `test_import_file_thieu_cot`: → 400 `FILE_THIEU_COT`

## 3. Cách kiểm chứng

```powershell
uvicorn app.main:app --reload
# mở http://127.0.0.1:8000/docs

# import file mẫu bằng curl
curl.exe -F "file=@data/du-lieu-mau-Q2-2026.xlsx" -F "ten_ky=Q2/2026" `
  -F "ngay_phan_tich=2026-06-30" -F "k=4" http://127.0.0.1:8000/api/ky/import

# đọc lại
curl.exe http://127.0.0.1:8000/api/ky/1/tong-quan
```

**Điều kiện xong:** import qua HTTP rồi đọc lại thấy đúng 100 khách và 31,94 tỷ; `pytest -q` xanh.

## 4. Rủi ro

| Rủi ro | Cách tránh |
|---|---|
| Ghi DB nửa chừng khi pipeline lỗi | Bọc toàn bộ phần ghi trong một transaction |
| Response lệch với tài liệu | Sửa `05_API_CONTRACT.md` **trước** khi sửa code |
| Import lặp kỳ cũ | So `sha256` file + kiểm tra `ten_ky` đã tồn tại |
| Rò dữ liệu khi chưa có xác thực | GĐ 2 chỉ chạy trên `127.0.0.1`, chưa mở mạng LAN |
