"""Xử lý vi phạm giả định nguy cơ tỷ lệ của BIẾN NHÓM (Schoenfeld bác bỏ) — 07/12/2026, G6 phương án (b).

Bác sĩ duyệt phương án (b) của đánh giá cổng G6 (05/12/2026). Trước 07/12 mã `cox_thoi_gian` của G6-AUTO-15 là
«chưa chạy được»: SAP §5 khai cách xử lý vi phạm PH mà bộ máy chỉ chặn. Mô-đun này chạy hai cách SAP được phép định
trước (bộ đọc DUY NHẤT của chữ SAP là `hop_dong_sap.cach_cox_sap`):

  • `tt` — Cox có hệ số thay đổi theo thời gian: h(t|x) = h0(t)·exp(β_g·g + γ·g·log t + δ'z)
    ⇒ HR(t) = exp(β_g + γ log t).
    Khả năng riêng phần Efron (mặc định của R `coxph` và lifelines; Breslow khi SAP §4 định trước, 23/12/2026 — cùng
    cách xử lý trùng thời điểm với mô hình chính), biến phụ thuộc thời gian tính tại MỖI thời điểm
    biến cố trên cả tập nguy cơ. Newton–Raphson có chia đôi bước; SE = nghịch đảo thông tin quan sát (giải tích).
    Kiểm chéo R: `coxph(Surv(t, e) ~ g + z + tt(g), tt = function(x, t, ...) x * log(t))` — tham chiếu ghim trong test.
  • `rmst` — hiệu và tỷ số thời gian sống trung bình giới hạn tới τ giữa hai nhóm (ước lượng Kaplan–Meier, KHÔNG giả
    định nguy cơ tỷ lệ). Phương sai: Var = Σ_{t_i ≤ τ} A_i²·d_i / (n_i(n_i − d_i)), A_i = ∫_{t_i}^{τ} Ŝ(u)du — như R
    `print(survfit(...), rmean = τ)`. τ mặc định = min theo nhóm của thời gian theo dõi lớn nhất (quy tắc mặc định của
    survRM2; Uno H và cs., J Clin Oncol 2014;32(22):2380–2385, PMID 24982461). RMST KHÔNG hiệu chỉnh hiệp biến.

`phan_tang` (Cox phân tầng) chỉ xử lý vi phạm của HIỆP BIẾN được phân tầng — phân tầng theo chính biến nhóm làm mất HR
của nhóm. Vi phạm của biến nhóm mà SAP chỉ định trước phân tầng ⇒ G6-AUTO-15 chặn và nói rõ lý do (không có bộ máy nào
«xử lý» được trường hợp đó một cách hợp lệ).

Không có PII; chỉ nhận mảng số đã khoá. Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import math
from typing import Any, Dict, List, Optional, Sequence

import numpy as np
from bieu_do_chung import p_lien_dong

NGUONG_GRADIENT = 1e-6      # hội tụ khi max|∇ℓ| tại nghiệm ≤ ngưỡng (khả năng riêng phần, thang tổng)
SO_VONG_TOI_DA = 100
CAN_CU_RMST = "Uno H và cs., J Clin Oncol 2014;32(22):2380–2385 (PMID 24982461)"
CAN_CU_TT = "Therneau TM, Grambsch PM. Modeling Survival Data (2000) §6.5; R survival::coxph tt()"


def _r(x: Optional[float], k: int) -> Optional[float]:
    """Làm tròn ở lớp BÁO CÁO như các bộ máy G6 khác (HR/OR 3 · p 4 · hệ số 6) — G7 chép nguyên văn số này."""
    return None if x is None else round(float(x), k)


def _z(p: float) -> float:
    from scipy import stats as st  # noqa: PLC0415

    return float(st.norm.ppf(1 - p / 2))


def _p_hai_phia(z: float) -> float:
    from scipy import stats as st  # noqa: PLC0415

    return float(2 * st.norm.sf(abs(z)))


# ───────────────────────────────────────────────────────────────────────────── RMST
def rmst_mot_nhom(t: Sequence[float], e: Sequence[int], tau: float) -> Dict[str, float]:
    """RMST tới τ của MỘT nhóm từ Kaplan–Meier + phương sai dạng tích phân (khớp R survival `rmean`)."""
    t = np.asarray(t, dtype=float)
    e = np.asarray(e, dtype=int)
    if t.size == 0:
        raise ValueError("nhóm rỗng")
    if tau > float(t.max()) + 1e-12:
        raise ValueError(f"τ = {tau:g} vượt thời gian theo dõi lớn nhất của nhóm ({float(t.max()):g}) — KM không "
                         "xác định")
    tg_bc = np.unique(t[(e == 1) & (t <= tau)])
    s = 1.0
    moc: List[tuple] = []  # (t_i, d_i, n_i, S sau t_i)
    for ti in tg_bc:
        n_i = int(np.sum(t >= ti))
        d_i = int(np.sum((t == ti) & (e == 1)))
        s *= 1.0 - d_i / n_i
        moc.append((float(ti), d_i, n_i, s))
    # RMST = ∫0^τ S: cộng các hình chữ nhật giữa các mốc biến cố
    diem = [0.0] + [m[0] for m in moc] + [tau]
    gia_tri_s = [1.0] + [m[3] for m in moc]
    rmst = sum(gia_tri_s[k] * (diem[k + 1] - diem[k]) for k in range(len(gia_tri_s)))
    var = 0.0
    for k, (ti, d_i, n_i, _s) in enumerate(moc):
        # A_i = ∫_{t_i}^{τ} S(u) du — S sau t_i là gia_tri_s[k + 1]
        a_i = sum(gia_tri_s[j] * (diem[j + 1] - diem[j]) for j in range(k + 1, len(gia_tri_s)))
        if n_i > d_i:
            var += a_i * a_i * d_i / (n_i * (n_i - d_i))
    return {"rmst": _r(rmst, 6), "se": _r(math.sqrt(var), 6), "n": int(t.size),
            "so_bien_co": int(np.sum((e == 1) & (t <= tau)))}


def rmst_hai_nhom(t: Sequence[float], e: Sequence[int], g: Sequence[Any], tau: Optional[float] = None,
                  alpha: float = 0.05) -> Dict[str, Any]:
    """Hiệu (nhóm mã lớn − nhóm mã nhỏ) và tỷ số RMST tới τ, KTC Wald (tỷ số trên thang log). Đúng HAI nhóm."""
    t = np.asarray(t, dtype=float)
    e = np.asarray(e, dtype=int)
    g = np.asarray(g)
    nhom = sorted(set(g.tolist()))
    if len(nhom) != 2:
        raise ValueError(f"RMST cần đúng 2 nhóm, có {len(nhom)}")
    tmax = min(float(t[g == m].max()) for m in nhom)
    if tau is None:
        tau_dung, nguon_tau = tmax, "mặc định: min theo nhóm của thời gian theo dõi lớn nhất (quy tắc survRM2)"
    else:
        tau_dung, nguon_tau = float(tau), "đặc tả (SAP định trước)"
        if not (0 < tau_dung <= tmax + 1e-12):
            raise ValueError(f"τ = {tau_dung:g} ngoài (0, {tmax:g}] — vượt thời gian theo dõi của một nhóm")
    r0, r1 = (rmst_mot_nhom(t[g == m], e[g == m], tau_dung) for m in nhom)
    z = _z(alpha)
    hieu = r1["rmst"] - r0["rmst"]
    se_h = math.sqrt(r1["se"] ** 2 + r0["se"] ** 2)
    if r0["rmst"] <= 0 or r1["rmst"] <= 0:
        raise ValueError("RMST bằng 0 ở một nhóm — không tính được tỷ số")
    lr = math.log(r1["rmst"] / r0["rmst"])
    se_lr = math.sqrt((r1["se"] / r1["rmst"]) ** 2 + (r0["se"] / r0["rmst"]) ** 2)
    return {
        "phuong_phap": "RMST Kaplan–Meier tới τ (không giả định nguy cơ tỷ lệ; không hiệu chỉnh hiệp biến)",
        "can_cu": CAN_CU_RMST, "tau": _r(tau_dung, 6), "nguon_tau": nguon_tau,
        "nhom": {str(nhom[0]): r0, str(nhom[1]): r1}, "so_sanh": f"{nhom[1]} − {nhom[0]}",
        "hieu": {"uoc_luong": _r(hieu, 4), "se": _r(se_h, 4), "CI_95": [_r(hieu - z * se_h, 4), _r(hieu + z * se_h, 4)],
                 "p": _r(_p_hai_phia(hieu / se_h), 4) if se_h > 0 else None},
        "ty_so": {"uoc_luong": _r(math.exp(lr), 3), "CI_95": [_r(math.exp(lr - z * se_lr), 3),
                                                              _r(math.exp(lr + z * se_lr), 3)],
                  "p": _r(_p_hai_phia(lr / se_lr), 4) if se_lr > 0 else None},
    }


# ───────────────────────────────────────────────────────────────────────────── Cox hệ số theo thời gian
def _efron(theta: np.ndarray, t: np.ndarray, e: np.ndarray, X: np.ndarray, gcot: int, moc: np.ndarray,
           cach: str = "efron"):
    """(ℓ, ∇ℓ, ∇²ℓ) khả năng riêng phần Efron (hoặc Breslow) với biến phụ thuộc thời gian g·log t (cột cuối của vector
    hiệp biến)."""
    p = X.shape[1]
    beta, gamma = theta[:p], theta[p]
    ll = 0.0
    grad = np.zeros(p + 1)
    hess = np.zeros((p + 1, p + 1))
    xb = X @ beta
    for tk in moc:
        r = t >= tk
        dmask = (t == tk) & (e == 1)
        d = int(dmask.sum())
        ft = math.log(tk)
        v = np.column_stack([X[r], X[r, gcot] * ft])            # hiệp biến tại tk của tập nguy cơ
        eta = xb[r] + gamma * X[r, gcot] * ft
        m = float(eta.max())
        w = np.exp(eta - m)
        dr = dmask[r]
        s0r, s0d = w.sum(), w[dr].sum()
        s1r, s1d = w @ v, w[dr] @ v[dr]
        s2r = (v * w[:, None]).T @ v
        s2d = (v[dr] * w[dr][:, None]).T @ v[dr]
        ll += float(eta[dr].sum())
        grad += v[dr].sum(axis=0)
        for lth in range(d):
            c = lth / d if cach == "efron" else 0.0
            den = s0r - c * s0d
            s1 = s1r - c * s1d
            ll -= math.log(den) + m
            grad -= s1 / den
            hess -= (s2r - c * s2d) / den - np.outer(s1, s1) / den ** 2
    return ll, grad, hess


def cox_he_so_theo_thoi_gian(t: Sequence[float], e: Sequence[int], X: np.ndarray, ten: List[str], gcot: int = 0,
                             alpha: float = 0.05, trung_thoi_diem: str = "efron") -> Dict[str, Any]:
    """Cox với hệ số của cột `gcot` (biến nhóm) thay đổi theo log t. Trả hệ số, γ (tương tác log t) và HR(t) tại tứ
    phân vị thời điểm biến cố. Thời gian phải > 0 (log t)."""
    t = np.asarray(t, dtype=float)
    e = np.asarray(e, dtype=int)
    X = np.asarray(X, dtype=float)
    if X.ndim != 2 or X.shape[0] != t.size or len(ten) != X.shape[1]:
        raise ValueError("kích thước X/ten không khớp")
    moc = np.unique(t[e == 1])
    if moc.size == 0:
        raise ValueError("không có biến cố")
    if float(moc.min()) <= 0:
        raise ValueError("thời gian biến cố ≤ 0 — không lấy log t được")
    theta = np.zeros(X.shape[1] + 1)
    if trung_thoi_diem not in ("efron", "breslow"):
        raise ValueError(f"cách xử lý trùng thời điểm không hợp lệ: {trung_thoi_diem!r}")
    ll, grad, hess = _efron(theta, t, e, X, gcot, moc, trung_thoi_diem)
    for _ in range(SO_VONG_TOI_DA):
        try:
            buoc = np.linalg.solve(-hess, grad)
        except np.linalg.LinAlgError as exc:
            raise ValueError(f"ma trận thông tin suy biến: {exc}") from exc
        k = 1.0
        while True:
            moi = theta + k * buoc
            ll_moi, g_moi, h_moi = _efron(moi, t, e, X, gcot, moc, trung_thoi_diem)
            if ll_moi >= ll - 1e-12 or k < 1e-8:
                break
            k /= 2
        theta, ll, grad, hess = moi, ll_moi, g_moi, h_moi
        if float(np.max(np.abs(grad))) <= NGUONG_GRADIENT:
            break
    g_max = float(np.max(np.abs(grad)))
    if g_max > NGUONG_GRADIENT:
        return {"khong_hoi_tu": True, "ly_do": f"gradient tại nghiệm {g_max:.2e} > {NGUONG_GRADIENT:g}",
                "gradient_max": g_max}
    try:
        V = np.linalg.inv(-hess)
    except np.linalg.LinAlgError as exc:
        raise ValueError(f"ma trận thông tin suy biến: {exc}") from exc
    se = np.sqrt(np.diag(V))
    if not np.all(np.isfinite(se)):
        return {"khong_hoi_tu": True, "ly_do": "SE không hữu hạn (tách biệt?)", "gradient_max": g_max}
    z = _z(alpha)
    he_so = {ten[i]: {"he_so": _r(theta[i], 6), "se": _r(se[i], 6), "p": _r(_p_hai_phia(theta[i] / se[i]), 4)}
             for i in range(X.shape[1])}
    p = X.shape[1]
    gam = {"he_so": _r(theta[p], 6), "se": _r(se[p], 6), "p": _r(_p_hai_phia(theta[p] / se[p]), 4)}
    hr_t = []
    for q in (0.25, 0.5, 0.75):
        tq = float(np.quantile(t[e == 1], q))
        lt = math.log(tq)
        lp = float(theta[gcot] + theta[p] * lt)
        v = float(V[gcot, gcot] + lt * lt * V[p, p] + 2 * lt * V[gcot, p])
        s = math.sqrt(v)
        hr_t.append({"phan_vi": q, "t": _r(tq, 6), "HR": _r(math.exp(lp), 3),
                     "CI_95": [_r(math.exp(lp - z * s), 3), _r(math.exp(lp + z * s), 3)]})
    return {"phuong_phap": f"Cox hệ số biến nhóm thay đổi theo log t ({trung_thoi_diem.capitalize()}; "
                           "HR(t) = exp(β + γ·log t))",
            "can_cu": CAN_CU_TT, "ham_thoi_gian": "log(t)", "bien_nhom": ten[gcot], "he_so": he_so,
            "tuong_tac_log_t": gam, "HR_theo_thoi_diem": hr_t, "log_likelihood": _r(ll, 4), "hoi_tu": True,
            "gradient_max": g_max, "n": int(t.size), "so_bien_co": int(e.sum())}


def format_text(xl: Dict[str, Any]) -> List[str]:
    """Dòng văn bản cho bảng G6 (`..._table_survival.txt`)."""
    if not isinstance(xl, dict):
        return []
    if xl.get("khong_can"):
        return [f"Xử lý vi phạm nguy cơ tỷ lệ: không cần — {xl.get('ly_do', '')}"]
    if xl.get("error"):
        return [f"Xử lý vi phạm nguy cơ tỷ lệ: LỖI — {xl['error']}"]
    ra = [f"Xử lý vi phạm nguy cơ tỷ lệ của biến nhóm (mô hình {xl.get('mo_hinh', '?')}):"]
    tt = xl.get("tt") or {}
    if tt.get("error") or tt.get("khong_hoi_tu"):
        ra.append(f"  Cox hệ số theo thời gian: LỖI — {tt.get('error') or tt.get('ly_do')}")
    elif tt:
        g = tt["tuong_tac_log_t"]
        ra.append(f"  Cox hệ số theo log t: γ = {g['he_so']:.4f} (SE {g['se']:.4f}; {p_lien_dong(g['p'])})")
        for h in tt["HR_theo_thoi_diem"]:
            ra.append(f"    HR tại t = {h['t']:.4g} (phân vị {h['phan_vi']:.2f}): {h['HR']:.3f} "
                      f"(95% CI {h['CI_95'][0]:.3f}–{h['CI_95'][1]:.3f})")
    rm = xl.get("rmst") or {}
    if rm.get("error"):
        ra.append(f"  RMST: LỖI — {rm['error']}")
    elif rm:
        h = rm["hieu"]
        ra.append(f"  RMST tới τ = {rm['tau']:.4g} ({rm['nguon_tau']}): hiệu {rm['so_sanh']} = {h['uoc_luong']:.3f} "
                  f"(95% CI {h['CI_95'][0]:.3f}–{h['CI_95'][1]:.3f}; {p_lien_dong(h['p'])}); tỷ số "
                  f"{rm['ty_so']['uoc_luong']:.3f}")
    return ra
