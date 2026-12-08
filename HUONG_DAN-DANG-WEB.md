# Đưa web lên mạng để mở bằng một link

> Dành cho người không làm về lập trình. Làm theo đúng thứ tự, mỗi bước 2–5 phút.
> Sau khi xong, bạn có một địa chỉ cố định dạng `https://uandi-rfm.onrender.com` để gửi cho bất kỳ ai.

---

## 0. Vì sao không dùng Vercel cho web này

Vercel rất tốt cho trang web tĩnh hoặc Node.js, nhưng web RFM này không hợp vì ba lý do cụ thể:

| Vấn đề | Hệ quả |
|---|---|
| Vercel **không có ổ đĩa ghi được** (chỉ `/tmp` tạm, mỗi lần chạy là mất) | Không lưu được kỳ phân tích, không giữ được file người dùng tải lên — trái với yêu cầu "lưu trữ theo kỳ, không ghi đè" |
| Thư viện tính toán (`numpy` 31 MB + `scipy` 110 MB + `scikit-learn` 41 MB ≈ 190 MB) sát giới hạn **250 MB** của function | Build dễ vượt giới hạn; khởi động chậm 2–4 giây mỗi lần gọi |
| Mỗi lần gọi là một tiến trình mới | Phân tích K-Means chạy lại từ đầu; dữ liệu vừa upload có thể "biến mất" khi rơi vào tiến trình khác |

Muốn chạy được trên Vercel thì phải viết lại tầng dữ liệu sang Postgres (Neon) + lưu file trên Blob, tức là làm lại phần lưu trữ — tốn công mà vẫn chậm hơn.

**Cách đúng cho web này:** một máy chủ Python thật, có ổ đĩa. Dịch vụ dễ nhất và miễn phí: **Render**.
Sau khi đăng, bạn vẫn có một link công khai y như Vercel — bạn của bạn không cần biết gì về kỹ thuật.

---

## 1. Đưa mã nguồn lên GitHub ✅ đã xong

Mã đã nằm tại: **https://github.com/Yuh4D/DA_Logistics** (nhánh `main`, 20 tệp/thư mục ở gốc, có `render.yaml`).
Bạn có thể bỏ qua bước này và sang mục 2.

<details>
<summary>Nếu sau này cần làm lại trên máy khác (bấm để xem)</summary>

1. Tải **GitHub Desktop**: https://desktop.github.com → cài → mở.
2. **Sign in to GitHub.com** bằng tài khoản `Yuh4D`.
3. **File → Add local repository…** → chọn thư mục `D:\DA_logistics\UandI-RFM-web` → **Add**.
4. **Publish repository** → Name: `DA_Logistics` → **Publish**.

</details>

---

## 2. Tạo web trên Render (5 phút)

1. Vào https://render.com → **Get Started** → **GitHub** → cho phép Render đọc repo.
2. Bấm **New +** → **Blueprint**.
3. Chọn repo **DA_Logistics** → **Connect**.
4. Render đọc tệp `render.yaml` có sẵn trong dự án và hiện một service tên `uandi-rfm` → bấm **Apply**.
   Nếu Render báo tên `uandi-rfm` đã có người dùng: sửa dòng `name: uandi-rfm` trong `render.yaml` thành tên khác
   (ví dụ `da-logistics-rfm`), commit rồi bấm **Apply** lại.
5. Đợi build khoảng **3–5 phút** (lần đầu cài thư viện). Khi trạng thái chuyển **Live**, bấm vào link dạng:

   ```
   https://uandi-rfm.onrender.com
   ```

6. Mở link, kiểm tra: trang chủ hiện sẵn hai kỳ `Kỳ 06–08/2026` và `Kỳ 09–11/2026` (tự nạp khi cơ sở dữ liệu trống).

Đây là link gửi cho bạn của bạn — mở bằng máy tính hay điện thoại đều được, không cần cài gì.

### Lưu ý về gói miễn phí

- Sau **15 phút** không ai truy cập, web "ngủ". Lần mở đầu tiên sẽ chậm **30–60 giây** rồi nhanh bình thường.
- Ổ đĩa là tạm: khi web ngủ rồi thức dậy, dữ liệu tải lên trước đó mất, **hai kỳ mẫu tự nạp lại**. Xem, lọc, so sánh, xuất Excel trong một phiên vẫn đầy đủ.
- Muốn dữ liệu giữ lâu dài: nâng gói **Starter (7 USD/tháng)** → **Disks → Add Disk** (1 GB, mount `/data`) → vào **Environment** đổi `RFM_DB=/data/app.db`, `RFM_DATA=/data`, bỏ `RFM_NAP_DEMO` → **Save**. Từ đó mọi kỳ đã lưu còn nguyên.

---

## 3. Đặt mật khẩu (nên làm nếu link công khai)

Mặc định web không có mật khẩu. Thêm một lớp chặn:

1. Render → service `uandi-rfm` → tab **Environment**.
2. **Add Environment Variable**:
   - Key: `RFM_SHARE_TOKEN`
   - Value: mật khẩu bạn muốn (ví dụ `uandi2026`)
3. **Save changes** → Render tự triển khai lại (~2 phút).

Từ đó mở link sẽ thấy hộp thoại đăng nhập của trình duyệt: **tên gì cũng được**, mật khẩu là giá trị vừa đặt. Đổi mật khẩu = sửa biến này.

> Đây là mật khẩu chung để chặn người lạ, **không phải** phân quyền theo từng nhân viên. Vì vậy chỉ nên để dữ liệu mẫu trên web công khai.

---

## 4. Kiểm tra sau khi đăng

| Việc | Kết quả đúng |
|---|---|
| Mở `https://…onrender.com/health` | `{"ok":true,"phien_ban":"0.2.0","so_ky":2}` |
| Mở trang chủ | Thấy 2 kỳ mẫu, các màn bấm được hết |
| Tải dữ liệu → **Kiểm tra dữ liệu** với file mẫu | Thấy bảng làm sạch, xác nhận lưu được phiên bản mới |
| So sánh giữa các kỳ | Bảng RFM bình quân + ma trận 4×4 |
| Xuất Excel | Tải được `.xlsx` mở bằng Excel |

---

## 5. Cách khác nếu không muốn dùng Render

**Railway** (có 5 USD dùng thử, có ổ đĩa giữ dữ liệu):

1. https://railway.com → **New Project → Deploy from GitHub repo** → chọn repo.
2. Railway tự nhận Python qua `Procfile` (đã có sẵn).
3. Tab **Variables**: `RFM_NAP_DEMO=1`, `RFM_DB=/data/app.db`, `RFM_DATA=/data`.
4. Tab **Volumes** → tạo volume mount tại `/data`.
5. **Settings → Networking → Generate Domain** để lấy link.

**Giữ máy mình và chia sẻ tạm** — xem `README.md` mục 9 (`chia-se.ps1`), hợp khi chỉ cần cho bạn xem trong buổi nói chuyện.

**Fly.io**: cần cài công cụ dòng lệnh và thẻ, phù hợp nếu sau này muốn tự quản máy chủ.

---

## 6. Sự cố thường gặp

| Hiện tượng | Cách xử lý |
|---|---|
| Render báo **Build failed** | Vào tab **Logs** xem dòng đỏ. Thường do repo thiếu `requirements.txt` hoặc thiếu thư mục `data/du-lieu-mau-Q2-2026.xlsx` |
| Log báo không tìm thấy **Python 3.12.4** | Vào **Environment**, sửa `PYTHON_VERSION` thành `3.12` (hoặc xoá hẳn biến đó để Render dùng bản mặc định) rồi **Save** |
| Render báo tên service đã được dùng | Sửa `name:` trong `render.yaml` thành tên khác rồi push lại, hoặc đổi tên ngay trên trang Render |
| Mở link thấy **502** / "Application failed to respond" | Web đang khởi động (gói free ngủ). Đợi 60 giây, tải lại |
| Trang trắng, không có kỳ nào | Kiểm tra biến `RFM_NAP_DEMO=1` còn đó không; hoặc vào **Logs** xem lỗi |
| Quên mật khẩu | Sửa `RFM_SHARE_TOKEN` trong **Environment** |
| Muốn xoá web | Render → **Settings → Delete Web Service** |

---

## 7. Sau này cập nhật code

Sửa code trên máy → GitHub Desktop: viết mô tả → **Commit to main** → **Push origin**. Render tự build và cập nhật trong 2–3 phút.
