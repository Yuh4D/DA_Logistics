# -*- coding: utf-8 -*-
"""Kiểm tra bộ đọc file và các quy tắc làm sạch (CSV dựng tại chỗ)."""
from __future__ import annotations

from datetime import date

import pytest

from app import config
from app.services import excel_ingest
from app.services.excel_ingest import LoiDuLieu

COT = (
    "Mã khách hàng,Tên khách hàng,Nhân viên phụ trách,Kỳ báo cáo,Mã vận đơn,"
    "Ngày hoàn thành,Nhóm dịch vụ,Doanh thu thuần (VNĐ),Trạng thái đơn\n"
)

KY = "Kỳ 09–11/2026"
THAM_SO = dict(
    ten_ky=KY,
    ngay_bat_dau=date(2026, 9, 1),
    ngay_ket_thuc=date(2026, 11, 30),
    ngay_phan_tich=date(2026, 12, 1),
)


def _csv(dong: list[str], tieu_de: bool = True) -> bytes:
    return (COT if tieu_de else "" ) .encode() + "".join(d + "\n" for d in dong).encode()


def _chay(noi_dung: bytes, ten: str = "test.csv", **ghi_de):
    tham_so = dict(THAM_SO)
    tham_so.update(ghi_de)
    dong_tho, thong_tin = excel_ingest.doc_file(noi_dung, ten)
    return excel_ingest.lam_sach(
        dong_tho,
        ten_file=ten,
        ten_ky=tham_so["ten_ky"],
        ngay_bat_dau=tham_so["ngay_bat_dau"],
        ngay_ket_thuc=tham_so["ngay_ket_thuc"],
        ngay_phan_tich=tham_so["ngay_phan_tich"],
        thong_tin=thong_tin,
    )


def dong(ma="KH001", ngay="2026-10-05", tien="1000000", trang_thai="Hoàn tất", mvd="UIL1", ky=KY):
    return f"{ma},Công ty A,Nguyễn Văn An,{ky},{mvd},{ngay},Vận tải container nội địa,{tien},{trang_thai}"


# --------------------------------------------------------------------------- #
# Đọc file
# --------------------------------------------------------------------------- #
def test_csv_hop_le_doc_dung():
    kq = _chay(_csv([dong(), dong(ma="KH002", mvd="UIL2")]))
    assert kq.tong_dong_tho == 2
    assert kq.dong_hop_le == 2
    assert kq.sach[0].doanh_thu == 1_000_000
    assert kq.sach[0].ngay == date(2026, 10, 5)


def test_tieu_de_nam_duoi_vai_dong_trang_tri():
    noi_dung = "BẢNG DỮ LIỆU GIAO DỊCH\nGhi chú: số liệu quý\n\n" + COT + dong() + "\n"
    kq = _chay(noi_dung.encode())
    assert kq.dong_hop_le == 1


def test_bo_qua_dong_tong_cong():
    noi_dung = COT + dong() + "\nTổng cộng,,,,,,,,,,\n"
    kq = _chay(noi_dung.encode())
    assert kq.tong_dong_tho == 1
    assert kq.so_dong_tong_cong == 1


def test_thieu_cot_bao_ro_ten_cot():
    noi_dung = "Mã khách hàng,Tên khách hàng,Mã vận đơn\nKH001,Công ty A,UIL1\n"
    with pytest.raises(LoiDuLieu) as loi:
        _chay(noi_dung.encode())
    assert loi.value.ma_loi == "FILE_THIEU_COT"
    assert "Doanh thu thuần (VNĐ)" in loi.value.thong_bao
    assert "Trạng thái đơn" in loi.value.thong_bao


def test_file_rong():
    with pytest.raises(LoiDuLieu) as loi:
        _chay(COT.encode())
    assert loi.value.ma_loi == "FILE_RONG"


def test_duoi_file_khong_hop_le():
    with pytest.raises(LoiDuLieu) as loi:
        excel_ingest.doc_file(b"abc", "du-lieu.txt")
    assert loi.value.ma_loi == "FILE_SAI_DINH_DANG"


def test_sai_ky_bao_cao():
    noi_dung = _csv([dong(ky="Q3/2025")])
    with pytest.raises(LoiDuLieu) as loi:
        _chay(noi_dung)
    assert loi.value.ma_loi == "FILE_SAI_KY"
    assert "Q3/2025" in loi.value.thong_bao


def test_ky_bao_cao_de_trong_van_nhan():
    noi_dung = _csv([dong(ky="")])
    assert _chay(noi_dung).dong_hop_le == 1


def test_ky_bao_cao_viet_khac_dang_van_khop():
    # "Quý 3/2026" và "Q3-2026" phải được chuẩn hoá về cùng một kỳ.
    noi_dung = _csv([dong(ky="Quý 3-2026")])
    kq = _chay(noi_dung, ten_ky="Q3/2026")
    assert kq.dong_hop_le == 1


# --------------------------------------------------------------------------- #
# Làm sạch
# --------------------------------------------------------------------------- #
def test_don_chua_hoan_tat_bi_loai():
    noi_dung = _csv([dong(), dong(trang_thai="Đã hủy", mvd="UIL2")])
    kq = _chay(noi_dung)
    assert kq.dong_hop_le == 1
    assert kq.bi_loai[0].ly_do == "Đơn chưa hoàn tất"


def test_trung_ma_van_don_chi_giu_dong_dau():
    noi_dung = _csv([dong(), dong(mvd="UIL1", tien="2000000")])
    kq = _chay(noi_dung)
    assert kq.dong_hop_le == 1
    assert kq.sach[0].doanh_thu == 1_000_000
    assert kq.theo_ly_do["trung_ma"] == 1


def test_doanh_thu_khong_duong_bi_loai():
    noi_dung = _csv([dong(tien="0"), dong(tien="-500", mvd="UIL2"), dong(tien="", mvd="UIL3"), dong(mvd="UIL4")])
    kq = _chay(noi_dung)
    assert kq.dong_hop_le == 1
    assert kq.theo_ly_do["thieu_so_lieu"] == 3


def test_ngay_khong_doc_duoc_bi_loai():
    noi_dung = _csv([dong(ngay=""), dong(ngay="hôm qua", mvd="UIL2"), dong(mvd="UIL3")])
    kq = _chay(noi_dung)
    assert kq.dong_hop_le == 1
    assert kq.theo_ly_do["thieu_so_lieu"] == 2


def test_ngoai_khoang_thoi_gian_cua_ky():
    noi_dung = _csv([dong(ngay="2026-08-15"), dong()])
    kq = _chay(noi_dung)
    assert kq.dong_hop_le == 1
    assert kq.theo_ly_do["ngoai_khoang"] == 1


def test_ma_khach_noi_bo_bi_loai(monkeypatch):
    monkeypatch.setattr(config, "MA_KHACH_NOI_BO", ("KH900",))
    noi_dung = _csv([dong(ma="KH900"), dong(ma="KH001")])
    kq = _chay(noi_dung)
    assert kq.dong_hop_le == 1
    assert kq.theo_ly_do["ma_noi_bo"] == 1


def test_khong_con_dong_hop_le_thi_bao_loi():
    noi_dung = _csv([dong(trang_thai="Đã hủy")])
    with pytest.raises(LoiDuLieu) as loi:
        _chay(noi_dung)
    assert loi.value.ma_loi == "DU_LIEU_KHONG_HOP_LE"


# --------------------------------------------------------------------------- #
# Đọc số và ngày
# --------------------------------------------------------------------------- #
@pytest.mark.parametrize(
    "chuoi,mong_doi",
    [
        (1150700000, 1_150_700_000),
        ("1.150.700.000", 1_150_700_000),
        ("1,150,700", 1_150_700),
        ("1.150.700,50", 1_150_700.5),
        ("203100000 đ", 203_100_000),
        ("1150700000 VNĐ", 1_150_700_000),
        ("", None),
        ("không rõ", None),
    ],
)
def test_doc_so(chuoi, mong_doi):
    assert excel_ingest.doc_so(chuoi) == mong_doi


@pytest.mark.parametrize(
    "chuoi,mong_doi",
    [
        ("2026-06-25", date(2026, 6, 25)),
        ("25/06/2026", date(2026, 6, 25)),
        ("25-6-2026", date(2026, 6, 25)),
        ("2026-06-25 00:00:00", date(2026, 6, 25)),
        ("25/06/2026 14:30", date(2026, 6, 25)),
        ("", None),
        ("tháng 6", None),
        (45864, date(2025, 7, 26)),
    ],
)
def test_doc_ngay(chuoi, mong_doi):
    assert excel_ingest.doc_ngay(chuoi) == mong_doi


def test_doc_file_xls_cu():
    """File .xls (BIFF) cũ vẫn đọc được nhờ xlrd; bỏ qua nếu máy chưa có xlwt để sinh file."""
    xlwt = pytest.importorskip("xlwt")
    import io

    wb = xlwt.Workbook()
    ws = wb.add_sheet("Du_Lieu")
    ws.write(0, 0, "BẢNG DỮ LIỆU GIAO DỊCH")
    cot = [
        "Mã khách hàng", "Tên khách hàng", "Nhân viên phụ trách", "Kỳ báo cáo", "Mã vận đơn",
        "Ngày hoàn thành", "Nhóm dịch vụ", "Doanh thu thuần (VNĐ)", "Trạng thái đơn",
    ]
    for j, ten in enumerate(cot):
        ws.write(3, j, ten)
    for i, r in enumerate(
        [
            ("KH001", "Công ty A", "Nguyễn Văn An", KY, "UIL1", "2026-10-05", "Vận tải container nội địa", 1500000, "Hoàn tất"),
            ("KH002", "Công ty B", "Nguyễn Văn An", KY, "UIL2", "15/10/2026", "Kho bãi & Phân phối", 2500000, "Hoàn tất"),
        ],
        start=4,
    ):
        for j, v in enumerate(r):
            ws.write(i, j, v)
    buf = io.BytesIO()
    wb.save(buf)

    kq = _chay(buf.getvalue(), ten="thu-nghiem.xls")
    assert kq.dong_hop_le == 2
    assert kq.sach[0].doanh_thu == 1_500_000
    assert kq.sach[1].ngay == date(2026, 10, 15)
