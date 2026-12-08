# 02 — Quyết định công nghệ

> Tài liệu này chốt **dùng gì**. Trạng thái: `Đã chốt` · `Đề xuất` · `Cần chốt`.
> Nguyên tắc: hạ tầng càng ít càng tốt — người dùng cuối không biết lập trình, mọi thứ phải chạy lại được trên một máy Windows sau khi clone repo.

## 1. Bảng quyết định

| # | Hạng mục | Lựa chọn | Trạng thái | Lý do |
|---|---|---|---|---|
| T1 | Ngôn ngữ backend | **Python 3.12+** (đang chạy 3.14.5) | Đã chốt | Chương 3 ghi rõ thuật toán là K-Means của `scikit-learn`, nên gần như bắt buộc dùng Python |
| T2 | Web framework | **FastAPI + Uvicorn** | Đã chốt | Tự sinh tài liệu API ở `/docs` để demo; validate dữ liệu vào bằng Pydantic |
| T3 | Phân cụm | **`scikit-learn` KMeans** | Đã chốt | Đúng chương 3: `k-means++`, `n_init=10` |
| T4 | Đọc/ghi Excel | **`openpyxl`** (+ `xlrd` cho `.xls`) | Đã chốt | Không cần cài Excel; đọc được cả file có công thức |
| T5 | Cơ sở dữ liệu | **SQLite** (`app.db`) | Đã chốt | Một người dùng, chạy nội bộ; không cần cài server CSDL |
| T6 | ORM | **SQL thuần + `sqlite3`** | Đã chốt | Chỉ 5 bảng, truy vấn đơn giản; ít phụ thuộc hơn SQLModel |
| T7 | Frontend | **HTML + CSS + JavaScript thuần, gọi API** | Đã chốt | Không cần build step, không `node_modules`; mở là chạy |
| T8 | Biểu đồ | **SVG tự vẽ bằng JavaScript** | Đã chốt | Không có CDN, không phụ thuộc thư viện ngoài; đủ cho Elbow/Silhouette |
| T9 | Đăng nhập | Session cookie + mật khẩu băm `scrypt` | **Cần chốt** | Chưa làm; đang hoãn để ưu tiên luồng phân tích. Xem `06_KNOWN_ISSUES` KI-13 |
| T10 | Kiểm thử | **pytest** | Đã chốt | 70 test: lõi tính toán, làm sạch, so sánh, API |
| T11 | Quản lý gói | **venv + `requirements.txt`** | Đã chốt | Chạy lại được trên máy khác |
| T12 | Chạy dev | **`uvicorn app.main:app`** (kèm `run.ps1` / `run.bat`) | Đã chốt | Một lệnh, không Docker; người dùng không cần biết lệnh |
| T13 | Múi giờ | **Asia/Saigon** | Đã chốt | Ngày phân tích tính theo giờ Việt Nam; `tzdata` bù cho Windows |
| T14 | `random_state` của K-Means | **42** | Đã chốt | Chạy hai lần ra cùng kết quả; ghi lại để tái lập |
| T15 | Nơi đăng web công khai | **Render, Python runtime, `render.yaml`** | Đã chốt | Có ổ đĩa thật (dù gói free là đĩa tạm), chạy được Python + SQLite + scikit-learn, miễn phí. Vercel bị loại vì không có ổ đĩa ghi và function giới hạn 250 MB — xem KI-15 |
| T16 | Tự nạp dữ liệu mẫu khi CSDL trống | **`RFM_NAP_DEMO=1`** (mặc định trên hosting) | Đã chốt | Gói free dùng đĩa tạm: mỗi lần khởi động lại, người xem vẫn thấy hai kỳ mẫu thay vì màn hình trắng |

## 2. Đã kiểm chứng trên máy phát triển

Chạy thật ngày 2026-12-08 (Windows, Python 3.14.5):

| Hạng mục | Kết quả |
|---|---|
| Python | 3.14.5 |
| `fastapi` | 0.165.2 (kèm `starlette`, `pydantic 2.14.4`) |
| `uvicorn` | 0.56.0 |
| `openpyxl` | 3.1.5 |
| `scikit-learn` | 1.9.1 (kèm numpy 2.5.5, scipy 1.18.1) |
| `xlrd` | 2.0.2 — đọc được file `.xls` cũ |
| `pytest` | chạy 70 test, xanh toàn bộ |
| Playwright | 1.5x + Chromium — chụp ảnh 7 màn, không lỗi console |

> Python 3.14 khá mới nhưng đã kiểm chứng là cài được toàn bộ thư viện cần thiết. Nếu `pip install` lỗi ở máy khác, hạ xuống Python 3.12 trong một venv riêng thay vì đổi toàn bộ stack.

## 3. Kiến trúc

```
┌──────────────────────────────────────┐
│  Giao diện (7 màn)                   │  HTML/CSS/JS thuần, không build
│  web/index.html · styles.css · app.js│
└──────────────────┬───────────────────┘
                   │  HTTP + JSON (same origin)
                   ▼
┌──────────────────────────────────────┐
│  FastAPI (app/)                      │
│  ├── api/        endpoint            │
│  ├── services/   nghiệp vụ           │
│  ├── config.py   cấu hình, hằng số   │
│  ├── db.py       schema SQLite       │
│  └── loi.py      lỗi có mã           │
└───────┬──────────────────┬───────────┘
        ▼                  ▼
   SQLite (app.db)     data/uploads/       data/tmp/
   kỳ, nhóm, RFM,      file gốc từng kỳ    file tạm bước kiểm tra
   dòng bị loại
```

Hình dạng thư mục thực tế:

```
UandI-RFM-web/
├── app/
│   ├── main.py              # FastAPI, mount giao diện, xử lý lỗi, nạp nóng sklearn
│   ├── config.py            # đường dẫn, K, random_state, quy tắc làm sạch
│   ├── db.py                # kết nối SQLite + schema
│   ├── loi.py               # LoiUngDung (mã lỗi + thông báo tiếng Việt)
│   ├── services/
│   │   ├── excel_ingest.py  # đọc xlsx/xls/csv, dò tiêu đề, làm sạch
│   │   ├── rfm.py           # R/F/M + điểm 0–100
│   │   ├── clustering.py    # K-Means + đặt tên nhóm + quét K
│   │   ├── pipeline.py      # ghép bước, khách không phát sinh
│   │   ├── storage.py       # lưu/đọc kỳ, phiên bản
│   │   ├── compare.py       # so sánh hai kỳ, ma trận dịch chuyển
│   │   └── export_excel.py  # xuất kết quả, so sánh, file mẫu
│   └── api/
│       ├── ky.py            # đọc kết quả, so sánh, xuất file
│       └── tai_lieu.py      # tải lên, kiểm tra, xác nhận, mẫu Excel
├── web/                     # giao diện
├── tests/                   # pytest
├── tools/                   # seed demo, kiểm tra giao diện, chạy nhanh pipeline
├── data/                    # workbook mẫu gốc + file tải lên
├── docs/                    # bộ tài liệu này
├── requirements.txt         # thư viện chạy
└── run.ps1 / run.bat        # khởi động cho người dùng cuối
```

## 4. Nguyên tắc kỹ thuật

1. **Mọi con số đến từ dữ liệu hoặc fixture.** Không có nhánh code trả số cứng để "cho đủ màn hình".
2. **Nghiệp vụ nằm ở service, endpoint chỉ nhận và trả.** Nhờ vậy test gọi thẳng service được, không phải dựng HTTP.
3. **Không sửa file Excel gốc.** Đọc ra, tính trong bộ nhớ, ghi kết quả vào SQLite và lưu bản sao file gốc.
4. **Lỗi trả về dạng có mã**, client dịch sang tiếng Việt. Không trả stack trace cho người dùng.
5. **Chạy hai lần phải ra cùng một kết quả** với cùng dữ liệu — mọi yếu tố ngẫu nhiên phải có seed cố định.
6. **Không ghi đè kết quả cũ.** Mỗi lần chạy lại một kỳ là một phiên bản mới, trừ khi người dùng chọn thay thế.

## 5. Điểm khác so với bản đề xuất ban đầu

| Hạng mục | Ban đầu | Thực tế | Lý do |
|---|---|---|---|
| T5 | Đề xuất SQLite | Đã chốt SQLite | Một máy, một người dùng, cài đặt bằng 0 |
| T6 | Đề xuất SQLModel hoặc SQL thuần | SQL thuần | Bảng ít, truy vấn rõ ràng, ít phụ thuộc |
| T7 | Cần chốt (HTML thuần hay React) | HTML/CSS/JS thuần | Không cần build, chạy được ngay trên máy người dùng |
| T8 | Đề xuất Chart.js nhúng cục bộ | SVG tự vẽ | Tránh tải thêm tệp, biểu đồ chỉ 2 loại đơn giản |
| T14 | Cần chốt seed | 42 | Đủ để tái lập; ghi rõ trong mã và tài liệu |
| — | Không có bước xem trước khi lưu | Có bước kiểm tra → xác nhận | Yêu cầu nghiệp vụ: phải thấy kết quả làm sạch trước khi ghi |
