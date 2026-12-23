#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""mo_hinh_ban_do.py — BẢN ĐỒ CHỨNG CỨ của tổng quan phạm vi (scoping review): tần suất mô tả các nguồn đã lập bản đồ
theo một biến phân loại, kèm bảng chéo với biến thứ hai và các ô trống (khoảng trống chứng cứ).

Vì sao (11/12/2026, YC-06 của «Khoá hệ thống nghiên cứu» — biến thể scoping_review phải có kịch bản trọn vòng G0 → G10):
tổng quan phạm vi KHÔNG gộp hiệu ứng (sổ biến thể: «không gộp hiệu ứng»; PRISMA-ScR 2018 mục 14 và 21 theo bảng gốc
— tổng hợp, trình bày kết quả lập bản đồ theo câu hỏi, mục tiêu). Bộ máy gộp («gop») tính RR nên dùng nó là sai
phương pháp; bộ máy định tính («dinh_tinh») đếm chủ đề của bản gỡ băng với lời dặn COREQ/SRQR — sai đối tượng. Bộ máy
này chỉ ĐẾM nguồn: không kiểm
định, không có giá trị p, không xếp hạng hiệu quả.

Dữ liệu: MỘT dòng mỗi nguồn chứng cứ đã đưa vào (bài báo, báo cáo, đăng ký thử nghiệm…) — biến lập bản đồ (data
charting) là mã số nguyên (nhãn ở từ điển REDCap, vd «1, Thử nghiệm ngẫu nhiên | 2, Thuần tập quan sát»). Ô trống =
nguồn không báo/không lập được ⇒ không vào mẫu số (đếm riêng `n_thieu`), không tự gán.

(1) Tần suất từng nhóm: n, % trên số nguồn có giá trị, KTC 95% điểm số Wilson (Wilson 1927; cùng công thức R
    `prop.test(correct = FALSE)`) — KTC là độ bất định của tỷ lệ TRONG tập nguồn đã tìm được, không phải ước lượng một
    quần thể nguồn (báo kèm để người đọc thấy cỡ mẫu nhỏ, không dùng để so nhóm).
(2) Bảng chéo (tuỳ chọn): số nguồn ở từng ô (nhóm biến 1 × nhóm biến 2) trên các nguồn có đủ hai giá trị; ô 0 nguồn là
    khoảng trống chứng cứ của lưới các nhóm ĐÃ GẶP (bản đồ chứng cứ). Nhóm có trong từ điển mà không nguồn nào thuộc
    về thì không có hàng/cột (bộ máy không đọc từ điển) — tác giả bàn ở phần thảo luận.

Từ chối (TuChoi — không đoán): mã không phải số nguyên; không còn nguồn nào có giá trị; quá NHOM_TOI_DA nhóm (biến lập
bản đồ phải là phân loại đã định trước ở biểu mẫu, không phải văn bản tự do).

Ngoài phạm vi: tổng hợp định tính nội dung (phân tích nội dung/chủ đề của nguồn), đánh giá phê bình từng nguồn (tuỳ chọn
của tổng quan phạm vi — nếu làm thì là bước riêng), gộp định lượng. Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import csv
import math
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence

NGUON = [
    "Tricco AC và cs. Ann Intern Med 2018;169(7):467-73 (PMID 30178033) — PRISMA-ScR mục 18 và 21 (đặc điểm nguồn, "
    "tổng hợp kết quả lập bản đồ)",
    "Peters MDJ và cs. JBI Evid Synth 2020;18(10):2119-26 (PMID 33038124) — phương pháp JBI cho tổng quan phạm vi "
    "(lập bản đồ dữ liệu, trình bày bằng bảng và hình)",
    "Wilson EB. J Am Stat Assoc 1927;22(158):209-12 (doi:10.1080/01621459.1927.10502953) — KTC điểm số của một tỷ lệ",
]
Z = 1.959963984540054
#: trần số nhóm của một biến lập bản đồ — biểu mẫu lập bản đồ dùng danh mục định trước (JBI 2020), không phải chữ tự do
NHOM_TOI_DA = 40


class TuChoi(RuntimeError):
    """Dữ liệu/đặc tả không lập bản đồ được đúng phương pháp — dừng, không đoán."""


def wilson(k: int, n: int) -> List[float]:
    """KTC 95% điểm số Wilson (không hiệu chỉnh liên tục), cắt về [0; 1] như R `prop.test(correct = FALSE)`. k = 0 ⇒ cận
    dưới ĐÚNG 0, k = n ⇒ cận trên ĐÚNG 1 (giá trị giải tích; phép trừ dấu phẩy động để lại 5,6·10⁻¹⁷ — số đó từng lọt
    vào bảng bản thảo G7)."""
    p = k / n
    mau = 1 + Z * Z / n
    tam = (p + Z * Z / (2 * n)) / mau
    nua = Z * math.sqrt(p * (1 - p) / n + Z * Z / (4 * n * n)) / mau
    return [0.0 if k == 0 else max(0.0, tam - nua), 1.0 if k == n else min(1.0, tam + nua)]


def _ma(v: Any, ten: str, i: int) -> Optional[int]:
    """Mã nhóm nguyên của dòng i; ô trống ⇒ None (thiếu); mã lẻ/chữ ⇒ TuChoi."""
    if v is None or (isinstance(v, str) and not v.strip()):
        return None
    if isinstance(v, float) and math.isnan(v):
        return None
    try:
        x = float(str(v).strip().replace(",", "."))
    except ValueError as e:
        raise TuChoi(f"ban_do: «{ten}» dòng {i + 1} có giá trị «{v}» không phải mã số nguyên của biểu mẫu lập bản "
                     "đồ") from e
    if not x.is_integer():
        raise TuChoi(f"ban_do: «{ten}» dòng {i + 1} có mã {v} không nguyên — biến lập bản đồ phải là phân loại")
    return int(x)


def _nhan(nhan: Optional[Mapping[str, str]], m: int) -> str:
    return str((nhan or {}).get(str(m)) or m)


def phan_tich(hang: List[Dict[str, Any]], cot: str, cot_cheo: Optional[str] = None,
              nhan: Optional[Mapping[str, str]] = None,
              nhan_cheo: Optional[Mapping[str, str]] = None) -> Dict[str, Any]:
    """Tần suất từng nhóm của `cot` (+ bảng chéo với `cot_cheo` khi khai). `nhan`/`nhan_cheo`: mã (chuỗi) → nhãn từ
    từ điển — chỉ để trình bày, không đổi phép đếm."""
    if not cot:
        raise TuChoi("ban_do: thiếu --cot (biến lập bản đồ, định trước ở biểu mẫu trích dữ liệu)")
    if cot_cheo and cot_cheo == cot:
        raise TuChoi("ban_do: biến bảng chéo trùng biến chính")
    ma = [_ma(r.get(cot), cot, i) for i, r in enumerate(hang)]
    co = [m for m in ma if m is not None]
    n = len(co)
    if not n:
        raise TuChoi(f"ban_do: không nguồn nào có giá trị «{cot}»")
    dem: Dict[int, int] = {}
    for m in co:
        dem[m] = dem.get(m, 0) + 1
    if len(dem) > NHOM_TOI_DA:
        raise TuChoi(f"ban_do: «{cot}» có {len(dem)} nhóm (> {NHOM_TOI_DA}) — không phải biến phân loại định trước")
    nhom = [{"ma": m, "nhan": _nhan(nhan, m), "n": k, "pct": 100 * k / n, "ty_le": k / n,
             "ci_95_wilson": wilson(k, n)} for m, k in sorted(dem.items())]
    lon = max(nhom, key=lambda x: (x["n"], -x["ma"]))
    # 23/12/2026: hai nhóm bằng nhau mà chỉ nêu một là «nhiều nhất» thì bài viết sai — ghi đủ các nhóm đồng hạng
    dong_hang = [x["nhan"] for x in nhom if x["n"] == lon["n"]]
    kq: Dict[str, Any] = {
        "bien": cot, "n_nguon": n, "n_thieu": len(ma) - n, "so_nhom": len(nhom), "nhom": nhom,
        "nhom_nhieu_nhat": {k: lon[k] for k in ("ma", "nhan", "n", "pct")},
        "nhom_dong_hang": dong_hang if len(dong_hang) > 1 else [],
        "phuong_phap": ("Tần suất mô tả các nguồn đã lập bản đồ (n, % trên số nguồn có giá trị, KTC 95% Wilson) — "
                        "không gộp hiệu ứng, không kiểm định"),
        "ghi_chu": ("Bản đồ chứng cứ: số nguồn ở mỗi nhóm cho biết chứng cứ TẬP TRUNG ở đâu, không cho biết can thiệp "
                    "nào hiệu quả; ô 0 nguồn là khoảng trống chứng cứ trong lưới các nhóm đã gặp (PRISMA-ScR mục 21)"),
        "nguon": list(NGUON)}
    if cot_cheo:
        kq["bang_cheo"] = bang_cheo(hang, cot, cot_cheo, nhan, nhan_cheo)
    return kq


def bang_cheo(hang: List[Dict[str, Any]], cot: str, cot_cheo: str, nhan: Optional[Mapping[str, str]] = None,
              nhan_cheo: Optional[Mapping[str, str]] = None) -> Dict[str, Any]:
    """Bảng chéo số nguồn (hàng = nhóm `cot`, cột = nhóm `cot_cheo`) trên nguồn có đủ hai giá trị."""
    cap = []
    for i, r in enumerate(hang):
        a, b = _ma(r.get(cot), cot, i), _ma(r.get(cot_cheo), cot_cheo, i)
        if a is not None and b is not None:
            cap.append((a, b))
    if not cap:
        raise TuChoi(f"ban_do: không nguồn nào có đủ «{cot}» và «{cot_cheo}»")
    h, c = sorted({a for a, _ in cap}), sorted({b for _, b in cap})
    if len(c) > NHOM_TOI_DA:
        raise TuChoi(f"ban_do: «{cot_cheo}» có {len(c)} nhóm (> {NHOM_TOI_DA})")
    o = [[sum(1 for x in cap if x == (a, b)) for b in c] for a in h]
    trong = [{"hang": a, "cot": b, "nhan_hang": _nhan(nhan, a), "nhan_cot": _nhan(nhan_cheo, b)}
             for i, a in enumerate(h) for j, b in enumerate(c) if not o[i][j]]
    return {"bien_cheo": cot_cheo, "n": len(cap), "hang": h, "cot": c, "nhan_hang": [_nhan(nhan, a) for a in h],
            "nhan_cot": [_nhan(nhan_cheo, b) for b in c], "o": o, "so_o": len(h) * len(c), "so_o_trong": len(trong),
            "o_trong": trong}


def so_doi_chieu(kq: Dict[str, Any]) -> Dict[str, float]:
    """Đại lượng đối chiếu với R/SPSS (cùng tên khoá với kịch bản R và tệp CSV của SPSS). Ô bảng chéo chỉ ghi ô CÓ
    nguồn (SPSS AGGREGATE không sinh ô 0); số ô trống so riêng ở R."""
    ra: Dict[str, float] = {"n_nguon": int(kq["n_nguon"]), "so_nhom": int(kq["so_nhom"])}
    for x in kq["nhom"]:
        ra[f"n_{x['ma']}"] = int(x["n"])
        ra[f"wl_{x['ma']}"], ra[f"wh_{x['ma']}"] = (float(v) for v in x["ci_95_wilson"])
    bc = kq.get("bang_cheo")
    if bc:
        ra["n_cheo"] = int(bc["n"])
        ra["so_o_trong"] = int(bc["so_o_trong"])
        for i, a in enumerate(bc["hang"]):
            for j, b in enumerate(bc["cot"]):
                if bc["o"][i][j]:
                    ra[f"o_{a}_{b}"] = int(bc["o"][i][j])
    return ra


#: khoá SPSS tính được (AGGREGATE đếm theo nhóm) — KTC Wilson, số nhóm, số ô trống chỉ R so
def khoa_spss(py: Mapping[str, float]) -> List[str]:
    return [k for k in py if k.startswith(("n_", "o_"))]


# ─────────────────────────────── kịch bản R (base R, không gói) ───────────────────────────────
def kich_ban_r(ts: Dict[str, Any]) -> str:
    """Thân kịch bản R (sau phần đầu chung đọc `df` và hàm `ghi`) — đếm ĐỘC LẬP với Python bằng `table()`."""
    cot, cc = ts["cot"], ts.get("cot_cheo")
    dong = [f'x <- suppressWarnings(as.numeric(df[["{cot}"]])); x0 <- x[!is.na(x)]; n <- length(x0)',
            'ghi("n_nguon", n); t1 <- table(x0); ghi("so_nhom", length(t1))',
            'wil <- function(k, n) { z <- qnorm(0.975); p <- k / n; m <- 1 + z^2 / n; c0 <- (p + z^2 / (2 * n)) / m; '
            'h <- z * sqrt(p * (1 - p) / n + z^2 / (4 * n^2)) / m; c(if (k == 0) 0 else max(0, c0 - h), '
            'if (k == n) 1 else min(1, c0 + h)) }',
            'for (k in names(t1)) { v <- as.numeric(t1[[k]]); ghi(paste0("n_", k), v); w <- wil(v, n); '
            'ghi(paste0("wl_", k), w[1]); ghi(paste0("wh_", k), w[2]) }',
            'print(t1); print(prop.table(t1))']
    if cc:
        dong += [f'y <- suppressWarnings(as.numeric(df[["{cc}"]])); o <- !is.na(x) & !is.na(y)',
                 'ghi("n_cheo", sum(o)); t2 <- table(x[o], y[o]); ghi("so_o_trong", sum(t2 == 0))',
                 'for (a in rownames(t2)) for (b in colnames(t2)) if (t2[a, b] > 0) '
                 'ghi(paste0("o_", a, "_", b), as.numeric(t2[a, b]))',
                 'print(t2)']
    return "\n".join(dong) + "\n"


# ─────────────────────────────── kịch bản SPSS (AGGREGATE đếm theo nhóm, dạng dài) ───────────────────────────────
def kich_ban_spss(ts: Dict[str, Any], ra_csv: str) -> List[str]:
    """Thân cú pháp SPSS (sau GET DATA chung, tập dữ liệu «dl») — tệp CSV dạng dài hai cột `khoa,n` cùng tên khoá
    với `so_doi_chieu` (đọc bằng `doc_kq_spss`).

    Đo SPSS 31 (11/12/2026): AGGREGATE /OUTFILE=* trên tập vừa DATASET COPY + ACTIVATE KHÔNG thay tập đó (tập vẫn là
    dữ liệu gốc, biến «khoa» không sinh) ⇒ ADD FILES báo Serious error. Mẫu đúng: AGGREGATE ghi thẳng sang tập đã
    DATASET DECLARE, lọc bằng TEMPORARY + SELECT IF (không đụng tập gốc); ADD FILES gọi tập đang mở bằng «*»."""
    cot, cc = ts["cot"], ts.get("cot_cheo")
    ma = 'LTRIM(STRING({b}, F12.0))'
    du_ca = f"NOT MISSING({cot})" + (f" AND NOT MISSING({cc})" if cc else "")
    dong = [f"FREQUENCIES VARIABLES={cot}."]
    if cc:
        dong.append(f"CROSSTABS /TABLES={cot} BY {cc} /CELLS=COUNT.")
    # (tên tập, điều kiện lọc, biến nhóm, biểu thức khoá)
    khoi = [("bd_n", f"NOT MISSING({cot})", None, '"n_nguon"'),
            ("bd_a", f"NOT MISSING({cot})", cot, f'CONCAT("n_", {ma.format(b=cot)})')]
    if cc:
        khoi += [("bd_c", du_ca, None, '"n_cheo"'),
                 ("bd_b", du_ca, f"{cot} {cc}", f'CONCAT("o_", {ma.format(b=cot)}, "_", {ma.format(b=cc)})')]
    for ten, loc, nhom, _k in khoi:
        dong += [f"DATASET DECLARE {ten}.", "TEMPORARY.", f"SELECT IF {loc}."]
        if nhom is None:
            dong += ["COMPUTE bd_mot = 1.", f"AGGREGATE /OUTFILE={ten} /BREAK=bd_mot /n=N."]
        else:
            dong.append(f"AGGREGATE /OUTFILE={ten} /BREAK={nhom} /n=N.")
    for ten, _loc, _nhom, k in khoi:
        dong += [f"DATASET ACTIVATE {ten}.", "STRING khoa (A60).", f"COMPUTE khoa = {k}.", "EXECUTE."]
    # tập đang mở (khối cuối) gọi bằng «*» trong ADD FILES
    dong += ["ADD FILES /FILE=* " + " ".join(f"/FILE={t}" for t, *_ in khoi[:-1]) + " /KEEP=khoa n.", "EXECUTE.",
             "FORMATS n (F12.0).",
             f"SAVE TRANSLATE /OUTFILE='{ra_csv}' /TYPE=CSV /ENCODING='UTF8' /FIELDNAMES /CELLS=VALUES /REPLACE "
             "/KEEP=khoa n."]
    return dong


def doc_kq_spss(p: Path) -> Dict[str, float]:
    """Đọc CSV dạng dài `khoa,n` của SPSS thành bảng khoá → số."""
    with Path(p).open(encoding="utf-8-sig", newline="") as f:
        return {str(r["khoa"]).strip(): float(r["n"]) for r in csv.DictReader(f) if str(r.get("khoa") or "").strip()}


def ten_khoa_doi_chieu(ts: Dict[str, Any]) -> Sequence[str]:
    """Tên khoá cố định R ghi ra (khoá theo nhóm phụ thuộc dữ liệu)."""
    return ("n_nguon", "so_nhom", *(("n_cheo", "so_o_trong") if ts.get("cot_cheo") else ()))
