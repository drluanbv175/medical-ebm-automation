#!/usr/bin/env python3
"""
run_g3_auto.py — Cổng G3: Tính cỡ mẫu tự động
Đọc G0+G1 checkpoints → tính cỡ mẫu với công thức thật → A4 .md + .docx + G3_checkpoint.json
"""
import argparse
import json
import math
import re
import sys

# Windows: stdout mặc định cp1252 giết print() tiếng Việt — ép UTF-8 (chốt BH55/R4)
import sys as _sys_r4
import time
from datetime import datetime
from fractions import Fraction
from pathlib import Path

for _s_r4 in (_sys_r4.stdout, _sys_r4.stderr):
    try:
        _s_r4.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

BASE = Path(__file__).resolve().parent.parent
TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))
sys.path.insert(0, str(TOOLS))

import bien_the_thiet_ke as BTTK  # noqa: E402  (biến thể thiết kế — cỡ mẫu theo bộ tính riêng, 04/12/2026)
import co_mau_bien_the as CMBT  # noqa: E402  (bù mất theo dõi theo từng nhóm — 24/12/2026)
import g3_quality_gate as G3Q  # noqa: E402  (hợp đồng CHẤT LƯỢNG riêng G3)
import gate_contract as GC  # noqa: E402  (hợp đồng DỪNG dùng chung)
import khung_de_tai as KDT  # noqa: E402  (kiểu ghép, số chứng mỗi ca, tỷ lệ phân bổ đọc từ lời G1)
import pipeline_freshness as PF  # noqa: E402  (mốc sinh checkpoint — luật độ tươi, 05/12/2026)
import quet_dien_sai_kieu as QDSK  # noqa: E402  (quy ước số tiếng Việt — chốt «điền sai kiểu», 23/11/2026)
import skill_standards as S  # noqa: E402  (bản đồ chuẩn báo cáo theo thiết kế)
import ten_de_tai as TDT  # noqa: E402  (tên đề tài chính thức — 15/11/2026)

# THÊM 2026-07-19 (audit vòng 3, D1 — NGHIÊM TRỌNG): 3 thiết kế KHÔNG dùng
# công thức cỡ mẫu power/effect size truyền thống — n_adjusted=0 là CÓ CHỦ
# ĐÍCH (kèm formula_used giải thích phương pháp thay thế: RIS/TSA cho sr_ma,
# pmsampsize cho prediction, bão hòa dữ liệu cho qualitative), KHÔNG phải
# "thiếu effect size" (lỗi thật). Hằng số DÙNG CHUNG giữa guardrail (không
# hard-block) và generate_artifact (không hiện nhầm thông báo "chưa tính
# được — cần effect size").
N_NOT_APPLICABLE_DESIGNS = {"sr_ma", "prediction", "qualitative"}
# Khung cỡ mẫu THAY THẾ của 3 thiết kế trên — ghi ở bảng tham số A4 thay hàng α/lực (15/11/2026).
KHUNG_CO_MAU_THAY_THE = {
    "qualitative": "Bão hoà dữ liệu (lấy mẫu có chủ đích; không dùng công thức lực mẫu/độ chính xác)",
    "sr_ma": "Cỡ thông tin cần thiết (RIS) / phân tích tuần tự (TSA) trên dữ liệu cộng dồn",
    "prediction": "Tiêu chí Riley 2020 (pmsampsize; BMJ 2020;368:m441, PMID 32188600)",
}

# Hệ số z phổ biến (6 chữ số thập phân — khớp scipy.stats.norm.ppf để tránh
# lệch 1 đơn vị ở biên math.ceil() khi phải dùng bảng dự phòng không scipy)
Z_TABLE = {
    0.20: 0.841621,
    0.15: 1.036433,
    0.10: 1.281552,
    0.05: 1.644854,
    0.025: 1.959964,
    0.01: 2.326348,
    0.005: 2.575829,
}

def z(p):
    """
    Tính z-score từ xác suất một phía.
    SỬA 2026-07-06: khi không có scipy, tra Z_TABLE bằng key float thô
    (vd `1 - power`) sai lệch do sai số dấu phẩy động — `1 - 0.80` cho
    ra 0.19999999999999996, không khớp khóa 0.20 → âm thầm rơi về mặc
    định 1.960 (sai gần gấp đôi cho power=80%), làm MỌI cỡ mẫu tính ra
    lớn gấp ~2 lần giá trị đúng. Nay làm tròn khóa trước khi tra, và
    báo lỗi rõ ràng thay vì âm thầm dùng giá trị mặc định sai khi thiếu
    scipy lẫn giá trị trong bảng.
    """
    try:
        from scipy.stats import norm
        return norm.ppf(1 - p)
    except ImportError:
        key = round(p, 4)
        if key not in Z_TABLE:
            raise InvalidEffectSizeError(
                f"Không có scipy và p={p} (làm tròn {key}) không có trong Z_TABLE dự phòng "
                "— cài `pip install scipy` hoặc bổ sung giá trị vào Z_TABLE; "
                "không tự ý dùng z mặc định vì sẽ làm sai cỡ mẫu."
            )
        return Z_TABLE[key]

def n_two_proportion(p1, p2, alpha=0.05, power=0.80, continuity_correction=False):
    """Cỡ mẫu so sánh hai tỷ lệ (two-sided).

    continuity_correction=False (mặc định, KHÔNG đổi để không phá vỡ giá trị
    đã khóa ở tests/test_gate_g3_formulas.py::test_known_case) giữ nguyên xấp
    xỉ chuẩn cổ điển. Khi True, áp hiệu chỉnh liên tục Fleiss, Tytun & Ury
    (1980) — xem n_two_proportion_auto() để tự động quyết định khi nào cần,
    theo đúng ngưỡng doctrine co-mau-nghien-cuu.md dòng 69 ("với cỡ mẫu nhỏ/
    tỷ lệ gần biên dùng hiệu chỉnh liên tục")."""
    if not (0 < p1 < 1) or not (0 < p2 < 1):
        raise InvalidEffectSizeError(f"p1, p2 phải trong (0,1), nhận được p1={p1}, p2={p2}")
    if abs(p1 - p2) < 0.001:
        raise InvalidEffectSizeError(
            f"p1={p1} và p2={p2} gần như bằng nhau (không có hiệu quả để phát hiện) — "
            "cần chênh lệch tỷ lệ thực tế khác 0."
        )
    za = z(alpha / 2)
    zb = z(1 - power)
    pooled = (p1 + p2) / 2
    num = (za * math.sqrt(2 * pooled * (1 - pooled)) + zb * math.sqrt(p1 * (1 - p1) + p2 * (1 - p2))) ** 2
    denom = (p1 - p2) ** 2
    n = num / denom
    if continuity_correction:
        # SỬA 2026-07-24 (vòng lặp kiểm tra-hoàn thiện vòng 15, phát hiện
        # MEDIUM): Fleiss JL, Levin B, Paik MC. Statistical Methods for Rates
        # and Proportions, 3rd ed., 2003 — công thức 3.19 (Fleiss, Tytun & Ury
        # 1980): n' = n/4 × [1 + sqrt(1 + 4/(n×δ))]², δ=|p1-p2|. Luôn cho
        # n' ≥ n (bảo thủ hơn) — chính xác hơn xấp xỉ chuẩn khi n nhỏ/tỷ lệ
        # gần biên (kiểm định z rời rạc, không liên tục).
        delta = abs(p1 - p2)
        n = n / 4 * (1 + math.sqrt(1 + 4 / (n * delta))) ** 2
    return math.ceil(n)


#: 23/11/2026 — nguồn công thức cỡ mẫu bệnh–chứng ghép cặp cá thể (đã tra PubMed, kiểm rút bài: chưa rút)
NGUON_DUPONT = "Dupont WD. Power calculations for matched case-control studies. Biometrics 1988;44:1157–68 (PMID 3233252)"


def p1_ghep_cap_dupont(p0, odds_ratio, phi):
    """Xác suất phơi nhiễm ở CA (p1) sao cho OR CÓ ĐIỀU KIỆN của cặp lệch p10/p01 = ψ (24/11/2026).

    Bảng cặp ca–chứng: p11 = p1p0 + φs, p10 = p1q0 − φs, p01 = q1p0 − φs, p00 = q1q0 + φs với s = √(p1q1p0q0). ψ là OR
    mà phân tích ghép cặp (hồi quy logistic có điều kiện / McNemar) ƯỚC LƯỢNG — đúng định nghĩa Dupont 1988 theo tài
    liệu Stata [PSS] power mcc (Methods and formulas: θ = p1q0/p0q1 nếu ρ = 0 và θ = p10/p01 nếu ρ ≠ 0) và StatsDirect.
    φ = 0 ⇒ nghiệm đóng p1 = ψp0/(1 + p0(ψ − 1)). φ > 0 ⇒ giải f(p1) = p10 − ψ·p01 = 0 bằng chia đôi trên miền mọi ô
    bảng cặp > 0; quét lưới xác nhận nghiệm DUY NHẤT (không/nhiều nghiệm ⇒ InvalidEffectSizeError, không chọn bừa)."""
    p0, psi, phi = float(p0), float(odds_ratio), float(phi)
    q0 = 1 - p0
    if phi == 0:
        return psi * p0 / (1 + p0 * (psi - 1))

    def o_bang(p1):
        s = math.sqrt(p1 * (1 - p1) * p0 * q0)
        return p1 * p0 + phi * s, p1 * q0 - phi * s, (1 - p1) * p0 - phi * s, (1 - p1) * q0 + phi * s

    def f(p1):
        o = o_bang(p1)
        return o[1] - psi * o[2]

    hop_le = [x / 4000 for x in range(1, 4000) if min(o_bang(x / 4000)) > 0]
    doi_dau = [(a, b) for a, b in zip(hop_le, hop_le[1:]) if b - a < 0.0003 and (f(a) < 0) != (f(b) < 0)]
    if len(doi_dau) != 1:
        raise InvalidEffectSizeError(
            f"φ = {phi}, p0 = {p0}, OR = {psi}: không có đúng một p1 làm p10/p01 = OR trên miền bảng cặp hợp lệ "
            f"({len(doi_dau)} nghiệm) — kiểm lại φ và p0")
    lo, hi = doi_dau[0]
    for _ in range(200):
        giua = (lo + hi) / 2
        if (f(giua) < 0) == (f(lo) < 0):
            lo = giua
        else:
            hi = giua
    return (lo + hi) / 2


def n_ghep_cap_dupont(p0, odds_ratio, so_chung, phi, alpha=0.05, power=0.80):
    """Số BỘ GHÉP (= số ca) cần cho bệnh–chứng ghép cặp CÁ THỂ 1 ca : M chứng (Dupont 1988, PMID 3233252).

    Tham số: p0 = xác suất phơi nhiễm ở chứng, ψ = OR CÓ ĐIỀU KIỆN cần phát hiện (p10/p01 — p1_ghep_cap_dupont), M = số
    chứng mỗi ca, φ = hệ số tương quan phơi nhiễm giữa ca và chứng cùng bộ. Xác suất chứng phơi nhiễm khi ca phơi nhiễm /
    không phơi nhiễm p0+ = (p1·p0 + φ√(p1q1p0q0))/p1, p0− = (p0·q1 − φ√(p1q1p0q0))/q1. Với m = 1…M (bộ có m người phơi
    nhiễm, mang thông tin): t_m = p1·C(M, m−1)·p0+^(m−1)·q0+^(M−m+1) + q1·C(M, m)·p0−^m·q0−^(M−m); kỳ vọng và phương sai
    số ca phơi nhiễm trong các bộ đó dưới ψ và dưới H0 (ψ = 1) ⇒ n = [z_{α/2}√Σν₁ + z_β√Σν_ψ]² / (Σe₁ − Σe_ψ)².
    Đối chiếu (24/11/2026): 8 ví dụ đã công bố của Stata [PSS] power mcc (p0 0,22; OR 1,7: 285 · 1:2 ⇒ 210 · φ 0,56 ⇒
    703 · φ 0,40–0,60 ⇒ 503/553/613/687/779) và 2 ví dụ StatsDirect (p0 0,3; OR 2; φ 0,2: 180 · 1:3 ⇒ 108) trùng TUYỆT
    ĐỐI. epiR 3.0.1 epi.sscc(method = "matched") dùng p1 = ψp0/(1 + p0(ψ − 1)) cả khi φ ≠ 0 (OR biên, không phải OR mà
    phân tích ghép cặp ước lượng) nên chỉ trùng khi φ = 0. Ví dụ Dupont 1988 tr. 1164 (p0 0,6; φ 0,2; ψ 3; lực 0,8) ⇒
    79,73 cặp (80) và 49,94 bộ 1:3 (50) — epiR in 81/51; CHƯA đối chiếu được với bảng/ví dụ trong toàn văn bài gốc
    (JSTOR, không bản truy cập mở, ngoài sổ uỷ quyền NXB). Trả số bộ ghép KHÔNG làm tròn. Tham số ngoài miền ⇒
    InvalidEffectSizeError (không kẹp)."""
    p0, psi, phi = float(p0), float(odds_ratio), float(phi)
    if not (0 < p0 < 1):
        raise InvalidEffectSizeError(f"p0 (xác suất phơi nhiễm ở chứng) phải trong (0,1), nhận được {p0}")
    if psi <= 0 or psi == 1:
        raise InvalidEffectSizeError(f"OR phải dương và khác 1, nhận được {psi}")
    if isinstance(so_chung, bool) or int(so_chung) != so_chung or int(so_chung) < 1:
        raise InvalidEffectSizeError(f"số chứng mỗi ca M phải là số nguyên ≥ 1, nhận được {so_chung}")
    if not (0 <= phi < 1):
        raise InvalidEffectSizeError(f"φ (tương quan phơi nhiễm trong bộ ghép) phải trong [0,1), nhận được {phi}")
    m_ = int(so_chung)
    q0 = 1 - p0
    p1 = p1_ghep_cap_dupont(p0, psi, phi)
    q1 = 1 - p1
    can = math.sqrt(p1 * q1 * p0 * q0)
    p0c, p0k = (p1 * p0 + phi * can) / p1, (p0 * q1 - phi * can) / q1
    if not (0 <= p0c <= 1 and 0 <= p0k <= 1):
        raise InvalidEffectSizeError(f"φ = {phi} quá lớn với p0 = {p0}, OR = {psi} — xác suất có điều kiện ngoài [0,1]")
    e_psi = e_1 = v_psi = v_1 = 0.0
    for m in range(1, m_ + 1):
        t = (p1 * math.comb(m_, m - 1) * p0c ** (m - 1) * (1 - p0c) ** (m_ - m + 1)
             + q1 * math.comb(m_, m) * p0k ** m * (1 - p0k) ** (m_ - m))
        mau = m * psi + m_ - m + 1
        e_psi += m * t * psi / mau
        e_1 += m * t / (m_ + 1)
        v_psi += m * t * psi * (m_ - m + 1) / mau ** 2
        v_1 += m * t * (m_ - m + 1) / (m_ + 1) ** 2
    return (z(alpha / 2) * math.sqrt(v_1) + z(1 - power) * math.sqrt(v_psi)) ** 2 / (e_1 - e_psi) ** 2


#: nhãn nguồn của số chứng mỗi ca, tỷ lệ phân bổ mà đề cương G1 đã viết thành lời
NGUON_LOI_G1 = "đọc từ lời thiết kế ở G1"


def tham_so_ghep_ca_the(design_code, study_meta, g3_pinned):
    """{"so_chung": M, "phi": φ} khi đề tài BỆNH–CHỨNG đã chốt ghép cặp CÁ THỂ ở G1 (khung_de_tai.kieu_ghep_benh_chung —
    cùng hàm cổng G1-AUTO-04c và khuôn SAP G4 dùng); M, φ lấy từ gate_params.G3, M vắng thì đọc lời G1 (26/12/2026); vẫn
    vắng ⇒ None, để công thức báo «[CẦN …]». Thiết kế khác hoặc ghép theo tần suất/không ghép ⇒ None (công thức hai tỷ
    lệ)."""
    if design_code != "case_control":
        return None
    g1 = ((study_meta or {}).get("gate_params") or {}).get("G1") or {}
    if KDT.kieu_ghep_benh_chung(g1)[0] != "ca_the":
        return None
    g3_pinned = g3_pinned or {}
    m_ = _coerce_pinned_float(g3_pinned.get("so_chung_moi_ca"), "so_chung_moi_ca") \
        if g3_pinned.get("so_chung_moi_ca") is not None else KDT.so_chung_moi_ca_g1(g1)
    phi = _coerce_pinned_float(g3_pinned.get("phi"), "phi") if g3_pinned.get("phi") is not None else None
    # 24/12/2026: ca bắt chéo — mỗi ca là đối chứng của chính mình ⇒ N đếm NGƯỜI, không đếm cửa sổ thời gian
    nhan = BTTK.tu_doi_chung(study_meta)
    return {"so_chung": int(m_) if m_ is not None and float(m_).is_integer() else m_, "phi": phi,
            **({"tu_doi_chung": nhan} if nhan else {})}


def doc_ty_le_nhom(tho):
    """Phần người thuộc nhóm phơi nhiễm hoặc can thiệp, đọc từ «0,35», 0.35 hoặc «2:1» (can thiệp : chứng). Ô còn chờ ⇒
    None; số ngoài (0; 1) ⇒ InvalidEffectSizeError."""
    m2 = re.fullmatch(r"\s*(\d+)\s*:\s*(\d+)\s*", str(tho))
    w = (int(m2[1]) / (int(m2[1]) + int(m2[2])) if m2 and int(m2[1]) + int(m2[2]) else
         _coerce_pinned_float(tho.replace(",", ".") if isinstance(tho, str) else tho, "ty_le_nhom"))
    if w is not None and not 0 < w < 1:
        raise InvalidEffectSizeError("ty_le_nhom là phần người thuộc nhóm phơi nhiễm hoặc can thiệp, ghi 0.35 hay "
                                     f"\"2:1\", nhận được {tho}")
    return w


def chia_hai_nhom_khai(design_code, g3_pinned, g1=None):
    """Cách chia hai nhóm KHÔNG bằng nhau của đề tài (dạng `co_mau_bien_the.KIEU_CHIA`), None khi hai nhóm bằng nhau hoặc
    chưa khai. Lời khai ở gate_params.G3 thắng; vắng thì đọc lời G1 (`khung_de_tai`): số chứng mỗi ca, tỷ lệ phân bổ.
    Bệnh–chứng: `so_chung_moi_ca`. Thuần tập, thử nghiệm: `ty_le_nhom`, phần người thuộc nhóm phơi nhiễm hoặc can thiệp.

    26/12/2026 (đọc bài bệnh–chứng thử như phản biện): đề cương chọn 2 chứng cho mỗi ca mà N = 578 tính như hai nhóm bằng
    nhau; 193 ca và 385 chứng chỉ có lực 78,6%, thấp hơn mức 80% bài khai. Thuần tập 35% phơi nhiễm và thử nghiệm phân bổ
    2:1 cũng vậy: công thức chung không có chỗ nhận tỷ lệ nhóm."""
    g3_pinned = g3_pinned or {}
    if design_code == "case_control":
        m_ = _coerce_pinned_float(g3_pinned.get("so_chung_moi_ca"), "so_chung_moi_ca") \
            if g3_pinned.get("so_chung_moi_ca") is not None else KDT.so_chung_moi_ca_g1(g1 or {})
        if m_ is not None and not (m_ >= 1 and float(m_).is_integer()):
            raise InvalidEffectSizeError(f"so_chung_moi_ca phải là số nguyên ≥ 1, nhận được {m_}")
        return {"kieu": "ca_chung", "so_chung": int(m_)} if m_ is not None and m_ > 1 else None
    tho = g3_pinned.get("ty_le_nhom")
    if tho is None and design_code == "rct" and (pb := KDT.ty_le_phan_bo_g1(g1 or {})):
        tho = f"{pb[0]}:{pb[1]}"
    if design_code in ("rct", "cohort") and tho is not None:
        w = doc_ty_le_nhom(tho)
        if w is None or abs(w - 0.5) < 1e-9:
            return None
        ty = Fraction(w).limit_denominator(20)
        phan_bo = {"phan_bo": [ty.numerator, ty.denominator - ty.numerator]} \
            if design_code == "rct" and abs(float(ty) - w) < 1e-3 else {}
        return {"kieu": "lech", "ty_le": float(ty) if phan_bo else w, **phan_bo}
    return None


def so_nhom_ghep(ghep_ca_the) -> int:
    """Số «nhóm» chia N tổng ra n_per_group: ghép cặp cá thể 1:M ⇒ 1 + M; ca bắt chéo (tự đối chứng) ⇒ 1 vì N đếm
    người; còn lại 2."""
    if (ghep_ca_the or {}).get("tu_doi_chung"):
        return 1
    m_ = (ghep_ca_the or {}).get("so_chung")
    return 1 + int(m_) if isinstance(m_, int) and m_ >= 1 else 2


def n_two_proportion_auto(p1, p2, alpha=0.05, power=0.80, ep=False):
    """Như n_two_proportion(), nhưng TỰ ĐỘNG áp hiệu chỉnh liên tục Fleiss khi
    cỡ mẫu cơ sở nhỏ (<100) HOẶC tỷ lệ gần biên (min(p1,p2,1-p1,1-p2)<0.10) —
    đúng ngưỡng co-mau-nghien-cuu.md dòng 69. Trả về (n, đã_hiệu_chỉnh: bool)
    để gọi nơi cần ghi rõ trong artifact A4 việc hiệu chỉnh này có áp dụng
    hay không (SỬA 2026-07-24, vòng lặp kiểm tra-hoàn thiện vòng 15, phát
    hiện MEDIUM — trước đây n_two_proportion() KHÔNG có hiệu chỉnh liên tục ở
    BẤT KỲ lời gọi nào trong main(), dù đây là công thức dùng chung cho ≥6
    nhánh thiết kế, khiến N bị ước lượng thấp hơn thực tế cần ~5-15%)."""
    n_base = n_two_proportion(p1, p2, alpha, power, continuity_correction=False)
    near_boundary = min(p1, p2, 1 - p1, 1 - p2) < 0.10
    small_n = n_base < 100
    if near_boundary or small_n or ep:  # ep: tính cả bảng độ nhạy theo một cách
        return n_two_proportion(p1, p2, alpha, power, continuity_correction=True), True
    return n_base, False

def n_hai_ty_le_lech(p1, p2, ty_le, alpha=0.05, power=0.80, ep=False):
    """(N TỔNG dạng số thực, đã hiệu chỉnh liên tục?) khi nhóm 1 chiếm phần `ty_le` của mẫu — Fleiss, Tytun & Ury 1980
    (Biometrics 36:343–6, PMID 26625475), cùng hàm bộ tính điểm xu hướng dùng. Hiệu chỉnh liên tục theo đúng hai điều
    kiện của `n_two_proportion_auto`: n₁' = n₁/4·[1 + √(1 + 2(r + 1)/(n₁·r·|p₁ − p₂|))]² với r = n₂/n₁; r = 1 là công thức
    hai nhóm bằng nhau. Đối chiếu ngoài: Hmisc::bsamsize của R (tests/test_g3_hai_nhom_khong_deu_20261226.py)."""
    if not (0 < p1 < 1) or not (0 < p2 < 1) or abs(p1 - p2) < 0.001:
        raise InvalidEffectSizeError(f"p1, p2 phải trong (0,1) và khác nhau, nhận được p1={p1}, p2={p2}")
    n = CMBT.n_rct_iptw("nhi_phan", {"p0": p2, "p1": p1}, ty_le, alpha, power)
    if not (ep or min(p1, p2, 1 - p1, 1 - p2) < 0.10 or min(ty_le, 1 - ty_le) * n < 100):  # nhóm nhỏ hơn dưới 100 người
        return n, False
    n1, r = n * ty_le, (1 - ty_le) / ty_le
    return n1 / 4 * (1 + math.sqrt(1 + 2 * (r + 1) / (n1 * r * abs(p1 - p2)))) ** 2 / ty_le, True


class InvalidEffectSizeError(ValueError):
    """Effect size/tham số nằm ngoài miền công thức có thể tính hợp lệ."""


CHIEU_KET_CUC = ("higher_better", "lower_better")
#: chữ in ra hồ sơ cỡ mẫu, kèm tên máy để người khai lại tham số (24/12/2026)
_TEN_CHIEU = {"higher_better": "tỷ lệ cao hơn là tốt hơn (higher_better)",
              "lower_better": "tỷ lệ thấp hơn là tốt hơn (lower_better)"}
_BI_DANH_CHIEU = {
    "higher_better": "higher_better", "higher": "higher_better", "cao_la_tot": "higher_better",
    "cao_tot": "higher_better", "response": "higher_better",
    "lower_better": "lower_better", "lower": "lower_better", "thap_la_tot": "lower_better",
    "thap_tot": "lower_better", "failure": "lower_better",
}


def chuan_hoa_chieu_ket_cuc(raw):
    """«higher_better»/«lower_better» (hoặc None nếu không nhận ra — KHÔNG mặc định).

    VÁ 04/10/2026 (soát từng cổng, G3-01): chiều của kết cục (tỷ lệ CAO là tốt — đáp ứng; hay THẤP là tốt — biến cố
    bất lợi) đổi hẳn mẫu số của công thức non-inferiority. Bỏ dấu tiếng Việt: «cao là tốt» ≡ cao_la_tot."""
    if raw is None:
        return None
    import unicodedata as _ud
    khong_dau = "".join(c for c in _ud.normalize("NFD", str(raw)) if not _ud.combining(c)).replace("đ", "d")
    key = re.sub(r"[\s\-]+", "_", khong_dau.strip().lower())
    return _BI_DANH_CHIEU.get(key)


def n_two_proportion_ni(p_test, p_control, margin, alpha=0.05, power=0.80, outcome_direction="higher_better",
                        ty_le=None):
    """Cỡ mẫu MỖI NHÓM cho kiểm định NON-INFERIORITY hai tỷ lệ (one-sided); khai `ty_le` (phần người thuộc nhóm thử
    nghiệm khi hai nhóm lệch nhau) thì trả N TỔNG dạng số thực.

    VÁ 04/10/2026 (soát từng cổng, G3-01): công thức cũ chỉ đúng khi tỷ lệ CAO là tốt (tỷ lệ đáp ứng) trong khi CLI,
    needs_input và doctrine gọi tham số là «tỷ lệ biến cố» — với biến cố bất lợi N bị ước lượng thấp ~5 lần
    (p_test=0,10, p_control=0,08, Δ=0,05: 207/nhóm thay vì 1124/nhóm). Nay bắt buộc khai chiều:
      • higher_better (đáp ứng): H0 p_test − p_control ≤ −Δ  → mẫu số (p_test − p_control + Δ)²
      • lower_better (biến cố bất lợi): H0 p_test − p_control ≥ Δ → mẫu số (Δ − (p_test − p_control))²
    Tham chiếu: Chow SC, Shao J, Wang H. Sample Size Calculations in Clinical Research, 2008 (NI hai tỷ lệ).

    SỬA 2026-07-24 (vòng lặp kiểm tra-hoàn thiện vòng 15, phát hiện HIGH):
    trước đây run_g3_auto.py KHÔNG có bất kỳ nhánh nào cho non-inferiority/
    equivalence dù co-mau-nghien-cuu.md liệt kê đây là bước PHÂN BIỆT bắt
    buộc ("chọn nhầm là sai toàn bộ"). Công thức (Wald, không gộp phương
    sai — H0: p_test - p_control ≤ δ, δ=-margin, margin>0 là mức "kém hơn
    tối đa chấp nhận được"):
        n = (z_{1-alpha} + z_{1-beta})² × [p_test(1-p_test)+p_control(1-p_control)]
            / (p_test - p_control - δ)²
    z_{1-alpha} dùng MỘT PHÍA (không phải alpha/2, khác superiority) vì NI
    chỉ kiểm định một chiều. Đã kiểm chứng bằng ví dụ số cụ thể (HyLown
    powerandsamplesize.com/Calculators/Compare-2-Proportions/2-Sample-Non-
    Inferiority-or-Superiority, tham chiếu Chow/Shao/Wang 2008): p_test=0.85,
    p_control=0.65, margin=0.10, alpha=0.05, power=0.80 → n=25/nhóm (khớp
    chính xác kết quả tính bằng công thức này)."""
    if not (0 < p_test < 1) or not (0 < p_control < 1):
        raise InvalidEffectSizeError(
            f"p_test, p_control phải trong (0,1), nhận được p_test={p_test}, p_control={p_control}")
    if margin is None or margin <= 0:
        raise InvalidEffectSizeError(f"Biên (margin) phải dương, nhận được margin={margin}")
    if outcome_direction not in CHIEU_KET_CUC:
        raise InvalidEffectSizeError(
            f"Non-inferiority cần khai CHIỀU kết cục (--outcome-direction higher_better | lower_better), nhận được "
            f"{outcome_direction!r} — chiều sai làm N lệch nhiều lần; hệ KHÔNG đoán.")
    za = z(alpha)  # MỘT PHÍA — khác n_two_proportion() (alpha/2, hai phía)
    zb = z(1 - power)
    if outcome_direction == "higher_better":
        denom = (p_test - p_control) + margin
        bieu_thuc = "p_test−p_control+Δ"
    else:
        denom = margin - (p_test - p_control)
        bieu_thuc = "Δ−(p_test−p_control)"
    if denom <= 0:
        raise InvalidEffectSizeError(
            f"{bieu_thuc} = {denom:.4f} ≤ 0 — với p_test={p_test}, p_control={p_control}, margin={margin}, "
            f"chiều {outcome_direction}, KHÔNG thể chứng minh non-inferiority về mặt toán học (biên đã bị vi phạm "
            "ngay ở giá trị kỳ vọng). Kiểm tra lại chiều kết cục/margin/p_test hoặc chọn margin khác có biện minh "
            "lâm sàng."
        )
    if ty_le is not None:  # hai nhóm lệch nhau: N TỔNG dạng số thực, nơi gọi làm tròn theo cách chia
        return (za + zb) ** 2 * (p_test * (1 - p_test) / ty_le + p_control * (1 - p_control) / (1 - ty_le)) / denom ** 2
    variance_term = p_test * (1 - p_test) + p_control * (1 - p_control)
    return math.ceil((za + zb) ** 2 * variance_term / denom ** 2)


def apply_fpc_and_cluster_de(n_total, population_n=None, icc=None, cluster_size=None, cluster_cv=None):
    """Áp hiệu chỉnh QUẦN THỂ HỮU HẠN (FPC) rồi CLUSTER DESIGN EFFECT (DE) lên
    n_total — ĐÚNG THỨ TỰ doctrine co-mau-nghien-cuu.md dòng 34 (M4): "Tính cỡ
    mẫu từng nhóm → hiệu chỉnh FPC → cluster DE → dropout → tổng tối thiểu".

    SỬA 2026-07-24 (vòng lặp kiểm tra-hoàn thiện vòng 15, phát hiện MEDIUM):
    trước đây KHÔNG có CLI flag/dòng code nào tính FPC hay design effect/ICC
    trong toàn bộ run_g3_auto.py — một cắt ngang tại MỘT cơ sở với quần thể
    hữu hạn xác định (N nhỏ), hoặc một RCT ngẫu nhiên hóa THEO CỤM (cluster-
    randomized) sẽ nhận N SAI (quá cỡ vì thiếu FPC, hoặc thiếu lực vì thiếu
    design effect). FPC: n_fpc = n/(1+n/N) (Cochran 1977, công thức hiệu
    chỉnh quần thể hữu hạn chuẩn). Cluster DE: DE=1+(m-1)×ICC, n_cluster=n×DE
    (Donner & Klar 2000, "Design and Analysis of Cluster Randomization Trials
    in Health Research" — công thức design effect chuẩn cho cluster RCT).
    Trả về (n_int, ghi_chú: str)."""
    note = ""
    n = float(n_total)
    if population_n and population_n > 0:
        n_fpc = n / (1 + n / population_n)
        note += (f" Đã áp hiệu chỉnh quần thể hữu hạn (FPC, N quần thể={population_n}): "
                 f"n {n:.0f}→{math.ceil(n_fpc)}.")
        n = n_fpc
    if icc is not None and cluster_size:
        de = he_so_thiet_ke(icc, cluster_size, cluster_cv)
        n_cluster = n * de
        num_clusters = math.ceil(n_cluster / cluster_size)
        small_k_warning = (
            " ⚠️ Số cụm nhỏ (< 15–20) — cân nhắc dùng phân phối t với (k-2) bậc tự do "
            "thay vì z, đối chiếu với thống kê viên (Donner & Klar 2000)."
            if num_clusters < 15 else ""
        )
        # 23/11/2026 (chốt «điền sai kiểu» Q4): câu này nối vào công thức G3 ⇒ đề cương/bản thảo — số kiểu Việt
        cong_thuc = ("1+(m-1)×ICC" if cluster_cv is None
                     else f"1+((CV²+1)m-1)×ICC, CV={_v(cluster_cv)} — Rutterford 2015, PT (17)")
        note += (f" Đã áp design effect cụm (DE={cong_thuc}={_v(de, 2)}, m={_v(cluster_size)}, "
                 f"ICC={_v(icc)}): n {n:.0f}→{math.ceil(n_cluster)} (~{num_clusters} cụm).{small_k_warning}")
        n = n_cluster
    return math.ceil(n), note


def n_log_rank(hr, alpha=0.05, power=0.80, p_event=0.30, ty_le=0.5):
    """
    Số biến cố (Schoenfeld) + cỡ mẫu từ tỷ lệ biến cố. `ty_le`: phần người thuộc nhóm phơi nhiễm hoặc can thiệp.
    SỬA: hr=1.0 → log(1)=0 → chia cho 0 → OverflowError khi ép sang int;
    hr âm → log(số âm) → ValueError. Cả hai trước đây làm crash toàn bộ G3
    không ghi lại artifact/checkpoint nào. Nay validate trước, báo lỗi rõ
    ràng thay vì traceback khó hiểu.
    """
    if hr is None or hr <= 0:
        raise InvalidEffectSizeError(f"HR phải dương, nhận được HR={hr}")
    if 0.98 <= hr <= 1.02:
        raise InvalidEffectSizeError(
            f"HR={hr} quá gần 1.0 (không có hiệu quả để phát hiện) — "
            "công thức Schoenfeld cho ra cỡ mẫu vô hạn. Cần effect size thực tế khác 1.0."
        )
    za = z(alpha / 2)
    zb = z(1 - power)
    # SỬA: công thức Schoenfeld (1983) cho phân bổ 1:1 cần hệ số 4
    # (= 1/[ψ(1-ψ)] với ψ=0.5) ở tử số — thiếu hệ số này làm số biến cố
    # (và do đó N) bị đánh giá thấp đúng 4 lần. Kiểm chứng: HR=0.5,
    # alpha=0.05, power=80% → thiếu hệ số 4 cho d≈16 (sai); có hệ số 4
    # cho d≈65 (khớp textbook Machin/Campbell).
    n_events = math.ceil(4 * he_so_nhom_lech(ty_le) * (za + zb) ** 2 / (math.log(hr)) ** 2)
    if p_event is None or p_event <= 0:
        raise InvalidEffectSizeError(f"Tỷ lệ biến cố (p_event) phải dương, nhận được p_event={p_event}")
    n_total = math.ceil(n_events / p_event)
    return n_total, n_events

def _chia_nhom_sau_du_phong(design_code, chia, n_adjusted, dropout, ten_mat="bỏ cuộc"):
    """Phần trong ngoặc của câu kết luận cỡ mẫu: N ĐÃ cộng dự phòng chia ra sao (`co_mau_bien_the.cau_chia`) và gồm bao
    nhiêu dự phòng.

    24/12/2026: câu cũ ghi «cần tuyển 4300 người (chia đều 1935 mỗi nhóm)» — 2 × 1935 = 3870, vì số mỗi nhóm lấy trước
    bù còn tổng lấy sau bù. Cùng ngày: suy cách chia từ tỷ số N tổng/N mỗi nhóm thì bài tính với 30% phơi nhiễm vẫn ghi
    «hai nhóm bằng nhau», nên cách chia nay do bộ tính khai (`cach_chia`)."""
    ve = [CMBT.cau_chia(chia, n_adjusted, design_code)]
    if dropout:
        ve.append(f"đã gồm {CMBT.phan_tram(dropout)} dự phòng {'mất theo dõi' if ten_mat == 'bỏ cuộc' else ten_mat}")
    ve = [x for x in ve if x]
    return f" ({', '.join(ve)})" if ve else ""


def _ten_mat(design_code, theo_bien_the, ten_rieng=None):
    """Tên phần mất dữ liệu mà N được cộng thêm: khảo sát cắt ngang có người không trả lời; bệnh–chứng, chẩn đoán và dữ liệu
    có sẵn thì thiếu dữ liệu; theo dõi theo thời gian thì có người bỏ cuộc. Sổ biến thể khai tên riêng thì dùng tên đó."""
    if ten_rieng:
        return ten_rieng
    if design_code == "cross_sectional" and not theo_bien_the:
        return "không trả lời"
    return "thiếu dữ liệu" if design_code in ("cross_sectional", "case_control", "diagnostic") else "bỏ cuộc"


def _sai_so_bien(n, p, alpha, design_effect=None, population_n=None):
    """Nửa độ rộng khoảng tin cậy của một tỷ lệ khi phân tích được n người — đảo đúng chuỗi đã tính ra N (xấp xỉ chuẩn →
    hiệu chỉnh quần thể hữu hạn → hiệu ứng thiết kế cụm), nên n = N tối thiểu cho lại đúng sai số d đã đặt."""
    n_hd = n / (design_effect or 1.0)
    con = max(0.0, 1 - n_hd / population_n) if population_n else 1.0
    return z(alpha / 2) * math.sqrt(p * (1 - p) / n_hd * con)


def _ke_n(chia, n_total, n_adjusted, design_code):
    """Một dòng kể N cho người chạy lệnh: N trước dự phòng chia ra sao, tổng, rồi N sau dự phòng."""
    return ", ".join([f"{nhan}: {so}" for nhan, so in CMBT.hang_bang_chia(chia, n_total, design_code)]
                     + [f"N tổng: {n_total}", f"N điều chỉnh: {n_adjusted}"])


def he_so_nhom_lech(ty_le_nhom):
    """Số lần phải nhân số biến cố Schoenfeld khi nhóm phơi nhiễm chiếm tỷ lệ ψ khác một nửa: 1/[4ψ(1 − ψ)]."""
    if not 0 < ty_le_nhom < 1:
        raise InvalidEffectSizeError(f"Tỷ lệ nhóm phơi nhiễm phải trong (0; 1), nhận được {ty_le_nhom}")
    return 1 / (4 * ty_le_nhom * (1 - ty_le_nhom))


def dong_nhom_lech(effect_val, alpha, power, p_event, effect_type="HR", p0=0.30, sd=None, **cum):
    """24/12/2026 — thuần tập không phân bổ hai nhóm bằng nhau như thử nghiệm, mà N ở trên giả định hai nhóm bằng nhau.
    In thẳng N phải có khi nhóm phơi nhiễm ít hơn, để chủ nhiệm khai tỷ lệ phơi nhiễm dự kiến. 26/12/2026: cho mọi kết
    cục so sánh hai nhóm, không riêng sống còn; mỗi dòng là đúng N mà G3 tính khi khai tỷ lệ đó ở `ty_le_nhom`."""
    hr = effect_type == "HR"
    dong = ["", "**Khi hai nhóm không bằng nhau.** N ở trên giả định một nửa số người có phơi nhiễm. Trong thuần tập, tỷ lệ "
            "này do quần thể quyết định; càng lệch thì càng cần nhiều "
            + ("biến cố, theo d = (zα/2+zβ)²/[ψ(1−ψ)·ln(HR)²] với ψ là tỷ lệ người có phơi nhiễm:" if hr else
               "người (ψ là tỷ lệ người có phơi nhiễm):"), "",
            f"| Tỷ lệ người có phơi nhiễm (ψ) | {'Số biến cố cần có' if hr else 'Số người có phơi nhiễm'} | "
            "N trước bù mất dấu | So với hai nhóm bằng nhau |",
            "|---|---|---|---|"]
    n_deu = 0
    for psi in (0.5, 0.4, 0.3, 0.2, 0.1):
        chia = {"kieu": "lech", "ty_le": psi} if psi != 0.5 else None  # dòng 50% là N chính
        n = ap_fpc_cum(tinh_n_loi("cohort", effect_type, effect_val, alpha, power, p0=p0, p_event=p_event, sd=sd,
                                  chia=chia)["n_total"], "cohort", so_nhom=1 if chia else 2, **cum)[0]
        n_deu = n_deu or n
        cot = n_log_rank(effect_val, alpha, power, p_event, psi)[1] if hr else round(psi * n)
        dong.append(f"| {_v(psi * 100, 0)}% | {cot} | {n} | × {_v(he_so_nhom_lech(psi) if hr else n / n_deu, 2)} |")
    return dong + ["", "Khai tỷ lệ phơi nhiễm dự kiến ở `gate_params.G3.ty_le_nhom` kèm `ty_le_nhom_source` thì N được tính "
                   "theo đúng tỷ lệ đó."]


def n_prevalence(p, e=0.05, alpha=0.05):
    """Cỡ mẫu ước lượng tỷ lệ: n = zα/2² × p(1-p) / e².

    SỬA 2026-07-21 (vòng lặp kiểm tra-hoàn thiện vòng 6, phát hiện MEDIUM):
    docstring/nhãn cũ ghi "(Wilson)" nhưng công thức thật là xấp xỉ CHUẨN/
    Wald cổ điển (Cochran) suy từ nới rộng CI kiểu Wald (e = zα/2·√(p(1-p)/n))
    — KHÔNG phải công thức Wilson score interval thật (Wilson không có dạng
    đóng đơn giản n=z²p(1-p)/e², chính vì Wilson được thiết kế để tránh
    nhược điểm của xấp xỉ chuẩn ở p gần 0/1). Đổi nhãn cho đúng — KHÔNG đổi
    công thức (đã có test khóa số tests/test_gate_g3_formulas.py); với p rất
    gần 0/1 (bệnh hiếm), công thức này có thể ước lượng kém hơn Wilson thật —
    cần thống kê viên đối chiếu nếu p nằm ngoài khoảng 0.1-0.9."""
    if not (0 < p < 1):
        raise InvalidEffectSizeError(f"Tỷ lệ p phải trong (0,1), nhận được p={p}")
    if not (0 < e < 1):
        raise InvalidEffectSizeError(f"Sai số biên e phải trong (0,1), nhận được e={e}")
    za = z(alpha / 2)
    return math.ceil(za ** 2 * p * (1 - p) / e ** 2)

def _phuong_sai_auc_hanley_mcneil(auc, n_benh, n_khong_benh):
    """Phương sai AUC theo Hanley & McNeil 1982 (Radiology 143(1):29-36, PMID 7063747,
    doi:10.1148/radiology.143.1.7063747): Var = [A(1−A) + (nA−1)(Q1−A²) + (nN−1)(Q2−A²)] / (nA·nN),
    Q1 = A/(2−A), Q2 = 2A²/(1+A)."""
    q1 = auc / (2 - auc)
    q2 = 2 * auc * auc / (1 + auc)
    return (auc * (1 - auc) + (n_benh - 1) * (q1 - auc * auc) + (n_khong_benh - 1) * (q2 - auc * auc)) / (
        n_benh * n_khong_benh)


def n_auc_hanley_mcneil(auc, alpha=0.05, power=0.80, kappa=1.0, n_toi_da=200000):
    """(số ca BỆNH, số ca KHÔNG BỆNH) tối thiểu để kiểm định AUC so với 0,5 (hai phía).

    VÁ 04/10/2026 (soát từng cổng, G3-04): công thức cũ dùng σ²=A(1−A)+(A−0,5)²/3 («xấp xỉ Hanley-McNeil» — KHÔNG phải
    phương sai Hanley–McNeil) và không dùng tỷ lệ hiện mắc: AUC=0,75 cho 27 tổng (lực thật ≈ 0,64). Nay tìm số ca bệnh
    nhỏ nhất thoả  z(α/2)·√V0 + z(β)·√V1 ≤ |A − 0,5|  với V0 = phương sai Hanley–McNeil tại A=0,5 và V1 tại A giả
    định, số ca không bệnh = ⌈κ × số ca bệnh⌉ (κ = (1−p)/p khi tuyển liên tiếp với tỷ lệ hiện mắc p). Kiểm tay:
    AUC=0,75, α=0,05, lực 80%, κ=1 ⇒ 19 ca/nhóm chưa đủ (0,2533 > 0,25), 20 ca/nhóm đủ (0,2467 ≤ 0,25).
    Phần mềm khác (PASS/MedCalc/pROC — Obuchowski) có thể cho N hơi khác do giả định phương sai khác."""
    if not (0 < auc < 1):
        raise InvalidEffectSizeError(f"AUC phải trong (0,1), nhận được AUC={auc}")
    if auc <= 0.51:
        raise InvalidEffectSizeError(
            f"AUC={auc} ≤ 0.51 — test không phân biệt được bệnh/không bệnh (hoặc đảo chiều); cần AUC giả định > 0.5 "
            "có nguồn.")
    if kappa is None or kappa <= 0:
        raise InvalidEffectSizeError(f"Tỷ số không bệnh/bệnh κ phải dương, nhận được {kappa}")
    za = z(alpha / 2)
    zb = z(1 - power)
    hieu = abs(auc - 0.5)
    for n_benh in range(2, n_toi_da + 1):
        n_khong = max(2, math.ceil(kappa * n_benh))
        v0 = _phuong_sai_auc_hanley_mcneil(0.5, n_benh, n_khong)
        v1 = _phuong_sai_auc_hanley_mcneil(auc, n_benh, n_khong)
        if za * math.sqrt(v0) + zb * math.sqrt(max(v1, 0.0)) <= hieu:
            return n_benh, n_khong
    raise InvalidEffectSizeError(f"Không tìm được cỡ mẫu ≤ {n_toi_da} ca bệnh cho AUC={auc}")


def n_auc(auc, alpha=0.05, power=0.80, prevalence=0.5):
    """TỔNG cỡ mẫu nghiên cứu chẩn đoán (một nhóm tuyển liên tiếp) để kiểm định AUC so với 0,5.

    prevalence = tỷ lệ hiện mắc trong quần thể tuyển (BẮT BUỘC có nguồn — nơi gọi không được mặc định im lặng);
    tổng N = số ca bệnh + số ca không bệnh theo n_auc_hanley_mcneil với κ = (1−p)/p."""
    if prevalence is None or not (0 < prevalence < 1):
        raise InvalidEffectSizeError(f"Tỷ lệ hiện mắc phải trong (0,1), nhận được {prevalence}")
    n_benh, n_khong = n_auc_hanley_mcneil(auc, alpha, power, kappa=(1 - prevalence) / prevalence)
    return n_benh + n_khong

def tinh_ris(p_chung, giam_tuong_doi, alpha=0.05, power=0.80, d2=0.0):
    """Cỡ thông tin cần thiết (RIS) của phân tích gộp kết cục nhị phân, hiệu chỉnh độ đa dạng D².

    Wetterslev J, Thorlund K, Brok J, Gluud C. BMC Med Res Methodol 2009;9:86 (PMID 20042080,
    doi:10.1186/1471-2288-9-86; đã kiểm rút bài 22/11/2026):
    RIS = 4·(z₁₋α/₂ + z₁₋β)²·p̄(1 − p̄)/δ² × 1/(1 − D²), với p_can_thiệp = p_chứng·(1 − RRR), δ = p_chứng − p_can_thiệp,
    p̄ = trung bình hai tỷ lệ. Trả số người (làm tròn lên)."""
    if not (0 < p_chung < 1) or not (0 < giam_tuong_doi < 1) or not (0 <= d2 < 1):
        raise InvalidEffectSizeError(f"Tham số RIS ngoài miền: p_chứng={p_chung}, RRR={giam_tuong_doi}, D²={d2}")
    p_ct = p_chung * (1 - giam_tuong_doi)
    delta = p_chung - p_ct
    p_tb = (p_chung + p_ct) / 2
    return math.ceil(4 * (z(alpha / 2) + z(1 - power)) ** 2 * p_tb * (1 - p_tb) / delta ** 2 / (1 - d2))


def _v(x, le=None):
    """Số trong câu CÔNG THỨC (vào A4, SAP, đề cương, bản thảo) theo quy ước tiếng Việt — dấu phẩy thập phân (chốt
    «điền sai kiểu» Q4, 23/11/2026; trước đây «p=0.50, d=0.05, alpha=0.05» chép nguyên sang đề cương thống nhất)."""
    return QDSK.viet_so(float(x), le) if isinstance(x, (int, float)) and not isinstance(x, bool) else str(x)


def _so_vn(x, thap_phan=0):
    """Số kiểu Việt Nam: dấu chấm phân cách hàng nghìn, dấu phẩy thập phân."""
    s = f"{x:,.{thap_phan}f}"
    return s.replace(",", "§").replace(".", ",").replace("§", ".")


def n_continuous_md(md, sd, alpha=0.05, power=0.80):
    """
    Cỡ mẫu so sánh HAI TRUNG BÌNH độc lập (kết cục LIÊN TỤC — vd thang đau
    NRS/VAS, WOMAC, chất lượng sống), 2 nhóm cỡ bằng nhau, giả định phương
    sai bằng nhau (Machin/Campbell/Fayers — công thức chuẩn dùng trong PASS/
    G*Power cho superiority trial kết cục liên tục):
        n mỗi nhóm = 2 × (SD/MD)² × (zα/2 + zβ)²
    THÊM 2026-07-06: trước đây design RCT/cohort + effect_type=MD (kết cục
    liên tục) KHÔNG có công thức tự động nào — rơi vào nhánh "chưa có công
    thức", dù đây là loại kết cục PHỔ BIẾN NHẤT cho thử nghiệm về triệu chứng
    (đau, chức năng, chất lượng sống). Phát hiện qua chạy thật G0→G10 trên
    một đề tài RCT mới (đau khớp gối, kết cục NRS liên tục).
    """
    if sd is None or sd <= 0:
        raise InvalidEffectSizeError(f"SD phải dương, nhận được SD={sd}")
    if md is None or abs(md) < 1e-9:
        raise InvalidEffectSizeError(
            f"MD={md} bằng 0 (không có hiệu quả để phát hiện) — cần chênh lệch "
            "trung bình thực tế khác 0."
        )
    za = z(alpha / 2)
    zb = z(1 - power)
    return math.ceil(2 * (sd / abs(md)) ** 2 * (za + zb) ** 2)

def extract_best_effect(effect_samples):
    """
    Trích xuất ước lượng hiệu quả tốt nhất từ danh sách G1.
    Trả về (value, type, quality) — quality "labeled" (có 95%CI đi kèm, đáng
    tin) hoặc "crude" (chỉ số % thô không CI, có thể lẫn ARR/RR).
    SỬA: trước đây bỏ qua hoàn toàn trường "quality" mà G1 đã gắn nhãn —
    chọn effect đầu tiên khớp type bất kể lấy từ pattern có nhãn hay thô,
    khiến việc phân biệt labeled/crude ở G1 vô nghĩa với phép tính cỡ mẫu
    thật (G3 mới là nơi con số này được DÙNG, không phải chỉ hiển thị).
    """
    if not effect_samples:
        return None, None, None
    # Ưu tiên: HR/OR/RR loại "labeled" > HR/OR/RR loại "crude" > ARR% "labeled"
    # > ARR% "crude" — luôn ưu tiên quality trước, bất kể thứ tự trong list.
    for want_quality in ("labeled", "crude"):
        for ef in effect_samples:
            if ef.get("type") in ("HR", "OR", "RR") and ef.get("quality", "crude") == want_quality:
                val = ef.get("value")
                if val and 0.3 < float(val) < 3.0:
                    return float(val), ef.get("type"), want_quality
    for want_quality in ("labeled", "crude"):
        for ef in effect_samples:
            if ef.get("type") == "ARR%" and ef.get("quality", "crude") == want_quality:
                # SỬA: .get("value", 0.10) không dùng default khi key tồn
                # tại với giá trị null — bọc "or 0.10" tránh float(None) crash
                # (nhánh HR/OR/RR phía trên đã có "if val" guard, nhánh này
                # thiếu, cùng loại lỗi None-unsafe đã sửa ở nhiều nơi khác).
                val = ef.get("value")
                if val is not None:
                    return float(val), "ARR%", want_quality
    return None, None, None

ONE_GROUP_DESIGNS = CMBT.MA_MOT_NHOM


def tinh_n_loi(design_code, effect_type, effect_val, alpha, power, *, p0=0.30, p_event=0.30, sd=None,
               precision=0.05, prevalence=None, hypothesis_type="superiority", margin=None,
               outcome_direction=None, ghep_ca_the=None, chia=None, ep_hieu_chinh=False):
    """MỘT nơi tính cỡ mẫu LÕI (trước FPC/cụm/dropout) cho mọi nhánh — main() và bảng độ nhạy cùng gọi.

    VÁ 04/10/2026 (soát từng cổng, G3-06): trước đây bảng độ nhạy tự tính lại theo cách riêng (không Fleiss, không làm
    tròn theo nhóm, d cố định 0,05, không FPC/cụm, NI không có bảng) nên ô cơ sở lệch N đã kết luận và G3-AUTO-09 REVIEW
    vĩnh viễn ở nhiều đường hợp lệ. Trả dict: n_per_group, n_total, formula, missing_sd, n_benh, n_khong_benh,
    hieu_chinh_lien_tuc (N đã áp hiệu chỉnh liên tục Fleiss hay chưa).
    Ném InvalidEffectSizeError khi tham số ngoài miền (không kẹp im lặng).
    `ghep_ca_the` (23/11/2026) = {"so_chung": M, "phi": φ} ⇒ bệnh–chứng ghép cặp CÁ THỂ tính theo Dupont 1988 (n_per_group
    = số ca = số bộ ghép, n_total = số ca × (1 + M)), không dùng công thức hai tỷ lệ không ghép.
    `chia` (26/12/2026): cách chia hai nhóm lệch nhau (`chia_hai_nhom_khai`) ⇒ công thức theo đúng tỷ lệ đó, n_per_group
    là None vì không có một con số «mỗi nhóm»; vắng ⇒ hai nhóm bằng nhau. `ep_hieu_chinh` ⇒ luôn áp hiệu chỉnh liên tục
    ở các nhánh hai tỷ lệ (chỉ dùng để in số đối chiếu dưới bảng độ nhạy)."""
    kq = {"n_per_group": 0, "n_total": 0, "formula": "", "missing_sd": False, "n_benh": None, "n_khong_benh": None,
          "hieu_chinh_lien_tuc": False}
    lech = CMBT.ty_le_nhom_dau(chia) if ghep_ca_the is None else None
    ve = f"; {CMBT.ve_nhom_lech(chia, design_code)}" if lech is not None else ""

    def _lech(n_thuc):
        boi = CMBT.boi_so(chia)  # M chứng mỗi ca ⇒ N là bội của 1 + M
        kq.update(n_per_group=None, n_total=boi * math.ceil(n_thuc / boi - 1e-9))

    if hypothesis_type in ("non_inferiority", "equivalence"):
        if margin is None or margin <= 0:
            raise InvalidEffectSizeError(
                f"--hypothesis-type={hypothesis_type} BẮT BUỘC có --margin dương "
                "(biên Δ có biện minh lâm sàng + nguồn) — KHÔNG bịa margin.")
        if effect_val is None or not (0 < effect_val < 1):
            raise InvalidEffectSizeError(
                f"--hypothesis-type={hypothesis_type} cần --effect-size là TỶ LỆ kết cục nhóm thử nghiệm "
                f"(p_test) trong (0,1), nhận được {effect_val} — KHÔNG phải OR/RR/HR như superiority.")
        if hypothesis_type == "equivalence":
            kq["formula"] = (
                "[CẦN — Equivalence (TOST — Two One-Sided Tests) CHƯA được tự động hóa ở "
                "đây vì công thức closed-form chưa được xác minh bằng ví dụ số cụ thể từ "
                "nguồn công khai tại thời điểm này (khác non_inferiority — đã xác minh). "
                "Dùng phần mềm chuyên dụng (PASS 'Equivalence Tests', R TOSTER/PowerTOST) "
                "theo Chow SC, Shao J, Wang H. Sample Size Calculations in Clinical "
                "Research, 2nd ed., 2008, Chương 3 (tr.86) — cần bác sĩ/thống kê viên tính "
                "TRỰC TIẾP bằng phần mềm đó. KHÔNG bịa N ở đây.]"
            )
            return kq
        n = n_two_proportion_ni(effect_val, p0, margin, alpha, power, outcome_direction, ty_le=lech)
        if lech is not None:
            _lech(n)
        else:
            kq.update(n_per_group=n, n_total=n * 2)
        _chieu = ("tỷ lệ CAO là tốt — đáp ứng" if outcome_direction == "higher_better"
                  else "tỷ lệ THẤP là tốt — biến cố bất lợi")
        kq["formula"] = (
            f"Non-inferiority two-proportion (one-sided, Wald): p_test={_v(effect_val, 2)}, "
            f"p_control={_v(p0, 2)}, margin={_v(margin, 2)}, chiều kết cục={outcome_direction} ({_chieu}), "
            f"zα(một phía)={_v(z(alpha), 3)}{ve}. [CẦN — --margin PHẢI có biện minh lâm sàng "
            "(không phải giá trị thống kê thuận tiện) và được Hội đồng/thống kê viên "
            "xác nhận TRƯỚC khi khóa SAP.]"
        )
        return kq
    if effect_val is None:
        return kq
    if design_code in ("cohort", "rct") and effect_type == "HR":
        ev = effect_val if effect_val < 1.0 else 1 / effect_val
        n_total_raw, n_events = n_log_rank(ev, alpha, power, p_event, 0.5 if lech is None else lech)
        if lech is not None:
            _lech(n_total_raw)
            kq["formula"] = (f"Schoenfeld log-rank ({ve[2:]}): d = (zα/2+zβ)²/[{_v(lech, 2)} × {_v(1 - lech, 2)} × "
                             f"ln(HR)²] = {n_events} biến cố → N={kq['n_total']}")
            return kq
        n = math.ceil(n_total_raw / 2)
        kq.update(n_per_group=n, n_total=n * 2)
        # 24/12/2026: câu in ra từng ghi «(zα/2+zβ)²/ln(HR)²», thiếu hệ số 4 mà n_log_rank có nhân: người đọc thay số vào
        # chỉ được một phần tư số biến cố đã nêu. Hệ số 4 = 1/[ψ(1−ψ)] khi ψ = 0,5 ⇒ nói luôn giả định hai nhóm bằng nhau.
        kq["formula"] = (f"Schoenfeld log-rank, hai nhóm bằng nhau: d = 4(zα/2+zβ)²/ln(HR)² = {n_events} biến cố "
                         f"→ N={n * 2}")
    elif design_code in ("cohort", "rct") and effect_type in ("OR", "RR"):
        if effect_type == "OR":
            odds1 = effect_val * (p0 / (1 - p0))
            p1 = odds1 / (1 + odds1)
        else:
            p1 = p0 * effect_val
            # VÁ 04/10/2026 (G3-10): RR×p0 ≥ 1 là bất khả (tỷ lệ > 100%) — trước đây bị kẹp im lặng về ≈1.
            if not (0 < p1 < 1):
                raise InvalidEffectSizeError(
                    f"RR={effect_val} × p0={p0} = {p1:.3f} — tỷ lệ nhóm {'phơi nhiễm' if design_code == 'cohort' else 'can thiệp'} "
                    "ngoài (0,1). Kiểm lại RR/p0, hoặc dùng OR.")
        n, fleiss = (n_two_proportion_auto(p1, p0, alpha, power, ep_hieu_chinh) if lech is None else
                     n_hai_ty_le_lech(p1, p0, lech, alpha, power, ep_hieu_chinh))
        kq["hieu_chinh_lien_tuc"] = fleiss
        if lech is not None:
            _lech(n)
        else:
            kq.update(n_per_group=n, n_total=n * 2)
        _g = "phơi nhiễm" if design_code == "cohort" else "can thiệp"
        _g0 = "không phơi nhiễm" if design_code == "cohort" else "chứng/không can thiệp"
        kq["formula"] = (f"Two-proportion ({design_code}, {effect_type}={_v(effect_val, 2)} → "
                         f"tỷ lệ biến cố {_g}≈{_v(p1, 2)} vs {_g0}={_v(p0, 2)}{ve})."
                         + (" Đã áp hiệu chỉnh liên tục Fleiss (cỡ mẫu nhỏ/tỷ lệ gần biên)." if fleiss else "")
                         + f" [CẦN — --p0 ở đây là TỶ LỆ BIẾN CỐ NỀN của nhóm {_g0}; nếu đề tài "
                         "thật sự có dữ liệu thời gian-đến-biến-cố và effect size là HR "
                         "thật (không phải OR/RR), dùng --effect-type HR để tính bằng "
                         "Schoenfeld log-rank thay vì công thức này.]")
    elif design_code == "case_control" and effect_type in ("OR", "RR", "HR") and ghep_ca_the is not None:
        m_, phi = ghep_ca_the.get("so_chung"), ghep_ca_the.get("phi")
        if m_ is None or phi is None:
            kq["formula"] = ("[CẦN — bệnh–chứng ghép cặp cá thể tính theo Dupont 1988 (PMID 3233252): cần số chứng mỗi "
                             "ca (gate_params.G3.so_chung_moi_ca) và hệ số tương quan phơi nhiễm giữa ca và chứng cùng "
                             "bộ φ (gate_params.G3.phi, kèm phi_source) — KHÔNG dùng công thức hai tỷ lệ không ghép, "
                             "KHÔNG bịa φ.]")
            return kq
        n = math.ceil(n_ghep_cap_dupont(p0, effect_val, m_, phi, alpha, power))
        nh = ghep_ca_the.get("tu_doi_chung")
        if nh:
            kq.update(n_per_group=n, n_total=n)
            kq["formula"] = (
                f"Ca bắt chéo, mỗi ca tự đối chứng (1 {nh['ca']} và {int(m_)} {nh['chung']}) — {NGUON_DUPONT}, mỗi "
                f"{nh['nguoi']} là một bộ ghép: {effect_type} có điều kiện (cặp lệch p10/p01)={_v(effect_val, 2)}, "
                f"p0 (phơi nhiễm ở {nh['chung']})={_v(p0, 2)}, φ={_v(phi, 2)} ⇒ {QDSK.viet_so(n)} {nh['nguoi']} "
                f"({QDSK.viet_so(n * (1 + int(m_)))} {nh['dong']}). [CẦN — φ là tương quan phơi nhiễm giữa các {nh['dong']} "
                "của cùng một người, phải có nguồn; φ lớn hơn ⇒ cần nhiều người hơn.]")
            return kq
        kq.update(n_per_group=n, n_total=n * (1 + int(m_)))
        kq["formula"] = (f"Bệnh–chứng ghép cặp cá thể 1:{int(m_)} — {NGUON_DUPONT}: {effect_type} có điều kiện "
                         f"(cặp lệch p10/p01)={_v(effect_val, 2)}, "
                         f"p0 (phơi nhiễm ở chứng)={_v(p0, 2)}, φ={_v(phi, 2)} ⇒ {n} bộ ghép ({n} ca + {n * int(m_)} chứng). "
                         "[CẦN — φ là tương quan phơi nhiễm trong bộ ghép, phải có nguồn; φ lớn hơn ⇒ cần nhiều bộ "
                         "hơn.]")
    elif design_code == "case_control" and effect_type in ("OR", "RR", "HR"):
        odds1 = effect_val * (p0 / (1 - p0))
        p1 = odds1 / (1 + odds1)
        n, fleiss = (n_two_proportion_auto(p1, p0, alpha, power, ep_hieu_chinh) if lech is None else
                     n_hai_ty_le_lech(p1, p0, lech, alpha, power, ep_hieu_chinh))
        kq["hieu_chinh_lien_tuc"] = fleiss
        if lech is not None:
            _lech(n)
        else:
            kq.update(n_per_group=n, n_total=n * 2)
        kq["formula"] = (f"Two-proportion (case-control, {effect_type}={_v(effect_val, 2)} → "
                         f"tỷ lệ phơi nhiễm ca≈{_v(p1, 2)} vs chứng={_v(p0, 2)}{ve})."
                         + (" Đã áp hiệu chỉnh liên tục Fleiss (cỡ mẫu nhỏ/tỷ lệ gần biên)." if fleiss else "")
                         + " [CẦN — --p0 ở đây được diễn giải là TỶ LỆ PHƠI NHIỄM NỀN của "
                         "nhóm chứng (không phải tỷ lệ biến cố như ở cohort/RCT); bác sĩ "
                         "xác nhận con số này đúng với đề tài, mặc định 0,30 chỉ là khởi tạo.]")
    elif design_code in ("rct", "cohort") and effect_type == "MD":
        if sd is None or sd <= 0:
            kq["missing_sd"] = True
            kq["formula"] = (f"[CẦN — có MD={_v(effect_val, 2)} (kết cục liên tục) nhưng THIẾU SD "
                             "(độ lệch chuẩn) để tính cỡ mẫu. Bác sĩ/thống kê viên cấp qua "
                             "--sd <giá_trị> (lấy từ pilot/y văn cùng kết cục, ghi rõ nguồn "
                             "PMID/DOI) — hệ KHÔNG bịa SD.]")
            return kq
        n = n_continuous_md(effect_val, sd, alpha, power)
        if lech is not None:
            _lech(CMBT.n_rct_iptw("lien_tuc", {"sd": sd, "hieu_ung": effect_val}, lech, alpha, power))
            kq["formula"] = (f"công thức so sánh hai trung bình khi hai nhóm không bằng nhau, N = (SD/MD)² × (zα/2 + zβ)² × "
                             f"[1/p + 1/(1 − p)] với MD = {_v(effect_val, 2)}, SD = {_v(sd, 2)} và p = {_v(lech, 2)} là phần "
                             f"người thuộc {CMBT.ten_hai_nhom(design_code)[0]}{ve if chia.get('phan_bo') else ''}")
            return kq
        kq.update(n_per_group=n, n_total=n * 2)
        kq["formula"] = (f"Two-sample continuous (Machin/Campbell/Fayers): "
                         f"n=2×(SD/MD)²×(zα/2+zβ)² với MD={_v(effect_val, 2)}, SD={_v(sd, 2)}")
    elif design_code in ("rct", "cohort", "case_control") and effect_type == "ARR%":
        p1, p2 = p0, p0 - effect_val / 100
        # VÁ 04/10/2026 (G3-10): ARR% làm p2 ≤ 0 từng bị kẹp im lặng về 0,05 (ARR hiệu dụng khác hẳn yêu cầu).
        if not (0 < p2 < 1):
            raise InvalidEffectSizeError(
                f"ARR%={effect_val} với p0={p0:.2f} cho p2={p2:.3f} ngoài (0,1) — kiểm lại ARR%/p0.")
        # p1 là tỷ lệ ở nhóm chứng, p2 ở nhóm can thiệp hoặc phơi nhiễm ⇒ phần của nhóm đứng trước là 1 − lech
        n, fleiss = (n_two_proportion_auto(p1, p2, alpha, power, ep_hieu_chinh) if lech is None else
                     n_hai_ty_le_lech(p1, p2, 1 - lech, alpha, power, ep_hieu_chinh))
        kq["hieu_chinh_lien_tuc"] = fleiss
        if lech is not None:
            _lech(n)
        else:
            kq.update(n_per_group=n, n_total=n * 2)
        kq["formula"] = (f"Two-proportion z-test: p1={_v(p1, 2)}, p2={_v(p2, 2)}{ve + '.' if ve else ''}"
                         + (" Đã áp hiệu chỉnh liên tục Fleiss (cỡ mẫu nhỏ/tỷ lệ gần biên)." if fleiss else ""))
    elif design_code == "cross_sectional" and effect_type == "PLS_PATH":
        # 23/11/2026 (PLS-SEM): phương pháp căn bậc hai nghịch đảo — Kock & Hadaya 2018 (Inf Syst J 28(1):227-261,
        # doi:10.1111/isj.12131): n > ((z_{1−α} + z_{1−β}) / |β_min|)² với α MỘT phía (công thức gốc). SAP kiểm hệ số
        # đường dẫn bằng KTC bootstrap HAI phía ⇒ dùng z_{1−α/2} (thận trọng hơn, N lớn hơn) — ghi rõ trong công thức.
        if not (0 < abs(effect_val) < 1):
            raise InvalidEffectSizeError(
                f"PLS-SEM cần --effect-size là HỆ SỐ ĐƯỜNG DẪN nhỏ nhất cần phát hiện |β_min| trong (0,1), nhận {effect_val}.")
        n = math.ceil(((z(alpha / 2) + z(1 - power)) / abs(effect_val)) ** 2)
        kq.update(n_per_group=n, n_total=n)
        # số thập phân kiểu Việt (dấu phẩy) — bản thảo G7 chép nguyên chuỗi này; G7-AUTO-06 bắt «α = 0.05»
        _vn = lambda x: f"{x}".replace(".", ",")  # noqa: E731
        kq["formula"] = (f"PLS-SEM — phương pháp căn bậc hai nghịch đảo (Kock & Hadaya 2018, doi:10.1111/isj.12131): "
                         f"n > ((z₁₋α/₂ + z₁₋β)/|β_min|)² với |β_min| = {_vn(f'{abs(effect_val):.2f}')}, "
                         f"α = {_vn(alpha)} hai phía, lực {power:.0%} ⇒ n = {n}. Công thức gốc dùng α MỘT phía; SAP "
                         "kiểm định hệ số đường dẫn bằng KTC bootstrap HAI phía nên dùng z₁₋α/₂ (thận trọng hơn)")
    elif design_code == "cross_sectional" or (design_code in ("rct", "cohort") and effect_type == "PREVALENCE"
                                              and hypothesis_type == "descriptive_precision"):
        # 15/12/2026 (biến thể pilot_feasibility — CONSORT Pilot 2016): RCT/thuần tập mà PI khai «mô tả» ở G0 (thí
        # điểm/khả thi: ước lượng chỉ số khả thi kèm KTC, không kiểm định hiệu quả) tính cỡ mẫu theo ĐỘ CHÍNH XÁC của
        # MỘT tỷ lệ như cắt ngang. Trước bản vá nhánh này chỉ mở cho cắt ngang ⇒ RCT thí điểm rơi về «[CẦN EFFECT
        # SIZE]» (không có hiệu ứng nào để ấn định) hoặc mượn OR/RR của y văn G1 (sai bản chất tham số).
        if not (0 < effect_val < 1):
            raise InvalidEffectSizeError(
                f"Thiết kế cắt ngang cần TỶ LỆ ước lượng p trong (0,1), nhận được {effect_val}.")
        n = n_prevalence(effect_val, precision, alpha)
        kq.update(n_per_group=n, n_total=n)
        _p_label = "tỷ lệ hiện mắc ước lượng" if effect_type == "PREVALENCE" else "tỷ lệ"
        kq["formula"] = (f"Cỡ mẫu ước lượng một tỷ lệ theo độ chính xác "
                         f"(Lwanga & Lemeshow/Cochran, xấp xỉ chuẩn): {_p_label} p={_v(effect_val, 2)}, "
                         f"sai số cho phép d={_v(precision)}, alpha={_v(alpha)}")
    elif design_code == "diagnostic":
        if effect_type != "AUC":
            raise InvalidEffectSizeError(
                f"Thiết kế chẩn đoán cần --effect-type AUC (nhận được {effect_type}) — hệ KHÔNG thay bằng AUC mặc định.")
        if prevalence is None or not (0 < prevalence < 1):
            raise InvalidEffectSizeError(
                "Thiết kế chẩn đoán cần TỶ LỆ HIỆN MẮC p của quần thể tuyển (--prevalence, có nguồn) để quy số ca "
                "bệnh ra tổng N — hệ KHÔNG mặc định.")
        n_benh, n_khong = n_auc_hanley_mcneil(effect_val, alpha, power, kappa=(1 - prevalence) / prevalence)
        kq.update(n_per_group=n_benh + n_khong, n_total=n_benh + n_khong, n_benh=n_benh, n_khong_benh=n_khong)
        kq["formula"] = (f"Hanley–McNeil 1982 (PMID 7063747): kiểm định AUC={_v(effect_val, 2)} so với 0,5 (hai phía) — "
                         f"{n_benh} ca bệnh + {n_khong} ca không bệnh (tỷ lệ hiện mắc p={_v(prevalence, 2)}, "
                         f"κ=(1−p)/p={_v((1 - prevalence) / prevalence, 2)}). [CẦN — phần mềm khác (PASS/MedCalc/pROC) có "
                         "thể cho N hơi khác do giả định phương sai khác; nếu cỡ mẫu phụ thuộc chủ yếu vào con số này, "
                         "nhờ thống kê viên đối chiếu.]")
    else:
        kq["formula"] = (f"[CẦN CÔNG THỨC CỤ THỂ — tổ hợp design_code={design_code} + "
                         f"effect_type={effect_type} chưa có công thức tự động. "
                         "Bác sĩ/thống kê viên cần chọn công thức phù hợp thủ công.]")
    return kq


def he_so_thiet_ke(icc, cluster_size, cluster_cv=None):
    """Hiệu ứng thiết kế cụm. Không khai CV ⇒ 1 + (m − 1)·ICC (cụm bằng nhau). Khai CV cỡ cụm ⇒ công thức cụm KHÔNG đều
    1 + ((CV² + 1)·m − 1)·ICC (Rutterford, Copas & Eldridge 2015, phương trình (17), doi:10.1093/ije/dyv113 — đổi nguồn
    03/12/2026 theo CAPA-20261203-01: bài Eldridge 2006 không lấy được toàn văn).
    Thêm 16/10/2026 (diễn tập C1a, F1): đề cương nộp dùng CV 1,0 (DE 1,78) trong khi G3 chỉ tính được DE 1,38."""
    if cluster_cv is None:
        return 1 + (cluster_size - 1) * icc
    if cluster_cv < 0:
        raise ValueError("--cluster-cv phải ≥ 0")
    return 1 + ((cluster_cv ** 2 + 1) * cluster_size - 1) * icc


def or_nho_nhat_thu_bac(n, phan_bo, sd_x, buoc, r2=0.0, alpha=0.05, power=0.80):
    """Tỷ số chênh (OR > 1) nhỏ nhất phát hiện được cho mỗi `buoc` đơn vị của MỘT phơi nhiễm liên tục trong hồi quy
    logistic thứ tự (tỷ số chênh tương xứng) — công thức Whitehead (Stat Med 1993;12:2257–2271, PMID 8134732,
    doi:10.1002/sim.4780122404) đảo theo β:

        β² = 3·(z₁₋α/₂ + z₁₋β)² / [n · (1 − Σpᵢ³) · Var(X) · (1 − R²)],  Var(X) = (ĐLC/bước)²

    pᵢ: tỷ lệ dự kiến ở từng mức của kết cục thứ bậc; R²: hệ số xác định khi hồi quy phơi nhiễm theo biến hiệu chỉnh.
    Thêm 17/10/2026 (hội đồng G0 C1a, DP-G0-1): lực cho mục tiêu phụ đã có trong đề cương nộp (Bảng 4.2) nhưng G3 chưa
    tính được, nên SAP §12 vẫn ghi «Power: không dùng»."""
    p = [float(x) for x in phan_bo]
    if len(p) < 2 or any(x < 0 for x in p) or abs(sum(p) - 1) > 0.011:
        raise ValueError(f"phân bố kết cục thứ bậc phải ≥ 2 mức, không âm, tổng ≈ 1 (đang {sum(p):.3f})")
    if n <= 0 or sd_x <= 0 or buoc <= 0 or not 0 <= r2 < 1:
        raise ValueError("cần n > 0, ĐLC > 0, bước > 0 và 0 ≤ R² < 1")
    he_so = 1 - sum(x ** 3 for x in p)
    beta2 = 3 * (z(alpha / 2) + z(1 - power)) ** 2 / (n * he_so * (sd_x / buoc) ** 2 * (1 - r2))
    return math.exp(math.sqrt(beta2))


def tinh_luc_muc_tieu_phu(cfg, n_danh_nghia, dropout, design_effect, alpha, power):
    """Bảng lực cho mục tiêu phụ khai ở `gate_params.G3.luc_muc_tieu_phu` (KHÔNG đổi N — N vẫn do kết cục chính quyết).

    Hai cột: n danh nghĩa chưa gom cụm (tái lập được bảng của đề cương) và n hiệu dụng thận trọng = n·(1 − bỏ cuộc)/DE.
    DE của kết cục chính là CHẶN TRÊN cho phóng đại phương sai của hệ số một phơi nhiễm đo ở cấp cá nhân:
    ≈ 1 + (m − 1)·ρₓ·ρᵧ ≤ DE (Scott & Holt, JASA 1982;77:848–854, doi:10.1080/01621459.1982.10477897).
    Khai báo sai ⇒ trả {"loi": …} để A4 in rõ chỗ cần sửa, không đoán thay."""
    try:
        if not isinstance(cfg, dict):
            raise ValueError("luc_muc_tieu_phu phải là một đối tượng JSON")
        phan_bo = cfg.get("phan_bo_ket_cuc") or {}
        sd_ds = cfg.get("sd_gia_dinh") or []
        if not isinstance(phan_bo, dict) or not phan_bo or not isinstance(sd_ds, list) or not sd_ds:
            raise ValueError("cần phan_bo_ket_cuc (tên → tỷ lệ từng mức) và sd_gia_dinh (danh sách ĐLC)")
        buoc = float(cfg.get("buoc") or 1)
        r2 = float(cfg.get("r2") or 0)
        if not n_danh_nghia or n_danh_nghia <= 0:
            raise ValueError("chưa có N (confirmed_n hoặc N tối thiểu) để tính lực")
        de = float(design_effect) if design_effect else 1.0
        n_phan_tich = math.floor(n_danh_nghia * (1 - (dropout or 0)))
        n_hieu_dung = n_phan_tich / de
        bang = []
        for ten, ty_le in phan_bo.items():
            for sd in sd_ds:
                bang.append({
                    "phan_bo": ten, "mot_tru_tong_p3": round(1 - sum(float(x) ** 3 for x in ty_le), 3), "sd": sd,
                    "or_danh_nghia": round(or_nho_nhat_thu_bac(n_danh_nghia, ty_le, float(sd), buoc, r2, alpha,
                                                               power), 3),
                    "or_hieu_dung": round(or_nho_nhat_thu_bac(n_hieu_dung, ty_le, float(sd), buoc, r2, alpha,
                                                              power), 3),
                })
    except (TypeError, ValueError) as exc:
        return {"loi": str(exc)}
    hd = [d["or_hieu_dung"] for d in bang]
    dn = [d["or_danh_nghia"] for d in bang]
    return {
        "muc_tieu": cfg.get("muc_tieu") or "mục tiêu phụ",
        "ket_cuc": cfg.get("ket_cuc") or "kết cục thứ bậc",
        "phoi_nhiem": cfg.get("phoi_nhiem") or "phơi nhiễm",
        "don_vi": cfg.get("don_vi") or "đơn vị", "buoc": buoc, "r2": r2,
        "phan_tich": "hồi quy logistic thứ tự (tỷ số chênh tương xứng) — Whitehead 1993",
        "alpha": alpha, "power": power, "n_danh_nghia": n_danh_nghia, "n_phan_tich": n_phan_tich,
        "design_effect": round(de, 6), "n_hieu_dung": round(n_hieu_dung, 1),
        "bang": bang,
        "khoang_or_danh_nghia": [min(dn), max(dn)],
        "khoang_or_hieu_dung": [min(hd), max(hd)],
        "khoang_or_chieu_giam_hieu_dung": [round(1 / max(hd), 3), round(1 / min(hd), 3)],
        "nguon": cfg.get("nguon") or "[CẦN NGUỒN giả định — pilot/HIS/y văn]",
    }


def dong_luc_muc_tieu_phu(kq):
    """MỘT dòng tóm tắt dùng chung cho A4 PHẦN 4 và SAP §12 (run_g4_auto) — hai nơi in cùng một con số."""
    if not kq or kq.get("loi"):
        return None
    lo, hi = kq["khoang_or_hieu_dung"]
    g_lo, g_hi = kq["khoang_or_chieu_giam_hieu_dung"]
    dn_lo, dn_hi = kq["khoang_or_danh_nghia"]
    # 23/11/2026 (chốt «điền sai kiểu» Q4): dòng này vào SAP §12 và A4 — số theo quy ước tiếng Việt (C1a: «α = 0.05»)
    buoc = f"{_v(kq['buoc'])} {kq['don_vi']}"
    return (f"{kq['muc_tieu']} ({kq['phan_tich']}): với N = {kq['n_danh_nghia']}, α = {_v(kq['alpha'])} hai phía, "
            f"lực {round(kq['power'] * 100)}%, OR nhỏ nhất phát hiện được cho mỗi {buoc} {kq['phoi_nhiem']} là "
            f"{_v(lo, 2)}–{_v(hi, 2)} (chiều giảm {_v(g_lo, 2)}–{_v(g_hi, 2)}) ở n hiệu dụng ≈ "
            f"{_v(kq['n_hieu_dung'], 0)} (sau {kq['n_danh_nghia'] - kq['n_phan_tich']} phiếu dự phòng hỏng, ÷ DE "
            f"{_v(kq['design_effect'], 2)}); chưa gom cụm {_v(dn_lo, 2)}–{_v(dn_hi, 2)}. Giả định phân bố kết cục, ĐLC "
            "phơi nhiễm và R² tính lại khi có số liệu khảo sát thử và HIS")


def _nua_do_rong_wilson(n, p=0.5, alpha=0.05):
    """Nửa độ rộng khoảng tin cậy Wilson (điểm %) của một tỷ lệ p ở mẫu số n."""
    q = z(alpha / 2)
    return 100 * q * math.sqrt(p * (1 - p) / n + q * q / (4 * n * n)) / (1 + q * q / n)


def tinh_kich_ban_muc_tieu_phu(cfg, n, alpha=0.05):
    """Số người DỰ KIẾN ở mẫu số từng mục tiêu phụ, khai ở `gate_params.G3.kich_ban_muc_tieu_phu` (KHÔNG đổi N).

    Vì sao (rà kế hoạch phân tích 23/12/2026): N tính cho kết cục chính; mẫu số của mục tiêu phụ là phần còn lại sau một
    chuỗi điều kiện (được xét nghiệm → được đo lại → bất thường → …) nên có thể chỉ còn vài người mà đề cương không báo
    trước. Mỗi hàng là một kịch bản: `nhanh` = một hay nhiều chuỗi tỷ lệ; mỗi mắt xích phải có tỷ lệ trong (0; 1] và
    NGUỒN (PMID/DOI) hoặc ghi rõ là giả định. Nhiều nhánh là phép HỢP: nhánh lớn nhất (trùng người hết) đến tổng các
    nhánh (không ai trùng). Khai sai ⇒ {"loi": …} để A4 in chỗ cần sửa, không đoán thay."""
    try:
        if not isinstance(cfg, dict) or not isinstance(cfg.get("hang"), list) or not cfg["hang"]:
            raise ValueError("cần đối tượng có `hang` là danh sách kịch bản")
        if not n or n <= 0:
            raise ValueError("chưa có N (confirmed_n hoặc N tối thiểu)")
        hang = []
        for i, h in enumerate(cfg["hang"], 1):
            nhanh = h.get("nhanh") if isinstance(h, dict) else None
            if not isinstance(nhanh, list) or not nhanh or not h.get("muc_tieu") or not h.get("kich_ban"):
                raise ValueError(f"hàng {i}: cần muc_tieu, kich_ban và nhanh")
            so, chuoi = [], []
            for chuoi_nhanh in nhanh:
                gia_tri, mo_ta = float(n), []
                for b in chuoi_nhanh or [{}]:
                    ty_le = float(b.get("ty_le") or 0)
                    if not 0 < ty_le <= 1:
                        raise ValueError(f"hàng {i}: ty_le phải nằm trong (0; 1]")
                    if not str(b.get("ten") or "").strip() or not str(b.get("nguon") or "").strip():
                        raise ValueError(f"hàng {i}: mỗi mắt xích cần ten và nguon (PMID/DOI, hoặc ghi rõ «giả định»)")
                    gia_tri *= ty_le
                    mo_ta.append(f"{b['ten']} {_v(100 * ty_le, 1)}% ({b['nguon']})")
                so.append(gia_tri)
                chuoi.append(" × ".join(mo_ta))
            hang.append({"muc_tieu": h["muc_tieu"], "kich_ban": h["kich_ban"], "chuoi": chuoi,
                         "thap": int(math.floor(max(so) + 0.5)),
                         "cao": int(math.floor(min(sum(so), float(n)) + 0.5))})
    except (TypeError, ValueError, AttributeError) as exc:
        return {"loi": str(exc)}
    return {"n": n, "alpha": alpha, "hang": hang,
            "do_chinh_xac": [{"n": k, "nua_do_rong": round(float(_nua_do_rong_wilson(k, 0.5, alpha)), 1)}
                             for k in (cfg.get("co_mau_tham_chieu") or [10, 30, 50, 100])],
            "ghi_chu": [str(x) for x in (cfg.get("ghi_chu") or [])]}


def ap_fpc_cum(n_total, design_code, population_n=None, icc=None, cluster_size=None, cluster_cv=None, so_nhom=2,
               ve_tron=None):
    """(n_total sau FPC/cụm, n_per_group tương ứng, ghi chú, design_effect hoặc None, số cụm hoặc None,
    N NGAY TRƯỚC khi nhân DE — tức sau FPC nếu có). `so_nhom` (23/11/2026): bệnh–chứng ghép cặp cá thể 1:M ⇒ 1 + M
    (n_per_group = số ca = số bộ ghép), mặc định 2 nhóm bằng nhau. `ve_tron`: lý do làm tròn (`CMBT.ve_lam_tron`)."""
    if not n_total or not (population_n or (icc is not None and cluster_size)):
        return n_total, (n_total if design_code in ONE_GROUP_DESIGNS else math.ceil(n_total / so_nhom)), "", None, \
            None, n_total
    n2, note = apply_fpc_and_cluster_de(n_total, population_n, icc, cluster_size, cluster_cv)
    if design_code not in ONE_GROUP_DESIGNS and so_nhom > 1:
        # 24/12/2026: 174 × 1,35 = 235 rồi in «118 người mỗi nhóm (N tổng = 235)» — làm tròn lên cho chia tròn nhóm
        n_le, n2 = n2, so_nhom * math.ceil(n2 / so_nhom)
        if n2 != n_le:
            note += f" Làm tròn {n_le} lên {n2} cho {ve_tron or f'chia đều {so_nhom} nhóm'}."
    de = he_so_thiet_ke(icc, cluster_size, cluster_cv) if (icc is not None and cluster_size) else None
    so_cum = math.ceil(n2 / cluster_size) if de is not None else None
    n_truoc_de = math.ceil(n_total / (1 + n_total / population_n)) if population_n else n_total
    # VÁ 04/10/2026 (G3-06): thiết kế MỘT nhóm giữ n_per_group = n_total sau FPC/cụm (trước đây bị chia đôi).
    n_nhom = n2 if design_code in ONE_GROUP_DESIGNS else math.ceil(n2 / so_nhom)
    return n2, n_nhom, note, de, so_cum, n_truoc_de


#: Thước đo hiệu ứng dạng TỶ SỐ — giá trị «không hiệu ứng» là 1, không phải 0.
TY_SO_HIEU_UNG = ("OR", "RR", "HR")


def bien_thien_hieu_ung(effect_val, effect_type, m):
    """Hiệu ứng «bằng m lần» hiệu ứng cơ sở cho bảng độ nhạy G3 (06/12/2026).

    AUC: biến thiên phần vượt 0,5. Tỷ số (OR/RR/HR): biến thiên trên thang LOG — ES^m = exp(m × log ES). Vì sao: nhân
    thẳng tỷ số với m đo nhầm khoảng cách tới 1 chứ không phải tới 0 — RR 1,25 × 0,8 = 1,00 là «không hiệu ứng» (ô
    N/A không lý do, kịch bản trọn vòng bán thực nghiệm 06/12/2026 kẹt G3-AUTO-09), và với tỷ số bảo vệ phép nhân ĐẢO
    nghĩa: OR 0,5 × 0,8 = 0,4 là hiệu ứng LỚN hơn trong cột «80 %». Trên thang log 0,5^0,8 ≈ 0,574 (nhỏ hơn) và
    1,25^0,8 ≈ 1,195 — đúng nghĩa «hiệu ứng bằng 80 %» cho cả hai chiều. Thước đo khác (hiệu số, SMD…): × m."""
    if effect_type == "AUC":
        return 0.5 + (effect_val - 0.5) * m
    if effect_type in TY_SO_HIEU_UNG and effect_val > 0:
        return effect_val ** m
    return effect_val * m


def sensitivity_table(design_code, base_n, effect_val, effect_type, alpha, p_event=0.30, p0=0.30, sd=None, *,
                      power=0.80, precision=0.05, prevalence=None, hypothesis_type="superiority", margin=None,
                      outcome_direction=None, population_n=None, icc=None, cluster_size=None, cluster_cv=None,
                      ghep_ca_the=None, chia=None, o_hieu_chinh=None, o_cung_cach=None):
    """Bảng độ nhạy N tổng (TRƯỚC dropout, SAU FPC/cụm như N chính): hàng = power, cột = biến thiên tham số chính.

    Superiority: ES × 0,8/1,0/1,2 (AUC: biến thiên phần vượt 0,5; tỷ số OR/RR/HR: biến thiên trên thang log, ES^m —
    xem `bien_thien_hieu_ung`). Non-inferiority: biên Δ × 0,8/1,0/1,2. Mọi ô gọi CHÍNH tinh_n_loi + ap_fpc_cum như
    main() ⇒ ô (power đang dùng, ×1,0) BẰNG N chính theo cấu trúc (G3-06). base_n giữ chỗ cho chữ ký cũ (không dùng).
    `o_hieu_chinh` (29/12/2026): danh sách do nơi gọi đưa vào, mỗi ô ra số thêm một bộ (power, hệ số, N, đã áp hiệu chỉnh
    liên tục hay chưa); `cau_o_hieu_chinh` viết thành chú thích dưới bảng.
    `o_cung_cach` (30/12/2026): (power, hệ số, N nếu cũng hiệu chỉnh) của các ô KHÔNG hiệu chỉnh ở nhánh hai tỷ lệ."""
    powers = sorted({0.70, 0.80, 0.90, round(float(power), 4)})
    mults = [0.80, 1.00, 1.20]
    rows = []
    ni = hypothesis_type in ("non_inferiority", "equivalence")
    for pwr in powers:
        row = []
        for m in mults:
            ev, mg = effect_val, margin
            if ni:
                mg = (margin or 0) * m
            elif effect_val is not None:
                ev = bien_thien_hieu_ung(effect_val, effect_type, m)

            def _mot_o(ep=False):
                kq_ = tinh_n_loi(design_code, effect_type, ev, alpha, pwr, p0=p0, p_event=p_event, sd=sd,
                                 precision=precision, prevalence=prevalence, hypothesis_type=hypothesis_type, margin=mg,
                                 outcome_direction=outcome_direction, ghep_ca_the=ghep_ca_the, chia=chia,
                                 ep_hieu_chinh=ep)
                return kq_, kq_["n_total"] and ap_fpc_cum(
                    kq_["n_total"], design_code, population_n, icc, cluster_size, cluster_cv,
                    so_nhom=CMBT.boi_so(chia) if chia else so_nhom_ghep(ghep_ca_the))[0]

            try:
                kq, n = _mot_o()
                if not n:
                    row.append("N/A")
                    continue
            except (InvalidEffectSizeError, ValueError, ZeroDivisionError, OverflowError):
                row.append("N/A")
                continue
            row.append(n)
            if o_hieu_chinh is not None:
                o_hieu_chinh.append((pwr, m, n, kq["hieu_chinh_lien_tuc"]))
            if o_cung_cach is not None and not kq["hieu_chinh_lien_tuc"]:
                kq_ep, n_ep = _mot_o(True)
                if kq_ep["hieu_chinh_lien_tuc"]:
                    o_cung_cach.append((pwr, m, n_ep))
        rows.append((pwr, row))
    return rows, mults


def cau_o_hieu_chinh(o_hieu_chinh, o_cung_cach=None):
    """Chú thích dưới bảng độ nhạy: ô nào đã áp hiệu chỉnh liên tục Fleiss; None khi không ô nào áp.

    29/12/2026: hiệu chỉnh chỉ bật khi mỗi nhóm dưới 100 người hoặc tỷ lệ gần biên (`n_two_proportion_auto`), nên trong
    cùng một bảng có ô cao hẳn lên vì hiệu chỉnh chứ không vì tham số. Bản cũ chỉ nói ở câu công thức của ô cơ sở. Ghi ở
    chú thích, không chèn ký hiệu vào ô: bộ chấm G3 đọc mỗi ô là một con số."""
    co = [o for o in o_hieu_chinh or [] if o[3]]
    if not co:
        return None
    nguon = "hiệu chỉnh liên tục Fleiss (khi mỗi nhóm dưới 100 người hoặc có tỷ lệ dưới 10% hay trên 90%)"
    if len(co) == len(o_hieu_chinh):
        return f"Mọi ô của bảng đã áp {nguon}."
    ds = "; ".join(f"lực {round(p * 100)}% ở cột × {m}: {n}" for p, m, n, _ in co)
    return (f"Ô đã áp {nguon}: {ds}. Các ô còn lại theo công thức xấp xỉ chuẩn, không hiệu chỉnh; chênh lệch giữa hai loại "
            "ô có một phần do hiệu chỉnh."
            + (" Nếu cũng hiệu chỉnh các ô còn lại thì N là: "
               + "; ".join(f"lực {round(p * 100)}% ở cột × {m}: {n}" for p, m, n in o_cung_cach)
               + ". So các mức lực với nhau thì dùng những số này." if o_cung_cach else ""))


# Tham số được nhân 0,8/1,0/1,2 trong bảng độ nhạy của bộ tính biến thể, khi không phải «hiệu ứng» (ES) — đồng thuận
# hai phương pháp đo nhân KHOẢNG ĐỆM giữa ngưỡng chấp nhận Δ và giới hạn đồng thuận kỳ vọng |μ| + z₁₋γ/₂·σ
# (`co_mau_bien_the.n_toi_thieu` nhánh method_agreement), không nhân thẳng Δ — nhãn cột phải nói đúng đại lượng đã nhân.
_THAM_BANG_BIEN_THE = {"method_agreement": "(Δ − |μ| − z·σ)"}


def bang_do_nhay_bien_the(meta, power, alpha):
    """Bảng độ nhạy cho đề tài khai BIẾN THỂ có bộ tính (04/12/2026): cùng khuôn `sensitivity_table` (hàng = power,
    cột = hiệu ứng × 0,8/1,0/1,2) nhưng mỗi ô là N tối thiểu của CHÍNH bộ tính biến thể (bien_the_thiet_ke.co_mau_cho_g3)
    ⇒ ô (power đang dùng, ×1,0) BẰNG N chính theo cấu trúc. Ô bộ tính không ra số ⇒ «N/A»."""
    powers = sorted({0.70, 0.80, 0.90, round(float(power), 4)})
    mults = [0.80, 1.00, 1.20]
    rows = []
    for pwr in powers:
        row = []
        for m in mults:
            kq = BTTK.co_mau_cho_g3(meta, he_so=m, luc=pwr, alpha=alpha)
            row.append(kq["n"] if kq and kq.get("n") else "N/A")
        rows.append((pwr, row))
    return rows, mults


def ap_co_mau_bien_the(meta, design_code, alpha, power, dropout, n_adjusted_chuoi):
    """N theo BỘ TÍNH của biến thể thiết kế G1 (04/12/2026) — None khi không áp (xem co_mau_cho_g3).

    Vì sao: kịch bản trọn vòng bậc thang (24 phòng khám × 4 bước) — G3 không đọc khối biến thể nên tính stepped-wedge như
    RCT cụm song song (DE = 1 + 49 × 0,05 = 3,45 ⇒ N tối thiểu 1.484 > 1.200 đã chốt) ⇒ G3-AUTO-13 «thiếu lực» sai,
    trong khi Hussey & Hughes 2007 cho 24 cụm × 5 giai đoạn × 8 người = 960 người phân tích được, lực 82,5 %. G3 vẫn là
    chủ của α/lực: bộ tính chạy với α/lực của G3 (cổng đối chiếu với tham_so khai ở G1). Trả dict: n_total (phân tích
    được, trước bỏ cuộc), n_per_group, n_adjusted, n_clusters, formula, ket_qua (ghi checkpoint `bien_the_co_mau`)."""
    kq = BTTK.co_mau_cho_g3(meta, luc=power, alpha=alpha)
    if kq is None or kq.get("chua_do") and not kq.get("loi"):
        return None
    ma = kq["ma"]
    ten = (BTTK.BIEN_THE.get(ma) or {}).get("ten") or ma
    ghi = {k: kq.get(k) for k in ("ma", "n", "so_nhom", "so_cum", "mo_ta", "nguon", "loi", "don_vi", "n_truoc",
                                  "n_sau", "phan_bo") if k in kq}
    if kq.get("loi") or not kq.get("n"):
        return {"ket_qua": ghi, "loi": kq.get("loi") or ["bộ tính không ra số"]}
    n_total = int(kq["n"])
    # 04/12/2026: ITS đếm ĐIỂM THỜI GIAN của chuỗi tổng hợp — không có «người bỏ cuộc» khỏi một điểm ⇒ không bù bỏ
    # cuộc (chia cho 1 − dropout sẽ đòi thêm tháng dữ liệu không có căn cứ).
    diem = kq.get("don_vi") == "diem_thoi_gian"
    chia = CMBT.cach_chia(kq)
    n_adjusted = n_total if diem else CMBT.n_sau_du_phong(n_total, dropout, CMBT.boi_so(chia))
    tham_khao = (f" Công thức của mã thiết kế chuỗi «{design_code}» cho N tối thiểu {QDSK.viet_so(n_adjusted_chuoi)} — chỉ "
                 "để đối chiếu, KHÔNG dùng cho thiết kế này." if n_adjusted_chuoi else "")
    ghi.update(n_adjusted=n_adjusted, n_adjusted_chuoi=n_adjusted_chuoi or None)
    so_luong = (f"Tổng {QDSK.viet_so(n_total)} điểm thời gian ({kq.get('n_truoc')} trước + {kq.get('n_sau')} sau can "
                "thiệp; đơn vị là điểm của chuỗi tổng hợp, không phải người — không bù bỏ cuộc)." if diem else
                # 17/12/2026 (nghiên cứu sinh thái): đơn vị phân tích là KHU VỰC — không đếm người
                f"N phân tích được {QDSK.viet_so(n_total)} khu vực (đơn vị phân tích là khu vực, không phải người; "
                "trước bù khu vực thiếu dữ liệu)." if kq.get("don_vi") == "khu_vuc" else
                f"N phân tích được {QDSK.viet_so(n_total)} người (trước bù bỏ cuộc).")
    return {"ket_qua": ghi, "loi": [], "n_total": n_total, "n_per_group": CMBT.n_moi_nhom(chia, n_total),
            "n_adjusted": n_adjusted, "n_clusters": kq.get("so_cum"),
            "formula": f"bộ tính của biến thể {ten} — {kq['nguon']}: {kq['mo_ta']}. {so_luong}{tham_khao}"}


def cat_ngang_theo_luc(meta, effect_type) -> bool:
    """Cắt ngang mà N do LỰC KIỂM ĐỊNH quyết định ⇒ giữ khung vượt trội, không ép «mô tả theo độ chính xác».

    PLS-SEM (effect_type PLS_PATH — 23/11/2026) kiểm định hệ số đường dẫn. 10/12/2026 (YC-06): biến thể G1 có bộ tính
    theo lực (ngẫu nhiên Mendel — Brion 2013, `co_mau_bien_the.BO_TINH_THEO_LUC_TREN_CHUOI_MO_TA`): G0 khai H0/H1 cho
    hiệu ứng nhân quả — bản cũ ép G3 về «descriptive_precision» nên loại giả thuyết G0 ≠ G3 chặn ký G4."""
    bt = (((meta or {}).get("gate_params") or {}).get("G1") or {}).get(BTTK.KHOA_G1)
    return effect_type == "PLS_PATH" or (isinstance(bt, dict)
                                         and bt.get("ma") in CMBT.BO_TINH_THEO_LUC_TREN_CHUOI_MO_TA)


def load_checkpoint(path):
    """Đọc checkpoint JSON nếu tồn tại."""
    if Path(path).exists():
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    return {}

def guardrail_check(artifact, n_adjusted, effect_val, missing_sd=False, khong_co_mau=False, da_xac_nhan=False,
                    khong_bo_cuoc=False):
    """Kiểm guardrail R1-R7 cho G3. `da_xac_nhan` (23/12/2026): người có thẩm quyền đã xác nhận ⇒ A4 không còn ô xin
    xác nhận, R6 không đòi nhãn [CẦN…]. `khong_co_mau` (11/12/2026): biến thể KHÔNG có cỡ mẫu theo sổ biến thể (tổng quan
    phạm vi) — A4 chỉ còn MỘT ô người chốt (xác nhận lý do), không có effect size/bỏ cuộc để xin ⇒ R6 cần ≥ 1 ô.
    `khong_bo_cuoc` (24/12/2026): chuỗi thời gian gián đoạn đếm điểm thời gian, không có tỷ lệ bỏ cuộc để xin ⇒ A4 đã
    khai đủ nguồn chỉ còn hai ô (effect size; σ và ρ), R6 cần ≥ 2 ô. Đòi 3 ô là chặn đề tài vì khai đủ nguồn."""
    errors, warnings = [], []
    # R1 — Không bịa PMID
    if re.search(r'PMID:\d{8}(?!\d)', artifact):
        pmids = re.findall(r'PMID:(\d+)', artifact)
        if any(int(p) > 40000000 for p in pmids):
            errors.append("R1 🔴 Có thể có PMID không thật")
        else:
            warnings.append("R1 ✅ PMID nằm trong khoảng hợp lý")
    else:
        warnings.append("R1 ✅ Không có PMID bịa")
    # R2 — Không PII
    if re.search(r'\b(CMND|CCCD|CMT)\s*\d{9,12}', artifact, re.IGNORECASE):
        errors.append("R2 🔴 Phát hiện mẫu PII (CMND/CCCD)")
    else:
        warnings.append("R2 ✅ Không PII")
    # R3 — Không claim approved
    if "APPROVED_EXTERNALLY" in artifact or "G3_STATUS: LOCKED" in artifact:
        errors.append("R3 🔴 Không được tự claim APPROVED/LOCKED")
    else:
        warnings.append("R3 ✅ Không tự claim approved")
    # R4 — Có DRAFT
    # SỬA 2026-07-31 (audit tautology vòng 2): generate_artifact() in cứng
    # đúng 2 lần chuỗi "DRAFT" VÔ ĐIỀU KIỆN (tiêu đề + dòng trạng thái) cho
    # MỌI design_code/effect_val/hypothesis_type — đã xác nhận thực nghiệm
    # 12 tổ hợp thiết kế khác nhau, draft_count LUÔN=2, R4 LUÔN PASS. R4
    # KHÔNG BAO GIỜ có thể BLOCK qua pipeline thật; giá trị hẹp DUY NHẤT là
    # bắt được nếu ai đó XÓA nhãn DRAFT khỏi file .md sau khi sinh
    # (tampering) — không thẩm định N/effect size có đáng tin.
    draft_count = artifact.count("DRAFT")
    if draft_count < 1:
        errors.append("R4 🔴 Thiếu nhãn DRAFT")
    else:
        warnings.append(f"R4 ✅ Nhãn DRAFT đủ ({draft_count} lần)")
    # R5 — Sensitivity analysis
    # SỬA 2026-07-31: luật này chỉ kiểm SỰ HIỆN DIỆN của tiêu đề mục "PHẦN 3
    # — PHÂN TÍCH ĐỘ NHẠY" (luôn có, generate_artifact() in cứng), KHÔNG
    # kiểm NỘI DUNG bảng — PASS ngay cả khi 100% ô là "N/A" (thiếu SD khiến
    # mọi kịch bản không tính được số thật, đã xác nhận thực nghiệm). Thẩm
    # định nội dung bảng THẬT thuộc g3_quality_gate.py::G3-AUTO-09 (đọc số
    # qua parse_sensitivity_table()/cells_na) — không nhân đôi logic đó ở
    # đây.
    if "sensitivity" in artifact.lower() or "độ nhạy" in artifact.lower():
        warnings.append("R5 ✅ Sensitivity analysis gồm nhiều kịch bản")
    else:
        errors.append("R5 🔴 Thiếu sensitivity analysis")
    # R6 — Có [CẦN]
    # SỬA 2026-07-31: generate_artifact() luôn in tối thiểu 4 chuỗi "[CẦN"
    # VÔ ĐIỀU KIỆN (1 ở bảng dropout + ≥2 ở checklist PHẦN 5 theo thiết kế, từ
    # 25/10/2026) — đã xác nhận thực nghiệm can_count dao động 5-11 nhưng LUÔN >=3 ở 12 tổ
    # hợp thử, R6 LUÔN PASS bất kể mức độ hoàn thiện thật của đề tài. Cùng
    # dạng lỗi "thưởng dán nhãn" đã đóng ở G0::guardrail_check_g0() R6.
    # KHÔNG thêm ngưỡng phụ thuộc dữ liệu mới ở đây — PHẦN 5 giữ checklist
    # tĩnh dù bác sĩ đã xác nhận xong qua gate_params.G3, nên đếm "[CẦN"
    # không phản ánh đúng tiến độ; đánh giá hoàn thiện ĐÚNG đã có sẵn ở
    # g3_quality_gate.py (G3-HUMAN-01..07).
    can_count = len(re.findall(r'\[CẦN', artifact))
    if can_count < (0 if da_xac_nhan else 1 if khong_co_mau else 2 if khong_bo_cuoc else 3):
        errors.append(f"R6 🔴 Quá ít trường [CẦN...] ({can_count})")
    else:
        warnings.append(f"R6 ✅ {can_count}+ trường [CẦN...] đã gắn nhãn")
    # R7 — Disclaimer
    # SỬA 2026-07-31: dòng disclaimer được generate_artifact() in cứng VÔ
    # ĐIỀU KIỆN ở cuối artifact — R7 chỉ bắt được tampering (xóa dòng sau
    # khi sinh), không thẩm định bác sĩ có thực sự kiểm chứng nội dung hay
    # chưa. Cùng khuôn R7 đã đóng ở G0/G1/G2/G6/G8/G9 trong đợt audit này.
    if "Cần bác sĩ kiểm chứng" not in artifact:
        errors.append("R7 🔴 Thiếu disclaimer")
    else:
        warnings.append("R7 ✅ Có disclaimer")
    # R8 — Không âm thầm báo N=0 như thể đã tính xong (SỬA: trước đây tổ hợp
    # design/effect chưa có công thức bị fabricate N=100/200 và vẫn PASS lặng
    # lẽ; nay N=0 hợp lệ nhưng PHẢI hiện rõ để bác sĩ biết cần tính thủ công)
    if effect_val and n_adjusted == 0:
        if missing_sd:
            warnings.append("R8 ⚠️ N=0 — có MD nhưng THIẾU SD (độ lệch chuẩn), "
                             "cần bác sĩ/thống kê viên cấp SD từ pilot/y văn (xem formula_used)")
        else:
            warnings.append("R8 ⚠️ N=0 — công thức tự động chưa hỗ trợ tổ hợp design/effect này, "
                             "cần bác sĩ/thống kê viên tính thủ công (xem formula_used)")
    return errors, warnings

def _phan_luc_muc_tieu_phu(kq):
    """PHẦN 2c của A4 — lực cho mục tiêu phụ (chỉ khi `gate_params.G3.luc_muc_tieu_phu` được khai)."""
    if not kq:
        return []
    dong = ["", "---", "", "## PHẦN 2c — LỰC CHO MỤC TIÊU PHỤ (không đổi N của PHẦN 2/2b)", ""]
    if kq.get("loi"):
        return dong + [f"[CẦN SỬA khai báo `gate_params.G3.luc_muc_tieu_phu`] — {kq['loi']}"]
    buoc = f"{kq['buoc']:g} {kq['don_vi']}"
    dong += [
        f"N ở PHẦN 2/2b tính cho kết cục chính. Mục này cho biết, với N đó, mô hình của **{kq['muc_tieu']}** "
        f"({kq['phan_tich']}) phát hiện được tỷ số chênh (OR) nhỏ nhất bao nhiêu cho mỗi {buoc} "
        f"{kq['phoi_nhiem']} (α = {kq['alpha']:g} hai phía, lực {round(kq['power'] * 100)}%, "
        f"R² của {kq['phoi_nhiem']} theo biến hiệu chỉnh = {kq['r2']:g}).",
        "",
        "Công thức: β² = 3·(z₁₋α/₂ + z₁₋β)² / [n·(1 − Σpᵢ³)·(ĐLC/bước)²·(1 − R²)], OR = e^β "
        "(Whitehead 1993, PMID 8134732, doi:10.1002/sim.4780122404).",
        "",
        f"| Phân bố {kq['ket_cuc']} | 1 − Σpᵢ³ | ĐLC {kq['phoi_nhiem']} | OR — n = {kq['n_danh_nghia']}, chưa gom cụm "
        f"| OR — n hiệu dụng ≈ {kq['n_hieu_dung']:.0f} (thận trọng) |",
        "|---|---|---|---|---|",
    ]
    dong += [f"| {d['phan_bo']} | {d['mot_tru_tong_p3']:.3f} | {d['sd']:g} {kq['don_vi']} | {d['or_danh_nghia']:.3f} "
             f"| {d['or_hieu_dung']:.3f} |" for d in kq["bang"]]
    lo, hi = kq["khoang_or_hieu_dung"]
    g_lo, g_hi = kq["khoang_or_chieu_giam_hieu_dung"]
    dong += [
        "",
        f"**Thận trọng:** OR nhỏ nhất phát hiện được {lo:.2f}–{hi:.2f} cho mỗi {buoc} (chiều giảm {g_lo:.2f}–{g_hi:.2f}).",
        "",
        f"n hiệu dụng = {kq['n_danh_nghia']} × (1 − dự phòng phiếu hỏng) = {kq['n_phan_tich']}, chia DE "
        f"{round(kq['design_effect'], 4):g} của kết cục chính. DE này là CHẶN TRÊN: với phơi nhiễm đo ở cấp cá nhân, phương "
        "sai của hệ số hồi quy phóng đại khoảng 1 + (m − 1)·ρₓ·ρᵧ ≤ DE — giả định thận trọng của nhóm, "
        "[CẦN THỐNG KÊ VIÊN KIỂM]; ICC thật của phơi nhiễm ước lượng từ dữ liệu.",
        "",
        f"Nguồn giả định: {kq['nguon']}. [CẦN THỐNG KÊ VIÊN KIỂM] — tính lại khi có số liệu khảo sát thử và HIS; "
        "thay đổi sau khi khoá SAP ghi «SAP AMENDMENT».",
    ]
    return dong


def _phan_kich_ban_muc_tieu_phu(kq):
    """PHẦN 3b của A4 — số người dự kiến cho từng mục tiêu phụ (chỉ khi `kich_ban_muc_tieu_phu` được khai)."""
    if not kq:
        return []
    dong = ["", "---", "", "## PHẦN 3b — SỐ NGƯỜI DỰ KIẾN CHO MỤC TIÊU PHỤ (không đổi N của PHẦN 2)", ""]
    if kq.get("loi"):
        return dong + [f"[CẦN SỬA khai báo `gate_params.G3.kich_ban_muc_tieu_phu`] — {kq['loi']}"]
    dong += [f"N = {kq['n']} tính cho kết cục chính. Bảng dưới nhân N với các tỷ lệ có nguồn để ước lượng còn bao nhiêu "
             "người ở mẫu số của từng mục tiêu phụ; ô có hai số là từ «các nhánh trùng người hết» đến «không ai trùng».",
             "", "| Mục tiêu | Kịch bản | Chuỗi tỷ lệ và nguồn | Số người dự kiến |", "|---|---|---|---|"]
    for h in kq["hang"]:
        so = f"{h['thap']}" if h["thap"] == h["cao"] else f"{h['thap']}–{h['cao']}"
        dong.append(f"| {h['muc_tieu']} | {h['kich_ban']} | {'; cộng: '.join(h['chuoi'])} | {so} |")
    dong += ["", f"Nửa độ rộng khoảng tin cậy {int(round(100 * (1 - kq['alpha'])))}% (Wilson) của một tỷ lệ quanh 50%: "
             + "; ".join(f"{d['n']} người ±{_v(d['nua_do_rong'], 1)} điểm phần trăm" for d in kq["do_chinh_xac"]) + "."]
    return dong + [d for g in kq["ghi_chu"] for d in ("", g)]


def xac_nhan_g3(g3):
    """Ngày + vai của lần xác nhận G3 đã ghi ở study_meta (None khi chưa). CHỈ thuật lại: còn hiệu lực hay không do
    g3_quality_gate chấm bằng dấu vân tay — A4 không tự kết luận."""
    g3 = g3 if isinstance(g3, dict) else {}
    luc = str(g3.get("reviewed_at") or "")
    if not (g3.get("assumptions_confirmed") is True and g3.get("effect_source_confirmed") is True
            and re.match(r"\d{4}-\d{2}-\d{2}T", luc) and g3.get("dau_van_tay_chot")):
        return None
    return {"ngay": f"{luc[8:10]}/{luc[5:7]}/{luc[:4]}", "vai": str(g3.get("reviewed_by_role") or "người có thẩm quyền"),
            "dropout_source": str(g3.get("dropout_source") or "").strip()}


#: Câu ghi chép nội bộ của `ap_co_mau_bien_the`: giữ ở dòng «Công thức» (PHẦN 1), không vào khối dán đề cương.
_CAU_DOI_CHIEU_MA_CHUOI = re.compile(r"\s*(?:N phân tích được [\d.]+ (?:người|khu vực) \([^()]*\)\.)?\s*Công thức của mã thiết "
                                     r"kế chuỗi [^.]*?— chỉ để đối chiếu, KHÔNG dùng cho thiết kế này\.")


def _cau_cong_thuc(formula_used, da_xac_nhan=False):
    """«Cỡ mẫu được tính theo …» của khối dán vào đề cương: chữ của `co_mau_bien_the.cong_thuc_viet` (không tiếng Anh,
    không tên tham số lệnh), bỏ câu đối chiếu với công thức mã chuỗi (còn nguyên ở PHẦN 1), không hai dấu chấm liền. Lời
    dặn «[CẦN …]» GIỮ cho tới khi người có thẩm quyền xác nhận tham số (`da_xac_nhan`): khối này chỉ dán được khi đã xử lý
    lời dặn; công thức chỉ gồm lời dặn thì giữ mãi."""
    ct = _CAU_DOI_CHIEU_MA_CHUOI.sub("", str(formula_used))
    if da_xac_nhan:
        ct = re.sub(r"\s*\[CẦN[^\]]*\]\.?", "", ct).strip() or ct
    ct = CMBT.cong_thuc_viet(ct)
    return f"Cỡ mẫu được tính theo {ct}" + ("" if ct.endswith((".", "]")) else ".")


_TEN_GIA_THUYET = {"superiority": "vượt trội (superiority)", "non_inferiority": "không kém hơn (non-inferiority)",
                   "equivalence": "tương đương (equivalence)"}
#: Mục nói về cỡ mẫu của từng chuẩn báo cáo gốc. PRISMA 2020 không có mục này.
_MUC_CO_MAU_CHUAN = (("CONSORT 2025", "mục 16a"), ("SPIRIT 2025", "mục 19"), ("STROBE", "mục 10"), ("STARD 2015", "mục 18"),
                     ("TRIPOD+AI", "mục 10"))


def _cau_chuan_bao_cao(design_code, chuan_chinh, chuan_bien_the=(), khong_co_mau=False):
    """Câu dẫn sang chuẩn báo cáo ở cuối PHẦN 4, None khi chuẩn chưa kiểm chứng. 24/12/2026: bản cũ in cho MỌI loại bài
    «theo mục cỡ mẫu của **PRISMA 2020** (vd CONSORT mục 16a …)» trong khi PRISMA 2020 không có mục cỡ mẫu, và không nhắc
    bản mở rộng của biến thể (CENT, CONSORT thí điểm, PRISMA-ScR …)."""
    if not chuan_chinh or "CẦN KIỂM CHỨNG" in chuan_chinh.upper():
        return None
    kem = f", kèm bản riêng của biến thể ({'; '.join(chuan_bien_the)})" if chuan_bien_the else ""
    if design_code == "sr_ma":
        return (f"> Báo cáo theo **{chuan_chinh}**{kem}. Chuẩn này không có mục cỡ mẫu: "
                + ("nêu lý do không tính cỡ mẫu ở phần Phương pháp." if khong_co_mau else
                   "nêu cỡ thông tin cần thiết cùng phương pháp tổng hợp (mục 13)."))
    muc = next((m for ten, m in _MUC_CO_MAU_CHUAN if chuan_chinh.startswith(ten)), None)
    return (f"> Trình bày cỡ mẫu theo mục cỡ mẫu của **{chuan_chinh}**" + (f" ({muc})" if muc else "") + kem
            + " khi đưa vào đề cương/bản thảo.")


def generate_artifact(study, topic, design_code, design_primary, alpha, power, effect_val, effect_type,
                      n_per_group, n_total, n_adjusted, dropout, formula_used, sens_rows, sens_mults,
                      p_event, run_date, sd=None, design_ambiguous=False, confirmed_n=None,
                      hypothesis_type="superiority", nguon_tham_so=None, nguon_hieu_qua=None,
                      outcome_direction=None, margin=None, precision=0.05, prevalence=None, n_benh=None,
                      n_khong_benh=None, population_n=None, icc=None, cluster_size=None, cluster_cv=None, nguon_mo_ta=None,
                      luc_phu=None, bien_the=None, ly_do_khong_co_mau=None, kich_ban_phu=None, xac_nhan=None,
                      chia=None, cau_co_mau=None, phia=None, phuong_phap_chot=None, p0=None, ghep_ca_the=None,
                      chuan_bien_the=(), ghi_chu_do_nhay=None):
    """Sinh A4 — Kế hoạch cỡ mẫu.

    VÁ 04/10/2026 (soát từng cổng, G3-08): cột «Nguồn» in theo XUẤT XỨ THẬT của từng tham số (CLI / study_meta / đặc
    tả G1 / trích từ G1-G0 / mặc định máy) — trước đây in cứng «Trích từ y văn G0» cho mọi giá trị, kể cả p=0,5 mặc
    định. Thiết kế một nhóm/mô tả không có câu lực thống kê và chữ «mỗi nhóm».

    24/12/2026 (đọc hồ sơ cỡ mẫu của 60 bài thử): `chia` = cách chia N do bộ tính khai (`co_mau_bien_the.cach_chia`; vắng
    ⇒ suy từ số), `cau_co_mau` = (động từ, đơn vị, tên phần mất) của sổ biến thể, `phia` = «one-sided» khi biến thể kiểm
    định một phía theo thiết kế, `phuong_phap_chot` = cơ sở của N chốt (`confirmed_n_method`) cho thiết kế không dùng công
    thức lực mẫu, `p0` và `ghep_ca_the` = tham số có nguồn riêng phải hiện ở PHẦN 1, `chuan_bien_the` = tên chuẩn báo cáo
    riêng của biến thể. Bản cũ in «960 người mỗi nhóm (N tổng = 960)», «cần tuyển 42420 người tham gia» cho GWAS
    đã công bố, và khung «p = 0,50, d = ±5%» của mã chuỗi ở bài mà N do bộ tính theo lực quyết định."""
    nguon_tham_so = nguon_tham_so or {}
    nguon_mo_ta = {k: v for k, v in (nguon_mo_ta or {}).items() if v}
    # 15/11/2026 (giả lập trọn vòng — đề tài định tính khai hypothesis_type «descriptive_precision»): thiết kế không dùng
    # công thức cỡ mẫu (N_NOT_APPLICABLE_DESIGNS) KHÔNG có khung độ chính xác/lực mẫu — trước đây khung độ chính xác vẫn
    # in «Với độ tin cậy 95% (α = 0.05) và sai số d = ±5%» vào khối dán đề cương ⇒ chính G3-AUTO-17 của hệ chặn đề tài.
    khong_dung_power = design_code in N_NOT_APPLICABLE_DESIGNS
    mo_ta_chinh_xac = (effect_type == "PREVALENCE" or hypothesis_type == "descriptive_precision") and not khong_dung_power
    phuong_phap_chot = str(phuong_phap_chot or "").strip().rstrip(".")
    if "[CẦN" in phuong_phap_chot.upper():
        phuong_phap_chot = ""
    mot_nhom = design_code in ONE_GROUP_DESIGNS
    # 04/12/2026 (kịch bản trọn vòng ITS): biến thể đếm ĐIỂM THỜI GIAN của chuỗi tổng hợp (don_vi «diem_thoi_gian») —
    # không có người bỏ cuộc khỏi một điểm nên N không bù bỏ cuộc (ap_co_mau_bien_the). Trước bản vá A4 vẫn in «Tỷ lệ bỏ
    # cuộc 20% [CẦN BÁC SĨ XÁC NHẬN]», «cỡ mẫu cuối = 40 người», «40 người mỗi nhóm» và đòi xác nhận tỷ lệ bỏ cuộc.
    _bt_ok = bool(bien_the and not bien_the.get("loi"))
    diem_tg = _bt_ok and bien_the.get("don_vi") == "diem_thoi_gian"
    # khung ước lượng một tỷ lệ (p, d, độ tin cậy) chỉ đúng khi N do CHÍNH công thức ấy ra, không phải bộ tính biến thể
    khung_ty_le = mo_ta_chinh_xac and not _bt_ok
    if chia is None:
        chia = CMBT.cach_chia(bien_the, None, mot_nhom or bool(n_total) and n_per_group == n_total)
    dong_tu, don_vi_day_du, ten_mat = cau_co_mau or ("tuyển", "người tham gia", None)
    if diem_tg:
        don_vi_day_du = "điểm thời gian"
    elif _bt_ok and bien_the.get("don_vi") == "khu_vuc":  # nghiên cứu sinh thái 17/12
        don_vi_day_du = "khu vực"
    don_vi_n = "người" if don_vi_day_du == "người tham gia" else don_vi_day_du
    ten_mat = _ten_mat(design_code, _bt_ok, ten_mat)

    def _nguon(ten, mac_dinh="[CẦN XÁC NHẬN — mặc định máy]"):
        goc = nguon_tham_so.get(ten)
        if not goc or str(goc).startswith("mặc định"):
            return f"{goc} — [CẦN XÁC NHẬN]" if goc else mac_dinh
        return {"CLI": "do bác sĩ/thống kê viên cấp (dòng lệnh)", "study_meta": "ghim trong study_meta"}.get(goc, goc)

    def _nguon_rieng(ten, khi_thieu="[CẦN XÁC NHẬN — từ y văn/pilot]"):
        """24/12/2026: SD, p0, φ, ICC, tỷ lệ biến cố nền có `<tên>_source` riêng ở gate_params.G3 (G3-AUTO-08 đòi) mà bản
        cũ in cứng «[CẦN XÁC NHẬN]» cả khi nguồn đã ghi và thống kê viên đã chốt."""
        return str(nguon_mo_ta.get(f"{ten}_source") or "").replace("|", "/").strip() or khi_thieu
    study_safe = study.replace(" ", "-")
    # THÊM 2026-07-24 (vòng lặp kiểm tra-hoàn thiện vòng 15): non_inferiority
    # dùng z MỘT PHÍA (xem n_two_proportion_ni()) — nhãn "two-sided" cứng cho
    # MỌI thiết kế trước đây sẽ sai/gây nhầm lẫn cho hypothesis_type khác
    # superiority.
    # 24/12/2026: chữ Việt, và biến thể kiểm định một phía theo thiết kế (Simon) dùng nhãn của sổ như SAP §12
    _phia = {"one-sided": "một phía", "two-sided": "hai phía"}[
        phia if phia in ("one-sided", "two-sided") else
        "one-sided" if hypothesis_type == "non_inferiority" else "two-sided"]
    if ly_do_khong_co_mau:
        # 11/12/2026 (YC-06 — trọn vòng tổng quan phạm vi): biến thể không gộp hiệu ứng ⇒ KHÔNG có cỡ mẫu (lý do của sổ
        # biến thể). Bản cũ in khung RIS/TSA, «Effect size [CẦN BÁC SĨ ẤN ĐỊNH]», «cỡ mẫu = [CẦN EFFECT SIZE]» và hai ô
        # xin effect size/bỏ cuộc — xin thứ không tồn tại, và khối PHẦN 4 dán vào đề cương nộp mang ô trống.
        _hang_gia_thuyet = "| Khung cỡ mẫu | Không tính cỡ mẫu (biến thể không gộp hiệu ứng) | Sổ biến thể thiết kế |"
        _hang_alpha = "| Kiểm định giả thuyết | Không áp dụng cho thiết kế này | Theo thiết kế |"
        _hang_luc = []
    elif khong_dung_power:
        _hang_gia_thuyet = ("| Khung cỡ mẫu | " + KHUNG_CO_MAU_THAY_THE.get(design_code, "khung thay thế") +
                            " | Theo thiết kế |")
        _hang_alpha = "| Kiểm định giả thuyết | Không áp dụng cho thiết kế này | Theo thiết kế |"
        _hang_luc = []
    elif khung_ty_le:
        _hang_gia_thuyet = ("| Khung cỡ mẫu | Ước lượng theo ĐỘ CHÍNH XÁC (không kiểm định giả thuyết) | "
                            f"{_nguon('hypothesis_type')} |")
        _hang_alpha = f"| Độ tin cậy | {CMBT.phan_tram(1 - alpha)} (α = {_v(alpha)}, hai phía) | Quy ước |"
        _hang_luc = []
    elif _bt_ok and not CMBT.theo_luc(bien_the.get("ma")):
        _hang_gia_thuyet = "| Khung cỡ mẫu | Bộ tính của biến thể thiết kế, không theo lực kiểm định | Khối biến thể ở G1 |"
        _hang_alpha = "| Kiểm định giả thuyết | Không áp dụng cho cỡ mẫu của thiết kế này | Theo thiết kế |"
        _hang_luc = []
    else:
        _hang_gia_thuyet = (
            "| Khung cỡ mẫu | Bộ tính của biến thể thiết kế, theo lực kiểm định | Khối biến thể ở G1 |" if mo_ta_chinh_xac
            else f"| Loại giả thuyết | {_TEN_GIA_THUYET.get(hypothesis_type, hypothesis_type)} | "
                 f"{_nguon('hypothesis_type')} |")
        _hang_alpha = f"| Mức ý nghĩa (α) | {_v(alpha)} ({_phia}) | Quy ước |"
        _hang_luc = [f"| Lực thống kê (1−β) | {CMBT.phan_tram(power)} | Quy ước |"]
    # 23/12/2026: chữ «chờ bác sĩ xác nhận» từng in cứng cả khi chủ nhiệm đã chốt G3 (BTM 28/10) ⇒ tài liệu nói ngược hồ
    # sơ. Nay thuật lại đúng lần xác nhận đã ghi; hiệu lực vẫn do cổng chấm.
    trang_thai = (f"BẢN MÁY TÍNH (DRAFT) — {xac_nhan['vai']} đã xác nhận tham số ngày {xac_nhan['ngay']} "
                  "(gate_params.G3); còn hiệu lực hay không do cổng G3 chấm" if xac_nhan
                  else "DRAFT — CHỜ BÁC SĨ XÁC NHẬN")
    nguon_bo_cuoc = ((xac_nhan["dropout_source"].replace("|", "/") or f"{xac_nhan['vai']} xác nhận {xac_nhan['ngay']}")
                     if xac_nhan else "[CẦN BÁC SĨ XÁC NHẬN]")
    lines = [
        "# A4 — KẾ HOẠCH CỠ MẪU (DRAFT)",
        f"**Đề tài:** {TDT.ten_chinh_thuc(BASE / 'exports' / study, topic)}  ",
        f"**Mã:** {study_safe} | **Ngày sinh:** {run_date} | **Trạng thái:** {trang_thai}",
        "",
        "---",
        "",
        "## PHẦN 1 — THÔNG SỐ ĐẦU VÀO",
        "",
        "| Thông số | Giá trị | Nguồn |",
        "|---|---|---|",
        _hang_gia_thuyet,
        _hang_alpha,
        *_hang_luc,
        ("| Tỷ lệ bỏ cuộc dự kiến | không áp dụng | không có người tham gia — đơn vị là nguồn bằng chứng |"
         if ly_do_khong_co_mau else
         "| Tỷ lệ bỏ cuộc dự kiến | không áp dụng | đơn vị là điểm thời gian của chuỗi tổng hợp — không bù bỏ cuộc |"
         if diem_tg else
         f"| Tỷ lệ {ten_mat} dự kiến | {CMBT.phan_tram(dropout)} | {nguon_bo_cuoc} |"),
    ]
    if effect_val:
        if effect_type == "PREVALENCE" and _bt_ok:
            pass  # tham số thật nằm ở câu công thức của bộ tính; p và d của mã chuỗi chỉ để đối chiếu, không ra N
        elif effect_type == "PREVALENCE":
            _ng = ("mặc định quy ước p=0,5 (thận trọng nhất) — [CẦN XÁC NHẬN]"
                   if str(nguon_hieu_qua or "").startswith("mặc định") else
                   (_nguon("prevalence") + (f"; nguồn: {nguon_mo_ta['prevalence_source']}"
                                            if nguon_mo_ta.get("prevalence_source") else "")))
            lines += [
                f"| Tỷ lệ ước lượng p | {_v(effect_val, 2)} | {_ng} |",
                f"| Sai số tuyệt đối cho phép d | ±{CMBT.phan_tram(precision)} | {_nguon('precision')} |",
            ]
        else:
            if str(nguon_hieu_qua or "").startswith("trích từ"):
                _ng = f"{nguon_hieu_qua} — [CẦN đọc toàn văn xác nhận]"
            else:
                _ng = _nguon("effect_size", "[CẦN NGUỒN]")
            if nguon_mo_ta.get("effect_source"):
                _ng += f"; nguồn: {nguon_mo_ta['effect_source']}"
            _ten_hq = "Tỷ lệ kết cục nhóm thử nghiệm (p_test)" if effect_type == "NI_PROPORTION" else "Effect size ước lượng"
            lines += [
                f"| {_ten_hq} | {'' if effect_type == 'NI_PROPORTION' else f'{effect_type} = '}{_v(effect_val, 2)} | {_ng} |",
            ]
        if hypothesis_type in ("non_inferiority", "equivalence"):
            lines += [
                f"| Biên Δ | {_v(margin)} | {_nguon('margin', '[CẦN NGUỒN]')}"
                + (f"; nguồn: {nguon_mo_ta['margin_source']}" if nguon_mo_ta.get("margin_source") else "") + " |",
                f"| Chiều kết cục | {_TEN_CHIEU.get(outcome_direction, '[CẦN — higher_better/lower_better]')} | "
                f"{_nguon('outcome_direction', '[CẦN KHAI]')} |",
            ]
        if design_code == "diagnostic" and prevalence is not None:
            lines.append(f"| Tỷ lệ hiện mắc trong quần thể tuyển | {_v(prevalence, 2)} | "
                         f"{_nguon('prevalence', '[CẦN NGUỒN]')} |")
        if design_code in ("cohort", "rct") and effect_type == "HR":
            lines.append(f"| Tỷ lệ biến cố nền | {CMBT.phan_tram(p_event)} | {_nguon_rieng('p_event')} |")
        if p0 is not None and not _bt_ok and design_code in ("cohort", "rct", "case_control") and (
                effect_type in ("OR", "RR", "ARR%", "NI_PROPORTION") or design_code == "case_control"):
            _cho = ("cửa sổ đối chứng" if (ghep_ca_the or {}).get("tu_doi_chung") else
                    "nhóm không phơi nhiễm" if design_code == "cohort" else "nhóm chứng")
            lines.append(f"| Tỷ lệ {'phơi nhiễm' if design_code == 'case_control' else 'kết cục'} ở {_cho} (p0) | {_v(p0, 2)} | "
                         f"{_nguon_rieng('p0')} |")
        if not _bt_ok and ghep_ca_the is None and (_tl := CMBT.tham_so_chia(chia, design_code)):
            lines.append(f"| {_tl[0]} | {_tl[1]} | " + (_nguon("so_chung_moi_ca") if design_code == "case_control" else
                                                       _nguon_rieng("ty_le_nhom", "[CẦN — nguồn hoặc lý do của tỷ lệ "
                                                                                  "này]")) + " |")
        if (ghep_ca_the or {}).get("phi") is not None:
            lines.append(f"| Tương quan phơi nhiễm trong bộ ghép (φ) | {_v(ghep_ca_the['phi'], 2)} | {_nguon_rieng('phi')} |")
        if icc is not None and cluster_size:
            lines.append(f"| Tương quan nội cụm (ICC) | {_v(icc, 3)} | {_nguon_rieng('icc')} |")
        if design_code in ("cohort", "rct") and effect_type == "MD":
            if sd is not None and sd > 0 and diem_tg:
                lines.append(f"| Độ lệch chuẩn sai số đổi mới của chuỗi (σ) | {_v(sd, 2)} | "
                             f"{_nguon_rieng('sd', '[CẦN XÁC NHẬN — chuỗi lịch sử/y văn]')} |")
            elif sd is not None and sd > 0:
                lines.append(f"| Độ lệch chuẩn (SD) kết cục | {_v(sd, 2)} | {_nguon_rieng('sd')} |")
            else:
                lines.append("| Độ lệch chuẩn (SD) kết cục | **[CẦN BÁC SĨ ẤN ĐỊNH]** | Không thể tự trích từ abstract |")
    elif ly_do_khong_co_mau:
        lines.append("| Effect size | không áp dụng | không ước lượng hiệu ứng — lập bản đồ mô tả |")
    elif khong_dung_power:
        # 24/12/2026: bản cũ xin «Effect size [CẦN BÁC SĨ ẤN ĐỊNH]», gợi ý MCID cho cả định tính, dự báo, tổng quan
        lines.append("| Effect size | không áp dụng | N theo khung cỡ mẫu ở trên, tham số nêu ở câu Công thức |")
    else:
        lines += [
            "| Effect size | **[CẦN BÁC SĨ ẤN ĐỊNH]** | Không tìm được từ G0 |",
            "| Gợi ý: dùng MCID của kết cục chính | — | [CẦN PMID/DOI hỗ trợ] |",
        ]
    lines += [
        "",
        f"> **Thiết kế:** {design_primary}  ",
        f"> **Công thức:** {formula_used}",
        "",
        "---",
        "",
        "## PHẦN 2 — KẾT QUẢ TÍNH TOÁN",
        "",
    ]
    if effect_val and n_total and diem_tg:
        lines += [
            "| Chỉ số | Kết quả |",
            "|---|---|",
            f"| Số điểm trước can thiệp | **{bien_the.get('n_truoc')}** |",
            f"| Số điểm sau can thiệp | **{bien_the.get('n_sau')}** |",
            f"| Tổng số điểm thời gian (không bù bỏ cuộc) | **{n_total}** |",
            "",
            f"**KẾT LUẬN:** Chuỗi cần tối thiểu **{n_total} điểm thời gian** ({bien_the.get('n_truoc')} trước + "
            f"{bien_the.get('n_sau')} sau can thiệp) — đơn vị là điểm của chuỗi tổng hợp, không phải người; không bù "
            "bỏ cuộc.",
        ]
    elif effect_val and n_total:
        # hàng chia nhóm và N tổng đứng TRƯỚC dự phòng; câu kết luận chia lại N ĐÃ cộng dự phòng
        lines += [
            "| Chỉ số | Kết quả |",
            "|---|---|",
            *([f"| Số ca bệnh | **{n_benh}** |", f"| Số ca không bệnh | **{n_khong_benh}** |"]
              if n_benh is not None else []),
            *(f"| {nhan} | **{QDSK.viet_so(so)}** |" for nhan, so in CMBT.hang_bang_chia(chia, n_total, design_code)),
            f"| N tổng (chưa cộng dự phòng {ten_mat}) | **{QDSK.viet_so(n_total)}** |",
            (f"| N sau khi cộng {CMBT.phan_tram(dropout)} dự phòng {ten_mat} | **{QDSK.viet_so(n_adjusted)}** |" if dropout
             else f"| N cuối cùng (không cộng dự phòng) | **{QDSK.viet_so(n_adjusted)}** |"),
            "",
            f"**KẾT LUẬN:** Nghiên cứu cần {dong_tu} **{QDSK.viet_so(n_adjusted)} {don_vi_day_du}**"
            f"{_chia_nhom_sau_du_phong(design_code, chia, n_adjusted, dropout, ten_mat)}.",
        ]
        if (design_code == "cohort" and effect_type in ("HR", "OR", "RR", "MD", "ARR%") and not bien_the
                and hypothesis_type not in ("non_inferiority", "equivalence") and CMBT.ty_le_nhom_dau(chia) is None):
            lines += dong_nhom_lech(effect_val, alpha, power, p_event, effect_type, p0, sd, population_n=population_n,
                                    icc=icc, cluster_size=cluster_size, cluster_cv=cluster_cv)
        if design_ambiguous and not mot_nhom:
            lines += [
                "",
                f"> ⚠️ **[CẦN BÁC SĨ XÁC NHẬN THIẾT KẾ TRƯỚC KHI DÙNG N NÀY]** — G1 gán thiết kế "
                f"`{design_code}` làm PLACEHOLDER TẠM (lĩnh vực đã bão hòa cả RCT lẫn SR/MA, bác sĩ "
                "CHƯA xác nhận khoảng trống thật — xem G1 A2 §khoảng trống). N ở trên tính đúng công "
                f"thức cho thiết kế `{design_code}` NHƯNG có thể phải tính LẠI nếu bác sĩ chọn thiết kế "
                "khác (SR/MA cập nhật không cần cỡ mẫu kiểu này, hoặc RCT nhắm phân nhóm cụ thể).",
            ]
    elif design_code in N_NOT_APPLICABLE_DESIGNS:
        # SỬA 2026-07-19 (audit vòng 3, D1 — NGHIÊM TRỌNG): trước bản vá này,
        # nhánh `else` phía dưới ("⚠ Chưa tính được — cần effect size") hiện
        # SAI cho sr_ma/prediction/qualitative — 3 thiết kế này effect_val
        # LUÔN None (không áp dụng), N=0 là CÓ CHỦ ĐÍCH với phương pháp thay
        # thế đã giải thích ở PHẦN 1 (formula_used), không phải "thiếu".
        lines += [
            f"**ℹ️ N=0 CÓ CHỦ ĐÍCH** — thiết kế `{design_code}` không dùng công thức "
            "cỡ mẫu power/effect size truyền thống. Xem PHẦN 1 (mục Công thức) để "
            "biết phương pháp đúng cho thiết kế này.",
            "",
            "| Chỉ số | Kết quả |",
            "|---|---|",
            "| N mỗi nhóm | **[N/A — xem Công thức]** |",
            "| N tổng | **[N/A — xem Công thức]** |",
            "| N điều chỉnh | **[N/A — xem Công thức]** |",
        ]
    else:
        lines += [
            ("**⚠ Chưa tính được** — " + (formula_used if formula_used.startswith(("[LỖI", "[CẦN"))
                                         else "bác sĩ cần cung cấp effect size.")),
            "",
            "| Chỉ số | Kết quả |",
            "|---|---|",
            "| N mỗi nhóm | **[CẦN EFFECT SIZE]** |",
            "| N tổng | **[CẦN EFFECT SIZE]** |",
            "| N điều chỉnh | **[CẦN EFFECT SIZE]** |",
        ]
    if confirmed_n is not None:
        lines += [
            "",
            "## PHẦN 2b — CỠ MẪU THỰC TẾ ĐÃ CHỐT (bác sĩ/chủ nhiệm quyết định)",
            "",
            f"**N thực tế đã chốt:** **{QDSK.viet_so(confirmed_n)}** "
            f"{'người, cộng dồn qua các nghiên cứu' if design_code == 'sr_ma' else don_vi_day_du} — "
            "quyết định của "
            "bác sĩ/chủ nhiệm đề tài (vd theo khả năng thu thập/thời gian/hành chính), "
            "KHÔNG thay thế công thức tính N tối thiểu ở PHẦN 2, chỉ ghi SONG SONG để "
            "đối chiếu.",
            "",
        ]
        if n_adjusted > 0:
            if confirmed_n >= n_adjusted:
                sai_so = ""
                if khung_ty_le and effect_val and precision:
                    # 24/12/2026: câu cũ viết cứng «chặt hơn … ±5%» dù đề tài đặt d khác, và tính trên N danh nghĩa,
                    # không trừ phần không trả lời, không chia hiệu ứng thiết kế cụm
                    n_pt = math.floor(confirmed_n * (1 - (dropout or 0)) + 1e-9)
                    moe = _sai_so_bien(n_pt, effect_val, alpha, he_so_thiet_ke(icc, cluster_size, cluster_cv)
                                       if icc is not None and cluster_size else None, population_n)
                    sai_so = (
                        f" Với {QDSK.viet_so(n_pt)} người phân tích được"
                        + (f" (đã trừ {CMBT.phan_tram(dropout)} {ten_mat})" if dropout else "")
                        + f" và p = {_v(effect_val, 2)}, sai số biên (margin of error) của khoảng tin cậy "
                        f"{CMBT.phan_tram(1 - alpha)} khoảng ±{_v(moe * 100, 1)} điểm phần trăm, "
                        + ("không rộng hơn" if moe <= precision + 5e-4 else "RỘNG HƠN")
                        + f" mức ±{_v(precision * 100)} điểm phần trăm đã đặt.")
                _du = ("đủ hoặc dư độ chính xác so với yêu cầu tối thiểu" if khung_ty_le else
                       "đủ hoặc dư lực thống kê so với yêu cầu tối thiểu"
                       if not _bt_ok or CMBT.theo_luc(bien_the.get("ma")) else "đạt yêu cầu tối thiểu của bộ tính")
                lines.append(
                    f"✅ **ĐẠT** — N chốt ({QDSK.viet_so(confirmed_n)}) ≥ N tối thiểu tính theo thống kê "
                    f"({QDSK.viet_so(n_adjusted)}), {_du}.{sai_so}"
                )
            else:
                lines.append(
                    f"🔴 **CẢNH BÁO** — N chốt ({confirmed_n}) THẤP HƠN N tối thiểu tính theo "
                    f"thống kê ({n_adjusted}) — nguy cơ THIẾU LỰC THỐNG KÊ (underpowered). Bác "
                    "sĩ/thống kê viên cần xác nhận đây là quyết định có chủ đích (vd nghiên cứu "
                    "thăm dò/pilot) và ghi rõ giới hạn này trong đề cương, hoặc tăng N/điều "
                    "chỉnh effect size kỳ vọng."
                )
        elif khong_dung_power:
            lines.append(
                f"Thiết kế này không có N tối thiểu theo công thức lực mẫu; N chốt dựa trên: {phuong_phap_chot}."
                if phuong_phap_chot else
                "[CẦN BỔ SUNG] — ghi cơ sở của N chốt vào gate_params.G3.confirmed_n_method, theo khung: "
                f"{KHUNG_CO_MAU_THAY_THE.get(design_code, 'khung thay thế')}.")
        else:
            lines.append(
                "[CẦN BỔ SUNG] — chưa có N tối thiểu tính theo thống kê để đối chiếu (thiếu "
                "effect size ở PHẦN 1); N chốt ở trên vẫn được ghi nhận nhưng KHÔNG có cơ sở "
                "so sánh."
            )
    lines += _phan_luc_muc_tieu_phu(luc_phu)
    lines += [
        "",
        "---",
        "",
        "## PHẦN 3 — PHÂN TÍCH ĐỘ NHẠY (Sensitivity Analysis)",
        "",
    ]
    if ly_do_khong_co_mau:
        lines += ["Không áp dụng: thiết kế này không tính cỡ mẫu.", ""]
    elif khong_dung_power:
        lines += [f"Không áp dụng bảng lực mẫu × hiệu ứng — khung cỡ mẫu của thiết kế: "
                  f"{KHUNG_CO_MAU_THAY_THE.get(design_code, 'khung thay thế')}.", ""]
    # SỬA 2026-07-31: bảng "Power × Effect size" vô nghĩa với thiết kế MÔ TẢ —
    # cỡ mẫu theo độ chính xác không phụ thuộc power (ba dòng power cho cùng một
    # số), và nhãn "ES" sai ngữ nghĩa vì tham số là tỷ lệ p chứ không phải effect
    # size. Bảng đúng cho thiết kế này là p × d, giống bảng mà đề cương mô tả nào
    # cũng phải có. Tiêu đề cũ còn tự khai "điều chỉnh N% dropout" trong khi các ô
    # là N TRƯỚC dropout (chính G3-AUTO-09 bắt được mâu thuẫn này).
    # 06/12/2026 (trọn vòng đồng thuận M5): N theo BỘ TÍNH biến thể thì bảng độ nhạy là bảng của bộ tính (ô cơ sở = N
    # chính) — kể cả khi mã chuỗi là cắt ngang ước lượng tỷ lệ. Bản cũ xét effect_type trước ⇒ in bảng p × d (ô cơ sở
    # 385) trong khi N chính theo Lu 2016 ⇒ G3-AUTO-09 REVIEW.
    if khong_dung_power:
        pass
    elif effect_type == "PREVALENCE" and not _bt_ok:
        _d_list = [round(precision / 2, 4), precision, round(precision * 2, 4)]
        _p_list = sorted({0.10, 0.30, 0.50, round(float(effect_val), 4)})
        # VÁ 09/10/2026: mỗi ô đi CÙNG đường tính với N chính (n_prevalence → FPC → hiệu ứng thiết kế cụm), nên PHẢI
        # truyền đủ population_n, icc, cluster_size. Bản cũ chỉ truyền population_n ⇒ đề tài cụm (C1a: ICC 0,02, m=20)
        # in ô cơ sở 385 trong khi N chính là 532 (G3-AUTO-09 REVIEW). DE do chính ap_fpc_cum trả (None nếu không có cụm).
        _ket_qua = {(_p, _d): ap_fpc_cum(n_prevalence(_p, _d, alpha), design_code, population_n, icc, cluster_size,
                                              cluster_cv)
                    for _p in _p_list for _d in _d_list}
        _de_cum = next(iter(_ket_qua.values()))[3]
        lines += [
            f"Bảng: tỷ lệ ước lượng p × sai số cho phép d → N tối thiểu "
            f"(TRƯỚC khi bù {CMBT.phan_tram(dropout)} {ten_mat}"
            + (f"; đã hiệu chỉnh quần thể hữu hạn N={population_n}" if population_n else "")
            # 26/10/2026: có CV cỡ cụm thì DE cụm KHÔNG đều (Rutterford 2015, PT (17)) — nhãn cũ luôn in công thức cụm đều.
            + (f"; đã nhân hiệu ứng thiết kế cụm DE = {_de_cum:.2f} ("
               + (f"= 1+((CV²+1)×m−1)×ICC, CV = {cluster_cv}, " if cluster_cv is not None else "= 1+(m−1)×ICC, ")
               + f"m = {cluster_size}, ICC = {icc})" if _de_cum is not None else "") + ")",
            "",
            "| p ước lượng | " + " | ".join(f"d = ±{d * 100:g}%" for d in _d_list) + " |",
            "|---|" + "---|" * len(_d_list),
        ]
        for _p in _p_list:
            _cells = " | ".join(str(_ket_qua[(_p, _d)][0]) for _d in _d_list)
            _mark = " (cơ sở)" if abs(_p - float(effect_val)) < 1e-9 else ""
            lines.append(f"| {_p:.2f}{_mark} | {_cells} |")
        lines += [
            "",
            "> *p = 0,50 cho N lớn nhất vì phương sai p(1−p) đạt cực đại tại đó; đây là lựa chọn "
            "thận trọng khi chưa biết tỷ lệ thật. Thu hẹp d làm N tăng nhanh theo bình phương.*",
            "",
        ]
    else:
        _tham = "Δ" if hypothesis_type in ("non_inferiority", "equivalence") else (
            "(AUC − 0,5)" if effect_type == "AUC" else f"log {effect_type}" if effect_type in TY_SO_HIEU_UNG
            else "ES")
        if _bt_ok and bien_the.get("ma") in _THAM_BANG_BIEN_THE:
            _tham = _THAM_BANG_BIEN_THE[bien_the["ma"]]
        lines += [
            (f"Bảng: Power × {_tham} → tổng số điểm thời gian (không bù bỏ cuộc" if diem_tg else
             f"Bảng: Power × {_tham} → N tổng (TRƯỚC khi bù {CMBT.phan_tram(dropout)} {ten_mat}")
            + (f"; theo bộ tính biến thể «{bien_the['ma']}» như N chính" if bien_the and not bien_the.get("loi")
               else "; đã áp FPC/hệ số thiết kế cụm như N chính" if (population_n or icc is not None) else "") + ")",
            "",
            f"| Power | {_tham} × {sens_mults[0]} ({round(sens_mults[0] * 100)}%) | {_tham} × {sens_mults[1]} (cơ sở) | "
            f"{_tham} × {sens_mults[2]} ({round(sens_mults[2] * 100)}%) |",
            "|---|---|---|---|",
        ]
        for pwr, row in sens_rows:
            r = [str(v) if v != "N/A" else "N/A" for v in row]
            lines.append(f"| {round(pwr * 100)}% | {r[0]} | {r[1]} | {r[2]} |")
        lines += [
            "",
            *([f"> *{ghi_chu_do_nhay}*", ""] if ghi_chu_do_nhay else []),
            "> *Lưu ý: Nếu bác sĩ điều chỉnh effect size, cỡ mẫu thay đổi theo bảng trên.*",
            "",
        ]
    lines += _phan_kich_ban_muc_tieu_phu(kich_ban_phu)
    lines += [
        "",
        "---",
        "",
        "## PHẦN 4 — KHỐI CỠ MẪU (dán vào đề cương)",
        "",
        "```",
        (f"{ly_do_khong_co_mau.rstrip('.')}." if str(ly_do_khong_co_mau).startswith("Không tính cỡ mẫu") else
         f"Không tính cỡ mẫu: {ly_do_khong_co_mau}") if ly_do_khong_co_mau else
        f"Cơ sở cỡ mẫu: {phuong_phap_chot}." if khong_dung_power and phuong_phap_chot else
        _cau_cong_thuc(formula_used, bool(xac_nhan)),
    ]
    # SỬA 2026-07-29 (phát hiện qua kiểm định độc lập, HIGH): dòng "α = ...,
    # lực thống kê ..." trước đây in VÔ ĐIỀU KIỆN cho MỌI thiết kế, kể cả
    # sr_ma/prediction/qualitative — 3 thiết kế KHÔNG dùng kiểm định power theo
    # doctrine (xem N_NOT_APPLICABLE_DESIGNS). Hệ quả: khối PHẦN 4 của một đề
    # tài ĐỊNH TÍNH luôn chứa chữ "α ="/"lực thống kê", nên
    # g3_quality_gate.py::G3-AUTO-17 (kiểm "khối cỡ mẫu định tính không được
    # chứa ngôn ngữ power") KHÔNG BAO GIỜ đạt được — khóa cứng mọi đề tài định
    # tính ở DRAFT_NEEDS_HUMAN_PARAMETERS vĩnh viễn. Chỉ in câu alpha/power khi
    # thiết kế thật sự dùng công thức power.
    if khung_ty_le:
        lines.append(f"Với độ tin cậy {CMBT.phan_tram(1 - alpha)} (α = {_v(alpha)}) và sai số tuyệt đối cho phép "
                     f"d = ±{CMBT.phan_tram(precision)},")
    elif not khong_dung_power and (not _bt_ok or CMBT.theo_luc(bien_the.get("ma"))):
        lines.append(f"Với mức ý nghĩa {_phia} α = {_v(alpha)}, lực thống kê 1−β = {CMBT.phan_tram(power)},")
    if effect_val and n_total:
        # SỬA: dòng "{effect_type} = {effect_val} (lấy từ y văn [CẦN PMID/DOI])"
        # đúng cho cohort/case_control/RCT (effect_val THẬT LÀ effect size
        # trích từ 1 bài báo cụ thể) nhưng SAI ngữ cảnh cho cross_sectional
        # (effect_val ở đó là TỶ LỆ HIỆN MẮC GIẢ ĐỊNH p cho công thức Wilson,
        # không phải effect size từ 1 bài báo — ghi "lấy từ y văn [CẦN PMID]"
        # khiến bác sĩ tưởng cần trích dẫn nguồn cho con số quy ước thống kê).
        _ng_hq = nguon_mo_ta.get("effect_source")
        if design_code == "cross_sectional" and effect_type == "PLS_PATH":
            lines.append(f"với hệ số đường dẫn nhỏ nhất cần phát hiện |β_min| = {QDSK.viet_so(abs(effect_val), 2)} (nguồn: "
                         f"{_ng_hq or '[CẦN NGUỒN — PMID/DOI/nghiên cứu thử]'}), theo phương "
                         "pháp căn bậc hai nghịch đảo (Kock & Hadaya 2018, doi:10.1111/isj.12131),")
        elif khung_ty_le:
            # 15/12/2026: RCT/thuần tập theo độ chính xác (thí điểm/khả thi) dùng cùng khối — tỷ lệ ước lượng không phải
            # «effect size lấy từ y văn»; nhóm phân bổ nêu số mỗi nhóm, người rời nghiên cứu là «bỏ cuộc»
            _ng_p = (nguon_mo_ta.get("prevalence_source") or
                     ("quy ước thận trọng khi chưa có ước tính" if str(nguon_hieu_qua or "").startswith("mặc định")
                      else "[CẦN NGUỒN — khảo sát tương tự/y văn]"))
            lines.append(f"với tỷ lệ ước lượng p = {_v(effect_val, 2)} ({_ng_p}),")
        elif design_code == "diagnostic":
            lines.append(f"với AUC giả định = {_v(effect_val, 2)} (nguồn: "
                         f"{_ng_hq or '[CẦN — nghiên cứu chẩn đoán tương tự, PMID/DOI]'}) "
                         f"và tỷ lệ hiện mắc p = {_v(prevalence, 2)},")
        elif effect_type == "NI_PROPORTION":
            lines.append(f"và tỷ lệ kết cục kỳ vọng ở nhóm thử nghiệm = {_v(effect_val, 2)} (nguồn: "
                         f"{_ng_hq or '[CẦN PMID/DOI/MCID]'}),")
        elif effect_type != "PREVALENCE":  # PREVALENCE còn tới đây là N của bộ tính biến thể: tham số ở câu công thức
            lines.append(f"và {effect_type} = {_v(effect_val, 2)} (nguồn: {_ng_hq or '[CẦN PMID/DOI/MCID]'}),")
        if diem_tg:
            lines.append(f"cần tối thiểu {n_total} điểm thời gian ({bien_the.get('n_truoc')} trước + "
                         f"{bien_the.get('n_sau')} sau can thiệp).")
            lines.append("Đơn vị là điểm của chuỗi tổng hợp, không phải người — không bù bỏ cuộc.")
        else:
            lines.append(f"cần {n_benh} người bệnh và {n_khong_benh} người không bệnh (N = {n_total})."
                         if n_benh is not None else CMBT.cau_can(chia, n_total, design_code, don_vi_n))
            _ve = CMBT.cau_chia(chia, n_adjusted, design_code)
            lines.append((f"Tính thêm {CMBT.phan_tram(dropout)} {ten_mat} dự kiến, cỡ mẫu cuối" if dropout else
                          "Không cộng dự phòng, cỡ mẫu cuối")
                         + f" = {QDSK.viet_so(n_adjusted)} {don_vi_n}" + (f" ({_ve})" if _ve else "") + ".")
        for i, dong in enumerate(lines):  # câu đứng sau dấu chấm mở đầu bằng chữ hoa
            if i and dong[:4] in ("cần ", "với ", "và ") and lines[i - 1].endswith((".", "]")):
                lines[i] = dong[:1].upper() + dong[1:]
    elif khong_dung_power and not ly_do_khong_co_mau:
        if confirmed_n is None:
            lines.append("Cỡ mẫu = [CẦN — thống kê viên/chủ nhiệm tính theo khung trên rồi chốt N].")
    elif not ly_do_khong_co_mau:
        lines.append("cỡ mẫu = [CẦN EFFECT SIZE từ bác sĩ].")
    if confirmed_n is not None:
        lines.append(
            f"N thực tế đã được bác sĩ/chủ nhiệm chốt = {QDSK.viet_so(confirmed_n)} {don_vi_n}"
            + (", cộng dồn qua các nghiên cứu" if design_code == "sr_ma" else "")
            + ("" if n_adjusted <= 0 else " (không nhỏ hơn N tối thiểu tính toán)" if confirmed_n >= n_adjusted else
               f" (THẤP HƠN N tối thiểu tính toán {QDSK.viet_so(n_adjusted)})") + ".")
    if dong_luc_muc_tieu_phu(luc_phu):
        lines.append(f"Lực cho {dong_luc_muc_tieu_phu(luc_phu)}.")
    lines += [
        "```",
        "",
    ]
    # SỬA 2026-07-29 (phát hiện qua kiểm định độc lập, CRITICAL): PHẦN 4 trước
    # đây KHÔNG BAO GIỜ nhắc tên chuẩn báo cáo, dù doctrine co-mau-nghien-cuu.md
    # khẳng định lặp lại rằng công cụ "xuất khối cỡ mẫu CONSORT 2025/STROBE" —
    # và g3_quality_gate.py::G3-AUTO-10 kiểm ĐÚNG chuỗi chuẩn báo cáo này trong
    # artifact. Hai điều đó cộng lại nghĩa là G3-AUTO-10 KHÔNG THỂ PASS qua bất
    # kỳ lần chạy pipeline thật nào (xác nhận bằng cách chạy thật run_g3_auto.py
    # trên một ca RCT: artifact không có chữ "CONSORT" ở đâu cả) — PASS_G3_
    # CONFIRMED vĩnh viễn không đạt được. Lấy nguồn chuẩn TRỰC TIẾP từ
    # skill_standards (cùng bảng mà g3_quality_gate.py dùng để chấm) để hai bên
    # luôn khớp nhau bằng cấu trúc, không phải bằng cách đoán đúng chuỗi.
    _reporting = S.reporting_standards_for(design_code)
    _reporting_primary = str(_reporting.get("primary") or "")
    _cau_chuan = _cau_chuan_bao_cao(design_code, _reporting_primary, chuan_bien_the, bool(ly_do_khong_co_mau))
    if _cau_chuan:
        lines += [_cau_chuan, ""]
    # 25/10/2026: tiêu chí theo ĐÚNG thiết kế. Khuôn chung cũ in «effect size» và «biến cố nền (sống còn)» cho cả đề
    # tài mô tả theo độ chính xác (C1a cắt ngang) ⇒ study_readiness đếm việc không bao giờ làm được.
    tieu_chi_g3 = (["- [ ] Bác sĩ xác nhận tỷ lệ dự kiến p và sai số cho phép d (nguồn: PMID/DOI hoặc pilot) "
                    "[CẦN BÁC SĨ]"] if khung_ty_le else
                   ["- [ ] Bác sĩ xác nhận tham số của bộ tính cỡ mẫu theo biến thể (nguồn: PMID/DOI hoặc pilot) "
                    "[CẦN BÁC SĨ]"] if effect_type == "PREVALENCE" else
                   ["- [ ] Bác sĩ xác nhận N chốt và cơ sở của N theo khung cỡ mẫu của thiết kế "
                    "(gate_params.G3.confirmed_n_method) [CẦN BÁC SĨ]"] if khong_dung_power else
                   ["- [ ] Bác sĩ xác nhận effect size (nguồn: PMID/DOI) [CẦN BÁC SĨ]"])
    if ly_do_khong_co_mau:
        tieu_chi_g3 = ["- [ ] Thống kê viên/chủ nhiệm xác nhận KHÔNG tính cỡ mẫu theo lý do của sổ biến thể "
                       "(ghi cùng lý do ở gate_params.G3.confirmed_n_method) [CẦN BÁC SĨ]"]
    elif diem_tg:
        tieu_chi_g3.append("- [ ] Bác sĩ xác nhận độ lệch chuẩn sai số và tự tương quan ρ của chuỗi (nguồn: chuỗi lịch "
                           "sử/PMID/DOI) [CẦN BÁC SĨ]")
    else:
        tieu_chi_g3.append("- [ ] Bác sĩ xác nhận tỷ lệ dropout"
                           + (" / không trả lời" if mo_ta_chinh_xac else "") + " [CẦN BÁC SĨ]")
    if effect_type == "HR":
        tieu_chi_g3.append("- [ ] Bác sĩ xác nhận tỷ lệ biến cố nền (thiết kế sống còn) [CẦN BÁC SĨ]")
    if icc is not None or cluster_size:
        tieu_chi_g3.append("- [ ] Bác sĩ xác nhận ICC và cỡ cụm (nguồn: PMID/DOI hoặc pilot) [CẦN BÁC SĨ]")
    if xac_nhan:
        tieu_chi_g3 = [d.replace("- [ ]", "- [x]").replace(
            " [CẦN BÁC SĨ]", f" — {xac_nhan['vai']} đã xác nhận ngày {xac_nhan['ngay']}") for d in tieu_chi_g3]
    lines += [
        "---",
        "",
        "## PHẦN 5 — TIÊU CHÍ QUA CỔNG G3",
        "",
        *tieu_chi_g3,
        "",
        # 28/10/2026 (kiểm C1a): hai dòng này là việc của MÁY nhưng từng in thành ô «- [ ]» ⇒ study_readiness đếm là
        # việc người còn nợ khi G3 chưa chốt.
        "Máy tự làm, không phải ô việc của người: khi chủ nhiệm hoặc thống kê viên chốt G3, `G3_checkpoint.json` ghi N đã duyệt "
        "(`confirmed_n`); khối cỡ mẫu ở PHẦN 4 dùng để dán vào đề cương.",
        "",
        "---",
        "*Cần bác sĩ kiểm chứng. Mọi số liệu cỡ mẫu phải được bác sĩ duyệt trước khi đưa vào đề cương chính thức.*",
    ]
    return "\n".join(lines)

def write_docx(artifact, out_path) -> bool:
    """Xuất Word của A4 qua CỬA RA WORD CHUNG.

    06/12/2026 — thay bộ dựng riêng của cổng (in nguyên «>», «**», «`», «[x]», bảng Markdown thành chữ, đề mục không
    mang cấp ⇒ Mục lục/ngăn Điều hướng trống) — nguyên nhân gốc Word artifact chưa đạt chuẩn trình bày; mọi cổng nay
    ra Word qua MỘT đường `xuat_docx_chuan.xuat_word`."""
    try:
        import xuat_docx_chuan as XDC  # noqa: PLC0415

        XDC.xuat_word(artifact, Path(out_path))
        return True
    except Exception as e:  # noqa: BLE001
        print(f"  ⚠ Lỗi xuất DOCX: {e}")
        return False

# SỬA 2026-07-21 (vòng lặp kiểm tra-hoàn thiện vòng 5, phát hiện HIGH+MEDIUM):
# cùng họ bug design_code (run_g1_auto.py::_canonicalize_pinned_design_code). CLI
# --effect-type có argparse choices=["HR","OR","RR","ARR%","AUC","MD"] chặn giá trị
# sai, nhưng nhánh phục hồi từ study_meta.json (bác sĩ tự điền đè placeholder
# needs_input, vd effect_type="hr" chữ thường) bỏ qua HOÀN TOÀN bước chuẩn hoá đó —
# làm vỡ mọi so khớp chuỗi CHÍNH XÁC effect_type=="HR"/in (...) rải khắp file, rơi
# nhầm vào nhánh else báo SAI "chưa có công thức tự động" dù công thức thật sự tồn
# tại. --effect-size/--sd cũng gặp vấn đề song song nhưng khác dạng: argparse
# type=float CHỈ áp khi truyền qua CLI — nhánh JSON gán thẳng giá trị thô (có thể
# vẫn là chuỗi placeholder "<CẦN BÁC SĨ CẤP...>" nếu bác sĩ quên thay), khiến so
# sánh str<float ở downstream (nhánh Cox/log-rank) ném TypeError KHÔNG được except
# InvalidEffectSizeError bắt — crash cả script thay vì báo lỗi rõ ràng.
_EFFECT_TYPE_CANON = {"HR", "OR", "RR", "ARR%", "AUC", "MD"}
_EFFECT_TYPE_ALIASES = {
    "ARR": "ARR%",
    "HAZARD RATIO": "HR",
    "ODDS RATIO": "OR",
    "RELATIVE RISK": "RR",
    "RISK RATIO": "RR",
    "MEAN DIFFERENCE": "MD",
    "AUROC": "AUC",
    "AUC-ROC": "AUC",
}


def _canonicalize_pinned_effect_type(raw):
    """Chuẩn hoá effect_type đọc từ study_meta.json về đúng 1 trong 6 mã canon."""
    key = str(raw).strip().upper()
    if key in _EFFECT_TYPE_CANON:
        return key
    return _EFFECT_TYPE_ALIASES.get(key, key)


def _coerce_pinned_float(raw, field_name):
    """Ép kiểu float cho effect_size/sd đọc từ study_meta.json. Coi giá trị
    không ép được (vẫn là placeholder [CẦN...] bác sĩ chưa thay) là 'chưa
    cấp' (None) — nhất quán với hành vi khi bác sĩ không điền gì, thay vì để
    TypeError crash script ở downstream."""
    try:
        return float(raw)
    except (TypeError, ValueError):
        print(f"  ⚠️  {field_name}='{raw}' trong study_meta.json không phải số hợp lệ "
              "(có thể còn là placeholder [CẦN...] chưa được bác sĩ thay) — coi như CHƯA CẤP.")
        return None


# ── K8 (giả lập đề tài 14/11/2026): phân biệt quyết định của NGƯỜI với mặc định của MÁY ──────────────────────────────
# Nguồn được coi là NGƯỜI quyết: dòng lệnh do người gõ (CLI) và bản ghim trong study_meta. Mọi nguồn khác («mặc định …»,
# «checkpoint lượt trước», «đặc tả thiết kế G1 (…)», «G0 test_type (…)», hiệu quả «trích từ y văn…») là giá trị máy
# hoặc quyết định đã ghi ở cổng KHÁC — không được ghim lại vào gate_params.G3 như thể PI vừa quyết ở G3.
_NGUON_NGUOI = ("CLI", "study_meta")
# Tên khoá trong G3_checkpoint của từng tham số (khác tên tham số dòng lệnh).
_KHOA_CHECKPOINT_THAM_SO = {"effect_size": "effect_val"}


def _nguon_la_nguoi(nguon) -> bool:
    return str(nguon or "").strip() in _NGUON_NGUOI


def _nhan_goc(nguon) -> str:
    """Bỏ phần đuôi «— truyền lại…»/«— giữ từ…» để nhãn không dài thêm qua mỗi lượt chạy lại."""
    return str(nguon or "").split(" — ")[0].strip()


def _nguon_lan_truoc(cp_cu: dict, ten: str):
    """Nguồn của tham số `ten` ở checkpoint LƯỢT TRƯỚC; None khi checkpoint cũ chưa ghi nguồn (không kết luận được).

    effect_size/effect_type không có nguồn riêng khi máy tự trích từ y văn ⇒ dùng `nguon_hieu_qua` của lượt trước."""
    nguon = cp_cu.get("nguon_tham_so") if isinstance(cp_cu, dict) else None
    if not isinstance(nguon, dict):
        return None
    goc = nguon.get(ten)
    if not goc and ten in ("effect_size", "effect_type"):
        goc = cp_cu.get("nguon_hieu_qua")
    return goc or None


def _con_ghim_g3(g3_pinned: dict, ten: str) -> bool:
    """Tham số `ten` còn được GHIM trong study_meta.gate_params.G3 không (khoá có mặt, giá trị khác None/chuỗi rỗng).

    cluster_cv nhận cả khoá chuẩn `cluster_size_cv` lẫn tên cũ `cluster_cv` (cùng luật đọc ở vòng khôi phục)."""
    if not isinstance(g3_pinned, dict):
        return False
    khoa = ("cluster_size_cv", "cluster_cv") if ten == "cluster_cv" else (ten,)
    return any(g3_pinned.get(k) is not None and str(g3_pinned.get(k)).strip() != "" for k in khoa)


def _cung_gia_tri_tham_so(a, b) -> bool:
    """Hai giá trị tham số có bằng nhau không (số: sai khác ≤ 1e-9 tương đối; chuỗi: không phân biệt hoa thường)."""
    if a is None or b is None or isinstance(a, bool) or isinstance(b, bool):
        return False
    try:
        fa, fb = float(a), float(b)
        return abs(fa - fb) <= 1e-9 * max(1.0, abs(fa), abs(fb))
    except (TypeError, ValueError):
        return str(a).strip().casefold() == str(b).strip().casefold()


def main():
    parser = argparse.ArgumentParser(description="G3 — Tính cỡ mẫu tự động")
    parser.add_argument("--study", required=True, help="Mã đề tài")
    # VÁ 04/10/2026 (soát từng cổng, đo trên C1a): mặc định None để phân biệt «không truyền» — chạy lại chỉ với --study
    # từng LẶNG LẼ đưa α/lực/p0/tỷ lệ biến cố/tỷ lệ bỏ cuộc về mặc định máy (C1a: bỏ cuộc 15% → 20%). Thứ tự lấy giá trị:
    # dòng lệnh → study_meta (ghim) → checkpoint lượt trước → mặc định (ghi rõ nguồn).
    parser.add_argument("--alpha", type=float, default=None)
    parser.add_argument("--power", type=float, default=None)
    parser.add_argument("--effect-size", type=float, default=None)
    # VÁ 04/10/2026 (G3-09): nhận cả PREVALENCE (run_pipeline chạy lại đề tài mô tả truyền đúng loại đã ghim).
    parser.add_argument("--effect-type", default=None,
                        choices=["HR", "OR", "RR", "ARR%", "AUC", "MD", "PREVALENCE", "PLS_PATH"])
    parser.add_argument("--p0", type=float, default=None, help="Tỷ lệ biến cố nhóm chứng (mặc định 0.30)")
    # Hai tham số của cỡ mẫu theo ĐỘ CHÍNH XÁC (thiết kế mô tả). Cố ý TÁCH khỏi
    # --p0: p0 là "tỷ lệ nhóm chứng" trong so sánh hai nhóm, còn --prevalence là
    # "tỷ lệ hiện mắc ước lượng" của quần thể — hai đại lượng khác nhau, gộp lại
    # sẽ khiến artifact ghi sai tên tham số trong phần công thức.
    parser.add_argument("--prevalence", type=float, default=None,
                        help="Tỷ lệ hiện mắc ƯỚC LƯỢNG của quần thể. Cắt ngang: không truyền thì dùng 0.5 (thận "
                             "trọng nhất). Chẩn đoán: BẮT BUỘC (quy số ca bệnh ra tổng N) — không mặc định.")
    parser.add_argument("--precision", type=float, default=None,
                        help="Sai số cho phép d (nửa rộng khoảng tin cậy mong muốn) của cỡ mẫu "
                             "theo độ chính xác. Không truyền: lấy gate_params.G3.precision, rồi 0.05 (±5%%).")
    parser.add_argument("--dropout", type=float, default=None, help="Tỷ lệ bỏ cuộc dự kiến (mặc định 0.20)")
    parser.add_argument("--p-event", type=float, default=None, help="Tỷ lệ biến cố tổng thể (log-rank, mặc định 0.30)")
    parser.add_argument("--sd", type=float, default=None,
                         help="Độ lệch chuẩn kết cục liên tục (bắt buộc khi --effect-type MD)")
    # THÊM 2026-07-17: trước đây G3 CHỈ tính N từ effect size — không có chỗ
    # ghi nhận khi bác sĩ/chủ nhiệm CHỐT một N thực tế khác (vd theo khả năng
    # thu thập/hành chính, thường ≥ N tối thiểu để dư an toàn) như phát hiện
    # thật khi bác sĩ báo "Mẫu được chốt là 1000 mẫu". KHÔNG thay thế N tính
    # theo thống kê — chỉ ghi SONG SONG cả hai, so sánh và cảnh báo nếu N chốt
    # < N tối thiểu (thiếu lực thống kê).
    parser.add_argument("--confirmed-n", type=int, default=None,
                         help="N thực tế bác sĩ/chủ nhiệm đã CHỐT (vd theo khả năng thu thập/hành "
                              "chính) — ghi kèm N tối thiểu tính theo thống kê, KHÔNG thay thế công thức")
    # THÊM 2026-07-24 (vòng lặp kiểm tra-hoàn thiện vòng 15, phát hiện HIGH):
    # co-mau-nghien-cuu.md yêu cầu phân biệt superiority vs non-inferiority/
    # equivalence TRƯỚC khi tính (chọn nhầm là sai toàn bộ) — trước đây G3
    # không có tham số nào cho việc này, mọi thiết kế đều tính như superiority.
    # VÁ 04/10/2026 (G3-03, CHUNG-F): mặc định None — lấy giả thuyết đã GHIM (study_meta) hoặc khối đặc tả thiết kế
    # của G1 trước khi rơi về «superiority»; chạy lại chỉ với --study từng LẶNG LẼ đổi NI đã ghim thành superiority.
    parser.add_argument("--hypothesis-type", default=None,
                         choices=["superiority", "non_inferiority", "equivalence", "descriptive_precision"],
                         help="Loại giả thuyết — quyết định công thức + z một phía/hai phía. Không truyền: "
                              "gate_params.G3.hypothesis_type → đặc tả thiết kế G1 → superiority (đánh dấu mặc định)")
    parser.add_argument("--outcome-direction", default=None,
                         help="Chiều kết cục cho non-inferiority: higher_better (tỷ lệ CAO là tốt — đáp ứng) | "
                              "lower_better (tỷ lệ THẤP là tốt — biến cố bất lợi). BẮT BUỘC khi không phải "
                              "superiority (G3-01).")
    parser.add_argument("--margin", type=float, default=None,
                         help="Biên Δ (BẮT BUỘC nếu --hypothesis-type khác superiority) — mức "
                              "'kém hơn tối đa chấp nhận được' (đơn vị TỶ LỆ, vd 0.1 = 10 điểm %%), "
                              "PHẢI có biện minh lâm sàng + nguồn, KHÔNG bịa")
    # THÊM 2026-07-24 (cùng vòng, phát hiện MEDIUM): FPC (quần thể hữu hạn) +
    # cluster design effect — xem apply_fpc_and_cluster_de().
    parser.add_argument("--population-n", type=int, default=None,
                         help="Cỡ quần thể hữu hạn N (áp hiệu chỉnh FPC) — CHỈ dùng khi quần thể "
                              "ĐÍCH nhỏ/xác định (vd toàn bộ bệnh nhân của 1 cơ sở trong 1 khoảng "
                              "thời gian), KHÔNG dùng cho quần thể vô hạn/không xác định")
    parser.add_argument("--icc", type=float, default=None,
                         help="Hệ số tương quan nội cụm (ICC/rho) — dùng khi ngẫu nhiên hóa/lấy "
                              "mẫu THEO CỤM (cluster-randomized), PHẢI đi cùng --cluster-size")
    parser.add_argument("--cluster-cv", type=float, default=None,
                        help="Hệ số biến thiên cỡ cụm (CV) — cụm KHÔNG đều: DE = 1+((CV²+1)m−1)·ICC (Rutterford 2015, PT (17))")
    parser.add_argument("--cluster-size", type=int, default=None,
                         help="Cỡ cụm trung bình (m) — bắt buộc cùng --icc để tính design effect")
    args = parser.parse_args()
    # 05/12/2026: mốc sinh của checkpoint = lúc BẮT ĐẦU đọc thượng nguồn (G0/G1/G2) — G3 của biến thể mô phỏng
    # (ITS) chạy hàng phút; xem pipeline_freshness.ghi_checkpoint_moc_doc_dau_vao
    moc_doc_dau_vao = time.time()
    GC.ensure_utf8_stdout()
    _cli_da_truyen = {k for k in ("effect_size", "effect_type", "sd", "confirmed_n") if getattr(args, k) is not None}

    # Audit 2026-07-11: G0/G1/G2 đều làm sạch --study (chặn '/', '..' ghi ra ngoài
    # exports/) — G3 trước đây dùng thẳng args.study, lệch chuẩn với 3 cổng anh em.
    study = re.sub(r'[^\w\-]', '_', args.study.strip().replace(" ", "-"))
    out_dir = BASE / "exports" / study
    import so_khoa as SK  # noqa: PLC0415 — chặn ghi đè cổng đang KHOÁ (sổ khoá; CAPA-20261202-01)
    SK.dung_neu_cong_khoa(out_dir, "G3")
    import cua_vao_cong as CV  # noqa: PLC0415 — cửa vào chung G0–G10 (06/12/2026): đầu vào sai hợp đồng ⇒ dừng TRƯỚC mọi bước ghi
    CV.chan_neu_loi(out_dir, "G3")
    out_dir.mkdir(parents=True, exist_ok=True)
    run_date = datetime.now().strftime("%Y-%m-%d")

    # THÊM 2026-07-08 (CRIT-05): trước đây chỉ run_pipeline.py (_recover_params)
    # mới đọc lại study_meta.json['gate_params']['G3'] khi CHẠY LẠI — gọi
    # THẲNG run_g3_auto.py --study X (không qua orchestrator) vẫn MẤT effect
    # size/type/SD bác sĩ đã pin, rơi về extract_best_effect() từ G1 (nguồn
    # khác hẳn). Nay G3 tự đọc study_meta trực tiếp làm fallback — chỉ điền
    # khi CLI không truyền (None), KHÔNG bao giờ ghi đè giá trị CLI đã cho.
    _study_meta = GC.load_study_meta(out_dir)
    _g3_pinned = (_study_meta.get("gate_params") or {}).get("G3") or {}
    _cp_cu = load_checkpoint(out_dir / "G3_checkpoint.json")
    # K8 (giả lập đề tài 14/11/2026): run_pipeline chạy lại G3 bằng cách TRUYỀN LẠI qua dòng lệnh mọi giá trị của
    # checkpoint cũ — gồm cả MẶC ĐỊNH MÁY (precision 0,05, p_event 0,3, giả thuyết suy từ thiết kế cũ…). Dòng lệnh =
    # «CLI» = được ghim vào vùng quyết định của PI trong study_meta ⇒ mặc định máy bị «rửa» thành quyết định người (lượt
    # thiết kế sai để lại precision=0,05 và p_event=0,3 ⇒ G3-AUTO-18 REVIEW sau khi đổi sang RCT). Nay: giá trị dòng lệnh
    # TRÙNG giá trị lượt trước mà nguồn lượt trước KHÔNG phải người (CLI/study_meta) ⇒ coi như KHÔNG truyền: tham số đi
    # lại đúng thứ tự study_meta → đặc tả G1 → checkpoint lượt trước → mặc định (nhãn ghi rõ), và KHÔNG bị ghim.
    _truyen_lai_may = {}
    for _ten in ("effect_size", "effect_type", "sd", "confirmed_n", "hypothesis_type", "margin", "outcome_direction",
                 "icc", "cluster_size", "cluster_cv", "population_n", "prevalence", "precision", "alpha", "power",
                 "p0", "dropout", "p_event"):
        _gia_tri_cli = getattr(args, _ten, None)
        if _gia_tri_cli is None:
            continue
        _goc_cu = _nguon_lan_truoc(_cp_cu, _ten)
        if _goc_cu is None:
            continue
        _khoa_meta = "cluster_size_cv" if _ten == "cluster_cv" else _ten
        # Sửa sau thẩm định #248: lượt trước lấy từ bản GHIM study_meta, nay PI đã GỠ khoá đó khỏi gate_params.G3 mà
        # dòng lệnh vẫn mang đúng giá trị checkpoint ⇒ đó là run_pipeline._recover_params truyền lại bản ghim cũ, không
        # phải PI vừa quyết. Bản đầu tin «study_meta» là người ⇒ ghim lại ngay (đúng kịch bản K8 «xoá đi thì lại tự ghi»,
        # đề tài sinh trước bản vá có precision/p_event/dropout do máy cũ ghim).
        _go_ghim = _nhan_goc(_goc_cu) == "study_meta" and not _con_ghim_g3(_g3_pinned, _ten)
        if _nguon_la_nguoi(_goc_cu) and not _go_ghim:
            continue
        if _cung_gia_tri_tham_so(_gia_tri_cli, _cp_cu.get(_KHOA_CHECKPOINT_THAM_SO.get(_ten, _ten))):
            _truyen_lai_may[_ten] = (_gia_tri_cli, _goc_cu)
            setattr(args, _ten, None)
            if _go_ghim:
                print(f"  ⚠ {_ten}={_gia_tri_cli} qua dòng lệnh TRÙNG bản ghim study_meta của lượt trước mà PI đã GỠ "
                      f"khỏi gate_params.G3 — coi là máy truyền lại (run_pipeline), KHÔNG ghim lại; nếu PI vẫn chọn giá "
                      f"trị này, ghi lại gate_params.G3.{_khoa_meta}.")
            else:
                print(f"  ⚠ {_ten}={_gia_tri_cli} qua dòng lệnh TRÙNG giá trị MÁY của lượt trước ({_goc_cu}) — coi như "
                      "không truyền, KHÔNG ghim vào study_meta; nếu đây là quyết định của PI, ghi thẳng "
                      f"gate_params.G3.{_khoa_meta}.")
    _cli_da_truyen -= set(_truyen_lai_may)
    if args.effect_size is None and _g3_pinned.get("effect_size") is not None:
        args.effect_size = _coerce_pinned_float(_g3_pinned["effect_size"], "effect_size")
        if args.effect_size is not None:
            print(f"  → Khôi phục effect_size={args.effect_size} từ study_meta.json (chạy lại không mất)")
    if args.effect_type is None and _g3_pinned.get("effect_type"):
        args.effect_type = _canonicalize_pinned_effect_type(_g3_pinned["effect_type"])
        print(f"  → Khôi phục effect_type={args.effect_type} từ study_meta.json")
    if args.sd is None and _g3_pinned.get("sd") is not None:
        args.sd = _coerce_pinned_float(_g3_pinned["sd"], "sd")
        if args.sd is not None:
            print(f"  → Khôi phục sd={args.sd} từ study_meta.json")
    if args.confirmed_n is None and _g3_pinned.get("confirmed_n") is not None:
        # VÁ 04/10/2026 (G3-11): ép kiểu — chuỗi «300» từng làm so sánh confirmed_n >= n_adjusted crash TypeError.
        _cn = _coerce_pinned_float(_g3_pinned["confirmed_n"], "confirmed_n")
        args.confirmed_n = int(_cn) if _cn is not None and float(_cn).is_integer() and _cn > 0 else None
        if args.confirmed_n is not None:
            print(f"  → Khôi phục confirmed_n={args.confirmed_n} từ study_meta.json (chạy lại không mất)")
        else:
            print(f"  ⚠️  confirmed_n ghim trong study_meta ({_g3_pinned['confirmed_n']!r}) không phải số nguyên dương "
                  "— bỏ qua, cần bác sĩ sửa.")
    # VÁ 04/10/2026 (soát từng cổng, G3-02/G3-03/CHUNG-F): khôi phục MỌI tham số quyết định N từ study_meta khi CLI
    # vắng (trước đây chỉ effect_size/effect_type/sd/confirmed_n) — giả thuyết, biên, chiều kết cục, cụm (ICC/cỡ cụm),
    # quần thể hữu hạn, tỷ lệ hiện mắc, độ chính xác. Khối đặc tả thiết kế của G1 là nguồn kế tiếp cho giả thuyết/biên/
    # chiều. Ghi lại NGUỒN của từng tham số để artifact và cổng thấy giá trị nào là mặc định máy.
    nguon_tham_so = {}
    for _ten in ("effect_size", "effect_type", "sd", "confirmed_n"):
        nguon_tham_so[_ten] = "CLI" if _ten in _cli_da_truyen else ("study_meta" if _g3_pinned.get(_ten) is not None
                                                                     else None)
    _dac_ta = S.dac_ta_thiet_ke(out_dir)
    for _ten, _kieu in (("hypothesis_type", "str"), ("margin", "float"), ("outcome_direction", "str"),
                        ("icc", "float"), ("cluster_size", "int"), ("cluster_cv", "float"), ("population_n", "int"),
                        ("prevalence", "float"), ("precision", "float")):
        _attr = _ten
        if getattr(args, _attr) is not None:
            nguon_tham_so[_ten] = "CLI"
            continue
        _gia_tri = _g3_pinned.get(_ten)
        if _ten == "cluster_cv":
            # SỬA 17/10/2026: khoá CHUẨN trong study_meta là `cluster_size_cv` (PI khai 14/10, G3-AUTO-12 đọc) — bản
            # 16/10 chỉ đọc `cluster_cv` nên CV PI đã chốt bị bỏ qua và DE tính như cụm đều.
            _gia_tri = _g3_pinned.get("cluster_size_cv", _gia_tri)
        _nguon = "study_meta"
        if _gia_tri is None and _ten in ("hypothesis_type", "margin", "outcome_direction"):
            _gia_tri = _dac_ta.get(_ten)
            _nguon = f"đặc tả thiết kế G1 ({_dac_ta.get('nguon')})"
        if _gia_tri is None:
            continue
        if _kieu == "float":
            _gia_tri = _coerce_pinned_float(_gia_tri, _ten)
        elif _kieu == "int":
            _f = _coerce_pinned_float(_gia_tri, _ten)
            _gia_tri = int(_f) if _f is not None and float(_f).is_integer() else None
        elif _ten == "hypothesis_type":
            _gia_tri = S.chuan_hoa_hypothesis_type(_gia_tri)
        if _gia_tri is not None:
            setattr(args, _attr, _gia_tri)
            nguon_tham_so[_ten] = _nguon
            print(f"  → Khôi phục {_ten}={_gia_tri} từ {_nguon}")
    for _ten, _mac_dinh in (("alpha", 0.05), ("power", 0.80), ("p0", 0.30), ("dropout", 0.20), ("p_event", 0.30)):
        if getattr(args, _ten) is not None:
            nguon_tham_so[_ten] = "CLI"
            continue
        _gia_tri, _nguon = _coerce_pinned_float(_g3_pinned.get(_ten), _ten) if _g3_pinned.get(_ten) is not None \
            else None, "study_meta"
        if _gia_tri is None and isinstance(_cp_cu.get(_ten), (int, float)) and not isinstance(_cp_cu.get(_ten), bool):
            _gia_tri, _nguon = float(_cp_cu[_ten]), "checkpoint lượt trước"
            # K8 (14/11/2026): giá trị lượt trước vốn là MẶC ĐỊNH MÁY thì giữ nhãn mặc định — không để nó «sạch» thành
            # «checkpoint lượt trước» rồi bị đọc như quyết định của người.
            _goc_cu = _nguon_lan_truoc(_cp_cu, _ten)
            if str(_goc_cu or "").startswith("mặc định"):
                _nguon = f"{_nhan_goc(_goc_cu)} — giữ từ checkpoint lượt trước"
        if _gia_tri is None:
            _gia_tri, _nguon = _mac_dinh, f"mặc định {_mac_dinh}"
        setattr(args, _ten, _gia_tri)
        nguon_tham_so[_ten] = _nguon
        if _nguon != f"mặc định {_mac_dinh}":
            print(f"  → Khôi phục {_ten}={_gia_tri} từ {_nguon}")
    if args.outcome_direction is not None:
        _chieu = chuan_hoa_chieu_ket_cuc(args.outcome_direction)
        if _chieu is None:
            print(f"❌ LỖI: --outcome-direction={args.outcome_direction!r} không nhận ra — dùng higher_better "
                  "(tỷ lệ CAO là tốt) hoặc lower_better (tỷ lệ THẤP là tốt).")
            sys.exit(1)
        args.outcome_direction = _chieu
    if args.effect_type == "PREVALENCE":
        # VÁ 04/10/2026 (G3-09): PREVALENCE là tham số của cỡ mẫu theo độ chính xác, không phải effect size.
        if args.prevalence is None and args.effect_size is not None:
            args.prevalence = args.effect_size
            nguon_tham_so["prevalence"] = nguon_tham_so.get("effect_size") or "CLI"
        args.effect_size, args.effect_type = None, None

    print(f"🔢 G3 — Tính cỡ mẫu: {study}")
    print("📂 Bước 1/6: Đọc checkpoints...")
    g0_cp = load_checkpoint(out_dir / "G0_checkpoint.json")
    g1_cp = load_checkpoint(out_dir / "G1_checkpoint.json")
    # SỬA (2 lỗi cùng lúc):
    # 1) topic đọc bằng .get("topic", study) không có "or" bọc ngoài — nếu
    #    checkpoint có key "topic" nhưng giá trị null, .get() trả về None
    #    (KHÔNG dùng default), làm crash topic[:60] ngay sau. Bọc "or study".
    # 2) design_code/design_primary đọc SAI đường dẫn key — G1 lưu lồng
    #    trong "design": {"internal_code":..., "primary":...}, KHÔNG PHẢI
    #    top-level "design_code"/"design_primary". Trước đây .get() luôn
    #    miss (key không tồn tại) nên luôn rơi về default "cohort" — MỌI
    #    đề tài RCT/chẩn đoán/sr_ma đều bị tính cỡ mẫu như thể là cohort mà
    #    không cảnh báo gì (bug bị che giấu vì mọi ca test trong phiên này
    #    tình cờ đều là cohort). Sửa: đọc đúng "design"."internal_code".
    topic = (g0_cp.get("topic") or study)
    # VÁ 2026-07-27: dùng bộ giải quyết DÙNG CHUNG. Trước đây cổng này chỉ đọc
    # G1_checkpoint rồi mặc định "cohort", nên `--design` bác sĩ truyền TƯỜNG MINH ở
    # G2 bị NUỐT — chuẩn báo cáo/công thức cỡ mẫu chọn sai mà không cảnh báo.
    # Xem gate_contract.resolve_design_code().
    design_code, _design_warn = GC.resolve_design_code(out_dir)
    if _design_warn:
        print(_design_warn)
    design_primary = g1_cp.get("design", {}).get("primary") or "Cohort tiến cứu"
    # THÊM 2026-07-08: G1 gắn cờ ambiguous=True khi "cohort" chỉ là placeholder
    # tạm (lĩnh vực bão hòa RCT+SR, bác sĩ CHƯA xác nhận khoảng trống thật) —
    # N tính ra dưới đây vẫn là số thật theo công thức, nhưng PHẢI cảnh báo
    # NGAY cạnh giá trị N rằng thiết kế nền chưa được xác nhận (CRIT-06).
    design_ambiguous = bool(g1_cp.get("design", {}).get("ambiguous", False))
    effect_samples = g1_cp.get("effect_size_samples", [])
    print(f"  → Topic: {topic[:60]}")
    print(f"  → Design: {design_code} | {design_primary}")

    print("⚙️  Bước 2/6: Xác định tham số...")
    effect_quality = None
    if args.hypothesis_type is None:
        # G0-06 (06/10/2026): loại kiểm định PI đã khai ở G0 (gate_params.G0.test_type — G0-06 chấm) là quyết định của
        # người, đứng TRƯỚC mặc định máy. Khối đặc tả G1 dựng trước khi G0 khai thì không mang nó ⇒ đọc thẳng
        # study_meta. Có xét thiết kế: định tính/SR-MA/tiên lượng không dùng khung giả thuyết.
        _tu_g0 = S.gia_thuyet_tu_test_type(
            ((_study_meta.get("gate_params") or {}).get("G0") or {}).get("test_type"), design_code)
        if _tu_g0:
            args.hypothesis_type = _tu_g0
            nguon_tham_so["hypothesis_type"] = "G0 test_type (study_meta.gate_params.G0)"
            print(f"  → hypothesis_type={_tu_g0} từ G0 test_type (study_meta)")
    _theo_luc = cat_ngang_theo_luc(_study_meta, args.effect_type)
    if args.hypothesis_type is None:
        # Mặc định MÁY (không phải quyết định): thiết kế cắt ngang tính theo độ chính xác ⇒ không kiểm định giả thuyết.
        # 23/11/2026: cắt ngang PLS-SEM (effect_type PLS_PATH) kiểm định hệ số đường dẫn ⇒ khung vượt trội hai phía
        args.hypothesis_type = ("descriptive_precision" if design_code == "cross_sectional"
                                and not _theo_luc else "superiority")
        nguon_tham_so["hypothesis_type"] = "mặc định máy"
    elif design_code == "cross_sectional" and args.hypothesis_type == "superiority" and not _theo_luc:
        args.hypothesis_type = "descriptive_precision"
    elif args.effect_type == "PLS_PATH" and args.hypothesis_type == "descriptive_precision":
        args.hypothesis_type = "superiority"
    nguon_hieu_qua = nguon_tham_so.get("effect_size")
    # SỬA: "if args.effect_size and ..." coi 0.0 là falsy (Python) — nếu bác
    # sĩ cố tình/nhầm truyền --effect-size 0.0, điều kiện này bị bỏ qua âm
    # thầm, hệ thống tự chuyển sang dùng effect size khác từ G1 mà KHÔNG báo
    # cho bác sĩ biết giá trị họ nhập đã bị bỏ qua. Dùng "is not None" để chỉ
    # phân biệt "không truyền" (None) với "có truyền" (kể cả 0.0).
    if args.effect_size is not None and args.hypothesis_type != "superiority":
        # SỬA 2026-07-24 (vòng lặp kiểm tra-hoàn thiện vòng 15): non_inferiority/
        # equivalence dùng --effect-size làm p_test TRỰC TIẾP (tỷ lệ, không
        # phải OR/RR/HR/ARR%/AUC/MD) — KHÔNG cần --effect-type đi kèm, khác
        # nhánh superiority ngay dưới.
        # VÁ 04/10/2026 (G3-07): mã loại hiệu quả tường minh «NI_PROPORTION» (thay «p_test» — không thuộc tập hợp lệ
        # của rct/cohort nên G3-AUTO-03 REVIEW mãi).
        effect_val, effect_type = args.effect_size, "NI_PROPORTION"
        print(f"  → p_test (từ tham số, {args.hypothesis_type}) = {effect_val}")
    elif args.effect_size is not None and args.effect_type:
        effect_val, effect_type = args.effect_size, args.effect_type
        print(f"  → Effect size (từ tham số): {effect_type} = {effect_val}")
    elif design_code not in ("rct", "cohort", "case_control") or args.hypothesis_type == "descriptive_precision":
        # VÁ 04/10/2026 (soát từng cổng, G3-08): cắt ngang/chẩn đoán/thiết kế không dùng power KHÔNG được mượn thước đo
        # liên hệ (HR/OR/RR/ARR%) trích từ G1 làm tham số — một RR 0,80 từng thành «tỷ lệ hiện mắc 80%».
        # 15/12/2026: cùng lẽ cho RCT/thuần tập PI khai «mô tả» (thí điểm/khả thi — ước lượng tỷ lệ theo độ chính xác).
        effect_val, effect_type = None, None
    else:
        effect_val, effect_type, effect_quality = extract_best_effect(effect_samples)
        if effect_val:
            nguon_hieu_qua = f"trích từ y văn G1/G0 (chất lượng {effect_quality})"
            print(f"  → Effect size (từ G1/G0): {effect_type} = {effect_val:.3f} (quality={effect_quality})")
            if effect_quality == "crude":
                print("  ⚠️  Effect size này là loại THÔ (không có 95%CI đi kèm khi trích "
                      "từ abstract) — có thể lẫn ARR%/RR%, ĐỘ TIN CẬY THẤP HƠN. "
                      "Khuyến nghị bác sĩ đọc toàn văn PMID xác nhận trước khi dùng "
                      "để khóa cỡ mẫu, hoặc cung cấp --effect-size/--effect-type thủ công.")
        else:
            print("  ⚠ Không tìm được effect size — bác sĩ cần ấn định")

    # SỬA 2026-07-31 (đề tài THẬT đầu tiên đi qua G3 — hài lòng người bệnh C1a):
    # nghiên cứu MÔ TẢ cắt ngang tính cỡ mẫu theo ĐỘ CHÍNH XÁC (Lwanga & Lemeshow,
    # WHO 1991), tham số là tỷ lệ ước lượng p và sai số cho phép d — nó KHÔNG có
    # "effect size" theo nghĩa hiệu quả can thiệp. Trước bản vá này, mọi đề tài
    # mô tả không truyền --effect-size đều BLOCKED ở G3 dù về phương pháp không
    # thiếu gì; muốn chạy được phải nhét p vào ô --effect-size (chính bộ test
    # tests/test_g3_confirmed_n.py cũng phải làm vậy — dấu hiệu ô này sai ngữ
    # nghĩa cho thiết kế mô tả). Nhánh dưới đây nhận p từ --p0 đúng tên gọi của
    # nó, và KHÔNG đổi hành vi khi bác sĩ có truyền --effect-size.
    if effect_val is None and (design_code == "cross_sectional"
                               or (design_code in ("rct", "cohort")
                                   and args.hypothesis_type == "descriptive_precision")):
        _p_est = args.prevalence if args.prevalence is not None else 0.5
        if not (0 < _p_est < 1):
            print(f"❌ LỖI: --prevalence={args.prevalence} phải trong khoảng (0,1) — đây là tỷ lệ "
                  "hiện mắc ước lượng của quần thể, dùng cho công thức cỡ mẫu theo độ chính xác.")
            sys.exit(1)
        if args.precision is not None and not (0 < args.precision < 1):
            print(f"❌ LỖI: --precision={args.precision} phải trong khoảng (0,1).")
            sys.exit(1)
        # Tên "PREVALENCE" là tên mà g3_quality_gate.EFFECT_TYPES_BY_DESIGN đã
        # khai từ trước cho cross_sectional. Trước bản vá này run_g3_auto.py
        # chưa bao giờ sinh ra tên đó, nên tiêu chí G3-AUTO-03 không có đường
        # nào đạt được với thiết kế mô tả — hai module đã viết cho nhau nhưng
        # chưa từng nối, vì chưa có đề tài mô tả thật nào chạy qua G3.
        effect_val, effect_type = _p_est, "PREVALENCE"
        nguon_hieu_qua = (nguon_tham_so.get("prevalence") or "CLI") if args.prevalence is not None else (
            "mặc định quy ước p=0,5")
        _src = ("tham số --prevalence" if args.prevalence is not None
                else "mặc định 0.5 — thận trọng nhất, cho N lớn nhất")
        print(f"  → Thiết kế mô tả: cỡ mẫu theo ĐỘ CHÍNH XÁC, tỷ lệ ước lượng p = {effect_val} ({_src})")
        print(f"     Sai số cho phép d = {args.precision if args.precision is not None else 0.05}. "
              "Thiết kế này không cần effect size.")

    alpha = args.alpha
    power = args.power
    dropout = args.dropout
    p_event = args.p_event
    # 23/11/2026: bệnh–chứng PI chốt ghép cặp CÁ THỂ (G1 matching_type) ⇒ cỡ mẫu theo Dupont 1988 với số chứng mỗi ca
    # và tương quan phơi nhiễm trong bộ ghép φ đã ghim ở gate_params.G3 (thiếu ⇒ «[CẦN …]», không lùi về hai tỷ lệ)
    ghep_ca_the = tham_so_ghep_ca_the(design_code, _study_meta, _g3_pinned)
    for _k, _kg in (("so_chung_moi_ca", "so_chung"), ("phi", "phi")):
        if ghep_ca_the and ghep_ca_the.get(_kg) is not None:
            nguon_tham_so[_k] = "study_meta" if _g3_pinned.get(_k) is not None else NGUON_LOI_G1

    # 26/12/2026: hai nhóm không bằng nhau (M chứng mỗi ca, tỷ lệ phơi nhiễm dự kiến, phân bổ 2:1) — công thức theo đúng
    # tỷ lệ đề tài khai ở G3 hoặc đã viết ở G1; không nói ⇒ hai nhóm bằng nhau như trước
    try:
        chia_khai = chia_hai_nhom_khai(design_code, _g3_pinned, (_study_meta.get("gate_params") or {}).get("G1")) \
            if ghep_ca_the is None else None
    except InvalidEffectSizeError as e:
        print(f"❌ LỖI: {e}")
        sys.exit(1)
    if chia_khai:
        _k_chia = "so_chung_moi_ca" if chia_khai["kieu"] == "ca_chung" else "ty_le_nhom"
        nguon_tham_so[_k_chia] = "study_meta" if _g3_pinned.get(_k_chia) is not None else NGUON_LOI_G1

    # Validate tham số đầu vào — SỬA: dropout=1.0 gây ZeroDivisionError,
    # dropout gần 1.0 (vd 0.99) không crash nhưng âm thầm nhân N lên gấp
    # hàng chục/trăm lần vô lý mà không cảnh báo.
    if not (0 <= dropout < 0.5):
        print(f"❌ LỖI: --dropout={dropout} không hợp lệ. Phải trong [0, 0.5) — "
              "dropout ≥ 50% cho thấy thiết kế nghiên cứu có vấn đề nghiêm trọng "
              "hơn là vấn đề cỡ mẫu, cần bác sĩ xem lại trước khi tính.")
        sys.exit(1)
    if not (0 < alpha < 1) or not (0 < power < 1):
        print(f"❌ LỖI: alpha={alpha} và power={power} phải trong khoảng (0,1).")
        sys.exit(1)

    print("🧮 Bước 3/6: Tính cỡ mẫu...")
    n_per_group, n_total, n_adjusted = 0, 0, 0
    formula_used = ""
    sens_rows, sens_mults, o_hieu_chinh, o_cung_cach = [], [0.80, 1.00, 1.20], [], []
    missing_sd = False  # THÊM: cờ riêng cho ca "có MD nhưng thiếu SD" — khác "chưa có công thức"
    n_benh = n_khong_benh = None
    design_effect = n_clusters = n_total_truoc_de = None
    precision = args.precision if args.precision is not None else 0.05
    if args.precision is None:
        nguon_tham_so["precision"] = "mặc định 0.05"

    # SỬA 2026-07-17 (round audit gate): "sr_ma"/"prediction" KHÔNG dùng cỡ mẫu
    # kiểu so-sánh-2-nhóm (HR/OR/RR/MD/AUC) nên KHÔNG được đặt trong nhánh
    # "elif design_code == ..." lồng bên trong "if effect_val:" như trước —
    # nếu G1 không trích được effect_val nào cho đề tài (rất có thể xảy ra với
    # sr_ma/prediction, vì effect_val ở 2 thiết kế này vốn KHÔNG có ý nghĩa
    # thống kê tương ứng), code rơi thẳng xuống else "[CẦN EFFECT SIZE từ bác
    # sĩ]" chung chung — bỏ lỡ hoàn toàn lời giải thích RIS/TSA hoặc pmsampsize
    # đã viết riêng cho 2 thiết kế này. Kiểm design_code == sr_ma/prediction
    # TRƯỚC, không phụ thuộc effect_val còn hay không.
    ris_khoi = None
    _ly_do_kcm = None  # 11/12/2026: lý do biến thể KHÔNG có cỡ mẫu (chỉ nhánh sr_ma gán)
    if design_code == "sr_ma":
        # THÊM 2026-07-06: sr_ma là nhánh G1 gán THƯỜNG GẶP (topic có ≥2
        # RCT chưa có SR/MA, hoặc câu hỏi tường minh yêu cầu tổng quan)
        # nhưng G3 trước đây rơi vào else chung chung. SR/MA KHÔNG dùng
        # công thức cỡ mẫu 1 nghiên cứu đơn lẻ — "cỡ mẫu" của SR/MA là
        # SỐ NGHIÊN CỨU/số bệnh nhân cộng dồn cần để đạt power cho pooled
        # estimate, tính bằng required information size (RIS) / Trial
        # Sequential Analysis (TSA). Đây phụ thuộc dị biệt (I²), phương
        # sai giữa nghiên cứu (τ²) — cần dữ liệu chỉ có SAU khi trích
        # xuất, nên KHÔNG tự động hóa hoàn toàn được ở G3; ta chỉ chỉ rõ
        # phương pháp đúng thay vì thông báo generic vô hướng.
        n_per_group = n_total = n_adjusted = 0
        formula_used = (
            "[CẦN — SR/MA KHÔNG dùng công thức cỡ mẫu 1 nghiên cứu đơn lẻ. "
            "Cỡ mẫu SR/MA = Required Information Size (RIS) / Trial Sequential "
            "Analysis (TSA): số bệnh nhân cộng dồn cần để pooled estimate đạt "
            "power, phụ thuộc dị biệt I²/τ² (chỉ biết SAU khi trích xuất dữ liệu). "
            "Dùng phần mềm TSA (Copenhagen Trial Unit) hoặc metafor::power. "
            "Bác sĩ/thống kê viên tính RIS sau bước trích xuất, KHÔNG bịa N ở đây.]"
        )
        # 11/12/2026 (YC-06 — trọn vòng tổng quan phạm vi): biến thể KHÔNG gộp hiệu ứng (scoping_review) ⇒ không có
        # ước lượng nào cần lực; RIS/TSA sai mục đích. Lý do của sổ biến thể thay ô [CẦN …] (không bịa N).
        _ly_do_kcm = BTTK.ly_do_khong_co_mau(_study_meta)
        if _ly_do_kcm:
            formula_used = _ly_do_kcm
            print(f"  ℹ️  biến thể {BTTK.khoi(_study_meta).get('ma')} → {_ly_do_kcm}")
        else:
            print("  ⚠️  design=sr_ma → cần RIS/TSA (không phải công thức 1 nghiên cứu) "
                  "— KHÔNG bịa số, xem hướng dẫn trong artifact A4")
        # 22/11/2026: tham số RIS CÓ CẤU TRÚC do thống kê viên ghim (gate_params.G3: p0 = tỷ lệ biến cố nhóm chứng,
        # power, ris_giam_nguy_co_tuong_doi, ris_d2) ⇒ máy TÍNH LẠI RIS và đối chiếu N đã chốt. Đo thật: checkpoint
        # G3 tổng quan gộp ghi lực 0,8 · p0 0,3 MẶC ĐỊNH MÁY trong khi đề cương và lời chốt ghi lực 90% · p_chứng 3%.
        _rrr = _coerce_pinned_float(_g3_pinned.get("ris_giam_nguy_co_tuong_doi"), "ris_giam_nguy_co_tuong_doi") \
            if _g3_pinned.get("ris_giam_nguy_co_tuong_doi") is not None else None
        _d2 = _coerce_pinned_float(_g3_pinned.get("ris_d2"), "ris_d2") if _g3_pinned.get("ris_d2") is not None \
            else None

        def _cua_nguoi(k):
            return not str(nguon_tham_so.get(k) or "").startswith("mặc định")

        if (not _ly_do_kcm and args.p0 is not None and _rrr is not None and _d2 is not None and _cua_nguoi("p0")
                and _cua_nguoi("power")):
            _ris = tinh_ris(args.p0, _rrr, alpha, power, _d2)
            _lech = abs(_ris - args.confirmed_n) / _ris if args.confirmed_n else None
            ris_khoi = {"p_chung": args.p0, "giam_nguy_co_tuong_doi": _rrr, "alpha": alpha, "power": power,
                        "d2": _d2, "ris": _ris, "confirmed_n": args.confirmed_n,
                        "lech_tuong_doi": round(_lech, 4) if _lech is not None else None,
                        "khop": (_lech is not None and _lech <= 0.01),
                        "nguon_cong_thuc": "Wetterslev 2009, BMC Med Res Methodol 9:86, PMID 20042080"}
            formula_used = (
                "Cỡ thông tin cần thiết (RIS) cho kết cục nhị phân, hiệu chỉnh độ đa dạng D² (Wetterslev 2009, "
                f"PMID 20042080): tỷ lệ biến cố nhóm chứng {_so_vn(args.p0 * 100, 1).rstrip('0').rstrip(',')}%, "
                f"giảm nguy cơ tương đối {_so_vn(_rrr * 100, 1).rstrip('0').rstrip(',')}%, "
                f"α {_so_vn(alpha, 2)}, lực {_so_vn(power * 100, 1).rstrip('0').rstrip(',')}%, "
                f"D² {_so_vn(_d2 * 100, 1).rstrip('0').rstrip(',')}% ⇒ RIS = {_so_vn(_ris)} người"
                + ("" if args.confirmed_n is None else (
                    f"; khớp N đã chốt {_so_vn(args.confirmed_n)} (lệch {_so_vn(_lech * 100, 2)}%)"
                    if ris_khoi["khop"] else
                    f"; LỆCH N đã chốt {_so_vn(args.confirmed_n)} ({_so_vn(_lech * 100, 2)}%) — thống kê viên "
                    "đối chiếu lại")))
            print(f"  → RIS tính lại = {_ris} (N chốt {args.confirmed_n})")
    elif design_code == "prediction":
        # THÊM 2026-07-17 (round audit gate — tiếp nối vòng 5): "prediction"
        # (mô hình tiên lượng/TRIPOD+AI) trước đây rơi vào else chung chung.
        # Cỡ mẫu mô hình tiên lượng KHÔNG dùng công thức so sánh 2 nhóm (HR/
        # OR/RR/MD) — cần phương pháp riêng theo Riley RD, Ensor J, Snell KIE,
        # et al. "Calculating the sample size required for developing a
        # clinical prediction model." BMJ 2020;368:m441 (PMID 32188600) —
        # đòi hỏi ước lượng trước C-statistic/R² kỳ vọng, số tham số tiên
        # đoán ứng viên, và tỷ lệ hiện mắc/biến cố — những con số CHỈ bác
        # sĩ/thống kê viên mới có thể ấn định cho đề tài cụ thể (không thể
        # suy ra từ effect_val/effect_type như các thiết kế so sánh 2 nhóm).
        # KHÔNG bịa công thức từ trí nhớ — chỉ dẫn đúng phương pháp + gói
        # phần mềm (pmsampsize, R/Stata) thay vì thông báo generic vô hướng.
        n_per_group = n_total = n_adjusted = 0
        formula_used = (
            "[CẦN — Mô hình tiên lượng (TRIPOD+AI) KHÔNG dùng công thức so "
            "sánh 2 nhóm (HR/OR/RR/MD). Cỡ mẫu tính theo Riley RD et al. "
            "'Calculating the sample size required for developing a clinical "
            "prediction model.' BMJ 2020;368:m441 (PMID 32188600) — cần bác "
            "sĩ/thống kê viên cung cấp: C-statistic hoặc R² kỳ vọng, số tham "
            "số tiên đoán ứng viên, tỷ lệ hiện mắc/biến cố trong quần thể "
            "đích. Dùng gói phần mềm pmsampsize (R hoặc Stata) để tính. "
            "KHÔNG bịa N ở đây.]"
        )
        print("  ⚠️  design=prediction → cần pmsampsize (Riley 2020, PMID "
              "32188600), không phải công thức so sánh 2 nhóm — KHÔNG bịa "
              "số, xem hướng dẫn trong artifact A4")
    elif design_code == "qualitative":
        # THÊM 2026-07-19 (audit vòng 3, D1 — NGHIÊM TRỌNG, cùng khuôn vá
        # sr_ma/prediction 2026-07-06/07-17): trước bản vá này, "qualitative"
        # rơi thẳng vào nhánh else "[CẦN EFFECT SIZE từ bác sĩ]" chung chung —
        # SAI phương pháp luận hoàn toàn. Định tính KHÔNG dùng power/effect
        # size — cỡ mẫu xác định bằng BÃO HÒA DỮ LIỆU (data saturation, không
        # ấn định cứng trước khi thu thập). n_adjusted=0 CÓ CHỦ Ý (không phải
        # thiếu dữ liệu) — G4 phải nhận diện design_code="qualitative" để
        # KHÔNG hard-block như với N=0 của thiết kế định lượng thật.
        n_per_group = n_total = n_adjusted = 0
        formula_used = (
            "[Nghiên cứu định tính KHÔNG dùng công thức cỡ mẫu power/effect size. "
            "Cỡ mẫu xác định bằng QUY TẮC BÃO HÒA DỮ LIỆU (data saturation) — dừng "
            "phỏng vấn/nhóm tiêu điểm khi không còn chủ đề mới xuất hiện (các nghiên cứu "
            "đo được thường đạt ở 9–17 cuộc phỏng vấn hoặc 4–8 nhóm tiêu điểm khi quần thể "
            "tương đối đồng nhất, mục tiêu hẹp — Hennink 2022, PMID 34785096; KHÔNG phải "
            "ngưỡng cứng). Xem `nghien-cuu-dinh-tinh` để lập kế hoạch lấy mẫu có chủ đích + "
            "tiêu chí dừng bão hòa cụ thể. "
            "KHÔNG áp công thức power cho thiết kế này.]"
        )
        print("  ℹ️  design=qualitative → cỡ mẫu theo BÃO HÒA DỮ LIỆU (không phải "
              "power/effect size) — N=0 có chủ đích, xem artifact A4/nghien-cuu-dinh-tinh")
    else:
        # VÁ 04/10/2026 (soát từng cổng, G3-06): MỌI nhánh công thức nằm ở tinh_n_loi() — cùng hàm mà bảng độ nhạy gọi.
        try:
            kq = tinh_n_loi(design_code, effect_type, effect_val, alpha, power, p0=args.p0, p_event=p_event,
                            sd=args.sd, precision=precision, prevalence=args.prevalence,
                            hypothesis_type=args.hypothesis_type, margin=args.margin,
                            outcome_direction=args.outcome_direction, ghep_ca_the=ghep_ca_the, chia=chia_khai)
            n_per_group, n_total = kq["n_per_group"], kq["n_total"]
            formula_used, missing_sd = kq["formula"], kq["missing_sd"]
            n_benh, n_khong_benh = kq["n_benh"], kq["n_khong_benh"]
            if args.hypothesis_type == "equivalence":
                print("  ⚠️  hypothesis_type=equivalence → CHƯA tự động hóa (công thức TOST "
                      "chưa xác minh đủ chắc chắn) — dùng PASS/TOSTER, xem artifact A4")
            elif missing_sd:
                print(f"  ⚠️  Có MD={effect_val} nhưng THIẾU --sd — KHÔNG bịa SD, cần bác sĩ cấp")
            elif formula_used.startswith("[CẦN CÔNG THỨC"):
                print(f"  ⚠️  Không có công thức tự động cho design={design_code} + "
                      f"effect_type={effect_type} — KHÔNG bịa số, cần bác sĩ tính thủ công")
            elif effect_val is None:
                formula_used = "[CẦN EFFECT SIZE từ bác sĩ để tính]"
                print("  → N: [CẦN BÁC SĨ ẤN ĐỊNH EFFECT SIZE]")
        except InvalidEffectSizeError as e:
            print(f"❌ LỖI EFFECT SIZE/THAM SỐ: {e}")
            print("   → KHÔNG tính được cỡ mẫu với tham số này. Kiểm tra lại "
                  "--effect-size/--effect-type/--p0/--prevalence/--margin/--outcome-direction.")
            n_per_group = n_total = n_adjusted = 0
            formula_used = f"[LỖI — {e}]"
        except (TypeError, ValueError) as e:
            print(f"❌ LỖI DỮ LIỆU EFFECT SIZE: {e}")
            print("   → effect_size/sd có kiểu dữ liệu không hợp lệ (có thể còn sót "
                  "placeholder chưa thay). KHÔNG tính được cỡ mẫu — cần bác sĩ kiểm tra lại.")
            n_per_group = n_total = n_adjusted = 0
            formula_used = f"[LỖI DỮ LIỆU — {e}]"

    chia = None  # cách chia N (24/12/2026) — hồ sơ A4, checkpoint, sơ đồ dự kiến G5 và đề cương cùng đọc
    # FPC → cụm → dropout (đúng thứ tự doctrine). VÁ 04/10/2026 (G3-02): tham số cụm/quần thể hữu hạn lấy cả từ
    # study_meta (không chỉ CLI) và được GHI vào checkpoint (design_effect, N trước DE, số cụm) để cổng kiểm số học.
    if n_total:
        chia = CMBT.cach_chia(None, ghep_ca_the, design_code in ONE_GROUP_DESIGNS, chia_khai)
        n_total, n_per_group, _fpc_cluster_note, design_effect, n_clusters, n_total_truoc_de = ap_fpc_cum(
            n_total, design_code, args.population_n, args.icc, args.cluster_size, args.cluster_cv,
            so_nhom=CMBT.boi_so(chia) if chia_khai else so_nhom_ghep(ghep_ca_the), ve_tron=CMBT.ve_lam_tron(chia))
        if chia_khai:
            n_per_group = CMBT.n_moi_nhom(chia, n_total)  # hai nhóm lệch nhau: không có một con số «mỗi nhóm»
        if _fpc_cluster_note:  # lời công thức chưa hết câu («… → N=824 Đã áp design effect») thì thêm dấu chấm
            formula_used += ("" if formula_used.rstrip().endswith((".", "]")) else ".") + _fpc_cluster_note
        n_adjusted = CMBT.n_sau_du_phong(n_total, dropout, CMBT.boi_so(chia))
        if _fpc_cluster_note:
            print(f"  → Sau FPC/cluster DE: {_ke_n(chia, n_total, n_adjusted, design_code)}")
        sens_rows, sens_mults = sensitivity_table(
            design_code, n_total, effect_val, effect_type, alpha, p_event, args.p0, args.sd, power=power,
            precision=precision, prevalence=args.prevalence, hypothesis_type=args.hypothesis_type,
            margin=args.margin, outcome_direction=args.outcome_direction, population_n=args.population_n,
            icc=args.icc, cluster_size=args.cluster_size, cluster_cv=args.cluster_cv, ghep_ca_the=ghep_ca_the,
            chia=chia_khai, o_hieu_chinh=o_hieu_chinh, o_cung_cach=o_cung_cach)
        print(f"  → {_ke_n(chia, n_total, n_adjusted, design_code)}")

    # 04/12/2026 (kịch bản trọn vòng bậc thang): G1 khai BIẾN THỂ có bộ tính của hệ (stepped-wedge · Simon hai giai
    # đoạn · MR) ⇒ N theo bộ tính, không theo công thức của mã chuỗi — xem ap_co_mau_bien_the. Bộ tính báo lỗi ⇒ giữ
    # số của mã chuỗi nhưng ghi lỗi vào checkpoint để cổng G3 chặn (không lặng lẽ dùng công thức sai thiết kế).
    bien_the_g3 = ap_co_mau_bien_the(_study_meta, design_code, alpha, power, dropout, n_adjusted)
    if bien_the_g3 and not bien_the_g3["loi"]:
        n_total, n_per_group = bien_the_g3["n_total"], bien_the_g3["n_per_group"]
        chia = CMBT.cach_chia(bien_the_g3["ket_qua"])
        n_adjusted, n_clusters = bien_the_g3["n_adjusted"], bien_the_g3["n_clusters"]
        design_effect = n_total_truoc_de = None
        formula_used = bien_the_g3["formula"]
        sens_rows, sens_mults = bang_do_nhay_bien_the(_study_meta, power, alpha)
        o_hieu_chinh = []  # bảng nay theo bộ tính biến thể, không còn là các ô vừa ghi
        print(f"  → Biến thể «{bien_the_g3['ket_qua']['ma']}»: N theo bộ tính = {n_total} (điều chỉnh bỏ cuộc "
              f"{n_adjusted}) — thay công thức của mã chuỗi {design_code}")
    elif bien_the_g3:
        print(f"  ⚠️  Biến thể khai bộ tính nhưng bộ tính báo lỗi: {'; '.join(bien_the_g3['loi'])}")
    # 04/12/2026: ITS — N là ĐIỂM THỜI GIAN, không bù bỏ cuộc ⇒ checkpoint không mang tỷ lệ bỏ cuộc như thể đã áp (G4 §12
    # và đề cương nộp hội đồng đọc khoá này để in «dự trù x% mất theo dõi»).
    diem_tg = bool(bien_the_g3 and not bien_the_g3["loi"]
                   and bien_the_g3["ket_qua"].get("don_vi") == "diem_thoi_gian")

    # 17/10/2026 (hội đồng G0 C1a, DP-G0-1): lực cho mục tiêu phụ khai ở study_meta — chỉ báo cáo, không đổi N.
    luc_phu = (tinh_luc_muc_tieu_phu(_g3_pinned["luc_muc_tieu_phu"], args.confirmed_n or n_adjusted, dropout,
                                     design_effect, alpha, power)
               if _g3_pinned.get("luc_muc_tieu_phu") is not None else None)
    kich_ban_phu = (tinh_kich_ban_muc_tieu_phu(_g3_pinned["kich_ban_muc_tieu_phu"], args.confirmed_n or n_adjusted, alpha)
                    if _g3_pinned.get("kich_ban_muc_tieu_phu") is not None else None)
    xac_nhan = xac_nhan_g3(_g3_pinned)
    print("📝 Bước 4/6: Sinh artifact A4...")
    artifact = generate_artifact(
        study, topic, design_code, design_primary, alpha, power,
        effect_val, effect_type, n_per_group, n_total, n_adjusted,
        dropout, formula_used, sens_rows, sens_mults, p_event, run_date, args.sd,
        design_ambiguous=design_ambiguous, confirmed_n=args.confirmed_n,
        hypothesis_type=args.hypothesis_type,
        nguon_tham_so=nguon_tham_so, nguon_hieu_qua=nguon_hieu_qua, outcome_direction=args.outcome_direction,
        margin=args.margin, precision=precision, prevalence=args.prevalence, n_benh=n_benh,
        n_khong_benh=n_khong_benh, population_n=args.population_n, icc=args.icc, cluster_size=args.cluster_size,
        cluster_cv=args.cluster_cv,
        nguon_mo_ta={k: _g3_pinned.get(k) for k in ("effect_source", "prevalence_source", "margin_source", "sd_source",
                                                    "p0_source", "p_event_source", "phi_source", "icc_source",
                                                    "ty_le_nhom_source")},
        luc_phu=luc_phu, bien_the=(bien_the_g3 or {}).get("ket_qua"), ly_do_khong_co_mau=_ly_do_kcm,
        kich_ban_phu=kich_ban_phu, xac_nhan=xac_nhan,
        chia=chia, cau_co_mau=BTTK.cau_co_mau(_study_meta), phia=BTTK.sap_g4(_study_meta, "alpha_phia"),
        phuong_phap_chot=_g3_pinned.get("confirmed_n_method"), p0=args.p0, ghep_ca_the=ghep_ca_the,
        chuan_bien_the=BTTK.chuan_bao_cao(_study_meta), ghi_chu_do_nhay=cau_o_hieu_chinh(o_hieu_chinh, o_cung_cach),
    )
    md_path = out_dir / f"G3_A4_SAMPLE_SIZE_{study}.md"
    md_path.write_text(artifact, encoding="utf-8", newline="\n")
    print(f"  → Lưu: {md_path} ({len(artifact)//1000}KB)")

    print("🛡️  Bước 5/6: Kiểm guardrail R1-R7...")
    errors, warnings = guardrail_check(artifact, n_adjusted, effect_val, missing_sd, khong_co_mau=bool(_ly_do_kcm),
                                       da_xac_nhan=bool(xac_nhan), khong_bo_cuoc=diem_tg)
    for w in warnings:
        print(f"  {w}")
    for e in errors:
        print(f"  {e}")

    # ── HỢP ĐỒNG DỪNG (blocked contract) ──────────────────────────────────────
    # Ba trạng thái RỜI NGHĨA thay cho "✅ PASS im lặng trên artifact rỗng":
    #   1) errors R1–R7 (liêm chính) → GUARDRAIL FAIL (exit 3).
    #   2) n_adjusted <= 0 (GIÁ TRỊ LÕI RỖNG — chưa tính được cỡ mẫu) → BLOCKED
    #      (exit 2) + khối needs_input máy-đọc-được; KHÔNG bao giờ báo PASS.
    #   3) n_adjusted > 0 + không lỗi R → PASS (exit 0) — đường thành công cũ.
    # SỬA lỗi false-PASS đã xác nhận: trước đây n=0 (thiếu effect size) vẫn ghi
    # guardrail "✅ PASS", làm cả chuỗi tưởng G3 xong rồi kẹt ở G4.
    #
    # SỬA 2026-07-19 (audit vòng 3, D1 — NGHIÊM TRỌNG, xác nhận bằng thực
    # nghiệm chạy thật G3→G4 cho sr_ma/prediction): với sr_ma/prediction/
    # qualitative, effect_size KHÔNG áp dụng (n_adjusted=0 CÓ CHỦ ĐÍCH, kèm
    # formula_used hướng dẫn phương pháp riêng: RIS/TSA, pmsampsize, bão hòa
    # dữ liệu). Test cũ (2026-07-17, test_gate_prediction_design_coverage.py)
    # CÓ CHỦ Ý giữ BLOCKED cho tới khi bác sĩ tự tính N (ngoài hệ thống, theo
    # phương pháp đã hướng dẫn) rồi CHỐT qua `--confirmed-n` — không bỏ hẳn
    # yêu cầu hành động của bác sĩ trước khi khóa SAP (đúng triết lý "liêm
    # chính > tiến độ" của toàn hệ). Vấn đề THẬT không phải "có nên chặn" mà
    # là (a) thông báo SAI ("thiếu effect size" — effect size không hề áp
    # dụng) và (b) `--confirmed-n` TRƯỚC ĐÂY KHÔNG có tác dụng cho 3 thiết kế
    # này (is_empty chỉ nhìn n_adjusted, bỏ qua confirmed_n hoàn toàn — bug
    # thật, khác bản chất so với D1 nhưng phát hiện được khi vá D1). Nay: đã
    # CHỐT --confirmed-n → PASS (dùng N đã chốt); CHƯA chốt → vẫn BLOCKED,
    # nhưng thông báo đúng (xem nhánh needs_input bên dưới).
    # 11/12/2026: biến thể KHÔNG có cỡ mẫu theo sổ biến thể (tổng quan phạm vi) — N = 0 không phải «lõi rỗng chờ
    # người tính»; lý do là của sổ biến thể và người chốt vẫn phải ghi cùng lý do (G3-AUTO-04 · G3-HUMAN-06).
    core_is_empty = (n_adjusted <= 0) and not (
        design_code in N_NOT_APPLICABLE_DESIGNS and (args.confirmed_n is not None or _ly_do_kcm)
    )
    core = GC.core_value("n_adjusted", n_adjusted, is_empty=core_is_empty)
    need = None
    if errors:
        status = f"⚠ {len(errors)} LỖI (R1–R7)"
        exit_code = GC.EXIT_GUARDRAIL_FAIL
    elif core["is_empty"]:
        status = GC.BLOCKED_GUARDRAIL_STR
        exit_code = GC.EXIT_BLOCKED
        cmd = (f'python tools/run_g3_auto.py --study {study} '
               '--effect-size <giá_trị> --effect-type <HR|OR|RR|ARR%|AUC>')
        if design_code in N_NOT_APPLICABLE_DESIGNS:
            # THÊM 2026-07-19 (audit vòng 3, D1 — NGHIÊM TRỌNG): sr_ma/
            # prediction/qualitative KHÔNG dùng effect_size — thông báo
            # "thiếu effect size" ở nhánh dưới SAI hoàn toàn cho 3 thiết kế
            # này. Đúng quy trình: bác sĩ/thống kê viên tự tính N NGOÀI hệ
            # thống theo phương pháp đã hướng dẫn trong artifact (RIS/TSA,
            # pmsampsize, hoặc quy tắc bão hòa dữ liệu), rồi CHỐT qua
            # `--confirmed-n` (cờ có sẵn, trước bản vá này KHÔNG có tác dụng
            # cho 3 thiết kế này — is_empty chỉ nhìn n_adjusted).
            _method_hint = {
                "sr_ma": "Required Information Size (RIS)/TSA — dùng metafor::power hoặc phần mềm TSA (Copenhagen Trial Unit)",
                "prediction": "pmsampsize theo Riley RD et al. BMJ 2020;368:m441 (PMID 32188600)",
                "qualitative": "quy tắc bão hòa dữ liệu (data saturation) — xem nghien-cuu-dinh-tinh",
            }[design_code]
            need = GC.needs_input(
                GC.REASON_MISSING_SAMPLE_SIZE,
                f"G3 (thiết kế `{design_code}`) KHÔNG dùng effect_size/power truyền thống "
                f"— cần bác sĩ/thống kê viên tự tính N theo {_method_hint} (NGOÀI hệ "
                "thống, xem hướng dẫn chi tiết trong artifact A4), rồi chốt qua --confirmed-n. "
                "Hệ KHÔNG tự tính/bịa N cho thiết kế này.",
                f'python tools/run_g3_auto.py --study {study} --confirmed-n <N_đã_tự_tính>',
                must_not_fabricate=["n_adjusted", "confirmed_n"],
                study_meta_patch={"gate_params": {"G3": {
                    "confirmed_n": f"<CẦN BÁC SĨ/THỐNG KÊ VIÊN CẤP — tự tính bằng {_method_hint}>"}}},
            )
        elif effect_val is None:
            need = GC.needs_input(
                GC.REASON_MISSING_EFFECT_SIZE,
                "G3 chưa tính được cỡ mẫu vì THIẾU effect size. Không tìm được "
                "ước lượng hiệu quả từ y văn G0/G1 và bác sĩ chưa cấp. Hệ KHÔNG "
                "bịa effect size để 'đi cho hết' (liêm chính > tiến độ).",
                cmd,
                must_not_fabricate=["effect_size", "PMID"],
                study_meta_patch={"gate_params": {"G3": {
                    "effect_size": "<CẦN BÁC SĨ CẤP — kèm PMID/DOI nguồn hoặc MCID>",
                    "effect_type": "<HR|OR|RR|ARR%|AUC>"}}},
            )
        elif args.hypothesis_type == "equivalence":
            # THÊM 2026-07-24 (vòng lặp kiểm tra-hoàn thiện vòng 15): phân biệt
            # với nhánh else chung chung phía dưới — equivalence KHÔNG phải
            # "tổ hợp thiếu công thức tình cờ", mà là quyết định CÓ CHỦ Ý
            # không tự tính (công thức TOST chưa xác minh đủ chắc bằng ví dụ
            # số công khai — xem formula_used để biết lý do đầy đủ).
            need = GC.needs_input(
                GC.REASON_MISSING_SAMPLE_SIZE,
                "G3 CHƯA tự động hóa cỡ mẫu cho equivalence (TOST) — công thức "
                "closed-form chưa được xác minh bằng ví dụ số cụ thể từ nguồn công "
                "khai (khác non_inferiority, đã xác minh). Dùng phần mềm chuyên "
                "dụng (PASS 'Equivalence Tests', R TOSTER/PowerTOST) theo Chow SC, "
                "Shao J, Wang H. Sample Size Calculations in Clinical Research, "
                "2nd ed., 2008, Chương 3 (tr.86), rồi CHỐT qua --confirmed-n.",
                f'python tools/run_g3_auto.py --study {study} --confirmed-n <N_đã_tự_tính_bằng_PASS/TOSTER>',
                must_not_fabricate=["n_adjusted", "confirmed_n"],
                study_meta_patch={"gate_params": {"G3": {
                    "confirmed_n": "<CẦN BÁC SĨ/THỐNG KÊ VIÊN CẤP — tính bằng PASS/TOSTER theo TOST>"}}},
            )
        elif args.hypothesis_type == "non_inferiority":
            # THÊM 2026-07-24 (cùng vòng): non_inferiority CÓ công thức (đã
            # xác minh) nhưng n_adjusted vẫn có thể =0 nếu thiếu --margin/
            # --effect-size hợp lệ hoặc margin vi phạm ngay ở giá trị kỳ vọng
            # (xem InvalidEffectSizeError trong n_two_proportion_ni()) — thông
            # báo đúng nguyên nhân thay vì "chưa có công thức" (SAI, công thức
            # đã có).
            need = GC.needs_input(
                GC.REASON_MISSING_EFFECT_SIZE,
                f"G3 (non_inferiority) chưa tính được N — kiểm tra lại: {formula_used}",
                f'python tools/run_g3_auto.py --study {study} --effect-size <p_test 0-1> '
                '--hypothesis-type non_inferiority --margin <Δ dương> --p0 <p_control 0-1>',
                must_not_fabricate=["effect_size", "margin"],
                study_meta_patch={"gate_params": {"G3": {
                    "effect_size": "<CẦN BÁC SĨ CẤP — p_test, tỷ lệ kết cục nhóm thử nghiệm>",
                    "margin": "<CẦN BÁC SĨ/HỘI ĐỒNG CẤP — biên Δ có biện minh lâm sàng>",
                    "outcome_direction": "<CẦN — higher_better (tỷ lệ cao là tốt) | lower_better (biến cố bất lợi)>"}}},
            )
        elif design_code == "diagnostic" and not (args.prevalence is not None and 0 < args.prevalence < 1):
            # VÁ 04/10/2026 (G3-04): chẩn đoán cần tỷ lệ hiện mắc để quy số ca bệnh ra tổng N — không mặc định.
            need = GC.needs_input(
                GC.REASON_MISSING_EFFECT_SIZE,
                "G3 (chẩn đoán) chưa tính được N vì THIẾU tỷ lệ hiện mắc trong quần thể tuyển — cần để quy số ca "
                "bệnh (Hanley–McNeil) ra tổng N. Hệ KHÔNG mặc định.",
                f'python tools/run_g3_auto.py --study {study} --effect-size <AUC> --effect-type AUC '
                '--prevalence <p 0-1>',
                must_not_fabricate=["prevalence"],
                study_meta_patch={"gate_params": {"G3": {
                    "prevalence": "<CẦN BÁC SĨ CẤP — tỷ lệ hiện mắc kèm nguồn>",
                    "prevalence_source": "<CẦN PMID/DOI hoặc số liệu cơ sở>"}}},
            )
        elif missing_sd:
            # THÊM 2026-07-06: phân biệt "có MD nhưng thiếu SD" (CÓ công thức,
            # chỉ thiếu 1 tham số) với "tổ hợp chưa có công thức tự động" —
            # thông báo chung chung ở nhánh else phía dưới sẽ SAI (nói "chưa
            # có công thức" trong khi thật ra có, chỉ thiếu SD).
            need = GC.needs_input(
                GC.REASON_MISSING_EFFECT_SIZE,
                f"G3 có MD={effect_val:.2f} (kết cục liên tục) nhưng THIẾU SD "
                "(độ lệch chuẩn) để tính cỡ mẫu. Hệ KHÔNG bịa SD — bác sĩ/thống "
                "kê viên cần cấp SD từ pilot/y văn cùng kết cục (ghi nguồn "
                "PMID/DOI hoặc MCID).",
                f'python tools/run_g3_auto.py --study {study} --effect-size {effect_val} '
                '--effect-type MD --sd <giá_trị>',
                must_not_fabricate=["sd"],
                study_meta_patch={"gate_params": {"G3": {
                    "sd": "<CẦN BÁC SĨ CẤP — kèm PMID/DOI nguồn hoặc MCID>"}}},
            )
        else:
            need = GC.needs_input(
                GC.REASON_MISSING_SAMPLE_SIZE,
                f"G3 có effect size ({effect_type}={effect_val}) nhưng tổ hợp "
                f"thiết kế={design_code} + loại hiệu quả={effect_type} chưa có "
                "công thức tự động (hoặc effect size ngoài miền tính hợp lệ). "
                "Cần thống kê viên chọn công thức/tính thủ công — hệ KHÔNG bịa N.",
                cmd,
                must_not_fabricate=["n_adjusted"],
            )
    else:
        status = "✅ PASS"
        exit_code = GC.EXIT_OK
    print(f"  → Guardrail: {status}")

    print("📄 Bước 6/6: Xuất DOCX...")
    docx_path = out_dir / f"G3_A4_SAMPLE_SIZE_{study}.docx"
    ok = write_docx(artifact, docx_path)
    if ok:
        print(f"  → Lưu: {docx_path}")
    else:
        print("  ⚠ python-docx không có — bỏ qua DOCX")

    # PIN durable: nếu bác sĩ cấp effect size qua CLI → ghi vào study_meta.json để
    # CHẠY LẠI (chỉ với --study) KHÔNG mất input (đóng vòng param-loss ở re-run).
    # SỬA 14/11/2026 (K8): chỉ ghim giá trị NGƯỜI cấp ở CHÍNH lượt này (nguồn «CLI» sau bước lọc truyền-lại ở trên). Bản
    # cũ ghim kèm «dropout»/«p_event» mỗi khi có effect size — kể cả khi effect size lấy lại từ study_meta và dropout/
    # p_event là MẶC ĐỊNH MÁY ⇒ xoá bản ghim đi thì lượt sau lại tự ghi p_event=0,3. Dropout/p_event nay đi qua vòng
    # chung dưới đây như mọi tham số khác (ghim khi và chỉ khi người truyền).
    seed_g3 = {}
    _nguoi_cap_hieu_qua = nguon_tham_so.get("effect_size") == "CLI"
    if args.effect_size is not None and args.effect_type and _nguoi_cap_hieu_qua:
        seed_g3.update({"effect_size": args.effect_size, "effect_type": args.effect_type})
    elif args.effect_size is not None and effect_type == "NI_PROPORTION" and _nguoi_cap_hieu_qua:
        # VÁ 04/10/2026 (soát từng cổng — lộ khi dựng chuỗi tổng hợp): nhánh không-kém-hơn/tương đương dùng --effect-size
        # làm p_test KHÔNG cần --effect-type ⇒ bản cũ không ghim gì ⇒ G3-AUTO-14 («tham số đã ghim») REVIEW mãi.
        seed_g3.update({"effect_size": args.effect_size, "effect_type": "NI_PROPORTION"})
    if args.confirmed_n is not None:
        # Bác sĩ có thể chốt N thực tế TRƯỚC khi effect size sẵn sàng — vẫn ghim
        # riêng để không mất khi chạy lại.
        seed_g3["confirmed_n"] = args.confirmed_n
    # VÁ 04/10/2026 (G3-02/03/09): ghim cả các tham số quyết định khác khi CHÍNH dòng lệnh này cấp (ensure_study_meta chỉ
    # điền khoá còn thiếu — không bao giờ đè bản bác sĩ đã ghim).
    for _ten in ("sd", "hypothesis_type", "margin", "outcome_direction", "precision", "prevalence", "icc",
                 "cluster_size", "cluster_cv", "population_n", "alpha", "power", "p0", "dropout", "p_event"):
        if nguon_tham_so.get(_ten) == "CLI" and getattr(args, _ten) is not None:
            seed_g3["cluster_size_cv" if _ten == "cluster_cv" else _ten] = getattr(args, _ten)
    if seed_g3:
        GC.ensure_study_meta(out_dir, seed={"gate_params": {"G3": seed_g3}})

    cp = {
        "gate": "G3", "study": study, "run_date": run_date,
        "gate_status": ("BLOCKED — CHỜ EFFECT SIZE/CÔNG THỨC"
                        if exit_code == GC.EXIT_BLOCKED else "DRAFT — CHỜ BÁC SĨ XÁC NHẬN"),
        "design_code": design_code, "design_ambiguous": design_ambiguous, "alpha": alpha, "power": power,
        "effect_val": effect_val, "effect_type": effect_type,
        "effect_quality": effect_quality,  # "labeled" (có 95%CI) / "crude" (thô) / None (do bác sĩ cung cấp tay)
        "n_per_group": n_per_group, "n_total": n_total, "n_adjusted": n_adjusted,
        **({"chia_nhom": chia} if chia and n_total else {}),
        "confirmed_n": args.confirmed_n,
        "confirmed_n_adequate": (
            (args.confirmed_n >= n_adjusted) if (args.confirmed_n is not None and n_adjusted > 0) else None
        ),
        "dropout": None if diem_tg else dropout, "formula_used": formula_used, "p_event": p_event,
        **({"dropout_khong_ap_dung": "đơn vị là điểm thời gian của chuỗi tổng hợp — không bù bỏ cuộc"}
           if diem_tg else {}),
        "p0": args.p0,  # lưu tỷ lệ biến cố nhóm chứng → chạy lại KHÔNG mất (fix param recovery)
        "sd": args.sd,  # lưu SD kết cục liên tục (effect_type=MD) → chạy lại KHÔNG mất
        # THÊM 2026-07-24 (vòng lặp kiểm tra-hoàn thiện vòng 16, phát hiện
        # HIGH): hypothesis_type/margin trước đây CHỈ tồn tại trong văn bản
        # .md/.docx — KHÔNG có trong JSON máy đọc được, nên run_g6_auto.py/
        # run_stats_analysis.py không có cách nào biết đề tài là non_
        # inferiority để diễn giải đúng (so cận CI với margin thay vì chỉ
        # p-value kiểu superiority). Ghi vào checkpoint để G6 đọc lại được.
        "hypothesis_type": args.hypothesis_type,
        "margin": args.margin,
        # VÁ 04/10/2026 (soát từng cổng G3-01/02/04/08): đủ tham số để cổng kiểm số học và tầng sau đọc lại.
        "outcome_direction": args.outcome_direction,
        "precision": precision if effect_type == "PREVALENCE" else None,
        "prevalence": args.prevalence,
        "n_benh": n_benh,
        "n_khong_benh": n_khong_benh,
        "icc": args.icc,
        "cluster_size": args.cluster_size,
        **({"cluster_cv": args.cluster_cv} if args.cluster_cv is not None else {}),
        "design_effect": round(design_effect, 6) if design_effect is not None else None,
        # 23/11/2026: bệnh–chứng ghép cặp cá thể (Dupont 1988) — M và φ để cổng kiểm số học (N = số ca × (1 + M))
        **({"ghep_ca_the": {"so_chung_moi_ca": ghep_ca_the.get("so_chung"), "phi": ghep_ca_the.get("phi"),
                            **({"tu_doi_chung": ghep_ca_the["tu_doi_chung"]} if ghep_ca_the.get("tu_doi_chung")
                               else {}), "cong_thuc": NGUON_DUPONT}} if ghep_ca_the else {}),
        "n_total_truoc_de": n_total_truoc_de,
        "n_clusters": n_clusters,
        # 04/12/2026: N theo bộ tính của biến thể thiết kế G1 (cổng G3-AUTO-04 tính lại SỐNG và đối chiếu)
        **({"bien_the_co_mau": bien_the_g3["ket_qua"]} if bien_the_g3 else {}),
        **({"luc_muc_tieu_phu": luc_phu} if luc_phu is not None else {}),
        **({"kich_ban_muc_tieu_phu": kich_ban_phu} if kich_ban_phu is not None else {}),
        "population_n": args.population_n,
        "nguon_tham_so": nguon_tham_so,
        # K8 (14/11/2026): tham số đang dùng MẶC ĐỊNH MÁY (không phải quyết định PI) — đọc nhanh, không cần dò nhãn.
        "tham_so_mac_dinh_may": sorted(k for k, v in nguon_tham_so.items() if str(v or "").startswith("mặc định")),
        "nguon_hieu_qua": nguon_hieu_qua,
        "guardrail": status,
        "core_value": core,
        "pending_doctor_actions": [
            "Xác nhận effect size (PMID/DOI từ y văn/pilot study)",
            ("Xác nhận độ lệch chuẩn sai số và tự tương quan ρ của chuỗi" if diem_tg
             else "Xác nhận tỷ lệ bỏ cuộc dự kiến"),
            "Xác nhận tỷ lệ biến cố nền (với log-rank)",
            "Copy khối cỡ mẫu vào đề cương",
        ] + (
            ["🔴 Effect size dùng để tính N là loại THÔ (không có 95%CI từ abstract) — "
             "PHẢI đọc toàn văn PMID xác nhận trước khi khóa cỡ mẫu (G4)"]
            if effect_quality == "crude" else []
        ),
    }
    if ris_khoi is not None:
        cp["ris"] = ris_khoi
    if design_code in N_NOT_APPLICABLE_DESIGNS:
        # 22/11/2026: thiết kế không dùng công thức lực mẫu ⇒ KHÔNG ghi số MẶC ĐỊNH MÁY (0,8 · 0,3) như thể là tham số
        # của đề tài — tầng sau đọc checkpoint sẽ tưởng là quyết định của người.
        for _k in ("power", "p0", "p_event"):
            if str(nguon_tham_so.get(_k) or "").startswith("mặc định"):
                cp[_k] = None
                nguon_tham_so[_k] = "không áp dụng — thiết kế không dùng công thức lực mẫu"
        cp["tham_so_mac_dinh_may"] = sorted(k for k, v in nguon_tham_so.items()
                                            if str(v or "").startswith("mặc định"))
    elif effect_type == "MD":
        # 06/12/2026 (giả lập trọn vòng đo lặp — M1 phương án b): kết cục LIÊN TỤC — công thức hiệu trung bình (và bộ
        # tính đo lặp Heo & Leon) không dùng tỷ lệ biến cố ⇒ không ghi p0/p_event MẶC ĐỊNH MÁY 0,3 vào checkpoint: SAP §12
        # in nguyên văn hai dòng «Tỷ lệ biến cố … 0,3» như tham số của đề tài có kết cục huyết áp. Người đã khai (CLI/
        # study_meta) thì giữ nguyên — chỉ bỏ số máy tự điền.
        for _k in ("p0", "p_event"):
            if str(nguon_tham_so.get(_k) or "").startswith("mặc định"):
                cp[_k] = None
                nguon_tham_so[_k] = "không áp dụng — kết cục liên tục (MD) không dùng tỷ lệ biến cố"
        cp["tham_so_mac_dinh_may"] = sorted(k for k, v in nguon_tham_so.items()
                                            if str(v or "").startswith("mặc định"))
    if need is not None:
        cp["needs_input"] = need
    cp_path = out_dir / "G3_checkpoint.json"
    PF.ghi_checkpoint_moc_doc_dau_vao(cp_path, json.dumps(cp, ensure_ascii=False, indent=2), moc_doc_dau_vao)
    print("💾 Ghi checkpoint G3...")
    print(f"  → Lưu: {cp_path}")
    # ── HỢP ĐỒNG CHẤT LƯỢNG G3 ────────────────────────────────────────────
    # THÊM 2026-07-28: guardrail_check() ở trên chỉ soi VĂN BẢN do
    # generate_artifact() vừa sinh, nên phần lớn luật của nó là tự đúng (xem
    # docstring tools/g3_quality_gate.py). Lớp này kiểm CON SỐ và NGUỒN, rồi
    # tách bạch "máy đã tính được N" với "thống kê viên/chủ nhiệm đã xác nhận
    # từng giả định".
    #
    # ĐỔI QUY TRÌNH 2026-08-30 — BÁC SĨ ĐÃ QUYẾT «nâng G3 thành chặn cứng»
    # (trả lời AskUserQuestion, đợt «hoàn thiện cho xanh»; ghi chú cũ ở đây
    # từng CỐ Ý không đổi mã thoát và để ngỏ đúng quyết định này cho bác sĩ).
    # Luật mới, hẹp có chủ ý:
    # - quality BLOCKED (một tiêu chí tự động BLOCK — mâu thuẫn cứng như
    #   NI/equivalence không có biên Δ) ⇒ một lượt lẽ ra EXIT_OK KHÔNG được
    #   báo thành công nữa: nâng lên EXIT_GUARDRAIL_FAIL (3, mã đã có sẵn
    #   trong hợp đồng — không phát minh mã mới, consumer khỏi đổi).
    # - exit_code đã là 2/3 thì giữ nguyên: pipeline vốn đã dừng, đổi 2→3 chỉ
    #   làm sai NGHĨA (2 = chờ input đời thực, không phải vi phạm).
    # - DRAFT_NEEDS_HUMAN_PARAMETERS / DRAFT_READY... giữ mã cũ — đó là kết
    #   quả ĐÚNG của lượt tự động đầu tiên, không phải lỗi.
    # - Fail-closed cả khi CHÍNH lớp chấm crash: từ khi cổng này gánh việc
    #   chặn, một exception nuốt im lặng là fail-open kiểu BH27 (cổng "đạt"
    #   vì chưa hề chạy tới luật cần chạy) — lượt EXIT_OK cũng phải nâng 3.
    quality = None
    quality_eval_error = None
    try:
        quality = G3Q.evaluate_study(study, out_dir, write=True)
    except Exception as exc:  # noqa: BLE001 - fail-closed, không nuốt im lặng
        quality_eval_error = exc
        print(f"  ⚠️ Không chấm được hợp đồng chất lượng G3: {exc}")
    if exit_code == GC.EXIT_BLOCKED:
        print(f"\n🚧 G3 DỪNG — {study} (cần input đời thực, hệ KHÔNG tự vượt)")
        print(f"  → {GC.blocked_detail(cp)}")
    else:
        print(f"\n✅ G3 TÍNH XONG — {study} (công thức đã chạy; CHƯA phải 'đạt cổng')")
        print(f"  Tổng {n_total} điểm thời gian (không bù bỏ cuộc)" if diem_tg else
              f"  {_ke_n(chia, n_total, n_adjusted, design_code) if chia else f'N tổng: {n_total}'} "
              f"(dự phòng {CMBT.phan_tram(dropout)})")
        print(f"  Alpha: {alpha}, Power: {CMBT.phan_tram(power)}, {effect_type}: {effect_val}")
    print(f"  → Guardrail: {status}")
    if quality:
        pending = [
            row for row in quality["automatic_criteria"] + quality["human_criteria"]
            if row["status"] != "PASS"
        ]
        print(f"  🧭 Hợp đồng chất lượng G3: {quality['status']} "
              f"({len(pending)} mục chưa đạt)")
        for row in pending[:5]:
            print(f"      {row['status']:6} {row['id']} — {row['label']}")
        if len(pending) > 5:
            print(f"      … và {len(pending) - 5} mục nữa — xem G3_QUALITY_REPORT.md")
    # Phán quyết CUỐI của luật chặn cứng — in sau cùng để không bị dòng
    # "✅ G3 TÍNH XONG" phía trên gây hiểu nhầm là đã qua.
    if exit_code == GC.EXIT_OK:
        if quality is not None and quality.get("status") == G3Q.STATUS_BLOCKED:
            exit_code = GC.EXIT_GUARDRAIL_FAIL
            print(
                "\n⛔ HỢP ĐỒNG CHẤT LƯỢNG G3: BLOCKED — chặn cứng theo quyết "
                "định bác sĩ 30/08/2026 (mã thoát 3). Xem G3_QUALITY_REPORT.md."
            )
        elif quality is None:
            exit_code = GC.EXIT_GUARDRAIL_FAIL
            print(
                "\n⛔ Lớp chấm chất lượng G3 KHÔNG chạy được "
                f"({quality_eval_error}) — fail-closed, không báo thành công "
                "khi luật chưa hề chạy (mã thoát 3)."
            )
    return exit_code

if __name__ == "__main__":
    import moi_truong_venv as _MV  # bảo đảm Python đủ thư viện: thiếu ⇒ chạy lại bằng ~/.ebm-venv (18/11/2026)
    _MV.dam_bao_moi_truong(__file__)
    raise SystemExit(main() or 0)
