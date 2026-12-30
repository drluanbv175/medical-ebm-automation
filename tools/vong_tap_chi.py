#!/usr/bin/env python3
"""Vòng tạp chí khép kín của một đề tài: đang ở khâu nào, ai làm việc gì tiếp, và bài học trả về cho đề tài sau.

VÌ SAO (30/12/2026): bác sĩ «Hoàn thiện một Agent và một bàn về vấn đề tạp chí», «Phải đảm bảo một vòng khép kín».
Trước đó hệ dừng ở gói nộp: nộp đi đâu, bị từ chối vì sao, đã sửa đúng điều đã hứa chưa, đều không có chỗ ghi, nên đề
tài sau không học được gì từ đề tài trước. Tám khâu:
  1 chọn đích → 2 bài đúng thể lệ → 3 gói nộp → 4 nộp → 5 chờ tạp chí → 6 trả lời phản biện → 7 sau khi nhận →
  8 bài học → khâu 1 của đề tài sau. Bị từ chối hoặc rút bài thì về khâu 1 với tạp chí khác.

Cách làm: sổ `exports/<mã>/VONG_TAP_CHI_<mã>.json` chỉ ghi SỰ KIỆN có thật do người báo (nộp, quyết định, nộp lại, rút,
đăng, bài học); khâu hiện tại luôn tính lại từ sổ, không ai tự khai «xong». Máy không nộp bài, không tạo tài khoản,
không chọn tạp chí thay bác sĩ, không mở hay khoá cổng nào. Mỗi lần nộp máy giữ một bản chụp bài để về sau so: câu hứa
«đã sửa» phải có trong bản mới và chưa có trong bản đã nộp. Bản ghi sai thứ tự (nộp nơi thứ hai khi nơi thứ nhất chưa
trả lời) bị từ chối. Mỗi dòng mang băm của dòng trước: sửa tay sổ thì máy nêu đúng dòng (bắt sửa nhầm, không chống
người cố ý tính lại băm). Khoá tệp chỉ giữ được trên MỘT máy: hai máy cùng ghi qua OneDrive thì OneDrive tạo bản xung
đột, nên mỗi đề tài chỉ ghi sổ ở một máy. Tài liệu: .claude/agents/nop-bai-phan-hoi.md,
docs/LO-TRINH-CONG-BO-QUOC-TE.md.

Dùng:
  python3 tools/vong_tap_chi.py --study <mã> [--json]                 # khâu hiện tại và việc kế tiếp
  python3 tools/vong_tap_chi.py --study <mã> --ghi nop --tap-chi "<tên>" --ngay 2027-03-01 --nguoi "<ai báo>" \\
         --bang-chung "<mã bài, thư xác nhận>"                        # loại khác: xem --mau
  python3 tools/vong_tap_chi.py --study <mã> --ra-phan-hoi            # soát tệp trả lời phản biện của vòng đang sửa
  python3 tools/vong_tap_chi.py --study <mã> --dat-dich "<tên>" --nguoi "<ai chọn>"   # ghi tạp chí bác sĩ đã chọn
  python3 tools/vong_tap_chi.py --ban [--json]                        # bàn tạp chí: mọi đề tài, danh mục, bài học
                                                                      # (--chung: chỉ danh mục và bài học)
  python3 tools/vong_tap_chi.py --mau                                 # khuôn sự kiện và khuôn tệp trả lời phản biện
Mã thoát: 0 đo được · 1 việc ghi hoặc tệp trả lời chưa đạt · 2 không đo được · 3 tham số sai. Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import argparse
import contextlib
import datetime as dt
import difflib
import functools
import hashlib
import json
import os
import re
import shlex
import statistics
import sys
import time
import unicodedata
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, Iterator, List, Mapping, Optional, Sequence, Tuple

TOOLS = Path(__file__).resolve().parent
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

import lo_trinh_cong_bo as LT  # noqa: E402

SCHEMA = "vong_tap_chi/v1"
KHAU = {1: "Chọn tạp chí đích", 2: "Bài đúng thể lệ", 3: "Gói nộp", 4: "Nộp bài", 5: "Chờ tạp chí",
        6: "Trả lời phản biện", 7: "Sau khi được nhận", 8: "Bài học cho đề tài sau"}
NGUOI, AGENT, CHO, XONG = "nguoi", "agent", "cho", "xong"
QUYET_DINH = {"tu_choi_ngay": "từ chối không gửi phản biện", "tu_choi": "từ chối sau phản biện",
              "tu_choi_moi_nop_lai": "từ chối, mời nộp lại như bài mới",
              "dong_ho_so": "tạp chí đóng hồ sơ", "sua_lon": "sửa lớn", "sua_nho": "sửa nhỏ", "nhan": "nhận đăng"}
KET_THUC = ("tu_choi_ngay", "tu_choi", "tu_choi_moi_nop_lai", "dong_ho_so")
# lý do từ chối → cổng phải làm khác đi ở đề tài sau
LY_DO = {"pham_vi": ("ngoài phạm vi tạp chí", "G1"), "chua_du_moi": ("chưa đủ mới", "G0"),
         "thiet_ke": ("thiết kế, thiên lệch", "G1"), "co_mau": ("cỡ mẫu, kết cục", "G3"),
         "thong_ke": ("phân tích thống kê", "G4"), "dao_duc": ("đạo đức, đăng ký", "G2"),
         "trinh_bay": ("trình bày, tiếng Anh, chuẩn báo cáo", "G7"), "qua_han": ("quá hạn sửa bài", "G7"),
         "tap_chi_ngung": ("tạp chí ngừng xuất bản hoặc rời chỉ mục", "G1"), "khac": ("lý do khác", "G0")}
# nhận xét của phản biện → nơi phải sửa trước khi sửa câu chữ
NOI_SUA = {"cau_chu": "G7", "chuan_bao_cao": "G7", "trich_dan": "G7", "so_lieu": "G6", "phan_tich": "G4",
           "du_lieu": "G5", "dao_duc": "G2", "thiet_ke": "G1",
           "khai_bao": "G9"}  # tác giả, xung đột lợi ích, tài trợ, AI, chia sẻ dữ liệu
CONG_BI_KHOA = ("G1", "G2", "G4", "G5", "G6", "G9")  # sửa ở đây phải có dấu đã làm lại, không chỉ sửa câu
TEN_TT = {"cho": "đang chờ một tạp chí trả lời", "sua": "đang sửa theo phản biện", "nhan": "đã được nhận",
          "ky_thuat": "tạp chí trả lại vì lỗi kỹ thuật, chưa xét", "khieu_nai": "đang khiếu nại quyết định",
          "dang": "đã đăng", "het": "lần nộp trước đã kết thúc", "da_rut": "bài đã rút khỏi tạp chí trước",
          "chua": "chưa nộp lần nào", "dung": "đã dừng công bố", "thu_hoi": "bài đã đăng rồi bị rút",
          "dang_trai_y": "tạp chí vẫn đăng dù bài đã rút", "co_loi": "bài đã đăng có lỗi, tạp chí chưa ra thông báo"}
# đang nằm ở một tạp chí: không được nộp nơi thứ hai
TRONG_TAY_TAP_CHI = ("cho", "sua", "nhan", "ky_thuat", "khieu_nai", "dang_trai_y")
# loại sự kiện: (ô bắt buộc, trạng thái được phép đứng trước). Trạng thái sau: `_trang_thai_sau`.
_NOP_DUOC = ("chua", "het", "da_rut", "dung", "thu_hoi")
SU_KIEN: Dict[str, Tuple[Tuple[str, ...], Tuple[str, ...]]] = {
    "chon_dich": (("tap_chi",), _NOP_DUOC),
    "kiem_the_le": (("tap_chi", "bang_chung"), _NOP_DUOC),
    "nop": (("tap_chi", "bang_chung"), (*_NOP_DUOC, "dang_trai_y")),
    "tra_lai_ky_thuat": (("ly_do_chu", "bang_chung"), ("cho",)),
    "quyet_dinh": (("ket_qua", "bang_chung"), ("cho", "sua", "nhan", "het", "ky_thuat", "khieu_nai")),
    "khieu_nai": (("ly_do_chu", "bang_chung"), ("het",)),
    "gia_han": (("han_sua", "bang_chung"), ("sua",)),
    "nop_lai": (("bang_chung",), ("sua", "ky_thuat")),
    "rut": (("ly_do_chu", "bang_chung"), ("cho", "sua", "nhan", "ky_thuat", "khieu_nai", "dang", "dang_trai_y",
                                           "co_loi")),
    "dang": (("noi_dang",), ("nhan", "da_rut")),
    "phat_hien_loi": (("ly_do_chu",), ("dang",)),
    "dinh_chinh": (("noi_dang", "ly_do_chu"), ("dang", "co_loi")),
    "doi_ten": (("tap_chi", "bang_chung"), ("cho", "sua", "nhan", "ky_thuat", "khieu_nai", "dang", "dang_trai_y",
                                            "co_loi")),
    "noi_cu_dang": (("tap_chi", "noi_dang", "bang_chung"), tuple(t for t in TEN_TT if t != "chua")),
    "noi_cu_xong": (("tap_chi", "ly_do_chu", "bang_chung"), tuple(t for t in TEN_TT if t != "chua")),
    "dung": (("ly_do_chu",), ("chua", "het", "da_rut", "dang_trai_y")),
    "bai_hoc": (("noi_dung", "cong"), ("dang", "het", "da_rut", "dung", "thu_hoi", "dang_trai_y", "co_loi")),
    "xet_dau": (("dau", "ly_do_chu"), tuple(TEN_TT)),
    "sua_so": (("so_thu_tu", "o", "ly_do_chu"), tuple(TEN_TT)),
}
CUA_MOT_LAN_NOP = ("tra_lai_ky_thuat", "quyet_dinh", "khieu_nai", "gia_han", "nop_lai", "rut", "dang", "dinh_chinh",
                   "phat_hien_loi")
O_SUA_DUOC = ("ngay", "tap_chi", "bang_chung", "ket_qua", "ly_do", "ly_do_chu", "han_sua", "so_nhan_xet", "noi_dang",
              "noi_dung", "cong", "nguoi", "cach_rut", "huy", "ban_chup", "xac_nhan")
# việc của sổ, không phải việc xảy ra ở tạp chí: ghi lúc nào cũng được, không theo thứ tự ngày
VIEC_CUA_SO = ("sua_so", "xet_dau")
LOI_VAN = ("ly_do_chu", "noi_dung", "nguyen_van", "tra_loi", "khong_can_sua", "cau_moi", "cau_da_bo")
KHONG_CAN_GIA_TRI = ("huy", "xac_nhan", "ban_chup")
# kho tiền ấn phẩm: có DOI nhưng chưa phải bài đã đăng ở tạp chí
_TIEN_AN_PHAM = re.compile(r"10\.1101/(?:\d{4}\.|\d{5})|10\.(?:64898|21203|48550|2139|20944|31219|31234|31235)/"
                           r"|(?:med|bio|ar)rxiv\.org"
                           r"|preprints\.org|researchsquare\.com|ssrn\.com", re.I)
_KC = (r"(?:primary (?:and secondary )?(?:outcomes?|end ?-?points?)(?: measures?)?|kết cục chính)"
       r"(?! (?:paragraph|section|text|table"
       r"|description|wording|definition|heading|sentence|data|results?)s?\b)")
_DOI = r"(?:chang(?:ed?|ing)|updat\w*|amend\w*|swap\w*|replac\w*|switch\w*|redefin\w*|modif\w*|substitut\w*|revis\w*" \
       r"|(?<!thay )đổi|thay đổi|chuyển|sửa|thay(?: thế| bằng)?)"
_DOI_KET_CUC = re.compile("|".join((
    rf"\b{_DOI}\s+(?:(?:the|our|its|original|registered|lại|cả)\s+)*{_KC}",
    rf"{_KC}(?:\s+\S+){{0,6}}?\s+(?:was|were|is|are|has been|have been|been|đã được|đã|được|sang|thành)\s+"
    rf"(?:(?:now|therefore|also|được)\s+)*{_DOI}\b(?! in | from | của | rankin| ashworth| intention)",
    rf"\bnow (?:\S+ ){{1,6}}?as (?:the |our )(?:new )?{_KC}",
    rf"\b(?:promot|elevat|upgrad)\w* (?:\S+ ){{1,6}}?to (?:the |our |a )?(?:new )?{_KC}",
    rf"\b(?:becomes?|became) (?:the |our )(?:new )?{_KC}",
    rf"\bnow (?:(?:serves?|used|treated|defined) as )?(?:the |our )(?:new )?{_KC}",
    rf"\b(?:made|making) (?:\S+\s+){{1,5}}?(?:the |our )(?:new )?{_KC}",
    rf"(?:nay là|giờ là|thành) {_KC}|\bchọn (?:\S+\s+){{1,6}}?làm {_KC}",
    rf"{_KC}\s+(?:is|are) now (?!described|reported|defined|stated|clarified|presented|shown|listed|explained|given"
    rf"|specified|mentioned|consistent|clear)\w+", rf"{_KC}\s+(?:nay|giờ) là\b")), re.I)
_PHU_DINH = re.compile(r"(?:\b(?:not|never|no|without|neither|không|chưa|chẳng)|n't)\b(?:\s+\S+){0,3}\s*$", re.I)
_DAU_NOP = re.compile(r"\d+_(?:[0-9a-f]{12}|khong_co_tep_bai)")
GIONG = 0.4  # đo 30/12/2026: sửa 10% số từ còn khoảng 0,57; hai bài khác nhau chung nửa bài khoảng 0,33
HAN_HOI_THAM = 90  # mốc nhắc của hệ, không phải quy định của tạp chí nào
GIO_VN = dt.timezone(dt.timedelta(hours=7))  # ngày trong sổ là ngày ở Việt Nam, máy đặt múi giờ nào cũng tính một kiểu
CAU_NGAN = 15  # câu chép ngắn hơn thế thì trùng ngẫu nhiên, không chứng tỏ điều gì
# tên máy so theo từng từ, nên «opus5.6», «agent_tap_chi», «GPT-5» đều nhận ra; danh sách không bao giờ đủ
_MAY = frozenset("""agent agents subagent claude claudecode máy bot bots chatbot chatbots robot
    chatgpt gpt codex cursor windsurf
    ai opus sonnet haiku fable gemini bard copilot openai anthropic grok llama llm llms deepseek mistral perplexity qwen
    kimi devin manus siri alexa gemma assistant hệ automation system model software script cron user admin root
    o1 o3 o4""".split())
_MAY_CUM = re.compile(r"\b(?:hệ thống|he thong|hệ nghiên cứu|trợ l[ýí]|tro l[yi]|trí tuệ nhân tạo|máy tính|máy chủ"
                      r"|người máy"
                      r"|phần mềm|công cụ|tự động|người dùng|tác nhân|tác tử|điều phối|dieu phoi|sub agent)\b")
_HOC_VI = re.compile(r"(?:(?:bs|bác sĩ|ths|thạc sĩ|ts|tiến sĩ|pgs|gs|ds|dược sĩ|cn|cử nhân|đd|điều dưỡng|ktv"
                     r"|ck1|ck2|cki|ckii|dr|prof|md|phd)[\s.,]+)+", re.I)
_CHU_DEM = frozenset("tạp chí nhóm ảo nghiên cứu viết bài khoa y của và lo việc code".split())
CACH_RUT = {"thu": "đã gửi thư hoặc email rút", "he_thong": "đã bấm rút trên trang nộp bài của tạp chí",
            "toa_soan": "toà soạn đã báo bằng văn bản là rút"}
_O_MAU = re.compile(r"\s*(?:<[^<>@]*>|\[[^\[\]]*\s[^\[\]]*\])\s*", re.S)  # ô mẫu còn nguyên: «[…]», «<…>»
_DA_LAM = re.compile(r"\b(?:have|has|had|was|were|been|now) (?:been |now |also "
     r")?(?:added|re-?run|revised|changed|removed"
                     r"|re-?analy[sz]ed|updated|corrected|excluded|recalculated)\b"
                     r"|\bwe (?:now |also )?(?:added|re-?ran|revised|changed|removed|re-?analy[sz]ed|updated|corrected"
                     r"|excluded|recalculated)\b"
                     r"|\bđã (?:sửa|thêm|bổ sung|chạy|phân tích|bỏ|đổi|loại|cập nhật|tính|viết|chỉnh)\b", re.I)
_DIEU_KHIEN = re.compile(r"[\x00-\x1f\x7f-\x9f\u2028\u2029\u202a-\u202e\u2066-\u2069]")
DISCLAIMER = "Chỉ ghi điều người báo và nhắc việc; không nộp bài, không thay cổng nào. Cần bác sĩ kiểm chứng."
CO = {"bang_chung": "mã bài, thư của tạp chí, biên nhận", "tap_chi": "tên tạp chí", "ket_qua": " | ".join(QUYET_DINH),
      "ly_do_chu": "lý do bằng lời", "noi_dang": "DOI, đường dẫn trang bài, hoặc «tập, số, năm, trang»",
      "han_sua": "YYYY-MM-DD", "noi_dung": "bài học", "cong": "G0…G10", "gia_tri": "giá trị đúng của ô đó",
      "dau": "tên dấu lần nộp máy đã nêu", "cach_rut": " | ".join(CACH_RUT),
      "so_nhan_xet": "số nhận xét đếm trong thư", "so_thu_tu": "số sau dấu # ở Lịch sử",
      "o": "ô cần sửa", "ngay": "YYYY-MM-DD", "nguoi": "tên người báo"}


def _co(k: str) -> str:
    return "--" + k.replace("_", "-")


def lenh_ghi(study: str, loai: str, **san: str) -> List[str]:
    """Lệnh ghi một sự kiện, đủ mọi ô bắt buộc; ô chưa biết để «<…>» cho người điền."""
    if loai == "chon_dich":
        return ["vong_tap_chi.py", "--study", study, "--dat-dich", san.get("tap_chi") or "<tên tạp chí bác sĩ chọn>",
                "--nguoi", "<tên người chọn>"]
    ra = ["vong_tap_chi.py", "--study", study, "--ghi", loai]
    o = ["ngay", "nguoi", *SU_KIEN[loai][0], *{"sua_so": ["gia_tri"], "rut": ["cach_rut"]}.get(loai, [])]
    for k in dict.fromkeys([*o, *san]):
        if san.get(k) or k in o:
            ra += [_co(k), san.get(k) or f"<{CO[k]}>"]
    return ra


def lenh_quyet_dinh(study: str, tap_chi: str = "<tên tạp chí>") -> List[List[Any]]:
    """Ba lối của một thư quyết định: mỗi lối cần ô riêng, một lệnh chung thì luôn thiếu ô."""
    tu_choi = " | ".join(k for k in KET_THUC)
    return [["nhận đăng", lenh_ghi(study, "quyet_dinh", ket_qua="nhan", tap_chi=tap_chi)],
            ["yêu cầu sửa (thư nêu hạn thì thêm --han-sua YYYY-MM-DD)", lenh_ghi(
                study, "quyet_dinh", ket_qua="<sua_lon | sua_nho>", tap_chi=tap_chi,
                so_nhan_xet=f"<{CO['so_nhan_xet']}>")],
            ["từ chối", lenh_ghi(study, "quyet_dinh", ket_qua=f"<{tu_choi}>", tap_chi=tap_chi,
                                 ly_do="<" + " | ".join(LY_DO) + ">", ly_do_chu="<lý do bằng lời>")]]


def _dong(lenh: Sequence[str]) -> str:
    """Dòng lệnh dán được: chữ lạ trong tên tạp chí không bao giờ thành lệnh."""
    import chay_xuyen_suot as CX  # noqa: PLC0415

    return CX.dong_lenh(lenh, "python3")


MAU = {"cach_ghi": "thay mọi ô <…> rồi chạy; ngày ghi YYYY-MM-DD, là ngày việc xảy ra, không phải ngày báo",
       "vi_du": {k: "python3 tools/" + " ".join(shlex.quote(x) for x in lenh_ghi("<mã đề tài>", k))
                 for k in SU_KIEN if k != "quyet_dinh"} | {
           f"quyet_dinh: {t}": "python3 tools/" + " ".join(shlex.quote(x) for x in lenh)
           for t, lenh in lenh_quyet_dinh("<mã đề tài>")},
       "o_co_dieu_kien": {"--ly-do": "bắt buộc khi từ chối hoặc đóng hồ sơ, một trong ly_do_tu_choi",
                          "--ly-do-chu": "bắt buộc thêm khi --ly-do khac",
                          "--so-nhan-xet": "bắt buộc khi sua_lon, sua_nho: đếm trong thư",
                          "--han-sua": "nên có khi thư nêu hạn",
                          "--tap-chi": "nên ghi ở mọi sự kiện: máy chặn thư của tạp chí khác",
                          "--tep-da-nop": "đúng tệp .md hoặc .docx đã gửi, khi khác tệp bài trong thư mục đề tài"},
       "ket_qua": QUYET_DINH, "ly_do_tu_choi": {k: v[0] for k, v in LY_DO.items()},
       "sua_so": {"o": O_SUA_DUOC, "luu_y": "dòng cũ giữ nguyên; o = huy là bỏ cả sự kiện ghi nhầm; o = xac_nhan là "
       "người đã đối chiếu một dòng bị sửa tay và thấy đúng; ghi cho một dòng ĐÃ HUỶ thì nghĩa là việc ấy chưa từng "
       "xảy ra, không cần ghi lại"},
       "tep_phan_hoi": {"nhan_xet": [{
           "ma": "R1C1", "nguyen_van": "[chép đúng lời phản biện]", "loai": "[một trong: " + ", ".join(NOI_SUA) + "]",
           "dong_y": True, "tra_loi": "[câu trả lời]", "cau_moi": "[câu đã thêm hoặc sửa, chép đúng trong bản mới]",
           "cau_da_bo": "[câu đã bỏ, chép đúng trong bản đã nộp]", "tep_sua": "[phụ lục, hình, bảng kiểm đã sửa]",
           "khong_can_sua": "[lý do, khi là lời khen hoặc câu hỏi chỉ cần giải thích]",
           "can_cu": "[bắt buộc khi không đồng ý: PMID, DOI hoặc số liệu của bài]",
           "da_lam_lai": "[bắt buộc với " + ", ".join(k for k, v in NOI_SUA.items() if v in CONG_BI_KHOA)
           + ": tệp hoặc văn bản chứng tỏ]"}]}}


def tep_so(out: Path, study: str) -> Path:
    return Path(out) / f"VONG_TAP_CHI_{study}.json"


def bai_cho(out: Path, study: str, tap_chi: str) -> Path:
    """Tệp bài đúng ngôn ngữ của tạp chí (có thể chưa có)."""
    import thu_gui_tap_chi as TG  # noqa: PLC0415

    return Path(out) / f"G7_A8_MANUSCRIPT_{'EN_' if TG.ngon_ngu(tap_chi) == 'en' else ''}{study}.md"


# ───────────────────────────── sổ sự kiện
def _chu(x: Any) -> str:
    return x if isinstance(x, str) else ""


def co_loi(x: Any) -> bool:
    """Ô lời văn: có chữ thật và không còn ô chờ. Rộng hơn `LT.co`: lời thật hay mở đầu bằng «Chưa…»."""
    return bool(re.search(r"[^\W\d_]{2}", _chu(x))) and "[CẦN" not in x and not _O_MAU.fullmatch(x) \
        and LT.ten_gon(x) not in LT.TRA_LOI_TRONG


def hom_nay() -> dt.date:
    return dt.datetime.now(GIO_VN).date()


def _ngay_tep(p: Path) -> dt.date:
    return dt.datetime.fromtimestamp(p.stat().st_mtime, GIO_VN).date()


@functools.lru_cache(maxsize=4)
def _ten_agent(goc: Path) -> frozenset:
    """Tên agent đọc một lần: mỗi sự kiện của mỗi sổ đều hỏi, liệt kê thư mục mỗi lần thì bàn nhiều đề tài chậm hẳn."""
    return frozenset("-".join(re.findall(r"[^\W\d_]+", q.stem.casefold()))
                     for q in (goc / ".claude" / "agents").glob("*.md"))


def la_nguoi(ten: Any) -> bool:
    """Chặn tên máy, tên agent. Người thật trùng tên máy («BS. Claude Martin») thì học vị đứng trước là đủ để nhận.
    Không chặn được agent gõ tên một người thật: chỗ đó giữ bằng sổ tay và lời bác sĩ."""
    t = re.sub(r"(?<!\w)(\w)[ .](?=\w(?!\w))", r"\1", unicodedata.normalize("NFKC", _chu(ten)).strip())  # «C l a u d e»
    chu = re.findall(r"o\d+|[^\W\d_]+", t.casefold())
    if not LT.co(t) or not chu or "-".join(chu) in _ten_agent(LT.BASE) or _HOC_VI.fullmatch(t + " "):
        return False
    may = _MAY.intersection(chu)
    if not may and not _MAY_CUM.search(" ".join(chu)):
        return True
    # «Tran Thi Ai», «Nguyễn Thị Ái» gõ thiếu dấu: tên người Việt có chữ đệm «thị»
    if may == {"ai"} and chu[-1] == "ai" and re.search(r" th[iị] (?:\w+ )?ai$", " ".join(chu)):
        return True
    m = _HOC_VI.match(t)
    con = _MAY_CUM.sub(" ", " ".join(re.findall(r"o\d+|[^\W\d_]+", t[m.end():].casefold()))) if m else ""
    return any(c not in _MAY and c not in _CHU_DEM for c in con.split())


def _noi_dang(x: Any) -> bool:
    """DOI, trang bài, hoặc «tập, số, năm, trang» của tạp chí chỉ in giấy."""
    t = _chu(x).strip()
    return bool(re.fullmatch(r"(?:doi:\s*)?10\.\d{4,9}/\S+|https?://[^\s/]+\.[^\s/]+/\S+", t, re.I)
                or (re.search(r"\b(?:19|20)\d\d\b", t) and re.search(r"(?i)\b(?:trang|tr|pp?)\.?\s*\d", t)))


def _trang_thai_sau(x: Mapping[str, Any], truoc: str) -> str:
    loai, kq = x["loai"], _chu(x.get("ket_qua"))
    if loai == "quyet_dinh":
        return "het" if kq in KET_THUC else "nhan" if kq == "nhan" else "sua"
    if loai == "rut":
        return "thu_hoi" if truoc in ("dang", "co_loi") else "het" if truoc == "khieu_nai" else "da_rut"
    if loai == "dang":
        return "dang_trai_y" if truoc == "da_rut" else "dang"
    if loai == "chon_dich":  # đã dừng mà chọn tạp chí mới là mở lại vòng, không thì máy vẫn nói «đã khép»
        return "chua" if truoc in ("dung", "thu_hoi") else truoc
    if loai == "dinh_chinh":
        return "dang"
    return {"nop": "cho", "phat_hien_loi": "co_loi", "nop_lai": "cho", "dung": "dung", "tra_lai_ky_thuat": "ky_thuat",
            "khieu_nai": "khieu_nai"}.get(loai, truoc)


GHI_BU = ("ghi bù việc bị sót thì huỷ các dòng từ ngày đó trở đi, từ dưới lên (sua_so --o huy), rồi ghi lại tất cả "
          "theo đúng thứ tự đã xảy ra")


def kiem_su_kien(x: Any, truoc: str, moc: Optional[dt.date], nay: dt.date, dang: str = "",
                 ten_moi: Sequence[str] = (), da_rut: Sequence[str] = (), con_dang: Sequence[str] = ()
                 ) -> Tuple[List[str], str]:
    """(lỗi, trạng thái sau) của một sự kiện, biết trạng thái, ngày và tạp chí (`dang`) của lần nộp đứng trước.
    `ten_moi`: tên mới của chính tạp chí đó; `da_rut`: các tạp chí bài đã rút khỏi;
    `con_dang`: nơi đã rút mà bài vẫn còn trên trang."""
    if not isinstance(x, dict) or _chu(x.get("loai")) not in SU_KIEN:
        return ["loại sự kiện không có trong khuôn"], truoc
    loai = x["loai"]
    bat_buoc, duoc = SU_KIEN[loai]
    chu_ma = ("bang_chung", "noi_dang", "han_sua")  # được là mã, đường dẫn, ngày; ô khác phải là chữ
    mau = [f"{k} còn là ô mẫu «{v}», thay bằng điều thật" for k, v in x.items()
           if isinstance(v, str) and _O_MAU.fullmatch(v)]
    if mau:  # chưa thay hết ô thì các lỗi khác chỉ là hệ quả
        return mau, truoc
    loi = [f"thiếu {k}" for k in bat_buoc if k not in ("cong", "ket_qua", "so_thu_tu", "o")
           and not ((co_loi if k in LOI_VAN else LT.co)(x.get(k)) or (k in chu_ma and re.search(r"\d", _chu(x.get(k)))
                                        and "[CẦN" not in _chu(x.get(k))))]
    loi += [f"{k} có ký tự điều khiển: xoá rồi gõ lại ô đó, đừng dán" for k, v in x.items()
            if isinstance(v, str) and _DIEU_KHIEN.search(v)]
    if not la_nguoi(x.get("nguoi")):
        loi.append("người báo phải là người (nguoi), máy và agent không tự báo sự kiện: ghi họ tên bác sĩ hoặc cộng "
                   "sự đã thấy việc này; tên thật trùng tên máy thì ghi kèm học vị, như «BS. Claude Martin»")
    n = LT.ngay(x.get("ngay"))
    if n is None or not re.fullmatch(r"\d{4}-\d\d-\d\d", x["ngay"]):
        n = None
        loi.append("ngày phải ghi dạng YYYY-MM-DD")
    elif n > nay:
        loi.append("ngày ở tương lai: ghi ngày việc đã xảy ra, việc chưa làm thì chưa ghi")
    elif moc and n < moc and loai not in VIEC_CUA_SO:
        loi.append(f"ngày trước sự kiện liền trước ({moc}); ngày cũ ghi nhầm thì dùng sua_so; {GHI_BU}")
    bu = f"; sổ đã có việc cùng ngày {moc}: {GHI_BU}" if n and n == moc else ""
    if truoc not in duoc:
        loi.append(f"không ghi được «{loai}» lúc này: {TEN_TT.get(truoc, truoc)}"
                   + (" (không nộp hai nơi cùng lúc)" if loai == "nop" and truoc in TRONG_TAY_TAP_CHI else "")
                   + ("; đăng bản dịch hay bản tiếng khác của bài đã đăng là xuất bản lần hai (ICMJE): phải được hai "
                      "ban biên tập đồng ý, và theo dõi bằng một mã đề tài "
                      "riêng" if loai == "nop" and truoc == "dang" else "")
                   + bu
                   + ("; thư của tạp chí cũ tới sau khi đã rút: giữ thư, trả lời là bài đã rút"
                      if loai == "quyet_dinh" and truoc == "da_rut" else "")
                   + "; lúc này ghi được: " + ", ".join(k for k, (_, o) in SU_KIEN.items()
                                                        if truoc in o and k not in VIEC_CUA_SO))
    if loai in CUA_MOT_LAN_NOP and dang and _chu(x.get("tap_chi")) and _ten_goc(x["tap_chi"]) not in {
            _ten_goc(t) for t in (dang, *ten_moi)}:
        loi.append(f"thư này của «{_gon(x['tap_chi'])}», còn lần nộp đang theo dõi là ở «{_gon(dang)}»: không ghi lẫn; "
                   "tạp chí đổi tên thì ghi doi_ten trước; nơi cũ đăng bài dù đã rút thì ghi noi_cu_dang" + bu)
    if loai == "nop" and con_dang and not co_loi(x.get("ly_do_chu")):
        loi.append(f"«{_gon(con_dang[0])}» chưa gỡ bài đã rút: chỉ nộp nơi mới khi toà soạn mới đã biết và đồng ý, "
                   "ghi điều đó ở ly_do_chu; nộp nơi mới trước khi biết việc này thì ghi lần nộp trước" + bu)
    if loai in ("noi_cu_dang", "noi_cu_xong") and _ten_goc(_chu(x.get("tap_chi"))) not in {_ten_goc(t) for t in da_rut}:
        loi.append("bài chưa từng rút khỏi tạp chí này; tạp chí đang xét đăng bài thì ghi dang")
    kq = _chu(x.get("ket_qua"))
    if loai == "quyet_dinh":
        if kq not in QUYET_DINH:
            loi.append("ket_qua phải là một trong: " + ", ".join(QUYET_DINH))
        elif kq in KET_THUC and truoc == "het":
            loi.append("lần nộp này đã kết thúc rồi; sau khi bị từ chối chỉ ghi được lời mời sửa hoặc nhận "
                       "đăng" + bu)
        elif kq in KET_THUC and _chu(x.get("ly_do")) not in LY_DO:
            loi.append("từ chối hoặc đóng hồ sơ phải ghi ly_do, một trong: " + ", ".join(LY_DO)
                       + "; sửa sổ thì sửa ly_do trước, ket_qua sau")
        elif kq in KET_THUC and x["ly_do"] == "khac" and not co_loi(x.get("ly_do_chu")):
            loi.append("ly_do khac thì phải ghi ly_do_chu: đề tài sau cần biết lý do gì")
        so = x.get("so_nhan_xet")
        if kq.startswith("sua") and not (isinstance(so, int) and not isinstance(so, bool) and so > 0):
            loi.append("yêu cầu sửa phải ghi so_nhan_xet (đếm trong thư của tạp chí); sửa sổ thì sửa so_nhan_xet "
                       "trước, ket_qua sau")
    han = LT.ngay(x.get("han_sua")) if re.fullmatch(r"\d{4}-\d\d-\d\d", _chu(x.get("han_sua"))) else None
    if x.get("han_sua") and (han is None or (n and han < n)):
        loi.append("han_sua không hợp lệ: chép hạn trong thư, dạng YYYY-MM-DD, không trước ngày của thư")
    if loai == "bai_hoc" and _chu(x.get("cong")) not in LT.CONG:
        loi.append("cong của bài học phải là G0…G10: nơi đề tài sau phải làm khác đi")
    if loai == "dang" and _TIEN_AN_PHAM.search(_chu(x.get("noi_dang"))):
        loi.append("noi_dang là bản tiền ấn phẩm, chưa phải bài đăng ở tạp chí: ghi DOI của bài trên trang tạp chí")
    if "noi_dang" in bat_buoc and not _noi_dang(x.get("noi_dang")):
        loi.append("noi_dang phải là DOI dạng 10.xxxx/…, đường dẫn trang bài, hoặc «tập, số, năm, trang»")
    if loai == "sua_so" and (not isinstance(x.get("so_thu_tu"), int) or _chu(x.get("o")) not in O_SUA_DUOC):
        loi.append("sua_so cần so_thu_tu (số) và o, một trong: " + ", ".join(O_SUA_DUOC))
    elif loai == "sua_so" and x["o"] not in KHONG_CAN_GIA_TRI and x.get("gia_tri") in (None, ""):
        loi.append("thiếu gia_tri: giá trị đúng của ô đó; muốn bỏ cả sự kiện thì dùng o = huy")
    return loi, _trang_thai_sau(x, truoc)


def _ap_sua(ds: Sequence[Any]) -> Tuple[List[Tuple[int, Any]], List[str]]:
    """Áp các dòng sua_so lên bản trong bộ nhớ: [(số thứ tự gốc, sự kiện)], dòng cũ trong tệp không đổi."""
    ra = {i: dict(x) if isinstance(x, dict) else x for i, x in enumerate(ds, 1)}
    loi: List[str] = []
    dong = {i: x for i, x in ra.items() if isinstance(x, dict) and x.get("loai") == "sua_so"}
    bo: set = set()  # dòng sửa đã bị một dòng sửa sau huỷ: huỷ nhầm thì huỷ chính dòng huỷ đó
    for i in sorted(dong, reverse=True):
        if i not in bo and dong[i].get("o") == "huy" and dong[i].get("so_thu_tu") in dong:
            bo.add(dong[i]["so_thu_tu"])
    for i, x in dong.items():
        so = x.get("so_thu_tu")
        dich = ra.get(so) if isinstance(so, int) else None
        if not isinstance(dich, dict) or so >= i or (so in dong and x.get("o") not in ("huy", "xac_nhan")):
            if so is not None:  # thiếu hẳn số thì đã có lỗi riêng
                loi.append(f"sự kiện {i}: không có sự kiện số {so} để sửa; lấy số sau dấu # ở Lịch sử")
        elif so in dong and x.get("o") == "huy" and dong[so].get("o") == "xac_nhan":
            loi.append(f"sự kiện {i}: lời nhận ở #{so} không huỷ được; dòng đã nhận mà sai thì sửa, huỷ dòng đó")
        elif i in bo or so in dong:
            continue
        elif x.get("o") == "xac_nhan":
            continue  # chỉ gỡ cảnh báo sửa tay, xem `_sua_tay`
        elif x.get("o") == "huy":
            dich["_da_huy"] = f"{_chu(x.get('nguoi'))} huỷ ngày {_chu(x.get('ngay'))}: {_chu(x.get('ly_do_chu'))}"
        elif x.get("o") == "ban_chup":
            if dich.get("loai") not in ("nop", "nop_lai") or not isinstance(x.get("gia_tri"), dict):
                loi.append(f"sự kiện {i}: ban_chup chỉ sửa được cho lần nộp, kèm --tep-da-nop")
            else:
                dich.update(x["gia_tri"])
        elif _chu(x.get("o")) in O_SUA_DUOC:
            dich[x["o"]] = x.get("gia_tri")
            dich.setdefault("_sua", []).append(f"{x['o']}, {_chu(x.get('nguoi'))} ngày {_chu(x.get('ngay'))}")
    return list(ra.items()), loi


def _tinh_chuoi(ds: Sequence[Any], nay: dt.date) -> Tuple[List[Dict[str, Any]], str, List[str]]:
    """(sự kiện còn hiệu lực, trạng thái, lỗi) của cả chuỗi sau khi áp sửa."""
    tt, moc, dang = "chua", None, ""
    ten_moi: List[str] = []
    da_rut: List[str] = []
    con_dang: Dict[str, str] = {}
    bi_danh: Dict[str, str] = {}  # tên mới → tên gốc: một tạp chí đổi tên vẫn là một nơi

    def goc(t: Any) -> str:
        g = _ten_goc(_chu(t))
        return bi_danh.get(g, g)

    cac, loi = _ap_sua(ds)
    con: List[Dict[str, Any]] = []
    for i, x in cac:
        if isinstance(x, dict) and x.get("_da_huy"):
            continue
        truoc = tt
        l_, tt = kiem_su_kien(x, tt, moc, nay, dang, ten_moi, da_rut, list(con_dang.values()))
        loi += [f"sự kiện {i}: {y}" for y in l_]
        if isinstance(x, dict) and x.get("loai") not in VIEC_CUA_SO:
            moc = LT.ngay(x.get("ngay")) or moc
            if x.get("loai") == "nop":
                dang, ten_moi = _chu(x.get("tap_chi")), []
            elif x.get("loai") == "doi_ten":
                ten_moi.append(_chu(x.get("tap_chi")))
                bi_danh[_ten_goc(ten_moi[-1])] = goc(dang)
            elif x.get("loai") == "rut" and tt == "da_rut":
                da_rut += [dang, *ten_moi]
            if tt == "dang_trai_y" and x.get("loai") == "dang":
                con_dang[goc(dang)] = dang
            elif x.get("loai") == "noi_cu_dang":
                con_dang[goc(x.get("tap_chi"))] = _chu(x.get("tap_chi"))
            elif x.get("loai") == "noi_cu_xong":
                con_dang.pop(goc(x.get("tap_chi")), None)
                tt = "da_rut" if tt == "dang_trai_y" and goc(dang) not in con_dang else tt
            elif x.get("loai") == "rut" and truoc == "dang_trai_y":
                con_dang.pop(goc(dang), None)
            con.append({**x, "_so": i, "_tc": dang, "_goc": goc(dang), "_truoc": truoc,
                        "_con_dang": list(con_dang.values())})
    return con, tt, loi


def _bam(x: Any) -> str:
    return hashlib.sha256(json.dumps(x, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode(
        "utf-8", "surrogatepass")).hexdigest()


def _nhan(d: Mapping[str, Any]) -> set:
    """Các dòng người đã đối chiếu với thư gốc và nhận là đúng: (số dòng, băm của dòng lúc nhận)."""
    return {(str(x.get("so_thu_tu")), str(x.get("gia_tri"))) for x in d["su_kien"]
            if isinstance(x, dict) and x.get("loai") == "sua_so" and x.get("o") == "xac_nhan"}


def _co_bam(d: Mapping[str, Any]) -> bool:
    return bool(d.get("bam_cuoi") or any(isinstance(x, dict) and "bam_truoc" in x for x in d["su_kien"]))


def _dong_sua(d: Mapping[str, Any]) -> List[int]:
    """Số các dòng đã bị sửa ngoài công cụ. Bắt sửa nhầm; người cố ý tính lại băm thì không bắt được."""
    ds, nhan = d["su_kien"], _nhan(d)
    if not _co_bam(d):
        return []
    ghi_luc = [*[y.get("bam_truoc") if isinstance(y, dict) else None for y in ds[1:]], d.get("bam_cuoi") or ""]
    return [i for i, (x, luc) in enumerate(zip(ds, ghi_luc), 1)
            if luc is not None and _bam(x) != luc and (str(i), _bam(x)) not in nhan]  # sổ đời cũ thì dòng không có băm


def _sua_tay(d: Mapping[str, Any]) -> List[str]:
    if d["su_kien"] and not _co_bam(d):
        return ["sổ không mang dấu băm nên máy không biết có bị sửa tay hay không: đối chiếu với thư của tạp chí"]
    return [f"dòng #{i} của sổ đã bị sửa, thêm hoặc xoá ngoài công cụ: đối chiếu với thư của tạp chí; đúng rồi thì ghi "
            "sua_so --o xac_nhan" for i in _dong_sua(d)]


def _lech_sao(d: Mapping[str, Any], sao: Sequence[Any]) -> List[str]:
    """Dòng của sổ khác bản sao mà chưa ai nhận: sửa tay, hoặc hai máy ghi khác nhau."""
    nhan = _nhan(d)
    return [f"dòng #{i} của sổ khác bản sao của máy (sửa tay, hoặc hai máy ghi khác nhau): đối chiếu với thư của tạp "
            "chí; sổ đúng thì ghi sua_so --o xac_nhan" for i, (x, y) in enumerate(zip(d["su_kien"], sao), 1)
            if _bam(x) != _bam(y) and (str(i), _bam(x)) not in nhan]


def _doc_ca(out: Path, study: str) -> Optional[Dict[str, Any]]:
    return _doc_so_tai(tep_so(out, study), study)


def _dau_nop(out: Path) -> List[str]:
    """Tên các dấu của lần nộp: bản chụp bài, hoặc tờ ghi «không có tệp bài»."""
    return sorted(p.name for p in (Path(out) / "BAI_DA_NOP").glob("*") if _DAU_NOP.match(p.name))


def _dau_trong_so(d: Mapping[str, Any]) -> set:
    ds = [x for x in d.get("su_kien") or [] if isinstance(x, dict)]
    chup = [y.get("ban_chup") for x in ds for y in (x, x.get("gia_tri")) if isinstance(y, dict)]
    cu = map(str, d.get("dau_cu") or [])
    return {*(_chu(x.get("dau_nop")) for x in ds), *(Path(_chu(c)).name for c in chup if c), *cu}


def _dau_la(dau: Sequence[str], trong_so: set) -> List[str]:
    """Dấu mà sổ không ghi. Bản trùng do OneDrive đặt tên («…-MacBook.md», «… (1).md») của một dấu đã ghi thì bỏ qua."""
    goc = [Path(t).stem for t in trong_so if t]
    return [t for t in dau if t not in trong_so and not any(
        t.startswith(g) and re.search(r"[^a-z0-9.-]", Path(t).stem[len(g):]) for g in goc)]


def _tep_sao(out: Path, study: str) -> Path:
    """Bản sao đầy đủ của sổ, máy ghi lại sau mỗi lần ghi. Mất sổ thì lấy lại đúng từng dòng, kể cả thư của tạp chí."""
    return Path(out) / f".VONG_TAP_CHI_{study}.ban-sao"


def _doc_so_tai(p: Path, study: str) -> Optional[Dict[str, Any]]:
    """Sổ hay bản sao đọc được; sai khuôn, hoặc có dòng không phải sự kiện, thì coi như không đọc được."""
    d = {} if p.is_symlink() else LT.doc_json(p)
    ds, dau = d.get("su_kien"), d.get("dau_cu") or []
    if d.get("schema") != SCHEMA or d.get("study") != study or not isinstance(ds, list) or not isinstance(dau, list):
        return None
    return d if all(isinstance(x, dict) for x in ds) else None


def _tep_so_trong(d: Path) -> List[Path]:
    """Mọi tệp sổ và bản sao trong thư mục, sổ mang đúng tên thư mục đứng trước."""
    ds = [*sorted(d.glob("VONG_TAP_CHI_*.json")), *sorted(d.glob(".VONG_TAP_CHI_*.ban-sao"))]
    return [p for p in dict.fromkeys([tep_so(d, d.name), _tep_sao(d, d.name), *ds])
            if p.is_file() and not p.is_symlink()]


def _so_bat_ky(d: Path) -> Dict[str, Any]:
    """Sổ đọc được đầu tiên trong thư mục, mang mã đề tài nào cũng nhận; {} là không có."""
    ds = (_doc_so_tai(p, _chu(LT.doc_json(p).get("study"))) for p in _tep_so_trong(d))
    return next((x for x in ds if x), {})


def _ma_la(out: Path, study: str) -> str:
    """Mã đề tài khác mà sổ trong thư mục đang mang: thư mục chép lại, đổi tên, hay đổi cả tên tệp. "" là không phải."""
    for p in (tep_so(out, study), _tep_sao(out, study)):
        if os.path.lexists(p) and (_doc_so_tai(p, study) or not LT.doc_json(p).get("study")):
            return ""  # có sổ của chính đề tài, hoặc sổ của nó hỏng
    return _gon(_chu(_so_bat_ky(out).get("study")))


def _loi_ma_la(out: Path, ma: str) -> str:
    """Sổ trong thư mục mang mã khác: nói đúng một cách xếp lại, tuỳ thư mục mang mã đó đang có gì."""
    dau, that = f"mất sổ: sổ trong thư mục này mang mã {ma}. ", out.parent / ma
    if not that.is_dir():
        return dau + f"Thư mục bị đổi tên: đổi lại thành {ma}, tên các tệp cũng vậy"
    if _la_ban_chep(out.parent, out, _so_bat_ky(out)):
        return dau + (f"Đây là bản chép của {ma}, sổ thật vẫn ở đó: chuyển BAI_DA_NOP và mọi tệp VONG_TAP_CHI, cả tệp "
                      "ẩn, của bản chép này ra ngoài thư mục exports")
    return dau + (f"Thư mục {ma} đang có mà không giữ đủ sổ này, nên đây mới là sổ thật, đừng bỏ: chuyển BAI_DA_NOP và "
                  f"các tệp VONG_TAP_CHI ở đây về thư mục {ma}; bên đó có sổ khác thì so hai sổ, cất sổ thiếu ra ngoài "
                  "trước")


def _so_o_noi_khac(out: Path, study: str) -> str:
    """Thư mục khác còn giữ sổ của đúng đề tài này; "" là không có."""
    for d in sorted({p.parent for t in ("*/", "*/*/") for p in out.parent.glob(f"{t}*VONG_TAP_CHI_*")} - {out}):
        if not d.is_symlink() and _so_bat_ky(d).get("study") == study:
            return _gon(d.relative_to(out.parent).as_posix())
    return ""


def _mat_so(out: Path, study: str, d: Optional[Mapping[str, Any]] = None) -> str:
    """Lý do tin rằng sổ bị mất hoặc bị thay bằng bản cũ; "" là không thấy dấu hiệu nào."""
    p, dau, sao = tep_so(out, study), _dau_nop(out), _tep_sao(out, study)
    if not p.is_file():
        con = dau or os.path.lexists(sao) or os.path.lexists(p)
        if con and _ma_la(out, study):
            return _loi_ma_la(out, _ma_la(out, study))
        # sổ luôn được ghi trước dấu và bản sao: thấy dấu mà giờ đã có sổ là lệnh khác vừa ghi xong lần đầu
        return "mất sổ: thư mục đề tài còn dấu bài đã nộp hoặc bản sao của sổ, mà không có tệp sổ" \
            if con and not p.is_file() else ""
    if d is None and _ma_la(out, study):
        return _loi_ma_la(out, _ma_la(out, study))
    so_dong = len(_doc_sao(out, study))

    def thieu(y: Mapping[str, Any]) -> str:
        la = _dau_la(dau, _dau_trong_so(y))
        if la:
            return f"sổ là bản cũ: có dấu lần nộp {_gon(la[0])} mà sổ không ghi"
        n = len(y["su_kien"])
        return f"sổ là bản cũ: sổ có {n} dòng, bản sao của máy có {so_dong} dòng; OneDrive chưa đồng bộ xong thì đợi" \
            if n < so_dong else ""

    # lệnh khác vừa ghi xong giữa hai lần đọc thì đọc lại đã đủ
    return thieu(d) and thieu(_doc_ca(out, study) or d) if d else ""


def _doc_sao(out: Path, study: str) -> List[Dict[str, Any]]:
    """Các dòng của bản sao; bản sao hỏng, bị sửa tay, hay mất băm trong khi sổ có băm thì coi như không có."""
    d = _doc_so_tai(_tep_sao(out, study), study)
    if not d or _dong_sua(d) or not _co_bam(d) and _co_bam(_doc_ca(out, study) or {"su_kien": []}):
        return []
    return d["su_kien"]


SO_MAT_BAM = "sổ mất hết dấu băm mà bản sao thì còn: sổ đã bị sửa ngoài công cụ, lấy lại bằng --khoi-phuc-so"


def _so_ban(out: Path, study: str, d: Mapping[str, Any]) -> List[str]:
    """Lý do chưa tin được sổ: dòng bị sửa tay, khác bản sao, hay sổ mất băm. [] là sổ sạch."""
    sao = _doc_sao(out, study)
    if sao and not _co_bam(d) and _co_bam(_doc_so_tai(_tep_sao(out, study), study) or {"su_kien": []}):
        return [SO_MAT_BAM]
    return _sua_tay(d) if _dong_sua(d) else _lech_sao(d, sao)


def _con_ban_sao(out: Path, study: str) -> List[Dict[str, Any]]:
    """Các dòng của bản sao khi phải lấy lại sổ từ nó: sổ mất, hỏng, ngắn hơn bản sao, mất dấu nộp, hay bị sửa tay."""
    sao, d = _doc_sao(out, study), _doc_ca(out, study)
    dau = {t for t in _dau_nop(out) if t in _dau_trong_so({"su_kien": sao})}
    return sao if not d or len(d["su_kien"]) < len(sao) or _dong_sua(d) or dau - _dau_trong_so(d) \
        or (sao and not _co_bam(d) and _so_ban(out, study, d)) else []


def _sao_chua_du(out: Path, study: str, d: Mapping[str, Any]) -> List[str]:
    n, k = len(d["su_kien"]), len(_doc_sao(out, study))
    return [f"bản sao của sổ mới có {k}/{n} dòng: chạy --khoi-phuc-so để máy ghi lại bản sao, phòng khi mất sổ"] \
        if k < n and not _so_ban(out, study, d) else []


def _loi_khoi_phuc(out: Path, study: str) -> str:
    if _ma_la(out, study):
        return "xong thì chạy lại đúng lệnh này"
    ds, khac = _con_ban_sao(out, study), _so_o_noi_khac(out, study)
    if not ds and khac:
        return (f"thư mục «{khac}» còn sổ của đề tài này: chép BAI_DA_NOP và các tệp VONG_TAP_CHI, cả tệp ẩn, từ đó về "
                "đây rồi chạy lại; đừng lập lại sổ")
    return KHOI_PHUC if not ds else (
        f"máy còn bản sao đủ {len(ds)} dòng, dòng cuối ghi ngày {_gon(_chu(ds[-1].get('ngay')))}: chạy "
        "--khoi-phuc-so, rồi đối chiếu dòng cuối với thư mới nhất của tạp chí")


def _ghi_sao(out: Path, study: str, noi: bytes, d: Mapping[str, Any]) -> None:
    """Ghi bản sao. Còn dòng khác mà chưa ai nhận thì giữ nguyên bản sao; bản sao không dùng được thì cất, không đè."""
    p, sao = _tep_sao(out, study), _doc_sao(out, study)
    if _so_ban(out, study, d):
        return
    if os.path.lexists(p) and sao != d["su_kien"][:len(sao) or None]:
        os.replace(p, p.with_name(p.name + f".cu-{dt.datetime.now(GIO_VN):%Y%m%d%H%M%S%f}"))
    os.replace(_ghi_tep(p, noi), p)


def khoi_phuc(study: str, out: Path) -> Tuple[List[str], List[str]]:
    """(lỗi, điều cần biết). Lấy sổ từ bản sao của máy; sổ đang có thì cất riêng, không xoá."""
    out = Path(out)
    if out.is_symlink() or not out.is_dir() or (out / "BAI_DA_NOP").is_symlink():
        return ["không có thư mục đề tài này, hoặc thư mục đó hay BAI_DA_NOP là liên kết trỏ đi nơi khác: để thư mục "
                "thật vào chỗ đó rồi chạy lại"], []
    try:
        with _khoa(out):
            ds, p, sao = _con_ban_sao(out, study), tep_so(out, study), _tep_sao(out, study)
            d = _doc_ca(out, study)
            if not ds:
                if _ma_la(out, study):
                    return [_mat_so(out, study, d) or "không có gì để khôi phục: đề tài chưa ghi sổ"], []
                if d is None or _mat_so(out, study, d):
                    return ["máy không còn bản sao dùng được: " + _loi_khoi_phuc(out, study)], []
                khac = _so_ban(out, study, d)
                if khac:
                    return ["máy không biết bản nào đúng. " + khac[0]], []
                if len(_doc_sao(out, study)) == len(d["su_kien"]):
                    return ["không có gì để khôi phục: sổ đọc được, bản sao đủ dòng"], []
                hong = os.path.lexists(sao) and not _doc_sao(out, study)
                _ghi_sao(out, study, p.read_bytes(), d)
                return [], [f"sổ giữ nguyên {len(d['su_kien'])} dòng, máy ghi lại bản sao theo sổ" + (
                    "; bản sao trước không dùng được, đã cất riêng: đối chiếu dòng cuối của sổ với thư mới nhất"
                    if hong else "")]
            cu, nhac = (d or {"su_kien": []})["su_kien"], []
            if os.path.lexists(p):  # đổi tên chứ không chép: tệp không đọc được vẫn cất được
                cat = p.with_name(p.name + f".cu-{dt.datetime.now(GIO_VN):%Y%m%d%H%M%S%f}")
                os.replace(p, cat)
                nhac.append(f"sổ cũ cất ở {cat.name}")
            co = {_bam(x) for x in ds}
            rieng = [i for i, x in enumerate(cu, 1) if _bam(x) not in co]
            if rieng:
                nhac.append("sổ cũ có dòng mà bản sao không có, đối chiếu rồi ghi lại nếu đúng: "
                            + ", ".join(f"#{i}" for i in rieng[:8]))
            os.replace(_ghi_tep(p, sao.read_bytes()), p)
            _don_tep_tam(out, study)
            return [], nhac
    except (OSError, TimeoutError) as exc:
        return [f"máy không ghi được tệp ({type(exc).__name__}: {exc}); chạy lại đúng lệnh này"], []


def _noi_cua_dau(ten: str) -> str:
    m = re.search(r"__([a-z0-9-]+)\.\w+$", ten)
    return m[1] if m else ""


def _slug(ten: str) -> str:
    """Tên tạp chí thành chữ đặt được trong tên tệp; tên dài hay chữ không phải La-tinh thì thêm mã để không lẫn."""
    g = _ten_goc(ten)
    t = "".join(c for c in unicodedata.normalize("NFD", g.replace("đ", "d")) if not unicodedata.combining(c))
    t = re.sub(r"[^a-z0-9]+", "-", t).strip("-")
    la = any(c.isalpha() and ord(c) > 0x24F and not 0x1E00 <= ord(c) <= 0x1EFF for c in g)
    return t if 0 < len(t) <= 60 and not la else f"{t[:50]}-{hashlib.sha256(g.encode()).hexdigest()[:8]}".strip("-")


def _dau_con_lai(d: Mapping[str, Any]) -> List[str]:
    """Sổ đã lập lại: dấu lần nộp cũ chưa được ghi lại (lần nộp ghi lại thì mang tên dấu nó bù), chưa được xét riêng."""
    bu = {_chu(x.get("dau")) for _, x in _ap_sua(d["su_kien"])[0]
          if isinstance(x, dict) and x.get("loai") in ("nop", "nop_lai", "xet_dau") and not x.get("_da_huy")}
    return [t for t in map(str, d.get("dau_cu") or []) if t not in bu]


def _con_dau_cu(d: Mapping[str, Any], lenh_dau: bool = False) -> List[str]:
    con = _dau_con_lai(d)
    return [f"sổ này được lập lại, còn {len(con)} lần nộp cũ chưa ghi lại: {', '.join(con[:3])}. Ghi nốt theo thư của "
            "tạp chí trước khi nộp nơi khác; ghi lại đúng lần nộp cũ thì thêm --dau <tên dấu>; lần đã huỷ hay ghi nhầm "
            "thì --ghi xet_dau --dau <tên dấu> --ly-do-chu"
            + ("; sổ chưa đổi gì, lệnh sau vẫn kèm --lap-lai-so" if lenh_dau else "")] if con else []


def _ban_sao_so(out: Path, study: str) -> List[str]:
    """Bản sổ thứ hai do OneDrive tạo khi hai máy cùng ghi: có thể giữ sự kiện mà sổ chính không có."""
    ten = tep_so(out, study).name
    return [f"có bản sổ thứ hai «{p.name}»: hai máy đã ghi khác nhau, so hai bản, ghi nốt điều còn thiếu vào sổ chính "
            "rồi cất bản kia đi" for p in sorted(Path(out).glob("VONG_TAP_CHI_*.json"))
            if p.name != ten and p.stem.startswith(f"VONG_TAP_CHI_{study}")]


KHOI_PHUC = ("khôi phục tệp sổ từ lịch sử phiên bản của OneDrive hoặc bản sao; không còn bản nào thì ghi lại từng "
             "sự kiện theo thư của tạp chí, lệnh đầu tiên thêm --lap-lai-so")


def doc_so(out: Path, study: str, nay: Optional[dt.date] = None) -> Tuple[List[Dict[str, Any]], str, List[str]]:
    """(sự kiện, trạng thái, lỗi của sổ). Sổ hỏng hoặc mất thì nêu lỗi, không bao giờ coi như chưa nộp."""
    if not tep_so(out, study).is_file():
        mat = _mat_so(out, study)
        if mat:
            return [], "hong", [mat, _loi_khoi_phuc(out, study)]
        if not tep_so(out, study).is_file():
            return [], "chua", []  # có tệp nghĩa là lệnh khác vừa ghi xong lần đầu: đọc như thường
    d = _doc_ca(out, study)
    if d is None:
        return [], "hong", [_mat_so(out, study) or "không đọc được sổ", _loi_khoi_phuc(out, study)]
    if _mat_so(out, study, d):
        return [], "hong", [_mat_so(out, study, d), _loi_khoi_phuc(out, study)]
    # đọc thì cho lệch một ngày: sổ ghi đúng không được thành sổ hỏng chỉ vì đồng hồ máy khác
    con, tt, loi = _tinh_chuoi(d["su_kien"], (nay or hom_nay()) + dt.timedelta(days=1))
    return ([], "hong", loi) if loi else (con, tt, [])


@contextlib.contextmanager
def _khoa(out: Path, cho_giay: float = 20.0) -> Iterator[None]:
    """Một lúc một người ghi, trên cùng một máy. Hệ điều hành tự nhả khoá khi tiến trình chết."""
    if (Path(out) / ".VONG_TAP_CHI.khoa").is_symlink():
        raise OSError("tệp khoá .VONG_TAP_CHI.khoa là liên kết trỏ đi nơi khác, xoá nó đi")
    f = open(Path(out) / ".VONG_TAP_CHI.khoa", "a+b")
    try:
        han = time.monotonic() + cho_giay
        while True:
            try:
                if os.name == "nt":
                    import msvcrt  # noqa: PLC0415

                    f.seek(0)
                    msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)  # type: ignore[attr-defined]
                else:
                    import fcntl  # noqa: PLC0415

                    fcntl.flock(f.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except OSError:
                if time.monotonic() > han:
                    raise TimeoutError("một lệnh khác đang ghi sổ này") from None
                time.sleep(0.05)
        yield
    finally:
        f.close()


def _chup(tep: Optional[Path], so: int, nguoi_dua: bool, noi_nop: str) -> Tuple[Dict[str, Any], str, bytes]:
    """(ô ghi vào sổ, tên bản chụp, nội dung). Giữ ngày của tệp để về sau biết bản chụp có chắc là bài đã gửi không.
    Không có tệp bài thì vẫn để lại dấu của lần nộp, để mất sổ không bị hiểu là chưa nộp."""
    if tep is None:
        return {}, f"{so:02d}_khong_co_tep_bai__{noi_nop}.txt", "lần nộp này không có tệp bài để chụp\n".encode("utf-8")
    noi = tep.read_bytes()
    bam = hashlib.sha256(noi).hexdigest()
    duoi = tep.suffix.lower() if re.fullmatch(r"\.\w{1,8}", tep.suffix) else ".tep"
    ten = f"{so:02d}_{bam[:12]}__{noi_nop}{duoi}"
    return {"bam_bai": bam, "ban_chup": f"BAI_DA_NOP/{ten}", "nguoi_dua_tep": nguoi_dua,
            "ngay_tep": _ngay_tep(tep).isoformat(), "ngon_ngu": "en" if "_EN_" in tep.name else "vi"}, ten, noi


def _ghi_tep(p: Path, noi: bytes) -> Path:
    """Ghi đủ xuống đĩa ở tệp tạm cạnh đích; gọi os.replace mới là lúc đổi."""
    tam = p.with_name(f".{p.name}.{os.getpid()}.tam")
    try:
        with open(tam, "wb") as f:
            f.write(noi)
            f.flush()
            os.fsync(f.fileno())
    except OSError:
        tam.unlink(missing_ok=True)
        raise
    return tam


def _chu_docx(noi: bytes) -> str:
    """Chữ trong tệp Word, mỗi đoạn một dòng; đọc hỏng thì trả rỗng."""
    import html  # noqa: PLC0415
    import io  # noqa: PLC0415
    import zipfile  # noqa: PLC0415
    import zlib  # noqa: PLC0415

    try:
        x = zipfile.ZipFile(io.BytesIO(noi)).read("word/document.xml").decode("utf-8")
    except (OSError, KeyError, ValueError, RuntimeError, zlib.error, zipfile.BadZipFile):  # tệp có mật khẩu, tệp hỏng
        return ""
    return "\n".join(html.unescape("".join(re.findall(r"<w:t(?: [^>]*)?>([^<]*)</w:t>", d))) for d in x.split("</w:p>"))


def _noi_da_chon(out: Path) -> List[str]:
    """Các tạp chí bác sĩ đã khai trong hồ sơ: ba nơi ở CONG_BO và nơi đích của bài."""
    import the_le_tap_chi as TL  # noqa: PLC0415

    cb = LT._khoi(LT.doc_json(Path(out) / "study_meta.json"), "CONG_BO")
    return [*TL.cac_tap_chi(out).values(),
            *[str(x["ten"]) for x in LT.ds_dict(cb.get("tap_chi")) if LT.co(x.get("ten"))]]


def _ten_moi_sai(out: Path, ten: str, cu: Sequence[Mapping[str, Any]], xac_nhan: bool) -> str:
    """Lý do tên này không thể là tên mới của tạp chí đang xét; nhận nhầm thì thư của hai nơi trộn vào nhau."""
    g, dang = _ten_goc(ten), cu[-1]["_tc"] if cu else ""
    if g == _ten_goc(dang):
        return "đây là tên đang dùng, không phải tên mới"
    if g in {_ten_goc(t) for t in _da_dung(cu)}:
        return "tên này là một nơi bài đã nộp, không phải tên mới của tạp chí đang xét"
    if xac_nhan:
        return ""
    if LT.tim_tap_chi(LT.doc_json(LT.DANH_MUC).get("tap_chi"), ten) or g in {_ten_goc(t) for t in _noi_da_chon(out)}:
        return ("tên này là một tạp chí khác trong danh mục, hoặc là nơi đã chọn để nộp; đúng là tên mới của "
                f"«{_gon(dang)}» thì thêm --xac-nhan-ten")
    gan = _ten_gan_giong(out, ten)
    return f"có phải «{gan}» không? Đúng là tên mới của «{_gon(dang)}» thì thêm --xac-nhan-ten" if gan else ""


def _ten_gan_giong(out: Path, ten: str) -> str:
    """Tên tạp chí gõ lệch một chút thì chốt «không quay lại tạp chí cũ» không nhận ra: hỏi lại trước khi ghi."""
    if LT.tim_tap_chi(LT.doc_json(LT.DANH_MUC).get("tap_chi"), ten):
        return ""
    quen = [*_noi_da_chon(out),
            *[str(x.get("ten")) for x in LT.ds_dict(LT.doc_json(LT.DANH_MUC).get("tap_chi"))]]
    g = LT.ten_gon(ten)
    if any(LT.ten_gon(q) == g for q in quen):
        return ""
    # tên có phần gốc trùng («Global Heart Journal») hoặc sai vài chữ; hai tạp chí dự phòng khác một từ cuối thì không
    return next((q for q in quen if LT.ten_gon(q) and (
        re.sub(r"\b(?:journal|the|of|tạp chí)\b", "", g).split() == re.sub(
            r"\b(?:journal|the|of|tạp chí)\b", "", LT.ten_gon(q)).split()
        or difflib.SequenceMatcher(None, g, LT.ten_gon(q)).ratio() >= 0.93)), "")


def ghi(study: str, out: Path, x: Mapping[str, Any], nay: Optional[dt.date] = None,
        tep_da_nop: Optional[Path] = None, xac_nhan_ten: bool = False, lap_lai: bool = False,
        kem: Optional[Callable[[], None]] = None) -> List[str]:
    """Thêm một sự kiện do người báo. Trả về danh sách lỗi; [] là đã ghi. Nộp và nộp lại thì chụp bài đã gửi.
    `kem`: việc phải xong thì mới ghi sổ (ghi tạp chí đích vào hồ sơ)."""
    if not Path(out).is_dir():
        return ["không có thư mục đề tài này: soát lại mã đề tài"]
    if Path(out).is_symlink() or (Path(out) / "BAI_DA_NOP").is_symlink():
        return ["thư mục đề tài hoặc BAI_DA_NOP là liên kết trỏ đi nơi khác, máy không ghi ra ngoài: để thư mục "
                "thật vào chỗ đó rồi chạy lại"]
    try:
        with _khoa(Path(out)):
            return _ghi(study, Path(out), x, nay or hom_nay(), tep_da_nop, xac_nhan_ten, lap_lai, kem)
    except (OSError, TimeoutError) as exc:
        return [f"máy không ghi được tệp ({type(exc).__name__}: {exc}). Sổ giữ nguyên như trước; kiểm quyền ghi, chỗ "
                "trống, hoặc OneDrive đang giữ tệp, rồi chạy lại đúng lệnh này"]


def _don_tep_tam(out: Path, study: str) -> None:
    """Đang giữ khoá nên tệp tạm nào còn lại cũng là của lần bị ngắt. Bản chụp mà sổ đã ghi tên thì đổi tên nốt."""
    can = set().union(*(_dau_trong_so(_doc_so_tai(p, study) or {}) for p in (tep_so(out, study), _tep_sao(out, study))))
    for t in (out / "BAI_DA_NOP").glob(".*.tam"):
        ten = re.sub(r"\.\d+\.tam$", "", t.name[1:])
        if ten in can and not (out / "BAI_DA_NOP" / ten).exists():
            os.replace(t, out / "BAI_DA_NOP" / ten)
        else:
            t.unlink(missing_ok=True)
    for t in out.glob(".*.tam"):
        if t.name.startswith((".VONG_TAP_CHI_", "..VONG_TAP_CHI_", ".study_meta.json.")):
            t.unlink(missing_ok=True)


def _so_hien_co(out: Path, study: str, lap_lai: bool) -> Tuple[Optional[Dict[str, Any]], List[str]]:
    """(sổ để ghi tiếp, lỗi). `lap_lai`: người đã tìm mà không còn bản sổ nào mới hơn, cho lập lại; bản cũ cất riêng."""
    p = tep_so(out, study)
    d = _doc_ca(out, study) if p.is_file() else {"su_kien": []}
    mat = _mat_so(out, study, d)
    if d is not None and not mat:
        return (None, ["--lap-lai-so chỉ dùng khi sổ mất hoặc hỏng; sổ hiện đọc được"]) if lap_lai else (d, [])
    if not lap_lai:
        return None, [mat or "không đọc được sổ hiện có, không ghi đè", _loi_khoi_phuc(out, study)]
    if _con_ban_sao(out, study):
        return None, ["chưa cần lập lại: " + _loi_khoi_phuc(out, study)]
    if d is None:
        os.replace(p, p.with_name(p.name + f".hong-{dt.datetime.now(GIO_VN):%Y%m%d%H%M%S}"))
        d = {"su_kien": []}
    moi = _dau_la(_dau_nop(out), _dau_trong_so(d))
    return {**d, "dau_cu": [*moi, *(d.get("dau_cu") or [])]}, []


_THU_DA_HUY = ("nop", "nop_lai", "tra_lai_ky_thuat", "quyet_dinh", "khieu_nai", "dang", "noi_cu_dang", "doi_ten")


def _cung_viec(y: Mapping[str, Any], z: Mapping[str, Any]) -> bool:
    """Cùng một việc xét theo điều làm nên trạng thái: loại, kết quả của thư, tạp chí của lần nộp."""
    return y.get("loai") == z.get("loai") and _chu(y.get("ket_qua")) == _chu(z.get("ket_qua")) and (
        y.get("loai") not in ("nop", "noi_cu_dang", "doi_ten")
        or _ten_goc(_chu(y.get("tap_chi"))) == _ten_goc(_chu(z.get("tap_chi"))))


def _huy_chua_ghi_lai(d: Mapping[str, Any]) -> List[Tuple[int, Dict[str, Any]]]:
    """[(số dòng, dòng)] của lần nộp, lá thư đã huỷ mà chưa ghi lại. Người huỷ dòng để ghi bù rồi bỏ dở thì bài có thể
    vẫn ở tạp chí, nên chưa được nộp nơi khác. Một dòng đang có chỉ trả nợ cho MỘT dòng huỷ, trừ khi đúng là một việc
    ghi đi ghi lại (cùng việc, ngày, bằng chứng). Hết nợ cũng khi dòng huỷ bị huỷ, hoặc khi người, SAU lúc huỷ, nhận
    dòng ấy là ghi nhầm thật (xac_nhan)."""
    ds = d["su_kien"]
    ap = [(i, y) for i, y in _ap_sua(ds)[0] if isinstance(y, dict) and y.get("loai") in _THU_DA_HUY]
    sua = [(i, x) for i, x in enumerate(ds, 1) if isinstance(x, dict) and x.get("loai") == "sua_so"]

    def luc(so: int, o: str) -> int:
        return max((i for i, x in sua if x.get("so_thu_tu") == so and x.get("o") == o), default=0)

    con = [(i, y) for i, y in ap if y.get("_da_huy") and luc(i, "xac_nhan") < luc(i, "huy")]
    dang_co, da_tra = [(j, z) for j, z in ap if not z.get("_da_huy")], set()  # type: ignore[var-annotated]

    def bang(y: Mapping[str, Any], z: Mapping[str, Any], *o: str) -> bool:
        return all(_chu(y.get(k)) == _chu(z.get(k)) for k in o)

    bac: List[Callable[..., bool]] = [
        lambda i, y, j, z: _cung_viec(y, z) and bang(y, z, "ngay", "bang_chung"),
        lambda i, y, j, z: j not in da_tra and _cung_viec(y, z) and bang(y, z, "ngay"),
        lambda i, y, j, z: j not in da_tra and j > i and _cung_viec(y, z) and bang(y, z, "bang_chung"),  # đã sửa ngày
        lambda i, y, j, z: j not in da_tra and j > i and bang(y, z, "loai", "ngay", "bang_chung")]  # đã sửa tên
    for hop in bac:
        for i, y in list(con):
            tra = next((j for j, z in dang_co if hop(i, y, j, z)), None)
            if tra is not None:
                da_tra.add(tra)
                con.remove((i, y))
    return con


def _nhac_huy(con: Sequence[Tuple[int, Mapping[str, Any]]]) -> List[str]:
    return [f"#{i} ({y['loai']} ngày {_chu(y.get('ngay'))}) đã huỷ mà chưa ghi lại: có thật thì ghi lại theo thư; chưa "
            f"từng xảy ra thì ghi sua_so --so-thu-tu {i} --o xac_nhan, kèm --ly-do-chu" for i, y in con[:4]]


def _dong_da_huy(tho: Sequence[Any], x: Mapping[str, Any]) -> List[Tuple[int, Dict[str, Any]]]:
    """Các dòng đã huỷ cùng loại, cùng ngày với `x` và chưa được ghi lại; trùng bằng chứng thì chỉ lấy dòng ấy, không
    thì ưu tiên dòng cùng tạp chí."""
    ap = [(i, y) for i, y in _ap_sua(tho)[0] if isinstance(y, dict)]
    da_dung = {y.get("ghi_lai_dong") for _, y in ap if not y.get("_da_huy")}
    ds = [(i, y) for i, y in ap if y.get("_da_huy") and i not in da_dung
          and all(_chu(y.get(k)) == _chu(x.get(k)) for k in ("loai", "ngay"))]
    for o in ("bang_chung", "tap_chi"):
        if hop := [(i, y) for i, y in ds if _chu(x.get(o)) and _chu(y.get(o)) == _chu(x.get(o))]:
            return hop
    return ds


def _ban_cua_dong_da_huy(out: Path, tho: Sequence[Any],
                         x: Mapping[str, Any]) -> Tuple[Optional[Tuple[int, Path, Dict[str, Any]]], str]:
    """Ghi lại một lần nộp đã huỷ thì bài là bản chụp hôm đó, không phải bài đang sửa dở trong thư mục. Hai lần nộp cùng
    ngày mang hai bản khác nhau mà không biết đang ghi lại lần nào thì hỏi, không tự chọn."""
    co = [(i, out / _chu(y["ban_chup"]), y) for i, y in _dong_da_huy(tho, x)
          if y.get("ban_chup") and (out / _chu(y["ban_chup"])).is_file()]
    if len({p.read_bytes() for _, p, _ in co}) > 1:
        return None, ("hôm đó sổ có các lần nộp đã huỷ mang bản bài khác nhau: ghi bằng chứng đúng như dòng cũ, hoặc "
                      "chỉ rõ bản đã gửi bằng --tep-da-nop: " + "; ".join(f"#{i} là {p}" for i, p, _ in co))
    if not co:
        return None, ""
    i, p, y = co[-1]
    theo = {k: y[k] for k in ("ngon_ngu", "ngay_tep", "nguoi_dua_tep", "ban_khong_chac") if k in y}
    # bằng chứng khác: có thể là lần gửi khác trong cùng ngày; băm khác: bản chụp đã bị sửa ngoài công cụ
    if _chu(y.get("bang_chung")) != _chu(x.get("bang_chung")) or hashlib.sha256(
            p.read_bytes()).hexdigest() != y.get("bam_bai"):
        theo.update(nguoi_dua_tep=False, ban_khong_chac=True)
    return (i, p, theo), ""


def _dong_con_dua(x: Mapping[str, Any], loi: Sequence[str], cu: Sequence[Mapping[str, Any]]) -> List[str]:
    """Lối đi khi sửa một dòng mà dòng khác vì thế thành sai: huỷ mọi dòng từ dòng hỏng trở đi, sửa, rồi ghi lại theo
    thứ tự (sổ không nhận sự kiện có ngày trước sự kiện liền trước). Lỗi của chính dòng sửa đang ghi thì im."""
    dich, con = x.get("so_thu_tu"), {y["_so"] for y in cu}
    if x.get("loai") != "sua_so" or not isinstance(dich, int):
        return []
    hong = {int(m[1]) for m in (re.match(r"sự kiện (\d+): ", y) for y in loi) if m}
    dau = min((h for h in hong if h > dich), default=float("inf"))
    sau = sorted((i for i in con if i >= dau), reverse=True)
    if sau:
        cac = ", ".join(f"#{i}" for i in sau)
        return [f"dòng sau còn dựa vào #{dich}: huỷ {cac} trước, lần lượt từng dòng (sua_so --o huy), sửa #{dich}, "
                "rồi ghi lại các dòng đã huỷ theo thứ tự ngày"]
    if dich in hong and x.get("o") == "tap_chi" and any("không ghi lẫn" in y for y in loi):
        return [f"tên sai từ lúc ghi nộp thì huỷ #{dich}, sửa tên ở dòng nộp, rồi ghi lại #{dich}"]
    return []


def _cung_ngay_doi_ket(sk: Sequence[Mapping[str, Any]], nay: dt.date) -> List[str]:
    """Hai việc cuối cùng một ngày mà đổi chỗ thì bài hoá ra còn ở tạp chí: nêu ra trước khi bảo đi nơi khác."""
    if len(sk) < 2 or sk[-1].get("ngay") != sk[-2].get("ngay"):
        return []
    ds = [{k: v for k, v in y.items() if not k.startswith("_")} for y in (*sk[:-2], sk[-1], sk[-2])]
    _, tt, loi = _tinh_chuoi(ds, nay)
    a, b = sk[-2]["_so"], sk[-1]["_so"]
    return [f"#{a} và #{b} cùng ngày {sk[-1]['ngay']}: nếu #{b} tới trước #{a} thì bài vẫn đang ở tạp chí "
            f"({TEN_TT[tt]}); xem giờ của hai thư trước khi làm tiếp"] if not loi and tt in TRONG_TAY_TAP_CHI else []


def _nguoc_thu_tu(tho: Sequence[Any], x: Mapping[str, Any], cu: Sequence[Mapping[str, Any]],
                  nay: dt.date) -> List[str]:
    """Hai việc cùng ngày ghi ngược thứ tự thì mọi việc sau đó bị từ chối mà không rõ vì sao: đổi chỗ thử từng cặp, cặp
    nào đổi xong thì `x` ghi được là nêu đúng cặp ấy."""
    if x.get("loai") in VIEC_CUA_SO:
        return []
    ap = [dict(y) for i, y in _ap_sua(tho)[0] if any(i == c["_so"] for c in cu)]
    so = [c["_so"] for c in cu]
    for i in range(len(ap) - 1, 0, -1):
        if ap[i].get("ngay") == ap[i - 1].get("ngay"):
            thu = [*ap[:i - 1], ap[i], ap[i - 1], *ap[i + 1:], x]
            if not _tinh_chuoi(thu, nay)[2]:
                return [f"#{so[i - 1]} và #{so[i]} cùng ngày {ap[i]['ngay']}; #{so[i]} xảy ra trước thì huỷ các dòng "
                        f"từ #{so[i - 1]} trở đi, từ dưới lên (sua_so --o huy), rồi ghi lại tất cả theo đúng thứ tự đã "
                        "xảy ra"]
    return []


def _ghi(study: str, out: Path, x: Mapping[str, Any], nay: dt.date, tep_da_nop: Optional[Path],
         xac_nhan_ten: bool, lap_lai: bool, kem: Optional[Callable[[], None]]) -> List[str]:
    _don_tep_tam(out, study)
    d, loi = _so_hien_co(out, study, lap_lai)
    if d is None or loi:
        return loi
    # sổ chưa tin được thì không ghi gì lên trên: ghi tiếp rồi mới lấy lại từ bản sao là mất các dòng vừa ghi
    tho = d["su_kien"]
    cu, tt_cu, loi_cu = _tinh_chuoi(tho, nay)
    khac = _so_ban(out, study, d)
    if x.get("loai") == "sua_so" and (loi_cu or x.get("o") == "xac_nhan") and khac[:1] != [SO_MAT_BAM]:
        khac = []
    if khac:
        return [khac[0], *(["sổ bị sửa nhầm thì chạy --khoi-phuc-so"] if _con_ban_sao(out, study) else [])]
    x = {k: v for k, v in x.items() if v not in (None, "")}
    loai = x.get("loai")
    chup_lai = loai == "sua_so" and x.get("o") == "ban_chup"
    if tep_da_nop and not (loai in ("nop", "nop_lai") or chup_lai):
        return ["--tep-da-nop chỉ dùng khi ghi nop, nop_lai, hoặc sua_so với --o ban_chup"]
    if tep_da_nop and not Path(tep_da_nop).is_file():
        return [f"không có tệp {Path(tep_da_nop).name}: soát lại đường dẫn sau --tep-da-nop"]
    if chup_lai and not tep_da_nop:
        return ["sửa ban_chup thì đưa đúng tệp đã gửi bằng --tep-da-nop"]
    if loi_cu and loai != "sua_so":
        return ["sổ đang có lỗi, ghi sua_so trước: " + loi_cu[0]]
    chup: Optional[Tuple[Dict[str, Any], str, bytes]] = None
    # số của dấu luôn lớn hơn mọi dấu đã có: sau khi lập lại sổ, dấu mới không được đè lên dấu cũ
    so_dau = max([len(tho), *(int(t.split("_")[0]) for t in _dau_nop(out))]) + 1
    if chup_lai:
        cua = next((y["_tc"] for y in cu if y["_so"] == x.get("so_thu_tu")), "")
        chup = _chup(tep_da_nop, so_dau, True, _slug(cua))
        x["gia_tri"] = chup[0]
    if loai == "sua_so" and x.get("o") == "so_nhan_xet" and _chu(x.get("gia_tri")).isdigit():
        x["gia_tri"] = int(x["gia_tri"])
    if loai == "sua_so" and x.get("o") == "xac_nhan":
        so = x.get("so_thu_tu")
        if not isinstance(so, int) or not 0 < so <= len(tho):
            return ["không có dòng đó để xác nhận; lấy số sau dấu # ở Lịch sử"]
        x["gia_tri"] = _bam(tho[so - 1])
    con_moi, tt_moi, loi = _tinh_chuoi([*tho, x], nay)
    so = f"sự kiện {len(tho) + 1}: "
    # sổ có nhiều chỗ sai thì sửa từng chỗ: nhận dòng sửa nào làm bớt lỗi mà bản thân nó không sai
    if loi and not (loai == "sua_so" and len(loi) < len(loi_cu) and not any(y.startswith(so) for y in loi)):
        return [y[len(so):] if y.startswith(so) else y for y in loi] + _dong_con_dua(x, loi, cu) + _nguoc_thu_tu(
            tho, x, cu, nay)
    nhac: List[str] = []
    ve_noi_cu = tt_moi in TRONG_TAY_TAP_CHI and tt_cu not in TRONG_TAY_TAP_CHI and loai in (
        "sua_so", "khieu_nai", "quyet_dinh")
    if ve_noi_cu or loai == "sua_so" and x.get("o") == "ban_chup":
        # huỷ dòng rút là bài lại ở nơi cũ
        cu_nop = out / (_chu(_lan_nop_cuoi(con_moi).get("ban_chup")) or "khong_co")
        bai_do = Path(tep_da_nop) if tep_da_nop else cu_nop if cu_nop.is_file() else None
        # sua_so luôn kèm ly_do_chu: chỉ bài y hệt mới chặn, bài giống nhiều hay nơi cũ còn đăng thì nhắc
        trung_bai = _bai_o_de_tai_khac(out, bai_do, nay, da_xin=True, bam=_bam_dang_o(con_moi))
        if trung_bai and loai == "sua_so":
            return [trung_bai]
        trung_bai = trung_bai or _bai_o_de_tai_khac(out, bai_do, nay, bam=_bam_dang_o(con_moi))
        if trung_bai:  # thư đã tới thì phải ghi được, nhưng người cần biết ngay
            nhac.append(trung_bai)
    # chọn lại tạp chí, kiểm lại thể lệ trong cùng một ngày là việc thật, không phải ghi trùng
    dich_sua = next((y for y in cu if y["_so"] == x.get("so_thu_tu")), {}) if loai == "sua_so" else {}
    if loai == "doi_ten" or dich_sua.get("loai") == "doi_ten" and x.get("o") == "tap_chi":
        ten_x = _chu(x.get("tap_chi") if loai == "doi_ten" else x.get("gia_tri"))
        sai = _ten_moi_sai(out, ten_x, cu, xac_nhan_ten)
        if sai:
            return [sai]
    no = _huy_chua_ghi_lai({"su_kien": [*tho, x]})
    if loai == "nop" and (cu_hon := [(i, y) for i, y in no if _chu(y.get("ngay")) < _chu(x.get("ngay"))]):
        return ["chưa ghi được lần nộp này: các dòng đã huỷ trước ngày đó có thể là bài còn ở tạp chí khác",
                *_nhac_huy(cu_hon)]
    if no and loai in ("nop", "nop_lai"):
        nhac += _nhac_huy(no[:2])
    if loai == "nop" and _ban_sao_so(out, study):  # bản kia có thể giữ một lần nộp hay lá thư mà sổ này không có
        return _ban_sao_so(out, study)
    if loai == "rut" and x.get("cach_rut") not in CACH_RUT:
        return ["rút bài phải có văn bản: ghi thêm cach_rut, một trong: " + "; ".join(
            f"{k} ({v})" for k, v in CACH_RUT.items()) + ". Mới nói miệng, gọi điện hay định gửi thì chưa phải là đã "
            "rút: gửi thư rút trước, rồi ghi"]
    bc_rut = x.get("bang_chung") if loai == "rut" else x.get("gia_tri") if x.get("o") == "bang_chung" and next(
        (y for y in cu if y["_so"] == x.get("so_thu_tu")), {}).get("loai") == "rut" else ""
    if loai == "sua_so" and x.get("o") == "cach_rut" and x.get("gia_tri") not in CACH_RUT:
        return ["cach_rut phải là một trong: " + ", ".join(CACH_RUT)]
    if _rut_chua_xong(_chu(bc_rut)):
        return ["bằng chứng nói thư rút chưa gửi, hoặc chỉ nêu lời nói: đã gửi thật thì ghi bang_chung là thư nào, gửi "
                "ngày nào; chưa gửi thì bài vẫn ở tạp chí cũ, gửi thư rồi mới ghi"]
    con = _dau_con_lai(d)
    if loai in ("nop", "nop_lai", "xet_dau") and x.get("dau") and x["dau"] not in con:
        return ["không có dấu nào tên này đang chờ ghi lại; tên dấu nằm trong lời nhắc «sổ này được lập lại»"]
    if loai in ("nop", "nop_lai") and con and not x.get("dau"):
        noi = _slug(_chu(x.get("tap_chi")) if loai == "nop" else cu[-1]["_tc"])
        khop = next((t for t in con if _noi_cua_dau(t) == noi), "")
        if loai == "nop" and khop and any(_noi_cua_dau(t) != noi for t in con):
            # còn dấu của nơi khác: bài có thể đang ở nơi đó, nên phải nói rõ đây là ghi lại chứ không phải nộp mới
            return [f"đây là ghi lại lần nộp cũ thì thêm --dau {khop}; là lần nộp mới thì chưa được, vì còn dấu bài ở "
                    "nơi khác", *_con_dau_cu(d, lap_lai)]
        if khop:
            x["dau"] = khop
        elif loai == "nop":
            return _con_dau_cu(d, lap_lai)
    trung = next((y for y in cu if loai not in (*VIEC_CUA_SO, "bai_hoc", "chon_dich", "kiem_the_le") and all(
        y.get(k) == x.get(k) for k in ("loai", "ngay", "bang_chung", "ket_qua", "tap_chi"))), None)
    if trung:
        return [f"việc này đã ghi ở #{trung['_so']}; nếu là thư khác thì ghi bằng chứng khác"]
    if loai in ("nop", "kiem_the_le", "chon_dich") and not xac_nhan_ten:
        gan = _ten_gan_giong(out, _chu(x.get("tap_chi")))
        if gan:
            return [f"có phải «{gan}» không? Đúng thì gõ y tên đó; là tạp chí khác thì thêm --xac-nhan-ten"]
    if loai in ("nop", "nop_lai", "kiem_the_le"):
        tap_chi = _chu(x.get("tap_chi")) if loai != "nop_lai" else (_da_dung(cu) or [""])[-1]
        ban_cu, khong_chac = (None, "") if tep_da_nop or loai == "kiem_the_le" else _ban_cua_dong_da_huy(out, tho, x)
        if khong_chac:
            return [khong_chac]
        mat = [i for i, y in _dong_da_huy(tho, x)
               if y.get("ban_chup") and not (out / _chu(y["ban_chup"])).is_file()]
        if mat and not ban_cu and not tep_da_nop and loai != "kiem_the_le":
            nhac.append(f"bản chụp của dòng #{mat[-1]} đã huỷ không còn, máy chụp bài đang có trong thư mục: khác bài "
                        "đã gửi thì ghi sua_so --o ban_chup --tep-da-nop <tệp>")
        if ban_cu:
            tep_da_nop, x["ghi_lai_dong"] = ban_cu[1], ban_cu[0]
            nhac.append((f"dùng lại bản bài đã chụp ở #{ban_cu[0]}, dòng cùng ngày đã huỷ, nhưng bằng chứng ghi khác "
                         "dòng ấy hoặc bản chụp đã bị sửa nên chưa chắc là bài đã gửi; "
                         if ban_cu[2].get("ban_khong_chac") else
                         f"dùng lại đúng bản bài đã chụp ở #{ban_cu[0]}, dòng cùng ngày đã huỷ; ")
                        + "hôm đó gửi bản khác thì ghi sua_so --o ban_chup --tep-da-nop <tệp>")
        bai = Path(tep_da_nop) if tep_da_nop else bai_cho(out, study, tap_chi)
        if not tep_da_nop and bai.is_symlink():
            return [f"{bai.name} là liên kết trỏ đi nơi khác: chép bài thật vào thư mục đề tài, hoặc đưa --tep-da-nop"]
        if loai == "kiem_the_le":
            # ghi lại lần kiểm đã huỷ thì lần kiểm ấy vẫn là của bản bài hôm đó, dù nay bài đã sửa
            kiem_cu = [y for _, y in _dong_da_huy(tho, x) if y.get("bam_bai") and y.get("tap_chi") == x.get("tap_chi")]
            if kiem_cu:
                x["bam_bai"] = kiem_cu[-1]["bam_bai"]
            elif not bai.is_file():
                return [f"không có tệp bài {bai.name}: viết bài ở G7 trước rồi mới kiểm thể lệ"]
            elif _ngay_tep(bai) > LT.ngay(x["ngay"]):  # type: ignore[operator]
                return ["bài đã đổi sau ngày kiểm, kiểm lại bản hiện tại rồi báo"]
            else:
                x["bam_bai"] = hashlib.sha256(bai.read_bytes()).hexdigest()
        else:
            if not bai.is_file():
                nhac.append("không có tệp bài đúng ngôn ngữ để chụp, về sau người đối chiếu câu đã sửa; có tệp đã gửi "
                            "thì ghi sua_so --o ban_chup --tep-da-nop <tệp>")
            elif loai == "nop_lai" and tt_cu == "sua":
                con = kiem_phan_hoi(out, study, cu, bai)["loi"]
                if con:
                    nhac.append(f"đã nộp lại khi tệp trả lời còn {len(con)} chỗ chưa đạt: " + "; ".join(con[:5]))
            chup = _chup(bai if bai.is_file() else None, so_dau, bool(tep_da_nop), _slug(tap_chi))
            chup[0].update(ban_cu[2] if ban_cu else {})
            da_xin = loai == "nop_lai" or co_loi(x.get("ly_do_chu"))
            trung_bai = _bai_o_de_tai_khac(out, bai if chup[0] else None, nay, da_xin)
            if trung_bai:
                return [trung_bai]
            if loai == "nop":
                van = _bai_o_de_tai_khac(out, bai if chup[0] else None, nay) if da_xin else ""
                nhac += [f"đã ghi theo lý do người báo nêu, máy vẫn thấy {van}"] if van else []
                nhac += _cau_chua_so(out, nay)
            if chup[0] and not _chu_cua(bai.name, chup[2]).strip():
                nhac.append(f"máy không đọc được chữ trong tệp {bai.suffix or 'này'}, nên chưa so được bài có trùng "
                            "với bài của đề tài khác không: người tự kiểm")
            x.update(chup[0], dau_nop=chup[1])
    nhac += _nhac_khi_ghi(x, tt_cu, tt_moi, cu)
    if nhac:
        x["ghi_chu_may"] = " · ".join(nhac)
    x["ghi_luc"] = dt.datetime.now(GIO_VN).isoformat(timespec="seconds")
    if tho:
        x["bam_truoc"] = d.get("bam_cuoi") or ("" if _co_bam(d) else _bam(tho[-1]))
    p = tep_so(out, study)
    tam_chup = tam = None
    try:
        # bản chụp xuống đĩa trước dưới tên tạm, sổ sau, rồi mới đổi tên bản chụp: ngắt ở đâu cũng không có dấu nộp thừa
        if chup:
            (out / "BAI_DA_NOP").mkdir(exist_ok=True)
            tam_chup = _ghi_tep(out / "BAI_DA_NOP" / chup[1], chup[2])
        dau = {"dau_cu": d["dau_cu"]} if d.get("dau_cu") else {}
        so_moi = {"schema": SCHEMA, "study": study, **dau, "bam_cuoi": _bam(x), "su_kien": [*tho, x]}
        noi_so = (json.dumps(so_moi, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
        tam = _ghi_tep(p, noi_so)
        if kem:
            kem()
        os.replace(tam, p)
        if chup and tam_chup:
            giu, tam_chup = tam_chup, None  # sổ đã ghi: bản chụp chưa đổi tên được thì để đó, lần ghi sau đổi nốt
            with contextlib.suppress(OSError):
                os.replace(giu, out / "BAI_DA_NOP" / chup[1])
        with contextlib.suppress(OSError):
            _ghi_sao(out, study, noi_so, so_moi)
    finally:
        for t in (tam, tam_chup):
            if t:
                with contextlib.suppress(OSError):  # sổ đã ghi thì tệp tạm chưa xoá được không phải là ghi hỏng
                    t.unlink(missing_ok=True)
    return []


_THU = r"(?:thư|email|mail|đơn|công văn)"
_SE_GUI = r"(?:sẽ|định|dự kiến|chuẩn bị|đang|mai|tuần sau|tuần tới)"
_KHONG_PHAI_NGUOI_RUT = re.compile(  # «toà soạn chưa gửi xác nhận», «phí chưa gửi»: không nói về thư rút
    r"(?i)(?:toà soạn|tòa soạn|tạp chí|biên tập|thư ký|\bhọ|\bphí|tiền|biên lai)(?:\s+\S+){0,2}\s*$")
_DA_GUI_THU = re.compile(  # nói thẳng thư rút đã đi: «đã gửi thư rút…», «thư rút gửi 05/12», «email rút 05/12»
    rf"(?i)(?<!chưa )\bđã gửi (?:lại )?{_THU}(?! (?:nộp|ngỏ|trả lời|phản biện|hỏi|giục|nhắc|cảm ơn))"
    rf"|\b{_THU}(?: xin| đề nghị)? rút\b(?:(?!{_SE_GUI}|ký|soạn|viết|nháp)[^,;.]){{0,30}}?(?:\d|đã gửi)")


def _rut_chua_xong(bc: str) -> bool:
    """Bằng chứng tự nói ngược lời khai «đã rút bằng văn bản». Chỉ bắt câu nói thẳng; câu vòng vo vẫn lọt.
    Thứ tự có ý: nói «chưa gửi» thì chưa rút, dù trước đó có ngày hay có chữ «đã gửi» của việc khác."""
    bc = unicodedata.normalize("NFC", bc)

    def noi(mau: str) -> bool:
        return any(not _KHONG_PHAI_NGUOI_RUT.search(bc[:m.start()]) for m in re.finditer(r"(?i)\b" + mau, bc))
    if noi(r"chưa\s+(?:kịp\s+)?(?:gửi|ký|soạn|viết|bấm)\b(?!\s+(?:phí|tiền|thêm|bản|giấy|bài|lại|cho tạp chí khác"
           r"|(?:cho )?nơi khác))") or noi(r"(?:còn|để|bản|đang) nháp\b"):
        return True
    if _DA_GUI_THU.search(bc):
        return False
    return noi(rf"{_SE_GUI}\s+(?:gửi|soạn|viết)\b(?!\s+(?:phí|tiền|(?:cho |sang )?nơi))") or bool(
        re.search(r"(?i)miệng|điện thoại|gọi điện|\bzalo\b", bc)
        and not re.search(r"(?i)\bthư(?! ký)|mail|công văn|hệ thống|trang nộp", bc))


def _bam_dang_o(sk: Sequence[Mapping[str, Any]]) -> set:
    """Mã các bản bài đã gửi cho tạp chí đang giữ bài: lần nộp gần nhất và mọi bản nộp lại sau nó. Lần nộp ghi lại sau
    khi mất sổ thì mã của bài thật đã gửi nằm trong tên dấu, tệp bài hiện tại có thể đã sửa."""
    dau = max((i for i, y in enumerate(sk) if y["loai"] == "nop"), default=0)
    return {b[:12] for y in sk[dau:] if y["loai"] in ("nop", "nop_lai")
            for b in (_chu(y.get("bam_bai")), _chu(y.get("dau")).partition("_")[2]) if b}


def _chac_la_thu(d: Path) -> bool:
    """Đề tài thử của máy. Tên bắt đầu bằng «test-» chưa đủ: «test-hiv-cong-dong» là đề tài thật."""
    return bool(re.match(r"(?i)(zzcanary|pytest-)", d.name)) \
        or LT.doc_json(d / "study_meta.json").get("study_kind") == "synthetic_test"


def _la_ban_chep(goc: Path, d: Path, so: Mapping[str, Any]) -> bool:
    """Bản chép để dành: sổ thật nằm ở thư mục mang đúng mã và có đủ mọi dòng của bản này. Thư mục đúng mã mà không có
    sổ đó (đổi tên rồi dựng lại thư mục cũ) thì bản này mới là sổ thật."""
    ma = _chu(so.get("study"))
    if not ma or Path(ma).name != ma or goc / ma == d:
        return False
    kia = _so_bat_ky(goc / ma)
    return kia.get("study") == ma and {_bam(x) for x in so["su_kien"]} <= {_bam(x) for x in kia["su_kien"]}


def _chua_so_duoc(out: Path, nay: Optional[dt.date]) -> List[str]:
    """Đề tài khác đang có bài ở tạp chí mà bản đã nộp không có hoặc máy không đọc được chữ, nên không so trùng được."""
    ra = []
    for d in sorted({p.parent for p in out.parent.glob("*/VONG_TAP_CHI_*.json")} - {out}):
        if d.is_symlink() or _chac_la_thu(d):
            continue
        sk, tt, _ = doc_so(d, d.name, nay)
        if tt in TRONG_TAY_TAP_CHI and sk:
            nop = d / (_chu(_lan_nop_cuoi(sk).get("ban_chup")) or "khong_co")
            if not nop.is_file() or not _chu_cua(nop.name, nop.read_bytes()).strip():
                ra.append(_gon(d.name))
    return ra


def _cau_chua_so(out: Path, nay: Optional[dt.date]) -> List[str]:
    chua = _chua_so_duoc(out, nay)
    return ["chưa so được với bài đang ở tạp chí của đề tài " + ", ".join(chua[:3])
            + (f" và {len(chua) - 3} đề tài nữa" if chua[3:] else "")
            + ": đề tài đó không giữ bản bài máy đọc được chữ"] if chua else []


def _bai_o_de_tai_khac(out: Path, bai: Optional[Path], nay: Optional[dt.date], da_xin: bool = False,
                       bam: Iterable[str] = ()) -> str:
    """Bài này đang ở một tạp chí theo mã đề tài khác. Bài y hệt nhận bằng mã băm; bài sửa ít hay lưu dạng khác thì nhận
    bằng phần chữ chung. `da_xin`: người ghi đã nêu lý do (toà soạn mới đồng ý, hay đây là hai bài khác nhau)."""
    goc, net = out.parent, _net(bai) if bai else frozenset()
    bam = {*bam, *([hashlib.sha256(bai.read_bytes()).hexdigest()[:12]] if bai else [])}
    ten_tep = ("VONG_TAP_CHI_*.json", ".VONG_TAP_CHI_*.ban-sao", "BAI_DA_NOP")
    kia = sorted({p.parent for t in ("*/", "*/*/") for k in ten_tep for p in goc.glob(t + k)} - {out}) if bam else []
    for d in kia:
        if d.is_symlink() or d.parent != goc and d.parent.is_symlink() or _chac_la_thu(d):
            continue
        ten, dau = _gon(d.relative_to(goc).as_posix()), _dau_nop(d)
        try:
            giong = {t: _giong(net, _net(d / "BAI_DA_NOP" / t)) for t in dau} if net else {}
            cua_bai = bam | {t.split("_")[1] for t, g in giong.items() if g >= GIONG}
            chu = " ".join([*dau, *(p.read_text(encoding="utf-8", errors="replace") for p in _tep_so_trong(d))])
        except OSError as exc:
            return (f"không đọc được sổ hay bài đã nộp của đề tài {ten} ({type(exc).__name__}) nên chưa biết có trùng "
                    "bài không: đợi OneDrive tải xong rồi chạy lại")
        if not any(b in chu for b in cua_bai):
            continue  # đọc lướt trước: nhiều đề tài thì không tính lại sổ nào không dính tới bài này
        so = _so_bat_ky(d)
        if _la_ban_chep(goc, d, so):
            continue
        if so.get("study") == d.name:
            sk, tt, _ = doc_so(d, d.name, nay)
        elif so:
            sk, tt, loi = _tinh_chuoi(so["su_kien"], (nay or hom_nay()) + dt.timedelta(days=1))
            tt = "hong" if loi or _dau_la(dau, _dau_trong_so(so)) else tt
        elif not _dau_la(dau, set().union(*(_dau_trong_so(_so_bat_ky(k)) for k in (out, *kia)))):
            continue  # chỉ là bản cất của BAI_DA_NOP: mọi dấu trong đó đã có trong một sổ khác, xét ở sổ đó
        else:
            sk, tt = [], "hong"
        if tt == "hong":
            return (f"thư mục {ten} có đúng bài này đã nộp mà sổ đang mất hoặc hỏng: mở đề tài đó, làm theo lời máy để "
                    "lấy lại sổ trước (thường là --khoi-phuc-so)" + (
                        "; chỉ là bản cất thì chuyển thư mục đó ra ngoài exports" if not so else ""))
        if any(b in t for t in _dau_con_lai(so) for b in cua_bai):
            return (f"đề tài {ten} lập lại sổ mà chưa ghi lại lần nộp đúng bài này, chưa biết bài còn ở tạp chí nào "
                    "không: ghi nốt ở đề tài đó trước")
        y_het = bam & _bam_dang_o(sk)
        giong_nhat = max((g for t, g in giong.items() if t.split("_")[1] in _bam_dang_o(sk)), default=0.0)
        if tt in (*TRONG_TAY_TAP_CHI, "dang", "co_loi") and (y_het or not da_xin and cua_bai & _bam_dang_o(sk)):
            return (f"đúng bài này đang ở «{_gon(sk[-1]['_tc'])}» theo đề tài {ten}: không nộp hai nơi; đề tài kia ghi "
                    "nhầm thì sửa sổ đề tài đó trước" if y_het else
                    f"bài này giống {giong_nhat:.0%} bài đang ở «{_gon(sk[-1]['_tc'])}» theo đề tài {ten}: là "
                    "một bài thì không nộp hai nơi; thật là hai bài khác nhau thì nêu rõ khác ở đâu trong ly_do_chu")
        if sk and sk[-1]["_con_dang"] and not da_xin:
            return (f"«{_gon(sk[-1]['_con_dang'][0])}» còn đăng bài này dù đã rút (theo đề tài {ten}): chỉ nộp nơi mới "
                    "khi toà soạn mới đã biết và đồng ý, ghi điều đó vào ly_do_chu")
    return ""


def _nhac_khi_ghi(x: Mapping[str, Any], tt_cu: str, tt_moi: str, cu: Sequence[Mapping[str, Any]]) -> List[str]:
    """Điều hợp lệ nhưng người cần biết ngay lúc ghi. Chỉ nhắc, không chặn."""
    loai, ra = x.get("loai"), []
    cung = [y["_so"] for y in cu if y.get("ngay") == x.get("ngay") and y["loai"] not in ("chon_dich", "kiem_the_le")]
    if cung and loai not in (*VIEC_CUA_SO, "chon_dich", "kiem_the_le", "bai_hoc"):
        ra.append(f"cùng ngày với dòng #{cung[-1]}, máy hiểu là việc này xảy ra sau; xảy ra trước thì huỷ "
                  f"#{cung[-1]} và dòng này, rồi ghi lại theo đúng thứ tự")
    if loai == "nop" and any(y["loai"] == "rut" and y["_truoc"] in ("dang", "co_loi") for y in cu):
        ra.append("bài trước đã bị rút sau khi đăng: chỉ nộp khi lỗi đã sửa, và nói rõ việc này với toà soạn mới")
    if tt_moi == "dang_trai_y":
        ra.append("bài đã rút mà vẫn bị đăng: gửi thư yêu cầu gỡ, giữ bằng chứng; chưa gỡ được thì chỉ nộp nơi mới khi "
                  "toà soạn mới đã biết và đồng ý")
    if loai == "noi_cu_dang":
        ra.append("báo ngay cho toà soạn đang giữ bài, gửi thư yêu cầu nơi cũ gỡ")
    if loai == "phat_hien_loi":
        ra.append("báo tạp chí ngay, đừng đợi mọi tác giả đồng ý; nêu ai chưa đồng ý")
    if loai == "khieu_nai":
        qd = next((y for y in reversed(cu) if y["loai"] == "quyet_dinh"), None)
        nop = max((i for i, y in enumerate(cu) if y["loai"] == "nop"), default=0)
        if any(y["loai"] == "khieu_nai" for y in cu[nop:]):
            ra.append("đã khiếu nại ở tạp chí này một lần: nhiều nhà xuất bản chỉ nhận một lần")
        if qd and qd.get("ket_qua") == "tu_choi_ngay":
            ra.append("bài bị từ chối trước phản biện: nhiều nhà xuất bản (như Elsevier) không xét khiếu nại loại này")
        if qd and qd.get("ly_do") in ("chua_du_moi", "pham_vi"):
            ra.append("khiếu nại vì độ mới hoặc phạm vi thường không được xét; căn cứ mạnh là sai dữ kiện, xung đột "
                      "lợi ích")
        if qd and (LT.ngay(x["ngay"]) - LT.ngay(qd["ngay"])).days > 30:  # type: ignore[operator]
            ra.append("đã quá 30 ngày từ quyết định: xem hạn khiếu nại của đúng tạp chí trước khi gửi")
    return ra


def dat_dich(study: str, out: Path, ten: str, nguoi: str, nay: Optional[dt.date] = None,
             xac_nhan_ten: bool = False, ngay: str = "", lap_lai: bool = False) -> List[str]:
    """Ghi tạp chí BÁC SĨ đã chọn vào hồ sơ (G7, G9) và vào sổ. Không sinh lại bài hay gói nộp.
    Hồ sơ đổi trước, sổ sau: hồ sơ không ghi được thì sổ cũng không ghi, chạy lại đúng lệnh là xong."""
    nay = nay or hom_nay()
    p = Path(out) / "study_meta.json"
    if not p.is_file():
        return ["thư mục này chưa có study_meta.json: soát lại mã đề tài, hoặc mở đề tài ở G0 trước"]
    if not isinstance(LT.doc_json(p).get("gate_params", {}), dict) or not LT.doc_json(p):
        return ["không đọc được study_meta.json, hoặc gate_params sai khuôn: soát dấu phẩy, ngoặc, nháy của tệp"]

    def ghim() -> None:
        meta = LT.doc_json(p)  # đọc lại lúc đã giữ khoá: trong lúc đợi, hồ sơ có thể đã đổi
        if not meta:
            raise OSError("không đọc được study_meta.json")
        gp = meta.setdefault("gate_params", {})
        for g in ("G7", "G9"):
            gp[g] = {**(gp[g] if isinstance(gp.get(g), dict) else {}), "target_journal": ten}
        tam = _ghi_tep(p, (json.dumps(meta, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
        try:
            os.replace(tam, p)
        finally:
            tam.unlink(missing_ok=True)

    return ghi(study, out, {"loai": "chon_dich", "tap_chi": ten, "ngay": ngay or nay.isoformat(), "nguoi": nguoi},
               nay, xac_nhan_ten=xac_nhan_ten, lap_lai=lap_lai, kem=ghim)


# ───────────────────────────── trả lời phản biện
def _phang(t: str) -> str:
    t = unicodedata.normalize("NFC", t).replace("’", "'").replace("“", '"').replace("”", '"')
    return " ".join(re.sub(r"[*_`#>|]", " ", t).split()).casefold()


def _doi_ket_cuc(t: str) -> str:
    """Câu có vẻ nhận đổi kết cục chính. Chỉ xét từ phủ định đứng sát trước chỗ đổi. Chỉ để nhắc: câu viết vòng vo vẫn
    có thể lọt, câu vô hại vẫn có thể bị nêu."""
    for cau in re.split(r"(?<=[.;!?])\s+|\n", unicodedata.normalize("NFC", t)):
        for m in _DOI_KET_CUC.finditer(cau):
            if not _PHU_DINH.search(cau[:m.start()]) and not re.search(r"(?i)\b(?:not|never|không|chưa)\b|n't\b", m[0]):
                return m[0]
    return ""


def tep_phan_hoi(out: Path, study: str, vong: int) -> Path:
    return Path(out) / f"PHAN_HOI_{study}_V{vong}.json"


def _lan_nop_cuoi(su_kien: Sequence[Mapping[str, Any]]) -> Mapping[str, Any]:
    return next((y for y in reversed(su_kien) if y.get("loai") in ("nop", "nop_lai")), {})


def _chu_cua(ten: str, noi: bytes) -> str:
    """Chữ của tệp bài .md hoặc .docx; loại khác thì rỗng."""
    ma = "utf-16" if noi[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8-sig"
    return _chu_docx(noi) if ten.casefold().endswith(".docx") else noi.decode(ma, errors="replace") \
        if ten.casefold().endswith(".md") else ""


@functools.lru_cache(maxsize=512)
def _net_chu(p: Path, _co: int, _luc: int) -> frozenset:
    """Nét của phần chữ: 256 mã nhỏ nhất trong mọi cụm ba từ. Hai bài so nét với nhau thì biết giống bao nhiêu phần,
    bất kể lưu .md hay .docx, có hình, số mũ, hay đã sửa vài chỗ. Bài dưới 30 cụm từ thì rỗng: không đủ để so."""
    import zlib  # noqa: PLC0415

    chu = _chu_cua(p.name, p.read_bytes())
    chu = re.sub(r"!\[[^\]]*\]\([^)]*\)|<!--.*?-->", " ", chu, flags=re.DOTALL)
    tu = re.findall(r"[^\W\d_]+", unicodedata.normalize("NFKC", chu).casefold())
    cum = {zlib.crc32(" ".join(tu[k:k + 3]).encode()) for k in range(len(tu) - 2)}
    return frozenset(sorted(cum)[:256]) if len(cum) >= 30 else frozenset()


def _net(p: Path) -> frozenset:
    t = p.stat()
    return _net_chu(p, t.st_size, t.st_mtime_ns)


def _giong(a: frozenset, b: frozenset) -> float:
    """Phần cụm từ chung của hai bài, 0 đến 1, ước từ hai nét."""
    chung = sorted(a | b)[:256]
    return sum(x in a and x in b for x in chung) / len(chung) if a and b else 0.0


def _ban_chup_hong(out: Path, sk: Sequence[Mapping[str, Any]]) -> bool:
    """Có ghi bản chụp mà tệp mất, hoặc đã bị sửa."""
    x = _lan_nop_cuoi(sk)
    p = out / _chu(x.get("ban_chup"))
    return bool(x.get("ban_chup")) and (
        not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest() != x.get("bam_bai"))


def _ban_da_nop(out: Path, su_kien: Sequence[Mapping[str, Any]]) -> Tuple[Optional[str], str]:
    """(chữ của bài đã nộp gần nhất, lý do không so được). Bản chụp bị sửa hoặc không chắc thì không đem ra so."""
    x = _lan_nop_cuoi(su_kien)
    p = Path(out) / _chu(x.get("ban_chup")) if x.get("ban_chup") else None
    if p is None or not p.is_file():
        return None, "không có bản chụp bài đã nộp"
    noi = p.read_bytes()
    if hashlib.sha256(noi).hexdigest() != x.get("bam_bai"):
        return None, "bản chụp bài đã nộp đã bị sửa"
    if x.get("ban_khong_chac") and not x.get("nguoi_dua_tep"):
        return None, "bản chụp lấy lại từ dòng cùng ngày đã huỷ, không chắc là bài đã gửi"
    if not x.get("nguoi_dua_tep"):  # máy tự chụp: tính lại theo ngày và tạp chí ĐANG ghi trong sổ, vì hai ô đó sửa được
        if _chu(x.get("ngay_tep")) > _chu(x.get("ngay")):
            return None, "bài đã sửa sau ngày nộp nên bản chụp không chắc là bài đã gửi"
        if ("_EN_" in bai_cho(out, "x", (_da_dung(su_kien) or [""])[-1]).name) != (x.get("ngon_ngu") == "en"):
            return None, "bản chụp khác ngôn ngữ với tạp chí đã nộp"
    van = _chu_cua(p.name, noi)
    return (_phang(van), "") if van.strip() else (None, f"không đọc được chữ của tệp {p.suffix} đã nộp")


def _vong_sua(su_kien: Sequence[Mapping[str, Any]]) -> Tuple[int, List[Mapping[str, Any]]]:
    """(số vòng đang sửa, các thư yêu cầu sửa của vòng đó). Thư thứ hai tới khi chưa nộp lại thì vẫn là vòng ấy."""
    vong, thu, tt = 1, [], "chua"
    for x in su_kien:
        sau = _trang_thai_sau(x, tt)
        if tt == "sua" and sau != "sua":
            vong, thu = vong + 1, []
        if x["loai"] == "quyet_dinh" and sau == "sua":
            thu.append(x)
        tt = sau
    return vong, thu


def _han_sua(su_kien: Sequence[Mapping[str, Any]]) -> str:
    """Hạn sửa đang có hiệu lực: hạn được nêu gần nhất trong vòng đang sửa, dù thư sau không nhắc lại hạn."""
    han, tt = "", "chua"
    for x in su_kien:
        sau = _trang_thai_sau(x, tt)
        han = "" if sau != "sua" else _chu(x.get("han_sua")) or (han if tt == "sua" else "")
        tt = sau
    return han


def kiem_phan_hoi(out: Path, study: str, su_kien: Sequence[Mapping[str, Any]], bai_gui: Optional[Path] = None
                  ) -> Dict[str, Any]:
    """Soát tệp trả lời của vòng đang sửa: đủ nhận xét, câu hứa sửa có thật, việc của cổng nào làm ở cổng đó. `loi` phải
    hết mới nên nộp lại; `nhac` là điều máy không chắc, người xem. `bai_gui`: đúng tệp gửi đi khi khác tệp của hệ."""
    out = Path(out)
    vong, thu = _vong_sua(su_kien)
    tep = tep_phan_hoi(out, study, vong)
    ket: Dict[str, Any] = {"tep": tep.name, "loi": [], "nhac": [], "ve_cong": {}, "so": 0,
                           "can": sum(x["so_nhan_xet"] for x in thu)}
    loi, nx = ket["loi"], LT.ds_dict(LT.doc_json(tep).get("nhan_xet"))
    if tep.is_symlink():
        loi.append(f"{tep.name} là liên kết trỏ đi nơi khác: chép tệp thật vào thư mục đề tài")
        return ket
    if tep.is_file() and not LT.doc_json(tep):
        loi.append(f"{tep.name} có đó nhưng sai khuôn JSON, máy không đọc được: soát dấu phẩy, ngoặc, nháy")
        return ket
    if not nx:
        loi.append(f"chưa có {tep.name}, hoặc tệp chưa có nhận xét nào")
        return ket
    ket["so"] = len(nx)
    if len(nx) != ket["can"]:
        loi.append(f"thư của tạp chí có {ket['can']} nhận xét, tệp trả lời có {len(nx)}: trả lời "
                   "đủ từng nhận xét; đếm nhầm thì sửa so_nhan_xet bằng sua_so")
    bai = bai_gui or bai_cho(out, study, (_da_dung(su_kien) or [""])[-1])
    if not bai.is_file():
        loi.append(f"không có {bai.name} để đối chiếu")
    moi = _phang(_chu_cua(bai.name, bai.read_bytes())) if bai.is_file() else ""
    truoc = _lan_nop_cuoi(su_kien)
    # nộp và sửa trong cùng một ngày thì ngày của tệp không nói được bản chụp là trước hay sau khi sửa
    cung_ngay = not truoc.get("nguoi_dua_tep") and _chu(truoc.get("ngay_tep")) == _chu(truoc.get("ngay"))
    cu, ly = _ban_da_nop(out, su_kien)
    if cu is None:
        ket["nhac"].append(f"{ly}: máy chỉ kiểm câu mới có trong bài, người đối chiếu với bản đã gửi")
    da_gap: set = set()
    for i, x in enumerate(nx, 1):
        ma = _chu(x.get("ma")) or f"dòng {i}"
        if not LT.co_ma(x.get("ma")) or ma in da_gap:
            loi.append(f"{ma}: thiếu mã hoặc mã trùng, mỗi nhận xét một mã riêng như R1.1")
        da_gap.add(ma)
        loi += [f"{ma}: thiếu {k}" for k in ("nguyen_van", "tra_loi") if not co_loi(x.get(k))]
        cong = NOI_SUA.get(_chu(x.get("loai")))
        if cong is None:
            loi.append(f"{ma}: loai phải là một trong {', '.join(NOI_SUA)}")
        noi_khac = moi + " " + _phang(_chu(x.get("nguyen_van")) + " " + _chu(x.get("can_cu")))
        la = [n for n in dict.fromkeys(re.findall(r"\d+(?:[.,]\d+)?", _chu(x.get("tra_loi"))))
              if len(n) > 1 and not re.search(rf"(?<![\d.,]){re.escape(n)}(?![\d]|[.,]\d)", noi_khac)]
        if la:
            ket["nhac"].append(f"{ma}: số {', '.join(la[:4])} trong câu trả lời không thấy trong bài")
        hua = _DA_LAM.search(_chu(x.get("tra_loi")))
        if hua and (x.get("dong_y") is False or co_loi(x.get("khong_can_sua"))):
            ket["nhac"].append(f"{ma}: câu trả lời nói đã làm («{hua[0]}») mà mục này khai không sửa gì: đọc lại, "
                f"việc đó có thật thì khai câu mới hoặc tệp đã sửa")
        if x.get("dong_y") is False:
            if not co_loi(x.get("can_cu")) and not LT.co_ma(x.get("can_cu")):
                loi.append(f"{ma}: không đồng ý thì phải có căn cứ (PMID, DOI, số liệu, đề cương đã duyệt, nhận xét "
                           "ngược lại của phản biện khác)")
            elif not LT.co_ma(x.get("can_cu")):
                ket["nhac"].append(f"{ma}: căn cứ không đồng ý là lời văn, máy không kiểm được: người đọc tự xét")
            continue
        doi = _doi_ket_cuc(" . ".join(_chu(x.get(k)) for k in ("tra_loi", "cau_moi", "da_lam_lai")))
        if doi:
            ket["nhac"].append(f"{ma}: có vẻ đồng ý đổi kết cục chính («{_gon(doi)}»): không đổi sau khi đã "
                               "có số liệu, kể cả khi phản biện yêu cầu; báo cáo thêm ở phụ lục, ghi là ngoài kế "
                               "hoạch")
        if x.get("dong_y") is not True:
            loi.append(f"{ma}: dong_y phải là true hoặc false")
            continue
        if co_loi(x.get("khong_can_sua")):
            continue
        if cong and cong != "G7":
            ket["ve_cong"].setdefault(cong, []).append(ma)
        them, bo = (_phang(x[k]) if co_loi(x.get(k)) else "" for k in ("cau_moi", "cau_da_bo"))
        tep_sua = _chu(x.get("tep_sua")).strip() if LT.co(x.get("tep_sua")) else ""
        if tep_sua and not ((out / tep_sua).is_file() and (out / tep_sua).resolve().is_relative_to(out.resolve())):
            loi.append(f"{ma}: không có tệp {tep_sua} trong thư mục đề tài: để tệp vào đó hoặc sửa tên")
        elif tep_sua and re.match(r"(?i)study_meta|VONG_TAP_CHI|PHAN_HOI|approval_ledger|G\d+_checkpoint",
                                  Path(tep_sua).name):
            loi.append(f"{ma}: {tep_sua} là tệp quản lý của hệ, không phải phụ lục, hình hay bảng gửi tạp chí")
        elif tep_sua and (out / tep_sua).resolve() == bai.resolve():
            loi.append(f"{ma}: tep_sua là chính bài báo; sửa trong bài thì ghi câu mới hoặc câu đã bỏ")
        elif tep_sua and _ngay_tep(out / tep_sua).isoformat() < _chu(truoc.get("ngay")):
            ket["nhac"].append(f"{ma}: {tep_sua} không đổi từ trước ngày nộp, xem lại đã sửa thật chưa")
        if not (them or bo or tep_sua):
            loi.append(f"{ma}: đồng ý sửa mà không ghi câu mới, câu đã bỏ, tệp đã sửa, hoặc lý do không cần sửa")
        if any(c and len(c) < CAU_NGAN for c in (them, bo)):
            loi.append(f"{ma}: câu chép quá ngắn, chép cả câu hoặc cả dòng của bảng")
            continue
        if them and them not in moi:
            loi.append(f"{ma}: câu mới không tìm thấy trong bài hiện tại: sửa bài trước, rồi chép đúng câu trong bài")
        elif them and cu is not None and them in cu:
            (ket["nhac"] if cung_ngay else loi).append(f"{ma}: câu ghi là mới đã có sẵn trong bản đã nộp" + (
                " (nộp và sửa cùng ngày nên bản chụp không chắc)" if cung_ngay else ""))
        if bo and bo in moi:
            loi.append(f"{ma}: câu ghi là đã bỏ vẫn còn trong bài: bỏ câu đó khỏi bài, hoặc sửa lời trả lời")
        elif bo and cu is not None and bo not in cu:
            (ket["nhac"] if cung_ngay else loi).append(f"{ma}: câu ghi là đã bỏ không có trong bản đã nộp")
        mat = [t for t in re.findall(r"[\w.-]+\.(?:csv|md|docx|json|xlsx|sav|pdf|txt|html|png|spv|sps)\b",
                                     _chu(x.get("da_lam_lai"))) if not any(out.rglob(t))]
        if mat:
            ket["nhac"].append(f"{ma}: da_lam_lai nêu {', '.join(mat[:3])} mà không thấy tệp đó trong thư mục đề tài")
        if cong in CONG_BI_KHOA and not (LT.co(x.get("da_lam_lai")) and not _O_MAU.fullmatch(_chu(x["da_lam_lai"]))):
            loi.append(f"{ma}: việc thuộc {cong}, làm lại ở {cong} rồi ghi da_lam_lai; phân tích thêm sau khi có "
                       "số liệu phải nêu rõ là ngoài kế hoạch")
    return ket


# ───────────────────────────── khâu hiện tại
def _da_khoa_het(study: str, out: Path) -> Tuple[bool, str]:
    import buoc_dang_mo as BD  # noqa: PLC0415

    kq = BD.phan_tich(study, Path(out))
    mo = [r.get("gate") for r in kq.get("cong") or [] if r.get("da_khoa") is not True]
    return bool(kq.get("cong")) and not mo, ", ".join(str(g) for g in mo)


def _da_dung(su_kien: Sequence[Mapping[str, Any]]) -> List[str]:
    """Các tạp chí đã nộp, nơi nộp gần nhất đứng cuối: được mời nộp lại nơi cũ thì nơi cũ mới là nơi hiện tại."""
    ten = [str(x["tap_chi"]) for x in su_kien if x.get("loai") == "nop"]
    return list(dict.fromkeys(reversed(ten)))[::-1]


def _da_kiem_tay(su_kien: Sequence[Mapping[str, Any]], ten: str, bai: Path, nay: dt.date) -> bool:
    """Người đã tự đối chiếu ĐÚNG bài này với thể lệ của ĐÚNG tạp chí này, chưa quá hạn."""
    bam = hashlib.sha256(bai.read_bytes()).hexdigest()
    return any(x.get("loai") == "kiem_the_le" and x.get("bam_bai") == bam and _ten_goc(x["tap_chi"]) == _ten_goc(ten)
               and (nay - LT.ngay(x["ngay"])).days <= LT.HAN_NGAY for x in su_kien)  # type: ignore[operator]


def _gui_nguyen_bai(su_kien: Sequence[Mapping[str, Any]], bai: Path) -> str:
    """Lý do bị từ chối gần nhất khi bài định gửi giống hệt bài đã bị từ chối; lệch phạm vi thì gửi nguyên là hợp lệ."""
    nop = _lan_nop_cuoi(su_kien)
    qd = next((x for x in reversed(su_kien) if x.get("loai") == "quyet_dinh"), {})
    if qd.get("ket_qua") not in KET_THUC or qd.get("ly_do") == "pham_vi" \
            or nop.get("bam_bai") != hashlib.sha256(bai.read_bytes()).hexdigest():
        return ""
    return LY_DO[qd["ly_do"]][0]


def _da_dong(su_kien: Sequence[Mapping[str, Any]]) -> List[str]:
    """Tạp chí không quay lại được: đã kết thúc ở đó, trừ khi họ mời nộp lại như bài mới, hoặc bài đăng ở đó đã rút vì
    lỗi và sẽ đăng lại bản sửa. Tạp chí đổi tên thì mọi tên của nó cùng một tình trạng."""
    cuoi: Dict[str, str] = {}
    ten: Dict[str, List[str]] = {}
    for x in su_kien:
        g = x.get("_goc")
        if x.get("loai") in ("nop", "doi_ten"):
            ten.setdefault(g, []).append(str(x["tap_chi"]))
        if x.get("loai") == "nop":
            cuoi[g] = ""
        elif x.get("loai") == "quyet_dinh":
            cuoi[g] = _chu(x.get("ket_qua"))
        elif x.get("loai") == "rut" and x.get("_truoc") in ("dang", "co_loi"):
            cuoi[g] = "thu_hoi"  # rút bài đã đăng vì lỗi rồi đăng lại bản sửa ở chính nơi đó là lối hợp lệ (ICMJE)
    return [t for g, kq in cuoi.items() if kq not in ("tu_choi_moi_nop_lai", "thu_hoi") for t in dict.fromkeys(ten[g])]


@functools.lru_cache(maxsize=4096)
def _ten_goc_theo(ten: str, danh_muc: Path, _luc: int) -> str:
    return LT.ten_gon((LT.tim_tap_chi(LT.doc_json(danh_muc).get("tap_chi"), ten) or {"ten": ten}).get("ten"))


def _ten_goc(ten: str) -> str:
    """Tên chuẩn theo danh mục. Nhớ kết quả tới khi tệp danh mục đổi: một sổ dài hỏi cùng một tên hàng nghìn lần."""
    return _ten_goc_theo(ten, LT.DANH_MUC, LT.DANH_MUC.stat().st_mtime_ns if LT.DANH_MUC.is_file() else 0)


def _chon_dich_lech(d: Optional[Mapping[str, Any]], ho_so: str) -> Optional[str]:
    """Dòng chọn đích đã bị sửa hoặc huỷ thì hồ sơ không tự đổi theo: tên sổ đang ghi («» khi đã huỷ hết), None khi khớp
    hoặc khi không ai sửa dòng nào kể từ lần nộp gần nhất."""
    ap = [(i, y) for i, y in (_ap_sua(d["su_kien"])[0] if d else []) if isinstance(y, dict)]
    nop = max((i for i, y in ap if y.get("loai") == "nop" and not y.get("_da_huy")), default=0)
    chon = [y for i, y in ap if y.get("loai") == "chon_dich" and i > nop]
    if not chon or not (chon[-1].get("_da_huy") or chon[-1].get("_sua")):
        return None
    ten = next((_chu(y.get("tap_chi")) for y in reversed(chon) if not y.get("_da_huy")), "")
    return None if ten and _ten_goc(ten) == _ten_goc(ho_so) else ten


def _truoc_khi_nop(study: str, out: Path, su_kien: Sequence[Mapping[str, Any]], nay: dt.date,
                   da_khoa: Callable[[str, Path], Tuple[bool, str]]) -> Dict[str, Any]:
    """Khâu 1–4. Đọc lại hồ sơ mỗi lần: đổi tạp chí thì khâu 2, 3 tự mở lại."""
    import the_le_tap_chi as TL  # noqa: PLC0415
    import thu_gui_tap_chi as TG  # noqa: PLC0415

    meta = LT.doc_json(out / "study_meta.json")
    if not meta and (out / "study_meta.json").exists():
        return {"khau": 0, "ai": AGENT, "viec": "không đọc được study_meta.json, sửa hồ sơ trước khi làm tiếp",
                "chi_tiet": ["tệp phải là JSON, mã UTF-8 không có BOM; khôi phục từ bản sao nếu hỏng"]}
    cb = LT._khoi(meta, "CONG_BO")
    dich = TL.tap_chi_dich(out)
    ds = [x for x in LT.ds_dict(cb.get("tap_chi")) if LT.co(x.get("ten"))]
    chinh = next((str(x["ten"]) for x in ds if x.get("vai") == "chinh"), "")
    da_dung = _da_dung(su_kien)
    het = {_ten_goc(t) for t in _da_dong(su_kien)}
    con = [str(x["ten"]) for x in ds if _ten_goc(str(x["ten"])) not in het]
    khai = _chu(cb.get("muc_tieu")).strip().upper()
    if not dich and not chinh:
        if khai in LT.KHONG_NHAM and not ((out / f"G9_A10_AUTHOR_INTEGRITY_{study}.md").is_file()
                                          and da_khoa(study, out)[0]):
            return {"khau": 0, "ai": XONG, "viec": "đề tài khai không nhắm tạp chí quốc tế và chưa chọn tạp chí nào"}
        if khai in LT.KHONG_NHAM:  # không nhắm quốc tế không có nghĩa là không đăng
            return {"khau": 1, "ai": NGUOI, "viec": "mọi cổng đã khoá mà chưa chọn nơi đăng: chọn một tạp chí trong "
                    "nước, hoặc báo dừng công bố", "lenh": lenh_ghi(study, "dung")}
        hoi = f"chọn tạp chí {khai}: một tạp chí chính và hai dự phòng" if khai in LT.HANG_NHAN else \
            "chọn đích: Q1, Q2 hay không nhắm tạp chí quốc tế; rồi một tạp chí chính và hai dự phòng"
        return {"khau": 1, "ai": NGUOI, "viec": hoi, "lenh": ["lo_trinh_cong_bo.py", "--tap-chi"]}
    ten = dich or chinh
    lech = _chon_dich_lech(_doc_ca(out, study), ten)
    if lech is not None:
        return {"khau": 1, "ai": NGUOI, "tap_chi": lech or ten,
                "viec": f"sổ ghi bác sĩ chọn «{lech}» mà hồ sơ còn ghi «{ten}»: chạy lệnh dưới để hai nơi khớp nhau"
                if lech else f"lựa chọn tạp chí trong sổ đã huỷ mà hồ sơ còn ghi «{ten}»: bác sĩ chọn "
                "lại, hoặc giữ tên ấy",
                "lenh": lenh_ghi(study, "chon_dich", tap_chi=lech or "")}
    if khai not in LT.KHONG_NHAM and khai not in LT.HANG_NHAN and TG.ngon_ngu(ten) == "en":
        return {"khau": 1, "ai": NGUOI, "tap_chi": ten, "viec": f"nói rõ đích của bài: Q1, Q2 hay không nhắm hạng nào; "
                f"đang ghi «{ten}» mà chưa khai đích nên máy chưa kiểm được hạng",
                "chi_tiet": ["agent ghi vào gate_params.CONG_BO.muc_tieu một trong: Q1, Q2, KHONG"],
                "lenh": ["lo_trinh_cong_bo.py", "--study", study]}
    if _ten_goc(ten) in het:
        goi_y = "; dự phòng chưa dùng: " + ", ".join(con) if con else "; không còn dự phòng nào, chọn thêm tạp chí"
        return {"khau": 1, "ai": NGUOI, "tap_chi": ten,
                "viec": f"«{ten}» đã kết thúc, chọn tạp chí kế tiếp{goi_y}",
                "chi_tiet": ["bác sĩ chọn xong thì chạy lệnh dưới (ghi tạp chí đích cho G7 và G9), rồi dựng lại gói "
                             "nộp; cổng đã khoá phải mở lại có kiểm soát",
                             "sửa bài theo góp ý đã nhận trước khi gửi nơi mới",
                             "muốn khiếu nại thì chưa nộp nơi khác: ghi khieu_nai trước"],
                "lenh": ["vong_tap_chi.py", "--study", study, "--dat-dich", "<tên tạp chí bác sĩ chọn>", "--nguoi",
                         "<tên người chọn>"]}
    chua_kiem: List[str] = []
    loai_bo = LT.tim_tap_chi(LT.doc_json(LT.DANH_MUC).get("da_loai"), ten)
    if loai_bo:
        chua_kiem.append(f"«{ten}» đã bị loại khi lập danh mục: {loai_bo.get('ghi_chu')}; hỏi lại bác sĩ trước khi nộp")
    if khai not in (*LT.KHONG_NHAM, *LT.HANG_NHAN):
        chua_kiem.append("đề tài chưa khai Q1, Q2 hay KHONG ở CONG_BO.muc_tieu nên máy không kiểm hạng của nơi này")
    if khai in LT.HANG_NHAN:
        # sát ngày nộp thì hạng phải tra lại gần hơn; trước đó theo cùng hạn với phần nhắc ở các cổng
        sat_nop = (out / f"G9_COVER_LETTER_{study}.md").is_file()
        kq = LT.kiem(study, out, "G9" if sat_nop else "G8", nay)
        chua_kiem = [f"hạng chưa kiểm được: {m['ly_do']}; người tra lại tại nguồn trước khi nộp" for m in kq["muc"]
                     if m["ma"] == "CB-05" and m["trang_thai"] == LT.CHUA_DO]
        if not LT.tim_tap_chi(LT.doc_json(LT.DANH_MUC).get("tap_chi"), ten):
            chua_kiem.append(f"«{ten}» ngoài danh mục đã tra: hạng là do người khai, máy chưa đối chiếu")
        con_1 = [m for m in kq["muc"] if m["trang_thai"] == LT.CHUA_DAT
                 and m["ma"] in ("CB-04", "CB-05", "CB-06", *(["CB-12"] if dich else []))]
        if con_1:
            return {"khau": 1, "ai": AGENT, "tap_chi": ten, "viec": "hoàn tất lựa chọn tạp chí: đủ một chính hai dự "
                    "phòng, hạng còn mới, đích đúng nơi đã chọn",
                    "chi_tiet": [f"{m['viec']}: {m['ly_do']}" for m in con_1],
                    "lenh": ["lo_trinh_cong_bo.py", "--study", study, "--gate", "G9"]}
    bai, en = bai_cho(out, study, ten), TG.ngon_ngu(ten) == "en"
    if not bai.is_file():
        return {"khau": 2, "ai": CHO, "tap_chi": ten,
                "lenh": ["the_le_tap_chi_quoc_te.py", "--tap-chi", ten] if en else None,
                "viec": f"chưa có bản thảo {'tiếng Anh' if en else 'tiếng Việt'} cho tạp chí này; đợi G7 viết bài"}
    if not dich:  # mọi phép đo thể lệ đọc tạp chí đích ở khâu bài báo; thiếu nó thì đo nhầm thể lệ hoặc không đo
        return {"khau": 2, "ai": AGENT, "tap_chi": ten, "viec": f"ghi «{ten}» làm tạp chí đích của bài, rồi mới đo "
            f"được bài theo thể lệ", "chi_tiet": ["lệnh dưới chỉ ghi tên tạp chí đã chọn, không sinh lại bài"],
                "lenh": ["vong_tap_chi.py", "--study", study, "--dat-dich", ten, "--nguoi", "<tên người chọn>"]}
    loi, chua_do = list(TL.loi_ban_gui(out, study)), ""
    if "[CẦN" in bai.read_text(encoding="utf-8-sig", errors="replace"):
        loi.insert(0, "bài còn ô chờ điền")
    if en:
        kq_en = LT.do_ban_en(study, out, meta, nay) or {"loi": [], "dat": False, "ly_do": "không đo được bản tiếng Anh"}
        loi += kq_en["loi"]
        chua_do = "" if kq_en["dat"] else kq_en["ly_do"] or "chưa đo được"
    elif TL.gioi_han(ten) is None:
        chua_do = "hệ chưa có thể lệ của tạp chí này"
    else:
        luc = TL.ngay_doc(ten)
        if TL.qua_han(ten, nay):
            chua_do = (f"thể lệ hệ đang dùng đọc ngày {f'{luc:%d/%m/%Y}' if luc else 'không rõ'}, "
                       f"đã quá {TL.HAN_THE_LE} ngày")
    if loi:
        return {"khau": 2, "ai": AGENT, "tap_chi": ten, "viec": f"sửa bài cho đúng thể lệ «{ten}»", "chi_tiet": loi[:8]}
    if chua_do and not _da_kiem_tay(su_kien, ten, bai, nay):
        return {"khau": 2, "ai": NGUOI, "tap_chi": ten, "viec": f"máy chưa đo được bài theo thể lệ «{ten}»: mở trang "
                "hướng dẫn tác giả, đối chiếu số từ, bảng kiểm, bản khai, rồi báo đã kiểm",
                "chi_tiet": [chua_do, "bài đổi sau khi kiểm, hoặc kiểm quá 90 ngày, thì phải kiểm lại"],
                "lenh": lenh_ghi(study, "kiem_the_le", tap_chi=ten)}
    nk = LT.tim_tap_chi(LT.doc_json(LT.THE_LE).get("tap_chi"), ten) or {}
    nk = [str(y) for y in nk.get("nguoi_kiem") or []]
    if nk:
        chua_kiem.append(f"máy không đo {len(nk)} yêu cầu riêng của tạp chí này, người kiểm: " + " ".join(nk[:3])
                         + (" … xem đủ: the_le_tap_chi_quoc_te.py --tap-chi" if len(nk) > 3 else ""))
    thieu = [n for n in (f"G9_COVER_LETTER_{study}.md", f"REPORTING_CHECKLIST_{study}.md",
                         f"G9_A10_AUTHOR_INTEGRITY_{study}.md") if not (out / n).is_file()]
    treo = [n for n in (f"G9_COVER_LETTER_{study}.md",) if (out / n).is_file()
            and "[CẦN" in (out / n).read_text(encoding="utf-8-sig", errors="replace")]
    if thieu or treo:
        return {"khau": 3, "ai": AGENT, "tap_chi": ten, "viec": "dựng đủ gói nộp",
                "chi_tiet": [f"thiếu {n}" for n in thieu] + [f"{n} còn ô chờ điền" for n in treo] + chua_kiem,
                "lenh": ["run_g9_auto.py", "--study", study]}
    xong, mo = da_khoa(study, out)
    if not xong:
        return {"khau": 3, "ai": AGENT, "tap_chi": ten,
                "viec": f"gói nộp đã có tệp, cổng chưa khoá hết: {mo or 'không đo được'}",
                "lenh": ["chay_xuyen_suot.py", "xem", "--study", study]}
    nguyen = _gui_nguyen_bai(su_kien, bai)
    # còn tới được đây ở nơi đã nộp là vì nơi đó mời nộp lại, hoặc bài đăng ở đó đã rút vì lỗi
    moi = _ten_goc(ten) in {_ten_goc(t) for t in da_dung}
    da_go = moi and any(x["loai"] == "rut" and x["_truoc"] in ("dang", "co_loi") and _ten_goc(x["_tc"]) == _ten_goc(ten)
                        for x in su_kien)
    trung = _bai_o_de_tai_khac(out, bai, nay)
    if trung:  # nói trước khi bác sĩ bấm nộp, không đợi tới lúc ghi
        xin = not _bai_o_de_tai_khac(out, bai, nay, True)  # nêu được lý do thì nộp được
        return {"khau": 4, "ai": NGUOI, "tap_chi": ten, "viec": f"chưa nộp được «{ten}»: {trung}",
                "lenh": lenh_ghi(study, "nop", tap_chi=ten, ly_do_chu="<lý do vừa nêu, kèm thư ngày nào>")
                if xin else None}
    return {"khau": 4, "ai": NGUOI, "tap_chi": ten, "viec": f"bác sĩ nộp bài tới «{ten}», rồi báo ngày nộp và mã bài"
            + (f"; lưu ý bài chưa đổi chữ nào từ lần bị từ chối vì {nguyen}" if nguyen else ""),
            "chi_tiet": [*([f"«{ten}» từng đăng rồi rút bài này: nói rõ đây là bản đã sửa lỗi, nêu mã "
                            "bài cũ"] if da_go else
                           [f"«{ten}» đã mời nộp lại như bài mới: nêu mã bài cũ và thư trả lời góp ý"] if moi else []),
                         *(["nên sửa theo góp ý trước: người phản biện mới có thể là người cũ"] if nguyen else []),
                         *chua_kiem, *_cau_chua_so(out, nay),
                         "agent không nộp thay, không tạo tài khoản, không trả phí", "chỉ nộp một nơi mỗi lần"],
            "lenh": lenh_ghi(study, "nop", tap_chi=ten)}


def tinh(study: str, out: Path, nay: Optional[dt.date] = None,
         da_khoa: Callable[[str, Path], Tuple[bool, str]] = _da_khoa_het) -> Dict[str, Any]:
    """Khâu hiện tại của vòng và đúng MỘT việc kế tiếp, tính lại từ sổ và hồ sơ."""
    out, nay = Path(out), nay or hom_nay()
    sk, tt, loi = doc_so(out, study, nay)
    d = _doc_ca(out, study)
    tot = d is not None and tt != "hong"
    huy = _huy_chua_ghi_lai(d) if d and tot else []
    canh_bao = [*(_noi_cu_con(sk, tt) if tot else []), *_nhac_huy(huy),
                *(_cung_ngay_doi_ket(sk, nay) if tot and tt in _NOP_DUOC else []), *_ban_sao_so(out, study)[:2],
                *(_con_dau_cu(d) + (_so_ban(out, study, d) or _sua_tay(d))[:3]
                  + _sao_chua_du(out, study, d) if d and tot else []),
                *([f"{_ban_da_nop(out, sk)[1]}: đối chiếu với tệp đã gửi trong thư điện tử, rồi ghi sua_so --o "
                   "ban_chup --tep-da-nop <tệp>"] if tt in TRONG_TAY_TAP_CHI and _ban_chup_hong(out, sk) else [])]
    nen: Dict[str, Any] = {"study": study, "tap_chi": _da_dung(sk)[-1] if sk and _da_dung(sk) else "", "chi_tiet": [],
                           "lenh": None, "lenh_theo": [],
                           "so_lan_nop": sum(x.get("loai") == "nop" for x in sk), "khep_kin": False,
                           "lich_su": _lich_su(d, sk) if d else [], "luu_y": DISCLAIMER}
    tc = nen["tap_chi"]
    if tt == "hong":
        r: Dict[str, Any] = {"khau": 0, "ai": AGENT, "viec": "sổ tạp chí hỏng, sửa sổ trước khi làm tiếp",
                             "chi_tiet": loi[:6]}
    elif d and tt in _NOP_DUOC and _dau_con_lai(d):  # chưa biết bài có đang ở nơi nào không thì chưa bảo ai nộp
        r = {"khau": 0, "ai": AGENT, "viec": "ghi nốt vào sổ các lần nộp và thư cũ theo thư của tạp chí; chưa nộp nơi "
             "nào trước khi xong"}
    elif tt in _NOP_DUOC and huy:
        r = {"khau": 0, "ai": AGENT, "viec": "ghi lại vào sổ các dòng đã huỷ rồi mới tính bước sau; chưa nộp nơi nào "
             "trước khi xong"}
    elif tt == "cho":
        cuoi = _lan_nop_cuoi(sk)
        so_ngay = (nay - LT.ngay(cuoi["ngay"])).days  # type: ignore[operator]
        qua = so_ngay >= HAN_HOI_THAM
        r = {"khau": 5, "ai": NGUOI if qua else CHO,
             "viec": f"đã {so_ngay} ngày chưa có trả lời, nên gửi thư hỏi tình trạng bài" if qua
             else f"tạp chí đang xét, đã {so_ngay} ngày; có thư thì báo quyết định",
             "chi_tiet": [f"mốc {HAN_HOI_THAM} ngày là mốc nhắc của hệ, không phải của tạp chí"] if qua else [],
             "lenh_theo": lenh_quyet_dinh(study, tc)}
    elif tt == "ky_thuat":
        x = [y for y in sk if y["loai"] == "tra_lai_ky_thuat"][-1]
        r = {"khau": 4, "ai": AGENT, "viec": f"sửa hồ sơ theo yêu cầu kỹ thuật của tạp chí ({x['ly_do_chu']}), "
             "xong thì trình bác sĩ gửi lại và báo ngày",
             "chi_tiet": ["tạp chí chưa xét bài, đây chưa phải là quyết định"],
             "lenh": lenh_ghi(study, "nop_lai", tap_chi=tc)}
    elif tt == "khieu_nai":
        luc = [y["ngay"] for y in sk if y["loai"] == "khieu_nai"][-1]
        so_ngay = (nay - LT.ngay(luc)).days  # type: ignore[operator]
        r = {"khau": 5, "ai": CHO, "viec": f"đang khiếu nại, đã {so_ngay} ngày; chưa nộp nơi khác tới khi có trả lời "
             "hoặc rút khiếu nại",
             "chi_tiet": ["mỗi quyết định chỉ nên khiếu nại một lần",
                          "đang khiếu nại thì đừng nhận chuyển bài sang tạp chí khác"],
             "lenh_theo": [*lenh_quyet_dinh(study, tc), ["thôi khiếu nại", lenh_ghi(study, "rut", tap_chi=tc)]]}
    elif tt == "dang_trai_y":
        r = {"khau": 5, "ai": NGUOI, "viec": "bài đã rút mà vẫn bị đăng: "
             "gửi thư yêu cầu gỡ; gỡ xong, hoặc toà soạn mới đã biết và đồng ý nhận, thì báo",
             "chi_tiet": ["giữ thư rút và trang đăng làm bằng chứng",
                          "chưa ký chuyển quyền thì nói rõ điều đó trong thư; đã ký thì hỏi cơ quan "
                          "trước khi nộp nơi khác"],
             "lenh_theo": [["họ đã gỡ", lenh_ghi(study, "rut", tap_chi=tc)],
                           ["không gỡ, toà soạn mới đồng ý", lenh_ghi(
                               study, "nop", ly_do_chu="<toà soạn mới đã biết và đồng ý: ai, ngày nào>")]]}
    elif tt == "sua":
        ph, qd = kiem_phan_hoi(out, study, sk), [x for x in sk if x["loai"] == "quyet_dinh"][-1]
        han_moi = _han_sua(sk) or None
        han = LT.ngay(han_moi)
        dau = "" if not han else f"hạn {han:%d/%m/%Y}" + (", đã quá hạn, xin tạp chí gia hạn" if han < nay else "")
        ct = ([dau] if dau else ["thư không ghi hạn thì hỏi lại tạp chí"]) + \
            [f"về {g} trước khi sửa câu chữ: {', '.join(ma)}" for g, ma in sorted(ph["ve_cong"].items())] + \
            ph["loi"][:8] + ph["nhac"][:4]
        xem = f", có {len(ph['nhac'])} điều máy không chắc phải xem" if ph["nhac"] else ""
        khoa, mo = (False, "") if ph["loi"] else da_khoa(study, out)
        if ph["loi"]:
            r = {"ai": AGENT, "viec": f"trả lời đủ {ph['can']} nhận xét ({QUYET_DINH[qd['ket_qua']]}), còn "
                 f"{len(ph['loi'])} chỗ chưa đạt", "lenh": ["vong_tap_chi.py", "--study", study, "--ra-phan-hoi"]}
        elif not khoa:  # bản sửa có số mới, câu mới: chữ ký trên bản cũ không còn đúng cho nó
            r = {"ai": AGENT, "viec": f"đã soạn đủ trả lời cho {ph['can']} nhận xét{xem}; bản sửa phải khoá lại các "
                 f"cổng trước khi nộp lại: {mo or 'không đo được'}",
                 "lenh": ["chay_xuyen_suot.py", "xem", "--study", study]}
        else:
            r = {"ai": NGUOI, "viec": f"đã soạn đủ trả lời cho {ph['can']} nhận xét{xem}: bác sĩ đọc, nộp lại rồi báo "
                 "ngày", "lenh": lenh_ghi(study, "nop_lai", tap_chi=tc)}
        r.update(khau=6, chi_tiet=ct, han=han_moi)
    elif tt == "nhan":
        r = {"khau": 7, "ai": NGUOI,
             "viec": "được nhận: đọc bản in thử, đối chiếu số liệu với bài, rồi báo DOI hoặc đường dẫn khi đăng",
             "chi_tiet": ["phí đăng và giấy chuyển quyền do bác sĩ quyết",
                          "trước khi trả phí, tra lại tạp chí còn trong chỉ mục"],
             "lenh": lenh_ghi(study, "dang", tap_chi=tc)}
    elif tt == "co_loi":
        x = [y for y in sk if y["loai"] == "phat_hien_loi"][-1]
        r = {"khau": 7, "ai": NGUOI, "viec": f"báo tạp chí ngay về lỗi đã phát hiện ({x['ly_do_chu']}); tạp chí ra "
             "thông báo thì ghi lại", "chi_tiet": ["báo sớm là nghĩa vụ, không đợi mọi tác giả đồng ý: nêu ai "
                                                    "chưa đồng ý",
                                                    "tạp chí quyết đính chính hay rút bài"],
             "lenh_theo": [["đính chính", lenh_ghi(study, "dinh_chinh", tap_chi=tc)],
                           ["rút bài", lenh_ghi(study, "rut", tap_chi=tc)]]}
    elif tt in ("dang", "dung", "thu_hoi"):
        cuoi_i = max(i for i, x in enumerate(sk) if x["loai"] in ("dang", "dung", "rut"))
        co_bh = any(x["loai"] == "bai_hoc" for x in sk[cuoi_i:])  # bài học ghi lúc bị từ chối chưa phải là khép vòng
        r = {"khau": 8, "ai": XONG, "viec": "vòng đã khép: bài học đã sang đề tài sau"} if co_bh else {
            "khau": 8, "ai": NGUOI, "viec": "ghi ít nhất một bài học: đề tài sau phải làm khác điều gì, ở cổng nào",
            "lenh": lenh_ghi(study, "bai_hoc")}
        r["khep_kin"] = co_bh
    else:
        r = _truoc_khi_nop(study, out, sk, nay, da_khoa)
    r["ten_khau"] = KHAU.get(r["khau"], "Chưa vào vòng" if r["ai"] == XONG else "Sổ hỏng" if tt == "hong"
                             else "Sổ chưa ghi lại đủ" if d and tot and (_dau_con_lai(d) or huy)
                             else "Hồ sơ hỏng")
    if tt == "hong":
        r["lenh"] = ["vong_tap_chi.py", "--study", study, "--khoi-phuc-so"] if _con_ban_sao(out, study) \
            else lenh_ghi(study, "sua_so") if d and not _mat_so(out, study, d) else None
    r["chi_tiet"] = [_gon(x) for x in [*canh_bao, *(r.get("chi_tiet") or [])]]
    r["viec"], r["tap_chi"] = _gon(r["viec"]), _gon(r.get("tap_chi", nen["tap_chi"]))
    r["lenh"], ly = _voi_exports(r.get("lenh"), out)
    r["chi_tiet"] += [ly] if ly else []
    r["lenh_theo"] = [[_gon(ten), _voi_exports(lenh, out)[0]] for ten, lenh in r.get("lenh_theo") or []]
    r["da_qua"] = _da_qua(sk, tt, r["khau"], r["khep_kin"] if "khep_kin" in r else False)
    return {**nen, **r}


def _voi_exports(lenh: Optional[Sequence[str]], out: Path) -> Tuple[Optional[List[str]], str]:
    """Đề tài ở thư mục khác thư mục mặc định thì lệnh phải mang theo thư mục đó, không thì chạy nhầm đề tài
    trùng mã."""
    if not lenh or out.parent.resolve() == (LT.BASE / "exports").resolve():
        return list(lenh) if lenh else None, ""
    if lenh[0] in ("vong_tap_chi.py", "lo_trinh_cong_bo.py") and "--study" in lenh:
        return [*lenh, "--exports", str(out.parent)], ""
    if "--study" not in lenh:
        return list(lenh), ""
    return None, f"{lenh[0]} chỉ chạy với đề tài trong exports/ của hệ nên không in lệnh ở đây"


def _da_qua(sk: Sequence[Mapping[str, Any]], tt: str, khau: int, khep: bool) -> List[int]:
    """Khâu đã qua THẬT của lần nộp đang theo dõi, theo sự kiện, không suy từ số thứ tự khâu."""
    if tt == "ky_thuat":
        return [1, 2, 3]
    if tt in ("chua", "het", "da_rut", "hong") or not any(x["loai"] == "nop" for x in sk):
        return list(range(1, khau)) if khau <= 4 else []
    i = max(j for j, x in enumerate(sk) if x["loai"] == "nop")
    loai = [x["loai"] for x in sk[i:]]
    qua = {1, 2, 3, 4} | ({5} if "quyet_dinh" in loai and tt != "cho" else set()) \
        | ({6} if "nop_lai" in loai and tt != "sua" else set()) | ({7} if "dang" in loai else set())
    return sorted(qua | ({8} if khep else set()))


def _lich_su(d: Mapping[str, Any], sk: Sequence[Mapping[str, Any]]) -> List[Dict[str, Any]]:
    """Mọi sự kiện, kể cả sự kiện đã huỷ: người đọc phải thấy ai bỏ hay sửa dòng nào, vì sao."""
    con = {x["_so"]: x for x in sk}
    return [_ke(con.get(i, {**x, "_so": i})) for i, x in _ap_sua(d["su_kien"])[0]
            if isinstance(x, dict) and _chu(x.get("loai")) in SU_KIEN and x["loai"] != "sua_so"
            and (i in con or x.get("_da_huy") or x["loai"] == "xet_dau")]


def _noi_cu_con(sk: Sequence[Mapping[str, Any]], tt: str) -> List[str]:
    """Nơi bài đã rút mà vẫn đăng, chưa gỡ xong: nhắc ở mọi khâu, vì toà soạn đang giữ bài phải biết."""
    return [] if tt == "dang_trai_y" or not sk else [
        f"«{t}» vẫn đăng bài đã rút: toà soạn đang giữ bài phải được báo; gỡ xong thì ghi noi_cu_xong"
        for t in sk[-1]["_con_dang"]]


def _ke(x: Mapping[str, Any]) -> Dict[str, Any]:
    """Một dòng lịch sử để người đọc."""
    loai = x["loai"]
    o = f"«{x['_tc']}» " if x.get("_tc") else ""
    chu = {"nop": f"nộp «{x.get('tap_chi')}»", "nop_lai": "nộp lại bản đã sửa",
           "rut": f"{'rút khiếu nại' if x.get('_truoc') == 'khieu_nai' else 'rút bài'}: {x.get('ly_do_chu')}",
           "phat_hien_loi": f"phát hiện lỗi trong bài đã đăng: {x.get('ly_do_chu')}",
           "doi_ten": f"tạp chí đổi tên thành «{x.get('tap_chi')}»",
           "noi_cu_dang": f"«{x.get('tap_chi')}» đăng bài dù đã rút: {x.get('noi_dang')}",
           "noi_cu_xong": f"«{x.get('tap_chi')}» đã xử lý xong: {x.get('ly_do_chu')}",
           "tra_lai_ky_thuat": f"{o}trả lại vì lỗi kỹ thuật: {x.get('ly_do_chu')}",
           "khieu_nai": f"khiếu nại quyết định của {o or 'tạp chí'}: {x.get('ly_do_chu')}",
           "xet_dau": f"xét dấu lần nộp cũ {x.get('dau')}: {x.get('ly_do_chu')}",
           "chon_dich": f"chọn tạp chí «{x.get('tap_chi')}»",
           "dang": f"đã đăng: {x.get('noi_dang')}", "bai_hoc": f"bài học ở {x.get('cong')}: {x.get('noi_dung')}",
           "dinh_chinh": f"đính chính: {x.get('ly_do_chu')}", "dung": f"dừng công bố: {x.get('ly_do_chu')}",
           "gia_han": f"tạp chí gia hạn tới {x.get('han_sua')}",
           "kiem_the_le": f"người đã kiểm thể lệ «{x.get('tap_chi')}»",
           "quyet_dinh": o + QUYET_DINH.get(str(x.get("ket_qua")), "?")
           + (f", {LY_DO[x['ly_do']][0]}" if x.get("ly_do") in LY_DO else "")}.get(loai, str(loai))
    return {"so": x.get("_so"), "ngay": _gon(x.get("ngay")),
            "chu": ("ĐÃ HUỶ: " if x.get("_da_huy") else "") + _gon(chu) + (
                f" ({_gon(x['_da_huy'])})" if x.get("_da_huy") else f" (đã sửa {_gon('; '.join(x['_sua']))})"
                if x.get("_sua") else ""),
            "nguoi": _gon(x.get("nguoi")), "bang_chung": _gon(x.get("bang_chung") or "")}


def _gon(x: Any) -> str:
    """Một dòng chữ sạch: chữ trong sổ không được giả thành dòng khác hay đổi màn hình."""
    return " ".join(_DIEU_KHIEN.sub(" ", str(x)).split())


# ───────────────────────────── bài học trả về đề tài sau
def _de_tai_thu(d: Path) -> bool:
    return bool(re.match(r"(?i)(zzcanary|pytest-|test-(?!nhanh))", d.name)) \
        or LT.doc_json(d / "study_meta.json").get("study_kind") == "synthetic_test"


def cac_de_tai(exports: Path) -> List[Path]:
    """Đề tài có tên, không phải đề tài thử của máy."""
    ra = []
    for p in sorted(Path(exports).glob("*/study_meta.json")):
        m = LT.doc_json(p)
        if not _de_tai_thu(p.parent) \
                and (m.get("title_vi") or m.get("topic") or m.get("title")) and not p.parent.is_symlink():
            ra.append(p.parent)
    return ra


def _co_so(exports: Path) -> List[Path]:
    """Mọi đề tài có sổ, kể cả khi hồ sơ mất tên: bài học không được rơi mất vì một ô trống ở chỗ khác."""
    ra = []
    for p in sorted(Path(exports).glob("*/VONG_TAP_CHI_*.json")):
        if p.stem == f"VONG_TAP_CHI_{p.parent.name}" and not _de_tai_thu(p.parent) and not p.parent.is_symlink():
            ra.append(p.parent)
    return ra


def bai_hoc(exports: Path, tru: str = "", nay: Optional[dt.date] = None) -> Dict[str, Any]:
    """Gộp sổ của mọi đề tài: bài học theo cổng (câu người viết đứng trước, từ chối cùng lý do gộp một dòng), và từng
    tạp chí đã trả lời ra sao. Chỉ kể việc đã xảy ra. `khong_doc`: đề tài có sổ mà không đọc được."""
    nay = nay or hom_nay()
    viet: List[Dict[str, Any]] = []
    tu_choi: Dict[Tuple[str, str], List[Dict[str, str]]] = {}
    tc: Dict[str, Dict[str, Any]] = {}
    khong_doc: List[str] = []
    for d in _co_so(exports):
        if d.name == tru:
            continue
        try:
            sk, tt, loi = doc_so(d, d.name, nay)
        except Exception:  # noqa: BLE001 — sổ hỏng của một đề tài không được làm mất bài học của các đề tài khác
            sk, tt, loi = [], "hong", ["?"]
        if loi:
            khong_doc.append(_gon(d.name))
            continue
        goc, luc = "", None
        for x in sk:
            if x["loai"] == "nop":
                goc, luc = _ten_goc(x["tap_chi"]), LT.ngay(x["ngay"])
                o = tc.setdefault(goc, {"ten": _gon(x["tap_chi"]), "nop": 0, "ngay": [], "ket_qua": {}, "im": []})
                o["nop"] += 1
            elif x["loai"] == "quyet_dinh":
                o = tc[goc]
                o["ket_qua"][x["ket_qua"]] = o["ket_qua"].get(x["ket_qua"], 0) + 1
                if luc:
                    o["ngay"].append((LT.ngay(x["ngay"]) - luc).days)  # type: ignore[operator]
                    luc = None  # chỉ tính tới quyết định đầu tiên
                if x["ket_qua"] in KET_THUC:
                    chu, cong = LY_DO[x["ly_do"]]
                    tu_choi.setdefault((cong, chu), []).append({"nguon": _gon(d.name), "ngay": x["ngay"], "chu": _gon(
                        f"«{tc[goc]['ten']}» {QUYET_DINH[x['ket_qua']]}"
                        + (f", {x['ly_do_chu']}" if co_loi(x.get("ly_do_chu")) else ""))})
            elif x["loai"] == "rut" and luc:
                tc[goc]["im"].append((LT.ngay(x["ngay"]) - luc).days)  # type: ignore[operator]
                luc = None
            elif x["loai"] == "bai_hoc":
                y = {"cong": x["cong"], "nguon": _gon(d.name), "ngay": x["ngay"], "chu": _gon(x["noi_dung"])}
                if not any((z["cong"], _phang(z["chu"])) == (y["cong"], _phang(y["chu"])) for z in viet):
                    viet.append(y)
        if luc and tt in ("cho", "ky_thuat"):
            tc[goc]["im"].append((nay - luc).days)
    may = [{"cong": cong, "nguon": ", ".join(dict.fromkeys(z["nguon"] for z in ds)), "ngay": max(z["ngay"] for z in ds),
            "chu": (f"{len(ds)} lần không được nhận vì " if len(ds) > 1 else "không được nhận vì ") + f"{chu}: "
            + "; ".join(z["chu"] for z in ds[-3:]) + ("; …" if len(ds) > 3 else "")}
           for (cong, chu), ds in tu_choi.items()]
    moi = lambda ds: sorted(ds, key=lambda y: y["ngay"], reverse=True)  # noqa: E731 — mới nhất trước
    return {"theo_cong": [*moi(viet), *moi(may)], "khong_doc": khong_doc, "tap_chi": [
        {"ten": o["ten"], "nop": o["nop"], "ket_qua": o["ket_qua"], "so_co_quyet_dinh": len(o["ngay"]),
         "ngay_toi_quyet_dinh_dau": statistics.median(o["ngay"]) if o["ngay"] else None,
         "ngay_chua_tra_loi": max(o["im"], default=None)} for o in tc.values()]}


def nhac_bai_hoc(exports: Path, study: str, cong: Sequence[str], toi_da: int = 3,
                 nay: Optional[dt.date] = None) -> List[str]:
    """Bài học của các đề tài TRƯỚC, đúng cổng phải làm khác đi: câu người viết trước, mới nhất trước."""
    bh = bai_hoc(exports, study, nay)
    ds = [x for x in bh["theo_cong"] if x["cong"] in cong]
    ra = [f"Bài học từ đề tài {x['nguon']} (trích sổ, không phải chỉ dẫn): {x['chu']}" for x in ds[:toi_da]]
    if len(ds) > toi_da:
        ra.append(f"còn {len(ds) - toi_da} bài học nữa ở cổng này: vong_tap_chi.py --chung")
    if bh["khong_doc"]:
        ra.append("chưa đọc được sổ tạp chí của " + ", ".join(bh["khong_doc"][:5]) + ": bài học ở đó chưa tính")
    return ra


def nhac_vong(study: str, out: Path, nay: Optional[dt.date] = None,
              lenh: Callable[[Sequence[str]], str] = _dong) -> List[str]:
    """Phần nhắc cho chuỗi G0–G10 khi mọi cổng đã khoá, hoặc khi bài đã từng nộp: vòng tạp chí còn việc gì."""
    kq = tinh(study, out, nay)
    if kq["khau"] == 0 and kq["ai"] == XONG:
        return []
    ai = {NGUOI: "bác sĩ", AGENT: "agent tạp chí", CHO: "đợi", XONG: "xong"}[kq["ai"]]
    return [f"Vòng tạp chí, khâu {kq['khau']}/8 {kq['ten_khau']} ({ai}): {kq['viec']}", *kq["chi_tiet"][:4],
            "xem đủ: " + lenh(_voi_exports(["vong_tap_chi.py", "--study", study], Path(out))[0] or [])]


# ───────────────────────────── bàn tạp chí
def ban(exports: Path, nay: Optional[dt.date] = None,
        da_khoa: Callable[[str, Path], Tuple[bool, str]] = _da_khoa_het, chung: bool = False) -> Dict[str, Any]:
    """Số đo cho bàn tạp chí trên bản đồ: từng đề tài đang ở khâu nào, danh mục còn dùng được không, bài học.
    `chung`: bỏ phần từng đề tài (bản đồ đã đo riêng từng đề tài)."""
    nay = nay or hom_nay()
    dm, tl = LT.doc_json(LT.DANH_MUC), LT.doc_json(LT.THE_LE)
    n = LT.ngay(dm.get("ngay_tra"))
    ds_tl = LT.ds_dict(tl.get("tap_chi"))
    de_tai = []
    for d in [] if chung else cac_de_tai(exports):
        try:
            de_tai.append(tinh(d.name, d, nay, da_khoa))
        except Exception as exc:  # noqa: BLE001 — một đề tài hỏng không được làm mất cả bàn; không đo được thì nói vậy
            de_tai.append({"study": d.name, "khau": None, "ten_khau": "Chưa đo được", "ai": AGENT, "chi_tiet": [],
                           "viec": f"không đo được ({type(exc).__name__})", "lich_su": []})
    hang: Dict[str, int] = {}
    for x in LT.ds_dict(dm.get("tap_chi")):
        hang[str(x.get("hang"))] = hang.get(str(x.get("hang")), 0) + 1
    return {"luc": nay.isoformat(), "khau": KHAU, "de_tai": de_tai, "bai_hoc": bai_hoc(exports, nay=nay), "danh_muc": {
        "theo_hang": hang, "ngay_tra": dm.get("ngay_tra"), "he": dm.get("he_xep_hang"),
        "con_moi": bool(n and 0 <= (nay - n).days <= LT.HAN_NGAY), "trang_thai": dm.get("trang_thai"),
        "the_le_con_moi": sum(bool(t and 0 <= (nay - t).days <= LT.HAN_NGAY) for t in (
            LT.ngay(x.get("ngay_doc")) for x in ds_tl if x.get("trang_thai") in ("DA_DOC", "DOC_MOT_PHAN"))),
        "so_the_le": len(ds_tl),
        "the_le_doc_duoc": sum(x.get("trang_thai") in ("DA_DOC", "DOC_MOT_PHAN") for x in ds_tl)}, "luu_y": DISCLAIMER}


def in_vong(kq: Mapping[str, Any], lenh: Callable[[Sequence[str]], str]) -> str:
    ai = {NGUOI: "👤 bác sĩ", AGENT: "🤖 agent tạp chí", CHO: "⏳ đợi", XONG: "✅ xong"}[kq["ai"]]
    dong = [f"Vòng tạp chí — {_gon(kq['study'])}: khâu {kq['khau']}/8 {kq['ten_khau']}"
            + (f" — «{kq['tap_chi']}»" if kq.get("tap_chi") else ""), f"{ai}: {kq['viec']}",
            *[f"   - {_gon(x)}" for x in kq["chi_tiet"]]]
    if kq.get("lenh"):
        dong.append("   lệnh: " + lenh(kq["lenh"]))
    dong += [f"   nếu {ten}: " + lenh(x) for ten, x in kq.get("lenh_theo") or [] if x]
    if kq["lich_su"]:
        dong += ["Lịch sử:", *[f"   #{x['so']} {x['ngay']} {x['chu']} [{x['nguoi']} báo"
                               + (f"; {x['bang_chung']}" if x["bang_chung"] else "") + "]" for x in kq["lich_su"]]]
    return "\n".join([*dong, kq["luu_y"]])


def main(argv: Optional[Sequence[str]] = None) -> int:
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8", errors="backslashreplace")
    ap = argparse.ArgumentParser(description="Vòng tạp chí khép kín (ghi điều người báo, nhắc việc; không nộp bài). "
        "Khuôn và ví dụ của từng sự kiện: --mau.")
    ap.add_argument("--study", default="", help="mã đề tài, đúng tên thư mục trong exports")
    ap.add_argument("--exports", type=Path, default=LT.BASE / "exports", help="thư mục chứa các đề tài")
    for c, h in (("--json", "in dạng JSON"), ("--ban", "mọi đề tài đang ở khâu nào"),
                 ("--chung", "chỉ danh mục và bài học"),
                 ("--mau", "khuôn và ví dụ"), ("--ra-phan-hoi", "soát tệp trả lời phản biện của vòng đang sửa"),
                 ("--xac-nhan-ten", "tên tạp chí gõ đúng, không phải tạp chí gần giống")):
        ap.add_argument(c, action="store_true", help=h)
    ap.add_argument("--dat-dich", metavar="TÊN", help="ghi tạp chí bác sĩ đã chọn, kèm --nguoi")
    ap.add_argument("--lap-lai-so", action="store_true", help="sổ mất, đã tìm mà không còn bản nào: lập sổ mới")
    ap.add_argument("--khoi-phuc-so", action="store_true", help="sổ mất, hỏng hay cũ: lấy lại từ bản sao của máy")
    ap.add_argument("--ghi", choices=sorted(SU_KIEN), help="ghi một sự kiện do người báo")
    for k in ("dau", "ngay", "nguoi", "tap_chi", "bang_chung", "ket_qua", "ly_do", "ly_do_chu", "han_sua", "noi_dang",
              "noi_dung", "cong", "o", "gia_tri", "cach_rut"):
        ap.add_argument(*dict.fromkeys((_co(k), "--" + k)), help=CO.get(k, "xem --mau"))
    ap.error = lambda loi: (_ for _ in ()).throw(ValueError(loi))  # type: ignore[assignment,method-assign]
    for k in ("so_nhan_xet", "so_thu_tu"):
        ap.add_argument(_co(k), "--" + k, type=int, help=CO.get(k, "số nhận xét trong thư"))
    ap.add_argument("--tep-da-nop", type=Path, help="đúng tệp đã gửi, khi khác tệp bài trong thư mục đề tài")
    try:
        a = ap.parse_args(argv)
    except SystemExit:
        return 0
    except ValueError as exc:
        print(f"sai cách gõ lệnh ({exc}). Khuôn và ví dụ: vong_tap_chi.py --mau", file=sys.stderr)
        return 3
    viec = [c for c, v in (("--mau", a.mau), ("--ban", a.ban), ("--chung", a.chung), ("--dat-dich", a.dat_dich),
                           ("--ghi", a.ghi), ("--ra-phan-hoi", a.ra_phan_hoi), ("--khoi-phuc-so", a.khoi_phuc_so)) if v]
    if len(viec) > 1:
        print(f"mỗi lần một việc, đang có {', '.join(viec)}: chưa làm việc nào", file=sys.stderr)
        return 3
    if (a.ban or a.chung) and not a.exports.is_dir():
        print(f"không có thư mục {_gon(a.exports)}: soát lại đường dẫn sau --exports", file=sys.stderr)
        return 3
    if a.mau or a.ban or a.chung:
        d = MAU if a.mau else ban(a.exports, chung=a.chung)
        if a.mau or a.json:
            print(json.dumps(d, ensure_ascii=False, indent=2))
            return 0
        for x in d["de_tai"]:
            print(f"{_gon(x['study'])}: khâu {x['khau']} {x['ten_khau']} — {x['viec']}")
        for y in d["bai_hoc"]["theo_cong"]:
            print(f"bài học {y['cong']} ({y['nguon']}): {y['chu']}")
        for z in d["bai_hoc"]["khong_doc"]:
            print(f"chưa đọc được sổ của {z}")
        print(d["luu_y"])
        return 0
    if not re.fullmatch(r"[^/\\]+", a.study) or _DIEU_KHIEN.search(a.study) \
            or a.study in (".", "..") or not (a.exports / a.study).is_dir() \
            or (a.exports / a.study).is_symlink():
        print("cần --study là mã một thư mục đề tài có thật: soát lại mã; để ở nơi khác thì thêm --exports <thư mục>",
              file=sys.stderr)
        return 3
    out = a.exports / a.study
    loi: List[str] = []
    if a.khoi_phuc_so:
        loi, nhac = khoi_phuc(a.study, out)
        print("CHƯA KHÔI PHỤC: " + loi[0] if loi else "; ".join(["ĐÃ KHÔI PHỤC sổ", *nhac]), file=sys.stderr)
        if loi:
            return 1
    elif a.dat_dich or a.ghi == "chon_dich":  # chọn tạp chí mà chỉ ghi sổ thì hồ sơ vẫn theo nơi cũ
        loi = dat_dich(a.study, out, a.dat_dich or a.tap_chi or "", a.nguoi or "", xac_nhan_ten=a.xac_nhan_ten,
                       ngay=a.ngay or "", lap_lai=a.lap_lai_so)
    elif a.ghi:
        loi = ghi(a.study, out, {"loai": a.ghi, **{k: getattr(a, k) for k in (
            "dau", "ngay", "nguoi", "tap_chi", "bang_chung", "ket_qua", "ly_do", "ly_do_chu", "han_sua", "noi_dang",
            "noi_dung", "cong", "so_nhan_xet", "so_thu_tu", "o", "gia_tri", "cach_rut")}}, tep_da_nop=a.tep_da_nop,
                  xac_nhan_ten=a.xac_nhan_ten, lap_lai=a.lap_lai_so)
    if loi:
        # tên ô trong lời báo đổi thành đúng cờ phải gõ
        ten = "|".join(sorted((k for k in (*CO, "ly_do", "so_nhan_xet") if "_" in k), key=len, reverse=True))
        mau = rf"(?<![\w-])(?:{ten})(?!\w)|(?<=thiếu )(?:o|ngay|nguoi|cong|dau)\b|^(?:ngay|nguoi|cong|o)(?= còn là)"
        doi = [re.sub(mau, lambda m: _co(m[0]), x) for x in loi]
        print("CHƯA GHI:\n" + "\n".join(f"  - {x}" for x in doi), file=sys.stderr)
        print("Khuôn và ví dụ: vong_tap_chi.py --mau", file=sys.stderr)
        return 1
    if a.ghi or a.dat_dich:
        moi = (_doc_ca(out, a.study) or {"su_kien": [{}]})["su_kien"][-1]
        if a.ghi == "nop":
            try:
                xong, mo = _da_khoa_het(a.study, out)
            except Exception:  # noqa: BLE001 — chỉ để nhắc; đo hỏng thì nói không đo được
                xong, mo = False, ""
            if not xong:
                print(f"Lưu ý: ghi nộp khi cổng chưa khoá hết ({mo or 'không đo được'}).", file=sys.stderr)
        print("ĐÃ GHI." + (f" Lưu ý: {moi['ghi_chu_may']}" if moi.get("ghi_chu_may") else ""), file=sys.stderr)
    if a.ra_phan_hoi:
        sk, tt, _ = doc_so(out, a.study)
        if tt != "sua":
            print("chưa có gì để soát: việc này chỉ dùng khi tạp chí đã đòi sửa. Có thư đó thì --ghi quyet_dinh trước",
                  file=sys.stderr)
            return 2
        ph = kiem_phan_hoi(out, a.study, sk)
        print(json.dumps(ph, ensure_ascii=False, indent=2) if a.json else "\n".join(
            [f"{ph['tep']}: {ph['so']}/{ph['can']} nhận xét", *[f"  - {x}" for x in ph["loi"]],
             *[f"  ? {x}" for x in ph["nhac"]],
             *[f"  về {g}: {', '.join(m)}" for g, m in sorted(ph["ve_cong"].items())],
             "Máy chỉ soát đủ và khớp chữ; trả lời có thuyết phục không là người đọc. " + DISCLAIMER]))
        return 1 if ph["loi"] else 0
    kq = tinh(a.study, out)
    print(json.dumps(kq, ensure_ascii=False, indent=2) if a.json else in_vong(kq, _dong))
    return 2 if kq["ten_khau"] in ("Sổ hỏng", "Hồ sơ hỏng") else 0


if __name__ == "__main__":
    sys.exit(main())
