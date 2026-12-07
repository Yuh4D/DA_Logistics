# Giai đoạn 3 — Giao diện

> Phân rã từ [`04_ROADMAP.md`](../04_ROADMAP.md) mục 3, Giai đoạn 3.
> **Mục tiêu:** 5 màn hiện có hiển thị dữ liệu thật thay cho mock; không còn con số nhập tay.
> **Phụ thuộc:** Giai đoạn 2 — API đã trả đủ dữ liệu.
> **Trạng thái:** chưa bắt đầu.

## 1. Phạm vi

Sửa `demo/index.html` (hoặc chuyển sang React nếu quyết định T7 đổi) để lấy dữ liệu từ API.

**Giữ nguyên:** đúng **5 màn** đang có — Tổng quan kỳ · Phân nhóm · Danh sách khách · Chọn K · So sánh kỳ. Không thêm màn mới khi chưa được chốt trong `01_SPEC.md`.

**Ngoài phạm vi:** trang đăng nhập (GĐ 4), nút xuất Excel (GĐ 4).

## 2. Việc cần làm

### 2.1. Sửa nhãn kỳ báo cáo (KI-09)

- [ ] Đổi `Q3/2026` → **`Q2/2026`** ở mọi chỗ hiển thị
- [ ] Đổi kỳ `01/09 – 30/11/2026` → **`01/04 – 30/06/2026`**
- [ ] Đổi `Ngày phân tích 01/12/2026` → **`Ngày phân tích 30/06/2026`**
- [ ] Đổi tiêu đề màn So sánh từ `Q3/2026 với Q2/2026` → **`Q2/2026 với Q1/2026`**

### 2.2. Lớp gọi API

- [ ] `demo/api.js`: `getJson(url)`, xử lý lỗi mạng, đọc `ma_loi` để hiện thông báo tiếng Việt
- [ ] Trạng thái dùng chung: đang tải / rỗng / lỗi — hiển thị ở **mọi** khối dữ liệu
- [ ] Không còn mảng dữ liệu mock nào trong `index.html`

### 2.3. Từng màn

| Màn | Nguồn | Việc |
|---|---|---|
| Tổng quan kỳ | `/api/ky/{id}/tong-quan` | Thay 6 chỉ tiêu + bảng 4 nhóm bằng số thật; giữ nguyên bố cục |
| Phân nhóm | `/api/ky/{id}/tong-quan` | Bảng đặc điểm nhóm; 2 biểu đồ (tỷ lệ khách, tỷ trọng doanh thu) |
| Danh sách khách | `/api/ky/{id}/khach-hang` | Bảng R/F/M + nhãn nhóm; lọc theo nhóm; tìm theo mã/tên; phân trang |
| Chọn K | `/api/ky/{id}/quyet-dinh-k` | Bảng K / WCSS / Silhouette; 2 biểu đồ Elbow và Silhouette; đánh dấu K đang dùng |
| So sánh kỳ | `/api/ky/{id}/so-sanh` | Bảng điểm 0–100; ma trận dịch chuyển 4 nhóm; danh sách khách đổi nhóm |

- [ ] Bảng so sánh hiển thị **điểm 0–100** ở mức tổng quan (quyết định nghiệp vụ số 2)
- [ ] Chi tiết từng khách hiển thị **số thô** (ngày / lô / đồng)
- [ ] Ma trận dịch chuyển **4 nhóm** (quyết định nghiệp vụ số 3), có dòng "Không phát sinh"
- [ ] Khách không phát sinh hiện nhãn rõ, không bị ẩn khỏi danh sách (quyết định nghiệp vụ số 4)
- [ ] Ô gợi ý chăm sóc theo nhóm vẫn là văn bản của nhóm báo cáo, **không** gọi API sinh ra

### 2.4. Chất lượng

- [ ] Kiểm tra trên Chrome ở 3 kích thước: 1280, 1440, 1920 px
- [ ] `Ctrl+P` in được cả 5 màn, không cắt bảng
- [ ] Không có con số nào trong `index.html` khớp "may mắn" với fixture mà không qua API

## 3. Cách kiểm chứng

1. Chạy API, import file mẫu, mở `demo/index.html`.
2. Đối chiếu **từng con số** trên 5 màn với `docs/fixtures/golden.json` bằng mắt.
3. Chụp màn hình 5 màn, lưu vào `docs/screenshots/`.
4. Thử chưa import kỳ nào → mọi màn phải hiện "Chưa có kỳ nào. Tải file lên để bắt đầu." chứ không trắng trang.
5. Tắt API rồi tải lại → hiện thông báo lỗi kết nối, không treo.

**Điều kiện xong:** mọi số khớp fixture; 3 trạng thái tải/rỗng/lỗi đều hiển thị đúng; nhãn kỳ là Q2/2026.

## 4. Rủi ro

| Rủi ro | Cách tránh |
|---|---|
| Sửa nhãn sót chỗ (Q3 còn trong tiêu đề) | Tìm toàn file bằng `grep -i "Q3"` trước khi báo xong |
| Số khớp nhưng do mock còn sót | Xoá hẳn mảng mock, không comment lại |
| Bảng dài bị cắt khi in | Đặt `@media print` cho bảng cuộn |
