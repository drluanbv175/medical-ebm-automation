#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""viet_tat_ban_nop.py — chữ viết tắt của bản gửi tạp chí: giải nghĩa ở lần nhắc đầu, chú giải dưới bảng.

Vì sao (26/12/2026, đo 59 bản gửi đi giả lập): «KTC» không được giải nghĩa ở thân bài của 56 bài và ở tóm tắt của 47
bài; IQR 52, VIF 24, RD 20, MD 16, RR 13 bài. ICMJE (phần IV, mục A.3.k và A.3.h) và thể lệ Tạp chí Y Dược Thực hành 175
đều đòi giải nghĩa ở lần dùng đầu; chữ viết tắt trong bảng phải chú giải ở chân bảng.

Cách làm: Tóm tắt và thân bài xét riêng, vì người đọc có thể chỉ đọc Tóm tắt. Chỉ thêm nghĩa vào lần nhắc đầu ở lời văn,
không đổi câu, không đổi con số. Chữ viết tắt chuyên ngành chưa có trong từ điển thì người viết khai ở
`gate_params.G7.ban_nop.viet_tat` ({"TKMP": "tràn khí màng phổi"}; tên riêng không cần giải nghĩa thì ghi "-").
Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Mapping, Tuple

TOOLS = Path(__file__).resolve().parent
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

import chuan_trinh_bay as CTB  # noqa: E402

#: thống kê và phương pháp: tên thước đo theo `khung_bieu_bang.CHU_VIET_TAT`, để bảng, hình và lời văn cùng một tên
NGHIA: Dict[str, str] = {
    "KTC": "khoảng tin cậy", "OR": "tỷ số chênh", "RR": "nguy cơ tương đối", "HR": "tỷ số nguy cơ tức thời",
    "PR": "tỷ số tỷ lệ hiện mắc", "RD": "hiệu số nguy cơ", "MD": "hiệu số trung bình",
    "SHR": "tỷ số nguy cơ tức thời dưới phân phối", "IRR": "tỷ số tỷ suất",
    "GWAS": "nghiên cứu liên quan toàn hệ gen", "IVW": "trọng số nghịch đảo phương sai",
    "SMR": "tỷ số tử vong hoặc mắc chuẩn hoá",
    "SMD": "hiệu số trung bình chuẩn hoá", "SD": "độ lệch chuẩn", "IQR": "khoảng tứ phân vị",
    "NNT": "số người cần điều trị", "NNH": "số người phơi nhiễm để thêm một ca bị hại",
    "AUC": "diện tích dưới đường cong ROC", "ICC": "hệ số tương quan nội lớp", "VIF": "hệ số phóng đại phương sai",
    "PPV": "giá trị dự báo dương", "NPV": "giá trị dự báo âm", "SAP": "kế hoạch phân tích thống kê",
    "SE": "sai số chuẩn", "MAR": "thiếu ngẫu nhiên có điều kiện", "CITL": "hiệu chuẩn tổng thể",
    "IPCW": "trọng số nghịch đảo xác suất kiểm duyệt", "NCP": "tham số phi trung tâm",
    "RMST": "thời gian trung bình chưa có biến cố",
    "IRLS": "bình phương tối thiểu lặp có trọng số", "SUCRA": "diện tích dưới đường cong xếp hạng tích luỹ",
    "PICO": "người bệnh, can thiệp, so sánh, kết cục", "PCC": "quần thể, khái niệm, bối cảnh",
    "CCA": "diện tích che phủ đã hiệu chỉnh", "AR(1)": "tự hồi quy bậc 1",
    "EN(p0)": "cỡ mẫu trung bình khi tỷ lệ đáp ứng bằng p0",
    "PET(p0)": "xác suất dừng sớm khi tỷ lệ đáp ứng bằng p0",
    "ITT": "phân tích theo ý định điều trị", "DAG": "đồ thị có hướng không chu trình",
    "EPV": "số biến cố trên mỗi tham số", "RCT": "thử nghiệm ngẫu nhiên có đối chứng",
    "IPTW": "trọng số nghịch đảo xác suất điều trị", "ATT": "hiệu ứng điều trị trung bình ở người được điều trị",
    "ATE": "hiệu ứng điều trị trung bình của toàn quần thể", "GLM": "mô hình tuyến tính tổng quát",
    "GEE": "phương trình ước lượng tổng quát", "REML": "hợp lý cực đại có ràng buộc",
    "ANOVA": "phân tích phương sai", "MCID": "chênh lệch nhỏ nhất có ý nghĩa lâm sàng",
    "TSA": "phân tích tuần tự thử nghiệm", "ICER": "tỷ số chi phí–hiệu quả gia tăng",
    "QALY": "năm sống điều chỉnh theo chất lượng", "WTP": "ngưỡng sẵn lòng chi trả",
    "CEAC": "đường cong chấp nhận chi phí–hiệu quả", "NMB": "lợi ích ròng",
    "CFI": "chỉ số phù hợp so sánh", "TLI": "chỉ số Tucker–Lewis", "RMSEA": "căn bậc hai sai số xấp xỉ trung bình",
    "SRMR": "căn bậc hai phần dư bình phương trung bình chuẩn hoá", "AVE": "phương sai trung bình được trích",
    "HTMT": "tỷ số tương quan dị tính–đơn tính", "SNP": "đa hình đơn nucleotide",
    "PLS-SEM": "phương trình cấu trúc bình phương tối thiểu từng phần",
    "RMSE": "căn bậc hai sai số bình phương trung bình", "MAE": "sai số tuyệt đối trung bình",
}
#: lâm sàng, chỉ gồm chữ có một nghĩa trong y văn
NGHIA_LAM_SANG: Dict[str, str] = {
    "NSAID": "thuốc chống viêm không steroid", "SGLT2": "đồng vận chuyển natri–glucose 2",
    "SGLT2i": "thuốc ức chế đồng vận chuyển natri–glucose 2", "GLP-1 RA": "thuốc đồng vận thụ thể GLP-1",
    "DPP-4i": "thuốc ức chế DPP-4", "ACEi": "thuốc ức chế men chuyển angiotensin",
    "ARB": "thuốc chẹn thụ thể angiotensin II", "ARNI": "thuốc ức chế kép thụ thể angiotensin và neprilysin",
    "SSRI": "thuốc ức chế tái thu hồi serotonin chọn lọc", "ĐTĐ": "đái tháo đường",
    "BMI": "chỉ số khối cơ thể", "eGFR": "mức lọc cầu thận ước tính", "UACR": "tỷ số albumin/creatinin niệu",
    "AST": "aspartat aminotransferase", "ALT": "alanin aminotransferase", "ULN": "giới hạn trên của bình thường",
    "LVEF": "phân suất tống máu thất trái", "NYHA": "phân độ chức năng của Hội Tim New York",
    "ESC": "Hội Tim mạch châu Âu", "ACC/AHA": "Trường môn Tim mạch Hoa Kỳ và Hội Tim mạch Hoa Kỳ",
    "NAFLD": "bệnh gan nhiễm mỡ không do rượu",
    "DDD": "liều xác định hằng ngày", "ATC": "phân loại giải phẫu, điều trị, hoá học",
    "real-time PCR": "phản ứng chuỗi polymerase thời gian thực", "PCR": "phản ứng chuỗi polymerase",
}
#: chữ có hơn một nghĩa: (nghĩa, cụm phải có sẵn trong bài). «PPI» còn là sự tham gia của người bệnh và công chúng, «MI»
#: còn là nhồi máu cơ tim, «THA» còn là thay khớp háng: bài không có cụm ấy thì không giải nghĩa thay người viết
NGHIA_KHI_CO: Dict[str, Tuple[str, str]] = {
    "PPI": ("thuốc ức chế bơm proton", "bơm proton"), "THA": ("tăng huyết áp", "tăng huyết áp"),
    "MI": ("gán đa trị", "gán đa trị"),
    "NOME": ("không có sai số đo ở mối liên quan giữa biến công cụ và phơi nhiễm", "biến công cụ"),
    "InSIDE": ("độ mạnh của biến công cụ độc lập với hiệu ứng trực tiếp", "biến công cụ"),
}
#: tóm tắt tiếng Anh
NGHIA_ANH: Dict[str, str] = {
    "CI": "confidence interval", "OR": "odds ratio", "RR": "risk ratio", "HR": "hazard ratio",
    "PR": "prevalence ratio", "RD": "risk difference", "MD": "mean difference", "SD": "standard deviation",
    "SMD": "standardised mean difference", "IQR": "interquartile range", "NNT": "number needed to treat",
    "NNH": "number needed to harm", "AUC": "area under the curve", "ICC": "intraclass correlation coefficient",
}
#: không cần giải nghĩa: chuẩn báo cáo, tổ chức và nguồn dữ liệu, tên riêng quen dùng, đơn vị đo
_QUEN = frozenset(
    "AI AMSTAR ACCORD CARE CENT CHART CHEERS CONSORT COREQ COSMIN CRD CROSS GRADE GRAMMS GRIPP2 GRRAS ICMJE ISPOR "
    "MOOSE PRIOR PRISMA PROBAST QUADAS RECORD ROBINS SAGER SANRA SPENT SPIRIT SQUIRE SRQR STARD STREGA STROBE TARGET "
    "TREND TRIPOD RoB StaRI TIDieR "
    "CENTRAL CINAHL DOI EMBASE ICD ICTRP LILACS MEDLINE NCT PMID PROSPERO WHO WMA FDA EMA BHYT BYT "
    "ADN ARN COVID DNA HIV RNA ROC SMS IBM SPSS SAS STATA HbA1c IU UI MeSH PubMed REDCap CRediT EQ VN USD VNĐ AND NOT "
    "EBM BMJ JAMA JBI OSF ROBIS MASS UK BCG EDTA".split())
#: ký hiệu tự nó là tên: chữ số La Mã, số thứ tự bảng và mã ICD-10, mã ATC, trình tự thử nghiệm, gen CYP, họ người
_TEN_RIENG = re.compile(r"[IVXLC]+|[A-Z]{1,2}\d[\d.]*|[A-Z]\d\d[A-Z]{1,2}\d{0,2}|[AB]{2,}|CYP\w+|Mc[A-Z][a-z]+")
_CHU_GIAI = "*Chữ viết tắt: "
_CHU_GIAI_BO_SUNG = "Chữ viết tắt trong các bảng và hình của phần này: "
#: dòng không phải lời văn của bài
_KHONG_LOI_VAN = re.compile(r"^\s*(?:#|\||!\[|---|\*\*(?:Hình|Bảng) |\*(?:Bảng|Hình|Chữ viết tắt|Số ở mỗi hàng)\b|"
                            r"\[\d+\] )")
#: câu tìm của tổng quan: «OR», «AND» là toán tử
_CAU_TIM = re.compile(r"\[(?:tiab|mesh|mh|pt|tw|majr)\b|/exp\b|\bADJ\d?\b", re.I)
_NHAN_DAU = re.compile(r"^\s*\*{1,2}[^*\n]+?:\*{1,2}")
_CHE = re.compile(r"«[^»\n]*»|`[^`\n]*`|https?://\S+|\[\d[\d,; –-]*\]")
_KHO = re.compile(r"(?<![\w./+«-])(?:[A-ZĐ][A-ZĐ0-9]{1,7}|[A-Z][A-Z0-9]{1,6}[a-z]|[a-z][A-Z]{2,5}|"
                  r"[A-Z][a-z][A-Z]\w{1,4})(?![\w+/−]|-\w|\.\w)")


def _mau(vt: str) -> "re.Pattern[str]":
    return re.compile(rf"(?<![\w./+«-]){re.escape(vt)}(?![\w+/−]|-\w|\.\w)")


def tu_dien(sach: str, khai: Any = None) -> Dict[str, str]:
    """Từ điển của một bài: phần của hệ, thêm và thay bằng phần người viết khai; nghĩa «-» là tên riêng."""
    ra = {**NGHIA, **NGHIA_LAM_SANG, **{k: v for k, (v, can) in NGHIA_KHI_CO.items() if can in sach.casefold()}}
    if re.search(r"tương quan nội cụm", sach, re.I) and not re.search(r"tương quan nội lớp", sach, re.I):
        ra["ICC"] = "hệ số tương quan nội cụm"
    if isinstance(khai, Mapping):
        ra.update({str(k).strip(): " ".join(str(v).split()) for k, v in khai.items() if str(k).strip()})
    return ra


# ───────────────────────────── lần nhắc đầu ─────────────────────────────
#: «pilot/feasibility RCT», «real-time PCR»: chữ viết tắt nằm trong một cụm tiếng Anh, chèn tiếng Việt vào là hỏng cụm
_CUM_ANH = re.compile(r"(?<![^\W\d_])[a-z]+(?:[-/][a-z]+)+ $")


def _da_neu(truoc: str, sau: str, nghia: str) -> bool:
    """Chữ viết tắt ở đây đã có nghĩa: «kế hoạch phân tích thống kê (SAP)», «Hiệu số trung bình thô: MD = …», «OR (tỷ số
    chênh)»."""
    if re.search(r"[^\W\d_]{2,} \((?:[^()]*, )?$", truoc) and re.match(r"[),;]", sau):
        return True
    cau = re.split(r"[.;] ", truoc)[-1].casefold()
    return nghia.casefold() in cau or sau.casefold().startswith(f" ({nghia.casefold()}")


def _thay(d: str, a: int, b: int, dau: int, vt: str, nghia: str) -> str:
    truoc, sau = d[:a], d[b:]
    if _da_neu(truoc, sau, nghia):
        return d
    tu, tn = truoc.casefold().split(), nghia.casefold().split()
    trung = next((k for k in range(len(tn) - 1, 0, -1) if tu[-k:] == tn[:k]), 0)
    nghia = " ".join(nghia.split()[trung:])  # «phân độ NYHA», «chỉ số BMI»: không nhắc lại chữ đứng ngay trước
    if not trung and (not truoc[dau:].strip(" *") or re.search(r"[.!?] $", truoc)):  # tiêu đề đậm: «**VIF cho …**»
        nghia = CTB.hoa_dau(nghia)
    if truoc.count("(") > truoc.count(")"):  # đang ở trong ngoặc đơn: dùng ngoặc vuông
        return f"{truoc}{nghia} [{vt}]{sau}"
    if sau.startswith(" ("):  # «OR (KTC 95%)»: không để hai ngoặc đơn liền nhau
        return f"{truoc}{nghia} ({vt}; {sau[2:]}"
    return f"{truoc}{nghia} ({vt}){sau}"


def giai_nghia(chu: str, td: Mapping[str, str]) -> str:
    """Thêm nghĩa vào lần nhắc đầu ở lời văn của từng chữ viết tắt trong `td`; gọi riêng cho Tóm tắt và thân bài."""
    con = {k: v for k, v in td.items() if v and v != "-"}
    ra = []
    for d in chu.split("\n"):
        if _KHONG_LOI_VAN.match(d) or _CAU_TIM.search(d):
            ra.append(d)
            continue
        m = _NHAN_DAU.match(d)
        dau, che = m.end() if m else 0, [x.span() for x in _CHE.finditer(d)]
        for vt in [k for k in con if k in d]:
            # mỗi lần chèn làm dời vị trí nên tìm lại trên dòng hiện tại
            x = next((x for x in _mau(vt).finditer(d, dau) if not any(i <= x.start() < j for i, j in che)
                      and not _CUM_ANH.search(d[:x.start()])), None)
            if x:
                d = _thay(d, x.start(), x.end(), dau, vt, con.pop(vt))
                che = [y.span() for y in _CHE.finditer(d)]
        ra.append(d)
    return "\n".join(ra)


def thu_lai(chu: str, td: Mapping[str, str] = NGHIA) -> str:
    """Ngược của `giai_nghia` và `chu_giai_bang`: phép chấm chuẩn báo cáo đọc đúng câu bộ sinh đã viết («KTC 95% 1,08–
    2,55»), không đọc chữ «95%» của nhãn thành một con số kết quả, không nhận dòng chú giải là lời báo cáo."""
    chu = "\n".join(d for d in chu.split("\n") if not d.startswith((_CHU_GIAI, _CHU_GIAI_BO_SUNG)))
    for vt, nghia in td.items():
        if f"({vt}" in chu or f"[{vt}]" in chu:
            n, v = re.escape(nghia), re.escape(vt)
            chu = re.sub(rf"(?i:{n}) \({v}; ", f"{vt} (", chu)
            chu = re.sub(rf"(?i:{n}) (?:\({v}\)|\[{v}\])", vt, chu)
    return chu


# ───────────────────────────── bảng ─────────────────────────────
#: cột hệ số của mô hình tuyến tính. β không vào `NGHIA`: ở bài PLS-SEM hay ngẫu nhiên Mendel nó là thứ khác
#: chỉ bảng hệ số của mô hình (cột đầu «Biến»); bảng đường dẫn của mô hình cấu trúc cũng có cột β nhưng nghĩa khác
_COT_BETA = re.compile(r"^\|\s*Biến\s*\|(?:\s*Mức nêu trước[^|\n]*\|\s*Mức nêu sau[^|\n]*\|)?\s*β\s*\|", re.M)
GIAI_BETA = ("β: hệ số hồi quy, tức chênh lệch trung bình của kết cục giữa hai mức (biến phân loại) hoặc khi biến tăng "
             "một đơn vị (biến định lượng)")


def _dong_chu_giai(bang: str, td: Mapping[str, str]) -> str:
    """«KTC: khoảng tin cậy; …» cho chữ viết tắt trong `bang` mà chỗ đó chưa tự nêu nghĩa («Tỷ số chênh (OR) thô»)."""
    bang = _CHE.sub(" ", bang)
    co = sorted((k for k, v in td.items() if v and v != "-" and _mau(k).search(bang)
                 and f"{v} ({k})".casefold() not in bang.casefold()), key=str.casefold)
    return "; ".join([*(f"{k}: {td[k]}" for k in co), *([GIAI_BETA] if _COT_BETA.search(bang) else [])])


def chu_giai_bang(chinh: str, bo_sung: str, td: Mapping[str, str]) -> Tuple[str, str]:
    """(phần chính, phần bổ sung): mỗi bảng, mỗi hình của phần chính một dòng chú giải ngay dưới bảng, dưới tên hình;
    phần Kết quả bổ sung một dòng ở đầu cho mọi bảng và hình của phần đó."""
    ra: List[str] = []
    dong = chinh.split("\n")
    for i, d in enumerate(dong):
        ra.append(d)
        if d.startswith("**Hình ") and (giai := _dong_chu_giai(d, td)):
            ra += ["", f"{_CHU_GIAI}{giai}.*  "]
        if d.startswith("|") and not (i + 1 < len(dong) and dong[i + 1].startswith("|")):
            k = i
            while k and dong[k - 1].startswith("|"):
                k -= 1
            giai = _dong_chu_giai("\n".join(dong[k:i + 1]), td)
            if giai:
                ra += ["", f"{_CHU_GIAI}{giai}.*  "]
                if i + 1 < len(dong) and not dong[i + 1].strip() and i + 2 < len(dong) and dong[i + 2].startswith("*") \
                        and not dong[i + 2].startswith(("**", "*Bảng ")):
                    dong[i + 1] = "\0"  # chú thích có sẵn của bảng đứng liền dòng chú giải
    chinh = "\n".join(x for x in ra if x != "\0")
    m = re.search(r"^## KẾT QUẢ BỔ SUNG[^\n]*\n", bo_sung, re.M)
    if m:
        het = bo_sung.find("\n## ", m.end())
        khoi = bo_sung[m.end():het if het >= 0 else len(bo_sung)]
        giai = _dong_chu_giai("\n".join(d for d in khoi.split("\n") if d.startswith(("|", "**Hình "))), td)
        if giai:
            bo_sung = f"{bo_sung[:m.end()]}\n{_CHU_GIAI_BO_SUNG}{giai}.  \n{bo_sung[m.end():]}"
    return chinh, bo_sung


# ───────────────────────────── phần người viết phải khai ─────────────────────────────
def chua_giai_nghia(chu: str, td: Mapping[str, str]) -> List[str]:
    """Chữ viết tắt không có trong từ điển và không chỗ nào trong bài giải nghĩa, theo thứ tự gặp."""
    van = "\n".join(d for d in chu.split("\n") if not re.match(r"^(?:!\[|\[\d+\] )", d) and not _CAU_TIM.search(d))
    van = _CHE.sub(" ", van)
    for k in (k for k in td if not k.isalnum()):  # «GLP-1 RA», «AR(1)»: cả cụm là một chữ viết tắt
        van = van.replace(k, " ")
    ra = []
    for w in dict.fromkeys(m[0] for m in _KHO.finditer(van)):
        if w in td or w in _QUEN or _TEN_RIENG.fullmatch(w):
            continue
        v = re.escape(w)
        if not re.search(rf"[^\W\d_]{{2,}} \((?:[^()\n]*, )?{v}[),;=]|(?<!\w){v} \([^()\d\n]{{6,}}\)", van):
            ra.append(w)
    return ra
