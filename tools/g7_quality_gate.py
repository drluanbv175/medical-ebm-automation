#!/usr/bin/env python3
"""Hợp đồng chất lượng cho cổng G7: BẢN THẢO IMRAD.

LÝ DO MODULE NÀY TỒN TẠI
------------------------
G7 sinh artifact A8 — **bản thảo sẽ gửi tạp chí**. Đây là cổng có đầu ra đi ra
ngoài xa nhất, nên sai ở đây là sai công khai.

Trước 2026-07-28, G7 không có hợp đồng chất lượng riêng (G0/G1/G2/G3 đều đã có).
Hệ quả TÁI HIỆN ĐƯỢC, không phải suy đoán — chạy thử trên một đề tài chỉ có G0
(và G0 còn đang BLOCKED, thoát mã 2), không hề có G1–G6:

    python tools/run_g7_auto.py --study ZZ-G7-PROBE
    → "✅ G7 HOÀN THÀNH", guardrail "✅ PASS", thoát mã 0
    → sinh trọn bản thảo IMRAD 3.547 từ, có Methods, có cỡ mẫu, có mục đạo đức,
      có tài liệu tham khảo

Tức G7 viết một bản thảo hoàn chỉnh cho đề tài **chưa có câu hỏi nghiên cứu, chưa
có thiết kế, chưa qua Hội đồng Đạo đức, chưa tính cỡ mẫu, chưa có dữ liệu, chưa
phân tích** — rồi tuyên bố hoàn thành.

ĐIỂM KHÁC CỐT LÕI so với g0/g1/g2/g3_quality_gate
-------------------------------------------------
Module này **đọc lại artifact A8 TỪ ĐĨA**, không chấm bản vừa sinh trong bộ nhớ.
Lý do: G7 là cổng mà bản thảo phải chuyển từ SKELETON sang BẢN THẢO THẬT bằng tay
bác sĩ. Chấm bản do chính công cụ vừa sinh ra thì mãi mãi chỉ đo được công cụ, và
không bao giờ biết bác sĩ đã điền tới đâu.

BA TRẠNG THÁI
-------------
- ``BLOCKED``: thiếu tiền đề bắt buộc (không có G1 → chuẩn báo cáo chọn sai), lỗi
  liêm chính, hoặc artifact khuyết.
- ``DRAFT_READY_NEEDS_HUMAN_REVIEW``: khung bản thảo đã dựng đúng; còn chờ kết quả
  thật và phần viết của bác sĩ. **Đây là trạng thái ĐÚNG của một lần chạy G7 sớm.**
- ``PASS_G7_CONFIRMED``: hết ô [CẦN KẾT QUẢ THẬT], có kết quả phân tích thật, trích
  dẫn đã kiểm chứng (A12), và tác giả đã chốt khai báo ICMJE. Chỉ khi đó mới được
  nói bản thảo sẵn sàng cho G8 (bình duyệt).

GIỚI HẠN PHÁN ĐỊNH: ``PASS_G7_CONFIRMED`` KHÔNG có nghĩa bản thảo tốt, đúng khoa
học, hay đáng đăng. Nó chỉ nói: không còn chỗ trống, không còn khẳng định về việc
chưa làm, và người thật đã xác nhận (SỬA 2026-07-30, audit toàn diện G0-G10,
G7-F4: G7 KHÔNG có trong ``_GATE_REQUIRED_STAKEHOLDERS`` của gate_contract.py —
đây là xác nhận nội dung, không phải chữ ký mật mã như G2/G4/G5/G8/G9/G10).
Thẩm định khoa học là việc của G8.

Chạy lại độc lập (không sinh lại bản thảo, không ghi đè bản bác sĩ đã sửa):
    python tools/g7_quality_gate.py --study <MÃ-ĐỀ-TÀI>
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import sys

# Windows: stdout mặc định cp1252 giết print() tiếng Việt — ép UTF-8 (chốt BH55/R4)
import sys as _sys_r4
import unicodedata
from collections import Counter
from datetime import date, datetime
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence

for _s_r4 in (_sys_r4.stdout, _sys_r4.stderr):
    try:
        _s_r4.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

sys.path.insert(0, str(Path(__file__).resolve().parent))

import gate_contract as GC  # noqa: E402
import placeholder_contract as PC  # noqa: E402

# Sentinel "chưa truyền" cho design_drift_warning — phân biệt với None HỢP LỆ
# (nghĩa là "đã tính SỐNG qua resolve_design_code() và không có lệch", SỬA
# 2026-07-31, G7-AUTO-01b). Dùng None làm mặc định sẽ không phân biệt được
# "caller không truyền gì" (nên fallback checkpoint cũ) với "caller đã tính
# sống và kết quả là không lệch" (PHẢI tin giá trị sống, không fallback).
_UNSET = object()

STATUS_BLOCKED = "BLOCKED"
STATUS_DRAFT_READY = "DRAFT_READY_NEEDS_HUMAN_REVIEW"
STATUS_CONFIRMED = "PASS_G7_CONFIRMED"

QUALITY_CONTRACT_VERSION = "G7-2026.2"  # 04/10/2026: soát từng cổng G7

# Mục IMRAD bắt buộc phải có trong A8.
REQUIRED_A8_SECTIONS: Sequence[str] = (
    "TÓM TẮT",
    "I. GIỚI THIỆU",
    "II. PHƯƠNG PHÁP",
    "III. KẾT QUẢ",
    "IV. BÀN LUẬN",
    "V. KẾT LUẬN",
    "TÀI LIỆU THAM KHẢO",
)

# Khai báo bắt buộc theo ICMJE — thiếu là tạp chí trả lại.
ICMJE_DECLARATIONS: Sequence[tuple[str, str]] = (
    ("author_contributions", "Đóng góp tác giả (CRediT/ICMJE 4 tiêu chí)"),
    ("coi_declared", "Xung đột lợi ích"),
    ("funding_declared", "Nguồn tài trợ"),
    ("data_sharing_statement", "Tuyên bố chia sẻ dữ liệu"),
    ("ai_use_declared", "Khai báo sử dụng công cụ AI"),
)

# Năm khai báo ICMJE phải có NGAY TRONG văn bản bản thảo (mục «## KHAI BÁO» / «## DECLARATIONS»), không chỉ ở cờ
# gate_params.G7: tạp chí nhận và công bố các tuyên bố này cùng bài (ICMJE Recommendations — COI, tài trợ, đóng góp tác
# giả, chia sẻ dữ liệu, dùng AI). 13/12/2026: rà soát độc lập ghi hở «G7 trục đạo đức: khai AI/COI ngay trong bản thảo»
# — trước đây G7-HUMAN-02 chỉ đọc cờ, bản thảo mất cả mục khai báo vẫn PASS.
KHAI_BAO_VAN_BAN: Sequence[tuple[str, str]] = (
    ("Xung đột lợi ích", r"xung đột lợi ích|conflicts? of interest|competing interests?"),
    ("Tài trợ", r"tài trợ|funding"),
    ("Công cụ AI", r"công cụ ai|trí tuệ nhân tạo|\bai\b|artificial intelligence"),
    ("Đóng góp tác giả", r"đóng góp (?:của )?tác giả|author contributions?|credit"),
    ("Tính có sẵn dữ liệu", r"tính có sẵn (?:của )?dữ liệu|chia sẻ dữ liệu|data availability|data sharing"),
)


def khai_bao_trong_ban_thao(text: str) -> List[str]:
    """Khai báo ICMJE THIẾU hoặc CÒN Ô CHỜ trong mục «KHAI BÁO» của văn bản bản thảo (rỗng = đủ 5/5).

    Mỗi khai báo là một nhãn in đậm đầu dòng (`**Tài trợ:**`); nội dung = phần sau nhãn tới nhãn in đậm kế tiếp hoặc
    hết mục. Nội dung không phải nội dung thật (`placeholder_contract.co_noi_dung_that`: rỗng, «[CẦN…», «TBD»…)
    ⇒ ô chờ."""
    m = re.search(r"^##\s+(?:KHAI BÁO|DECLARATIONS)\b.*$", text or "", re.M | re.I)
    if not m:
        return ["bản thảo không có mục «KHAI BÁO»"]
    sau = text[m.end():]
    het = re.search(r"^##?\s", sau, re.M)
    muc = sau[:het.start()] if het else sau
    nhan = list(re.finditer(r"^\*\*([^*\n]+?)\*\*", muc, re.M))
    khoi = [(nhan[i].group(1).lower(), muc[nhan[i].end():nhan[i + 1].start() if i + 1 < len(nhan) else len(muc)])
            for i in range(len(nhan))]
    thieu: List[str] = []
    for ten, mau in KHAI_BAO_VAN_BAN:
        noi = next((nd for lb, nd in khoi if re.search(mau, lb)), None)
        if noi is None:
            thieu.append(f"bản thảo thiếu khai báo «{ten}»")
        elif not PC.co_noi_dung_that(noi.strip(" \t\n:*")):
            thieu.append(f"khai báo «{ten}» trong bản thảo còn ô chờ")
    return thieu


_REVIEW_ROLES = {
    "pi", "principal investigator", "corresponding author", "tác giả liên lạc",
    "chủ nhiệm", "chủ nhiệm đề tài", "tác giả chính", "first author",
}

_PLACEHOLDER_MARKERS = ("[CẦN", "[REQUIRE_HUMAN", "CHƯA XÁC NHẬN", "[TODO", "___")

# Câu KHẲNG ĐỊNH TRẦN về việc có thể chưa xảy ra. Đây là lớp phòng thủ cuối: kể cả
# khi bác sĩ tự viết tay vào bản thảo, những câu này không được đứng một mình mà
# thiếu bằng chứng tương ứng ở cổng trước.
_UNSUPPORTED_CLAIM_PATTERNS: Sequence[tuple[str, str, str]] = (
    # SỬA 2026-07-31 (audit tautology vòng 2, G7-AUTO-06 — phòng thủ lớp 2):
    # thêm biến thể viết tắt "IRB" — trước đây chỉ khớp "Hội đồng Đạo đức",
    # bỏ lọt 2 câu khẳng định thật ở run_g7_auto.py (dòng ~1398, ~1333 trước
    # khi vá) dùng chữ "IRB" thay vì "Hội đồng Đạo đức".
    #
    # SỬA 2026-09-04 (Workflow đối kháng đa-agent vòng 2 — G7-AUTO-06 bị vượt
    # qua bằng cách diễn đạt tự nhiên): 4 regex trước đây đòi cụm từ LIỀN KỀ
    # cứng nhắc — không cho chèn thêm chữ (tên bệnh viện, số quyết định…) và
    # không có từ đồng nghĩa. Câu thật "Đề tài đã được Hội đồng Đạo đức Bệnh
    # viện Quân y 175 phê duyệt." (chèn tên tổ chức, đúng cách viết tự nhiên
    # nhất cho tổ chức của repo này) trước đây LỌT hoàn toàn qua regex #1.
    # Nay dùng cửa sổ ký tự giới hạn `[^.\n]{0,N}?` (cùng khuôn với R4/R5 của
    # guardrail_check_g1 trong run_g1_auto.py) để cho phép chèn văn bản mô tả
    # giữa thực thể và động từ, và thêm từ đồng nghĩa (chấp thuận/thông qua/
    # đồng ý) cho khẳng định IRB. Đây là lớp phòng thủ CUỐI nên thiên về
    # recall cao — chấp nhận vài false positive REVIEW còn hơn để lọt một
    # khẳng định bịa đặt thật.
    (r"được\s+(?:Hội\s*đồng\s*Đạo\s*đức|IRB|Ethics\s*Committee)[^.\n]{0,60}?"
     r"(?:phê\s*duyệt|chấp\s*thuận|thông\s*qua|đồng\s*ý)", "irb_approved",
     "khẳng định đã được Hội đồng Đạo đức/IRB phê duyệt"),
    (r"đã\s+(?:được\s+)?đăng\s*ký[^.\n]{0,20}?ClinicalTrials", "registered",
     "khẳng định đã đăng ký ClinicalTrials.gov"),
    (r"SAP[^.\n]{0,30}?đã\s+(?:được\s+)?khóa|"
     r"kế\s*hoạch\s*phân\s*tích[^.\n]{0,30}?đã\s+khóa|"
     r"SAP\s+khóa\s+trước\s+khi\s+xem\s+dữ\s+liệu", "sap_locked",
     "khẳng định đã khóa SAP"),
    (r"(?:cơ\s*sở\s*dữ\s*liệu|dữ\s*liệu)[^.\n]{0,30}?đã\s+(?:được\s+)?khóa", "db_locked",
     "khẳng định đã khóa cơ sở dữ liệu"),
    # VÁ 04/10/2026 (soát từng cổng, G7-02): lớp DUY NHẤT soi khẳng định trần từng bỏ lọt câu bị động «được phê duyệt
    # bởi …», câu chủ động «Hội đồng Đạo đức … đã phê duyệt», chính tả «khoá», khoá không có chữ «đã», khẳng định
    # ĐỒNG THUẬN, câu do CHÍNH bộ sinh in («SAP … ký ngày … (G4=LOCKED)») và mọi câu tiếng Anh. Văn bản và mẫu cùng
    # được chuẩn hoá dấu thanh (khoá → khóa) trước khi so.
    (r"được\s+(?:phê\s*duyệt|chấp\s*thuận|thông\s*qua)[^.\n]{0,40}?bởi[^.\n]{0,10}?"
     r"(?:Hội\s*đồng\s*Đạo\s*đức|IRB|Ethics\s*Committee)", "irb_approved",
     "khẳng định đã được Hội đồng Đạo đức/IRB phê duyệt"),
    (r"(?:Hội\s*đồng\s*Đạo\s*đức|IRB)[^.\n]{0,60}?(?:đã\s+)?(?:phê\s*duyệt|chấp\s*thuận|thông\s*qua)",
     "irb_approved", "khẳng định đã được Hội đồng Đạo đức/IRB phê duyệt"),
    (r"approved\s+by[^.\n]{0,60}?(?:ethics|review\s+board|IRB)|"
     r"(?:ethics\s+committee|institutional\s+review\s+board|IRB)[^.\n]{0,40}?approv", "irb_approved",
     "khẳng định đã được Hội đồng Đạo đức/IRB phê duyệt"),
    (r"registered\s+(?:at|with|in|on)[^.\n]{0,20}?(?:ClinicalTrials|ICTRP|registry)", "registered",
     "khẳng định đã đăng ký ClinicalTrials.gov"),
    (r"SAP[^.\n]{0,40}?ký\s+ngày|G4\s*=\s*LOCKED|"
     r"(?:SAP|kế\s*hoạch\s*phân\s*tích)[^.\n]{0,30}?(?:được\s+)?khóa\s+(?:ngày|trước)|"
     r"(?:SAP|statistical\s+analysis\s+plan)[^.\n]{0,30}?(?:was|were|had\s+been)\s+(?:locked|finali[sz]ed|signed)",
     "sap_locked", "khẳng định đã khóa SAP"),
    (r"(?:cơ\s*sở\s*dữ\s*liệu|dữ\s*liệu)[^.\n]{0,30}?(?:được\s+)?khóa\s+(?:ngày|trước)|"
     r"(?:database|data)[^.\n]{0,30}?(?:was|were)\s+locked", "db_locked",
     "khẳng định đã khóa cơ sở dữ liệu"),
    (r"(?:đã\s+)?ký\s+(?:vào\s+)?(?:phiếu|bản|giấy)\s+(?:chấp\s*thuận|đồng\s*thuận)|"
     r"informed\s+consent\s+was\s+obtained|participants?\s+(?:provided|gave|signed)\s+(?:written\s+)?informed"
     r"\s+consent", "consent",
     "khẳng định người tham gia đã ký đồng thuận (không có G2 thật hoặc IRB miễn đồng thuận)"),
)


_STANDARDS_BASIS = (
    {
        # 15/12/2026: K18 CONSORT 2025 mục 14 đo chỉ số phân tích + cách tổng hợp; bộ sinh chép từ G1 (ket_cuc_consort)
        "standard": "CONSORT-Outcomes 2022",
        "scope": "Bản thảo thử nghiệm nêu chỉ số phân tích và cách tổng hợp của kết cục chính định trước",
        "pmid": "36511921",
        "doi": "10.1001/jama.2022.21022",
    },
    {
        "standard": "ICMJE Recommendations",
        "scope": "Tiêu chí tác giả, khai báo COI/tài trợ/chia sẻ dữ liệu/AI",
        "url": "https://www.icmje.org/recommendations/",
    },
    {
        "standard": "EQUATOR Network",
        "scope": "Chuẩn báo cáo theo thiết kế (CONSORT/STROBE/PRISMA/STARD/TRIPOD+AI)",
        "url": "https://www.equator-network.org/library/",
    },
    {
        "standard": "COPE",
        "scope": "Đạo đức xuất bản — không khẳng định điều chưa xảy ra",
        "url": "https://publicationethics.org/guidance",
    },
    {
        "standard": "Singapore Statement on Research Integrity (2010)",
        "scope": "NTC-G7-1: trung thực khi viết bản thảo",
        "pmid": "21390871",
        "doi": "10.1080/08989621.2011.557296",
    },
    {
        "standard": "CONSORT 2025",
        "scope": "NTC-G7-2/6: chuẩn báo cáo thử nghiệm; tóm tắt không spin",
        "pmid": "40228833",
        "doi": "10.1136/bmj-2024-081123",
    },
    {
        "standard": "STROBE (von Elm và cs., 2007)",
        "scope": "NTC-G7-2: chuẩn báo cáo theo thiết kế quan sát",
        "pmid": "18064739",
        "doi": "10.1016/S0140-6736(07)61602-X",
    },
    {
        "standard": "STARD 2015",
        "scope": "NTC-G7-2: chuẩn báo cáo nghiên cứu độ chính xác chẩn đoán",
        "pmid": "26511519",
        "doi": "10.1136/bmj.h5527",
    },
    {
        "standard": "TRIPOD+AI (2024)",
        "scope": "NTC-G7-2: chuẩn báo cáo mô hình dự báo",
        "pmid": "38626948",
        "doi": "10.1136/bmj-2023-078378",
    },
    {
        "standard": "PRISMA 2020",
        "scope": "NTC-G7-2: chuẩn báo cáo tổng quan hệ thống",
        "pmid": "33782057",
        "doi": "10.1136/bmj.n71",
    },
    # 07/12/2026 (sổ yêu cầu YC-19D): mức chắc chắn của bằng chứng (PRISMA 2020 mục 15/22) theo GRADE — máy KHÔNG xếp
    # mức (phán đoán năm lĩnh vực của nhóm tác giả); chưa khai ⇒ ô [CẦN] trong bản thảo nên cổng không xác nhận.
    {
        "standard": "GRADE (Guyatt và cs., BMJ 2008)",
        "scope": "Tổng quan/phân tích gộp: mức chắc chắn GRADE của kết cục chính do nhóm tác giả xếp theo năm lĩnh vực "
                 "kèm lý do (gate_params.G7.grade_certainty + grade_rationale, một trong bốn mức); máy chỉ chép, "
                 "chưa khai ⇒ ô [CẦN] (run_g7_auto._muc_chac_chan_tong_quan_g7) — G7 không xác nhận khi còn ô [CẦN]; "
                 "bảng kiểm K18 chấm PRISMA 2020 mục 15/22.",
        "pmid": "18436948",
        "doi": "10.1136/bmj.39489.470347.AD",
    },
    {
        "standard": "Boutron I, Ravaud P (2018) — spin/bóp méo kết quả nghiên cứu",
        "scope": "NTC-G7-6: chống spin trong tóm tắt và kết luận",
        "pmid": "29531025",
        "doi": "10.1073/pnas.1710755115",
    },
)

#: 10/12/2026 (Q8 của tools/lop_quy_chuan.py — bác sĩ: «Hãy đảm bảo hệ thống đã đạt tất cả các tiêu chuẩn quốc tế
#: cho nghiên cứu y khoa»): chuẩn báo cáo mà hệ THI HÀNH ở bản thảo (K18 — chuẩn đề cương đổi sang chuẩn bài báo qua
#: tieu_chi_ban_thao.CHUAN_BAN_THAO; biến thể thiết kế áp cả cho bản thảo từ 05/12/2026).
#: Mỗi dòng: (tên chuẩn, PMID, DOI, phạm vi) — đã đối chiếu PubMed 10/12/2026; Q6 đòi sổ quy chuẩn gắn G7 cho
#: đúng các chuẩn này và ngược lại, Q8 đòi mọi chuẩn mã thi hành có trong sổ.
_CHUAN_THI_HANH_BAN_THAO = (
    ('RECORD 2015', '26440803', '10.1371/journal.pmed.1001885',
     'chuẩn báo cáo hệ thi hành ở bản thảo (K18 · biến thể thiết kế)'),
    ('CONSORT-ROUTINE 2021', '33926904', '10.1136/bmj.n857',
     'chuẩn báo cáo hệ thi hành ở bản thảo (K18 · biến thể thiết kế)'),
    ('CROSS 2021', '33886027', '10.1007/s11606-021-06737-1',
     'chuẩn báo cáo hệ thi hành ở bản thảo (K18 · biến thể thiết kế)'),
    ('COSMIN 2021', '33818733', '10.1007/s11136-021-02822-4',
     'chuẩn báo cáo hệ thi hành ở bản thảo (K18 · biến thể thiết kế)'),
    ('COREQ 2007', '17872937', '10.1093/intqhc/mzm042',
     'chuẩn báo cáo hệ thi hành ở bản thảo (K18 · biến thể thiết kế)'),
    ('SRQR 2014', '24979285', '10.1097/ACM.0000000000000388',
     'chuẩn báo cáo hệ thi hành ở bản thảo (K18 · biến thể thiết kế)'),
    ('SQUIRE 2.0', '26369893', '10.1136/bmjqs-2015-004411',
     'chuẩn báo cáo hệ thi hành ở bản thảo (K18 · biến thể thiết kế)'),
    ('StaRI 2017', '28264797', '10.1136/bmj.i6795',
     'chuẩn báo cáo hệ thi hành ở bản thảo (K18 · biến thể thiết kế)'),
    ('TARGET 2025', '40903028', '10.1136/bmj-2025-087179',
     'chuẩn báo cáo hệ thi hành ở bản thảo (K18 · biến thể thiết kế)'),
    ('RECORD-PE 2018', '30429167', '10.1136/bmj.k3532',
     'chuẩn báo cáo hệ thi hành ở bản thảo (K18 · biến thể thiết kế)'),
    ('ACCORD 2024', '38261576', '10.1371/journal.pmed.1004326',
     'chuẩn báo cáo hệ thi hành ở bản thảo (K18 · biến thể thiết kế)'),
    ('CHEERS 2022', '35017145', '10.1136/bmj-2021-067975',
     'chuẩn báo cáo hệ thi hành ở bản thảo (K18 · biến thể thiết kế)'),
    ('TREND 2004', '14998794', '10.2105/ajph.94.3.361',
     'chuẩn báo cáo hệ thi hành ở bản thảo (K18 · biến thể thiết kế)'),
    ('CARE 2013', '24228906', '10.1186/1752-1947-7-223',
     'chuẩn báo cáo hệ thi hành ở bản thảo (K18 · biến thể thiết kế)'),
    ('CONSORT Cluster 2012', '22951546', '10.1136/bmj.e5661',
     'chuẩn báo cáo hệ thi hành ở bản thảo (K18 · biến thể thiết kế)'),
    ('CONSORT NI 2012', '23268518', '10.1001/jama.2012.87802',
     'chuẩn báo cáo hệ thi hành ở bản thảo (K18 · biến thể thiết kế)'),
    ('STARD-AI 2025', '40954311', '10.1038/s41591-025-03953-8',
     'chuẩn báo cáo hệ thi hành ở bản thảo (K18 · biến thể thiết kế)'),
    ('CONSORT-AI 2020', '32908283', '10.1038/s41591-020-1034-x',
     'chuẩn báo cáo hệ thi hành ở bản thảo (K18 · biến thể thiết kế)'),
    ('TRIPOD-LLM 2025', '39779929', '10.1038/s41591-024-03425-5',
     'chuẩn báo cáo hệ thi hành ở bản thảo (K18 · biến thể thiết kế)'),
    ('STROBE-Equity 2025', '40903054', '10.1136/bmj-2024-083882',
     'chuẩn báo cáo hệ thi hành ở bản thảo (K18 · biến thể thiết kế)'),
    # 22/12/2026 — bài báo ước lượng tỷ lệ hiện mắc/mới mắc; mức chặn theo đợt DC-20261222-STROBE-EPIC
    ('STROBE-EPIC 2026', '42475690', '10.7326/ANNALS-25-02412',
     'bài báo cắt ngang ước lượng tỷ lệ hiện mắc/mới mắc (K18, cộng thêm vào STROBE)'),
    # 13/12/2026 — phần mở rộng có điều kiện (⚪ khi kích hoạt, chưa có bảng mục)
    ('CONSORT-PRO 2013', '23443445', '10.1001/jama.2013.879',
     'bài báo thử nghiệm có kết cục do người bệnh báo cáo (K18, có điều kiện)'),
    ('CONSORT Pilot 2016', '27777223', '10.1136/bmj.i5239',
     'bài báo thử nghiệm ngẫu nhiên thí điểm/khả thi (K18, có điều kiện)'),
    ('SAGER 2016', '29451543', '10.1186/s41073-016-0007-6',
     'báo cáo giới tính và giới (K18, có điều kiện)'),
    ('GRIPP2 2017', '28768629', '10.1136/bmj.j3453',
     'báo cáo sự tham gia của người bệnh/công chúng (K18, có điều kiện)'),
    ('CHART 2025', '40745595', '10.1186/s12916-025-04274-w',
     'bài báo nghiên cứu chatbot AI tư vấn sức khoẻ (K18, có điều kiện)'),
    ('CONSORT-SW 2018', '30413417', '10.1136/bmj.k1614',
     'chuẩn báo cáo hệ thi hành ở bản thảo (K18 · biến thể thiết kế)'),
    ('PRIOR 2022', '35944924', '10.1136/bmj-2022-070849',
     'chuẩn báo cáo hệ thi hành ở bản thảo (K18 · biến thể thiết kế)'),
    ('CONSORT crossover 2019', '31366597', '10.1136/bmj.l4378',
     'chuẩn báo cáo hệ thi hành ở bản thảo (K18 · biến thể thiết kế)'),
    ('CONSORT factorial 2023', '38051324', '10.1001/jama.2023.19793',
     'chuẩn báo cáo hệ thi hành ở bản thảo (K18 · biến thể thiết kế)'),
    ('STROBE-MR 2021', '34698778', '10.1001/jama.2021.18236',
     'chuẩn báo cáo hệ thi hành ở bản thảo (K18 · biến thể thiết kế)'),
    ('GRRAS 2011', '21130355', '10.1016/j.jclinepi.2010.03.002',
     'chuẩn báo cáo hệ thi hành ở bản thảo (K18 · biến thể thiết kế)'),
    ('CENT 2015', '25976398', '10.1136/bmj.h1738',
     'chuẩn báo cáo hệ thi hành ở bản thảo (K18 · biến thể thiết kế)'),
    ('PRISMA-ScR 2018', '30178033', '10.7326/M18-0850',
     'chuẩn báo cáo hệ thi hành ở bản thảo (K18 · biến thể thiết kế)'),
    ('PRISMA-NMA 2015', '26030634', '10.7326/M14-2385',
     'chuẩn báo cáo hệ thi hành ở bản thảo (K18 · biến thể thiết kế)'),
    ('JBI 2015 (umbrella reviews)', '26360830', '10.1097/XEB.0000000000000055',
     'chuẩn báo cáo hệ thi hành ở bản thảo (K18 · biến thể thiết kế)'),
    ('JBI 2020 (scoping reviews)', '33038124', '10.11124/JBIES-20-00167',
     'chuẩn báo cáo hệ thi hành ở bản thảo (K18 · biến thể thiết kế)'),
    ('GRAMMS (O\'Cathain và cs., 2008)', '18416914', '10.1258/jhsrp.2007.007074',
     'chuẩn báo cáo hệ thi hành ở bản thảo nghiên cứu hỗn hợp (K18)'),
)
_STANDARDS_BASIS = _STANDARDS_BASIS + tuple(
    {"standard": t, "scope": p, "pmid": m, "doi": d} for t, m, d, p in _CHUAN_THI_HANH_BAN_THAO)


# ════════════════════════════════════════════════════════════════════════════
# Tiện ích
# ════════════════════════════════════════════════════════════════════════════

def _duong_dan_bao_cao(p: Any) -> str:
    """Đường dẫn ghi vào báo cáo — tương đối theo gốc repo (cong_song.duong_dan_bao_cao; import lười như các chỗ khác
    của tệp này)."""
    import cong_song as CS  # noqa: PLC0415

    return CS.duong_dan_bao_cao(p)


def _present(value: Any) -> bool:
    if value is None:
        return False
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return True
    if isinstance(value, str):
        text = PC.chu_sach(value).strip()
        if not text:
            return False
        return not any(m in text.upper() for m in _PLACEHOLDER_MARKERS)
    if isinstance(value, Mapping):
        return any(_present(v) for v in value.values())
    if isinstance(value, (list, tuple, set)):
        return any(_present(v) for v in value)
    return True


def _read_json(path: Path) -> Dict[str, Any]:
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return data if isinstance(data, dict) else {}


def _g7_meta(meta: Mapping[str, Any]) -> Mapping[str, Any]:
    gp = meta.get("gate_params")
    if not isinstance(gp, Mapping):
        return {}
    g7 = gp.get("G7")
    return g7 if isinstance(g7, Mapping) else {}


def _valid_iso_time(value: Any) -> bool:
    if not _present(value):
        return False
    try:
        datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return False
    return True


def _criterion(criterion_id: str, label: str, status: str,
               evidence: str, action: str = "") -> Dict[str, str]:
    return {"id": criterion_id, "label": label, "status": status,
            "evidence": evidence, "action": action}


_SO_MUC_HIEN_K18 = 6


def cham_k18_nop(text: str, design_code: Optional[str], meta: Optional[Mapping[str, Any]] = None) -> Dict[str, Any]:
    """K18 chế độ NỘP trên THÂN bài thảo G7 (08/12/2026) — cùng nguồn `kiem_ban_thao_tap_chi.k18(nop=True)` với lệnh
    kiểm tay. Cắt từ phụ lục bảng kiểm trở đi (như `run_g7_auto.ket_qua_k18_g7`: chữ của chính phụ lục không được tính
    là thân bài đã viết mục đó). Chuẩn riêng của biến thể (`gate_params.G1.bien_the_thiet_ke`) chấm cùng chuẩn cơ sở.
    Không xác định được thiết kế hay K18 lỗi ⇒ {"loi": …} — «chưa đo được», không bao giờ là đạt và cũng không là lỗi
    bản thảo."""
    try:
        import kiem_ban_thao_tap_chi as KB  # noqa: PLC0415 — import lười (mô-đun K18 nặng, chỉ cần khi chấm từ đĩa)
        import kiem_chuan_de_cuong_theo_muc as KCM  # noqa: PLC0415
        import tieu_chi_ban_thao as TCB  # noqa: PLC0415

        ma = KCM.S.canonical_design_code(str(design_code or ""))
        # Mã ngoài bảng chuẩn báo cáo: K18 chỉ đo được phần chuẩn Việt Nam («(không xác định)» không tính là chuẩn cơ
        # sở chưa đo) ⇒ có thể ra «đủ mục» giả — coi là chưa đo được.
        if not ma or ma not in KCM.S.REPORTING_STANDARDS:
            return {"loi": f"không xác định được thiết kế G1 (gate_params.G1.design={design_code!r}) — chưa đối chiếu "
                           "chuẩn báo cáo theo mục"}
        bien_the = KCM.bien_the_tu_meta(dict(meta or {})) or None
        return dict(KB.k18(TCB.than_bai(text), ma, nop=True, bien_the=bien_the))
    except Exception as exc:  # noqa: BLE001 — không đo được ≠ đạt, cũng ≠ bản thảo sai
        return {"loi": f"không chạy được K18: {type(exc).__name__}"}


def dung_ban_gui(out_dir: Path, study: str, text: str) -> tuple[str, str]:
    """(chữ bản gửi đi, lỗi dựng); ("", "") khi bản làm việc còn ô chờ — chưa có bản gửi đi để chấm."""
    if not text.strip() or "[CẦN" in text:
        return "", ""
    import ban_nop_g7 as BN  # noqa: PLC0415 — import lười

    try:
        return BN.ban_sach(text, Path(out_dir), study)[0], ""
    except Exception as exc:  # noqa: BLE001 — không dựng được bản gửi đi ≠ bản thảo sai, cũng ≠ đạt
        return "", f"không dựng được bản gửi đi: {type(exc).__name__}"


def cau_thieu_nguon(gui: str) -> List[str]:
    """Câu ở Giới thiệu, Phương pháp, Bàn luận của bản gửi đi dẫn số liệu, y văn hay hướng dẫn của người khác mà không
    có số tài liệu tham khảo (K10, K15 như đề cương nộp). 26/12/2026: 26 trong 59 bài thử có câu «một giả thuyết được
    nêu trong y văn là …», «… theo hướng dẫn hiện hành» không nguồn mà cổng vẫn đạt, vì A12 chỉ xét tài liệu đã dẫn."""
    if not gui:
        return []
    import kiem_de_cuong_nop_hoi_dong as KDC  # noqa: PLC0415 — import lười
    import tieu_chi_ban_thao as TCB  # noqa: PLC0415 — import lười

    than = TCB.than_bai(gui)
    return KDC.loi_k10(than, bai_bao=True) + KDC.loi_k15(than, bai_bao=True)


def loi_chi_o_ban_gui(text: str, gui: str) -> List[str]:
    """Lỗi điền sai kiểu chỉ có ở bản gửi đi. 26/12/2026: bước rút Tóm tắt bỏ câu định tính của bài hỗn hợp, luật Q6 có
    sẵn nhưng chỉ chấm bản làm việc nên không báo. Tóm tắt tiếng Anh theo quy ước số tiếng Anh nên không xét."""
    if not gui:
        return []
    import kiem_ban_thao_tap_chi as KBT  # noqa: PLC0415 — import lười
    import quet_dien_sai_kieu as QDSK  # noqa: PLC0415 — import lười

    def nd(x: str) -> str:
        return re.sub(r" dòng \d+(?=:)", "", x)

    co = {nd(x) for x in QDSK.quet(text)}
    return [f"(bản gửi đi) {x}" for x in QDSK.quet(KBT.TOM_TAT_ANH.sub("", gui)) if nd(x) not in co]


def them_k18_ban_gui(k18: Dict[str, Any], out_dir: Path, study: str, text: str, design_code: Optional[str],
                     meta: Optional[Mapping[str, Any]] = None,
                     da_dung: Optional[tuple[str, str]] = None) -> Dict[str, Any]:
    """Kết quả K18 của bản thảo làm việc, cộng các mục còn thiếu ở BẢN GỬI ĐI (25/12/2026).

    K18 chỉ chấm bản làm việc nên dòng của máy cũng tính là bằng chứng, và mục rơi khi dọn thành bản gửi tạp chí
    không ai thấy: đo 59 bài giả lập có 9/3.033 mục như vậy. Bản làm việc còn ô chờ thì chưa có bản gửi đi để chấm."""
    if k18.get("loi") or "[CẦN" in text:
        return k18
    sach, loi = da_dung or dung_ban_gui(out_dir, study, text)
    gui = {"loi": loi} if loi else cham_k18_nop(sach, design_code, meta)
    if gui.get("loi"):
        return {**k18, "loi": f"bản gửi đi — {gui['loi']}"}
    da_bao = {str(x).split(" thiếu: ", 1)[0] for x in k18.get("vi_pham") or []}
    mat = [f"(bản gửi đi) {x}" for x in gui.get("vi_pham") or [] if str(x).split(" thiếu: ", 1)[0] not in da_bao]
    return {**k18, "vi_pham": [*(k18.get("vi_pham") or []), *mat]} if mat else k18


def trang_thai_k18_nop(k18: Mapping[str, Any], *, ban_nop: bool, tien_to: str = "") -> tuple[str, str]:
    """(status, evidence) phần K18 chế độ nộp của G7-AUTO-04.

    Còn mục thiếu: bản đã hết ô chờ (`ban_nop`) ⇒ BLOCK; còn ô chờ ⇒ REVIEW (chưa tự nhận là bản nộp — sẽ CHẶN khi hết
    ô chờ mà vẫn thiếu). Chuẩn CƠ SỞ của thiết kế/biến thể chưa có tiêu chí, mục «chưa đo được» hoặc K18 không ra dòng
    nào ⇒ REVIEW. Chỉ PASS khi mọi mục đạt/không áp dụng (cảnh báo K18 và chuẩn CÓ ĐIỀU KIỆN chưa đo không chặn — ghi
    ⚪, cùng luật bộ phán giả lập `kiem_gia_lap_16.kiem_chuan_bao_cao`)."""
    dau = f"{tien_to}; " if tien_to else ""
    if k18.get("loi"):
        return "REVIEW", f"{dau}K18 chế độ nộp chưa đo được: {k18['loi']} — không tính là đạt"
    vi_pham = [str(x) for x in (k18.get("vi_pham") or [])]
    tom_tat = k18.get("tom_tat") or {}
    tom = "; ".join(f"{c}: " + ", ".join(f"{k}={n}" for k, n in sorted((v or {}).items()))
                    for c, v in sorted(tom_tat.items()))
    if vi_pham:
        ds = " · ".join(x if len(x) <= 160 else x[:159] + "…" for x in vi_pham[:_SO_MUC_HIEN_K18])
        them = f" (+{len(vi_pham) - _SO_MUC_HIEN_K18} mục)" if len(vi_pham) > _SO_MUC_HIEN_K18 else ""
        if ban_nop:
            return "BLOCK", f"{dau}K18 chế độ nộp: {len(vi_pham)} mục chuẩn báo cáo còn THIẾU — {ds}{them}"
        return "REVIEW", (f"{dau}bản thảo còn ô chờ — K18 chế độ nộp: {len(vi_pham)} mục còn thiếu (CHẶN khi hết ô chờ "
                          f"mà vẫn thiếu) — {ds}{them}")
    if not tom_tat:
        return "REVIEW", f"{dau}K18 chế độ nộp không ra kết quả theo mục nào — chưa đo được, không tính là đạt"
    co_so = [str(c) for c in (k18.get("chuan_co_so_chua_do") or [])]
    if co_so:
        return "REVIEW", (f"{dau}K18 chế độ nộp: chuẩn báo cáo của thiết kế CHƯA ĐO ĐƯỢC (chưa có tiêu chí tự động): "
                          f"{', '.join(co_so)} — không tính là đạt; đối chiếu tay từng mục ({tom})")
    chua_do = sum(int((v or {}).get("chua_do") or 0) for v in tom_tat.values())
    if chua_do:
        return "REVIEW", f"{dau}K18 chế độ nộp: {chua_do} mục CHƯA ĐO ĐƯỢC — không tính là đạt ({tom})"
    dieu_kien = [str(c) for c in (k18.get("chuan_dieu_kien_chua_do") or [])]
    ghi = f"; ⚪ chuẩn có điều kiện chưa đo (không tính đạt, không chặn): {', '.join(dieu_kien)}" if dieu_kien else ""
    return "PASS", f"{dau}K18 chế độ nộp: đủ mục chuẩn báo cáo của thiết kế ({tom}){ghi}"


def count_placeholders(text: str) -> Dict[str, int]:
    """Đếm ô còn trống trong bản thảo HIỆN TẠI (bản trên đĩa, không phải bản mẫu)."""
    return {
        "total": len(re.findall(r"\[CẦN", text)),
        "results": len(re.findall(r"\[CẦN KẾT QUẢ THẬT", text)),
        "methods": len(re.findall(r"\[CẦN", _section(text, "II. PHƯƠNG PHÁP", "III. KẾT QUẢ"))),
        "results_section": len(re.findall(r"\[CẦN", _section(text, "III. KẾT QUẢ", "IV. BÀN LUẬN"))),
    }


_CHUA_CO_TT = re.compile(r"^(?P<nhan>.*[:=|][*_\s]*|[ \t*_]*(?:\(\d+\)[*_\s]*)?)chưa có thông tin\b", re.I)


def nhan_chua_co_thong_tin(text: str) -> List[str]:
    """Dòng bản thảo có nhãn mà nội dung là «chưa có thông tin»: người viết đã xoá ô [CẦN…] nhưng chưa viết gì.

    23/12/2026: bài tổng quan để trống trích dẫn của các nguồn đưa vào (PRISMA 2020 mục 17) kiểu này vẫn qua cổng."""
    ra = []
    for d in text.splitlines():
        m = _CHUA_CO_TT.match(d)
        if m:
            ra.append(re.sub(r"[*_`]+", "", m["nhan"]).strip(" :=|")[:80] or "dòng không có nội dung")
    return ra


def _section(text: str, start_marker: str, end_marker: str) -> str:
    """Cắt một mục của bản thảo (rỗng nếu không tìm thấy)."""
    i = text.find(start_marker)
    if i < 0:
        return ""
    j = text.find(end_marker, i)
    return text[i:j] if j > i else text[i:]


_DONG_TRONG = re.compile(r"\n[ \t]*\n")


def _khoi_can(text: str) -> tuple[list[tuple[int, int]], list[int]]:
    """(khoảng các ô [CẦN …] ĐÃ ĐÓNG, vị trí các «[CẦN» KHÔNG đóng trong cùng đoạn).

    Đếm độ lồng ngoặc vuông («[CẦN — tài trợ …; IRB: [CẦN SỐ IRB THẬT]; …]» là MỘT ô) và KHÔNG vượt dòng trống: ô chưa
    đóng trong đoạn của nó là lỗi cấu trúc, không phải ô kéo dài tới «]» gần nhất ở nhiều đoạn sau."""
    text = text or ""
    dong_khoang: list[tuple[int, int]] = []
    ho: list[int] = []
    i = 0
    while True:
        k = text.find("[CẦN", i)
        if k < 0:
            return dong_khoang, ho
        m = _DONG_TRONG.search(text, k)
        het_doan = m.start() if m else len(text)
        do_long, dong = 0, None
        for j in range(k, het_doan):
            if text[j] == "[":
                do_long += 1
            elif text[j] == "]":
                do_long -= 1
                if do_long == 0:
                    dong = j
                    break
        if dong is None:
            ho.append(k)
            i = k + 4
        else:
            dong_khoang.append((k, dong + 1))
            i = dong + 1


def strip_placeholder_blocks(text: str) -> str:
    """Bỏ nội dung nằm TRONG nhãn [CẦN …] trước khi soi khẳng định.

    Nội dung trong nhãn là CHỈ DẪN cho bác sĩ ("KHÔNG được viết 'nghiên cứu được
    Hội đồng Đạo đức phê duyệt' trước khi việc đó xảy ra"), không phải khẳng định
    của bản thảo. Không bóc ra thì chính lời cảnh báo lại bị bắt là vi phạm — đã
    xảy ra thật khi chạy thử bản vá đầu tiên.

    VÁ 04/10/2026 (soát từng cổng, G7 — phát hiện bổ sung của phản biện): bản cũ `\\[CẦN.*?\\]` + DOTALL — một ô
    «[CẦN …» quên đóng ngoặc kéo phần bị bóc tới «]» gần nhất (thường là trích dẫn «[1]» nhiều đoạn sau) ⇒ mọi khẳng
    định nằm giữa («Đề tài đã được Hội đồng Đạo đức phê duyệt. SAP đã được khóa…») bị che khỏi G7-AUTO-06. Nay chỉ bóc
    ô ĐÃ ĐÓNG trong cùng đoạn (đếm ngoặc lồng); ô không đóng GIỮ NGUYÊN để khẳng định phía sau vẫn bị soi và
    `o_can_chua_dong` báo lỗi cấu trúc.
    """
    text = text or ""
    khoang, _ho = _khoi_can(text)
    phan, truoc = [], 0
    for a, b in khoang:
        phan.append(text[truoc:a])
        phan.append(" ")
        truoc = b
    phan.append(text[truoc:])
    return "".join(phan)


def o_can_chua_dong(text: str) -> List[str]:
    """Các ô «[CẦN …» không đóng ngoặc trong đoạn của nó (trích ≤ 60 ký tự) — lỗi cấu trúc bản thảo."""
    text = text or ""
    return [text[k:k + 60].replace("\n", " ") for k in _khoi_can(text)[1]]


def _chuan_hoa_chinh_ta(text: str) -> str:
    """NFC + đưa dấu thanh kiểu cũ/mới về MỘT kiểu (khoá → khóa, hoà → hòa, thuý → thúy) trước khi so mẫu.

    VÁ 04/10/2026 (soát từng cổng, G7-02): mẫu «khóa» không khớp «khoá» (cả repo dùng lẫn hai cách gõ) nên câu
    «SAP đã được khoá trước khi xem dữ liệu» lọt qua lớp phòng thủ cuối."""
    text = unicodedata.normalize("NFC", str(text or ""))
    for cu, moi in (("oá", "óa"), ("oà", "òa"), ("oả", "ỏa"), ("oã", "õa"), ("oạ", "ọa"),
                    ("oé", "óe"), ("oè", "òe"), ("oẻ", "ỏe"), ("oẽ", "õe"), ("oẹ", "ọe"),
                    ("uý", "úy"), ("uỳ", "ùy"), ("uỷ", "ủy"), ("uỹ", "ũy"), ("uỵ", "ụy")):
        text = text.replace(cu, moi).replace(cu.upper(), moi.upper()).replace(cu.capitalize(), moi.capitalize())
    return text


def find_unsupported_claims(text: str, signals: Mapping[str, bool]) -> List[str]:
    """Câu khẳng định điều CHƯA có bằng chứng ở cổng trước.

    Đây là lớp phòng thủ cuối cùng trước khi bản thảo rời hệ thống: kể cả khi bác
    sĩ tự gõ vào, "nghiên cứu được Hội đồng Đạo đức phê duyệt" mà không có G2 thật
    vẫn phải bị chặn.
    """
    body = strip_placeholder_blocks(_chuan_hoa_chinh_ta(text or ""))
    found: List[str] = []
    for pattern, signal, human in _UNSUPPORTED_CLAIM_PATTERNS:
        if re.search(_chuan_hoa_chinh_ta(pattern), body, re.IGNORECASE) and not signals.get(signal) \
                and human not in found:
            found.append(human)
    return found


def _gate_present(cp: Mapping[str, Any]) -> bool:
    """Checkpoint có tồn tại và KHÔNG ở trạng thái chặn (chỉ còn để tương thích; bộ chấm KHÔNG dùng — G7-01)."""
    return bool(cp) and not GC.is_blocked(dict(cp))


def _goc_repo(out_dir: Path, repo_root: Optional[Path]) -> Path:
    """Gốc repo chứa exports/<mã>: tham số tường minh > suy từ out_dir (…/exports/<mã>) > repo của công cụ."""
    if repo_root is not None:
        return Path(repo_root)
    out_dir = Path(out_dir)
    return out_dir.parent.parent if out_dir.parent.name == "exports" else Path(__file__).resolve().parents[1]


def g2_da_duyet(study: str, out_dir: Path, repo_root: Optional[Path] = None) -> tuple[bool, str]:
    """(G2 đã được IRB duyệt?, bằng chứng) — chữ ký sổ cái G2 khớp gói đạo đức HIỆN TẠI và
    gate_contract.g2_quality_contract_satisfied (hạn hiệu lực, phiên bản protocol/ICF, attestation đã ký).

    ĐÚNG phép kiểm mà G5, chốt khoá phân tích (kiem_khoa_phan_tich, G6), run_g7_auto và G10 dùng — điều phối thống nhất
    (04/10/2026): «G2 đã duyệt» phải mang MỘT nghĩa ở mọi cổng sau. Bộ chấm G2 sống (cong_song) đánh giá cả CHẤT LƯỢNG
    HỒ SƠ theo luật HIỆN HÀNH — phê duyệt IRB thật, chữ ký còn khớp, không vì luật hồ sơ mới mà thành «chưa duyệt»."""
    out_dir = Path(out_dir)
    root = _goc_repo(out_dir, repo_root)
    if not GC.ledger_approved("G2", study, out_dir / f"G2_A3_ETHICS_PACKAGE_{study}.md", repo_root=root):
        return False, "chưa có chữ ký sổ cái G2 (IRB) khớp gói đạo đức hiện tại"
    if not GC.g2_quality_contract_satisfied(_read_json(out_dir / "G2_checkpoint.json"), GC.load_study_meta(out_dir),
                                            study=study, out_dir=out_dir):
        return False, "hợp đồng chất lượng G2 chưa đạt (hết hạn / lệch phiên bản protocol-ICF / attestation)"
    return True, "chữ ký sổ cái + hợp đồng chất lượng G2 (cùng phép kiểm G5/G6/G10)"


def tien_de_song(study: str, out_dir: Path, repo_root: Optional[Path] = None) -> Dict[str, Dict[str, str]]:
    """{cổng: {status: PASS|REVIEW|BLOCK, evidence}} — chấm SỐNG G0–G6 bằng bộ chấm của chính cổng đó (cong_song).

    VÁ 04/10/2026 (soát từng cổng, G7-01): bản cũ coi «checkpoint tồn tại và không có needs_input.blocked» là đạt — mà
    run_g1/run_g2/run_g4/run_g6 KHÔNG ghi needs_input ⇒ G7 PASS khi G1 bị chặn, G2 chưa phê duyệt, G4 chưa ký SAP, không
    có G5, G6 quality BLOCKED. Nay mỗi cổng phải PASS_* thật (chữ ký + chất lượng do bộ chấm của cổng đó phán). Riêng G2
    (cổng cứng có sổ cái): đạt khi `g2_da_duyet` — cùng hợp đồng mà G5/G6/G10 dùng; không đạt thì mức chặn lấy theo
    bộ chấm G2 sống. G4/G5: hợp đồng của gate_contract VỐN LÀ chấm sống nên trùng nghĩa."""
    import cong_song as CS  # noqa: PLC0415 — import lười
    out_dir = Path(out_dir)
    ket: Dict[str, Dict[str, str]] = {}
    for g in ("G0", "G1", "G2", "G3", "G4", "G5", "G6"):
        s = CS.trang_thai_song(g, study, out_dir, repo_root=repo_root)
        muc = s.get("muc")
        if g == "G2":
            ok, ly_do = g2_da_duyet(study, out_dir, repo_root)
            ket[g] = {"status": "PASS" if ok else "BLOCK" if muc == "BLOCKED" else "REVIEW",
                      "evidence": f"G2: {ly_do} (bộ chấm G2 sống: {s.get('status')})"}
            continue
        ket[g] = {"status": "PASS" if muc == "PASS" else "BLOCK" if muc == "BLOCKED" else "REVIEW",
                  "evidence": f"{g}={s.get('status')}"}
    return ket


# Nơi G6 ghi tóm tắt phân tích: Python CLI (run_stats_analysis.py → exports/<mã>/) và đường R (khối cuối 03_analysis.R
# → 06_phan_tich_R/output/). VÁ 04/10/2026 (điều phối G6↔G7): bản đầu chỉ tìm ở gốc đề tài ⇒ đề tài phân tích bằng R
# (cắt ngang/thứ bậc như C1a) không bao giờ có «kết quả thật».
TOM_TAT_G6 = ("G6_analysis_summary.json", "06_ket_qua/G6_analysis_summary.json",
              "06_phan_tich_R/output/G6_analysis_summary.json")


def _thoi_diem(v: Any) -> Optional[datetime]:
    """ISO-8601 → datetime GIỜ ĐỊA PHƯƠNG không múi (để so được bản có/không múi giờ); hỏng ⇒ None."""
    try:
        d = datetime.fromisoformat(str(v or "").strip())
    except ValueError:
        return None
    return d.astimezone().replace(tzinfo=None) if d.tzinfo else d


def _cham_mot_tom_tat(p: Path, manifest: Mapping[str, Any], moc_khoa: datetime, so_ban_thao: set,
                      out_dir: Path) -> Dict[str, str]:
    ten = p.relative_to(out_dir).as_posix()
    tt = _read_json(p)
    if not tt:
        return {"status": "REVIEW", "evidence": f"{ten} không đọc được"}
    sha_tt = (tt.get("data_lock") or {}).get("sha256") if isinstance(tt.get("data_lock"), dict) else None
    sha_tt = sha_tt or tt.get("locked_data_sha256")
    sha_khoa = manifest.get("sha256")
    if sha_tt and sha_khoa and str(sha_tt).lower() != str(sha_khoa).lower():
        return {"status": "BLOCK", "evidence": f"{ten} phân tích trên dataset KHÁC bản khoá hiện hành (sha256 lệch) — "
                                               "chạy lại phân tích trên dữ liệu đã khoá, xoá tệp cũ"}
    if not sha_tt:
        # Không có dấu dữ liệu ⇒ dựa vào thời điểm sinh (ghi TRONG tệp; mtime chỉ là dự phòng, có thể bị dàn phẳng).
        sinh = _thoi_diem(tt.get("generated"))
        if sinh is None:
            try:
                import pipeline_freshness as PF  # noqa: PLC0415
                mtime_ngo = PF.mtime_khong_tin_duoc(out_dir)
            except Exception:  # noqa: BLE001
                mtime_ngo = "không kiểm được độ tin của mtime"
            if mtime_ngo:
                return {"status": "REVIEW", "evidence": f"{ten} không ghi sha256/thời điểm sinh và mtime không tin "
                                                        f"được ({mtime_ngo})"}
            sinh = datetime.fromtimestamp(p.stat().st_mtime)
        if sinh < moc_khoa:
            return {"status": "BLOCK", "evidence": f"{ten} sinh TRƯỚC thời điểm khoá dữ liệu"}
    try:
        n = int(tt.get("n_total"))
    except (TypeError, ValueError):
        return {"status": "REVIEW", "evidence": f"{ten} không có n_total đọc được"}
    if n not in so_ban_thao:
        return {"status": "REVIEW", "evidence": f"N phân tích = {n} ({ten}) KHÔNG thấy trong Tóm tắt/Kết quả — đối "
                                                "chiếu số liệu bản thảo với đầu ra G6"}
    return {"status": "PASS", "evidence": f"{ten} từ dataset khoá hiện hành; N = {n} khớp bản thảo"}


def doi_chieu_ket_qua_g6(study: str, out_dir: Path, manuscript_text: str,
                         repo_root: Optional[Path] = None) -> Dict[str, str]:
    """{status, evidence} — kết quả phân tích THẬT của G6 có mặt, từ ĐÚNG dataset đã khoá, và N khớp bản thảo (G7-05).

    Bản cũ chỉ hỏi «có G6_checkpoint» + cờ results_final — script G6 sinh ra là có checkpoint, chưa chạy phân tích nào
    vẫn đạt; số liệu trong bản thảo không được đối chiếu với đầu ra phân tích. Nay: (1) có tóm tắt G6 ở một trong
    TOM_TAT_G6; (2) dữ liệu đã khoá (DATA_LOCK_manifest LOCKED_FOR_ANALYSIS + locked_at); (3) mỗi tóm tắt mang sha256
    TRÙNG bản khoá hiện hành — vắng dấu thì thời điểm sinh phải SAU khoá (khoá lại cùng dữ liệu không làm mất hiệu lực
    kết quả cũ vì dấu nội dung trùng); (4) N phân tích có mặt trong Tóm tắt/Kết quả. Một tóm tắt cũ từ dataset khác còn
    nằm đó ⇒ CHẶN (nguy cơ chép số cũ vào bản thảo)."""
    out_dir = Path(out_dir)
    ung_vien = [out_dir / rel for rel in TOM_TAT_G6 if (out_dir / rel).is_file()]
    if not ung_vien:
        return {"status": "REVIEW",
                "evidence": "thiếu G6_analysis_summary.json — Python CLI (run_stats_analysis.py) ghi ở exports/<mã>/, "
                            "đường R ghi ở 06_phan_tich_R/output/ (khối cuối 03_analysis.R) — chưa có kết quả phân "
                            "tích thật để đối chiếu"}
    manifest = _read_json(out_dir / "DATA_LOCK_manifest.json")
    moc_khoa = _thoi_diem(manifest.get("locked_at"))
    if manifest.get("status") != "LOCKED_FOR_ANALYSIS" or moc_khoa is None:
        return {"status": "BLOCK", "evidence": "có kết quả phân tích mà dữ liệu chưa khoá (DATA_LOCK_manifest)"}
    noi = "\n".join(_section(manuscript_text or "", s, e) for s, e in (("TÓM TẮT", "I. GIỚI THIỆU"),
                                                                         ("III. KẾT QUẢ", "IV. BÀN LUẬN")))
    so_ban_thao = {int(x.replace(".", "").replace(",", ""))
                   for x in re.findall(r"\b\d{1,3}(?:[.,]\d{3})+\b|\b\d+\b", noi)}
    ket = [_cham_mot_tom_tat(p, manifest, moc_khoa, so_ban_thao, out_dir) for p in ung_vien]
    # 08/12/2026 (G6 phương án b — nhãn thăm dò + p hiệu chỉnh sang G7): G6 đã tính khối đa so sánh SAP §8; bản thảo
    # bỏ p hiệu chỉnh hay bỏ nhãn thăm dò là KHÔNG chép đúng đầu ra G6 (NTC-G7-1) — cùng tiêu chí G7-AUTO-03.
    dss = doi_chieu_da_so_sanh_g6(out_dir, manuscript_text)
    if dss is not None:
        ket.append(dss)
    # 23/12/2026: số người «được ngẫu nhiên hoá» trong lời văn phải là số của sổ sàng lọc
    nn = doi_chieu_so_ngau_nhien(out_dir, study, manuscript_text)
    if nn is not None:
        ket.append(nn)
    # 24/12/2026: thiết kế mà mỗi người là đối chứng của chính mình — chỗ nào đếm người thì phải là số người
    dn = doi_chieu_tu_doi_chung(out_dir, study, manuscript_text)
    if dn is not None:
        ket.append(dn)
    # 24/12/2026: số người phân tích của TỪNG nhóm ở sơ đồ tuyển chọn phải là số của bảng kết quả
    ln = doi_chieu_luong_theo_nhom(out_dir, study)
    if ln is not None:
        ket.append(ln)
    for muc in ("BLOCK", "REVIEW"):
        xau = [k["evidence"] for k in ket if k["status"] == muc]
        if xau:
            return {"status": muc, "evidence": "; ".join(xau)}
    return {"status": "PASS", "evidence": "; ".join(k["evidence"] for k in ket)}


_NGAU_NHIEN_RE = (
    re.compile(r"(\d[\d.]*)\s+(?:người|bệnh nhân)(?:\s+(?:bệnh|tham gia))?\s+(?:đã\s+)?được\s+"
               r"(?:phân bổ\s+)?ngẫu nhiên"),
    re.compile(r"ngẫu nhiên h(?:oá|óa)\s+(\d[\d.]*)\s+(?:người|bệnh nhân)"),
)


def doi_chieu_so_ngau_nhien(out_dir: Path, study: str, manuscript_text: str) -> Optional[Dict[str, str]]:
    """Mỗi «N người được (phân bổ) ngẫu nhiên» của thân bài phải là tổng hoặc một nhánh của sổ sàng lọc đã kiểm; None
    khi không có sổ dùng được hoặc biến thể không ngẫu nhiên hoá từng người.

    23/12/2026 (đọc như phản biện): Tóm tắt viết «Trong 708 người được ngẫu nhiên hoá» khi sổ ghi 769 người được phân bổ
    và 708 người được phân tích — giấu 61 người mất sau ngẫu nhiên hoá (CONSORT 2025 mục 22a), và mọi cổng vẫn xanh."""
    import run_g7_auto as G7  # noqa: PLC0415 — import lười, tránh vòng import

    so = G7.so_phan_bo_ngau_nhien_g7(Path(out_dir), study)
    if not so:
        return None
    than = _chuan_hoa_chinh_ta((manuscript_text or "").split("## TÀI LIỆU THAM KHẢO")[0])
    dung = {so["tong"], *so["nhanh"]}
    lech = sorted({m[1].rstrip(".") for mau in _NGAU_NHIEN_RE for m in mau.finditer(than)
                   if int(m[1].replace(".", "")) not in dung})
    if lech:
        return {"status": "BLOCK", "evidence": (
            f"bản thảo viết {', '.join(lech)} người được ngẫu nhiên hoá, sổ sàng lọc ghi {so['tong']} "
            f"({' + '.join(str(x) for x in so['nhanh'])}) — số được phân tích phải viết là «được phân tích»")}
    return {"status": "PASS", "evidence": f"số người ngẫu nhiên hoá khớp sổ sàng lọc ({so['tong']})"}


_SO_NGUOI_RE = re.compile(r"(?<![\d.,/])(\d[\d.]*)\s+(?:người|bệnh nhân|ca bệnh)\b")


def doi_chieu_tu_doi_chung(out_dir: Path, study: str, manuscript_text: str) -> Optional[Dict[str, str]]:
    """Thiết kế tự đối chứng (ca bắt chéo): mỗi người cho nhiều dòng dữ liệu. Số người trong bài và ở bước cuối của sơ
    đồ tuyển chọn phải là `tu_doi_chung.n_nguoi` của tóm tắt G6, không phải số dòng; sơ đồ không có nhánh người chứng.
    None khi tóm tắt không có khối đó hoặc mỗi người chỉ một dòng.

    24/12/2026 (đọc trọn bài ca bắt chéo như phản biện): 298 người bệnh × 3 cửa sổ in thành «894 người được phân tích»,
    sơ đồ kể thêm 736 «chứng tiềm năng» không hề được tuyển; mọi cổng vẫn xanh vì N = 894 khớp `n_total`."""
    import run_g7_auto as G7  # noqa: PLC0415 — import lười, tránh vòng import

    tu = G7._tu_doi_chung_g6(_read_json(Path(out_dir) / "G6_analysis_summary.json"))
    if not tu or tu["n_dong"] == tu["n_nguoi"]:
        return None
    loi = []
    nhanh = ((G7._so_do_luong_goc_g7(Path(out_dir), study) or {}).get("nhanh") or {})
    if rieng := [t for t in nhanh if t]:
        loi.append(f"sơ đồ tuyển chọn có nhánh {', '.join(f'«{t}»' for t in rieng)} trong khi mỗi {tu['nguoi']} là đối "
                   "chứng của chính mình")
    chinh = [b["n"] for b in nhanh.get("", []) if b["loai"] == "chinh" and type(b["n"]) is int]
    if chinh and chinh[-1] != tu["n_nguoi"]:
        loi.append(f"bước cuối của sơ đồ tuyển chọn ghi {chinh[-1]}, phân tích trên {tu['n_nguoi']} {tu['nguoi']}")
    than = _chuan_hoa_chinh_ta((manuscript_text or "").split("## TÀI LIỆU THAM KHẢO")[0])
    if any(int(m[1].replace(".", "") or 0) == tu["n_dong"] for m in _SO_NGUOI_RE.finditer(than)):
        loi.append(f"bản thảo gọi {tu['n_dong']} {tu['dong']} là {tu['n_dong']} người")
    if loi:
        return {"status": "BLOCK", "evidence": "; ".join(loi) + f" — cỡ mẫu là {tu['n_nguoi']} {tu['nguoi']}"}
    return {"status": "PASS", "evidence": f"số người trong bài và ở sơ đồ khớp kết quả phân tích ({tu['n_nguoi']})"}


#: nhánh của sơ đồ không phải nhóm so sánh của Bảng 1 (trình tự, bước, tổ hợp yếu tố, phần mẫu)
_NHANH_KHAC_NHOM = frozenset({"crossover", "stepped_wedge", "n_of_1", "factorial_rct", "case_cohort"})


def doi_chieu_luong_theo_nhom(out_dir: Path, study: str) -> Optional[Dict[str, str]]:
    """Số người được phân tích của từng nhánh ở sổ sàng lọc phải là số của từng nhóm trong tóm tắt G6 (bệnh–chứng: ca
    và chứng; thử nghiệm ngẫu nhiên: các nhóm phân bổ). None khi không có sổ theo nhánh, không có số theo nhóm, hoặc
    tổng hai bên khác nhau (dữ liệu thiếu, đã có phép so N).

    24/12/2026 (đọc bài liên quan di truyền như phản biện): sơ đồ ghi 480 ca và 480 chứng, Bảng 1 và mọi ước lượng tính
    trên 320 ca và 640 chứng; tổng cùng là 960 nên phép so N vẫn xanh."""
    import run_g7_auto as G7  # noqa: PLC0415 — import lười, tránh vòng import

    out_dir = Path(out_dir)
    ma, _ = G7.GC.resolve_design_code(out_dir)
    if ma not in ("case_control", "rct") or G7.bien_the_g7(out_dir) in _NHANH_KHAC_NHOM:
        return None
    so = G7._so_do_luong_goc_g7(out_dir, study)
    nhanh = [[b["n"] for b in ds if b["loai"] == "chinh"] for t, ds in ((so or {}).get("nhanh") or {}).items() if t]
    g6 = _read_json(out_dir / "G6_analysis_summary.json")
    dt = g6.get("dac_thu") if isinstance(g6.get("dac_thu"), dict) else {}
    bang = g6.get("theo_benh") if ma == "case_control" else g6
    bang = (bang.get("table1") or {}).get("n_per_group") if isinstance(bang, dict) else None
    nhom = ([dt["n_ca"], dt["n_chung"]] if ma == "case_control" and {"n_ca", "n_chung"} <= set(dt) else
            list(bang.values()) if isinstance(bang, dict) else [])
    if len(nhanh) < 2 or len(nhanh) != len(nhom) or not all(type(x) is int for x in nhom):
        return None
    cung_tong = [list(x) for x in zip(*nhanh) if sum(x) == sum(nhom)]
    if not cung_tong:
        return None
    if any(sorted(x) == sorted(nhom) for x in cung_tong):
        return {"status": "PASS", "evidence": "số người theo nhóm ở sơ đồ tuyển chọn khớp kết quả phân tích"}
    return {"status": "BLOCK", "evidence": (
        f"sơ đồ tuyển chọn ghi {' + '.join(map(str, cung_tong[-1]))} người được phân tích theo nhóm, kết quả phân tích "
        f"dùng {' + '.join(map(str, nhom))}: cùng tổng nhưng khác từng nhóm; kiểm lại sổ sàng lọc hoặc biến nhóm")}


# ── Đa so sánh SAP §8 sang bản thảo (08/12/2026 — G6 phương án b, phần «nhãn thăm dò + p hiệu chỉnh sang G7») ─────
# G6 (chay_sap_g6.khoi_da_so_sanh, cổng G6-AUTO-16) ghi vào chỉ mục khối `da_so_sanh`: p thô + p hiệu chỉnh của họ SAP
# đã cam kết, và danh sách phân tích phụ/nhóm nhỏ có p mà ngoài họ (`tham_do`). Bộ sinh G7 chép bảng p hiệu chỉnh và
# gắn nhãn thăm dò trên dòng tiêu đề của từng phân tích thăm dò; cổng G7 đối chiếu lại với chỉ mục. Hai chuỗi dưới đây
# là NGUỒN DUY NHẤT — run_g7_auto import từ đây (không chép tay).
TEP_SAP_KET_QUA_G6 = "G6_SAP_ket_qua.json"
NHAN_THAM_DO_G6 = ("Phân tích thăm dò: p chưa hiệu chỉnh đa so sánh — chỉ tạo giả thuyết, không dùng để kết luận "
                   "xác nhận")
TIEU_DE_DA_SO_SANH_G6 = "Hiệu chỉnh đa so sánh theo SAP"
TEN_PP_DA_SO_SANH = {"bonferroni": "Bonferroni", "holm": "Holm", "bh": "FDR Benjamini–Hochberg"}


def so_p_ban_thao(v: Any) -> Optional[str]:
    """Cách bản thảo IN một p của chỉ mục G6: chuỗi nguyên văn (repr) rồi quy ước số tiếng Việt — cùng đường với bộ
    sinh (`_p_g6` → `hien_so_g6`). Không phải số hữu hạn 0–1 ⇒ None."""
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or not 0 <= v <= 1:
        return None
    if v == 0:  # tệp G6 làm tròn p về 0 ⇒ bộ sinh in theo ngưỡng
        return "< 0,001"
    import quet_dien_sai_kieu as QDSK  # noqa: PLC0415

    return QDSK.viet_hoa_so(repr(v) if isinstance(v, float) else str(v))


def _dong_tieu_de_phan_tich(ket_qua: str, id_: str) -> Optional[str]:
    """Dòng tiêu đề của MỘT phân tích trong §III (bộ sinh mở mỗi phân tích bằng «**`<id>`**»); vắng ⇒ None."""
    mo = f"**`{id_}`**"
    for d in ket_qua.splitlines():
        if d.lstrip().startswith(mo):
            return d
    return None


def _bang_da_so_sanh(ket_qua: str) -> Optional[List[str]]:
    """Các dòng bảng ngay sau tiêu đề TIEU_DE_DA_SO_SANH_G6 trong §III; không có tiêu đề ⇒ None."""
    dong = ket_qua.splitlines()
    for i, d in enumerate(dong):
        if TIEU_DE_DA_SO_SANH_G6 in d:
            bang: List[str] = []
            for x in dong[i + 1:]:
                if x.strip().startswith("|"):
                    bang.append(x)
                elif bang:
                    break
            return bang
    return None


def doi_chieu_da_so_sanh_g6(out_dir: Path, manuscript_text: str) -> Optional[Dict[str, str]]:
    """{status, evidence} — bản thảo chép ĐÚNG khối đa so sánh của G6; None khi chỉ mục chưa có khối (lượt cũ —
    G6-AUTO-16 lo ở cổng G6).

    (1) Mỗi phân tích trong `tham_do` có mặt ở §III ⇒ dòng tiêu đề phải mang NHAN_THAM_DO_G6 (kết cục phụ/nhóm nhỏ có p
    mà không hiệu chỉnh trình bày như kết quả xác nhận là lỗi báo cáo — SAMPL; ICH E9). Phân tích vắng mặt ⇒ không xét
    ở đây (đủ/thiếu phân tích do chốt khác). (2) G6 đã hiệu chỉnh (DA_HIEU_CHINH) ⇒ §III phải có bảng «Hiệu chỉnh đa so
    sánh theo SAP» với mỗi phân tích của họ một dòng mang ĐÚNG p thô và p hiệu chỉnh như chỉ mục (in theo quy ước số
    tiếng Việt). (3) G6 không tính được p hiệu chỉnh ⇒ REVIEW (chưa đo được — G6-AUTO-16 đã chặn ở G6)."""
    cm = _read_json(Path(out_dir) / TEP_SAP_KET_QUA_G6)
    dss = cm.get("da_so_sanh") if isinstance(cm, dict) else None
    if not isinstance(dss, dict):
        return None
    ket_qua = _section(manuscript_text or "", "III. KẾT QUẢ", "IV. BÀN LUẬN")
    loi: List[str] = []
    xem: List[str] = []
    dat: List[str] = []
    tham_do = [str(i) for i in (dss.get("tham_do") or []) if str(i).strip()]
    co_nhan = 0
    for id_ in tham_do:
        d = _dong_tieu_de_phan_tich(ket_qua, id_)
        if d is None:
            continue
        if NHAN_THAM_DO_G6 in d:
            co_nhan += 1
        else:
            loi.append(f"phân tích «{id_}» là THĂM DÒ theo G6 (p ngoài họ hiệu chỉnh SAP §8) mà bản thảo không dán "
                       "nhãn thăm dò")
    if tham_do:
        dat.append(f"{co_nhan} phân tích thăm dò có nhãn")
    tt = dss.get("trang_thai")
    if tt == "DA_HIEU_CHINH":
        ten_pp = TEN_PP_DA_SO_SANH.get(str(dss.get("phuong_phap_sap")), str(dss.get("phuong_phap_sap")))
        bang = _bang_da_so_sanh(ket_qua)
        ho = [x for x in (dss.get("ho") or []) if isinstance(x, dict) and x.get("id")]
        if bang is None:
            loi.append(f"G6 đã hiệu chỉnh đa so sánh ({ten_pp}, {len(ho)} phân tích) mà §III không có bảng "
                       f"«{TIEU_DE_DA_SO_SANH_G6}»")
        else:
            khop = 0
            for x in ho:
                dong = [r for r in bang if f"`{x['id']}`" in r]
                can = [so_p_ban_thao(x.get("p_tho")), so_p_ban_thao(x.get("p_hieu_chinh"))]
                if not dong:
                    loi.append(f"bảng p hiệu chỉnh thiếu dòng «{x['id']}»")
                elif any(c is None for c in can):
                    loi.append(f"chỉ mục G6 ghi p không hợp lệ cho «{x['id']}» — chạy lại chay_sap_g6")
                else:
                    # ô p = 0 của G6 mang chỉ dẫn «[CẦN KẾT QUẢ THẬT — … p < 0,001…]» phía sau số — so phần số
                    o = [c.split(" [CẦN")[0].strip() for c in dong[0].strip().strip("|").split("|")]
                    if o[1:3] != can:
                        loi.append(f"«{x['id']}»: bảng ghi p {o[1:3]} ≠ chỉ mục G6 {can}")
                    else:
                        khop += 1
            dat.append(f"bảng {ten_pp}: {khop}/{len(ho)} dòng khớp chỉ mục G6")
    elif tt == "KHONG_TINH_DUOC":
        xem.append(f"G6 không tính được p hiệu chỉnh ({dss.get('ly_do') or 'không rõ lý do'}) — chưa đo được")
    if loi:
        return {"status": "BLOCK", "evidence": "đa so sánh SAP §8: " + "; ".join(loi[:4])}
    if xem:
        return {"status": "REVIEW", "evidence": "đa so sánh SAP §8: " + "; ".join(xem)}
    return {"status": "PASS", "evidence": "đa so sánh SAP §8: " + ("; ".join(dat) if dat else
                                                                   "không có phân tích thăm dò/họ hiệu chỉnh")}


TEP_DAC_TA_G6 = "G6_DAC_TA_SAP.json"   # đặc tả SAP G6 (tools/chay_sap_g6.py) — danh sách phân tích SAP cam kết
#: nhãn đối chiếu bộ sinh G7 gắn vào mỗi dòng chép số G6 (run_g7_auto.NHAN_DOI_CHIEU_G6 — giữ trùng nguyên văn)
NHAN_DOI_CHIEU_G6 = "[CẦN KẾT QUẢ THẬT — đối chiếu G6]"


def muc_do_nhay_ban_thao(text: str) -> Optional[str]:
    """Thân khối «§5 Phân tích nhạy cảm» trong mục III. KẾT QUẢ của bản thảo — tới tiêu đề in đậm kế tiếp không phải
    tiêu đề một phân tích («**`mã`**»), «---» hoặc tiêu đề mục. None ⇒ bản thảo không có khối này."""
    kq = _section(text or "", "III. KẾT QUẢ", "IV. BÀN LUẬN")
    # 23/11/2026: thiết kế định tính gọi khối này «§5 Kiểm tra độ tin cậy (trustworthiness)» (SAP §9 Lincoln–Guba)
    m = re.search(r"^\*\*§\s*5\s+(?:Phân tích nhạy cảm|Kiểm tra độ tin cậy)[^\n]*\n(.*?)(?=^\*\*(?!`)|^---|^##\s|\Z)",
                  kq,
                  re.MULTILINE | re.DOTALL)
    return m.group(1) if m else None


def _neo_dac_ta(pt: Dict[str, Any]) -> List[str]:
    """Cụm neo SAP của một mục đặc tả G6 (`sap_neo`: chuỗi cách « | » hoặc danh sách) — luật chay_sap_g6.neo_cua."""
    import chay_sap_g6 as CS6  # noqa: PLC0415

    return CS6.neo_cua(pt)


def loi_hop_dong_sap(out_dir: Path, study: str) -> List[str]:
    """Lỗi hợp đồng SAP máy đọc (G4_SAP_CONTRACT_<mã>.json) — G7 đọc SAP QUA hợp đồng (23/11/2026, bác sĩ duyệt), nên
    hợp đồng thiếu/cũ/lệch văn bản SAP ⇒ các chốt dựa SAP (G7-AUTO-05/06/08) CHẶN. Đề tài chưa có SAP ⇒ [] (không có
    gì để đối chiếu — tiêu chí khác báo thiếu SAP)."""
    import hop_dong_sap as HD  # noqa: PLC0415

    out_dir = Path(out_dir)
    if not (out_dir / HD.ten_sap(study)).is_file():
        return []
    return HD.doc(out_dir, study)[1]


def doi_chieu_do_nhay_g6(out_dir: Path, manuscript_text: str) -> Optional[Dict[str, str]]:
    """{status, evidence} — §5 bản thảo có ĐÚNG và ĐỦ mọi phân tích độ nhạy SAP cam kết (G7-AUTO-08, 23/11/2026).

    Danh sách chuẩn: các mục vai «do_nhay» của đặc tả SAP G6 (`G6_DAC_TA_SAP.json`). Mỗi phân tích ở §5 là một tiêu đề
    «**`mã`**» (bộ sinh G7 — `dung_do_nhay_g6`/`khoi_do_nhay_khung`). Thiếu mã, thừa mã hoặc lặp mã ⇒ CHẶN (báo cáo
    chọn lọc so với SAP); đủ mã nhưng còn mục chờ kết quả («[CẦN» trên dòng tiêu đề) ⇒ REVIEW; đặc tả không đọc được
    hoặc soạn trước khi SAP đổi ⇒ REVIEW (không đo được — không bao giờ đạt). Không có tệp đặc tả ⇒ None: đề tài chưa
    lập danh sách máy đọc (đường R/chạy tay) — tiêu chí không áp dụng, không có dòng chấm."""
    out_dir = Path(out_dir)
    p = out_dir / TEP_DAC_TA_G6
    if not p.is_file():
        return None
    dt = _read_json(p)
    ds = dt.get("phan_tich") if isinstance(dt, dict) else None
    if not isinstance(ds, list):
        return {"status": "REVIEW", "evidence": f"{TEP_DAC_TA_G6} không đọc được danh sách phân tích — không đo được"}
    sap = out_dir / str(dt.get("nguon_sap") or "")
    import chay_sap_g6 as CS6  # noqa: PLC0415

    if dt.get("nguon_sap") and sap.is_file() and dt.get("sha256_sap") and \
            not CS6.sap_khop_bam(sap, str(dt["sha256_sap"])):
        return {"status": "REVIEW",
                "evidence": f"SAP đã ĐỔI sau khi soạn {TEP_DAC_TA_G6} — danh sách phân tích độ nhạy chưa đối chiếu "
                            "được; soạn lại đặc tả, chạy lại chay_sap_g6"}
    # 23/11/2026 (hợp đồng SAP máy đọc): danh sách phân tích độ nhạy SAP cam kết đọc từ HỢP ĐỒNG SAP — mỗi mục phải
    # có ít nhất một mục đặc tả G6 neo vào (cùng luật phủ của chay_sap_g6 `kiem`); hợp đồng lỗi ⇒ CHẶN.
    import hop_dong_sap as HD  # noqa: PLC0415

    m_ten = re.fullmatch(r"G4_A5_SAP_FINAL_(.+)\.md", str(dt.get("nguon_sap") or ""))
    if m_ten:
        hd, loi_hd = HD.doc(out_dir, m_ten.group(1))
        if loi_hd:
            return {"status": "BLOCK", "evidence": "hợp đồng SAP máy đọc không dùng được — " + " | ".join(loi_hd[:3])}
        neo = [n.casefold() for x in ds if isinstance(x, dict) for n in _neo_dac_ta(x)]
        chua_phu = [str(x.get("mo_ta") or "") for x in HD.truong(hd, "do_nhay") or []
                    if isinstance(x, dict) and not any(n in str(x.get("mo_ta") or "").casefold() for n in neo)]
        if chua_phu:
            return {"status": "BLOCK",
                    "evidence": f"hợp đồng SAP cam kết {len(HD.truong(hd, 'do_nhay') or [])} phân tích độ nhạy; đặc tả "
                                "G6 không có mục nào neo vào: " + " | ".join(f"«{x[:80]}»" for x in chua_phu[:3])}
    can = [str(x["id"]) for x in ds if isinstance(x, dict) and x.get("vai") == "do_nhay" and x.get("id")]
    s5 = muc_do_nhay_ban_thao(manuscript_text)
    if s5 is None:
        return {"status": "BLOCK" if can else "PASS",
                "evidence": (f"bản thảo không có khối §5 Phân tích nhạy cảm trong mục Kết quả — SAP cam kết {len(can)} "
                             f"phân tích độ nhạy: {', '.join(can)}") if can else
                            "đặc tả G6 không cam kết phân tích độ nhạy nào"}
    tieu_de = re.findall(r"^\*\*`([^`]+)`\*\*([^\n]*)$", s5, re.MULTILINE)
    co = [ma for ma, _ in tieu_de]
    thieu = [ma for ma in can if ma not in co]
    thua = [ma for ma in dict.fromkeys(co) if ma not in can]
    lap = [ma for ma in dict.fromkeys(co) if co.count(ma) > 1]
    if thieu or thua or lap:
        return {"status": "BLOCK",
                "evidence": f"§5 có {len(co)} phân tích, đặc tả G6 cam kết {len(can)}"
                            + (f"; thiếu: {', '.join(thieu)}" if thieu else "")
                            + (f"; ngoài đặc tả: {', '.join(thua)}" if thua else "")
                            + (f"; lặp: {', '.join(lap)}" if lap else "")}
    # nhãn đối chiếu số G6 trên dòng tiêu đề (tác giả đối chiếu xong thì gỡ) không phải «mục chờ kết quả»
    cho = [ma for ma, duoi in tieu_de if "[CẦN" in duoi.replace(NHAN_DOI_CHIEU_G6, "").upper()]
    if cho:
        return {"status": "REVIEW", "evidence": f"§5 đủ {len(can)}/{len(can)} phân tích độ nhạy của đặc tả G6; còn chờ "
                                                f"kết quả: {', '.join(cho)}"}
    return {"status": "PASS", "evidence": f"§5 đủ {len(can)}/{len(can)} phân tích độ nhạy của đặc tả G6"
                                          + (f": {', '.join(can)}" if can else "")}


def doi_chieu_phan_tich_khac_g6(out_dir: Path, manuscript_text: str) -> Optional[Dict[str, str]]:
    """{status, evidence} — mục Kết quả đủ mọi phân tích PHỤ, NHÓM NHỎ, MÔ TẢ của đặc tả SAP G6 (22/12/2026).

    Diễn tập C1a/BTM: SAP cam kết và G6 đã chạy đủ phân tích mô tả và phân nhóm, còn bản thảo bỏ im; chốt cũ chỉ soi vai
    «do_nhay» nên vẫn xanh. Mỗi phân tích là một tiêu đề «**`mã`**» trong mục III, ngoài khối §5. Thiếu,
    thừa hoặc lặp ⇒ CHẶN; còn ô chờ trên dòng tiêu đề ⇒ REVIEW. Chưa có chỉ mục kết quả G6 (chưa chạy SAP) hoặc không có
    đặc tả ⇒ None (không áp dụng). Phân tích chính ở §3 không mang mã nên không đếm ở đây."""
    out_dir = Path(out_dir)
    if not (out_dir / TEP_DAC_TA_G6).is_file() or not (out_dir / TEP_SAP_KET_QUA_G6).is_file():
        return None
    ds = _read_json(out_dir / TEP_DAC_TA_G6).get("phan_tich")
    if not isinstance(ds, list):
        return {"status": "REVIEW", "evidence": f"{TEP_DAC_TA_G6} không đọc được danh sách phân tích — không đo được"}
    can = [str(x["id"]) for x in ds
           if isinstance(x, dict) and x.get("vai") in ("phu", "nhom_con", "mo_ta") and x.get("id")]
    if not can:
        return None
    kq = _section(manuscript_text or "", "III. KẾT QUẢ", "IV. BÀN LUẬN").replace(
        muc_do_nhay_ban_thao(manuscript_text) or "\0", "")
    tieu_de = re.findall(r"^\*\*`([^`]+)`\*\*([^\n]*)$", kq, re.MULTILINE)
    co = [ma for ma, _ in tieu_de]
    thieu = [ma for ma in can if ma not in co]
    thua = [ma for ma in dict.fromkeys(co) if ma not in can]
    lap = [ma for ma in dict.fromkeys(co) if co.count(ma) > 1]
    if [*thieu, *thua, *lap]:
        return {"status": "BLOCK",
                "evidence": f"mục Kết quả (ngoài §5) có {len(co)} phân tích, đặc tả G6 cam kết {len(can)} phân tích "
                            "phụ/nhóm nhỏ/mô tả" + (f"; thiếu: {', '.join(thieu)}" if thieu else "")
                            + (f"; ngoài đặc tả hoặc sai chỗ: {', '.join(thua)}" if thua else "")
                            + (f"; lặp: {', '.join(lap)}" if lap else "")}
    cho = [ma for ma, duoi in tieu_de if "[CẦN" in duoi.replace(NHAN_DOI_CHIEU_G6, "").upper()]
    du = f"mục Kết quả đủ {len(can)}/{len(can)} phân tích phụ/nhóm nhỏ/mô tả của đặc tả G6"
    return {"status": "REVIEW", "evidence": f"{du}; còn chờ kết quả: {', '.join(cho)}"} if cho else {
        "status": "PASS", "evidence": du}


def doi_chieu_so_sanh_phan_nhom_g6(out_dir: Path, manuscript_text: str) -> Optional[Dict[str, str]]:
    """{status, evidence} — phép so sánh ước lượng GIỮA các phân nhóm (SAP §7) của G6 có ở mục Kết quả, đúng p tương tác
    (23/12/2026). Hai ước lượng nam/nữ đặt cạnh nhau mà thiếu phép so sánh ⇒ người đọc suy khác biệt từ hai giá trị p
    riêng (STROBE 12b, CONSORT 2025) ⇒ CHẶN. Phân nhóm G6 không so được vì dữ liệu ⇒ bản thảo phải nói ra. Chỉ mục
    không có phép so sánh nào ⇒ None."""
    import so_sanh_phan_nhom as SPN  # noqa: PLC0415

    kh = _read_json(Path(out_dir) / TEP_SAP_KET_QUA_G6).get("phan_nhom")
    if not isinstance(kh, dict) or not (kh.get("so_sanh") or kh.get("khong_so")):
        return None
    kq = _section(manuscript_text or "", "III. KẾT QUẢ", "IV. BÀN LUẬN")
    m = re.search(rf"^\*\*[^*\n]*{SPN.TIEU_DE_BAN_THAO}[^*\n]*\*\*[^\n]*\n(.*?)(?=^\*\*|^---|^##\s|\Z)", kq,
                  re.MULTILINE | re.DOTALL)
    if m is None:
        return {"status": "BLOCK", "evidence": "G6 đã so sánh ước lượng giữa các phân nhóm (SAP §7) mà mục Kết quả "
                                               f"không có khối «{SPN.TIEU_DE_BAN_THAO}»"}
    can = Counter(SPN.chu_p(s["p"]) for s in kh.get("so_sanh") or [])
    co = Counter(re.findall(r"p tương tác ((?:=|<) \d,\d{3})", m.group(1)))
    loi = ([f"p tương tác bản thảo {sorted(co.elements())} ≠ chỉ mục G6 {sorted(can.elements())}"] if co != can
           else [])
    n_ko = len(kh.get("khong_so") or [])
    n_noi = len(re.findall(r"^Không so sánh được ước lượng", m.group(1), re.MULTILINE))
    if n_noi < n_ko:
        loi.append(f"{n_ko} họ phân nhóm G6 không so sánh được, bản thảo mới nói {n_noi}")
    if loi:
        return {"status": "BLOCK", "evidence": "so sánh giữa các phân nhóm SAP §7: " + "; ".join(loi)}
    return {"status": "PASS", "evidence": f"so sánh giữa các phân nhóm SAP §7: {sum(can.values())} p tương tác khớp "
                                          "chỉ mục G6" + (f", {n_ko} họ không so được đã nêu lý do" if n_ko else "")}


def doi_chieu_phan_tich_sap_g6(out_dir: Path, manuscript_text: str) -> Optional[Dict[str, str]]:
    """G7-AUTO-08 trọn vẹn: độ nhạy ở §5 (`doi_chieu_do_nhay_g6`), các vai còn lại (`doi_chieu_phan_tich_khac_g6`) và
    phép so sánh giữa các phân nhóm (`doi_chieu_so_sanh_phan_nhom_g6`), quần thể ý định điều trị
    (`doi_chieu_quan_the_itt`) — lấy trạng thái XẤU nhất, giữ mọi bằng chứng. Không phép nào áp dụng ⇒ None."""
    return gop_xau_nhat(doi_chieu_do_nhay_g6(out_dir, manuscript_text),
                        doi_chieu_phan_tich_khac_g6(out_dir, manuscript_text),
                        doi_chieu_so_sanh_phan_nhom_g6(out_dir, manuscript_text),
                        doi_chieu_quan_the_itt(out_dir, manuscript_text),
                        doi_chieu_ket_cuc_phu_bo(out_dir, manuscript_text),
                        doi_chieu_ket_cuc_phu_co_so(manuscript_text),
                        doi_chieu_thoi_gian_thu_thap(out_dir, manuscript_text))


_NEU_DANG_KY_MUON = re.compile(r"đăng ký hồi cứu|đăng ký (?:muộn|sau khi)|retrospectively registered", re.IGNORECASE)


def _ngay_iso(v: Any) -> Optional[date]:
    try:
        return date.fromisoformat(str(v or "").strip())
    except ValueError:
        return None


def doi_chieu_thoi_gian_thu_thap(out_dir: Path, manuscript_text: str) -> Optional[Dict[str, str]]:
    """Ngày thu thập THẬT (`gate_params.G5.thoi_gian_thu_thap`) phải xếp đúng thứ tự với quyết định của Hội đồng Đạo
    đức, ngày đăng ký, ngày khoá dữ liệu, và đúng ngày ấy có trong bản thảo (24/12/2026 — đọc bài thử nghiệm giả lập:
    bài in kỳ thu thập bắt đầu sau ngày khoá dữ liệu mà không cổng nào bắt).

    Thu thập trước ngày Hội đồng chấp thuận hoặc sau ngày khoá dữ liệu ⇒ CHẶN. Đề cương được chấp thuận lại sau khi
    sửa đổi thì ngày của quyết định hiện hành muộn hơn: chủ nhiệm khai `gate_params.G2.ngay_chap_thuan_lan_dau` ⇒
    REVIEW, người ký đối chiếu hai quyết định. Thử nghiệm đăng ký sau khi đã tuyển (ICMJE đòi đăng ký trước) ⇒ CHẶN
    tới khi bài nói thẳng. Chưa khai ngày thật ⇒ None (bản thảo đã mang ô chờ)."""
    import g2_quality_gate as G2Q  # noqa: PLC0415
    import run_g7_auto as G7  # noqa: PLC0415 — import lười (run_g7_auto nhập module này)

    out_dir = Path(out_dir)
    moc, _ = G7.thoi_gian_that_g7(out_dir)
    if moc is None:
        return None
    tu, den = moc["tu"], moc["den"]
    g2 = _read_json(out_dir / "G2_checkpoint.json")
    gp = _read_json(out_dir / "study_meta.json").get("gate_params")
    g2_khai = gp.get("G2") if isinstance(gp, dict) and isinstance(gp.get("G2"), dict) else {}
    loi, xem = [], []
    dang_ky, thu_nghiem = _dang_ky_g2(out_dir)
    khoa = _ngay_iso(_read_json(out_dir / "DATA_LOCK_manifest.json").get("lock_date"))
    if khoa and den > khoa:
        loi.append(f"khai thu thập tới {den:%d/%m/%Y}, sau ngày khoá dữ liệu {khoa:%d/%m/%Y}")
    duyet = _ngay_iso(g2.get("g2_approval_date")) if g2.get("g2_status") == "LOCKED" else None
    if duyet and tu < duyet:
        lan_dau = _ngay_iso(g2_khai.get("ngay_chap_thuan_lan_dau"))
        if lan_dau and lan_dau <= tu:
            xem.append(f"thu thập từ {tu:%d/%m/%Y}, sau lần chấp thuận đầu {lan_dau:%d/%m/%Y} do chủ nhiệm khai và "
                       f"trước quyết định hiện hành {duyet:%d/%m/%Y} — đối chiếu hai quyết định của Hội đồng Đạo đức")
        else:
            loi.append(f"thu thập từ {tu:%d/%m/%Y}, trước ngày Hội đồng Đạo đức chấp thuận {duyet:%d/%m/%Y}"
                       + ("" if thu_nghiem else f" ({G2Q.GOI_Y_NGAY_TRICH})"))
    if dang_ky and thu_nghiem and dang_ky > tu and not _NEU_DANG_KY_MUON.search(manuscript_text or ""):
        loi.append(f"đăng ký thử nghiệm {dang_ky:%d/%m/%Y}, sau ngày bắt đầu tuyển {tu:%d/%m/%Y}: bài phải nói rõ là "
                   "đăng ký sau khi đã tuyển")
    if loi:
        return {"status": "BLOCK",
                "evidence": "thời gian thu thập (gate_params.G5.thoi_gian_thu_thap): " + "; ".join(loi)}
    vang = [f"{n:%d/%m/%Y}" for n in (tu, den)
            if not re.search(rf"\b0?{n.day}/0?{n.month}/{n.year}\b|"
                             rf"(?:tháng |(?<![\d/]))0?{n.month}(?:/| năm ){n.year}\b", manuscript_text or "")]
    if vang:
        xem.append(f"bản thảo không nêu ngày thu thập đã khai ({', '.join(vang)}) — STROBE 5, CONSORT 2025 mục 23a")
    if xem:
        return {"status": "REVIEW", "evidence": "thời gian thu thập: " + "; ".join(xem)}
    return {"status": "PASS", "evidence": f"thời gian thu thập {tu:%d/%m/%Y}–{den:%d/%m/%Y} xếp đúng thứ tự với chấp "
                                          "thuận đạo đức, đăng ký, khoá dữ liệu và có trong bản thảo"}


def _dang_ky_g2(out_dir: Path) -> tuple[Optional[date], bool]:
    """(ngày đăng ký theo quyết định đã ký ở G2, có phải thử nghiệm phân bổ tiến cứu theo ICMJE không)."""
    import bien_the_thiet_ke as BTTK  # noqa: PLC0415
    import g2_quality_gate as G2Q  # noqa: PLC0415

    goi = out_dir / f"G2_A3_ETHICS_PACKAGE_{out_dir.name}.md"
    try:
        ky = G2Q.extract_attestation(goi.read_text(encoding="utf-8")) or {}
    except (OSError, UnicodeDecodeError):
        ky = {}
    dk = ky.get("registration") if isinstance(ky.get("registration"), dict) else {}
    la, _ = BTTK.phan_loai_de_tai(_read_json(out_dir / "study_meta.json"),
                                  GC.resolve_design_code(out_dir, default="")[0])
    return _ngay_iso(dk.get("registration_date")), la is True


_NEU_KHONG_PT = re.compile(r"khong (?:duoc |the )?phan tich|chua phan tich|not (?:be |been )?analy[sz]ed")
_KHAI_DUNG_DE_CUONG = re.compile(r"không có (?:bất kỳ )?thay đổi(?: nào)? so với[^.;]{0,40}đề cương", re.IGNORECASE)


def doi_chieu_ket_cuc_phu_bo(out_dir: Path, manuscript_text: str) -> Optional[Dict[str, str]]:
    """Kết cục phụ SAP §2 khai «KHÔNG phân tích trong đề tài này: <lý do>» phải được bản thảo nói thẳng, cạnh tên kết
    cục (23/12/2026). SAP không có dòng nào như vậy ⇒ None. So bằng tên nên chỉ kết luận «chưa thấy», không khẳng định
    là giấu ⇒ REVIEW. 25/12/2026: dòng khai «không có thay đổi nào so với đề cương» mà không nhắc kết cục đã bỏ là một
    câu SAI, không phải câu thiếu ⇒ BLOCK."""
    import hop_dong_sap as HD  # noqa: PLC0415

    out_dir = Path(out_dir)
    hd, loi = HD.doc(out_dir, out_dir.name)
    ds = HD.ket_cuc_phu_khong_phan_tich(hd) if hd is not None and not loi else []
    if not ds:
        return None
    dong = [HD.ten_ket_cuc_gon(d) for d in (manuscript_text or "").splitlines()]

    def _da_noi(ten: str) -> bool:
        gon = re.escape(HD.ten_ket_cuc_gon(ten))
        return any(_NEU_KHONG_PT.search(d[max(0, m.start() - 80):m.end() + 80])
                   for d in dong for m in re.finditer(gon, d))

    im = [t for t, _ in ds if not _da_noi(t)]
    if any(_KHAI_DUNG_DE_CUONG.search(goc) and not _NEU_KHONG_PT.search(gon)
           for goc, gon in zip((manuscript_text or "").splitlines(), dong)):
        return {"status": "BLOCK", "evidence": (
            f"bản thảo khai không có thay đổi nào so với đề cương trong khi {len(ds)} kết cục phụ của đề cương không "
            f"được phân tích ({'; '.join(t for t, _ in ds)}): nêu điểm này ngay trong câu khai thay đổi")}
    if im:
        return {"status": "REVIEW", "evidence": (
            f"SAP §2 khai không phân tích {'; '.join(im)} mà bản thảo chưa có câu nào nói rõ — nêu tên kết cục và lý "
            "do ở Phương pháp hoặc Kết quả (kết cục định trước vắng mặt là dấu hiệu báo cáo chọn lọc)")}
    return {"status": "PASS", "evidence": f"bản thảo nói rõ {len(ds)} kết cục phụ không phân tích"}


_CACH_BAO = re.compile(r"(?<!đã )(?:được|sẽ) (?:mô tả|báo cáo|ước lượng|phân tích|tính|trình bày)|báo bằng|"
                       r"báo cáo mô tả|mô tả theo|"
                       r"(?:was|were|will be|are) (?:described|reported|analy[sz]ed|estimated)", re.IGNORECASE)
_CHI_CHO_CO_SO = re.compile(r"(?:ở|tại|trong) (?:các )?(?:phần|mục|bảng|hình|khối|dòng|cột|phân tích độ nhạy)|"
                            r"\b(?:Bảng|Hình|Table|Figure) \d|ngay (?:dưới|sau)", re.IGNORECASE)
_SO_KET_QUA = re.compile(r"\d+[.,]\d+|\d+/\d+|\d+\s*%")


def doi_chieu_ket_cuc_phu_co_so(manuscript_text: str) -> Optional[Dict[str, str]]:
    """Mục «Kết cục phụ» của phần Kết quả phải cho SỐ hoặc chỉ tới bảng/hình/khối chứa số (24/12/2026). Đọc 60 bài giả
    lập: năm thử nghiệm và một thuần tập chỉ viết CÁCH báo cáo («tỷ lệ mắc tích luỹ mô tả theo nhóm»), câu đó thuộc phần
    Phương pháp; người đọc không biết kết quả ra sao, có được phân tích không (báo cáo chọn lọc — STROBE 16a, CONSORT
    2025 mục 26). Mỗi vế nói cách báo mà không có số lẫn chỗ chứa số ⇒ REVIEW; không có mục này ⇒ None."""
    kq = _section(manuscript_text or "", "III. KẾT QUẢ", "IV. BÀN LUẬN")
    m = re.search(r"^\*\*(?:§4 )?Kết cục phụ[^\n]*\*\*[^\n]*\n(.*?)(?=^\*\*|^---|^##\s|\Z)", kq,
                  re.MULTILINE | re.DOTALL)
    if m is None:
        return None
    dong = [d.strip() for d in m.group(1).splitlines()
            if d.strip() and not d.lstrip().startswith(("|", "*", "[CẦN"))]
    rong = []
    for d in dong:
        for ve in re.split(r"(?<!\d)[.;]\s+|;\s+", re.sub(r"(?:KTC|CI)\s*95\s*%|95\s*%\s*(?:KTC|CI)", "KTC", d)):
            if (_CACH_BAO.search(ve) and not _SO_KET_QUA.search(ve) and not _CHI_CHO_CO_SO.search(ve)
                    and not re.search(r"không (?:được |thể )?phân tích|chưa phân tích", ve, re.IGNORECASE)
                    and "[CẦN" not in ve):
                rong.append(re.sub(r"\s+", " ", ve).strip(" .")[:140])
    if rong:
        return {"status": "REVIEW", "evidence": (
            "mục Kết cục phụ chỉ nói cách báo cáo, không có số và không chỉ tới bảng chứa số: "
            + "; ".join(f"«{x}»" for x in rong[:4])
            + " — viết kết quả (ước lượng, KTC 95%, số người) hoặc nêu rõ số nằm ở bảng nào")}
    return {"status": "PASS", "evidence": "mục Kết cục phụ có số hoặc chỉ rõ chỗ chứa số"}


_NEU_ITT = re.compile(r"ý định điều trị|(?<!\w)ITT(?!\w)|intention[- ]to[- ]treat", re.IGNORECASE)
_NEU_NGOAI_PHAN_TICH = re.compile(r"không có trong tập phân tích|(?:không|chưa)[^.;]{0,30}(?:được |đưa vào )phân tích|"
                                  r"loại khỏi[^.;]{0,20}phân tích|not included in the[^.;]{0,30}analys", re.IGNORECASE)
_KHAI_KHONG_DOI = re.compile(r"không có (?:bất kỳ )?thay đổi(?: nào)? so với[^.;]{0,40}(?:đề cương|kế hoạch)",
                             re.IGNORECASE)


def doi_chieu_quan_the_itt(out_dir: Path, manuscript_text: str) -> Optional[Dict[str, str]]:
    """Thử nghiệm có SAP chốt ý định điều trị mà tập phân tích hẹp hơn số đã phân bổ
    (`run_g7_auto.lech_quan_the_itt_g7`, 23/12/2026): bản thảo phải nói thẳng ở một câu, và không được khai «không có
    thay đổi nào so với đề cương». CONSORT 2025 mục 10, 21b, 22a. Không lệch ⇒ None; không đo được ⇒ REVIEW."""
    import run_g7_auto as G7  # noqa: PLC0415 — import lười (run_g7_auto nhập module này)

    out_dir = Path(out_dir)
    try:
        lech = G7.lech_quan_the_itt_g7(out_dir, out_dir.name)
    except Exception as e:  # noqa: BLE001 — phép đo hỏng ⇒ «chưa đo được», không im lặng thành đạt
        return {"status": "REVIEW",
                "evidence": f"quần thể ý định điều trị: chưa đo được ({type(e).__name__}: {str(e)[:120]})"}
    if not lech:
        return None
    ta = f"{lech['phan_tich']}/{lech['phan_bo']} người đã phân bổ được phân tích trong khi SAP §4 chốt ý định điều trị"
    cach = ("đưa đủ người đã phân bổ vào phân tích chính (gán đa trị khi thiếu kết cục) rồi chạy lại G6, hoặc khai đây "
            "là thay đổi so với kế hoạch kèm lý do")
    neu = any(_NEU_ITT.search(c) and _NEU_NGOAI_PHAN_TICH.search(c)
              for c in re.split(r"(?<=[^\d\s])\.\s+|\n", manuscript_text or ""))
    if not neu:
        return {"status": "BLOCK", "evidence": f"{ta}; bản thảo không nói chỗ lệch này — {cach}"}
    if _KHAI_KHONG_DOI.search(manuscript_text or ""):
        return {"status": "BLOCK", "evidence": f"{ta}; bản thảo lại khai không có thay đổi so với đề cương — {cach}"}
    return {"status": "PASS", "evidence": f"{ta}; bản thảo đã khai"}


def doi_chieu_o_nho(out_dir: Path, study: str, manuscript_text: str) -> Optional[Dict[str, str]]:
    """Quy tắc công bố «ô có dưới k người» của SAP trên bản thảo (23/12/2026; `che_o_nho.cham`): còn ô vi phạm ⇒ BLOCK;
    không đo được ⇒ REVIEW «chưa đo được»; SAP không ghi quy tắc và bản thảo không che ⇒ None."""
    import che_o_nho as CON  # noqa: PLC0415
    import run_g7_auto as G7  # noqa: PLC0415 — import lười (run_g7_auto nhập module này)

    try:
        return CON.cham(Path(out_dir), study, manuscript_text,
                        (G7._so_do_luong_goc_g7(Path(out_dir), study) or {}).get("nhanh"))
    except Exception as e:  # noqa: BLE001 — phép đo hỏng ⇒ «chưa đo được», không im lặng thành đạt
        return {"status": "REVIEW",
                "evidence": f"quy tắc công bố ô nhỏ: chưa đo được ({type(e).__name__}: {str(e)[:160]})"}


def gop_xau_nhat(*ds: Optional[Mapping[str, str]]) -> Optional[Dict[str, str]]:
    """Gộp nhiều phép đo của một tiêu chí: trạng thái XẤU nhất, giữ mọi bằng chứng; không phép nào áp dụng ⇒ None."""
    co = [x for x in ds if x]
    muc = {"PASS": 0, "REVIEW": 1, "BLOCK": 2}
    return {"status": max((x["status"] for x in co), key=lambda s: muc.get(s, 1)),
            "evidence": " · ".join(x["evidence"] for x in co)} if co else None


def o_cho_co_du_kien(out_dir: Path, study: str, text: str, design_code: Optional[str] = None) -> List[str]:
    """Ô chờ bộ sinh G7 để lại ở chỗ ĐÃ CÓ dữ kiện đã chốt để viết (23/11/2026 — giả lập: Bàn luận «Điểm mạnh» còn ô chờ
    dù G3 đã chốt cỡ mẫu và G1 đã chốt biện pháp kiểm soát sai lệch; ô rơi về «chưa có thông tin»). Mỗi quy tắc: dấu
    hiệu ô bộ sinh in khi THIẾU dữ kiện + nguồn dữ kiện đã chốt; thấy dấu hiệu trong khi nguồn có ⇒ lỗi bộ sinh (sửa bộ
    sinh rồi sinh lại, không điền tay). Trả danh sách «chỗ: dấu hiệu» (rỗng = sạch).

    23/11/2026 (giả lập định tính): thêm loại thứ hai — ô chờ/dòng định lượng cho trường KHÔNG ÁP DỤNG với thiết kế
    hoặc với dữ kiện G1 (ô «ai thực hiện can thiệp» khi thiết kế không có can thiệp; ô kết cục phụ khi G1 chốt không có
    hoặc thiết kế định tính; «Dữ liệu thiếu/Phân tích độ nhạy», «α … 95%CI», «Định nghĩa biến cố», nhãn «Outcomes» cho
    định tính; «N kế hoạch = 0» khi G3 đã chốt N). `design_code` vắng ⇒ đọc sống từ gate_contract."""
    out_dir = Path(out_dir)
    import run_g7_auto as G7  # noqa: PLC0415 — import lười (run_g7_auto nhập module này)

    g3 = _read_json(out_dir / "G3_checkpoint.json")
    co_mau = bool(g3.get("n_adjusted") or g3.get("confirmed_n"))
    sai_lech = [x for x in G7.bang_sai_lech_chot_g7(out_dir) if G7._gia_tri_chot(x.get("bien_phap"))]
    sap = G7._sap_tom_tat(out_dir, study)
    # 23/11/2026: G7 đọc SAP qua hợp đồng — hợp đồng lỗi thì mọi quy tắc «nguồn SAP» dưới đây không đo được ⇒ báo lỗi
    loi_hd = [f"Hợp đồng SAP máy đọc: {x}" for x in loi_hop_dong_sap(out_dir, study)]
    quy_tac = (
        ("Bàn luận §4 điểm mạnh (2) — cỡ mẫu đã chốt ở G3", "*(2)* [CẦN thêm điểm mạnh", co_mau),
        ("Bàn luận §4 điểm mạnh (3) — biện pháp kiểm soát sai lệch đã chốt ở G1", "*(3)* [CẦN — điểm mạnh khác",
         bool(sai_lech)),
        ("Phương pháp §6b — sổ sai lệch đã chốt ở G1", "[CẦN — liệt kê nguồn sai lệch tiềm ẩn", bool(sai_lech)),
        ("Phương pháp §5 — cỡ mẫu đã chốt ở G3", "[CẦN CỠ MẪU TỪ G3", co_mau),
        ("Phương pháp §6 — phần mềm SAP §10", "Phần mềm: [CẦN", bool(sap.get("phan_mem"))),
        ("Phương pháp §6 — phân tích độ nhạy SAP §9", "Phân tích độ nhạy: [CẦN", bool(sap.get("do_nhay"))),
        ("Phương pháp §6 — dữ liệu thiếu SAP §6", "Dữ liệu thiếu: [CẦN", bool(sap.get("du_lieu_thieu"))),
        ("Giới thiệu §1 — bối cảnh/gánh nặng vấn đề đã chốt ở G1", "[CẦN bổ sung: dịch tễ học/tỷ lệ mắc",
         bool(str(G7._g1_g2_g7(out_dir)[0].get("background_problem") or "").strip())),
    )
    if design_code is None:
        try:
            design_code = GC.resolve_design_code(out_dir)[0]
        except Exception:  # noqa: BLE001 — không đọc được thiết kế ⇒ chỉ đo quy tắc không phụ thuộc thiết kế
            design_code = ""
    phu_g1 = G7._g1_g2_g7(out_dir)[0].get("secondary_outcomes")
    dinh_tinh = design_code == "qualitative"
    khong_phu = dinh_tinh or (isinstance(phu_g1, list) and not [x for x in phu_g1 if str(x).strip()])
    ly_do_phu = "thiết kế định tính" if dinh_tinh else "G1 chốt không có kết cục phụ"
    khong_ap_dung = (
        (f"Không áp dụng với thiết kế «{design_code}» (không có can thiệp) — ô ai thực hiện can thiệp",
         "[CẦN bổ sung: ai thực hiện can thiệp", bool(design_code) and design_code not in G7.THIET_KE_CO_CAN_THIEP),
        (f"Không áp dụng ({ly_do_phu}) — Tóm tắt, kết cục phụ", "Kết cục phụ: [CẦN]", khong_phu),
        (f"Không áp dụng ({ly_do_phu}) — Phương pháp §4, kết cục phụ", "[CẦN — liệt kê từ SAP §2]", khong_phu),
        (f"Không áp dụng ({ly_do_phu}) — Kết quả §4, kết cục phụ",
         "[CẦN KẾT QUẢ THẬT — tóm tắt G6 không chứa kết cục phụ", khong_phu),
        ("Không áp dụng với thiết kế định tính — dữ liệu thiếu/gán đa trị", "Dữ liệu thiếu: [CẦN", dinh_tinh),
        ("Không áp dụng với thiết kế định tính — phân tích độ nhạy định lượng", "Phân tích độ nhạy: [CẦN", dinh_tinh),
        ("Không áp dụng với thiết kế định tính — ngưỡng α và KTC 95%", "Ngưỡng ý nghĩa thống kê", dinh_tinh),
        ("Không áp dụng với thiết kế định tính — định nghĩa biến cố", "*Định nghĩa biến cố:*", dinh_tinh),
        ("Không áp dụng với thiết kế định tính — nhãn kết cục định lượng của Tóm tắt", "**Outcomes:** Kết cục chính",
         dinh_tinh),
        ("Tóm tắt — N kế hoạch = 0 dù G3 đã chốt cỡ mẫu", "N kế hoạch = 0;", co_mau),
    )
    return loi_hd + [f"{ten}: «{dau_hieu}»" for ten, dau_hieu, co in (*quy_tac, *khong_ap_dung)
                     if co and dau_hieu in (text or "")]


def _than_bai(text: str) -> str:
    """Phần trước Tài liệu tham khảo và Phụ lục."""
    return re.split(r"^##\s+(?:TÀI LIỆU THAM KHẢO|PHỤ LỤC)", text or "", maxsplit=1, flags=re.MULTILINE)[0]


# 24/12/2026 (đọc bài mô hình dự báo): bản thảo viết «kiểm chéo SPSS–R khớp» trong khi tệp kiểm chéo ghi KHONG_DO_DUOC.
_KHAI_KIEM_CHEO = re.compile(r"kiểm chéo|(?:tính|chạy|phân tích) lại độc lập", re.IGNORECASE)
_PHU_DINH_KIEM_CHEO = re.compile(
    r"(?:chưa|không|sẽ|dự kiến)\s+(?:\w+\s+){0,2}(?:kiểm chéo|(?:tính|chạy|phân tích) lại)|"
    r"kiểm chéo\s+(?:\S+\s+){0,3}(?:chưa|không)\s", re.IGNORECASE)
_PHAN_MEM_KIEM_CHEO = {"r": re.compile(r"(?<![\w.])R(?![\w²^])|\bmetafor\b"), "spss": re.compile(r"\bSPSS\b"),
                       "cSEM": re.compile(r"\bcSEM\b")}
# 24/12/2026 (CI, bài PLS-SEM): «kiểm chéo bằng gói cSEM của R» có tệp chứng ghi tên cSEM, chữ R chỉ là ngôn ngữ của gói
_GOI_PLS_CUA_R = re.compile(r"gói\s+(?:R\s+)?(?:cSEM|seminr)(?:\s+(?:của|trong)\s+R)?(?!\w)")


def khai_kiem_cheo_khong_chung(out_dir: Path, text: str) -> List[str]:
    """Câu bản thảo khai đã kiểm chéo kết quả bằng phần mềm thứ hai mà tệp kiểm chéo của G6 không ghi KHỚP cho phần mềm
    đó (chưa chạy, không đo được, lệch, hoặc kết quả đã đổi sau lượt kiểm chéo). Chưa có kết quả G6 ⇒ [] (G7-AUTO-03
    lo); câu nói rõ chưa kiểm chéo, hay chỉ nêu phần mềm hệ không đo được (Stata, SAS) thì không báo."""
    import kiem_cheo_g6 as KC  # noqa: PLC0415 — import lười

    d = Path(out_dir)
    cong = sorted(p.name[:-len("_analysis_summary.json")] for p in d.glob("G6*_analysis_summary.json"))
    if not cong:
        return []
    dat = {pm for g in cong for pm, tt in (KC.trang_thai(d, g).get("phan_mem") or {}).items() if tt == KC.KHOP}
    loi: List[str] = []
    for cau in re.split(r"(?<=[.;!?])\s+|\n", strip_placeholder_blocks(_than_bai(text))):
        if not _KHAI_KIEM_CHEO.search(cau) or _PHU_DINH_KIEM_CHEO.search(cau):
            continue
        thieu = [pm for pm, mau in _PHAN_MEM_KIEM_CHEO.items()
                 if mau.search(_GOI_PLS_CUA_R.sub(" ", cau) if pm == "r" else cau) and pm not in dat]
        if thieu:
            loi.append(f"«{' '.join(cau.split())[:160]}» — tệp kiểm chéo của G6 không ghi khớp với "
                       f"{', '.join('R' if x == 'r' else 'SPSS' if x == 'spss' else x for x in thieu)}")
    return list(dict.fromkeys(loi))


_TEN_HINH = re.compile(r"^(?:!\[|\*\*)Hình (S?\d+)\.\s*(.+?)(?:\]\([^)]*\)|\*\*)\s*$", re.MULTILINE)
#: «mô hình 1», «loại hình 2» không phải số hình
_NHAC_HINH = re.compile(r"(?<![Mm]ô )(?<![Ll]oại )(?<![Đđ]iển )(?<![Tt]ình )(?<![Đđ]ịa )(?<![Cc]ấu )(?<![Mm]àn )"
                        r"\b[Hh]ình (S?\d+)\b(?!\s+của\s)(?:\s+là\s+(sơ đồ (?:luồng|thiết kế)))?")


def nhac_hinh_khong_co(out_dir: Path, text: str) -> List[str]:
    """Câu trong thân bài trỏ tới số hình không có trong bản thảo, hoặc gọi hình ấy bằng tên khác với tên hình thật.

    24/12/2026 (đọc bài dược dịch tễ): «hình 2 là sơ đồ thiết kế» mà Hình 2 là sơ đồ luồng, mọi cổng vẫn xanh vì chỉ
    soi chữ. Chưa có kết quả G6 thì bản thảo chưa nhúng hình nào nên không xét; hình của bài khác («Hình 2 của …») bỏ
    qua."""
    if not any(Path(out_dir).glob("G6*_analysis_summary.json")):
        return []
    ten = {m[1]: m[2].casefold() for m in _TEN_HINH.finditer(text or "")}
    loi: List[str] = []
    for dong in strip_placeholder_blocks(_than_bai(text)).split("\n"):
        if dong.startswith(("![Hình", "**Hình")):
            continue
        for m in _NHAC_HINH.finditer(dong):
            if m[1] not in ten:
                loi.append(f"nhắc Hình {m[1]} nhưng bản thảo không có hình này")
            elif m[2] and m[2] not in ten[m[1]]:
                loi.append(f"gọi Hình {m[1]} là «{m[2]}» nhưng tên hình là «{ten[m[1]][:80]}»")
    return list(dict.fromkeys(loi))


#: câu nói hệ số tin cậy của thang đo: «Thang D: α = 0,581 < 0,7» là Cronbach alpha, không phải mức ý nghĩa
#: (27/12/2026: một bài dựng thử bị chặn vì hai hệ số ấy «lệch α đã chốt 0,05»)
_LA_CRONBACH = re.compile(r"cronbach|nhất quán nội tại|^\W*thang\s+[^:;\n]{1,80}[:,]\s*α", re.IGNORECASE)
_HET_CAU = re.compile(r"\n|[.;] ")


def _la_he_so_tin_cay(than: str, m: "re.Match[str]") -> bool:
    """Trị số α ở `m` là hệ số tin cậy của thang đo. Chỉ xét CÂU chứa nó: một đoạn Thống kê vừa nhắc Cronbach vừa ghi
    mức ý nghĩa ở câu khác thì mức ý nghĩa vẫn phải khớp; số kèm «hai phía», «một phía» luôn là mức ý nghĩa."""
    if re.search(r"phía|sided", m.group(2) or "", re.IGNORECASE):
        return False
    cau = _HET_CAU.split(than[:m.start()])[-1] + m.group(0) + _HET_CAU.split(than[m.end():], maxsplit=1)[0]
    return bool(_LA_CRONBACH.search(cau))


def lech_alpha_g7(out_dir: Path, study: str, text: str) -> List[str]:
    """α và số phía trong bản thảo khớp α ĐÃ CHỐT (SAP §12, vắng thì G3) — 23/11/2026: bản thảo thử nghiệm không kém
    hơn ghi «α = 0.025 (two-sided)» trong khi SAP §12 khoá kiểm định MỘT phía, số viết dấu chấm thập phân. Quét thân
    bài (trước Tài liệu tham khảo/Phụ lục) mọi «α|alpha = số (…)»: số khác α đã chốt, số phía khác, hoặc dấu chấm thập
    phân ⇒ một lỗi. Không có α đã chốt ⇒ [] (không có gì để đối chiếu)."""
    import run_g7_auto as G7  # noqa: PLC0415 — import lười

    out_dir = Path(out_dir)
    # 23/11/2026: α/số phía đã chốt đọc từ HỢP ĐỒNG SAP — hợp đồng lỗi ⇒ không đối chiếu được ⇒ báo lỗi (chặn)
    loi_hd = loi_hop_dong_sap(out_dir, study)
    if loi_hd:
        return [f"α/số phía chưa đối chiếu được — hợp đồng SAP máy đọc: {x}" for x in loi_hd]
    g3 = _read_json(out_dir / "G3_checkpoint.json")
    a, phia, _khung = G7.alpha_theo_sap_g7(G7._sap_tom_tat(out_dir, study), g3.get("alpha"),
                                           str(g3.get("hypothesis_type") or ""))
    if not isinstance(a, (int, float)) or isinstance(a, bool):
        return []
    than = _than_bai(text)
    loi: List[str] = []
    for m in re.finditer(r"(?:α|\balpha)\s*=\s*(\d+(?:[.,]\d+)?)(?:\s*\(([^)]*)\))?", than):
        so, ngoac = m.group(1), m.group(2) or ""
        if _la_he_so_tin_cay(than, m):
            continue
        if "." in so:
            loi.append(f"«{m.group(0)}» — số thập phân viết dấu phẩy theo quy ước tiếng Việt ({G7.so_viet(a)})")
        if abs(float(so.replace(",", ".")) - float(a)) > 1e-12:
            loi.append(f"«{m.group(0)}» lệch α đã chốt {G7.so_viet(a)} (SAP §12/G3)")
        ghi = ("một phía" if re.search(r"one-sided|một phía", ngoac, re.IGNORECASE) else
               "hai phía" if re.search(r"two-sided|hai phía", ngoac, re.IGNORECASE) else None)
        if ghi and ghi != phia:
            loi.append(f"«{m.group(0)}» ghi {ghi}, SAP §12/G3 chốt kiểm định {phia}")
    return list(dict.fromkeys(loi))


# ── G7-AUTO-10 — không «spin» ở Tóm tắt và Kết luận (NTC-G7-6, bác sĩ duyệt nguyên văn 30/11/2026) ──────────────────
# «Tóm tắt và kết luận phản ánh đúng kết cục chính và độ chắc chắn; không nhấn kết cục phụ/nhóm nhỏ thay kết cục chính
# không có ý nghĩa.» Căn cứ: CONSORT 2025 (tóm tắt); Boutron và cs. (spin). Máy đo: (1) cụm nói quá và (2) ngôn ngữ nhân
# quả ở thiết kế không can thiệp — CÙNG bộ cụm của tools/dien_giai_ket_qua.py; (3) kết cục chính có mặt trong Tóm tắt và
# Kết luận; (4) kết cục chính KHÔNG có ý nghĩa (KTC 95% chứa giá trị không hiệu ứng, đọc từ Bảng kết quả chính của
# G6_DIEN_GIAI) mà Kết luận không nói ra ⇒ spin. Không thay người đọc: hội đồng/phản biện vẫn đọc nội dung.
_THUOC_DO_TY_SO = re.compile(r"\b(?:a?OR|a?RR|a?HR|a?PR|IRR|SHR|sHR|tỷ\s+số|ratio)\b", re.I)
_THUOC_DO_HIEU_SO = re.compile(r"\b(?:W?MD|SMD|RD|ARR|ARD|β|beta|hiệu\s+số|chênh\s+lệch|difference)\b", re.I)
KHONG_AP_DUNG = "khong_ap_dung"  # thước đo ước lượng (tỷ lệ, trung bình, Se/Sp, AUC…) — không có giả thuyết vô hiệu
# 01/12/2026 (CI #452, kịch bản rct_ni): thử nghiệm KHÔNG KÉM HƠN/TƯƠNG ĐƯƠNG (G3_checkpoint.hypothesis_type) suy luận
# bằng vị trí cận KTC so với BIÊN, không bằng giá trị không hiệu ứng — KTC chứa 0 là kết quả mong đợi, không phải «không
# có ý nghĩa». Kết luận phải nêu phán quyết so với biên (đạt / chưa chứng minh được); chiều nhóm là quyết định thống kê
# viên (G6), bộ chấm không tự suy.
GIA_THUYET_BIEN = frozenset({"non_inferiority", "equivalence"})
_PHAN_QUYET_BIEN = re.compile(r"khong\s+kem\s+hon|tuong\s+duong|non.?inferior|equivalen")
# 27/12/2026 (diễn tập thuần tập có kết cục là số đo): «chưa thấy khác biệt», «không thấy liên quan» là cách viết thường
# gặp nhất mà luật không nhận nên chặn oan. Chiều ngược lại, «không ghi nhận biến cố bất lợi» nói về an toàn, không phải
# lời thừa nhận kết cục chính không khác nhau.
_THUA_NHAN_KHONG_Y_NGHIA = re.compile(
    r"khong\s+(?:co\s+)?(?:khac\s+biet|y\s+nghia|lien\s+quan|cai\s+thien)"
    r"|(?:khong|chua)\s+(?:cho\s+thay|ghi\s+nhan|tim\s+thay)"
    r"(?!\s+(?:duoc\s+|them\s+|co\s+)?(?:bien\s+co|tac\s+dung\s+(?:phu|khong)|tai\s+bien|(?:ca\s+)?tu\s+vong))"
    r"|(?:khong|chua)\s+(?:nhan\s+|phat\s+hien\s+)?thay\s+(?:co\s+)?(?:su\s+|moi\s+|muc\s+)?"
    r"(?:khac\s+(?:biet|nhau)|chenh|lien\s+quan|cai\s+thien|hieu\s+qua|loi\s+ich|bang\s+chung)"
    r"|chua\s+du\s+bang\s+chung|\bno\s+(?:significant|statistically|evidence)"
    r"|\bdid\s+not\b|\bwas\s+not\b|\bwere\s+not\b|\bnot\s+(?:significant|associated)")


def _khong_dau(van: Any) -> str:
    import unicodedata  # noqa: PLC0415

    s = unicodedata.normalize("NFD", str(van or "").replace("đ", "d").replace("Đ", "D"))
    return re.sub(r"\s+", " ", "".join(c for c in s if unicodedata.category(c) != "Mn").lower())


# 01/12/2026 (CI #452: 10 kịch bản giả lập kẹt REVIEW «Kết luận không nhắc kết cục chính» dù Kết luận nêu đúng):
# KHUNG ĐO / CỬA SỔ / PHẠM VI của tên kết cục không phải bản thân kết cục — «Gãy xương mọi vị trí trong thời gian theo
# dõi» ↔ Kết luận «nguy cơ gãy xương»; «Thời gian đến gãy xương đầu tiên» ↔ «nguy cơ tức thời gãy xương»; «Độ chính
# xác chẩn đoán của FIB-4 đối với xơ hoá gan tiến triển» ↔ «FIB-4 … độ nhạy thấp … xơ hoá tiến triển» (STARD: kết cục =
# chỉ số × bệnh đích). Gỡ trên chữ CÓ DẤU, trước khi bỏ dấu. 22/12/2026 (diễn tập hai đề tài thật): «trong cửa sổ 12
# tháng» và cách hỏi «hỏi trực tiếp» cũng là khung đo — Kết luận nêu đúng kết cục vẫn bị xếp REVIEW.
_KHUNG_TEN_KET_CUC = re.compile(
    r"\bthời\s+gian\s+(?:cho\s+)?(?:đến|tới)\b|\b(?:độ\s+chính\s+xác|giá\s+trị)\s+chẩn\s+đoán\b"
    r"|\btrong\s+cửa\s+sổ\s+(?:\d+\s+(?:ngày|tuần|tháng|năm)|dữ\s+liệu)\b|\bhỏi\s+trực\s+tiếp\b"
    r"|\btrong\s+(?:suốt\s+)?thời\s+gian\s+theo\s+dõi\b|\b(?:vì|do)\s+mọi\s+nguyên\s+nhân\b|\bđầu\s+tiên\b")
# Hư từ — so trên chữ CÓ DẤU: bỏ dấu trước thì «trọng» (lượng) thành «trong», «vôi» (hoá) thành «với», «TÁI» (nhập
# viện) thành «tại» ⇒ mất từ nội dung.
_HU_TU = frozenset({"của", "đối", "với", "và", "các", "những", "cho", "trong", "mọi", "vì", "ở", "tại", "là", "có",
                    "được", "bởi", "khi", "of", "the", "and", "for", "with", "in", "at", "by", "to", "all", "any"})


def _tu_noi_dung(van: str) -> List[str]:
    """Từ nội dung (đã bỏ dấu, > 2 ký tự) của một văn bản: bỏ ngoặc, bỏ hư từ trên chữ có dấu."""
    import unicodedata  # noqa: PLC0415

    s = unicodedata.normalize("NFC", re.sub(r"\([^)]*\)", " ", str(van or ""))).lower()
    return [k for t in re.findall(r"[^\W_]+", s) if t not in _HU_TU
            for k in re.findall(r"[a-z0-9]+", _khong_dau(t)) if len(k) > 2]


def _tu_cot_loi_ket_cuc(ten: str) -> List[str]:
    """Từ nội dung CỐT LÕI của tên kết cục: gỡ khung đo/cửa sổ/phạm vi (`_KHUNG_TEN_KET_CUC`); gỡ hết thì giữ cả tên."""
    import unicodedata  # noqa: PLC0415

    goc = unicodedata.normalize("NFC", str(ten or "")).lower()
    return _tu_noi_dung(_KHUNG_TEN_KET_CUC.sub(" ", goc)) or _tu_noi_dung(goc)


def _co_nhac(muc: str, ten: str) -> bool:
    """Mục có nhắc kết cục chính không — ≥ 60 % (làm tròn LÊN) từ nội dung CỐT LÕI của tên có mặt (chịu được viết lại
    nhẹ và khung đo khác cách nói; không nhận một hai chữ chung chung như «nhập viện» thay «tái nhập viện 30 ngày»)."""
    tu = _tu_cot_loi_ket_cuc(ten)
    if not tu:
        return False
    co = set(re.findall(r"[a-z0-9]+", _khong_dau(muc)))
    return sum(t in co for t in tu) >= max(1, -(-6 * len(tu) // 10))


def ket_cuc_chinh_da_chot(meta: Mapping[str, Any]) -> str:
    """Tên kết cục chính đã chốt — đọc bằng bộ đọc CHUẨN khung_de_tai.ket_cuc_chinh (G1 trước, G0 sau; nhận cả dạng
    chuỗi lẫn {name, measure, timepoint, type})."""
    import khung_de_tai as KDT  # noqa: PLC0415

    ten = KDT.ket_cuc_chinh(meta or {}).get("name")
    return str(ten).strip() if PC.co_noi_dung_that(ten) else ""


def y_nghia_ket_cuc_chinh(out_dir: Path, study: str, ten: str) -> Any:
    """True/False = KTC 95% của kết cục chính loại trừ / chứa giá trị không hiệu ứng (1 với thước đo tỷ số, 0 với hiệu
    số); KHONG_AP_DUNG = thước đo ước lượng (tỷ lệ, trung bình, độ nhạy/đặc hiệu, AUC…) không có giả thuyết vô hiệu;
    None = không đọc được (chưa có bản diễn giải, không có bảng, KTC không đọc được)."""
    import dien_giai_ket_qua as DG  # noqa: PLC0415

    p = DG.duong_dan(study, out_dir)
    if not p.is_file():
        return None
    van = p.read_text(encoding="utf-8")
    muc1 = DG._muc(van, DG.MUC[0])
    if not muc1:
        return None
    dau = van.find(muc1)
    bang = [h for d, _c, h in DG.cac_bang(van) if dau <= DG._vi_tri_dong(van, d) < dau + len(muc1)]
    if not bang or len(bang[0]) < 2 or any(c not in bang[0][0] for c in ("Kết cục", "Thước đo", "KTC 95%")):
        return None
    td = bang[0][0]
    dong = next((h for h in bang[0][1:] if len(h) == len(td) and _co_nhac(h[td.index("Kết cục")], ten)), None)
    if dong is None:
        dong = bang[0][1] if len(bang[0][1]) == len(td) else None
    if dong is None:
        return None
    thuoc_do = dong[td.index("Thước đo")]
    if _THUOC_DO_TY_SO.search(thuoc_do):
        khong = 1.0
    elif _THUOC_DO_HIEU_SO.search(thuoc_do):
        khong = 0.0
    else:
        return KHONG_AP_DUNG
    m = DG._KTC.search(dong[td.index("KTC 95%")].replace("−", "-"))
    if not m:
        return None
    duoi, tren = (float(x.replace(",", ".")) for x in m.groups())
    return not duoi <= khong <= tren


def _muc_den_tieu_de_sau(text: str, ten: str) -> str:
    """Mục từ tiêu đề `ten` tới tiêu đề Markdown «## …» kế tiếp (Kết luận thường tiếp «LỜI CẢM ƠN»/«KHAI BÁO»)."""
    i = text.find(ten)
    if i < 0:
        return ""
    j = text.find("\n## ", i + len(ten))
    return text[i: j if j > 0 else len(text)]


def cham_chong_spin(text: str, out_dir: Path, study: str, meta: Mapping[str, Any],
                    design_code: Optional[str], gui: str = "") -> Dict[str, str]:
    """G7-AUTO-10 — {status, evidence}. Lỗi nói quá/nhân quả/kết cục chính không ý nghĩa mà kết luận không nói ⇒ BLOCK;
    thiếu dữ kiện để đối chiếu ⇒ REVIEW («chưa đo được», không bao giờ PASS). `gui`: chữ bản gửi đi, để xét cả tóm tắt
    tiếng Anh."""
    import dien_giai_ket_qua as DG  # noqa: PLC0415
    import khop_so_ban_thao as KS  # noqa: PLC0415

    tom_tat = _section(text or "", "TÓM TẮT", "I. GIỚI THIỆU")
    ket_luan = _muc_den_tieu_de_sau(text or "", "V. KẾT LUẬN")
    if not (tom_tat.strip() and ket_luan.strip()):
        return {"status": "REVIEW", "evidence": "chưa có Tóm tắt hoặc Kết luận — chưa đo được"}
    hai_muc = strip_placeholder_blocks(tom_tat + "\n" + ket_luan)
    loi: List[str] = []
    for bt, ly_do in DG._CUM_QUA_MUC:
        if bt.search(hai_muc):
            loi.append(f"nói quá: {ly_do}")
    if design_code in DG.THIET_KE_KHONG_CAN_THIEP:
        for bt, cum in DG._CUM_NHAN_QUA:
            if bt.search(hai_muc):
                loi.append(f"nhân quả: {cum} — thiết kế {design_code} chỉ cho thấy liên quan")
        # 29/12/2026 (bác sĩ: «Sửa cổng G7»): «làm tăng nguy cơ gãy xương» ở nghiên cứu thuần tập từng đạt vì danh sách
        # cụm chỉ có «gây ra», «là nguyên nhân». Thử nghiệm ngẫu nhiên được viết như vậy nên không vào nhánh này.
        loi += [f"nhân quả: {x} — thiết kế {design_code} chỉ cho thấy liên quan, viết «liên quan với nguy cơ cao hơn, "
                "thấp hơn»" for x in KS.soat_nhan_qua(Path(out_dir), study, text or "", gui)]
    ul = DG.uoc_luong_gan_da_tri(study, Path(out_dir))
    ban_luan = _muc_den_tieu_de_sau(text or "", "Tóm tắt phát hiện chính").split("\n**", 1)[0]
    loi += [f"trình ước lượng ca đầy đủ như kết quả chính trong khi SAP chốt gán đa trị "
            f"({DG._chu_uoc_luong(ul['chinh'])}): «{c[:110]}»"
            for c in DG.cau_dung_nham_ca_day_du(hai_muc + "\n" + ban_luan, ul)]
    # 24/12/2026: Kết luận «giảm khoảng một phần ba» trong khi RR gộp là 0,75 — độ lớn viết bằng chữ so với bảng G6.5
    ty_so = DG.ty_so_bang_chinh(study, Path(out_dir))
    if ty_so:
        loi += [f"độ lớn viết bằng chữ sai: {x}" for x in DG.do_lon_viet_sai(hai_muc + "\n" + ban_luan, ty_so)]
    # cả mục Bàn luận: lời «vững ở phân tích độ nhạy» thường nằm ở Điểm mạnh, không ở đoạn Tóm tắt phát hiện chính
    loi += DG.loi_vung_viet_sai(hai_muc + "\n" + _section(text or "", "IV. BÀN LUẬN", "V. KẾT LUẬN"),
                                DG.do_nhay_khac_ket_luan(study, Path(out_dir)))
    loi += [f"cặp số sai: {x}" for x in DG.cap_nguoi_bien_co_sai(
        hai_muc + "\n" + _section(text or "", "III. KẾT QUẢ", "V. KẾT LUẬN"), DG.cap_nguoi_bien_co(Path(out_dir)))]
    xem: List[str] = []
    ten = ket_cuc_chinh_da_chot(meta)
    if design_code == "qualitative":
        # Định tính không có kết cục chính định lượng (SRQR: câu hỏi/hiện tượng nghiên cứu) — chỉ kiểm cụm nói
        # quá/nhân quả.
        if loi:
            return {"status": "BLOCK", "evidence": "; ".join(loi)}
        return {"status": "PASS", "evidence": "thiết kế định tính — không có kết cục chính định lượng; Tóm tắt + "
                                              "Kết luận không có cụm nói quá/nhân quả"}
    if not ten:
        xem.append("chưa đọc được kết cục chính đã chốt (gate_params.G1/G0.primary_outcome)")
    else:
        for nhan, muc in (("Tóm tắt", tom_tat), ("Kết luận", ket_luan)):
            if not _co_nhac(muc, ten):
                xem.append(f"{nhan} không nhắc kết cục chính «{ten[:60]}»")
        gia_thuyet = str(_read_json(Path(out_dir) / "G3_checkpoint.json").get("hypothesis_type") or "")
        if gia_thuyet in GIA_THUYET_BIEN:
            if not _PHAN_QUYET_BIEN.search(_khong_dau(ket_luan)):
                xem.append(f"thử nghiệm {gia_thuyet}: Kết luận chưa nêu phán quyết so với biên (cận KTC so với biên "
                           "G3 margin — đạt hay chưa chứng minh được)")
            y_nghia = KHONG_AP_DUNG  # không đối chiếu với giá trị không hiệu ứng
        else:
            y_nghia = y_nghia_ket_cuc_chinh(Path(out_dir), study, ten)
        if y_nghia is None:
            xem.append("không đối chiếu được ý nghĩa kết cục chính (Bảng kết quả chính G6_DIEN_GIAI chưa đọc được)")
        elif y_nghia is False and not _THUA_NHAN_KHONG_Y_NGHIA.search(_khong_dau(ket_luan)):
            loi.append("kết cục chính KHÔNG có ý nghĩa (KTC 95% chứa giá trị không hiệu ứng) mà Kết luận không nói ra")
    if loi:
        return {"status": "BLOCK", "evidence": "; ".join(loi + xem)}
    if xem:
        return {"status": "REVIEW", "evidence": "; ".join(xem)}
    return {"status": "PASS", "evidence": f"Tóm tắt + Kết luận nêu kết cục chính «{ten[:60]}», không cụm nói quá/spin"}


def evaluate_g7_quality(
    *,
    manuscript_text: str,
    checkpoints: Mapping[str, Mapping[str, Any]],
    meta: Mapping[str, Any],
    artifact_paths: Optional[Mapping[str, Path]] = None,
    citation_verification_ok: Optional[bool] = None,
    guardrail_passed: Optional[bool] = None,
    design_drift_warning: Any = _UNSET,
    tien_de: Optional[Mapping[str, Mapping[str, str]]] = None,
    ban_word: str = "",  # 23/12/2026: lời báo tệp Word lạc hậu (`_word_lac_hau`)
    ket_qua_g6: Optional[Mapping[str, str]] = None,
    citation_detail: str = "",
    do_nhay_g6: Optional[Mapping[str, str]] = None,
    o_cho_du_kien: Optional[List[str]] = None,
    lech_alpha: Optional[List[str]] = None,
    khai_kiem_cheo: Optional[List[str]] = None,
    nhac_hinh: Optional[List[str]] = None,
    dien_sai_kieu: Optional[List[str]] = None,
    thieu_nguon: Optional[List[str]] = None,
    chong_spin: Optional[Mapping[str, str]] = None,
    k18_nop: Optional[Mapping[str, Any]] = None,
    o_nho: Optional[Mapping[str, str]] = None,
    la_gia_lap: bool = False,
    so_lieu: Optional[Any] = None,
) -> Dict[str, Any]:
    """Chấm G7 theo hai tầng: máy kiểm được vs người thật phải chốt.

    `k18_nop` (08/12/2026): kết quả `cham_k18_nop` (K18 chế độ nộp trên thân bài) — có ⇒ G7-AUTO-04 chấm thêm từng mục
    chuẩn báo cáo của thiết kế; None ⇒ người gọi không đo (kiểm đơn vị), G7-AUTO-04 chỉ xét đề mục IMRAD.

    `o_nho` (23/12/2026): kết quả doi_chieu_o_nho — quy tắc công bố ô nhỏ của SAP, gộp vào G7-AUTO-08; None ⇒ SAP không
    ghi quy tắc.

    `la_gia_lap` (23/12/2026): đề tài kiểm thử dùng «chưa có thông tin» làm lời điền trung tính; đề tài thật để chữ đó
    sau một nhãn là còn ô trống, G7-AUTO-05 không cho đạt.

    `checkpoints` là dict {"G0": {...}, "G1": {...}, …, "G7": {...}}.
    `tien_de` (04/10/2026, G7-01): trạng thái SỐNG G0–G6 do evaluate_study tính (tien_de_song); vắng ⇒ «không đo được»
    — KHÔNG BAO GIỜ đạt. `ket_qua_g6` (G7-05): kết quả doi_chieu_ket_qua_g6; vắng ⇒ không đạt.

    `so_lieu` (29/12/2026): kết quả `khop_so_ban_thao.soat` — cụm số của bản thảo cuối trái kết quả G6 ⇒ G7-AUTO-06
    CHẶN; câu chọn kết quả theo p, p đứng riêng không có trong kết quả, chỗ máy chưa đo được ⇒ G7-AUTO-06 chuyển người
    rà; None ⇒ người gọi không đo (kiểm đơn vị).

    `do_nhay_g6` (23/11/2026): kết quả doi_chieu_do_nhay_g6 — có ⇒ thêm G7-AUTO-08; None ⇒ đề tài không có đặc tả G6
    (tiêu chí không áp dụng). `o_cho_du_kien` (23/11/2026): ô chờ ở chỗ bộ sinh đã có dữ kiện để viết (o_cho_co_du_kien,
    gộp bản thảo hiện tại với bản bộ sinh vừa sinh — ghi ở G7_checkpoint) — có ⇒ G7-AUTO-05 CHẶN. `lech_alpha`
    (23/11/2026, lech_alpha_g7): α/số phía ghi trong bản thảo trái α SAP §12/G3 đã chốt — khẳng định trái cổng trước
    ⇒ G7-AUTO-06 CHẶN. `khai_kiem_cheo` (24/12/2026, khai_kiem_cheo_khong_chung): câu khai đã kiểm chéo bằng R/SPSS/cSEM
    mà tệp kiểm chéo của G6 không ghi khớp ⇒ G7-AUTO-06 CHẶN. `nhac_hinh` (24/12/2026, nhac_hinh_khong_co): câu trỏ tới
    hình không có trong bài hoặc gọi sai tên hình ⇒ G7-AUTO-06 CHẶN. `dien_sai_kieu` (23/11/2026): lỗi của chốt chung
    `quet_dien_sai_kieu.quet` trên bản thảo — có tham số ⇒ thêm G7-AUTO-09 (còn lỗi ⇒ CHẶN); None ⇒ người gọi không quét
    (kiểm đơn vị), tiêu chí không có dòng. `thieu_nguon` (26/12/2026, cau_thieu_nguon): câu của bản gửi đi dẫn chứng cứ
    mà không có số tài liệu tham khảo ⇒ G7-AUTO-07 không đạt.
    """
    artifact_paths = artifact_paths or {}
    automatic: List[Dict[str, str]] = []
    human: List[Dict[str, str]] = []
    khong_do = {"status": "REVIEW", "evidence": "không đo được tiền đề (chấm qua evaluate_study)"}
    td = {g: dict((tien_de or {}).get(g) or khong_do) for g in ("G0", "G1", "G2", "G3", "G4", "G5", "G6")}

    g7cp = checkpoints.get("G7") or {}
    if guardrail_passed is None:
        guard = g7cp.get("guardrail")
        status_str = str((guard or {}).get("status", "")) if isinstance(guard, Mapping) else ""
        errs = (guard or {}).get("errors") if isinstance(guard, Mapping) else None
        guardrail_passed = bool(status_str) and not errs

    automatic.append(_criterion(
        "G7-AUTO-00", "Guardrail liêm chính G7 sạch",
        "PASS" if guardrail_passed else "BLOCK",
        f"guardrail_passed={guardrail_passed}",
        "Sửa lỗi guardrail rồi sinh lại bản thảo.",
    ))

    # ── Tiền đề cổng trước — CHẤM SỐNG (G7-01) ───────────────────────────────
    # G1 là tiền đề CỨNG: không có thiết kế thì chuẩn báo cáo bị chọn sai (run_g7_auto.py rơi về "cohort"/STROBE cho
    # mọi đề tài), kéo theo cả checklist phụ lục sai.
    automatic.append(_criterion(
        "G7-AUTO-01", "Thiết kế nghiên cứu G1 đã chốt (quyết định chuẩn báo cáo) — chấm sống",
        "BLOCK" if td["G1"]["status"] == "BLOCK" else td["G1"]["status"],
        td["G1"]["evidence"],
        "Chạy `python tools/run_g1_auto.py --study <mã>` và chốt G1; không có thiết kế đã chốt thì chuẩn báo cáo "
        "(CONSORT/STROBE/PRISMA…) sẽ bị chọn sai cho cả bản thảo.",
    ))

    # SỬA 2026-07-31 (audit tautology vòng 2, G7-AUTO-01b — reverse-tautology do stale cache): khi caller đã tính SỐNG
    # (evaluate_study() gọi GC.resolve_design_code() ngay lúc chấm), dùng giá trị đó thay vì tin cache.
    design_drift = (
        design_drift_warning if design_drift_warning is not _UNSET
        else g7cp.get("design_drift_warning")
    )
    automatic.append(_criterion(
        "G7-AUTO-01b", "Mã thiết kế KHÔNG lệch giữa G1 và G2",
        "BLOCK" if design_drift else "PASS",
        design_drift or "G1/G2 khớp thiết kế (hoặc chỉ một nơi có giá trị)",
        "G1 suy luận và G2 (nơi bác sĩ có thể truyền --design tường minh) lệch nhau — "
        "chạy lại G1/G2 cho khớp trước khi tin chuẩn báo cáo của bản thảo này. Xem "
        "gate_contract.py::resolve_design_code().",
    ))

    tien_de_0234 = {g: td[g] for g in ("G0", "G2", "G3", "G4")}
    chan = [g for g, v in tien_de_0234.items() if v["status"] == "BLOCK"]
    chua = [g for g, v in tien_de_0234.items() if v["status"] != "PASS"]
    automatic.append(_criterion(
        "G7-AUTO-02", "Đủ tiền đề G0/G2/G3/G4 (câu hỏi · đạo đức · cỡ mẫu · SAP) — chấm sống",
        "BLOCK" if chan else "REVIEW" if chua else "PASS",
        "; ".join(v["evidence"] for v in tien_de_0234.values()),
        "Bản thảo chỉ là KHUNG cho tới khi các cổng này PASS thật (G2 ký IRB, G4 ký SAP); đừng gửi đi.",
    ))

    # ── Kết quả thật (G7-05) ─────────────────────────────────────────────────
    results_final = meta.get("results_final") is True
    kq = dict(ket_qua_g6 or {"status": "REVIEW", "evidence": "chưa đối chiếu đầu ra G6 (chấm qua evaluate_study)"})
    g56_chan = [g for g in ("G5", "G6") if td[g]["status"] == "BLOCK"]
    g56_ok = all(td[g]["status"] == "PASS" for g in ("G5", "G6"))
    automatic.append(_criterion(
        "G7-AUTO-03", "Kết quả phân tích THẬT: G5 khoá + G6 xác nhận + đầu ra G6 sau khoá, N khớp bản thảo",
        "BLOCK" if (g56_chan or kq["status"] == "BLOCK") else
        "PASS" if (results_final and g56_ok and kq["status"] == "PASS") else "REVIEW",
        f"{td['G5']['evidence']}; {td['G6']['evidence']}; {kq['evidence']}; study_meta.results_final={results_final}",
        "Khóa dữ liệu (G5) → chạy phân tích (G6/run_stats_analysis.py) → điền số THẬT từ G6_analysis_summary.json → "
        "bác sĩ đặt results_final=true trong study_meta.json. Hệ KHÔNG tự bật cờ này.",
    ))

    # ── Artifact ─────────────────────────────────────────────────────────────
    # LƯU Ý PHẠM VI (audit tautology vòng 2, 2026-07-31): tiêu chí này CHỈ bắt xóa/cắt SAU KHI SINH, KHÔNG thẩm định
    # nội dung khoa học — việc đó thuộc G7-HUMAN-04 (đọc lại toàn văn) và G8 (bình duyệt độc lập).
    text = PC.chu_sach(manuscript_text)
    missing_sections = [s for s in REQUIRED_A8_SECTIONS
                        if s.casefold() not in text.casefold()]
    if not text.strip():
        art_status, art_evidence = "BLOCK", "Không đọc được artifact A8"
    elif missing_sections:
        art_status = "BLOCK"
        art_evidence = f"A8 thiếu mục: {', '.join(missing_sections)}"
    else:
        art_status = "PASS"
        art_evidence = f"A8 đủ {len(REQUIRED_A8_SECTIONS)} mục IMRAD"
    # Dòng G7-AUTO-04 được nối SAU khối ô trống bên dưới: phần K18 chế độ nộp cần biết bản thảo còn ô chờ hay không.

    # ── Ô còn trống — DÙNG CHUNG bộ quét của G8 (G7-06) ─────────────────────
    # Bản cũ chỉ đếm «[CẦN KẾT QUẢ THẬT]» ⇒ PASS khi còn [CẦN…] ngoài kết quả, «___», «[Tác giả] et al.», «[Năm]»,
    # «[TRÍCH DẪN CHƯA XÁC MINH]». Nay gọi CHÍNH g8_quality_gate.manuscript_residues (G8-AUTO-04) để hai cổng nói MỘT
    # chuyện về «bản thảo còn ô chưa soạn» — G7 REVIEW, G8 CHẶN.
    ph = count_placeholders(text)
    try:
        import g8_quality_gate as G8Q  # noqa: PLC0415 — import lười, tránh vòng import
        con_trong = G8Q.manuscript_residues(text)
        # Điều phối G7↔G8 (05/10/2026, lộ khi chạy chuỗi thật G7 PASS → G8): bản thảo G7 đã PASS vẫn bị G8-AUTO-04
        # CHẶN vì dòng chỉ dẫn «> • Dùng agent `kiem-chung-trich-dan`…» của khuôn — G7 chỉ quét ô trống, G8 quét cả
        # vệt công cụ nội bộ. Nay G7 dùng ĐỦ hai bộ quét của G8: G7 PASS ⇒ G8-AUTO-04 không còn gì để chặn.
        con_trong = con_trong + [f"vệt công cụ nội bộ: {v}" for v in G8Q.scan_internal_traces(text)]
    except ImportError:  # pragma: no cover - lưới an toàn
        con_trong = [f"{ph['total']} ô [CẦN…]"] if ph["total"] else []
    # Lỗi CẤU TRÚC đứng trước (bằng chứng chỉ hiện 3 dòng đầu).
    con_trong = [f"ô «[CẦN» KHÔNG đóng ngoặc: «{x}…»" for x in o_can_chua_dong(_chuan_hoa_chinh_ta(text))] + con_trong
    trung_tinh = nhan_chua_co_thong_tin(text)
    if trung_tinh and not la_gia_lap:
        con_trong = con_trong + [f"nhãn chưa có nội dung: «{x}»" for x in trung_tinh]
    # 23/11/2026: ô chờ ở chỗ bộ sinh ĐÃ CÓ dữ kiện đã chốt để viết là LỖI BỘ SINH (không phải phần tác giả còn nợ)
    # ⇒ CHẶN, kể cả khi người điền đã lấp ô đó (bộ sinh ghi ô của bản vừa sinh vào G7_checkpoint).
    o_du_kien = list(dict.fromkeys(o_cho_du_kien or []))

    # 08/12/2026 (K18 chế độ NỘP, NTC-G7-2 «Báo cáo đúng chuẩn của thiết kế»): đủ đề mục IMRAD chưa phải đủ chuẩn báo
    # cáo — bản thảo khung xương thiếu 12–23 mục CONSORT/STROBE… từng qua G7 rồi qua cả G8 máy. Nay G7-AUTO-04 chấm
    # thêm từng mục chuẩn báo cáo của thiết kế (+ chuẩn riêng của biến thể) bằng K18 chế độ nộp trên THÂN bài. Bản thảo
    # đã hết ô chờ (tự nhận là bản nộp) mà còn mục thiếu ⇒ CHẶN; còn ô chờ ⇒ REVIEW kèm danh sách mục thiếu (sẽ chặn khi
    # hết ô mà vẫn thiếu); mục K18 chưa đo được ⇒ REVIEW, không bao giờ PASS. Không thêm mã tiêu chí mới: phép đo nằm
    # trong G7-AUTO-04 vốn đã thuộc NTC-G7-2 (ánh xạ bác sĩ đã duyệt giữ nguyên).
    if art_status == "PASS" and k18_nop is not None:
        art_status, art_evidence = trang_thai_k18_nop(
            k18_nop, ban_nop=not con_trong and ph["results"] == 0, tien_to=art_evidence)
    automatic.append(_criterion(
        "G7-AUTO-04", "Artifact A8 đủ cấu trúc IMRAD và đủ mục chuẩn báo cáo của thiết kế (K18 chế độ nộp)",
        art_status, art_evidence,
        "Sinh lại bản thảo bằng run_g7_auto.py; mục chuẩn báo cáo còn thiếu thì viết bổ sung vào THÂN bài (không "
        "viết vào phụ lục bảng kiểm) rồi đo lại: python3 tools/kiem_ban_thao_tap_chi.py <bản thảo> --tap-chi "
        "<tạp chí> --nop.",
    ))

    automatic.append(_criterion(
        "G7-AUTO-05", "Không còn ô trống / ô mẫu chưa soạn trong phần bản thảo gửi tạp chí",
        "BLOCK" if o_du_kien else "PASS" if not con_trong and ph["results"] == 0 and not ban_word else "REVIEW",
        (f"ô chờ ở chỗ bộ sinh đã có dữ kiện đã chốt, hoặc ô/dòng cho trường không áp dụng với thiết kế (lỗi bộ sinh): "
         f"{' · '.join(o_du_kien)}; " if o_du_kien else "")
        + (f"còn {len(con_trong)} dòng chưa soạn: {' · '.join(con_trong[:3])}" if con_trong
           else "không còn ô trống/ô mẫu") + f"; [CẦN KẾT QUẢ THẬT]={ph['results']}"
        + (f"; đề tài kiểm thử còn {len(trung_tinh)} nhãn «chưa có thông tin», đề tài thật thì mục này không đạt"
           if trung_tinh and la_gia_lap else "")
        + (f"; {ban_word}" if ban_word else ""),
        "Điền nội dung thật (kết quả, trích dẫn, tác giả/tạp chí/năm) — KHÔNG nộp khi còn ô này. Ô ở chỗ đã có dữ kiện "
        "đã chốt: sửa bộ sinh run_g7_auto.py rồi sinh lại — không điền tay. Tệp Word cũ hơn bản thảo: python3 "
        "tools/ban_nop_g7.py --study <mã> --ghi.",
    ))

    # ── Khẳng định trần về việc chưa làm (G7-02) ─────────────────────────────
    # Tín hiệu lấy từ NGUỒN THẨM QUYỀN (chấm sống G2/G4/G5) — bản cũ tin cờ meta trần (chuỗi «[CẦN NGÀY]» cũng bật).
    g2cp = checkpoints.get("G2") or {}
    g2_ok = td["G2"]["status"] == "PASS"
    mien_dong_thuan = g2cp.get("g2_icf_waiver_approved") is True
    signals = {
        "irb_approved": g2_ok,
        "registered": g2_ok and PC.co_noi_dung_that(g2cp.get("g2_registration")),
        "sap_locked": td["G4"]["status"] == "PASS",
        "db_locked": td["G5"]["status"] == "PASS",
        "consent": g2_ok and not mien_dong_thuan,
    }
    claims = (find_unsupported_claims(text, signals)
              + [f"α/số phía trái SAP đã chốt: {x}" for x in (lech_alpha or [])]
              + [f"khai kiểm chéo chưa có tệp chứng: {x}" for x in (khai_kiem_cheo or [])]
              + [f"trỏ tới hình không đúng: {x}" for x in (nhac_hinh or [])])
    # 29/12/2026 (CAPA-20261228-01): bản thảo sửa sau khi máy dựng, tỷ số 1,33 thành 0,33 hay 198/1490 thành 98/1490,
    # vẫn đạt và đi tới bước khoá gói phát hành. Con số trái kết quả G6 là khẳng định trái bằng chứng của cổng trước.
    lech_so = list(getattr(so_lieu, "lech", []) or [])
    can_ra = list(getattr(so_lieu, "xem", []) or [])
    claims += [f"số trái kết quả G6: {x}" for x in lech_so]
    noi = [*claims, *(f"cần người rà: {x}" for x in can_ra)]
    automatic.append(_criterion(
        "G7-AUTO-06", "Không khẳng định điều chưa có bằng chứng ở cổng trước; số của bản thảo khớp kết quả G6",
        "BLOCK" if claims else "REVIEW" if can_ra else "PASS",
        "; ".join(noi[:8]) + (f" (+{len(noi) - 8} chỗ nữa)" if len(noi) > 8 else "") if noi
        else "không thấy khẳng định trần" + (f"; {so_lieu.so_cum} cụm số khớp kết quả G6" if so_lieu else ""),
        "Việc chưa xảy ra: xoá hoặc đổi thành [CẦN…] cho tới khi có thật. Số trái kết quả G6: sửa bản thảo theo dòng "
        "kết quả nêu trong bằng chứng, không sửa kết quả theo bản thảo; số tính ngoài hệ thì đưa phép tính vào G6 rồi "
        "mới viết; số của nghiên cứu khác thì ghi số tài liệu tham khảo ngay trong câu. Xem đủ: python3 "
        "tools/khop_so_ban_thao.py --study <mã>. Đây là loại sai phạm liêm chính bị tạp chí rút bài.",
    ))

    # ── Trích dẫn đã kiểm chứng (A12) — hàm CHUẨN của G10 (G7-07) ───────────
    if citation_verification_ok is None:
        cit_status, cit_evidence = "REVIEW", citation_detail or "chưa có artifact A12"
    elif citation_verification_ok:
        cit_status, cit_evidence = "PASS", citation_detail or "A12 đạt"
    else:
        cit_status, cit_evidence = "REVIEW", citation_detail or "A12 có nhưng chưa sạch"
    if thieu_nguon:
        cit_status, cit_evidence = "REVIEW", (
            f"{len(thieu_nguon)} câu dẫn chứng cứ chưa có số tài liệu tham khảo: "
            f"{'; '.join(x[:170] for x in thieu_nguon[:3])}; {cit_evidence}")
    automatic.append(_criterion(
        "G7-AUTO-07", "Trích dẫn đã được kiểm chứng (A12)", cit_status, cit_evidence,
        "Chạy agent `kiem-chung-trich-dan` + tools/check_citation_retraction.py --study <mã>, ghi kết quả vào "
        "A12_CITATION_VERIFICATION_<study>.md — run_g10_assemble.py sẽ CHẶN nếu thiếu. Câu chưa có nguồn: ghi PMID "
        "ngay trong câu ở phần diễn giải (study_meta.json) rồi sinh lại; không có nguồn thì bỏ câu.",
    ))

    # ── §5 đủ phân tích độ nhạy SAP cam kết (23/11/2026) ─────────────────────
    do_nhay_g6 = gop_xau_nhat(do_nhay_g6, o_nho)
    if do_nhay_g6 is not None:
        automatic.append(_criterion(
            "G7-AUTO-08", "Kết quả có đủ mọi phân tích SAP cam kết (đặc tả G6: độ nhạy ở §5; phụ, nhóm nhỏ, mô tả) "
            "và theo quy tắc công bố ô nhỏ của SAP",
            str(do_nhay_g6.get("status") or "REVIEW"), str(do_nhay_g6.get("evidence") or ""),
            "Chạy `chay_sap_g6.py chay` đủ đặc tả trên dữ liệu đã khoá rồi sinh lại bản thảo (run_g7_auto.py) — §5 "
            "phải có mọi mục vai «do_nhay», các mục còn lại có mọi phân tích phụ/nhóm nhỏ/mô tả; không bỏ mục nào, "
            "không thêm mục ngoài đặc tả. Ô dưới ngưỡng công bố của SAP: gộp mức hoặc ghi «< k» rồi chấm lại; máy chỉ "
            "che trên bản thảo, tệp kết quả G6 giữ số đủ.",
        ))

    # ── G7-AUTO-10 — chống spin ở Tóm tắt/Kết luận (30/11/2026, NTC-G7-6) — xem cham_chong_spin ──
    if chong_spin is not None:
        automatic.append(_criterion(
            "G7-AUTO-10", "Không «spin» ở Tóm tắt và Kết luận: nêu đúng kết cục chính và độ chắc chắn",
            str(chong_spin.get("status") or "REVIEW"), str(chong_spin.get("evidence") or "chưa đo được"),
            "Viết lại Tóm tắt/Kết luận theo kết cục chính đã chốt; kết cục chính không có ý nghĩa thì nói rõ, không "
            "nhấn kết cục phụ/nhóm nhỏ; bỏ cụm nói quá; thiết kế quan sát chỉ nói «liên quan».",
        ))

    # ── Điền sai kiểu (23/11/2026 — chốt chung quet_dien_sai_kieu) ─────────────
    if dien_sai_kieu is not None:
        automatic.append(_criterion(
            "G7-AUTO-09", "Không điền sai kiểu (số đứng lẻ, mã số ở ô hỏi người, số chưa làm tròn, dấu chấm thập phân, "
                          "ký hiệu nội bộ)",
            "BLOCK" if dien_sai_kieu else "PASS",
            "; ".join(dien_sai_kieu[:6]) + (f" (+{len(dien_sai_kieu) - 6} lỗi)" if len(dien_sai_kieu) > 6 else "")
            if dien_sai_kieu else "không có lỗi điền sai kiểu",
            "Sửa bộ sinh (run_g7_auto.py: số G6 qua `hien_so_g6`, số khác qua `quet_dien_sai_kieu.viet_so`) hoặc "
            "câu trả lời của ô rồi sinh lại — không sửa tay số trong bản thảo. Đo: python3 "
            "tools/quet_dien_sai_kieu.py --tep <bản thảo>.",
        ))

    # ── Tầng HUMAN — giá trị phải là NỘI DUNG THẬT (G7-06) ──────────────────
    g7 = _g7_meta(meta)

    def _that(v: Any) -> bool:
        return isinstance(v, str) and PC.co_noi_dung_that(v)

    title_ok = _that(g7.get("title"))
    authors_ok = _that(g7.get("authors"))
    human.append(_criterion(
        "G7-HUMAN-01", "Tiêu đề và danh sách tác giả đã chốt",
        "PASS" if (title_ok and authors_ok) else "REVIEW",
        f"title={'có' if title_ok else 'thiếu/ô trống'}; authors={'có' if authors_ok else 'thiếu/ô trống'}",
        "Điền gate_params.G7.title và .authors (tên/đơn vị/ORCID) — chuỗi nội dung thật, không phải true/[TBD].",
    ))

    missing_decl = [label for key, label in ICMJE_DECLARATIONS if not _that(g7.get(key))]
    missing_decl += khai_bao_trong_ban_thao(text)
    human.append(_criterion(
        "G7-HUMAN-02", "Đủ khai báo bắt buộc theo ICMJE",
        "PASS" if not missing_decl else "REVIEW",
        f"thiếu/ô trống: {', '.join(missing_decl)}" if missing_decl
        else "5/5 khai báo có nội dung (gate_params.G7 và mục KHAI BÁO của bản thảo)",
        "Điền author_contributions · coi_declared · funding_declared · data_sharing_statement · ai_use_declared "
        "trong gate_params.G7 bằng câu khai báo thật (không phải true, «TBD», «[TÁC GIẢ ĐIỀN…]») VÀ đưa đúng năm "
        "khai báo đó vào mục «## KHAI BÁO» của bản thảo (nhãn in đậm: Xung đột lợi ích · Tài trợ · Công cụ AI · Đóng "
        "góp tác giả · Tính có sẵn dữ liệu).",
    ))

    journal_ok = _that(g7.get("target_journal"))
    human.append(_criterion(
        "G7-HUMAN-03", "Đã chọn tạp chí đích",
        "PASS" if journal_ok else "REVIEW",
        f"target_journal={g7.get('target_journal') or 'thiếu'}",
        "Điền target_journal; định dạng và giới hạn từ phụ thuộc tạp chí.",
    ))

    # G7-09: xác nhận «đã đọc lại toàn văn» gắn DẤU nội dung bản thảo — sửa bản thảo sau khi xác nhận ⇒ hết hiệu lực.
    import cong_song as CS  # noqa: PLC0415
    dau_ban_thao = CS.dau_van_tay(text.replace("\r\n", "\n"))
    read_ok = g7.get("manuscript_reviewed_confirmed") is True
    dau_khop = g7.get("dau_van_tay_chot") == dau_ban_thao
    human.append(_criterion(
        "G7-HUMAN-04", "Tác giả đã đọc lại TOÀN VĂN đúng bản thảo hiện tại",
        "PASS" if (read_ok and dau_khop) else "REVIEW",
        f"manuscript_reviewed_confirmed={read_ok}; dấu bản thảo hiện tại {dau_ban_thao}"
        + ("" if dau_khop else " — dau_van_tay_chot vắng hoặc KHÁC (bản thảo đã sửa sau khi xác nhận?)"),
        "Đọc lại toàn văn (đặc biệt Methods §7 đạo đức và Section III kết quả) rồi đặt "
        f"manuscript_reviewed_confirmed=true và dau_van_tay_chot=\"{dau_ban_thao}\". Bản nháp do công cụ sinh KHÔNG "
        "được gửi đi khi chưa có người đọc lại.",
    ))

    role = str(g7.get("reviewed_by_role") or "").strip().casefold()
    sign_ok = role in _REVIEW_ROLES and _valid_iso_time(g7.get("reviewed_at"))
    human.append(_criterion(
        "G7-HUMAN-05", "Có vai trò và thời điểm chốt bản thảo",
        "PASS" if sign_ok else "REVIEW",
        f"vai trò={role or 'thiếu'}; reviewed_at={g7.get('reviewed_at') or 'thiếu'}",
        "Ghi reviewed_by_role (PI/tác giả liên lạc) và reviewed_at dạng ISO-8601.",
    ))

    # ── Kết luận ─────────────────────────────────────────────────────────────
    auto_blocked = any(r["status"] == "BLOCK" for r in automatic)
    auto_review = any(r["status"] == "REVIEW" for r in automatic)
    human_complete = all(r["status"] == "PASS" for r in human)

    if auto_blocked:
        status = STATUS_BLOCKED
    elif auto_review or not human_complete:
        status = STATUS_DRAFT_READY
    else:
        status = STATUS_CONFIRMED

    pending = [r["action"] for r in automatic + human
               if r["status"] != "PASS" and r.get("action")]

    manifest: Dict[str, Dict[str, str]] = {}
    for key, path in artifact_paths.items():
        p = Path(path)
        if p.exists():
            manifest[key] = {"path": _duong_dan_bao_cao(p),  # tương đối theo gốc repo — không ghi /Users/…
                             "sha256": hashlib.sha256(p.read_bytes()).hexdigest()}

    report: Dict[str, Any] = {
        "schema_version": "1.0",
        "contract_version": QUALITY_CONTRACT_VERSION,
        "status": status,
        "automated_checks_passed": not auto_blocked,
        "human_confirmation_complete": human_complete,
        "automatic_criteria": automatic,
        "human_criteria": human,
        "pending_actions": pending,
        "placeholder_counts": ph,
        "manuscript_residues": con_trong,
        "unsupported_claims": claims,
        "dau_ban_thao": dau_ban_thao,
        "artifact_manifest": manifest,
        "standards_basis": list(_STANDARDS_BASIS),
        "scope_statement": (
            "PASS_G7_CONFIRMED KHÔNG có nghĩa bản thảo tốt, đúng khoa học hay đáng "
            "đăng. Nó chỉ xác nhận: tiền đề G0–G6 PASS thật, kết quả G6 có thật và khớp N, không còn ô trống bắt "
            "buộc, không còn khẳng định về việc chưa làm, trích dẫn đã qua A12, và tác giả thật đã đọc lại ĐÚNG bản "
            "này và chốt khai báo ICMJE. Thẩm định khoa học là việc của G8 (bình duyệt độc lập) và của người bình "
            "duyệt tạp chí."
        ),
    }

    if status == STATUS_DRAFT_READY:
        report["needs_input"] = GC.needs_input(
            GC.REASON_MISSING_DATA if ph["results"] else GC.REASON_MISSING_INTEGRITY,
            (f"Bản thảo còn {ph['results']} ô [CẦN KẾT QUẢ THẬT]"
             if ph["results"] else
             "Bản thảo chưa đủ điều kiện (tiền đề/kết quả G6/ô trống/khai báo/đọc lại toàn văn)")
            + " — chưa được coi là sẵn sàng cho G8.",
            "sửa exports/<study>/study_meta.json → gate_params.G7 rồi chạy: "
            "python tools/g7_quality_gate.py --study <study>",
            must_not_fabricate=["kết quả thống kê", "số IRB", "số đăng ký",
                                "danh sách tác giả"],
            study_meta_patch={"gate_params": {"G7": {"manuscript_reviewed_confirmed": True,
                                                     "dau_van_tay_chot": dau_ban_thao}}},
        )
    return report


# ════════════════════════════════════════════════════════════════════════════
# Báo cáo
# ════════════════════════════════════════════════════════════════════════════

def write_quality_report(study: str, out_dir: Path,
                         report: Mapping[str, Any]) -> Path:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "G7_QUALITY_REPORT.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n")

    def _rows(key: str) -> List[str]:
        return [
            f"| {r['id']} | {r['label']} | {r['status']} | "
            f"{str(r['evidence']).replace('|', '/')} |"
            for r in report.get(key, [])
        ]

    ph = report.get("placeholder_counts") or {}
    lines = [
        f"# BÁO CÁO CHẤT LƯỢNG G7 (BẢN THẢO) — {study}",
        "",
        f"**Trạng thái:** `{report['status']}`  ·  "
        f"**Hợp đồng:** `{report.get('contract_version', '')}`",
        "",
        "> Báo cáo này chấm BẢN THẢO ĐANG CÓ TRÊN ĐĨA (kể cả phần bác sĩ đã viết tay),",
        "> không chấm bản do công cụ vừa sinh. `DRAFT_READY_NEEDS_HUMAN_REVIEW` là kết",
        "> quả ĐÚNG khi chưa có kết quả phân tích thật.",
        "",
        f"**Ô còn trống:** {ph.get('total', '?')} ô `[CẦN…]` — trong đó "
        f"{ph.get('results', '?')} ô `[CẦN KẾT QUẢ THẬT]` "
        f"(Methods {ph.get('methods', '?')} · Results {ph.get('results_section', '?')})",
        "",
        "## Kiểm tra tự động",
        "| Mã | Tiêu chí | Trạng thái | Bằng chứng |",
        "|---|---|---|---|",
        *_rows("automatic_criteria"),
        "",
        "## Xác nhận người thật",
        "| Mã | Tiêu chí | Trạng thái | Bằng chứng |",
        "|---|---|---|---|",
        *_rows("human_criteria"),
    ]

    claims = report.get("unsupported_claims") or []
    if claims:
        lines.extend(["", "## ⚠️ KHẲNG ĐỊNH CHƯA CÓ BẰNG CHỨNG (phải sửa trước khi nộp)"])
        lines.extend(f"- {c}" for c in claims)

    pending = report.get("pending_actions") or []
    if pending:
        lines.extend(["", "## Việc còn lại trước khi được ghi PASS_G7_CONFIRMED"])
        lines.extend(f"{i}. {a}" for i, a in enumerate(pending, 1))

    manifest = report.get("artifact_manifest") or {}
    if manifest:
        lines.extend(["", "## Manifest artifact",
                      "| Artifact | Đường dẫn | SHA-256 |", "|---|---|---|"])
        for key, item in manifest.items():
            lines.append(f"| {key} | {_duong_dan_bao_cao(item['path']).replace('|', '/')} | "
                         f"`{item['sha256']}` |")

    lines.extend(["", "## Nền chuẩn", "| Chuẩn | Phạm vi | Nguồn |", "|---|---|---|"])
    for item in report.get("standards_basis", []):
        lines.append(f"| {item['standard']} | {item['scope']} | {item.get('url', '')} |")

    lines.extend(["", "## Giới hạn phán định",
                  str(report.get("scope_statement") or ""),
                  "", "> Cần bác sĩ kiểm chứng."])

    md_path = out_dir / "G7_QUALITY_REPORT.md"
    md_path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    return md_path


def evaluate_study(study: str, out_dir: Path, *, write: bool = True,
                   repo_root: Optional[Path] = None) -> Dict[str, Any]:
    """Chấm lại G7 từ các file đã có — KHÔNG sinh lại bản thảo.

    Quan trọng: đọc artifact A8 TỪ ĐĨA, nên nếu bác sĩ đã viết tay vào đó, báo cáo
    này phản ánh đúng bản hiện tại chứ không phải bản khung ban đầu.
    `repo_root` (04/10/2026): gốc chứa exports/ để chấm sống tiền đề/tra sổ cái — mặc định suy từ out_dir.
    """
    out_dir = Path(out_dir)
    root = _goc_repo(out_dir, repo_root)
    checkpoints = {g: _read_json(out_dir / f"{g}_checkpoint.json")
                   for g in ("G0", "G1", "G2", "G3", "G4", "G5", "G6", "G7")}
    meta = _read_json(out_dir / "study_meta.json")

    # VÁ 04/10/2026 (soát từng cổng, G7-13): chỉ ĐÚNG tệp của đề tài — bản cũ dò glob «G7_A8_MANUSCRIPT_*.md» khi vắng
    # và có thể chấm nhầm bản sao lưu .bak cũ. Vắng ⇒ text rỗng ⇒ G7-AUTO-04 CHẶN.
    md_path = out_dir / f"G7_A8_MANUSCRIPT_{study}.md"
    try:
        text = PC.chu_sach(md_path.read_text(encoding="utf-8"))
    except OSError:
        text = ""

    # G7-07: kiểm A12 bằng hàm CHUẨN của G10 (receipt rút bài máy-ghi, không chỉ dòng chữ agent tự gõ) — bản cũ nhận
    # cả A12 mang dòng kết luận THẤT BẠI chính thức.
    citation_ok: Optional[bool]
    if (out_dir / f"A12_CITATION_VERIFICATION_{study}.md").exists():
        try:
            import run_g10_assemble as G10  # noqa: PLC0415 — import lười
            citation_ok, citation_detail = G10.citation_verification_ok(study, out_dir, kiem_ban_g10=False, cong="G7")
        except Exception as exc:  # noqa: BLE001 — không đo được ≠ sạch
            citation_ok, citation_detail = False, f"không chấm được A12: {type(exc).__name__}"
    else:
        citation_ok, citation_detail = None, "chưa có artifact A12"

    # G7-01/G7-05: tiền đề và kết quả G6 tính SỐNG.
    tien_de = tien_de_song(study, out_dir, repo_root=root)
    ket_qua_g6 = doi_chieu_ket_qua_g6(study, out_dir, text, repo_root=root)

    # SỬA 2026-07-30 (audit toàn diện G0-G10, G7-F1 — HIGH, FABRICATION_RISK): chạy lại guardrail_g7() TRÊN CHÍNH `text`
    # vừa đọc, không tin cache. VÁ 04/10/2026 (G7-08): guardrail biết số đăng ký THẬT của G2 đã duyệt (R2 không còn coi
    # mọi NCT là bịa) và khi nào kết quả đã THẬT (R5 hạ xuống cảnh báo).
    g2cp = checkpoints.get("G2") or {}
    dang_ky_g2 = g2cp.get("g2_registration") if tien_de["G2"]["status"] == "PASS" else None
    ket_qua_that = (meta.get("results_final") is True and ket_qua_g6.get("status") == "PASS"
                    and all(tien_de[g]["status"] == "PASS" for g in ("G5", "G6")))
    try:
        import run_g7_auto as G7  # noqa: PLC0415
        fresh_errors, _fresh_warnings = G7.guardrail_g7(text, dang_ky_g2=dang_ky_g2, ket_qua_that=ket_qua_that)
        guardrail_passed = not fresh_errors
    except ImportError:  # pragma: no cover - lưới an toàn
        guardrail_passed = None

    # SỬA 2026-07-31 (G7-AUTO-01b): tính SỐNG thay vì tin g7cp["design_drift_warning"] đóng băng.
    try:
        _dc_live, design_drift_warning = GC.resolve_design_code(out_dir)
    except Exception:  # pragma: no cover - lưới an toàn
        _dc_live, design_drift_warning = None, None

    import khop_so_ban_thao as KS  # noqa: PLC0415 — import lười, tránh vòng import

    gui = dung_ban_gui(out_dir, study, text)
    try:
        so_lieu = KS.soat(out_dir, study, text, gui[0]) if text.strip() else None
    except Exception as exc:  # noqa: BLE001 — không so được ≠ số đã khớp: người phải rà
        so_lieu = KS.KetQuaSo(xem=[f"chưa so được số với kết quả G6: {type(exc).__name__}"])
    report = evaluate_g7_quality(
        manuscript_text=text,
        checkpoints=checkpoints,
        meta=meta,
        artifact_paths={"A8": md_path} if md_path.exists() else {},
        citation_verification_ok=citation_ok,
        guardrail_passed=guardrail_passed,
        design_drift_warning=design_drift_warning,
        tien_de=tien_de,
        ket_qua_g6=ket_qua_g6,
        citation_detail=citation_detail,
        do_nhay_g6=doi_chieu_phan_tich_sap_g6(out_dir, text),
        o_nho=doi_chieu_o_nho(out_dir, study, text),
        ban_word=_word_lac_hau(out_dir, study, text),
        la_gia_lap=GC.is_synthetic_test_study(study, root),
        lech_alpha=lech_alpha_g7(out_dir, study, text),
        khai_kiem_cheo=khai_kiem_cheo_khong_chung(out_dir, text),
        nhac_hinh=nhac_hinh_khong_co(out_dir, text),
        dien_sai_kieu=_quet_dien_sai_kieu(text) + loi_chi_o_ban_gui(text, gui[0]),
        thieu_nguon=cau_thieu_nguon(gui[0]),
        chong_spin=cham_chong_spin(text, out_dir, study, meta, _dc_live, gui[0]),
        so_lieu=so_lieu,
        o_cho_du_kien=o_cho_co_du_kien(out_dir, study, text)
        + [str(x) for x in ((checkpoints.get("G7") or {}).get("o_cho_co_du_kien_khi_sinh") or [])],
        # 08/12/2026: K18 chế độ nộp trên thân bài, theo thiết kế SỐNG (cùng nguồn G7-AUTO-01b) + biến thể của đề tài.
        # 25/12/2026: chấm cả trên bản gửi đi (`ban_nop_g7.ban_sach`), không chỉ bản làm việc.
        k18_nop=them_k18_ban_gui(cham_k18_nop(text, _dc_live, meta), out_dir, study, text, _dc_live,
                                 meta, gui) if text.strip() else None,
    )
    if write:
        write_quality_report(study, out_dir, report)
    return report


def _word_lac_hau(out_dir: Path, study: str, text: str) -> str:
    """Lời báo khi tệp Word gửi tạp chí không dựng từ bản thảo hiện tại, bản dựng còn chữ nội bộ của hệ hoặc chưa đúng
    thể lệ tạp chí đích (25/12/2026); "" khi khớp và sạch, khi chưa có tệp Word, hoặc khi bản thảo còn là khung
    (23/12/2026: Word chỉ dựng lúc sinh khung nên giữ nguyên ô chờ). 24/12/2026: hàm quét chữ nội bộ có sẵn mà không
    cổng nào gọi, 28 bản nộp giả lập còn «G6», «K18»."""
    import ban_nop_g7 as BN  # noqa: PLC0415 — import lười

    khop = BN.word_khop(out_dir, study) if text.strip() else None
    if khop is None:
        return ""
    if khop:
        if hinh := BN.hinh_khong_vao_word(out_dir, study):
            return f"{len(hinh)} hình không vào được bản Word, chỗ đó còn là chữ; dòng đầu: «{hinh[0][:120]}»"
        con = BN.chu_cua_he_ban_nop(out_dir, study)
        if con is None:
            return "chưa soát được chữ nội bộ của hệ trong bản nộp (dựng bản sạch lỗi)"
        if con:
            return (f"bản nộp còn chữ nội bộ của hệ ở {len(con)} dòng (tính cả tên biến trong máy và câu cắt cụt), "
                    f"dòng đầu: «{con[0][:120]}»")
        import the_le_tap_chi as TL  # noqa: PLC0415 — import lười

        loi = TL.loi_ban_gui(out_dir, study)
        return (f"bản gửi đi chưa đúng yêu cầu của tạp chí đích ở {len(loi)} chỗ: "
                f"{'; '.join(x[:140] for x in loi[:4])} (xem đủ: python3 tools/the_le_tap_chi.py --study {study})"
                if loi else "")
    w = BN.tep_word(out_dir, study)
    if BN.da_sua_tay(w):
        return f"tệp Word {w.name} có chỗ sửa thẳng trong Word, chưa đưa vào bản thảo .md (`ban_nop_g7.py --so-word`)"
    return f"tệp Word {w.name} dựng từ bản thảo cũ, chưa mang nội dung hiện tại"


def _quet_dien_sai_kieu(text: str) -> List[str]:
    """Lỗi điền sai kiểu của bản thảo (G7-AUTO-09); bản thảo vắng ⇒ rỗng (G7-AUTO-04 đã chặn việc thiếu bản thảo)."""
    import quet_dien_sai_kieu as QDSK  # noqa: PLC0415 — import lười (mô-đun dùng chung, không phụ thuộc vòng)

    return QDSK.quet(text) if text.strip() else []


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Chấm lại cổng G7 từ bản thảo + checkpoint đã có (không sinh lại bản thảo)."
    )
    parser.add_argument("--study", required=True, help="Mã đề tài")
    parser.add_argument("--exports-dir", default=None,
                        help="Thư mục gốc exports (mặc định: <repo>/exports)")
    parser.add_argument("--no-write", action="store_true", help="Chỉ in, không ghi báo cáo")
    args = parser.parse_args()
    GC.ensure_utf8_stdout()

    base = Path(args.exports_dir) if args.exports_dir else (
        Path(__file__).resolve().parent.parent / "exports")
    out_dir = base / args.study
    if not out_dir.exists():
        print(f"🚧 Không thấy thư mục đề tài: {out_dir}")
        return GC.EXIT_BLOCKED

    report = evaluate_study(args.study, out_dir, write=not args.no_write)

    print(f"\n{'='*68}")
    print(f"  CHẤT LƯỢNG G7 (BẢN THẢO) — {args.study}")
    print(f"{'='*68}")
    for row in report["automatic_criteria"] + report["human_criteria"]:
        icon = {"PASS": "✅", "REVIEW": "🟡", "BLOCK": "🔴"}.get(row["status"], "•")
        print(f"  {icon} {row['id']}  {row['label']}")
        print(f"       {row['evidence']}")
    ph = report["placeholder_counts"]
    print(f"\n  📝 Ô còn trống: {ph['total']} tổng · {ph['results']} [CẦN KẾT QUẢ THẬT]")
    if report["unsupported_claims"]:
        print("\n  ⚠️  KHẲNG ĐỊNH CHƯA CÓ BẰNG CHỨNG:")
        for c in report["unsupported_claims"]:
            print(f"     • {c}")
    print(f"\n  → Trạng thái: {report['status']}")
    if report["pending_actions"]:
        print("\n  VIỆC CÒN LẠI TRƯỚC KHI ĐƯỢC GHI PASS_G7_CONFIRMED:")
        for i, action in enumerate(report["pending_actions"], 1):
            print(f"  {i}. {action}")
    print("\n  Cần bác sĩ kiểm chứng.")
    print(f"{'='*68}\n")

    if report["status"] == STATUS_BLOCKED:
        return GC.EXIT_GUARDRAIL_FAIL
    if report["status"] == STATUS_DRAFT_READY:
        return GC.EXIT_BLOCKED
    return GC.EXIT_OK


if __name__ == "__main__":
    import moi_truong_venv as _MV  # bảo đảm Python đủ thư viện: thiếu ⇒ chạy lại bằng ~/.ebm-venv (18/11/2026)
    _MV.dam_bao_moi_truong(__file__)
    raise SystemExit(main())
