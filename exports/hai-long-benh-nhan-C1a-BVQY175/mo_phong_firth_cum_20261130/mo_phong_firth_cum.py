"""Mô phỏng độ phủ KTC 95% của hệ số phơi nhiễm khi dùng hồi quy Firth trên dữ liệu gom cụm (thiết kế C1a).

Ba cách: (1) KTC hợp lý phạt hồ sơ, không hiệu chỉnh cụm; (2) KTC bootstrap theo cụm, bách phân vị;
(3) sai số chuẩn sandwich theo cụm trên điểm số đã sửa của Firth, hệ số CR1 + t(G−1) (cùng quy tắc mô hình chính SAP).
Tác động thật của phơi nhiễm = 0 ⇒ giá trị đúng ở mức quần thể (biên) cũng bằng 0 chính xác (x độc lập với hiệu ứng cụm
của kết cục và các hiệp biến). Dùng: python mo_phong_firth_cum.py <G> <m> <rho> <R> <B> <hat_giong> <tep_ra>
"""
import json
import math
import sys
import time

import numpy as np
from scipy import stats

sys.path.insert(0, sys.argv[8])
import run_stats_analysis as RS  # noqa: E402


def du_lieu(rng, G, m, rho):
    n = G * m
    cum = np.repeat(np.arange(G), m)
    # thời gian chờ (phút): thành phần theo bàn khám + cá nhân ⇒ ICC của x ≈ 0,31; đơn vị 15 phút
    x = (30 + 10 * rng.normal(size=G)[cum] + 15 * rng.normal(size=n)) / 15
    z_lt = rng.normal(size=(n, 4))
    z_np = rng.binomial(1, 0.3, size=(n, 15)).astype(float)
    sig2 = rho / (1 - rho) * math.pi ** 2 / 3 if rho > 0 else 0.0
    b_c = rng.normal(scale=math.sqrt(sig2), size=G)[cum] if sig2 > 0 else 0.0
    gam_lt = np.array([0.3, -0.2, 0.15, 0.0])
    gam_np = np.tile([0.3, -0.3, 0.0], 5)
    eta = -2.9 + z_lt @ gam_lt + z_np @ gam_np + b_c  # tác động thật của x = 0
    y = rng.binomial(1, 1 / (1 + np.exp(-eta))).astype(float)
    X = np.column_stack([np.ones(n), x, z_lt, z_np])
    return X, y, cum


def sandwich_cr1(X, y, b, cum, j):
    p = 1 / (1 + np.exp(-(X @ b)))
    W = p * (1 - p)
    A = X.T @ (X * W[:, None])
    Ainv = np.linalg.inv(A)
    h = np.einsum("ij,jk,ik->i", X * np.sqrt(W)[:, None], Ainv, X * np.sqrt(W)[:, None])
    u = X * (y - p + h * (0.5 - p))[:, None]
    G = len(np.unique(cum))
    S = np.zeros((X.shape[1], X.shape[1]))
    for c in np.unique(cum):
        s = u[cum == c].sum(axis=0)
        S += np.outer(s, s)
    n, k = X.shape
    V = Ainv @ S @ Ainv * (G / (G - 1)) * ((n - 1) / (n - k))
    se = math.sqrt(V[j, j])
    t = stats.t.ppf(0.975, G - 1)
    return b[j] - t * se, b[j] + t * se


def mot_lan(rng, G, m, rho, B):
    X, y, cum = du_lieu(rng, G, m, rho)
    b, lmax, ok = RS._firth_toi_uu(X, y)
    if not ok:
        return None
    j = 1
    p = 1 / (1 + np.exp(-(X @ b)))
    se = float(np.sqrt(np.diag(np.linalg.inv(X.T @ (X * (p * (1 - p))[:, None]))))[j])
    lo1, hi1 = RS._firth_ktc_ho_so(X, y, b, lmax, j, se)
    lo3, hi3 = sandwich_cr1(X, y, b, cum, j)
    chi_so = [np.flatnonzero(cum == c) for c in range(G)]
    mau, hong = [], 0
    for _ in range(B):
        chon = rng.integers(0, G, size=G)
        idx = np.concatenate([chi_so[c] for c in chon])
        try:
            bb, _l, okb = RS._firth_toi_uu(X[idx], y[idx], b0=b)
        except np.linalg.LinAlgError:
            okb = False
        if okb and np.all(np.isfinite(bb)):
            mau.append(bb[j])
        else:
            hong += 1
    lo2, hi2 = np.percentile(mau, [2.5, 97.5])
    return {"su_kien": float(y.sum()), "b": float(b[j]),
            "pl": [lo1, hi1], "boot": [float(lo2), float(hi2)], "sw": [lo3, hi3], "hong": hong}


def main():
    G, m, rho, R, B, hat = int(sys.argv[1]), int(sys.argv[2]), float(sys.argv[3]), int(sys.argv[4]), int(
        sys.argv[5]), int(sys.argv[6])
    rng = np.random.default_rng(hat)
    kq, t0 = [], time.time()
    for _ in range(R):
        r = mot_lan(rng, G, m, rho, B)
        if r is not None:
            kq.append(r)

    def phu(k):
        v = [r[k] for r in kq if r[k][0] is not None and r[k][1] is not None]
        cov = np.mean([lo <= 0 <= hi for lo, hi in v])
        return {"do_phu": round(float(cov), 4), "sai_so_mc": round(float(math.sqrt(cov * (1 - cov) / len(v))), 4),
                "do_rong_trung_vi": round(float(np.median([hi - lo for lo, hi in v])), 4),
                "loi_ngoai_trai": round(float(np.mean([lo > 0 for lo, hi in v])), 4),
                "loi_ngoai_phai": round(float(np.mean([hi < 0 for lo, hi in v])), 4), "so_lan": len(v)}

    ra = {"G": G, "m": m, "rho": rho, "R": R, "B": B, "hat_giong": hat, "so_lan_dung": len(kq),
          "su_kien_trung_vi": float(np.median([r["su_kien"] for r in kq])),
          "epv_trung_vi": float(np.median([r["su_kien"] for r in kq])) / 20,
          "hong_bootstrap_trung_binh": float(np.mean([r["hong"] for r in kq])),
          "ho_so_khong_hieu_chinh_cum": phu("pl"), "bootstrap_cum": phu("boot"), "sandwich_cr1_t": phu("sw"),
          "giay": round(time.time() - t0, 1)}
    with open(sys.argv[7], "w", encoding="utf-8") as f:
        json.dump(ra, f, ensure_ascii=False, indent=1)
    print(json.dumps(ra, ensure_ascii=False))


if __name__ == "__main__":
    main()
