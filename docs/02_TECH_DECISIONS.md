# 02 — Quyết định công nghệ

> Tài liệu này chốt **dùng gì**. Trạng thái: `Đã chốt` · `Đề xuất` · `Cần chốt`.
> Nguyên tắc: hạ tầng càng ít càng tốt — người dùng cuối không biết lập trình, mọi thứ phải chạy lại được trên một máy Windows sau khi clone repo.

## 1. Bảng quyết định

| # | Hạng mục | Lựa chọn | Trạng thái | Lý do |
|---|---|---|---|---|
| T1 | Ngôn ngữ backend | **Python 3.12+** | Đã chốt | Chương 3 đã ghi rõ thuật toán là K-Means của `scikit-learn`, nên gần như bắt buộc dùng Python |
| T2 | Web framework | **FastAPI + Uvicorn** | Đã chốt | Tự sinh tài liệu API ở `/docs` để demo; validate dữ liệu vào bằng Pydantic |
| T3 | Phân cụm | **`scikit-learn` KMeans** | Đã chốt | Đúng chương 3: `k-means++`, `n_init=10` |
| T4 | Đọc/ghi Excel | **`openpyxl`** | Đã chốt | Không cần cài Excel; đọc được cả file có công thức |
| T5 | Cơ sở dữ liệu | **SQLite** (`app.db`) | Đề xuất | Một người dùng, chạy nội bộ; không cần cài server CSDL. Xem T6 |
| T6 | ORM | **SQLModel** hoặc SQL thuần + `sqlite3` | Đề xuất | Dự án chỉ ~5 bảng; SQL thuần ít phụ thuộc hơn, SQLModel gọn hơn. Chọn một khi làm GĐ 2 |
| T7 | Frontend | **HTML + CSS + JavaScript thuần, gọi API** | Cần chốt | Đã có sẵn 5 màn trong `demo/index.html`. Giữ nguyên = không cần build step, mở là chạy. Đổi sang React + Vite thì đẹp hơn nhưng thêm `node_modules` và bước build |
| T8 | Biểu đồ | **Chart.js nhúng cục bộ** | Đề xuất | Cần 2 biểu đồ Elbow/Silhouette + cột tỷ trọng. Nhúng file vào repo để chạy offline, không phụ thuộc CDN |
| T9 | Đăng nhập | **Session cookie + mật khẩu băm `scrypt`** | Cần chốt | Đơn giản hơn JWT cho một ứng dụng nội bộ; `scrypt` có sẵn trong thư viện chuẩn, không thêm phụ thuộc. Phương án khác: JWT (phù hợp nếu sau này tách API cho app) |
| T10 | Kiểm thử | **pytest** | Đề xuất | Chuẩn của Python; test số vàng đọc trực tiếp `docs/fixtures/golden.json` |
| T11 | Quản lý gói | **venv + `requirements.txt`** | Đề xuất | Không cần cài thêm công cụ; chạy lại được trên máy khác |
| T12 | Chạy dev | **`uvicorn app.main:app --reload`** | Đề xuất | Lệnh duy nhất, không Docker |
| T13 | Múi giờ | **Asia/Saigon** | Đã chốt | Ngày phân tích tính theo giờ Việt Nam |
| T14 | `random_state` của K-Means | Chưa chọn giá trị | Cần chốt | Phải cố định để chạy hai lần ra cùng kết quả. Xem `06_KNOWN_ISSUES.md` KI-05 |

## 2. Đã kiểm chứng trên máy phát triển

Chạy thật ngày 2026-12-07 (Windows, PowerShell 7):

| Hạng mục | Kết quả |
|---|---|
| Python | 3.14.5 |
| Node / npm | 24.17.0 / 11.13.0 (chưa dùng, chỉ dự phòng nếu chọn T7 = React) |
| Git | 2.52.0 — repo đã khởi tạo, nhánh `main` |
| `openpyxl` | 3.1.5 — cài được trên Python 3.14 |
| `scikit-learn` | 1.9.1 (kèm numpy 2.5.5, scipy 1.18.1) — cài được trên Python 3.14, **không cần hạ xuống 3.12** |

> Ghi chú: Python 3.14 khá mới, rủi ro thiếu wheel là có thật nhưng đã kiểm chứng là cài được. Nếu sau này thêm thư viện mà `pip install` lỗi, hạ xuống Python 3.12 trong một venv riêng thay vì đổi toàn bộ stack.

## 3. Kiến trúc

```
┌──────────────────────────────┐
│  Giao diện (5 màn)           │  HTML/CSS/JS thuần
│  demo/index.html             │  (hoặc React nếu T7 đổi)
└──────────────┬───────────────┘
               │  HTTP + JSON
               ▼
┌──────────────────────────────┐
│  FastAPI (app/)              │
│  ├── api/        endpoint    │
│  ├── core/       cấu hình    │
│  ├── services/   nghiệp vụ   │
│  └── models/     schema DB   │
└──────────────┬───────────────┘
               │
      ┌────────┴────────┐
      ▼                 ▼
  SQLite            data/*.xlsx
  app.db            (nguồn dữ liệu vào)
```

Hình dạng thư mục dự kiến:

```
UandI-RFM-web/
├── app/
│   ├── main.py              # khởi tạo FastAPI, mount static
│   ├── config.py            # đường dẫn, hằng số, ngày phân tích
│   ├── db.py                # kết nối SQLite, tạo bảng
│   ├── models.py            # schema
│   ├── services/
│   │   ├── excel_ingest.py   # đọc + làm sạch
│   │   ├── rfm.py            # R/F/M + điểm 0-100
│   │   └── clustering.py     # K-Means + đặt tên nhóm
│   └── api/
│       ├── ky.py
│       ├── khach_hang.py
│       └── auth.py
├── tests/
│   ├── test_golden.py
│   ├── test_cleaning.py
│   └── test_clustering.py
├── data/                    # workbook mẫu (đã có)
├── demo/                    # giao diện
└── docs/                    # bộ tài liệu này
```

## 4. Nguyên tắc kỹ thuật

1. **Mọi con số đến từ dữ liệu hoặc fixture.** Không có nhánh code trả số cứng để "cho đủ màn hình".
2. **Nghiệp vụ nằm ở service, endpoint chỉ nhận và trả.** Nhờ vậy test gọi thẳng service được, không phải dựng HTTP.
3. **Không sửa file Excel gốc.** Đọc ra, tính trong bộ nhớ, ghi kết quả vào SQLite.
4. **Lỗi trả về dạng có mã**, client dịch sang tiếng Việt. Không trả stack trace cho người dùng.
5. **Chạy hai lần phải ra cùng một kết quả** với cùng dữ liệu — mọi yếu tố ngẫu nhiên phải có seed cố định.
