# -*- coding: utf-8 -*-
"""So sánh hai kỳ phân tích do người dùng tự chọn.

Nguyên tắc theo yêu cầu nghiệp vụ:
- Hai kỳ luôn được lập lại phân nhóm với **cùng K = 4** trước khi dựng ma trận,
  kể cả khi một kỳ đã được phân tích với K khác.
- Chỉ đối chiếu những khách hàng **có mã xuất hiện ở cả hai kỳ**.
- Bảng RFM bình quân tính trên đúng nhóm khách chung đó (cùng một tập khách),
  nên chênh lệch giữa hai kỳ là so sánh cùng người, cùng kỳ.
- "Thăng hạng" = nhóm mới có M trung bình cao hơn nhóm cũ (thứ hạng nhỏ hơn).
"""
from __future__ import annotations

from typing import Any

from . import clustering
from .clustering import Cum
from .rfm import DongRfm

K_SO_SANH = 4


def _bq(gia_tri: list[float]) -> float:
    return round(sum(gia_tri) / len(gia_tri), 2) if gia_tri else 0.0


def _so_sanh_chi_so(
    chi_so: str,
    nhan: str,
    don_vi: str,
    nay: float,
    truoc: float,
    diem_nay: float | None,
    diem_truoc: float | None,
    tot_khi_giam: bool,
) -> dict[str, Any]:
    chenh = round(nay - truoc, 2)
    huong = "tang" if chenh > 0 else ("giam" if chenh < 0 else "bang")
    tot_hon = None
    if chenh != 0:
        tot_hon = (chenh < 0) if tot_khi_giam else (chenh > 0)
    return {
        "chi_so": chi_so,
        "nhan": nhan,
        "don_vi": don_vi,
        "nay": nay,
        "truoc": truoc,
        "chenh": chenh,
        "chenh_pct": round(chenh / truoc * 100, 2) if truoc else None,
        "huong": huong,
        "tot_hon": tot_hon,
        "diem_nay": diem_nay,
        "diem_truoc": diem_truoc,
        "diem_chenh": round((diem_nay or 0) - (diem_truoc or 0), 2) if diem_nay is not None and diem_truoc is not None else None,
    }


def so_sanh(
    *,
    ky_nay: dict,
    ky_truoc: dict,
    rfm_nay: list[DongRfm],
    rfm_truoc: list[DongRfm],
) -> dict[str, Any]:
    """Trả toàn bộ dữ liệu cho màn so sánh."""
    canh_bao: list[str] = []
    if ky_nay["k"] != K_SO_SANH or ky_truoc["k"] != K_SO_SANH:
        canh_bao.append(
            f"Ma trận dịch chuyển luôn lập với K = {K_SO_SANH}. "
            f"Kỳ “{ky_nay['ten']}” đã phân tích với K = {ky_nay['k']}, "
            f"kỳ “{ky_truoc['ten']}” với K = {ky_truoc['k']}; "
            "hai kỳ được phân nhóm lại theo K = 4 để so sánh công bằng."
        )

    try:
        cum_nay: list[Cum] = clustering.cum_tu_rfm(rfm_nay, K_SO_SANH)
        cum_truoc: list[Cum] = clustering.cum_tu_rfm(rfm_truoc, K_SO_SANH)
    except clustering.LoiPhanCum as exc:
        raise ValueError(exc.thong_bao) from exc

    nhom_nay = {d.ma: d for d in rfm_nay}
    nhom_truoc = {d.ma: d for d in rfm_truoc}
    # Thứ hạng và tên nhóm lấy từ lần phân nhóm lại với K = 4, không dựa vào
    # nhãn đã lưu của kỳ (kỳ có thể đã được phân tích với K khác).
    hang_theo_ma = {ma: c.so_thu_tu for c in cum_truoc for ma in c.danh_sach_ma}
    cot_theo_ma = {ma: c.so_thu_tu for c in cum_nay for ma in c.danh_sach_ma}
    ten_hang = {c.so_thu_tu: c.ten for c in cum_truoc}
    ten_cot = {c.so_thu_tu: c.ten for c in cum_nay}
    chung = sorted(set(nhom_nay) & set(nhom_truoc))
    chi_nay = sorted(set(nhom_nay) - set(nhom_truoc))
    chi_truoc = sorted(set(nhom_truoc) - set(nhom_nay))

    if not chung:
        raise ValueError(
            "Hai kỳ không có khách hàng nào trùng mã. "
            "Hãy kiểm tra lại mã khách hàng trong hai file dữ liệu."
        )

    # --- Bảng RFM bình quân trên tập khách chung ---
    def lay(d: DongRfm, truong: str) -> float:
        return float(getattr(d, truong))

    nay_r = _bq([lay(nhom_nay[m], "r") for m in chung])
    nay_f = _bq([lay(nhom_nay[m], "f") for m in chung])
    nay_m = _bq([lay(nhom_nay[m], "m") for m in chung])
    truoc_r = _bq([lay(nhom_truoc[m], "r") for m in chung])
    truoc_f = _bq([lay(nhom_truoc[m], "f") for m in chung])
    truoc_m = _bq([lay(nhom_truoc[m], "m") for m in chung])
    nay_dr = _bq([lay(nhom_nay[m], "diem_r") for m in chung])
    nay_df = _bq([lay(nhom_nay[m], "diem_f") for m in chung])
    nay_dm = _bq([lay(nhom_nay[m], "diem_m") for m in chung])
    nay_dt = _bq([lay(nhom_nay[m], "diem_tong") for m in chung])
    truoc_dr = _bq([lay(nhom_truoc[m], "diem_r") for m in chung])
    truoc_df = _bq([lay(nhom_truoc[m], "diem_f") for m in chung])
    truoc_dm = _bq([lay(nhom_truoc[m], "diem_m") for m in chung])
    truoc_dt = _bq([lay(nhom_truoc[m], "diem_tong") for m in chung])

    trung_binh = [
        _so_sanh_chi_so("R", "Recency — số ngày kể từ lô gần nhất", "ngày", nay_r, truoc_r,
                        nay_dr, truoc_dr, tot_khi_giam=True),
        _so_sanh_chi_so("F", "Frequency — số lô trong kỳ", "lô", nay_f, truoc_f,
                        nay_df, truoc_df, tot_khi_giam=False),
        _so_sanh_chi_so("M", "Monetary — doanh thu bình quân", "đồng", nay_m, truoc_m,
                        nay_dm, truoc_dm, tot_khi_giam=False),
        _so_sanh_chi_so("RFM", "Điểm RFM tổng hợp 0–100", "điểm", nay_dt, truoc_dt,
                        nay_dt, truoc_dt, tot_khi_giam=False),
    ]

    # --- Tổng hợp theo kỳ ---
    def tong_hop(ds: list[DongRfm], ky: dict) -> dict:
        return {
            "ten": ky["ten"],
            "nhan": ky.get("nhan", ky["ten"]),
            "phien_ban": ky.get("phien_ban", 1),
            "ngay_ket_thuc": ky["ngay_ket_thuc"],
            "ngay_phan_tich": ky["ngay_phan_tich"],
            "so_khach": len(ds),
            "so_lo": sum(d.f for d in ds),
            "tong_doanh_thu": sum(d.m for d in ds),
            "r_tb": round(sum(d.r for d in ds) / len(ds), 2) if ds else 0,
            "f_tb": round(sum(d.f for d in ds) / len(ds), 2) if ds else 0,
            "m_tb": round(sum(d.m for d in ds) / len(ds)) if ds else 0,
        }

    # --- Ma trận dịch chuyển 4×4 (chỉ khách chung) ---
    o = [[0 for _ in range(K_SO_SANH)] for _ in range(K_SO_SANH)]
    doi_nhom: list[dict] = []
    giu_nguyen = thang_hang = tut_hang = 0
    for ma in chung:
        d_nay, d_truoc = nhom_nay[ma], nhom_truoc[ma]
        hang_so = hang_theo_ma[ma]
        cot_so = cot_theo_ma[ma]
        hang, cot = hang_so - 1, cot_so - 1
        if 0 <= hang < K_SO_SANH and 0 <= cot < K_SO_SANH:
            o[hang][cot] += 1
        if hang_so == cot_so:
            giu_nguyen += 1
            continue
        len_luot = cot_so < hang_so
        if len_luot:
            thang_hang += 1
        else:
            tut_hang += 1
        doi_nhom.append(
            {
                "ma": ma,
                "ten": d_nay.ten,
                "nhan_vien": d_nay.nhan_vien,
                "nhom_truoc": ten_hang[hang_so],
                "nhom_truoc_thu_tu": hang_so,
                "nhom_nay": ten_cot[cot_so],
                "nhom_nay_thu_tu": cot_so,
                "bien_dong": "Thăng hạng" if len_luot else "Tụt hạng",
                "r_truoc": d_truoc.r, "r_nay": d_nay.r,
                "f_truoc": d_truoc.f, "f_nay": d_nay.f,
                "m_truoc": d_truoc.m, "m_nay": d_nay.m,
                "m_chenh": d_nay.m - d_truoc.m,
                "diem_truoc": d_truoc.diem_tong, "diem_nay": d_nay.diem_tong,
            }
        )
    doi_nhom.sort(key=lambda x: (x["nhom_nay_thu_tu"] or 0, -abs(x["m_chenh"])))

    hang_labels = [
        {"so_thu_tu": c.so_thu_tu, "ten": c.ten, "so_kh": c.so_kh} for c in cum_truoc
    ]
    cot_labels = [
        {"so_thu_tu": c.so_thu_tu, "ten": c.ten, "so_kh": c.so_kh} for c in cum_nay
    ]

    # Khách chỉ có ở một kỳ — xếp vào nhóm của chính kỳ đó.
    chi_ky_nay_chi_tiet = [
        {
            "ma": ma,
            "ten": nhom_nay[ma].ten,
            "nhom": ten_cot[cot_theo_ma[ma]],
            "so_thu_tu": cot_theo_ma[ma],
            "r": nhom_nay[ma].r,
            "f": nhom_nay[ma].f,
            "m": nhom_nay[ma].m,
        }
        for ma in chi_nay
    ]
    chi_ky_truoc_chi_tiet = [
        {
            "ma": ma,
            "ten": nhom_truoc[ma].ten,
            "nhom": ten_hang[hang_theo_ma[ma]],
            "so_thu_tu": hang_theo_ma[ma],
            "r": nhom_truoc[ma].r,
            "f": nhom_truoc[ma].f,
            "m": nhom_truoc[ma].m,
        }
        for ma in chi_truoc
    ]

    if chi_nay:
        canh_bao.append(
            f"{len(chi_nay)} khách chỉ có ở kỳ “{ky_nay['ten']}” (mới phát sinh) "
            "nên không đưa vào ma trận dịch chuyển."
        )
    if chi_truoc:
        canh_bao.append(
            f"{len(chi_truoc)} khách chỉ có ở kỳ “{ky_truoc['ten']}” (không phát sinh ở kỳ này) "
            "nên không đưa vào ma trận dịch chuyển."
        )

    return {
        "ky_nay": {
            "id": ky_nay["id"],
            "ten": ky_nay["ten"],
            "nhan": ky_nay.get("nhan", ky_nay["ten"]),
            "phien_ban": ky_nay.get("phien_ban", 1),
            "k": ky_nay["k"],
            "ngay_bat_dau": ky_nay["ngay_bat_dau"],
            "ngay_ket_thuc": ky_nay["ngay_ket_thuc"],
            "ngay_phan_tich": ky_nay["ngay_phan_tich"],
        },
        "ky_truoc": {
            "id": ky_truoc["id"],
            "ten": ky_truoc["ten"],
            "nhan": ky_truoc.get("nhan", ky_truoc["ten"]),
            "phien_ban": ky_truoc.get("phien_ban", 1),
            "k": ky_truoc["k"],
            "ngay_bat_dau": ky_truoc["ngay_bat_dau"],
            "ngay_ket_thuc": ky_truoc["ngay_ket_thuc"],
            "ngay_phan_tich": ky_truoc["ngay_phan_tich"],
        },
        "k_so_sanh": K_SO_SANH,
        "chung": {
            "so_khach_chung": len(chung),
            "so_chi_ky_nay": len(chi_nay),
            "so_chi_ky_truoc": len(chi_truoc),
            "chi_ky_nay": chi_ky_nay_chi_tiet,
            "chi_ky_truoc": chi_ky_truoc_chi_tiet,
        },
        "trung_binh": trung_binh,
        "tong_hop": {
            "nay": tong_hop(rfm_nay, ky_nay),
            "truoc": tong_hop(rfm_truoc, ky_truoc),
        },
        "ma_tran": {
            "hang": hang_labels,
            "cot": cot_labels,
            "o": o,
            "tong_hang": [sum(r) for r in o],
            "tong_cot": [sum(o[i][j] for i in range(K_SO_SANH)) for j in range(K_SO_SANH)],
        },
        "thong_ke": {
            "giu_nguyen": giu_nguyen,
            "thang_hang": thang_hang,
            "tut_hang": tut_hang,
            "moi_phat_sinh": len(chi_nay),
            "khong_phat_sinh": len(chi_truoc),
            "tong_khach_chung": len(chung),
        },
        "doi_nhom": doi_nhom,
        "canh_bao": canh_bao,
    }
