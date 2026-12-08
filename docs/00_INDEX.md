# Mục lục tài liệu — U&I Logistics RFM Web

> Bộ tài liệu này là **nguồn chuẩn** của dự án. Ba tệp `.txt` trong `docs/nguon/` chỉ còn giá trị tham khảo lịch sử.
> Đọc theo thứ tự ở mục 1 trước khi bắt tay làm bất cứ việc gì.

**Dự án:** Web phân khúc khách hàng RFM + K-Means cho Phòng Kinh doanh — Công ty CP Logistics U&I.
**Mục đích:** sản phẩm minh hoạ cho khoá luận *"Phân tích thực trạng quản trị khách hàng và đề xuất mô hình phân khúc khách hàng theo RFM kết hợp K-Means"*.
**Trạng thái:** đã chạy được toàn bộ quy trình — tải file → làm sạch → RFM → K-Means → lưu kỳ → so sánh hai kỳ → xuất Excel.
**Kỳ đang có trong CSDL demo:** `Kỳ 06–08/2026` và `Kỳ 09–11/2026` (dữ liệu mẫu sinh tự động, xem README mục 8). Kỳ là do người dùng khai báo khi tải file, không cố định trong mã.

---

## 1. Thứ tự đọc

| Bước | Tệp | Trả lời câu hỏi |
|---|---|---|
| 1 | [`01_SPEC.md`](01_SPEC.md) | Làm cái gì, cho ai, phạm vi tới đâu, thế nào là xong |
| 2 | [`02_TECH_DECISIONS.md`](02_TECH_DECISIONS.md) | Dùng công nghệ gì, cái nào đã chốt, cái nào còn treo |
| 3 | [`03_DATA_CONTRACT.md`](03_DATA_CONTRACT.md) | Dữ liệu vào ra trông thế nào, tính toán theo công thức nào |
| 4 | [`04_ROADMAP.md`](04_ROADMAP.md) | Làm theo thứ tự nào, mỗi giai đoạn xong khi nào |
| 5 | [`05_API_CONTRACT.md`](05_API_CONTRACT.md) | Backend và giao diện nói chuyện với nhau qua đâu |
| 6 | [`06_KNOWN_ISSUES.md`](06_KNOWN_ISSUES.md) | Cái gì đang mâu thuẫn hoặc đang chặn |
| — | [`tasks/`](tasks/) | Việc cụ thể của từng giai đoạn |

## 2. Danh mục tài liệu

| # | Tệp | Nội dung | Trạng thái |
|---|---|---|---|
| — | [`AGENTS.md`](../AGENTS.md) | Quy ước làm việc, luật cập nhật tài liệu | Có hiệu lực |
| 00 | `00_INDEX.md` | Tệp này — mục lục và bảng tiến độ | Có hiệu lực |
| 01 | `01_SPEC.md` | Đặc tả: bối cảnh, người dùng, phạm vi CB/NC, 7 màn, tiêu chí hoàn thành | Đã chốt phạm vi |
| 02 | `02_TECH_DECISIONS.md` | Quyết định công nghệ kèm trạng thái | Đã chốt (còn T9 đăng nhập) |
| 03 | `03_DATA_CONTRACT.md` | Cột dữ liệu, quy tắc làm sạch, công thức RFM/chuẩn hoá/phân cụm, schema SQLite | Đã chốt, khớp mã |
| 04 | `04_ROADMAP.md` | 6 giai đoạn, checklist hoàn thiện từng giai đoạn | Có hiệu lực |
| 05 | `05_API_CONTRACT.md` | Endpoint, mã lỗi, ví dụ request/response | Đã triển khai |
| 06 | `06_KNOWN_ISSUES.md` | Vấn đề đang mở, phân mức BLOCKER/MAJOR/MINOR + cách đã xử lý | Có hiệu lực |
| — | `fixtures/golden.json` | Số vàng máy đọc được, sinh từ workbook | Có hiệu lực |
| — | `tools/progress.py` | Đếm checklist, cập nhật bảng tiến độ bên dưới | Có hiệu lực |
| — | `tools/verify_golden.py` | Kiểm tra workbook còn khớp số vàng | Có hiệu lực |
| — | `nguon/*.txt` | Tài liệu gốc (bản mô tả, chương 3, câu trả lời chốt) | Chỉ tham khảo |
| — | `../README.md` | Hướng dẫn chạy, luồng sử dụng, cấu trúc mã, xử lý sự cố | Có hiệu lực |

## 3. Tiến độ

<!-- TIEN-DO:START -->
| Giai đoạn | Tệp | Xong | Tổng | % |
|---|---|---:|---:|---:|
| GĐ 0 — Khung dự án | `phase0_setup.md` | 11 | 11 | 100% |
| GĐ 1 — Lõi tính toán | `phase1_data_pipeline.md` | 23 | 23 | 100% |
| GĐ 2 — API và lưu kỳ | `phase2_api.md` | 19 | 19 | 100% |
| GĐ 3 — Giao diện | `phase3_ui.md` | 15 | 15 | 100% |
| GĐ 4 — Đăng nhập, xuất Excel | `phase4_auth_export.md` | 10 | 17 | 59% |
| GĐ 5 — Tải dữ liệu, so sánh, lịch sử | `phase5_tai_du_lieu_so_sanh.md` | 23 | 23 | 100% |
| **Tổng** | | **101** | **108** | **94%** |

> Bảng này do `python docs/tools/progress.py --write` sinh ra; đừng sửa tay.
> Cập nhật lần cuối: 2026-12-08 21:52
<!-- TIEN-DO:END -->

## 4. Quy ước số liệu

- Mọi con số chuẩn nằm ở `docs/fixtures/golden.json`. Tài liệu chỉ trích dẫn, không tự đặt số mới.
- Muốn đổi số vàng (ví dụ đổi kỳ báo cáo, đổi cách phân cụm) thì phải: sửa `02`/`03` → sinh lại fixture → chạy `verify_golden.py` → sửa các tài liệu có trích dẫn số.
- Nếu tài liệu và fixture lệch nhau, **fixture thắng**; tài liệu sai thì sửa tài liệu.
