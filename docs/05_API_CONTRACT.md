# 05 — Hợp đồng API

> Trạng thái: **Đã triển khai** (khớp với mã trong `app/api/`). Đổi endpoint thì sửa tệp này trước, rồi mới sửa mã.
> Base URL khi dev: `http://127.0.0.1:8000` · Tài liệu tự sinh: `/docs` (Swagger UI)

## 1. Quy ước chung

| Hạng mục | Quy ước |
|---|---|
| Định dạng | JSON, `UTF-8` (trừ endpoint trả file `.xlsx`) |
| Ngày | Chuỗi `yyyy-mm-dd` (nhận cả tham số form và query) |
| Tiền | Số nguyên, đơn vị **đồng** |
| Phân trang | `?trang=1&moi_trang=50`, trả kèm `tong` |
| Lỗi | HTTP status + body `{ "ma_loi": "...", "thong_bao": "...", "chi_tiet": {...} }` |
| Xác thực | **Chưa có** — ứng dụng chạy nội bộ một máy (xem KI-13). Khi đặt biến `RFM_SHARE_TOKEN` (chế độ chia sẻ tạm qua Internet), mọi đường dẫn trừ `/health` trả **401** kèm header `WWW-Authenticate: Basic` nếu sai mật khẩu |

### Bảng mã lỗi

| `ma_loi` | HTTP | Nghĩa | Thông báo tiếng Việt |
|---|---|---|---|
| `FILE_THIEU_COT` | 400 | Thiếu cột bắt buộc | "File thiếu cột bắt buộc: Tên khách hàng, Doanh thu thuần (VNĐ)." |
| `FILE_SAI_DINH_DANG` | 400 | Không đọc được file / sai đuôi | "Chỉ nhận file .xlsx, .xlsm, .xls, .csv. File bạn chọn có đuôi “.txt”." |
| `FILE_RONG` | 400 | Không có dòng giao dịch | "File không có dòng giao dịch nào." |
| `FILE_SAI_KY` | 400 | Cột `Kỳ báo cáo` khác kỳ đang chọn | "File là kỳ Q3/2025, trong khi kỳ đang chọn là Q2/2026." |
| `FILE_QUA_LON` | 413 | File > 25 MB | "File lớn hơn 25 MB. Hãy tách nhỏ dữ liệu theo kỳ." |
| `DU_LIEU_KHONG_HOP_LE` | 400 / 422 | Sau làm sạch không còn dòng hợp lệ, hoặc hai kỳ không có khách chung | "Sau khi làm sạch không còn dòng giao dịch hợp lệ nào." |
| `DU_LIEU_KHONG_DU_DA_DANG` | 400 | Không đủ khách / không đủ mức điểm để chia K cụm | "Chỉ có 3 khách hàng hợp lệ, không đủ để chia 4 nhóm." |
| `THAM_SO_KHONG_HOP_LE` | 400 / 422 | Ngày sai thứ tự, K ngoài 2–6, so sánh kỳ với chính nó | "Ngày chốt RFM phải bằng hoặc sau ngày kết thúc kỳ." |
| `PHIEN_TAI_LIEU_HET_HAN` | 410 | Token bước kiểm tra không còn | "Phiên tải liệu đã hết hạn hoặc máy chủ đã khởi động lại." |
| `KY_KHONG_TON_TAI` | 404 | `ky_id` không có | "Kỳ phân tích không tồn tại (có thể đã bị xoá)." |
| `KY_DA_TON_TAI` | 409 | *(dự phòng)* import trùng kỳ | Không dùng: xung đột kỳ được xử lý bằng chế độ phiên bản |
| `KHONG_DU_KY_TRUOC` | 409 | So sánh khi chỉ có một kỳ | "Chưa có kỳ nào khác để so sánh." |
| `LOI_HE_THONG` | 500 | Lỗi không lường trước | "Có lỗi xảy ra phía máy chủ. Vui lòng thử lại…" |

## 2. Endpoint

### 2.1. Vận hành & danh mục

| Method | Đường dẫn | Mô tả |
|---|---|---|
| `GET` | `/health` | `{ "ok": true, "phien_ban": "0.2.0", "so_ky": 2 }` |
| `GET` | `/api/danh-muc/ngay-hom-nay` | Ngày hôm nay theo giờ Việt Nam + gợi ý ngày cho form tải dữ liệu |

### 2.2. Kỳ báo cáo

| Method | Đường dẫn | Mô tả |
|---|---|---|
| `GET` | `/api/ky` | Danh sách kỳ, mới nhất trước (mỗi dòng = một phiên bản) |
| `GET` | `/api/ky/{ky_id}` | Thông tin một kỳ |
| `DELETE` | `/api/ky/{ky_id}` | Xoá kỳ/phiên bản (kèm file gốc) |
| `GET` | `/api/ky/{ky_id}/tong-quan` | Chỉ tiêu tổng hợp, bảng nhóm, khoảng R/F/M, khách không phát sinh |
| `GET` | `/api/ky/{ky_id}/khach-hang` | Danh sách khách: `?nhom=&q=&trang=&moi_trang=&sap_xep=m\|r\|f\|diem\|ma` |
| `GET` | `/api/ky/{ky_id}/quyet-dinh-k` | WCSS/Silhouette K=2..6 + K đang dùng |
| `GET` | `/api/ky/{ky_id}/so-sanh` | So sánh với kỳ tự chọn: `?voi={ky_id}` (bỏ trống = kỳ gần nhất trước đó) |
| `GET` | `/api/ky/{ky_id}/export.xlsx` | Xuất Excel kết quả một kỳ (5 sheet) |
| `GET` | `/api/ky/{ky_id}/so-sanh/export.xlsx` | Xuất Excel kết quả so sánh: `?voi={ky_id}` |
| `GET` | `/api/ky/{ky_id}/file-goc` | Tải lại đúng file người dùng đã nộp |

**`GET /api/ky/{ky_id}/tong-quan`**
```json
{
  "ky": { "id": 4, "ten": "Kỳ 09–11/2026", "phien_ban": 1, "k": 4,
          "ngay_bat_dau": "2026-09-01", "ngay_ket_thuc": "2026-11-30",
          "ngay_phan_tich": "2026-12-01", "so_khach": 100, "so_lo": 420,
          "tong_doanh_thu": 31940000000, "file_nguon": "du-lieu-ky-09-11-2026.xlsx",
          "file_sha256": "8914de…", "co_file_goc": true, "lam_sach": { }, "k_scan": [ ] },
  "tong_hop": { "so_khach": 100, "so_lo": 420, "tong_doanh_thu": 31940000000,
                "r_tb": 39.15, "f_tb": 4.2, "m_tb": 319400000,
                "r_min": 6, "r_max": 89, "f_min": 1, "f_max": 8,
                "m_min": 90600000, "m_max": 1150700000,
                "so_khach_khong_phat_sinh": 19, "tong_dong_tho": 441,
                "dong_hop_le": 420, "dong_bi_loai": 21 },
  "nhom": [ { "so_thu_tu": 1, "ten": "Khách hàng chiến lược", "so_kh": 12,
              "r_tb": 10.5, "f_tb": 6.0, "m_tb": 900700000,
              "doanh_thu": 10808400000, "ty_trong_dt": 33.84 } ],
  "khong_phat_sinh": [ { "ma": "KH103", "ten": "…", "nhan_vien": "…", "so_dong_tho": 1,
                         "ly_do": "Đơn chưa hoàn tất" } ],
  "lam_sach": { "ten_file": "…", "theo_ly_do": [ { "ma": "chua_hoan_tat",
                  "ly_do": "Đơn chưa hoàn tất", "so_dong": 21 } ],
                "canh_bao": [], "so_khach_trong_file": 119 }
}
```

**`GET /api/ky/{ky_id}/so-sanh?voi={id}`** — cấu trúc chính:
```json
{
  "ky_nay":  { "id": 4, "ten": "Kỳ 09–11/2026", "phien_ban": 1, "k": 4 },
  "ky_truoc":{ "id": 3, "ten": "Kỳ 06–08/2026", "phien_ban": 1, "k": 4 },
  "k_so_sanh": 4,
  "chung": { "so_khach_chung": 100, "so_chi_ky_nay": 0, "so_chi_ky_truoc": 0,
             "chi_ky_nay": [], "chi_ky_truoc": [] },
  "trung_binh": [
    { "chi_so": "R", "nhan": "Recency — số ngày kể từ lô gần nhất", "don_vi": "ngày",
      "truoc": 41.28, "nay": 39.15, "chenh": -2.13, "chenh_pct": -5.16,
      "huong": "giam", "tot_hon": true, "diem_truoc": 38.0, "diem_nay": 39.6,
      "diem_chenh": 1.6 }
  ],
  "tong_hop": { "nay": { "so_khach": 100, "so_lo": 420, "tong_doanh_thu": 31940000000,
                          "r_tb": 39.15, "f_tb": 4.2, "m_tb": 319400000 },
                "truoc": { "…": "cùng cấu trúc" } },
  "ma_tran": { "hang": [ { "so_thu_tu": 1, "ten": "Khách hàng chiến lược", "so_kh": 16 } ],
               "cot":  [ { "so_thu_tu": 1, "ten": "Khách hàng chiến lược", "so_kh": 12 } ],
               "o": [[9,7,0,0],[3,21,2,3],[0,0,25,6],[0,0,1,23]],
               "tong_hang": [16,29,31,24], "tong_cot": [12,28,28,32] },
  "thong_ke": { "giu_nguyen": 78, "thang_hang": 4, "tut_hang": 18,
                "moi_phat_sinh": 0, "khong_phat_sinh": 0, "tong_khach_chung": 100 },
  "doi_nhom": [ { "ma": "KH011", "ten": "…", "nhan_vien": "…",
                  "nhom_truoc": "Khách hàng trung thành tiềm năng", "nhom_truoc_thu_tu": 2,
                  "nhom_nay": "Khách hàng chiến lược", "nhom_nay_thu_tu": 1,
                  "bien_dong": "Thăng hạng", "r_truoc": 17, "r_nay": 14,
                  "f_truoc": 3, "f_nay": 5, "m_truoc": 525174000, "m_nay": 740700000,
                  "m_chenh": 215526000, "diem_truoc": 57.4, "diem_nay": 75.5 } ],
  "canh_bao": []
}
```

> `ma_tran` luôn 4×4 và **luôn lập lại phân nhóm với K = 4** cho cả hai kỳ, kể cả khi một kỳ đã phân tích
> với K khác — khi đó `canh_bao` có câu giải thích.

### 2.3. Tải dữ liệu (hai bước)

| Method | Đường dẫn | Mô tả |
|---|---|---|
| `POST` | `/api/tai-lieu/kiem-tra` | `multipart/form-data`: `file`, `ten_ky`, `ngay_bat_dau`, `ngay_ket_thuc`, `ngay_phan_tich`, `k`, `ghi_chu`. Đọc + làm sạch + chạy thử, **chưa lưu**, trả `token` dùng cho bước sau |
| `POST` | `/api/tai-lieu/xac-nhan` | JSON `{ "token": "...", "che_do": "phien_ban_moi" \| "thay_the", "ghi_chu": "" }`. Chạy lại từ file tạm, lưu kỳ mới |
| `GET` | `/api/mau-tai-lieu.xlsx` | File Excel mẫu; nhận `?ten_ky=&ngay_bat_dau=&ngay_ket_thuc=` để điền sẵn kỳ và ngày ví dụ |

**Kết quả `POST /api/tai-lieu/kiem-tra`** (rút gọn):
```json
{
  "token": "6a1f…", "ten_file": "giao-dich.xlsx", "dung_luong": 28171,
  "ten_ky": "Kỳ 09–11/2026", "ngay_bat_dau": "2026-09-01",
  "ngay_ket_thuc": "2026-11-30", "ngay_phan_tich": "2026-12-01", "k": 4,
  "lam_sach": { "tong_dong_tho": 450, "dong_hop_le": 443, "dong_bi_loai": 7,
                "theo_ly_do": [ { "ma": "trung_ma", "ly_do": "Trùng mã vận đơn", "so_dong": 2 } ],
                "canh_bao": ["2 dòng trùng mã vận đơn đã bị loại…"],
                "so_khach_trong_file": 119, "sheet": "Du_Lieu_Giao_Dich", "dong_tieu_de": 4 },
  "du_kien": { "so_khach": 100, "so_lo": 443, "tong_doanh_thu": 34764056000,
               "r_tb": 41.28, "f_tb": 4.43, "m_tb": 347640560,
               "so_khach_khong_phat_sinh": 0,
               "nhom": [ { "so_thu_tu": 1, "ten": "Khách hàng chiến lược", "so_kh": 16 } ] },
  "xem_truoc_dong": [], "xem_truoc_loai": [], "khong_phat_sinh": [],
  "phien_ban_hien_co": [ { "id": 3, "phien_ban": 1, "tao_luc": "2026-12-08T21:25:31+07:00",
                           "so_khach": 100, "tong_doanh_thu": 34764056000 } ],
  "canh_bao_chung": ["Kỳ “Kỳ 09–11/2026” đã có 1 phiên bản. Kết quả cũ sẽ không bị ghi đè…"]
}
```

**`POST /api/tai-lieu/xac-nhan`** trả:
```json
{ "ok": true,
  "ky": { "id": 5, "ten": "Kỳ 09–11/2026", "phien_ban": 2, "…": "…" },
  "tong_hop": { "so_khach": 100, "so_lo": 443, "tong_doanh_thu": 34764056000,
                "r_tb": 41.28, "f_tb": 4.43, "m_tb": 347640560 },
  "nhom": [ { "so_thu_tu": 1, "ten": "Khách hàng chiến lược", "so_kh": 16 } ] }
```

> Quy tắc phiên bản: `che_do = "phien_ban_moi"` → thêm dòng mới với `phien_ban + 1`, giữ nguyên bản cũ.
> `che_do = "thay_the"` → xoá đúng phiên bản mới nhất của tên kỳ đó rồi ghi lại (chỉ sau khi người dùng xác nhận).
> Không bao giờ có thao tác nào ghi đè mà không có `che_do` tường minh.

### 2.4. Phản hồi chăm sóc [NC] — chưa làm

Chưa có endpoint. Khi làm sẽ bổ sung `/api/khach-hang/{ma}/phan-hoi` và bảng `phan_hoi`.

## 3. Quy tắc phân quyền

Chưa có đăng nhập: mọi endpoint đều mở trong mạng nội bộ một máy. Khi làm (KI-13):

| Vai trò | Thấy gì |
|---|---|
| `nhan_vien` | Chỉ khách hàng có `nhan_vien` trùng họ tên mình |
| `quan_ly` | Toàn bộ |
| Chưa đăng nhập | Chỉ `/health`, `/api/auth/login` và trang đăng nhập |

Lọc theo vai trò phải làm **ở phía server**, không lọc ở client.
