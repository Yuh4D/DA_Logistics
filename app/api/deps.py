# -*- coding: utf-8 -*-
"""Phụ thuộc dùng chung cho các endpoint."""
from __future__ import annotations

import sqlite3
from typing import Annotated, Iterator

from fastapi import Depends

from .. import db


def lay_ket_noi() -> Iterator[sqlite3.Connection]:
    conn = db.ket_noi()
    try:
        yield conn
    finally:
        conn.close()


KetNoi = Annotated[sqlite3.Connection, Depends(lay_ket_noi)]
