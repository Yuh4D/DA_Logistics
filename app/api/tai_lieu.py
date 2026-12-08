# -*- coding: utf-8 -*-
"""Endpoint tải dữ liệu: kiểm tra trước → xác nhận phân tích → lưu kỳ.

Luồng hai bước là yêu cầu nghiệp vụ: người dùng phải nhìn thấy kết quả làm sạch
và biết kỳ này đã có phiên bản nào chưa, trước khi quyết định ghi kết quả mới.
"""
from __future__ import annotations

import hashlib
import json
import time
import uuid
from datetime import date
from pathlib import Path
from urllib.parse import quote

from fastapi import APIRouter, Form, Response, UploadFile
from pydantic import BaseModel, Field

from .. import config
from ..loi import LoiUngDung
from ..services import export_excel, excel_ingest, pipeline, storage
from .deps import KetNoi

router = APIRouter(prefix="/api", tags=["Tải dữ liệu"])

GIOI_HAN_DUNG_LUONG = 25 * 1024 * 1024  # 25 MB


# --------------------------------------------------------------------------- #
# Tiện ích
# --------------------------------------------------------------------------- #
def _don_file_tam() -> None:
    """Xoá file tạm của bước kiểm tra đã quá hạn."""
    if not config.TMP_DIR.exists():
        return
    han = time.time() - config.GIO_SONG_FILE_TAM * 3600
    for f in config.TMP_DIR.glob("*"):
        try:
            if f.is_file() and f.stat().st_mtime < han:
                f.unlink()
        except OSError:
            continue


def _duong_dan_tam(token: str, duoi: str) -> Path:
    return config.TMP_DIR / f"{token}{duoi}"


def _meta_tam(token: str) -> Path:
    return config.TMP_DIR / f"{token}.json"


def _kiem_tra_tham_so(ten_ky: str, ngay_bat_dau: date, ngay_ket_thuc: date, ngay_phan_tich: date, k: int) -> None:
    if not ten_ky or not ten_ky.strip():
        raise LoiUngDung("THAM_SO_KHONG_HOP_LE", "Chưa đặt tên kỳ phân tích. Ví dụ: “Tháng 9–11/2026”.")
    if len(ten_ky.strip()) > 80:
        raise LoiUngDung("THAM_SO_KHONG_HOP_LE", "Tên kỳ quá dài (tối đa 80 ký tự).")
    if ngay_bat_dau > ngay_ket_thuc:
        raise LoiUngDung("THAM_SO_KHONG_HOP_LE", "Ngày bắt đầu kỳ phải trước hoặc bằng ngày kết thúc.")
    if ngay_ket_thuc > ngay_phan_tich:
        raise LoiUngDung(
            "THAM_SO_KHONG_HOP_LE",
            "Ngày chốt RFM phải bằng hoặc sau ngày kết thúc kỳ, nếu không chỉ số R sẽ bị âm.",
        )
    if not (config.K_MIN <= int(k) <= config.K_MAX):
        raise LoiUngDung(
            "THAM_SO_KHONG_HOP_LE",
            f"Số cụm K phải trong khoảng {config.K_MIN}–{config.K_MAX}.",
        )


def _ky_da_dung_file(conn, sha: str) -> list[dict]:
    rows = conn.execute(
        "SELECT id, ten, phien_ban, tao_luc FROM ky WHERE file_sha256 = ? ORDER BY tao_luc DESC",
        (sha,),
    ).fetchall()
    return [dict(r) for r in rows]


def _tom_tat_lam_sach(kq: pipeline.KetQuaPhanTich) -> dict:
    ls = kq.lam_sach
    return {
        "tong_dong_tho": ls.tong_dong_tho,
        "dong_hop_le": ls.dong_hop_le,
        "dong_bi_loai": ls.dong_bi_loai,
        "theo_ly_do": ls.danh_sach_ly_do,
        "canh_bao": ls.canh_bao,
        "so_khach_co_dong": len(ls.khach_co_dong),
        "sheet": ls.thong_tin_cot.get("sheet"),
        "dong_tieu_de": ls.thong_tin_cot.get("dong_tieu_de"),
        "so_dong_trang": ls.thong_tin_cot.get("so_dong_trang", 0),
        "so_dong_tong_cong": ls.thong_tin_cot.get("so_dong_tong_cong", 0),
    }


def _dong_sach_xem_truoc(kq: pipeline.KetQuaPhanTich, so_dong: int = 8) -> list[dict]:
    return [
        {
            "dong_so": d.dong_so,
            "ma_khach": d.ma_khach,
            "ten_khach": d.ten_khach,
            "nhan_vien": d.nhan_vien,
            "ma_van_don": d.ma_van_don,
            "ngay": d.ngay.isoformat(),
            "nhom_dich_vu": d.nhom_dich_vu,
            "doanh_thu": d.doanh_thu,
        }
        for d in kq.lam_sach.sach[:so_dong]
    ]


def _dong_loai_xem_truoc(kq: pipeline.KetQuaPhanTich, so_dong: int = 8) -> list[dict]:
    return [
        {
            "dong_so": d.dong_so,
            "ly_do": d.ly_do,
            "ma_khach": d.ma_khach,
            "ma_van_don": d.ma_van_don,
            "chi_tiet": d.chi_tiet,
        }
        for d in kq.lam_sach.bi_loai[:so_dong]
    ]


# --------------------------------------------------------------------------- #
# Kiểm tra file trước khi phân tích
# --------------------------------------------------------------------------- #
@router.post("/tai-lieu/kiem-tra", summary="Tải file lên và xem kết quả làm sạch trước khi xác nhận")
async def kiem_tra_tai_lieu(
    conn: KetNoi,
    file: UploadFile,
    ten_ky: str = Form(...),
    ngay_bat_dau: date = Form(...),
    ngay_ket_thuc: date = Form(...),
    ngay_phan_tich: date = Form(...),
    k: int = Form(config.K_MAC_DINH),
    ghi_chu: str = Form(""),
) -> dict:
    _kiem_tra_tham_so(ten_ky, ngay_bat_dau, ngay_ket_thuc, ngay_phan_tich, k)
    _don_file_tam()

    ten_file = file.filename or "du-lieu.xlsx"
    duoi = Path(ten_file).suffix.lower()
    if duoi not in config.DUOI_FILE_HOP_LE:
        raise LoiUngDung(
            "FILE_SAI_DINH_DANG",
            f"Chỉ nhận file {', '.join(config.DUOI_FILE_HOP_LE)}. "
            f"File bạn chọn có đuôi “{duoi or 'không rõ'}”.",
        )

    noi_dung = await file.read()
    if len(noi_dung) > GIOI_HAN_DUNG_LUONG:
        raise LoiUngDung(
            "FILE_QUA_LON",
            f"File lớn hơn {GIOI_HAN_DUNG_LUONG // (1024 * 1024)} MB. Hãy tách nhỏ dữ liệu theo kỳ.",
            413,
        )

    try:
        dong_tho, thong_tin = excel_ingest.doc_file(noi_dung, ten_file)
        kq = pipeline.chay_pipeline(
            dong_tho,
            thong_tin,
            ten_file=ten_file,
            ten_ky=ten_ky.strip(),
            ngay_bat_dau=ngay_bat_dau,
            ngay_ket_thuc=ngay_ket_thuc,
            ngay_phan_tich=ngay_phan_tich,
            k=k,
        )
    except excel_ingest.LoiDuLieu as exc:
        raise LoiUngDung(exc.ma_loi, exc.thong_bao, 400, exc.chi_tiet) from exc

    token = uuid.uuid4().hex
    config.TMP_DIR.mkdir(parents=True, exist_ok=True)
    _duong_dan_tam(token, duoi).write_bytes(noi_dung)
    sha = hashlib.sha256(noi_dung).hexdigest()
    _meta_tam(token).write_text(
        json.dumps(
            {
                "token": token,
                "ten_file": ten_file,
                "duoi": duoi,
                "ten_ky": ten_ky.strip(),
                "ngay_bat_dau": ngay_bat_dau.isoformat(),
                "ngay_ket_thuc": ngay_ket_thuc.isoformat(),
                "ngay_phan_tich": ngay_phan_tich.isoformat(),
                "k": int(k),
                "ghi_chu": ghi_chu.strip(),
                "sha256": sha,
                "tao_luc": time.time(),
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    so_da_dung = _ky_da_dung_file(conn, sha)
    canh_bao_chung: list[str] = list(kq.lam_sach.canh_bao)
    if so_da_dung:
        ds = ", ".join(f"{x['ten']} (v{x['phien_ban']}, {x['tao_luc'][:10]})" for x in so_da_dung)
        canh_bao_chung.append(f"File này đã từng được dùng để phân tích: {ds}.")

    phien_ban_hien_co = storage.ds_phien_ban(conn, ten_ky.strip())
    if phien_ban_hien_co:
        canh_bao_chung.append(
            f"Kỳ “{ten_ky.strip()}” đã có {len(phien_ban_hien_co)} phiên bản. "
            "Kết quả cũ sẽ không bị ghi đè: bước xác nhận sẽ hỏi bạn tạo phiên bản mới hay thay thế."
        )

    return {
        "token": token,
        "ten_file": ten_file,
        "dung_luong": len(noi_dung),
        "sha256": sha,
        "ten_ky": ten_ky.strip(),
        "ngay_bat_dau": ngay_bat_dau.isoformat(),
        "ngay_ket_thuc": ngay_ket_thuc.isoformat(),
        "ngay_phan_tich": ngay_phan_tich.isoformat(),
        "k": int(k),
        "lam_sach": _tom_tat_lam_sach(kq),
        "du_kien": {
            "so_khach": kq.rfm.so_khach,
            "so_lo": kq.rfm.so_lo,
            "tong_doanh_thu": kq.rfm.tong_doanh_thu,
            "r_tb": kq.rfm.r_tb,
            "f_tb": kq.rfm.f_tb,
            "m_tb": kq.rfm.m_tb,
            "so_khach_khong_phat_sinh": len(kq.khong_phat_sinh),
            "nhom": [{"so_thu_tu": c.so_thu_tu, "ten": c.ten, "so_kh": c.so_kh} for c in kq.cum],
        },
        "xem_truoc_dong": _dong_sach_xem_truoc(kq),
        "xem_truoc_loai": _dong_loai_xem_truoc(kq),
        "khong_phat_sinh": [
            {"ma": x.ma, "ten": x.ten, "nhan_vien": x.nhan_vien, "so_dong_tho": x.so_dong_tho, "ly_do": x.ly_do}
            for x in kq.khong_phat_sinh[:20]
        ],
        "phien_ban_hien_co": phien_ban_hien_co,
        "canh_bao_chung": canh_bao_chung,
    }


# --------------------------------------------------------------------------- #
# Xác nhận và lưu kết quả
# --------------------------------------------------------------------------- #
class YeuCauXacNhan(BaseModel):
    token: str = Field(..., min_length=8)
    che_do: str = Field(..., pattern="^(phien_ban_moi|thay_the)$")
    ghi_chu: str = ""


@router.post("/tai-lieu/xac-nhan", summary="Chạy phân tích và lưu kết quả theo kỳ")
def xac_nhan_tai_lieu(conn: KetNoi, yeu_cau: YeuCauXacNhan) -> dict:
    meta_path = _meta_tam(yeu_cau.token)
    if not meta_path.exists():
        raise LoiUngDung(
            "PHIEN_TAI_LIEU_HET_HAN",
            "Phiên tải liệu đã hết hạn hoặc máy chủ đã khởi động lại. Hãy tải lại file.",
            410,
        )
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    file_path = _duong_dan_tam(yeu_cau.token, meta["duoi"])
    if not file_path.exists():
        raise LoiUngDung("PHIEN_TAI_LIEU_HET_HAN", "Không tìm thấy file đã tải lên. Hãy tải lại file.", 410)

    noi_dung = file_path.read_bytes()
    try:
        dong_tho, thong_tin = excel_ingest.doc_file(noi_dung, meta["ten_file"])
        kq = pipeline.chay_pipeline(
            dong_tho,
            thong_tin,
            ten_file=meta["ten_file"],
            ten_ky=meta["ten_ky"],
            ngay_bat_dau=date.fromisoformat(meta["ngay_bat_dau"]),
            ngay_ket_thuc=date.fromisoformat(meta["ngay_ket_thuc"]),
            ngay_phan_tich=date.fromisoformat(meta["ngay_phan_tich"]),
            k=int(meta["k"]),
        )
    except excel_ingest.LoiDuLieu as exc:
        raise LoiUngDung(exc.ma_loi, exc.thong_bao, 400, exc.chi_tiet) from exc

    try:
        ky_id = storage.luu_ky(
            conn,
            ten_ky=meta["ten_ky"],
            ngay_bat_dau=date.fromisoformat(meta["ngay_bat_dau"]),
            ngay_ket_thuc=date.fromisoformat(meta["ngay_ket_thuc"]),
            ngay_phan_tich=date.fromisoformat(meta["ngay_phan_tich"]),
            kq=kq,
            ten_file=meta["ten_file"],
            noi_dung_file=noi_dung,
            che_do=yeu_cau.che_do,
            ghi_chu=yeu_cau.ghi_chu or meta.get("ghi_chu", ""),
        )
    except storage.LoiLuuTru as exc:
        raise LoiUngDung(exc.ma_loi, exc.thong_bao, 400, exc.chi_tiet) from exc

    # Dọn file tạm sau khi đã lưu bản chính thức.
    for p in (file_path, meta_path):
        try:
            p.unlink()
        except OSError:
            pass

    ky = storage.lay_ky_hoac_loi(conn, ky_id)
    return {
        "ok": True,
        "ky": ky,
        "tong_hop": {
            "so_khach": kq.rfm.so_khach,
            "so_lo": kq.rfm.so_lo,
            "tong_doanh_thu": kq.rfm.tong_doanh_thu,
            "r_tb": kq.rfm.r_tb,
            "f_tb": kq.rfm.f_tb,
            "m_tb": kq.rfm.m_tb,
        },
        "nhom": [{"so_thu_tu": c.so_thu_tu, "ten": c.ten, "so_kh": c.so_kh} for c in kq.cum],
    }


# --------------------------------------------------------------------------- #
# File mẫu Excel
# --------------------------------------------------------------------------- #
@router.get("/mau-tai-lieu.xlsx", summary="Tải file Excel mẫu để nhập dữ liệu")
def tai_mau(
    ten_ky: str = "",
    ngay_bat_dau: date | None = None,
    ngay_ket_thuc: date | None = None,
) -> Response:
    noi_dung = export_excel.tao_file_mau(ten_ky.strip(), ngay_bat_dau, ngay_ket_thuc)
    ten = f"Mau_du_lieu_{ten_ky.strip().replace('/', '-').replace(' ', '_') or 'giao_dich'}.xlsx"
    return Response(
        content=noi_dung,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={
            "Content-Disposition": f"attachment; filename=\"mau-du-lieu.xlsx\"; filename*=UTF-8''{quote(ten)}",
        },
    )
