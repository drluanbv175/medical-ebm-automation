#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""mo_hinh_mr.py — NGẪU NHIÊN MENDEL HAI MẪU (two-sample Mendelian randomization) trên THỐNG KÊ TÓM TẮT GWAS.

Vì sao (10/12/2026, YC-06 — biến thể `mendelian_randomization` chưa có kịch bản trọn vòng): sổ biến thể có bộ tính cỡ
mẫu Brion 2013 (G3) và tiêu chí STROBE-MR 2021 (K17) nhưng G6 không có đường chạy — SAP khai «IVW + MR-Egger + trung vị
có trọng số» thì máy không phân tích được, nên đề tài ngẫu nhiên Mendel không bao giờ đi hết G6 → G10.

Dữ liệu: MỘT dòng mỗi biến thể di truyền (SNP) — hệ số liên quan SNP–phơi nhiễm (beta_x, se_x) lấy từ GWAS phơi nhiễm và
SNP–kết cục (beta_y, se_y) từ GWAS kết cục (mẫu KHÔNG chồng lấn), cùng alen hiệu ứng (đã hài hoà alen trước khi khoá dữ
liệu — bộ máy không tự lật alen). Đơn vị: beta_x theo đơn vị phơi nhiễm mỗi alen (vd ĐLC BMI), beta_y theo đơn vị
kết cục mỗi alen (vd mmHg) ⇒ ước lượng nhân quả theo đơn vị kết cục trên MỘT đơn vị phơi nhiễm.

(1) Tỷ số Wald từng SNP: β_j = β_Yj/β_Xj, sai số chuẩn bậc nhất σ_Yj/|β_Xj|; thống kê F từng SNP (β_Xj/σ_Xj)², cảnh báo
    khi F < 10 theo quy ước (Burgess & Thompson 2011 lưu ý ngưỡng này không bảo đảm hết chệch công cụ yếu; mẫu phơi
    nhiễm độc lập mẫu kết cục ⇒ chệch về 0 — Pierce & Burgess 2013).
(2) IVW (Burgess 2013): β = Σ β_Xj β_Yj σ_Yj⁻² / Σ β_Xj² σ_Yj⁻²; sai số chuẩn tác động ngẫu nhiên NHÂN TÍNH = sai số cố
    định × max(1; √(Q/(J − 1))) (quy ước TwoSampleMR — Hemani 2018: không cho sai số nhỏ hơn mô hình cố định); KTC và p
    theo phân phối chuẩn. Q Cochran (J − 1 bậc tự do) và I² của tính không đồng nhất giữa các tỷ số Wald.
(3) MR-Egger (Bowden 2015): định hướng mọi SNP để β_Xj > 0 (lật dấu cả β_Yj), hồi quy có trọng số σ_Yj⁻² của β_Yj theo
    β_Xj CÓ hệ số chặn; sai số chuẩn = sai số bình phương tối thiểu có trọng số chuẩn hoá theo σ̂ phần dư, chia
    min(1; σ̂) (quy ước TwoSampleMR); KTC và p theo t với J − 2 bậc tự do. Hệ số chặn ≠ 0 ⇒ đa hiệu có hướng. Q′ Rücker
    (J − 2 bậc tự do) và I²GX (Bowden 2016 IJE — đánh giá giả định NOME; tính trên |β_Xj|/σ_Yj với sai số σ_Xj/σ_Yj như
    TwoSampleMR); I²GX < 0,9 ⇒ cảnh báo MR-Egger bị pha loãng về 0.
(4) Trung vị có trọng số (Bowden 2016 Genet Epidemiol): trọng số bậc nhất β_Xj²/σ_Yj², xếp tỷ số Wald tăng dần, phân vị
    tích luỹ s_j = (Σ_{k≤j} w_k − w_j/2)/Σw, nội suy tuyến tính tại 0,5. Sai số chuẩn bằng bootstrap THAM SỐ (rút β_Xj ~
    N(β_Xj; σ_Xj), β_Yj ~ N(β_Yj; σ_Yj), giữ trọng số gốc — như mã của bài và TwoSampleMR), số lần và hạt giống khai ở
    SAP §10; KTC và p theo phân phối chuẩn. Sai số Monte Carlo ⇒ kiểm chéo R/SPSS chỉ so ƯỚC LƯỢNG ĐIỂM của trung vị.

Từ chối (TuChoi — không đoán): ô không phải số; σ ≤ 0; β_Xj = 0 (tỷ số Wald không xác định); dưới 3 SNP (MR-Egger cần
J − 2 ≥ 1 bậc tự do); mã SNP trùng (một biến thể hai lần — chưa loại mất cân bằng liên kết hay nhập trùng).

Ngoài phạm vi: một mẫu (dữ liệu cá thể — 2SLS); hiệu chỉnh chồng lấn mẫu; MR-PRESSO, mode-based; MR đa biến; kết cục nhị
phân trên thang log-odds vẫn chạy được nhưng diễn giải OR là việc của người viết. Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import math
import random
from statistics import NormalDist
from typing import Any, Dict, List, Optional, Sequence

NGUON = [
    "Burgess S, Butterworth A, Thompson SG. Genet Epidemiol 2013;37:658-65 (PMID 24114802, doi:10.1002/gepi.21758) — "
    "IVW từ thống kê tóm tắt",
    "Bowden J, Davey Smith G, Burgess S. Int J Epidemiol 2015;44:512-25 (PMID 26050253, doi:10.1093/ije/dyv080) — "
    "MR-Egger",
    "Bowden J và cs. Genet Epidemiol 2016;40:304-14 (PMID 27061298, doi:10.1002/gepi.21965) — trung vị có trọng số",
    "Bowden J và cs. Int J Epidemiol 2016;45:1961-74 (PMID 27616674, doi:10.1093/ije/dyw220) — I²GX (giả định NOME)",
    "Burgess S, Thompson SG. Int J Epidemiol 2011;40:755-64 (PMID 21414999, doi:10.1093/ije/dyr036) — công cụ yếu, "
    "thống kê F",
    "Hemani G và cs. eLife 2018;7:e34408 (PMID 29846171, doi:10.7554/eLife.34408) — quy ước sai số chuẩn của "
    "TwoSampleMR",
    "Pierce BL, Burgess S. Am J Epidemiol 2013;178:1177-84 (PMID 23863760, doi:10.1093/aje/kwt084) — công cụ yếu "
    "trong thiết kế hai mẫu chệch về 0",
]
#: ngưỡng quy ước F ≥ 10 của thống kê F từng SNP — Burgess & Thompson 2011 (PMID 21414999) lưu ý ngưỡng này KHÔNG bảo
#: đảm hết chệch công cụ yếu: dùng để cảnh báo, không để chọn SNP sau khi xem dữ liệu
NGUONG_F = 10  # số nguyên: tóm tắt G6 ghi «10», bản thảo chép nguyên văn (không «10.0» — Q4)
#: I²GX dưới ngưỡng ⇒ MR-Egger pha loãng về 0 (Bowden 2016 IJE)
NGUONG_I2GX = 0.9
#: bootstrap trung vị có trọng số — mặc định khi đặc tả không khai (SAP §10 khai thì dùng số của SAP)
SO_LAN_BOOT, HAT_GIONG = 1000, 20261210
Z = NormalDist().inv_cdf(0.975)


class TuChoi(RuntimeError):
    """Dữ liệu/đặc tả không phân tích được đúng phương pháp — dừng, không đoán."""


def _vn(x: float, n: int = 3) -> str:
    return f"{x:.{n}f}".replace(".", ",")


def _so(v: Any, ten: str, i: int) -> float:
    try:
        x = float(v)
    except (TypeError, ValueError) as e:
        raise TuChoi(f"ngẫu nhiên Mendel — dòng {i}: «{ten}» = {v!r} không phải số") from e
    if not math.isfinite(x):
        raise TuChoi(f"ngẫu nhiên Mendel — dòng {i}: «{ten}» không hữu hạn")
    return x


def _p_chuan(z: float) -> float:
    return 2 * NormalDist().cdf(-abs(z))


def _p_t(t: float, df: int) -> float:
    from scipy import stats  # noqa: PLC0415

    return float(2 * stats.t.sf(abs(t), df))


def _q_t(df: int) -> float:
    from scipy import stats  # noqa: PLC0415

    return float(stats.t.ppf(0.975, df))


def _p_chi2(q: float, df: int) -> float:
    from scipy import stats  # noqa: PLC0415

    return float(stats.chi2.sf(q, df))


def ivw(bx: Sequence[float], by: Sequence[float], sy: Sequence[float]) -> Dict[str, Any]:
    """IVW tác động ngẫu nhiên nhân tính (sàn = cố định)."""
    swxx = sum(x * x / s ** 2 for x, s in zip(bx, sy))
    b = sum(x * y / s ** 2 for x, y, s in zip(bx, by, sy)) / swxx
    se_cd = 1 / math.sqrt(swxx)
    q = sum((y - b * x) ** 2 / s ** 2 for x, y, s in zip(bx, by, sy))
    df = len(bx) - 1
    phi = q / df
    se = se_cd * max(1.0, math.sqrt(phi))
    return {"beta": b, "se": se, "ci_95": [b - Z * se, b + Z * se], "p": _p_chuan(b / se), "se_co_dinh": se_cd,
            "q": q, "df": df, "p_q": _p_chi2(q, df), "phi": phi, "i2_pct": max(0.0, (q - df) / q) * 100 if q else 0.0}


def _isq(y: Sequence[float], s: Sequence[float]) -> float:
    """I² của Higgins trên (y, s) — hàm Isq của TwoSampleMR; cắt dưới ở 0."""
    w = [1 / v ** 2 for v in s]
    mu = sum(a * b for a, b in zip(w, y)) / sum(w)
    q = sum(a * (b - mu) ** 2 for a, b in zip(w, y))
    return max(0.0, (q - (len(y) - 1)) / q) if q > 0 else 0.0


def egger(bx: Sequence[float], sx: Sequence[float], by: Sequence[float], sy: Sequence[float]) -> Dict[str, Any]:
    """MR-Egger định hướng (β_X > 0), hồi quy có trọng số σ_Y⁻² có hệ số chặn."""
    dau = [1.0 if x > 0 else -1.0 for x in bx]
    x = [abs(v) for v in bx]
    y = [b * d for b, d in zip(by, dau)]
    w = [1 / s ** 2 for s in sy]
    sw, sx_ = sum(w), sum(a * b for a, b in zip(w, x))
    sy_, sxx = sum(a * b for a, b in zip(w, y)), sum(a * b * b for a, b in zip(w, x))
    sxy = sum(a * b * c for a, b, c in zip(w, x, y))
    d = sw * sxx - sx_ ** 2
    if d <= 0:
        raise TuChoi("ngẫu nhiên Mendel — MR-Egger: mọi |β_X| bằng nhau, độ dốc không xác định")
    doc = (sw * sxy - sx_ * sy_) / d
    chan = (sxx * sy_ - sx_ * sxy) / d
    rss = sum(a * (c - chan - doc * b) ** 2 for a, b, c in zip(w, x, y))
    df = len(x) - 2
    sigma = math.sqrt(rss / df)
    he = max(1.0, sigma)
    se, se_chan = math.sqrt(sw / d) * he, math.sqrt(sxx / d) * he
    t = _q_t(df)
    return {"beta": doc, "se": se, "ci_95": [doc - t * se, doc + t * se], "p": _p_t(doc / se, df),
            "chan": chan, "se_chan": se_chan, "ci_95_chan": [chan - t * se_chan, chan + t * se_chan],
            "p_chan": _p_t(chan / se_chan, df), "q_rucker": rss, "df": df, "p_q_rucker": _p_chi2(rss, df),
            "sigma": sigma, "i2_gx": _isq([a / s for a, s in zip(x, sy)], [a / s for a, s in zip(sx, sy)])}


def trung_vi_co_trong_so(ty_so: Sequence[float], trong_so: Sequence[float]) -> float:
    """Trung vị có trọng số Bowden 2016 (nội suy tuyến tính tại phân vị tích luỹ 0,5)."""
    thu_tu = sorted(range(len(ty_so)), key=lambda i: ty_so[i])
    b = [ty_so[i] for i in thu_tu]
    w = [trong_so[i] for i in thu_tu]
    tong = sum(w)
    cum, s = 0.0, []
    for v in w:
        cum += v
        s.append((cum - 0.5 * v) / tong)
    duoi = max((i for i, v in enumerate(s) if v < 0.5), default=None)
    if duoi is None:
        return b[0]
    if duoi == len(b) - 1:
        return b[-1]
    return b[duoi] + (b[duoi + 1] - b[duoi]) * (0.5 - s[duoi]) / (s[duoi + 1] - s[duoi])


def trung_vi(bx: Sequence[float], sx: Sequence[float], by: Sequence[float], sy: Sequence[float], so_lan: int,
             hat_giong: int) -> Dict[str, Any]:
    ty = [y / x for x, y in zip(bx, by)]
    w = [x * x / s ** 2 for x, s in zip(bx, sy)]
    b = trung_vi_co_trong_so(ty, w)
    rng = random.Random(hat_giong)
    mau = []
    for _ in range(so_lan):
        tyb = [rng.gauss(y, t) / rng.gauss(x, s) for x, s, y, t in zip(bx, sx, by, sy)]
        mau.append(trung_vi_co_trong_so(tyb, w))
    tb = sum(mau) / so_lan
    se = math.sqrt(sum((m - tb) ** 2 for m in mau) / (so_lan - 1))
    return {"beta": b, "se": se, "ci_95": [b - Z * se, b + Z * se], "p": _p_chuan(b / se),
            "so_lan_bootstrap": so_lan, "hat_giong": hat_giong,
            "cach_tinh_se": "bootstrap tham số (β_X, β_Y ~ chuẩn), giữ trọng số gốc — sai số Monte Carlo"}


def phan_tich(hang: List[Dict[str, Any]], snp: str, beta_x: str, se_x: str, beta_y: str, se_y: str, *,
              so_lan_bootstrap: Any = None, hat_giong: Any = None, eaf: Optional[str] = None) -> Dict[str, Any]:
    """MR hai mẫu trên `hang` (mỗi dòng một SNP, alen đã hài hoà). Lỗi đặc tả/dữ liệu ⇒ TuChoi."""
    ma, bx, sx, by, sy, tan_so = [], [], [], [], [], []
    for i, h in enumerate(hang, 1):
        m = str(h.get(snp) or "").strip()
        if not m:
            raise TuChoi(f"ngẫu nhiên Mendel — dòng {i}: thiếu mã SNP («{snp}»)")
        ma.append(m)
        bx.append(_so(h.get(beta_x), beta_x, i))
        sx.append(_so(h.get(se_x), se_x, i))
        by.append(_so(h.get(beta_y), beta_y, i))
        sy.append(_so(h.get(se_y), se_y, i))
        if eaf:
            tan_so.append(_so(h.get(eaf), eaf, i))
        if sx[-1] <= 0 or sy[-1] <= 0:
            raise TuChoi(f"ngẫu nhiên Mendel — dòng {i} ({m}): sai số chuẩn phải > 0")
        if bx[-1] == 0:
            raise TuChoi(f"ngẫu nhiên Mendel — dòng {i} ({m}): β_X = 0 — tỷ số Wald không xác định")
    if len(set(ma)) != len(ma):
        trung = sorted({x for x in ma if ma.count(x) > 1})
        raise TuChoi(f"ngẫu nhiên Mendel — mã SNP trùng: {', '.join(trung[:5])} (chưa loại mất cân bằng liên kết hay "
                     "nhập trùng)")
    j = len(ma)
    if j < 3:
        raise TuChoi(f"ngẫu nhiên Mendel — cần ≥ 3 SNP cho IVW + MR-Egger + trung vị có trọng số (đang có {j})")
    try:
        so_lan = int(so_lan_bootstrap) if so_lan_bootstrap not in (None, "") else SO_LAN_BOOT
        hg = int(hat_giong) if hat_giong not in (None, "") else HAT_GIONG
    except (TypeError, ValueError) as e:
        raise TuChoi(f"ngẫu nhiên Mendel — số lần bootstrap/hạt giống phải là số nguyên ({e})") from e
    if so_lan < 100:
        raise TuChoi(f"ngẫu nhiên Mendel — bootstrap trung vị cần ≥ 100 lần (đang là {so_lan})")
    f = [(x / s) ** 2 for x, s in zip(bx, sx)]
    kq_ivw = ivw(bx, by, sy)
    kq_eg = egger(bx, sx, by, sy)
    kq_wm = trung_vi(bx, sx, by, sy, so_lan, hg)
    w_ivw = [x * x / s ** 2 for x, s in zip(bx, sy)]
    tw = sum(w_ivw)
    canh_bao: List[str] = []
    yeu = sum(1 for v in f if v < NGUONG_F)
    if yeu:
        canh_bao.append(f"{yeu}/{j} SNP có F < {NGUONG_F:g} (công cụ yếu): khi mẫu phơi nhiễm và mẫu kết cục không "
                        "chồng lấn, ước lượng chệch về 0 (Pierce & Burgess 2013)")
    if kq_eg["i2_gx"] < NGUONG_I2GX:
        canh_bao.append(f"I²GX = {_vn(kq_eg['i2_gx'], 3)} < {_vn(NGUONG_I2GX, 1)}: MR-Egger bị pha loãng về 0 (vi "
                        "phạm NOME — Bowden 2016) — diễn giải độ dốc MR-Egger thận trọng")
    if kq_eg["p_chan"] < 0.05:
        canh_bao.append(f"hệ số chặn MR-Egger khác 0 (p = {_vn(kq_eg['p_chan'], 4)}) — có dấu hiệu đa hiệu có hướng, "
                        "IVW có thể chệch")
    tung = [{"snp": m, "beta_x": x, "se_x": s, "beta_y": y, "se_y": t, "ty_so_wald": y / x, "se_ty_so": t / abs(x),
             "f": fv, "trong_so_ivw_pct": 100 * w / tw}
            for m, x, s, y, t, fv, w in zip(ma, bx, sx, by, sy, f, w_ivw)]
    ra: Dict[str, Any] = {
        "cot": {"snp": snp, "beta_x": beta_x, "se_x": se_x, "beta_y": beta_y, "se_y": se_y, "eaf": eaf},
        "n_snp": j, "ivw": kq_ivw, "egger": kq_eg, "trung_vi": kq_wm,
        "f": {"tb": sum(f) / j, "min": min(f), "max": max(f), "so_duoi_10": yeu},
        "tung_snp": tung, "nguon": list(NGUON), "canh_bao": canh_bao,
        # ngưỡng đánh giá giả định — ghi vào kết quả để bản thảo chép nguyên văn (không gõ số ngoài tóm tắt G6)
        "nguong": {"f": NGUONG_F, "i2_gx": NGUONG_I2GX},
        "phuong_phap": ("ngẫu nhiên Mendel hai mẫu trên thống kê tóm tắt: IVW tác động ngẫu nhiên nhân tính (phân tích "
                        "chính); MR-Egger định hướng (hệ số chặn = đa hiệu có hướng) và trung vị có trọng số "
                        f"(bootstrap {so_lan} lần, hạt giống {hg}) là phân tích bổ sung dưới giả định khác về đa hiệu; "
                        "F từng SNP, Q Cochran/Rücker, I²GX đánh giá giả định")}
    if eaf:
        # tỷ lệ phương sai phơi nhiễm do công cụ giải thích khi β_X theo ĐLC phơi nhiễm: R² ≈ Σ 2·p(1 − p)·β_X²
        ra["r2_cong_cu"] = sum(2 * p * (1 - p) * x * x for p, x in zip(tan_so, bx))
    return ra


def cau_thiet_lap(kq: Dict[str, Any]) -> str:
    """Thiết lập THỰC chạy của phép ước lượng, viết cho mục Phương pháp (STROBE-MR 2021 mục 9a)."""
    tv = kq.get("trung_vi") or {}
    if not tv.get("so_lan_bootstrap"):
        return ""
    return ("thiết lập: sai số chuẩn IVW không nhỏ hơn của mô hình tác động cố định; sai số chuẩn của trung vị có "
            f"trọng số lấy từ {tv['so_lan_bootstrap']} lần bootstrap tham số, "
            f"hạt giống ngẫu nhiên {tv.get('hat_giong')}")


def so_doi_chieu(kq: Dict[str, Any]) -> Dict[str, float]:
    """Đại lượng đối chiếu với R/SPSS (số Python thuần, cùng tên khoá với kịch bản R và tệp CSV của SPSS). Sai số chuẩn
    bootstrap của trung vị là Monte Carlo ⇒ không so (mỗi phần mềm một bộ sinh số)."""
    i, e = kq["ivw"], kq["egger"]
    return {"n_snp": int(kq["n_snp"]), "ivw_beta": float(i["beta"]), "ivw_se": float(i["se"]),
            "ivw_se_co_dinh": float(i["se_co_dinh"]), "ivw_p": float(i["p"]), "ivw_q": float(i["q"]),
            "ivw_p_q": float(i["p_q"]), "egger_beta": float(e["beta"]), "egger_se": float(e["se"]),
            "egger_p": float(e["p"]), "egger_chan": float(e["chan"]), "egger_se_chan": float(e["se_chan"]),
            "egger_p_chan": float(e["p_chan"]), "egger_q": float(e["q_rucker"]), "i2_gx": float(e["i2_gx"]),
            "wm_beta": float(kq["trung_vi"]["beta"]), "f_tb": float(kq["f"]["tb"]), "f_min": float(kq["f"]["min"])}


def ten_khoa_doi_chieu(ts: Dict[str, Any]) -> Sequence[str]:  # noqa: ARG001 — cùng chữ ký các bộ máy khác
    return ("n_snp", "ivw_beta", "ivw_se", "ivw_se_co_dinh", "ivw_p", "ivw_q", "ivw_p_q", "egger_beta", "egger_se",
            "egger_p", "egger_chan", "egger_se_chan", "egger_p_chan", "egger_q", "i2_gx", "wm_beta", "f_tb", "f_min")


# ─────────────────────────────── kịch bản R (base R, không gói) ───────────────────────────────
def kich_ban_r(ts: Dict[str, Any]) -> str:
    """Thân kịch bản R (sau phần đầu chung đọc `df` và hàm `ghi`) — mã ĐỘC LẬP với Python, cùng định nghĩa; hồi quy qua
    `lm` có trọng số (IVW không hệ số chặn, MR-Egger có hệ số chặn) như TwoSampleMR."""
    so_lan = int(ts.get("so_lan_bootstrap") or SO_LAN_BOOT)
    hg = int(ts.get("hat_giong") or HAT_GIONG)
    dong = [f'bx <- as.numeric(df[["{ts["beta_x"]}"]]); sx <- as.numeric(df[["{ts["se_x"]}"]])',
            f'by <- as.numeric(df[["{ts["beta_y"]}"]]); sy <- as.numeric(df[["{ts["se_y"]}"]]); J <- length(bx)',
            'ghi("n_snp", J)',
            '# IVW: lm không hệ số chặn, trọng số 1/sy^2; SE nhân tính sàn cố định (chia min(1, sigma))',
            'm <- summary(lm(by ~ bx - 1, weights = sy^-2)); b <- m$coefficients[1, 1]',
            'se_cd <- m$coefficients[1, 2] / m$sigma; se <- m$coefficients[1, 2] / min(1, m$sigma)',
            'q <- sum(((by - b * bx) / sy)^2)',
            'ghi("ivw_beta", b); ghi("ivw_se", se); ghi("ivw_se_co_dinh", se_cd)',
            'ghi("ivw_p", 2 * pnorm(-abs(b / se)))',
            'ghi("ivw_q", q); ghi("ivw_p_q", pchisq(q, J - 1, lower.tail = FALSE))',
            '# MR-Egger định hướng',
            'x <- abs(bx); y <- by * sign(bx)',
            'e <- summary(lm(y ~ x, weights = sy^-2)); k <- min(1, e$sigma)',
            'ghi("egger_beta", e$coefficients[2, 1]); ghi("egger_se", e$coefficients[2, 2] / k)',
            'ghi("egger_p", 2 * pt(-abs(e$coefficients[2, 1] / (e$coefficients[2, 2] / k)), J - 2))',
            'ghi("egger_chan", e$coefficients[1, 1]); ghi("egger_se_chan", e$coefficients[1, 2] / k)',
            'ghi("egger_p_chan", 2 * pt(-abs(e$coefficients[1, 1] / (e$coefficients[1, 2] / k)), J - 2))',
            'ghi("egger_q", sum(((y - e$coefficients[1, 1] - e$coefficients[2, 1] * x) / sy)^2))',
            'isq <- function(yy, ss) { w <- 1 / ss^2; mu <- sum(w * yy) / sum(w); Q <- sum(w * (yy - mu)^2); '
            'max(0, (Q - (length(yy) - 1)) / Q) }',
            'ghi("i2_gx", isq(abs(bx) / sy, sx / sy))',
            '# trung vị có trọng số (Bowden 2016), trọng số bậc nhất bx^2/sy^2',
            'wmed <- function(bi, w) { o <- order(bi); bi <- bi[o]; w <- w[o]; s <- (cumsum(w) - 0.5 * w) / sum(w); '
            'd <- which(s < 0.5); if (length(d) == 0) return(bi[1]); d <- max(d); if (d == length(bi)) '
            'return(bi[d]); bi[d] + (bi[d + 1] - bi[d]) * (0.5 - s[d]) / (s[d + 1] - s[d]) }',
            'w <- bx^2 / sy^2; ghi("wm_beta", wmed(by / bx, w))',
            f'set.seed({hg}); bt <- replicate({so_lan}, wmed(rnorm(J, by, sy) / rnorm(J, bx, sx), w))',
            'cat("SE bootstrap trung vi (R, Monte Carlo — khong so) =", sd(bt), "\\n")',
            'f <- (bx / sx)^2; ghi("f_tb", mean(f)); ghi("f_min", min(f))']
    return "\n".join(dong) + "\n"


# ─────────────────────────────── kịch bản SPSS (dạng đóng qua AGGREGATE) ───────────────────────────────
def kich_ban_spss(ts: Dict[str, Any], ra_csv: str) -> List[str]:
    """Thân cú pháp SPSS (sau GET DATA chung) — mỗi dòng một SNP; IVW/MR-Egger bằng tổng có trọng số dạng đóng (cùng
    nghiệm bình phương tối thiểu có trọng số), trung vị có trọng số bằng SORT + CREATE CSUM + LAG. Số đối chiếu ghi CSV
    cùng tên khoá với `so_doi_chieu` (trừ sai số chuẩn bootstrap — Monte Carlo)."""
    bx, sx, by, sy = ts["beta_x"], ts["se_x"], ts["beta_y"], ts["se_y"]
    giu = ("n_snp ivw_beta ivw_se ivw_se_co_dinh ivw_p ivw_q ivw_p_q egger_beta egger_se egger_p egger_chan "
           "egger_se_chan egger_p_chan egger_q i2_gx wm_beta f_tb f_min")
    luu = f"SAVE TRANSLATE /OUTFILE='{ra_csv}' /TYPE=CSV /ENCODING='UTF8' /FIELDNAMES /CELLS=VALUES /REPLACE /KEEP="
    return [
        f"COMPUTE mr_wxx = {bx}**2 / {sy}**2.", f"COMPUTE mr_wxy = {bx} * {by} / {sy}**2.",
        f"COMPUTE mr_f = ({bx} / {sx})**2.",
        "AGGREGATE /OUTFILE=* MODE=ADDVARIABLES /n_snp=N(mr_wxx) /mr_swxx=SUM(mr_wxx) /mr_swxy=SUM(mr_wxy) "
        "/f_tb=MEAN(mr_f) /f_min=MIN(mr_f).",
        "COMPUTE ivw_beta = mr_swxy / mr_swxx.", "COMPUTE ivw_se_co_dinh = 1 / SQRT(mr_swxx).",
        f"COMPUTE mr_qi = ({by} - ivw_beta * {bx})**2 / {sy}**2.",
        "AGGREGATE /OUTFILE=* MODE=ADDVARIABLES /ivw_q=SUM(mr_qi).",
        "COMPUTE ivw_se = ivw_se_co_dinh * MAX(1, SQRT(ivw_q / (n_snp - 1))).",
        "COMPUTE ivw_p = 2 * CDF.NORMAL(-ABS(ivw_beta / ivw_se), 0, 1).",
        "COMPUTE ivw_p_q = 1 - CDF.CHISQ(ivw_q, n_snp - 1).",
        "* MR-Egger định hướng: x = |bx|, y = by * dấu(bx), trọng số 1/sy^2.",
        f"COMPUTE mr_x = ABS({bx}).", f"COMPUTE mr_y = {by} * (({bx} > 0) - ({bx} < 0)).",
        f"COMPUTE mr_w = 1 / {sy}**2.", "COMPUTE mr_wx = mr_w * mr_x.", "COMPUTE mr_wy = mr_w * mr_y.",
        "COMPUTE mr_wxx2 = mr_w * mr_x**2.", "COMPUTE mr_wxy2 = mr_w * mr_x * mr_y.",
        "AGGREGATE /OUTFILE=* MODE=ADDVARIABLES /mr_sw=SUM(mr_w) /mr_sx=SUM(mr_wx) /mr_sy=SUM(mr_wy) "
        "/mr_sxx=SUM(mr_wxx2) /mr_sxy=SUM(mr_wxy2).",
        "COMPUTE mr_d = mr_sw * mr_sxx - mr_sx**2.",
        "COMPUTE egger_beta = (mr_sw * mr_sxy - mr_sx * mr_sy) / mr_d.",
        "COMPUTE egger_chan = (mr_sxx * mr_sy - mr_sx * mr_sxy) / mr_d.",
        "COMPUTE mr_ri = mr_w * (mr_y - egger_chan - egger_beta * mr_x)**2.",
        "AGGREGATE /OUTFILE=* MODE=ADDVARIABLES /egger_q=SUM(mr_ri).",
        "COMPUTE mr_he = MAX(1, SQRT(egger_q / (n_snp - 2))).",
        "COMPUTE egger_se = SQRT(mr_sw / mr_d) * mr_he.", "COMPUTE egger_se_chan = SQRT(mr_sxx / mr_d) * mr_he.",
        "COMPUTE egger_p = 2 * CDF.T(-ABS(egger_beta / egger_se), n_snp - 2).",
        "COMPUTE egger_p_chan = 2 * CDF.T(-ABS(egger_chan / egger_se_chan), n_snp - 2).",
        "* I²GX trên |bx|/sy với sai số sx/sy.",
        f"COMPUTE mr_gy = ABS({bx}) / {sy}.", f"COMPUTE mr_gw = ({sy} / {sx})**2.",
        "COMPUTE mr_gwy = mr_gw * mr_gy.",
        "AGGREGATE /OUTFILE=* MODE=ADDVARIABLES /mr_gsw=SUM(mr_gw) /mr_gswy=SUM(mr_gwy).",
        "COMPUTE mr_gqi = mr_gw * (mr_gy - mr_gswy / mr_gsw)**2.",
        "AGGREGATE /OUTFILE=* MODE=ADDVARIABLES /mr_gq=SUM(mr_gqi).",
        "COMPUTE i2_gx = MAX(0, (mr_gq - (n_snp - 1)) / mr_gq).",
        "* Trung vị có trọng số (Bowden 2016): xếp tỷ số Wald, phân vị tích luỹ, nội suy tại 0,5.",
        f"COMPUTE mr_ty = {by} / {bx}.", "COMPUTE mr_v = mr_wxx.",
        "AGGREGATE /OUTFILE=* MODE=ADDVARIABLES /mr_sv=SUM(mr_v).",
        "SORT CASES BY mr_ty (A).", "CREATE mr_cv = CSUM(mr_v).",
        "COMPUTE mr_s = (mr_cv - 0.5 * mr_v) / mr_sv.",
        "COMPUTE mr_wm = $SYSMIS.",
        "IF ($CASENUM = 1 AND mr_s >= 0.5) mr_wm = mr_ty.",
        "IF ($CASENUM > 1 AND LAG(mr_s) < 0.5 AND mr_s >= 0.5) mr_wm = LAG(mr_ty) + (mr_ty - LAG(mr_ty)) * "
        "(0.5 - LAG(mr_s)) / (mr_s - LAG(mr_s)).",
        "IF ($CASENUM = n_snp AND mr_s < 0.5) mr_wm = mr_ty.",
        "AGGREGATE /OUTFILE=* MODE=ADDVARIABLES /wm_beta=MAX(mr_wm).",
        "SELECT IF $CASENUM = 1.", f"FORMATS {giu} (F24.15).", luu + giu + "."]
