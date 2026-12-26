#!/usr/bin/env python3
"""Hồi quy phân đoạn cho chuỗi thời gian ngắt quãng (ITS) — GLS sai số AR(1), REML + bậc tự do Satterthwaite.

MỘT nguồn sự thật cho hai nơi dùng: (1) bộ tính lực/số điểm thời gian của biến thể «interrupted_time_series»
(`co_mau_bien_the.py`, cổng G1/G3) và (2) phân tích chuỗi ở G6 — để lực tính trước và phân tích sau dùng CÙNG phương
pháp ước lượng.

Mô hình hai giai đoạn (Bernal 2017, PMID 27283160):
    Y_t = β0 + β1·t + β2·X_t + β3·(t − t₁)·X_t + ε_t,   t = 1…n,  X_t = 1 từ điểm đầu tiên sau can thiệp t₁,
    ε_t = ρ·ε_{t−1} + u_t,  u_t ~ N(0, σ²)  (AR(1) dừng).
β2 = thay đổi MỨC ngay tại t₁; β3 = thay đổi ĐỘ DỐC sau can thiệp.

Ước lượng — Turner 2021 (PMID 34454418, mô phỏng so sánh phương pháp phân tích ITS, đọc toàn văn PMC8403376):
REML kèm hiệu chỉnh Satterthwaite cho bậc tự do là phương pháp DUY NHẤT cho độ phủ KTC ≥ 95% danh nghĩa (rõ khi
chuỗi > 30 điểm và có tự tương quan), nhưng có kịch bản quá bảo thủ ⇒ lực thấp hơn; bậc tự do tính ra < 2 thì thay
bằng 2 (đúng như bài báo); ρ bị ước lượng thấp ở chuỗi ngắn; chuỗi < 12 điểm thì OLS được ưa hơn; khi độ phủ dưới
danh nghĩa thì «xem lực là gây hiểu lầm». Vì vậy bộ tính báo KÈM sai lầm loại I thực nghiệm của chính phương pháp
(cùng bộ sai số mô phỏng), dùng lực BẢO THỦ hiệu chỉnh kích thước khi kiểm định danh nghĩa phóng khoáng (đo 04/12/2026:
chuỗi trước 12 điểm, ρ = 0,2 ⇒ sai lầm loại I của thay đổi mức 5,5–7,7 % tuỳ số điểm sau), và cảnh báo khi chuỗi < 12
điểm.

    −2·l_R(σ², ρ) = (n − k)·log σ² − log(1 − ρ²) + log|Xs'Xs| + RSS(ρ)/σ²
(Xs, ys: biến đổi Prais–Winsten, |R| = 1/(1 − ρ²)); σ² hồ sơ = RSS/(n − k). Var(c'β̂) = σ²·c'(Xs'Xs)⁻¹c.
Satterthwaite: df = 2·v² / (gᵀAg), v = Var(c'β̂), g = ∂v/∂θ, A = (Hessian của −l_R)⁻¹, θ = (log σ², atanh ρ) — đạo hàm
số sai phân trung tâm. Kiểm chéo với R `nlme::gls(corAR1, REML)` + `emmeans(mode = "satterthwaite")` — đo 04/12/2026
trên 18 chuỗi (6–72 điểm, ρ −0,2…0,7): ước lượng, sai số chuẩn và ρ lệch tương đối ≤ 2·10⁻⁶; bậc tự do thô lệch ≤ 2 %
(emmeans lấy Hessian số `apVar` của nlme; bậc tự do của mô-đun này ổn định khi đổi bước sai phân 10⁻³…10⁻⁵).
"""

from __future__ import annotations

import math
import os
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from typing import Any, Dict, List

#: EPOC: tối thiểu 3 điểm trước và 3 điểm sau can thiệp mới coi là ITS (đã dùng ở `bien_the_thiet_ke`).
SO_DIEM_TOI_THIEU_MOI_GIAI_DOAN = 3
#: Ngưỡng cảnh báo «lực dễ sai»: sai lầm loại I thực nghiệm vượt mức này (α danh nghĩa 0,05 + ~3 sai số Monte Carlo
#: của 2.000 lần lặp, √(0,05·0,95/2000) ≈ 0,005) — Turner 2021: xem lực khi độ phủ dưới danh nghĩa là gây hiểu lầm.
NGUONG_ALPHA_THUC = 0.065
SAN_DF = 2.0
#: Turner 2021: chuỗi tổng < 12 điểm thì OLS được ưa hơn REML ⇒ bộ tính vẫn tính nhưng gắn cảnh báo.
SO_DIEM_TONG_CANH_BAO = 12
SO_LAN_MAC_DINH = 2000
HAT_MAC_DINH = 20261204
GIOI_HAN_RHO = 0.99
N_SAU_TOI_DA = 600
#: Số chuỗi mỗi khối vector hoá (giới hạn bộ nhớ R × n × 4).
KHOI_MO_PHONG = 500
#: Số luồng chạy các khối mô phỏng cùng lúc. Chuỗi sai số sinh một lần trước khi chia khối, mỗi khối tính riêng và ghép
#: lại đúng thứ tự ⇒ số ra trùng từng bit với một luồng (26/12/2026: kịch bản giả lập dùng bộ tính này từng chạy 36
#: phút trên máy GitHub, trần 40; bảng độ nhạy của G3 mô phỏng khoảng 60 lượt).
SO_LUONG_MO_PHONG = max(1, min(4, os.cpu_count() or 1))


def _np():
    import numpy as np  # noqa: PLC0415 — nạp trễ: bộ tính khác của co_mau_bien_the không cần numpy

    return np


def ma_tran_thiet_ke(n_truoc: int, n_sau: int):
    """X (n × 4): hằng số, thời gian t, X_t (sau can thiệp), (t − t₁)·X_t với t₁ = n_truoc + 1."""
    np = _np()
    if n_truoc < SO_DIEM_TOI_THIEU_MOI_GIAI_DOAN or n_sau < SO_DIEM_TOI_THIEU_MOI_GIAI_DOAN:
        raise ValueError(f"cần ≥ {SO_DIEM_TOI_THIEU_MOI_GIAI_DOAN} điểm mỗi giai đoạn (EPOC)")
    t = np.arange(1, n_truoc + n_sau + 1, dtype=float)
    x = (t > n_truoc).astype(float)
    return np.column_stack([np.ones_like(t), t, x, (t - (n_truoc + 1)) * x])


#: Lưới thô tìm ρ (bước ≈ 0,05) rồi lát cắt vàng trong ô quanh cực tiểu lưới — tìm toàn cục trên (−0,99; 0,99): hồ sơ
#: REML có thể nhiều cực trị ở chuỗi ngắn; Brent một khoảng (scipy «bounded») đo được kẹt ở cực trị địa phương có
#: −2l cao hơn ở 12/1.200 chuỗi ngắn (n ≤ 24), lưới + lát cắt vàng tìm được −2l thấp hơn ở cả 12.
SO_LUOI_RHO = 41
SO_VONG_VANG = 48
_PHI = (math.sqrt(5) - 1) / 2


def _xs(X, rho):
    """Xs (R, n, k) — biến đổi Prais–Winsten theo ρ của từng chuỗi (hàng đầu nhân √(1 − ρ²))."""
    np = _np()
    c = np.sqrt(1 - rho ** 2)[:, None, None]
    dau = c * X[None, :1, :]
    sau = X[None, 1:, :] - rho[:, None, None] * X[None, :-1, :]
    return np.concatenate([dau, sau], axis=1)


def _ys(Y, rho):
    np = _np()
    c = np.sqrt(1 - rho ** 2)[:, None]
    return np.concatenate([c * Y[:, :1], Y[:, 1:] - rho[:, None] * Y[:, :-1]], axis=1)


def _rss(X, Y, rho):
    np = _np()
    Xs, ys = _xs(X, rho), _ys(Y, rho)
    XtX = np.einsum("rni,rnj->rij", Xs, Xs)
    Xty = np.einsum("rni,rn->ri", Xs, ys)
    b = np.linalg.solve(XtX, Xty[..., None])[..., 0]
    r = ys - np.einsum("rni,ri->rn", Xs, b)
    return np.einsum("rn,rn->r", r, r), XtX, b


def _ho_so(X, Y, rho):
    np = _np()
    n, k = X.shape
    rss, XtX, _ = _rss(X, Y, rho)
    return (n - k) * np.log(rss / (n - k)) - np.log(1 - rho ** 2) + np.linalg.slogdet(XtX)[1]


def _m2ll(X, Y, ls2, z):
    np = _np()
    n, k = X.shape
    rho = np.tanh(z)
    rss, XtX, _ = _rss(X, Y, rho)
    return (n - k) * ls2 - np.log(1 - rho ** 2) + np.linalg.slogdet(XtX)[1] + rss / np.exp(ls2)


def _var_c(X, ls2, z, c):
    np = _np()
    rho = np.tanh(z)
    Xs = _xs(X, rho)
    XtX = np.einsum("rni,rnj->rij", Xs, Xs)
    sol = np.linalg.solve(XtX, np.broadcast_to(c, (len(rho), len(c)))[..., None])[..., 0]
    return np.exp(ls2) * (sol @ c)


def reml_ar1_nhieu(X, Y, c, h: float = 1e-4, so_luoi: int = SO_LUOI_RHO, so_vong: int = SO_VONG_VANG):
    """{uoc, se, df, df_tho, rho, s2, b} dạng mảng (R,) cho R chuỗi Y (R, n) cùng ma trận thiết kế X: ρ cực tiểu hồ sơ
    −2l_R trên lưới thô rồi lát cắt vàng trong ô hai bên điểm lưới tốt nhất; Satterthwaite bằng sai phân trung tâm."""
    np = _np()
    R = Y.shape[0]
    n, k = X.shape
    luoi = np.linspace(-GIOI_HAN_RHO, GIOI_HAN_RHO, so_luoi)
    gt = np.stack([_ho_so(X, Y, np.full(R, r)) for r in luoi], axis=1)
    i = np.argmin(gt, axis=1)
    a = luoi[np.maximum(i - 1, 0)]
    b = luoi[np.minimum(i + 1, so_luoi - 1)]
    x1, x2 = b - _PHI * (b - a), a + _PHI * (b - a)
    f1, f2 = _ho_so(X, Y, x1), _ho_so(X, Y, x2)
    for _ in range(so_vong):  # mỗi vòng MỘT lần tính hồ sơ cho cả R chuỗi
        trai = f1 < f2
        a, b = np.where(trai, a, x1), np.where(trai, x2, b)
        x_moi = np.where(trai, b - _PHI * (b - a), a + _PHI * (b - a))
        f_moi = _ho_so(X, Y, x_moi)
        x1, x2 = np.where(trai, x_moi, x2), np.where(trai, x1, x_moi)
        f1, f2 = np.where(trai, f_moi, f2), np.where(trai, f1, f_moi)
    rho = (a + b) / 2
    rss, _, bb = _rss(X, Y, rho)
    s2 = rss / (n - k)
    ls2, z = np.log(s2), np.arctanh(rho)
    H = np.empty((R, 2, 2))
    e = [(h, 0.0), (0.0, h)]
    for p in range(2):
        for q in range(2):
            def f(sp, sq):
                return _m2ll(X, Y, ls2 + sp * e[p][0] + sq * e[q][0], z + sp * e[p][1] + sq * e[q][1])
            H[:, p, q] = (f(1, 1) - f(1, -1) - f(-1, 1) + f(-1, -1)) / (4 * h * h)
    v = _var_c(X, ls2, z, c)
    g = np.stack([(_var_c(X, ls2 + e[p][0], z + e[p][1], c) - _var_c(X, ls2 - e[p][0], z - e[p][1], c)) / (2 * h)
                  for p in range(2)], axis=1)
    with np.errstate(all="ignore"):  # nghịch đảo 2×2 dạng đóng: Hessian suy biến ở biên ρ ⇒ nan ⇒ sàn df, không ném lỗi
        det = H[:, 0, 0] * H[:, 1, 1] - H[:, 0, 1] * H[:, 1, 0]
        q = (H[:, 1, 1] * g[:, 0] ** 2 - (H[:, 0, 1] + H[:, 1, 0]) * g[:, 0] * g[:, 1]
             + H[:, 0, 0] * g[:, 1] ** 2) / det
        mau = 2 * q  # gᵀ(H/2)⁻¹g
        df_tho = np.where(np.isfinite(mau) & (mau > 0), 2 * v * v / mau, np.nan)
    df = np.where(np.isfinite(df_tho), np.maximum(df_tho, SAN_DF), SAN_DF)
    return {"uoc": bb @ c, "se": np.sqrt(v), "df": df, "df_tho": df_tho, "rho": rho, "s2": s2, "b": bb}


def uoc_luong_reml_ar1(X, y, c, h: float = 1e-4) -> Dict[str, Any]:
    """{uoc, se, df, df_tho, rho, sigma2_doi_moi, b} cho tương phản c'β của MỘT chuỗi — cùng hàm vector hoá mà mô phỏng
    lực dùng (một nguồn sự thật). `df` có sàn SAN_DF (Turner 2021 thay df < 2 bằng 2); `df_tho` giữ giá trị chưa
    chặn."""
    np = _np()
    y = np.asarray(y, dtype=float)
    r = reml_ar1_nhieu(X, y[None, :], np.asarray(c, dtype=float), h)
    return {"uoc": float(r["uoc"][0]), "se": float(r["se"][0]), "df": float(r["df"][0]),
            "df_tho": float(r["df_tho"][0]), "rho": float(r["rho"][0]), "sigma2_doi_moi": float(r["s2"][0]),
            "b": [float(x) for x in r["b"][0]]}


def _sai_so_ar1(rng, so_lan: int, n: int, rho: float, sd: float):
    np = _np()
    u = rng.standard_normal((so_lan, n)) * sd
    e = np.empty((so_lan, n))
    e[:, 0] = u[:, 0] / math.sqrt(1 - rho ** 2)
    for i in range(1, n):
        e[:, i] = rho * e[:, i - 1] + u[:, i]
    return e


@lru_cache(maxsize=256)
def luc_mo_phong(n_truoc: int, n_sau: int, sd: float, rho: float, muc: float = 0.0, doc: float = 0.0,
                 he_so: str = "muc", alpha: float = 0.05, so_lan: int = SO_LAN_MAC_DINH,
                 hat: int = HAT_MAC_DINH) -> Dict[str, Any]:
    """Lực mô phỏng (REML-AR(1)-Satterthwaite) cho β2 («muc») hoặc β3 («doc») + sai lầm loại I thực nghiệm trên CÙNG
    bộ sai số (số ngẫu nhiên chung, hạt cố định ⇒ tất định). `sd` = độ lệch chuẩn của sai số đổi mới u_t.

    `luc` là lực BẢO THỦ (hiệu chỉnh kích thước): bác H0 khi p < min(α, p*), p* = phân vị α của p dưới H0 mô phỏng.
    Khi kiểm định danh nghĩa giữ đúng α (alpha_thuc ≤ α) thì p* ≥ α ⇒ `luc` = lực danh nghĩa; khi nó phóng khoáng thì
    `luc` không đếm phần bác bỏ do sai lầm loại I dư. Vì sao (04/12/2026): Turner 2021 (PMID 34454418) — độ phủ KTC dưới
    danh nghĩa làm lực gây hiểu lầm; đo: 12 điểm trước + 3 điểm sau, thay đổi mức 3,5σ ⇒ lực danh nghĩa 80,4 % nhưng sai
    lầm loại I 7,5 % (2000 chuỗi). Sai lầm loại I thực nghiệm DAO ĐỘNG không đơn điệu quanh 6–7 % theo số điểm sau (10
    điểm 5,9 % · 12 điểm 6,7 % · 14 điểm 5,6 %) ⇒ không dùng làm điều kiện cứng của phép tìm (chia đôi sẽ cho kết quả
    tuỳ tiện); lực bảo thủ thì tăng theo số điểm. `luc_danh_nghia` giữ để đối chiếu."""
    np = _np()
    from scipy import stats  # noqa: PLC0415

    if he_so not in ("muc", "doc"):
        raise ValueError("he_so phải là «muc» (thay đổi mức) hoặc «doc» (thay đổi độ dốc)")
    if sd <= 0 or not -GIOI_HAN_RHO < rho < GIOI_HAN_RHO or not 0 < alpha < 1 or so_lan < 100:
        raise ValueError("sd > 0, |rho| < 0,99, 0 < alpha < 1, so_lan ≥ 100")
    X = ma_tran_thiet_ke(n_truoc, n_sau)
    c = np.array([0.0, 0.0, 1.0, 0.0]) if he_so == "muc" else np.array([0.0, 0.0, 0.0, 1.0])
    e = _sai_so_ar1(np.random.default_rng(hat), so_lan, n_truoc + n_sau, rho, sd)
    tin_hieu = X @ np.array([0.0, 0.0, muc, doc])
    cac_khoi = [e[dau:dau + KHOI_MO_PHONG] for dau in range(0, so_lan, KHOI_MO_PHONG)]

    def p_hai_phia(Y):
        r = reml_ar1_nhieu(X, Y, c)
        return 2 * stats.t.sf(np.abs(r["uoc"] / r["se"]), r["df"])  # p < α ⇔ |t| > t_{1−α/2, df}

    with ThreadPoolExecutor(SO_LUONG_MO_PHONG) as ex:
        ps = list(ex.map(p_hai_phia, [k + tin_hieu for k in cac_khoi] + cac_khoi))
    p1, p0 = np.concatenate(ps[:len(cac_khoi)]), np.concatenate(ps[len(cac_khoi):])
    p_sao = float(np.sort(p0)[int(math.floor(alpha * so_lan))])  # đúng ⌊α·R⌋ giá trị p dưới H0 nhỏ hơn p*
    nguong = min(alpha, p_sao)
    luc = float(np.mean(p1 < nguong))
    return {"n_truoc": n_truoc, "n_sau": n_sau, "luc": luc, "luc_danh_nghia": float(np.mean(p1 < alpha)),
            "alpha_thuc": float(np.mean(p0 < alpha)), "hieu_chinh_kich_thuoc": nguong < alpha,
            "mc_se_luc": math.sqrt(max(luc * (1 - luc), 1e-12) / so_lan), "so_lan": so_lan, "hat": hat}


def _luc_giai_tich(n_truoc: int, n_sau: int, sd: float, rho: float, delta: float, he_so: str,
                   alpha: float) -> float:
    """Lực khi BIẾT ρ (GLS, t không trung tâm bậc tự do n − 4) — chỉ để chọn điểm bắt đầu tìm và đo trần lực; thường
    cao hơn lực mô phỏng (ρ phải ước lượng) nhưng không bảo đảm (Satterthwaite có thể phóng khoáng ở chuỗi ngắn)."""
    np = _np()
    from scipy import stats  # noqa: PLC0415

    X = ma_tran_thiet_ke(n_truoc, n_sau)
    n = len(X)
    Xs = _xs(X, np.array([rho]))[0]  # GLS khi biết ρ = OLS trên biến đổi Prais–Winsten (V⁻¹ của AR(1) là ba đường chéo)
    cov = sd ** 2 * np.linalg.inv(Xs.T @ Xs)
    j = 2 if he_so == "muc" else 3
    ncp = abs(delta) / math.sqrt(cov[j, j])
    tc = stats.t.ppf(1 - alpha / 2, n - 4)
    return float(stats.nct.sf(tc, n - 4, ncp) + stats.nct.cdf(-tc, n - 4, ncp))


def _canh_bao(kq: Dict[str, Any], alpha: float) -> List[str]:
    """Cảnh báo kèm kết quả bộ tính (Turner 2021): chuỗi quá ngắn · sai lầm loại I thực nghiệm vượt ngưỡng."""
    ra: List[str] = []
    if kq["n_truoc"] + kq["n_sau"] < SO_DIEM_TONG_CANH_BAO:
        ra.append(f"chuỗi {kq['n_truoc'] + kq['n_sau']} điểm < {SO_DIEM_TONG_CANH_BAO}: Turner 2021 (PMID 34454418) "
                  "ưu tiên OLS cho chuỗi rất ngắn — REML-Satterthwaite có thể quá bảo thủ")
    if kq["alpha_thuc"] > NGUONG_ALPHA_THUC * alpha / 0.05:
        ra.append(f"kiểm định danh nghĩa của phân tích có sai lầm loại I thực nghiệm {_pt(kq['alpha_thuc'])} > "
                  f"{_pt(alpha, 0)} "
                  "(độ phủ KTC dưới danh nghĩa — Turner 2021): lực ở trên đã hiệu chỉnh kích thước nên không phóng "
                  "đại, nhưng p-giá trị/KTC của phân tích G6 vẫn hơi phóng khoáng — báo kèm, cân nhắc thêm điểm TRƯỚC "
                  "can thiệp")
    return ra


def _vn(x: float, so_le: int) -> str:
    """Số kiểu văn bản tiếng Việt (dấu phẩy thập phân) — thông điệp đi vào SAP §18/đề cương (K11)."""
    return f"{x:.{so_le}f}".replace(".", ",")


def _pt(x: float, so_le: int = 1) -> str:
    return _vn(100 * x, so_le) + "%"


def ly_do_chua_dat(kq: Dict[str, Any], luc: float, alpha: float) -> List[str]:
    """Vì sao một thiết kế (kết quả `luc_mo_phong`) CHƯA đạt — rỗng = đạt. Điều kiện định trước: lực BẢO THỦ (hiệu
    chỉnh kích thước — xem `luc_mo_phong`) ≥ `luc`. Một nguồn cho phép tìm số điểm tối thiểu và phép kiểm số điểm đã
    khai (co_mau_bien_the)."""
    if kq["luc"] >= luc:
        return []
    return [f"lực mô phỏng {_pt(kq['luc'])} < {_pt(luc, 0)}" + (
        f" (đã hiệu chỉnh kích thước: kiểm định danh nghĩa có sai lầm loại I thực nghiệm {_pt(kq['alpha_thuc'])} > α "
        f"{_pt(alpha, 0)}; lực danh nghĩa {_pt(kq['luc_danh_nghia'])} phóng đại — Turner 2021)"
        if kq.get("hieu_chinh_kich_thuoc") else "")]


def so_diem_sau_toi_thieu(n_truoc: int, sd: float, rho: float, muc: float = 0.0, doc: float = 0.0,
                          he_so: str = "muc", alpha: float = 0.05, luc: float = 0.80,
                          so_lan: int = SO_LAN_MAC_DINH, hat: int = HAT_MAC_DINH) -> Dict[str, Any]:
    """Số điểm SAU can thiệp nhỏ nhất (đã có `n_truoc` điểm trước) ĐẠT CHUẨN theo `ly_do_chua_dat`: lực MÔ PHỎNG bảo
    thủ (hiệu chỉnh kích thước) ≥ `luc`.

    Tìm: điểm lực khi biết ρ vừa đạt (luôn lạc quan hơn — chặn dưới) lùi 2 → nếu mô phỏng chưa đạt thì nhảy bước
    gấp đôi tới khi đạt → chia đôi khoảng. Mỗi lần mô phỏng dùng cùng hạt ⇒ tất định. Thay đổi MỨC có trần lực khi
    n_truoc ngắn (độ chính xác ngoại suy xu hướng trước không tăng theo số điểm sau) — không đạt trong N_SAU_TOI_DA
    ⇒ ValueError nêu trần lực và số điểm mỗi giai đoạn cần nếu chuỗi cân bằng."""
    delta = muc if he_so == "muc" else doc
    if delta == 0:
        raise ValueError("hiệu ứng cần phát hiện phải ≠ 0")
    if not 0 < luc < 1:
        raise ValueError("lực phải trong (0, 1)")
    m3 = SO_DIEM_TOI_THIEU_MOI_GIAI_DOAN
    if _luc_giai_tich(n_truoc, N_SAU_TOI_DA, sd, rho, delta, he_so, alpha) < luc:
        tran = _luc_giai_tich(n_truoc, N_SAU_TOI_DA, sd, rho, delta, he_so, alpha)
        k = m3
        while _luc_giai_tich(k, k, sd, rho, delta, he_so, alpha) < luc and k < N_SAU_TOI_DA:
            k += max(1, k // 8)
        goi_y = (f"; nếu chuỗi cân bằng cần ≥ {k} điểm MỖI giai đoạn (ước lượng khi biết ρ — số điểm theo mô phỏng "
                 "thường cần nhiều hơn)" if k < N_SAU_TOI_DA else "")
        raise ValueError(f"không đạt lực {luc:.0%} dù thêm {N_SAU_TOI_DA} điểm sau can thiệp: với {n_truoc} điểm "
                         f"trước, lực tối đa (khi biết ρ) chỉ ≈ {tran:.0%} — cần thêm điểm TRƯỚC can thiệp{goi_y}")
    lo, hi = m3, N_SAU_TOI_DA  # lực giải tích đạt tại hi
    while hi - lo > 1:
        giua = (lo + hi) // 2
        if _luc_giai_tich(n_truoc, giua, sd, rho, delta, he_so, alpha) >= luc:
            hi = giua
        else:
            lo = giua
    m = hi if _luc_giai_tich(n_truoc, m3, sd, rho, delta, he_so, alpha) < luc else m3
    m = max(m3, m - 2)

    def mp(k: int) -> Dict[str, Any]:
        return luc_mo_phong(n_truoc, k, sd, rho, muc, doc, he_so, alpha, so_lan, hat)

    def dat(k_q: Dict[str, Any]) -> bool:
        return not ly_do_chua_dat(k_q, luc, alpha)

    kq = mp(m)
    if not dat(kq):
        lo, buoc = m, 1
        while True:
            k = min(lo + buoc, N_SAU_TOI_DA)
            kq_k = mp(k)
            if dat(kq_k):
                hi, kq = k, kq_k
                break
            if k >= N_SAU_TOI_DA:
                raise ValueError(f"chưa đạt chuẩn tại {N_SAU_TOI_DA} điểm sau can thiệp: "
                                 + "; ".join(ly_do_chua_dat(kq_k, luc, alpha)))
            lo, buoc = k, buoc * 2
        while hi - lo > 1:
            giua = (lo + hi) // 2
            kq_g = mp(giua)
            if dat(kq_g):
                hi, kq = giua, kq_g
            else:
                lo = giua
    return {**kq, "canh_bao": _canh_bao(kq, alpha)}


def hoi_quy_phan_doan(y, n_truoc: int) -> Dict[str, Any]:
    """Phân tích G6: {muc, doc, doc_truoc, doc_sau, rho, sigma2_doi_moi, he_so, n_truoc, n_sau} — mỗi tương phản
    REML-AR(1) + Satterthwaite (sàn 2) + KTC 95%. «muc» = β2 (thay đổi mức ngay tại điểm sau can thiệp đầu tiên),
    «doc» = β3 (thay đổi độ dốc), «doc_truoc» = β1 (độ dốc trước can thiệp), «doc_sau» = β1 + β3 (độ dốc sau can
    thiệp); độ dốc tính trên MỘT khoảng đo. `he_so` = β̂ GLS đủ bốn hệ số (vẽ đường khớp và đường phản thực)."""
    np = _np()
    from scipy import stats  # noqa: PLC0415

    y = np.asarray(y, dtype=float)
    X = ma_tran_thiet_ke(n_truoc, len(y) - n_truoc)
    ra: Dict[str, Any] = {"n_truoc": n_truoc, "n_sau": len(y) - n_truoc}
    for ten, c in (("muc", [0.0, 0, 1, 0]), ("doc", [0.0, 0, 0, 1]), ("doc_truoc", [0.0, 1, 0, 0]),
                   ("doc_sau", [0.0, 1, 0, 1])):
        r = uoc_luong_reml_ar1(X, y, np.array(c))
        tc = float(stats.t.ppf(0.975, r["df"]))
        p = float(2 * stats.t.sf(abs(r["uoc"] / r["se"]), r["df"]))
        ra[ten] = {**{k: v for k, v in r.items() if k != "b"}, "CI_95": [r["uoc"] - tc * r["se"],
                                                                          r["uoc"] + tc * r["se"]], "p": p}
        ra |= {"rho": r["rho"], "sigma2_doi_moi": r["sigma2_doi_moi"], "he_so": r["b"]}
    return ra
