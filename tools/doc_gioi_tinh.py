#!/usr/bin/env python3
"""Đọc VAI của chữ chỉ giới tính trong một câu — 27/12/2026.

Một câu có chữ «giới», «nam», «nữ» chưa chắc nói về phân tích theo giới tính. Cùng chữ đó có thể là biến hiệu chỉnh,
biến ghép cặp, biến phân tầng lúc phân bổ ngẫu nhiên, đặc điểm nền của hai nhóm, ngưỡng xét nghiệm, hay một phần của tên
riêng («phía Nam», «nữ hộ sinh»). Bản đầu của SAGER 2016 chỉ dò chữ, nên đề tài chỉ hiệu chỉnh theo giới tính bị kéo vào
chuẩn, còn đề tài viết «so sánh giữa bệnh nhân nam và bệnh nhân nữ» thì lọt; câu «đã hiệu chỉnh tuổi, giới (định trước)»
làm mục «phân tích theo giới tính định trước hay thăm dò» đạt dù bài không có phân tích nào.

Mọi chỗ cần biết vai của chữ giới tính đọc qua đây:

  · `che_ten_rieng`         che tên riêng, tên nghề, giới tính của người không phải người tham gia;
  · `che_vai_khac`          che thêm chữ giới tính giữ vai khác vai phân tích;
  · `che_phu_dinh`          che thêm chữ giới tính trong lời nói KHÔNG phân tích;
  · `phan_tich_theo_gioi`   đề tài có tự nêu phân tích, so sánh theo giới tính không (điều kiện bật SAGER 2016);
  · `ve_phan_nhom_gioi`     vế nào của một dòng kế hoạch định trước phân nhóm theo giới tính.

Văn bản sau khi che dài đúng như cũ, nên vị trí lần khớp và số dòng của bằng chứng không đổi. Đọc bằng luật, không hiểu
nghĩa: câu lạ vẫn có thể đọc sai, vì vậy K17, K18 in kèm phần phải để người đọc xét. Cần bác sĩ kiểm chứng.
"""

from __future__ import annotations

import functools
import re
import sys
from pathlib import Path
from typing import Callable, Dict, Iterable, Iterator, List, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent))

_C = re.IGNORECASE | re.MULTILINE

# ───────────────────────────────────────── chữ chỉ giới tính ─────────────────────────────────────────
#: trong một câu hoặc một vế ngăn bằng «;», không sang ô bảng khác; dấu chấm giữa số («1.200») và dấu chấm phẩy trong
#: ngoặc («(OR = 1,4; 95% CI 1,1–1,8)») không phải chỗ ngắt
CAU = r"(?:[^.;|\n]|\.(?=\S)|;(?=[^()\n]*\)))"


def cau_co(*mau: str, tru: str = "") -> str:
    """Biểu thức nhận MỘT câu (hoặc một vế ngăn bằng «;», một ô bảng) chứa đủ mọi mẫu, thứ tự bất kỳ; câu có `tru` thì
    bỏ qua."""
    dau = r"(?:^(?!\s*\|)|(?<=[.;|!?]\s))" + (f"(?!{CAU}*?(?:{tru}))" if tru else "")
    return dau + "".join(f"(?={CAU}*?(?:{m}))" for m in mau[:-1]) + f"{CAU}*?(?:{mau[-1]})"


#: khái niệm giới tính hoặc giới; «thế giới», «ranh giới», «giới hạn», «giới thiệu» là chữ khác
GIOI_TINH = (r"(?<!thế )(?<!ranh )(?<!biên )(?<![\w-])giới(?: tính)?(?![\w-]| (?:hạn|thiệu|chức|chuyên môn|khoa học))|"
             r"(?<![\w-])(?:sex|gender)(?![\w-])")
NAM, NU = r"(?<!việt )(?<!miền )(?<![\w-])nam(?: giới)?(?![\w-])", r"(?<![\w-])(?:phụ )?nữ(?: giới)?(?![\w-])"
#: hai giới được nêu cạnh nhau trong cùng câu, hoặc chữ «giới tính»/«giới»
HAI_GIOI = (GIOI_TINH + f"|{NAM}{CAU}{{0,120}}?{NU}|{NU}{CAU}{{0,120}}?{NAM}|"
            r"(?<![\w-])(?:males? and females?|females? and males?|men and women|women and men)(?![\w-])")
_G = f"(?:{GIOI_TINH})"
#: danh từ đứng trước chữ nam, nữ: «nhóm nam», «người bệnh nữ», «giới nữ»
_DANH_TU = (r"(?:(?:các |những )?(?:phân nhóm|nhóm|người bệnh|bệnh nhân|người tham gia|đối tượng|người|giới tính|giới|"
            r"trẻ|học sinh|sinh viên|nhân viên) )*")
_NAM1, _NU1 = f"(?:{_DANH_TU}{NAM})", f"(?:{_DANH_TU}{NU})"


def cap_nam_nu(noi: str, dan: str = "") -> str:
    """Biểu thức cặp nam–nữ theo cả hai chiều; `noi`: chữ nối hai giới, `dan`: chữ đứng ngay trước giới thứ hai."""
    giua = rf"\s*(?:{noi})\s*{dan}"
    return f"(?:{_NAM1}{giua}{_NU1}|{_NU1}{giua}{_NAM1})"


#: «nam và nữ», «nam với ở nữ», «nam, riêng cho nữ», «bệnh nhân nữ và bệnh nhân nam»
CAP = cap_nam_nu(r"và|với|so với|hay|hoặc|lẫn|/|,|–|-", r"(?:(?:riêng )?(?:ở|cho|của|trong|với) )?")

# ───────────────────────────────────────── che chữ giữ vai khác ─────────────────────────────────────────
_CHU = re.compile(rf"{_G}(?:\s*\((?=[^()\n]*(?:nam|nữ))[^()\n]{{0,60}}\))?|{NAM}|{NU}", re.IGNORECASE)
_CO_CHU = re.compile(r"giới|nam|nữ|sex|gender", re.IGNORECASE)
_CHE = "·"
#: người làm nghiên cứu hoặc điều trị, không phải người tham gia
_NGUOI_KHAC = (r"(?:bác sĩ (?:điều trị|khám|kê đơn|phẫu thuật|đọc)|nhân viên (?:thu thập|phỏng vấn|nghiên cứu)|"
               r"nghiên cứu viên|điều tra viên|phỏng vấn viên|người (?:phỏng vấn|thu thập|điều trị|đọc|đánh giá))")
_TEN_NGHE = re.compile(
    rf"nữ hộ sinh|(?:hội(?: liên hiệp)?|bệnh viện|báo|ngày(?: quốc tế)?|nhà xuất bản|trung tâm) phụ nữ|"
    rf"(?<![\w-])nam (?:khoa|học(?! sinh| viên))|(?:cùng|khác|đồng) {_G}|"
    rf"{_NGUOI_KHAC}(?: số liệu| dữ liệu)? (?:gồm|bao gồm|là|có)[^.;|\n]{{0,40}}|"
    rf"{_G} (?:của )?(?:các )?{_NGUOI_KHAC}[^.;,|\n]{{0,30}}?(?:\([^()\n]{{0,40}}\)|"
    r"(?=[.;,|\n]|$| (?:được|là|không|có|sẽ)(?![\w-])))", _C)
_PHIA_NAM = frozenset({"phía", "miền", "vùng", "bờ", "cực", "việt", "đông", "tây"})
#: chữ thường được viết hoa ở đầu câu, đầu ô: «Giới Nam», «Nhóm Nam» vẫn là nam giới
_DAU_CAU = frozenset({"giới", "tính", "nhóm", "người", "số", "tỷ", "tỉ", "lệ", "ở", "cho", "của", "trong", "với", "và",
                      "theo", "là", "các", "hay", "hoặc", "giữa", "riêng", "chỉ", "cả"})
_SAU_NAM = frozenset({"Á", "Bộ", "Định", "Phi", "Mỹ", "Trung", "Kinh", "Tư", "Cực", "Đàn", "Từ", "Cần", "Ninh", "Hải",
                      "Sơn", "Úc", "Hàn", "Đông", "Tây"})


def _ten_rieng(van: str) -> Iterator[Tuple[int, int]]:
    """Vị trí chữ «Nam» viết hoa thuộc tên riêng: «phía Nam», «Quảng Nam», «Nam Định», «BS. Nam»."""
    for m in re.finditer(r"(?<![\w-])Nam(?![\w-])", van):
        truoc = re.search(r"(?:(\w+)|(?:BS|ThS|TS|PGS|GS|CN|ĐD|DS)(\.))\s$", van[max(0, m.start() - 24):m.start()])
        sau = re.match(r"\s(\w+)", van[m.end():m.end() + 16])
        chu = (truoc[1] or "") if truoc else ""
        if (truoc and truoc[2]) or chu.lower() in _PHIA_NAM or (sau and sau[1] in _SAU_NAM) or \
                (chu[:1].isupper() and chu.lower() not in _DAU_CAU):
            yield m.span()


def _thay(van: str, vung: Iterable[Tuple[int, int]]) -> str:
    """Thay chữ chỉ giới tính nằm trong các vùng bằng dấu che, giữ nguyên độ dài."""
    ky_tu = list(van)
    for dau, cuoi in vung:
        for m in _CHU.finditer(van, dau, cuoi):
            ky_tu[m.start():m.end()] = _CHE * (m.end() - m.start())
    return "".join(ky_tu)


@functools.lru_cache(maxsize=4096)
def che_ten_rieng(van: str) -> str:
    """Che chữ nam, nữ, giới của tên riêng, tên nghề và của người không tham gia nghiên cứu."""
    if not _CO_CHU.search(van):
        return van
    return _thay(van, [*_ten_rieng(van), *(m.span() for m in _TEN_NGHE.finditer(van))])


_HAI_NHOM = r"(?:hai|các|ba|\d) (?:nhóm|nhánh)(?! (?:nam|nữ|giới))"
#: hết danh sách của một vai: sang vế mới, hoặc gặp chữ dẫn tới từng giới («…, hiệu quả ở nam và ở nữ»)
_HET_DS = (
    rf"[.;|\n]|(?<![\w-])(?:được|rồi|sau đó|đồng thời|nhưng|còn|trong khi|để|nhằm|thì|khi|nếu|trong đó|riêng|tách|ở|"
    rf"theo từng|(?:hai|từng|mỗi) giới|số hạng|tương tác|giữa(?! {_HAI_NHOM}))(?![\w-])|"
    r"(?:,| và| rồi) (?:so sánh|ước lượng|phân tích|trình bày|báo cáo|kiểm định|mô tả|đánh giá|phân nhóm|nhóm nhỏ|"
    r"hiệu quả|kết quả|mối liên quan|khác biệt|tỷ (?:lệ|số|suất)|hiệu (?:số|năng|ứng))(?![\w-])")
#: danh sách của một vai, tính từ chữ mở vai
_DS = rf"(?: (?:được |sẽ )*(?:thực hiện|tiến hành|làm|tính)(?! riêng))?(?:(?!{_HET_DS})[^\n]){{0,200}}"
_MAU = r"(?:mẫu|đối tượng|người (?:bệnh|tham gia)|bệnh nhân|quần thể|dân số)"
_NGUONG = (r"(?:[<>≤≥]\s?|dưới |trên |từ |ít nhất |tối thiểu )\d+(?:[.,]\d+)?\s?(?:g/d?L|mg/(?:g|mmol|dL)|[mµμu]mol/L|"
           r"cm|mL/phút\S*|mmHg|kg\S*|[np]g/m?L|I?U/L|ms|giây)(?![\w-])")
#: hai nhóm người được so với nhau để xét sai lệch chọn mẫu: người từ chối với người tham gia, mẫu với quần thể đích
_NHOM_NGUOI = r"(?:những |các )?(?:người|nhóm|bệnh nhân|đối tượng|trường hợp|hồ sơ|phiếu|mẫu|quần thể|toàn bộ|tổng thể)"
_VANG_MAT = (r"(?:từ chối|không (?:tham gia|trả lời|đồng ý|hoàn thành|phản hồi)|bị loại|mất (?:theo dõi|dấu|liên lạc)|"
             r"bỏ cuộc|rút lui|thiếu (?:số|dữ) liệu|quần thể|toàn bộ|tổng thể)")
#: mỗi biểu thức là một vai khác vai phân tích; mọi chữ giới tính nằm trong lần khớp đều bị che
_VAI_KHAC: Tuple["re.Pattern[str]", ...] = tuple(re.compile(m, _C) for m in (
    # biến hiệu chỉnh, hiệp biến, yếu tố gây nhiễu
    r"(?:hiệu|điều) chỉnh(?! (?:tác động|hiệu ứng|hiệu quả|(?:đa|nhiều) so sánh|bội|liều|kế hoạch|đề cương|lối sống))"
    + _DS,
    r"(?:hiệp biến|biến kiểm soát|(?:yếu tố|biến(?: số)?|nguồn)(?: có thể| tiềm tàng)*(?: gây)? nhiễu|"
    r"nhiễu (?:tồn dư|còn lại|tiềm tàng)|khống chế(?: nhiễu)?|kiểm soát nhiễu|covariates?|confound\w*|adjust\w*)" + _DS,
    # ghép cặp, gán dữ liệu thiếu, chuẩn hoá theo cơ cấu dân số
    r"(?:ghép (?:cặp|đôi|theo|chứng|cá thể|tần su?ất|tần số|\d ?: ?\d)|bắt cặp|match(?:ed|ing)|(?<![\w-])gán(?![\w-])|"
    r"chuẩn h(?:o[áa]|óa)|standardi[sz]\w*)" + _DS,
    # phân tầng lúc phân bổ ngẫu nhiên, lúc chọn mẫu, hoặc trong mô hình
    r"(?:(?:ngẫu nhiên|phân bổ|(?:chọn|lấy|tuyển|rút) mẫu|mẫu (?:nghiên cứu )?(?:được|sẽ))"
    r"(?:(?!phân tích|kết quả|hiệu quả)[^.;|\n]){0,50}? phân tầng|(?:mô hình|cox|log-?rank|haenszel|kiểm định)"
    r"(?:(?!được|phân tích)[^.;|\n]){0,15}? phân tầng|phân tầng (?:ngẫu nhiên|khi|lúc|mẫu|phân bổ|chọn mẫu))" + _DS,
    # chú thích hình của một yếu tố trong loạt phân tích đơn biến: «phân tích đơn biến: giới nam (OR thô) — tỷ lệ mắc
    # theo giới». Chỉ che đúng khuôn «đơn biến: tên yếu tố — tên biểu đồ»; «phân tích đơn biến theo giới» thì vẫn tính
    rf"(?<![\w-])đơn biến(?::| —) (?:(?!{_HET_DS}|so sánh)[^\n—]){{1,120}} — (?:(?!{_HET_DS}|so sánh)[^\n]){{1,200}}",
    # biến nằm trong mô hình, hoặc được thêm, bỏ khỏi mô hình
    rf"mô hình(?:(?!{_HET_DS})[^\n,]){{0,40}}? (?:gồm|bao gồm|có|chứa|với)(?![\w-])" + _DS,
    rf"(?:thêm|đưa|bổ sung|bỏ|loại)(?:(?!{_HET_DS})[^\n]){{1,120}}? (?:vào|khỏi) (?:cùng |các |một )?mô hình",
    r"(?:thêm|bỏ|loại)(?: các)? biến[^.;|\n]{1,60}",
    # ngưỡng, khoảng tham chiếu, công thức có giới tính
    r"(?:(?:khoảng|giá trị|trị số) (?:tham chiếu|bình thường)|tham chiếu theo|chuẩn (?:tăng trưởng|who)|"
    r"ngưỡng (?:[^\s.;|]+ ){0,3}?(?=theo))" + _DS,
    r"(?:(?:egfr|mức lọc cầu thận|độ thanh thải)[^.;|\n]{0,60}?(?:tính|xác định|quy đổi)|ckd-epi|mdrd|cockcroft\S*|"
    r"công thức|cân nặng lý tưởng|z-?score|bách phân vị|score2\S*|framingham)[^.;|\n]{0,40}? "
    r"(?:theo|từ|gồm|dùng|dựa (?:trên|vào))(?![\w-])" + _DS,
    rf"{_NGUONG}[^.;|\n]{{0,25}}?(?:ở|với|cho|của) (?:{_NAM1}|{_NU1})(?!\s*(?:là|:|\(|chiếm|đạt|có)\s*\d)",
    rf"(?:{_NAM1}|{_NU1})(?: là|:)? {_NGUONG}",
    # cơ cấu của mẫu: «phân bố theo tuổi và giới», «mô tả đặc điểm người bệnh theo giới», «tỷ lệ nữ là 57%»
    r"(?:phân bố|cơ cấu|thành phần)(?:,? (?:của|về|theo|mẫu|đối tượng|người|bệnh|nhân|tham gia|nghiên cứu|quần thể|"
    rf"dân số|các|nhóm|tuổi|và|từng|hai|mỗi))* (?:{_G}|{CAP}|{NAM}|{NU})",
    rf"(?:^\W*|[.;:|]\s*|mô tả |trình bày |thống kê |khảo sát )(?:các )?đặc điểm (?:chung )?(?:của )?(?:các )?{_MAU}"
    r"[^.;|\n]{0,30}? theo" + _DS,
    rf"(?:t[ỷỉ] lệ|số(?: lượng)?) {_MAU}(?: nghiên cứu)? theo" + _DS,
    r"(?:t[ỷỉ] (?:lệ|số)|số(?: lượng)?|phần trăm)(?: người bệnh| bệnh nhân| người| đối tượng)? "
    rf"(?:{NAM}\s*(?:/|:|và|so với|trên)\s*{NU}|(?:{_G} )?(?:{NAM}|{NU}))(?=\s*(?:$|[.,;:|()/]|là |chiếm |trong |"
    r"ở (?:hai|nhóm|nhánh|mẫu)|giữa |cao |thấp |quá |khoảng |tương ))",
    rf"(?:{NAM}|{NU}) chiếm",
    # đặc điểm nền, hai nhóm so với nhau về giới tính
    rf"đặc điểm (?:nền|chung|ban đầu|nhân khẩu|dân số|(?:của )?{_MAU})[^.;|\n:(]{{0,40}}?(?::|\(| gồm| như)" + _DS,
    rf"(?:{_HAI_NHOM}|nhóm (?:bệnh|chứng|can thiệp|phơi nhiễm)|tương đồng|cân bằng|đồng nhất)[^.;|\n]{{0,80}}? về "
    rf"(?:(?!theo |{_HET_DS})[^\n]){{1,160}}",
    rf"(?:về|so sánh) (?:(?!theo |giữa |ở |riêng )[^.;|\n]){{1,120}}? giữa {_HAI_NHOM}",
    # người từ chối, mất theo dõi, bị loại so với người tham gia theo tuổi, giới
    rf"so sánh [^.;|\n]{{0,40}}?{_NHOM_NGUOI}(?=[^.;|\n]{{0,100}}?{_VANG_MAT})[^.;|\n]{{0,60}}? (?:với|và) "
    rf"(?!{_NAM1}|{_NU1}){_NHOM_NGUOI}[^.;|\n]{{0,60}}? (?:theo|về)(?![\w-])" + _DS,
    rf"{_NHOM_NGUOI} [^.;|\n]{{0,30}}?{_VANG_MAT}[^.;|\n]{{0,30}}? so (?:sánh )?với {_NHOM_NGUOI}[^.;|\n]{{0,60}}? "
    r"(?:theo|về)(?![\w-])" + _DS,
    # quần thể đích: «nam và nữ từ 18 tuổi»; chữ thay thế của ảnh không phải câu văn
    cap_nam_nu(r"và|lẫn|hoặc|hay|,") + r"(?=,? (?:từ|trên|dưới|≥|>|đủ|trưởng thành|trong độ tuổi|\d))",
    r"!\[[^\n]*\](?=\()",
))
#: «120 nam (60,0%) và 80 nữ (40,0%)»: hai tỷ lệ cộng lại bằng 100% là cơ cấu mẫu, không phải kết quả của từng giới
_MOT_GIOI_PT = rf"(?<![/\d.,])\d+ {_DANH_TU}(?:{NAM}|{NU})\s*\((\d+(?:[.,]\d+)?) ?%\)"
_CO_CAU = re.compile(rf"{_MOT_GIOI_PT}[^.;|\n]{{1,20}}?{_MOT_GIOI_PT}", _C)
#: vị ngữ nêu vai khác: «giới, tuổi và BMI là đặc điểm nền», «giới tính chỉ dùng để hiệu chỉnh», «nam và nữ chỉ được
#: mô tả ở Bảng 1»
_KHONG_PHAI_MUC = (r"(?!(?:chỉ|đều|cũng|sẽ|vẫn|được|là|không|chưa|mô tả|dùng|đưa|để|theo|ở|cho|giữa|riêng|so sánh)"
                   r"(?![\w-]))")
_MUC = rf"{_KHONG_PHAI_MUC}[^\s,;.|()]+(?: {_KHONG_PHAI_MUC}[^\s,;.|()]+){{0,3}}(?: \([^()\n]*\))?"
_VI_NGU = re.compile(
    rf"(?:(?:,| và| hay| hoặc|/)\s*{_MUC})*(?: (?:chỉ|đều|cũng|sẽ|vẫn))*"
    r"(?: (?:được|là|dùng|đưa|thuộc|nằm|giữ|có|xem|coi|vào)(?![\w-])"
    r"(?:(?!phân nhóm|nhóm nhỏ|so sánh|tương tác|riêng|phân tích|ước lượng|trình bày|khác)[^.;|\n]){0,50}?"
    r"(?:hiệu chỉnh|hiệp biến|nhiễu|mô hình|đặc điểm|ghép|cân bằng|phân tầng|mô tả)| chỉ (?:để )?mô tả| phân bố)", _C)
#: chữ giới tính do một giới từ dẫn («kết quả theo tuổi và giới») thì không phải chủ ngữ của vị ngữ đứng sau
_CO_DAN = re.compile(r"(?<![\w-])(?:theo|từng|giữa|riêng|cho|ở|của|về|với|so sánh|nhóm)\s+"
                     r"(?:[^,;.|:\n]{1,40}(?:,| và| hay)\s*)*$", re.IGNORECASE)


def _chu_ngu_vai_khac(van: str) -> Iterator[Tuple[int, int]]:
    for m in _CHU.finditer(van):
        if _VI_NGU.match(van, m.end()) and not _CO_DAN.search(van, max(0, m.start() - 160), m.start()):
            yield m.span()


def _co_cau_mau(van: str) -> Iterator[Tuple[int, int]]:
    for m in _CO_CAU.finditer(van):
        if abs(sum(float(x.replace(",", ".")) for x in m.groups()) - 100) < 0.25:
            yield m.span()


@functools.lru_cache(maxsize=4096)
def che_vai_khac(van: str) -> str:
    """Che chữ chỉ giới tính không giữ vai phân tích: tên riêng, biến hiệu chỉnh, ghép cặp, phân tầng khi phân bổ, đặc
    điểm nền, ngưỡng xét nghiệm. Vai chỉ phủ tới hết danh sách của nó: ở «mô hình hiệu chỉnh theo tuổi và giới, hiệu quả
    ở nam và ở nữ được ước lượng riêng», chỉ chữ «giới» bị che."""
    van = che_ten_rieng(van)
    if not _CO_CHU.search(van):
        return van
    return _thay(van, [*(m.span() for bt in _VAI_KHAC for m in bt.finditer(van)), *_chu_ngu_vai_khac(van),
                       *_co_cau_mau(van)])


# ───────────────────────────────────────── lời nói KHÔNG làm ─────────────────────────────────────────
_CO_KIEM_DINH = re.compile(r"(?<![\w-])p\s*[=<>≤≥]|(?<![\w-])(?:KTC|CI)(?![\w-])|khoảng tin cậy", _C)
#: «đái tháo đường (có/không)», «dù có hay không»: giá trị của biến, không phải lời phủ định
_CO_HAY_KHONG = re.compile(r"(?<![\w-])có\s*(?:/|,|và|hoặc|hay)\s*không(?: có)?(?![\w-])", re.IGNORECASE)
_VIEC_PT = (r"(?:phân tích|phân nhóm|nhóm nhỏ|dưới nhóm|so sánh|phân tầng|kiểm định|ước lượng|trình bày|báo cáo|"
            r"công bố|tính|đánh giá|xét|tách|mô tả|khảo sát|khác|chênh|định trước|tương tác|đủ)(?![\w-])")
#: phủ định VIỆC phân tích; «thuốc không kê đơn», «tỷ lệ không tuân thủ theo giới tính» chỉ là tên của thứ được đo.
#: Lời phủ định thôi có hiệu lực khi sang việc khác: «không có phân tích phân nhóm, kết quả theo giới tính …»
_PHU_DINH = re.compile(
    r"(?<![\w-])(?:không|chưa)(?! (?:thấy|ghi nhận|tìm thấy|phát hiện|phụ thuộc|những|chỉ)(?![\w-]))(?:"
    r"(?: (?:hề|được|thể|cần|phải|dự kiến|tiến hành|thực hiện|đặt|có|làm|nêu|nhằm|chủ đích|lập|kế hoạch|việc|phép|một|"
    rf"bất kỳ|kỳ))* {_VIEC_PT}(?:(?!(?:,| nhưng| mà| còn) (?:kết quả|hiệu quả|{_VIEC_PT}))[^.;|\n]){{0,100}}|"
    r"(?: (?!theo |ở |cho |của |giữa |trong )\w+){0,2} | theo (?:từng )?)$", re.IGNORECASE)


def _phu_dinh(van: str) -> Iterator[Tuple[int, int]]:
    """Chữ giới tính trong lời nói không phân tích, không trình bày theo giới tính. «Không có khác biệt giữa nam và nữ
    (p = 0,4)» là kết quả của một phép so sánh đã làm."""
    sach = _CO_HAY_KHONG.sub(lambda m: _CHE * len(m[0]), van)
    for m in _CHU.finditer(van):
        dau = max((x.end() for x in re.finditer(r"[;|\n]|[.!?]\s", van[:m.start()])), default=0)
        if _PHU_DINH.search(sach, dau, m.start()) and not (
                re.search("khác|chênh", van[dau:m.start()], re.I) and _CO_KIEM_DINH.search(van, m.end(), m.end() + 80)):
            yield m.span()


@functools.lru_cache(maxsize=4096)
def che_phu_dinh(van: str) -> str:
    """`che_vai_khac`, thêm chữ giới tính trong lời nói KHÔNG làm: «không trình bày riêng cho nam và cho nữ». Dùng cho
    mục đòi đề tài CÓ làm; mục chấp nhận lời khai «không» (cỡ mẫu không đủ, nghiên cứu trước không tách) thì không."""
    van = che_vai_khac(van)
    return _thay(van, _phu_dinh(van)) if _CO_CHU.search(van) else van


#: tên một phân nhóm chỉ gồm một giới tính, kết cục (nếu có) đứng sau dấu gạch: «nam», «Nữ giới», «nữ — nhập viện».
#: «bác sĩ nam», «nam từ 65 tuổi», «nữ sau mãn kinh» là nhóm khác, số của chúng không phải số của nam hay của nữ
_TEN_MOT_GIOI = re.compile(rf"^\W*(?:\d+\s*[=.:]\s*)?{_DANH_TU}(?:(?P<nam>{NAM})|(?P<nu>{NU}))\s*"
                           r"(?:\(\s*n\s*=[^()]*\)\s*)?(?:[—–:-]\s*(?P<ket_cuc>.*))?$", re.IGNORECASE | re.DOTALL)


def doc_ten_nhom(ten: object) -> Tuple[str, str]:
    """(«nam» hoặc «nữ», kết cục ghi kèm) khi tên phân nhóm chỉ nói một giới tính; tên khác ⇒ hai chuỗi rỗng."""
    m = _TEN_MOT_GIOI.match(che_ten_rieng(str(ten or "").strip()))
    return ("nam" if m["nam"] else "nữ", (m["ket_cuc"] or "").strip()) if m else ("", "")


#: cách che theo tên, cho trường `che` của một yếu tố trong bộ chấm
CHE: Dict[str, Callable[[str], str]] = {"": lambda van: van, "ten_rieng": che_ten_rieng, "vai_khac": che_vai_khac,
                                        "phu_dinh": che_phu_dinh}

# ───────────────────────────────────────── câu nêu phân tích theo giới tính ─────────────────────────────────────────
_NHAN_NHOM = r"(?:phân nhóm|nhóm nhỏ|dưới nhóm|nhóm con|sub-?groups?)"
_VIEC = (r"(?:phân tích|so sánh|khác biệt|phân tầng|tương tác|ước (?:lượng|tính)|trình bày|báo cáo|(?<!giới )tính|"
         r"mô tả|tách|kiểm định|đánh giá|khảo sát|kết quả|hiệu (?:quả|năng)|t[ỷỉ] (?:lệ|suất|số)|số liệu|xu hướng|"
         r"hiện mắc|mới mắc|mô hình|hồi quy|chạy|mức độ|(?<!đặc )điểm|hài lòng|kết cục)")
#: chữ không thể đứng giữa «theo» và chữ giới trong một danh sách biến: «theo tuổi và giới» thì được, «theo kế hoạch …
#: giới» thì không
_KHONG_PHAI_BIEN = (r"(?!(?:ở|cho|của|giữa|được|là|gồm|để|không|chưa|đã|phân bổ|ngẫu nhiên|ý định|đề cương|kế hoạch|"
                    r"sap|hướng dẫn|phương pháp|khuyến cáo|quy trình|dõi|mục tiêu|bài (?:gốc|báo)|"
                    r"nghiên cứu (?:gốc|trước)|tác giả|cộng sự|tài liệu|y văn|sơ đồ|dag)(?![\w-]))")
#: 27/12/2026: dấu hai chấm mở một danh sách mới, chỉ còn thuộc về «theo» khi đứng ngay trước nó là tên chung của biến
#: («theo các yếu tố sau: tuổi, giới»). «Phân tích đa biến theo đúng bài gốc: tuổi, giới, học vấn» kê biến của mô hình
_TU_BIEN = rf"{_KHONG_PHAI_BIEN}[^\s.;|:]+ "
_THEO_GIOI = (rf"(?<![\w-])theo:? (?:(?:{_TU_BIEN}){{0,3}}?(?:yếu tố|biến(?: số)?|đặc điểm|(?:phân )?nhóm|tiêu chí)"
              rf"(?: [^\s.;|:]+){{0,3}}: )?(?:{_TU_BIEN}){{0,12}}?{_G}")
_KHAC = r"(?:so sánh|khác(?: biệt| nhau)?|chênh(?: lệch)?|hiệu số|đối chiếu|tương tác(?! thuốc))"
_GIUA_HAI_GIOI = rf"(?:{CAP}|(?:hai|các) (?:nhóm )?giới(?: tính)?(?![\w-]))"
#: phân nhóm: tuổi, giới · phân tích dưới nhóm: nam và nữ · phân nhóm nam và nữ
_PHAN_NHOM = (rf"{_NHAN_NHOM}(?: {CAP}|(?:(?!không áp dụng|không có|thu thập|ghi nhận)[^.;|\n]){{0,160}}?"
              rf"(?:[:,/(]\s*|(?<![\w-])(?:và|gồm|gồm có|là|theo|theo từng|theo yếu tố)\s+)(?:{_G}|{CAP}))")
_PHAN_TICH = (
    # tỷ lệ hiện mắc theo tuổi và giới
    rf"{_VIEC}[^.;|\n]{{0,80}}?{_THEO_GIOI}",
    rf"{_THEO_GIOI}[^.;|\n]{{0,40}}? được (?:phân tích|so sánh|ước lượng|trình bày|báo cáo|kiểm định)",
    r"(?<![\w-])theo từng giới(?: tính)?(?![\w-])",
    # ước lượng riêng ở nam và ở nữ
    rf"{_VIEC}[^.;|\n]{{0,80}}?(?<![\w-])(?:riêng(?: biệt| rẽ)?|tách(?: biệt| riêng| rời)?)(?: ra)? "
    rf"(?:(?:cho|ở|theo|trên|với|của) )?(?:cả )?(?:(?:hai|từng|mỗi) giới(?: tính)?(?![\w-])|{_G}|{CAP})",
    rf"(?<![\w-])(?:ở|cho|của) {CAP} (?:được |sẽ )*(?:phân tích|ước lượng|tính|trình bày|báo cáo) riêng",
    # tỷ lệ mắc ở nam và ở nữ: chữ dẫn lặp lại là nói từng giới, «ở nam và nữ» chỉ là quần thể
    rf"{_VIEC}[^.;|\n]{{0,80}}?(?<![\w-])(?:"
    + "|".join(rf"{d} " + cap_nam_nu(r"và|,|với|so với", rf"(?:riêng )?{d} ") for d in ("ở", "cho", "của")) + ")",
    # so sánh nam với nữ
    rf"{_KHAC}[^.;|\n]{{0,80}}?(?<![\w-])giữa (?:cả )?{_GIUA_HAI_GIOI}",
    rf"so sánh {_GIUA_HAI_GIOI}",
    r"so sánh[^.;|\n]{0,80}?(?<![\w-])(?:ở|của|trong) " + cap_nam_nu(r"với|so với"),
    rf"(?<![\w-])(?:ở|của|trong) {CAP}(?:(?!không)[^.;|\n]){{0,40}}? so sánh",
    rf"(?:so sánh|khác nhau|khác biệt)(?:(?!(?<![\w-])(?:hai|các|ba|giữa|với|nhóm)(?![\w-]))[^.;|\n]){{0,60}}? "
    rf"(?:ở|của|trong) {CAP}",
    rf"khác (?:biệt|nhau) (?:về|theo) (?:mặt |yếu tố )?{_G}(?![^.;|\n]{{0,30}}giữa {_HAI_NHOM})",
    # tương tác, vai trò của giới tính
    rf"tương tác(?! thuốc)[^.;|\n]{{0,80}}?{_G}|{_G}[^.;|\n]{{0,30}}?tương tác",
    rf"(?:ảnh hưởng|vai trò|tác động) của (?:yếu tố |biến )?{_G}",
    r"(?<![\w-])(?:sex|gender)[\s-]+(?:differences?|disaggregated|stratified|specific analys[ie]s)(?![\w-])",
)
#: câu nêu phân tích, so sánh theo giới tính; bộ chấm dùng lại để dò mục tiêu của đề cương (SAGER B2.4)
MAU_PHAN_TICH = "|".join(f"(?:{m})" for m in (_PHAN_NHOM, *_PHAN_TICH))
_PHAN_NHOM_RE = re.compile(_PHAN_NHOM, _C)
_PHAN_TICH_RE = re.compile("|".join(f"(?:{m})" for m in _PHAN_TICH), _C)
#: số của từng giới kèm giá trị p hoặc khoảng tin cậy: bài đã so sánh dù không gọi tên phép so sánh
_SO_TUNG_GIOI = re.compile(
    "|".join(rf"(?:ở|của|trong) {a}[^.;|\n]*?\d[^.;|\n]*?{b}[^.;|\n]*?\d" for a, b in ((_NAM1, _NU1), (_NU1, _NAM1)))
    + rf"|(?:{NAM}|{NU})[^.;|\n]{{0,80}}?(?<![\w-])hơn (?:so với )?(?:ở )?(?:{_NAM1}|{_NU1})", _C)
#: số người từ chối, rút lui, mất theo dõi ghi theo giới tính là chuyện của dòng người tham gia, chưa phải phân tích
_DONG_NGUOI = re.compile(r"rút (?:lui|khỏi)|mất (?:theo dõi|dấu|liên lạc)|bỏ cuộc|"
                         r"(?:từ chối|không) (?:tham gia|trả lời|phỏng vấn)", re.IGNORECASE)
_DOI_TUONG_PT = re.compile(rf"kết (?:quả|cục)|hiệu quả|ước lượng|liên quan|{CAP}", re.IGNORECASE)
_LAM_SAU = (r"(?:làm|thực hiện|tiến hành|áp dụng|đặt ra|định trước)")
_PHU_DINH_SAU = re.compile(rf"^[^.;|\n]{{0,40}}?(?:[:–—-]\s*|(?<![\w-]))(?:không|chưa) (?:được )?{_LAM_SAU}", re.I)


def _bo_qua(ve: str, m: "re.Match[str]") -> bool:
    """Lần khớp bị câu đứng sau phủ định («… : không thực hiện»), ở thể giả định, nằm cạnh ô còn trống, hoặc chỉ nói số
    người từ chối, rút lui được ghi theo giới tính."""
    import kiem_chuan_de_cuong_theo_muc as K  # noqa: PLC0415 — nạp trễ: mô-đun đó gọi lại tệp này

    sau = ve[m.end():]
    return bool((_DONG_NGUOI.search(ve) and not _DOI_TUONG_PT.search(ve))
                or K._PHU_DINH_SAU.search(sau) or K._GIA_DINH_SAU.search(sau)
                or _PHU_DINH_SAU.search(sau) or K.o_trong_quanh(ve, m.start()))


def tach_ve(dong: str, sach: str) -> List[Tuple[str, str]]:
    """[(vế gốc, vế đã che)] của một dòng: ngắt ở hết câu, dấu chấm phẩy, ô bảng."""
    ra, dau = [], 0
    for m in re.finditer(r"(?<=[.!?])\s+|;(?![^()\n]*\))|\||$", dong):
        if dong[dau:m.start()].strip():
            ra.append((dong[dau:m.start()], sach[dau:m.start()]))
        dau = m.end()
    return ra


#: «**Nhóm nhỏ tiền định:** …»: mọi vế sau nhãn là phân nhóm, tới hết câu đầu; ô bảng «| Phân nhóm | Giới |» cũng vậy
_DONG_NHAN = re.compile(rf"^\W*(?P<n>[^:.;|\n]{{0,80}}?{_NHAN_NHOM}[^:.;|\n]{{0,80}})(?::|\s\|)\W*(?P<nd>.+)$", re.I)


def ve_phan_nhom_gioi(dong: str) -> List[str]:
    """Vế của một dòng kế hoạch định trước phân nhóm theo giới tính; dòng không nói tới, hoặc nói là không làm ⇒ []."""
    dong = re.sub(r"\*\*|__", "", dong)
    m = _DONG_NHAN.match(dong)
    if not m:
        return [goc for goc, v in tach_ve(dong, che_phu_dinh(dong))
                if (k := _PHAN_NHOM_RE.search(v)) and not _bo_qua(v, k)]
    if re.search(r"(?<![\w-])(?:không|chưa|nếu (?:có|cần))(?![\w-])", m["n"], re.I):
        return []
    ra, trong_nhan = [], True
    for goc, v in tach_ve(m["nd"], che_phu_dinh(m["nd"])):
        k = re.search(HAI_GIOI, v, re.IGNORECASE)
        # hết câu đầu, vế sau chỉ còn là phân nhóm khi mở bằng chính chữ giới tính («Tuổi (…). Giới (nam/nữ).»)
        if k and (trong_nhan or k.start() <= 1) and not _bo_qua(v, k):
            ra.append(goc)
        trong_nhan = trong_nhan and not v.rstrip().endswith((".", "!", "?"))
    return ra


@functools.lru_cache(maxsize=64)
def phan_tich_theo_gioi(van: str) -> bool:
    """Đề tài tự nêu phân tích hoặc so sánh theo giới tính ở `van`. Giới tính chỉ để hiệu chỉnh, ghép cặp, phân tầng khi
    phân bổ hay mô tả mẫu thì không; lời nói KHÔNG làm cũng không."""
    import kiem_chuan_de_cuong_theo_muc as K  # noqa: PLC0415 — nạp trễ: mô-đun đó gọi lại tệp này

    for dong in K.phang_hoa_ngat_dong(van).split("\n"):
        sach = che_phu_dinh(dong)
        if not _CO_CHU.search(sach):
            continue
        if ve_phan_nhom_gioi(dong) or any(not _bo_qua(v, m) for _goc, v in tach_ve(dong, sach)
                                          for m in _PHAN_TICH_RE.finditer(v)):
            return True
        if any(_CO_KIEM_DINH.search(c) and not re.search(r"\[\d+", c) and _SO_TUNG_GIOI.search(c)
               for c in re.split(r"(?<=[.!?])\s+|\|", sach)):
            return True
    return False
