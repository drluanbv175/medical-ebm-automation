#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""mo_hinh_mo_ta_ca.py — BÁO CÁO CA LÂM SÀNG: mô tả DIỄN TIẾN của một người bệnh theo các mốc thời gian (dòng thời
gian CARE 2013 mục 7 và kết cục theo dõi mục 10).

Vì sao (16/12/2026, loại 3/23 của «Phạm vi mọi loại nghiên cứu» — biến thể case_report phải đi trọn G0 → G10): một
báo cáo ca có ĐÚNG MỘT người bệnh. Mọi bộ máy suy luận của mã chuỗi cắt ngang (tỷ lệ + KTC Wilson, hồi quy) suy biến
khi n = 1 (độ lệch chuẩn không xác định, KTC của 1/1 là 20,7–100%) và sai đối tượng: CARE 2013 (Gagnier 2013, PMID
24228906; giải thích Riley 2017, PMID 28529185) đòi trình bày ca — thông tin người bệnh, dòng thời gian, đánh giá chẩn
đoán, can thiệp, theo dõi và kết cục — KHÔNG đòi ước lượng quần thể. Bộ máy này chỉ MÔ TẢ.

Dữ liệu: MỘT dòng (một người bệnh). Chỉ số chính có một cột cho mỗi mốc của dòng thời gian, khai theo thứ tự mốc (vai ma
trận «lan_do» cho mốc sớm hơn + «ket_cuc_chinh» cho mốc cuối — cùng ghép cặp MT-14 với đo lặp); ngày của từng mốc (số
ngày kể từ lần khám đầu) khai ở G1 (`co_mau.tham_so.thoi_diem` của biến thể — ngày ghi trong hồ sơ, `bien_the_thiet_ke.
moc_thoi_gian_ca`). Chỉ số phụ (tuỳ chọn): danh sách cột phẳng, chỉ số này nối chỉ số kia, mỗi chỉ số đủ một cột cho
mỗi mốc.

Đầu ra cho TỪNG chỉ số: giá trị theo từng mốc (ngày, giá trị), giá trị đầu và cuối, thay đổi tuyệt đối (cuối − đầu) và
tương đối (% so với đầu), nhỏ nhất và lớn nhất kèm mốc xảy ra. Thời gian theo dõi = ngày mốc cuối − ngày mốc đầu. KHÔNG
có KTC, p hay kiểm định — một người bệnh không cho suy luận quần thể (Murad 2018, PMID 29420178: kết luận nhân quả từ
báo cáo ca chỉ là giả thuyết).

Từ chối (TuChoi — không đoán): số dòng khác 1; ngày mốc không tăng dần hoặc khác số cột; ô trống hay không phải số ở
một mốc đã khai (mốc khai mà không đo là khai sai dòng thời gian — sửa ở G1/ma trận); dưới 2 mốc; khai trùng cột.

Ngoài phạm vi: suy luận nhân quả, so sánh với ca khác (chuỗi ca dùng biến thể case_series). Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import csv
import math
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence

NGUON = [
    "Gagnier JJ và cs. J Med Case Rep 2013;7:223 (PMID 24228906) — CARE 2013 mục 7 (dòng thời gian) và mục 10 (theo "
    "dõi và kết cục)",
    "Riley DS và cs. J Clin Epidemiol 2017;89:218-35 (PMID 28529185) — giải thích và minh hoạ CARE",
    "Murad MH và cs. BMJ Evid Based Med 2018;23(2):60-3 (PMID 29420178) — chất lượng phương pháp của báo cáo ca và "
    "chuỗi ca",
]
#: trần số mốc của một dòng thời gian (báo cáo ca thường 3–10 mốc) — quá trần là sai cột, không đoán
MOC_TOI_DA = 40


class TuChoi(RuntimeError):
    """Dữ liệu/đặc tả không mô tả được đúng phương pháp — dừng, không đoán."""


def _so(v: Any, cot: str) -> float:
    """Giá trị số của ô; ô trống, NaN hay chữ ⇒ TuChoi (mốc đã khai phải có số đo)."""
    if v is None or (isinstance(v, str) and not v.strip()) or (isinstance(v, float) and math.isnan(v)):
        raise TuChoi(f"mo_ta_ca: «{cot}» trống — mốc đã khai trên dòng thời gian phải có số đo (mốc không đo thì bỏ "
                     "khỏi dòng thời gian ở G1 và ma trận mục tiêu–biến)")
    try:
        x = float(str(v).strip().replace(",", "."))
    except ValueError as e:
        raise TuChoi(f"mo_ta_ca: «{cot}» có giá trị «{v}» không phải số") from e
    if math.isnan(x) or math.isinf(x):
        raise TuChoi(f"mo_ta_ca: «{cot}» không phải số hữu hạn")
    return x


def nhom_chi_so(cot_moc: Sequence[str], cot_phu: Optional[Sequence[str]]) -> List[List[str]]:
    """Danh sách cột theo chỉ số: chỉ số chính trước, rồi các chỉ số phụ cắt từ danh sách phẳng theo số mốc."""
    k = len(cot_moc)
    phu = [str(c) for c in cot_phu or []]
    if k and len(phu) % k:
        raise TuChoi(f"mo_ta_ca: cot_phu có {len(phu)} cột, không chia hết cho {k} mốc — mỗi chỉ số phụ một cột cho "
                     "mỗi mốc, chỉ số này nối chỉ số kia")
    return [[str(c) for c in cot_moc], *[phu[i:i + k] for i in range(0, len(phu), k)]]


def phan_tich(hang: List[Dict[str, Any]], cot_moc: Sequence[str], ngay_moc: Sequence[Any],
              cot_phu: Optional[Sequence[str]] = None) -> Dict[str, Any]:
    """Mô tả diễn tiến từng chỉ số theo dòng thời gian của MỘT người bệnh (xem docstring mô-đun)."""
    if len(hang) != 1:
        raise TuChoi(f"mo_ta_ca: báo cáo ca có đúng MỘT người bệnh — dữ liệu khoá có {len(hang)} dòng (nhiều ca là "
                     "chuỗi ca: biến thể case_series)")
    cot_moc = [str(c) for c in cot_moc]
    if len(cot_moc) < 2:
        raise TuChoi("mo_ta_ca: dòng thời gian cần ≥ 2 mốc (mỗi mốc một cột của chỉ số chính)")
    if len(cot_moc) > MOC_TOI_DA:
        raise TuChoi(f"mo_ta_ca: {len(cot_moc)} mốc vượt trần {MOC_TOI_DA} — kiểm lại danh sách cột")
    try:
        ngay = [float(x) for x in ngay_moc]
    except (TypeError, ValueError) as e:
        raise TuChoi(f"mo_ta_ca: ngày mốc phải là số ({list(ngay_moc)!r})") from e
    if len(ngay) != len(cot_moc):
        raise TuChoi(f"mo_ta_ca: {len(ngay)} ngày mốc nhưng {len(cot_moc)} cột chỉ số chính — mỗi mốc một ngày")
    if any(not math.isfinite(x) for x in ngay) or any(b <= a for a, b in zip(ngay, ngay[1:])):
        raise TuChoi(f"mo_ta_ca: ngày mốc phải hữu hạn và TĂNG dần ({ngay})")
    nhom = nhom_chi_so(cot_moc, cot_phu)
    tat = [c for g in nhom for c in g]
    trung = sorted({c for c in tat if tat.count(c) > 1})
    if trung:
        raise TuChoi(f"mo_ta_ca: cột khai trùng {trung} — mỗi chỉ số ở mỗi mốc một cột riêng")
    r = hang[0]
    chi_so = []
    for j, cot in enumerate(nhom, 1):
        v = [_so(r.get(c), c) for c in cot]
        dau, cuoi = v[0], v[-1]
        i_min = min(range(len(v)), key=lambda i: (v[i], i))
        i_max = max(range(len(v)), key=lambda i: (v[i], -i))
        chi_so.append({"chi_so": j, "cot": list(cot), "ten": cot[-1], "n": len(v),
                       "chuoi": [{"moc": i + 1, "ngay": ngay[i], "cot": c, "gia_tri": v[i]} for i, c in enumerate(cot)],
                       "dau": dau, "ngay_dau": ngay[0], "cuoi": cuoi, "ngay_cuoi": ngay[-1], "thay_doi": cuoi - dau,
                       "thay_doi_pt": (cuoi - dau) / abs(dau) * 100 if dau else None,
                       "nho_nhat": v[i_min], "ngay_nho_nhat": ngay[i_min], "lon_nhat": v[i_max],
                       "ngay_lon_nhat": ngay[i_max]})
    return {"n_nguoi": 1, "so_moc": len(cot_moc), "ngay_moc": ngay, "thoi_gian_theo_doi": ngay[-1] - ngay[0],
            "so_chi_so": len(chi_so), "chi_so": chi_so, "cot_moc": cot_moc,
            "phuong_phap": ("mô tả diễn tiến từng chỉ số theo dòng thời gian của một người bệnh: giá trị ở từng mốc, "
                            "giá trị đầu và cuối, thay đổi tuyệt đối và tương đối, nhỏ nhất và lớn nhất kèm mốc xảy ra "
                            "(CARE 2013 mục 7 và 10); không có khoảng tin cậy hay kiểm định"),
            "nguon": list(NGUON),
            "ghi_chu": ("một người bệnh — không suy luận quần thể, không kiểm định; liên hệ giữa can thiệp và diễn "
                        "tiến là giả thuyết cần nghiên cứu có nhóm so sánh kiểm chứng (Murad 2018)")}


def so_doi_chieu(kq: Dict[str, Any]) -> Dict[str, float]:
    """Đại lượng đối chiếu với R/SPSS (cùng tên khoá với kịch bản R và CSV dạng dài của SPSS): chỉ số thứ j —
    `dau_j`, `cuoi_j`, `td_j` (cuối − đầu), `min_j`, `max_j`, `n_j`; thêm `so_moc`, `tg_theo_doi`."""
    ra: Dict[str, float] = {"so_moc": int(kq["so_moc"]), "tg_theo_doi": float(kq["thoi_gian_theo_doi"])}
    for c in kq["chi_so"]:
        j = c["chi_so"]
        ra |= {f"dau_{j}": c["dau"], f"cuoi_{j}": c["cuoi"], f"td_{j}": c["thay_doi"], f"min_{j}": c["nho_nhat"],
               f"max_{j}": c["lon_nhat"], f"n_{j}": int(c["n"])}
    return ra


def khoa_spss(py: Mapping[str, float]) -> List[str]:
    """SPSS so mọi khoá theo chỉ số; số mốc và thời gian theo dõi (lấy từ khai báo G1, không từ dữ liệu) chỉ R so."""
    return [k for k in py if k not in ("so_moc", "tg_theo_doi")]


# ─────────────────────────────── kịch bản R (base R, không gói) ───────────────────────────────
def kich_ban_r(ts: Dict[str, Any]) -> str:
    """Thân kịch bản R (sau phần đầu chung đọc `df` và hàm `ghi`) — tính ĐỘC LẬP với Python bằng base R."""
    nhom = nhom_chi_so(ts["cot_moc"], ts.get("cot_phu"))
    ngay = ", ".join(repr(float(x)) for x in ts["ngay_moc"])
    ds = ", ".join("c(" + ", ".join(f'"{c}"' for c in g) + ")" for g in nhom)
    return "\n".join([
        f"ngay <- c({ngay})",
        f"nhom <- list({ds})",
        'stopifnot(nrow(df) == 1)',
        'ghi("so_moc", length(ngay)); ghi("tg_theo_doi", ngay[length(ngay)] - ngay[1])',
        "for (j in seq_along(nhom)) { v <- as.numeric(unlist(df[1, nhom[[j]]]))",
        '  ghi(paste0("dau_", j), v[1]); ghi(paste0("cuoi_", j), v[length(v)])',
        '  ghi(paste0("td_", j), v[length(v)] - v[1]); ghi(paste0("min_", j), min(v)); ghi(paste0("max_", j), max(v))',
        '  ghi(paste0("n_", j), sum(!is.na(v)))',
        "  print(data.frame(ngay = ngay, gia_tri = v)) }",
    ]) + "\n"


# ─────────────────────────────── kịch bản SPSS (dạng dài khoá–giá trị) ───────────────────────────────
def kich_ban_spss(ts: Dict[str, Any], ra_csv: str) -> List[str]:
    """Thân cú pháp SPSS (sau GET DATA chung, tập dữ liệu «dl» một dòng) — CSV dạng dài `khoa,gia_tri` cùng tên khoá
    với `so_doi_chieu` (đọc bằng `doc_kq_spss`). Mỗi chỉ số j: COMPUTE đầu/cuối/thay đổi và MIN/MAX/NVALID trên các cột
    mốc của nó; VARSTOCASES chuyển các biến kết quả thành hai cột khoá–giá trị."""
    nhom = nhom_chi_so(ts["cot_moc"], ts.get("cot_phu"))
    lenh, ten = [], []
    for j, g in enumerate(nhom, 1):
        ds = ", ".join(g)
        lenh += [f"COMPUTE dau_{j} = {g[0]}.", f"COMPUTE cuoi_{j} = {g[-1]}.", f"COMPUTE td_{j} = {g[-1]} - {g[0]}.",
                 f"COMPUTE min_{j} = MIN({ds}).", f"COMPUTE max_{j} = MAX({ds}).", f"COMPUTE n_{j} = NVALID({ds})."]
        ten += [f"dau_{j}", f"cuoi_{j}", f"td_{j}", f"min_{j}", f"max_{j}", f"n_{j}"]
    return [
        *lenh,
        "EXECUTE.",
        f"LIST VARIABLES={' '.join(ten)}.",
        f"VARSTOCASES /MAKE gia_tri FROM {' '.join(ten)} /INDEX=khoa(gia_tri).",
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
    """Tên khoá R ghi ra (phụ thuộc số chỉ số đã khai — không phụ thuộc dữ liệu)."""
    k = len(nhom_chi_so(ts["cot_moc"], ts.get("cot_phu")))
    return ("so_moc", "tg_theo_doi", *[f"{x}_{j}" for j in range(1, k + 1)
                                       for x in ("dau", "cuoi", "td", "min", "max", "n")])
