# -*- coding: utf-8 -*-
"""Tính chỉ số RFM và điểm chuẩn hoá 0–100 cho một kỳ.

Công thức đã kiểm chứng ngược trên workbook (lệch tối đa 0,07 điểm):

    diem_R  = (maxR − R) / (maxR − minR) × 100      R nhỏ = tốt
    diem_F  = (F − minF) / (maxF − minF) × 100      F lớn = tốt
    diem_M  = (ln M − min lnM) / (max lnM − min lnM) × 100
    diem_tổng = 0,30 × diem_R + 0,35 × diem_F + 0,35 × diem_M

Xem docs/03_DATA_CONTRACT.md mục 3 và 4.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from datetime import date

from .excel_ingest import DongSach

TRONG_SO = {"r": 0.30, "f": 0.35, "m": 0.35}


@dataclass
class DongRfm:
    """Chỉ số của một khách hàng trong một kỳ."""

    ma: str
    ten: str
    nhan_vien: str
    ngay_gan_nhat: date
    r: int
    f: int
    m: int
    diem_r: float = 0.0
    diem_f: float = 0.0
    diem_m: float = 0.0
    diem_tong: float = 0.0
    nhom_thu_tu: int | None = None
    nhom_ten: str | None = None
    canh_bao: str = ""
    nhom_dich_vu: str = ""


@dataclass
class KetQuaRfm:
    ngay_phan_tich: date
    khach: list[DongRfm] = field(default_factory=list)
    so_khach: int = 0
    so_lo: int = 0
    tong_doanh_thu: int = 0
    r_tb: float = 0.0
    f_tb: float = 0.0
    m_tb: float = 0.0
    r_min: int = 0
    r_max: int = 0
    f_min: int = 0
    f_max: int = 0
    m_min: int = 0
    m_max: int = 0
    canh_bao: list[str] = field(default_factory=list)

    def dong_de_luu(self) -> list[dict]:
        return [
            {
                "ma": d.ma,
                "ten": d.ten,
                "nhan_vien": d.nhan_vien,
                "ngay_gan_nhat": d.ngay_gan_nhat.isoformat(),
                "r": d.r,
                "f": d.f,
                "m": d.m,
                "diem_r": d.diem_r,
                "diem_f": d.diem_f,
                "diem_m": d.diem_m,
                "diem_tong": d.diem_tong,
                "nhom_thu_tu": d.nhom_thu_tu,
                "nhom_ten": d.nhom_ten,
                "canh_bao": d.canh_bao,
            }
            for d in self.khach
        ]


def _chuan_hoa_diem(gia_tri: list[int], *_, nghich: bool) -> list[float]:
    """Chuẩn hoá min–max về 0–100; nghịch=True dùng cho R."""
    lo, hi = min(gia_tri), max(gia_tri)
    if hi == lo:
        # Mọi khách bằng nhau: không phân biệt được, trả mức trung tính.
        return [50.0 for _ in gia_tri]
    if nghich:
        return [round((hi - v) / (hi - lo) * 100, 1) for v in gia_tri]
    return [round((v - lo) / (hi - lo) * 100, 1) for v in gia_tri]


def _chuan_hoa_log(gia_tri: list[int]) -> list[float]:
    """Chuẩn hoá logarit tự nhiên của M về 0–100."""
    ln = [math.log(v) for v in gia_tri]
    lo, hi = min(ln), max(ln)
    if hi == lo:
        return [50.0 for _ in gia_tri]
    return [round((v - lo) / (hi - lo) * 100, 1) for v in ln]


def tinh_rfm(rows: list[DongSach], ngay_phan_tich: date) -> KetQuaRfm:
    """Gộp theo mã khách, tính R/F/M thô và điểm 0–100."""
    if not rows:
        raise ValueError("Không có dòng hợp lệ nào để tính RFM.")

    gom: dict[str, dict] = {}
    for d in rows:
        a = gom.get(d.ma_khach)
        if a is None:
            gom[d.ma_khach] = {
                "ten": d.ten_khach,
                "nhan_vien": d.nhan_vien,
                "f": 1,
                "m": d.doanh_thu,
                "cuoi": d.ngay,
                "dich_vu": {d.nhom_dich_vu} if d.nhom_dich_vu else set(),
            }
        else:
            a["f"] += 1
            a["m"] += d.doanh_thu
            if d.ngay > a["cuoi"]:
                a["cuoi"] = d.ngay
            if not a["ten"] and d.ten_khach:
                a["ten"] = d.ten_khach
            if not a["nhan_vien"] and d.nhan_vien:
                a["nhan_vien"] = d.nhan_vien
            if d.nhom_dich_vu:
                a["dich_vu"].add(d.nhom_dich_vu)

    kq = KetQuaRfm(ngay_phan_tich=ngay_phan_tich)
    for ma, a in sorted(gom.items()):
        r = (ngay_phan_tich - a["cuoi"]).days
        kq.khach.append(
            DongRfm(
                ma=ma,
                ten=a["ten"] or ma,
                nhan_vien=a["nhan_vien"],
                ngay_gan_nhat=a["cuoi"],
                r=r,
                f=a["f"],
                m=a["m"],
                nhom_dich_vu=", ".join(sorted(a["dich_vu"])),
            )
        )

    kq.so_khach = len(kq.khach)
    kq.so_lo = sum(d.f for d in kq.khach)
    kq.tong_doanh_thu = sum(d.m for d in kq.khach)
    kq.r_tb = round(sum(d.r for d in kq.khach) / kq.so_khach, 2)
    kq.f_tb = round(kq.so_lo / kq.so_khach, 2)
    kq.m_tb = round(kq.tong_doanh_thu / kq.so_khach)

    ds_r = [d.r for d in kq.khach]
    ds_f = [d.f for d in kq.khach]
    ds_m = [d.m for d in kq.khach]
    kq.r_min, kq.r_max = min(ds_r), max(ds_r)
    kq.f_min, kq.f_max = min(ds_f), max(ds_f)
    kq.m_min, kq.m_max = min(ds_m), max(ds_m)

    if min(ds_r) < 0:
        kq.canh_bao.append(
            "Có khách hàng phát sinh giao dịch sau ngày chốt RFM (R âm). "
            "Kiểm tra lại ngày chốt hoặc dữ liệu đầu vào."
        )

    diem_r = _chuan_hoa_diem(ds_r, nghich=True)
    diem_f = _chuan_hoa_diem(ds_f, nghich=False)
    diem_m = _chuan_hoa_log(ds_m)
    for d, dr, df, dm in zip(kq.khach, diem_r, diem_f, diem_m):
        d.diem_r = dr
        d.diem_f = df
        d.diem_m = dm
        d.diem_tong = round(TRONG_SO["r"] * dr + TRONG_SO["f"] * df + TRONG_SO["m"] * dm, 1)
        d.canh_bao = _canh_bao(d)

    return kq


def _canh_bao(d: DongRfm) -> str:
    """Cảnh báo sớm theo ngưỡng cố định, ghi rõ ngưỡng để người đọc kiểm chứng."""
    ds = []
    if d.r > 45:
        ds.append("R > 45 ngày")
    if d.f == 1:
        ds.append("Chỉ 1 lô trong kỳ")
    return " · ".join(ds)
