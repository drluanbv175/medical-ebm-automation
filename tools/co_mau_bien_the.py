#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Bộ tính CỠ MẪU / LỰC riêng cho biến thể thiết kế (G3 của `tools/bien_the_thiet_ke.py`) — 01/12/2026.

VÌ SAO CÓ
=========
Lớp biến thể thiết kế (G1-AUTO-02f) đòi khối `co_mau` cho biến thể có cỡ mẫu RIÊNG (công thức của mã chuỗi ở G3
không đại diện cho thiết kế). Bản đầu chỉ kiểm «có khai» — con số do thống kê viên tính, máy không đo lại được (⚪).
Mô-đun này dựng bộ tính TẤT ĐỊNH cho hai biến thể có công thức chuẩn, để con số khai trong `co_mau.ket_qua` được máy
tính lại:

  • stepped_wedge — Hussey MA, Hughes JP. Contemp Clin Trials 2007;28:182–91 (PMID 16829207): mô hình hiệu ứng cụm
    ngẫu nhiên + hiệu ứng thời gian cố định, cắt ngang lặp lại; phương sai ước lượng hiệu quả θ̂ dạng đóng
        Var(θ̂) = I·σ²·(σ² + T·τ²) / [(I·U − W)·σ² + (U² + I·T·U − T·W − I·V)·τ²]
    với I cụm, T giai đoạn (= số bước + 1), σ² = σ_e²/N (phương sai trung bình cụm–giai đoạn, N người mỗi cụm mỗi giai
    đoạn), τ² phương sai giữa cụm; U = ΣX_ij, W = Σ_j(Σ_i X_ij)², V = Σ_i(Σ_j X_ij)². Từ ICC ρ và độ lệch chuẩn tổng σ:
    τ² = ρ·σ², σ_e² = (1 − ρ)·σ². Lực (hai phía) = Φ(|θ|/SE − z₁₋α/₂). Kết cục nhị phân: σ = √(p̄(1 − p̄)) (xấp xỉ
    chuẩn của cùng bài). Số cụm chia đều cho các bước.
  • single_arm — Simon R. Control Clin Trials 1989;10:1–10 (PMID 2702835): thiết kế hai giai đoạn TỐI ƯU (EN(p0) nhỏ
    nhất) và MINIMAX (n nhỏ nhất, hoà thì EN(p0) nhỏ hơn) — tìm CHÍNH XÁC trên phân phối nhị thức: giai đoạn 1 n1 người,
    ≤ r1 đáp ứng ⇒ dừng; tổng ≤ r đáp ứng trên n người ⇒ không đáng nghiên cứu tiếp. Ràng buộc P(đi tiếp | p0) ≤ α (một
    phía), P(đi tiếp | p1) ≥ 1 − β.

CHƯA ĐO ĐƯỢC (⚪ — việc hệ phải xây tiếp, KHÔNG xanh): n_of_1, interrupted_time_series, before_after, case_series,
mendelian_randomization — chưa có bộ tính; `co_mau` của chúng vẫn do thống kê viên tính và khai nguồn.

Chỉ tính toán — không đọc/ghi tệp, không gọi mạng. Effect size, ICC, p0/p1 phải có NGUỒN (khai ở `co_mau.nguon`) — bộ
tính không bịa tham số.

    python3 tools/co_mau_bien_the.py stepped-wedge --buoc 4 --n 20 --icc 0.05 --sd 10 --hieu-ung 4
    python3 tools/co_mau_bien_the.py simon --p0 0.10 --p1 0.30
"""

from __future__ import annotations

import argparse
import math
import sys
from statistics import NormalDist
from typing import Any, Dict, List, Mapping, Optional

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

_N = NormalDist()

#: Biến thể có bộ tính ↔ hàm kiểm khối `co_mau.tham_so` (dùng ở bien_the_thiet_ke.kiem).
BIEN_THE_CO_BO_TINH = ("stepped_wedge", "single_arm")
BIEN_THE_CHUA_CO_BO_TINH = ("n_of_1", "interrupted_time_series", "before_after", "case_series",
                            "mendelian_randomization")
SO_CUM_TOI_DA = 2000
N_SIMON_TOI_DA = 400


# ───────────────────────────────────────────────────────────────────────────── stepped-wedge (Hussey & Hughes 2007)
def _ma_tran_x(so_cum: int, so_buoc: int) -> List[List[int]]:
    """X_ij = 1 khi cụm i đã chuyển sang can thiệp ở giai đoạn j. Giai đoạn 0: mọi cụm là chứng; nhóm g (1..so_buoc)
    chuyển ở giai đoạn g; số cụm chia đều cho các bước."""
    moi_buoc = so_cum // so_buoc
    return [[1 if j >= 1 + i // moi_buoc else 0 for j in range(so_buoc + 1)] for i in range(so_cum)]


def phuong_sai_stepped_wedge(so_cum: int, so_buoc: int, n_moi_cum_ky: float, icc: float, sd: float) -> float:
    """Var(θ̂) theo Hussey & Hughes 2007 (công thức dạng đóng ở docstring mô-đun)."""
    if so_buoc < 1 or so_cum < so_buoc or so_cum % so_buoc:
        raise ValueError(f"so_cum={so_cum} phải là bội dương của so_buoc={so_buoc} (chia đều cụm cho các bước)")
    if not (n_moi_cum_ky > 0 and sd > 0 and 0 <= icc < 1):
        raise ValueError("cần n_moi_cum_ky > 0, sd > 0, 0 ≤ icc < 1")
    x = _ma_tran_x(so_cum, so_buoc)
    t = so_buoc + 1
    i_ = so_cum
    sigma2 = (1 - icc) * sd * sd / n_moi_cum_ky
    tau2 = icc * sd * sd
    u = sum(map(sum, x))
    w = sum(sum(x[i][j] for i in range(i_)) ** 2 for j in range(t))
    v = sum(sum(hang) ** 2 for hang in x)
    mau = (i_ * u - w) * sigma2 + (u * u + i_ * t * u - t * w - i_ * v) * tau2
    return i_ * sigma2 * (sigma2 + t * tau2) / mau


def luc_stepped_wedge(so_cum: int, so_buoc: int, n_moi_cum_ky: float, icc: float, sd: float, hieu_ung: float,
                      alpha: float = 0.05) -> float:
    """Lực hai phía của thử nghiệm stepped-wedge (Hussey & Hughes 2007)."""
    se = math.sqrt(phuong_sai_stepped_wedge(so_cum, so_buoc, n_moi_cum_ky, icc, sd))
    return _N.cdf(abs(hieu_ung) / se - _N.inv_cdf(1 - alpha / 2))


def so_cum_stepped_wedge(so_buoc: int, n_moi_cum_ky: float, icc: float, sd: float, hieu_ung: float,
                         alpha: float = 0.05, luc: float = 0.80) -> Dict[str, Any]:
    """Số cụm NHỎ NHẤT (bội của số bước) đạt lực mong muốn. Không đạt trong SO_CUM_TOI_DA ⇒ ValueError."""
    for so_cum in range(so_buoc, SO_CUM_TOI_DA + 1, so_buoc):
        p = luc_stepped_wedge(so_cum, so_buoc, n_moi_cum_ky, icc, sd, hieu_ung, alpha)
        if p >= luc:
            return {"so_cum": so_cum, "so_buoc": so_buoc, "so_giai_doan": so_buoc + 1, "luc": p,
                    "tong_nguoi": round(so_cum * (so_buoc + 1) * n_moi_cum_ky)}
    raise ValueError(f"không đạt lực {luc:.0%} với ≤ {SO_CUM_TOI_DA} cụm — xem lại hiệu ứng/ICC/số người mỗi cụm")


# ───────────────────────────────────────────────────────────────────────────── Simon hai giai đoạn (Simon 1989)
def _pmf(n: int, p: float) -> List[float]:
    return [math.comb(n, k) * p ** k * (1 - p) ** (n - k) for k in range(n + 1)]


def _cdf(pmf: List[float]) -> List[float]:
    ra, s = [], 0.0
    for x in pmf:
        s += x
        ra.append(min(s, 1.0))
    return ra


def _n_mot_giai_doan(p0: float, p1: float, alpha: float, beta: float) -> int:
    za, zb = _N.inv_cdf(1 - alpha), _N.inv_cdf(1 - beta)
    return math.ceil(((za * math.sqrt(p0 * (1 - p0)) + zb * math.sqrt(p1 * (1 - p1))) / (p1 - p0)) ** 2)


def simon_hai_giai_doan(p0: float, p1: float, alpha: float = 0.05, beta: float = 0.20,
                        n_toi_da: Optional[int] = None) -> Dict[str, Dict[str, Any]]:
    """{"toi_uu": thiết kế, "minimax": thiết kế}; mỗi thiết kế {r1, n1, r, n, en_p0, pet_p0, alpha_thuc, luc_thuc}.

    Tìm chính xác: với mỗi (n, n1, r1), r nhỏ nhất thoả P(đi tiếp | p0) ≤ α (giảm dần theo r — tìm nhị phân); lực cũng
    giảm theo r nên r nhỏ nhất đó là ứng viên duy nhất cần kiểm lực."""
    if not (0 < p0 < p1 < 1):
        raise ValueError("cần 0 < p0 < p1 < 1")
    if not (0 < alpha < 0.5 and 0 < beta < 0.5):
        raise ValueError("cần 0 < alpha, beta < 0,5")
    n1_mot = _n_mot_giai_doan(p0, p1, alpha, beta)
    n_toi_da = min(N_SIMON_TOI_DA, n_toi_da or max(2 * n1_mot, n1_mot + 15))
    pmf0 = [_pmf(m, p0) for m in range(n_toi_da + 1)]
    pmf1 = [_pmf(m, p1) for m in range(n_toi_da + 1)]
    cdf0 = [_cdf(x) for x in pmf0]
    cdf1 = [_cdf(x) for x in pmf1]

    def _di_tiep(pmf, cdf, n1: int, r1: int, n2: int, r: int) -> float:
        # P(X1 > r1 và X1 + X2 > r)
        s = 0.0
        for x1 in range(r1 + 1, n1 + 1):
            k = r - x1
            s += pmf[n1][x1] * (1.0 if k < 0 else 0.0 if k >= n2 else 1.0 - cdf[n2][k])
        return s

    toi_uu: Optional[Dict[str, Any]] = None
    minimax: Optional[Dict[str, Any]] = None
    for n in range(2, n_toi_da + 1):
        for n1 in range(1, n):
            n2 = n - n1
            for r1 in range(0, n1):
                pet0 = cdf0[n1][r1]
                en0 = n1 + (1 - pet0) * n2
                if toi_uu is not None and minimax is not None and en0 >= toi_uu["en_p0"]:
                    continue  # không thể tốt hơn tối ưu; minimax đã chốt ở n nhỏ hơn
                lo, hi = r1, n - 1
                if _di_tiep(pmf0, cdf0, n1, r1, n2, hi) > alpha:
                    continue
                while lo < hi:
                    mid = (lo + hi) // 2
                    if _di_tiep(pmf0, cdf0, n1, r1, n2, mid) <= alpha:
                        hi = mid
                    else:
                        lo = mid + 1
                luc_thuc = _di_tiep(pmf1, cdf1, n1, r1, n2, lo)
                if luc_thuc < 1 - beta:
                    continue
                tk = {"r1": r1, "n1": n1, "r": lo, "n": n, "en_p0": en0, "pet_p0": pet0,
                      "alpha_thuc": _di_tiep(pmf0, cdf0, n1, r1, n2, lo), "luc_thuc": luc_thuc}
                if toi_uu is None or (en0, n) < (toi_uu["en_p0"], toi_uu["n"]):
                    toi_uu = tk
                if minimax is None or (n == minimax["n"] and en0 < minimax["en_p0"]):
                    minimax = tk
    if toi_uu is None or minimax is None:
        raise ValueError(f"không tìm được thiết kế với n ≤ {n_toi_da}")
    return {"toi_uu": toi_uu, "minimax": minimax}


def mo_ta_simon(tk: Mapping[str, Any]) -> str:
    return (f"{tk['r1']}/{tk['n1']} → {tk['r']}/{tk['n']} (EN(p0) = {tk['en_p0']:.1f}; PET(p0) = {tk['pet_p0']:.2f}; "
            f"α thực = {tk['alpha_thuc']:.3f}; lực thực = {tk['luc_thuc']:.3f})")


# ───────────────────────────────────────────────────────────────────────────── kiểm khối co_mau.tham_so
_THAM_SO = {
    "stepped_wedge": (("so_buoc", "số bước chuyển"), ("n_moi_cum_ky", "số người mỗi cụm mỗi giai đoạn"),
                      ("icc", "ICC"), ("sd", "độ lệch chuẩn kết cục (nhị phân: √(p̄(1−p̄)))"),
                      ("hieu_ung", "hiệu ứng cần phát hiện (cùng đơn vị với sd)")),
    "single_arm": (("p0", "tỷ lệ đáp ứng không chấp nhận"), ("p1", "tỷ lệ đáp ứng mong muốn")),
}


def _so(v: Any) -> Optional[float]:
    if isinstance(v, bool):
        return None
    try:
        return float(str(v).replace(",", "."))
    except (TypeError, ValueError):
        return None


def tinh(ma: str, tham_so: Mapping[str, Any]) -> Dict[str, Any]:
    """{loi: [..], ket_qua: dict|None, mo_ta: str, can_co: [chuỗi phải có trong co_mau.ket_qua]}."""
    loi: List[str] = []
    so = {}
    for khoa, nhan in _THAM_SO.get(ma, ()):
        x = _so(tham_so.get(khoa))
        if x is None:
            loi.append(f"co_mau.tham_so thiếu/không phải số «{khoa}» — {nhan}")
        so[khoa] = x
    alpha = _so(tham_so.get("alpha")) or 0.05
    if loi:
        return {"loi": loi, "ket_qua": None, "mo_ta": "", "can_co": []}
    try:
        if ma == "stepped_wedge":
            luc = _so(tham_so.get("luc")) or 0.80
            buoc = int(so["so_buoc"])
            if buoc != so["so_buoc"]:
                raise ValueError("so_buoc phải là số nguyên")
            kq = so_cum_stepped_wedge(buoc, so["n_moi_cum_ky"], so["icc"], so["sd"], so["hieu_ung"], alpha, luc)
            so_cum = _so(tham_so.get("so_cum"))
            if so_cum is not None:
                luc_khai = luc_stepped_wedge(int(so_cum), buoc, so["n_moi_cum_ky"], so["icc"], so["sd"],
                                             so["hieu_ung"], alpha)
                if luc_khai < luc:
                    loi.append(f"so_cum={int(so_cum)} chỉ đạt lực {luc_khai:.1%} < {luc:.0%} (Hussey & Hughes 2007) "
                               f"— cần ≥ {kq['so_cum']} cụm")
                kq = {**kq, "so_cum": int(so_cum), "luc": luc_khai,
                      "tong_nguoi": round(int(so_cum) * (buoc + 1) * so["n_moi_cum_ky"])}
            mo_ta = (f"{kq['so_cum']} cụm × {buoc} bước ({kq['so_giai_doan']} giai đoạn), {kq['tong_nguoi']} người; "
                     f"lực {kq['luc']:.1%} (Hussey & Hughes 2007, α hai phía {alpha})")
            return {"loi": loi, "ket_qua": kq, "mo_ta": mo_ta, "can_co": [f"{kq['so_cum']} cụm"]}
        if ma == "single_arm":
            beta = _so(tham_so.get("beta")) or 0.20
            loai = str(tham_so.get("loai") or "toi_uu")
            if loai not in ("toi_uu", "minimax"):
                raise ValueError("loai phải là «toi_uu» hoặc «minimax»")
            tk = simon_hai_giai_doan(so["p0"], so["p1"], alpha, beta)[loai]
            mo_ta = f"Simon 1989 {loai.replace('_', ' ')}: {mo_ta_simon(tk)}"
            return {"loi": loi, "ket_qua": tk, "mo_ta": mo_ta,
                    "can_co": [f"{tk['r1']}/{tk['n1']}", f"{tk['r']}/{tk['n']}"]}
    except ValueError as exc:
        return {"loi": [f"bộ tính không chạy được: {exc}"], "ket_qua": None, "mo_ta": "", "can_co": []}
    return {"loi": [], "ket_qua": None, "mo_ta": "", "can_co": []}


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Bộ tính cỡ mẫu riêng cho biến thể thiết kế (stepped-wedge, Simon).")
    sub = ap.add_subparsers(dest="lenh", required=True)
    sw = sub.add_parser("stepped-wedge", help="Hussey & Hughes 2007")
    sw.add_argument("--buoc", type=int, required=True)
    sw.add_argument("--n", type=float, required=True, help="số người mỗi cụm mỗi giai đoạn")
    sw.add_argument("--icc", type=float, required=True)
    sw.add_argument("--sd", type=float, required=True)
    sw.add_argument("--hieu-ung", type=float, required=True)
    sw.add_argument("--alpha", type=float, default=0.05)
    sw.add_argument("--luc", type=float, default=0.80)
    si = sub.add_parser("simon", help="Simon 1989 hai giai đoạn")
    si.add_argument("--p0", type=float, required=True)
    si.add_argument("--p1", type=float, required=True)
    si.add_argument("--alpha", type=float, default=0.05)
    si.add_argument("--beta", type=float, default=0.20)
    a = ap.parse_args(argv)
    try:
        if a.lenh == "stepped-wedge":
            kq = so_cum_stepped_wedge(a.buoc, a.n, a.icc, a.sd, a.hieu_ung, a.alpha, a.luc)
            print(f"Stepped-wedge: {kq['so_cum']} cụm × {a.buoc} bước ({kq['so_giai_doan']} giai đoạn), "
                  f"{kq['tong_nguoi']} người; lực {kq['luc']:.1%} — Hussey & Hughes 2007 (PMID 16829207)")
        else:
            kq = simon_hai_giai_doan(a.p0, a.p1, a.alpha, a.beta)
            print(f"Simon tối ưu : {mo_ta_simon(kq['toi_uu'])}")
            print(f"Simon minimax: {mo_ta_simon(kq['minimax'])}  — Simon 1989 (PMID 2702835)")
    except ValueError as exc:
        print(f"❌ {exc}")
        return 1
    print("Tham số (effect size, ICC, p0/p1) phải có nguồn — cần bác sĩ kiểm chứng.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
