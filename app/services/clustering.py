# -*- coding: utf-8 -*-
"""Phân nhóm khách hàng bằng K-Means và đặt tên nhóm động.

Quyết định đã chốt (docs/02 T3, T14; docs/03 mục 5):
    đặc trưng  : 3 điểm 0–100 (diem_r, diem_f, diem_m)
    chuẩn hoá  : StandardScaler (z-score)
    thuật toán : KMeans(init="k-means++", n_init=10, random_state=42)
    đặt tên    : sắp cụm theo M trung bình giảm dần rồi gán tên theo hạng

Nhãn luôn gán lại từ dữ liệu, không mang tên của kỳ trước sang.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from .. import config
from .rfm import DongRfm

# Bảng tên nhóm theo hạng M trung bình (docs/03 mục 5.3).
TEN_THEO_K: dict[int, list[str]] = {
    3: [
        "Nhóm giá trị & tần suất cao",
        "Nhóm tăng trưởng & phổ thông",
        "Nhóm ngủ đông / Nguy cơ rời bỏ",
    ],
    4: [
        "Khách hàng chiến lược",
        "Khách hàng trung thành tiềm năng",
        "Khách hàng có nguy cơ rời bỏ",
        "Khách hàng ít hoạt động",
    ],
    5: [
        "Khách hàng chiến lược chủ lực",
        "Khách hàng trung thành / Bán chéo",
        "Nhóm tăng trưởng",
        "Nhóm ngủ đông",
        "Nhóm rời bỏ / Mất",
    ],
}


class LoiPhanCum(Exception):
    """Không đủ dữ liệu đa dạng để chia K cụm."""

    def __init__(self, thong_bao: str):
        super().__init__(thong_bao)
        self.ma_loi = "DU_LIEU_KHONG_DU_DA_DANG"
        self.thong_bao = thong_bao


@dataclass
class Cum:
    so_thu_tu: int
    ten: str
    so_kh: int = 0
    r_tb: float = 0.0
    f_tb: float = 0.0
    m_tb: float = 0.0
    doanh_thu: int = 0
    ty_trong_dt: float = 0.0
    danh_sach_ma: list[str] = field(default_factory=list)
    m_tb_chuan: float = 0.0  # M trung bình dùng để xếp hạng


def ten_nhom(k: int, hang: int) -> str:
    """Tên nhóm theo K và hạng M (hạng 1 = M cao nhất)."""
    ds = TEN_THEO_K.get(k)
    if ds and hang <= len(ds):
        return ds[hang - 1]
    return f"Nhóm {hang}"


def _ma_tran_dac_trung(khach: list[DongRfm]):
    import numpy as np

    return np.array([[d.diem_r, d.diem_f, d.diem_m] for d in khach], dtype=float)


def _chuan_hoa(X):
    from sklearn.preprocessing import StandardScaler

    return StandardScaler().fit_transform(X)


def _kiem_tra_dau_vao(khach: list[DongRfm], k: int) -> None:
    if len(khach) < k:
        raise LoiPhanCum(
            f"Chỉ có {len(khach)} khách hàng hợp lệ, không đủ để chia {k} nhóm. "
            "Hãy giảm số cụm K hoặc bổ sung dữ liệu."
        )
    so_diem_khac_nhau = len({(d.diem_r, d.diem_f, d.diem_m) for d in khach})
    if so_diem_khac_nhau < k:
        raise LoiPhanCum(
            f"Dữ liệu chỉ có {so_diem_khac_nhau} mức điểm RFM khác nhau, "
            f"không đủ đa dạng để chia {k} nhóm. Hãy giảm số cụm K."
        )


def phan_cum(khach: list[DongRfm], k: int | None = None) -> list[Cum]:
    """Chạy K-Means, gán nhãn động cho từng khách, trả danh sách cụm theo hạng M."""
    from sklearn.cluster import KMeans

    k = k or config.K_MAC_DINH
    _kiem_tra_dau_vao(khach, k)

    X = _chuan_hoa(_ma_tran_dac_trung(khach))
    mo_hinh = KMeans(
        n_clusters=k,
        init="k-means++",
        n_init=config.N_INIT,
        random_state=config.RANDOM_STATE,
    )
    nhan = mo_hinh.fit_predict(X)

    # Gom theo cụm, tính M trung bình để xếp hạng.
    nhom_tam: dict[int, list[DongRfm]] = {}
    for d, n in zip(khach, nhan):
        nhom_tam.setdefault(int(n), []).append(d)

    xep_hang = sorted(
        nhom_tam.items(),
        key=lambda kv: (-sum(d.m for d in kv[1]) / len(kv[1]), -len(kv[1]), kv[0]),
    )

    cum_ds: list[Cum] = []
    for hang, (ma_cum, ds) in enumerate(xep_hang, start=1):
        so_kh = len(ds)
        doanh_thu = sum(d.m for d in ds)
        cum = Cum(
            so_thu_tu=hang,
            ten=ten_nhom(k, hang),
            so_kh=so_kh,
            r_tb=round(sum(d.r for d in ds) / so_kh, 2),
            f_tb=round(sum(d.f for d in ds) / so_kh, 2),
            m_tb=round(doanh_thu / so_kh),
            doanh_thu=doanh_thu,
            danh_sach_ma=[d.ma for d in ds],
            m_tb_chuan=doanh_thu / so_kh,
        )
        cum_ds.append(cum)
        for d in ds:
            d.nhom_thu_tu = hang
            d.nhom_ten = cum.ten

    tong = sum(c.doanh_thu for c in cum_ds) or 1
    for c in cum_ds:
        c.ty_trong_dt = round(c.doanh_thu / tong * 100, 2)
    return cum_ds


def quet_k(
    khach: list[DongRfm],
    k_min: int = config.K_MIN,
    k_max: int = config.K_MAX,
) -> list[dict]:
    """Chạy thử K=2..6, trả WCSS (inertia) và Silhouette cho từng K."""
    from sklearn.cluster import KMeans
    from sklearn.metrics import silhouette_score

    if len(khach) < 3:
        return []
    X = _chuan_hoa(_ma_tran_dac_trung(khach))
    so_diem_khac_nhau = len({(d.diem_r, d.diem_f, d.diem_m) for d in khach})
    k_cao_nhat = min(k_max, len(khach) - 1, so_diem_khac_nhau)
    ket_qua: list[dict] = []
    truoc = None
    for k in range(k_min, k_cao_nhat + 1):
        mo_hinh = KMeans(
            n_clusters=k,
            init="k-means++",
            n_init=config.N_INIT,
            random_state=config.RANDOM_STATE,
        )
        nhan = mo_hinh.fit_predict(X)
        wcss = float(mo_hinh.inertia_)
        try:
            sil = float(silhouette_score(X, nhan))
        except ValueError:
            sil = None
        giam = None if truoc is None else round((truoc - wcss) / truoc * 100, 1) if truoc else None
        ket_qua.append(
            {
                "k": k,
                "wcss": round(wcss, 1),
                "silhouette": round(sil, 3) if sil is not None else None,
                "giam_wcss_pct": giam,
            }
        )
        truoc = wcss
    return ket_qua


def cum_tu_rfm(khach: list[DongRfm], k: int) -> list[Cum]:
    """Bản sao dữ liệu rồi phân cụm, dùng cho màn so sánh (không sửa bản gốc)."""
    import copy

    ban_sao = copy.deepcopy(khach)
    return phan_cum(ban_sao, k)
