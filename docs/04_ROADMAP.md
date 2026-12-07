# 04 — Lộ trình phát triển

> Chia dự án thành 5 giai đoạn. Mỗi giai đoạn có **checklist tiêu chí hoàn thiện**: tick hết mới chuyển giai đoạn.
> Tiến độ tổng hợp tự cập nhật bởi `python docs/tools/progress.py --write`.
> Quy ước: **[CB]** bắt buộc để bảo vệ · **[NC]** làm sau nếu còn thời gian.

## 1. Quy tắc lộ trình

1. **Số vàng trước, giao diện sau.** Không làm màn hình khi phép tính chưa khớp `golden.json`.
2. **Giai đoạn sau không bắt đầu khi giai đoạn trước còn mục chưa tick,** trừ mục đánh dấu `[NC]`.
3. **Việc nhỏ xen kẽ được**, miễn là không mở thêm màn hình mới ngoài 5 màn đã có.
4. **Mâu thuẫn tài liệu phải xử lý ở GĐ 0**, không mang sang GĐ 1.

## 2. Tổng quan

| GĐ | Tên | Nội dung | Phụ thuộc |
|---|---|---|---|
| 0 | Khung dự án | Repo, bộ tài liệu, fixture, script kiểm tra, venv | — |
| 1 | Lõi tính toán | Đọc Excel → làm sạch → RFM → điểm 0–100 → K-Means; test vàng | GĐ 0 |
| 2 | API và lưu kỳ | FastAPI, SQLite, các endpoint đọc kết quả | GĐ 1 |
| 3 | Giao diện | Nối 5 màn hiện có vào API, bỏ dữ liệu mock | GĐ 2 |
| 4 | Đăng nhập, xuất Excel | Tài khoản theo vai trò, phân quyền dữ liệu, xuất `.xlsx` | GĐ 3 |

> **Rủi ro cao nhất:** GĐ 1. Nếu phép tính không khớp số vàng thì mọi thứ phía sau đều vô nghĩa. Dành thời gian ở đây.

---

## 3. Chi tiết từng giai đoạn

### Giai đoạn 0 — Khung dự án

**Mục tiêu:** ai clone repo về cũng chạy được, và bộ tài liệu là nguồn chuẩn duy nhất.
**Phụ thuộc:** không.

- [x] Repo git khởi tạo, nhánh `main`, có `.gitignore` (Python, Node, DB, `.env`)
- [x] Bộ tài liệu `docs/00`–`06` + `AGENTS.md`
- [x] `docs/fixtures/golden.json` sinh từ workbook, có `sha256` nguồn
- [x] `docs/tools/verify_golden.py` kiểm tra workbook còn khớp fixture
- [x] `docs/tools/progress.py` đếm checklist và cập nhật bảng tiến độ
- [x] Ba tệp `.txt` gốc chuyển vào `docs/nguon/`
- [ ] `requirements.txt` (fastapi, uvicorn, openpyxl, scikit-learn, pytest)
- [ ] `.env.example` + `app/config.py` đọc cấu hình
- [ ] Khung `app/` chạy được: `uvicorn app.main:app` trả `{"ok": true}` ở `/health`
- [ ] `README.md` hướng dẫn chạy từ đầu trên máy mới
- [ ] Chốt 4 mâu thuẫn KI-01…KI-04 ở `06_KNOWN_ISSUES.md`

**Xong khi:** máy sạch clone repo, chạy theo README, `/health` trả 200, `verify_golden.py` PASS.

---

### Giai đoạn 1 — Lõi tính toán

**Mục tiêu:** từ file Excel mẫu ra đúng toàn bộ số vàng, kiểm chứng bằng `pytest`.
**Phụ thuộc:** GĐ 0.

**1.1. Đọc và làm sạch** — [CB]
- [ ] Dò dòng tiêu đề theo tên cột, không hard-code số dòng
- [ ] Bỏ dòng `Tổng cộng` cuối sheet
- [ ] Áp 4 quy tắc làm sạch ở `03_DATA_CONTRACT.md` mục 2.1
- [ ] Trả về bảng đếm số dòng bị loại theo từng lý do
- [ ] Chặn file thiếu cột bắt buộc, báo tên cột thiếu bằng tiếng Việt
- [ ] Test: 441 dòng thô → 420 hợp lệ, 21 bị loại, 100 khách

**1.2. Tính RFM** — [CB]
- [ ] Gộp theo `Mã khách hàng`, tính R/F/M theo ngày phân tích
- [ ] Tính điểm 0–100 theo đúng 4 công thức đã kiểm chứng
- [ ] Test: 100 khách, tổng 31.940.000.000 đ; KH001 = (5 / 7 / 1.150.700.000)
- [ ] Test: điểm của KH001 = 98,7 / 85,7 / 100,0 → tổng hợp 94,6

**1.3. Phân cụm** — [CB]
- [ ] Chốt đặc trưng và `random_state` (KI-05)
- [ ] Chạy K-Means K=4, gán tên nhóm động theo M giảm dần
- [ ] Quét K=2..6, tính WCSS và Silhouette
- [ ] Test: cỡ nhóm khớp fixture 12/28/27/33 (hoặc giá trị chốt lại)
- [ ] Test: chạy hai lần ra cùng kết quả (tính tất định)

**1.4. Kỳ trước** — [CB]
- [ ] Đọc được cột Q1 (nhóm kỳ trước, R/F/M Q1) từ sheet`RFM_Phan_Nhom_Q2`
- [ ] Tính ma trận dịch chuyển 4 nhóm
- [ ] Chốt định nghĩa Thăng hạng / Tụt hạng (KI-06) rồi tính lại

**Xong khi:** `pytest -q` xanh; 100% khách trong fixture khớp R/F/M; cỡ nhóm khớp.

---

### Giai đoạn 2 — API và lưu kỳ

**Mục tiêu:** giao diện lấy được dữ liệu thật qua HTTP; mỗi kỳ lưu riêng, không ghi đè.
**Phụ thuộc:** GĐ 1.

- [ ] Bảng SQLite theo schema `03_DATA_CONTRACT.md` mục 8
- [ ] `POST /api/ky/import` nhận file, chạy pipeline, lưu kỳ mới
- [ ] `GET /api/ky` danh sách kỳ
- [ ] `GET /api/ky/{id}/tong-quan` chỉ tiêu tổng hợp + bảng 4 nhóm
- [ ] `GET /api/ky/{id}/khach-hang` lọc theo nhóm, tìm kiếm, phân trang
- [ ] `GET /api/ky/{id}/so-sanh` so sánh với kỳ liền trước + ma trận dịch chuyển
- [ ] `GET /api/ky/{id}/quyet-dinh-k` bảng WCSS/Silhouette K=2..6
- [ ] Mã lỗi theo `05_API_CONTRACT.md`
- [ ] Test tích hợp: import file mẫu rồi đọc lại đúng số vàng

**Xong khi:** import file mẫu qua HTTP, đọc lại bằng `curl` thấy đúng 100 khách và 31,94 tỷ.

---

### Giai đoạn 3 — Giao diện

**Mục tiêu:** 5 màn hiện có hiển thị dữ liệu thật thay cho mock.
**Phụ thuộc:** GĐ 2.

- [ ] Đổi nhãn toàn bộ từ Q3/2026 sang **Q2/2026** (kỳ 01/04 – 30/06, ngày phân tích 30/06/2026)
- [ ] Màn Tổng quan: số liệu từ `/tong-quan`
- [ ] Màn Phân nhóm: bảng 4 nhóm + 2 biểu đồ từ `/tong-quan`
- [ ] Màn Danh sách khách: bảng, lọc nhóm, tìm kiếm từ `/khach-hang`
- [ ] Màn Chọn K: bảng WCSS/Silhouette + 2 biểu đồ từ `/quyet-dinh-k`
- [ ] Màn So sánh kỳ: bảng điểm 0–100 + ma trận + danh sách đổi nhóm từ `/so-sanh`
- [ ] Mọi màn có đủ trạng thái **đang tải / rỗng / lỗi**
- [ ] Không còn con số nào nhập tay trong `demo/`
- [ ] Kiểm chứng trên trình duyệt thật, chụp màn hình từng màn

**Xong khi:** mở web, mọi con số khớp `golden.json`; rút mạng hoặc chưa import kỳ thì hiện thông báo rõ ràng.

---

### Giai đoạn 4 — Đăng nhập, xuất Excel

**Mục tiêu:** mỗi nhân viên đăng nhập bằng tài khoản riêng, chỉ thấy khách mình phụ trách; xuất được Excel.
**Phụ thuộc:** GĐ 3.

- [ ] Chốt cơ chế đăng nhập (T9: session cookie hay JWT)
- [ ] Bảng `nguoi_dung`, `phien`; mật khẩu băm `scrypt` (hoặc bcrypt)
- [ ] `POST /api/auth/login`, `POST /api/auth/logout`, `GET /api/auth/me`
- [ ] Lọc dữ liệu theo vai trò: nhân viên chỉ thấy khách mình phụ trách
- [ ] Trang đăng nhập + chặn route khi chưa đăng nhập
- [ ] Nút **Xuất Excel** đủ cột theo quy định sheet `Tham_Chieu_K3_K5_Xuat_DL`
- [ ] Kiểm tra file xuất mở được bằng Excel, số dòng và tổng doanh thu khớp
- [ ] [NC] Ô ghi phản hồi chăm sóc, gắn với khách và nhân viên
- [ ] [NC] In / xuất PDF báo cáo tổng hợp

**Xong khi:** hai tài khoản khác vai trò đăng nhập thấy hai phạm vi dữ liệu khác nhau; file Excel xuất ra mở được và đúng số.

---

## 4. Mốc

| Mốc | Điều kiện | Giai đoạn |
|---|---|---|
| **Mốc 1 — Số đúng** | `pytest` xanh, mọi con số khớp `golden.json` | cuối GĐ 1 |
| **Mốc 2 — Web chạy thật** | 5 màn hiển thị dữ liệu thật, không còn mock | cuối GĐ 3 |
| **Mốc 3 — Đủ để bảo vệ** | Mốc 2 + đăng nhập theo vai trò + xuất Excel | cuối GĐ 4 |
