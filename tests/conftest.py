# -*- coding: utf-8 -*-
"""Cấu hình chung cho pytest.

Bắt buộc phải đặt biến môi trường TRƯỚC khi import `app` — vì `app.config`
đọc đường dẫn ngay lúc import. Nhờ vậy test không đụng vào app.db thật.
"""
from __future__ import annotations

import os
import tempfile
from pathlib import Path

THU_MUC_TAM = Path(tempfile.mkdtemp(prefix="rfm-test-"))
os.environ["RFM_DB"] = str(THU_MUC_TAM / "test.db")
os.environ["RFM_DATA"] = str(THU_MUC_TAM / "data")

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
MAU_XLSX = ROOT / "data" / "du-lieu-mau-Q2-2026.xlsx"


@pytest.fixture(scope="session")
def thu_muc_tam() -> Path:
    return THU_MUC_TAM


@pytest.fixture(scope="session")
def mau_xlsx() -> Path:
    assert MAU_XLSX.exists(), f"Thiếu workbook mẫu: {MAU_XLSX}"
    return MAU_XLSX


@pytest.fixture()
def conn():
    from app import db

    c = db.ket_noi()
    try:
        yield c
    finally:
        c.close()


@pytest.fixture(autouse=True)
def _xoa_ky_truoc_moi_test(conn):
    """Mỗi test bắt đầu với cơ sở dữ liệu trống."""
    conn.execute("DELETE FROM ky")
    conn.commit()
    yield


@pytest.fixture(scope="session")
def client() -> TestClient:
    from app.main import app

    with TestClient(app) as c:
        yield c


def nap_ky(conn, mau_xlsx: Path, **ghi_de):
    """Nạp workbook mẫu thành một kỳ (dùng chung cho nhiều test)."""
    from datetime import date

    from app.services import excel_ingest, pipeline, storage

    noi_dung = mau_xlsx.read_bytes()
    dong_tho, thong_tin = excel_ingest.doc_file(noi_dung, mau_xlsx.name)
    tham_so = dict(
        ten_ky="Q2/2026",
        ngay_bat_dau=date(2026, 4, 1),
        ngay_ket_thuc=date(2026, 6, 30),
        ngay_phan_tich=date(2026, 6, 30),
        k=4,
    )
    tham_so.update(ghi_de)
    kq = pipeline.chay_pipeline(
        dong_tho,
        thong_tin,
        ten_file=mau_xlsx.name,
        ten_ky=tham_so["ten_ky"],
        ngay_bat_dau=tham_so["ngay_bat_dau"],
        ngay_ket_thuc=tham_so["ngay_ket_thuc"],
        ngay_phan_tich=tham_so["ngay_phan_tich"],
        k=tham_so["k"],
    )
    return storage.luu_ky(
        conn,
        ten_ky=tham_so["ten_ky"],
        ngay_bat_dau=tham_so["ngay_bat_dau"],
        ngay_ket_thuc=tham_so["ngay_ket_thuc"],
        ngay_phan_tich=tham_so["ngay_phan_tich"],
        kq=kq,
        ten_file=mau_xlsx.name,
        noi_dung_file=noi_dung,
        che_do="phien_ban_moi",
    )
