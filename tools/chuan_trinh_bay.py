#!/usr/bin/env python3
"""Chuẩn TRÌNH BÀY tài liệu nghiên cứu y khoa — dùng chung cho MỌI cổng G0-G10.

★ VÌ SAO TỒN TẠI (01/09/2026, bác sĩ báo: «cấu trúc trình bày chưa đúng chuẩn,
nhiều ký tự AI, ký tự lạ, size chữ chưa đúng»). Đo trên đề tài thật C1a:

  - 0/11 bộ sinh .docx của cổng đặt font — không cổng nào khai Times New Roman.
  - G1 (ĐỀ CƯƠNG — tài liệu quan trọng nhất) ra font **Courier New 9pt**; G2 và
    G9 cùng lỗi. Nguyên nhân gốc: `p.style.font.name = "Courier New"` — `p.style`
    trỏ style **Normal DÙNG CHUNG**, nên đặt cho MỘT dòng bảng là đổi font CẢ
    TÀI LIỆU. Lỗi im lặng: file vẫn mở được, guardrail vẫn PASS.
  - 4.146 ký tự không thuộc văn bản khoa học trong 16 file .md (box-drawing
    ═ ─ ║ █ ╠, emoji ✅ ⚠ 🔴 ⛔ 📦, ô tick ☐ ☑).

RANH GIỚI CỐ Ý — sửa ở LỚP XUẤT BẢN, không đụng chuỗi nội bộ:
  - `.docx` = bản bác sĩ IN và NỘP hội đồng ⇒ làm sạch tuyệt đối + font chuẩn.
  - `.md` và log terminal = bản máy đọc/vận hành, 239 test và guardrail đang
    đọc đúng các ký hiệu đó làm TÍN HIỆU ⇒ GIỮ NGUYÊN. Xoá ồ ạt sẽ phá tín
    hiệu cảnh báo và hàng trăm chốt — hại nhiều hơn lợi.

Cỡ chữ 13pt: khớp mẫu tài liệu khoa học đang dùng trong chính repo này
(Bai-bao-giao-thuc, DE_CUONG_THONG_NHAT, G0, G2 đều 13pt). Đổi được qua tham số.
Cần bác sĩ kiểm chứng.
"""

from __future__ import annotations

import re
from typing import Any, Iterable

FONT_CHUAN = "Times New Roman"
CO_CHU_CHUAN = 13          # pt — thân bài
CO_CHU_BANG = 11           # pt — nội dung bảng (nhỏ hơn thân bài, vẫn đọc được in giấy)
FONT_MA_NGUON = "Consolas"  # chỉ cho khối mã/lệnh, KHÔNG lan ra thân bài

# Ký hiệu trang trí → tương đương VĂN BẢN khoa học. Nguyên tắc: giữ NGHĨA,
# bỏ hình. Không xoá trắng những ký hiệu mang thông tin (đạt/không đạt/cảnh
# báo) vì mất nghĩa còn tệ hơn xấu chữ.
_THAY_KY_HIEU = {
    "✅": "[Đạt]", "✔": "[Đạt]", "☑": "[x]", "☐": "[ ]",
    "❌": "[Không đạt]", "✗": "[Không đạt]", "✘": "[Không đạt]",
    "⚠️": "[Lưu ý]", "⚠": "[Lưu ý]",
    "🔴": "[Nghiêm trọng]", "🟠": "[Cảnh báo]", "🟡": "[Cần xem]", "🟢": "[Bình thường]",
    "⚪": "[Chưa xác định]", "🔵": "[Thông tin]",
    "⛔": "[Chặn]", "🚧": "[Đang dừng]", "🔒": "[Cổng ký]", "🔓": "[Đã mở]",
    "★": "*", "☆": "*", "•": "-", "◌": "( )", "◆": "-", "▪": "-", "●": "-",
}
# Emoji thuần trang trí — bỏ hẳn, không mang thông tin phán định
_BO_HAN = "📋📄📊📈📉📦📁📂🔍🔎🎯🎼🧭🧩🧪🧬🩺💾💡🛡️🛡📌📎🗂️🗂✍️✍🐍🔧⚡🌍🩹🔁🔀⏳⏱️"


def _la_ky_tu_ve(ch: str) -> bool:
    """True nếu ký tự thuộc nhóm VẼ KHUNG/khối — ASCII art của terminal."""
    o = ord(ch)
    return 0x2500 <= o <= 0x257F or 0x2580 <= o <= 0x259F


#: ô kiểm của BIỂU MẪU trong Word (☐ chưa chọn · ☒/☑ đã chọn) — người ký đánh dấu trên giấy; là thành phần của mẫu,
#: không phải ký hiệu trang trí. «[ ]» chỉ là dạng thô của Markdown.
O_KIEM_MAU = ("☐", "☑", "☒")


def dem_ky_tu_trang_tri(text: str) -> int:
    """Số ký tự trang trí còn trong văn bản Word — MỘT thước cho bộ xuất và bộ kiểm chi tiết. Ô kiểm KHÔNG tính.

    Trước 23/12/2026 hai nơi tự đếm và đều tính cả ô kiểm mà cửa ra Word cố ý giữ ⇒ hai gói câu hỏi bảo vệ (trích nguyên
    văn phiếu C1a, mẫu đơn BTM) đỏ mãi, chạy lệnh sửa mà báo cáo gợi ý bao nhiêu lần cũng không hết."""
    return sum(1 for ch in text if ch not in O_KIEM_MAU and (_la_ky_tu_ve(ch) or ch in _THAY_KY_HIEU or ch in _BO_HAN))


#: mũi tên mà luật chung đổi thành chữ (`doi_mui_ten`) — bộ đo dùng chung để bắt mũi tên còn sót (W3)
MUI_TEN_RE = re.compile(r"[→⟶➜➔⇒↳←↔]")


def doi_mui_ten(s: str) -> str:
    """LUẬT CHUNG đổi mũi tên thành chữ — MỘT nguồn cho thân bài lẫn mã nội dòng.

    Bác sĩ quyết 17/10/2026 (hai lần, đã biết số đo lệch nghĩa trên C1a gồm cả đường dẫn khoá): «→» thành « đến » cho
    MỌI Word cổng G0–G10 và đề cương nộp, không bảo vệ mũi tên ở chỗ nào. 07/12/2026: cửa ra Word (06/12) lỡ để nguyên
    «→» bên trong `mã` (12 chỗ trên Word dựng lại của hai đề tài thật) ⇒ áp lại luật chung cho run mã. Nuốt khoảng
    trắng hai bên để không sinh khoảng trắng đôi."""
    s = re.sub(r"[ \t]*[→⟶➜➔][ \t]*", " đến ", s)
    s = re.sub(r"[ \t]*⇒[ \t]*", " suy ra ", s)
    s = re.sub(r"[ \t]*[↳←][ \t]*", " ", s)
    return re.sub(r"[ \t]*↔[ \t]*", " - ", s)


def lam_sach_van_ban(text: str, giu_o_kiem: bool = False) -> str:
    """Chuyển văn bản artifact sang dạng trình bày tài liệu khoa học.

    Ba việc, theo đúng thứ tự: (1) dòng CHỈ gồm ký tự vẽ khung → dòng phân
    cách bằng gạch ngang chuẩn; (2) ký tự vẽ khung còn lại (viền trái/phải của
    khối chứng nhận) → bỏ, giữ nội dung bên trong; (3) ký hiệu/emoji → tương
    đương văn bản. KHÔNG đụng dấu tiếng Việt, số liệu, PMID/DOI.

    `giu_o_kiem` (cửa ra Word): giữ ô kiểm ☐/☑/☒ — 06/12/2026 đo thấy cửa ra Word đổi ☐ thành «[ ]» mà giữ ☒: phiếu
    đăng ký BVQY175 ra hai kiểu ô kiểm trên cùng một dòng, trang ký thống kê viên của gói khuôn SAP mất ô kiểm.
    """
    ra: list[str] = []
    for dong in text.split("\n"):
        loi = dong.strip()
        # (1) dòng thuần ký tự vẽ (╔════╗, ────, ═════) → gạch phân cách
        if loi and all(_la_ky_tu_ve(c) or c.isspace() for c in loi):
            ra.append("-" * 60)
            continue
        # (2) viền khối: bỏ ký tự vẽ, giữ nội dung
        if any(_la_ky_tu_ve(c) for c in dong):
            dong = "".join(" " if _la_ky_tu_ve(c) else c for c in dong)
            dong = re.sub(r"\s{2,}", "  ", dong).rstrip()
        ra.append(dong)
    out = "\n".join(ra)
    # (3) ký hiệu → văn bản. Thay chuỗi dài trước (⚠️ trước ⚠) để không sót
    # variation-selector U+FE0F đứng lẻ.
    for k in sorted(_THAY_KY_HIEU, key=len, reverse=True):
        if giu_o_kiem and k in O_KIEM_MAU:
            continue
        out = out.replace(k, _THAY_KY_HIEU[k])
    out = doi_mui_ten(out)
    for ch in _BO_HAN:
        out = out.replace(ch, "")
    out = _PC.chu_sach(out.replace("\ufe0f", ""))
    # Dọn khoảng trắng thừa do việc thay thế sinh ra (không đụng đầu dòng để
    # giữ thụt lề danh sách)
    out = re.sub(r"[ \t]{3,}", "  ", out)
    out = re.sub(r"[ \t]+\n", "\n", out)
    return out


# ════════════════════════════════════════════════════════════════════════════════════════════════════════════════════
# CHUẨN CHỮ TIẾNG VIỆT Ở CỬA RA WORD (06/12/2026, bác sĩ: «…chuẩn trình bày của văn bản, của cập nhật chứng cứ y khoa,
# đề cương nghiên cứu, bảng, các loại đồ thị và các vấn đề liên quan văn bản của hệ thống nghiên cứu y khoa…»).
#
# Nguyên nhân gốc: luật K11 (bác sĩ 20–22/11/2026) chỉ CHẤM hai sản phẩm cuối (đề cương nộp, bản thảo tạp chí); mọi tài
# liệu Word khác (artifact G0–G9, hồ sơ Hội đồng Đạo đức, phiếu đồng ý, gói tạp chí, gói bảo vệ) đi qua cửa ra chỉ làm
# font + ký tự trang trí ⇒ đo 06/12 còn ngày ISO, «0.76», «vs», «≥3», «kg/m2», chữ IN HOA nhấn mạnh trong cả trăm tệp.
# Ở đây cửa ra ÁP đúng các luật K11 biến đổi được một cách tất định — mỗi phép đổi khớp đúng vùng bộ chấm
# `kiem_de_cuong_nop_hoi_dong.loi_k11` bắt, nên bản Word ra khỏi cửa là đạt các mục đó mà không ai phải nhớ.
#
# KHÔNG tự đổi (để bộ sinh viết đúng từ nguồn, bộ chấm báo): số thập phân không bắt đầu bằng «0.» (dễ nhầm số mục «2.2»,
# phiên bản «1.0», mã «E11.9»), nhóm nghìn (dễ nhầm mã, số điện thoại, PMID), ký hiệu nội bộ (K8 — nội dung, không phải
# trình bày).
# Vùng BẢO VỆ (giữ nguyên văn): danh mục tài liệu tham khảo, khối/ký tự mã, URL, DOI, PMID, thư điện tử, tên tệp,
# nội dung
# trong ngoặc kép (trích nguyên văn — chỉ đổi DẤU ngoặc), cột bảng khai «nguyên văn». Chữ IN HOA còn được giữ ở tiêu đề,
# phụ lục (phiếu cho người điền), dòng mở đầu bằng chữ đậm và ô bảng viết hoa toàn bộ — đúng ngoại lệ của K11.
# Chỉ áp cho tài liệu TIẾNG VIỆT; bản thảo tiếng Anh (tạp chí quốc tế) giữ quy ước tiếng Anh.
# Tự kiểm bảo toàn chữ: phép đổi chỉ được đổi dấu, khoảng trắng, chữ hoa/thường, thứ tự ngày và «vs»→«so với»;
# lệch ⇒ giữ
# nguyên văn bản gốc và ghi vào `CANH_BAO_BAO_TOAN` (test đòi rỗng trên kho thật).
# ════════════════════════════════════════════════════════════════════════════════════════════════════════════════════

import datetime as _dt  # noqa: E402
import sys as _sys  # noqa: E402
from collections import Counter as _Counter  # noqa: E402
from pathlib import Path as _Path  # noqa: E402

if str(_Path(__file__).resolve().parent) not in _sys.path:
    _sys.path.insert(0, str(_Path(__file__).resolve().parent))
import placeholder_contract as _PC  # noqa: E402
import so_mu as _SM  # noqa: E402 — bảng ký hiệu có số mũ dùng chung với hệ chứng cứ

_VI_RIENG = "ăâđêôơưạảấầẩẫậắằẳẵặẹẻẽếềểễệỉịọỏốồổỗộớờởỡợụủứừửữựỳỵỷỹ"
_VI_RIENG = _VI_RIENG + _VI_RIENG.upper()

#: tỷ lệ tối thiểu chữ cái riêng của tiếng Việt để coi một văn bản là tiếng Việt (văn xuôi tiếng Việt ≈ 15–25%; văn bản
#: tiếng Anh có vài tên riêng Việt < 1%)
NGUONG_TIENG_VIET = 0.03

# Cùng mẫu với bộ chấm K11 (kiem_de_cuong_nop_hoi_dong) — sửa một bên phải sửa cả hai; test đối chiếu chéo trên kho
# thật.
_NGAY_ISO_CUA_RA = re.compile(
    r"(?<![\w/.-])((?:19|20)\d{2})-([01]\d)-([0-3]\d)"
    r"(?:[T ]([0-2]\d):([0-5]\d)(?::[0-5]\d(?:\.\d+)?)?(Z|[+-][01]\d:?[0-5]\d)?)?(?![\w-]|[.:]\w)")
_SO_KHONG_CHAM_RE = re.compile(r"(?<![\w.,])0\.(\d+)(?!\d|\.\d)")
_TLTK_DE_MUC_RE = re.compile(r"(?:#{1,3}\s*)?(?:[IVX\d]+\.?\s*)?(?:TÀI LIỆU THAM KHẢO|Tài liệu tham khảo|REFERENCES|"
                             r"References)\s*:?")
#: số thập phân dấu chấm đứng NGAY SAU nhãn ước lượng thống kê («OR=3.41», «HR 1.25», «AUC: 0.8») — chắc chắn là thập
#: phân, kể cả dạng giống nhóm nghìn («OR = 2.783»); và khoảng tin cậy trong ngoặc ngay sau nó («(1.20–9.70)»).
_NHAN_UOC_LUONG_CUA_RA = r"(?:a?OR|a?HR|a?RR|IRR|S?MD|AUC|ICC|NNT|NNH|ρ|κ|β)"
_SO_SAU_NHAN_RE = re.compile(rf"(?<![\w.])({_NHAN_UOC_LUONG_CUA_RA}\s?[=:≈]?\s?)(\d+)\.(\d+)(?!\d|\.\d)")
#: khoảng «(a.b–c.d)» / «(95% CI a.b–c.d)» — đổi khi KHÔNG giống nhóm nghìn (phần lẻ khác đúng 3 chữ số) để không đọc
#: nhầm «(1.000–2.000)» người/đồng
_KHOANG_CHAM_RE = re.compile(r"(\(\s*(?:95\s?%\s?(?:CI|KTC)[:,]?\s*)?)(\d+)\.(\d{1,2}|\d{4,})(\s?[–-]\s?)"
                             r"(\d+)\.(\d{1,2}|\d{4,})(?=\s*[);,])")
_VS_CUA_RA = re.compile(r"(?<![\wÀ-ỹ])vs\.?(?![\wÀ-ỹ])")
_DON_VI_SI_CUA_RA = (r"mmHg|mg/dL|g/dL|g/L|mmol/L|µmol/L|μmol/L|mEq/L|mL|mg|kg|mmol|µmol|μmol|mcg|µg|μg|IU|cm|mm|°C|"
                     r"kPa|"
                     r"lần/phút|nhịp/phút")
#: Phần nguyên khác 0 và đúng ba chữ số sau dấu chấm («5.000 mg/g», «1.500 mL») là NHÓM NGHÌN viết đúng: để nguyên. Đổi
#: thành «5,000 mg/g» là in sai nghìn lần (29/12/2026, đọc bản Word đề cương sắp nộp). «0.125 mg», «12.5%» vẫn đổi.
_SO_CHAM_CO_DON_VI_RE = re.compile(rf"(?<![\w.,/-])(?![1-9]\d{{0,2}}\.\d{{3}}(?!\d))(\d+)\.(\d+)"
                                   rf"(?=\s?(?:%|(?:{_DON_VI_SI_CUA_RA})(?!\w)))")
_SO_DINH_DON_VI_CUA_RA = re.compile(rf"(?<![\w.,/-])(\d+(?:[.,]\d+)?)({_DON_VI_SI_CUA_RA})(?!\w)")
_DON_VI_SAI_CUA_RA = re.compile(r"(?<![\w])(?:mm ?hg|mm Hg|MMHG|mg/dl|mmol/l|g/dl|ml(?:/ph[uú]t)?|kg/m2)(?![\w²])")
_DON_VI_DUNG_CUA_RA = {"mmhg": "mmHg", "mm hg": "mmHg", "mg/dl": "mg/dL", "mmol/l": "mmol/L", "g/dl": "g/dL",
                       "ml": "mL", "ml/phút": "mL/phút", "ml/phut": "mL/phút", "kg/m2": "kg/m²"}
_SO_SANH_SAU_RE = re.compile(r"([<>≤≥])(?=\d)")
_SO_SANH_TRUOC_RE = re.compile(r"(?<=[\w)%])([<>≤≥])(?=\s?\d)")
#: vế không dấu của một cụm nhấn mạnh. Hạ riêng vế có dấu thì đề cương và bài in «phân tích GIAI thừa», «hiệu ứng TRUNG
#: bình», «cả HAI loại», «phân tích bổ SUNG» (25/12/2026, đọc bài thử nghiệm giai thừa); hai bộ hạ chữ dùng chung mẫu
#: «HAI» chỉ là số khi đi với «CẢ», «THỨ», «TRONG» hoặc đứng trước danh từ đếm được; đứng riêng là chữ viết tắt của
#: nhiễm khuẩn liên quan chăm sóc y tế. «TƯ» là số thứ tự chỉ khi sau «THỨ», còn lại là «trung ương».
_SAU_SO_HAI = (r"(?:(?i:can thiệp|phía|phương pháp|cách|chiều|vế|lần đo|người phản biện|người độc lập|bên)"
               r"|NHÓM|NHÁNH|LOẠI|LỚP|MỨC|MẪU|BIẾN|CỘT|CỔNG|BƯỚC|HỆ|BẢNG|TEST|NGƯỜI|TRUNG BÌNH|GIAI ĐOẠN|THỜI ĐIỂM"
               r"|ĐIỀU KIỆN|LỰA CHỌN|KẾT CỤC|YẾU TỐ)(?![\wÀ-ỹ-])")
VE_KHONG_DAU = (r"(?:(?<=[Cc][Ảả] )|(?<=[Tt][Hh][Ứứ] )|(?<=TRONG ))HAI|HAI(?= " + _SAU_SO_HAI + r")"
                r"|(?<=[Tt][Hh][Ứứ] )TƯ|GIAI(?= (?:THỪA|ĐOẠN))|TRUNG(?= BÌNH)|(?<=BỔ )SUNG|(?<=THỜI )GIAN"
                r"|LIÊN(?= (?:QUAN|TỤC))|(?<=[Ll][Ii][Êê][Nn] )QUAN|(?<=[Dd][Uu][Yy] )NHẤT|DUY(?= NHẤT)"
                r"|(?<=[Tt][Ậậ][Pp] )CON")
_VE_KHONG_DAU_RE = re.compile(rf"(?<![\w-])(?:{VE_KHONG_DAU})(?![\w-])")


def ha_ve_khong_dau(s: str) -> str:
    """Hạ vế không dấu của cụm nhấn mạnh; gọi TRƯỚC khi hạ vế có dấu (mẫu nhìn chữ hoa đứng cạnh)."""
    return _VE_KHONG_DAU_RE.sub(lambda m: m[0].lower(), s)


#: một âm tiết tiếng Việt, có hoặc không có dấu
AM_TIET_VIET = re.compile(
    r"(?:ngh|ng|nh|gh|gi|kh|ph|qu|th|tr|ch|[bcdđghklmnpqrstvx])?"
    r"[aàáảãạăằắẳẵặâầấẩẫậeèéẻẽẹêềếểễệiìíỉĩịoòóỏõọôồốổỗộơờớởỡợuùúủũụưừứửữựyỳýỷỹỵ]{1,3}(?:ch|ng|nh|[cmnpt])?",
    re.IGNORECASE)
#: âm tiết không dấu chỉ có chừng này vần; «PII», «SAE», «CEA» không phải tiếng Việt
_AM_TIET_KHONG_DAU = re.compile(
    r"(?:ngh|ng|nh|gh|gi|kh|ph|qu|th|tr|ch|[bcdđghklmnpqrstvx])?"
    r"(?:oai|oay|uya|ai|ao|au|ay|eo|ia|iu|oa|oe|oi|ua|ui|uy|[aeiouy])(?:ch|ng|nh|[cmnpt])?", re.IGNORECASE)
#: chữ viết tắt trùng mặt chữ một âm tiết; đứng cạnh từ nhấn mạnh vẫn là chữ viết tắt
_VIET_TAT_GIONG_AM_TIET = frozenset(
    "AI DOI SAP PI CI SE SEM DE NI MI OA HA THA HAI TIA ICH HIT PET POC PEP CAP HAP VAP MAP MIC BIA CUA TƯ".split())


def giu_hoa_viet_tat(s: str, i: int, tu: str) -> bool:
    """Từ IN HOA `tu` ở vị trí `i` của `s` là chữ viết tắt phải giữ nguyên, không phải lời nhấn mạnh (25/12/2026)?

    Lời nhấn mạnh là một âm tiết tiếng Việt («KHÔNG», «ĐỦ»). Không đọc được thành âm tiết («ĐMV», «BVĐK», «SSI») hoặc có
    trong danh sách trùng mặt chữ («THA», «AI») ⇒ viết tắt. Trước đó bốn chỗ hạ chữ hoa mỗi chỗ một luật: đề cương nộp
    viết «đmv», «bvđk»; cửa ra viết «ai không được đứng tên tác giả», «ssi không giảm»."""
    if _VE_KHONG_DAU_RE.match(s, i) or (tu == "AI" and re.search(r"(?:KHÔNG|CHƯA|BẤT KỲ)\s+$", s[:i])):
        return False
    am_tiet = _AM_TIET_KHONG_DAU if tu.replace("Đ", "D").isascii() else AM_TIET_VIET
    return tu in _VIET_TAT_GIONG_AM_TIET or not am_tiet.fullmatch(tu)


#: chữ đầu là ký hiệu, viết hoa là đổi nghĩa: chữ Hy Lạp («β» thành «Β»), chữ thường có mũ hoặc đứng trước dấu so sánh
#: («f²», «n = 30»), tên có chữ hoa bên trong («eGFR» là mức lọc cầu thận, «EGFR» là một thụ thể; «pH», «hs-CRP»)
_KY_HIEU_DAU_RE = re.compile(r"[\u00b5\u0370-\u03ff]|[a-z](?:[²³⁴₀-₉]|\s*[=<>≤≥])|[a-z]{1,4}[A-Z]|[a-z]{1,2}-[A-Z]")


#: bài chẩn đoán gọi một thứ bằng một tên (26/12/2026). Sơ đồ luồng và bảng của bộ máy viết «xét nghiệm chỉ điểm», «tiêu
#: chuẩn tham chiếu», «giá trị tiên đoán»; lời văn viết «xét nghiệm đánh giá», «chuẩn tham chiếu», «giá trị dự báo»
_TEN_CHAN_DOAN = (
    (re.compile(r"\b([Xx])ét nghiệm chỉ điểm\b"), r"\1ét nghiệm đánh giá"),
    (re.compile(r"\btiêu chuẩn tham chiếu\b"), "chuẩn tham chiếu"),
    (re.compile(r"\bTiêu chuẩn tham chiếu\b"), "Chuẩn tham chiếu"),
    (re.compile(r"(?<=\bchuẩn tham chiếu) / (?=kết quả không xác định)"), " hoặc "),
    (re.compile(r"\b([Gg])iá trị (?:tiên|dự) đoán (?=dương|âm)"), r"\1iá trị dự báo "),
)


def ten_chan_doan(chu: str) -> str:
    """Tên gọi thống nhất của nghiên cứu chẩn đoán trong bản gửi đi và trên hình."""
    for mau, thay in _TEN_CHAN_DOAN:
        chu = mau.sub(thay, chu)
    return chu


def hoa_dau(s: str) -> str:
    """Viết hoa chữ đầu câu hoặc đầu ô bảng, trừ khi chữ đầu là ký hiệu (25/12/2026).

    Trước đó hơn 50 chỗ tự viết `s[:1].upper() + s[1:]`: đề cương nộp có «Β SNP–huyết áp», «EGFR (mL/phút)»,
    «F² 0,02»."""
    return s if not s or _KY_HIEU_DAU_RE.match(s) else s[:1].upper() + s[1:]


#: từ nhấn mạnh của K11 (`_IN_HOA_NHAN_RE`) — cụm chữ IN HOA chỉ được hạ khi chứa ít nhất một từ này (neo), để không
#: đụng
#: tên người viết hoa («NGUYỄN VĂN A») hay tên cơ quan trên bìa.
TU_NHAN_MANH_K11 = ("CAO", "THẤP", "KHÔNG", "CHỈ", "MỌI", "PHẢI", "LUÔN", "TĂNG", "GIẢM", "ĐÚNG", "SAI")
#: họ thường gặp: cụm mở bằng họ mà chỉ có neo «CAO» là họ tên viết hoa («TRẦN VĂN CAO»), không phải lời nhấn mạnh
_HO_VIET = frozenset(
    "NGUYỄN TRẦN LÊ PHẠM HOÀNG HUỲNH PHAN VŨ VÕ ĐẶNG BÙI ĐỖ HỒ NGÔ DƯƠNG LÝ ĐINH TRỊNH ĐOÀN LƯƠNG MAI TÔ TRƯƠNG CAO "
    "LÂM HÀ TẠ PHÙNG QUÁCH THÁI LƯU CHÂU VƯƠNG ĐÀO TỐNG THẠCH KIỀU ÂU LA TĂNG".split())
_TOKEN_HOA_RE = re.compile(r"(?<![\wÀ-ỹ])[A-ZÀ-ỸĐ]{2,}(?:\s+[A-ZÀ-ỸĐ]{2,})*(?![\wÀ-ỹ])")
# Vùng bảo vệ trong một đoạn: mã `…`, URL, DOI, PMID (cả dãy), thư điện tử, tên tệp có đuôi.
_VUNG_BAO_VE_RE = re.compile(
    r"`[^`]*`|https?://\S+|www\.\S+|\b10\.\d{4,9}/\S+|PMIDs?:?\s*\d+(?:\s*(?:[,;]|và)\s*\d{5,9})*|[\w.+-]+@[\w-]+\.[\w.]+"
    r"|[\w./-]+\.(?:md|json|csv|py|docx|pdf|png|xlsx|sav|rds|R|html|txt|jsonl)\b")
#: lời trích nguyên văn, dài bao nhiêu cũng giữ; không vắt qua một dấu mở khác (27/12/2026: câu trích biên bản dài hơn
#: 400 ký tự trong gói câu hỏi bảo vệ từng mất vùng bảo vệ, nên chữ và số trong lời trích bị sửa)
_NGOAC_CONG_RE = re.compile(r"“[^“”\n]*”")

#: cảnh báo bảo toàn chữ (văn bản gốc, văn bản đổi) — phép đổi lệch ⇒ giữ gốc và ghi ở đây
CANH_BAO_BAO_TOAN: list[tuple[str, str]] = []


_HU_TU_VIET_RE = re.compile(r"(?<![\wÀ-ỹ])(?:và|là|có|của|người|không|được|cho|với|trong|này|các|những|phút|ngày)"
                           r"(?![\wÀ-ỹ])", re.I)


def la_tieng_viet(text: str) -> bool:
    """True nếu văn bản là tiếng Việt (đủ tỷ lệ chữ cái riêng của tiếng Việt)."""
    chu = [c for c in text if c.isalpha()]
    if not chu:
        return False
    if len(chu) < 40:  # đoạn ngắn: chữ riêng tiếng Việt HOẶC một hư từ tiếng Việt thường gặp («và», «là», «của»…)
        return any(c in _VI_RIENG for c in chu) or bool(_HU_TU_VIET_RE.search(text))
    return sum(c in _VI_RIENG for c in chu) / len(chu) >= NGUONG_TIENG_VIET


#: đề mục tóm tắt tiếng Anh của bài tiếng Việt: cả mục giữ quy ước tiếng Anh, vì câu ngắn «OR 0.85 (95% CI …)» không đủ
#: chữ để tự nhận ra là tiếng Anh
DE_MUC_TOM_TAT_ANH_RE = re.compile(r"(?:#{1,3}\s*)?ABSTRACT", re.I)


def _la_muc_giu_nguyen(de_muc: str) -> bool:
    """Đề mục của phần không áp chuẩn chữ tiếng Việt: danh mục tài liệu tham khảo, tóm tắt tiếng Anh."""
    return bool(_TLTK_DE_MUC_RE.fullmatch(de_muc) or DE_MUC_TOM_TAT_ANH_RE.fullmatch(de_muc))


def _iso_sang_vn(m: "re.Match[str]") -> str:
    """«2026-12-04» ⇒ «04/12/2026»; có giờ ⇒ «04/12/2026 05:56»; có múi giờ ⇒ đổi sang giờ Việt Nam và ghi rõ (cùng quy
    ước lõi trình bày bên chứng cứ). Ngày không hợp lệ ⇒ giữ nguyên."""
    y, mo, d, h, mi, z = m.groups()
    try:
        if h is None:
            _dt.date(int(y), int(mo), int(d))
            return f"{d}/{mo}/{y}"
        t = _dt.datetime(int(y), int(mo), int(d), int(h), int(mi))
        if z:
            lech = 0 if z == "Z" else (1 if z[0] == "+" else -1) * (int(z[1:3]) * 60 + int(z[-2:]))
            t = t + _dt.timedelta(minutes=7 * 60 - lech)
            return t.strftime("%d/%m/%Y %H:%M") + " (giờ Việt Nam)"
        return t.strftime("%d/%m/%Y %H:%M")
    except ValueError:
        return m.group(0)


def _khung_bao_toan(s: str) -> "_Counter[str]":
    """Tập ký tự chữ–số (không phân biệt hoa thường) sau khi quy các phép đổi hợp lệ về một dạng — so trước/sau để chắc
    phép đổi không thêm/bớt chữ nào ngoài các phép đã khai."""
    s = _SM.ve_thuong(s).replace("ᵐ", "m").replace("°", "o").replace(" (giờ Việt Nam)", "")
    # mốc thời gian: ISO (gốc) và dd/mm/yyyy [HH:MM] (đã đổi, có thể đã quy về giờ Việt Nam) — bỏ ở CẢ hai phía
    s = _NGAY_ISO_CUA_RA.sub(" ", s)
    s = re.sub(r"\d{2}/\d{2}/\d{4}(?: \d{2}:\d{2})?", " ", s)
    s = _VS_CUA_RA.sub("sovới", s)
    s = re.sub(r"so với", "sovới", s)
    return _Counter(c for c in s.casefold() if c.isalnum())


def _doi_cuc_bo(s: str) -> str:
    """Các phép đổi CÓ đổi độ dài, cục bộ trong một đoạn chữ không bảo vệ (đã tách vùng bảo vệ và nội dung ngoặc
    kép)."""
    s = _NGAY_ISO_CUA_RA.sub(_iso_sang_vn, s)
    s = _SO_KHONG_CHAM_RE.sub(r"0,\1", s)
    s = _SO_SAU_NHAN_RE.sub(r"\1\2,\3", s)
    s = _KHOANG_CHAM_RE.sub(r"\1\2,\3\4\5,\6", s)
    s = _SO_CHAM_CO_DON_VI_RE.sub(r"\1,\2", s)
    s = _VS_CUA_RA.sub("so với", s)
    s = _SO_DINH_DON_VI_CUA_RA.sub(r"\1 \2", s)  # khoảng trắng TRƯỚC, rồi mới chuẩn chữ đơn vị (luỹ đẳng «25kg/m2»)
    s = re.sub(r"(?<=\d)(kg/m2|mmHg|mg/dl|mmol/l|g/dl|ml)(?![\w²])", r" \1", s)
    s = _DON_VI_SAI_CUA_RA.sub(lambda m: _DON_VI_DUNG_CUA_RA.get(m.group(0).lower().replace("  ", " "), m.group(0)), s)
    s = _SO_SANH_TRUOC_RE.sub(r" \1", s)
    s = _SO_SANH_SAU_RE.sub(r"\1 ", s)
    return _SM.chuan_ky_hieu(s)                  # «1,73 m2», «× 109/L», «I2 = 45%» ⇒ số mũ thật (27/12/2026)


def _tach_bao_ve(s: str, ca_ngoac: bool = True) -> list[tuple[str, bool]]:
    """Tách đoạn chữ thành các mảnh (chữ, có_bảo_vệ). `ca_ngoac` ⇒ nội dung trong “…” cũng là vùng bảo vệ."""
    mau = _VUNG_BAO_VE_RE if not ca_ngoac else re.compile(_VUNG_BAO_VE_RE.pattern + "|" + _NGOAC_CONG_RE.pattern)
    ra: list[tuple[str, bool]] = []
    i = 0
    for m in mau.finditer(s):
        if m.start() > i:
            ra.append((s[i:m.start()], False))
        ra.append((m.group(0), True))
        i = m.end()
    if i < len(s):
        ra.append((s[i:], False))
    return ra


def doi_cuc_bo_an_toan(s: str) -> str:
    """Áp các phép đổi cục bộ lên mọi mảnh KHÔNG bảo vệ của `s`; tự kiểm bảo toàn chữ (lệch ⇒ trả nguyên `s`)."""
    if not s:
        return s
    moi = "".join(m if bv else _doi_cuc_bo(m) for m, bv in _tach_bao_ve(s))
    if moi != s and _khung_bao_toan(moi) != _khung_bao_toan(s):
        CANH_BAO_BAO_TOAN.append((s, moi))
        return s
    return moi


def vi_tri_ngoac_va_hoa(s: str, *, giu_hoa: bool = False) -> dict[int, str]:
    """Các thay ký tự GIỮ ĐỘ DÀI trên cả đoạn (vị trí → ký tự mới): ngoặc kép «…»/"…" ⇒ “…”; cụm IN HOA nhấn mạnh (có từ
    neo K11, đoạn có chữ thường, ngoài vùng bảo vệ và ngoài ngoặc) ⇒ chữ thường, viết hoa chữ đầu nếu đứng đầu câu.
    `giu_hoa` (tiêu đề, phụ lục, dòng mở bằng chữ đậm) ⇒ chỉ đổi ngoặc."""
    doi: dict[int, str] = {}
    bv = [(m.start(), m.end()) for m in _VUNG_BAO_VE_RE.finditer(s)]

    def _trong_bv(i: int) -> bool:
        return any(a <= i < b for a, b in bv)

    vt_thang = [i for i, c in enumerate(s) if c == '"' and not _trong_bv(i)]
    if len(vt_thang) % 2 == 0:
        for k, i in enumerate(vt_thang):
            doi[i] = "“" if k % 2 == 0 else "”"
    # Ngoặc lồng (06/12/2026: «…«mô tả có phân tích»…» từng thành “…“…”…” — hai lớp cùng một kiểu, người đọc không biết
    # lớp nào đóng): theo quy ước chính tả, lớp ngoài “…”, lớp trong ‘…’. Đếm độ sâu trên cả đoạn, bỏ vùng bảo vệ;
    # dấu đóng thừa ở độ sâu 0 vẫn thành ”. Đếm cả ngoặc cong “…” đã có (bộ sinh tự đổi «» ⇒ “” trước cửa ra, đo 06/12
    # trên đề cương nộp ra «“nguồn “tự túc” của khoa”») và ngoặc thẳng vừa đổi ở trên.
    sau = 0
    for i, c0 in enumerate(s):
        c = doi.get(i, c0)
        if c not in "«»“”" or _trong_bv(i):
            continue
        if c in "«“":
            moi = "“" if sau == 0 else "‘"
            sau += 1
        else:
            sau = max(sau - 1, 0)
            moi = "”" if sau == 0 else "’"
        if moi != c0:
            doi[i] = moi
        else:
            doi.pop(i, None)
    if giu_hoa or not any(ch.islower() for ch in s):
        return doi
    s2 = "".join(doi.get(i, c) for i, c in enumerate(s))
    ngoac = [(m.start(), m.end()) for m in _NGOAC_CONG_RE.finditer(s2)]
    for m in _TOKEN_HOA_RE.finditer(s2):
        tu = m.group(0).split()
        neo = {t for t in tu if t in TU_NHAN_MANH_K11}
        if not neo or (neo == {"CAO"} and len(tu) > 1 and tu[0] in _HO_VIET):
            continue
        if _trong_bv(m.start()) or any(a <= m.start() < b for a, b in ngoac):
            continue
        truoc = s2[:m.start()]
        dau_cau = (re.fullmatch(r"[\s\-–•*\d.)(“\"|]*", truoc) is not None
                   or re.search(r"[.!?]\s*$", truoc) is not None)
        for t in re.finditer(r"\S+", m.group(0)):
            i = m.start() + t.start()
            if giu_hoa_viet_tat(s2, i, t[0]):
                continue
            for k, ch in enumerate(t[0].lower()):
                if s2[i + k] != ch and not (dau_cau and i + k == m.start()):
                    doi[i + k] = ch
    return doi


_COT_NGUYEN_VAN_RE = re.compile(r"nguyên văn|trích (?:từ nguồn|dẫn nguyên)|verbatim|\bquote\b", re.IGNORECASE)


#: cột ĐỊNH DANH (PMID, DOI, NCT, mã, ID) — cùng mẫu bộ đo K11 (`kiem_de_cuong_nop_hoi_dong`): số trong đó là định danh
_COT_DINH_DANH_RE = re.compile(r"\s*(?:PMIDs?|DOI|NCT|Mã(?: \w+)?|ID)(?:\s*/\s*(?:PMIDs?|DOI|NCT))*\s*")


def la_cot_nguyen_van(tieu_de: str) -> bool:
    """Cột bảng chứa lời trích NGUYÊN VĂN (tiêu đề có «nguyên văn», «trích từ nguồn», «verbatim»…) hoặc ĐỊNH DANH
    (PMID, DOI, NCT, mã, ID — 06/12/2026, cùng bộ đo) — giữ nguyên chữ."""
    t = tieu_de or ""
    return bool(_COT_NGUYEN_VAN_RE.search(t) or _COT_DINH_DANH_RE.fullmatch(t))


def _cot_khong_doi_so(tieu_de: Iterable[str], cot_nguyen_van: set[int]) -> frozenset:
    """Chỉ số (từ 0) các cột mà lượt số bỏ qua: cột nguyên văn/định danh, và cột VỊ TRÍ của bảng đối chiếu («2.2»,
    «4.1–4.4» là số mục của bài — `quet_dien_sai_kieu.la_cot_vi_tri`, cùng bộ đo)."""
    q = _qdsk()
    return frozenset(cot_nguyen_van | {i for i, x in enumerate(tieu_de) if q is not None and q.la_cot_vi_tri(x)})


def la_doan_tieng_nuoc_ngoai(text: str) -> bool:
    """Đoạn ĐỦ DÀI (≥ 40 chữ cái) mà không phải tiếng Việt — tóm tắt tiếng Anh, lời trích nguyên văn — giữ quy ước của
    ngôn ngữ đó (dấu chấm thập phân, «vs»). Đoạn ngắn (ô số liệu «HR 0.85») vẫn theo quy ước của tài liệu."""
    return sum(c.isalpha() for c in text) >= 40 and not la_tieng_viet(text)


_QDSK_MOD: Any = None


def _qdsk() -> Any:
    """Bộ nhận diện số dùng chung với BỘ ĐO (`quet_dien_sai_kieu`, cùng thư mục tools/). Vắng ⇒ None: cửa ra vẫn chạy
    các luật khác, còn bộ đo sẽ báo lỗi số (không bao giờ im lặng như đạt)."""
    global _QDSK_MOD
    if _QDSK_MOD is None:
        try:
            import quet_dien_sai_kieu as m  # noqa: PLC0415
        except ImportError:
            import importlib.util  # noqa: PLC0415
            import sys  # noqa: PLC0415
            from pathlib import Path  # noqa: PLC0415

            duong = Path(__file__).with_name("quet_dien_sai_kieu.py")
            if not duong.is_file():
                _QDSK_MOD = False
                return None
            sp = importlib.util.spec_from_file_location("quet_dien_sai_kieu", duong)
            m = importlib.util.module_from_spec(sp)
            sys.modules["quet_dien_sai_kieu"] = m
            sp.loader.exec_module(m)
        _QDSK_MOD = m
    return _QDSK_MOD or None


def sua_so_theo_bo_do(dong: str, de_muc: bool = False, bo_o: frozenset = frozenset()) -> str:
    """Sửa trên MỘT dòng các số mà bộ đo sẽ báo — dấu chấm thập phân (K22 Q4), số từ 5 chữ số chưa nhóm nghìn (K11) —
    bằng CHÍNH bộ nhận diện của bộ đo (`quet_dien_sai_kieu.vi_tri_so_can_sua`). Dòng bảng «| … |»: ô có chỉ số trong
    `bo_o` (cột nguyên văn/định danh, đếm từ 0) không bị dò, không bị đổi. Luỹ đẳng.

    Vì sao (06/12/2026): cửa ra cũ chỉ có bốn mẫu số hẹp riêng, bộ đo dùng bộ nhận diện khác ⇒ Word dựng lại của C1a vẫn
    còn «±3.1», «1.09–1.20», «DE = 1.39», «n=137881». Hai bên dùng chung một bộ nhận diện thì văn bản đã qua cửa ra
    không còn lỗi số mà bộ đo bắt; một chỗ bộ nhận diện báo giả thì sửa ở bộ nhận diện, cả hai bên cùng đúng."""
    q = _qdsk()
    if q is None or not dong:
        return dong
    do = dong
    if bo_o and dong.lstrip().startswith("|"):
        o = dong.split("|")
        do = "|".join(" " * len(x) if (i - 1) in bo_o else x for i, x in enumerate(o))
    bv = _vung_bao_ve(dong)
    for a, b, moi in reversed(q.vi_tri_so_can_sua(do, de_muc)):
        if not any(x <= a < y for x, y in bv):
            dong = dong[:a] + moi + dong[b:]
    return dong


def _vung_bao_ve(s: str) -> list[tuple[int, int]]:
    """Vùng cửa ra KHÔNG đổi số: mã `…`, URL/DOI, PMID, email, tên tệp, lời trích nguyên văn “…”."""
    mau = re.compile(_VUNG_BAO_VE_RE.pattern + "|" + _NGOAC_CONG_RE.pattern)
    return [(m.start(), m.end()) for m in mau.finditer(s)]


def chuan_hoa_chu_vn(text: str, *, giu_hoa: bool = False) -> str:
    """Áp chuẩn chữ tiếng Việt (K11 biến đổi được) cho văn bản thuần, từng dòng. Bỏ qua danh mục tài liệu tham khảo
    (từ đề mục «TÀI LIỆU THAM KHẢO» tới đề mục cấp 1 kế tiếp), khối mã ```…```, tiêu đề (#…) chỉ đổi ngoặc, phụ lục giữ
    chữ hoa. Văn bản không phải tiếng Việt ⇒ trả nguyên. Luỹ đẳng."""
    if not la_tieng_viet(text):
        return text
    ra: list[str] = []
    trong_ma = trong_tltk = phu_luc = False
    cot_nv: set[int] = set()
    cot_so: frozenset = frozenset()
    dong = text.split("\n")
    for so, d in enumerate(dong):
        if d.strip().startswith("```"):
            trong_ma = not trong_ma
            ra.append(d)
            continue
        m = re.match(r"^(#{1,4})\s+(.*\S)\s*$", d)
        if m:
            ten = m.group(2).upper()
            trong_tltk = _la_muc_giu_nguyen(m.group(2).strip())
            if len(m.group(1)) == 1:
                phu_luc = ten.startswith("PHỤ LỤC")
        if trong_ma or trong_tltk:
            ra.append(d)
            continue
        if d.startswith("|"):
            o = d.strip().strip("|").split("|")
            if so + 1 < len(dong) and re.match(r"^\|[-\s|:]+\|$", dong[so + 1].strip()):
                cot_nv = {i for i, x in enumerate(o) if la_cot_nguyen_van(x)}
                cot_so = _cot_khong_doi_so(o, cot_nv)
            if re.match(r"^\|[-\s|:]+\|$", d.strip()):
                ra.append(d)
                continue
            o = d.split("|")
            o = [x if (i - 1) in cot_nv else _chuan_hoa_doan(x, giu_hoa or phu_luc or bool(m)) for i, x in enumerate(o)]
            ra.append(sua_so_theo_bo_do("|".join(o), False, cot_so))
            continue
        cot_nv, cot_so = set(), frozenset()
        ra.append(sua_so_theo_bo_do(_chuan_hoa_doan(d, giu_hoa or phu_luc or bool(m)), bool(m)))
    return "\n".join(ra)


def luu_md(duong: Any, van: str, *, giu_hoa: bool = False) -> Any:
    """CỬA RA MARKDOWN (06/12/2026): ghi một tệp .md NGƯỜI ĐỌC (lớp nộp, mẫu chính thức, danh mục hồ sơ) sau khi áp
    chuẩn chữ tiếng Việt K11 — cùng lõi với cửa ra Word/trình chiếu. Đo 06/12: gói câu hỏi bảo vệ C1a 793 → 108 vi
    phạm, BTM 248 → 11 (phần còn lại là nội dung K8 — sửa ở bộ sinh). UTF-8, xuống dòng «\\n» (ghi trên Windows không
    thành CRLF).

    Ranh giới cố ý: artifact cổng G<n>_A<m>.md và nhật ký là bản MÁY ĐỌC (cổng chất lượng và test đọc đúng ký hiệu đó)
    ⇒ không đi qua đây; người đọc nhận chúng qua Word (đã có cửa ra). Trả đường dẫn đã ghi."""
    from pathlib import Path  # noqa: PLC0415

    p = Path(duong)
    p.write_text(chuan_hoa_chu_vn(van, giu_hoa=giu_hoa), encoding="utf-8", newline="\n")
    return p


def _chuan_hoa_doan(d: str, giu_hoa: bool) -> str:
    if la_doan_tieng_nuoc_ngoai(d):
        return d
    doi = vi_tri_ngoac_va_hoa(d, giu_hoa=giu_hoa)
    d2 = "".join(doi.get(i, c) for i, c in enumerate(d))
    return doi_cuc_bo_an_toan(d2)


def _la_run_ma(r: Any) -> bool:
    ten = (r.font.name or "") if getattr(r, "font", None) is not None else ""
    return ten in (FONT_MA_NGUON, "Courier New", "Consolas", "Menlo", "Monaco")


def _sua_so_doan(p: Any, de_muc: bool = False, khung: tuple = ("", "")) -> None:
    """Lượt SỐ của cửa ra Word (06/12/2026): sửa trên đoạn `p` các số bộ đo sẽ báo (`sua_so_theo_bo_do`), chạy SAU lượt
    chữ — tức trên đúng văn bản bộ đo sẽ đo. `khung` = (phần trước, phần sau) dựng lại DÒNG BẢNG như bộ đo trích Word
    («| ô 1 | ô 2 |») để quy tắc ô (ô đầu là số mục, nhãn phiên bản) trùng bộ đo. Run mã/trường Word và số vắt qua hai
    run giữ nguyên."""
    q = _qdsk()
    runs = [r for r in p.runs]
    if q is None or not runs:
        return
    full = "".join(r.text for r in runs)
    truoc, sau = khung
    sua: list[tuple[int, int, str]] = []
    vt = 0
    for doan in full.split("\n"):
        bv = _vung_bao_ve(doan)
        for a, b, moi in q.vi_tri_so_can_sua(truoc + doan + sau, de_muc):
            a, b = a - len(truoc), b - len(truoc)
            if 0 <= a and b <= len(doan) and not any(x <= a < y for x, y in bv):
                sua.append((vt + a, vt + b, moi))
        vt += len(doan) + 1
    if not sua:
        return
    vt = 0
    for r in runs:
        dau, cuoi, t = vt, vt + len(r.text), r.text
        vt = cuoi
        if _run_chua_ma_truong(r) or _la_run_ma(r):
            continue
        for a, b, moi in sorted((x for x in sua if dau <= x[0] and x[1] <= cuoi), reverse=True):
            t = t[:a - dau] + moi + t[b - dau:]
        if t != r.text:
            r.text = t


def _ap_chu_vn_doan(p: Any, giu_hoa: bool, de_muc: bool = False, sua_so: bool = True) -> None:
    """Áp chuẩn chữ lên MỘT đoạn Word mà không phá định dạng run: lượt giữ độ dài (ngoặc, chữ hoa) theo vị trí trên cả
    đoạn rồi trả về từng run; lượt đổi độ dài (ngày, số, đơn vị, «vs») trong từng run; rồi lượt SỐ dùng chung bộ đo
    (`sua_so=False` ⇒ bộ gọi tự chạy lượt số, vd ô bảng cần khung dòng). Run mã/trường Word bỏ qua."""
    _ap_chu_vn_doan_chu(p, giu_hoa)
    if sua_so:
        _sua_so_doan(p, de_muc)


def _ap_chu_vn_doan_chu(p: Any, giu_hoa: bool) -> None:
    runs = [r for r in p.runs]
    if not runs or la_doan_tieng_nuoc_ngoai(p.text):
        return
    # Run mã/trường Word giữ nguyên; vùng của chúng thay bằng khoảng trắng CÙNG ĐỘ DÀI — đúng như bộ đo bỏ `mã`
    # (`quet_dien_sai_kieu._sach`) — để lượt giữ độ dài (ngoặc kép, chữ IN HOA nhấn mạnh) vẫn chạy trên CẢ đoạn.
    # 06/12/2026: trước đây đoạn có run mã chỉ được lượt cục bộ ⇒ cửa ra Word in `mã` bằng phông mã thì «KHÔNG» và
    # ngoặc thẳng của cùng đoạn sót lại (đo trên Word artifact hai đề tài thật).
    bo = [_run_chua_ma_truong(r) or _la_run_ma(r) for r in runs]
    full = "".join(" " * len(r.text) if b else r.text for r, b in zip(runs, bo))
    doi = vi_tri_ngoac_va_hoa(full, giu_hoa=giu_hoa)
    vt = 0
    for r, b in zip(runs, bo):
        t = r.text
        if b:
            vt += len(t)
            continue
        if doi:
            t = "".join(doi.get(vt + k, c) for k, c in enumerate(t))
        vt += len(r.text)
        t = doi_cuc_bo_an_toan(t)
        if t != r.text:
            r.text = t


def ap_chuan_chu_vn_pptx(prs: Any) -> Any:
    """CỬA RA TRÌNH CHIẾU (.pptx, 06/12/2026): áp chuẩn chữ tiếng Việt K11 lên mọi khung chữ, ô bảng, nhóm hình và ghi
    chú người trình bày — gọi NGAY TRƯỚC `prs.save(...)`. Đoạn viết hoa toàn bộ (tiêu đề slide) tự giữ chữ hoa vì lõi
    chỉ hạ chữ IN HOA nằm giữa chữ thường của câu. Bản trình chiếu không phải tiếng Việt ⇒ giữ nguyên."""

    def _khung(hinh: Any) -> Iterable[Any]:
        for sh in hinh:
            if hasattr(sh, "shapes"):  # nhóm hình
                yield from _khung(sh.shapes)
            if getattr(sh, "has_text_frame", False) and sh.has_text_frame:
                yield sh.text_frame
            if getattr(sh, "has_table", False) and sh.has_table:
                for hang in sh.table.rows:
                    for o in hang.cells:
                        yield o.text_frame

    def _moi_khung() -> Iterable[Any]:
        for sl in prs.slides:
            yield from _khung(sl.shapes)
            if sl.has_notes_slide:
                yield sl.notes_slide.notes_text_frame

    if not la_tieng_viet("\n".join(p.text for k in _moi_khung() for p in k.paragraphs)):
        return prs
    for k in _moi_khung():
        for p in k.paragraphs:
            _ap_chu_vn_doan(p, giu_hoa=False)
    return prs


def ap_chuan_chu_vn_tai_lieu(doc: Any, giu_hoa: bool = False) -> Any:
    """Áp chuẩn chữ tiếng Việt cho TOÀN tài liệu Word (thân bài theo thứ tự + mọi bảng). Gọi bởi hai cửa ra
    `ap_dinh_dang_tai_lieu` / `lam_sach_tai_lieu` ⇒ mọi bộ sinh Word đã nối cửa ra tự được áp, không phải sửa từng bộ.

    `giu_hoa=True` cho MẪU CHÍNH THỨC của cơ quan (hồ sơ Hội đồng Đạo đức, đề tài cơ sở BVQY175): chữ in hoa là một
    phần lời văn của mẫu nên giữ nguyên; vẫn chuẩn hoá ngoặc, ngày, số, đơn vị, «vs»."""
    # ô nhắc «[CẦN …]» của hệ không tính vào ngôn ngữ của tài liệu: một câu nhắc tiếng Việt đứng đầu bản thảo tiếng Anh
    # từng làm cả bài bị đổi «0.85» thành «0,85» (25/12/2026)
    chu = "\n".join(p.text for p in doc.paragraphs if not p.text.lstrip().startswith("[CẦN"))
    for bang in doc.tables:
        for hang in bang.rows:
            chu += "\n" + " ".join(o.text for o in hang.cells)
    if not la_tieng_viet(chu):
        return doc
    from docx.oxml.ns import qn  # noqa: PLC0415

    trong_tltk = phu_luc = False
    than = doc.element.body
    doan_theo_el = {p._p: p for p in doc.paragraphs}
    bang_theo_el = {b._tbl: b for b in doc.tables}
    for el in than.iterchildren():
        if el.tag == qn("w:p") and el in doan_theo_el:
            p = doan_theo_el[el]
            ten_st = (p.style.name if p.style is not None else "") or ""
            cap = 1 if ten_st.startswith(("Title", "Heading 1")) else (2 if ten_st.startswith("Heading") else 0)
            chu_p = p.text.strip().upper()
            la_de_muc = bool(cap) or (bool(chu_p) and chu_p == p.text.strip() and len(chu_p) < 120
                                      and any(c.isalpha() for c in chu_p))
            la_tltk = _la_muc_giu_nguyen(p.text.strip())
            if la_de_muc or la_tltk:
                trong_tltk = la_tltk
                if cap <= 1 and chu_p:
                    phu_luc = chu_p.startswith("PHỤ LỤC") or (phu_luc and not cap)
            if trong_tltk:
                continue
            _ap_chu_vn_doan(p, giu_hoa=giu_hoa or la_de_muc or phu_luc, de_muc=la_de_muc)
        elif el.tag == qn("w:tbl") and el in bang_theo_el:
            if trong_tltk:
                continue
            bang = bang_theo_el[el]
            cot_nv: set[int] = set()
            cot_so: frozenset = frozenset()
            for i, hang in enumerate(bang.rows):
                o_hang = hang.cells
                if i == 0:
                    cot_nv = {j for j, o in enumerate(o_hang) if la_cot_nguyen_van(o.text)}
                    cot_so = _cot_khong_doi_so([o.text for o in o_hang], cot_nv)
                for j, o in enumerate(o_hang):
                    if j in cot_nv and i > 0:
                        continue
                    for p in o.paragraphs:
                        _ap_chu_vn_doan(p, giu_hoa=giu_hoa or phu_luc, sua_so=False)
                # lượt số theo DÒNG BẢNG như bộ đo trích («| ô 1 | ô 2 |», cột nguyên văn/định danh/vị trí để trắng)
                o_doan = [[q.text.replace("|", "/") for q in o.paragraphs] or [""] for o in o_hang]
                for j, o in enumerate(o_hang):
                    if j in cot_so and i > 0:
                        continue
                    for k, p in enumerate(o.paragraphs):
                        cot = [((" " * len(x[k])) if (jj in cot_so and i > 0) else x[k]) if k < len(x) else ""
                               for jj, x in enumerate(o_doan)]
                        _sua_so_doan(p, False, ("| " + "".join(c + " | " for c in cot[:j]),
                                                "".join(" | " + c for c in cot[j + 1:]) + " |"))
    return doc


def ap_dinh_dang_tai_lieu(doc: Any, co_chu: int = CO_CHU_CHUAN,
                          font: str = FONT_CHUAN, lam_sach: bool = True) -> Any:
    """Áp font/cỡ chữ chuẩn + làm sạch ký tự cho TOÀN tài liệu .docx (gọi TRƯỚC save).

    MỘT điểm gọi làm CẢ HAI việc (font + làm sạch text mọi run/ô bảng) để 11 bộ
    sinh chỉ cần chèn đúng một dòng trước doc.save() — sửa ở nhiều chỗ là để
    sót chỗ (cùng bài học BH41: cơ chế phải nằm ở một nơi mọi cổng đi qua).

    Đặt ở ba nơi vì python-docx không kế thừa đủ: (a) style Normal; (b) mọi
    run đã tạo — run tự khai font sẽ thắng style; (c) thuộc tính East Asian
    trong XML — thiếu nó Word có thể fallback sang font khác khi gặp tiếng
    Việt có dấu, đúng kiểu «chữ trong file mỗi chỗ một kiểu».
    Heading giữ cấp bậc nhưng cùng họ chữ, đúng lối trình bày luận văn.
    """
    from docx.oxml.ns import qn
    from docx.shared import Pt

    def _dat(doi_tuong, cỡ):
        doi_tuong.font.name = font
        doi_tuong.font.size = Pt(cỡ)
        rPr = getattr(doi_tuong, "_element", None)
        if rPr is not None:
            rpr = rPr.get_or_add_rPr() if hasattr(rPr, "get_or_add_rPr") else None
            if rpr is not None:
                rpr.rFonts.set(qn("w:eastAsia"), font)
                rpr.rFonts.set(qn("w:ascii"), font)
                rpr.rFonts.set(qn("w:hAnsi"), font)

    try:
        _dat(doc.styles["Normal"], co_chu)
    except KeyError:
        pass
    for ten, cong in (("Title", 4), ("Heading 1", 3), ("Heading 2", 2),
                      ("Heading 3", 1), ("Heading 4", 0)):
        try:
            _dat(doc.styles[ten], co_chu + cong)
        except KeyError:
            continue
    for p in doc.paragraphs:
        for r in p.runs:
            if lam_sach:
                _lam_sach_run(r, giu_o_kiem=True)  # giữ run mang mã trường (vá 06/09/2026) và ô kiểm biểu mẫu
            _dat(r, co_chu)
    for bang in doc.tables:
        for hang in bang.rows:
            for o in hang.cells:
                for p in o.paragraphs:
                    for r in p.runs:
                        if lam_sach:
                            _lam_sach_run(r, giu_o_kiem=True)
                        _dat(r, CO_CHU_BANG)
    if lam_sach:
        ap_chuan_chu_vn_tai_lieu(doc)  # chuẩn chữ tiếng Việt K11 (06/12/2026) — sau làm sạch ký tự trang trí
    return doc


def dat_font_ma_nguon(p: Any, co_chu: int = 9) -> None:
    """Đặt font đơn cách cho MỘT đoạn mã/bảng — KHÔNG lan ra tài liệu.

    Vì sao có: lỗi gốc `p.style.font.name = "Courier New"` — `p.style` là style
    Normal DÙNG CHUNG, nên đổi cho một dòng là đổi CẢ tài liệu (đề cương G1 ra
    Courier New 9pt). Ở đây chỉ chạm RUN của chính đoạn đó.
    """
    from docx.shared import Pt
    for r in p.runs:
        r.font.name = FONT_MA_NGUON
        r.font.size = Pt(co_chu)


def _run_chua_ma_truong(r: Any) -> bool:
    """True nếu run mang mã trường Word (TOC, PAGE, REF…): fldChar/instrText.

    Vá 06/09/2026: setter `run.text = …` của python-docx DỰNG LẠI run — xoá mọi
    con không phải w:t — nên một lần "làm sạch" là mất trường Mục lục vừa chèn
    (trường số trang ở footer sống sót chỉ vì bộ làm sạch không quét footer).
    Run mang mã trường không bao giờ là ký tự trang trí: bỏ qua nguyên run.
    """
    try:
        from docx.oxml.ns import qn
    except ImportError:          # không có python-docx thì cũng không có run nào
        return False
    el = r._r
    return (el.find(qn("w:fldChar")) is not None
            or el.find(qn("w:instrText")) is not None)


def _lam_sach_run(r: Any, giu_o_kiem: bool = False) -> None:
    """Làm sạch một run — chỉ ghi lại khi văn bản THẬT SỰ đổi và run không mang
    mã trường (mỗi lần gán là một lần dựng lại run, không gán vô cớ).
    06/12/2026: run MÃ (phông mã — tên tệp, khoá, lệnh do cửa ra in từ `mã`) giữ nguyên văn, như lượt chuẩn chữ.
    07/12/2026: TRỪ mũi tên — luật chung «→» thành «đến» áp cho MỌI Word cổng, kể cả trong mã (`doi_mui_ten`)."""
    if r.text and _la_run_ma(r) and not _run_chua_ma_truong(r):
        t = doi_mui_ten(r.text)
        if t != r.text:
            r.text = t
    if not r.text or _run_chua_ma_truong(r) or _la_run_ma(r):
        return
    sach = lam_sach_van_ban(r.text, giu_o_kiem=giu_o_kiem)
    if sach != r.text:
        r.text = sach


_NS_W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
_NS_DCTERMS = "{http://purl.org/dc/terms/}"
_XSI_TYPE = "{http://www.w3.org/2001/XMLSchema-instance}type"


def _ten_dung_chuan(ten: str) -> str:
    """`sz-cs` → `szCs`, `first-line` → `firstLine` (tên thẻ OOXML không bao giờ có gạch nối)."""
    dau, _, duoi = ten.rpartition("}")
    return f"{dau}}}" + re.sub(r"-([a-z])", lambda m: m.group(1).upper(), duoi)


def ngat_trang_vao_doan(doc: Any) -> int:
    """Đưa ngắt trang vào thuộc tính «sang trang mới» của đoạn kế tiếp và bỏ các dòng trống đứng ngay trước nó.

    Ngắt trang nằm trong một đoạn riêng (hoặc sau một dãy dòng trống) tạo ra TRANG TRẮNG khi trang trước vừa đầy: đo
    trên Word thật 22/12/2026, Mẫu 6 có ba trang trắng, đề cương BTM có hai. Trả số chỗ đã đổi."""
    from docx.oxml.ns import qn  # noqa: PLC0415
    from docx.text.paragraph import Paragraph  # noqa: PLC0415

    giu = [qn(f"w:{t}") for t in ("sectPr", "drawing", "pict", "object", "br", "fldChar", "bookmarkStart")]
    so = 0
    for p in list(doc.element.body.findall(qn("w:p"))):
        cac = list(p.iter())
        vi_tri = next((i for i, e in enumerate(cac) if e.tag == qn("w:br") and e.get(qn("w:type")) == "page"), None)
        chu = [i for i, e in enumerate(cac) if e.tag == qn("w:t") and (e.text or "").strip()]
        if vi_tri is None or any(i < vi_tri for i in chu):  # chữ đứng trước ngắt trang: để nguyên
            continue
        dich = p if chu else p.getnext()
        if dich is None or dich.tag != qn("w:p") or any(e.tag == qn("w:sectPr") for e in cac):
            continue
        cac[vi_tri].getparent().remove(cac[vi_tri])
        if dich is not p:
            p.getparent().remove(p)
        Paragraph(dich, doc).paragraph_format.page_break_before = True
        while (t := dich.getprevious()) is not None and t.tag == qn("w:p") and not any(
                e.tag in giu or e.tag == qn("w:t") and (e.text or "").strip() for e in t.iter()):
            t.getparent().remove(t)
        so += 1
    return so


def va_goi_word(doc: Any) -> int:
    """Sửa hai lỗi của .docx do `textutil` (macOS) đổi từ .doc; trả số chỗ đã sửa (0 = tệp vốn đúng chuẩn).

    (1) `docProps/core.xml` ghi `dcterms:created/modified` THIẾU `xsi:type="dcterms:W3CDTF"` ⇒ Word 16 báo «Word found
    unreadable content» và không mở tệp (22/12/2026: Mẫu 4–7 của hai bộ nộp Hội đồng Đạo đức). (2) tên thẻ/thuộc tính có
    gạch nối (`w:sz-cs`, `w:first-line`) ⇒ Word bỏ qua, mất thụt đầu dòng của mẫu; giá trị âm phải ghi ở `w:hanging`.
    """
    so = 0
    for e in doc.core_properties._element:
        if isinstance(e.tag, str) and e.tag.startswith(_NS_DCTERMS) and _XSI_TYPE not in e.attrib:
            e.set(_XSI_TYPE, "dcterms:W3CDTF")
            so += 1
    for e in list(doc.element.iter()):
        if not isinstance(e.tag, str) or not e.tag.startswith(_NS_W):
            continue
        if "-" in e.tag.rpartition("}")[2]:
            e.tag = _ten_dung_chuan(e.tag)
            so += 1
        for a in [a for a in e.attrib if a.startswith(_NS_W) and "-" in a.rpartition("}")[2]]:
            gia_tri = e.attrib.pop(a)
            dung = _ten_dung_chuan(a)
            if dung == f"{_NS_W}firstLine" and gia_tri.startswith("-"):
                dung, gia_tri = f"{_NS_W}hanging", gia_tri[1:]
            if dung not in e.attrib:
                e.set(dung, gia_tri)
            so += 1
    return so


#: Thứ tự của chuẩn OOXML: thẻ đứng sau `w:compat` trong `w:settings`; cờ đứng trước cờ ngắt dòng tay trong `w:compat`.
_SAU_COMPAT = ("docVars", "rsids", "mathPr", "attachedSchema", "themeFontLang", "clrSchemeMapping",
               "doNotIncludeSubdocsInStats", "doNotAutoCompressPictures", "forceUpgrade", "captions",
               "readModeInkLockDown", "smartTagType", "schemaLibrary", "shapeDefaults", "doNotEmbedSmartTags",
               "decimalSymbol", "listSeparator", "docId")
_TRUOC_CO_NGAT_TAY = ("useSingleBorderforContiguousCells", "wpJustification", "noTabHangInd", "noLeading",
                      "spaceForUL", "noColumnBalance", "balanceSingleByteDoubleByteWidth", "noExtraLineSpacing",
                      "doNotLeaveBackslashAlone", "ulTrailSpace")


def khong_gian_dong_ngat_tay(doc: Any) -> bool:
    """Bật cờ của Word «không giãn dòng kết thúc bằng ngắt dòng tay»; trả True khi vừa bật. Thiếu cờ, đoạn căn đều có
    ngắt dòng tay bị kéo giãn hết bề ngang (29/12/2026: phiếu của Hội đồng in họ tên chủ nhiệm rời từng chữ)."""
    def ten(e: Any) -> str:
        return e.tag.rpartition("}")[2] if isinstance(e.tag, str) else ""

    cai_dat = doc.settings.element
    compat = cai_dat.find(f"{_NS_W}compat")
    if compat is None:
        compat = cai_dat.makeelement(f"{_NS_W}compat")
        vi_tri = next((i for i, e in enumerate(cai_dat) if ten(e) in _SAU_COMPAT), len(cai_dat))
        cai_dat.insert(vi_tri, compat)
    if compat.find(f"{_NS_W}doNotExpandShiftReturn") is not None:
        return False
    vi_tri = next((i for i, e in enumerate(compat) if ten(e) not in _TRUOC_CO_NGAT_TAY), len(compat))
    compat.insert(vi_tri, compat.makeelement(f"{_NS_W}doNotExpandShiftReturn"))
    return True


def loi_goi_word(duong: Any) -> list[str]:
    """Lỗi vỏ gói khiến Word không mở được hoặc bỏ định dạng — đọc thẳng tệp .docx đã ghi, không sửa gì."""
    import zipfile  # noqa: PLC0415
    from xml.etree.ElementTree import ParseError  # noqa: PLC0415

    # `defusedxml` thuộc THU_VIEN_CHUOI_CONG; `lxml` thì không — chuỗi cổng nạp mô-đun này nên không được kéo thêm.
    from defusedxml import DefusedXmlException  # noqa: PLC0415
    from defusedxml.ElementTree import fromstring  # noqa: PLC0415

    loi: list[str] = []
    try:
        with zipfile.ZipFile(str(duong)) as z:
            ten = set(z.namelist())
            if "docProps/core.xml" in ten:
                thieu = [e.tag.rpartition("}")[2] for e in fromstring(z.read("docProps/core.xml"))
                         if isinstance(e.tag, str) and e.tag.startswith(_NS_DCTERMS) and _XSI_TYPE not in e.attrib]
                if thieu:
                    loi.append(f"thuộc tính ngày {thieu} thiếu xsi:type — Word báo «unreadable content»")
            sai = {x.rpartition("}")[2] for e in fromstring(z.read("word/document.xml")).iter()
                   if isinstance(e.tag, str) for x in (e.tag, *e.attrib)
                   if x.startswith(_NS_W) and "-" in x.rpartition("}")[2]}
            if sai:
                loi.append(f"tên thẻ sai chuẩn {sorted(sai)} — Word bỏ qua định dạng")
    except (OSError, KeyError, zipfile.BadZipFile, ParseError, DefusedXmlException) as e:
        loi.append(f"không đọc được gói Word ({type(e).__name__})")
    return loi


def lam_sach_tai_lieu(doc: Any, giu_hoa: bool = False) -> Any:
    """CHỈ làm sạch ký tự trang trí trong mọi run/ô bảng — KHÔNG đụng font/cỡ.

    Dành cho bộ render đã tự quản font theo HỒ SƠ TẠP CHÍ (md2docx_vn: G7 bản
    thảo, G10 gói nộp) — áp font chuẩn 13pt lên đó sẽ đè hồ sơ 12pt/cách dòng
    2.0 của tạp chí, sai theo chiều ngược lại. Run mang mã trường (Mục lục, số
    trang) được giữ nguyên — xem _run_chua_ma_truong.

    `giu_hoa=True` = MẪU CHÍNH THỨC của cơ quan ⇒ giữ chữ in hoa của mẫu. Ô kiểm ☐/☑/☒ luôn được giữ (biểu mẫu).
    """
    for p in doc.paragraphs:
        for r in p.runs:
            _lam_sach_run(r, giu_o_kiem=True)
    for bang in doc.tables:
        for hang in bang.rows:
            for o in hang.cells:
                for p in o.paragraphs:
                    for r in p.runs:
                        _lam_sach_run(r, giu_o_kiem=True)
    ap_chuan_chu_vn_tai_lieu(doc, giu_hoa=giu_hoa)  # chuẩn chữ tiếng Việt K11 (06/12/2026) — sau làm sạch
    va_goi_word(doc)  # vỏ gói đúng chuẩn OOXML — tệp thiếu chuẩn thì Word không mở (22/12/2026)
    khong_gian_dong_ngat_tay(doc)
    return doc


def _chu_chi_co_o_ban_cu(cu: Any, moi: Any) -> list[str]:
    """Từ và số có trong tài liệu Word `cu` mà `moi` không có, sau khi cả hai qua chuẩn chữ (dấu «```» của khối mã in
    nguyên không tính). Khác rỗng ⇒ bản Word đã được sửa tay sau khi dựng từ .md, không được đè."""
    import unicodedata  # noqa: PLC0415
    from collections import Counter  # noqa: PLC0415

    def tu(doc: Any) -> Counter:
        o_bang = [o.text for b in doc.tables for h in b.rows for o in h.cells]
        van = "\n".join([p.text for p in doc.paragraphs] + o_bang)
        van = chuan_hoa_chu_vn(re.sub(r"(?m)^```\w*$", "", van))
        return Counter(re.findall(r"[^\W_]+", unicodedata.normalize("NFKC", van).casefold()))
    return sorted((tu(cu) - tu(moi)).elements())


def ap_de_tai(goc: Any, ap_dung: bool = False) -> list[tuple[str, int, int, str]]:
    """Áp cửa ra cho mọi tệp VIẾT TAY còn sai chuẩn của MỘT đề tài (`goc` = exports/<mã>): .md lớp nộp, nội bộ qua
    `luu_md`; bản Word cùng tên (gồm báo cáo vận hành) dựng lại từ .md bằng `md2docx_vn`. Bản cũ chép vào
    `_sao_luu/trinh_bay_<giờ>/` trước khi ghi. Không đụng artifact cổng, mẫu chính thức, bản lưu và bản cũ đã có bản
    thay thế: chúng có bộ sinh hoặc phiên bản khoá riêng. Bản Word có chữ mà .md không có (bác sĩ sửa thẳng trong
    Word) thì giữ nguyên và nêu tên.
    Trả [(tệp, số lỗi trước, số lỗi sau, ghi chú)]; chạy khô thì không ghi gì vào `goc`."""
    import datetime as dt  # noqa: PLC0415
    import shutil  # noqa: PLC0415
    import tempfile  # noqa: PLC0415
    from pathlib import Path  # noqa: PLC0415

    import kiem_trinh_bay_nghien_cuu as kiem  # noqa: PLC0415
    import md2docx_vn as md2docx  # noqa: PLC0415

    goc = Path(goc)
    luu = goc / "_sao_luu" / f"trinh_bay_{dt.datetime.now():%Y%m%d-%H%M%S}"
    ra: list[tuple[str, int, int, str]] = []
    with tempfile.TemporaryDirectory() as tam:
        for t in kiem.do_de_tai(goc.name, goc.parent)["tep"]:
            p, truoc = goc / t["tep"], len(t["loi"])
            if not truoc or t["lop"] not in ("nop", "noi_bo", "van_hanh"):
                continue
            nguon = p.with_suffix(".md")
            if not nguon.is_file():
                ra.append((t["tep"], truoc, truoc, "không có tệp .md nguồn"))
                continue
            moi = Path(tam) / t["tep"]
            moi.parent.mkdir(parents=True, exist_ok=True)
            if p.suffix == ".md":
                luu_md(moi, nguon.read_text(encoding="utf-8"))
            else:
                import docx  # noqa: PLC0415

                md2docx.convert_markdown_file(nguon, moi)
                chi_o_cu = _chu_chi_co_o_ban_cu(docx.Document(str(p)), docx.Document(str(moi)))
                if chi_o_cu:
                    ghi_chu = "bản Word có chữ mà .md không có, giữ nguyên: " + " ".join(chi_o_cu[:8])
                    ra.append((t["tep"], truoc, truoc, ghi_chu))
                    continue
            kq = kiem.do_tep(moi, t["tep"])
            sau = len(kq["loi"]) if kq else 0
            ra.append((t["tep"], truoc, sau, ""))
            if ap_dung and sau < truoc:
                (luu / t["tep"]).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(p, luu / t["tep"])
                shutil.copyfile(moi, p)
    return ra


def main(argv: Any = None) -> int:
    """CLI cho tệp VIẾT TAY (không có bộ sinh — README gói nộp, SOP, phiếu soạn tay): `--md` từng tệp, `--study` cả đề
    tài; chạy khô mặc định, `--ap-dung` mới ghi. Mã thoát: 0 không cần đổi / đã ghi · 1 chạy khô có chỗ cần đổi ·
    2 lỗi."""
    import argparse  # noqa: PLC0415
    import sys  # noqa: PLC0415
    from pathlib import Path  # noqa: PLC0415

    for luong in (sys.stdout, sys.stderr):  # Windows: ép UTF-8 (luật §0.9)
        try:
            luong.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    ap = argparse.ArgumentParser(description="Cửa ra Markdown: áp chuẩn chữ tiếng Việt K11 cho tệp .md người đọc.")
    nguon = ap.add_mutually_exclusive_group(required=True)
    nguon.add_argument("--md", type=Path, nargs="+", help="tệp .md cần chuẩn hoá")
    nguon.add_argument("--study", help="mã đề tài: mọi tệp viết tay còn sai chuẩn, gồm bản Word dựng lại từ .md")
    ap.add_argument("--exports-root", type=Path, default=Path(__file__).resolve().parents[1] / "exports",
                    help="thư mục exports/ (cùng --study)")
    ap.add_argument("--giu-hoa", action="store_true", help="mẫu chính thức: giữ chữ in hoa của mẫu")
    ap.add_argument("--ap-dung", action="store_true", help="ghi tệp (mặc định CHẠY KHÔ)")
    a = ap.parse_args(argv)
    if a.study:
        if not (a.exports_root / a.study).is_dir():
            print(f"❌ không có {(a.exports_root / a.study).as_posix()}", file=sys.stderr)
            return 2
        kq = ap_de_tai(a.exports_root / a.study, a.ap_dung)
        for ten, truoc, sau, ghi_chu in kq:
            print(f"{'✓' if not sau else '•'} {ten}: {truoc} lỗi → {sau}" + (f" ({ghi_chu})" if ghi_chu else ""))
        print(f"{len(kq)} tệp viết tay, {sum(x[1] for x in kq)} lỗi → {sum(x[2] for x in kq)}; "
              + ("đã ghi, bản cũ ở _sao_luu/" if a.ap_dung else "chạy khô, chưa ghi gì")
              + ". Lỗi còn lại là câu chữ, sửa trong tệp .md.")
        return 0 if a.ap_dung or not kq else 1
    ma = 0
    for p in a.md:
        if not p.is_file() or p.suffix.lower() != ".md":
            print(f"❌ không phải tệp .md: {p.as_posix()}", file=sys.stderr)
            return 2
        cu = p.read_text(encoding="utf-8")
        moi = chuan_hoa_chu_vn(cu, giu_hoa=a.giu_hoa)
        doi = [(i, x, y) for i, (x, y) in enumerate(zip(cu.split("\n"), moi.split("\n")), 1) if x != y]
        if not doi:
            print(f"✓ {p.as_posix()}: đã đúng chuẩn chữ")
            continue
        if a.ap_dung:
            luu_md(p, cu, giu_hoa=a.giu_hoa)
            print(f"✓ {p.as_posix()}: đã ghi {len(doi)} dòng chuẩn hoá")
        else:
            ma = 1
            print(f"• {p.as_posix()}: {len(doi)} dòng sẽ đổi (chạy khô — thêm --ap-dung để ghi)")
            for i, x, y in doi[:3]:
                print(f"    dòng {i}: {x.strip()[:90]}\n         → {y.strip()[:90]}")
    if CANH_BAO_BAO_TOAN:
        print(f"⚠ {len(CANH_BAO_BAO_TOAN)} đoạn giữ nguyên vì phép đổi lệch bảo toàn chữ", file=sys.stderr)
    return ma


if __name__ == "__main__":
    raise SystemExit(main())
