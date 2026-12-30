#!/usr/bin/env python3
"""dien_giai_ket_qua.py — Hợp đồng BẢN DIỄN GIẢI KẾT QUẢ (G6-T3, `dien-giai-ket-qua`) — 10/10/2026.

Bác sĩ giao: «G6-T3 (diễn giải kết quả) đảm bảo các kết quả được diễn giải và trình bày một cách tốt nhất (bao gồm số
liệu, văn phong và bảng biểu)». Trước đó G6-T3 khai đầu ra là tệp script phân tích chung — bản diễn giải không có tệp
riêng, không có gì để kiểm; `gen_research_docx --artifact interpretation` dựng docx từ JSON tự do.

Hợp đồng: `exports/<mã>/G6_DIEN_GIAI_<mã>.md` — năm mục cố định, Bảng kết quả chính có cột cố định, mỗi dòng TRUY
NGUYÊN về một tệp kết quả phân tích có thật (06_ket_qua/… hoặc 06_phan_tich_R/output/…). Công cụ CHỈ kiểm những gì
máy kiểm được — KHÔNG thay người đọc: đúng ý nghĩa lâm sàng, đúng trích y văn vẫn do người chấm chéo
(`phan-tich-thong-ke`, `binh-duyet`, `huong-dan-lam-sang`) và `kiem-chung-trich-dan`.

Ba trục kiểm:
  SỐ LIỆU   — ước lượng điểm và hai cận KTC 95% đọc được, cận dưới ≤ ước lượng ≤ cận trên; p đúng định dạng (không
              «0,000», không > 1; dưới 0,001 ghi «< 0,001»); mỗi số khớp (theo số chữ số thập phân đã báo) một số
              trong tệp kết quả được dẫn ở cột «Nguồn kết quả»; một dấu thập phân thống nhất trong bảng; độ lớn viết
              bằng chữ («giảm khoảng một phần ba nguy cơ tương đối») khớp tỷ số cùng dòng, đúng chiều (24/12/2026).
  VĂN PHONG — không cụm diễn giải quá mức: «đã chứng minh», «chứng minh rằng», «khẳng định chắc chắn», «xu hướng có ý
              nghĩa», «gần có ý nghĩa», «rất có ý nghĩa thống kê», «p = 0,000»; thiết kế KHÔNG can thiệp (cắt ngang,
              bệnh–chứng, thuần tập, chẩn đoán, dự báo, định tính) không dùng ngôn ngữ nhân quả «gây ra»/«là nguyên
              nhân»; mục 2 phải nói ý nghĩa LÂM SÀNG, mục 4 phải nêu HẠN CHẾ.
  BẢNG BIỂU — mỗi bảng có chú thích «Bảng N.» ngay trên, đủ hàng tiêu đề + hàng gạch, mọi hàng cùng số cột, không ô
              trống (ô không áp dụng ghi «—»), không còn «[CẦN …]».

  Ý NGHĨA LÂM SÀNG (05/12/2026 — Đ6, mở rộng G6-AUTO-12; bác sĩ duyệt phương án (b)):
              (1) số MCID/ngưỡng ý nghĩa lâm sàng nêu trong bản diễn giải phải TRÙNG ngưỡng có nguồn đã khoá ở G3
              (`G3_checkpoint.json → effect_val` khi `gate_params.G3.effect_source` là MCID), và PMID/DOI của nguồn đó
              phải được dẫn — G3 không khoá MCID thì không được nêu một ngưỡng chọn sau khi xem dữ liệu; (2) G3 khoá
              MCID ⇒ dòng kết cục chính cùng thang ghi đúng MỘT nhãn KTC so với MCID («vượt hẳn» · «chồng lấn» ·
              «dưới ngưỡng»), trùng nhãn máy tính; (3) kết cục nhị phân chính của thử nghiệm/thuần tập có dòng hiệu số
              nguy cơ + KTC 95%, và NNT/NNH trùng `nnt` engine ghi khi KTC hiệu số không chứa 0 (Altman 1998, PMID
              9804726) — chứa 0 thì không báo.

Cách dùng:
    python3 tools/dien_giai_ket_qua.py mau --study <mã>          # dựng khung (không ghi đè)
    python3 tools/dien_giai_ket_qua.py kiem --study <mã> [--json] [--thiet-ke <mã thiết kế>]
Mã thoát: 0 đạt · 1 còn lỗi · 2 lỗi đầu vào (thiếu đề tài/tệp). Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
import unicodedata
from pathlib import Path
from typing import Any, Dict, Iterable, List, Mapping, Optional, Sequence, Set, Tuple

for _luong in (sys.stdout, sys.stderr):
    try:
        _luong.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

BASE = Path(__file__).resolve().parents[1]
if str(BASE / "tools") not in sys.path:
    sys.path.insert(0, str(BASE / "tools"))

import du_bao_sai_lech as DBSL  # noqa: E402 — một mẫu «về phía giá trị không» cho mọi luật đọc chiều sai lệch

TEN_TEP = "G6_DIEN_GIAI_{study}.md"
MUC = ("## 1. Kết quả chính", "## 2. Ý nghĩa thống kê và ý nghĩa lâm sàng", "## 3. Đối chiếu y văn",
       "## 4. Điểm mạnh và hạn chế", "## 5. Hàm ý thực hành và hướng nghiên cứu tiếp")
COT_BANG_CHINH = ("Kết cục", "Thước đo", "Ước lượng điểm", "KTC 95%", "p", "Ý nghĩa lâm sàng", "Nguồn kết quả")
# Thư mục kết quả phân tích — CÙNG bộ mà g6_quality_gate dùng (_THU_MUC_KET_QUA).
THU_MUC_KET_QUA = ("06_ket_qua", "06_phan_tich_R/output")
# SỬA 15/11/2026 (giả lập trọn vòng đề tài thuần tập): run_stats_analysis.py — engine DUY NHẤT, cũng là đường của
# chay_sap_g6.py — ghi kết quả ở GỐC thư mục đề tài (`G6_table4_poisson_pr.txt`, `G6_<id>_analysis_summary.json`…);
# g6_quality_gate đọc cả gốc (`_THU_MUC_KET_QUA` có ""), riêng bản diễn giải từ chối ⇒ người diễn giải dẫn ĐÚNG tệp kết
# quả thật bị báo sai và phải chép số sang 06_ket_qua/ cho vừa luật. Nay nhận thêm tệp kết quả của engine ở gốc — chỉ
# đúng khuôn tên engine ghi, không nhận mọi tệp ở gốc (G6_DIEN_GIAI, SAP… không phải tệp kết quả).
# SỬA 05/12/2026 (giả lập trọn vòng trước–sau ghép cặp): engine thiết kế đặc thù (`phan_tich_thiet_ke_dac_thu.py`) chỉ
# in hiệu tỷ lệ theo ĐIỂM % ở `<gate>_ket_qua.md`; tóm tắt JSON giữ tỷ lệ 0–1 ⇒ «19,2 điểm %» không truy được về đâu
# dù đúng số engine in. Nay nhận thêm `G6…_ket_qua.md` ở gốc — vẫn chỉ đúng khuôn tên engine ghi.
TEP_KET_QUA_GOC = re.compile(r"G6[A-Za-z0-9_-]*_(?:table\w+|analysis_summary|missing_data_summary)\.(?:txt|json|csv)"
                             r"|G6[A-Za-z0-9_-]*_ket_qua\.md")
DUOI_VAN_BAN = (".txt", ".csv", ".tsv", ".json", ".md", ".log")
THIET_KE_KHONG_CAN_THIEP = ("cross_sectional", "case_control", "cohort", "diagnostic", "prediction", "qualitative")

_CUM_QUA_MUC = (
    (re.compile(r"\bđã\s+chứng\s+minh\b", re.I), "«đã chứng minh» — kết quả một nghiên cứu không «chứng minh»"),
    (re.compile(r"\bchứng\s+minh\s+(?:được\s+)?rằng\b", re.I), "«chứng minh rằng» — diễn giải quá mức"),
    (re.compile(r"\bkhẳng\s+định\s+chắc\s+chắn\b", re.I), "«khẳng định chắc chắn» — diễn giải quá mức"),
    (re.compile(r"\bxu\s+hướng\s+có\s+ý\s+nghĩa\b", re.I), "«xu hướng có ý nghĩa» — p không đạt thì không «gần đạt»"),
    (re.compile(r"\bgần\s+(?:có|đạt)\s+ý\s+nghĩa\b", re.I), "«gần có ý nghĩa» — p không đạt thì không «gần đạt»"),
    (re.compile(r"\brất\s+có\s+ý\s+nghĩa\s+thống\s+kê\b", re.I),
     "«rất có ý nghĩa thống kê» — p không đo độ lớn hiệu ứng"),
    (re.compile(r"\bp\s*=\s*0[.,]0+\b(?![.,]?\d*[1-9])", re.I), "«p = 0,000» — ghi «p < 0,001»"),
    (re.compile(r"\bp\s*=\s*[<>]", re.I), "«p = <» — ghi «p < 0,001»"),
)
_CUM_NHAN_QUA = (
    (re.compile(r"\bgây\s+ra\b", re.I), "«gây ra»"),
    (re.compile(r"\blà\s+nguyên\s+nhân\b", re.I), "«là nguyên nhân»"),
)

# ── Hạn chế & khả năng khái quát theo chuẩn báo cáo của từng thiết kế (22/11/2026) ────────────────────────────────────
# VÌ SAO: kiểm toàn hệ 11 khâu (bác sĩ 22/11/2026) đo 24 kịch bản giả lập: 11 bản diễn giải không bàn khả năng khái
# quát, 11 bản phần hạn chế không nêu nguồn sai lệch, chỉ 2 bản (tổng quan gộp) nói hướng sai lệch — luật cũ chỉ đòi chữ
# «hạn chế» nên tất cả lọt. Số mục lấy đúng danh mục chuẩn đã đối chiếu bản gốc ở `run_g7_auto.CHECKLIST_ITEMS`:
# CONSORT 2025 mục 30 · STROBE mục 19 (sai lệch/độ chính xác, CẢ hướng lẫn độ lớn) và 21 (khái quát) · STARD 2015 mục
# 26 · TRIPOD+AI mục 26 · PRISMA 2020 mục 23b/23c · SRQR mục 18 (chuyển giao) và 19 (hạn chế, độ tin cậy).
# Máy chỉ đo CÓ BÀN hay không (khớp cụm từ), KHÔNG chấm nội dung đúng — người chấm chéo vẫn đọc.
_SAI_LECH = re.compile(
    r"sai\s+lệch|thiên\s+lệch|gây\s+nhiễu|\bnhiễu\b|bất\s+định|(?:độ\s+|không\s+)chính\s+xác|sai\s+số|"
    r"khoảng\s+tin\s+cậy\s+rộng|KTC\s+(?:95\s*%\s+)?rộng|cỡ\s+mẫu\s+(?:nhỏ|hạn\s+chế|chưa\s+đủ)|"
    # nguồn sai lệch gọi theo cơ chế (một tác giả viết «không làm mù» là đã nêu nguồn sai lệch thực hiện/đo lường)
    r"làm\s+mù|che\s+giấu\s+phân\s+bổ|nhớ\s+lại|mất\s+(?:theo\s+dõi|dấu)|lạc\s+quan|quá\s+khớp|overfit", re.I)
_HUONG_SAI_LECH = re.compile(
    r"(?:đánh\s+giá|ước\s+(?:lượng|tính))\s+(?:thấp|cao|quá|non)|(?:thấp|cao)\s+hơn\s+(?:thực|giá\s+trị\s+thật)|"
    + DBSL.VE_GIA_TRI_KHONG + r"|về\s+phía\s+giả\s+thuyết\s+không|"
    r"phóng\s+đại|làm\s+(?:mạnh|yếu|tăng|giảm)\s+(?:thêm\s+)?(?:mối\s+liên\s+quan|ước\s+lượng|hiệu\s+(?:ứng|quả)|tỷ\s+lệ)|"
    r"hướng\s+(?:của\s+)?(?:sai\s+lệch|ảnh\s+hưởng)|độ\s+lớn\s+(?:của\s+)?(?:sai\s+lệch|ảnh\s+hưởng)|"
    r"phân\s+tích\s+sai\s+lệch\s+định\s+lượng|E-value|giá\s+trị\s+E\b", re.I)
_KHAI_QUAT = re.compile(
    r"khái\s+quát|ngoại\s+suy|giá\s+trị\s+(?:bên\s+)?ngoài|tính\s+áp\s+dụng|suy\s+rộng|external\s+validity|"
    r"generali[sz]|áp\s+dụng\s+(?:kết\s+quả\s+)?(?:cho|ở|tại|vào)\s|kiểm\s+định\s+ngoài", re.I)
_BANG_CHUNG_SR = re.compile(  # PRISMA 2020 mục 23b — hạn chế của bằng chứng được đưa vào
    r"nghiên\s+cứu\s+(?:gốc|thành\s+phần|được\s+đưa\s+vào)|bằng\s+chứng\s+(?:được\s+)?(?:đưa\s+vào|gốc)|"
    r"chất\s+lượng\s+(?:của\s+)?(?:các\s+)?(?:nghiên\s+cứu|bằng\s+chứng)|không\s+đồng\s+nhất|sai\s+lệch\s+công\s+bố|"
    r"\bGRADE\b|RoB\s*2|nguy\s+cơ\s+sai\s+lệch", re.I)
_QUY_TRINH_SR = re.compile(  # PRISMA 2020 mục 23c — hạn chế của chính quy trình tổng quan
    r"quy\s+trình\s+tổng\s+quan|chiến\s+lược\s+tìm|tìm\s+kiếm|cơ\s+sở\s+dữ\s+liệu|giới\s+hạn\s+ngôn\s+ngữ|"
    r"tài\s+liệu\s+xám|sàng\s+lọc|trích\s+xuất", re.I)
_TIN_CAY_DT = re.compile(  # SRQR mục 19 (định tính) — hạn chế về độ tin cậy của phát hiện
    r"độ\s+tin\s+cậy|đáng\s+tin|phản\s+tư|tam\s+giác|kiểm\s+tra\s+lại\s+với\s+người\s+tham\s+gia|bão\s+h[oò]a|"
    r"vai\s+trò\s+(?:của\s+)?(?:nhà\s+nghiên\s+cứu|người\s+phỏng\s+vấn)|trustworth|credib", re.I)
_CHUYEN_GIAO_DT = re.compile(r"chuyển\s+giao|khái\s+quát|transferab", re.I)  # SRQR mục 18
_THIET_KE_QUAN_SAT = ("cohort", "case_control", "cross_sectional")
# thiết kế → [(mục cần đọc: 4 | 45, cụm phải có, chuẩn + mục, nội dung thiếu)]
LUAT_HAN_CHE = {
    "rct": [(4, _SAI_LECH, "CONSORT 2025 mục 30", "nguồn sai lệch hoặc độ không chính xác"),
            (45, _KHAI_QUAT, "CONSORT 2025 mục 30", "khả năng khái quát hoá")],
    **{tk: [(4, _SAI_LECH, "STROBE mục 19", "nguồn sai lệch hoặc độ không chính xác"),
            (4, _HUONG_SAI_LECH, "STROBE mục 19", "hướng hoặc độ lớn của sai lệch tiềm ẩn"),
            (45, _KHAI_QUAT, "STROBE mục 21", "khả năng khái quát hoá (giá trị bên ngoài)")]
       for tk in _THIET_KE_QUAN_SAT},
    "diagnostic": [(4, _SAI_LECH, "STARD 2015 mục 26", "nguồn sai lệch hoặc bất định thống kê"),
                   (45, _KHAI_QUAT, "STARD 2015 mục 26", "khả năng khái quát hoá")],
    "prediction": [(4, _SAI_LECH, "TRIPOD+AI mục 26", "ảnh hưởng của sai lệch hoặc bất định"),
                   (45, _KHAI_QUAT, "TRIPOD+AI mục 26", "khả năng khái quát hoá")],
    "sr_ma": [(4, _BANG_CHUNG_SR, "PRISMA 2020 mục 23b", "hạn chế của bằng chứng được đưa vào"),
              (4, _QUY_TRINH_SR, "PRISMA 2020 mục 23c", "hạn chế của chính quy trình tổng quan")],
    "qualitative": [(4, _TIN_CAY_DT, "SRQR mục 19", "hạn chế về độ tin cậy của phát hiện"),
                    (45, _CHUYEN_GIAO_DT, "SRQR mục 18", "khả năng chuyển giao của phát hiện")],
}


def kiem_han_che_khai_quat(muc4: str, muc5: str, ma_thiet_ke: Optional[str]) -> List[str]:
    """Mục 4 (hạn chế) và mục 4–5 (khái quát) có bàn đủ nội dung chuẩn báo cáo của thiết kế đòi không.
    Không suy được thiết kế ⇒ báo lỗi (không đo được ≠ đạt) — chạy lại với --thiet-ke."""
    if ma_thiet_ke not in LUAT_HAN_CHE:
        return [f"không xác định được thiết kế (gặp «{ma_thiet_ke}») — chưa đối chiếu được mục hạn chế/khái quát "
                "theo chuẩn báo cáo; chạy lại với --thiet-ke"]
    ra = []
    for noi, mau, chuan, noi_dung in LUAT_HAN_CHE[ma_thiet_ke]:
        van = muc4 if noi == 4 else f"{muc4}\n{muc5}"
        if not mau.search(van):
            ra.append(f"{'mục 4' if noi == 4 else 'mục 4–5'} chưa bàn {noi_dung} ({chuan})")
    return ra
_SO = re.compile(r"[-−]?\d+(?:[.,]\d+)?")
_KTC = re.compile(r"([-−]?\d+(?:[.,]\d+)?)\s*(?:–|—|-|;|,\s|đến|to)\s*([-−]?\d+(?:[.,]\d+)?)")
_CHU_THICH_BANG = re.compile(r"^\**\s*Bảng\s+\d+[.:]")
_DINH_DANH = re.compile(r"\bPMID[:\s]*\d{6,9}\b|\b10\.\d{4,9}/\S+", re.I)


class LoiDauVao(ValueError):
    """Đầu vào không dùng được — CLI trả mã 2."""


# ── Ý nghĩa lâm sàng (Đ6, 05/12/2026) ──────────────────────────────────────────────────────────────────────────────
_NHAC_MCID = re.compile(
    r"\b(?:MCID|MID)\b|ngưỡng\s+(?:khác\s+biệt\s+)?(?:tối\s+thiểu\s+)?(?:có\s+)?ý\s+nghĩa\s+lâm\s+sàng|"
    r"khác\s+biệt\s+(?:lâm\s+sàng\s+)?tối\s+thiểu", re.I)
#: số ngay sau lời nhắc MCID (≤ 25 ký tự, cùng mệnh đề); tiền tố có KTC/CI/p/PMID/DOI ⇒ không phải giá trị ngưỡng
_SO_NGUONG = re.compile(r"^([^\d.;:\n|]{0,25}?)([-−]?\d+(?:[.,]\d+)?)")  # không vượt ranh giới ô bảng «|»
_TIEN_TO_KHONG_PHAI_NGUONG = re.compile(r"\b(?:KTC|CI|PMID|DOI|p)\b", re.I)
NHAN_PHAN_LOAI = {"vuot_han": "vượt hẳn", "chong_lan": "chồng lấn", "duoi_nguong": "dưới ngưỡng"}
_THUOC_DO_RD = re.compile(r"hiệu\s+(?:số\s+)?(?:nguy\s+cơ|tỷ\s+lệ)|\bRD\b|risk\s+difference|\bARR\b|"
                          r"nguy\s+cơ\s+tuyệt\s+đối", re.I)
#: họ thước đo của dòng kết cục chính ứng với `effect_type` G3
HO_THUOC_DO = {
    "MD": re.compile(r"\bMD\b|hiệu\s+(?:số\s+)?trung\s+bình|chênh(?:\s+lệch)?\s+trung\s+bình|"
                     r"khác\s+biệt\s+trung\s+bình|mean\s+difference", re.I),
    "ARR%": _THUOC_DO_RD,
    "HR": re.compile(r"\bHR\b|hazard|tỷ\s+số\s+nguy\s+cơ\s+tức\s+thời", re.I),
    "OR": re.compile(r"\bOR\b|tỷ\s+số\s+chênh|odds\s+ratio", re.I),
    "RR": re.compile(r"\bRR\b|nguy\s+cơ\s+tương\s+đối|tỷ\s+số\s+nguy\s+cơ(?!\s+tức)|risk\s+ratio|relative\s+risk",
                     re.I),
}
THANG_TY_SO = ("HR", "OR", "RR")
#: 06/12/2026 (trọn vòng rct_nhi_thuc_am): họ thước đo THEO BIẾN THỂ G1 khi G3 không có loại riêng. Kết cục ĐẾM
#: (`count_outcome`): G3 khoá ngưỡng ở thang tỷ số (effect_type «RR» — bộ tính Zhu & Lakkis 2014 nhận nó là tỷ số TỶ
#: SUẤT), dòng chính của bảng là tỷ số tỷ suất (IRR) của hồi quy nhị thức âm — cùng thang tỷ số log; chỉ đọc «RR» thì
#: mọi đề tài kết cục đếm khoá MCID đều bị báo «không có dòng thước đo cùng thang».
HO_THUOC_DO_BIEN_THE = {
    "count_outcome": {"RR": re.compile(r"\bIRR\b|tỷ\s+số\s+tỷ\s+suất|incidence\s+rate\s+ratio|rate\s+ratio", re.I)},
}
#: «NNT/NNH/NNTB/NNTH» + số NGAY sau — giữa chỉ được khoảng trắng, «=», «:», «≈», «~», «là», «khoảng», «xấp xỉ»,
#: «ước tính», «bằng» (cửa sổ ký tự tự do từng đọc «(NNT) | G6» của ô bảng kế bên thành «NNT 6»)
_NOI_NNT = r"(?:\s|[=:≈~]|là\b|khoảng\b|xấp\s+xỉ\b|ước\s+tính\b|bằng\b)*"
#: 24/12/2026: chữ viết tắt trong ngoặc ở lần đầu — «số người cần can thiệp (NNT) khoảng 5» — là cách viết chuẩn, nhận
#: một dấu «)» ngay sau tên (bài thử nghiệm theo cụm viết đúng vậy mà bị báo «phải báo NNT»)
_NHAC_NNT = re.compile(r"\b(NNT[BH]?|NNH)\b(\)?" + _NOI_NNT + r")(\d+(?:[.,]\d+)?)")  # nhóm 1 = tên, 3 = số
THIET_KE_HIEU_SO_NGUY_CO = ("rct", "cohort")  # cùng tập engine báo nguy cơ tích luỹ (THIET_KE_NGUY_CO_TICH_LUY)


def ten_ty_so(kq: Any) -> str:
    """Tên tỷ số của một khối Poisson vững trong tệp kết quả G6: «RR» hoặc «PR» theo khoá `ten_ty_so` mà bộ máy ghi; tệp
    chạy trước 27/12/2026 không có khoá này ⇒ «PR», như tên khoá số `PR_adj`."""
    return str((kq.get("ten_ty_so") if isinstance(kq, Mapping) else None) or "PR")


def _doc_json(p: Path) -> dict:
    try:
        d = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, ValueError):
        return {}
    return d if isinstance(d, dict) else {}


def nguong_g3(out_dir: Path) -> Optional[dict]:
    """Ngưỡng có nguồn đã khoá ở G3: giá trị + loại từ `G3_checkpoint.json` (`effect_val`, `effect_type` — cùng hai
    khoá vân tay G3 `KHOA_DAU_VAN_TAY_G3`), nguồn từ `study_meta.json → gate_params.G3.effect_source`. Trả
    {gia_tri, loai, mcid, dinh_danh}; thiếu giá trị/loại ngoài họ đối chiếu được/nguồn không phải PMID·DOI·MCID·pilot
    ⇒ None. Bộ phân loại nguồn là CỦA cổng G3 (`g3_quality_gate.source_kind`) — một định nghĩa «nguồn» cho hai cổng.
    `mcid` = nguồn khai ngưỡng ý nghĩa lâm sàng (MCID/MID), KHÔNG phải hiệu ứng kỳ vọng lấy từ một nghiên cứu trước."""
    cp = _doc_json(Path(out_dir) / "G3_checkpoint.json")
    g3 = (_doc_json(Path(out_dir) / "study_meta.json").get("gate_params") or {}).get("G3") or {}
    if not isinstance(g3, dict):
        return None
    loai = str(cp.get("effect_type") or "").strip().upper()
    try:
        gia = float(cp.get("effect_val"))
    except (TypeError, ValueError):
        return None
    if loai not in HO_THUOC_DO or not math.isfinite(gia):
        return None
    nguon = unicodedata.normalize("NFC", str(g3.get("effect_source") or g3.get("effect_size_source") or ""))
    import g3_quality_gate as G3Q  # noqa: PLC0415 — tránh nạp cổng G3 khi chỉ kiểm bảng

    loai_nguon = G3Q.source_kind(nguon)
    if not loai_nguon:
        return None
    mcid = loai_nguon == "MCID" or bool(G3Q._MCID_RE.search(nguon) and not G3Q._PHU_DINH_NGUON_RE.search(nguon))
    return {"gia_tri": gia, "loai": loai, "mcid": mcid, "dinh_danh": [m.group(0) for m in _DINH_DANH.finditer(nguon)]}


def bien_the_g1(out_dir: Path) -> str:
    """Mã biến thể thiết kế khai ở G1 (`gate_params.G1.bien_the_thiet_ke.ma`); thiết kế song song chuẩn ⇒ ""."""
    import bien_the_thiet_ke as BTT  # noqa: PLC0415

    return str(BTT.khoi(_doc_json(Path(out_dir) / "study_meta.json")).get("ma") or "")


def _nhac_mcid_co_so(van: str) -> List[Tuple[str, float, int]]:
    """[(đoạn, giá trị, số lẻ)] — mỗi lời nhắc MCID KHẲNG ĐỊNH (không nằm trong mệnh đề phủ định) có số ngay sau."""
    import hop_dong_sap as HD  # noqa: PLC0415 — bộ dò phủ định dùng chung với hợp đồng SAP

    van = unicodedata.normalize("NFC", van)
    cf = van.casefold()
    ra = []
    for m in _NHAC_MCID.finditer(van):
        if HD.bi_phu_dinh(cf, m.start()):
            continue
        s = _SO_NGUONG.match(van[m.end():m.end() + 60])
        if not s or _TIEN_TO_KHONG_PHAI_NGUONG.search(s.group(1)):
            continue
        so = s.group(2)
        ra.append((van[m.start():m.end() + s.end()].strip(), float(so.replace("−", "-").replace(",", ".")),
                   _so_le(so)))
    return ra


def phan_loai_mcid(diem: float, duoi: float, tren: float, nguong: float, ty_so: bool) -> Optional[str]:
    """Nhãn KTC so với MCID: «vuot_han» (cả KTC vượt ngưỡng về một phía), «duoi_nguong» (cả KTC trong (−M, M)),
    «chong_lan» (KTC chứa ngưỡng). Thang tỷ số so trên log (M = |ln ngưỡng|). Ngưỡng 0/không dương với tỷ số ⇒ None."""
    if ty_so:
        if nguong <= 0 or duoi <= 0 or tren <= 0 or nguong == 1:
            return None
        m, lo, hi = abs(math.log(nguong)), math.log(duoi), math.log(tren)
    else:
        m, lo, hi = abs(nguong), duoi, tren
    if m == 0:
        return None
    if lo >= m or hi <= -m:
        return "vuot_han"
    if -m < lo and hi < m:
        return "duoi_nguong"
    return "chong_lan"


def _theo_doi_chua_toi_moc(out_dir: Path) -> bool:
    """True khi G6 ghi `theo_doi_toi_moc.du_moc` là false ở phân tích chính; hồ sơ cũ không có trường này ⇒ False."""
    try:
        tom = json.loads((Path(out_dir) / "G6_analysis_summary.json").read_text(encoding="utf-8"))
        td = tom.get("theo_doi_toi_moc")
    except (OSError, ValueError, AttributeError):
        return False
    return isinstance(td, dict) and td.get("du_moc") is False


def _tom_tat_chinh(out_dir: Path) -> dict:
    """`primary_outcome` của G6_analysis_summary.json ở gốc đề tài (vắng/hỏng ⇒ {} — G6-AUTO-13 báo phần đó)."""
    try:
        tom = json.loads((Path(out_dir) / "G6_analysis_summary.json").read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, ValueError):
        return {}
    po = tom.get("primary_outcome") if isinstance(tom, dict) else None
    return po if isinstance(po, dict) else {}


def _bang_co(so: float, so_le: int, gia_tri: Iterable[float]) -> bool:
    nguong = 0.5 * 10 ** (-so_le) + 1e-9
    return any(abs(abs(so) - abs(g)) <= nguong for g in gia_tri)


def kiem_y_nghia_lam_sang(out_dir: Path, van: str, bang: Optional[List[List[str]]],
                          ma_thiet_ke: Optional[str]) -> List[str]:
    """Đ6 — ba luật ý nghĩa lâm sàng (xem docstring tệp). `bang` = Bảng kết quả chính (hàng đầu là tiêu đề)."""
    ra: List[str] = []
    ng = nguong_g3(out_dir)
    co_mcid = bool(ng and ng["mcid"])
    # (1) số MCID trùng ngưỡng khoá ở G3 + dẫn nguồn
    nhac = _nhac_mcid_co_so(van)
    for doan, so, le in nhac:
        if not co_mcid:
            ra.append(f"ý nghĩa lâm sàng: «{doan[:70]}» nêu một ngưỡng MCID nhưng G3 không khoá ngưỡng MCID có nguồn "
                      "(gate_params.G3.effect_source) — ngưỡng phải chốt TRƯỚC khi xem dữ liệu, không chọn sau")
            continue
        ung_vien = [ng["gia_tri"]] + ([ng["gia_tri"] / 100] if ng["loai"] == "ARR%" else [])
        if not _bang_co(so, le, ung_vien):
            ra.append(f"ý nghĩa lâm sàng: «{doan[:70]}» — MCID {so:g} khác ngưỡng đã khoá ở G3 ({ng['gia_tri']:g})")
    if co_mcid and nhac and ng["dinh_danh"] and not any(d in van for d in ng["dinh_danh"]):
        ra.append("ý nghĩa lâm sàng: nguồn của ngưỡng MCID khoá ở G3 (" + ", ".join(ng["dinh_danh"][:2])
                  + ") chưa được dẫn trong bản diễn giải")
    tieu_de = bang[0] if bang else []
    vi = {c: tieu_de.index(c) for c in COT_BANG_CHINH if c in tieu_de}
    du_cot = len(vi) == len(COT_BANG_CHINH)
    hang = [h for h in (bang or [])[1:] if len(h) == len(tieu_de)] if du_cot else []
    # (2) phân loại KTC so với MCID ở dòng kết cục chính cùng thang
    if co_mcid and du_cot:
        ho = HO_THUOC_DO_BIEN_THE.get(bien_the_g1(out_dir), {}).get(ng["loai"]) or HO_THUOC_DO[ng["loai"]]
        dong = next((h for h in hang if ho.search(h[vi["Thước đo"]])), None)
        if dong is None:
            ra.append(f"ý nghĩa lâm sàng: G3 khoá MCID trên thang {ng['loai']} nhưng Bảng kết quả chính không có dòng "
                      "thước đo cùng thang để so KTC với MCID")
        else:
            diem, kc = _so(dong[vi["Ước lượng điểm"]]), _KTC.search(dong[vi["KTC 95%"]].replace("−", "-"))
            if diem is not None and kc:
                duoi, tren = (float(x.replace(",", ".")) for x in kc.groups())
                m = ng["gia_tri"]
                if ng["loai"] == "ARR%" and abs(m) > 1 and max(abs(duoi), abs(tren)) <= 1:
                    m = m / 100  # G3 ghi điểm phần trăm, bảng ghi thang tỷ lệ
                nhan = phan_loai_mcid(diem, duoi, tren, m, ng["loai"] in THANG_TY_SO)
                o = dong[vi["Ý nghĩa lâm sàng"]].casefold()
                ghi = [k for k, v in NHAN_PHAN_LOAI.items() if v in o]
                if nhan and len(ghi) != 1:
                    ra.append(f"ý nghĩa lâm sàng: dòng «{dong[vi['Kết cục']][:30]}» phải ghi đúng MỘT nhãn KTC so với "
                              f"MCID ({' · '.join(NHAN_PHAN_LOAI.values())}) — máy tính: «{NHAN_PHAN_LOAI[nhan]}»")
                elif nhan and ghi[0] != nhan:
                    ra.append(f"ý nghĩa lâm sàng: dòng «{dong[vi['Kết cục']][:30]}» ghi «{NHAN_PHAN_LOAI[ghi[0]]}» "
                              "nhưng "
                              f"KTC {duoi:g}–{tren:g} so với MCID {m:g} là «{NHAN_PHAN_LOAI[nhan]}»")
    # (3) kết cục nhị phân chính: hiệu số nguy cơ + KTC, NNT khi KTC không chứa 0
    po = _tom_tat_chinh(out_dir)
    co_rd = bool(po.get("risk_diff_ci_95") or ((po.get("cum") or {}) if isinstance(po.get("cum"), dict)
                                                 else {}).get("risk_diff_ci_95_cum"))
    # biến thể G1 (bắt chéo, bậc thang…): hiệu số/NNT từ so sánh thô không đúng phương pháp — engine không tính, luật
    # không đòi (cùng điều kiện với run_stats_analysis.them_nnt)
    if (ma_thiet_ke in THIET_KE_HIEU_SO_NGUY_CO and po.get("outcome_type") == "binary" and co_rd
            and not bien_the_g1(out_dir)):
        if du_cot and not any(_THUOC_DO_RD.search(h[vi["Thước đo"]]) for h in hang):
            ra.append(f"ý nghĩa lâm sàng: kết cục nhị phân chính (thiết kế {ma_thiet_ke}) chưa có dòng hiệu số nguy "
                      "cơ + KTC 95% trong Bảng kết quả chính — tỷ số (RR/OR) một mình không cho độ lớn tuyệt đối")
        nnt_ghi = [(m.group(0), float(m.group(3).replace(",", ".")), _so_le(m.group(3)))
                   for m in _NHAC_NNT.finditer(van)]
        # NNT/NNH ĐIỂM (không phải cận «NNTB x → ∞ → NNTH y» của Altman 1998 — dạng báo KTC hợp lệ cả khi chứa 0)
        nnt_diem = [x for x, m in zip(nnt_ghi, _NHAC_NNT.finditer(van)) if m.group(1) in ("NNT", "NNH")]
        # 30/12/2026: phần lớn người chưa được theo dõi tới mốc của kết cục thì tỷ lệ thô không phải nguy cơ tới mốc ⇒
        # không đòi, và cũng không nhận, số người cần dùng thuốc tính từ nó
        chua_toi_moc = _theo_doi_chua_toi_moc(out_dir)
        if po.get("nnt") is not None and not chua_toi_moc:
            if not nnt_ghi:
                ra.append(f"ý nghĩa lâm sàng: KTC 95% hiệu số nguy cơ không chứa 0 — phải báo NNT/NNH (= {po['nnt']}, "
                          "1/|hiệu số| làm tròn lên; Altman 1998, PMID 9804726)")
            for doan, so, le in nnt_ghi:
                # số NGUYÊN phải đúng bằng `nnt` (làm tròn LÊN): dung sai ±0,5 của số không lẻ từng nhận «NNT 4» cho
                # 1/hiệu số = 4,5 — đúng lỗi tự làm tròn gần nhất mà luật này chặn; số có lẻ so với `nnt_chinh_xac`
                dung = (so == po["nnt"]) if le == 0 else (
                    po.get("nnt_chinh_xac") is not None and _bang_co(so, le, [po["nnt_chinh_xac"]]))
                if not dung:
                    ra.append(f"ý nghĩa lâm sàng: «{doan[:40]}» khác NNT trong tệp kết quả ({po['nnt']}; chính xác "
                              f"{po.get('nnt_chinh_xac')}) — chép đúng số engine tính")
        elif chua_toi_moc and nnt_diem:
            ra.append(f"ý nghĩa lâm sàng: bản diễn giải báo «{nnt_diem[0][0][:40]}» trong khi phần lớn người tham gia "
                      "chưa được theo dõi tới mốc của kết cục nên kết quả không tính NNT/NNH — bỏ số này, dùng tỷ "
                      "suất")
        elif po.get("nnt_ghi_chu") and nnt_diem:
            ra.append("ý nghĩa lâm sàng: KTC 95% hiệu số nguy cơ chứa 0 nhưng bản diễn giải báo NNT/NNH điểm "
                      f"(«{nnt_diem[0][0][:40]}») — {po['nnt_ghi_chu']}; muốn báo KTC thì dùng dạng «NNTB … → vô cực → "
                      "NNTH …» (Altman 1998)")
    return ra


def duong_dan(study: str, out_dir: Path) -> Path:
    return Path(out_dir) / TEN_TEP.format(study=study)


def sinh_mau(study: str, out_dir: Path) -> Path:
    """Dựng khung bản diễn giải (không ghi đè bản đã có)."""
    p = duong_dan(study, out_dir)
    if p.exists():
        raise LoiDauVao(f"đã có {p.name} — không ghi đè bản diễn giải đã viết")
    bang = ("| " + " | ".join(COT_BANG_CHINH) + " |\n|" + "---|" * len(COT_BANG_CHINH) + "\n"
            "| [CẦN tên kết cục chính] | [CẦN RR/OR/HR/MD…] | [CẦN] | [CẦN cận dưới–cận trên] | [CẦN] | "
            "[CẦN so ngưỡng MCID/ý nghĩa lâm sàng có nguồn] | [CẦN 06_ket_qua/<tệp>] |\n")
    van = (f"# Diễn giải kết quả — {study}\n\n"
           f"{MUC[0]}\n\n**Bảng 1.** Kết quả kết cục chính (ước lượng, KTC 95%, p — đúng như tệp kết quả)\n\n{bang}\n"
           f"{MUC[1]}\n\n[CẦN: kết quả có ý nghĩa thống kê không, và độ lớn hiệu ứng so với ngưỡng ý nghĩa lâm sàng "
           f"— MCID chỉ dùng ngưỡng đã khoá ở G3 (giá trị + PMID/DOI) và ghi nhãn KTC so với MCID: vượt hẳn · chồng "
           f"lấn · dưới ngưỡng; kết cục nhị phân của thử nghiệm/thuần tập: hiệu số nguy cơ + KTC 95%, NNT/NNH đúng số "
           f"engine ghi khi KTC hiệu số không chứa 0 — hai trục tách riêng]\n\n"
           f"{MUC[2]}\n\n[CẦN: so với nghiên cứu trước — mỗi so sánh kèm PMID/DOI đã kiểm chứng]\n\n"
           f"{MUC[3]}\n\n[CẦN: điểm mạnh; hạn chế — nguồn sai lệch (chọn, đo lường, nhiễu) và độ không chính xác; "
           f"nghiên cứu quan sát nêu cả HƯỚNG và ĐỘ LỚN của sai lệch tiềm ẩn (STROBE 19); tổng quan: hạn chế của "
           f"bằng chứng và của quy trình tổng quan (PRISMA 23b/23c); định tính: độ tin cậy của phát hiện (SRQR 19); "
           f"khả năng khái quát/chuyển giao (STROBE 21, CONSORT 2025 mục 30, SRQR 18)]\n\n"
           f"{MUC[4]}\n\n[CẦN: hàm ý cho thực hành — không vượt quá thiết kế; hướng nghiên cứu tiếp]\n\n"
           "> Cần bác sĩ kiểm chứng.\n")
    Path(out_dir).mkdir(parents=True, exist_ok=True)
    p.write_text(van, encoding="utf-8", newline="\n")
    return p


# ── tách bảng ───────────────────────────────────────────────────────────────────────────────────────────────────────
def _o(dong: str) -> List[str]:
    return [x.strip() for x in re.split(r"(?<!\\)\|", dong.strip().strip("|"))]


def cac_bang(van: str) -> List[Tuple[int, str, List[List[str]]]]:
    """[(dòng bắt đầu 1-based, chú thích ngay trên hoặc "", [hàng…])] — hàng đầu là tiêu đề, hàng gạch đã bỏ."""
    dong = van.splitlines()
    ra, i = [], 0
    while i < len(dong):
        if dong[i].lstrip().startswith("|"):
            bat_dau = i
            khoi = []
            while i < len(dong) and dong[i].lstrip().startswith("|"):
                khoi.append(dong[i])
                i += 1
            truoc = [d.strip() for d in dong[max(0, bat_dau - 3):bat_dau] if d.strip()]
            chu_thich = truoc[-1] if truoc and _CHU_THICH_BANG.match(truoc[-1]) else ""
            co_gach = len(khoi) > 1 and re.fullmatch(r"\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)*\|?", khoi[1].strip())
            hang = [_o(khoi[0])] + [_o(d) for d in khoi[(2 if co_gach else 1):]]
            ra.append((bat_dau + 1, chu_thich if co_gach else "\0" + chu_thich, hang))
        else:
            i += 1
    return ra


def _muc(van: str, ten: str) -> str:
    i = van.find(ten)
    if i < 0:
        return ""
    j = van.find("\n## ", i + len(ten))
    return van[i: j if j > 0 else len(van)]


def _so(chuoi: str) -> Optional[float]:
    m = _SO.search(chuoi or "")
    return float(m.group(0).replace("−", "-").replace(",", ".")) if m else None


def _so_le(chuoi: str) -> int:
    m = _SO.search(chuoi or "")
    if not m or not re.search(r"[.,]", m.group(0)):
        return 0
    return len(re.split(r"[.,]", m.group(0))[1])


def _van_ban_nguon(p: Path) -> Optional[str]:
    if p.suffix.lower() in DUOI_VAN_BAN:
        return p.read_text(encoding="utf-8", errors="replace")
    if p.suffix.lower() == ".xlsx":
        try:
            import openpyxl  # noqa: PLC0415

            wb = openpyxl.load_workbook(p, read_only=True, data_only=True)
            return "\n".join(str(c) for ws in wb.worksheets for row in ws.iter_rows(values_only=True)
                             for c in row if c is not None)
        except Exception:  # noqa: BLE001 — không đọc được ⇒ None (báo «không đối chiếu được»)
            return None
    return None


def _co_trong_nguon(gia_tri: float, so_le: int, van_nguon: str) -> bool:
    nguong = 0.5 * 10 ** (-so_le) + 1e-9
    for m in _SO.finditer(van_nguon):
        try:
            x = float(m.group(0).replace("−", "-").replace(",", "."))
        except ValueError:
            continue
        if abs(x - gia_tri) <= nguong:
            return True
    return False


def uoc_luong_gan_da_tri(study: str, out_dir: Path) -> Optional[dict]:
    """{"chinh": [(ước lượng, cận dưới, cận trên)], "ca_day_du": [...]} của biến nhóm khi phân tích chính theo SAP là
    gán đa trị và G6 đã chạy được; None khi phân tích chính không phải gán đa trị hoặc không có biến nhóm."""
    import run_g7_auto as G7  # noqa: PLC0415 — cùng một nguồn quyết định «phân tích chính» với bản thảo

    tom = _doc_json(Path(out_dir) / "G6_analysis_summary.json")
    nhom = (tom.get("dac_ta_phan_tich") or {}).get("group")
    if not nhom or G7._phan_tich_chinh_g6(tom, G7._dac_ta_chinh_g6(Path(out_dir)),
                                          G7._sap_tom_tat(Path(out_dir), study)) != "mi":
        return None

    def lay(khoi: Any) -> List[Tuple[float, float, float]]:
        ra = []
        for x in (khoi.get("results") if isinstance(khoi, dict) else None) or []:
            ten, ci = str(x.get("variable") or ""), x.get("CI_95") or []
            uoc = next((x[k] for k in ("PR_adj", "OR_adj", "HR", "beta") if x.get(k) is not None), None)
            if (ten == nhom or ten.startswith(f"{nhom}_")) and uoc is not None and len(ci) == 2 and None not in ci:
                ra.append((float(uoc), float(ci[0]), float(ci[1])))
        return ra

    def lay_cox(c: Any) -> List[Tuple[float, float, float]]:  # HR của biến nhóm, hoặc của từng cặp nhóm
        return [(float(x["HR"]), float(x["CI_95"][0]), float(x["CI_95"][1]))
                for x in ((c.get("cap") or [c]) if isinstance(c, dict) else [])
                if x.get("HR") is not None and len(x.get("CI_95") or []) == 2]

    mi = tom.get("multiple_imputation") or {}
    chinh = lay_cox({"cap": mi["cap"]}) if mi.get("cap") else lay(mi)
    sv = tom.get("survival") or {}
    ca = [u for k in ("poisson_pr", "multivariate") for u in lay(tom.get(k))]
    if mi.get("model") == "cox_mi":  # 24/12/2026: số ca đầy đủ của mô hình Cox nằm ở khối sống còn
        ca = lay_cox(sv.get("adjusted") or sv.get("crude"))
    return {"chinh": chinh, "ca_day_du": ca} if chinh else None


#: câu/hàng nói rõ ước lượng là của phân tích ca đầy đủ
_NEU_CA_DAY_DU = re.compile(r"ca (?:đầy )?đủ|không (?:gán|điền|impute)|complete[- ]case|nhạy cảm|độ nhạy", re.I)


def _khop_ktc(m: "re.Match[str]", u: Tuple[float, float, float]) -> bool:
    return all(_bang_co(float(o.replace("−", "-").replace(",", ".")), _so_le(o), [g])
               for o, g in zip(m.groups(), u[1:]))


def cau_dung_nham_ca_day_du(van: str, ul: Optional[dict]) -> List[str]:
    """Câu (hoặc hàng bảng) trình khoảng tin cậy của phân tích ca đầy đủ mà không nói đó là ca đầy đủ, khi phân tích
    chính theo SAP là gán đa trị. Hai khoảng tin cậy trùng nhau ở số lẻ đã in ⇒ không phân biệt được, không báo."""
    if not ul:
        return []
    ra = []
    for cau in re.split(r"(?<=[.;])\s+|\n+", van):
        if _NEU_CA_DAY_DU.search(cau):
            continue
        for m in _KTC.finditer(cau):
            if any(_khop_ktc(m, u) for u in ul["ca_day_du"]) and not any(_khop_ktc(m, u) for u in ul["chinh"]):
                ra.append(" ".join(cau.split()))
                break
    return ra


def _chu_uoc_luong(ds: Sequence[Tuple[float, float, float]]) -> str:
    return "; ".join("{:.2f} (KTC 95% {:.2f}–{:.2f})".format(*u).replace(".", ",") for u in ds)


#: 24/12/2026 — độ lớn viết bằng CHỮ («giảm khoảng một phần ba nguy cơ tương đối») phải khớp tỷ số cùng dòng: bài tổng
#: quan gộp giả lập ghi «một phần ba» cho RR 0,75 (là một phần tư) mà G6.5, G7 và G8 đều xanh, vì mọi chốt cũ chỉ đối
#: chiếu CHỮ SỐ.
_SO_CHU = {"một": 1, "hai": 2, "ba": 3, "bốn": 4, "tư": 4, "năm": 5, "sáu": 6, "bảy": 7, "tám": 8, "chín": 9,
           "mười": 10}
_PHAN = (r"(?:(?P<tu>một|hai|ba|bốn|năm|sáu|bảy|tám|chín)\s+phần\s+(?P<mau>hai|ba|tư|bốn|năm|sáu|bảy|tám|chín|mười)"
         r"|(?P<nua>(?:một\s+)?nửa))")
#: «giảm … một phần ba» rồi tới «người/ca/số…» là nói tỷ lệ NGƯỜI, không phải mức giảm của tỷ số
_DO_LON_CHU = re.compile(r"\b(?P<chieu>giảm|tăng|thấp\s+hơn|cao\s+hơn)\b(?P<giua>[^|.;:()%]{0,60}?)\b" + _PHAN
                         + r"\b(?!\s+(?:số|người|bệnh\s+nhân|trường\s+hợp|ca|mẫu|đối\s+tượng)\b)", re.I)
#: nguy cơ TUYỆT ĐỐI, một so sánh khác («so với…»), tỷ lệ người («ở một nửa…»), liều thuốc ⇒ không so với tỷ số
_KHONG_TUONG_DOI = re.compile(r"tuyệt\s+đối|điểm\s+phần\s+trăm|so\s+với|\bở\b|\bliều\b", re.I)
_THUOC_DO_TY_SO = re.compile(r"\b[as]?(?:RR|OR|HR|PR|IRR)\b|tỷ\s+số\s+(?:nguy\s+cơ|chênh|tỷ\s+lệ|tỷ\s+suất)|"
                             r"nguy\s+cơ\s+tương\s+đối", re.I)
#: hai phân số quen dùng cạnh nhau (một phần tư · một phần ba) cách nhau 0,083 ⇒ lệch quá nửa khoảng ấy là gọi sai tên
#: phân số. 30/12/2026: mức 0,05 để lọt «một phần ba» cho RR 1,287 (tăng 29%, gần một phần tư hơn).
SAI_SO_DO_LON_CHU = 0.04


def do_lon_viet_sai(van: str, ty_so: Sequence[float]) -> List[str]:
    """Cụm «giảm/tăng khoảng <phân số>» trong `van` không khớp tỷ số NÀO của `ty_so` (sai chiều, hoặc độ lớn lệch quá
    `SAI_SO_DO_LON_CHU`). Mức giảm = 1 − tỷ số, mức tăng = tỷ số − 1."""
    ra: List[str] = []
    for m in _DO_LON_CHU.finditer(van):
        cum = " ".join(m.group(0).split())
        if _KHONG_TUONG_DOI.search(cum):
            continue
        phan = 0.5 if m.group("nua") else _SO_CHU[m.group("tu").casefold()] / _SO_CHU[m.group("mau").casefold()]
        dau = -1 if m.group("chieu").casefold().split()[0] in ("giảm", "thấp") else 1
        if not any(abs(dau * (t - 1) - phan) <= SAI_SO_DO_LON_CHU for t in ty_so):
            ra.append(f"«{cum}» không khớp " + " · ".join(
                f"tỷ số {t:g} ({'giảm' if t < 1 else 'tăng'} khoảng {abs(1 - t) * 100:.0f}% tương đối)" for t in ty_so))
    return ra


def _dong_ty_so(bang: List[List[str]]) -> List[Tuple[int, float, str]]:
    """(số dòng, tỷ số, ô «Ý nghĩa lâm sàng») của các dòng có thước đo là tỷ số trong Bảng kết quả chính."""
    if not bang or any(c not in bang[0] for c in COT_BANG_CHINH):
        return []
    vi = {c: bang[0].index(c) for c in COT_BANG_CHINH}
    ra = []
    for k, h in enumerate(bang[1:], 1):
        if len(h) == len(bang[0]) and _THUOC_DO_TY_SO.search(h[vi["Thước đo"]]):
            diem = _so(h[vi["Ước lượng điểm"]])
            if diem is not None and diem > 0:
                ra.append((k, diem, h[vi["Ý nghĩa lâm sàng"]]))
    return ra


def kiem_do_lon_chu(van: str, bang: List[List[str]]) -> List[str]:
    """Độ lớn viết bằng chữ: ô «Ý nghĩa lâm sàng» so với tỷ số CÙNG DÒNG; mục 2 so với mọi tỷ số của bảng (mục 2 có thể
    nói về một dòng phụ nên khớp một dòng là đủ). Bảng không có dòng tỷ số ⇒ không có gì để so."""
    dong = _dong_ty_so(bang)
    ra = [f"Bảng kết quả chính, dòng {k}: độ lớn viết bằng chữ sai — {x}"
          for k, t, o in dong for x in do_lon_viet_sai(o, [t])]
    if dong:
        ra += [f"mục 2: độ lớn viết bằng chữ sai — {x}"
               for x in do_lon_viet_sai(_muc(van, MUC[1]), [t for _k, t, _o in dong])]
    return ra


#: 24/12/2026 (đọc bài n-của-1) — lời nói kết quả «ổn định», «không phụ thuộc…» ở phân tích độ nhạy phải đúng với số:
#: hiệu chính −3,29 (−6,14 đến −0,45), bỏ chu kỳ cuối còn −1,65 (−5,11 đến 1,81) mà ô Ý nghĩa viết «ước lượng gộp ổn
#: định».
_LOI_VUNG = re.compile(
    r"(?:ước\s+lượng|kết\s+quả|kết\s+luận|hiệu\s+ứng|thay\s+đổi|tác\s+động)\b[^.;|]{0,50}?\b(?:ổn\s+định|vững|nhất\s+quán"
    r"|giữ\s+nguyên|không\s+(?:làm\s+)?đổi(?!\s+(?:chiều|hướng))|không\s+phụ\s+thuộc)|không\s+(?:làm\s+)?đổi\s+kết\s+luận"
    r"|cùng\s+kết\s+luận|liên\s+quan\s+(?:vẫn\s+)?còn\b", re.I)
#: câu tự nêu ngoại lệ («…, trừ khi bỏ chu kỳ cuối») thì không phải lời nói quá
_NEU_NGOAI_LE = re.compile(r"\b(?:trừ|ngoại\s+trừ|tuy\s+nhiên|nhưng|riêng|một\s+phần|yếu\s+hơn|không\s+còn"
                           r"|chưa\s+vững)\b", re.I)
_NOI_DO_NHAY = re.compile(r"độ\s+nhạy|nhạy\s+cảm|định\s+nghĩa\s+thay\s+thế", re.I)


def do_nhay_khac_ket_luan(study: str, out_dir: Path) -> List[dict]:
    """Phân tích độ nhạy có khoảng tin cậy khác phía với phân tích chính, từ ĐÚNG phép đối chiếu mà bản thảo dùng
    (`so_sanh_phan_nhom.doi_chieu_do_nhay` trên chỉ mục G6; bài so theo giới hạn không kém hơn, tương đương ⇒ [])."""
    import run_g7_auto as G7  # noqa: PLC0415 — cùng một nguồn với câu «Đối chiếu với phân tích chính» của bản thảo

    return G7._doi_chieu_do_nhay_g7(Path(out_dir), study).get("khac") or []


def _la_loi_vung(cau: str) -> bool:
    return bool(_LOI_VUNG.search(cau)) and not _NEU_NGOAI_LE.search(cau)


def loi_vung_viet_sai(van: str, khac: Sequence[dict]) -> List[str]:
    """Câu nói kết quả vững ở phân tích độ nhạy trong khi có phân tích đổi kết luận (`do_nhay_khac_ket_luan`)."""
    ma = ", ".join(dict.fromkeys(str(x["id"]) for x in khac))
    return [f"«{' '.join(c.split())[:140]}» trái với số: khoảng tin cậy khác phía với phân tích chính ở {ma}"
            for c in (re.split(r"(?<=[.;])\s+|\n", van) if khac else []) if _NOI_DO_NHAY.search(c) and _la_loi_vung(c)]


def kiem_loi_vung(van: str, bang: List[List[str]], khac: Sequence[dict]) -> List[str]:
    """Ô Ý nghĩa của từng phân tích độ nhạy và lời văn ngoài bảng không được nói «vững», «ổn định» khi số đã đổi. Dòng
    của bảng ghép với phân tích theo cột Nguồn kết quả và trị số ước lượng (một tệp có thể có hai cặp so sánh)."""
    ra = []
    vi = {c: bang[0].index(c) for c in COT_BANG_CHINH} if bang and all(c in bang[0] for c in COT_BANG_CHINH) else {}
    for k, h in enumerate(bang[1:] if vi else [], 1):
        if len(h) != len(bang[0]) or not _la_loi_vung(h[vi["Ý nghĩa lâm sàng"]]):
            continue
        o = h[vi["Ước lượng điểm"]]
        so = _so(o)
        if any(f"G6_{x['id']}_" in h[vi["Nguồn kết quả"]] and so is not None
               and _bang_co(so, _so_le(o), [x["do_nhay"]["uoc_luong"]]) for x in khac):
            ra.append(f"Bảng kết quả chính, dòng {k} («{h[vi['Kết cục']][:50]}»): nói kết quả vững nhưng khoảng tin "
                      f"cậy khác phía với phân tích chính — «{h[vi['Ý nghĩa lâm sàng']][:110]}»")
    return ra + loi_vung_viet_sai("\n".join(d for d in van.splitlines() if not d.lstrip().startswith("|")), khac)


#: 24/12/2026 (đọc bài thuần tập sống còn) — «239 biến cố trong 4300 người»: 239 là số biến cố của 3449 người đủ dữ
#: liệu, còn 4300 người có 300. Hai số đều có trong tệp G6 nên phép tra từng số không thấy gì sai.
_SO_DEM = r"(?<![\d.,])(?:\d{1,3}(?:\.\d{3})+|\d+)(?![\d.,]*\d)"
_NGUOI = r"(?:người(?:\s+(?:bệnh|tham\s+gia))?|bệnh\s+nhân)\b"
_BIEN_CO = r"biến\s+cố\b(?!\s+(?:bất\s+lợi|ngoại\s+ý|cạnh\s+tranh|nghiêm\s+trọng|theo\s+kế\s+hoạch))"
_CAP_NGUOI_BIEN_CO = (
    re.compile(rf"(?P<e>{_SO_DEM})\s+{_BIEN_CO}[^.;|()]{{0,30}}?\b(?:trong|trên|ở)\s+(?:tổng\s+)?(?:số\s+)?"
               rf"(?P<n>{_SO_DEM})\s+{_NGUOI}", re.I),
    re.compile(rf"(?P<n>{_SO_DEM})\s+{_NGUOI}\s*(?:[(,:]|có|với|ghi\s+nhận|gặp)\s*(?:(?:có|với|ghi\s+nhận)\s+)?"
               rf"(?P<e>{_SO_DEM})\s+{_BIEN_CO}", re.I))


def cap_nguoi_bien_co(out_dir: Path) -> Dict[int, Set[int]]:
    """{số người: các số biến cố đi cùng} của mọi phân tích sống còn trong tóm tắt G6 (mô hình ca đủ dữ liệu, mô hình
    sau gán đa trị, từng nhóm và tổng của Kaplan–Meier). Không có phân tích sống còn ⇒ rỗng (không có gì để so)."""
    ra: Dict[int, Set[int]] = {}

    def them(n: object, e: object) -> None:
        if isinstance(n, int) and isinstance(e, int):
            ra.setdefault(n, set()).add(e)

    for p in sorted(Path(out_dir).glob("G6*analysis_summary.json")):
        try:
            tom = json.loads(p.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        sv = tom.get("survival") if isinstance(tom, dict) else None
        if not isinstance(sv, dict):
            continue
        them(sv.get("n"), sv.get("n_events"))
        mi = tom.get("multiple_imputation")
        if isinstance(mi, dict) and mi.get("model") == "cox_mi" and isinstance(mi.get("n_total"), int):
            them(mi["n_total"] - int(mi.get("loai_thieu_thoi_gian") or 0), mi.get("n_events"))
        nhom = [v for v in ((tom.get("kaplan_meier") or {}).get("groups") or {}).values() if isinstance(v, dict)]
        for v in nhom:
            them(v.get("n"), v.get("n_events"))
        if nhom and all(isinstance(v.get(k), int) for v in nhom for k in ("n", "n_events")):
            them(sum(v["n"] for v in nhom), sum(v["n_events"] for v in nhom))
    return ra


def cap_nguoi_bien_co_sai(van: str, cap: Mapping[int, Set[int]]) -> List[str]:
    """Câu ghép số người với số biến cố của phân tích KHÁC. Số người không có trong `cap` ⇒ không so được, không báo."""
    ra: List[str] = []
    for mau in _CAP_NGUOI_BIEN_CO if cap else ():
        for m in mau.finditer(van):
            n, e = (int(m.group(k).replace(".", "")) for k in ("n", "e"))
            if n in cap and e not in cap[n]:
                ra.append(f"«{' '.join(m.group(0).split())}» ghép số của hai phân tích: {n} người có "
                          f"{' hoặc '.join(map(str, sorted(cap[n])))} biến cố theo tệp G6")
    return list(dict.fromkeys(ra))


def bang_ket_qua_chinh(study: str, out_dir: Path) -> List[List[str]]:
    """Bảng kết quả chính của bản diễn giải; vắng tệp hoặc vắng bảng ⇒ []."""
    try:
        van = duong_dan(study, out_dir).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return []
    return next((h for _d, _c, h in cac_bang(van) if all(c in h[0] for c in COT_BANG_CHINH)), [])


def ty_so_bang_chinh(study: str, out_dir: Path) -> List[float]:
    """Các tỷ số của Bảng kết quả chính trong bản diễn giải (vắng tệp/bảng ⇒ []) — G7 dùng để đọc Tóm tắt, Kết luận."""
    return [t for _k, t, _o in _dong_ty_so(bang_ket_qua_chinh(study, out_dir))]


def _kiem_bang_chinh(out_dir: Path, bang: List[List[str]], ra: List[str]) -> None:
    tieu_de = bang[0]
    thieu = [c for c in COT_BANG_CHINH if c not in tieu_de]
    if thieu:
        ra.append(f"Bảng kết quả chính thiếu cột: {', '.join(thieu)}")
        return
    vi = {c: tieu_de.index(c) for c in COT_BANG_CHINH}
    if len(bang) < 2:
        ra.append("Bảng kết quả chính chưa có dòng kết quả nào")
    dau_tp = set()
    # 16/12/2026 (loại 3/23 — biến thể case_report): báo cáo ca mô tả diễn tiến MỘT người bệnh — không có khoảng tin
    # cậy (CARE 2013; Murad 2018, PMID 29420178) ⇒ cột KTC ghi «—»; mọi thiết kế khác vẫn phải ghi hai cận.
    # 16/12/2026 (loại 4/23 — consensus_delphi): hội đồng chuyên gia chọn có chủ đích — tỷ lệ đồng ý mô tả ý kiến của
    # chính hội đồng, không suy rộng ra quần thể nên không có KTC (ACCORD 2024, PMID 38261576; Diamond 2014, PMID
    # 24581294)
    # 24/12/2026: đề tài định tính chọn mẫu có chủ đích — số bản gỡ băng mang chủ đề chỉ mô tả, không có KTC
    import gate_contract as GC  # noqa: PLC0415

    mo_ta_mot_ca = (bien_the_g1(out_dir) in ("case_report", "consensus_delphi")
                    or GC.resolve_design_code(Path(out_dir))[0] == "qualitative")
    for k, h in enumerate(bang[1:], 1):
        if len(h) != len(tieu_de):
            continue  # đã báo ở kiểm bảng chung
        uoc, ktc, p_val, nguon = h[vi["Ước lượng điểm"]], h[vi["KTC 95%"]], h[vi["p"]], h[vi["Nguồn kết quả"]]
        nhan = f"Bảng kết quả chính, dòng {k} («{h[vi['Kết cục']][:30]}»)"
        diem = _so(uoc)
        if diem is None:
            ra.append(f"{nhan}: ước lượng điểm không đọc được số")
            continue
        m = _KTC.search(ktc.replace("−", "-"))
        if not m and not (mo_ta_mot_ca and ktc.strip() == "—"):
            ra.append(f"{nhan}: KTC 95% phải ghi hai cận (vd «0,72–0,98»)")
            continue
        if m:
            duoi, tren = (float(x.replace(",", ".")) for x in m.groups())
            if not duoi <= diem <= tren:
                ra.append(f"{nhan}: ước lượng {uoc} nằm ngoài KTC 95% {ktc}")
        for o in (uoc, *(m.groups() if m else ())):
            mm = re.search(r"\d([.,])\d", o)
            if mm:
                dau_tp.add(mm.group(1))
        if p_val not in ("—", "N/A"):
            if re.fullmatch(r"<\s*0[.,]001", p_val.replace("\u00a0", " ")):
                pass
            else:
                pv = _so(p_val)
                if pv is None or not 0 <= pv <= 1:
                    ra.append(f"{nhan}: p «{p_val}» không hợp lệ (0–1, hoặc «< 0,001», hoặc «—»)")
                elif pv < 0.001:
                    ra.append(f"{nhan}: p «{p_val}» < 0,001 — ghi «< 0,001»")
        duong = nguon.strip().strip("`").strip()
        dp = Path(duong)
        o_goc = len(dp.parts) == 1 and bool(TEP_KET_QUA_GOC.fullmatch(duong))
        if (not duong or dp.is_absolute() or ".." in dp.parts
                or not (o_goc or any(duong.startswith(t + "/") for t in THU_MUC_KET_QUA))):
            ra.append(f"{nhan}: «Nguồn kết quả» phải là tệp trong {' hoặc '.join(THU_MUC_KET_QUA)}/ của đề tài, "
                      "hoặc tệp kết quả engine ghi ở gốc đề tài (G6…_table…/_analysis_summary.json/_ket_qua.md)")
            continue
        tep = Path(out_dir) / dp
        if not tep.is_file():
            ra.append(f"{nhan}: tệp nguồn {duong} không tồn tại")
            continue
        van_nguon = _van_ban_nguon(tep)
        if van_nguon is None:
            ra.append(f"{nhan}: không đối chiếu được số với {duong} (chỉ đọc txt/csv/tsv/json/md/log/xlsx)")
            continue
        for ten, o in (("ước lượng", uoc), *((("cận dưới", m.group(1)), ("cận trên", m.group(2))) if m else ())):
            gia = _so(o)
            if gia is not None and not _co_trong_nguon(gia, _so_le(o), van_nguon):
                ra.append(f"{nhan}: {ten} {o} không có trong {duong} — số phải chép đúng tệp kết quả")
    if len(dau_tp) > 1:
        ra.append("Bảng kết quả chính trộn dấu thập phân «,» và «.» — dùng một kiểu thống nhất")


def kiem(study: str, out_dir: Path, ma_thiet_ke: Optional[str] = None) -> List[str]:
    """Danh sách lỗi (rỗng = đạt) của bản diễn giải; thiếu tệp ⇒ LoiDauVao."""
    p = duong_dan(study, out_dir)
    if not p.is_file():
        raise LoiDauVao(f"không thấy {p.name} — dựng khung bằng lệnh «mau»")
    van = p.read_text(encoding="utf-8")
    ra: List[str] = []
    # Cấu trúc
    vi_tri = [van.find(m) for m in MUC]
    for m, k in zip(MUC, vi_tri):
        if k < 0:
            ra.append(f"thiếu mục «{m[3:]}»")
    co = [k for k in vi_tri if k >= 0]
    if co != sorted(co):
        ra.append("năm mục không đúng thứ tự 1→5")
    if "[CẦN" in van:
        ra.append(f"còn {van.count('[CẦN')} ô «[CẦN …]» chưa điền")
    if "cần bác sĩ kiểm chứng" not in van.casefold():
        ra.append("thiếu dòng «Cần bác sĩ kiểm chứng»")
    # Bảng biểu
    bang = cac_bang(van)
    for dong, chu_thich, hang in bang:
        if chu_thich.startswith("\0"):
            ra.append(f"bảng ở dòng {dong}: thiếu hàng gạch «|---|» dưới tiêu đề")
            chu_thich = chu_thich[1:]
        if not chu_thich:
            ra.append(f"bảng ở dòng {dong}: thiếu chú thích «Bảng N.» ngay trên bảng")
        so_cot = len(hang[0])
        for k, h in enumerate(hang[1:], 1):
            if len(h) != so_cot:
                ra.append(f"bảng ở dòng {dong}, hàng {k}: {len(h)} ô ≠ {so_cot} cột tiêu đề")
            elif any(not o for o in h):
                ra.append(f"bảng ở dòng {dong}, hàng {k}: có ô trống (không áp dụng thì ghi «—»)")
    muc1 = _muc(van, MUC[0])
    dau_muc1 = van.find(muc1) if muc1 else -1
    bang_chinh = [h for d, _c, h in bang if muc1 and dau_muc1 <= _vi_tri_dong(van, d) < dau_muc1 + len(muc1)]
    if not bang_chinh:
        ra.append("mục 1 không có Bảng kết quả chính")
    else:
        _kiem_bang_chinh(out_dir, bang_chinh[0], ra)
        ra += kiem_do_lon_chu(van, bang_chinh[0])
        ra += kiem_loi_vung(van, bang_chinh[0], do_nhay_khac_ket_luan(study, out_dir))
        ra += [f"cặp số sai: {x}" for x in cap_nguoi_bien_co_sai(van, cap_nguoi_bien_co(out_dir))]
        # 23/12/2026: thử nghiệm giả lập chốt gán đa trị (1,46) mà bảng diễn giải, Tóm tắt và Bàn luận nêu ước lượng
        # ca đầy đủ (1,42) như kết quả chính — mọi cổng vẫn xanh
        ul = uoc_luong_gan_da_tri(study, out_dir)
        if ul:
            hang = [" | ".join(h) for h in bang_chinh[0][1:]]
            if not any(_khop_ktc(m, u) for h in hang for m in _KTC.finditer(h) for u in ul["chinh"]):
                ra.append("Bảng kết quả chính không có ước lượng sau gán đa trị — phân tích chính theo SAP: "
                          + _chu_uoc_luong(ul["chinh"]))
            chinh = _chu_uoc_luong(ul["chinh"])
            ra += [f"trình ước lượng ca đầy đủ như kết quả chính (SAP chốt gán đa trị: {chinh}) — «{c[:110]}»"
                   for c in cau_dung_nham_ca_day_du("\n".join(hang) + "\n" + _muc(van, MUC[1]), ul)]
    ra.extend(kiem_y_nghia_lam_sang(out_dir, van, bang_chinh[0] if bang_chinh else None, ma_thiet_ke))
    # Văn phong (ngoài bảng)
    ngoai_bang = "\n".join(d for d in van.splitlines() if not d.lstrip().startswith("|"))
    for bt, ly_do in _CUM_QUA_MUC:
        if bt.search(ngoai_bang):
            ra.append(f"văn phong: {ly_do}")
    if ma_thiet_ke in THIET_KE_KHONG_CAN_THIEP:
        for bt, cum in _CUM_NHAN_QUA:
            if bt.search(ngoai_bang):
                ra.append(f"văn phong: {cum} — thiết kế {ma_thiet_ke} chỉ cho thấy LIÊN QUAN, không nhân quả")
    muc2 = _muc(van, MUC[1])
    if muc2 and "lâm sàng" not in muc2[len(MUC[1]):].casefold():
        ra.append("mục 2 chưa nói ý nghĩa LÂM SÀNG (tách khỏi ý nghĩa thống kê)")
    muc3 = _muc(van, MUC[2])
    if muc3 and not _DINH_DANH.search(muc3):
        ra.append("mục 3 chưa có PMID/DOI nào cho phần đối chiếu y văn")
    muc4 = _muc(van, MUC[3])
    if muc4 and "hạn chế" not in muc4[len(MUC[3]):].casefold():
        ra.append("mục 4 chưa nêu hạn chế")
    muc5 = _muc(van, MUC[4])
    if muc4:
        ra.extend(kiem_han_che_khai_quat(muc4[len(MUC[3]):], muc5[len(MUC[4]):] if muc5 else "", ma_thiet_ke))
    return ra


def _vi_tri_dong(van: str, so_dong: int) -> int:
    """Vị trí ký tự đầu dòng thứ `so_dong` (1-based)."""
    k = 0
    for _ in range(so_dong - 1):
        k = van.find("\n", k) + 1
    return k


def _thu_muc(study: str) -> Path:
    return BASE / "exports" / study


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Hợp đồng bản diễn giải kết quả G6-T3 (dựng khung + kiểm).")
    sub = ap.add_subparsers(dest="lenh", required=True)
    a = sub.add_parser("mau", help="dựng khung G6_DIEN_GIAI_<mã>.md (không ghi đè)")
    a.add_argument("--study", required=True)
    a = sub.add_parser("kiem", help="kiểm số liệu · văn phong · bảng biểu")
    a.add_argument("--study", required=True)
    a.add_argument("--thiet-ke", default=None, help="mã thiết kế (mặc định suy từ hồ sơ đề tài)")
    a.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    out_dir = _thu_muc(args.study)
    if not out_dir.is_dir():
        print(f"❌ Không thấy thư mục đề tài exports/{args.study}", file=sys.stderr)
        return 2
    try:
        if args.lenh == "mau":
            p = sinh_mau(args.study, out_dir)
            print(f"✅ Đã dựng khung {p.name} — điền rồi chạy «kiem». Cần bác sĩ kiểm chứng.")
            return 0
        tk = args.thiet_ke
        if tk is None:
            try:
                sys.path.insert(0, str(BASE / "tools"))
                import skill_standards as SK  # noqa: PLC0415

                tk = SK.dac_ta_thiet_ke(out_dir).get("design_code")
            except Exception:  # noqa: BLE001 — không suy được ⇒ bỏ kiểm ngôn ngữ nhân quả
                tk = None
        loi = kiem(args.study, out_dir, tk)
    except LoiDauVao as exc:
        print(f"❌ {exc}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps({"study": args.study, "thiet_ke": tk, "dat": not loi, "loi": loi}, ensure_ascii=False,
                         indent=2))
    else:
        print(("✅ Bản diễn giải đạt kiểm máy (số liệu · văn phong · bảng biểu)" if not loi
               else f"🔴 {len(loi)} lỗi:") + ("" if not loi else "\n" + "\n".join(f"  - {x}" for x in loi)))
        print("Kiểm máy không thay người đọc — ý nghĩa lâm sàng và trích dẫn do người chấm chéo. "
              "Cần bác sĩ kiểm chứng.")
    return 1 if loi else 0


if __name__ == "__main__":
    sys.exit(main())
