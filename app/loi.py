# -*- coding: utf-8 -*-
"""Lỗi ứng dụng có mã — client dịch sang thông báo tiếng Việt.

Mọi lỗi trả về cho người dùng đều đi qua đây để không lộ stack trace.
Bảng mã lỗi: docs/05_API_CONTRACT.md mục 1.
"""
from __future__ import annotations

from typing import Any


class LoiUngDung(Exception):
    def __init__(
        self,
        ma_loi: str,
        thong_bao: str,
        http_status: int = 400,
        chi_tiet: dict[str, Any] | None = None,
    ):
        super().__init__(thong_bao)
        self.ma_loi = ma_loi
        self.thong_bao = thong_bao
        self.http_status = http_status
        self.chi_tiet = chi_tiet or {}

    def than(self) -> dict[str, Any]:
        return {
            "ma_loi": self.ma_loi,
            "thong_bao": self.thong_bao,
            "chi_tiet": self.chi_tiet,
        }
