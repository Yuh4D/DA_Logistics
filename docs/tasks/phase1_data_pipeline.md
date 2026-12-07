# Giai đoạn 1 — Lõi tính toán

> Phân rã từ [`04_ROADMAP.md`](../04_ROADMAP.md) mục 3, Giai đoạn 1.
> **Mục tiêu:** từ file Excel mẫu ra đúng toàn bộ số vàng, kiểm chứng bằng `pytest`.
> **Phụ thuộc:** Giai đoạn 0 đã xong.
> **Trạng thái:** chưa bắt đầu.

Đây là giai đoạn **rủi ro cao nhất**: nếu phép tính không khớp `docs/fixtures/golden.json` thì mọi thứ phía sau vô nghĩa.

## 1. Phạm vi

Bốn module thuần nghiệp vụ, không HTTP, không giao diện:

| Module | Trách nhiệm |
|---|---|
| `app/services/excel_ingest.py` | Đọc `.xlsx` → bảng giao dịch sạch + bảng đếm lý do loại |
| `app/services/rfm.py` | Gộp theo khách → R/F/M → điểm 0–100 → điểm tổng hợp |
| `app/services/clustering.py` | Chuẩn hoá → KMeans → gán tên nhóm động → WCSS/Silhouette cho K=2..6 |
| `app/services/comparison.py` | Đọc cột Q1 → ma trận dịch chuyển → danh sách đổi nhóm |

**Ngoài phạm vi:** FastAPI, SQLite, bất kỳ thay đổi nào ở `demo/`.

## 2. Việc cần làm

### 2.1. Đọc và làm sạch

- [ ] `doc_workbook(duong_dan: Path) -> KetQuaLamSach` — tìm dòng tiêu đề bằng cách dò tên cột bắt buộc
- [ ] Bỏ dòng tổng cộng ở cuối (`Mã khách hàng == "Tổng cộng"`)
- [ ] Áp 4 quy tắc ở `03_DATA_CONTRACT.md` mục 2.1, mỗi dòng chỉ tính ở lý do đầu tiên khớp
- [ ] Trả `KetQuaLamSach(giao_dich: list[GiaoDich], theo_ly_do: dict[str, int], so_khach: int)`
- [ ] Lỗi `FILE_THIEU_COT` kèm danh sách cột thiếu
- [ ] Lỗi `FILE_SAI_DINH_DANG` khi không mở được file
- [ ] Lỗi `FILE_RONG` khi không có dòng dữ liệu

**Test**
- [ ] `test_doc_duoc_file_mau`: đọc workbook → 441 dòng thô, 420 hợp lệ, 21 bị loại
- [ ] `test_so_khach_phan_cum`: 100 khách
- [ ] `test_bo_dong_tong_cong`: bảng kết quả không chứa mã `Tổng cộng`
- [ ] `test_thieu_cot`: file thiếu cột `Doanh thu thuần` → ném `FILE_THIEU_COT` nêu đúng tên cột
- [ ] `test_dong_trung_ma_van_don`: tạo file giả có 2 dòng cùng mã vận đơn → chỉ còn 1
- [ ] `test_doanh_thu_khong_hop_le`: doanh thu âm hoặc 0 → bị loại, đếm đúng lý do

### 2.2. RFM và điểm 0–100

- [ ] `tinh_rfm(giao_dich, ngay_phan_tich) -> list[ChiSoKhach]` — gộp theo mã, R = ngày, F = số lô, M = đồng
- [ ] `tinh_diem(chi_so) -> list[ChiSoKhach]` — 4 công thức ở `03_DATA_CONTRACT.md` mục 4
- [ ] Dùng `ln` tự nhiên, không phải log10
- [ ] R dùng phép nghịch; F, M dùng phép thuận

**Test**
- [ ] `test_tong_doanh_thu`: `sum(m) == 31_940_000_000`
- [ ] `test_kh001`: R=5, F=7, M=1_150_700_000
- [ ] `test_diem_kh001`: 98,7 / 85,7 / 100,0 → tổng hợp 94,6 (sai số ≤ 0,1)
- [ ] `test_diem_trong_khoang`: mọi điểm nằm trong `[0, 100]`
- [ ] `test_khop_fixture`: 100 khách, so từng dòng R/F/M với `golden.json`

### 2.3. Phân cụm

- [ ] Chốt đặc trưng + `random_state` (KI-05), ghi vào `02_TECH_DECISIONS.md`
- [ ] `phan_cum(chi_so, k) -> list[Nhom]` — chuẩn hoá, KMeans `k-means++`, `n_init=10`, seed cố định
- [ ] `dat_ten_nhom(nhom) -> list[Nhom]` — sắp theo M trung bình giảm dần, gán tên theo bảng quy tắc
- [ ] `quyet_dinh_k(chi_so, k_min=2, k_max=6) -> list[ChiSoK]` — trả WCSS và Silhouette cho từng K
- [ ] Với K ngoài 3/4/5: nhãn trung tính `Nhóm 1..K`, không ép bộ tên cố định

**Test**
- [ ] `test_co_nhom_khop`: cỡ 4 nhóm khớp fixture
- [ ] `test_ari`: ARI so với nhãn trong fixture ≥ 0,90 (theo KI-05)
- [ ] `test_tat_dinh`: chạy `phan_cum` hai lần ra cùng nhãn từng khách
- [ ] `test_dat_ten_theo_m`: nhóm hạng 1 có M trung bình cao nhất
- [ ] `test_k_3_5`: K=3 và K=5 chạy được, số nhóm đúng, không lỗi

### 2.4. Kỳ trước và so sánh

- [ ] Đọc cột `Nhóm kỳ trước (Q1)`, `Q1 - R/F/M` từ sheet `RFM_Phan_Nhom_Q2`
- [ ] `ma_tran_dich_chuyen(q1, q2) -> MaTran` — hàng Q1, cột Q2, kèm dòng "Không phát sinh"
- [ ] Chốt định nghĩa Thăng hạng / Tụt hạng (KI-06), ghi vào `03_DATA_CONTRACT.md` mục 7
- [ ] `danh_sach_doi_nhom(...)` trả khách đổi nhóm kèm nhóm hai kỳ

**Test**
- [ ] `test_ma_tran_tong`: tổng ma trận có dòng "Không phát sinh" = 100
- [ ] `test_ma_tran_cheo`: ô chéo (giữ nguyên) + đổi nhóm = 100
- [ ] `test_dinh_nghia_thang_hang`: số khách thăng hạng tính theo định nghĩa đã chốt

## 3. Cách kiểm chứng

```powershell
pytest -q
python docs/tools/verify_golden.py
```

Kết quả mong đợi: `pytest` xanh toàn bộ; `verify_golden.py` PASS.

## 4. Ghi chú

- Fixture chứa 100 dòng khách hàng — test nên tham số hoá theo fixture, không chép tay số vào test.
- Nếu phải sửa một con số vàng, sửa **fixture** rồi chạy lại, không sửa rải rác trong test.
- Không thêm phụ thuộc ngoài `requirements.txt` ở GĐ 0 nếu không cần.
