# -*- coding: utf-8 -*-
"""Kiểm tra lõi tính toán: làm sạch, RFM, điểm 0–100, K-Means.

Mọi con số kỳ vọng lấy từ docs/fixtures/golden.json (sinh từ workbook mẫu),
riêng cỡ nhóm thì kiểm tra theo tiêu chí KI-05: cùng tổng, cùng số nhóm,
và ARI ≥ 0,90 so với nhãn trong workbook.
"""
from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import pytest

from app.services import clustering, excel_ingest, rfm

ROOT = Path(__file__).resolve().parents[1]
GOLDEN = json.loads((ROOT / "docs" / "fixtures" / "golden.json").read_text(encoding="utf-8"))

NGAY_BAT_DAU = date(2026, 4, 1)
NGAY_KET_THUC = date(2026, 6, 30)
NGAY_PHAN_TICH = date(2026, 6, 30)


def _lam_sach(mau_xlsx):
    noi_dung = mau_xlsx.read_bytes()
    dong_tho, thong_tin = excel_ingest.doc_file(noi_dung, mau_xlsx.name)
    kq = excel_ingest.lam_sach(
        dong_tho,
        ten_file=mau_xlsx.name,
        ten_ky="Q2/2026",
        ngay_bat_dau=NGAY_BAT_DAU,
        ngay_ket_thuc=NGAY_KET_THUC,
        ngay_phan_tich=NGAY_PHAN_TICH,
        thong_tin=thong_tin,
    )
    return kq


# --------------------------------------------------------------------------- #
# 1. Đọc và làm sạch
# --------------------------------------------------------------------------- #
def test_doc_duoc_file_mau_khong_phu_thuoc_vi_tri_dong_tieu_de(mau_xlsx):
    dong_tho, thong_tin = excel_ingest.doc_file(mau_xlsx.read_bytes(), mau_xlsx.name)
    assert thong_tin["dong_tieu_de"] == 4
    assert thong_tin["so_dong_tong_cong"] == 1
    assert len(dong_tho) == 441


def test_lam_sach_khop_so_vang(mau_xlsx):
    kq = _lam_sach(mau_xlsx)
    ls = GOLDEN["lam_sach"]
    assert kq.tong_dong_tho == ls["tong_dong_tho"] == 441
    assert kq.dong_hop_le == ls["dong_hop_le"] == 420
    assert kq.dong_bi_loai == ls["dong_bi_loai"] == 21
    assert len({d.ma_khach for d in kq.sach}) == 100
    assert len(kq.ma_khach_trong_file) == 119


def test_ly_do_loai_duoc_dem_theo_du_lieu(mau_xlsx):
    kq = _lam_sach(mau_xlsx)
    theo_ly_do = {x["ly_do"]: x["so_dong"] for x in kq.danh_sach_ly_do}
    # 21 dòng bị loại của file mẫu đều vì trạng thái đơn không phải "Hoàn tất".
    assert theo_ly_do["Đơn chưa hoàn tất"] == 21
    assert theo_ly_do["Trùng mã vận đơn"] == 0
    assert theo_ly_do["Thiếu hoặc sai số liệu"] == 0


# --------------------------------------------------------------------------- #
# 2. RFM
# --------------------------------------------------------------------------- #
def test_rfm_khop_so_vang(mau_xlsx):
    kq = rfm.tinh_rfm(_lam_sach(mau_xlsx).sach, NGAY_PHAN_TICH)
    th = GOLDEN["tong_hop"]
    assert kq.so_khach == th["so_khach_phan_cum"] == 100
    assert kq.so_lo == th["tong_lo_hop_le"] == 420
    assert kq.tong_doanh_thu == th["tong_doanh_thu_vnd"] == 31_940_000_000
    assert kq.r_tb == pytest.approx(th["r_tb"], abs=0.01)
    assert kq.f_tb == pytest.approx(th["f_tb"], abs=0.01)
    assert kq.m_tb == th["m_tb_vnd"]


def test_rfm_tung_khach_khop_fixture(mau_xlsx):
    kq = rfm.tinh_rfm(_lam_sach(mau_xlsx).sach, NGAY_PHAN_TICH)
    theo_ma = {d.ma: d for d in kq.khach}
    for dong in GOLDEN["khach_hang"]:
        d = theo_ma[dong["ma"]]
        assert (d.r, d.f, d.m) == (dong["r"], dong["f"], dong["m"]), dong["ma"]


def test_diem_0_100_khop_vi_du_da_kiem_chung(mau_xlsx):
    kq = rfm.tinh_rfm(_lam_sach(mau_xlsx).sach, NGAY_PHAN_TICH)
    theo_ma = {d.ma: d for d in kq.khach}
    kh001 = theo_ma["KH001"]
    assert (kh001.diem_r, kh001.diem_f, kh001.diem_m, kh001.diem_tong) == (98.7, 85.7, 100.0, 94.6)
    kh002 = theo_ma["KH002"]
    assert (kh002.diem_r, kh002.diem_f, kh002.diem_m, kh002.diem_tong) == (94.9, 71.4, 98.3, 87.9)
    kh003 = theo_ma["KH003"]
    assert (kh003.diem_r, kh003.diem_f, kh003.diem_m) == (100.0, 100.0, 93.3)


# --------------------------------------------------------------------------- #
# 3. Phân cụm
# --------------------------------------------------------------------------- #
def test_phan_cum_k4_dung_tong_va_ten_nhom(mau_xlsx):
    kq = rfm.tinh_rfm(_lam_sach(mau_xlsx).sach, NGAY_PHAN_TICH)
    cum = clustering.phan_cum(kq.khach, 4)
    assert len(cum) == 4
    assert sum(c.so_kh for c in cum) == 100
    assert [c.ten for c in cum] == clustering.TEN_THEO_K[4]
    # Tên nhóm gán theo M trung bình giảm dần.
    assert all(cum[i].m_tb >= cum[i + 1].m_tb for i in range(3))
    assert all(d.nhom_ten for d in kq.khach)


def test_phan_cum_khop_phan_vung_workbook_ari(mau_xlsx):
    from sklearn.metrics import adjusted_rand_score

    kq = rfm.tinh_rfm(_lam_sach(mau_xlsx).sach, NGAY_PHAN_TICH)
    cum = clustering.phan_cum(kq.khach, 4)
    # Cỡ nhóm của sản phẩm (seed 42) — ghi lại để phát hiện lệch về sau.
    assert [c.so_kh for c in cum] == [12, 28, 28, 32]
    nhan_workbook = {d["ma"]: d["nhom"] for d in GOLDEN["khach_hang"]}
    nhan_san_pham = [d.nhom_thu_tu for d in kq.khach]
    nhan_goc = []
    for d in kq.khach:
        ten = nhan_workbook[d.ma]
        nhan_goc.append(clustering.TEN_THEO_K[4].index(ten) if ten in clustering.TEN_THEO_K[4] else -1)
    assert adjusted_rand_score(nhan_goc, nhan_san_pham) >= 0.90


def test_phan_cum_tat_dinh(mau_xlsx):
    kq1 = rfm.tinh_rfm(_lam_sach(mau_xlsx).sach, NGAY_PHAN_TICH)
    kq2 = rfm.tinh_rfm(_lam_sach(mau_xlsx).sach, NGAY_PHAN_TICH)
    clustering.phan_cum(kq1.khach, 4)
    clustering.phan_cum(kq2.khach, 4)
    assert [(d.ma, d.nhom_thu_tu) for d in kq1.khach] == [(d.ma, d.nhom_thu_tu) for d in kq2.khach]


def test_quet_k_tra_ve_du_day_du(mau_xlsx):
    kq = rfm.tinh_rfm(_lam_sach(mau_xlsx).sach, NGAY_PHAN_TICH)
    ds = clustering.quet_k(kq.khach)
    assert [x["k"] for x in ds] == [2, 3, 4, 5, 6]
    assert all(x["wcss"] > 0 for x in ds)
    assert all(-1 <= x["silhouette"] <= 1 for x in ds)
    # WCSS phải giảm dần khi tăng K.
    assert all(ds[i]["wcss"] >= ds[i + 1]["wcss"] for i in range(len(ds) - 1))


def test_phan_cum_bao_loi_khi_qua_it_khach(mau_xlsx):
    kq = rfm.tinh_rfm(_lam_sach(mau_xlsx).sach, NGAY_PHAN_TICH)
    with pytest.raises(clustering.LoiPhanCum):
        clustering.phan_cum(kq.khach[:3], 4)
