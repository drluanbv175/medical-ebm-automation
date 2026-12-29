#!/usr/bin/env python3
"""Mô hình TỶ LỆ ODDS TỪNG PHẦN (partial proportional odds) — cách xử lý SAP §5 định trước khi Brant bác bỏ giả định
tỷ lệ odds của hồi quy thứ tự (07/12/2026, việc 2 của báo cáo đối chiếu yêu cầu hoàn thiện; gói G6 phương án (b) bác sĩ
duyệt nguyên văn 05/12/2026 «Nâng cấp hệ thống với các đè xuất và thực hiện phướng án được khuyến nghị …»).

Trước bản này `gia_dinh_mo_hinh.XU_LY["partial_po"]` = chưa chạy được ⇒ mọi vi phạm Brant trên dữ liệu thật bị CHẶN dù
SAP đã định trước cách xử lý (C1a là đề tài thứ bậc).

Mô hình (Peterson & Harrell 1990, Appl Stat 39:205–217, DOI 10.2307/2347760 — dạng không ràng buộc cho biến được thả):
    logit P(Y ≤ y_j | x) = θ_j − x_c′β − x_n′γ_j          j = 1 … J−1
  • x_c — biến giữ giả định tỷ lệ odds (MỘT hệ số chung);
  • x_n — biến được THẢ ràng buộc (hệ số riêng ở từng ngưỡng). OR của biến thả tại ngưỡng j là exp(γ_j) cho «Y > y_j».
  • Cùng tham số hoá với statsmodels OrderedModel và R `ordinal::clm(y ~ x_c, nominal = ~ x_n)` (γ_j = −τ_j của clm):
    không thả biến nào ⇒ trùng khít OrderedModel (test khoá).
Luật THẢ biến (định trước, tất định — không chọn theo ý người chạy): biến có kiểm định Brant RIÊNG p < 0,05. Brant tổng
thể bác bỏ mà không biến nào riêng p < 0,05 ⇒ không xác định được biến vi phạm ⇒ lỗi (fail-closed, không tự thả hết).
Mô hình không ràng buộc có thể cho xác suất ngưỡng KHÔNG đơn điệu (P(Y = k) ≤ 0) ở một số quan sát — khi đó mô hình
không hợp lệ ⇒ lỗi, không báo ước lượng (McCullagh 1980; Williams 2006, Stata J 6:58–82).
Sai số chuẩn: nghịch đảo Hessian quan sát (quan sát độc lập) hoặc sandwich theo cụm (cluster) như mô hình PO chính.

CHẾ ĐỘ THỨ HAI — `tung_nguong` (26/12/2026): SAP giữ kiểm định của mô hình tỷ lệ odds BẤT KỂ Brant và luôn trình bày
kèm tỷ số chênh của phơi nhiễm ở từng ngưỡng. Thử giả định trước rồi mới chọn phép kiểm là không hợp lệ và có thể làm
tăng sai lầm loại I; còn khi giả định sai rõ thì một con số chung không mô tả trung thực hiệu ứng (Long và cộng sự,
Neurology 2025, PMID 40997285). Vì vậy chế độ này không đọc Brant: CHỈ phơi nhiễm được thả, các biến khác giữ hệ số
chung, và kết quả là phần trình bày kèm (ước lượng + KTC 95%, không giá trị p theo ngưỡng), không thay kiểm định chính.

Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import math
from typing import Any, Dict, List, Optional, Sequence

import numpy as np
import pandas as pd

NGUONG_P_BRANT = 0.05
#: xác suất ô nhỏ nhất coi là hợp lệ — dưới ngưỡng ⇒ xác suất tích luỹ không đơn điệu (mô hình không hợp lệ)
XS_TOI_THIEU = 1e-10
#: hội tụ ⇔ |đạo hàm log-hợp lý| lớn nhất tại nghiệm ≤ ngưỡng (đạo hàm sai phân — không dùng cờ success của BFGS: với
#: gtol quá chặt BFGS báo «precision loss» dù đã tới cực đại; đo 07/12/2026: nghiệm khớp R có max|∇| ≈ 5·10⁻⁶)
NGUONG_GRADIENT = 1e-4
CAN_CU = ("Peterson & Harrell 1990 (Appl Stat 39:205–217, DOI 10.2307/2347760); kiểm chéo R ordinal::clm(nominal =)")


def bien_tha_theo_brant(brant: Any, ten_bien: Sequence[str]) -> Dict[str, Any]:
    """Biến được THẢ ràng buộc theo luật định trước: Brant riêng p < 0,05. Trả {bien: [...], loi: str|None}."""
    if not isinstance(brant, dict) or not isinstance(brant.get("theo_bien"), dict):
        return {"bien": [], "loi": "tóm tắt không có kiểm định Brant theo từng biến — không xác định được biến vi phạm"}
    tha = []
    for v in ten_bien:
        p = (brant["theo_bien"].get(v) or {}).get("p")
        if isinstance(p, (int, float)) and not isinstance(p, bool) and math.isfinite(p) and p < NGUONG_P_BRANT:
            tha.append(v)
    if not tha:
        return {"bien": [], "loi": "Brant tổng thể bác bỏ nhưng không biến nào có Brant riêng p < 0,05 — không xác "
                                   "định được biến vi phạm, không tự thả mọi biến [CẦN THỐNG KÊ VIÊN]"}
    return {"bien": tha, "loi": None}


def _xac_suat(tham: np.ndarray, Xc: np.ndarray, Xn: np.ndarray, J: int) -> np.ndarray:
    """Ma trận n × J xác suất từng mức (có thể ≤ 0 khi mô hình không đơn điệu)."""
    q, r = Xc.shape[1], Xn.shape[1]
    theta = tham[: J - 1]
    beta = tham[J - 1: J - 1 + q]
    gamma = tham[J - 1 + q:].reshape(J - 1, r) if r else np.zeros((J - 1, 0))
    eta = theta[None, :] - (Xc @ beta)[:, None] - (Xn @ gamma.T if r else 0.0)
    F = 1.0 / (1.0 + np.exp(-eta))                       # P(Y ≤ y_j), n × (J−1)
    cum = np.hstack([np.zeros((len(Xc), 1)), F, np.ones((len(Xc), 1))])
    return np.diff(cum, axis=1)


def _ll_obs(tham: np.ndarray, y_ma: np.ndarray, Xc: np.ndarray, Xn: np.ndarray, J: int) -> np.ndarray:
    p = _xac_suat(tham, Xc, Xn, J)[np.arange(len(y_ma)), y_ma]
    return np.log(np.clip(p, 1e-300, None))


def _diem_obs(tham: np.ndarray, y_ma: np.ndarray, Xc: np.ndarray, Xn: np.ndarray, J: int,
              h: float = 1e-6) -> np.ndarray:
    """Đạo hàm log-hợp lý từng quan sát theo tham số (sai phân trung tâm) — cho sandwich theo cụm."""
    k = len(tham)
    S = np.empty((len(y_ma), k))
    for i in range(k):
        e = np.zeros(k)
        e[i] = h
        S[:, i] = (_ll_obs(tham + e, y_ma, Xc, Xn, J) - _ll_obs(tham - e, y_ma, Xc, Xn, J)) / (2 * h)
    return S


def _hessian(f, x: np.ndarray, h: float = 1e-4) -> np.ndarray:
    k = len(x)
    H = np.empty((k, k))
    for i in range(k):
        for j in range(i, k):
            ei, ej = np.zeros(k), np.zeros(k)
            ei[i], ej[j] = h, h
            v = (f(x + ei + ej) - f(x + ei - ej) - f(x - ei + ej) + f(x - ei - ej)) / (4 * h * h)
            H[i, j] = H[j, i] = v
    return H


def phan_tich(y_num: pd.Series, X: pd.DataFrame, bien_tha: Sequence[str],
              cum: Optional[Sequence[Any]] = None) -> Dict[str, Any]:
    """Khớp mô hình tỷ lệ odds từng phần. `X` = ma trận dự báo (không hằng số) đúng như mô hình PO chính; `bien_tha` ⊆
    cột của X. Trả kết quả hoặc {"error": ...} — không bao giờ ước lượng bịa."""
    from scipy import optimize, stats

    bien_tha = [v for v in X.columns if v in set(bien_tha)]
    bien_chung = [v for v in X.columns if v not in set(bien_tha)]
    y = pd.to_numeric(y_num, errors="coerce").to_numpy(float)
    muc = sorted(set(y.tolist()))
    J = len(muc)
    if J < 3:
        return {"error": "kết cục cần ≥ 3 mức cho mô hình tỷ lệ odds từng phần"}
    y_ma = np.searchsorted(np.array(muc), y)
    Xc = X[bien_chung].to_numpy(float) if bien_chung else np.zeros((len(y), 0))
    Xn = X[bien_tha].to_numpy(float) if bien_tha else np.zeros((len(y), 0))
    q, r = Xc.shape[1], Xn.shape[1]
    # khởi đầu: ngưỡng theo tần suất tích luỹ biên, hệ số 0
    tich_luy = np.cumsum(np.bincount(y_ma, minlength=J))[:-1] / len(y)
    x0 = np.concatenate([np.log(tich_luy / (1 - tich_luy)), np.zeros(q + (J - 1) * r)])

    def am_ll(t):
        return -float(np.sum(_ll_obs(t, y_ma, Xc, Xn, J)))

    def grad(t):
        return -_diem_obs(t, y_ma, Xc, Xn, J).sum(axis=0)

    kq = optimize.minimize(am_ll, x0, jac=grad, method="BFGS", options={"maxiter": 5000})
    tham = kq.x
    g_max = float(np.max(np.abs(grad(tham))))
    p_o = _xac_suat(tham, Xc, Xn, J)
    so_khong_hop_le = int(np.sum(np.any(p_o <= XS_TOI_THIEU, axis=1)))
    if so_khong_hop_le:
        return {"error": f"mô hình tỷ lệ odds từng phần cho xác suất mức ≤ 0 ở {so_khong_hop_le} quan sát (xác suất "
                         "tích luỹ không đơn điệu) — mô hình không hợp lệ, không báo ước lượng [CẦN THỐNG KÊ VIÊN]",
                "bien_tha": bien_tha}
    H = _hessian(lambda t: float(np.sum(_ll_obs(t, y_ma, Xc, Xn, J))), tham)
    try:
        A_inv = np.linalg.inv(-H)
    except np.linalg.LinAlgError:
        return {"error": "Hessian suy biến — không tính được sai số chuẩn (tách hoàn toàn?)", "bien_tha": bien_tha}
    out: Dict[str, Any] = {"model": "ordinal_logit_ppo", "can_cu": CAN_CU, "n": int(len(y)), "so_muc": J,
                           "bien_tha": bien_tha, "bien_chung": bien_chung, "hoi_tu": g_max <= NGUONG_GRADIENT,
                           "gradient_max": float(f"{g_max:.3g}"),
                           "log_likelihood": round(float(-kq.fun), 4), "k_tham_so": int(len(tham))}
    if cum is not None:
        nhom = pd.factorize(pd.Series(list(cum)))[0]
        G = int(nhom.max()) + 1
        S = _diem_obs(tham, y_ma, Xc, Xn, J)
        B = np.zeros((len(tham), len(tham)))
        for g in range(G):
            s = S[nhom == g].sum(axis=0)
            B += np.outer(s, s)
        n, k = len(y), len(tham)
        hc = (G / (G - 1)) * ((n - 1) / (n - k)) if G > 1 and n > k else 1.0   # hiệu chỉnh nhỏ mẫu như statsmodels
        V = hc * A_inv @ B @ A_inv
        out["cov_type"] = "cluster"
        out["so_cum"] = G
        phan_vi = float(stats.t.ppf(0.975, G - 1)) if G > 1 else float("nan")
        def p_cua(z):
            return float(2 * stats.t.sf(abs(z), G - 1))
    else:
        V = A_inv
        out["cov_type"] = "nonrobust"
        phan_vi = float(stats.norm.ppf(0.975))
        def p_cua(z):
            return float(2 * stats.norm.sf(abs(z)))
    se = np.sqrt(np.clip(np.diag(V), 0, None))
    if g_max > NGUONG_GRADIENT or not np.all(np.isfinite(se)):
        out["khong_hoi_tu"] = True
        out["ly_do"] = ([f"max|∂ℓ| = {g_max:.3g} > {NGUONG_GRADIENT:g} tại điểm dừng BFGS ({kq.message})"]
                        if g_max > NGUONG_GRADIENT else ["sai số chuẩn không hữu hạn"])

    def _or(i):
        b, s = float(tham[i]), float(se[i])
        with np.errstate(over="ignore"):
            return {"OR": round(math.exp(b), 3), "CI_95": [round(math.exp(b - phan_vi * s), 3),
                                                          round(math.exp(b + phan_vi * s), 3)],
                    "p": round(p_cua(b / s), 4) if s > 0 else None, "he_so": round(b, 6), "se": round(s, 6)}
    ket = []
    for i, v in enumerate(bien_chung):
        ket.append({"variable": v, "ty_le_odds_chung": True, **_or(J - 1 + i)})
    for i, v in enumerate(bien_tha):
        theo = []
        for j in range(J - 1):
            theo.append({"nguong": f"Y > {muc[j]:g}", **_or(J - 1 + q + j * r + i)})
        # Wald: γ_1 = … = γ_{J−1} của biến thả (df = J − 2) — tính TRÊN mô hình từng phần
        chi_so = [J - 1 + q + j * r + i for j in range(J - 1)]
        D = np.zeros((J - 2, len(tham)))
        for t in range(1, J - 1):
            D[t - 1, chi_so[0]], D[t - 1, chi_so[t]] = 1.0, -1.0
        d = D @ tham
        chi = float(d @ np.linalg.solve(D @ V @ D.T, d))
        ket.append({"variable": v, "ty_le_odds_chung": False, "theo_nguong": theo,
                    "wald_bang_nhau": {"chi2": round(chi, 3), "df": J - 2,
                                       "p": round(float(stats.chi2.sf(chi, J - 2)), 4)}})
    out["results"] = ket
    out["nguong"] = [{"nguong": f"Y ≤ {muc[j]:g}", "theta": round(float(tham[j]), 6)} for j in range(J - 1)]
    return out


def format_text(pp: dict) -> List[str]:
    """Bảng văn bản cho tóm tắt G6 (Markdown đơn giản)."""
    if not isinstance(pp, dict):
        return []
    if pp.get("error"):
        return ["", "### Tỷ lệ odds từng phần (SAP §5 — xử lý vi phạm Brant)", "", f"LỖI: {pp['error']}"]
    dong = ["", "### Tỷ lệ odds từng phần (SAP §5 — xử lý vi phạm Brant)", "",
            f"Biến thả ràng buộc (Brant riêng p < 0,05): {', '.join(pp['bien_tha'])} · sai số: {pp['cov_type']} · "
            f"log-hợp lý {pp['log_likelihood']}", "", "| biến | ngưỡng | OR | KTC 95% | p |", "|---|---|---|---|---|"]
    for r in pp.get("results") or []:
        if r["ty_le_odds_chung"]:
            dong.append(f"| {r['variable']} | chung | {r['OR']} | {r['CI_95'][0]}–{r['CI_95'][1]} | {r['p']} |")
        else:
            for t in r["theo_nguong"]:
                dong.append(f"| {r['variable']} | {t['nguong']} | {t['OR']} | {t['CI_95'][0]}–{t['CI_95'][1]} | "
                            f"{t['p']} |")
            w = r["wald_bang_nhau"]
            dong.append(f"| {r['variable']} | Wald bằng nhau | χ² = {w['chi2']} (df {w['df']}) | | {w['p']} |")
    dong += ["", f"*Căn cứ:* {CAN_CU}. Cần bác sĩ kiểm chứng."]
    return dong


# ─────────────────── tỷ số chênh của phơi nhiễm ở TỪNG NGƯỠNG, không phụ thuộc Brant (26/12/2026) ───────────────────
CAN_CU_TUNG_NGUONG = ("Long 2025 (Neurology, DOI 10.1212/WNL.0000000000214146, PMID 40997285); mô hình: Peterson & "
                      "Harrell 1990 (DOI 10.2307/2347760)")
#: quá tỷ lệ này số lần lặp bootstrap không khớp được ⇒ không báo KTC: các lần còn lại đã bị chọn lọc
TY_LE_LAP_HONG = 0.05
CACH_KTC = {"bootstrap_cum": "bootstrap theo cụm (lấy lại cả cụm có hoàn lại), bách phân vị",
            "bootstrap": "bootstrap theo người, bách phân vị", "cluster": "sai số chuẩn vững theo cụm, t(G − 1)",
            "nonrobust": "nghịch đảo ma trận thông tin quan sát"}


def _thiet_ke(y_ma: np.ndarray, Xc: np.ndarray, Xn: np.ndarray, J: int):
    """(Z_tren, Z_duoi): dòng thiết kế của ngưỡng trên và ngưỡng dưới của mức quan sát được, cùng thứ tự tham số với
    `phan_tich` (θ · β · γ_1 … γ_{J−1}). Mức cao nhất không có
    ngưỡng trên, mức thấp nhất không có ngưỡng dưới ⇒ dòng 0."""
    n, q, r = len(y_ma), Xc.shape[1], Xn.shape[1]
    k = (J - 1) + q + (J - 1) * r

    def mot(nguong: np.ndarray) -> np.ndarray:
        Z = np.zeros((n, k))
        i = np.flatnonzero((nguong >= 0) & (nguong <= J - 2))
        Z[i, nguong[i]] = 1.0
        Z[i, J - 1: J - 1 + q] = -Xc[i]
        for c in range(r):
            Z[i, J - 1 + q + nguong[i] * r + c] = -Xn[i, c]
        return Z
    return mot(y_ma), mot(y_ma - 1)


def _ll_dao_ham(t: np.ndarray, y_ma: np.ndarray, Zu: np.ndarray, Zl: np.ndarray, J: int, can_dao_ham: bool = True):
    """(log-hợp lý, điểm từng quan sát, Hessian) — đạo hàm GIẢI TÍCH. Mức quan sát có xác suất ≤ 0 ⇒ log-hợp lý −∞."""
    from scipy.special import expit  # noqa: PLC0415

    cao, thap = y_ma == J - 1, y_ma == 0
    Fu = np.where(cao, 1.0, expit(Zu @ t))
    Fl = np.where(thap, 0.0, expit(Zl @ t))
    p = Fu - Fl
    if not (p > 0).all():
        return -math.inf, None, None
    ll = float(np.log(p).sum())
    if not can_dao_ham:
        return ll, None, None
    fu, fl = Fu * (1 - Fu), Fl * (1 - Fl)
    S = Zu * (fu / p)[:, None] - Zl * (fl / p)[:, None]
    H = (Zu * (fu * (1 - 2 * Fu) / p)[:, None]).T @ Zu - (Zl * (fl * (1 - 2 * Fl) / p)[:, None]).T @ Zl - S.T @ S
    return ll, S, H


def _khop_newton(y_ma: np.ndarray, Zu: np.ndarray, Zl: np.ndarray, J: int, t0: np.ndarray):
    """(tham số, điểm, Hessian) tại cực đại hợp lý; None ⇒ không hội tụ. Log-hợp lý của mô hình tích luỹ logit lõm theo
    tham số nên Newton có chặn bước tới đúng một cực đại (cùng nghiệm với BFGS của `phan_tich`, nhanh hơn để lặp)."""
    t = t0.copy()
    ll, S, H = _ll_dao_ham(t, y_ma, Zu, Zl, J)
    if S is None:
        return None
    for _ in range(100):
        g = S.sum(axis=0)
        if float(np.abs(g).max()) <= NGUONG_GRADIENT / 10:
            return t, S, H
        try:
            buoc = np.linalg.solve(-H, g)
        except np.linalg.LinAlgError:
            return None
        he_so = 1.0
        while he_so > 1e-8:
            ll_moi, _, _ = _ll_dao_ham(t + he_so * buoc, y_ma, Zu, Zl, J, can_dao_ham=False)
            if ll_moi >= ll - 1e-12:
                break
            he_so /= 2
        else:
            return None
        t = t + he_so * buoc
        ll, S, H = _ll_dao_ham(t, y_ma, Zu, Zl, J)
    return None


def tung_nguong(y_num: pd.Series, X: pd.DataFrame, bien: Sequence[str], cum: Optional[Sequence[Any]] = None,
                so_lap: Optional[int] = None, hat_giong: Optional[int] = None) -> Dict[str, Any]:
    """Tỷ số chênh của phơi nhiễm `bien` (các cột của X) ở từng ngưỡng Y > k, mọi biến khác giữ hệ số chung.

    `so_lap` ⇒ KTC 95% bootstrap bách phân vị (có `cum`: lấy lại cả cụm), hạt giống `hat_giong`; quá 5% lần lặp không
    khớp được ⇒ CI_95 = None kèm `ktc.khong_bao_ktc` (ước lượng điểm và Wald vẫn báo — 29/12/2026). Không khai ⇒
    sai số vững theo cụm hoặc nghịch đảo thông tin. Kèm Wald «mọi ngưỡng bằng nhau»
    để người đọc biết các tỷ số khác nhau tới đâu — KHÔNG dùng để chọn mô hình. Hỏng ⇒ {"error"}, không báo số."""
    from scipy import stats  # noqa: PLC0415

    bien = [v for v in X.columns if v in set(bien)]
    if not bien:
        return {"error": "không có cột phơi nhiễm nào để thả theo ngưỡng"}
    y = pd.to_numeric(y_num, errors="coerce").to_numpy(float)
    muc = sorted(set(y.tolist()))
    J = len(muc)
    if J < 3:
        return {"error": "kết cục cần ≥ 3 mức cho tỷ số chênh theo từng ngưỡng"}
    y_ma = np.searchsorted(np.array(muc), y)
    chung = [v for v in X.columns if v not in set(bien)]
    # chuẩn hoá để Newton ổn định (tuổi, phút chờ… khác thang); hệ số đổi ngược lại ở cuối
    tb, dl = X.mean().to_numpy(float), X.std(ddof=0).to_numpy(float)
    dl = np.where(dl > 0, dl, 1.0)
    Z = pd.DataFrame((X.to_numpy(float) - tb) / dl, columns=list(X.columns))
    Xc, Xn = Z[chung].to_numpy(float), Z[bien].to_numpy(float)
    dl_n = np.array([dl[list(X.columns).index(v)] for v in bien])
    q, r = Xc.shape[1], Xn.shape[1]
    tich_luy = np.cumsum(np.bincount(y_ma, minlength=J))[:-1] / len(y)
    t0 = np.concatenate([np.log(tich_luy / (1 - tich_luy)), np.zeros(q + (J - 1) * r)])
    Zu, Zl = _thiet_ke(y_ma, Xc, Xn, J)
    kq = _khop_newton(y_ma, Zu, Zl, J, t0)
    if kq is None:
        return {"error": "mô hình có hệ số riêng theo ngưỡng cho phơi nhiễm không hội tụ (tách biệt hoặc ô trống) — "
                         "không báo ước lượng [CẦN THỐNG KÊ VIÊN]"}
    t, S, H = kq
    dau = J - 1 + q
    V = np.linalg.inv(-H)
    G = None
    if cum is not None:
        nhom = pd.factorize(pd.Series(list(cum)))[0]
        G = int(nhom.max()) + 1
        if G < 2:
            return {"error": f"cột cụm chỉ có {G} giá trị — không tính được khoảng tin cậy theo cụm"}
        Sg = np.zeros((G, len(t)))
        np.add.at(Sg, nhom, S)
        n, k = len(y), len(t)
        V = (G / (G - 1)) * ((n - 1) / (n - k)) * V @ (Sg.T @ Sg) @ V
    chi_so = np.array([[dau + j * r + c for c in range(r)] for j in range(J - 1)])
    b = t[chi_so] / dl_n
    ktc: Dict[str, Any] = {}
    if so_lap:
        rng = np.random.default_rng(hat_giong)
        vi_tri = [np.flatnonzero(nhom == g) for g in range(G)] if G else None
        mau, hong = [], 0
        for _ in range(int(so_lap)):
            i = (np.concatenate([vi_tri[g] for g in rng.integers(0, G, G)]) if G
                 else rng.integers(0, len(y), len(y)))
            # một mức kết cục vắng trong mẫu lặp ⇒ ngưỡng của mức đó không ước lượng được
            u = (_khop_newton(y_ma[i], Zu[i], Zl[i], J, t) if len(np.unique(y_ma[i])) == J else None)
            if u is None:
                hong += 1
            else:
                mau.append(u[0][chi_so] / dl_n)
        ktc = {"cach": "bootstrap_cum" if G else "bootstrap", "so_lap": int(so_lap), "dung": len(mau), "hong": hong,
               "hat_giong": hat_giong}
        if hong > TY_LE_LAP_HONG * so_lap:
            # 29/12/2026 (rà thống kê C1a): SAP chỉ bỏ KHOẢNG TIN CẬY khi quá 5% lần lặp hỏng — ước lượng điểm và Wald
            # «mọi ngưỡng bằng nhau» (sai số vững theo cụm, không dùng mẫu lặp) vẫn báo, vì Wald quyết cách diễn giải
            ktc["khong_bao_ktc"] = (f"{hong}/{so_lap} lần lặp bootstrap không khớp được (quá {TY_LE_LAP_HONG:.0%}) — "
                                    "khoảng tin cậy trên các lần còn lại bị chọn lọc nên không báo")
            can = None
        else:
            can = np.quantile(np.array(mau), [0.025, 0.975], axis=0)
    else:
        se = np.sqrt(np.diag(V))[chi_so] / dl_n
        pv = float(stats.t.ppf(0.975, G - 1)) if G else float(stats.norm.ppf(0.975))
        can = np.array([b - pv * se, b + pv * se])
        ktc = {"cach": "cluster" if G else "nonrobust"}
    if G:
        ktc["so_cum"] = G
    if not (np.isfinite(b).all() and (can is None or np.isfinite(can).all())):
        return {"error": "ước lượng hoặc khoảng tin cậy theo ngưỡng không hữu hạn — không báo [CẦN THỐNG KÊ VIÊN]",
                "ktc": ktc}
    with np.errstate(over="ignore"):
        dong = [{"variable": v, "wald_bang_nhau": _wald_bang_nhau(t, V, chi_so[:, c], stats), "theo_nguong": [
            {"nguong": f"Y > {muc[j]:g}", "OR": round(float(np.exp(b[j, c])), 3),
             "CI_95": None if can is None else [round(float(np.exp(can[0, j, c])), 3),
                                                 round(float(np.exp(can[1, j, c])), 3)]}
            for j in range(J - 1)]} for c, v in enumerate(bien)]
    am = int(np.sum(np.any(_xac_suat(t, Xc, Xn, J) <= 0, axis=1)))
    ra: Dict[str, Any] = {"model": "ordinal_logit_ppo", "can_cu": CAN_CU_TUNG_NGUONG, "n": int(len(y)), "so_muc": J,
                          "bien": bien, "bien_chung": chung, "ktc": {**ktc, "ten": CACH_KTC[ktc["cach"]]},
                          "results": dong, "canh_bao": []}
    if am:
        ra["canh_bao"].append(f"{am} quan sát có xác suất tích luỹ không đơn điệu (thường ở trị số phơi nhiễm rất cao "
                              "hoặc rất thấp) — đọc tỷ số chênh theo ngưỡng như mô tả, không dùng để dự báo từng người")
    return ra


def _wald_bang_nhau(t: np.ndarray, V: np.ndarray, chi_so: Sequence[int], stats: Any) -> Dict[str, Any]:
    """Wald γ_1 = … = γ_{J−1} của một biến được thả (J − 2 bậc tự do)."""
    m = len(chi_so)
    D = np.zeros((m - 1, len(t)))
    for h in range(1, m):
        D[h - 1, chi_so[0]], D[h - 1, chi_so[h]] = 1.0, -1.0
    d = D @ t
    chi = float(d @ np.linalg.solve(D @ V @ D.T, d))
    return {"chi2": round(chi, 3), "df": m - 1, "p": round(float(stats.chi2.sf(chi, m - 1)), 4)}


def khac_nhau_theo_nguong(khoi: Any) -> bool:
    """Các tỷ số chênh theo ngưỡng của phơi nhiễm có khác nhau rõ không (Wald p < 0,05). Chỉ đổi CÁCH DIỄN GIẢI: có ⇒
    đọc theo từng ngưỡng, tỷ số chênh chung gọi là trung bình qua các ngưỡng. Không đổi kiểm định chính."""
    if not isinstance(khoi, dict) or khoi.get("error"):
        return False
    p = [(r.get("wald_bang_nhau") or {}).get("p") for r in khoi.get("results") or []]
    return any(isinstance(x, (int, float)) and not isinstance(x, bool) and x < NGUONG_P_BRANT for x in p)


def dong_tung_nguong(khoi: Any) -> List[str]:
    """Bảng văn bản cho tóm tắt G6."""
    if not isinstance(khoi, dict):
        return []
    tieu_de = "TỶ SỐ CHÊNH THEO TỪNG NGƯỠNG (SAP §5 — luôn trình bày kèm, không phụ thuộc Brant)"
    if khoi.get("error"):
        return ["", f"  {tieu_de}: LỖI — {khoi['error']}"]
    k = khoi["ktc"]
    dong = ["", f"  {tieu_de}", f"    KTC 95%: {k['ten']}"
            + (f"; {k['dung']}/{k['so_lap']} lần lặp dùng được" if k.get("so_lap") else "")]
    if k.get("khong_bao_ktc"):
        dong.append(f"    ⚠ {k['khong_bao_ktc']}; ước lượng điểm và Wald vẫn báo")
    for r in khoi["results"]:
        dong += [f"    {r['variable'][:28]:<28} {t['nguong']:<8} OR = {t['OR']} "
                 + (f"({t['CI_95'][0]}–{t['CI_95'][1]})" if t.get("CI_95") else "(KTC không báo)")
                 for t in r["theo_nguong"]]
        w = r["wald_bang_nhau"]
        dong.append(f"    {r['variable'][:28]:<28} mọi ngưỡng bằng nhau: χ² = {w['chi2']}, df = {w['df']}, "
                    f"p {'< 0.001' if w['p'] < 0.001 else '= ' + str(w['p'])}")
    dong += [f"    ⚠ {c}" for c in khoi["canh_bao"]]
    return dong + ["    Kiểm định của phân tích chính vẫn là tỷ số chênh chung; Wald ở trên chỉ giúp chọn cách diễn "
                   "giải."]
