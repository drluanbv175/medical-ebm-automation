#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""mo_hinh_n_cua_1.py — LOẠT THỬ NGHIỆM N-of-1: ước lượng hiệu can thiệp CHO TỪNG NGƯỜI và ước lượng GỘP của quần thể
từ các hiệu trong chu kỳ (B − A).

Vì sao (11/12/2026, YC-06 của «Khoá hệ thống nghiên cứu» — biến thể n_of_1 phải có kịch bản trọn vòng G0 → G10): thử
nghiệm N-of-1 là nhiều chu kỳ ngẫu nhiên hoá thứ tự A/B trên CÙNG một người; CENT 2015 (Vohra 2015, mục 12a và 17a)
đòi phương pháp và kết quả cho TỪNG người lẫn cho cả nhóm khi gộp. Bộ máy bắt chéo 2 × 2 (Hills–Armitage — hồi quy nửa
hiệu số theo trình tự) chỉ cho một hiệu trung bình của quần thể, không có kết quả từng người ⇒ sai đối tượng suy luận.

Dữ liệu: MỘT dòng mỗi người; mỗi chu kỳ j một cột hiệu d_ij = kết cục khi nhận B − kết cục khi nhận A (trường calc của
biểu mẫu, máy tự tính sau khoá), khai theo thứ tự chu kỳ. Ô trống = chu kỳ không hoàn thành ⇒ không vào trung bình của
người đó (không điền khuyết).

Mô hình (Jiang 2025, PMID 40690192 — mô hình hiệu trong chu kỳ; Senn 2019, PMID 28882093 — thành phần tương tác điều
trị × người ψ): d_ij = τ_i + ε_ij, Var ε_ij = 2σ², τ_i ~ N(T, ψ²) ⇒ Var(d̄_i) = ψ² + 2σ²/k_i.
(1) Từng người: d̄_i, độ lệch chuẩn s_i, KTC 95% theo phân phối t bậc tự do k_i − 1 (k_i ≥ 2) — KTC chỉ dựa trên các
    chu kỳ của người đó (CENT 17a). Phân loại MÔ TẢ theo KTC: nằm dưới 0, trên 0, hay chứa 0 (không phải kiểm định đa
    lần để «chọn thuốc» — quyết định lâm sàng của từng người do bác sĩ cùng người bệnh).
(2) Gộp (quần thể): T̂ = trung bình các d̄_i, KTC 95% theo t bậc tự do m − 1 (phép thử t một mẫu trên các trung bình
    từng người — đúng phép kiểm định mà bộ tính cỡ mẫu G3 `co_mau_bien_the.co_mau_n_cua_1` dùng).
(3) Thành phần phương sai (mô men): s_w² = Σ(k_i − 1)s_i² / Σ(k_i − 1) ước lượng 2σ²; ψ̂² = max(0, Var(d̄_i) − s_w² ·
    trung bình(1/k_i)) — so được với giả định σ, ψ của G3 (báo cáo, không đổi phân tích).

Từ chối (TuChoi — không đoán): giá trị không phải số; dưới 2 người có ít nhất một chu kỳ; các trung bình từng người
không có biến thiên (KTC gộp suy biến); khai trùng cột chu kỳ.

Ngoài phạm vi: mô hình Bayes/hỗn hợp có co rút (shrinkage) cho ước lượng từng người, hiệu ứng mang sang và hiệu ứng giai
đoạn trong chu kỳ (thiết kế xử lý bằng rửa thải và đo cuối giai đoạn — SPENT 2019). Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import csv
import math
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence

NGUON = [
    "Vohra S và cs. BMJ 2015;350:h1738 (PMID 25976398) — CENT 2015 mục 12a và 17a (phương pháp và kết quả cho từng "
    "người và cho nhóm khi gộp)",
    "Jiang S, Arnold SE, Betensky RA. Stat Med 2025;44(15-17):e70177 (PMID 40690192) — mô hình hiệu trong chu kỳ của "
    "loạt thử nghiệm N-of-1, phép thử t một mẫu trên trung bình từng người",
    "Senn S. Stat Methods Med Res 2019;28(2):372-83 (PMID 28882093) — thành phần tương tác điều trị × người (ψ)",
]
#: trần số chu kỳ khai cho một người (thử nghiệm N-of-1 lâm sàng thường 2–6 chu kỳ) — quá trần là sai cột, không đoán
CHU_KY_TOI_DA = 30


class TuChoi(RuntimeError):
    """Dữ liệu/đặc tả không phân tích được đúng phương pháp — dừng, không đoán."""


def _t975(df: int) -> float:
    """Lượng tử 0,975 của phân phối t bậc tự do df (scipy)."""
    from scipy import stats  # noqa: PLC0415

    return float(stats.t.ppf(0.975, df))


def _p_hai_phia(t: float, df: int) -> float:
    from scipy import stats  # noqa: PLC0415

    return float(2 * stats.t.sf(abs(t), df))


def _so(v: Any, cot: str, i: int) -> Optional[float]:
    """Giá trị số của ô (dòng i); ô trống ⇒ None (chu kỳ không hoàn thành); chữ ⇒ TuChoi."""
    if v is None or (isinstance(v, str) and not v.strip()):
        return None
    if isinstance(v, float) and math.isnan(v):
        return None
    try:
        x = float(str(v).strip().replace(",", "."))
    except ValueError as e:
        raise TuChoi(f"n_cua_1: «{cot}» dòng {i + 1} có giá trị «{v}» không phải số (hiệu B − A của chu kỳ)") from e
    if math.isnan(x) or math.isinf(x):
        return None
    return x


def _tb_sd(v: Sequence[float]) -> tuple:
    n = len(v)
    tb = sum(v) / n
    sd = math.sqrt(sum((x - tb) ** 2 for x in v) / (n - 1)) if n >= 2 else None
    return tb, sd


def _ktc(tb: float, sd: float, n: int) -> List[float]:
    h = _t975(n - 1) * sd / math.sqrt(n)
    return [tb - h, tb + h]


def _ket_luan(ci: Optional[List[float]]) -> str:
    if ci is None:
        return "mot_chu_ky"
    return "duoi_0" if ci[1] < 0 else "tren_0" if ci[0] > 0 else "chua_0"


def phan_tich(hang: List[Dict[str, Any]], cot_chu_ky: Sequence[str],
              nhan_nguoi: Optional[str] = None) -> Dict[str, Any]:
    """Ước lượng từng người + gộp. `cot_chu_ky`: cột hiệu B − A theo thứ tự chu kỳ; `nhan_nguoi`: cột mã người (chỉ để
    trình bày — khoá đối chiếu R/SPSS là số thứ tự dòng)."""
    cot = [str(c) for c in cot_chu_ky or () if str(c).strip()]
    if len(cot) < 2:
        raise TuChoi("n_cua_1: cần ≥ 2 cột chu kỳ (--cot-chu-ky, mỗi cột là hiệu B − A của một chu kỳ)")
    if len(set(cot)) != len(cot):
        raise TuChoi("n_cua_1: cột chu kỳ khai trùng")
    if len(cot) > CHU_KY_TOI_DA:
        raise TuChoi(f"n_cua_1: {len(cot)} cột chu kỳ (> {CHU_KY_TOI_DA}) — kiểm lại đặc tả")
    nguoi: List[Dict[str, Any]] = []
    khong_co = 0
    for i, r in enumerate(hang):
        v = [x for x in (_so(r.get(c), c, i) for c in cot) if x is not None]
        if not v:
            khong_co += 1
            continue
        tb, sd = _tb_sd(v)
        ci = _ktc(tb, sd, len(v)) if sd is not None else None
        nhan = str(r.get(nhan_nguoi) or "").strip() if nhan_nguoi else ""
        nguoi.append({"dong": i + 1, "nguoi": nhan or f"#{i + 1}", "k": len(v), "tb": tb, "sd": sd, "ci_95": ci,
                      "ket_luan": _ket_luan(ci)})
    m = len(nguoi)
    if m < 2:
        raise TuChoi(f"n_cua_1: chỉ {m} người có ít nhất một chu kỳ — cần ≥ 2 để gộp")
    x = [p["tb"] for p in nguoi]
    tb_g, sd_g = _tb_sd(x)
    if not sd_g:
        raise TuChoi("n_cua_1: trung bình từng người không có biến thiên — KTC gộp suy biến")
    se = sd_g / math.sqrt(m)
    t = tb_g / se
    hai = [p for p in nguoi if p["k"] >= 2]
    bac = sum(p["k"] - 1 for p in hai)
    sw2 = sum((p["k"] - 1) * p["sd"] ** 2 for p in hai) / bac if bac else None
    tb_nghich_k = sum(1 / p["k"] for p in nguoi) / m
    psi2 = max(0.0, sd_g ** 2 - sw2 * tb_nghich_k) if sw2 is not None else None
    phan_loai = {k: sum(1 for p in nguoi if p["ket_luan"] == k) for k in ("duoi_0", "tren_0", "chua_0", "mot_chu_ky")}
    phan_bo: Dict[int, int] = {}
    for p in nguoi:
        phan_bo[p["k"]] = phan_bo.get(p["k"], 0) + 1
    # 11/12/2026 (YC-06, CENT 2015 mục 17a.1 «results for each period»): hiệu B − A của TỪNG chu kỳ trên những người
    # có mặt trong ước lượng (mô tả — đặt cạnh nhau cho người đọc thấy hiệu ứng của chu kỳ; không kiểm định)
    vao = {p["dong"] - 1 for p in nguoi}
    theo_chu_ky = []
    for j, c in enumerate(cot, 1):
        v = [x for x in (_so(hang[i].get(c), c, i) for i in sorted(vao)) if x is not None]
        tb_j, sd_j = _tb_sd(v) if v else (None, None)
        theo_chu_ky.append({"chu_ky": j, "cot": c, "n": len(v), "tb": tb_j, "sd": sd_j})
    kq: Dict[str, Any] = {
        "cot_chu_ky": cot, "so_chu_ky_khai": len(cot), "n_dong": len(hang), "n_nguoi": m,
        "n_khong_co_chu_ky": khong_co, "phan_bo_so_chu_ky": {str(k): v for k, v in sorted(phan_bo.items())},
        "tung_nguoi": nguoi,
        "gop": {"tb": tb_g, "sd_giua": sd_g, "se": se, "ci_95": _ktc(tb_g, sd_g, m), "t": t, "df": m - 1,
                "p": _p_hai_phia(t, m - 1)},
        "phuong_sai": {"sw2": sw2, "sigma": math.sqrt(sw2 / 2) if sw2 is not None else None, "psi2": psi2,
                       "psi": math.sqrt(psi2) if psi2 is not None else None,
                       "ty_le_tuong_tac": (psi2 / sd_g ** 2) if psi2 is not None else None,
                       # tương quan giữa hiệu của hai chu kỳ trong CÙNG một người theo mô hình hai tầng: Cov = ψ²,
                       # Var(hiệu một chu kỳ) = ψ² + 2σ² (CENT 2015 mục 18 — tương quan trong người)
                       "tuong_quan_trong_nguoi": (psi2 / (psi2 + sw2)) if psi2 is not None and (psi2 + sw2) > 0
                       else None,
                       "k_dieu_hoa": 1 / tb_nghich_k},
        "theo_chu_ky": theo_chu_ky,
        "phan_loai": phan_loai,
        "shapiro": _shapiro(x),
        "phuong_phap": ("Từng người: trung bình hiệu B − A qua các chu kỳ, KTC 95% theo t (bậc tự do số chu kỳ − 1); "
                        "gộp: phép thử t một mẫu trên trung bình từng người (bậc tự do số người − 1); thành phần "
                        "phương sai ψ (tương tác điều trị × người) theo mô men"),
        "ghi_chu": ("Ước lượng từng người chỉ dựa trên các chu kỳ của người đó (không co rút về trung bình nhóm); phân "
                    "loại theo KTC là MÔ TẢ, không phải kiểm định để chọn thuốc cho từng người — quyết định lâm sàng "
                    "do bác sĩ cùng người bệnh"),
        "nguon": list(NGUON)}
    return kq


def _shapiro(x: Sequence[float]) -> Optional[Dict[str, float]]:
    """Shapiro–Wilk trên trung bình từng người (giả định của phép thử t gộp); < 3 người ⇒ None."""
    if len(x) < 3:
        return None
    from scipy import stats  # noqa: PLC0415

    w, p = stats.shapiro(list(x))
    return {"W": float(w), "p": float(p)}


def so_doi_chieu(kq: Dict[str, Any]) -> Dict[str, float]:
    """Đại lượng đối chiếu với R/SPSS (cùng tên khoá với kịch bản R và tệp CSV dạng dài của SPSS). Khoá từng người theo
    SỐ THỨ TỰ DÒNG của tệp dữ liệu kiểm chéo (cùng thứ tự dòng Python đọc)."""
    g = kq["gop"]
    ra: Dict[str, float] = {"n_nguoi": int(kq["n_nguoi"]), "tb_gop": g["tb"], "ci_l": g["ci_95"][0],
                            "ci_h": g["ci_95"][1], "p": g["p"], "sd_giua": g["sd_giua"]}
    for p in kq["tung_nguoi"]:
        ra[f"tb_{p['dong']}"] = p["tb"]
        if p["ci_95"] is not None:
            ra[f"cl_{p['dong']}"], ra[f"ch_{p['dong']}"] = p["ci_95"]
    if kq["phuong_sai"].get("psi2") is not None:
        ra["psi2"] = kq["phuong_sai"]["psi2"]
    return ra


#: khoá SPSS tính được — thành phần phương sai ψ² chỉ R so
def khoa_spss(py: Mapping[str, float]) -> List[str]:
    return [k for k in py if k != "psi2"]


# ─────────────────────────────── kịch bản R (base R, không gói) ───────────────────────────────
def kich_ban_r(ts: Dict[str, Any]) -> str:
    """Thân kịch bản R (sau phần đầu chung đọc `df` và hàm `ghi`) — tính ĐỘC LẬP với Python bằng base R."""
    cot = ", ".join(f'"{c}"' for c in ts["cot_chu_ky"])
    return "\n".join([
        f"cot <- c({cot})",
        "D <- sapply(cot, function(c) suppressWarnings(as.numeric(df[[c]])))",
        "if (is.null(dim(D))) D <- matrix(D, nrow = 1)",
        "k <- rowSums(!is.na(D)); co <- which(k > 0); m <- length(co)",
        "tb <- rep(NA_real_, nrow(D)); tb[co] <- rowMeans(D[co, , drop = FALSE], na.rm = TRUE)",
        "ktc <- function(v) { n <- length(v); h <- qt(0.975, n - 1) * sd(v) / sqrt(n); c(mean(v) - h, mean(v) + h) }",
        'x <- tb[co]; g <- ktc(x); se <- sd(x) / sqrt(m); ghi("n_nguoi", m); ghi("tb_gop", mean(x))',
        'ghi("ci_l", g[1]); ghi("ci_h", g[2]); ghi("p", 2 * pt(-abs(mean(x) / se), m - 1)); ghi("sd_giua", sd(x))',
        "for (i in co) { v <- D[i, !is.na(D[i, ])]; ghi(paste0(\"tb_\", i), mean(v))",
        "  if (length(v) >= 2) { ci <- ktc(v); ghi(paste0(\"cl_\", i), ci[1]); ghi(paste0(\"ch_\", i), ci[2]) } }",
        "hai <- co[k[co] >= 2]",
        "if (length(hai)) { s2 <- apply(D[hai, , drop = FALSE], 1, var, na.rm = TRUE)",
        "  sw2 <- sum((k[hai] - 1) * s2) / sum(k[hai] - 1); ghi(\"psi2\", max(0, var(x) - sw2 * mean(1 / k[co]))) }",
        "print(t.test(x))",
    ]) + "\n"


# ─────────────────────────────── kịch bản SPSS (dạng dài khoá–giá trị) ───────────────────────────────
def kich_ban_spss(ts: Dict[str, Any], ra_csv: str) -> List[str]:
    """Thân cú pháp SPSS (sau GET DATA chung, tập dữ liệu «dl») — tệp CSV dạng dài hai cột `khoa,gia_tri` cùng tên khoá
    với `so_doi_chieu` (đọc bằng `doc_kq_spss`). Từng người: hàm MEAN/SD/NVALID trên các cột chu kỳ (SD cần ≥ 2 giá
    trị), IDF.T cho KTC; gộp: AGGREGATE sang tập đã DATASET DECLARE (lọc bằng TEMPORARY + SELECT IF — cùng mẫu đã đo
    trên SPSS 31 của `mo_hinh_ban_do`), CDF.T cho p hai phía. Khoá từng người = $CASENUM (thứ tự dòng tệp dữ liệu)."""
    ds = ", ".join(ts["cot_chu_ky"])
    return [
        f"COMPUTE n1_k = NVALID({ds}).",
        "COMPUTE n1_dong = $CASENUM.",
        f"IF (n1_k >= 1) n1_tb = MEAN({ds}).",
        f"IF (n1_k >= 2) n1_sd = SD({ds}).",
        "IF (n1_k >= 2) n1_hs = IDF.T(0.975, n1_k - 1) * n1_sd / SQRT(n1_k).",
        "IF (n1_k >= 2) n1_cl = n1_tb - n1_hs.",
        "IF (n1_k >= 2) n1_ch = n1_tb + n1_hs.",
        "EXECUTE.",
        "DESCRIPTIVES VARIABLES=n1_tb /STATISTICS=MEAN STDDEV MIN MAX.",
        "T-TEST /TESTVAL=0 /VARIABLES=n1_tb /CRITERIA=CI(.95).",
        "DATASET DECLARE n1_g.",
        "TEMPORARY.",
        "SELECT IF n1_k >= 1.",
        "COMPUTE n1_mot = 1.",
        "AGGREGATE /OUTFILE=n1_g /BREAK=n1_mot /n_nguoi=N(n1_tb) /tb_gop=MEAN(n1_tb) /sd_giua=SD(n1_tb).",
        "DATASET ACTIVATE dl.",
        "DATASET COPY n1_r.",
        "DATASET ACTIVATE n1_r.",
        "SELECT IF n1_k >= 1.",
        "VARSTOCASES /MAKE gia_tri FROM n1_tb n1_cl n1_ch /INDEX=loai_r(gia_tri) /KEEP=n1_dong /NULL=DROP.",
        "STRING khoa (A60).",
        'COMPUTE khoa = CONCAT(CHAR.SUBSTR(loai_r, 4, 2), "_", LTRIM(STRING(n1_dong, F12.0))).',
        "EXECUTE.",
        "DATASET ACTIVATE n1_g.",
        "COMPUTE n1_se = sd_giua / SQRT(n_nguoi).",
        "COMPUTE ci_l = tb_gop - IDF.T(0.975, n_nguoi - 1) * n1_se.",
        "COMPUTE ci_h = tb_gop + IDF.T(0.975, n_nguoi - 1) * n1_se.",
        "COMPUTE p = 2 * (1 - CDF.T(ABS(tb_gop / n1_se), n_nguoi - 1)).",
        "EXECUTE.",
        # chỉ số tên biến có độ rộng theo tên dài nhất ⇒ chép sang «khoa» A60 cùng độ rộng tập từng người (ADD FILES
        # báo lỗi khi biến chuỗi cùng tên khác độ rộng — đo SPSS 31, 11/12/2026)
        "VARSTOCASES /MAKE gia_tri FROM n_nguoi tb_gop ci_l ci_h p sd_giua /INDEX=loai_g(gia_tri).",
        "STRING khoa (A60).",
        "COMPUTE khoa = loai_g.",
        "EXECUTE.",
        "ADD FILES /FILE=* /FILE=n1_r /KEEP=khoa gia_tri.",
        "EXECUTE.",
        "FORMATS gia_tri (F24.15).",
        f"SAVE TRANSLATE /OUTFILE='{ra_csv}' /TYPE=CSV /ENCODING='UTF8' /FIELDNAMES /CELLS=VALUES /REPLACE "
        "/KEEP=khoa gia_tri.",
    ]


def doc_kq_spss(p: Path) -> Dict[str, float]:
    """Đọc CSV dạng dài `khoa,gia_tri` của SPSS thành bảng khoá → số (ô trống bỏ qua)."""
    ra: Dict[str, float] = {}
    with Path(p).open(encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            k, v = str(r.get("khoa") or "").strip(), str(r.get("gia_tri") or "").strip()
            if k and v:
                ra[k] = float(v.replace(",", "."))
    return ra


def ten_khoa_doi_chieu(ts: Dict[str, Any]) -> Sequence[str]:
    """Tên khoá cố định R ghi ra (khoá từng người phụ thuộc dữ liệu)."""
    return ("n_nguoi", "tb_gop", "ci_l", "ci_h", "p", "sd_giua")
