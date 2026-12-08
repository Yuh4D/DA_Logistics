# -*- coding: utf-8 -*-
"""Kết nối SQLite và tạo bảng.

Dùng SQL thuần (quyết định T6 = đề xuất "SQL thuần + sqlite3" vì chỉ ~5 bảng).
Mỗi lần gọi mở một kết nối riêng — phù hợp với FastAPI chạy endpoint trong threadpool.
"""
from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from . import config

SCHEMA = """
PRAGMA journal_mode = WAL;
PRAGMA foreign_keys = ON;

-- Mỗi dòng là một phiên bản kết quả của một kỳ phân tích.
-- Chạy lại cùng một kỳ sẽ tạo phiên bản mới (phien_ban + 1), không ghi đè.
CREATE TABLE IF NOT EXISTS ky (
  id                        INTEGER PRIMARY KEY AUTOINCREMENT,
  ten                       TEXT    NOT NULL,
  phien_ban                 INTEGER NOT NULL DEFAULT 1,
  ngay_bat_dau              TEXT    NOT NULL,
  ngay_ket_thuc             TEXT    NOT NULL,
  ngay_phan_tich            TEXT    NOT NULL,
  k                         INTEGER NOT NULL DEFAULT 4,
  so_khach                  INTEGER NOT NULL DEFAULT 0,
  so_lo                     INTEGER NOT NULL DEFAULT 0,
  tong_dong_tho             INTEGER NOT NULL DEFAULT 0,
  dong_hop_le               INTEGER NOT NULL DEFAULT 0,
  dong_bi_loai              INTEGER NOT NULL DEFAULT 0,
  so_khach_khong_phat_sinh  INTEGER NOT NULL DEFAULT 0,
  tong_doanh_thu            INTEGER NOT NULL DEFAULT 0,
  r_tb                      REAL,
  f_tb                      REAL,
  m_tb                      REAL,
  file_nguon                TEXT,
  file_sha256               TEXT,
  file_luu                  TEXT,
  lam_sach_json             TEXT,
  k_scan_json               TEXT,
  ghi_chu                   TEXT,
  tao_luc                   TEXT    NOT NULL,
  UNIQUE (ten, phien_ban)
);

CREATE INDEX IF NOT EXISTS idx_ky_tao_luc ON ky (tao_luc DESC);

CREATE TABLE IF NOT EXISTS nhom (
  id           INTEGER PRIMARY KEY AUTOINCREMENT,
  ky_id        INTEGER NOT NULL REFERENCES ky(id) ON DELETE CASCADE,
  so_thu_tu    INTEGER NOT NULL,
  ten          TEXT    NOT NULL,
  so_kh        INTEGER NOT NULL,
  r_tb         REAL,
  f_tb         REAL,
  m_tb         REAL,
  doanh_thu    INTEGER,
  ty_trong_dt  REAL,
  UNIQUE (ky_id, so_thu_tu)
);

CREATE TABLE IF NOT EXISTS rfm (
  id           INTEGER PRIMARY KEY AUTOINCREMENT,
  ky_id        INTEGER NOT NULL REFERENCES ky(id) ON DELETE CASCADE,
  ma           TEXT    NOT NULL,
  ten          TEXT,
  nhan_vien    TEXT,
  ngay_gan_nhat TEXT,
  r            INTEGER NOT NULL,
  f            INTEGER NOT NULL,
  m            INTEGER NOT NULL,
  diem_r       REAL,
  diem_f       REAL,
  diem_m       REAL,
  diem_tong    REAL,
  nhom_thu_tu  INTEGER,
  nhom_ten     TEXT,
  bien_dong    TEXT,
  canh_bao     TEXT,
  UNIQUE (ky_id, ma)
);

CREATE INDEX IF NOT EXISTS idx_rfm_ky ON rfm (ky_id);

-- Khách có dòng trong file nhưng không còn lô hợp lệ nào trong kỳ:
-- không phân cụm, nhưng vẫn giữ để theo dõi (quyết định nghiệp vụ số 4).
CREATE TABLE IF NOT EXISTS khong_phat_sinh (
  id          INTEGER PRIMARY KEY AUTOINCREMENT,
  ky_id       INTEGER NOT NULL REFERENCES ky(id) ON DELETE CASCADE,
  ma          TEXT    NOT NULL,
  ten         TEXT,
  nhan_vien   TEXT,
  so_dong_tho INTEGER,
  ly_do       TEXT,
  UNIQUE (ky_id, ma)
);

-- Chi tiết từng dòng bị loại khi làm sạch (để xem lại và đối chiếu).
CREATE TABLE IF NOT EXISTS dong_loai (
  id          INTEGER PRIMARY KEY AUTOINCREMENT,
  ky_id       INTEGER NOT NULL REFERENCES ky(id) ON DELETE CASCADE,
  dong_so     INTEGER,
  ly_do       TEXT    NOT NULL,
  ma_khach    TEXT,
  ma_van_don  TEXT,
  chi_tiet    TEXT
);

CREATE INDEX IF NOT EXISTS idx_dong_loai_ky ON dong_loai (ky_id);
"""


def tao_bang(conn: sqlite3.Connection) -> None:
    """Tạo toàn bộ bảng nếu chưa có."""
    conn.executescript(SCHEMA)
    conn.commit()


def ket_noi(db_path: Path | None = None) -> sqlite3.Connection:
    """Mở kết nối SQLite mới, bật khoá ngoại và trả row dạng dict-like."""
    path = Path(db_path) if db_path else config.DB_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    tao_bang(conn)
    return conn


@contextmanager
def mo_ket_noi(db_path: Path | None = None) -> Iterator[sqlite3.Connection]:
    """Context manager: mở kết nối, tự đóng, lỗi thì rollback."""
    conn = ket_noi(db_path)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
