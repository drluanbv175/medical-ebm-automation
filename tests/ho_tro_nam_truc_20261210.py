# -*- coding: utf-8 -*-
"""Đồ gá dùng chung cho test có nguồn `ba_truc` GIẢ của chuẩn khoá (10/12/2026).

Từ khi chuẩn khoá có trục thứ năm `nam_truc` (kiểm cuối năm trục), kết quả trình ký HỢP LỆ phải mang màu từng nguyên
tắc của cổng (`nguyen_tac`, như `nguyen_tac_cong.trinh_ky` trả) và trạng thái từng tiêu chí bộ chấm (`_tieu_chi`, như
`chuan_khoa._ba_truc_that` gắn). Đồ gá cũ chỉ có `trang_thai`/`ly_do_chan` là kết quả thiếu dữ kiện — trục năm báo ⚪
đúng luật. Hàm ở đây dựng kết quả đủ dữ kiện từ bộ nguyên tắc ĐÃ DUYỆT và tệp bổ sung năm trục THẬT (không bịa mã).
Không phải tệp test (không bắt đầu bằng test_). Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Any, Dict, Iterable

_TOOLS = str(Path(__file__).resolve().parents[1] / "tools")
if _TOOLS not in sys.path:
    sys.path.insert(0, _TOOLS)

import chuan_khoa as CK  # noqa: E402
import nguyen_tac_cong as NTC  # noqa: E402


def tk_dat(gate: str, cho_nguoi: Iterable[str] = (), **thay: Any) -> Dict[str, Any]:
    """Kết quả trình ký của `gate` với MỌI nguyên tắc 🟢 và mọi tiêu chí bổ sung năm trục PASS.

    `cho_nguoi` = mã tiêu chí HUMAN đang chờ người: nguyên tắc chứa nó thành 🟡 «chờ người xác nhận», tiêu chí đó
    REVIEW.
    `thay` ghi đè khoá cấp trên (trang_thai, ly_do_chan, _ket_trach, viec_cua_nguoi…)."""
    cho = set(cho_nguoi)
    nt = []
    for n in NTC.cua_cong(gate):
        tc = list(n.get("tieu_chi") or [])
        doi = [m for m in tc if m in cho]
        nt.append({"ma": n["ma"], "ten": n["ten"], "mau": NTC.VANG if doi else NTC.XANH,
                   "ly_do": ("chờ người xác nhận: " + ", ".join(doi)) if doi else f"{len(tc)}/{len(tc)} tiêu chí đạt",
                   "tieu_chi": tc})
    st = {b["tieu_chi"]: "PASS" for ds in ((CK.doc_nam_truc().get("bo_sung") or {}).get(gate) or {}).values()
          for b in ds}
    st.update({m: "REVIEW" for m in cho})
    kq: Dict[str, Any] = {"trang_thai": "DA_XAC_NHAN", "ly_do_chan": [], "_ket_trach": "DAT_TIEU_CHI",
                          "nguyen_tac": nt, "_tieu_chi": st}
    kq.update(thay)
    return kq
