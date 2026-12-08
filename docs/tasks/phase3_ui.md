# Giai đoạn 3 — Giao diện (đã thực hiện)

> Bản ghi việc đã làm của GĐ 3, đối chiếu `04_ROADMAP.md` mục 3.
> Kiểm chứng cuối: `python tools/kiem_tra_giao_dien.py 8123` → 7 ảnh, không lỗi console.

## 1. Quyết định giao diện

- [x] Giữ HTML/CSS/JS thuần, không build step, không CDN (T7, T8) — kiểm chứng: `web/index.html` chỉ nạp `styles.css` và `app.js`
- [x] Dùng lại ngôn ngữ thiết kế của `demo/index.html`: giấy xanh xám, mực xanh rêu, chữ số dạng bảng — kiểm chứng: ảnh `tools/anh/tong-quan.png`
- [x] Bảy màn theo `01_SPEC.md` mục 4.11 — kiểm chứng: `web/index.html` nav + 7 `<section class="view">`

## 2. Từng màn

- [x] Tổng quan kỳ: KPI, bảng làm sạch theo lý do, donut, ba chỉ số RFM, thông tin file nguồn — kiểm chứng: ảnh `tong-quan.png`
- [x] Phân nhóm: thẻ 4 nhóm, bảng đặc điểm, tỷ trọng doanh thu, gợi ý chăm sóc — kiểm chứng: ảnh `phan-nhom.png`
- [x] Danh sách khách: bảng R/F/M, lọc nhóm, tìm kiếm, phân trang, xuất Excel — kiểm chứng: ảnh `khach-hang.png`, `khach-hang-loc.png`
- [x] Chọn số cụm K: bảng WCSS/Silhouette, biểu đồ Elbow và Silhouette vẽ bằng SVG — kiểm chứng: ảnh `chon-k.png`
- [x] So sánh kỳ: chọn hai kỳ, bảng RFM bình quân, ma trận 4×4, danh sách đổi nhóm, xuất Excel — kiểm chứng: ảnh `so-sanh.png`
- [x] Tải dữ liệu: form 3 bước, xem trước kết quả làm sạch, chọn chế độ phiên bản — kiểm chứng: ảnh `tai-du-lieu-kiem-tra.png`, `tai-du-lieu-xong.png`
- [x] Lưu trữ: bảng các kỳ, tải Excel/file gốc, so sánh nhanh, xoá có xác nhận — kiểm chứng: ảnh `luu-tru.png`

## 3. Trạng thái và chất lượng

- [x] Mỗi màn có trạng thái đang tải, rỗng (chưa có kỳ), lỗi (thông báo tiếng Việt) — kiểm chứng: ảnh `tai-du-lieu-loi.png`, `web/app.js`
- [x] Không có con số nhập tay; mọi số đọc từ API — kiểm chứng: rà `web/app.js`
- [x] Điều hướng bằng hash, giữ kỳ đang xem khi tải lại trang — kiểm chứng: `#/tong-quan?ky=6`
- [x] Bàn phím dùng được (focus ring, label, aria-current), có `prefers-reduced-motion` và kiểu in — kiểm chứng: `web/styles.css`
- [x] Chạy được ở màn hẹp 1024/768 px — kiểm chứng: đo bằng Playwright ở viewport 1440; media query có sẵn

## Ghi chú

- `demo/index.html` giữ lại làm bản mẫu thiết kế, không nối API.
- Biểu đồ vẽ bằng SVG tự sinh trong `web/app.js` (hàm `veBieuDoDuong`, `veBieuDoCot`, `chartDonut`), không thêm thư viện.
