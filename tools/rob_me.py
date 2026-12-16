#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ROB-ME — nguy cơ sai lệch do THIẾU BẰNG CHỨNG trong tổng quan hệ thống có phân tích gộp (15/12/2026).

VÌ SAO CÓ
=========
Sổ phạm vi (`config/pham_vi_loai_nghien_cuu.json`) đo chuẩn vòng đời ROB-ME (Page MJ và cs., BMJ 2023;383:e076754,
PMID 37984978, DOI 10.1136/bmj-2023-076754) là «CHUA_CO»: G6 của chuỗi `sr_ma` chạy kiểm định Egger khi đủ số nghiên
cứu rồi G7 chép số — không ai phán xét nguy cơ sai lệch do kết quả bị vắng cho TỪNG phép gộp, cũng không tách hai
nguồn vắng: kết quả ĐÃ BIẾT là vắng (nghiên cứu đo kết cục mà không báo cáo — đối chiếu đề cương/đăng ký) và kết quả
CHƯA BIẾT có vắng hay không (cả nghiên cứu không công bố — độ phủ tìm kiếm, hiệu ứng nghiên cứu nhỏ). Egger chỉ là
một mảnh của vế sau, và không chạy được khi dưới 10 nghiên cứu.

LÀM GÌ
======
Nhóm tổng quan khai ở `study_meta.gate_params.G6.rob_me` một DANH SÁCH, mỗi phép gộp một mục:
  {"tong_hop": tên phép gộp/kết cục, "ket_qua_biet_vang": …, "ket_qua_chua_biet_vang": …,
   "phan_doan": "thap" | "mot_so_lo_ngai" | "cao", "ly_do": …}
`kiem(meta)` trả danh sách vấn đề (rỗng = đạt). Máy KHÔNG tự phán: phán xét là của người tổng quan; máy chỉ đòi đủ
hai vế bằng chứng, một mức phán xét hợp lệ và lý do. Áp dụng cho chuỗi `sr_ma` có gộp định lượng cặp đôi — tổng quan
phạm vi (không gộp), tổng quan ô (đơn vị là tổng quan) và gộp mạng lưới (ROB-MEN riêng) không áp dụng.

Ranh giới: chỉ đọc; không sửa gate_params, không ký. Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

from typing import Any, List, Mapping, Optional

import bien_the_thiet_ke as BTTK
import placeholder_contract as PC

VERSION = "ROB-ME 2023"
PMID = "37984978"
DOI = "10.1136/bmj-2023-076754"

PHAN_DOAN = {"thap": "nguy cơ thấp", "mot_so_lo_ngai": "một số lo ngại", "cao": "nguy cơ cao"}
TRUONG = {
    "tong_hop": "tên phép gộp (kết cục, so sánh)",
    "ket_qua_biet_vang": "kết quả ĐÃ BIẾT là vắng (đo mà không báo cáo — đối chiếu đề cương, đăng ký)",
    "ket_qua_chua_biet_vang": "kết quả CHƯA BIẾT có vắng (nghiên cứu không công bố — độ phủ tìm kiếm, hiệu ứng "
                              "nghiên cứu nhỏ)",
    "ly_do": "lý do của mức phán xét",
}
#: Biến thể chuỗi sr_ma KHÔNG dùng ROB-ME: không gộp (phạm vi), đơn vị là tổng quan (ô), gộp mạng lưới (ROB-MEN).
BIEN_THE_KHONG_AP_DUNG = frozenset({"scoping_review", "umbrella_review", "network_meta_analysis"})


def ap_dung(meta: Optional[Mapping[str, Any]], design_code: str) -> bool:
    """True khi chuỗi `sr_ma` có phân tích gộp cặp đôi."""
    if str(design_code or "").strip().lower() != "sr_ma":
        return False
    if BTTK.ma_bien_the(meta) in BIEN_THE_KHONG_AP_DUNG:
        return False
    return not BTTK.khong_gop_dinh_luong(meta)


def khai_bao(meta: Optional[Mapping[str, Any]]) -> Any:
    params = (meta or {}).get("gate_params") if isinstance(meta, Mapping) else None
    g6 = params.get("G6") if isinstance(params, Mapping) else None
    return g6.get("rob_me") if isinstance(g6, Mapping) else None


def kiem(meta: Optional[Mapping[str, Any]]) -> List[str]:
    """Vấn đề của khai báo ROB-ME (rỗng = đạt)."""
    ds = khai_bao(meta)
    if not isinstance(ds, list) or not ds:
        return [f"chưa khai gate_params.G6.rob_me — mỗi phép gộp một phán xét {VERSION}"]
    loi: List[str] = []
    for i, muc in enumerate(ds, 1):
        if not isinstance(muc, Mapping):
            loi.append(f"rob_me[{i}]: phải là đối tượng")
            continue
        for khoa, nhan in TRUONG.items():
            if not PC.co_noi_dung_that(muc.get(khoa)) or PC.co_o_trong(str(muc.get(khoa) or "")):
                loi.append(f"rob_me[{i}].{khoa}: thiếu {nhan}")
        if muc.get("phan_doan") not in PHAN_DOAN:
            loi.append(f"rob_me[{i}].phan_doan: phải là một trong {', '.join(PHAN_DOAN)}")
    return loi


def dong_ban_thao(meta: Optional[Mapping[str, Any]]) -> List[str]:
    """Câu báo cáo cho bản thảo (PRISMA 2020 mục 21) — chép đúng phán xét người tổng quan đã khai, không thêm lời."""
    ds = khai_bao(meta)
    if not isinstance(ds, list) or kiem(meta):
        return []
    return [f"Nguy cơ sai lệch do thiếu bằng chứng ({VERSION}) — {m['tong_hop']}: {PHAN_DOAN[m['phan_doan']]}; "
            f"{m['ly_do']}" for m in ds]
