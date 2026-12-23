#!/usr/bin/env python3
"""GỢI Ý THIẾT KẾ TỪ TÊN ĐỀ TÀI — lớp gợi ý YẾU và nhận diện loại hình NGOÀI CHUỖI (23/12/2026).

Vì sao có: đo ngày 23/12/2026 trên 60 tên đề tài THẬT rút ngẫu nhiên từ 7 tạp chí y học Việt Nam (OpenAlex, 2022–2026),
máy chỉ đề xuất đúng thiết kế 11/60. Hầu hết tên tiếng Việt không khai thiết kế («Đặc điểm lâm sàng…», «Kết quả phẫu
thuật…», «… và một số yếu tố liên quan») nên không nhóm từ khoá KHAI THIẾT KẾ nào của `run_g1_auto` khớp và rơi về
mặc định «treatment» ⇒ RCT. Đề tài trên động vật, trong ống nghiệm, bào chế, trắc lượng thư mục… cũng bị đề xuất thành
RCT mà không câu nào nói chuỗi G0–G10 không dành cho loại đó.

Hai lớp, cả hai CHỈ GỢI Ý:
  1. `goi_y(ten)` — chỉ dùng khi G0 chưa chốt loại câu hỏi và tên không khai thiết kế. Kết quả luôn đi kèm cờ MƠ HỒ: bác
     sĩ xác nhận hoặc ghim `gate_params.G1.design`. Không khớp mẫu nào ⇒ None, giữ hành vi cũ.
  2. `ngoai_chuoi(ten)` — loại hình chuỗi 8 mã KHÔNG phục vụ: nói tên loại hình, chuẩn báo cáo đúng của nó và hướng đi;
     đề xuất thiết kế của máy trong trường hợp này không có giá trị.

PMID đã tra PubMed ngày 23/12/2026 (tiêu đề khớp): ARRIVE 2.0 32663219 · RIGHT 27893062 · BIBLIO 38102710 ·
SPIRIT-DEFINE 37863491 · CONSORT-DEFINE 37863501 · báo cáo dược động học quần thể 25925797. Loại hình không có chuẩn báo
cáo chuyên biệt đã xác minh thì nói thẳng là chưa có, không gán chuẩn khác cho đủ ô.
"""
from __future__ import annotations

import re
import unicodedata
from typing import Dict, List, Optional

_GACH_RE = re.compile(r"[\u2010-\u2015\u2212]")
# Hai lối đặt dấu thanh cùng một âm tiết («hoá»/«hóa», «thuỷ»/«thủy»…) và hai lối viết i/y hay gặp ở tên đề tài.
_DAU_CU = {"oá": "óa", "oà": "òa", "oả": "ỏa", "oã": "õa", "oạ": "ọa", "oé": "óe", "oè": "òe", "oẻ": "ỏe", "oẽ": "õe",
           "oẹ": "ọe", "uý": "úy", "uỳ": "ùy", "uỷ": "ủy", "uỹ": "ũy", "uỵ": "ụy"}
_DAU_CU_RE = re.compile("(?:" + "|".join(_DAU_CU) + r")(?!\w)")
_CHINH_TA = {"tỉ lệ": "tỷ lệ", "tỉ số": "tỷ số", "kĩ thuật": "kỹ thuật", "kĩ năng": "kỹ năng", "vi rút": "virus"}


def chuan_hoa(ten: str) -> str:
    """Đưa tên đề tài về MỘT dạng để so mẫu: NFC, chữ thường, một loại gạch, một lối đặt dấu, một khoảng trắng."""
    t = _GACH_RE.sub("-", unicodedata.normalize("NFC", str(ten or ""))).lower()
    # Chỉ đổi khi cặp nguyên âm đứng CUỐI âm tiết: «hoá» ⇒ «hóa», còn «ngoài», «đoán» giữ nguyên.
    t = _DAU_CU_RE.sub(lambda m: _DAU_CU[m.group(0)], t)
    for cu, moi in _CHINH_TA.items():
        t = t.replace(cu, moi)
    t = re.sub(r"\s+", " ", t).strip()
    return re.sub(r"^\d{1,3}\. ", "", t)  # số thứ tự bài trong mục lục tạp chí («30. ĐIỀU TRỊ…»)


def _re(*mau: str) -> "re.Pattern[str]":
    """Ghép các mẫu thành một biểu thức có ranh giới từ; mẫu viết trên dạng đã `chuan_hoa`."""
    return re.compile(r"(?<!\w)(?:" + "|".join(chuan_hoa(m) if "\\" not in m and "(" not in m else m for m in mau)
                      + r")(?!\w)")


# ── Loại hình NGOÀI CHUỖI ────────────────────────────────────────────────────────────────────────────────────────────
_NGUOI = _re("bệnh nhân", "người bệnh", "bệnh nhi", "người tình nguyện", "trẻ em", "trẻ", "phụ nữ", "thai phụ",
             "sản phụ", "người cao tuổi", "sinh viên", "học sinh", "nhân viên y tế", "điều dưỡng", "người dân",
             "người trưởng thành", "người lớn", "nam giới", "nông dân", "công nhân", "người lao động", "quân nhân",
             "bộ đội", "giáo viên", "bà mẹ", "người chăm sóc", "người nhà", "khách hàng")
_DONG_VAT = _re("động vật thực nghiệm", "mô hình động vật", "trên động vật", "ở động vật", "chuột", "chuột cống",
                "trên thỏ", "ở thỏ", "thỏ thực nghiệm", "lợn thực nghiệm", "swiss albino", "wistar", "sprague dawley",
                "độc tính cấp", "bán trường diễn")
_ONG_NGHIEM = _re("in vitro", "dòng tế bào", "nuôi cấy tế bào", "độc tính tế bào", "gây độc tế bào",
                  "thành phần hóa học", "dịch chiết", "cao chiết",
                  r"hoạt tính (?:kháng|chống|ức chế|gây độc|bảo vệ)\w*",
                  r"phân lập(?: và)?", "giải trình tự", "docking", "in silico", "cao toàn phần",
                  r"(?:xây dựng|tối ưu hóa|thiết lập|thẩm định) (?:quy trình|phương pháp) .{0,60}(?:pcr|elisa|định "
                  r"lượng|định tính|giải trình tự|nuôi cấy|tách chiết|sắc ký)")
_BAO_CHE = _re("bào chế", "điều chế", "microemulgel", "xây dựng công thức", "độ ổn định của thuốc",
               r"định lượng .{0,80}(?:sắc ký|hplc|lc-ms\S*|quang phổ)", "tiêu chuẩn cơ sở", "quy trình chiết xuất",
               r"(?:tiểu phân|hạt|hệ) nano", r"tổng hợp .{0,40}dẫn (?:chất|xuất)")
_THU_TINH = _re("thụ tinh trong ống nghiệm", "in vitro fertilization", "in vitro fertilisation", "ivf")
_TRAC_LUONG = _re("trắc lượng thư mục", "phân tích thư mục", "bibliometric", "bibliometrics", "scientometric")
_XAY_HUONG_DAN = _re(r"xây dựng (?:\w+ ){0,3}?(?:hướng dẫn|khuyến cáo|phác đồ) (?:\w+ ){0,2}?(?:chẩn đoán|điều trị|"
                     r"thực hành|lâm sàng|dự phòng|xử trí)",
                     r"development of .{0,40}guidelines?")
_DUOC_DONG = _re("dược động học", "population pharmacokinetics?", "pharmacokinetics?")
_TUONG_DUONG = _re("tương đương sinh học", "bioequivalence")
_PHA_I = _re(r"pha (?:i|1)", r"phase (?:i|1)", "tìm liều", "leo thang liều", "liều dung nạp tối đa", "dose[- ]finding",
             "dose escalation")

_LOAI_NGOAI: Dict[str, Dict[str, str]] = {
    "dong_vat": {
        "ten": "nghiên cứu trên động vật thực nghiệm",
        "chuan": "ARRIVE 2.0 (PMID 32663219)",
        "huong": "cần Hội đồng đạo đức động vật và cỡ mẫu theo nhóm/lồng; chuỗi G0–G10 không dựng hồ sơ này",
    },
    "ong_nghiem": {
        "ten": "nghiên cứu phòng thí nghiệm (trong ống nghiệm, tế bào, vi sinh, hoá dược liệu)",
        "chuan": "chưa có chuẩn báo cáo chuyên biệt nào được hệ xác minh",
        "huong": "không có người tham gia thì không đi qua cổng đạo đức người và cỡ mẫu lâm sàng của chuỗi này; nếu đề "
                 "tài có mẫu/dữ liệu người bệnh, khai rõ quần thể ở G0 rồi ghim thiết kế",
    },
    "bao_che": {
        "ten": "nghiên cứu bào chế, kiểm nghiệm",
        "chuan": "chưa có chuẩn báo cáo chuyên biệt nào được hệ xác minh",
        "huong": "ngoài phạm vi chuỗi nghiên cứu trên người",
    },
    "trac_luong_thu_muc": {
        "ten": "phân tích trắc lượng thư mục",
        "chuan": "BIBLIO, bản hướng dẫn sơ bộ (PMID 38102710)",
        "huong": "không phải tổng quan hệ thống (không thẩm định nguy cơ sai lệch, không tổng hợp hiệu quả); muốn đi "
                 "chuỗi này thì đổi thành tổng quan phạm vi hoặc tổng quan hệ thống",
    },
    "xay_dung_huong_dan": {
        "ten": "xây dựng hướng dẫn/khuyến cáo thực hành",
        "chuan": "RIGHT (PMID 27893062); đánh giá chất lượng bằng AGREE II (PMID 20603348)",
        "huong": "cần hội đồng soạn thảo, GRADE Evidence-to-Decision và quản lý xung đột lợi ích; phần tổng quan hệ "
                 "thống hoặc đồng thuận Delphi của nó thì đi được chuỗi này",
    },
    "duoc_dong_hoc": {
        "ten": "nghiên cứu dược động học (gồm dược động học quần thể)",
        "chuan": "hướng dẫn báo cáo dược động học quần thể (PMID 25925797)",
        "huong": "cần mô hình phi tuyến hiệu ứng hỗn hợp và lịch lấy mẫu nồng độ — hệ chưa có bộ tính cỡ mẫu và bộ "
                 "chạy phân tích cho loại này",
    },
    "pha_1_tim_lieu": {
        "ten": "thử nghiệm giai đoạn sớm tìm liều",
        "chuan": "SPIRIT-DEFINE cho đề cương (PMID 37863491), CONSORT-DEFINE cho báo cáo (PMID 37863501)",
        "huong": "thiết kế leo thang liều (3+3, CRM, BOIN…) không tính cỡ mẫu theo lực mẫu; hệ chưa có bộ tính "
                 "cho loại này",
    },
}


def ngoai_chuoi(ten: str) -> Optional[Dict[str, str]]:
    """Loại hình nghiên cứu mà chuỗi G0–G10 không phục vụ, suy từ TÊN đề tài — None khi không thấy dấu hiệu.

    Tổng quan (của các nghiên cứu động vật, ống nghiệm…) vẫn là tổng quan ⇒ không gọi là ngoài chuỗi. Dấu hiệu phòng thí
    nghiệm/bào chế đi cùng quần thể NGƯỜI thì bỏ qua: đó là nghiên cứu trên người dùng kỹ thuật xét nghiệm.
    """
    t = chuan_hoa(ten)
    if _BAO_CAO_CA.search(t) or (_TONG_QUAN.search(t) and not _TRAC_LUONG.search(t)):
        return None
    ma = None
    if _TRAC_LUONG.search(t):
        ma = "trac_luong_thu_muc"
    elif _XAY_HUONG_DAN.search(t):
        ma = "xay_dung_huong_dan"
    elif _DONG_VAT.search(t):
        ma = "dong_vat"
    elif _PHA_I.search(t) and re.search(r"(?<!\w)(?:thử nghiệm|trial|liều)(?!\w)", t):
        ma = "pha_1_tim_lieu"
    elif _DUOC_DONG.search(t) and not _TUONG_DUONG.search(t):
        ma = "duoc_dong_hoc"
    elif not _NGUOI.search(t) and not _THU_TINH.search(t):
        if _BAO_CHE.search(t):
            ma = "bao_che"
        elif _ONG_NGHIEM.search(t):
            ma = "ong_nghiem"
    return {"ma": ma, **_LOAI_NGOAI[ma]} if ma else None


# ── Biến thể gọi đích danh trong tên ─────────────────────────────────────────────────────────────────────────────────
# (mã biến thể của bien_the_thiet_ke.BIEN_THE, mã chuỗi, loại câu hỏi hợp mã chuỗi, mẫu)
_BIEN_THE = (
    ("case_crossover", "case_control", "harm", _re("ca bắt chéo", r"case[- ]crossover")),
    ("self_controlled_case_series", "cohort", "harm", _re("chuỗi ca tự đối chứng", r"self[- ]controlled case series")),
    ("nested_case_control", "case_control", "harm", _re(r"bệnh[- ]chứng lồng", r"nested case[- ]control")),
    ("case_cohort", "cohort", "harm", _re(r"ca[- ]thuần tập", r"case[- ]cohort")),
    ("stepped_wedge", "rct", "treatment", _re("bậc thang", r"stepped[- ]wedge")),
    ("n_of_1", "rct", "treatment", _re("n-of-1", "n of 1")),
    ("crossover", "rct", "treatment", _re("bắt chéo", r"cross[- ]?over")),
    ("factorial_rct", "rct", "treatment", _re("giai thừa", "factorial")),
    ("network_meta_analysis", "sr_ma", "sr", _re("phân tích gộp mạng lưới", r"network meta[- ]analysis")),
    ("umbrella_review", "sr_ma", "sr", _re("tổng quan ô", "tổng quan của các tổng quan", "umbrella review")),
    ("scoping_review", "sr_ma", "sr", _re("tổng quan phạm vi", "scoping review")),
    ("interrupted_time_series", "cohort", "treatment",
     _re(r"chuỗi thời gian (?:ngắt quãng|gián đoạn)", "interrupted time series")),
    ("quality_improvement", "cohort", "treatment", _re("cải tiến chất lượng", "quality improvement")),
    ("target_trial_emulation", "cohort", "treatment", _re("mô phỏng thử nghiệm đích", "target trial emulation")),
    ("mendelian_randomization", "cohort", "harm",
     _re("ngẫu nhiên mendel", "ngẫu nhiên hóa mendel", r"mendelian randomi[sz]ation")),
    ("single_arm", "cohort", "treatment",
     _re(r"(?:một|đơn) nhánh", r"(?:single|one)[- ]arm")),
    ("quasi_experimental", "cohort", "treatment",
     _re(r"(?:bán|giả) thực nghiệm", r"quasi[- ]experiment\w*")),
    ("ecological", "cross_sectional", "descriptive", _re("nghiên cứu sinh thái", "ecological study")),
    ("genetic_association", "case_control", "harm",
     _re(r"(?:liên quan|vai trò).{0,40}đa hình", r"đa hình (?:gen|đơn nucleotid).{0,60}(?:nguy cơ|liên quan|với)",
         "genetic association")),
    ("consensus_delphi", "cross_sectional", "descriptive", _re("delphi", "đồng thuận chuyên gia")),
    ("method_agreement", "cross_sectional", "descriptive",
     _re(r"bland[- ]altman", r"(?:sự|mức độ|độ) (?:phù hợp|tương đồng|tương hợp|đồng thuận) (?:giữa|của) .{0,80}(?:máy|"
         r"phương pháp|kỹ thuật|thiết bị)")),
    ("case_series", "cross_sectional", "descriptive",
     _re(r"(?:loạt|chuỗi) (?:ca|trường hợp)", r"nhân (?!1 )\d+ (?:trường hợp|ca)", "case series")),
    ("case_report", "cross_sectional", "descriptive",
     _re(r"(?:báo cáo|thông báo|nhân) (?:một |1 |hai |2 |về )?(?:ca|trường hợp)(?: \w+){0,2}?", "ca lâm sàng hiếm gặp",
         r"case reports?")),
    ("before_after", "cohort", "treatment",
     _re(r"trước(?: và |-| - )sau (?:\w+ )?(?:can thiệp|giáo dục|tập huấn|truyền thông|tư vấn|điều trị|triển khai)",
         r"thay đổi (?:kiến thức|thái độ|thực hành|nhận thức|hành vi)", r"before[- ]after")),
)


def la_bao_cao_ca(ten: str) -> bool:
    """Tên là báo cáo ca/loạt ca — «báo cáo ca bệnh và tổng quan y văn» vẫn là báo cáo ca, không phải tổng quan."""
    return bool(_BAO_CAO_CA.search(chuan_hoa(ten)))


def bien_the(ten: str) -> Optional[str]:
    """Mã biến thể (`bien_the_thiet_ke.BIEN_THE`) mà tên đề tài gọi đích danh — None khi không có."""
    t = chuan_hoa(ten)
    return next((ma for ma, _c, _q, mau in _BIEN_THE if mau.search(t)), None)


# ── Gợi ý YẾU theo kiểu đặt tên ──────────────────────────────────────────────────────────────────────────────────────
_TONG_QUAN = _re("tổng quan", "phân tích gộp", "systematic review", r"meta[- ]analys[ie]s", "cập nhật chứng cứ",
                 "điểm lại y văn")
_BAO_CAO_CA = _re(r"(?:báo cáo|thông báo|nhân) (?:một |1 |hai |2 |về |loạt |chuỗi |\d+ )?(?:ca|trường hợp)",
                  r"case (?:reports?|series)")
_HON_HOP = _re("nghiên cứu hỗn hợp", "phương pháp hỗn hợp", "thiết kế hỗn hợp", r"mixed[- ]methods?",
               r"kết hợp định lượng (?:và|với) định tính", r"định lượng kết hợp định tính")
_CONG_CU = r"(?:bộ câu hỏi|bảng câu hỏi|thang đo|bộ công cụ|công cụ|phiên bản tiếng việt|bảng kiểm)"
_DO_LUONG = _re(r"(?:kiểm định|chuẩn hóa|thích nghi|thích ứng|thẩm định|xây dựng|phát triển|dịch)\b.{0,60}" + _CONG_CU,
                r"(?:tính giá trị|độ tin cậy|giá trị và độ tin cậy|tính tin cậy).{0,60}" + _CONG_CU,
                _CONG_CU + r".{0,80}(?:tính giá trị|độ tin cậy|tính tin cậy)")
_KINH_TE = _re(r"chi phí[- ](?:hiệu quả|lợi ích|thỏa dụng)", r"cost[- ](?:effectiveness|utility|benefit)",
               "tác động ngân sách", "đánh giá kinh tế", "phân tích kinh tế")
_MAY_HOC = r"(?:trí tuệ nhân tạo|học máy|học sâu|machine learning|deep learning|mạng nơ-?ron|\bai\b)"
_DU_BAO = _re(_MAY_HOC + r".{0,80}(?:dự đoán|dự báo|tiên lượng)", r"(?:dự đoán|dự báo).{0,80}" + _MAY_HOC,
              r"(?:kiểm định|thẩm định|đánh giá) (?:ngoài|ngoại kiểm|độc lập).{0,40}(?:thang điểm|mô hình)",
              r"giá trị\b.{0,120}(?:trong|để)(?: việc)? (?:dự đoán|dự báo)",
              r"thang điểm.{0,60}(?:dự đoán|dự báo)", r"(?:dự đoán|dự báo).{0,60}thang điểm")
_MUC_DICH_CD = r"(?:chẩn đoán|sàng lọc|phát hiện|phân biệt|đánh giá|phân độ|phân loại|xác định|định khu)"
_CHAN_DOAN = _re(r"(?:giá trị|vai trò|độ chính xác|khả năng|ý nghĩa)\b.{0,120}\b(?:trong|để)(?: việc)? " + _MUC_DICH_CD,
                 "giá trị chẩn đoán", "độ đặc hiệu", "độ nhạy", _MAY_HOC + r".{0,80}(?:phát hiện|chẩn đoán|nhận diện)",
                 r"đối chiếu.{0,40}(?:giải phẫu bệnh|mô bệnh học|phẫu thuật|sinh thiết)")
_CAN_THIEP = _re("hiệu quả", "hiệu lực", "tác dụng", "tác động", r"so sánh (?:hiệu quả|kết quả|tác dụng)",
                 "không kém hơn", "tương đương sinh học",
                 r"ảnh hưởng (?:của|từ) (?:\w+ ){0,3}?(?:can thiệp|bài tập|tập luyện|giáo dục|bổ sung|liệu pháp|"
                 r"chế độ ăn|thuốc|phác đồ|kỹ thuật|phương pháp)")
# Có một trong các chữ này thì chưa đủ cơ sở nói tên chỉ mô tả — giữ mặc định «treatment» của G1.
_NOI_CAN_THIEP = _re("so sánh", "thử nghiệm", "can thiệp", "bổ sung", "phác đồ", "liệu pháp")
_TAC_NHAN_MOI = _re(r"(?:tác động|ảnh hưởng) của (?:\w+ ){0,2}?(?:tuổi|giới|covid-19|dịch|bệnh|stress|căng thẳng|"
                    r"béo phì|hút thuốc|ô nhiễm|khí hậu|thời tiết|yếu tố)", r"ảnh hưởng của (?:một )?số yếu tố")
_KHONG_THEO_DOI = r"(?!(?: \w+)? ?(?:xét nghiệm|khám|học tập|khảo sát|kiểm tra|sàng lọc|đo|kiểm định|nghiên cứu)\b)"
_KET_QUA = _re(r"kết quả" + _KHONG_THEO_DOI, "kết cục", r"(?:thời gian )?sống thêm", "đánh giá bước đầu",
               r"(?:bước đầu|kinh nghiệm) (?:điều trị|phẫu thuật|ứng dụng|áp dụng|sử dụng|triển khai)",
               r"đáp ứng (?:điều trị|với)", r"(?:tái phát|biến chứng) sau", r"tiến triển (?:của|sau)",
               r"an toàn(?: và|,) hiệu quả", r"(?:nghiên cứu )?ứng dụng .{0,80}(?:trong|để)? ?(?:điều trị|phẫu thuật)",
               r"^(?:điều trị|phẫu thuật|can thiệp) .{0,160}(?:tại|bằng|ở)", r"(?:diễn biến|biến đổi|thay đổi) .{0,80}"
               r"(?:sau|trước và sau)", r"qua \d+ (?:trường hợp|ca)", r"(?:hồi phục|phục hồi|cải thiện) (?!chức năng)")
_NGUY_CO = _re(r"yếu tố (?:nguy cơ|dự báo|dự đoán|ảnh hưởng đến kết quả)", "nguy cơ mắc", "làm tăng nguy cơ")
_LIEN_QUAN = _re("yếu tố liên quan", "các yếu tố liên quan", "liên quan", "tương quan",
                 r"yếu tố (?:ảnh hưởng|quyết định|tác động)", "ảnh hưởng của", "sự khác biệt")
_MO_TA = _re("đặc điểm", "tình trạng", "tình hình", "kiến thức", "thái độ", "hành vi", "nhận thức", "nhu cầu",
             "tuân thủ", "chất lượng", "mô hình bệnh tật", "cơ cấu", "gánh nặng", "chi phí", "mức độ", "tần số",
             "phân bố", "hình ảnh", "nồng độ", "chỉ số", "tỷ số", "trị số", "giá trị bình thường", "xu hướng",
             "chỉ định", "phân loại", "nguyên nhân", "dịch tễ", "thói quen", "sử dụng", "lo âu", "trầm cảm", "stress",
             "tâm lý", "dinh dưỡng", "năng lực", "kỹ năng", "thực hành", "biến thể", "kiểu gen", "kiểu hình",
             "đề kháng", "kháng thuốc", r"phân tích (?:việc|sự|hoạt động|quy trình)",
             r"đánh giá (?:việc|sự|công tác|hoạt động|kỹ thuật|quy trình)", "chức năng", "kết quả", "nhận xét",
             "giải phẫu", "hình thái", "kích thước", "tổn thương", "biến chứng", "quản lý", "trải nghiệm", "rào cản")

_THEO_DOI = {
    "primary": "Thuần tập một nhóm người bệnh được điều trị (theo dõi kết cục, tiến cứu hoặc hồi cứu)",
    "alternative_1": ("Chuỗi ca mô tả (cross_sectional + biến thể case_series) nếu ít người bệnh và không có mốc theo "
                      "dõi chung"),
    "alternative_2": "RCT hoặc thuần tập có nhóm so sánh nếu câu hỏi thật sự là phương pháp nào tốt hơn",
}
_NGUY_CO_TK = {
    "primary": "Thuần tập (đo phơi nhiễm trước, theo dõi tới kết cục)",
    "alternative_1": "Bệnh–chứng nếu kết cục hiếm hoặc cần khảo sát nhiều phơi nhiễm",
    "alternative_2": ("Cắt ngang nếu phơi nhiễm và kết cục đo cùng một lúc (chỉ nói được «liên quan», không nói "
                      "«nguy cơ»)"),
}


def goi_y(ten: str) -> Optional[Dict[str, object]]:
    """Gợi ý thiết kế YẾU từ KIỂU ĐẶT TÊN khi tên không khai thiết kế và G0 chưa chốt loại câu hỏi.

    Trả {question_type, internal_code, bien_the, ly_do, [primary, alternative_1, alternative_2]} hoặc None. Khoá
    `primary`… chỉ có khi nhánh chuẩn của `infer_study_design` cho loại câu hỏi đó không nói đúng thiết kế gợi ý.
    """
    t = chuan_hoa(ten)

    def _kq(qt: str, ma: str, ly_do: str, them: Optional[Dict[str, str]] = None,
            bt: Optional[str] = None) -> Dict[str, object]:
        return {"question_type": qt, "internal_code": ma, "bien_the": bt, "ly_do": ly_do, **(them or {})}

    if _HON_HOP.search(t):
        ly_do = "tên nói nghiên cứu hỗn hợp (khai khối gate_params.G1.mixed_methods)"
        return _kq("descriptive", "cross_sectional", ly_do, {
            "primary": "Nghiên cứu hỗn hợp: cấu phần định lượng (cắt ngang) kèm cấu phần định tính",
            "alternative_1": "Định tính thuần (COREQ/SRQR) nếu câu hỏi chỉ hỏi trải nghiệm, lý do",
            "alternative_2": "Cấu phần định lượng là thuần tập hoặc RCT nếu câu hỏi hỏi kết cục hay hiệu quả"})
    if _TONG_QUAN.search(t) and not _BAO_CAO_CA.search(t):
        return _kq("sr", "sr_ma", "tên nói tổng quan/phân tích gộp", bt=bien_the(ten))
    if _DO_LUONG.search(t):
        return _kq("measurement", "cross_sectional", "tên nói kiểm định/chuẩn hoá một công cụ đo")
    if _KINH_TE.search(t):
        return _kq("economic", "rct", "tên nói đánh giá kinh tế y tế")
    bt = bien_the(ten)
    if bt:
        _m, ma, qt, _r = next(x for x in _BIEN_THE if x[0] == bt)
        return _kq(qt, ma, f"tên gọi đích danh biến thể «{bt}»", _ten_bien_the(bt, ma), bt)
    if _DU_BAO.search(t):
        return _kq("prediction_model", "prediction", "tên nói dự đoán/kiểm định mô hình hay thang điểm")
    if _CHAN_DOAN.search(t):
        return _kq("diagnosis", "diagnostic", "tên nói giá trị của một xét nghiệm/dấu hiệu so với chẩn đoán đúng")
    if _TAC_NHAN_MOI.search(t):
        return _kq("descriptive", "cross_sectional", "tên nói ảnh hưởng của một đặc điểm không can thiệp được")
    dac_diem = re.search(r"(?<!\w)đặc điểm(?!\w)", t)
    if _CAN_THIEP.search(t) and not dac_diem and not _KET_QUA.search(t):
        return None  # câu hỏi hiệu quả can thiệp: giữ nhánh «treatment» (RCT/tổng quan theo bằng chứng G0)
    if _KET_QUA.search(t) or (dac_diem and _CAN_THIEP.search(t)):
        return _kq("treatment", "cohort", "tên nói kết quả điều trị của một nhóm người bệnh, không nêu nhóm so sánh "
                   "ngẫu nhiên", _THEO_DOI)
    if _NGUY_CO.search(t):
        return _kq("harm", "cohort", "tên nói yếu tố nguy cơ/dự báo", _NGUY_CO_TK)
    if _LIEN_QUAN.search(t) or _MO_TA.search(t):
        return _kq("descriptive", "cross_sectional", "tên mô tả đặc điểm/tình trạng hoặc tìm yếu tố liên quan tại một "
                   "thời điểm")
    if _NGUOI.search(t) and not _NOI_CAN_THIEP.search(t):
        # Tên nói về người bệnh mà không một chữ nào về hiệu quả, so sánh hay can thiệp: không có cơ sở đề xuất RCT.
        return _kq("descriptive", "cross_sectional", "tên nói về một nhóm người, không nói hiệu quả, so sánh hay can "
                   "thiệp")
    return None


def noi_hieu_qua(ten: str) -> bool:
    """Tên đề tài có nói tới hiệu quả/tác dụng của một can thiệp không."""
    return bool(_CAN_THIEP.search(chuan_hoa(ten)))


def _ten_bien_the(bt: str, ma: str) -> Dict[str, str]:
    """Ba dòng thiết kế cho biến thể gọi đích danh — tên lấy từ sổ biến thể, không chép lại ở đây."""
    import bien_the_thiet_ke as BT  # noqa: PLC0415 — nạp muộn, sổ biến thể nặng

    ten = str(BT.BIEN_THE[bt]["ten"])
    return {"primary": ten[:1].upper() + ten[1:],
            "alternative_1": f"Thiết kế gốc «{ma}» không khai biến thể",
            "alternative_2": "Thiết kế khác do chủ nhiệm ghim ở gate_params.G1.design"}


def cau_goi_y(g: Dict[str, object]) -> str:
    """Câu giải thích kèm đề xuất — nói rõ đây là suy từ KIỂU ĐẶT TÊN, chờ xác nhận."""
    cau = (f"Suy từ kiểu đặt tên ({g['ly_do']}); tên đề tài không khai thiết kế và G0 chưa chốt loại câu hỏi nên đây "
           "chỉ là đề xuất chờ chủ nhiệm xác nhận.")
    if g.get("bien_the"):
        cau += f" Biến thể gần nhất trong sổ của hệ: gate_params.G1.bien_the_thiet_ke.ma = «{g['bien_the']}»."
    return cau


def cau_ngoai_chuoi(n: Dict[str, str]) -> str:
    """Câu cảnh báo loại hình ngoài chuỗi: tên loại hình, chuẩn đúng của nó, hướng đi."""
    return (f"⚠️ Tên đề tài giống {n['ten']} — loại hình NGOÀI chuỗi G0–G10, thiết kế máy đề xuất ở đây không dùng "
            f"được. Chuẩn: {n['chuan']}. {n['huong'][:1].upper()}{n['huong'][1:]}.")


if __name__ == "__main__":
    import sys

    sys.stdout.reconfigure(encoding="utf-8")
    ds: List[str] = sys.argv[1:]
    if not ds:
        print(__doc__)
        raise SystemExit(2)
    for x in ds:
        n = ngoai_chuoi(x)
        g = goi_y(x)
        print(x)
        print("   ", cau_ngoai_chuoi(n) if n else (f"{g['internal_code']} — {cau_goi_y(g)}" if g else "không có gợi ý"))
