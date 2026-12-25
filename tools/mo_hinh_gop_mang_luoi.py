#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""mo_hinh_gop_mang_luoi.py — PHÂN TÍCH GỘP MẠNG LƯỚI (network meta-analysis, NMA) theo khung TẦN SUẤT từ ước lượng
hiệu ứng ở mức nghiên cứu (mỗi nghiên cứu hai nhánh một dòng).

Vì sao (11/12/2026, YC-06 của «Khoá hệ thống nghiên cứu» — biến thể network_meta_analysis phải có kịch bản trọn vòng
G0 → G10): gộp cặp đôi (meta-analysis hai nhánh) chỉ so hai can thiệp có thử nghiệm trực tiếp; tổng quan so NHIỀU can
thiệp cần ước lượng mọi cặp từ chứng cứ trực tiếp lẫn gián tiếp dưới giả định nhất quán, kèm kiểm tra không nhất quán
và xếp hạng thận trọng (PRISMA-NMA 2015, Hutton 2015, PMID 26030634 — mục S1–S5).

Dữ liệu: MỘT dòng mỗi nghiên cứu hai nhánh — mã nghiên cứu, can thiệp 1, can thiệp 2, hiệu ứng TE (can thiệp 1 so với
can thiệp 2, trên thang cộng được: log OR/log RR/MD/SMD) và sai số chuẩn seTE. Tuỳ chọn (`COT_NHANH`): số người và số
biến cố TỪNG NHÁNH — chỉ để TRÌNH BÀY (PRISMA 2020 mục 19a: thống kê tóm tắt từng nhóm của từng nghiên cứu; PRISMA-NMA
S4: số thử nghiệm và số người theo so sánh/can thiệp), không vào mô hình.

Mô hình (Rücker 2012, PMID 26053424 — tương đương mô hình bình phương tối thiểu có trọng số trên các so sánh):
(1) Hiệu ứng cố định: y = Xd + ε, ε ~ N(0, V), V = diag(seTE²); X: mỗi dòng +1 ở cột can thiệp 1, −1 ở cột can thiệp 2,
    bỏ cột can thiệp tham chiếu ⇒ d̂ = (XᵀWX)⁻¹XᵀWy, Cov = (XᵀWX)⁻¹, W = V⁻¹.
(2) Không đồng nhất: Q = Σ w(y − Xd̂)², bậc tự do n − (T − 1); τ² mô men tổng quát cho mạng lưới
    τ² = max(0, (Q − df) / (tr W − tr((XᵀWX)⁻¹XᵀW²X))) — với hai can thiệp trùng DerSimonian–Laird.
(3) Hiệu ứng ngẫu nhiên: W* = diag(1/(seTE² + τ²)), lặp (1). Mọi cặp: d_jk = d_j − d_k, phương sai từ Cov; KTC 95%
    theo phân phối chuẩn.
(4) Không nhất quán: (a) tách Q theo thiết kế × điều trị (Higgins 2012, PMID 26062084): Q = Q_trong thiết kế +
    Q_giữa thiết kế (hiệu ứng cố định), Q_giữa ~ χ² bậc tự do df − Σ(n_d − 1); (b) tách nút (Dias 2010, PMID 20213715)
    bằng cách bỏ các nghiên cứu của một so sánh: ước lượng trực tiếp (gộp các nghiên cứu đó) so với gián tiếp (mạng
    lưới còn lại) — chỉ cho so sánh có cả hai nguồn; cùng τ² của mạng lưới đầy đủ.
(5) Xếp hạng: P-score (Rücker và Schwarzer 2015, PMID 26227148) = trung bình xác suất một phía can thiệp i tốt hơn
    từng can thiệp j theo ước lượng hiệu ứng ngẫu nhiên; hướng «tốt» do SAP khai (nhỏ hơn tốt / lớn hơn tốt). P-score
    MÔ TẢ, không thay KTC (bài gốc nhấn điều này).

Từ chối (TuChoi — không đoán): giá trị không phải số hoặc seTE ≤ 0; can thiệp 1 trùng can thiệp 2; nghiên cứu xuất hiện
nhiều dòng (nhiều nhánh — cần ma trận hiệp phương sai trong nghiên cứu, chưa hỗ trợ); dưới 3 can thiệp (dùng gộp cặp
đôi); mạng lưới không liên thông; can thiệp tham chiếu không có trong mạng lưới.

Ngoài phạm vi: nghiên cứu nhiều nhánh, mô hình Bayes, hồi quy mạng lưới, ma trận đóng góp và phán định CINeMA (người
thẩm định làm theo CINeMA, PMID 32243458 — bộ máy chỉ cấp số liệu không đồng nhất, không nhất quán và KTC).
Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import math
from statistics import NormalDist
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

NGUON = [
    "Rücker G. Res Synth Methods 2012;3(4):312-24 (PMID 26053424) — phân tích gộp mạng lưới tần suất theo lý thuyết đồ "
    "thị (tương đương bình phương tối thiểu có trọng số), τ² mô men của mạng lưới",
    "Higgins JPT và cs. Res Synth Methods 2012;3(2):98-110 (PMID 26062084) — tương tác thiết kế × điều trị",
    "Dias S và cs. Stat Med 2010;29(7-8):932-44 (PMID 20213715) — tách nút: chứng cứ trực tiếp so với gián tiếp",
    "Rücker G, Schwarzer G. BMC Med Res Methodol 2015;15:58 (PMID 26227148) — P-score",
    "Hutton B và cs. Ann Intern Med 2015;162(11):777-84 (PMID 26030634) — PRISMA-NMA 2015",
]
Z = NormalDist().inv_cdf(0.975)
_N = NormalDist()
HUONG = ("nho_tot", "lon_tot")
#: thang của cột hiệu ứng: «cong» (MD, hiệu nguy cơ — trình bày nguyên thang) hoặc «log» (log HR/OR/RR — trình bày
#: thêm exp(hiệu ứng) và exp(KTC); mọi phép tính vẫn trên thang log)
THANG = ("cong", "log")
#: tên thước đo hiệu ứng (tuỳ chọn, SAP khai — 11/12/2026, lượt trọn vòng 7: bản thảo in «tỷ số (exp của thang
#: log)» không nói HR/OR/RR ⇒ K18 PRISMA 2020 mục 20b thiếu «ước lượng gộp»): chỉ để TRÌNH BÀY, không đổi phép
#: tính; phải KHỚP thang — tỷ số (HR/OR/RR) trên thang log, hiệu (MD/SMD/RD) trên thang cộng; lệch ⇒ TỪ CHỐI
TEN_HIEU_UNG = {"log": ("HR", "OR", "RR"), "cong": ("MD", "SMD", "RD")}
#: tên tham số đặc tả là TÊN CỘT dữ liệu (thứ tự: mã nghiên cứu, can thiệp 1, can thiệp 2, hiệu ứng 1 so với 2, sai số
#: chuẩn của hiệu ứng) — cùng tên ở `phan_tich_thiet_ke_dac_thu.LOAI["gop_mang_luoi"]`
COT = ("nhan_nghien_cuu", "can_thiep_1", "can_thiep_2", "hieu_ung", "sai_so")
#: 11/12/2026 (lượt trọn vòng 5, K18 PRISMA 2020 mục 19a + PRISMA-NMA S4): cột TUỲ CHỌN số người và số biến cố từng
#: nhánh (nhánh 1 = can thiệp 1) — khai cả bốn hoặc không khai cột nào; chỉ trình bày, không vào mô hình
COT_NHANH = ("so_nguoi_1", "so_nguoi_2", "bien_co_1", "bien_co_2")


class TuChoi(RuntimeError):
    """Dữ liệu/đặc tả không phân tích được đúng phương pháp — dừng, không đoán."""


def _so(v: Any, cot: str, i: int) -> float:
    try:
        x = float(str(v).strip().replace(",", "."))
    except (TypeError, ValueError) as e:
        raise TuChoi(f"gop_mang_luoi: «{cot}» dòng {i + 1} có giá trị «{v}» không phải số") from e
    if math.isnan(x) or math.isinf(x):
        raise TuChoi(f"gop_mang_luoi: «{cot}» dòng {i + 1} trống hoặc vô hạn — không gộp dòng thiếu hiệu ứng")
    return x


def _dem(v: Any, cot: str, i: int) -> int:
    """Số đếm không âm (người, biến cố) — số thực có phần lẻ hay số âm ⇒ TuChoi."""
    x = _so(v, cot, i)
    if x < 0 or not float(x).is_integer():
        raise TuChoi(f"gop_mang_luoi: «{cot}» dòng {i + 1} = {v} — số đếm phải là số nguyên không âm")
    return int(x)


def _p_chuan(z: float) -> float:
    return 2 * (1 - _N.cdf(abs(z)))


def _p_chi2(q: float, df: int) -> Optional[float]:
    if df <= 0:
        return None
    from scipy import stats  # noqa: PLC0415

    return float(stats.chi2.sf(q, df))


def _lien_thong(canh: Sequence[Tuple[str, str]], nut: Sequence[str]) -> bool:
    ke: Dict[str, set] = {n: set() for n in nut}
    for a, b in canh:
        ke[a].add(b)
        ke[b].add(a)
    da, hang = {nut[0]}, [nut[0]]
    while hang:
        for m in ke[hang.pop()]:
            if m not in da:
                da.add(m)
                hang.append(m)
    return len(da) == len(nut)


def _gls(y, v, X, tau2: float = 0.0):
    """Bình phương tối thiểu có trọng số: (d̂, Cov, Q) với trọng số 1/(v + τ²)."""
    import numpy as np  # noqa: PLC0415

    w = 1.0 / (v + tau2)
    A = X.T @ (w[:, None] * X)
    cov = np.linalg.inv(A)
    d = cov @ (X.T @ (w * y))
    r = y - X @ d
    return d, cov, float(np.sum(w * r * r)), w, A


def _tau2(v, X, q: float, df: int) -> float:
    import numpy as np  # noqa: PLC0415

    if df <= 0:
        return 0.0
    w = 1.0 / v
    A = X.T @ (w[:, None] * X)
    mau = float(np.sum(w) - np.trace(np.linalg.solve(A, X.T @ ((w * w)[:, None] * X))))
    return max(0.0, (q - df) / mau) if mau > 0 else 0.0


def _ma_tran(dong: Sequence[Mapping[str, Any]], nut: Sequence[str], ref: str):
    import numpy as np  # noqa: PLC0415

    cot = [t for t in nut if t != ref]
    vi = {t: j for j, t in enumerate(cot)}
    X = np.zeros((len(dong), len(cot)))
    for i, r in enumerate(dong):
        if r["t1"] in vi:
            X[i, vi[r["t1"]]] = 1.0
        if r["t2"] in vi:
            X[i, vi[r["t2"]]] = -1.0
    y = np.array([r["te"] for r in dong], dtype=float)
    v = np.array([r["se"] ** 2 for r in dong], dtype=float)
    return y, v, X, cot


def _cap(d, cov, cot: Sequence[str], a: str, b: str) -> Tuple[float, float]:
    """Hiệu a − b và phương sai (can thiệp tham chiếu có d = 0)."""
    vi = {t: j for j, t in enumerate(cot)}
    ia, ib = vi.get(a), vi.get(b)
    est = (d[ia] if ia is not None else 0.0) - (d[ib] if ib is not None else 0.0)
    var = ((cov[ia, ia] if ia is not None else 0.0) + (cov[ib, ib] if ib is not None else 0.0)
           - 2 * (cov[ia, ib] if ia is not None and ib is not None else 0.0))
    return float(est), float(var)


def _thiet_ke(r: Mapping[str, Any]) -> Tuple[str, str]:
    return tuple(sorted((r["t1"], r["t2"])))  # type: ignore[return-value]


def _huong_thiet_ke(r: Mapping[str, Any]) -> float:
    """Hiệu ứng quy về chiều thiết kế (can thiệp đứng trước theo thứ tự chữ − can thiệp sau)."""
    return r["te"] if (r["t1"], r["t2"]) == _thiet_ke(r) else -r["te"]


def doc_dong(hang: List[Dict[str, Any]], ts: Mapping[str, Any]) -> List[Dict[str, Any]]:
    """Đọc và kiểm từng dòng theo tên cột của đặc tả (`COT`: mã nghiên cứu, can thiệp 1, can thiệp 2, hiệu ứng, sai số
    chuẩn)."""
    k = {x: str(ts.get(x) or "").strip() for x in COT}
    thieu = [x for x, c in k.items() if not c]
    if thieu:
        raise TuChoi(f"gop_mang_luoi: đặc tả thiếu cột {', '.join(thieu)}")
    kn = {x: str(ts.get(x) or "").strip() for x in COT_NHANH}
    if any(kn.values()) and not all(kn.values()):
        raise TuChoi("gop_mang_luoi: cột từng nhánh phải khai đủ bốn (" + ", ".join(COT_NHANH) + ") hoặc không "
                     "khai cột nào — thiếu một cột thì bảng từng nghiên cứu lệch nhánh")
    dong, da = [], set()
    for i, r in enumerate(hang):
        nc = str(r.get(k["nhan_nghien_cuu"]) or "").strip()
        t1, t2 = (str(r.get(k[c]) or "").strip() for c in ("can_thiep_1", "can_thiep_2"))
        if not nc and not t1 and not t2:
            continue
        if not nc or not t1 or not t2:
            raise TuChoi(f"gop_mang_luoi: dòng {i + 1} thiếu mã nghiên cứu hoặc tên can thiệp")
        if t1 == t2:
            raise TuChoi(f"gop_mang_luoi: dòng {i + 1} («{nc}») so một can thiệp với chính nó")
        if nc in da:
            raise TuChoi(f"gop_mang_luoi: nghiên cứu «{nc}» có nhiều dòng (nhiều nhánh) — cần hiệp phương sai trong "
                         "nghiên cứu, bộ máy này chưa hỗ trợ; tách thành các so sánh độc lập là sai phương pháp")
        da.add(nc)
        se = _so(r.get(k["sai_so"]), k["sai_so"], i)
        if se <= 0:
            raise TuChoi(f"gop_mang_luoi: «{k['sai_so']}» dòng {i + 1} = {se} — sai số chuẩn phải dương")
        dong.append({"dong": i + 1, "nc": nc, "t1": t1, "t2": t2, "te": _so(r.get(k["hieu_ung"]), k["hieu_ung"], i),
                     "se": se})
        if all(kn.values()):
            d = {x: _dem(r.get(kn[x]), kn[x], i) for x in COT_NHANH}
            for j in ("1", "2"):
                if d["bien_co_" + j] > d["so_nguoi_" + j]:
                    raise TuChoi(f"gop_mang_luoi: dòng {i + 1} («{nc}») nhánh {j} có {d['bien_co_' + j]} biến cố trên "
                                 f"{d['so_nguoi_' + j]} người — số biến cố vượt số người")
            dong[-1]["nhanh"] = d
    return dong


def phan_tich(hang: List[Dict[str, Any]], ts: Mapping[str, Any]) -> Dict[str, Any]:
    """Phân tích gộp mạng lưới; `ts`: tên cột (`COT`) + `can_thiep_tham_chieu` (tên can thiệp tham chiếu — GIÁ TRỊ,
    không phải cột) + `huong_tot` (nho_tot | lon_tot: hiệu ứng nhỏ hơn hay lớn hơn là tốt hơn, cho P-score) +
    `thang_hieu_ung` (cong | log — xem `THANG`) + tuỳ chọn `ten_hieu_ung` (`TEN_HIEU_UNG` — chỉ trình bày, khớp thang)
    + tuỳ chọn `COT_NHANH` (số người/biến cố từng nhánh — chỉ trình bày).

    Đầu ra có `tung_nghien_cuu` (ước lượng và KTC 95% Wald của TỪNG nghiên cứu, theo chiều dữ liệu can thiệp 1 so với
    can thiệp 2 — PRISMA 2020 mục 19b); khi khai `COT_NHANH`: số người/biến cố từng nhánh trong `tung_nghien_cuu`,
    `n_nguoi` (tổng người), `nguoi_theo_canh` (theo so sánh trực tiếp) và `nguoi_theo_can_thiep` (PRISMA-NMA S4)."""
    dong = doc_dong(hang, ts)
    nut = sorted({r["t1"] for r in dong} | {r["t2"] for r in dong})
    if len(nut) < 3:
        raise TuChoi(
            f"gop_mang_luoi: chỉ {len(nut)} can thiệp — dưới 3 can thiệp dùng gộp cặp đôi, không phải mạng lưới"
        )
    ref = str(ts.get("can_thiep_tham_chieu") or "").strip() or nut[0]
    if ref not in nut:
        raise TuChoi(f"gop_mang_luoi: can thiệp tham chiếu «{ref}» không có trong mạng lưới ({', '.join(nut)})")
    huong = str(ts.get("huong_tot") or "nho_tot").strip()
    if huong not in HUONG:
        raise TuChoi(f"gop_mang_luoi: hướng «{huong}» ≠ nho_tot/lon_tot")
    thang = str(ts.get("thang_hieu_ung") or "cong").strip()
    if thang not in THANG:
        raise TuChoi(f"gop_mang_luoi: thang hiệu ứng «{thang}» ≠ cong/log")
    ten_do = str(ts.get("ten_hieu_ung") or "").strip()
    if ten_do and ten_do not in TEN_HIEU_UNG[thang]:
        raise TuChoi(f"gop_mang_luoi: thước đo «{ten_do}» không khớp thang «{thang}» — thang {thang} chỉ nhận "
                     f"{', '.join(TEN_HIEU_UNG[thang])}")
    if not _lien_thong([(r["t1"], r["t2"]) for r in dong], nut):
        raise TuChoi("gop_mang_luoi: mạng lưới không liên thông — không so được mọi cặp; phân tích từng mạng con riêng")
    nut = [ref] + [t for t in nut if t != ref]
    y, v, X, cot = _ma_tran(dong, nut, ref)
    n, df = len(dong), len(dong) - (len(nut) - 1)
    d_c, cov_c, q, _w, _a = _gls(y, v, X)
    tau2 = _tau2(v, X, q, df)
    d_n, cov_n, _q, _w, _a = _gls(y, v, X, tau2)

    def bang(d, cov):
        ra = []
        for i, a in enumerate(nut):
            for b in nut[i + 1:]:
                est, var = _cap(d, cov, cot, b, a)
                se = math.sqrt(var)
                ra.append({"so_sanh": f"{b} vs {a}", "can_thiep": b, "doi_chung": a, "te": est, "se": se,
                           "ci_95": [est - Z * se, est + Z * se], "p": _p_chuan(est / se)})
                if thang == "log":
                    ra[-1]["exp"] = [math.exp(est), math.exp(est - Z * se), math.exp(est + Z * se)]
        return ra

    # (4a) thiết kế × điều trị — Q trong từng thiết kế (hiệu ứng cố định), phần còn lại là giữa thiết kế
    nhom: Dict[Tuple[str, str], List[Dict[str, Any]]] = {}
    for r in dong:
        nhom.setdefault(_thiet_ke(r), []).append(r)
    q_trong, df_trong, truc_tiep_tk = 0.0, 0, []
    for (a, b), ds in sorted(nhom.items()):
        w = [1 / r["se"] ** 2 for r in ds]
        yy = [_huong_thiet_ke(r) for r in ds]
        tb = sum(x * z for x, z in zip(w, yy)) / sum(w)
        q_trong += sum(x * (z - tb) ** 2 for x, z in zip(w, yy))
        df_trong += len(ds) - 1
        truc_tiep_tk.append({"thiet_ke": f"{a} vs {b}", "n_nghien_cuu": len(ds), "te": tb, "se": math.sqrt(1 / sum(w))})
    q_giua, df_giua = max(0.0, q - q_trong), df - df_trong
    # (4b) tách nút — so sánh có chứng cứ trực tiếp VÀ gián tiếp
    tach = []
    for (a, b), ds in sorted(nhom.items()):
        con = [r for r in dong if _thiet_ke(r) != (a, b)]
        nut_con = sorted({r["t1"] for r in con} | {r["t2"] for r in con})
        if a not in nut_con or b not in nut_con or not _lien_thong([(r["t1"], r["t2"]) for r in con], nut_con):
            continue
        w = [1 / (r["se"] ** 2 + tau2) for r in ds]
        truc_tiep = sum(x * _huong_thiet_ke(r) for x, r in zip(w, ds)) / sum(w)
        v_tt = 1 / sum(w)
        ref_con = nut_con[0]
        yc, vc, Xc, cot_c = _ma_tran(con, [ref_con] + [t for t in nut_con if t != ref_con], ref_con)
        dc, covc, _qc, _wc, _ac = _gls(yc, vc, Xc, tau2)
        gian_tiep, v_gt = _cap(dc, covc, cot_c, a, b)
        hieu, se_h = truc_tiep - gian_tiep, math.sqrt(v_tt + v_gt)
        tach.append({"so_sanh": f"{a} vs {b}", "n_nghien_cuu": len(ds), "truc_tiep": truc_tiep,
                     "se_truc_tiep": math.sqrt(v_tt), "gian_tiep": gian_tiep, "se_gian_tiep": math.sqrt(v_gt),
                     "hieu": hieu, "se_hieu": se_h, "p": _p_chuan(hieu / se_h)})
    # (5a) từng nghiên cứu (PRISMA 2020 mục 19): ước lượng + KTC 95% Wald theo chiều dữ liệu; số người/biến cố từng
    # nhánh khi đặc tả khai `COT_NHANH` — chỉ chép, không vào mô hình
    tung = []
    for r in dong:
        lo, hi = r["te"] - Z * r["se"], r["te"] + Z * r["se"]
        tung.append({"nghien_cuu": r["nc"], "can_thiep": r["t1"], "doi_chung": r["t2"], "te": r["te"], "se": r["se"],
                     "ci_95": [lo, hi], **({"exp": [math.exp(r["te"]), math.exp(lo), math.exp(hi)]}
                                           if thang == "log" else {}), **r.get("nhanh", {})})
    nguoi: Dict[str, Any] = {}
    if dong and all("nhanh" in r for r in dong):
        theo_canh: Dict[str, int] = {}
        theo_ct: Dict[str, int] = {t: 0 for t in nut}
        for r in dong:
            ten = "{} vs {}".format(*_thiet_ke(r))
            theo_canh[ten] = theo_canh.get(ten, 0) + r["nhanh"]["so_nguoi_1"] + r["nhanh"]["so_nguoi_2"]
            theo_ct[r["t1"]] += r["nhanh"]["so_nguoi_1"]
            theo_ct[r["t2"]] += r["nhanh"]["so_nguoi_2"]
        nguoi = {"n_nguoi": sum(theo_canh.values()), "nguoi_theo_canh": dict(sorted(theo_canh.items())),
                 "nguoi_theo_can_thiep": theo_ct}
    # (5) P-score theo ước lượng hiệu ứng ngẫu nhiên
    p_score = {}
    for a in nut:
        xs = []
        for b in nut:
            if a == b:
                continue
            est, var = _cap(d_n, cov_n, cot, a, b)  # a − b
            z = est / math.sqrt(var)
            xs.append(_N.cdf(-z) if huong == "nho_tot" else _N.cdf(z))
        p_score[a] = sum(xs) / len(xs)
    return {
        "n_nghien_cuu": n, "n_can_thiep": len(nut), "can_thiep": nut, "tham_chieu": ref, "huong": huong,
        "thang": thang, "ten_hieu_ung": ten_do or None,
        "n_thiet_ke": len(nhom), "canh": {f"{a} vs {b}": len(ds) for (a, b), ds in sorted(nhom.items())},
        "co_dinh": bang(d_c, cov_c), "ngau_nhien": bang(d_n, cov_n),
        "khong_dong_nhat": {"Q": q, "df": df, "p": _p_chi2(q, df), "tau2": tau2, "tau": math.sqrt(tau2),
                            "I2": max(0.0, (q - df) / q) if q > 0 and df > 0 else 0.0},
        "truc_tiep_thiet_ke": truc_tiep_tk,
        "khong_nhat_quan": {"Q_trong": q_trong, "df_trong": df_trong, "p_trong": _p_chi2(q_trong, df_trong),
                            "Q_giua": q_giua, "df_giua": df_giua, "p_giua": _p_chi2(q_giua, df_giua),
                            "tach_nut": tach},
        "tung_nghien_cuu": tung,
        **nguoi,
        "p_score": p_score,
        "xep_hang": sorted(nut, key=lambda t: -p_score[t]),
        "phuong_phap": ("Phân tích gộp mạng lưới tần suất (bình phương tối thiểu có trọng số trên các so sánh — Rücker "
                        "2012), hiệu ứng ngẫu nhiên với τ² mô men chung cho mạng lưới; không nhất quán: tách Q theo "
                        "thiết kế × điều trị và tách nút; xếp hạng P-score"),
        # 26/12/2026: câu này được chép vào bài, nên không nói chuyện của bộ máy tính («bộ máy chỉ cấp số liệu»)
        "ghi_chu": ("P-score là mô tả, không thay khoảng tin cậy; độ tin cậy của từng kết quả do người thẩm định đánh "
                    "giá theo CINeMA"),
        "nguon": list(NGUON)}


def so_doi_chieu(kq: Dict[str, Any]) -> Dict[str, float]:
    """Đại lượng đối chiếu với R/SPSS: hiệu ứng ngẫu nhiên từng can thiệp so với tham chiếu (te_<k>, se_<k> theo thứ tự
    can thiệp, k = 1… bỏ tham chiếu), Q, τ², Q giữa thiết kế và ước lượng trực tiếp từng thiết kế (tt_<j>, theo thứ tự
    thiết kế đã sắp)."""
    ra: Dict[str, float] = {"n_nghien_cuu": int(kq["n_nghien_cuu"]), "Q": kq["khong_dong_nhat"]["Q"],
                            "tau2": kq["khong_dong_nhat"]["tau2"], "Q_giua": kq["khong_nhat_quan"]["Q_giua"]}
    ref = kq["tham_chieu"]
    theo = {(r["can_thiep"], r["doi_chung"]): r for r in kq["ngau_nhien"]}
    for k, t in enumerate(kq["can_thiep"][1:], 1):
        r = theo[(t, ref)]
        ra[f"te_{k}"], ra[f"se_{k}"] = r["te"], r["se"]
    for j, x in enumerate(kq.get("truc_tiep_thiet_ke") or [], 1):
        ra[f"tt_{j}"] = x["te"]
    return ra


def ten_khoa_doi_chieu(ts: Dict[str, Any]) -> Sequence[str]:  # noqa: ARG001 — cùng chữ ký các bộ máy khác
    """Tên khoá cố định R ghi ra (khoá theo can thiệp/thiết kế phụ thuộc dữ liệu)."""
    return ("n_nghien_cuu", "Q", "tau2", "Q_giua")


# ─────────────────────────────── kịch bản SPSS (MATRIX — không thủ tục NMA gốc) ───────────────────────────────
def khoa_spss(py: Mapping[str, float]) -> List[str]:
    """Đại lượng SPSS so: n, Q, τ², Q giữa thiết kế và hiệu ứng ngẫu nhiên từng can thiệp so với tham chiếu; ước lượng
    trực tiếp từng thiết kế (tt_<j>) chỉ R so."""
    return [k for k in py if not k.startswith("tt_")]


def kich_ban_spss(ts: Dict[str, Any], ra_csv: str, nut: Sequence[str]) -> List[str]:
    """Thân cú pháp SPSS (sau GET DATA chung) — cùng mô hình bằng ngôn ngữ MATRIX: ma trận thiết kế từ chỉ số can thiệp,
    bình phương tối thiểu có trọng số, τ² mô men, hiệu ứng ngẫu nhiên; Q trong thiết kế bằng AGGREGATE theo cặp chỉ số.
    `nut`: danh sách can thiệp đã SẮP (cấu trúc mạng lưới — tên nút, không phải kết quả) để mã hoá chỉ số; tham chiếu
    lấy từ đặc tả như bộ máy. Số đối chiếu ghi CSV cùng tên khoá với `so_doi_chieu` (trừ tt_<j>)."""
    c = {k: str(ts[k]) for k in COT}
    nut = sorted(str(x) for x in nut)
    ref = str(ts.get("can_thiep_tham_chieu") or "").strip() or nut[0]
    thu_tu = [ref] + [t for t in nut if t != ref]
    chi_so = {t: i + 1 for i, t in enumerate(nut)}  # chỉ số theo thứ tự sắp — cặp (thấp, cao) = thiết kế của Python

    def _q(t: str) -> str:
        return "'" + t.replace("'", "''") + "'"

    k = len(thu_tu) - 1
    x = [f"nm_x{j}" for j in range(1, k + 1)]
    ten = ["n_nghien_cuu", "Q", "tau2", "Q_giua", *[f"te_{j}" for j in range(1, k + 1)],
           *[f"se_{j}" for j in range(1, k + 1)]]
    luu = f"SAVE TRANSLATE /OUTFILE='{ra_csv}' /TYPE=CSV /ENCODING='UTF8' /FIELDNAMES /CELLS=VALUES /REPLACE /KEEP="
    return [
        "COMPUTE nm_s1 = 0.", "COMPUTE nm_s2 = 0.",
        *[f"IF (LTRIM(RTRIM({c['can_thiep_1']})) = {_q(t)}) nm_s1 = {i}." for t, i in chi_so.items()],
        *[f"IF (LTRIM(RTRIM({c['can_thiep_2']})) = {_q(t)}) nm_s2 = {i}." for t, i in chi_so.items()],
        "SELECT IF (nm_s1 > 0 AND nm_s2 > 0).", "EXECUTE.",
        f"COMPUTE nm_y = {c['hieu_ung']}.", f"COMPUTE nm_v = {c['sai_so']}**2.",
        *[f"COMPUTE {xv} = (nm_s1 = {chi_so[t]}) - (nm_s2 = {chi_so[t]})." for xv, t in zip(x, thu_tu[1:])],
        "* Thiết kế = cặp chỉ số (thấp, cao); hiệu ứng quy về hướng thấp so với cao như bộ máy.",
        "COMPUTE nm_lo = MIN(nm_s1, nm_s2).", "COMPUTE nm_hi = MAX(nm_s1, nm_s2).",
        "COMPUTE nm_yh = nm_y * ((nm_s1 < nm_s2) - (nm_s1 > nm_s2)).",
        "COMPUTE nm_w = 1 / nm_v.", "COMPUTE nm_wy = nm_w * nm_yh.",
        "AGGREGATE /OUTFILE=* MODE=ADDVARIABLES /BREAK=nm_lo nm_hi /nm_sw=SUM(nm_w) /nm_swy=SUM(nm_wy).",
        "COMPUTE nm_qi = nm_w * (nm_yh - nm_swy / nm_sw)**2.",
        "AGGREGATE /OUTFILE=* MODE=ADDVARIABLES /nm_qt=SUM(nm_qi).",
        "MATRIX.",
        "GET Y /VARIABLES=nm_y.", "GET V /VARIABLES=nm_v.", f"GET X /VARIABLES={' '.join(x)}.",
        "GET QT /VARIABLES=nm_qt.",
        "COMPUTE N = NROW(Y).", "COMPUTE K = NCOL(X).",
        "COMPUTE W = MDIAG(1 / V).", "COMPUTE C = INV(T(X) * W * X).", "COMPUTE D = C * T(X) * W * Y.",
        "COMPUTE R = Y - X * D.", "COMPUTE Q = T(R) * W * R.", "COMPUTE DFQ = N - K.",
        "COMPUTE MAU = TRACE(W) - TRACE(C * T(X) * W * W * X).", "COMPUTE TAU2 = 0.",
        "DO IF DFQ > 0.", "COMPUTE TAU2 = MMAX({0, (Q - DFQ) / MAU}).", "END IF.",
        "COMPUTE WR = MDIAG(1 / (V + TAU2)).", "COMPUTE CR = INV(T(X) * WR * X).",
        "COMPUTE DR = CR * T(X) * WR * Y.", "COMPUTE SER = SQRT(DIAG(CR)).",
        "COMPUTE QG = MMAX({0, Q - QT(1, 1)}).",
        "COMPUTE KQ = {N, Q, TAU2, QG, T(DR), T(SER)}.",
        f"SAVE KQ /OUTFILE=* /VARIABLES={' '.join(ten)}.",
        "END MATRIX.",
        f"FORMATS {' '.join(ten)} (F24.15).", luu + " ".join(ten) + "."]


# ─────────────────────────────── kịch bản R (base R, không gói) ───────────────────────────────
def kich_ban_r(ts: Dict[str, Any]) -> str:
    """Thân kịch bản R (sau phần đầu chung đọc `df` và hàm `ghi`) — tính ĐỘC LẬP với Python bằng ma trận base R (không
    cần gói netmeta): cùng mô hình bình phương tối thiểu có trọng số, τ² mô men, tách Q theo thiết kế."""
    c = {k: str(ts[k]) for k in COT}
    ref = str(ts.get("can_thiep_tham_chieu") or "")
    return "\n".join([
        f'd <- df[!(is.na(df[["{c["nhan_nghien_cuu"]}"]]) | df[["{c["nhan_nghien_cuu"]}"]] == ""), ]',
        f't1 <- trimws(as.character(d[["{c["can_thiep_1"]}"]])); t2 <- trimws(as.character(d[["{c["can_thiep_2"]}"]]))',
        f'y <- as.numeric(d[["{c["hieu_ung"]}"]]); v <- as.numeric(d[["{c["sai_so"]}"]])^2',
        f'nut <- sort(unique(c(t1, t2)), method = "radix"); ref <- "{ref}"; if (ref == "") ref <- nut[1]',
        "nut <- c(ref, setdiff(nut, ref)); cot <- nut[-1]",
        "X <- matrix(0, length(y), length(cot)); colnames(X) <- cot",
        "for (i in seq_along(y)) { if (t1[i] %in% cot) X[i, t1[i]] <- 1; if (t2[i] %in% cot) X[i, t2[i]] <- -1 }",
        "gls <- function(w) { A <- t(X) %*% (w * X); C <- solve(A); dd <- C %*% t(X) %*% (w * y)",
        "  list(d = drop(dd), C = C, Q = sum(w * (y - X %*% dd)^2)) }",
        "f <- gls(1 / v); dfq <- length(y) - length(cot); w <- 1 / v; A <- t(X) %*% (w * X)",
        "mau <- sum(w) - sum(diag(solve(A, t(X) %*% (w^2 * X))))",
        "tau2 <- if (dfq > 0) max(0, (f$Q - dfq) / mau) else 0",
        "r <- gls(1 / (v + tau2))",
        'ghi("n_nghien_cuu", length(y)); ghi("Q", f$Q); ghi("tau2", tau2)',
        'for (k in seq_along(cot)) { ghi(paste0("te_", k), r$d[k]); ghi(paste0("se_", k), sqrt(r$C[k, k])) }',
        # thứ tự thiết kế như Python (cặp tên theo điểm mã ⇒ cặp THỨ HẠNG nút, khoá số a·(K+1)+b). 11/12/2026 (lượt
        # trọn vòng 3): bản cũ ghép chuỗi bằng ký tự \001 rồi sort radix — R báo «Character encoding must be UTF-8,
        # Latin-1 or bytes» khi tên can thiệp có dấu («Giả dược») ⇒ thiếu tt_<j>, Q_giua, kiểm chéo R LỆCH
        "hang <- sort(unique(c(t1, t2)), method = \"radix\"); s1 <- match(t1, hang); s2 <- match(t2, hang)",
        "dau <- s1 < s2; tk <- pmin(s1, s2) * (length(hang) + 1) + pmax(s1, s2)",
        "yh <- ifelse(dau, y, -y); ds <- sort(unique(tk)); qt <- 0",
        "for (j in seq_along(ds)) { s <- tk == ds[j]; ww <- 1 / v[s]; m <- sum(ww * yh[s]) / sum(ww)",
        '  qt <- qt + sum(ww * (yh[s] - m)^2); ghi(paste0("tt_", j), m) }',
        'ghi("Q_giua", max(0, f$Q - qt))',
    ]) + "\n"
