# -*- coding: utf-8 -*-
"""Sinh file Excel: mẫu nhập liệu, kết quả một kỳ, và kết quả so sánh hai kỳ.

Dùng openpyxl để không cần cài Excel. Mọi con số trong file xuất ra lấy từ DB
hoặc từ kết quả tính toán, không có số viết tay.
"""
from __future__ import annotations

import io
from datetime import date, timedelta
from typing import Any

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

MAU = "14544E"
MAU_NHAT = "E7EEEB"
MAU_VANG = "FBF3E4"

TIEU_DE = Font(name="Calibri", size=16, bold=True, color="0F1D1C")
PHU = Font(name="Calibri", size=10, color="5D6F6C", italic=True)
DAM = Font(name="Calibri", size=11, bold=True)
THUONG = Font(name="Calibri", size=11)
DAU_BANG = Font(name="Calibri", size=11, bold=True, color="FFFFFF")

NEN_DAU_BANG = PatternFill("solid", fgColor=MAU)
NEN_PHU = PatternFill("solid", fgColor=MAU_NHAT)
NEN_VANG = PatternFill("solid", fgColor=MAU_VANG)

VIEN = Border(*(Side(style="thin", color="DDE4E2"),) * 4)

DINH_DANG_TIEN = '#,##0'
DINH_DANG_TY = '#,##0.00'
DINH_DANG_SO = '#,##0.0'
DINH_DANG_DIEM = '0.0'


def _tieu_de(ws, dong: int, noi_dung: str, so_cot: int) -> None:
    ws.cell(row=dong, column=1, value=noi_dung).font = TIEU_DE
    ws.merge_cells(start_row=dong, start_column=1, end_row=dong, end_column=max(so_cot, 2))
    ws.row_dimensions[dong].height = 24


def _phu(ws, dong: int, noi_dung: str, so_cot: int) -> None:
    c = ws.cell(row=dong, column=1, value=noi_dung)
    c.font = PHU
    c.alignment = Alignment(wrap_text=True, vertical="top")
    ws.merge_cells(start_row=dong, start_column=1, end_row=dong, end_column=max(so_cot, 2))
    ws.row_dimensions[dong].height = 26


def _dau_bang(ws, dong: int, tieu_de: list[str]) -> None:
    for j, t in enumerate(tieu_de, start=1):
        c = ws.cell(row=dong, column=j, value=t)
        c.font = DAU_BANG
        c.fill = NEN_DAU_BANG
        c.alignment = Alignment(vertical="center", wrap_text=True, horizontal="center")
        c.border = VIEN
    ws.row_dimensions[dong].height = 30


def _do_rong(ws, do_rong: dict[int, int]) -> None:
    for j, r in do_rong.items():
        ws.column_dimensions[get_column_letter(j)].width = r


def _ngay(s: str | None) -> str:
    if not s:
        return ""
    try:
        return date.fromisoformat(s).strftime("%d/%m/%Y")
    except ValueError:
        return s


def _tien(v: Any) -> int | None:
    if v is None:
        return None
    return int(round(float(v)))


# --------------------------------------------------------------------------- #
# Mẫu nhập liệu
# --------------------------------------------------------------------------- #
COT_MAU = [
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


def tao_file_mau(
    ten_ky: str,
    ngay_bat_dau: date | None = None,
    ngay_ket_thuc: date | None = None,
) -> bytes:
    """Workbook mẫu: sheet hướng dẫn + sheet dữ liệu đúng 10 cột chuẩn."""
    hom_nay = date.today()
    if ngay_bat_dau is None or ngay_ket_thuc is None:
        ngay_bat_dau = hom_nay - timedelta(days=90)
        ngay_ket_thuc = hom_nay
    ten_ky = ten_ky or f"Kỳ {ngay_bat_dau.strftime('%m/%Y')}"

    wb = Workbook()
    ws = wb.active
    ws.title = "HUONG_DAN"
    ws.sheet_view.showGridLines = False
    _tieu_de(ws, 1, "HƯỚNG DẪN NHẬP DỮ LIỆU GIAO DỊCH", 2)
    _phu(
        ws,
        2,
        "Điền dữ liệu vào sheet DU_LIEU_GIAO_DICH. Không đổi tên cột, không thêm dòng tổng cộng vào giữa dữ liệu. "
        "Hệ thống tự tìm dòng tiêu đề nên có thể giữ các dòng tiêu đề trang trí phía trên.",
        2,
    )

    huong_dan = [
        ("Mã khách hàng", "Bắt buộc", "Khoá gộp khách hàng. Ví dụ KH001. Không để trống."),
        ("Tên khách hàng", "Bắt buộc", "Tên doanh nghiệp hiển thị trên web."),
        ("Nhân viên phụ trách", "Bắt buộc", "Họ tên nhân viên KD-DVKH phụ trách khách này."),
        ("Kỳ báo cáo", "Bắt buộc", f"Phải trùng kỳ đang chọn trên web. Ví dụ {ten_ky}."),
        ("Mã vận đơn", "Bắt buộc", "Mỗi lô hàng một mã. Mã trùng sẽ bị loại, giữ dòng đầu tiên."),
        (
            "Ngày hoàn thành",
            "Bắt buộc",
            f"Nằm trong khoảng {ngay_bat_dau.strftime('%d/%m/%Y')} – {ngay_ket_thuc.strftime('%d/%m/%Y')}. "
            "Nhận dạng yyyy-mm-dd hoặc dd/mm/yyyy.",
        ),
        ("Nhóm dịch vụ", "Bắt buộc", "Ví dụ: Vận tải container nội địa, Kho bãi & Phân phối, Vận tải hàng lẻ (LCL)."),
        (
            "Doanh thu thuần (VNĐ)",
            "Bắt buộc",
            "Số nguyên, đơn vị đồng, chưa VAT. Không nhận số âm hoặc bằng 0.",
        ),
        ("Trạng thái đơn", "Bắt buộc", "Chỉ dòng “Hoàn tất” được tính. Các trạng thái khác bị loại."),
        ("Ghi chú làm sạch dữ liệu", "Không bắt buộc", "Chỉ để ghi chú nội bộ, hệ thống không dựa vào cột này để tính."),
    ]
    _dau_bang(ws, 4, ["Tên cột", "Bắt buộc", "Quy định"])
    for i, (ten, bb, quy_dinh) in enumerate(huong_dan, start=5):
        for j, v in enumerate((ten, bb, quy_dinh), start=1):
            c = ws.cell(row=i, column=j, value=v)
            c.font = THUONG
            c.border = VIEN
            c.alignment = Alignment(wrap_text=True, vertical="top")
        ws.row_dimensions[i].height = 30
    _do_rong(ws, {1: 28, 2: 16, 3: 78})

    _phu(
        ws,
        4 + len(huong_dan) + 2,
        "Lưu ý: dòng tổng cộng ở cuối bảng nên xoá. Hệ thống có bỏ qua dòng bắt đầu bằng “Tổng”, "
        "nhưng xoá đi để tránh nhầm lẫn khi đối chiếu.",
        2,
    )

    ws2 = wb.create_sheet("DU_LIEU_GIAO_DICH")
    _tieu_de(ws2, 1, "DỮ LIỆU GIAO DỊCH", len(COT_MAU))
    _phu(ws2, 2, f"Kỳ: {ten_ky} · {ngay_bat_dau.strftime('%d/%m/%Y')} – {ngay_ket_thuc.strftime('%d/%m/%Y')} · mỗi dòng là một lô hàng", len(COT_MAU))
    _dau_bang(ws2, 4, COT_MAU)

    vi_du = [
        ("KH001", "Công ty TNHH Sản xuất & Thương mại Á Châu", "Nguyễn Minh Anh", ten_ky,
         "UIL0000001", ngay_bat_dau + timedelta(days=3), "Vận tải container nội địa", 203100000, "Hoàn tất", ""),
        ("KH001", "Công ty TNHH Sản xuất & Thương mại Á Châu", "Nguyễn Minh Anh", ten_ky,
         "UIL0000002", ngay_bat_dau + timedelta(days=11), "Vận tải container nội địa", 78100000, "Hoàn tất", ""),
        ("KH002", "Công ty CP Logistics & Kho vận Thái Bình Dương", "Nguyễn Minh Anh", ten_ky,
         "UIL0000003", ngay_bat_dau + timedelta(days=20), "Kho bãi & Phân phối", 315000000, "Hoàn tất", ""),
        ("KH003", "Công ty CP Thép Đông Á", "Trần Văn Long", ten_ky,
         "UIL0000004", ngay_bat_dau + timedelta(days=27), "Vận tải hàng lẻ (LCL)", 96500000, "Hoàn tất", ""),
    ]
    for i, dong in enumerate(vi_du, start=5):
        for j, v in enumerate(dong, start=1):
            c = ws2.cell(row=i, column=j, value=v)
            c.font = THUONG
            c.border = VIEN
            if j == 6:
                c.number_format = "yyyy-mm-dd"
            if j == 8:
                c.number_format = DINH_DANG_TIEN
    _do_rong(ws2, {1: 15, 2: 46, 3: 20, 4: 12, 5: 15, 6: 15, 7: 28, 8: 20, 9: 14, 10: 26})
    ws2.freeze_panes = "A5"

    wb.properties.title = "Mẫu dữ liệu giao dịch — U&I Logistics RFM"
    return _luu(wb)


def _luu(wb: Workbook) -> bytes:
    b = io.BytesIO()
    wb.save(b)
    return b.getvalue()


# --------------------------------------------------------------------------- #
# Kết quả một kỳ
# --------------------------------------------------------------------------- #
def xuat_ky(
    *,
    ky: dict,
    nhom: list[dict],
    rfm_rows: list[dict],
    khong_phat_sinh: list[dict],
    dong_loai: list[dict],
    k_scan: list[dict],
) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = "TONG_QUAN"
    ws.sheet_view.showGridLines = False
    _tieu_de(ws, 1, f"KẾT QUẢ PHÂN TÍCH RFM + K-MEANS — {ky['ten']}", 4)
    _phu(
        ws,
        2,
        f"Kỳ {ky['ngay_bat_dau']} – {ky['ngay_ket_thuc']} · ngày chốt RFM {ky['ngay_phan_tich']} · "
        f"K = {ky['k']} · phiên bản v{ky.get('phien_ban', 1)} · nguồn: {ky.get('file_nguon') or '—'}",
        4,
    )

    dong = 4
    chi_tieu = [
        ("Số khách hàng đưa vào phân cụm", ky["so_khach"], "khách"),
        ("Tổng số lô hàng hợp lệ", ky["so_lo"], "lô"),
        ("Tổng doanh thu thuần", ky["tong_doanh_thu"], "đồng"),
        ("Doanh thu (tỷ đồng)", round(ky["tong_doanh_thu"] / 1e9, 2), "tỷ"),
        ("R trung bình", ky["r_tb"], "ngày"),
        ("F trung bình", ky["f_tb"], "lô"),
        ("M trung bình", ky["m_tb"], "đồng"),
        ("Số cụm K", ky["k"], "cụm"),
        ("Tổng dòng thô trong file", ky["tong_dong_tho"], "dòng"),
        ("Dòng hợp lệ", ky["dong_hop_le"], "dòng"),
        ("Dòng bị loại khi làm sạch", ky["dong_bi_loai"], "dòng"),
        ("Khách không phát sinh trong kỳ", ky["so_khach_khong_phat_sinh"], "khách"),
        ("Thời điểm phân tích", ky.get("tao_luc", ""), ""),
    ]
    _dau_bang(ws, dong, ["Chỉ tiêu", "Giá trị", "Đơn vị"])
    for i, (ten, gt, dv) in enumerate(chi_tieu, start=dong + 1):
        ws.cell(row=i, column=1, value=ten).font = THUONG
        c = ws.cell(row=i, column=2, value=gt)
        c.font = DAM
        c.number_format = DINH_DANG_TIEN if dv in ("đồng", "dòng", "khách", "lô") else DINH_DANG_TY
        for j in (1, 2, 3):
            ws.cell(row=i, column=j).border = VIEN
        ws.cell(row=i, column=3, value=dv).font = THUONG
    _do_rong(ws, {1: 40, 2: 20, 3: 14})

    # --- bảng nhóm ---
    dong = dong + len(chi_tieu) + 3
    _tieu_de(ws, dong, "BẢNG NHÓM KHÁCH HÀNG", 8)
    _dau_bang(
        ws,
        dong + 1,
        ["Hạng (theo M)", "Tên nhóm", "Số khách", "R TB (ngày)", "F TB (lô)", "M TB (đồng)", "Doanh thu (đồng)", "Tỷ trọng DT (%)"],
    )
    for i, n in enumerate(nhom, start=dong + 2):
        gt = [
            n["so_thu_tu"], n["ten"], n["so_kh"], n["r_tb"], n["f_tb"],
            _tien(n["m_tb"]), _tien(n["doanh_thu"]), n["ty_trong_dt"],
        ]
        for j, v in enumerate(gt, start=1):
            c = ws.cell(row=i, column=j, value=v)
            c.font = THUONG
            c.border = VIEN
            if j in (6, 7):
                c.number_format = DINH_DANG_TIEN
            elif j in (4, 5):
                c.number_format = DINH_DANG_SO
            elif j == 8:
                c.number_format = DINH_DANG_SO
    _do_rong(ws, {1: 12, 2: 40, 3: 10, 4: 13, 5: 12, 6: 18, 7: 20, 8: 16})

    # --- RFM chi tiết ---
    ws3 = wb.create_sheet("RFM_CHI_TIET")
    _tieu_de(ws3, 1, f"CHỈ SỐ RFM VÀ NHÓM CỦA TỪNG KHÁCH — {ky['ten']}", 16)
    _phu(ws3, 2, "R và F và M là số thô (ngày / lô / đồng). Ba cột điểm đã chuẩn hoá 0–100 trong chính kỳ này.", 16)
    cot = [
        "Mã KH", "Tên khách hàng", "Nhân viên phụ trách", "Ngày giao dịch gần nhất",
        "R (ngày)", "F (lô)", "M (đồng)", "Điểm R", "Điểm F", "Điểm M", "Điểm RFM tổng",
        "Nhóm", "Hạng nhóm", "Cảnh báo sớm", "Nhóm dịch vụ chính",
    ]
    _dau_bang(ws3, 4, cot)
    for i, r in enumerate(rfm_rows, start=5):
        gt = [
            r["ma"], r["ten"], r["nhan_vien"], _ngay(r["ngay_gan_nhat"]),
            r["r"], r["f"], r["m"], r["diem_r"], r["diem_f"], r["diem_m"], r["diem_tong"],
            r["nhom_ten"], r["nhom_thu_tu"], r["canh_bao"] or "", "",
        ]
        for j, v in enumerate(gt, start=1):
            c = ws3.cell(row=i, column=j, value=v)
            c.font = THUONG
            c.border = VIEN
            if j == 7:
                c.number_format = DINH_DANG_TIEN
            elif j in (8, 9, 10, 11):
                c.number_format = DINH_DANG_DIEM
    _do_rong(ws3, {1: 10, 2: 44, 3: 20, 4: 22, 5: 10, 6: 8, 7: 18, 8: 9, 9: 9, 10: 9, 11: 14, 12: 32, 13: 10, 14: 26})
    ws3.freeze_panes = "A5"
    ws3.auto_filter.ref = f"A4:O{4 + len(rfm_rows)}"

    # --- làm sạch ---
    ws4 = wb.create_sheet("LAM_SACH")
    _tieu_de(ws4, 1, "KẾT QUẢ LÀM SẠCH DỮ LIỆU", 5)
    lam_sach = ky.get("lam_sach") or {}
    _dau_bang(ws4, 3, ["Lý do loại", "Số dòng"])
    dong = 4
    for x in lam_sach.get("theo_ly_do", []):
        ws4.cell(row=dong, column=1, value=x["ly_do"]).font = THUONG
        c = ws4.cell(row=dong, column=2, value=x["so_dong"])
        c.font = THUONG
        c.number_format = DINH_DANG_TIEN
        for j in (1, 2):
            ws4.cell(row=dong, column=j).border = VIEN
        dong += 1
    ws4.cell(row=dong, column=1, value="Tổng dòng thô").font = DAM
    ws4.cell(row=dong, column=2, value=ky["tong_dong_tho"]).font = DAM
    ws4.cell(row=dong + 1, column=1, value="Dòng hợp lệ").font = DAM
    ws4.cell(row=dong + 1, column=2, value=ky["dong_hop_le"]).font = DAM
    ws4.cell(row=dong + 2, column=1, value="Dòng bị loại").font = DAM
    ws4.cell(row=dong + 2, column=2, value=ky["dong_bi_loai"]).font = DAM

    dong += 4
    _tieu_de(ws4, dong, "CHI TIẾT DÒNG BỊ LOẠI", 5)
    _dau_bang(ws4, dong + 1, ["Dòng trong file", "Lý do", "Mã khách", "Mã vận đơn", "Chi tiết"])
    for i, d in enumerate(dong_loai, start=dong + 2):
        for j, v in enumerate([d["dong_so"], d["ly_do"], d["ma_khach"], d["ma_van_don"], d["chi_tiet"]], start=1):
            c = ws4.cell(row=i, column=j, value=v)
            c.font = THUONG
            c.border = VIEN
    _do_rong(ws4, {1: 18, 2: 34, 3: 14, 4: 18, 5: 64})

    # --- K ---
    ws5 = wb.create_sheet("CHON_K")
    _tieu_de(ws5, 1, "ĐÁNH GIÁ SỐ CỤM K", 5)
    _phu(ws5, 2, "WCSS càng thấp càng gọn, Silhouette càng cao càng tách biệt. K đang dùng được đánh dấu.", 5)
    _dau_bang(ws5, 4, ["K", "WCSS", "Silhouette", "Giảm WCSS so với K trước (%)", "Đang dùng"])
    for i, k in enumerate(k_scan, start=5):
        gt = [k["k"], k["wcss"], k.get("silhouette"), k.get("giam_wcss_pct"), "✓" if k["k"] == ky["k"] else ""]
        for j, v in enumerate(gt, start=1):
            c = ws5.cell(row=i, column=j, value=v)
            c.font = THUONG
            c.border = VIEN
            if j == 2:
                c.number_format = DINH_DANG_SO
            if j == 3:
                c.number_format = "0.000"
    _do_rong(ws5, {1: 8, 2: 14, 3: 14, 4: 26, 5: 12})

    # --- không phát sinh ---
    ws6 = wb.create_sheet("KHONG_PHAT_SINH")
    _tieu_de(ws6, 1, "KHÁCH KHÔNG PHÁT SINH LÔ HỢP LỆ TRONG KỲ (THEO DÕI)", 5)
    _phu(ws6, 2, "Những khách này không đưa vào K-Means nhưng vẫn giữ trong danh sách theo dõi.", 5)
    _dau_bang(ws6, 4, ["Mã KH", "Tên khách hàng", "Nhân viên phụ trách", "Số dòng trong file", "Lý do chính"])
    for i, k in enumerate(khong_phat_sinh, start=5):
        for j, v in enumerate([k["ma"], k["ten"], k["nhan_vien"], k["so_dong_tho"], k["ly_do"]], start=1):
            c = ws6.cell(row=i, column=j, value=v)
            c.font = THUONG
            c.border = VIEN
    _do_rong(ws6, {1: 12, 2: 42, 3: 20, 4: 18, 5: 34})

    return _luu(wb)


# --------------------------------------------------------------------------- #
# Kết quả so sánh hai kỳ
# --------------------------------------------------------------------------- #
def xuat_so_sanh(ss: dict) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = "SO_SANH_RFM"
    ws.sheet_view.showGridLines = False
    ten_nay, ten_truoc = ss["ky_nay"]["nhan"], ss["ky_truoc"]["nhan"]
    _tieu_de(ws, 1, f"SO SÁNH HAI KỲ: {ten_truoc} → {ten_nay}", 6)
    _phu(
        ws,
        2,
        f"Chỉ đối chiếu {ss['chung']['so_khach_chung']} khách hàng có mã ở cả hai kỳ · "
        f"ma trận lập với K = {ss['k_so_sanh']} cho cả hai kỳ.",
        6,
    )

    _dau_bang(ws, 4, ["Chỉ số", f"{ten_truoc}", f"{ten_nay}", "Chênh lệch", "Đơn vị", "Đọc"])
    for i, r in enumerate(ss["trung_binh"], start=5):
        if r["huong"] == "bang":
            doc = "Không đổi"
        elif r["tot_hon"]:
            doc = "Chuyển biến tích cực"
        else:
            doc = "Chuyển biến cần theo dõi"
        gt = [r["nhan"], r["truoc"], r["nay"], r["chenh"], r["don_vi"], doc]
        for j, v in enumerate(gt, start=1):
            c = ws.cell(row=i, column=j, value=v)
            c.font = THUONG
            c.border = VIEN
            if j in (2, 3, 4):
                c.number_format = DINH_DANG_TIEN if r["don_vi"] == "đồng" else DINH_DANG_SO
    _do_rong(ws, {1: 46, 2: 20, 3: 20, 4: 16, 5: 12, 6: 28})

    dong = 6 + len(ss["trung_binh"])
    _tieu_de(ws, dong, "TỔNG HỢP TỪNG KỲ", 6)
    _dau_bang(ws, dong + 1, ["Chỉ tiêu", f"{ten_truoc}", f"{ten_nay}", "Chênh lệch"])
    th = ss["tong_hop"]
    chi_tieu = [
        ("Số khách hàng", "so_khach", DINH_DANG_TIEN),
        ("Số lô hàng", "so_lo", DINH_DANG_TIEN),
        ("Tổng doanh thu (đồng)", "tong_doanh_thu", DINH_DANG_TIEN),
        ("R trung bình (ngày)", "r_tb", DINH_DANG_SO),
        ("F trung bình (lô)", "f_tb", DINH_DANG_SO),
        ("M trung bình (đồng)", "m_tb", DINH_DANG_TIEN),
    ]
    for i, (nhan, khoa, fmt) in enumerate(chi_tieu, start=dong + 2):
        gt = [nhan, th["truoc"][khoa], th["nay"][khoa], th["nay"][khoa] - th["truoc"][khoa]]
        for j, v in enumerate(gt, start=1):
            c = ws.cell(row=i, column=j, value=v)
            c.font = THUONG
            c.border = VIEN
            if j in (2, 3, 4):
                c.number_format = fmt

    # --- ma trận ---
    ws2 = wb.create_sheet("MA_TRAN_DICH_CHUYEN")
    ws2.sheet_view.showGridLines = False
    mt = ss["ma_tran"]
    _tieu_de(ws2, 1, f"MA TRẬN DỊCH CHUYỂN NHÓM — {ten_truoc} → {ten_nay}", len(mt["cot"]) + 3)
    _phu(ws2, 2, "Hàng: nhóm ở kỳ trước. Cột: nhóm ở kỳ này. Ô trên đường chéo là khách giữ nguyên nhóm.", len(mt["cot"]) + 3)
    _dau_bang(ws2, 4, [f"{ten_truoc} ↓ / {ten_nay} →"] + [c["ten"] for c in mt["cot"]] + ["Tổng kỳ trước"])
    for i, h in enumerate(mt["hang"]):
        dong = 5 + i
        c = ws2.cell(row=dong, column=1, value=h["ten"])
        c.font = DAM
        c.border = VIEN
        c.alignment = Alignment(wrap_text=True)
        for j, v in enumerate(mt["o"][i] + [mt["tong_hang"][i]], start=2):
            cc = ws2.cell(row=dong, column=j, value=v)
            cc.font = THUONG
            cc.border = VIEN
            cc.alignment = Alignment(horizontal="center")
    dong_tong = 5 + len(mt["hang"])
    c = ws2.cell(row=dong_tong, column=1, value="Tổng kỳ này")
    c.font = DAM
    for j, v in enumerate(mt["tong_cot"], start=2):
        cc = ws2.cell(row=dong_tong, column=j, value=v)
        cc.font = DAM
        cc.border = VIEN
        cc.alignment = Alignment(horizontal="center")
    ws2.cell(row=dong_tong, column=len(mt["cot"]) + 2, value=ss["thong_ke"]["tong_khach_chung"]).font = DAM
    _do_rong(ws2, {1: 40, **{i: 20 for i in range(2, len(mt["cot"]) + 3)}})

    dong = dong_tong + 2
    ws2.cell(row=dong, column=1, value="Thống kê dịch chuyển").font = DAM
    for i, (nhan, khoa) in enumerate(
        [
            ("Giữ nguyên nhóm", "giu_nguyen"),
            ("Thăng hạng", "thang_hang"),
            ("Tụt hạng", "tut_hang"),
            ("Chỉ có ở kỳ này", "moi_phat_sinh"),
            ("Chỉ có ở kỳ trước", "khong_phat_sinh"),
        ],
        start=dong + 1,
    ):
        ws2.cell(row=i, column=1, value=nhan).font = THUONG
        c = ws2.cell(row=i, column=2, value=ss["thong_ke"][khoa])
        c.font = DAM
        c.alignment = Alignment(horizontal="center")

    # --- đổi nhóm ---
    ws3 = wb.create_sheet("KHACH_DOI_NHOM")
    _tieu_de(ws3, 1, f"KHÁCH HÀNG ĐỔI NHÓM ({len(ss['doi_nhom'])} khách)", 12)
    _phu(ws3, 2, "Chỉ gồm khách có mã ở cả hai kỳ. Số thô R/F/M để đối chiếu giao dịch thật.", 12)
    _dau_bang(
        ws3,
        4,
        [
            "Mã KH", "Tên khách hàng", "Nhân viên phụ trách",
            f"Nhóm {ten_truoc}", f"Nhóm {ten_nay}", "Biến động",
            "R trước", "R nay", "F trước", "F nay", "M trước (đồng)", "M nay (đồng)",
        ],
    )
    for i, d in enumerate(ss["doi_nhom"], start=5):
        gt = [
            d["ma"], d["ten"], d["nhan_vien"], d["nhom_truoc"], d["nhom_nay"], d["bien_dong"],
            d["r_truoc"], d["r_nay"], d["f_truoc"], d["f_nay"], d["m_truoc"], d["m_nay"],
        ]
        for j, v in enumerate(gt, start=1):
            c = ws3.cell(row=i, column=j, value=v)
            c.font = THUONG
            c.border = VIEN
            if j in (11, 12):
                c.number_format = DINH_DANG_TIEN
    _do_rong(ws3, {1: 10, 2: 42, 3: 20, 4: 30, 5: 32, 6: 14, 7: 9, 8: 9, 9: 9, 10: 9, 11: 18, 12: 18})
    ws3.freeze_panes = "A5"

    return _luu(wb)
