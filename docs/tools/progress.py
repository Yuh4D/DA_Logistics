# -*- coding: utf-8 -*-
"""Đếm checklist trong bộ tài liệu và (tuỳ chọn) cập nhật bảng tiến độ ở 00_INDEX.md.

Chạy:
    python docs/tools/progress.py            # chỉ in ra màn hình
    python docs/tools/progress.py --write    # ghi vào docs/00_INDEX.md giữa hai mốc
"""
from __future__ import annotations

import argparse
import re
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DOCS = ROOT / "docs"
INDEX = DOCS / "00_INDEX.md"
TASKS = DOCS / "tasks"

MARK_START = "<!-- TIEN-DO:START -->"
MARK_END = "<!-- TIEN-DO:END -->"

CHECKBOX = re.compile(r"^\s*-\s*\[([ xX])\]\s*(.+?)\s*$")

# Thứ tự hiển thị và nhãn của từng giai đoạn
GIAI_DOAN = [
    ("phase0_setup.md", "GĐ 0 — Khung dự án"),
    ("phase1_data_pipeline.md", "GĐ 1 — Lõi tính toán"),
    ("phase2_api.md", "GĐ 2 — API và lưu kỳ"),
    ("phase3_ui.md", "GĐ 3 — Giao diện"),
    ("phase4_auth_export.md", "GĐ 4 — Đăng nhập, xuất Excel"),
    ("phase5_tai_du_lieu_so_sanh.md", "GĐ 5 — Tải dữ liệu, so sánh, lịch sử"),
]


def dem_file(path: Path) -> tuple[int, int]:
    """Trả (số mục xong, tổng số mục)."""
    xong = tong = 0
    try:
        noi_dung = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return 0, 0
    for dong in noi_dung.splitlines():
        m = CHECKBOX.match(dong)
        if not m:
            continue
        tong += 1
        if m.group(1).lower() == "x":
            xong += 1
    return xong, tong


def ty_le(xong: int, tong: int) -> str:
    if tong == 0:
        return "—"
    return f"{round(xong / tong * 100)}%"


def tao_bang() -> list[str]:
    dong: list[str] = []
    tong_xong = tong_tat_ca = 0

    dong.append("| Giai đoạn | Tệp | Xong | Tổng | % |")
    dong.append("|---|---|---:|---:|---:|")

    co_du_lieu = False
    for ten_file, nhan in GIAI_DOAN:
        path = TASKS / ten_file
        if not path.exists():
            dong.append(f"| {nhan} | `{ten_file}` | — | — | — |")
            continue
        xong, tong = dem_file(path)
        tong_xong += xong
        tong_tat_ca += tong
        co_du_lieu = co_du_lieu or tong > 0
        dong.append(f"| {nhan} | `{ten_file}` | {xong} | {tong} | {ty_le(xong, tong)} |")

    if co_du_lieu:
        dong.append(f"| **Tổng** | | **{tong_xong}** | **{tong_tat_ca}** | **{ty_le(tong_xong, tong_tat_ca)}** |")
    else:
        dong.append("| *Chưa có checklist nào trong `docs/tasks/`* | | — | — | — |")

    dong.append("")
    dong.append("> Bảng này do `python docs/tools/progress.py --write` sinh ra; đừng sửa tay.")
    dong.append(f"> Cập nhật lần cuối: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    return dong


def ghi_vao_index(bang: list[str]) -> bool:
    if not INDEX.exists():
        print(f"Không thấy {INDEX}", file=sys.stderr)
        return False
    noi_dung = INDEX.read_text(encoding="utf-8")
    if MARK_START not in noi_dung or MARK_END not in noi_dung:
        print(f"Thiếu mốc {MARK_START} … {MARK_END} trong 00_INDEX.md", file=sys.stderr)
        return False

    truoc, phan_con_lai = noi_dung.split(MARK_START, 1)
    _, sau = phan_con_lai.split(MARK_END, 1)
    moi = truoc + MARK_START + "\n" + "\n".join(bang) + "\n" + MARK_END + sau
    INDEX.write_text(moi, encoding="utf-8")
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Đếm checklist tài liệu dự án")
    parser.add_argument("--write", action="store_true", help="ghi bảng tiến độ vào docs/00_INDEX.md")
    args = parser.parse_args()

    if not DOCS.exists():
        print(f"Không thấy thư mục {DOCS}", file=sys.stderr)
        return 2

    tat_ca = sorted(DOCS.rglob("*.md"))
    if not tat_ca:
        print("Không có tệp .md nào trong docs/", file=sys.stderr)
        return 2

    print("Tiến độ theo tệp")
    print("=" * 62)
    tong_xong = tong_tat_ca = 0
    rong = max(len(p.relative_to(DOCS).as_posix()) for p in tat_ca)
    for path in tat_ca:
        xong, tong = dem_file(path)
        if tong == 0:
            continue
        tong_xong += xong
        tong_tat_ca += tong
        ten = path.relative_to(DOCS).as_posix()
        print(f"  {ten:<{rong}}  {xong:>3}/{tong:<3}  {ty_le(xong, tong):>4}")

    print("=" * 62)
    print(f"  {'TỔNG (mọi tệp)':<{rong}}  {tong_xong:>3}/{tong_tat_ca:<3}  {ty_le(tong_xong, tong_tat_ca):>4}")
    print()
    print("Lưu ý: bảng ghi vào 00_INDEX.md chỉ tính checklist trong docs/tasks/,")
    print("       không tính bản sao thô ở 04_ROADMAP.md để tránh đếm hai lần.")

    if args.write:
        if ghi_vao_index(tao_bang()):
            print(f"\nĐã cập nhật {INDEX.relative_to(ROOT)}")
        else:
            return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
