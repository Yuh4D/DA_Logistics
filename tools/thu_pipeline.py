# -*- coding: utf-8 -*-
"""Kiểm tra nhanh pipeline trên workbook mẫu (dùng tay, không phải test tự động)."""
from __future__ import annotations

import json
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.services import clustering, excel_ingest, rfm  # noqa: E402

xlsx = ROOT / "data" / "du-lieu-mau-Q2-2026.xlsx"
noi_dung = xlsx.read_bytes()
dong_tho, thong_tin = excel_ingest.doc_file(noi_dung, xlsx.name)
print("cột nhận diện:", thong_tin["cot_nhan_dien"])
print("số dòng thô:", len(dong_tho), "| dòng trang:", thong_tin["so_dong_trang"],
      "| dòng tổng cộng:", thong_tin["so_dong_tong_cong"])

kq = excel_ingest.lam_sach(
    dong_tho,
    ten_file=xlsx.name,
    ten_ky="Q2/2026",
    ngay_bat_dau=date(2026, 4, 1),
    ngay_ket_thuc=date(2026, 6, 30),
    ngay_phan_tich=date(2026, 6, 30),
    thong_tin=thong_tin,
)
print("hợp lệ:", kq.dong_hop_le, "| bị loại:", kq.dong_bi_loai)
print("theo lý do:", [(x["ly_do"], x["so_dong"]) for x in kq.danh_sach_ly_do if x["so_dong"]])
print("cảnh báo:", kq.canh_bao)

kq_rfm = rfm.tinh_rfm(kq.sach, date(2026, 6, 30))
print("khách:", kq_rfm.so_khach, "| lô:", kq_rfm.so_lo, "| doanh thu:", f"{kq_rfm.tong_doanh_thu:,}")
print("R/F/M tb:", kq_rfm.r_tb, kq_rfm.f_tb, kq_rfm.m_tb)
k001 = next(d for d in kq_rfm.khach if d.ma == "KH001")
print("KH001:", k001.r, k001.f, k001.m, k001.diem_r, k001.diem_f, k001.diem_m, k001.diem_tong)

cum = clustering.phan_cum(kq_rfm.khach, 4)
print("cỡ nhóm:", [(c.ten, c.so_kh) for c in cum])
print("K scan:", [(x["k"], x["wcss"], x["silhouette"]) for x in clustering.quet_k(kq_rfm.khach)])

golden = json.loads((ROOT / "docs" / "fixtures" / "golden.json").read_text(encoding="utf-8"))
print("golden cỡ nhóm:", [(n["ten"], n["so_kh"]) for n in golden["nhom_workbook"]])
