#!/usr/bin/env python3
"""Chuyển Markdown -> Word (.docx) theo chuẩn trình bày LUẬN VĂN/ĐỀ CƯƠNG Việt Nam.

Dùng chung cho mọi cổng pipeline và cho G10 (assembler). Đặc điểm:
- Font Times New Roman, cỡ 13pt thân bài, cách dòng 1.5, căn đều (justify).
- Tiêu đề '# ' (H1) tự sang trang mới, căn giữa (dùng cho Chương/Phần lớn).
- Bảng Markdown (dạng `| ... |`) -> BẢNG WORD thật (không phải text).
- Công thức `$$...$$` -> dòng căn giữa, dọn ký hiệu LaTeX cơ bản.
- Tô ĐẬM + nghiêng mọi nhãn trạng thái skill ([CẦN...], [ĐÃ...], [DỰ THẢO]...)
  để bác sĩ thấy ngay chỗ cần điền; từ 03/10/2026 tô cả ô chưa điền theo
  `placeholder_contract` (họ NHAN/MAU_CHUNG/THU_CONG — [TO BE COMPLETED], [đơn vị],
  «thuốc/can thiệp X»…). KHÔNG tô «___»/«……» (bảng trống dự kiến, dòng ký hợp lệ).
- Trang bìa TUỲ CHỌN (title_page dict) — không cứng hoá cho một đề tài nào.

Yêu cầu: python-docx (`pip install python-docx`). Nếu thiếu, convert() ném
ImportError để caller tự xử lý (vd bỏ qua bước .docx như các cổng khác).

API chính:
    convert_markdown_file(md_path, out_path, title_page=None) -> Path
    markdown_to_docx(md_text, out_path, title_page=None) -> Path
"""

from __future__ import annotations

import io
import os
import re

# Windows: stdout mặc định cp1252 giết print() tiếng Việt — ép UTF-8 (chốt BH55/R4)
import sys as _sys_r4
import unicodedata
import zipfile
from pathlib import Path
from typing import Dict, List, Optional, Sequence

import placeholder_contract as PC
import so_mu

for _s_r4 in (_sys_r4.stdout, _sys_r4.stderr):
    try:
        _s_r4.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

FONT = "Times New Roman"
BODY_PT = 13
TABLE_PT = 11
TABLE_HEADER_FILL = "D9EAF7"
CONTENT_WIDTH_TWIPS = 9072  # A4 21 cm - lề trái 3 cm - lề phải 2 cm.

# ── Hồ sơ định dạng theo tạp chí đích — vá 2026-07-15 (Ngày 5 lộ trình 7 ngày) ──
# Trước đây --target-journal (run_g7_auto.py) chỉ chèn TÊN tạp chí dạng chữ vào
# nội dung, không đổi font/lề/cách dòng thật — mọi bản thảo ra cùng 1 định dạng
# "chuẩn luận văn VN" bất kể nộp đâu. _DEFAULT_PROFILE giữ NGUYÊN hành vi cũ (mọi
# caller không truyền journal_profile — gen_research_docx.py, G10 — không đổi gì).
#
# QUAN TRỌNG — đây là hồ sơ VÍ DỤ, không phải cam kết đã xác minh 100% với từng
# tạp chí: 2 con số của BMJ Open (12pt, cách dòng đôi) xác minh qua trang hướng
# dẫn tác giả 2026-07-15 ("standard formatting: 12-point font, double-spaced");
# phần còn lại (lề, khổ trang, font họ) theo quy ước học thuật chung, CHƯA xác
# minh riêng cho từng tạp chí. Hồ sơ VN tổng hợp quy ước phổ biến (A4/Times New
# Roman/≥12pt/cách dòng 1.5/lề Normal), KHÔNG gắn với 1 trang hướng dẫn cụ thể
# đã xác minh. BẮT BUỘC bác sĩ đối chiếu lại hướng dẫn tác giả HIỆN HÀNH của
# tạp chí đích trước khi nộp — xem source_note từng hồ sơ.
_DEFAULT_PROFILE: Dict = {
    "key": "default_vn_thesis",
    "label": "Mặc định (chuẩn luận văn/đề cương VN)",
    "font": FONT, "body_pt": BODY_PT, "body_line_spacing": 1.5,
    "page_width_cm": 21.0, "page_height_cm": 29.7,
    "left_margin_cm": 3.0, "right_margin_cm": 2.0,
    "top_margin_cm": 2.5, "bottom_margin_cm": 2.5,
    "source_note": "Định dạng gốc của công cụ này (gáy trái rộng cho đóng bìa luận văn/đề cương) — "
                   "không đổi khi không truyền journal_profile.",
}

# 21/11/2026 — khuôn trình bày ĐỀ CƯƠNG theo «Hướng dẫn viết đăng ký và báo cáo đề tài KH&CN cấp bệnh viện» (bác sĩ
# gửi; BVQY175 áp dụng — mục V): Times New Roman 14, giãn dòng 1,5, lề trái 3,5 cm / phải 2 / trên 3 / dưới 3 cm;
# các phần trước «Đặt vấn đề» đánh số trang La Mã, từ «Đặt vấn đề» số Ả rập, đặt giữa dòng cuối trang; mỗi chương sang
# trang mới; danh mục chữ viết tắt và danh mục bảng trình bày theo bảng không viền.
# Bật bằng `markdown_to_docx(…, khuon_bvqy175=True)`.
HO_SO_KHUON_BVQY175: Dict = {
    "key": "khuon_bvqy175", "cot_theo_noi_dung": True, "label": "Khuôn đề cương đề tài cấp bệnh viện (BVQY175)",
    "font": FONT, "body_pt": 14, "body_line_spacing": 1.5,
    "page_width_cm": 21.0, "page_height_cm": 29.7,
    "left_margin_cm": 3.5, "right_margin_cm": 2.0, "top_margin_cm": 3.0, "bottom_margin_cm": 3.0,
    "source_note": "Hướng dẫn viết đăng ký và báo cáo đề tài KH&CN cấp bệnh viện, mục V «Hình thức trình bày».",
}

# 25/12/2026 — khuôn thư gửi tạp chí: một trang A4. Khuôn mặc định (cỡ 13, giãn dòng 1,5) làm thư dài sang trang hai.
# Thư không theo thể lệ định dạng bài của tạp chí nên không có trường nào phải xác minh.
HO_SO_THU: Dict = {
    "key": "thu_gui_tap_chi", "label": "Thư gửi tạp chí (một trang A4)",
    "font": FONT, "body_pt": 12, "body_line_spacing": 1.05,
    "page_width_cm": 21.0, "page_height_cm": 29.7,
    "left_margin_cm": 2.5, "right_margin_cm": 2.0, "top_margin_cm": 2.0, "bottom_margin_cm": 2.0,
    "verified_fields": frozenset({"font", "body_pt", "body_line_spacing", "page_width_cm", "page_height_cm",
                                  "left_margin_cm", "right_margin_cm", "top_margin_cm", "bottom_margin_cm"}),
    "source_note": "Quy ước thư công việc; tạp chí không quy định định dạng thư.",
}

JOURNAL_PROFILES: Dict[str, Dict] = {
    "tap_chi_y_hoc_viet_nam": {
        "key": "tap_chi_y_hoc_viet_nam",
        "label": "Tạp chí Y học Việt Nam",
        "match": ("tạp chí y học việt nam", "tap chi y hoc viet nam", "vietnam medical journal",
                  "vmj"),
        "font": "Times New Roman", "body_pt": 12, "body_line_spacing": 1.5,
        "page_width_cm": 21.0, "page_height_cm": 29.7,
        "left_margin_cm": 2.54, "right_margin_cm": 2.54,
        "top_margin_cm": 2.54, "bottom_margin_cm": 2.54,
        # Không trường nào của hồ sơ này được xác minh thật với 1 trang hướng dẫn
        # tác giả cụ thể (xem source_note) -> verified_fields RỖNG cố ý, để
        # _needs_verification_warning() luôn chèn cảnh báo khi hồ sơ này được áp.
        "verified_fields": frozenset(),
        "source_note": "Hồ sơ VÍ DỤ tổng hợp quy ước phổ biến của tạp chí y khoa Việt Nam (A4, "
                       "Times New Roman, cỡ chữ ≥12, cách dòng 1.5, lề 'Normal' ~2.54cm) — CHƯA "
                       "xác minh riêng với 1 trang hướng dẫn tác giả cụ thể. BẮT BUỘC bác sĩ đối "
                       "chiếu lại hướng dẫn tác giả hiện hành trước khi nộp.",
    },
    # THÊM 19/11/2026 — bác sĩ giao «Tạp chí Y Dược thực hành 175 hãy đọc hướng dẫn và hoàn thiện để đăng bài»
    # (tạp chí đích của đề tài btm-dtd2-ngoai-tru-BVQY175). Cả 9 trường định dạng đọc TRỰC TIẾP trên trang «Thể lệ
    # viết bài» của tạp chí ngày 19/11/2026 ⇒ verified_fields đủ 9, không chèn cảnh báo «cần xác minh». Bảng kiểm OJS
    # mặc định của trang gửi bài ghi «cỡ 12, cách dòng đơn» — đó là chữ mẫu của phần mềm OJS; thể lệ riêng của tạp
    # chí ghi cỡ 13, giãn dòng 1,3 ⇒ theo thể lệ riêng. Giới hạn nội dung (≤ 5.000 từ, ≤ 20 TLTK, ≤ 5 bảng, ≤ 5 hình,
    # tóm tắt ≤ 250 từ 4 phần) KHÔNG nằm trong hồ sơ định dạng này — xem bảng kiểm của đề tài.
    "tap_chi_y_duoc_thuc_hanh_175": {
        "key": "tap_chi_y_duoc_thuc_hanh_175",
        "label": "Tạp chí Y Dược Thực hành 175",
        "match": ("tạp chí y dược thực hành 175", "tap chi y duoc thuc hanh 175", "y dược thực hành 175",
                  "journal of practical medicine and pharmacy 175", "ydth175"),
        "font": "Times New Roman", "body_pt": 13, "body_line_spacing": 1.3,
        "page_width_cm": 21.0, "page_height_cm": 29.7,
        "left_margin_cm": 3.0, "right_margin_cm": 2.0,
        "top_margin_cm": 2.0, "bottom_margin_cm": 2.0,
        "verified_fields": frozenset({"font", "body_pt", "body_line_spacing", "page_width_cm", "page_height_cm",
                                      "left_margin_cm", "right_margin_cm", "top_margin_cm", "bottom_margin_cm"}),
        "source_note": "Thể lệ viết bài, Tạp chí Y Dược Thực hành 175 (ISSN 2354-1024): "
                       "https://jpmp175.vn/yduocthuchanh175/guideline-for-contributors — đọc 19/11/2026: A4, Times "
                       "New Roman cỡ 13, dòng cách dòng 1,3, lề trái 3 cm, phải 2 cm, trên 2 cm, dưới 2 cm, đánh số "
                       "trang tự động. Đối chiếu lại trang trước mỗi lần nộp (thể lệ có thể đổi).",
        # 19/11/2026: thể lệ giới hạn «không quá 10 trang bao gồm cả tài liệu tham khảo». Bảng chia cột đều làm cột
        # đầu xuống dòng liên tục (bản thảo BTM đo bằng Word: 13 trang). Bảng gọn = cột rộng theo nội dung, căn trái,
        # lề ô và khoảng cách đoạn trong ô nhỏ. Không đổi cỡ chữ/giãn dòng thân bài mà thể lệ quy định.
        "table_compact": True,
        # 20/11/2026: thể lệ không quy định khoảng cách đoạn; bộ dựng mặc định 8 pt sau đoạn + MỘT dòng trống sau mỗi
        # bảng làm bản thảo BTM vượt 10 trang dù đã đủ gọn chữ. Đoạn gọn = 6 pt sau đoạn (mức tối thiểu thông dụng của
        # văn bản hành chính Việt Nam, NĐ 30/2020), đề mục cách gọn hơn, sau bảng 6 pt thay dòng trống. Cỡ chữ, giãn
        # dòng, lề giữ đúng thể lệ.
        "body_compact": True,
    },
    "bmj_open": {
        "key": "bmj_open",
        "label": "BMJ Open",
        "match": ("bmj open",),
        "font": "Times New Roman", "body_pt": 12, "body_line_spacing": 2.0,
        "page_width_cm": 21.0, "page_height_cm": 29.7,
        "left_margin_cm": 2.54, "right_margin_cm": 2.54,
        "top_margin_cm": 2.54, "bottom_margin_cm": 2.54,
        # CHỈ 2 trường này xác minh THẬT qua tìm kiếm hướng dẫn tác giả BMJ Open
        # 2026-07-15 (xem source_note) — font/lề/khổ trang vẫn là quy ước chung,
        # CHƯA xác minh riêng, nên KHÔNG liệt vào verified_fields.
        "verified_fields": frozenset({"body_pt", "body_line_spacing"}),
        "source_note": "Cỡ chữ 12pt + cách dòng đôi XÁC MINH qua hướng dẫn tác giả BMJ Open "
                       "2026-07-15 ('standard formatting: 12-point font, double-spaced', "
                       "bmjopen.bmj.com/pages/authors — tham chiếu qua tìm kiếm do trang chặn "
                       "fetch trực tiếp). Font họ/lề/khổ trang CHƯA xác minh riêng (BMJ Open chấp "
                       "nhận .doc/.docx/.rtf/.pdf, không nêu font họ bắt buộc) — dùng quy ước học "
                       "thuật chung (Times New Roman, lề 1 inch). Tham khảo: KHÔNG ép kiểu trích "
                       "dẫn nộp ban đầu (BMJ Open nhận bất kỳ style nào, tự định dạng lại nếu được "
                       "chấp nhận) — vẫn dùng Vancouver mặc định của hệ này.",
    },
}

# Các trường định dạng được xét khi quyết định có cần cảnh báo "CẦN XÁC MINH" hay
# không (vá 2026-07-15, đợt 2 — chèn cảnh báo NGAY TRONG NỘI DUNG .docx). Nếu bất
# kỳ trường nào trong danh sách này KHÔNG có mặt trong "verified_fields" của hồ sơ
# đang áp, tài liệu xuất ra phải mang cảnh báo — thà cảnh báo thừa còn hơn im lặng
# để bác sĩ nộp bản thảo theo số liệu chưa kiểm chứng.
_JOURNAL_FORMAT_FIELDS = (
    "font", "body_pt", "body_line_spacing",
    "page_width_cm", "page_height_cm",
    "left_margin_cm", "right_margin_cm", "top_margin_cm", "bottom_margin_cm",
)

# 29/12/2026 — phụ lục của đề cương in riêng ở Quyển 2: khuôn mặc định, cột chia theo lượng chữ như trong đề cương
# (trước đó cột số câu rộng bằng cột nội dung). Không phải hồ sơ tạp chí nên không có trường nào phải xác minh.
HO_SO_PHU_LUC_DE_CUONG: Dict = {
    **_DEFAULT_PROFILE, "key": "phu_luc_de_cuong", "label": "Phụ lục của đề cương in riêng",
    "cot_theo_noi_dung": True, "verified_fields": frozenset(_JOURNAL_FORMAT_FIELDS),
}


def _needs_verification_warning(profile: Optional[Dict]) -> bool:
    """True nếu hồ sơ tạp chí đang áp có ÍT NHẤT 1 trường định dạng chưa được
    đánh dấu xác minh thật (verified_fields) -> markdown_to_docx() phải chèn
    đoạn cảnh báo đỏ/đậm ở đầu nội dung .docx. profile=None (không áp hồ sơ
    tạp chí nào, tức dùng _DEFAULT_PROFILE) -> False, không cảnh báo.
    Thiếu key "verified_fields" -> coi như RỖNG (fail-safe: cảnh báo thừa còn
    hơn bỏ sót)."""
    if not profile:
        return False
    verified = profile.get("verified_fields", frozenset())
    return any(f not in verified for f in _JOURNAL_FORMAT_FIELDS)


def _normalize_match_text(s: str) -> str:
    """Bỏ dấu tiếng Việt + hạ chữ thường để khớp tên tạp chí không phân biệt có/
    không gõ dấu (vd "Tạp chí Y học Việt Nam" khớp "tap chi y hoc viet nam"); gõ
    thừa khoảng trắng cũng khớp (25/12/2026: thừa một dấu cách là mất cả thể lệ)."""
    s = unicodedata.normalize("NFD", s.lower())
    return " ".join("".join(c for c in s if unicodedata.category(c) != "Mn").split())


def resolve_journal_profile(target_journal: Optional[str]) -> Optional[Dict]:
    """Khớp tên tạp chí đích (--target-journal) với hồ sơ định dạng đã biết —
    khớp CHÍNH XÁC sau khi chuẩn hoá dấu/hoa-thường (không khớp mờ/gần đúng),
    CỐ Ý để tên tạp chí gõ sai chính tả rơi về _DEFAULT_PROFILE thay vì âm thầm
    áp nhầm định dạng của một tạp chí khác. Không khớp được → None."""
    if not target_journal or not target_journal.strip():
        return None
    needle = _normalize_match_text(target_journal)
    for profile in JOURNAL_PROFILES.values():
        if any(_normalize_match_text(m) == needle for m in profile["match"]):
            return profile
    return None


_active_profile: Dict = dict(_DEFAULT_PROFILE)


def _set_active_profile(profile: Optional[Dict]) -> None:
    global _active_profile
    _active_profile = dict(profile) if profile else dict(_DEFAULT_PROFILE)

# Regex tách inline: `mã` / **đậm** / *nghiêng* / [nhãn ...]
# 06/12/2026: thêm `mã` ĐỨNG ĐẦU (mã có thể chứa «*», «[») — trước đây dấu «`» in nguyên vào Word (đo 06/12: 420
# đoạn của Word artifact hai đề tài thật còn «`»). Mã in phông `FONT_MA` (khớp `chuan_trinh_bay.FONT_MA_NGUON`) để bộ
# làm sạch chữ (`_la_run_ma`) để nguyên tên tệp/khoá/lệnh — TRỪ mũi tên: luật chung «→» thành «đến» (bác sĩ 17/10/2026)
# áp cả trong mã (`chuan_trinh_bay.doi_mui_ten`, 07/12/2026).
_INLINE_RE = re.compile(r"(`[^`\n]+`|\*\*\*.+?\*\*\*|\*\*.+?\*\*|(?<!\w)\*[^*].*?\*(?!\w)|\[[^\]]+\])")
FONT_MA = "Consolas"
# Nhãn cần tô nổi bật (đầu chuỗi trong ngoặc vuông).
_HIGHLIGHT_PREFIXES = ("CẦN", "ĐÃ", "DỰ THẢO", "CHƯA", "KHOÁ", "KHÓA")
# Vá 2026-07-15: "[CẦN KẾT QUẢ THẬT...]" tô đỏ đậm hơn — mức khẩn cấp cao nhất
# (ô chờ SỐ LIỆU THẬT, tuyệt đối không được điền giả), khác các nhãn [CẦN...]
# khác (cam nhạt hơn) — giữ đúng phân biệt màu mà export_docx_g7() (run_g7_auto.py)
# từng tự làm riêng trước khi hợp nhất vào bộ render dùng chung này.
_URGENT_FLAG_SUBSTRING = "KẾT QUẢ THẬT"
_FLAG_COLOR_URGENT = (0xCC, 0x33, 0x00)   # đỏ cam đậm
_FLAG_COLOR_NORMAL = (0xCC, 0x77, 0x00)   # cam
# 03/10/2026 — hợp đồng ô trống chung `placeholder_contract`: ngoài các tiền tố cũ, tô cả ô CHƯA ĐIỀN theo ba họ
# «có chữ» NHAN / MAU_CHUNG / THU_CONG — «[TO BE COMPLETED]», «[đơn vị]», «[XÁC NHẬN THỦ CÔNG NGOÀI HỆ THỐNG]»,
# «[BÁC SĨ RÀ…]», «[CHỜ BÁC SĨ]», «[CAN …]» bỏ dấu, và ô KHÔNG nằm trong ngoặc vuông: «thuốc/can thiệp X»,
# «<CẦN …>», «CHƯA XÁC NHẬN», «XOÁ mục này». Trước đó bộ Word nộp IRB in các ô này như văn đã điền (sự cố ICF C1a).
# KHÔNG tô họ TRONG («___», «……») ở bất kỳ đâu, kể cả trong bảng — bảng trống dự kiến của SAP và dòng ký/ngày là ô
# HỢP LỆ, tô cam sẽ thành nhiễu.
_HO_TO_SANG = (PC.NHAN, PC.MAU_CHUNG, PC.THU_CONG)
_MAU_TO_SANG = tuple(bt for _ho in _HO_TO_SANG for bt in PC.mau(_ho))


def _looks_like_flag(bracket_text: str) -> bool:
    """[CẦN...], [ĐÃ CUNG CẤP], [DỰ THẢO], [CẦN KIỂM CHỨNG...] -> True; thêm (03/10/2026) mọi ngoặc vuông còn ô
    chưa điền theo `_HO_TO_SANG` ([TO BE COMPLETED], [đơn vị], [XÁC NHẬN THỦ CÔNG NGOÀI HỆ THỐNG]…)."""
    inner = bracket_text.strip("[]").strip().upper()
    if any(inner.startswith(p) for p in _HIGHLIGHT_PREFIXES):
        return True
    return PC.co_o_trong(bracket_text, ho=_HO_TO_SANG)


def _residue_spans(text: str) -> List[tuple]:
    """Các khoảng [đầu, cuối) của ô chưa điền (ba họ `_HO_TO_SANG`) trong một đoạn chữ THƯỜNG — ngoặc vuông đóng kín
    đã được `_INLINE_RE` tách riêng, nên ở đây còn «thuốc/can thiệp X», «<CẦN …>», «CHƯA XÁC NHẬN», «XOÁ mục này»,
    «[tài trợ»/«[CẦN…» bị khuôn ngắt dòng. Khoảng chồng/kề nhau được gộp."""
    spans = sorted((m.start(), m.end()) for bt in _MAU_TO_SANG for m in bt.finditer(text) if m.end() > m.start())
    gop: List[list] = []
    for dau, cuoi in spans:
        if gop and dau <= gop[-1][1]:
            gop[-1][1] = max(gop[-1][1], cuoi)
        else:
            gop.append([dau, cuoi])
    return [(dau, cuoi) for dau, cuoi in gop]


def _flag_color(bracket_text: str):
    """Màu RGB (tuple 3 số) cho 1 nhãn [CẦN...]/[ĐÃ...]/... — đỏ đậm hơn nếu là
    "[CẦN KẾT QUẢ THẬT...]" (ô chờ số liệu thật), cam nhạt hơn cho nhãn khác."""
    inner = bracket_text.strip("[]").strip().upper()
    return _FLAG_COLOR_URGENT if _URGENT_FLAG_SUBSTRING in inner else _FLAG_COLOR_NORMAL


# --- Chỉ số trên/dưới: Times New Roman KHÔNG có glyph cho phần lớn khối
# "Superscript and Subscript" (U+2070–U+209F). Ký tự ₀₁₂₋⁴ trong nguồn Markdown
# vì thế rơi vào font thay thế của Word, hiển thị lệch cỡ hoặc thành ô vuông.
# Bẫy dễ bỏ sót: ² và ³ (U+00B2/00B3, khối Latin-1) LẠI có glyph, nên cùng một
# tài liệu hiển thị không đồng nhất. Cách xử lý: tách thành run riêng mang thuộc
# tính vertAlign của Word, in bằng chữ số ASCII (luôn có glyph) — vừa hết lỗi
# thiếu glyph, vừa cho kiểu chữ nhất quán do chính Word canh.
_SUPERSCRIPT_MAP = {
    "⁰": "0", "¹": "1", "²": "2", "³": "3", "⁴": "4", "⁵": "5",
    "⁶": "6", "⁷": "7", "⁸": "8", "⁹": "9",
    "⁺": "+", "⁻": "−", "⁼": "=", "⁽": "(", "⁾": ")", "ⁿ": "n", "ⁱ": "i",
}
_SUBSCRIPT_MAP = {
    "₀": "0", "₁": "1", "₂": "2", "₃": "3", "₄": "4", "₅": "5",
    "₆": "6", "₇": "7", "₈": "8", "₉": "9",
    "₊": "+", "₋": "−", "₌": "=", "₍": "(", "₎": ")",
    "ₐ": "a", "ₑ": "e", "ₒ": "o", "ₓ": "x", "ᵢ": "i", "ⱼ": "j",
    "ₕ": "h", "ₖ": "k", "ₗ": "l", "ₘ": "m", "ₙ": "n", "ₚ": "p", "ₛ": "s", "ₜ": "t",
}
# Ký tự không thuộc chỉ số nhưng Times New Roman vẫn thiếu glyph -> thay bằng
# ký tự tương đương thị giác CÓ glyph (đã đối chiếu trực tiếp bảng cmap của font).
_GLYPH_SUBSTITUTE = {
    "☐": "□",    # U+2610 BALLOT BOX        -> U+25A1 ô vuông rỗng
    "☑": "■",    # U+2611 đã tick           -> U+25A0 ô vuông đặc
    "☒": "■",    # U+2612 đã gạch chéo      -> ô vuông đặc
    "∎": "■",    # U+220E END OF PROOF      -> ô vuông đặc
    "✓": "■",    # U+2713 dấu tick (15/11/2026: cột «bắt buộc» của từ điển dữ liệu DMP G5) -> ô vuông đặc
    # 06/12/2026: «✅ ✔ ⚠» KHÔNG thay ở đây nữa — nguồn chuẩn `chuan_trinh_bay._THAY_KY_HIEU` (bộ làm sạch chạy sau)
    # đổi thành «[Đạt]»/«[Lưu ý]» cho MỌI kênh (Markdown, Obsidian, EndNote); thay sớm ở đây thành «■»/«‼» làm Word
    # lệch kênh khác và mất nghĩa (đo 06/12 trên Word artifact hai đề tài thật).
    "ℹ": "►",    # U+2139 nguồn thông tin   -> U+25BA mũi trỏ (06/10/2026: biểu ngữ «GÓI CAPSTONE G10» của đề cương)
    # «①» … «⑳» ⇒ «(1)» … «(20)»: Times New Roman không có số khoanh tròn
    **{chr(0x2460 + i): f"({i + 1})" for i in range(20)},
    "\ufe0f": "",  # VARIATION SELECTOR-16 — bộ chọn hiển thị emoji, vô nghĩa khi
                    # không có font emoji; để lại sẽ thành ô vuông trống.
}

#: 06/12/2026 — ký hiệu trước đây thay ở `_GLYPH_SUBSTITUTE` thành «■»/«‼»: nay đổi theo NGUỒN CHUẨN
#: (`chuan_trinh_bay._THAY_KY_HIEU` ⇒ «[Lưu ý]», «[Đạt]» — cùng chữ với mọi kênh), vẫn đổi ngay trong `_font_safe` nên
#: không sinh ghi chú «thiếu glyph» (dài trước ngắn: «⚠️» trước «⚠»).
_THEO_NGUON_CHUAN = ("⚠️", "⚠", "✅", "✔")

# Phát hiện ký tự không hiển thị được: ưu tiên đối chiếu BẢNG GLYPH THẬT của
# font đích (chính xác tuyệt đối, cần fontTools). Nếu không có fontTools thì lùi
# về danh sách khối Unicode hay thiếu glyph ở font có chân — kém chính xác hơn
# nhưng vẫn bắt được phần lớn. Đoán theo khối KHÔNG đủ: U+23F1 (đồng hồ bấm giờ)
# nằm ở khối "Miscellaneous Technical" mà một danh sách khối viết tay dễ bỏ sót.
_RISKY_BLOCKS = (
    (0x2070, 0x209F),   # Superscripts and Subscripts
    (0x2300, 0x23FF),   # Miscellaneous Technical
    (0x2600, 0x26FF),   # Miscellaneous Symbols
    (0x2700, 0x27BF),   # Dingbats
    (0x2B00, 0x2BFF),   # Miscellaneous Symbols and Arrows
    (0x1F300, 0x1FAFF), # Emoji
    (0xFE00, 0xFE0F),   # Variation Selectors
)
_MAC_FONT_DIR = "/System/Library/Fonts/Supplemental"
_glyph_canh_bao: Dict[str, int] = {}
# Ký tự font thiếu glyph nhưng bộ làm sạch đã đổi/gỡ TRƯỚC khi lưu — báo dạng GHI CHÚ,
# không phải cảnh báo lỗi (xem _font_safe).
_glyph_da_lam_sach: Dict[str, int] = {}
_cmap_cache: Dict[str, Optional[frozenset]] = {}


def _font_cmap(font_name: str) -> Optional[frozenset]:
    """Tập codepoint có glyph ở CẢ 4 kiểu (thường/đậm/nghiêng/đậm nghiêng) của
    font. None nếu không đọc được font (thiếu fontTools, hoặc máy khác macOS) —
    khi đó bên gọi lùi về heuristic khối Unicode."""
    if font_name in _cmap_cache:
        return _cmap_cache[font_name]
    ket_qua: Optional[frozenset] = None
    try:
        from fontTools.ttLib import TTFont  # phụ thuộc TUỲ CHỌN
        giao: Optional[set] = None
        for hau_to in ("", " Bold", " Italic", " Bold Italic"):
            duong_dan = f"{_MAC_FONT_DIR}/{font_name}{hau_to}.ttf"
            if not Path(duong_dan).exists():
                giao = None
                break
            f = TTFont(duong_dan, fontNumber=0)
            s: set = set()
            for tb in f["cmap"].tables:
                s |= set(tb.cmap.keys())
            giao = s if giao is None else (giao & s)
        if giao:
            ket_qua = frozenset(giao)
    except Exception:
        ket_qua = None
    _cmap_cache[font_name] = ket_qua
    return ket_qua


def _ghi_nhan_ky_tu_rui_ro(text: str, bo_dem: Optional[Dict[str, int]] = None) -> None:
    """Gom ký tự có nguy cơ không hiển thị được, để cảnh báo một lần khi xuất xong."""
    dem = _glyph_canh_bao if bo_dem is None else bo_dem
    cmap = _font_cmap(_active_profile["font"])
    for c in text:
        if c in "\n\r\t":
            continue
        # Ký tự chỉ số Unicode sẽ được _add_text đổi thành run vertAlign in bằng
        # chữ số ASCII, nên KHÔNG cảnh báo dù font thiếu glyph cho dạng dựng sẵn.
        if c in _SUPERSCRIPT_MAP or c in _SUBSCRIPT_MAP:
            continue
        o = ord(c)
        thieu = (o not in cmap) if cmap is not None else \
                any(lo <= o <= hi for lo, hi in _RISKY_BLOCKS)
        if thieu:
            dem[c] = dem.get(c, 0) + 1
# Chỉ số NHIỀU KÝ TỰ không có dạng Unicode (vd Z₁₋α/₂: α và "/" không tồn tại ở
# khối chỉ số dưới) -> viết `Z_{1−α/2}` trong nguồn Markdown. Cú pháp `_{...}` và
# `^{...}` theo quy ước LaTeX, ai đọc công thức thống kê cũng hiểu, và tránh được
# cảnh nửa chỉ số nửa cỡ thường mà ký tự Unicode rời gây ra.
_VERTALIGN_RE = re.compile(
    r"(_\{[^{}]+\}|\^\{[^{}]+\}|"
    "[" + "".join(_SUPERSCRIPT_MAP) + "]+|[" + "".join(_SUBSCRIPT_MAP) + "]+)"
)


def _font_safe(text: str) -> str:
    """Thay ký tự không có glyph trong font đích bằng ký tự tương đương, rồi ghi
    nhận ký tự rủi ro CÒN LẠI để cảnh báo khi xuất xong.

    06/09/2026 — TÁCH HAI LOẠI thay vì gộp một. Bộ làm sạch
    `chuan_trinh_bay.lam_sach_tai_lieu` chạy SAU CÙNG (ngay trước doc.save) và đổi
    🚧/🔴/⛔… thành chữ, gỡ hẳn emoji trang trí. Đo trên C1a: mỗi lần lắp đề cương đều
    in «còn '🚧' (U+1F6A7) x1» trong khi .docx cuối chỉ có «[Đang dừng]» — cảnh báo mô
    tả bản THÔ, không mô tả file người đọc mở, tức báo động giả ở MỌI lần xuất (BH08).
    Nhưng im hẳn về nhóm đó cũng sai: chốt 03/08 sinh ra để người soạn biết nguồn
    Markdown có ký tự font không có. Nên nay hai bộ đếm:
      - `_glyph_canh_bao`   : còn trong file cuối, font thiếu glyph -> CẢNH BÁO (như cũ).
      - `_glyph_da_lam_sach`: bộ làm sạch đã đổi/gỡ trước khi lưu -> GHI CHÚ, không phải lỗi.
    Phạm vi: bộ làm sạch quét thân bài + bảng, không quét header/footer."""
    import chuan_trinh_bay as _CTB
    for k in _THEO_NGUON_CHUAN:
        text = text.replace(k, _CTB._THAY_KY_HIEU[k])
    for xau, thay in _GLYPH_SUBSTITUTE.items():
        text = text.replace(xau, thay)
    con_lai: Dict[str, int] = {}
    _ghi_nhan_ky_tu_rui_ro(_CTB.lam_sach_van_ban(text), con_lai)
    tho: Dict[str, int] = {}
    _ghi_nhan_ky_tu_rui_ro(text, tho)
    for c, n in con_lai.items():
        _glyph_canh_bao[c] = _glyph_canh_bao.get(c, 0) + n
    for c, n in tho.items():
        if c not in con_lai:            # đã bị bộ làm sạch đổi/gỡ
            _glyph_da_lam_sach[c] = _glyph_da_lam_sach.get(c, 0) + n
    return text


def _set_vert_align(run, kieu: str) -> None:
    """Đặt w:vertAlign = superscript | subscript cho 1 run."""
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn

    rpr = run._element.get_or_add_rPr()
    el = OxmlElement("w:vertAlign")
    el.set(qn("w:val"), kieu)
    rpr.append(el)


def _add_text(paragraph, text, size=None, bold=False, italic=False, color=None):
    """Thêm text vào paragraph, tự tách ký tự chỉ số trên/dưới thành run
    vertAlign riêng. Thay cho cặp `_set_run_font(paragraph.add_run(text), ...)`
    ở mọi nơi in văn bản người đọc nhìn thấy."""
    text = so_mu.chuan_ky_hieu(_font_safe(text))      # «kg/m2», «10^9/L» viết dính cũng ra chỉ số trên thật
    for phan in _VERTALIGN_RE.split(text):
        if not phan:
            continue
        if phan.startswith("_{") and phan.endswith("}"):
            run = paragraph.add_run(phan[2:-1])
            _set_run_font(run, size, bold=bold, italic=italic, color=color)
            _set_vert_align(run, "subscript")
        elif phan.startswith("^{") and phan.endswith("}"):
            run = paragraph.add_run(phan[2:-1])
            _set_run_font(run, size, bold=bold, italic=italic, color=color)
            _set_vert_align(run, "superscript")
        elif phan[0] in _SUPERSCRIPT_MAP:
            run = paragraph.add_run("".join(_SUPERSCRIPT_MAP[c] for c in phan))
            _set_run_font(run, size, bold=bold, italic=italic, color=color)
            _set_vert_align(run, "superscript")
        elif phan[0] in _SUBSCRIPT_MAP:
            run = paragraph.add_run("".join(_SUBSCRIPT_MAP[c] for c in phan))
            _set_run_font(run, size, bold=bold, italic=italic, color=color)
            _set_vert_align(run, "subscript")
        else:
            _set_run_font(paragraph.add_run(phan), size, bold=bold, italic=italic,
                          color=color)


def _set_run_font(run, size=None, bold=False, italic=False, color=None):
    """Ép font (kể cả eastAsia) cho 1 run — đọc từ _active_profile (vá 2026-07-15,
    xem resolve_journal_profile). size=None -> cỡ thân bài của hồ sơ đang áp.
    color: tuple (R,G,B) tuỳ chọn (vd _FLAG_COLOR_URGENT)."""
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Pt, RGBColor

    font_name = _active_profile["font"]
    if size is None:
        size = _active_profile["body_pt"]
    run.font.name = font_name
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.italic = italic
    if color is not None:
        run.font.color.rgb = RGBColor(*color)
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    for attr in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
        rfonts.set(qn(attr), font_name)


def _set_fixed_table_layout(table):
    """Cố định layout bảng để mở bằng Word/LibreOffice không bị co giãn khó đọc."""
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn

    table.autofit = False
    tbl_pr = table._tbl.tblPr
    layout = tbl_pr.find(qn("w:tblLayout"))
    if layout is None:
        layout = OxmlElement("w:tblLayout")
        tbl_pr.append(layout)
    layout.set(qn("w:type"), "fixed")


def _set_cell_width(cell, width_twips: int):
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn

    tc_pr = cell._tc.get_or_add_tcPr()
    tc_w = tc_pr.find(qn("w:tcW"))
    if tc_w is None:
        tc_w = OxmlElement("w:tcW")
        tc_pr.append(tc_w)
    tc_w.set(qn("w:w"), str(width_twips))
    tc_w.set(qn("w:type"), "dxa")


def _set_cell_margins(cell, margin=108):
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn

    tc_pr = cell._tc.get_or_add_tcPr()
    tc_mar = tc_pr.find(qn("w:tcMar"))
    if tc_mar is None:
        tc_mar = OxmlElement("w:tcMar")
        _chen_dung_cho(tc_pr, tc_mar, _SAU_TCMAR)
    for side in ("top", "left", "bottom", "right"):
        node = tc_mar.find(qn(f"w:{side}"))
        if node is None:
            node = OxmlElement(f"w:{side}")
            tc_mar.append(node)
        node.set(qn("w:w"), str(margin))
        node.set(qn("w:type"), "dxa")


def _set_cell_shading(cell, fill=TABLE_HEADER_FILL):
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn

    tc_pr = cell._tc.get_or_add_tcPr()
    shd = tc_pr.find(qn("w:shd"))
    if shd is None:
        shd = OxmlElement("w:shd")
        _chen_dung_cho(tc_pr, shd, ("noWrap", "tcMar") + _SAU_TCMAR)
    if shd.get(qn("w:val")) is None:
        shd.set(qn("w:val"), "clear")  # w:val bắt buộc theo lược đồ; «clear» = nền đặc màu fill, không hoa văn
    shd.set(qn("w:fill"), fill)


def _repeat_header_row(row):
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn

    tr_pr = row._tr.get_or_add_trPr()
    tbl_header = tr_pr.find(qn("w:tblHeader"))
    if tbl_header is None:
        tbl_header = OxmlElement("w:tblHeader")
        tr_pr.append(tbl_header)
    tbl_header.set(qn("w:val"), "true")


def _add_page_number(paragraph):
    """Thêm số trang dạng field PAGE để Word tự cập nhật khi mở tài liệu."""
    from docx.enum.text import WD_ALIGN_PARAGRAPH as A
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn

    _spacing(paragraph, before=0, after=0, line=1.0, align=A.CENTER)
    _set_run_font(paragraph.add_run("Trang "), size=10)
    run = paragraph.add_run()
    _set_run_font(run, size=10)
    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = "PAGE"
    separate = OxmlElement("w:fldChar")
    separate.set(qn("w:fldCharType"), "separate")
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    run._r.append(begin)
    run._r.append(instr)
    run._r.append(separate)
    run._r.append(end)


def _add_toc(doc, levels: str = "1-3", tieu_de: bool = True, ngat_trang: bool = True) -> None:
    """Chèn trang MỤC LỤC bằng trường TOC của Word (THÊM 06/09/2026).

    Vì sao: hồ sơ trình hội đồng (đề cương, luận văn) luôn có Mục lục ở trang sơ bộ;
    trước đó bản .docx xuất ra không có. python-docx không tự tính được số trang, nên
    chèn TRƯỜNG `TOC \\o "1-3" \\h \\z \\u` + bật `w:updateFields` để Word hỏi cập nhật
    trường ngay khi mở (hoặc người dùng bấm F9). Nội dung giữ chỗ nói rõ điều đó —
    không giả vờ mục lục đã dựng sẵn.
    """
    from docx.enum.text import WD_ALIGN_PARAGRAPH as A
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn

    if tieu_de:
        heading = doc.add_paragraph()
        _spacing(heading, before=0, after=12, line=1.3, align=A.CENTER)
        _add_text(heading, "MỤC LỤC", 14, bold=True)

    p = doc.add_paragraph()
    _spacing(p, before=0, after=8, line=1.5)
    run = p.add_run()
    _set_run_font(run, size=BODY_PT)
    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    begin.set(qn("w:dirty"), "true")          # đánh dấu trường cần tính lại
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = f'TOC \\o "{levels}" \\h \\z \\u'
    separate = OxmlElement("w:fldChar")
    separate.set(qn("w:fldCharType"), "separate")
    placeholder = OxmlElement("w:t")
    placeholder.set(qn("xml:space"), "preserve")
    placeholder.text = ("[Mục lục tự động — khi mở bằng Word, chọn Cập nhật trường "
                        "(hoặc bấm F9 tại đây) để dựng danh sách mục và số trang.]")
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    for el in (begin, instr, separate, placeholder, end):
        run._r.append(el)

    # Bật updateFields để Word đề nghị cập nhật mọi trường khi mở tài liệu.
    settings = doc.settings.element
    if settings.find(qn("w:updateFields")) is None:
        upd = OxmlElement("w:updateFields")
        upd.set(qn("w:val"), "true")
        _chen_dung_cho(settings, upd, _SAU_UPDATEFIELDS)
    if ngat_trang:
        _page_break(doc)


def _add_inline_runs(paragraph, text, size=None, bold=False, italic=False):
    """Thêm run vào paragraph, xử lý **đậm**/*nghiêng*/[nhãn] (nhãn -> đậm+nghiêng).
    size=None -> _set_run_font tự lấy cỡ thân bài của hồ sơ đang áp (vá 2026-07-15)."""
    for part in _INLINE_RE.split(text):
        if not part:
            continue
        if part.startswith("`") and part.endswith("`") and len(part) > 2:
            _add_ma(paragraph, part[1:-1], size, bold=bold)
        elif part.startswith("***") and part.endswith("***") and len(part) > 6:  # đậm + nghiêng (mục tiêu nghiên cứu)
            _add_chu_co_ma(paragraph, part[3:-3], size, bold=True, italic=True)
        elif part.startswith("**") and part.endswith("**") and len(part) > 4:
            _add_chu_co_ma(paragraph, part[2:-2], size, bold=True, italic=italic)
        elif part.startswith("[") and part.endswith("]") and _looks_like_flag(part):
            _add_chu_co_ma(paragraph, part, size, bold=True, italic=True,
                           color=_flag_color(part))
        elif part.startswith("*") and part.endswith("*") and len(part) > 2:
            _add_chu_co_ma(paragraph, part[1:-1], size, bold=bold, italic=True)
        else:
            # `mã` đã tách ở trên; dấu «`» còn lại là dấu LẺ (nguồn quên đóng) — ký hiệu Markdown, không in ra Word.
            _add_plain_text(paragraph, part.replace("`", ""), size, bold=bold, italic=italic)


_MA_NOI_DONG_RE = re.compile(r"(`[^`\n]+`)")


def _add_chu_co_ma(paragraph, text, size=None, bold=False, italic=False, color=None):
    """In một cụm đã định dạng (đậm/nghiêng/nhãn) mà bên trong có thể có `mã` (vd «**Đã ghi trong `study_meta.json`**»,
    «[CẦN … `polr` …]»): phần mã ⇒ run phông mã cùng độ đậm; phần chữ ⇒ cùng định dạng của cụm; dấu «`» lẻ bỏ."""
    for phan in _MA_NOI_DONG_RE.split(text):
        if len(phan) > 2 and phan.startswith("`") and phan.endswith("`"):
            _add_ma(paragraph, phan[1:-1], size, bold=bold)
        elif phan.replace("`", ""):
            _add_text(paragraph, phan.replace("`", ""), size, bold=bold, italic=italic, color=color)


def _add_ma(paragraph, text, size=None, bold=False):
    """Run MÃ (tên tệp, khoá, lệnh) in phông `FONT_MA`, không nghiêng, không dấu «`» (06/12/2026). Chữ trong mã giữ
    nguyên văn (bộ làm sạch bỏ qua run mã); riêng ký tự chỉ số dựng sẵn («nₕ», «x²») tách thành run chỉ số thật như
    `_add_text` — phông mã không chắc có glyph cho các khối đó."""
    from docx.oxml.ns import qn

    for phan in _CHI_SO_DUNG_SAN_RE.split(text):
        if not phan:
            continue
        kieu = None
        if phan[0] in _SUBSCRIPT_MAP:
            phan, kieu = "".join(_SUBSCRIPT_MAP[c] for c in phan), "subscript"
        elif phan[0] in _SUPERSCRIPT_MAP:
            phan, kieu = "".join(_SUPERSCRIPT_MAP[c] for c in phan), "superscript"
        run = paragraph.add_run(phan)
        _set_run_font(run, size, bold=bold, italic=False)
        run.font.name = FONT_MA
        rfonts = run._element.get_or_add_rPr().find(qn("w:rFonts"))
        for attr in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
            rfonts.set(qn(attr), FONT_MA)
        if kieu:
            _set_vert_align(run, kieu)


_CHI_SO_DUNG_SAN_RE = re.compile("([" + re.escape("".join(_SUBSCRIPT_MAP)) + "]+|["
                                 + re.escape("".join(_SUPERSCRIPT_MAP)) + "]+)")


_DE_MUC_SAU_RE = re.compile(r"^(#{4,5})\s+(.*)$")


def _thut_treo(paragraph, trai: int = 567, treo: int = 567) -> None:
    """Thụt treo cho mục danh sách đánh số tay (twip; 567 ≈ 1 cm): số đứng lề, dòng sau thẳng chữ."""
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn

    ppr = paragraph._element.get_or_add_pPr()
    ind = ppr.find(qn("w:ind"))
    if ind is None:
        ind = OxmlElement("w:ind")
        _chen_dung_cho(ppr, ind, _SAU_IND)
    ind.set(qn("w:left"), str(trai))
    ind.set(qn("w:hanging"), str(treo))


def _dat_cap_de_muc(paragraph, cap: int) -> None:
    """Gắn CẤP đề mục (`w:outlineLvl`, 0 = cấp 1) cho đoạn đề mục — giữ nguyên định dạng trực tiếp đang có.

    06/12/2026 — nguyên nhân gốc: đề mục chỉ mang định dạng trực tiếp (đậm, cỡ 16/14) nên trường Mục lục
    `TOC \\o "1-3" \\h \\z \\u` của khuôn BVQY175 KHÔNG thấy mục nào (cập nhật ra «không có mục nhập»), ngăn Điều
    hướng của Word trống. Đo 06/12: DE_CUONG_NOP_HOI_DONG_* của hai đề tài thật có trường TOC nhưng 0 đoạn mang cấp.
    29/12/2026: đề mục luôn đi cùng đoạn, bảng hoặc hình ngay sau nó (trước đó có đề mục nằm lẻ ở cuối trang)."""
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn

    paragraph.paragraph_format.keep_with_next = True
    ppr = paragraph._element.get_or_add_pPr()
    el = ppr.find(qn("w:outlineLvl"))
    if el is None:
        el = OxmlElement("w:outlineLvl")
        _chen_dung_cho(ppr, el, ("divId", "cnfStyle", "rPr", "sectPr", "pPrChange"))
    el.set(qn("w:val"), str(cap))


#: Dòng chỉ gồm ký tự vẽ khung (U+2500–U+257F) / gạch / bằng — đường viền của khung chữ trong khối định dạng sẵn.
_DONG_VIEN_RE = re.compile(r"[─-╿\-=_*+\s]{3,}")
_CANH_VIEN = "│┃║╎╏┆┇┊┋|"
#: Đường kẻ ngang Markdown ngoài dạng đúng «---» (mà khuôn BVQY175 dùng làm ngắt trang): «----…», «***», «___», «- - -».
_KE_NGANG_RE = re.compile(r"(?:-\s*){3,}|(?:\*\s*){3,}|(?:_\s*){3,}")
#: Ô đánh dấu của danh sách việc «[ ]» / «[x]» ⇒ «□» / «■» (khớp `_GLYPH_SUBSTITUTE` của ☐/☑).
_O_VIEC_RE = re.compile(r"^(\s*(?:>\s*)?(?:[-*+]\s+|\d+[.)]\s+)?)\[([ xX])\](?=\s)")
#: Đầu dòng mở một KHỐI Markdown — dòng như vậy không bao giờ là phần nối của đoạn trước.
_DAU_KHOI_RE = re.compile(r"^(?:#{1,6}\s|>|\||\$\$|```|[-*+]\s|\d+[.)]\s|!\[|---|\*\*(?:Bảng|Hình|Biểu đồ|Sơ đồ)\s)")


def _la_noi_tiep(s: str) -> bool:
    """Dòng mở đầu bằng CHỮ THƯỜNG ⇒ phần nối của câu bị ngắt dòng cứng ở dòng trước (Markdown gộp, Word phải gộp)."""
    return bool(s) and s[0].isalpha() and s[0].islower()


def chuan_bi_dong(lines: List[str]) -> List[str]:
    """Tiền xử lý dòng Markdown TRƯỚC khi dựng Word (06/12/2026, đo trên Word artifact của hai đề tài thật):

    * nối dòng bị NGẮT CỨNG giữa câu (dòng sau mở bằng chữ thường) vào dòng trước cùng loại — đoạn thường với đoạn
      thường, dòng ghi chú «> » với dòng ghi chú — để Word ra MỘT đoạn liền, không vỡ thành mẩu dòng căn đều; mã
      `…` vắt qua hai dòng cũng liền lại (trước đây sót «`» lẻ);
    * ô danh sách việc «[ ]»/«[x]» ⇒ «□»/«■»;
    * trong khối rào ```…``` KHÔNG nối dòng (định dạng sẵn theo dòng)."""
    ra: List[str] = []
    rao = False
    for d in lines:
        s = d.strip()
        if s.startswith("```"):
            rao = not rao
            ra.append(d)
            continue
        d = _O_VIEC_RE.sub(lambda m: m.group(1) + ("■" if m.group(2) in "xX" else "□"), d)
        s = d.strip()
        truoc = ra[-1].strip() if ra else ""
        if not rao and truoc:
            if (s.startswith("> ") and truoc.startswith("> ") and _la_noi_tiep(s[2:].lstrip())):
                ra[-1] = ra[-1].rstrip() + " " + s[2:].strip()
                continue
            if (s and _la_noi_tiep(s) and not _DAU_KHOI_RE.match(s)
                    and not truoc.startswith(("#", ">", "|", "$$", "![", "```")) and not _KE_NGANG_RE.fullmatch(truoc)):
                ra[-1] = ra[-1].rstrip() + " " + s
                continue
        ra.append(d)
    return ra


def _bo_vien_canh(s: str) -> str:
    """Bỏ cạnh khung «│ … │» của một dòng trong khung chữ, giữ chữ bên trong."""
    s = s.strip()
    if s[:1] in _CANH_VIEN:
        s = s[1:]
    if s[-1:] in _CANH_VIEN:
        s = s[:-1]
    return s.strip()


def _add_plain_text(paragraph, text, size=None, bold=False, italic=False):
    """In một đoạn chữ thường; ô chưa điền KHÔNG nằm trong ngoặc vuông (xem `_residue_spans`) được tô đậm+nghiêng+cam
    như nhãn [CẦN…], phần còn lại in y như trước (03/10/2026)."""
    vt = 0
    for dau, cuoi in _residue_spans(text):
        if dau > vt:
            _add_text(paragraph, text[vt:dau], size, bold=bold, italic=italic)
        _add_text(paragraph, text[dau:cuoi], size, bold=True, italic=True, color=_FLAG_COLOR_NORMAL)
        vt = cuoi
    if vt < len(text):
        _add_text(paragraph, text[vt:], size, bold=bold, italic=italic)


def _doan_gon() -> bool:
    """Hồ sơ đang áp bật «đoạn gọn» (khoảng cách đoạn nhỏ hơn) — chỉ hồ sơ tạp chí khai `body_compact`."""
    return bool((_active_profile or {}).get("body_compact"))


def _spacing(paragraph, before=0, after=8, line=1.5, align=None):
    from docx.enum.text import WD_LINE_SPACING
    pf = paragraph.paragraph_format
    pf.space_before = _pt(before)
    pf.space_after = _pt(after)
    pf.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
    pf.line_spacing = line
    if align is not None:
        paragraph.alignment = align


def _pt(v):
    from docx.shared import Pt
    return Pt(v)


# Thứ tự phần tử con theo lược đồ OOXML (ECMA-376): phần tử chèn thêm phải đứng TRƯỚC các phần tử liệt kê — nối vào
# cuối thì sai lược đồ (bộ xác thực docx báo «element is not expected», Word có thể đòi sửa tệp).
_SAU_PGNUMTYPE = ("cols", "formProt", "vAlign", "noEndnote", "titlePg", "textDirection", "bidi", "rtlGutter", "docGrid",
                  "printerSettings", "sectPrChange")
_SAU_TBLBORDERS = ("shd", "tblLayout", "tblCellMar", "tblLook", "tblCaption", "tblDescription", "tblPrChange")
_SAU_TCMAR = ("textDirection", "tcFitText", "vAlign", "hideMark", "headers", "cellIns", "cellDel", "cellMerge",
              "tcPrChange")
_SAU_IND = ("contextualSpacing", "mirrorIndents", "suppressOverlap", "jc", "textDirection", "textAlignment",
            "textboxTightWrap", "outlineLvl", "divId", "cnfStyle", "rPr", "sectPr", "pPrChange")
_SAU_UPDATEFIELDS = ("hdrShapeDefaults", "footnotePr", "endnotePr", "compat", "docVars", "rsids", "mathPr",
                     "attachedSchema", "themeFontLang", "clrSchemeMapping", "doNotIncludeSubdocsInStats",
                     "doNotAutoCompressPictures", "forceUpgrade", "captions", "readModeInkLockDown", "smartTagType",
                     "schemaLibrary", "shapeDefaults", "doNotEmbedSmartTags", "decimalSymbol", "listSeparator")


def _chen_dung_cho(cha, el, sau: Sequence[str]) -> None:
    """Chèn `el` vào `cha` trước phần tử con đầu tiên có tên trong `sau` (không có thì nối cuối)."""
    from docx.oxml.ns import qn

    dich = {qn(f"w:{t}") for t in sau}
    for i, con in enumerate(list(cha)):
        if con.tag in dich:
            cha.insert(i, el)
            return
    cha.append(el)


def _so_trang(paragraph) -> None:
    """Số trang (trường PAGE) căn giữa, không chữ «Trang» — khuôn BVQY175."""
    from docx.enum.text import WD_ALIGN_PARAGRAPH as A
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn

    _spacing(paragraph, before=0, after=0, line=1.0, align=A.CENTER)
    run = paragraph.add_run()
    _set_run_font(run, size=12)
    for kieu, chu in (("begin", None), (None, "PAGE"), ("separate", None), ("end", None)):
        if kieu:
            el = OxmlElement("w:fldChar")
            el.set(qn("w:fldCharType"), kieu)
        else:
            el = OxmlElement("w:instrText")
            el.set(qn("xml:space"), "preserve")
            el.text = chu
        run._r.append(el)


def _phan_moi(doc, kieu_so: str) -> None:
    """Mở phần (section) mới sang trang mới, đánh số trang lại từ 1 theo `kieu_so` («lowerRoman»/«decimal»)."""
    from docx.enum.section import WD_SECTION
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn

    sec = doc.add_section(WD_SECTION.NEW_PAGE)
    sec.footer.is_linked_to_previous = False
    for q in sec.footer.paragraphs:
        for r in list(q.runs):
            r._r.getparent().remove(r._r)
    _so_trang(sec.footer.paragraphs[0])
    sect = sec._sectPr
    for cu in sect.findall(qn("w:pgNumType")):
        sect.remove(cu)
    pg = OxmlElement("w:pgNumType")
    pg.set(qn("w:fmt"), kieu_so)
    pg.set(qn("w:start"), "1")
    _chen_dung_cho(sect, pg, _SAU_PGNUMTYPE)


def _bo_vien(table) -> None:
    """Bảng không viền, không tô nền hàng đầu — danh mục chữ viết tắt/bảng biểu của khuôn BVQY175."""
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn

    tbl_pr = table._tbl.tblPr
    for cu in tbl_pr.findall(qn("w:tblBorders")):
        tbl_pr.remove(cu)
    vien = OxmlElement("w:tblBorders")
    for canh in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{canh}")
        el.set(qn("w:val"), "nil")
        vien.append(el)
    _chen_dung_cho(tbl_pr, vien, _SAU_TBLBORDERS)
    for row in table.rows:
        for cell in row.cells:
            tc_pr = cell._tc.get_or_add_tcPr()
            for cu in tc_pr.findall(qn("w:shd")):
                tc_pr.remove(cu)


def _page_break(doc):
    from docx.enum.text import WD_BREAK
    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)


def _strip_md(text: str) -> str:
    """Bỏ ký hiệu **...** và `mã` để dùng cho tiêu đề (giữ chữ; đề mục một phông — 06/12/2026 thêm «`»)."""
    return re.sub(r"`([^`\n]+)`", r"\1", re.sub(r"\*\*(.+?)\*\*", r"\1", text))


def _clean_formula(text: str) -> str:
    """Dọn cú pháp LaTeX của khối `$$...$$` thành văn bản đọc được, rồi giao
    cho `_add_text()` (gọi ngay sau ở nơi dùng). GIỮ NGUYÊN `_{...}`/`^{...}`
    — đó là cú pháp chỉ số NHIỀU KÝ TỰ mà `_VERTALIGN_RE`/`_add_text()` cần
    (xem docstring ngay trên `_VERTALIGN_RE`, vd `Z_{1-α/2}`). Bản trước xóa
    braces của `_{...}` NGAY TẠI ĐÂY (và của cả `^{...}` qua .replace cuối vô
    điều kiện) nên tới `_add_text()` không còn dấu hiệu nào để dựng run
    `vertAlign` thật — chỉ số nhiều ký tự trong công thức hiển thị PHẲNG như
    chữ thường (vd "Z_1-alpha/2" thay vì Z với "1-α/2" hạ chỉ số thật)."""
    text = text.strip()
    if text.startswith("$$") and text.endswith("$$"):
        text = text[2:-2]
    subs = [
        (r"\\frac\{([^{}]+)\}\{([^{}]+)\}", r"(\1) / (\2)"),
        (r"\\times", "×"), (r"\\cdot", "·"), (r"\\alpha", "α"),
        (r"\\approx", "≈"), (r"\\%", "%"),
    ]
    for pat, rep in subs:
        text = re.sub(pat, rep, text)
    # Chỉ dọn braces KHÔNG thuộc `_{...}`/`^{...}` (còn sót từ LaTeX chưa được
    # thay ở trên, vd `\text{...}`) — braces NGAY SAU `_`/`^` được giữ nguyên.
    text = re.sub(r"(?<![_^])\{([^{}]*)\}", r"\1", text)
    return text.strip()


def _parse_table(lines: List[str], start: int):
    """lines[start] là dòng header bảng; trả (rows, chỉ_số_kế_tiếp)."""
    header = [c.strip() for c in lines[start].strip().strip("|").split("|")]
    idx = start + 2  # bỏ dòng phân cách |---|
    rows = [header]
    while idx < len(lines) and lines[idx].strip().startswith("|"):
        rows.append([c.strip() for c in lines[idx].strip().strip("|").split("|")])
        idx += 1
    return rows, idx


def do_rong_cot_theo_noi_dung(rows, ncols: int, tong: int = CONTENT_WIDTH_TWIPS) -> List[int]:
    """Độ rộng cột (twips) tỉ lệ với độ dài chữ dài nhất mỗi cột — dùng cho bảng gọn của hồ sơ tạp chí.

    Mỗi cột có trọng số = độ dài ô dài nhất, kẹp trong [12, 45] ký tự: cột số liệu hẹp vẫn đủ chỗ cho «152/385» hay
    «39,5 (34,7–44,4)» khi điền, cột chữ dài không nuốt hết bề ngang. Tổng các cột đúng bằng `tong`.
    """
    trong_so = []
    for c in range(ncols):
        dai = max((len(_strip_md(r[c])) if c < len(r) else 0) for r in rows)
        trong_so.append(min(45, max(12, dai)))
    tong_ts = sum(trong_so)
    rong = [max(900, tong * w // tong_ts) for w in trong_so]
    rong[0] += tong - sum(rong)
    return rong


_LE_O_TWIPS = 240  # lề trái + phải của ô
COT_HEP = 2800  # cột hẹp hơn mức này (khoảng 5 cm) căn trái: căn đều sẽ giãn chữ thành khoảng trống


def _rong_chu(chu: str) -> int:
    """Bề rộng (twips) của một đoạn chữ trong ô bảng: Times New Roman đậm cỡ 13, ước theo loại ký tự (chữ hoa rộng)."""
    return sum(260 if k in "…—☐☑☒" else 195 if k.isupper() or k in "mw%≥≤±" else 90 if k in "iltjfr.,:;()[]/|'- "
               else 137 for k in chu)


def do_rong_cot_de_cuong(rows, ncols: int, tong: int = CONTENT_WIDTH_TWIPS) -> List[int]:
    """Độ rộng cột (twips) cho bảng của đề cương nộp: cột ngắn (STT, n, p) chỉ rộng vừa chữ, phần còn lại chia cho cột
    dài theo căn bậc hai lượng chữ. Không cột nào hẹp hơn từ dài nhất của nó (từ không bị bẻ giữa chừng); bảng có quá
    nhiều từ dài thì chỉ thu hẹp cột rộng nhất. Ô chờ ghi số («…») giữ chỗ cho bảy ký tự, đủ ghi «< 0,001» hay
    «312/400»; cột trống hoàn toàn giữ chỗ viết tay. Tổng = `tong`.

    22/12/2026: mọi cột từng chia đều nên cột STT rộng bằng cột nội dung, bảng dài thêm nhiều trang.
    """
    o = [[_strip_md(r[c]) if c < len(r) else "" for r in rows] for c in range(ncols)]
    o = [cot if any(cot[1:]) else cot + ["0 " * 14] for cot in o]  # cột để trống là chỗ viết tay (họ tên, chữ ký)
    tu = [[_rong_chu(w) for x in cot for w in re.split(r"\s+|(?<=[–-])", re.sub(r"[…/]*…[…/]*", "0" * 7, x))]
          for cot in o]
    san = [_LE_O_TWIPS + max(w, default=0) for w in tu]
    san = [max(_LE_O_TWIPS + _rong_chu("00"), w) for w in san]  # ô đánh dấu ☐ vẫn đủ chỗ đặt bút
    while sum(san) > tong:  # hạ dần cột rộng nhất xuống bằng cột rộng nhì
        rong = max(san)
        nhat = [c for c in range(ncols) if san[c] == rong]
        nhi = max((w for w in san if w < rong), default=0)
        moi = max(nhi, rong - -(-(sum(san) - tong) // len(nhat)))
        for c in nhat:
            san[c] = moi
    tran = [max(san[c], _LE_O_TWIPS + max(map(_rong_chu, o[c]), default=0)) for c in range(ncols)]
    can = [max(1.0, sum(map(len, cot)) ** 0.5) for cot in o]
    kq, con = list(san), set(range(ncols))
    while con and tong - sum(kq) >= len(con):
        du, tong_can = tong - sum(kq), sum(can[c] for c in con)
        for c in sorted(con):
            kq[c] = min(tran[c], kq[c] + int(du * can[c] / tong_can))
        con = {c for c in con if kq[c] < tran[c]}
    kq[max(range(ncols), key=lambda c: can[c])] += tong - sum(kq)  # phần lẻ và phần thừa vào cột nhiều chữ nhất
    return kq


def _add_table(doc, rows):
    from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
    from docx.enum.text import WD_ALIGN_PARAGRAPH as A
    from docx.oxml import OxmlElement
    from docx.shared import Twips

    ncols = max(len(r) for r in rows)
    table = doc.add_table(rows=len(rows), cols=ncols)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    _set_fixed_table_layout(table)
    try:
        table.style = "Table Grid"
    except KeyError:
        pass
    gon = bool((_active_profile or {}).get("table_compact"))
    theo_chu = not gon and bool((_active_profile or {}).get("cot_theo_noi_dung"))
    if gon:
        rong_cot = do_rong_cot_theo_noi_dung(rows, ncols)
        for c, w in enumerate(rong_cot):
            table.columns[c].width = Twips(w)
    elif theo_chu:
        rong_cot = do_rong_cot_de_cuong(rows, ncols)
        for c, w in enumerate(rong_cot):
            table.columns[c].width = Twips(w)
    else:
        rong_cot = [max(900, CONTENT_WIDTH_TWIPS // max(1, ncols))] * ncols
    if table.rows:
        _repeat_header_row(table.rows[0])
    # Lấy ô theo từng hàng: `table.cell(r, c)` duyệt lại cả bảng cho MỖI ô, bảng 1.000 ô trở lên mất hàng chục giây.
    for r, (hang, row) in enumerate(zip(table.rows, rows)):
        if theo_chu:  # một hàng không bị cắt đôi giữa hai trang
            hang._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
        for c, cell in enumerate(hang.cells):
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.TOP
            _set_cell_width(cell, rong_cot[c])
            _set_cell_margins(cell, margin=57 if gon else 108)
            if r == 0:
                _set_cell_shading(cell)
            cell.paragraphs[0].text = ""
            p = cell.paragraphs[0]
            if gon:
                _spacing(p, before=0, after=0, line=1.15, align=A.CENTER if r == 0 else A.LEFT)
            else:
                _spacing(p, before=2, after=2, line=1.15,
                         align=A.CENTER if r == 0 else A.LEFT if theo_chu and rong_cot[c] < COT_HEP else A.JUSTIFY)
                # Bảng ngắn (khối ký phiếu đồng ý) đi trọn trên một trang; hàng tiêu đề luôn đi cùng hàng dữ liệu đầu.
                p.paragraph_format.keep_with_next = (
                    theo_chu and (r == 0 or len(rows) <= 6) and r < len(rows) - 1) or None
            _add_inline_runs(p, row[c] if c < len(row) else "",
                             size=TABLE_PT, bold=(r == 0))
    return table


def _render_title_page(doc, tp: Dict):
    """Sinh trang bìa từ dict title_page. Mọi trường tuỳ chọn."""
    from docx.enum.text import WD_ALIGN_PARAGRAPH as A

    def line(text, size, bold=True, after=6, align=A.CENTER):
        p = doc.add_paragraph()
        _spacing(p, before=0, after=after, line=1.3, align=align)
        _add_text(p, text, size, bold=bold)

    for org in tp.get("org_lines", []):
        line(org, 14)
    for _ in range(tp.get("gap_before_title", 4)):
        doc.add_paragraph()
    if tp.get("doc_type"):
        line(tp["doc_type"], 22, after=20)
    if tp.get("title"):
        line(tp["title"], 18, after=30)
    for _ in range(2):
        doc.add_paragraph()
    for meta in tp.get("meta_lines", []):
        p = doc.add_paragraph()
        _spacing(p, align=A.CENTER, line=1.5)
        _add_inline_runs(p, meta, size=BODY_PT, bold=meta.strip().startswith("**"))
    for _ in range(3):
        doc.add_paragraph()
    if tp.get("place_year"):
        line(tp["place_year"], BODY_PT, bold=False)
    _page_break(doc)


def loi_can_xac_minh(profile: Optional[Dict]) -> str:
    """Lời nhắc hồ sơ tạp chí còn thông số chưa xác minh; hồ sơ đã xác minh đủ hoặc không có hồ sơ ⇒ chuỗi rỗng."""
    if not _needs_verification_warning(profile):
        return ""
    return (
        "[CẦN XÁC MINH TRƯỚC KHI NỘP] — Một số thông số định dạng của hồ sơ tạp chí "
        f"'{profile.get('label') or profile.get('key') or '?'}' là ví dụ tham khảo, CHƯA được xác minh riêng với hướng "
        "dẫn tác giả chính thức của tạp chí này. Vui lòng đối chiếu lại trước khi nộp bản thảo."
    )


def _insert_journal_verification_warning(doc, profile: Dict) -> None:
    """Chèn đoạn cảnh báo đỏ + đậm NGAY TRONG NỘI DUNG .docx (không chỉ log/
    metadata) khi hồ sơ tạp chí đang áp có trường ví dụ/chưa xác minh riêng —
    vá 2026-07-15 đợt 2. Dùng cùng màu đỏ đậm _FLAG_COLOR_URGENT đã có sẵn cho
    nhãn [CẦN KẾT QUẢ THẬT...] để nhất quán mức khẩn cấp cao nhất."""
    from docx.enum.text import WD_ALIGN_PARAGRAPH as A

    p = doc.add_paragraph()
    _spacing(p, before=0, after=14, line=1.3, align=A.JUSTIFY)
    _add_text(p, loi_can_xac_minh(profile), bold=True, italic=True, color=_FLAG_COLOR_URGENT)


def _init_document(title_page: Optional[Dict], profile: Optional[Dict] = None):
    """profile=None -> _DEFAULT_PROFILE (hành vi gốc, gáy trái rộng cho đóng bìa
    luận văn VN) — mọi caller cũ (gen_research_docx.py, G10) không đổi gì."""
    from docx import Document
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Cm

    _set_active_profile(profile)
    p = _active_profile

    doc = Document()
    # khuôn mặc định của python-docx ghi <w:zoom> thiếu thuộc tính bắt buộc w:percent (sai lược đồ OOXML)
    zoom = doc.settings.element.find(qn("w:zoom"))
    if zoom is not None and zoom.get(qn("w:percent")) is None:
        zoom.set(qn("w:percent"), "100")
    sec = doc.sections[0]
    sec.page_width = Cm(p["page_width_cm"])
    sec.page_height = Cm(p["page_height_cm"])
    sec.left_margin = Cm(p["left_margin_cm"])
    sec.right_margin = Cm(p["right_margin_cm"])
    sec.top_margin = Cm(p["top_margin_cm"])
    sec.bottom_margin = Cm(p["bottom_margin_cm"])
    _add_page_number(sec.footer.paragraphs[0])

    normal = doc.styles["Normal"]
    normal.font.name = p["font"]
    normal.font.size = _pt(p["body_pt"])
    rpr = normal.element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    for attr in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
        rfonts.set(qn(attr), p["font"])

    if title_page:
        _render_title_page(doc, title_page)
        # Chỉ tài liệu có trang bìa (đề cương/hồ sơ trình hội đồng) mới cần Mục lục;
        # bản thảo nộp tạp chí (không title_page) giữ nguyên bố cục cũ.
        _add_toc(doc)
    return doc


#: chú thích hình được có ngoặc vuông của trích dẫn («… theo phương trình CKD-EPI 2021 [14]»): lấy tới cặp «](tệp)» cuối
#: dòng. 27/12/2026: mẫu cũ dừng ở «]» đầu tiên, hình không vào Word và trang chỉ còn dòng mã
_ANH_RE = re.compile(r"^!\[(.*)\]\(([^()\s]+)\)\s*$")
_TEN_BIEU_BANG_RE = re.compile(r"^\*\*(?:Bảng|Hình|Biểu đồ|Sơ đồ)\s+\d+(?:\.\d+)*\.\s.+\*\*$")
RONG_ANH_TOI_DA_CM = 15.0


def _them_anh(doc, tep: Path, chu_thay: str) -> None:
    """Chèn ảnh căn giữa, rộng tối đa 15 cm (vừa lề trang A4 3-2 cm); ảnh vuông/nhỏ giữ ≤ 11 cm."""
    from docx.enum.text import WD_ALIGN_PARAGRAPH as A
    from docx.shared import Cm

    p = doc.add_paragraph()
    _spacing(p, before=6, after=2, line=1.0, align=A.CENTER)
    if not Path(tep).is_file():
        _add_text(p, f"[Thiếu tệp hình: {Path(tep).name} — {chu_thay}]", italic=True)
        return
    rong = RONG_ANH_TOI_DA_CM
    try:
        from PIL import Image  # noqa: PLC0415

        with Image.open(tep) as im:
            w, h = im.size
        if h and w / h < 1.25:
            rong = 11.0
    except Exception:  # noqa: BLE001 — thiếu Pillow/ảnh lạ: dùng bề rộng chuẩn
        pass
    p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(str(tep), width=Cm(rong))


def _phan_docx(nguon) -> Optional[Dict[str, bytes]]:
    try:
        with zipfile.ZipFile(nguon) as z:
            return {ten: z.read(ten) for ten in z.namelist()}
    except (OSError, zipfile.BadZipFile, EOFError, KeyError):
        return None


def luu_on_dinh(doc, out_path) -> bool:
    """Lưu .docx; nội dung y hệt tệp đang có thì giữ nguyên từng byte, chỉ cập nhật giờ tệp (kiểm Word cũ hơn .md theo
    giờ này). python-docx đóng dấu giờ nén vào từng phần nên mỗi lượt chạy tự động từng làm đổi băm của đề cương nộp dù
    không đổi một chữ (23/12/2026). Trả True khi thật sự ghi."""
    import chuan_trinh_bay as _CTB

    _CTB.lam_sach_tai_lieu(doc)
    dem = io.BytesIO()
    doc.save(dem)
    out_path = Path(out_path)
    if out_path.is_file() and _phan_docx(out_path) == _phan_docx(io.BytesIO(dem.getvalue())):
        os.utime(out_path)
        return False
    out_path.write_bytes(dem.getvalue())
    return True


def markdown_to_docx(md_text: str, out_path, title_page: Optional[Dict] = None,
                     journal_profile: Optional[Dict] = None, khuon_bvqy175: bool = False, ban_gui: bool = False):
    """Chuyển chuỗi Markdown -> .docx. Trả về Path đã lưu.

    md_text: nội dung markdown (KHÔNG gồm trang bìa — trang bìa qua title_page).
    out_path: đường dẫn .docx.
    title_page: dict tuỳ chọn (org_lines, doc_type, title, meta_lines, place_year).
    journal_profile: dict tuỳ chọn từ JOURNAL_PROFILES/resolve_journal_profile()
        (vá 2026-07-15) — None (mặc định) giữ NGUYÊN hành vi gốc (chuẩn luận văn
        VN). Đổi font/cỡ chữ thân bài/cách dòng/lề/khổ trang theo hồ sơ. Nếu hồ
        sơ này có bất kỳ trường nào CHƯA nằm trong "verified_fields" (tức còn là
        ví dụ/chưa xác minh riêng với hướng dẫn tác giả — xem
        _needs_verification_warning()), tài liệu xuất ra sẽ có thêm 1 đoạn cảnh
        báo đỏ/đậm "[CẦN XÁC MINH TRƯỚC KHI NỘP]" ngay đầu nội dung.
    ban_gui: tệp này gửi thẳng cho tạp chí (30/12/2026) — không chèn đoạn cảnh báo của hệ vào bài; nơi gọi ghi cảnh báo
        ra tệp riêng bằng `loi_can_xac_minh`.
    """
    _glyph_canh_bao.clear()
    _glyph_da_lam_sach.clear()
    from docx.enum.text import WD_ALIGN_PARAGRAPH as A
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn

    out_path = Path(out_path)
    doc = _init_document(title_page, profile=HO_SO_KHUON_BVQY175 if khuon_bvqy175 else journal_profile)
    if not khuon_bvqy175 and not ban_gui and _needs_verification_warning(journal_profile):
        _insert_journal_verification_warning(doc, journal_profile)
    if khuon_bvqy175:  # khuôn BVQY175: trang bìa không số trang (số trang bắt đầu ở phần sau bìa)
        for q in doc.sections[0].footer.paragraphs:
            for r in list(q.runs):
                r._r.getparent().remove(r._r)
    body_line = _active_profile["body_line_spacing"]
    lines = chuan_bi_dong(md_text.split("\n"))

    i = 0
    first_h1 = True
    phan = 0            # khuôn BVQY175: 0 bìa · 1 phần đầu (số La Mã) · 2 từ «Đặt vấn đề» (số Ả rập)
    cho_ngat = False    # «---» trong khuôn = ngắt trang, hoãn tới khi biết nội dung kế tiếp (tránh trang trắng)
    h1_hien_tai = ""
    rao = None          # None: ngoài khối rào · "ma": khối mã/lệnh (```bash…) · "chu": khối chữ định dạng sẵn (```)
    while i < len(lines):
        stripped = lines[i].strip()

        # 06/12/2026 — khối rào ```…```: dòng rào (kể cả «```bash») không bao giờ in ra; khối có tên ngôn ngữ là MÃ/LỆNH
        # ⇒ từng dòng in phông mã, không phân tích nội dòng; khối không tên là CHỮ định dạng sẵn ⇒ bỏ đường viền khung
        # vẽ bằng ký tự (trước đây ra «------» trong Word), bỏ cạnh «│», giữ chữ.
        if stripped.startswith("```"):
            ngon_ngu = stripped[3:].strip().lower()
            rao = None if rao else ("chu" if ngon_ngu in ("", "markdown", "md", "text", "txt") else "ma")
            i += 1
            continue
        if rao == "ma":
            if stripped:
                p = doc.add_paragraph()
                _spacing(p, after=0, line=1.0, align=A.LEFT)
                _add_ma(p, lines[i].rstrip())
            i += 1
            continue
        if rao == "chu":
            if not stripped or _DONG_VIEN_RE.fullmatch(stripped):
                i += 1
                continue
            stripped = _bo_vien_canh(stripped)
            if not stripped:
                i += 1
                continue
        # Dòng ghi chú trống «>» (ngăn đoạn trong khối ghi chú) và đường kẻ ngang khác «---» ⇒ không in ký hiệu.
        if stripped == ">" or (stripped != "---" and _KE_NGANG_RE.fullmatch(stripped)):
            i += 1
            continue

        if khuon_bvqy175 and stripped == "---":
            cho_ngat = True
            i += 1
            continue
        if stripped in ("", "---", "```markdown", "```"):
            i += 1
            continue
        if khuon_bvqy175 and cho_ngat and not stripped.startswith("# "):
            _page_break(doc)
            cho_ngat = False

        # Blockquote (ghi chú) -> đoạn nghiêng, thụt lề 2 bên.
        if stripped.startswith("> "):
            p = doc.add_paragraph()
            _spacing(p, before=6, after=10, line=1.3, align=A.JUSTIFY)
            # 15/11/2026 (giả lập lần 3): ghi chú là ĐOẠN THÂN BÀI (chuẩn chuan_trinh_bay: thân 13pt, chỉ bảng 11pt)
            # — cỡ bảng cũ làm tài liệu nhiều ghi chú (A13b) đo ra «cỡ thân bài 11pt». size=None ⇒ cỡ thân của hồ sơ.
            _add_inline_runs(p, stripped[2:], size=None, italic=True)
            ppr = p._element.get_or_add_pPr()
            ind = OxmlElement("w:ind")
            ind.set(qn("w:left"), "567")
            ind.set(qn("w:right"), "567")
            _chen_dung_cho(ppr, ind, _SAU_IND)
            i += 1
            continue

        # 22/12/2026 — đề mục cấp 4 «#### …» (và cấp 5 «##### …») trước đây rơi xuống nhánh đoạn thường ⇒ Word in
        # nguyên dấu «####» (đo trên đề cương BTM/C1a). Nay: nghiêng, không đậm, mang cấp đề mục 3/4.
        m_dm = _DE_MUC_SAU_RE.match(stripped)
        if m_dm:
            p = doc.add_paragraph()
            _spacing(p, before=4 if _doan_gon() else 8, after=3 if _doan_gon() else 4, line=1.3)
            _add_text(p, _strip_md(m_dm.group(2)), italic=True)
            _dat_cap_de_muc(p, len(m_dm.group(1)) - 1)
            i += 1
            continue

        if stripped.startswith("### "):
            p = doc.add_paragraph()
            _spacing(p, before=6 if _doan_gon() else 10, after=3 if _doan_gon() else 6, line=1.3)
            _add_text(p, _strip_md(stripped[4:]), bold=True, italic=True)
            _dat_cap_de_muc(p, 2)
            i += 1
            continue

        if stripped.startswith("## "):
            p = doc.add_paragraph()
            _spacing(p, before=10 if _doan_gon() else 14, after=4 if _doan_gon() else 8, line=1.3)
            _add_text(p, _strip_md(stripped[3:]), 14, bold=True)
            _dat_cap_de_muc(p, 1)
            i += 1
            continue

        if stripped.startswith("# "):
            ten_h1 = _strip_md(stripped[2:])
            if khuon_bvqy175 and phan == 0:
                _phan_moi(doc, "lowerRoman")
                phan = 1
            elif khuon_bvqy175 and phan == 1 and "ĐẶT VẤN ĐỀ" in ten_h1.upper():
                _phan_moi(doc, "decimal")
                phan = 2
            elif not first_h1 or (khuon_bvqy175 and cho_ngat):
                _page_break(doc)
            cho_ngat = False
            first_h1 = False
            h1_hien_tai = ten_h1.upper()
            p = doc.add_paragraph()
            _spacing(p, before=0, after=16, line=1.3, align=A.CENTER)
            _add_text(p, ten_h1, 16, bold=True)
            if h1_hien_tai != "MỤC LỤC":  # tiêu đề của chính Mục lục không tự liệt kê vào Mục lục
                _dat_cap_de_muc(p, 0)
            i += 1
            if khuon_bvqy175 and h1_hien_tai == "MỤC LỤC":
                # Mục lục thật = trường TOC của Word (dựng số trang khi mở); bỏ danh sách tĩnh của bản Markdown.
                _add_toc(doc, tieu_de=False, ngat_trang=False)
                while i < len(lines) and not (lines[i].strip() == "---" or lines[i].strip().startswith("# ")):
                    i += 1
            continue

        if stripped.startswith("|"):
            rows, i = _parse_table(lines, i)
            bang = _add_table(doc, rows)
            if khuon_bvqy175 and h1_hien_tai.startswith("DANH MỤC"):
                _bo_vien(bang)
            sau_bang = doc.add_paragraph()
            if _doan_gon():
                from docx.shared import Pt
                sau_bang.paragraph_format.space_before = Pt(0)
                sau_bang.paragraph_format.space_after = Pt(0)
                sau_bang.paragraph_format.line_spacing = Pt(6)  # khoảng 6 pt sau bảng thay cho một dòng trống
            continue

        if stripped.startswith("$$"):
            p = doc.add_paragraph()
            _spacing(p, before=6, after=6, line=1.3, align=A.CENTER)
            _add_text(p, _clean_formula(stripped), italic=True)
            i += 1
            continue

        m = re.match(r"^(\d+)\.\s+(.*)$", stripped)
        if m:
            # 22/12/2026 — kiểu «List Number» của Word dùng MỘT chuỗi đánh số cho cả tài liệu ⇒ danh sách sau nối số
            # của danh sách trước (danh mục tài liệu tham khảo của đề cương C1a bắt đầu từ 6, BTM từ 4 ⇒ lệch với trích
            # dẫn [n]). Nay in ĐÚNG số của bản Markdown (nguồn sự thật của trích dẫn) với thụt treo, không tự đánh số.
            p = doc.add_paragraph()
            _spacing(p, after=4 if _doan_gon() else 6, line=body_line, align=A.JUSTIFY)
            _thut_treo(p)
            _add_inline_runs(p, f"{m.group(1)}. {m.group(2)}")
            i += 1
            continue

        if stripped.startswith("- ") or stripped.startswith("* "):
            p = doc.add_paragraph(style="List Bullet")
            _spacing(p, after=3 if _doan_gon() else 4, line=body_line, align=A.JUSTIFY)
            _add_inline_runs(p, stripped[2:])
            i += 1
            continue

        # 19/11/2026 (bác sĩ: «phần trình bày biểu bảng chưa có và chưa đúng chuẩn»): hình/biểu đồ Markdown
        # «![…](tệp.png)» ⇒ ảnh thật căn giữa (đường dẫn tương đối theo thư mục tệp .docx); thiếu tệp ⇒ dòng nghiêng
        # nói rõ, không im lặng bỏ hình.
        m_anh = _ANH_RE.match(stripped)
        if m_anh:
            _them_anh(doc, out_path.parent / m_anh.group(2), m_anh.group(1))
            i += 1
            continue

        # Tên bảng/hình/biểu đồ «**Bảng 5.1. …**» ⇒ đoạn in đậm CĂN GIỮA (chuẩn trình bày; tên bảng giữ liền với bảng).
        if _TEN_BIEU_BANG_RE.match(stripped):
            p = doc.add_paragraph()
            _spacing(p, before=4 if _doan_gon() else 6, after=4 if _doan_gon() else 6, line=body_line,
                     align=A.CENTER)
            p.paragraph_format.keep_with_next = stripped.startswith("**Bảng")
            _add_inline_runs(p, stripped)
            i += 1
            continue

        # Đoạn văn thường (khuôn BVQY175: trang bìa — trước đề mục cấp 1 đầu tiên — căn giữa).
        p = doc.add_paragraph()
        _spacing(p, after=6 if _doan_gon() else 8, line=body_line,
                 align=A.CENTER if (khuon_bvqy175 and phan == 0) else A.JUSTIFY)
        if khuon_bvqy175 and phan and re.fullmatch(r"\*\*[^*]+\*\*:?", stripped):
            p.paragraph_format.keep_with_next = True  # đề mục in đậm không nằm lẻ cuối trang
        _add_inline_runs(p, stripped)
        i += 1

    # 01/09/2026: làm sạch ký tự trang trí (emoji/khung/mũi tên) — font đã theo
    # hồ sơ tạp chí ở trên nên CHỈ làm sạch, không áp lại cỡ chữ.
    import chuan_trinh_bay as _CTB
    if khuon_bvqy175:
        _CTB.ngat_trang_vao_doan(doc)  # không để trang trắng trước phụ lục
    luu_on_dinh(doc, out_path)  # cửa ra: làm sạch theo chuẩn trình bày rồi lưu
    if _glyph_canh_bao:
        import sys
        chi_tiet = ", ".join(f"{c!r} (U+{ord(c):04X}) x{n}"
                             for c, n in sorted(_glyph_canh_bao.items(),
                                                key=lambda kv: -kv[1]))
        print(f"CẢNH BÁO: {out_path} còn ký tự có thể KHÔNG hiển thị được trong "
              f"font có chân (Times New Roman thiếu glyph): {chi_tiet}. "
              f"Bổ sung vào _GLYPH_SUBSTITUTE hoặc sửa nguồn Markdown.",
              file=sys.stderr)
    if _glyph_da_lam_sach:
        import sys
        da_sach = ", ".join(f"{c!r} (U+{ord(c):04X}) x{n}"
                            for c, n in sorted(_glyph_da_lam_sach.items(),
                                               key=lambda kv: -kv[1]))
        print(f"GHI CHÚ: nguồn Markdown của {out_path} có ký tự font thiếu glyph "
              f"nhưng bộ làm sạch ĐÃ đổi/gỡ trước khi lưu — file cuối KHÔNG còn, "
              f"không cần sửa font: {da_sach}.", file=sys.stderr)
    return out_path


def convert_markdown_file(md_path, out_path, title_page: Optional[Dict] = None,
                          journal_profile: Optional[Dict] = None):
    """Đọc file .md rồi chuyển sang .docx. Trả về Path đã lưu."""
    md_text = Path(md_path).read_text(encoding="utf-8")
    return markdown_to_docx(md_text, out_path, title_page=title_page,
                            journal_profile=journal_profile)


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(description="Chuyển .md -> .docx (chuẩn luận văn VN).")
    ap.add_argument("md", help="Đường dẫn file .md nguồn")
    ap.add_argument("docx", help="Đường dẫn file .docx đích")
    args = ap.parse_args()
    saved = convert_markdown_file(args.md, args.docx)
    print(f"Đã lưu: {saved}")
