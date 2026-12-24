#!/usr/bin/env python3
"""Nguồn sự thật (canon) của skill `nghien-cuu-y-khoa-chuan-quoc-te`.

Module này mã hoá các chuẩn của skill để CHUỖI cổng tự động (run_g*_auto.py)
tuân thủ ĐÚNG mẫu/checklist của skill một cách tự động, thay vì để Claude tự
đối chiếu thủ công mỗi lần. Bao gồm:

- 5 NHÃN TRẠNG THÁI bắt buộc khi soạn hồ sơ.
- Mẫu ĐỀ CƯƠNG 18 mục và 24 thành phần protocol lõi (nâng 06/09/2026 từ 16/20:
  thêm Tổng quan tài liệu & khung lý thuyết, Dự kiến kết quả & khung bảng trống;
  cùng ngày thêm P24 can thiệp/đối chứng-ngẫu nhiên hoá-làm mù chỉ RCT;
  xem CHANGELOG_V10.md của skill).
- Định nghĩa 10 CỔNG CHẤT LƯỢNG của skill (G0-G9): điều kiện tối thiểu + sản
  phẩm bắt buộc (SKILL.md).
- BẢN ĐỒ CHUẨN BÁO CÁO theo mã thiết kế (references/02_ban_do_chuan_bao_cao.md).
- QUY TẮC KẾT LUẬN "sẵn sàng" (SKILL.md §Cổng chất lượng).
- Tham chiếu PHÁP LÝ/ĐẠO ĐỨC Việt Nam + quốc tế, kèm cờ [CẦN KIỂM CHỨNG NGUỒN
  CHÍNH THỨC] theo đúng Quy tắc 7 của skill.

QUAN TRỌNG — HAI HỆ ĐÁNH SỐ CỔNG KHÁC NHAU:
  Chuỗi pipeline (run_g*_auto.py) và skill DÙNG CHUNG nhãn G0-G9 nhưng Ý NGHĨA
  KHÁC nhau ở một số chỉ số. Ví dụ: pipeline G2 = Đạo đức IRB, nhưng skill G3 =
  Đạo đức. Pipeline G3/G4 = Cỡ mẫu/SAP, nhưng skill G2 = Protocol. Vì vậy phải
  DÙNG bản đồ chéo PIPELINE_TO_SKILL_GATE dưới đây, KHÔNG ghép 1-1 theo số.

Nguồn skill tham chiếu (phiên bản 5.2, ngày skill tự ghi 2026-06-06 — xem
MANIFEST.md của skill). Khi trích luật/tiêu chuẩn để KẾT LUẬN, luôn kiểm nguồn
chính thức; nếu chưa kiểm được thì giữ nguyên cờ [CẦN KIỂM CHỨNG NGUỒN CHÍNH THỨC].
"""

from __future__ import annotations

import re

# Windows: stdout mặc định cp1252 giết print() tiếng Việt — ép UTF-8 (chốt BH55/R4)
import sys as _sys_r4
import unicodedata
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Tuple

import placeholder_contract as PC

# Gốc repo y khoa — một biến để test trỏ sang thư mục tạm (không đọc exports/ thật khi kiểm).
_GOC_REPO = Path(__file__).resolve().parents[1]

for _s_r4 in (_sys_r4.stdout, _sys_r4.stderr):
    try:
        _s_r4.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

# ════════════════════════════════════════════════════════════════════════════
# 1. NĂM NHÃN TRẠNG THÁI (SKILL.md §Trạng thái bắt buộc khi soạn hồ sơ)
# ════════════════════════════════════════════════════════════════════════════

# Mỗi ô thông tin trong hồ sơ phải mang đúng MỘT trong 5 nhãn này.
STATUS_TAGS: Dict[str, str] = {
    "DA_CUNG_CAP": "[ĐÃ CUNG CẤP]",           # lấy từ hồ sơ/dữ liệu người dùng gửi
    "DA_KIEM_CHUNG": "[ĐÃ KIỂM CHỨNG]",       # đã đối chiếu nguồn chính thức
    "CAN_BO_SUNG": "[CẦN BỔ SUNG]",           # thiếu thông tin để hoàn thiện
    "CAN_XAC_NHAN_DON_VI": "[CẦN XÁC NHẬN TẠI ĐƠN VỊ]",  # phụ thuộc BV/IRB/cơ quan
    "DU_THAO": "[DỰ THẢO]",                    # chưa được phê duyệt/chưa khoá
}

# Cờ đặc biệt theo Quy tắc 7: dùng khi CHƯA kiểm được nguồn chính thức của
# chuẩn/luật/đăng ký/yêu cầu tạp chí.
TAG_CAN_KIEM_CHUNG_NGUON = "[CẦN KIỂM CHỨNG NGUỒN CHÍNH THỨC]"

# Danh sách phẳng mọi nhãn hợp lệ (dùng cho validator check_de_cuong.py).
VALID_STATUS_TAGS: Tuple[str, ...] = tuple(STATUS_TAGS.values()) + (
    TAG_CAN_KIEM_CHUNG_NGUON,
)


# Phiên bản Tuyên ngôn Helsinki DÙNG CHUNG cho mọi cổng in câu tuân thủ (04/10/2026, soát từng cổng G7-04): G7 từng in
# «Helsinki 2013» trong khi G2 (STANDARDS_BASIS) và G10 dùng bản 2024 — một đề tài nói hai phiên bản khác nhau.
TUYEN_NGON_HELSINKI = "Tuyên ngôn Helsinki 2024 (WMA)"


def is_valid_status_tag(tag_text: str) -> bool:
    """Kiểm 1 chuỗi nhãn (vd '[ĐÃ CUNG CẤP]') có thuộc bộ nhãn skill hợp lệ."""
    return tag_text.strip() in VALID_STATUS_TAGS


# ════════════════════════════════════════════════════════════════════════════
# 2. MẪU ĐỀ CƯƠNG 18 MỤC (templates/01_mau_de_cuong_tong_the.md)
# ════════════════════════════════════════════════════════════════════════════
#
# NÂNG 16 → 18 MỤC (06/09/2026). Đo trên đề tài thật C1a: khuôn 16 mục không có
# chương "Tổng quan tài liệu" (hội đồng đạo đức/khoa học trong nước và SPIRIT 2025
# "Background and rationale" đều đòi), không có chỗ cho "khung lý thuyết/mô hình
# khái niệm" (bắt buộc với đề tài HSR/hành vi/định tính — chính C1a dùng
# SERVQUAL/PSQ-18) và không có mục "Dự kiến kết quả/khung bảng trống" (quy ước
# đề cương trong nước). Bản đề cương viết tay của C1a ĐÃ có cả ba, nhưng khuôn
# canonical + validator chưa đòi ⇒ đề cương do G10 lắp ráp giao hội đồng sẽ thiếu.
# Đánh số lại toàn bộ mục sau vị trí chèn; MỌI nơi tiêu thụ phải lấy số/tiêu đề
# qua de_cuong_heading()/de_cuong_sub_heading() — không viết cứng "# 12. ..." nữa.

# Mỗi phần tử: (số mục, tiêu đề, danh sách tiểu mục). Tiểu mục rỗng = không có.
DE_CUONG_SECTIONS: List[Tuple[str, str, List[str]]] = [
    ("1", "Tóm tắt", []),
    ("2", "Đặt vấn đề", []),
    ("3", "Tổng quan tài liệu và khung lý thuyết", []),
    ("4", "Câu hỏi nghiên cứu và giả thuyết", []),
    ("5", "Mục tiêu", ["5.1. Mục tiêu chung", "5.2. Mục tiêu cụ thể"]),
    ("6", "Thiết kế và bối cảnh", []),
    ("7", "Đối tượng nghiên cứu",
     ["7.1. Tiêu chuẩn chọn", "7.2. Tiêu chuẩn loại", "7.3. Tuyển mẫu"]),
    ("8", "Biến số và kết cục", []),
    ("9", "Cỡ mẫu", []),
    ("10", "Công cụ và quy trình thu thập", []),
    ("11", "Quản trị dữ liệu và bảo mật", []),
    ("12", "Kế hoạch phân tích thống kê", []),
    ("13", "Dự kiến kết quả và khung bảng trống", []),
    ("14", "Sai lệch, hạn chế và kiểm soát", []),
    ("15", "Đạo đức nghiên cứu", []),
    ("16", "Kế hoạch phổ biến kết quả/ứng dụng", []),
    ("17", "Tiến độ và nguồn lực", []),
    ("18", "Tài liệu tham khảo Vancouver/NLM", []),
]

# Khoá ỔN ĐỊNH cho từng mục (thứ tự = DE_CUONG_SECTIONS). Builder của G10 gọi
# theo khoá, số mục suy ra từ vị trí ⇒ lần đổi khuôn sau chỉ sửa MỘT chỗ.
DE_CUONG_SECTION_KEYS: Tuple[str, ...] = (
    "tomtat", "datvande", "tongquan", "cauhoi", "muctieu", "thietke",
    "doituong", "bienso", "comau", "congcu", "quantri_dulieu", "sap",
    "dukien_ketqua", "sailech", "daoduc", "phobien", "tiendo", "tltk",
)
assert len(DE_CUONG_SECTION_KEYS) == len(DE_CUONG_SECTIONS), (
    "DE_CUONG_SECTION_KEYS phải khớp 1-1 với DE_CUONG_SECTIONS"
)


def de_cuong_section(key: str) -> Tuple[str, str, List[str]]:
    """(số, tiêu đề, tiểu mục) của một mục theo khoá ổn định; KeyError nếu sai khoá."""
    try:
        idx = DE_CUONG_SECTION_KEYS.index(key)
    except ValueError as exc:
        raise KeyError(f"Khoá mục đề cương không tồn tại: {key!r}") from exc
    return DE_CUONG_SECTIONS[idx]


def de_cuong_heading(key: str) -> str:
    """Tiêu đề Markdown cấp 1 đúng số hiệu canonical, vd '# 3. Tổng quan tài liệu…'."""
    num, title, _ = de_cuong_section(key)
    return f"# {num}. {title}"


def de_cuong_sub_heading(key: str, index: int) -> str:
    """Tiêu đề cấp 2 của tiểu mục thứ `index` (0-based), vd '## 5.1. Mục tiêu chung'."""
    _, _, subs = de_cuong_section(key)
    return f"## {subs[index]}"


def de_cuong_dynamic_sub_heading(key: str, suffix: str, title: str) -> str:
    """Tiêu đề cấp 2 PHÁI SINH từ số mục cha hiện tại + hậu tố tự do, vd
    '## 6.2. Can thiệp và đối chứng (TIDieR)' khi `key='thietke'`, `suffix='2'`.

    KHÁC `de_cuong_sub_heading()`: không đòi đăng ký trước trong
    `DE_CUONG_SECTIONS[i][2]` — dùng cho tiểu mục CÓ ĐIỀU KIỆN theo thiết kế
    (vd chỉ RCT mới có ngẫu nhiên hoá/làm mù), nên KHÔNG bị validator/test coi
    là "luôn phải có" ở mọi thiết kế. Vẫn PHÁI SINH số cha từ khoá ổn định —
    mục cha đổi số thì tiểu mục tự theo, không viết cứng số nguyên."""
    num, _, _ = de_cuong_section(key)
    return f"## {num}.{suffix}. {title}"

# Phụ lục bắt buộc kèm đề cương (templates/01 §Phụ lục).
DE_CUONG_PHU_LUC: List[str] = [
    "Ma trận mục tiêu – biến – phân tích – bảng",
    "CRF/phiếu khảo sát",
    "Phiếu đồng thuận (ICF)",
    "Data dictionary",
    "SAP (Kế hoạch phân tích thống kê)",
    "Checklist reporting guideline",
]

# Các thành phần NỘI DUNG của một protocol y khoa (23 từ 06/09/2026; trước đó 20).
# Một đề cương có thể giữ bố cục chương theo hồ sơ trong nước, nhưng validator phải
# chứng minh đủ MỌI thành phần này; số chương không thay thế độ đầy đủ nội dung.
# Mã P là HỢP ĐỒNG DỮ LIỆU (nằm trong study_meta, checkpoint, báo cáo, test):
# CHỈ THÊM VÀO CUỐI, KHÔNG BAO GIỜ ĐÁNH SỐ LẠI — vì vậy P21–P23 đứng sau P20
# "Tài liệu tham khảo" dù về nội dung chúng thuộc phần đầu/giữa đề cương.
PROTOCOL_CORE_ITEMS: Tuple[Tuple[str, str], ...] = (
    ("P01", "Trang bìa, mã đề tài, phiên bản và ngày"),
    ("P02", "Tóm tắt protocol"),
    ("P03", "Bối cảnh và lý do nghiên cứu"),
    ("P04", "Câu hỏi nghiên cứu và giả thuyết"),
    ("P05", "Mục tiêu chính và mục tiêu phụ"),
    ("P06", "Thiết kế, bối cảnh và thời gian"),
    ("P07", "Đối tượng, tiêu chuẩn chọn và loại"),
    ("P08", "Tuyển mẫu và quy trình đồng thuận"),
    ("P09", "Phơi nhiễm, can thiệp hoặc đánh giá"),
    ("P10", "Kết cục và định nghĩa vận hành"),
    ("P11", "Biến số, yếu tố nhiễu và biến tương tác"),
    ("P12", "Cỡ mẫu và giả định"),
    ("P13", "Thu thập dữ liệu và quản lý chất lượng"),
    ("P14", "Quản trị dữ liệu và bảo mật"),
    ("P15", "Kế hoạch phân tích thống kê"),
    ("P16", "Sai lệch, hạn chế dự kiến và biện pháp giảm thiểu"),
    ("P17", "Đạo đức và an toàn"),
    ("P18", "Đăng ký và phổ biến kết quả"),
    ("P19", "Tiến độ, nhân lực và kinh phí"),
    ("P20", "Tài liệu tham khảo và phụ lục"),
    # THÊM 06/09/2026 — ba thành phần khuôn 16 mục/20 thành phần cũ không đòi:
    ("P21", "Tổng quan tài liệu: tổng hợp nghiên cứu trước, điểm đồng thuận và bất đồng"),
    ("P22", "Khung lý thuyết hoặc mô hình khái niệm (hoặc nêu rõ không áp dụng, có lý do)"),
    ("P23", "Dự kiến kết quả và khung bảng trống (dummy tables), không số liệu"),
    # THÊM 06/09/2026: SPIRIT 2025 mục 9b/11/15a/15d/18/21-24 (can thiệp/đối
    # chứng TIDieR, ngẫu nhiên hoá, làm mù, lịch trình, PPI) — trước đây §6
    # chỉ có tên thiết kế, không có chỗ cho các mục này. Chỉ RCT; thiết kế
    # khác hợp lệ khi nêu rõ không áp dụng (khuôn giống P22).
    ("P24", "Can thiệp/đối chứng (TIDieR), ngẫu nhiên hoá-làm mù và lịch trình "
            "— chỉ RCT (hoặc nêu rõ không áp dụng, có lý do)"),
)

# Các nội dung phải được làm rõ thêm theo thiết kế. Đây là bản đồ tối thiểu để
# G10 sinh gói quyết định; checklist chi tiết vẫn phải đối chiếu nguồn chính
# thức trước khi nộp.
DESIGN_PROTOCOL_REQUIREMENTS: Dict[str, Tuple[str, ...]] = {
    "cross_sectional": (
        "Khung chọn mẫu và xử lý không đáp ứng",
        "Công cụ khảo sát/PROM, bản quyền và quy tắc chấm điểm khi áp dụng",
        "STROBE; CROSS/COSMIN/RECORD khi phù hợp",
    ),
    "case_control": (
        "Định nghĩa ca và chứng, nguồn tuyển và matching khi áp dụng",
        "Cửa sổ phơi nhiễm và kiểm soát recall/selection bias",
        "STROBE",
    ),
    "cohort": (
        "Mốc bắt đầu theo dõi, lịch follow-up và tiêu chí kiểm duyệt",
        "Xử lý mất theo dõi và time-varying exposure khi áp dụng",
        "STROBE; RECORD khi dùng dữ liệu thường quy",
    ),
    "rct": (
        "Can thiệp và comparator đủ chi tiết để tái lập",
        "Randomization, allocation concealment và blinding",
        "Harms, monitoring, stopping rules và lịch SPIRIT",
        "Đăng ký trial trước tuyển mẫu; SPIRIT 2025 và CONSORT 2025",
    ),
    "non_randomized": (
        "Mô tả can thiệp/comparator và cách phân nhóm",
        "Kiểm soát confounding by indication và ROBINS-I",
        "TREND hoặc STROBE phù hợp",
    ),
    "diagnostic": (
        "Index test, reference standard và ngưỡng định trước",
        "Blinding giữa index test/reference standard",
        "Spectrum/verification bias và bảng 2x2",
        "STARD/STARD-AI khi phù hợp; QUADAS-3 hiện hành ở mức từng ước lượng",
    ),
    "prediction": (
        "Định nghĩa target outcome và thời điểm dự báo",
        "Cỡ mẫu theo số biến/biến cố và xử lý overfitting",
        "Internal/external validation, calibration, discrimination và utility",
        "TRIPOD+AI; PROBAST+AI khi phù hợp",
    ),
    "systematic_review": (
        "Tiêu chí chọn nghiên cứu và chiến lược tìm kiếm tái lập",
        "Quy trình sàng lọc/trích xuất kép và risk of bias",
        "Kế hoạch tổng hợp, heterogeneity, sensitivity và certainty",
        "PRISMA-P; PROSPERO/OSF khi phù hợp",
    ),
    "qualitative": (
        "Sampling, information power/bão hòa và reflexivity",
        "Quy trình ghi âm, phiên mã, mã hóa và audit trail",
        "COREQ hoặc SRQR",
    ),
    "mixed_methods": (
        "Lý do mixed-method và thứ tự/ưu tiên hai nhánh",
        "Điểm tích hợp, joint display và meta-inference",
        "Checklist cho từng nhánh",
    ),
    "quality_improvement": (
        "Phân định QI hay research tại đơn vị",
        "Chỉ số outcome/process/balancing và kế hoạch PDSA/SPC",
        "SQUIRE 2.0",
    ),
    "economic": (
        "Perspective, time horizon, discounting và currency year",
        "Nguồn chi phí/utility và uncertainty analysis",
        "CHEERS 2022",
    ),
}

# Chuẩn tối thiểu cho bảng/hình trong đề cương và bản thảo khoa học.
# Mỗi đề cương G10 phải có danh mục này để tránh bản thảo thiếu Table 1/flowchart/
# biểu đồ chính hoặc thiếu caption/trục/đơn vị khi đi từ SAP sang manuscript.
DISPLAY_ITEM_CHECKLIST: Tuple[str, ...] = (
    "Caption tự giải thích được, nêu rõ dân số/phân nhóm/thời điểm.",
    "Mọi bảng/hình có N/mẫu số hoặc n phân tích; nêu thiếu dữ liệu nếu có.",
    "Bảng có đơn vị, thang đo, số chữ số thập phân và chú thích viết tắt.",
    "Hình có nhãn trục, đơn vị, chú giải, thang đo; không dùng màu làm kênh duy nhất.",
    "Ước lượng chính đi kèm 95% CI/KTC 95% và p-value khi phù hợp với SAP.",
    "Không lặp cùng một thông tin chi tiết ở cả văn bản, bảng và hình.",
)

DISPLAY_ITEM_CORE: Tuple[Tuple[str, str, str], ...] = (
    ("Bảng 1", "Đặc điểm nền/đặc điểm mẫu",
     "N, n (%), trung bình ± ĐLC hoặc trung vị [IQR], đơn vị, thiếu dữ liệu."),
    ("Bảng 2", "Kết cục chính/phân tích chính",
     "Ước lượng hiệu ứng hoặc tỷ lệ chính, 95% CI/KTC 95%, p-value theo SAP."),
    ("Hình 1", "Sơ đồ dòng người tham gia/nghiên cứu",
     "CONSORT/STROBE/PRISMA/STARD flow; n tuyển, loại, phân tích, lý do loại."),
)

DISPLAY_ITEM_BY_DESIGN: Dict[str, Tuple[str, str]] = {
    # 22/11/2026: bản cắt ngang CHỈ MÔ TẢ — bản có «forest plot yếu tố liên quan» chỉ dùng khi đề tài có mục tiêu phân
    # tích (DISPLAY_ITEM_CAT_NGANG_PHAN_TICH, chọn qua hinh_theo_thiet_ke()).
    "cross_sectional": (
        "Biểu đồ phân bố kết cục chính",
        "Trục có đơn vị; hiển thị n/mẫu số; 95% CI cho tỷ lệ.",
    ),
    "case_control": (
        "Forest plot OR hiệu chỉnh cho phơi nhiễm chính",
        "OR/aOR, 95% CI, nhóm tham chiếu, biến điều chỉnh theo SAP.",
    ),
    "cohort": (
        "Kaplan-Meier/forest plot HR hoặc biểu đồ nguy cơ tích lũy",
        "Số at-risk theo mốc thời gian, HR/aHR, 95% CI, log-rank nếu phù hợp.",
    ),
    "rct": (
        "Forest plot hiệu quả điều trị hoặc biểu đồ kết cục chính",
        "ITT/PP, effect size, 95% CI, harms nếu là kết cục an toàn.",
    ),
    "diagnostic": (
        "ROC curve + bảng 2x2 ở ngưỡng định trước",
        "AUC, 95% CI, sensitivity/specificity, threshold, reference standard.",
    ),
    "prediction": (
        "Calibration plot/ROC/decision curve",
        "AUC/C-statistic, calibration slope/intercept, net benefit, 95% CI.",
    ),
    "systematic_review": (
        "Forest plot kết quả gộp",
        "Effect measure, 95% CI, I², τ², mô hình fixed/random theo protocol.",
    ),
    "quality_improvement": (
        "Run chart/SPC chart theo thời gian",
        "Trục thời gian, baseline, center line/control limits, chú thích can thiệp.",
    ),
    "economic": (
        "Cost-effectiveness plane hoặc acceptability curve",
        "Perspective, currency/year, ICER/NMB, uncertainty intervals.",
    ),
    "mixed_methods": (
        "Joint display tích hợp định lượng-định tính",
        "Nguồn dữ liệu, theme, chỉ số định lượng, inference tích hợp.",
    ),
    "qualitative": (
        "Sơ đồ chủ đề/conceptual framework",
        "Nguồn trích dẫn ẩn danh, theme/subtheme, audit trail/reflexivity.",
    ),
}

# Hình 2 của cắt ngang CÓ mục tiêu phân tích yếu tố/mối liên quan.
DISPLAY_ITEM_CAT_NGANG_PHAN_TICH: Tuple[str, str] = (
    "Biểu đồ phân bố/kết cục chính hoặc forest plot yếu tố liên quan",
    "Trục có đơn vị; hiển thị n/mẫu số; 95% CI cho tỷ lệ/OR/PR nếu có.",
)
_HINH_MAC_DINH: Tuple[str, str] = (
    "Biểu đồ/đồ thị phân tích chính theo thiết kế thật",
    "Chọn loại hình theo SAP; trục/đơn vị/n/95% CI phải đầy đủ.",
)


def hinh_theo_thiet_ke(design_code: Optional[str], objectives: Any = None) -> Tuple[str, str]:
    """(tên, yêu cầu) Hình 2 của danh mục bảng/hình theo thiết kế VÀ mục tiêu G1 (22/11/2026).

    Cắt ngang chỉ có «forest plot yếu tố liên quan» khi ít nhất một mục tiêu là phân tích
    (`co_muc_tieu_phan_tich`, cùng điều kiện với nhãn thiết kế); cắt ngang chỉ mô tả ⇒ biểu đồ phân bố kết cục chính.
    """
    code = canonical_design_code(design_code)
    if code == "cross_sectional" and co_muc_tieu_phan_tich(objectives):
        return DISPLAY_ITEM_CAT_NGANG_PHAN_TICH
    return DISPLAY_ITEM_BY_DESIGN.get(code or "", _HINH_MAC_DINH)


# Chuẩn tuân thủ quốc tế tối thiểu cho báo cáo/bài báo khoa học. G10 dùng bảng
# này để sinh ma trận bắt buộc; check_de_cuong.py dùng R8 để không cho đề cương
# PASS nếu thiếu lớp minh bạch/tái lập/ICH-GCP.
INTERNATIONAL_REPORTING_GUIDELINES: Tuple[str, ...] = (
    "CONSORT",
    "STROBE",
    "PRISMA",
    "STARD",
    "TRIPOD",
    "SPIRIT",
    "CHEERS",
    "CARE",
    "SQUIRE",
)

INTERNATIONAL_COMPLIANCE_CORE: Tuple[Tuple[str, str, str], ...] = (
    ("Reporting guideline",
     "EQUATOR map: CONSORT/STROBE/PRISMA/STARD/TRIPOD/SPIRIT/CHEERS/CARE/SQUIRE",
     "Checklist đúng thiết kế, điền từng mục, nêu số trang/dòng trong bản thảo."),
    ("Ethics + ICH-GCP",
     "Helsinki, ICH-GCP E6(R3), IRB/EC approval, informed consent, trial registration khi cần",
     "Số IRB thật, ngày duyệt, consent/waiver, đăng ký nghiên cứu; không để AI tự phê duyệt."),
    ("Protocol + SAP",
     "Protocol định trước, SAP khóa trước khi xem dữ liệu, mọi deviation được log",
     "Protocol version, SAP lock certificate, amendment/deviation log, seed/phần mềm phân tích."),
    ("Transparency",
     "Data availability, code availability, funding, COI, AI disclosure, authorship/CRediT",
     "Tuyên bố dữ liệu/mã nguồn, nguồn tài trợ, ICMJE COI, khai báo AI, đóng góp tác giả."),
    ("Reliability",
     "Nguồn truy nguyên PMID/DOI, kiểm định công cụ, QC dữ liệu, phân tích đúng SAP",
     "Citation ledger, data dictionary, query log, lock memo, output đối chiếu với SAP."),
    ("Reproducibility",
     "Syntax tái lập, environment/package versions, raw-to-analysis provenance, fixed seed khi mô phỏng",
     "Script, session info/requirements, README tái chạy, hash artifact, không chỉnh tay kết quả."),
)

# Bảng kiểm hoàn thành kỹ thuật theo đặc tả "Codex hoàn thiện nghiên cứu y khoa":
# chỉ được ghi HOÀN THÀNH KỸ THUẬT khi không còn lỗi nghiêm trọng và mọi quyết
# định cần chủ nhiệm/IRB/thống kê viên đã có bằng chứng thật.
RESEARCH_COMPLETION_STEPS: Tuple[Tuple[str, str, str], ...] = (
    ("B1", "Tiếp nhận và khóa phạm vi",
     "Tên đề tài, mục tiêu, câu hỏi, giả thuyết, thiết kế đã khóa; không tự ý đổi."),
    ("B2", "Kiểm tra tính khả thi",
     "FINER, tuyển mẫu, đo lường, nhân lực/kinh phí/thời gian, nguy cơ IRB."),
    ("B3", "Kiểm tra câu hỏi và thiết kế",
     "PICO/PECO/PICOT, mục tiêu, giả thuyết, thiết kế, kết luận dự kiến nhất quán."),
    ("B4", "Hoàn thiện phương pháp",
     "Đối tượng, chọn mẫu, cỡ mẫu, biến số, công cụ, QC, dữ liệu thiếu, bảo mật."),
    ("B5", "Hoàn thiện phân tích thống kê",
     "SAP trước dữ liệu, mô tả/đơn biến/đa biến, giả định, nhiễu, 95% CI, ý nghĩa lâm sàng."),
    ("B6", "Kiểm tra đạo đức",
     "Nguy cơ-lợi ích, consent, rút lui, bảo mật, nhóm dễ tổn thương, COI, liêm chính."),
    ("B7", "Kiểm tra tính nhất quán",
     "Ma trận mục tiêu-câu hỏi-biến-công cụ-phân tích-bảng-kết luận; không vượt thiết kế."),
    ("B8", "Phản biện độc lập",
     "Ba phản biện: phương pháp, thống kê, lâm sàng/đạo đức; quyết định và sửa cụ thể."),
    ("B9", "Tạo bộ đầu ra hoàn chỉnh",
     "Bộ hồ sơ đủ để hội đồng khoa học/đạo đức, triển khai, phân tích, báo cáo, công bố."),
    ("B10", "Kiểm định cuối",
     "Chỉ HOÀN THÀNH KỸ THUẬT khi mọi lỗi nghiêm trọng đã xử lý hoặc được chủ nhiệm quyết định."),
)

RESEARCH_OUTPUT_PACKAGE_ITEMS: Tuple[str, ...] = (
    "Tóm tắt nghiên cứu",
    "Đề cương nghiên cứu hoàn chỉnh",
    "Thuyết minh nghiên cứu hoàn chỉnh",
    "Tổng quan tài liệu có trích dẫn",
    "Bảng biến số và định nghĩa hoạt động",
    "Phiếu thu thập số liệu/bảng hỏi",
    "Hướng dẫn sử dụng phiếu",
    "Kế hoạch phân tích thống kê",
    "Kế hoạch quản lý dữ liệu",
    "Hồ sơ đạo đức nghiên cứu",
    "Bảng kiểm báo cáo theo hướng dẫn phù hợp",
    "Báo cáo phản biện ba vai trò",
    "Danh mục vấn đề còn tồn tại",
    "Nhật ký thay đổi phiên bản",
    "Danh mục tài liệu tham khảo đã kiểm tra",
    "Bản cuối cùng sẵn sàng để nhà nghiên cứu thẩm định",
)

FINAL_TECHNICAL_CHECKS: Tuple[str, ...] = (
    "Mục tiêu đã được đo lường đầy đủ",
    "Thiết kế trả lời được câu hỏi nghiên cứu",
    "Cỡ mẫu có cơ sở",
    "Biến số có định nghĩa rõ ràng",
    "Phiếu thu thập số liệu đầy đủ",
    "Phân tích thống kê phù hợp",
    "Sai lệch và nhiễu được kiểm soát",
    "Không còn nguy cơ vi phạm đạo đức nghiêm trọng",
    "Tài liệu tham khảo xác thực",
    "Các tài liệu thống nhất với nhau",
    "Nghiên cứu có thể tái lập",
    "Kết luận không vượt quá dữ liệu/thiết kế",
)

FINAL_REPORT_SECTIONS: Tuple[str, ...] = (
    "Kết luận điều hành",
    "Trạng thái nghiên cứu",
    "Các nội dung đã đạt",
    "Các lỗi nghiêm trọng",
    "Các lỗi quan trọng",
    "Các đề xuất sửa đổi",
    "Bảng ma trận truy xuất",
    "Kế hoạch phân tích",
    "Đánh giá đạo đức",
    "Báo cáo phản biện",
    "Bảng kiểm cuối",
    "Danh sách tài liệu cần người dùng xác nhận",
    "Danh sách tệp đầu ra",
    "Nhật ký phiên bản",
)


def de_cuong_section_titles() -> List[str]:
    """Trả về danh sách tiêu đề mục cấp 1 (đủ len(DE_CUONG_SECTIONS); validator đối chiếu)."""
    return [f"{num}. {title}" for num, title, _ in DE_CUONG_SECTIONS]


# ════════════════════════════════════════════════════════════════════════════
# 3. MƯỜI CỔNG CHẤT LƯỢNG CỦA SKILL — G0..G9 (SKILL.md §Cổng chất lượng)
# ════════════════════════════════════════════════════════════════════════════

# LƯU Ý: đây là cổng theo cách đánh số của SKILL, KHÁC pipeline (xem bản đồ chéo).
# Mỗi mục: id -> (tên, điều kiện tối thiểu, sản phẩm bắt buộc).
SKILL_GATES: Dict[str, Tuple[str, str, str]] = {
    "G0": ("Ý tưởng", "Giá trị, khả thi, câu hỏi ban đầu",
           "Concept note + FINER"),
    "G1": ("Thiết kế", "Thiết kế phù hợp; chuẩn báo cáo xác định",
           "Design rationale + reporting map"),
    "G2": ("Protocol",
           "Mục tiêu, kết cục, cỡ mẫu, biến, phân tích định trước",
           "Protocol có phiên bản"),
    "G3": ("Đạo đức/pháp lý/dữ liệu",
           "Rủi ro-lợi ích, consent, bảo mật, thẩm quyền, đăng ký khi cần",
           "Hồ sơ đạo đức + data protection/registration plan"),
    "G4": ("Công cụ", "CRF/phiếu khảo sát/codebook/pilot phù hợp",
           "Bộ công cụ final + báo cáo pilot"),
    "G5": ("Triển khai", "SOP, đào tạo, giám sát và deviation log",
           "SOP + training/monitoring log"),
    "G6": ("Dữ liệu", "Làm sạch tái lập, query giải quyết, khóa dữ liệu",
           "Dataset phân tích + syntax + lock memo"),
    "G7": ("Phân tích", "Thực hiện theo SAP; deviation được giải trình",
           "Output + analysis report"),
    "G8": ("Báo cáo", "Báo cáo minh bạch đúng checklist",
           "Manuscript/report + checklist"),
    "G9": ("Công bố/ứng dụng",
           "Authorship, COI, AI/data disclosure, chuyển giao",
           "Submission/close-out package"),
}

# ────────────────────────────────────────────────────────────────────────────
# BẢN ĐỒ CHÉO: cổng pipeline (run_g*_auto.py) -> (các) cổng skill tương ứng.
# Một cổng pipeline có thể đóng góp cho nhiều cổng skill và ngược lại.
# ────────────────────────────────────────────────────────────────────────────
# QUAN TRỌNG (sửa sau kiểm định đối kháng): pipeline G5 chỉ sinh CÔNG CỤ (CRF/
# REDCap dictionary + script làm sạch) — docstring run_g5 ghi rõ "KHÔNG xử lý dữ
# liệu thật". Vì vậy pipeline G5 KHÔNG được map sang skill G6 (Dữ liệu = dataset
# đã KHOÁ + lock memo), chỉ map sang skill G4 (Công cụ) + skill G5 (Triển khai,
# ở mức script/SOP dự thảo). Skill G6 (Dữ liệu) và skill G7 (Phân tích) KHÔNG có
# cổng pipeline nào sinh bằng chứng THẬT — chúng chỉ KHOÁ qua tín hiệu thực-tế
# (real_world_signals: db_locked / results_final) do bác sĩ xác nhận.
PIPELINE_TO_SKILL_GATE: Dict[str, List[str]] = {
    "G0": ["G0"],              # PICO/FINER            -> Ý tưởng
    "G1": ["G1", "G2"],        # Thiết kế              -> Thiết kế + (nền Protocol)
    "G2": ["G3"],              # IRB/Đạo đức           -> Đạo đức/pháp lý
    "G3": ["G2"],              # Cỡ mẫu                -> Protocol (định trước)
    "G4": ["G2"],              # SAP                   -> Protocol (phân tích định trước)
    "G5": ["G4", "G5"],        # CRF/REDCap/scripts    -> Công cụ + Triển khai (KHÔNG Dữ liệu)
    "G6": ["G7"],              # Script phân tích      -> Phân tích (chuẩn bị, chưa có kết quả thật)
    "G7": ["G8"],              # Bản thảo IMRAD        -> Báo cáo
    "G8": ["G8", "G9"],        # Presubmission/peer    -> Báo cáo + (nền Công bố)
    "G9": ["G9"],             # Liêm chính tác giả    -> Công bố
}

# Chiều ngược: cổng skill -> các cổng pipeline cấp bằng chứng cho nó.
SKILL_TO_PIPELINE_GATE: Dict[str, List[str]] = {}
for _pg, _sgs in PIPELINE_TO_SKILL_GATE.items():
    for _sg in _sgs:
        SKILL_TO_PIPELINE_GATE.setdefault(_sg, []).append(_pg)


# Sáu CỔNG CỨNG của vòng đời nghiên cứu: không được tự vượt. Danh sách này
# phải khớp gate_contract.py; G5 là cổng khóa dữ liệu thật và G10 là capstone.
PIPELINE_HARD_GATES = {
    "G2": "Đạo đức IRB — cần số phê duyệt thật từ Hội đồng Đạo đức",
    "G4": "Khoá SAP — cần chữ ký SAP Lock Certificate",
    "G5": "Dữ liệu thật — phải làm sạch, giải quyết query và khóa trước phân tích chính",
    "G8": "Bình duyệt độc lập — cần người phản biện độc lập phê duyệt đúng vai trò",
    "G9": (
        "Liêm chính tác giả — cần xác nhận từng tác giả, quyền truy cập dữ liệu "
        "ICMJE 1/2026 và PI ký liêm chính"
    ),
    "G10": "Khóa gói phát hành — cần PI rà và ký đúng manifest cuối",
}


# ════════════════════════════════════════════════════════════════════════════
# 4. BẢN ĐỒ CHUẨN BÁO CÁO theo mã thiết kế (references/02_ban_do_chuan_bao_cao.md)
# ════════════════════════════════════════════════════════════════════════════

# design_code (dùng trong pipeline) -> dict{primary, protocol, extra}
REPORTING_STANDARDS: Dict[str, Dict[str, str]] = {
    "cross_sectional": {
        "primary": "STROBE",
        "protocol": "Protocol định trước; đăng ký nếu cần minh bạch",
        "extra": "CROSS (nếu là khảo sát); COSMIN nếu phát triển/thẩm định thang đo; "
                 "RECORD nếu dùng dữ liệu bệnh án/HIS/EMR; ROBINS-E tuỳ câu hỏi",
    },
    "case_control": {
        "primary": "STROBE",
        "protocol": "Protocol định trước",
        "extra": "ROBINS-I/ROBINS-E tuỳ câu hỏi và bản hiện hành",
    },
    "cohort": {
        "primary": "STROBE",
        "protocol": "Protocol định trước; đăng ký nếu cần minh bạch",
        "extra": "ROBINS-I/ROBINS-E; RECORD nếu dùng registry/EMR",
    },
    "rct": {
        "primary": "CONSORT 2025",
        "protocol": "SPIRIT 2025; đăng ký trial TRƯỚC tuyển mẫu; ICH-GCP nếu áp dụng",
        "extra": "TIDieR cho mô tả can thiệp; báo cáo harms; extension pragmatic/"
                 "pilot/cluster/AI nếu phù hợp",
    },
    "non_randomized": {
        "primary": "TREND hoặc STROBE (nếu quan sát)",
        "protocol": "Protocol định trước",
        "extra": "ROBINS-I; mô tả can thiệp",
    },
    "diagnostic": {
        "primary": "STARD",
        "protocol": "Protocol định trước/đăng ký nếu thích hợp",
        "extra": "QUADAS-3 hiện hành ở mức từng ước lượng; QUADAS-2/QUADAS-C chỉ tương thích ngược",
    },
    "prediction": {
        "primary": "TRIPOD+AI",
        "protocol": "Protocol + SAP; đăng ký nếu phù hợp",
        "extra": "PROBAST+AI; calibration, discrimination, clinical utility",
    },
    "systematic_review": {
        "primary": "PRISMA 2020",
        "protocol": "PRISMA-P; đăng ký PROSPERO/OSF nếu phù hợp",
        "extra": "RoB 2/ROBINS-I/QUADAS-3/AMSTAR 2/ROBIS; GRADE cho độ chắc chắn",
    },
    "qualitative": {
        "primary": "COREQ (phỏng vấn/focus group) hoặc SRQR",
        "protocol": "Protocol/reflexivity plan",
        "extra": "Audit trail, reflexivity, saturation/information power",
    },
    "mixed_methods": {
        "primary": "Chuẩn từng nhánh + hướng dẫn mixed-method",
        "protocol": "Protocol tích hợp",
        "extra": "Integration/joint display",
    },
    "quality_improvement": {
        "primary": "SQUIRE 2.0",
        "protocol": "Charter/PDSA/logic model",
        "extra": "Run/SPC charts, context, sustainability",
    },
    "economic": {
        "primary": "CHEERS 2022",
        "protocol": "Health economic analysis plan",
        "extra": "Perspective, costing, uncertainty, model validation",
    },
    "case_report": {
        "primary": "CARE",
        "protocol": "Consent xuất bản",
        "extra": "Bảo mật hình ảnh/thông tin",
    },
}


# Bí danh mã thiết kế: pipeline (run_g1/g3/g7) phát vài mã KHÁC key canon —
# chuẩn hoá về key canon để không mất chuẩn báo cáo (sửa #5/#12: 'sr_ma' -> PRISMA).
DESIGN_CODE_ALIASES: Dict[str, str] = {
    "sr_ma": "systematic_review",
    "sr": "systematic_review",
    "meta_analysis": "systematic_review",
    "metaanalysis": "systematic_review",
    "rct_parallel": "rct",
    "rct_crossover": "rct",
    "randomized": "rct",
    "case_control_study": "case_control",
    "cross_sectional_descriptive": "cross_sectional",
    "prevalence": "cross_sectional",
    "prognostic": "prediction",
    "prediction_model": "prediction",
    "diagnostic_accuracy": "diagnostic",
    "qual": "qualitative",
    "mixed": "mixed_methods",
    "qi": "quality_improvement",
}


# ════════════════════════════════════════════════════════════════════════════
# 4b. BẢNG BÍ DANH THIẾT KẾ CỦA CHUỖI G0–G10 + ĐẶC TẢ THIẾT KẾ ĐÃ KHOÁ (04/10/2026)
# ════════════════════════════════════════════════════════════════════════════
# Soát từng cổng (G1-12): bảng bí danh nằm RIÊNG ở run_g1_auto (_PIN_DESIGN_ALIASES) và g1_quality_gate, lệch nhau ⇒
# «RCT»/«systematic_review» qua được chỗ này nhưng bị chỗ kia chặn. Đây là bảng DUY NHẤT cho 8 mã chuỗi hỗ trợ.
MA_THIET_KE_CHUOI = frozenset({"rct", "cohort", "case_control", "cross_sectional", "diagnostic", "sr_ma",
                               "prediction", "qualitative"})
BI_DANH_THIET_KE_CHUOI: Dict[str, str] = {
    "qual": "qualitative", "dinh_tinh": "qualitative",
    "rct_parallel": "rct", "rct_crossover": "rct", "randomized": "rct", "randomised": "rct",
    "randomized_controlled_trial": "rct", "randomised_controlled_trial": "rct", "thu_nghiem_ngau_nhien": "rct",
    "qualitative_study": "qualitative", "nghien_cuu_dinh_tinh": "qualitative",
    "sr": "sr_ma", "systematic_review": "sr_ma", "meta_analysis": "sr_ma", "metaanalysis": "sr_ma",
    "systematic_review_meta_analysis": "sr_ma",
    "case_control_study": "case_control", "cross_sectional_descriptive": "cross_sectional",
    "cross_sectional_analytic": "cross_sectional", "prevalence": "cross_sectional", "cat_ngang": "cross_sectional",
    "cohort_study": "cohort", "prospective_cohort": "cohort", "retrospective_cohort": "cohort",
    "prognostic": "prediction", "prediction_model": "prediction", "prognostic_model": "prediction",
    "diagnostic_accuracy": "diagnostic", "dta": "diagnostic",
}


def ma_thiet_ke_chuoi(raw: Optional[str]) -> Optional[str]:
    """Mã thiết kế CHUỖI G0–G10 (một trong 8 mã) cho một cách viết bất kỳ; None nếu ngoài 8 mã.

    Gạch nối/khoảng trắng ⇒ gạch dưới; không phân biệt hoa thường; bỏ dấu tiếng Việt («Cắt ngang» ≡ «cat_ngang»).
    KHÔNG đoán: mã lạ trả None để cổng CHẶN (G1-AUTO-02c), không lặng lẽ thay bằng thiết kế suy luận."""
    if raw is None:
        return None
    khong_dau = "".join(c for c in unicodedata.normalize("NFD", str(raw)) if not unicodedata.combining(c))
    key = re.sub(r"[\s\-]+", "_", khong_dau.replace("đ", "d").replace("Đ", "D").strip().lower())
    if not key:
        return None
    ma = BI_DANH_THIET_KE_CHUOI.get(key, key)
    return ma if ma in MA_THIET_KE_CHUOI else None


#: Giá trị `study_meta.design_code_nguon` nói «chính PI ghi design_code cấp cao». Máy không bao giờ ghi giá trị này.
NGUON_GHIM_PI = "PI"


def ghim_thiet_ke(meta: Optional[Mapping[str, Any]]) -> Tuple[str, bool]:
    """(giá trị thiết kế đang GHIM nguyên văn, có DẤU NGƯỜI hay không) — ('', False) nếu không ghim.

    15/11/2026 (bác sĩ chọn «G2 thôi gieo + ghim cần dấu người», thẩm định #277): run_g2_auto từng gieo
    `study_meta.design_code` = thiết kế G1 MÁY suy — đúng ô G1 hiểu là «bác sĩ ghim» ⇒ G1 chạy lại tự gỡ cờ thiết kế mơ
    hồ (G1-AUTO-04/04b) và hạ G1-AUTO-02d CHẶN→XEM mà không ai bấm gì. Nay giá trị ghim chỉ là QUYẾT ĐỊNH CỦA PI khi có
    dấu người:
      - `gate_params.G1.design` (ô chỉ PI ghi) — dấu cho chính giá trị của nó;
      - `design_code` cấp cao kèm `design_code_nguon == "PI"`, hoặc kèm `gate_params.G1.design_confirmed is True`,
        hoặc TRÙNG `gate_params.G1.design` (so sau chuẩn hoá).
    `design_code` cấp cao đứng một mình (vd đề tài cũ do G2 gieo) vẫn là thiết kế ĐANG DÙNG nhưng KHÔNG là quyết định
    của PI.
    Thẩm định #281 (Đ1): `gate_params.G1.design` LỆCH `design_code` cấp cao không mang nhãn PI ⇒ ô G1 (chỉ PI ghi) THẮNG
    — trước đây giá trị máy gieo thắng lặng lẽ, rồi `design_confirmed=true` (gợi ý của G1-AUTO-04) «đóng dấu PI» luôn
    cho chính giá trị máy. `design_confirmed` chỉ là dấu cho `design_code` khi không có G1.design lệch.
    Cổng đã ký không bị hạ cấp: chữ ký G1 luôn đi kèm `design_confirmed is True` (G1-HUMAN-01); hai đề tài thật có
    `design_code` trùng G1.design hoặc không có `design_code` (đo 15/11/2026)."""
    if not isinstance(meta, Mapping):
        return "", False
    gp = meta.get("gate_params") if isinstance(meta.get("gate_params"), Mapping) else {}
    g1 = gp.get("G1") if isinstance(gp.get("G1"), Mapping) else {}
    cao = str(meta.get("design_code") or "").strip()
    g1d = str(g1.get("design") or "").strip()
    if not cao:
        return g1d, bool(g1d)

    def _chuan(x: str) -> str:
        return ma_thiet_ke_chuoi(x) or x.casefold()

    nguon_pi = str(meta.get("design_code_nguon") or "").strip().upper() == NGUON_GHIM_PI
    if g1d and _chuan(g1d) != _chuan(cao) and not nguon_pi:
        return g1d, True
    co_dau = nguon_pi or g1.get("design_confirmed") is True or bool(g1d)
    return cao, co_dau


# CHUNG-F (soát từng cổng): đặc tả thiết kế từng bị SUY LẠI ở mỗi tầng với giá trị mặc định im lặng («treatment»,
# «superiority», «Power 80%», Cox…). G1 ghi MỘT khối `dac_ta_thiet_ke` vào checkpoint; các tầng sau chỉ ĐỌC khối này
# qua dac_ta_thiet_ke(out_dir). Giá trị chưa biết là None — KHÔNG BAO GIỜ thay bằng mặc định.
DAC_TA_KHOA = ("design_code", "question_type", "test_type", "hypothesis_type", "margin", "outcome_direction",
               "estimand", "masking", "alpha_sidedness")
# M3 (08/12/2026, khoá hệ G0): thêm ba loại câu hỏi mà khung cũ ép vào «treatment»/«descriptive» —
#   «economic»    đánh giá kinh tế y tế (so sánh chi phí và hệ quả; CHEERS 2022, Husereau 2022, PMID 35017145);
#   «measurement» thuộc tính đo lường của công cụ (COSMIN: Mokkink 2010, PMID 20494804; báo cáo Gagnier 2021,
#                 PMID 33818733);
#   «screening»   hiệu quả/giá trị của chương trình sàng lọc (Wilson–Jungner, Andermann 2008, PMID 18438522).
# Căn nguyên/yếu tố nguy cơ đã là bí danh của «harm» (thang CEBM gộp harm/etiology) — chỉ thêm cách viết tiếng Việt.
QUESTION_TYPES = frozenset({"treatment", "diagnosis", "prognosis", "harm", "descriptive", "qualitative", "sr",
                            "prediction_model", "economic", "measurement", "screening"})
_BI_DANH_QUESTION_TYPE = {
    "therapy": "treatment", "intervention": "treatment", "dieu_tri": "treatment", "điều_trị": "treatment",
    "diagnostic": "diagnosis", "chan_doan": "diagnosis", "chẩn_đoán": "diagnosis",
    "prognostic": "prognosis", "tien_luong": "prognosis", "tiên_lượng": "prognosis",
    "etiology": "harm", "aetiology": "harm", "risk_factor": "harm", "nguyen_nhan": "harm",
    "tac_hai": "harm", "tác_hại": "harm", "meaning": "qualitative",
    "description": "descriptive", "mo_ta": "descriptive", "mô_tả": "descriptive", "prevalence": "descriptive",
    "dinh_tinh": "qualitative", "định_tính": "qualitative",
    "systematic_review": "sr", "sr_ma": "sr", "meta_analysis": "sr",
    "prediction": "prediction_model", "du_bao": "prediction_model",
    "can_nguyen": "harm", "căn_nguyên": "harm", "yeu_to_nguy_co": "harm", "yếu_tố_nguy_cơ": "harm",
    "economic_evaluation": "economic", "health_economic": "economic", "cost_effectiveness": "economic",
    "kinh_te": "economic", "kinh_tế": "economic", "kinh_te_y_te": "economic", "kinh_tế_y_tế": "economic",
    "psychometric": "measurement", "measurement_properties": "measurement", "thuoc_tinh_do_luong": "measurement",
    "thuộc_tính_đo_lường": "measurement", "do_luong": "measurement", "đo_lường": "measurement",
    "sang_loc": "screening", "sàng_lọc": "screening", "tam_soat": "screening", "tầm_soát": "screening",
}
HYPOTHESIS_TYPES = frozenset({"superiority", "non_inferiority", "equivalence", "descriptive_precision"})
_BI_DANH_HYPOTHESIS = {"ni": "non_inferiority", "noninferiority": "non_inferiority",
                       "non-inferiority": "non_inferiority",
                       "equiv": "equivalence", "precision": "descriptive_precision",
                       "descriptive": "descriptive_precision", "mô_tả": "descriptive_precision",
                       "mo_ta": "descriptive_precision", "sup": "superiority"}
OUTCOME_DIRECTIONS = frozenset({"higher_better", "lower_better"})


def chuan_hoa_question_type(raw: Optional[str]) -> Optional[str]:
    """Loại câu hỏi chuẩn (therapy ≡ treatment…); None nếu không nhận ra (KHÔNG mặc định «treatment»)."""
    if raw is None:
        return None
    key = re.sub(r"[\s\-]+", "_", str(raw).strip().lower())
    qt = _BI_DANH_QUESTION_TYPE.get(key, key)
    return qt if qt in QUESTION_TYPES else None


def chuan_hoa_hypothesis_type(raw: Optional[str]) -> Optional[str]:
    """Loại giả thuyết chuẩn; None nếu không nhận ra (KHÔNG mặc định «superiority»)."""
    if raw is None:
        return None
    key = str(raw).strip().lower().replace(" ", "_")
    ht = _BI_DANH_HYPOTHESIS.get(key, key).replace("-", "_")
    return ht if ht in HYPOTHESIS_TYPES else None


# Thiết kế mà cỡ mẫu KHÔNG đi theo khung loại giả thuyết (superiority/NI/tương đương/độ chính xác): định tính (bão hoà
# dữ liệu), SR/MA (RIS/TSA), mô hình tiên lượng (pmsampsize) — CÙNG tập với g3_quality_gate.N_NOT_APPLICABLE_DESIGNS.
THIET_KE_KHONG_KHUNG_GIA_THUYET = frozenset({"sr_ma", "prediction", "qualitative"})


def gia_thuyet_tu_test_type(test_type: Optional[str], design_code: Optional[str]) -> Optional[str]:
    """Loại giả thuyết suy từ test_type PI khai ở G0 (G0-06) — None khi thiết kế không dùng khung giả thuyết.

    06/10/2026: «descriptive» của đề tài ĐỊNH TÍNH/SR-MA/tiên lượng nghĩa là «không kiểm định giả thuyết», KHÔNG phải
    «cỡ mẫu theo độ chính xác» (descriptive_precision) — ánh xạ thẳng từng đưa G3 định tính sang khung độ chính xác
    (G3-AUTO-17 «ngôn ngữ power/alpha»). Dùng CHUNG cho khối đặc tả G1, bản dựng lại và G3."""
    if ma_thiet_ke_chuoi(design_code) in THIET_KE_KHONG_KHUNG_GIA_THUYET:
        return None
    return chuan_hoa_hypothesis_type(test_type)


def dac_ta_thiet_ke(out_dir) -> Dict[str, object]:
    """Đặc tả thiết kế của đề tài cho các tầng sau ĐỌC (không suy lại).

    Ưu tiên khối `dac_ta_thiet_ke` mà G1 ghi vào G1_checkpoint.json (nguon="g1_khoa"). Chưa có khối (đề tài chạy G1
    trước 04/10/2026) ⇒ dựng tạm từ study_meta.gate_params (nguon="suy_lai"). Mọi khoá trong DAC_TA_KHOA luôn có mặt;
    giá trị chưa biết là None và được liệt kê ở `thieu` — tầng sau phải coi None là «chưa khai», không phải mặc định."""
    import json as _json

    out = Path(out_dir)

    def _doc(p: Path) -> dict:
        try:
            v = _json.loads(p.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, ValueError):
            return {}
        return v if isinstance(v, dict) else {}

    cp1 = _doc(out / "G1_checkpoint.json")
    khoi = cp1.get("dac_ta_thiet_ke")
    if isinstance(khoi, dict):
        ra = {k: khoi.get(k) for k in DAC_TA_KHOA}
        ra["design_code"] = ma_thiet_ke_chuoi(ra.get("design_code"))
        ra["question_type"] = chuan_hoa_question_type(ra.get("question_type"))
        ra["hypothesis_type"] = chuan_hoa_hypothesis_type(ra.get("hypothesis_type"))
        ra["nguon"] = "g1_khoa"
        ra["dau_van_tay"] = khoi.get("dau_van_tay")
    else:
        meta = _doc(out / "study_meta.json")
        gp = meta.get("gate_params") if isinstance(meta.get("gate_params"), dict) else {}

        def _g(gate: str) -> dict:
            v = gp.get(gate)
            return v if isinstance(v, dict) else {}

        g0, g1, g3 = _g("G0"), _g("G1"), _g("G3")
        design_raw = meta.get("design_code") or g1.get("design")
        if not design_raw and isinstance(cp1.get("design"), dict):
            design_raw = cp1["design"].get("internal_code")
        ra = {
            "design_code": ma_thiet_ke_chuoi(design_raw if isinstance(design_raw, str) else None),
            "question_type": chuan_hoa_question_type(g0.get("question_type") or g1.get("question_type")),
            "test_type": g0.get("test_type") or None,
            # G0-06 (06/10/2026): CÙNG luật với khối G1 (run_g1_auto.dac_ta_thiet_ke_g1) — G3 đã ghim, không thì
            # test_type G0 đã khai. Bản cũ chỉ đọc G3 ⇒ đề tài chưa có khối G1 bỏ qua test_type G0, G3 rơi về
            # «superiority» mặc định máy.
            "hypothesis_type": (chuan_hoa_hypothesis_type(g3.get("hypothesis_type")) if g3.get("hypothesis_type")
                                else gia_thuyet_tu_test_type(
                                    g0.get("test_type"), design_raw if isinstance(design_raw, str) else None)),
            "margin": g3.get("margin"),
            "outcome_direction": g3.get("outcome_direction") or g1.get("outcome_direction") or None,
            "estimand": g1.get("estimand") or None,
            "masking": g1.get("masking") or None,
            "alpha_sidedness": g3.get("alpha_sidedness") or None,
            "nguon": "suy_lai",
            "dau_van_tay": None,
        }
    if ra.get("outcome_direction") not in OUTCOME_DIRECTIONS:
        ra["outcome_direction"] = None
    ra["thieu"] = [k for k in DAC_TA_KHOA if ra.get(k) in (None, "", [], {})]
    return ra


def canonical_design_code(design_code: Optional[str]) -> Optional[str]:
    """Chuẩn hoá mã thiết kế về key canon (áp bí danh, lowercase)."""
    if not design_code:
        return None
    # «case-control», «Cross sectional» ⇒ case_control / cross_sectional (gạch nối, khoảng trắng ⇒ gạch dưới).
    key = re.sub(r"[\s\-]+", "_", str(design_code).strip().lower())
    return DESIGN_CODE_ALIASES.get(key, key)


def reporting_standards_for(design_code: Optional[str]) -> Dict[str, str]:
    """Trả về gói chuẩn báo cáo cho 1 mã thiết kế (đã chuẩn hoá bí danh).

    Nếu mã thiết kế chưa có trong bản đồ, trả về mục nhắc tra EQUATOR + cờ
    [CẦN KIỂM CHỨNG NGUỒN CHÍNH THỨC] (không tự bịa chuẩn).
    """
    code = canonical_design_code(design_code)
    if code and code in REPORTING_STANDARDS:
        return REPORTING_STANDARDS[code]
    return {
        "primary": f"{TAG_CAN_KIEM_CHUNG_NGUON} — tra EQUATOR Network theo thiết kế thật",
        "protocol": "Protocol định trước",
        "extra": "Chọn checklist theo THIẾT KẾ THẬT, không theo tên đề tài",
    }


# ─────────── GIAI ĐOẠN 4 «Thiết kế» (15/11/2026): chuẩn báo cáo mở rộng + nhãn thiết kế theo mục tiêu ───────────
# Kiểm tay C1a/BTM: đề cương nộp ghi «STROBE và CROSS» nhưng G1/gói G2/SAP chỉ ghi «STROBE»; SAP BTM ghi «STROBE +
# RECORD» nhưng G1 chỉ ghi «STROBE»; nhãn «Cắt ngang Mô tả (Prevalence)» ở G1/G2/SAP/đăng ký trong khi đề tài có
# mục tiêu
# PHÂN TÍCH yếu tố liên quan và đề cương ghi «mô tả cắt ngang có phân tích». Một nguồn sự thật cho mọi bộ sinh + trục
# `chuan_bao_cao`/`mo_ta_thiet_ke` của nhat_quan_xuyen_cong.
CHUAN_MO_RONG = ("CROSS", "RECORD")
# Nguồn bảng kiểm gốc (giai đoạn 9, 15/11/2026) — CHỈ dùng trích dẫn đã có trong danh mục trích dẫn của đề tài và đã
# kiểm rút bài (CROSS: đề cương nộp C1a; RECORD: T67 của BTM). Bảng kiểm G7 dẫn nguồn, KHÔNG chép nguyên văn từng mục.
NGUON_CHUAN_MO_RONG = {
    "CROSS": ("Sharma A, et al. A Consensus-Based Checklist for Reporting of Survey Studies (CROSS). J Gen Intern Med. "
              "2021;36(10):3179-3187. doi:10.1007/s11606-021-06737-1. PMID: 33886027"),
    "RECORD": ("Benchimol EI, et al. The RECORD statement. PLoS Med. 2015;12(10):e1001885. "
               "doi:10.1371/journal.pmed.1001885. PMID: 26440803"),
}
# Token chuẩn báo cáo đọc trên MỘT dòng khai báo (chữ in hoa, không ăn «Cross-sectional»).
# 08/12/2026: đọc cả PHẦN MỞ RỘNG có gạch nối thành token RIÊNG («STARD-AI», «CONSORT-AI», «SPIRIT-AI», «TRIPOD-LLM»,
# «STROBE-Equity», «PRISMA-P», «CONSORT-SW»…). Trước ngày này đuôi `(?![A-Za-z\-])` bỏ ÂM THẦM cả cụm: «STARD 2015 +
# STARD-AI 2025» đọc thành {STARD}, «CONSORT-AI 2020» thành {} ⇒ trục `chuan_bao_cao` của nhat_quan_xuyen_cong coi
# «STARD-AI» ở cổng này và «STARD 2015» ở cổng kia là KHỚP, và chuẩn mở rộng PI khai ở `G1.reporting_extensions` biến
# mất khỏi chuỗi chuẩn của đề tài (G1 → G2/G4/G10) — fail-open. Cùng lúc: «STARD-2015» (năm sau gạch nối) đọc là STARD.
_CHUAN_GOC_BAO_CAO = ("STROBE", "RECORD", "CROSS", "CHERRIES", "COSMIN", "CONSORT", "SPIRIT", "STARD", "TRIPOD",
                      "PRISMA", "COREQ", "SRQR", "CHEERS", "SQUIRE", "TREND", "CARE", "STREGA", "MOOSE")
CHUAN_BAO_CAO_RE = re.compile(
    r"(?<![A-Za-z])(" + "|".join(_CHUAN_GOC_BAO_CAO) + r")"
    r"(?:-(?:(?P<hau_to>[A-Za-z][A-Za-z0-9]{0,11})|(?P<nam>(?:19|20)\d{2})))?(?![A-Za-z\-])")
#: Cách viết CHUẨN của hậu tố đã gặp trong hệ (K17/K18, sổ biến thể) — chỉ để thống nhất chữ hoa/thường khi PI khai
#: (`reporting_extensions` được viết HOA trước khi đọc: «STROBE-EQUITY» ⇒ «STROBE-Equity»). Hậu tố lạ vẫn thành token
#: riêng (viết HOA) — không bao giờ bị bỏ âm thầm.
_HAU_TO_CHUAN_BAO_CAO = {h.upper(): h for h in (
    "AI", "LLM", "Equity", "P", "S", "ScR", "NMA", "DTA", "SW", "NI", "ROUTINE", "MR", "Cluster")}
#: Hậu tố KHÔNG phải phần mở rộng: «CROSS-SECTIONAL» (thiết kế cắt ngang viết HOA) — bỏ như trước.
_HAU_TO_KHONG_PHAI_CHUAN = frozenset({"SECTIONAL"})
#: Gạch nối Unicode (‐ ‑ ‒ –) dính liền GIỮA tên chuẩn và hậu tố chữ ⇒ coi như «-» («STARD–AI»).
_GACH_NOI_UNICODE_RE = re.compile(r"(?<=[A-Z])[\u2010-\u2013](?=[A-Za-z])")
# «không thu mới» là PHỦ ĐỊNH (BTM: «Khai thác nguồn CÓ SẴN, không thu mới») — không được đọc thành thu mới.
_THU_MOI_RE = re.compile(r"(?<!kh[ôo]ng\s)(?:thu\s+m[ớo]i|ph[ỏo]ng\s+v[ấa]n\s+m[ớo]i|tuy[ểe]n\s+m[ớo]i)", re.I)
_KHAO_SAT_RE = re.compile(r"phi[ếe]u|b[ộo]\s+c[âa]u\s+h[ỏo]i|kh[ảa]o\s+s[áa]t|questionnaire|survey", re.I)
_DU_LIEU_THUONG_QUY_RE = re.compile(
    r"c[óo]\s+s[ẵa]n|h[ồo]\s+s[ơo]\s+b[ệe]nh\s+[áa]n|b[ệe]nh\s+[áa]n\s+[đd]i[ệe]n\s+t[ửu]|\bHIS\b|eHospital|\bEMR\b|"
    r"\bEHR\b|th[ưu][ờo]ng\s+quy|registry|s[ổo]\s+[đd][ăa]ng\s+k[ýy]|c[ơo]\s+s[ởo]\s+d[ữu]\s+li[ệe]u\s+b[ảa]o\s+hi[ểe]m",
    re.I)
_MUC_TIEU_PHAN_TICH_RE = re.compile(
    r"\(\s*ph[âa]n\s+t[íi]ch|^\s*(?:MT\s*\d+\s*[:.]\s*)?ph[âa]n\s+t[íi]ch|y[ếe]u\s+t[ốo]\s+li[êe]n\s+quan|"
    r"m[ốo]i\s+li[êe]n\s+quan|li[êe]n\s+quan\s+(?:gi[ữu]a|v[ớo]i|[đd][ếe]n)|so\s+s[áa]nh|associat|factors?\s+associated",
    re.I)
# Chỉ cắt ngang cần thêm «có phân tích»; đoàn hệ/bệnh–chứng/RCT… vốn là thiết kế phân tích.
_NHAN_PHAN_TICH = {
    "cross_sectional": "Nghiên cứu Cắt ngang Mô tả có phân tích (Analytical cross-sectional)",
}


def co_muc_tieu_phan_tich(objectives: Any) -> bool:
    """True khi ít nhất một mục tiêu G1 là PHÂN TÍCH (yếu tố/mối liên quan, so sánh) — dùng chung bộ sinh + trục."""
    if isinstance(objectives, str):
        objectives = [objectives]
    if not isinstance(objectives, (list, tuple)):
        return False
    return any(isinstance(o, str) and _MUC_TIEU_PHAN_TICH_RE.search(unicodedata.normalize("NFC", o))
               for o in objectives)


def nhan_thiet_ke_theo_muc_tieu(design_code: Optional[str], objectives: Any, nhan_mac_dinh: str) -> str:
    """Nhãn thiết kế in ở G1/G2/SAP/đăng ký: cắt ngang có mục tiêu phân tích ⇒ «… có phân tích (Analytical …)».

    Không đổi nhãn của thiết kế khác (đoàn hệ, bệnh–chứng, RCT… vốn đã là phân tích)."""
    code = canonical_design_code(design_code)
    if code in _NHAN_PHAN_TICH and co_muc_tieu_phan_tich(objectives):
        return _NHAN_PHAN_TICH[code]
    return nhan_mac_dinh


def nguon_du_lieu(data_collection_method: Any) -> Dict[str, bool]:
    """Đọc `gate_params.G1.data_collection_method`: thu mới bằng phiếu/khảo sát? dùng dữ liệu thường quy có sẵn?"""
    t = unicodedata.normalize("NFC", str(data_collection_method or ""))
    thu_moi = bool(_THU_MOI_RE.search(t))
    return {"co_thong_tin": bool(t.strip()), "thu_moi": thu_moi,
            "khao_sat": thu_moi and bool(_KHAO_SAT_RE.search(t)),
            "thuong_quy": bool(_DU_LIEU_THUONG_QUY_RE.search(t))}


def chuan_trong_dong(dong: Any) -> List[str]:
    """Các chuẩn báo cáo gọi tên trên MỘT dòng khai báo (thứ tự xuất hiện, không trùng).

    08/12/2026: phần mở rộng có gạch nối là token RIÊNG («STARD 2015 + STARD-AI 2025» ⇒ [STARD, STARD-AI]); hậu tố là
    tên một chuẩn gốc («STROBE-RECORD») ⇒ hai token [STROBE, RECORD]; năm sau gạch nối («STARD-2015») ⇒ chuẩn gốc;
    «CROSS-SECTIONAL» không phải chuẩn."""
    ra: List[str] = []
    van = _GACH_NOI_UNICODE_RE.sub("-", unicodedata.normalize("NFC", str(dong or "")))
    for m in CHUAN_BAO_CAO_RE.finditer(van):
        goc, hau = m.group(1), (m.group("hau_to") or "").upper()
        if hau in _HAU_TO_KHONG_PHAI_CHUAN:
            continue
        if not hau:
            ten = [goc]
        elif hau in _CHUAN_GOC_BAO_CAO:
            ten = [goc, hau]
        else:
            ten = [f"{goc}-{_HAU_TO_CHUAN_BAO_CAO.get(hau, hau)}"]
        ra += [t for t in ten if t not in ra]
    return ra


def chuan_chinh_theo_bien_the(design_code: Optional[str], g1: Optional[Mapping[str, Any]]) -> str:
    """Chuẩn báo cáo của BIẾN THỂ thiết kế THAY chuẩn chính của mã chuỗi (11/12/2026, YC-06): tổng quan phạm vi chạy
    trên mã chuỗi sr_ma nhưng báo cáo theo PRISMA-ScR 2018 (Tricco 2018, PMID 30178033), không theo PRISMA 2020 — cùng
    bảng thay K18/K20 dùng (`tieu_chi_ban_thao.THAY_BAI_BAO_BOI_BIEN_THE`). "" khi không khai biến thể hoặc biến thể chỉ
    CỘNG chuẩn (mở rộng) — chuẩn chính giữ nguyên."""
    try:
        import bien_the_thiet_ke as BTTK  # noqa: PLC0415 — nạp trễ, tránh vòng nạp
        import tieu_chi_ban_thao as TB  # noqa: PLC0415
    except ImportError:  # pragma: no cover — bản sao thiếu mô-đun sổ biến thể
        return ""
    goc = reporting_standards_for(canonical_design_code(design_code)).get("primary", "")
    meta = {"gate_params": {"G1": dict(g1) if isinstance(g1, Mapping) else {}}}
    for ten, *_ in BTTK.tra(meta).get("chuan_bao_cao", ()):
        if goc and goc in TB.THAY_BAI_BAO_BOI_BIEN_THE.get(ten, ()):
            return str(ten)
    return ""


def _bien_the_khong_record(g1: Mapping[str, Any]) -> bool:
    """Biến thể mà RECORD không áp dụng dù số liệu lấy từ hồ sơ có sẵn (24/12/2026 — báo cáo ca: trích bệnh án của một
    người không phải nghiên cứu quan sát trên dữ liệu thu thập thường quy; bài từng in khối RECORD toàn ô trống)."""
    try:
        import bien_the_thiet_ke as BTTK  # noqa: PLC0415 — nạp trễ, tránh vòng nạp
    except ImportError:  # pragma: no cover — bản sao thiếu mô-đun sổ biến thể
        return False
    return BTTK.tra({"gate_params": {"G1": dict(g1)}}).get("khong_chuan_du_lieu_thuong_quy") is True


def chuan_bao_cao_de_tai(design_code: Optional[str], g1: Optional[Mapping[str, Any]]) -> Dict[str, Any]:
    """Chuẩn báo cáo CỦA ĐỀ TÀI = chuẩn chính theo thiết kế + chuẩn mở rộng theo nguồn dữ liệu.

    - PI khai `gate_params.G1.reporting_extensions` (danh sách, kể cả rỗng) ⇒ dùng đúng danh sách đó, không suy.
    - Không khai ⇒ suy TẤT ĐỊNH: thu mới bằng phiếu/khảo sát (cắt ngang) ⇒ CROSS; CHỈ dùng dữ liệu thường quy có sẵn
      (quan sát) ⇒ RECORD. Vừa thu mới vừa ghép dữ liệu thường quy ⇒ RECORD vào `can_xem` (PI quyết) — máy không chọn.
    Trả {primary, chinh (token), mo_rong, can_xem [(chuẩn, lý do)], nguon {chuẩn: lý do}, chuoi, pi_khai}."""
    code = canonical_design_code(design_code)
    g1 = g1 if isinstance(g1, Mapping) else {}
    # 11/12/2026 (YC-06): biến thể thay chuẩn chính (tổng quan phạm vi ⇒ PRISMA-ScR 2018) — G1 ghi chuỗi này, G2/G4/G10
    # và trục nhất quán xuyên cổng đọc lại; trước đây mọi tài liệu của tổng quan phạm vi khai «PRISMA 2020»
    primary = chuan_chinh_theo_bien_the(code, g1) or reporting_standards_for(code).get("primary", "")
    chinh = chuan_trong_dong(primary)[:1]
    pi = g1.get("reporting_extensions")
    mo_rong: List[str] = []
    can_xem: List[Tuple[str, str]] = []
    nguon: Dict[str, str] = {}
    if isinstance(pi, (list, tuple)):
        for x in pi:
            for t in chuan_trong_dong(str(x).upper()):
                if t not in mo_rong and t not in chinh:
                    mo_rong.append(t)
                    nguon[t] = "PI khai ở gate_params.G1.reporting_extensions"
    else:
        nd = nguon_du_lieu(g1.get("data_collection_method"))
        quan_sat = code in ("cross_sectional", "cohort", "case_control")
        if code == "cross_sectional" and nd["khao_sat"]:
            mo_rong.append("CROSS")
            nguon["CROSS"] = "thu mới bằng phiếu/bộ câu hỏi (nghiên cứu khảo sát)"
        if quan_sat and nd["thuong_quy"] and not _bien_the_khong_record(g1):
            if nd["thu_moi"]:
                can_xem.append(("RECORD", "vừa thu mới vừa ghép dữ liệu thường quy có sẵn (HIS/bệnh án) — PI quyết có "
                                          "áp RECORD cho phần dữ liệu thường quy (mã/thuật toán phân loại, liên kết dữ "
                                          "liệu) và ghi `gate_params.G1.reporting_extensions`"))
            else:
                mo_rong.append("RECORD")
                nguon["RECORD"] = "chỉ dùng dữ liệu y tế thu thập thường quy có sẵn"
    chuoi = " + ".join([primary] + mo_rong) if primary else " + ".join(mo_rong)
    return {"primary": primary, "chinh": chinh, "mo_rong": mo_rong, "can_xem": can_xem, "nguon": nguon,
            "chuoi": chuoi, "pi_khai": isinstance(pi, (list, tuple))}


# ════════════════════════════════════════════════════════════════════════════
# 5. QUY TẮC KẾT LUẬN "SẴN SÀNG" (SKILL.md §Kết luận trạng thái)
# ════════════════════════════════════════════════════════════════════════════

# Mỗi mốc: (nhãn, các cổng skill cần có ≥ dự thảo, các TÍN HIỆU THỰC-TẾ bắt
# buộc bật, điều kiện thêm).
#
# Phân biệt cốt lõi (làm lại sau kiểm định đối kháng #4/#6/#10/#11):
#   - "Sẵn sàng document" (nộp đạo đức): chỉ cần hồ sơ DỰ THẢO đầy đủ. hard_signals rỗng.
#   - "Sẵn sàng evidence" (triển khai/phân tích/công bố): BẮT BUỘC có TÍN HIỆU
#     THỰC-TẾ (real_world_signals) tương ứng bật — KHÔNG suy từ artifact. Đặc biệt
#     mốc phân tích chính cần CẢ sap_locked LẪN db_locked (khớp SKILL.md "đạt G6
#     VÀ SAP đã chốt"); mốc công bố cần results_final (kết quả thật) + integrity.
READINESS_MILESTONES: List[Tuple[str, List[str], List[str], str]] = [
    ("Sẵn sàng nộp Hội đồng đạo đức",
     ["G0", "G1", "G2", "G3"], [],
     "Hồ sơ đạo đức + protocol ở dạng dự thảo đầy đủ; bác sĩ điền nốt rồi nộp XIN phê duyệt"),
    ("Sẵn sàng triển khai (thu thập dữ liệu)",
     ["G0", "G1", "G2", "G3", "G4", "G5"], ["irb_approved"],
     "BẮT BUỘC có phê duyệt Hội đồng Đạo đức THẬT (tín hiệu irb_approved) + công cụ/SOP dự thảo đầy đủ"),
    ("Sẵn sàng phân tích chính",
     ["G6"], ["sap_locked", "db_locked"],
     "BẮT BUỘC SAP đã ký khoá (sap_locked) VÀ dữ liệu đã khoá thật (db_locked) — khớp SKILL.md §Kết luận"),
    ("Sẵn sàng nộp công bố/nghiệm thu",
     ["G7", "G8", "G9"],
     ["results_final", "peer_review_approved", "integrity_signed"],
     "BẮT BUỘC có kết quả phân tích THẬT, bình duyệt độc lập đúng vai trò và gói liêm chính đã ký"),
]


# ════════════════════════════════════════════════════════════════════════════
# 6. THAM CHIẾU PHÁP LÝ/ĐẠO ĐỨC (references/00 + 01) — kèm cờ kiểm chứng
# ════════════════════════════════════════════════════════════════════════════

# Các mốc pháp lý/tiêu chuẩn skill đã dẫn. NGÀY tự skill ghi; khi dùng để KẾT
# LUẬN phải kiểm nguồn chính thức lại (Quy tắc 7). Giữ cờ để không quên.
LEGAL_ETHICS_REFS: List[Dict[str, str]] = [
    {"ten": "Tuyên ngôn Helsinki (World Medical Association)",
     "phien_ban": "2024", "linh_vuc": "Đạo đức nghiên cứu y sinh trên người",
     "co": TAG_CAN_KIEM_CHUNG_NGUON},
    {"ten": "ICH E6(R3) Good Clinical Practice",
     "phien_ban": "2025", "linh_vuc": "Thực hành lâm sàng tốt (thử nghiệm)",
     "co": TAG_CAN_KIEM_CHUNG_NGUON},
    {"ten": "ICMJE Recommendations",
     "phien_ban": "01/2026", "linh_vuc": "Tác giả, COI, khai báo AI, công bố",
     "co": TAG_CAN_KIEM_CHUNG_NGUON},
    {"ten": "Luật Bảo vệ dữ liệu cá nhân (Quốc hội Việt Nam)",
     "phien_ban": "91/2025/QH15 (hiệu lực 01/01/2026)",
     "linh_vuc": "Bảo mật dữ liệu cá nhân", "co": TAG_CAN_KIEM_CHUNG_NGUON},
    {"ten": "Luật Khám bệnh, chữa bệnh (Quốc hội Việt Nam)",
     # đủ các luật sửa đổi ở `can_cu_dao_duc.LUAT_SUA_KBCB` (test chốt hai nơi khớp nhau)
     "phien_ban": "15/2023/QH15; sửa đổi, bổ sung bởi 112/2025/QH15 (hiệu lực 01/03/2026), 113/2025/QH15 (hiệu lực "
                  "01/07/2026) và 54/2026/QH16 (hiệu lực 01/03/2027)",
     "linh_vuc": "Khám chữa bệnh", "co": TAG_CAN_KIEM_CHUNG_NGUON},
    {"ten": "Nghị định xử phạt vi phạm về an ninh mạng, dữ liệu cá nhân (Chính phủ Việt Nam)",
     "phien_ban": "330/2026/NĐ-CP (hiệu lực 19/08/2026)",
     "linh_vuc": "Bảo mật dữ liệu cá nhân", "co": TAG_CAN_KIEM_CHUNG_NGUON},
    {"ten": "Nghị định xử phạt vi phạm trong lĩnh vực dữ liệu (Chính phủ Việt Nam)",
     "phien_ban": "363/2026/NĐ-CP (hiệu lực 11/11/2026)",
     "linh_vuc": "Toàn vẹn, truy cập và phân tích dữ liệu ngoài dữ liệu cá nhân", "co": TAG_CAN_KIEM_CHUNG_NGUON},
    {"ten": "Luật Dữ liệu (Quốc hội Việt Nam)",
     # đủ các luật sửa đổi ở `can_cu_dao_duc.LUAT_SUA_DU_LIEU` (test chốt hai nơi khớp nhau)
     "phien_ban": "60/2024/QH15 (hiệu lực 01/07/2025); sửa đổi, bổ sung bởi 116/2025/QH15 (hiệu lực 01/07/2026) và "
                  "39/2026/QH16 (hiệu lực 01/07/2027)",
     "linh_vuc": "Phân loại, bảo vệ, chia sẻ, công khai dữ liệu", "co": TAG_CAN_KIEM_CHUNG_NGUON},
    {"ten": "Nghị định quy định chi tiết Luật Dữ liệu (Chính phủ Việt Nam)",
     "phien_ban": "165/2025/NĐ-CP (hiệu lực 01/07/2025)",
     "linh_vuc": "Tiêu chí dữ liệu cốt lõi, quan trọng; chuyển dữ liệu ra nước ngoài", "co": TAG_CAN_KIEM_CHUNG_NGUON},
    {"ten": "Danh mục dữ liệu quan trọng, dữ liệu cốt lõi (Thủ tướng Chính phủ)",
     "phien_ban": "20/2025/QĐ-TTg (hiệu lực 01/07/2025)",
     "linh_vuc": "Đối chiếu dữ liệu của đề tài với danh mục", "co": TAG_CAN_KIEM_CHUNG_NGUON},
    {"ten": "Thông tư bảo vệ dữ liệu cá nhân thuộc phạm vi quản lý của Bộ Quốc phòng",
     "phien_ban": "230/2026/TT-BQP (hiệu lực 01/02/2027)",
     "linh_vuc": "Dữ liệu cá nhân trong đề tài tại đơn vị quân đội", "co": TAG_CAN_KIEM_CHUNG_NGUON},
    {"ten": "Thông tư Bộ Y tế về nghiên cứu y sinh học",
     "phien_ban": "43/2024/TT-BYT (hiệu lực 01/02/2025, Điều 22)",
     "linh_vuc": "Đạo đức nghiên cứu y sinh tại Việt Nam",
     "co": TAG_CAN_KIEM_CHUNG_NGUON},
]


# ════════════════════════════════════════════════════════════════════════════
# 7. CHUẨN HOÁ TRẠNG THÁI CỔNG PIPELINE TỪ CHECKPOINT
# ════════════════════════════════════════════════════════════════════════════

# Bốn trạng thái chuẩn hoá cho 1 cổng pipeline (đọc từ checkpoint JSON).
GATE_STATE_LOCKED = "KHOÁ"          # có phê duyệt/chữ ký/dữ liệu thật
GATE_STATE_DRAFT = "DỰ THẢO (ĐẠT guardrail)"  # artifact tạo tự động + guardrail PASS
GATE_STATE_PENDING = "CHỜ (thiếu điều kiện)"  # bị chặn, chờ thượng nguồn
GATE_STATE_MISSING = "THIẾU"        # chưa có checkpoint


def _status_str_passes(s: str) -> bool:
    """Chuỗi trạng thái có nghĩa PASS không (✅ PASS / [OK] PASS / PASS)."""
    up = s.upper()
    return ("PASS" in up) or ("✅" in s) or ("[OK]" in up)


def _guardrail_passed(cp: Dict) -> bool:
    """Đọc trường guardrail ĐA DẠNG một cách an toàn.

    Các cổng lưu guardrail theo nhiều hình dạng khác nhau (đã kiểm bằng
    checkpoint thật):
      - {"passed": true, ...}                     (G0, G1, G2, G8, G9)
      - {"status": "✅ PASS", "errors": []}       (G7 — KHÔNG có key 'passed')
      - "✅ PASS" / "[OK] PASS" (chuỗi thẳng)      (G3, G4, G5, G6)
    Hàm này chấp nhận cả 3 để không âm thầm coi G7 là 'chưa đạt'.
    """
    g = cp.get("guardrail")
    if isinstance(g, dict):
        if "passed" in g:
            return bool(g.get("passed"))
        status = g.get("status")
        if isinstance(status, str):
            return _status_str_passes(status)
        return False
    if isinstance(g, str):
        return _status_str_passes(g)
    return False


# ── Nhận diện giá trị THẬT vs placeholder/nhãn/phủ định ─────────────────────
_PLACEHOLDER_TOKENS = (
    "[CẦN", "CẦN ", "TBD", "N/A", "NONE", "NULL", "PENDING", "CHƯA",
    "UNLOCK", "NOT LOCK", "DỰ THẢO", "DRAFT", "PLACEHOLDER", "XXX", "...",
    "CHỜ", "ĐANG", "SẼ",
)


def _is_real_value(v) -> bool:
    """True nếu v là GIÁ TRỊ THẬT — không rỗng/None/placeholder/nhãn skill/phủ định.

    Chặn kiểu 'g2_irb_number = "[CẦN BỔ SUNG]"' hay '"TBD"' bị coi là đã có IRB.

    03/10/2026 — AND thêm vị từ trường chung `placeholder_contract.co_noi_dung_that` (mọi họ dấu hiệu), GIỮ NGUYÊN
    `_PLACEHOLDER_TOKENS` cũ. Trước đó «[TO BE COMPLETED]», «[TODO]», «___», «[đơn vị]», «[REQUIRE_HUMAN_INPUT]»,
    «[TÁC GIẢ ĐIỀN: …]», «[XÁC NHẬN THỦ CÔNG NGOÀI HỆ THỐNG]», ký hiệu đứng một mình «-»/«?» đều bị coi là số
    IRB/ngày khoá THẬT ⇒ tín hiệu đời thực (irb_approved, sap_locked, db_locked, peer) bật sai. Chỉ được CHẶT hơn.
    """
    if v is None:
        return False
    if isinstance(v, bool):
        return v
    s = str(v).strip()
    if not s:
        return False
    up = s.upper()
    if any(tok in up for tok in _PLACEHOLDER_TOKENS):
        return False
    return PC.co_noi_dung_that(v)


def _status_is_locked(status: Optional[str]) -> bool:
    """True nếu chuỗi trạng thái CÓ token 'LOCKED' đứng riêng và KHÔNG bị phủ định.

    Sửa bug substring (kiểm định đối kháng #7): 'UNLOCKED'/'NOT LOCKED'/'CHƯA
    LOCKED'/'PENDING ... LOCKED' KHÔNG được coi là đã khoá. Dùng ranh giới từ.

    Sửa 2026-09-06 (audit vòng 31): ranh giới từ `\\b` coi `_` là ký tự "từ"
    (thuộc `\\w`), nên `\\bLOCKED\\b` KHÔNG khớp với chính giá trị THẬT mà
    tools/lock_analysis_dataset.py ghi vào `database_lock_status` khi khóa dữ
    liệu thành công — `LOCKED_STATUS = "LOCKED_FOR_ANALYSIS"` (dòng 53, 621,
    697 của file đó). Kết quả: một checkpoint G5 hợp lệ (đường tương thích khi
    thiếu `quality_contract_version`) mang đúng giá trị đã khóa thật vẫn bị
    báo "CHƯA khóa". Đổi sang ranh giới CHỮ CÁI (không tính `_`/số): "LOCKED"
    không được có chữ cái NGAY TRƯỚC/SAU — vẫn loại đúng "BLOCKED..." (B là
    chữ cái liền trước) và "UNLOCKED" (đã bị chặn ở lớp phủ định phía trên).
    """
    if not status:
        return False
    up = str(status).upper()
    if any(neg in up for neg in ("UNLOCK", "NOT LOCK", "CHƯA", "PENDING", "SẼ ")):
        return False
    return re.search(r"(?<![A-Z])LOCKED(?![A-Z])", up) is not None


# ── Tín hiệu THỰC-TẾ (real-world) — nền tảng của mọi kết luận 'KHOÁ' ─────────
# Tách bạch "artifact đã tạo (guardrail PASS)" với "SỰ KIỆN THẬT đã xảy ra".
# Cổng chỉ được coi KHOÁ khi có tín hiệu thực-tế tương ứng, KHÔNG suy từ việc
# artifact tồn tại. Nguồn tín hiệu: trường bằng chứng có cấu trúc + guardrail
# của chính cổng, HOẶC study_meta.json do bác sĩ xác nhận.
def _thu_muc_de_tai(study: str, out_dir: Optional[Any], meta: Mapping[str, Any]) -> Optional[Path]:
    """Thư mục đề tài để CHẤM SỐNG: tường minh (`out_dir`) > ngữ cảnh lắp ráp G10 (meta["_g10"]["out_dir"]) > vị trí
    chuẩn <repo>/exports/<mã>. None khi mã đề tài rỗng/lạ hoặc thư mục không có."""
    if out_dir is None:
        ngu_canh = meta.get("_g10") if isinstance(meta.get("_g10"), Mapping) else {}
        out_dir = ngu_canh.get("out_dir")
    if out_dir is not None:
        d = Path(out_dir)
    elif study and re.fullmatch(r"[\w-]+", study):
        d = _GOC_REPO / "exports" / study
    else:
        return None
    return d if d.is_dir() else None


def _da_khoa_song(gate: str, study: str, d: Optional[Path], trang_thai_khoa: str) -> Optional[bool]:
    """Cổng `gate` còn KHOÁ khi chấm sống (cong_song — có bộ nhớ đệm + chốt chống vòng lặp); None khi không có thư mục
    để chấm (người gọi tự quyết đường lùi). Bộ chấm hỏng/vòng lặp ⇒ False (bi quan), không bao giờ True vì lỗi.

    THÊM 06/10/2026 (NGANG): bản cũ gọi thẳng gN_quality_gate.evaluate_study cho G4/G5/G8/G9/G10 — từ khi G10 chấm lại
    check_de_cuong (G10-02), chuỗi G10.evaluate → check_de_cuong.validate → real_world_signals → G10.evaluate … đệ quy
    tới RecursionError (bị nuốt thành «chưa khoá», ~23 giây mỗi lần trên C1a). cong_song cắt vòng ở tầng thứ hai."""
    if d is None:
        return None
    try:
        import cong_song as CS  # noqa: PLC0415 — import lười (cong_song import lười bộ chấm)

        # Checkpoint thiếu `study` mà thư mục đề tài đã biết ⇒ mã đề tài là tên thư mục (quy ước exports/<mã>).
        return CS.trang_thai_song(gate, study or d.name, d, repo_root=d.parent.parent).get("status") == trang_thai_khoa
    except Exception:  # noqa: BLE001 — không chấm được ⇒ chưa khoá
        return False


def real_world_signals(checkpoints: Dict[str, Dict],
                       meta: Optional[Dict] = None,
                       out_dir: Optional[Any] = None) -> Dict[str, bool]:
    """Trả các tín hiệu đời thực; artifact/checkpoint đơn thuần không đủ.

    `out_dir`: thư mục đề tài đang xét (06/10/2026) — mặc định lấy từ ngữ cảnh lắp ráp G10 rồi tới <repo>/exports/<mã>;
    bản cũ LUÔN chấm <repo>/exports/<mã> nên kiểm một bản sao/đề tài ngoài repo lại đọc tín hiệu của thư mục khác."""
    meta = meta or {}
    g2 = checkpoints.get("G2") or {}
    g4 = checkpoints.get("G4") or {}
    g5 = checkpoints.get("G5") or {}
    g8 = checkpoints.get("G8") or {}
    g9 = checkpoints.get("G9") or {}
    g10 = checkpoints.get("G10") or {}

    # SỬA 06/10/2026 (soát từng cổng — NGANG, CHUNG-A): có checkpoint của cổng VÀ biết thư mục đề tài ⇒ chấm SỐNG (cùng
    # định nghĩa G5–G10 dùng: g2_da_duyet; hợp đồng G4/G5/G8/G9/G10 qua cong_song). Thứ tự quyết định:
    #   1) chấm sống ĐẠT ⇒ True, bất kể checkpoint đã được bộ chấm đóng dấu phiên bản hay chưa (G4 khoá thật mà
    #      checkpoint chưa có quality_contract_version từng bị báo «SAP chưa khoá» ở đây);
    #   2) checkpoint CÓ hợp đồng chất lượng ⇒ chấm sống quyết định (không đạt / không đo được ⇒ False — không bao giờ
    #      lùi về trạng thái LƯU của công cụ);
    #   3) checkpoint KIỂU CŨ (chưa có hợp đồng) ⇒ giữ nhánh cũ: trường bằng chứng có cấu trúc + cờ đời thực bác sĩ khai
    #      trong study_meta (irb_approved/sap_lock_date/… — cơ chế doctrine dieu-phoi-nghien-cuu; KHÔNG phải trạng thái
    #      công cụ tự lưu).
    def _song(gate: str, cp: Mapping[str, Any], trang_thai_khoa: str) -> Optional[bool]:
        if not cp:
            return None
        study = str(cp.get("study") or "").strip()
        return _da_khoa_song(gate, study, _thu_muc_de_tai(study, out_dir, meta), trang_thai_khoa)

    # G2: «G2 đã duyệt» = g7_quality_gate.g2_da_duyet (chữ ký sổ cái khớp gói hiện tại + hợp đồng chất lượng) — bản cũ
    # đọc quality_gate.status LƯU: G2 đã duyệt rồi đề cương/cỡ mẫu đổi (dấu đầu vào lệch) vẫn «irb_approved».
    irb_song: Optional[bool] = None
    if g2:
        study2 = str(g2.get("study") or "").strip()
        d2 = _thu_muc_de_tai(study2, out_dir, meta)
        if d2 is not None:
            try:
                import g7_quality_gate as G7Q  # noqa: PLC0415

                irb_song = G7Q.g2_da_duyet(study2 or d2.name, d2, repo_root=d2.parent.parent)[0] is True
            except Exception:  # noqa: BLE001 — bộ chấm hỏng ⇒ chưa duyệt (bi quan)
                irb_song = False
    if irb_song is True:
        irb = True
    elif g2.get("quality_contract_version"):
        irb = False
    else:
        irb = (
            _guardrail_passed(g2)
            and _is_real_value(g2.get("g2_irb_number"))
            and _is_real_value(g2.get("g2_approval_date"))
        ) or bool(meta.get("irb_approved"))

    # G4 — SỬA 2026-07-29 (F6): g4_lock_date/g4_status không được approve_gate cập nhật khi ký thật; chấm trực tiếp.
    song4 = _song("G4", g4, "PASS_G4_SAP_LOCKED")
    if song4 is True:
        sap = True
    elif g4.get("quality_contract_version"):
        # Không có thư mục để chấm: audit/verifier chạy trong TemporaryDirectory pin trạng thái vừa chấm vào meta.
        sap = song4 is None and meta.get("g4_quality_status") == "PASS_G4_SAP_LOCKED"
    else:
        sap = (
            _guardrail_passed(g4)
            and (_is_real_value(g4.get("g4_lock_date"))
                 or _status_is_locked(g4.get("g4_status")))
        ) or _is_real_value(meta.get("sap_lock_date"))

    song5 = _song("G5", g5, "PASS_G5_DATA_LOCKED")
    if song5 is True:
        db = True
    elif g5.get("quality_contract_version"):
        # Không có thư mục để chấm: audit/verifier chạy trong TemporaryDirectory pin trạng thái vừa chấm vào meta.
        db = song5 is None and (
            meta.get("g5_quality_status") == "PASS_G5_DATA_LOCKED"
            and _is_real_value(meta.get("data_lock_date"))
        )
    else:
        db = _status_is_locked(g5.get("database_lock_status")) \
            or _is_real_value(meta.get("data_lock_date"))

    # Kết quả phân tích thật KHÔNG do pipeline sinh — chỉ bác sĩ xác nhận. SỬA 06/10/2026 (NGANG): `is True` như G7/G8
    # (bản cũ bool(...) ⇒ chuỗi «false»/«chưa» thành True).
    results = meta.get("results_final") is True

    # G8 — VÁ 04/10/2026: cổng CỨNG (INDEPENDENT_PEER_REVIEWER); nhánh cũ đọc trường KHÔNG mã nào ghi
    # (`independent_peer_review_approved`/`peer_review_approval_date`) ⇒ chỉ «đã duyệt» khi study_meta TỰ KHAI.
    song8 = _song("G8", g8, "PASS_G8_REVIEW_RECORDED")
    if song8 is True:
        peer = True
    elif g8.get("quality_contract_version"):
        peer = False
    else:
        peer = (
            _guardrail_passed(g8)
            and g8.get("independent_peer_review_approved") is True
            and _is_real_value(g8.get("peer_review_approval_date"))
        ) or bool(meta.get("peer_review_approved"))

    # G9 — SỬA 05/10/2026 (G9-10): không chấm sống được ⇒ CHƯA khoá (không rơi về trường g9_quality_status gõ tay).
    song9 = _song("G9", g9, "PASS_G9_PUBLICATION_INTEGRITY_LOCKED")
    if song9 is True:
        integ = True
    elif g9.get("quality_contract_version"):
        integ = False
    else:
        integ = (
            g9.get("submission_package_ready") is True and _guardrail_passed(g9)
        ) or bool(meta.get("integrity_signed"))

    # G10 — SỬA 05/10/2026 (cùng lỗi G9-10): không chấm sống được ⇒ CHƯA khoá (không rơi về g10_quality_status).
    song10 = _song("G10", g10, "PASS_G10_RELEASE_PACKAGE_LOCKED")
    if song10 is True:
        release = True
    elif g10.get("quality_contract_version"):
        release = False
    else:
        release = (
            g10.get("release_package_locked") is True
            and _guardrail_passed(g10)
        ) or bool(meta.get("g10_release_locked"))

    return {"irb_approved": irb, "sap_locked": sap, "db_locked": db,
            "results_final": results, "peer_review_approved": peer,
            "integrity_signed": integ, "release_locked": release}


def normalize_pipeline_gate_state(pipeline_gate: str, cp: Optional[Dict],
                                  meta: Optional[Dict] = None) -> str:
    """Suy trạng thái ARTIFACT của 1 cổng pipeline (DRAFT/PENDING/MISSING).

    LƯU Ý sau kiểm định đối kháng: hàm này KHÔNG còn tự kết luận KHOÁ từ việc 1
    trường non-empty (bug #8) hay substring 'LOCKED' (bug #7). 'KHOÁ' là khái
    niệm THỰC-TẾ, do real_world_signals() + skill_gate_state() quyết định. Ở đây
    chỉ phản ánh: artifact đã tạo + guardrail PASS -> DỰ THẢO; chưa -> CHỜ; không
    có checkpoint -> THIẾU. Nhưng nếu tín hiệu thực-tế của cổng cứng đã bật thì
    nâng lên KHOÁ (để bảng trạng thái phản ánh đúng khi bác sĩ đã cấp bằng chứng).
    """
    if not cp:
        return GATE_STATE_MISSING

    # Với cổng cứng, kiểm tín hiệu thực-tế của CHÍNH nó (dựng cps 1-phần tử).
    sig = real_world_signals({pipeline_gate: cp}, meta)
    if pipeline_gate == "G2" and sig["irb_approved"]:
        return GATE_STATE_LOCKED
    if pipeline_gate == "G4" and sig["sap_locked"]:
        return GATE_STATE_LOCKED
    if pipeline_gate == "G5" and sig["db_locked"]:
        return GATE_STATE_LOCKED
    if pipeline_gate == "G8" and sig["peer_review_approved"]:
        return GATE_STATE_LOCKED
    if pipeline_gate == "G9" and sig["integrity_signed"]:
        return GATE_STATE_LOCKED
    if pipeline_gate == "G10" and sig["release_locked"]:
        return GATE_STATE_LOCKED

    return GATE_STATE_DRAFT if _guardrail_passed(cp) else GATE_STATE_PENDING


# Cổng SKILL nào KHOÁ được nhờ tín hiệu THỰC-TẾ nào (số còn lại tối đa DỰ THẢO).
# skill G6 (Dữ liệu) & G7 (Phân tích) KHÔNG có cổng pipeline nào sinh bằng chứng
# thật -> chỉ khoá qua tín hiệu do bác sĩ xác nhận (sửa dead-end #11).
SKILL_GATE_LOCK_SIGNAL: Dict[str, str] = {
    "G2": "sap_locked",       # Protocol chốt khi SAP đã ký (thiết kế/cỡ mẫu đã có)
    "G3": "irb_approved",     # Đạo đức
    "G6": "db_locked",        # Dữ liệu đã khoá thật
    "G7": "results_final",    # Phân tích có kết quả thật
    "G8": "peer_review_approved",  # Báo cáo đã được bình duyệt độc lập
    "G9": "integrity_signed", # Công bố: gói liêm chính đã ký
}


def skill_gate_state(skill_gate: str, checkpoints: Dict[str, Dict],
                     meta: Optional[Dict] = None) -> str:
    """Suy trạng thái 1 cổng SKILL.

    Hai tầng (sửa sau kiểm định đối kháng):
      1) KHOÁ chỉ khi TÍN HIỆU THỰC-TẾ tương ứng bật (SKILL_GATE_LOCK_SIGNAL) —
         không suy KHOÁ từ việc artifact tồn tại.
      2) Chưa khoá thì lấy trạng thái ARTIFACT gộp từ cổng pipeline nguồn:
         THIẾU nếu mọi nguồn thiếu; CHỜ nếu có nguồn chờ/thiếu; ngược lại DỰ THẢO.
    """
    signals = real_world_signals(checkpoints, meta)
    sig_key = SKILL_GATE_LOCK_SIGNAL.get(skill_gate)
    if sig_key and signals.get(sig_key):
        return GATE_STATE_LOCKED

    sources = SKILL_TO_PIPELINE_GATE.get(skill_gate, [])
    if not sources:
        # Cổng skill không có nguồn pipeline (vd G6 Dữ liệu): THIẾU cho tới khi
        # có tín hiệu thực-tế (đã xử ở tầng 1).
        return GATE_STATE_MISSING
    states = [
        normalize_pipeline_gate_state(pg, checkpoints.get(pg), meta)
        for pg in sources
    ]
    if all(s == GATE_STATE_MISSING for s in states):
        return GATE_STATE_MISSING
    if any(s in (GATE_STATE_PENDING, GATE_STATE_MISSING) for s in states):
        return GATE_STATE_PENDING
    return GATE_STATE_DRAFT


def readiness_report(checkpoints: Dict[str, Dict],
                     meta: Optional[Dict] = None) -> List[Dict[str, str]]:
    """Đánh giá 4 mốc 'sẵn sàng' — cổng mềm (dự thảo) + TÍN HIỆU THỰC-TẾ (cứng).

    Trả list dict{moc, dat, chi_tiet}. 'dat' ∈ {'ĐẠT (khoá...)', 'ĐẠT (dự
    thảo...)', 'CHƯA ĐẠT'}. Điều kiện cứng dựa TRỰC TIẾP trên real_world_signals
    (irb_approved/sap_locked/db_locked/results_final/integrity_signed), không suy
    từ artifact — nên không thể báo 'đạt' khi chưa có sự kiện thật.
    """
    signals = real_world_signals(checkpoints, meta)
    skill_states = {
        sg: skill_gate_state(sg, checkpoints, meta) for sg in SKILL_GATES
    }
    sig_label = {
        "irb_approved": "phê duyệt IRB thật",
        "sap_locked": "SAP đã ký khoá",
        "db_locked": "dữ liệu đã khoá thật",
        "results_final": "kết quả phân tích thật (bác sĩ xác nhận)",
        "peer_review_approved": "bình duyệt độc lập đã phê duyệt đúng vai trò",
        "integrity_signed": "gói liêm chính đã ký",
    }
    out: List[Dict[str, str]] = []
    for label, need_gates, hard_signals, extra in READINESS_MILESTONES:
        states = [skill_states.get(g, GATE_STATE_MISSING) for g in need_gates]
        hard_ok = all(signals.get(s) for s in hard_signals)
        soft_ok = all(s in (GATE_STATE_LOCKED, GATE_STATE_DRAFT) for s in states)
        if hard_signals and hard_ok and all(
                s == GATE_STATE_LOCKED for s in states):
            dat = "ĐẠT (khoá — có bằng chứng thật)"
        elif hard_ok and soft_ok:
            dat = ("ĐẠT (dự thảo — chờ bác sĩ điền/nộp)" if not hard_signals
                   else "ĐẠT (đủ điều kiện thật)")
        else:
            dat = "CHƯA ĐẠT"
        blockers: List[str] = []
        for s in hard_signals:
            if not signals.get(s):
                blockers.append(f"thiếu {sig_label.get(s, s)}")
        for g, st in zip(need_gates, states):
            if st in (GATE_STATE_PENDING, GATE_STATE_MISSING):
                blockers.append(f"cổng skill {g} ({SKILL_GATES[g][0]}): {st}")
        detail = extra
        if blockers:
            detail += " | Chặn bởi: " + "; ".join(blockers)
        out.append({"moc": label, "dat": dat, "chi_tiet": detail})
    return out


if __name__ == "__main__":
    # Tự kiểm nhanh: in tóm tắt canon để mắt thường soát.
    print("=== skill_standards.py — tự kiểm ===")
    print(f"Số nhãn trạng thái hợp lệ: {len(VALID_STATUS_TAGS)}")
    print(f"Số mục đề cương: {len(DE_CUONG_SECTIONS)} (cần = 18)")
    print(f"Số thành phần protocol lõi: {len(PROTOCOL_CORE_ITEMS)} (cần = 24)")
    print(f"Số cổng skill: {len(SKILL_GATES)} (cần = 10)")
    print(f"Số mã thiết kế có chuẩn báo cáo: {len(REPORTING_STANDARDS)}")
    print(f"Số mốc sẵn sàng: {len(READINESS_MILESTONES)}")
    print(f"Số tham chiếu pháp lý: {len(LEGAL_ETHICS_REFS)}")
    print("Bản đồ chéo pipeline->skill:")
    for pg, sgs in PIPELINE_TO_SKILL_GATE.items():
        print(f"  pipeline {pg} -> skill {', '.join(sgs)}")
