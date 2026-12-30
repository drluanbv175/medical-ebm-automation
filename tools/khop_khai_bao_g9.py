#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""KHAI BÁO Ở G9 ↔ BẢN THẢO, G7, G8 VÀ PHỤ LỤC LIÊM CHÍNH A10 (30/12/2026).

Cổng G9 đọc phiếu `G9_PUBLICATION_READINESS.json`, còn tạp chí đọc bản thảo và phụ lục. Agent dự thi thấy ba chỗ hai bên
nói khác nhau mà cổng vẫn xanh: việc đã dùng AI, có chia sẻ dữ liệu hay không, và ô «đã làm» tích cạnh một phép kiểm
chưa đạt. CHỈ ĐỌC, chỉ nêu chỗ trái nhau; bên nào đúng do chủ nhiệm quyết.

MỨC: so Ô với Ô (lựa chọn A/B/C của phụ lục với quyết định trong phiếu, ô tích với phép kiểm) thì chắc nên giữ cổng. So
CÂU CHỮ (việc đã dùng AI, lời tuyên bố chia sẻ) thì hai lượt chấm độc lập đều thấy hiểu nhầm, nên chỉ nêu câu ra cho
người đọc lại trước khi ký, không giữ cổng, và máy không tự điền lời khai thay tác giả.

Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import re
from typing import Any, List, Mapping, Sequence, Set

import placeholder_contract as PC

# ───────────── việc dùng AI ─────────────
NHOM_VIEC_AI = {
    "phân tích số liệu": (r"(?:phân tích|xử lý) (?:số liệu|dữ liệu|thống kê|hồi quy)|mã (?:phân tích|R\b|Python)|"
                          r"(?:mô hình|kiểm định) (?:thống kê|hồi quy)|data analys|statistical analys|"
                          r"(?:analysis|\bR) code"),
    "tìm y văn": (r"y văn|(?:tìm|sàng lọc|chọn lọc)[^.;,]{0,20}(?:tài liệu|bài)|literature|"
                  r"search(?:ing)? for (?:papers|articles)"),
    "soạn bản thảo": (r"soạn (?:nháp|khung|thảo|bài|bản (?:thảo|nháp))|dựng khung|viết (?:bài|nháp|bản thảo|phần)|"
                      r"\bdraft|"
                      r"writ(?:e|ing) (?:the )?(?:manuscript|paper|article)|được viết với"),
    "sửa ngôn ngữ, dịch": (r"hiệu đính|ngôn ngữ(?! lớn)|chính tả|ngữ pháp|câu chữ|văn phong|diễn đạt|\bdịch\b|"
                           r"language(?! model)|grammar|readability|translat"),
    "phản biện trước nộp": r"phản biện|bình duyệt|(?:peer|pre-?submission) review",
    "vẽ hình": r"(?:vẽ|dựng|tạo) (?:hình|biểu đồ|sơ đồ)|(?:creat|generat)\w* (?:figure|image)s?",
}
_TEN_AI = (r"(?:trí tuệ nhân tạo|\bAI\b|Copilot|Claude|ChatGPT|GPT-?\d|Gemini|mô hình ngôn ngữ lớn|artificial "
           r"intelligence|large language model)")
_CO_TEN = re.compile(_TEN_AI, re.I)
#: câu khai: tác giả là người dùng, hoặc một công cụ gọi đích danh được dùng để làm việc gì
_KHAI = re.compile(r"(?:tác giả|nhóm (?:tác giả|nghiên cứu)|chúng tôi|\bauthors?\b|\bwe\b)[^.;]{0,60}"
                   r"(?:dùng|sử dụng|used?\b)|"
                   r"(?:Copilot|Claude|ChatGPT|GPT-?\d|Gemini|mô hình ngôn ngữ lớn|\bAI\b|trí tuệ nhân tạo|"
                   r"large language model)(?:\s*\([^)]*\)|\s+[\d.]+)*\s*(?:được (?:sử )?dùng|hỗ trợ|(?:was|were) used)|"
                   r"với sự hỗ trợ của|with the (?:help|assistance) of", re.I)
_LA_DOI_TUONG = re.compile(r"(?:nghiên cứu|đề tài) (?:này )?(?:đánh giá|xây dựng|phát triển)|\b(?:các )?mô hình AI\b|"
                           r"chẩn đoán|"
                           r"(?:của|cho) (?:người|bệnh) bệnh|bệnh nhân|"
                           r"thuật toán|\[\d+[\],–-]", re.I)
_VE_KHONG = re.compile(r"[,;:]?\s*(?:và |nhưng )?(?:không (?:phải |được )?(?:sử )?(?:dùng )?|\bnot )[^,;.]*", re.I)
_KHONG_DUNG = re.compile(r"(?:không|chưa) (?:hề )?(?:sử )?dùng (?:bất kỳ )?(?:công cụ )?" + _TEN_AI
                         + r"(?!\s*(?:để|vào|for|to)\b)|\bno (?:generative )?AI\b|"
                         r"không (?:có )?(?:công cụ )?(?:AI|trí tuệ nhân tạo)[^.;]{0,20}được (?:sử )?dùng|"
                         + _TEN_AI + r"[^.;]{0,30}\bnot used\b", re.I)


#: công cụ không phải AI đứng tên ở một vế thì việc của vế ấy không phải việc của AI
_CONG_CU_KHAC = re.compile(r"\b(?:SPSS|Stata|SAS|R|Python|Excel|EndNote|Zotero|RevMan|NVivo|REDCap)\b(?!\s*code)")


def nhom_viec(chu: Any) -> Set[str]:
    s = _VE_KHONG.sub(" ", "; ".join(map(str, chu)) if isinstance(chu, (list, tuple)) else str(chu or ""))
    return {ten for ten, mau in NHOM_VIEC_AI.items() if re.search(mau, s, re.I)}


def _cau(ban_thao: str) -> List[str]:
    return [c.strip() for c in re.split(r"(?<=[^\d\s][.;?!])\s+|\n+", PC.chu_sach(ban_thao or "")) if c.strip()]


def _ve_cua_ai(cau: str) -> str:
    """Bỏ các vế mà người làm là phần mềm khác: «dùng SPSS để phân tích số liệu và ChatGPT để hiệu đính»."""
    ra, cua_ai = [], True
    for ve in re.split(r"(?<=[,;])\s*|\s+(?=(?:và|còn|and|while)\s)", cau):
        if _CO_TEN.search(ve):
            cua_ai = True
        elif _CONG_CU_KHAC.search(ve):
            cua_ai = False
        ra += [ve] if cua_ai else []
    return " ".join(ra)


def cau_dung_ai(ban_thao: str) -> List[str]:
    """Câu của bản thảo khai AI đã được dùng vào việc gì, nguyên văn."""
    return [c for c in _cau(ban_thao) if _CO_TEN.search(c) and not _LA_DOI_TUONG.search(c) and not _KHONG_DUNG.search(c)
            and _KHAI.search(_VE_KHONG.sub(" ", c))]


def viec_ai_lech(g8: Mapping[str, Any], ai_g9: Any, ban_thao: str) -> List[str]:
    """Chỗ ba nơi kể việc dùng AI có vẻ khác nhau, để tác giả đọc lại. Không kết luận nơi nào đúng."""
    ai = ai_g9 if isinstance(ai_g9, Mapping) else {}
    if ai.get("ai_used") not in (True, False):
        return []
    khai = cau_dung_ai(ban_thao)
    trich = f"«{khai[0][:160]}»" if khai else ""
    if ai["ai_used"] is False:
        return [f"phiếu G9 khai không dùng AI mà bản thảo viết {trich}"] if khai else []
    if not khai and any(_KHONG_DUNG.search(c) for c in _cau(ban_thao)):
        return ["bản thảo nói không dùng AI mà phiếu G9 khai có"]
    o_g9, o_g8 = nhom_viec(ai.get("purposes")), nhom_viec(g8.get("ai_purpose"))
    o_bai = set().union(*(nhom_viec(_ve_cua_ai(c)) for c in khai))
    if not o_g9:
        return []
    ra = [f"{noi} kể {', '.join(sorted(o - o_g9))} mà phiếu G9 không kể"
          for noi, o in (("G8", o_g8), ("bản thảo", o_bai)) if o - o_g9]
    if o_bai and o_g9 - o_bai:
        ra.append(f"phiếu G9 kể {', '.join(sorted(o_g9 - o_bai))} mà bản thảo không kể")
    khac = next((c for c in khai if nhom_viec(_ve_cua_ai(c)) - o_g9), "")
    trich = f"«{khac[:160]}»" if khac else trich
    return [*ra[:-1], f"{ra[-1]}{'; bản thảo viết ' + trich if trich else ''}"] if ra else []


# ───────────── chia sẻ dữ liệu ─────────────
#: phủ định việc cho dữ liệu; «không chia sẻ công khai» chỉ phủ định kho mở
_KHONG = re.compile(r"(?:không|chưa) (?:thể |được |có kế hoạch |thể được )?(?:được )?"
                    r"(?:chia sẻ|cung cấp)(?! công khai)|"
                    r"không (?:chấp thuận|đồng ý|cho phép)[^.;]*chia sẻ|"
                    r"\b(?:cannot|can not|will not|not) be (?:shared|provided|made available)|not available (?:up)?on|"
                    r"no (?:additional )?data (?:will be |are |is )?(?:available|shared)", re.I)
_KHONG_MO = re.compile(r"(?:không|chưa)[^.;,]{0,25}(?:kho mở|công khai|zenodo|dryad|figshare|OSF)|"
                       r"\bnot (?:be )?(?:publicly|openly|deposited)", re.I)
_KHO = r"zenodo|dryad|figshare|\bOSF\b|dataverse|mendeley data|kho (?:dữ liệu )?(?:mở|công khai|dryad)|openly available"
_THEO_YEU_CAU = (r"theo yêu cầu|khi có (?:đề nghị|yêu cầu)|(?:up)?on (?:reasonable )?request|liên hệ tác giả|"
                 r"from the corresponding author")
_CO = re.compile(rf"{_KHO}|{_THEO_YEU_CAU}|(?:sẵn sàng|sẽ được|sẽ|được) chia sẻ(?! công khai)|"
                 r"(?:sẽ |có thể )?được cung cấp", re.I)
#: thứ khác dữ liệu của người tham gia
_THU_KHAC = re.compile(r"đề cương|mã phân tích|từ điển dữ liệu|bảng tổng hợp|dữ liệu định danh|analysis code|protocol|"
                       r"data dictionary", re.I)
_KEM_THEO = re.compile(r"(?<=dữ liệu) (?:cá nhân|cá thể|[^,;]{0,40}?khử định danh)?\s*(?:kèm|cùng)(?: theo| với)? "
                       r"[^,;]*?(?=(?: được| sẽ| có thể|,|;|$))", re.I)
_LUA_CHON = {"C": "NOT_SHARED_WITH_JUSTIFICATION", "A": "CONTROLLED_ACCESS", "B": "OPEN"}
_TEN_QD = {"NOT_SHARED_WITH_JUSTIFICATION": "không chia sẻ", "CONTROLLED_ACCESS": "chia sẻ có kiểm soát",
           "OPEN": "chia sẻ mở"}


def y_chia_se(chu: Any) -> str:
    """«khong» | «mo» (có kho mở) | «yeu_cau» (xin mới có) | «co» | «» (nói nhiều chiều, hoặc không hiểu chắc). Vế nói
    về đề cương, mã phân tích, từ điển dữ liệu không tính là chia sẻ dữ liệu."""
    y = set()
    for ve in re.split(r"[.;]\s|[.;]$|,? nhưng |,? but ", PC.chu_sach(str(chu or ""))):
        ve = _KEM_THEO.sub(" ", ve)  # «dữ liệu cá nhân kèm từ điển dữ liệu và mã phân tích»: vật chính vẫn là dữ liệu
        if _KHONG.search(ve):
            y.add("" if _THU_KHAC.search(ve) else "khong")
        elif _THU_KHAC.search(ve) or _KHONG_MO.search(ve):
            y.add("")
        elif _CO.search(ve):
            y.add("mo" if re.search(_KHO, ve, re.I) else "yeu_cau" if re.search(_THEO_YEU_CAU, ve, re.I) else "co")
    y.discard("")
    return y.pop() if len(y) == 1 else ""


def muc_chia_se(ban_thao: str) -> str:
    """Đoạn «tính có sẵn dữ liệu» của bản thảo: từ dòng mang nhãn tới dòng trống hoặc nhãn kế tiếp."""
    m = re.search(r"^[#*\s]*(?:\d+[.)]\s*)?(?:(?:Tuyên bố |Kế hoạch )?(?:chia sẻ|về) dữ liệu|"
                  r"Tính (?:có )?sẵn (?:có )?(?:của )?dữ liệu|Khả năng (?:tiếp cận|truy cập) dữ liệu|"
                  r"Data (?:availability|sharing)|Availability of data|"
                  r"Tuyên bố tính sẵn (?:có|sàng) của dữ liệu|Sự sẵn có của dữ liệu)"
                  r"[^\n]*(?:\n+(?!\s*(?:#|\*\*))[^\n]+)?", ban_thao or "", re.I | re.M)
    return m[0] if m else ""


def _trai(qd: str, y: str) -> str:
    if qd == "NOT_SHARED_WITH_JUSTIFICATION":
        return "có chia sẻ" if y in ("co", "mo", "yeu_cau") else ""
    if y == "khong":
        return "không chia sẻ"
    if qd == "OPEN":
        return "chỉ cung cấp theo yêu cầu" if y == "yeu_cau" else ""
    return "đặt ở kho mở" if y == "mo" else ""


def lua_chon_lech(quyet_dinh: str, a10: str) -> str:
    """Lựa chọn A/B/C đã tích ở phụ lục liêm chính trái với quyết định trong phiếu G9: ô so với ô."""
    qd = str(quyet_dinh or "").strip().upper()
    chon = set(re.findall(r"^### ?[☑☒] ?Lựa chọn ([ABC])", a10 or "", re.M)) | set(
        re.findall(r"Đã chọn Lựa chọn ([ABC])", a10 or ""))
    sai = sorted(x for x in chon if qd in _TEN_QD and _LUA_CHON[x] != qd)
    return f"phiếu G9 chọn «{_TEN_QD[qd]}» mà phụ lục liêm chính chọn Lựa chọn {', '.join(sai)}" if sai else ""


def chia_se_lech(quyet_dinh: str, noi: Mapping[str, Any]) -> List[str]:
    """`noi` = {tên nơi: câu}: nơi có vẻ nói trái với quyết định, kèm câu ấy để người đọc lại."""
    qd = str(quyet_dinh or "").strip().upper()
    return [f"phiếu G9 chọn «{_TEN_QD[qd]}» mà {ten} có vẻ nói {t}: «{' '.join(str(cau).split())[:160]}»"
            for ten, cau in noi.items() if qd in _TEN_QD and (t := _trai(qd, y_chia_se(cau)))]


# ───────────── ô tích Phần 8 ─────────────
_O_TICH = re.compile(r"(☐|☑|☒|✅|\[[ xX]\])\s*((?:(?!☐|☑|☒|✅|\[[ xX]\])[^|])*)")


def muc_tich_lech(a10: str, trang_thai: Mapping[str, str], anh_xa: Mapping[str, Sequence[str]]) -> List[str]:
    """Phần 8: mục tích cả hai ô trái nhau, và mục đã tích HẾT mà phép kiểm điện tử của nó chưa đạt. Một phép kiểm phủ
    nhiều mục (A3 và C3 chung G9-HUMAN-06) chỉ báo khi mọi mục ấy đều đã tích: còn mục chưa tích thì phần treo có thể
    nằm ở đó."""
    # chỉ đọc đúng mục «## PHẦN 8»: chân trang của tờ cũng nhắc «Phần 8» và có dấu ✅ riêng
    khoi = re.search(r"^#{1,3}\s*PHẦN\s*8\b[^\n]*\n(.*?)(?=^##?\s|\Z)", a10 or "", re.M | re.S | re.I)
    if not khoi:
        return []
    muc, ra = "", []  # type: str, List[str]
    o: dict[str, List[tuple[bool, str]]] = {}
    for d in khoi[1].splitlines():
        if k := re.match(r"^[\s#*|>-]*([A-D]\d)[.)]", d):
            muc = k[1]
        if muc:
            o.setdefault(muc, []).extend((x not in ("☐", "[ ]"), c.strip().lower()) for x, c in _O_TICH.findall(d))
    da_tich = {}
    for m, ds in o.items():
        phu = [c.startswith(("chưa", "còn", "không cần", "không có tài trợ")) for _, c in ds]
        chua = [t for (t, _), p in zip(ds, phu) if p]
        roi = [t for (t, c), p in zip(ds, phu) if not p and "nếu áp dụng" not in c]
        if any(chua) and any(roi):
            ra.append(f"{m}: tích cả hai ô trái nhau")
        da_tich[m] = bool(roi) and all(roi) and not any(chua)
    for kiem in sorted({x for ds in anh_xa.values() for x in ds}):
        cua = [m for m, ds in anh_xa.items() if kiem in ds and m in o]
        if cua and trang_thai.get(kiem, "PASS") != "PASS" and all(da_tich[m] for m in cua):
            ra.append(f"{', '.join(cua)}: đã tích mà {kiem} chưa đạt")
    return ra
