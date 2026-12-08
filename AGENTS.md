# Quy ước làm việc trong dự án này

Áp dụng cho mọi phiên làm việc (người hoặc AI) trong repo `UandI-RFM-web`.
Mục đích: giữ cho tài liệu và mã nguồn không lệch nhau, và để tiến độ kiểm tra được bằng máy.

## 1. Thứ tự đọc trước khi làm

1. `docs/00_INDEX.md` — đang ở giai đoạn nào, tài liệu nào là chuẩn.
2. `docs/01_SPEC.md` — làm cái gì, phạm vi tới đâu.
3. `docs/02_TECH_DECISIONS.md` — công nghệ nào đã chốt, cái nào còn treo.
4. `docs/06_KNOWN_ISSUES.md` — cái gì đang hỏng hoặc đang mâu thuẫn.
5. Tệp trong `docs/tasks/` ứng với giai đoạn sắp làm.

`docs/nguon/*.txt` là **tài liệu gốc tham khảo**, không phải nguồn chuẩn nữa. Khi mâu thuẫn với bộ `.md`, bộ `.md` thắng — trừ khi mâu thuẫn đó là một mục trong `06_KNOWN_ISSUES.md` chưa được chốt.

## 2. Luật cập nhật tài liệu

1. **Tài liệu trước, mã sau.** Đổi hành vi thì sửa tài liệu tương ứng trước, rồi mới code.
2. **Số liệu chỉ có một nguồn:** `docs/fixtures/golden.json`. Văn xuôi trong tài liệu phải khớp nó. Lệch → sửa tài liệu, không sửa fixture bằng tay.
3. **Không bịa số.** Mọi con số hiển thị trên web phải tính từ dữ liệu hoặc lấy từ fixture. Không có "số minh hoạ" trong mã sản phẩm.
4. **Tick kèm bằng chứng.** Mỗi mục `- [x]` phải nêu được cách kiểm chứng (lệnh đã chạy + kết quả). Không tick "đã viết xong".
5. **Quyết định treo thì ghi `Cần chốt`**, không im lặng chọn thay người dùng.

## 3. Quy ước trạng thái

| Trạng thái | Nghĩa |
|---|---|
| `Đã chốt` | Đã quyết định, không bàn lại trừ khi có lý do mới |
| `Đề xuất` | Có phương án mặc định kèm lý do, chờ xác nhận |
| `Cần chốt` | Chưa quyết định, chặn công việc phía sau |
| `HOÀN TẤT` | Checklist tick hết và đã kiểm chứng |

## 4. Quy ước commit

- Nhánh chính: `main`. Việc lớn làm trên nhánh riêng.
- Định dạng: `<loại>: <mô tả ngắn>` — `feat`, `fix`, `docs`, `test`, `refactor`, `chore`.
- Commit nhỏ, mỗi commit một việc kiểm chứng được.
- Không commit `app.db`, `.venv`, file Excel người dùng tải lên.

## 5. Trước khi báo "xong"

Chạy và dán kết quả thật:

```powershell
python docs/tools/progress.py          # tiến độ theo checklist
python docs/tools/verify_golden.py     # số vàng còn khớp workbook không
python -m pytest -q                    # bộ test (hiện 70 test)
python tools/kiem_tra_giao_dien.py     # chụp ảnh 7 màn, kiểm lỗi console (cần máy chủ đang chạy)
```

Không được nói "đã xong" khi một trong bốn lệnh trên đang đỏ.

## 6. Ranh giới

- Đây là dự án độc lập với repo Comink; không áp dụng Clean Architecture của Comink.
- Giao diện vận hành là `web/` với **7 màn** đã chốt trong `01_SPEC.md` mục 4.11. `demo/index.html` chỉ còn là bản mẫu thiết kế ban đầu, không dùng để vận hành.
- Người dùng cuối không biết lập trình: thông báo lỗi phải là tiếng Việt dễ hiểu, không phải stack trace.
- Không thêm thư viện frontend có bước build; giao diện phải mở được khi chỉ có Python.
