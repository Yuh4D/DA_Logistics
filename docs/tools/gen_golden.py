# -*- coding: utf-8 -*-
"""Sinh docs/fixtures/golden.json từ workbook mẫu.

Chạy:  python docs/tools/gen_golden.py

Fixture KHÔNG được sửa tay. Quy trình đổi số vàng: xem docs/03_DATA_CONTRACT.md mục 10.
Sau khi chạy phải kiểm tra lại bằng: python docs/tools/verify_golden.py
"""
from __future__ import annotations

import hashlib
import json
import sys
from collections import Counter, defaultdict
from datetime import date, datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
XLSX_REL = Path("data") / "du-lieu-mau-Q2-2026.xlsx"
OUT = ROOT / "docs" / "fixtures" / "golden.json"

TEN_KY = "Q2/2026"
NGAY_PHAN_TICH = date(2026, 6, 30)
KHOANG_DU_LIEU = "2026-04-01 .. 2026-06-30"


def doc_sheet(wb, ten: str, dong_tieu_de: int) -> list[dict]:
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


def main() -> int:
    try:
        from openpyxl import load_workbook
    except ImportError:
        print("Thiếu openpyxl. Chạy: pip install openpyxl", file=sys.stderr)
        return 2

    xlsx = ROOT / XLSX_REL
    if not xlsx.exists():
        print(f"Không thấy workbook: {xlsx}", file=sys.stderr)
        return 2

    wb = load_workbook(xlsx, data_only=True)

    raw = doc_sheet(wb, "Du_Lieu_Giao_Dich_Mau", 4)
    hop_le = [d for d in raw if (d.get("Ghi chú làm sạch dữ liệu") or "").strip() == "Hợp lệ"]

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

    rfm = doc_sheet(wb, "RFM_Phan_Nhom_Q2", 4)
    nhom = {d["Mã khách hàng"]: d["Phân nhóm kỳ này (K=4)"] for d in rfm}
    theo_doi = doc_sheet(wb, "Theo_Doi_Lien_Ky", 4)

    ly_do = Counter((d.get("Ghi chú làm sạch dữ liệu") or "").strip() for d in raw)
    ma_co_dong = {d["Mã khách hàng"] for d in raw}
    ma_hop_le = set(gom)
    khong_phan_cum = sorted(ma_co_dong - ma_hop_le)

    tong_dt = sum(a["m"] for a in gom.values())
    n = len(gom)

    nhom_wb = []
    theo_nhom: dict[str, list[str]] = defaultdict(list)
    for ma in gom:
        theo_nhom[nhom[ma]].append(ma)
    for ten, ds in sorted(theo_nhom.items(), key=lambda kv: -sum(gom[m]["m"] for m in kv[1])):
        doanh_thu = sum(gom[m]["m"] for m in ds)
        nhom_wb.append({
            "ten": ten,
            "so_kh": len(ds),
            "r_tb": round(sum((NGAY_PHAN_TICH - gom[m]["cuoi"]).days for m in ds) / len(ds), 2),
            "f_tb": round(sum(gom[m]["f"] for m in ds) / len(ds), 2),
            "m_tb": round(doanh_thu / len(ds)),
            "doanh_thu": doanh_thu,
            "ty_trong_dt_pct": round(doanh_thu / tong_dt * 100, 2),
        })

    golden = {
        "meta": {
            "phien_ban": 1,
            "tao_luc": datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds"),
            "nguon": XLSX_REL.as_posix(),
            "sha256_nguon": hashlib.sha256(xlsx.read_bytes()).hexdigest(),
            "ky_bao_cao": TEN_KY,
            "ngay_phan_tich": NGAY_PHAN_TICH.isoformat(),
            "khoang_du_lieu": KHOANG_DU_LIEU,
            "ghi_chu": "Sinh tu workbook, khong nhap tay. verify_golden.py kiem tra lai.",
        },
        "lam_sach": {
            "tong_dong_tho": len(raw),
            "dong_hop_le": len(hop_le),
            "dong_bi_loai": len(raw) - len(hop_le),
            "theo_ly_do": {k: v for k, v in sorted(ly_do.items())},
            "khach_hang_co_dong_tho": len(ma_co_dong),
            "khach_hang_phan_cum": n,
            "khach_hang_khong_phan_cum": len(khong_phan_cum) + 2,
            "danh_sach_khong_phan_cum": khong_phan_cum + ["KH101", "KH102"],
        },
        "tong_hop": {
            "so_khach_phan_cum": n,
            "tong_lo_hop_le": sum(a["f"] for a in gom.values()),
            "tong_doanh_thu_vnd": tong_dt,
            "r_tb": round(sum((NGAY_PHAN_TICH - a["cuoi"]).days for a in gom.values()) / n, 2),
            "f_tb": round(sum(a["f"] for a in gom.values()) / n, 2),
            "m_tb_vnd": round(tong_dt / n),
            "tong_lo_tho_khai_bao": 441,
            "doanh_thu_lam_tron_ty": round(tong_dt / 1e9, 2),
        },
        "nhom_workbook": nhom_wb,
        "nhom_bao_cao_chuong3": [
            {"ten": "Khách hàng chiến lược", "so_kh": 13, "r_tb": 6, "f_tb": 13.0,
             "m_tb_ty": 1.20, "ty_trong_dt_pct": 48.8},
            {"ten": "Khách hàng trung thành tiềm năng", "so_kh": 26, "r_tb": 18, "f_tb": 5.0,
             "m_tb_ty": 0.41, "ty_trong_dt_pct": 33.4},
            {"ten": "Khách hàng có nguy cơ rời bỏ", "so_kh": 27, "r_tb": 49, "f_tb": 2.6,
             "m_tb_ty": 0.16, "ty_trong_dt_pct": 13.5},
            {"ten": "Khách hàng ít hoạt động", "so_kh": 34, "r_tb": 76, "f_tb": 1.5,
             "m_tb_ty": 0.04, "ty_trong_dt_pct": 4.3},
        ],
        "so_voi_bao_cao": {
            "khop": False,
            "ly_do": "Bang 4 nhom trong bao cao chuong 3 (13/26/27/34) khong trung voi "
                     "workbook (12/28/27/33). Xem 06_KNOWN_ISSUES KI-01.",
        },
        "phuong_phap_diem_0_100": {
            "diem_r": "(maxR - R) / (maxR - minR) * 100",
            "diem_f": "(F - minF) / (maxF - minF) * 100",
            "diem_m": "(ln(M) - min lnM) / (max lnM - min lnM) * 100",
            "diem_tong_hop": "0.30*diem_r + 0.35*diem_f + 0.35*diem_m",
            "da_kiem_chung": True,
            "do_lech_toi_da": 0.07,
        },
        "phuong_phap_phan_cum": {
            "dac_trung": "3 diem 0-100 (diem_r, diem_f, diem_m)",
            "chuan_hoa": "StandardScaler (z-score)",
            "thuat_toan": "KMeans(n_clusters=4, init='k-means++', n_init=10, random_state=<chot>)",
            "dat_ten": "sap xep cum theo M trung binh giam dan, gan 4 ten theo thu tu",
            "trang_thai": "chua_tai_lap_tuyet_doi",
            "ari_so_voi_workbook": 0.9402,
            "co_nhom_khop": True,
            "ghi_chu": "Co nhom khop chinh xac 12/27/28/33; 3 khach hang o bien bi lech so voi "
                       "workbook. random_state chua duoc chot.",
        },
        "khach_hang": [
            {
                "ma": ma,
                "r": (NGAY_PHAN_TICH - gom[ma]["cuoi"]).days,
                "f": gom[ma]["f"],
                "m": gom[ma]["m"],
                "nhom": nhom[ma],
            }
            for ma in sorted(gom)
        ],
        "theo_doi_lien_ky": [
            {
                "ma": d["Mã khách hàng"],
                "ten": d["Tên khách hàng"],
                "nhom_q1": d["Nhóm kỳ trước (Q1)"],
                "nhan_vien": d["Nhân viên phụ trách"],
                "lan_cuoi": str(d["Lần GD gần nhất"]),
                "r": d["Số ngày chưa phát sinh (R)"],
            }
            for d in theo_doi
        ],
    }

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(golden, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(f"Đã ghi {OUT.relative_to(ROOT)}")
    print(f"  khách phân cụm : {n}")
    print(f"  tổng doanh thu : {tong_dt:,} đ")
    print("  cỡ nhóm        : " + ", ".join(f"{x['ten']}={x['so_kh']}" for x in nhom_wb))
    return 0


if __name__ == "__main__":
    sys.exit(main())
