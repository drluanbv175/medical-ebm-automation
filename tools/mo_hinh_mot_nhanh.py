#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""mo_hinh_mot_nhanh.py — THỬ NGHIỆM MỘT NHÁNH (single-arm): tỷ lệ đáp ứng so với ngưỡng không chấp nhận p0, thiết kế
một giai đoạn hoặc hai giai đoạn Simon.

Vì sao (08/12/2026, việc 3 bản đối chiếu yêu cầu hoàn thiện — bác sĩ 07/12/2026: «Thực hiện tất cả các vấn đề hoàn
thiện cho tôi đảm bảo sự trung thực…»): biến thể `single_arm` của sổ biến thể có bộ tính cỡ mẫu Simon (G3) nhưng G6
không có đường chạy — SAP khai «tỷ lệ đáp ứng so với p0, thiết kế Simon» thì máy không phân tích được, và nếu thống kê
viên dùng phép thử nhị thức một giai đoạn trên dữ liệu hai giai đoạn thì p và KTC bỏ qua quy tắc dừng (Koyama & Chen
2008: «inference procedures used with Simon's designs almost always ignore the actual sampling plan»).

Dữ liệu: MỘT dòng mỗi người tham gia — kết cục nhị phân 0/1 (1 = đáp ứng); thiết kế hai giai đoạn thêm cột giai đoạn
(1/2) để đếm số đáp ứng giai đoạn 1. Kết cục đã định nghĩa theo ITT ở bộ biến (vd «không làm test kiểm tra = không đáp
ứng») — bộ máy không tự gán giá trị cho ô trống.

(1) Một giai đoạn: p một phía chính xác P(X ≥ x | n, p0); KTC chính xác Clopper–Pearson 90% hai phía (nhất quán với
    kiểm định một phía α = 0,05) và 95% (quy ước báo cáo).
(2) Hai giai đoạn Simon (n1, r1, n, r — r1, r là ngưỡng «≤ thì dừng/không bác bỏ» như Simon 1989): suy luận theo THỨ
    TỰ GIAI ĐOẠN của Koyama & Chen 2008 (PMID 17960777):
      • p ưu tiên (phương trình 4): đi hết hai giai đoạn với tổng x ⇒ p = Σ_{x1 = r1+1}^{n1} P(X1 = x1)·P(X2 ≥ x − x1)
        dưới p0; dừng ở giai đoạn 1 với x1 ⇒ p = P(X1 ≥ x1).
      • KTC 90% hai phía (mục 3.2): tập các π mà p(π) ∈ [0,05; 0,95] — nghịch đảo hàm p theo π.
      • ước lượng không chệch trung vị: π mà p(π) = 0,5 (mục 4.2 — bài gọi là ước lượng hợp lý theo kinh nghiệm).
      • báo kèm ước lượng hợp lý cực đại x/n, p quy ước (phương trình 3, coi như một giai đoạn) và KTC Clopper–Pearson
        95% để so với y văn — KHÔNG dùng làm kết luận.
      • kết luận theo quy tắc của thiết kế: bác bỏ H0 khi đi hết hai giai đoạn và x > r.
    Đối chiếu 08/12/2026 với ví dụ mục 3.4 của bài (thiết kế minimax n1 = 10, r1 = 1, n = 29, r = 5; X1 = 2, Xt = 6):
    p quy ước 0,064 · p ưu tiên 0,047 · KTC 90% (0,102; 0,401) · x/n 0,207 — khớp cả bốn số. Ước lượng giảm chệch
    Whitehead mà bài in (0,243) KHÔNG tái lập được bằng định nghĩa E[π̂] = π̂ quan sát (cho 0,236) ⇒ không dựng, không
    báo.

Từ chối (TuChoi — không đoán): giá trị không phải 0/1; p0 ngoài (0; 1); thiếu cột giai đoạn khi khai hai giai đoạn;
tham số thiết kế không hợp lệ; số người giai đoạn 1 ≠ n1; cỡ mẫu thực khác cả n1 lẫn n (Koyama mục 4 — suy luận khi
cỡ mẫu giai đoạn 2 đổi — chưa dựng); dừng ở giai đoạn 1 trong khi x1 > r1, hay đi tiếp trong khi x1 ≤ r1 (vi phạm quy
tắc dừng của chính thiết kế).

Ngoài phạm vi: thiết kế ba giai đoạn; cỡ mẫu giai đoạn 2 khác kế hoạch; thiết kế có độc tính đồng thời (Bryant–Day);
so với nhóm chứng ngoài/lịch sử (dùng ROBINS-I và mô hình so sánh riêng). Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import math
from typing import Any, Dict, List, Optional, Sequence

NGUON = [
    "Simon R. Control Clin Trials 1989;10:1-10 (PMID 2702835, doi:10.1016/0197-2456(89)90015-9) — thiết kế hai giai "
    "đoạn tối ưu/minimax",
    "Koyama T, Chen H. Stat Med 2008;27:3145-54 (PMID 17960777, doi:10.1002/sim.3123) — p, KTC và ước lượng theo thứ "
    "tự giai đoạn sau thiết kế Simon",
    "Clopper CJ, Pearson ES. Biometrika 1934;26:404-13 (doi:10.1093/biomet/26.4.404) — KTC chính xác của một tỷ lệ",
]
#: mức của KTC hai phía nhất quán với kiểm định một phía α = 0,05 (Koyama & Chen 2008 mục 3.2)
MUC_KTC_CHINH = 0.90
#: sai số tìm nghiệm của hàm p theo π (Python brentq, R uniroot, SPSS chia đôi 80 lần)
SAI_SO_NGHIEM = 1e-12


class TuChoi(RuntimeError):
    """Dữ liệu/đặc tả không phân tích được đúng phương pháp — dừng, không đoán."""


def _vn(x: float, n: int = 3) -> str:
    return f"{x:.{n}f}".replace(".", ",")


# ─────────────────────────────── hàm phân phối (một nguồn sự thật) ───────────────────────────────
def _sf(k: int, n: int, p: float) -> float:
    """P(X ≥ k), X ~ Nhị thức(n, p); k ≤ 0 ⇒ 1, k > n ⇒ 0."""
    from scipy import stats  # noqa: PLC0415

    if k <= 0:
        return 1.0
    if k > n:
        return 0.0
    return float(stats.binom.sf(k - 1, n, p))


def _pmf(k: int, n: int, p: float) -> float:
    from scipy import stats  # noqa: PLC0415

    return float(stats.binom.pmf(k, n, p))


def p_thu_tu_giai_doan(x1: int, x: int, n1: int, r1: int, n: int, pi: float) -> float:
    """p theo thứ tự giai đoạn (Koyama & Chen 2008, phương trình 4) tại π: dừng ở giai đoạn 1 (x1 ≤ r1) ⇒ P(X1 ≥ x1);
    đi hết hai giai đoạn ⇒ Σ_{a = r1+1}^{n1} P(X1 = a)·P(X2 ≥ x − a), X2 ~ Nhị thức(n − n1, π)."""
    if x1 <= r1:
        return _sf(x1, n1, pi)
    n2 = n - n1
    return float(sum(_pmf(a, n1, pi) * _sf(x - a, n2, pi) for a in range(r1 + 1, n1 + 1)))


def p_quy_uoc(x: int, n: int, pi: float) -> float:
    """p coi dữ liệu như MỘT giai đoạn (phương trình 3 của Koyama & Chen) — P(X ≥ x | n, π)."""
    return _sf(x, n, pi)


def _nghich_dao(f, muc: float) -> float:
    """π ∈ [0; 1] mà f(π) = muc với f tăng theo π; f(0) ≥ muc ⇒ 0, f(1) ≤ muc ⇒ 1 (biên — x = 0 hay x = n)."""
    from scipy import optimize  # noqa: PLC0415

    lo, hi = 1e-15, 1 - 1e-15
    if f(lo) >= muc:
        return 0.0
    if f(hi) <= muc:
        return 1.0
    return float(optimize.brentq(lambda p: f(p) - muc, lo, hi, xtol=SAI_SO_NGHIEM, rtol=8.9e-16, maxiter=500))


def clopper_pearson(x: int, n: int, muc: float) -> List[float]:
    """KTC chính xác Clopper–Pearson mức `muc` (hai phía) — phân vị beta; x = 0 ⇒ cận dưới 0, x = n ⇒ cận trên 1."""
    from scipy import stats  # noqa: PLC0415

    a = (1 - muc) / 2
    duoi = 0.0 if x == 0 else float(stats.beta.ppf(a, x, n - x + 1))
    tren = 1.0 if x == n else float(stats.beta.ppf(1 - a, x + 1, n - x))
    return [duoi, tren]


# ─────────────────────────────── dữ liệu ───────────────────────────────
def _01(v: Any, ten: str, i: int) -> int:
    try:
        x = float(v)
    except (TypeError, ValueError) as e:
        raise TuChoi(f"một nhánh — dòng {i}: «{ten}» phải là 0 hoặc 1 ({e})") from e
    if x not in (0.0, 1.0):
        raise TuChoi(f"một nhánh — dòng {i}: «{ten}» phải là 0 hoặc 1 (đang là {x:g})")
    return int(x)


def _giai_doan(v: Any, ten: str, i: int) -> int:
    try:
        g = float(v)
    except (TypeError, ValueError) as e:
        raise TuChoi(f"một nhánh — dòng {i}: «{ten}» (giai đoạn) phải là 1 hoặc 2 ({e})") from e
    if g not in (1.0, 2.0):
        raise TuChoi(f"một nhánh — dòng {i}: «{ten}» (giai đoạn) phải là 1 hoặc 2 (đang là {g:g})")
    return int(g)


def _nguyen(v: Any, ten: str) -> int:
    try:
        x = float(v)
    except (TypeError, ValueError) as e:
        raise TuChoi(f"một nhánh — tham số thiết kế «{ten}» phải là số nguyên ({e})") from e
    if not (math.isfinite(x) and x == int(x) and x >= 0):
        raise TuChoi(f"một nhánh — tham số thiết kế «{ten}» phải là số nguyên ≥ 0 (đang là {v})")
    return int(x)


def thiet_ke_cua(n1: Any = None, r1: Any = None, n_ke_hoach: Any = None, r: Any = None) -> Optional[Dict[str, int]]:
    """Tham số thiết kế Simon đã kiểm, hoặc None khi không khai tham số nào (một giai đoạn). Khai THIẾU ⇒ TuChoi."""
    ts = {"n1": n1, "r1": r1, "n_ke_hoach": n_ke_hoach, "r": r}
    co = {k: v for k, v in ts.items() if v not in (None, "")}
    if not co:
        return None
    if len(co) < 4:
        thieu = ", ".join(k for k in ts if k not in co)
        raise TuChoi(f"một nhánh — thiết kế hai giai đoạn khai thiếu tham số: {thieu} (khai đủ n1, r1, n_ke_hoach, r "
                     "hoặc bỏ cả bốn cho thiết kế một giai đoạn)")
    tk = {k: _nguyen(v, k) for k, v in co.items()}
    if not (0 <= tk["r1"] < tk["n1"] < tk["n_ke_hoach"] and tk["r1"] <= tk["r"] < tk["n_ke_hoach"]):
        raise TuChoi(f"một nhánh — thiết kế không hợp lệ (cần 0 ≤ r1 < n1 < n và r1 ≤ r < n; đang là r1 = {tk['r1']}, "
                     f"n1 = {tk['n1']}, r = {tk['r']}, n = {tk['n_ke_hoach']})")
    return tk


# ─────────────────────────────── phân tích ───────────────────────────────
def phan_tich(hang: List[Dict[str, Any]], outcome: str, p0: Any, *, n1: Any = None, r1: Any = None,
              n_ke_hoach: Any = None, r: Any = None, giai_doan: Optional[str] = None) -> Dict[str, Any]:
    """Tỷ lệ đáp ứng so với p0 trên `hang` (mỗi dòng một người). Lỗi đặc tả/dữ liệu ⇒ TuChoi."""
    try:
        p0f = float(p0)
    except (TypeError, ValueError) as e:
        raise TuChoi(f"một nhánh — p0 (tỷ lệ đáp ứng không chấp nhận) phải là số ({e})") from e
    if not 0 < p0f < 1:
        raise TuChoi(f"một nhánh — p0 phải nằm trong (0; 1) (đang là {p0})")
    tk = thiet_ke_cua(n1, r1, n_ke_hoach, r)
    y = [_01(h.get(outcome), outcome, i) for i, h in enumerate(hang, 1)]
    n, x = len(y), sum(y)
    if n < 1:
        raise TuChoi("một nhánh — không có người tham gia nào")
    canh_bao: List[str] = []
    ra: Dict[str, Any] = {"cot": {"outcome": outcome, "giai_doan": giai_doan}, "n": n, "x": x, "ty_le": x / n,
                          "p0": p0f, "muc_ktc_chinh": MUC_KTC_CHINH, "nguon": list(NGUON), "canh_bao": canh_bao,
                          "ci_95_clopper_pearson": clopper_pearson(x, n, 0.95)}
    if tk is None:
        p = p_quy_uoc(x, n, p0f)
        return ra | {
            "thiet_ke": "mot_giai_doan", "p_mot_phia": p, "ci_chinh": clopper_pearson(x, n, MUC_KTC_CHINH),
            "bac_bo_h0": p <= 0.05,
            "phuong_phap": ("tỷ lệ đáp ứng so với p0 — phép thử nhị thức chính xác một phía P(X ≥ x | n, p0); "
                            "KTC chính xác Clopper–Pearson 90% hai phía (nhất quán với kiểm định một phía "
                            "α = 0,05) và 95%")}
    if not giai_doan:
        raise TuChoi("một nhánh — thiết kế hai giai đoạn cần cột giai đoạn (1/2) để đếm số đáp ứng giai đoạn 1")
    gd = [_giai_doan(h.get(giai_doan), giai_doan, i) for i, h in enumerate(hang, 1)]
    so_g1 = sum(1 for g in gd if g == 1)
    x1 = sum(v for v, g in zip(y, gd) if g == 1)
    tn1, tr1, tn, tr = tk["n1"], tk["r1"], tk["n_ke_hoach"], tk["r"]
    if so_g1 != tn1:
        raise TuChoi(f"một nhánh — giai đoạn 1 có {so_g1} người, thiết kế khai n1 = {tn1}")
    if n == tn1:
        if x1 > tr1:
            raise TuChoi(f"một nhánh — dữ liệu chỉ có giai đoạn 1 nhưng x1 = {x1} > r1 = {tr1}: theo thiết kế phải "
                         "tuyển tiếp giai đoạn 2 (dừng sai quy tắc — không suy luận được theo thiết kế đã khoá)")
        dung = True
    elif n == tn:
        if x1 <= tr1:
            raise TuChoi(f"một nhánh — x1 = {x1} ≤ r1 = {tr1}: theo thiết kế phải dừng sau giai đoạn 1 nhưng dữ liệu "
                         "có giai đoạn 2 (đi tiếp sai quy tắc)")
        dung = False
    else:
        raise TuChoi(f"một nhánh — cỡ mẫu thực {n} khác cả n1 = {tn1} lẫn n = {tn}: suy luận khi cỡ mẫu giai đoạn 2 "
                     "đổi (Koyama & Chen 2008 mục 4) chưa được dựng — không đoán")

    def f(pi: float) -> float:
        return p_thu_tu_giai_doan(x1, x, tn1, tr1, tn, pi)

    p_pref = f(p0f)
    ci = [_nghich_dao(f, (1 - MUC_KTC_CHINH) / 2), _nghich_dao(f, 1 - (1 - MUC_KTC_CHINH) / 2)]
    bac_bo = (not dung) and x > tr
    if bac_bo != (p_pref <= 0.05 + 1e-12) and not dung:
        canh_bao.append(f"p theo thứ tự giai đoạn {_vn(p_pref, 4)} không khớp quy tắc x > r của thiết kế (α thực của "
                        "thiết kế khác 0,05) — kết luận theo quy tắc đã khoá ở SAP")
    return ra | {
        "thiet_ke": "hai_giai_doan_simon",
        "tham_so_thiet_ke": dict(tk), "x1": x1, "dung_giai_doan_1": dung,
        "p_thu_tu_giai_doan": p_pref, "p_quy_uoc": p_quy_uoc(x, n, p0f), "ci_chinh": ci,
        "uoc_luong_trung_vi": _nghich_dao(f, 0.5), "bac_bo_h0": bac_bo,
        "phuong_phap": ("tỷ lệ đáp ứng so với p0 sau thiết kế hai giai đoạn Simon — p, KTC 90% hai phía và ước lượng "
                        "không chệch trung vị theo thứ tự giai đoạn (Koyama & Chen 2008); kết luận theo quy tắc x > r "
                        "của thiết kế; báo kèm x/n, p quy ước một giai đoạn và KTC Clopper–Pearson 95%")}


def so_doi_chieu(kq: Dict[str, Any]) -> Dict[str, float]:
    """Đại lượng đối chiếu với R/SPSS (số Python thuần, cùng tên khoá với kịch bản R và tệp CSV của SPSS)."""
    ra: Dict[str, float] = {"n": int(kq["n"]), "x": int(kq["x"]), "ty_le": float(kq["ty_le"]),
                            "cp95_duoi": float(kq["ci_95_clopper_pearson"][0]),
                            "cp95_tren": float(kq["ci_95_clopper_pearson"][1]),
                            "ci_duoi": float(kq["ci_chinh"][0]), "ci_tren": float(kq["ci_chinh"][1])}
    if kq["thiet_ke"] == "mot_giai_doan":
        return ra | {"p": float(kq["p_mot_phia"])}
    return ra | {"x1": int(kq["x1"]), "p": float(kq["p_thu_tu_giai_doan"]), "p_quy_uoc": float(kq["p_quy_uoc"]),
                 "trung_vi": float(kq["uoc_luong_trung_vi"])}


# ─────────────────────────────── kịch bản R (base R, không gói) ───────────────────────────────
def kich_ban_r(ts: Dict[str, Any]) -> str:
    """Thân kịch bản R (sau phần đầu chung đọc `df` và hàm `ghi`) — mã ĐỘC LẬP với Python, cùng định nghĩa."""
    tk = thiet_ke_cua(ts.get("n1"), ts.get("r1"), ts.get("n_ke_hoach"), ts.get("r"))
    p0 = float(ts["p0"])
    dong = [f'y <- as.numeric(df[["{ts["outcome"]}"]]); n <- length(y); x <- sum(y); p0 <- {p0!r}',
            'ghi("n", n); ghi("x", x); ghi("ty_le", x / n)',
            'cp <- function(muc) { a <- (1 - muc) / 2; c(ifelse(x == 0, 0, qbeta(a, x, n - x + 1)), '
            'ifelse(x == n, 1, qbeta(1 - a, x + 1, n - x))) }',
            'k95 <- cp(0.95); ghi("cp95_duoi", k95[1]); ghi("cp95_tren", k95[2])',
            'sf <- function(k, m, p) ifelse(k <= 0, 1, ifelse(k > m, 0, pbinom(k - 1, m, p, lower.tail = FALSE)))']
    if tk is None:
        dong += ['k90 <- cp(0.90); ghi("ci_duoi", k90[1]); ghi("ci_tren", k90[2]); ghi("p", sf(x, n, p0))',
                 'print(binom.test(x, n, p0, alternative = "greater"))']
        return "\n".join(dong) + "\n"
    dong += [f'g <- as.numeric(df[["{ts["giai_doan"]}"]]); x1 <- sum(y[g == 1])',
             f'n1 <- {tk["n1"]}; r1 <- {tk["r1"]}; nk <- {tk["n_ke_hoach"]}; n2 <- nk - n1',
             'f <- function(p) if (x1 <= r1) sf(x1, n1, p) else '
             'sum(sapply((r1 + 1):n1, function(a) dbinom(a, n1, p) * sf(x - a, n2, p)))',
             'nd <- function(muc) { lo <- 1e-15; hi <- 1 - 1e-15; if (f(lo) >= muc) return(0); '
             'if (f(hi) <= muc) return(1); uniroot(function(p) f(p) - muc, c(lo, hi), tol = 1e-13)$root }',
             'ghi("x1", x1); ghi("p", f(p0)); ghi("p_quy_uoc", sf(x, n, p0))',
             'ghi("ci_duoi", nd(0.05)); ghi("ci_tren", nd(0.95)); ghi("trung_vi", nd(0.5))',
             'cat("p theo thu tu giai doan =", f(p0), "\\n")']
    return "\n".join(dong) + "\n"


# ─────────────────────────────── kịch bản SPSS (biến đổi dạng đóng + chia đôi) ───────────────────────────────
#: số lần chia đôi khi nghịch đảo hàm p trong SPSS (2⁻⁸⁰ — dưới sai số dấu phẩy động)
SO_LAN_CHIA_DOI = 80


def _spss_p_tai(tk: Dict[str, int], bien_pi: str, ra: str) -> List[str]:
    """Dòng SPSS gán `ra` = p theo thứ tự giai đoạn tại π = `bien_pi` (cùng định nghĩa `p_thu_tu_giai_doan`)."""
    n1, r1, n2 = tk["n1"], tk["r1"], tk["n_ke_hoach"] - tk["n1"]
    return ["DO IF (x1 <= " + str(r1) + ").",
            f"  COMPUTE {ra} = 1.",
            f"  IF (x1 > 0) {ra} = 1 - CDF.BINOM(x1 - 1, {n1}, {bien_pi}).",
            "ELSE.",
            f"  COMPUTE {ra} = 0.",
            f"  LOOP #a = {r1 + 1} TO {n1}.",
            "    COMPUTE #k = x - #a.",
            "    COMPUTE #s = 0.",
            "    DO IF (#k <= 0).",
            "      COMPUTE #s = 1.",
            f"    ELSE IF (#k <= {n2}).",
            f"      COMPUTE #s = 1 - CDF.BINOM(#k - 1, {n2}, {bien_pi}).",
            "    END IF.",
            f"    COMPUTE {ra} = {ra} + PDF.BINOM(#a, {n1}, {bien_pi}) * #s.",
            "  END LOOP.",
            "END IF."]


def kich_ban_spss(ts: Dict[str, Any], ra_csv: str) -> List[str]:
    """Thân cú pháp SPSS (sau GET DATA chung) — số đối chiếu ghi CSV cùng tên khoá với `so_doi_chieu`."""
    tk = thiet_ke_cua(ts.get("n1"), ts.get("r1"), ts.get("n_ke_hoach"), ts.get("r"))
    p0 = repr(float(ts["p0"]))
    y = ts["outcome"]

    def cp(muc: float, duoi: str, tren: str) -> List[str]:
        a = repr((1 - muc) / 2)
        return [f"COMPUTE {duoi} = 0.", f"IF (x > 0) {duoi} = IDF.BETA({a}, x, n - x + 1).",
                f"COMPUTE {tren} = 1.", f"IF (x < n) {tren} = IDF.BETA(1 - {a}, x + 1, n - x)."]

    dong = [f"FREQUENCIES VARIABLES={y}.", f"COMPUTE mn_y = {y}.",
            "AGGREGATE /OUTFILE=* MODE=ADDVARIABLES /n=N(mn_y) /x=SUM(mn_y).", "COMPUTE ty_le = x / n.",
            *cp(0.95, "cp95_duoi", "cp95_tren")]
    luu = f"SAVE TRANSLATE /OUTFILE='{ra_csv}' /TYPE=CSV /ENCODING='UTF8' /FIELDNAMES /CELLS=VALUES /REPLACE /KEEP="
    if tk is None:
        giu = "n x ty_le cp95_duoi cp95_tren ci_duoi ci_tren p"
        dong += [*cp(0.90, "ci_duoi", "ci_tren"), "COMPUTE p = 1.", f"IF (x > 0) p = 1 - CDF.BINOM(x - 1, n, {p0}).",
                 "SELECT IF $CASENUM = 1.", f"FORMATS {giu} (F24.15).", luu + giu + "."]
        return dong
    giu = "n x ty_le cp95_duoi cp95_tren x1 p p_quy_uoc ci_duoi ci_tren trung_vi"
    dong += [f"COMPUTE mn_y1 = mn_y * ({ts['giai_doan']} = 1).",
             "AGGREGATE /OUTFILE=* MODE=ADDVARIABLES /x1=SUM(mn_y1).", "SELECT IF $CASENUM = 1.",
             "COMPUTE p_quy_uoc = 1.", f"IF (x > 0) p_quy_uoc = 1 - CDF.BINOM(x - 1, n, {p0}).",
             f"COMPUTE mn_pi = {p0}.", *_spss_p_tai(tk, "mn_pi", "p")]
    for ten, muc in (("ci_duoi", 0.05), ("ci_tren", 0.95), ("trung_vi", 0.5)):
        # f(π) tăng theo π: chia đôi trên [0; 1]; biên x = 0 hay x = n như `_nghich_dao`
        dong += ["COMPUTE mn_lo = 0.", "COMPUTE mn_hi = 1.",
                 f"LOOP #i = 1 TO {SO_LAN_CHIA_DOI}.",
                 "  COMPUTE mn_pi = (mn_lo + mn_hi) / 2.",
                 *("  " + d for d in _spss_p_tai(tk, "mn_pi", "mn_f")),
                 f"  DO IF (mn_f < {muc!r}).", "    COMPUTE mn_lo = mn_pi.", "  ELSE.", "    COMPUTE mn_hi = mn_pi.",
                 "  END IF.", "END LOOP.", f"COMPUTE {ten} = (mn_lo + mn_hi) / 2."]
    dong += [f"FORMATS {giu} (F24.15).", luu + giu + "."]
    return dong


def ten_khoa_doi_chieu(ts: Dict[str, Any]) -> Sequence[str]:
    """Tên khoá R/SPSS ghi ra theo thiết kế (để bộ so khớp biết khoá nào phải có)."""
    chung = ("n", "x", "ty_le", "cp95_duoi", "cp95_tren", "ci_duoi", "ci_tren", "p")
    tk = thiet_ke_cua(ts.get("n1"), ts.get("r1"), ts.get("n_ke_hoach"), ts.get("r"))
    return chung if tk is None else (*chung, "x1", "p_quy_uoc", "trung_vi")
