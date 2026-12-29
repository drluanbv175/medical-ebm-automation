"""
run_g1_auto.py — TỰ ĐỘNG HÓA CỔNG G1: Thiết kế nghiên cứu + SAP skeleton

Đọc G0_checkpoint.json (từ run_g0_auto.py) → sinh tự động:
  1. Suy loại thiết kế (rule-based từ PICO type + evidence landscape)
  2. Bảng 2-3 ứng viên thiết kế có so sánh
  3. Kiểm soát 7 sai lệch (bias control table)
  4. Estimand ICH E9(R1) nếu can thiệp
  5. Trích xuất effect size ƯỚC LƯỢNG từ abstracts PubMed thật (để tính cỡ mẫu)
  6. KHỐI THIẾT KẾ hoàn chỉnh (dán vào Protocol)
  7. SAP skeleton 12 mục (bác sĩ điền [CẦN...])
  8. Dummy tables RIÊNG theo thiết kế (shell rỗng — xem g1_design_blocks.py)
  9. SAP Lock Certificate (chờ bác sĩ ký → mở G4)
  10. Guardrail R1-R7 + xuất A2 .md + .docx + G1_checkpoint.json

Bác sĩ chỉ cần: xác nhận thiết kế chọn + điền effect size thật từ pilot/y văn.

Sử dụng:
    python tools/run_g1_auto.py --study "SGLT2-HFpEF-2026"         # đọc G0 checkpoint
    python tools/run_g1_auto.py --study "NEW" --topic "..." --question-type treatment
"""

import argparse
import json
import os
import re
import sys

# Windows: stdout mặc định cp1252 giết print() tiếng Việt — ép UTF-8 (chốt BH55/R4)
import sys as _sys_r4
import time
import unicodedata
from datetime import datetime
from pathlib import Path
from typing import Optional, Sequence, Tuple

for _s_r4 in (_sys_r4.stdout, _sys_r4.stderr):
    try:
        _s_r4.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

_REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(_REPO_ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import g1_design_blocks as G1D  # noqa: E402  (khối thiết kế + dummy tables theo thiết kế)
import g1_quality_gate as G1Q  # noqa: E402  (hợp đồng chất lượng riêng G1)
import gate_contract as GC  # noqa: E402  (hợp đồng DỪNG dùng chung)
import goi_y_thiet_ke as TTD  # noqa: E402  (gợi ý yếu từ tên đề tài · loại hình ngoài chuỗi)
import skill_standards as S  # noqa: E402  (bản đồ chuẩn báo cáo/protocol)

# NCBI_EMAIL do app.config tự đọc (biến môi trường → kho secrets ngoài git → .env) — bỏ email cá nhân gài mặc định
# (27/09/2026, repo công khai). Thiếu email ⇒ search_for_effect_sizes KHÔNG trích effect size (PubMed chỉ trả giả lập).
if not os.environ.get("USE_MOCK_SOURCES"):
    os.environ["USE_MOCK_SOURCES"] = "false"


# ════════════════════════════════════════════════════════════════════════════
# 1. THIẾT KẾ NGHIÊN CỨU — CÁC LOẠI VÀ TIÊU CHÍ CHỌN
# ════════════════════════════════════════════════════════════════════════════

QUESTION_TYPES = {
    "treatment":    "Can thiệp / Điều trị (RCT preferred)",
    "diagnosis":    "Chẩn đoán (cross-sectional diagnostic accuracy)",
    "prognosis":    "Tiên lượng (cohort)",
    "harm":         "Tác hại / An toàn (cohort hoặc case-control)",
    "descriptive":  "Mô tả (cross-sectional)",
    "sr":           "Tổng hợp bằng chứng (SR/meta-analysis)",
    # THÊM 2026-07-19 (audit vòng 3, D1_qual_mixed_gate_coverage — NGHIÊM TRỌNG):
    # trước bản vá này, infer_study_design() KHÔNG có nhánh nào cho định tính/
    # hỗn hợp — mọi đề tài định tính bị âm thầm gán internal_code="rct" (khi
    # question_type mặc định "treatment") hoặc "cross_sectional" (nhánh else
    # "descriptive"), kéo theo G3 tính cỡ mẫu bằng công thức SAI (power thay vì
    # bão hòa dữ liệu), G4 hard-block khi N=0, G7 gán sai checklist STROBE thay
    # COREQ/SRQR. Cùng lớp lỗi & cùng khuôn vá đã làm cho "prediction" 2026-07-17.
    "qualitative":  "Định tính/hỗn hợp (COREQ/SRQR — bão hòa dữ liệu thay power)",
    # M3 08/12/2026 (khoá hệ G0): ba loại câu hỏi mới của bảng dùng chung skill_standards.QUESTION_TYPES.
    "economic":     "Kinh tế y tế (đánh giá lồng trong RCT/thuần tập — CHEERS 2022)",
    "measurement":  "Thuộc tính đo lường của công cụ (COSMIN)",
    "screening":    "Sàng lọc (RCT cho hiệu quả chương trình; STARD cho độ chính xác test)",
}

REPORTING_STANDARDS = {
    "rct":              "CONSORT 2025 (+Extension phù hợp)",
    "cohort":           "STROBE",
    "case_control":     "STROBE",
    "cross_sectional":  "STROBE",
    "sr_ma":            "PRISMA 2020",
    "diagnostic":       "STARD 2015",
    "prediction":       "TRIPOD+AI 2024",
    "qualitative":      "COREQ (phỏng vấn/nhóm tiêu điểm) / SRQR (định tính nói chung)",
}

BIAS_CONTROLS = {
    "rct": [
        ("Selection bias",  "Ngẫu nhiên hóa (phân tầng theo trung tâm/yếu tố tiên lượng)"),
        ("Performance bias", "Làm mù người tham gia + can thiệp viên (nếu khả thi)"),
        ("Detection bias",  "Làm mù người đánh giá kết cục (outcome assessor blinding)"),
        ("Attrition bias",  "ITT analysis + tipping-point sensitivity cho mất theo dõi"),
        ("Reporting bias",  "Đăng ký ClinicalTrials/DRKS trước + SAP lock (G4)"),
        ("Confounding",     "Ngẫu nhiên hóa (triệt tiêu confounders đã biết + chưa biết)"),
        ("Information bias","Định nghĩa vận hành rõ ràng + calibrate công cụ đo"),
    ],
    "cohort": [
        ("Selection bias",  "Chọn mẫu đại diện; tiêu chí chọn/loại rõ ràng; matching nếu cần"),
        ("Information bias","Định nghĩa phơi nhiễm/kết cục tiền định; blinded outcome assessment"),
        ("Confounding",     "Đa biến + DAG; propensity score matching/weighting nếu cần"),
        ("Attrition bias",  "Theo dõi tích cực; phân tích nhạy cảm cho mất theo dõi"),
        ("Lead-time bias",  "Thời điểm bắt đầu theo dõi nhất quán cho mọi người tham gia"),
        ("Reporting bias",  "Đăng ký nghiên cứu trước (quan sát) + SAP lock"),
        ("Detection bias",  "Blinded adjudication cho endpoint có chủ quan"),
    ],
    "case_control": [
        ("Selection bias",  "Chọn chứng từ dân số nguồn sinh ra ca; tỷ lệ 1:2–4"),
        ("Information bias","Recall bias: tiền định câu hỏi; blinded interviewer; data từ hồ sơ"),
        ("Confounding",     "Matching theo age/sex + đa biến đa chiều"),
        ("Berkson bias",    "Tránh chọn ca+chứng từ cùng một cơ sở y tế nếu phơi nhiễm liên quan nhập viện"),
        ("Reporting bias",  "Pre-registration nếu có + SAP lock"),
        ("Neyman bias",     "Ca là ca mới/incident (không phải prevalent) để tránh bỏ ca tử vong sớm"),
        ("Detection bias",  "Tiêu chí chẩn đoán rõ ràng, không phụ thuộc phơi nhiễm"),
    ],
    "cross_sectional": [
        ("Selection bias",  "Sampling ngẫu nhiên hoặc liên tiếp; tránh tự chọn"),
        ("Information bias","Đo phơi nhiễm + kết cục cùng thời điểm → không suy nhân quả"),
        ("Confounding",     "Đa biến; hạn chế: cùng thời điểm → không loại trừ causal confounders"),
        ("Prevalence-incidence bias", "Thiết kế chỉ ước lượng hiện mắc; bàn luận giới hạn này"),
        ("Non-response bias", "So sánh người trả lời vs không trả lời (nếu có thể)"),
        ("Social desirability", "Tự báo cáo → lệch theo kỳ vọng xã hội (khai thấp điều tiêu cực, khai cao mức "
                                "hài lòng); ẩn danh, người thu phiếu độc lập với người được đánh giá"),
        ("Reporting bias",  "Đăng ký nghiên cứu + tiền định phân tích"),
    ],
    "diagnostic": [
        ("Spectrum bias",   "Bao gồm đa dạng mức độ bệnh (nhẹ-nặng) + giống bệnh tương tự"),
        ("Verification bias","Mọi người tham gia nhận CÙNG reference standard"),
        ("Incorporation bias","Reference standard KHÔNG chứa thành phần của index test"),
        ("Observer bias",   "Đọc index test mù với reference standard"),
        ("Partial verification", "Tránh chỉ gửi dương tính để xác nhận → overestimate Se"),
        ("Disease progression", "Index test và reference standard đo ĐỒNG THỜI"),
        ("Analysis bias",   "QUADAS-3: đủ người tham gia, missing data, đúng đơn vị phân tích và cách tính Se/Sp cho từng ước lượng"),
        ("Reporting bias",  "STARD/STARD-AI + report tất cả ngưỡng đã thử; QUADAS-3 v1.2 cho RoB/applicability"),
    ],
    "sr_ma": [
        ("Publication bias", "Funnel plot + Egger test; search unpublished (clinicaltrials.gov)"),
        ("Search bias",      "≥ 2 cơ sở dữ liệu; không giới hạn ngôn ngữ; kiểm thư xám"),
        ("Selection bias",   "2 screener độc lập + consensus/third screener khi bất đồng"),
        ("Extraction bias",  "2 người trích xuất độc lập; kappa inter-rater"),
        ("Assessment bias",  "RoB 2 cho RCT; ROBINS-I cho quan sát; QUADAS-3 hiện hành cho chẩn đoán"),
        ("Heterogeneity",    "Định lượng I²/τ²; không gộp khi I² > 75% không có lý do lâm sàng"),
        ("Reporting bias",   "PRISMA 2020 + registrátion (PROSPERO)"),
    ],
    # THÊM 2026-07-17 (round audit gate — tiếp nối hoàn thiện gate cho
    # "prediction"): trước đây "prediction" KHÔNG có trong dict này -> .get()
    # fallback im lặng về bias_controls của "cohort" (không sai hoàn toàn —
    # selection/confounding vẫn liên quan — nhưng thiếu các mối lo ĐẶC THÙ mô
    # hình tiên lượng như overfitting/optimism, data leakage, class imbalance).
    # 4 domain dưới đây theo ĐÚNG cấu trúc PROBAST+AI đã xác minh trực tiếp:
    # Moons KGM, Damen JAA, Kaul T, et al. "PROBAST+AI: an updated quality,
    # risk of bias, and applicability assessment tool for prediction models
    # using regression or artificial intelligence methods." BMJ 2025;388:
    # e082505 (PMID 40127903) — GIỮ NGUYÊN 4 domain của PROBAST 2019 gốc
    # (Participants and data sources / Predictors / Outcome / Analysis),
    # KHÔNG thêm domain mới — mối lo AI/ML (overfitting, data leakage, class
    # imbalance) được gộp vào domain Analysis, không phải domain riêng.
    "prediction": [
        ("Selection bias (Participants/data sources)",
         "Chọn mẫu đại diện quần thể đích; tiêu chí chọn/loại rõ ràng — PROBAST+AI domain 1"),
        ("Predictor bias",
         "Định nghĩa/thời điểm đo biến tiên đoán nhất quán phát triển-đánh giá; "
         "KHÔNG dùng biến chỉ có SAU thời điểm dự đoán (data leakage) — PROBAST+AI domain 2"),
        ("Outcome bias",
         "Định nghĩa/thời điểm đo kết cục tiền định, nhất quán, đánh giá không "
         "biết trước biến tiên đoán (blinded) — PROBAST+AI domain 3"),
        ("Overfitting/optimism",
         "Internal validation bằng bootstrap/cross-validation; shrinkage/penalization "
         "(LASSO/ridge) nếu số biến tiên đoán lớn so với cỡ mẫu — PROBAST+AI domain 4 (Analysis)"),
        ("Missing data",
         "Multiple imputation (không complete-case đơn thuần trừ khi MCAR) — PROBAST+AI domain 4"),
        ("Class imbalance/fairness",
         "Đánh giá hiệu năng/công bằng theo phân nhóm nhân khẩu-xã hội, không chỉ tổng thể "
         "(TRIPOD+AI mục 14/23a) — PROBAST+AI domain 4"),
        ("Reporting bias",
         "Đăng ký/giao thức trước nếu có + checklist TRIPOD+AI đầy đủ (không chỉ báo cáo mô hình cuối)"),
    ],
    # THÊM 2026-07-19 (audit vòng 3, D1 — NGHIÊM TRỌNG): định tính KHÔNG dùng
    # khung "bias" định lượng (selection/confounding/detection...) — nếu thiếu
    # entry này, .get(internal, BIAS_CONTROLS["cohort"]) sẽ fallback SAI sang
    # bias cohort. Dùng khung TRUSTWORTHINESS chuẩn (Lincoln & Guba) mà chính
    # nghien-cuu-dinh-tinh.md đòi ("bảng trustworthiness 4 tiêu chí").
    "qualitative": [
        ("Credibility (độ tin cậy nội tại)",
         "Tam giác đạc nguồn/phương pháp (triangulation); member checking; thời gian tương tác đủ dài"),
        ("Transferability (khả năng chuyển giao)",
         "Mô tả dày (thick description) bối cảnh + đặc điểm mẫu để người đọc tự đánh giá áp dụng"),
        ("Dependability (độ tin cậy quy trình)",
         "Audit trail rõ ràng (nhật ký quyết định phân tích); quy trình mã hóa nhất quán"),
        ("Confirmability (tính khách quan)",
         "Phản tư của nhà nghiên cứu (reflexivity); đối chiếu độc lập giữa 2 người mã hóa"),
        ("Reporting bias",
         "Chuẩn báo cáo COREQ (phỏng vấn/nhóm)/SRQR đầy đủ — không chọn lọc quote hợp ý"),
    ],
}

# ════════════════════════════════════════════════════════════════════════════
# 2. SUY LOẠI THIẾT KẾ (Tree-of-Thoughts)
# ════════════════════════════════════════════════════════════════════════════

_GACH_RE = re.compile(r"[\u2010-\u2015\u2212]")


def _kw_in(keywords, text):
    """
    Khớp từ khóa theo ranh giới token (không phải substring thô) — tránh
    false-positive kiểu "auc" khớp nhầm bên trong 1 từ dài hơn, cùng loại
    bug substring-match đã sửa ở G6/G7 (_score()/_TABLE1_OUTCOME_KW).

    15/11/2026 (giả lập 8 thiết kế): chuẩn hoá NFC và mọi loại gạch (– — ‐ ‑ ‒ ―) về «-» trước khi so — tên đề tài
    gõ «bệnh–chứng» (gạch ngang dài, Word tự đổi) từng không khớp cụm «bệnh-chứng» nên đề tài «bệnh–chứng lồng trong
    thuần tập» bị nhận thành thuần tập; tên đề tài dán từ tệp NFD (chữ Việt tổ hợp) cũng trượt mọi cụm có dấu.
    """
    text = _GACH_RE.sub("-", unicodedata.normalize("NFC", str(text or "")))
    for kw in keywords:
        if re.search(r'(?<![a-z0-9])' + re.escape(kw) + r'(?![a-z0-9])', text):
            return True
    return False


_DESIGN_LABEL = {
    "cross_sectional": "Nghiên cứu Cắt ngang Mô tả (Cross-sectional / Prevalence)",
    "cohort": "Nghiên cứu Đoàn hệ (Cohort)",
    "case_control": "Nghiên cứu Bệnh-Chứng (Case-control)",
    "rct": "Thử nghiệm Ngẫu nhiên Đối chứng (RCT)",
    "diagnostic": "Nghiên cứu Độ chính xác Chẩn đoán",
    "sr_ma": "Tổng quan Hệ thống / Phân tích gộp",
    # THÊM 2026-07-21 (vòng lặp kiểm tra-hoàn thiện vòng 6, phát hiện MEDIUM):
    # thiếu 2/8 mã canonical — bác sĩ PIN design_code='prediction'/'qualitative'
    # qua study_meta.json (_apply_design_pin()) nhận nhãn generic "Thiết kế:
    # prediction" thay vì nhãn tiếng Việt đầy đủ mà infer_study_design() (dòng
    # 664/700) đã dùng cho CÙNG 2 mã này qua đường suy luận tự động — khớp
    # NGUYÊN VĂN 2 chuỗi đó để nhất quán bất kể đi đường nào.
    "prediction": "Nghiên cứu Phát triển/Đánh giá Mô hình Tiên lượng (Prediction Model)",
    "qualitative": "Nghiên cứu Định tính (Qualitative Research)",
}


# ════════════════════════════════════════════════════════════════════════════
# 1bis. MÔ-ĐUN CHUYÊN BIỆT (điều kiện, cộng thêm — KHÔNG thay đổi thiết kế chính)
# ════════════════════════════════════════════════════════════════════════════
# Bổ sung 2026-07-05: 4 agent chuyên biệt (cong-cu-do-luong, mo-hinh-tien-luong,
# kinh-te-y-te, nghien-cuu-dinh-tinh) đã có trong bản đồ đội (README.md,
# dieu-phoi-nghien-cuu.md) và trong control-plane dry-run tools/orchestrator/
# nhưng CHƯA từng nối vào automation THẬT của G1 — đề tài cần 1 trong 4 năng
# lực này trước đây không được nhắc gì trong A2. Từ khóa CỐ Ý cụ thể/nhiều-từ
# (không dùng từ đơn chung chung như "tiên lượng"/"auc" đã dùng cho
# infer_study_design ở trên) để tránh bắt nhầm đề tài tiên lượng/chẩn đoán
# thông thường thành "đang xây mô hình/công cụ mới".
SPECIALIST_MODULE_KEYWORDS: dict[str, list[str]] = {
    "prom_tool": [
        "xây dựng thang đo", "phát triển thang đo", "phát triển bộ câu hỏi",
        "phát triển bộ công cụ", "kiểm định thang đo", "kiểm định bộ câu hỏi",
        "dịch thuật thích nghi văn hóa", "thích nghi văn hóa", "cronbach",
        "phân tích nhân tố khám phá", "phân tích nhân tố khẳng định",
        "cosmin", "prom", "patient-reported outcome",
    ],
    "prognostic_model": [
        "mô hình tiên lượng", "mô hình dự báo", "mô hình dự đoán", "nomogram",
        "prediction model", "predictive model", "xây dựng thang điểm nguy cơ",
        "phát triển thang điểm nguy cơ", "tripod",
    ],
    "economic": [
        "chi phí hiệu quả", "chi phí-hiệu quả", "cost-effectiveness",
        "cost effectiveness", "kinh tế y tế", "chi phí thỏa dụng",
        "cost-utility", "icer", "qaly", "tác động ngân sách", "budget impact",
        "phân tích chi phí", "cheers",
    ],
    "qualitative": [
        "nghiên cứu định tính", "phỏng vấn sâu", "nhóm tập trung", "khảo sát định tính", "phương pháp định tính",
        "thảo luận nhóm", "phỏng vấn bán cấu trúc",
        "focus group", "in-depth interview", "grounded theory",
        "phenomenology", "hiện tượng học", "phân tích chủ đề",
        "thematic analysis", "coreq", "srqr",
        # THÊM 2026-07-19 (audit vòng 3, D1 — khớp ĐÚNG 3 cụm doctrine
        # nghien-cuu-dinh-tinh.md dòng 35 tự công bố: "Phương pháp khớp câu
        # hỏi: 'trải nghiệm/ý nghĩa/rào cản' → định tính" — trước bản vá này,
        # danh sách keyword ở đây KHÔNG chứa 3 cụm mà chính doctrine dùng làm
        # ví dụ chuẩn, nên ví dụ mẫu của agent tự nó cũng không kích hoạt được
        # qua đường tự động).
        "trải nghiệm", "ý nghĩa", "rào cản",
    ],
}

_SPECIALIST_MODULE_LABEL = {
    "prom_tool": "Kiểm định công cụ đo lường (COSMIN)",
    "prognostic_model": "Mô hình tiên lượng/dự báo (TRIPOD+AI)",
    "economic": "Phân tích kinh tế y tế (CHEERS 2022)",
    "qualitative": "Nghiên cứu định tính/hỗn hợp (COREQ/SRQR)",
}


def detect_specialist_modules(topic: str) -> list[str]:
    """Phát hiện tín hiệu ĐỘC LẬP (không loại trừ lẫn nhau — 1 đề tài có thể
    cần nhiều mô-đun cùng lúc, khác với infer_study_design vốn chọn 1 thiết
    kế chính). Trả về list rỗng nếu không phát hiện tín hiệu nào."""
    topic_lower = topic.lower()
    return [
        module for module, keywords in SPECIALIST_MODULE_KEYWORDS.items()
        if _kw_in(keywords, topic_lower)
    ]


def mo_dun_chuyen_biet(topic: str, meta: Optional[dict] = None, out_dir: Optional[Path] = None) -> list[str]:
    """Mô-đun chuyên biệt của A2 = tín hiệu từ CHỦ ĐỀ ∪ PI khai ∪ bằng chứng CẤU TRÚC của đề tài.

    VÁ 12/11/2026 (nhóm B, B3 — bình duyệt độc lập C1a 29/10): chỉ dò từ khoá trên TÊN đề tài nên đề tài có pha
    phát triển bộ câu hỏi (CVI, EFA/CFA) mà tên chỉ là «Sự hài lòng …» không bao giờ nhận khối COSMIN trong A2.
    Thêm hai nguồn: (1) PI khai `study_meta.json → gate_params.G1.mo_dun_chuyen_biet` (chuỗi hoặc danh sách mã
    trong _SPECIALIST_MODULE_LABEL — mã lạ bị bỏ qua); (2) thư mục `pha_cong_cu/` (công cụ pha phát triển công cụ
    sinh ra) ⇒ prom_tool. Thứ tự: tín hiệu chủ đề trước, rồi phần thêm, không trùng."""
    ds = detect_specialist_modules(topic)
    g1 = (((meta or {}).get("gate_params") or {}).get("G1") or {}) if isinstance(meta, dict) else {}
    khai = g1.get("mo_dun_chuyen_biet") or []
    if isinstance(khai, str):
        khai = [khai]
    them = [str(m) for m in khai if str(m) in _SPECIALIST_MODULE_LABEL]
    if out_dir is not None and (Path(out_dir) / "pha_cong_cu").is_dir():
        them.append("prom_tool")
    return ds + [m for m in dict.fromkeys(them) if m not in ds]


# Giai đoạn 5 «Công cụ & thu thập» (15/11/2026): khối COSMIN của A2 từng là danh sách ô [CẦN] chung cho MỌI đề tài —
# C1a có đủ CVI, EFA/CFA, Cronbach ở đề cương nộp 4.5 mà A2 vẫn ghi «[CẦN hội đồng chuyên gia + hệ số CVI]». Nay mỗi đặc
# tính đo lường được truy nguyên: «đã có — đề cương mục x.y (+ SAP §k)» · «ngoài phạm vi (đề cương ghi rõ)» · [CẦN …].
# «Hội tụ» (30/11/2026): chữ trần «hội tụ» từng khớp cả hội tụ SỐ HỌC — SAP C1a §5 «hơn 5% lần lặp không hội tụ» (bootstrap
# Firth) bị đọc thành độ giá trị hội tụ ⇒ bảng dựng lại ghi «SAP §2, §5», lệch A2. Nay chỉ nhận ngữ cảnh ĐO LƯỜNG (giá
# trị/đối chiếu/tương quan/giả thuyết/sự/mức độ hội tụ, hội tụ–phân biệt); «không hội tụ», hội tụ của thuật toán thì không.
_HOI_TU_DO_LUONG = (r"(?:giá trị|đối chiếu|tương quan|giả thuyết|sự|mức độ)[\s/]+hội tụ"
                    r"(?!\s+(?:của\s+)?(?:thuật toán|mô hình|phép lặp|vòng lặp|lần lặp|ước lượng))"
                    r"|hội tụ\s*(?:[/–-]|hoặc|và)\s*(?:giá trị\s+)?phân biệt|giá trị phân biệt|convergent")
_COSMIN_MUC = (  # (nhãn, mẫu tìm, ô khi đề cương chưa nói, có tìm trong SAP không — chỉ đặc tính được PHÂN TÍCH)
    ("Thiết kế item + miền nội dung", r"(?:xây dựng|phát triển)\s+(?:bộ câu hỏi|công cụ)|nguồn câu hỏi|miền nội dung|tự xây dựng",
     "[CẦN nhóm nghiên cứu xác định + item pool]", False),
    ("Độ giá trị nội dung (content validity)", r"\bCVI\b|giá trị nội dung", "[CẦN hội đồng chuyên gia + hệ số CVI]",
     False),
    ("Phỏng vấn nhận thức / thử nghiệm phiếu", r"phỏng vấn nhận thức|cognitive interview|thử nghiệm (?:phiếu|bộ câu hỏi)",
     "[CẦN kế hoạch phỏng vấn nhận thức/thử nghiệm phiếu]", False),
    ("Dịch thuật & thích nghi văn hóa (nếu công cụ gốc nước ngoài)", r"dịch xuôi|dịch ngược|thích nghi văn hóa|forward",
     "[CẦN — hoặc ghi «không áp dụng» kèm lý do (công cụ tự xây dựng)]", False),
    ("Độ giá trị cấu trúc (EFA/CFA)", r"nhân tố khám phá|nhân tố khẳng định|\bEFA\b|\bCFA\b",
     "[CẦN cỡ mẫu đủ — COSMIN: ≥ 5 lần số câu hỏi và ≥ 100 người, tốt nhất ≥ 7 lần]", True),
    ("Độ tin cậy nội tại (Cronbach's α/ω)", r"Cronbach|\bomega\b", "[CẦN — ngưỡng thường ≥ 0,70]", True),
    ("Độ tin cậy lặp lại (test–retest ICC)", r"tin cậy lặp lại|test[–-]retest", "[CẦN khoảng thời gian lặp lại]", True),
    ("Độ giá trị hội tụ/phân biệt", _HOI_TU_DO_LUONG, "[CẦN công cụ tham chiếu đã kiểm định]", True),
    ("Độ đáp ứng & MCID", r"mức thay đổi tối thiểu|\bMCID\b|độ đáp ứng", "[CẦN — nếu đo thay đổi theo thời gian]", True),
    ("Sai số đo (SEM/SDC)", r"sai số đo lường|\bSEM\b|\bSDC\b", "[CẦN]", True),
    ("Hiệu ứng sàn–trần", r"sàn\s*[–-]\s*trần|sàn/trần|floor|ceiling", "[CẦN]", True),
)
_NGOAI_PHAM_VI = re.compile(r"không thuộc phạm vi|ngoài phạm vi", re.I)
_TU_XAY_DUNG = re.compile(r"tự xây dựng", re.I)
_TIEU_DE_MUC = re.compile(r"^#{2,4}\s*(\d+(?:\.\d+)*)\.?\s+([^\n]*)", re.M)
_MUC_CONG_CU = re.compile(r"công cụ (?:thu thập|nghiên cứu)|bộ câu hỏi|đặc tính đo lường", re.I)


def _muc_cua(dc: str, vi_tri: int) -> Optional[str]:
    ten = [h.group(1) for h in _TIEU_DE_MUC.finditer(dc[:vi_tri])]
    return ten[-1] if ten else None


def _bang_cosmin(out_dir: Optional[Path], study: Optional[str], bang: tuple = _COSMIN_MUC,
                 muc_cong_cu: "re.Pattern[str]" = _MUC_CONG_CU) -> Optional[list]:
    """Dòng truy nguyên từng đặc tính COSMIN từ đề cương nộp (+ SAP §k). Không có đề cương nộp ⇒ None (giữ khuôn [CẦN]).
    `bang`/`muc_cong_cu` (THÊM 08/12/2026): phiếu trích hồ sơ dùng bảng câu hỏi đo lường riêng (`_PHIEU_TRICH_MUC`) với
    cùng cách truy nguyên; mặc định giữ bảng COSMIN.

    Ưu tiên chỗ nằm trong mục CÔNG CỤ/ĐO LƯỜNG của đề cương (tiêu đề có «công cụ», «bộ câu hỏi», «thang đo», «đo lường»
    và các mục con), rồi mới tới mục khác; chỗ trước tiêu đề đánh số đầu tiên (tóm tắt) không được trích."""
    if not out_dir or not study:
        return None
    try:
        dc = unicodedata.normalize("NFC", (Path(out_dir) / f"DE_CUONG_NOP_HOI_DONG_{study}.md").read_text(encoding="utf-8"))
    except OSError:
        return None
    try:
        sap = unicodedata.normalize("NFC", (Path(out_dir) / f"G4_A5_SAP_FINAL_{study}.md").read_text(encoding="utf-8"))
    except OSError:
        sap = ""
    goc_cong_cu = [h.group(1) for h in _TIEU_DE_MUC.finditer(dc) if muc_cong_cu.search(h.group(2))]

    def _uu_tien(muc: Optional[str]) -> int:
        if muc is None:
            return 2
        return 0 if any(muc == g or muc.startswith(g + ".") for g in goc_cong_cu) else 1

    tu_xd = [c for c in ((m.start(), _muc_cua(dc, m.start())) for m in _TU_XAY_DUNG.finditer(dc)) if c[1]]
    ra = []
    for nhan, rx, can, tim_sap in bang:
        cho = [(m.start(), _muc_cua(dc, m.start())) for m in re.finditer(rx, dc, re.I)]
        cho = [c for c in cho if c[1] is not None]
        if (nhan.startswith("Dịch thuật") and any(_uu_tien(c[1]) == 0 for c in tu_xd)
                and not any(_uu_tien(c[1]) == 0 for c in cho)):
            # 03/12/2026: mục công cụ ghi «tự xây dựng», còn «dịch xuôi – dịch ngược» chỉ nằm NGOÀI mục công cụ (tổng quan
            # kể việc chuyển ngữ công cụ của NGƯỜI KHÁC, vd PSQ-18 ở C1a 1.2.2) ⇒ không phải công cụ của đề tài được dịch.
            cho = []
        ngoai = [c for c in cho if _NGOAI_PHAM_VI.search(dc[max(0, dc.rfind(".", 0, c[0]) + 1):dc.find(".", c[0]) + 1])]
        if ngoai:
            ra.append(f"- {nhan}: ngoài phạm vi đề tài (đề cương nộp mục {min(ngoai, key=lambda c: _uu_tien(c[1]))[1]} "
                      "ghi rõ)")
            continue
        if not cho:
            if nhan.startswith("Dịch thuật") and tu_xd:
                ra.append(f"- {nhan}: không áp dụng — công cụ do nhóm tự xây dựng (đề cương nộp mục "
                          f"{min(tu_xd, key=lambda c: (_uu_tien(c[1]), c[0]))[1]})")
            else:
                ra.append(f"- {nhan}: {can}")
            continue
        muc = min(cho, key=lambda c: (_uu_tien(c[1]), c[0]))[1]
        muc_sap = sorted({h.group(1) for h in re.finditer(r"^###\s*§(\d+)[^\n]*\n((?:(?!^###).*\n?)*)", sap, re.M)
                          if re.search(rx, h.group(2), re.I)}, key=int) if tim_sap else []
        ra.append(f"- {nhan}: đã có — đề cương nộp mục {muc}" + (f"; SAP §{', §'.join(muc_sap)}" if muc_sap else ""))
    return ra


# THÊM 08/12/2026 (chip «Tổng quát hoá công cụ pha công cụ cho phiếu trích hồ sơ»): thư mục `pha_cong_cu/` bật mô-đun
# «prom_tool», và mô-đun này luôn in khung COSMIN của THANG ĐO (EFA/CFA, Cronbach, test–retest, MCID). Phiếu trích hồ sơ
# không phải thang đo: ba câu hỏi đo lường là độ giá trị nội dung (CVI), trích thử và độ tin cậy giữa người trích —
# báo cáo theo GRRAS (Kottner và cs. 2011, PMID 21130355, doi:10.1016/j.jclinepi.2010.03.002; 15 mục báo cáo theo tóm
# tắt PubMed). Chế độ chỉ bật khi đề tài KHAI `gate_params.G1.loai_cong_cu = "phieu_trich"` (máy không suy từ tên đề tài).
_NHAN_PHIEU_TRICH = "Kiểm định phiếu trích hồ sơ (CVI · trích thử · tin cậy giữa người trích — GRRAS)"
_PHIEU_TRICH_MUC = (  # cùng khuôn _COSMIN_MUC: (nhãn, mẫu tìm, ô khi đề cương chưa nói, có tìm trong SAP không)
    ("Độ giá trị nội dung (hội đồng chuyên gia chấm CVI)", r"\bCVI\b|giá trị nội dung",
     "[CẦN hội đồng chuyên gia + hệ số CVI]", False),
    ("Trích thử (thử nghiệm phiếu trên hồ sơ ngoài mẫu chính)", r"trích thử|thử nghiệm phiếu",
     "[CẦN kế hoạch trích thử + ngưỡng do chủ nhiệm ấn định kèm nguồn]", False),
    ("Độ tin cậy giữa người trích", r"trích lại|giữa (?:hai )?người trích|inter-?rater|tin cậy giữa",
     "[CẦN mẫu trích lại + chỉ số đồng thuận (tỷ lệ đồng thuận, kappa kèm KTC 95%; ICC cho biến đếm)]", True),
)
_MUC_PHIEU_TRICH = re.compile(r"công cụ|phiếu (?:trích|thu thập)", re.I)
_DONG_KHONG_AP_DUNG_THANG = ("- Đặc tính của thang đo đa mục (EFA/CFA, Cronbach's α/ω, test–retest, MCID, sàn–trần): "
                             "không áp dụng — phiếu trích hồ sơ không phải thang đo.")


def loai_cong_cu_g1(out_dir: Optional[Path]) -> str:
    """«phieu_trich» khi study_meta.json của đề tài khai gate_params.G1.loai_cong_cu = phieu_trich; còn lại «bo_cau_hoi».
    Đọc qua `pha_phat_trien_cong_cu.doc_loai_cong_cu` (một nguồn với công cụ pha phát triển). Giá trị lạ ⇒ ValueError —
    không lặng lẽ rơi về khuôn COSMIN."""
    if not out_dir or not (Path(out_dir) / "study_meta.json").is_file():
        return "bo_cau_hoi"
    import pha_phat_trien_cong_cu as PCC  # noqa: PLC0415

    return PCC.doc_loai_cong_cu(Path(out_dir) / "study_meta.json") or "bo_cau_hoi"


def nhan_mo_dun(module: str, out_dir: Optional[Path] = None) -> str:
    """Nhãn mô-đun chuyên biệt — «prom_tool» của phiếu trích mang nhãn GRRAS thay cho COSMIN."""
    if module == "prom_tool" and loai_cong_cu_g1(out_dir) == "phieu_trich":
        return _NHAN_PHIEU_TRICH
    return _SPECIALIST_MODULE_LABEL[module]


def bang_truy_nguyen_cong_cu(out_dir: Optional[Path], study: Optional[str]) -> Optional[list]:
    """Bảng truy nguyên của mô-đun công cụ đo trong A2 (dùng chung với `nhat_quan_xuyen_cong`): phiếu trích ⇒ ba câu
    hỏi đo lường của phiếu trích; còn lại ⇒ bảng COSMIN."""
    if loai_cong_cu_g1(out_dir) == "phieu_trich":
        return _bang_cosmin(out_dir, study, _PHIEU_TRICH_MUC, _MUC_PHIEU_TRICH)
    return _bang_cosmin(out_dir, study)


def _muc_phieu_trich(out_dir: Optional[Path], study: Optional[str]) -> str:
    bang = bang_truy_nguyen_cong_cu(out_dir, study)
    dong = "\n".join(bang if bang is not None else [f"- {nhan}: {can}" for nhan, _rx, can, _s in _PHIEU_TRICH_MUC])
    return f"""### MÔ-ĐUN — {_NHAN_PHIEU_TRICH}
> Phát hiện tín hiệu: đề tài có pha phát triển công cụ (`pha_cong_cu/`) và khai công cụ là PHIẾU TRÍCH HỒ SƠ
> (`gate_params.G1.loai_cong_cu`) — người trích đọc hồ sơ, không phải thang đo/PROM. Mỗi câu hỏi đo lường truy nguyên về
> đề cương nộp/SAP; ô [CẦN] chỉ còn ở câu hỏi đề cương chưa nói tới.

{dong}
{_DONG_KHONG_AP_DUNG_THANG}
- Chuẩn báo cáo: GRRAS (Kottner và cs. 2011, PMID 21130355) cho độ tin cậy giữa người trích.
- → Cân nhắc mời agent `cong-cu-do-luong` hỗ trợ chi tiết từng bước.
"""


def _specialist_module_section(module: str, out_dir: Optional[Path] = None, study: Optional[str] = None) -> str:
    if module == "prom_tool" and loai_cong_cu_g1(out_dir) == "phieu_trich":
        return _muc_phieu_trich(out_dir, study)
    if module == "prom_tool" and _bang_cosmin(out_dir, study) is not None:
        dong = "\n".join(_bang_cosmin(out_dir, study) or [])
        return f"""### MÔ-ĐUN — {_SPECIALIST_MODULE_LABEL[module]}
> Phát hiện tín hiệu: đề tài có cấu phần xây dựng/kiểm định thang đo/bộ câu hỏi (PROM). Mỗi đặc tính truy nguyên về
> đề cương nộp/SAP (giai đoạn 5, 15/11/2026) — ô [CẦN] chỉ còn ở đặc tính đề cương chưa nói tới.

{dong}
- Chuẩn báo cáo: COSMIN Reporting Guideline.
- → Cân nhắc mời agent `cong-cu-do-luong` hỗ trợ chi tiết từng bước.
"""
    if module == "prom_tool":
        return f"""### MÔ-ĐUN — {_SPECIALIST_MODULE_LABEL[module]}
> Phát hiện tín hiệu: đề tài có cấu phần xây dựng/kiểm định thang đo/bộ câu hỏi (PROM).

- Thiết kế item + miền nội dung: [CẦN nhóm nghiên cứu xác định + item pool]
- Độ giá trị nội dung (content validity): [CẦN hội đồng chuyên gia + hệ số CVI]
- Độ giá trị cấu trúc: ☐ EFA  ☐ CFA — [CẦN cỡ mẫu đủ — COSMIN: ≥ 5 lần số câu hỏi và ≥ 100 người, tốt nhất ≥ 7 lần]
- Dịch thuật & thích nghi văn hóa (nếu công cụ gốc nước ngoài): forward–back translation + hội đồng chuyên gia [CẦN]
- Độ tin cậy: Cronbach's α (nội tại, ngưỡng thường ≥ 0,70) [CẦN] · Test–retest ICC [CẦN khoảng thời gian lặp lại]
- Độ giá trị hội tụ/phân biệt: [CẦN công cụ tham chiếu đã kiểm định]
- Độ đáp ứng & MCID (nếu đo thay đổi theo thời gian): [CẦN]
- Sai số đo (SEM/SDC), floor/ceiling effect: [CẦN]
- Chuẩn báo cáo: COSMIN Reporting Guideline.
- → Cân nhắc mời agent `cong-cu-do-luong` hỗ trợ chi tiết từng bước.
"""
    if module == "prognostic_model":
        return f"""### MÔ-ĐUN — {_SPECIALIST_MODULE_LABEL[module]}
> Phát hiện tín hiệu: đề tài xây dựng/kiểm định mô hình tiên lượng-dự báo mới.

- Ứng viên dự báo (candidate predictors): [CẦN lý luận lâm sàng/y văn — KHÔNG data-dredging]
- EPV/EPP đủ: [CẦN tính theo Riley 2020 (PMID 32188600), gói pmsampsize — không dùng quy tắc chung 10 biến cố mỗi biến]
- Xử lý dữ liệu thiếu: ☐ Multiple imputation [CẦN phương pháp cụ thể]
- Hiệu chuẩn (calibration): calibration plot + calibration-in-the-large/slope [CẦN]
- Phân biệt (discrimination): C-statistic/AUC (95%CI) [CẦN]
- Kiểm định: ☐ Nội (bootstrap/cross-validation)  ☐ Ngoại (quần thể độc lập) [CẦN]
- Decision Curve Analysis (DCA): [CẦN nếu mục tiêu hỗ trợ quyết định lâm sàng]
- Trình bày mô hình: điểm số/nomogram [CẦN]
- Nếu THẨM ĐỊNH mô hình có sẵn (không xây mới): dùng PROBAST+AI (2025) thay vì mục trên.
- Chuẩn báo cáo: TRIPOD+AI 2024.
- → Cân nhắc mời agent `mo-hinh-tien-luong` hỗ trợ chi tiết từng bước.
"""
    if module == "economic":
        return f"""### MÔ-ĐUN — {_SPECIALIST_MODULE_LABEL[module]}
> Phát hiện tín hiệu: đề tài có cấu phần chi phí–hiệu quả/kinh tế y tế.

- Góc nhìn phân tích: ☐ Xã hội  ☐ Người chi trả (BHYT)  ☐ Bệnh viện [CẦN XÁC NHẬN]
- Khung thời gian + tỷ lệ chiết khấu: [CẦN]
- Nhận diện–đo lường–định giá chi phí: [CẦN nguồn đơn giá thật — KHÔNG bịa]
- Thước đo hiệu quả: ☐ QALY (CUA)  ☐ Đơn vị lâm sàng (CEA)  ☐ Tiền tệ (CBA) [CẦN]
- ICER + ngưỡng sẵn lòng chi trả: [CẦN ngưỡng theo bối cảnh VN — có nguồn]
- Phân tích độ nhạy: ☐ Một chiều  ☐ Xác suất (PSA) + đường cong CEAC [CẦN]
- Nếu là **Phân tích tác động ngân sách (BIA)**: dùng ISPOR BIA GPP II 2014 RIÊNG — CHEERS 2022 KHÔNG bao BIA.
- Chuẩn báo cáo: CHEERS 2022 (CEA/CUA/CBA).
- → Cân nhắc mời agent `kinh-te-y-te` hỗ trợ chi tiết từng bước.
"""
    # qualitative
    return f"""### MÔ-ĐUN — {_SPECIALIST_MODULE_LABEL[module]}
> Phát hiện tín hiệu: đề tài có cấu phần định tính hoặc hỗn hợp (mixed-methods).

- Cách tiếp cận: ☐ Hiện tượng học  ☐ Lý thuyết nền (grounded theory)
  ☐ Phân tích nội dung/chủ đề  ☐ Nghiên cứu trường hợp [CẦN]
- Lấy mẫu có chủ đích + tiêu chí bão hòa dữ liệu: [CẦN]
- Bộ câu hỏi phỏng vấn/nhóm tiêu điểm: [CẦN soạn + thử nghiệm trước]
- Phương pháp mã hóa/phân tích: ☐ Thematic  ☐ Framework analysis [CẦN]
- Độ tin cậy (trustworthiness): credibility/transferability/dependability/
  confirmability [CẦN biện pháp cụ thể cho từng tiêu chí]
- Nếu HỖN HỢP (mixed-methods): thiết kế tích hợp ☐ Hội tụ
  ☐ Giải thích tuần tự  ☐ Khám phá tuần tự + điểm tích hợp [CẦN]
- Chuẩn báo cáo: COREQ (phỏng vấn/nhóm tiêu điểm) hoặc SRQR (tổng quát).
- → Cân nhắc mời agent `nghien-cuu-dinh-tinh` hỗ trợ chi tiết từng bước.
"""


def specialist_modules_block(modules: list[str], out_dir: Optional[Path] = None, study: Optional[str] = None) -> str:
    """Ghép các mô-đun chuyên biệt được phát hiện thành 1 khối markdown.
    Trả về chuỗi RỖNG nếu không phát hiện tín hiệu nào (không thêm mục thừa)."""
    if not modules:
        return ""
    sections = "\n".join(_specialist_module_section(m, out_dir, study) for m in modules)
    return f"""
---

## PHẦN 8 — MÔ-ĐUN CHUYÊN BIỆT (phát hiện tín hiệu — cộng thêm, KHÔNG thay đổi thiết kế chính ở §1)

> Đề tài có tín hiệu cần {len(modules)} năng lực chuyên biệt ngoài khung thiết kế/SAP chuẩn ở trên.
> Đây là bổ sung PHƯƠNG PHÁP LUẬN — không thay cho §1–§7, chạy song song.

{sections}"""


# THÊM 2026-07-21 (vòng lặp kiểm tra-hoàn thiện vòng 4, phát hiện CRITICAL):
# bác sĩ pin design_code qua study_meta.json bằng bí danh tự nhiên (vd "qual"
# thay vì "qualitative") — trước bản vá, giá trị THÔ này được ghi thẳng vào
# internal_code, khiến MỌI so khớp chuỗi chính xác rải khắp run_g2/g4/g5/g6/
# g7/g8/g10_auto.py (RISK_PROFILES, DESIGN_CHECKLIST_MAP, N_NOT_APPLICABLE_
# DESIGNS, _WRONG_METHOD_DESIGNS, _SURVIVAL_CAPABLE_DESIGNS...) đều KHÔNG
# khớp, rơi vào nhánh mặc định sai thiết kế — đúng lớp bug CRITICAL vừa vá
# cho design_code="qualitative" ở G10, chỉ khác input trigger.
#
# CỐ Ý KHÔNG dùng skill_standards.canonical_design_code()/DESIGN_CODE_ALIASES:
# bảng đó phục vụ vocabulary RIÊNG của reporting_standards_for()/
# DISPLAY_ITEM_BY_DESIGN (vd "sr_ma" -> "systematic_review") — áp trực tiếp
# ở đây sẽ làm HỎNG mọi so khớp `internal_code == "sr_ma"` rải khắp các file
# run_g*_auto.py (vốn dùng "sr_ma" LÀM canon, không phải "systematic_review").
# Bảng dưới đây ánh xạ RIÊNG về đúng 8 mã canon mà pipeline G2-G10 dùng làm
# internal_code: rct, cohort, case_control, cross_sectional, diagnostic,
# sr_ma, prediction, qualitative.
_PIN_DESIGN_ALIASES = {
    "qual": "qualitative",
    "rct_parallel": "rct",
    "rct_crossover": "rct",
    "randomized": "rct",
    "sr": "sr_ma",
    "systematic_review": "sr_ma",
    "meta_analysis": "sr_ma",
    "metaanalysis": "sr_ma",
    "case_control_study": "case_control",
    "cross_sectional_descriptive": "cross_sectional",
    "prevalence": "cross_sectional",
    "prognostic": "prediction",
    "prediction_model": "prediction",
    "diagnostic_accuracy": "diagnostic",
}


# 8 mã canon DUY NHẤT mà pipeline G2-G10 dùng làm internal_code (khớp docstring
# dòng 379-381 phía dưới). "economic"/"prom_tool"/"prognostic_model" KHÔNG nằm
# trong tập này — đó là specialist_modules cộng thêm (run_g1_auto.py::
# detect_specialist_modules()), không bao giờ là design_code chính.
_CANONICAL_DESIGN_CODES = frozenset({
    "rct", "cohort", "case_control", "cross_sectional",
    "diagnostic", "sr_ma", "prediction", "qualitative",
})


def _canonicalize_pinned_design_code(raw: str) -> str:
    """Chuẩn hoá bí danh design_code do bác sĩ pin về đúng 8 mã canon dùng
    làm internal_code xuyên suốt G2-G10 (xem chú thích _PIN_DESIGN_ALIASES).

    SỬA 2026-07-24 (vòng lặp kiểm tra-hoàn thiện vòng 21, phát hiện HIGH):
    trước đây không validate — pin gõ sai/lạ (vd "economic", "mixed_methods",
    lỗi chính tả một mã hợp lệ) bị truyền NGUYÊN VĂN xuống pipeline, rơi vào
    else cuối của khối chọn SAP §4 trong generate_g1_artifact() (dòng ~939) —
    else đó chỉ viết cho "qualitative" nhưng KHÔNG có validate nên bất kỳ mã
    lạ nào cũng nhận nhầm nội dung SAP của qualitative (thematic analysis,
    bão hòa dữ liệu...) dù thiết kế thật là gì khác. Trả về "" (bỏ qua pin,
    dùng suy luận tự động) nếu không khớp bất kỳ mã canon nào, thay vì âm
    thầm truyền giá trị lạ.
    """
    # «case-control», «Cross sectional» ⇒ case_control / cross_sectional (gạch nối, khoảng trắng ⇒ gạch dưới) —
    # trước 04/10/2026 các cách viết này bị từ chối như mã lạ.
    # VÁ 04/10/2026 (soát từng cổng, G1-12): bảng bí danh DUY NHẤT ở skill_standards (g1_quality_gate dùng cùng
    # bảng) — hai bảng riêng từng lệch nhau. _PIN_DESIGN_ALIASES giữ làm bí danh bổ sung tương thích.
    key = re.sub(r"[\s\-]+", "_", raw.strip().lower())
    canonical = S.ma_thiet_ke_chuoi(key) or _PIN_DESIGN_ALIASES.get(key, key)
    if canonical not in _CANONICAL_DESIGN_CODES:
        print(f"  ⚠️  design_code pin '{raw}' không khớp bất kỳ mã canon nào "
              f"({sorted(_CANONICAL_DESIGN_CODES)}) — BỎ QUA pin, dùng suy luận "
              "tự động thay vì truyền giá trị lạ xuống pipeline.")
        return ""
    return canonical


def _read_pinned_design(out_dir) -> str:
    """Giá trị thiết kế đang ghim, đã chuẩn hoá — '' nếu không có.

    skill_standards.ghim_thiet_ke: G1.design của PI thắng design_code không nhãn PI khi hai ô lệch."""
    import json as _json
    from pathlib import Path as _Path
    p = _Path(out_dir) / "study_meta.json"
    if not p.exists():
        return ""
    try:
        meta = _json.loads(p.read_text(encoding="utf-8"))
    except (ValueError, OSError):
        return ""
    # Thẩm định #281: giá trị ghim lấy từ MỘT nguồn (skill_standards.ghim_thiet_ke) — G1.design của PI thắng
    # design_code cấp cao không nhãn PI khi hai ô lệch; chuỗi toàn khoảng trắng coi như trống.
    pin = S.ghim_thiet_ke(meta if isinstance(meta, dict) else {})[0]
    return _canonicalize_pinned_design_code(str(pin)) if pin else ""


def _raw_pinned_design(out_dir) -> str:
    """Giá trị thiết kế bác sĩ GHIM nguyên văn (chưa chuẩn hoá) — '' nếu không ghim.

    VÁ 04/10/2026 (soát từng cổng): `_read_pinned_design` trả '' khi bác sĩ ghim một thiết kế ngoài 8 mã chuỗi G0–G10 hỗ trợ
    (vd non_randomized, quality_improvement, case_report, mixed_methods) ⇒ G1 lặng lẽ dùng thiết kế SUY LUẬN thay cho lựa
    chọn TƯỜNG MINH của bác sĩ, chỉ một dòng in ra màn hình, checkpoint không ghi gì. Hàm này cho G1 ghi lại pin bị từ chối
    vào checkpoint để bộ chấm G1 CHẶN (G1-AUTO-02c) tới khi PI chọn lại có chủ ý."""
    import json as _json
    from pathlib import Path as _Path
    p = _Path(out_dir) / "study_meta.json"
    try:
        meta = _json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
    except (ValueError, OSError):
        return ""
    pin = S.ghim_thiet_ke(meta if isinstance(meta, dict) else {})[0]
    return str(pin).strip() if pin else ""


def _ghim_co_dau_nguoi(out_dir) -> bool:
    """Giá trị thiết kế đang ghim trong study_meta.json có DẤU NGƯỜI không (skill_standards.ghim_thiet_ke).

    15/11/2026 (thẩm định #277): `design_code` cấp cao đứng một mình — vd do run_g2_auto gieo ở đề tài cũ — KHÔNG phải
    quyết định của PI. Không đọc được tệp ⇒ False (không gỡ cờ mơ hồ — chiều an toàn)."""
    import json as _json
    from pathlib import Path as _Path
    p = _Path(out_dir) / "study_meta.json"
    try:
        meta = _json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
    except (ValueError, OSError):
        return False
    return S.ghim_thiet_ke(meta if isinstance(meta, dict) else {})[1]


def _ghi_chu_chuan_bao_cao(design: dict) -> str:
    """Dòng ghi chú dưới «Chuẩn báo cáo:» của A2: nguồn của chuẩn mở rộng + chuẩn CẦN PI QUYẾT (không gộp vào dòng
    khai báo — trục `chuan_bao_cao` chỉ đọc đúng dòng «Chuẩn báo cáo:»)."""
    dong = []
    for chuan, ly in (design.get("reporting_extensions_nguon") or {}).items():
        dong.append(f"> {chuan}: {ly}.")
    for x in design.get("reporting_extensions_can_xem") or []:
        dong.append(f"> ⚠ Cân nhắc {x.get('chuan')}: {x.get('ly_do')}.")
    return ("\n".join(dong) + "\n") if dong else ""


def _ap_chuan_bao_cao_de_tai(d: dict, code: str, meta: Optional[dict]) -> None:
    """Giai đoạn 4 «Thiết kế» (15/11/2026): nhãn theo mục tiêu (cắt ngang có mục tiêu phân tích ⇒ «có phân tích») và
    chuẩn báo cáo CỦA ĐỀ TÀI = chuẩn chính + mở rộng theo nguồn dữ liệu (CROSS/RECORD) — một nguồn sự thật
    skill_standards.chuan_bao_cao_de_tai; G2/G4/G10 đọc lại chuỗi này, không tự suy riêng.

    Thẩm định #281 (V4): dùng cho CẢ ghim có dấu lẫn ghim chưa có dấu — hai thứ này suy từ thiết kế + nội dung PI khai,
    không phụ thuộc chuyện ai ghim (trước đây nhánh chưa có dấu làm mất CROSS/RECORD PI khai và nhãn «có phân tích»)."""
    _g1m = (((meta or {}).get("gate_params") or {}).get("G1") or {}) if isinstance(meta, dict) else {}
    _g1m = _g1m if isinstance(_g1m, dict) else {}
    d["primary"] = S.nhan_thiet_ke_theo_muc_tieu(code, _g1m.get("objectives"), d["primary"])
    # 05/12/2026 (lượt trọn vòng 5): biến thể có nhãn riêng (ITS) ⇒ nhãn đó — G1 chép nhãn mã chuỗi «Đoàn hệ (Cohort)»
    # nên bản thảo G7, báo cáo G8, gói G9/G10 khai sai thiết kế (STROBE 4)
    import bien_the_thiet_ke as BTTK  # noqa: PLC0415

    d["primary"] = BTTK.nhan_thiet_ke(meta) or d["primary"]
    _cb = S.chuan_bao_cao_de_tai(code, _g1m)
    if _cb["chuoi"]:
        d["reporting_standard"] = _cb["chuoi"]
    d["reporting_extensions"] = list(_cb["mo_rong"])
    d["reporting_extensions_nguon"] = dict(_cb["nguon"])
    d["reporting_extensions_can_xem"] = [{"chuan": c, "ly_do": ly} for c, ly in _cb["can_xem"]]


def _apply_design_pin(design: dict, pinned: str, meta: Optional[dict] = None, *, co_dau_nguoi: bool = True) -> dict:
    """Ghi đè thiết kế bằng giá trị bác sĩ pin; giữ nguyên các trường khác.

    VÁ 04/10/2026 (soát từng cổng, G1-07): ghim SAU một lượt suy luận mơ hồ từng giữ nguyên cờ `ambiguous` và phần
    lý do suy luận cũ còn «[CẦN …]» ⇒ G1 không bao giờ PASS dù PI đã chốt. Ghim là quyết định TƯỜNG MINH: gỡ cờ mơ hồ,
    lý do lấy từ gate_params.G1.design_rationale của PI (không có thì chỉ ghi câu «do BÁC SĨ pin»).

    15/11/2026 (bác sĩ chọn «ghim cần dấu người», thẩm định #277): `co_dau_nguoi=False` khi giá trị ghim KHÔNG có dấu
    người (skill_standards.ghim_thiet_ke — vd `design_code` cấp cao do G2 gieo ở đề tài cũ). Khi đó vẫn dùng giá trị
    làm thiết kế ĐANG DÙNG (không đổi thiết kế của đề tài nào) nhưng KHÔNG gỡ cờ mơ hồ: trùng thiết kế suy luận ⇒ giữ
    cờ của suy luận; khác ⇒ bật cờ mơ hồ — PI xác nhận (gate_params.G1.design / design_confirmed) mới hết."""
    if not co_dau_nguoi:
        return _apply_ghim_chua_co_dau(design, pinned, meta)
    d = dict(design)
    d["ambiguous"] = False
    # 14/11/2026: từ khoá bị bỏ qua là chuyện của SUY LUẬN — PI đã ghim thì không còn ý nghĩa, không in/ghi nữa.
    d["tu_khoa_bi_bo_qua"] = []
    d["goi_y_tu_ten"] = None  # gợi ý yếu cũng vậy; `ngoai_chuoi` thì giữ — ghim không làm chuỗi phục vụ được loại đó
    d["internal_code"] = pinned
    d["primary"] = _DESIGN_LABEL.get(pinned, f"Thiết kế: {pinned}")
    try:
        import sys as _sys
        from pathlib import Path as _Path
        _sys.path.insert(0, str(_Path(__file__).resolve().parent))
        import skill_standards as _S
        standards = _S.reporting_standards_for(pinned)
        d["reporting_standard"] = standards["primary"]
        d["protocol_standard"] = standards["protocol"]
        _ap_chuan_bao_cao_de_tai(d, pinned, meta)
    except Exception:  # noqa: BLE001
        pass
    # SỬA 2026-07-24 (vòng lặp kiểm tra-hoàn thiện vòng 21, phát hiện HIGH):
    # trước đây chỉ ghi đè internal_code/primary/reporting_standard/rationale —
    # bias_controls và alternative_1/alternative_2 vẫn giữ NGUYÊN giá trị đã
    # tính từ suy luận tự động TRƯỚC KHI pin (dựa trên design cũ, có thể khác
    # hẳn design đã pin). Hệ quả thật: G0 suy "rct" (mặc định treatment) rồi
    # bác sĩ pin lại "diagnostic" → PHẦN 2 (bảng 7 sai lệch, đọc bias_controls)
    # và PHẦN 1 (2 dòng "thiết kế thay thế") vẫn hiển thị nguyên văn của RCT
    # (ngẫu nhiên hóa/làm mù...) — mâu thuẫn ngay trong CÙNG một artifact A2.
    # Tính lại bias_controls theo thiết kế MỚI; vô hiệu hoá bảng "thiết kế
    # thay thế" (dữ liệu đó gắn với suy luận tự động cũ, không còn ý nghĩa
    # sau khi bác sĩ đã CHỐT thiết kế bằng pin).
    d["bias_controls"] = BIAS_CONTROLS.get(pinned, BIAS_CONTROLS["cohort"])
    d["alternative_1"] = "[Đã pin bởi bác sĩ — không áp dụng bảng thiết kế thay thế tự động]"
    d["alternative_2"] = "[Đã pin bởi bác sĩ — không áp dụng bảng thiết kế thay thế tự động]"
    g1_meta = ((meta or {}).get("gate_params") or {}).get("G1") or {} if isinstance(meta, dict) else {}
    ly_do_pi = g1_meta.get("design_rationale") if isinstance(g1_meta, dict) else None
    d["rationale"] = ("Thiết kế do BÁC SĨ pin trong study_meta.json (quyết định thật, ưu tiên hơn suy luận tự "
                      "động)." + (f" Lý do của PI: {str(ly_do_pi).strip()}" if ly_do_pi and str(ly_do_pi).strip()
                                   else ""))
    return d


#: Nội dung alternative_1/2 khi thiết kế lấy từ ô ghim CHƯA có dấu PI (khác thiết kế máy suy).
_THAY_THE_GHIM_CHUA_DAU = ("[Thiết kế lấy từ study_meta.design_code, chưa có dấu PI — bảng thiết kế thay thế tự động "
                           "không áp dụng]")


def _apply_ghim_chua_co_dau(design: dict, pinned: str, meta: Optional[dict] = None) -> dict:
    """Dùng giá trị ghim CHƯA có dấu người làm thiết kế đang dùng, KHÔNG gỡ cờ mơ hồ (15/11/2026, thẩm định #277).

    Trùng thiết kế suy luận ⇒ giữ nguyên mọi trường của suy luận (kể cả cờ mơ hồ, từ khoá bị bỏ qua) — đây đúng là ca
    G2 từng gieo lại chính thiết kế G1 máy suy. Khác ⇒ đổi sang thiết kế ghim (để không đổi thiết kế của đề tài cũ),
    bật cờ mơ hồ và ghi lý do «[CẦN PI XÁC NHẬN]» ⇒ G1-AUTO-04/04b còn REVIEW tới khi PI xác nhận."""
    d = dict(design)
    d["ghim_chua_co_dau_pi"] = pinned
    suy = str(d.get("internal_code") or "")
    if pinned == suy:
        try:
            _ap_chuan_bao_cao_de_tai(d, pinned, meta)
        except Exception:  # noqa: BLE001
            pass
        return d
    d["ambiguous"] = True
    d["internal_code"] = pinned
    d["primary"] = _DESIGN_LABEL.get(pinned, f"Thiết kế: {pinned}")
    try:
        standards = S.reporting_standards_for(pinned)
        d["reporting_standard"] = standards["primary"]
        d["protocol_standard"] = standards["protocol"]
        _ap_chuan_bao_cao_de_tai(d, pinned, meta)
    except Exception:  # noqa: BLE001
        pass
    d["bias_controls"] = BIAS_CONTROLS.get(pinned, BIAS_CONTROLS["cohort"])
    d["alternative_1"] = _THAY_THE_GHIM_CHUA_DAU
    d["alternative_2"] = _THAY_THE_GHIM_CHUA_DAU
    d["rationale"] = (f"[CẦN PI XÁC NHẬN] Thiết kế «{pinned}» lấy từ study_meta.design_code nhưng chưa có dấu PI "
                      "(gate_params.G1.design, design_confirmed=true hoặc design_code_nguon=\"PI\"); máy suy "
                      f"«{suy or '—'}».")
    return d


# Bộ từ khóa khai báo thiết kế TƯỜNG MINH trong topic — DÙNG CHUNG giữa suy
# luận thiết kế (infer_study_design) và guardrail đối chiếu ngược
# (check_topic_design_consistency ở guardrail_check_g1), để 1 chỗ sửa không
# lệch pha với chỗ kia (đúng lớp bug case-control/harm đã xảy ra thật, sửa
# 2026-07-06 — 4/5 nhánh có keyword-detect, riêng "harm" ban đầu bị bỏ sót).
DESIGN_KEYWORD_HINTS = {
    # 23/12/2026: «phân tích gộp» (tên tiếng Việt của meta-analysis) từng không khớp nhóm nào.
    "sr": ["tổng quan", "systematic review", "meta-analysis", "tong quan", "phân tích gộp", "phan tich gop"],
    "diagnosis": ["chẩn đoán", "chan doan", "độ nhạy", "do nhay", "auc", "sensitivity"],
    # THÊM 2026-07-17 (round audit gate — tiếp nối hoàn thiện gate cho
    # "prediction"): TRƯỚC ĐÂY "prediction" (TRIPOD+AI) đã được nối xuyên suốt
    # G2-G9 (round trước) nhưng KHÔNG BAO GIỜ CHẠM TỚI ĐƯỢC từ phân loại tự
    # động — mọi đề tài "xây dựng mô hình tiên lượng" đều khớp từ khóa
    # "tiên lượng"/"prognosis" phía dưới và bị gán internal_code="cohort" (STROBE),
    # KHÔNG BAO GIỜ "prediction" (TRIPOD+AI). Cụm từ ở đây phải TƯỜNG MINH hơn
    # "tiên lượng" đơn lẻ (vốn cũng đúng cho câu hỏi tiên lượng 1 yếu tố nguy cơ
    # kiểu cohort/STROBE bình thường) — chỉ khớp khi đề tài NÊU RÕ Ý ĐỊNH XÂY
    # DỰNG/PHÁT TRIỂN MỘT MÔ HÌNH ĐA BIẾN, không phải mọi câu hỏi có chữ "tiên
    # lượng". Đặt TRƯỚC "prognosis" trong thứ tự kiểm tra bên dưới để thắng ưu
    # tiên khi cả 2 đều khớp (vd "mô hình tiên lượng" chứa cả "mô hình tiên
    # lượng" LẪN "tiên lượng").
    "prediction_model": [
        "mô hình tiên lượng", "mo hinh tien luong", "mô hình dự đoán", "mo hinh du doan",
        "mô hình dự báo", "mo hinh du bao", "xây dựng thang điểm", "xay dung thang diem",
        "phát triển thang điểm", "phat trien thang diem", "prediction model",
        "predictive model", "risk prediction model", "clinical prediction rule",
        "clinical prediction model", "nomogram", "risk calculator", "tripod",
    ],
    "prognosis": ["tiên lượng", "tien luong", "prognosis", "sống còn", "song con",
                  "tử vong", "tu vong"],
    # Chỉ khớp cụm từ TƯỜNG MINH khai báo thiết kế (không dùng "yếu tố nguy cơ"
    # đơn lẻ — cụm này quá chung, cũng xuất hiện ở nhiều đề tài cohort).
    "harm": ["bệnh-chứng", "bệnh chứng", "benh-chung", "benh chung",
             "case-control", "case control", "ca-chứng", "ca chứng",
             "nested case-control", "nested case control"],
    "descriptive": ["tỷ lệ", "tỉ lệ", "ty le", "ti le", "prevalence", "mô tả", "mo ta", "tần suất",
                    # Nghiên cứu dịch vụ y tế/khảo sát: hài lòng, khảo sát, thực
                    # trạng → cắt ngang mô tả (trước rơi vào nhánh evidence->cohort sai).
                    "hài lòng", "hai long", "satisfaction", "khảo sát", "khao sat",
                    "survey", "thực trạng", "thuc trang", "kiến thức thái độ",
                    "kap", "chất lượng dịch vụ", "chat luong dich vu"],
    # THÊM 2026-07-19 (audit vòng 3, D1 — NGHIÊM TRỌNG, cùng khuôn vá
    # "prediction_model" 2026-07-17): tái dùng ĐÚNG danh sách keyword định
    # tính ở SPECIALIST_MODULE_KEYWORDS["qualitative"] để 2 lớp phát hiện
    # (design chính + specialist module cộng thêm) nhất quán, một nguồn duy
    # nhất — sửa ở 1 nơi tự lan sang cả 2. Đặt TRƯỚC "descriptive" trong thứ
    # tự elif của infer_study_design() vì không đụng độ (không cụm nào ở đây
    # trùng "hài lòng/khảo sát/thực trạng/tỷ lệ" của descriptive).
    "qualitative": SPECIALIST_MODULE_KEYWORDS["qualitative"],
    # THÊM 14/11/2026 (giả lập đề tài RCT, khiếm khuyết K1): trước đây KHÔNG có nhóm nào nhận ra đề tài TỰ KHAI thử
    # nghiệm ngẫu nhiên — chủ đề «… lên TỶ LỆ kiểm soát huyết áp …: thử nghiệm lâm sàng ngẫu nhiên có đối chứng» khớp
    # «tỷ lệ» của nhóm "descriptive" và bị dựng thành cắt ngang (STROBE, N theo độ chính xác, SAP 12 mục). Chỉ dùng
    # CỤM khai thiết kế/phân bổ: KHÔNG dùng «ngẫu nhiên» trơn (trùng «chọn mẫu ngẫu nhiên» của khảo sát cắt ngang) hay
    # «trial» trơn (trùng «pilot/feasibility trial», tên thử nghiệm trong đề tài khác). Câu phủ định («không ngẫu
    # nhiên», «non-randomized», bán thực nghiệm, một nhánh…) bị loại ở _khop_nhom_tu_khoa — xem _RCT_PHU_DINH_RE.
    "rct":["thử nghiệm ngẫu nhiên", "thu nghiem ngau nhien", "thử nghiệm lâm sàng", "thu nghiem lam sang",
            "ngẫu nhiên có đối chứng", "ngau nhien co doi chung", "ngẫu nhiên có nhóm chứng",
            "ngau nhien co nhom chung", "phân bổ ngẫu nhiên", "phan bo ngau nhien", "phân nhóm ngẫu nhiên",
            "phan nhom ngau nhien", "ngẫu nhiên hóa", "ngẫu nhiên hoá", "ngau nhien hoa", "randomized",
            "randomised", "randomization", "randomisation", "rct", "clinical trial", "controlled trial"],
    # THÊM 15/11/2026 (giả lập 8 thiết kế — «Sử dụng PPI kéo dài và nguy cơ gãy xương…: nghiên cứu THUẦN TẬP hồi cứu»
    # bị máy đề xuất bệnh–chứng): bảng KHÔNG có nhóm nào nhận cụm khai thiết kế thuần tập/đoàn hệ, nên câu hỏi tác hại
    # luôn rơi vào nhánh "harm" ⇒ case_control dù tên đề tài tự khai thuần tập. Chỉ cụm khai THIẾT KẾ, không dùng
    # «theo dõi» trơn (trùng lịch theo dõi của RCT/cắt ngang).
    "cohort": ["thuần tập", "thuan tap", "đoàn hệ", "doan he", "cohort"],
}

# Cụm PHỦ ĐỊNH làm nhóm "rct" KHÔNG khớp dù chứa cụm của nhóm (vd «thử nghiệm lâm sàng KHÔNG ngẫu nhiên»,
# «non-randomized controlled trial» chứa «controlled trial»): thiết kế không ngẫu nhiên/bán thực nghiệm/một nhánh/
# ngẫu nhiên hoá Mendel nằm ngoài 8 mã chuỗi G0–G10 — để PI ghim/chọn agent chuyên trách, máy không tự dựng thành RCT.
# SỬA 14/11/2026 (thẩm định PR #246): bản đầu là danh sách CHUỖI LIỀN nên «không PHÂN BỔ ngẫu nhiên» (chữ chen giữa),
# «non-RCT», «một nhánh», «Mendelian randomization» lọt qua và bị dựng thành RCT không một tín hiệu. Nay là regex cho
# phép chữ chen giữa («không [được] [phân bổ/phân nhóm/chia nhóm/phân chia] ngẫu nhiên»), cả bản không dấu. «không
# [có] nhóm [đối] chứng / đối chứng» bắt buộc có «nhóm» hoặc «đối» — «không chứng [minh]» không phải phủ định thiết kế.
_RCT_PHU_DINH_RE = re.compile(r"(?<!\w)(?:" + "|".join([
    r"(?:không|chưa|phi)\s+(?:được\s+)?(?:(?:phân\s+bổ|phân\s+nhóm|chia\s+nhóm|phân\s+chia)\s+)?ngẫu\s+nhiên",
    r"(?:khong|chua|phi)\s+(?:duoc\s+)?(?:(?:phan\s+bo|phan\s+nhom|chia\s+nhom|phan\s+chia)\s+)?ngau\s+nhien",
    r"non[\s-]?randomi[sz]ed", r"not\s+randomi[sz]ed", r"non[\s-]?rcts?",
    r"quasi[\s-]?experiment\w*", r"bán\s+thực\s+nghiệm", r"ban\s+thuc\s+nghiem", r"giả\s+thực\s+nghiệm",
    r"gia\s+thuc\s+nghiem",
    r"single[\s-]?arm", r"one[\s-]?arm", r"một\s+nhánh", r"mot\s+nhanh", r"đơn\s+nhánh", r"don\s+nhanh",
    r"không\s+(?:có\s+)?(?:nhóm\s+(?:đối\s+)?chứng|đối\s+chứng)",
    r"khong\s+(?:co\s+)?(?:nhom\s+(?:doi\s+)?chung|doi\s+chung)", r"uncontrolled",
    r"mendelian\s+randomi[sz]ation", r"ngẫu\s+nhiên\s+ho[áa]\s+mendel", r"ngau\s+nhien\s+hoa\s+mendel",
]) + r")(?!\w)")

# Cụm CHUNG của nhóm "rct": nói «thử nghiệm» nhưng KHÔNG khai ngẫu nhiên hoá/phân bổ. Chỉ khớp những cụm này (không có
# cụm phân bổ, «rct», «randomi…» hay «ngẫu nhiên» trơn ngoài «chọn/lấy mẫu ngẫu nhiên») ⇒ vẫn chọn rct nhưng MƠ HỒ
# (G1-AUTO-04 REVIEW) — lĩnh vực đã nhiều RCT/SR vẫn bị giữ REVIEW như trước bản vá (thẩm định PR #246).
_RCT_CUM_CHUNG = frozenset({"thử nghiệm lâm sàng", "thu nghiem lam sang", "clinical trial", "controlled trial"})
_NGAU_NHIEN_TRON_RE = re.compile(r"(?<!\w)(?:ngẫu\s+nhiên|ngau\s+nhien)(?!\w)")
_CHON_MAU_NGAU_NHIEN_RE = re.compile(r"(?<!\w)(?:chọn|lấy|chon|lay)\s+(?:mẫu|mau)\s+(?:ngẫu\s+nhiên|ngau\s+nhien)"
                                     r"(?!\w)")

# question_type (từ khóa phát hiện) → internal_code KỲ VỌNG tương ứng, dùng
# cho guardrail đối chiếu ngược (không dùng để suy luận — suy luận vẫn qua
# infer_study_design, có logic chọn giữa case_control/cohort tùy ngữ cảnh).
_KEYWORD_TO_EXPECTED_INTERNAL = {
    "cohort": "cohort",
    "sr": "sr_ma",
    "diagnosis": "diagnostic",
    "prediction_model": "prediction",
    "prognosis": "cohort",
    "harm": "case_control",
    "descriptive": "cross_sectional",
    "qualitative": "qualitative",
    "rct": "rct",
}

# Thứ tự ƯU TIÊN khi nhiều nhóm cùng khớp (lý do từng vị trí: chú thích ở infer_study_design). "rct" là cụm KHAI
# THIẾT KẾ nên đứng TRƯỚC các nhóm CHỦ ĐỀ/KẾT CỤC (diagnosis/prognosis/descriptive — «tỷ lệ tử vong», «chiến lược
# chẩn đoán» là kết cục/đối tượng của thử nghiệm, không phải thiết kế), sau sr/qualitative/prediction_model (tổng
# quan CÁC thử nghiệm, định tính lồng trong thử nghiệm, mô hình dự đoán dựng từ dữ liệu thử nghiệm vẫn là thiết kế đó).
# 15/11/2026: "cohort" đứng SAU "harm" (bệnh–chứng lồng trong thuần tập là bệnh–chứng) và SAU "diagnosis"/
# "prediction_model" (nghiên cứu chẩn đoán/mô hình dự báo lấy mẫu kiểu thuần tập vẫn là thiết kế đó), TRƯỚC
# "descriptive" (tỷ lệ mắc mới trong thuần tập là thuần tập, không phải cắt ngang).
_THU_TU_NHOM_TU_KHOA = ("sr", "qualitative", "prediction_model", "rct", "diagnosis", "prognosis", "harm", "cohort",
                        "descriptive")

# Nhóm từ khoá KHAI THIẾT KẾ tường minh (khác nhóm chủ đề/kết cục diagnosis/prognosis/descriptive).
_NHOM_KHAI_THIET_KE = frozenset({"sr", "qualitative", "prediction_model", "rct", "harm", "cohort"})


def _rct_phu_dinh(topic_lower: str) -> bool:
    """Tên đề tài có cụm PHỦ ĐỊNH thiết kế ngẫu nhiên («không phân bổ ngẫu nhiên», «non-RCT», «một nhánh»…) không."""
    return bool(_RCT_PHU_DINH_RE.search(topic_lower))


def _khai_thiet_ke_khong_ngau_nhien(topic_lower: str) -> bool:
    """Tên đề tài nói tới thử nghiệm/ngẫu nhiên hoá NHƯNG phủ định nó (thử nghiệm không ngẫu nhiên, một nhánh, non-RCT,
    ngẫu nhiên hoá Mendel) — thiết kế ngoài 8 mã chuỗi G0–G10, máy không tự chọn được ⇒ đánh dấu MƠ HỒ.

    Cần CẢ cụm dương của nhóm "rct" lẫn cụm phủ định: «nghiên cứu cắt ngang không có nhóm chứng» không nói tới thử
    nghiệm nên không bị gắn cờ (thẩm định PR #246)."""
    return _rct_phu_dinh(topic_lower) and _kw_in(DESIGN_KEYWORD_HINTS["rct"], topic_lower)


def _rct_chi_cum_chung(topic_lower: str) -> bool:
    """Nhóm "rct" chỉ khớp nhờ cụm CHUNG («thử nghiệm lâm sàng», «clinical/controlled trial») — tên đề tài không khai
    ngẫu nhiên hoá/phân bổ (không cụm cụ thể, không «ngẫu nhiên» trơn ngoài «chọn/lấy mẫu ngẫu nhiên»)."""
    cu_the = [k for k in DESIGN_KEYWORD_HINTS["rct"] if k not in _RCT_CUM_CHUNG]
    if _kw_in(cu_the, topic_lower):
        return False
    return not _NGAU_NHIEN_TRON_RE.search(_CHON_MAU_NGAU_NHIEN_RE.sub(" ", topic_lower))


# 23/12/2026 (đo trên 60 tên đề tài thật): chữ «chẩn đoán» trong các cụm dưới đây nói về NGƯỜI BỆNH, quy trình khám chữa
# hay tên khoa, không khai nghiên cứu độ chính xác chẩn đoán — «đái tháo đường mới chẩn đoán» từng bị đề xuất STARD.
_CHAN_DOAN_KHONG_KHAI_RE = re.compile(
    r"(?<!\w)(?:(?:mới|được|đã|có|lần đầu|khoảng trễ|trễ|sau|sau khi|khi|trước|chậm|chậm trễ|muộn|trì hoãn)\s+(?:được\s+)?chẩn đoán"
    r"(?!\s+(?:bằng|của))|chẩn đoán\s+(?:và|,)\s*(?:điều trị|xử trí|phẫu thuật|can thiệp|quản lý)|"
    r"chẩn đoán hình ảnh|chẩn đoán muộn|(?:thách thức|khó khăn|sai sót|nhầm lẫn)\s+(?:trong|khi)\s+chẩn đoán)(?!\w)")
# «Ý nghĩa của NT-proBNP trong tiên lượng…» là giá trị của một chỉ số, không phải ý nghĩa trải nghiệm của định tính.
_Y_NGHIA_CHI_SO_RE = re.compile(
    r"(?<!\w)ý nghĩa\s+(?:(?:lâm sàng|tiên lượng|chẩn đoán|dự báo)(?!\w)|.{0,120}?(?<!\w)(?:trong|để)\s+(?:việc\s+)?"
    r"(?:chẩn đoán|tiên lượng|đánh giá|phân biệt|sàng lọc|theo dõi|phát hiện|dự báo|dự đoán)(?!\w))")
# «Khảo sát trải nghiệm người bệnh bằng bộ câu hỏi» là khảo sát định lượng.
_KHAO_SAT_DINH_LUONG_RE = re.compile(
    r"(?<!\w)(?:khảo sát|t[ỷỉ] lệ|mức độ|điểm|bộ câu hỏi|bảng câu hỏi|thang đo|yếu tố liên quan)(?!\w)")
_DINH_TINH_CHUNG = frozenset({"trải nghiệm", "ý nghĩa", "rào cản"})


def _khop_nhom_tu_khoa(nhom: str, topic_lower: str) -> bool:
    """Tên đề tài (đã lower) có khớp nhóm từ khoá `nhom` không.

    Nhóm "rct" bị loại khi có cụm phủ định; "sr" không tính báo cáo ca kèm tổng quan y văn; "diagnosis" không tính chữ «chẩn đoán» nói về người bệnh/quy trình;
    "qualitative" không tính «ý nghĩa của <chỉ số> trong tiên lượng/chẩn đoán» và khảo sát định lượng về trải nghiệm."""
    if nhom == "rct" and _rct_phu_dinh(topic_lower):
        return False
    if nhom == "sr" and TTD.la_bao_cao_ca(topic_lower):
        return False
    if nhom == "diagnosis":
        topic_lower = _CHAN_DOAN_KHONG_KHAI_RE.sub(" ", unicodedata.normalize("NFC", topic_lower))
    elif nhom == "qualitative":
        topic_lower = _Y_NGHIA_CHI_SO_RE.sub(" ", unicodedata.normalize("NFC", topic_lower))
        cu_the = [k for k in DESIGN_KEYWORD_HINTS[nhom] if k not in _DINH_TINH_CHUNG]
        if _KHAO_SAT_DINH_LUONG_RE.search(topic_lower) and not _kw_in(cu_the, topic_lower):
            return False
    return _kw_in(DESIGN_KEYWORD_HINTS[nhom], topic_lower)


def _tu_khoa_duoc_tinh_chinh(qt_da_chot: str, nhom: str) -> bool:
    """Nhóm từ khoá tên đề tài có được TINH CHỈNH thiết kế khi PI đã chốt loại câu hỏi `qt_da_chot` không.

    14/11/2026 (K1): thứ tự ưu tiên là thiết kế PI ghim > loại câu hỏi PI đã chốt ở G0 > từ khoá tên đề tài. Khi đã
    chốt, từ khoá chỉ được chọn thiết kế NẰM TRONG nhóm thiết kế hợp với loại câu hỏi đó (cùng bảng G1-AUTO-02d), và
    câu hỏi CAN THIỆP có so sánh («treatment») chỉ nhận cụm KHAI THIẾT KẾ (RCT, tổng quan, bệnh-chứng) — cụm chủ
    đề/kết cục («tỷ lệ», «tử vong», «chẩn đoán») không bao giờ đổi được thiết kế của câu hỏi can thiệp.

    `qt_da_chot` là loại câu hỏi ĐỐI CHIẾU — đúng loại bộ chấm G1-AUTO-02d dùng (G0 đã chuẩn hoá, vd «prediction_model»,
    KHÔNG phải «prognosis» mà main() hạ xuống để dựng nội dung — thẩm định PR #246). Loại câu hỏi không có bảng (vd
    «sr») ⇒ chỉ nhóm TRÙNG chính loại đó được áp (sr→sr_ma, không đổi gì); nhóm khác bị bỏ qua, giữ lựa chọn PI."""
    qt = S.chuan_hoa_question_type(qt_da_chot) or qt_da_chot
    hop_le = G1Q.thiet_ke_hop_le_theo_cau_hoi(qt)
    if not hop_le:
        return nhom == qt
    if _KEYWORD_TO_EXPECTED_INTERNAL.get(nhom) not in hop_le:
        return False
    if qt == "treatment" and nhom not in _NHOM_KHAI_THIET_KE:
        return False
    return True


def _ly_do_bo_qua_tu_khoa(qt_da_chot: str, nhom: str) -> str:
    """Câu ghi vào `tu_khoa_bi_bo_qua` cho nhóm từ khoá không được áp vì PI đã chốt loại câu hỏi.

    Chỉ viện dẫn G1-AUTO-02d khi loại câu hỏi CÓ bảng thiết kế hợp lệ (bộ chấm thật sự đối chiếu); loại không có bảng
    (vd «sr») thì nói đúng lý do — tránh cảnh báo giả «trái … (G1-AUTO-02d)» trên mọi đề tài SR (thẩm định PR #246)."""
    qt = S.chuan_hoa_question_type(qt_da_chot) or qt_da_chot
    dau = f"Tên đề tài có từ khoá gợi ý thiết kế «{_KEYWORD_TO_EXPECTED_INTERNAL[nhom]}» (nhóm {nhom}) — KHÔNG dùng để suy"
    cuoi = "Muốn thiết kế khác thì PI sửa question_type ở G0 hoặc ghim gate_params.G1.design."
    if G1Q.thiet_ke_hop_le_theo_cau_hoi(qt):
        return f"{dau} thiết kế vì trái loại câu hỏi PI đã chốt «{qt}» (G1-AUTO-02d). {cuoi}"
    return (f"{dau} thiết kế: loại câu hỏi PI đã chốt «{qt}» quyết định thiết kế, từ khoá tên đề tài không đổi được. "
            f"{cuoi}")


def check_topic_design_consistency(topic: str, chosen_internal_code: str) -> list:
    """
    Đối chiếu từ khóa thiết kế TƯỜNG MINH trong tên đề tài với design_code đã
    chọn CUỐI CÙNG (sau mọi override/pin) — bắt các ca thiết kế bị suy nhầm dù
    topic đã khai rõ, ngay cả khi nguyên nhân không phải thiếu keyword-detect
    (vd bác sĩ pin sai tay, hoặc future bug tương tự). Trả về list cảnh báo
    (KHÔNG phải lỗi cứng — bác sĩ có thể có lý do chính đáng chọn khác, guardrail
    chỉ nhắc xác nhận, không tự chặn). Thêm 2026-07-06 sau kiểm định đối kháng
    vòng 2 (khuyến nghị độc lập từ 2 cụm kiểm toán khác nhau).
    """
    topic_lower = topic.lower()
    warns = []
    # SỬA 2026-07-17: "prediction_model" (mô hình tiên lượng đa biến) LUÔN chứa
    # cả từ khóa "prognosis" đơn lẻ (vd "mô hình tiên lượng" khớp cả "tiên
    # lượng") — nếu không loại trừ, mọi đề tài "prediction" hợp lệ vẫn bị cảnh
    # báo giả "topic gợi ý cohort" (từ nhánh prognosis) dù đã chọn ĐÚNG. Khi
    # prediction_model khớp, bỏ qua kiểm tra prognosis (bị bao hàm/thay thế).
    # SỬA 2026-07-24 (vòng lặp vòng 21, đồng bộ với đảo thứ tự elif ở
    # infer_study_design()): DESIGN_KEYWORD_HINTS["diagnosis"] chứa "auc"/
    # "sensitivity" — cũng thường khớp cùng lúc với đề tài prediction model
    # (vd "AUC của mô hình dự đoán..."). Bỏ qua luôn "diagnosis" cùng lý do.
    _skip_qtypes = {"prognosis", "diagnosis"} if _kw_in(DESIGN_KEYWORD_HINTS["prediction_model"], topic_lower) else set()
    # 14/11/2026 (K11): đề tài TỰ KHAI thử nghiệm ngẫu nhiên thì «tỷ lệ kiểm soát», «tử vong», «chiến lược chẩn đoán»
    # là KẾT CỤC/đối tượng của thử nghiệm — cảnh báo «gợi ý cross_sectional/cohort/diagnostic» khi đã chọn đúng RCT là
    # cảnh báo sai chiều (giả lập 14/11: ghim rct vẫn in «gợi ý 'cross_sectional'»). Nhóm khai thiết kế khác (harm,
    # sr…) vẫn đối chiếu — RCT kèm «bệnh-chứng» là mâu thuẫn thật.
    if _khop_nhom_tu_khoa("rct", topic_lower):
        _skip_qtypes |= {"descriptive", "prognosis", "diagnosis"}
    # 15/11/2026: nghiên cứu chẩn đoán, mô hình dự báo và tổng quan (các nghiên cứu thuần tập) thường nêu «thuần tập»
    # như KHUNG LẤY MẪU/loại nghiên cứu được tổng hợp — không phải mâu thuẫn thiết kế.
    if chosen_internal_code in ("diagnostic", "prediction", "sr_ma"):
        _skip_qtypes |= {"cohort"}
    for qtype in DESIGN_KEYWORD_HINTS:
        if qtype in _skip_qtypes:
            continue
        if _khop_nhom_tu_khoa(qtype, topic_lower):
            expected = _KEYWORD_TO_EXPECTED_INTERNAL[qtype]
            if chosen_internal_code != expected:
                warns.append(
                    f"R6 ⚠️ Tên đề tài có từ khóa gợi ý thiết kế '{expected}' nhưng "
                    f"design_code đã chọn là '{chosen_internal_code}' — bác sĩ xác nhận "
                    "đây đúng ý định, hay cần pin lại qua gate_params.G1.design."
                )
    # THÊM 14/11/2026 (thẩm định PR #246): đề tài khai thử nghiệm KHÔNG ngẫu nhiên/một nhánh/non-RCT/ngẫu nhiên hoá
    # Mendel thì không mã nào trong 8 mã khớp đúng — trước, R6 im lặng (nhóm rct khớp và trùng thiết kế đã chọn).
    if _khai_thiet_ke_khong_ngau_nhien(topic_lower):
        warns.append(
            "R6 ⚠️ Tên đề tài khai thiết kế KHÔNG ngẫu nhiên/một nhánh/không nhóm chứng/ngẫu nhiên hoá Mendel nhưng "
            f"design_code đã chọn là '{chosen_internal_code}' (ngoài 8 mã chuỗi G0–G10 không có mã khớp) — bác sĩ "
            "xác nhận đây đúng ý định, hay cần pin lại qua gate_params.G1.design."
        )
    # 23/12/2026: loại hình ngoài chuỗi vẫn nhắc cả khi PI đã ghim một trong 8 mã.
    ngoai = TTD.ngoai_chuoi(topic)
    if ngoai:
        warns.append(f"R6 {TTD.cau_ngoai_chuoi(ngoai)}")
    return warns


def infer_study_design(question_type: str, gaps: dict, topic: str, loai_cau_hoi_da_chot: bool = False,
                       loai_cau_hoi_doi_chieu: Optional[str] = None) -> dict:
    """
    Suy luận loại thiết kế từ câu hỏi + bức tranh evidence từ G0.
    Trả về: dict với primary, alternatives, rationale, internal_code, reporting

    `loai_cau_hoi_da_chot=True` khi `question_type` là lựa chọn TƯỜNG MINH (PI chốt ở gate_params.G0, hoặc
    --question-type): từ khoá tên đề tài khi đó chỉ được tinh chỉnh thiết kế trong nhóm hợp với loại câu hỏi
    (_tu_khoa_duoc_tinh_chinh); nhóm bị bỏ qua ghi vào `tu_khoa_bi_bo_qua` để in/ghi checkpoint. Mặc định False
    (loại câu hỏi chỉ là mặc định «treatment»): từ khoá khớp đầu tiên theo _THU_TU_NHOM_TU_KHOA đổi loại câu hỏi —
    như trước, trừ nhóm "rct" mới đứng trước diagnosis/prognosis/harm/descriptive (chủ ý, xem test chốt hành vi chưa
    chốt). `loai_cau_hoi_doi_chieu`: loại câu hỏi G0 đã chuẩn hoá mà G1-AUTO-02d đối chiếu, khi khác `question_type`
    dựng nội dung (G0 «prediction_model» ⇒ main() dựng theo «prognosis»); vắng ⇒ dùng `question_type`.
    """
    n_sr  = gaps.get("n_sr", 0)
    n_rct = gaps.get("n_rct", 0)
    topic_lower = topic.lower()
    qt_da_chot = loai_cau_hoi_doi_chieu or question_type
    tu_khoa_bi_bo_qua = []
    # THÊM 2026-07-08: nhánh bão hòa RCT+SR dưới đây gán internal_code="cohort"
    # làm PLACEHOLDER TẠM (bác sĩ CHƯA xác nhận khoảng trống thật) — nhưng
    # run_g3_auto.py vẫn đọc thẳng "cohort" này và tính N THẬT, không có cờ
    # nào phân biệt với "cohort" đã bác sĩ xác nhận thật. Cờ `ambiguous` lan
    # xuống G3/G10 để buộc cảnh báo NGAY cạnh giá trị N (khoảng trống liêm
    # chính phát hiện qua kiểm định đối kháng, 2026-07-08).
    ambiguous = False

    # ── Phát hiện từ khóa thiết kế tường minh trong topic ──
    # SỬA 2026-07-17: kiểm "prediction_model" TRƯỚC "prognosis" — cụm như "mô
    # hình tiên lượng" khớp CẢ HAI, nhưng đây là đề tài xây mô hình đa biến
    # (TRIPOD+AI), không phải câu hỏi tiên lượng 1 yếu tố nguy cơ (cohort/STROBE
    # thường). Nếu để "prognosis" thắng trước (thứ tự cũ), mọi đề tài prediction
    # model đều bị phân loại nhầm thành "cohort" — không bao giờ chạm được vào
    # nhánh TRIPOD+AI đã nối xuyên G2-G9 (xem infer_study_design elif dưới).
    # Thứ tự áp dụng: _THU_TU_NHOM_TU_KHOA — «sr» đứng ĐẦU.
    # THÊM 2026-07-19 (audit vòng 3, D1 — NGHIÊM TRỌNG): kiểm "qualitative"
    # NGAY SAU "sr" — trước bản vá này, đề tài định tính rơi thẳng vào nhánh
    # else "descriptive" hoặc mặc định "treatment"→"rct", SAI phương pháp
    # luận (không power/effect size). Đặt SỚM (trước diagnosis/prognosis) vì
    # marker "trải nghiệm/ý nghĩa/rào cản" là dấu hiệu PARADIGM/PHƯƠNG PHÁP
    # LUẬN — đặc hiệu hơn và phải THẮNG marker DOMAIN/TOPIC như "chẩn đoán"/
    # "tiên lượng" (vd "Ý nghĩa của chẩn đoán ung thư..." là câu hỏi định
    # tính dù chứa chữ "chẩn đoán" — đã xác nhận qua ca thật khi kiểm chứng
    # bản vá, "diagnosis" từng nuốt mất câu này khi đặt "qualitative" sau).
    # SỬA 2026-07-24 (vòng lặp kiểm tra-hoàn thiện vòng 21, phát hiện MEDIUM):
    # "prediction_model" kiểm TRƯỚC "diagnosis" (đảo thứ tự cũ) — DESIGN_KEYWORD_
    # HINTS["diagnosis"] chứa "auc"/"sensitivity" (dòng ~447), thuật ngữ chỉ-số-
    # hiệu-năng dùng CHUNG cho cả nghiên cứu chẩn đoán LẪN mô hình tiên lượng
    # (vd "mô hình dự đoán tái nhập viện: độ nhạy, AUC..."). Nếu "diagnosis"
    # thắng trước, đề tài prediction model đó bị gán nhầm internal="diagnostic"
    # (STARD, Se/Sp/PPV/NPV) thay vì "prediction" (TRIPOD+AI, EPV/overfitting) —
    # cùng lớp lỗi đã vá cho xung đột prediction_model/prognosis 2026-07-17.
    # Cụm "mô hình dự đoán/tiên lượng/nomogram" (đặc hiệu ý định thiết kế) phải
    # thắng thuật ngữ chỉ-số-hiệu-năng chung (AUC/sensitivity).
    # THÊM 14/11/2026 (K1): "rct" ngay sau "prediction_model", TRƯỚC diagnosis/prognosis/harm/descriptive — xem
    # _THU_TU_NHOM_TU_KHOA. Đặt sau sr/qualitative/prediction_model vì «tổng quan các thử nghiệm ngẫu nhiên», định tính
    # lồng trong thử nghiệm, mô hình dự đoán dựng từ dữ liệu thử nghiệm vẫn thuộc thiết kế đó.
    # VÁ 14/11/2026 (K1, giả lập đề tài RCT): loại câu hỏi PI ĐÃ CHỐT ở G0 («treatment», PICO có can thiệp + so sánh)
    # từng bị chữ «tỷ lệ» trong «tỷ lệ kiểm soát huyết áp» đổi thành "descriptive" ⇒ cắt ngang. Khi đã chốt, từ khoá
    # chỉ tinh chỉnh trong nhóm thiết kế hợp với loại câu hỏi (_tu_khoa_duoc_tinh_chinh); nhóm trái bị BỎ QUA và ghi
    # lại — không bao giờ ghi đè lựa chọn của PI. Chưa chốt ⇒ nhóm khớp đầu tiên thắng như cũ.
    nhom_khop = [nhom for nhom in _THU_TU_NHOM_TU_KHOA if _khop_nhom_tu_khoa(nhom, topic_lower)]
    nhom_ap_dung = None
    for nhom in nhom_khop:
        if not loai_cau_hoi_da_chot or _tu_khoa_duoc_tinh_chinh(qt_da_chot, nhom):
            nhom_ap_dung = nhom
            break
        tu_khoa_bi_bo_qua.append(_ly_do_bo_qua_tu_khoa(qt_da_chot, nhom))
    # 23/12/2026: tên không khai thiết kế và loại câu hỏi mới là mặc định «treatment» ⇒ lớp gợi ý YẾU theo kiểu đặt tên
    # (goi_y_thiet_ke). Luôn kèm cờ mơ hồ — không bao giờ thay lựa chọn của PI.
    yeu = None
    if nhom_ap_dung is None and not loai_cau_hoi_da_chot and question_type == "treatment":
        yeu = TTD.goi_y(topic)
        if yeu:
            question_type = str(yeu["question_type"])
    khai_rct = nhom_ap_dung == "rct"
    # 15/11/2026: nhóm "cohort" là cụm khai THIẾT KẾ, không phải loại câu hỏi — giữ nguyên loại câu hỏi (PI chốt hoặc
    # mặc định), vì `resolved_question_type` đi tiếp vào checkpoint và G1-AUTO-02d đối chiếu nó với thiết kế.
    khai_cohort = nhom_ap_dung == "cohort"
    if nhom_ap_dung and not khai_cohort:
        question_type = "treatment" if khai_rct else nhom_ap_dung

    if khai_cohort:
        hoi_cuu = _kw_in(["hồi cứu", "hoi cuu", "retrospective"], topic_lower)
        primary = "Cohort Hồi cứu (Retrospective Cohort)" if hoi_cuu else "Cohort Tiến cứu (Prospective Cohort)"
        internal = "cohort"
        alt1 = "Case-control (nếu kết cục hiếm hoặc cần đánh giá nhiều phơi nhiễm)"
        alt2 = ("Cohort tiến cứu (đo phơi nhiễm và kết cục chuẩn hoá, ít sai lệch thông tin hơn)" if hoi_cuu
                else "Cohort hồi cứu (nếu hồ sơ sẵn có đủ chất lượng)")
        rationale = ("Tên đề tài khai TƯỜNG MINH thiết kế thuần tập/đoàn hệ → cohort"
                     + (" hồi cứu từ dữ liệu có sẵn" if hoi_cuu else "") + ": theo dõi nhóm có và không phơi nhiễm "
                     "đến kết cục; báo cáo theo STROBE. PI ghim study_meta.design_code nếu ý định khác.")
    elif question_type == "treatment":
        if khai_rct and _rct_chi_cum_chung(topic_lower):
            # SỬA 14/11/2026 (thẩm định PR #246): chỉ có cụm CHUNG «thử nghiệm lâm sàng/clinical trial» — tên đề tài
            # KHÔNG khai ngẫu nhiên hoá (có thể là thử nghiệm không ngẫu nhiên/một nhánh). Vẫn đề xuất RCT (đúng nhóm
            # thiết kế của câu hỏi can thiệp) nhưng MƠ HỒ ⇒ G1-AUTO-04 REVIEW, PI xác nhận/ghim; không gỡ cờ mơ hồ mà
            # nhánh «lĩnh vực đã bão hoà RCT/SR» trước bản vá vẫn bật.
            primary = "RCT Song song (Randomized Controlled Trial) — ⚠️ CẦN PI XÁC NHẬN NGẪU NHIÊN HOÁ"
            internal = "rct"
            ambiguous = True
            alt1 = "Thử nghiệm không ngẫu nhiên/một nhánh (ngoài 8 mã chuỗi G0–G10 — PI ghim, chọn agent chuyên trách)"
            alt2 = "Cohort tiến cứu (nếu RCT không khả thi về đạo đức/nguồn lực)"
            rationale = ("Tên đề tài nói «thử nghiệm lâm sàng» nhưng KHÔNG khai ngẫu nhiên hoá/phân bổ — máy đề xuất RCT "
                         "song song và đánh dấu MƠ HỒ: PI xác nhận có ngẫu nhiên hoá rồi ghim gate_params.G1.design. "
                         f"Nền bằng chứng G0: {n_sr} SR/MA, {n_rct} RCT.")
        elif khai_rct:
            # 14/11/2026 (K1): tên đề tài TỰ KHAI thử nghiệm ngẫu nhiên ⇒ RCT là ý định thiết kế tường minh (như
            # «bệnh-chứng» ⇒ case_control), không suy lại theo số SR/RCT của G0. Lĩnh vực đã nhiều RCT/SR thì phần
            # PI phải làm là biện minh tính mới, không phải để máy hạ thiết kế.
            primary = "RCT Song song (Randomized Controlled Trial)"
            internal = "rct"
            alt1 = "Cohort tiến cứu (nếu RCT không khả thi về đạo đức/nguồn lực)"
            alt2 = "RCT cụm / RCT thực dụng (nếu can thiệp triển khai ở cấp cơ sở/nhóm hoặc trong thực hành thường quy)"
            rationale = ("Tên đề tài khai TƯỜNG MINH thiết kế thử nghiệm ngẫu nhiên có đối chứng → RCT song song. "
                         f"Nền bằng chứng G0: {n_sr} SR/MA, {n_rct} RCT"
                         + (" — lĩnh vực đã có RCT/SR: PI biện minh tính mới (quần thể/can thiệp/bối cảnh/kết cục) "
                            "trước khi khoá thiết kế." if (n_sr or n_rct) else ".")
                         + " Ngẫu nhiên hóa kiểm soát confounders đã biết và chưa biết.")
        elif n_rct == 0 and n_sr == 0:
            primary = "RCT Song song (Randomized Controlled Trial)"
            internal = "rct"
            alt1 = "Cohort tiến cứu (nếu RCT không khả thi về đạo đức/nguồn lực)"
            alt2 = "Pilot study / Feasibility trial (nếu chưa có dữ liệu nền)"
            rationale = ("Không có RCT nào trên topic này → khoảng trống lớn. "
                         "RCT song song cung cấp bằng chứng nhân quả mạnh nhất "
                         "(Level I evidence). Ngẫu nhiên hóa kiểm soát confounders đã biết và chưa biết.")
        elif n_rct >= 2 and n_sr == 0:
            primary = "Systematic Review / Meta-analysis (tổng hợp các RCT hiện có)"
            internal = "sr_ma"
            alt1 = "RCT mới với quần thể đặc thù (Việt Nam/châu Á/nhóm chưa được nghiên cứu)"
            alt2 = "Individual Patient Data (IPD) meta-analysis"
            rationale = (f"Có {n_rct} RCT nhưng chưa có SR/MA → cơ hội tổng hợp định lượng. "
                         "SR/MA cung cấp ước lượng pooled effect chính xác hơn mỗi RCT đơn lẻ.")
        elif n_sr >= 1 and n_rct >= 3:
            # SỬA: trước đây bất kỳ n_sr>=1 đều bị ép ra "Cohort" làm primary,
            # kể cả khi chủ đề đã bão hòa RCT (vd statin dự phòng tim mạch có
            # 15 RCT + 15 SR) — một quyết định sai vì lĩnh vực đã có bằng chứng
            # nhân quả mạnh, không cần thêm cohort quan sát. Khi CẢ n_sr>=1 VÀ
            # n_rct>=3 (lĩnh vực bão hòa cả RCT lẫn tổng hợp), không tự chọn
            # 1 thiết kế duy nhất — liệt kê 3 khả năng theo loại khoảng trống
            # và buộc bác sĩ xác nhận khoảng trống thật trước khi khóa thiết kế.
            gaps_text = " ".join(str(g) for g in gaps.get("research_gaps", [])).lower()
            population_specific = any(
                k in gaps_text for k in
                ["việt nam", "viet nam", "châu á", "chau a", "asian", "vietnamese",
                 "quần thể đặc thù", "dân tộc", "khu vực"]
            )
            primary = ("⚠️ CẦN BÁC SĨ XÁC NHẬN KHOẢNG TRỐNG TRƯỚC KHI CHỌN THIẾT KẾ "
                       "(lĩnh vực đã bão hòa cả RCT lẫn SR/MA)")
            internal = "cohort"  # placeholder tạm, KHÔNG dùng để tính cỡ mẫu/CRF trước khi bác sĩ xác nhận
            ambiguous = True
            alt1 = ("Nếu khoảng trống là QUẦN THỂ ĐẶC THÙ (VN/châu Á/dân tộc — "
                    f"{'phát hiện dấu hiệu này trong ghi chú G0' if population_specific else 'CHƯA thấy dấu hiệu này trong ghi chú G0, cần bác sĩ xác nhận'}"
                    "): Cohort tiến cứu quần thể đặc thù (pragmatic)")
            alt2 = ("Nếu khoảng trống là SR/MA CŨ hoặc CHƯA cập nhật RCT mới nhất: "
                    "Systematic Review/Meta-analysis cập nhật (updated SR/MA)")
            rationale = (
                f"Chủ đề có {n_sr} SR/MA VÀ {n_rct} RCT — bằng chứng nhân quả (Level I) đã "
                "khá đầy đủ. KHÔNG tự động chọn Cohort chỉ vì có SR/MA, vì lĩnh vực bão hòa "
                "RCT thường không cần thêm quan sát mà cần: (1) SR/MA cập nhật nếu bằng chứng "
                "cũ, (2) RCT nhắm đúng phân nhóm/khoảng trống cụ thể chưa được nghiên cứu, "
                "hoặc (3) Cohort/pragmatic CHỈ khi khoảng trống thật sự là external validity "
                "ở quần thể đặc thù (không phải hiệu quả điều trị nói chung). "
                f"{'G0 gợi ý khoảng trống quần thể đặc thù — cohort có thể phù hợp.' if population_specific else 'G0 KHÔNG nêu rõ khoảng trống quần thể đặc thù — bác sĩ cần xác nhận trước khi chọn.'} "
                "[CẦN BÁC SĨ ĐỌC LẠI research_gaps G0 VÀ CHỌN 1 TRONG 3 HƯỚNG TRÊN]"
            )
        elif n_sr >= 1:
            primary = "Cohort tiến cứu (quần thể đặc thù / pragmatic)"
            internal = "cohort"
            alt1 = "Nghiên cứu phân tích dưới nhóm (subgroup) từ RCT/cohort đã có"
            alt2 = "Nested case-control (nếu kết cục hiếm)"
            rationale = (f"Chủ đề đã có {n_sr} SR/MA nhưng ít RCT gốc ({n_rct}) → bằng chứng "
                         "nhân quả còn mỏng, cần biện minh rõ tính mới. Cohort tiến cứu tại "
                         "Việt Nam/quần thể đặc thù có thể lấp khoảng trống về tính ngoại suy "
                         "(external validity) của evidence hiện có.")
        else:
            primary = "RCT Song song hoặc Cohort tiến cứu"
            internal = "rct"
            alt1 = "Pilot/Feasibility study"
            alt2 = "Registry study"
            rationale = "Cần xem xét khả thi (F trong FINER) trước khi chọn thiết kế cuối."

    elif question_type == "sr":
        primary = "Systematic Review / Meta-analysis"
        internal = "sr_ma"
        alt1 = "Scoping Review (nếu câu hỏi rộng, exploratory)"
        alt2 = "Rapid Review (nếu deadline cấp thiết)"
        rationale = "Câu hỏi yêu cầu tổng hợp toàn bộ bằng chứng hiện có. Báo cáo theo PRISMA 2020."

    elif question_type == "diagnosis":
        primary = "Nghiên cứu Cắt ngang (Độ chính xác chẩn đoán)"
        internal = "diagnostic"
        alt1 = "Cohort tiến cứu (nếu cần theo dõi tiến triển bệnh)"
        alt2 = "RCT chẩn đoán (nếu so sánh chiến lược kiểm tra)"
        rationale = ("Câu hỏi chẩn đoán: cần so index test với reference standard. "
                     "Cắt ngang với blinded verification là thiết kế chuẩn. Báo cáo: STARD 2015.")

    elif question_type == "prediction_model":
        # THÊM 2026-07-17 (round audit gate — tiếp nối hoàn thiện gate cho
        # "prediction"): tách khỏi nhánh "prognosis" phía dưới — câu hỏi XÂY
        # DỰNG/PHÁT TRIỂN một mô hình tiên lượng ĐA BIẾN (dùng để dự đoán nguy
        # cơ/kết cục cho từng cá nhân) khác về bản chất với câu hỏi tiên lượng
        # ĐƠN YẾU TỐ (vd "hút thuốc có tiên lượng tử vong không" — vẫn là
        # cohort/STROBE bình thường, ở nhánh "prognosis"). Trước khi có nhánh
        # này, MỌI đề tài prediction model đều rơi vào "prognosis" → internal=
        # "cohort" → không bao giờ chạm được nhánh TRIPOD+AI đã nối xuyên G2-G9.
        primary = "Nghiên cứu Phát triển/Đánh giá Mô hình Tiên lượng (Prediction Model)"
        internal = "prediction"
        alt1 = "Cohort tiến cứu đơn thuần (nếu chỉ khảo sát 1-2 yếu tố nguy cơ, không xây mô hình đa biến)"
        alt2 = "External validation study (nếu mô hình đã có sẵn, chỉ kiểm định lại ở quần thể mới)"
        rationale = ("Câu hỏi xây dựng/đánh giá mô hình dự đoán đa biến: cần phân biệt rõ "
                     "giai đoạn PHÁT TRIỂN (development) và ĐÁNH GIÁ (validation nội bộ/ngoại "
                     "bộ). Chuẩn báo cáo: TRIPOD+AI 2024 (Collins GS et al., BMJ "
                     "2024;385:e078378) — thay thế hoàn toàn TRIPOD 2015, áp dụng cho cả mô "
                     "hình hồi quy lẫn AI/ML.")

    elif question_type == "prognosis":
        primary = "Cohort Tiến cứu (Prospective Cohort)"
        internal = "cohort"
        alt1 = "Cohort Hồi cứu (nếu có dữ liệu hồ sơ bệnh án đủ chất lượng)"
        alt2 = "Registry / Database study"
        rationale = ("Câu hỏi tiên lượng: cần theo dõi kết cục theo thời gian. "
                     "Cohort tiến cứu hạn chế recall bias; hồi cứu nhanh hơn nhưng "
                     "phụ thuộc chất lượng hồ sơ.")

    elif question_type == "harm":
        primary = "Case-Control Study"
        internal = "case_control"
        alt1 = "Cohort hồi cứu (nếu phơi nhiễm phổ biến và hồ sơ đầy đủ)"
        alt2 = "Self-controlled case series (SCCS) (nếu phơi nhiễm nhất thời)"
        rationale = ("Câu hỏi tác hại: kết cục thường hiếm → case-control hiệu quả. "
                     "Nếu phơi nhiễm phổ biến và có hồ sơ tốt → cohort hồi cứu.")

    elif question_type == "qualitative":
        # THÊM 2026-07-19 (audit vòng 3, D1 — NGHIÊM TRỌNG, cùng khuôn vá
        # "prediction_model" 2026-07-17): trước bản vá này, KHÔNG nhánh nào ở
        # đây từng gán internal="qualitative" — infer_study_design() luôn trả
        # về rct/cohort/cross_sectional cho MỌI đề tài, kể cả định tính thuần
        # túy. Hệ quả downstream: G3 tính cỡ mẫu bằng công thức power/effect
        # size (SAI phương pháp luận — định tính dùng bão hòa dữ liệu, không
        # phải power); G4 hard-block SAP khi N=0; G7 gán checklist STROBE/
        # CONSORT thay vì COREQ/SRQR.
        primary = "Nghiên cứu Định tính (Qualitative Research)"
        internal = "qualitative"
        alt1 = "Mixed-methods (nếu cần bổ sung cấu phần định lượng — thiết kế tích hợp hội tụ/giải thích tuần tự/khám phá tuần tự)"
        alt2 = "Nghiên cứu trường hợp (case study) nếu câu hỏi tập trung MỘT đơn vị/bối cảnh cụ thể"
        rationale = ("Câu hỏi khai thác TRẢI NGHIỆM/Ý NGHĨA/RÀO CẢN (paradigm định tính, không "
                     "phải 'bao nhiêu/liên quan' của định lượng): cần cách tiếp cận (hiện tượng "
                     "học/grounded theory/phân tích chủ đề) + lấy mẫu có chủ đích + quy tắc BÃO "
                     "HÒA DỮ LIỆU (không ấn định cỡ mẫu cứng như power/effect size). Chuyển "
                     "`nghien-cuu-dinh-tinh` để thiết kế chi tiết. Chuẩn báo cáo: COREQ (phỏng "
                     "vấn/nhóm tiêu điểm) / SRQR (định tính nói chung).")

    elif question_type == "economic":
        # M3 08/12/2026: đánh giá kinh tế là CẤU PHẦN trên một thiết kế (gate_params.G1.economic_evaluation ⇒ SAP §16,
        # G6 ICER/CEAC) — máy không biết dữ liệu hiệu quả lấy từ thử nghiệm, thuần tập hay mô hình ⇒ MƠ HỒ, PI ghim.
        primary = "Đánh giá kinh tế y tế lồng trong RCT (trial-based economic evaluation)"
        internal = "rct"
        alt1 = "Đánh giá kinh tế trên thuần tập/dữ liệu thực hành (khi không ngẫu nhiên hoá được)"
        alt2 = ("Mô hình quyết định (cây quyết định/Markov) — ngoài 8 mã chuỗi G0–G10, chuyển agent kinh-te-y-te")
        rationale = ("Câu hỏi KINH TẾ Y TẾ (so sánh chi phí và hệ quả của các phương án): cần nguồn hiệu quả so sánh "
                     "(thường là RCT) + cấu phần đánh giá kinh tế khai ở gate_params.G1.economic_evaluation (quan điểm, "
                     "khung thời gian, chiết khấu, nguồn chi phí/utility, phân tích bất định). Báo cáo CHEERS 2022 "
                     "(Husereau 2022, PMID 35017145). Nguồn dữ liệu hiệu quả là quyết định của PI ⇒ ghim thiết kế.")
        ambiguous = True

    elif question_type == "measurement":
        primary = "Nghiên cứu thẩm định thuộc tính đo lường (cắt ngang — COSMIN)"
        internal = "cross_sectional"
        alt1 = "Thuần tập lặp đo (độ tin cậy test–retest, độ đáp ứng — responsiveness)"
        alt2 = "Dịch–thích nghi văn hoá chéo trước khi thẩm định (chuyển agent cong-cu-do-luong)"
        rationale = ("Câu hỏi THUỘC TÍNH ĐO LƯỜNG của công cụ (hiệu lực cấu trúc, nhất quán nội tại, độ tin cậy, sai số "
                     "đo, độ đáp ứng — phân loại COSMIN, Mokkink 2010, PMID 20494804): cắt ngang cho hiệu lực/nhất quán; "
                     "thuộc tính cần đo lặp (test–retest, responsiveness) thì cần thuần tập. Báo cáo theo COSMIN "
                     "reporting guideline (Gagnier 2021, PMID 33818733) kèm STROBE.")

    elif question_type == "screening":
        # M3 08/12/2026: «sàng lọc» gồm HAI câu hỏi khác thiết kế — hiệu quả chương trình (RCT) và độ chính xác của
        # test sàng lọc (diagnostic/STARD). Máy không tách được từ loại câu hỏi ⇒ MƠ HỒ, PI ghim.
        primary = "Thử nghiệm ngẫu nhiên sàng lọc (sàng lọc so với không sàng lọc trên kết cục)"
        internal = "rct"
        alt1 = "Nghiên cứu độ chính xác của test sàng lọc (diagnostic — STARD) nếu câu hỏi là test có đúng không"
        alt2 = "Thuần tập/bệnh–chứng (khi không ngẫu nhiên hoá được chương trình sàng lọc)"
        rationale = ("Câu hỏi SÀNG LỌC: hiệu quả của chương trình trên kết cục quan trọng (tử vong, biến cố) cần RCT; độ "
                     "chính xác của test sàng lọc thì thiết kế chẩn đoán (STARD). Tiêu chí Wilson–Jungner (Andermann "
                     "2008, PMID 18438522). Hai câu hỏi này khác thiết kế ⇒ PI ghim.")
        ambiguous = True

    else:  # descriptive
        primary = "Nghiên cứu Cắt ngang Mô tả (Cross-sectional / Prevalence)"
        internal = "cross_sectional"
        alt1 = "Khảo sát dựa cộng đồng (nếu muốn ngoại suy toàn dân số)"
        alt2 = "Registry / Audit lâm sàng (nếu muốn dữ liệu thực hành)"
        rationale = ("Câu hỏi mô tả (tỷ lệ/đặc điểm) → cắt ngang là tiêu chuẩn. "
                     "Không suy nhân quả từ thiết kế này.")

    # THÊM 14/11/2026 (thẩm định PR #246): tên đề tài nói thử nghiệm/ngẫu nhiên hoá nhưng PHỦ ĐỊNH nó («không phân bổ
    # ngẫu nhiên», «một nhánh», «non-RCT», «Mendelian randomization») — thiết kế THẬT nằm ngoài 8 mã chuỗi G0–G10, mọi
    # thiết kế máy vừa chọn (kể cả RCT của nhánh «chưa có RCT» hay cắt ngang của «tỷ lệ») đều chỉ là đoán ⇒ MƠ HỒ, PI ghim.
    if _khai_thiet_ke_khong_ngau_nhien(topic_lower):
        ambiguous = True
        rationale = (f"{rationale} ⚠️ Tên đề tài khai thiết kế KHÔNG ngẫu nhiên/một nhánh/không nhóm chứng/ngẫu nhiên hoá "
                     "Mendel — nằm ngoài 8 mã chuỗi G0–G10: máy không tự chọn được, PI ghim gate_params.G1.design hoặc "
                     "chuyển agent chuyên trách.")

    if yeu:
        ambiguous = True
        internal = str(yeu["internal_code"])
        primary = str(yeu.get("primary") or primary)
        alt1 = str(yeu.get("alternative_1") or alt1)
        alt2 = str(yeu.get("alternative_2") or alt2)
        rationale = TTD.cau_goi_y(yeu) if yeu.get("primary") else f"{TTD.cau_goi_y(yeu)} {rationale}"
    # Loại hình ngoài chuỗi (động vật, ống nghiệm, bào chế, trắc lượng thư mục, xây dựng hướng dẫn, dược động học, tìm
    # liều): báo dù loại câu hỏi đã chốt — đề xuất của máy ở đây không dùng được.
    ngoai = TTD.ngoai_chuoi(topic)
    if ngoai:
        ambiguous = True
        rationale = f"{TTD.cau_ngoai_chuoi(ngoai)} {rationale}"

    reporting = REPORTING_STANDARDS.get(
        internal,
        REPORTING_STANDARDS.get(
            "cohort" if "cohort" in internal else "cross_sectional", "STROBE"
        )
    )
    protocol_standard = S.reporting_standards_for(internal)["protocol"]

    return {
        "primary": primary,
        "internal_code": internal,
        "alternative_1": alt1,
        "alternative_2": alt2,
        "rationale": rationale,
        "reporting_standard": reporting,
        "protocol_standard": protocol_standard,
        "bias_controls": BIAS_CONTROLS.get(internal, BIAS_CONTROLS["cohort"]),
        "ambiguous": ambiguous,
        # THÊM 2026-07-24 (vòng lặp kiểm tra-hoàn thiện vòng 21, phát hiện
        # HIGH): `question_type` là THAM SỐ truyền vào hàm này, nhưng dòng
        # 600-622 phía trên GÁN LẠI nó cục bộ theo từ khóa trong topic (vd
        # topic có "trải nghiệm/rào cản" → đổi cục bộ thành "qualitative") —
        # Python truyền string theo giá trị nên biến ở nơi GỌI hàm (main())
        # không hề đổi theo, dù internal_code đã đúng là "qualitative". Trả
        # về giá trị ĐÃ SUY LUẬN CUỐI CÙNG để main() gán lại, tránh checkpoint/
        # log ghi "question_type" cũ mâu thuẫn với "design.internal_code" mới
        # trong CÙNG một G1_checkpoint.json.
        "resolved_question_type": question_type,
        # 14/11/2026 (K1): nhóm từ khoá tên đề tài bị BỎ QUA vì trái loại câu hỏi PI đã chốt — in ra và ghi
        # checkpoint để PI thấy máy đã không theo từ khoá (không lặng lẽ).
        "tu_khoa_bi_bo_qua": tu_khoa_bi_bo_qua,
        # 23/12/2026: gợi ý yếu theo kiểu đặt tên và loại hình ngoài chuỗi — ghi checkpoint, G1-AUTO-04 nêu ra.
        "goi_y_tu_ten": {"ly_do": yeu["ly_do"], "bien_the": yeu.get("bien_the")} if yeu else None,
        "ngoai_chuoi": ngoai,
    }


def de_xuat_tu_ten(topic: str) -> str:
    """Câu gợi ý loại câu hỏi/thiết kế suy từ TÊN đề tài cho G0 khi PI chưa chốt — «» nếu tên không cho căn cứ nào.

    Chỉ là câu chữ để PI chốt nhanh; không ghi vào study_meta."""
    d = infer_study_design("treatment", {}, topic)
    if d["ngoai_chuoi"]:
        return TTD.cau_ngoai_chuoi(d["ngoai_chuoi"])
    co_can_cu = d["goi_y_tu_ten"] or any(_khop_nhom_tu_khoa(n, topic.lower()) for n in _THU_TU_NHOM_TU_KHOA)
    if not co_can_cu and not TTD.noi_hieu_qua(topic):
        return ""
    qt, ma = d["resolved_question_type"], d["internal_code"]
    if qt == "sr":
        return f"Máy đề xuất theo tên đề tài: thiết kế «{ma}», loại câu hỏi lấy theo PICO của tổng quan."
    return f"Máy đề xuất theo tên đề tài: question_type «{qt}», thiết kế «{ma}» — chủ nhiệm xác nhận, máy không tự điền."


# ════════════════════════════════════════════════════════════════════════════
# 3. TRÍCH XUẤT EFFECT SIZE ƯỚC LƯỢNG TỪ ABSTRACTS PUBMED THẬT
# ════════════════════════════════════════════════════════════════════════════

# SỬA: pattern cũ bắt buộc dấu ( hoặc [ ngay sau điểm ước lượng trước khi
# "95% CI" xuất hiện — nhưng abstract thật thường viết dạng chấm phẩy/phẩy
# ("HR = 0.77; 95% CI: 0.61–0.98") không có ngoặc mở ngay sau, nên regex cũ
# KHÔNG BAO GIỜ khớp và luôn rơi vào fallback thô "NN% reduction" (không phân
# biệt được ARR tuyệt đối hay RR tương đối, và khớp bừa trên bất kỳ số nào).
# Regex mới chấp nhận mọi dấu phân cách thường gặp: ( [ ; , : hoặc khoảng trắng.
_ES_PATTERNS_LABELED = [
    (r'OR[=\s]+(\d+\.?\d*)\s*[\(\[;,:]*\s*95%\s*CI[:\s]*(\d+\.?\d*)\s*(?:[\-–]|to)\s*(\d+\.?\d*)', "OR"),
    (r'HR[=\s]+(\d+\.?\d*)\s*[\(\[;,:]*\s*95%\s*CI[:\s]*(\d+\.?\d*)\s*(?:[\-–]|to)\s*(\d+\.?\d*)', "HR"),
    (r'RR[=\s]+(\d+\.?\d*)\s*[\(\[;,:]*\s*95%\s*CI[:\s]*(\d+\.?\d*)\s*(?:[\-–]|to)\s*(\d+\.?\d*)', "RR"),
    (r'hazard ratio[=\s]+(\d+\.?\d*)\s*[\(\[;,:]*\s*95%\s*CI[:\s]*(\d+\.?\d*)\s*(?:[\-–]|to)\s*(\d+\.?\d*)', "HR"),
    (r'odds ratio[=\s]+(\d+\.?\d*)\s*[\(\[;,:]*\s*95%\s*CI[:\s]*(\d+\.?\d*)\s*(?:[\-–]|to)\s*(\d+\.?\d*)', "OR"),
    (r'mean difference[=\s]+([\-]?\d+\.?\d*)\s*[\(\[;,:]*\s*95%\s*CI[:\s]*([\-]?\d+\.?\d*)\s*(?:[\-–]|to)\s*([\-]?\d+\.?\d*)', "MD"),
]
# Fallback THÔ — không có CI đi kèm, không phân biệt được ARR/RR% → luôn gắn
# nhãn "crude" để downstream (G3) biết cần cảnh báo, KHÔNG ưu tiên bằng loại
# đã gắn nhãn HR/OR/RR/MD ở trên.
_ES_PATTERNS_CRUDE = [
    (r'reduction of (\d+\.?\d*)%', "ARR%"),
    (r'(\d+\.?\d*)% reduction', "ARR%"),
    (r'mean difference[=\s]+([\-]?\d+\.?\d*)', "MD"),
    (r'MD[=\s]+([\-]?\d+\.?\d*)', "MD"),
]
# Biên hợp lý theo loại — HR/OR/RR ngoài khoảng này gần như chắc chắn là
# regex bắt nhầm số khác trong câu (vd cỡ mẫu, p-value), không phải effect size
_SANITY_BOUNDS = {"HR": (0.05, 20), "OR": (0.02, 50), "RR": (0.05, 20),
                  "MD": (-1000, 1000), "ARR%": (0.1, 100)}


def extract_effect_sizes(articles: list) -> list[dict]:
    """
    Trích xuất effect size ước lượng từ abstracts PubMed thật.
    Ưu tiên pattern CÓ NHÃN + CÓ 95%CI (đáng tin hơn) trước pattern thô;
    mỗi kết quả gắn "quality": "labeled" hoặc "crude" để downstream
    (hiển thị G1, tính cỡ mẫu G3) biết mà cảnh báo bác sĩ kiểm tra kỹ hơn
    với loại "crude".
    """
    found = []
    for r in articles:
        if not r.abstract:
            continue
        per_article = []
        for pattern, es_type in _ES_PATTERNS_LABELED:
            matches = re.findall(pattern, r.abstract, re.IGNORECASE)
            for m in matches[:2]:
                if not (isinstance(m, tuple) and len(m) >= 3):
                    continue
                try:
                    val = float(m[0])
                    lo, hi = _SANITY_BOUNDS.get(es_type, (0.01, 100))
                    if lo <= val <= hi:
                        per_article.append({
                            "type": es_type, "value": val,
                            "ci": f"95%CI: {m[1]}–{m[2]}",
                            "pmid": r.pmid, "title": (r.title or "")[:80],
                            "year": r.publication_date or "?",
                            "quality": "labeled",
                        })
                except (ValueError, TypeError):
                    pass
        # Chỉ dùng fallback thô nếu abstract này KHÔNG có pattern có nhãn nào khớp
        if not per_article:
            for pattern, es_type in _ES_PATTERNS_CRUDE:
                matches = re.findall(pattern, r.abstract, re.IGNORECASE)
                for m in matches[:1]:
                    es_val = m if isinstance(m, str) else (m[0] if m else None)
                    if es_val is None:
                        continue
                    try:
                        val = float(es_val)
                        lo, hi = _SANITY_BOUNDS.get(es_type, (0.01, 100))
                        if lo <= val <= hi:
                            per_article.append({
                                "type": es_type, "value": val, "ci": "",
                                "pmid": r.pmid, "title": (r.title or "")[:80],
                                "year": r.publication_date or "?",
                                "quality": "crude",
                            })
                    except (ValueError, TypeError):
                        pass
        found.extend(per_article)
        # SỬA: break sớm theo len(found)>=10 xảy ra TRƯỚC sort bên dưới — nếu
        # 10 kết quả đầu tiên đều "crude" (vd 5 bài × 2 match/bài), các bài
        # sau đó (có thể chứa effect "labeled" đáng tin hơn) KHÔNG BAO GIỜ
        # được trích xuất, vì vòng lặp đã break trước khi kịp đọc chúng.
        # `articles` vốn đã giới hạn ~10 bài (search_for_effect_sizes
        # max_results=10) nên xử lý hết toàn bộ rồi mới cắt bớt không tốn
        # kém — bỏ break sớm, sort trước, cắt sau.
    found.sort(key=lambda x: 0 if x["quality"] == "labeled" else 1)
    return found[:10]


def search_for_effect_sizes(topic: str, study_name: str, max_results: int = 10) -> list[dict]:
    """Tìm kiếm PubMed để lấy ước lượng effect size từ SR/RCT abstracts."""
    from app.config import settings
    from app.sources.pubmed import PubMedClient
    if not settings.use_mock_sources and not settings.ncbi_email:
        # PubMedClient.search() thiếu email thì trả bản ghi GIẢ LẬP — effect size trích từ đó sẽ lọt vào G3 như số thật.
        print("     ⚠ Thiếu NCBI_EMAIL — PubMed không được tra thật; KHÔNG trích effect size "
              "(khai NCBI_EMAIL trong kho secrets hoặc chạy lại với --email).")
        return []
    client = PubMedClient()
    q = f"{topic} AND (systematic review[pt] OR meta-analysis[pt] OR randomized controlled trial[pt])"
    print(f"  🔍 Tìm effect size từ abstracts ({q[:70]}...)...")
    try:
        records = client.search(q, max_results=max_results)
        effects = extract_effect_sizes(records)
        time.sleep(0.4)
        return effects
    except Exception as e:
        print(f"     ⚠ Lỗi tìm effect size: {e}")
        return []


# ════════════════════════════════════════════════════════════════════════════
# 4. SINH ARTIFACT G1 — THIẾT KẾ VÀ SAP SKELETON
# ════════════════════════════════════════════════════════════════════════════

def _bias_table(bias_list: list) -> str:
    rows = []
    for bias, control in bias_list:
        rows.append(f"| {bias} | {control} |")
    return "\n".join(rows)


def _bias_rieng_de_tai(meta: Optional[dict]) -> list:
    """Sai lệch RIÊNG của đề tài do PI khai ở `gate_params.G1.bias_controls` — mỗi dòng {sai_lech, bien_phap, chieu?}.

    25/10/2026 (hội đồng G1 C1a, G1-T1 RQ2): PHẦN 2 chỉ có khuôn chung theo thiết kế, không có chỗ nhập sai lệch của
    chính đề tài (vd người bỏ về trước khi khám ở khảo sát hài lòng) ⇒ bảng gắn nhãn «khống chế» cho thứ mới được đếm.
    Khoá này KHÔNG có trong khuôn mặc định (thêm vào sẽ đổi dấu vân tay G1 đã chốt) — PI tự khai khi cần."""
    g1 = (((meta or {}).get("gate_params") or {}).get("G1") or {})
    ra = []
    ds = g1.get("bias_controls") if isinstance(g1, dict) else None
    for dong in ds if isinstance(ds, list) else []:
        if not isinstance(dong, dict):
            continue
        ten, bien_phap = str(dong.get("sai_lech") or "").strip(), str(dong.get("bien_phap") or "").strip()
        if not ten or not bien_phap:
            continue
        chieu = str(dong.get("chieu") or "").strip()
        # 26/10/2026 (G1-TB-20261025T152106-1ac1bb54 việc sửa 2–3): mỗi dòng mang trạng thái (khống chế / định lượng /
        # hạn chế mở) — «người bỏ về» không còn đứng chung nhóm «khống chế» với thứ chỉ mới được đếm.
        tt = str(dong.get("trang_thai") or "").strip()
        ra.append((ten.replace("|", "/"), (bien_phap + (f" (chiều lệch: {chieu})" if chieu else "")
                                           + (f" — trạng thái: {tt}" if tt else "")).replace("|", "/")))
    return ra


def _effect_size_section(effects: list) -> str:
    if not effects:
        return "  → Không trích xuất được effect size từ abstracts. [CẦN TỰ ĐỌC Y VĂN]\n"
    lines = ["  (Tự động trích từ abstracts PubMed — cần bác sĩ kiểm chứng toàn văn)\n"]
    for e in effects[:8]:
        ci = f" ({e['ci']})" if e.get("ci") else ""
        if e.get("quality") == "crude":
            flag = "  ⚠️ [THÔ — không có 95%CI đi kèm, có thể lẫn ARR/RR, PHẢI đọc toàn văn xác nhận]"
        else:
            flag = ""
        lines.append(f"  • {e['type']} = {e['value']}{ci} — PMID:{e['pmid']} ({e['year']}) {e['title'][:60]}{flag}")
    return "\n".join(lines) + "\n"


def _gia_tri_ngoai_g1(meta: Optional[dict], out_dir: Optional[Path]) -> dict:
    """Giá trị ĐÃ CHỐT ngoài gate_params.G1 dùng điền khối thiết kế A2 (17/10/2026): phơi nhiễm G0, thời điểm đo kết cục
    chính, tỷ lệ dự phòng không đáp ứng G3 (kèm nguồn), từ điển dữ liệu nếu có. Thiếu ⇒ không có khoá (giữ [CẦN])."""
    gp = ((meta or {}).get("gate_params") or {}) if isinstance(meta, dict) else {}
    g0, g1, g3 = gp.get("G0") or {}, gp.get("G1") or {}, gp.get("G3") or {}
    ra = {}
    if g0.get("intervention"):
        ra["G0.intervention"] = g0["intervention"]
    po = g1.get("primary_outcome")
    if isinstance(po, dict) and po.get("timepoint"):
        ra["primary_outcome.timepoint"] = po["timepoint"]
    if isinstance(g3.get("dropout"), (int, float)) and g3.get("dropout_source"):
        ra["G3.dropout"] = f"dự phòng {round(g3['dropout'] * 100)}% — {g3['dropout_source']}"
    if out_dir and (Path(out_dir) / "_bo-bien-rieng.csv").is_file():
        ra["tu_dien_du_lieu"] = ("`_bo-bien-rieng.csv` (từ điển dữ liệu REDCap: tên biến, kiểu, nhãn, mã hoá, kiểm tra "
                                 "hợp lệ cho từng biến)")
    return ra


def _khung_g3(out_dir: Optional[Path]) -> str:
    try:
        return str(json.loads((Path(out_dir) / "G3_checkpoint.json").read_text(encoding="utf-8")).get(
            "hypothesis_type") or "") if out_dir else ""
    except (OSError, json.JSONDecodeError):
        return ""


def _cau_co_mau_g3(out_dir: Optional[Path]) -> str:
    """Câu cỡ mẫu từ G3_checkpoint (đã tính ở G3) — rỗng nếu chưa có. KHÔNG đặt số ngay sau dấu hai chấm (rào R5)."""
    try:
        cp = json.loads((Path(out_dir) / "G3_checkpoint.json").read_text(encoding="utf-8")) if out_dir else {}
    except (OSError, json.JSONDecodeError):
        return ""
    n_min, n_hl, de = cp.get("n_adjusted"), cp.get("confirmed_n"), cp.get("design_effect")
    if not isinstance(n_min, int) or n_min <= 0:
        return ""
    if isinstance(de, (int, float)) and not isinstance(de, bool):
        de = f"{de:.2f}"  # 26/10/2026: G3 lưu DE đủ chữ số (1.38784) — A2 in làm tròn như đề cương
    phan = [f"N tối thiểu {n_min}"] + ([f"hệ số thiết kế {de}"] if de else []) + (
        [f"N hiệu lực {n_hl}"] if isinstance(n_hl, int) else [])
    # 26/10/2026 (hội đồng G1 C1a, G1-T1 RQ4): A2 từng ghi «G3 CHƯA được PI xác nhận» — đúng lúc sinh, sai ngay khi thống
    # kê viên chốt G3. Muốn câu tự hết phải chạy lại G1 SAU G3, mà G1 mới hơn thì G2/G3 thành «cũ» theo thứ tự thời gian
    # (pipeline_freshness). Không ghi trạng thái của cổng sau; trỏ lệnh đo sống.
    trang_thai = (" (số lấy từ G3_checkpoint lúc sinh tệp; G3 chốt hay chưa: đo sống "
                  "`python3 tools/g3_quality_gate.py`)")
    return ("theo G3 (`G3_A4_SAMPLE_SIZE`, G3_checkpoint) — " + ", ".join(phan) + trang_thai
            + " — giải trình theo STROBE mục 10")


_DONG_08_G3 = ("- Cỡ mẫu và power chính thức: [CẦN TÍNH Ở G3]",
               "  [CẦN NGUỒN PMID/DOI HOẶC PILOT — Ở G3]",
               "- Phân bổ theo nhóm/tầng/trung tâm nếu có: [CẦN TÍNH Ở G3]")


def _tro_co_mau_g3(protocol_core: str, out_dir: Optional[Path]) -> str:
    """§0.8 của đề cương lõi: G3 đã tính ⇒ thay «[CẦN TÍNH Ở G3]» bằng con trỏ sang G3 (17/10/2026). KHÔNG ghi trạng
    thái chốt của G3 (26/10/2026 — xem `_cau_co_mau_g3`), trỏ lệnh đo sống. Chưa có G3 ⇒ không đổi."""
    try:
        cp = json.loads((Path(out_dir) / "G3_checkpoint.json").read_text(encoding="utf-8")) if out_dir else {}
    except (OSError, json.JSONDecodeError):
        return protocol_core
    if not isinstance(cp.get("n_adjusted"), int) or cp.get("n_adjusted", 0) <= 0:
        return protocol_core
    tham_so = ("không áp dụng effect size — cỡ mẫu theo độ chính xác; tham số và nguồn ghi ở `G3_A4_SAMPLE_SIZE`"
               if cp.get("hypothesis_type") == "descriptive_precision"
               else "tham số và nguồn ghi ở `G3_A4_SAMPLE_SIZE`")
    moi = ("- Cỡ mẫu và power chính thức: đã tính ở G3 — xem `G3_A4_SAMPLE_SIZE` (G3 chốt hay chưa: đo sống "
           "`python3 tools/g3_quality_gate.py`)",
           f"  {tham_so}",
           "- Phân bổ theo nhóm/tầng/trung tâm nếu có: xem `G3_A4_SAMPLE_SIZE` (hệ số thiết kế, cụm)")
    for cu, m in zip(_DONG_08_G3, moi):
        protocol_core = protocol_core.replace(cu, m, 1)
    return protocol_core


def _dong_xac_nhan_nguoi(cac_muc: Sequence[str], study_name: str) -> str:
    """PHẦN 7: việc của NGƯỜI — liệt kê, KHÔNG ghi trạng thái (26/10/2026, hội đồng G1 C1a, G1-T1 RQ8).

    A2 sinh TRƯỚC khi chấm nên ô «☐ … [CHỜ]» lỗi thời ngay khi PI xác nhận: checkpoint ghi G1-HUMAN-01…08 PASS mà A2
    vẫn «CHỜ» ⇒ người ký nhận hai chỉ dẫn trái nhau. Trạng thái đo sống bằng bộ chấm."""
    return "\n".join([f"• {m}" for m in cac_muc] + [
        "⚠ Tệp này sinh TRƯỚC khi chấm nên KHÔNG ghi ☐/☑ cho các xác nhận của người ở trên — trạng thái sống "
        "(G1-HUMAN-01…08):",
        f"  python3 tools/g1_quality_gate.py --study {study_name}"])


_RE_PHIEN_BAN_SAP = re.compile(r"\*\*Phiên bản SAP:\*\*\s*([0-9][0-9.]*)")


def _thay_khung_sap_bang_sap_g4(artifact: str, out_dir: Optional[Path], study_name: str) -> str:
    """Đã có SAP chính thức ở G4 ⇒ PHẦN 5 (khung SAP 12 mục) + PHẦN 6 (chứng chỉ khoá) của A2 chỉ còn trỏ sang SAP G4 —
    giữ SAP ở MỘT nơi (17/10/2026, hoàn thiện G1 C1a: khung trong A2 còn ~60 ô [CẦN] trùng việc của SAP 1.3). Giữ
    nguyên tiêu đề «SAP SKELETON»/«SAP LOCK CERTIFICATE» (bộ chấm G1 đòi tiêu đề). Chưa có SAP G4 ⇒ không đổi gì."""
    sap = Path(out_dir) / f"G4_A5_SAP_FINAL_{study_name}.md" if out_dir else None
    if sap is None or not sap.is_file():
        return artifact
    bat_dau, ket_thuc = artifact.find("## PHẦN 5 — SAP SKELETON"), artifact.find("## PHẦN 7 —")
    if bat_dau < 0 or ket_thuc <= bat_dau:
        return artifact
    m = _RE_PHIEN_BAN_SAP.search(sap.read_text(encoding="utf-8"))
    pb = m.group(1) if m else "?"
    khoi = f"""## PHẦN 5 — SAP SKELETON (đã thay bằng SAP chính thức ở G4)

> **SAP chính thức:** `{sap.name}` — phiên bản {pb}. Mọi mục §1–§12 (quần thể phân tích, kết cục, mô tả, phân tích
> chính và đa biến, dữ liệu thiếu, nhóm nhỏ, đa so sánh, độ nhạy, phần mềm, bảng giả, cỡ mẫu) soạn và khoá ở G4 — khung
> 12 mục của G1 không điền tiếp để SAP chỉ nằm ở MỘT nơi. Trạng thái sống:
> `python3 tools/g4_quality_gate.py --study {study_name}`.

---

## PHẦN 6 — SAP LOCK CERTIFICATE (khoá ở G4)

> Chứng chỉ khoá SAP nằm trong `{sap.name}` (PHẦN 5) và chữ ký G4 ở sổ cái phê duyệt (vai thống kê viên/PI) — G1
> không giữ bản khoá riêng.

---

"""
    # 26/10/2026 (G1-T1 RQ8): PHẦN 7 từng tick «SAP skeleton 12 mục đã sinh» ngay dưới PHẦN 5 nói khung đã thay.
    phan_sau = artifact[ket_thuc:].replace(
        "☑ SAP skeleton 12 mục đã sinh", f"☑ Khung SAP 12 mục của G1 đã thay bằng SAP chính thức G4 (phiên bản {pb} — "
        "PHẦN 5)", 1)
    return artifact[:bat_dau] + khoi + phan_sau


_RE_MT_PHAN_TICH = re.compile(r"phân\s+tích|yếu\s+tố\s+liên\s+quan|so\s+sánh", re.I)


def _nhan_muc_tieu_sap(meta: Optional[dict]) -> Tuple[str, str]:
    """Nhãn mục tiêu cho khung SAP §4/§5 theo ĐÚNG mục tiêu G1 đã chốt (15/11/2026 — giai đoạn «Mục tiêu»: khung ghi
    cứng «Mục tiêu 1» / «Mục tiêu 2 — nếu có» trong khi BTM có MT1–MT2 mô tả và MT3 mới là phân tích yếu tố).
    §4 = mục tiêu 1; §5 = mục tiêu phân tích ĐẦU TIÊN («phân tích», «yếu tố liên quan», «so sánh»), không có ⇒ «không
    có mục tiêu phân tích — bỏ trống»; chưa chốt mục tiêu ⇒ nhãn chung, không đoán số."""
    g1 = (((meta or {}).get("gate_params") or {}).get("G1") or {}) if isinstance(meta, dict) else {}
    ob = g1.get("objectives")
    ob = [str(x) for x in ob] if isinstance(ob, list) else ([str(ob)] if ob else [])
    if not ob:
        return "mục tiêu chính", "mục tiêu phân tích — nếu có"
    pt = next((i for i, x in enumerate(ob, 1) if _RE_MT_PHAN_TICH.search(x)), None)
    return "MT1", (f"MT{pt}" if pt else "không có mục tiêu phân tích — bỏ trống")


def generate_g1_artifact(
    topic: str,
    study_name: str,
    question_type: str,
    design: dict,
    effects: list,
    g0_gaps: dict,
    run_date: str,
    meta: Optional[dict] = None,
    out_dir: Optional[Path] = None,
) -> str:
    bias_rieng = _bias_rieng_de_tai(meta)
    if bias_rieng:
        bias_table = _bias_table(bias_rieng)
        bias_nguon = ("> Sai lệch RIÊNG của đề tài (`gate_params.G1.bias_controls`). Khuôn chung của thiết kế để đối chiếu: "
                      + ", ".join(b for b, _ in design["bias_controls"]) + ".")
        nhieu_chinh = "xem PHẦN 2 (sai lệch riêng của đề tài — gate_params.G1.bias_controls)"
    else:
        bias_table = _bias_table(design["bias_controls"])
        bias_nguon = ("> KHUÔN CHUNG theo thiết kế — chưa phải sai lệch của riêng đề tài. PI khai từng dòng {sai_lech, "
                      "bien_phap, chieu} ở `gate_params.G1.bias_controls` rồi chạy lại G1.")
        nhieu_chinh = "[từ §2 Bias Control]"
    # 26/10/2026: tiêu đề + PHẦN 7 từng ghi cứng «7 sai lệch» khi bảng riêng của đề tài có 11 dòng.
    so_sai_lech = len(bias_rieng) if bias_rieng else len(design["bias_controls"])
    es_section = _effect_size_section(effects)
    internal = design["internal_code"]
    specialist_modules = mo_dun_chuyen_biet(topic, meta, out_dir)
    specialist_block = specialist_modules_block(specialist_modules, out_dir, study_name)
    protocol_standard = (
        design.get("protocol_standard")
        or S.reporting_standards_for(internal)["protocol"]
    )
    effect_source_note = (
        "có ứng viên effect size truy nguyên từ PubMed"
        if effects else
        "chưa có effect size truy nguyên; giữ nhãn [CẦN]"
    )
    effect_gate_line = (
        "☑ Có ứng viên effect size từ PubMed; chưa được dùng trước khi đọc toàn văn"
        if effects else
        "☐ Chưa có effect size truy nguyên [CHỜ BỔ SUNG PMID/DOI hoặc pilot/MCID]"
    )

    # VÁ 04/10/2026 (soát từng cổng, G1-08): SAP §4 của RCT từng in CỨNG «ITT (treatment-policy estimand)» kể cả khi
    # PI đã khai estimand khác (vd Hypothetical) — mâu thuẫn ngay trong A2 mà vẫn PASS. Nay dựng từ
    # gate_params.G1.estimand; chưa khai thì để [CẦN], KHÔNG mặc định.
    _est = (((meta or {}).get("gate_params") or {}).get("G1") or {}).get("estimand") if isinstance(meta, dict) else None
    _est = _est if isinstance(_est, dict) else {}
    _chien_luoc = str(_est.get("intercurrent_events_strategy") or "").strip()
    if _chien_luoc and "[CẦN" not in _chien_luoc.upper():
        _dong_phan_tich_chinh = (f"Phân tích chính: theo estimand PI đã khai — chiến lược biến cố xen ngang: "
                                 f"{_chien_luoc}; thước đo: {_est.get('population_summary_measure') or '[CẦN]'}\n")
    else:
        _dong_phan_tich_chinh = ("Phân tích chính: [CẦN — theo estimand ICH E9(R1) ở gate_params.G1.estimand; "
                                 "KHÔNG mặc định treatment-policy]\n")

    # Chọn SAP template theo thiết kế
    if internal == "rct":
        sap_analysis_note = (_dong_phan_tich_chinh +
                             "Kết cục liên tục: ANCOVA (post - baseline; covariates: baseline + stratification)\n"
                             "Kết cục nhị phân: logistic / Poisson + robust SE → RR (95%CI)\n"
                             "Thời gian đến sự kiện: log-rank + Cox → HR (95%CI)")
        quanso_note = "ITT / Per-Protocol / Completers (ITT là chính)"
        epv_note = "N/A (RCT — cỡ mẫu từ power calculation)"
    elif internal == "cohort":
        sap_analysis_note = (
            "Kết cục thời gian đến sự kiện: Kaplan-Meier mô tả + Cox → HR (95%CI); "
            "kiểm giả định PH bằng Schoenfeld residuals\n"
            "Kết cục nhị phân/nguy cơ: mô hình log-binomial hoặc Poisson robust → "
            "RR (95%CI); logistic → OR khi phù hợp\n"
            "Kết cục liên tục/lặp lại: mô hình tuyến tính hoặc mixed-effects theo "
            "cấu trúc dữ liệu đã định trước"
        )
        quanso_note = "Toàn bộ người đủ tiêu chí (Complete case) / Sensitivity: MI"
        # SỬA 2026-07-28: nêu kèm giới hạn của quy tắc EPV để nhất quán với nhánh
        # case_control (vốn đã ghi đúng) — bằng chứng ủng hộ ngưỡng EPV cứng là YẾU.
        epv_note = (
            "EPV ≥ 10 (N_events ≥ 10 × số THAM SỐ đa biến) chỉ là kiểm tra sơ bộ, "
            "không phải bảo đảm: bằng chứng ủng hộ ngưỡng EPV cứng là yếu "
            "(van Smeden và cs. 2016, PMID 27881078) — biện minh cỡ mẫu bằng phương "
            "pháp cỡ mẫu hiện hành cho mô hình đa biến"
        )
    elif internal == "case_control":
        # 23/11/2026 (G7 phát hiện SAP «logistic có điều kiện» / G6 logistic không điều kiện): khung SAP theo KIỂU GHÉP
        # G1 đã chốt (khung_de_tai.kieu_ghep_benh_chung) — không in cả hai nhánh để SAP sau chép nhầm nhánh.
        import khung_de_tai as KD  # noqa: PLC0415

        _kieu, _can_cu = KD.kieu_ghep_benh_chung((((meta or {}).get("gate_params") or {}).get("G1") or {})
                                                 if isinstance(meta, dict) else {})
        if _kieu:
            _dong_ghep = (f"Phân tích chính ({KD.KIEU_GHEP[_kieu][0]} — {_can_cu}): {KD.KIEU_GHEP[_kieu][1]}\n")
        else:
            _dong_ghep = (f"Phân tích chính: [CẦN CHỐT kiểu ghép ở G1 — {_can_cu}] — ghép cặp cá thể ⇒ logistic có "
                          "điều kiện theo bộ ghép; ghép theo tần suất ⇒ logistic không điều kiện hiệu chỉnh biến ghép; "
                          "không ghép ⇒ logistic không điều kiện\n")
        sap_analysis_note = (
            _dong_ghep
            + "Biến phơi nhiễm và confounders phải định trước; không dùng Cox/Kaplan-Meier "
            "cho lấy mẫu case-control thông thường"
        )
        quanso_note = (
            "Tất cả ca bệnh và chứng đủ tiêu chí; giữ nguyên bộ ghép (matched set)" if _kieu == "ca_the"
            else "Tất cả ca bệnh và chứng đủ tiêu chí"
        )
        epv_note = (
            "Số ca/biến của mô hình phải được biện minh bằng mô phỏng hoặc phương pháp "
            "cỡ mẫu hiện hành; không dùng ngưỡng EPV cứng như bảo đảm duy nhất"
        )
    elif internal == "cross_sectional":
        sap_analysis_note = ("Phân tích chính: Logistic regression → OR (95%CI)\n"
                             "Hoặc: Linear regression → β (95%CI) nếu kết cục liên tục\n"
                             "VIF < 5 (kiểm đa cộng tuyến); Hosmer-Lemeshow (logistic)")
        quanso_note = "Toàn bộ người đủ tiêu chí (Complete case)"
        # SỬA 2026-07-28: cùng lý do với nhánh cohort — xem ghi chú ở đó.
        epv_note = (
            "EPV ≥ 10 cho mô hình đa biến chỉ là kiểm tra sơ bộ, không phải bảo đảm "
            "(bằng chứng ủng hộ ngưỡng EPV cứng là yếu — van Smeden và cs. 2016, "
            "PMID 27881078); biện minh cỡ mẫu bằng phương pháp cỡ mẫu hiện hành"
        )
    elif internal == "diagnostic":
        sap_analysis_note = (
            "Tại ngưỡng định trước: bảng 2×2 → Se, Sp, PPV, NPV, LR+, LR− cùng 95%CI\n"
            "Nếu index test liên tục/nhiều ngưỡng: ROC/AUC (95%CI) và báo cách chọn "
            "ngưỡng, không tối ưu ngưỡng sau khi xem dữ liệu mà không gắn nhãn\n"
            "Báo xử lý kết quả không xác định, verification bias, missing reference "
            "standard và độ tái lập nếu áp dụng"
        )
        quanso_note = "Toàn bộ người tham gia (không có nhóm so sánh can thiệp)"
        epv_note = (
            "Cỡ mẫu dựa trên độ chính xác mong muốn của Se/Sp (số ca bệnh và không bệnh), "
            "không dùng EPV của mô hình dự đoán"
        )
    elif internal == "sr_ma":
        sap_analysis_note = (
            "Chọn common-effect hoặc random-effects từ estimand và giả định khoa học "
            "định trước, không chọn mô hình bằng ngưỡng I²\n"
            "Nếu random-effects: ước lượng τ² bằng REML; cân nhắc Hartung-Knapp và "
            "prediction interval khi số nghiên cứu/độ không đồng nhất cho phép\n"
            "Báo τ², I² và 95%CI; funnel plot/Egger chỉ khi đủ nghiên cứu và diễn giải "
            "cùng nguy cơ small-study effects"
        )
        quanso_note = "Tất cả nghiên cứu đủ tiêu chí nhận vào"
        epv_note = "N/A (SR/MA)"
    elif internal == "prediction":
        # THÊM 2026-07-21 (vòng lặp kiểm tra-hoàn thiện vòng 6, phát hiện
        # HIGH): trước đây "prediction" không có nhánh riêng, rơi vào else
        # (viết cho sr_ma) — SAP §4 sinh ra phương pháp luận META-ANALYSIS
        # cho một mô hình tiên lượng, mâu thuẫn trực tiếp với BIAS_CONTROLS
        # ['prediction'] (nhấn mạnh EPV/overfitting) trong CÙNG file.
        sap_analysis_note = ("Phát triển mô hình đa biến (logistic/Cox tùy kết cục) + "
                             "shrinkage/penalization (LASSO/ridge) chống quá khớp\n"
                             "Kiểm định nội (bootstrap optimism, B ≥ 200) + kiểm định ngoại "
                             "(quần thể độc lập, phải có trước khi khuyến nghị dùng mô hình trong lâm sàng)\n"
                             "Hiệu năng: discrimination (C-statistic/AUC) + calibration "
                             "(slope + intercept-in-the-large) + DCA")
        quanso_note = "Toàn bộ ca có đủ biến tiên đoán + kết cục (Complete case); Sensitivity: MI"
        # SỬA 2026-07-28 (VIỆN DẪN SAI NGUỒN — phát hiện khi tra chuẩn cho cổng G3,
        # xác minh lại bằng PubMed E-utilities trước khi sửa): bản cũ ghi
        # "EPV ≥ 20 khuyến nghị ... Riley RD et al. BMJ 2020;368:m441, PMID 32188600".
        # SAI HAI LẦN: (1) Riley BMJ 2020 KHÔNG đưa ra ngưỡng EPV nào — bài đó tính
        # cỡ mẫu trực tiếp từ shrinkage/R²/tỷ lệ biến cố/số tham số ứng viên
        # (pmsampsize), và thông điệp trung tâm của nó là BÁC BỎ quy tắc ngón tay;
        # gán một ngưỡng EPV cho nó là đảo ngược nội dung bài. (2) Nguồn THẬT của
        # con số 20 là Ogundimu 2016, và nó CÓ ĐIỀU KIỆN: chỉ cho mô hình Cox có
        # nhiều biến tiên đoán nhị phân TỶ LỆ THẤP, kèm câu "EPV rule of thumb
        # should be data driven".
        epv_note = (
            "Cỡ mẫu tính TRỰC TIẾP theo Riley RD và cs. BMJ 2020;368:m441 "
            "(PMID 32188600, doi:10.1136/bmj.m441) — đặt shrinkage đích ≥ 0,9, "
            "R² kỳ vọng, tỷ lệ biến cố và số THAM SỐ ứng viên; công cụ tham chiếu "
            "pmsampsize. KHÔNG dùng quy tắc ngón tay EPV làm tiêu chí quyết định: "
            "bằng chứng ủng hộ ngưỡng EPV cho hồi quy logistic là YẾU (van Smeden "
            "và cs. BMC Med Res Methodol 2016;16:163, PMID 27881078, "
            "doi:10.1186/s12874-016-0267-3). "
            "EPV chỉ dùng làm chỉ số MÔ TẢ hậu kiểm; nếu viện dẫn ngưỡng EPV ≥ 20 "
            "thì phải dẫn ĐÚNG nguồn Ogundimu EO và cs. J Clin Epidemiol "
            "2016;76:175-82 (PMID 26964707, doi:10.1016/j.jclinepi.2016.02.031) và "
            "nêu rõ điều kiện áp dụng: mô hình Cox có nhiều biến tiên đoán nhị phân "
            "tỷ lệ thấp, và ngưỡng phải theo dữ liệu cụ thể"
        )
    else:  # qualitative
        # THÊM 2026-07-21 (vòng lặp kiểm tra-hoàn thiện vòng 6, phát hiện
        # HIGH): cùng lỗi với "prediction" ở trên — "qualitative" trước đây
        # cũng rơi vào else (sr_ma), sinh SAP §4 kiểu meta-analysis cho một
        # nghiên cứu định tính (không có mô hình thống kê suy diễn nào).
        sap_analysis_note = ("Phân tích chủ đề (thematic analysis)/mã hóa theo khung đã chọn "
                             "(hiện tượng học/grounded theory/phân tích nội dung...) — KHÔNG "
                             "có mô hình thống kê suy diễn (không hồi quy/Cox/log-rank/OR/RR)\n"
                             "Bão hòa dữ liệu (data saturation) quyết định thời điểm dừng thu "
                             "thập, KHÔNG phải công thức cỡ mẫu\n"
                             "Trustworthiness: credibility/transferability/dependability/"
                             "confirmability (Lincoln & Guba) + triangulation/member checking")
        quanso_note = "Toàn bộ người tham gia đến khi đạt bão hòa dữ liệu (không áp dụng ITT/complete-case)"
        epv_note = "N/A (nghiên cứu định tính — không có mô hình hồi quy/EPV)"

    # Gợi ý R packages theo thiết kế + seed tự sinh từ ngày chạy — dữ liệu
    # (internal_code, run_date) đã có sẵn trong tay nhưng trước đây để
    # trắng hoàn toàn thành [CẦN ẤN ĐỊNH]/[CẦN]. Đây là gợi ý kỹ thuật
    # thuần túy (không phải quyết định lâm sàng) nên tự động hóa được —
    # bác sĩ vẫn cần XÁC NHẬN, không phải tự nghĩ từ đầu.
    _PACKAGE_SUGGESTIONS = {
        "rct":            "survival, geepack, tableone",
        "cohort":         "survival, tableone, mice",
        "case_control":   "survival (clogit nếu ghép), tableone, mice",
        "cross_sectional": "tableone, car",
        "diagnostic":     "pROC, epiR, tableone",
        "sr_ma":          "meta, metafor",
        "prediction":     "rms, glmnet, pROC, dcurves",
        "qualitative":    "N/A (QDA thủ công/NVivo/ATLAS.ti, không phải R)",
    }
    suggested_packages = _PACKAGE_SUGGESTIONS.get(internal, "tableone")
    if internal == "case_control":
        # 23/11/2026: gói theo KIỂU GHÉP đã chốt — «clogit nếu ghép» từng gợi ý logistic có điều kiện cho đề tài ghép
        # theo tần suất (G1-AUTO-04c bắt chữ «clogit» trái kiểu ghép)
        suggested_packages = {"ca_the": "survival (clogit theo bộ ghép), tableone, mice",
                              "tan_suat": "stats (glm logistic, hiệu chỉnh biến ghép), tableone, mice",
                              "khong_ghep": "stats (glm logistic), tableone, mice"}.get(
            _kieu, "[CẦN CHỐT kiểu ghép ở G1 — quyết định glm logistic hay survival::clogit], tableone, mice")
    suggested_seed = run_date[:10].replace("-", "")
    protocol_core = G1Q.build_protocol_core(
        study=study_name,
        topic=topic,
        design=design,
        meta=meta or {},
        generated_at=run_date,
    )
    protocol_core = _tro_co_mau_g3(protocol_core, out_dir)
    model_assessment_note = (
        "Đánh giá giả định và độ phù hợp phải khớp mô hình đã chọn; báo residual/"
        "influence diagnostics và calibration khi đó là mục tiêu hợp lệ."
    )
    if internal == "diagnostic":
        model_assessment_note = (
            "Không dùng Hosmer-Lemeshow/DCA mặc định cho nghiên cứu độ chính xác "
            "chẩn đoán; tập trung 2×2, ROC/AUC, độ chính xác ước lượng và verification bias."
        )
    elif internal == "prediction":
        model_assessment_note = (
            "Báo calibration-in-the-large, calibration slope/plot, discrimination và "
            "clinical utility đã định trước; không chỉ dùng Hosmer-Lemeshow."
        )

    sap_population_detail = f"""{quanso_note}
Tiêu chí chọn vào: [CẦN — từ PICO P]
Tiêu chí loại trừ: [CẦN BÁC SĨ ẤN ĐỊNH]
Quần thể CHÍNH dùng báo cáo: [CẦN XÁC NHẬN]"""
    sap_outcome_detail = """KẾT CỤC CHÍNH (chỉ 1):
  Tên: [CẦN — từ PICO O, kết cục chính BÁC SĨ ĐÃ ẤN ĐỊNH ở G0]
  Định nghĩa vận hành: [CẦN — rõ ràng, đo được, cụ thể]
  Đơn vị đo: [CẦN]
  Thời điểm đo: [CẦN]
  Thước đo: ☐ Liên tục  ☐ Nhị phân  ☐ Thứ tự  ☐ Thời gian đến sự kiện

KẾT CỤC PHỤ (tối đa 3–5):
  1. ___ | thời điểm: ___
  2. ___ | thời điểm: ___
  3. ___ | thời điểm: ___"""
    sap_descriptive_detail = """Biến liên tục: xem histogram/Q-Q plot, ngoại lệ và bối cảnh đo; không tự chuyển
  phương pháp chỉ theo một kiểm định normality.
  Gần đối xứng: TB ± ĐLC  |  Lệch rõ: Trung vị [IQR Q1–Q3]
Biến phân loại: n (%)
RCT: mô tả cân bằng nền, không kiểm định ý nghĩa khác biệt baseline.
Quan sát: mô tả khác biệt nền bằng độ lớn/standardized difference và bối cảnh;
  không dùng p-value baseline để tự động chọn confounder."""
    inference_note = (
        "α (hai đuôi): 0.05 [CẦN XÁC NHẬN THEO GIẢ THUYẾT]\n"
        "Hiệu ứng trình bày: [OR/HR/RR/MD + 95%CI] — KHÔNG chỉ p-value"
    )
    sap_multivariable_detail = f"""Mô hình: ☐ Logistic  ☐ Linear  ☐ Cox  ☐ Mixed-effects  ☐ GEE
Covariates (định trước — KHÔNG thêm sau khi xem dữ liệu):
  - [CẦN BÁC SĨ LIỆT KÊ với lý do cho từng biến + DAG nếu có]
{epv_note}
Kiểm đa cộng tuyến: VIF < 5 cho mọi biến
{model_assessment_note}"""
    sap_missing_detail = """Mô tả tỷ lệ và mẫu hình thiếu trước khi chọn phương pháp.
Giả định chính: ☐ MCAR  ☐ MAR  ☐ MNAR — phải có lý do theo cơ chế thu thập.
Phân tích chính: [CẦN ĐỊNH TRƯỚC; complete-case không phải mặc định vô điều kiện]
Multiple imputation: mô hình biến, số bộ dữ liệu và diagnostics [CẦN]
MNAR/sai lệch do mất theo dõi: phân tích nhạy cảm [CẦN]"""
    sap_subgroup_detail = """Nhóm nhỏ 1: [CẦN — tiêu chí: ___] | Giả thuyết tương tác: ___
Nhóm nhỏ 2: [CẦN]
Ước lượng tương tác + 95%CI; không kết luận khác biệt nhóm chỉ vì một nhóm
  có p < 0,05 còn nhóm kia không.
Kết quả nhóm nhỏ là THĂM DÒ nếu không định trước và không đủ lực; diễn giải
  cùng tính hợp lý sinh học, tính nhất quán và kiểm soát đa bội."""
    sap_multiplicity_detail = """Số kết cục phụ / nhóm / thời điểm: [CẦN ẤN ĐỊNH]
Chiến lược:
  ☐ Không điều chỉnh (1 kết cục chính rõ, phụ là thăm dò)
  ☐ Bonferroni  ☐ Holm  ☐ FDR  ☐ Phương pháp khác: [CẦN]
Khớp với giả thuyết, estimand và cỡ mẫu ở G3: [CẦN XÁC NHẬN]"""
    sap_sensitivity_detail = """1. Dữ liệu thiếu/cơ chế thiếu: [CẦN]
2. Định nghĩa quần thể/kết cục/mô hình thay thế có lý do: [CẦN]
3. Per-protocol chỉ là nhạy cảm nếu estimand chính là treatment-policy/ITT.
Mọi phân tích phải định trước hoặc gắn nhãn hậu nghiệm/thăm dò."""
    software_note = f"""Phần mềm chính: ☐ R v___  ☐ Stata v___  ☐ SPSS v___
R packages dự kiến: {suggested_packages} [CẦN BÁC SĨ XÁC NHẬN — gợi ý theo thiết kế {internal}]
Random seed: {suggested_seed} [CẦN XÁC NHẬN nếu có bước ngẫu nhiên/mô phỏng]
Script phân tích: lưu tại exports/{study_name}/scripts/ — versioned cùng protocol"""
    sap_lock_inference_line = (
        "α/CI và power/cỡ mẫu: [CẦN CHỐT Ở G3/G4 THEO GIẢ THUYẾT CHÍNH]"
    )
    lock_primary_label = "Kết cục chính (KHÔNG đổi sau khóa):"
    lock_population_label = "Quần thể phân tích chính:"
    lock_method_label = "Phương pháp phân tích chính:"
    lock_primary_prompt = "[CẦN ĐIỀN — từ PICO O đã xác nhận ở G0]"
    lock_population_prompt = "[CẦN ĐIỀN — từ SAP §1]"
    lock_method_prompt = "[CẦN ĐIỀN — từ SAP §4]"

    if internal == "diagnostic":
        inference_note = (
            "Ước lượng Se/Sp/LR/AUC cùng 95%CI; ngưỡng chính phải định trước.\n"
            "Không dùng p-value đơn lẻ làm tiêu chí độ chính xác chẩn đoán."
        )
        sap_multivariable_detail = (
            "Không có phân tích đa biến mặc định. Nếu mục tiêu có điều chỉnh/so sánh test, "
            "ghi rõ mô hình, biến điều chỉnh và estimand; không biến nghiên cứu STARD thành "
            "nghiên cứu prediction sau khi xem dữ liệu.\n"
            f"{model_assessment_note}"
        )
        sap_missing_detail = (
            "Báo riêng kết quả index test không xác định, thiếu index test, thiếu reference "
            "standard và loại khỏi phân tích; vẽ flow người tham gia.\n"
            "Định trước phân tích nhạy cảm cho partial/differential verification và "
            "phương pháp xử lý dữ liệu thiếu."
        )
        sap_lock_inference_line = (
            "Precision Se/Sp và độ rộng 95%CI/cỡ mẫu: [CẦN CHỐT G3/G4]"
        )
    elif internal == "prediction":
        inference_note = (
            "Báo discrimination, calibration và clinical utility cùng 95%CI; "
            "không dùng α=0,05 làm tiêu chí đạt mô hình."
        )
        sap_multivariable_detail = (
            "Định trước toàn bộ pipeline: mã hóa predictor, transformations, selection/"
            "regularisation, tuning và internal validation; lặp lại toàn pipeline trong "
            "bootstrap/cross-validation.\n"
            f"{epv_note}\n{model_assessment_note}"
        )
        sap_subgroup_detail = (
            "Đánh giá hiệu năng và calibration theo các nhóm fairness/khả năng áp dụng đã "
            "định trước; báo 95%CI và cỡ mẫu từng nhóm, không tái huấn luyện tùy tiện."
        )
        sap_multiplicity_detail = (
            "Không sàng predictor bằng p-value đơn biến. Kiểm soát optimism/tuning trong "
            "resampling; mọi threshold/classification rule phải định trước hoặc gắn nhãn."
        )
        sap_lock_inference_line = (
            "Precision/optimism và cỡ mẫu theo Riley: [CẦN CHỐT G3/G4]"
        )
    elif internal == "sr_ma":
        sap_population_detail = """Đơn vị nhận vào: nghiên cứu/báo cáo đủ tiêu chí PICO và thiết kế.
Tiêu chí chọn/loại nghiên cứu: [CẦN ĐỊNH TRƯỚC]
Quy tắc gộp nhiều báo cáo của cùng một nghiên cứu: [CẦN]
Tập nghiên cứu chính cho từng tổng hợp: [CẦN XÁC NHẬN]"""
        sap_outcome_detail = """KẾT CỤC CHÍNH CỦA TỔNG QUAN:
  Định nghĩa, thước đo hiệu ứng, thời điểm và hierarchy khi nghiên cứu báo nhiều cách: [CẦN]
KẾT CỤC PHỤ: [CẦN]
Quy tắc chuyển đổi đơn vị/thước đo và chọn thời điểm: [CẦN]"""
        sap_descriptive_detail = """Lập bảng đặc điểm nghiên cứu, quần thể, can thiệp/phơi nhiễm,
  comparator, kết cục, thời gian theo dõi, tài trợ và nguy cơ sai lệch.
Báo riêng số nghiên cứu (k) và tổng số người tham gia; không dùng Table 1 kiểu hai nhóm."""
        inference_note = (
            "Báo hiệu ứng gộp + 95%CI, τ², I² và prediction interval khi phù hợp.\n"
            "Không chọn mô hình theo p-value Q hoặc ngưỡng I²."
        )
        sap_multivariable_detail = (
            "Meta-regression/nhóm nhỏ chỉ thực hiện nếu định trước, đủ số nghiên cứu và "
            "có giả thuyết; báo hệ số + 95%CI và nguy cơ ecological/confounding bias."
        )
        sap_missing_detail = (
            "Liên hệ tác giả khi thiếu thống kê; định trước cách chuyển đổi SD/SE/CI và "
            "không tự suy số liệu không có nguồn.\n"
            "Đánh giá missing results/reporting bias bằng registry/protocol, funnel/"
            "asymmetry khi đủ k và phân tích nhạy cảm."
        )
        sap_subgroup_detail = (
            "Nhóm nhỏ/meta-regression: [CẦN ĐỊNH TRƯỚC biến và hướng giả thuyết].\n"
            "Dùng kiểm định khác biệt giữa nhóm/tương tác, không so p-value riêng từng nhóm."
        )
        sap_multiplicity_detail = (
            "Định trước outcome, timepoint, subgroup và synthesis chính/phụ; gắn nhãn "
            "mọi phân tích hậu nghiệm và cân nhắc đa bội trong diễn giải."
        )
        sap_sensitivity_detail = (
            "Định trước loại nghiên cứu nguy cơ sai lệch cao, giả định effect measure, "
            "mô hình/τ², dữ liệu quy đổi và influential studies sẽ được kiểm nhạy cảm."
        )
        software_note = f"""Phần mềm tổng hợp: R v___ / Stata v___; packages: {suggested_packages}
Công cụ screening/trích xuất: [CẦN] | Version: [CẦN]
Seed {suggested_seed}: chỉ khóa khi có resampling/mô phỏng.
Search, screening decisions, extraction và analysis script phải có audit trail."""
        sap_lock_inference_line = (
            "Không power tuyển mẫu; khóa PICO/search/RoB/synthesis ở G4."
        )
        lock_primary_label = "Kết cục chính của tổng quan:"
        lock_population_label = "Tập nghiên cứu chính của từng tổng hợp:"
        lock_method_label = "Mô hình tổng hợp/đánh giá độ chắc chắn:"
        lock_primary_prompt = "[CẦN ĐIỀN — từ câu hỏi tổng quan]"
        lock_population_prompt = "[CẦN ĐIỀN — từ eligibility ở SAP §1]"
        lock_method_prompt = "[CẦN ĐIỀN — từ synthesis plan]"
    elif internal == "qualitative":
        sap_population_detail = """Người tham gia/nguồn dữ liệu và bối cảnh: [CẦN]
Chiến lược lấy mẫu có chủ đích/lý thuyết/tối đa biến thiên: [CẦN + lý do]
Tiêu chí chọn/loại và quan hệ nhà nghiên cứu-người tham gia: [CẦN]
Quy tắc dừng: bão hòa dữ liệu/thông tin hoặc tiêu chí phù hợp phương pháp luận [CẦN]"""
        sap_outcome_detail = """Không ép một "kết cục chính" định lượng.
Câu hỏi/hiện tượng trung tâm, đơn vị ý nghĩa và phạm vi chủ đề: [CẦN]
Khung lý thuyết/phương pháp luận và cách xác định theme/category: [CẦN]"""
        sap_descriptive_detail = """Mô tả mẫu và bối cảnh đủ để đánh giá transferability.
Không tạo Table 1 kiểm định hai nhóm hoặc p-value mặc định.
Đặc điểm người tham gia chỉ báo ở mức tổng hợp, không để lộ định danh."""
        inference_note = (
            "Không áp dụng α, power, OR/HR/RR/MD hay p-value.\n"
            "Báo theme/category kèm dữ liệu minh họa đã khử định danh và trường hợp trái chiều."
        )
        sap_multivariable_detail = (
            "Không áp dụng mô hình đa biến/EPV. Định trước quy trình mã hóa, phát triển "
            "codebook, reflexivity, triangulation/member checking và giải quyết bất đồng."
        )
        sap_missing_detail = (
            "Ghi nhận phỏng vấn/quan sát không hoàn chỉnh, rút lui, bản ghi lỗi và các "
            "góc nhìn bị thiếu; không áp dụng MCAR/MAR/MNAR hoặc multiple imputation."
        )
        sap_subgroup_detail = (
            "Không kiểm định subgroup. Có thể purposive comparison giữa bối cảnh/nhóm "
            "đã định trước để làm rõ variation, nhưng không biến thành kiểm định p-value."
        )
        sap_multiplicity_detail = (
            "Không áp dụng Bonferroni/FDR. Quản lý phạm vi phân tích bằng câu hỏi nghiên "
            "cứu, audit trail, negative cases và phân biệt theme định trước với theme mới."
        )
        sap_sensitivity_detail = (
            "Kiểm tính vững bằng negative/deviant cases, triangulation, reflexive audit, "
            "member checking khi phù hợp và mô tả cách diễn giải thay đổi."
        )
        software_note = """Phần mềm QDA (nếu dùng): NVivo/ATLAS.ti/MAXQDA/khác + version [CẦN]
Codebook, memo, audit trail và version history: [CẦN]
Không yêu cầu random seed trừ khi có bước lấy mẫu/ngẫu nhiên bằng máy."""
        sap_lock_inference_line = (
            "Không α/power; khóa câu hỏi/lấy mẫu/bão hòa/phân tích G4."
        )
        lock_primary_label = "Câu hỏi/hiện tượng trung tâm:"
        lock_population_label = "Nguồn dữ liệu + quy tắc bão hòa:"
        lock_method_label = "Phương pháp mã hóa/phân tích định tính:"
        lock_primary_prompt = "[CẦN ĐIỀN — từ câu hỏi nghiên cứu]"
        lock_population_prompt = "[CẦN ĐIỀN — từ sampling ở SAP §1]"
        lock_method_prompt = "[CẦN ĐIỀN — từ analytic approach]"

    gate_human_lines = _dong_xac_nhan_nguoi((
        "PI/methodologist xác nhận thiết kế và toàn bộ đề cương lõi",
        "Kết cục chính được định nghĩa vận hành + lịch đo",
        "Quần thể, tuyển mẫu, can thiệp/phơi nhiễm, comparator và theo dõi đã chốt",
        "Cổng sau, KHÔNG phải điều kiện qua G1: tham số độ chính xác/effect size có nguồn + cỡ mẫu (G3); SAP khoá "
        "bằng chữ ký ở G4"), study_name)
    # 26/10/2026 (hội đồng G1 C1a, G1-T1 RQ8): «Bước tiếp theo» từng bảo PI chạy lại G1 rồi chạy G3 dù cả hai đã chốt.
    next_step_lines = (
        "1. Trạng thái sống của mọi cổng và việc còn treo (ai làm, lệnh nào): "
        f"`python3 tools/study_readiness.py --study {study_name}`\n"
        "2. Sửa nội dung G1 = sửa `study_meta.json → gate_params.G1` rồi chạy lại G1 (tệp này được sinh lại); nội dung "
        "đổi thì xác nhận cũ của PI hết hiệu lực (dấu vân tay) — PI xác nhận lại\n"
        f"3. G3: chủ nhiệm hoặc thống kê viên chốt cỡ mẫu (`python tools/run_g3_auto.py --study {study_name}`); G4: SAP khoá bằng chữ "
        "ký thống kê viên/PI (`tools/approve_gate.py`) — hệ không tự ký.")
    if internal == "sr_ma":
        effect_gate_line = (
            "☐ Nguồn nền và chiến lược tìm kiếm truy nguyên được trong Evidence Ledger"
        )
        gate_human_lines = _dong_xac_nhan_nguoi((
            "PI/methodologist xác nhận PICO, eligibility và protocol PRISMA-P",
            "Nguồn tìm, chiến lược tìm, chọn lọc, trích xuất và RoB đã chốt",
            "Kết cục, effect measure, mô hình tổng hợp và phân tích nhạy cảm đã chốt",
            "Đăng ký PROSPERO/OSF nếu phù hợp xử lý ở G2",
            "SAP/synthesis plan chỉ khóa ở G4; không có power tuyển mẫu người bệnh"), study_name)
        next_step_lines = """1. Hoàn thiện protocol PRISMA-P và Evidence Ledger
2. Xử lý đăng ký protocol ở G2 nếu phù hợp
3. Khóa search/screening/RoB/synthesis plan ở G4 trước khi tổng hợp."""
    elif internal == "qualitative":
        effect_gate_line = (
            "☐ Nguồn bối cảnh/phương pháp truy nguyên được trong Evidence Ledger"
        )
        gate_human_lines = _dong_xac_nhan_nguoi((
            "PI/nhà phương pháp định tính xác nhận câu hỏi và cách tiếp cận",
            "Lấy mẫu, thu thập dữ liệu, reflexivity và quy tắc bão hòa đã chốt",
            "Mã hóa, audit trail, triangulation/negative cases đã chốt",
            "Không dùng effect size, α hoặc power làm điều kiện đạt G1",
            "Kế hoạch phân tích định tính chỉ khóa ở G4; không tự ký"), study_name)
        next_step_lines = """1. Hoàn thiện protocol/reflexivity plan và tài liệu người tham gia
2. Xử lý đạo đức/đồng thuận ở G2
3. Khóa kế hoạch lấy mẫu, bão hòa, mã hóa và phân tích ở G4."""

    # Khối THIẾT KẾ + khung bảng kết quả + SAP §12 RIÊNG theo thiết kế.
    # SỬA 2026-07-28: 4 khối này trước đây GIỐNG HỆT nhau ở cả 8 mã thiết kế —
    # khuôn RCT 2 nhóm ("Bố trí song song/bắt chéo", "Ngẫu nhiên hóa", "Làm mù",
    # bảng "Nhóm A/Nhóm B/p", "α 0.05 / Power 80%") bị áp cho cả tổng quan hệ
    # thống lẫn nghiên cứu định tính. Vi phạm quy tắc 6 của
    # `_KIEM-TOAN-DAY-DU-NGHIEN-CUU.md` (thiết kế ↔ SAP ↔ dummy tables phải KHỚP;
    # mâu thuẫn nội tại → 🔴). Chi tiết + nguồn từng chuẩn: `g1_design_blocks.py`.
    design_block_body = G1D.design_block_body(internal)
    # 17/10/2026 (hoàn thiện G1 C1a): điền khối thiết kế từ quyết định PI + câu cỡ mẫu từ G3 (nếu đã tính).
    _g1_da_chot = (((meta or {}).get("gate_params") or {}).get("G1") or {}) if isinstance(meta, dict) else {}
    design_block_body = G1D.dien_tu_quyet_dinh(design_block_body, _g1_da_chot, _cau_co_mau_g3(out_dir),
                                               _gia_tri_ngoai_g1(meta, out_dir))
    dummy_tables_block = G1D.dummy_tables(internal)
    sap12_title = G1D.sap12_title(internal)
    sap12_body = G1D.sap12_note(internal)
    sample_size_line = G1D.sample_size_next_step(internal)
    if _cau_co_mau_g3(out_dir):
        sample_size_line = "Bước cỡ mẫu: G3 đã tính — xem dòng «Cỡ mẫu dự kiến» ở trên và G3_A4_SAMPLE_SIZE"
    # Bảng thiết kế ứng viên: ô khả thi/lực lấy từ quyết định đã có; phương án thay thế bị pin ⇒ «—».
    o_kha_thi = ("PI đã xác nhận (gate_params.G1.feasibility_confirmed)"
                 if _g1_da_chot.get("feasibility_confirmed") is True else "[CẦN BÁC SĨ]")
    _g3 = _cau_co_mau_g3(out_dir)
    o_luc = _g3.split(" — giải trình")[0] if _g3 else "[CẦN cỡ mẫu]"
    o_thay_the = "— (thiết kế đã pin)" if str(design.get("alternative_1", "")).startswith("[Đã pin") else "[CẦN]"
    if not effects and _khung_g3(out_dir) == "descriptive_precision":
        es_section = ("  → Không áp dụng: cỡ mẫu tính theo ĐỘ CHÍNH XÁC của ước lượng (G3 — descriptive_precision), "
                      "không theo effect size; lực cho mục tiêu phụ (nếu có) xem G3_A4 PHẦN 2c.\n")
        if internal not in ("sr_ma", "qualitative"):
            # 26/10/2026 (G1-T1 RQ8): tiêu đề + PHẦN 7 từng ghi «Chưa có effect size truy nguyên [CHỜ BỔ SUNG…]» —
            # PI đi tìm một effect size mà thiết kế độ chính xác không cần.
            effect_source_note = "cỡ mẫu theo độ chính xác (G3) — không cần effect size cho kết cục chính"
            effect_gate_line = ("☑ Kết cục chính ước lượng theo độ chính xác — không cần effect size (tham số + nguồn ở "
                                "`G3_A4_SAMPLE_SIZE`)")

    # Estimand block (chỉ cho RCT/can thiệp).
    # Dùng CHUNG một hằng số với khối thiết kế (G1D.has_estimand_block) để khối
    # thiết kế không còn trỏ "xem §Estimand bên trên" khi mục đó không được sinh —
    # tham chiếu treo cũ ảnh hưởng 7/8 thiết kế.
    estimand_block = ""
    if G1D.has_estimand_block(internal) and any(str(v or "").strip() for v in _est.values()):
        # VÁ 04/10/2026 (G1-08): PI đã khai estimand ⇒ in ĐÚNG giá trị đã khai thay cho khuôn ô tick trống.
        def _gt(k: str) -> str:
            v = str(_est.get(k) or "").strip()
            return v if v else "[CẦN]"
        estimand_block = f"""
## PHẦN 2b — ESTIMAND ICH E9(R1) (hệ đòi với mọi thiết kế can thiệp)

```
Dân số: {_gt("population")}
Điều kiện điều trị được so sánh: {_gt("treatment_condition")}
Biến kết cục: {_gt("variable")}
Biến cố xen ngang + chiến lược: {_gt("intercurrent_events_strategy")}
Thước đo tổng hợp: {_gt("population_summary_measure")}
```
"""
    elif G1D.has_estimand_block(internal):
        estimand_block = """
## PHẦN 2b — ESTIMAND ICH E9(R1) (hệ đòi với mọi thiết kế can thiệp)

```
Dân số: [CẦN BÁC SĨ XÁC NHẬN — từ PICO P]
Điều kiện điều trị được so sánh: [CẦN — can thiệp và đối chứng đủ chi tiết]
Biến kết cục: [CẦN — từ PICO O, kết cục chính]
Biến cố xen ngang: ☐ Dừng điều trị ☐ Điều trị thêm ☐ Tử vong cạnh tranh
  Chiến lược: ☐ Treatment-policy  ☐ Composite  ☐ While-on-treatment
              ☐ Hypothetical  ☐ Principal-stratum
Thước đo tổng hợp: ☐ RR  ☐ OR  ☐ RD  ☐ HR  ☐ MD
Quần thể phân tích chính liên kết estimand (không phải thuộc tính thứ sáu):
  ☐ ITT/treatment-policy  ☐ Per-protocol  ☐ Khác: [CẦN]
```
"""

    nhan_sap4, nhan_sap5 = _nhan_muc_tieu_sap(meta)
    artifact = f"""# A2 — THIẾT KẾ NGHIÊN CỨU & SAP SKELETON | {study_name}
> Tạo tự động: {run_date} | Rule-based; {effect_source_note}
> [BẢN NHÁP TỰ ĐỘNG] — Bác sĩ xác nhận thiết kế chọn + điền [CẦN...] trước khi tiến G2/G4
> Cần bác sĩ kiểm chứng.

---

{protocol_core}

## PHẦN 1 — BẢNG THIẾT KẾ ỨNG VIÊN

| Thiết kế | Phù hợp câu hỏi | Kiểm soát sai lệch | Khả thi | Lực | Chọn/Loại |
|---|---|---|---|---|---|
| **{design["primary"]}** | ✅ Phù hợp nhất ({QUESTION_TYPES.get(question_type, question_type)}) | Cao (xem §2) | {o_kha_thi} | {o_luc} | **→ ƯU TIÊN** |
| {design["alternative_1"]} | Phù hợp thay thế | Trung bình | {o_thay_the} | {o_thay_the} | Phương án 2 |
| {design["alternative_2"]} | Phù hợp trong điều kiện đặc biệt | Thấp hơn | {o_thay_the} | {o_thay_the} | Phương án 3 |

**Lý do chọn ưu tiên `{design["primary"]}`:**
{design["rationale"]}

**Chuẩn báo cáo:** {design["reporting_standard"]}
{_ghi_chu_chuan_bao_cao(design)}**Chuẩn đề cương/protocol:** {protocol_standard}

---

## PHẦN 2 — KIỂM SOÁT {so_sai_lech} SAI LỆCH CHÍNH

{bias_nguon}

| Sai lệch | Biện pháp kiểm soát cho `{design["primary"]}` |
|---|---|
{bias_table}

---
{estimand_block}
## PHẦN 3 — EFFECT SIZE ƯỚC LƯỢNG (từ PubMed thật — dùng tính cỡ mẫu G3)

> **Quan trọng:** Đây là ước lượng TỰ ĐỘNG từ abstracts.
> Bác sĩ PHẢI đọc toàn văn để xác minh trước khi dùng tính cỡ mẫu.
> Nếu không có nghiên cứu phù hợp → dùng pilot data hoặc MCID lâm sàng.

{es_section}
**Evidence landscape từ G0:**
- SR/MA hiện có: {g0_gaps.get("n_sr", "N/A")}
- RCT hiện có: {g0_gaps.get("n_rct", "N/A")}
- Năm gần nhất: {g0_gaps.get("most_recent_year", "?")}
- Mức độ evidence: {g0_gaps.get("evidence_level", "?")}

---

## PHẦN 4 — KHỐI THIẾT KẾ (dán vào §Phương pháp của Đề cương)

> Khối dưới đây được sinh RIÊNG theo thiết kế `{internal}` — các trường không áp dụng cho
> thiết kế này đã được loại bỏ thay vì để bác sĩ tự gạch bỏ.

```
═══════════════════════════════════════════════════════════════
KHỐI THIẾT KẾ — {study_name}
Loại thiết kế: {design["primary"]}
{design_block_body}
Kiểm soát biến nhiễu chính: {nhieu_chinh}
{sample_size_line}
Chuẩn báo cáo: {design["reporting_standard"]}
Chuẩn đề cương/protocol: {protocol_standard}
═══════════════════════════════════════════════════════════════
```

---

## PHẦN 5 — SAP SKELETON (12 MỤC — bác sĩ điền [CẦN...])

> SAP phải hoàn chỉnh và KHÓA TRƯỚC KHI XEM DỮ LIỆU THẬT (Cổng G4).
> [CẦN...] = cần bác sĩ điền; mọi mục này KHÔNG thay đổi sau khi khóa.

### SAP §1 — Quần thể phân tích
```
{sap_population_detail}
```

### SAP §2 — Biến kết cục (định nghĩa vận hành)
```
{sap_outcome_detail}
```

### SAP §3 — Thống kê mô tả (Table 1)
```
{sap_descriptive_detail}
```

### SAP §4 — Phân tích chính ({nhan_sap4})
```
{sap_analysis_note}
{inference_note}
Phần mềm: ☐ R  ☐ Stata  ☐ SPSS  | Seed ngẫu nhiên: {suggested_seed} [CẦN BÁC SĨ XÁC NHẬN — gợi ý tự sinh từ ngày chạy]
```

### SAP §5 — Phân tích đa biến ({nhan_sap5})
```
{sap_multivariable_detail}
```

### SAP §6 — Dữ liệu thiếu
```
{sap_missing_detail}
```

### SAP §7 — Phân tích nhóm nhỏ (định trước — KHÔNG thêm sau)
```
{sap_subgroup_detail}
```

### SAP §8 — Kiểm soát đa so sánh
```
{sap_multiplicity_detail}
```

### SAP §9 — Phân tích nhạy cảm
```
{sap_sensitivity_detail}
```

### SAP §10 — Phần mềm và seed
```
{software_note}
```

### SAP §11 — Dummy Tables (Shells — điền sau khi có kết quả thật)

> Bộ bảng dưới đây là bộ RIÊNG của thiết kế `{internal}`, khớp chuẩn báo cáo
> {design["reporting_standard"]}. Vỏ rỗng — KHÔNG được điền số trước khi dữ liệu khóa.

{dummy_tables_block}

### SAP §12 — {sap12_title}
```
{sap12_body}
```

---

## PHẦN 6 — SAP LOCK CERTIFICATE (CHỜ BÁC SĨ KÝ → MỞ G4)

```
╔══════════════════════════════════════════════════════════════╗
║    BIÊN BẢN KHÓA KẾ HOẠCH PHÂN TÍCH THỐNG KÊ (SAP)        ║
╠══════════════════════════════════════════════════════════════╣
║  Đề tài: {study_name:<54}║
║  Phiên bản SAP: 1.0                                         ║
║  Ngày soạn SAP: {run_date[:10]:<46}║
║  Trạng thái dữ liệu lúc khóa: CHƯA CÓ / CHƯA XEM          ║
║                                                              ║
║  {lock_primary_label[:58]:<58}║
║    {lock_primary_prompt[:56]:<56}║
║  {lock_population_label[:58]:<58}║
║    {lock_population_prompt[:56]:<56}║
║  {lock_method_label[:58]:<58}║
║    {lock_method_prompt[:56]:<56}║
║  {sap_lock_inference_line[:58]:<58}║
╠══════════════════════════════════════════════════════════════╣
║  Người xác nhận: ___ (Chủ nhiệm đề tài)                     ║
║  Ngày khóa chính thức: [CẦN ĐIỀN + KÝ TÊN]                 ║
║                                                              ║
║  Chữ ký: _______________  Ngày: ___/___/20__                ║
╠══════════════════════════════════════════════════════════════╣
║  SAU KHI KÝ: KHÔNG đổi kết cục chính / mô hình chính.      ║
║  Phân tích bổ sung sau khi xem dữ liệu → ghi THĂM DÒ.     ║
╚══════════════════════════════════════════════════════════════╝
```

**→ Để mở G4:** Bác sĩ xác nhận "SAP đã khóa ngày [DD/MM/YYYY]"
  Agent ghi: G4_STATUS=LOCKED | G4_SAP_VERSION=1.0 | G4_LOCK_DATE=[date]

---

## PHẦN 7 — TIÊU CHÍ QUA CỔNG G1

```
☑ Loại thiết kế đã suy luận từ câu hỏi/topic + evidence landscape nếu có
☑ 2-3 thiết kế ứng viên đã so sánh
☑ {so_sai_lech} sai lệch đã phân tích với biện pháp kiểm soát
☑ SAP skeleton 12 mục đã sinh
☑ Khối thiết kế + dummy tables sinh RIÊNG theo thiết kế `{internal}` (không dùng khuôn RCT chung)
{effect_gate_line}
{gate_human_lines}
```

**Bước tiếp theo:**
{next_step_lines}
{specialist_block}
---

*[BẢN NHÁP TỰ ĐỘNG] — Cần bác sĩ kiểm chứng. Không có PMID/DOI thì không được coi effect size là đã có nguồn.*
"""
    return _thay_khung_sap_bang_sap_g4(artifact, out_dir, study_name)


# ════════════════════════════════════════════════════════════════════════════
# 5. GUARDRAIL R1-R7 CHO G1
# ════════════════════════════════════════════════════════════════════════════

# R4 (11/10/2026): DOI đúng định dạng đứng gần một hiệu số được tính là nguồn — xem guardrail_check_g1.
_DOI_NGUON_R4 = re.compile(r"\b10\.\d{4,9}/[^\s;,)\]]+")


def guardrail_check_g1(artifact: str, effects: list, topic: str = "", internal_code: str = "") -> dict:
    errors, warnings = [], []

    # R1 — Effect sizes có nguồn thật (nếu có)
    if effects:
        warnings.append(f"R1 ✅ {len(effects)} effect size ước lượng từ PubMed thật")
    else:
        warnings.append("R1 ⚠ Không tìm được effect size từ abstracts — bác sĩ cần tự tìm")

    # R2 — PII
    # Chuẩn hóa NFC trước khi so khớp: pii_keywords liệt kê ở dạng tổ hợp sẵn (NFC); artifact
    # ở dạng NFD (chữ nền + dấu rời) khớp trượt hoàn toàn, để lọt PII qua guardrail G1 mà
    # không báo lỗi.
    artifact_normalized = unicodedata.normalize("NFC", artifact).lower()
    # SỬA 2026-07-24 (vòng lặp kiểm tra-hoàn thiện vòng 21, phát hiện MEDIUM):
    # danh sách này lệch với pii_patterns tương ứng ở run_g0_auto.py (dòng 600)
    # — thiếu "số hồ sơ" (số hồ sơ bệnh án, một dạng định danh gián tiếp mà G0
    # đã coi đủ nghiêm trọng để chặn cứng R2). Cùng nội dung lẫn vào artifact
    # G1 (topic bác sĩ tự sửa tay) sẽ bị G0 CHẶN nhưng G1 lại PASS êm — lỗ
    # hổng bất đối xứng giữa 2 cổng liền kề trong cùng pipeline.
    # 15/11/2026: «số hồ sơ» chỉ là PII khi kèm giá trị (pii_van_ban.nhan_so_ho_so) — câu đếm hồ sơ không phải PII.
    import pii_van_ban as _PV  # noqa: PLC0415
    pii_keywords = ["tên bệnh nhân", "họ tên", "ngày sinh", "cccd"]
    hit = next((p for p in pii_keywords if p in artifact_normalized), None)
    if hit is None and _PV.nhan_so_ho_so(artifact_normalized):
        hit = "số hồ sơ"
    if hit:
        errors.append(f"R2 🔴 PII phát hiện: '{hit}'")
    else:
        warnings.append("R2 ✅ Không có PII")

    # R3 — Không tự vượt cổng G4
    # SỬA 2026-07-30 (audit toàn diện G0-G10, G1-F1 — HIGH): chuỗi kiểm cũ
    # ("G4_STATUS = LOCKED" có dấu cách quanh '=', hoặc "G4=LOCKED") KHÔNG
    # BAO GIỜ khớp — chính template dòng ~1595 luôn in KHÔNG dấu cách
    # "G4_STATUS=LOCKED | G4_SAP_VERSION=1.0 | G4_LOCK_DATE=[date]" như một
    # HƯỚNG DẪN cho bước SAU (bác sĩ xác nhận khóa SAP), với "[date]" luôn
    # là placeholder CHƯA điền. Đây là guardrail VĂN BẢN đối chiếu nội dung
    # artifact G1 — KHÔNG phải cơ chế khóa thật (cơ chế khóa G4 thật nằm ở
    # chữ ký ledger của gate_contract.py, đã cứng hóa 2026-07-13/26) — nên
    # chỉ cần phân biệt HƯỚNG DẪN (vô hại, "[date]" chưa điền) với một ngày
    # khóa CỤ THỂ đã bị điền vào chỗ placeholder đó: dấu hiệu văn bản đã bị
    # sửa để tự nhận G4 đã xong mà không qua approve_gate.py thật.
    _g4_lock_dates = re.findall(r'G4_LOCK_DATE\s*=\s*(\S+)', artifact)
    _g4_fake_lock_date = any(v != "[date]" for v in _g4_lock_dates)
    if _g4_fake_lock_date or "G4=LOCKED" in artifact:
        errors.append(
            "R3 🔴 Nghi tự ghi G4 đã khóa (G4_LOCK_DATE đã điền hoặc 'G4=LOCKED') "
            "— cần bác sĩ ký qua approve_gate.py, không tự nhận trong văn bản"
        )
    else:
        warnings.append("R3 ✅ Không tự vượt cổng G4 (mẫu hướng dẫn chưa bị điền ngày khóa giả)")

    # R4 — Không bịa effect size
    # SỬA 2026-07-30 (audit toàn diện G0-G10, G1-F2 — HIGH): "if '[CẦN' in
    # artifact" kiểm TOÀN VĂN BẢN 700+ dòng — đúng lỗi mà comment giải thích
    # sửa R5 ngay bên dưới đã tự thừa nhận, nhưng KHÔNG áp dụng ngược cho
    # R4. Template luôn có ≥40 chỗ [CẦN] không liên quan effect size, nên
    # điều kiện cũ luôn PASS dù một OR/RR/HR/MD cụ thể bị bịa ở nơi khác.
    # Sửa theo đúng mẫu R5: kiểm CỤC BỘ quanh mỗi vị trí khớp OR/RR/HR/MD=
    # <số> — hợp lệ nếu có "pmid" (effect trích PubMed thật —
    # _effect_size_section luôn in "— PMID:...") HOẶC "[cần" (đã gắn nhãn
    # chờ bác sĩ điền) trong cửa sổ ±80 ký tự.
    # 11/10/2026 (bác sĩ quyết): nhận thêm một DOI ĐÚNG ĐỊNH DẠNG (10.<4–9 số>/<hậu tố>) trong cùng cửa sổ — tạp chí
    # trong nước (Y học Việt Nam, Y học Cộng đồng…) không lập chỉ mục PubMed nên chỉ có DOI; chỉ đòi PMID đã buộc
    # agent bỏ số liệu có nguồn thật (C1a G1 evidence_summary, doi:10.51298/vmj.v540i1.10302). Chữ «doi» trơn
    # hay DOI sai dạng vẫn KHÔNG tính là nguồn.
    _artifact_lower_r4 = artifact.lower()
    unlabeled_effect_matches = []
    for m in re.finditer(r'\b(?:or|rr|hr|md)\s*[=:]\s*-?\d+\.?\d*', _artifact_lower_r4):
        window = _artifact_lower_r4[max(0, m.start() - 80): m.end() + 80]
        if "[cần" not in window and "pmid" not in window and not _DOI_NGUON_R4.search(window):
            unlabeled_effect_matches.append(artifact[m.start():m.end()])
    if unlabeled_effect_matches:
        errors.append(
            f"R4 🔴 Tìm thấy effect size (OR/RR/HR/MD) KHÔNG kèm PMID/DOI nguồn hay "
            f"nhãn [CẦN...] gần đó (nghi bịa số): {unlabeled_effect_matches[:3]}"
        )
    else:
        warnings.append(
            "R4 ✅ Mọi effect size (OR/RR/HR/MD) đều có PMID/DOI nguồn hoặc nhãn [CẦN...] cục bộ"
        )

    # R5 — Không bịa cỡ mẫu
    # SỬA: kiểm tra "[CẦN" trên TOÀN VĂN BẢN vô nghĩa vì template có ≥40 chỗ
    # "[CẦN" ở khắp SAP §1-§12 không liên quan gì tới câu "cỡ mẫu" — điều
    # kiện "not in artifact" gần như KHÔNG BAO GIỜ đúng, nên nếu một dòng
    # "cỡ mẫu = 200" bịa xuất hiện ở BẤT KỲ ĐÂU khác trong văn bản 700+ dòng,
    # guardrail vẫn PASS oan (vì "[CẦN" luôn tồn tại ở chỗ khác). Sửa: kiểm
    # CỤC BỘ trong cửa sổ ±80 ký tự quanh MỖI vị trí khớp "cỡ mẫu...=...\d+".
    # SỬA 2026-07-24 (vòng lặp kiểm tra-hoàn thiện vòng 21, phát hiện LOW):
    # regex cũ CHỈ khớp khi có dấu "=" — nhưng chính template của hàm này viết
    # "Cỡ mẫu dự kiến: [CẦN...]" bằng dấu HAI CHẤM (dòng ~1111), không phải
    # "=". Nếu một con số cụ thể bị điền vào đúng văn phong đó (vd "Cỡ mẫu dự
    # kiến: 250 bệnh nhân"), regex cũ KHÔNG khớp ngay từ đầu — không phải do
    # cửa sổ ±80 ký tự (đã sửa 2026-07-06) mà do thiếu hẳn ký tự phân cách
    # phổ biến nhất mà template thật dùng. Chấp nhận cả ":" lẫn "=".
    import re as _re
    artifact_lower = artifact.lower()
    unlabeled_matches = []
    for m in _re.finditer(r'cỡ mẫu[^\n]{0,40}?[:=]\s*\d+', artifact_lower):
        window = artifact_lower[max(0, m.start() - 80): m.end() + 80]
        if "[cần" not in window:
            unlabeled_matches.append(artifact[m.start():m.end()])
    if unlabeled_matches:
        errors.append(
            f"R5 🔴 Tìm thấy cỡ mẫu cụ thể KHÔNG kèm nhãn [CẦN...] gần đó "
            f"(nghi bịa số, không phải placeholder): {unlabeled_matches[:3]}"
        )
    else:
        warnings.append("R5 ✅ Mọi chỗ 'cỡ mẫu = N' đều gắn nhãn [CẦN...] cục bộ hoặc chưa điền")

    # R7 — Disclaimer
    # SỬA 2026-07-31 (audit tautology vòng 2): generate_g1_artifact() in dòng
    # disclaimer này VÔ ĐIỀU KIỆN ở 2 vị trí cố định (mở đầu + kết luận) cho
    # MỌI question_type/topic/internal_code — đã xác nhận thực nghiệm 4 tổ
    # hợp treatment/diagnostic/qualitative/sr đều PASS như nhau. R7 KHÔNG BAO
    # GIỜ có thể BLOCK qua pipeline thật; phạm vi thật chỉ là bắt tampering/
    # truncation SAU khi sinh (xóa dòng disclaimer khỏi file .md đã lưu) —
    # không thẩm định bác sĩ có thực sự kiểm chứng nội dung hay chưa (việc đó
    # thuộc G1-HUMAN-06/07/08, đọc gate_params.G1 thật). Cùng khuôn đã áp cho
    # R7 của G0/G3/G6/G8/G9 trong đợt audit này.
    if "cần bác sĩ kiểm chứng" not in artifact.lower():
        errors.append("R7 🔴 Thiếu disclaimer")
    else:
        warnings.append("R7 ✅ Có disclaimer")

    # R6 — Đối chiếu từ khóa thiết kế tường minh trong topic vs design_code đã
    # chọn CUỐI CÙNG. Cảnh báo (KHÔNG chặn cứng — không dùng errors) vì có thể
    # bác sĩ có lý do chính đáng khác thiết kế "hiển nhiên" theo từ khóa. Thêm
    # 2026-07-06 (khuyến nghị độc lập từ 2 cụm kiểm định đối kháng vòng 2).
    if topic and internal_code:
        consistency_warns = check_topic_design_consistency(topic, internal_code)
        if consistency_warns:
            warnings.extend(consistency_warns)
        else:
            warnings.append("R6 ✅ design_code khớp từ khóa thiết kế trong tên đề tài (nếu có)")

    return {"passed": len(errors) == 0, "errors": errors, "warnings": warnings}


# ════════════════════════════════════════════════════════════════════════════
# 6. XUẤT DOCX
# ════════════════════════════════════════════════════════════════════════════

def export_docx_g1(artifact_md: str, study_name: str, out_dir: Path) -> Optional[Path]:
    """Xuất Word của A2 qua CỬA RA WORD CHUNG.

    06/12/2026 — thay bộ dựng riêng của cổng (in nguyên «>», «**», «`», «[x]», bảng Markdown thành chữ, đề mục không
    mang cấp ⇒ Mục lục/ngăn Điều hướng trống) — nguyên nhân gốc Word artifact chưa đạt chuẩn trình bày; mọi cổng nay
    ra Word qua MỘT đường `xuat_docx_chuan.xuat_word`."""
    try:
        import xuat_docx_chuan as XDC  # noqa: PLC0415

        return XDC.xuat_word(artifact_md, Path(out_dir) / f"G1_A2_PROTOCOL_DESIGN_{study_name}.docx")
    except ImportError:
        print("  ⚠ python-docx không cài — bỏ qua xuất DOCX")
        return None
    except Exception as e:  # noqa: BLE001
        print(f"  ⚠ Lỗi xuất DOCX: {e}")
        return None


# ════════════════════════════════════════════════════════════════════════════
# 7. GHI CHECKPOINT G1
# ════════════════════════════════════════════════════════════════════════════

def write_g1_checkpoint(study_name: str, out_dir: Path, question_type: str,
                         design: dict, effects: list, guardrail: dict,
                         artifact_path: Path, docx_path: Optional[Path],
                         specialist_modules: Optional[list[str]] = None,
                         supporting_artifacts: Optional[dict[str, Path]] = None,
                         quality_gate: Optional[dict] = None,
                         quality_report_path: Optional[Path] = None,
                         meta: Optional[dict] = None) -> Path:
    supporting_artifacts = supporting_artifacts or {}
    quality_gate = quality_gate or {
        "status": G1Q.STATUS_BLOCKED,
        "automated_checks_passed": False,
        "human_confirmation_complete": False,
        "pending_actions": ["Chưa chạy hợp đồng chất lượng G1."],
    }
    if quality_gate["status"] == G1Q.STATUS_CONFIRMED:
        gate_status = "PASS — G1 DESIGN + REPORTING MAP ĐÃ ĐƯỢC XÁC NHẬN"
    elif quality_gate["status"] == G1Q.STATUS_DRAFT_READY:
        gate_status = (
            "DRAFT_READY — KIỂM TỰ ĐỘNG ĐÃ CHẠY; "
            "G1 CHƯA ĐƯỢC PI/METHODOLOGIST XÁC NHẬN"
        )
    else:
        gate_status = "BLOCKED — G1 QUALITY CHECK CÒN LỖI"
    protocol_standard = (
        design.get("protocol_standard")
        or S.reporting_standards_for(design.get("internal_code"))["protocol"]
    )

    cp = {
        "study": study_name, "gate": "G1",
        "gate_status": gate_status,
        "automation_status": (
            "AUTOMATED_CHECKS_PASS"
            if quality_gate.get("automated_checks_passed")
            else "AUTOMATED_CHECKS_BLOCKED"
        ),
        "generated_at": datetime.now().isoformat(),
        "question_type": question_type,
        "design": {
            "primary": design["primary"],
            "internal_code": design["internal_code"],
            "reporting_standard": design["reporting_standard"],
            "reporting_extensions": design.get("reporting_extensions") or [],
            "reporting_extensions_nguon": design.get("reporting_extensions_nguon") or {},
            "reporting_extensions_can_xem": design.get("reporting_extensions_can_xem") or [],
            "protocol_standard": protocol_standard,
            "alternative_1": design["alternative_1"],
            "alternative_2": design.get("alternative_2"),
            "rationale": design.get("rationale"),
            "ambiguous": design.get("ambiguous", False),
            # Vá 2026-07-17 (round audit đối kháng 4, chuẩn STROBE mục 9 — Bias): bảng
            # kiểm soát sai lệch ĐÃ tính ở đây (BIAS_CONTROLS, dùng để render bảng trong
            # artifact A2 markdown) nhưng trước đây KHÔNG được ghi vào checkpoint — G7
            # (đọc G1_checkpoint.json để dựng bản thảo) không có đường nào lấy lại dữ
            # liệu này, nên mục 9 STROBE ("mô tả nỗ lực xử lý nguồn sai lệch") luôn để
            # trống [CẦN] trong Methods dù G1 đã tính sẵn.
            "bias_controls": design.get("bias_controls", []),
            # 04/10/2026: pin thiết kế của bác sĩ bị từ chối (ngoài 8 mã) phải NẰM TRONG checkpoint — chấm lại G1 từ
            # checkpoint (chấm sống ở cổng sau) vẫn thấy và vẫn CHẶN (G1-AUTO-02c), không chỉ ở lượt chạy đầu.
            **({"pin_bi_tu_choi": design["pin_bi_tu_choi"]} if design.get("pin_bi_tu_choi") else {}),
            # 15/11/2026 (thẩm định #277): thiết kế lấy từ ô ghim CHƯA có dấu PI — chấm lại từ checkpoint vẫn nói rõ vì
            # sao cờ mơ hồ chưa gỡ (G1-AUTO-04).
            **({"ghim_chua_co_dau_pi": design["ghim_chua_co_dau_pi"]} if design.get("ghim_chua_co_dau_pi") else {}),
            # 14/11/2026 (K1): từ khoá tên đề tài máy đã BỎ QUA vì trái loại câu hỏi PI chốt ở G0 (chỉ ghi khi có).
            **({"tu_khoa_bi_bo_qua": list(design["tu_khoa_bi_bo_qua"])} if design.get("tu_khoa_bi_bo_qua") else {}),
            # 23/12/2026: gợi ý yếu theo kiểu đặt tên · loại hình ngoài chuỗi (chỉ ghi khi có).
            **({"goi_y_tu_ten": design["goi_y_tu_ten"]} if design.get("goi_y_tu_ten") else {}),
            **({"ngoai_chuoi": design["ngoai_chuoi"]} if design.get("ngoai_chuoi") else {}),
        },
        "specialist_modules": specialist_modules or [],
        "effect_sizes_found": len(effects),
        "effect_size_samples": effects[:3] if effects else [],
        "guardrail": {
            "passed": guardrail["passed"],
            "errors": guardrail["errors"],
        },
        "quality_gate": quality_gate,
        "quality_contract_version": G1Q.QUALITY_CONTRACT_VERSION,
        "artifacts": {
            "A2_markdown": str(artifact_path),
            "A2_docx": str(docx_path) if docx_path else None,
            "A1b_project_charter": str(supporting_artifacts.get("A1b"))
            if supporting_artifacts.get("A1b") else None,
            "A2b_evidence_ledger": str(supporting_artifacts.get("A2b"))
            if supporting_artifacts.get("A2b") else None,
            "A13_implementation_plan": str(supporting_artifacts.get("A13"))
            if supporting_artifacts.get("A13") else None,
            "A13b_risk_register": str(supporting_artifacts.get("A13b"))
            if supporting_artifacts.get("A13b") else None,
            "quality_report": str(quality_report_path) if quality_report_path else None,
        },
        "pending_doctor_actions": quality_gate.get("pending_actions", []),
        "next_gate": "G2 (Đạo đức IRB) song song với G3 (Cỡ mẫu + SAP hoàn thiện)",
        "g4_status": "PENDING — SAP chưa khóa (khóa sau G3 sau khi bác sĩ ký)",
        "disclaimer": "Cần bác sĩ kiểm chứng.",
    }
    cp["dac_ta_thiet_ke"] = dac_ta_thiet_ke_g1(design, question_type, meta or {})
    # VÁ 04/10/2026 (G1-10): dấu nội dung gate_params.G1 lúc chạy — cổng sau so với dấu hiện tại để biết G1 đã cũ.
    cp["dau_gate_params_g1"] = G1Q.dau_van_tay_g1(meta or {}, design)
    cp_path = out_dir / "G1_checkpoint.json"
    cp_path.write_text(json.dumps(cp, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n")
    return cp_path


def dac_ta_thiet_ke_g1(design: dict, question_type: str, meta: dict) -> dict:
    """Khối ĐẶC TẢ THIẾT KẾ mà các cổng sau ĐỌC (CHUNG-F, soát từng cổng 04/10/2026).

    Mỗi tầng từng tự suy lại đặc tả với mặc định im lặng («treatment», «superiority», «Power 80%»…). G1 ghi MỘT khối
    với đúng các khoá skill_standards.DAC_TA_KHOA lấy từ quyết định đã có (G0/G1/G3 trong study_meta); giá trị chưa
    khai là None — KHÔNG mặc định. Đọc qua skill_standards.dac_ta_thiet_ke(out_dir)."""
    gp = meta.get("gate_params") if isinstance(meta.get("gate_params"), dict) else {}
    g0 = gp.get("G0") if isinstance(gp.get("G0"), dict) else {}
    g1 = gp.get("G1") if isinstance(gp.get("G1"), dict) else {}
    g3 = gp.get("G3") if isinstance(gp.get("G3"), dict) else {}
    test_type = str(g0.get("test_type") or "").strip().lower() or None
    khoi = {
        "design_code": S.ma_thiet_ke_chuoi(design.get("internal_code")),
        "question_type": S.chuan_hoa_question_type(question_type),
        "test_type": test_type,
        # 06/10/2026: test_type G0 → giả thuyết CÓ XÉT thiết kế (định tính/SR-MA/tiên lượng không dùng khung giả thuyết).
        "hypothesis_type": (S.chuan_hoa_hypothesis_type(g3.get("hypothesis_type")) if g3.get("hypothesis_type")
                            else S.gia_thuyet_tu_test_type(test_type, design.get("internal_code"))),
        "margin": g3.get("margin"),
        "outcome_direction": g3.get("outcome_direction") or g1.get("outcome_direction") or None,
        "estimand": g1.get("estimand") if isinstance(g1.get("estimand"), dict) and any(
            str(v or "").strip() for v in g1["estimand"].values()) else None,
        "masking": g1.get("blinding") or g1.get("masking") or None,
        "alpha_sidedness": g3.get("alpha_sidedness") or None,
    }
    khoi = {k: khoi.get(k) for k in S.DAC_TA_KHOA}
    khoi["dau_van_tay"] = G1Q.CS.dau_van_tay(khoi)
    khoi["ghi_luc"] = datetime.now().isoformat(timespec="seconds")
    return khoi


# ════════════════════════════════════════════════════════════════════════════
# 8. MAIN
# ════════════════════════════════════════════════════════════════════════════

def _thu_muc_de_tai(study: str) -> Path:
    """Thư mục đề tài exports/<study>/ — neo theo GỐC REPO y khoa (_REPO_ROOT), KHÔNG theo thư mục đang đứng.

    06/10/2026: bản cũ dùng Path("exports")/study ⇒ chạy `python medical-ebm-automation/tools/run_gN_auto.py` từ repo
    gốc (đúng lệnh vài agent hướng dẫn) đẻ exports/ ở repo gốc, trong khi G3–G10 (BASE/"exports") đọc
    medical-ebm-automation/exports/ ⇒ hồ sơ MỘT đề tài tách làm hai nơi. Test cô lập bằng cách vá _REPO_ROOT.
    """
    return _REPO_ROOT / "exports" / study


def _xuat_word_ho_tro(paths: dict) -> None:
    """Xuất Word CHUẨN TRÌNH BÀY cho A1b/A2b/A13/A13b vừa dựng (28/10/2026, kiểm chi tiết C1a trục ④).

    Vì sao: bộ sinh chỉ xuất Word cho A2 ⇒ sau mỗi lần dựng lại, Word của bốn tài liệu hỗ trợ CŨ hơn .md (người ký
    mở Word đọc bản lỗi thời). Dùng đúng đường chuẩn `xuat_docx_chuan.render_mot_file` (md2docx_vn, Times New Roman
    13pt, làm sạch ký tự trang trí); thiếu python-docx hay render lỗi ⇒ báo, không chặn G1."""
    try:
        import xuat_docx_chuan as XDC  # noqa: PLC0415 — chỉ cần khi có tài liệu để xuất
    except Exception as exc:  # noqa: BLE001
        print(f"  ⚠ Không xuất được Word tài liệu hỗ trợ G1 ({exc.__class__.__name__}: {exc})")
        return
    for path in paths.values():
        if Path(path).suffix != ".md":
            continue
        try:
            XDC.render_mot_file(Path(path))
        except Exception as exc:  # noqa: BLE001
            print(f"  ⚠ Word {Path(path).name}: {exc.__class__.__name__}: {exc}")


def dung_lai_ho_tro(study: str, out_dir: Path) -> int:
    """Dựng lại 4 artifact phụ trợ G1 (A1b · A2b · A13 · A13b) từ dữ liệu ĐÃ LƯU — KHÔNG tra PubMed (17/10/2026).

    Vì sao: sổ bằng chứng A2b dùng lại sàng lọc G0-T3 (`G0_TONG_HOP_BANG_CHUNG_<mã>.json`) — khi agent G0 sửa sàng lọc
    thì sổ G1 phải dựng lại, nhưng chạy lại G1 đầy đủ thì tra lại PubMed (mạng có thể bị chặn) và sinh lại A2. Đường
    này chỉ đọc G1_checkpoint (thiết kế, mẫu effect size), G0_checkpoint, study_meta; tệp người đã sửa tay được sao lưu
    trước khi ghi đè (`build_supporting_artifacts`). Không đổi dấu vân tay chốt G1 (dấu băm gate_params.G1 + thiết kế).
    Thiếu G1_checkpoint ⇒ mã 2, không ghi gì."""
    out_dir = Path(out_dir)
    cp_path = out_dir / "G1_checkpoint.json"
    if not cp_path.is_file():
        print(f"🚧 Không dựng lại được: thiếu {cp_path.name} — chạy G1 đầy đủ trước.")
        return GC.EXIT_BLOCKED
    cp = json.loads(cp_path.read_text(encoding="utf-8"))
    g0_path = out_dir / "G0_checkpoint.json"
    g0_cp = json.loads(g0_path.read_text(encoding="utf-8")) if g0_path.is_file() else {}
    meta = GC.load_study_meta(out_dir)
    design = cp.get("design") if isinstance(cp.get("design"), dict) else {}
    effects = [e for e in cp.get("effect_size_samples") or [] if isinstance(e, dict)]
    topic = meta.get("topic") or g0_cp.get("topic") or study
    paths = G1Q.build_supporting_artifacts(study=study, topic=topic, out_dir=out_dir, design=design,
                                           g0_checkpoint=g0_cp, effects=effects, meta=meta,
                                           generated_at=datetime.now().strftime("%Y-%m-%d %H:%M"))
    for key, path in paths.items():
        print(f"  📝 {key}: {path.name}")
    _xuat_word_ho_tro(paths)
    bao_cao = G1Q.evaluate_study(study, out_dir, write=True)
    print(f"  🧭 G1 quality: {bao_cao.get('status')}")
    print("  Cần bác sĩ kiểm chứng.")
    return GC.EXIT_OK


def main():
    parser = argparse.ArgumentParser(
        description="G1 Auto — Tự động hóa cổng G1: Thiết kế nghiên cứu + SAP skeleton"
    )
    parser.add_argument("--study", required=True,
                        help="Mã/tên đề tài (cùng với --study đã dùng ở G0)")
    parser.add_argument("--topic", default=None,
                        help="Chủ đề nghiên cứu (tuỳ chọn — nếu không có G0_checkpoint.json)")
    parser.add_argument("--question-type", default=None,
                        choices=list(QUESTION_TYPES.keys()),
                        help="Loại câu hỏi (mặc định: lấy gate_params.G0.question_type đã chốt; không có mới dùng "
                             "treatment và đánh dấu thiết kế mơ hồ)")
    parser.add_argument("--email", default=None)
    parser.add_argument("--repo-root", default=None,
                        help="Gốc repo chứa exports/ (mặc định: repo y khoa chứa công cụ này — KHÔNG theo thư mục đang "
                             "đứng). Dùng cho test cô lập hoặc bản sao đo thử.")
    parser.add_argument("--khong-tra-pubmed", action="store_true",
                        help="Chạy lại G1 đầy đủ nhưng KHÔNG tra PubMed — dùng mẫu effect size đã lưu ở G1_checkpoint")
    parser.add_argument("--dung-lai-ho-tro", action="store_true",
                        help="Dựng lại A1b/A2b/A13/A13b từ dữ liệu đã lưu (không tra PubMed, không sinh lại A2)")
    args = parser.parse_args()
    if args.repo_root:
        global _REPO_ROOT
        _REPO_ROOT = Path(args.repo_root).resolve()
    import so_khoa as SK  # noqa: PLC0415 — chặn ghi đè cổng đang KHOÁ (sổ khoá; CAPA-20261202-01)
    SK.dung_neu_cong_khoa(_thu_muc_de_tai(re.sub(r'[^\w\-]', '_', args.study.strip().replace(" ", "-"))), "G1")
    import cua_vao_cong as CV  # noqa: PLC0415 — cửa vào chung G0–G10 (06/12/2026): đầu vào sai hợp đồng ⇒ dừng TRƯỚC mọi bước ghi
    CV.chan_neu_loi(_thu_muc_de_tai(re.sub(r'[^\w\-]', '_', args.study.strip().replace(" ", "-"))), "G1")
    if args.dung_lai_ho_tro:
        _ma = re.sub(r'[^\w\-]', '_', args.study.strip().replace(" ", "-"))
        return dung_lai_ho_tro(_ma, _thu_muc_de_tai(_ma))

    if args.email:
        os.environ["NCBI_EMAIL"] = args.email
        # `settings` có thể đã dựng lúc import — chỉ gán biến môi trường thì --email vô tác dụng (27/09/2026)
        from app.config import settings as _cau_hinh
        _cau_hinh.ncbi_email = args.email

    run_date = datetime.now().strftime("%Y-%m-%d %H:%M")
    study = re.sub(r'[^\w\-]', '_', args.study.strip().replace(" ", "-"))

    print(f"\n{'='*65}")
    print(f"  G1 AUTO — {study}")
    print(f"  Thời gian: {run_date}")
    print(f"{'='*65}\n")

    # Đọc G0 checkpoint nếu có
    out_dir = _thu_muc_de_tai(study)
    out_dir.mkdir(parents=True, exist_ok=True)
    g0_cp_path = out_dir / "G0_checkpoint.json"

    g0_gaps = {}
    topic = args.topic or study
    question_type = args.question_type or "treatment"

    if g0_cp_path.exists():
        print("📂 Bước 1/7: Đọc G0 checkpoint...")
        g0_cp = json.loads(g0_cp_path.read_text(encoding="utf-8"))
        pm = g0_cp.get("pubmed_results", {})
        g0_gaps["n_sr"]             = pm.get("n_sr", 0)
        g0_gaps["n_rct"]            = pm.get("n_rct", 0)
        g0_gaps["n_guide"]          = pm.get("n_guideline", 0)
        g0_gaps["n_recent"]         = pm.get("n_recent", 0)
        g0_gaps["most_recent_year"] = pm.get("most_recent_year")
        g0_gaps["evidence_level"]   = g0_cp.get("evidence_level", "")
        g0_gaps["research_gaps"]    = g0_cp.get("research_gaps", [])
        g0_gaps["design_hint"]      = g0_cp.get("design_suggestion", "")
        # Đọc topic + base_query từ G0 checkpoint (có từ run_g0_auto v2)
        # SỬA: .get("topic", study) không có "or" bọc ngoài — nếu checkpoint
        # có key "topic" nhưng giá trị null, .get() trả None (không dùng
        # default), crash topic[:60] ngay dưới. Bọc "or study" như G2 đã sửa.
        topic = args.topic or (g0_cp.get("topic") or study)
        g0_gaps["base_query"]       = g0_cp.get("base_query", topic)
        print(f"  → G0: {g0_gaps['n_sr']} SR | {g0_gaps['n_rct']} RCT | {g0_gaps['evidence_level']}")
        print(f"  → Topic: {topic[:60]}")
    else:
        print(f"📂 Bước 1/7: Không tìm thấy G0 checkpoint tại {g0_cp_path}")
        print(f"   Tiếp tục với --question-type={question_type}")

    # study_meta là nơi lưu quyết định bền của PI/methodologist. Chỉ điền các
    # khóa còn thiếu; không đè nội dung người dùng đã nhập.
    meta = GC.ensure_study_meta(
        out_dir,
        seed={"title": topic, "topic": topic},
    )

    # VÁ 04/10/2026 (soát từng cổng, G0-06/G1-06): loại câu hỏi bác sĩ đã chốt ở G0 từng bị bỏ qua — mặc định
    # «treatment» dựng đề tài phân tích yếu tố liên quan thành RCT. Không truyền --question-type ⇒ lấy G0 (therapy ≡
    # treatment…); G0 cũng chưa khai ⇒ «treatment» NHƯNG đánh dấu thiết kế mơ hồ để G1/G3 giữ REVIEW.
    question_type_mac_dinh = False
    # VÁ 14/11/2026 (K1): loại câu hỏi TƯỜNG MINH (--question-type hoặc G0 đã chốt) đứng TRÊN từ khoá tên đề tài —
    # infer_study_design chỉ cho từ khoá tinh chỉnh trong nhóm thiết kế hợp với loại câu hỏi đó.
    loai_cau_hoi_da_chot = args.question_type is not None
    # SỬA 14/11/2026 (thẩm định PR #246): loại câu hỏi G0 ĐÃ CHUẨN HOÁ (vd «prediction_model») — đúng loại bộ chấm
    # G1-AUTO-02d đối chiếu — truyền RIÊNG cho infer_study_design. Trước, từ khoá chỉ được đối chiếu với «prognosis» (loại
    # main() hạ xuống để dựng nội dung) ⇒ G0 prediction_model + «tổng quan» suy ra sr_ma rồi tự CHẶN ở 02d, chạy lại vẫn kẹt.
    loai_cau_hoi_doi_chieu = None
    if args.question_type is None:
        _qt_g0 = S.chuan_hoa_question_type(((meta.get("gate_params") or {}).get("G0") or {}).get("question_type"))
        loai_cau_hoi_doi_chieu = _qt_g0
        _qt_g0 = {"prediction_model": "prediction_model" if "prediction_model" in QUESTION_TYPES else "prognosis"}.get(
            _qt_g0, _qt_g0)
        if _qt_g0 in QUESTION_TYPES:
            question_type = _qt_g0
            loai_cau_hoi_da_chot = True
            print(f"  → Loại câu hỏi lấy từ G0 đã chốt: {question_type}")
        else:
            loai_cau_hoi_doi_chieu = None
            question_type_mac_dinh = True
            print("  → ⚠️  G0 chưa chốt loại câu hỏi — tạm dùng «treatment», thiết kế bị đánh dấu MƠ HỒ (REVIEW).")

    # Suy loại thiết kế
    design = infer_study_design(question_type, g0_gaps, topic, loai_cau_hoi_da_chot=loai_cau_hoi_da_chot,
                                loai_cau_hoi_doi_chieu=loai_cau_hoi_doi_chieu)
    if question_type_mac_dinh:
        design = dict(design)
        design["ambiguous"] = True
    # SỬA 2026-07-24 (vòng lặp kiểm tra-hoàn thiện vòng 21, phát hiện HIGH):
    # question_type bị GÁN LẠI CỤC BỘ bên trong infer_study_design() theo từ
    # khóa trong topic (vd topic có "trải nghiệm/rào cản" → đổi cục bộ thành
    # "qualitative") — Python truyền string theo giá trị nên biến question_type
    # Ở ĐÂY không tự đổi theo, dù design["internal_code"] đã đúng. Đồng bộ lại
    # TRƯỚC khi in log/sinh artifact/ghi checkpoint, để 2 trường không còn tự
    # mâu thuẫn trong CÙNG một G1_checkpoint.json.
    question_type = design.get("resolved_question_type", question_type)
    print(f"\n🔬 Bước 2/7: Suy loại thiết kế ({QUESTION_TYPES.get(question_type, question_type)})...")

    # PIN THIẾT KẾ (bác sĩ xác nhận, durable) — study_meta.json['design_code']
    # ghi đè suy luận tự động để CHẠY LẠI KHÔNG DRIFT (vd đề tài hài lòng phải là
    # cross_sectional, không để rơi về placeholder 'cohort'). Đây là quyết định
    # THẬT của bác sĩ, hệ tôn trọng — không tự đổi.
    pinned = _read_pinned_design(out_dir)
    if pinned:
        # 15/11/2026 (thẩm định #277): chỉ ghim CÓ DẤU NGƯỜI mới gỡ cờ thiết kế mơ hồ (skill_standards.ghim_thiet_ke).
        _ghim_co_dau = _ghim_co_dau_nguoi(out_dir)
        design = _apply_design_pin(design, pinned, meta, co_dau_nguoi=_ghim_co_dau)
        if _ghim_co_dau:
            print(f"  → 📌 Dùng THIẾT KẾ PIN từ study_meta.json: {pinned}")
        else:
            print(f"  → ⚠️  study_meta.design_code=«{pinned}» CHƯA có dấu PI (gate_params.G1.design, "
                  "design_confirmed=true hoặc design_code_nguon=\"PI\") — dùng làm thiết kế nhưng KHÔNG gỡ cờ mơ hồ.")
    else:
        raw_pin = _raw_pinned_design(out_dir)
        if raw_pin:
            # Pin của bác sĩ bị từ chối (ngoài 8 mã) — GHI LẠI để bộ chấm G1 chặn, không lặng lẽ thay bằng suy luận.
            design = dict(design)
            design["pin_bi_tu_choi"] = raw_pin
            print(f"  → ⛔ Thiết kế bác sĩ ghim «{raw_pin}» chưa được chuỗi G0–G10 hỗ trợ — G1 sẽ CHẶN (G1-AUTO-02c).")
    for _cb in design.get("tu_khoa_bi_bo_qua") or []:
        print(f"  → ⚠️  {_cb}")
    if design.get("ngoai_chuoi"):
        print(f"  → {TTD.cau_ngoai_chuoi(design['ngoai_chuoi'])}")

    print(f"  → Thiết kế ưu tiên: {design['primary']}")
    print(f"  → Chuẩn báo cáo: {design['reporting_standard']}")
    print(f"  → Chuẩn protocol: {design['protocol_standard']}")

    # Tìm effect size từ PubMed thật
    print("\n📊 Bước 3/7: Trích xuất effect size từ abstracts PubMed...")
    search_query = g0_gaps.get("base_query") or topic
    if args.khong_tra_pubmed:
        # 17/10/2026: dựng lại G1 khi mạng NCBI bị chặn — dùng mẫu effect size ĐÃ LƯU ở lượt G1 trước.
        _cp1 = out_dir / "G1_checkpoint.json"
        _cu = json.loads(_cp1.read_text(encoding="utf-8")) if _cp1.is_file() else {}
        effects = [e for e in _cu.get("effect_size_samples") or [] if isinstance(e, dict)]
        print(f"  → --khong-tra-pubmed: dùng {len(effects)} mẫu effect size đã lưu (không tra PubMed)")
    else:
        effects = search_for_effect_sizes(search_query, study)
    print(f"  → Tìm được {len(effects)} ước lượng effect size từ abstracts thật")
    if effects:
        for e in effects[:3]:
            print(f"     • {e['type']}={e['value']} — PMID:{e['pmid']} ({e['year']})")

    # Sinh artifact G1
    print("\n✍️  Bước 4/7: Sinh artifact G1 (Design + SAP skeleton)...")
    artifact_md = generate_g1_artifact(
        topic,
        study,
        question_type,
        design,
        effects,
        g0_gaps,
        run_date,
        meta=meta,
        out_dir=out_dir,
    )
    md_path = out_dir / f"G1_A2_PROTOCOL_DESIGN_{study}.md"
    # VÁ 04/10/2026 (G1-03): A2 đã bị sửa tay sau lượt trước ⇒ sao lưu trước khi ghi đè.
    G1Q.sao_luu_neu_sua_tay(md_path, G1Q._manifest_luot_truoc(out_dir).get("A2"), artifact_md)
    md_path.write_text(artifact_md, encoding="utf-8", newline="\n")
    print(f"  → Lưu: {md_path}")
    detected_modules = mo_dun_chuyen_biet(topic, meta, out_dir)
    if detected_modules:
        labels = ", ".join(nhan_mo_dun(m, out_dir) for m in detected_modules)
        print(f"  → 🧩 Mô-đun chuyên biệt phát hiện: {labels}")

    # Sinh đầy đủ bộ artifact G1 theo bản đồ A1-A18, không chỉ A2.
    print("\n🧭 Bước 4b/7: Sinh Project Charter, Evidence Ledger, kế hoạch và Risk Register...")
    supporting_paths = G1Q.build_supporting_artifacts(
        study=study,
        topic=topic,
        out_dir=out_dir,
        design=design,
        g0_checkpoint=g0_cp if g0_cp_path.exists() else {},
        effects=effects,
        meta=meta,
        generated_at=run_date,
    )
    for key, path in supporting_paths.items():
        print(f"  → {key}: {path}")
    _xuat_word_ho_tro(supporting_paths)

    # Guardrail
    print("\n🛡️  Bước 5/7: Kiểm guardrail R1-R7...")
    guardrail = guardrail_check_g1(artifact_md, effects, topic, design.get("internal_code", ""))
    for msg in guardrail["warnings"]:
        print(f"  {msg}")
    for err in guardrail["errors"]:
        print(f"  {err}")
    status = "✅ PASS" if guardrail["passed"] else f"⚠ {len(guardrail['errors'])} LỖI"
    print(f"  → Guardrail: {status}")

    # Hợp đồng G1 phân biệt "máy đã sinh/kiểm" với "người thật đã xác nhận".
    artifact_paths = {"A2": md_path, **supporting_paths}
    artifact_texts = {
        key: path.read_text(encoding="utf-8")
        for key, path in artifact_paths.items()
    }
    evidence_identifiers = G1Q.collect_evidence_identifiers(
        out_dir,
        g0_cp if g0_cp_path.exists() else {},
        effects,
    )
    quality_gate = G1Q.evaluate_g1_quality(
        design=design,
        artifact_texts=artifact_texts,
        artifact_paths=artifact_paths,
        g0_checkpoint=g0_cp if g0_cp_path.exists() else {},
        meta=meta,
        evidence_identifiers=evidence_identifiers,
        guardrail_passed=guardrail["passed"],
        # VÁ 04/10/2026 (G0-01/G1-04): tiền đề G0 CHẤM SỐNG, không tin trạng thái lưu.
        g0_song=G1Q.CS.trang_thai_song("G0", study, out_dir),
    )
    quality_gate["artifact_manifest_luc_sinh"] = quality_gate.get("artifact_manifest") or {}
    quality_report_path = G1Q.write_quality_report(study, out_dir, quality_gate)
    print(f"  → G1 quality status: {quality_gate['status']}")
    print(f"  → Báo cáo: {quality_report_path}")

    # Xuất DOCX
    print("\n📄 Bước 6/7: Xuất DOCX...")
    docx_path = export_docx_g1(artifact_md, study, out_dir)
    if docx_path:
        print(f"  → Lưu: {docx_path}")

    # Checkpoint
    print("\n💾 Bước 7/7: Ghi checkpoint G1...")
    specialist_modules = mo_dun_chuyen_biet(topic, meta, out_dir)
    cp_path = write_g1_checkpoint(
        study, out_dir, question_type, design, effects, guardrail, md_path, docx_path,
        specialist_modules=specialist_modules,
        supporting_artifacts=supporting_paths,
        quality_gate=quality_gate,
        quality_report_path=quality_report_path,
        meta=meta,
    )
    print(f"  → Lưu: {cp_path}")

    # Tóm tắt
    print(f"\n{'='*65}")
    if quality_gate["status"] == G1Q.STATUS_CONFIRMED:
        print(f"  ✅ G1 ĐÃ XÁC NHẬN ĐỦ TIÊU CHÍ — {study}")
    elif quality_gate["status"] == G1Q.STATUS_DRAFT_READY:
        print(f"  🟡 G1 DỰ THẢO ĐÃ SẴN SÀNG ĐỂ NGƯỜI THẬT RÀ — {study}")
    else:
        print(f"  🚧 G1 CHƯA ĐẠT KIỂM TỰ ĐỘNG — {study}")
    print(f"{'='*65}")
    print(f"\n  📁 Đầu ra: {out_dir}/")
    print(f"  📝 A2 Markdown: {md_path.name}")
    if docx_path:
        print(f"  📄 A2 DOCX:     {docx_path.name}")
    print(f"  🔬 Thiết kế:   {design['primary']}")
    print(f"  📊 Effect sizes: {len(effects)} từ PubMed thật")
    print(f"  🔴 Guardrail:  {status}")
    print(f"  🧭 G1 quality: {quality_gate['status']}")
    if quality_gate["pending_actions"]:
        print("\n  VIỆC CÒN LẠI TRƯỚC KHI ĐƯỢC GHI PASS_G1_CONFIRMED:")
        for i, action in enumerate(quality_gate["pending_actions"], 1):
            print(f"  {i}. {action}")
    else:
        print(f"\n  Bước kế: chạy G2/G3 theo điều phối của đề tài {study}.")
    print("\n  Cần bác sĩ kiểm chứng.")
    print(f"{'='*65}\n")

    # Vá 2026-07-11 (vòng 9): trước đây banner "HOÀN THÀNH" in vô điều kiện + exit code
    # luôn 0 dù guardrail có lỗi thật — checkpoint ĐÃ ghi đúng, nhưng process exit code
    # không phản ánh, nên chạy trực tiếp (không qua run_pipeline.py) sẽ tưởng nhầm là
    # xong. Đối xứng cách G3/G4/G9 đã làm.
    if (
        not guardrail["passed"]
        or quality_gate["status"] == G1Q.STATUS_BLOCKED
    ):
        raise SystemExit(GC.EXIT_GUARDRAIL_FAIL)

    return {
        "gate": "G1", "status": quality_gate["status"],
        "design": design["primary"],
        "n_effects": len(effects),
    }


if __name__ == "__main__":
    import moi_truong_venv as _MV  # bảo đảm Python đủ thư viện: thiếu ⇒ chạy lại bằng ~/.ebm-venv (18/11/2026)
    _MV.dam_bao_moi_truong(__file__)
    main()
