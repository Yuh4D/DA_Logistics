# Giai đoạn 0 — Khung dự án

> Phân rã từ [`04_ROADMAP.md`](../04_ROADMAP.md) mục 3, Giai đoạn 0.
> **Mục tiêu:** ai clone repo về cũng chạy được; bộ tài liệu là nguồn chuẩn duy nhất.
> **Phụ thuộc:** không.
> **Trạng thái:** đang làm.

## 1. Phạm vi

Dựng hạ tầng tối thiểu để Giai đoạn 1 có chỗ viết code: repo, thư viện, cấu hình, khung ứng dụng rỗng, và bộ công cụ kiểm tra tài liệu.

**Ngoài phạm vi:** bất kỳ phép tính RFM nào, bất kỳ endpoint nào ngoài `/health`, bất kỳ thay đổi giao diện nào.

## 2. Việc cần làm

### 2.1. Kho mã và tài liệu

- [x] `git init`, nhánh `main`, `.gitignore` (Python, Node, DB, `.env`, `_tmp/`)
- [x] `AGENTS.md` — thứ tự đọc, luật cập nhật tài liệu, quy ước commit
- [x] `docs/00_INDEX.md` … `docs/06_KNOWN_ISSUES.md`
- [x] `docs/nguon/` chứa ba tệp `.txt` gốc
- [x] `docs/fixtures/golden.json` sinh từ workbook, kèm `sha256` nguồn
- [x] `docs/tools/verify_golden.py`
- [x] `docs/tools/progress.py`

### 2.2. Môi trường chạy

- [ ] `requirements.txt` ghim phiên bản: `fastapi`, `uvicorn[standard]`, `openpyxl`, `scikit-learn`, `pytest`, `httpx`
- [ ] `.env.example` với `APP_DB`, `APP_HOST`, `APP_PORT`, `SECRET_KEY`
- [ ] `app/config.py` đọc biến môi trường, có giá trị mặc định chạy được ngay
- [ ] `app/main.py` tạo `FastAPI()`, có `GET /health`
- [ ] `README.md`: cài Python → tạo venv → `pip install -r requirements.txt` → `uvicorn` → mở `http://127.0.0.1:8000/health`

### 2.3. Chốt mâu thuẫn tài liệu

Bốn mục dưới đây phải có quyết định ghi vào `docs/06_KNOWN_ISSUES.md` (đổi mức BLOCKER thành đã xử lý) trước khi sang GĐ 1:

- [ ] KI-01: chốt bảng 4 nhóm lấy theo báo cáo hay theo workbook
- [ ] KI-02: chốt có sinh lại file mẫu cho đủ 4 loại lỗi hay không
- [ ] KI-03: chốt con số khách hàng thô (108 hay 119)
- [ ] KI-04: chốt theo dõi 3 khách hay 21 khách
- [ ] KI-05: chốt đặc trưng phân cụm + `random_state`

## 3. Cách kiểm chứng

```powershell
# 1. Clone sạch chạy được
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload
# mở http://127.0.0.1:8000/health → 200 {"ok": true}

# 2. Số vàng còn khớp
python docs/tools/verify_golden.py

# 3. Tiến độ đọc được
python docs/tools/progress.py
```

**Điều kiện xong:** ba lệnh trên đều xanh, không lệnh nào cần sửa tay.

## 4. Rủi ro

| Rủi ro | Cách tránh |
|---|---|
| Cài thư viện lỗi trên Python 3.14 | Đã kiểm chứng cài được; nếu vẫn lỗi thì tạo venv Python 3.12 riêng, không đổi stack |
| Bốn mâu thuẫn bị bỏ qua rồi code theo báo cáo cũ | GĐ 1 không được bắt đầu khi KI-01…KI-05 còn `Cần chốt` |
