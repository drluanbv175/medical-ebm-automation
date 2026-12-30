#!/usr/bin/env python3
"""Hợp đồng chất lượng cho pipeline G1: Thiết kế và nền đề cương.

G1 có hai tầng khác nhau:

1. Tầng tự động: sinh đủ artifact, kiểm thiết kế, chuẩn báo cáo, truy nguyên
   bằng chứng và tính nhất quán kỹ thuật.
2. Tầng xác nhận phương pháp: PI/methodologist chốt thiết kế, mục tiêu, kết cục,
   quần thể, tính khả thi và đã đọc lại bằng chứng.

Không được dùng việc "đã sinh file" thay cho kết luận G1 đã qua. Module trả một
trong ba trạng thái:

- BLOCKED: lỗi kỹ thuật/liêm chính hoặc thiếu tiền đề G0.
- DRAFT_READY_NEEDS_HUMAN_REVIEW: phần tự động đạt, còn quyết định người thật.
- PASS_G1_CONFIRMED: cả phần tự động và xác nhận người thật đều đủ.
"""

from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from pathlib import Path
from typing import Any, Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

import annex2_quality_gate as A2X
import bien_the_thiet_ke as _BT
import cong_song as CS
import g0_tong_hop as GT
import gioi_tinh_sager as GTS
import hon_hop as _HH
import ket_cuc_consort as KCC
import khung_de_tai as KD
import placeholder_contract as PC
import skill_standards as S
import so_rui_ro as RR

STATUS_BLOCKED = "BLOCKED"
STATUS_DRAFT_READY = "DRAFT_READY_NEEDS_HUMAN_REVIEW"
STATUS_CONFIRMED = "PASS_G1_CONFIRMED"
QUALITY_CONTRACT_VERSION = "G1-2026.1"

REQUIRED_ARTIFACT_KEYS = ("A1b", "A2", "A2b", "A13", "A13b")

_REQUIRED_SECTIONS: Dict[str, Sequence[str]] = {
    "A1b": (
        "PROJECT CHARTER",
        "Mục tiêu SMART",
        "Phạm vi",
        "Governance",
        "Milestone",
    ),
    "A2": (
        "ĐỀ CƯƠNG LÕI",
        "Quản trị tài liệu",
        "Cơ sở khoa học và khoảng trống",
        "Mục tiêu, câu hỏi và giả thuyết",
        "Thiết kế, địa điểm và thời gian",
        "Quần thể, tiêu chí chọn và tuyển mẫu",
        "Can thiệp/phơi nhiễm và đối chứng",
        "Kết cục và lịch đánh giá",
        "Cỡ mẫu",
        "Quản lý dữ liệu, bảo mật và chất lượng",
        "Đạo đức, an toàn và đăng ký",
        "Giám sát, sửa đổi và phổ biến",
        "Tài liệu tham khảo và phụ lục",
        "BẢNG THIẾT KẾ ỨNG VIÊN",
        "KIỂM SOÁT",
        "Chuẩn báo cáo",
        "Chuẩn đề cương/protocol",
        "SAP SKELETON",
    ),
    "A2b": (
        "EVIDENCE LEDGER",
        "Chiến lược tìm kiếm",
        "PMID/DOI",
        "Khoảng trống",
    ),
    "A13": (
        "RACI",
        "GANTT",
        "KINH PHÍ",
        "QUALITY-BY-DESIGN",
    ),
    "A13b": (
        "RISK REGISTER",
        "CAPA",
        "Chủ nhân",
        "Ngày rà",
    ),
}

_REPORTING_TOKENS: Dict[str, Sequence[str]] = {
    "rct": ("CONSORT 2025",),
    "cohort": ("STROBE",),
    "case_control": ("STROBE",),
    "cross_sectional": ("STROBE",),
    "diagnostic": ("STARD",),
    "sr_ma": ("PRISMA 2020",),
    "prediction": ("TRIPOD+AI",),
    "qualitative": ("COREQ", "SRQR"),
}

_PROTOCOL_TOKENS: Dict[str, Sequence[str]] = {
    "rct": ("SPIRIT 2025",),
    "sr_ma": ("PRISMA-P",),
}

_STANDARDS_BASIS = (
    {
        "standard": "EQUATOR Network",
        "scope": "Bản đồ guideline theo loại nghiên cứu",
        "url": "https://www.equator-network.org/library/",
    },
    {
        "standard": "SPIRIT 2025",
        "scope": "Protocol thử nghiệm ngẫu nhiên",
        "pmid": "40294593",
        "doi": "10.1001/jama.2025.4486",
    },
    {
        "standard": "CONSORT 2025",
        "scope": "Báo cáo kết quả thử nghiệm ngẫu nhiên",
        "doi": "10.1136/bmj-2024-081123",
    },
    {
        # 15/12/2026: thi hành ở ket_cuc_consort.kiem qua G1-HUMAN-02 (thử nghiệm)
        "standard": "CONSORT-Outcomes 2022",
        "scope": "Kết cục chính thử nghiệm đủ biến đo · chỉ số phân tích · cách tổng hợp · thời điểm",
        "pmid": "36511921",
        "doi": "10.1001/jama.2022.21022",
    },
    {
        "standard": A2X.VERSION,
        "scope": "Thử nghiệm có yếu tố phi tập trung, pragmatic và/hoặc RWD",
        "url": A2X.SOURCE_URL,
    },
    {
        # 15/12/2026: thi hành ở annex2_quality_gate.kiem_precis2 — thử nghiệm khai yếu tố pragmatic phải có bảng
        # chín miền 1–5 kèm lý do.
        "standard": "PRECIS-2 2015",
        "scope": "Mức thực dụng–giải thích của thiết kế thử nghiệm (chín miền) khi khai yếu tố pragmatic",
        "pmid": "25956159",
        "doi": "10.1136/bmj.h2147",
    },
    {
        "standard": "PRISMA-P 2015",
        "scope": "Protocol tổng quan hệ thống",
        "doi": "10.1186/2046-4053-4-1",
    },
    {
        "standard": "ICH E6(R3)",
        "scope": "Quality-by-design và GCP cho thử nghiệm lâm sàng",
        "url": "https://www.ema.europa.eu/en/ich-e6-good-clinical-practice-scientific-guideline",
    },
    {
        "standard": "ICH E8(R1) — General considerations for clinical studies",
        "scope": "NTC-G1-1/2: thiết kế phù hợp mục đích, chất lượng từ khâu thiết kế",
        "url": "https://www.ema.europa.eu/en/scientific-guidelines/ich-e8-general-considerations-clinical-studies",
    },
    {
        "standard": "ICH E9(R1) — Addendum on Estimands and Sensitivity Analysis",
        "scope": "NTC-G1-3: estimand và biến cố xen giữa định trước trong đề cương",
        "url": "https://database.ich.org/sites/default/files/E9-R1_Step4_Guideline_2019_1203.pdf",
    },
    {
        "standard": "STROBE (von Elm và cs., 2007)",
        "scope": "NTC-G1-4: chuẩn báo cáo cho thiết kế quan sát",
        "pmid": "18064739",
        "doi": "10.1016/S0140-6736(07)61602-X",
    },
    {
        "standard": "STARD 2015",
        "scope": "NTC-G1-4: chuẩn báo cáo cho nghiên cứu độ chính xác chẩn đoán",
        "pmid": "26511519",
        "doi": "10.1136/bmj.h5527",
    },
    {
        "standard": "TRIPOD+AI (2024)",
        "scope": "NTC-G1-4: chuẩn báo cáo cho mô hình dự báo",
        "pmid": "38626948",
        "doi": "10.1136/bmj-2023-078378",
    },
    {
        "standard": "PRISMA 2020",
        "scope": "NTC-G1-4: chuẩn báo cáo cho tổng quan hệ thống",
        "pmid": "33782057",
        "doi": "10.1136/bmj.n71",
    },
    {
        "standard": "GRAMMS (O'Cathain và cs., 2008)",
        "scope": "NTC-G1-4: chuẩn báo cáo cho nghiên cứu hỗn hợp định tính–định lượng",
        "pmid": "18416914",
        "doi": "10.1258/jhsrp.2007.007074",
    },
    {
        "standard": "Singapore Statement on Research Integrity (2010)",
        "scope": "NTC-G1-5: trung thực trong trích dẫn và trình bày",
        "pmid": "21390871",
        "doi": "10.1080/08989621.2011.557296",
    },
    {
        "standard": "ICMJE Recommendations (Updated January 2026)",
        "scope": "NTC-G1-5: trích dẫn chính xác, nguồn kiểm chứng được",
        "url": "https://www.icmje.org/recommendations/",
    },
)

#: 10/12/2026 (Q8 của tools/lop_quy_chuan.py — bác sĩ: «Hãy đảm bảo hệ thống đã đạt tất cả các tiêu chuẩn quốc tế
#: cho nghiên cứu y khoa»): chuẩn báo cáo và công cụ thẩm định mà hệ THI HÀNH ở đề cương (bảng mục K17, sổ biến thể
#: thiết kế, bảng mục gốc, danh mục chuẩn theo thiết kế).
#: Mỗi dòng: (tên chuẩn, PMID, DOI, phạm vi) — đã đối chiếu PubMed 10/12/2026; Q6 đòi sổ quy chuẩn gắn G1 cho
#: đúng các chuẩn này và ngược lại, Q8 đòi mọi chuẩn mã thi hành có trong sổ.
_CHUAN_THI_HANH_DE_CUONG = (
    ('RECORD 2015', '26440803', '10.1371/journal.pmed.1001885',
     'chuẩn báo cáo hệ thi hành ở đề cương (K17 · biến thể thiết kế)'),
    ('CONSORT-ROUTINE 2021', '33926904', '10.1136/bmj.n857',
     'chuẩn báo cáo hệ thi hành ở đề cương (K17 · biến thể thiết kế)'),
    ('CROSS 2021', '33886027', '10.1007/s11606-021-06737-1',
     'chuẩn báo cáo hệ thi hành ở đề cương (K17 · biến thể thiết kế)'),
    ('COSMIN 2021', '33818733', '10.1007/s11136-021-02822-4',
     'chuẩn báo cáo hệ thi hành ở đề cương (K17 · biến thể thiết kế)'),
    ('COREQ 2007', '17872937', '10.1093/intqhc/mzm042',
     'chuẩn báo cáo hệ thi hành ở đề cương (K17 · biến thể thiết kế)'),
    ('SRQR 2014', '24979285', '10.1097/ACM.0000000000000388',
     'chuẩn báo cáo hệ thi hành ở đề cương (K17 · biến thể thiết kế)'),
    ('SQUIRE 2.0', '26369893', '10.1136/bmjqs-2015-004411',
     'chuẩn báo cáo hệ thi hành ở đề cương (K17 · biến thể thiết kế)'),
    ('StaRI 2017', '28264797', '10.1136/bmj.i6795',
     'chuẩn báo cáo hệ thi hành ở đề cương (K17 · biến thể thiết kế)'),
    ('TARGET 2025', '40903028', '10.1136/bmj-2025-087179',
     'chuẩn báo cáo hệ thi hành ở đề cương (K17 · biến thể thiết kế)'),
    ('RECORD-PE 2018', '30429167', '10.1136/bmj.k3532',
     'chuẩn báo cáo hệ thi hành ở đề cương (K17 · biến thể thiết kế)'),
    ('ACCORD 2024', '38261576', '10.1371/journal.pmed.1004326',
     'chuẩn báo cáo hệ thi hành ở đề cương (K17 · biến thể thiết kế)'),
    ('CHEERS 2022', '35017145', '10.1136/bmj-2021-067975',
     'chuẩn báo cáo hệ thi hành ở đề cương (K17 · biến thể thiết kế)'),
    ('TREND 2004', '14998794', '10.2105/ajph.94.3.361',
     'chuẩn báo cáo hệ thi hành ở đề cương (K17 · biến thể thiết kế)'),
    ('CARE 2013', '24228906', '10.1186/1752-1947-7-223',
     'chuẩn báo cáo hệ thi hành ở đề cương (K17 · biến thể thiết kế)'),
    ('CONSORT Cluster 2012', '22951546', '10.1136/bmj.e5661',
     'chuẩn báo cáo hệ thi hành ở đề cương (K17 · biến thể thiết kế)'),
    ('CONSORT NI 2012', '23268518', '10.1001/jama.2012.87802',
     'chuẩn báo cáo hệ thi hành ở đề cương (K17 · biến thể thiết kế)'),
    ('STARD-AI 2025', '40954311', '10.1038/s41591-025-03953-8',
     'chuẩn báo cáo hệ thi hành ở đề cương (K17 · biến thể thiết kế)'),
    ('SPIRIT-AI 2020', '32908284', '10.1038/s41591-020-1037-7',
     'đề cương thử nghiệm có can thiệp AI (K17)'),
    ('TRIPOD-LLM 2025', '39779929', '10.1038/s41591-024-03425-5',
     'chuẩn báo cáo hệ thi hành ở đề cương (K17 · biến thể thiết kế)'),
    ('STROBE-Equity 2025', '40903054', '10.1136/bmj-2024-083882',
     'chuẩn báo cáo hệ thi hành ở đề cương (K17 · biến thể thiết kế)'),
    # 22/12/2026 — nghiên cứu ước lượng tỷ lệ hiện mắc/mới mắc; mức chặn theo đợt DC-20261222-STROBE-EPIC
    ('STROBE-EPIC 2026', '42475690', '10.7326/ANNALS-25-02412',
     'đề cương cắt ngang ước lượng tỷ lệ hiện mắc/mới mắc (K17, cộng thêm vào STROBE)'),
    # 13/12/2026 — phần mở rộng có điều kiện (⚪ khi kích hoạt, chưa có bảng mục)
    ('SPIRIT-PRO 2018', '29411037', '10.1001/jama.2017.21903',
     'đề cương thử nghiệm có kết cục do người bệnh báo cáo (K17, có điều kiện)'),
    ('CONSORT Pilot 2016', '27777223', '10.1136/bmj.i5239',
     'thử nghiệm ngẫu nhiên thí điểm/khả thi (K17, có điều kiện)'),
    ('SAGER 2016', '29451543', '10.1186/s41073-016-0007-6',
     'phân tích/so sánh theo giới tính và giới (K17, có điều kiện)'),
    ('GRIPP2 2017', '28768629', '10.1136/bmj.j3453',
     'người bệnh/công chúng tham gia vào nghiên cứu (K17, có điều kiện)'),
    ('CHART 2025', '40745595', '10.1186/s12916-025-04274-w',
     'nghiên cứu chatbot AI tư vấn sức khoẻ (K17, có điều kiện)'),
    ('SANRA 2019', '30962953', '10.1186/s41073-019-0064-8',
     'chương tổng quan tài liệu của đề cương (tổng quan tường thuật)'),
    ('PRISMA-S 2021', '34285662', '10.5195/jmla.2021.962',
     'mục mô tả tìm kiếm của chương tổng quan tài liệu'),
    ('CONSORT-SW 2018', '30413417', '10.1136/bmj.k1614',
     'chuẩn báo cáo hệ thi hành ở đề cương (K17 · biến thể thiết kế)'),
    ('PRIOR 2022', '35944924', '10.1136/bmj-2022-070849',
     'chuẩn báo cáo hệ thi hành ở đề cương (K17 · biến thể thiết kế)'),
    ('CONSORT crossover 2019', '31366597', '10.1136/bmj.l4378',
     'chuẩn báo cáo hệ thi hành ở đề cương (K17 · biến thể thiết kế)'),
    ('CONSORT factorial 2023', '38051324', '10.1001/jama.2023.19793',
     'chuẩn báo cáo hệ thi hành ở đề cương (K17 · biến thể thiết kế)'),
    ('STROBE-MR 2021', '34698778', '10.1001/jama.2021.18236',
     'chuẩn báo cáo hệ thi hành ở đề cương (K17 · biến thể thiết kế)'),
    ('GRRAS 2011', '21130355', '10.1016/j.jclinepi.2010.03.002',
     'chuẩn báo cáo hệ thi hành ở đề cương (K17 · biến thể thiết kế)'),
    ('CENT 2015', '25976398', '10.1136/bmj.h1738',
     'chuẩn báo cáo hệ thi hành ở đề cương (K17 · biến thể thiết kế)'),
    ('SPENT 2019', '32107202', '10.1136/bmj.m122',
     'đề cương thử nghiệm N-of-1 (biến thể thiết kế)'),
    ('PRISMA-ScR 2018', '30178033', '10.7326/M18-0850',
     'chuẩn báo cáo hệ thi hành ở đề cương (K17 · biến thể thiết kế)'),
    ('PRISMA-NMA 2015', '26030634', '10.7326/M14-2385',
     'chuẩn báo cáo hệ thi hành ở đề cương (K17 · biến thể thiết kế)'),
    ('JBI 2015 (umbrella reviews)', '26360830', '10.1097/XEB.0000000000000055',
     'chuẩn báo cáo hệ thi hành ở đề cương (K17 · biến thể thiết kế)'),
    ('JBI 2020 (scoping reviews)', '33038124', '10.11124/JBIES-20-00167',
     'chuẩn báo cáo hệ thi hành ở đề cương (K17 · biến thể thiết kế)'),
    ('HARPER 2023', '36215113', '10.1002/pds.5507',
     'mẫu đề cương nghiên cứu dữ liệu thực (bảng mục gốc)'),
    ('CHERRIES 2004', '15471760', '10.2196/jmir.6.3.e34',
     'họ chuẩn báo cáo nhận diện khi PI khai chuẩn mở rộng (chưa có bảng mục)'),
    ('STREGA 2009', '19189221', '10.1007/s10654-008-9302-y',
     'họ chuẩn báo cáo nhận diện khi PI khai chuẩn mở rộng (chưa có bảng mục)'),
    ('MOOSE 2000', '10789670', '10.1001/jama.283.15.2008',
     'họ chuẩn báo cáo nhận diện khi PI khai chuẩn mở rộng (chưa có bảng mục)'),
    ('TIDieR 2014', '24609605', '10.1136/bmj.g1687',
     'mô tả can thiệp trong danh mục chuẩn theo thiết kế'),
    ('RoB 2 (2019)', '31462531', '10.1136/bmj.l4898',
     'công cụ thẩm định nguy cơ sai lệch/độ tin cậy ghi trong kế hoạch đề cương (biến thể thiết kế)'),
    ('ROBINS-I (2016)', '27733354', '10.1136/bmj.i4919',
     'công cụ thẩm định nguy cơ sai lệch/độ tin cậy ghi trong kế hoạch đề cương (biến thể thiết kế)'),
    ('ROBINS-E (2024)', '38555664', '10.1016/j.envint.2024.108602',
     'công cụ thẩm định nguy cơ sai lệch/độ tin cậy ghi trong kế hoạch đề cương (biến thể thiết kế)'),
    ('AMSTAR 2 (2017)', '28935701', '10.1136/bmj.j4008',
     'công cụ thẩm định nguy cơ sai lệch/độ tin cậy ghi trong kế hoạch đề cương (biến thể thiết kế)'),
    # 16/12/2026 (loại 3/23): chất lượng phương pháp của báo cáo ca (biến thể case_report)
    ('Murad 2018', '29420178', '10.1136/bmjebm-2017-110853',
     'công cụ thẩm định nguy cơ sai lệch/độ tin cậy ghi trong kế hoạch đề cương (biến thể thiết kế)'),
    ('ROBIS (2016)', '26092286', '10.1016/j.jclinepi.2015.06.005',
     'công cụ thẩm định nguy cơ sai lệch/độ tin cậy ghi trong kế hoạch đề cương (biến thể thiết kế)'),
    ('QUADAS-3 (2026)', '41698208', '10.7326/ANNALS-25-02104',
     'công cụ thẩm định nguy cơ sai lệch/độ tin cậy ghi trong kế hoạch đề cương (biến thể thiết kế)'),
    ('QUADAS-2 (2011)', '22007046', '10.7326/0003-4819-155-8-201110180-00009',
     'công cụ thẩm định nguy cơ sai lệch/độ tin cậy ghi trong kế hoạch đề cương (biến thể thiết kế)'),
    ('QUADAS-C (2021)', '34698503', '10.7326/M21-2234',
     'công cụ thẩm định nguy cơ sai lệch/độ tin cậy ghi trong kế hoạch đề cương (biến thể thiết kế)'),
    ('PROBAST+AI (2025)', '40127903', '10.1136/bmj-2024-082505',
     'công cụ thẩm định nguy cơ sai lệch/độ tin cậy ghi trong kế hoạch đề cương (biến thể thiết kế)'),
    ('CINeMA (2020)', '32243458', '10.1371/journal.pmed.1003082',
     'công cụ thẩm định nguy cơ sai lệch/độ tin cậy ghi trong kế hoạch đề cương (biến thể thiết kế)'),
    ('JBI case series checklist (2020)', '33038125', '10.11124/JBISRIR-D-19-00099',
     'công cụ thẩm định nguy cơ sai lệch/độ tin cậy ghi trong kế hoạch đề cương (biến thể thiết kế)'),
    ('COSMIN Risk of Bias (2020)', '33267819', '10.1186/s12874-020-01179-5',
     'công cụ thẩm định nguy cơ sai lệch/độ tin cậy ghi trong kế hoạch đề cương (biến thể thiết kế)'),
)
_STANDARDS_BASIS = _STANDARDS_BASIS + tuple(
    {"standard": t, "scope": p, "pmid": m, "doi": d} for t, m, d, p in _CHUAN_THI_HANH_DE_CUONG) + (
    {"standard": "Cochrane EPOC — Suggested risk of bias criteria for EPOC reviews (2017)",
     "scope": "tiêu chí nguy cơ sai lệch cho chuỗi thời gian ngắt quãng (biến thể thiết kế)",
     "url": "https://epoc.cochrane.org/sites/epoc.cochrane.org/files/uploads/Resources-for-authors2017/"
            "suggested_risk_of_bias_criteria_for_epoc_reviews.pdf"},
)

_REVIEW_ROLES = {
    "pi",
    "principal investigator",
    "research lead",
    "methodologist",
    "nhà phương pháp",
    "chủ nhiệm",
}


# Dấu hiệu «chưa điền» CŨ của G1 — chuỗi con trên value.upper(), không phân biệt hoa/thường. GIỮ NGUYÊN.
_PLACEHOLDER_MARKERS = ("[CẦN", "[REQUIRE_HUMAN", "CHƯA XÁC NHẬN")
# Bổ sung cho vị từ QUYẾT ĐỊNH tiêu chí (_filled) — vá 03/10/2026 theo kiểm toán (đã chạy: mỗi chuỗi dưới đây
# nằm trong trường gate_params.G1 vẫn ra PASS_G1_CONFIRMED). Hợp marker riêng của G0 («___», «[TODO»,
# «SUY RA TỪ TOPIC» = ô P/I/E của khuôn A1, «XXX») để một trường dùng chung giữa G0/G1 được chấm cùng một
# kiểu; cộng ô mẫu của CHÍNH khuôn G1 mà hợp đồng chung chưa có: «[CHỜ …]» (thẻ chờ của SAP),
# «[từ §2 Bias Control]» (con trỏ đứng thay nội dung), «[tỷ lệ/trung bình]» (lựa chọn chưa chốt ở SAP §12)
# và mặt nạ ngày «[DD/MM/YYYY]». Cố ý KHÔNG đưa vào _present: _present còn dựng chữ cho artifact (_text, kể
# cả TIÊU ĐỀ PubMed ở A2b) — «47,XXX» trong một tiêu đề thật không được bị thay bằng [CẦN BỔ SUNG].
_FIELD_EXTRA_MARKERS = (
    "[TODO", "___", "SUY RA TỪ TOPIC", "XXX",
    "[CHỜ", "[TỪ §", "[TỶ LỆ/TRUNG BÌNH]", "[DD/MM/YYYY]",
)


def _chuoi_that(value: str, them: Sequence[str] = ()) -> bool:
    """Một CHUỖI có nội dung thật không: marker cũ G1 (nguyên văn) VÀ hợp đồng chung (mọi họ) [+ `them`]."""
    text = PC.chu_sach(value).strip()
    if not text:
        return False
    upper = text.upper()
    if any(marker in upper for marker in _PLACEHOLDER_MARKERS):
        return False
    return PC.co_noi_dung_that(text, them=them)


def _present(value: Any) -> bool:
    """Có nội dung thật không — dùng để CHỌN NGUỒN (_first_present) và DỰNG CHỮ artifact (_text).

    Chuỗi: marker cũ + hợp đồng chung `placeholder_contract` (vá 03/10/2026: «[địa điểm]», «[TO BE
    COMPLETED]», «[DỰ THẢO] …», «<CẦN …>», «thuốc/can thiệp X», «……», chuỗi chỉ toàn ô tick… không còn
    được coi là đã điền). Danh sách/dict: GIỮ any() cũ — để _first_present không lặng lẽ bỏ một nguồn chỉ vì
    MỘT phần tử còn trống rồi lấy nguồn dự phòng; phần tử trống đó do _filled bắt khi chấm tiêu chí.
    """
    if value is None:
        return False
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        return _chuoi_that(value)
    if isinstance(value, Mapping):
        return any(_present(v) for v in value.values())
    if isinstance(value, (list, tuple, set)):
        return any(_present(v) for v in value)
    return True


def _con_o_trong(value: Any) -> bool:
    """True khi giá trị (hoặc phần tử con) là chuỗi CÓ CHỮ nhưng còn dấu hiệu chưa điền (kể cả marker bổ sung)."""
    if isinstance(value, str):
        return bool(value.strip()) and not _chuoi_that(value, _FIELD_EXTRA_MARKERS)
    if isinstance(value, Mapping):
        return any(_con_o_trong(v) for v in value.values())
    if isinstance(value, (list, tuple, set)):
        return any(_con_o_trong(v) for v in value)
    return False


def _filled(value: Any) -> bool:
    """Vị từ QUYẾT ĐỊNH tiêu chí G1: có nội dung thật VÀ không phần tử nào còn ô trống/nhãn nháp.

    Khác _present ở danh sách/dict («["Khoa A", "___"]» là CHƯA điền) và ở marker bổ sung.
    """
    return _present(value) and not _con_o_trong(value)


def _mo_ta(*sources: Any) -> str:
    """Nhãn bằng chứng 'có' / 'còn ô trống/nhãn nháp' / 'thiếu' cho giá trị chọn theo _first_present."""
    chosen = _first_present(*sources) if len(sources) > 1 else (sources[0] if sources else None)
    if _filled(chosen):
        return "có"
    if any(_con_o_trong(v) for v in (chosen, *sources)):
        return "còn ô trống/nhãn nháp"
    return "thiếu"


def _text(value: Any, fallback: str = "[CẦN BỔ SUNG]") -> str:
    if not _present(value):
        return fallback
    if isinstance(value, Mapping):
        for key in ("name", "text", "description", "general"):
            if _present(value.get(key)):
                return str(value[key]).strip()
        return json.dumps(value, ensure_ascii=False)
    if isinstance(value, (list, tuple, set)):
        return "; ".join(str(v).strip() for v in value if _present(v))
    return str(value).strip()


def _g1_meta(meta: Mapping[str, Any]) -> Mapping[str, Any]:
    gp = meta.get("gate_params")
    if not isinstance(gp, Mapping):
        return {}
    g1 = gp.get("G1")
    return g1 if isinstance(g1, Mapping) else {}


def _first_present(*values: Any) -> Any:
    for value in values:
        if _present(value):
            return value
    return None


def _normalise_role(value: Any) -> str:
    return str(value or "").strip().casefold()


def _valid_review_time(value: Any) -> bool:
    """ISO-8601 thật và KHÔNG ở tương lai (VÁ 04/10/2026, G1-09: bản cũ nhận cả «2099-12-31»)."""
    if not _present(value):
        return False
    return CS.iso_khong_tuong_lai(value)


# Khoá xác nhận của gate_params.G1 — KHÔNG đưa vào dấu vân tay (chúng là phần xác nhận, không phải nội dung được chốt).
_KHOA_XAC_NHAN_G1 = frozenset({
    "design_confirmed", "protocol_core_confirmed", "bias_controls_confirmed", "feasibility_confirmed",
    "evidence_review_confirmed", "reviewed_by_role", "reviewed_at", "dau_van_tay_chot",
})

# Thiết kế hợp lệ cho từng loại câu hỏi G0 (G1-06): thiết kế cuối nằm ngoài tập ⇒ REVIEW (PI giải trình/đổi).
_THIET_KE_HOP_LE_THEO_CAU_HOI: Dict[str, frozenset] = {
    "treatment": frozenset({"rct", "cohort", "case_control", "sr_ma"}),
    "harm": frozenset({"cohort", "case_control", "cross_sectional", "sr_ma"}),
    "prognosis": frozenset({"cohort", "prediction", "sr_ma"}),
    "diagnosis": frozenset({"diagnostic", "sr_ma"}),
    "descriptive": frozenset({"cross_sectional", "cohort", "qualitative", "sr_ma"}),
    "qualitative": frozenset({"qualitative"}),
    "prediction_model": frozenset({"prediction", "cohort"}),
    # M3 08/12/2026. Kinh tế y tế: đánh giá lồng trong RCT/thuần tập hoặc tổng quan các đánh giá kinh tế (CHEERS 2022,
    # PMID 35017145); mô hình quyết định thuần tuý nằm ngoài 8 mã chuỗi ⇒ PI ghim + giải trình. Thuộc tính đo lường
    # (COSMIN, PMID 20494804): cắt ngang (hiệu lực, nhất quán nội tại) hoặc thuần tập lặp đo (độ tin cậy test–retest,
    # độ đáp ứng). Sàng lọc: RCT/thuần tập/bệnh–chứng cho hiệu quả chương trình, nghiên cứu chẩn đoán cho độ chính xác
    # của test sàng lọc, tổng quan cho cả hai (Andermann 2008, PMID 18438522).
    "economic": frozenset({"rct", "cohort", "sr_ma"}),
    "measurement": frozenset({"cross_sectional", "cohort"}),
    "screening": frozenset({"rct", "cohort", "case_control", "diagnostic", "sr_ma"}),
}


def thiet_ke_hop_le_theo_cau_hoi(question_type: Optional[str]) -> frozenset:
    """Nhóm mã thiết kế hợp với loại câu hỏi (đã chuẩn hoá) — tập rỗng nếu loại câu hỏi không có trong bảng.

    MỘT nguồn cho cả G1-AUTO-02d lẫn run_g1_auto (từ khoá tên đề tài chỉ được tinh chỉnh thiết kế TRONG nhóm này khi
    PI đã chốt loại câu hỏi ở G0 — vá K1 14/11/2026)."""
    return _THIET_KE_HOP_LE_THEO_CAU_HOI.get(S.chuan_hoa_question_type(question_type) or "", frozenset())


# Dòng đề cương lõi mang «[CẦN … G2…G10 …]» là việc của CỔNG SAU — không tính là ô trống của G1 (G1-02).
_HOAN_CHO_CONG_SAU = re.compile(r"\[CẦN[^\]]*\bG(?:[2-9]|10)\b[^\]]*\]")


def dau_van_tay_g1(meta: Mapping[str, Any], design: Mapping[str, Any]) -> str:
    """Dấu vân tay NỘI DUNG mà PI chốt ở G1: mọi quyết định trong gate_params.G1 (trừ khoá xác nhận) + thiết kế
    đang dùng + pin. Sinh lại đề cương với quyết định khác ⇒ dấu đổi ⇒ xác nhận cũ hết hiệu lực (VÁ 04/10/2026,
    G1-09). Không băm văn bản A2 (có dấu thời gian sinh ⇒ đổi mỗi lần chạy)."""
    g1 = {k: v for k, v in _g1_meta(meta).items() if k not in _KHOA_XAC_NHAN_G1}
    # 15/11/2026: giá trị G1 đang KẾ THỪA từ G0 (G1 bỏ trống) là nội dung PI chốt ở G1 ⇒ vào dấu vân tay (G0 đổi sau đó
    # thì xác nhận G1 hết hiệu lực). Đề tài tự ghi đủ ở G1 ⇒ không có phần kế thừa ⇒ dấu KHÔNG đổi (không hạ cấp).
    # Sửa theo thẩm định #268: xác nhận G1 ghi TRƯỚC mốc luật giữ CÁCH TÍNH CŨ (không hạ cấp xác nhận đã ghi khi đề
    # tài để trống trường không bắt buộc); chỉ trường BẮT BUỘC (quần thể, can thiệp/so sánh, kết cục chính) vào dấu.
    ke_thua = {} if KD.xac_nhan_truoc_moc(_g1_meta(meta).get("reviewed_at")) else KD.ke_thua_dang_dung(meta)
    if ke_thua:
        return CS.dau_van_tay(g1, str(design.get("internal_code") or ""), meta.get("design_code"), ke_thua)
    return CS.dau_van_tay(g1, str(design.get("internal_code") or ""), meta.get("design_code"))


# Dòng PHẦN 0 lấy từ quyết định của PI (G1-HUMAN-01 thiết kế · G1-HUMAN-03 quần thể/tiêu chí/tuyển/bối cảnh/thời gian):
# còn trống thì agent KHÔNG điền thay được (10/10/2026 — C1a: chỉ còn «Thời gian nghiên cứu» mà bảng trách nhiệm vẫn
# giao agent G1-T1).
_NHAN_DONG_CUA_PI_G1 = ("Thiết kế đã chọn:", "Địa điểm/bối cảnh:", "Thời gian nghiên cứu:", "Quần thể đích/nguồn:",
                        "Tiêu chí chọn vào:", "Tiêu chí loại trừ:", "Chiến lược tuyển/chọn mẫu")


def dong_cua_pi_g1(dong: str) -> bool:
    """Dòng (của o_trong_pham_vi_g1) thuộc quyết định PI — G1-HUMAN-01/03 chấm riêng."""
    return dong.lstrip("- ").startswith(_NHAN_DONG_CUA_PI_G1)


def o_trong_pham_vi_g1(a2_text: str) -> List[str]:
    """Các dòng của PHẦN 0 (đề cương lõi) còn ô trống THUỘC PHẠM VI G1 — bỏ qua dòng hoãn cho cổng sau.

    VÁ 04/10/2026 (soát từng cổng, G1-02): G1 từng PASS_G1_CONFIRMED khi A2 còn hơn 80 «[CẦN» vì G1-AUTO-05 chỉ kiểm
    TIÊU ĐỀ. Nay mỗi dòng của đề cương lõi lấy từ một trường gate_params (khuôn đã có đủ khoá) hoặc ghi rõ cổng sau
    sẽ hoàn thiện; dòng thuộc G1 còn trống ⇒ G1 chưa xác nhận được."""
    text = a2_text or ""
    bat_dau = text.find("PHẦN 0 — ĐỀ CƯƠNG LÕI")
    if bat_dau < 0:
        return []
    ket_thuc = text.find("\n---", bat_dau)
    vung = text[bat_dau: ket_thuc if ket_thuc > 0 else len(text)]
    ra: List[str] = []
    for dong in vung.splitlines():
        d = dong.strip()
        if not d.startswith("-") and not d.startswith("[") and "[CẦN" not in d:
            continue
        if not PC.co_o_trong(d):
            continue
        if _HOAN_CHO_CONG_SAU.search(d) and not PC.co_o_trong(_HOAN_CHO_CONG_SAU.sub("", d)):
            continue
        ra.append(d[:140])
    return ra


def _list_complete(value: Any) -> bool:
    """True khi danh sách KHÔNG rỗng và MỌI mục là nội dung thật (không còn ô trống/nhãn nháp)."""
    return isinstance(value, (list, tuple)) and bool(value) and all(
        _filled(item) for item in value
    )


def _outcome_components(meta: Mapping[str, Any]) -> Dict[str, Any]:
    """Chuẩn hóa kết cục chính thành bốn thành phần vận hành tối thiểu.

    15/11/2026 (bác sĩ duyệt — đồng bộ xuyên cổng): thành phần G1 còn trống KẾ THỪA kết cục chính / công cụ đo / thời
    điểm đã CHỐT ở G0 (khung_de_tai.ket_cuc_chinh) — PI không phải gõ lại; «loại dữ liệu» G0 không có ⇒ chốt ở G1."""
    kc = KD.ket_cuc_chinh(meta)
    return {k: kc.get(k) for k in ("name", "measure", "timepoint", "type")}


def _estimand_complete(g1: Mapping[str, Any]) -> bool:
    estimand = g1.get("estimand")
    if not isinstance(estimand, Mapping):
        return False
    required = (
        "population",
        "treatment_condition",
        "variable",
        "intercurrent_events_strategy",
        "population_summary_measure",
    )
    return all(_filled(estimand.get(key)) for key in required)


def build_protocol_core(
    *,
    study: str,
    topic: str,
    design: Mapping[str, Any],
    meta: Mapping[str, Any],
    generated_at: str,
) -> str:
    """Sinh khung đề cương lõi chung; chỗ thiếu luôn mang nhãn, không suy diễn.

    VÁ 04/10/2026 (soát từng cổng, G1-02): mọi dòng THUỘC PHẠM VI G1 nay lấy từ một trường gate_params (khuôn
    gate_contract đã có khoá) — bản cũ in cứng «[CẦN BỔ SUNG]» ở nhiều dòng mà study_meta không có chỗ nào để điền ⇒
    PI không thể hoàn thiện đề cương qua kênh chuẩn. Dòng thuộc cổng sau ghi rõ «Ở Gx» (o_trong_pham_vi_g1 bỏ qua).
    Giả thuyết lấy từ G0 (G0 là nơi chốt — G0-06)."""
    g1 = _g1_meta(meta)
    gp_all = meta.get("gate_params") if isinstance(meta.get("gate_params"), Mapping) else {}
    g0 = gp_all.get("G0") if isinstance(gp_all.get("G0"), Mapping) else {}
    test_type = str(g0.get("test_type") or "").strip().lower()
    # 25/10/2026 (hội đồng G1 C1a, DP-G1-2 — PI chọn phương án (i)): đề tài mô tả có MỤC TIÊU PHỤ phân tích với giả
    # thuyết định trước (vd MT2: H0 OR = 1, hai phía) — khoá gate_params.G0.hypothesis_secondary (không có trong khuôn
    # mặc định: thêm vào sẽ đổi dấu vân tay G0). Vắng ⇒ câu cũ.
    gia_thuyet_phu = g0.get("hypothesis_secondary")
    if test_type in {"descriptive", "mô tả"} and _filled(gia_thuyet_phu):
        gia_thuyet = ("Kết cục chính mô tả — ước lượng theo độ chính xác, không kiểm định giả thuyết (test_type="
                      f"descriptive, chốt ở G0); mục tiêu phụ có giả thuyết định trước: {_text(gia_thuyet_phu)}")
    elif test_type in {"descriptive", "mô tả"}:
        gia_thuyet = "Nghiên cứu mô tả — không kiểm định giả thuyết (test_type=descriptive, chốt ở G0)"
    elif _filled(g0.get("hypothesis_h1")):
        gia_thuyet = (f"{_text(g0.get('hypothesis_h1'))} (chiều kỳ vọng: {_text(g0.get('expected_direction'))}; "
                      f"loại kiểm định: {_text(g0.get('test_type'))})")
    else:
        gia_thuyet = "[CẦN CHỐT Ở G0 — hypothesis_h1/expected_direction/test_type]"
    outcome = _outcome_components(meta)
    # 15/11/2026: trường G1 trống ⇒ kế thừa G0 đã chốt, có nhãn nguồn (khung_de_tai) — PI chỉ sửa khi cần.
    _kd = {k: KD.gia_tri(meta, k) for k in ("research_question", "population", "intervention_or_exposure",
                                            "comparator", "secondary_outcomes")}
    rq_txt = _text(_kd["research_question"][0]) + KD.nhan_nguon(_kd["research_question"][1])
    pop_txt = _text(_kd["population"][0]) + KD.nhan_nguon(_kd["population"][1])
    ie_txt = _text(_kd["intervention_or_exposure"][0]) + KD.nhan_nguon(_kd["intervention_or_exposure"][1])
    comp_txt = _text(_kd["comparator"][0]) + KD.nhan_nguon(_kd["comparator"][1])
    kc_nguon = KD.ket_cuc_chinh(meta)["nguon"]
    kc_nhan = {k: KD.nhan_nguon(kc_nguon.get(k)) for k in ("name", "measure", "timepoint")}
    reporting = str(design.get("reporting_standard") or "[CẦN BỔ SUNG]")
    protocol = str(design.get("protocol_standard") or "[CẦN BỔ SUNG]")
    estimand = g1.get("estimand")
    estimand = estimand if isinstance(estimand, Mapping) else {}
    internal = str(design.get("internal_code") or "")
    design_specific_core = ""
    if internal == "qualitative":
        design_specific_core = f"""
- Hiện tượng trung tâm: {_text(g1.get("central_phenomenon"))}
- Cách tiếp cận định tính: {_text(g1.get("qualitative_approach"))}
- Phương pháp thu thập dữ liệu: {_text(g1.get("data_collection_method"))}
- Tiêu chí bão hòa/dừng thu thập: {_text(g1.get("saturation_criterion"))}
"""
    elif internal == "sr_ma":
        design_specific_core = f"""
- Nguồn thông tin: {_text(g1.get("information_sources"))}
- Chiến lược tìm kiếm: {_text(g1.get("search_strategy"))}
- Ngày tìm cuối cùng dự kiến: {_text(g1.get("search_last_date"))}
- Quy trình chọn nghiên cứu: {_text(g1.get("study_selection_process"))}
"""
    elif internal == "rct":
        design_specific_core = f"""
- Tạo chuỗi ngẫu nhiên (randomisation): {_text(g1.get("randomisation"))}
- Che giấu phân bổ (allocation concealment): {_text(g1.get("allocation_concealment"))}
- Làm mù (blinding/masking): {_text(g1.get("blinding"))}
"""
    elif internal == "diagnostic":
        design_specific_core = f"""
- Tình trạng đích (target condition): {_text(g1.get("target_condition"))}
- Tiêu chuẩn tham chiếu (reference standard): {_text(g1.get("reference_standard"))}
"""
    elif internal == "case_control":
        _kieu, _can_cu = KD.kieu_ghep_benh_chung(g1)
        _dong_kieu = (f"{KD.KIEU_GHEP[_kieu][0]} — phân tích chính: {KD.KIEU_GHEP[_kieu][1]} ({_can_cu})" if _kieu
                      else f"[CẦN CHỐT — {_can_cu}; khai gate_params.G1.matching_type: individual | frequency | none]")
        design_specific_core = f"""
- Định nghĩa ca bệnh: {_text(g1.get("case_definition"))}
- Nguồn và cách chọn nhóm chứng: {_text(g1.get("control_source"))}
- Kiểu ghép nhóm chứng: {_dong_kieu}
"""
    elif internal == "prediction":
        design_specific_core = f"""
- Yếu tố dự báo ứng viên: {_text(g1.get("candidate_predictors"))}
- Khung thời gian dự báo (prediction horizon): {_text(g1.get("prediction_horizon"))}
"""
        if str(g1.get("predictor_selection") or "").strip():
            design_specific_core += f"- Cách chọn yếu tố vào mô hình: {_text(g1.get('predictor_selection'))}\n"

    def joined(value: Any) -> str:
        return _text(value)

    khoang_trong = _text(_first_present(g1.get("knowledge_gap"), g0.get("novelty_justification")))
    lieu_tuan_thu = _text(g1.get("intervention_dose_adherence"))

    # Dòng estimand chỉ thuộc phạm vi G1 khi là RCT (G1-HUMAN-05); thiết kế khác ghi N/A thay vì 5 ô «[CẦN]».
    if internal == "rct":
        estimand_dong = (
            f"- Estimand RCT hiện hành: dân số={_text(estimand.get('population'))};\n"
            f"  điều kiện điều trị={_text(estimand.get('treatment_condition'))};\n"
            f"  biến kết cục={_text(estimand.get('variable'))};\n"
            f"  biến cố xen ngang/chiến lược={_text(estimand.get('intercurrent_events_strategy'))};\n"
            f"  thước đo tổng hợp quần thể={_text(estimand.get('population_summary_measure'))}."
        )
    else:
        estimand_dong = "- Estimand (ICH E9(R1)) bắt buộc: N/A — không phải RCT."
        # 30/12/2026: đề tài quan sát đã khai cách xử lý biến cố xen ngang (vd tử vong trước kết cục) mà đề cương
        # chỉ in «N/A» ⇒ lời khai mất ngay ở G1
        xen = str(estimand.get("intercurrent_events_strategy") or "").strip()
        if xen and not re.match(r"(?:không áp dụng|n/?a)\b", xen, re.I):
            estimand_dong += f"\n- Biến cố xen ngang và cách xử lý đã khai: {_text(xen)}"

    return f"""
## PHẦN 0 — ĐỀ CƯƠNG LÕI

> [DỰ THẢO] Đây là cấu trúc đề cương để nhóm nghiên cứu hoàn thiện và xác nhận.
> Sự có mặt của một mục không chứng minh nội dung khoa học của mục đó đã đúng.

### 0.1 Quản trị tài liệu
- Mã đề tài: `{study}`
- Tên đề tài: {_text(topic)}
- Phiên bản protocol: {_text(g1.get("protocol_version"))}
- Ngày tạo/cập nhật: {generated_at}
- Chủ nhiệm, nhà phương pháp, thống kê viên, quản lý dữ liệu: {_text(g1.get("team_roles"))}
- Tài trợ, bảo hiểm, xung đột lợi ích và vai trò nhà tài trợ: [CẦN HOÀN THIỆN Ở G2/G9]
- Chuẩn đề cương: {protocol}
- Chuẩn báo cáo kết quả dự kiến: {reporting}

### 0.2 Cơ sở khoa học và khoảng trống
- Vấn đề nghiên cứu và gánh nặng liên quan: {_text(g1.get("background_problem"))}
- Bằng chứng hiện có và giới hạn: {_text(g1.get("evidence_summary"))}
- Khoảng trống, tính mới và lý do cần nghiên cứu: {khoang_trong}
- Cân bằng lợi ích, nguy cơ và tính hợp lý khoa học: {_text(g1.get("benefit_risk_rationale"))}{GTS.dong_g1(meta)}

### 0.3 Mục tiêu, câu hỏi và giả thuyết
- Mục tiêu: {joined(_objectives(meta))}
- Câu hỏi nghiên cứu/PICO-PECO-PIRD: {rq_txt}
- Giả thuyết chính và hướng hiệu ứng: {gia_thuyet}
- Kết cục chính neo mục tiêu: {_text(outcome["name"])}

### 0.4 Thiết kế, địa điểm và thời gian
- Thiết kế đã chọn: {_text(design.get("primary"))}
- Lý do chọn so với phương án thay thế: {_text(design.get("rationale"))}
- Địa điểm/bối cảnh: {_text(_first_present(meta.get("setting"), g1.get("setting")))}
- Thời gian nghiên cứu: {_text(_first_present(meta.get("study_period"), g1.get("study_period")))}
- Sơ đồ nghiên cứu và lịch tuyển-can thiệp-đánh giá: {_text(g1.get("study_schema_timeline"))}

### 0.5 Quần thể, tiêu chí chọn và tuyển mẫu
- Quần thể đích/nguồn: {pop_txt}
- Tiêu chí chọn vào: {joined(g1.get("inclusion_criteria"))}
- Tiêu chí loại trừ: {joined(g1.get("exclusion_criteria"))}
- Chiến lược tuyển/chọn mẫu và tránh thiên lệch chọn mẫu: {_text(g1.get("recruitment_strategy"))}
- Đồng thuận tham gia và xử lý rút lui: [CẦN HOÀN THIỆN Ở G2]

### 0.6 Can thiệp/phơi nhiễm và đối chứng
- Can thiệp, phơi nhiễm hoặc index test: {ie_txt}
- Đối chứng/comparator hoặc lý do không áp dụng: {comp_txt}
- Liều/cường độ, thời lượng, đồng can thiệp, tuân thủ hoặc cách đo phơi nhiễm: {lieu_tuan_thu}
- Tiêu chí dừng/chuyển/điều trị cứu hộ nếu áp dụng: {_text(g1.get("stopping_rescue_rules"))}
{design_specific_core}

### 0.7 Kết cục và lịch đánh giá
- Kết cục chính: {_text(outcome["name"])}{kc_nhan["name"]}
- Định nghĩa/công cụ/đơn vị đo: {_text(outcome["measure"])}{kc_nhan["measure"]}
- Thời điểm đánh giá chính: {_text(outcome["timepoint"])}{kc_nhan["timepoint"]}
- Loại dữ liệu/thước đo: {_text(outcome["type"])}
- Kết cục phụ: {joined(_kd["secondary_outcomes"][0])}{KD.nhan_nguon(_kd["secondary_outcomes"][1])}
- Lịch theo dõi/đánh giá: {_text(g1.get("follow_up_schedule"))}

### 0.8 Cỡ mẫu
- Cỡ mẫu và power chính thức: [CẦN TÍNH Ở G3]
- Effect size/MCID, alpha, power, tỷ lệ biến cố, mất theo dõi và design effect:
  [CẦN NGUỒN PMID/DOI HOẶC PILOT — Ở G3]
- Phân bổ theo nhóm/tầng/trung tâm nếu có: [CẦN TÍNH Ở G3]

### 0.9 Quản lý dữ liệu, bảo mật và chất lượng
- CRF/data dictionary, nguồn dữ liệu và quy tắc kiểm tra: [CẦN HOÀN THIỆN G3/G5]
- Mã giả danh, phân quyền, audit trail, lưu trữ và hủy dữ liệu: [CẦN HOÀN THIỆN G2/G5]
- Critical-to-quality factors và quality tolerance limits: {_text(g1.get("critical_to_quality"))}
- Kế hoạch dữ liệu thiếu, sai lệch protocol và CAPA: [CẦN HOÀN THIỆN G4/G5]

### 0.10 Đạo đức, an toàn và đăng ký
- Phê duyệt IRB/IEC, ICF/waiver, bảo mật và bồi thường: [CẦN HỒ SƠ THẬT Ở G2]
- Đăng ký nghiên cứu/protocol trước mốc bắt buộc: [CẦN HỒ SƠ THẬT Ở G2]
- AE/SAE, giám sát an toàn, DMC/DSMB và quy tắc dừng nếu áp dụng: [CẦN HOÀN THIỆN Ở G2/G4]
- Nhóm dễ tổn thương và biện pháp bảo vệ: [CẦN ĐÁNH GIÁ Ở G2]

### 0.11 Giám sát, sửa đổi và phổ biến
- Monitoring/audit và phân công trách nhiệm: {_text(g1.get("monitoring_plan"))}
- Quy trình protocol amendment, cập nhật registry/IRB và thông báo bên liên quan: [CẦN HOÀN THIỆN Ở G2]
- Kế hoạch công bố kể cả kết quả âm, chia sẻ dữ liệu/mã và truyền đạt cho người tham gia:
  [CẦN HOÀN THIỆN Ở G9]
- Tác giả, contributorship, COI, tài trợ và khai báo AI: [CẦN XÁC NHẬN Ở G9]

### 0.12 Tài liệu tham khảo và phụ lục
- Evidence Ledger: `G1_A2b_EVIDENCE_LEDGER_{study}.md`
- Project Charter: `G1_A1b_PROJECT_CHARTER_{study}.md`
- Kế hoạch triển khai/RACI/kinh phí: `G1_A13_IMPLEMENTATION_PLAN_{study}.md`
- Risk Register/CAPA: `G1_A13b_RISK_REGISTER_{study}.md`
{estimand_dong}

> Cần bác sĩ kiểm chứng.

---
"""


def collect_evidence_identifiers(
    out_dir: Path,
    g0_checkpoint: Mapping[str, Any],
    effects: Iterable[Mapping[str, Any]],
) -> Dict[str, List[str]]:
    """Thu PMID/DOI đã xuất hiện thật; không tự tạo định danh mới."""
    pmids: List[str] = []
    dois: List[str] = []

    def add_unique(bucket: List[str], value: Any) -> None:
        text = str(value or "").strip()
        if text and text not in bucket:
            bucket.append(text)

    for effect in effects:
        add_unique(pmids, effect.get("pmid"))
        add_unique(dois, effect.get("doi"))

    pubmed = g0_checkpoint.get("pubmed_results")
    if isinstance(pubmed, Mapping):
        for key in ("pmids", "all_pmids", "pmids_used_as_seed"):
            values = pubmed.get(key)
            if isinstance(values, list):
                for value in values:
                    add_unique(pmids, value)

    # 14/10/2026: danh mục đọc bổ sung G0-T3 (có cấu trúc «pmid:…»/«doi:…»). A1 ghi PMID của bảng nguồn bổ sung ở ô trần
    # không tiền tố «PMID» ⇒ regex đọc A1 bên dưới bỏ sót (C1a: 40623792 · 32946537 · 40432693) — đọc thẳng checkpoint.
    for ma in g0_checkpoint.get("danh_muc_doc_bo_sung") or []:
        loai, _, gia_tri = str(ma).partition(":")
        if loai == "pmid":
            add_unique(pmids, gia_tri)
        elif loai == "doi":
            add_unique(dois, gia_tri)

    candidates: List[Path] = []
    artifacts = g0_checkpoint.get("artifacts")
    if isinstance(artifacts, Mapping):
        raw = artifacts.get("A1_markdown")
        if raw:
            p = Path(str(raw))
            candidates.append(p if p.is_absolute() else Path.cwd() / p)
    # 14/10/2026: glob này khớp cả bản sao lưu `G0_A1_PICO_FINER_<mã>.bak-<thời điểm>.md` mà `--dung-lai-a1` để lại ⇒
    # PMID của tập G0 CŨ (đã rời nền sau khi chạy lại tìm) lọt lại vào sổ A2b. Bỏ bản sao lưu.
    candidates.extend(p for p in sorted(Path(out_dir).glob("G0_A1_PICO_FINER_*.md")) if ".bak-" not in p.name)

    for path in candidates:
        if not path.exists():
            continue
        try:
            content = path.read_text(encoding="utf-8")
        except OSError:
            continue
        for value in re.findall(r"(?i)\bPMID\s*:?\s*(\d{5,9})\b", content):
            add_unique(pmids, value)
        for value in re.findall(r"(?i)\b10\.\d{4,9}/[-._;()/:A-Z0-9]+", content):
            # 16/12/2026 (BTM): «… doi:10.59354/ydth175.2023.227): …» trong tóm lược G0 sinh dòng sổ A2b
            # «DOI:…):» thừa — bỏ cả dấu «:» cuối (DOI không kết thúc bằng «:»).
            add_unique(dois, value.rstrip(".,;:)"))

    return {"pmids": pmids, "dois": dois}


def _objectives(meta: Mapping[str, Any]) -> Any:
    g1 = _g1_meta(meta)
    return _first_present(meta.get("objectives"), g1.get("objectives"))


def _primary_outcome(meta: Mapping[str, Any]) -> Any:
    g1 = _g1_meta(meta)
    return _first_present(meta.get("primary_outcome"), g1.get("primary_outcome"))


def _metadata_tu_g0(out_dir: Path) -> Dict[str, str]:
    """Bảng PMID → «Tiêu đề — Tạp chí (Năm)» lấy từ CHÍNH kết quả tìm PubMed của G0.

    ★ ĐO 02/09/2026 trên đề tài thật C1a: sổ chứng cứ A2b để 12 dòng
    «[CẦN TRÍCH XUẤT METADATA]» — tức việc TAY của chủ nhiệm — trong khi đủ tiêu
    đề/tạp chí/năm của ĐÚNG 12 PMID đó đã nằm sẵn trong `G0_pubmed_raw.json` CÙNG
    THƯ MỤC, do chính G0 tra về trong cùng dây chuyền (đo được 12/12 phủ). Cùng
    lượt sinh, những PMID có effect size thì title ĐƯỢC điền, số còn lại thì
    không — tức năng lực đã có, chỉ thiếu một đoạn dây. Đây là kiểu «tự động hoá
    dở dang» đắt nhất: nó đẩy sang người thật một việc máy vừa làm xong ở dòng trên.

    Ranh giới cố ý: KHÔNG gọi mạng (đọc file đã có), KHÔNG suy đoán — PMID không
    có bản ghi thì GIỮ NGUYÊN nhãn [CẦN. Chỉ cột METADATA; trích xuất dữ liệu,
    thẩm định RoB và xác nhận nội dung vẫn là việc người thật.
    """
    raw_path = Path(out_dir) / "G0_pubmed_raw.json"
    try:
        raw = json.loads(raw_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    if not isinstance(raw, dict):
        return {}
    bang: Dict[str, str] = {}
    for nhom in raw.values():
        if not isinstance(nhom, list):
            continue
        for r in nhom:
            if not isinstance(r, dict):
                continue
            pmid = str(r.get("pmid") or "").strip()
            tieu_de = _o_bang(r.get("title"))
            if not pmid or not tieu_de:
                continue
            tap_chi = _o_bang(r.get("journal"))
            nam = _o_bang(r.get("year"))
            duoi = f"{tap_chi} ({nam})" if tap_chi and nam else (tap_chi or (f"({nam})" if nam else ""))
            bang[pmid] = f"{tieu_de} — {duoi}" if duoi else tieu_de
    return bang


def _o_bang(gia_tri: Any) -> str:
    """Chuỗi an toàn cho MỘT ô bảng markdown — dấu `|` trong tiêu đề sẽ phá cột."""
    return " ".join(str(gia_tri or "").split()).replace("|", "/")


def _o_so(v: Any) -> str:
    """Ô sổ bằng chứng (Markdown một dòng, không «|»); trống ⇒ nhãn [CẦN TRÍCH XUẤT]."""
    return re.sub(r"\s+", " ", str(v if v is not None else "")).replace("|", "/").strip() or "[CẦN TRÍCH XUẤT]"


def _sang_loc_g0(out_dir: Path, study: str) -> Dict[str, Mapping[str, Any]]:
    """«pmid:<n>»/«doi:<x>» → bản ghi sàng lọc G0-T3 (`sang_loc` · `nguon_bo_sung` · `sang_loc_khong_loc`). Tệp vắng
    hoặc hỏng ⇒ {} (sổ giữ nhãn [CẦN] như cũ — không đoán)."""
    du_lieu, _loi = GT.doc(Path(out_dir), GT.TEP_TONG_HOP, study)
    if not isinstance(du_lieu, dict):
        return {}
    ra: Dict[str, Mapping[str, Any]] = {}
    for khoa in ("sang_loc", "nguon_bo_sung", "sang_loc_khong_loc"):
        for bai in du_lieu.get(khoa) or []:
            if not isinstance(bai, dict):
                continue
            ban = dict(bai)
            ban["_nhom"] = khoa
            if khoa == "sang_loc_khong_loc":
                ban["lien_quan"] = "khong"
            if bai.get("pmid"):
                ra[f"pmid:{str(bai['pmid']).strip()}"] = ban
            if bai.get("doi"):
                ra[f"doi:{str(bai['doi']).strip().lower()}"] = ban
    return ra


# 25/10/2026 (hội đồng G1 C1a, G1-T2 RQ2): cột RoB của sổ A2b ghi MỘT nhãn chung cho mọi thiết kế. Máy GỢI Ý công cụ
# theo thiết kế ghi ở sàng lọc G0 (chuỗi tự do) — chỉ gợi ý, việc chấm vẫn của người đọc toàn văn. Thứ tự khớp có chủ ý:
# tổng quan trước «ngẫu nhiên», ngẫu nhiên trước «can thiệp», hỗn hợp trước «định tính»/«cắt ngang».
_CONG_CU_ROB_THEO_THIET_KE: Tuple[Tuple[Tuple[str, ...], str], ...] = (
    (("xã luận", "bình luận", "editorial", "commentary", "thư gửi"), ""),
    (("tổng quan hệ thống", "phân tích gộp", "systematic review", "meta-analys", "sr+ma", "sr/ma"), "AMSTAR 2 / ROBIS"),
    (("chẩn đoán", "độ chính xác", "diagnostic accuracy"), "QUADAS-3"),
    (("ngẫu nhiên", "randomi", "rct"), "RoB 2"),
    (("hỗn hợp", "mixed method"), "MMAT"),
    (("can thiệp", "triển khai", "trước–sau", "trước-sau", "non-random"), "ROBINS-I"),
    (("định tính", "phỏng vấn sâu", "thảo luận nhóm", "qualitative"), "JBI định tính / CASP"),
    (("bệnh–chứng", "bệnh-chứng", "case-control", "case control"), "ROBINS-E / Newcastle–Ottawa"),
    (("thuần tập", "tiến cứu", "theo dõi", "cohort"), "ROBINS-E / Newcastle–Ottawa"),
    (("cắt ngang", "khảo sát", "cross-sectional", "survey"), "JBI cắt ngang có phân tích / AXIS"),
)


def _o_rob(thiet_ke: Any) -> str:
    """Ô RoB của sổ A2b: gợi ý công cụ theo thiết kế (không chấm thay người)."""
    t = str(thiet_ke or "").lower()
    for tu_khoa, cong_cu in _CONG_CU_ROB_THEO_THIET_KE:
        if any(k in t for k in tu_khoa):
            if not cong_cu:
                return "Không áp dụng — xã luận/bình luận, không dùng làm căn cứ số liệu"
            return f"[CẦN THẨM ĐỊNH RoB — gợi ý công cụ: {cong_cu}; đọc toàn văn]"
    return "[CẦN THẨM ĐỊNH RoB — chọn công cụ theo thiết kế; đọc toàn văn]"


# 26/10/2026 (hội đồng G1 C1a, G1-T2 RQ3a/RQ8): mọi dòng sổ từng gắn «(theo tóm tắt) … chưa đọc toàn văn» kể cả khi sàng
# lọc G0 ghi rõ «(toàn văn, CC BY 4.0)» / «đọc toàn văn 2026-10-17», và kể cả xã luận PubMed không có tóm tắt ⇒ người ký
# không biết số liệu lấy từ đâu. Đọc đúng NHÃN người soạn sàng lọc đã ghi; không có nhãn thì giữ mặc định thận trọng.
_RE_DA_DOC_TOAN_VAN = re.compile(r"(?<!chưa )đọc toàn văn\s+(\d{4}-\d{2}-\d{2})|\(toàn văn\b", re.IGNORECASE)


def _nguon_doc_g0(bai: Mapping[str, Any]) -> Tuple[str, str, str]:
    """(hậu tố ô Hiệu ứng, phạm vi đã sàng, trạng thái đọc) của một dòng sổ A2b lấy từ sàng lọc G0."""
    tom_tat, thiet_ke = str(bai.get("tom_tat") or ""), str(bai.get("thiet_ke_that") or "")
    m = _RE_DA_DOC_TOAN_VAN.search(tom_tat)
    if m:
        ngay = f" {m.group(1)}" if m.group(1) else ""
        return "(theo toàn văn)", "tiêu đề + tóm tắt", f"ĐÃ đọc toàn văn{ngay} (ghi ở sàng lọc G0)"
    if "không có tóm tắt" in (thiet_ke + " " + tom_tat).lower():
        return "(theo nội dung bài — không có tóm tắt)", "tiêu đề + nội dung bài", "chưa đọc toàn văn"
    return "(theo tóm tắt)", "tiêu đề + tóm tắt", "chưa đọc toàn văn"


def _ngay_tim_g0(out_dir: Path) -> Optional[str]:
    """Ngày tìm PubMed THẬT của G0 (`G0_pubmed_raw.json` → search_provenance.ngay_tra) — mục «ngày tìm cuối» của
    PRISMA-S; None nếu không đọc được (26/10/2026, G1-T2 RQ4b: sổ từng ghi ngày SINH tệp làm ngày rà)."""
    try:
        raw = json.loads((Path(out_dir) / "G0_pubmed_raw.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    ngay = ((raw.get("search_provenance") or {}) if isinstance(raw, dict) else {}).get("ngay_tra")
    return str(ngay)[:10] if _present(ngay) else None


def _bien_nhan_rut_bai(out_dir: Path) -> Tuple[Dict[str, str], str]:
    """({PMID: trạng thái}, ngày kiểm) từ `A12_RETRACTION_RECEIPT.json` (tools/check_citation_retraction.py --study) —
    ({}, "") nếu vắng/hỏng. Chỉ để HIỂN THỊ từng dòng sổ A2b (26/10/2026, G1-T2 RQ5); cổng A12 tự kiểm chữ ký biên
    nhận."""
    try:
        bn = json.loads((Path(out_dir) / "A12_RETRACTION_RECEIPT.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}, ""
    kq = bn.get("results") if isinstance(bn, dict) else None
    if not isinstance(kq, dict):
        return {}, ""
    return ({str(k).strip(): str((v or {}).get("status") or "") for k, v in kq.items() if isinstance(v, dict)},
            str(bn.get("checked_at_utc") or "")[:10])


def _o_rut_bai(ma_hien: str, bien_nhan: Mapping[str, str], ngay: str) -> str:
    """Cụm «rút bài» cho MỘT dòng sổ: có biên nhận máy theo đúng PMID thì ghi kết quả + ngày; không có thì nói thẳng."""
    pmid = ma_hien[5:] if ma_hien.startswith("PMID:") else ""
    tt = bien_nhan.get(pmid) if pmid else None
    if tt == "ok":
        return f"rút bài: không phát hiện (biên nhận A12, {ngay})"
    if tt:
        return f"⚠ rút bài/EoC: «{tt}» (biên nhận A12, {ngay}) — CẦN BÁC SĨ XEM"
    return "rút bài: không có biên nhận máy theo định danh này (xem dòng «Kiểm rút bài»)"


# Nguồn của một dòng sổ (khoá `cach_tim` của sàng lọc G0) ⇒ tên nguồn để khai «≥ 2 nguồn» ở mục chiến lược tìm.
_NGUON_CACH_TIM: Tuple[Tuple[str, str], ...] = (
    ("crossref", "Crossref"), ("europe pmc", "Europe PMC"), ("clinicaltrials", "ClinicalTrials.gov"),
    ("ictrp", "WHO ICTRP"), ("scholar", "Google Scholar"), ("scopus", "Scopus"), ("pubmed", "PubMed — lượt bổ sung"),
    ("prisma_s", "lượt tìm bổ sung (PRISMA-S)"),
)


def _nguon_cua_dong(bai: Mapping[str, Any], khoa_nhom: str) -> str:
    if khoa_nhom == "sang_loc":
        return "PubMed — truy vấn G0"
    cach = str(bai.get("cach_tim") or "").lower()
    return next((ten for k, ten in _NGUON_CACH_TIM if k in cach), "khác")


def _rut_bai_g0(out_dir: Path, study: str) -> Optional[str]:
    """Tóm tắt lần kiểm rút bài của G0 (khoá `rut_bai` của tệp tổng hợp G0-T3) — None nếu không có."""
    du_lieu, _loi = GT.doc(Path(out_dir), GT.TEP_TONG_HOP, study)
    rb = du_lieu.get("rut_bai") if isinstance(du_lieu, dict) else None
    if not isinstance(rb, dict) or not _present(rb.get("ket_qua")):
        return None
    return _o_bang(f"{rb.get('ngay') or '[ngày?]'} — {rb.get('ket_qua')}")


def _gap_theo_quyet_dinh_g0(dong: str, meta: Mapping[str, Any]) -> str:
    """Dòng khoảng trống «… cần đối chiếu để tránh trùng lặp» viết TRƯỚC khi PI đánh giá chồng lấn đăng ký ở G0 ⇒ nối
    kết luận đã chốt (gate_params.G0.registry_overlap_assessment), không để như việc còn treo (G1-T2 RQ4,
    25/10/2026)."""
    gp = meta.get("gate_params") if isinstance(meta.get("gate_params"), Mapping) else {}
    g0 = gp.get("G0") if isinstance(gp.get("G0"), Mapping) else {}
    danh_gia = g0.get("registry_overlap_assessment")
    if "trùng lặp" in dong and "PI ĐÃ ĐÁNH GIÁ" not in dong and _present(danh_gia):
        return f"{dong} — PI ĐÃ ĐÁNH GIÁ ở G0 (gate_params.G0.registry_overlap_assessment): {_o_bang(danh_gia)}"
    return dong


def _o_kinh_phi(v: Any) -> str:
    """Ô bảng kinh phí A13 (26/10/2026, lượt sửa C1a): giữ NHÃN AI ĐIỀN («[CẦN CHỦ NHIỆM ẤN ĐỊNH]») và «–» (không áp
    dụng, như bảng dự trù của đề cương) thay vì gộp mọi ô về «[CẦN]»; ô thật sự trống vẫn là «[CẦN]»."""
    t = " ".join(str(v if v is not None else "").split())
    if _present(v):
        return _text(v)
    if t.startswith("[CẦN") or t in ("–", "-"):
        return t
    return "[CẦN]"


def _pham_vi_khoang_trong(dong: str, sr_trong_so: Sequence[str]) -> str:
    """Câu «Không có SR/MA … 5 năm» của G0 chỉ đúng với các nhánh tìm PubMed của truy vấn G0, nhưng đứng cạnh một bảng
    có SR/MA từ lượt tìm bổ sung ⇒ ghi rõ phạm vi (26/10/2026, G1-T2 RQ3b/RQ4)."""
    # «(xem §3.6)» của G0 trỏ G0_A1, nhưng trong hồ sơ nộp Hội đồng §3.6 là «Khung lý thuyết» (G1-T2 RQ4a).
    dong = dong.replace("(xem §3.6)", "(xem §3.6 của G0_A1)")
    if not dong.startswith("Không có SR/MA") or "phạm vi:" in dong:
        return dong
    them = (f"; sổ này có SR/MA từ lượt tìm bổ sung, NGOÀI phạm vi đó: {', '.join(sr_trong_so)}" if sr_trong_so
            else "")
    return f"{dong} — phạm vi: chỉ các nhánh tìm PubMed của truy vấn G0 ở mục «Chiến lược tìm kiếm»{them}"


def build_supporting_artifacts(
    *,
    study: str,
    topic: str,
    out_dir: Path,
    design: Mapping[str, Any],
    g0_checkpoint: Mapping[str, Any],
    effects: Sequence[Mapping[str, Any]],
    meta: Mapping[str, Any],
    generated_at: str,
) -> Dict[str, Path]:
    """Sinh bốn artifact G1 còn thiếu ngoài A2; mọi giả định đều mang nhãn."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    g1 = _g1_meta(meta)
    objectives = _text(_objectives(meta))
    primary_outcome = _text(_primary_outcome(meta))
    population = _text(KD.gia_tri(meta, "population")[0])
    setting = _text(_first_present(meta.get("setting"), g1.get("setting")))
    study_period = _text(_first_present(meta.get("study_period"), g1.get("study_period")))
    identifiers = collect_evidence_identifiers(out_dir, g0_checkpoint, effects)
    query = _text(
        _first_present(
            g0_checkpoint.get("base_query"),
            meta.get("query_en"),
            topic,
        )
    )

    charter = f"""# PROJECT CHARTER (A1b) — {study}
> [DỰ THẢO] Sinh tự động {generated_at}; không thay xác nhận của PI/methodologist.

## Phạm vi
- Tên/chủ đề: {_text(topic)}
- Thiết kế dự kiến: {_text(design.get("primary"))}
- Quần thể: {population}
- Bối cảnh: {setting}
- Thời gian nghiên cứu: {study_period}
- Ngoài phạm vi: {_text(_first_present(meta.get("out_of_scope"), g1.get("out_of_scope")))}

## Mục tiêu SMART
- Mục tiêu: {objectives}
- Kết cục chính neo mục tiêu: {primary_outcome}

## Governance
| Quyết định | Vai trò chịu trách nhiệm | Bằng chứng |
|---|---|---|
| Chốt thiết kế G1 | PI/Methodologist | `study_meta.json: gate_params.G1` |
| Phê duyệt đạo đức G2 | IRB/IEC | Approval ledger có chữ ký |
| Khóa SAP G4 | Biostatistician/PI | SAP lock có chữ ký |
| Khóa dữ liệu | Data Manager/PI | Data Lock Memo |
| Bình duyệt G8 | Independent reviewer | Approval ledger đúng vai trò |

## Milestone
| Mốc | Sản phẩm | Điều kiện đóng |
|---|---|---|
| G0 | PICO/FINER + evidence seed | Câu hỏi và khoảng trống được xác nhận |
| G1 | A1b/A2/A2b/A13/A13b | Thiết kế + reporting map được PI/methodologist xác nhận |
| G2 | Ethics/registration package | IRB/IEC thật |
| G3–G4 | Cỡ mẫu + SAP | Tham số có nguồn + SAP lock |
| G5–G6 | Dữ liệu + phân tích | Data lock + phân tích theo SAP |
| G7–G10 | Báo cáo + kiểm duyệt + lắp ráp | A12/G8/G9 sạch và đúng vai trò |

> Cần bác sĩ kiểm chứng.
"""

    # 15/11/2026 (giai đoạn «Tổng quan tài liệu»): bài chủ nhiệm đã LOẠI khỏi danh mục trích dẫn (không lấy được toàn
    # văn, lệch đề tài — `DANH_MUC_TRICH_DAN_<mã>.json` → `loai_bo`) không còn là chứng cứ của đề tài. Sổ BTM dựng
    # 28/10 vẫn liệt kê 19 bài loại ngày 25/10 như chứng cứ — tách ra mục riêng, giữ truy nguyên, không xoá.
    import danh_muc_trich_dan as DMT  # noqa: PLC0415
    loai = DMT.loai_bo(out_dir, study)
    da_loai: List[str] = []

    def _bi_loai(ma_hien: str, khoa: str) -> bool:
        x = loai.get(khoa)
        if not x:
            return False
        da_loai.append(f"{ma_hien} — {_text(x.get('ly_do') or x.get('nhom_ly_do'))} (loại ngày {x.get('ngay') or '?'})")
        return True

    evidence_rows: List[str] = []
    for effect in effects:
        pmid = str(effect.get("pmid") or "").strip()
        if not pmid or _bi_loai(f"PMID:{pmid}", f"pmid:{pmid}"):
            continue
        evidence_rows.append(
            "| PMID:{pmid} | {title} | [CẦN TRÍCH XUẤT] | {effect} | "
            "[CẦN THẨM ĐỊNH RoB] | [CẦN XÁC NHẬN NỘI DUNG] |".format(
                pmid=pmid,
                title=_text(effect.get("title")),
                effect=f"{effect.get('type', '?')}={effect.get('value', '?')}",
            )
        )
    effect_pmids = {str(effect.get("pmid") or "").strip() for effect in effects}
    meta_g0 = _metadata_tu_g0(out_dir)
    sang_g0 = _sang_loc_g0(out_dir, study)
    n_tu_g0 = n_sang = 0
    lac_de: List[str] = []
    sr_trong_so: List[str] = []
    dem_nguon: Dict[str, int] = {}
    bien_nhan, ngay_bn = _bien_nhan_rut_bai(out_dir)
    def _dong_ledger(ma_hien: str, khoa: str, tieu_de_md: Optional[str]) -> bool:
        """Thêm một dòng sổ; False khi bài đã sàng là lạc đề hoặc chủ nhiệm đã loại (không vào bảng)."""
        nonlocal n_sang
        if _bi_loai(ma_hien, khoa):
            return False
        bai = sang_g0.get(khoa)
        if bai and bai.get("lien_quan") == "khong":
            lac_de.append(f"{ma_hien} — {_text(bai.get('ly_do') or bai.get('tom_tat'))}")
            return False
        tieu_de = tieu_de_md or (_text(bai.get("tieu_de")) if bai and bai.get("tieu_de") else None)
        if bai:
            n_sang += 1
            nhan = {"truc_tiep": "liên quan TRỰC TIẾP",
                    "gian_tiep": "liên quan GIÁN TIẾP"}.get(bai.get("lien_quan"), "")
            hau_to, pham_vi, doc = _nguon_doc_g0(bai)
            thiet_ke = str(bai.get("thiet_ke_that") or "")
            if thiet_ke.lower().startswith(("tổng quan hệ thống", "phân tích gộp")):
                sr_trong_so.append(ma_hien)
            # 26/10/2026 (G1-T2 RQ5-1): cỡ mẫu vắng mà không gắn nhãn ⇒ người đọc tưởng đã trích đủ.
            o_tk = _o_so(thiet_ke)
            if thiet_ke and not re.search(r"\d", thiet_ke) and not _o_rob(thiet_ke).startswith("Không áp dụng"):
                o_tk += " (cỡ mẫu: [CẦN TRÍCH — sàng lọc G0 không ghi])"
            nguon = _nguon_cua_dong(bai, str(bai.get("_nhom") or ""))
            dem_nguon[nguon] = dem_nguon.get(nguon, 0) + 1
            evidence_rows.append(
                f"| {ma_hien} | {tieu_de or '[CẦN TRÍCH XUẤT METADATA]'} | {o_tk} | "
                f"{_o_so(bai.get('tom_tat'))} {hau_to} | {_o_rob(thiet_ke)} | "
                f"Đã sàng ở G0-T3 ({pham_vi}): {nhan}; {doc}; {_o_rut_bai(ma_hien, bien_nhan, ngay_bn)} |")
            return True
        evidence_rows.append(
            f"| {ma_hien} | {tieu_de or '[CẦN TRÍCH XUẤT METADATA]'} | "
            "[CẦN TRÍCH XUẤT] | [CẦN TRÍCH XUẤT] | "
            "[CẦN THẨM ĐỊNH RoB] | [CẦN XÁC NHẬN NỘI DUNG] |"
        )
        return True

    for pmid in identifiers["pmids"]:
        if pmid in effect_pmids:
            continue
        md = meta_g0.get(str(pmid))
        # 26/10/2026 (G1-T2 RQ3c): chỉ đếm dòng THẬT vào bảng — bản cũ đếm cả PMID bị sàng là lạc đề (ghi «33 dòng»
        # trong khi bảng chỉ có 15 dòng lấy metadata từ G0_pubmed_raw).
        if _dong_ledger(f"PMID:{pmid}", f"pmid:{pmid}", md) and md:
            n_tu_g0 += 1
    for doi in identifiers["dois"]:
        _dong_ledger(f"DOI:{doi}", f"doi:{str(doi).lower()}", None)
    if not evidence_rows:
        evidence_rows.append(
            "| [CẦN PMID/DOI] | [CẦN TRÍCH XUẤT] | [CẦN] | [CẦN] | "
            "[CẦN] | CHƯA ĐỦ BẰNG CHỨNG TRUY NGUYÊN |"
        )

    gap_lines = g0_checkpoint.get("research_gaps")
    if isinstance(gap_lines, list) and gap_lines:
        gap_text = "\n".join(f"- {_pham_vi_khoang_trong(_gap_theo_quyet_dinh_g0(str(item), meta), sr_trong_so)}"
                             for item in gap_lines)
    else:
        gap_text = "- [CẦN BỔ SUNG sau tổng quan có hệ thống]"
    ghi_chu_md = (
        f"> Cột **Metadata**: {n_tu_g0} dòng điền TỰ ĐỘNG từ kết quả tìm PubMed của G0 "
        "(`G0_pubmed_raw.json`) — chỉ là tiêu đề/tạp chí/năm, KHÔNG phải thẩm định. "
        "Các cột còn lại vẫn là việc người thật.\n"
    ) if n_tu_g0 else ""
    if n_sang:
        # 17/10/2026 (hoàn thiện G1 C1a): sổ từng là 36 dòng «[CẦN TRÍCH XUẤT]» kể cả bài G0-T3 đã sàng là lạc đề
        # (Hirschsprung, phiên dịch ở Mỹ…) — dùng lại công đọc của G0 thay vì đẩy lại cho người thật.
        ghi_chu_md += (
            f"> Cột **Thiết kế · Hiệu ứng · Trạng thái**: {n_sang} dòng lấy từ sàng lọc G0-T3 "
            f"(`{GT.TEP_TONG_HOP.format(study=study)}`, đọc tiêu đề + tóm tắt; dòng nào ĐÃ đọc toàn văn thì cột Trạng "
            "thái ghi rõ) — KHÔNG phải trích xuất toàn văn; thẩm định RoB vẫn là việc người thật. Bài G0-T3 xếp lạc đề "
            "nằm ở mục riêng, không vào bảng.\n")
        # 26/10/2026 (G1-T2 RQ8): PI xác nhận nguồn (14/10) TRƯỚC khi các cột này được điền (17/10) mà sổ không báo.
        tong_hop, _loi_th = GT.doc(Path(out_dir), GT.TEP_TONG_HOP, study)
        ngay_soan = str((tong_hop or {}).get("ngay_soan") or "")[:10] if isinstance(tong_hop, dict) else ""
        ngay_pi = str(g1.get("reviewed_at") or "")[:10]
        if ngay_soan and ngay_pi and ngay_pi < ngay_soan:
            ghi_chu_md += (f"> ⚠ Các cột này soạn ngày {ngay_soan} — SAU lần PI xác nhận G1 ({ngay_pi}). PI đọc lại "
                           "trước khi dựa vào (G1-HUMAN-07); dòng này tự mất khi PI xác nhận lại.\n")
    rut_bai = _rut_bai_g0(out_dir, study)
    dong_rut_bai = (f"- Kiểm rút bài (G0, khoá `rut_bai` của `{GT.TEP_TONG_HOP.format(study=study)}`): {rut_bai}\n"
                    if rut_bai else "- Kiểm rút bài: [CHƯA KIỂM RÚT BÀI — chạy tools/check_citation_retraction.py]\n")
    gioi_han = (f"xem `G0_TIM_BO_SUNG_PRISMA_S_{study}.md` (nguồn, chuỗi, số hit, recall bài mốc, giới hạn — PRISMA-S)"
                if (out_dir / f"G0_TIM_BO_SUNG_PRISMA_S_{study}.md").exists() else "[CẦN XÁC NHẬN]")
    lac_de_md = ("\n## Đã sàng ở G0 — lạc đề (không vào sổ)\n" + "\n".join(f"- {x}" for x in lac_de) + "\n"
                 if lac_de else "")
    da_loai_md = (f"\n## Đã loại khỏi danh mục trích dẫn của đề tài (không vào sổ)\n"
                  f"> Quyết định của chủ nhiệm ở `{DMT.TEP.format(study=study)}` → `loai_bo` (lý do và ngày từng bài); "
                  "khôi phục bài nào thì chuyển về `trich_dan` rồi dựng lại sổ (`run_g1_auto.py --dung-lai-ho-tro`).\n"
                  + "\n".join(f"- {x}" for x in sorted(set(da_loai))) + "\n") if da_loai else ""
    ngay_tim = _ngay_tim_g0(out_dir) or "[CẦN — không đọc được `G0_pubmed_raw.json` → search_provenance.ngay_tra]"
    dong_ngay_tim = (f"- Ngày tìm cuối (PubMed, truy vấn G0): {ngay_tim} · lượt tìm bổ sung: theo tệp PRISMA-S ở "
                     f"dòng dưới · ngày sinh sổ: {generated_at[:10]}")
    # 26/10/2026 (G1-T2 RQ5-4): mục chiến lược đòi ≥ 2 nguồn mà chỉ in chuỗi PubMed — đếm nguồn THẬT của các dòng sổ.
    if dem_nguon:
        dong_ngay_tim += ("\n- Nguồn của các dòng trong sổ (khoá `cach_tim` của sàng lọc G0): "
                          + "; ".join(f"{k} ({v})" for k, v in sorted(dem_nguon.items(), key=lambda x: -x[1])))
    evidence = f"""# EVIDENCE LEDGER (A2b) — {study}
> [DỰ THẢO] Không tự gán GRADE; chưa đọc toàn văn phải giữ nhãn [CẦN].
{ghi_chu_md}
## Chiến lược tìm kiếm
- Nguồn tối thiểu: PubMed + ít nhất một nguồn phù hợp khác.
- Truy vấn G0: `{query}`
{dong_ngay_tim}
- Giới hạn truy xuất/recall: {gioi_han}
{dong_rut_bai}
## Bảng Evidence Ledger
| PMID/DOI | Tiêu đề | Thiết kế/N | Hiệu ứng chính | RoB | Trạng thái nội dung |
|---|---|---|---|---|---|
{chr(10).join(evidence_rows)}
{lac_de_md}{da_loai_md}
## Khoảng trống nghiên cứu
{gap_text}

> Việc còn lại của sổ (26/10/2026, G1-T2 RQ8): thẩm định RoB bằng đúng công cụ ở cột RoB và đọc toàn văn trước khi dùng
> số liệu của một nguồn — người thật (nhóm nghiên cứu, PI duyệt). KHÔNG phải tiêu chí máy của G1 (G1-HUMAN-07 là PI
> xác nhận đã đọc lại nội dung trích dẫn); cần xong trước khi dùng nguồn làm căn cứ số liệu ở bản thảo (G7) — bình
> duyệt G8 soát lại.
> Mỗi luận điểm trong protocol phải truy ngược được về dòng PMID/DOI phù hợp.
> Cần bác sĩ kiểm chứng.
"""

    # VÁ 04/10/2026 (G1-03): kinh phí lấy từ study_meta.gate_params.G1.budget (mỗi dòng: nhom/so_luong/don_gia/nguon/
    # thanh_tien/trang_thai); chưa khai thì giữ khuôn [CẦN] — máy KHÔNG bịa đơn giá.
    bud = g1.get("budget")
    kinh_phi_rows = "\n".join(
        "| " + " | ".join(_o_kinh_phi(r.get(k)).replace("|", "/") for k in (
            "nhom", "so_luong", "don_gia", "thanh_tien", "trang_thai")) + " |"
        for r in (bud if isinstance(bud, list) else []) if isinstance(r, Mapping)
    ) or (
        "| Nhân công | [CẦN] | [CẦN CHỦ NHIỆM ẤN ĐỊNH] | [CẦN] | Dự thảo |\n"
        "| Thu thập dữ liệu (in phiếu, nhập liệu, đi lại…) | [CẦN] | [CẦN] | [CẦN] | Dự thảo |\n"
        "| Xét nghiệm/cận lâm sàng (chỉ khi đề cương có) | [CẦN] | [CẦN] | [CẦN] | Dự thảo |\n"
        "| Dữ liệu/phần mềm | [CẦN] | [CẦN] | [CẦN] | Dự thảo |\n"
        "| Công bố/lưu trữ | [CẦN] | [CẦN] | [CẦN] | Dự thảo |"
    )
    # 25/10/2026 (hội đồng G1 C1a, G1-T3): A13 in RACI/GANTT/QTL/giám sát cứng trong khi PI ĐÃ chốt team_roles,
    # study_schema_timeline, critical_to_quality, monitoring_plan ở gate_params.G1 ⇒ hai tài liệu lệch nhau, PI không
    # biết điền ở đâu. Có dữ kiện thì dùng dữ kiện; không có thì giữ khuôn KÈM chỗ điền.
    vai = g1.get("team_roles")
    raci = (f"Vai trò đã khai (`gate_params.G1.team_roles`): {_o_bang(vai)}" if _present(vai) else
            """| Công việc | PI | Methodologist | Biostatistician | Data Manager | Site team |
|---|---|---|---|---|---|
| Chốt thiết kế/protocol | A | R | C | I | C |
| Cỡ mẫu/SAP | A | C | R | C | I |
| IRB/consent | A | C | I | C | R |
| Thu thập/QC dữ liệu | A | I | C | R | R |
| Phân tích/báo cáo | A | C | R | C | I |

> KHUÔN THAM CHIẾU — khai vai thật (ai, độc lập với ai) ở `gate_params.G1.team_roles` rồi chạy lại G1.""")
    lich = g1.get("study_schema_timeline")
    tl = "theo lịch đã khai" if _present(lich) else "[CẦN]"
    lich_md = (f"\nLịch đã khai (`gate_params.G1.study_schema_timeline`): {_o_bang(lich)}\n" if _present(lich) else
               "\n> Khai lịch ở `gate_params.G1.study_schema_timeline` rồi chạy lại G1.\n")
    ctq = g1.get("critical_to_quality")
    ctq_md = ("- Critical-to-quality factors và quality tolerance limits đã khai "
              f"(`gate_params.G1.critical_to_quality`): {_o_bang(ctq)}" if _present(ctq) else
              "- Critical-to-quality factors: quyền/an toàn người tham gia; tính tin cậy kết cục chính;\n"
              "  tuyển mẫu; missing data; tuân thủ protocol; truy nguyên dữ liệu.\n"
              "- Quality tolerance limits: [CẦN PI/methodologist ấn định trước triển khai — `gate_params.G1."
              "critical_to_quality`].")
    gs = g1.get("monitoring_plan")
    gs_md = (f"- Monitoring và escalation đã khai (`gate_params.G1.monitoring_plan`): {_o_bang(gs)}" if _present(gs)
             else "- Monitoring và escalation: [CẦN xác nhận tại đơn vị — `gate_params.G1.monitoring_plan`].")
    kp_md = ("" if isinstance(bud, list) and bud else
             "\n> Khai kinh phí ở `gate_params.G1.budget` (mỗi dòng: nhom/so_luong/don_gia/thanh_tien/trang_thai) rồi "
             "chạy lại G1 — máy không tự đặt đơn giá.\n")

    # 26/10/2026 (hội đồng G1 C1a, G1-T3 RQ5): GANTT phải đánh dấu MỐC CỨNG — cổng cần chữ ký đúng vai
    # (gate_contract._GATE_REQUIRED_STAKEHOLDERS là nguồn sự thật duy nhất).
    try:
        import gate_contract as _GC
        _cung = dict(_GC._GATE_REQUIRED_STAKEHOLDERS)
    except Exception:  # noqa: BLE001 — thiếu module thì GANTT không đánh dấu, không chặn sinh tệp
        _cung = {}

    def cung(*cong: str) -> str:
        co = [f"{c} ({'/'.join(_cung[c])})" for c in cong if c in _cung]
        return f" — ★ mốc cứng, chữ ký: {', '.join(co)}" if co else ""

    plan = f"""# KẾ HOẠCH TRIỂN KHAI (A13) — {study}
> [DỰ THẢO] Đơn giá, nhân sự và thời lượng thật do chủ nhiệm/đơn vị xác nhận.

## RACI
{raci}

## GANTT theo cổng
| Chặng | Phụ thuộc | Thời lượng | Mốc nghiệm thu |
|---|---|---|---|
| G0–G1 | Không | {tl} | Thiết kế + protocol map{cung("G0", "G1")} |
| G2 | G1 | {tl} | IRB/registration{cung("G2")} |
| G3–G4 | G1 | {tl} | Cỡ mẫu + SAP lock{cung("G3", "G4")} |
| G5 | G2/G4 | {tl} | Pilot/SOP/data tools{cung("G5")} |
| G6–G10 | Data lock | {tl} | Analysis/report/review/closeout{cung("G6", "G7", "G8", "G9", "G10")} |
{lich_md}
## KINH PHÍ
| Nhóm chi phí | Số lượng | Đơn giá có nguồn | Thành tiền | Trạng thái |
|---|---:|---:|---:|---|
{kinh_phi_rows}
{kp_md}
## QUALITY-BY-DESIGN
{ctq_md}
{gs_md}

> Cần bác sĩ kiểm chứng.
"""

    # VÁ 04/10/2026 (soát từng cổng, G1-03): cột «Ngày rà» từng do MÁY điền bằng ngày sinh tệp — một ngày rà chưa ai
    # rà. Nay để «[CẦN NGƯỜI RÀ]»; nhóm nghiên cứu ghi risk register thật vào study_meta.gate_params.G1.risk_register
    # (mỗi dòng: id/loai/rui_ro/xac_suat/tac_dong/giam_thieu/capa/chu_nhan/trang_thai/ngay_ra) — sửa tay .md bị ghi đè.
    review_date = "[CẦN NGƯỜI RÀ]"
    rr_meta = g1.get("risk_register")
    rr_rows_meta: List[str] = []
    if isinstance(rr_meta, list):
        for row in rr_meta:
            if not isinstance(row, Mapping):
                continue
            o = [_text(row.get(k), "[CẦN]").replace("|", "/") for k in (
                "id", "loai", "rui_ro", "xac_suat", "tac_dong", "giam_thieu", "capa", "chu_nhan", "trang_thai")]
            ngay = row.get("ngay_ra")
            o.append(str(ngay) if _valid_review_time(ngay) else "[CẦN NGƯỜI RÀ]")
            rr_rows_meta.append("| " + " | ".join(o) + " |")
    # 25/10/2026 (hội đồng G1 C1a, G1-T3): khuôn cũ viết cho thử nghiệm nhiều điểm («estimand», «nhiều điểm tuyển»),
    # mọi tác động «Cao», không có dòng an toàn dữ liệu. Khuôn nay theo thiết kế, tác động để nhóm chấm, có rủi ro dữ
    # liệu cá nhân, và nói rõ đây là KHUÔN khi risk_register chưa khai.
    ma_tk = str(design.get("internal_code") or "")
    can_thiep = ma_tk in ("rct", "non_randomized")
    risk_rows = (
        "| G1-R01 | Thiết kế | Thiết kế không khớp câu hỏi/"
        + ("estimand" if can_thiep else "kết cục chính") + " | [CẦN] | [CẦN] | "
        "Methodologist rà trước G2 | Sửa protocol có version; vô hiệu downstream cũ | "
        f"PI/Methodologist | Mở | {review_date} |",
        "| G1-R02 | Đạo đức | Hồ sơ không khớp phiên bản protocol | [CẦN] | [CẦN] | "
        "Hash/version mọi artifact | " + ("Dừng tuyển; amendment IRB" if can_thiep else
                                         "Tạm dừng thu thập; nộp sửa đổi Hội đồng Đạo đức")
        + f" | PI | Mở | {review_date} |",
        "| G1-R03 | Tuyển mẫu | Không đạt tốc độ tuyển dự kiến | [CẦN] | [CẦN] | "
        "Sổ khả thi; rà khung mẫu và thời gian thu thập | CAPA tuyển mẫu; điều chỉnh timeline đã duyệt | "
        f"Người điều phối thu thập | Mở | {review_date} |",
        "| G1-R04 | Dữ liệu | Thiếu/sai dữ liệu kết cục chính | [CẦN] | [CẦN] | "
        f"CRF validation + pilot | Query/CAPA; không tự điền dữ liệu | Data Manager | Mở | {review_date} |",
        "| G1-R05 | Thống kê | Outcome/SAP thay đổi sau xem dữ liệu | [CẦN] | [CẦN] | "
        "Khóa SAP G4 | Ghi deviation; phân tích gắn nhãn thăm dò | "
        f"Biostatistician | Mở | {review_date} |",
        "| G1-R06 | Liêm chính | Trích dẫn ma/sai nội dung | [CẦN] | [CẦN] | "
        f"Evidence Ledger + A12 | Loại/sửa nguồn; chạy lại A12 | Evidence reviewer | Mở | {review_date} |",
        "| G1-R07 | Dữ liệu cá nhân | Lộ hoặc mất dữ liệu người tham gia | [CẦN] | [CẦN] | "
        "Khử định danh, phân quyền, sao lưu theo DMP | Báo sự cố theo quy trình đơn vị; đánh giá tác động | "
        f"Data Manager/PI | Mở | {review_date} |",
    )
    rr_nhan = ("" if rr_rows_meta else
               "> KHUÔN MẶC ĐỊNH — `gate_params.G1.risk_register` chưa khai. Đề cương đã có sổ rủi ro riêng thì chép "
               "từng dòng vào đó (id/loai/rui_ro/xac_suat/tac_dong/giam_thieu/capa/chu_nhan/trang_thai/ngay_ra) rồi "
               "chạy lại G1, để chỉ còn MỘT sổ rủi ro.\n")
    risks = f"""# RISK REGISTER SỐNG (A13b) — {study}
> [DỰ THẢO] Mức xác suất/tác động phải được nhóm nghiên cứu hiệu chỉnh (thang Thấp · Trung bình · Cao).
{rr_nhan}
| ID | Loại | Rủi ro | Xác suất | Tác động | Giảm thiểu trước | CAPA nếu xảy ra | Chủ nhân | Trạng thái | Ngày rà |
|---|---|---|---|---|---|---|---|---|---|
{chr(10).join(rr_rows_meta or risk_rows)}

## Quy tắc cập nhật
- Rà sau mỗi cổng và khi có protocol amendment.
- Ghi mọi thay đổi vào `study_meta.json → gate_params.G1.risk_register` (giữ dòng cũ, cập nhật trạng thái, ngày rà,
  nguyên nhân và CAPA) rồi chạy lại G1 — tệp .md này được SINH LẠI, sửa tay sẽ bị ghi đè (bản sửa tay được sao lưu).

> Cần bác sĩ kiểm chứng.
"""

    contents = {
        "A1b": charter,
        "A2b": evidence,
        "A13": plan,
        "A13b": risks,
    }
    paths = {
        "A1b": out_dir / f"G1_A1b_PROJECT_CHARTER_{study}.md",
        "A2b": out_dir / f"G1_A2b_EVIDENCE_LEDGER_{study}.md",
        "A13": out_dir / f"G1_A13_IMPLEMENTATION_PLAN_{study}.md",
        "A13b": out_dir / f"G1_A13b_RISK_REGISTER_{study}.md",
    }
    manifest_cu = _manifest_luot_truoc(out_dir)
    for key, path in paths.items():
        sao_luu_neu_sua_tay(path, manifest_cu.get(key), contents[key])
        path.write_text(contents[key], encoding="utf-8", newline="\n")
    return paths


def _manifest_luot_truoc(out_dir: Path) -> Dict[str, str]:
    """{khoá artifact: sha256} LÚC SINH của lượt run_g1_auto trước — rỗng nếu chưa có (= không biết).

    Chỉ tin `artifact_manifest_luc_sinh`: `artifact_manifest` của báo cáo kiểu cũ có thể được tính SAU khi người đã sửa
    tay (lượt chấm lại), dùng nó làm mốc sẽ coi bản sửa tay là «bản máy sinh» và đè mất."""
    try:
        rep_cu = json.loads((Path(out_dir) / "G1_QUALITY_REPORT.json").read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return {}
    man = rep_cu.get("artifact_manifest_luc_sinh") if isinstance(rep_cu, dict) else None
    return {k: str(v.get("sha256")) for k, v in (man or {}).items() if isinstance(v, dict) and v.get("sha256")}


def sao_luu_neu_sua_tay(path: Path, sha_luot_truoc: Optional[str],
                        noi_dung_moi: Optional[str] = None) -> Optional[Path]:
    """Tệp đang có KHÁC bản lượt trước sinh ra (người đã sửa tay) ⇒ sao lưu `<tên>.bak-<thời điểm>` rồi mới ghi đè.

    VÁ 04/10/2026 (soát từng cổng, G1-03): mỗi lần chạy, G1 ghi đè A2/A1b/A2b/A13/A13b vô điều kiện — phần PI sửa tay
    mất trắng không một dòng cảnh báo. Trả đường dẫn bản sao lưu (None nếu không cần).

    sha_luot_truoc vắng = KHÔNG BIẾT bản lượt trước (báo cáo kiểu cũ chưa có mốc lúc sinh): không đoán «chưa ai sửa» —
    tệp nào khác nội dung sắp ghi thì sao lưu (một lần chuyển tiếp; từ lượt sau đã có mốc lúc sinh)."""
    path = Path(path)
    if not path.is_file():
        return None
    try:
        cu = path.read_bytes()
    except OSError:
        return None
    if sha_luot_truoc:
        if hashlib.sha256(cu).hexdigest() == sha_luot_truoc:
            return None
        ly_do = "đã bị sửa tay sau lượt G1 trước"
    else:
        if noi_dung_moi is not None and cu == noi_dung_moi.encode("utf-8"):
            return None
        ly_do = "khác bản sắp sinh mà không có mốc lúc sinh để biết ai sửa (báo cáo G1 kiểu cũ)"
    from datetime import datetime as _dt  # noqa: PLC0415

    goc = f"{path.name}.bak-{_dt.now().strftime('%Y%m%d-%H%M%S')}"
    bak, i = path.with_name(goc), 1
    while bak.exists():  # hai lượt trong cùng một giây không được đè bản sao lưu trước
        bak, i = path.with_name(f"{goc}-{i}"), i + 1
    bak.write_bytes(cu)
    print(f"  ⚠️  {path.name} {ly_do} — sao lưu ở {bak.name} trước khi sinh lại. "
          "Ghi nội dung đó vào study_meta.gate_params.G1 để không mất ở lượt sau.")
    return bak


def _criterion(
    criterion_id: str,
    label: str,
    status: str,
    evidence: str,
    action: str = "",
) -> Dict[str, str]:
    return {
        "id": criterion_id,
        "label": label,
        "status": status,
        "evidence": evidence,
        "action": action,
    }


_RE_LOGISTIC_DK = re.compile(r"logistic\s+co\s+dieu\s+kien|conditional\s+logistic|\bclogit\b")
_RE_LOGISTIC_KDK = re.compile(r"logistic\s+khong\s+dieu\s+kien|unconditional\s+logistic")
_RE_PHU_DINH_DK = re.compile(r"khong\s+(?:dung|ap\s+dung|chay)\s+(?:mo\s+hinh\s+)?(?:hoi\s+quy\s+)?"
                             r"logistic\s+co\s+dieu\s+kien")


def _kiem_kieu_ghep(internal: str, g1: Mapping[str, Any], a2_text: str) -> Tuple[str, str, str]:
    """Phần bệnh–chứng của G1-AUTO-04c (23/11/2026): (trạng thái PASS|BLOCK, bằng chứng, việc phải làm).

    Đề tài BỆNH–CHỨNG phải CHỐT kiểu ghép nhóm chứng, và phương pháp G1 nêu (biện pháp sai lệch + khung SAP trong A2)
    phải khớp kiểu ghép đó — khâu sai đầu tiên của lệch «SAP logistic có điều kiện / G6 logistic không điều kiện» là G1
    nói «ghép» mà không nói ghép cặp cá thể hay theo tần suất (STROBE 12d). Thiết kế khác ⇒ ("PASS", "", "")."""
    if internal != "case_control":
        return "PASS", "", ""
    kieu, can_cu = KD.kieu_ghep_benh_chung(g1)
    if kieu is None:
        return ("BLOCK", f"bệnh–chứng: chưa chốt kiểu ghép nhóm chứng — {can_cu}",
                "PI chốt kiểu ghép: gate_params.G1.matching_type = individual (ghép cặp cá thể ⇒ logistic có điều kiện "
                "theo bộ ghép, dữ liệu phải có mã bộ ghép) | frequency (ghép theo tần suất ⇒ logistic không điều kiện "
                "hiệu chỉnh biến ghép) | none; sửa lời control_source cho khớp rồi chạy lại G1.")
    chu = " ".join(str(b.get("bien_phap") or "") for b in g1.get("bias_controls") or [] if isinstance(b, Mapping))
    bd = KD._bo_dau_d(chu + "\n" + (a2_text or ""))
    mau_trai = _RE_LOGISTIC_KDK if kieu == "ca_the" else _RE_LOGISTIC_DK
    trai = mau_trai.search(_RE_PHU_DINH_DK.sub(" ", bd))
    if trai:
        return ("BLOCK",
                f"bệnh–chứng: kiểu ghép = {KD.KIEU_GHEP[kieu][0]} ({can_cu}) nhưng G1/A2 nêu «{trai.group(0)}»",
                f"Sửa biện pháp sai lệch / khung SAP theo kiểu ghép: {KD.KIEU_GHEP[kieu][1]}.")
    return "PASS", f"bệnh–chứng: kiểu ghép = {KD.KIEU_GHEP[kieu][0]} ({can_cu}) — {KD.KIEU_GHEP[kieu][1]}", ""


#: 24/12/2026 — tiêu chí nhận/loại đọc được ở TƯƠNG LAI của người tham gia (đủ N tháng theo dõi, không mất dấu, hoàn
#: thành liệu trình). Nghiên cứu theo dõi theo thời gian mà chọn người bằng thông tin này thì bỏ đúng những người có
#: biến cố hoặc rời sớm: sai lệch chọn và thời gian bất tử (khung mô phỏng thử nghiệm đích, Hernán & Robins 2016, PMID
#: 26994063: đủ tiêu chuẩn, phân nhóm và bắt đầu theo dõi phải trùng một mốc). Đo trên 60 kịch bản giả lập: tám bài
#: thuần tập loại «Theo dõi < 6 tháng», một bài trong đó in thời gian theo dõi «0,1 đến 36,0», không cổng nào hỏi.
_LOAI_SAU_MOC = re.compile(
    r"^\s*(?:có\s+)?(?:thời gian\s+)?theo dõi\s*(?:<|≤|dưới|ít hơn|không đủ|chưa đủ|ngắn hơn|không quá)|"
    r"\bmất (?:theo dõi|dấu)\b|\bkhông theo dõi được\b|"
    r"\bkhông (?:hoàn thành|hoàn tất) (?:nghiên cứu|theo dõi|can thiệp|liệu trình can thiệp|liệu trình nghiên cứu)\b|"
    r"\b(?:bỏ|rút khỏi) (?:nghiên cứu|theo dõi)\b|\bbỏ cuộc\b", re.I)
_NHAN_SAU_MOC = re.compile(
    r"^\s*(?:có\s+)?(?:thời gian\s+)?theo dõi\s*(?:≥|>|ít nhất|tối thiểu|đủ|trên|từ)\s*\d|"
    r"\b(?:hoàn thành|hoàn tất) (?:nghiên cứu|theo dõi|can thiệp|liệu trình can thiệp|liệu trình nghiên cứu)\b", re.I)
#: biết được tại mốc: dự kiến, khả năng, chuyện xảy ra trước mốc
_BIET_TAI_MOC = re.compile(r"dự kiến|kỳ vọng|tiên lượng|khả năng|dự định|có kế hoạch|\btrước\b|tiền sử", re.I)
HANH_DONG_SAU_MOC = (
    "Bỏ tiêu chí chỉ biết được sau khi bắt đầu theo dõi: giữ mọi người đủ tiêu chuẩn tại mốc bắt đầu, kiểm duyệt khi "
    "mất theo dõi hoặc tử vong và báo số người theo nhóm. Nếu ý định là chờ đủ dữ liệu thì viết theo lịch, ví dụ «ngày "
    "bắt đầu theo dõi cách ngày chốt dữ liệu ít nhất 6 tháng». Người theo dõi ngắn chỉ xét ở phân tích độ nhạy.")


def tieu_chi_sau_moc(thiet_ke: str, nhan: Any, loai: Any) -> List[str]:
    """Tiêu chí nhận/loại dựa vào thông tin SAU mốc bắt đầu theo dõi của thử nghiệm, thuần tập, mô hình dự báo; thiết kế
    khác (cắt ngang, bệnh–chứng, tổng quan…) ⇒ []."""
    if thiet_ke not in ("rct", "cohort", "prediction"):
        return []
    ra = []
    for ds, mau in ((nhan, _NHAN_SAU_MOC), (loai, _LOAI_SAU_MOC)):
        for x in ds if isinstance(ds, list) else [ds]:
            chu = str(x or "").strip()
            if chu and mau.search(chu) and not _BIET_TAI_MOC.search(chu):
                ra.append(chu)
    return ra


#: Mốc luật của ba phép kiểm hợp lý dưới đây (bác sĩ 29/12/2026: «Sửa ba chỗ hở trước»). G2/G4/G10 đã KÝ trước mốc
#: thì không bị hạ cấp, nhưng điều lệch vẫn được nêu ra.
MOC_HOP_LY = "2026-12-30"
CONG_DA_KY = ("G2", "G4", "G10")

#: Biến cố nhận ra chắc bằng chữ: (tên đọc được, cách gọi trong mục tiêu, cách gọi trong kết cục — rộng hơn hẳn).
_KET_CUC_CUNG = (
    ("tử vong hoặc sống còn", r"tử vong|tử suất|chết|sống còn|sống thêm|thời gian sống|mortality|deaths?\b|survival",
     r"tử vong|tử suất|sống còn|sống thêm|thời gian sống|còn sống|sống sót|sống\s*/|\bchết|qua đời|mortality|\bdeath|"
     r"\bdead\b|\bdied\b|surviv|\b(?:OS|PFS|DFS|EFS|RFS|GOS|mRS)\b|rankin|kết cục (?:xấu|xuất viện)"),
    ("nhập viện", r"(?:tái )?nhập viện|vào viện|(?:re)?hospitali[sz]ations?|readmissions?",
     r"nhập viện|vào viện|nằm viện|nhập khoa|\bHHF\b|hospitali[sz]|admission|admitted|inpatient"),
    ("đột quỵ", r"đột quỵ|tai biến mạch|nhồi máu não|strokes?\b",
     r"đột quỵ|tai biến mạch|mạch máu não|nhồi máu não|xuất huyết não|thiếu máu não|tắc mạch|\bTIA\b|\bTBMMN\b|"
     r"stroke|cerebrovascular|embolism"),
    ("nhồi máu cơ tim", r"nhồi máu cơ tim|\bNMCT\b|myocardial infarctions?",
     r"nhồi máu cơ tim|\bNMCT\b|biến cố mạch vành|myocardial infarction|\b(?:MI|AMI|STEMI|NSTEMI)\b|coronary event"),
    ("gãy xương", r"gãy xương|fractures?\b", r"\bgãy|lún|xẹp|fracture"),
    ("biến cố tim mạch", r"\bMACE\b|biến cố tim mạch|(?:major adverse )?cardiovascular events?",
     r"biến cố|\bMACC?E\b|tử vong|đột quỵ|nhồi máu|\bNMCT\b|nhập viện|cardiovascular|death|stroke|infarction"),
)
_BIEN_CO_GOP = re.compile(r"\bMACC?E\b|biến cố (?:tim mạch|gộp|chính|bất lợi)|kết cục gộp|composite", re.I)
#: Thiết kế theo dõi biến cố; mô tả cắt ngang, bệnh chứng, chẩn đoán… nhắc biến cố như chủ đề hoặc đối tượng.
_THIET_KE_CO_DICH = frozenset({"rct", "cohort", "prediction"})
_DEM = (r"(?:(?:tỷ lệ|tỉ lệ|tỷ suất|tỉ suất|nguy cơ|số lần|số ca|số|biến cố|các|mọi|tái phát|"
        r"tần suất|khả năng|hip|vertebral|recurrent|new|"
        r"(?:the )?(?:risk|rate|incidence|number) of|the|all-cause|cardiovascular|in-hospital|"
        r"\d+-(?:day|year|month))\s+)")
#: «so sánh thuốc dự phòng đột quỵ», «kiến thức về phòng đột quỵ»: động từ chỉ tả thuốc hay chủ đề, không phải đích
_DANH_TU_TRUOC = re.compile(
    r"(?:thuốc|phác đồ|liệu pháp|điều trị|biện pháp|chương trình|chiến lược|kiến thức|thái độ|thực hành|tư vấn|"
    r"tuân thủ|hướng dẫn|dịch vụ|đơn vị|về)\s+(?:(?!giúp|nhằm|để|làm|có|trong)\S+\s+){0,3}$", re.I)
#: lợi ích xa («qua đó giảm đột quỵ», «góp phần giảm tử vong») là lý do làm nghiên cứu, không phải điều nghiên cứu đo
_LOI_ICH_XA = re.compile(r"\b(?:qua đó|từ đó|nhờ đó|góp phần|hướng tới|thereby)\b[^;.]*", re.I)
#: «sống còn của vạt da», «hospitalization costs», «nhập viện trong ngày»: cùng chữ nhưng không phải biến cố
_KHONG_PHAI_BIEN_CO = (r"(?!\s+(?:của (?:vạt|mảnh ghép|răng|implant|cầu nối|stent|mô|tế bào)|costs?\b|trong ngày|"
                        r"sai tuyến|chậm liền|hở\b|muộn))")
#: phần tả đối tượng, kéo tới dấu câu hoặc tới chữ nối sang mục đích
_DOI_TUONG = re.compile(
    r"\b(?:ở|trên|trong số|của|cho|đối với|in|among)\s+(?:những |các |nhóm |the )?"
    r"(?:người|bệnh nhân|phụ nữ|trẻ|patients|people|adults)\b[^,;.]*?"
    r"(?=\s(?:nhằm|để|giúp|trong việc|làm|lên|trên|tới|đến|đối với)\s|[,;.]|$)", re.I)


def _chu(x: Any) -> str:
    """Chữ đã chuẩn hoá NFC và gộp khoảng trắng — bản gõ từ máy Mac thường ở dạng tách dấu (NFD)."""
    return re.sub(r"[^\S\n]+", " ", unicodedata.normalize("NFC", str(x if x is not None else "")))


def _ds_chu(x: Any) -> List[str]:
    """Danh sách câu, dù ô được ghi là chuỗi, danh sách, số hay bảng; bỏ dấu đầu dòng và số thứ tự."""
    if isinstance(x, Mapping):
        x = list(x.values())
    muc = list(x) if isinstance(x, (list, tuple)) else [] if x is None or isinstance(x, bool) else [x]
    dong = [d for m in muc for d in _chu(m).split("\n")]
    dong = [re.sub(r"^\s*(?:[-•*+–]|\(?\d{1,2}[.)]|[a-z][.)])\s+", "", d).strip() for d in dong]
    return [d for d in dong if d]


def _mien_tru_da_ky(artifact_paths: Mapping[str, Path], g: Mapping[str, Any]) -> Tuple[bool, str]:
    """Đề tài đã có chữ ký G2/G4/G10 còn hiệu lực trước mốc luật ⇒ không hạ cấp quyết định đã ký. Phần G1 được chốt
    lại SAU mốc thì chữ ký cũ không phủ nội dung mới ⇒ không miễn trừ."""
    import ma_tran_muc_tieu_bien as MT  # noqa: PLC0415

    if not artifact_paths or str(g.get("reviewed_at") or "")[:10] >= MOC_HOP_LY:
        return False, ""
    out = Path(next(iter(artifact_paths.values()))).parent
    return MT.da_ky_truoc_moc(out, out.name, repo_root=out.parent.parent, cong=CONG_DA_KY, moc_luat=MOC_HOP_LY)


def giai_trinh_lech(g1: Mapping[str, Any], ma: str) -> Optional[str]:
    """Lý do đã khai cho ĐÚNG điều lệch `ma`: gate_params.G1.giai_trinh_lech = {"<mã>": "<lý do>"}. Đổi mục tiêu, tiêu
    chí hay thời gian thì mã đổi theo và lý do cũ hết hiệu lực."""
    import ma_tran_muc_tieu_bien as MT  # noqa: PLC0415

    gt = g1.get("giai_trinh_lech")
    return MT.ly_do_co_noi_dung(gt.get(ma)) if isinstance(gt, Mapping) else None


def _chua_nhan_ly_do(g1: Mapping[str, Any], ma: str) -> str:
    import ma_tran_muc_tieu_bien as MT  # noqa: PLC0415

    gt = g1.get("giai_trinh_lech")
    return f" ({MT.LY_DO_CHUA_NHAN})" if isinstance(gt, Mapping) and gt.get(ma) else ""


def _la_dich(chu: str, mau: str, ten: str) -> bool:
    """Mục tiêu ĐẶT biến cố này làm đích, chứ không chỉ nhắc nó như chủ đề, đối tượng hay cách gọi thuốc."""
    mau = f"(?:{mau}){_KHONG_PHAI_BIEN_CO}"
    chet = ten.startswith("tử vong")
    # tên bệnh: «tác dụng trên đột quỵ» là tác dụng ở người bệnh
    benh = ten in ("đột quỵ", "nhồi máu cơ tim", "gãy xương")
    dong_tu = r"(?:giảm|hạ thấp|hạ|hạn chế|phòng ngừa|dự phòng|phòng|ngăn ngừa|ngăn|ngừa|reduc\w+|prevent\w*|lower\w*"
    dong_tu += r"|dự báo|dự đoán|tiên đoán|predict\w*)" if not benh else r"|dự báo|predict\w*)"
    for m in re.finditer(rf"\b{dong_tu}\s+{_DEM}{{0,3}}(?:{mau})", chu, re.I):
        if not _DANH_TU_TRUOC.search(chu[:m.start()]):
            return True
    can = "{1,3}" if benh else "{0,3}"
    for m in re.finditer(rf"\b(?:lên|trên|đến|tới|đối với|on)\s+{_DEM}{can}(?:{mau})", chu, re.I):
        truoc = chu[:m.start()]
        if re.search(r"hiệu quả|hiệu lực|tác dụng|tác động|ảnh hưởng|effect|impact", truoc, re.I) and not re.search(
                r"(?:\btính|liên quan|dẫn|cho|thời gian[^,;.]{0,60}|từ (?:lúc|khi)[^,;.]{0,60})\s*$", truoc, re.I):
            return True
    if not benh and re.search(
            rf"\byếu tố\s+(?:nguy cơ|tiên lượng|dự báo|liên quan(?: đến| tới| với)?)\s+(?:{mau})", chu, re.I):
        return True
    if not benh and re.search(rf"\bliên quan giữa\s[^,;.]{{1,100}}?\s(?:và|với)\s+{_DEM}{{0,3}}(?:{mau})", chu,
                              re.I):
        return True
    if not benh and re.search(rf"^(?:đánh giá|xác định|khảo sát|ước tính|mô tả|determine|estimate)\s+{_DEM}{{1,2}}"
                              rf"(?:{mau})", chu, re.I):
        return True
    if re.search(rf"\b(?:so sánh|compare)\s+{_DEM}{can}(?:{mau})\b[^,;.]{{0,60}}?\b(?:giữa|between)\b", chu, re.I):
        return True
    return chet and bool(
        re.search(rf"\b(?:kéo dài|cải thiện|tăng|improv\w+|prolong\w*)\s+{_DEM}{{0,2}}(?:{mau})", chu, re.I)
        or re.search(r"^(?:đánh giá|xác định|khảo sát|ước tính|so sánh)\s+(?:tỷ lệ |thời gian |khả năng )?"
                     rf"(?:sống còn|sống thêm|sống sót){_KHONG_PHAI_BIEN_CO}", chu, re.I))


def _bo_boi_canh(x: Any) -> Any:
    """Bỏ thời điểm và đối tượng khỏi lời khai kết cục: «điểm SF-36, 3 tháng sau nhập viện» không đo nhập viện."""
    if isinstance(x, Mapping):
        return {k: _bo_boi_canh(v) for k, v in x.items() if k not in ("timepoint", "population", "thoi_diem")}
    return [_bo_boi_canh(v) for v in x] if isinstance(x, (list, tuple)) else x


def muc_tieu_lech_ket_cuc(thiet_ke: str, muc_tieu: Any, ket_cuc: Any, ket_cuc_phu: Any = None) -> List[str]:
    """Biến cố mà MỤC TIÊU CHÍNH (mục đầu) đặt làm đích nhưng máy không thấy kết cục nào đã khai nhắc tới; khớp ⇒ [].

    29/12/2026: đề tài có mục tiêu «giảm tử vong» trong khi kết cục chính là điểm số từng qua G1. Phản biện độc lập cùng
    ngày: bản đầu giữ oan 34/78 mục tiêu hợp lệ, vì bắt cả câu nhắc biến cố như chủ đề, đối tượng hay thang nguy cơ. Nay
    chỉ xét thiết kế theo dõi biến cố và chỉ khi câu đặt biến cố làm đích; phía kết cục nhận cách gọi rộng. Câu máy
    không hiểu thì KHÔNG kết luận: người vẫn đọc mục tiêu."""
    # mục tiêu tổng quát nêu ích lợi chung; mục tiêu đo được là mục chính hoặc mục cụ thể đầu tiên
    ds = [re.sub(r"^(?:MT|mục tiêu)[^:.]{0,20}[:.]\s*", "", x, flags=re.I) for x in _ds_chu(muc_tieu)
          if not re.match(r"mục tiêu (?:chung|tổng quát)\b", x, re.I)]
    ds = [re.sub(r"^\(?\d{1,2}[.)]\s+", "", x) for x in ds if x.strip()]
    if thiet_ke not in _THIET_KE_CO_DICH or not ds or not ket_cuc:
        return []
    chu = _LOI_ICH_XA.sub("", ds[0])
    if re.search(r"thí điểm|khả thi|feasib|pilot", chu, re.I):
        return []
    chu = _DOI_TUONG.sub("", chu)
    da_khai = _chu(json.dumps([_bo_boi_canh(ket_cuc), _bo_boi_canh(ket_cuc_phu)], ensure_ascii=False, default=str))
    gop = bool(_BIEN_CO_GOP.search(da_khai))
    return [ten for ten, mau, ket in _KET_CUC_CUNG
            if not re.search(ket, da_khai, re.I) and not (gop and ten != "gãy xương") and _la_dich(chu, mau, ten)]


_SO = r"(\d+(?:[.,]\d+)?)"
_DAU_SO = (
    (">=", r"≥|>=|từ|ít nhất|tối thiểu|đủ|at least"),
    (">", r">|trên|lớn hơn|cao hơn|(?<!nhỏ )(?<!thấp )(?<!ít )hơn|over|older than"),
    ("<=", r"≤|<=|không quá|tối đa|at most"), ("<", r"<|dưới|nhỏ hơn|thấp hơn|ít hơn|under|younger than"),
)
_KHOANG = Tuple[float, bool, float, bool]  # cận dưới, lấy cận dưới, cận trên, lấy cận trên


def _khoang_cua(dieu_kien: Any) -> Optional[Tuple[str, _KHOANG]]:
    """(tên đại lượng, khoảng) khi CẢ câu chỉ là một điều kiện số («Tuổi ≥ 60», «trên 50 tuổi», «HbA1c < 7%»); còn chữ
    khác («trên 50 tuổi kèm suy thận») ⇒ None, vì câu đó không phủ hết người thoả điều kiện số."""
    s = re.sub(r"\s+", " ", _chu(dieu_kien)).strip(" .;").lower()
    # «người cao tuổi (≥ 60 tuổi)» ⇒ chỉ đọc phần trong ngoặc
    ngoac = re.fullmatch(r"(?:người (?:cao tuổi|lớn|trưởng thành)|trẻ em|trẻ)\s*\(([^()]+)\)", s)
    s = ngoac[1].strip() if ngoac else s
    s = re.sub(r"\byears? ?old\b|\byears?\b", "tuổi", re.sub(r"^(?:aged?)\s+", "tuổi ", s))
    s = re.sub(r"\s+(?:or|and) (?:older|above|over)$", " trở lên", s)
    s = re.sub(r"^(?:người bệnh|bệnh nhân|người tham gia|người|trẻ em|trẻ|bn)\s+", "", s)
    s = re.sub(r"^(?:có\s+)", "", s)
    if re.search(r"(?<!\d)[1-9]\d{0,2}\.\d{3}(?!\d)", s):  # «5.000» là năm nghìn hay 5,000? Không đoán
        return None
    so = lambda x: float(x.replace(",", "."))  # noqa: E731
    m = re.fullmatch(
        rf"(?:(.{{0,40}}?)\s*)(?:từ\s*)?{_SO}\s*(?:đến|tới|-|–|—)\s*{_SO}\s*([^\d,;()]{{0,20}})", s)
    if m:
        ten, don_vi, khoang = m[1], m[4], (so(m[2]), True, so(m[3]), True)
    else:
        m = re.fullmatch(rf"(.{{0,40}}?)\s*{_SO}\s*(tuổi|%|[^\d\s,;()]{{1,12}})?\s*(trở lên|trở xuống)?", s)
        if not m:
            return None
        dau, ten = "", m[1]
        for d, mau in _DAU_SO:
            k = re.search(rf"(?:^|\s|(?<=\w)(?=[<>≥≤]))(?:là\s+)?(?:{mau})$", ten)
            if k:
                dau, ten = d, re.sub(r"(?:^|\s)từ$", "", ten[:k.start()])
                break
        dau = {"trở lên": ">=", "trở xuống": "<="}.get(m[4] or "", dau)
        if not dau:
            return None
        v, don_vi, vo = so(m[2]), m[3] or "", float("inf")
        khoang = {">=": (v, True, vo, False), ">": (v, False, vo, False),
                  "<=": (-vo, False, v, True), "<": (-vo, False, v, False)}[dau]
    ten, don_vi = ten.strip(" :="), don_vi.strip()
    if don_vi == "tuổi" and ten in ("", "tuổi", "độ tuổi"):
        ten, don_vi = "tuổi", ""
    elif ten == "độ tuổi":
        ten = "tuổi"
    return (f"{ten}|{don_vi}", khoang) if ten else None


def _phu_het(ngoai: _KHOANG, trong: _KHOANG) -> bool:
    duoi = ngoai[0] < trong[0] or (ngoai[0] == trong[0] and (ngoai[1] or not trong[1]))
    tren = ngoai[2] > trong[2] or (ngoai[2] == trong[2] and (ngoai[3] or not trong[3]))
    return duoi and tren


def tieu_chi_choi_nhau(nhan: Any, loai: Any) -> List[str]:
    """Tiêu chí loại bỏ hết người đủ tiêu chí nhận — [] khi còn ai đó vào được nghiên cứu.

    Chỉ kết luận ở hai dạng chắc: một câu nằm nguyên ở cả hai danh sách; hoặc hai điều kiện số cùng đại lượng mà khoảng
    loại phủ hết khoảng nhận (nhận ≥ 60, loại > 50). Loại một phần của khoảng nhận (nhận ≥ 18, loại > 80) là bình
    thường. Tiêu chí nhận là «và» nên giao các khoảng; tiêu chí loại có thêm điều kiện khác thì bỏ qua."""
    def gon(x: str) -> str:
        return re.sub(r"\s+", " ", x).strip(" .;").casefold()

    nhan_ds = _ds_chu(nhan)
    # «trên 50 tuổi; có thai» là hai tiêu chí loại
    loai_ds = [y for x in _ds_chu(loai) for y in re.split(r"\s*;\s*", x) if y]
    ra = [f"«{x}» nằm ở cả tiêu chí nhận và tiêu chí loại" for x in loai_ds
          if len(gon(x)) >= 6 and gon(x) in {gon(y) for y in nhan_ds}]
    giao: Dict[str, Tuple[_KHOANG, List[str]]] = {}
    for x in nhan_ds:
        if re.search(r"\bhoặc\b", x, re.I):
            continue
        for ve in re.split(r"[;,](?!\d)|\s+và\s+", x):
            k = _khoang_cua(ve)
            if not k:
                continue
            cu, goc = giao.get(k[0], ((float("-inf"), False, float("inf"), False), []))
            a, b = cu, k[1]
            duoi = max((a[0], not a[1]), (b[0], not b[1]))
            tren = min((a[2], a[3]), (b[2], b[3]))
            giao[k[0]] = ((duoi[0], not duoi[1], tren[0], tren[1]), goc + [ve.strip()])
    for x in loai_ds:
        for ve in re.split(r"\s+hoặc\s+", x):
            k = _khoang_cua(ve)
            if k and k[0] in giao and _phu_het(k[1], giao[k[0]][0]) and not any(ve.strip() in y for y in ra):
                ra.append(f"loại «{ve.strip()}» phủ hết người thoả tiêu chí nhận «{'; '.join(giao[k[0]][1])}»")
    return ra


_NGAY_MOI_DON_VI = {"ngày": 1, "tuần": 7, "tháng": 30.4, "năm": 365.25, "day": 1, "week": 7, "month": 30.4,
                    "year": 365.25}
_DON_VI = r"(ngày|tuần|tháng|năm|day|week|month|year)s?\b"


def _do_dai(s: str) -> List[float]:
    """Mọi độ dài thời gian nêu trong câu, tính bằng ngày («12 tháng», «12-month»)."""
    return [float(m[1].replace(",", ".")) * _NGAY_MOI_DON_VI[m[2]]
            for m in re.finditer(rf"(?<![\d/]){_SO}[\s-]*{_DON_VI}(?!\s*\d)", s)]


def _so_ngay_thu(thoi_gian: Any) -> Optional[int]:
    """Số ngày từ mốc sớm nhất tới mốc muộn nhất nêu trong «thời gian nghiên cứu»; ít hơn hai mốc ⇒ None."""
    s = _chu(thoi_gian)
    # «tháng 1 đến tháng 3 năm 2027», «01-03/2027» ⇒ chép năm sang mốc đầu
    s = re.sub(r"tháng (\d{1,2})\s*(?:đến|tới|-|–|—)\s*tháng (\d{1,2})\s*(?:/|năm )\s*(\d{4})",
               r"\1/\3 – \2/\3", s, flags=re.I)
    s = re.sub(r"(?<![\d/.-])(\d{1,2})\s*[-–—]\s*(\d{1,2})/(\d{4})", r"\1/\3 – \2/\3", s)
    moc: List[Tuple[int, int, Optional[int]]] = []
    for m in re.finditer(r"(?<!\d)(\d{4})-(\d{1,2})(?:-(\d{1,2}))?(?!\d)", s):
        moc.append((int(m[1]), int(m[2]), int(m[3]) if m[3] else None))
    for m in re.finditer(r"(?<![\d/])(?:(\d{1,2})/)?(\d{1,2})/(\d{4})(?!\d)", s):
        moc.append((int(m[3]), int(m[2]), int(m[1]) if m[1] else None))
    moc = [x for x in moc if 1 <= x[1] <= 12 and 1900 < x[0] < 2200]
    if len(moc) < 2:
        return None
    dau = min(moc, key=lambda x: (x[0], x[1], x[2] or 1))
    cuoi = max(moc, key=lambda x: (x[0], x[1], x[2] or 31))  # chỉ ghi tháng ⇒ tính tới cuối tháng, có lợi cho đề tài
    return round((cuoi[0] - dau[0]) * 365.25 + (cuoi[1] - dau[1]) * 30.44 + (cuoi[2] or 31) - (dau[2] or 1))


def theo_doi_dai_hon_thoi_gian_thu(thiet_ke: str, mo_ta_thiet_ke: Any, thoi_gian: Any, thoi_diem: Any) -> Optional[str]:
    """Thời điểm đo kết cục chính dài hơn cả thời gian nghiên cứu — chỉ với thiết kế TIẾN CỨU (thử nghiệm, hoặc thuần
    tập tự ghi là tiến cứu). Hồi cứu trích hồ sơ 2 tháng cho 12 tháng theo dõi là hợp lệ nên không xét."""
    chu, tg, td = _chu(mo_ta_thiet_ke).lower(), _chu(thoi_gian).lower()[:500], _chu(thoi_diem).lower()[:500]
    tien_cuu = "tiến cứu" in chu or "prospective" in chu
    if thiet_ke != "rct" and not (thiet_ke == "cohort" and tien_cuu):
        return None
    if re.search(r"hồi cứu|retrospective|thứ cấp|secondary|dữ liệu (?:sẵn có|có sẵn)", chu):
        return None
    # ô thời gian tách riêng tuyển bệnh với theo dõi ⇒ hai mốc lịch không phải cả nghiên cứu
    if re.search(r"tuyển|thu nhận|theo dõi|kết thúc|phân tích|giai đoạn|đợt|recruit|enrol|follow|phase", tg):
        return None
    # thời điểm tính theo thai kỳ, tuổi của trẻ hay thang nguy cơ nhiều năm ⇒ không phải độ dài theo dõi
    if re.search(r"thai|sinh|trẻ|tuổi|ascvd|frax|score", td):
        return None
    lich, dai = _so_ngay_thu(tg), _do_dai(tg)
    thu = round(max([*dai, *([lich] if lich is not None else [])])) if dai or lich is not None else None
    # «12 tháng tuổi» là tuổi; «nguy cơ tim mạch 10 năm», «điểm FRAX 10 năm» là tên thang; «6 tháng trước» là quá khứ
    td = re.sub(rf"{_SO}\s*(?:tuần|tháng|năm|ngày)\s*(?:tuổi|trước|gần nhất|qua)", " ", td)
    td = re.sub(rf"(?:nguy cơ|điểm|trung bình)[^,;.()]{{0,40}}?{_SO}\s*(?:tháng|năm)", " ", td)
    if thu is None:
        return None
    can = _do_dai(td)
    can += [float(m[2].replace(",", ".")) * _NGAY_MOI_DON_VI[m[1]]
            for m in re.finditer(rf"\b(ngày|tuần|tháng|năm)\s+(?:thứ\s+)?{_SO}(?![\d/])", td)
            if float(m[2].replace(",", ".")) < 130]  # «năm 2027» là lịch, không phải thời gian theo dõi
    if not can or max(can) <= thu + 7:
        return None
    return (f"kết cục chính đo tới «{str(thoi_diem)[:50]}» (khoảng {max(can):.0f} ngày) nhưng thời gian nghiên cứu "
            f"«{str(thoi_gian)[:60]}» chỉ khoảng {thu} ngày")


def evaluate_g1_quality(
    *,
    design: Mapping[str, Any],
    artifact_texts: Mapping[str, str],
    artifact_paths: Mapping[str, Path],
    g0_checkpoint: Mapping[str, Any],
    meta: Mapping[str, Any],
    evidence_identifiers: Mapping[str, Sequence[str]],
    guardrail_passed: bool = True,
    g0_song: Optional[Mapping[str, Any]] = None,
) -> Dict[str, Any]:
    """Đánh giá G1 theo tiêu chí máy và xác nhận người thật.

    `g0_song` = kết quả cong_song.trang_thai_song("G0", …) — nơi gọi trong sản xuất (run_g1_auto, evaluate_study)
    LUÔN truyền để G1-AUTO-01 dựa trên G0 CHẤM SỐNG; vắng thì đọc trạng thái lưu (chỉ dùng cho kiểm thử trực tiếp)."""
    artifact_texts = {k: PC.chu_sach(v) for k, v in artifact_texts.items()}
    automatic: List[Dict[str, str]] = []
    human: List[Dict[str, str]] = []

    automatic.append(_criterion(
        "G1-AUTO-00",
        "Guardrail liêm chính G1 sạch",
        "PASS" if guardrail_passed else "BLOCK",
        f"guardrail_passed={guardrail_passed}",
        "Sửa mọi lỗi PII, vượt cổng, nguồn hoặc disclaimer trước khi tiếp tục.",
    ))

    # VÁ 04/10/2026 (soát từng cổng, G0-01 + G1-04 / CHUNG-A): bản cũ tin `quality_gate.status` LƯU SẴN của G0 (C1a:
    # lưu PASS 02/09, chấm sống DRAFT vì study_meta sửa 04/10) và — với checkpoint G0 kiểu cũ không có
    # quality_contract_version — bỏ qua cả trạng thái lồng bên trong, cho PASS chỉ vì guardrail sạch.
    g0_guard = g0_checkpoint.get("guardrail")
    g0_present = bool(g0_checkpoint)
    g0_quality = g0_checkpoint.get("quality_gate")
    g0_quality_status = (
        str(g0_quality.get("status") or "")
        if isinstance(g0_quality, Mapping)
        else ""
    )
    legacy_g0_ok = bool(
        isinstance(g0_guard, Mapping) and g0_guard.get("passed") is True
    )
    if isinstance(g0_song, Mapping) and g0_song.get("nguon") in (CS.NGUON_SONG, CS.NGUON_LOI):
        muc = g0_song.get("muc")
        luu_khac = (f"; bản LƯU={g0_song.get('trang_thai_luu')}"
                    if g0_song.get("trang_thai_luu") and g0_song.get("trang_thai_luu") != g0_song.get("status")
                    else "")
        if muc == "PASS":
            g0_status, g0_evidence = "PASS", f"G0 chấm sống={g0_song.get('status')}"
        elif muc == "BLOCKED":
            g0_status, g0_evidence = "BLOCK", f"G0 chấm sống=BLOCKED{luu_khac}"
        elif muc == CS.KHONG_DO_DUOC:
            g0_status, g0_evidence = "REVIEW", f"G0 KHÔNG ĐO ĐƯỢC ({g0_song.get('ly_do')}) — không phải «đạt»{luu_khac}"
        else:
            g0_status = "REVIEW"
            g0_evidence = f"G0 chấm sống={g0_song.get('status')} — câu hỏi nghiên cứu chưa được chốt{luu_khac}"
    elif not g0_present:
        g0_status = "REVIEW"
        g0_evidence = "Chưa có G0; chỉ được tạo dự thảo G1 độc lập"
    elif g0_quality_status == "PASS_G0_CONFIRMED":
        g0_status = "PASS"
        g0_evidence = "G0 quality_gate=PASS_G0_CONFIRMED (bản lưu — nơi gọi chưa chấm sống)"
    elif g0_quality_status == "BLOCKED":
        g0_status = "BLOCK"
        g0_evidence = "G0 quality contract đang BLOCKED"
    elif g0_quality_status:
        g0_status = "REVIEW"
        g0_evidence = (
            f"G0 quality_gate={g0_quality_status}; "
            "chưa có xác nhận câu hỏi nghiên cứu"
        )
    elif legacy_g0_ok:
        g0_status = "REVIEW"
        g0_evidence = "G0 kiểu cũ (guardrail sạch nhưng chưa có hợp đồng chất lượng) — chạy lại G0 để chấm"
    else:
        g0_status = "BLOCK"
        g0_evidence = "Có checkpoint G0 nhưng guardrail chưa đạt"
    automatic.append(_criterion(
        "G1-AUTO-01",
        "Tiền đề G0 có checkpoint và guardrail sạch",
        g0_status,
        g0_evidence,
        "Hoàn thiện G0 trước khi xác nhận G1.",
    ))

    internal = str(design.get("internal_code") or "")
    canonical_ok = internal in _REPORTING_TOKENS
    automatic.append(_criterion(
        "G1-AUTO-02",
        "Mã thiết kế thuộc vocabulary canonical",
        "PASS" if canonical_ok else "BLOCK",
        f"internal_code={internal!r}",
        "Chọn một mã thiết kế canonical được hệ hỗ trợ.",
    ))

    # VÁ 04/10/2026 (soát từng cổng): bác sĩ GHIM thiết kế ngoài 8 mã chuỗi hỗ trợ ⇒ run_g1_auto từng lặng lẽ dùng thiết
    # kế suy luận thay cho lựa chọn tường minh của bác sĩ. Nay G1 ghi `design.pin_bi_tu_choi` và cổng CHẶN tới khi PI
    # chọn lại.
    pin_tu_choi = str(design.get("pin_bi_tu_choi") or "").strip()
    automatic.append(_criterion(
        "G1-AUTO-02c",
        "Thiết kế bác sĩ đã ghim được chuỗi G0–G10 hỗ trợ (không bị thay bằng suy luận)",
        "BLOCK" if pin_tu_choi else "PASS",
        (f"pin «{pin_tu_choi}» ngoài 8 mã hỗ trợ; G1 đang dùng thiết kế suy luận «{internal}»"
         if pin_tu_choi else "không có pin bị từ chối"),
        "PI ghim lại gate_params.G1.design (hoặc study_meta.design_code kèm design_code_nguon=\"PI\") bằng một trong "
        "rct/cohort/case_control/cross_sectional/diagnostic/sr_ma/"
        "prediction/qualitative có chủ ý, hoặc dùng agent chuyên trách cho thiết kế này (vd quasi-experimental → "
        "TREND, cải tiến chất lượng → SQUIRE 2.0, ca lâm sàng → CARE). Thiết kế HỖN HỢP định lượng–định tính: ghim "
        "mã của cấu phần định lượng và khai cấu phần định tính + kế hoạch tích hợp ở gate_params.G1.mixed_methods "
        "(kiểm bằng tools/hon_hop.py, báo cáo GRAMMS). Biến thể thiết kế ngoài 8 mã (stepped-wedge, N-of-1, tổng quan "
        "phạm vi/ô, phân tích gộp mạng lưới, chuỗi thời gian ngắt quãng, trước–sau, giả thực nghiệm, một nhánh, chuỗi "
        "ca, ngẫu nhiên Mendel): ghim MÃ CHUỖI của biến thể và khai gate_params.G1.bien_the_thiet_ke (sổ + kiểm: "
        "tools/bien_the_thiet_ke.py --danh-sach)" + (
            f" — pin «{pin_tu_choi}» là biến thể «{_BT.goi_y_tu_pin(pin_tu_choi)[0]}»: ghim «"
            f"{_BT.goi_y_tu_pin(pin_tu_choi)[1]}» và khai bien_the_thiet_ke.ma = "
            f"«{_BT.goi_y_tu_pin(pin_tu_choi)[0]}»" if pin_tu_choi and _BT.goi_y_tu_pin(pin_tu_choi) else "") + ".",
    ))

    # THÊM 17/11/2026: đề tài HỖN HỢP chạy chuỗi trên mã của cấu phần định lượng; khối gate_params.G1.mixed_methods
    # phải đủ mục GRAMMS (lý do, thiết kế + ưu tiên, cấu phần định tính, tích hợp) — thiếu thì đề cương nộp không
    # mô tả được cấu phần định tính.
    if _HH.khoi(meta):
        loi_hh = _HH.kiem(meta)
        automatic.append(_criterion(
            "G1-AUTO-02e",
            "Thiết kế hỗn hợp khai đủ cấu phần định tính và kế hoạch tích hợp (GRAMMS)",
            "BLOCK" if loi_hh else "PASS",
            "; ".join(loi_hh) if loi_hh else
            f"mixed_methods.thiet_ke={_HH.khoi(meta).get('thiet_ke')!r}, cấu phần định lượng «{internal}»",
            "Bổ sung gate_params.G1.mixed_methods theo docstring tools/hon_hop.py (thiet_ke, ly_do, uu_tien, "
            "cau_phan_dinh_tinh, tich_hop).",
        ))

    # THÊM 01/12/2026: BIẾN THỂ THIẾT KẾ ngoài 8 mã chạy chuỗi trên mã chuỗi gần nhất; khối gate_params.G1.
    # bien_the_thiet_ke phải đủ yếu tố bắt buộc của biến thể (chuẩn báo cáo riêng, cỡ mẫu riêng) và khớp mã chuỗi —
    # thiếu thì SAP §18 và đề cương không mô tả được thiết kế thật của đề tài.
    if _BT.khoi(meta):
        loi_bt = _BT.kiem(meta, internal)
        automatic.append(_criterion(
            "G1-AUTO-02f",
            "Biến thể thiết kế ngoài 8 mã khai đủ yếu tố bắt buộc và khớp mã chuỗi",
            "BLOCK" if loi_bt else "PASS",
            "; ".join(loi_bt) if loi_bt else
            f"bien_the_thiet_ke.ma={_BT.khoi(meta).get('ma')!r} trên mã chuỗi «{internal}»; chuẩn báo cáo riêng: "
            + (", ".join(_BT.chuan_bao_cao(meta)) or "theo mã chuỗi"),
            "Bổ sung gate_params.G1.bien_the_thiet_ke theo sổ tools/bien_the_thiet_ke.py (ma, ly_do, các yếu tố của "
            "biến thể, co_mau khi biến thể có cỡ mẫu riêng); kiểm: python3 tools/bien_the_thiet_ke.py --study <mã>.",
        ))

    # VÁ 04/10/2026 (soát từng cổng, G1-06): thiết kế cuối phải hợp với loại câu hỏi bác sĩ đã chốt ở G0 — bản cũ
    # bỏ qua G0 nên đề tài phân tích yếu tố liên quan bị dựng thành RCT mà không ai báo.
    gp_all = meta.get("gate_params") if isinstance(meta.get("gate_params"), Mapping) else {}
    g0_meta = gp_all.get("G0") if isinstance(gp_all.get("G0"), Mapping) else {}
    qt_g0 = S.chuan_hoa_question_type(g0_meta.get("question_type"))
    hop_le = thiet_ke_hop_le_theo_cau_hoi(qt_g0)
    # VÁ 14/11/2026 (K1, giả lập đề tài RCT): lệch giữa loại câu hỏi PI ĐÃ CHỐT ở G0 và thiết kế G1 mà PI CHƯA ghim
    # ⇒ BLOCK (trước chỉ REVIEW: câu hỏi điều trị bị từ khoá «tỷ lệ» dựng thành cắt ngang vẫn đi tiếp G2–G4 với N theo
    # độ chính xác và SAP cắt ngang). Thiết kế đó là SUY LUẬN của máy, không phải quyết định của ai. PI đã ghim đúng
    # thiết kế đang dùng ⇒ vẫn REVIEW (quyết định tường minh, PI giải trình nếu cố ý). Không hạ cấp quyết định đã chốt:
    # G1-HUMAN-01 chỉ PASS khi pin khớp thiết kế, nên một G1 từng được xác nhận luôn rơi vào nhánh «đã ghim».
    # 15/11/2026 (bác sĩ chọn «ghim cần dấu người», thẩm định #277): chỉ ghim CÓ DẤU NGƯỜI mới là «PI đã ghim» —
    # `design_code` cấp cao do run_g2_auto gieo (thiết kế máy suy) từng hạ BLOCK này xuống REVIEW không ai xác nhận.
    ghim_02d, ghim_02d_co_dau = S.ghim_thiet_ke(meta)
    pi_da_ghim = ghim_02d_co_dau and _present(ghim_02d) and S.ma_thiet_ke_chuoi(str(ghim_02d)) == internal
    if not hop_le:
        tk_status = "PASS"
        tk_evidence = "G0 chưa khai loại câu hỏi — không đối chiếu được (G1-AUTO-01 đã giữ G1 chờ G0 chốt)"
    elif internal in hop_le and qt_g0 == "economic" and not _present(
            (gp_all.get("G1") if isinstance(gp_all.get("G1"), Mapping) else {}).get("economic_evaluation")):
        # M3 08/12/2026: câu hỏi KINH TẾ Y TẾ chỉ được trả lời khi G1 khai cấu phần đánh giá kinh tế — không có khối
        # này thì SAP §16 không sinh (run_g4_auto), G6 không có ICER/CEAC: thiết kế đúng nhóm vẫn chưa hợp câu hỏi.
        tk_status = "REVIEW"
        tk_evidence = (f"thiết kế «{internal}» hợp nhóm của loại câu hỏi G0 «economic» nhưng G1 CHƯA khai "
                       "gate_params.G1.economic_evaluation — câu hỏi kinh tế chưa có cấu phần trả lời (CHEERS 2022)")
    elif internal in hop_le:
        tk_status, tk_evidence = "PASS", f"thiết kế «{internal}» hợp với loại câu hỏi G0 «{qt_g0}»"
    elif pi_da_ghim:
        tk_status = "REVIEW"
        tk_evidence = (f"thiết kế «{internal}» (PI đã ghim) không thuộc nhóm thiết kế của loại câu hỏi G0 «{qt_g0}» "
                       f"({', '.join(sorted(hop_le))}) — PI giải trình nếu cố ý")
    else:
        tk_status = "BLOCK"
        tk_evidence = (f"thiết kế «{internal}» do MÁY suy (PI chưa ghim) trái loại câu hỏi PI đã chốt ở G0 «{qt_g0}» "
                       f"({', '.join(sorted(hop_le))})")
    automatic.append(_criterion(
        "G1-AUTO-02d",
        "Thiết kế hợp với loại câu hỏi đã chốt ở G0",
        tk_status,
        tk_evidence,
        "Chạy lại G1 để suy lại theo loại câu hỏi G0; hoặc PI sửa question_type ở G0, hoặc ghim gate_params.G1.design "
        "(hoặc study_meta.design_code kèm design_code_nguon=\"PI\") — PI giải trình nếu cố ý chọn thiết kế ngoài nhóm. "
        "Câu hỏi kinh tế y tế: khai gate_params.G1.economic_evaluation (CHEERS 2022).",
    ))

    annex2 = A2X.evaluate(meta, internal, "G1")
    annex2_issues = annex2["errors"] + annex2["missing"]
    # VÁ 04/10/2026 (soát từng cổng, G1-11 / QĐ-15 — mặc định an toàn chờ bác sĩ duyệt qua PR): RCT mà PI CHƯA KHAI
    # annex2.applicable từng được coi là «không áp dụng» và PASS im lặng. Nay phải khai tường minh (true/false).
    annex2_status = {"BLOCK": "BLOCK", "NEEDS_DECLARATION": "REVIEW"}.get(annex2["status"], "PASS")
    automatic.append(_criterion(
        "G1-AUTO-02b",
        f"{A2X.VERSION}: thiết kế phương pháp mới đủ fitness-for-purpose và giám sát",
        annex2_status,
        (
            "; ".join(annex2_issues)
            if annex2_issues
            else ("RCT chưa khai gate_params.G1.annex2.applicable (true/false) — không suy «không áp dụng»"
                  if annex2["status"] == "NEEDS_DECLARATION"
                  else f"status={annex2['status']}; methods={','.join(annex2['methods']) or 'không áp dụng'}")
        ),
        "Điền study_meta.gate_params.G1.annex2 (RCT: applicable=true kèm methodologies, hoặc applicable=false); "
        "không mở G1 khi thiếu.",
    ))

    reporting = str(design.get("reporting_standard") or "")
    expected_tokens = _REPORTING_TOKENS.get(internal, ())
    # 11/12/2026 (YC-06): biến thể THAY chuẩn chính (tổng quan phạm vi ⇒ PRISMA-ScR 2018) — đòi đúng chuẩn của biến thể
    _chuan_bt = S.chuan_chinh_theo_bien_the(internal, gp_all.get("G1") if isinstance(gp_all.get("G1"), Mapping) else {})
    if _chuan_bt:
        expected_tokens = (_chuan_bt,)
    reporting_ok = bool(expected_tokens) and all(
        token.casefold() in reporting.casefold() for token in expected_tokens
    )
    official = S.reporting_standards_for(internal).get("primary", "")
    automatic.append(_criterion(
        "G1-AUTO-03",
        "Chuẩn báo cáo khớp thiết kế",
        "PASS" if reporting_ok else "BLOCK",
        f"đã chọn={reporting!r}; canon={official!r}",
        "Sửa reporting map theo skill_standards.py.",
    ))

    protocol = str(design.get("protocol_standard") or "")
    protocol_tokens = _PROTOCOL_TOKENS.get(internal, ())
    official_protocol = S.reporting_standards_for(internal).get("protocol", "")
    if protocol_tokens:
        protocol_ok = all(
            token.casefold() in protocol.casefold()
            for token in protocol_tokens
        )
    else:
        protocol_ok = bool(protocol) and protocol.casefold() == official_protocol.casefold()
    automatic.append(_criterion(
        "G1-AUTO-03b",
        "Chuẩn đề cương/protocol khớp thiết kế",
        "PASS" if protocol_ok else "BLOCK",
        f"đã chọn={protocol!r}; canon={official_protocol!r}",
        "Gắn chuẩn protocol riêng; không dùng checklist báo cáo kết quả thay thế.",
    ))

    ambiguous = bool(design.get("ambiguous"))
    # 15/11/2026 (thẩm định #277): thiết kế lấy từ ô ghim CHƯA có dấu PI (run_g1_auto._apply_ghim_chua_co_dau) — nói rõ
    # để PI biết vì sao cờ mơ hồ chưa gỡ dù study_meta.design_code đã có giá trị.
    ghim_chua_dau = str(design.get("ghim_chua_co_dau_pi") or "").strip()
    # 23/12/2026: nêu gợi ý máy suy từ kiểu đặt tên và loại hình ngoài chuỗi ngay ở bằng chứng để PI chốt nhanh.
    goi_y = design.get("goi_y_tu_ten") if isinstance(design.get("goi_y_tu_ten"), Mapping) else {}
    ngoai = design.get("ngoai_chuoi") if isinstance(design.get("ngoai_chuoi"), Mapping) else {}
    automatic.append(_criterion(
        "G1-AUTO-04",
        "Thiết kế không còn suy luận mơ hồ",
        "REVIEW" if ambiguous else "PASS",
        ("ambiguous=true" if ambiguous else "ambiguous=false")
        + (f"; study_meta.design_code=«{ghim_chua_dau}» chưa có dấu PI" if ghim_chua_dau and ambiguous else "")
        + (f"; máy đề xuất «{design.get('internal_code')}» từ kiểu đặt tên ({goi_y.get('ly_do')})"
           if goi_y and ambiguous else "")
        + (f"; loại hình ngoài chuỗi G0–G10: {ngoai.get('ten')} — chuẩn {ngoai.get('chuan')}" if ngoai else ""),
        "PI/methodologist phải pin thiết kế sau khi đọc lại khoảng trống"
        + (" (ghi gate_params.G1.design, hoặc design_confirmed=true, hoặc design_code_nguon=\"PI\")."
           if ghim_chua_dau and ambiguous else ".")
        + (f" Đề tài thuộc loại hình ngoài chuỗi: {ngoai.get('huong')}." if ngoai else ""),
    ))

    # «[Đã pin bởi bác sĩ — …]» (run_g1_auto._apply_design_pin) là nội dung HỢP LỆ của alternative_1/2 —
    # hợp đồng chung cố ý không khớp nó (không có quy tắc «ngoặc chung»), nên thiết kế đã pin vẫn PASS ở đây.
    primary_present = _filled(design.get("primary"))
    alternatives_complete = all(
        _filled(design.get(key))
        for key in ("alternative_1", "alternative_2")
    )
    rationale_present = _filled(design.get("rationale"))
    draft_rationale_present = bool(str(design.get("rationale") or "").strip())
    # SỬA 2026-07-31 (audit tautology vòng 2 — reverse-tautology CRITICAL):
    # ngưỡng >=7 hardcode cho MỌI thiết kế, nhưng run_g1_auto.py::
    # BIAS_CONTROLS["qualitative"] CHỦ Ý chỉ có 5 mục (4 miền trustworthiness
    # Lincoln & Guba — Credibility/Transferability/Dependability/
    # Confirmability — cộng Reporting bias; định tính KHÔNG dùng khung bias
    # định lượng, đã ghi chú tại nơi định nghĩa 2026-07-19) — khiến MỌI đề
    # tài định tính hợp lệ bị BLOCK cứng (main() coi BLOCKED là SystemExit
    # thật, không chỉ REVIEW). Xác nhận thực nghiệm: cả infer_study_design()
    # và _apply_design_pin() (2 đường sản xuất thật gán internal_code=
    # "qualitative") đều trả bias_controls dài 5 — một đề tài định tính ĐÃ
    # ĐIỀN ĐẦY ĐỦ mọi trường G1-HUMAN-01..08 vẫn BLOCK chỉ vì mục này.
    _MIN_BIAS_CONTROLS_BY_DESIGN = {"qualitative": 5}
    _DEFAULT_MIN_BIAS_CONTROLS = 7
    bias_controls = design.get("bias_controls")
    _min_bias = _MIN_BIAS_CONTROLS_BY_DESIGN.get(internal, _DEFAULT_MIN_BIAS_CONTROLS)
    bias_ok = isinstance(bias_controls, (list, tuple)) and len(bias_controls) >= _min_bias
    if (
        not alternatives_complete
        or not bias_ok
        or (ambiguous and not draft_rationale_present)
    ):
        design_comparison_status = "BLOCK"
    elif ambiguous:
        design_comparison_status = "REVIEW"
    elif not primary_present or not rationale_present:
        design_comparison_status = "BLOCK"
    else:
        design_comparison_status = "PASS"
    automatic.append(_criterion(
        "G1-AUTO-04b",
        "So sánh ít nhất ba phương án và kiểm soát đủ nhóm sai lệch/"
        "trustworthiness theo thiết kế",
        design_comparison_status,
        f"primary_present={primary_present}; "
        f"alternatives_complete={alternatives_complete}; "
        f"rationale_present={rationale_present}; "
        f"bias_controls={len(bias_controls) if isinstance(bias_controls, (list, tuple)) else 0}",
        (
            "PI/methodologist chọn một phương án chính từ bảng so sánh."
            if design_comparison_status == "REVIEW"
            else "Bổ sung 3 phương án, lý do chọn/loại và đủ 7 nhóm sai lệch."
        ),
    ))

    a2_text = artifact_texts.get("A2", "")
    method_conflicts: List[str] = []
    conflict_patterns = {
        "case_control": (
            "Phân tích chính: Cox regression",
            "Kaplan-Meier + Cox",
        ),
        "diagnostic": (
            "Calibration: Hosmer-Lemeshow; DCA",
            "EPP ≥ 10",
        ),
        "sr_ma": (
            "DerSimonian-Laird) nếu I²",
            "Fixed-effects nếu I² <",
        ),
        # THÊM 2026-07-30 (audit toàn diện G0-G10, G1-F3 — HIGH): dict này
        # trước đây chỉ có 4/8 mã thiết kế — HOÀN TOÀN THIẾU 'prediction',
        # đúng thiết kế mà chính g1_design_blocks.py (docstring) ghi nhận có
        # lịch sử rơi vào khuôn sr_ma nhiều lần (2026-07-17, 2026-07-21,
        # xem nhánh `elif internal == "prediction"` ở run_g1_auto.py — thêm
        # RIÊNG đúng vì trước đó rơi vào else viết cho sr_ma). Hai cụm dưới
        # xác nhận CHỈ xuất hiện trong nhánh sap_analysis_note của sr_ma
        # (run_g1_auto.py, không xuất hiện ở bất kỳ nhánh thiết kế nào khác) —
        # nếu SAP §4 của một đề tài 'prediction' chứa các cụm này, đó là dấu
        # hiệu khuôn sr_ma đã rò vào thay vì khuôn tiên lượng riêng.
        "prediction": (
            "Hartung-Knapp",
            "funnel plot/Egger",
        ),
        "qualitative": (
            "α: 0.05 (hai đuôi)",
            "Power: [CẦN]%",
            "Mô hình: ☐ Logistic",
        ),
    }
    for pattern in conflict_patterns.get(internal, ()):
        if pattern.casefold() in a2_text.casefold():
            method_conflicts.append(pattern)
    # 23/11/2026: bệnh–chứng — kiểu ghép chưa chốt hoặc phương pháp trái kiểu ghép cũng là «khuôn phân tích mâu thuẫn
    # với thiết kế» (gộp vào G1-AUTO-04c, không mở mã mới, để phân công trách nhiệm cổng giữ một chủ).
    ghep_tt, ghep_bc, ghep_hd = _kiem_kieu_ghep(internal, _g1_meta(meta), a2_text)
    automatic.append(_criterion(
        "G1-AUTO-04c",
        "SAP không chứa khuôn phân tích mâu thuẫn với thiết kế",
        "BLOCK" if method_conflicts or ghep_tt == "BLOCK" else "PASS",
        "; ".join(x for x in (
            f"mâu thuẫn={', '.join(method_conflicts)}"
            if method_conflicts
            else f"không phát hiện khuôn sai cho {internal}",
            ghep_bc,
        ) if x),
        " ".join(x for x in ("Sinh lại A2 bằng template theo đúng thiết kế; không vá một khuôn RCT cho mọi loại.",
                             ghep_hd if ghep_tt == "BLOCK" else "") if x),
    ))

    # LƯU Ý PHẠM VI (audit tautology vòng 2, 2026-07-31): mọi tiêu đề mục
    # trong _REQUIRED_SECTIONS và dòng disclaimer đều được các hàm sinh
    # artifact (build_protocol_core()/build_supporting_artifacts()) in CỨNG
    # VÔ ĐIỀU KIỆN — đã xác nhận thực nghiệm với meta RỖNG HOÀN TOÀN (mọi
    # trường bác sĩ điền tự do rơi về placeholder "[CẦN...]") vẫn PASS 5/5.
    # Tiêu chí này kiểm CẤU TRÚC (đủ mục/đủ disclaimer), không thẩm định nội
    # dung khoa học có đúng/đủ cho đề tài cụ thể hay không — module tự khai
    # đúng phạm vi này trong scope_statement; việc thẩm định nội dung thuộc
    # G1-HUMAN-01..08 (đọc gate_params.G1 thật). Không có ground truth máy
    # đọc được khác để thẩm định câu trả lời tự do dưới mỗi tiêu đề.
    artifact_failures: List[str] = []
    for key in REQUIRED_ARTIFACT_KEYS:
        path = artifact_paths.get(key)
        text = artifact_texts.get(key, "")
        if not path or not Path(path).exists() or not text.strip():
            artifact_failures.append(f"{key}: thiếu file/nội dung")
            continue
        missing_sections = [
            section for section in _REQUIRED_SECTIONS[key]
            if section.casefold() not in text.casefold()
        ]
        if missing_sections:
            artifact_failures.append(f"{key}: thiếu {', '.join(missing_sections)}")
        if "cần bác sĩ kiểm chứng" not in text.casefold():
            artifact_failures.append(f"{key}: thiếu disclaimer")
    automatic.append(_criterion(
        "G1-AUTO-05",
        "Đủ bộ A1b/A2/A2b/A13/A13b và các phần bắt buộc",
        "BLOCK" if artifact_failures else "PASS",
        "; ".join(artifact_failures) if artifact_failures else "5/5 artifact có mặt và qua kiểm cấu trúc",
        "Sinh lại hoặc sửa artifact G1 bị thiếu.",
    ))

    # VÁ 04/10/2026 (soát từng cổng, G1-02): đếm ô trống THUỘC PHẠM VI G1 trong đề cương lõi (PHẦN 0 của A2).
    o_g1 = o_trong_pham_vi_g1(artifact_texts.get("A2", ""))
    # 10/10/2026: chỉ còn dòng thuộc quyết định PI ⇒ bằng chứng mở đầu «CHỜ NGƯỜI (…)» để bảng trách nhiệm hội đồng xếp
    # «chờ người» (trạng thái tiêu chí KHÔNG đổi — vẫn REVIEW).
    chi_cua_pi = bool(o_g1) and all(dong_cua_pi_g1(x) for x in o_g1)
    automatic.append(_criterion(
        "G1-AUTO-07",
        "Đề cương lõi không còn ô trống thuộc phạm vi G1 (dòng hoãn cho cổng sau được bỏ qua)",
        "REVIEW" if o_g1 else "PASS",
        (("CHỜ NGƯỜI (PI — G1-HUMAN-01/03): " if chi_cua_pi else "")
         + f"{len(o_g1)} dòng còn trống: " + " | ".join(x.replace("|", "/") for x in o_g1[:4])
         + (" …" if len(o_g1) > 4 else "")) if o_g1 else "mọi dòng thuộc G1 của PHẦN 0 đã có nội dung",
        "Điền các khoá tương ứng ở study_meta.gate_params.G1 (team_roles, background_problem, evidence_summary, "
        "knowledge_gap, benefit_risk_rationale, study_schema_timeline, intervention_dose_adherence, "
        "stopping_rescue_rules, critical_to_quality, monitoring_plan và khoá theo thiết kế) rồi chạy lại G1; "
        "«N/A — <lý do>» là câu trả lời hợp lệ. KHÔNG sửa tay A2 (bị ghi đè khi chạy lại).",
    ))

    identifiers = list(evidence_identifiers.get("pmids") or []) + list(
        evidence_identifiers.get("dois") or []
    )
    ledger_text = artifact_texts.get("A2b", "")
    ledger_traceable = any(
        str(identifier).casefold() in ledger_text.casefold()
        for identifier in identifiers
    )
    automatic.append(_criterion(
        "G1-AUTO-06",
        # SỬA 2026-07-30 (audit toàn diện G0-G10, G1-F6): nhãn CŨ "có ít nhất
        # một định danh truy nguyên" dễ đọc nhầm là định danh đã được XÁC
        # MINH tồn tại thật — hàm này chỉ so khớp CHUỖI PMID/DOI xuất hiện
        # case-insensitive trong text Evidence Ledger, KHÔNG gọi PubMed/
        # Crossref. Xác minh tồn tại thật thuộc cổng A12 (kiem-chung-trich-dan),
        # không phải G1 (G1 chạy thường xuyên, không có rate-limit/cache
        # mạng như A12 — quyết định phạm vi, không thêm gọi mạng ở đây).
        "Có định danh PMID/DOI khớp chuỗi trong Evidence Ledger (CHƯA xác "
        "minh qua PubMed/Crossref — việc đó thuộc cổng A12 kiem-chung-trich-dan)",
        "PASS" if identifiers and ledger_traceable else "REVIEW",
        (
            f"{len(identifiers)} PMID/DOI được thu, ledger_traceable={ledger_traceable} "
            "(khớp CHUỖI, KHÔNG gọi PubMed để xác minh tồn tại)"
        ),
        "Bổ sung Evidence Ledger có PMID/DOI thật; không bịa nguồn.",
    ))

    # 03/12/2026 (CAPA-20261203-01 của BTM): sổ rủi ro 9 dòng chỉ có rủi ro TRIỂN KHAI, thiếu hẳn khâu phân tích số liệu
    # và khâu khống chế sai lệch, vẫn PASS_G1_CONFIRMED và được khoá — cổng chỉ chấm HÌNH THỨC sổ (G1-AUTO-05: đủ các
    # phần). Nay chấm ĐỘ PHỦ: sổ đã khai phải có ≥ 1 rủi ro của mỗi khâu trong `so_rui_ro.KHAU_BAT_BUOC_G1`, cùng bộ
    # nhận diện với TN-QC-10 của ma trận 8 nguyên tắc. Sổ chưa khai (A13b là KHUÔN MẶC ĐỊNH) ⇒ chưa chứng minh được ⇒
    # REVIEW, không bao giờ PASS (ICH E6(R3) 2025: nhận diện rủi ro là bước bắt buộc).
    so_rr = _g1_meta(meta).get("risk_register")
    co_so = isinstance(so_rr, list) and any(isinstance(r, Mapping) for r in so_rr)
    khau_thieu = RR.khau_g1_con_thieu(so_rr) if co_so else list(RR.KHAU_BAT_BUOC_G1)
    if not co_so:
        bc_rr = ("gate_params.G1.risk_register chưa khai — A13b đang là KHUÔN MẶC ĐỊNH, chưa chứng minh được sổ rủi ro "
                 "phủ khâu " + ", ".join(f"«{RR.ten_khau(k)}»" for k in khau_thieu))
    elif khau_thieu:
        bc_rr = (f"sổ rủi ro ({len(so_rr)} dòng) chưa có rủi ro nào của khâu "
                 + ", ".join(f"«{RR.ten_khau(k)}»" for k in khau_thieu))
    else:
        bc_rr = "; ".join(
            f"«{RR.ten_khau(k)}»: " + ", ".join(str(r.get("id", "?")) for r in RR.rui_ro_cua_khau(so_rr, k))
            for k in RR.KHAU_BAT_BUOC_G1)
    automatic.append(_criterion(
        "G1-AUTO-08",
        "Sổ rủi ro phủ khâu phân tích số liệu và khâu khống chế sai lệch",
        "REVIEW" if khau_thieu else "PASS",
        bc_rr,
        "Thêm vào study_meta.gate_params.G1.risk_register ít nhất một rủi ro cho mỗi khâu còn thiếu: phân tích số liệu "
        "(dữ liệu thiếu, phân tích/báo cáo có chọn lọc…) và khống chế sai lệch (chép từ G1.bias_controls). Mỗi dòng "
        "đủ id/loai/rui_ro/xac_suat/tac_dong/giam_thieu/capa/chu_nhan/trang_thai. Rồi chạy lại G1. G1 đã khoá thì "
        "mở CAPA trước (so_khoa mo).",
    ))

    g1 = _g1_meta(meta)
    # Thẩm định #281: cùng MỘT nguồn giá trị ghim với run_g1_auto (G1.design của PI thắng design_code không nhãn PI).
    pinned_design = S.ghim_thiet_ke(meta)[0] or None
    # VÁ 04/10/2026 (soát từng cổng, G1-12): so pin SAU KHI chuẩn hoá qua bảng bí danh dùng chung — ghim «RCT» hay
    # «systematic_review» từng bị REVIEW vĩnh viễn vì so chuỗi nguyên văn với mã đã chuẩn hoá.
    pin_matches = _present(pinned_design) and S.ma_thiet_ke_chuoi(str(pinned_design)) == internal
    # Vá 03/10/2026: design_rationale không bắt buộc, nhưng ĐÃ khai thì không được còn ô trống/nhãn nháp
    # (kiểm toán: trường này chưa từng được chấm — «[CẦN …]»/«___» ở đây vẫn PASS).
    rationale_residue = _con_o_trong(g1.get("design_rationale"))
    # VÁ 04/10/2026 (soát từng cổng, G1-01): `is True` — bool() từng coi chuỗi «false»/«chưa»/«[CẦN PI XÁC NHẬN]» là
    # PI ĐÃ xác nhận thiết kế.
    design_confirmed = g1.get("design_confirmed") is True and pin_matches and not rationale_residue
    human.append(_criterion(
        "G1-HUMAN-01",
        "PI/methodologist xác nhận thiết kế",
        "PASS" if design_confirmed else "REVIEW",
        f"pin={pinned_design!r}; design_confirmed={g1.get('design_confirmed')!r}"
        + ("; design_rationale=còn ô trống/nhãn nháp" if rationale_residue else ""),
        "Điền gate_params.G1.design (hoặc design_code kèm design_code_nguon=\"PI\") và design_confirmed=true."
        + (" Gỡ ô trống/nhãn nháp còn sót trong design_rationale." if rationale_residue else ""),
    ))

    objectives = _objectives(meta)
    outcome = _outcome_components(meta)
    # Kết cục chính dạng dict: ô trống ở BẤT KỲ khoá nào (kể cả khoá đồng nghĩa measure/unit…) đều chặn — nếu
    # không, «measure: "___"» bị _first_present bỏ qua rồi lấy «unit» thay, lặng lẽ qua cổng.
    outcome_complete = all(_filled(value) for value in outcome.values()) and not _con_o_trong(
        _primary_outcome(meta)
    )
    research_question = KD.gia_tri(meta, "research_question")[0]
    # Trường KHÔNG bắt buộc (vá 03/10/2026): đã khai thì không được còn ô trống/nhãn nháp.
    optional_fields = [("secondary_outcomes", KD.gia_tri(meta, "secondary_outcomes")[0])]
    if internal not in ("qualitative", "sr_ma"):  # hai thiết kế này BẮT BUỘC research_question (chấm riêng)
        optional_fields.append(("research_question", research_question))
    optional_residue = [key for key, value in optional_fields if _con_o_trong(value)]
    optional_note = (
        f"; còn ô trống/nhãn nháp ở trường tuỳ chọn: {', '.join(optional_residue)}"
        if optional_residue else ""
    )
    if internal == "qualitative":
        objective_ok = (
            _list_complete(objectives)
            and _filled(research_question)
            and _filled(g1.get("central_phenomenon"))
            and _filled(g1.get("qualitative_approach"))
            and not optional_residue
        )
        objective_evidence = (
            f"objectives={'đủ' if _list_complete(objectives) else 'thiếu'}; "
            f"research_question={_mo_ta(research_question)}; "
            f"central_phenomenon={_mo_ta(g1.get('central_phenomenon'))}; "
            f"qualitative_approach={_mo_ta(g1.get('qualitative_approach'))}"
            + optional_note
        )
        objective_action = (
            "Điền objectives, research_question, central_phenomenon và "
            "qualitative_approach; không ép kết cục định lượng."
        )
    else:
        # 15/12/2026 (CONSORT-Outcomes 2022 — CONSORT 2025 mục 14, SPIRIT 2025 mục 16): thử nghiệm chốt thêm chỉ số phân
        # tích + cách tổng hợp của kết cục chính (nhị phân có sẵn theo định nghĩa)
        consort_kc = KCC.kiem(meta, internal)
        objective_ok = (
            _list_complete(objectives)
            and outcome_complete
            and (internal != "sr_ma" or _filled(research_question))
            and not optional_residue
            and not consort_kc
        )
        objective_evidence = (
            f"objectives={'đủ' if _list_complete(objectives) else 'thiếu'}; "
            f"outcome_name={_mo_ta(outcome['name'])}; "
            f"measure={_mo_ta(outcome['measure'])}; "
            f"timepoint={_mo_ta(outcome['timepoint'])}; "
            f"type={_mo_ta(outcome['type'])}"
        )
        if _con_o_trong(_primary_outcome(meta)):
            objective_evidence += "; primary_outcome còn ô trống/nhãn nháp"
        if internal == "sr_ma":
            objective_evidence += (
                f"; research_question={_mo_ta(research_question)}"
            )
        if consort_kc:
            objective_evidence += "; " + "; ".join(consort_kc)
        objective_evidence += optional_note
        objective_action = (
            "Điền objectives và primary_outcome gồm tên, định nghĩa/công cụ đo, "
            "thời điểm và loại dữ liệu."
            + (" Thử nghiệm: khai thêm primary_outcome.analysis_metric (chỉ số phân tích) và "
               "primary_outcome.aggregation (cách tổng hợp) — CONSORT-Outcomes 2022." if consort_kc else "")
        )
        lech_mt = muc_tieu_lech_ket_cuc(internal, objectives, [_primary_outcome(meta), outcome],
                                        KD.gia_tri(meta, "secondary_outcomes")[0])
        if lech_mt:
            ma_lech = "muc_tieu:" + "+".join(lech_mt)
            cau_lech = (f"mục tiêu chính nhắm tới {', '.join(lech_mt)} nhưng máy không thấy kết cục nào đã khai nhắc "
                        "tới điều đó")
            mien, ly_do_mien = _mien_tru_da_ky(artifact_paths, g1)
            gt = giai_trinh_lech(g1, ma_lech)
            if gt:
                objective_evidence += f"; {cau_lech}; giải trình đã khai (máy không thẩm định): {gt[:120]}"
            elif mien:
                objective_evidence += f"; MIỄN TRỪ ({ly_do_mien}) nhưng VẪN LỆCH: {cau_lech}"
            else:
                objective_ok = False
                objective_evidence += f"; {cau_lech}" + _chua_nhan_ly_do(g1, ma_lech)
                objective_action = (
                    "Sửa mục tiêu chính cho đúng điều nghiên cứu đo được, hoặc đổi kết cục chính; nếu kết cục là chỉ "
                    "dấu thay thế đã được thừa nhận, hoặc máy đọc nhầm, thì thêm vào gate_params.G1.giai_trinh_lech "
                    f'(giữ các khoá đã có) khoá "{ma_lech}" với lý do và tài liệu, rồi xác nhận lại G1. '
                    + objective_action)
    human.append(_criterion(
        "G1-HUMAN-02",
        (
            "Mục tiêu, câu hỏi và hiện tượng trung tâm đã chốt"
            if internal == "qualitative"
            else "Mục tiêu và kết cục chính vận hành đã chốt"
        ),
        "PASS" if objective_ok else "REVIEW",
        objective_evidence,
        objective_action,
    ))

    population = KD.gia_tri(meta, "population")[0]
    setting = _first_present(meta.get("setting"), g1.get("setting"))
    period = _first_present(meta.get("study_period"), g1.get("study_period"))
    inclusion = g1.get("inclusion_criteria")
    exclusion = g1.get("exclusion_criteria")
    recruitment = g1.get("recruitment_strategy")
    if internal == "sr_ma":
        sources = g1.get("information_sources")
        frame_ok = (
            _list_complete(inclusion)
            and _list_complete(exclusion)
            and _list_complete(sources)
            and all(
                _filled(value)
                for value in (
                    g1.get("search_strategy"),
                    g1.get("search_last_date"),
                    g1.get("study_selection_process"),
                )
            )
        )
        frame_evidence = (
            f"eligibility={'đủ' if _list_complete(inclusion) and _list_complete(exclusion) else 'thiếu'}; "
            f"information_sources={'có' if _list_complete(sources) else 'thiếu'}; "
            f"search_strategy={_mo_ta(g1.get('search_strategy'))}; "
            f"search_last_date={_mo_ta(g1.get('search_last_date'))}; "
            f"selection_process={_mo_ta(g1.get('study_selection_process'))}"
        )
        frame_action = (
            "Điền eligibility, information_sources, search_strategy, "
            "search_last_date và study_selection_process theo PRISMA-P."
        )
    else:
        frame_ok = (
            all(_filled(v) for v in (population, setting, period, recruitment))
            and _list_complete(inclusion)
            and _list_complete(exclusion)
        )
        frame_evidence = (
            f"population={_mo_ta(meta.get('population'), g1.get('population'))}; "
            f"inclusion={'có' if _list_complete(inclusion) else 'thiếu'}; "
            f"exclusion={'có' if _list_complete(exclusion) else 'thiếu'}; "
            f"recruitment={_mo_ta(recruitment)}; "
            f"setting={_mo_ta(meta.get('setting'), g1.get('setting'))}; "
            f"study_period={_mo_ta(meta.get('study_period'), g1.get('study_period'))}"
        )
        frame_action = (
            "Điền population, inclusion/exclusion criteria, recruitment_strategy, "
            "setting và study_period."
        )
        sau_moc = tieu_chi_sau_moc(internal, inclusion, exclusion)
        if sau_moc:
            frame_ok = False
            frame_evidence += "; tiêu chí chọn dựa vào thông tin SAU mốc bắt đầu theo dõi: " + "; ".join(
                f"«{x}»" for x in sau_moc)
            frame_action = HANH_DONG_SAU_MOC + (
                "" if _list_complete(inclusion) and _list_complete(exclusion) else " " + frame_action)
    # 29/12/2026: nhận từ 60 tuổi mà loại người trên 50 tuổi từng qua — không ai vào được nghiên cứu.
    khung_lech = [("tieu_chi:" + hashlib.sha256(x.encode("utf-8")).hexdigest()[:8], x,
                   "Sửa tiêu chí nhận hoặc tiêu chí loại để còn người đủ điều kiện")
                  for x in tieu_chi_choi_nhau(inclusion, exclusion)]
    dai = theo_doi_dai_hon_thoi_gian_thu(
        internal, " ".join(str(x or "") for x in (design.get("primary"), g1.get("design"), g1.get("design_rationale"))),
        period, outcome["timepoint"])
    if dai:
        khung_lech.append(("theo_doi:" + hashlib.sha256(dai.encode("utf-8")).hexdigest()[:8], dai,
                           "Kéo dài study_period cho đủ thời gian theo dõi, hoặc sửa thời điểm đo kết cục chính"))
    if khung_lech:
        mien, ly_do_mien = _mien_tru_da_ky(artifact_paths, g1)
        con = []
        for ma_lech, x, sua in khung_lech:
            gt = giai_trinh_lech(g1, ma_lech)
            frame_evidence += "; " + (f"MIỄN TRỪ ({ly_do_mien}) nhưng VẪN LỆCH: " if mien and not gt else "") + x + (
                f"; giải trình đã khai (máy không thẩm định): {gt[:120]}" if gt else _chua_nhan_ly_do(g1, ma_lech))
            if not gt and not mien:
                con.append(f"{sua}; máy đọc nhầm thì thêm vào gate_params.G1.giai_trinh_lech (giữ các khoá đã có) khoá "
                           f'"{ma_lech}" với lý do, rồi xác nhận lại G1.')
        if con:
            frame_ok = False
            frame_action = " ".join(con) + " " + frame_action
    human.append(_criterion(
        "G1-HUMAN-03",
        (
            "Tiêu chí chọn, nguồn tìm và quy trình chọn nghiên cứu đã xác định"
            if internal == "sr_ma"
            else "Quần thể, tiêu chí chọn, tuyển mẫu, bối cảnh và thời gian đã xác định"
        ),
        "PASS" if frame_ok else "REVIEW",
        frame_evidence,
        frame_action,
    ))

    intervention = KD.gia_tri(meta, "intervention_or_exposure")[0]
    comparator = KD.gia_tri(meta, "comparator")[0]
    follow_up = g1.get("follow_up_schedule")
    if internal == "qualitative":
        treatment_frame_ok = all(
            _filled(value)
            for value in (
                g1.get("qualitative_approach"),
                g1.get("data_collection_method"),
                g1.get("saturation_criterion"),
            )
        )
        treatment_evidence = (
            f"qualitative_approach={_mo_ta(g1.get('qualitative_approach'))}; "
            f"data_collection_method={_mo_ta(g1.get('data_collection_method'))}; "
            f"saturation_criterion={_mo_ta(g1.get('saturation_criterion'))}"
        )
        treatment_action = (
            "Điền qualitative_approach, data_collection_method và saturation_criterion."
        )
    elif internal == "sr_ma":
        treatment_frame_ok = all(
            _filled(value) for value in (intervention, comparator)
        )
        treatment_evidence = (
            f"intervention_or_exposure={_mo_ta(intervention)}; "
            f"comparator={_mo_ta(comparator)}"
        )
        treatment_action = (
            "Điền intervention_or_exposure và comparator hoặc lý do N/A trong PICO."
        )
    else:
        # «N/A — <lý do>» (vd C1a: «N/A — thiết kế mô tả cắt ngang…») là câu trả lời HỢP LỆ — hành động bên dưới
        # cho phép «lý do N/A»; hợp đồng chung không có luật «N/A» nên vá 03/10/2026 không đổi hành vi này.
        treatment_frame_ok = all(
            _filled(value) for value in (intervention, comparator, follow_up)
        )
        treatment_evidence = (
            f"intervention_or_exposure={_mo_ta(intervention)}; "
            f"comparator={_mo_ta(comparator)}; "
            f"follow_up_schedule={_mo_ta(follow_up)}"
        )
        treatment_action = (
            "Điền intervention_or_exposure, comparator (hoặc lý do N/A) "
            "và follow_up_schedule."
        )
    human.append(_criterion(
        "G1-HUMAN-04",
        (
            "Phương pháp thu thập và quy tắc bão hòa đã xác định"
            if internal == "qualitative"
            else "Can thiệp/phơi nhiễm, đối chứng và lịch theo dõi đã xác định"
        ),
        "PASS" if treatment_frame_ok else "REVIEW",
        treatment_evidence,
        treatment_action,
    ))

    estimand_ok = internal != "rct" or _estimand_complete(g1)
    human.append(_criterion(
        "G1-HUMAN-05",
        "Estimand đủ 5 thuộc tính khi là RCT",
        "PASS" if estimand_ok else "REVIEW",
        (
            "N/A cho thiết kế không phải RCT"
            if internal != "rct"
            else f"estimand_complete={estimand_ok}"
        ),
        "Điền population, treatment condition, variable, intercurrent-event strategy và population summary measure.",
    ))

    feasibility_ok = g1.get("feasibility_confirmed") is True
    protocol_ok = g1.get("protocol_core_confirmed") is True
    bias_review_ok = g1.get("bias_controls_confirmed") is True
    human.append(_criterion(
        "G1-HUMAN-06",
        "Đề cương lõi, kiểm soát sai lệch và tính khả thi được xác nhận",
        "PASS" if feasibility_ok and protocol_ok and bias_review_ok else "REVIEW",
        f"protocol_core_confirmed={protocol_ok}; "
        f"bias_controls_confirmed={bias_review_ok}; "
        f"feasibility_confirmed={feasibility_ok}",
        "PI/methodologist rà toàn bộ protocol core, bảng bias và tính khả thi rồi bật ba cờ xác nhận.",
    ))

    evidence_review_ok = g1.get("evidence_review_confirmed") is True and bool(identifiers)
    human.append(_criterion(
        "G1-HUMAN-07",
        "Khoảng trống và nội dung trích dẫn đã được người thật đọc lại",
        "PASS" if evidence_review_ok else "REVIEW",
        f"evidence_review_confirmed={g1.get('evidence_review_confirmed') is True}; "
        f"identifiers={len(identifiers)}",
        "Evidence reviewer/PI xác nhận nội dung nguồn và khoảng trống.",
    ))

    role = _normalise_role(g1.get("reviewed_by_role"))
    # VÁ 04/10/2026 (soát từng cổng, G1-09 / CHUNG-C): xác nhận phải GẮN với đúng các quyết định đang chốt — sinh lại
    # đề cương với quyết định khác mà cờ cũ vẫn PASS là lỗi; ngày ở tương lai không nhận.
    dau_hien_tai = dau_van_tay_g1(meta, design)
    xn_ok, xn_ly_do = CS.xac_nhan_gan_noi_dung(
        {"reviewed_at": g1.get("reviewed_at"), "dau_van_tay": g1.get("dau_van_tay_chot")}, dau_hien_tai)
    review_ok = role in _REVIEW_ROLES and _valid_review_time(g1.get("reviewed_at")) and xn_ok
    human.append(_criterion(
        "G1-HUMAN-08",
        "Có vai trò, thời điểm rà phương pháp và xác nhận gắn đúng nội dung",
        "PASS" if review_ok else "REVIEW",
        f"reviewed_by_role={role or 'thiếu'}; reviewed_at={g1.get('reviewed_at') or 'thiếu'}; {xn_ly_do}",
        "Ghi reviewed_by_role, reviewed_at dạng ISO-8601 (không ở tương lai) và "
        f"dau_van_tay_chot=\"{dau_hien_tai}\" (dấu của các quyết định G1 đang chốt); không cần lưu danh tính.",
    ))

    auto_blocked = any(row["status"] == "BLOCK" for row in automatic)
    auto_review = any(row["status"] == "REVIEW" for row in automatic)
    human_complete = all(row["status"] == "PASS" for row in human)

    if auto_blocked:
        status = STATUS_BLOCKED
    elif auto_review or not human_complete:
        status = STATUS_DRAFT_READY
    else:
        status = STATUS_CONFIRMED

    pending = [
        row["action"] for row in automatic + human
        if row["status"] != "PASS" and row.get("action")
    ]
    artifact_manifest: Dict[str, Dict[str, str]] = {}
    for key, path in artifact_paths.items():
        artifact_path = Path(path)
        if not artifact_path.exists():
            continue
        artifact_manifest[key] = {
            "path": CS.duong_dan_bao_cao(artifact_path),  # tương đối theo gốc repo — không ghi /Users/… của máy sinh
            "sha256": hashlib.sha256(artifact_path.read_bytes()).hexdigest(),
        }
    return {
        "schema_version": "1.1",
        "contract_version": QUALITY_CONTRACT_VERSION,
        "status": status,
        "automated_checks_passed": not auto_blocked,
        "human_confirmation_complete": human_complete,
        "automatic_criteria": automatic,
        "human_criteria": human,
        "pending_actions": pending,
        "artifact_manifest": artifact_manifest,
        "dau_van_tay_hien_tai": dau_hien_tai,
        "standards_basis": list(_STANDARDS_BASIS),
        "scope_statement": (
            "PASS_G1_CONFIRMED chỉ xác nhận thiết kế/reporting map và bộ artifact "
            "G1 theo bằng chứng đã ghi; không thay IRB, khóa SAP, dữ liệu thật hoặc "
            "thẩm định khoa học độc lập. Checklist báo cáo đánh giá tính đầy đủ "
            "của mô tả, không tự chứng minh chất lượng thiết kế hay thực hiện."
        ),
    }


def write_quality_report(study: str, out_dir: Path, report: Mapping[str, Any]) -> Path:
    """Ghi báo cáo G1 máy-đọc được đồng thời với bản Markdown dễ kiểm toán."""
    out_dir = Path(out_dir)
    json_path = out_dir / "G1_QUALITY_REPORT.json"
    json_path.write_text(
        json.dumps(report, ensure_ascii=False, indent=2),
        encoding="utf-8", newline="\n"
    )

    lines = [
        f"# BÁO CÁO CHẤT LƯỢNG G1 — {study}",
        "",
        f"**Trạng thái:** `{report['status']}`",
        "",
        "## Kiểm tra tự động",
        "| Mã | Tiêu chí | Trạng thái | Bằng chứng |",
        "|---|---|---|---|",
    ]
    for row in report.get("automatic_criteria", []):
        lines.append(
            f"| {row['id']} | {row['label']} | {row['status']} | "
            f"{row['evidence'].replace('|', '/')} |"
        )
    lines.extend([
        "",
        "## Xác nhận người thật",
        "| Mã | Tiêu chí | Trạng thái | Bằng chứng |",
        "|---|---|---|---|",
    ])
    for row in report.get("human_criteria", []):
        lines.append(
            f"| {row['id']} | {row['label']} | {row['status']} | "
            f"{row['evidence'].replace('|', '/')} |"
        )
    lines.extend([
        "",
        "## Manifest artifact",
        "| Artifact | Đường dẫn | SHA-256 |",
        "|---|---|---|",
    ])
    for key, item in report.get("artifact_manifest", {}).items():
        lines.append(
            f"| {key} | {CS.duong_dan_bao_cao(item['path']).replace('|', '/')} | `{item['sha256']}` |"
        )
    lines.extend([
        "",
        "## Nền chuẩn",
        "| Chuẩn | Phạm vi | PMID/DOI/URL |",
        "|---|---|---|",
    ])
    for item in report.get("standards_basis", []):
        source = (
            f"PMID:{item['pmid']}" if item.get("pmid") else ""
        )
        if item.get("doi"):
            source = f"{source}; DOI:{item['doi']}".strip("; ")
        if item.get("url"):
            source = f"{source}; {item['url']}".strip("; ")
        lines.append(
            f"| {item['standard']} | {item['scope']} | {source.replace('|', '/')} |"
        )
    lines.extend([
        "",
        "## Giới hạn phán định",
        str(report.get("scope_statement") or ""),
        "",
        "> Cần bác sĩ kiểm chứng.",
    ])
    md_path = out_dir / "G1_QUALITY_REPORT.md"
    md_path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    return md_path


TEN_ARTIFACT_G1 = {
    "A1b": "G1_A1b_PROJECT_CHARTER_{s}.md",
    "A2": "G1_A2_PROTOCOL_DESIGN_{s}.md",
    "A2b": "G1_A2b_EVIDENCE_LEDGER_{s}.md",
    "A13": "G1_A13_IMPLEMENTATION_PLAN_{s}.md",
    "A13b": "G1_A13b_RISK_REGISTER_{s}.md",
}


def _doc_json(p: Path) -> Dict[str, Any]:
    try:
        v = json.loads(Path(p).read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return {}
    return v if isinstance(v, dict) else {}


def evaluate_study(study: str, out_dir: Path, *, write: bool = True) -> Dict[str, Any]:
    """Chấm LẠI G1 từ checkpoint + artifact đã lưu (không gọi mạng, không sinh lại artifact).

    VÁ 04/10/2026 (soát từng cổng, G1-10 / CHUNG-A): G1 là cổng DUY NHẤT không có hàm này ⇒ cổng sau (G2, G3…) chỉ
    đọc được trạng thái G1 LƯU SẴN — G1 PASS rồi bác sĩ sửa study_meta, G2 vẫn khoá được trên G1 đã cũ. Nay
    cong_song.trang_thai_song("G1") chấm sống được. G0 tiền đề cũng được chấm sống (không tin bản lưu)."""
    out_dir = Path(out_dir)
    cp = _doc_json(out_dir / "G1_checkpoint.json")
    meta = _doc_json(out_dir / "study_meta.json")
    g0_cp = _doc_json(out_dir / "G0_checkpoint.json")
    design = dict(cp.get("design") or {}) if isinstance(cp.get("design"), Mapping) else {}
    paths = {k: out_dir / ten.format(s=study) for k, ten in TEN_ARTIFACT_G1.items()}
    texts: Dict[str, str] = {}
    for k, pth in paths.items():
        try:
            texts[k] = pth.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            texts[k] = ""
    effects = cp.get("effect_size_samples") if isinstance(cp.get("effect_size_samples"), list) else []
    evidence = collect_evidence_identifiers(out_dir, g0_cp, [e for e in effects if isinstance(e, Mapping)])
    guard = cp.get("guardrail")
    guardrail_passed = isinstance(guard, Mapping) and guard.get("passed") is True
    g0_song = CS.trang_thai_song("G0", study, out_dir)
    report = evaluate_g1_quality(
        design=design, artifact_texts=texts, artifact_paths={k: v for k, v in paths.items() if v.exists()},
        g0_checkpoint=g0_cp, meta=meta, evidence_identifiers=evidence, guardrail_passed=guardrail_passed,
        g0_song=g0_song,
    )
    if not cp:
        report["status"] = STATUS_BLOCKED
        report["pending_actions"] = ["Chưa có G1_checkpoint.json — chạy run_g1_auto.py trước."] + list(
            report.get("pending_actions") or [])
    # Giữ manifest LÚC SINH của lượt run_g1_auto (để phát hiện sửa tay) — chấm lại không được ghi đè mốc đó.
    cu = _doc_json(out_dir / "G1_QUALITY_REPORT.json")
    report["artifact_manifest_luc_sinh"] = {  # mốc lúc sinh giữ nguyên băm; đường dẫn chuẩn hoá về tương đối
        k: ({**v, "path": CS.duong_dan_bao_cao(v["path"])} if isinstance(v, dict) and v.get("path") else v)
        for k, v in (cu.get("artifact_manifest_luc_sinh") or {}).items()}
    if write:
        write_quality_report(study, out_dir, report)
        if cp:
            import pipeline_freshness as PF  # noqa: PLC0415 — import lười

            cp["quality_contract_version"] = QUALITY_CONTRACT_VERSION
            cp["quality_gate"] = {**report, "dau_van_tay_luc_cham": report.get("dau_van_tay_hien_tai")}
            PF.ghi_checkpoint_giu_moc_sinh(out_dir / "G1_checkpoint.json",
                                           json.dumps(cp, ensure_ascii=False, indent=2))
    return report


def main() -> int:
    """CLI CHẤM LẠI G1 từ tệp đã lưu (04/10/2026; trước đó chỉ đọc báo cáo cũ — vá 01/09/2026).

    ★ VÌ SAO TỒN TẠI: G1 là cổng DUY NHẤT trong 11 cổng không có CLI — gọi
    `python3 tools/g1_quality_gate.py --study X` trước bản vá này thì Python
    chỉ import module rồi THOÁT 0 IM LẶNG, bỏ qua toàn bộ đối số: người gọi
    đọc mã thoát 0 tưởng «đã chấm, sạch» trong khi KHÔNG một luật nào chạy —
    đúng họ «yên tâm giả» (BH32) và «công cụ vẫn chạy, thứ cần kiểm thì không
    bao giờ được kiểm».

    Từ 04/10/2026 (soát từng cổng, G1-10): evaluate_study() lắp lại đủ input từ checkpoint + artifact đã lưu nên CLI
    CHẤM LẠI THẬT (G0 tiền đề chấm sống). MẶC ĐỊNH CHỈ IN — không ghi báo cáo/checkpoint: bộ test và agent gọi CLI này
    trên đề tài thật (C1a) không được âm thầm đổi tệp trong exports/. Muốn lưu kết quả chấm lại: thêm `--ghi`.
    Không có checkpoint → mã 2, không bao giờ im lặng thoát 0.
    """
    import argparse

    ap = argparse.ArgumentParser(description="Chấm lại hợp đồng chất lượng cổng G1 từ tệp đã lưu (mặc định chỉ in)")
    ap.add_argument("--study", required=True, help="Mã đề tài")
    ap.add_argument("--ghi", action="store_true",
                    help="Ghi kết quả chấm lại vào G1_QUALITY_REPORT.* và G1_checkpoint.json (mặc định chỉ in)")
    ap.add_argument("--no-write", action="store_true", help="(tương thích cũ — nay là mặc định) chỉ in, không ghi")
    a = ap.parse_args()
    study = re.sub(r"[^\w\-]", "_", a.study.strip().replace(" ", "-"))
    out_dir = Path(__file__).resolve().parent.parent / "exports" / study
    if not (out_dir / "G1_checkpoint.json").exists():
        print(f"⛔ Chưa có G1_checkpoint.json cho đề tài '{study}' — G1 chưa từng chạy nên chưa từng được chấm.")
        print("   Chạy: python3 tools/run_g1_auto.py --study", study)
        return 2
    try:
        bao = evaluate_study(study, out_dir, write=bool(a.ghi) and not a.no_write)
    except Exception as e:  # noqa: BLE001 — chấm hỏng ⇒ mã 2, không bao giờ im lặng thoát 0
        print(f"⛔ Không chấm được G1: {type(e).__name__}: {e}")
        return 2
    status = str(bao.get("status") or "KHÔNG RÕ")
    print(f"G1 QUALITY [{study}]: {status}")
    print("  (CHẤM LẠI từ checkpoint + artifact đã lưu; "
          + ("đã ghi báo cáo/checkpoint" if a.ghi and not a.no_write else "chỉ in, không ghi — thêm --ghi để lưu")
          + "; sinh lại artifact: python3 tools/run_g1_auto.py --study " + study + ")")
    for nhom, ten in (("automatic_criteria", "Tiêu chí máy"), ("human_criteria", "Xác nhận người thật")):
        muc = bao.get(nhom) or []
        print(f"  — {ten}: {len(muc)} mục")
        for c in muc:
            st = str(c.get("status") or "")
            dau = {"PASS": "✅", "BLOCK": "❌"}.get(st, "◌")
            chi_tiet = str(c.get('evidence') or c.get('detail') or c.get('label') or '')[:100]
            print(f"    {dau} {c.get('id')}: {chi_tiet}")
    for hanh_dong in (bao.get("pending_actions") or [])[:8]:
        print(f"  → CẦN: {str(hanh_dong)[:110]}")
    print("Cần bác sĩ kiểm chứng.")
    return {STATUS_BLOCKED: 3, STATUS_DRAFT_READY: 2, STATUS_CONFIRMED: 0}.get(status, 2)


if __name__ == "__main__":
    import moi_truong_venv as _MV  # bảo đảm Python đủ thư viện: thiếu ⇒ chạy lại bằng ~/.ebm-venv (18/11/2026)
    _MV.dam_bao_moi_truong(__file__)
    raise SystemExit(main())
