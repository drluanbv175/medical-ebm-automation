#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""CONSORT-Outcomes 2022 — kết cục chính của thử nghiệm phải đủ BỐN thành phần (15/12/2026).

VÌ SAO CÓ
=========
Sổ phạm vi (`config/pham_vi_loai_nghien_cuu.json`) đo chuẩn vòng đời CONSORT-Outcomes 2022 (Butcher NJ và cs., JAMA
2022;328(22):2252-64, PMID 36511921, DOI 10.1001/jama.2022.21022) là «CHUA_CO». Theo PubMed, CONSORT 2025 (PMID
40228477) đã đưa phần then chốt của phần mở rộng này vào mục 14: mỗi kết cục định trước nêu biến đo cụ thể, CHỈ SỐ
PHÂN TÍCH (giá trị cuối, thay đổi so với ban đầu, thời gian đến biến cố), CÁCH TỔNG HỢP (trung bình, trung vị, tỷ lệ) và
thời điểm. Hệ chỉ chốt hai trong bốn thành phần đó: G1 có `name/measure/timepoint/type`; K18 mục 14 chỉ đo «kết cục
chính», «kết cục phụ», «thời điểm» — không ai hỏi chỉ số phân tích và cách tổng hợp. Cùng một «huyết áp tâm thu tháng
6» có thể là giá trị cuối hay thay đổi so với ban đầu, tổng hợp bằng trung bình hay trung vị: không khai trước là cửa
cho báo cáo chọn lọc kết cục.

LÀM GÌ
======
Kết cục chính của chuỗi `rct` (mọi biến thể thử nghiệm ngẫu nhiên) khai thêm ở `primary_outcome`:
  `analysis_metric` — chỉ số phân tích; `aggregation` — cách tổng hợp.
Kết cục NHỊ PHÂN đánh giá tại một thời điểm có hai thành phần này theo định nghĩa (trạng thái tại thời điểm đánh giá;
tỷ lệ người có biến cố) ⇒ không bắt khai lại; mọi loại dữ liệu khác (liên tục, đếm, thứ tự, thời gian đến biến cố)
phải khai — máy không chọn thay giữa giá trị cuối và thay đổi, trung bình và trung vị.
`kiem(meta, design_code)` trả danh sách vấn đề (rỗng = đạt) cho G1; `dong_ban_thao(meta)` trả đoạn chép vào dòng kết
cục chính của bản thảo G7. K18 (CONSORT 2025 mục 14) đo hai thành phần trên văn bản bản thảo.

Ranh giới: chỉ đọc; không sửa gate_params, không ký. Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import unicodedata
from typing import Any, List, Mapping, Optional, Tuple

import khung_de_tai as KD
import placeholder_contract as PC

VERSION = "CONSORT-Outcomes 2022"
PMID = "36511921"
DOI = "10.1001/jama.2022.21022"

TRUONG = {
    "analysis_metric": "chỉ số phân tích (giá trị cuối · thay đổi so với ban đầu · thời gian đến biến cố …)",
    "aggregation": "cách tổng hợp (trung bình · trung vị · tỷ lệ …)",
}
#: Hai thành phần THEO ĐỊNH NGHĨA của kết cục nhị phân đánh giá tại một thời điểm.
NHI_PHAN = {"analysis_metric": "trạng thái tại thời điểm đánh giá (giá trị cuối)",
            "aggregation": "tỷ lệ người có kết cục trên số người được phân tích"}
_NHI_PHAN = {"nhi phan", "binary", "nhi_phan", "dichotomous"}


def _bo_dau(s: Any) -> str:
    t = unicodedata.normalize("NFD", str(s or "")).replace("đ", "d").replace("Đ", "D")
    return "".join(c for c in t if unicodedata.category(c) != "Mn").strip().lower()


def ap_dung(design_code: Any) -> bool:
    """True cho chuỗi thử nghiệm ngẫu nhiên (`rct`, mọi biến thể chạy trên chuỗi này)."""
    return str(design_code or "").strip().lower() == "rct"


def _po(meta: Optional[Mapping[str, Any]]) -> Mapping[str, Any]:
    meta = meta if isinstance(meta, Mapping) else {}
    po = meta.get("primary_outcome")
    if not isinstance(po, Mapping):
        g1 = ((meta.get("gate_params") or {}).get("G1") or {}) if isinstance(meta.get("gate_params"), Mapping) else {}
        po = g1.get("primary_outcome") if isinstance(g1, Mapping) else None
    return po if isinstance(po, Mapping) else {}


def la_nhi_phan(meta: Optional[Mapping[str, Any]]) -> bool:
    return _bo_dau(KD.ket_cuc_chinh(meta if isinstance(meta, Mapping) else {}).get("type")) in _NHI_PHAN


def thanh_phan(meta: Optional[Mapping[str, Any]]) -> Tuple[Optional[str], Optional[str]]:
    """(chỉ số phân tích, cách tổng hợp): khai thì dùng lời khai; nhị phân chưa khai ⇒ theo định nghĩa; còn lại None."""
    po = _po(meta)
    ra = []
    for khoa in ("analysis_metric", "aggregation"):
        v = po.get(khoa)
        if PC.co_noi_dung_that(v) and not PC.co_o_trong(str(v)):
            ra.append(str(v).strip())
        elif la_nhi_phan(meta):
            ra.append(NHI_PHAN[khoa])
        else:
            ra.append(None)
    return ra[0], ra[1]


def kiem(meta: Optional[Mapping[str, Any]], design_code: Any) -> List[str]:
    """Vấn đề của khai báo kết cục chính theo CONSORT-Outcomes 2022 (rỗng = đạt hoặc không áp dụng)."""
    if not ap_dung(design_code):
        return []
    po = _po(meta)
    chi_so, tong_hop = thanh_phan(meta)
    loi: List[str] = []
    for khoa, gia_tri in (("analysis_metric", chi_so), ("aggregation", tong_hop)):
        if gia_tri is None:
            tinh_trang = "còn ô trống/nhãn nháp" if po.get(khoa) else "chưa khai"
            loi.append(f"primary_outcome.{khoa}: {tinh_trang} — {TRUONG[khoa]} ({VERSION})")
    return loi


def dong_ban_thao(meta: Optional[Mapping[str, Any]], design_code: Any) -> str:
    """«chỉ số phân tích: …; cách tổng hợp: …» cho dòng kết cục chính của bản thảo; "" khi không áp dụng/chưa đủ."""
    if not ap_dung(design_code) or kiem(meta, design_code):
        return ""
    chi_so, tong_hop = thanh_phan(meta)
    return f"chỉ số phân tích: {chi_so}; cách tổng hợp: {tong_hop}"
