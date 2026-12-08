# Giai đoạn 1 — Lõi tính toán (đã thực hiện)

> Bản ghi việc đã làm của GĐ 1, đối chiếu `04_ROADMAP.md` mục 3.
> Chạy lại toàn bộ: `python -m pytest -q` → 70 passed.

## 1. Đọc và làm sạch — `app/services/excel_ingest.py`

- [x] Dò dòng tiêu đề theo tên cột bắt buộc, không hard-code số dòng — kiểm chứng: `pytest -k tieu_de`
- [x] Bỏ dòng `Tổng cộng` ở cuối sheet — kiểm chứng: `pytest -k tong_cong`
- [x] Sáu quy tắc làm sạch (sai kỳ, đơn chưa hoàn tất, ngoài khoảng thời gian, trùng mã vận đơn, thiếu/sai số liệu, mã nội bộ) — kiểm chứng: `pytest tests/test_cleaning.py`
- [x] Trả bảng đếm số dòng bị loại theo từng lý do — kiểm chứng: `pytest -k ly_do`
- [x] Lỗi `FILE_THIEU_COT` nêu đúng tên cột thiếu (tiếng Việt) — kiểm chứng: `pytest -k thieu_cot`
- [x] Lỗi `FILE_SAI_DINH_DANG` / `FILE_RONG` / `FILE_SAI_KY` / `DU_LIEU_KHONG_HOP_LE` — kiểm chứng: `pytest tests/test_cleaning.py`
- [x] Đọc được `.xlsx`, `.xls` (qua `xlrd`), `.csv` (tự dò bảng mã và dấu phân cách) — kiểm chứng: `pytest -k csv`; thử tay `.xls` sinh bằng `xlwt`
- [x] Đọc số kiểu Việt Nam (`1.150.700.000`, `1,150,700`, `… đ`) và ngày (`yyyy-mm-dd`, `dd/mm/yyyy`, serial Excel) — kiểm chứng: `pytest -k doc_so`, `pytest -k doc_ngay`
- [x] Test vàng: 441 dòng thô → 420 hợp lệ → 21 bị loại → 100 khách — kiểm chứng: `pytest -k khop_so_vang`

## 2. RFM và điểm 0–100 — `app/services/rfm.py`

- [x] Gộp theo mã khách: R = ngày, F = số lô, M = tổng doanh thu — kiểm chứng: `pytest -k rfm_khop_so_vang`
- [x] Bốn công thức điểm, M dùng `ln` tự nhiên, R dùng phép nghịch — kiểm chứng: `pytest -k diem_0_100`
- [x] Tổng doanh thu 31.940.000.000 đ; KH001 = 5 / 7 / 1.150.700.000; điểm 98,7 / 85,7 / 100,0 → 94,6 — kiểm chứng: `pytest tests/test_pipeline.py`
- [x] 100 khách khớp từng dòng R/F/M với `golden.json` — kiểm chứng: `pytest -k tung_khach`

## 3. Phân cụm — `app/services/clustering.py`

- [x] Chốt đặc trưng **3 điểm 0–100 + z-score**, `random_state = 42` (KI-05) — kiểm chứng: `docs/03` mục 5.1–5.2
- [x] KMeans `k-means++`, `n_init=10`, gán tên nhóm theo M trung bình giảm dần — kiểm chứng: `pytest -k dung_tong_va_ten_nhom`
- [x] Quét K=2..6, trả WCSS + Silhouette, WCSS giảm dần — kiểm chứng: `pytest -k quet_k`
- [x] Cỡ nhóm 12/28/28/32 và ARI ≥ 0,90 so với nhãn workbook — kiểm chứng: `pytest -k ari`
- [x] Chạy hai lần ra cùng kết quả — kiểm chứng: `pytest -k tat_dinh`
- [x] Báo lỗi rõ khi không đủ khách / không đủ mức điểm để chia K cụm — kiểm chứng: `pytest -k qua_it_khach`

## 4. So sánh hai kỳ — `app/services/compare.py`

- [x] Không còn phụ thuộc cột Q1 của workbook: hai kỳ đều là kỳ đã import — kiểm chứng: `pytest tests/test_compare.py`
- [x] Ma trận dịch chuyển 4×4, lập lại phân nhóm với K=4 cho cả hai kỳ — kiểm chứng: `pytest -k ma_tran`, `pytest -k canh_bao_khi_mot_ky_dung_k_khac_4`
- [x] Chỉ đối chiếu khách có mã ở cả hai kỳ; khách một kỳ ghi riêng — kiểm chứng: `pytest -k chi_doi_chieu`
- [x] Định nghĩa thăng/tụt hạng theo hạng M (KI-06) — kiểm chứng: `pytest -k danh_sach_doi_nhom`, `docs/03` mục 7.1

## Ghi chú

- Tên module `comparison.py` trong bản đề xuất đổi thành `compare.py`; `pipeline.py` được thêm để ghép các bước và tìm khách không phát sinh.
- Cỡ nhóm của sản phẩm lệch 1 khách so với workbook ở hai nhóm giữa — đúng như dự đoán ở KI-05, đã ghi lại trong `03` mục 5.2 và 6.1.
