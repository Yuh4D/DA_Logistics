# -*- coding: utf-8 -*-
"""Đọc file giao dịch (Excel / CSV) và làm sạch theo hợp đồng dữ liệu.

Quy tắc làm sạch áp theo thứ tự, mỗi dòng chỉ bị tính ở lý do đầu tiên khớp:

    0. Sai kỳ báo cáo            — cột "Kỳ báo cáo" khác kỳ đang chọn
    1. Đơn chưa hoàn tất          — Trạng thái đơn ≠ "Hoàn tất"
    2. Ngoài khoảng thời gian kỳ  — Ngày hoàn thành nằm ngoài [bắt đầu, kết thúc]
    3. Trùng mã vận đơn           — mã đã xuất hiện ở dòng hợp lệ trước đó
    4. Thiếu hoặc sai số liệu     — thiếu mã khách / ngày / doanh thu không dương
    5. Mã khách nội bộ / thử nghiệm

Bốn quy tắc in đậm trong hợp đồng (docs/03 mục 2.1) giữ nguyên thứ tự tương đối;
hai quy tắc 0 và 2 là phần bổ sung phục vụ việc chọn kỳ khi tải file lên.

Module này KHÔNG đụng tới cơ sở dữ liệu và KHÔNG tính RFM — chỉ đọc và lọc.
"""
from __future__ import annotations

import csv
import io
import re
import unicodedata
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any, Iterable

from .. import config


# --------------------------------------------------------------------------- #
# Lỗi có mã — client dịch sang thông báo tiếng Việt
# --------------------------------------------------------------------------- #
class LoiDuLieu(Exception):
    """Lỗi dữ liệu đầu vào, có mã và thông báo tiếng Việt cho người dùng cuối."""

    def __init__(self, ma_loi: str, thong_bao: str, chi_tiet: dict | None = None):
        super().__init__(thong_bao)
        self.ma_loi = ma_loi
        self.thong_bao = thong_bao
        self.chi_tiet = chi_tiet or {}


# --------------------------------------------------------------------------- #
# Chuẩn hoá chuỗi, số, ngày
# --------------------------------------------------------------------------- #
def bo_dau(s: str) -> str:
    """Bỏ dấu tiếng Việt: 'Mã khách hàng' → 'Ma khach hang'."""
    s = unicodedata.normalize("NFD", s)
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return s.replace("đ", "d").replace("Đ", "D")


def chuan_hoa_ten(v: Any) -> str:
    """Chuẩn hoá tên cột để so khớp: bỏ ngoặc, bỏ dấu, gộp khoảng trắng."""
    if v is None:
        return ""
    s = str(v).strip()
    s = re.sub(r"\([^)]*\)", " ", s)
    s = bo_dau(s).lower()
    s = re.sub(r"[^a-z0-9]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


BIEN_THE_COT: dict[str, str] = {
    "ma khach": "ma_khach",
    "ma khach hang": "ma_khach",
    "ma kh": "ma_khach",
    "ma khach hang ": "ma_khach",
    "ten khach": "ten_khach",
    "ten khach hang": "ten_khach",
    "ten cong ty": "ten_khach",
    "ten doanh nghiep": "ten_khach",
    "nhan vien": "nhan_vien",
    "nhan vien phu trach": "nhan_vien",
    "sales": "nhan_vien",
    "ky bao cao": "ky_bao_cao",
    "ky": "ky_bao_cao",
    "ma van don": "ma_van_don",
    "so van don": "ma_van_don",
    "ma lo hang": "ma_van_don",
    "ngay hoan thanh": "ngay_hoan_thanh",
    "ngay giao hang": "ngay_hoan_thanh",
    "nhom dich vu": "nhom_dich_vu",
    "dich vu": "nhom_dich_vu",
    "doanh thu thuan": "doanh_thu",
    "doanh thu": "doanh_thu",
    "doanh thu thuan vnd": "doanh_thu",
    "trang thai don": "trang_thai",
    "trang thai": "trang_thai",
    "ghi chu lam sach du lieu": "ghi_chu",
    "ghi chu": "ghi_chu",
}

# Tên hiển thị tiếng Việt theo khoá chuẩn.
NHAN_COT: dict[str, str] = dict(config.COT_BAT_BUOC) | dict(config.COT_TUY_CHON)

# Lý do loại — nhãn cố định để thống kê ổn định giữa các file.
LY_DO = {
    "sai_ky": "Sai kỳ báo cáo",
    "chua_hoan_tat": "Đơn chưa hoàn tất",
    "ngoai_khoang": "Ngoài khoảng thời gian của kỳ",
    "trung_ma": "Trùng mã vận đơn",
    "thieu_so_lieu": "Thiếu hoặc sai số liệu",
    "ma_noi_bo": "Mã khách nội bộ / thử nghiệm",
}

# Thứ tự tính lý do loại (dòng chỉ tính ở lý do đầu tiên khớp).
THU_TU_LY_DO = ["sai_ky", "chua_hoan_tat", "ngoai_khoang", "trung_ma", "thieu_so_lieu", "ma_noi_bo"]


def doc_so(v: Any) -> float | None:
    """Đọc số tiền: chấp nhận 1150700000, '1.150.700.000', '1,150,700', '1150700000 đ'."""
    if v is None:
        return None
    if isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return float(v)
    s = str(v).strip()
    if not s:
        return None
    s = s.replace("₫", "").replace("VNĐ", "").replace("VND", "").replace("đ", "").replace(" ", "")
    s = re.sub(r"[^0-9,.\-]", "", s)
    if not s or s in {"-", ".", ","}:
        return None
    co_phay, co_cham = "," in s, "." in s
    if co_phay and co_cham:
        # Quy ước Việt Nam: dấu chấm là phân cách nghìn, dấu phẩy là phần thập phân.
        s = s.replace(".", "").replace(",", ".")
    elif co_phay:
        s = s.replace(",", "") if re.search(r",\d{3}(?!\d)", s) else s.replace(",", ".")
    elif co_cham:
        phan = s.split(".")
        if len(phan) > 2 or (len(phan) == 2 and len(phan[1]) == 3):
            s = s.replace(".", "")
    try:
        return float(s)
    except ValueError:
        return None


NGAY_DINH_DANG = (
    "%Y-%m-%d",
    "%d/%m/%Y",
    "%d-%m-%Y",
    "%Y/%m/%d",
    "%d.%m.%Y",
    "%Y%m%d",
)


def doc_ngay(v: Any) -> date | None:
    """Đọc ngày: datetime/date, số serial Excel, chuỗi yyyy-mm-dd hoặc dd/mm/yyyy."""
    if v is None:
        return None
    if isinstance(v, datetime):
        return v.date()
    if isinstance(v, date):
        return v
    if isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        # Serial ngày của Excel (gốc 1899-12-30) hoặc số ngày kể từ 1970.
        so = float(v)
        if 20000 <= so <= 80000:
            return (datetime(1899, 12, 30) + timedelta(days=so)).date()
        if 1 <= so <= 60000:
            return (datetime(1970, 1, 1) + timedelta(days=so)).date()
        return None
    s = str(v).strip()
    if not s:
        return None
    # 2026-06-25 00:00:00 → lấy 10 ký tự đầu
    s = s.split("T")[0].split(" ")[0]
    for fmt in NGAY_DINH_DANG:
        try:
            return datetime.strptime(s, fmt).date()
        except ValueError:
            continue
    # 25/6/2026 (không đệm 0)
    m = re.fullmatch(r"(\d{1,2})/(\d{1,2})/(\d{4})", s)
    if m:
        try:
            return date(int(m.group(3)), int(m.group(2)), int(m.group(1)))
        except ValueError:
            return None
    return None


def chuan_hoa_ky(s: Any) -> str:
    """Chuẩn hoá tên kỳ để so sánh: 'Q2/2026', 'q2-2026', 'Quý 2/2026' → 'q2/2026'."""
    if s is None:
        return ""
    t = bo_dau(str(s)).lower()
    t = t.replace("quy", "q").replace("qui", "q")
    t = re.sub(r"\s+", "", t)
    t = t.replace("-", "/").replace("_", "/").replace(".", "/")
    m = re.fullmatch(r"q?(\d{1,2})/?(\d{4})", t)
    if m:
        return f"q{int(m.group(1))}/{m.group(2)}"
    return t


# --------------------------------------------------------------------------- #
# Cấu trúc kết quả
# --------------------------------------------------------------------------- #
@dataclass
class DongTho:
    """Một dòng dữ liệu giao dịch đọc được từ file, chưa qua kiểm tra."""

    dong_so: int
    ma_khach: str
    ten_khach: str
    nhan_vien: str
    ky_bao_cao: str
    ma_van_don: str
    ngay_hoan_thanh: str
    nhom_dich_vu: str
    doanh_thu: Any
    trang_thai: str
    ghi_chu: str


@dataclass
class DongSach:
    """Một dòng giao dịch đã qua làm sạch, dùng để tính RFM."""

    dong_so: int
    ma_khach: str
    ten_khach: str
    nhan_vien: str
    ma_van_don: str
    ngay: date
    nhom_dich_vu: str
    doanh_thu: int


@dataclass
class DongBiLoai:
    dong_so: int
    ly_do: str
    ma_khach: str
    ma_van_don: str
    chi_tiet: str


@dataclass
class KetQuaLamSach:
    ten_file: str
    ten_ky: str
    ngay_bat_dau: date
    ngay_ket_thuc: date
    ngay_phan_tich: date
    tong_dong_tho: int = 0
    theo_ly_do: dict[str, int] = field(default_factory=dict)
    sach: list[DongSach] = field(default_factory=list)
    bi_loai: list[DongBiLoai] = field(default_factory=list)
    canh_bao: list[str] = field(default_factory=list)
    thong_tin_cot: dict[str, Any] = field(default_factory=dict)
    so_dong_trang: int = 0
    so_dong_tong_cong: int = 0
    khach_co_dong: set[str] = field(default_factory=set)
    ma_khach_trong_file: set[str] = field(default_factory=set)

    # --- các con số dẫn xuất ---
    @property
    def dong_hop_le(self) -> int:
        return len(self.sach)

    @property
    def dong_bi_loai(self) -> int:
        return len(self.bi_loai)

    @property
    def danh_sach_ly_do(self) -> list[dict]:
        return [
            {"ma": ma, "ly_do": LY_DO[ma], "so_dong": self.theo_ly_do.get(ma, 0)}
            for ma in THU_TU_LY_DO
        ]

    def tom_tat(self) -> dict[str, Any]:
        """Bản tóm tắt để lưu vào DB và trả về giao diện."""
        return {
            "ten_file": self.ten_file,
            "tong_dong_tho": self.tong_dong_tho,
            "dong_hop_le": self.dong_hop_le,
            "dong_bi_loai": self.dong_bi_loai,
            "so_dong_trang": self.so_dong_trang,
            "so_dong_tong_cong": self.so_dong_tong_cong,
            "theo_ly_do": self.danh_sach_ly_do,
            "so_khach_trong_file": len(self.ma_khach_trong_file),
            "so_khach_co_dong": len(self.khach_co_dong),
            "thong_tin_cot": self.thong_tin_cot,
            "canh_bao": self.canh_bao,
            "ngay_bat_dau": self.ngay_bat_dau.isoformat(),
            "ngay_ket_thuc": self.ngay_ket_thuc.isoformat(),
            "ngay_phan_tich": self.ngay_phan_tich.isoformat(),
        }


# --------------------------------------------------------------------------- #
# Đọc file thô
# --------------------------------------------------------------------------- #
def _la_dong_tong_cong(vals: Iterable[Any]) -> bool:
    for v in vals:
        if v is None:
            continue
        t = bo_dau(str(v)).strip().lower()
        if t:
            return t.startswith("tong") or t.startswith("total")
    return False


def _tim_dong_tieu_de(hang: list[list[Any]], so_dong_toi_da: int = 40) -> tuple[int, dict[int, str]]:
    """Tìm dòng tiêu đề: dòng đầu tiên chứa đủ các cột bắt buộc.

    Trả (chỉ số dòng 0-based, {chỉ số cột: khoá chuẩn}).
    """
    can_co = set(config.COT_BAT_BUOC)
    for i, vals in enumerate(hang[:so_dong_toi_da]):
        anh_xa: dict[int, str] = {}
        for j, v in enumerate(vals):
            khoa = BIEN_THE_COT.get(chuan_hoa_ten(v))
            if khoa and khoa not in anh_xa.values():
                anh_xa[j] = khoa
        if can_co.issubset(set(anh_xa.values())):
            return i, anh_xa
    return -1, {}


def _doc_xlsx(noi_dung: bytes) -> list[tuple[str, list[list[Any]]]]:
    from openpyxl import load_workbook

    try:
        wb = load_workbook(io.BytesIO(noi_dung), read_only=True, data_only=True)
    except Exception as exc:  # noqa: BLE001 — mọi lỗi đọc file đều là "sai định dạng"
        raise LoiDuLieu(
            "FILE_SAI_DINH_DANG",
            "Không đọc được file Excel. Cần file .xlsx hoặc .xls đúng định dạng.",
            {"chi_tiet_ky_thuat": str(exc)},
        ) from exc
    ket_qua = []
    try:
        for ws in wb.worksheets:
            hang = [list(r) for r in ws.iter_rows(values_only=True)]
            ket_qua.append((ws.title, hang))
    finally:
        wb.close()
    return ket_qua


def _doc_xls(noi_dung: bytes) -> list[tuple[str, list[list[Any]]]]:
    try:
        import xlrd
    except ImportError as exc:  # pragma: no cover
        raise LoiDuLieu(
            "FILE_SAI_DINH_DANG",
            "Máy chưa cài thư viện đọc file .xls cũ. Hãy lưu file sang .xlsx rồi tải lại.",
        ) from exc
    try:
        sach = xlrd.open_workbook(file_contents=noi_dung)
    except Exception as exc:  # noqa: BLE001
        raise LoiDuLieu(
            "FILE_SAI_DINH_DANG",
            "Không đọc được file .xls. Hãy mở bằng Excel và lưu lại dưới dạng .xlsx.",
            {"chi_tiet_ky_thuat": str(exc)},
        ) from exc

    ket_qua = []
    for sh in sach.sheets():
        hang: list[list[Any]] = []
        for rn in range(sh.nrows):
            dong: list[Any] = []
            for cn in range(sh.ncols):
                o = sh.cell(rn, cn)
                v = o.value
                if o.ctype == xlrd.XL_CELL_DATE:
                    try:
                        v = xlrd.xldate_as_datetime(v, sach.datemode)
                    except Exception:  # noqa: BLE001
                        v = None
                elif o.ctype in (xlrd.XL_CELL_EMPTY, xlrd.XL_CELL_BLANK):
                    v = None
                dong.append(v)
            hang.append(dong)
        ket_qua.append((sh.name, hang))
    return ket_qua


def _doc_csv(noi_dung: bytes) -> list[tuple[str, list[list[Any]]]]:
    chuoi = None
    for enc in ("utf-8-sig", "utf-8", "cp1258", "cp1252"):
        try:
            chuoi = noi_dung.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    if chuoi is None:
        raise LoiDuLieu(
            "FILE_SAI_DINH_DANG",
            "Không đọc được file CSV. Hãy lưu file với bảng mã UTF-8 rồi tải lại.",
        )
    # Đoán dấu phân cách trên vài dòng đầu.
    mau = "\n".join(chuoi.splitlines()[:10])
    dau = ","
    for thu in ("\t", ";", ",", "|"):
        if mau.count(thu) >= 3:
            dau = thu
            break
    hang = [list(r) for r in csv.reader(io.StringIO(chuoi), delimiter=dau)]
    return [("CSV", hang)]


def doc_file(noi_dung: bytes, ten_file: str) -> tuple[list[DongTho], dict[str, Any]]:
    """Đọc file và trả (danh sách dòng thô, thông tin cấu trúc)."""
    duoi = Path(ten_file).suffix.lower()
    if duoi not in config.DUOI_FILE_HOP_LE:
        raise LoiDuLieu(
            "FILE_SAI_DINH_DANG",
            f"Chỉ nhận file {', '.join(config.DUOI_FILE_HOP_LE)}. File bạn tải là “{duoi or 'không rõ đuôi'}”.",
        )
    if not noi_dung:
        raise LoiDuLieu("FILE_RONG", "File tải lên đang trống (0 byte).")

    if duoi in (".xlsx", ".xlsm"):
        bang = _doc_xlsx(noi_dung)
    elif duoi == ".xls":
        bang = _doc_xls(noi_dung)
    else:
        bang = _doc_csv(noi_dung)

    # Tìm sheet + dòng tiêu đề đầu tiên thoả mãn.
    for ten_sheet, hang in bang:
        idx, anh_xa = _tim_dong_tieu_de(hang)
        if idx >= 0:
            break
    else:
        # Không sheet nào đủ cột — báo rõ thiếu cột nào (dựa trên sheet nhiều cột nhất).
        nhieu_nhat = max(bang, key=lambda b: max((len(r) for r in b[1]), default=0)) if bang else ("", [])
        _, anh_xa_gan = _tim_dong_tieu_de(nhieu_nhat[1]) if nhieu_nhat[1] else (-1, {})
        co = set(anh_xa_gan.values())
        thieu = [nhan for khoa, nhan in config.COT_BAT_BUOC.items() if khoa not in co]
        if not any(hang for _, hang in bang):
            raise LoiDuLieu("FILE_RONG", "File không có dữ liệu nào.")
        raise LoiDuLieu(
            "FILE_THIEU_COT",
            "File thiếu cột bắt buộc: " + ", ".join(thieu) + ".",
            {"thieu_cot": thieu, "sheet_da_kiem_tra": [t for t, _ in bang][:10]},
        )

    dong_tho: list[DongTho] = []
    so_dong_trang = 0
    so_dong_tong = 0
    for vals in hang[idx + 1 :]:
        if all(v is None or (isinstance(v, str) and not v.strip()) for v in vals):
            so_dong_trang += 1
            continue
        if _la_dong_tong_cong(vals):
            so_dong_tong += 1
            continue

        def lay(khoa: str) -> Any:
            for j, k in anh_xa.items():
                if k == khoa and j < len(vals):
                    return vals[j]
            return None

        ma = lay("ma_khach")
        mvd = lay("ma_van_don")
        if ma is None and mvd is None:
            # Dòng không có khoá nào — bỏ qua như dòng trang trí.
            so_dong_trang += 1
            continue
        dong_tho.append(
            DongTho(
                dong_so=0,  # đánh số lại sau, chỉ tính dòng dữ liệu
                ma_khach=str(ma).strip() if ma is not None else "",
                ten_khach=str(lay("ten_khach")).strip() if lay("ten_khach") is not None else "",
                nhan_vien=str(lay("nhan_vien")).strip() if lay("nhan_vien") is not None else "",
                ky_bao_cao=str(lay("ky_bao_cao")).strip() if lay("ky_bao_cao") is not None else "",
                ma_van_don=str(mvd).strip() if mvd is not None else "",
                ngay_hoan_thanh="" if lay("ngay_hoan_thanh") is None else str(lay("ngay_hoan_thanh")).strip(),
                nhom_dich_vu=str(lay("nhom_dich_vu")).strip() if lay("nhom_dich_vu") is not None else "",
                doanh_thu=lay("doanh_thu"),
                trang_thai=str(lay("trang_thai")).strip() if lay("trang_thai") is not None else "",
                ghi_chu=str(lay("ghi_chu")).strip() if lay("ghi_chu") is not None else "",
            )
        )

    # Đánh số dòng dữ liệu 1..n để báo cáo dễ đối chiếu với file.
    for i, d in enumerate(dong_tho, start=1):
        d.dong_so = i

    thong_tin = {
        "sheet": ten_sheet,
        "dong_tieu_de": idx + 1,
        "cot_nhan_dien": {NHAN_COT.get(k, k): k for k in anh_xa.values()},
        "ten_file": ten_file,
        "duoi_file": duoi,
        "so_dong_trang": so_dong_trang,
        "so_dong_tong_cong": so_dong_tong,
        "co_cot_ghi_chu": "ghi_chu" in anh_xa.values(),
    }
    return dong_tho, thong_tin


# --------------------------------------------------------------------------- #
# Làm sạch
# --------------------------------------------------------------------------- #
def lam_sach(
    dong_tho: list[DongTho],
    *,
    ten_file: str,
    ten_ky: str,
    ngay_bat_dau: date,
    ngay_ket_thuc: date,
    ngay_phan_tich: date,
    thong_tin: dict[str, Any] | None = None,
) -> KetQuaLamSach:
    """Áp quy tắc làm sạch, trả kết quả chi tiết theo từng lý do."""
    kq = KetQuaLamSach(
        ten_file=ten_file,
        ten_ky=ten_ky,
        ngay_bat_dau=ngay_bat_dau,
        ngay_ket_thuc=ngay_ket_thuc,
        ngay_phan_tich=ngay_phan_tich,
        tong_dong_tho=len(dong_tho),
        theo_ly_do={ma: 0 for ma in THU_TU_LY_DO},
        thong_tin_cot=thong_tin or {},
        so_dong_trang=(thong_tin or {}).get("so_dong_trang", 0),
        so_dong_tong_cong=(thong_tin or {}).get("so_dong_tong_cong", 0),
    )

    if ngay_phan_tich < ngay_ket_thuc:
        kq.canh_bao.append(
            "Ngày chốt RFM đang sớm hơn ngày kết thúc kỳ. Các giao dịch sau ngày chốt sẽ có R âm."
        )

    ky_chuan = chuan_hoa_ky(ten_ky)
    ma_da_giu: set[str] = set()
    ky_file: dict[str, int] = {}
    ky_goc: dict[str, str] = {}  # giữ nguyên chuỗi gốc để báo lỗi cho dễ hiểu
    so_khac_ky = 0

    def loai(d: DongTho, ma_ly_do: str, chi_tiet: str = "") -> None:
        kq.theo_ly_do[ma_ly_do] += 1
        kq.bi_loai.append(DongBiLoai(d.dong_so, LY_DO[ma_ly_do], d.ma_khach, d.ma_van_don, chi_tiet))

    for d in dong_tho:
        khoa_ky = chuan_hoa_ky(d.ky_bao_cao)
        ky_file[khoa_ky] = ky_file.get(khoa_ky, 0) + 1
        if khoa_ky and d.ky_bao_cao:
            ky_goc.setdefault(khoa_ky, d.ky_bao_cao)
        if d.ma_khach:
            kq.ma_khach_trong_file.add(d.ma_khach)

        # 0. Sai kỳ báo cáo
        if d.ky_bao_cao and chuan_hoa_ky(d.ky_bao_cao) != ky_chuan:
            so_khac_ky += 1
            loai(d, "sai_ky", f"File ghi kỳ “{d.ky_bao_cao}”, đang phân tích kỳ “{ten_ky}”")
            continue

        # 1. Đơn chưa hoàn tất
        if bo_dau(d.trang_thai).strip().lower() != bo_dau(config.TRANG_THAI_HOP_LE).strip().lower():
            loai(d, "chua_hoan_tat", f"Trạng thái: {d.trang_thai or '(trống)'}")
            continue

        # 2. Ngoài khoảng thời gian của kỳ
        ngay = doc_ngay(d.ngay_hoan_thanh)
        if ngay is not None and not (ngay_bat_dau <= ngay <= ngay_ket_thuc):
            loai(d, "ngoai_khoang", f"Ngày {ngay.isoformat()} ngoài khoảng {ngay_bat_dau}–{ngay_ket_thuc}")
            continue

        # 3. Trùng mã vận đơn (chỉ tính với các dòng đã được giữ)
        if d.ma_van_don:
            if d.ma_van_don.upper() in ma_da_giu:
                loai(d, "trung_ma", f"Mã vận đơn {d.ma_van_don} đã xuất hiện ở dòng hợp lệ trước đó")
                continue

        # 4. Thiếu hoặc sai số liệu
        van_de: list[str] = []
        if not d.ma_khach:
            van_de.append("thiếu mã khách hàng")
        if ngay is None:
            van_de.append("ngày hoàn thành trống hoặc không đọc được")
        tien = doc_so(d.doanh_thu)
        if tien is None:
            van_de.append("doanh thu trống hoặc không đọc được")
        elif tien <= 0:
            van_de.append(f"doanh thu không dương ({tien:,.0f} đ)")
        if van_de:
            loai(d, "thieu_so_lieu", "; ".join(van_de))
            continue

        # 5. Mã khách nội bộ / thử nghiệm
        if d.ma_khach.upper() in config.MA_KHACH_NOI_BO:
            loai(d, "ma_noi_bo", f"Mã {d.ma_khach} nằm trong danh sách mã nội bộ")
            continue

        assert ngay is not None and tien is not None
        if d.ma_van_don:
            ma_da_giu.add(d.ma_van_don.upper())
        kq.sach.append(
            DongSach(
                dong_so=d.dong_so,
                ma_khach=d.ma_khach,
                ten_khach=d.ten_khach or d.ma_khach,
                nhan_vien=d.nhan_vien,
                ma_van_don=d.ma_van_don,
                ngay=ngay,
                nhom_dich_vu=d.nhom_dich_vu,
                doanh_thu=int(round(tien)),
            )
        )
        kq.khach_co_dong.add(d.ma_khach)

    # --- Kiểm tra kỳ báo cáo ở mức cả file ---
    ky_trong_file = {k for k in ky_file if k}
    if ky_trong_file and ky_chuan and ky_chuan not in ky_trong_file:
        ds = ", ".join(sorted(ky_goc.get(k, k) for k in ky_trong_file))
        raise LoiDuLieu(
            "FILE_SAI_KY",
            f"File là kỳ {ds}, trong khi kỳ đang chọn là {ten_ky}. "
            "Hãy chọn đúng kỳ, hoặc sửa cột “Kỳ báo cáo” trong file.",
            {"ky_trong_file": sorted(ky_goc.get(k, k) for k in ky_trong_file), "ten_ky": ten_ky},
        )
    if so_khac_ky:
        kq.canh_bao.append(
            f"Có {so_khac_ky} dòng ghi kỳ khác “{ten_ky}” nên đã bị loại ở bước kiểm tra kỳ báo cáo."
        )
    if kq.tong_dong_tho == 0:
        raise LoiDuLieu("FILE_RONG", "File không có dòng giao dịch nào.")
    if not kq.sach:
        raise LoiDuLieu(
            "DU_LIEU_KHONG_HOP_LE",
            "Sau khi làm sạch không còn dòng giao dịch hợp lệ nào. "
            "Hãy kiểm tra lại cột Trạng thái đơn, Ngày hoàn thành và Doanh thu.",
            {"theo_ly_do": kq.danh_sach_ly_do},
        )

    # Cảnh báo chất lượng dữ liệu (không chặn).
    thieu_ten = sum(1 for d in kq.sach if d.ten_khach == d.ma_khach)
    if thieu_ten:
        kq.canh_bao.append(f"{thieu_ten} dòng thiếu tên khách hàng — tạm dùng mã khách để hiển thị.")
    thieu_nv = sum(1 for d in kq.sach if not d.nhan_vien)
    if thieu_nv:
        kq.canh_bao.append(f"{thieu_nv} dòng thiếu nhân viên phụ trách.")
    if kq.theo_ly_do.get("trung_ma"):
        kq.canh_bao.append(
            f"{kq.theo_ly_do['trung_ma']} dòng trùng mã vận đơn đã bị loại (giữ dòng xuất hiện đầu tiên)."
        )
    return kq
