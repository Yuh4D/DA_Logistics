# -*- coding: utf-8 -*-
"""Ghép các bước: đọc file → làm sạch → tính RFM → phân cụm, và phần lưu trữ kỳ.

Một hàm duy nhất `chay_pipeline` để cả luồng "kiểm tra" (chưa lưu) lẫn "xác nhận"
(có lưu) dùng chung một phép tính — tránh chuyện xem trước một đằng, chạy ra một nẻo.
"""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path
from typing import Any

from .. import config
from . import clustering, excel_ingest, rfm
from .excel_ingest import DongTho, KetQuaLamSach, LoiDuLieu
from .rfm import DongRfm, KetQuaRfm


@dataclass
class KhongPhatSinh:
    ma: str
    ten: str
    nhan_vien: str
    so_dong_tho: int
    ly_do: str


@dataclass
class KetQuaPhanTich:
    lam_sach: KetQuaLamSach
    rfm: KetQuaRfm
    cum: list[clustering.Cum]
    k: int
    k_scan: list[dict]
    khong_phat_sinh: list[KhongPhatSinh] = field(default_factory=list)

    @property
    def tong_hop(self) -> dict[str, Any]:
        return {
            "so_khach": self.rfm.so_khach,
            "so_lo": self.rfm.so_lo,
            "tong_doanh_thu": self.rfm.tong_doanh_thu,
            "r_tb": self.rfm.r_tb,
            "f_tb": self.rfm.f_tb,
            "m_tb": self.rfm.m_tb,
            "r_min": self.rfm.r_min,
            "r_max": self.rfm.r_max,
            "f_min": self.rfm.f_min,
            "f_max": self.rfm.f_max,
            "m_min": self.rfm.m_min,
            "m_max": self.rfm.m_max,
            "so_khach_khong_phat_sinh": len(self.khong_phat_sinh),
            "so_khach_canh_bao": sum(1 for d in self.rfm.khach if d.canh_bao),
        }


def _tim_khong_phat_sinh(dong_tho: list[DongTho], kq: KetQuaLamSach) -> list[KhongPhatSinh]:
    """Khách có dòng trong file nhưng không còn lô hợp lệ nào trong kỳ."""
    co_dong: dict[str, list[DongTho]] = {}
    for d in dong_tho:
        if d.ma_khach:
            co_dong.setdefault(d.ma_khach, []).append(d)
    da_phan_cum = {d.ma_khach for d in kq.sach}

    # Lý do phổ biến nhất của từng khách bị loại.
    ly_do_theo_khach: dict[str, dict[str, int]] = {}
    for d in kq.bi_loai:
        if d.ma_khach:
            ly_do_theo_khach.setdefault(d.ma_khach, {})
            ly_do_theo_khach[d.ma_khach][d.ly_do] = ly_do_theo_khach[d.ma_khach].get(d.ly_do, 0) + 1

    ket_qua: list[KhongPhatSinh] = []
    for ma, ds in sorted(co_dong.items()):
        if ma in da_phan_cum:
            continue
        ly_do = ""
        if ma in ly_do_theo_khach:
            ly_do = max(ly_do_theo_khach[ma].items(), key=lambda kv: kv[1])[0]
        ten = next((d.ten_khach for d in ds if d.ten_khach), "")
        nhan_vien = next((d.nhan_vien for d in ds if d.nhan_vien), "")
        ket_qua.append(KhongPhatSinh(ma=ma, ten=ten or ma, nhan_vien=nhan_vien, so_dong_tho=len(ds), ly_do=ly_do))
    return ket_qua


def chay_pipeline(
    dong_tho: list[DongTho],
    thong_tin: dict[str, Any],
    *,
    ten_file: str,
    ten_ky: str,
    ngay_bat_dau: date,
    ngay_ket_thuc: date,
    ngay_phan_tich: date,
    k: int | None = None,
) -> KetQuaPhanTich:
    """Chạy toàn bộ phép tính cho một kỳ. Không ghi ra đĩa, không ghi DB."""
    k = int(k or config.K_MAC_DINH)
    if k < config.K_MIN or k > config.K_MAX:
        raise LoiDuLieu(
            "THAM_SO_KHONG_HOP_LE",
            f"Số cụm K phải nằm trong khoảng {config.K_MIN}–{config.K_MAX}. Bạn đang chọn K = {k}.",
        )
    if ngay_bat_dau > ngay_ket_thuc:
        raise LoiDuLieu(
            "THAM_SO_KHONG_HOP_LE",
            "Ngày bắt đầu kỳ đang sau ngày kết thúc. Hãy kiểm tra lại khoảng thời gian.",
        )
    if ngay_phan_tich < ngay_ket_thuc:
        raise LoiDuLieu(
            "THAM_SO_KHONG_HOP_LE",
            "Ngày chốt RFM phải bằng hoặc sau ngày kết thúc kỳ, nếu không R sẽ bị âm.",
        )

    kq_ls = excel_ingest.lam_sach(
        dong_tho,
        ten_file=ten_file,
        ten_ky=ten_ky,
        ngay_bat_dau=ngay_bat_dau,
        ngay_ket_thuc=ngay_ket_thuc,
        ngay_phan_tich=ngay_phan_tich,
        thong_tin=thong_tin,
    )
    kq_rfm = rfm.tinh_rfm(kq_ls.sach, ngay_phan_tich)

    try:
        cum = clustering.phan_cum(kq_rfm.khach, k)
    except clustering.LoiPhanCum as exc:
        raise LoiDuLieu(exc.ma_loi, exc.thong_bao) from exc

    k_scan = clustering.quet_k(kq_rfm.khach)
    khong_phat_sinh = _tim_khong_phat_sinh(dong_tho, kq_ls)

    return KetQuaPhanTich(
        lam_sach=kq_ls,
        rfm=kq_rfm,
        cum=cum,
        k=k,
        k_scan=k_scan,
        khong_phat_sinh=khong_phat_sinh,
    )
