#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""bang_hinh_ban_nop.py — bảng và hình của bản gửi tạp chí: chỗ đặt, tên gọi, câu dẫn trong bài, cột trống.

Vì sao (25/12/2026, đọc 59 bài như một phản biện): 519 bảng và 472 hình không câu nào trong bài nhắc tới; mọi hình, kể
cả sơ đồ luồng, dồn vào một khối «Hình kết quả» sau tất cả các bảng; tên hình chép cả tên phân tích của đặc tả nên hình
vẽ tỷ lệ thô mang chữ «(RR hiệu chỉnh)»; tên bảng nối ba, bốn cụm bằng gạch ngang; nhiều bảng có cột chỉ toàn dấu gạch.

Chỉ bản gửi đi đổi (`ban_nop_g7.ban_sach` gọi). Bản thảo .md giữ tên cũ để truy về tệp của khâu G6. Không đổi con số
nào, không thêm nhận định: câu dẫn chỉ nói bảng hay hình nào trình bày nội dung gì, lấy chữ từ chính tên bảng, tên hình.
Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import json
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Dict, List, Mapping, Sequence, Tuple

TOOLS = Path(__file__).resolve().parent
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

import chuan_trinh_bay as CTB  # noqa: E402
import quyet_dinh_da_chot as QD  # noqa: E402

_KHOI = re.compile(r"^\*\*[^*`\n]+:\*\*[ \t]*$")
_ANH = re.compile(r"^!\[Hình (S?\d+)\. (.*)\]\(([^()\s]+)\)[ \t]*$")
_TEN_HINH = re.compile(r"^\*\*Hình (S?\d+)\. (.*?)\*\*[ \t]*$")
_TEN_BANG = re.compile(r"^\*Bảng (S?\d+)\. (.+?)\*[ \t]*$")
_KE_BANG = re.compile(r"^\|[-:| ]+\|\s*$")
_CHUONG_KQ = re.compile(r"^## (?:III\. |3\. )?KẾT QUẢ\b(?! BỔ SUNG)", re.M)
_CHUONG_PP = re.compile(r"^## (?:II\. |2\. )?(?:ĐỐI TƯỢNG VÀ )?PHƯƠNG PHÁP\b(?! BỔ SUNG)", re.M)
_CHUONG_BS = "## KẾT QUẢ BỔ SUNG"
KHOI_HINH = "**Hình kết quả:**"


def _chuong(van: str, mau: "re.Pattern[str]") -> Tuple[int, int]:
    """(đầu, cuối) của chương có tiêu đề khớp `mau`; (-1, -1) khi không có."""
    m = mau.search(van)
    if not m:
        return -1, -1
    het = van.find("\n## ", m.end())
    return m.start(), len(van) if het < 0 else het


# ───────────────────────────── tên hình ─────────────────────────────
#: phần không thuộc tên hình: câu chỉ sang «bảng kết quả» không số, mã mục của chuẩn báo cáo
_GON_TEN_HINH = (
    (re.compile(r"(?:(?<=[\w%)])\. |; | — )(?:(?!; |\. | — ).)*\bở bảng kết quả\.?$"), ""),
    (re.compile(r"(?: — |; )(?:PRISMA-NMA (?:S|mục )\d+|CENT 2015 mục \w+)$"), ""),
    (re.compile(r"^So với (?=[^:;]+ \(hiệu ứng )"), "Hiệu ứng của từng can thiệp so với "),
    (re.compile(r"\s*\((?:CARE|ACCORD|CONSORT|CHEERS|CENT|PRISMA|TREND|RECORD)\b[^()]*\)"), ""),
    (re.compile(r"\|(?:SMD|hiệu chuẩn hoá)\| của từng biến trong mô hình điểm xu hướng so ngưỡng định trước"),
     "trị tuyệt đối của SMD ở từng biến của mô hình điểm xu hướng, so với ngưỡng định trước"),
    (re.compile(r"\(trọng số như forest\)"), "(trọng số như biểu đồ rừng)"),
    (re.compile(r"\bROC mô hình$"), "Đường cong ROC của mô hình"),
    (re.compile(r"^Kaplan–Meier (?=theo nhóm)"), "Đường Kaplan–Meier "),
    (re.compile(r"^Bland–Altman: "), "Biểu đồ Bland–Altman: "),
    # đáp ứng liều: «X → nhóm (KẾT CỤC CHÍNH: Y)» là chữ của đặc tả
    (re.compile(r"\bĐáp ứng liều (.+?) → (?:nhóm \((?:KẾT CỤC CHÍNH: )?([^()]+)\)|(.+?))(?=; hiệu chỉnh|$)"),
     lambda m: f"Liên quan liều–đáp ứng giữa {m[1]} và {m[2] or m[3]}"),
)
#: tên hình chỉ nêu loại biểu đồ: phải nối với nội dung của phân tích
_CHI_LOAI_HINH = re.compile(r"^(Kaplan–Meier|Đường hiệu chuẩn|Biểu đồ rừng|Biểu đồ phễu)(?= \(|$)(.*)$")


def _gach_ngang(ten: str, trong: str = ": ", ngoai: str = "; ") -> str:
    """« — » trong ngoặc thành `trong`, ngoài ngoặc thành `ngoai`."""
    ra, sau = [], 0
    for ph in re.split(r"( — |[()«»])", ten):
        sau += (ph in "(«") - (ph in ")»") if ph and len(ph) == 1 else 0
        ra.append((trong if sau > 0 else ngoai) if ph == " — " else ph)
    return "".join(ra)


def _chu_de(mo_ta: str) -> str:
    """Nội dung của phân tích, bỏ phần nêu thước đo và mô hình: «Thời gian đến gãy xương: HR hiệu chỉnh…» ⇒ «Thời gian
    đến gãy xương»."""
    return re.split(r": | — | \+ | \(", mo_ta, maxsplit=1)[0].strip()


def _da_noi_lai(dau: str, sau: str) -> bool:
    """Vế sau gạch ngang nói lại vế trước: đủ mọi con số và từ bốn phần năm số từ của nó."""
    a, b = (set(re.findall(r"\w+(?:/\w+)?", x.casefold())) for x in (dau, sau))
    return len(a) >= 5 and {x for x in a if x[0].isdigit()} <= b and len(a & b) >= 0.8 * len(a)


def ten_hinh(ten: str, so_doan_mo_ta: int = 0) -> str:
    """Tên hình của bài. `so_doan_mo_ta` > 0: hình của phân tích chính; bấy nhiêu cụm đầu (ngăn bằng « — ») là tên phân
    tích trong đặc tả và không thuộc tên hình, trừ khi phần sau chỉ nêu loại biểu đồ. Hình của phân tích khác giữ tên
    phân tích, trừ khi phần sau đã nói đủ (27/12/2026: «Tỷ lệ người đạt … dưới 140 mmHg tại tháng 6 — Tỷ lệ đạt … tháng
    6 dưới 140 mmHg theo nhóm phân bổ»)."""
    cum = ten.split(" — ")
    if not so_doan_mo_ta and len(cum) == 2 and _da_noi_lai(*cum):
        ten = cum[1]
    dau, sau = " — ".join(cum[:so_doan_mo_ta]), " — ".join(cum[so_doan_mo_ta:])
    if so_doan_mo_ta and sau:
        ten, chu_de = sau, QD.ha_chu_dau(_chu_de(dau))
        loai = _CHI_LOAI_HINH.match(sau)
        if sau == "Tỷ lệ các chỉ số":
            ten = re.sub(r" \+ KTC 95%$", " và khoảng tin cậy 95%", dau)
        elif sau.startswith("Chuỗi thời gian ngắt quãng: "):
            ten = f"{_chu_de(dau)}: {sau.split(': ', 1)[1]}"
        elif sau == "Bỏ từng nghiên cứu":
            ten = f"{_chu_de(dau)} khi bỏ lần lượt từng nghiên cứu"
        elif loai and loai[1] == "Kaplan–Meier":
            ten = f"Đường Kaplan–Meier của {chu_de}{loai[2] or ' theo nhóm'}"
        elif loai:
            ten = f"{loai[1]} của {chu_de}{loai[2]}"
    for mau, thay in _GON_TEN_HINH:
        ten = mau.sub(thay, ten)
    return CTB.hoa_dau(_gach_ngang(ten) if so_doan_mo_ta else ten).strip()


def _mo_ta_phan_tich(out_dir: Path) -> Dict[str, str]:
    """{mã phân tích viết như trong tên tệp hình («mt1-chinh») → mô tả trong đặc tả}."""
    try:
        cm = json.loads((Path(out_dir) / "G6_SAP_ket_qua.json").read_text(encoding="utf-8"))
        return {str(x["id"]).lower().replace("_", "-"): str(x.get("mo_ta") or "")
                for x in cm.get("phan_tich") or [] if isinstance(x, dict) and x.get("id")}
    except (OSError, ValueError, AttributeError, TypeError):
        return {}


def doi_ten_hinh(van: str, out_dir: Path) -> str:
    """Tên hình của bài ở dòng ảnh và dòng tên dưới hình."""
    mo_ta = _mo_ta_phan_tich(out_dir)
    ra, moi = [], {}
    for d in van.split("\n"):
        a, b = _ANH.match(d), _TEN_HINH.match(d)
        if a:
            tep = a[3].rsplit("/", 1)[-1]
            ma = max((x for x in mo_ta if tep.startswith(f"g6-{x}-")), key=len, default="")
            moi[a[1]] = ten_hinh(a[2], mo_ta[ma].count(" — ") + 1 if ma.startswith("mt1-") else 0)
            d = f"![Hình {a[1]}. {moi[a[1]]}]({a[3]})"
        elif b and b[1] in moi:
            d = f"**Hình {b[1]}. {moi[b[1]]}**"
        ra.append(d)
    return "\n".join(ra)


# ───────────────────────────── chỗ đặt hình ─────────────────────────────
#: (tệp hình, khối của phần Kết quả mà hình thuộc về)
_CHO_HINH = (
    # 27/12/2026: bản sơ đồ đã che ô nhỏ tên `g7-so-do-luong-cong-bo`, từng không nhận ra nên nằm lại cuối phần Kết quả
    (re.compile(r"/g[67]-so-do-(?:luong|thiet-ke)\b"), re.compile(r"^\*\*Tuyển chọn\b")),
    (re.compile(r"/g6-mt1-"), re.compile(r"^\*\*(?:Kết cục chính:|Chủ đề rút ra)")),
)
#: đoạn Phương pháp nói về sơ đồ thiết kế (RECORD-PE): sơ đồ đứng ngay sau đoạn này
_DOAN_SO_DO_THIET_KE = re.compile(r"^\*Sơ đồ thiết kế\b[^\n]*$", re.M)


def dat_hinh(van: str) -> str:
    """Hình của phần chính về cuối khối nói tới nó: sơ đồ luồng ở Tuyển chọn, hình của phân tích chính ở Kết cục chính.
    Sơ đồ thiết kế về cạnh đoạn mô tả nó ở Phương pháp. Không có khối nhận thì hình ở nguyên chỗ. Gọi trước khi đánh số
    hình."""
    dau, het = _chuong(van, _CHUONG_KQ)
    if dau < 0:
        return van
    dong = van[dau:het].split("\n")
    vi = next((i for i, d in enumerate(dong) if d.strip() == KHOI_HINH), None)
    if vi is None:
        return van
    ket = next((i for i in range(vi + 1, len(dong)) if _KHOI.match(dong[i]) or dong[i].startswith("## ")), len(dong))
    cat = [i for i in range(vi + 1, ket) if _ANH.match(dong[i])]
    hinh = [dong[i:j] for i, j in zip(cat, [*cat[1:], ket])]
    con = dong[vi + 1:cat[0]] if cat else dong[vi + 1:ket]
    than, sau = dong[:vi], dong[ket:]
    truoc, o_lai = van[:dau], []
    for h in hinh:
        while h and h[-1].strip() in ("", "---"):
            if h.pop().strip() == "---":
                sau = ["---", "", *sau]
        tep = _ANH.match(h[0])[3]
        md = _DOAN_SO_DO_THIET_KE.search(truoc) if "so-do-thiet-ke" in tep else None
        if md:
            truoc = f"{truoc[:md.end()]}\n\n" + "\n".join(h) + truoc[md.end():]
            continue
        nhan = next((k for t, k in _CHO_HINH if t.search(tep)), None)
        i = next((i for i, d in enumerate(than) if nhan and nhan.match(d)), None)
        if i is None:
            o_lai += ["", *h]
            continue
        j = next((j for j in range(i + 1, len(than)) if _KHOI.match(than[j])), len(than))
        while j > i + 1 and not than[j - 1].strip():
            j -= 1
        than[j:j] = ["", *h, ""]
    if o_lai or any(x.strip() for x in con):
        than += [KHOI_HINH + "  ", *con, *o_lai, ""]
    return truoc + re.sub(r"\n{3,}", "\n\n", "\n".join([*than, *([""] if than and than[-1].strip() else []), *sau])) \
        + van[het:]


# ───────────────────────────── tên bảng, cột trống ─────────────────────────────
_GON_TEN_BANG: Tuple[Tuple["re.Pattern[str]", object], ...] = (
    (re.compile(r"\s*\((?:CARE|ACCORD|CONSORT|CHEERS|CENT|PRISMA|TREND|RECORD)\b[^()]*\)"), ""),
    (re.compile(r"\bBảng \d+[a-z]?\. "), ""),
    (re.compile(r"^Bảng (?=tóm tắt|tích hợp)"), ""),
    (re.compile(r"\bBảng cặp trước–sau \(số người\)"), "Số người theo kết cục ở hai lần đo"),
    (re.compile(r" \(biểu đồ rừng ở hình kết quả\)"), ""),
    (re.compile(r"^Kaplan–Meier$|(?<= — )Kaplan–Meier$"), "Ước lượng Kaplan–Meier theo nhóm"),
    (re.compile(r"^Từng yếu tố với "), "Liên quan của từng yếu tố với "),
    (re.compile(r"^Nhóm nhỏ tiền định: "), "Nhóm nhỏ "),
    (re.compile(r"\bƯớc lượng của phân tích này theo SAP — "), ""),
    (re.compile(r"^Phân tích chính theo SAP — "), "Phân tích chính — "),
    (re.compile(r" — phân tích chính theo SAP(?: — ([^—]+))?$"), lambda m: f" ({m[1]})" if m[1] else ""),
    (re.compile(r" — phân tích chính theo SAP(?= \()"), ""),
    (re.compile(r"(?:Biến cố hiếm|Gán đa trị) — (?=hồi quy)"), ""),
    (re.compile(r"(?<=ca đầy đủ \(không gán đa trị\)) — độ nhạy so với gán đa trị theo SAP: "
                r"(?:Mô hình|[Hh]ồi quy)[^—]+?(?= — )"), ""),
    (re.compile(r"Mô hình đa biến — hồi quy ((?:logistic|tuyến tính|Cox|Poisson)(?: có điều kiện)?)"),
     r"hồi quy \1 đa biến"),
    (re.compile(r"Mô hình đa biến Poisson sai số chuẩn vững"), "hồi quy Poisson đa biến với sai số chuẩn vững"),
    (re.compile(r"Mô hình Poisson sai số chuẩn vững chỉ có biến nhóm"),
     "hồi quy Poisson với sai số chuẩn vững, chỉ có biến nhóm"),
    (re.compile(r" — n = "), ", n = "),
)


def ten_bang(ten: str, cot_dau: str = "") -> str:
    """Tên bảng của bài: nội dung, rồi dấu hai chấm, rồi phương pháp. Tên trùng nhãn khối («Kết cục chính») không nói
    bảng có gì, nên ghi theo cột đầu của bảng."""
    if ten == "Kết cục chính":
        ten = "Kết quả phân tích chính" + (
            f" theo từng {QD.ha_chu_dau(cot_dau)}" if cot_dau and cot_dau != "Ước lượng" else "")
    elif re.fullmatch(r"Nhóm nhỏ (?:tiền định: )?[^:—]+", ten):  # tên chỉ có phân nhóm: người đọc không biết bảng gì
        ten += ": kết quả phân tích"
    for mau, thay in _GON_TEN_BANG:
        ten = mau.sub(thay, ten)
    cum = ten.split(" — ")
    if len(cum) > 1:
        dau = _gach_ngang(ten, ": ", "\0").split("\0")
        ten = dau[0]
        for x in dau[1:]:
            ngoai = re.sub(r"\([^()]*\)|«[^»]*»", "", ten)
            ten += (", " if ":" in ngoai else ": ") + QD.ha_chu_dau(x)
    return CTB.hoa_dau(ten.strip())


def _kem_ket_cuc(ten: str, ket_cuc: str) -> str:
    """Bảng của phân tích chính nêu thêm kết cục: «Phân tích chính: hồi quy … đa biến, n = 218; kết cục: kiểm soát huyết
    áp tháng 6 (< 140/90 mmHg)». 26/12/2026: 20 bài có bảng chính chỉ nêu mô hình; ICMJE đòi bảng tự hiểu được."""
    return f"{ten}; kết cục: {ket_cuc}" if ket_cuc and ten.startswith("Phân tích chính: ") else ten


def _bang(dong: Sequence[str], i: int) -> int:
    """Chỉ số dòng ngay sau bảng bắt đầu ở dòng `i`."""
    j = i
    while j < len(dong) and dong[j].startswith("|"):
        j += 1
    return j


def _o(d: str) -> List[str]:
    return [x.strip() for x in d.strip().strip("|").split("|")]


def bo_cot_trong(bang: List[str]) -> List[str]:
    """Bỏ cột mà mọi hàng chỉ có dấu gạch (bài mô tả tỷ lệ có cột «p» toàn «—»); cột đầu luôn giữ."""
    if len(bang) < 3 or not _KE_BANG.match(bang[1]):
        return bang
    than = [_o(d) for d in bang[2:]]
    so_cot = len(_o(bang[0]))
    if not than or any(len(h) != so_cot for h in than):
        return bang
    bo = {c for c in range(1, so_cot) if all(h[c] in ("—", "–", "-", "") for h in than)}
    if not bo or so_cot - len(bo) < 2:
        return bang
    return ["|" + "|".join(x for c, x in enumerate(d.strip()[1:-1].split("|")) if c not in bo) + "|" for d in bang]


# ───────────────────────────── câu dẫn ─────────────────────────────
_NGOAC = re.compile(r"\s*\([^()]*\)")
_HET_DAU_TEN = re.compile(r": |; |\. (?=\D)| — |, (?=chỉ |n = |để |hiệu chỉnh |KTC |HR |RR |OR |PR |hệ số hiệu chỉnh |"
                          r"trung bình |tỷ lệ |kèm |so với ngưỡng)| hiệu chỉnh theo ")
_LA_MO_HINH = re.compile(r"\bhồi quy\b|\bhazard dưới phân phối\b")
_DAU_TEN = (("Từng ", "Kết quả của từng "), ("Tách nút", "Kết quả tách nút"), ("Gán đa trị", "Kết quả sau gán đa trị"))


#: tên biến, câu hỏi đặt trong ngoặc kép: một khối, không dừng câu ở dấu chấm bên trong
_TRONG_KEP = re.compile(r"“[^“”]*”|«[^«»]*»")


def doan_dau(ten: str) -> str:
    """Phần đầu của tên bảng, tên hình đủ để viết câu dẫn: bỏ lời trong ngoặc, dừng ở dấu ngăn đầu tiên.

    27/12/2026: «Mô hình chính thay “Câu 3. Có hút thuốc…?” bằng “Câu 4…”» từng dừng ở dấu chấm của «Câu 3.», câu dẫn
    thành «Kết quả phân tích mô hình chính thay “Câu 3 trình bày ở Bảng 5»."""
    giu: List[str] = []

    def _cat(m: "re.Match[str]") -> str:
        giu.append(m[0])
        return f"\x00{len(giu) - 1}\x00"

    ten = _TRONG_KEP.sub(_cat, ten)
    while _NGOAC.search(ten):
        ten = _NGOAC.sub("", ten)
    ten = _HET_DAU_TEN.split(ten, maxsplit=1)[0].strip(" ,.;:")
    ten = re.sub(r"\x00(\d+)\x00", lambda m: giu[int(m[1])], ten)
    for a, b in _DAU_TEN:
        if ten.startswith(a):
            return b + ten[len(a):]
    return ten


#: ngoặc chỉ giúp người soạn đối chiếu: mục của kế hoạch, số bảng dự kiến, mã phân tích, mã 1/0 của biến
_NGOAC_DOI_CHIEU = re.compile(r" \((?:[^()]*(?:\bSAP §|\b[A-Z]{1,3}\d*[a-z]?_\w)[^()]*|Bảng [A-Z]?\d+[a-z]?|1/0)\)")
_SO_BANG_DU_KIEN = re.compile(r"^Bảng [A-Z]?\d+[a-z]?: ")
_NHAN_SAU_TEN = re.compile(r" — _[^_\n]+_\s*$")


def dau_ngoai_ngoac(ten: str, dau: str) -> List[int]:
    """Vị trí của `dau` nằm ngoài mọi ngoặc đơn và ngoài «…», “…”."""
    ra, sau = [], 0
    for i, c in enumerate(ten):
        if c in "(«“":
            sau += 1
        elif c in ")»”":
            sau = max(0, sau - 1)
        elif not sau and ten.startswith(dau, i):
            ra.append(i)
    return ra


#: «…, biến `kiem_soat_t12`» trong lời tả phân tích trỏ tới cột dữ liệu. Đổi mã sang nhãn thì tên kết cục đứng hai lần:
#: «Tỷ lệ kiểm soát huyết áp tại tháng 12, biến kiểm soát huyết áp tháng 12» (27/12/2026, đọc bài sống còn)
CON_TRO_BIEN = re.compile(r"(?:,| —) biến `[A-Za-z_]\w*`(?:, `[A-Za-z_]\w*`)*(?=\s*(?:$|[—;.:(]|\*\*))")


def ten_gon_pt(ten: str, dai: int = 120, tran: int = 180) -> str:
    """Tên một phân tích ở bản gửi tạp chí. 27/12/2026: lời tả trong đặc tả là cả một điều khoản của kế hoạch phân tích,
    có bảng mang tên 1.500 ký tự lặp ba lần. Bỏ ngoặc đối chiếu; dài quá `dai` thì giữ phần trước dấu chấm phẩy đầu và
    bỏ ngoặc giải thích dài; còn quá `tran` thì dừng ở dấu phẩy cuối trước mốc đó. Điều khoản đầy đủ ở Phương pháp.

    Nhãn «— _Phân tích thăm dò: …_» sau tên không thuộc tên: tên rút xong mới gắn lại (27/12/2026: câu bị cắt giữa nhãn,
    một phân tích phụ ra bản gửi mà không còn chữ «thăm dò»)."""
    if nhan := _NHAN_SAU_TEN.search(ten):
        return ten_gon_pt(ten[:nhan.start()], dai, tran) + nhan[0]
    goc = _NGOAC_DOI_CHIEU.sub("", CON_TRO_BIEN.sub("", ten))
    ten = _SO_BANG_DU_KIEN.sub("", goc)
    ten = ten if ten == goc else CTB.hoa_dau(ten)
    # «phòng khám theo dõi chính = 1 (nội tiết)»: mã của mức chỉ có nghĩa với người nhập liệu
    ten = re.sub(r" = \d+ \(([^()\d=]{2,60})\)", r": \1", ten)
    # vế sau dấu chấm phẩy là điều kiện chạy; tên ngắn mà vế đầu đã đủ nghĩa thì cũng bỏ, nếu không các phân nhóm mang
    # hai kiểu tên («…; nhóm dưới 30 người chỉ báo số đếm» ở nhóm này, không có ở nhóm kia)
    if (vi := dau_ngoai_ngoac(ten, "; ")) and (len(ten) > dai or vi[0] >= 40):
        ten = ten[:vi[0]]
    if len(ten) > dai:
        ten = re.sub(r" \((?:[^()]|\([^()]*\)){40,}\)", "", ten)
    if len(ten) > tran and (vi := [i for i in dau_ngoai_ngoac(ten, ", ") if dai // 2 <= i <= tran]):
        ten = ten[:vi[-1]]
    return CTB.hoa_dau(ten.rstrip(" ,;:"))


def _cau_bang(so: str, ten: str, khoi: str, dem: Mapping[str, int], da_neu: set) -> str:
    """Câu dẫn của một bảng. `khoi`: nhãn khối đang mở; `dem`: số bảng cùng phần đầu tên trong bài; `da_neu`: phần đầu
    tên của các bảng mô hình đã có câu dẫn."""
    if ten.startswith("Ước lượng của kết cục chính đặt cạnh"):
        return f"Bảng {so} đặt ước lượng của kết cục chính cạnh các ước lượng định trước khác."
    dau, sau = doan_dau(ten), ten.split(": ", 1)[-1]
    if "(phân tích chính)" in ten:
        return f"Kết quả phân tích chính trình bày ở Bảng {so}."
    if "(phân tích độ nhạy)" in ten:
        return f"Kết quả phân tích độ nhạy trình bày ở Bảng {so}."
    if not _LA_MO_HINH.search(sau):
        them = f" ({QD.ha_chu_dau(doan_dau(sau))})" if dem.get(dau, 0) > 1 and sau != ten else ""
        return f"{dau}{them} trình bày ở Bảng {so}."
    if khoi.startswith("**Kết cục chính") and _LA_MO_HINH.search(dau):
        dau = "Phân tích chính"
    if dau.startswith("Kết quả ") and dau not in da_neu:  # `doan_dau` đã đổi «Gán đa trị…» thành «Kết quả sau gán…»
        da_neu.add(dau)
        return f"{dau} trình bày ở Bảng {so}."
    viec = QD.ha_chu_dau(dau) if dau.startswith("Phân tích") else f"phân tích {QD.ha_chu_dau(dau)}"
    if dau in da_neu:
        loai = "Phân tích ca đầy đủ" if re.search(r"ca đầy đủ \(không gán", sau) else \
            "Kết quả sau gán đa trị" if "gán đa trị" in sau.casefold() else f"Mô hình khác của {viec}"
        voi = "" if dau == "Phân tích chính" or loai.startswith("Mô hình") else f" với {QD.ha_chu_dau(dau)}"
        return f"{loai}{voi} trình bày ở Bảng {so}."
    da_neu.add(dau)
    return f"Kết quả {viec} trình bày ở Bảng {so}."


def _cau_hinh(so: str, ten: str) -> str:
    m = re.match(r"^Sơ đồ luồng (?:chọn )?(.+)$", ten)
    return f"Quá trình chọn {m[1]} trình bày ở Hình {so}." if m else f"{doan_dau(ten)} trình bày ở Hình {so}."


#: «Bảng 3.2» là bảng của đề cương hoặc của tài liệu khác, không phải lời nhắc tới Bảng 3 của bài (27/12/2026: Bảng 3 vì
#: thế không có câu dẫn)
_NHAC = re.compile(r"\b(Bảng|Hình) (S?)(\d+)(?!\.?\d)"
                   r"(?:(?: đến | và |, |–)(?:\1 )?(S?)(\d+)(?!\.\d)(?=[\s.,;:)\]]|$))?")


def duoc_nhac(chu: str) -> set:
    """{«Bảng 2», «Hình S3»…} mà đoạn chữ nhắc tới; «Bảng S1 đến Bảng S6» tính cả khoảng."""
    ra = set()
    for m in _NHAC.finditer(chu):
        a, b = int(m[3]), int(m[5] or m[3])
        khoang = range(a, b + 1) if " đến " in m[0] or "–" in m[0] else (a, b)
        ra |= {f"{m[1]} {m[2]}{x}" for x in khoang}
    return ra


def _la_ten(d: str) -> bool:
    """Tên bảng, tên hình, dòng ảnh, hoặc ghi chú ngay dưới bảng («*Bảng 1: một dòng mỗi nghiên cứu…*»)."""
    return bool(_TEN_BANG.match(d) or _TEN_HINH.match(d) or _ANH.match(d) or re.match(r"^\*(?:Bảng|Hình) S?\d+: ", d))


def nhac_ngoai_ten(chu: str) -> set:
    """Bảng, hình được nhắc ở lời văn; câu «biến … không nằm trong Bảng 1» không phải lời dẫn tới bảng, và «Bảng 1 của
    bài» là bảng của tài liệu được dẫn (26/12/2026: ba bài điểm xu hướng vì thế không nhắc Bảng 1 của chính mình)."""
    chu = "\n".join(d for d in chu.split("\n") if not _la_ten(d))
    chu = re.sub(r"\b(?:Bảng|Hình) S?\d+ (?:của|trong) bài\b|\b[^\W\d_][\w-]+ (?:19|20)\d\d,? (?:Bảng|Hình) S?\d+",
                 "", chu)
    return duoc_nhac(re.sub(r"\bkhông (?:nằm |có )?(?:trong|ở) Bảng S?\d+", "", chu))


#: lời văn chỉ sang bảng, hình bằng tên gọi chung: (chữ trong bài, các bảng hay hình được chỉ tới theo tên)
_CHI_BANG_TEN: Tuple[Tuple[str, Tuple[Tuple[str, str], ...]], ...] = (
    (r"(?:bảng )?kết quả từng nghiên cứu(?=\.\*)", (("Bảng", r"theo từng nghiên cứu$|^Kết quả từng thử nghiệm"),)),
    (r"bảng đặc điểm từng (?:nghiên cứu|nguồn)", (("Bảng", r"^Đặc điểm (?:các nghiên cứu|của từng nguồn)"),)),
    (r"hình phân tán và hình tỷ số Wald từng SNP", (("Hình", r"^Liên quan SNP–kết cục theo"),
                                                    ("Hình", r"^Tỷ số Wald từng SNP"))),
    (r"(?<=ở )hình kết quả(?=;)", (("Hình", r"^Hình học mạng lưới"),)),
    (r"(?:(?<=ở )|(?<=\())bảng dòng thời gian(?: của ca)?(?=[.;)])", (("Bảng", r"^Dòng thời gian: "),)),
    (r"bảng kết cục chính và biểu đồ rừng", (("Bảng", r"^Hiệu B − A theo từng chu kỳ"),
                                             ("Bảng", r"^Hiệu B − A từng người"),
                                             ("Hình", r"^Hiệu B − A trung bình"))),
    (r"bảng kết cục theo thời điểm đo", (("Bảng", r"^Kết cục theo thời điểm đo"),)),
)


def so_cho_loi_chi(van: str) -> str:
    """Lời văn «ở hình kết quả», «trong bảng trên» của phần chính mang số của đúng bảng, hình ấy. Không có bảng hay hình
    nào mang tên khớp thì giữ nguyên chữ."""
    dong = van.split("\n")
    ten = [(loai, m[1], m[2]) for d in dong for loai, mau in (("Bảng", _TEN_BANG), ("Hình", _ANH))
           for m in [mau.match(d)] if m]
    vi = van.find(f"\n{_CHUONG_BS}")
    chinh, phu = (van[:vi], van[vi:]) if vi >= 0 else (van, "")
    for chu, can in _CHI_BANG_TEN:
        so = [next((f"{loai} {s}" for k, s, t in ten if k == loai and re.search(mau, t)), "") for loai, mau in can]
        if all(so):
            chinh = re.sub(chu, " và ".join(x for x in (", ".join(so[:-1]), so[-1]) if x), chinh)
    # hình từng SNP chỉ vẽ cho phân tích chính: ở phân tích độ nhạy câu này không chỉ tới hình nào
    phu = re.sub(r"(?m)^Liên quan SNP–kết cục và [^\n]*hình phân tán và hình tỷ số Wald từng SNP\.[ ]*\n", "", phu)
    ra, gan = [], ""
    for d in chinh.split("\n"):
        m = _TEN_BANG.match(d)
        gan = f"Bảng {m[1]}" if m else gan
        ra.append(d.replace("không nằm trong bảng trên", f"không nằm trong {gan}") if gan else d)
    return "\n".join(ra) + phu


def cau_dan(van: str) -> str:
    """Mỗi bảng, hình của phần chính chưa được nhắc ở chữ đứng trước nó thì có một câu dẫn ngay trước nó (ICMJE: đánh số
    theo thứ tự nhắc lần đầu; nhắc sau khi bảng đã hiện ra thì chưa phải lời dẫn); phần Kết quả nhắc cả dãy bảng và hình
    của phần bổ sung. Gọi sau khi đánh số xong bảng, hình."""
    bs = van.find(f"\n{_CHUONG_BS}")
    chinh, phu = (van[:bs], van[bs:]) if bs >= 0 else (van, "")
    dem = Counter(doan_dau(m[2]) for d in chinh.split("\n") for m in [_TEN_BANG.match(d)] if m)
    ra: List[str] = []
    khoi, da_neu, co = "", set(), set()  # type: str, set, set
    for d in chinh.split("\n"):
        if _KHOI.match(d):
            khoi = d
        b, a = _TEN_BANG.match(d), _ANH.match(d)
        cau = _cau_bang(b[1], b[2], khoi, dem, da_neu) if b else _cau_hinh(a[1], a[2]) if a else ""
        if cau and f"{'Bảng' if b else 'Hình'} {(b or a)[1]}" not in co:
            ra += [cau + "  ", ""]
        ra.append(d)
        co |= nhac_ngoai_ten(d)
    chinh = "\n".join(ra)
    day = []
    for loai, mau in (("Bảng", _TEN_BANG), ("Hình", _ANH)):
        so = [m[1] for d in phu.split("\n") for m in [mau.match(d)] if m]
        if so:
            noi = " đến " if len(so) > 2 else " và "
            day.append(f"{loai} {so[0]}" + (f"{noi}{loai} {so[-1]}" if len(so) > 1 else ""))
    dau, het = _chuong(chinh, _CHUONG_KQ)
    if day and dau >= 0 and not duoc_nhac(" ".join(day)) <= nhac_ngoai_ten(chinh):
        kq, noi = chinh[dau:het], "phần Kết quả bổ sung"
        vi = kq.find(noi)
        if vi >= 0:
            kq = f"{kq[:vi + len(noi)]} ({', '.join(day)}){kq[vi + len(noi):]}"
        else:
            m = re.search(r"\n+---\s*$", kq)
            cuoi = m.start() if m else len(kq.rstrip())
            kq = f"{kq[:cuoi].rstrip()}\n\nCác bảng và hình khác ở {noi} ({', '.join(day)}).  \n{kq[cuoi:]}"
        chinh = chinh[:dau] + kq + chinh[het:]
    return chinh + phu


#: bảng có tên in đậm ở phần Phương pháp (lịch của thử nghiệm bậc thang)
_BANG_PP = re.compile(r"^\*\*(?!Hình )([^*\n]+)\*\*[ \t]*\n\n(?=\|)", re.M)


def so_bang_phuong_phap(van: str) -> str:
    """Bảng của phần Phương pháp cũng mang số; các bảng đứng sau đánh số lại theo thứ tự xuất hiện."""
    dau, het = _chuong(van, _CHUONG_PP)
    if dau < 0 or not _BANG_PP.search(van[dau:het]):
        return van
    dem = iter(range(1, 100))
    pp = _BANG_PP.sub(lambda m: f"*Bảng 0{next(dem)}. {m[1]}*  \n\n", van[dau:het])
    pp = pp.replace("sơ đồ thiết kế dưới đây ghi", "Bảng 01 ghi")
    van = van[:dau] + pp + van[het:]
    m = re.search(r"^## PHỤ LỤC", van, re.M)
    than, sau = (van[:m.start()], van[m.start():]) if m else (van, "")
    so = [m[1] for d in than.split("\n") for m in [_TEN_BANG.match(d)] if m and not m[1].startswith("S")]
    moi = {x: str(i) for i, x in enumerate(so, 1)}
    return re.sub(r"\bBảng (\d+)(?=[.\s,;:)])", lambda m: f"Bảng {moi.get(m[1], m[1])}", than) + sau


def hoan_thien(van: str, ket_cuc: str = "") -> str:
    """Bước cuối trên bản đã đánh số: gọn tên bảng, bỏ cột trống, thêm câu dẫn. `ket_cuc`: tên kết cục của phân tích
    chính, đặt vào tên bảng của nó."""
    dong, ra, i, trong = so_bang_phuong_phap(van).split("\n"), [], 0, False
    while i < len(dong):
        d = dong[i]
        if d.startswith("## "):
            trong = "KẾT QUẢ" in d
        m = _TEN_BANG.match(d)
        if m:
            k = next((j for j in range(i + 1, min(i + 6, len(dong))) if dong[j].startswith("|")), None)
            d = f"*Bảng {m[1]}. {_kem_ket_cuc(ten_bang(m[2], _o(dong[k])[0] if k is not None else ''), ket_cuc)}*  "
        if trong and d.startswith("|"):
            j = _bang(dong, i)
            ra += bo_cot_trong(dong[i:j])
            i = j
            continue
        ra.append(d)
        i += 1
    return cau_dan(so_cho_loi_chi("\n".join(ra)))


# ───────────────────────────── tự kiểm ─────────────────────────────
#: «Bảng 2b»: số bảng kèm chữ cái là số của bản nháp, bản gửi đi chỉ có số trần hoặc «S» kèm số
_NHAC_SO_CHU = re.compile(r"\b(?:Bảng|Hình) S?\d+[a-z]\b")


def loi_bang_hinh(sach: str) -> List[str]:
    """Lỗi trình bày bảng, hình mà phản biện sẽ gạch: bảng hay hình không được nhắc trong bài; bảng của phần chính không
    có số và tên. Phụ lục bảng kiểm không tính."""
    van = re.split(r"^## PHỤ LỤC", sach, maxsplit=1, flags=re.M)[0]
    co = nhac_ngoai_ten(van)
    dong = van.split("\n")
    ten = [f"Bảng {m[1]}" if m.re is _TEN_BANG else f"Hình {m[1]}"
           for d in dong for m in [_TEN_BANG.match(d) or _ANH.match(d)] if m]
    ra = []
    thieu = [x for x in dict.fromkeys(ten) if x not in co]
    if thieu:
        ra.append("bảng, hình chưa được nhắc trong bài: " + ", ".join(thieu))
    # 26/12/2026 (đọc bài bắt chéo): câu «… ở Bảng 2b» đi nguyên vào bản gửi tạp chí, bài không có bảng nào mang số đó
    chu = set(_NHAC_SO_CHU.findall(van))
    la = [x for x in sorted(co | chu) if x not in ten and not any(y[:-1] == x for y in chu)]
    if la:
        ra.append("câu nhắc tới bảng, hình không có trong bài: " + ", ".join(la))
    muc, khong_ten = "", []
    for i, d in enumerate(dong):
        if d.startswith("## "):
            muc = d[3:].strip()
        if d.startswith("|") and not (i and dong[i - 1].startswith("|")):
            tren = next((dong[j] for j in range(i - 1, max(i - 6, -1), -1) if _TEN_BANG.match(dong[j])), None)
            if tren is None:
                khong_ten.append(muc)
    if khong_ten:
        ra.append("bảng không có số và tên ở " + ", ".join(dict.fromkeys(khong_ten)))
    return ra
