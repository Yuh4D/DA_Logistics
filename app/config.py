# -*- coding: utf-8 -*-
"""Cấu hình đường dẫn và hằng số của ứng dụng.

Mọi đường dẫn tính từ thư mục gốc repo, không phụ thuộc thư mục đang đứng khi chạy.
Có thể đổi bằng biến môi trường khi cần (hữu ích cho test và cho buổi demo):
    RFM_DB      đường dẫn file SQLite (mặc định <repo>/app.db)
    RFM_DATA    thư mục chứa file tải lên, file tạm (mặc định <repo>/data)
"""
from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

DATA_DIR = Path(os.environ.get("RFM_DATA", ROOT / "data"))
UPLOAD_DIR = DATA_DIR / "uploads"
TMP_DIR = DATA_DIR / "tmp"
MAU_DIR = DATA_DIR / "mau"

DB_PATH = Path(os.environ.get("RFM_DB", ROOT / "app.db"))

WEB_DIR = ROOT / "web"

# Trên hosting dùng đĩa tạm (Render/Railway): đặt RFM_NAP_DEMO=1 để mỗi lần khởi động
# mà cơ sở dữ liệu trống thì nạp sẵn hai kỳ mẫu, người xem không gặp màn hình trắng.
NAP_DEMO = os.environ.get("RFM_NAP_DEMO", "").strip().lower() in ("1", "true", "yes", "co", "có")

# --- Tham số thuật toán (chốt tại docs/02_TECH_DECISIONS.md T14, docs/03 mục 5) ---
K_MAC_DINH = 4
K_MIN = 2
K_MAX = 6
RANDOM_STATE = 42
N_INIT = 10

# --- Quy tắc làm sạch ---
# Mã khách nội bộ / thử nghiệm: không tính vào phân tích. Để trống theo mặc định,
# có thể khai báo thêm bằng biến môi trường RFM_MA_NOI_BO="KH900,KH901".
MA_KHACH_NOI_BO: tuple[str, ...] = tuple(
    ma.strip().upper()
    for ma in os.environ.get("RFM_MA_NOI_BO", "").split(",")
    if ma.strip()
)

# Trạng thái đơn được coi là hợp lệ (đúng một giá trị theo hợp đồng dữ liệu).
TRANG_THAI_HOP_LE = "Hoàn tất"

# Tên cột bắt buộc của file đầu vào: khoá chuẩn → nhãn hiển thị cho người dùng.
COT_BAT_BUOC: dict[str, str] = {
    "ma_khach": "Mã khách hàng",
    "ten_khach": "Tên khách hàng",
    "nhan_vien": "Nhân viên phụ trách",
    "ky_bao_cao": "Kỳ báo cáo",
    "ma_van_don": "Mã vận đơn",
    "ngay_hoan_thanh": "Ngày hoàn thành",
    "nhom_dich_vu": "Nhóm dịch vụ",
    "doanh_thu": "Doanh thu thuần (VNĐ)",
    "trang_thai": "Trạng thái đơn",
}
COT_TUY_CHON: dict[str, str] = {
    "ghi_chu": "Ghi chú làm sạch dữ liệu",
}

# Đuôi file chấp nhận khi tải lên.
DUOI_FILE_HOP_LE = (".xlsx", ".xlsm", ".xls", ".csv")

# File tạm của bước "kiểm tra" bị xoá sau bao nhiêu giờ.
GIO_SONG_FILE_TAM = 24

# Thời gian hiển thị trên giao diện (múi giờ Việt Nam).
MUI_GIO = "Asia/Saigon"


def mui_gio():
    """Đối tượng múi giờ Việt Nam; máy Windows thiếu tzdata thì dùng UTC+7 cố định."""
    try:
        from zoneinfo import ZoneInfo

        return ZoneInfo(MUI_GIO)
    except Exception:  # noqa: BLE001 — thiếu dữ liệu múi giờ không được làm hỏng ứng dụng
        from datetime import timedelta, timezone

        return timezone(timedelta(hours=7), "ICT")
