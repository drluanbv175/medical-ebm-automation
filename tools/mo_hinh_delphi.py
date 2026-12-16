#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""mo_hinh_delphi.py — ĐỒNG THUẬN CHUYÊN GIA THEO KỸ THUẬT DELPHI: tổng hợp điểm chấm của hội đồng chuyên gia qua các
vòng và phân loại từng mục theo định nghĩa đồng thuận ĐỊNH TRƯỚC.

Vì sao (16/12/2026, loại 4/23 của «Phạm vi mọi loại nghiên cứu» — biến thể consensus_delphi phải đi trọn G0 → G10):
đơn vị phân tích của nghiên cứu Delphi là MỤC (phát biểu/tiêu chí) được hội đồng chấm qua nhiều vòng, không phải người
tham gia của một mẫu. Bộ máy cắt ngang (tỷ lệ + KTC Wilson, hồi quy) sai đối tượng: hội đồng chọn có chủ đích, không
ngẫu nhiên, nên khoảng tin cậy không có nghĩa suy rộng. ACCORD 2024 (Gattrell 2024, PMID 38261576) đòi báo cáo định
nghĩa đồng thuận và lý do (M12), mục đạt đồng thuận có được chấm lại không (M13), số người và tỷ lệ phản hồi TỪNG vòng
(R3), kết quả cuối định lượng — trung vị, khoảng, phần trăm (R4). Định nghĩa phổ biến nhất là phần trăm đồng ý, ngưỡng
trung vị 75% (Diamond 2014, PMID 24581294).

Dữ liệu: MỖI DÒNG MỘT THÀNH VIÊN HỘI ĐỒNG đã phản hồi vòng 1. Mỗi mục có một cột cho mỗi vòng, khai theo thứ tự vòng
(vai ma trận «lan_do» cho vòng sớm hơn + kết cục ở vòng cuối — cùng ghép cặp MT-14 với đo lặp); danh sách cột PHẲNG nhóm
theo mục: mục 1 vòng 1…R, mục 2 vòng 1…R, … Điểm chấm là số nguyên trên thang 1–9 (1–3 không đồng ý/không quan trọng,
4–6 phân vân, 7–9 đồng ý/rất quan trọng). Ô trống = thành viên không phản hồi vòng đó (bỏ khỏi mẫu số của mục ở vòng
đó, không điền khuyết). Số người được mời (`n_moi`, khai ở G1) là mẫu số của tỷ lệ phản hồi.

Đầu ra:
  - từng vòng: số thành viên phản hồi (≥ 1 điểm ở vòng đó), tỷ lệ phản hồi so với số được mời, số giữ lại từ vòng trước;
  - từng mục × từng vòng: số điểm, trung vị, tứ phân vị 1 và 3 (nội suy tuyến tính — cùng `quantile(type = 7)` của R),
    phần trăm chấm 7–9, phần trăm chấm 1–3 và phân loại: «đưa vào» (phần trăm 7–9 ≥ ngưỡng), «loại» (phần trăm 1–3 ≥
    ngưỡng), còn lại «chưa đồng thuận»;
  - từng mục: phân loại ở vòng cuối, vòng mà phân loại cuối bắt đầu giữ ổn định, thay đổi phần trăm 7–9 giữa hai vòng
    cuối (điểm phần trăm — mô tả, không ngưỡng);
  - toàn bộ: số mục đưa vào / loại / chưa đồng thuận ở vòng cuối, số mục đổi phân loại giữa hai vòng cuối.
KHÔNG có KTC, p hay kiểm định — hội đồng chọn có chủ đích, kết quả mô tả ý kiến của chính hội đồng.

Từ chối (TuChoi — không đoán): ít hơn 2 vòng; số cột không chia hết cho số vòng; khai trùng cột; điểm không phải số
nguyên 1–9; ngưỡng không nằm trong (0,5; 1] (ngưỡng ≤ 0,5 cho phép một mục vừa «đưa vào» vừa «loại»); một mục không có
điểm nào ở một vòng (mục rơi khỏi vòng phải khai lại cột ở G1/ma trận); số dòng vượt số được mời.

Ngoài phạm vi: phân tích định tính bình luận tự do, kỹ thuật nhóm danh nghĩa họp trực tiếp, hệ số Kendall W. Cần bác sĩ
kiểm chứng.
"""
from __future__ import annotations

import csv
import math
import os
import re
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence

NGUON = [
    "Gattrell WT và cs. PLoS Med 2024;21(1):e1004326 (PMID 38261576) — ACCORD 2024: định nghĩa đồng thuận (M12), chấm "
    "lại mục đã đồng thuận (M13), người tham gia từng vòng (R3), kết quả cuối định lượng (R4)",
    "Diamond IR và cs. J Clin Epidemiol 2014;67(4):401-9 (PMID 24581294) — định nghĩa đồng thuận bằng phần trăm đồng "
    "ý, ngưỡng trung vị 75%",
]
#: thang điểm 1–9 và hai vùng của phân loại (vùng giữa 4–6 là phân vân)
THANG_MIN, THANG_MAX = 1, 9
DONG_Y_TU = 7
LOAI_DEN = 3
#: trần số vòng và số mục (Delphi thường 2–4 vòng, vài chục mục) — quá trần là sai cột, không đoán
VONG_TOI_DA = 10
MUC_TOI_DA = 200
TRANG_THAI = ("dua_vao", "loai", "chua_dong_thuan")
NHAN_TRANG_THAI = {"dua_vao": "đưa vào", "loai": "loại", "chua_dong_thuan": "chưa đồng thuận"}


class TuChoi(RuntimeError):
    """Dữ liệu/đặc tả không phân tích được đúng phương pháp — dừng, không đoán."""


def _diem(v: Any, cot: str) -> Optional[int]:
    """Điểm chấm của ô: trống/NaN ⇒ None (không phản hồi); số nguyên 1–9 ⇒ int; còn lại ⇒ TuChoi."""
    if v is None or (isinstance(v, str) and not v.strip()) or (isinstance(v, float) and math.isnan(v)):
        return None
    try:
        x = float(str(v).strip().replace(",", "."))
    except ValueError as e:
        raise TuChoi(f"delphi: «{cot}» có giá trị «{v}» không phải số") from e
    if not math.isfinite(x) or x != int(x) or not THANG_MIN <= x <= THANG_MAX:
        raise TuChoi(f"delphi: «{cot}» = {v} — điểm chấm phải là số nguyên {THANG_MIN}–{THANG_MAX}")
    return int(x)


def tu_phan_vi(v: Sequence[float], q: float) -> float:
    """Phân vị q của dãy (nội suy tuyến tính giữa hai thống kê thứ tự — `quantile(type = 7)` của R)."""
    s = sorted(float(x) for x in v)
    h = (len(s) - 1) * q
    lo = math.floor(h)
    return s[lo] + (h - lo) * (s[min(lo + 1, len(s) - 1)] - s[lo])


def nhom_muc(cot_muc: Sequence[str], so_vong: int) -> List[List[str]]:
    """Danh sách cột theo mục (mục 1 trước), mỗi mục đúng `so_vong` cột theo thứ tự vòng."""
    cot = [str(c) for c in cot_muc]
    if so_vong < 2:
        raise TuChoi(f"delphi: {so_vong} vòng — kỹ thuật Delphi cần ≥ 2 vòng (có phản hồi nhóm giữa các vòng)")
    if so_vong > VONG_TOI_DA:
        raise TuChoi(f"delphi: {so_vong} vòng vượt trần {VONG_TOI_DA} — kiểm lại khai báo")
    if not cot or len(cot) % so_vong:
        raise TuChoi(f"delphi: {len(cot)} cột không chia hết cho {so_vong} vòng — mỗi mục một cột cho mỗi vòng, mục "
                     "này nối mục kia")
    if len(cot) // so_vong > MUC_TOI_DA:
        raise TuChoi(f"delphi: {len(cot) // so_vong} mục vượt trần {MUC_TOI_DA} — kiểm lại danh sách cột")
    trung = sorted({c for c in cot if cot.count(c) > 1})
    if trung:
        raise TuChoi(f"delphi: cột khai trùng {trung} — mỗi mục ở mỗi vòng một cột riêng")
    return [cot[i:i + so_vong] for i in range(0, len(cot), so_vong)]


def ten_muc(cot: Sequence[str]) -> str:
    """Tên đọc của một mục: phần đầu chung của các cột theo vòng, bỏ hậu tố vòng («m01_v1, m01_v2» ⇒ «m01»); không có
    phần chung ⇒ tên cột vòng cuối."""
    chung = re.sub(r"[_\-. ]*(?:vong|round|v|r)?[_\-. ]*$", "", os.path.commonprefix([str(c) for c in cot]),
                   flags=re.IGNORECASE)
    return chung or str(cot[-1])


def phan_loai(p_dong_y: float, p_loai: float, nguong: float) -> str:
    """Phân loại một mục ở một vòng theo định nghĩa đồng thuận định trước."""
    if p_dong_y >= nguong:
        return "dua_vao"
    if p_loai >= nguong:
        return "loai"
    return "chua_dong_thuan"


def phan_tich(hang: List[Dict[str, Any]], cot_muc: Sequence[str], so_vong: Any, nguong: Any = 0.75,
              n_moi: Any = None) -> Dict[str, Any]:
    """Tổng hợp điểm chấm Delphi theo vòng và phân loại từng mục (xem docstring mô-đun)."""
    try:
        so_vong = int(so_vong)
        nguong = float(nguong)
    except (TypeError, ValueError) as e:
        raise TuChoi(f"delphi: số vòng/ngưỡng không phải số ({so_vong!r}, {nguong!r})") from e
    if not 0.5 < nguong <= 1:
        raise TuChoi(f"delphi: ngưỡng đồng thuận {nguong} phải trong (0,5; 1] — ngưỡng ≤ 0,5 cho phép một mục vừa «đưa "
                     "vào» vừa «loại»")
    nhom = nhom_muc(cot_muc, so_vong)
    if not hang:
        raise TuChoi("delphi: không có thành viên hội đồng nào trong dữ liệu khoá")
    if n_moi is not None:
        try:
            n_moi = int(n_moi)
        except (TypeError, ValueError) as e:
            raise TuChoi(f"delphi: số người được mời «{n_moi}» không phải số nguyên") from e
        if n_moi < len(hang):
            raise TuChoi(f"delphi: dữ liệu có {len(hang)} thành viên nhưng chỉ {n_moi} người được mời")
    diem = [[[_diem(r.get(c), c) for c in g] for g in nhom] for r in hang]  # [người][mục][vòng]
    vong = []
    phan_hoi_truoc: Optional[set] = None
    for v in range(so_vong):
        co = {i for i, nguoi in enumerate(diem) if any(m[v] is not None for m in nguoi)}
        vong.append({"vong": v + 1, "n_phan_hoi": len(co),
                     "ty_le_phan_hoi": (len(co) / n_moi) if n_moi else None,
                     "giu_lai": None if phan_hoi_truoc is None else len(co & phan_hoi_truoc)})
        phan_hoi_truoc = co
    muc = []
    for j, g in enumerate(nhom):
        theo_vong = []
        for v in range(so_vong):
            x = [nguoi[j][v] for nguoi in diem if nguoi[j][v] is not None]
            if not x:
                raise TuChoi(f"delphi: mục {j + 1} (cột «{g[v]}») không có điểm nào ở vòng {v + 1} — mục rơi khỏi vòng "
                             "phải khai lại cột ở G1 và ma trận mục tiêu–biến")
            p_dy = sum(1 for d in x if d >= DONG_Y_TU) / len(x)
            p_lo = sum(1 for d in x if d <= LOAI_DEN) / len(x)
            theo_vong.append({"vong": v + 1, "cot": g[v], "n": len(x), "trung_vi": tu_phan_vi(x, 0.5),
                              "q1": tu_phan_vi(x, 0.25), "q3": tu_phan_vi(x, 0.75), "nho_nhat": min(x),
                              "lon_nhat": max(x), "p_dong_y": p_dy, "p_loai": p_lo,
                              "trang_thai": phan_loai(p_dy, p_lo, nguong)})
        cuoi = theo_vong[-1]["trang_thai"]
        on_dinh = so_vong
        while on_dinh > 1 and theo_vong[on_dinh - 2]["trang_thai"] == cuoi:
            on_dinh -= 1
        muc.append({"muc": j + 1, "cot": list(g), "ten": ten_muc(g), "vong": theo_vong, "trang_thai_cuoi": cuoi,
                    "vong_on_dinh": on_dinh,
                    "thay_doi_dong_y": theo_vong[-1]["p_dong_y"] - theo_vong[-2]["p_dong_y"],
                    "doi_trang_thai_cuoi": theo_vong[-1]["trang_thai"] != theo_vong[-2]["trang_thai"]})
    dem = {t: sum(1 for m in muc if m["trang_thai_cuoi"] == t) for t in TRANG_THAI}
    return {"n_thanh_vien": len(hang), "n_moi": n_moi, "so_vong": so_vong, "so_muc": len(muc), "nguong": nguong,
            "thang": [THANG_MIN, THANG_MAX], "vung_dong_y": [DONG_Y_TU, THANG_MAX], "vung_loai": [THANG_MIN, LOAI_DEN],
            "vong": vong, "muc": muc, "so_dua_vao": dem["dua_vao"], "so_loai": dem["loai"],
            "so_chua_dong_thuan": dem["chua_dong_thuan"], "ty_le_dua_vao": dem["dua_vao"] / len(muc),
            "so_doi_trang_thai_cuoi": sum(1 for m in muc if m["doi_trang_thai_cuoi"]),
            "phuong_phap": (f"tổng hợp điểm chấm thang {THANG_MIN}–{THANG_MAX} của hội đồng theo từng vòng: trung vị, "
                            f"tứ phân vị, phần trăm chấm {DONG_Y_TU}–{THANG_MAX} và {THANG_MIN}–{LOAI_DEN}; đồng thuận "
                            f"định trước là ≥ {nguong * 100:g}% chấm {DONG_Y_TU}–{THANG_MAX} (đưa vào) hoặc ≥ "
                            f"{nguong * 100:g}% chấm {THANG_MIN}–{LOAI_DEN} (loại); phân loại cuối theo vòng "
                            f"{so_vong} (ACCORD 2024 mục M12, R3, R4)"),
            "nguon": list(NGUON),
            "ghi_chu": ("hội đồng chọn có chủ đích — kết quả mô tả ý kiến của chính hội đồng, không suy rộng nên không "
                        "có khoảng tin cậy hay kiểm định; đồng thuận không phải bằng chứng về hiệu quả")}


def so_doi_chieu(kq: Dict[str, Any]) -> Dict[str, float]:
    """Đại lượng đối chiếu với R/SPSS (cùng tên khoá với kịch bản R và CSV dạng dài của SPSS): vòng r — `ph_r` (số
    phản hồi); mục j vòng r — `n_j_r`, `dy_j_r` (tỷ lệ chấm 7–9), `lo_j_r` (tỷ lệ chấm 1–3), `tv_j_r` (trung vị); toàn
    bộ — `so_dua_vao`, `so_loai`, `so_chua`."""
    ra: Dict[str, float] = {f"ph_{v['vong']}": int(v["n_phan_hoi"]) for v in kq["vong"]}
    for m in kq["muc"]:
        for x in m["vong"]:
            k = f"{m['muc']}_{x['vong']}"
            ra |= {f"n_{k}": int(x["n"]), f"dy_{k}": x["p_dong_y"], f"lo_{k}": x["p_loai"], f"tv_{k}": x["trung_vi"]}
    return ra | {"so_dua_vao": kq["so_dua_vao"], "so_loai": kq["so_loai"], "so_chua": kq["so_chua_dong_thuan"]}


def khoa_spss(py: Mapping[str, float]) -> List[str]:
    """SPSS so mọi khoá (AGGREGATE đếm, trung bình cờ, MEDIAN; đếm phân loại cuối bằng COMPUTE trên tập gộp)."""
    return list(py)


# ─────────────────────────────── kịch bản R (base R, không gói) ───────────────────────────────
def kich_ban_r(ts: Dict[str, Any]) -> str:
    """Thân kịch bản R (sau phần đầu chung đọc `df` và hàm `ghi`) — tính ĐỘC LẬP với Python bằng base R."""
    R = int(ts["so_vong"])
    nhom = nhom_muc(ts["cot_muc"], R)
    ds = ", ".join("c(" + ", ".join(f'"{c}"' for c in g) + ")" for g in nhom)
    return "\n".join([
        f"nhom <- list({ds})",
        f"R <- {R}; nguong <- {float(ts.get('nguong_dong_thuan') or 0.75)!r}",
        "for (r in seq_len(R)) { cr <- vapply(nhom, function(g) g[r], character(1))",
        '  ghi(paste0("ph_", r), sum(rowSums(!is.na(as.matrix(df[, cr, drop = FALSE]))) > 0)) }',
        "tt <- character(0)",
        "for (j in seq_along(nhom)) { for (r in seq_len(R)) { v <- as.numeric(df[[nhom[[j]][r]]]); v <- v[!is.na(v)]",
        f"    dy <- mean(v >= {DONG_Y_TU}); lo <- mean(v <= {LOAI_DEN}); k <- paste0(j, \"_\", r)",
        '    ghi(paste0("n_", k), length(v)); ghi(paste0("dy_", k), dy); ghi(paste0("lo_", k), lo)',
        '    ghi(paste0("tv_", k), median(v)) }',
        '  tt[j] <- if (dy >= nguong) "dua_vao" else if (lo >= nguong) "loai" else "chua" }',
        'ghi("so_dua_vao", sum(tt == "dua_vao")); ghi("so_loai", sum(tt == "loai")); ghi("so_chua", sum(tt == "chua"))',
        "print(table(tt))",
    ]) + "\n"


# ─────────────────────────────── kịch bản SPSS (dạng dài khoá–giá trị) ───────────────────────────────
def kich_ban_spss(ts: Dict[str, Any], ra_csv: str) -> List[str]:
    """Thân cú pháp SPSS (sau GET DATA chung, tập dữ liệu «dl») — CSV dạng dài `khoa,gia_tri` cùng tên khoá với
    `so_doi_chieu` (đọc bằng `doc_kq_spss`). Cờ 0/1 chấm 7–9 và 1–3 cho từng cột (ô trống ⇒ thiếu), cờ phản hồi từng
    vòng (NVALID ≥ 1); AGGREGATE toàn tệp (một nhóm hằng) sang tập đã DATASET DECLARE: NU (số điểm), MEAN cờ (tỷ lệ),
    MEDIAN, SUM cờ phản hồi; trên tập gộp COMPUTE đếm phân loại vòng cuối theo ngưỡng; VARSTOCASES ra hai cột
    khoá–giá trị. Danh sách hàm AGGREGATE và biến VARSTOCASES gói nhiều dòng (`cau_noi_spss.goi_ds`): đo 16/12/2026
    trên IBM SPSS thật — một dòng vài nghìn byte (12 mục × 3 vòng) ⇒ «Cannot complete this action while the syntax is
    incomplete»; R khớp nên lỗi chỉ lộ ra ở lượt kiểm chéo SPSS."""
    import cau_noi_spss as CNS  # noqa: PLC0415

    R = int(ts["so_vong"])
    nhom = nhom_muc(ts["cot_muc"], R)
    nguong = float(ts.get("nguong_dong_thuan") or 0.75)
    lenh = ["COMPUTE dp_mot = 1."]
    gop, ten = [], []
    for r in range(1, R + 1):
        cr = ", ".join(g[r - 1] for g in nhom)
        lenh.append(f"COMPUTE dp_ph_{r} = (NVALID({cr}) >= 1).")
        gop.append(f"/ph_{r}=SUM(dp_ph_{r})")
        ten.append(f"ph_{r}")
    for j, g in enumerate(nhom, 1):
        for r, c in enumerate(g, 1):
            k = f"{j}_{r}"
            lenh += [f"COMPUTE dp_dy_{k} = ({c} >= {DONG_Y_TU}).", f"COMPUTE dp_lo_{k} = ({c} <= {LOAI_DEN})."]
            gop += [f"/n_{k}=NU({c})", f"/dy_{k}=MEAN(dp_dy_{k})", f"/lo_{k}=MEAN(dp_lo_{k})", f"/tv_{k}=MEDIAN({c})"]
            ten += [f"n_{k}", f"dy_{k}", f"lo_{k}", f"tv_{k}"]
    k_cuoi = [f"{j}_{R}" for j in range(1, len(nhom) + 1)]
    dem = [
        "COMPUTE so_dua_vao = 0.", "COMPUTE so_loai = 0.", "COMPUTE so_chua = 0.",
        *[x for k in k_cuoi for x in (
            f"IF (dy_{k} >= {nguong!r}) so_dua_vao = so_dua_vao + 1.",
            f"IF (dy_{k} < {nguong!r} AND lo_{k} >= {nguong!r}) so_loai = so_loai + 1.",
            f"IF (dy_{k} < {nguong!r} AND lo_{k} < {nguong!r}) so_chua = so_chua + 1.")],
    ]
    ten += ["so_dua_vao", "so_loai", "so_chua"]
    return [
        *lenh,
        "EXECUTE.",
        "DATASET DECLARE dp_g.",
        "AGGREGATE /OUTFILE=dp_g /BREAK=dp_mot\n    " + CNS.goi_ds(gop) + ".",
        "DATASET ACTIVATE dp_g.",
        *dem,
        "EXECUTE.",
        "VARSTOCASES /MAKE gia_tri FROM\n    " + CNS.goi_ds(ten) + "\n  /INDEX=khoa(gia_tri).",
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
    """Tên khoá R ghi ra (phụ thuộc số mục và số vòng đã khai — không phụ thuộc dữ liệu)."""
    R = int(ts["so_vong"])
    k = len(nhom_muc(ts["cot_muc"], R))
    return (*[f"ph_{r}" for r in range(1, R + 1)],
            *[f"{x}_{j}_{r}" for j in range(1, k + 1) for r in range(1, R + 1) for x in ("n", "dy", "lo", "tv")],
            "so_dua_vao", "so_loai", "so_chua")
