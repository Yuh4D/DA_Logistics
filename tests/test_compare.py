# -*- coding: utf-8 -*-
"""Kiểm tra phép so sánh hai kỳ do người dùng chọn.

Dữ liệu dựng tay để kiểm tra bất biến của ma trận, không phụ thuộc K-Means
tạo ra nhóm nào — chỉ kiểm tra tổng, hướng dịch chuyển và tập khách chung.
"""
from __future__ import annotations

from datetime import date

from app.services import compare
from app.services.rfm import DongRfm

KY_TRUOC = {
    "id": 1,
    "ten": "Kỳ 06–08/2026",
    "nhan": "Kỳ 06–08/2026",
    "phien_ban": 1,
    "k": 4,
    "ngay_bat_dau": "2026-06-01",
    "ngay_ket_thuc": "2026-08-31",
    "ngay_phan_tich": "2026-09-01",
}
KY_NAY = {
    "id": 2,
    "ten": "Kỳ 09–11/2026",
    "nhan": "Kỳ 09–11/2026",
    "phien_ban": 1,
    "k": 4,
    "ngay_bat_dau": "2026-09-01",
    "ngay_ket_thuc": "2026-11-30",
    "ngay_phan_tich": "2026-12-01",
}


def _khach(ma: str, r: int, f: int, m: int, dr: float, df: float, dm: float) -> DongRfm:
    return DongRfm(
        ma=ma,
        ten=f"Công ty {ma}",
        nhan_vien="Nguyễn Văn An",
        ngay_gan_nhat=date(2026, 11, 1),
        r=r,
        f=f,
        m=m,
        diem_r=dr,
        diem_f=df,
        diem_m=dm,
        diem_tong=round(0.3 * dr + 0.35 * df + 0.35 * dm, 1),
    )


def _bon_cum(nhan: str) -> list[DongRfm]:
    """8 khách nằm gọn trong 4 góc của không gian điểm 0–100."""
    goc = [(95, 90, 95), (80, 70, 75), (55, 40, 45), (20, 15, 10)]
    ds = []
    for i, (dr, df, dm) in enumerate(goc):
        for j in range(2):
            ma = f"{nhan}{i}{j}"
            ds.append(_khach(ma, 5 + i * 20 + j, 8 - i, 1_000_000_000 - i * 200_000_000 - j * 10_000_000, dr, df, dm))
    return ds


def test_chi_doi_chieu_khach_co_o_ca_hai_ky():
    truoc = _bon_cum("A")
    nay = [d for d in _bon_cum("A") if d.ma != "A00"]  # mất 1 khách
    nay.append(_khach("MOI01", 3, 9, 1_500_000_000, 99, 95, 99))  # thêm 1 khách
    ss = compare.so_sanh(ky_nay=KY_NAY, ky_truoc=KY_TRUOC, rfm_nay=nay, rfm_truoc=truoc)

    assert ss["chung"]["so_khach_chung"] == 7
    assert ss["chung"]["so_chi_ky_truoc"] == 1
    assert ss["chung"]["so_chi_ky_nay"] == 1
    assert [x["ma"] for x in ss["chung"]["chi_ky_truoc"]] == ["A00"]
    assert [x["ma"] for x in ss["chung"]["chi_ky_nay"]] == ["MOI01"]


def test_ma_tran_4x4_cong_dung_tong():
    truoc = _bon_cum("A")
    nay = _bon_cum("A")
    # Đảo điểm của 2 khách để chúng đổi nhóm.
    nay[0].diem_r, nay[0].diem_f, nay[0].diem_m = 20, 15, 10
    nay[7].diem_r, nay[7].diem_f, nay[7].diem_m = 95, 90, 95
    ss = compare.so_sanh(ky_nay=KY_NAY, ky_truoc=KY_TRUOC, rfm_nay=nay, rfm_truoc=truoc)

    o = ss["ma_tran"]["o"]
    assert len(o) == 4 and all(len(r) == 4 for r in o)
    assert sum(sum(r) for r in o) == 8
    assert ss["ma_tran"]["tong_hang"] == [sum(r) for r in o]
    assert sum(ss["ma_tran"]["tong_cot"]) == 8
    assert ss["thong_ke"]["giu_nguyen"] + ss["thong_ke"]["thang_hang"] + ss["thong_ke"]["tut_hang"] == 8
    assert len(ss["doi_nhom"]) == ss["thong_ke"]["thang_hang"] + ss["thong_ke"]["tut_hang"]


def test_danh_sach_doi_nhom_dung_hang_va_cheo():
    truoc = _bon_cum("A")
    nay = _bon_cum("A")
    nay[0].diem_r, nay[0].diem_f, nay[0].diem_m = 20, 15, 10
    ss = compare.so_sanh(ky_nay=KY_NAY, ky_truoc=KY_TRUOC, rfm_nay=nay, rfm_truoc=truoc)

    for d in ss["doi_nhom"]:
        assert d["nhom_truoc_thu_tu"] != d["nhom_nay_thu_tu"]
        di_len = d["nhom_nay_thu_tu"] < d["nhom_truoc_thu_tu"]
        assert d["bien_dong"] == ("Thăng hạng" if di_len else "Tụt hạng")
        assert d["m_chenh"] == d["m_nay"] - d["m_truoc"]


def test_trung_binh_rfm_tinh_tren_tap_khach_chung():
    truoc = _bon_cum("A")
    nay = _bon_cum("A")
    for d in nay:
        d.r += 10
        d.f += 1
        d.m += 100_000_000
    nay.append(_khach("MOI01", 0, 20, 9_000_000_000, 99, 99, 99))
    ss = compare.so_sanh(ky_nay=KY_NAY, ky_truoc=KY_TRUOC, rfm_nay=nay, rfm_truoc=truoc)

    tb = {x["chi_so"]: x for x in ss["trung_binh"]}
    assert tb["R"]["chenh"] == 10
    assert tb["F"]["chenh"] == 1
    assert tb["M"]["chenh"] == 100_000_000
    assert tb["R"]["tot_hon"] is False  # R tăng là xấu
    assert tb["M"]["tot_hon"] is True
    # Khách mới (M rất lớn) không được kéo lệch bình quân của tập chung.
    assert tb["M"]["nay"] < 1_000_000_000


def test_canh_bao_khi_mot_ky_dung_k_khac_4():
    nay = dict(KY_NAY, k=3)
    ss = compare.so_sanh(ky_nay=nay, ky_truoc=KY_TRUOC, rfm_nay=_bon_cum("A"), rfm_truoc=_bon_cum("A"))
    assert ss["k_so_sanh"] == 4
    assert any("K = 4" in c for c in ss["canh_bao"])
    assert len(ss["ma_tran"]["hang"]) == 4
