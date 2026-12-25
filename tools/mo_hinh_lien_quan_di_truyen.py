#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""mo_hinh_lien_quan_di_truyen.py — phân tích NGHIÊN CỨU LIÊN QUAN DI TRUYỀN (genetic association, bệnh–chứng).

Vì sao (17/12/2026, loại 12/23 của phạm vi mọi loại nghiên cứu): nghiên cứu liên quan di truyền so KIỂU GEN của một
biến thể giữa nhóm bệnh và nhóm chứng. Mã chuỗi bệnh–chứng của G6 chạy hồi quy logistic không điều kiện trên phơi
nhiễm nhị phân hoặc liên tục — không có đường cho bốn việc mà chuẩn báo cáo STREGA 2009 (PMID 19189221,
doi:10.1007/s10654-008-9302-y) đòi ở mọi nghiên cứu liên quan di truyền:
  (1) bảng tần số KIỂU GEN và tần số alen của cả hai nhóm (STREGA 15 — «reporting of descriptive and outcome data»);
  (2) cân bằng Hardy–Weinberg ở nhóm CHỨNG, bằng kiểm định CHÍNH XÁC (STREGA 9c, 15b): χ² hiệu chỉnh lệch loại I ngay
      ở cỡ mẫu lớn khi alen thứ yếu hiếm (Wigginton, Cutler & Abecasis 2005, Am J Hum Genet 76:887–93, PMID 15789306,
      doi:10.1086/429864) — kiểm định chính xác là chốt chất lượng kiểu gen, KHÔNG phải kiểm định liên quan;
  (3) phân tích theo KIỂU GEN, không theo alen: coi mỗi alen là một quan sát độc lập làm gấp đôi cỡ mẫu giả và chỉ hợp
      lệ khi cân bằng Hardy–Weinberg đúng (Sasieni 1997, Biometrics 53:1253–61, PMID 9423247) ⇒ kiểm định xu hướng
      Cochran–Armitage trên bảng 2 × 3 và hồi quy logistic theo số bản sao alen;
  (4) nêu rõ MÔ HÌNH DI TRUYỀN định trước và báo các mô hình thay thế (STREGA 12a).

Dữ liệu: MỘT dòng mỗi người —
  nhóm        0 = chứng, 1 = ca (kết cục nhị phân của mã chuỗi bệnh–chứng);
  kiểu gen    SỐ BẢN SAO alen thứ yếu: 0 (đồng hợp alen chính), 1 (dị hợp), 2 (đồng hợp alen thứ yếu);
  hiệp biến   (tuỳ chọn) biến số — gồm cả thành phần chính của di truyền quần thể khi có (STREGA 9a: phân tầng quần
              thể hiệu chỉnh bằng thành phần chính — Price 2006, Nat Genet 38:904–9, PMID 16862161, doi:10.1038/ng1847;
              bộ máy KHÔNG tự tính thành phần chính, chỉ nhận cột đã có).

Mô hình chính (định trước ở SAP): CỘNG TÍNH theo thang log-odds — hồi quy logistic y ~ 1 + g + hiệp biến, g ∈ {0, 1, 2}
⇒ ước lượng chính là tỷ số chênh cho MỖI BẢN SAO alen thứ yếu = exp(β_g), KTC 95% Wald; Newton–Raphson, thông tin
Fisher (= glm binomial của R).
Báo kèm: tần số kiểu gen và alen hai nhóm, tần số alen thứ yếu (MAF) kèm KTC 95% Wilson ở chứng; kiểm định chính xác
Hardy–Weinberg ở chứng (p hai phía theo Wigginton 2005, kèm χ² hiệu chỉnh Yates để đối chiếu — chỉ để thấy chênh lệch,
không thay kết luận); kiểm định xu hướng Cochran–Armitage (điểm 0, 1, 2; χ² 1 bậc tự do, phương sai dưới giả thuyết
không của thiết kế bệnh–chứng có số ca và số chứng cố định); mô hình TRỘI (g ≥ 1) và LẶN (g = 2); mô hình KIỂU GEN 2
bậc tự do (dị hợp và đồng hợp so với đồng hợp alen chính, kiểm định tỷ số hợp lý 2 bậc tự do) — các mô hình thay thế
này là PHÂN TÍCH BỔ SUNG, không thay ước lượng chính sau khi xem dữ liệu.
Có hiệp biến ⇒ báo thêm ước lượng THÔ (STROBE 2007 mục 16a; STREGA giữ nguyên mục này): cùng mô hình cộng tính, chỉ
kiểu gen.

Lưu ý diễn giải (luôn báo — không phải lỗi dữ liệu): liên quan không đồng nghĩa với nhân quả ở mức phân tử; lệch cân
bằng Hardy–Weinberg ở nhóm chứng thường là dấu hiệu LỖI ĐỊNH KIỂU GEN hoặc quần thể bị phân tầng/giao phối cận huyết,
nên kiểm trước khi diễn giải liên quan (Wigginton 2005; STREGA 9c); một biến thể liên quan có thể chỉ là chỉ điểm của
biến thể gây bệnh ở gần do mất cân bằng liên kết.

Từ chối (TuChoi — không đoán): giá trị không phải số; nhóm ngoài {0, 1}; kiểu gen ngoài {0, 1, 2}; thiếu một trong hai
nhóm; biến thể ĐƠN HÌNH trong mẫu (không có alen thứ yếu, hoặc mọi người cùng một kiểu gen); vai trùng cột; tên hiệp
biến trùng khoá dành riêng; quá ít người (n − p < 2); ma trận thiết kế suy biến; tách hoàn toàn (hệ số phân kỳ);
Newton–Raphson không hội tụ. Mô hình 2 bậc tự do, trội hoặc lặn mà một ô rỗng ⇒ KHÔNG ước lượng mô hình đó (ghi cảnh
báo), ước lượng chính vẫn báo.

Kiểm chéo (phan_tich_thiet_ke_dac_thu, loại `di_truyen`): R glm(binomial, logit) cho mô hình cộng tính, mô hình thô và
mô hình 2 bậc tự do (kèm anova test = "LRT"), kiểm định chính xác Hardy–Weinberg cài lại bằng công thức đệ quy của
Wigginton 2005 trong chính kịch bản R, kiểm định xu hướng tính trực tiếp từ bảng 2 × 3 — tính ĐỘC LẬP; SPSS GENLIN
BINOMIAL LINK=LOGIT (REFERENCE=FIRST ⇒ mô hình hoá P(ca)) cho mô hình cộng tính và mô hình 2 bậc tự do. Tần số, MAF,
Hardy–Weinberg, xu hướng, log hợp lý và n chỉ R kiểm.

Ngoài phạm vi (từ chối hoặc ghi rõ, không tự chọn thay): nhiều biến thể cùng lúc và hiệu chỉnh đa so sánh toàn hệ gen;
suy luận kiểu đơn bội (haplotype) và mất cân bằng liên kết; gán kiểu gen thiếu (imputation); TÍNH thành phần chính từ
dữ liệu kiểu gen (bộ máy chỉ nhận cột đã có); phân tích gia đình (TDT, người có họ hàng — bộ máy coi mọi người độc
lập); tương tác gen–gen và gen–môi trường; biến thể trên nhiễm sắc thể giới tính.
Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence

Z975 = 1.959963984540054
#: hệ số phân kỳ của Newton–Raphson ⇒ tách hoàn toàn
BETA_PHAN_KY = 50.0
#: khoá dành riêng của bảng hệ số (hiệp biến không được trùng)
KHOA_RIENG = ("hang_so", "kieu_gen", "di_hop", "dong_hop_thu_yeu")
#: nhãn kiểu gen theo số bản sao alen thứ yếu (dùng cho bảng tần số và bản thảo)
NHAN_KIEU_GEN = {"0": "đồng hợp alen chính", "1": "dị hợp", "2": "đồng hợp alen thứ yếu"}
#: p của kiểm định chính xác Hardy–Weinberg dưới ngưỡng này ⇒ cảnh báo chất lượng kiểu gen (STREGA 9c; ngưỡng quy ước
#: của khuôn SAP §5 — SAP định trước cách xử lý, bộ máy không tự loại biến thể)
HWE_CANH_BAO = 0.001
NGUON = [
    "Little J và cs. Eur J Epidemiol 2009;24:37-55 (PMID 19189221, doi:10.1007/s10654-008-9302-y) — STREGA: phần bổ "
    "sung của STROBE cho nghiên cứu liên quan di truyền (Hardy–Weinberg, lỗi định kiểu gen, phân tầng quần thể)",
    "Wigginton JE, Cutler DJ, Abecasis GR. Am J Hum Genet 2005;76:887-93 (PMID 15789306, doi:10.1086/429864) — kiểm "
    "định chính xác cân bằng Hardy–Weinberg (χ² lệch loại I khi alen thứ yếu hiếm)",
    "Sasieni PD. Biometrics 1997;53:1253-61 (PMID 9423247) — phân tích theo kiểu gen, không theo alen; kiểm định xu "
    "hướng tương đương kiểm định theo alen khi cân bằng Hardy–Weinberg đúng",
    "Price AL và cs. Nat Genet 2006;38:904-9 (PMID 16862161, doi:10.1038/ng1847) — hiệu chỉnh phân tầng quần thể bằng "
    "thành phần chính",
]
LUU_Y_LIEN_QUAN = ("liên quan thống kê của một biến thể không đồng nghĩa với nhân quả ở mức phân tử: biến thể được "
                   "báo có thể chỉ là chỉ điểm của biến thể gây bệnh ở gần do mất cân bằng liên kết, và phân tầng "
                   "quần thể còn sót có thể sinh liên quan giả (STREGA 2009; Price 2006)")


#: thiết lập của phép ước lượng (STREGA 2009 mục 12a đòi nêu tuỳ chọn phần mềm); câu ở bản thảo lấy từ hai hằng này
VONG_TOI_DA, SO_MU_DUNG = 100, 12


class TuChoi(RuntimeError):
    """Dữ liệu/đặc tả không phân tích được đúng phương pháp — dừng, không đoán."""


def _np():
    import numpy as np  # noqa: PLC0415

    return np


def _so(v: Any, ten: str, i: int) -> float:
    try:
        x = float(v)
    except (TypeError, ValueError) as e:
        raise TuChoi(f"liên quan di truyền — dòng {i}: «{ten}» = {v!r} không phải số ({e})") from e
    if not math.isfinite(x):
        raise TuChoi(f"liên quan di truyền — dòng {i}: «{ten}» = {v!r} không hữu hạn")
    return x


# ─────────────────────────────── dữ liệu ───────────────────────────────
def chuan_bi(hang: List[Dict[str, Any]], nhom: str, kieu_gen: str,
             hiep_bien: Optional[Sequence[str]] = None) -> Dict[str, Any]:
    """y (1 = ca), g (số bản sao alen thứ yếu 0/1/2), ma trận thiết kế X = [1, g, hiệp biến]."""
    np = _np()
    hb = [str(c) for c in (hiep_bien or [])]
    vai = [nhom, kieu_gen, *hb]
    if len(set(vai)) != len(vai):
        raise TuChoi(f"liên quan di truyền — vai trùng cột: {vai} (nhóm, kiểu gen, hiệp biến phải là các cột khác "
                     "nhau)")
    trung = [c for c in hb if c in KHOA_RIENG]
    if trung:
        raise TuChoi(f"liên quan di truyền — tên hiệp biến trùng khoá dành riêng {KHOA_RIENG}: {trung}")
    y, g, H = [], [], []
    for i, r in enumerate(hang, 1):
        v = _so(r.get(nhom), nhom, i)
        if v not in (0.0, 1.0):
            raise TuChoi(f"liên quan di truyền — dòng {i}: nhóm «{nhom}» = {r.get(nhom)!r} phải là 0 (chứng) hoặc 1 "
                         "(ca)")
        k = _so(r.get(kieu_gen), kieu_gen, i)
        if k not in (0.0, 1.0, 2.0):
            raise TuChoi(f"liên quan di truyền — dòng {i}: kiểu gen «{kieu_gen}» = {r.get(kieu_gen)!r} phải là số bản "
                         "sao alen thứ yếu 0, 1 hoặc 2")
        y.append(v)
        g.append(k)
        H.append([_so(r.get(c), c, i) for c in hb])
    n, p = len(y), 2 + len(hb)
    if n - p < 2:
        raise TuChoi(f"liên quan di truyền — {n} người cho {p} tham số (cần n − p ≥ 2)")
    y, g = np.array(y, float), np.array(g, float)
    n_ca, n_chung = int(y.sum()), int((1 - y).sum())
    if n_ca == 0 or n_chung == 0:
        raise TuChoi(f"liên quan di truyền — thiếu một nhóm (ca {n_ca}, chứng {n_chung}): cần cả ca và chứng")
    if float(np.ptp(g)) == 0.0:
        raise TuChoi(f"liên quan di truyền — biến thể ĐƠN HÌNH trong mẫu: mọi người cùng kiểu gen «{kieu_gen}» = "
                     f"{g[0]:.0f} bản sao alen thứ yếu")
    X = np.column_stack([np.ones(n), g, *(np.array(H, float).T if hb else [])])
    if np.linalg.matrix_rank(X) < X.shape[1]:
        raise TuChoi("liên quan di truyền — ma trận thiết kế suy biến (kiểu gen/hiệp biến cộng tuyến hoàn toàn)")
    return {"y": y, "g": g, "X": X, "hiep_bien": hb, "ten": ["hang_so", "kieu_gen", *hb],
            "n_ca": n_ca, "n_chung": n_chung}


def dem_kieu_gen(y, g) -> Dict[str, Dict[str, int]]:
    """Bảng 2 × 3: số người theo kiểu gen (0/1/2) của nhóm ca và nhóm chứng."""
    np = _np()
    ra: Dict[str, Dict[str, int]] = {}
    for ten, m in (("ca", y == 1), ("chung", y == 0)):
        ra[ten] = {str(k): int(np.sum(m & (g == k))) for k in (0, 1, 2)}
    return ra


def _maf(d: Mapping[str, int]) -> Dict[str, Any]:
    """Tần số alen thứ yếu của một nhóm: (n₁ + 2n₂)/(2n), KTC 95% Wilson trên 2n alen."""
    n = d["0"] + d["1"] + d["2"]
    if n == 0:
        return {"n": 0, "so_alen": 0, "maf": None, "ci_95": None}
    k, m = d["1"] + 2 * d["2"], 2 * n
    ph = k / m
    z2 = Z975 * Z975
    giua = (ph + z2 / (2 * m)) / (1 + z2 / m)
    nua = Z975 * math.sqrt(ph * (1 - ph) / m + z2 / (4 * m * m)) / (1 + z2 / m)
    return {"n": n, "so_alen": m, "maf": ph, "ci_95": [max(0.0, giua - nua), min(1.0, giua + nua)]}


# ─────────────── cân bằng Hardy–Weinberg: kiểm định chính xác (Wigginton 2005) ───────────────
def hwe_chinh_xac(n_aa: int, n_ab: int, n_bb: int) -> Dict[str, Any]:
    """p hai phía của kiểm định CHÍNH XÁC Hardy–Weinberg (Wigginton, Cutler & Abecasis 2005, PMID 15789306).

    Số alen thứ yếu `n_b` = n_ab + 2·n_bb và tổng số người cố định; xác suất của từng số dị hợp có thể có tính bằng
    công thức đệ quy quanh số dị hợp kỳ vọng, rồi cộng mọi cấu hình có xác suất ≤ xác suất của cấu hình quan sát
    (định nghĩa p hai phía của bài báo). Đồng thời trả χ² Pearson HIỆU CHỈNH Yates để thấy chênh lệch — χ² KHÔNG thay
    kết luận (ở alen thứ yếu hiếm, χ² cho sai số loại I vượt mức ngay với cỡ mẫu lớn)."""
    n = n_aa + n_ab + n_bb
    if n == 0:
        raise TuChoi("Hardy–Weinberg — không có người nào trong nhóm")
    n_b = n_ab + 2 * n_bb          # số alen thứ yếu (rare)
    n_a = n_ab + 2 * n_aa         # số alen chính
    if n_b > n_a:                  # bài báo tham số hoá theo alen HIẾM; hoán vai khi cần (p không đổi)
        n_a, n_b = n_b, n_a
    if n_b == 0:
        return {"n": n, "p_chinh_xac": 1.0, "chi_binh_phuong": None, "p_chi_binh_phuong": None,
                "di_hop_quan_sat": n_ab, "di_hop_ky_vong": 0.0, "ghi_chu": "không có alen thứ yếu trong nhóm"}
    # bước 1: xác suất tương đối của mọi số dị hợp cùng tính chẵn lẻ với n_b, neo ở số dị hợp kỳ vọng
    # (floor đúng như bài báo; n_b ≥ 1 ⇒ giua + 1 ≤ n_b nên vòng lặp dưới luôn hợp lệ)
    giua = (n_b * n_a) // (2 * n)
    if (n_b - giua) % 2 != 0:
        giua += 1
    w = {giua: 1.0}
    # xuống: số dị hợp giảm 2 ⇒ hai đồng hợp tăng 1 mỗi loại
    h = giua
    while h >= 2:
        n_bb_h = (n_b - h) // 2
        n_aa_h = (n_a - h) // 2
        w[h - 2] = w[h] * h * (h - 1.0) / (4.0 * (n_bb_h + 1.0) * (n_aa_h + 1.0))
        h -= 2
    # lên: số dị hợp tăng 2 ⇒ hai đồng hợp giảm 1 mỗi loại
    h = giua
    while h <= n_b - 2:
        n_bb_h = (n_b - h) // 2
        n_aa_h = (n_a - h) // 2
        w[h + 2] = w[h] * 4.0 * n_bb_h * n_aa_h / ((h + 2.0) * (h + 1.0))
        h += 2
    tong = sum(w.values())
    pq = w.get(n_ab)
    if pq is None:                 # n_ab không cùng tính chẵn lẻ với n_b ⇒ bảng không thể có
        raise TuChoi(f"Hardy–Weinberg — bảng kiểu gen không nhất quán (dị hợp {n_ab}, alen thứ yếu {n_b})")
    nguong = pq / tong * (1.0 + 1e-12)
    p = sum(v / tong for v in w.values() if v / tong <= nguong)
    # χ² Pearson hiệu chỉnh Yates, chỉ để đối chiếu
    pa = n_a / (2.0 * n)
    kv = [n * pa * pa, 2.0 * n * pa * (1 - pa), n * (1 - pa) * (1 - pa)]
    qs = [(n_a - n_ab) / 2.0, float(n_ab), (n_b - n_ab) / 2.0]
    x2 = (sum((abs(o - e) - 0.5) ** 2 / e for o, e in zip(qs, kv) if e > 0) if min(kv) > 0 else None)
    p_x2 = None
    if x2 is not None:
        from scipy.stats import chi2  # noqa: PLC0415

        p_x2 = float(chi2.sf(x2, 1))
    return {"n": n, "p_chinh_xac": min(1.0, p), "chi_binh_phuong": x2, "p_chi_binh_phuong": p_x2,
            "di_hop_quan_sat": n_ab, "di_hop_ky_vong": 2.0 * n * pa * (1 - pa)}


def xu_huong_armitage(dem: Mapping[str, Mapping[str, int]]) -> Dict[str, Any]:
    """Kiểm định xu hướng Cochran–Armitage trên bảng 2 × 3 với điểm 0, 1, 2 (Sasieni 1997, PMID 9423247).

    U = Σ xᵢ(aᵢ − nᵢR/N) với aᵢ số ca, nᵢ tổng người của kiểu gen i, R tổng ca, N tổng người; phương sai dưới giả
    thuyết không Var₀(U) = R(N − R)/N³ · (N Σ xᵢ²nᵢ − (Σ xᵢnᵢ)²); χ² = U²/Var₀(U), 1 bậc tự do."""
    from scipy.stats import chi2  # noqa: PLC0415

    x = (0.0, 1.0, 2.0)
    a = [dem["ca"][str(k)] for k in (0, 1, 2)]
    b = [dem["chung"][str(k)] for k in (0, 1, 2)]
    nn = [a[k] + b[k] for k in range(3)]
    N, R = float(sum(nn)), float(sum(a))
    s1 = sum(x[k] * nn[k] for k in range(3))
    s2 = sum(x[k] * x[k] * nn[k] for k in range(3))
    u = sum(x[k] * (a[k] - nn[k] * R / N) for k in range(3))
    var0 = R * (N - R) / (N ** 3) * (N * s2 - s1 * s1)
    if var0 <= 0:
        return {"u": u, "var_0": var0, "chi_binh_phuong": None, "p": None,
                "ghi_chu": "phương sai bằng 0 (chỉ một kiểu gen xuất hiện)"}
    x2 = u * u / var0
    return {"u": u, "var_0": var0, "chi_binh_phuong": x2, "p": float(chi2.sf(x2, 1))}


def cau_thiet_lap(kq: Mapping[str, Any]) -> str:  # noqa: ARG001 — cùng chữ ký với `mo_hinh_mr`
    """Tuỳ chọn của phép ước lượng, viết cho mục Phương pháp (STREGA 2009 mục 12a)."""
    mu = str(-SO_MU_DUNG).translate(str.maketrans("-0123456789", "⁻⁰¹²³⁴⁵⁶⁷⁸⁹"))
    return ("hệ số logistic ước lượng bằng hợp lý cực đại với thuật toán Newton–Raphson, thiết lập tối đa "
            f"{VONG_TOI_DA} vòng lặp và dừng khi mọi hệ số đổi dưới 10{mu}")


# ─────────────────────────────── hồi quy logistic ───────────────────────────────
def khop_logistic(X, y) -> Dict[str, Any]:
    """Hồi quy logistic y ~ X (Newton–Raphson, thông tin Fisher = glm binomial của R). Trả β̂, phương sai, log hợp lý."""
    np = _np()
    b = np.zeros(X.shape[1])
    buoc = np.full(X.shape[1], np.inf)
    for _ in range(VONG_TOI_DA):
        eta = X @ b
        if np.max(np.abs(eta)) > 700:
            raise TuChoi("liên quan di truyền — mô hình phân kỳ (exp tràn số): tách hoàn toàn")
        p = 1.0 / (1.0 + np.exp(-eta))
        info = (X * (p * (1 - p))[:, None]).T @ X
        try:
            buoc = np.linalg.solve(info, X.T @ (y - p))
        except np.linalg.LinAlgError as e:
            raise TuChoi("liên quan di truyền — ma trận thông tin suy biến (tách hoàn toàn)") from e
        b = b + buoc
        if not np.all(np.isfinite(b)) or np.max(np.abs(b)) > BETA_PHAN_KY:
            raise TuChoi("liên quan di truyền — hệ số phân kỳ: tách hoàn toàn hoặc gần hoàn toàn (một ô kiểu gen × "
                         "nhóm rỗng hoặc gần rỗng)")
        if np.max(np.abs(buoc)) < float(f"1e-{SO_MU_DUNG}"):
            break
    if np.max(np.abs(buoc)) > 1e-8:
        raise TuChoi(f"liên quan di truyền — Newton–Raphson không hội tụ sau {VONG_TOI_DA} vòng")
    eta = X @ b
    p = 1.0 / (1.0 + np.exp(-eta))
    info = (X * (p * (1 - p))[:, None]).T @ X
    ll = float(np.sum(y * np.log(np.clip(p, 1e-300, 1.0)) + (1 - y) * np.log(np.clip(1 - p, 1e-300, 1.0))))
    return {"beta": b, "var": np.linalg.inv(info), "ll": ll}


def _bang_he_so(ten: Sequence[str], beta, var) -> Dict[str, Dict[str, Any]]:
    ra = {}
    for k, nm in enumerate(ten):
        b, s = float(beta[k]), float(math.sqrt(var[k, k]))
        z = b / s
        ra[nm] = {"uoc": b, "se": s, "z": z, "p": math.erfc(abs(z) / math.sqrt(2)),
                  "ci_95": [b - Z975 * s, b + Z975 * s]}
    return ra


def _or(h: Mapping[str, Any]) -> Dict[str, Any]:
    return {"uoc": math.exp(h["uoc"]), "ci_95": [math.exp(h["ci_95"][0]), math.exp(h["ci_95"][1])], "p": h["p"],
            "log_uoc": h["uoc"], "log_se": h["se"]}


def _mo_hinh_phu(y, g, H, ten_hb: Sequence[str], dang: str) -> Optional[Dict[str, Any]]:
    """Mô hình di truyền thay thế: `troi` (g ≥ 1), `lan` (g = 2) — None khi một nhóm của biến nhị phân rỗng."""
    np = _np()
    z = (g >= 1).astype(float) if dang == "troi" else (g >= 2).astype(float)
    if float(z.sum()) in (0.0, float(len(z))):
        return None
    X = np.column_stack([np.ones(len(y)), z, *(H.T if len(ten_hb) else [])])
    if np.linalg.matrix_rank(X) < X.shape[1]:
        return None
    m = khop_logistic(X, y)
    hs = _bang_he_so(["hang_so", "mang_alen" if dang == "troi" else "dong_hop_thu_yeu", *ten_hb], m["beta"], m["var"])
    khoa = "mang_alen" if dang == "troi" else "dong_hop_thu_yeu"
    return {"he_so": hs, "or": _or(hs[khoa]), "ll": m["ll"]}


def _mo_hinh_2df(y, g, H, ten_hb: Sequence[str], ll_hang_so: float) -> Optional[Dict[str, Any]]:
    """Mô hình KIỂU GEN 2 bậc tự do: dị hợp và đồng hợp alen thứ yếu so với đồng hợp alen chính, kèm kiểm định tỷ số
    hợp lý 2 bậc tự do so với mô hình chỉ hằng số (và hiệp biến). None khi một kiểu gen vắng trong mẫu."""
    np = _np()
    from scipy.stats import chi2  # noqa: PLC0415

    d1, d2 = (g == 1).astype(float), (g == 2).astype(float)
    if float(d1.sum()) == 0.0 or float(d2.sum()) == 0.0:
        return None
    X = np.column_stack([np.ones(len(y)), d1, d2, *(H.T if len(ten_hb) else [])])
    if np.linalg.matrix_rank(X) < X.shape[1]:
        return None
    m = khop_logistic(X, y)
    hs = _bang_he_so(["hang_so", "di_hop", "dong_hop_thu_yeu", *ten_hb], m["beta"], m["var"])
    lr = 2.0 * (m["ll"] - ll_hang_so)
    return {"he_so": hs, "or_di_hop": _or(hs["di_hop"]), "or_dong_hop": _or(hs["dong_hop_thu_yeu"]),
            "ll": m["ll"], "lr": lr, "df": 2, "p": float(chi2.sf(max(lr, 0.0), 2))}


# ─────────────────────────────── phân tích ───────────────────────────────
def phan_tich(hang: List[Dict[str, Any]], nhom: str, kieu_gen: str,
              hiep_bien: Optional[Sequence[str]] = None) -> Dict[str, Any]:
    """Phân tích liên quan di truyền (xem docstring mô-đun). Trả kết quả đầy đủ cho tóm tắt G6 + bảng kết quả."""
    np = _np()
    d = chuan_bi(hang, nhom, kieu_gen, hiep_bien)
    y, g, X, ten, hb = d["y"], d["g"], d["X"], d["ten"], d["hiep_bien"]
    H = X[:, 2:] if hb else np.zeros((len(y), 0))
    canh_bao: List[str] = []
    m = khop_logistic(X, y)
    he_so = _bang_he_so(ten, m["beta"], m["var"])
    dem = dem_kieu_gen(y, g)
    hwe = hwe_chinh_xac(dem["chung"]["0"], dem["chung"]["1"], dem["chung"]["2"])
    if hwe["p_chinh_xac"] < HWE_CANH_BAO:
        canh_bao.append(f"lệch cân bằng Hardy–Weinberg ở nhóm chứng (kiểm định chính xác p = "
                        f"{hwe['p_chinh_xac']:.2e} < {HWE_CANH_BAO:g}) — kiểm lỗi định kiểu gen và phân tầng quần thể "
                        "trước khi diễn giải liên quan; xử lý theo SAP §5")
    # mô hình chỉ hằng số (+ hiệp biến) làm nền cho kiểm định tỷ số hợp lý 2 bậc tự do
    X0 = np.column_stack([np.ones(len(y)), *(H.T if hb else [])])
    ll0 = khop_logistic(X0, y)["ll"]
    tho = None
    if hb:
        try:
            m_tho = khop_logistic(X[:, :2], y)
        except TuChoi as e:
            canh_bao.append(f"không ước lượng được mô hình thô (chỉ kiểu gen): {e} — chỉ báo ước lượng hiệu chỉnh")
        else:
            h0 = _bang_he_so(ten[:2], m_tho["beta"], m_tho["var"])
            tho = {"he_so": h0, "or": _or(h0["kieu_gen"]), "ll": m_tho["ll"]}
    mh = {"troi": _mo_hinh_phu(y, g, H, hb, "troi"), "lan": _mo_hinh_phu(y, g, H, hb, "lan"),
          "kieu_gen_2df": _mo_hinh_2df(y, g, H, hb, ll0)}
    for k, nhan in (("troi", "trội"), ("lan", "lặn"), ("kieu_gen_2df", "kiểu gen 2 bậc tự do")):
        if mh[k] is None:
            canh_bao.append(f"không ước lượng được mô hình {nhan} (một ô kiểu gen rỗng hoặc cộng tuyến) — mô hình "
                            "cộng tính định trước vẫn là ước lượng chính")
    return {
        "n": int(len(y)), "n_ca": d["n_ca"], "n_chung": d["n_chung"], "so_tham_so": int(X.shape[1]),
        "cot": {"nhom": nhom, "kieu_gen": kieu_gen, "hiep_bien": list(hb)},
        "dem_kieu_gen": dem, "maf": {"ca": _maf(dem["ca"]), "chung": _maf(dem["chung"])},
        "hwe_chung": hwe, "xu_huong": xu_huong_armitage(dem),
        "he_so": he_so, "or_moi_alen": _or(he_so["kieu_gen"]), "ll": m["ll"], "ll_hang_so": ll0,
        "tho": tho, "mo_hinh_khac": mh, "canh_bao": canh_bao, "luu_y": LUU_Y_LIEN_QUAN, "nguon": list(NGUON),
        "phuong_phap": ("Hồi quy logistic không điều kiện theo mô hình CỘNG TÍNH định trước (số bản sao alen thứ yếu "
                        "0/1/2)"
                        + (", hiệu chỉnh " + ", ".join(f"`{x}`" for x in hb) if hb else "")
                        + "; tỷ số chênh cho mỗi bản sao alen thứ yếu, KTC 95% Wald; cân bằng Hardy–Weinberg ở nhóm "
                        "chứng bằng kiểm định chính xác (Wigginton 2005); kiểm định xu hướng Cochran–Armitage trên "
                        "bảng kiểu gen (Sasieni 1997); mô hình trội, lặn và kiểu gen 2 bậc tự do là phân tích bổ sung"),
    }


def so_doi_chieu(kq: Dict[str, Any]) -> Dict[str, float]:
    """Đại lượng đối chiếu với R/SPSS (số Python thuần) — MỘT nguồn tên khoá cho kịch bản R và bộ đọc OXML.
    n · n_ca · n_chung · b_<k>_uoc/_se (logistic cộng tính) · ll · maf_ca/maf_chung · hwe_p · xh_chi (Armitage) ·
    tho_b_kieu_gen_uoc/_se · troi_b_uoc/_se · lan_b_uoc/_se · g2_b_di_hop_uoc/_se, g2_b_dong_hop_uoc/_se, g2_lr."""
    ra: Dict[str, float] = {"n": int(kq["n"]), "n_ca": int(kq["n_ca"]), "n_chung": int(kq["n_chung"])}
    for k, v in kq["he_so"].items():
        ra |= {f"b_{k}_uoc": float(v["uoc"]), f"b_{k}_se": float(v["se"])}
    ra |= {"ll": float(kq["ll"]), "maf_ca": float(kq["maf"]["ca"]["maf"]),
           "maf_chung": float(kq["maf"]["chung"]["maf"]), "hwe_p": float(kq["hwe_chung"]["p_chinh_xac"])}
    if kq["xu_huong"].get("chi_binh_phuong") is not None:
        ra["xh_chi"] = float(kq["xu_huong"]["chi_binh_phuong"])
    if kq.get("tho"):
        h0 = kq["tho"]["he_so"]["kieu_gen"]
        ra |= {"tho_b_kieu_gen_uoc": float(h0["uoc"]), "tho_b_kieu_gen_se": float(h0["se"])}
    mh = kq["mo_hinh_khac"]
    if mh.get("troi"):
        h = mh["troi"]["he_so"]["mang_alen"]
        ra |= {"troi_b_uoc": float(h["uoc"]), "troi_b_se": float(h["se"])}
    if mh.get("lan"):
        h = mh["lan"]["he_so"]["dong_hop_thu_yeu"]
        ra |= {"lan_b_uoc": float(h["uoc"]), "lan_b_se": float(h["se"])}
    if mh.get("kieu_gen_2df"):
        g2 = mh["kieu_gen_2df"]["he_so"]
        ra |= {"g2_b_di_hop_uoc": float(g2["di_hop"]["uoc"]), "g2_b_di_hop_se": float(g2["di_hop"]["se"]),
               "g2_b_dong_hop_uoc": float(g2["dong_hop_thu_yeu"]["uoc"]),
               "g2_b_dong_hop_se": float(g2["dong_hop_thu_yeu"]["se"]),
               "g2_lr": float(mh["kieu_gen_2df"]["lr"])}
    return ra


def khoa_spss(py: Mapping[str, float]) -> List[str]:
    """SPSS GENLIN: hệ số của mô hình cộng tính và mô hình 2 bậc tự do (β, SE). Tần số, MAF, Hardy–Weinberg, xu hướng,
    log hợp lý, mô hình trội/lặn, ước lượng thô và n chỉ R kiểm."""
    return [k for k in py if (k.startswith("b_") and k.endswith(("_uoc", "_se")))
            or (k.startswith("g2_b_") and k.endswith(("_uoc", "_se")))]


def ten_khoa_doi_chieu(ts: Mapping[str, Any]) -> Sequence[str]:
    """Tên khoá R ghi ra (phụ thuộc đặc tả — không phụ thuộc dữ liệu; khoá của mô hình trội/lặn/2 bậc tự do vắng khi
    một ô kiểu gen rỗng, khoá thô chỉ có khi khai hiệp biến)."""
    cv = [str(c) for c in ts.get("covariates") or []]
    ten = ["hang_so", "kieu_gen", *cv]
    return ("n", "n_ca", "n_chung", *[f"b_{k}_{x}" for k in ten for x in ("uoc", "se")], "ll", "maf_ca", "maf_chung",
            "hwe_p", "xh_chi",
            *(("tho_b_kieu_gen_uoc", "tho_b_kieu_gen_se") if cv else ()),
            "troi_b_uoc", "troi_b_se", "lan_b_uoc", "lan_b_se",
            "g2_b_di_hop_uoc", "g2_b_di_hop_se", "g2_b_dong_hop_uoc", "g2_b_dong_hop_se", "g2_lr")


# ─────────────────────────────── kịch bản R ───────────────────────────────
#: kiểm định chính xác Hardy–Weinberg cài LẠI trong R theo công thức đệ quy của Wigginton 2005 (độc lập với Python)
_R_HWE = [
    "hwe_exact <- function(obs_hom1, obs_hets, obs_hom2) {",
    "  obs_homr <- min(obs_hom1, obs_hom2); obs_homc <- max(obs_hom1, obs_hom2)",
    "  rare <- 2 * obs_homr + obs_hets; genotypes <- obs_homr + obs_homc + obs_hets",
    "  if (rare == 0) return(1)",
    "  probs <- rep(0, rare + 1)",
    "  mid <- floor(rare * (2 * genotypes - rare) / (2 * genotypes))",
    "  if ((mid %% 2) != (rare %% 2)) mid <- mid + 1",
    "  probs[mid + 1] <- 1; mysum <- 1",
    "  curr_hets <- mid; curr_homr <- (rare - mid) / 2; curr_homc <- genotypes - curr_hets - curr_homr",
    "  while (curr_hets >= 2) {",
    "    probs[curr_hets - 1] <- probs[curr_hets + 1] * curr_hets * (curr_hets - 1) /",
    "      (4 * (curr_homr + 1) * (curr_homc + 1))",
    "    mysum <- mysum + probs[curr_hets - 1]",
    "    curr_hets <- curr_hets - 2; curr_homr <- curr_homr + 1; curr_homc <- curr_homc + 1 }",
    "  curr_hets <- mid; curr_homr <- (rare - mid) / 2; curr_homc <- genotypes - curr_hets - curr_homr",
    "  while (curr_hets <= rare - 2) {",
    "    probs[curr_hets + 3] <- probs[curr_hets + 1] * 4 * curr_homr * curr_homc /",
    "      ((curr_hets + 2) * (curr_hets + 1))",
    "    mysum <- mysum + probs[curr_hets + 3]",
    "    curr_hets <- curr_hets + 2; curr_homr <- curr_homr - 1; curr_homc <- curr_homc - 1 }",
    "  target <- probs[obs_hets + 1]",
    "  min(1, sum(probs[probs <= target * (1 + 1e-12)]) / mysum) }",
]


def kich_ban_r(ts: Mapping[str, Any]) -> str:
    """Thân kịch bản R (sau phần đầu chung đọc `df` và hàm `ghi`) — tính ĐỘC LẬP với Python: glm binomial cho mô hình
    cộng tính, thô, trội, lặn và 2 bậc tự do; kiểm định chính xác Hardy–Weinberg ở nhóm chứng; kiểm định xu hướng
    Cochran–Armitage tính thẳng từ bảng 2 × 3."""
    cv = [str(c) for c in ts.get("covariates") or []]
    hb = "".join(f', dt_h{i} = as.numeric(df[["{c}"]])' for i, c in enumerate(cv))
    du_bao = ["dt_g", *(f"dt_h{i}" for i in range(len(cv)))]
    ten = ", ".join(f'"{k}"' for k in ("hang_so", "kieu_gen", *cv))
    them = ("".join(f" + dt_h{i}" for i in range(len(cv))))
    return "\n".join([
        *_R_HWE,
        f'd <- data.frame(dt_y = as.numeric(df[["{ts["nhom"]}"]]), '
        f'dt_g = as.numeric(df[["{ts["kieu_gen"]}"]]){hb})',
        f"ten <- c({ten})",
        'ghi("n", nrow(d)); ghi("n_ca", sum(d$dt_y == 1)); ghi("n_chung", sum(d$dt_y == 0))',
        f'fo <- as.formula("dt_y ~ {" + ".join(du_bao)}")',
        "m <- glm(fo, data = d, family = binomial(), control = glm.control(epsilon = 1e-14, maxit = 200))",
        "s <- summary(m)$coefficients",
        'for (k in seq_len(nrow(s))) { ghi(sprintf("b_%s_uoc", ten[k]), s[k, 1]); ghi(sprintf("b_%s_se", ten[k]), '
        "s[k, 2]) }",
        'ghi("ll", as.numeric(logLik(m)))',
        "ca <- d$dt_y == 1; ch <- d$dt_y == 0",
        'ghi("maf_ca", (sum(d$dt_g[ca] == 1) + 2 * sum(d$dt_g[ca] == 2)) / (2 * sum(ca)))',
        'ghi("maf_chung", (sum(d$dt_g[ch] == 1) + 2 * sum(d$dt_g[ch] == 2)) / (2 * sum(ch)))',
        'ghi("hwe_p", hwe_exact(sum(d$dt_g[ch] == 0), sum(d$dt_g[ch] == 1), sum(d$dt_g[ch] == 2)))',
        "a <- c(sum(d$dt_g[ca] == 0), sum(d$dt_g[ca] == 1), sum(d$dt_g[ca] == 2))",
        "nn <- c(sum(d$dt_g == 0), sum(d$dt_g == 1), sum(d$dt_g == 2)); x <- c(0, 1, 2)",
        "N <- sum(nn); R <- sum(a); s1 <- sum(x * nn); s2 <- sum(x^2 * nn)",
        "U <- sum(x * (a - nn * R / N)); V0 <- R * (N - R) / N^3 * (N * s2 - s1^2)",
        'if (V0 > 0) ghi("xh_chi", U^2 / V0)',
        *([  # ước lượng thô (STROBE 16a): chỉ kiểu gen, không hiệp biến — chỉ khi có hiệp biến
            "m0 <- glm(dt_y ~ dt_g, data = d, family = binomial(), control = glm.control(epsilon = 1e-14, "
            "maxit = 200))",
            's0 <- summary(m0)$coefficients; ghi("tho_b_kieu_gen_uoc", s0[2, 1]); ghi("tho_b_kieu_gen_se", s0[2, 2])']
            if cv else []),
        "d$dt_tr <- as.numeric(d$dt_g >= 1); d$dt_la <- as.numeric(d$dt_g >= 2)",
        "if (length(unique(d$dt_tr)) == 2) { mt <- glm(as.formula(paste0(\"dt_y ~ dt_tr\", \"" + them + "\")), "
        "data = d, family = binomial(), control = glm.control(epsilon = 1e-14, maxit = 200)); st <- "
        'summary(mt)$coefficients; ghi("troi_b_uoc", st[2, 1]); ghi("troi_b_se", st[2, 2]) }',
        "if (length(unique(d$dt_la)) == 2) { ml <- glm(as.formula(paste0(\"dt_y ~ dt_la\", \"" + them + "\")), "
        "data = d, family = binomial(), control = glm.control(epsilon = 1e-14, maxit = 200)); sl <- "
        'summary(ml)$coefficients; ghi("lan_b_uoc", sl[2, 1]); ghi("lan_b_se", sl[2, 2]) }',
        "d$dt_d1 <- as.numeric(d$dt_g == 1); d$dt_d2 <- as.numeric(d$dt_g == 2)",
        "if (sum(d$dt_d1) > 0 && sum(d$dt_d2) > 0) {",
        "  m2 <- glm(as.formula(paste0(\"dt_y ~ dt_d1 + dt_d2\", \"" + them + "\")), data = d, family = binomial(), "
        "control = glm.control(epsilon = 1e-14, maxit = 200))",
        "  m2n <- glm(as.formula(paste0(\"dt_y ~ 1\", \"" + them + "\")), data = d, family = binomial(), "
        "control = glm.control(epsilon = 1e-14, maxit = 200))",
        "  s2c <- summary(m2)$coefficients",
        '  ghi("g2_b_di_hop_uoc", s2c[2, 1]); ghi("g2_b_di_hop_se", s2c[2, 2])',
        '  ghi("g2_b_dong_hop_uoc", s2c[3, 1]); ghi("g2_b_dong_hop_se", s2c[3, 2])',
        '  ghi("g2_lr", 2 * (as.numeric(logLik(m2)) - as.numeric(logLik(m2n)))) }',
        "print(summary(m)); print(exp(cbind(OR = coef(m), confint.default(m))))",
    ]) + "\n"


# ─────────────────────────────── kịch bản SPSS (GENLIN + OMS) ───────────────────────────────
def kich_ban_spss(ts: Mapping[str, Any], ra_xml: str) -> List[str]:
    """Thân cú pháp SPSS (sau GET DATA chung; SET OLANG=ENGLISH ở phần đầu) — hai lệnh GENLIN theo thứ tự: (1) mô hình
    CỘNG TÍNH (số bản sao alen thứ yếu là biến số), (2) mô hình KIỂU GEN 2 bậc tự do (hai biến chỉ báo). Cả hai dùng
    BINOMIAL LINK=LOGIT với `(REFERENCE=FIRST)` ⇒ SPSS mô hình hoá P(nhóm = 1, tức là ca). OMS gom hai bảng «Parameter
    Estimates» vào một tệp OXML."""
    cv = [str(c) for c in ts.get("covariates") or []]
    pred = " ".join(["dt_g", *cv])
    pred2 = " ".join(["dt_d1", "dt_d2", *cv])
    crit = ("  /CRITERIA COVB=MODEL MAXITERATIONS=500 PCONVERGE=1E-12(ABSOLUTE) HCONVERGE=0",)
    return [
        f"COMPUTE dt_y = {ts['nhom']}.", f"COMPUTE dt_g = {ts['kieu_gen']}.",
        f"COMPUTE dt_d1 = ({ts['kieu_gen']} = 1).", f"COMPUTE dt_d2 = ({ts['kieu_gen']} = 2).",
        "OMS /SELECT TABLES /IF COMMANDS=['Generalized Linear Models'] SUBTYPES=['Parameter Estimates'] "
        f"/DESTINATION FORMAT=OXML OUTFILE='{ra_xml}' VIEWER=NO.",
        f"GENLIN dt_y (REFERENCE=FIRST) WITH {pred} /MODEL {pred} INTERCEPT=YES DISTRIBUTION=BINOMIAL LINK=LOGIT",
        *crit, "  /PRINT SOLUTION.",
        f"GENLIN dt_y (REFERENCE=FIRST) WITH {pred2} /MODEL {pred2} INTERCEPT=YES DISTRIBUTION=BINOMIAL LINK=LOGIT",
        *crit, "  /PRINT SOLUTION.",
        "OMSEND.",
    ]


def doc_kq_spss(p: Path) -> Dict[str, float]:
    """Đọc OXML của `kich_ban_spss`: lệnh GENLIN thứ nhất (cộng tính) ⇒ «(Intercept)» → b_hang_so, «dt_g» →
    b_kieu_gen, hiệp biến giữ tên cột (β ⇒ `_uoc`, SE ⇒ `_se`); lệnh thứ hai (2 bậc tự do) ⇒ «dt_d1» → g2_b_di_hop,
    «dt_d2» → g2_b_dong_hop. Hàng thiếu (không hội tụ) ⇒ không có khoá, không gán 0."""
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
                if len(o) < 2 or nhan in ("(Scale)", "(Negative binomial)"):
                    continue
                if tt == 0:
                    k = {"(Intercept)": "hang_so", "dt_g": "kieu_gen"}.get(nhan, nhan)
                    ra |= {f"b_{k}_uoc": o[0], f"b_{k}_se": o[1]}
                elif nhan in ("dt_d1", "dt_d2"):
                    k = "di_hop" if nhan == "dt_d1" else "dong_hop"
                    ra |= {f"g2_b_{k}_uoc": o[0], f"g2_b_{k}_se": o[1]}
    return ra


def mo_ta(kq: Dict[str, Any]) -> str:
    """Một dòng tóm tắt (dùng cho nhật ký CLI)."""
    o = kq["or_moi_alen"]
    return json.dumps({"n": kq["n"], "n_ca": kq["n_ca"], "or_moi_alen": o["uoc"], "ci": o["ci_95"], "p": o["p"],
                       "maf_chung": kq["maf"]["chung"]["maf"], "hwe_p": kq["hwe_chung"]["p_chinh_xac"]},
                      ensure_ascii=False)
