# Giai đoạn 0 — Khung dự án (đã thực hiện)

> Bản ghi việc đã làm của GĐ 0, đối chiếu `04_ROADMAP.md` mục 3.
> Mỗi mục kèm cách kiểm chứng đã chạy thật.

## Việc đã làm

- [x] Repo git khởi tạo, nhánh `main`, `.gitignore` chặn `app.db`, `data/uploads/`, `data/tmp/` — kiểm chứng: `git status --short`
- [x] Bộ tài liệu `docs/00`–`06` + `AGENTS.md` — kiểm chứng: `python docs/tools/progress.py` đọc được mọi tệp
- [x] `docs/fixtures/golden.json` sinh từ workbook, có `sha256` nguồn — kiểm chứng: `python docs/tools/gen_golden.py`
- [x] `docs/tools/verify_golden.py` kiểm tra workbook còn khớp fixture — kiểm chứng: `python docs/tools/verify_golden.py` → PASS
- [x] `docs/tools/progress.py` đếm checklist, ghi bảng tiến độ vào `00_INDEX.md` — kiểm chứng: `python docs/tools/progress.py --write`
- [x] Ba tệp `.txt` gốc nằm trong `docs/nguon/`, không lẫn với bộ `.md` — kiểm chứng: `Get-ChildItem docs/nguon`
- [x] `requirements.txt` + `requirements-dev.txt` — kiểm chứng: `python -m pip install -r requirements.txt` chạy được
- [x] Cấu hình bằng biến môi trường, không cần `.env`: `RFM_DB`, `RFM_DATA`, `RFM_PORT`, `RFM_MA_NOI_BO` — kiểm chứng: `app/config.py`, dùng trong `tests/conftest.py`
- [x] Khung `app/` chạy được, `/health` trả 200 — kiểm chứng: `curl http://127.0.0.1:8123/health` → `{"ok":true,...}`
- [x] `README.md` hướng dẫn chạy từ máy mới + `run.ps1`/`run.bat` — kiểm chứng: chạy `run.bat` trên máy phát triển
- [x] Chốt 4 mâu thuẫn KI-01…KI-04 — kiểm chứng: `docs/06_KNOWN_ISSUES.md` mục "Cách đã xử lý"

## Ghi chú

- Không tách nhánh riêng vì dự án một người làm; mọi thay đổi nằm trên `main`.
- Python 3.14.5 chạy được toàn bộ thư viện; ghi lại ở `02_TECH_DECISIONS.md` mục 2 để phiên sau không mất thời gian thử lại.
