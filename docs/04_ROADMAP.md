# 04 — Lộ trình phát triển

> Chia dự án thành 6 giai đoạn. Mỗi giai đoạn có **checklist tiêu chí hoàn thiện**: tick hết mới chuyển giai đoạn.
> Tiến độ tổng hợp tự cập nhật bởi `python docs/tools/progress.py --write`.
> Quy ước: **[CB]** bắt buộc để bảo vệ · **[NC]** làm sau nếu còn thời gian.

## 1. Quy tắc lộ trình

1. **Số vàng trước, giao diện sau.** Không làm màn hình khi phép tính chưa khớp `golden.json`.
2. **Giai đoạn sau không bắt đầu khi giai đoạn trước còn mục chưa tick,** trừ mục đánh dấu `[NC]`.
3. **Việc nhỏ xen kẽ được**, miễn là không mở thêm màn hình mới ngoài các màn đã chốt trong `01_SPEC.md`.
4. **Mâu thuẫn tài liệu phải xử lý ở GĐ 0**, không mang sang GĐ 1.
5. **Tick phải kèm bằng chứng:** lệnh đã chạy và kết quả. Không tick "đã viết xong".

## 2. Tổng quan

| GĐ | Tên | Nội dung | Phụ thuộc | Trạng thái |
|---|---|---|---|---|
| 0 | Khung dự án | Repo, bộ tài liệu, fixture, script kiểm tra, requirements | — | ✅ Xong |
| 1 | Lõi tính toán | Đọc Excel → làm sạch → RFM → điểm 0–100 → K-Means; test vàng | GĐ 0 | ✅ Xong |
| 2 | API và lưu kỳ | FastAPI, SQLite, endpoint đọc kết quả, phiên bản | GĐ 1 | ✅ Xong |
| 3 | Giao diện | 7 màn nối API, bỏ dữ liệu mock | GĐ 2 | ✅ Xong |
| 4 | Đăng nhập, xuất Excel | Đăng nhập theo vai trò, phân quyền; xuất Excel | GĐ 3 | ◐ Xuất Excel xong, đăng nhập chưa |
| 5 | Tải dữ liệu có xem trước, so sánh chọn kỳ, lịch sử | Theo yêu cầu chỉnh sửa của người dùng | GĐ 3 | ✅ Xong |

> **Rủi ro cao nhất:** GĐ 1. Nếu phép tính không khớp số vàng thì mọi thứ phía sau đều vô nghĩa. Đã xử lý xong, có test.

---

## 3. Chi tiết từng giai đoạn

### Giai đoạn 0 — Khung dự án

**Mục tiêu:** ai clone repo về cũng chạy được, và bộ tài liệu là nguồn chuẩn duy nhất.
**Phụ thuộc:** không.

- [x] Repo git khởi tạo, nhánh `main`, có `.gitignore` — kiểm chứng: `git log --oneline` có commit; `.gitignore` chặn `app.db`, `data/uploads/`
- [x] Bộ tài liệu `docs/00`–`06` + `AGENTS.md` — kiểm chứng: `python docs/tools/progress.py` đọc được 6 tệp
- [x] `docs/fixtures/golden.json` sinh từ workbook, có `sha256` nguồn — kiểm chứng: `python docs/tools/gen_golden.py`
- [x] `docs/tools/verify_golden.py` kiểm tra workbook còn khớp fixture — kiểm chứng: `python docs/tools/verify_golden.py` → PASS
- [x] `docs/tools/progress.py` đếm checklist và cập nhật bảng tiến độ — kiểm chứng: `python docs/tools/progress.py --write`
- [x] Ba tệp `.txt` gốc chuyển vào `docs/nguon/` — kiểm chứng: `docs/nguon/` có 3 tệp
- [x] `requirements.txt` (fastapi, uvicorn, openpyxl, scikit-learn, xlrd, tzdata) — kiểm chứng: `pip install -r requirements.txt` chạy được
- [x] `.env.example` không cần: cấu hình đọc biến môi trường trực tiếp trong `app/config.py` (`RFM_DB`, `RFM_DATA`, `RFM_PORT`, `RFM_MA_NOI_BO`) — kiểm chứng: `app/config.py`
- [x] Khung `app/` chạy được: `uvicorn app.main:app` trả `{"ok": true}` ở `/health` — kiểm chứng: `curl http://127.0.0.1:8000/health`
- [x] `README.md` hướng dẫn chạy từ đầu trên máy mới — kiểm chứng: README mục 1–2; `run.ps1`/`run.bat` chạy được
- [x] Chốt 4 mâu thuẫn KI-01…KI-04 — kiểm chứng: `docs/06_KNOWN_ISSUES.md` mục "Cách đã xử lý"

**Xong khi:** máy sạch clone repo, chạy theo README, `/health` trả 200, `verify_golden.py` PASS. ✅

---

### Giai đoạn 1 — Lõi tính toán

**Mục tiêu:** từ file Excel mẫu ra đúng toàn bộ số vàng, kiểm chứng bằng `pytest`.
**Phụ thuộc:** GĐ 0. **Trạng thái:** ✅ xong — `python -m pytest -q` → 70 passed.

**1.1. Đọc và làm sạch** — [CB]
- [x] Dò dòng tiêu đề theo tên cột, không hard-code số dòng — kiểm chứng: `pytest -k tieu_de`
- [x] Bỏ dòng `Tổng cộng` cuối sheet — kiểm chứng: `pytest -k tong_cong`
- [x] Áp 6 quy tắc làm sạch ở `03_DATA_CONTRACT.md` mục 2.1 — kiểm chứng: `pytest tests/test_cleaning.py` (16 test)
- [x] Trả về bảng đếm số dòng bị loại theo từng lý do — kiểm chứng: `pytest -k ly_do`
- [x] Chặn file thiếu cột bắt buộc, báo tên cột thiếu bằng tiếng Việt — kiểm chứng: `pytest -k thieu_cot`
- [x] Test: 441 dòng thô → 420 hợp lệ, 21 bị loại, 100 khách — kiểm chứng: `pytest -k khop_so_vang`
- [x] Đọc được `.xls` cũ và `.csv` — kiểm chứng: `pytest -k csv`, thử tay với file `.xls` sinh bằng `xlwt`

**1.2. Tính RFM** — [CB]
- [x] Gộp theo `Mã khách hàng`, tính R/F/M theo ngày phân tích — kiểm chứng: `pytest -k rfm_khop_so_vang`
- [x] Tính điểm 0–100 theo đúng 4 công thức đã kiểm chứng — kiểm chứng: `pytest -k diem_0_100`
- [x] Test: 100 khách, tổng 31.940.000.000 đ; KH001 = (5 / 7 / 1.150.700.000) — kiểm chứng: `pytest`
- [x] Test: điểm của KH001 = 98,7 / 85,7 / 100,0 → tổng hợp 94,6 — kiểm chứng: `pytest`

**1.3. Phân cụm** — [CB]
- [x] Chốt đặc trưng và `random_state` (KI-05) — kiểm chứng: `docs/02` T14, `docs/03` mục 5.1
- [x] Chạy K-Means K=4, gán tên nhóm động theo M giảm dần — kiểm chứng: `pytest -k dung_tong_va_ten_nhom`
- [x] Quét K=2..6, tính WCSS và Silhouette — kiểm chứng: `pytest -k quet_k`
- [x] Test: cỡ nhóm 12/28/28/32 (giá trị chốt theo seed 42) — kiểm chứng: `pytest -k ari`
- [x] Test: chạy hai lần ra cùng kết quả (tất định) — kiểm chứng: `pytest -k tat_dinh`

**1.4. Kỳ trước** — [CB]
- [x] Không phụ thuộc cột Q1 của workbook: hai kỳ đều là kỳ đã import — kiểm chứng: `pytest tests/test_compare.py`
- [x] Tính ma trận dịch chuyển 4 nhóm — kiểm chứng: `pytest -k ma_tran`
- [x] Chốt định nghĩa Thăng hạng / Tụt hạng (KI-06) rồi tính lại — kiểm chứng: `docs/03` mục 7.1, `pytest -k danh_sach_doi_nhom`

**Xong khi:** `pytest -q` xanh; 100% khách trong fixture khớp R/F/M; cỡ nhóm khớp. ✅

---

### Giai đoạn 2 — API và lưu kỳ

**Mục tiêu:** giao diện lấy được dữ liệu thật qua HTTP; mỗi kỳ lưu riêng, không ghi đè.
**Phụ thuộc:** GĐ 1. **Trạng thái:** ✅ xong — `pytest tests/test_api.py` (23 test).

- [x] Bảng SQLite theo schema `03_DATA_CONTRACT.md` mục 8 — kiểm chứng: `app/db.py`, `pytest -k xac_nhan_luu_ky`
- [x] `POST /api/tai-lieu/kiem-tra` + `/xac-nhan` nhận file, chạy pipeline, lưu kỳ — kiểm chứng: `pytest tests/test_api.py`
- [x] `GET /api/ky` danh sách kỳ (kèm phiên bản) — kiểm chứng: `pytest -k chay_lai_cung_ky`
- [x] `GET /api/ky/{id}/tong-quan` chỉ tiêu tổng hợp + bảng 4 nhóm — kiểm chứng: `pytest -k xac_nhan_luu_ky`
- [x] `GET /api/ky/{id}/khach-hang` lọc theo nhóm, tìm kiếm, phân trang — kiểm chứng: `pytest -k danh_sach_khach_hang`
- [x] `GET /api/ky/{id}/so-sanh?voi=` so sánh hai kỳ tự chọn + ma trận — kiểm chứng: `pytest -k so_sanh`
- [x] `GET /api/ky/{id}/quyet-dinh-k` bảng WCSS/Silhouette K=2..6 — kiểm chứng: `pytest -k quyet_dinh_k`
- [x] Mã lỗi theo `05_API_CONTRACT.md`, thông báo tiếng Việt — kiểm chứng: `pytest -k bao_loi`
- [x] Test tích hợp: import file mẫu rồi đọc lại đúng số vàng — kiểm chứng: `pytest tests/test_pipeline.py`
- [x] Không ghi đè: chạy lại cùng kỳ tạo phiên bản mới; thay thế chỉ khi được yêu cầu — kiểm chứng: `pytest -k phien_ban`

**Xong khi:** import file mẫu qua HTTP, đọc lại bằng `curl` thấy đúng 100 khách và 31,94 tỷ. ✅

---

### Giai đoạn 3 — Giao diện

**Mục tiêu:** các màn hiển thị dữ liệu thật thay cho mock.
**Phụ thuộc:** GĐ 2. **Trạng thái:** ✅ xong — `python tools/kiem_tra_giao_dien.py 8123` không lỗi console, ảnh ở `tools/anh/`.

- [x] Không còn kỳ cứng: tên kỳ, ngày, K đọc từ API — kiểm chứng: ảnh `tools/anh/tong-quan.png`
- [x] Màn Tổng quan: số liệu từ `/tong-quan` — kiểm chứng: ảnh + `pytest -k xac_nhan_luu_ky`
- [x] Màn Phân nhóm: bảng nhóm + tỷ trọng doanh thu + gợi ý chăm sóc — kiểm chứng: ảnh `phan-nhom.png`
- [x] Màn Danh sách khách: bảng, lọc nhóm, tìm kiếm, phân trang — kiểm chứng: ảnh `khach-hang.png`
- [x] Màn Chọn K: bảng WCSS/Silhouette + 2 biểu đồ SVG — kiểm chứng: ảnh `chon-k.png`
- [x] Màn So sánh kỳ: chọn hai kỳ, bảng RFM, ma trận, danh sách đổi nhóm — kiểm chứng: ảnh `so-sanh.png`
- [x] Mọi màn có đủ trạng thái **đang tải / rỗng / lỗi** — kiểm chứng: ảnh `tai-du-lieu-loi.png`, mã `web/app.js`
- [x] Không còn con số nào nhập tay trong `web/` — kiểm chứng: rà `web/app.js`, mọi số đọc từ API
- [x] Kiểm chứng trên trình duyệt thật, chụp màn hình từng màn — kiểm chứng: `tools/anh/*.png`
- [x] Không phụ thuộc CDN/Internet — kiểm chứng: `web/index.html` chỉ nạp `styles.css` + `app.js` cục bộ

**Xong khi:** mở web, mọi con số khớp dữ liệu; chưa import kỳ thì hiện thông báo rõ ràng. ✅

---

### Giai đoạn 4 — Đăng nhập, xuất Excel

**Mục tiêu:** mỗi nhân viên đăng nhập bằng tài khoản riêng, chỉ thấy khách mình phụ trách; xuất được Excel.
**Phụ thuộc:** GĐ 3. **Trạng thái:** ◐ xuất Excel xong, đăng nhập chưa làm (KI-13).

- [ ] Chốt cơ chế đăng nhập (T9: session cookie hay JWT)
- [ ] Bảng `nguoi_dung`, `phien`; mật khẩu băm `scrypt`
- [ ] `POST /api/auth/login`, `POST /api/auth/logout`, `GET /api/auth/me`
- [ ] Lọc dữ liệu theo vai trò: nhân viên chỉ thấy khách mình phụ trách
- [ ] Trang đăng nhập + chặn route khi chưa đăng nhập
- [x] Nút **Xuất Excel** đủ cột theo quy định sheet `Tham_Chieu_K3_K5_Xuat_DL` — kiểm chứng: `pytest -k xuat_excel`
- [x] Kiểm tra file xuất mở được bằng Excel, số dòng và tổng doanh thu khớp — kiểm chứng: `pytest -k xuat_excel` (đọc lại bằng openpyxl)
- [x] [NC] Xuất Excel kết quả so sánh — kiểm chứng: `pytest -k xuat_excel_so_sanh`
- [ ] [NC] Ô ghi phản hồi chăm sóc, gắn với khách và nhân viên
- [ ] [NC] In / xuất PDF báo cáo tổng hợp

**Xong khi:** hai tài khoản khác vai trò thấy hai phạm vi dữ liệu khác nhau; file Excel xuất ra mở được và đúng số.
Hiện mới đạt phần "file Excel xuất ra mở được và đúng số".

---

### Giai đoạn 5 — Tải dữ liệu có xem trước, so sánh chọn kỳ, lịch sử

**Mục tiêu:** đáp ứng yêu cầu chỉnh sửa bổ sung của người dùng (mục 4.4, 4.9, 4.10 của `01_SPEC.md`).
**Phụ thuộc:** GĐ 3. **Trạng thái:** ✅ xong.

- [x] Menu có mục "Quản lý dữ liệu / Tải dữ liệu" — kiểm chứng: `web/index.html`, ảnh `tai-du-lieu.png`
- [x] Nhận `.xlsx`, `.xls`, `.csv` — kiểm chứng: `pytest -k csv`; thử tay file `.xls`
- [x] Tải được file Excel mẫu chuẩn 10 cột — kiểm chứng: `pytest -k tai_file_mau`
- [x] Khai báo kỳ + ngày bắt đầu/kết thúc/ngày chốt RFM + K — kiểm chứng: `POST /api/tai-lieu/kiem-tra` (`pytest`)
- [x] Kiểm tra cấu trúc, tên cột, định dạng trước khi xử lý — kiểm chứng: `pytest tests/test_cleaning.py`
- [x] Báo số dòng hợp lệ / không hợp lệ / trùng / thiếu dữ liệu — kiểm chứng: màn hình bước 2, `pytest -k kiem_tra_tra_ve`
- [x] Hiển thị kết quả làm sạch trước khi xác nhận — kiểm chứng: ảnh `tai-du-lieu-kiem-tra.png`
- [x] Người dùng xác nhận mới chạy RFM + K-Means và lưu kỳ — kiểm chứng: `pytest -k chua_luu`
- [x] Bảng so sánh RFM bình quân hai kỳ kèm tăng/giảm — kiểm chứng: `pytest -k trung_binh_rfm`
- [x] Chọn kỳ hiện tại và kỳ so sánh, không mặc định lấy lần gần nhất — kiểm chứng: `pytest -k so_sanh_hai_ky_tu_chon`, ảnh `so-sanh.png`
- [x] Ma trận chuyển nhóm 4×4 luôn lập lại với K=4; chỉ đối chiếu khách có ở cả hai kỳ — kiểm chứng: `pytest -k chi_doi_chieu`, `pytest -k canh_bao_khi_mot_ky_dung_k_khac_4`
- [x] Danh sách khách đổi nhóm kèm R/F/M hai kỳ — kiểm chứng: `pytest -k danh_sach_doi_nhom`
- [x] Lưu đủ: file gốc, kết quả làm sạch, R/F/M, phân nhóm, K, chỉ số tổng hợp — kiểm chứng: `pytest -k xac_nhan_luu_ky`, `pytest -k chay_lai_cung_ky`
- [x] Xem lại / tải xuống / dùng lại kết quả để so sánh — kiểm chứng: màn Lưu trữ, ảnh `luu-tru.png`
- [x] Không tự động ghi đè; có phiên bản v2, v3 hoặc chọn thay thế — kiểm chứng: `pytest -k thay_the`
- [x] Màn lịch sử các lần phân tích — kiểm chứng: ảnh `luu-tru.png`
- [x] Thông báo khi dữ liệu đầu vào sai định dạng — kiểm chứng: ảnh `tai-du-lieu-loi.png`
- [x] Dữ liệu các kỳ độc lập — kiểm chứng: xoá kỳ này không ảnh hưởng kỳ khác (`pytest -k xoa_ky`)

**Xong khi:** chạy trọn quy trình từ file lên → kết quả → so sánh hai kỳ mà không cần Excel. ✅

---

## 4. Mốc

| Mốc | Điều kiện | Giai đoạn | Trạng thái |
|---|---|---|---|
| **Mốc 1 — Số đúng** | `pytest` xanh, mọi con số khớp `golden.json` | cuối GĐ 1 | ✅ đạt |
| **Mốc 2 — Web chạy thật** | Các màn hiển thị dữ liệu thật, không còn mock | cuối GĐ 3 | ✅ đạt |
| **Mốc 3 — Đủ để bảo vệ** | Mốc 2 + đăng nhập theo vai trò + xuất Excel | cuối GĐ 4 | ◐ thiếu đăng nhập |
| **Mốc 4 — Đủ yêu cầu bổ sung** | Tải dữ liệu có xem trước, so sánh chọn kỳ, lưu trữ có phiên bản, lịch sử | cuối GĐ 5 | ✅ đạt |

## 5. Việc còn lại (theo thứ tự ưu tiên)

1. **Đăng nhập theo vai trò** (KI-13) — chặn "Mốc 3".
2. Sửa bảng số và câu chữ trong báo cáo Chương 3 theo KI-01, KI-02, KI-08.
3. Đổi 33 tên khách dạng "Công ty số N" (KI-07) nếu dùng dữ liệu mẫu để trình bày.
4. [NC] Ghi phản hồi chăm sóc; xuất PDF báo cáo tổng hợp.
