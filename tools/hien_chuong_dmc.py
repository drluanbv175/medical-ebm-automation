#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""HỘI ĐỒNG GIÁM SÁT DỮ LIỆU (DMC/DSMB) theo DAMOCLES 2005 — dùng chung cho G2 và G5 (15/12/2026).

VÌ SAO CÓ
=========
Sổ phạm vi (`config/pham_vi_loai_nghien_cuu.json`) đo chuẩn vòng đời DAMOCLES (DAMOCLES Study Group, Lancet
2005;365:711-22, PMID 15721478, DOI 10.1016/S0140-6736(05)17965-3) là «CHUA_CO»: G2-AUTO-07 chỉ đòi mục 4 kế hoạch an
toàn có CHỮ — «DSMB gồm 3 người» qua được mà không ai biết hội đồng độc lập không, họp khi nào, ai chuẩn bị báo cáo
không làm mù, khuyến nghị gửi ai; còn tới khoá dữ liệu (G5) cũng không ai hỏi hội đồng đã khuyến nghị gì.

LÀM GÌ
======
- `khai_lap_dmc(van_ban_muc_4)`: mục 4 của kế hoạch an toàn phải nói RÕ có hay không lập hội đồng (True/False);
  không nói rõ ⇒ None (cổng coi là thiếu — SPIRIT đòi nêu thành phần hoặc lý do không cần).
- G2: có lập ⇒ tệp hiến chương `G2_DMC_CHARTER_<mã>.md` đủ bảy mục DAMOCLES có nội dung thật (`kiem_hien_chuong`).
- G5: có lập ⇒ sổ khuyến nghị `G5_DMC_RECOMMENDATIONS_<mã>.md` đủ ba mục trước khi khoá dữ liệu (`kiem_so_khuyen_nghi`).
Tiêu đề mục do hệ viết theo các khía cạnh DAMOCLES nêu (không chép nguyên văn khuôn mẫu). Máy chỉ dựng khung
(`khung_hien_chuong`, `khung_so_khuyen_nghi`) — nội dung là quyết định của chủ nhiệm, nhà tài trợ và chính hội đồng.

Ranh giới: chỉ đọc tệp; không ký, không sửa gate_params. Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import re
import unicodedata
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import placeholder_contract as PC

VERSION = "DAMOCLES 2005"
PMID = "15721478"
DOI = "10.1016/S0140-6736(05)17965-3"

#: Bảy mục hiến chương (G2) — khía cạnh hành vi, thủ tục, tổ chức mà DAMOCLES nêu cho hội đồng giám sát dữ liệu.
MUC_HIEN_CHUONG: Tuple[Tuple[str, str], ...] = (
    ("1", "1. Mục tiêu và phạm vi giám sát của hội đồng"),
    ("2", "2. Thành viên, chuyên môn, tính độc lập và xung đột lợi ích"),
    ("3", "3. Quan hệ và đường báo cáo với ban điều hành, nhà tài trợ và Hội đồng Đạo đức"),
    ("4", "4. Lịch họp (phiên đầu trước khi tuyển, tần suất) và tổ chức phiên mở, phiên kín"),
    ("5", "5. Dữ liệu được xem, người chuẩn bị báo cáo và quyền xem dữ liệu chưa làm mù"),
    ("6", "6. Hướng dẫn dừng và cách hội đồng đi tới khuyến nghị"),
    ("7", "7. Biên bản, bảo mật và công bố vai trò hội đồng sau thử nghiệm"),
)
#: Ba mục sổ khuyến nghị (G5) — điều hội đồng đã thực sự làm, trước khi khoá dữ liệu.
MUC_SO_KHUYEN_NGHI: Tuple[Tuple[str, str], ...] = (
    ("1", "1. Các phiên họp đã diễn ra (ngày, phiên mở hay kín, dữ liệu đã xem)"),
    ("2", "2. Khuyến nghị sau mỗi phiên (tiếp tục, sửa đổi, tạm dừng hay dừng) và căn cứ"),
    ("3", "3. Phản hồi của ban điều hành với từng khuyến nghị"),
)

_KHONG_LAP_RE = re.compile(
    r"\b(?:không|chưa)\s+(?:cần\s+)?(?:thành\s+)?lập\b|\bkhông\s+có\s+(?:DSMB|DMC|hội\s+đồng\s+giám\s+sát)|"
    r"\bno\s+(?:DMC|DSMB|data\s+monitoring\s+committee)\b|\b(?:DMC|DSMB)\s+(?:is\s+)?not\s+(?:required|established)\b",
    re.IGNORECASE)
_CO_LAP_RE = re.compile(
    r"\b(?:thành\s+)?lập\s+(?:một\s+)?(?:DSMB|DMC|hội\s+đồng\s+giám\s+sát)|\b(?:DSMB|DMC)\b[^.\n]{0,40}\bgồm\b|"
    r"hội\s+đồng\s+giám\s+sát\s+dữ\s+liệu[^.\n]{0,60}\bgồm\b|\b(?:DMC|DSMB)\s+will\s+be\s+(?:established|convened)\b",
    re.IGNORECASE)


def ten_hien_chuong(study: str) -> str:
    return f"G2_DMC_CHARTER_{study}.md"


def ten_so_khuyen_nghi(study: str) -> str:
    return f"G5_DMC_RECOMMENDATIONS_{study}.md"


def ten_ke_hoach_an_toan(study: str) -> str:
    """Trùng `g2_quality_gate.ten_ke_hoach_an_toan` — test `test_chuan_vong_doi_damocles` giữ hai tên khớp nhau."""
    return f"G2_SAFETY_PLAN_{study}.md"


def tach_muc(text: str) -> Dict[str, str]:
    """{số mục: nội dung} theo tiêu đề «## N.» (tiêu đề cấp 1–2 khác kết thúc mục) — cùng luật G2-AUTO-07."""
    phan: Dict[str, str] = {}
    hien: Optional[str] = None
    for dong in unicodedata.normalize("NFC", text or "").splitlines():
        m = re.match(r"^##\s+(\d)\.", dong)
        if m:
            hien = m.group(1)
            phan.setdefault(hien, "")
        elif re.match(r"^#{1,2}\s", dong):
            hien = None
        elif hien is not None:
            phan[hien] += dong + "\n"
    return phan


def khai_lap_dmc(van_ban: str) -> Optional[bool]:
    """True có lập · False không lập · None chưa nói rõ (cụm quyết định xuất hiện TRƯỚC thắng — «Lập DMC …; không lập
    ban điều hành riêng» là có lập)."""
    t = unicodedata.normalize("NFC", van_ban or "")
    if not t.strip() or PC.co_o_trong(t):
        return None
    khong = _KHONG_LAP_RE.search(t)
    co = _CO_LAP_RE.search(t)
    if khong and (not co or khong.start() <= co.start()):
        return False
    if co:
        return True
    return None


def lap_dmc_theo_ke_hoach(out_dir: Path, study: str) -> Optional[bool]:
    """Đọc mục 4 của kế hoạch an toàn G2 ⇒ khai_lap_dmc; tệp vắng/không đọc được ⇒ None."""
    try:
        text = (Path(out_dir) / ten_ke_hoach_an_toan(study)).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return None
    return khai_lap_dmc(tach_muc(text).get("4", ""))


def _kiem_tep(path: Path, muc: Tuple[Tuple[str, str], ...]) -> List[str]:
    try:
        phan = tach_muc(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError):
        return [f"thiếu {path.name} ({VERSION})"]
    van_de: List[str] = []
    for so, tieu_de in muc:
        if so not in phan:
            van_de.append(f"thiếu mục «{tieu_de}»")
        elif not phan[so].strip() or PC.co_o_trong(phan[so]) or not PC.co_noi_dung_that(phan[so].strip()):
            van_de.append(f"mục {so} còn trống/ô [CẦN]")
    return van_de


def kiem_hien_chuong(out_dir: Path, study: str) -> List[str]:
    """Vấn đề của hiến chương G2 (rỗng = đủ bảy mục có nội dung thật)."""
    return _kiem_tep(Path(out_dir) / ten_hien_chuong(study), MUC_HIEN_CHUONG)


def kiem_so_khuyen_nghi(out_dir: Path, study: str) -> List[str]:
    """Vấn đề của sổ khuyến nghị G5 (rỗng = đủ ba mục có nội dung thật)."""
    return _kiem_tep(Path(out_dir) / ten_so_khuyen_nghi(study), MUC_SO_KHUYEN_NGHI)


def _khung(tieu_de: str, study: str, muc: Tuple[Tuple[str, str], ...], ghi_chu: str) -> str:
    dong = [f"# {tieu_de} — {study}", "", f"> Khung do máy dựng theo {VERSION} (PMID {PMID}). {ghi_chu}", ""]
    for _so, td in muc:
        dong += [f"## {td}", "", "[CẦN — chủ nhiệm điền]", ""]
    dong.append("> Cần bác sĩ kiểm chứng.")
    return "\n".join(dong) + "\n"


def khung_hien_chuong(study: str) -> str:
    return _khung("HIẾN CHƯƠNG HỘI ĐỒNG GIÁM SÁT DỮ LIỆU", study, MUC_HIEN_CHUONG,
                  "Nội dung do chủ nhiệm, nhà tài trợ và hội đồng thống nhất — máy KHÔNG điền.")


def khung_so_khuyen_nghi(study: str) -> str:
    return _khung("SỔ KHUYẾN NGHỊ CỦA HỘI ĐỒNG GIÁM SÁT DỮ LIỆU", study, MUC_SO_KHUYEN_NGHI,
                  "Ghi theo biên bản thật của hội đồng trước khi khoá dữ liệu — máy KHÔNG điền.")
