#!/usr/bin/env python3
"""Chốt CHUNG «điền sai kiểu» cho mọi văn bản đầu ra của đề tài (23/11/2026, bác sĩ duyệt đề xuất).

VÌ SAO: ba lỗi tồn tại lâu nhất chỉ được agent phát hiện khi ĐỌC, không chốt máy nào bắt:
  · mọi bản thảo giả lập kết thúc §1 Giới thiệu bằng «… [1][2][3]. 2.» (số thứ tự đứng lẻ thành câu);
  · ô «ai thực hiện can thiệp» bị điền «6» (ô hỏi người/vai trò nhận mã số);
  · số chưa làm tròn «2382054.5454545454» (dấu chấm thập phân, quá nhiều chữ số) — bộ kiểm PII còn nhận nhầm là số định
    danh.
Các chốt hiện có đo nội dung theo chuẩn (K17/K18) hoặc trình bày số đo (K11: «0.1», số dính đơn vị) — không đo KIỂU của
giá trị được điền. Chốt này quét kiểu, dùng chung cho đề cương, SAP, bản thảo G7, báo cáo tổng hợp, hồ sơ Hội đồng Đạo
đức/đề tài cơ sở, phiếu thu thập.

LUẬT (mỗi dòng báo tối đa một lỗi mỗi luật):
  Q1 số đứng lẻ thành câu — dòng chỉ có một số thứ tự («2.»), hoặc câu cuối dòng chỉ là một số sau dấu kết câu/trích dẫn
     («… [3]. 2.»).
  Q2 ô hỏi chữ (người, vai trò, chức danh, mô tả…) chứa mã số đơn lẻ — `hoi_chu` (gồm `hoi_nguoi_vai_tro` của agent
     G7) + `la_ma_so_don_le`, một bản duy nhất ở đây; bộ giả lập trọn vòng nhập từ mô-đun này.
  Q3 số thập phân từ 5 chữ số lẻ trở lên — chưa làm tròn (văn xuôi lẫn ô bảng).
  Q4 dấu chấm thập phân trong câu tiếng Việt («1.46», «0.70», «-0.0187») — trừ nhóm nghìn («10.000»; nhưng ngay sau ký
     hiệu ước lượng «OR = 2.783» là thập phân), số hiệu tham chiếu («mục 4.1», «§3.4–3.5», «khuyến cáo 11.8», «RECORD
     12.2»), đánh số đầu dòng và đầu ô bảng, phiên bản («R ≥ 4.3», «`survey` ≥ 4.5», «Phiên bản: 1.0»), mã (ICD «E11.9»,
     trong `…`), PMID/DOI/URL, ô công thức («= if(…)», «[ten_bien]»), dòng tiếng Anh (≥ 4 từ tiếng Anh, không dấu tiếng
     Việt — dòng chỉ có số và ký hiệu vẫn theo quy ước tiếng Việt).
Bộ sinh in số bằng `viet_so` (một giá trị) và `viet_hoa_so` (khối số máy chép từ dữ liệu, vd số G6 của bản thảo G7
sau tự kiểm nguyên văn) — cùng phạm vi ngoại lệ với Q3/Q4.
  Q5 câu khuôn còn ký hiệu nội bộ — chỗ giữ chưa thay («{ten_bien}», «@@…@@», «⟦…⟧»), giá trị rỗng của máy («None»,
     «nan», «null»), «TODO/FIXME».
Bỏ qua: danh mục tài liệu tham khảo (giữ nguyên văn nguồn), khối mã ```…```, dòng chuỗi tìm kiếm ([tiab]/[Mesh]…).

Lệnh:  python3 tools/quet_dien_sai_kieu.py --study <mã> [--exports-root …] [--json]
       python3 tools/quet_dien_sai_kieu.py --tep <tệp.md|.docx> …
Mã thoát: 0 sạch · 1 có lỗi · 2 không có văn bản để quét.
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
import unicodedata
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Set, Tuple

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

TOOLS = Path(__file__).resolve().parent
BASE = TOOLS.parent

#: Văn bản đầu ra được quét (tên tệp trong thư mục đề tài) — bản .bak và tệp máy (_dau_may_sinh) không quét
MAU_TEP = ("DE_CUONG_NOP_HOI_DONG_*", "DE_CUONG_THONG_NHAT_*", "G4_A5_SAP_FINAL_*", "G7_A8_MANUSCRIPT_*",
           "G2_A3_ETHICS_PACKAGE_*", "PHIEU_THU_THAP_SO_LIEU_*", "BAO_CAO_TONG_HOP_*")
#: hồ sơ Hội đồng Đạo đức (`ho_so_hdd_bvqy175.py` → ho_so_hdd/) và đề tài cơ sở (`ho_so_dtcs_bvqy175.py` → ho_so_dtcs/)
MAU_TEP_HO_SO = {"ho_so_hdd": ("MAU[2-8]_*", "MIEN_ICF_*", "PHIEU_THU_THAP_SO_LIEU_*", "DANH_MUC_HO_SO_*"),
                 "ho_so_dtcs": ("XDNV01_*", "DKCT0*", "DANH_MUC_HO_SO_*")}


# ══════════════════════════════════════════════════════════ Q2 — một bản duy nhất (agent G7, 23/11/2026)
def hoi_nguoi_vai_tro(nhan_khong_dau: str) -> bool:
    """Ô hỏi NGƯỜI hoặc VAI TRÒ (ai thực hiện, người phụ trách, chức danh, thành viên…) — không phải ô hỏi số lượng
    («số người», «bao nhiêu người»). Nhãn đã bỏ dấu (`bo_dau`)."""
    k = str(nhan_khong_dau or "")
    if re.search(r"\bso\b|bao nhieu|\bty le\b", k):
        return False
    return bool(re.search(r"\bai (thuc hien|phu trach|chiu trach nhiem|danh gia|phong van|nhap|kiem tra|giu)|"
                          r"\bnguoi (thuc hien|phu trach|chiu trach nhiem|danh gia|phong van|kiem tra|giu)|"
                          r"vai tro|chuc danh|chuc vu|thanh vien|ho ten", k))


def hoi_chu(nhan_khong_dau: str) -> bool:
    """Ô hỏi CHỮ — người/vai trò (`hoi_nguoi_vai_tro`) hoặc MÔ TẢ (mô tả, liệt kê, lý do, giải thích, trình bày, nêu rõ,
    diễn giải). Ô hỏi số lượng/thời gian («số…», «bao nhiêu», «tỷ lệ», «thời gian») không tính. Nhãn đã bỏ dấu."""
    k = str(nhan_khong_dau or "")
    if hoi_nguoi_vai_tro(k):
        return True
    if re.search(r"\bso\b|bao nhieu|\bty le\b|thoi gian|\bngay\b|\bthang\b|\bnam\b|\bphien ban\b", k):
        return False
    return bool(re.search(r"\bmo ta\b|\bliet ke\b|\bly do\b|\bgiai thich\b|\btrinh bay\b|\bneu ro\b|\bdien giai\b", k))


def la_ma_so_don_le(gia_tri: Any) -> bool:
    """Giá trị chỉ là một con số (vd «6», «2,5») — không phải câu trả lời cho ô hỏi người/vai trò."""
    return bool(re.fullmatch(r"\s*\d+(?:[.,]\d+)?\s*", str(gia_tri or "")))


def bo_dau(s: Any) -> str:
    t = unicodedata.normalize("NFD", unicodedata.normalize("NFC", str(s or "")).replace("đ", "d").replace("Đ", "D"))
    return re.sub(r"\s+", " ", "".join(c for c in t if unicodedata.category(c) != "Mn")).strip().lower()


# ══════════════════════════════════════════════════════════ quy ước số dùng chung cho BỘ SINH
#: số chữ số lẻ tối đa của số trong văn bản (Q3 báo từ 5 chữ số lẻ trở lên)
LE_TOI_DA = 4
#: K11 — số nguyên từ 5 chữ số chưa nhóm nghìn («79845» ⇒ «79.845»); NGUỒN DUY NHẤT cho luật K11 của
#: kiem_de_cuong_nop_hoi_dong và bộ đổi `viet_hoa_so` (23/11/2026)
#: 23/11/2026: cả TỬ SỐ/MẪU SỐ của phân số «1001/39887», «934/38903» (số ở hai phía dấu «/» đều là số) — «/» cạnh chữ
#: (đường dẫn, «mg/dL») hoặc phía kia không phải số thì không phải phân số
#: dấu phẩy chỉ loại khi là dấu thập phân («1,23456», «12345,6»), không loại dấu phẩy ngắt câu («tổng 12345, trong đó»)
# 22/12/2026: số bắt đầu bằng 0 là mã hay số điện thoại, không phải số đếm — ô chỉ có số di động từng bị nhóm nghìn và
# mất số 0 đầu trên biểu mẫu nộp Hội đồng.
SO_LON_RE = re.compile(r"(?<![\w.-])(?<!\d,)(?:(?<=\d/)|(?<!/))(?!0)\d{5,}(?![\w.-])(?!,\d)(?:(?=/\d)|(?!/))")
#: số định danh, không phải số đếm («seed 20261115», «hạt giống 20261115», «mã 40062», «số 3869») — không nhóm nghìn
#: (chấp nhận dấu nhấn mạnh Markdown giữa nhãn và số: «Random seed:** 20261028»)
# 06/12/2026: thêm số liên lạc và số định danh cá nhân của CHÍNH người khai trên biểu mẫu (điện thoại, CCCD/CMND —
# trường bắt buộc của mẫu đăng ký đề tài, phiếu đồng ý phải ghi số liên hệ cho người tham gia) và mẫu «dạng 20270119»
# — đều là định danh, không phải số đếm (đo trên hồ sơ BVQY175 thật: 100% báo «nhóm nghìn» ở các trường này là báo
# giả).
NGU_CANH_MA_RE = re.compile(r"(?:seed|hạt giống|mã|ID|ISSN|NCT|số hiệu|số|dạng|điện thoại|mobile|đt|sđt|fax|cccd|cmnd|"
                            r"cmtqđ|\+84|định danh(?: cá nhân)?(?:/\w+)?)\s*[*_]*\s*[:=]?\s*[*_]*\s*$", re.I)
#: nhãn thông điệp K11 của luật số lớn (bộ giả lập lọc theo nhãn này)
NHAN_SO_LON = "số từ 5 chữ số chưa nhóm nghìn — viết 10.000"


#: 06/12/2026: DÃY bản ghi PubMed không lặp nhãn («…connector PubMed (E-utilities), 35/35 bản ghi…): 16307633,
#: 16162387») — số đứng sau dấu «:» của một mệnh đề có PMID/PubMed, trong một dãy số định danh ngăn bằng dấu phẩy
_DS_PMID_TRUOC_RE = re.compile(r"(?:PMIDs?|PubMed)\b[^.;|\n]{0,160}:\s*(?:\d{5,9}\s*,\s*)*$", re.I)


def la_so_dinh_danh(truoc: str) -> bool:
    """Chuỗi ngay trước một số lớn cho thấy đó là mã/hạt giống/số hiệu (≤ 25 ký tự) hoặc phần tử của dãy PMID không
    lặp nhãn ⇒ không nhóm nghìn. NGUỒN DUY NHẤT cho bộ đo K11 (`kiem_de_cuong_nop_hoi_dong`) và cửa ra
    (`vi_tri_so_can_sua`)."""
    return bool(NGU_CANH_MA_RE.search(truoc[-25:]) or _DS_PMID_TRUOC_RE.search(truoc[-220:]))


def viet_so(x: Any, le: Optional[int] = None) -> str:
    """Số theo quy ước văn bản tiếng Việt — bộ sinh văn bản dùng hàm này để không sinh ra lỗi Q3/Q4:
    dấu phẩy thập phân; từ 10.000 trở lên nhóm nghìn bằng dấu chấm (K11); `le` = số chữ số lẻ cố định (quy ước bảng:
    tỷ lệ % 1, tỷ số 2, p 3…), vắng ⇒ giữ đúng chữ số của giá trị (`repr`) nhưng không quá LE_TOI_DA. Không phải số
    (chuỗi, None) ⇒ trả nguyên văn; bool ⇒ nguyên văn (không đổi True thành 1)."""
    if isinstance(x, bool) or not isinstance(x, (int, float)):
        return str(x)
    if isinstance(x, float) and not math.isfinite(x):
        return str(x)
    if le is None:
        if isinstance(x, int):
            chuoi = str(x)
        else:
            chuoi = repr(round(x, LE_TOI_DA))
            if "e" in chuoi or "E" in chuoi:
                chuoi = f"{round(x, LE_TOI_DA):.{LE_TOI_DA}f}".rstrip("0").rstrip(".")
            if chuoi.endswith(".0"):
                chuoi = chuoi[:-2]
    else:
        chuoi = f"{x:.{le}f}"
    am = chuoi.startswith("-")
    nguyen, _, le_phan = chuoi.lstrip("-").partition(".")
    if len(nguyen) >= 5:
        nguyen = f"{int(nguyen):,}".replace(",", ".")
    return ("-" if am else "") + nguyen + ("," + le_phan if le_phan else "")


# ══════════════════════════════════════════════════════════ tiền xử lý
_DE_MUC_RE = re.compile(r"^(#{1,6})\s+(.*\S)\s*$")
_TLTK_RE = re.compile(r"TÀI LIỆU THAM KHẢO|REFERENCES|DANH MỤC TÀI LIỆU", re.IGNORECASE)
_TIM_KIEM_RE = re.compile(r"\[(?:Mesh|tiab|pt|ti|tw|majr|dp)\]", re.IGNORECASE)
_URL_RE = re.compile(r"https?://\S+|www\.\S+|\b10\.\d{4,9}/\S+|doi:\s*\S+", re.IGNORECASE)
_MA_RE = re.compile(r"`[^`\n]*`|\$[^$\n]+\$")
_DINH_DANH_RE = re.compile(r"PMIDs?:?\s*\d+(?:\s*(?:[,;]|và)\s*\d{5,9})*|PMCID:?\s*PMC\d+|\bPMC\d+|\bNCT\d+|"
                           r"\bISSN\s*[\d-]+X?|\bISBN\s*[\d-]+",
                           re.IGNORECASE)
_VIET_RE = re.compile(r"[ăâđêôơưàảãáạằẳẵắặầẩẫấậèẻẽéẹềểễếệìỉĩíịòỏõóọồổỗốộờởỡớợùủũúụừửữứựỳỷỹýỵ]", re.IGNORECASE)


def _sach(d: str) -> str:
    """Dòng bỏ mã `…`/$…$, URL/DOI, PMID/NCT/ISSN (giữ độ dài để vị trí không trôi)."""
    for bt in (_MA_RE, _URL_RE, _DINH_DANH_RE):
        d = bt.sub(lambda m: " " * len(m.group(0)), d)
    return d


def _dong_quet(van: str) -> Iterable[Tuple[int, str, str, bool]]:
    """(số dòng, dòng đã làm sạch, dòng gốc, là đề mục) — bỏ TLTK, khối mã, dòng chuỗi tìm kiếm."""
    trong_tltk = trong_ma = False
    cap_tltk = 0
    for so, d in enumerate(unicodedata.normalize("NFC", van).splitlines(), 1):
        if d.strip().startswith("```"):
            trong_ma = not trong_ma
            continue
        if trong_ma:
            continue
        m = _DE_MUC_RE.match(d)
        if m:
            if trong_tltk and len(m.group(1)) <= cap_tltk:
                trong_tltk = False
            if _TLTK_RE.search(m.group(2)):
                trong_tltk, cap_tltk = True, len(m.group(1))
                continue
        if trong_tltk or _TIM_KIEM_RE.search(d) or d.lstrip().startswith("!["):
            continue
        yield so, _sach(d), d, bool(m)


# ══════════════════════════════════════════════════════════ luật
_SO_LE_DONG_RE = re.compile(r"^\s*(?:[-*]\s*)?\d{1,3}\.?\s*$")
_SO_LE_CUOI_RE = re.compile(r"(?:[.!?…]|\])\s+(\d{1,3})\.?\s*$")
_THAP_PHAN_DAI_RE = re.compile(r"(?<![\w.,/:-])\d+[.,]\d{5,}(?!\d)")
#: số thập phân dấu chấm; dấu «-» ngay trước chỉ được nhận là DẤU ÂM khi trước nó không phải chữ/số («-0.0187»,
#: «–-0.0073»), không nhận khi là gạch nối («ISO-9001.2015», «1.2-3.4»)
_CHAM_THAP_PHAN_RE = re.compile(r"(?<![\w.,/:])(?<![\w.,]-)\d+\.\d+(?![\w/]|[.,]\d)")
_NHOM_NGHIN_RE = re.compile(r"[1-9]\d{0,2}(?:\.\d{3})+")  # «0.668» không phải nhóm nghìn
#: ngay sau ký hiệu ƯỚC LƯỢNG thống kê («OR = 2.783», «AUC: 0.812», «p = 0.041») thì «2.783» là số thập phân dấu chấm —
#: không đọc thành nhóm nghìn như «1.298 người»
_KY_HIEU_UOC_LUONG_RE = re.compile(
    r"(?<!\w)(?:a?OR|cOR|RR|aRR|HR|aHR|PR|IRR|RD|MD|SMD|AUC|ICC|kappa|κ|β|beta|p|r|R²|LR[+−-]?|Brier|SD|ĐLC|TB)"
    r"\s*(?:hiệu chỉnh|thô|gộp)?\s*[=:≈]\s*[-−]?$")
#: dòng khai PHẦN MỀM/GÓI — số đứng ngay sau tên gói ASCII là phiên bản («Phần mềm: R 4.6 (metafor 4.6)»)
_DONG_PHAN_MEM_RE = re.compile(r"phần mềm|\bpackages?\b|\bgói\b|\bsoftware\b|thư viện", re.IGNORECASE)
#: từ tiếng Việt viết không dấu hay đứng trước số («trong 1.5 năm») — không phải tên gói
_TU_VIET_KHONG_DAU = frozenset({"trong", "khi", "cho", "con", "ca", "hai", "thi", "ra", "tinh", "sinh", "nhin", "xin",
                                "chinh", "kinh", "thanh", "binh", "linh", "hinh", "minh", "tim", "nhanh", "canh"})
#: nhãn mô tả số của DỮ LIỆU MÁY (chỉ bộ đổi `viet_hoa_so` dùng): «trung bình 132.418», «(SD 14.207)»
_NHAN_MO_TA_SO_RE = re.compile(r"(?<!\w)(?:trung bình|trung vị|SD|ĐLC|IQR)\s*[=:≈]?\s*\(?[-−]?$")
_PHIEN_BAN_RE = re.compile(r"(?:phiên bản|version|\bbản số|\bver\.?)[^;|]{0,30}$", re.IGNORECASE)
#: số đứng sau từ dẫn THAM CHIẾU (mục/bảng/hình/§, mục đề cương, khuyến cáo số, mục chuẩn báo cáo, phiên bản phần mềm,
#: tiền tố DOI) — kể cả dãy tham chiếu «mục 2.6.1, 2.6.4, 2.7», «§3.4–3.5», «R ≥ 4.3» — là số hiệu, không phải số đo
#: 06/12/2026 (đo Word dựng lại của C1a): phiên bản giấy phép «CC BY 4.0» và dãy tham chiếu có ghi chú sửa
#: «dẫn mục 2.4.2 (trước ghi 2.3 — …)» là số hiệu — trước đây bị báo «dấu chấm thập phân».
#: 17/12/2026 (biến thể dược dịch tễ, RECORD-PE 2018): mục của RECORD-PE đánh số «6.1.a», «7.1.c, 7.1.d, 7.1.e» —
#: từ dẫn «RECORD-PE» và số hiệu có chữ cái sau dấu chấm («6.1.a») trong dãy tham chiếu cũng là số hiệu.
_THAM_CHIEU_TRUOC_RE = re.compile(
    r"(?:(?<!\w)(?:mục tiêu|mục|phần|bảng|hình|biểu đồ|chương|phụ lục|tiểu mục|điều|khoản|câu|bước|giai đoạn|"
    r"công việc|nội dung|nhiệm vụ|hoạt động|"
    r"đề cương(?: nộp)?|khuyến cáo|table|figure|section|item|recommendation|R|SPSS|Stata|SAS|Python|RStudio|"
    r"R Studio|REDCap|Excel|SAP|DOI(?: prefix)?|phiên bản|version|bản|ICH|E6|GPP|II|v|RECORD(?:-PE)?|STROBE|CONSORT|"
    r"SPIRIT|STARD|TRIPOD|PRISMA|CHEERS|COREQ|SRQR|CARE|SQUIRE|CROSS|AGREE|RIGHT|CC BY(?:-(?:NC|ND|SA))*)|§)"
    r"\s*(?:[≥≤<>=]+\s*)?\(?\s*(?:\d+(?:\.\d+)*(?:\.?[a-z])?\s*"
    r"(?:[–,-]|và|and|\(\s*(?:trước(?: đây)? ghi|trước là|thay cho))"
    r"\s*§?\s*)*$",
    re.IGNORECASE)


def _la_tham_chieu(truoc: str) -> bool:
    """Chuỗi ngay TRƯỚC một số (≤ 40 ký tự) kết thúc bằng từ dẫn tham chiếu/phiên bản ⇒ số là số hiệu."""
    return bool(_THAM_CHIEU_TRUOC_RE.search(truoc) or _PHIEN_BAN_RE.search(truoc))


#: cột VỊ TRÍ của bảng đối chiếu (STROBE, RECORD, SPIRIT, phản biện): «2.2», «4.1–4.4» ở đó là số mục của bài, không
#: phải số thập phân. 27/12/2026: một bảng STROBE bị báo 23 lỗi «2.2 — viết 2,2», và cửa ra sẽ đổi thành «2,2» thật nếu
#: dựng lại Word. Bộ đo và cửa ra (`chuan_trinh_bay`) dùng chung hàm này. «Vị trí gãy xương», «Vị trí 95% CI» là biến
#: số, không phải cột vị trí.
_COT_VI_TRI_RE = re.compile(r"\W*vi tri\W*(?:$|\(|(?:trong|goi y|cua|o) )")


def la_cot_vi_tri(tieu_de: str) -> bool:
    """Tiêu đề cột cho biết ô bên dưới chỉ ghi vị trí (mục, trang, dòng) trong tài liệu."""
    return bool(_COT_VI_TRI_RE.match(bo_dau(tieu_de)))


_DANH_SO_DAU_RE = re.compile(r"^\s*(?:[-*]\s*)?(?:\*\*)?\d+(?:\.\d+)+\.?(?:\*\*)?\s")
_NOI_BO_RE = re.compile(r"\{[a-z_][a-z0-9_]*\}|@@[A-Z_]+@@|[⟦⟧]|\bTODO\b|\bFIXME\b")
_RONG_MAY_RE = re.compile(r"(?:^|[:=|(]\s*|\s)(None|NaN|nan|null|undefined)(?=\s*(?:[|,;.)]|$))")
_CHU_GIAI_NONE_RE = re.compile(r"(?:không có|không áp dụng)\s*\(\s*$", re.IGNORECASE)


def _o_bang(d: str) -> List[str]:
    return [x.strip() for x in d.strip().strip("|").split("|")]


def _q1(s: str, de_muc: bool, truoc: str) -> Optional[str]:
    """`truoc` = dòng có chữ gần nhất phía trên: dòng nhãn kết thúc bằng «:» («Trường 17, Target sample size:» / «218»
    — hồ sơ đăng ký dạng nhãn–giá trị trên hai dòng) ⇒ số là GIÁ TRỊ của nhãn, không phải số đứng lẻ."""
    if de_muc or s.lstrip().startswith("|"):
        return None
    if _SO_LE_DONG_RE.match(s):
        if re.search(r":\**\s*$", truoc):
            return None
        return f"số đứng lẻ thành dòng «{s.strip()}»"
    m = _SO_LE_CUOI_RE.search(s)
    if m and len(s.strip()) > 20:
        return f"số đứng lẻ thành câu cuối đoạn «…{s.rstrip()[-20:]}»"
    return None


_NHAN_GIA_TRI_RE = re.compile(r"^\s*(?:[-*]\s*)?(?:\*\*|\*|_)?(?P<nhan>[^:*_|]{3,90}?)(?:\*\*|\*|_)?\s*:\s*(?:\*\*|\*)?"
                              r"(?P<gia_tri>[^|]*?)(?:\*\*|\*)?\s*\.?\s*$")


#: tiêu đề cột SỐ LIỆU của bảng kết quả (đã bỏ dấu): cỡ mẫu, tỷ lệ, ước lượng, p, khoảng tin cậy, hệ số tải…
_COT_SO_LIEU_RE = re.compile(
    r"%|β|χ|\bn\s*(?:=|/|\(|$)|\b(?:a?or|rr|hr|pr|irr|vif|p|ci|ktc|sd|cfi|tli|rmsea|srmr|alpha|icc|auc)\b|"
    r"\bty (?:le|so)\b|\bhe so\b|\bnhan to thu\b|\btuong quan\b|\btrung (?:binh|vi)\b|\buoc luong\b|"
    r"\bso (?:nguoi|cau|ca|luot|phieu)\b|\bchenh lech\b|\btan so\b|\btan suat\b|\bdo lech\b")


def _q2(s: str, dau_bang: Sequence[str] = ()) -> Optional[str]:
    """`dau_bang` = các ô của dòng ĐẦU bảng chứa dòng này. 22/12/2026 (diễn tập C1a): tên biến kết quả cũng có chữ «lý
    do», «giải thích» («Câu 10. Lý do khám lần này | 988», «C2. Sự giải thích của bác sĩ… | 0,70») — số nằm ở cột số
    liệu (n, OR, tỷ lệ, hệ số tải…) là kết quả, không phải ô hỏi chữ bị điền mã số."""
    if s.lstrip().startswith("|"):
        o = _o_bang(s)
        if len(o) >= 2 and hoi_chu(bo_dau(o[0])):
            so = [x for i, x in enumerate(o[1:], 1) if la_ma_so_don_le(x.rstrip(".")) and not (
                i < len(dau_bang) and _COT_SO_LIEU_RE.search(bo_dau(dau_bang[i])))]
            if so:
                return f"ô hỏi chữ (người/vai trò/mô tả) «{o[0][:50]}» điền mã số «{so[0]}»"
        return None
    m = _NHAN_GIA_TRI_RE.match(s)
    if m and hoi_chu(bo_dau(m["nhan"])) and la_ma_so_don_le(m["gia_tri"].rstrip(".")):
        return f"ô hỏi chữ (người/vai trò/mô tả) «{m['nhan'].strip()[:50]}» điền mã số «{m['gia_tri'].strip()}»"
    return None


#: 24/12/2026 (bài dự báo dừng ở G7): TRIPOD+AI 2024 mục 22 đòi công bố hệ số đủ để người đọc tính lại nguy cơ — hệ số
#: của biến thang lớn («0,0003305» cho NT-proBNP) cần nhiều chữ số lẻ; vẫn báo khi quá bốn chữ số có nghĩa
_HE_SO_MO_HINH_RE = re.compile(r"^\W*Hệ số hồi quy đầy đủ của mô hình\b")


def _q3(s: str) -> Optional[str]:
    he_so = bool(_HE_SO_MO_HINH_RE.match(unicodedata.normalize("NFC", s)))
    for m in _THAP_PHAN_DAI_RE.finditer(s):
        if he_so and len(re.sub(r"[.,]", "", m.group(0)).lstrip("0")) <= 4:
            continue
        if not _la_tham_chieu(s[max(0, m.start() - 40):m.start()]):  # «tiền tố DOI 10.59354» là số hiệu
            return f"số thập phân chưa làm tròn «{m.group(0)}»"
    return None


#: ô CÔNG THỨC của bảng biến số (REDCap): mở bằng «=», có «if(» hoặc tham chiếu biến «[ten_bien]» — KHÔNG dùng dấu so
#: sánh làm dấu hiệu (ô văn bản «p < 0,001», «< 140/90 mmHg» không phải công thức)
_CONG_THUC_O_RE = re.compile(r"^\s*=|\bif\s*\(|\[[a-z_][a-z0-9_]*\]")


#: dãy số mục mở đầu ô: «4.2», «4.1–4.3», «2.6.1, 2.6.4»
_DAY_SO_MUC_RE = re.compile(r"\d{1,2}(?:\.\d{1,2})+(?:\s*[–,;-]\s*\d{1,2}(?:\.\d{1,2})+)*(?!\.?\d)")


def _het_so_muc(s: str, dau: int) -> int:
    """Vị trí kết thúc của dãy số mục mở đầu ô đầu dòng bảng. Các số trong dãy phải cùng số thứ nhất («4.1–4.3»); khác
    nhau («1.5–2.5») là một khoảng số đo ⇒ trả `dau`, để cả hai số cùng đổi thành dấu phẩy (trước 27/12/2026 chỉ số
    sau bị đổi: «1.5–2,5»)."""
    m = _DAY_SO_MUC_RE.match(s, dau)
    return m.end() if m and len(set(re.findall(r"(\d+)(?:\.\d+)+", m[0]))) == 1 else dau


def _o_dau(s: str) -> Tuple[int, str]:
    """(vị trí bắt đầu, nội dung đã bỏ ** và khoảng trắng) của ô ĐẦU dòng bảng."""
    i = s.index("|") + 1
    j = s.find("|", i)
    o = s[i:j if j > 0 else len(s)]
    trai = len(o) - len(o.lstrip(" *"))
    return i + trai, o.strip(" *")


#: dòng gạch đầu có NHÃN in đậm là phiên bản, số phiên bản đứng ngay đầu giá trị («- **Phiên bản đề cương tham chiếu
#: (Gamble 3):** 1.0») — cùng lẽ ô giá trị của nhãn phiên bản trong bảng (09/12/2026: nhãn §19 SAP G4 dài hơn khoảng
#: 30 ký tự mà `_PHIEN_BAN_RE` nhìn ngược nên «1.0» bị báo nhầm «dấu chấm thập phân»)
_NHAN_PHIEN_BAN_DONG_RE = re.compile(
    r"^\s*[-*•]\s+\*\*[^*]*(?:phiên bản|version)[^*]*\*\*\s*:?\s*(?P<so>\d+(?:\.\d+)+)(?!\.?\d)", re.IGNORECASE)


def _bo_o_khong_xet(s: str) -> str:
    """Dòng bảng: ô CÔNG THỨC («= if(fib4 >= 3.25, 1, 0)», «[lsm_kpa] < 8») và ô giá trị của nhãn PHIÊN BẢN
    («| Phiên bản đề cương | 1.0 |») thay bằng khoảng trắng cùng độ dài. Dòng gạch đầu có nhãn in đậm là phiên bản:
    chỉ số phiên bản ở đầu giá trị được thay — phần còn lại của dòng vẫn bị quét."""
    if not s.lstrip().startswith("|"):
        m = _NHAN_PHIEN_BAN_DONG_RE.match(s)
        return s if m is None else s[:m.start("so")] + " " * len(m.group("so")) + s[m.end("so"):]
    ra, nhan_phien_ban = [], False
    for k, o in enumerate(s.split("|")):
        if k > 0 and (_CONG_THUC_O_RE.search(o) or (nhan_phien_ban and k > 1)):
            o = " " * len(o)
        if k == 1:
            nhan_phien_ban = bool(re.search(r"phiên bản|version", o, re.IGNORECASE))
        ra.append(o)
    return "|".join(ra)


#: ký hiệu/tên phương pháp thống kê ASCII — không tính là «từ tiếng Anh» khi xét một dòng có phải tiếng Anh
_KY_HIEU_TK = frozenset({"AUC", "ICC", "IQR", "KTC", "EPV", "VIF", "ICER", "QALY", "DALY", "SMD", "NNT", "NNH", "NPV",
                         "PPV", "BMI", "LOG", "RANK", "COX", "OLS", "GLM", "GEE", "MICE", "WALD", "FISHER", "POISSON",
                         "KAPLAN", "MEIER", "WILSON", "CLOPPER", "PEARSON", "BRIER", "FIRTH", "TOST", "CEAC", "WTP",
                         "NMB", "RMST", "BOOTSTRAP", "TWO", "ONE", "SIDED"})


def _la_dong_tieng_anh(goc: str) -> bool:
    """Dòng TIẾNG ANH trong văn bản tiếng Việt (bản dịch phiếu đồng ý, tóm tắt/trường đăng ký tiếng Anh): không dấu
    tiếng Việt và có ≥ 4 từ ASCII ≥ 3 chữ cái ngoài ký hiệu thống kê. Dòng chỉ có số và ký hiệu («HR = 0.668 (95% CI …),
    p = 0.0265», «| 0.873 | 0.801–0.951 |») KHÔNG phải tiếng Anh — vẫn theo quy ước số của văn bản tiếng Việt."""
    if _VIET_RE.search(goc):
        return False
    tu = [w for w in re.findall(r"[A-Za-z]{3,}", _MA_RE.sub(" ", goc)) if w.upper() not in _KY_HIEU_TK]
    return len(tu) >= 4


def khong_the_nhom_nghin(so: str) -> bool:
    """Số viết dấu chấm không thể đọc thành nhóm nghìn («0.0006», «14.25», «0.0») ⇒ dấu chấm của nó là dấu thập phân."""
    return "." in so and not _NHOM_NGHIN_RE.fullmatch(so)


def _so_can_doi(s: str, goc: str, de_muc: bool, ca_so_dai: bool = False,
                du_lieu_may: bool = False, bang_chung: bool = False) -> Iterable["re.Match[str]"]:
    """Các số thập phân viết dấu chấm của MỘT dòng tiếng Việt phải đổi sang dấu phẩy (Q4) — đã trừ nhóm nghìn, số hiệu
    tham chiếu/phiên bản, số mục đầu dòng/đầu ô bảng, ô công thức. `ca_so_dai` = gồm cả số ≥ 5 chữ số lẻ (Q3 báo riêng,
    nhưng bộ đổi `viet_hoa_so` cũng phải đổi); `du_lieu_may` = số máy chép từ dữ liệu: số dạng nhóm nghìn («1.536»)
    là THẬP PHÂN khi dòng có bằng chứng kiểu dấu chấm thập phân (một số dấu chấm không thể là nhóm nghìn — «0.0006»,
    «14.25») hoặc đứng sau nhãn ước lượng/mô tả («trung bình 132.418 (SD 14.207)»); không có bằng chứng thì giữ — G6
    đã trình bày kiểu Việt («| Chi phí gia tăng ΔC | 649.953 |» là 649 953 đồng). `bang_chung` = bên gọi đã thấy một số
    như vậy ở chính dòng này nhưng đã đổi nó sang dạng in."""
    if de_muc or _la_dong_tieng_anh(goc) or _DANH_SO_DAU_RE.match(s):
        return
    s = re.sub(r"\bif\s*\([^)]*\)", lambda m: " " * len(m.group(0)), _bo_o_khong_xet(s))
    het_so_muc = _het_so_muc(s, _o_dau(s)[0]) if s.lstrip().startswith("|") else 0
    tat_ca = list(_CHAM_THAP_PHAN_RE.finditer(s))

    def _co_nhan(x: "re.Match[str]") -> bool:
        tr = s[max(0, x.start() - 40):x.start()]
        return bool(_KY_HIEU_UOC_LUONG_RE.search(tr) or (du_lieu_may and _NHAN_MO_TA_SO_RE.search(tr)))

    # bằng chứng cả dòng (chỉ dữ liệu máy): một số dấu chấm không thể là nhóm nghìn, hoặc một số có nhãn ước lượng —
    # «OR = 2.783 (95% CI 1.536–5.043)» ⇒ cả KTC cũng là thập phân
    bang_chung_dong = bang_chung or du_lieu_may and any(
        khong_the_nhom_nghin(x.group(0)) or _co_nhan(x) for x in tat_ca)
    dong_phan_mem = bool(_DONG_PHAN_MEM_RE.search(goc))
    for m in tat_ca:
        so = m.group(0)
        truoc = s[max(0, m.start() - 40):m.start()]
        thap_phan = _co_nhan(m) or bang_chung_dong
        if (_NHOM_NGHIN_RE.fullmatch(so) and not thap_phan) or (len(so.split(".")[1]) >= 5 and not ca_so_dai):
            continue  # nhóm nghìn «10.000» đúng quy ước; ≥ 5 chữ số lẻ đã báo ở Q3
        if _la_tham_chieu(truoc) or re.search(r"`[^`]+`\s*(?:≥|>=)\s*$", goc[max(0, m.start() - 40):m.start()]):
            continue  # số mục/bảng/hình, phiên bản phần mềm/chuẩn/tài liệu, phiên bản gói «`survey` ≥ 4.5»
        ten_goi = re.search(r"(?<![\w.])([A-Za-z][\w.+-]*)\s+$", truoc) if dong_phan_mem else None
        if ten_goi and ten_goi.group(1).lower() not in _TU_VIET_KHONG_DAU:
            continue  # dòng khai phần mềm/gói: «metafor 4.6, meta 8.0» là phiên bản
        if m.start() < het_so_muc:
            continue  # số mục ở đầu ô đầu dòng bảng («| 1.1 — Tiêu đề…», «| 4.2 |», dãy «| 4.1–4.3 |»)
        yield m


def vi_tri_so_can_sua(dong: str, de_muc: bool = False) -> List[Tuple[int, int, str]]:
    """Các số trên MỘT dòng mà BỘ ĐO sẽ báo — Q4 dấu chấm thập phân, K11 số từ 5 chữ số chưa nhóm nghìn — dạng sửa
    được: [(đầu, cuối, chuỗi thay)], vị trí theo `dong`. CỬA RA trình bày (`chuan_trinh_bay`) sửa đúng danh sách này,
    bộ đo bắt bằng cùng bộ nhận diện (`_so_can_doi`, `SO_LON_RE` + `la_so_dinh_danh`) ⇒ văn bản đã qua cửa ra không
    còn lỗi số mà bộ đo bắt (06/12/2026: Word dựng lại của C1a còn «±3.1», «1.09–1.20», «DE = 1.39», «n=137881» vì cửa
    ra chỉ có bốn mẫu hẹp riêng). Giữ nguyên: đề mục, dòng tiếng Anh, mã `…`, URL/DOI/PMID, số hiệu tham chiếu/phiên
    bản, nhóm nghìn «10.000», số định danh. Dòng bảng «| … |» xét theo đúng quy tắc ô của bộ đo (ô đầu là số mục)."""
    if de_muc or _la_dong_tieng_anh(dong):
        return []
    s = _sach(dong)
    ra = [(m.start(), m.end(), m.group(0).replace(".", ",")) for m in _so_can_doi(s, dong, de_muc)]
    for m in SO_LON_RE.finditer(s):
        if not la_so_dinh_danh(s[:m.start()]):
            ra.append((m.start(), m.end(), viet_so(int(m.group(0)))))
    return sorted(ra)


def _q4(s: str, goc: str, de_muc: bool) -> Optional[str]:
    for m in _so_can_doi(s, goc, de_muc):
        so = m.group(0)
        return f"dấu chấm thập phân «{so}» — viết dấu phẩy ({so.replace('.', ',')})"
    return None


#: số dạng mũ của máy («2.8210158508762194e-08» — repr của p rất nhỏ)
_SO_MU_RE = re.compile(r"(?<![\w.,])-?\d+(?:\.\d+)?[eE][-+]?\d+(?![\w.])")


def viet_so_mu(chuoi: str) -> str:
    """Một số dạng mũ theo quy ước văn bản: |giá trị| < 10⁻⁴ ⇒ «< 0,0001» (hoặc «> -0,0001»), còn lại như `viet_so`."""
    gt = float(chuoi)
    if gt == 0:
        return "0"
    if abs(gt) < 10 ** -LE_TOI_DA:
        return ("< 0," if gt > 0 else "> -0,") + "0" * (LE_TOI_DA - 1) + "1"
    return viet_so(round(gt, LE_TOI_DA))


def viet_hoa_so(van: str, bang_chung: bool = False) -> str:
    """Đổi số trong khối văn bản do MÁY dựng từ dữ liệu (vd số G6 bản thảo G7 chép SAU khi đã tự kiểm nguyên văn)
    sang quy ước tiếng Việt: dấu phẩy thập phân, làm tròn tối đa LE_TOI_DA chữ số lẻ. Dữ liệu máy luôn dùng dấu chấm
    thập phân ⇒ «1.536» là MỘT PHẨY NĂM BA SÁU (không phải nhóm nghìn như chữ người viết). Cùng phạm vi với Q3/Q4 —
    số hiệu tham chiếu, phiên bản, mã `…`, URL/DOI/PMID, dòng tiếng Anh giữ nguyên; dòng không có số cần đổi giữ
    nguyên từng ký tự. `bang_chung`: xem `_so_can_doi`."""
    ra = []
    for d in unicodedata.normalize("NFC", van or "").split("\n"):
        s = _sach(d)
        de_muc = bool(_DE_MUC_RE.match(d))
        doi = list(_so_can_doi(s, d, de_muc, ca_so_dai=True, du_lieu_may=True, bang_chung=bang_chung))
        doi_dai = [m for m in _THAP_PHAN_DAI_RE.finditer(s) if "," in m.group(0)
                   and not _la_tham_chieu(s[max(0, m.start() - 40):m.start()]) and not de_muc]
        mu = [] if de_muc or _la_dong_tieng_anh(d) else list(_SO_MU_RE.finditer(s))
        # K11: số nguyên từ 5 chữ số của dữ liệu máy ⇒ nhóm nghìn («15 (79845)» ⇒ «15 (79.845)»), trừ mã/hạt giống
        lon = [] if de_muc or _la_dong_tieng_anh(d) else [
            m for m in SO_LON_RE.finditer(s) if not la_so_dinh_danh(s[:m.start()])]
        for m in sorted(doi + doi_dai + mu + lon, key=lambda x: x.start(), reverse=True):
            if m.re is _SO_MU_RE:
                d = d[:m.start()] + viet_so_mu(m.group(0)) + d[m.end():]
                continue
            if m.re is SO_LON_RE:
                d = d[:m.start()] + viet_so(int(m.group(0))) + d[m.end():]
                continue
            gt = float(m.group(0).replace(",", "."))
            le = min(len(re.split(r"[.,]", m.group(0))[1]), LE_TOI_DA)
            d = d[:m.start()] + viet_so(round(gt, le), le) + d[m.end():]
        ra.append(d)
    return "\n".join(ra)


def _q5(s: str) -> Optional[str]:
    m = _NOI_BO_RE.search(s)
    if m:
        return f"ký hiệu nội bộ còn trong câu «{m.group(0)}»"
    m = _RONG_MAY_RE.search(s)
    # 06/12/2026: «Không có (None)» là CẶP SONG NGỮ của trường đăng ký WHO TRDS («Secondary sponsor(s): Không có
    # (None)», cùng kiểu «Bệnh viện Quân y 175 (Military Hospital 175)») — không phải giá trị rỗng máy in ra
    if m and _VIET_RE.search(s) and not _CHU_GIAI_NONE_RE.search(s[:m.start(1)]):
        return f"giá trị rỗng của máy «{m.group(1)}»"
    return None


#: (tên việc, dấu vết đã làm và có số trong bài, câu nói chưa làm) — 24/12/2026: bài gộp in kiểm định Egger, Q giữa
#: phân nhóm và bảng GRADE, rồi Bàn luận viết «chưa đánh giá sai lệch công bố», «chưa phân nhóm theo thuốc»,
#: «hướng tiếp: đánh giá mức chắc chắn GRADE». «Đánh giá LẠI khi có tổng quan mới» là kế hoạch cập nhật, không mâu thuẫn
_MAU_THUAN = (
    ("sai lệch công bố", re.compile(r"hệ số bất đối xứng\s*=\s*[-−]?\d"),
     re.compile(r"chưa (?:được )?(?:đánh giá|kiểm định|khảo sát|xét)(?: được)? (?:sai lệch|thiên lệch|sai số) công bố"
                r"|cần (?:thêm )?đánh giá (?:sai lệch|thiên lệch) công bố", re.IGNORECASE)),
    ("phân nhóm", re.compile(r"Khác biệt giữa các phân nhóm: Q\s*=\s*\d|p tương tác\s*[=<]\s*[<\d]"),
     re.compile(r"chưa (?:được )?(?:phân tích )?(?:phân nhóm|dưới nhóm)(?: theo (?P<theo>[^.,;()\n]{2,60}))?"
                r"|không kiểm định tương tác|không (?:làm|thực hiện) phân tích (?:phân nhóm|dưới nhóm)",
                re.IGNORECASE)),
    ("mức chắc chắn GRADE",
     re.compile(r"^\|.*\|[ \t]*(?:Cao|Trung bình|Thấp|Rất thấp)[ \t]*\|[ \t]*$", re.MULTILINE),
     re.compile(r"chưa (?:được )?(?:đánh giá|xếp)[^.;\n]{0,40}GRADE|[Hh]ướng tiếp[^.\n]{0,160}(?:đánh giá|xếp)(?! lại)"
                r"[^.\n]{0,30}GRADE|cần (?:thêm )?(?:đánh giá|xếp)(?! lại)[^.\n]{0,60}GRADE")),
)
_DAU_BANG_GRADE = re.compile(r"^\|.*Mức chắc chắn \(GRADE\)", re.MULTILINE)
#: biến phân nhóm bài đã báo cáo («… phân nhóm theo `thuoc` …»)
_PHAN_NHOM_DA_BAO_CAO = re.compile(r"phân nhóm theo `([^`\n]+)`", re.IGNORECASE)


#: bảng, hình của bài báo đánh số liền («Bảng 1», «Bảng S1»); số có dấu chấm là của đề cương
#: («cách pha ở Bảng 3.2»). Đứng đầu dòng là tên của chính bảng đó
NHAC_BANG_DE_CUONG = re.compile(r"(?<=[^*\n])\b(?:Bảng|Hình) \d+(?:\.\d+)+(?:(?:–|, | và )\d+(?:\.\d+)+)*\b(?!\.\d)"
                                r"(?! (?:của|đề cương)\b)")


def da_noi_de_cuong(m: "re.Match[str]") -> bool:
    """Tham chiếu vừa khớp nằm trong một cụm đã nói là của đề cương."""
    return bool(_DA_NOI_DE_CUONG.search(m.string, max(0, m.start() - 70), m.start()))


def ghi_cua_de_cuong(m: "re.Match[str]") -> str:
    """«Phụ lục B.3», «Bảng 3.2» ⇒ thêm «của đề cương» khi câu chưa nói."""
    return m[0] if da_noi_de_cuong(m) else f"{m[0]} của đề cương"


def _khong_dau(s: str) -> str:
    s = unicodedata.normalize("NFD", s.lower().replace("đ", "d").replace("_", " "))
    return re.sub(r"\s+", " ", "".join(c for c in s if not unicodedata.combining(c))).strip()


#: McHugh 2012 (PMID 23092060): kappa dưới 0,60 là chưa đủ thống nhất giữa hai người
KAPPA_TOI_THIEU = 0.60
_KAPPA_MA_HOA = re.compile(r"mã hoá giữa hai người[^\n]{0,40}?kappa Cohen\s*=\s*([-−]?\d+[.,]\d+)")
_MUC_HAN_CHE = re.compile(r"^\*\*(?:§\d+ )?Hạn chế[^\n]*?\*\*(.*?)(?=^\*\*[^*\n]+\*\*|^## |\Z)",
                          re.MULTILINE | re.DOTALL)
_NOI_THONG_NHAT = re.compile(r"thống nhất|kappa|bất đồng|đồng thuận", re.IGNORECASE)
#: số mục con đi liền chữ cái (27/12/2026: bài in «Phụ lục B của đề cương.3»)
NHAC_PHU_LUC = re.compile(r"\b(?:Phụ lục [A-Z0-9]{1,2}(?:\.\d+)*|(?:ở|trong) phụ lục)\b(?!\.\d)"
                          r"(?! (?:của|đề cương|số|trực tuyến|kèm theo|ban hành|Thông tư|Nghị định|Luật|TT|NĐ))")
#: cụm tham chiếu đã mở bằng chữ «đề cương»: «(đề cương §4.2, Phụ lục B.3)»
_DA_NOI_DE_CUONG = re.compile(r"đề cương(?:[ ,(§–-]|mục|chương|Phụ lục|Bảng|Hình|và|[A-Z]\b|[\d.])*$", re.IGNORECASE)
#: phụ lục của một văn bản vừa nêu tên, không phải của bài: «(Thông tư số 43/2024/TT-BYT, Phụ lục I)» (27/12/2026)
_CUA_VAN_BAN_RE = re.compile(r"(?:Thông tư|Nghị định|Luật|Quyết định|Công văn|Quy chế)\s[^.;()\n]{0,80},\s*$")
_LA_BAN_THAO = re.compile(r"^## .*BÀN LUẬN", re.MULTILINE)
_LA_HON_HOP = re.compile(r"Thiết kế hỗn hợp định lượng – định tính")
_HUA_BANG_TICH_HOP = re.compile(r"bằng bảng tích hợp|\(joint display\)", re.IGNORECASE)
_BANG_TICH_HOP = re.compile(r"^\|\s*Nội dung tích hợp\s*\|", re.MULTILINE)
_KET_LUAN_TOM_TAT = re.compile(r"^\*\*(?:Conclusions?|Kết luận):\*\*(.*)$", re.MULTILINE)
_MUC_KET_LUAN = re.compile(r"^## (?:V\. )?KẾT LUẬN[^\n]*\n(.*?)(?=^## |\Z)", re.MULTILINE | re.DOTALL)
NHAC_DINH_TINH = re.compile(r"định tính|phỏng vấn|nhóm tiêu điểm|người (?:bệnh|tham gia|đạt|không đạt)[^.;]{0,80}?"
                             r"(?: kể| nêu| cho biết)|trải nghiệm|rào cản|lý do", re.IGNORECASE)


def _q6_ban_thao(van: str) -> List[Tuple[int, str]]:
    """Chỗ bài báo tự mâu thuẫn (24/12/2026): kappa thấp mà Hạn chế không nhắc; dẫn một phụ lục mà bài không có; bài hỗn
    hợp hứa bảng tích hợp mà không có bảng, hoặc kết luận bỏ quên cấu phần định tính. Chỉ xét bản thảo (có Bàn luận)."""
    if not _LA_BAN_THAO.search(van):
        return []
    ra = []
    m, hc = _KAPPA_MA_HOA.search(van), _MUC_HAN_CHE.search(van)
    if m and hc and "[CẦN" not in hc[1] and not _NOI_THONG_NHAT.search(hc[1]) \
            and float(m[1].replace(",", ".").replace("−", "-")) < KAPPA_TOI_THIEU:
        ra.append((van.count("\n", 0, hc.start()) + 1,
                   f"kappa mã hoá giữa hai người là {m[1]}, dưới 0,60 (McHugh 2012, PMID 23092060), mà phần Hạn chế "
                   "không nói tới độ thống nhất khi mã hoá"))
    tieu_de = [d.casefold() for d in re.findall(r"^#+ .*", van, re.MULTILINE) if "phụ lục" in d.casefold()]
    for m in NHAC_PHU_LUC.finditer(van):
        ten = m[0].split(".")[0].casefold() if m[0].startswith("P") else "phụ lục"
        if da_noi_de_cuong(m) or any(re.search(rf"{ten}\b", d) for d in tieu_de):
            continue
        if _CUA_VAN_BAN_RE.search(van[max(0, m.start() - 90):m.start()]):
            continue
        ra.append((van.count("\n", 0, m.start()) + 1, f"bài dẫn «{m[0]}» nhưng không có phụ lục đó"))
    return ra + _q6_hon_hop(van)


def _q6_hon_hop(van: str) -> List[Tuple[int, str]]:
    """Bài thiết kế hỗn hợp: bảng tích hợp đã nói tới phải có thật (GRAMMS mục 4, 6); kết luận ở Tóm tắt và ở mục V phải
    trả lời cả cấu phần định tính. Ô [CẦN] còn trống thì chưa xét — cổng đã chặn ô trống riêng."""
    ra = []
    m = _HUA_BANG_TICH_HOP.search(van)
    if m and not _BANG_TICH_HOP.search(van):
        ra.append((van.count("\n", 0, m.start()) + 1,
                   f"bài nói «{m[0]}» nhưng không có bảng tích hợp nào ở phần Kết quả"))
    if not _LA_HON_HOP.search(van):
        return ra
    for ten, mau in (("Kết luận của Tóm tắt", _KET_LUAN_TOM_TAT), ("mục Kết luận", _MUC_KET_LUAN)):
        k = mau.search(van)
        if k and k[1].strip() and "[CẦN" not in k[1] and not NHAC_DINH_TINH.search(k[1]):
            ra.append((van.count("\n", 0, k.start()) + 1,
                       f"{ten} không nói gì về cấu phần định tính của thiết kế hỗn hợp"))
    return ra


def _q6(van: str) -> List[Tuple[int, str]]:
    """Câu nói «chưa làm» một việc mà chính văn bản đã báo cáo số: (dòng, lỗi)."""
    ra = _q6_ban_thao(van)
    for ten, da_lam, chua in _MAU_THUAN:
        if not da_lam.search(van) or ("GRADE" in ten and not _DAU_BANG_GRADE.search(van)):
            continue
        da_bao_cao = {_khong_dau(x) for x in _PHAN_NHOM_DA_BAO_CAO.findall(van)}
        for m in chua.finditer(van):
            theo = m.groupdict().get("theo")
            # «chưa phân nhóm theo <biến khác>» là hạn chế thật; chỉ mâu thuẫn khi đúng biến bài đã phân nhóm
            if theo and not any(_khong_dau(theo).startswith(x) for x in da_bao_cao):
                continue
            ra.append((van.count("\n", 0, m.start()) + 1,
                       f"bài tự mâu thuẫn về {ten}: «{m[0][:90]}» trong khi bài đã báo cáo kết quả của việc này"))
    return ra


def quet(van: str) -> List[str]:
    """Lỗi điền sai kiểu của một văn bản: «Qn dòng N: …» (rỗng = sạch)."""
    loi: List[str] = []
    truoc = ""
    dau_bang: List[str] = []
    cot_vi_tri: Set[int] = set()
    for so, s, goc, de_muc in _dong_quet(van):
        if not s.lstrip().startswith("|"):
            dau_bang, cot_vi_tri = [], set()
        elif not dau_bang:
            dau_bang = _o_bang(s)
            cot_vi_tri = {i for i, x in enumerate(dau_bang, 1) if la_cot_vi_tri(x)}
        s_so = s
        if cot_vi_tri:
            s_so = "|".join(" " * len(x) if i in cot_vi_tri else x for i, x in enumerate(s.split("|")))
        for ma, kq in (("Q1", _q1(s, de_muc, truoc)), ("Q2", _q2(s, dau_bang)), ("Q3", _q3(s_so)),
                       ("Q4", _q4(s_so, goc, de_muc)), ("Q5", _q5(s))):
            if kq:
                loi.append(f"{ma} dòng {so}: {kq}")
        if s.strip():
            truoc = s
    return loi + [f"Q6 dòng {so}: {kq}" for so, kq in _q6(van)]


# ══════════════════════════════════════════════════════════ tệp, thư mục đề tài
def doc_van_ban(p: Path) -> str:
    """Chữ của tệp .md/.txt; .docx đọc đoạn và ô bảng (mỗi hàng bảng một dòng «| … |») — cần python-docx."""
    if p.suffix.lower() != ".docx":
        return p.read_text(encoding="utf-8")
    import docx  # noqa: PLC0415 — chỉ khi quét .docx

    tl = docx.Document(str(p))
    dong = [para.text for para in tl.paragraphs]
    for bang in tl.tables:
        dong.append("")  # ngăn hai bảng: dòng đầu mỗi bảng là tiêu đề cột
        for hang in bang.rows:
            dong.append("| " + " | ".join(c.text.replace("\n", " ") for c in hang.cells) + " |")
    return "\n".join(dong)


def tep_dau_ra(out_dir: Path) -> List[Path]:
    """Văn bản đầu ra của thư mục đề tài (MAU_TEP; bỏ .bak và _dau_may_sinh). Bản .docx dựng TỪ bản .md cùng tên
    không quét lại (cùng nội dung, lỗi đếm hai lần); .docx chỉ quét khi không có .md (hồ sơ dựng thẳng Word)."""
    out_dir = Path(out_dir)
    ra: List[Path] = []
    cap = [(out_dir, m) for m in MAU_TEP] + [(out_dir / tm, m) for tm, ds in MAU_TEP_HO_SO.items() for m in ds]
    for thu_muc, mau in cap:
        for p in sorted(thu_muc.glob(mau)):
            if p.suffix.lower() not in (".md", ".docx") or ".bak" in p.name or p in ra:
                continue
            if p.suffix.lower() == ".docx" and p.with_suffix(".md").is_file():
                continue
            ra.append(p)
    return ra


def quet_thu_muc(out_dir: Path, them: Optional[Dict[str, str]] = None) -> List[str]:
    """«tệp: Qn dòng N: …» cho mọi văn bản đầu ra của đề tài; `them` = {tên: văn bản} dựng trong bộ nhớ (vd báo cáo
    tổng hợp)."""
    ra: List[str] = []
    for p in tep_dau_ra(out_dir):
        ten = p.relative_to(out_dir).as_posix()
        try:
            van = doc_van_ban(p)
        except Exception as exc:  # noqa: BLE001 — tệp hỏng/thiếu thư viện: báo, không im lặng
            ra.append(f"{ten}: không đọc được ({type(exc).__name__}) — CHƯA QUÉT")
            continue
        ra += [f"{ten}: {x}" for x in quet(van)]
    for ten, van in (them or {}).items():
        ra += [f"{ten}: {x}" for x in quet(van)]
    return ra


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Chốt chung «điền sai kiểu» cho văn bản đầu ra của đề tài.")
    nhom = ap.add_mutually_exclusive_group(required=True)
    nhom.add_argument("--study")
    nhom.add_argument("--tep", nargs="+")
    ap.add_argument("--exports-root", default=str(BASE / "exports"))
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    if a.study:
        out = Path(a.exports_root) / a.study
        if not tep_dau_ra(out):
            print(f"không có văn bản đầu ra để quét trong {out}")
            return 2
        loi = quet_thu_muc(out)
    else:
        loi = []
        for t in a.tep:
            loi += [f"{Path(t).name}: {x}" for x in quet(doc_van_ban(Path(t)))]
    if a.json:
        print(json.dumps({"so_loi": len(loi), "loi": loi}, ensure_ascii=False, indent=2))
    else:
        for x in loi:
            print(f"  ✗ {x}")
        print("✓ sạch — không có lỗi điền sai kiểu" if not loi else f"{len(loi)} lỗi điền sai kiểu")
    return 1 if loi else 0


if __name__ == "__main__":
    raise SystemExit(main())
