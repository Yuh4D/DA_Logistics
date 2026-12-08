# -*- coding: utf-8 -*-
"""Sinh hai bộ dữ liệu mẫu cho hai kỳ demo và nạp vào cơ sở dữ liệu.

Dùng cho:
- `tools/seed_demo.py` (nạp tay khi phát triển);
- `app/main.py` khi chạy trên máy chủ dùng đĩa tạm (Render/Railway): mỗi lần khởi động
  mà cơ sở dữ liệu trống thì nạp sẵn hai kỳ để người xem mở là thấy kết quả.

Cách sinh dữ liệu — công khai, tất định, không có số viết tay trong sản phẩm:

1. Kỳ 09–11/2026: lấy đúng 420 lô hợp lệ của workbook mẫu (dữ liệu thật của nhóm),
   dời ngày hoàn thành +153 ngày để rơi vào 2026-09-01 … 2026-11-30, giữ nguyên
   doanh thu. Vì vậy kỳ này giữ đúng 420 lô / 100 khách / 31,94 tỷ đồng.
2. Kỳ 06–08/2026: từ cùng 100 khách đó, dời ngày +61 ngày (01/04→01/06 … 30/06→30/08)
   rồi thay đổi số lô và doanh thu của từng khách theo một hạt giống cố định
   (hạt giống = mã khách) để mô phỏng biến động giữa hai kỳ. Bộ này có thêm 7 dòng
   lỗi cố ý (đơn huỷ, trùng mã vận đơn, thiếu doanh thu, ngày ngoài kỳ) để chứng minh
   chức năng làm sạch dữ liệu.
"""
from __future__ import annotations

import io
import logging
import random
import sqlite3
from dataclasses import dataclass
from datetime import date, timedelta

from openpyxl import Workbook

from .. import config
from . import excel_ingest, pipeline, storage

log = logging.getLogger("rfm.mau_demo")

NGUON = config.ROOT / "data" / "du-lieu-mau-Q2-2026.xlsx"

KY1 = {
    "ten": "Kỳ 06–08/2026",
    "ngay_bat_dau": date(2026, 6, 1),
    "ngay_ket_thuc": date(2026, 8, 31),
    "ngay_phan_tich": date(2026, 9, 1),
    "ten_file": "du-lieu-ky-06-08-2026.xlsx",
}
KY2 = {
    "ten": "Kỳ 09–11/2026",
    "ngay_bat_dau": date(2026, 9, 1),
    "ngay_ket_thuc": date(2026, 11, 30),
    "ngay_phan_tich": date(2026, 12, 1),
    "ten_file": "du-lieu-ky-09-11-2026.xlsx",
}

COT = [
    "Mã khách hàng",
    "Tên khách hàng",
    "Nhân viên phụ trách",
    "Kỳ báo cáo",
    "Mã vận đơn",
    "Ngày hoàn thành",
    "Nhóm dịch vụ",
    "Doanh thu thuần (VNĐ)",
    "Trạng thái đơn",
    "Ghi chú làm sạch dữ liệu",
]

GHI_CHU_KY = "Dữ liệu mẫu sinh tự động cho buổi demo — không phải số liệu thật của công ty."


@dataclass
class BoDuLieu:
    """Một kỳ mẫu: thông tin kỳ + nội dung file Excel (trong bộ nhớ)."""

    ten: str
    ten_file: str
    ngay_bat_dau: date
    ngay_ket_thuc: date
    ngay_phan_tich: date
    noi_dung: bytes
    so_dong: int


def doc_mau(duong_dan=NGUON) -> tuple[list[dict], list[dict]]:
    """Trả (420 lô hợp lệ, toàn bộ 441 dòng thô) của workbook mẫu.

    Đọc bằng chính bộ đọc của sản phẩm để không lệch quy tắc làm sạch.
    """
    duong_dan = duong_dan or NGUON
    noi_dung = duong_dan.read_bytes()
    dong_tho, thong_tin = excel_ingest.doc_file(noi_dung, duong_dan.name)
    kq = excel_ingest.lam_sach(
        dong_tho,
        ten_file=duong_dan.name,
        ten_ky="Q2/2026",
        ngay_bat_dau=date(2026, 4, 1),
        ngay_ket_thuc=date(2026, 6, 30),
        ngay_phan_tich=date(2026, 6, 30),
        thong_tin=thong_tin,
    )
    sach = [
        {
            "ma": d.ma_khach,
            "ten": d.ten_khach,
            "nhan_vien": d.nhan_vien,
            "ngay": d.ngay,
            "dich_vu": d.nhom_dich_vu,
            "doanh_thu": d.doanh_thu,
        }
        for d in kq.sach
    ]
    tat_ca = [
        {
            "ma": d.ma_khach,
            "ten": d.ten_khach,
            "nhan_vien": d.nhan_vien,
            "ngay": excel_ingest.doc_ngay(d.ngay_hoan_thanh),
            "dich_vu": d.nhom_dich_vu,
            "doanh_thu": excel_ingest.doc_so(d.doanh_thu) or 0,
            "trang_thai": d.trang_thai,
            "ghi_chu": d.ghi_chu,
        }
        for d in dong_tho
    ]
    return sach, tat_ca


def _thanh_file(dong: list[dict], tieu_de: str, ghi_chu: str) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = "Du_Lieu_Giao_Dich"
    ws["A1"] = tieu_de
    ws["A2"] = ghi_chu
    for j, ten in enumerate(COT, start=1):
        ws.cell(row=4, column=j, value=ten)
    for i, d in enumerate(dong, start=5):
        gt = [
            d["ma"],
            d["ten"],
            d["nhan_vien"],
            d.get("ky_bao_cao", ""),
            d["ma_van_don"],
            d["ngay"],
            d["dich_vu"],
            d["doanh_thu"],
            d.get("trang_thai", "Hoàn tất"),
            d.get("ghi_chu", ""),
        ]
        for j, v in enumerate(gt, start=1):
            c = ws.cell(row=i, column=j, value=v)
            if j == 6:
                c.number_format = "yyyy-mm-dd"
            elif j == 8:
                c.number_format = "#,##0"
    b = io.BytesIO()
    wb.save(b)
    return b.getvalue()


def _dong_ky_09_11(tat_ca: list[dict]) -> list[dict]:
    """Dời ngày +153 để 01/04–30/06 thành 01/09–30/11, giữ nguyên doanh thu.

    Giữ lại cả 21 dòng bị loại của workbook mẫu (đơn huỷ / chưa hoàn tất) để bộ dữ liệu
    này giống file thật: 441 dòng thô → 420 lô hợp lệ, 19 khách không phát sinh vẫn theo dõi.
    """
    ky = KY2["ten"]
    dong = []
    for i, d in enumerate(tat_ca, start=1):
        ngay = (d["ngay"] or KY2["ngay_bat_dau"]) + timedelta(days=153)
        if not (KY2["ngay_bat_dau"] <= ngay <= KY2["ngay_ket_thuc"]):
            ngay = KY2["ngay_bat_dau"] + timedelta(days=i % 90)
        dong.append(
            {
                "ma": d["ma"],
                "ten": d["ten"],
                "nhan_vien": d["nhan_vien"],
                "ky_bao_cao": ky,
                "ma_van_don": f"UIL266{i:05d}",
                "ngay": ngay,
                "dich_vu": d["dich_vu"],
                "doanh_thu": d["doanh_thu"],
                "trang_thai": d.get("trang_thai", "Hoàn tất"),
                "ghi_chu": d.get("ghi_chu", ""),
            }
        )
    return dong


def _dong_ky_06_08(sach: list[dict]) -> list[dict]:
    """Mô phỏng kỳ trước: đổi số lô và doanh thu theo hạt giống cố định."""
    theo_khach: dict[str, list[dict]] = {}
    for d in sach:
        theo_khach.setdefault(d["ma"], []).append(d)

    ky = KY1["ten"]
    dong: list[dict] = []
    seq = 0
    for ma in sorted(theo_khach):
        ds = theo_khach[ma]
        rng = random.Random(int(ma[2:]) * 7919 + 11)
        he_so_lo = rng.uniform(0.45, 1.55)
        he_so_dt = rng.uniform(0.62, 1.42)
        so_lo = max(1, min(12, round(len(ds) * he_so_lo)))
        chon = [ds[i % len(ds)] for i in range(so_lo)]
        for i, goc in enumerate(chon):
            seq += 1
            ngay = goc["ngay"] + timedelta(days=61)
            ngay += timedelta(days=(i % 5) - 2)  # xê dịch nhẹ để ngày không trùng nhau
            if not (KY1["ngay_bat_dau"] <= ngay <= KY1["ngay_ket_thuc"]):
                ngay = KY1["ngay_bat_dau"] + timedelta(days=seq % 85)
            doanh_thu = max(1, round(goc["doanh_thu"] * he_so_dt / 1000)) * 1000
            dong.append(
                {
                    "ma": ma,
                    "ten": ds[0]["ten"],
                    "nhan_vien": ds[0]["nhan_vien"],
                    "ky_bao_cao": ky,
                    "ma_van_don": f"UIL165{seq:05d}",
                    "ngay": ngay,
                    "dich_vu": goc["dich_vu"],
                    "doanh_thu": doanh_thu,
                    "ghi_chu": "Hợp lệ",
                }
            )

    # 7 dòng lỗi cố ý để chứng minh chức năng làm sạch.
    goc0 = dong[0]
    dong_loi = [
        {**goc0, "ma_van_don": "UIL16590001", "trang_thai": "Đã hủy", "ghi_chu": "Loại khi làm sạch (Đơn hủy)"},
        {**goc0, "ma_van_don": "UIL16590002", "trang_thai": "Đang xử lý", "ghi_chu": "Loại khi làm sạch (Chưa hoàn tất)"},
        # trùng mã vận đơn với dòng hợp lệ ở trên
        {**dong[10], "ghi_chu": "Loại khi làm sạch (Trùng mã vận đơn)"},
        {**dong[40], "ghi_chu": "Loại khi làm sạch (Trùng mã vận đơn)"},
        # thiếu doanh thu
        {**dong[70], "ma_van_don": "UIL16590005", "doanh_thu": None, "ghi_chu": "Loại khi làm sạch (Thiếu doanh thu)"},
        {**dong[90], "ma_van_don": "UIL16590006", "doanh_thu": 0, "ghi_chu": "Loại khi làm sạch (Doanh thu 0)"},
        # ngoài khoảng thời gian của kỳ
        {**dong[120], "ma_van_don": "UIL16590007", "ngay": date(2026, 5, 20),
         "ghi_chu": "Loại khi làm sạch (Ngoài kỳ)"},
    ]
    for d in dong_loi:
        d.setdefault("trang_thai", "Hoàn tất")
        dong.append(d)
    return dong


def tao_bo_du_lieu() -> list[BoDuLieu]:
    """Sinh hai bộ dữ liệu mẫu trong bộ nhớ (không ghi ra đĩa)."""
    sach, tat_ca = doc_mau()
    dong1 = _dong_ky_06_08(sach)
    dong2 = _dong_ky_09_11(tat_ca)
    return [
        BoDuLieu(
            ten=KY1["ten"],
            ten_file=KY1["ten_file"],
            ngay_bat_dau=KY1["ngay_bat_dau"],
            ngay_ket_thuc=KY1["ngay_ket_thuc"],
            ngay_phan_tich=KY1["ngay_phan_tich"],
            noi_dung=_thanh_file(
                dong1,
                "DỮ LIỆU GIAO DỊCH — KỲ 06–08/2026",
                f"{len(dong1)} dòng (gồm 7 dòng lỗi cố ý) · 100 khách hàng · mô phỏng từ workbook mẫu · "
                f"ngày chốt RFM {KY1['ngay_phan_tich']:%d/%m/%Y}",
            ),
            so_dong=len(dong1),
        ),
        BoDuLieu(
            ten=KY2["ten"],
            ten_file=KY2["ten_file"],
            ngay_bat_dau=KY2["ngay_bat_dau"],
            ngay_ket_thuc=KY2["ngay_ket_thuc"],
            ngay_phan_tich=KY2["ngay_phan_tich"],
            noi_dung=_thanh_file(
                dong2,
                "DỮ LIỆU GIAO DỊCH — KỲ 09–11/2026",
                f"{len(dong2)} dòng thô · 100 khách hàng phân cụm · doanh thu giữ nguyên từ workbook mẫu · "
                f"ngày chốt RFM {KY2['ngay_phan_tich']:%d/%m/%Y}",
            ),
            so_dong=len(dong2),
        ),
    ]


def nap_bo(conn, bo: BoDuLieu) -> dict:
    """Chạy pipeline và lưu một kỳ mẫu. Trả thông tin tóm tắt."""
    dong_tho, thong_tin = excel_ingest.doc_file(bo.noi_dung, bo.ten_file)
    kq = pipeline.chay_pipeline(
        dong_tho,
        thong_tin,
        ten_file=bo.ten_file,
        ten_ky=bo.ten,
        ngay_bat_dau=bo.ngay_bat_dau,
        ngay_ket_thuc=bo.ngay_ket_thuc,
        ngay_phan_tich=bo.ngay_phan_tich,
        k=config.K_MAC_DINH,
    )
    ky_id = storage.luu_ky(
        conn,
        ten_ky=bo.ten,
        ngay_bat_dau=bo.ngay_bat_dau,
        ngay_ket_thuc=bo.ngay_ket_thuc,
        ngay_phan_tich=bo.ngay_phan_tich,
        kq=kq,
        ten_file=bo.ten_file,
        noi_dung_file=bo.noi_dung,
        che_do="phien_ban_moi",
        ghi_chu=GHI_CHU_KY,
    )
    return {
        "ky_id": ky_id,
        "ten": bo.ten,
        "so_dong_tho": kq.lam_sach.tong_dong_tho,
        "dong_hop_le": kq.lam_sach.dong_hop_le,
        "so_khach": kq.rfm.so_khach,
        "doanh_thu": kq.rfm.tong_doanh_thu,
        "co_nhom": [c.so_kh for c in kq.cum],
    }


def nap(conn, reset: bool = False) -> list[dict]:
    """Nạp hai kỳ mẫu. reset=True thì xoá toàn bộ kỳ cũ trước."""
    if reset:
        for ky in storage.ds_ky(conn):
            storage.xoa_ky(conn, ky["id"])

    da_co = {k["ten"] for k in storage.ds_ky(conn)}
    ket_qua: list[dict] = []
    for bo in tao_bo_du_lieu():
        if bo.ten in da_co:
            continue
        ket_qua.append(nap_bo(conn, bo))
    return ket_qua


def nap_neu_trong(conn) -> list[dict]:
    """Nạp sẵn hai kỳ mẫu nếu cơ sở dữ liệu chưa có kỳ nào.

    Dùng khi triển khai lên máy chủ dùng đĩa tạm: mỗi lần khởi động lại, người xem
    vẫn thấy dữ liệu để thử thay vì màn hình trống.
    """
    so_ky = conn.execute("SELECT COUNT(*) FROM ky").fetchone()[0]
    if so_ky:
        return []
    try:
        ket_qua = nap(conn)
        log.info("Đã nạp %d kỳ mẫu cho lần chạy đầu.", len(ket_qua))
        return ket_qua
    except (sqlite3.IntegrityError, ValueError) as exc:
        # Hai tiến trình cùng khởi động có thể nạp trùng — bỏ qua, dữ liệu đã có.
        conn.rollback()
        log.warning("Bỏ qua nạp kỳ mẫu: %s", exc)
        return []
