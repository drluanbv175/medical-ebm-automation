#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""mo_hinh_do_lap.py — mô hình cho dữ liệu ĐO LẶP (cùng người đo nhiều lần, dạng dài: một dòng mỗi lần đo).

Vì sao (06/12/2026, phần B M1 của phương án (b) đánh giá cổng G6 — bác sĩ duyệt 05/12/2026): bộ máy G6 chỉ có trước–sau
ghép cặp (đúng HAI lần đo, dạng rộng). Đề tài theo dõi dọc có từ ba lần đo trở lên, hoặc lần đo không đều / thiếu một số
lần, không có đường phân tích nào — SAP §4 khai «mô hình hỗn hợp» hay «GEE» mà G6 không chạy được.

Hai mô hình, cùng vế phải: kết cục ~ thời điểm [+ nhóm + nhóm × thời điểm] (thời điểm là biến SỐ, xu hướng tuyến tính):

  lmm  mô hình hỗn hợp tuyến tính hệ số chặn ngẫu nhiên theo người (Laird & Ware 1982, PMID 7168798):
       Vᵢ = σ²ᵤ·J + σ²ₑ·I. REML tối ưu một chiều trên γ = σ²ᵤ/σ²ₑ bằng nghiệm của đạo hàm GIẢI TÍCH (brentq), mọi đại
       lượng tính dạng đóng theo khối từng người (Vᵢ⁻¹ = (I − wᵢJ)/σ²ₑ, wᵢ = γ/(1 + nᵢγ)) — không phụ thuộc dung sai
       của bộ tối ưu tổng quát. Var(β̂) = (X′V⁻¹X)⁻¹; bậc tự do Satterthwaite cho từng hệ số với ma trận Hessian
       QUAN SÁT của −2l_R và gradient của Var(c′β̂) theo (σ²ᵤ, σ²ₑ) tính GIẢI TÍCH; KTC 95% và p theo phân phối t.
       REML + Satterthwaite giữ sai lầm loại I gần 5% kể cả mẫu nhỏ (Luke 2017, PMID 27620283).
  gee  phương trình ước lượng tổng quát (Zeger & Liang 1986, PMID 3719049), tương quan làm việc TRAO ĐỔI ĐƯỢC, sai số
       chuẩn VỮNG (sandwich); liên tục: Gaussian–đồng nhất, nhị phân 0/1: nhị thức–logit (báo OR = exp β). Tham số tỷ
       lệ và hệ số tương quan ước lượng không trừ số tham số (statsmodels ddof_scale = 0 — cùng quy ước geepack và
       SPSS GENLIN ADJUSTCORR=NO). KTC 95% và p theo z (Wald).

Ước lượng CHÍNH: hiệu độ dốc «nhóm × thời điểm» khi có cột nhóm (0/1, hằng trong mỗi người); độ dốc «thời điểm» khi
một nhóm. Từ chối (TuChoi — không đoán) khi: giá trị không phải số; nhóm không phải 0/1 hoặc đổi giữa các lần đo của
một người; hai dòng cùng người–thời điểm; dưới hai người có ≥ 2 lần đo; ma trận thiết kế suy biến; nhị phân mà chọn
lmm (GLMM chưa có bộ máy kiểm chéo); GEE không hội tụ.

Kiểm chéo (phan_tich_thiet_ke_dac_thu, loại `do_lap`): R lme4::lmer(REML) + pbkrtest::SATmodcomp (Satterthwaite) /
geepack::geeglm(corstr = "exchangeable"); SPSS MIXED /RANDOM=INTERCEPT REML (Satterthwaite mặc định) / GENLIN /REPEATED
CORRTYPE=EXCHANGEABLE ADJUSTCORR=NO COVB=ROBUST. Đo 06/12/2026 trên dữ liệu 60 người × 4 lần đo (đủ và thiếu ~18%
lần đo): β̂, SE, σ²ᵤ, σ²ₑ, bậc tự do khớp SPSS tới 1e-11 và R tới 1e-7; GEE khớp cả hai tới 1e-12.

Ngoài phạm vi (từ chối hoặc cảnh báo, không tự chọn thay): hệ số dốc ngẫu nhiên, ma trận hiệp phương sai không cấu
trúc (MMRM), thời điểm dạng phân loại, Kenward–Roger (PMID 9333350), hiệu chỉnh Mancl–DeRouen cho GEE ít người
(PMID 11252587). Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import math
import warnings
from typing import Any, Dict, List, Optional, Sequence

MO_HINH = ("lmm", "gee")
KIEU_KET_CUC = ("lien_tuc", "nhi_phan")
#: khoá hệ số cố định (cùng tên ở Python, R, SPSS) theo thứ tự cột của ma trận thiết kế
HE_SO = ("chan", "thoi_diem", "nhom", "nhom_thoi_diem")
NHAN_HE_SO = {"chan": "Hệ số chặn (tại thời điểm 0, nhóm tham chiếu)",
              "thoi_diem": "Độ dốc theo thời điểm (nhóm tham chiếu)",
              "nhom": "Khác biệt giữa hai nhóm tại thời điểm 0",
              "nhom_thoi_diem": "Khác biệt độ dốc giữa hai nhóm (nhóm 1 − nhóm 0)"}
NHAN_HE_SO_MOT_NHOM = {"chan": "Hệ số chặn (tại thời điểm 0)", "thoi_diem": "Độ dốc theo thời điểm"}
#: Mancl & DeRouen 2001 (PMID 11252587) mô phỏng 10–40 người: kiểm định dùng sai số chuẩn vững có sai lầm loại I tới
#: 2–3 lần mức danh nghĩa ⇒ cảnh báo khi số người trong phạm vi đó
GEE_IT_NGUOI = 40
#: Ngưỡng hội tụ của statsmodels GEE — tiêu chí là chuẩn L2 của VECTƠ SCORE (không phải bước thay đổi hệ số), nên phụ
#: thuộc thang đo kết cục và số lần đo. 06/12/2026 (trọn vòng rct_do_lap, 370 người · 1.373 lần đo, huyết áp ≈ 150
#: mmHg): sàn nhiễu dấu phẩy động của score ≈ 1e-12 ⇒ ngưỡng cũ 1e-12 không bao giờ đạt («Iteration limit reached»,
#: phân tích độ nhạy GEE bị DỪNG) dù hệ số đã ổn định; 1e-10 cho hệ số tương tác trùng lượt 1e-12 tới 14 chữ số
#: (−1,2185653110167154 so với −1,2185653110167178) — vẫn chặt hơn nhiều mặc định 1e-6 của statsmodels.
GEE_CTOL = 1e-10
NGUON = {"lmm": ["Laird NM, Ware JH. Biometrics 1982;38:963-74 (PMID 7168798) — mô hình hệ số ngẫu nhiên",
                 "Luke SG. Behav Res Methods 2017;49:1494-1502 (PMID 27620283) — REML + bậc tự do Satterthwaite"],
         "gee": ["Zeger SL, Liang KY. Biometrics 1986;42:121-30 (PMID 3719049) — phương trình ước lượng tổng quát",
                 "Mancl LA, DeRouen TA. Biometrics 2001;57:126-34 (PMID 11252587) — sai số chuẩn vững khi ít người"]}
Z975 = 1.959963984540054


class TuChoi(RuntimeError):
    """Dữ liệu/đặc tả không phân tích được đúng phương pháp — dừng, không đoán."""


def _np():
    import numpy as np  # noqa: PLC0415

    return np


# ─────────────────────────────── LMM hệ số chặn ngẫu nhiên ───────────────────────────────
def _khoi(X, y, nhom_nguoi: Sequence[int]):
    """Thống kê đủ theo khối từng người (dữ liệu đã sắp theo người): XᵢᵀXᵢ, sᵢ = Xᵢᵀ1, Xᵢᵀyᵢ, Σyᵢ, yᵢᵀyᵢ, nᵢ."""
    np = _np()
    bien = np.flatnonzero(np.r_[True, np.diff(np.asarray(nhom_nguoi)) != 0, True])
    lat = [(bien[i], bien[i + 1]) for i in range(len(bien) - 1)]
    return {"XtX": np.array([X[a:b].T @ X[a:b] for a, b in lat]), "s": np.array([X[a:b].sum(0) for a, b in lat]),
            "Xty": np.array([X[a:b].T @ y[a:b] for a, b in lat]), "t": np.array([y[a:b].sum() for a, b in lat]),
            "yty": np.array([y[a:b] @ y[a:b] for a, b in lat]), "n": np.array([b - a for a, b in lat], float),
            "lat": lat, "N": len(y), "p": X.shape[1]}


def _thanh_phan(B, g: float):
    """(w, M = XᵀṼ⁻¹X, β̂, Q = r′Ṽ⁻¹r) tại γ = g, Ṽ = V/σ²ₑ."""
    np = _np()
    w = g / (1.0 + B["n"] * g)
    M = B["XtX"].sum(0) - np.einsum("i,ij,ik->jk", w, B["s"], B["s"])
    b = B["Xty"].sum(0) - (w * B["t"]) @ B["s"]
    beta = np.linalg.solve(M, b)
    return w, M, beta, float((B["yty"] - w * B["t"] ** 2).sum() - b @ beta)


def _m2lr_ho_so(B, g: float) -> float:
    """−2·log-hợp lý REML đã khử σ²ₑ (bỏ hằng số) theo γ."""
    np = _np()
    _w, M, _b, Q = _thanh_phan(B, g)
    N, p = B["N"], B["p"]
    return (N - p) * math.log(Q / (N - p)) + float(np.log1p(B["n"] * g).sum()) + float(np.linalg.slogdet(M)[1])


def _dao_ham(B, g: float) -> float:
    """d(−2l_R hồ sơ)/dγ — giải tích (định lý bao cho Q; d log|M| = tr(M⁻¹ dM))."""
    np = _np()
    w, M, beta, Q = _thanh_phan(B, g)
    N, p = B["N"], B["p"]
    dw = 1.0 / (1.0 + B["n"] * g) ** 2
    R = B["t"] - B["s"] @ beta
    dM = -np.einsum("i,ij,ik->jk", dw, B["s"], B["s"])
    return float((N - p) * (-(dw * R ** 2).sum()) / Q + (B["n"] / (1.0 + B["n"] * g)).sum()
                 + np.trace(np.linalg.solve(M, dM)))


def reml_chan_ngau_nhien(B) -> Dict[str, Any]:
    """REML: lưới γ ∈ {0} ∪ [10⁻⁶, 10⁶] (log) tìm ô chứa cực tiểu toàn cục rồi nghiệm đạo hàm trong ô đó. Cực tiểu ở
    γ = 0 với đạo hàm ≥ 0 ⇒ nghiệm BIÊN (σ²ᵤ = 0 — mô hình suy biến thành hồi quy thường)."""
    np = _np()
    from scipy import optimize  # noqa: PLC0415

    luoi = np.concatenate([[0.0], np.logspace(-6, 6, 241)])
    f = np.array([_m2lr_ho_so(B, g) for g in luoi])
    k = int(np.argmin(f))
    bien = False
    if k == 0 and _dao_ham(B, 0.0) >= 0:
        g, bien = 0.0, True
    elif k == len(luoi) - 1:
        raise TuChoi("mô hình hỗn hợp — REML không hội tụ (σ²ᵤ/σ²ₑ > 10⁶: gần như không có biến thiên trong người)")
    else:
        lo, hi = luoi[max(k - 1, 0)], luoi[k + 1]
        if not _dao_ham(B, lo) < 0 < _dao_ham(B, hi):  # hai đầu ô chưa đổi dấu ⇒ thu hẹp quanh cực tiểu trên lưới mịn
            min_ = np.linspace(lo, hi, 401)
            j = int(np.argmin([_m2lr_ho_so(B, x) for x in min_]))
            lo, hi = min_[max(j - 1, 0)], min_[min(j + 1, len(min_) - 1)]
            if not _dao_ham(B, lo) < 0 < _dao_ham(B, hi):
                raise TuChoi("mô hình hỗn hợp — không khoanh được cực tiểu REML (hàm hợp lý phẳng/đa cực trị)")
        g = optimize.brentq(lambda x: _dao_ham(B, x), lo, hi, xtol=1e-15, rtol=1e-15, maxiter=500)
    _w, M, beta, Q = _thanh_phan(B, g)
    s2e = Q / (B["N"] - B["p"])
    return {"beta": beta, "sigma2_u": g * s2e, "sigma2_e": s2e, "gamma": g, "bien": bien,
            "m2lr": _m2lr_ho_so(B, g)}


def satterthwaite(X, y, lat, beta, s2u: float, s2e: float):
    """(Φ = Var(β̂), [∂Φ/∂σ²ᵤ, ∂Φ/∂σ²ₑ] dưới dạng Φ·Dₖ·Φ, A = Var(θ̂) = 2·H⁻¹, gradient −2l_R) — mọi đạo hàm giải tích
    theo θ = (σ²ᵤ, σ²ₑ), V = σ²ᵤ·ZZ′ + σ²ₑ·I, P = V⁻¹ − V⁻¹XΦX′V⁻¹ (H = Hessian QUAN SÁT:
    ∂²(−2l_R)/∂θₖ∂θₗ = −tr(PVₖPVₗ) + 2·y′PVₖPVₗPy)."""
    np = _np()
    p = X.shape[1]
    Phi_inv = np.zeros((p, p))
    D = [np.zeros((p, p)), np.zeros((p, p))]
    C = [[np.zeros((p, p)) for _ in range(2)] for _ in range(2)]
    T1, quad2 = np.zeros((2, 2)), np.zeros((2, 2))
    trW, quad1 = np.zeros(2), np.zeros(2)
    a = [np.zeros(p), np.zeros(p)]
    for lo, hi in lat:
        Xi, yi = X[lo:hi], y[lo:hi]
        n = hi - lo
        J, Id = np.ones((n, n)), np.eye(n)
        W = (Id - (s2u / (s2e + n * s2u)) * J) / s2e  # (σ²ₑI + σ²ᵤJ)⁻¹
        Vk = (J, Id)
        A = W @ Xi
        u = W @ (yi - Xi @ beta)
        Phi_inv += Xi.T @ A
        for k in range(2):
            D[k] += A.T @ Vk[k] @ A
            trW[k] += float(np.trace(W @ Vk[k]))
            quad1[k] += float(u @ Vk[k] @ u)
            a[k] += A.T @ Vk[k] @ u
            for m in range(2):
                T1[k, m] += float(np.trace(W @ Vk[k] @ W @ Vk[m]))
                C[k][m] += A.T @ Vk[m] @ W @ Vk[k] @ A
                quad2[k, m] += float(u @ Vk[k] @ W @ Vk[m] @ u)
    Phi = np.linalg.inv(Phi_inv)
    grad = np.array([trW[k] - np.trace(Phi @ D[k]) - quad1[k] for k in range(2)])
    H = np.array([[-(T1[k, m] - 2 * np.trace(Phi @ C[k][m]) + np.trace(Phi @ D[k] @ Phi @ D[m]))
                   + 2 * (quad2[k, m] - a[k] @ Phi @ a[m]) for m in range(2)] for k in range(2)])
    return Phi, D, H, grad


# ─────────────────────────────── dữ liệu ───────────────────────────────
def _so(v: Any, ten: str, i: int) -> float:
    try:
        x = float(v)
    except (TypeError, ValueError) as e:
        raise TuChoi(f"đo lặp — dòng {i}: «{ten}» phải là số ({e})") from e
    if not math.isfinite(x):
        raise TuChoi(f"đo lặp — dòng {i}: «{ten}» không hữu hạn")
    return x


def _ma(v: Any) -> str:
    """Mã người dạng chuỗi ổn định (1.0 và «1» là cùng một người)."""
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    return str(v).strip()


def chuan_bi(hang: List[Dict[str, Any]], outcome: str, ma_nguoi: str, thoi_diem: str, nhom: Optional[str],
             nhi_phan: bool) -> Dict[str, Any]:
    """Dòng hợp lệ, sắp theo (người, thời điểm) + ma trận thiết kế [1, t, g, g·t] (bỏ hai cột nhóm khi một nhóm)."""
    np = _np()
    dong, nhom_cua = [], {}
    for i, r in enumerate(hang, 1):
        m = _ma(r[ma_nguoi])
        if not m:
            raise TuChoi(f"đo lặp — dòng {i}: «{ma_nguoi}» (mã người) trống")
        t, y = _so(r[thoi_diem], thoi_diem, i), _so(r[outcome], outcome, i)
        if nhi_phan and y not in (0.0, 1.0):
            raise TuChoi(f"đo lặp nhị phân — «{outcome}» phải là 0 hoặc 1; dòng {i} = {y:g}")
        g = 0.0
        if nhom:
            g = _so(r[nhom], nhom, i)
            if g not in (0.0, 1.0):
                raise TuChoi(f"đo lặp — «{nhom}» phải là 0 hoặc 1; dòng {i} = {g:g}")
            if nhom_cua.setdefault(m, g) != g:
                raise TuChoi(f"đo lặp — người «{m}» có «{nhom}» khác nhau giữa các lần đo: nhóm là đặc điểm của NGƯỜI "
                             "(hằng theo thời gian)")
        dong.append((m, t, g, y))
    dong.sort(key=lambda d: (d[0], d[1]))
    trung = sorted({(a[0], a[1]) for a, b in zip(dong, dong[1:]) if (a[0], a[1]) == (b[0], b[1])})
    if trung:
        raise TuChoi("đo lặp — nhiều dòng cùng người và cùng thời điểm (" + ", ".join(
            f"{m} @ {t:g}" for m, t in trung[:5]) + "): mỗi người một giá trị mỗi thời điểm")
    ma_ds = [d[0] for d in dong]
    nguoi = list(dict.fromkeys(ma_ds))
    chi_so = {m: k for k, m in enumerate(nguoi)}
    so_lan = np.bincount([chi_so[m] for m in ma_ds])
    if int((so_lan >= 2).sum()) < 2:
        raise TuChoi(f"đo lặp — chỉ {int((so_lan >= 2).sum())} người có ≥ 2 lần đo (cần ≥ 2 để tách biến thiên trong "
                     "và giữa người)")
    t = np.array([d[1] for d in dong])
    g = np.array([d[2] for d in dong])
    cot = [np.ones(len(dong)), t] + ([g, g * t] if nhom else [])
    X = np.column_stack(cot)
    if np.linalg.matrix_rank(X) < X.shape[1]:
        raise TuChoi("đo lặp — ma trận thiết kế suy biến (thời điểm chỉ một giá trị, hoặc một nhóm không có ai / mọi "
                     "người một nhóm đo cùng một thời điểm)")
    if len(dong) <= X.shape[1]:
        raise TuChoi(f"đo lặp — {len(dong)} lần đo không đủ cho {X.shape[1]} hệ số")
    nhom_nguoi = np.array([chi_so[m] for m in ma_ds])
    return {"X": X, "y": np.array([d[3] for d in dong]), "nhom_nguoi": nhom_nguoi, "ma": ma_ds, "t": t, "g": g,
            "so_lan": so_lan, "n_nguoi": len(nguoi),
            "n_nguoi_nhom": ({"0": sum(1 for m in nguoi if nhom_cua[m] == 0.0),
                              "1": sum(1 for m in nguoi if nhom_cua[m] == 1.0)} if nhom else None),
            "he_so": list(HE_SO[:X.shape[1]])}


# ─────────────────────────────── kiểm xu hướng tuyến tính ───────────────────────────────
def kiem_phi_tuyen(d: Dict[str, Any], mo_hinh: str, nhi_phan: bool) -> Dict[str, Any]:
    """Giả định CHÍNH của mô hình độ dốc: kết cục thay đổi TUYẾN TÍNH theo thời điểm. Khớp lại CÙNG mô hình có thêm t²
    (và nhóm × t² khi có nhóm), kiểm định Wald đồng thời các hệ số thêm (lmm: Var(β̂) REML dựa mô hình; gee: sai số chuẩn
    vững). Dưới 3 thời điểm khác nhau ⇒ không áp dụng (hai điểm luôn nằm trên một đường thẳng)."""
    np = _np()
    from scipy import stats  # noqa: PLC0415

    t, g, X = d["t"], d["g"], d["X"]
    so_moc = len(np.unique(t))
    if so_moc < 3:
        return {"ly_do": f"chỉ {so_moc} thời điểm khác nhau — xu hướng tuyến tính khớp đúng, không kiểm được"}
    them = [t * t] + ([g * t * t] if X.shape[1] == 4 else [])
    Xa = np.column_stack([X, *them])
    if np.linalg.matrix_rank(Xa) < Xa.shape[1]:
        return {"ly_do": "ma trận thiết kế có t² suy biến (mỗi nhóm không đủ ba thời điểm) — không kiểm được"}
    k = len(them)
    if mo_hinh == "lmm":
        B = _khoi(Xa, d["y"], d["nhom_nguoi"])
        kq = reml_chan_ngau_nhien(B)
        b = kq["beta"][-k:]
        V = (kq["sigma2_e"] * np.linalg.inv(_thanh_phan(B, kq["gamma"])[1]))[-k:, -k:]
    else:
        import statsmodels.api as sm  # noqa: PLC0415

        fam = sm.families.Binomial() if nhi_phan else sm.families.Gaussian()
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            res = sm.GEE(d["y"], Xa, groups=d["nhom_nguoi"], family=fam,
                         cov_struct=sm.cov_struct.Exchangeable()).fit(ddof_scale=0, ctol=GEE_CTOL, maxiter=200)
        b = np.asarray(res.params)[-k:]
        V = np.asarray(res.cov_robust)[-k:, -k:]
    try:
        chi2 = float(b @ np.linalg.solve(V, b))
    except np.linalg.LinAlgError:
        return {"ly_do": "ma trận hiệp phương sai của hệ số t² suy biến — không kiểm được"}
    return {"thong_ke": chi2, "df": k, "p": float(stats.chi2.sf(chi2, k)),
            "phep": "Wald đồng thời hệ số t²" + (" và nhóm × t²" if k == 2 else "") + " (mô hình mở rộng)"}


# ─────────────────────────────── phân tích ───────────────────────────────
def _bang_he_so(ten: Sequence[str], uoc, se, df: Optional[Sequence[Optional[float]]], logit: bool) -> Dict[str, Any]:
    from scipy import stats  # noqa: PLC0415

    ra = {}
    for k, nm in enumerate(ten):
        b, s = float(uoc[k]), float(se[k])
        d = None if df is None else df[k]
        q = float(stats.t.ppf(0.975, d)) if d is not None else Z975
        st = b / s
        p = float(2 * (stats.t.sf(abs(st), d) if d is not None else stats.norm.sf(abs(st))))
        x = {"uoc": b, "se": s, "thong_ke": st, "p": p, "ci_95": [b - q * s, b + q * s], "df": d}
        if logit:
            x |= {"or": math.exp(b), "or_ci_95": [math.exp(b - q * s), math.exp(b + q * s)]}
        ra[nm] = x
    return ra


def phan_tich(hang: List[Dict[str, Any]], outcome: str, ma_nguoi: str, thoi_diem: str, nhom: Optional[str] = None,
              mo_hinh: Optional[str] = None, kieu_ket_cuc: Optional[str] = None) -> Dict[str, Any]:
    """Phân tích đo lặp (xem docstring mô-đun). Trả kết quả đầy đủ cho tóm tắt G6 + bảng kết quả."""
    np = _np()
    mh, kieu = mo_hinh or "lmm", kieu_ket_cuc or "lien_tuc"
    if mh not in MO_HINH:
        raise TuChoi(f"đo lặp — mo_hinh_do_lap phải thuộc {list(MO_HINH)}")
    if kieu not in KIEU_KET_CUC:
        raise TuChoi(f"đo lặp — kieu_ket_cuc phải thuộc {list(KIEU_KET_CUC)}")
    if mh == "lmm" and kieu == "nhi_phan":
        raise TuChoi("đo lặp — kết cục nhị phân với mô hình hỗn hợp (GLMM) chưa có bộ máy kiểm chéo R/SPSS: SAP khai "
                     "GEE "
                     "nhị thức–logit (mo_hinh_do_lap = gee) hoặc thống kê viên chạy GLMM ngoài hệ")
    d = chuan_bi(hang, outcome, ma_nguoi, thoi_diem, nhom, kieu == "nhi_phan")
    X, y, ten = d["X"], d["y"], d["he_so"]
    so_lan = d["so_lan"]
    ra: Dict[str, Any] = {
        "mo_hinh": mh, "kieu_ket_cuc": kieu, "cot": {"outcome": outcome, "ma_nguoi": ma_nguoi, "thoi_diem": thoi_diem,
                                                     "nhom": nhom},
        "n_nguoi": d["n_nguoi"], "n_quan_sat": int(len(y)), "n_nguoi_nhom": d["n_nguoi_nhom"],
        "so_lan_do": {"it_nhat": int(so_lan.min()), "trung_vi": float(np.median(so_lan)),
                      "nhieu_nhat": int(so_lan.max()),
                      "so_nguoi_mot_lan": int((so_lan == 1).sum())},
        "thoi_diem_khoang": [float(d["t"].min()), float(d["t"].max())],
        "uoc_luong_chinh": "nhom_thoi_diem" if nhom else "thoi_diem", "nguon": list(NGUON[mh]), "canh_bao": []}
    if mh == "lmm":
        B = _khoi(X, y, d["nhom_nguoi"])
        kq = reml_chan_ngau_nhien(B)
        beta, s2u, s2e = kq["beta"], kq["sigma2_u"], kq["sigma2_e"]
        if kq["bien"]:
            Phi = s2e * np.linalg.inv(_thanh_phan(B, 0.0)[1])
            dfs = [float(len(y) - X.shape[1])] * X.shape[1]
            ra["canh_bao"].append("phương sai giữa người ước lượng = 0 (nghiệm biên REML) — mô hình suy biến thành hồi "
                                  f"quy thường; bậc tự do = số lần đo − số hệ số = {len(y) - X.shape[1]}")
            se_tp = None
        else:
            Phi, D, H, _grad = satterthwaite(X, y, B["lat"], beta, s2u, s2e)
            A = 2.0 * np.linalg.inv(H)
            dfs = []
            for k in range(X.shape[1]):
                c = np.zeros(X.shape[1])
                c[k] = 1.0
                v = float(c @ Phi @ c)
                gg = np.array([float(c @ Phi @ D[m] @ Phi @ c) for m in range(2)])
                dfs.append(2.0 * v * v / float(gg @ A @ gg))
            se_tp = [math.sqrt(A[0, 0]), math.sqrt(A[1, 1])] if A[0, 0] > 0 and A[1, 1] > 0 else None
        ra |= {"he_so": _bang_he_so(ten, beta, np.sqrt(np.diag(Phi)), dfs, False),
               "sigma2_u": s2u, "sigma2_e": s2e, "icc": s2u / (s2u + s2e),
               "se_sigma2": ({"u": se_tp[0], "e": se_tp[1]} if se_tp else None), "nghiem_bien": kq["bien"],
               "reml_m2lr": kq["m2lr"], "phi_tuyen": kiem_phi_tuyen(d, "lmm", False),
               "phuong_phap": ("mô hình hỗn hợp tuyến tính, hệ số chặn ngẫu nhiên theo người; REML; KTC 95% và p theo "
                               "t với bậc tự do Satterthwaite")}
        return ra
    import statsmodels.api as sm  # noqa: PLC0415

    fam = sm.families.Binomial() if kieu == "nhi_phan" else sm.families.Gaussian()
    mod = sm.GEE(y, X, groups=d["nhom_nguoi"], family=fam, cov_struct=sm.cov_struct.Exchangeable())
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter("always")
        res = mod.fit(ddof_scale=0, ctol=GEE_CTOL, maxiter=200)
    loi = [str(x.message) for x in w if "converge" in str(x.message).lower() or "singular" in str(x.message).lower()]
    if loi:
        raise TuChoi(f"đo lặp — GEE không hội tụ: {loi[0][:160]}")
    se = np.sqrt(np.diag(np.asarray(res.cov_robust)))
    if not np.all(np.isfinite(se)) or not np.all(np.isfinite(res.params)):
        raise TuChoi("đo lặp — GEE cho hệ số/sai số chuẩn không hữu hạn (tách hoàn toàn hoặc suy biến)")
    alpha = float(np.asarray(res.cov_struct.dep_params))
    if d["n_nguoi"] <= GEE_IT_NGUOI:
        ra["canh_bao"].append(f"chỉ {d['n_nguoi']} người (≤ {GEE_IT_NGUOI}): sai số chuẩn vững có thể thiên thấp — "
                              "kiểm "
                              "định có thể có sai lầm loại I 2–3 lần mức danh nghĩa (Mancl & DeRouen 2001, PMID "
                              "11252587); hiệu chỉnh nhỏ mẫu chưa có bộ máy — đọc p thận trọng")
    ra |= {"he_so": _bang_he_so(ten, res.params, se, None, kieu == "nhi_phan"), "alpha": alpha,
           "scale": float(res.scale) if kieu == "lien_tuc" else None,
           "phi_tuyen": kiem_phi_tuyen(d, "gee", kieu == "nhi_phan"),
           "phuong_phap": (("GEE nhị thức–logit" if kieu == "nhi_phan" else "GEE Gaussian–đồng nhất")
                           + ", tương quan làm việc trao đổi được theo người, sai số chuẩn vững (sandwich); KTC 95% "
                             "và p theo z (Wald)")}
    return ra
