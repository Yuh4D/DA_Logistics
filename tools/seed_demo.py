# -*- coding: utf-8 -*-
"""Sinh hai bộ dữ liệu mẫu cho hai kỳ demo và nạp vào cơ sở dữ liệu.

Mục đích: để buổi demo có sẵn hai kỳ đúng như kế hoạch triển khai
(`Kỳ 06–08/2026` và `Kỳ 09–11/2026`), không phải nhập tay.

Toàn bộ cách sinh dữ liệu nằm ở `app/services/mau_demo.py` (module đó cũng được
máy chủ dùng để tự nạp dữ liệu khi chạy trên hosting có đĩa tạm).

Chạy:  python tools/seed_demo.py            # thêm hai kỳ mẫu nếu chưa có
       python tools/seed_demo.py --reset    # xoá toàn bộ kỳ rồi nạp lại
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app import db  # noqa: E402
from app.services import mau_demo, storage  # noqa: E402

MAU = ROOT / "data" / "mau"


def main() -> int:
    reset = "--reset" in sys.argv
    print("Sinh dữ liệu mẫu cho hai kỳ:")

    bo_du_lieu = mau_demo.tao_bo_du_lieu()
    MAU.mkdir(parents=True, exist_ok=True)
    for bo in bo_du_lieu:
        dich = MAU / bo.ten_file
        dich.write_bytes(bo.noi_dung)
        print(f"  · {dich.relative_to(ROOT)}  ({bo.so_dong} dòng)")

    conn = db.ket_noi()
    try:
        if reset:
            for ky in storage.ds_ky(conn):
                storage.xoa_ky(conn, ky["id"])
            print("  · đã xoá toàn bộ kỳ cũ")

        da_co = {k["ten"] for k in storage.ds_ky(conn)}
        for bo in bo_du_lieu:
            if bo.ten in da_co and not reset:
                print(f"  · kỳ “{bo.ten}” đã có trong CSDL, bỏ qua (dùng --reset để nạp lại)")
                continue
            kq = mau_demo.nap_bo(conn, bo)
            print(
                f"  · Đã lưu kỳ “{kq['ten']}” (id={kq['ky_id']}): "
                f"{kq['dong_hop_le']}/{kq['so_dong_tho']} dòng hợp lệ · "
                f"{kq['so_khach']} khách · {kq['doanh_thu'] / 1e9:.2f} tỷ · nhóm {kq['co_nhom']}"
            )
    finally:
        conn.close()

    print("\nXong. Chạy máy chủ rồi mở http://127.0.0.1:8000 để xem.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
