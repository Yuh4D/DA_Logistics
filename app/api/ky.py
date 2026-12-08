# -*- coding: utf-8 -*-
"""Endpoint đọc kết quả đã lưu, so sánh hai kỳ và xuất Excel."""
from __future__ import annotations

import sqlite3
from datetime import date
from urllib.parse import quote

from fastapi import APIRouter, Query, Response

from ..loi import LoiUngDung
from ..services import compare, export_excel, storage
from .deps import KetNoi

router = APIRouter(prefix="/api", tags=["Kỳ phân tích"])


def _ten_file_an_toan(ten: str) -> str:
    """Tên file cho header Content-Disposition (RFC 5987 để giữ dấu tiếng Việt)."""
    return quote(ten)


def _tra_file(noi_dung: bytes, ten: str) -> Response:
    return Response(
        content=noi_dung,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={
            "Content-Disposition": f"attachment; filename=\"export.xlsx\"; filename*=UTF-8''{_ten_file_an_toan(ten)}",
            "Cache-Control": "no-store",
        },
    )


def _ten_ky_file(ky: dict) -> str:
    ten = ky["ten"].replace("/", "-").replace("\\", "-").replace(" ", "_")
    if ky.get("phien_ban", 1) > 1:
        ten += f"_v{ky['phien_ban']}"
    return f"RFM_{ten}.xlsx"


@router.get("/ky", summary="Danh sách các kỳ đã lưu")
def danh_sach_ky(conn: KetNoi) -> dict:
    ds = storage.ds_ky(conn)
    return {"du_lieu": ds, "tong": len(ds)}


@router.get("/ky/{ky_id}", summary="Thông tin một kỳ")
def chi_tiet_ky(ky_id: int, conn: KetNoi) -> dict:
    return storage.lay_ky_hoac_loi(conn, ky_id)


@router.delete("/ky/{ky_id}", summary="Xoá một kỳ (hoặc một phiên bản)")
def xoa_ky(ky_id: int, conn: KetNoi) -> dict:
    ky = storage.lay_ky_hoac_loi(conn, ky_id)
    storage.xoa_ky(conn, ky_id)
    return {"ok": True, "da_xoa": {"id": ky_rut_gon(ky)}}


def ky_rut_gon(ky: dict) -> dict:
    return {"id": ky["id"], "ten": ky["ten"], "phien_ban": ky["phien_ban"]}


@router.get("/ky/{ky_id}/tong-quan", summary="Chỉ tiêu tổng hợp và bảng nhóm")
def tong_quan(ky_id: int, conn: KetNoi) -> dict:
    ky = storage.lay_ky_hoac_loi(conn, ky_id)
    nhom = storage.doc_nhom(conn, ky_id)
    kps = storage.doc_khong_phat_sinh(conn, ky_id)
    # Khoảng giá trị thật của kỳ, dùng để vẽ thanh so sánh trên giao diện.
    mm = conn.execute(
        "SELECT MIN(r), MAX(r), MIN(f), MAX(f), MIN(m), MAX(m) FROM rfm WHERE ky_id = ?",
        (ky_id,),
    ).fetchone()
    return {
        "ky": ky,
        "tong_hop": {
            "so_khach": ky["so_khach"],
            "so_lo": ky["so_lo"],
            "tong_doanh_thu": ky["tong_doanh_thu"],
            "r_tb": ky["r_tb"],
            "f_tb": ky["f_tb"],
            "m_tb": ky["m_tb"],
            "r_min": mm[0], "r_max": mm[1],
            "f_min": mm[2], "f_max": mm[3],
            "m_min": mm[4], "m_max": mm[5],
            "so_khach_khong_phat_sinh": ky["so_khach_khong_phat_sinh"],
            "tong_dong_tho": ky["tong_dong_tho"],
            "dong_hop_le": ky["dong_hop_le"],
            "dong_bi_loai": ky["dong_bi_loai"],
        },
        "nhom": nhom,
        "k_scan": ky.get("k_scan", []),
        "khong_phat_sinh": kps,
        "lam_sach": ky.get("lam_sach", {}),
    }


@router.get("/ky/{ky_id}/khach-hang", summary="Danh sách khách hàng của kỳ")
def khach_hang(
    ky_id: int,
    conn: KetNoi,
    nhom: str | None = Query(None, description="Số thứ tự nhóm, hoặc 'khong_phat_sinh'"),
    q: str | None = Query(None, description="Tìm theo mã hoặc tên"),
    trang: int = Query(1, ge=1),
    moi_trang: int = Query(50, ge=1, le=500),
    sap_xep: str = Query("m", pattern="^(m|r|f|diem|ma)$"),
) -> dict:
    storage.lay_ky_hoac_loi(conn, ky_id)

    if nhom == "khong_phat_sinh":
        ds = storage.doc_khong_phat_sinh(conn, ky_id)
        if q:
            tu = q.strip().lower()
            ds = [d for d in ds if tu in (d["ma"] + " " + (d["ten"] or "")).lower()]
        tong = len(ds)
        dau = (trang - 1) * moi_trang
        return {
            "tong": tong,
            "trang": trang,
            "moi_trang": moi_trang,
            "du_lieu": [
                {
                    "ma": d["ma"],
                    "ten": d["ten"],
                    "nhan_vien": d["nhan_vien"],
                    "r": None, "f": 0, "m": 0,
                    "diem_r": None, "diem_f": None, "diem_m": None, "diem_tong": None,
                    "nhom": "Không phát sinh",
                    "nhom_thu_tu": None,
                    "so_dong_tho": d["so_dong_tho"],
                    "ly_do": d["ly_do"],
                    "canh_bao": "Không phát sinh giao dịch trong kỳ",
                }
                for d in ds[dau : dau + moi_trang]
            ],
        }

    ds = storage.doc_rfm(conn, ky_id)
    if nhom and nhom.isdigit():
        ds = [d for d in ds if int(d["nhom_thu_tu"] or 0) == int(nhom)]
    if q:
        tu = q.strip().lower()
        ds = [d for d in ds if tu in (d["ma"] + " " + (d["ten"] or "") + " " + (d["nhan_vien"] or "")).lower()]
    if sap_xep == "ma":
        ds.sort(key=lambda d: d["ma"])
    elif sap_xep == "r":
        ds.sort(key=lambda d: d["r"])
    elif sap_xep == "f":
        ds.sort(key=lambda d: -d["f"])
    elif sap_xep == "diem":
        ds.sort(key=lambda d: -(d["diem_tong"] or 0))
    else:
        ds.sort(key=lambda d: (-d["m"], d["ma"]))

    tong = len(ds)
    dau = (trang - 1) * moi_trang
    return {
        "tong": tong,
        "trang": trang,
        "moi_trang": moi_trang,
        "du_lieu": [
            {
                "ma": d["ma"],
                "ten": d["ten"],
                "nhan_vien": d["nhan_vien"],
                "r": d["r"], "f": d["f"], "m": d["m"],
                "diem_r": d["diem_r"], "diem_f": d["diem_f"], "diem_m": d["diem_m"],
                "diem_tong": d["diem_tong"],
                "nhom": d["nhom_ten"],
                "nhom_thu_tu": d["nhom_thu_tu"],
                "ngay_gan_nhat": d["ngay_gan_nhat"],
                "canh_bao": d["canh_bao"] or "",
            }
            for d in ds[dau : dau + moi_trang]
        ],
    }


@router.get("/ky/{ky_id}/quyet-dinh-k", summary="Bảng WCSS/Silhouette khi quét K")
def quyet_dinh_k(ky_id: int, conn: KetNoi) -> dict:
    ky = storage.lay_ky_hoac_loi(conn, ky_id)
    return {
        "k_mac_dinh": 4,
        "k_dang_dung": ky["k"],
        "so_khach": ky["so_khach"],
        "du_lieu": ky.get("k_scan", []),
    }


def _chon_ky_so_sanh(conn: sqlite3.Connection, ky: dict, voi: int | None) -> dict:
    if voi is not None:
        if voi == ky["id"]:
            raise LoiUngDung("THAM_SO_KHONG_HOP_LE", "Hãy chọn một kỳ khác để so sánh.")
        return storage.lay_ky_hoac_loi(conn, voi)

    ds = storage.ds_ky(conn)
    # Gợi ý mặc định: kỳ gần nhất có ngày kết thúc sớm hơn kỳ đang xem.
    truoc = [
        k for k in ds
        if k["id"] != ky["id"] and k["ngay_ket_thuc"] < ky["ngay_ket_thuc"]
    ]
    if not truoc:
        truoc = [k for k in ds if k["id"] != ky["id"]]
    if not truoc:
        raise LoiUngDung(
            "KHONG_DU_KY_TRUOC",
            "Chưa có kỳ nào khác để so sánh. Hãy tải thêm dữ liệu cho kỳ thứ hai.",
            409,
        )
    # Sát kỳ đang xem nhất.
    truoc.sort(key=lambda k: k["ngay_ket_thuc"], reverse=True)
    return truoc[0]


def _dung_du_lieu_so_sanh(conn: sqlite3.Connection, ky_id: int, voi: int | None) -> dict:
    ky = storage.lay_ky_hoac_loi(conn, ky_id)
    ky_truoc = _chon_ky_so_sanh(conn, ky, voi)
    rfm_nay = storage.dong_rfm_tu_db(storage.doc_rfm(conn, ky["id"]))
    rfm_truoc = storage.dong_rfm_tu_db(storage.doc_rfm(conn, ky_truoc["id"]))
    try:
        return compare.so_sanh(ky_nay=ky, ky_truoc=ky_truoc, rfm_nay=rfm_nay, rfm_truoc=rfm_truoc)
    except ValueError as exc:
        raise LoiUngDung("DU_LIEU_KHONG_HOP_LE", str(exc), 422) from exc


@router.get("/ky/{ky_id}/so-sanh", summary="So sánh với một kỳ tự chọn")
def so_sanh(ky_id: int, conn: KetNoi, voi: int | None = Query(None, description="id kỳ muốn so sánh")) -> dict:
    return _dung_du_lieu_so_sanh(conn, ky_id, voi)


@router.get("/ky/{ky_id}/so-sanh/export.xlsx", summary="Xuất Excel kết quả so sánh")
def xuat_so_sanh(ky_id: int, conn: KetNoi, voi: int | None = Query(None)) -> Response:
    du_lieu = _dung_du_lieu_so_sanh(conn, ky_id, voi)
    noi_dung = export_excel.xuat_so_sanh(du_lieu)
    ten = f"SoSanh_{du_lieu['ky_truoc']['ten']}_vs_{du_lieu['ky_nay']['ten']}.xlsx".replace("/", "-").replace(" ", "_")
    return _tra_file(noi_dung, ten)


@router.get("/ky/{ky_id}/export.xlsx", summary="Xuất Excel kết quả một kỳ")
def xuat_ky(ky_id: int, conn: KetNoi) -> Response:
    ky = storage.lay_ky_hoac_loi(conn, ky_id)
    noi_dung = export_excel.xuat_ky(
        ky=ky,
        nhom=storage.doc_nhom(conn, ky_id),
        rfm_rows=storage.doc_rfm(conn, ky_id),
        khong_phat_sinh=storage.doc_khong_phat_sinh(conn, ky_id),
        dong_loai=storage.doc_dong_loai(conn, ky_id),
        k_scan=ky.get("k_scan", []),
    )
    return _tra_file(noi_dung, _ten_ky_file(ky))


@router.get("/ky/{ky_id}/file-goc", summary="Tải lại file dữ liệu gốc đã nộp")
def tai_file_goc(ky_id: int, conn: KetNoi) -> Response:
    from pathlib import Path

    from .. import config

    ky = storage.lay_ky_hoac_loi(conn, ky_id)
    if not ky.get("file_luu"):
        raise LoiUngDung("KY_KHONG_TON_TAI", "Kỳ này không còn file gốc lưu kèm.", 404)
    duong_dan = config.UPLOAD_DIR / ky["file_luu"]
    if not Path(duong_dan).exists():
        raise LoiUngDung("KY_KHONG_TON_TAI", "File gốc đã bị di chuyển hoặc xoá khỏi thư mục data/uploads.", 404)
    duoi = Path(duong_dan).suffix.lower()
    media = {
        ".xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        ".xls": "application/vnd.ms-excel",
        ".csv": "text/csv; charset=utf-8",
    }.get(duoi, "application/octet-stream")
    ten = (ky.get("file_nguon") or "du-lieu-goc" + duoi)
    return Response(
        content=Path(duong_dan).read_bytes(),
        media_type=media,
        headers={"Content-Disposition": f"attachment; filename=\"file-goc{duoi}\"; filename*=UTF-8''{quote(ten)}"},
    )


@router.get("/danh-muc/ngay-hom-nay", summary="Ngày hôm nay theo múi giờ Việt Nam (cho form tải dữ liệu)")
def ngay_hom_nay() -> dict:
    from datetime import datetime

    from .. import config

    hom_nay = datetime.now(config.mui_gio()).date()
    return {
        "hom_nay": hom_nay.isoformat(),
        "goi_y": {
            "ngay_ket_thuc": hom_nay.isoformat(),
            "ngay_bat_dau": date.fromordinal(hom_nay.toordinal() - 90).isoformat(),
            "ngay_phan_tich": hom_nay.isoformat(),
        },
    }
