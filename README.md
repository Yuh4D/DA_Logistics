# Phân khúc khách hàng RFM — U&I Logistics

Web nội bộ cho Phòng Kinh doanh Công ty CP Logistics U&I: **tải file giao dịch lên → hệ thống làm sạch dữ liệu → tính RFM → phân nhóm bằng K-Means → lưu kết quả theo từng kỳ → so sánh các kỳ**.

Không phải thao tác tay bằng Excel. Mọi con số trên màn hình đều tính từ file người dùng nộp, không có số minh hoạ trong mã nguồn.

---

## 1. Chạy trong 3 bước (máy Windows)

1. Cài **Python 3.12 trở lên** (https://www.python.org/downloads/ — nhớ tick *Add python.exe to PATH*).
2. Mở thư mục dự án, bấm đúp **`run.bat`** (hoặc chuột phải `run.ps1` → *Run with PowerShell*).
3. Trình duyệt tự mở tại **http://127.0.0.1:8000**.

Lần chạy đầu, `run.bat` tự cài thư viện còn thiếu và nạp sẵn hai kỳ mẫu để mở là thấy kết quả ngay.
Dừng máy chủ: nhấn `Ctrl + C` trong cửa sổ đen.

> **Muốn đưa lên mạng để ai cũng mở được bằng một link?** Xem [`HUONG_DAN-DANG-WEB.md`](HUONG_DAN-DANG-WEB.md) — đăng bằng Render (miễn phí), có sẵn `render.yaml`.
> Vercel không dùng được cho web này vì không có ổ đĩa ghi và giới hạn dung lượng function Python (lý do chi tiết ở mục 0 của hướng dẫn đó).

Chạy bằng dòng lệnh nếu muốn xem log:

```powershell
python -m pip install -r requirements.txt
python tools/seed_demo.py                       # nạp hai kỳ mẫu (bỏ qua nếu đã có)
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Tài liệu API tự sinh: http://127.0.0.1:8000/docs

---

## 2. Các màn hình

| Menu | Việc dùng |
|---|---|
| **Tổng quan kỳ** | Chỉ tiêu tổng hợp, kết quả làm sạch theo từng lý do, cơ cấu nhóm, ba chỉ số RFM bình quân, thông tin file nguồn |
| **Phân nhóm khách hàng** | Bốn nhóm (hoặc K nhóm) kèm R/F/M bình quân, tỷ trọng doanh thu, gợi ý chăm sóc |
| **Danh sách khách hàng** | Bảng R/F/M thô từng khách, lọc theo nhóm, tìm kiếm, phân trang, xuất Excel |
| **Chọn số cụm K** | WCSS + Silhouette cho K = 2…6, biểu đồ Elbow và Silhouette |
| **So sánh giữa các kỳ** | Chọn hai kỳ bất kỳ: RFM bình quân, ma trận dịch chuyển 4×4, danh sách khách đổi nhóm, xuất Excel |
| **Quản lý dữ liệu / Tải dữ liệu** | Tải file, xem trước kết quả làm sạch, xác nhận chạy RFM + K-Means, tải file mẫu Excel |
| **Lưu trữ & lịch sử** | Các kỳ đã lưu, phiên bản, tải Excel kết quả, tải file gốc, xoá kỳ |

---

## 3. Luồng sử dụng hằng quý

1. **Tải dữ liệu** → chọn file `.xlsx`, `.xls` hoặc `.csv` của kỳ.
2. Khai báo: tên kỳ, ngày bắt đầu, ngày kết thúc, ngày chốt RFM, số cụm K (mặc định 4).
3. Bấm **Kiểm tra dữ liệu** → xem số dòng hợp lệ, số dòng bị loại kèm lý do, khách hàng không phát sinh, phân nhóm dự kiến.
4. Bấm **Xác nhận phân tích & lưu kỳ** → hệ thống chạy RFM + K-Means và lưu thành một kỳ riêng.
5. Sang **So sánh giữa các kỳ** → chọn kỳ hiện tại và kỳ muốn so sánh.
6. Cần gửi báo cáo: **Xuất Excel** ở màn Tổng quan, Danh sách khách hàng hoặc So sánh.

### Quy định file đầu vào

File cần có các cột (thứ tự không quan trọng, tên cột phải đúng):

```
Mã khách hàng | Tên khách hàng | Nhân viên phụ trách | Kỳ báo cáo | Mã vận đơn
Ngày hoàn thành | Nhóm dịch vụ | Doanh thu thuần (VNĐ) | Trạng thái đơn
(Ghi chú làm sạch dữ liệu — không bắt buộc)
```

Hệ thống tự dò dòng tiêu đề nên vẫn nhận file có vài dòng trang trí phía trên, tự bỏ qua dòng “Tổng cộng” ở cuối. File mẫu tải được ngay trong màn Tải dữ liệu.

**Làm sạch — mỗi dòng chỉ tính ở lý do đầu tiên khớp:**

| # | Lý do loại |
|---|---|
| 0 | Kỳ báo cáo trong file khác kỳ đang chọn |
| 1 | Đơn chưa hoàn tất (trạng thái không phải “Hoàn tất”) |
| 2 | Ngày hoàn thành ngoài khoảng thời gian của kỳ |
| 3 | Trùng mã vận đơn (giữ dòng xuất hiện đầu tiên) |
| 4 | Thiếu mã khách, ngày không đọc được, doanh thu trống / ≤ 0 |
| 5 | Mã khách nội bộ / thử nghiệm (khai báo qua biến môi trường `RFM_MA_NOI_BO`) |

Khách có dòng trong file nhưng không còn lô hợp lệ nào **không đưa vào K-Means** nhưng vẫn giữ trong danh sách theo dõi.

---

## 4. Công thức

| Chỉ số | Công thức |
|---|---|
| **R** | ngày chốt RFM − ngày hoàn thành gần nhất (ngày) |
| **F** | số lô hàng hợp lệ trong kỳ |
| **M** | tổng doanh thu thuần trong kỳ (đồng) |
| Điểm R | `(maxR − R) / (maxR − minR) × 100` |
| Điểm F | `(F − minF) / (maxF − minF) × 100` |
| Điểm M | `(ln M − min lnM) / (max lnM − min lnM) × 100` |
| Điểm RFM | `0,30 × điểm R + 0,35 × điểm F + 0,35 × điểm M` |

Phân cụm: `KMeans(init="k-means++", n_init=10, random_state=42)` trên 3 điểm đã chuẩn hoá z-score.
Tên nhóm gán theo **M trung bình giảm dần**, nên cùng một hạng luôn mang cùng một tên ở mọi kỳ.

So sánh hai kỳ luôn **lập lại phân nhóm với K = 4 cho cả hai bên** trước khi dựng ma trận dịch chuyển, và chỉ đối chiếu những khách có mã ở cả hai kỳ.

---

## 5. Lưu trữ và phiên bản

- Mỗi kỳ lưu: file gốc, tóm tắt làm sạch, chi tiết dòng bị loại, R/F/M và điểm từng khách, bảng nhóm, K, các chỉ số tổng hợp, kết quả quét K.
- Chạy lại cùng một tên kỳ **không ghi đè**: bước xác nhận cho chọn *Tạo phiên bản mới (v2, v3…)* hoặc *Thay thế phiên bản mới nhất*.
- Xoá kỳ trong màn Lưu trữ sẽ xoá cả bản ghi và file gốc.

Dữ liệu nằm ở:

```
app.db                 # cơ sở dữ liệu SQLite (tự tạo khi chạy lần đầu)
data/uploads/          # file gốc của từng kỳ đã lưu
data/tmp/              # file tạm của bước kiểm tra (tự xoá sau 24 giờ)
```

Sao lưu: chép `app.db` và thư mục `data/uploads/`.

---

## 6. Cấu trúc mã nguồn

```
app/
  main.py                  khởi tạo FastAPI, phục vụ giao diện, xử lý lỗi
  config.py                đường dẫn, tham số K, random_state, quy tắc
  db.py                    schema SQLite (bảng ky, nhom, rfm, khong_phat_sinh, dong_loai)
  loi.py                   lỗi có mã, trả thông báo tiếng Việt
  services/
    excel_ingest.py        đọc xlsx/xls/csv, dò tiêu đề, làm sạch
    rfm.py                 gộp theo khách, tính R/F/M + điểm 0–100
    clustering.py          K-Means, đặt tên nhóm động, quét K=2..6
    pipeline.py            ghép các bước, tìm khách không phát sinh
    storage.py             lưu/đọc kỳ, quản lý phiên bản
    compare.py             so sánh hai kỳ, ma trận dịch chuyển
    export_excel.py        xuất Excel kết quả, so sánh, file mẫu
  api/
    ky.py                  endpoint đọc kết quả, so sánh, xuất file
    tai_lieu.py            tải lên, kiểm tra, xác nhận, file mẫu
web/
  index.html, styles.css, app.js     giao diện (HTML/CSS/JS thuần, không cần build)
tests/                    70 test: lõi tính toán, làm sạch, so sánh, API
tools/
  seed_demo.py             sinh hai kỳ mẫu và nạp vào CSDL
  kiem_tra_giao_dien.py    chụp ảnh từng màn bằng Playwright
  thu_pipeline.py          chạy nhanh pipeline trên workbook mẫu
docs/                      bộ tài liệu đặc tả, hợp đồng dữ liệu, API, lộ trình
data/du-lieu-mau-Q2-2026.xlsx   workbook mẫu gốc (số vàng)
```

---

## 7. Kiểm thử và kiểm chứng

```powershell
python -m pytest -q                     # 70 test
python docs/tools/verify_golden.py      # workbook mẫu còn khớp docs/fixtures/golden.json
python docs/tools/progress.py           # tiến độ theo checklist tài liệu
python tools/kiem_tra_giao_dien.py 8000 # chụp ảnh 7 màn (cần playwright)
```

Số vàng của pipeline (tính từ `data/du-lieu-mau-Q2-2026.xlsx`):

| Kiểm tra | Giá trị |
|---|---|
| Dòng thô | 441 |
| Dòng hợp lệ | 420 |
| Khách phân cụm | 100 |
| Tổng doanh thu thuần | 31.940.000.000 đ |
| KH001 | R 5 · F 7 · M 1.150.700.000 đ · điểm 98,7 / 85,7 / 100,0 → 94,6 |

---

## 8. Dữ liệu mẫu

`tools/seed_demo.py` sinh hai kỳ **cho buổi demo**, ghi rõ trong CSDL là dữ liệu mẫu:

- **Kỳ 09–11/2026**: lấy đúng 420 lô hợp lệ của workbook mẫu, dời ngày +153 ngày vào 01/09–30/11/2026, giữ nguyên doanh thu → 441 dòng thô, 420 lô, 100 khách, 31,94 tỷ.
- **Kỳ 06–08/2026**: từ cùng 100 khách đó, dời ngày +61 ngày rồi thay đổi số lô / doanh thu theo hạt giống cố định (hạt giống = mã khách), thêm 7 dòng lỗi cố ý (đơn huỷ, trùng mã, thiếu doanh thu, ngoài kỳ) để chứng minh chức năng làm sạch.

Đây **không phải số liệu thật của công ty**. Khi vận hành thật, xoá hai kỳ này trong màn *Lưu trữ* rồi tải file thật lên.

---

## 9. Chia sẻ cho người khác xem thử

Có ba cách, tuỳ bạn của bạn ở đâu. Cả hai cách đầu đều dùng chung một file `chia-se.ps1`.
Muốn một link **cố định, mở lúc nào cũng được, không phụ thuộc máy bạn** thì dùng cách 4 (đăng lên Render).

### Cách 1 — Bạn ấy ngồi cùng mạng Wi-Fi (nhanh nhất)

```powershell
.\chia-se.ps1
```

Script in ra một địa chỉ dạng `http://192.168.1.72:8000` — gửi nguyên dòng đó. Bạn ấy mở là xong, không cần cài gì.
Lần đầu Windows có thể hỏi tường lửa: bấm **Allow access**. Nếu vẫn không vào được, chạy lệnh sau bằng quyền Administrator:

```powershell
New-NetFirewallRule -DisplayName 'U&I RFM' -Direction Inbound -Protocol TCP -LocalPort 8000 -Action Allow
```

### Cách 2 — Bạn ấy ở xa, khác mạng (cần Internet)

```powershell
.\chia-se.ps1 -Internet
```

Script tự tải `cloudflared` (khoảng 53 MB, chỉ lần đầu), mở một **đường hầm Cloudflare** rồi in ra:

```
Link:      https://abc-def-ghi.trycloudflare.com
Mật khẩu:  x7k2m9pq
```

Gửi cả hai dòng. Khi bạn ấy mở link, trình duyệt hỏi tên đăng nhập — nhập gì cũng được, mật khẩu là dòng thứ hai.
Muốn đặt mật khẩu cố định: `.\chia-se.ps1 -Internet -MatKhau matkhau123`.

> **Link chỉ sống khi cửa sổ PowerShell còn mở.** Xem xong nhấn `Ctrl + C` là link chết ngay — an toàn.
> Mật khẩu này chỉ bảo vệ đường truyền khi chia sẻ; dữ liệu vẫn nên là dữ liệu mẫu/đã làm sạch, vì trong web chưa có phân quyền theo vai trò.

### Cách 3 — Gửi nguyên bộ cho bạn ấy tự chạy

Nén cả thư mục `UandI-RFM-web` (bỏ `app.db`, `data/uploads`, `.venv` nếu có) rồi gửi. Bạn ấy cần cài Python 3.12+ và chạy `run.bat`.
Cách này hợp khi máy bạn ấy không truy cập được vào máy bạn, hoặc muốn giữ lại để xem lâu dài.

Nếu chỉ cần gửi **kết quả**, khỏi chia sẻ web: dùng nút *Xuất Excel* ở màn Tổng quan, Danh sách khách hàng hoặc So sánh — file `.xlsx` gửi qua Zalo/email là mở được ngay.

### Cách 4 — Đăng lên mạng để có link cố định

Làm theo [`HUONG_DAN-DANG-WEB.md`](HUONG_DAN-DANG-WEB.md): đưa mã lên GitHub rồi bấm vài nút trên Render (miễn phí).
Kết quả là địa chỉ dạng `https://uandi-rfm.onrender.com` — mở lúc nào cũng được, bạn của bạn không cần biết gì về kỹ thuật, không phụ thuộc máy bạn có bật hay không.

---

## 10. Xử lý sự cố

| Hiện tượng | Cách xử lý |
|---|---|
| `Port 8000 is already in use` | Đổi cổng: `$env:RFM_PORT=8010; .\run.ps1` (PowerShell) |
| Không muốn tự mở trình duyệt khi chạy | Đặt `$env:RFM_NO_BROWSER=1` trước khi chạy `run.ps1` |
| `No time zone found with key Asia/Saigon` | `python -m pip install tzdata` |
| File `.xls` báo không đọc được | `python -m pip install xlrd`, hoặc lưu lại thành `.xlsx` |
| Trình duyệt báo không kết nối được | Kiểm tra cửa sổ chạy máy chủ còn mở; mở đúng địa chỉ in trên cửa sổ đó |
| Dữ liệu sai, muốn làm lại | Xoá kỳ trong màn *Lưu trữ* (hoặc xoá `app.db` để làm mới hoàn toàn) |
| Muốn xem lỗi chi tiết | Nhìn cửa sổ chạy máy chủ; lỗi được ghi kèm thời điểm |

---

## 11. Giới hạn hiện tại

- **Chưa có đăng nhập phân quyền theo vai trò** — mọi người mở web đều thấy toàn bộ dữ liệu. Khi chia sẻ qua Internet, `chia-se.ps1` có thêm một lớp mật khẩu chung (biến `RFM_SHARE_TOKEN`), nhưng đó không phải phân quyền: ai có mật khẩu đều xem và thao tác được mọi thứ. Phân quyền đầy đủ nằm ở GĐ 4, chưa làm.
- Ứng dụng chạy một máy, một người dùng tại một thời điểm (SQLite). Chưa dành cho nhiều người truy cập đồng thời qua mạng LAN.
- Chưa xuất PDF, chưa ghi phản hồi chăm sóc (mức [NC] trong đặc tả).
- Bộ dữ liệu mẫu của công ty có vài điểm chưa thống nhất với báo cáo Chương 3 — xem `docs/06_KNOWN_ISSUES.md`.
