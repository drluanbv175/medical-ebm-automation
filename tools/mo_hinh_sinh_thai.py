#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""mo_hinh_sinh_thai.py — phân tích NGHIÊN CỨU SINH THÁI (đơn vị phân tích là KHU VỰC, dữ liệu gộp theo quần thể).

Vì sao (17/12/2026, loại 11/23 của phạm vi mọi loại nghiên cứu): nghiên cứu sinh thái so tỷ suất bệnh giữa các khu vực
(xã/phường, quận, tỉnh) theo MỨC phơi nhiễm của khu vực — đơn vị quan sát là nhóm, không phải người (Morgenstern 1995,
Annu Rev Public Health 16:61–81, PMID 7639884, doi:10.1146/annurev.pu.16.050195.000425). Mã chuỗi cắt ngang của G6 phân
tích theo NGƯỜI (tỷ lệ, hồi quy logistic/Poisson trên từng người) — không có đường cho số ca đếm theo khu vực với mẫu số
là số ca KỲ VỌNG (chuẩn hoá gián tiếp tuổi–giới).

Dữ liệu: MỘT dòng mỗi khu vực —
  kết cục     số ca quan sát O (nguyên ≥ 0) trong giai đoạn nghiên cứu;
  kỳ vọng     số ca kỳ vọng E (> 0) theo chuẩn hoá gián tiếp (người–năm theo tuổi–giới × tỷ suất chuẩn) — vào mô hình
              qua offset log E ⇒ hệ số là log tỷ số TỶ SUẤT chuẩn hoá (SMR) giữa các khu vực;
  phơi nhiễm  mức phơi nhiễm của khu vực (số, liên tục — vd % người dùng thuốc);
  hiệp biến   (tuỳ chọn) biến cấp khu vực (số).
Δ («delta», số > 0, khai ở SAP/G1) là đơn vị chênh phơi nhiễm để trình bày tỷ số tỷ suất.

Mô hình chính: hồi quy NHỊ THỨC ÂM NB2 liên kết log với offset log E — đúng thuật toán R MASS::glm.nb qua bộ máy
`mo_hinh_nhi_thuc_am` (θ hợp lý cực đại, β IRLS). Số ca theo khu vực gần như luôn QUÁ PHÂN TÁN (khác biệt giữa khu vực
ngoài phơi nhiễm và hiệp biến); Poisson thường cho KTC hẹp giả (Gardner, Mulvey & Shaw 1995, PMID 7501743). Ước lượng
chính = tỷ số tỷ suất cho mỗi Δ đơn vị phơi nhiễm = exp(Δ·β), KTC 95% Wald trên thang log; sai số chuẩn = nghịch đảo
thông tin Fisher của β tại θ̂ (= summary(glm.nb)).
Báo kèm: θ và α = 1/θ; kiểm định tỷ số hợp lý nhị thức âm vs Poisson (α = 0 trên biên ⇒ p = ½·P(χ²₁ > LR)); phân tích
bổ sung QUASI-POISSON (β của Poisson, sai số chuẩn nhân √φ, φ = Pearson χ²/(n − p) — Gardner 1995); hệ số phóng đại
phương sai (VIF) của phơi nhiễm và hiệp biến = phần tử chéo của nghịch đảo ma trận tương quan (cảnh báo khi VIF ≥ 5 —
ngưỡng của khuôn SAP §5); SMR thô toàn bộ và theo TAM PHÂN VỊ phơi nhiễm (điểm cắt phân vị loại 7 — mặc định của R và
numpy), KTC 95% chính xác theo phân phối Poisson (liên hệ χ²); số khu vực trên mỗi tham số của mô hình (chỉ báo).
Có hiệp biến ⇒ báo thêm ước lượng THÔ (STROBE 2007 mục 16a): cùng nhị thức âm, offset log E, chỉ phơi nhiễm — tuổi–giới
vẫn chuẩn hoá qua số ca kỳ vọng; không hiệp biến ⇒ ước lượng chính đã là ước lượng thô (`tho` = None).

Lưu ý diễn giải (luôn báo — không phải lỗi dữ liệu): liên quan ở mức khu vực KHÔNG suy ra được liên quan ở mức cá thể
(ngụy biện sinh thái): nhiễu theo khu vực và sai lệch do gộp khiến hệ số sinh thái có thể khác — thậm chí ngược chiều —
hiệu ứng cá thể (Morgenstern 1995; Greenland & Robins 1994, Am J Epidemiol 139:747–60, PMID 8178788, doi:10.1093/
oxfordjournals.aje.a117069). Báo cáo nghiên cứu sinh thái thường bỏ qua điều này (Dufault & Klar 2011, Am J Epidemiol
174:1101–7, PMID 21940800, doi:10.1093/aje/kwr241).

Từ chối (TuChoi — không đoán): giá trị không phải số; số ca âm hoặc không nguyên; số ca kỳ vọng ≤ 0; Δ không phải
số > 0; vai trùng; tên hiệp biến trùng khoá dành riêng; phơi nhiễm không đổi giữa các khu vực; quá ít khu vực
(n − p < 2); ma trận thiết kế suy biến; mô hình nhị thức âm thoái hoá về Poisson (θ̂ → ∞ — SAP định trước phương án,
bộ máy không tự đổi mô hình); không hội tụ.

Kiểm chéo (phan_tich_thiet_ke_dac_thu, loại `sinh_thai`): R MASS::glm.nb + glm Poisson (log hợp lý) + glm quasipoisson
(β, SE, φ) + VIF bằng diag(solve(cor(X))) + SMR theo quantile(type = 7) — tính ĐỘC LẬP; SPSS GENLIN NEGBIN(MLE)
METHOD=NEWTON (β, α, sai số chuẩn theo thông tin QUAN SÁT đồng thời — như loại nhi_thuc_am) và GENLIN POISSON
SCALE=PEARSON (quasi-Poisson). GENLIN nhị thức âm nhận điểm khởi đầu INITIAL từ `khoi_dau_spss` (hằng số và α theo mô
men của mô hình chỉ có hằng số — không dùng nghiệm của bộ máy, nên kiểm chéo vẫn độc lập): khởi đầu mặc định α = 1 làm
Newton dừng sớm ở α sai. VIF, SMR, log hợp lý và sai số chuẩn glm.nb chỉ R kiểm.

Ngoài phạm vi (từ chối hoặc ghi rõ, không tự chọn thay): mô hình KHÔNG GIAN (tự tương quan giữa khu vực kề nhau — BYM,
CAR, I Moran); mô hình ĐA MỨC (cá thể lồng trong khu vực — hiệu ứng ngữ cảnh); chuỗi thời gian sinh thái (số ca theo
ngày/tháng của một khu vực — mô hình trễ phân phối); nhiều phơi nhiễm chính; phơi nhiễm phân loại.
Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence

Z975 = 1.959963984540054
#: VIF từ ngưỡng này trở lên ⇒ cảnh báo đa cộng tuyến (ngưỡng «VIF < 5 cho mọi biến» của khuôn SAP §5 run_g4_auto)
VIF_CANH_BAO = 5.0
#: khoá dành riêng của bảng hệ số (hiệp biến không được trùng)
KHOA_RIENG = ("hang_so", "phoi_nhiem")
NGUON = [
    "Morgenstern H. Annu Rev Public Health 1995;16:61-81 (PMID 7639884, doi:10.1146/annurev.pu.16.050195.000425) — "
    "nghiên cứu sinh thái trong dịch tễ học: khái niệm, nguyên lý và phương pháp (đa cộng tuyến, sai lệch sinh thái)",
    "Greenland S, Robins J. Am J Epidemiol 1994;139:747-60 (PMID 8178788, doi:10.1093/oxfordjournals.aje.a117069) — "
    "bình luận về nghiên cứu sinh thái: sai lệch, ngộ nhận và phản ví dụ",
    "Gardner W, Mulvey EP, Shaw EC. Psychol Bull 1995;118:392-404 (PMID 7501743, doi:10.1037/0033-2909.118.3.392) — "
    "Poisson, Poisson quá phân tán và nhị thức âm cho số đếm và tỷ suất",
]
LUU_Y_NGUY_BIEN = ("liên quan ở mức khu vực không suy ra được liên quan ở mức cá thể (ngụy biện sinh thái): nhiễu theo "
                   "khu vực và sai lệch do gộp có thể làm hệ số sinh thái khác, thậm chí ngược chiều, hiệu ứng cá thể "
                   "(Morgenstern 1995; Greenland & Robins 1994)")


class TuChoi(RuntimeError):
    """Dữ liệu/đặc tả không phân tích được đúng phương pháp — dừng, không đoán."""


def _np():
    import numpy as np  # noqa: PLC0415

    return np


def _so(v: Any, ten: str, i: int) -> float:
    try:
        x = float(v)
    except (TypeError, ValueError) as e:
        raise TuChoi(f"sinh thái — dòng {i}: «{ten}» = {v!r} không phải số ({e})") from e
    if not math.isfinite(x):
        raise TuChoi(f"sinh thái — dòng {i}: «{ten}» = {v!r} không hữu hạn")
    return x


def _delta(delta: Any) -> float:
    try:
        d = float(delta)
    except (TypeError, ValueError) as e:
        raise TuChoi(f"sinh thái — Δ (đơn vị chênh phơi nhiễm) phải là số > 0 ({e})") from e
    if not (math.isfinite(d) and d > 0):
        raise TuChoi(f"sinh thái — Δ (đơn vị chênh phơi nhiễm) = {delta!r} phải là số > 0")
    return d


# ─────────────────────────────── dữ liệu ───────────────────────────────
def chuan_bi(hang: List[Dict[str, Any]], outcome: str, ky_vong: str, phoi_nhiem: str,
             hiep_bien: Optional[Sequence[str]] = None) -> Dict[str, Any]:
    """y (số ca), E (kỳ vọng), x (phơi nhiễm), ma trận thiết kế X = [1, x, hiệp biến], offset log E."""
    np = _np()
    hb = [str(c) for c in (hiep_bien or [])]
    vai = [outcome, ky_vong, phoi_nhiem, *hb]
    if len(set(vai)) != len(vai):
        raise TuChoi(f"sinh thái — vai trùng cột: {vai} (số ca, kỳ vọng, phơi nhiễm, hiệp biến phải là các cột khác "
                     "nhau)")
    trung = [c for c in hb if c in KHOA_RIENG]
    if trung:
        raise TuChoi(f"sinh thái — tên hiệp biến trùng khoá dành riêng {KHOA_RIENG}: {trung}")
    y, E, x, H = [], [], [], []
    for i, r in enumerate(hang, 1):
        o = _so(r.get(outcome), outcome, i)
        if o < 0 or o != int(o):
            raise TuChoi(f"sinh thái — dòng {i}: số ca «{outcome}» = {r.get(outcome)!r} phải là số nguyên ≥ 0")
        e = _so(r.get(ky_vong), ky_vong, i)
        if e <= 0:
            raise TuChoi(f"sinh thái — dòng {i}: số ca kỳ vọng «{ky_vong}» = {e} phải > 0 (mẫu số của SMR)")
        y.append(o)
        E.append(e)
        x.append(_so(r.get(phoi_nhiem), phoi_nhiem, i))
        H.append([_so(r.get(c), c, i) for c in hb])
    n, p = len(y), 2 + len(hb)
    if n - p < 2:
        raise TuChoi(f"sinh thái — {n} khu vực cho {p} tham số (cần n − p ≥ 2 để ước lượng θ và φ)")
    y, E, x = np.array(y, float), np.array(E, float), np.array(x, float)
    if float(np.ptp(x)) == 0.0:
        raise TuChoi(f"sinh thái — phơi nhiễm «{phoi_nhiem}» không đổi giữa các khu vực: không ước lượng được hệ số")
    X = np.column_stack([np.ones(n), x, *(np.array(H, float).T if hb else [])])
    if np.linalg.matrix_rank(X) < X.shape[1]:
        raise TuChoi("sinh thái — ma trận thiết kế suy biến (phơi nhiễm/hiệp biến cộng tuyến hoàn toàn)")
    return {"y": y, "E": E, "x": x, "X": X, "off": np.log(E), "hiep_bien": hb, "ten": ["hang_so", "phoi_nhiem", *hb]}


def vif(X) -> Dict[str, float]:
    """VIF của từng cột dự báo (bỏ hằng số) = phần tử chéo của nghịch đảo ma trận tương quan (= 1/(1 − R²ⱼ) của hồi quy
    cột j theo các cột còn lại có hằng số). Một cột dự báo ⇒ VIF = 1."""
    np = _np()
    Z = X[:, 1:]
    if Z.shape[1] == 1:
        return {"0": 1.0}
    v = np.diag(np.linalg.inv(np.corrcoef(Z, rowvar=False)))
    return {str(k): float(v[k]) for k in range(Z.shape[1])}


def _smr(o: float, e: float) -> Dict[str, Any]:
    """SMR = O/E, KTC 95% chính xác theo Poisson của O (liên hệ χ²: O = 0 ⇒ cận dưới 0)."""
    from scipy.stats import chi2  # noqa: PLC0415

    duoi = 0.0 if o == 0 else float(chi2.ppf(0.025, 2 * o)) / 2 / e
    tren = float(chi2.ppf(0.975, 2 * o + 2)) / 2 / e
    return {"o": int(o), "e": float(e), "smr": o / e, "ci_95": [duoi, tren]}


def _bang_he_so(ten: Sequence[str], beta, var) -> Dict[str, Dict[str, Any]]:
    ra = {}
    for k, nm in enumerate(ten):
        b, s = float(beta[k]), float(math.sqrt(var[k, k]))
        z = b / s
        ra[nm] = {"uoc": b, "se": s, "z": z, "p": math.erfc(abs(z) / math.sqrt(2)),
                  "ci_95": [b - Z975 * s, b + Z975 * s]}
    return ra


def _rr(h: Mapping[str, Any], d: float) -> Dict[str, Any]:
    return {"uoc": math.exp(d * h["uoc"]), "ci_95": [math.exp(d * h["ci_95"][0]), math.exp(d * h["ci_95"][1])],
            "p": h["p"], "log_uoc": d * h["uoc"], "log_se": d * h["se"]}


# ─────────────────────────────── phân tích ───────────────────────────────
def phan_tich(hang: List[Dict[str, Any]], outcome: str, ky_vong: str, phoi_nhiem: str, delta: Any,
              hiep_bien: Optional[Sequence[str]] = None) -> Dict[str, Any]:
    """Phân tích sinh thái (xem docstring mô-đun). Trả kết quả đầy đủ cho tóm tắt G6 + bảng kết quả."""
    import mo_hinh_nhi_thuc_am as MNA  # noqa: PLC0415
    from scipy import stats  # noqa: PLC0415

    np = _np()
    d_ = _delta(delta)
    d = chuan_bi(hang, outcome, ky_vong, phoi_nhiem, hiep_bien)
    y, E, x, X, off, ten = d["y"], d["E"], d["x"], d["X"], d["off"], d["ten"]
    n, p = X.shape
    try:
        m = MNA.khop(y, X, off)
        _bp, info_p, mu_p = MNA.irls(X, y, off, None)
    except MNA.TuChoi as e:
        raise TuChoi("sinh thái — " + str(e)) from e
    he_so = _bang_he_so(ten, m["beta"], m["var"])
    th = m["theta"]
    se_qs = MNA.se_quan_sat_dong_thoi(y, X, m["mu"], th)
    canh_bao: List[str] = []
    # kiểm định tỷ số hợp lý nhị thức âm vs Poisson (α = 0 trên biên — trộn ½χ²₀ + ½χ²₁)
    ll_nb, ll_p = MNA._ll_nb(y, m["mu"], th), MNA._ll_poisson(y, mu_p)
    lr = max(0.0, 2 * (ll_nb - ll_p))
    p_lr = float(0.5 * stats.chi2.sf(lr, 1))
    if p_lr >= 0.05:
        canh_bao.append(f"kiểm định nhị thức âm so với Poisson không có ý nghĩa (LR = {lr:.2f}; p = {p_lr:.3f}) — quá "
                        "phân tán giữa khu vực nhỏ; nhị thức âm vẫn đúng (chứa Poisson), ước lượng gần Poisson")
    # phân tích bổ sung quasi-Poisson: β Poisson, SE × √φ, φ = Pearson χ² / (n − p)
    phi = float(np.sum((y - mu_p) ** 2 / mu_p)) / (n - p)
    qp = _bang_he_so(ten, _bp, np.linalg.inv(info_p) * phi)
    # VIF của phơi nhiễm và hiệp biến
    v_ = vif(X)
    vifs = {ten[1 + int(k)]: val for k, val in v_.items()}
    cao = {k: val for k, val in vifs.items() if val >= VIF_CANH_BAO}
    if cao:
        canh_bao.append("đa cộng tuyến: VIF ≥ " + f"{VIF_CANH_BAO:g} ở " + ", ".join(f"{k} ({val:.2f})"
                                                                                  for k, val in cao.items())
                        + " — sai số chuẩn của hệ số phình to; xử lý theo SAP §5")
    # SMR thô toàn bộ và theo tam phân vị phơi nhiễm (điểm cắt phân vị loại 7)
    q1, q2 = (float(v) for v in np.quantile(x, [1 / 3, 2 / 3]))
    nhom = np.where(x <= q1, 1, np.where(x <= q2, 2, 3))
    tam = {}
    for g in (1, 2, 3):
        s = nhom == g
        tam[str(g)] = {**_smr(float(y[s].sum()), float(E[s].sum())), "n": int(s.sum()),
                       "phoi_nhiem": [float(x[s].min()), float(x[s].max())] if s.any() else None}
    # STROBE 2007 mục 16a: ước lượng THÔ (không hiệp biến khu vực) đặt cạnh ước lượng hiệu chỉnh
    tho = None
    if d["hiep_bien"]:
        try:
            m0 = MNA.khop(y, X[:, :2], off)
        except MNA.TuChoi as e:
            canh_bao.append(f"không ước lượng được mô hình thô (chỉ phơi nhiễm): {e} — chỉ báo ước lượng hiệu chỉnh")
        else:
            h0 = _bang_he_so(ten[:2], m0["beta"], m0["var"])
            tho = {"he_so": h0, "rr": _rr(h0["phoi_nhiem"], d_), "theta": m0["theta"]}
    hx = he_so["phoi_nhiem"]
    return {
        "cot": {"outcome": outcome, "ky_vong": ky_vong, "phoi_nhiem": phoi_nhiem, "covariates": d["hiep_bien"]},
        "n": int(n), "so_tham_so": int(p), "don_vi_moi_tham_so": n / p, "delta": d_,
        "tong": _smr(float(y.sum()), float(E.sum())),
        "phoi_nhiem_mo_ta": {"min": float(x.min()), "max": float(x.max()), "trung_vi": float(np.median(x)),
                             "trung_binh": float(x.mean()), "dlc": float(x.std(ddof=1)), "diem_cat": [q1, q2]},
        "he_so": he_so, "rr": _rr(hx, d_), "uoc_luong_chinh": "rr", "tho": tho,
        "theta": {"uoc": th, "se": m["theta_se"]}, "alpha": 1 / th,
        "se_quan_sat_dong_thoi": (None if se_qs is None else {nm: float(se_qs[k]) for k, nm in enumerate(ten)}),
        "qua_phan_tan": {"lr": lr, "p": p_lr, "ll_nb": ll_nb, "ll_poisson": ll_p},
        "quasi_poisson": {"phi": phi, "he_so": qp, "rr": _rr(qp["phoi_nhiem"], d_)},
        "vif": vifs, "tam_phan_vi": tam,
        "nguon": list(NGUON), "canh_bao": canh_bao, "luu_y": LUU_Y_NGUY_BIEN,
        # câu này đi thẳng vào bản thảo G7 — không viết «α = …» (G7-AUTO-06 đối chiếu mọi «α = số» với SAP §12)
        "phuong_phap": ("hồi quy nhị thức âm NB2 trên số ca theo khu vực với offset log số ca kỳ vọng (chuẩn hoá gián "
                        f"tiếp); tỷ số tỷ suất cho mỗi {d_:g} đơn vị phơi nhiễm, KTC 95% Wald thang log; θ hợp lý cực "
                        "đại (= MASS::glm.nb); phân tích bổ sung quasi-Poisson (sai số chuẩn nhân căn φ Pearson); kiểm "
                        "định tỷ số hợp lý so với Poisson; VIF; SMR theo tam phân vị phơi nhiễm"),
    }


def so_doi_chieu(kq: Dict[str, Any]) -> Dict[str, float]:
    """Đại lượng đối chiếu với R/SPSS (số Python thuần) — MỘT nguồn tên khoá cho kịch bản R và bộ đọc OXML.
    n · b_<k>_uoc/_se (glm.nb) · b_<k>_se_qs (thông tin quan sát đồng thời — SPSS) · theta/alpha · ll_nb/ll_poisson ·
    qp_<k>_uoc/_se, qp_phi (quasi-Poisson) · vif_<k> (≥ 2 biến dự báo) · smr_tong, smr_t<g>, n_t<g>."""
    ra: Dict[str, float] = {"n": int(kq["n"])}
    qs = kq.get("se_quan_sat_dong_thoi") or {}
    for k, v in kq["he_so"].items():
        ra |= {f"b_{k}_uoc": float(v["uoc"]), f"b_{k}_se": float(v["se"])}
        if k in qs:
            ra[f"b_{k}_se_qs"] = float(qs[k])
    ra |= {"theta_uoc": float(kq["theta"]["uoc"]), "alpha_uoc": float(kq["alpha"]),
           "ll_nb": float(kq["qua_phan_tan"]["ll_nb"]), "ll_poisson": float(kq["qua_phan_tan"]["ll_poisson"])}
    for k, v in kq["quasi_poisson"]["he_so"].items():
        ra |= {f"qp_{k}_uoc": float(v["uoc"]), f"qp_{k}_se": float(v["se"])}
    ra["qp_phi"] = float(kq["quasi_poisson"]["phi"])
    if kq.get("tho"):
        h0 = kq["tho"]["he_so"]["phoi_nhiem"]
        ra |= {"tho_b_phoi_nhiem_uoc": float(h0["uoc"]), "tho_b_phoi_nhiem_se": float(h0["se"]),
               "tho_theta_uoc": float(kq["tho"]["theta"])}
    if len(kq["vif"]) >= 2:
        ra |= {f"vif_{k}": float(v) for k, v in kq["vif"].items()}
    ra["smr_tong"] = float(kq["tong"]["smr"])
    for g, t in kq["tam_phan_vi"].items():
        ra |= {f"smr_t{g}": float(t["smr"]), f"n_t{g}": int(t["n"])}
    return ra


def khoa_spss(py: Mapping[str, float]) -> List[str]:
    """SPSS GENLIN: hệ số NB, sai số chuẩn thông tin quan sát đồng thời, α/θ; quasi-Poisson (hệ số, SE, φ). Sai số chuẩn
    glm.nb, log hợp lý, VIF, SMR và n chỉ R kiểm."""
    return [k for k in py if (k.startswith("b_") and k.endswith(("_uoc", "_se_qs")))
            or k.startswith("qp_") or k in ("alpha_uoc", "theta_uoc")]


def ten_khoa_doi_chieu(ts: Mapping[str, Any]) -> Sequence[str]:
    """Tên khoá R ghi ra (phụ thuộc đặc tả — không phụ thuộc dữ liệu; b_<k>_se_qs vắng khi thông tin quan sát không xác
    định dương)."""
    cv = [str(c) for c in ts.get("covariates") or []]
    ten = ["hang_so", "phoi_nhiem", *cv]
    return ("n", *[f"b_{k}_{x}" for k in ten for x in ("uoc", "se", "se_qs")], "theta_uoc", "alpha_uoc", "ll_nb",
            "ll_poisson", *[f"qp_{k}_{x}" for k in ten for x in ("uoc", "se")], "qp_phi",
            *([f"vif_{k}" for k in ten[1:]] if cv else []),
            *(("tho_b_phoi_nhiem_uoc", "tho_b_phoi_nhiem_se", "tho_theta_uoc") if cv else ()), "smr_tong",
            *[f"{p}_t{g}" for g in (1, 2, 3) for p in ("smr", "n")])


# ─────────────────────────────── kịch bản R ───────────────────────────────
def kich_ban_r(ts: Mapping[str, Any]) -> str:
    """Thân kịch bản R (sau phần đầu chung đọc `df` và hàm `ghi`) — tính ĐỘC LẬP với Python: MASS::glm.nb, glm Poisson
    và quasipoisson với offset log kỳ vọng, VIF bằng diag(solve(cor(X))), SMR theo quantile(type = 7)."""
    cv = [str(c) for c in ts.get("covariates") or []]
    hb = "".join(f', st_h{i} = as.numeric(df[["{c}"]])' for i, c in enumerate(cv))
    du_bao = ["st_x", *(f"st_h{i}" for i in range(len(cv)))]
    cong_thuc = "st_y ~ " + " + ".join([*du_bao, "offset(log(st_E))"])
    ten = ", ".join(f'"{k}"' for k in ("hang_so", "phoi_nhiem", *cv))
    return "\n".join([
        "suppressMessages(library(MASS))",
        f'd <- data.frame(st_y = as.numeric(df[["{ts["outcome"]}"]]), st_E = as.numeric(df[["{ts["ky_vong"]}"]]), '
        f'st_x = as.numeric(df[["{ts["phoi_nhiem"]}"]]){hb})',
        f"ten <- c({ten}); ghi(\"n\", nrow(d))",
        f'fo <- as.formula("{cong_thuc}")',
        "m <- glm.nb(fo, data = d, control = glm.control(epsilon = 1e-14, maxit = 200))",
        "s <- summary(m)$coefficients",
        'for (k in seq_len(nrow(s))) { ghi(sprintf("b_%s_uoc", ten[k]), s[k, 1]); ghi(sprintf("b_%s_se", ten[k]), '
        "s[k, 2]) }",
        'ghi("theta_uoc", m$theta); ghi("alpha_uoc", 1 / m$theta); ghi("ll_nb", as.numeric(logLik(m)))',
        "# SE theo thông tin QUAN SÁT đồng thời (β, α = 1/θ) — công thức SPSS GENLIN; cộng tổng theo j trực tiếp",
        "a <- 1 / m$theta; mu <- fitted(m); X <- model.matrix(m); yy <- d$st_y; u <- 1 + a * mu",
        "Ibb <- crossprod(X, X * (mu * (1 + a * yy) / u^2)); Iba <- colSums(X * ((yy - mu) * mu / u^2))",
        "Sj <- vapply(yy, function(v) { j <- seq_len(v) - 1; sum(j^2 / (1 + a * j)^2) }, numeric(1))",
        "Iaa <- sum(Sj + 2 / a^3 * log(u) - 2 / a^2 * mu / u - (yy + 1 / a) * mu^2 / u^2)",
        "J <- rbind(cbind(Ibb, Iba), c(Iba, Iaa)); V <- tryCatch(diag(solve(J)), error = function(e) NA)",
        'if (all(is.finite(V)) && all(V > 0)) for (k in seq_len(ncol(X))) ghi(sprintf("b_%s_se_qs", ten[k]), '
        "sqrt(V[k]))",
        "p <- glm(fo, data = d, family = poisson(), control = glm.control(epsilon = 1e-14, maxit = 200))",
        'ghi("ll_poisson", as.numeric(logLik(p)))',
        "q <- glm(fo, data = d, family = quasipoisson(), control = glm.control(epsilon = 1e-14, maxit = 200))",
        "sq <- summary(q); cq <- sq$coefficients",
        'for (k in seq_len(nrow(cq))) { ghi(sprintf("qp_%s_uoc", ten[k]), cq[k, 1]); ghi(sprintf("qp_%s_se", ten[k]), '
        "cq[k, 2]) }",
        'ghi("qp_phi", sq$dispersion)',
        f'Z <- as.matrix(d[, c({", ".join(chr(34) + c + chr(34) for c in du_bao)}), drop = FALSE])',
        'if (ncol(Z) >= 2) { vf <- diag(solve(cor(Z))); for (k in seq_along(vf)) ghi(paste0("vif_", ten[k + 1]), '
        "vf[k]) }",
        *([  # ước lượng thô (STROBE 16a): chỉ phơi nhiễm, cùng offset — chỉ khi có hiệp biến
            "m0 <- glm.nb(st_y ~ st_x + offset(log(st_E)), data = d, control = glm.control(epsilon = 1e-14, "
            "maxit = 200))",
            's0 <- summary(m0)$coefficients; ghi("tho_b_phoi_nhiem_uoc", s0[2, 1]); ghi("tho_b_phoi_nhiem_se", '
            's0[2, 2]); ghi("tho_theta_uoc", m0$theta)'] if cv else []),
        'ghi("smr_tong", sum(d$st_y) / sum(d$st_E))',
        "q3 <- quantile(d$st_x, c(1 / 3, 2 / 3), type = 7, names = FALSE)",
        "g <- ifelse(d$st_x <= q3[1], 1, ifelse(d$st_x <= q3[2], 2, 3))",
        'for (k in 1:3) { ghi(sprintf("smr_t%d", k), sum(d$st_y[g == k]) / sum(d$st_E[g == k])); '
        'ghi(sprintf("n_t%d", k), sum(g == k)) }',
        "print(summary(m)); print(exp(cbind(RR = coef(m), confint.default(m))))",
    ]) + "\n"


# ─────────────────────────────── kịch bản SPSS (GENLIN + OMS) ───────────────────────────────
#: sàn của α khởi đầu cho SPSS (ước lượng moment ≤ 0 khi dữ liệu không quá phân tán so với mô hình chỉ hằng số)
A0_SAN = 1e-3


def khoi_dau_spss(hang: Sequence[Mapping[str, Any]], ts: Mapping[str, Any]) -> Dict[str, float]:
    """Giá trị KHỞI ĐẦU cho GENLIN nhị thức âm của SPSS — CHỈ từ tổng dữ liệu, không dùng ước lượng nào của Python.

    Vì sao (đo 17/12/2026, SPSS 31, dữ liệu 290 khu vực): từ khởi đầu mặc định α = 1, bước Newton đầu nhảy tới α quá nhỏ
    (0,0025) nơi đạo hàm bậc hai theo ln α DƯƠNG ⇒ SPSS đứng α ở đó tới hết (chú thích «Hessian matrix singularity is
    caused by the scale or negative binomial parameter», gradient theo ln α = 20,9 ≠ 0) và báo β, α sai — cùng họ lỗi
    với FISHER ở `phan_tich_thiet_ke_dac_thu.SPSS_NB_PHUONG_PHAP`. Khởi đầu: hằng số = log(ΣO/ΣE), hệ số khác = 0; α
    theo moment của mô hình chỉ hằng số μᵢ = Eᵢ·ΣO/ΣE (phương sai NB2 μ + αμ²): α₀ = Σ((O − μ)² − O)/Σμ², sàn `A0_SAN`.
    Kiểm chéo vẫn ĐỘC LẬP: điểm hội tụ là cực đại của chính SPSS — SPSS đứng yên ở khởi đầu thì α = α₀ ≠ α hợp lý cực
    đại ⇒ LECH, không bao giờ KHOP giả."""
    o, e = 0.0, 0.0
    cap = []
    for i, r in enumerate(hang):
        y, ev = _so(r.get(ts["outcome"]), ts["outcome"], i), _so(r.get(ts["ky_vong"]), ts["ky_vong"], i)
        cap.append((y, ev))
        o, e = o + y, e + ev
    if o <= 0 or e <= 0:
        raise TuChoi("sinh thái — khởi đầu SPSS: tổng số ca quan sát hoặc kỳ vọng ≤ 0")
    ty = o / e
    tu = sum((y - ev * ty) ** 2 - y for y, ev in cap)
    mau = sum((ev * ty) ** 2 for _y, ev in cap)
    return {"hang_so": math.log(ty), "alpha": max(A0_SAN, tu / mau)}


def kich_ban_spss(ts: Mapping[str, Any], ra_xml: str, phuong_phap_nb: str = "NEWTON",
                  khoi_dau: Optional[Mapping[str, float]] = None) -> List[str]:
    """Thân cú pháp SPSS (sau GET DATA chung; SET OLANG=ENGLISH ở phần đầu) — hai lệnh GENLIN theo thứ tự: (1) nhị thức
    âm NEGBIN(MLE) với offset log kỳ vọng, METHOD=NEWTON (sai số chuẩn = thông tin quan sát đồng thời (β, α) — xem
    `phan_tich_thiet_ke_dac_thu.SPSS_NB_PHUONG_PHAP`), khởi đầu `khoi_dau_spss` qua INITIAL = hằng số, 0… NEGBIN(α₀)
    (vắng ⇒ khởi đầu mặc định của SPSS — chỉ dùng để xem cú pháp); (2) Poisson SCALE=PEARSON (= quasi-Poisson). OMS gom
    hai bảng «Parameter Estimates» vào một tệp OXML."""
    cv = [str(c) for c in ts.get("covariates") or []]
    pred = " ".join(["st_x", *cv])
    kd = ([f"  INITIAL={khoi_dau['hang_so']:.12f} " + " ".join("0" for _ in range(1 + len(cv)))
           + f" NEGBIN({khoi_dau['alpha']:.12f})"] if khoi_dau else [])
    return [
        f"COMPUTE st_y = {ts['outcome']}.", f"COMPUTE st_x = {ts['phoi_nhiem']}.",
        f"COMPUTE st_lnE = LN({ts['ky_vong']}).",
        "OMS /SELECT TABLES /IF COMMANDS=['Generalized Linear Models'] SUBTYPES=['Parameter Estimates'] "
        f"/DESTINATION FORMAT=OXML OUTFILE='{ra_xml}' VIEWER=NO.",
        f"GENLIN st_y WITH {pred} /MODEL {pred} INTERCEPT=YES OFFSET=st_lnE DISTRIBUTION=NEGBIN(MLE) LINK=LOG",
        f"  /CRITERIA METHOD={phuong_phap_nb} SCALE=1 COVB=MODEL MAXITERATIONS=500 PCONVERGE=1E-12(ABSOLUTE) "
        "HCONVERGE=0", *kd,
        "  /PRINT SOLUTION.",
        f"GENLIN st_y WITH {pred} /MODEL {pred} INTERCEPT=YES OFFSET=st_lnE DISTRIBUTION=POISSON LINK=LOG",
        "  /CRITERIA SCALE=PEARSON COVB=MODEL MAXITERATIONS=500 PCONVERGE=1E-12(ABSOLUTE)",
        "  /PRINT SOLUTION.",
        "OMSEND.",
    ]


def doc_kq_spss(p: Path) -> Dict[str, float]:
    """Đọc OXML của `kich_ban_spss`: lệnh GENLIN thứ nhất (nhị thức âm) ⇒ «(Intercept)» → b_hang_so, «st_x» →
    b_phoi_nhiem, hiệp biến giữ tên cột (β ⇒ `_uoc`, SE ⇒ `_se_qs`), «(Negative binomial)» ⇒ alpha_uoc/theta_uoc; lệnh
    thứ hai (Poisson SCALE=PEARSON) ⇒ qp_<k>_uoc/_se, «(Scale)» ⇒ qp_phi. Hàng thiếu (không hội tụ) ⇒ không có khoá,
    không gán 0."""
    import xml.etree.ElementTree as ET  # noqa: PLC0415

    def ten(e: Any) -> str:
        return str(e.tag).rsplit("}", 1)[-1]

    ra: Dict[str, float] = {}
    lenh = [e for e in ET.parse(p).getroot().iter() if ten(e) == "command"
            and e.get("command") == "Generalized Linear Models"]
    for tt, e in enumerate(lenh[:2]):
        for b in (b for b in e.iter() if ten(b) == "pivotTable" and b.get("subType") == "ParameterEstimates"):
            for h in (h for h in b.iter() if ten(h) == "category"):
                o = [float(c.get("number")) for c in h.iter() if ten(c) == "cell" and c.get("number") is not None]
                nhan = str(h.get("text"))
                if not o:
                    continue
                if tt == 0 and nhan == "(Negative binomial)":
                    ra |= {"alpha_uoc": o[0], "theta_uoc": 1.0 / o[0]} if o[0] > 0 else {}
                elif tt == 1 and nhan == "(Scale)":
                    ra["qp_phi"] = o[0]
                elif len(o) >= 2 and nhan not in ("(Scale)", "(Negative binomial)"):
                    k = {"(Intercept)": "hang_so", "st_x": "phoi_nhiem"}.get(nhan, nhan)
                    ra |= ({f"b_{k}_uoc": o[0], f"b_{k}_se_qs": o[1]} if tt == 0 else
                           {f"qp_{k}_uoc": o[0], f"qp_{k}_se": o[1]})
    return ra


def mo_ta(kq: Dict[str, Any]) -> str:
    """Một dòng tóm tắt (dùng cho nhật ký CLI)."""
    r = kq["rr"]
    return json.dumps({"n": kq["n"], "delta": kq["delta"], "rr": r["uoc"], "ci": r["ci_95"], "p": r["p"],
                       "alpha": kq["alpha"]}, ensure_ascii=False)
