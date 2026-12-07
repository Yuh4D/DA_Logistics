# -*- coding: utf-8 -*-
"""Kiểm tra workbook còn khớp số vàng trong docs/fixtures/golden.json.

Chạy:  python docs/tools/verify_golden.py
Thoát: 0 nếu PASS, 1 nếu có mục FAIL.

Nguyên tắc: tính lại từ sheet dữ liệu thô, KHÔNG đọc bảng tổng hợp của dashboard
(vì cột đó là công thức chưa có giá trị cache — xem KI-10).
"""
from __future__ import annotations

import hashlib
import json
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FIXTURE = ROOT / "docs" / "fixtures" / "golden.json"


class KetQua:
    def __init__(self) -> None:
        self.muc: list[tuple[bool, str, str]] = []

    def kiem_tra(self, ten: str, thuc_te, mong_doi) -> None:
        ok = thuc_te == mong_doi
        self.muc.append((ok, ten, f"thực tế={thuc_te!r} · mong đợi={mong_doi!r}"))

    def gan_dung(self, ten: str, thuc_te: float, mong_doi: float, sai_so: float) -> None:
        ok = abs(thuc_te - mong_doi) <= sai_so
        self.muc.append((ok, ten, f"thực tế={thuc_te:.4f} · mong đợi={mong_doi:.4f} ± {sai_so}"))

    def in_ket_qua(self) -> bool:
        rong = max(len(t) for _, t, _ in self.muc) if self.muc else 10
        for ok, ten, chi_tiet in self.muc:
            dau = "PASS" if ok else "FAIL"
            print(f"  [{dau}] {ten:<{rong}}  {chi_tiet}")
        tong_fail = sum(1 for ok, _, _ in self.muc if not ok)
        print()
        if tong_fail:
            print(f"KET QUA: FAIL — {tong_fail}/{len(self.muc)} mục không khớp.")
            return False
        print(f"KET QUA: PASS — {len(self.muc)}/{len(self.muc)} mục khớp.")
        return True


def main() -> int:
    try:
        from openpyxl import load_workbook
    except ImportError:
        print("Thiếu openpyxl. Chạy: pip install openpyxl", file=sys.stderr)
        return 2

    if not FIXTURE.exists():
        print(f"Không thấy fixture: {FIXTURE}", file=sys.stderr)
        return 2

    golden = json.loads(FIXTURE.read_text(encoding="utf-8"))
    meta = golden["meta"]
    xlsx = ROOT / meta["nguon"]

    print(f"Fixture : {FIXTURE.relative_to(ROOT)}")
    print(f"Workbook: {meta['nguon']}")
    print()

    kq = KetQua()

    if not xlsx.exists():
        print(f"Không thấy workbook: {xlsx}", file=sys.stderr)
        return 2

    # 1. File nguồn không bị thay đổi
    sha = hashlib.sha256(xlsx.read_bytes()).hexdigest()
    kq.kiem_tra("sha256 file nguồn", sha[:16] + "...", meta["sha256_nguon"][:16] + "...")

    wb = load_workbook(xlsx, data_only=True)

    def doc_sheet(ten: str, dong_tieu_de: int) -> list[dict]:
        ws = wb[ten]
        headers = [c.value for c in ws[dong_tieu_de]]
        ket_qua = []
        for rn in range(dong_tieu_de + 1, ws.max_row + 1):
            vals = [c.value for c in ws[rn]]
            if all(v is None for v in vals):
                continue
            d = dict(zip(headers, vals))
            ma = d.get("Mã khách hàng")
            if ma and str(ma).startswith("KH"):
                ket_qua.append(d)
        return ket_qua

    raw = doc_sheet("Du_Lieu_Giao_Dich_Mau", 4)
    hop_le = [d for d in raw if (d.get("Ghi chú làm sạch dữ liệu") or "").strip() == "Hợp lệ"]

    # 2. Làm sạch
    ls = golden["lam_sach"]
    kq.kiem_tra("tổng dòng thô", len(raw), ls["tong_dong_tho"])
    kq.kiem_tra("dòng hợp lệ", len(hop_le), ls["dong_hop_le"])
    kq.kiem_tra("dòng bị loại", len(raw) - len(hop_le), ls["dong_bi_loai"])

    # 3. Tổng hợp
    ngay_phan_tich = date.fromisoformat(meta["ngay_phan_tich"])
    gom: dict[str, dict] = {}
    for d in hop_le:
        ma = d["Mã khách hàng"]
        ngay = d["Ngày hoàn thành"]
        if isinstance(ngay, str):
            ngay = date.fromisoformat(ngay.strip()[:10])
        elif hasattr(ngay, "date") and not isinstance(ngay, date):
            ngay = ngay.date()
        a = gom.setdefault(ma, {"f": 0, "m": 0, "cuoi": ngay})
        a["f"] += 1
        a["m"] += d["Doanh thu thuần (VNĐ)"] or 0
        if ngay > a["cuoi"]:
            a["cuoi"] = ngay

    th = golden["tong_hop"]
    tong_dt = sum(a["m"] for a in gom.values())
    kq.kiem_tra("số khách phân cụm", len(gom), th["so_khach_phan_cum"])
    kq.kiem_tra("tổng số lô", sum(a["f"] for a in gom.values()), th["tong_lo_hop_le"])
    kq.kiem_tra("tổng doanh thu (đồng)", tong_dt, th["tong_doanh_thu_vnd"])
    kq.gan_dung("R trung bình (ngày)", sum((ngay_phan_tich - a["cuoi"]).days for a in gom.values()) / len(gom),
                th["r_tb"], 0.02)
    kq.gan_dung("F trung bình (lô)", sum(a["f"] for a in gom.values()) / len(gom), th["f_tb"], 0.02)

    # 4. Từng khách
    lech = []
    for row in golden["khach_hang"]:
        a = gom.get(row["ma"])
        if a is None:
            lech.append(f"{row['ma']}: không có trong workbook")
            continue
        r = (ngay_phan_tich - a["cuoi"]).days
        if (r, a["f"], a["m"]) != (row["r"], row["f"], row["m"]):
            lech.append(f"{row['ma']}: ({r},{a['f']},{a['m']}) != ({row['r']},{row['f']},{row['m']})")
    kq.kiem_tra("R/F/M từng khách khớp fixture", len(lech), 0)
    if lech:
        for dong in lech[:5]:
            print(f"        · {dong}")

    # 5. Nhóm
    rfm = doc_sheet("RFM_Phan_Nhom_Q2", 4)
    nhom_thuc_te: dict[str, int] = {}
    for d in rfm:
        ten_nhom = d.get("Phân nhóm kỳ này (K=4)")
        if ten_nhom:
            nhom_thuc_te[ten_nhom] = nhom_thuc_te.get(ten_nhom, 0) + 1
    nhom_mong_doi = {n["ten"]: n["so_kh"] for n in golden["nhom_workbook"]}
    kq.kiem_tra("cỡ 4 nhóm", dict(sorted(nhom_thuc_te.items())), dict(sorted(nhom_mong_doi.items())))

    # 6. Theo dõi liên kỳ
    kq.kiem_tra("số khách theo dõi liên kỳ", len(golden["theo_doi_lien_ky"]),
                len(doc_sheet("Theo_Doi_Lien_Ky", 4)))

    print()
    return 0 if kq.in_ket_qua() else 1


if __name__ == "__main__":
    sys.exit(main())
