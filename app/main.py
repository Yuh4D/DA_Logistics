# -*- coding: utf-8 -*-
"""Khởi tạo ứng dụng FastAPI: API + giao diện tĩnh.

Chạy:  python -m uvicorn app.main:app --reload
Hoặc:  .\\run.ps1   (mở sẵn trình duyệt)
"""
from __future__ import annotations

import base64
import hmac
import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, Response
from fastapi.staticfiles import StaticFiles

from . import __version__, config, db
from .api import ky, tai_lieu
from .loi import LoiUngDung
from .services import mau_demo
from .services.storage import LoiLuuTru

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("rfm")


def _kiem_tra_mat_khau_chia_se(request: Request) -> bool:
    """So mật khẩu trong header Basic Auth với biến môi trường RFM_SHARE_TOKEN.

    Chỉ dùng khi chia sẻ tạm qua Internet (xem chia-se.ps1). Máy cục bộ không đặt
    biến này thì ứng dụng không có mật khẩu, đúng như KI-13 mô tả.
    """
    mat_khau_dung = os.environ.get("RFM_SHARE_TOKEN", "").strip()
    if not mat_khau_dung:
        return True
    header = request.headers.get("authorization", "")
    if not header.lower().startswith("basic "):
        return False
    try:
        tho = base64.b64decode(header[6:]).decode("utf-8")
    except (ValueError, UnicodeDecodeError):
        return False
    _, _, mat_khau = tho.partition(":")
    return hmac.compare_digest(mat_khau, mat_khau_dung)

@asynccontextmanager
async def _vong_doi(_app: FastAPI):
    config.DATA_DIR.mkdir(parents=True, exist_ok=True)
    config.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    config.TMP_DIR.mkdir(parents=True, exist_ok=True)
    config.WEB_DIR.mkdir(parents=True, exist_ok=True)
    conn = db.ket_noi()
    try:
        if config.NAP_DEMO:
            mau_demo.nap_neu_trong(conn)
    finally:
        conn.close()
    _lam_nong_thu_vien()
    log.info("Cơ sở dữ liệu: %s", config.DB_PATH)
    yield


def _lam_nong_thu_vien() -> None:
    """Nạp sẵn scikit-learn để lần so sánh đầu tiên không chậm 1–2 giây."""
    try:
        import numpy as np
        from sklearn.cluster import KMeans

        KMeans(n_clusters=2, n_init=1, random_state=0).fit(np.array([[0.0, 0.0], [1.0, 1.0]]))
    except Exception as exc:  # noqa: BLE001 — nạp trước chỉ để nhanh, lỗi không chặn chạy
        log.warning("Không nạp trước được scikit-learn: %s", exc)


app = FastAPI(
    title="U&I Logistics — Phân khúc khách hàng RFM",
    description=(
        "Tải dữ liệu giao dịch lên, hệ thống làm sạch, tính RFM, phân nhóm bằng K-Means, "
        "lưu kết quả theo từng kỳ và so sánh giữa các kỳ."
    ),
    version=__version__,
    lifespan=_vong_doi,
)

app.include_router(ky.router)
app.include_router(tai_lieu.router)


@app.middleware("http")
async def _cong_mat_khau_chia_se(request: Request, call_next):
    """Khi chia sẻ qua Internet, đòi mật khẩu ở mọi đường dẫn trừ /health."""
    if request.url.path != "/health" and not _kiem_tra_mat_khau_chia_se(request):
        return Response(
            status_code=401,
            headers={"WWW-Authenticate": 'Basic realm="U&I RFM", charset="UTF-8"'},
            content="Cần mật khẩu để xem trang này.",
            media_type="text/plain; charset=utf-8",
        )
    return await call_next(request)


@app.get("/health", tags=["Vận hành"], summary="Kiểm tra máy chủ còn sống")
def health() -> dict:
    conn = db.ket_noi()
    try:
        so_ky = conn.execute("SELECT COUNT(*) FROM ky").fetchone()[0]
    finally:
        conn.close()
    return {"ok": True, "phien_ban": __version__, "so_ky": so_ky}


# --------------------------------------------------------------------------- #
# Xử lý lỗi — luôn trả tiếng Việt, không trả stack trace
# --------------------------------------------------------------------------- #
@app.exception_handler(LoiUngDung)
async def _loi_ung_dung(_: Request, exc: LoiUngDung) -> JSONResponse:
    return JSONResponse(status_code=exc.http_status, content=exc.than())


@app.exception_handler(LoiLuuTru)
async def _loi_luu_tru(_: Request, exc: LoiLuuTru) -> JSONResponse:
    status = 404 if exc.ma_loi == "KY_KHONG_TON_TAI" else 400
    return JSONResponse(
        status_code=status,
        content={"ma_loi": exc.ma_loi, "thong_bao": exc.thong_bao, "chi_tiet": exc.chi_tiet},
    )


NHAN_TRUONG = {
    "ten_ky": "tên kỳ",
    "ngay_bat_dau": "ngày bắt đầu",
    "ngay_ket_thuc": "ngày kết thúc",
    "ngay_phan_tich": "ngày chốt RFM",
    "k": "số cụm K",
    "file": "file dữ liệu",
    "token": "phiên tải liệu",
    "che_do": "chế độ lưu",
    "voi": "kỳ so sánh",
    "ky_id": "kỳ phân tích",
    "nhom": "nhóm khách hàng",
}


@app.exception_handler(RequestValidationError)
async def _loi_tham_so(_: Request, exc: RequestValidationError) -> JSONResponse:
    loi = []
    for e in exc.errors():
        vi_tri = ".".join(str(x) for x in e.get("loc", []) if str(x) not in ("body", "query", "path"))
        nhan = NHAN_TRUONG.get(vi_tri, vi_tri)
        if e.get("type") == "missing":
            loi.append(f"Thiếu thông tin: {nhan}.")
        elif e.get("type") in ("date_from_datetime_parsing", "date_parsing", "date_from_datetime_inexact"):
            loi.append(f"“{nhan}” không phải ngày hợp lệ (cần dạng năm-tháng-ngày, ví dụ 2026-09-01).")
        elif e.get("type") in ("int_parsing", "int_type"):
            loi.append(f"“{nhan}” phải là số nguyên.")
        elif e.get("type") == "string_pattern_mismatch":
            loi.append(f"“{nhan}” không đúng định dạng cho phép.")
        else:
            loi.append(f"“{nhan}”: {e.get('msg', 'không hợp lệ')}.")
    return JSONResponse(
        status_code=422,
        content={
            "ma_loi": "THAM_SO_KHONG_HOP_LE",
            "thong_bao": " ".join(loi) or "Thông tin gửi lên không hợp lệ.",
            "chi_tiet": {"loi": [str(e.get("msg")) for e in exc.errors()]},
        },
    )


@app.exception_handler(Exception)
async def _loi_he_thong(_: Request, exc: Exception) -> JSONResponse:
    log.exception("Lỗi không lường trước: %s", exc)
    return JSONResponse(
        status_code=500,
        content={
            "ma_loi": "LOI_HE_THONG",
            "thong_bao": "Có lỗi xảy ra phía máy chủ. Vui lòng thử lại; nếu vẫn lỗi, xem cửa sổ chạy máy chủ để biết chi tiết.",
            "chi_tiet": {},
        },
    )


# Giao diện tĩnh — đặt cuối để không che các route /api ở trên.
app.mount("/", StaticFiles(directory=str(config.WEB_DIR), html=True), name="giao-dien")
