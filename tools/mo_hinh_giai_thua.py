#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""mo_hinh_giai_thua.py — phân tích THỬ NGHIỆM NGẪU NHIÊN GIAI THỪA 2 × 2 (factorial randomised trial), kết cục
liên tục.

Vì sao (17/12/2026, loại 13/23 của phạm vi mọi loại nghiên cứu): thử nghiệm giai thừa phân bổ ngẫu nhiên MỖI người theo
HAI yếu tố cùng lúc — yếu tố A (can thiệp A hoặc chứng của A) và yếu tố B (can thiệp B hoặc chứng của B) — nên có bốn
nhóm điều trị: chứng kép, chỉ A, chỉ B, A + B. Mã chuỗi RCT của G6 so hai nhánh song song — không có đường cho những gì
chuẩn báo cáo CONSORT mở rộng cho thử nghiệm giai thừa (Kahan và cs. JAMA 2023;330:2106–14, PMID 38051324,
doi:10.1001/jama.2023.19793) đòi:
  (1) NÊU SO SÁNH CHÍNH của từng yếu tố (mục 2b, 12a): phân tích GIAI THỪA («at-the-margins» — mọi người được phân A so
      với mọi người không được phân A) hay phân tích NHIỀU NHÁNH («inside-the-table» — từng nhóm so với chứng kép);
  (2) với phân tích giai thừa: CÓ hiệu chỉnh yếu tố kia không (mục 12a) — bộ máy LUÔN đưa yếu tố kia vào mô hình;
  (3) ƯỚC LƯỢNG TƯƠNG TÁC kèm KTC 95% cho kết cục chính (mục 17a), trên thang đã định (ở đây là hiệu số trung bình —
      thang cộng), và nêu đích ước lượng ứng với có hay không có yếu tố kia (mục 12a; hộp 2 của bài chuẩn);
  (4) số người và kết cục theo TỪNG SO SÁNH CHÍNH (mục 13a, 16, 17a) VÀ theo TỪNG NHÓM ĐIỀU TRỊ (mục mới 18b).

Dữ liệu: MỘT dòng mỗi người —
  kết cục     biến số liên tục (vd huyết áp tâm thu lúc kết thúc);
  yếu tố A    0 = chứng của A, 1 = can thiệp A (phân bổ ngẫu nhiên);
  yếu tố B    0 = chứng của B, 1 = can thiệp B (phân bổ ngẫu nhiên, độc lập với A — thiết kế giai thừa ĐẦY ĐỦ);
  hiệp biến   (tuỳ chọn) biến số định trước — giá trị nền của kết cục (ANCOVA) và biến phân tầng khi ngẫu nhiên.

Phân tích chính (định trước ở SAP, KHÔNG chọn theo kết quả kiểm định tương tác — mục 12a): hồi quy tuyến tính
  y = β₀ + β_A·A + β_B·B + γ·hiệp biến + ε        (phân tích giai thừa, hiệu chỉnh yếu tố kia)
⇒ hiệu số trung bình của A (β_A) và của B (β_B), KTC 95% theo phân phối t với n − p bậc tự do (OLS — như lm của R).
Mô hình chính GIẢ ĐỊNH không tương tác: khi đó β_A là hiệu ứng của A dù có hay không có B; khi có tương tác, β_A là hiệu
ứng TRUNG BÌNH của A theo tỷ lệ người nhận B trong nghiên cứu (Montgomery, Peters & Little 2003, BMC Med Res Methodol
3:26, PMID 14633287, doi:10.1186/1471-2288-3-26; hộp 2 của CONSORT giai thừa 2023).
Báo kèm (luôn luôn):
  • mô hình TƯƠNG TÁC y = β₀ + β_A·A + β_B·B + β_AB·A·B + γ·hiệp biến: ước lượng tương tác β_AB + KTC 95% (mục 17a) và
    hiệu ứng của mỗi yếu tố KHI KHÔNG có yếu tố kia (β_A) và KHI CÓ yếu tố kia (β_A + β_AB, phương sai từ ma trận hiệp
    phương sai) — đích ước lượng của hộp 2;
  • phân tích NHIỀU NHÁNH: chỉ A, chỉ B, A + B so với chứng kép (cùng mô hình tương tác, tham số hoá lại);
  • số người, trung bình và độ lệch chuẩn theo TỪNG NHÓM điều trị (mục 18b) và theo TỪNG SO SÁNH CHÍNH (mục 13a, 16);
  • ước lượng THÔ (chỉ A và B, không hiệp biến) khi có hiệp biến (mục 12b — phân tích hiệu chỉnh và không hiệu chỉnh);
  • giả định của mô hình tuyến tính: phân phối chuẩn của phần dư (Shapiro–Wilk, n ≤ 5000) và đồng nhất phương sai giữa
    bốn nhóm (Brown–Forsythe = Levene quanh trung vị) — CHỈ báo, không tự đổi phương pháp.
KTC của tương tác không chứa 0 ⇒ ghi cảnh báo diễn giải (đọc hiệu ứng trong từng tầng), KHÔNG đổi phân tích chính.

Từ chối (TuChoi — không đoán): giá trị không phải số; yếu tố ngoài {0, 1}; một trong bốn nhóm điều trị có dưới 2 người
(thiết kế giai thừa đầy đủ cần cả bốn ô — thiết kế giai thừa MỘT PHẦN/BỘ PHẬN ngoài phạm vi); vai trùng cột; tên hiệp
biến trùng khoá dành riêng; quá ít người (n − p < 2 cho mô hình tương tác); ma trận thiết kế suy biến.

Kiểm chéo (phan_tich_thiet_ke_dac_thu, loại `giai_thua`): R lm() cho mô hình chính, mô hình tương tác, mô hình nhiều
nhánh và mô hình thô (+ trung bình bốn nhóm, sigma) — tính ĐỘC LẬP; SPSS REGRESSION (bảng «Coefficients») cho mô hình
chính và mô hình tương tác.

Ngoài phạm vi (từ chối hoặc ghi rõ): hơn hai yếu tố hoặc yếu tố hơn hai mức; thiết kế giai thừa MỘT PHẦN (fractional)
hoặc BỘ PHẬN (partial — một số người không được ngẫu nhiên theo mọi yếu tố) và tuyển KHÔNG ĐỒNG THỜI theo yếu tố (cần
mô hình riêng — mục 4a, 12a, 14a); kết cục nhị phân, đếm hoặc thời gian đến biến cố; ngẫu nhiên theo cụm; phân tích
tạm thời và quy tắc dừng riêng cho từng yếu tố (mục 7b).
Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence

#: khoá dành riêng của bảng hệ số (hiệp biến không được trùng)
KHOA_RIENG = ("hang_so", "yeu_to_a", "yeu_to_b", "tuong_tac", "chi_a", "chi_b", "ca_hai")
#: bốn nhóm điều trị của thiết kế 2 × 2: mã «AB» (A rồi B) ⇒ nhãn
NHOM_DIEU_TRI = (("00", "chứng kép (không A, không B)"), ("10", "chỉ A"), ("01", "chỉ B"), ("11", "A + B"))
#: số người tối thiểu của MỖI nhóm điều trị (thiết kế giai thừa đầy đủ)
N_O_TOI_THIEU = 2
#: Shapiro–Wilk của scipy chỉ chính xác tới 5000 quan sát
N_SHAPIRO_TOI_DA = 5000
NGUON = [
    "Kahan BC và cs. JAMA 2023;330(21):2106-14 (PMID 38051324, doi:10.1001/jama.2023.19793) — CONSORT mở rộng cho "
    "thử nghiệm ngẫu nhiên giai thừa: so sánh chính, phân tích giai thừa hay nhiều nhánh, ước lượng tương tác (17a), "
    "kết quả theo từng nhóm điều trị (18b)",
    "Montgomery AA, Peters TJ, Little P. BMC Med Res Methodol 2003;3:26 (PMID 14633287, doi:10.1186/1471-2288-3-26) — "
    "thiết kế, phân tích và trình bày thử nghiệm giai thừa: hồi quy có hiệu ứng chính và số hạng tương tác",
]
LUU_Y_GIAI_THUA = ("phân tích giai thừa (mọi người được phân A so với mọi người không được phân A, hiệu chỉnh B) giả "
                   "định A và B không tương tác; khi có tương tác, ước lượng chính là hiệu ứng TRUNG BÌNH của A theo "
                   "tỷ lệ người nhận B trong nghiên cứu, nên đọc kèm hiệu ứng của A khi không có và khi có B (CONSORT "
                   "giai thừa 2023, hộp 2); lực thống kê để phát hiện tương tác thấp hơn nhiều so với hiệu ứng chính "
                   "(Montgomery 2003)")


class TuChoi(RuntimeError):
    """Dữ liệu/đặc tả không phân tích được đúng phương pháp — dừng, không đoán."""


def _np():
    import numpy as np  # noqa: PLC0415

    return np


def _stats():
    from scipy import stats  # noqa: PLC0415

    return stats


def _so(v: Any, ten: str, i: int) -> float:
    try:
        x = float(v)
    except (TypeError, ValueError) as e:
        raise TuChoi(f"thử nghiệm giai thừa — dòng {i}: «{ten}» = {v!r} không phải số ({e})") from e
    if not math.isfinite(x):
        raise TuChoi(f"thử nghiệm giai thừa — dòng {i}: «{ten}» = {v!r} không hữu hạn")
    return x


# ─────────────────────────────── dữ liệu ───────────────────────────────
def chuan_bi(hang: List[Dict[str, Any]], outcome: str, yeu_to_a: str, yeu_to_b: str,
             hiep_bien: Optional[Sequence[str]] = None) -> Dict[str, Any]:
    """y (kết cục), a, b (0/1), H (hiệp biến) + đếm bốn nhóm điều trị; kiểm thiết kế giai thừa đầy đủ."""
    np = _np()
    hb = [str(c) for c in (hiep_bien or [])]
    vai = [outcome, yeu_to_a, yeu_to_b, *hb]
    if len(set(vai)) != len(vai):
        raise TuChoi(f"thử nghiệm giai thừa — vai trùng cột: {vai} (kết cục, yếu tố A, yếu tố B, hiệp biến phải là các "
                     "cột khác nhau)")
    trung = [c for c in hb if c in KHOA_RIENG]
    if trung:
        raise TuChoi(f"thử nghiệm giai thừa — tên hiệp biến trùng khoá dành riêng {KHOA_RIENG}: {trung}")
    y, a, b, H = [], [], [], []
    for i, r in enumerate(hang, 1):
        y.append(_so(r.get(outcome), outcome, i))
        for cot, ds in ((yeu_to_a, a), (yeu_to_b, b)):
            v = _so(r.get(cot), cot, i)
            if v not in (0.0, 1.0):
                raise TuChoi(f"thử nghiệm giai thừa — dòng {i}: yếu tố «{cot}» = {r.get(cot)!r} phải là 0 (chứng của "
                             "yếu tố) hoặc 1 (can thiệp)")
            ds.append(v)
        H.append([_so(r.get(c), c, i) for c in hb])
    y, a, b = np.array(y, float), np.array(a, float), np.array(b, float)
    dem = {m: int(((a == float(m[0])) & (b == float(m[1]))).sum()) for m, _ in NHOM_DIEU_TRI}
    thieu = [f"{nhan} ({dem[m]} người)" for m, nhan in NHOM_DIEU_TRI if dem[m] < N_O_TOI_THIEU]
    if thieu:
        raise TuChoi(f"thử nghiệm giai thừa — nhóm điều trị dưới {N_O_TOI_THIEU} người: {', '.join(thieu)} — thiết kế "
                     "giai thừa ĐẦY ĐỦ cần cả bốn nhóm (thiết kế một phần/bộ phận ngoài phạm vi bộ máy)")
    n, p = len(y), 4 + len(hb)
    if n - p < 2:
        raise TuChoi(f"thử nghiệm giai thừa — {n} người cho {p} tham số của mô hình tương tác (cần n − p ≥ 2)")
    Hm = np.array(H, float).reshape(n, len(hb))
    X = np.column_stack([np.ones(n), a, b, a * b, Hm])
    if np.linalg.matrix_rank(X) < X.shape[1]:
        raise TuChoi("thử nghiệm giai thừa — ma trận thiết kế suy biến (hiệp biến cộng tuyến hoàn toàn với yếu tố "
                     "hoặc với nhau)")
    return {"y": y, "a": a, "b": b, "H": Hm, "hiep_bien": hb, "dem": dem}


# ─────────────────────────────── hồi quy tuyến tính (OLS) ───────────────────────────────
def khop_ols(X, y) -> Dict[str, Any]:
    """β = (XᵀX)⁻¹Xᵀy; Var(β) = s²(XᵀX)⁻¹ với s² = RSS/(n − p) — như lm của R."""
    np = _np()
    n, p = X.shape
    xtx = X.T @ X
    try:
        inv = np.linalg.inv(xtx)
    except np.linalg.LinAlgError as e:
        raise TuChoi(f"thử nghiệm giai thừa — ma trận thiết kế suy biến ({e})") from e
    beta = inv @ (X.T @ y)
    du = y - X @ beta
    rss = float(du @ du)
    df = n - p
    s2 = rss / df
    return {"beta": beta, "var": s2 * inv, "df": int(df), "sigma": math.sqrt(s2), "rss": rss, "phan_du": du}


def _uoc(uoc: float, se: float, df: int) -> Dict[str, Any]:
    st = _stats()
    t = uoc / se if se > 0 else float("nan")
    q = float(st.t.ppf(0.975, df))
    return {"uoc": float(uoc), "se": float(se), "t": float(t), "df": int(df),
            "p": float(2 * st.t.sf(abs(t), df)) if math.isfinite(t) else float("nan"),
            "ci_95": [float(uoc - q * se), float(uoc + q * se)]}


def _bang_he_so(ten: Sequence[str], m: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
    return {k: _uoc(float(m["beta"][i]), math.sqrt(float(m["var"][i, i])), m["df"]) for i, k in enumerate(ten)}


def _to_hop(m: Dict[str, Any], w: Sequence[float]) -> Dict[str, Any]:
    """Ước lượng của tổ hợp tuyến tính wᵀβ (vd β_A + β_AB): phương sai wᵀ·Var(β)·w."""
    np = _np()
    w = np.array(w, float)
    return _uoc(float(w @ m["beta"]), math.sqrt(float(w @ m["var"] @ w)), m["df"])


def _mo_ta_nhom(y) -> Dict[str, Any]:
    n = int(len(y))
    tb = float(y.mean()) if n else float("nan")
    dlc = float(y.std(ddof=1)) if n > 1 else float("nan")
    return {"n": n, "trung_binh": tb, "dlc": dlc}


def gia_dinh(phan_du, a, b) -> Dict[str, Any]:
    """Shapiro–Wilk của phần dư (n ≤ 5000) và Brown–Forsythe (Levene quanh trung vị) giữa bốn nhóm điều trị."""
    st = _stats()
    np = _np()
    ra: Dict[str, Any] = {"shapiro_w": None, "shapiro_p": None, "bf_f": None, "bf_p": None}
    if 3 <= len(phan_du) <= N_SHAPIRO_TOI_DA:
        w, p = st.shapiro(phan_du)
        ra |= {"shapiro_w": float(w), "shapiro_p": float(p)}
    nhom = [phan_du[(a == float(m[0])) & (b == float(m[1]))] for m, _ in NHOM_DIEU_TRI]
    if all(len(g) >= 2 for g in nhom) and float(np.ptp(phan_du)) > 0:
        f, p = st.levene(*nhom, center="median")
        ra |= {"bf_f": float(f), "bf_p": float(p)}
    return ra


def phan_tich(hang: List[Dict[str, Any]], outcome: str, yeu_to_a: str, yeu_to_b: str,
              hiep_bien: Optional[Sequence[str]] = None) -> Dict[str, Any]:
    """Phân tích thử nghiệm giai thừa 2 × 2 (xem docstring mô-đun). Trả kết quả đầy đủ cho tóm tắt G6 + bảng kết quả."""
    np = _np()
    d = chuan_bi(hang, outcome, yeu_to_a, yeu_to_b, hiep_bien)
    y, a, b, H, hb = d["y"], d["a"], d["b"], d["H"], d["hiep_bien"]
    n = len(y)
    mot = np.ones(n)
    canh_bao: List[str] = []
    # (1) phân tích GIAI THỪA định trước: hiệu ứng chính của A và B, hiệu chỉnh yếu tố kia + hiệp biến
    ten_c = ["hang_so", "yeu_to_a", "yeu_to_b", *hb]
    m_c = khop_ols(np.column_stack([mot, a, b, H]), y)
    he_so = _bang_he_so(ten_c, m_c)
    # (2) mô hình TƯƠNG TÁC: β_AB và hiệu ứng của mỗi yếu tố khi không có / khi có yếu tố kia (hộp 2)
    ten_t = ["hang_so", "yeu_to_a", "yeu_to_b", "tuong_tac", *hb]
    m_t = khop_ols(np.column_stack([mot, a, b, a * b, H]), y)
    he_so_t = _bang_he_so(ten_t, m_t)
    k = len(hb)
    tang = {"a_khi_khong_b": he_so_t["yeu_to_a"], "a_khi_co_b": _to_hop(m_t, [0, 1, 0, 1, *[0] * k]),
            "b_khi_khong_a": he_so_t["yeu_to_b"], "b_khi_co_a": _to_hop(m_t, [0, 0, 1, 1, *[0] * k])}
    tt = he_so_t["tuong_tac"]
    if tt["ci_95"][0] > 0 or tt["ci_95"][1] < 0:
        canh_bao.append(f"KTC 95% của tương tác A × B ({tt['ci_95'][0]:.3g} đến {tt['ci_95'][1]:.3g}) không chứa 0 — "
                        "ước lượng giai thừa là hiệu ứng TRUNG BÌNH theo tỷ lệ của nghiên cứu; đọc kèm hiệu ứng trong "
                        "từng tầng; KHÔNG đổi phân tích chính theo kiểm định tương tác (CONSORT giai thừa 2023 mục "
                        "12a)")
    # (3) phân tích NHIỀU NHÁNH: chỉ A, chỉ B, A + B so với chứng kép (tham số hoá lại mô hình tương tác)
    chi_a, chi_b, ca_hai = a * (1 - b), (1 - a) * b, a * b
    m_n = khop_ols(np.column_stack([mot, chi_a, chi_b, ca_hai, H]), y)
    nhieu_nhanh = _bang_he_so(["hang_so", "chi_a", "chi_b", "ca_hai", *hb], m_n)
    # (4) ước lượng THÔ (chỉ A và B) khi có hiệp biến
    tho = None
    if hb:
        m0 = khop_ols(np.column_stack([mot, a, b]), y)
        tho = {"he_so": _bang_he_so(["hang_so", "yeu_to_a", "yeu_to_b"], m0), "sigma": m0["sigma"]}
    # (5) mô tả theo nhóm điều trị (18b) và theo so sánh chính (13a, 16)
    nhom = {m: _mo_ta_nhom(y[(a == float(m[0])) & (b == float(m[1]))]) for m, _ in NHOM_DIEU_TRI}
    so_sanh = {"a": {"co": _mo_ta_nhom(y[a == 1.0]), "khong": _mo_ta_nhom(y[a == 0.0])},
               "b": {"co": _mo_ta_nhom(y[b == 1.0]), "khong": _mo_ta_nhom(y[b == 0.0])}}
    gd = gia_dinh(m_c["phan_du"], a, b)
    if gd["shapiro_p"] is not None and gd["shapiro_p"] < 0.05:
        canh_bao.append(f"phần dư lệch phân phối chuẩn (Shapiro–Wilk p = {gd['shapiro_p']:.3g}) — với cỡ mẫu lớn, ước "
                        "lượng hiệu số trung bình vẫn vững; xử lý theo SAP §5 (không tự đổi phương pháp)")
    if gd["bf_p"] is not None and gd["bf_p"] < 0.05:
        canh_bao.append(f"phương sai bốn nhóm điều trị khác nhau (Brown–Forsythe p = {gd['bf_p']:.3g}) — xử lý theo "
                        "SAP §5 (không tự đổi phương pháp)")
    return {
        "n": int(n), "so_tham_so": len(ten_c), "dem_nhom": d["dem"],
        "cot": {"outcome": outcome, "yeu_to_a": yeu_to_a, "yeu_to_b": yeu_to_b, "hiep_bien": list(hb)},
        "he_so": he_so, "sigma": m_c["sigma"], "df": m_c["df"],
        "hieu_ung_a": he_so["yeu_to_a"], "hieu_ung_b": he_so["yeu_to_b"],
        "tuong_tac": {"he_so": he_so_t, "uoc": tt, "tang": tang, "sigma": m_t["sigma"]},
        "nhieu_nhanh": nhieu_nhanh, "tho": tho, "nhom": nhom, "so_sanh_chinh": so_sanh, "gia_dinh": gd,
        "canh_bao": canh_bao, "luu_y": LUU_Y_GIAI_THUA, "nguon": list(NGUON),
        "phuong_phap": ("Phân tích GIAI THỪA định trước (mọi người được phân A so với không được phân A, và tương tự "
                        "cho B): hồi quy tuyến tính kết cục theo hai yếu tố, hiệu chỉnh yếu tố kia"
                        + (" và " + ", ".join(f"`{x}`" for x in hb) if hb else "")
                        + "; hiệu số trung bình kèm KTC 95% theo phân phối t; ước lượng tương tác A × B kèm KTC 95% "
                        "và hiệu ứng mỗi yếu tố khi không có/khi có yếu tố kia từ mô hình có số hạng tương tác; phân "
                        "tích nhiều nhánh (từng nhóm so với chứng kép) là phân tích bổ sung"),
    }


# ─────────────────────────────── đối chiếu R/SPSS ───────────────────────────────
def so_doi_chieu(kq: Dict[str, Any]) -> Dict[str, float]:
    """Đại lượng đối chiếu với R/SPSS (số Python thuần) — MỘT nguồn tên khoá cho kịch bản R và bộ đọc OXML.
    n · n_00/n_10/n_01/n_11 · tb_00…tb_11 · b_<k>_uoc/_se (mô hình chính) · sigma · tt_b_<k>_uoc/_se (mô hình tương
    tác) · nn_b_chi_a/chi_b/ca_hai_uoc/_se (nhiều nhánh) · tho_b_yeu_to_a/_b_uoc/_se (khi có hiệp biến)."""
    ra: Dict[str, float] = {"n": int(kq["n"])}
    for m, _ in NHOM_DIEU_TRI:
        ra |= {f"n_{m}": int(kq["nhom"][m]["n"]), f"tb_{m}": float(kq["nhom"][m]["trung_binh"])}
    for k, v in kq["he_so"].items():
        ra |= {f"b_{k}_uoc": float(v["uoc"]), f"b_{k}_se": float(v["se"])}
    ra["sigma"] = float(kq["sigma"])
    for k, v in kq["tuong_tac"]["he_so"].items():
        ra |= {f"tt_b_{k}_uoc": float(v["uoc"]), f"tt_b_{k}_se": float(v["se"])}
    for k in ("chi_a", "chi_b", "ca_hai"):
        v = kq["nhieu_nhanh"][k]
        ra |= {f"nn_b_{k}_uoc": float(v["uoc"]), f"nn_b_{k}_se": float(v["se"])}
    if kq.get("tho"):
        for k in ("yeu_to_a", "yeu_to_b"):
            v = kq["tho"]["he_so"][k]
            ra |= {f"tho_b_{k}_uoc": float(v["uoc"]), f"tho_b_{k}_se": float(v["se"])}
    return ra


def khoa_spss(py: Mapping[str, float]) -> List[str]:
    """SPSS REGRESSION: hệ số (B, Std. Error) của mô hình chính và mô hình tương tác. Trung bình nhóm, sigma, nhiều
    nhánh, ước lượng thô và n chỉ R kiểm."""
    return [k for k in py if k.startswith(("b_", "tt_b_")) and k.endswith(("_uoc", "_se"))]


def ten_khoa_doi_chieu(ts: Mapping[str, Any]) -> Sequence[str]:
    """Tên khoá R ghi ra (phụ thuộc đặc tả — không phụ thuộc dữ liệu; khoá thô chỉ có khi khai hiệp biến)."""
    cv = [str(c) for c in ts.get("covariates") or []]
    return ("n", *[f"{x}_{m}" for m, _ in NHOM_DIEU_TRI for x in ("n", "tb")],
            *[f"b_{k}_{x}" for k in ("hang_so", "yeu_to_a", "yeu_to_b", *cv) for x in ("uoc", "se")], "sigma",
            *[f"tt_b_{k}_{x}" for k in ("hang_so", "yeu_to_a", "yeu_to_b", "tuong_tac", *cv) for x in ("uoc", "se")],
            *[f"nn_b_{k}_{x}" for k in ("chi_a", "chi_b", "ca_hai") for x in ("uoc", "se")],
            *([f"tho_b_{k}_{x}" for k in ("yeu_to_a", "yeu_to_b") for x in ("uoc", "se")] if cv else []))


# ─────────────────────────────── kịch bản R ───────────────────────────────
def kich_ban_r(ts: Mapping[str, Any]) -> str:
    """Thân kịch bản R (sau phần đầu chung đọc `df` và hàm `ghi`) — tính ĐỘC LẬP với Python bằng lm(): mô hình chính
    (A + B + hiệp biến), mô hình tương tác (A * B + hiệp biến), mô hình nhiều nhánh (ba chỉ báo nhóm so với chứng kép)
    và mô hình thô (chỉ A + B, khi có hiệp biến); trung bình bốn nhóm điều trị."""
    cv = [str(c) for c in ts.get("covariates") or []]
    hb = "".join(f', gt_h{i} = as.numeric(df[["{c}"]])' for i, c in enumerate(cv))
    them = "".join(f" + gt_h{i}" for i in range(len(cv)))
    ten_c = ", ".join(f'"{k}"' for k in ("hang_so", "yeu_to_a", "yeu_to_b", *cv))
    ten_t = ", ".join(f'"{k}"' for k in ("hang_so", "yeu_to_a", "yeu_to_b", "tuong_tac", *cv))
    return "\n".join([
        f'd <- data.frame(gt_y = as.numeric(df[["{ts["outcome"]}"]]), gt_a = as.numeric(df[["{ts["yeu_to_a"]}"]]), '
        f'gt_b = as.numeric(df[["{ts["yeu_to_b"]}"]]){hb})',
        'ghi("n", nrow(d))',
        'for (m in c("00", "10", "01", "11")) { s <- d$gt_a == as.numeric(substr(m, 1, 1)) & '
        'd$gt_b == as.numeric(substr(m, 2, 2)); ghi(paste0("n_", m), sum(s)); ghi(paste0("tb_", m), mean(d$gt_y[s])) }',
        f"ten_c <- c({ten_c}); ten_t <- c({ten_t})",
        f'm <- lm(as.formula("gt_y ~ gt_a + gt_b{them}"), data = d); s <- summary(m)$coefficients',
        'for (k in seq_len(nrow(s))) { ghi(sprintf("b_%s_uoc", ten_c[k]), s[k, 1]); ghi(sprintf("b_%s_se", ten_c[k]), '
        "s[k, 2]) }",
        'ghi("sigma", summary(m)$sigma)',
        "d$gt_ab <- d$gt_a * d$gt_b",
        f'mt <- lm(as.formula("gt_y ~ gt_a + gt_b + gt_ab{them}"), data = d); st <- summary(mt)$coefficients',
        'for (k in seq_len(nrow(st))) { ghi(sprintf("tt_b_%s_uoc", ten_t[k]), st[k, 1]); '
        'ghi(sprintf("tt_b_%s_se", ten_t[k]), st[k, 2]) }',
        "d$gt_ca <- d$gt_a * (1 - d$gt_b); d$gt_cb <- (1 - d$gt_a) * d$gt_b",
        f'mn <- lm(as.formula("gt_y ~ gt_ca + gt_cb + gt_ab{them}"), data = d); sn <- summary(mn)$coefficients',
        'ghi("nn_b_chi_a_uoc", sn[2, 1]); ghi("nn_b_chi_a_se", sn[2, 2])',
        'ghi("nn_b_chi_b_uoc", sn[3, 1]); ghi("nn_b_chi_b_se", sn[3, 2])',
        'ghi("nn_b_ca_hai_uoc", sn[4, 1]); ghi("nn_b_ca_hai_se", sn[4, 2])',
        *([  # ước lượng thô (CONSORT 12b): chỉ hai yếu tố, không hiệp biến — chỉ khi có hiệp biến
            "m0 <- lm(gt_y ~ gt_a + gt_b, data = d); s0 <- summary(m0)$coefficients",
            'ghi("tho_b_yeu_to_a_uoc", s0[2, 1]); ghi("tho_b_yeu_to_a_se", s0[2, 2])',
            'ghi("tho_b_yeu_to_b_uoc", s0[3, 1]); ghi("tho_b_yeu_to_b_se", s0[3, 2])'] if cv else []),
        "print(summary(m)); print(confint(m)); print(summary(mt)); print(confint(mt))",
    ]) + "\n"


# ─────────────────────────────── kịch bản SPSS (REGRESSION + OMS) ───────────────────────────────
def kich_ban_spss(ts: Mapping[str, Any], ra_xml: str) -> List[str]:
    """Thân cú pháp SPSS (sau GET DATA chung; SET OLANG=ENGLISH ở phần đầu) — hai lệnh REGRESSION theo thứ tự: (1) mô
    hình CHÍNH (A, B, hiệp biến), (2) mô hình TƯƠNG TÁC (thêm gt_ab = A·B). OMS gom hai bảng «Coefficients»."""
    cv = [str(c) for c in ts.get("covariates") or []]
    return [
        f"COMPUTE gt_y = {ts['outcome']}.", f"COMPUTE gt_a = {ts['yeu_to_a']}.", f"COMPUTE gt_b = {ts['yeu_to_b']}.",
        "COMPUTE gt_ab = gt_a * gt_b.",
        "OMS /SELECT TABLES /IF COMMANDS=['Regression'] SUBTYPES=['Coefficients'] "
        f"/DESTINATION FORMAT=OXML OUTFILE='{ra_xml}' VIEWER=NO.",
        f"REGRESSION /DEPENDENT gt_y /METHOD=ENTER {' '.join(['gt_a', 'gt_b', *cv])}.",
        f"REGRESSION /DEPENDENT gt_y /METHOD=ENTER {' '.join(['gt_a', 'gt_b', 'gt_ab', *cv])}.",
        "OMSEND.",
    ]


def doc_kq_spss(p: Path) -> Dict[str, float]:
    """Đọc OXML của `kich_ban_spss`: lệnh REGRESSION thứ nhất (mô hình chính) ⇒ «(Constant)» → b_hang_so, «gt_a» →
    b_yeu_to_a, «gt_b» → b_yeu_to_b, hiệp biến giữ tên cột; lệnh thứ hai (tương tác) ⇒ tiền tố tt_b_, «gt_ab» →
    tuong_tac. Ô đọc theo NHÃN cột («B», «Std. Error»); hàng thiếu ⇒ không có khoá, không gán 0."""
    import xml.etree.ElementTree as ET  # noqa: PLC0415

    def ten(e: Any) -> str:
        return str(e.tag).rsplit("}", 1)[-1]

    def o_theo_nhan(h: Any) -> Dict[str, float]:
        ra_: Dict[str, float] = {}
        for c in (c for c in h.iter() if ten(c) == "category" and c is not h):
            so = next((o.get("number") for o in c.iter() if ten(o) == "cell" and o.get("number") is not None), None)
            if so is not None:
                ra_.setdefault(str(c.get("text")), float(so))
        return ra_

    doi = {"(Constant)": "hang_so", "gt_a": "yeu_to_a", "gt_b": "yeu_to_b", "gt_ab": "tuong_tac"}
    ra: Dict[str, float] = {}
    bang = [b for b in ET.parse(p).getroot().iter() if ten(b) == "pivotTable" and b.get("subType") == "Coefficients"]
    for tt, b in enumerate(bang[:2]):
        tien_to = "b_" if tt == 0 else "tt_b_"
        # hàng hệ số: «(Constant)», tên biến của cú pháp hoặc tên cột hiệp biến (định danh) — bỏ hàng «Model» («1»)
        # và nhãn cột («Unstandardized Coefficients», «B», «t», «Beta»…) vốn cũng là category của OXML
        hang = [h for h in b.iter() if ten(h) == "category" and (
            str(h.get("text")) in doi or (str(h.get("text")).isidentifier()
                                          and str(h.get("text")) not in ("B", "t", "Beta", "Sig")))]
        for h in hang:
            o = o_theo_nhan(h)
            if "B" not in o or "Std. Error" not in o:
                continue
            k = doi.get(str(h.get("text")), str(h.get("text")))
            ra |= {f"{tien_to}{k}_uoc": o["B"], f"{tien_to}{k}_se": o["Std. Error"]}
    return ra


def mo_ta(kq: Dict[str, Any]) -> str:
    """Một dòng tóm tắt (dùng cho nhật ký CLI)."""
    a, b, t = kq["hieu_ung_a"], kq["hieu_ung_b"], kq["tuong_tac"]["uoc"]
    return json.dumps({"n": kq["n"], "hieu_ung_a": a["uoc"], "ci_a": a["ci_95"], "hieu_ung_b": b["uoc"],
                       "ci_b": b["ci_95"], "tuong_tac": t["uoc"], "ci_tuong_tac": t["ci_95"]}, ensure_ascii=False)
