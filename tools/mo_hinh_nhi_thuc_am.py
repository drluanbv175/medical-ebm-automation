#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""mo_hinh_nhi_thuc_am.py — hồi quy NHỊ THỨC ÂM cho kết cục ĐẾM (số đợt cấp, số lần nhập viện, số lần hạ đường huyết).

Vì sao (06/12/2026, phần B M4 của phương án (b) đánh giá cổng G6 — bác sĩ duyệt 05/12/2026): kết cục đếm ở người bệnh
mạn ngoại trú gần như luôn QUÁ PHÂN TÁN (phương sai > trung bình — người hay đợt cấp thì đợt cấp nhiều lần). G6 chỉ có
Poisson vững cho kết cục 0/1 (tỷ số tỷ lệ hiện mắc): SAP §4 khai nhị thức âm cho số đợt cấp thì G6 không có đường chạy.
Hồi quy Poisson thường trên dữ liệu quá phân tán cho KTC hẹp giả (Gardner, Mulvey & Shaw 1995, PMID 7501743); nhị thức
âm là phương pháp chuẩn cho tỷ suất đợt cấp (Keene và cs. 2007, PMID 17230434; Keene và cs. 2008, PMID 18591336).

Dữ liệu: MỘT dòng mỗi người — số biến cố (nguyên ≥ 0), nhóm 0/1, tuỳ chọn hiệp biến SỐ và thời gian phơi nhiễm/theo dõi
(> 0; vào mô hình qua offset log(thời gian) ⇒ so sánh TỶ SUẤT biến cố trên đơn vị thời gian).

Mô hình NB2 (phương sai μ + μ²/θ), liên kết log: log μᵢ = log Tᵢ + β₀ + β₁·nhómᵢ + Σβⱼ·xᵢⱼ — CÙNG thuật toán với
R MASS::glm.nb: β bằng IRLS khi θ cố định, θ bằng hợp lý cực đại (Newton, như MASS::theta.ml), luân phiên tới hội tụ.
Ước lượng chính = tỷ số tỷ suất (IRR) của nhóm = exp(β₁), KTC 95% Wald trên thang log; sai số chuẩn = nghịch đảo thông
tin Fisher của β tại θ̂ (= summary(glm.nb) — β và θ trực giao). Báo kèm: θ (và α = 1/θ — tham số quá phân tán), tỷ suất
thô từng nhóm (tổng biến cố / tổng thời gian), kiểm định tỷ số hợp lý nhị thức âm vs Poisson (α = 0 nằm trên biên ⇒
p = ½·P(χ²₁ > LR)), số người có 0 biến cố quan sát vs kỳ vọng theo mô hình.

Kiểm giả định (G6-AUTO-15): quá phân tán (thông tin — nhị thức âm vẫn đúng khi α nhỏ vì chứa Poisson); số 0 dư (thông
tin — mô hình zero-inflated/hurdle ngoài phạm vi, SAP định trước nếu cần).

Từ chối (TuChoi — không đoán): giá trị không phải số; số biến cố âm hoặc không nguyên; nhóm không phải 0/1 hoặc chỉ một
nhóm; thời gian phơi nhiễm ≤ 0; vai trùng (kết cục/nhóm/thời gian/hiệp biến); ma trận thiết kế suy biến; một nhóm
không có biến cố nào (IRR tiến tới 0/∞); không quá phân tán đủ để ước lượng θ (θ̂ → ∞ — mô hình thoái hoá về Poisson:
SAP định trước phương án, bộ máy không tự đổi sang Poisson); không hội tụ.

Kiểm chéo (phan_tich_thiet_ke_dac_thu, loại `nhi_thuc_am`): R MASS::glm.nb (+ glm Poisson cho kiểm định tỷ số hợp lý);
SPSS GENLIN DISTRIBUTION=NEGBIN(MLE) LINK=LOG (hệ số, α, sai số chuẩn). Hai phần mềm báo sai số chuẩn KHÁC công thức —
không phải sai: glm.nb = thông tin Fisher của β khi θ cố định; SPSS GENLIN METHOD=NEWTON = nghịch đảo thông tin QUAN SÁT
đồng thời của (β, α) (đo 06/12/2026: khớp tới 1e-12; lệch glm.nb 1e-5 → 3%).
Python tính CẢ HAI (`se` báo cáo = glm.nb; `se_qs` chỉ để đối chiếu SPSS) — mỗi phần mềm được kiểm đúng công thức của
nó, không nới dung sai.

Ngoài phạm vi (từ chối hoặc ghi rõ, không tự chọn thay): zero-inflated / hurdle; NB1 (phương sai tuyến tính); Poisson
có sai số chuẩn vững hay quasi-Poisson cho kết cục đếm; đếm lặp theo thời gian (mô hình biến cố tái diễn Andersen–Gill,
NB hỗn hợp); > 2 nhóm.
Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import math
from typing import Any, Dict, List, Optional, Sequence

Z975 = 1.959963984540054
#: θ̂ vượt ngưỡng này ⇒ coi như không quá phân tán (α̂ < 1e-6): θ không xác định, mô hình thoái hoá về Poisson
THETA_TRAN = 1e6
#: hệ số phân kỳ (|β| lớn) ⇒ tách hoàn toàn (một nhóm/một mức hiệp biến không có biến cố)
BETA_PHAN_KY = 30.0
NGUON = [
    "Gardner W, Mulvey EP, Shaw EC. Psychol Bull 1995;118:392-404 (PMID 7501743, doi:10.1037/0033-2909.118.3.392) — "
    "Poisson, Poisson quá phân tán và nhị thức âm cho kết cục đếm/tỷ suất",
    "Keene ON và cs. Pharm Stat 2007;6:89-97 (PMID 17230434, doi:10.1002/pst.250) — nhị thức âm cho tỷ suất đợt cấp, "
    "offset thời gian theo dõi",
    "Keene ON và cs. Eur Respir J 2008;32:17-24 (PMID 18591336, doi:10.1183/09031936.00161507) — nhị thức âm là "
    "phương pháp được chọn cho tỷ suất đợt cấp COPD",
]


class TuChoi(RuntimeError):
    """Dữ liệu/đặc tả không phân tích được đúng phương pháp — dừng, không đoán."""


def _vn(x: float, n: int = 3) -> str:
    """Số thập phân dấu phẩy (văn bản tiếng Việt của cảnh báo)."""
    return f"{x:.{n}f}".replace(".", ",")


def _np():
    import numpy as np  # noqa: PLC0415

    return np


# ─────────────────────────────── dữ liệu ───────────────────────────────
def _so(v: Any, ten: str, i: int) -> float:
    try:
        x = float(v)
    except (TypeError, ValueError) as e:
        raise TuChoi(f"nhị thức âm — dòng {i}: «{ten}» phải là số ({e})") from e
    if not math.isfinite(x):
        raise TuChoi(f"nhị thức âm — dòng {i}: «{ten}» không hữu hạn")
    return x


def chuan_bi(hang: List[Dict[str, Any]], outcome: str, nhom: str, hiep_bien: Optional[Sequence[str]] = None,
             thoi_gian: Optional[str] = None) -> Dict[str, Any]:
    """Mảng số biến cố y, nhóm t, ma trận hiệp biến Z, offset log T + kiểm hợp lệ."""
    np = _np()
    hb = list(hiep_bien or [])
    vai = [(outcome, "kết cục"), (nhom, "nhóm")] + ([(thoi_gian, "thời gian phơi nhiễm")] if thoi_gian else [])
    ten_vai = [v for v, _ in vai]
    if len(set(ten_vai)) != len(ten_vai):
        raise TuChoi("nhị thức âm — một cột giữ hai vai (kết cục/nhóm/thời gian phơi nhiễm)")
    for ten, nhan in vai:
        if ten in hb:
            raise TuChoi(f"nhị thức âm — «{ten}» vừa là {nhan} vừa là hiệp biến")
    if len(set(hb)) != len(hb):
        raise TuChoi("nhị thức âm — hiệp biến khai trùng")
    y, t, Z, T = [], [], [], []
    for i, r in enumerate(hang, 1):
        yi = _so(r[outcome], outcome, i)
        if yi < 0 or yi != math.floor(yi):
            raise TuChoi(f"nhị thức âm — «{outcome}» phải là số đếm nguyên ≥ 0; dòng {i} = {yi:g}")
        g = _so(r[nhom], nhom, i)
        if g not in (0.0, 1.0):
            raise TuChoi(f"nhị thức âm — «{nhom}» phải là 0 hoặc 1; dòng {i} = {g:g}")
        ti = 1.0
        if thoi_gian:
            ti = _so(r[thoi_gian], thoi_gian, i)
            if ti <= 0:
                raise TuChoi(f"nhị thức âm — thời gian phơi nhiễm «{thoi_gian}» phải > 0; dòng {i} = {ti:g}")
        y.append(yi)
        t.append(g)
        T.append(ti)
        Z.append([_so(r[c], c, i) for c in hb])
    if not t:
        raise TuChoi("nhị thức âm — không có dòng dữ liệu")
    y, t, T = np.array(y), np.array(t), np.array(T)
    Z = np.array(Z, float).reshape(len(t), len(hb))
    n_nhom = {"0": int((t == 0).sum()), "1": int((t == 1).sum())}
    if min(n_nhom.values()) == 0:
        raise TuChoi(f"nhị thức âm — «{nhom}» chỉ có một nhóm ({n_nhom})")
    for g in ("0", "1"):
        if y[t == float(g)].sum() == 0:
            raise TuChoi(f"nhị thức âm — nhóm {g} không có biến cố nào: tỷ số tỷ suất tiến tới 0 hoặc vô cùng, không "
                         "ước lượng được")
    X = np.column_stack([np.ones(len(t)), t, Z])
    if np.linalg.matrix_rank(X) < X.shape[1]:
        raise TuChoi("nhị thức âm — ma trận thiết kế suy biến (hiệp biến hằng, trùng nhóm hoặc tổ hợp tuyến tính của "
                     "nhau)")
    return {"y": y, "t": t, "Z": Z, "T": T, "X": X, "off": np.log(T), "hiep_bien": hb, "n_nhom": n_nhom}


# ─────────────────────────────── mô hình ───────────────────────────────
def irls(X, y, off, theta: Optional[float], b0=None):
    """IRLS log-liên kết với θ cố định (θ = None ⇒ Poisson). Trả β̂ và thông tin Fisher XᵀWX."""
    np = _np()
    b = np.zeros(X.shape[1]) if b0 is None else np.array(b0, float)
    if b0 is None:
        b[0] = math.log(float(y.sum() / np.exp(off).sum()))
    for _ in range(200):
        eta = X @ b + off
        if np.max(np.abs(eta)) > 700:
            raise TuChoi("nhị thức âm — mô hình phân kỳ (exp tràn số)")
        mu = np.exp(eta)
        w = mu if theta is None else mu / (1.0 + mu / theta)
        z = eta - off + (y - mu) / mu
        info = (X * w[:, None]).T @ X
        bn = np.linalg.solve(info, X.T @ (w * z))
        buoc = float(np.max(np.abs(bn - b)))
        b = bn
        if not np.all(np.isfinite(b)) or np.max(np.abs(b)) > BETA_PHAN_KY:
            raise TuChoi("nhị thức âm — hệ số phân kỳ: tách hoàn toàn (một nhóm hoặc một mức hiệp biến không có biến "
                         "cố)")
        if buoc < 1e-12:
            break
    else:
        raise TuChoi("nhị thức âm — IRLS không hội tụ sau 200 vòng")
    mu = np.exp(X @ b + off)
    w = mu if theta is None else mu / (1.0 + mu / theta)
    return b, (X * w[:, None]).T @ X, mu


def _ll_nb(y, mu, th: float) -> float:
    from scipy.special import gammaln  # noqa: PLC0415

    np = _np()
    return float(np.sum(gammaln(y + th) - gammaln(th) - gammaln(y + 1) + th * np.log(th / (th + mu))
                        + y * np.log(mu / (th + mu))))


def _ll_poisson(y, mu) -> float:
    from scipy.special import gammaln  # noqa: PLC0415

    np = _np()
    return float(np.sum(y * np.log(mu) - mu - gammaln(y + 1)))


def theta_ml(y, mu, th0: float):
    """θ̂ hợp lý cực đại khi μ cố định (Newton trên điểm số — như MASS::theta.ml). Trả (θ̂, thông tin quan sát)."""
    from scipy.special import digamma, polygamma  # noqa: PLC0415

    np = _np()
    th = float(th0)
    for _ in range(200):
        th = abs(th)
        s = float(np.sum(digamma(y + th) - digamma(th) + math.log(th) + 1 - np.log(th + mu) - (y + th) / (th + mu)))
        i = float(np.sum(-polygamma(1, y + th) + polygamma(1, th) - 1 / th + 2 / (th + mu)
                         - (y + th) / (th + mu) ** 2))
        if not math.isfinite(i) or i <= 0:
            raise TuChoi("nhị thức âm — không ước lượng được θ (thông tin không dương): dữ liệu không quá phân tán, "
                         "mô hình thoái hoá về Poisson")
        d = s / i
        th = th + d
        if not math.isfinite(th) or th > THETA_TRAN:
            raise TuChoi(f"nhị thức âm — θ̂ → ∞ (α̂ < {1 / THETA_TRAN:g}): dữ liệu không quá phân tán, mô hình thoái "
                         "hoá về Poisson — SAP định trước phương án, bộ máy không tự đổi mô hình")
        if abs(d) < 1e-12 * max(1.0, th):
            break
    else:
        raise TuChoi(f"nhị thức âm — ước lượng θ không hội tụ sau 200 vòng Newton (θ = {th:.3g})"
                     + (" — θ lớn dần: dữ liệu gần như không quá phân tán, mô hình thoái hoá về Poisson; SAP định "
                        "trước phương án, bộ máy không tự đổi mô hình" if th > 100 else ""))
    i = float(np.sum(-polygamma(1, y + th) + polygamma(1, th) - 1 / th + 2 / (th + mu) - (y + th) / (th + mu) ** 2))
    return th, i


def khop(y, X, off) -> Dict[str, Any]:
    """Luân phiên θ (ML) ↔ β (IRLS) như MASS::glm.nb, khởi đầu từ Poisson + θ mô-men."""
    np = _np()
    b, _info, mu = irls(X, y, off, None)
    th = len(y) / float(np.sum((y / mu - 1) ** 2))
    for _ in range(200):
        th_cu, b_cu = th, b
        th, _i = theta_ml(y, mu, th)
        b, info, mu = irls(X, y, off, th, b)
        if abs(th - th_cu) < 1e-10 * max(1.0, th) and float(np.max(np.abs(b - b_cu))) < 1e-12:
            break
    else:
        raise TuChoi("nhị thức âm — luân phiên θ ↔ β không hội tụ")
    th, i_th = theta_ml(y, mu, th)
    b, info, mu = irls(X, y, off, th, b)
    return {"beta": b, "var": np.linalg.inv(info), "theta": th, "theta_se": 1 / math.sqrt(i_th), "mu": mu}


def se_quan_sat_dong_thoi(y, X, mu, th: float):
    """Sai số chuẩn của β theo nghịch đảo thông tin QUAN SÁT đồng thời của (β, α), α = 1/θ — công thức SPSS GENLIN
    NEGBIN(MLE) METHOD=NEWTON (chỉ để đối chiếu SPSS; sai số chuẩn báo cáo là glm.nb).

    Với ηᵢ = log μᵢ: −∂²ℓ/∂η² = μ(1+αy)/(1+αμ)²; −∂²ℓ/∂η∂α = (y−μ)μ/(1+αμ)²; −∂²ℓ/∂α² = Σⱼ<y j²/(1+αj)²
    + (2/α³)log(1+αμ) − (2/α²)μ/(1+αμ) − (y+1/α)μ²/(1+αμ)², trong đó Σⱼ<y j²/(1+αj)² = (y − 2S₁ + S₂)/α² với
    S₁ = θ(ψ(y+θ) − ψ(θ)), S₂ = θ²(ψ′(θ) − ψ′(y+θ)). Kịch bản R kiểm chéo cộng tổng theo j trực tiếp (độc lập)."""
    from scipy.special import digamma, polygamma  # noqa: PLC0415

    np = _np()
    a = 1.0 / th
    u = 1 + a * mu
    i_bb = X.T @ ((mu * (1 + a * y) / u ** 2)[:, None] * X)
    i_ba = X.T @ ((y - mu) * mu / u ** 2)
    s1 = th * (digamma(y + th) - digamma(th))
    s2 = th ** 2 * (polygamma(1, th) - polygamma(1, y + th))
    i_aa = float(np.sum((y - 2 * s1 + s2) / a ** 2 + 2 / a ** 3 * np.log(u) - 2 / a ** 2 * mu / u
                        - (y + 1 / a) * mu ** 2 / u ** 2))
    k = X.shape[1]
    j = np.zeros((k + 1, k + 1))
    j[:k, :k], j[:k, k], j[k, :k], j[k, k] = i_bb, i_ba, i_ba, i_aa
    v = np.diag(np.linalg.inv(j))[:k]
    if not np.all(np.isfinite(v)) or np.any(v <= 0):
        return None  # thông tin quan sát không xác định dương — SPSS cũng không có SE hợp lệ; không đối chiếu được
    return np.sqrt(v)


# ─────────────────────────────── phân tích ───────────────────────────────
def phan_tich(hang: List[Dict[str, Any]], outcome: str, nhom: str, hiep_bien: Optional[Sequence[str]] = None,
              thoi_gian: Optional[str] = None) -> Dict[str, Any]:
    """Hồi quy nhị thức âm (xem docstring mô-đun). Trả kết quả đầy đủ cho tóm tắt G6 + bảng kết quả."""
    from scipy import stats  # noqa: PLC0415

    np = _np()
    d = chuan_bi(hang, outcome, nhom, hiep_bien, thoi_gian)
    y, t, X, off, hb = d["y"], d["t"], d["X"], d["off"], d["hiep_bien"]
    m = khop(y, X, off)
    canh_bao: List[str] = []
    he_so: Dict[str, Dict[str, Any]] = {}
    for k, ten in enumerate(["hang_so", "nhom", *hb]):
        b, s = float(m["beta"][k]), float(math.sqrt(m["var"][k, k]))
        z = b / s
        he_so[ten] = {"uoc": b, "se": s, "z": z, "p": float(2 * stats.norm.sf(abs(z))),
                      "ci_95": [b - Z975 * s, b + Z975 * s]}
    hn = he_so["nhom"]
    irr = {"uoc": math.exp(hn["uoc"]), "ci_95": [math.exp(hn["ci_95"][0]), math.exp(hn["ci_95"][1])], "p": hn["p"],
           "log_uoc": hn["uoc"], "log_se": hn["se"]}
    th = m["theta"]
    se_qs = se_quan_sat_dong_thoi(y, X, m["mu"], th)
    # kiểm định tỷ số hợp lý nhị thức âm vs Poisson (α = 0 trên biên — trộn ½χ²₀ + ½χ²₁)
    _bp, _ip, mu_p = irls(X, y, off, None)
    ll_nb, ll_p = _ll_nb(y, m["mu"], th), _ll_poisson(y, mu_p)
    lr = max(0.0, 2 * (ll_nb - ll_p))
    p_lr = float(0.5 * stats.chi2.sf(lr, 1))
    if p_lr >= 0.05:
        canh_bao.append(f"kiểm định nhị thức âm so với Poisson không có ý nghĩa (LR = {_vn(lr, 2)}; p = {_vn(p_lr)}) — "
                        "quá phân tán nhỏ; nhị thức âm vẫn đúng (chứa Poisson), ước lượng gần Poisson")
    tho = {}
    for g in ("0", "1"):
        bc, tg = float(y[t == float(g)].sum()), float(d["T"][t == float(g)].sum())
        tho[g] = {"bien_co": int(bc), "thoi_gian": tg, "ty_suat": bc / tg}
    ky_vong_0 = float(np.sum((th / (th + m["mu"])) ** th))
    quan_sat_0 = int((y == 0).sum())
    epv = float(y.sum()) / X.shape[1]
    if epv < 10:
        canh_bao.append(f"số biến cố mỗi hệ số {_vn(epv, 1)} < 10 — ước lượng có thể thiếu ổn định (Peduzzi và cs. "
                        "1995, PMID 8543964)")
    return {
        "cot": {"outcome": outcome, "nhom": nhom, "covariates": hb, "thoi_gian_phoi_nhiem": thoi_gian},
        "n": int(len(y)), "n_nhom": d["n_nhom"], "co_offset": bool(thoi_gian),
        "he_so": he_so, "irr": irr, "uoc_luong_chinh": "irr",
        "theta": {"uoc": th, "se": m["theta_se"]}, "alpha": 1 / th,
        "se_quan_sat_dong_thoi": (None if se_qs is None else
                                  {ten: float(se_qs[k]) for k, ten in enumerate(["hang_so", "nhom", *hb])}),
        "ty_suat_tho": tho,
        "qua_phan_tan": {"lr": lr, "p": p_lr, "ll_nb": ll_nb, "ll_poisson": ll_p},
        "so_0": {"quan_sat": quan_sat_0, "ky_vong": ky_vong_0},
        "epv": epv,
        "nguon": list(NGUON), "canh_bao": canh_bao,
        "phuong_phap": ("hồi quy nhị thức âm NB2 liên kết log" + (" với offset log(thời gian phơi nhiễm)" if thoi_gian
                                                              else "")
                        + "; θ hợp lý cực đại, β IRLS (= MASS::glm.nb); tỷ số tỷ suất của nhóm, KTC 95% Wald thang "
                          "log; kiểm định tỷ số hợp lý so với Poisson (biên, ½χ²₁)"),
    }


def so_doi_chieu(kq: Dict[str, Any]) -> Dict[str, float]:
    """Đại lượng đối chiếu với R/SPSS (số Python thuần). θ̂ có, sai số chuẩn θ̂ KHÔNG (MASS tính tại vòng Newton áp
    chót — lệch ~1e-6, không phải sai). `b_<k>_se` = glm.nb (R); `b_<k>_se_qs` = thông tin quan sát đồng thời (R tính
    độc lập + SPSS GENLIN) — thiếu khi ma trận đó không xác định dương."""
    ra: Dict[str, float] = {"n": int(kq["n"])}
    qs = kq.get("se_quan_sat_dong_thoi") or {}
    for k, v in kq["he_so"].items():
        ra |= {f"b_{k}_uoc": float(v["uoc"]), f"b_{k}_se": float(v["se"])}
        if k in qs:
            ra[f"b_{k}_se_qs"] = float(qs[k])
    ra |= {"theta_uoc": float(kq["theta"]["uoc"]), "alpha_uoc": float(kq["alpha"]),
           "ll_nb": float(kq["qua_phan_tan"]["ll_nb"]), "ll_poisson": float(kq["qua_phan_tan"]["ll_poisson"])}
    return ra
