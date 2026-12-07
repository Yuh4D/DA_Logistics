# 05 — Hợp đồng API

> Trạng thái: **Đề xuất** — chốt danh sách endpoint trước khi code GĐ 2.
> Nguyên tắc: hợp đồng trước, code sau. Đổi endpoint thì sửa tệp này trước, rồi mới sửa mã.
> Base URL khi dev: `http://127.0.0.1:8000` · Tài liệu tự sinh: `/docs`

## 1. Quy ước chung

| Hạng mục | Quy ước |
|---|---|
| Định dạng | JSON, `UTF-8` |
| Ngày | Chuỗi `yyyy-mm-dd` |
| Tiền | Số nguyên, đơn vị **đồng** |
| Phân trang | `?trang=1&moi_trang=50`, trả kèm `tong` |
| Lỗi | HTTP status + body `{ "ma_loi": "...", "thong_bao": "..." }` |
| Xác thực | Session cookie `sid` (hoặc `Authorization: Bearer` nếu chọn T9 = JWT) |

### Bảng mã lỗi

| `ma_loi` | HTTP | Nghĩa | Thông báo tiếng Việt gợi ý |
|---|---|---|---|
| `FILE_THIEU_COT` | 400 | Thiếu cột bắt buộc | "File thiếu cột: Tên khách hàng, Doanh thu thuần." |
| `FILE_SAI_DINH_DANG` | 400 | Không đọc được `.xlsx` | "Không đọc được file. Cần file Excel định dạng .xlsx." |
| `FILE_RONG` | 400 | Không có dòng giao dịch | "File không có dòng giao dịch nào." |
| `FILE_SAI_KY` | 400 | Cột `Kỳ báo cáo` khác kỳ đang chọn | "File là kỳ Q3/2026, trong khi kỳ đang chọn là Q2/2026." |
| `DU_LIEU_KHONG_HOP_LE` | 422 | Sau làm sạch không còn khách nào | "Không còn khách hàng hợp lệ nào để phân nhóm." |
| `KY_KHONG_TON_TAI` | 404 | `ky_id` không có | "Kỳ báo cáo không tồn tại." |
| `KY_DA_TON_TAI` | 409 | Import trùng kỳ | "Kỳ Q2/2026 đã có. Xoá kỳ cũ trước khi import lại." |
| `KHONG_DU_KY_TRUOC` | 409 | So sánh khi chưa có kỳ liền trước | "Chưa có kỳ trước để so sánh." |
| `CHUA_DANG_NHAP` | 401 | Thiếu phiên | "Vui lòng đăng nhập." |
| `SAI_DANG_NHAP` | 401 | Sai tài khoản/mật khẩu | "Tên đăng nhập hoặc mật khẩu không đúng." |
| `KHONG_CO_QUYEN` | 403 | Vai trò không đủ | "Bạn không có quyền xem dữ liệu này." |
| `LOI_HE_THONG` | 500 | Lỗi không lường trước | "Có lỗi xảy ra, vui lòng thử lại." |

## 2. Endpoint

### 2.1. Vận hành

| Method | Đường dẫn | Mô tả | Quyền |
|---|---|---|---|
| `GET` | `/health` | Kiểm tra sống/dead | Công khai |

**Response**
```json
{ "ok": true, "phien_ban": "0.1.0" }
```

### 2.2. Kỳ báo cáo

| Method | Đường dẫn | Mô tả |
|---|---|---|
| `POST` | `/api/ky/import` | Tải file Excel lên, chạy pipeline, lưu kỳ mới |
| `GET` | `/api/ky` | Danh sách kỳ, mới nhất trước |
| `GET` | `/api/ky/{ky_id}` | Thông tin một kỳ |
| `DELETE` | `/api/ky/{ky_id}` | Xoá kỳ (chỉ quản lý) |

**`POST /api/ky/import`** — `multipart/form-data`

| Trường | Kiểu | Bắt buộc | Ghi chú |
|---|---|---|---|
| `file` | file | ✅ | `.xlsx` |
| `ten_ky` | chuỗi | ✅ | `Q2/2026` |
| `ngay_phan_tich` | ngày | ✅ | Mặc định = `ngay_ket_thuc` |
| `k` | số nguyên | ➖ | Mặc định 4 |

**Response 201**
```json
{
  "ky_id": 1,
  "ten": "Q2/2026",
  "ngay_phan_tich": "2026-06-30",
  "k": 4,
  "lam_sach": {
    "tong_dong_tho": 441,
    "dong_hop_le": 420,
    "theo_ly_do": {
      "Đơn chưa hoàn tất": 21,
      "Trùng mã vận đơn": 0,
      "Thiếu hoặc sai số liệu": 0,
      "Mã nội bộ / thử nghiệm": 0
    },
    "so_khach_phan_cum": 100,
    "so_khach_khong_phat_sinh": 21
  },
  "tong_hop": {
    "tong_lo": 420,
    "tong_doanh_thu": 31940000000,
    "r_tb": 38.15,
    "f_tb": 4.2,
    "m_tb": 319400000
  }
}
```

> Lưu ý: `theo_ly_do` trả về nhãn **theo quy tắc hợp đồng** (`03_DATA_CONTRACT.md` mục 2.1). Với file mẫu hiện tại, 21 dòng bị loại đều rơi vào "Đơn chưa hoàn tất". Xem KI-02.

### 2.3. Kết quả phân tích

| Method | Đường dẫn | Mô tả |
|---|---|---|
| `GET` | `/api/ky/{ky_id}/tong-quan` | Chỉ tiêu tổng hợp + bảng K nhóm |
| `GET` | `/api/ky/{ky_id}/khach-hang` | Danh sách khách, lọc + phân trang |
| `GET` | `/api/ky/{ky_id}/khach-hang/{ma}` | Chi tiết một khách (số thô + điểm) |
| `GET` | `/api/ky/{ky_id}/quyet-dinh-k` | Bảng WCSS/Silhouette K=2..6 |
| `GET` | `/api/ky/{ky_id}/so-sanh` | So sánh kỳ trước + ma trận dịch chuyển |
| `GET` | `/api/ky/{ky_id}/export.xlsx` | Xuất Excel |

**`GET /api/ky/{ky_id}/tong-quan`**
```json
{
  "ky": { "id": 1, "ten": "Q2/2026", "ngay_phan_tich": "2026-06-30", "k": 4 },
  "tong_hop": {
    "so_khach": 100, "tong_lo": 420, "tong_doanh_thu": 31940000000,
    "r_tb": 38.15, "f_tb": 4.2, "m_tb": 319400000,
    "so_khach_canh_bao": 41, "so_khach_khong_phat_sinh": 21
  },
  "nhom": [
    { "so_thu_tu": 1, "ten": "Khách hàng trung thành tiềm năng", "so_kh": 28,
      "r_tb": 21.29, "f_tb": 5.86, "m_tb": 399985714,
      "doanh_thu": 11199600000, "ty_trong_dt": 35.06 }
  ]
}
```

**`GET /api/ky/{ky_id}/khach-hang`** — query: `nhom` (số thứ tự), `q` (tìm mã/tên), `trang`, `moi_trang`
```json
{
  "tong": 100, "trang": 1, "moi_trang": 50,
  "du_lieu": [
    { "ma": "KH001", "ten": "Công ty TNHH Sản xuất & Thương mại Á Châu",
      "nhan_vien": "Nguyễn Minh Anh",
      "r": 5, "f": 7, "m": 1150700000,
      "diem_r": 98.7, "diem_f": 85.7, "diem_m": 100.0, "diem_tong": 94.6,
      "nhom": "Khách hàng chiến lược", "nhom_thu_tu": 2 }
  ]
}
```

**`GET /api/ky/{ky_id}/quyet-dinh-k`**
```json
{
  "k_mac_dinh": 4,
  "du_lieu": [
    { "k": 2, "wcss": 172.8, "silhouette": 0.52 },
    { "k": 3, "wcss": 115.4, "silhouette": 0.47 },
    { "k": 4, "wcss": 80.1, "silhouette": 0.49 },
    { "k": 5, "wcss": 70.6, "silhouette": 0.41 },
    { "k": 6, "wcss": 63.8, "silhouette": 0.38 }
  ]
}
```
> ⚠️ Các giá trị WCSS/Silhouette ở ví dụ trên **chỉ là hình dạng response mẫu**, không phải số vàng. Số thật phải tính từ dữ liệu.

**`GET /api/ky/{ky_id}/so-sanh`**
```json
{
  "ky": "Q2/2026", "ky_truoc": "Q1/2026",
  "trung_binh": {
    "r": { "nay": 38.15, "truoc": 42.10, "diem_nay": 61.2, "diem_truoc": 58.4 },
    "f": { "nay": 4.2, "truoc": 3.8, "diem_nay": 45.7, "diem_truoc": 40.0 },
    "m": { "nay": 319400000, "truoc": 298000000, "diem_nay": 55.0, "diem_truoc": 51.0 }
  },
  "ma_tran": {
    "hang": ["Khách hàng chiến lược", "..."],
    "cot": ["Khách hàng chiến lược", "..."],
    "o": [[4, 8, 11, 0], ["..."]]
  },
  "doi_nhom": [
    { "ma": "KH001", "nhom_truoc": "Khách hàng trung thành tiềm năng",
      "nhom_nay": "Khách hàng chiến lược", "bien_dong": "Thăng hạng" }
  ]
}
```

### 2.4. Phản hồi chăm sóc [NC]

| Method | Đường dẫn | Mô tả |
|---|---|---|
| `GET` | `/api/khach-hang/{ma}/phan-hoi` | Danh sách phản hồi |
| `POST` | `/api/khach-hang/{ma}/phan-hoi` | Ghi phản hồi mới |

### 2.5. Xác thực

| Method | Đường dẫn | Mô tả |
|---|---|---|
| `POST` | `/api/auth/login` | Đăng nhập, đặt cookie phiên |
| `POST` | `/api/auth/logout` | Đăng xuất, huỷ phiên |
| `GET` | `/api/auth/me` | Người dùng hiện tại + vai trò |

```json
// GET /api/auth/me
{ "ten_dang_nhap": "an.nv", "ho_ten": "Nguyễn Văn An", "vai_tro": "nhan_vien" }
```

## 3. Quy tắc phân quyền

| Vai trò | Thấy gì |
|---|---|
| `nhan_vien` | Chỉ khách hàng có `nhan_vien` trùng họ tên mình; không xem được tổng quan toàn công ty |
| `quan_ly` | Toàn bộ |
| Chưa đăng nhập | Chỉ `/health` và `/api/auth/login` |

Mọi endpoint trong `/api/ky` và `/api/khach-hang` đều phải lọc theo vai trò **ở phía server**, không lọc ở client.

## 4. Việc phải làm trước khi code GĐ 2

- [ ] Chốt danh sách endpoint (tệp này) — tránh code xong mới phát hiện thiếu
- [ ] Chốt T6 (SQLModel hay SQL thuần) và T9 (session hay JWT)
- [ ] Chốt `ky_id` có phải `ten_ky` dễ đọc (`Q2-2026`) thay vì số tự tăng
- [ ] Xác nhận `GET /api/ky/{id}/so-sanh` xử lý trường hợp có khách "mới phát sinh trong kỳ" (không có nhóm Q1) thế nào
