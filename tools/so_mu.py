#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""SỐ MŨ và SỐ CHÚ THÍCH giữ đúng dạng khi đọc chữ của bài: PDF, XML (JATS, PubMed), HTML (27/12/2026).

Lời bác sĩ 27/12/2026: «số chú thích hoặc số mũ đôi phải đúng chuẩn định dạng».

VÌ SAO CÓ. Mọi công cụ đọc bài đều làm phẳng chữ, nên số in nhỏ phía trên dính vào số đứng trước: «10⁹/L» thành «109/L», «treatment.²⁰
Prognosis» thành «treatment.20 Prognosis», «2010³⁴» thành «201034». Đó là con số sai, không phải lỗi trình bày: một trang Obsidian đã ghi
«giảm tiểu cầu (<50 × 109/L)». Ở XML và HTML, thẻ <sup> bị bỏ; ở PDF không có thẻ nào, chỉ có cỡ chữ và độ nhô.

Chuẩn: ký tự mũ thật của Unicode (⁰¹²³⁴⁵⁶⁷⁸⁹ ⁻ ⁺), cùng chuẩn với đề cương và bản thảo (`md2docx_vn.py` đổi chúng thành chỉ số trên của Word).
`\\d` của Python không khớp ký tự mũ, nên bước so số tự bỏ qua số chú thích.

PDF. Mỗi lần dời chỗ, chèn lại đúng lệnh chọn phông đang dùng để `pypdf` trả từng mảnh chữ kèm vị trí; chữ rút ra KHÔNG đổi ký tự nào so với
`extract_text()` thường. Mảnh nhỏ hơn và nhô lên so với chữ kề cùng dòng là số mũ. Chỉ dùng API công khai (`ContentStream`, `visitor_text`).
Tự kiểm: đưa ký tự mũ về số thường và bỏ khoảng trắng thì phải trùng chữ rút thường; không trùng ⇒ trả chữ rút thường.

XML, HTML. Thẻ <sup>, <mml:msup> và số chú thích <xref ref-type="bibr"> dính sau chữ ⇒ ký tự mũ. Thẻ trong dòng (đậm, nghiêng, chỉ số dưới, liên
kết) nối liền; thẻ khối (đoạn, ô bảng, đề mục) cách nhau một dấu xuống dòng, nên «kg/m<sup>2</sup>» không thành «kg/m 2», hai ô «12» và «3» không
thành «123», hai ô «12» và «345» không bị đọc thành «12 345». Người gọi tự gộp khoảng trắng khi cần một dòng.

Tệp trùng byte ở hai repo: `tools/so_mu.py` (repo gốc) và `medical-ebm-automation/tools/so_mu.py`. Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import html as _html
import math
import re
import unicodedata
from itertools import groupby

_CHU_SO = "0123456789"
_CHU_MU = "⁰¹²³⁴⁵⁶⁷⁸⁹"
_CHU_CAI, _CHU_CAI_MU = "abcdefghijklmnoprstuvwxyz", "ᵃᵇᶜᵈᵉᶠᵍʰⁱʲᵏˡᵐⁿᵒᵖʳˢᵗᵘᵛʷˣʸᶻ"      # chữ cái chú thích của bảng («SARsᵃ»); Unicode không có chữ q mũ
_LEN = str.maketrans(_CHU_SO + "+()" + _CHU_CAI, _CHU_MU + "⁺⁽⁾" + _CHU_CAI_MU)
_CHU_DUOI = "₀₁₂₃₄₅₆₇₈₉"
_DUOI = str.maketrans(_CHU_SO, _CHU_DUOI)
_XUONG = str.maketrans(_CHU_MU + "⁺⁻⁽⁾" + _CHU_DUOI + _CHU_CAI_MU, _CHU_SO + "+-()" + _CHU_SO + _CHU_CAI)
_DUOI_XUONG = str.maketrans(_CHU_DUOI, _CHU_SO)
_GACH = r"\-‐‑‒−–"                                # mọi dấu gạch gặp trong số mũ («10−3») và dãy số chú thích («12–14»), viết cho lớp ký tự
# Nội dung được phép nâng thành số mũ: số 1–4 chữ số (kèm một chữ cái: «2a»), dấu cộng trừ («10−3», «Ca2+»), dấu phân cách, chữ cái đứng riêng và
# ký hiệu chú thích («1,*», «2,a»), số trang trong ngoặc («4(2)»), «284e293» (phông của Elsevier ghi gạch nối thành «e»). Từ hai chữ cái liền nhau trở lên là chữ, không phải số mũ («SD2», «1st»).
_THE = r"(?:\d{1,4}[a-z]?|[a-zA-Z]|[*†‡§¶#‖ǁ]+)"
_DANG_MU = re.compile(r"\s*[,;]?\s*(?:[%s+]?%s(?:[\s,;.%s+]{1,3}%s|(?<=\de)\d{1,4}|\(\d{1,4}\)|[*†‡§¶#‖ǁ])*[+%s,;.:)]?|\(\d{1,4}(?:\s?[,%s]\s?\d{1,4})*\)|\d\s?=)\s*\Z"
                      % (_GACH, _THE, _GACH, _THE, _GACH, _GACH))
_THAP_PHAN = re.compile(r"\d[.·]\d")              # «0.05» in nhỏ là số liệu của bảng, hình; Unicode không có dấu chấm mũ


# Chỗ hết câu khi số chú thích đứng giữa dấu chấm và câu sau: «treatment.²⁰ Prognosis», «care.¹²,¹⁴⁻¹⁶ We», «EA.¹⁹ ³⁷ In» (không cắt giữa hai số,
# vẫn cắt trước «¹⁸F-FDG»). `SAU_CAU` là điều kiện rộng bằng không, ghép được với khoảng trắng hay dấu xuống dòng; `HET_CAU.split(vb)` thay cho
# `re.split(r"(?<=[.!?])\s+", vb)` và cắt giống hệt ở chữ không có số mũ.
_MU_CAU = "[%s]" % _CHU_MU
SAU_CAU = (r"(?:(?<=[.!?])|(?:(?<=[.!?]%s)|(?<=%s)(?:%s))(?!\s+%s[%s⁻,;*†‡\s]*(?:\s|\Z)))"
           % (_MU_CAU, _MU_CAU, "|".join(r"(?<=[.!?]%s[%s⁻,;*†‡\s]{%d}%s)" % (_MU_CAU, _CHU_MU, n, _MU_CAU) for n in range(60)), _MU_CAU, _CHU_MU))
HET_CAU = re.compile(r"(?=\s)" + SAU_CAU + r"\s+")


def ve_thuong(s: str) -> str:
    """Ký tự mũ về số thường («10⁹» ⇒ «109») — chỉ để so khớp hai chuỗi, không để hiển thị."""
    return s.translate(_XUONG)


def khong_mu(s: str) -> str:
    """Ký tự mũ ⇒ khoảng trắng — cho phép dò mã, số đăng ký: `\\b` của biểu thức chính quy không đứng được giữa «NCT01234567» và «²⁰»."""
    return re.sub("[%s⁺⁻⁽⁾%s%s]+" % (_CHU_MU, _CHU_DUOI, _CHU_CAI_MU), " ", s)


def nfkc_giu_mu(s: str) -> str:
    """NFKC (gỡ chữ ghép «ﬁ», dấu tiếng Việt tổ hợp) mà giữ ký tự mũ: NFKC thường đổi «10⁹» thành «109», «0.85²⁰» thành «0.8520»."""
    return "".join(x if i % 2 else unicodedata.normalize("NFKC", x) for i, x in enumerate(re.split("([%s⁺⁻⁽⁾%s]+)" % (_CHU_MU, _CHU_CAI_MU), s or "")))


def len_mu(s: str) -> str:
    """Số in nhỏ phía trên ⇒ ký tự mũ; chữ không phải dạng số mũ hay số chú thích ⇒ giữ nguyên."""
    if not re.search(r"\d", s) or not _DANG_MU.match(s) or _THAP_PHAN.search(s):
        return s
    s = re.sub(r"[%s](?=\s*\d)" % _GACH, "⁻", s)
    s = re.sub(r"(?<=\d)[%s]\Z|(?<=\d)e(?=\d)" % _GACH, "⁻", s)
    return s.translate(_LEN)


def _trong_sup(x: str, dung_truoc: str = "") -> str:
    """Nội dung một thẻ <sup> của XML, HTML. Số mũ thập phân «g/m<sup>2.7</sup>», «SCr<sup>−1.154</sup>» ⇒ «g/m²·⁷», «SCr⁻¹·¹⁵⁴»; phân số
    «TJC<sup>1/2</sup>» ⇒ «TJC¹/²», còn «1<sup>1/2</sup> tháng» là hỗn số «1 1/2»; dãy pha chữ «15–18,e24» ⇒ nâng phần chỉ có số; nhãn không
    đổi được mà có số («S3.1.1-2», «V600E») ⇒ cách chữ đứng trước một khoảng trắng."""
    if re.fullmatch(r"\s*[+%s]?\s?\d{1,2}\.\d{1,4}\s*" % _GACH, x):
        return re.sub("[%s]" % _GACH, "⁻", x).replace(".", "·").translate(_LEN)
    if re.fullmatch(r"\s*[a-pr-z](?:[\s,]{1,3}[a-pr-z])*\s*", x):          # chữ cái chú thích: «SARs<sup>a</sup>», «<sup>a,b</sup>»
        return x.translate(_LEN)
    if re.fullmatch(r"\s*[()+%s](?:[\s,;]{0,2}[()+%s])?\s*" % (_GACH, _GACH), x):      # «Na<sup>+</sup>», «<sup>(</sup><sup>2</sup><sup>)</sup>»
        return re.sub("[%s]" % _GACH, "⁻", x).translate(_LEN)
    if re.fullmatch(r"\s*\d{1,3}\s?/\s?\d{1,3}\s*", x):
        return " " + x.strip() if dung_truoc.isdecimal() else x.translate(_LEN)
    moi, phan = len_mu(x), re.split(r"(\A\s*\.|[,;]\s*)", x)
    if moi == x and len(phan) > 1 and not re.search(r"[\[\]()]", x):      # «<sup>[29,36]</sup>» giữ nguyên cả cụm
        moi = "".join(y if i % 2 or _NAM.search(y) else _trong_sup(y) for i, y in enumerate(phan))
    return " " + x if moi == x and x[:1].isalnum() and re.search(r"\d", x) and dung_truoc and not dung_truoc.isspace() else moi


_CHI_SO_HAI = re.compile(r"(?<![A-Za-z])(?:(?:[SPF][apivtc]{1,3}|Et|Tc|V|P(?=C))?C?O|CHA[2₂]\s?DS)\Z")


def _chi_so_duoi(truoc: str, x: str, sau: str) -> bool:
    """Nhà xuất bản đặt chỉ số dưới của một ký hiệu thành số mũ: «CO<sup>2</sup>», «CHA<sup>2</sup>DS<sup>2</sup>-VASc», «vitamin B<sup>12</sup>»."""
    x = x.strip()
    return (x == "2" and (_CHI_SO_HAI.search(truoc) is not None or truoc.endswith("CHA") and sau.lstrip().startswith("DS"))
            or x == "12" and re.search(r"\b[Vv]itamin\s+B\Z", truoc) is not None)


# Ký hiệu gõ thẳng «²» trong chữ. «CO²», «VO²» đứng một mình có thể là «CO» rồi số tham khảo 2, nên chỉ nhận khi chữ quanh nó nói rõ.
_CHI_SO_GO = (r"(?<![A-Za-z])(?:(CHA)²(\s?DS)²|((?:[SPF][apivtc]{1,3}|Et|Tc)C?O|VO(?=²\s?(?:max|peak)\b)|(?<=tidal )CO)²)(?![%s])" % _CHU_MU)
_CHI_SO_GO_CHU, _CHI_SO_GO_HTML = re.compile(_CHI_SO_GO), re.compile("<[^>]*>|" + _CHI_SO_GO)


# ▼ KÝ HIỆU CÓ SỐ MŨ ▼ — khối này trùng từng ký tự ở `tools/so_mu.py` và `trinh_bay_chuan.py`; bảng `KY_HIEU` trùng bản JavaScript của dashboard.
# Chữ thuần không còn dấu vết số mũ («50 × 109/L» của PubMed, «kg/m2» gõ tay). Chỉ nhận mẫu mà cách đọc khác là vô nghĩa: «109/L» luôn là
# 10⁹ mỗi lít; «103/µL» có thể đúng là 103 tế bào nên chỉ nhận khi đứng sau dấu nhân. Mỗi mẫu có hai nhóm: (1) giữ nguyên, (2) nâng thành số
# mũ; ký tự nằm ngoài hai nhóm («^», ngoặc) bị bỏ. Viết bằng cú pháp chung của Python và JavaScript.
_CHU = "A-Za-zÀ-ỹ"
_HET = r"(?![0-9%s_]|[.,·][0-9])" % _CHU
_DV1 = r"(?:mg|g|[µμ]g|ng|pg|mL|ml|[µμ]L|L|mmol|[µμ]mol|nmol|mEq|U|IU|UI|kcal|kJ|m|cm|kg|W)"
_DV2 = r"(?:kg|mg|g|[µμ]g|mcg|ng|IU|UI|U|mL|ml|L|l|lít|min|phút|giờ|h|day|ngày|W|kcal|kJ|Gy|mCi|MBq|mmol|mol|cells|tế bào|người|patients?)"
_NOI = r"(?:\s?[·⋅.]\s?|\s)"
_NHANH = (r"(?<!I1 and )(?<!I1 và )(?<!I1\) and )(?<!I1, )(?<!I1/)"         # «I1 and I2 groups»: tên nhánh thử nghiệm, không phải thống kê I²
          r"(?<![Mm]ục )(?<!ACCORD )")                                     # «mục I2 của ACCORD»: mã mục của bảng kiểm báo cáo
KY_HIEU = (
    # luỹ thừa của 10 có dấu mũ: «10^9», «10^(-3)», «10*9/L» (UCUM), «10(9)/L» (PubMed cũ)
    r"((?:^|[^0-9])10)\s?\^\s?[({]?([-−–+]?[0-9]{1,2})[)}^]?(?![0-9])",
    r"((?:^|[^0-9.,])10)\*([0-9]{1,2})(?=\s?/\s?[A-Za-zµμ])",
    r"((?:^|[^0-9.,])10)\(([0-9]{1,2})\)(?=\s?/\s?[A-Za-zµμ]|\s?(?:cells|CFU|copies|tế bào|bản sao))",
    # sau dấu nhân: «× 10−3», «× 109/L», «x 106 tế bào»; «·» không tính là dấu nhân vì «1·10–1·26» của Lancet là khoảng 1,10 đến 1,26
    r"([×xX*]\s?10)([-−–][1-9]|−[1-9][0-9])(?![0-9%]|[.,·][0-9])",
    r"((?:^|[^%s])[Pp](?:[- ](?:trend|value|interaction))?\s?(?:[=<≤]|&lt;)\s?[0-9][0-9.,·]*\s?[×xX*]\s?10)([-–][1-9][0-9])(?![0-9%%]|[.,·][0-9])" % _CHU,
    r"([×xX*]\s?10)([2-9]|1[0-3])(?=\s?/\s?(?:[Ll]|[µμu][Ll]|m[Ll]|d[Ll]|mm|cm|kg|g|lít)(?![A-Za-zÀ-ỹ])"
    r"|\s?(?:cells?|CFU|cfu|copies|organisms?|platelets|tế bào|bản sao|tiểu cầu|bạch cầu|vi khuẩn|per|vg)(?![A-Za-zÀ-ỹ])"
    r"|\s?(?:IU|UI|U)\s?/\s?m?[Ll]|\s?(?:to|and|đến|và|-|–)\s?[<≤]?\s?[0-9][0-9.,]*\s?[×xX]\s?10)",
    r"((?:^|[^0-9.,])10)(9|12)(?=\s?/\s?(?:[Ll]|lít)(?![A-Za-zÀ-ỹ]))",
    # diện tích, thể tích: «cm2», «mm3», «kg/m2», «1,73 m2», «(m2)»
    r"((?:^|[^%s_])[cdkmµμ]m)\^?([23])%s" % (_CHU, _HET),
    # «B/m2» trong công thức gộp ước lượng là số bộ dữ liệu gán bổ sung ⇒ «/m2» chỉ đổi khi trước dấu gạch là đơn vị đo
    r"((?:(?:^|[^%s])(?:%s|[cm]?m[²³]?|Kg|grains|particles|spores|hạt)\s?/\s?|per |mỗi |(?:^|[^%s0-9.,])[0-9][0-9.,]*\s?)m)\^?([23])%s" % (_CHU, _DV2, _CHU, _HET),
    r"(\(\s?m)\^?([23])(?=\s?\))",
    # đơn vị có số mũ âm: «mL·kg−1·min−1»; «day» chỉ nhận dấu trừ thật vì «day-1» còn là ngày thứ nhất
    r"((?:^|[^%s])%s%s(?:kg|min|hr?|L|l|mL|ml|dL|s|m|phút|giờ))([-−–][123])%s" % (_CHU, _DV1, _NOI, _HET),
    # mức lọc cầu thận viết bằng số mũ âm: «mL·min−1·1,73 m−2», «mL/min/1.73 m-2»
    r"((?:^|[^%s])%s%smin)([-−–]1)(?=\s?[·⋅.]?\s?\[?1[.,·]73\s?m)" % (_CHU, _DV1, _NOI),
    r"((?:^|[^0-9.,])1[.,·]73\s?m\]?)([-−–]2)%s" % _HET,
    r"((?:^|[^%s])%s%s(?:day|d|ngày|week|tuần))(−[123])%s" % (_CHU, _DV1, _NOI, _HET),
    r"(⁻[¹²³]%s(?:kg|min|hr?|L|l|mL|ml|dL|s|m|day|d|phút|giờ|ngày|week|wk|month|year|yr|tuần|tháng|năm))([-−–][123])%s" % (_NOI, _HET),
    # thống kê: I², χ², τ², η², ω², σ², R²; «{tau2}», «"tau2"» trong khuôn câu là tên biến
    r"((?:^|[^%s0-9])%sI)(2)(?=\s*(?:[=:<>≤≥≈~¼…]|&[lg]t;)|\s?\(?\s?[0-9]{1,3}(?:[.,][0-9]+)?\s?%%|\s?\((?:%%|95)"
    r"|\s[0-9]{1,3}(?:[.,][0-9]+)?(?:[-–—,;)]|\s(?:phần trăm|với|và|ở)(?![%s]))"
    r"|[-\s]+(?:statistics?|values?|results?|tests?|was|were|is|of|and|index|thống kê|là|cao|thấp|từ|trên|dưới|lớn|nhỏ|không|đều|gần|khoảng|chỉ|đến|tới|theo"
    r"|cho|của|và|hoặc|rất|thường|vượt|bằng|nằm)(?![%s]))" % (_CHU, _NHANH, _CHU, _CHU),
    r"((?:[Hh]eterogeneity|[Ii]nconsistency|dị biệt|đồng nhất|nhất quán|thống kê|[Bb]áo cáo|[Bb]áo|[Đđ]ánh giá|[Đđ]o|[Gg]hi nhận|[Dd]ùng|[Nn]êu|[Nn]gưỡng"
    r"|bằng|dù|cả ở|cao|95%%|(?:assessed|measured|quantified|evaluated|calculated|estimated|expressed) (?:with|using|by|as|via)(?: the)?)[\s,(:—–]{1,4}I)(2)(?![0-9%s_])" % _CHU,
    r"((?:τ[2²]|[Tt]au[2²]|χ[2²]|[Cc]hi[2²]|Cochran Q|(?:^|[^%s])Q)\)?[\s,;/]{1,3}(?:và |and |hoặc |or )?I)(2)(?![0-9%s_])" % (_CHU, _CHU),
    r"((?:^|[^%s0-9])I)(2)(?=[\s,;/]{1,3}(?:và |and |hoặc |or )?(?:τ|[Tt]au|χ|[Cc]hi|Cochran|Q(?![%s])|khoảng dự báo|prediction interval))" % (_CHU, _CHU),
    # ô bảng chỉ có «I2»: ở đầu hàng thì ô kế bên phải là số, vì «| I2 | Introduction |» là mã mục của bảng kiểm ACCORD; chữ «I2» đứng
    # một mình không đủ căn cứ nên giữ nguyên
    r"((?<!\n)(?<!^)\|[^\S\n]*I)(2)(?=\s*(?:\||$))",
    r"((?:^|\n)[^\S\n]*\|[^\S\n]*I)(2)(?=[^\S\n]*\|[^\S\n]*(?:[0-9<>≤≥=≈~]|&[lg]t;))",
    r"((?:^|[^%s0-9])[IRr])\^(2)(?![0-9%s_*])" % (_CHU, _CHU),
    r"([χτσω]|ηp?|(?:^|[^%s_{\x22'])(?:[Cc]hi|[Tt]au|[Ee]ta))\^?(2)(?![0-9%s_]|[\s-]receptor)" % (_CHU, _CHU),
    r"((?:^|[^%s0-9])[Rr])(2)(?=\s*(?:[=<>≤≥≈]|&[lg]t;)\s*[-−]?(?:0?[.,][0-9]|[01](?![0-9.,])|[0-9.,]+\s?%%))" % _CHU,
    r"((?:[Aa]djusted|[Pp]seudo|Nagelkerke(?:['’]s)?|McFadden|[Hh]ệ số xác định|hiệu chỉnh)[\s-]R)(2)(?![0-9%s])" % _CHU,
    r"((?:regression|hồi quy)\s?\(R)(2)(?![0-9%s])" % _CHU,
    # ion, đồng vị phóng xạ, độ C
    r"((?:^|[^%s0-9])(?:Ca|Mg|Fe|Zn|Cu|Mn|Ba|Sr|Al|Cr|Pb|Hg|Cd|Ni))([23]\+)(?![0-9%s+])" % (_CHU, _CHU),
    r"((?:^|[\s(\[,;>]|(?:[Ll]ow|[Hh]igh)-)(?<!itamin )(?:Na|K|H|Li))(\+)(?![0-9%s+])" % _CHU,
    r"(⁺\s?/\s?(?:Na|K|H|Li))(\+)(?![0-9%s+])" % _CHU,
    r"((?:^|[^%s0-9.,]))(99m(?=Tc(?![a-zà-ỹ0-9]))|18(?=F-(?:[A-Z]|[Ff]l[ou]|tetraf|choline|piflu|fallyp|sodium))|6[78](?=Ga(?![a-zà-ỹ0-9]))"
    r"|177(?=Lu(?![a-zà-ỹ0-9]))|12[345](?=I(?![A-Za-zÀ-ỹ0-9]))|131(?=I(?![A-Za-zÀ-ỹ0-9]))|11(?=C-(?:PiB|PIB|acet|chol|meth))|13(?=N-(?:am|NH3))"
    r"|15(?=O-(?:H2O|water|nước))|64(?=Cu(?![a-zà-ỹ0-9]))|82(?=Rb(?![a-zà-ỹ0-9]))|89(?=Zr(?![a-zà-ỹ0-9]))|90(?=Y-)|111(?=In(?![a-zà-ỹ0-9]))"
    r"|201(?=Tl(?![a-zà-ỹ0-9]))|22[35](?=(?:Ra|Ac)(?![a-zà-ỹ0-9])))" % _CHU,
    r"([\[(])(18(?=F\\?(?:[\])]|\]-)[A-Za-z])|1[14](?=C\\?(?:[\])]|\]-)[A-Za-z])|6[48](?=(?:Ga|Cu)\\?(?:[\])]|\]-)[A-Z]))",                      # «[18F]FDG», «[11C]Pittsburgh», «[14C]metformin»
    # test hơi thở urê: «13C-UBT», «13C/14C», «13C or 14C urea»; «14C» của mục khuyến cáo (14A–14C) không đổi
    r"((?:^|[^%s0-9.,]))(1[34])(?=C(?:[-‐–]?\s?(?:UBT|ure|label|or |and |hoặc |và |NMR|HSQC)|\s?/\s?1[34]C)(?!\s?1[0-9][ABD]))" % _CHU,
    r"((?:hơi thở|test thở|[Uu]rê|[Uu]rea|breath tests?)\s\(?|[1¹][3³]C\s?/\s?)(1[34])(?=C(?![a-zà-ỹ0-9]))",
    r"([0-9]\s?)(o)(?=C(?![%s0-9]))" % _CHU,
)
# Giữ nguyên từng ký tự: địa chỉ trang, DOI, ảnh nhúng (chữ base64 có cả «8t/m3/NQ»), mã nội dòng, đích liên kết, thẻ HTML, và câu trích đang
# nói về chính lỗi này («bản văn bản in «0.5×109 per litre», mất định dạng số mũ»).
KY_HIEU_GIU = (r"((?:https?://|www\.)\S+|\b10\.[0-9]{4,9}/\S+|data:[a-z]+/[^\s\x22')<>]+|`[^`]*`|\[\[[^\]|]*|\]\([^)]*\)|</?[A-Za-z][^<>]*>"
               r"|«[^»]*»(?=[^.;»]{0,40}số mũ))")
KY_HIEU_CO = (r"10\s?[\^*(]|[×xX*]\s?10[-−–0-9]|10(?:9|12)\s?/|m\^?[23]|[gnhLlsmtờydkr\]][-−–][123]|[IRr]\^?2|(?:[χτσω]|ηp?|hi|au|ta)\^?2|[23]\+|(?:Na|K|H|Li)\+"
              r"|[0-9]m?(?:Tc|F|Ga|Lu|I|C|N-|O-|Cu|Rb|Zr|Y-|In|Tl|Ra|Ac)|oC")      # lọc nhanh: dòng không có dấu hiệu nào thì khỏi dò bảng
_NANG = str.maketrans("0123456789+-−–mo", "⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻⁻⁻ᵐ°")
_RX_KY_HIEU, _RX_GIU, _RX_CO = tuple(re.compile(x) for x in KY_HIEU), re.compile(KY_HIEU_GIU), re.compile(KY_HIEU_CO)


def chuan_ky_hieu(s: str) -> str:
    """Trả lại số mũ cho chữ thuần ở các mẫu chắc chắn trong `KY_HIEU`: «50 × 109/L» ⇒ «50 × 10⁹/L», «kg/m2» ⇒ «kg/m²», «I2 = 45%» ⇒ «I² = 45%»,
    «Ca2+» ⇒ «Ca²⁺». Chỉ đổi dạng ký tự; chạy lại không đổi gì thêm."""
    if not s or not _RX_CO.search(s):
        return s
    phan = _RX_GIU.split(s)
    for i in range(0, len(phan), 2):              # phần lẻ là chỗ phải giữ nguyên
        dong = phan[i].split("\n")
        co = [_RX_CO.search(d) is not None for d in dong]
        # Tệp dài chỉ dò các dòng có dấu hiệu cùng dòng kề trên, kề dưới (đơn vị bị ngắt dòng «kg/» rồi «m2» vẫn nhận ra)
        gan, ra = [any(co[max(0, j - 1):j + 2]) for j in range(len(dong))], []
        for do, nhom in groupby(range(len(dong)), gan.__getitem__):
            khoi = "\n".join(dong[j] for j in nhom)
            for rx in _RX_KY_HIEU if do else ():
                khoi = rx.sub(lambda m: m[1] + m[2].translate(_NANG), khoi)
            ra.append(khoi)
        phan[i] = "\n".join(ra)
    return "".join(phan)


# Times New Roman của macOS chỉ có ¹ ² ³; ⁰ ⁴–⁹ ⁻ ⁺ bị vẽ bằng phông khác nên «¹⁸F», «10⁻³» lệch cỡ. Khai lại đúng tên phông này: chữ thường vẫn là
# Times New Roman, riêng số mũ và chỉ số dưới lấy trọn từ STIX Two Text (có sẵn trên macOS, cùng dáng Times). Máy Windows không có STIX thì dùng
# chính Times New Roman, vốn đủ các ký tự này. Mọi trang HTML, bản in PDF và kho Obsidian dùng chung khối này.
_KIEU_TIMES = (("100 500", "normal", "", "PSMT"), ("600 900", "normal", " Bold", "PS-BoldMT"),
               ("100 500", "italic", " Italic", "PS-ItalicMT"), ("600 900", "italic", " Bold Italic", "PS-BoldItalicMT"))
_STIX = 'local("STIX Two Text"),local("STIXTwoText"),'
CSS_SO_MU = "".join(
    '@font-face{font-family:"Times New Roman";font-weight:%s;font-style:%s;src:%slocal("Times New Roman%s"),local("TimesNewRoman%s")%s}\n'
    % (dam, kieu, ('local("STIX Two Text Italic"),local("STIXTwoText-Italic"),' if kieu == "italic" else "") + _STIX if mu else "",
       ten, ma, ";unicode-range:U+00B2-00B3,U+00B9,U+1D43-1D61,U+2070-209F" if mu else "")
    for mu in (False, True) for dam, kieu, ten, ma in _KIEU_TIMES)


def gan_phong_so_mu(html: str) -> str:
    """Trang HTML dùng Times New Roman ⇒ thêm `CSS_SO_MU` vào cuối <head> (không có <head> thì sau thẻ <style> đầu tiên). Luỹ đẳng;
    trang không dùng Times New Roman giữ nguyên."""
    if "Times New Roman" not in html or "U+2070-209F" in html:
        return html
    khoi = "<style>\n" + CSS_SO_MU + "</style>\n"
    for moc in ("</head>", "</style>"):
        i = html.find(moc)
        if i >= 0:
            i += len(moc) if moc == "</style>" else 0
            return html[:i] + khoi + html[i:]
    return html
# ▲ KÝ HIỆU CÓ SỐ MŨ ▲


_MUOI_MU = re.compile(r"(?<![0-9.,·])10([⁻⁺]?[%s]{1,2})(?![%s])" % (_CHU_MU, _CHU_MU))
_MU_DON_VI = re.compile(r"(?<=[^\W\d_])[²³](?![%s])" % _CHU_MU)


def _de_doc_so(s: str) -> str:
    return _MUOI_MU.sub(lambda m: "10" + ve_thuong(m[1]), chuan_ky_hieu(s or ""))


def doc_so(s: str) -> str:
    """Chữ của HỒ SƠ (bảng, bản tóm tắt) ở dạng để rút số. Luỹ thừa của 10 viết liền: «10⁹», «10^9», «× 109/L» cùng ra «109», nên 10⁶ với 10⁹ vẫn là
    hai số khác nhau. Số mũ khác và số chú thích thì bỏ: «0,85²⁰» ⇒ «0,85», «kg/m²» ⇒ «kg/m». Không gọi sau NFKC: NFKC đổi «0,85²⁰» thành «0,8520»."""
    return khong_mu(_de_doc_so(s))


def doc_so_bai(s: str) -> str:
    """Chữ của BÀI ở dạng để rút số, đọc rộng hơn `doc_so`: «m²», «CO₂» giữ thêm số 2 để bản tóm tắt cũ gõ «m2», «CO2» không bị báo thiếu số."""
    s = _MU_DON_VI.sub(lambda m: ve_thuong(m[0]), _de_doc_so(s))
    return khong_mu(s.translate(_DUOI_XUONG))


# ───────────────────────────── PDF ─────────────────────────────
_HIEN = {b"Tj", b"TJ", b"'", b'"'}
_DOI_CHO = {b"Tm", b"Td", b"TD", b"T*", b"Ts"}
CO = (0.40, 0.88)                                 # cỡ số mũ so với chữ kề; đo ở kho: 0,50–0,85
NHO = (0.15, 0.80)                                # độ nhô so với cỡ chữ kề; đo ở kho: 0,22–0,45
CO_CHAT, NHO_CHAT = (0.50, 0.75), (0.30, 0.60)    # số đứng riêng giữa hai khoảng trắng phải chặt hơn («7 of 7» ở chân trang)
_NAM = re.compile(r"(?<!\d)(?:19|20)\d\d(?!\d)")


def _chen_moc(lenh_goc: list) -> list:
    """Lặp lại lệnh Tf đang dùng trước mỗi lệnh hiện chữ đứng sau một lần dời chỗ ⇒ pypdf trả mảnh riêng cho mỗi vị trí."""
    ra, phong, doi, ngan = [], None, False, []
    for toan_hang, lenh in lenh_goc:
        if lenh == b"q":
            ngan.append(phong)
        elif lenh == b"Q":
            phong = ngan.pop() if ngan else phong
        elif lenh == b"Tf":
            phong, doi = toan_hang, False
        elif lenh in _DOI_CHO:
            doi = True
        elif lenh in _HIEN:
            if phong is not None and (doi or lenh in (b"'", b'"')):
                ra.append((list(phong), b"Tf"))
            doi = False
        ra.append((toan_hang, lenh))
    return ra


def _manh(trang) -> tuple:
    """([(chữ, cỡ thật, đường nền, góc, hoành độ đầu mảnh)], chữ trả về) của một trang."""
    from pypdf.generic import ContentStream, NameObject
    nd = trang.get("/Contents")
    nd = nd.get_object() if nd is not None else None
    if nd is None:
        return [], trang.extract_text() or ""
    cs = nd if isinstance(nd, ContentStream) else ContentStream(nd, trang.pdf, "bytes")
    if not re.search(rb"Tj|TJ|['\"]", cs.get_data()):
        return [], trang.extract_text() or ""
    cs.operations = _chen_moc(cs.operations)
    trang[NameObject("/Contents")] = cs
    manh, nho, nho_hien, ngan = [], [0.0], [0.0], []

    def truoc(lenh, th, _cm, _tm):
        if lenh == b"Ts":
            nho[0] = float(th[0]) if th and isinstance(th[0], (int, float)) else 0.0
        elif lenh == b"q":
            ngan.append(nho[0])
        elif lenh == b"Q":
            nho[0] = ngan.pop() if ngan else 0.0
        elif lenh in _HIEN:
            nho_hien[0] = nho[0]

    def chu(t, cm, tm, _phong, co):
        if t:
            a, b = tm[0] * cm[0] + tm[1] * cm[2], tm[0] * cm[1] + tm[1] * cm[3]
            c, d = tm[2] * cm[0] + tm[3] * cm[2], tm[2] * cm[1] + tm[3] * cm[3]
            e, f = tm[4] * cm[0] + tm[5] * cm[2] + cm[4], tm[4] * cm[1] + tm[5] * cm[3] + cm[5]
            cao, ngang = math.hypot(c, d) or 1.0, math.hypot(a, b) or 1.0
            manh.append((t, abs(co or 0.0) * cao, (e * c + f * d) / cao + nho_hien[0] * cao, round(math.degrees(math.atan2(b, a))),
                         (e * a + f * b) / ngang))
    return manh, trang.extract_text(visitor_operand_before=truoc, visitor_text=chu) or ""


def _so_voi(x: tuple, nen: tuple) -> tuple:
    return (x[1] / nen[1], (x[2] - nen[2]) / nen[1]) if nen[1] > 0 and nen[3] == x[3] else (0.0, 0.0)


def _la_nen(x: tuple, nen: tuple) -> bool:
    ty, cao = _so_voi(x, nen)
    return CO[0] <= ty <= CO[1] and NHO[0] <= cao <= NHO[1]


def _nen_cua_dong(dong: list) -> list:
    """Với mỗi mảnh của MỘT dòng: chữ nền của nó (gần nhất bên trái, không có thì bên phải) nếu mảnh nhỏ và nhô, ngược lại None."""
    ra: list = [None] * len(dong)
    co = [x[1] for x in dong if x[0].strip()]
    if not co or min(co) > CO[1] * max(co):
        return ra                                 # cả dòng một cỡ chữ ⇒ không có số mũ
    for i, x in enumerate(dong):
        if not x[0].strip() or len(x[0].strip()) > 40:
            continue
        for phia in (range(i - 1, -1, -1), range(i + 1, len(dong))):
            for j in phia:
                if not dong[j][0].strip():
                    continue
                if _la_nen(x, dong[j]):
                    ra[i] = dong[j]
                    break
                if dong[j][1] > x[1] / CO[1]:
                    break                         # chữ lớn hơn, cùng dòng, nhưng không thấp hơn ⇒ mảnh này không phải số mũ
            if ra[i] is not None:
                break
    return ra


_HEP, _RONG = frozenset("iljtfrI.,;:'|!()[]{}/\\ -·’‘"), frozenset("mwMW%—@")


def _be_ngang(s: str) -> float:
    """Bề ngang ước lượng của chuỗi, tính theo cỡ chữ."""
    return sum(0.30 if c in _HEP else 0.85 if c in _RONG else 0.68 if c.isupper() else 0.51 for c in s)


def _noi_dong(manh: list) -> list:
    """Bỏ chỗ xuống dòng mà pypdf chèn quanh một số mũ nhô cao («100,000/mm⏎3⏎) associat»): pypdf ngắt dòng khi độ nhô vượt 0,8 lần cỡ
    chữ NHỎ. Chỉ nối khi mảnh nhỏ, nhô, đứng sát bên phải chữ nền; chỗ xuống dòng SAU số mũ chỉ bỏ khi chữ kế tiếp về đúng đường nền."""
    ds: list = []
    for x in manh:                                # dấu xuống dòng là một mảnh riêng mang vị trí của mảnh SAU ⇒ trả nó về cuối mảnh trước
        if x[0].strip("\n") == "" and x[0] and ds:
            ds[-1] = (ds[-1][0] + x[0],) + ds[-1][1:]
        elif x[0]:
            ds.append(x)
    for i in range(len(ds) - 1):
        nen, x = ds[i], ds[i + 1]
        if not nen[0].endswith("\n") or not nen[0].strip() or not _la_nen(x, nen):
            continue
        mep = nen[4] + _be_ngang(nen[0].rstrip()) * nen[1]
        if not nen[4] < x[4] or abs(x[4] - mep) > max(1.2 * nen[1], 0.35 * (mep - nen[4])):
            continue
        ds[i] = (nen[0].rstrip("\n"),) + nen[1:]
        j = i + 1
        while j + 1 < len(ds) and not ds[j][0].endswith("\n") and abs(ds[j + 1][2] - x[2]) <= 0.1 * nen[1] and ds[j + 1][1] <= nen[1] * CO[1]:
            j += 1
        if j + 1 < len(ds) and ds[j][0].endswith("\n"):
            cuoi, sau = ds[j], ds[j + 1]
            ho = sau[4] - cuoi[4] - _be_ngang(cuoi[0].strip()) * cuoi[1]
            if sau[3] == nen[3] and abs(sau[2] - nen[2]) <= 0.12 * nen[1] and -0.6 * nen[1] <= ho <= 3 * nen[1]:
                ds[j] = (cuoi[0].rstrip("\n") + (" " if ho > 0.14 * nen[1] and not sau[0][:1].isspace() else ""),) + cuoi[1:]
    return ds


def ghep(manh: list) -> str:
    """Ghép các mảnh thành chữ, đổi dãy mảnh nhỏ và nhô thành ký tự mũ. Hàm thuần."""
    manh, ra, dau = _noi_dong(manh), [], 0
    while dau < len(manh):
        cuoi = next((k for k in range(dau, len(manh)) if manh[k][0].endswith("\n")), len(manh) - 1) + 1
        dong, i = manh[dau:cuoi], 0
        dau, nen = cuoi, _nen_cua_dong(dong)
        while i < len(dong):
            if nen[i] is None:
                ra.append(dong[i][0])
                i += 1
                continue
            j = i
            while j + 1 < len(dong) and (nen[j + 1] is not None or (not dong[j + 1][0].strip() and j + 2 < len(dong) and nen[j + 2] is not None)):
                j += 1
            chu, truoc, sau = "".join(x[0] for x in dong[i:j + 1]), "".join(ra[-24:])[-24:], "".join(x[0] for x in dong[j + 1:j + 25])
            ra_mu = _dat_mu(chu, truoc, sau, _so_voi(dong[i], nen[i]))
            if ra_mu is None:
                ra.append(chu)
            else:
                bo_trang, moi = ra_mu
                if bo_trang and ra:
                    ra[-1] = ra[-1].rstrip(" \u00a0")
                ra.append(moi)
            i = j + 1
    return "".join(ra)


def _dat_mu(chu: str, truoc: str, sau: str, hinh: tuple):
    """(bỏ khoảng trắng đứng trước?, chữ mới) của một dãy mảnh nhô; None ⇒ không phải số mũ, giữ nguyên. `sau` = phần còn lại của dòng."""
    moi = len_mu(chu)
    if moi == chu or _NAM.search(chu):
        return None                               # «NO. 10, 2025» ở đầu trang tạp chí: năm không phải số chú thích
    if re.match(r"\s*[/⁄]\s*\d", sau) and not re.search(r"\d\Z|[A-Za-z]\Z", truoc.rstrip()):
        return None                               # «1⁄2» viết kiểu phân số: tử số không phải số mũ
    dau_dong = not truoc or truoc.endswith("\n")
    if dau_dong and (re.match(r"\s*\|", sau) or not re.search(r"\w", sau) and "\n" not in chu):
        return None                               # «2956 | MAY et al.» là số trang; số đứng một mình trên dòng là ô bảng
    rong_truoc, rong_sau = truoc[-1:].isspace() or chu[:1].isspace() or not truoc, chu[-1:].isspace() or sau[:1].isspace() or not sau
    if rong_truoc and rong_sau and truoc.strip() and not (CO_CHAT[0] <= hinh[0] <= CO_CHAT[1] and NHO_CHAT[0] <= hinh[1] <= NHO_CHAT[1]):
        return None
    tien_to = rong_truoc and sau[:1].isalpha() and not chu[-1:].isspace()      # «¹⁸F-FDG», «²Department»: số đứng đầu một từ
    if dau_dong or tien_to:
        return False, moi
    moi = moi.strip(" \u00a0") + (" " if chu[-1:] in " \u00a0" or sau[:1].isalpha() else "") if "\n" not in moi else moi.lstrip(" \u00a0")
    return True, moi


def _tron(s: str) -> str:
    """Chuỗi chỉ còn ký tự, để tự kiểm không mất chữ: ký tự mũ về số thường, mọi dấu gạch là một (gồm «e» giữa hai số), bỏ khoảng trắng."""
    return re.sub(r"\s+", "", re.sub(r"[%s]|(?<=\d)e(?=\d)" % _GACH, "-", ve_thuong(s)))


def chu_trang(trang) -> str:
    """Chữ của một trang PDF (đối tượng trang của pypdf) với số mũ, số chú thích đúng dạng. Thay cho `trang.extract_text()`."""
    try:
        manh, thuong = _manh(trang)
        ra = ghep(manh) if manh else thuong
    except Exception:  # noqa: BLE001 — trang lạ ⇒ đọc như trước, không mất chữ
        return trang.extract_text() or ""
    return ra if _tron(ra) == _tron(thuong) else thuong


# ───────────────────────────── XML (JATS, PubMed) ─────────────────────────────
_TRONG_DONG = frozenset(
    "bold italic sc sup sub underline overline strike monospace roman sans-serif fixed-case styled-content named-content abbrev xref ext-link uri email "
    "private-char inline-formula inline-graphic alternatives tex-math milestone-start milestone-end index-term target ruby rb rt i b u em strong span "
    "math mrow mi mn mo ms mtext msub msup msubsup mfrac msqrt mroot mover munder munderover mstyle mfenced mpadded menclose semantics".split())
_BO_XML = frozenset({"annotation", "annotation-xml", "object-id"})
_NGAT = "\x1f"                                    # chỗ ngắt khối thật (đoạn, ô bảng), để phân biệt với dấu xuống dòng do tệp XML tự ngắt quanh thẻ
_TRANG = " \t\r\n\xa0\u2009\u200a\u202f"
_XUONG_DONG = r"[%s]*\n[%s]*" % (_TRANG, _TRANG)
_CACH = r"[^\S%s]" % _NGAT                         # khoảng trắng trong cùng một khối: `\s` khớp cả dấu ngắt khối, sẽ nối hai ô bảng «5⁵», «–», «¹» thành «5⁵⁻¹»
_SO_CHU_THICH = re.compile(r"\d{1,4}[a-z]?(?:(?:\s*[,;%s]\s*|\s+)\d{1,4}[a-z]?)*\)?" % _GACH)   # một số, hoặc cả dãy trong một thẻ: «20 21», «14–22 36», «19)»
_CHU_CHU_THICH = re.compile(r"[a-pr-z](?:[\s,]{1,3}[a-pr-z])*")                   # chữ cái chú thích của bảng: «a», «a,b»
_NHAN_CHU_THICH = re.compile(r"[A-Za-z]{1,2}|\d{1,3}")                            # nhãn của một chú thích: «a», «12»; dấu «*», «†» vốn đã đứng cao
_DS_CHU = re.compile(r"[\[(](?:\s*[a-z]\s*[,;]?)*\s*\Z")                          # «(a, b)»: chữ cái đã nằm trong ngoặc
_LOAI_CHU_THICH = frozenset({"bibr", "ref", "fn", "table-fn", "aff", "author-notes", "corresp"})
_THAM_KHAO = frozenset({"bibr", "ref"})
_TAC_GIA = frozenset({"name", "string-name", "collab", "etal"})
_TRICH_DAN = frozenset({"element-citation", "mixed-citation", "citation", "nlm-citation"})
_MA_BAI = {"doi": "doi: ", "pmid": "PMID: ", "pmcid": "PMCID: "}
_CO_NHAN = re.compile(r"(?:pmid|pubmed|pmcid|pmc|doi|doi\.org/)[\s:]*\Z", re.I)
_LIEN_KET = frozenset({"xref", "ext-link", "uri", "email", "named-content"})
_DS_SO = re.compile(r"[\[(](?:[\d\s,;*†‡%s]|\[[\d\s,;%s]*\])*\Z" % (_GACH, _GACH))      # đang trong danh sách số có ngoặc: «[13, », «(4–», «(8*,11,», «[[5], [7],»
_DAY_MU = re.compile(r"[%s]\s*(?:[,;⁻%s]\s*)?\Z" % (_CHU_MU, _GACH))             # đang trong một dãy số chú thích: «¹⁵,», «¹–», «¹⁵ »; «<sup>–</sup>» là «⁻»
_DINH_CHU = re.compile(r"[\w)\]%°*†‡§¶⁎?!][.,;:?!'\"”“’»)\]%*†‡§¶⁎]{0,3}\Z")
_CHI_NGAN = re.compile(r"[\s,;%s]*" % _GACH)
# Số tham khảo gõ thẳng trong chữ, không có thẻ nào: «abdominal pain.18 On the other hand», «identified.4,9–11,14 Overall». Chỉ nhận số dính sau dấu chấm
# của một từ thường đứng riêng (địa chỉ trang, DOI, «Suppl.1» không phải), rồi tới câu mới hoặc hết đoạn. Đọc hết 34 chỗ khớp ở kho 27/12/2026 (22 bài): đều đúng.
_SO_TRAN = r"(?<![^\s(>])([a-z]{4,}\.)([1-9]\d{0,2}(?:\s?[,%s]\s?[1-9]\d{0,2})*)(?=\s+[A-Z][a-z]*[\s,-]|\s*(?:%s))"
_SO_TRAN_CHU = re.compile(_SO_TRAN % (_GACH, r"\n|\Z"))
_SO_TRAN_HTML = re.compile(r"<[^>]*>|" + _SO_TRAN % (_GACH, r"</(?:p|td|th|li|div|h\d|figcaption|caption|title)\b"))
_DAN_SO = re.compile(r"\b(?:refs?\.?|references?|citations?)\s+\Z", re.I)          # «(ref. 36)», «References 27, 51»: số thường


def _ten(el) -> str:
    return el.tag.rsplit("}", 1)[-1].rsplit(":", 1)[-1] if isinstance(el.tag, str) else ""


def tra_dau_ngan(goc) -> list:
    """XML của nhóm tạp chí BMJ trên PMC làm rơi hai dấu ngăn của trích dẫn có dãy: «17 20–22 32» thành <xref>1720</xref><xref>22 32</xref>, bỏ thẻ
    xong là tài liệu 1720. Trả lại ngay trên cây: khoảng trắng đầu tiên trong thẻ (số lớn hơn số tài liệu của bài, trái thứ tự tăng dần, hoặc khác tài
    liệu mà thẻ trỏ tới, và chỉ có MỘT cách tách hợp lệ) và dấu gạch giữa hai thẻ sát nhau. Chỉ xét thẻ không có <sup>, và chỉ khi cả bài theo đúng lối
    ấy: danh sách viết bằng khoảng trắng trong thẻ, không còn dấu phẩy hay dấu gạch nào, mọi cặp số sát nhau cách nhau từ 2 trở lên (không ai viết dãy
    «12–13»). Đối chứng bằng câu có đếm bài: «moderate for 49» dẫn «24|6870 71 73 77», đọc là «24–68 70 71 73 77» thì đúng 49 bài. Đo ở kho 27/12/2026:
    125 số ghép và 415 dấu gạch ở 51 bài. Trả về các chỗ đã sửa."""
    nhan: dict = {}
    for r in goc.iter():
        if _ten(r) == "ref":
            so = re.search(r"\d+", "".join("".join(x.itertext()) for x in r if _ten(x) == "label"))
            nhan[r.get("id")] = int(so[0]) if so else len(nhan) + 1
    tong, chuoi, bang_cach = max(nhan.values(), default=0), [], False
    for cha in goc.iter():
        truoc = None                                      # thẻ số tham khảo đứng sát ngay trước, trong cùng chuỗi
        for c in cha:
            chu = "".join(c.itertext()) if _ten(c) == "xref" and c.get("ref-type") in _THAM_KHAO else ""
            if re.search(r"\d\s*[,;%s]\s*\d" % _GACH, chu) or truoc is not None and chu and re.fullmatch(r"\s*[,;%s]\s*" % _GACH, truoc.tail or ""):
                return []
            bang_cach |= re.search(r"\d\s+\d", chu) is not None
            if not re.fullmatch(r"\s*\d+(?:\s+\d+)*\s*", chu) or any(_ten(e) == "sup" for e in c.iter()):
                truoc = None
                continue
            so = [[e, m, nhan.get(c.get("rid")), None] for e in c.iter() for m in re.finditer(r"\d+", e.text or "")]
            if truoc is None or truoc.tail:
                chuoi.append(so)
            else:
                so[0][3] = truoc                          # không có gì giữa hai thẻ: chỗ rơi dấu gạch
                chuoi[-1] += so
            truoc = c
    sua, gach = [], []
    for day in chuoi:
        cu = 0
        for k, (e, m, tro, sat) in enumerate(day):
            t, ke = m[0], day[k + 1] if k + 1 < len(day) else None
            san = cu + (2 if sat is not None else 1)
            tran = int(ke[1][0]) - 1 if ke and cu < int(ke[1][0]) <= tong else tong
            cach = [(int(t[:i]), int(t[i:])) for i in range(1, len(t)) if t[i] != "0" and san <= int(t[:i]) < int(t[i:]) <= tran]
            khop = [c for c in cach if tro in c]
            cach = khop if len(khop) == 1 else cach
            nguyen = san <= int(t) and (int(t) <= tran or tro == int(t))        # số này tự nó đã hợp lệ
            if not nguyen or tro not in (None, int(t)) and (k == 0 or day[k - 1][0] is not e) and khop and khop == cach:
                if len(cach) != 1:
                    return []
                sua.append((e, m, "%d %d" % cach[0]))
                t = str(cach[0][1])
            cu = int(t)
            if sat is not None:
                gach.append((sat, m[0]))
    if not gach or not bang_cach:
        return []
    for e, m, moi in reversed(sua):
        e.text = e.text[:m.start()] + moi + e.text[m.end():]
    for the, _ in gach:
        the.tail = "–"
    return [(m[0], moi) for _, m, moi in sua] + [("".join(the.itertext()).split()[-1] + "|" + t, "–") for the, t in gach]


def chu_thich_mu(goc) -> set:
    """Các thẻ <xref> mang số tài liệu tham khảo, số chú thích được in nhỏ phía trên mà XML không đặt trong <sup>: số dính ngay sau chữ
    («treatment.<xref>20</xref>», «assays.<xref>20 21</xref>») hoặc chỉ cách chữ bằng dấu xuống dòng do XML tự ngắt. Số cách chữ một khoảng trắng
    («in RA <xref>22</xref>. The») chỉ nhận khi bài chủ yếu trích dẫn bằng số mũ, nên cần đưa cả bài vào. Các số nối nhau bằng dấu phân cách là
    một dãy, cùng theo số đứng đầu dãy: «[1,2,…,30]» là số thường tới hết. Số đứng đầu ô bảng, đầu đoạn là số thường. Chữ cái chú thích của
    bảng («Very low<xref>c</xref>») cũng là chữ in nhỏ phía trên."""
    tra_dau_ngan(goc)
    mu, cho, dem = set(), [], [0, 0]                      # chờ xét theo kiểu cả bài; [số lần trích bằng số mũ, số lần trích trong ngoặc]
    truoc, ngan, dang = "", False, False                  # chữ đứng trước trong cùng khối; từ số trước tới đây chỉ có dấu phân cách?; số trước là gì

    def them(s) -> None:
        nonlocal truoc, ngan
        if s:
            truoc, ngan = (truoc + s)[-400:], ngan and _CHI_NGAN.fullmatch(s) is not None

    def xet(la_tham_khao: bool):
        """True: số mũ; False: số thường; None: chờ xem cả bài."""
        if _DS_SO.search(truoc):
            dem[1] += 1
            return False
        gan = truoc.rstrip()
        if not gan or _DAN_SO.search(truoc):
            return False
        if _DAY_MU.search(truoc) or _DINH_CHU.search(gan if re.search(r"\n\s*\Z", truoc) else truoc):
            return True
        return None if la_tham_khao and truoc != gan and _DINH_CHU.search(gan) else False

    def di(e) -> None:
        nonlocal truoc, ngan, dang
        ten = _ten(e)
        if not ten or ten in _BO_XML:
            return
        khoi = ten not in _TRONG_DONG
        if khoi:
            truoc, ngan = "", False
        chu = "".join(e.itertext()) if ten in ("sup", "tex-math", "xref") else ""
        co_sup = ten == "xref" and any(_ten(c) == "sup" for c in e.iter())
        if ten in ("sup", "tex-math"):
            them(_trong_sup(chu) if ten == "sup" else "x")
            dem[0] += any(_ten(c) == "xref" and c.get("ref-type") in _THAM_KHAO for c in e.iter())
        elif (ten == "xref" and e.get("ref-type") in _LOAI_CHU_THICH and _SO_CHU_THICH.fullmatch(chu.strip()) and not _NAM.search(chu) and not co_sup):
            la_tham_khao = e.get("ref-type") in _THAM_KHAO
            if not ngan:
                dang = xet(la_tham_khao)
            if dang:
                mu.add(e)
                dem[0] += la_tham_khao
            elif dang is None:
                cho.append(e)
            truoc, ngan = (truoc + (len_mu(chu) if dang else chu))[-400:], True
        elif (ten == "xref" and e.get("ref-type") in _LOAI_CHU_THICH - _THAM_KHAO and _CHU_CHU_THICH.fullmatch(chu.strip()) and not co_sup
              and truoc.strip() and not _DS_CHU.search(truoc)):
            mu.add(e)                                     # «Very low<xref ref-type="table-fn">c</xref>»: chú thích của bảng, tạp chí in nhỏ phía trên
            them(_trong_sup(chu))
        else:
            if ten == "xref" and e.get("ref-type") in _THAM_KHAO:
                dem[0] += co_sup
                dem[1] += chu.lstrip().startswith(("[", "("))
            them(e.text)
            for c in e:
                di(c)
                them(c.tail)
        if khoi:
            truoc, ngan = "", False

    di(goc)
    if dem[0] > dem[1]:
        mu.update(cho)
    return mu


def _vancouver(e, doc) -> str:
    """Mục tham khảo chỉ có các ô rời, không có dấu câu («Guan|W|The burden|Eur Respir J|2019|53|2|180») ⇒ câu theo kiểu Vancouver: «Guan W. The
    burden. Eur Respir J. 2019;53(2):180.». Ô không nằm trong khuôn thì giữ ở cuối câu; `doc` đọc chữ của một phần tử."""
    o: dict = {}
    for c in e:
        o.setdefault(_ten(c), []).append(" ".join(doc(c).split()))
    def lay(*ten) -> str:
        return ", ".join(x for t in ten for x in o.pop(t, []) if x)
    tg, bien = lay("person-group", *_TAC_GIA), lay("article-title", "chapter-title", "part-title", "data-title")
    nguon, lan, nxb = lay("source"), lay("edition"), ": ".join(x for x in (lay("publisher-loc"), lay("publisher-name")) if x)
    ngay = " ".join(x for x in (lay("year"), lay("month"), lay("day")) if x)
    tap, so, trang = lay("volume"), lay("issue"), "–".join(x for x in (lay("fpage"), lay("lpage")) if x) or lay("page-range")
    trang = ", ".join(x for x in (trang, lay("elocation-id")) if x)
    so = tap + (f"({so})" if so else "") + (f":{trang}" if trang and (tap or so) else f"p. {trang}" if trang else "")
    ma = ["; ".join(o.pop("pub-id", []))]
    cau = [tg, bien, nguon, lan, "; ".join(x for x in (nxb, ngay + (";" if ngay and tap else "; " if ngay and so else "") + so) if x), *(x for v in o.values() for x in v), *ma]
    return " ".join(x if x[-1] in ".?!" else x + "." for x in cau if x)


_TEX = dict(zip("alpha beta gamma delta epsilon zeta eta theta iota kappa lambda mu nu xi pi rho sigma tau upsilon phi chi psi omega Gamma Delta Theta Lambda Xi Pi "
                "Sigma Phi Psi Omega times pm cdot ast le leq ge geq approx sim ne neq infty sum surd permil lbrack rbrack prime div circ to".split(),
                "αβγδεζηθικλμνξπρστυφχψωΓΔΘΛΞΠΣΦΨΩ×±·*≤≤≥≥≈∼≠≠∞Σ√‰[]′÷°→"))
_TEX_BO = frozenset("left right rm mathrm text textrm textit textbf mathbf mathit mathsf mathop mathnormal hbox mbox limits displaystyle eqalign cr widehat hat bar overline "
                    "operatorname".split())


def _mu_cong_thuc(x: str) -> str:
    """Số mũ của công thức; phần không có ký tự mũ thì ghi «^»: «e^(a+b)», «R^T»."""
    x = x.strip()
    moi = _trong_sup(x) if x else x
    return moi if moi != x or len(x) < 2 and not x.isalnum() else f"^({x})" if len(x) > 1 else f"^{x}"


def _latex(s: str) -> str:
    """Công thức chỉ có dạng LaTeX ⇒ chữ đọc được: «\\frac{{d}^{2}}{2}\\times \\beta» ⇒ «d²/2 × β». Bỏ phần khai báo gói; lệnh lạ giữ tên."""
    m = re.search(r"\\begin\{document\}(.*?)\\end\{document\}", s, re.S)
    s = re.sub(r"\\(?:begin|end)\s*\{[^{}]*\}|\\kern\s*-?[\d.]+\s*[a-z]{2}", "", m[1] if m else s)
    tu, i = re.findall(r"\\[A-Za-z]+|\\.|[^\\]", s, re.S), 0

    def phan_so(a: str, b: str) -> str:
        return "/".join(x if re.fullmatch(r"[\w.,%²³′]*|\([^()]*\)", x) else f"({x})" for x in (a.strip(), b.strip()))

    def nhom() -> str:                                    # đối số của một lệnh: cả nhóm {…}, hoặc một ký hiệu
        while i < len(tu) and tu[i].isspace():
            mot()
        return mot() if i < len(tu) and tu[i] != "}" else ""

    def day() -> str:                                     # tới dấu } đóng nhóm
        nonlocal i
        ra = []
        while i < len(tu) and tu[i] != "}":
            ra.append(mot())
        i += 1
        x = "".join(ra)
        return phan_so(*x.split("\0", 1)) if "\0" in x else x

    def mot() -> str:
        nonlocal i
        t, i = tu[i], i + 1
        if t == "{":
            return day()
        if t == "^":
            return _mu_cong_thuc(nhom())
        if t == "_":
            return nhom().strip()
        if t[0] != "\\":
            return "" if t in "}$&" else t
        ten = t[1:]
        if ten in ("frac", "dfrac", "tfrac"):
            a = nhom()
            return phan_so(a, nhom())
        if ten == "sqrt":
            return f"√({nhom().strip()})"
        if ten == "over":
            return "\0"
        if ten in _TEX_BO:
            return ""
        return _TEX.get(re.sub(r"\A(?:up|var)(?=[a-z]{2})", "", ten), ten) if ten[0].isalpha() else ten if ten in "%{}&_#" else " "

    x = "".join(mot() for _ in iter(lambda: i < len(tu), False))
    return re.sub(r" *([×±≤≥≈≠=→]) *", r" \1 ", re.sub(r"\s+", " ", x.replace("\0", "/"))).strip()


def chu_xml(el, mu: set | None = None) -> str:
    """Chữ của một phần tử XML với số mũ, số chú thích đúng dạng. Thay cho `"".join(el.itertext())` và `" ".join(el.itertext())`. Đọc từng phần
    của một bài thì đưa vào `mu = chu_thich_mu(<cả bài>)` tính một lần."""
    ra: list = []
    if mu is None:
        mu = chu_thich_mu(el) if el is not None else set()
    san, ngan = 0, " "                                    # chỗ bắt đầu và dấu ngăn hai số sát nhau của thẻ đang đọc riêng: trong <sup> là «³,⁴»

    def duoi() -> str:
        return next((x[-1] for x in reversed(ra) if x), "")

    def cach() -> None:
        if duoi() and duoi() != _NGAT:
            ra.append(_NGAT)

    def dinh_vao(e, x: str, trich: bool) -> None:
        """Số mũ, chỉ số dưới dính vào chữ đứng trước: bỏ khoảng trắng nếu đó là dấu xuống dòng do XML tự ngắt («I⏎<sup>2</sup>»), hoặc nếu là số
        tài liệu tham khảo («trial. <sup>14</sup> The»). Hai số của một dãy vẫn cách nhau («¹² ¹³», «¹², ¹³»). Số đứng đầu một từ («with
        <sup>18</sup>F-FDG») và nhãn chú thích đứng sau dấu chấm giữ nguyên khoảng trắng."""
        i, trang = len(ra) - 1, ""
        while i >= san and not ra[i].strip(_TRANG):
            i, trang = i - 1, ra[i] + trang
        if i < san or not trich and (e.tail or "")[:1].isalpha():
            return
        gon = ra[i].rstrip(_TRANG)
        trang = ra[i][len(gon):] + trang
        ngat, cuoi = "\n" in trang, gon[-1:]
        if not cuoi or not trang or not x or not (ngat or trich):
            return
        if cuoi in _CHU_MU + _CHU_CAI_MU and x[0] in _CHU_MU + _CHU_CAI_MU:
            moi = " "
        elif trich and (ngat or not _DAY_MU.search(("".join(ra[max(san, i - 6):i]) + gon).rsplit(_NGAT, 1)[-1])) or ngat and (cuoi.isalnum() or cuoi in ")]%"):
            moi = ""
        else:
            return
        ra[i:] = [gon + moi] + [""] * (len(ra) - i - 1)

    def trong(e, dong: bool, dau: str = " ", trong_the: bool = True) -> str:
        """Chữ của riêng `e` (không ghi vào kết quả chung); `trong_the` sai thì tính cả luật của chính thẻ `e`."""
        nonlocal san, ngan
        n, cu = len(ra), (san, ngan)
        san, ngan = n, dau
        noi_dung(e, dong) if trong_the else the(e, dong, False)
        x = "".join(ra[n:])
        del ra[n:]
        san, ngan = cu
        return x

    def noi_dung(e, dong: bool) -> None:
        ten, con = _ten(e), list(e)
        if ten in ("msup", "msubsup") and len(con) >= 2:
            nen = "".join(trong(c, True, trong_the=True) for c in con[:-1]).rstrip()
            ra.append(nen + _mu_cong_thuc(trong(con[-1], True)))
            return
        if ten == "mfrac" and len(con) == 2:
            tu, mau = (trong(c, True).strip() for c in con)
            ra.append(f"{tu}/{mau}")
            return
        if ten == "tex-math":
            ra.append(_latex("".join(e.itertext())))
            return
        if ten == "fn" and len(con) > 1 and _ten(con[0]) == "label" and _ten(con[1]) == "p":      # «<label>a</label><p>Not specified.</p>» ⇒ «ᵃ Not specified.»
            nhan = " ".join(trong(con[0], True).split())
            ra.append((_trong_sup(nhan) if _NHAN_CHU_THICH.fullmatch(nhan) else nhan) + " ")
            n = len(ra)
            noi_dung(con[1], dong)
            ra[n:n + 1] = [x.lstrip() for x in ra[n:n + 1]]                   # «<p>⏎Not specified.»
            con = con[2:]
        elif e.text:
            ra.append(e.text)
        co_math = ten in ("alternatives", "inline-formula", "disp-formula") and any(_ten(c) == "math" for c in con)
        truoc, dong = None, dong or ten == "mixed-citation"
        for c in con:
            if dong and _ten(c) in _TAC_GIA and truoc is not None and _ten(truoc) in _TAC_GIA and not (truoc.tail or "").strip():
                if truoc.tail:
                    ra.pop()
                ra.append(", ")                                          # tên các tác giả đứng cạnh nhau mà XML không ghi dấu phẩy
            n, cuoi = len(ra), duoi()
            the(c, dong, co_math)
            if (ten in _TAC_GIA or ten in _TRICH_DAN and _ten(c) not in _TRONG_DONG) and cuoi.isalnum() and "".join(ra[n:])[:1].isalnum():
                ra.insert(n, " ")                                        # «<surname>Smith</surname><given-names>J</given-names>» ⇒ «Smith J»
            if c.tail:
                ra.append(c.tail)
            truoc = c

    def lien_ket(e, dong: bool) -> None:
        """Số chú thích in nhỏ phía trên (`chu_thich_mu`) ⇒ số mũ. Hai số sát nhau mà bài không ghi dấu phân cách ⇒ «¹⁶⁰,¹⁶⁴», «13 14»."""
        x = re.sub(r"\A\s*\n\s*|\s*\n\s*\Z", "", trong(e, dong))
        if e in mu:
            x = _trong_sup(re.sub(r"\s+", " ", x))
        if x and e.get("ref-type") in _LOAI_CHU_THICH:
            if x[0] in _CHU_MU + _CHU_CAI_MU:
                dinh_vao(e, x, True)
            elif x[0] in "*†‡§¶#‖":
                dinh_vao(e, x, False)
        cuoi = "".join(ra[max(san, len(ra) - 12):])[-60:]
        if cuoi and x and cuoi[-1] in _CHU_MU + _CHU_CAI_MU and x[0] in _CHU_MU + _CHU_CAI_MU:
            ra.append(",")
        elif cuoi[-1:].isdecimal() and x[:1].isdecimal():
            ra.append(ngan)
        ra.append(x + (" " if e.get("ref-type") in _THAM_KHAO and x[-1:] in _CHU_MU and x and (e.tail or "")[:1].isalpha() else ""))      # «reflux.⁴⁶A trial»

    def the(e, dong: bool, co_math: bool) -> None:
        ten = _ten(e)
        if not ten or ten in _BO_XML or (ten == "tex-math" and co_math):
            return
        if ten == "sup" and not list(e) and _chi_so_duoi("".join(ra[-6:])[-24:], e.text or "", e.tail or ""):
            ra.append((e.text or "").strip())
            return
        if ten == "sup":
            x = trong(e, True, ",")
            if x.strip():
                x, het = x.strip(), " " if x[-1] in " \xa0" and (e.tail or "")[:1].isalnum() else ""
                trich = any(_ten(c) == "xref" and c.get("ref-type") in _THAM_KHAO for c in e.iter())
                dinh_vao(e, _trong_sup(x), trich)
                x = _trong_sup(x, duoi()) + (het or (" " if trich and (e.tail or "")[:1].isalpha() else ""))
                truoc = duoi() or " "
                if truoc in _CHU_MU + _CHU_CAI_MU and (x[0] in _CHU_CAI_MU or x[0] in _CHU_MU and (trich or truoc in _CHU_CAI_MU)):
                    # «<sup>12</sup><sup>13</sup>» ⇒ «¹²,¹³»; «kg/m²,ᵇ»; chữ cái mở đầu một chú thích mới thì cách ra: «al.²⁵ ᵇOnly patients»
                    ra.append(" " if x[0] in _CHU_CAI_MU and (e.tail or "")[:1].isalpha() else ",")
            ra.append(x)
            return
        if ten in _LIEN_KET:
            lien_ket(e, dong)
            return
        if ten == "sub":
            x = trong(e, True)
            dinh_vao(e, x.strip(), False)
            ra.append(x.translate(_DUOI) if duoi() and duoi() in _CHU_MU and x.strip().isdecimal() else x)      # «χ²» rồi bậc tự do: «χ²₂»
            return
        hai_kieu = sorted((c for c in e if _ten(c) in _TRICH_DAN), key=lambda c: _ten(c) != "mixed-citation") if ten == "citation-alternatives" else []
        if hai_kieu:                                              # cùng một mục ghi hai kiểu: lấy bản có dấu câu
            the(hai_kieu[0], dong, False)
            return
        if ten == "etal" and not "".join(e.itertext()).strip():
            ra.append("et al" if (e.tail or "").lstrip()[:1] == "." else "et al.")
            return
        if ten == "pub-id" and dong:                              # «…02.021» rồi «20303248»: mã bài đứng sát nhau, không có nhãn
            x, cu = trong(e, True).strip(), "".join(ra[-60:]).rsplit(_NGAT, 1)[-1]
            if x and x in cu:                                     # mã đã có sẵn trong câu của bài
                return
            nhan = "" if _CO_NHAN.search(cu) else _MA_BAI.get(e.get("pub-id-type"), "")
            ra.append((" " if cu and not cu[-1].isspace() and not _CO_NHAN.search(cu) else "") + nhan + x)
            return
        khoi = not (dong or ten in _TRONG_DONG)
        if khoi:
            cach()
        if (ten in _TRICH_DAN and any(_ten(c) in ("source", "article-title", "year") for c in e) and not (e.text or "").strip()
                and not any((c.tail or "").strip() for c in e)):
            ra.append(_vancouver(e, lambda c: trong(c, True, trong_the=False)))
        else:
            noi_dung(e, dong)
        if khoi:
            cach()

    if el is not None:
        if _ten(el) in {"sup", "xref", "citation-alternatives"} | _TRICH_DAN:
            the(el, _ten(el) in ("sup", "xref"), False)
        else:
            noi_dung(el, False)
    s = re.sub(_XUONG_DONG + r"(?=[,;:)\]]|\.(?!\d))|(?<=[\[(])" + _XUONG_DONG, "", "".join(ra))
    s = _CHI_SO_GO_CHU.sub(lambda m: f"{m[1]}2{m[2]}2" if m[1] else m[3] + "2", s)
    s = re.sub(r"(?<=[%s])%s+(?=[,;]%s*[%s])" % (_CHU_MU, _CACH, _CACH, _CHU_MU), "", s)
    s = re.sub(r"(?<=[%s])%s*[%s⁻]%s*(?=[%s])" % (_CHU_MU, _CACH, _GACH, _CACH, _CHU_MU), "⁻", s)      # «¹–⁵»: gạch giữa hai số mũ cũng là ký tự mũ
    s = re.sub(r"\[[\s,;⁻%s]*[%s]\]" % (_CHU_MU, _CHU_MU), lambda m: ve_thuong(m[0]), s)      # «<sup>[</sup><sup>1</sup><sup>]</sup>»: không có ngoặc vuông mũ
    return _SO_TRAN_CHU.sub(lambda m: m[1] + _trong_sup(m[2]), re.sub(r"\s*%s\s*" % _NGAT, "\n", s))


# ───────────────────────────── HTML ─────────────────────────────
_THE_MU = re.compile(r"<((?:\w+:)?)sup\b[^>]*>((?:(?!<(?:\w+:)?sup\b).)*?)</\1sup\s*>", re.I | re.S)
_THE_DUOI = re.compile(r"<((?:\w+:)?)sub\b[^>]*>([^<]{1,12})</\1sub\s*>", re.I)
# nhãn ẩn cho trình đọc màn hình nằm trong <sup>: Taylor & Francis «Citation», Cambridge «Reference Fiske, Wetherell and Gatz»
_NHAN_AN = re.compile(r"""<(\w+)\b[^>]*\bclass=["'][^"']*\b(?:show-for-sr|sr-only|off-?screen|visually-?hidden|screen-reader)[^>]*>[^<]*</\1\s*>""", re.I)


_THE_HTML = re.compile(r"<(/?)([A-Za-z][\w:-]*)[^>]*>")
_KHOI_HTML = frozenset("p div section article h1 h2 h3 h4 h5 h6 li ul ol table tr td th thead tbody tfoot caption figure figcaption br hr dl dt dd blockquote "
                       "header footer main aside nav form pre".split())
_SO_NEO = re.compile(r"[1-9]\d{0,3}[a-z]?(?:(?:\s*[,;%s]\s*|\s+)[1-9]\d{0,3}[a-z]?)*" % _GACH)            # «No.<a>060</a>» là số hiệu tài trợ
_NEO_THAM_KHAO = re.compile(r"content-type=[\"']reference|class=[\"'][^\"']*(?:bibr|biblink|ref-link|link-ref|reference-citation|bk_pop|notelink)"
                            r"|href=[\"'][^\"'#]*#(?:[\w.-]*?(?:bib|ref|cit|note)[-_.]?|cr|b|r)\d", re.I)
_NEO_KHAC = re.compile(r"class=[\"'][^\"']*(?:figpopup|xref-(?:fig|table|sec|supp))|href=[\"'][^\"'#]*#(?:[\w.-]*?(?:fig|tab|tbl|sec|app|box|eq|moesm|mmc)[-_.]?|[fts]|sp|gs|ec)\d+[\"']", re.I)
_DAN_HINH = re.compile(r"(?:\b(?:fig(?:ure)?s?|tables?|box(?:es)?|appendix|sections?|equations?|eqs?)\.?(?:[\s%s]*S?\d+[a-z]?)?(?:[\s,%s]+(?:S?\d+[a-z]?|and|or|to|through))*|\bS)[\s,]*\Z"
                       % (_GACH, _GACH), re.I)            # giữa hai số bắt buộc có dấu ngăn: không thì dãy chữ số dài làm phép dò chạy lũy thừa
_THE_DIV = re.compile(r"<(/?)div\b[^>]*>", re.I)
_HOP_THAM_KHAO = re.compile(r"<div\b[^>]*\bclass=[\"'][^\"']*\bdropBlock__holder\b[^>]*>", re.I)


def bo_hop_tham_khao(s: str) -> str:
    """Trang của Elsevier (Lancet, Chest, Gastroenterology…) đặt cả mục tham khảo trong một hộp ẩn ngay sau số chú thích, nên bỏ thẻ xong giữa câu có
    «pain15 15. Andersson, HI. Increased mortality… Crossref Scopus (38) PubMed». Đo ở kho 27/12/2026: 18.866 hộp ở 204 bài. Bỏ hộp; mục nào không có
    ở danh mục cuối bài thì dời xuống cuối trang, không mất tài liệu nào."""
    if not _HOP_THAM_KHAO.search(s):
        return s
    ra, hop, i = [], {}, 0
    for m in _HOP_THAM_KHAO.finditer(s):
        if m.start() < i:
            continue
        sau, cuoi = 0, len(s)
        for t in _THE_DIV.finditer(s, m.start()):
            sau += -1 if t[1] else 1
            if sau == 0:
                cuoi = t.end()
                break
        nd = s[m.start():cuoi]
        if not re.search(r"class=[\"']citation\b", nd):                # hộp của tác giả, nút chia sẻ
            continue
        ra.append(s[i:m.start()])
        hop.setdefault(re.sub(r"\W+", "", _html.unescape(re.sub(r"<[^>]+>", "", nd)))[:60].lower(), nd)
        i = cuoi
    con = "".join(ra) + s[i:]
    chu = re.sub(r"\W+", "", _html.unescape(re.sub(r"<[^>]+>", "", con))).lower()
    thieu = [nd for khoa, nd in hop.items() if khoa and khoa not in chu]
    return con + ("<h2>References</h2>" + "".join(thieu) if thieu else "")


def nang_neo_html(s: str) -> str:
    """Trang chỉ in nhỏ số tài liệu tham khảo bằng kiểu CSS («guidelines.<a class="xref-bibr">2</a>, <a>3</a>») ⇒ đặt số vào <sup>, nếu không thì bỏ
    thẻ xong còn «guidelines.2, 3». Đo ở kho 27/12/2026: 59.287 số ở 580 bài. Cùng luật với `chu_thich_mu`: số dính sau chữ; số cách chữ một khoảng
    trắng chỉ nhận khi là liên kết tới tài liệu tham khảo và bài chủ yếu trích dẫn bằng số mũ. Số trong ngoặc, năm, số hình, số bảng giữ nguyên."""
    if not re.search(r"<(?:a|button)\b", s, re.I):
        return s
    chen, cho, dem = [], [], [0, 0]                       # chỗ chèn thẻ; nhóm chờ xét theo kiểu cả bài; [số lần số mũ, số lần trong ngoặc]
    truoc, sup, i = "", 0, 0
    neo = None                                            # thẻ <a> đang mở: (chỗ bắt đầu, thẻ, chữ đứng trước)
    dang, dau_ngan = False, None                          # số đứng ngay trước là gì; các mẩu dấu ngăn từ số đó tới đây (None: đã có chữ khác)
    for m in _THE_HTML.finditer(s):
        if m.start() > i:
            chu = _html.unescape(s[i:m.start()])
            truoc = (truoc + chu)[-120:]
            if dau_ngan is not None and neo is None:
                dau_ngan = dau_ngan + ([] if sup else [(i, m.start())]) if _CHI_NGAN.fullmatch(chu) else None      # «</a><sup>–</sup><a>» đã nhỏ sẵn
        i, dong, ten = m.end(), m[1], m[2].lower()
        if ten == "sup":
            sup = max(0, sup + (-1 if dong else 1))
        elif ten in _KHOI_HTML:
            truoc, dau_ngan = "", None
        elif ten in ("a", "button") and not dong:             # Ovid, LWW: số tham khảo là một nút bấm
            neo = (m.start(), m[0], truoc)
        elif ten in ("a", "button") and neo:
            (dau, the, tr), neo = neo, None
            trong = _NHAN_AN.sub("", s[dau + len(the):m.start()])
            so = _html.unescape(re.sub(r"<[^>]+>", "", trong))
            if sup or not _SO_NEO.fullmatch(so.strip()) or _NAM.search(so) or _NEO_KHAC.search(the):
                dem[0] += sup > 0 and _NEO_THAM_KHAO.search(the) is not None
                dau_ngan = None
                continue
            if _THE_MU.search(trong):                     # ScienceDirect: «<a><sup>164</sup></a><sup>,</sup><a>166</a>, <a>167</a>»: số đầu đã nhỏ, dãy sau nó thì không
                dem[0] += _NEO_THAM_KHAO.search(the) is not None
                dang, dau_ngan = True, []
                continue
            if dau_ngan is None:
                gan = tr.rstrip()
                if _DS_SO.search(tr) or not gan or _DAN_SO.search(tr) or _DAN_HINH.search(tr) and not (gan == tr and _NEO_THAM_KHAO.search(the)):      # «equations.<a>24</a>»
                    dem[1] += _DS_SO.search(tr) is not None
                    dang = False
                elif gan == tr and _DINH_CHU.search(tr) and not so[:1].isspace() or _DAY_MU.search(tr):
                    dang = True
                else:
                    dang = None if _NEO_THAM_KHAO.search(the) and _DINH_CHU.search(gan) else False
            if dang is not False:
                doan = [x for x in dau_ngan or [] if s[x[0]:x[1]].strip()] + [(dau, m.end())]
                (chen if dang else cho).extend(doan)
                dem[0] += dang is True
            dau_ngan = []
    ra, i = [], 0
    for dau, cuoi in sorted(chen + (cho if dem[0] > dem[1] else [])):
        x = s[dau:cuoi]
        ra += [s[i:dau], "<sup>", x if x[0] == "<" else x.strip(), "</sup>"]
        i = cuoi
    return "".join(ra) + s[i:]


_TRANG_HTML = r"(?:\s|&(?:nbsp|thinsp|ensp|emsp|#160|#8201|#x2009|#xa0);)"
_HAI_DAU = re.compile(r"(%s*)(.*?)(%s*)\Z" % (_TRANG_HTML, _TRANG_HTML), re.S | re.I)
_HET_Y = frozenset(".)%”’!?")
_MOT_SO_NEO = re.compile(r"%s|[a-z]" % _SO_NEO.pattern)
_NEO_NGOAI = re.compile(r"""\bhref=["'](?!#|javascript)""", re.I)       # liên kết sang trang khác; còn lại là số trỏ tới tài liệu tham khảo, chú thích, nơi công tác


def sap_day_so(s: str) -> str:
    """Khoảng cách quanh các số chú thích đã in nhỏ. Trang web ngăn chúng bằng kiểu CSS, nên bỏ thẻ xong hai số dính nhau («¹⁸¹⁹²⁰»), số cuối dính vào câu sau
    («72%).⁹For»), hoặc tách khỏi chữ của nó («Luo ⁷⁰», «³⁷³ ,³⁷⁴»). Thêm dấu phẩy giữa hai số liền nhau, một khoảng trắng trước câu sau; bỏ khoảng trắng
    trước số tham khảo, trước và sau dấu ngăn. Chỉ thêm quanh số nằm trong liên kết tới một chỗ của chính trang: «<sup>18</sup>F-FDG» để nguyên."""
    sua, sup, i = [], 0, 0
    truoc, trang = "", []                                 # chữ đứng trước trong cùng khối; các khoảng trắng kể từ chữ đó
    la, cho, sup_cho, mo = "", 0, 0, False                # mẩu gần nhất là «so», «ngan» hay chữ khác; chỗ chèn ngay sau thẻ đóng của nó
    dung = ""                                             # ký tự đứng ngay trước số gần nhất: sau dấu chấm câu thì chữ hoa liền sau số là câu mới, không phải «¹⁸F»
    neo, cua, rieng, an = None, None, False, False        # liên kết đang mở; liên kết của số gần nhất; nó chưa có chữ nào khác; đang trong nhãn ẩn

    def bo_trang() -> None:
        sua.extend((x, y, "") for x, y in trang)

    for m in (*_THE_HTML.finditer(s), None):
        cuoi = m.start() if m else len(s)
        if cuoi > i and not an:
            dau, chu, duoi = _HAI_DAU.match(s, i, cuoi).groups()
            chu = _html.unescape(chu)
            if not chu:
                trang.append((i, cuoi))
            else:
                if dau:
                    trang.append((i, i + len(dau)))
                if sup and (rieng or not neo) and _MOT_SO_NEO.fullmatch(chu):
                    ghi_chu = neo if neo and (_NEO_THAM_KHAO.search(neo[1]) or not _NEO_NGOAI.search(neo[1])) else None
                    if la == "so" and not trang and cua and ghi_chu:
                        sua.append((cho, cho, "," if sup_cho else "<sup>,</sup>"))
                    elif la == "ngan" or not la and neo and _NEO_THAM_KHAO.search(neo[1]) and re.search(r"(?:[^\W\d_]|[.,;:)\]%])\Z", truoc) and not _DAN_SO.search(truoc + " "):
                        bo_trang()
                    la, cho, sup_cho, mo, cua, dung = "so", cuoi, sup, False, ghi_chu, " " if trang else truoc[-1:]
                elif _CHI_NGAN.fullmatch(chu):
                    if la == "so" and (sup or cua):
                        bo_trang()
                    la = "ngan" if sup and la else ""
                else:
                    if la == "so" and trang and cua and re.match(r"[,;:)\]]|\.(?!\d)", chu):
                        bo_trang()
                    elif la == "so" and not trang and not sup and (
                            cua and neo is not cua and re.match(r"[^\W_]|[(\[“‘]", chu) and not (dung.isalpha() and re.match(r"[A-Z](?![a-z])", chu))
                            or dung in _HET_Y and re.match(r"[A-Z][a-z]{2}", chu)):
                        sua.append((cho, cho, " "))                              # để nguyên «<a><sup>18</sup>F-FDG</a>» trong một liên kết, tên «GheOP³S» bị trang web gắn liên kết
                    la = ""
                rieng = False
                truoc = (truoc + chu)[-40:]
                trang = [(cuoi - len(duoi), cuoi)] if duoi else []
        if m is None:
            break
        i, dong, ten = m.end(), m[1], m[2].lower()
        an = not dong and re.search(r"class=[\"'][^\"']*\b(?:show-for-sr|sr-only|off-?screen|visually-?hidden|screen-reader)", m[0], re.I) is not None
        if ten == "sup":
            sup = max(0, sup + (-1 if dong else 1))
        elif ten in _KHOI_HTML:
            truoc, trang, la = "", [], ""
        elif ten in ("a", "button", "xref"):
            neo, rieng = (None, False) if dong else ((m.start(), m[0]), True)
        mo = mo or not dong
        if la == "so" and not mo and not trang:
            cho, sup_cho = i, sup
    ra, i = [], 0
    for dau, cuoi, thay in sorted(set(sua)):
        ra += [s[i:dau], thay]
        i = cuoi
    return "".join(ra) + s[i:]


_NGAT_HTML = re.compile(r"(?<=[\w)\]%])((?:</\w+>)*)\s*\n\s*(?=<sup\b[^>]*>[^<]{1,12}</sup>(?![^\W\d_]))")


def nang_so_tran(s: str) -> str:
    """Số tham khảo gõ thẳng trong chữ của một trang HTML (`_SO_TRAN`) ⇒ đặt vào <sup>. Chữ trong thuộc tính của thẻ giữ nguyên."""
    return _SO_TRAN_HTML.sub(lambda m: f"{m[1]}<sup>{m[2]}</sup>" if m[1] else m[0], s)


def ha_chi_so(s: str) -> str:
    """HTML: «CO<sup>2</sup>» ⇒ «CO<sub>2</sub>» (`_chi_so_duoi`, `_CHI_SO_GO`). Số trong liên kết là số tham khảo («reduce CO<a><sup>2</sup></a>»), không đụng tới."""
    def doi(m) -> str:
        if m[2].strip() not in ("2", "12"):
            return m[0]
        truoc = s[max(0, m.start() - 600):m.start()]
        if re.search(r"<(?:a|button|xref)\b[^>]*>(?:<[^>]*>|\s)*\Z", truoc, re.I):
            return m[0]
        sau = re.sub(r"\A(?:<[^>]*>|\s)*", "", s[m.end():m.end() + 80])
        return f"<sub>{m[2].strip()}</sub>" if _chi_so_duoi(re.sub(r"\A[^<>]*>|<[^>]*>", "", truoc)[-24:], m[2], sau) else m[0]
    return _CHI_SO_GO_HTML.sub(lambda m: f"{m[1]}<sub>2</sub>{m[2]}<sub>2</sub>" if m[1] else m[3] + "<sub>2</sub>" if m[3] else m[0], _THE_MU.sub(doi, s))


def sua_so_mu_html(s: str) -> str:
    """HTML thô của một trang ⇒ HTML mà mọi số mũ, số chú thích nằm trong <sup> và đứng sát chữ của nó: dùng trước khi in và trước khi bỏ thẻ."""
    s = sap_day_so(nang_so_tran(nang_neo_html(bo_hop_tham_khao(ha_chi_so(re.sub(r"<!--.*?-->", "", s, flags=re.S))))))
    return _NGAT_HTML.sub(r"\1", s)                                                         # «<em>I</em>⏎<sup>2</sup>»


def doi_sup_html(html: str) -> str:
    """HTML thô với <sup>20</sup> ⇒ «²⁰», <sub>2</sub> ⇒ «2» viết liền; gọi TRƯỚC khi bỏ thẻ. Chữ khác trong <sup> («a», «th») giữ nguyên thẻ."""
    html = sua_so_mu_html(html)
    def mu(m) -> str:
        chu = re.sub(r"\s+", " ", _html.unescape(re.sub(r"<[^>]+>", "", _NHAN_AN.sub("", m[2]))))
        moi = _trong_sup(chu)
        return m[0] if moi == chu else _html.escape(moi, quote=False)
    return _THE_DUOI.sub(lambda m: m[2], _THE_MU.sub(mu, html))
