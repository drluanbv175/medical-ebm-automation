#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""mo_hinh_dong_thuan.py — ĐỒNG THUẬN giữa hai phương pháp đo (method comparison): Bland–Altman + ICC đồng thuận.

Vì sao (06/12/2026, phần B M5 của phương án (b) đánh giá cổng G6 — bác sĩ duyệt 05/12/2026): đề tài so hai máy đo
HbA1c, hai cách đo huyết áp, hai người đo cùng một chỉ số… SAP §4 khai Bland–Altman/ICC đồng thuận thì G6 không có
đường chạy — hệ chỉ có biểu đồ (`bieu_do_do_luong.py bland-altman`) và ICC test–retest của công cụ pilot
(`kiem_tin_cay_thang_do.py`). Hệ số tương quan KHÔNG đo đồng thuận (hai máy lệch nhau hằng định vẫn r = 1 — Bland &
Altman 1986, PMID 2868172), nên bộ máy không báo r.

Dữ liệu: MỘT dòng mỗi đối tượng — giá trị đo bằng phương pháp A và phương pháp B (cùng đơn vị, cùng lúc).

(1) Bland–Altman (Bland & Altman 1999, PMID 10501650): hiệu d = A − B; độ chệch = TB(d) kèm KTC 95% (t, n − 1);
    giới hạn đồng thuận 95% = độ chệch ± 1,96·ĐLC(d), KTC 95% mỗi giới hạn với SE ≈ √(3s²/n) (t, n − 1); chệch tỷ lệ
    = hồi quy d theo (A + B)/2 (độ dốc, KTC 95%, p); phân phối chuẩn của d: Shapiro–Wilk (thông tin); số hiệu nằm
    ngoài giới hạn. Phép tính ở MỘT chỗ — `bland_altman` (biểu đồ `bieu_do_do_luong.py` gọi lại hàm này).
(2) ICC(A,1) — đồng thuận TUYỆT ĐỐI, mô hình hai chiều ngẫu nhiên, một lần đo (ICC(2,1) của Shrout & Fleiss 1979,
    PMID 18839484) + KTC 95% — ĐÚNG hàm `kiem_tin_cay_thang_do.icc_2_1` (một nguồn sự thật; đo 06/12/2026: khớp R
    irr::icc(model = "twoway", type = "agreement", unit = "single") trên dữ liệu công bố của Shrout & Fleiss). Xếp
    loại theo Koo & Li 2016 (PMID 27330520) cho ước lượng điểm VÀ hai cận KTC — bài khuyên đọc theo KTC.
(3) Tuỳ chọn ngưỡng chấp nhận lâm sàng Δ (SAP định trước, cùng đơn vị đo): giới hạn đồng thuận, và cận ngoài KTC của
    chúng, có nằm trong [−Δ, Δ] không — chỉ là phép so sánh; kết luận «thay thế được» thuộc người nghiên cứu.

Từ chối (TuChoi — không đoán): giá trị không phải số/không hữu hạn; một cột giữ hai vai; < 3 đối tượng; hiệu không
biến thiên (ĐLC = 0 — giới hạn đồng thuận suy biến); các đối tượng không khác nhau (ICC không xác định); Δ ≤ 0.

Ngoài phạm vi (không chạy thay): > 2 phương pháp/người đánh giá; đo lặp nhiều lần mỗi phương pháp (Bland–Altman có
lặp); giới hạn đồng thuận sau biến đổi log hay theo hồi quy khi có chệch tỷ lệ; Passing–Bablok, hồi quy Deming; hệ số
tương hợp Lin; kappa cho biến phân loại (định tính đã có kappa hai người mã hoá); ICC trung bình k lần đo.
Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import math
from typing import Any, Dict, List, Optional, Sequence

#: hệ số của giới hạn đồng thuận 95% theo quy ước Bland & Altman (1986, 1999) — giữ 1,96 như bài gốc và mọi phần mềm
Z_LOA = 1.96
#: Shapiro–Wilk chỉ xác định cho 3 ≤ n ≤ 5000 (thuật toán Royston, cùng scipy và R shapiro.test)
SW_N_TOI_DA = 5000
NGUON = [
    "Bland JM, Altman DG. Lancet 1986;1(8476):307-10 (PMID 2868172) — giới hạn đồng thuận; hệ số tương quan không đo "
    "đồng thuận",
    "Bland JM, Altman DG. Stat Methods Med Res 1999;8:135-60 (PMID 10501650, doi:10.1177/096228029900800204) — KTC "
    "của độ chệch và giới hạn đồng thuận, chệch tỷ lệ",
    "Shrout PE, Fleiss JL. Psychol Bull 1979;86:420-8 (PMID 18839484, doi:10.1037//0033-2909.86.2.420) — ICC(2,1) "
    "và KTC",
    "Koo TK, Li MY. J Chiropr Med 2016;15:155-63 (PMID 27330520, doi:10.1016/j.jcm.2016.02.012) — chọn, báo cáo và "
    "xếp loại ICC theo KTC 95%",
]


class TuChoi(RuntimeError):
    """Dữ liệu/đặc tả không phân tích được đúng phương pháp — dừng, không đoán."""


def _vn(x: float, n: int = 3) -> str:
    """Số thập phân dấu phẩy (văn bản tiếng Việt của cảnh báo)."""
    return f"{x:.{n}f}".replace(".", ",")


def _p_vn(p: float) -> str:
    return "< 0,001" if p < 0.001 else f"= {_vn(p)}"


# ─────────────────────────────── Bland–Altman (một nguồn sự thật) ───────────────────────────────
def bland_altman(a: Sequence[float], b: Sequence[float]) -> Dict[str, Any]:
    """Hiệu số d = a − b; độ chệch = TB(d); giới hạn đồng thuận = độ chệch ± 1,96·ĐLC(d); KTC 95% của độ chệch (t) và
    của mỗi giới hạn (SE ≈ √(3s²/n), Bland & Altman 1999); chệch tỷ lệ: hồi quy d theo (a + b)/2.

    Khoá trả về giữ nguyên giao diện cũ của `bieu_do_do_luong.bland_altman` (n, bias, dlc, bias_ktc, loa,
    loa_duoi_ktc, loa_tren_ktc, trung_binh, hieu_so, chech_ty_le{do_doc, p}, ngoai_loa) và thêm sai số chuẩn, KTC,
    hệ số chặn của chệch tỷ lệ."""
    from scipy import stats  # noqa: PLC0415

    n = len(a)
    if n != len(b) or n < 3:
        raise TuChoi("hai phép đo phải cùng độ dài và ≥ 3 cặp")
    d = [x - y for x, y in zip(a, b)]
    m = [(x + y) / 2 for x, y in zip(a, b)]
    bias = sum(d) / n
    s = math.sqrt(sum((v - bias) ** 2 for v in d) / (n - 1))
    t = float(stats.t.ppf(0.975, n - 1))
    se_loa = math.sqrt(3 * s * s / n)
    lo, hi = bias - Z_LOA * s, bias + Z_LOA * s
    hq = stats.linregress(m, d)
    t2 = float(stats.t.ppf(0.975, n - 2))
    return {"n": n, "bias": bias, "dlc": s, "bias_ktc": (bias - t * s / math.sqrt(n), bias + t * s / math.sqrt(n)),
            "loa": (lo, hi), "loa_duoi_ktc": (lo - t * se_loa, lo + t * se_loa),
            "loa_tren_ktc": (hi - t * se_loa, hi + t * se_loa), "trung_binh": m, "hieu_so": d,
            "chech_ty_le": {"do_doc": float(hq.slope), "p": float(hq.pvalue), "se": float(hq.stderr),
                            "ci_95": (float(hq.slope - t2 * hq.stderr), float(hq.slope + t2 * hq.stderr)),
                            "he_so_chan": float(hq.intercept)},
            "ngoai_loa": sum(1 for v in d if v < lo or v > hi)}


# ─────────────────────────────── dữ liệu ───────────────────────────────
def _so(v: Any, ten: str, i: int) -> float:
    try:
        x = float(v)
    except (TypeError, ValueError) as e:
        raise TuChoi(f"đồng thuận — dòng {i}: «{ten}» phải là số ({e})") from e
    if not math.isfinite(x):
        raise TuChoi(f"đồng thuận — dòng {i}: «{ten}» không hữu hạn")
    return x


def _ty_le_ktc(ci: Optional[List[float]]) -> Optional[List[float]]:
    return [float(ci[0]), float(ci[1])] if ci and all(math.isfinite(c) for c in ci) else None


# ─────────────────────────────── phân tích ───────────────────────────────
def phan_tich(hang: List[Dict[str, Any]], phuong_phap_a: str, phuong_phap_b: str,
              nguong_lam_sang: Optional[float] = None) -> Dict[str, Any]:
    """Đồng thuận phương pháp A và B trên `hang` (mỗi dòng một đối tượng). Lỗi đặc tả/dữ liệu ⇒ TuChoi."""
    import kiem_tin_cay_thang_do as KTC  # noqa: PLC0415
    import numpy as np  # noqa: PLC0415
    from scipy import stats  # noqa: PLC0415

    if phuong_phap_a == phuong_phap_b:
        raise TuChoi("đồng thuận — phương pháp A và B là cùng một cột")
    if nguong_lam_sang is not None and not (math.isfinite(float(nguong_lam_sang)) and float(nguong_lam_sang) > 0):
        raise TuChoi(f"đồng thuận — ngưỡng chấp nhận lâm sàng phải > 0 (đang là {nguong_lam_sang})")
    a = [_so(r.get(phuong_phap_a), phuong_phap_a, i) for i, r in enumerate(hang, 1)]
    b = [_so(r.get(phuong_phap_b), phuong_phap_b, i) for i, r in enumerate(hang, 1)]
    n = len(a)
    if n < 3:
        raise TuChoi(f"đồng thuận — cần ít nhất 3 đối tượng (đang có {n})")
    ba = bland_altman(a, b)
    if not ba["dlc"] > 0:
        raise TuChoi("đồng thuận — hiệu A − B không biến thiên (ĐLC = 0): giới hạn đồng thuận suy biến, kiểm lại dữ "
                     "liệu (hai cột chép nhau hay lệch hằng định)")
    ic = KTC.icc_2_1(np.column_stack([np.asarray(a, float), np.asarray(b, float)]))
    if not math.isfinite(ic["icc"]):
        raise TuChoi("đồng thuận — các đối tượng không khác nhau (phương sai giữa đối tượng bằng 0): ICC không xác "
                     "định")
    ci_icc = _ty_le_ktc(ic["ktc95"])
    canh_bao: List[str] = []
    ct = ba["chech_ty_le"]
    if ct["p"] < 0.05:
        canh_bao.append(f"chệch tỷ lệ: độ dốc của hiệu theo trung bình {_vn(ct['do_doc'])} (p {_p_vn(ct['p'])}) — hiệu "
                        "phụ thuộc độ lớn, giới hạn đồng thuận đơn có thể sai lệch; biến đổi log hay giới hạn theo hồi "
                        "quy (Bland & Altman 1999) phải định trước ở SAP, bộ máy không tự đổi phương pháp")
    sw = None
    if n <= SW_N_TOI_DA:
        kq_sw = stats.shapiro(ba["hieu_so"])
        sw = {"w": float(kq_sw.statistic), "p": float(kq_sw.pvalue)}
        if sw["p"] < 0.05:
            canh_bao.append(f"hiệu A − B không phân phối chuẩn (Shapiro–Wilk p {_p_vn(sw['p'])}) — độ phủ thực của "
                            "giới hạn đồng thuận 95% có thể lệch; xem biểu đồ Bland–Altman")
    if ci_icc is None:
        canh_bao.append("KTC của ICC không xác định (hai phương pháp gần như trùng khớp hoàn toàn) — chỉ báo ước lượng "
                        "điểm")
    lo, hi = ba["loa"]
    nguong = None
    if nguong_lam_sang is not None:
        dl = float(nguong_lam_sang)
        nguong = {"delta": dl, "gioi_han_trong_nguong": bool(-dl <= lo and hi <= dl),
                  "ktc_trong_nguong": bool(-dl <= ba["loa_duoi_ktc"][0] and ba["loa_tren_ktc"][1] <= dl)}
    xl = KTC.xep_loai_koo_li
    return {
        "phuong_phap": "Đồng thuận hai phương pháp đo — Bland–Altman (giới hạn đồng thuận 95%, KTC theo Bland & Altman "
                       "1999) + ICC(A,1) đồng thuận tuyệt đối, hai chiều ngẫu nhiên, một lần đo",
        "cot": {"phuong_phap_a": phuong_phap_a, "phuong_phap_b": phuong_phap_b},
        "chieu_hieu": f"{phuong_phap_a} − {phuong_phap_b}",
        "n": n,
        "mo_ta": {k: {"tb": float(np.mean(v)), "dlc": float(np.std(v, ddof=1))}
                  for k, v in (("a", a), ("b", b))},
        "do_chech": {"uoc": ba["bias"], "ci_95": list(ba["bias_ktc"])},
        "dlc_hieu": ba["dlc"],
        "gioi_han_dong_thuan": {"duoi": {"uoc": lo, "ci_95": list(ba["loa_duoi_ktc"])},
                                "tren": {"uoc": hi, "ci_95": list(ba["loa_tren_ktc"])}},
        "ngoai_gioi_han": {"so": ba["ngoai_loa"], "ty_le": ba["ngoai_loa"] / n},
        "chech_ty_le": {"do_doc": ct["do_doc"], "se": ct["se"], "ci_95": list(ct["ci_95"]), "p": ct["p"],
                        "he_so_chan": ct["he_so_chan"]},
        "chuan_hieu": sw,
        "icc": {"uoc": float(ic["icc"]), "ci_95": ci_icc,
                "xep_loai": {"uoc": xl(ic["icc"]), "duoi": xl(ci_icc[0]) if ci_icc else None,
                             "tren": xl(ci_icc[1]) if ci_icc else None},
                "mo_hinh": "hai chiều ngẫu nhiên", "kieu": "đồng thuận tuyệt đối", "don_vi": "một lần đo"},
        "nguong_lam_sang": nguong,
        "nguon": list(NGUON), "canh_bao": canh_bao,
    }


def so_doi_chieu(kq: Dict[str, Any]) -> Dict[str, float]:
    """Đại lượng đối chiếu với R/SPSS (số Python thuần). Giới hạn đồng thuận và KTC của chúng là hàm của độ chệch,
    ĐLC và n — vẫn so để bắt lỗi công thức (hệ số 1,96, SE √(3s²/n), bậc tự do của t)."""
    ra: Dict[str, float] = {"n": int(kq["n"]), "bias": float(kq["do_chech"]["uoc"]),
                            "bias_ktc_duoi": float(kq["do_chech"]["ci_95"][0]),
                            "bias_ktc_tren": float(kq["do_chech"]["ci_95"][1]), "dlc": float(kq["dlc_hieu"])}
    for k in ("duoi", "tren"):
        g = kq["gioi_han_dong_thuan"][k]
        ra |= {f"loa_{k}": float(g["uoc"]), f"loa_{k}_ktc_duoi": float(g["ci_95"][0]),
               f"loa_{k}_ktc_tren": float(g["ci_95"][1])}
    ct = kq["chech_ty_le"]
    ra |= {"chech_do_doc": float(ct["do_doc"]), "chech_se": float(ct["se"]), "chech_p": float(ct["p"]),
           "icc": float(kq["icc"]["uoc"])}
    if kq["icc"]["ci_95"]:
        ra |= {"icc_duoi": float(kq["icc"]["ci_95"][0]), "icc_tren": float(kq["icc"]["ci_95"][1])}
    if kq.get("chuan_hieu"):
        ra |= {"sw_w": float(kq["chuan_hieu"]["w"]), "sw_p": float(kq["chuan_hieu"]["p"])}
    return ra
