# -*- coding: utf-8 -*-
"""Lưu trữ và đọc lại kết quả theo từng kỳ.

Quy ước phiên bản: mỗi lần xác nhận phân tích cho một tên kỳ sẽ tạo một dòng `ky`
mang `phien_ban` tăng dần. Không có thao tác nào âm thầm ghi đè kết quả cũ:
- chế độ "phien_ban_moi": giữ nguyên bản cũ, thêm bản mới v2, v3 …
- chế độ "thay_the": xoá đúng phiên bản mới nhất của kỳ đó rồi ghi lại,
  và chỉ chạy khi người dùng đã xác nhận.
"""
from __future__ import annotations

import json
import re
import sqlite3
import unicodedata
from datetime import date, datetime
from pathlib import Path
from typing import Any

from .. import config
from .pipeline import KetQuaPhanTich
from .rfm import DongRfm

class LoiLuuTru(Exception):
    def __init__(self, ma_loi: str, thong_bao: str, chi_tiet: dict | None = None):
        super().__init__(thong_bao)
        self.ma_loi = ma_loi
        self.thong_bao = thong_bao
        self.chi_tiet = chi_tiet or {}


def _bay_gio() -> str:
    return datetime.now(config.mui_gio()).isoformat(timespec="seconds")


def _slug(s: str) -> str:
    s = unicodedata.normalize("NFD", s)
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    s = re.sub(r"[^A-Za-z0-9._-]+", "-", s)
    return s.strip("-.") or "file"


# --------------------------------------------------------------------------- #
# Ghi
# --------------------------------------------------------------------------- #
def ds_phien_ban(conn: sqlite3.Connection, ten_ky: str) -> list[dict]:
    rows = conn.execute(
        "SELECT id, ten, phien_ban, tao_luc, so_khach, tong_doanh_thu, k "
        "FROM ky WHERE ten = ? ORDER BY phien_ban",
        (ten_ky.strip(),),
    ).fetchall()
    return [dict(r) for r in rows]


def luu_ky(
    conn: sqlite3.Connection,
    *,
    ten_ky: str,
    ngay_bat_dau: date,
    ngay_ket_thuc: date,
    ngay_phan_tich: date,
    kq: KetQuaPhanTich,
    ten_file: str,
    noi_dung_file: bytes,
    che_do: str,
    ghi_chu: str = "",
) -> int:
    """Ghi một kỳ (một phiên bản) vào DB kèm file gốc. Trả ky_id."""
    ten_ky = ten_ky.strip()
    if not ten_ky:
        raise LoiLuuTru("THAM_SO_KHONG_HOP_LE", "Chưa đặt tên cho kỳ phân tích.")
    if che_do not in ("phien_ban_moi", "thay_the"):
        raise LoiLuuTru("THAM_SO_KHONG_HOP_LE", "Chế độ lưu kỳ không hợp lệ.")

    cu = ds_phien_ban(conn, ten_ky)
    if che_do == "phien_ban_moi":
        phien_ban = (cu[-1]["phien_ban"] + 1) if cu else 1
    else:
        if not cu:
            phien_ban = 1
        else:
            phien_ban = cu[-1]["phien_ban"]
            conn.execute("DELETE FROM ky WHERE id = ?", (cu[-1]["id"],))

    sha = _sha256(noi_dung_file)
    tong_hop = kq.tong_hop
    ls = kq.lam_sach

    cur = conn.execute(
        """
        INSERT INTO ky (
            ten, phien_ban, ngay_bat_dau, ngay_ket_thuc, ngay_phan_tich, k,
            so_khach, so_lo, tong_dong_tho, dong_hop_le, dong_bi_loai,
            so_khach_khong_phat_sinh, tong_doanh_thu, r_tb, f_tb, m_tb,
            file_nguon, file_sha256, file_luu, lam_sach_json, k_scan_json, ghi_chu, tao_luc
        ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
        """,
        (
            ten_ky,
            phien_ban,
            ngay_bat_dau.isoformat(),
            ngay_ket_thuc.isoformat(),
            ngay_phan_tich.isoformat(),
            kq.k,
            tong_hop["so_khach"],
            tong_hop["so_lo"],
            ls.tong_dong_tho,
            ls.dong_hop_le,
            ls.dong_bi_loai,
            tong_hop["so_khach_khong_phat_sinh"],
            tong_hop["tong_doanh_thu"],
            tong_hop["r_tb"],
            tong_hop["f_tb"],
            float(tong_hop["m_tb"]),
            ten_file,
            sha,
            None,
            json.dumps(ls.tom_tat(), ensure_ascii=False),
            json.dumps(kq.k_scan, ensure_ascii=False),
            ghi_chu.strip(),
            _bay_gio(),
        ),
    )
    ky_id = int(cur.lastrowid)

    # File gốc: lưu kèm để xem lại / tải xuống / xuất lại dữ liệu đã làm sạch.
    config.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    ten_luu = f"ky{ky_id}_v{phien_ban}_{_slug(Path(ten_file).stem)}{Path(ten_file).suffix.lower()}"
    duong_dan = config.UPLOAD_DIR / ten_luu
    duong_dan.write_bytes(noi_dung_file)
    conn.execute("UPDATE ky SET file_luu = ? WHERE id = ?", (ten_luu, ky_id))

    for c in kq.cum:
        conn.execute(
            "INSERT INTO nhom (ky_id, so_thu_tu, ten, so_kh, r_tb, f_tb, m_tb, doanh_thu, ty_trong_dt) "
            "VALUES (?,?,?,?,?,?,?,?,?)",
            (ky_id, c.so_thu_tu, c.ten, c.so_kh, c.r_tb, c.f_tb, float(c.m_tb), c.doanh_thu, c.ty_trong_dt),
        )

    conn.executemany(
        """
        INSERT INTO rfm (ky_id, ma, ten, nhan_vien, ngay_gan_nhat, r, f, m,
                         diem_r, diem_f, diem_m, diem_tong, nhom_thu_tu, nhom_ten, canh_bao)
        VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
        """,
        [
            (
                ky_id, d.ma, d.ten, d.nhan_vien, d.ngay_gan_nhat.isoformat(),
                d.r, d.f, d.m, d.diem_r, d.diem_f, d.diem_m, d.diem_tong,
                d.nhom_thu_tu, d.nhom_ten, d.canh_bao,
            )
            for d in kq.rfm.khach
        ],
    )

    conn.executemany(
        "INSERT INTO khong_phat_sinh (ky_id, ma, ten, nhan_vien, so_dong_tho, ly_do) VALUES (?,?,?,?,?,?)",
        [(ky_id, x.ma, x.ten, x.nhan_vien, x.so_dong_tho, x.ly_do) for x in kq.khong_phat_sinh],
    )

    conn.executemany(
        "INSERT INTO dong_loai (ky_id, dong_so, ly_do, ma_khach, ma_van_don, chi_tiet) VALUES (?,?,?,?,?,?)",
        [(ky_id, d.dong_so, d.ly_do, d.ma_khach, d.ma_van_don, d.chi_tiet) for d in kq.lam_sach.bi_loai],
    )
    conn.commit()
    return ky_id


def _sha256(noi_dung: bytes) -> str:
    import hashlib

    return hashlib.sha256(noi_dung).hexdigest()


# --------------------------------------------------------------------------- #
# Đọc
# --------------------------------------------------------------------------- #
def ds_ky(conn: sqlite3.Connection) -> list[dict]:
    rows = conn.execute(
        """
        SELECT k.*, (SELECT COUNT(*) FROM rfm WHERE ky_id = k.id) AS so_dong_rfm
        FROM ky k
        ORDER BY k.tao_luc DESC, k.id DESC
        """
    ).fetchall()
    return [_tom_tat_ky(dict(r)) for r in rows]


def _tom_tat_ky(r: dict) -> dict:
    return {
        "id": r["id"],
        "ten": r["ten"],
        "phien_ban": r["phien_ban"],
        "nhan": f"{r['ten']} (v{r['phien_ban']})" if r["phien_ban"] > 1 else r["ten"],
        "ngay_bat_dau": r["ngay_bat_dau"],
        "ngay_ket_thuc": r["ngay_ket_thuc"],
        "ngay_phan_tich": r["ngay_phan_tich"],
        "k": r["k"],
        "so_khach": r["so_khach"],
        "so_lo": r["so_lo"],
        "tong_dong_tho": r["tong_dong_tho"],
        "dong_hop_le": r["dong_hop_le"],
        "dong_bi_loai": r["dong_bi_loai"],
        "so_khach_khong_phat_sinh": r["so_khach_khong_phat_sinh"],
        "tong_doanh_thu": r["tong_doanh_thu"],
        "r_tb": r["r_tb"],
        "f_tb": r["f_tb"],
        "m_tb": r["m_tb"],
        "file_nguon": r["file_nguon"],
        "file_sha256": r["file_sha256"],
        "file_luu": r["file_luu"],
        "co_file_goc": bool(r["file_luu"]),
        "ghi_chu": r["ghi_chu"],
        "tao_luc": r["tao_luc"],
        "lam_sach": _json(r["lam_sach_json"], {}),
        "k_scan": _json(r["k_scan_json"], []),
    }


def _json(s: str | None, mac_dinh: Any) -> Any:
    if not s:
        return mac_dinh
    try:
        return json.loads(s)
    except json.JSONDecodeError:
        return mac_dinh


def lay_ky(conn: sqlite3.Connection, ky_id: int) -> dict | None:
    r = conn.execute("SELECT * FROM ky WHERE id = ?", (ky_id,)).fetchone()
    if r is None:
        return None
    return _tom_tat_ky(dict(r))


def lay_ky_hoac_loi(conn: sqlite3.Connection, ky_id: int) -> dict:
    ky = lay_ky(conn, ky_id)
    if ky is None:
        raise LoiLuuTru("KY_KHONG_TON_TAI", "Kỳ phân tích không tồn tại (có thể đã bị xoá).")
    return ky


def doc_nhom(conn: sqlite3.Connection, ky_id: int) -> list[dict]:
    rows = conn.execute(
        "SELECT so_thu_tu, ten, so_kh, r_tb, f_tb, m_tb, doanh_thu, ty_trong_dt "
        "FROM nhom WHERE ky_id = ? ORDER BY so_thu_tu",
        (ky_id,),
    ).fetchall()
    return [dict(r) for r in rows]


def doc_rfm(conn: sqlite3.Connection, ky_id: int) -> list[dict]:
    rows = conn.execute(
        "SELECT * FROM rfm WHERE ky_id = ? ORDER BY ma",
        (ky_id,),
    ).fetchall()
    return [dict(r) for r in rows]


def doc_khong_phat_sinh(conn: sqlite3.Connection, ky_id: int) -> list[dict]:
    rows = conn.execute(
        "SELECT ma, ten, nhan_vien, so_dong_tho, ly_do FROM khong_phat_sinh WHERE ky_id = ? ORDER BY ma",
        (ky_id,),
    ).fetchall()
    return [dict(r) for r in rows]


def doc_dong_loai(conn: sqlite3.Connection, ky_id: int) -> list[dict]:
    rows = conn.execute(
        "SELECT dong_so, ly_do, ma_khach, ma_van_don, chi_tiet FROM dong_loai WHERE ky_id = ? ORDER BY dong_so",
        (ky_id,),
    ).fetchall()
    return [dict(r) for r in rows]


def dong_rfm_tu_db(rows: list[dict]) -> list[DongRfm]:
    """Dựng lại đối tượng DongRfm từ DB, để tính lại phân cụm khi so sánh."""
    ket_qua = []
    for r in rows:
        ket_qua.append(
            DongRfm(
                ma=r["ma"],
                ten=r["ten"] or r["ma"],
                nhan_vien=r["nhan_vien"] or "",
                ngay_gan_nhat=date.fromisoformat(r["ngay_gan_nhat"]) if r["ngay_gan_nhat"] else date(1970, 1, 1),
                r=int(r["r"]),
                f=int(r["f"]),
                m=int(r["m"]),
                diem_r=float(r["diem_r"] or 0),
                diem_f=float(r["diem_f"] or 0),
                diem_m=float(r["diem_m"] or 0),
                diem_tong=float(r["diem_tong"] or 0),
                nhom_thu_tu=r["nhom_thu_tu"],
                nhom_ten=r["nhom_ten"],
                canh_bao=r["canh_bao"] or "",
            )
        )
    return ket_qua


def xoa_ky(conn: sqlite3.Connection, ky_id: int) -> bool:
    ky = lay_ky(conn, ky_id)
    if ky is None:
        return False
    if ky.get("file_luu"):
        f = config.UPLOAD_DIR / ky["file_luu"]
        if f.exists():
            f.unlink()
    conn.execute("DELETE FROM ky WHERE id = ?", (ky_id,))
    conn.commit()
    return True
