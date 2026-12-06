#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""mo_hinh_diem_xu_huong.py — phân tích ĐIỂM XU HƯỚNG bằng trọng số nghịch đảo xác suất điều trị (IPTW).

Vì sao (06/12/2026, phần B M3 của phương án (b) đánh giá cổng G6 — bác sĩ duyệt 05/12/2026): đề tài so sánh hai phác
đồ trên dữ liệu hồi cứu (không ngẫu nhiên) có nhiễu do chỉ định — nhóm được điều trị khác nhóm chứng về đặc điểm nền.
G1 khuyên «điểm xu hướng… nếu cần» nhưng G6 không có đường chạy: SAP §4 khai IPTW mà G6 chỉ chạy hồi quy thường.

Dữ liệu: MỘT dòng mỗi người — kết cục (`lien_tuc` số, hoặc `nhi_phan` 0/1), nhóm điều trị 0/1, ≥ 1 hiệp biến nền SỐ
(biến phân loại > 2 mức: SAP mã hoá biến giả trước).

Các bước (Austin & Stuart 2015, PMID 26238958):
  1. Điểm xu hướng e(x) = P(nhóm = 1 | x) bằng hồi quy logistic (Newton–Raphson, hằng số + mọi hiệp biến khai).
  2. Trọng số: ATE (hiệu ứng trung bình trên cả quần thể) w = T/e + (1 − T)/(1 − e); ATT (trên nhóm được điều trị)
     w = T + (1 − T)·e/(1 − e).
  3. Hiệu ứng = hệ số nhóm của GLM có trọng số chỉ gồm hằng số + nhóm (ước lượng biên): `lien_tuc` ⇒ hiệu trung bình
     (identity); `nhi_phan` ⇒ hiệu nguy cơ (identity — ước lượng chính, thang tuyệt đối), tỷ số nguy cơ (log-Poisson) và
     tỷ số chênh (logit). Sai số chuẩn SANDWICH HC0 (= R sandwich::sandwich(glm(…, weights = w)) = SPSS GENLIN
     /MODEL … SCALEWEIGHT=w /CRITERIA COVB=ROBUST); KTC 95% và p theo z. Sai số chuẩn coi trọng số là cố định, không
     tính bất định của việc ước lượng điểm xu hướng — với ATE cho KTC thận trọng (Lunceford & Davidian 2004, PMID
     15351954); với ATT không có bảo đảm đó.
  4. Cân bằng: hiệu chuẩn hoá (SMD) từng hiệp biến trước và sau trọng số — trung bình (tỷ lệ với biến 0/1) có trọng số,
     phương sai có trọng số Σw/((Σw)² − Σw²)·Σw(x − x̄)² (biến 0/1: p(1 − p)), mẫu số √((s₁² + s₀²)/2) (Austin & Stuart
     2015). |SMD| < 0,1 coi là cân bằng (Austin 2009, PMID 19757444).
  5. Chồng lấn (tính dương): khoảng điểm xu hướng chung của hai nhóm, số người nằm ngoài; cỡ mẫu hiệu dụng Kish
     (Σw)²/Σw² mỗi nhóm; trọng số lớn nhất.

Kiểm giả định (G6-AUTO-15): cân bằng sau trọng số (mọi |SMD| < 0,1); chồng lấn (thông tin).

Từ chối (TuChoi — không đoán): giá trị không phải số; nhóm không phải 0/1 hoặc chỉ một nhóm; kết cục nhị phân không
phải 0/1; không có hiệp biến; nhóm hoặc kết cục trùng hiệp biến; ma trận hiệp biến suy biến; mô hình điểm xu hướng phân
kỳ/không hội tụ (tách hoàn toàn — điểm xu hướng tiến tới 0 hoặc 1, vi phạm tính dương); ATE/ATT ngoài danh mục.
Tỷ số nguy cơ/tỷ số chênh không ước lượng được (một nhóm có tỷ lệ có trọng số 0 hoặc 1) ⇒ báo «không ước lượng», giữ
hiệu nguy cơ.

Kiểm chéo (phan_tich_thiet_ke_dac_thu, loại `diem_xu_huong`): R glm + sandwich (điểm xu hướng, hiệu ứng, SMD, cỡ mẫu
hiệu dụng); SPSS LOGISTIC REGRESSION (hệ số điểm xu hướng) + GENLIN SCALEWEIGHT/COVB=ROBUST (hiệu ứng). Đo 06/12/2026
trên 400 người (ATE/ATT × liên tục/nhị phân): khớp R tới 1e-13, SPSS tới 1e-12.

Ngoài phạm vi (từ chối hoặc ghi rõ, không tự chọn thay): GHÉP CẶP điểm xu hướng (MatchIt chưa có trên máy kiểm chéo —
SAP khai ghép cặp thì G6 không chạy thay bằng IPTW); phân tầng theo điểm xu hướng; trọng số chồng lấn/ổn định/cắt
tỉa; ước lượng kép vững (doubly robust); kết cục thời gian-đến-biến-cố có trọng số (Cox IPTW); điều trị > 2 nhóm.
Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import math
from typing import Any, Dict, List, Optional, Sequence

UOC_LUONG = ("ATE", "ATT")
KIEU_KET_CUC = ("lien_tuc", "nhi_phan")
#: Austin 2009 (PMID 19757444): |hiệu chuẩn hoá| < 0,1 coi là cân bằng
SMD_NGUONG = 0.1
#: hệ số mô hình điểm xu hướng vượt ngưỡng này coi là phân kỳ (tách hoàn toàn/gần hoàn toàn)
BETA_PHAN_KY = 25.0
Z975 = 1.959963984540054
#: hiệu ứng theo kiểu kết cục: (khoá, liên kết, nhãn)
HIEU_UNG = {"lien_tuc": (("md", "identity", "hiệu trung bình"),),
            "nhi_phan": (("rd", "identity", "hiệu nguy cơ"), ("rr", "log", "tỷ số nguy cơ"),
                         ("or", "logit", "tỷ số chênh"))}
NGUON = [
    "Austin PC, Stuart EA. Stat Med 2015;34:3661-79 (PMID 26238958, doi:10.1002/sim.6607) — IPTW: trọng số, chẩn đoán "
    "cân bằng, sai số chuẩn vững",
    "Austin PC. Stat Med 2009;28:3083-107 (PMID 19757444, doi:10.1002/sim.3697) — hiệu chuẩn hoá, ngưỡng 0,1",
    "Lunceford JK, Davidian M. Stat Med 2004;23:2937-60 (PMID 15351954, doi:10.1002/sim.1903) — sai số chuẩn IPTW "
    "bỏ qua việc ước lượng điểm xu hướng là thận trọng với ATE",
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
        raise TuChoi(f"điểm xu hướng — dòng {i}: «{ten}» phải là số ({e})") from e
    if not math.isfinite(x):
        raise TuChoi(f"điểm xu hướng — dòng {i}: «{ten}» không hữu hạn")
    return x


def chuan_bi(hang: List[Dict[str, Any]], outcome: str, nhom: str, hiep_bien: Sequence[str],
             kieu_ket_cuc: str) -> Dict[str, Any]:
    """Mảng kết cục y, nhóm t, ma trận hiệp biến Z + kiểm hợp lệ."""
    np = _np()
    hb = list(hiep_bien or [])
    if not hb:
        raise TuChoi("điểm xu hướng — cần ít nhất một hiệp biến nền (covariates) cho mô hình điểm xu hướng")
    for ten, vai in ((nhom, "nhóm"), (outcome, "kết cục")):
        if ten in hb:
            raise TuChoi(f"điểm xu hướng — «{ten}» vừa là {vai} vừa là hiệp biến")
    if outcome == nhom:
        raise TuChoi(f"điểm xu hướng — «{nhom}» vừa là nhóm vừa là kết cục")
    if len(set(hb)) != len(hb):
        raise TuChoi("điểm xu hướng — hiệp biến khai trùng")
    y, t, Z = [], [], []
    for i, r in enumerate(hang, 1):
        g = _so(r[nhom], nhom, i)
        if g not in (0.0, 1.0):
            raise TuChoi(f"điểm xu hướng — «{nhom}» phải là 0 hoặc 1; dòng {i} = {g:g}")
        yi = _so(r[outcome], outcome, i)
        if kieu_ket_cuc == "nhi_phan" and yi not in (0.0, 1.0):
            raise TuChoi(f"điểm xu hướng — kết cục nhị phân «{outcome}» phải là 0 hoặc 1; dòng {i} = {yi:g}")
        y.append(yi)
        t.append(g)
        Z.append([_so(r[c], c, i) for c in hb])
    if not t:
        raise TuChoi("điểm xu hướng — không có dòng dữ liệu")
    y, t, Z = np.array(y), np.array(t), np.array(Z, float)
    n_nhom = {"0": int((t == 0).sum()), "1": int((t == 1).sum())}
    if min(n_nhom.values()) == 0:
        raise TuChoi(f"điểm xu hướng — «{nhom}» chỉ có một nhóm ({n_nhom})")
    if np.linalg.matrix_rank(np.column_stack([np.ones(len(t)), Z])) < Z.shape[1] + 1:
        raise TuChoi("điểm xu hướng — ma trận hiệp biến suy biến (hiệp biến hằng hoặc tổ hợp tuyến tính của nhau)")
    return {"y": y, "t": t, "Z": Z, "hiep_bien": hb, "n_nhom": n_nhom}


# ─────────────────────────────── mô hình ───────────────────────────────
def khop_diem_xu_huong(Z, t) -> Dict[str, Any]:
    """Hồi quy logistic t ~ 1 + Z (Newton–Raphson). Trả β̂, phương sai dựa mô hình, điểm xu hướng."""
    np = _np()
    X = np.column_stack([np.ones(len(t)), Z])
    b = np.zeros(X.shape[1])
    buoc = np.full(X.shape[1], np.inf)
    for _ in range(100):
        eta = X @ b
        if np.max(np.abs(eta)) > 700:
            raise TuChoi("điểm xu hướng — mô hình phân kỳ (exp tràn số): tách hoàn toàn, điểm xu hướng tiến tới 0/1 "
                         "(vi phạm tính dương)")
        p = 1.0 / (1.0 + np.exp(-eta))
        info = (X * (p * (1 - p))[:, None]).T @ X
        try:
            buoc = np.linalg.solve(info, X.T @ (t - p))
        except np.linalg.LinAlgError as e:
            raise TuChoi("điểm xu hướng — ma trận thông tin suy biến (tách hoàn toàn)") from e
        b = b + buoc
        if not np.all(np.isfinite(b)) or np.max(np.abs(b)) > BETA_PHAN_KY:
            raise TuChoi("điểm xu hướng — hệ số phân kỳ: tách hoàn toàn hoặc gần hoàn toàn, điểm xu hướng tiến tới "
                         "0/1 (vi phạm tính dương)")
        if np.max(np.abs(buoc)) < 1e-12:
            break
    if np.max(np.abs(buoc)) > 1e-8:
        raise TuChoi("điểm xu hướng — Newton–Raphson không hội tụ sau 100 vòng")
    p = 1.0 / (1.0 + np.exp(-(X @ b)))
    if p.min() <= 0.0 or p.max() >= 1.0:
        raise TuChoi("điểm xu hướng — điểm xu hướng bằng đúng 0 hoặc 1 (vi phạm tính dương)")
    info = (X * (p * (1 - p))[:, None]).T @ X
    return {"beta": b, "var": np.linalg.inv(info), "ps": p}


def trong_so(t, ps, uoc_luong: str):
    np = _np()
    if uoc_luong == "ATE":
        return np.where(t == 1, 1.0 / ps, 1.0 / (1.0 - ps))
    return np.where(t == 1, 1.0, ps / (1.0 - ps))


def _mu(eta, lien_ket: str):
    np = _np()
    if lien_ket == "identity":
        return eta, np.ones_like(eta), np.ones_like(eta)
    if lien_ket == "log":
        mu = np.exp(eta)
        return mu, mu, mu
    mu = 1.0 / (1.0 + np.exp(-eta))
    return mu, mu * (1 - mu), mu * (1 - mu)


def glm_co_trong_so(t, y, w, lien_ket: str) -> Dict[str, float]:
    """GLM có trọng số y ~ 1 + t (tựa khả năng: Gauss/Poisson/nhị thức), IRLS; trả hệ số nhóm + sai số chuẩn sandwich
    HC0 = B·(Σ sᵢsᵢᵀ)·B, B = nghịch đảo thông tin có trọng số, sᵢ = wᵢ(yᵢ − μᵢ)μ′ᵢ/V(μᵢ)·xᵢ."""
    np = _np()
    X = np.column_stack([np.ones(len(t)), t])
    b = np.zeros(2)
    if lien_ket == "log":
        b[0] = math.log(float(np.average(y, weights=w)))
    elif lien_ket == "logit":
        p0 = float(np.average(y, weights=w))
        b[0] = math.log(p0 / (1 - p0))
    buoc = np.full(2, np.inf)
    for _ in range(200):
        mu, dmu, V = _mu(X @ b, lien_ket)
        info = (X * (w * dmu ** 2 / V)[:, None]).T @ X
        buoc = np.linalg.solve(info, X.T @ (w * (y - mu) * dmu / V))
        b = b + buoc
        if not np.all(np.isfinite(b)):
            raise TuChoi(f"điểm xu hướng — GLM ({lien_ket}) phân kỳ")
        if np.max(np.abs(buoc)) < 1e-12:
            break
    if np.max(np.abs(buoc)) > 1e-8:
        raise TuChoi(f"điểm xu hướng — GLM ({lien_ket}) không hội tụ")
    mu, dmu, V = _mu(X @ b, lien_ket)
    B = np.linalg.inv((X * (w * dmu ** 2 / V)[:, None]).T @ X)
    s = X * (w * (y - mu) * dmu / V)[:, None]
    Vs = B @ (s.T @ s) @ B
    return {"uoc": float(b[1]), "se": float(math.sqrt(Vs[1, 1]))}


def smd(x, t, w) -> float:
    """Hiệu chuẩn hoá có trọng số (Austin & Stuart 2015): biến 0/1 dùng p(1 − p), biến liên tục dùng phương sai có
    trọng số Σw/((Σw)² − Σw²)·Σw(x − x̄)². Mẫu số 0 (hằng trong cả hai nhóm) ⇒ 0."""
    np = _np()
    nhi = bool(np.all((x == 0) | (x == 1)))

    def tb_pv(m):
        xx, ww = x[m], w[m]
        mu = float(np.sum(ww * xx) / np.sum(ww))
        if nhi:
            return mu, mu * (1 - mu)
        sw, sw2 = float(np.sum(ww)), float(np.sum(ww ** 2))
        mau = sw * sw - sw2
        return mu, (sw / mau * float(np.sum(ww * (xx - mu) ** 2))) if mau > 0 else 0.0

    m1, v1 = tb_pv(t == 1)
    m0, v0 = tb_pv(t == 0)
    mau = math.sqrt((v1 + v0) / 2)
    return 0.0 if mau == 0 else (m1 - m0) / mau


def _hieu(uoc: float, se: float, mu_mu: bool) -> Dict[str, Any]:
    from scipy import stats  # noqa: PLC0415

    z = uoc / se
    ra = {"uoc": uoc, "se": se, "z": z, "p": float(2 * stats.norm.sf(abs(z))),
          "ci_95": [uoc - Z975 * se, uoc + Z975 * se]}
    if mu_mu:  # thang log ⇒ tỷ số
        ra |= {"ty_so": math.exp(uoc), "ty_so_ci_95": [math.exp(uoc - Z975 * se), math.exp(uoc + Z975 * se)]}
    return ra


# ─────────────────────────────── phân tích ───────────────────────────────
def phan_tich(hang: List[Dict[str, Any]], outcome: str, nhom: str, hiep_bien: Sequence[str],
              kieu_ket_cuc: Optional[str] = None, uoc_luong: Optional[str] = None) -> Dict[str, Any]:
    """Phân tích IPTW (xem docstring mô-đun). Trả kết quả đầy đủ cho tóm tắt G6 + bảng kết quả."""
    np = _np()
    kieu_ket_cuc = kieu_ket_cuc or "lien_tuc"
    uoc_luong = uoc_luong or "ATE"
    if kieu_ket_cuc not in KIEU_KET_CUC:
        raise TuChoi(f"điểm xu hướng — kieu_ket_cuc phải thuộc {KIEU_KET_CUC}")
    if uoc_luong not in UOC_LUONG:
        raise TuChoi(f"điểm xu hướng — uoc_luong phải thuộc {UOC_LUONG}")
    d = chuan_bi(hang, outcome, nhom, hiep_bien, kieu_ket_cuc)
    y, t, Z, hb = d["y"], d["t"], d["Z"], d["hiep_bien"]
    canh_bao: List[str] = []
    ps_m = khop_diem_xu_huong(Z, t)
    ps = ps_m["ps"]
    w = trong_so(t, ps, uoc_luong)
    from scipy import stats  # noqa: PLC0415

    he_so_ps = {}
    for k, ten in enumerate(["hang_so", *hb]):
        b, s = float(ps_m["beta"][k]), float(math.sqrt(ps_m["var"][k, k]))
        he_so_ps[ten] = {"uoc": b, "se": s, "p": float(2 * stats.norm.sf(abs(b / s)))}
    # chồng lấn: khoảng điểm xu hướng chung [max(min), min(max)]
    pmin = {g: float(ps[t == float(g)].min()) for g in ("0", "1")}
    pmax = {g: float(ps[t == float(g)].max()) for g in ("0", "1")}
    lo, hi = max(pmin.values()), min(pmax.values())
    ngoai = int(((ps < lo) | (ps > hi)).sum())
    if ngoai:
        canh_bao.append(f"{ngoai} người có điểm xu hướng ngoài khoảng chung của hai nhóm [{_vn(lo)}; {_vn(hi)}] — tính "
                        "dương (positivity) có thể bị vi phạm; trọng số của họ dựa vào ngoại suy của mô hình")
    ess = {g: float(w[t == float(g)].sum() ** 2 / (w[t == float(g)] ** 2).sum()) for g in ("0", "1")}
    can_bang = [{"bien": c, "nhi_phan": bool(np.all((Z[:, j] == 0) | (Z[:, j] == 1))),
                 "smd_truoc": smd(Z[:, j], t, np.ones(len(t))), "smd_sau": smd(Z[:, j], t, w)}
                for j, c in enumerate(hb)]
    smd_max = max(abs(x["smd_sau"]) for x in can_bang)
    lech = [x["bien"] for x in can_bang if abs(x["smd_sau"]) >= SMD_NGUONG]
    if lech:
        canh_bao.append(f"sau trọng số còn {len(lech)} hiệp biến chưa cân bằng (|SMD| ≥ {_vn(SMD_NGUONG, 1)}): "
                        f"{', '.join(lech)} — mô hình điểm xu hướng cần đặc tả lại theo SAP (tương tác, bậc hai); "
                        "bộ máy không tự đổi mô hình (Austin & Stuart 2015)")
    tb = {g: float(np.average(y[t == float(g)], weights=w[t == float(g)])) for g in ("0", "1")}
    # 06/12/2026 (trọn vòng thuan_tap_diem_xu_huong): kết cục THÔ (chưa trọng số) theo nhóm — STROBE 15 đòi số biến cố
    # theo nhóm, 16a đòi kèm ước lượng chưa hiệu chỉnh; bản thảo G7 chỉ được chép số từ tóm tắt G6 nên bộ máy phải ghi
    if kieu_ket_cuc == "nhi_phan":
        tho = {g: {"n": int((t == float(g)).sum()), "bien_co": int(y[t == float(g)].sum()),
                   "ty_le": float(y[t == float(g)].mean())} for g in ("0", "1")}
    else:
        tho = {g: {"n": int((t == float(g)).sum()), "trung_binh": float(y[t == float(g)].mean()),
                   "do_lech_chuan": float(y[t == float(g)].std(ddof=1)) if (t == float(g)).sum() > 1 else None}
               for g in ("0", "1")}
    hieu_qua: Dict[str, Any] = {}
    ly_do: Dict[str, str] = {}
    for khoa, lien_ket, _nhan in HIEU_UNG[kieu_ket_cuc]:
        if lien_ket in ("log", "logit") and min(tb.values()) <= 0:
            ly_do[khoa] = "một nhóm có tỷ lệ có trọng số bằng 0"
            continue
        if lien_ket == "logit" and max(tb.values()) >= 1:
            ly_do[khoa] = "một nhóm có tỷ lệ có trọng số bằng 1"
            continue
        try:
            g_ = glm_co_trong_so(t, y, w, lien_ket)
        except TuChoi as e:
            ly_do[khoa] = str(e)
            continue
        hieu_qua[khoa] = _hieu(g_["uoc"], g_["se"], lien_ket != "identity")
    for khoa, ld in ly_do.items():
        hieu_qua[khoa] = None
        canh_bao.append(f"{dict((k, n) for k, _l, n in HIEU_UNG[kieu_ket_cuc])[khoa]} không ước lượng được ({ld})")
    chinh = HIEU_UNG[kieu_ket_cuc][0][0]
    return {
        "cot": {"outcome": outcome, "nhom": nhom, "hiep_bien": hb}, "kieu_ket_cuc": kieu_ket_cuc,
        "uoc_luong": uoc_luong, "n": int(len(t)), "n_nhom": d["n_nhom"],
        "mo_hinh_ps": he_so_ps,
        "diem_xu_huong": {"min": pmin, "max": pmax, "khoang_chung": [lo, hi], "ngoai_khoang": ngoai},
        "trong_so": {"max": float(w.max()), "ess": ess},
        "can_bang": can_bang, "smd_max_sau": smd_max, "smd_nguong": SMD_NGUONG,
        "ket_cuc_co_trong_so": tb, "ket_cuc_tho": tho,
        "hieu_qua": hieu_qua, "ly_do_khong_uoc_luong": ly_do, "uoc_luong_chinh": chinh,
        "nguon": list(NGUON), "canh_bao": canh_bao,
        "phuong_phap": (f"IPTW ({uoc_luong}) — điểm xu hướng bằng hồi quy logistic; GLM có trọng số chỉ gồm nhóm "
                        "(ước lượng biên); sai số chuẩn sandwich HC0 coi trọng số là cố định; KTC 95% và p theo z; "
                        "cân bằng bằng hiệu chuẩn hoá có trọng số (ngưỡng 0,1)")}


def so_doi_chieu(kq: Dict[str, Any]) -> Dict[str, float]:
    """Đại lượng so với R/SPSS (cùng khoá ở kịch bản R và bộ đọc OXML của SPSS) — MỘT nguồn tên khoá.
    ps_<hệ số>_uoc/_se mô hình điểm xu hướng · md|rd|rr|or_uoc/_se hiệu ứng (rr/or thang log) ·
    smd_truoc_/smd_sau_<biến> · ess_0/ess_1."""
    ra: Dict[str, float] = {"n": kq["n"]}
    for ten, h in kq["mo_hinh_ps"].items():
        ra |= {f"ps_{ten}_uoc": h["uoc"], f"ps_{ten}_se": h["se"]}
    for khoa, h in kq["hieu_qua"].items():
        if h is not None:
            ra |= {f"{khoa}_uoc": h["uoc"], f"{khoa}_se": h["se"]}
    for x in kq["can_bang"]:
        ra |= {f"smd_truoc_{x['bien']}": x["smd_truoc"], f"smd_sau_{x['bien']}": x["smd_sau"]}
    ra |= {f"ess_{g}": v for g, v in kq["trong_so"]["ess"].items()}
    return ra
