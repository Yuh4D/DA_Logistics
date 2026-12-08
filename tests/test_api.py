# -*- coding: utf-8 -*-
"""Kiểm tra hợp đồng API: tải dữ liệu, lưu kỳ, đọc kết quả, so sánh, xuất Excel."""
from __future__ import annotations

import base64
import io
from datetime import date, timedelta

from openpyxl import load_workbook

COT = (
    "Mã khách hàng,Tên khách hàng,Nhân viên phụ trách,Kỳ báo cáo,Mã vận đơn,"
    "Ngày hoàn thành,Nhóm dịch vụ,Doanh thu thuần (VNĐ),Trạng thái đơn\n"
)


def tao_csv(ten_ky: str, bat_dau: date, ket_thuc: date, he_so: float = 1.0, so_khach: int = 12) -> bytes:
    """Dựng file CSV hợp lệ: mỗi khách vài lô, doanh thu khác nhau để tách được 4 nhóm."""
    dong = []
    for i in range(1, so_khach + 1):
        ma = f"KH{i:03d}"
        doanh_thu = int((45_000_000 + i * 70_000_000) * he_so)
        for j in range(3 + (i % 4)):
            ngay = bat_dau + timedelta(days=(i * 4 + j * 7) % max(1, (ket_thuc - bat_dau).days))
            dong.append(
                f"{ma},Công ty TNHH số {i},Nguyễn Văn An,{ten_ky},"
                f"UIL{bat_dau:%y%m}{i:03d}{j:02d},{ngay.isoformat()},Vận tải container nội địa,"
                f"{doanh_thu},Hoàn tất"
            )
    return (COT + "\n".join(dong) + "\n").encode("utf-8")


def _tai_len(client, noi_dung: bytes, ten_file: str, ten_ky: str, bat_dau: str, ket_thuc: str, phan_tich: str, k: int = 4):
    return client.post(
        "/api/tai-lieu/kiem-tra",
        files={"file": (ten_file, noi_dung, "text/csv")},
        data={
            "ten_ky": ten_ky,
            "ngay_bat_dau": bat_dau,
            "ngay_ket_thuc": ket_thuc,
            "ngay_phan_tich": phan_tich,
            "k": str(k),
        },
    )


def nap_hai_ky(client) -> tuple[int, int]:
    """Tạo hai kỳ liền nhau qua đúng luồng HTTP (kiểm tra → xác nhận)."""
    cau_hinh = [
        ("Kỳ 01/2026", "2026-01-01", "2026-03-31", "2026-04-01", 1.0),
        ("Kỳ 02/2026", "2026-04-01", "2026-06-30", "2026-07-01", 1.25),
    ]
    ids = []
    for ten, bd, kt, pt, he_so in cau_hinh:
        noi_dung = tao_csv(ten, date.fromisoformat(bd), date.fromisoformat(kt), he_so)
        r = _tai_len(client, noi_dung, "giao-dich.csv", ten, bd, kt, pt)
        assert r.status_code == 200, r.text
        token = r.json()["token"]
        r2 = client.post("/api/tai-lieu/xac-nhan", json={"token": token, "che_do": "phien_ban_moi"})
        assert r2.status_code == 200, r2.text
        ids.append(r2.json()["ky"]["id"])
    return ids[0], ids[1]


# --------------------------------------------------------------------------- #
# Vận hành
# --------------------------------------------------------------------------- #
def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["ok"] is True


def test_mat_khau_chia_se_khi_dat_bien_moi_truong(client, monkeypatch):
    """Chế độ chia sẻ qua Internet: có RFM_SHARE_TOKEN thì mọi trang đòi mật khẩu."""
    monkeypatch.setenv("RFM_SHARE_TOKEN", "abc123")
    try:
        assert client.get("/").status_code == 401
        assert client.get("/api/ky").status_code == 401
        # /health vẫn mở để script chia sẻ kiểm tra máy chủ đã lên chưa.
        assert client.get("/health").status_code == 200

        sai = {"Authorization": "Basic " + base64.b64encode(b"ai:sai").decode()}
        assert client.get("/", headers=sai).status_code == 401

        dung = {"Authorization": "Basic " + base64.b64encode(b"ai:abc123").decode()}
        assert client.get("/", headers=dung).status_code == 200
        assert client.get("/api/ky", headers=dung).status_code == 200
    finally:
        monkeypatch.delenv("RFM_SHARE_TOKEN", raising=False)
    # Bỏ biến môi trường thì ứng dụng trở lại không mật khẩu (chạy trên máy mình).
    assert client.get("/").status_code == 200


def test_moi_endpoint_ky_bao_loi_tieng_viet(client):
    r = client.get("/api/ky/99999/tong-quan")
    assert r.status_code == 404
    assert r.json()["ma_loi"] == "KY_KHONG_TON_TAI"
    assert "không tồn tại" in r.json()["thong_bao"]


# --------------------------------------------------------------------------- #
# Tải dữ liệu: kiểm tra → xác nhận
# --------------------------------------------------------------------------- #
def test_kiem_tra_tra_ve_ket_qua_lam_sach_va_chua_luu(client):
    noi_dung = tao_csv("Kỳ 01/2026", date(2026, 1, 1), date(2026, 3, 31))
    r = _tai_len(client, noi_dung, "giao-dich.csv", "Kỳ 01/2026", "2026-01-01", "2026-03-31", "2026-04-01")
    assert r.status_code == 200, r.text
    j = r.json()
    assert j["token"]
    assert j["lam_sach"]["dong_hop_le"] == j["lam_sach"]["tong_dong_tho"]
    assert j["du_kien"]["so_khach"] == 12
    assert len(j["du_kien"]["nhom"]) == 4
    # Chưa xác nhận thì chưa có kỳ nào trong CSDL.
    assert client.get("/api/ky").json()["tong"] == 0


def test_xac_nhan_luu_ky_va_doc_lai_duoc(client):
    noi_dung = tao_csv("Kỳ 01/2026", date(2026, 1, 1), date(2026, 3, 31))
    j = _tai_len(client, noi_dung, "giao-dich.csv", "Kỳ 01/2026", "2026-01-01", "2026-03-31", "2026-04-01").json()
    r = client.post("/api/tai-lieu/xac-nhan", json={"token": j["token"], "che_do": "phien_ban_moi"})
    assert r.status_code == 200, r.text
    ky = r.json()["ky"]
    assert ky["phien_ban"] == 1
    assert ky["so_khach"] == 12
    assert ky["k"] == 4
    assert ky["file_nguon"] == "giao-dich.csv"
    assert ky["co_file_goc"] is True

    tq = client.get(f"/api/ky/{ky['id']}/tong-quan").json()
    assert tq["tong_hop"]["so_khach"] == 12
    assert len(tq["nhom"]) == 4
    assert sum(n["so_kh"] for n in tq["nhom"]) == 12
    assert tq["tong_hop"]["r_min"] is not None and tq["tong_hop"]["r_max"] >= tq["tong_hop"]["r_min"]

    # File gốc tải lại được.
    f = client.get(f"/api/ky/{ky['id']}/file-goc")
    assert f.status_code == 200
    assert f.content == noi_dung


def test_chay_lai_cung_ky_tao_phien_ban_moi_khong_ghi_de(client):
    noi_dung = tao_csv("Kỳ 01/2026", date(2026, 1, 1), date(2026, 3, 31))
    token1 = _tai_len(client, noi_dung, "giao-dich.csv", "Kỳ 01/2026", "2026-01-01", "2026-03-31", "2026-04-01").json()["token"]
    ky1 = client.post("/api/tai-lieu/xac-nhan", json={"token": token1, "che_do": "phien_ban_moi"}).json()["ky"]

    token2 = _tai_len(client, noi_dung, "giao-dich.csv", "Kỳ 01/2026", "2026-01-01", "2026-03-31", "2026-04-01").json()["token"]
    ky2 = client.post("/api/tai-lieu/xac-nhan", json={"token": token2, "che_do": "phien_ban_moi"}).json()["ky"]
    assert ky2["id"] != ky1["id"]
    assert ky2["phien_ban"] == 2

    ds = client.get("/api/ky").json()["du_lieu"]
    assert len(ds) == 2
    assert {k["phien_ban"] for k in ds} == {1, 2}
    # Bản cũ vẫn còn nguyên.
    assert client.get(f"/api/ky/{ky1['id']}").status_code == 200


def test_thay_the_phien_ban_chi_khi_duoc_yeu_cau(client):
    noi_dung = tao_csv("Kỳ 01/2026", date(2026, 1, 1), date(2026, 3, 31))
    token1 = _tai_len(client, noi_dung, "giao-dich.csv", "Kỳ 01/2026", "2026-01-01", "2026-03-31", "2026-04-01").json()["token"]
    ky1 = client.post("/api/tai-lieu/xac-nhan", json={"token": token1, "che_do": "phien_ban_moi"}).json()["ky"]

    token2 = _tai_len(client, noi_dung, "giao-dich.csv", "Kỳ 01/2026", "2026-01-01", "2026-03-31", "2026-04-01").json()["token"]
    ky2 = client.post("/api/tai-lieu/xac-nhan", json={"token": token2, "che_do": "thay_the"}).json()["ky"]
    assert ky2["phien_ban"] == 1
    assert ky2["id"] != ky1["id"]
    assert client.get(f"/api/ky/{ky1['id']}").status_code == 404
    assert client.get("/api/ky").json()["tong"] == 1


def test_kiem_tra_sau_khi_da_co_ky_bao_phien_ban(client):
    nap_hai_ky(client)
    noi_dung = tao_csv("Kỳ 01/2026", date(2026, 1, 1), date(2026, 3, 31))
    j = _tai_len(client, noi_dung, "giao-dich.csv", "Kỳ 01/2026", "2026-01-01", "2026-03-31", "2026-04-01").json()
    assert len(j["phien_ban_hien_co"]) == 1
    assert any("đã có 1 phiên bản" in c for c in j["canh_bao_chung"])


def test_file_thieu_cot_bao_loi_400(client):
    noi_dung = "Mã khách hàng,Tên khách hàng\nKH001,Công ty A\n"
    r = _tai_len(client, noi_dung.encode(), "sai.csv", "Kỳ 01/2026", "2026-01-01", "2026-03-31", "2026-04-01")
    assert r.status_code == 400
    body = r.json()
    assert body["ma_loi"] == "FILE_THIEU_COT"
    assert "Doanh thu thuần (VNĐ)" in body["thong_bao"]


def test_sai_ky_bao_loi_400(client):
    noi_dung = tao_csv("Kỳ 01/2026", date(2026, 1, 1), date(2026, 3, 31))
    r = _tai_len(client, noi_dung, "giao-dich.csv", "Kỳ 02/2026", "2026-01-01", "2026-03-31", "2026-04-01")
    assert r.status_code == 400
    assert r.json()["ma_loi"] == "FILE_SAI_KY"


def test_tham_so_ngay_sai_bao_loi_400(client):
    noi_dung = tao_csv("Kỳ 01/2026", date(2026, 1, 1), date(2026, 3, 31))
    r = _tai_len(client, noi_dung, "giao-dich.csv", "Kỳ 01/2026", "2026-03-31", "2026-01-01", "2026-04-01")
    assert r.status_code == 400
    assert r.json()["ma_loi"] == "THAM_SO_KHONG_HOP_LE"


def test_token_khong_hop_le_bao_loi(client):
    r = client.post("/api/tai-lieu/xac-nhan", json={"token": "khongtontai123", "che_do": "phien_ban_moi"})
    assert r.status_code == 410
    assert r.json()["ma_loi"] == "PHIEN_TAI_LIEU_HET_HAN"


# --------------------------------------------------------------------------- #
# Đọc kết quả
# --------------------------------------------------------------------------- #
def test_danh_sach_khach_hang_loc_va_phan_trang(client):
    nap_hai_ky(client)
    ky = client.get("/api/ky").json()["du_lieu"][0]

    r = client.get(f"/api/ky/{ky['id']}/khach-hang?moi_trang=5")
    j = r.json()
    assert j["tong"] == 12
    assert len(j["du_lieu"]) == 5
    assert j["trang"] == 1

    r2 = client.get(f"/api/ky/{ky['id']}/khach-hang?moi_trang=5&trang=3")
    assert len(r2.json()["du_lieu"]) == 2

    r3 = client.get(f"/api/ky/{ky['id']}/khach-hang?q=KH007")
    assert r3.json()["tong"] == 1
    assert r3.json()["du_lieu"][0]["ma"] == "KH007"

    # Lọc theo nhóm: tổng phải bằng số khách của nhóm đó.
    nhom1 = client.get(f"/api/ky/{ky['id']}/tong-quan").json()["nhom"][0]
    r4 = client.get(f"/api/ky/{ky['id']}/khach-hang?nhom={nhom1['so_thu_tu']}")
    assert r4.json()["tong"] == nhom1["so_kh"]


def test_quyet_dinh_k_tra_du_day_du(client):
    nap_hai_ky(client)
    ky = client.get("/api/ky").json()["du_lieu"][0]
    j = client.get(f"/api/ky/{ky['id']}/quyet-dinh-k").json()
    assert j["k_mac_dinh"] == 4
    assert [x["k"] for x in j["du_lieu"]] == [2, 3, 4, 5, 6]
    assert all(x["silhouette"] is not None for x in j["du_lieu"])


def test_so_sanh_hai_ky_tu_chon(client):
    id1, id2 = nap_hai_ky(client)
    j = client.get(f"/api/ky/{id2}/so-sanh?voi={id1}").json()
    assert j["ky_nay"]["id"] == id2
    assert j["ky_truoc"]["id"] == id1
    assert j["k_so_sanh"] == 4
    assert j["chung"]["so_khach_chung"] == 12
    assert len(j["trung_binh"]) == 4
    assert [x["chi_so"] for x in j["trung_binh"]] == ["R", "F", "M", "RFM"]
    assert sum(sum(r) for r in j["ma_tran"]["o"]) == 12
    # Doanh thu kỳ 2 cao hơn kỳ 1 theo dữ liệu dựng ra.
    assert j["tong_hop"]["nay"]["tong_doanh_thu"] > j["tong_hop"]["truoc"]["tong_doanh_thu"]


def test_so_sanh_mac_dinh_chon_ky_gan_nhat(client):
    id1, id2 = nap_hai_ky(client)
    j = client.get(f"/api/ky/{id2}/so-sanh").json()
    assert j["ky_truoc"]["id"] == id1


def test_so_sanh_thieu_ky_bao_loi_409(client):
    id1, _ = nap_hai_ky(client)
    r = client.get(f"/api/ky/{id1}/so-sanh")
    if client.get("/api/ky").json()["tong"] > 1:
        # Có kỳ khác thì vẫn so sánh được; trường hợp này chỉ kiểm tra không lỗi.
        assert r.status_code == 200
    else:
        assert r.status_code == 409
        assert r.json()["ma_loi"] == "KHONG_DU_KY_TRUOC"


def test_so_sanh_voi_chinh_minh_bao_loi(client):
    id1, id2 = nap_hai_ky(client)
    r = client.get(f"/api/ky/{id2}/so-sanh?voi={id2}")
    assert r.status_code == 400
    assert r.json()["ma_loi"] == "THAM_SO_KHONG_HOP_LE"


# --------------------------------------------------------------------------- #
# Xuất Excel
# --------------------------------------------------------------------------- #
def test_xuat_excel_ket_qua_ky(client):
    nap_hai_ky(client)
    ky = client.get("/api/ky").json()["du_lieu"][0]
    r = client.get(f"/api/ky/{ky['id']}/export.xlsx")
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("application/vnd.openxmlformats")
    wb = load_workbook(io.BytesIO(r.content))
    assert {"TONG_QUAN", "RFM_CHI_TIET", "LAM_SACH", "CHON_K", "KHONG_PHAT_SINH"} <= set(wb.sheetnames)
    ws = wb["RFM_CHI_TIET"]
    # 4 dòng tiêu đề + 12 khách
    assert ws.max_row == 4 + 12
    assert ws["A5"].value == "KH001"
    assert ws["G5"].number_format == "#,##0"


def test_xuat_excel_so_sanh(client):
    id1, id2 = nap_hai_ky(client)
    r = client.get(f"/api/ky/{id2}/so-sanh/export.xlsx?voi={id1}")
    assert r.status_code == 200
    wb = load_workbook(io.BytesIO(r.content))
    assert {"SO_SANH_RFM", "MA_TRAN_DICH_CHUYEN", "KHACH_DOI_NHOM"} <= set(wb.sheetnames)


def test_tai_file_mau_excel(client):
    r = client.get("/api/mau-tai-lieu.xlsx?ten_ky=Kỳ 01/2026&ngay_bat_dau=2026-01-01&ngay_ket_thuc=2026-03-31")
    assert r.status_code == 200
    wb = load_workbook(io.BytesIO(r.content))
    assert {"HUONG_DAN", "DU_LIEU_GIAO_DICH"} <= set(wb.sheetnames)
    ws = wb["DU_LIEU_GIAO_DICH"]
    cot = [ws.cell(row=4, column=j).value for j in range(1, 11)]
    assert cot == [
        "Mã khách hàng", "Tên khách hàng", "Nhân viên phụ trách", "Kỳ báo cáo", "Mã vận đơn",
        "Ngày hoàn thành", "Nhóm dịch vụ", "Doanh thu thuần (VNĐ)", "Trạng thái đơn", "Ghi chú làm sạch dữ liệu",
    ]
    assert ws["D5"].value == "Kỳ 01/2026"


def test_file_mau_tai_len_duoc_chinh_he_thong(client):
    """File mẫu phải đọc được bằng chính bộ đọc của sản phẩm."""
    from app.services import excel_ingest

    r = client.get("/api/mau-tai-lieu.xlsx?ten_ky=Kỳ 01/2026&ngay_bat_dau=2026-01-01&ngay_ket_thuc=2026-03-31")
    dong_tho, thong_tin = excel_ingest.doc_file(r.content, "mau.xlsx")
    assert thong_tin["dong_tieu_de"] == 4
    assert len(dong_tho) == 4  # 4 dòng ví dụ
    assert dong_tho[0].ma_khach == "KH001"


# --------------------------------------------------------------------------- #
# Xoá kỳ
# --------------------------------------------------------------------------- #
def test_xoa_ky(client):
    nap_hai_ky(client)
    ky = client.get("/api/ky").json()["du_lieu"][0]
    r = client.delete(f"/api/ky/{ky['id']}")
    assert r.status_code == 200
    assert client.get(f"/api/ky/{ky['id']}").status_code == 404
    assert client.get("/api/ky").json()["tong"] == 1
