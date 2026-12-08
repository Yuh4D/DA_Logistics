# -*- coding: utf-8 -*-
"""Kiểm tra giao diện bằng Playwright: chụp ảnh từng màn, ghi lại lỗi console.

Chạy khi máy chủ đang chạy:  python tools/kiem_tra_giao_dien.py [cổng]
Ảnh lưu ở tools/anh/

Ngoài việc chụp ảnh, script còn:
  · đổi kỳ ở màn so sánh,
  · lọc khách hàng theo nhóm "không phát sinh",
  · gửi một file sai định dạng để xem thông báo lỗi,
  · chạy trọn luồng tải dữ liệu với file mẫu rồi xoá kỳ vừa tạo.
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
ANH = ROOT / "tools" / "anh"
MAU = ROOT / "data" / "mau" / "du-lieu-ky-06-08-2026.xlsx"

MAN = [
    ("tong-quan", "tổng quan"),
    ("phan-nhom", "phân nhóm"),
    ("khach-hang", "danh sách khách hàng"),
    ("chon-k", "chọn số cụm K"),
    ("so-sanh", "so sánh"),
    ("tai-du-lieu", "tải dữ liệu"),
    ("luu-tru", "lưu trữ"),
]


def main() -> int:
    cong = sys.argv[1] if len(sys.argv) > 1 else "8123"
    goc = f"http://127.0.0.1:{cong}"
    ANH.mkdir(parents=True, exist_ok=True)
    loi: list[str] = []

    with sync_playwright() as p:
        trinh = p.chromium.launch()
        trang = trinh.new_page(viewport={"width": 1440, "height": 1000}, device_scale_factor=1)
        trang.on("console", lambda m: loi.append(f"console.{m.type}: {m.text}") if m.type in ("error", "warning") else None)
        trang.on("pageerror", lambda e: loi.append(f"pageerror: {e}"))

        for slug, ten in MAN:
            trang.goto(f"{goc}/#/{slug}", wait_until="networkidle")
            time.sleep(1.2)
            tep = ANH / f"{slug}.png"
            trang.screenshot(path=str(tep), full_page=True)
            print(f"  · {ten}: {tep.relative_to(ROOT)}")

        # đổi kỳ ở màn so sánh (nếu có kỳ khác để chọn)
        trang.goto(f"{goc}/#/so-sanh", wait_until="networkidle")
        time.sleep(1.0)
        chon = trang.query_selector("#ss-voi")
        so_lua_chon = trang.eval_on_selector("#ss-voi", "el => el.options.length") if chon else 0
        if so_lua_chon > 1:
            chon.select_option(index=1)
            time.sleep(1.2)
            tep = ANH / "so-sanh-doi-ky.png"
            trang.screenshot(path=str(tep), full_page=True)
            print(f"  · so sánh đổi kỳ: {tep.relative_to(ROOT)}")
        else:
            print(f"  · so sánh chỉ có {so_lua_chon} lựa chọn cho kỳ đối chiếu (bỏ qua bước đổi kỳ)")

        # lọc khách hàng không phát sinh
        trang.goto(f"{goc}/#/khach-hang", wait_until="networkidle")
        time.sleep(1.0)
        nut = trang.query_selector("#loc-nhom .fchip[data-nhom='khong_phat_sinh']")
        if nut:
            nut.click()
            time.sleep(1.0)
            tep = ANH / "khach-hang-loc.png"
            trang.screenshot(path=str(tep), full_page=True)
            print(f"  · lọc khách không phát sinh: {tep.relative_to(ROOT)}")

        # gửi file sai định dạng
        trang.goto(f"{goc}/#/tai-du-lieu", wait_until="networkidle")
        time.sleep(1.0)
        (ANH / "sai.txt").write_text("không phải bảng dữ liệu", encoding="utf-8")
        trang.set_input_files("#chon-file", str(ANH / "sai.txt"))
        trang.fill("#f-ten-ky", "Kỳ thử định dạng")
        trang.fill("#f-bat-dau", "2026-09-01")
        trang.fill("#f-ket-thuc", "2026-11-30")
        trang.fill("#f-phan-tich", "2026-12-01")
        trang.click("#nut-kiem-tra")
        time.sleep(1.2)
        co_loi = trang.query_selector("#loi-tai-lieu .alert.danger") is not None
        print(f"  · báo lỗi định dạng file: {'có' if co_loi else 'KHÔNG THẤY'}")
        if not co_loi:
            loi.append("Không thấy thông báo lỗi khi tải file .txt")
        trang.screenshot(path=str(ANH / "tai-du-lieu-loi.png"), full_page=True)

        # chạy trọn luồng với file mẫu: kiểm tra → xác nhận → dọn dẹp
        if MAU.exists():
            trang.set_input_files("#chon-file", str(MAU))
            trang.fill("#f-ten-ky", "Kỳ 06–08/2026")
            trang.fill("#f-bat-dau", "2026-06-01")
            trang.fill("#f-ket-thuc", "2026-08-31")
            trang.fill("#f-phan-tich", "2026-09-01")
            trang.click("#nut-kiem-tra")
            trang.wait_for_selector("#nut-xac-nhan", timeout=25000)
            time.sleep(0.6)
            trang.screenshot(path=str(ANH / "tai-du-lieu-kiem-tra.png"), full_page=True)
            co_phien_ban = trang.query_selector("#che-do-luu input[value='thay_the']") is not None
            print(f"  · bước kiểm tra dữ liệu: OK (có cảnh báo phiên bản: {'có' if co_phien_ban else 'KHÔNG'})")
            if not co_phien_ban:
                loi.append("Không thấy lựa chọn 'thay thế phiên bản' dù kỳ đã tồn tại")
            trang.click("#nut-xac-nhan")
            trang.wait_for_selector("#tai-tiep", timeout=30000)
            time.sleep(0.6)
            trang.screenshot(path=str(ANH / "tai-du-lieu-xong.png"), full_page=True)
            print("  · bước xác nhận và lưu kỳ: OK")
            # xoá phiên bản vừa tạo để không để lại rác trong CSDL
            ma_ky = trang.evaluate(
                """async () => {
                    const r = await fetch('/api/ky'); const j = await r.json();
                    const ds = j.du_lieu.filter(x => x.ten === 'Kỳ 06–08/2026').sort((a,b) => b.phien_ban - a.phien_ban);
                    if (ds.length < 2) return null;
                    await fetch('/api/ky/' + ds[0].id, {method: 'DELETE'});
                    return ds[0].id;
                }"""
            )
            print(f"  · đã dọn phiên bản thử nghiệm: {ma_ky}")

        trinh.close()

    if loi:
        # Lỗi 400 từ bài thử "gửi file sai định dạng" là chủ ý, không tính là lỗi giao diện.
        loi = [d for d in loi if "status of 400" not in d]
    if loi:
        print("\nLỗi console:")
        for d in sorted(set(loi)):
            print("  -", d)
        return 1
    print("\nKhông có lỗi console (đã bỏ qua lỗi 400 chủ ý của bài thử sai định dạng).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
