#!/usr/bin/env python3
"""Hợp đồng chất lượng cho cổng G0: CÂU HỎI NGHIÊN CỨU.

LÝ DO MODULE NÀY TỒN TẠI
------------------------
Trước 2026-07-28, G0 là cổng DUY NHẤT trong chuỗi G0–G10 không có hợp đồng chất
lượng riêng (G1 có ``g1_quality_gate.py``, G2 có ``g2_quality_gate.py``). Hệ quả
đo được, không phải suy đoán: chạy ``run_g0_auto.py`` trên một đề tài bất kỳ,
màn hình in **"✅ G0 HOÀN THÀNH"** và tiến trình thoát mã 0 — trong khi mọi ô
P/I/C/O của artifact A1 vẫn nguyên placeholder ``[CẦN BÁC SĨ XÁC NHẬN]``, chưa
có kết cục chính, chưa có giả thuyết, chưa ai đánh giá FINER. Nói cách khác: cổng
KHỞI ĐẦU của một nghiên cứu tuyên bố hoàn thành khi **câu hỏi nghiên cứu chưa
tồn tại**. Đây đúng là kiểu "thành công giả" mà chính docstring của run_g0_auto.py
đã cảnh báo ở một chỗ khác.

Hằng số ``GC.REASON_MISSING_PICO`` ("G0: PICO chưa được xác nhận") đã nằm sẵn
trong ``gate_contract.py`` từ đầu nhưng chưa từng có dòng code nào dùng — bằng
chứng cho thấy tình huống này đã được dự trù mà chưa bao giờ được thực thi.

BA TRẠNG THÁI (cùng ngữ nghĩa với G1/G2 để cả chuỗi đọc nhất quán)
-----------------------------------------------------------------
- ``BLOCKED``: lỗi kỹ thuật/liêm chính — không có bằng chứng thật, guardrail bẩn,
  artifact khuyết, hoặc checkpoint thiếu trường mà cổng sau phụ thuộc.
- ``DRAFT_READY_NEEDS_HUMAN_REVIEW``: phần máy làm được đã đạt; còn chờ bác sĩ
  chốt PICO, kết cục chính, giả thuyết, FINER. **Đây là trạng thái ĐÚNG của một
  lần chạy G0 tự động bình thường** — không phải lỗi.
- ``PASS_G0_CONFIRMED``: bác sĩ đã pin đủ quyết định vào
  ``study_meta.json → gate_params.G0``. Chỉ khi đó mới được nói G0 đã qua.

Nền doctrine: ``.claude/agents/cau-hoi-nghien-cuu.md`` — "Đạt G0 khi: 6 thành
phần hoàn chỉnh · kết cục chính DUY NHẤT đã định nghĩa đo được · FINER đánh giá
từng tiêu chí · thiết kế gợi ý có lý do · bác sĩ xác nhận PICO + kết cục".

GIỚI HẠN PHÁN ĐỊNH: module này KHÔNG thẩm định chất lượng khoa học của câu hỏi.
Nó chỉ kiểm rằng câu hỏi ĐÃ ĐƯỢC MỘT NGƯỜI THẬT VIẾT RA VÀ CHỐT, và rằng nền
bằng chứng máy dựng là thật. Một PICO đầy đủ vẫn có thể là một PICO tồi.

Chạy lại độc lập (sau khi bác sĩ điền study_meta.json, KHÔNG cần gọi lại PubMed):
    python tools/g0_quality_gate.py --study <MÃ-ĐỀ-TÀI>
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys

# Windows: stdout mặc định cp1252 giết print() tiếng Việt — ép UTF-8 (chốt BH55/R4)
import sys as _sys_r4
import unicodedata
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

for _s_r4 in (_sys_r4.stdout, _sys_r4.stderr):
    try:
        _s_r4.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

sys.path.insert(0, str(Path(__file__).resolve().parent))

import cong_song as CS  # noqa: E402
import g0_tong_hop as GT  # noqa: E402
import gate_contract as GC  # noqa: E402
import pii_van_ban as PII  # noqa: E402
import pipeline_freshness as PF  # noqa: E402
import placeholder_contract as PC  # noqa: E402
import skill_standards as S  # noqa: E402

STATUS_BLOCKED = "BLOCKED"
STATUS_DRAFT_READY = "DRAFT_READY_NEEDS_HUMAN_REVIEW"
STATUS_CONFIRMED = "PASS_G0_CONFIRMED"

QUALITY_CONTRACT_VERSION = "G0-2026.2"

# ── Chuẩn G0 bản 2026.2 (bác sĩ duyệt 08/12/2026 phương án (b) của gói đánh giá cổng G0:
#    audit/DANH-GIA-CONG-G0-CAU-HOI-NGHIEN-CUU_20261208.md — «(b) Duyệt (i)+(ii)+(iii)») ─────────────────────────────
#   (i)  G0-AUTO-09 — T3/T4 phải có và đạt kiểm máy; khoảng trống nêu lý do theo Robinson 2011 (NTC-G0-2);
#   (ii) G0-HUMAN-01 — khung câu hỏi PHÙ HỢP LOẠI ĐỀ TÀI (PICO/PECO, PCC, SPIDER), đủ thành phần khung (NTC-G0-1);
#   (iii) G0-HUMAN-09 — kết cục chính đối chiếu bộ kết cục cốt lõi (COMET) và quan trọng với người bệnh (NTC-G0-6).
# HIỆU LỰC TIẾN CỨU (P-13 «một cổng đã khoá không bao giờ bị chỉnh sửa trực tiếp»): phiên bản G0 đã KHOÁ trước ngày hiệu
# lực, không mở bởi CAPA và nội dung còn khớp dấu khoá ⇒ hai tiêu chí MỚI (AUTO-09, HUMAN-09) không tính vào kết luận
# của phiên bản đó mà hiện ở `chuan_moi_chua_ap` kèm trạng thái thật — bác sĩ quyết mở phiên bản mới qua CAPA hay
# không. Không tính là đạt. Phiên bản đang mở, đề tài mới, giả lập ⇒ áp đầy đủ. (ii) tương thích ngược: không khai
# khung ⇒ PICO như cũ.
NGAY_HIEU_LUC_CHUAN_2026_2 = "2026-12-08"
TIEU_CHI_CHUAN_2026_2 = frozenset({"G0-AUTO-09", "G0-HUMAN-09"})

# Khung câu hỏi (ii): khoá gate_params.G0 + nhãn của từng thành phần. PECO dùng chung khoá «intervention» cho phơi
# nhiễm (A1 ghi «I/E»). PCC — JBI Manual for Evidence Synthesis 2024 §10.2.3 «population, concept and context»
# (doi:10.46658/JBIMES-24-01); SPIDER — Cooke 2012, PMID 22829486 (doi:10.1177/1049732312452938).
KHUNG_CAU_HOI: Dict[str, Tuple[Tuple[str, str], ...]] = {
    "pico": (("population", "P"), ("intervention", "I"), ("comparison", "C"), ("outcomes", "O")),
    "peco": (("population", "P"), ("intervention", "E"), ("comparison", "C"), ("outcomes", "O")),
    "pcc": (("population", "Population"), ("concept", "Concept"), ("context", "Context")),
    "spider": (("sample", "Sample"), ("phenomenon_of_interest", "Phenomenon of Interest"), ("design", "Design"),
               ("evaluation", "Evaluation"), ("research_type", "Research type")),
}
KHUNG_MAC_DINH = "pico"
# Khung KHÔNG có thành phần so sánh/kết cục — không hợp loại câu hỏi hiệu ứng (điều trị/chẩn đoán/tiên lượng/tác hại).
_KHUNG_KHONG_SO_SANH = frozenset({"pcc", "spider"})

# (iii) Kết quả tra COMET Database — COMET Handbook v1.0, Williamson 2017, PMID 28681707
# (doi:10.1186/s13063-017-1978-4).
KET_QUA_COT_LOI = {
    "co_dung": "có bộ kết cục cốt lõi phù hợp và dùng",
    "co_khong_dung": "có bộ kết cục cốt lõi nhưng không dùng (có lý do)",
    "chua_co": "chưa có bộ kết cục cốt lõi cho câu hỏi này",
    "khong_ap_dung": "không áp dụng (khung PCC/SPIDER, không có kết cục so sánh)",
}
_NGUON_COT_LOI = re.compile(r"^(?:(?:pmid:?\s*)?\d{6,9}|(?:doi:\s*)?10\.\d{4,9}/\S+|https?://\S+)$", re.IGNORECASE)

# Các mục BẮT BUỘC phải hiện diện trong artifact A1 — ánh xạ 1-1 với 6 THÀNH PHẦN
# của doctrine cau-hoi-nghien-cuu.md. Thiếu mục nào = artifact chưa đủ khung để
# bác sĩ điền, nên chặn ở tầng AUTO (lỗi của hệ, không phải của bác sĩ).
REQUIRED_A1_SECTIONS: Sequence[str] = (
    "PICO / PECO",
    "KIỂM FINER",
    "GIẢ THUYẾT",
    "BẰNG CHỨNG HIỆN CÓ",
    "PHÂN TÍCH KHOẢNG TRỐNG",
    "THIẾT KẾ GỢI Ý",
    "TIÊU CHÍ QUA CỔNG G0",
)

# Trường checkpoint mà các cổng sau ĐỌC THẬT (đã grep run_g1..g10, list_studies,
# study_readiness, g1_quality_gate.collect_evidence_identifiers). Thiếu = lệch
# hợp đồng im lặng: cổng sau lùi về mặc định mà không báo gì.
REQUIRED_CHECKPOINT_KEYS: Sequence[str] = (
    "study", "gate", "topic", "base_query",
    "evidence_level", "research_gaps", "design_suggestion",
    "pubmed_results", "guardrail", "artifacts",
)
REQUIRED_PUBMED_KEYS: Sequence[str] = (
    "total_found", "n_pmids", "all_pmids", "n_sr", "n_rct",
    "n_guideline", "n_observational", "n_recent", "counts_are_real",
)

# VÁ 04/10/2026 (soát từng cổng, G0-05): bảng loại câu hỏi RIÊNG của G0 («therapy») lệch bảng của G1 («treatment»)
# và thiếu «qualitative»/«prediction» ⇒ đề tài định tính/dự báo kẹt REVIEW mãi. Nay chuẩn hoá qua bảng DÙNG CHUNG
# skill_standards.chuan_hoa_question_type (therapy ≡ treatment…). «sr» là THIẾT KẾ, không phải loại câu hỏi.
_QUESTION_TYPES_CHAP_NHAN = frozenset({"treatment", "diagnosis", "prognosis", "harm", "descriptive", "qualitative",
                                       "prediction_model", "economic", "measurement", "screening"})
# Loại câu hỏi có so sánh/hiệu ứng: test_type «descriptive» với các loại này phải có lý do (G0-06). M3 08/12/2026:
# «screening» (sàng lọc so với không sàng lọc trên kết cục) có so sánh ⇒ thuộc nhóm này; «economic» ước lượng ICER
# (thường không kiểm định giả thuyết) và «measurement» ước lượng thuộc tính đo lường ⇒ KHÔNG đòi lý do «descriptive».
_QUESTION_TYPES_CO_GIA_THUYET = frozenset({"treatment", "diagnosis", "prognosis", "harm", "screening"})
_TEST_TYPES = {
    "superiority", "non_inferiority", "non-inferiority", "equivalence",
    "descriptive", "mô tả",
}
# Kết luận FINER PHỦ ĐỊNH (G0-03): chỉ cụm phủ định MẠNH, nói thẳng tiêu chí không đạt. KHÔNG bắt «chưa/không» đứng đầu
# câu nói chung — «Chưa có dữ liệu Việt Nam» chính là lý do tính MỚI (đã thử: bắt nhầm). Chiều mơ hồ để bác sĩ đọc.
_FINER_AM = re.compile(
    r"\bkhông\s+(?:khả\s+thi|đạt|phù\s+hợp|đảm\s+bảo\s+đạo\s+đức)\b|(?<!không )(?<!chưa )\bvi\s+phạm\s+đạo\s+đức\b"
    r"|\bnot\s+(?:feasible|ethical|novel|relevant|interesting)\b|\binfeasible\b|\bunethical\b",
    re.IGNORECASE,
)
# 30/12/2026 (bác sĩ: hoàn thiện cả hệ): «ok», «Đạt, khả thi» là kết luận trống, chưa có lý do; ô tính mới tự ghi
# «không còn khoảng trống» mà vẫn qua. Câu có vế giải thích («nhưng cần lặp lại ở Việt Nam») là quyết định của người.
_CHU_KET_LUAN = frozenset("""ok oke okay đạt có co yes y được tốt rất khá đủ điều kiện khả thi hoàn toàn đảm bảo bảo
    tính mới thiết thực thực tiễn ý nghĩa đạo đức y đức thú vị hấp dẫn quan trọng cao hợp lý phù đúng yêu cầu vấn đề rồi
    hay cần dễ làm chắc chắn đáp ứng tiêu chí giá trị rõ ràng khó khăn không gì x
    true good fine new novel feasible relevant ethical interesting pass và""".split())
_KHONG_MOI = re.compile(
    r"\b(?:không|chẳng|k|ko|hết)\s+(?:còn\s+|có\s+|thấy\s+)?(?:\S+\s+){0,2}khoảng\s+trống"
    r"|\b(?:không|chưa|chẳng|k|ko)\s+(?:có\s+|hề\s+|phải\s+|còn\s+)?(?:gì\s+|tính\s+|điểm\s+|là\s+){0,2}mới\b"
    r"(?!\s+(?:bệnh|người))"
    r"|\bđã\s+(?:được\s+)?(?:trả\s+lời|nghiên\s+cứu|làm)\s+(?:đầy\s+đủ|triệt\s+để|nhiều|rồi)|\bđề\s+tài\s+(?:này\s+)?cũ\b"
    r"|\bngười\s+làm\s+rồi\b|\bai\s+cũng\s+biết\b|\btính\s+mới\s*(?::\s*không|(?:là\s+)?không\s+(?:cao|nhiều|có))\b"
    r"|\bkhông\s+có\s+gì\s+(?:đặc\s+biệt|khác)|^\s*lặp\s+lại\s+nghiên\s+cứu\s+(?:trước|cũ)\W*$"
    r"|\bno\s+(?:\S+\s+)?(?:gap|novelty)\b(?!\s+has)|\blacks?\s+(?:of\s+)?novelty\b|\bnot\s+(?:new|novel)\b",
    re.IGNORECASE)
#: Vế nói vì sao vẫn làm: phần còn chưa ai làm, hoặc sau chữ nối có ít nhất hai chữ ngoài lời đưa đẩy.
_CON_CHUA = re.compile(
    r"\bchưa\s+(?:ai|ở|từng|đủ|rõ|thống|có(?!\s+(?:gì|điểm|tính)\b))"
    r"|\bcòn\s+(?:ít|hiếm|thiếu|mâu|tranh|hạn|trống)"
    r"|\b(?:đang|rất|lại)\s+thiếu\b|\bđầu\s+tiên\b|\b(?:điểm|cái)\s+mới\s+(?:là|ở|nằm)|\bkhoảng\s+trống\s+(?:là|ở|nằm)"
    r"|\b(?:chỉ|mới)\s+có\s+(?:\d|một|vài|ít)|\bhầu\s+như\s+không\b|\bthì\s+mới\b|\blặp\s+lại\s.*chủ\s+(?:đích|định)"
    r"|[,;.]\s*(?:\S+\s+){0,6}chưa\s+được|\b(?:phải|hẳn)\s+(?:là\s+)?không\s+mới"
    r"|\bnot\s+(?:yet|been)\b", re.IGNORECASE)
_NOI_VI_SAO = re.compile(
    r"\b(?:nhưng|tuy\s+nhiên|song|riêng|ngoại\s+trừ|chỉ\s+ở|but|however|except)\b(.*)", re.IGNORECASE | re.DOTALL)
_LOI_DUA_DAY = frozenset(
    "vẫn cứ thôi làm được thì phải cho đủ xong đề tài là mà nên cũng will do it anyway still".split())
#: G0 đã KHOÁ trước mốc này thì không bị hạ cấp, điều lệch vẫn được nêu ra.
MOC_LY_DO_FINER = "2026-12-31"


def _bo_dau(t: str) -> str:
    t = "".join(c for c in unicodedata.normalize("NFD", t) if not unicodedata.combining(c))
    return t.replace("đ", "d").replace("Đ", "D")


def _nhu_nguoi_go(chu: str, *mau: Any) -> List[Any]:
    """Mẫu dùng cho câu này: câu gõ không dấu thì so bằng mẫu bỏ dấu, câu có dấu thì không («mọi» khác «mới»)."""
    if chu != _bo_dau(chu):
        return list(mau)
    return [frozenset(map(_bo_dau, m)) if isinstance(m, frozenset) else re.compile(_bo_dau(m.pattern), m.flags)
            for m in mau]
# Khoá của gate_params.G0 KHÔNG đưa vào dấu vân tay chốt (là chính phần xác nhận, không phải nội dung được xác nhận).
_KHOA_XAC_NHAN_G0 = frozenset({"pico_confirmed", "evidence_reviewed_confirmed", "reviewed_by_role", "reviewed_at",
                               "dau_van_tay_chot"})
# Vai trò được phép chốt câu hỏi nghiên cứu ở G0. Cố ý KHÁC danh sách của G2
# (IRB) — G0 là quyết định khoa học của chủ nhiệm/nhà phương pháp, không phải
# quyết định đạo đức.
_REVIEW_ROLES = {
    "pi", "principal investigator", "research lead", "methodologist",
    "nhà phương pháp", "chủ nhiệm", "chủ nhiệm đề tài",
}

# Dấu hiệu «chưa điền» RIÊNG của G0 (có từ 2026-07-28) — so CHUỖI CON trên value.upper(), không phân biệt
# hoa/thường. GIỮ NGUYÊN ngữ nghĩa này (03/10/2026): hợp đồng chung `placeholder_contract` hẹp hơn ở vài chỗ
# («CHƯA XÁC NHẬN» chỉ khớp CHỮ HOA; không có «SUY RA TỪ TOPIC» — ô P/I/E của khuôn A1 — hay «XXX»), nên
# vị từ trường của G0 = marker cũ HOẶC hợp đồng chung, không bao giờ thay marker cũ bằng hợp đồng.
# Biết trước (kiểm toán 03/10, mức thấp): «CHƯA XÁC NHẬN»/«XXX» không neo ngoặc nên văn xuôi hợp lệ
# («… chưa xác nhận ở người Việt», «karyotype 47,XXX») bị REVIEW oan — chiều an toàn, chưa nới (cần bác sĩ quyết).
_PLACEHOLDER_MARKERS = (
    "[CẦN", "[REQUIRE_HUMAN", "CHƯA XÁC NHẬN", "[TODO", "___",
    "SUY RA TỪ TOPIC", "XXX",
)

_STANDARDS_BASIS = (
    {
        "standard": "PICO framework",
        "scope": "Khung câu hỏi lâm sàng/nghiên cứu 4 thành phần",
        "pmid": "7582737",
    },
    {
        "standard": "FINER criteria (Hulley, Designing Clinical Research)",
        "scope": "Sàng lọc câu hỏi nghiên cứu: Feasible/Interesting/Novel/Ethical/Relevant",
        "pmid": "31462805",
        "doi": "10.4103/ija.IJA_198_19",
    },
    {
        "standard": "EQUATOR Network",
        "scope": "Bản đồ chuẩn báo cáo theo loại thiết kế (dùng cho chuẩn dự kiến ở G0)",
        "url": "https://www.equator-network.org/library/",
    },
    {
        "standard": "ICMJE Recommendations",
        "scope": "Đăng ký nghiên cứu trước khi tuyển người tham gia đầu tiên",
        "url": "https://www.icmje.org/recommendations/",
    },
    {
        "standard": "SPIRIT 2025",
        "scope": "NTC-G0-1: mục tiêu và kết cục chính đo được, có thời điểm",
        "pmid": "40294953",
        "doi": "10.1136/bmj-2024-081477",
    },
    {
        "standard": "ICH E9(R1) — Addendum on Estimands and Sensitivity Analysis",
        "scope": "NTC-G0-1: câu hỏi khoa học định trước, giả thuyết và loại kiểm định",
        "url": "https://database.ich.org/sites/default/files/E9-R1_Step4_Guideline_2019_1203.pdf",
    },
    {
        "standard": "Lancet REWARD 2014 — Increasing value, reducing waste (Macleod và cs.)",
        "scope": "NTC-G0-2: chống lãng phí nghiên cứu — tính mới chứng minh bằng y văn thật",
        "pmid": "24411643",
        "doi": "10.1016/S0140-6736(13)62329-6",
    },
    {
        "standard": "TOP Guidelines 2025 (Transparency and Openness Promotion)",
        "scope": "NTC-G0-2: truy vấn tìm y văn tái lập được",
        "url": "https://www.cos.io/initiatives/top-guidelines",
    },
    {
        "standard": "WMA Declaration of Helsinki 2024",
        "scope": "NTC-G0-3: tránh nghiên cứu không cần thiết; đăng ký trước",
        "url": "https://www.wma.net/policies-post/wma-declaration-of-helsinki/",
    },
    {
        "standard": "WHO ICTRP — International Clinical Trials Registry Platform",
        "scope": "NTC-G0-3: tra nghiên cứu đang/đã đăng ký để tránh lặp lại",
        "url": "https://www.who.int/tools/clinical-trials-registry-platform",
    },
    {
        "standard": "Luật 91/2025/QH15 — Luật Bảo vệ dữ liệu cá nhân",
        "scope": "NTC-G0-5: bảo vệ dữ liệu cá nhân ngay từ câu hỏi nghiên cứu",
        "url": "https://vanban.chinhphu.vn/?classid=1&docid=214590&pageid=27160&typegroup=",
    },
    {
        "standard": "Singapore Statement on Research Integrity (2010)",
        "scope": "NTC-G0-5: trung thực và trách nhiệm trong nghiên cứu",
        "pmid": "21390871",
        "doi": "10.1080/08989621.2011.557296",
    },
    # 08/12/2026 — chuẩn G0 2026.2 (bác sĩ duyệt phương án (b)).
    {
        "standard": "Robinson KA và cs. 2011 — khung xác định và đặc trưng khoảng trống nghiên cứu",
        "scope": "NTC-G0-2 / G0-AUTO-09: khoảng trống đặc trưng theo PICOS + bối cảnh, lý do theo bốn nhóm",
        "pmid": "21937195",
        "doi": "10.1016/j.jclinepi.2011.06.009",
    },
    {
        "standard": "Lund H và cs. 2016 — Towards evidence based research",
        "scope": "NTC-G0-2 / G0-AUTO-09: câu hỏi mới dựa trên tổng quan hệ thống hiện có",
        "pmid": "27797786",
        "doi": "10.1136/bmj.i5440",
    },
    {
        "standard": "JBI Manual for Evidence Synthesis 2024 — §10.2.3 (PCC: population, concept, context)",
        "scope": "NTC-G0-1 / G0-HUMAN-01: khung câu hỏi của tổng quan phạm vi",
        "doi": "10.46658/JBIMES-24-01",
    },
    {
        "standard": "SPIDER (Cooke và cs. 2012)",
        "scope": "NTC-G0-1 / G0-HUMAN-01: khung câu hỏi nghiên cứu định tính/hỗn hợp",
        "pmid": "22829486",
        "doi": "10.1177/1049732312452938",
    },
    {
        "standard": "COMET Handbook v1.0 (Williamson và cs. 2017)",
        "scope": "NTC-G0-6 / G0-HUMAN-09: đối chiếu bộ kết cục cốt lõi; kết cục quan trọng với người bệnh",
        "pmid": "28681707",
        "doi": "10.1186/s13063-017-1978-4",
    },
)


# ════════════════════════════════════════════════════════════════════════════
# Tiện ích
# ════════════════════════════════════════════════════════════════════════════

def _chuoi_that(value: str) -> bool:
    """Một CHUỖI có nội dung thật không: marker cũ của G0 (nguyên văn) VÀ hợp đồng chung (mọi họ).

    Hợp đồng chung (`PC.co_noi_dung_that`, mặc định MỌI họ vì đây là GIÁ TRỊ TRƯỜNG) bắt thêm những gì đo được
    là lọt G0 tới PASS_G0_CONFIRMED (kiểm toán 03/10/2026, đã chạy): nhãn nháp «[DỰ THẢO — CHỜ BÁC SĨ …]» (có
    thật ở novelty_justification của C1a), ô khung của CHÍNH khuôn A1 «[P — điền]»/«[xem §3 bên dưới]», ô mẫu
    chung «[nơi thực hiện]», «[TO BE COMPLETED]»/«[TBD]»/«[PENDING]»/«<CẦN …>», «[XÁC NHẬN THỦ CÔNG…]»,
    «……», ký hiệu đứng một mình («?», «…», «-») và chuỗi chỉ toàn ô tick «☐ tăng ☐ giảm». Ba chấm ASCII «...»
    trong văn xuôi vẫn hợp lệ (C1a primary_outcome_measure).
    """
    text = PC.chu_sach(value).strip()
    if not text:
        return False
    upper = text.upper()
    if any(marker in upper for marker in _PLACEHOLDER_MARKERS):
        return False
    return PC.co_noi_dung_that(text)


def _present(value: Any) -> bool:
    """Giá trị có NỘI DUNG THẬT không (placeholder không tính là có).

    Danh sách: phải KHÔNG rỗng và MỌI phần tử thật (vá 03/10/2026 — trước đó any(): outcomes
    ["Tử vong tim mạch", "[CẦN BÁC SĨ ẤN ĐỊNH]"] tính là ĐÃ ĐIỀN, G1 thì vốn dùng all()).
    Dict: có ít nhất một giá trị thật VÀ không giá trị nào còn ô trống (khoá để None vẫn được chấp nhận,
    chỉ siết đúng phần dư của khuôn).
    """
    if value is None:
        return False
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return True
    if isinstance(value, str):
        return _chuoi_that(value)
    if isinstance(value, Mapping):
        return any(_present(v) for v in value.values()) and not _con_o_trong(value)
    if isinstance(value, (list, tuple, set)):
        return bool(value) and all(_present(v) for v in value)
    return True


def _con_o_trong(value: Any) -> bool:
    """True khi giá trị (hoặc một phần tử con) là chuỗi CÓ CHỮ nhưng còn dấu hiệu chưa điền.

    Phân biệt «còn ô trống/nhãn nháp» với «thiếu» (rỗng/None) để bằng chứng báo cáo nói đúng việc bác sĩ phải
    làm: gỡ nhãn/ô mẫu chứ không phải viết từ đầu.
    """
    if isinstance(value, str):
        return bool(value.strip()) and not _chuoi_that(value)
    if isinstance(value, Mapping):
        return any(_con_o_trong(v) for v in value.values())
    if isinstance(value, (list, tuple, set)):
        return any(_con_o_trong(v) for v in value)
    return False


def _mo_ta(value: Any) -> str:
    """Nhãn bằng chứng cho một trường: 'có' / 'còn ô trống/nhãn nháp' / 'thiếu'."""
    if _present(value):
        return "có"
    return "còn ô trống/nhãn nháp" if _con_o_trong(value) else "thiếu"


_HANH_DONG_GO_O_TRONG = (
    " Gỡ hết nhãn nháp/ô mẫu còn sót trong trường (vd «[DỰ THẢO…]», «[… — điền]», «___», «☐ … ☐ …») — "
    "hệ KHÔNG tự viết thay."
)


def _g0_meta(meta: Mapping[str, Any]) -> Mapping[str, Any]:
    gp = meta.get("gate_params")
    if not isinstance(gp, Mapping):
        return {}
    g0 = gp.get("G0")
    return g0 if isinstance(g0, Mapping) else {}


def _valid_iso_time(value: Any) -> bool:
    """ISO-8601 thật và KHÔNG ở tương lai (VÁ 04/10/2026, G0-07 + bỏ sót: bản cũ nhận cả «2099-12-31»)."""
    if not _present(value):
        return False
    return CS.iso_khong_tuong_lai(value)


def khong_moi(value: Any) -> bool:
    """Ô tính mới tự nói là không mới mà không nêu vì sao vẫn làm."""
    chu = unicodedata.normalize("NFC", str(value or ""))
    khong, con, noi, dua = _nhu_nguoi_go(chu, _KHONG_MOI, _CON_CHUA, _NOI_VI_SAO, _LOI_DUA_DAY)
    if not khong.search(chu) or con.search(chu):
        return False
    ve = noi.search(chu)
    return not ve or sum(c not in dua for c in re.findall(r"\w+", ve[1].casefold())) < 2


def _finer_ket_luan(value: Any, khoa: str = "") -> str:
    """Kết luận của MỘT tiêu chí FINER: «dat» · «khong_dat» · «can_ly_do» · «thieu» (VÁ 04/10/2026, G0-03).

    Bản cũ chỉ hỏi «có chữ không»: «KHÔNG KHẢ THI», số 0 hay False đều được tính là «có kết luận» ⇒ PASS. Bool True
    / số trơn không kèm lý do cũng PASS — trong khi F và E là hai tiêu chí máy KHÔNG thể tự đánh giá."""
    if isinstance(value, bool):
        return "can_ly_do" if value else "khong_dat"
    if isinstance(value, (int, float)):
        return "khong_dat" if value == 0 else "can_ly_do"
    if not _present(value):
        return "thieu"
    chu = unicodedata.normalize("NFC", str(value))
    if _FINER_AM.search(chu):
        return "khong_dat"
    if khoa == "finer_novel" and khong_moi(chu):
        return "can_ly_do"  # người đọc quyết: câu này có thể đã nêu lý do bằng lối máy không nhận ra
    # còn dưới hai chữ ngoài lời kết luận thì chưa phải là lý do
    trong = _nhu_nguoi_go(chu, _CHU_KET_LUAN)[0]
    return "dat" if sum(c not in trong for c in re.findall(r"\w+", chu.casefold())) >= 2 else "can_ly_do"


def dau_van_tay_g0(checkpoint: Mapping[str, Any], meta: Mapping[str, Any]) -> str:
    """Dấu vân tay của NỘI DUNG mà bác sĩ chốt ở G0: chủ đề + tập PMID đã đọc + mọi quyết định trong gate_params.G0
    (trừ chính các khoá xác nhận). Đổi chủ đề, chạy lại PubMed ra PMID khác, hay sửa PICO sau khi chốt ⇒ dấu đổi ⇒
    xác nhận cũ hết hiệu lực (VÁ 04/10/2026, G0-07)."""
    pubmed = checkpoint.get("pubmed_results") if isinstance(checkpoint.get("pubmed_results"), Mapping) else {}
    pmids = sorted(str(x) for x in (pubmed.get("all_pmids") or []))
    g0 = {k: v for k, v in _g0_meta(meta).items() if k not in _KHOA_XAC_NHAN_G0}
    # 11/10/2026: danh mục đọc BỔ SUNG (ngoài PubMed) mà A1 trình bày — run_g0_auto ghi vào checkpoint lúc dựng A1.
    # Danh mục đổi ⇒ dấu đổi ⇒ PI chốt lại (C1a: lần chốt 11/10 thiếu 5 DOI trong nước mà hội đồng đã giao). Danh mục
    # rỗng/vắng ⇒ băm Y NHƯ CŨ, xác nhận của đề tài chưa có danh mục bổ sung không bị vô hiệu oan.
    bo_sung = sorted(str(x) for x in (checkpoint.get("danh_muc_doc_bo_sung") or []))
    if bo_sung:
        return CS.dau_van_tay(str(checkpoint.get("topic") or ""), pmids, g0, bo_sung)
    return CS.dau_van_tay(str(checkpoint.get("topic") or ""), pmids, g0)


def _thiet_ke_ghim(meta: Mapping[str, Any]) -> Optional[str]:
    """Mã thiết kế chuỗi bác sĩ ghim (study_meta.design_code hoặc gate_params.G1.design).

    None nếu chưa ghim hoặc ngoài 8 mã chuỗi hỗ trợ."""
    gp = meta.get("gate_params") if isinstance(meta.get("gate_params"), Mapping) else {}
    g1 = gp.get("G1") if isinstance(gp.get("G1"), Mapping) else {}
    raw = meta.get("design_code") or g1.get("design")
    return S.ma_thiet_ke_chuoi(raw) if isinstance(raw, str) else None


# Bốn tiêu chí NGƯỜI định nghĩa CÂU HỎI (PICO · kết cục chính · giả thuyết · loại câu hỏi); 05..08 là xác nhận của PI.
_G0_HUMAN_CAU_HOI = ("G0-HUMAN-01", "G0-HUMAN-02", "G0-HUMAN-03", "G0-HUMAN-04")


def _da_go(thong_diep, luc) -> str:
    """Đánh dấu một thông điệp needs_input là ĐÃ GỠ (giữ nguyên văn cũ phía sau để truy vết)."""
    goc = str(thong_diep or "").strip()
    return goc if goc.startswith("ĐÃ GỠ") else f"ĐÃ GỠ ({luc}) — cổng đã PASS_G0_CONFIRMED; nội dung cũ: {goc}"


def dong_bo_trang_thai_checkpoint(checkpoint: Dict[str, Any], report: Mapping[str, Any], study: str) -> None:
    """Ghi `gate_status` + `pending_doctor_actions` của checkpoint G0 TỪ KẾT QUẢ CHẤM (09/10/2026, hội đồng BD-G0-T1).

    Trước đây hai khoá này do `run_g0_auto.write_checkpoint` IN CỨNG («DRAFT — CHỜ BÁC SĨ CHỐT PICO…» + 6 việc cố định)
    và `refresh_checkpoint` không bao giờ đụng tới ⇒ PI chốt xong PICO, chấm lại PASS_G0_CONFIRMED, checkpoint vẫn kể
    «điền PICO 4 thành phần…»; run_g8_auto in nguyên văn danh sách đó vào bảng tồn đọng. Cùng mẫu G1 (run_g1_auto) và G2
    (g2_quality_gate). Lý do dừng NẶNG HƠN (0 PMID, guardrail bẩn) giữ ưu tiên."""
    ni = checkpoint.get("needs_input") if isinstance(checkpoint.get("needs_input"), dict) else {}
    gr = checkpoint.get("guardrail") if isinstance(checkpoint.get("guardrail"), dict) else {}
    st = report.get("status")
    con_cho = [row["id"] for row in report.get("human_criteria") or [] if row.get("status") != "PASS"]
    if ni.get("blocked") and ni.get("reason_code") == GC.REASON_MISSING_PUBMED:
        checkpoint["gate_status"] = "BLOCKED — thiếu bằng chứng thật (xem needs_input)"
    elif gr.get("passed") is False:
        checkpoint["gate_status"] = "BLOCKED — guardrail liêm chính chưa sạch"
    elif st == STATUS_BLOCKED:
        checkpoint["gate_status"] = "BLOCKED — kiểm tự động G0 chưa sạch (xem G0_QUALITY_REPORT)"
    elif st == STATUS_CONFIRMED:
        checkpoint["gate_status"] = f"{STATUS_CONFIRMED} — câu hỏi nghiên cứu đã được bác sĩ chốt"
    else:
        checkpoint["gate_status"] = (f"DRAFT — CHỜ BÁC SĨ: {', '.join(con_cho)}" if con_cho
                                     else "DRAFT — còn mục kiểm tự động cần bác sĩ xem (xem G0_QUALITY_REPORT)")
    viec = list(report.get("pending_actions") or [])
    if viec:
        viec.append(f"Chạy: python tools/g0_quality_gate.py --study {study}")
    checkpoint["pending_doctor_actions"] = viec


def _criterion(criterion_id: str, label: str, status: str,
               evidence: str, action: str = "") -> Dict[str, str]:
    return {
        "id": criterion_id, "label": label, "status": status,
        "evidence": evidence, "action": action,
    }


def _read_json(path: Path) -> Dict[str, Any]:
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return data if isinstance(data, dict) else {}


def _count_unique_primary_outcomes(value: Any) -> int:
    """Đếm số kết cục CHÍNH được khai — doctrine bắt buộc DUY NHẤT 1.

    Chấp nhận chuỗi (1 kết cục) hoặc list. Chuỗi có dấu phân tách kiểu liệt kê
    (";" hoặc " và " hoặc ",") KHÔNG bị coi là nhiều kết cục: nhiều kết cục hợp
    lệ được viết dưới dạng "tỷ lệ tử vong do mọi nguyên nhân, đo tại 30 ngày".
    Chỉ list mới coi là nhiều — nếu bác sĩ thật sự muốn khai 2 kết cục chính thì
    họ sẽ viết list, và đó chính là điều cần chặn.
    """
    if isinstance(value, (list, tuple, set)):
        return len([v for v in value if _present(v)])
    return 1 if _present(value) else 0


# ════════════════════════════════════════════════════════════════════════════
# Chuẩn báo cáo dự kiến từ gợi ý thiết kế của G0
# ════════════════════════════════════════════════════════════════════════════

# G0 chỉ GỢI Ý thiết kế (G1 mới quyết định). Bản đồ này chuyển gợi ý văn xuôi
# tiếng Việt của analyze_evidence_gaps() thành mã canonical để tra chuẩn báo cáo
# dự kiến — doctrine THÀNH PHẦN 5 yêu cầu nêu "Chuẩn báo cáo dự kiến", mà artifact
# A1 trước đây không có dòng nào.
_DESIGN_HINT_PATTERNS: Sequence[tuple[str, str]] = (
    (r"sr\s*/\s*meta|meta-?analysis|tổng quan hệ thống", "sr_ma"),
    (r"\brct\b|ngẫu nhiên có đối chứng|pragmatic trial", "rct"),
    (r"cohort|thuần tập", "cohort"),
    (r"bệnh[- ]chứng|case[- ]control", "case_control"),
    (r"cắt ngang|cross[- ]sectional", "cross_sectional"),
    (r"chẩn đoán|diagnostic|độ chính xác", "diagnostic"),
    (r"tiên lượng|prediction|mô hình dự báo", "prediction"),
    (r"định tính|qualitative", "qualitative"),
)


def infer_design_code_from_hint(design_hint: Optional[str]) -> Optional[str]:
    """Suy mã thiết kế canonical từ câu gợi ý của G0 (None nếu không chắc).

    Cố ý trả None thay vì đoán bừa: chọn sai mã thiết kế kéo theo chọn sai chuẩn
    báo cáo — đúng lỗi đã xảy ra thật ở G2→G3/G4/G6 (xem resolve_design_code).
    """
    text = str(design_hint or "").strip().lower()
    if not text:
        return None
    # RCT xuất hiện cùng "SR/Meta-analysis (tổng hợp RCT hiện có)" → SR thắng vì
    # mẫu SR được duyệt trước; thứ tự trong _DESIGN_HINT_PATTERNS là có chủ ý.
    for pattern, code in _DESIGN_HINT_PATTERNS:
        if re.search(pattern, text):
            return code
    return None


# Tên đề tài ghi RÕ thiết kế thì tên thắng câu gợi ý sinh từ số đếm PubMed. Chỉ cụm tên thiết kế; «chẩn đoán», «tiên
# lượng» trong tên thường là nội dung chứ không phải thiết kế nên không suy.
_THIET_KE_TRONG_TEN: Sequence[tuple[str, str]] = (
    (r"tổng quan hệ thống|phân tích gộp|systematic review|meta-?analysis", "sr_ma"),
    (r"ngẫu nhiên (?:có|đối) (?:đối )?chứng|randomi[sz]ed", "rct"), (r"thuần tập|cohort", "cohort"),
    (r"bệnh[- –]+chứng|case[- –]control", "case_control"), (r"cắt ngang|cross[- –]sectional", "cross_sectional"),
    (r"nghiên cứu định tính|qualitative study", "qualitative"),
)


def thiet_ke_trong_ten(ten: Any) -> Optional[str]:
    """Mã thiết kế khi tên đề tài nêu ĐÚNG MỘT thiết kế; không nêu hoặc nêu nhiều ⇒ None."""
    ma = {c for p, c in _THIET_KE_TRONG_TEN if re.search(p, str(ten or "").lower())}
    return ma.pop() if len(ma) == 1 else None


# Loại câu hỏi ⇒ thiết kế CHẮC CHẮN (chỉ những cặp không mơ hồ; «treatment» có thể là RCT hoặc thuần tập ⇒ không suy).
_THIET_KE_THEO_LOAI_CAU_HOI = {
    "descriptive": "cross_sectional", "diagnosis": "diagnostic", "qualitative": "qualitative",
    "prediction_model": "prediction",
}


def expected_reporting_standard(design_hint: Optional[str], meta: Optional[Mapping[str, Any]] = None) -> Dict[str, str]:
    """Gói chuẩn báo cáo DỰ KIẾN cho G0.

    VÁ 04/10/2026 (soát từng cổng, G0-08): bản cũ chỉ suy từ CÂU GỢI Ý của G0 — câu đó gần như luôn là «RCT … HOẶC
    Cohort …», nên đề tài cắt ngang C1a bị ghi chuẩn dự kiến CONSORT 2025/SPIRIT 2025. Thứ tự ưu tiên nay: thiết kế
    bác sĩ ĐÃ GHIM → loại câu hỏi bác sĩ đã khai (chỉ cặp chắc chắn) → tên đề tài nêu rõ
    thiết kế → câu gợi ý; gợi ý mơ hồ («HOẶC», khớp nhiều
    mã) ⇒ «[CẦN XÁC ĐỊNH Ở G1]», không đoán."""
    meta = meta if isinstance(meta, Mapping) else {}
    code = _thiet_ke_ghim(meta)
    if not code:
        qt = S.chuan_hoa_question_type(_g0_meta(meta).get("question_type"))
        code = _THIET_KE_THEO_LOAI_CAU_HOI.get(qt or "") or thiet_ke_trong_ten(meta.get("title"))
    if not code:
        hint = str(design_hint or "")
        so_ma = {c for pattern, c in _DESIGN_HINT_PATTERNS if re.search(pattern, hint.lower())}
        mo_ho = bool(re.search(r"\bHOẶC\b|\bhoặc\b|\bOR\b", hint)) and len(so_ma) > 1
        code = None if mo_ho else infer_design_code_from_hint(design_hint)
    if not code:
        return {
            "design_code": "",
            "primary": "[CẦN XÁC ĐỊNH Ở G1] — tra EQUATOR Network theo thiết kế thật",
            "protocol": "[CẦN XÁC ĐỊNH Ở G1]",
        }
    pack = S.reporting_standards_for(code)
    return {
        "design_code": code,
        "primary": pack.get("primary", ""),
        "protocol": pack.get("protocol", ""),
    }


# ════════════════════════════════════════════════════════════════════════════
# Đánh giá
# ════════════════════════════════════════════════════════════════════════════

#: «đái tháo đường típ 2 KHÔNG CÓ suy tim»: suy tim là điều loại trừ, không phải khái niệm của quần thể.
_PHU_DINH_BENH = re.compile(r"\b(?:không|chưa)\s+(?:có|mắc|bị|kèm)\s[^,;.()]*", re.I)
_KHONG_CAN_THIEP = re.compile(r"không (?:có )?can thiệp|không áp dụng|^\s*n/?a\b|không có nhóm so sánh|mô tả", re.I)


#: Thuật ngữ CHUNG không đặc trưng khái niệm («điều trị» → treatment): không bắt truy vấn phải chứa (báo nhầm C1a).
_THUAT_NGU_CHUNG = frozenset({"treatment", "therapy", "management", "patients"})


def _thuat_ngu_phu(van: str, tu_dien: Mapping[str, str]) -> List[str]:
    """Thuật ngữ tiếng Anh đặc trưng mà khái niệm PICO (tiếng Việt) ánh xạ được qua từ điển VI→EN của G0."""
    t = str(van or "").lower()
    ra: List[str] = []
    for vi, en in tu_dien.items():
        if vi and en and vi in t and en not in ra and en.lower() not in _THUAT_NGU_CHUNG:
            ra.append(en)
    # Chữ viết tắt Latinh có sẵn trong mô tả tiếng Việt (SMS, HbA1c, BMI, COPD…) cũng là thuật ngữ tìm kiếm hợp lệ —
    # giả lập canary 15/11/2026: can thiệp «Tin nhắn SMS nhắc uống thuốc hạ áp» chỉ rút được từ PHỤ «thuốc hạ áp»
    # (khái niệm chính ngoài từ điển) ⇒ báo thiếu oan dù truy vấn PI có SMS[tiab].
    for w in re.findall(r"\b[A-Za-z0-9]{2,}\b", str(van or "")):
        if sum(1 for ch in w if ch.isupper()) >= 2 and w not in ra:
            ra.append(w)
    return ra


# Thuật ngữ Latin PI viết SẴN trong PICO tiếng Việt (SMS, FIB-4, PPI, NSAID, SGLT2, HbA1c, NT-proBNP…): là khái niệm
# PI chọn, không cần từ điển dịch. Chỉ nhận token có ≥2 chữ hoa hoặc có chữ số, dài ≥3, trừ nhãn chuẩn/khung.
_LATIN_PICO_RE = re.compile(r"(?<![A-Za-z0-9])([A-Za-z][A-Za-z0-9]*(?:-[A-Za-z0-9]+)*)(?![A-Za-z0-9])")
_LATIN_KHONG_PHAI_KHAI_NIEM = frozenset({"pico", "peco", "finer", "icd", "icd-10", "rct", "strobe", "consort", "prisma",
                                         "stard", "tripod", "coreq", "who", "bmi", "ci", "or", "rr", "hr"})


def _thuat_ngu_latin(van: str) -> List[str]:
    """Token Latin đặc trưng trong khái niệm PICO (15/11/2026 — giả lập 8 thiết kế, đề tài RCT «Tin nhắn SMS…»)."""
    ra: List[str] = []
    for tok in _LATIN_PICO_RE.findall(str(van or "")):
        if len(tok) < 3 or tok.lower() in _LATIN_KHONG_PHAI_KHAI_NIEM:
            continue
        if sum(c.isupper() for c in tok) >= 2 or any(c.isdigit() for c in tok):
            if tok.lower() not in (x.lower() for x in ra):
                ra.append(tok)
    return ra


def _co_trong_truy_van(thuat_ngu: str, truy_van: str) -> bool:
    """Thuật ngữ có trong truy vấn (không phân biệt hoa thường; nhận cụm cắt cụt kiểu «satisf*», «adheren*»).

    15/11/2026 (giả lập 8 thiết kế — đề tài chẩn đoán và định tính kẹt G0 dù truy vấn PI viết đúng chuẩn):
      • chữ CHUNG (`_THUAT_NGU_CHUNG`) trong cụm dịch máy không phải khái niệm — «insulin therapy» được phủ bởi
        `insulin[tiab]`; cụm chỉ gồm chữ chung thì vẫn đòi đủ (không bao giờ «đạt» vì rỗng);
      • biến thể hình thái của từ ≥6 ký tự: so phần gốc (bỏ tối đa 3 ký tự cuối, giữ ≥5) với ĐẦU một từ của truy
        vấn — «diagnosis» được phủ bởi «diagnostic accuracy»[tiab]; «diagnosis» KHÔNG khớp «diabetes».
    """
    q = truy_van.lower()
    tt = thuat_ngu.lower().strip()
    if tt and tt in q:
        return True
    tu = [w for w in re.findall(r"[a-z0-9-]+", tt) if len(w) > 3]
    dac_trung = [w for w in tu if w not in _THUAT_NGU_CHUNG] or tu
    goc = re.findall(r"([a-z0-9-]{4,})\*", q)
    tu_truy_van = re.findall(r"[a-z0-9-]+", q)

    def _co(w: str) -> bool:
        if w in q or any(w.startswith(g) for g in goc):
            return True
        if len(w) < 6:
            return False
        than = w[:max(5, len(w) - 3)]
        return any(t.startswith(than) for t in tu_truy_van)

    return bool(dac_trung) and all(_co(w) for w in dac_trung)


def _tieu_chi_phu_pico(checkpoint: Mapping[str, Any], meta: Mapping[str, Any],
                       registry_check: Optional[Mapping[str, Any]],
                       artifact_paths: Mapping[str, Path]) -> Dict[str, str]:
    """G0-AUTO-08 — truy vấn PubMed VÀ ClinicalTrials.gov phủ khái niệm P · I/E · O đã CHỐT.

    Đo 15/11/2026 (giả lập ZZSIM-DONGBO-TUANTHU-THA-20261115): chủ đề «tuân thủ dùng thuốc hạ áp…» bị bộ dịch rút còn
    `hypertension treatment` ⇒ 1/86 bài nói về tuân thủ, nhãn chứng cứ «MẠNH», 2.413 «thử nghiệm trùng» — G0 vẫn
    PASS_G0_CONFIRMED vì không phép kiểm nào đối chiếu truy vấn với câu hỏi. Luật:
      • khái niệm ánh xạ được qua từ điển VI→EN (hoặc PI khai gate_params.G0.khai_niem_tim_kiem.{P,I,O}) ⇒ BẮT BUỘC có
        trong cả hai truy vấn, thiếu ⇒ REVIEW;
      • khái niệm không ánh xạ được (với kết cục: không còn chữ nào ngoài chữ của P/I): truy vấn MÁY tự dịch ⇒ REVIEW
        (không kiểm được không phải «đạt»); truy vấn PI tự viết (query_en) ⇒ ghi chú, không chặn (PI chịu trách nhiệm);
      • PICO chưa chốt ⇒ chưa kiểm (PASS kèm ghi chú — chốt rồi mới đối chiếu).
    Đề tài đã ký G4/G10 trước mốc luật được miễn trừ hiển thị (không hạ cấp quyết định đã ký)."""
    nhan = "Truy vấn PubMed và ClinicalTrials.gov phủ khái niệm PICO đã chốt (P · I/E · O)"
    hanh = ("Viết query_en (PubMed, MeSH) phủ đủ P · I/E · O rồi chạy lại run_g0_auto.py --query-en …; hoặc khai "
            "gate_params.G0.khai_niem_tim_kiem = {\"P\": [...], \"I\": [...], \"O\": [...]} (thuật ngữ tiếng Anh).")
    g0 = _g0_meta(meta)
    if g0.get("pico_confirmed") is not True:
        return _criterion("G0-AUTO-08", nhan, "PASS", "PICO chưa chốt — đối chiếu khi PI chốt PICO", hanh)
    try:
        import run_g0_auto as RG0  # noqa: PLC0415 — nạp muộn (run_g0_auto nhập module này)

        tu_dien = dict(RG0.VI_EN_TERMS)
    except Exception as exc:  # noqa: BLE001
        return _criterion("G0-AUTO-08", nhan, "REVIEW", f"không nạp được từ điển VI→EN: {type(exc).__name__}", hanh)
    truy_van = {"PubMed": str(checkpoint.get("base_query") or "")}
    rc = registry_check if isinstance(registry_check, Mapping) else checkpoint.get("registry_check")
    if isinstance(rc, Mapping) and rc.get("query"):
        truy_van["ClinicalTrials.gov"] = str(rc.get("query"))
    # K4 (15/11/2026): truy vấn run_g0_auto dựng từ khái niệm PI khai (khung_de_tai.truy_van_tu_khai_niem) cũng là truy
    # vấn của PI — khái niệm PI không khai là lựa chọn của PI (vd đề tài mô tả không có can thiệp), không phải máy dịch.
    # Thẩm định #277: dùng CHUNG bộ chuẩn hoá với bộ dựng truy vấn (khai_niem_chuan) — trước đó khoá lạ/ô mẫu cũng được
    # coi là «PI viết» (Đ2) và khai dạng chuỗi bị duyệt TỪNG KÝ TỰ (V7).
    try:
        import khung_de_tai as KD  # noqa: PLC0415

        khai, loai_kn = KD.khai_niem_chuan(meta)
        pi_khai = bool(KD.truy_van_tu_khai_niem(meta))
    except Exception:  # noqa: BLE001 — không chuẩn hoá được ⇒ coi như chưa khai (không xanh giả)
        khai, loai_kn, pi_khai = {}, [], False
    pi_viet = bool(str(meta.get("query_en") or "").strip()) or pi_khai
    thanh_phan = {"P": g0.get("population"), "I": g0.get("intervention"), "O": g0.get("primary_outcome")}
    if not str(thanh_phan["I"] or "").strip() or _KHONG_CAN_THIEP.search(str(thanh_phan["I"])):
        del thanh_phan["I"]
    thieu: List[str] = []
    khong_kiem: List[str] = []
    for ma, van in thanh_phan.items():
        van = str(van or "")
        rut = _thuat_ngu_phu(van, tu_dien)
        if ma == "O" and not pi_viet:
            # 28/12/2026: kết cục hay nhắc lại chữ của P/I («trải nghiệm, rào cản khi bắt đầu tiêm insulin»). Chữ mượn
            # có trong câu máy dịch «diabetes mellitus insulin therapy treatment» không chứng minh nó hỏi kết cục.
            cua_p_i = {x.lower() for k in ("P", "I")
                       for x in _thuat_ngu_phu(_PHU_DINH_BENH.sub(" ", str(thanh_phan.get(k) or "")), tu_dien)}
            rut = [x for x in rut if x.lower() not in cua_p_i]
        tu_dien_en = {str(x).lower() for x in tu_dien.values()}
        tn = [x for x in rut if str(x).lower() in tu_dien_en] + list(khai.get(ma) or [])
        # Chữ viết tắt/thuật ngữ Latin PI viết sẵn trong PICO (SMS, FIB-4, HbA1c…) chỉ là PHƯƠNG ÁN THAY THẾ: thêm khi
        # khái niệm đã có thuật ngữ từ điển/PI khai, hoặc khi truy vấn do máy dịch — không bao giờ tạo nghĩa vụ mới cho
        # truy vấn PI tự viết («ICD-10 I10» trong P không phải khái niệm tìm kiếm bắt buộc). Token có ở khái niệm KHÁC
        # (vd «FIB-4» trong câu kết cục «độ chính xác của FIB-4») là khái niệm của chỗ kia — không phủ hộ (chặn rò I→O).
        khac = " ".join(str(v or "") for k, v in thanh_phan.items() if k != ma).lower()
        if tn or not pi_viet:
            for x in [y for y in rut if str(y).lower() not in tu_dien_en] + _thuat_ngu_latin(van):
                if x.lower() not in (y.lower() for y in tn) and x.lower() not in khac:
                    tn.append(x)
        if not tn:
            khong_kiem.append(ma)
            continue
        for nguon, q in truy_van.items():
            if q and not any(_co_trong_truy_van(t, q) for t in tn):
                thieu.append(f"{ma} ({', '.join(tn[:3])}) vắng trong truy vấn {nguon}")
    van_de = list(thieu)
    if khong_kiem and not pi_viet:
        van_de.append(f"không đối chiếu được {', '.join(khong_kiem)} — truy vấn do MÁY tự dịch từ chủ đề, PI chưa viết "
                      "query_en/khai_niem_tim_kiem")
    ghi_loai = (f"; khái niệm PI khai bị loại: {'; '.join(loai_kn[:4])}" if loai_kn else "")
    if not van_de:
        ghi = ("đủ khái niệm" + (f"; {', '.join(khong_kiem)} không có trong từ điển — truy vấn PI tự viết (query_en), "
                                 "PI chịu trách nhiệm phủ" if khong_kiem else "") + ghi_loai)
        return _criterion("G0-AUTO-08", nhan, "PASS", ghi, hanh)
    try:
        import ma_tran_muc_tieu_bien as MT  # noqa: PLC0415

        a1 = (artifact_paths or {}).get("A1")
        out_dir = Path(a1).parent if a1 else None
        mien, ly_do = MT.da_ky_truoc_moc(out_dir, out_dir.name) if out_dir else (False, "")
    except Exception:  # noqa: BLE001
        mien, ly_do = False, ""
    if mien:
        return _criterion("G0-AUTO-08", nhan, "PASS",
                          f"MIỄN TRỪ ({ly_do} — luật mới không hạ cấp quyết định đã ký); VẪN THIẾU: "
                          f"{'; '.join(van_de)}", hanh)
    return _criterion("G0-AUTO-08", nhan, "REVIEW", "; ".join(van_de) + ghi_loai, hanh)


def _tieu_chi_t3_t4(checkpoint: Mapping[str, Any], artifact_paths: Mapping[str, Path],
                    t3_t4_check: Optional[Mapping[str, Any]]) -> Dict[str, str]:
    """G0-AUTO-09 — NTC-G0-2 (bác sĩ duyệt 08/12/2026, phương án (b) phần (i)).

    Tổng hợp bằng chứng T3 (`G0_TONG_HOP_BANG_CHUNG_<mã>.json`, agent tong-quan-y-van) và phân tích khoảng trống T4
    (`G0_KHOANG_TRONG_<mã>.json`, agent khoang-trong-nghien-cuu) phải CÓ và ĐẠT kiểm máy của `g0_tong_hop`; T4 theo
    `g0/khoang_trong/v2` nêu khoảng trống nằm ở phần tử PICOS nào và LÝ DO theo bốn nhóm của Robinson 2011 (PMID
    21937195), kèm tổng quan hệ thống làm nền đã sàng ở T3 (Lund 2016, PMID 27797786). Trước mốc này hai tệp chỉ là
    việc của bảng trách nhiệm hội đồng: một G0 chưa ai đọc bài vẫn lên PASS_G0_CONFIRMED.
    Không định vị được thư mục ⇒ REVIEW (không kiểm được không phải «đạt»)."""
    nhan = "Tổng hợp bằng chứng (T3) và phân tích khoảng trống (T4) có và đạt kiểm máy; khoảng trống nêu lý do"
    hanh = ("Agent tong-quan-y-van soạn/sửa G0_TONG_HOP_BANG_CHUNG_<mã>.json (T3); agent khoang-trong-nghien-cuu "
            f"soạn/sửa G0_KHOANG_TRONG_<mã>.json theo {GT.SCHEMA_KHOANG_TRONG} (dac_trung_picos · ly_do_khoang_trong "
            "theo Robinson 2011 · tong_quan_lam_nen); kiểm bằng tools/g0_tong_hop.py rồi dựng lại A1: "
            "python3 tools/run_g0_auto.py --study <mã> --dung-lai-a1.")
    if isinstance(t3_t4_check, Mapping):
        l3 = [str(x) for x in t3_t4_check.get("loi_t3") or []]
        l4 = [str(x) for x in t3_t4_check.get("loi_t4") or []]
    else:
        a1 = (artifact_paths or {}).get("A1")
        if a1 is None or not Path(a1).name.startswith("G0_A1_PICO_FINER_"):
            return _criterion("G0-AUTO-09", nhan, "REVIEW",
                              "không định vị được thư mục đề tài (thiếu đường dẫn A1) — chưa kiểm được T3/T4", hanh)
        pr = checkpoint.get("pubmed_results") if isinstance(checkpoint.get("pubmed_results"), Mapping) else {}
        pmids = pr.get("all_pmids") or checkpoint.get("pmids_verified") or []
        try:
            l3, l4 = GT.kiem_t3_t4(Path(a1).parent, Path(a1).stem[len("G0_A1_PICO_FINER_"):], pmids)
        except Exception as exc:  # noqa: BLE001 — không kiểm được ⇒ báo, không coi là đạt
            return _criterion("G0-AUTO-09", nhan, "REVIEW", f"không kiểm được T3/T4: {type(exc).__name__}", hanh)
    if not l3 and not l4:
        return _criterion("G0-AUTO-09", nhan, "PASS",
                          f"T3 và T4 đạt kiểm máy (T4 {GT.SCHEMA_KHOANG_TRONG}: đặc trưng PICOS · lý do Robinson · "
                          "tổng quan làm nền)", hanh)
    phan = []
    for ten, ds in (("T3", l3), ("T4", l4)):
        if ds:
            phan.append(f"{ten} {len(ds)} lỗi: " + "; ".join(ds[:2]) + (" …" if len(ds) > 2 else ""))
    return _criterion("G0-AUTO-09", nhan, "REVIEW", " | ".join(phan), hanh)


def _tieu_chi_cot_loi(g0: Mapping[str, Any], khung: str) -> Dict[str, str]:
    """G0-HUMAN-09 — NTC-G0-6 (bác sĩ duyệt 08/12/2026, phương án (b) phần (iii)).

    Kết cục chính được đối chiếu bộ kết cục cốt lõi (core outcome set) trong COMET Database và nêu vì sao nó quan
    trọng với người bệnh (COMET Handbook v1.0 — Williamson 2017, PMID 28681707). Đây là việc tra + nhận định của người
    (máy không gọi COMET): PI ghi `gate_params.G0.bo_ket_cuc_cot_loi` và `ket_cuc_quan_trong_voi_nguoi_benh`.
    «khong_ap_dung» chỉ cho khung PCC/SPIDER (không có kết cục so sánh)."""
    nhan = "Kết cục chính đối chiếu bộ kết cục cốt lõi (COMET) và quan trọng với người bệnh"
    hanh = ("Tra COMET Database (comet-initiative.org) theo bệnh + can thiệp rồi ghi "
            "gate_params.G0.bo_ket_cuc_cot_loi = "
            '{"ngay_tra": "YYYY-MM-DD", "ket_qua": "co_dung|co_khong_dung|chua_co|khong_ap_dung", "ten_bo": "…", '
            '"nguon": "PMID/DOI/URL", "ly_do_khong_dung": "…", "ly_do": "…"} và ket_cuc_quan_trong_voi_nguoi_benh '
            "(vì sao kết cục chính quan trọng với người bệnh).")
    cos = g0.get("bo_ket_cuc_cot_loi")
    if not isinstance(cos, Mapping):
        return _criterion("G0-HUMAN-09", nhan, "REVIEW", "thiếu bo_ket_cuc_cot_loi (chưa ghi kết quả tra COMET)", hanh)
    kq = cos.get("ket_qua")
    loi: List[str] = []
    if kq not in KET_QUA_COT_LOI:
        loi.append(f"ket_qua phải ∈ {', '.join(KET_QUA_COT_LOI)}")
    if not _valid_iso_time(cos.get("ngay_tra")):
        loi.append("ngay_tra thiếu/sai (ISO-8601, không ở tương lai)")
    if kq in ("co_dung", "co_khong_dung"):
        if not _present(cos.get("ten_bo")):
            loi.append("thiếu ten_bo (tên bộ kết cục cốt lõi)")
        if not _NGUON_COT_LOI.match(str(cos.get("nguon") or "").strip()):
            loi.append("nguon phải là PMID, DOI hoặc URL của bộ kết cục cốt lõi")
    if kq == "co_khong_dung" and not _present(cos.get("ly_do_khong_dung")):
        loi.append("thiếu ly_do_khong_dung")
    if kq == "khong_ap_dung":
        if khung not in _KHUNG_KHONG_SO_SANH:
            loi.append(f"«khong_ap_dung» chỉ dành cho khung PCC/SPIDER (khung hiện tại: {khung.upper()})")
        if not _present(cos.get("ly_do")):
            loi.append("thiếu ly_do")
    elif not _present(g0.get("ket_cuc_quan_trong_voi_nguoi_benh")):
        loi.append("thiếu ket_cuc_quan_trong_voi_nguoi_benh")
    if loi:
        o_trong = _con_o_trong(cos) or _con_o_trong(g0.get("ket_cuc_quan_trong_voi_nguoi_benh"))
        return _criterion("G0-HUMAN-09", nhan, "REVIEW", "; ".join(loi),
                          hanh + (_HANH_DONG_GO_O_TRONG if o_trong else ""))
    ten = f" — {cos.get('ten_bo')}" if kq in ("co_dung", "co_khong_dung") else ""
    return _criterion("G0-HUMAN-09", nhan, "PASS", f"tra COMET {cos.get('ngay_tra')}: {KET_QUA_COT_LOI[kq]}{ten}", hanh)


def _mien_chuan_moi(artifact_paths: Mapping[str, Path], meta: Mapping[str, Any],
                    moc: str = "", chuan: str = "") -> Optional[str]:
    """Lý do áp HIỆU LỰC TIẾN CỨU cho chuẩn 2026.2 (None ⇒ áp đầy đủ). `moc`, `chuan`: luật khác, cùng ba điều kiện.

    Chỉ miễn khi ĐỦ ba điều (fail-closed — lỗi đọc nào cũng ⇒ áp đầy đủ): (1) sổ khoá `qms/SO_KHOA.json` có G0 KHÔNG
    mở bởi CAPA; (2) phiên bản hiện hành khoá TRƯỚC ngày hiệu lực; (3) nội dung hiện tại còn khớp dấu khoá (khoá bị
    phá thì không được che bằng miễn trừ)."""
    moc = moc or NGAY_HIEU_LUC_CHUAN_2026_2
    a1 = (artifact_paths or {}).get("A1")
    if a1 is None:
        return None
    out_dir = Path(a1).parent
    try:
        so = json.loads((out_dir / "qms" / "SO_KHOA.json").read_text(encoding="utf-8"))
        e = (so.get("cong") or {}).get("G0")
        if not isinstance(e, dict) or e.get("mo_boi_capa"):
            return None
        pb = next((r for r in e.get("phien_ban") or []
                   if isinstance(r, dict) and r.get("so") == e.get("phien_ban_hien_hanh")), None)
        luc = str((pb or {}).get("khoa_luc") or e.get("khoa_luc") or "")
        if len(luc) < 10 or luc[:10] >= moc:
            return None
        import so_khoa as SK  # noqa: PLC0415 — nạp muộn

        bam, _ = SK.noi_dung_khoa(out_dir, "G0", dict(meta))
        if not bam or bam != e.get("bam"):
            return None
    except Exception:  # noqa: BLE001
        return None
    return (f"G0 v{e.get('phien_ban_hien_hanh')} khoá {luc} — trước ngày hiệu lực {moc} của "
            f"chuẩn {chuan or QUALITY_CONTRACT_VERSION} — và không mở bởi CAPA")


def _goi_y_loai_cau_hoi(topic: Any) -> str:
    """Câu máy đề xuất loại câu hỏi/thiết kế từ TÊN đề tài (23/12/2026) — «» khi tên không cho căn cứ.

    Chỉ là chữ trong dòng hành động để PI chốt nhanh, không ghi vào study_meta."""
    import run_g1_auto as RG1  # noqa: PLC0415 — nạp muộn: chỉ cần khi PI chưa chốt loại câu hỏi

    cau = RG1.de_xuat_tu_ten(str(topic or ""))
    return f" {cau}" if cau else ""


def evaluate_g0_quality(
    *,
    checkpoint: Mapping[str, Any],
    meta: Mapping[str, Any],
    artifact_text: str = "",
    artifact_paths: Optional[Mapping[str, Path]] = None,
    guardrail_passed: Optional[bool] = None,
    registry_check: Optional[Mapping[str, Any]] = None,
    t3_t4_check: Optional[Mapping[str, Any]] = None,
) -> Dict[str, Any]:
    """Chấm G0 theo hai tầng: máy kiểm được vs người thật phải chốt.

    `t3_t4_check` = {"loi_t3": [...], "loi_t4": [...]} khi người gọi ĐÃ tự kiểm T3/T4 (test, công cụ đã chạy
    `g0_tong_hop.kiem_t3_t4`); vắng ⇒ bộ chấm tự kiểm trên thư mục của A1 (đường `evaluate_study` luôn đi lối này)."""
    artifact_paths = artifact_paths or {}
    artifact_text = PC.chu_sach(artifact_text)
    automatic: List[Dict[str, str]] = []
    human: List[Dict[str, str]] = []

    # ── Tầng AUTO ────────────────────────────────────────────────────────────
    guard = checkpoint.get("guardrail")
    if guardrail_passed is None:
        guardrail_passed = bool(
            isinstance(guard, Mapping) and guard.get("passed") is True
        )
    automatic.append(_criterion(
        "G0-AUTO-00", "Guardrail liêm chính G0 sạch",
        "PASS" if guardrail_passed else "BLOCK",
        f"guardrail_passed={guardrail_passed}",
        "Sửa mọi lỗi R1–R7 (nguồn, PII, vượt cổng, disclaimer) rồi chạy lại G0.",
    ))

    topic = checkpoint.get("topic")
    automatic.append(_criterion(
        "G0-AUTO-01", "Đề tài có chủ đề thật (không rỗng/placeholder)",
        "PASS" if _present(topic) else "BLOCK",
        f"topic={str(topic or '')[:80]!r}",
        "Chạy lại với --topic mô tả đúng vấn đề nghiên cứu.",
    ))

    pubmed = checkpoint.get("pubmed_results")
    pubmed = pubmed if isinstance(pubmed, Mapping) else {}
    n_pmids = pubmed.get("n_pmids")
    n_pmids = int(n_pmids) if isinstance(n_pmids, int) else 0
    automatic.append(_criterion(
        "G0-AUTO-02", "Có bằng chứng THẬT làm nền (≥ 1 PMID từ PubMed)",
        "PASS" if n_pmids > 0 else "BLOCK",
        f"n_pmids={n_pmids}",
        'Chạy lại với --query-en "<từ khóa tiếng Anh>"; hệ KHÔNG bịa PMID.',
    ))

    # Số hit THẬT (esearch Count) vs số bài lấy về: nếu không phải số thật thì mọi
    # kết luận "khoảng trống" chỉ là ước lượng dưới — không được để nó lặng lẽ đi
    # tiếp dưới nhãn PASS.
    counts_are_real = pubmed.get("counts_are_real")
    unavailable = pubmed.get("counts_unavailable") or []
    automatic.append(_criterion(
        "G0-AUTO-03", "Số hit dùng để kết luận khoảng trống là SỐ THẬT",
        "PASS" if counts_are_real is True else "REVIEW",
        f"counts_are_real={counts_are_real}; nhánh không tra được={list(unavailable)}",
        "Chạy lại G0 khi mạng ổn định; đừng kết luận 'khoảng trống' trên số ước lượng dưới.",
    ))

    # LƯU Ý PHẠM VI (audit tautology vòng 2, 2026-07-31): write_checkpoint()
    # trong run_g0_auto.py in CỨNG đủ 19 khóa này (10 REQUIRED_CHECKPOINT_KEYS
    # + 9 REQUIRED_PUBMED_KEYS) VÔ ĐIỀU KIỆN cho MỌI checkpoint mới do pipeline
    # thật sinh (đã xác nhận thực nghiệm với 4 tổ hợp topic/results khác
    # nhau) — tiêu chí này KHÔNG BAO GIỜ tự phát hiện được nội dung THIẾU CHẤT
    # LƯỢNG cho một checkpoint MỚI. Nó vẫn có giá trị THẬT: bắt checkpoint CŨ/
    # hỏng/sửa tay/ghi bởi writer khác (đã xác nhận: checkpoint bị xoá tay 1
    # khóa → BLOCK đúng) — đây là kiểm SCHEMA/toàn vẹn, không phải thước đo
    # chất lượng câu hỏi nghiên cứu cho đề tài cụ thể (việc đó thuộc
    # G0-HUMAN-01..07, đọc study_meta.json).
    missing_cp = [k for k in REQUIRED_CHECKPOINT_KEYS if k not in checkpoint]
    missing_pm = [k for k in REQUIRED_PUBMED_KEYS if k not in pubmed]
    cp_problems = (
        [f"checkpoint thiếu: {', '.join(missing_cp)}"] if missing_cp else []
    ) + (
        [f"pubmed_results thiếu: {', '.join(missing_pm)}"] if missing_pm else []
    )
    automatic.append(_criterion(
        "G0-AUTO-04", "Checkpoint đủ trường hợp đồng cho cổng sau đọc",
        "BLOCK" if cp_problems else "PASS",
        "; ".join(cp_problems) if cp_problems else
        f"{len(REQUIRED_CHECKPOINT_KEYS)} khóa gốc + "
        f"{len(REQUIRED_PUBMED_KEYS)} khóa pubmed_results đầy đủ",
        "Chạy lại G0 bản hiện hành để ghi checkpoint đúng schema.",
    ))

    # LƯU Ý PHẠM VI (audit tautology vòng 2, 2026-07-31): 7 tiêu đề mục trong
    # REQUIRED_A1_SECTIONS là header markdown TĨNH được generate_a1_artifact()
    # in CỨNG VÔ ĐIỀU KIỆN — không phụ thuộc topic/gaps/results (đã xác nhận
    # thực nghiệm nhiều tổ hợp topic×results, không case nào thiếu mục). Tiêu
    # chí này chỉ có khả năng BLOCK thật khi artifact bị TRUNCATE/tampering
    # SAU khi file .md đã ghi ra đĩa (đã xác nhận: cắt tay 1 header → BLOCK
    # đúng) — không phải thước đo bác sĩ đã điền PICO/FINER/giả thuyết đủ nội
    # dung hay chưa (việc đó thuộc G0-HUMAN-01..07).
    missing_sections = [
        s for s in REQUIRED_A1_SECTIONS
        if s.casefold() not in (artifact_text or "").casefold()
    ]
    if not (artifact_text or "").strip():
        art_status, art_evidence = "BLOCK", "Không đọc được artifact A1"
    elif missing_sections:
        art_status = "BLOCK"
        art_evidence = f"A1 thiếu mục: {', '.join(missing_sections)}"
    else:
        art_status = "PASS"
        art_evidence = f"A1 có đủ {len(REQUIRED_A1_SECTIONS)} mục bắt buộc"
    # 11/10/2026: A1 phải trình bày ĐÚNG danh mục đọc bổ sung hiện hành (G0_TONG_HOP_BANG_CHUNG) — agent sửa tệp tổng
    # hợp mà chưa dựng lại A1 thì PI đọc danh mục cũ, còn dấu vân tay (băm danh mục trong checkpoint) chưa đổi.
    hanh_dong_05 = "Sinh lại A1 bằng run_g0_auto.py bản hiện hành."
    a1_path = artifact_paths.get("A1")
    if art_status == "PASS" and a1_path is not None and Path(a1_path).name.startswith("G0_A1_PICO_FINER_"):
        ma_de_tai = Path(a1_path).stem[len("G0_A1_PICO_FINER_"):]
        hien_hanh, loi_ds = GT.doc_danh_muc_bo_sung(Path(a1_path).parent, ma_de_tai)
        luc_dung = sorted(str(x) for x in (checkpoint.get("danh_muc_doc_bo_sung") or []))
        if hien_hanh is None:
            art_status, art_evidence = "REVIEW", f"không đối chiếu được danh mục đọc bổ sung: {loi_ds}"
            hanh_dong_05 = "Sửa tệp G0_TONG_HOP_BANG_CHUNG (g0_tong_hop.py) rồi dựng lại A1."
        elif hien_hanh != luc_dung:
            art_status = "REVIEW"
            art_evidence = (f"A1 dựng trước khi danh mục đọc bổ sung đổi ({len(luc_dung)} mục lúc dựng, "
                            f"{len(hien_hanh)} mục hiện hành)")
            hanh_dong_05 = (f"Dựng lại A1: python3 tools/run_g0_auto.py --study {ma_de_tai} --dung-lai-a1 (không tra "
                            "lại PubMed); danh mục đổi ⇒ dấu vân tay G0 đổi ⇒ PI chốt lại G0.")
    automatic.append(_criterion(
        "G0-AUTO-05", "Artifact A1 có đủ 6 thành phần theo doctrine",
        art_status, art_evidence, hanh_dong_05,
    ))

    # Trùng lặp nghiên cứu: PubMed trả lời "đã CÔNG BỐ gì", không trả lời "đang có
    # ai LÀM chưa". Thiếu vế sau, bác sĩ có thể khởi động một đề tài trùng hoàn
    # toàn với thử nghiệm đang tuyển bệnh.
    # VÁ 04/10/2026 (soát từng cổng, G0-02): bộ sinh (trial_registry) ghi `n_active`, bộ chấm từng đọc `n_recruiting`
    # ⇒ báo cáo luôn nói «0 đang tuyển» — một số 0 BỊA. Đọc n_active (n_recruiting là bí danh cũ); không phải số
    # nguyên ⇒ «không rõ», KHÔNG ép thành 0.
    n_active: Optional[int] = None
    if isinstance(registry_check, Mapping) and registry_check:
        checked = registry_check.get("checked") is True
        n_trials = registry_check.get("n_trials")
        n_trials_txt = str(n_trials) if isinstance(n_trials, int) and not isinstance(n_trials, bool) else "không rõ số"
        raw_active = registry_check.get("n_active", registry_check.get("n_recruiting"))
        if isinstance(raw_active, int) and not isinstance(raw_active, bool):
            n_active = raw_active
        reg_status = "PASS" if checked else "REVIEW"
        reg_evidence = (
            f"ClinicalTrials.gov: {n_trials_txt} hồ sơ khớp, "
            + (f"{n_active} đang tuyển" if n_active is not None else "không rõ số đang tuyển")
            if checked else
            f"chưa tra được ({registry_check.get('error') or 'không rõ lý do'})"
        )
    else:
        reg_status = "REVIEW"
        reg_evidence = "chưa tra đăng ký nghiên cứu"
    automatic.append(_criterion(
        "G0-AUTO-06", "Đã tra ClinicalTrials.gov (chủ yếu phủ thử nghiệm can thiệp; ICTRP/PROSPERO ở G0-HUMAN-08)",
        reg_status, reg_evidence,
        "Chạy lại G0 khi có mạng, hoặc tự tra ClinicalTrials.gov/WHO ICTRP "
        "trước khi khẳng định đề tài là mới.",
    ))

    # VÁ 04/10/2026 (soát từng cổng, G0-09 / CHUNG-G): không cổng nào quét PII trên chính các trường bác sĩ GÕ TAY ở
    # gate_params.G0 — số điện thoại hay CCCD dán vào population vẫn PASS. Quét bằng bộ dò dùng chung (chế độ «chat»),
    # bỏ mẫu «ngày tháng cụ thể» (thời gian nghiên cứu là hợp lệ ở đây) nhưng giữ «ngày sinh» + một ngày (chế độ
    # «ho_so»). Bằng chứng chỉ nêu TÊN KHOÁ, không in giá trị.
    khoa_pii: List[str] = []
    g0_quet = {k: v for k, v in _g0_meta(meta).items() if k not in _KHOA_XAC_NHAN_G0}
    g0_quet["topic (checkpoint)"] = checkpoint.get("topic")
    for khoa, gia_tri in g0_quet.items():
        if isinstance(gia_tri, bool) or gia_tri is None:
            continue
        thay = [x for x in PII.quet_pii_van_ban(gia_tri, che_do=PII.CHAT) if x.loai != "ngày tháng cụ thể"]
        thay += [x for x in PII.quet_pii_van_ban(gia_tri, che_do=PII.HO_SO) if x.loai == "ngày sinh cụ thể"]
        if thay:
            khoa_pii.append(f"{khoa} ({', '.join(sorted({x.loai for x in thay}))})")
    automatic.append(_criterion(
        "G0-AUTO-07", "Trường bác sĩ điền ở gate_params.G0 không chứa thông tin định danh",
        "BLOCK" if khoa_pii else "PASS",
        ("nghi PII ở: " + "; ".join(khoa_pii)) if khoa_pii else "không thấy mẫu PII trong gate_params.G0 + chủ đề",
        "Xoá thông tin định danh khỏi các khoá đã nêu (tên, SĐT, CCCD, BHYT, ngày sinh, email) — chỉ mô tả quần thể ở "
        "mức nhóm.",
    ))

    # ── G0-AUTO-08 — truy vấn tìm chứng cứ PHỦ khái niệm PICO đã chốt (bác sĩ duyệt 15/11/2026) ───────────────────
    automatic.append(_tieu_chi_phu_pico(checkpoint, meta, registry_check, artifact_paths))

    # ── G0-AUTO-09 — T3/T4 có và đạt kiểm máy; khoảng trống nêu lý do Robinson (bác sĩ duyệt 08/12/2026) ─────────────
    automatic.append(_tieu_chi_t3_t4(checkpoint, artifact_paths, t3_t4_check))

    # ── Tầng HUMAN — đọc study_meta.json → gate_params.G0 ─────────────────────
    g0 = _g0_meta(meta)
    dau_hien_tai = dau_van_tay_g0(checkpoint, meta)

    # 08/12/2026 (bác sĩ duyệt phương án (b), phần (ii) — NTC-G0-1): khung câu hỏi PHÙ HỢP LOẠI ĐỀ TÀI, đủ thành phần
    # CỦA KHUNG ĐÓ. Không khai `khung_cau_hoi` ⇒ PICO (mọi đề tài cũ chấm y như trước).
    qtype_canon = S.chuan_hoa_question_type(g0.get("question_type"))
    khung = str(g0.get("khung_cau_hoi") or KHUNG_MAC_DINH).strip().lower()
    truong_khung = KHUNG_CAU_HOI.get(khung, ())
    pico_fields = {k: g0.get(k) for k, _ in truong_khung}
    pico_missing = [k for k, v in pico_fields.items() if not _present(v)]
    pico_residue = [k for k in pico_missing if _con_o_trong(pico_fields[k])]
    khung_loi: List[str] = []
    if not truong_khung:
        khung_loi.append(f"khung_cau_hoi «{khung}» không thuộc {', '.join(KHUNG_CAU_HOI)}")
    elif khung in _KHUNG_KHONG_SO_SANH and qtype_canon in _QUESTION_TYPES_CO_GIA_THUYET:
        khung_loi.append(f"khung {khung.upper()} không có thành phần so sánh/kết cục — không hợp loại câu hỏi "
                         f"«{qtype_canon}» (dùng PICO/PECO)")
    phan_01 = list(khung_loi) + ([
        f"thiếu: {', '.join(pico_missing)}"
        + (f" (còn ô trống/nhãn nháp: {', '.join(pico_residue)})" if pico_residue else "")
    ] if pico_missing else [])
    if phan_01:
        ev_01 = "; ".join(phan_01)
    elif khung == KHUNG_MAC_DINH:
        ev_01 = "P/I/C/O đều có nội dung"
    else:
        ev_01 = f"khung {khung.upper()}: {'/'.join(nh for _, nh in truong_khung)} đều có nội dung"
    human.append(_criterion(
        "G0-HUMAN-01", "Khung câu hỏi phù hợp loại đề tài (PICO/PECO, PCC, SPIDER) đủ thành phần, bác sĩ đã chốt",
        "PASS" if not pico_missing and not khung_loi else "REVIEW",
        ev_01,
        "Điền gate_params.G0.population/intervention/comparison/outcomes "
        "trong study_meta.json (ghi 'không có nhóm so sánh — mô tả' nếu đúng vậy)."
        + (f" Khung {khung.upper()}: điền {', '.join(k for k, _ in truong_khung)}."
           if truong_khung and khung != KHUNG_MAC_DINH else "")
        + (" Khai gate_params.G0.khung_cau_hoi ∈ pico/peco/pcc/spider đúng loại đề tài (tổng quan phạm vi ⇒ pcc; "
           "định tính ⇒ spider; câu hỏi hiệu ứng ⇒ pico/peco)." if khung_loi else "")
        + (_HANH_DONG_GO_O_TRONG if pico_residue else ""),
    ))

    primary_raw = g0.get("primary_outcome")
    n_primary = _count_unique_primary_outcomes(primary_raw)
    # Vá 03/10/2026: list ["Kết cục thật", "[CẦN …]"] từng đếm = 1 kết cục ⇒ PASS dù còn ô trống.
    primary_residue = _con_o_trong(primary_raw)
    measure_ok = _present(g0.get("primary_outcome_measure"))
    timepoint_ok = _present(g0.get("primary_outcome_timepoint"))
    po_residue = primary_residue or any(
        _con_o_trong(g0.get(k)) for k in ("primary_outcome_measure", "primary_outcome_timepoint")
    )
    if n_primary == 1 and measure_ok and timepoint_ok and not primary_residue:
        po_status = "PASS"
        po_evidence = "1 kết cục chính, có thang đo và thời điểm đo"
    elif n_primary > 1:
        po_status = "REVIEW"
        po_evidence = (
            f"khai {n_primary} kết cục CHÍNH — doctrine yêu cầu DUY NHẤT 1 "
            "(các kết cục còn lại chuyển sang outcomes phụ)"
        )
    else:
        po_status = "REVIEW"
        po_evidence = (
            f"primary_outcome={'còn ô trống/nhãn nháp' if primary_residue else ('có' if n_primary else 'thiếu')}; "
            f"thang đo={_mo_ta(g0.get('primary_outcome_measure'))}; "
            f"thời điểm đo={_mo_ta(g0.get('primary_outcome_timepoint'))}"
        )
    human.append(_criterion(
        "G0-HUMAN-02", "Kết cục CHÍNH duy nhất, đo được, có thời điểm",
        po_status, po_evidence,
        "Điền primary_outcome (1 kết cục) + primary_outcome_measure + "
        "primary_outcome_timepoint." + (_HANH_DONG_GO_O_TRONG if po_residue else ""),
    ))

    h0_ok = _present(g0.get("hypothesis_h0"))
    h1_ok = _present(g0.get("hypothesis_h1"))
    dir_ok = _present(g0.get("expected_direction"))
    test_type = str(g0.get("test_type") or "").strip().lower()
    test_ok = test_type in _TEST_TYPES
    # Nghiên cứu mô tả không cần H0/H1 — ép có giả thuyết ở đây sẽ đẩy bác sĩ
    # đến chỗ bịa một giả thuyết cho một đề tài mô tả thuần.
    descriptive = test_type in {"descriptive", "mô tả"}
    # VÁ 04/10/2026 (soát từng cổng, G0-06): loại câu hỏi có so sánh/hiệu ứng (điều trị, chẩn đoán, tiên lượng, tác
    # hại) mà khai test_type «descriptive» thì bỏ qua được giả thuyết mà vẫn PASS — nay phải có lý do bằng chữ.
    can_ly_do_mo_ta = descriptive and qtype_canon in _QUESTION_TYPES_CO_GIA_THUYET
    ly_do_mo_ta_ok = _present(g0.get("descriptive_justification"))
    hypo_ok = test_ok and (descriptive or (h0_ok and h1_ok and dir_ok)) and (not can_ly_do_mo_ta or ly_do_mo_ta_ok)
    hypo_residue = not descriptive and any(
        _con_o_trong(g0.get(k)) for k in ("hypothesis_h0", "hypothesis_h1", "expected_direction")
    )
    human.append(_criterion(
        "G0-HUMAN-03", "Giả thuyết H0/H1 + chiều kỳ vọng + loại kiểm định",
        "PASS" if hypo_ok else "REVIEW",
        f"test_type={test_type or 'thiếu'}; H0={_mo_ta(g0.get('hypothesis_h0'))}; "
        f"H1={_mo_ta(g0.get('hypothesis_h1'))}; chiều={_mo_ta(g0.get('expected_direction'))}"
        + (f"; loại câu hỏi «{qtype_canon}» + kiểm định mô tả ⇒ lý do={_mo_ta(g0.get('descriptive_justification'))}"
           if can_ly_do_mo_ta else ""),
        "Điền test_type (superiority/non_inferiority/equivalence/descriptive); "
        "nếu không phải nghiên cứu mô tả thì điền cả hypothesis_h0/h1 và "
        "expected_direction." + (_HANH_DONG_GO_O_TRONG if hypo_residue and not hypo_ok else "")
        + (" Câu hỏi điều trị/chẩn đoán/tiên lượng/tác hại/sàng lọc mà chỉ mô tả: viết descriptive_justification."
           if can_ly_do_mo_ta and not ly_do_mo_ta_ok else ""),
    ))

    qtype = str(g0.get("question_type") or "").strip()
    qtype_ok = qtype_canon in _QUESTION_TYPES_CHAP_NHAN
    human.append(_criterion(
        "G0-HUMAN-04", "Loại câu hỏi đã xác định",
        "PASS" if qtype_ok else "REVIEW",
        f"question_type={qtype or 'thiếu'}" + (f" (chuẩn hoá: {qtype_canon})" if qtype_canon else "")
        + (" — «sr» là THIẾT KẾ, không phải loại câu hỏi" if qtype_canon == "sr" else ""),
        "Điền question_type: treatment (≡ therapy)/diagnosis/prognosis/harm/descriptive/qualitative/prediction_model/"
        "economic (kinh tế y tế — CHEERS 2022)/measurement (thuộc tính đo lường — COSMIN)/screening (sàng lọc)."
        + ("" if qtype_ok else _goi_y_loai_cau_hoi(checkpoint.get("topic"))),
    ))

    finer_keys = ("finer_feasible", "finer_interesting", "finer_novel",
                  "finer_ethical", "finer_relevant")
    finer_kl = {k: _finer_ket_luan(g0.get(k), k) for k in finer_keys}
    # mốc lấy ở sổ khoá, không lấy reviewed_at: ngày tự khai thì đặt lùi được
    chot_cu = bool(_mien_chuan_moi(artifact_paths, meta, MOC_LY_DO_FINER, "lý do FINER"))
    # điều chỉ luật mới mới bắt: câu có chữ, không phủ định mạnh
    chi_luat_moi = [k for k, kl in finer_kl.items() if kl in ("khong_dat", "can_ly_do") and isinstance(g0.get(k), str)
                    and not _FINER_AM.search(unicodedata.normalize("NFC", g0[k]))]
    ghi_chu_cu = ""
    if chot_cu and chi_luat_moi:
        finer_kl.update(dict.fromkeys(chi_luat_moi, "dat"))
        ghi_chu_cu = ("; MIỄN TRỪ vì đã khoá trước " + MOC_LY_DO_FINER + ", vẫn nên bổ sung lý do ở: "
                      + ", ".join(k.replace("finer_", "") for k in chi_luat_moi))
    finer_missing = [k for k, kl in finer_kl.items() if kl == "thieu"]
    finer_residue = [k for k in finer_missing if _con_o_trong(g0.get(k))]
    finer_am = [k for k, kl in finer_kl.items() if kl == "khong_dat"]
    finer_tron = [k for k, kl in finer_kl.items() if kl == "can_ly_do"]

    def _ten(ds: List[str]) -> str:
        return ", ".join(k.replace("finer_", "") for k in ds)

    phan_finer = []
    if finer_am:
        phan_finer.append(f"kết luận KHÔNG ĐẠT/phủ định ở: {_ten(finer_am)}")
    if finer_missing:
        phan_finer.append(f"thiếu: {_ten(finer_missing)}"
                          + (f" (còn ô trống/nhãn nháp: {_ten(finer_residue)})" if finer_residue else ""))
    if finer_tron:
        phan_finer.append(f"chỉ có cờ đúng/số hoặc lời kết luận, chưa có lý do: {_ten(finer_tron)}"
                          + ("; ô tính mới tự nói là không mới: nêu phần chưa ai làm, hoặc «nhưng…» vì sao vẫn làm"
                             if khong_moi(g0.get("finer_novel")) else ""))
    human.append(_criterion(
        "G0-HUMAN-05", "FINER đánh giá đủ từng tiêu chí (5/5), kết luận ĐẠT và có lý do",
        "PASS" if not phan_finer else "REVIEW",
        "; ".join(phan_finer) if phan_finer else "5/5 tiêu chí có kết luận đạt kèm lý do" + ghi_chu_cu,
        "Viết cho mỗi khoá finer_* một câu kết luận + lý do (F và E máy KHÔNG thể tự đánh giá). Tiêu chí KHÔNG ĐẠT ⇒ "
        "đổi câu hỏi nghiên cứu, hoặc ghi rõ vì sao vẫn chấp nhận." + (_HANH_DONG_GO_O_TRONG if finer_residue else ""),
    ))

    evidence_reviewed = g0.get("evidence_reviewed_confirmed") is True
    novelty = g0.get("novelty_justification")
    tu_noi_khong_moi = khong_moi(novelty)
    novelty_ok = _present(novelty) and (chot_cu or _finer_ket_luan(novelty, "finer_novel") == "dat")
    human.append(_criterion(
        "G0-HUMAN-06", "Đã đọc lại bằng chứng G0 và biện minh tính mới",
        "PASS" if (evidence_reviewed and novelty_ok) else "REVIEW",
        f"evidence_reviewed_confirmed={evidence_reviewed}; "
        f"novelty_justification={_mo_ta(novelty)}"
        + (", nhưng câu này tự nói là không mới" if tu_noi_khong_moi else
           "" if novelty_ok or not _present(novelty) else ", mới là lời kết luận, chưa nêu mới ở điểm nào"),
        "Đọc danh sách PMID ở §3 của A1, rồi đặt evidence_reviewed_confirmed=true "
        "và viết novelty_justification. Không mới mà vẫn làm (lặp lại, kiểm ở Việt Nam…) thì nêu rõ vì sao."
        + (_HANH_DONG_GO_O_TRONG if _con_o_trong(novelty) else ""),
    ))

    role = str(g0.get("reviewed_by_role") or "").strip().casefold()
    pico_confirmed = g0.get("pico_confirmed") is True
    # VÁ 04/10/2026 (soát từng cổng, G0-07 / CHUNG-C): xác nhận phải GẮN với nội dung được xác nhận — đổi chủ đề,
    # chạy lại PubMed hay sửa PICO sau khi chốt mà vẫn PASS là lỗi; reviewed_at ở tương lai cũng không nhận.
    xn_ok, xn_ly_do = CS.xac_nhan_gan_noi_dung(
        {"reviewed_at": g0.get("reviewed_at"), "dau_van_tay": g0.get("dau_van_tay_chot")}, dau_hien_tai)
    sign_ok = pico_confirmed and role in _REVIEW_ROLES and _valid_iso_time(g0.get("reviewed_at")) and xn_ok
    human.append(_criterion(
        "G0-HUMAN-07", "Chủ nhiệm/nhà phương pháp chốt PICO (vai trò + thời điểm + gắn đúng nội dung)",
        "PASS" if sign_ok else "REVIEW",
        f"pico_confirmed={pico_confirmed}; vai trò={role or 'thiếu'}; "
        f"reviewed_at={g0.get('reviewed_at') or 'thiếu'}; {xn_ly_do}",
        "Đặt pico_confirmed=true, reviewed_by_role (PI/chủ nhiệm/methodologist), reviewed_at dạng ISO-8601 (không ở "
        f"tương lai) và dau_van_tay_chot=\"{dau_hien_tai}\" (dấu của nội dung đang chốt). Không cần lưu danh tính.",
    ))

    # VÁ 04/10/2026 (soát từng cổng, G0-04 / QĐ-17 — mặc định an toàn chờ bác sĩ duyệt qua PR): G0 chỉ tự tra
    # ClinicalTrials.gov (chủ yếu thử nghiệm can thiệp). WHO ICTRP (gồm đăng ký quan sát, các registry quốc gia) và
    # PROSPERO (tổng quan hệ thống) phải do PI tự tra rồi ghi ngày; có thử nghiệm ĐANG TUYỂN khớp ⇒ PI viết đánh giá
    # chồng lấn. Máy KHÔNG gọi thêm mạng ở đây.
    tra_tay = g0.get("registry_manual_checked") if isinstance(g0.get("registry_manual_checked"), Mapping) else {}
    can_prospero = _thiet_ke_ghim(meta) == "sr_ma"
    if not can_prospero:
        # Thẩm định #281 (X6): run_g2_auto thôi gieo study_meta.design_code ⇒ tổng quan hệ thống do G1 suy (chưa ghim)
        # từng được đòi tra PROSPERO nhờ giá trị gieo; giữ nguyên chiều chặt bằng cách đọc thiết kế G1 đang dùng.
        try:
            _a1 = (artifact_paths or {}).get("A1")
            _cp1 = json.loads((Path(_a1).parent / "G1_checkpoint.json").read_text(encoding="utf-8")) if _a1 else {}
            _tk1 = (_cp1.get("design") or {}).get("internal_code") if isinstance(_cp1, dict) else None
            can_prospero = S.ma_thiet_ke_chuoi(_tk1) == "sr_ma" if isinstance(_tk1, str) else False
        except (OSError, ValueError, AttributeError):
            can_prospero = False
    thieu_tra = []
    if not _valid_iso_time(tra_tay.get("ictrp")):
        thieu_tra.append("ictrp")
    if can_prospero and not _valid_iso_time(tra_tay.get("prospero")):
        thieu_tra.append("prospero")
    can_chong_lan = isinstance(n_active, int) and n_active > 0
    chong_lan_ok = (not can_chong_lan) or _present(g0.get("registry_overlap_assessment"))
    human.append(_criterion(
        "G0-HUMAN-08", "PI đã tự tra WHO ICTRP (và PROSPERO cho tổng quan) + đánh giá chồng lấn khi có thử nghiệm "
        "đang tuyển",
        "PASS" if not thieu_tra and chong_lan_ok else "REVIEW",
        ("thiếu ngày tra (ISO, không ở tương lai): " + ", ".join(thieu_tra) if thieu_tra else "đã ghi ngày tra")
        + ("" if chong_lan_ok else f"; ClinicalTrials.gov có {n_active} thử nghiệm đang tuyển khớp — thiếu "
           "registry_overlap_assessment"),
        "Tự tra WHO ICTRP (trialsearch.who.int) — và PROSPERO nếu là tổng quan hệ thống — rồi ghi "
        "gate_params.G0.registry_manual_checked = {\"ictrp\": \"YYYY-MM-DD\", \"prospero\": \"YYYY-MM-DD\"}; có thử "
        "nghiệm đang tuyển khớp ⇒ viết registry_overlap_assessment (khác biệt/chồng lấn).",
    ))

    # ── G0-HUMAN-09 — đối chiếu bộ kết cục cốt lõi + kết cục quan trọng với người bệnh (bác sĩ duyệt 08/12/2026) ────
    human.append(_tieu_chi_cot_loi(g0, khung))

    # Hiệu lực tiến cứu của chuẩn 2026.2: phiên bản đã khoá trước ngày hiệu lực ⇒ tiêu chí MỚI tách sang
    # `chuan_moi_chua_ap` (vẫn chấm thật, vẫn hiện, không tính vào kết luận của phiên bản đã khoá).
    ly_do_mien = _mien_chuan_moi(artifact_paths, meta)
    chuan_moi_chua_ap: List[Dict[str, str]] = []
    if ly_do_mien:
        chuan_moi_chua_ap = [r for r in automatic + human if r["id"] in TIEU_CHI_CHUAN_2026_2]
        automatic = [r for r in automatic if r["id"] not in TIEU_CHI_CHUAN_2026_2]
        human = [r for r in human if r["id"] not in TIEU_CHI_CHUAN_2026_2]

    # ── Kết luận ─────────────────────────────────────────────────────────────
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

    manifest: Dict[str, Dict[str, str]] = {}
    for key, path in artifact_paths.items():
        p = Path(path)
        if p.exists():
            manifest[key] = {
                "path": CS.duong_dan_bao_cao(p),  # tương đối theo gốc repo — không ghi /Users/… của máy sinh
                "sha256": hashlib.sha256(p.read_bytes()).hexdigest(),
            }

    report: Dict[str, Any] = {
        "schema_version": "1.0",
        "contract_version": QUALITY_CONTRACT_VERSION,
        "status": status,
        "automated_checks_passed": not auto_blocked,
        "human_confirmation_complete": human_complete,
        "automatic_criteria": automatic,
        "human_criteria": human,
        "pending_actions": pending,
        "artifact_manifest": manifest,
        "standards_basis": list(_STANDARDS_BASIS),
        "expected_reporting_standard": expected_reporting_standard(
            checkpoint.get("design_suggestion"), meta
        ),
        "dau_van_tay_hien_tai": dau_hien_tai,
        "khung_cau_hoi": khung,
        "scope_statement": (
            "PASS_G0_CONFIRMED chỉ xác nhận rằng câu hỏi nghiên cứu ĐÃ ĐƯỢC MỘT "
            "NGƯỜI THẬT ĐỌC VÀ CHỐT (agent có thể soạn đề xuất), và nền bằng chứng máy dựng là thật. "
            "KHÔNG thẩm định chất lượng khoa học của câu hỏi, không thay tổng quan "
            "y văn có hệ thống, không thay Hội đồng Đạo đức. Một PICO đầy đủ vẫn "
            "có thể là một PICO tồi."
        ),
    }
    if ly_do_mien:
        report["chuan_moi_chua_ap"] = {
            "ban_chuan": QUALITY_CONTRACT_VERSION,
            "ngay_hieu_luc": NGAY_HIEU_LUC_CHUAN_2026_2,
            "ly_do": ly_do_mien,
            "tieu_chi": chuan_moi_chua_ap,
            "huong_dan": (
                "Phiên bản G0 đang khoá không sửa trực tiếp (P-13). Muốn áp chuẩn mới: bác sĩ mở phiên bản mới "
                "qua CAPA (`python3 tools/so_khoa.py mo --study <mã> --cong G0 --capa <mã CAPA> …`), hệ hoàn thiện "
                "các mục dưới đây rồi khoá phiên bản kế tiếp. Không mở: phiên bản hiện hành giữ hiệu lực; các mục "
                "dưới đây là khoảng cách ĐÃ BIẾT, không phải đạt."
            ),
        }

    # needs_input máy-đọc-được cho pipeline: chỉ khi phần máy đã sạch mà người
    # thật chưa chốt — đây là lần đầu REASON_MISSING_PICO được dùng thật.
    if status == STATUS_DRAFT_READY and not human_complete:
        # VÁ 09/10/2026 (hội đồng BD-G0-T1, P1): thông điệp cũ luôn nói «PICO/kết cục chính/FINER còn trống» kể cả khi
        # HUMAN-01..04 (câu hỏi) đã đạt và chỉ còn việc xác nhận của PI (05..08) — đọc như phải viết lại câu hỏi.
        con_cho = [row["id"] for row in human if row["status"] != "PASS"]
        cau_hoi_xong = not any(i in con_cho for i in _G0_HUMAN_CAU_HOI)
        report["needs_input"] = GC.needs_input(
            GC.REASON_MISSING_PICO,
            ("G0 đã dựng xong NỀN BẰNG CHỨNG; câu hỏi nghiên cứu (PICO, kết cục chính, giả thuyết, loại câu hỏi) ĐÃ "
             f"đạt — còn chờ bác sĩ/PI: {', '.join(con_cho)}. Không cần tra lại PubMed; điền xong thì chấm lại."
             if cau_hoi_xong else
             "G0 đã dựng xong NỀN BẰNG CHỨNG nhưng CÂU HỎI NGHIÊN CỨU chưa được "
             f"bác sĩ chốt (còn chờ: {', '.join(con_cho)}). Hệ KHÔNG tự viết PICO thay bác sĩ vào hồ sơ đề tài: agent "
             "soạn đề xuất ở DE_XUAT_G0_G1_<study>.json, bác sĩ đọc phiếu và chốt (tools/de_xuat_g0_g1.py)."),
            "sửa exports/<study>/study_meta.json → gate_params.G0 rồi chạy: "
            "python tools/g0_quality_gate.py --study <study>",
            must_not_fabricate=["PICO", "primary_outcome", "FINER", "hypothesis"],
            study_meta_patch={"gate_params": {"G0": {"pico_confirmed": True}}},
        )
    return report


# ════════════════════════════════════════════════════════════════════════════
# Báo cáo
# ════════════════════════════════════════════════════════════════════════════

def write_quality_report(study: str, out_dir: Path,
                         report: Mapping[str, Any]) -> Path:
    """Ghi báo cáo G0 (JSON máy đọc + Markdown bác sĩ đọc)."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "G0_QUALITY_REPORT.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n")

    def _rows(key: str) -> List[str]:
        out = []
        for row in report.get(key, []):
            out.append(
                f"| {row['id']} | {row['label']} | {row['status']} | "
                f"{str(row['evidence']).replace('|', '/')} |"
            )
        return out

    lines = [
        f"# BÁO CÁO CHẤT LƯỢNG G0 — {study}",
        "",
        f"**Trạng thái:** `{report['status']}`  ·  "
        f"**Hợp đồng:** `{report.get('contract_version', '')}`",
        "",
        "> G0 = cổng CÂU HỎI NGHIÊN CỨU. `DRAFT_READY_NEEDS_HUMAN_REVIEW` là kết quả",
        "> ĐÚNG của một lần chạy tự động — không phải lỗi. Chỉ `PASS_G0_CONFIRMED`",
        "> mới có nghĩa câu hỏi đã được người thật chốt.",
        "",
        "## Kiểm tra tự động (máy làm được)",
        "| Mã | Tiêu chí | Trạng thái | Bằng chứng |",
        "|---|---|---|---|",
        *_rows("automatic_criteria"),
        "",
        "## Xác nhận người thật (bác sĩ phải chốt)",
        "| Mã | Tiêu chí | Trạng thái | Bằng chứng |",
        "|---|---|---|---|",
        *_rows("human_criteria"),
    ]

    pending = report.get("pending_actions") or []
    if pending:
        lines.extend(["", "## Việc còn lại trước khi được ghi PASS_G0_CONFIRMED"])
        lines.extend(f"{i}. {a}" for i, a in enumerate(pending, 1))

    cm = report.get("chuan_moi_chua_ap") or {}
    if cm:
        lines.extend([
            "",
            f"## Chuẩn {cm.get('ban_chuan')} chưa áp cho phiên bản đang khoá (hiệu lực từ {cm.get('ngay_hieu_luc')})",
            f"> {cm.get('ly_do')}. {cm.get('huong_dan')}",
            "",
            "| Mã | Tiêu chí | Trạng thái (chấm thật) | Bằng chứng |",
            "|---|---|---|---|",
            *[f"| {r['id']} | {r['label']} | {r['status']} | {str(r['evidence']).replace('|', '/')} |"
              for r in cm.get("tieu_chi") or []],
        ])

    std = report.get("expected_reporting_standard") or {}
    if std:
        lines.extend([
            "",
            "## Chuẩn báo cáo DỰ KIẾN (G1 quyết định chính thức)",
            f"- Mã thiết kế suy từ gợi ý G0: `{std.get('design_code') or '[chưa suy được]'}`",
            f"- Chuẩn báo cáo: {std.get('primary', '')}",
            f"- Chuẩn đề cương: {std.get('protocol', '')}",
        ])

    manifest = report.get("artifact_manifest") or {}
    if manifest:
        lines.extend([
            "",
            "## Manifest artifact",
            "| Artifact | Đường dẫn | SHA-256 |",
            "|---|---|---|",
        ])
        for key, item in manifest.items():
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
        source = f"PMID:{item['pmid']}" if item.get("pmid") else ""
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

    md_path = out_dir / "G0_QUALITY_REPORT.md"
    md_path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    return md_path


def refresh_checkpoint(*, study: str, out_dir: Path,
                       report: Mapping[str, Any]) -> Path:
    """Đồng bộ G0_checkpoint.json['quality_gate'] khi chấm ĐỘC LẬP.

    SỬA 2026-07-30 (audit toàn diện G0-G10, G0-04 — MEDIUM): trước đây CHỈ
    run_g0_auto.py (một lượt CHẠY LẠI TOÀN BỘ, kể cả gọi lại PubMed tốn thời
    gian) mới ghi ``cp["quality_gate"]``. Doctrine + docstring module này đều
    hướng dẫn bác sĩ, sau khi điền study_meta.json, chạy ĐỘC LẬP
    ``python tools/g0_quality_gate.py --study <MÃ>`` để chấm lại "không cần
    gọi lại PubMed" — nhưng đường đó chỉ ghi G0_QUALITY_REPORT.json/.md, để
    checkpoint đứng yên ở giá trị CŨ. Bất kỳ công cụ nào đọc trực tiếp
    checkpoint (đài kiểm soát, study_readiness.py) sẽ thấy dữ liệu lỗi thời.
    """
    out_dir = Path(out_dir)
    checkpoint_path = out_dir / "G0_checkpoint.json"
    checkpoint = _read_json(checkpoint_path)
    # Vá 2026-09-06 (audit vòng 33, phát hiện #1 — CRITICAL): mọi cổng chị em
    # (G1/G2/G3/G4/G5/G8/G9) ghi "quality_contract_version" Ở CẤP CAO NHẤT của
    # checkpoint (sibling của "quality_gate"), và tools/g10_quality_gate.py
    # (G10-AUTO-02B) đọc ĐÚNG khóa cấp cao đó để quyết định checkpoint có
    # "hiện hành" hay "lịch sử" (legacy). Trước bản vá, G0 CHỈ ghi
    # "contract_version" LỒNG bên trong "quality_gate" — không bao giờ có khóa
    # cấp cao — nên G10 luôn xếp G0 vào legacy_quality dù đề tài đã
    # PASS_G0_CONFIRMED thật, khiến modern_quality_ok/non_pi_pending không bao
    # giờ đạt và G10 KHÔNG BAO GIỜ đạt READY_FOR_G10_PI_RELEASE_APPROVAL cho
    # bất kỳ đề tài nào — cổng phát hành cuối cùng bị chặn oan vĩnh viễn.
    checkpoint["quality_contract_version"] = QUALITY_CONTRACT_VERSION
    checkpoint["quality_gate"] = {
        "status": report["status"],
        "contract_version": report.get("contract_version"),
        "automated_checks_passed": report.get("automated_checks_passed"),
        "human_confirmation_complete": report.get("human_confirmation_complete"),
        "pending_actions": report.get("pending_actions", []),
        # VÁ 04/10/2026 (G0-01): dấu nội dung lúc chấm — cổng sau so với dấu hiện tại để biết bản lưu đã cũ.
        "dau_van_tay_luc_cham": report.get("dau_van_tay_hien_tai"),
    }
    # Không để needs_input (PICO chưa chốt) ghi đè needs_input NẶNG HƠN đã có
    # (0 PMID) — mirror đúng guard `if not blocked and ...` của run_g0_auto.py.
    existing = checkpoint.get("needs_input")
    existing = existing if isinstance(existing, dict) else {}
    existing_reason = existing.get("reason_code")
    already_blocked_on_pubmed = existing_reason == GC.REASON_MISSING_PUBMED
    if report.get("needs_input") and not already_blocked_on_pubmed:
        checkpoint["needs_input"] = report["needs_input"]
    elif (report.get("status") == STATUS_CONFIRMED and existing.get("blocked")
          and existing_reason == GC.REASON_MISSING_PICO):
        # SỬA 02/09/2026 (kiểm chi tiết 5 trục, lần chạy đầu trên C1a): bác sĩ đã chốt
        # PICO — hợp đồng trả PASS_G0_CONFIRMED — nhưng cờ chặn MISSING_PICO từ lượt chạy
        # đầu vẫn nằm lại trong checkpoint ⇒ GC.is_blocked() vẫn True, đài kiểm soát
        # (audit_research_gates) vẫn đòi "chốt PICO" và study_readiness/kiểm chi tiết nói
        # ngược nhau về CÙNG một cổng. Hai lớp kể hai chuyện. Giữ bản ghi để truy vết,
        # chỉ gỡ cờ chặn và ghi rõ ai/khi nào gỡ. Cờ MISSING_PUBMED KHÔNG gỡ ở đây —
        # 0 PMID không thể được "xác nhận" qua.
        luc = datetime.now().isoformat(timespec="seconds")
        checkpoint["needs_input"] = {
            **existing, "blocked": False,
            "resolved_by": "g0_quality_gate.refresh_checkpoint",
            "resolved_at": luc,
            "human_message": _da_go(existing.get("human_message"), luc),
        }
    elif (report.get("status") == STATUS_CONFIRMED and existing.get("resolved_by") and not existing.get("blocked")
          and not str(existing.get("human_message") or "").startswith("ĐÃ GỠ")):
        # 17/10/2026 (hội đồng G0 C1a, G0-T1 RQ8): cờ đã gỡ nhưng câu «còn chờ bác sĩ/PI: …» vẫn nằm nguyên ⇒ người đọc
        # checkpoint thấy G0 PASS mà vẫn «còn chờ». Đánh dấu đã gỡ, giữ nguyên văn để truy vết.
        checkpoint["needs_input"] = {**existing, "human_message": _da_go(existing.get("human_message"),
                                                                          existing.get("resolved_at"))}
    dong_bo_trang_thai_checkpoint(checkpoint, report, study)
    PF.ghi_checkpoint_giu_moc_sinh(checkpoint_path, json.dumps(checkpoint, ensure_ascii=False, indent=2))
    return checkpoint_path


def evaluate_study(study: str, out_dir: Path, *, write: bool = True) -> Dict[str, Any]:
    """Chấm lại G0 từ các file đã có — KHÔNG gọi lại PubMed.

    Đây là đường bác sĩ dùng sau khi điền study_meta.json: không phải chờ 30 giây
    tìm kiếm lại chỉ để biết mình đã điền đủ chưa.
    """
    out_dir = Path(out_dir)
    checkpoint = _read_json(out_dir / "G0_checkpoint.json")
    meta = _read_json(out_dir / "study_meta.json")

    artifact_path = out_dir / f"G0_A1_PICO_FINER_{study}.md"
    if not artifact_path.exists():
        found = sorted(out_dir.glob("G0_A1_PICO_FINER_*.md"))
        artifact_path = found[0] if found else artifact_path
    try:
        artifact_text = artifact_path.read_text(encoding="utf-8")
    except OSError:
        artifact_text = ""

    report = evaluate_g0_quality(
        checkpoint=checkpoint,
        meta=meta,
        artifact_text=artifact_text,
        artifact_paths={"A1": artifact_path} if artifact_path.exists() else {},
        registry_check=checkpoint.get("registry_check"),
    )
    if write:
        write_quality_report(study, out_dir, report)
        refresh_checkpoint(study=study, out_dir=out_dir, report=report)
    return report


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Chấm lại cổng G0 từ artifact + study_meta đã có (không gọi PubMed)."
    )
    parser.add_argument("--study", required=True, help="Mã đề tài (tên thư mục exports/<study>)")
    parser.add_argument("--exports-dir", default=None,
                        help="Thư mục gốc exports (mặc định: exports/ của repo y khoa chứa công cụ này — KHÔNG theo "
                             "thư mục đang đứng, giống bộ chấm G1–G10)")
    parser.add_argument("--no-write", action="store_true", help="Chỉ in, không ghi báo cáo")
    args = parser.parse_args()
    GC.ensure_utf8_stdout()

    # 06/10/2026: mặc định cũ «exports» theo thư mục đang đứng ⇒ chạy từ repo gốc đọc/ghi nhầm exports/ ở đó.
    goc_exports = Path(args.exports_dir) if args.exports_dir else Path(__file__).resolve().parents[1] / "exports"
    out_dir = goc_exports / args.study
    if not out_dir.exists():
        print(f"🚧 Không thấy thư mục đề tài: {out_dir}")
        return GC.EXIT_BLOCKED

    report = evaluate_study(args.study, out_dir, write=not args.no_write)

    print(f"\n{'='*65}")
    print(f"  CHẤT LƯỢNG G0 — {args.study}")
    print(f"{'='*65}")
    for row in report["automatic_criteria"] + report["human_criteria"]:
        icon = {"PASS": "✅", "REVIEW": "🟡", "BLOCK": "🔴"}.get(row["status"], "•")
        print(f"  {icon} {row['id']}  {row['label']}")
        print(f"       {row['evidence']}")
    print(f"\n  → Trạng thái: {report['status']}")
    if report["pending_actions"]:
        print("\n  VIỆC CÒN LẠI TRƯỚC KHI ĐƯỢC GHI PASS_G0_CONFIRMED:")
        for i, action in enumerate(report["pending_actions"], 1):
            print(f"  {i}. {action}")
    print("\n  Cần bác sĩ kiểm chứng.")
    print(f"{'='*65}\n")

    if report["status"] == STATUS_BLOCKED:
        return GC.EXIT_GUARDRAIL_FAIL
    if report["status"] == STATUS_DRAFT_READY:
        return GC.EXIT_BLOCKED
    return GC.EXIT_OK


if __name__ == "__main__":
    import moi_truong_venv as _MV  # bảo đảm Python đủ thư viện: thiếu ⇒ chạy lại bằng ~/.ebm-venv (18/11/2026)
    _MV.dam_bao_moi_truong(__file__)
    raise SystemExit(main())
