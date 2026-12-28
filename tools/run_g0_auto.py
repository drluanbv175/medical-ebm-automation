"""
run_g0_auto.py — TỰ ĐỘNG HÓA CỔNG G0: Câu hỏi nghiên cứu + Evidence thật

Bác sĩ chỉ cần:
    python tools/run_g0_auto.py --topic "Hiệu quả ức chế SGLT2 trong suy tim HFpEF" \\
        --study "SGLT2-HFpEF-2026"

Hệ thống tự động:
  1. Xây dựng truy vấn PubMed từ topic (VI→EN tự động)
  2. Tìm kiếm THẬT trên PubMed: SR/MA, RCT, Guideline, Observational, 5 năm gần đây
  3. Tra ĐĂNG KÝ nghiên cứu đang tiến hành (ClinicalTrials.gov API v2)
  4. Tổng hợp bằng chứng hiện có (số hit thật, thiết kế, năm gần nhất)
  5. Phân tích khoảng trống nghiên cứu dựa trên kết quả thật
  6. Sinh khung artifact A1 (PICO · giả thuyết · FINER · bằng chứng · khoảng trống ·
     thiết kế gợi ý + chuẩn báo cáo dự kiến)
  7. Kiểm guardrail R1–R7 + chấm hợp đồng chất lượng (g0_quality_gate.py)
  8. Xuất DOCX + JSON checkpoint + G0_QUALITY_REPORT.{json,md}

★ NÓI ĐÚNG MỨC (sửa 2026-07-27): dòng này TỪNG ghi "bác sĩ chỉ cần XÁC NHẬN PICO (không
điền lại từ đầu)" — SAI. Hệ KHÔNG suy ra PICO: mọi ô P/I/C/O trong artifact A1 là placeholder
("[suy ra từ topic: …]", "[CẦN BÁC SĨ ẤN ĐỊNH]"), bác sĩ phải TỰ VIẾT toàn bộ. Thứ G0 thật
sự làm là dựng NỀN BẰNG CHỨNG cho bác sĩ viết PICO: tìm thật trên PubMed, đếm thật số hit,
và chỉ ra khoảng trống. Đó vẫn là việc có giá trị — nhưng không phải việc điền PICO.

★ SỬA 2026-07-28: bước "8. Ghi vào sổ cái (so-cai-ghi-nho trigger)" đã bị BỎ khỏi danh
sách trên vì KHÔNG CÓ dòng code nào làm việc đó — script không đọc cũng không ghi sổ cái
nào. Đây đúng kiểu docstring hứa một việc hệ không làm; giữ lại thì lần đọc sau sẽ tưởng
sổ cái đã được cập nhật tự động.

★ NƠI CHỐT CÂU HỎI (2026-07-28): là `exports/<study>/study_meta.json → gate_params.G0`,
KHÔNG phải file .md (file .md bị ghi đè mỗi lần chạy lại — nay có sao lưu .bak-* trước
khi đè). Chấm lại mà không gọi PubMed: `python tools/g0_quality_gate.py --study <mã>`.

★ VỀ TRA ĐĂNG KÝ (2026-07-28, gộp cùng ngày): thân hàm check_trial_registry() nay nằm ở
`tools/trial_registry.py` và ĐƯỢC G2 DÙNG CHUNG (trước đó G2 có bản urllib riêng, gửi
truy vấn tiếng Việt bỏ dấu nên gần như luôn trả 0 — xem docstring module đó). Vẫn gọi
thẳng ClinicalTrials.gov API v2 qua HttpClient thay vì dùng app/sources/clinicaltrials.py
(ClinicalTrialsClient) — CÓ CHỦ Ý: client dùng chung KHÔNG trả `overallStatus`, mà trạng
thái tuyển bệnh mới là thứ trả lời được câu "có ai ĐANG làm không". Sửa client dùng chung
sẽ đụng mọi nơi khác đang dùng nó. Nếu sau này client được mở rộng để trả overallStatus
và totalCount thì nên gộp nốt đường này vào đó.

Yêu cầu: NCBI_EMAIL trong .env (miễn phí, không cần API key trả tiền)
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
from typing import Optional

for _s_r4 in (_sys_r4.stdout, _sys_r4.stderr):
    try:
        _s_r4.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

# Thêm thư mục cha vào sys.path để import app modules
_REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(_REPO_ROOT))

if __name__ == "__main__":
    # 18/11/2026: chạy trực tiếp ⇒ bảo đảm Python đủ thư viện TRƯỚC khi nạp app.sources.pubmed (cần defusedxml) —
    # python3 hệ thống thiếu ⇒ chạy lại bằng ~/.ebm-venv; không chuyển được ⇒ thoát mã 2, không ghi gì.
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import moi_truong_venv as _MV  # noqa: E402

    _MV.dam_bao_moi_truong(__file__)

# NCBI_EMAIL do app.config tự đọc (biến môi trường → kho secrets ngoài git → .env). Bỏ email cá nhân gài mặc định
# (27/09/2026): repo công khai, và email gài trước khi import app.config còn ĐÈ giá trị bác sĩ khai trong kho secrets.
# Thiếu email ⇒ PubMedClient trả bản ghi GIẢ LẬP ⇒ §3 của A1 tự gắn nhãn giả lập (xem _ly_do_gia_lap).
if not os.environ.get("USE_MOCK_SOURCES"):
    os.environ["USE_MOCK_SOURCES"] = "false"

from app.sources.pubmed import OBSERVATIONAL_FILTER as PM_OBSERVATIONAL_FILTER  # noqa: E402
from app.sources.pubmed import PUBTYPE_FILTER as PM_PUBTYPE_FILTER  # noqa: E402
from app.sources.pubmed import PubMedClient  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))  # thư mục tools/
import g0_quality_gate as G0Q  # noqa: E402  (hợp đồng CHẤT LƯỢNG riêng G0)
import g0_tong_hop as GT  # noqa: E402  (phần ĐỌC BÀI do agent G0-T3/T4 soạn — 10/10/2026)
import gate_contract as GC  # noqa: E402  (hợp đồng DỪNG + study_meta dùng chung)
import khung_de_tai as KD  # noqa: E402  (K4: truy vấn từ khái niệm PI khai)
import trial_registry as TR  # noqa: E402  (tra ClinicalTrials.gov — dùng chung với G2)

# ════════════════════════════════════════════════════════════════════════════
# 1. TỪ ĐIỂN VI → EN (thuật ngữ y khoa thường gặp)
# ════════════════════════════════════════════════════════════════════════════

VI_EN_TERMS: dict[str, str] = {
    # 15/11/2026 (bác sĩ duyệt — đồng bộ xuyên cổng): khái niệm NGHIÊN CỨU phổ biến. Thiếu «tuân thủ» ⇒ chủ đề «tuân thủ
    # dùng thuốc hạ áp…» rút còn `hypertension treatment` (1/86 bài liên quan) mà G0 vẫn PASS. Cụm dài đặt TRƯỚC cụm
    # ngắn (dedup theo thứ tự). Đề tài có query_en do PI viết không bị ảnh hưởng (query_en thắng).
    "tuân thủ dùng thuốc": "medication adherence",
    "tuân thủ điều trị": "treatment adherence",
    "tuân thủ": "adherence",
    "hài lòng": "satisfaction",
    "chất lượng cuộc sống": "quality of life",
    "kiến thức": "knowledge",
    "thuốc hạ áp": "antihypertensive agents",
    # 15/11/2026 (giả lập 8 thiết kế): can thiệp «tin nhắn nhắc uống thuốc» chỉ ánh xạ được «antihypertensive agents»
    # (thuốc được nhắc, không phải can thiệp) ⇒ G0-AUTO-08 báo thiếu I dù truy vấn PI phủ đúng SMS/text messaging.
    "tin nhắn": "text messaging",
    "nhắn tin": "text messaging",
    # Tim mạch
    "suy tim": "heart failure",
    "hfpef": "HFpEF",
    "hfref": "HFrEF",
    "rung nhĩ": "atrial fibrillation",
    "nhồi máu cơ tim": "myocardial infarction",
    "bệnh động mạch vành": "coronary artery disease",
    "tăng huyết áp": "hypertension",
    "đột quỵ": "stroke",
    "thuyên tắc phổi": "pulmonary embolism",
    # Nội tiết
    "đái tháo đường": "diabetes mellitus",
    "đtđ type 2": "type 2 diabetes",
    "đtđ type 1": "type 1 diabetes",
    "cường giáp": "hyperthyroidism",
    "suy giáp": "hypothyroidism",
    "hội chứng chuyển hóa": "metabolic syndrome",
    "béo phì": "obesity",
    "loãng xương": "osteoporosis",
    # Thuốc/can thiệp
    "ức chế sglt2": "SGLT2 inhibitors",
    "sglt2": "SGLT2 inhibitors",
    "metformin": "metformin",
    "statin": "statins",
    "ức chế ace": "ACE inhibitors",
    "ức chế men chuyển": "ACE inhibitors",
    "chẹn beta": "beta blockers",
    "chẹn kênh canxi": "calcium channel blockers",
    "kháng sinh": "antibiotics",
    "insulin": "insulin therapy",
    "glucagon": "glucagon",
    "ức chế dipeptidyl peptidase": "DPP-4 inhibitors",
    "dpp-4": "DPP-4 inhibitors",
    "glp-1": "GLP-1 receptor agonists",
    "corticosteroid": "corticosteroids",
    "ức chế tnf": "TNF inhibitors",
    # Hô hấp
    "copd": "COPD",
    "hen phế quản": "asthma",
    "viêm phổi": "pneumonia",
    "lao phổi": "tuberculosis",
    # Tiêu hóa
    "viêm loét dạ dày": "peptic ulcer disease",
    "viêm gan": "hepatitis",
    "xơ gan": "liver cirrhosis",
    "viêm ruột": "inflammatory bowel disease",
    # Thận
    "suy thận": "chronic kidney disease",
    "ckd": "chronic kidney disease",
    "thận hư": "nephrotic syndrome",
    # Ung thư
    "ung thư phổi": "lung cancer",
    "ung thư vú": "breast cancer",
    "ung thư đại tràng": "colorectal cancer",
    "ung thư dạ dày": "gastric cancer",
    # THÊM 2026-07-02: các thuật ngữ cho 6 chuyên khoa mới thêm ở G5 — thiếu
    # mục này khiến G0 trả 0 kết quả PubMed cho câu hỏi tiếng Việt tự nhiên
    # (vd "đau lưng mạn tính"/"vật lý trị liệu"), phát hiện bởi agent kiểm
    # định độc lập khi test tích hợp chuyên khoa musculoskeletal_pain.
    # Cơ xương khớp / Đau mạn
    "đau mạn": "chronic pain",
    "đau lưng mạn tính": "chronic low back pain",
    "đau lưng": "low back pain",
    "đau khớp": "arthralgia",
    "viêm khớp": "arthritis",
    "thoái hóa khớp": "osteoarthritis",
    "vật lý trị liệu": "physical therapy",
    "opioid": "opioid",
    # Tâm thần
    "trầm cảm": "depression",
    "lo âu": "anxiety",
    "rối loạn lo âu": "anxiety disorder",
    "rối loạn trầm cảm": "depressive disorder",
    "ssri": "SSRI",
    "liệu pháp tâm lý": "psychotherapy",
    # Thần kinh — đột quỵ (bổ sung, "đột quỵ" đã có sẵn ở nhóm Tim mạch)
    "nhồi máu não": "cerebral infarction",
    "xuất huyết não": "intracerebral hemorrhage",
    "tai biến mạch máu não": "cerebrovascular accident",
    "kháng kết tập tiểu cầu": "antiplatelet therapy",
    # Tiêu hóa (bổ sung — "viêm gan"/"xơ gan"/"viêm ruột" đã có sẵn)
    "viêm loét đại tràng": "ulcerative colitis",
    "crohn": "Crohn disease",
    "trào ngược dạ dày": "gastroesophageal reflux disease",
    "trào ngược": "gastroesophageal reflux",
    "xơ gan mất bù": "decompensated cirrhosis",
    "xuất huyết tiêu hóa": "gastrointestinal bleeding",
    # Hô hấp (bổ sung — "copd"/"hen phế quản" đã có sẵn)
    "đợt cấp copd": "COPD exacerbation",
    "khó thở mạn": "chronic dyspnea",
    # Thận (bổ sung — "suy thận"/"ckd" đã có sẵn)
    "bệnh thận mạn": "chronic kidney disease",
    "lọc máu": "hemodialysis",
    "chạy thận": "dialysis",
    "albumin niệu": "albuminuria",
    # Thiết kế nghiên cứu (không dùng trong query)
    "hiệu quả": "",
    "điều trị": "treatment",
    "phòng ngừa": "prevention",
    "tiên lượng": "prognosis",
    "chẩn đoán": "diagnosis",
    "tầm soát": "screening",
}

#: Chữ nói loại việc, không nói chủ đề (nhóm cuối của từ điển). Câu tìm chỉ còn các chữ này là CHƯA DỊCH ĐƯỢC. Đo 28/12/2026 trên tám
#: chủ đề của canary: «thuốc ức chế bơm proton kéo dài và nguy cơ gãy xương…» rút còn đúng «treatment», G0 vẫn dựng nền chứng cứ từ đó.
_CHU_KHONG_NOI_CHU_DE = frozenset({"treatment", "prevention", "prognosis", "diagnosis", "screening"})
NGUON_CHUA_DICH = "chua_dich_duoc"
#: MỘT âm tiết tiếng Việt không dấu. Chữ đầu câu «Suy tim…», «Hen phế quản…» từng bị giữ như từ tiếng Anh ⇒ PubMed tra
#: «asthma Hen» (AND). Chữ viết tắt (THA, SGLT2) không qua luật này.
_AM_TIET_VIET_RE = re.compile(r"(?:ngh?|gh?|[ckt]h|nh|ph|qu|tr|[bcdhklmnrstvx])?[aeiouy]{1,3}(?:ch|n[gh]?|[cmpt])?")

# ════════════════════════════════════════════════════════════════════════════
# 2. XÂY DỰNG TRUY VẤN PUBMED
# ════════════════════════════════════════════════════════════════════════════

_VI_DIACRITICS = re.compile(
    r'[àáạảãâầấậẩẫăằắặẳẵèéẹẻẽêềếệểễìíịỉĩòóọỏõôồốộổỗơờớợởỡ'
    r'ùúụủũưừứựửữỳýỵỷỹđ]', re.IGNORECASE
)


def _is_vietnamese_topic(topic: str) -> bool:
    """Nhận diện topic có phải tiếng Việt (có dấu) hay không."""
    return bool(_VI_DIACRITICS.search(topic))


def _truncate_at_word(text: str, max_len: int) -> str:
    """Cắt chuỗi tại ranh giới từ (không cắt giữa từ) + thêm '...' nếu bị cắt."""
    if len(text) <= max_len:
        return text
    cut = text[:max_len].rsplit(" ", 1)[0]
    return (cut or text[:max_len]) + "..."


def _warn_if_topic_collision(out_dir: "Path", new_topic: str) -> None:
    """Cảnh báo (KHÔNG chặn) nếu --study trùng thư mục đã có G0_checkpoint.json
    nhưng topic lệch xa — dấu hiệu gõ nhầm mã đề tài, sắp âm thầm trộn 2 đề tài
    khác nhau vào cùng 1 thư mục exports/<study>/. Không dùng để phát hiện
    "chạy lại G0 với topic diễn đạt lại" (similarity cao) — chỉ bắt trường hợp
    lệch RÕ RỆT (< 40% giống nhau theo SequenceMatcher, ngưỡng thận trọng để
    tránh cảnh báo giả khi bác sĩ chỉ sửa vài chữ)."""
    cp_path = out_dir / "G0_checkpoint.json"
    if not cp_path.exists():
        return
    try:
        old = json.loads(cp_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return
    old_topic = str(old.get("topic") or "").strip()
    if not old_topic:
        return
    import difflib
    ratio = difflib.SequenceMatcher(None, old_topic.lower(), new_topic.strip().lower()).ratio()
    if ratio < 0.4:
        print(
            "\n⚠️  CẢNH BÁO — MÃ ĐỀ TÀI CÓ THỂ BỊ TRÙNG NHẦM:\n"
            f"  Thư mục exports/{out_dir.name}/ ĐÃ có đề tài với topic:\n"
            f"    \"{old_topic[:120]}{'...' if len(old_topic) > 120 else ''}\"\n"
            f"  Nhưng topic BẠN vừa nhập lại KHÁC HẲN:\n"
            f"    \"{new_topic[:120]}{'...' if len(new_topic) > 120 else ''}\"\n"
            f"  (độ giống nhau ~{ratio*100:.0f}%)\n"
            "  Nếu đây là 2 đề tài KHÁC NHAU, dùng --study khác để tránh trộn dữ liệu.\n"
            "  Nếu bạn đang diễn đạt lại CÙNG một đề tài, có thể bỏ qua cảnh báo này.\n"
        )


def _reject_empty_topic(topic: str) -> None:
    """DỪNG ngay nếu topic rỗng/toàn khoảng trắng.

    VÁ 2026-07-27 (kiểm định độc lập): `--topic ""` làm truy vấn thành "() AND (bộ lọc)",
    PubMed trả 1.139.330 hit, G0 liệt kê 50 bài hoàn toàn không liên quan dưới tiêu đề
    "BẰNG CHỨNG HIỆN CÓ (THẬT)", guardrail in ✅ PASS và exit 0. Một cổng khởi đầu nghiên
    cứu KHÔNG được phép báo "hoàn thành" khi chưa có đề tài."""
    if not (topic or "").strip():
        print("🚧 G0 DỪNG: --topic rỗng. Không thể tìm bằng chứng cho một đề tài chưa có tên.")
        print("   (Trước bản vá 2026-07-27: trả ~1,1 triệu hit không liên quan rồi vẫn báo")
        print("    HOÀN THÀNH — đúng kiểu 'thành công giả'.)")
        raise SystemExit(GC.EXIT_BLOCKED)


def _dung_vi_chua_dich(study: str, topic: str, chu_chung: str) -> int:
    """Dừng G0 TRƯỚC khi tra: ghi checkpoint BLOCKED + needs_input (cùng hợp đồng với topic rỗng), không sinh A1.

    Tra bằng câu tiếng Việt hay bằng «treatment» rồi viết «không thấy SR/RCT» là kết luận từ một câu tìm không hỏi chủ đề."""
    out_dir = _thu_muc_de_tai(study)
    out_dir.mkdir(parents=True, exist_ok=True)
    thay = f"chỉ nhận ra chữ chung ({chu_chung})" if chu_chung else "không nhận ra chữ nào của chủ đề"
    (out_dir / "G0_checkpoint.json").write_text(json.dumps({
        "study": study, "gate": "G0", "gate_status": "BLOCKED — chủ đề chưa dịch được sang từ khoá PubMed",
        "generated_at": datetime.now().isoformat(), "topic": topic, "base_query": "",
        "core_value": GC.core_value("n_pmids", 0, is_empty=True),
        "needs_input": GC.needs_input(
            GC.REASON_MISSING_PUBMED,
            f"G0 CHƯA TRA PubMed: từ điển của máy {thay}. Cần TỪ KHÓA TIẾNG ANH phủ P · I/E · O — agent "
            "thu-thu-tai-lieu viết query_en (hoặc khai gate_params.G0.khai_niem_tim_kiem) rồi chạy lại.",
            f'python tools/run_g0_auto.py --study {study} --topic "{topic}" --query-en "<từ khóa tiếng Anh>"',
            must_not_fabricate=["PMID"], study_meta_patch={"query_en": "<từ khóa PubMed tiếng Anh>"}),
        "guardrail": {"passed": False, "n_errors": 1,
                      "errors": ["R1 🔴 Chưa tra PubMed — chưa có từ khoá tiếng Anh nói đúng chủ đề"]},
        "disclaimer": "Cần bác sĩ kiểm chứng.",
    }, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n")
    GC.ensure_study_meta(out_dir, seed={"title": topic, "topic": topic})
    print("  🚧 G0 DỪNG: chủ đề chưa dịch được sang từ khoá PubMed — cần --query-en (hệ KHÔNG dựng nền chứng cứ từ câu tìm "
          "lạc đề).")
    return GC.EXIT_BLOCKED


def build_pubmed_query(topic: str, query_en: Optional[str] = None,
                       meta: Optional[dict] = None) -> dict[str, str]:
    """Chuyển topic (VI hoặc EN) thành bộ truy vấn PubMed đa chiều.

    Thứ tự nguồn truy vấn (15/11/2026, K4 giả lập lần 3): query_en PI viết > khái niệm PI khai
    (gate_params.G0.khai_niem_tim_kiem — khung_de_tai.truy_van_tu_khai_niem: OR trong khái niệm, AND giữa các khái niệm)
    > chủ đề tiếng Anh nguyên văn > từ điển VI→EN trên chủ đề VÀ các trường P · I/E · O của G0 (trước đây chỉ trên chủ
    đề ⇒ khái niệm chỉ có ở PICO bị rơi). Khoá «nguon» của kết quả cho biết đã dùng nguồn nào; `NGUON_CHUA_DICH` =
    từ điển không nhận ra chữ nào nói chủ đề ⇒ không có câu tìm (không có khoá broad/sr_ma/…), nơi gọi dừng xin query_en.

    Trả về dict: {query_type: query_string}.
    DỪNG ngay nếu topic rỗng (xem _reject_empty_topic).

    (Sửa 2026-07-28: lời gọi _reject_empty_topic từng đứng TRƯỚC chuỗi này, biến
    docstring thành một biểu thức chuỗi vô nghĩa giữa thân hàm — `help()` và mọi
    công cụ đọc docstring đều thấy hàm này không có tài liệu.)
    """
    _reject_empty_topic(topic)
    # Phòng thủ: --topic là required=True qua CLI nên None không xảy ra qua
    # đường chính, nhưng hàm này có thể được gọi trực tiếp (import module,
    # test, script khác) với topic=None — coerce về "" để không crash tại
    # _is_vietnamese_topic()/re.search().
    topic = topic or ""
    tu_khai_niem = KD.truy_van_tu_khai_niem(meta or {})
    nguon = "query_en"
    if query_en:
        base = query_en
    elif tu_khai_niem:
        base, nguon = tu_khai_niem, "khai_niem_tim_kiem"
    elif not _is_vietnamese_topic(topic):
        nguon = "chu_de_tieng_anh"
        # SỬA: trước đây topic tiếng Anh vẫn bị đưa qua vòng lặp trích từ khóa
        # VI_EN_TERMS — nếu dù chỉ 1 từ khóa khớp bừa (vd "statin" khớp
        # substring bên trong câu tiếng Anh), TOÀN BỘ câu hỏi bị rút gọn còn
        # đúng từ đó, làm mất "primary prevention of cardiovascular disease".
        # Topic đã là tiếng Anh (PubMed index tiếng Anh) → dùng nguyên văn,
        # không cần dịch/trích xuất gì thêm.
        base = topic
    else:
        # Tự động dịch từ VI → EN (có dedup) — chủ đề TRƯỚC, rồi P · I/E · O của G0 (K4: khái niệm chỉ có ở PICO).
        nguon = "tu_dien"
        g0 = ((meta or {}).get("gate_params") or {}).get("G0") if isinstance(meta, dict) else None
        g0 = g0 if isinstance(g0, dict) else {}
        van_ban = [topic] + [str(g0.get(k) or "") for k in ("population", "intervention", "exposure",
                                                          "primary_outcome")]
        seen_en: set[str] = set()
        english_terms = []
        for doan in van_ban:
            doan_lower = doan.lower()
            for vi, en in VI_EN_TERMS.items():
                if vi in doan_lower and en and en not in seen_en:
                    english_terms.append(en)
                    seen_en.add(en)
        # Giữ lại từ tiếng Anh/viết tắt trong topic (ALL CAPS hoặc có số)
        for word in re.findall(r'\b[A-Z][A-Za-z0-9-]{2,}\b', topic):
            la_tieng_viet = word[1:].islower() and _AM_TIET_VIET_RE.fullmatch(word.lower())
            if word not in seen_en and len(word) <= 20 and not la_tieng_viet:
                english_terms.append(word)
                seen_en.add(word)
        if all(t in _CHU_KHONG_NOI_CHU_DE for t in english_terms):
            return {"base": topic, "nguon": NGUON_CHUA_DICH, "chu_chung": ", ".join(english_terms)}
        base = " ".join(english_terms)

    # SỬA: "2020:2026[dp]" từng hardcode cứng — script chạy sau 2026 sẽ bỏ
    # sót mọi bài xuất bản 2027+ trong truy vấn "gần đây", làm n_recent luôn
    # thấp giả tạo. Dùng năm hiện tại - 5 → năm hiện tại.
    this_year = datetime.now().year
    queries = {
        "broad": base,
        "sr_ma": f"{base} AND (systematic review[pt] OR meta-analysis[pt])",
        "rct": f"{base} AND randomized controlled trial[pt]",
        "guideline": f"{base} AND (guideline[pt] OR practice guideline[pt])",
        # VÁ 2026-07-27: thêm nhánh QUAN SÁT. Trước đây G0 chỉ hỏi SR/RCT/guideline nên
        # mù với cohort/case-control/cắt ngang — đúng loại thiết kế của phần lớn đề tài
        # bệnh viện (kể cả đề tài hài lòng người bệnh của chính dự án này).
        "observational": base,
        "recent_5yr": f"{base} AND {this_year - 5}:{this_year}[dp]",
    }
    return {"base": base, "nguon": nguon, **queries}


# ════════════════════════════════════════════════════════════════════════════
# 3. TÌM KIẾM PUBMED THẬT (đa chiều)
# ════════════════════════════════════════════════════════════════════════════

# Danh sách nhánh PHẢI tra được số hit thật thì mới được nói "số hit THẬT".
# Dùng DANH SÁCH MONG ĐỢI (không dùng "những khóa có mặt") để một nhánh chết
# hoàn toàn không thể lặng lẽ biến mất khỏi phép kiểm — xem analyze_evidence_gaps.
EXPECTED_COUNT_BRANCHES = ("sr_ma", "rct", "guideline", "observational", "recent")


def run_pubmed_searches(queries: dict[str, str], max_per_query: int = 15) -> dict:
    """
    Chạy nhiều truy vấn PubMed, trả về kết quả phân loại.
    Rate limit: ~1 request/giây (NCBI etiquette không có API key).
    """
    client = PubMedClient()
    # recent KHÔNG dedup (cần biết bao nhiêu bài mới 2020+, kể cả trùng với SR/RCT)
    results = {"sr_ma": [], "rct": [], "guideline": [], "observational": [],
               "recent": [], "all_pmids": set(),
               "true_counts": {},   # khởi tạo sẵn: nhánh ném exception vẫn đọc được
               "query_errors": {},
               # VÁ 09/10/2026 (hội đồng BD-G0-T2): chiến lược tìm THEO TỪNG NHÁNH — trước đây G0_pubmed_raw.json
               # chỉ có danh sách bài, không ai tái lập/thẩm định được lượt tìm (PRISMA-S: CSDL, chuỗi, bộ lọc,
               # ngày tra, giới hạn số bài).
               "provenance": {}}
    total_found = 0

    # Map query type → (result_key, max_n, dedup?)
    query_map = {
        "sr_ma":      ("sr_ma",      max_per_query, True),
        "rct":        ("rct",        max_per_query, True),
        "guideline":  ("guideline",  5,             True),
        "observational": ("observational", max_per_query, True),
        "recent_5yr": ("recent",     10,            False),  # giữ nguyên để đếm bài mới
    }

    for qtype, (result_key, n, dedup) in query_map.items():
        q = queries.get(qtype, queries["broad"])
        print(f"  🔍 Tìm {qtype} [{n} kết quả]: {q[:80]}...")
        # Nhánh quan sát PHẢI dùng bộ lọc MeSH riêng — PubMed không có
        # [Publication Type] cho cohort/case-control/cắt ngang.
        _filt = (PM_OBSERVATIONAL_FILTER if qtype == "observational"
                 else PM_PUBTYPE_FILTER)
        results["provenance"][qtype] = {
            "nhom_ket_qua": result_key,
            "truy_van": q,
            "bo_loc": _filt,
            # Cùng cách PubMedClient.search/count_hits ghép term gửi esearch.
            "chuoi_hieu_luc": f"({q}) AND {_filt}" if _filt else f"({q})",
            "tran_so_bai": n,
            "loai_trung_pmid": dedup,
        }
        try:
            records = client.search(q, max_results=n, pubtype_filter=_filt)
            # SỐ HIT THẬT (esearch Count) — KHÁC số bài lấy về (bị chặn bởi
            # --max-results). Xem count_hits() và analyze_evidence_gaps().
            results.setdefault("true_counts", {})[result_key] = client.count_hits(
                q, pubtype_filter=_filt)
            new_count = 0
            for r in records:
                if dedup:
                    if r.pmid and r.pmid not in results["all_pmids"]:
                        results[result_key].append(r)
                        results["all_pmids"].add(r.pmid)
                        total_found += 1
                        new_count += 1
                else:
                    # recent: luôn thêm (kể cả trùng PMID) để đếm đúng bài gần đây
                    results[result_key].append(r)
                    if r.pmid and r.pmid not in results["all_pmids"]:
                        results["all_pmids"].add(r.pmid)
                        total_found += 1
                    new_count += 1
            print(f"     → Tìm thấy {len(records)} bài ({new_count} thêm vào)")
            results["provenance"][qtype].update(
                so_hit_that=results["true_counts"].get(result_key), so_bai_lay_ve=len(records),
                pmid_lay_ve=[r.pmid for r in records if r.pmid])
            # ★ VÁ 2026-07-28 (vòng soi độc lập thứ hai): khối `except` bên dưới là MÃ
            # CHẾT trên đường lỗi mạng — PubMedClient.search() tự bắt mọi exception rồi
            # trả [] ("BỎ QUA nguồn này, KHÔNG bịa mock"), nên guardrail R1B in
            # "✅ Không có truy vấn PubMed nào lỗi" ngay giữa một sự cố mất mạng hoàn
            # toàn. Dấu hiệu nhận biết THẬT của nhánh hỏng: không lấy được bài NÀO **và**
            # cũng không tra được số hit. Một chủ đề thật sự không có bài vẫn tra ra
            # count = 0 (int), nên hai điều kiện này không lẫn với nhau.
            if not records and results["true_counts"].get(result_key) is None:
                results["query_errors"][qtype] = (
                    "0 bài lấy về VÀ không tra được số hit — nghi lỗi mạng/rate-limit "
                    "hoặc đang chạy chế độ mock, KHÔNG kết luận là 'không có bài nào'"
                )
                print(f"     ⚠ Nhánh {qtype}: không lấy được bài nào và không tra được số hit")
        except Exception as e:
            # SỬA: trước đây lỗi mạng/timeout/rate-limit chỉ in ra console rồi
            # bị nuốt hoàn toàn — n_sr/n_rct/evidence_level tính SAI (thiếu do
            # lỗi hạ tầng, không phải do thực sự thiếu bằng chứng) mà không có
            # cảnh báo nào lan tới guardrail/checkpoint/bác sĩ. Nay ghi lại lỗi
            # để guardrail cảnh báo rõ "kết quả có thể KHÔNG đầy đủ".
            print(f"     ⚠ Lỗi truy vấn {qtype}: {e}")
            results["query_errors"][qtype] = str(e)
        time.sleep(0.4)  # NCBI rate limit

    # 14/10/2026 (hội đồng BD-G0-T2, việc 3): nhánh KHÔNG LỌC THIẾT KẾ — truy vấn rộng không kèm bộ lọc loại xuất bản/
    # MeSH thiết kế, để PI thấy bộ lọc đã loại những bản ghi nào (đối chiếu recall với bài mốc). Chỉ GHI LẠI số hit + PMID
    # lấy về; KHÔNG gộp vào all_pmids hay nhóm bằng chứng ⇒ dấu vân tay G0 và phân loại chứng cứ giữ nguyên nghĩa.
    q_rong = queries.get("broad") or queries.get("base") or ""
    tran_rong = max_per_query * 2
    results["khong_loc"] = []
    results["provenance"]["khong_loc"] = {
        "nhom_ket_qua": None, "truy_van": q_rong, "bo_loc": None, "chuoi_hieu_luc": f"({q_rong})",
        "tran_so_bai": tran_rong, "loai_trung_pmid": False, "chi_ghi_lai": True,
    }
    try:
        print(f"  🔍 Tìm khong_loc [{tran_rong} kết quả, KHÔNG lọc thiết kế]: {q_rong[:80]}...")
        ban_ghi = client.search(q_rong, max_results=tran_rong, pubtype_filter=None)
        so_hit = client.count_hits(q_rong, pubtype_filter=None)
        results["khong_loc"] = list(ban_ghi)
        results["provenance"]["khong_loc"].update(
            so_hit_that=so_hit, so_bai_lay_ve=len(ban_ghi), pmid_lay_ve=[r.pmid for r in ban_ghi if r.pmid],
            pmid_bo_loc_da_loai=[r.pmid for r in ban_ghi if r.pmid and r.pmid not in results["all_pmids"]])
        if not ban_ghi and so_hit is None:
            results["query_errors"]["khong_loc"] = ("0 bài lấy về VÀ không tra được số hit — nghi lỗi mạng/rate-limit "
                                                    "hoặc chế độ mock, KHÔNG kết luận là 'không có bài nào'")
    except Exception as e:  # noqa: BLE001 — nhánh ghi lại, lỗi không được làm hỏng các nhánh bằng chứng
        print(f"     ⚠ Lỗi truy vấn khong_loc: {e}")
        results["query_errors"]["khong_loc"] = str(e)
    time.sleep(0.4)  # NCBI rate limit

    results["total"] = total_found
    results["all_pmids"] = list(results["all_pmids"])
    return results


# ════════════════════════════════════════════════════════════════════════════
# 3b. TRA ĐĂNG KÝ NGHIÊN CỨU — "câu hỏi này đã có ai ĐANG LÀM chưa?"
# ════════════════════════════════════════════════════════════════════════════

# ★ GỘP 2026-07-28: thân hàm tra đăng ký đã chuyển sang `tools/trial_registry.py`
# để G0 và G2 dùng CHUNG một đường code. Trước đó G2 có bản `urllib` tự viết riêng,
# gửi lên truy vấn tiếng Việt bỏ dấu (gần như luôn 0 kết quả) và không phân biệt
# "đã tra, không có" với "không tra được" — xem docstring của module đó.
# Giữ lại các tên dưới đây làm BÍ DANH: chúng là API công khai của module này
# (test hồi quy và mọi nơi gọi `G0.check_trial_registry` vẫn chạy nguyên như cũ).
CTG_STUDIES_API = TR.CTG_STUDIES_API
CTG_ACTIVE_STATUSES = TR.CTG_ACTIVE_STATUSES
check_trial_registry = TR.check_trial_registry
_format_trial_list = TR.format_trial_list


# ════════════════════════════════════════════════════════════════════════════
# 4. PHÂN TÍCH KHOẢNG TRỐNG TỪ KẾT QUẢ THẬT
# ════════════════════════════════════════════════════════════════════════════

# Thiết kế KHÔNG phân bổ can thiệp — «chưa có RCT» không phải khoảng trống của câu hỏi loại này (VÁ 10/10/2026).
_THIET_KE_KHONG_CAN_THIEP = frozenset({"cross_sectional", "cohort", "case_control", "diagnostic", "qualitative",
                                       "prediction"})


def _thiet_ke_theo_quyet_dinh(meta: Optional[dict]) -> tuple:
    """(mã thiết kế, nguồn) theo QUYẾT ĐỊNH NGƯỜI: thiết kế đã ghim ở G1 → loại câu hỏi đã khai ở G0 (chỉ cặp chắc
    chắn của g0_quality_gate). Chưa có ⇒ (None, "")."""
    if not isinstance(meta, dict):
        return None, ""
    ma = G0Q._thiet_ke_ghim(meta)
    if ma:
        return ma, "thiết kế đã ghim ở G1"
    qt = G0Q.S.chuan_hoa_question_type(G0Q._g0_meta(meta).get("question_type"))
    ma = G0Q._THIET_KE_THEO_LOAI_CAU_HOI.get(qt or "")
    return (ma, f"loại câu hỏi «{qt}» đã khai ở G0") if ma else (None, "")


def analyze_evidence_gaps(results: dict, topic: str,
                          registry: Optional[dict] = None,
                          meta: Optional[dict] = None, base_query: str = "") -> dict:
    """Tổng hợp bằng chứng + phân tích khoảng trống từ kết quả PubMed thật.

    `registry` (tuỳ chọn) là kết quả check_trial_registry(): dùng để KHÔNG kết
    luận "khoảng trống" khi thực tế đang có thử nghiệm tuyển bệnh cho đúng câu
    hỏi đó. Để None thì hàm hoạt động y như trước (giữ nguyên mọi test cũ).

    VÁ 10/10/2026 (hội đồng G0 — biên bản DG G0-T3/G0-T4 của C1a): (a) mọi dòng khoảng trống PHỦ ĐỊNH ghi PHẠM VI
    (PubMed · truy vấn G0) — «chưa có SR/guideline» từng suy từ 0 hit của MỘT truy vấn rồi lan nguyên văn sang sổ
    chứng cứ G1 và đề cương G10, trái văn bản Bộ Y tế mà chính đề cương dẫn; (b) `meta` (study_meta): câu hỏi KHÔNG
    can thiệp (thiết kế đã ghim hoặc loại câu hỏi đã khai) thì không nêu «chưa có RCT» làm khoảng trống và không gợi
    ý RCT/cohort từ số hit; (c) năm mới nhất tính MỌI nhánh đã tải (kể cả quan sát) và nói rõ phạm vi."""
    # ★ VÁ 2026-07-27: ưu tiên SỐ HIT THẬT (esearch Count) thay vì số bài LẤY VỀ.
    # Trước đây n_sr = len(danh sách đã lấy), bị chặn trần bởi --max-results (mặc định 15):
    # một chủ đề có 34 SR/MA và 16 RCT được ghi vào checkpoint là 15/15, nên mọi ngưỡng
    # phân loại đều BÃO HÒA và hệ không phân biệt nổi 3 SR với 3.400 SR. Với một cổng có
    # nhiệm vụ chỉ ra "khoảng trống nghiên cứu", đếm sai bậc độ lớn làm kết luận vô dụng.
    # None = KHÔNG TRA ĐƯỢC (mock/không mạng) — khi đó mới lùi về đếm số bài lấy về, và
    # ghi rõ trong checkpoint để người đọc biết con số nào là ước lượng dưới.
    _tc = results.get("true_counts") or {}

    def _n(key: str) -> int:
        v = _tc.get(key)
        return int(v) if isinstance(v, int) else len(results.get(key, []))

    # ★ VÁ 2026-07-27 (kiểm định độc lập): TRƯỚC ĐÂY dùng any() — chỉ cần MỘT nhánh tra
    # được số thật là cả báo cáo được dán nhãn "số hit THẬT", kể cả khi nhánh khác timeout
    # (rate-limit HTTP 429 xảy ra thật) và lùi về len([]) = 0. Tái hiện: nhánh sr_ma timeout
    # trên "outpatient satisfaction hospital" → in "SR/MA: 0 … (số hit THẬT từ PubMed)"
    # trong khi sự thật là 203, kéo evidence_level từ "MẠNH" xuống "CÓ HẠN" và thêm khẳng
    # định SAI "Chưa có systematic review". Một số 0 BỊA được dán nhãn THẬT là kiểu sai
    # nguy hiểm nhất ở cổng này. Nay all(): chỉ nhận nhãn THẬT khi MỌI nhánh đều tra được.
    #
    # ★ VÁ TIẾP 2026-07-28 (vòng soi độc lập thứ hai): all() ở trên vẫn FAIL-OPEN với
    # khóa VẮNG MẶT. `results["true_counts"][key]` chỉ được gán SAU khi client.search()
    # trả về; nếu nhánh đó ném exception thì khóa không bao giờ tồn tại, `_tc.values()`
    # chỉ còn 4 nhánh int, all() → True, và _n("sr_ma") lùi về len([]) = 0. Tức đúng
    # con số 0 BỊA lại được dán nhãn "số hit THẬT" — nguyên văn lỗi mà bản vá trước
    # định đóng. Nay đối chiếu với DANH SÁCH NHÁNH MONG ĐỢI, không với những gì có mặt.
    _attempted = [_tc.get(k) for k in EXPECTED_COUNT_BRANCHES]
    counts_are_real = all(isinstance(v, int) for v in _attempted)
    # Nhánh nào không tra được số thật thì nêu đích danh, để bác sĩ biết con số nào đáng
    # ngờ — kể cả nhánh vắng mặt hoàn toàn khỏi true_counts.
    counts_unavailable = sorted(
        k for k in EXPECTED_COUNT_BRANCHES if not isinstance(_tc.get(k), int)
    )
    n_sr = _n("sr_ma")
    n_rct = _n("rct")
    n_guide = _n("guideline")
    n_obs = _n("observational")
    n_recent = _n("recent")
    pham_vi = (f"PubMed, truy vấn G0 «{base_query}»" if str(base_query or "").strip()
               else "PubMed, truy vấn G0")
    ma_tk, nguon_tk = _thiet_ke_theo_quyet_dinh(meta)
    khong_can_thiep = ma_tk in _THIET_KE_KHONG_CAN_THIEP

    # Tìm năm gần nhất — MỌI nhánh đã tải (VÁ 10/10/2026: bỏ nhánh quan sát từng in «Không xác định» cạnh bài 2025)
    all_years = []
    for key in ("sr_ma", "rct", "guideline", "recent", "observational"):
        for r in results.get(key, []):
            if r.publication_date and r.publication_date.isdigit():
                all_years.append(int(r.publication_date))
    most_recent = max(all_years) if all_years else None

    # Đánh giá mức độ evidence
    if n_sr >= 3:
        evidence_level = "MẠNH — có SR/MA (theo số hit của bộ lọc, CHƯA sàng lọc mức liên quan)"
        novelty_concern = "⚠ Chủ đề đã có nhiều SR/MA → cần biện minh tính mới rõ ràng"
    elif n_sr >= 1:
        evidence_level = "TRUNG BÌNH — có 1 SR/MA (theo số hit của bộ lọc, CHƯA sàng lọc mức liên quan)"
        novelty_concern = "Có thể cập nhật SR/MA hiện có hoặc nghiên cứu quần thể cụ thể"
    elif n_rct >= 2:
        evidence_level = "CÓ HẠN — có RCT nhưng chưa có SR (theo số hit của bộ lọc, CHƯA sàng lọc mức liên quan)"
        novelty_concern = "Có thể làm SR/MA tổng hợp các RCT này"
    elif n_rct == 1:
        evidence_level = "YẾU — mới 1 RCT (theo số hit của bộ lọc, CHƯA sàng lọc mức liên quan)"
        novelty_concern = "Cơ hội tốt cho RCT mới hoặc cohort tiến cứu"
    elif n_obs >= 10:
        # VÁ 2026-07-27: nhánh MỚI. Trước đây một lĩnh vực có hàng trăm nghiên cứu quan sát
        # nhưng 0 RCT/SR bị báo thẳng là "Khoảng trống lớn — cơ hội nghiên cứu rõ ràng",
        # tức khuyên bác sĩ làm một đề tài đã có rất nhiều người làm.
        evidence_level = (f"CÓ NỀN QUAN SÁT — ~{n_obs} hit của bộ lọc quan sát (CHƯA sàng lọc mức liên quan), "
                          f"không thấy RCT/SR trong {pham_vi}")
        novelty_concern = ("Đã có nhiều nghiên cứu quan sát: KHÔNG phải khoảng trống. Cần đọc "
                           "kỹ nhóm này trước khi biện minh tính mới; hướng khả dĩ là SR/MA "
                           "tổng hợp chúng, hoặc nghiên cứu ở quần thể/bối cảnh chưa được phủ.")
    else:
        evidence_level = "THIẾU — chưa có RCT/SR"
        novelty_concern = ("Chưa thấy RCT/SR. LƯU Ý: kết luận 'khoảng trống' chỉ đáng tin khi "
                           "số hit là số THẬT (xem counts_are_real trong checkpoint) và đã soi "
                           "cả nhánh quan sát — nhiều lĩnh vực lâm sàng không có RCT vì lý do "
                           "đạo đức/thực tế chứ không phải vì chưa ai nghiên cứu.")

    # Nhận diện khoảng trống cụ thể
    gaps = []
    if n_sr == 0:
        gaps.append(f"Không thấy SR/MA trong {pham_vi} — chỉ trong phạm vi một truy vấn, KHÔNG phải kết luận "
                    "«chưa có tổng quan»")
    if n_rct == 0 and not khong_can_thiep:
        gaps.append(f"Không thấy RCT trong {pham_vi} — chỉ trong phạm vi một truy vấn")
    if n_guide == 0:
        gaps.append(f"Không thấy guideline được PubMed đánh chỉ mục ({pham_vi}) — văn bản quy phạm trong nước "
                    "(Bộ Y tế…) và trang hiệp hội KHÔNG nằm trên PubMed: phải rà trước khi kết luận «chưa có»")
    this_year = datetime.now().year
    if most_recent and (this_year - most_recent) > 5:
        gaps.append(f"Bằng chứng mới nhất từ {most_recent} — có thể đã lỗi thời")
    if n_recent == 0:
        # ★ SỬA NHÃN 2026-07-28: nhánh "recent" chạy với PUBTYPE_FILTER (SR/MA/RCT/
        # guideline), KHÔNG phải mọi thiết kế. Câu cũ "Không có nghiên cứu mới trong 5
        # năm gần đây" vì thế là một khẳng định SAI về toàn bộ y văn: một lĩnh vực có
        # 300 cohort công bố năm ngoái vẫn rơi vào nhánh này. Nói đúng phạm vi đo được.
        gaps.append(
            f"Không có SR/MA, RCT hay guideline mới trong 5 năm gần đây "
            f"({this_year - 5}-{this_year}) — nhánh này KHÔNG soi nghiên cứu quan sát"
        )
    if not gaps:
        # ★ SỬA 2026-07-28: câu cũ "Có thể còn khoảng trống về quần thể đặc thù (Việt
        # Nam, khu vực châu Á)" là một khoảng trống BỊA — hệ không tra gì về Việt Nam,
        # không tra gì về châu Á, mà lại in nó dưới tiêu đề "PHÂN TÍCH KHOẢNG TRỐNG (tự
        # động từ evidence thật)". Đúng kiểu khẳng định vô căn cứ mà cổng này phải cấm.
        # SỬA 16/11/2026 (giả lập trọn vòng — tổng quan/định tính): nhãn cũ «[CẦN BÁC SĨ TỰ XÁC ĐỊNH …]» không thuộc
        # bộ nhãn skill ⇒ check_de_cuong R3 chặn G10 của MỌI đề tài mà G0 không thấy khoảng trống; nay dùng quy ước chú
        # thích tự do «[CẦN — …]».
        gaps.append(
            "KHÔNG phát hiện khoảng trống nào từ dữ liệu PubMed đã tra "
            "(đã có SR/MA, RCT, guideline và nghiên cứu mới) — [CẦN — bác sĩ tự xác định "
            "khoảng trống, ví dụ quần thể/bối cảnh chưa được phủ; hệ KHÔNG suy ra được]"
        )

    # Gợi ý thiết kế — thiết kế ĐÃ GHIM / loại câu hỏi ĐÃ KHAI đi trước gợi ý theo số hit (VÁ 10/10/2026)
    if ma_tk:
        design_hint = (f"Thiết kế `{ma_tk}` theo {nguon_tk} — gợi ý máy theo số hit KHÔNG áp dụng "
                       "(G1 quyết định chi tiết)")
    elif n_sr == 0 and n_rct >= 2:
        design_hint = "SR/Meta-analysis (tổng hợp RCT hiện có)"
    elif n_rct == 0:
        design_hint = "RCT ngẫu nhiên có đối chứng HOẶC Cohort tiến cứu"
    elif n_sr >= 3:
        design_hint = "Nghiên cứu phân tích dưới nhóm / quần thể đặc thù / pragmatic trial"
    else:
        design_hint = "RCT HOẶC Cohort tiến cứu đa trung tâm"

    # ★ THÊM 2026-07-28 — TRÙNG LẶP VỚI NGHIÊN CỨU ĐANG TIẾN HÀNH.
    # "Chưa công bố" KHÁC "chưa ai làm". Trước bản này, một chủ đề có 0 RCT đã
    # công bố nhưng 17 thử nghiệm đang tuyển bệnh vẫn được G0 gọi thẳng là
    # "THIẾU — chưa có RCT/SR" kèm khuyến khích làm RCT mới.
    registry_note = None
    if isinstance(registry, dict) and registry.get("checked"):
        n_active = registry.get("n_active")
        n_reg = registry.get("n_trials")
        if isinstance(n_active, int) and n_active > 0:
            registry_note = (
                f"⚠ ClinicalTrials.gov: {n_active} nghiên cứu ĐANG/SẮP TUYỂN cho truy vấn này "
                f"(tổng {n_reg} hồ sơ đăng ký). 'Chưa công bố' KHÔNG có nghĩa 'chưa ai làm' — "
                "đọc các hồ sơ ở §3.6 trước khi biện minh tính mới; nguy cơ trùng đề tài thật."
            )
            # 17/10/2026 (hội đồng G0 C1a): PI đã đánh giá chồng lấn ⇒ đặt ngay cạnh cảnh báo máy, không để PI đọc
            # «nguy cơ trùng» như việc còn treo.
            _cl = (((meta or {}).get("gate_params") or {}).get("G0") or {}).get("registry_overlap_assessment")
            if isinstance(_cl, str) and _cl.strip():
                registry_note += f" — PI ĐÃ ĐÁNH GIÁ chồng lấn (gate_params.G0.registry_overlap_assessment): {_cl.strip()}"
            gaps.append(
                f"Có {n_active} nghiên cứu đang/sắp tuyển trên ClinicalTrials.gov — "
                "cần đối chiếu để tránh trùng lặp (xem §3.6 của G0_A1)"
            )
            novelty_concern = f"{novelty_concern} | {registry_note}"
            # Không để hệ khuyên "làm RCT mới" một cách phẳng khi đang có thử nghiệm
            # tuyển bệnh cho đúng câu hỏi đó.
            if "RCT" in design_hint:
                design_hint = (
                    f"{design_hint} — ⚠ NHƯNG có {n_active} thử nghiệm đang/sắp tuyển: "
                    "đọc §3.6 trước, cân nhắc hợp tác/đa trung tâm hoặc đổi câu hỏi thay "
                    "vì khởi động một thử nghiệm trùng"
                )
        elif isinstance(n_reg, int) and n_reg == 0:
            registry_note = ("ClinicalTrials.gov: 0 hồ sơ đăng ký khớp truy vấn "
                             "(chỉ phủ thử nghiệm; nghiên cứu quan sát thường không đăng ký).")
    elif isinstance(registry, dict):
        registry_note = (
            "⚠ CHƯA TRA ĐƯỢC đăng ký nghiên cứu ("
            f"{registry.get('error') or 'không rõ lý do'}) — kết luận 'tính mới' bên dưới "
            "CHỈ dựa trên bài đã công bố, chưa loại trừ đề tài đang tiến hành."
        )

    return {
        "n_sr": n_sr, "n_rct": n_rct, "n_guide": n_guide, "n_recent": n_recent,
        "n_observational": n_obs,
        # True = các con số trên là SỐ HIT THẬT từ PubMed; False = chỉ đếm được
        # số bài LẤY VỀ (trần --max-results) nên là ƯỚC LƯỢNG DƯỚI, không dùng
        # để kết luận "khoảng trống".
        "counts_are_real": counts_are_real,
        "counts_unavailable": counts_unavailable,
        "most_recent_year": most_recent,
        "evidence_level": evidence_level,
        "novelty_concern": novelty_concern,
        "gaps": gaps,
        "design_hint": design_hint,
        # Đăng ký nghiên cứu — None nghĩa là KHÔNG TRA, khác hẳn 0 nghĩa là đã tra
        # và không có. Hai thứ này trước đây hiển thị y hệt nhau.
        "registry_checked": bool(isinstance(registry, dict) and registry.get("checked")),
        "n_registered": (registry or {}).get("n_trials") if isinstance(registry, dict) else None,
        "n_registered_active": (registry or {}).get("n_active") if isinstance(registry, dict) else None,
        "registry_note": registry_note,
    }


# ════════════════════════════════════════════════════════════════════════════
# 5. SINH ARTIFACT A1 (MARKDOWN)
# ════════════════════════════════════════════════════════════════════════════

def _format_article_list(articles: list, max_show: Optional[int] = None) -> str:
    """Liệt kê bài đã tải. VÁ 10/10/2026 (hội đồng G0, DG G0-T3/T4): mặc định liệt kê ĐỦ — bản cũ cắt còn 5 («… và 7
    bài khác») giấu đúng 4 bài sát đề tài nhất của C1a trong khi G0-HUMAN-06 bảo PI «đọc danh sách PMID ở §3»."""
    if not articles:
        return "  → Không tìm thấy bài nào trên PubMed\n"
    lines = []
    shown = articles if max_show is None else articles[:max_show]
    for i, r in enumerate(shown):
        pmid_str = f"PMID: {r.pmid}" if r.pmid else "PMID: chưa có"
        year = r.publication_date or "?"
        title = (r.title or "Không có tiêu đề")[:200]
        lines.append(f"  {i+1}. {title}\n"
                     f"     {getattr(r, 'authors', None) or 'tác giả: xem trang PubMed'} ({year}). "
                     f"{r.journal_or_organization or ''}\n"
                     f"     {pmid_str} | URL: {r.url or 'N/A'}")
    if len(articles) > len(shown):
        lines.append(f"  ... và {len(articles) - len(shown)} bài khác (đủ danh sách: G0_pubmed_raw.json)")
    return "\n".join(lines) + "\n"


def _ly_do_gia_lap() -> Optional[str]:
    """Vì sao PubMed trả bản ghi GIẢ LẬP (fixture), hoặc None nếu tra thật.

    Khớp ĐÚNG điều kiện của `PubMedClient.search()`: `use_mock` HOẶC thiếu NCBI_EMAIL đều trả fixture. Trước
    27/09/2026 chỉ xét `use_mock_sources` — email cá nhân gài mặc định che khoảng hở đó.
    """
    try:
        from app.config import settings
        if getattr(settings, "use_mock_sources", False):
            return "USE_MOCK_SOURCES=true"
        if not getattr(settings, "ncbi_email", ""):
            return "thiếu NCBI_EMAIL"
        return None
    except Exception:  # noqa: BLE001 — không xác định được thì coi như thật, và
        return None    # các cờ counts_are_real/query_errors vẫn cảnh báo riêng


def _in_mock_mode() -> bool:
    """Đang chạy với nguồn GIẢ LẬP (fixture) thay vì PubMed thật?"""
    return _ly_do_gia_lap() is not None


# Lính canh «không truyền lý do»: lượt tra đầy đủ dùng cấu hình lúc chạy (bản ghi vừa tra ra), lượt DỰNG LẠI truyền lý do
# đọc từ `G0_pubmed_raw.json` (có thể là None = tra thật). Không dùng None làm mặc định vì None mang nghĩa «thật».
_THEO_CAU_HINH = object()
_NHANH_RAW = ("sr_ma", "rct", "guideline", "recent", "observational", "khong_loc")


def _nguon_gia_lap_da_luu(raw: dict) -> Optional[str]:
    """Lý do bản ghi trong `G0_pubmed_raw.json` là GIẢ LẬP, hoặc None nếu lượt tra ĐÃ LƯU là PubMed thật (10/12/2026).

    Lỗi có thật 10/12/2026 (CAPA-20261209-01): dựng lại A1 của C1a và BTM trong một shell đặt USE_MOCK_SOURCES=true đã đổi
    §3 từ «THẬT — từ PubMed» sang «⚠ DỮ LIỆU GIẢ LẬP» cho lượt tra PubMed thật ngày 14/10 và 25/10 — nhãn lấy theo cấu hình
    LƯỢT DỰNG LẠI, không theo lượt tra. Chiều ngược lại còn nguy hiểm hơn: raw từ một lượt giả lập, dựng lại ở máy có
    PubMed thật ⇒ fixture được in «THẬT — PMID được xác minh» (xanh giả). Nhãn phải đi theo NGUỒN GỐC dữ liệu.

    Nguồn sự thật: `search_provenance.nguon_gia_lap` do lượt tra ghi lúc tra (None = thật). Tệp raw cũ (trước 10/12/2026)
    chưa có khoá ⇒ suy từ dữ liệu: mọi PMID nằm trong kho minh hoạ `app.sources._fixtures` (nơi PubMedClient lấy bản ghi
    giả lập) ⇒ giả lập; không có PMID nào ⇒ không xác định được ⇒ coi như KHÔNG thật (không bao giờ xanh khi không đo được).
    """
    sp = raw.get("search_provenance") if isinstance(raw.get("search_provenance"), dict) else {}
    if "nguon_gia_lap" in sp:
        v = sp.get("nguon_gia_lap")
        if v is None:
            return None
        return v.strip() if isinstance(v, str) and v.strip() else "search_provenance.nguon_gia_lap không hợp lệ"
    pmids = {str(x["pmid"]).strip() for k in _NHANH_RAW for x in (raw.get(k) or [])
             if isinstance(x, dict) and str(x.get("pmid") or "").strip()}
    if not pmids:
        return "tệp raw cũ không ghi nguồn tra và không có PMID nào — không xác định được lượt tra thật hay giả lập"
    from app.sources._fixtures import MOCK_EVIDENCE  # noqa: PLC0415 — chỉ cần khi suy nguồn của tệp raw cũ
    kho_minh_hoa = {str(i.get("pmid")).strip() for i in MOCK_EVIDENCE if i.get("pmid")}
    if pmids <= kho_minh_hoa:
        return "mọi PMID trùng kho dữ liệu minh hoạ (app.sources._fixtures) — lượt tra cũ chạy giả lập"
    return None


def _ly_do_hieu_luc(ly_do) -> Optional[str]:
    return _ly_do_gia_lap() if ly_do is _THEO_CAU_HINH else ly_do


def _evidence_source_label(ly_do=_THEO_CAU_HINH) -> str:
    """Nhãn tiêu đề §3 — KHÔNG được viết "THẬT" khi dữ liệu là fixture.

    ★ VÁ 2026-07-28: ở chế độ USE_MOCK_SOURCES=true, PubMedClient trả bản ghi
    FIXTURE (thường lạc đề), nhưng artifact vẫn in nguyên "BẰNG CHỨNG HIỆN CÓ
    (THẬT — từ PubMed)" và "PMIDs đã được xác minh". Một file A1 sinh trong lúc
    thử nghiệm mà lọt vào hồ sơ đề tài sẽ đọc y hệt một file thật.
    `ly_do` (10/12/2026): lý do giả lập của DỮ LIỆU (dựng lại truyền `_nguon_gia_lap_da_luu(raw)`); bỏ trống ⇒ cấu hình lúc chạy.
    """
    return "⚠ DỮ LIỆU GIẢ LẬP — KHÔNG DÙNG" if _ly_do_hieu_luc(ly_do) is not None else "THẬT — từ PubMed"


def _evidence_source_warning(ly_do=_THEO_CAU_HINH) -> str:
    ly_do = _ly_do_hieu_luc(ly_do)
    if ly_do == "thiếu NCBI_EMAIL":
        return ("⚠️ **CẢNH BÁO: thiếu NCBI_EMAIL — PubMed KHÔNG được tra thật.** Danh sách dưới đây là dữ liệu "
                "GIẢ LẬP, KHÔNG phải kết quả PubMed và KHÔNG được dùng cho bất kỳ quyết định nghiên cứu nào. "
                "Khai NCBI_EMAIL trong kho secrets (hoặc chạy lại với --email) để có bằng chứng thật.")
    if ly_do == "USE_MOCK_SOURCES=true":
        return ("⚠️ **CẢNH BÁO: lượt tra chạy chế độ USE_MOCK_SOURCES=true.** Danh sách dưới "
                "đây là dữ liệu GIẢ LẬP dùng để thử phần mềm, KHÔNG phải kết quả PubMed và "
                "KHÔNG được dùng cho bất kỳ quyết định nghiên cứu nào. Chạy lại với "
                "USE_MOCK_SOURCES=false để có bằng chứng thật.")
    if ly_do is not None:
        return (f"⚠️ **CẢNH BÁO: lượt tra đã lưu KHÔNG phải PubMed thật ({ly_do}).** Danh sách dưới đây KHÔNG được "
                "dùng cho bất kỳ quyết định nghiên cứu nào. Chạy lại G0 đầy đủ (có --topic) với PubMed thật.")
    return ("Danh sách dưới đây là kết quả THẬT từ PubMed E-utilities — PMID được xác minh TỒN TẠI trên PubMed. "
            "Trạng thái rút bài KHÔNG được khẳng định ở đây: xem §3.0 (nếu agent đã kiểm) và guardrail R1C trong "
            "G0_checkpoint.json; không kiểm được là «chưa kiểm», không phải «chưa bị rút».")


def _section_heading(label: str, n_hits: int, articles: list,
                     counts_are_real: bool) -> str:
    """Tiêu đề mục §3.x nói rõ SỐ HIT vs SỐ BÀI ĐANG HIỂN THỊ.

    ★ SỬA 2026-07-28: tiêu đề cũ dạng "### 3.1 Systematic Review ({n_sr} bài)" lấy
    n_sr = SỐ HIT (có thể 203) rồi bên dưới liệt kê tối đa 5 bài kèm dòng "... và
    10 bài khác" — hai con số mâu thuẫn ngay trong một mục, người đọc không biết
    203 hay 15 mới là số bài hệ thật sự nắm.
    """
    shown = len(articles)
    tag = "số hit thật" if counts_are_real else "ước lượng dưới"
    return f"{label} — ~{n_hits} hit ({tag}); liệt kê đủ {shown} bài đã tải"


_PICO_HIEN = (("population", "P — Quần thể"), ("intervention", "I/E — Can thiệp/phơi nhiễm"),
              ("comparison", "C — So sánh"), ("primary_outcome", "O — Kết cục chính"),
              ("primary_outcome_measure", "Thang/công cụ đo kết cục chính"),
              ("primary_outcome_timepoint", "Thời điểm đo"), ("question_type", "Loại câu hỏi"),
              ("test_type", "Loại kiểm định"), ("hypothesis_h0", "H0"), ("hypothesis_h1", "H1"),
              ("expected_direction", "Chiều kỳ vọng"))


def _co_gia_tri(v) -> bool:
    return v not in (None, "", [], {}) and not (isinstance(v, str) and v.strip().upper().startswith("[CẦN"))


def _khoi_pico_da_chot(g0: dict) -> str:
    """Khối CHỈ ĐỌC trình bày PICO/giả thuyết đã ghi ở gate_params.G0 (17/10/2026 — hội đồng G0 C1a, G0-T1 RQ5/RQ8:
    PHẦN 1/1b của A1 luôn là khung trống nên người đọc A1/.docx không thấy câu hỏi đã chốt)."""
    co = [(nhan, g0.get(k)) for k, nhan in _PICO_HIEN if _co_gia_tri(g0.get(k))]
    if not co:
        return ""
    trang = (f"PI chốt lúc {g0.get('reviewed_at')} (vai {g0.get('reviewed_by_role')}; dấu vân tay lúc chốt "
             f"{g0.get('dau_van_tay_chot')})" if g0.get("pico_confirmed") else "CHƯA chốt — bản đề xuất đang ghi")
    dong = [f"> **Đã ghi trong `study_meta.json → gate_params.G0`** — {trang}. Khối này CHỈ ĐỌC; khung bên dưới chỉ "
            "dùng khi soạn lần đầu.", ">"]
    for nhan, v in co:
        gia_tri = json.dumps(v, ensure_ascii=False) if isinstance(v, (dict, list)) else str(v)
        dong.append(f"> - **{nhan}:** {' '.join(gia_tri.split())}")
    return "\n".join(dong) + "\n"


def _o_tick(g0: dict, *khoa) -> str:
    return "☑" if all(_co_gia_tri(g0.get(k)) for k in khoa) else "☐"


_NGAY_TRA_RE = re.compile(r"^\d{4}-\d{2}-\d{2}")  # ngày tra PubMed đã lưu: YYYY-MM-DD[THH:MM:SS]


def generate_a1_artifact(topic: str, study_name: str, queries: dict,
                          results: dict, gaps: dict, run_date: str,
                          registry: Optional[dict] = None, meta: Optional[dict] = None,
                          out_dir: Optional[Path] = None, ngay_tra: Optional[str] = None,
                          ly_do_gia_lap=_THEO_CAU_HINH) -> str:
    """Sinh artifact A1 hoàn chỉnh với kết quả PubMed thật.

    `ly_do_gia_lap` (10/12/2026): lý do dữ liệu là GIẢ LẬP theo NGUỒN GỐC lượt tra (None = PubMed thật). Dựng lại từ dữ
    liệu đã lưu PHẢI truyền `_nguon_gia_lap_da_luu(raw)`; bỏ trống ⇒ cấu hình lúc chạy (lượt tra đầy đủ: tra ngay lúc đó).

    `ngay_tra` (02/12/2026): ngày THẬT của lượt tra PubMed (`G0_pubmed_raw.json → search_provenance.ngay_tra`) khi DỰNG
    LẠI văn bản từ dữ liệu đã lưu. PHẦN 3 và khoảng năm §3.5 ghi theo ngày tra, không theo ngày dựng lại — trước đây
    bản dựng lại 02/12 ghi «từ PubMed — 2026-12-02» cho lượt tra ngày 25/10 (sai sự thật về độ mới của bằng chứng).
    None hoặc sai dạng ⇒ dùng `run_date` (lượt chạy đầy đủ: tra ngay lúc đó).

    `out_dir` (10/10/2026): thư mục đề tài để đọc hai tệp do agent soạn — `G0_TONG_HOP_BANG_CHUNG_<mã>.json` (G0-T3) và
    `G0_KHOANG_TRONG_<mã>.json` (G0-T4) — xem `tools/g0_tong_hop.py`. None ⇒ in nhãn [CẦN …] chỉ đúng agent, đúng tệp."""

    ngay_bc = ngay_tra if isinstance(ngay_tra, str) and _NGAY_TRA_RE.match(ngay_tra) else run_date
    dung_lai = ngay_bc[:10] != run_date[:10]
    gia_lap = _ly_do_hieu_luc(ly_do_gia_lap)
    kieu_tra = "PubMed thật" if gia_lap is None else "PubMed ⚠ GIẢ LẬP"
    dong_tao = (f"> Tạo tự động: {run_date} | Dựng lại văn bản từ lượt tra {kieu_tra} ngày {ngay_bc[:10]} "
                "(không tra lại)" if dung_lai else f"> Tạo tự động: {run_date} | Truy vấn {kieu_tra}")
    sr_list = _format_article_list(results["sr_ma"])
    rct_list = _format_article_list(results["rct"])
    guide_list = _format_article_list(results["guideline"])
    recent_list = _format_article_list(results["recent"], max_show=3)
    registry = registry or {}
    trial_list = _format_trial_list(registry.get("trials") or [])
    _real = bool(gaps.get("counts_are_real"))
    # VÁ 04/10/2026 (soát từng cổng, G0-08): chuẩn dự kiến ưu tiên thiết kế bác sĩ đã ghim / loại câu hỏi đã khai,
    # không chỉ câu gợi ý «RCT … HOẶC Cohort …» (đề tài cắt ngang từng bị ghi CONSORT).
    _std = G0Q.expected_reporting_standard(gaps.get("design_hint"), meta)
    # VÁ 2026-07-27 (kiểm định độc lập, mức NẶNG NHẤT): nhánh quan sát ĐƯỢC ĐẾM
    # nhưng KHÔNG BAO GIỜ được ghi ra artifact/raw JSON. Hệ quả: cổng chuyển từ
    # CHẶN (exit 2, "0 PMID") sang QUA (exit 0, "13 PMIDs thật") nhờ 13 bài mà
    # bác sĩ KHÔNG nhìn thấy và KHÔNG kiểm chứng được — vi phạm trực tiếp bất
    # biến "mọi đầu ra kèm PMID để bác sĩ kiểm chứng".
    obs_list = _format_article_list(results.get("observational", []))
    # 14/10/2026 (BD-G0-T2 việc 3): một dòng cho PI biết bộ lọc thiết kế đã loại bao nhiêu bản ghi của truy vấn rộng.
    _kl = (results.get("provenance") or {}).get("khong_loc") or {}
    if _kl.get("so_bai_lay_ve") is not None:
        khong_loc_dong = (f"> 🔎 Nhánh KHÔNG lọc thiết kế (đối chiếu recall): {_kl.get('so_hit_that')} hit; trong "
                          f"{_kl.get('so_bai_lay_ve')} bản ghi lấy về có {len(_kl.get('pmid_bo_loc_da_loai') or [])} "
                          "bản ghi các nhánh có bộ lọc ở trên KHÔNG giữ — danh sách ở `G0_pubmed_raw.json` → "
                          "`khong_loc`; PI rà xem có bài liên quan bị bộ lọc loại không.")
    else:
        khong_loc_dong = ("> 🔎 Nhánh KHÔNG lọc thiết kế: chưa có trong lượt tìm này (lượt sinh trước khi có nhánh này "
                          "hoặc dựng lại A1 không tra lại PubMed).")
    # VÁ 10/10/2026 (hội đồng G0, DG G0-T3/T4): phần ĐỌC BÀI của agent + thiết kế đã ghim + khối việc của PI.
    khoi_tong_hop = GT.khoi_tong_hop(out_dir, study_name, results.get("all_pmids") or [], _kl or None)
    # 17/10/2026 (RQ2 hội đồng G0): mức theo số hit đi kèm mức SAU sàng lọc do agent G0-T3 viết.
    _th_g0, _ = GT.doc(out_dir, GT.TEP_TONG_HOP, study_name) if out_dir else (None, None)
    muc_sau_sang_loc = GT.muc_sau_sang_loc(_th_g0) or "[CẦN tong-quan-y-van NÊU trong G0_TONG_HOP]"
    khoi_khoang_trong = GT.khoi_khoang_trong(out_dir, study_name)
    khoi_finer = GT.khoi_nhap_finer(out_dir, study_name)
    _ma_ghim, _nguon_ghim = _thiet_ke_theo_quyet_dinh(meta)
    _g0m = ((meta or {}).get("gate_params") or {}).get("G0") or {}
    khoi_pico_chot = _khoi_pico_da_chot(_g0m)
    _ictrp = (_g0m.get("registry_manual_checked") or {}).get("ictrp") if isinstance(
        _g0m.get("registry_manual_checked"), dict) else None
    _finer_du = all(_co_gia_tri(_g0m.get(k)) and not str(_g0m.get(k)).upper().startswith(("CẦN", "ĐỀ XUẤT"))
                    for k in ("finer_feasible", "finer_interesting", "finer_novel", "finer_ethical", "finer_relevant"))
    _da_chot = bool(_g0m.get("pico_confirmed"))
    viec_tiep_dong = (f"> PI đã chốt G0 lúc {_g0m.get('reviewed_at')}. Nếu bộ chấm báo dấu vân tay lệch (G0-HUMAN-07) "
                      "thì chỉ cần chốt lại; các bước 1–4 dưới đây là quy trình lần đầu.\n" if _da_chot else "")
    _ghi_chu_ghim = (f"> ✅ **Đã có quyết định thiết kế:** `{_ma_ghim}` theo {_nguon_ghim} — dòng «Ưu tiên 1» bên dưới "
                     "theo quyết định đó, KHÔNG suy từ số hit; mục này chỉ còn giá trị lịch sử.\n"
                     if _ma_ghim else "")
    _can_prospero = _ma_ghim == "sr_ma"
    # 08/12/2026 (bác sĩ duyệt (b) phần (ii)): ô khung câu hỏi theo khung PI khai — PICO/PECO giữ khuôn cũ nguyên văn;
    # PCC/SPIDER tick theo thành phần của khung đó (cùng bảng KHUNG_CAU_HOI với bộ chấm G0-HUMAN-01).
    _khung = str(_g0m.get("khung_cau_hoi") or G0Q.KHUNG_MAC_DINH).strip().lower()
    if _khung in ("pcc", "spider"):
        _tp_khung = G0Q.KHUNG_CAU_HOI[_khung]
        _o_khung = (f"{_o_tick(_g0m, *(k for k, _ in _tp_khung))} {_khung.upper()} {len(_tp_khung)} thành phần"
                    f"                 → gate_params.G0.khung_cau_hoi = \"{_khung}\" + "
                    + "/".join(k for k, _ in _tp_khung))
    else:
        _o_khung = (f"{_o_tick(_g0m, 'population', 'intervention', 'primary_outcome')} PICO/PECO 4 thành phần"
                    "            → gate_params.G0.population/intervention/comparison/outcomes "
                    "(khung khác: .khung_cau_hoi = pcc|spider)")
    # Ô T3/T4 đo THẬT bằng cùng hàm với G0-AUTO-09 (không in ☑ cứng như các dòng máy cũ).
    _l3, _l4 = GT.kiem_t3_t4(out_dir, study_name, results.get("all_pmids") or []) if out_dir else (["?"], [])
    _o_t3_t4 = "☑" if not _l3 and not _l4 else "☐"
    _dem_t3_t4 = f": {len(_l3)} lỗi T3 · {len(_l4)} lỗi T4" if _l3 or _l4 else ""
    _o_cot_loi = "☑" if isinstance(_g0m.get("bo_ket_cuc_cot_loi"), dict) and (
        _g0m["bo_ket_cuc_cot_loi"].get("ket_qua") == "khong_ap_dung"
        or _co_gia_tri(_g0m.get("ket_cuc_quan_trong_voi_nguoi_benh"))) else "☐"

    # 20/11/2026 (kiểm toàn hệ nghiên cứu): PI ĐÃ chốt G0 ⇒ ẩn khung soạn lần đầu. Trước đây PHẦN 1/1b/2 luôn in khung
    # trống ngay dưới khối giá trị đã chốt — 27–28 ô «[CẦN BÁC SĨ ẤN ĐỊNH/XÁC NHẬN]» hỏi lại PI điều đã quyết (đo trên
    # C1a, BTM), và trục ③ của kiem_chi_tiet_he_nghien_cuu đếm chúng thành việc của chủ nhiệm. Chưa chốt ⇒ khuôn cũ
    # NGUYÊN VĂN.
    _an_khung = _da_chot and bool(khoi_pico_chot)
    _co_gt = any(_co_gia_tri(_g0m.get(k)) for k in ("hypothesis_h0", "hypothesis_h1")) or str(
        _g0m.get("test_type") or "").lower() in ("descriptive", "mo_ta")
    _dong_pico_dau = ("> PICO, giả thuyết và FINER ĐÃ được PI chốt — PHẦN 1/1b/2 hiển thị giá trị đã chốt (chỉ đọc); "
                      "khung soạn lần đầu được ẩn.\n" if _an_khung else
                      "> **Hệ KHÔNG suy ra PICO.** Mọi ô P/I/C/O bên dưới là chỗ TRỐNG — bác sĩ phải tự viết.\n")
    if _an_khung:
        phan_1 = ("## PHẦN 1 — PICO / PECO (đã chốt — chỉ đọc)\n\n" + khoi_pico_chot
                  + f"\n**Topic đề tài:** {topic}\n**Truy vấn PubMed:** `{queries.get('base', topic)}`\n\n"
                  "> Sửa PICO thì sửa `study_meta.json → gate_params.G0` rồi PI chốt lại (G0-HUMAN-07).\n\n")
    else:
        phan_1 = f"""## PHẦN 1 — PICO / PECO (khung trống — bác sĩ tự viết)

{khoi_pico_chot}
**Topic đề tài:** {topic}
**Truy vấn PubMed:** `{queries.get('base', topic)}`

```
═══════════════════════════════════════════════════════
CÂU HỎI NGHIÊN CỨU (dự thảo — bác sĩ điều chỉnh):
"Ở [P — điền], [I/E — điền] có liên quan đến / dẫn đến
 [C — điền] về [O — điền] không?"
═══════════════════════════════════════════════════════

┌─────────────────────────────────────────────────────────┐
│ P — POPULATION (Dân số/Bệnh nhân)                      │
│   Đặc điểm: [CẦN BÁC SĨ VIẾT — hệ KHÔNG suy từ topic]    │
│   Tiêu chí chọn: [CẦN BÁC SĨ XÁC NHẬN]               │
│   Tiêu chí loại: [CẦN BÁC SĨ XÁC NHẬN]               │
│   Bối cảnh: Ngoại trú / Nội trú / Cộng đồng           │
├─────────────────────────────────────────────────────────┤
│ I — INTERVENTION / E — EXPOSURE                         │
│   Can thiệp/Phơi nhiễm: [CẦN BÁC SĨ VIẾT]             │
│   Liều/thời gian: [CẦN BÁC SĨ XÁC NHẬN]              │
├─────────────────────────────────────────────────────────┤
│ C — COMPARISON (So sánh)                               │
│   Từ evidence tìm được: [xem §3 bên dưới]             │
│   [CẦN BÁC SĨ XÁC NHẬN]                              │
├─────────────────────────────────────────────────────────┤
│ O — OUTCOMES (Kết cục)                                 │
│   Kết cục CHÍNH — CHỈ ĐƯỢC 1:                          │
│     Tên kết cục: [CẦN BÁC SĨ ẤN ĐỊNH]                │
│     Định nghĩa/công cụ đo: [CẦN BÁC SĨ ẤN ĐỊNH]      │
│     Đơn vị/thang đo: [CẦN BÁC SĨ ẤN ĐỊNH]            │
│     Thời điểm đo: [CẦN BÁC SĨ ẤN ĐỊNH]               │
│   Kết cục PHỤ 1: [CẦN BÁC SĨ ẤN ĐỊNH]               │
│   Kết cục PHỤ 2: [CẦN BÁC SĨ ẤN ĐỊNH]               │
│   Căn cứ chọn kết cục: PMIDs bên dưới                 │
└─────────────────────────────────────────────────────────┘
```

> Ba dòng "định nghĩa · đơn vị · thời điểm" của kết cục chính là bắt buộc: cổng G1
> sẽ CHẶN nếu thiếu, và cỡ mẫu ở G3 không tính được nếu không biết thang đo.

**Loại câu hỏi:** ☐ Điều trị  ☐ Chẩn đoán  ☐ Tiên lượng  ☐ Tác hại  ☐ Mô tả
**Loại kiểm định:** ☐ Superiority  ☐ Non-inferiority  ☐ Equivalence  ☐ Mô tả

> Ô tick ở trên chỉ để bác sĩ suy nghĩ. Giá trị được HỆ ĐỌC nằm ở
> `study_meta.json → gate_params.G0.question_type` và `.test_type` — ô tick trong
> file .md này không có mã nào đọc lại (đã kiểm 2026-07-28).

"""
    if _an_khung and _co_gt:
        phan_1b = ("## PHẦN 1b — GIẢ THUYẾT (đã chốt — chỉ đọc)\n\n"
                   "> H0, H1, loại kiểm định và chiều kỳ vọng đã ghi ở khối PHẦN 1 (`gate_params.G0`).\n\n")
    else:
        phan_1b = """## PHẦN 1b — GIẢ THUYẾT (THÀNH PHẦN 3 của doctrine — trước đây THIẾU HẲN)

```
┌─────────────────────────────────────────────────────────────┐
│ H0 (giả thuyết vô hiệu): [CẦN BÁC SĨ ẤN ĐỊNH]            │
│ H1 (giả thuyết nghiên cứu): [CẦN BÁC SĨ ẤN ĐỊNH]         │
│ Chiều kỳ vọng: ☐ tăng ☐ giảm ☐ liên quan dương ☐ âm       │
│   Căn cứ chiều kỳ vọng: PMID/DOI ___ hoặc [CẦN KIỂM CHỨNG]│
│ Nghiên cứu MÔ TẢ thuần: ☐ đúng → không cần H0/H1           │
└─────────────────────────────────────────────────────────────┘
```
> Điền vào `gate_params.G0.hypothesis_h0/hypothesis_h1/expected_direction`.
> Không có giả thuyết định trước thì mọi kiểm định ở G6 đều là thăm dò.

"""
    if _an_khung and _finer_du:
        _finer_nhan = (("finer_feasible", "F — Khả thi"), ("finer_interesting", "I — Có giá trị khoa học"),
                       ("finer_novel", "N — Tính mới"), ("finer_ethical", "E — Đạo đức"),
                       ("finer_relevant", "R — Liên quan thực hành"))
        phan_2 = ("## PHẦN 2 — KIỂM FINER (đã chốt — chỉ đọc)\n\n"
                  + "\n".join(f"- **{n}:** {' '.join(str(_g0m.get(k)).split())}" for k, n in _finer_nhan)
                  + f"\n\n**Thông tin máy (từ PubMed thật):** mức bằng chứng {gaps['evidence_level']}; "
                    f"SR/MA {gaps['n_sr']} · RCT {gaps['n_rct']} · guideline {gaps['n_guide']} · quan sát "
                    f"{gaps.get('n_observational', 0)}; năm mới nhất {gaps['most_recent_year'] or 'không có bài nào'}; "
                    f"sau sàng lọc (G0-T3): {muc_sau_sang_loc}.\n\n")
    else:
        phan_2 = f"""## PHẦN 2 — KIỂM FINER (tự động + bác sĩ hoàn thiện)

```
┌─────────────────────────────────────────────────────────────┐
│ F — FEASIBLE (Khả thi) [CẦN BÁC SĨ XÁC NHẬN]            │
│   Cỡ mẫu đủ trong thời gian dự kiến? [CẦN XÁC NHẬN]     │
│   Nguồn lực đủ? [CẦN XÁC NHẬN]                           │
│   Chuyên môn nhóm NC phù hợp? [CẦN XÁC NHẬN]            │
├─────────────────────────────────────────────────────────────┤
│ I — INTERESTING (Có giá trị khoa học)                      │
│   Evidence level hiện có: {gaps['evidence_level']}
│   → {gaps['novelty_concern']}
│   Sau sàng lọc (G0-T3): {muc_sau_sang_loc}
├─────────────────────────────────────────────────────────────┤
│ N — NOVEL (Tính mới) — DỰA TRÊN PUBMED THẬT              │
│   SR/MA: {gaps['n_sr']} | RCT: {gaps['n_rct']} | Guideline: {gaps['n_guide']} | Quan sát: {gaps.get('n_observational', 0)}
│   {'(số hit THẬT từ PubMed)' if gaps.get('counts_are_real') else '(⚠ chỉ đếm bài lấy về — ước lượng DƯỚI, không dùng để kết luận khoảng trống)'}
│   Năm công bố mới nhất trong các bài đã tải (mọi nhánh): {gaps['most_recent_year'] or 'không có bài nào'}
│   Khoảng trống:
{''.join(f"│     • {g}" + chr(10) for g in gaps['gaps'])}│
├─────────────────────────────────────────────────────────────┤
│ E — ETHICAL (Đạo đức) [CẦN BÁC SĨ XÁC NHẬN]             │
│   Rủi ro người tham gia: ☐ Tối thiểu  ☐ Nhỏ  ☐ Lớn     │
│   Cần ICF: ☐ Có  ☐ Không                                 │
│   Nhóm dễ tổn thương: ☐ Có (biện pháp: ___)  ☐ Không    │
│   Cần đăng ký trước: ☐ Có (can thiệp)  ☐ Không           │
├─────────────────────────────────────────────────────────────┤
│ R — RELEVANT (Liên quan thực hành)                         │
│   Ảnh hưởng thực hành lâm sàng: [CẦN BÁC SĨ XÁC NHẬN] │
│   Phù hợp ưu tiên đơn vị/quốc gia: [CẦN XÁC NHẬN]      │
└─────────────────────────────────────────────────────────────┘
Đánh giá FINER: ☐ ĐẠT  ☐ CẦN SỬA [điểm: ___]  ☐ KHÔNG KHẢ THI
```

> Nơi hệ ĐỌC: `gate_params.G0.finer_feasible/_interesting/_novel/_ethical/_relevant` — MỖI khoá một câu
> «ĐẠT — <lý do>» (cờ true trơn KHÔNG đủ — G0-HUMAN-05). F và E chỉ PI đánh giá được.

{khoi_finer}
"""

    artifact = f"""# A1 — CÂU HỎI NGHIÊN CỨU & PICO | {study_name}
{dong_tao}
{_dong_pico_dau}> Thứ G0 làm được là dựng NỀN BẰNG CHỨNG (PHẦN 3) và chỉ ra khoảng trống (PHẦN 4) để bác sĩ
> viết PICO có căn cứ. (Câu cũ ở dòng này ghi "xác nhận hoặc chỉnh PICO, không điền
> lại từ đầu" — đã bỏ 2026-07-28 vì mô tả sai việc hệ thật sự làm.)
>
> ⚠️ **NƠI CHỐT chính thức KHÔNG phải file này** mà là `study_meta.json →
> gate_params.G0` (file .md này bị GHI ĐÈ mỗi lần chạy lại G0). Sau khi điền, chạy:
> `python tools/g0_quality_gate.py --study {study_name}`
> Cần bác sĩ kiểm chứng.

---

{phan_1}---

{phan_1b}---

{phan_2}---

## PHẦN 3 — BẰNG CHỨNG HIỆN CÓ ({_evidence_source_label(gia_lap)} — {ngay_bc[:10]})

> **Lưu ý:** {_evidence_source_warning(gia_lap)}
> Bác sĩ cần đọc toàn văn để kiểm chứng nội dung.
> Mỗi tiêu đề mục ghi RỜI hai con số: ~số hit (toàn kho PubMed) và số bài hệ đã tải
> về (bị chặn bởi `--max-results`) — trước 2026-07-28 hai số này bị trộn làm một.
> Phạm vi: MỘT truy vấn PubMed `{queries.get('base', topic)}`; xếp nhánh theo BỘ LỌC PubMed, không phải đọc bài —
> mức liên quan và thiết kế thật ở §3.0.

### 3.0 Sàng lọc mức liên quan và tóm lược (agent `tong-quan-y-van` đọc bài)
{khoi_tong_hop}
### {_section_heading("3.1 Systematic Review / Meta-analysis", gaps['n_sr'], results['sr_ma'], _real)}
{sr_list}

### {_section_heading("3.2 Randomized Controlled Trials", gaps['n_rct'], results['rct'], _real)}
{rct_list}

### {_section_heading("3.3 Guideline / Khuyến cáo", gaps['n_guide'], results['guideline'], _real)}
{guide_list}
> ⚠️ Chỉ soi guideline được PubMed đánh chỉ mục. KHÔNG thay việc quét trang chính thống
> (WHO · NICE · USPSTF · hiệp hội chuyên khoa · Bộ Y tế) — nhiều khuyến cáo không nằm
> trên PubMed. Dòng «không thấy guideline» ở PHẦN 4 chỉ đúng trong phạm vi PubMed; văn bản quy phạm
> trong nước nằm ở bảng PHẦN 4b.

### {_section_heading("3.4 Nghiên cứu QUAN SÁT (cohort/bệnh-chứng/cắt ngang — theo bộ lọc PubMed)", gaps.get('n_observational', 0), results.get('observational', []), _real)}
{obs_list}

{khong_loc_dong}
> ⚠️ Con số ~{gaps.get('n_observational', 0)} là SỐ HIT của bộ lọc quan sát và CÓ CHỒNG LẤN
> với RCT/SR (mức chồng lấn tuỳ chủ đề — chưa đo cho truy vấn này). Dùng để biết "lĩnh vực
> này đã có nền quan sát hay chưa", KHÔNG dùng làm số nghiên cứu quan sát thuần, và CHƯA sàng
> lọc mức liên quan (xem §3.0).

### {_section_heading(f"3.5 SR/MA · RCT · guideline gần đây {int(ngay_bc[:4]) - 5}-{ngay_bc[:4]}", gaps['n_recent'], results['recent'], _real)}
{recent_list}
> ⚠️ Nhánh này chạy với bộ lọc SR/MA·RCT·guideline, nên nó KHÔNG trả lời "có nghiên cứu
> nào mới không" nói chung — nghiên cứu quan sát mới không xuất hiện ở đây.

### 3.6 ĐĂNG KÝ NGHIÊN CỨU — đã có ai ĐANG LÀM chưa? (ClinicalTrials.gov)
{trial_list}
> **{("Đã tra ngày " + str(registry.get("checked_at") or "")[:10] + f": ~{registry.get('n_trials')} hồ sơ khớp, {registry.get('n_active')} đang/sắp tuyển.") if registry.get("checked") else ("⚠️ CHƯA TRA ĐƯỢC (" + str(registry.get("error") or "không rõ lý do") + ") — KHÔNG được đọc mục này thành 'không có ai làm'.")}**
> PubMed chỉ biết cái ĐÃ CÔNG BỐ; mục này mới trả lời "đang có ai làm".
> ClinicalTrials.gov chủ yếu phủ THỬ NGHIỆM CAN THIỆP. Còn phải tự tra thủ công:
> · Tổng quan hệ thống → PROSPERO: https://www.crd.york.ac.uk/prospero/
> · Đăng ký quốc tế khác → WHO ICTRP: https://trialsearch.who.int/
> (hai nguồn này không có API mở miễn phí — hệ KHÔNG tra, đừng coi là đã tra)
> ☐ Bác sĩ đã tự tra PROSPERO   ☐ Bác sĩ đã tự tra WHO ICTRP
> Nơi hệ ĐỌC: `gate_params.G0.registry_manual_checked = {{"ictrp": "YYYY-MM-DD"{', "prospero": "YYYY-MM-DD"' if _can_prospero else ''}}}`
> (ngày tự tra, không ở tương lai — G0-HUMAN-08); có thử nghiệm đang tuyển khớp ⇒ thêm `registry_overlap_assessment`.

**Tổng PMIDs thật tìm được:** {results['total']} bài từ {len(results['all_pmids'])} PMID duy nhất

---

## PHẦN 4 — PHÂN TÍCH KHOẢNG TRỐNG (tự động từ evidence thật)

**Mức độ bằng chứng hiện có:** {gaps['evidence_level']}

**Mức bằng chứng SAU sàng lọc (agent `tong-quan-y-van`):** {muc_sau_sang_loc}

**Khoảng trống nghiên cứu cụ thể:**
{chr(10).join(f"• {g}" for g in gaps['gaps'])}

{("**Đối chiếu đăng ký:** " + gaps["registry_note"]) if gaps.get("registry_note") else ""}

> Các dòng trên do MÁY suy từ số hit của một truy vấn — mỗi dòng phủ định đã ghi phạm vi. Phát biểu khoảng trống
> có đọc bài nằm ở PHẦN 4b; nơi chốt là `gate_params.G0.novelty_justification`.

## PHẦN 4b — ĐỐI CHIẾU GUIDELINE, PHÁT BIỂU KHOẢNG TRỐNG, TÍNH MỚI (agent `khoang-trong-nghien-cuu`)
{khoi_khoang_trong}
---

## PHẦN 5 — THIẾT KẾ GỢI Ý SƠ BỘ (G1 quyết định chính thức)

{_ghi_chu_ghim}```
┌─────────────────────────────────────────────────────────────┐
│ Ưu tiên 1 (hệ gợi ý từ bằng chứng thật):                   │
│   {_truncate_at_word(gaps['design_hint'], 55)}
│   Lý do: suy từ {gaps['n_sr']} SR/MA · {gaps['n_rct']} RCT · {gaps.get('n_observational', 0)} quan sát (số hit, chưa sàng lọc)
│   Hạn chế: [CẦN BÁC SĨ NÊU — khả thi tại đơn vị?]         │
├─────────────────────────────────────────────────────────────┤
│ Ưu tiên 2 (phương án thay thế): [CẦN BÁC SĨ ẤN ĐỊNH]     │
│   Lý do: [CẦN BÁC SĨ NÊU]                                 │
│   Hạn chế: [CẦN BÁC SĨ NÊU]                               │
└─────────────────────────────────────────────────────────────┘
```

**Chuẩn báo cáo DỰ KIẾN** (theo ưu tiên 1; G1 chốt lại theo thiết kế thật):
- Mã thiết kế suy được: `{_std.get('design_code') or '[chưa suy được từ gợi ý]'}`
- Chuẩn báo cáo: {_std.get('primary', '')}
- Chuẩn đề cương: {_std.get('protocol', '')}

*(Chuyển `thiet-ke-nghien-cuu` quyết định chi tiết ở G1)*

---

## PHẦN 6 — TIÊU CHÍ QUA CỔNG G0

Hệ chấm bằng `tools/g0_quality_gate.py`; báo cáo đầy đủ ở `G0_QUALITY_REPORT.md`.
**Ô tick dưới đây chỉ để đọc — nơi hệ ĐỌC THẬT là `study_meta.json → gate_params.G0`.**

```
PHẦN MÁY LÀM ĐƯỢC (tự động)
☑ Topic đề tài đã có
☑ Truy vấn PubMed đã chạy ({results['total']} bài tải về / {len(results['all_pmids'])} PMID duy nhất)
☑ Khoảng trống nghiên cứu đã phân tích
{_o_t3_t4} T3 (G0_TONG_HOP) và T4 (G0_KHOANG_TRONG v2) có và đạt kiểm máy (G0-AUTO-09{_dem_t3_t4})
{'☑' if registry.get('checked') else '☐'} Đã tra đăng ký nghiên cứu đang tiến hành

PHẦN CHỈ BÁC SĨ QUYẾT ĐƯỢC (hệ KHÔNG tự điền; ☑ = ĐÃ GHI trong gate_params — đạt hay không do bộ chấm quyết)
{_o_khung}
{_o_tick(_g0m, "primary_outcome", "primary_outcome_measure", "primary_outcome_timepoint")} Kết cục CHÍNH duy nhất + thang đo + thời điểm → .primary_outcome{{,_measure,_timepoint}}
{_o_cot_loi} Đối chiếu bộ kết cục cốt lõi (COMET) + vì sao quan trọng với người bệnh → .bo_ket_cuc_cot_loi/.ket_cuc_quan_trong_voi_nguoi_benh
{_o_tick(_g0m, "hypothesis_h0", "hypothesis_h1", "expected_direction")} Giả thuyết H0/H1 + chiều kỳ vọng  → .hypothesis_h0/.hypothesis_h1/.expected_direction
{_o_tick(_g0m, "question_type", "test_type")} Loại câu hỏi + loại kiểm định     → .question_type/.test_type
{"☑" if _finer_du else "☐"} FINER 5 tiêu chí, MỖI khoá một câu «ĐẠT — <lý do>» → .finer_feasible/_interesting/_novel/_ethical/_relevant
{_o_tick(_g0m, "evidence_reviewed_confirmed", "novelty_justification")} Đã đọc lại bằng chứng + biện minh tính mới (bỏ nhãn [DỰ THẢO …]) → .evidence_reviewed_confirmed/.novelty_justification
{"☑" if _ictrp else "☐"} Tự tra WHO ICTRP{' + PROSPERO' if _can_prospero else ''}, ghi NGÀY tra  → .registry_manual_checked = {{"ictrp": "YYYY-MM-DD"}}
{_o_tick(_g0m, "pico_confirmed", "reviewed_by_role", "reviewed_at", "dau_van_tay_chot")} Chốt PICO (vai trò + thời điểm + dấu nội dung) → .pico_confirmed/.reviewed_by_role/.reviewed_at/.dau_van_tay_chot
```

**Hành động tiếp theo của bác sĩ** (danh sách SỐNG luôn ở `python3 tools/hoi_dong_cong.py cham-song --study {study_name} --gate G0`):
{viec_tiep_dong}1. Đọc ĐỦ danh sách bài ở PHẦN 3 (bảng sàng lọc §3.0 nếu có) và hồ sơ đăng ký ở §3.6
2. Mở `study_meta.json`, điền khối `gate_params.G0` theo bảng trên
3. Chạy `python tools/g0_quality_gate.py --study {study_name}` — bộ chấm in `dau_van_tay_chot` của nội dung HIỆN TẠI;
   xác nhận SAU CÙNG (sửa quyết định hay dựng lại A1 sau khi xác nhận làm dấu đổi ⇒ phải xác nhận lại)
4. Khi trạng thái đạt `PASS_G0_CONFIRMED` thì mới chạy G1 (`thiet-ke-nghien-cuu`)

Dựng lại A1 sau khi agent cập nhật hai tệp ở §3.0/PHẦN 4b (không tra lại PubMed):
`python3 tools/run_g0_auto.py --study {study_name} --dung-lai-a1`

> G0 KHÔNG tự kích hoạt G1. Bác sĩ tự chạy G1 sau khi chốt câu hỏi.

---

*Cần bác sĩ kiểm chứng. Artifact này [BẢN NHÁP TỰ ĐỘNG] — bác sĩ xác nhận trước khi tiến G1.*
"""
    return artifact


# ════════════════════════════════════════════════════════════════════════════
# 6. GUARDRAIL R1–R7 (kiểm nhanh)
# ════════════════════════════════════════════════════════════════════════════

def guardrail_check_g0(artifact: str, results: dict) -> dict:
    """Kiểm guardrail R1-R7 cho artifact G0."""
    errors = []
    warnings = []

    # R1 — Có nguồn thật (PMIDs)
    n_pmid = len(results.get("all_pmids", []))
    if n_pmid == 0:
        errors.append("R1 🔴 Không có PMID thật — PubMed search thất bại hoặc topic không tìm được bài nào")
    else:
        warnings.append(f"R1 ✅ {n_pmid} PMIDs thật từ PubMed")

    # R1C — RÚT BÀI ngay tại cửa nhận G0 (PHA R4, 15/08/2026). Trước đây G0 tin
    # PMID còn hiệu lực: đề tài demo đầu tiên đi qua với một Expression-of-Concern
    # trong nền y văn mà không dòng nào nói ra (chỉ lộ khi kiểm tay). Cùng triết lý
    # BH37 bên lâm sàng: độ tin cậy gắn NGAY lúc nhận. Luật gộp bất đối xứng giữ
    # nguyên: retracted ⇒ FAIL (không dựng đề tài trên bài đã rút); EoC ⇒ cảnh báo
    # đỏ; không tra được ⇒ «chưa kiểm», TUYỆT ĐỐI không mặc định ok (BH08/27).
    if n_pmid:
        try:
            import sys as _sys
            _sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
            from app.sources.retraction_chain import RetractionChain  # noqa: PLC0415
            _kq = RetractionChain().check([str(p) for p in results.get("all_pmids", [])])
            _rut = {p: v for p, v in _kq.items() if v.get("status") == "retracted"}
            _eoc = {p: v for p, v in _kq.items()
                    if v.get("status") == "expression_of_concern"}
            _chua = sum(1 for v in _kq.values()
                        if "unknown" in str(v.get("status")) or v.get("status") == "unresolved")
            if _rut:
                errors.append(
                    "R1C 🔴 NỀN Y VĂN CÓ BÀI ĐÃ RÚT: "
                    + ", ".join(f"PMID {p}" for p in sorted(_rut))
                    + " — không dựng câu hỏi nghiên cứu trên bài đã rút; thay nguồn rồi chạy lại G0.")
            if _eoc:
                warnings.append(
                    "R1C ⚠️🔴 Expression of Concern trong nền y văn: "
                    + ", ".join(f"PMID {p}" for p in sorted(_eoc))
                    + " — đọc lại thông báo trước khi dựa vào các bài này.")
            warnings.append(
                f"R1C ✅ kiểm rút bài {len(_kq)} PMID nền: "
                f"{len(_kq) - len(_rut) - len(_eoc) - _chua} ok · {len(_rut)} rút · "
                f"{len(_eoc)} EoC · {_chua} chưa kiểm được (không mặc định ok)")
        except Exception as _exc:  # noqa: BLE001 — lỗi hạ tầng không giết G0, nhưng PHẢI LỘ RA
            warnings.append(f"R1C ⚠️ CHƯA KIỂM ĐƯỢC rút bài ({type(_exc).__name__}) — "
                            "«chưa kiểm» ≠ «không có»; chạy lại khi mạng ổn.")

    # R1B — SỬA: một số truy vấn con (sr_ma/rct/guideline/recent_5yr) có thể
    # lỗi mạng/timeout/rate-limit riêng lẻ mà tổng PMID vẫn >0 (từ các query
    # còn lại) — trước đây lỗi này chỉ in console rồi mất, khiến n_sr/n_rct
    # tính THIẾU GIẢ TẠO (do lỗi hạ tầng) mà bác sĩ không biết để chạy lại.
    query_errors = results.get("query_errors") or {}
    if query_errors:
        errors.append(
            "R1B 🔴 Truy vấn PubMed sau đây bị lỗi, kết quả CÓ THỂ KHÔNG ĐẦY ĐỦ "
            f"(n_sr/n_rct/n_recent có thể thấp giả tạo): {', '.join(query_errors.keys())} "
            "— khuyến nghị chạy lại G0 trước khi tin tưởng kết luận khoảng trống."
        )
    else:
        warnings.append("R1B ✅ Không có truy vấn PubMed nào lỗi")

    # R2 — PII
    # Chuẩn hóa NFC trước khi so khớp: pii_patterns liệt kê ở dạng tổ hợp sẵn (NFC); artifact
    # ở dạng NFD (chữ nền + dấu rời) khớp trượt hoàn toàn, để lọt PII qua guardrail G0 mà
    # không báo lỗi.
    #
    # ★ MỞ RỘNG 2026-07-28: trước đây R2 chỉ dò 5 chuỗi NHÃN tiếng Việt ("họ tên",
    # "ngày sinh"…). Nghĩa là dữ liệu định danh THẬT — một số căn cước 12 chữ số, một
    # số điện thoại, một ngày sinh 03/11/1958, một mã thẻ BHYT — đi thẳng qua guardrail
    # và được ghi vào exports/ nếu bác sĩ lỡ dán bệnh cảnh thật vào `--topic`. Nay dò
    # cả HÌNH DẠNG dữ liệu, không chỉ nhãn.
    artifact_normalized = unicodedata.normalize("NFC", artifact).lower()
    pii_patterns = ["tên bệnh nhân", "họ tên", "ngày sinh", "cccd", "cmnd",
                    "căn cước", "số bhyt", "bảo hiểm y tế số",
                    "địa chỉ nhà", "số điện thoại"]
    import pii_van_ban as _PVN  # noqa: PLC0415 — nhãn khớp theo ranh giới từ (mã băm hex chứa «cccd», 21/11/2026)
    pii_hits = [p for p in pii_patterns if _PVN.co_nhan(artifact_normalized, p)]
    # 15/11/2026: «số hồ sơ» chỉ là PII khi kèm giá trị — cùng luật với G1 (pii_van_ban.nhan_so_ho_so).
    import pii_van_ban as _PV  # noqa: PLC0415
    if _PV.nhan_so_ho_so(artifact_normalized):
        pii_hits.append("số hồ sơ")

    # Hình dạng dữ liệu định danh. Cố ý KHÔNG khớp PMID (5-9 số đứng sau "PMID:")
    # hay NCT (chữ + 8 số) — đã kiểm bằng chính đầu ra của G0.
    _shape_checks = (
        (r"\b\d{2}[/-]\d{2}[/-](19|20)\d{2}\b", "ngày tháng năm dạng dd/mm/yyyy"),
        (r"(?<!\d)0\d{9}(?!\d)", "số điện thoại 10 chữ số bắt đầu bằng 0"),
        (r"(?<!\d)\d{12}(?!\d)", "dãy 12 chữ số (dạng số căn cước)"),
        (r"\b[\w.+-]+@[\w-]+\.[\w.]{2,}\b", "địa chỉ email"),
    )
    # 20/11/2026: KHOẢNG ngày «01/01/2026–31/12/2026» là khung nghiên cứu (cửa sổ hồi cứu đã chốt ở G0), không phải ngày
    # của một người — A1 in PICO đã chốt nên R2 từng báo PII giả trên BTM. Ngày LẺ vẫn bị bắt.
    _khong_khoang = re.sub(r"\b\d{2}[/-]\d{2}[/-](?:19|20)\d{2}\s*(?:[–—-]|đến)\s*\d{2}[/-]\d{2}[/-](?:19|20)\d{2}\b",
                           " ", artifact_normalized)
    khong_ma_may = _PVN.che_ma_may(artifact_normalized)  # A1 in dấu băm của bản đã chốt, dấu băm không phải số căn cước
    for pattern, label in _shape_checks:
        if re.search(pattern, _khong_khoang if label.startswith("ngày tháng năm") else khong_ma_may):
            pii_hits.append(label)

    if pii_hits:
        errors.append(
            "R2 🔴 Nghi có PII trong artifact G0 — KHÔNG được ghi thông tin định danh "
            f"bệnh nhân: {', '.join(sorted(set(pii_hits))[:4])}"
        )
    else:
        warnings.append("R2 ✅ Không có PII (kiểm cả nhãn lẫn hình dạng dữ liệu)")

    # R3 — Không vượt cổng (so khớp KHÔNG phân biệt hoa-thường: bản cũ chỉ bắt đúng
    # một cách viết hoa duy nhất nên "g1_status = pass" lọt thẳng qua)
    _art_lower = artifact.lower()
    if "g1_status = pass" in _art_lower or "đã qua g1" in artifact_normalized:
        errors.append("R3 🔴 Artifact G0 không được tự tuyên bố đã qua G1")
    else:
        warnings.append("R3 ✅ Không vượt cổng")

    # R4 — Không tự gán GRADE (bỏ phân biệt hoa-thường)
    # SỬA 2026-07-31 (audit tautology vòng 2 — reverse-tautology thật, không
    # phải chỉ honest-comment): regex cũ khớp "grade [a-d]" Ở BẤT KỲ ĐÂU, kể
    # cả khi cụm đó chỉ là một phần TOPIC do bác sĩ gõ và không liên quan gì
    # tới khung GRADE chứng cứ (vd "Grade A của độ ác tính u gan", "Los
    # Angeles Classification Grade A-D viêm thực quản trào ngược") — topic
    # được generate_a1_artifact() echo nguyên văn nên chặn oan MỌI chủ đề như
    # vậy. Xác nhận thực nghiệm: 4 tổ hợp topic="...Grade A..." đều bị chặn
    # dù không liên quan GRADE. Thu hẹp bằng CỬA SỔ NGỮ CẢNH ±40 ký tự quanh
    # "grade [a-d]" — chỉ coi là vi phạm nếu có từ khóa khung GRADE-chứng-cứ
    # gần đó. Đây là phép THU HẸP thuần túy (chỉ bớt false-positive, giữ
    # nguyên true-positive vì mọi câu tự gán GRADE thật luôn kèm từ khóa
    # ngữ cảnh theo đúng mẫu artifact tự in) — không tạo lỗi đối xứng.
    _grade_context_kw = (
        "chứng cứ", "khuyến cáo", "chất lượng", "certainty",
        "quality of evidence", "strength of recommendation",
    )
    _grade_violation = None
    for _m in re.finditer(r"grade\s+[a-d]\b", artifact_normalized):
        _window = artifact_normalized[max(0, _m.start() - 40):_m.end() + 40]
        if any(kw in _window for kw in _grade_context_kw):
            _grade_violation = _m.group(0)
            break
    if _grade_violation is None and "độ mạnh khuyến cáo" in artifact_normalized:
        _grade_violation = "độ mạnh khuyến cáo"
    if _grade_violation:
        errors.append(f"R4 🟡 Phát hiện nhãn GRADE — kiểm xem có nguồn không (khớp: '{_grade_violation}')")
    else:
        warnings.append("R4 ✅ Không tự gán GRADE")

    # R5 — TÁCH 2 TRỤC. THÊM 2026-07-28: quy tắc này vắng mặt hoàn toàn ở G0 dù
    # CLAUDE.md liệt kê R1–R7. Ở cổng G0, vi phạm cụ thể là: một artifact "câu hỏi
    # nghiên cứu" đi kèm khuyến cáo áp dụng cho bệnh nhân — trộn trục CHỨNG CỨ với
    # trục KHUYẾN CÁO LÂM SÀNG, đúng thứ chỉ được phép xuất hiện sau Cổng A.
    # SỬA 2026-07-31 (audit tautology vòng 2 — reverse-tautology thật): regex
    # cũ quét TOÀN VĂN không phân biệt CÂU HỎI NGHIÊN CỨU dạng PICO ("có nên
    # dùng X cho bệnh nhân Y không?") với CHỈ THỊ LÂM SÀNG khẳng định — trong
    # khi mẫu câu hỏi PICO điều trị phổ biến nhất chính là "Nên dùng/chỉ định
    # X cho bệnh nhân Y (...) không?", R5 cũ tự chặn ĐÚNG loại câu hỏi mà G0
    # được thiết kế để phục vụ (mục "☐ Điều trị" có sẵn trong artifact). Xác
    # nhận thực nghiệm: topic="Nên dùng statin cho bệnh nhân đái tháo đường
    # không" (câu hỏi PICO chuẩn) bị chặn ở mọi tổ hợp. Thu hẹp: quét theo
    # CÂU chứa khớp (ranh giới .!?\n), bỏ qua nếu câu chứa "có nên" TRƯỚC vị
    # trí khớp, HOẶC câu kết ở "không", HOẶC câu có dấu "?" — vẫn bắt đúng
    # chỉ thị khẳng định thật (không có các dấu hiệu câu hỏi trên).
    # GIỚI HẠN THẬT (không giấu): đây là đánh đổi precision/recall có chủ ý,
    # không giải quyết triệt để bài toán phân biệt câu-hỏi-vs-chỉ-thị bằng
    # regex thuần (không có bộ phân tích ngữ nghĩa tiếng Việt nào làm ground
    # truth).
    # THU HẸP LỖ LÁCH 2026-08-30 (audit cổng, khoảng hở #4): ví dụ bypass từng
    # ghi ở đây ("Có nên kê ngay 500mg X cho bệnh nhân tại phòng cấp cứu
    # không?" LỌT qua R5 vì có vỏ câu hỏi) nay bị bắt lại bằng luật HẸP: câu
    # DẠNG CÂU HỎI vẫn bị coi là chỉ thị lâm sàng khi hội đủ CẢ HAI dấu hiệu
    # (a) động từ y lệnh đi liền "ngay" (kê/cho/dùng/chỉ định/tiêm/truyền
    # ngay) VÀ (b) liều CỤ THỂ (số + đơn vị mg/mcg/g/ml/UI...). Đòi cả hai vì
    # từng dấu hiệu riêng lẻ đều xuất hiện trong PICO hợp lệ: "bắt đầu kháng
    # sinh ngay hay trì hoãn" là timing-PICO không liều; "aspirin 81mg để dự
    # phòng tiên phát" là liều không y lệnh tức thời. Đánh đổi còn lại (nói
    # thật): một timing-PICO hiếm viết đúng kiểu "kê ngay <liều>" sẽ bị nhắc
    # viết lại theo khung quần thể — đó là chủ đích của R5, không phải tác
    # dụng phụ.
    _clinical_advice_re = re.compile(
        r"nên (kê|dùng|chỉ định|điều trị|cho bệnh nhân)|khuyến cáo (dùng|điều trị)|"
        r"chỉ định cho bệnh nhân"
    )
    _r5_imperative_ngay_re = re.compile(
        r"(kê|cho|dùng|chỉ định|tiêm|truyền)\s+ngay\b"
    )
    # artifact_normalized đã lower() nên đơn vị viết thường (ui/iu đủ phủ UI/IU).
    _r5_dose_re = re.compile(
        r"\d+([.,]\d+)?\s*(mg|mcg|µg|ug|g|ml|l|đơn vị|ui|iu)\b"
    )
    _clinical_advice = None
    _clinical_advice_via_dose = False
    for _m in _clinical_advice_re.finditer(artifact_normalized):
        _sent_start = max(
            artifact_normalized.rfind(".", 0, _m.start()),
            artifact_normalized.rfind("!", 0, _m.start()),
            artifact_normalized.rfind("?", 0, _m.start()),
            artifact_normalized.rfind("\n", 0, _m.start()),
        ) + 1
        _sent_end_candidates = [
            artifact_normalized.find(c, _m.end())
            for c in (".", "!", "?", "\n")
        ]
        _sent_end_candidates = [c for c in _sent_end_candidates if c != -1]
        _sent_end = min(_sent_end_candidates) + 1 if _sent_end_candidates else len(artifact_normalized)
        _sentence = artifact_normalized[_sent_start:_sent_end]
        _is_question = (
            "có nên" in artifact_normalized[_sent_start:_m.start()]
            or _sentence.rstrip().rstrip(".!?").endswith("không")
            or "?" in _sentence
        )
        # Luật hẹp 2026-08-30: vỏ câu hỏi KHÔNG miễn trừ khi câu mang y lệnh
        # liều tức thời (cả hai regex cùng khớp — xem chú thích trên).
        _imperative_dose = bool(
            _r5_imperative_ngay_re.search(_sentence)
            and _r5_dose_re.search(_sentence)
        )
        if not _is_question or _imperative_dose:
            _clinical_advice = _m
            _clinical_advice_via_dose = _is_question and _imperative_dose
            break
    if _clinical_advice:
        _via = (
            " — vỏ câu hỏi nhưng mang y lệnh liều tức thời"
            if _clinical_advice_via_dose
            else ""
        )
        errors.append(
            "R5 🔴 Artifact G0 chứa khuyến cáo ĐIỀU TRỊ cho bệnh nhân — G0 chỉ đặt câu "
            f"hỏi nghiên cứu, không phải cổng lâm sàng (khớp: '{_clinical_advice.group(0)}'{_via})"
        )
    else:
        warnings.append("R5 ✅ Không trộn trục khuyến cáo lâm sàng vào cổng nghiên cứu")

    # R6 — Gắn [CẦN BỔ SUNG] khi thiếu
    # ★ PHẠM VI THẬT (audit toàn diện G0-G10, finding G0-03 — 2026-07-30):
    # generate_a1_artifact() in CỨNG các nhãn "[CẦN BÁC SĨ XÁC NHẬN]"/
    # "[CẦN BÁC SĨ ẤN ĐỊNH]" ở PHẦN 1/1b/2 (P/I/C/O, giả thuyết, FINER) VÔ ĐIỀU
    # KIỆN — không nhánh nào của hàm đó bỏ qua các nhãn này, bất kể topic/kết
    # quả PubMed. Vì guardrail_check_g0() luôn được gọi NGAY SAU generate_a1_artifact()
    # trên đúng chuỗi vừa sinh (xem bước 6/8 trong main()), R6 KHÔNG THỂ BLOCK qua
    # pipeline thật — nó chỉ có khả năng bắt được việc một code path khác (hoặc một
    # artifact đã bị cắt/sửa tay trước khi đưa vào hàm này) làm mất các nhãn đó. R6
    # KHÔNG phải và không thể là thước đo "bác sĩ đã điền đủ PICO chưa" — việc đó do
    # g0_quality_gate.py (tiêu chí G0-HUMAN-01..07) đảm nhiệm, đọc study_meta.json
    # chứ không đọc artifact .md này.
    has_can_label = "[CẦN BÁC SĨ XÁC NHẬN]" in artifact or "[CẦN BỔ SUNG]" in artifact
    # 20/11/2026: PI đã chốt G0 ⇒ A1 ẩn khung soạn lần đầu (không còn phần chưa hoàn chỉnh để gắn nhãn). Vẫn bắt văn
    # bản bị cắt: phải còn đủ dấu của PHẦN 1 (đã chốt) và PHẦN 2.
    da_chot_day_du = ("## PHẦN 1 — PICO / PECO (đã chốt — chỉ đọc)" in artifact
                      and "## PHẦN 2 — KIỂM FINER (đã chốt — chỉ đọc)" in artifact)
    if not has_can_label and not da_chot_day_du:
        errors.append("R6 🔴 Thiếu nhãn [CẦN...] cho phần chưa hoàn chỉnh")
    else:
        warnings.append("R6 ✅ Các phần chưa hoàn chỉnh đã gắn nhãn [CẦN...]")

    # R7 — Disclaimer
    # ★ PHẠM VI THẬT (G0-03): dòng "Cần bác sĩ kiểm chứng." được generate_a1_artifact()
    # in CỨNG vô điều kiện ở cả tiêu đề mở đầu lẫn dòng cuối cùng của artifact — không
    # nhánh nào bỏ qua nó. Cùng lý do như R6: qua pipeline thật R7 KHÔNG THỂ BLOCK; nó
    # chỉ bắt được việc disclaimer bị xoá SAU khi artifact đã sinh ra (bug ghi file,
    # tampering, sửa tay) — không phải một kiểm tra chất lượng nội dung cho đề tài cụ thể.
    if "cần bác sĩ kiểm chứng" not in artifact.lower():
        errors.append("R7 🔴 Thiếu disclaimer 'Cần bác sĩ kiểm chứng'")
    else:
        warnings.append("R7 ✅ Có disclaimer")

    # [BẢN NHÁP] label
    # ★ PHẠM VI THẬT (G0-03): "[BẢN NHÁP TỰ ĐỘNG]" cũng được generate_a1_artifact() in
    # CỨNG vô điều kiện ở dòng cuối cùng — cùng lý do như R6/R7, R_LABEL KHÔNG THỂ
    # BLOCK qua pipeline thật, chỉ bắt được tampering/truncation xảy ra SAU khi sinh.
    if "[BẢN NHÁP TỰ ĐỘNG]" not in artifact:
        errors.append("R_LABEL 🟡 Nên gắn nhãn [BẢN NHÁP TỰ ĐỘNG]")
    else:
        warnings.append("R_LABEL ✅ Có nhãn bản nháp")

    passed = len(errors) == 0
    return {"passed": passed, "errors": errors, "warnings": warnings}


# ════════════════════════════════════════════════════════════════════════════
# 7. XUẤT DOCX (dùng gen_research_docx nếu có)
# ════════════════════════════════════════════════════════════════════════════

def export_docx(artifact_md: str, study_name: str, out_dir: Path) -> Optional[Path]:
    """Xuất Word của A1 qua CỬA RA WORD CHUNG.

    06/12/2026 — thay bộ dựng riêng của cổng (in nguyên «>», «**», «`», «[x]», bảng Markdown thành chữ, đề mục không
    mang cấp ⇒ Mục lục/ngăn Điều hướng trống) — nguyên nhân gốc Word artifact chưa đạt chuẩn trình bày; mọi cổng nay
    ra Word qua MỘT đường `xuat_docx_chuan.xuat_word`."""
    try:
        import xuat_docx_chuan as XDC  # noqa: PLC0415

        return XDC.xuat_word(artifact_md, Path(out_dir) / f"G0_A1_PICO_FINER_{study_name}.docx")
    except ImportError:
        print("  ⚠ python-docx không cài — bỏ qua xuất DOCX")
        return None
    except Exception as e:  # noqa: BLE001
        print(f"  ⚠ Lỗi xuất DOCX: {e}")
        return None


# ════════════════════════════════════════════════════════════════════════════
# 8. GHI CHECKPOINT
# ════════════════════════════════════════════════════════════════════════════

def write_checkpoint(study_name: str, out_dir: Path, results: dict,
                     gaps: dict, guardrail: dict, artifact_path: Path,
                     docx_path: Optional[Path],
                     topic: str = "", base_query: str = "",
                     registry: Optional[dict] = None,
                     blocked: bool = False) -> Path:
    """Ghi JSON checkpoint để so-cai-ghi-nho và dieu-phoi-nghien-cuu resume được.

    ★ MỞ RỘNG 2026-07-28 sau khi grep mọi nơi tiêu thụ file này. Ba lệch hợp đồng
    THẬT đã được vá tại đây (sửa một chỗ, thay vì sửa từng cổng tiêu thụ):

    1. `run_g9_auto.py:578` đọc `g0.get("n_sr", 0)` ở TOP-LEVEL trong khi G0 ghi
       LỒNG trong `pubmed_results` → thư gửi tổng biên tập tạp chí in nguyên văn
       "Current evidence includes 0 systematic review(s) and 0 randomized
       controlled trial(s)" cho MỌI đề tài. Một khẳng định sai gửi ra ngoài.
    2. `run_pipeline_integrated.py` đọc `pmids_verified`, `n_pmids`, `evidence_note`
       ở TOP-LEVEL — cả ba chưa từng tồn tại → đề cương 16 mục trình Hội đồng Đạo
       đức tự khai "0 PMID đã xác minh" và không có tài liệu tham khảo.
    3. `g1_quality_gate.collect_evidence_identifiers` tìm `pubmed_results.all_pmids`
       (danh sách) — G0 chỉ ghi số đếm, nên G1 phải lùi về regex trên file .md vốn
       đã bị cắt còn 5 bài mỗi mục → Evidence Ledger G1 mất phần lớn PMID.

    Các khóa top-level dưới đây là BẢN SAO có chủ ý (không phải trùng lặp do cẩu
    thả): giữ nguyên khối `pubmed_results` để không phá cổng đang đọc đúng.
    """
    all_pmids = list(results.get("all_pmids") or [])
    # gate_status phải NÓI THẬT trạng thái, không phải hằng số. Trước đây luôn là
    # "DRAFT — CHỜ BÁC SĨ XÁC NHẬN PICO" kể cả khi cổng BỊ CHẶN hoặc guardrail đỏ,
    # nên study_readiness.py/list_studies.py đọc vào đều báo "✅ có checkpoint".
    if blocked:
        gate_status = "BLOCKED — thiếu bằng chứng thật (xem needs_input)"
    elif not guardrail.get("passed", True):
        gate_status = "BLOCKED — guardrail liêm chính chưa sạch"
    else:
        gate_status = "DRAFT — CHỜ BÁC SĨ CHỐT PICO trong study_meta.json (gate_params.G0)"

    checkpoint = {
        "study": study_name,
        "gate": "G0",
        "gate_status": gate_status,
        "generated_at": datetime.now().isoformat(),
        "topic": topic,
        "base_query": base_query,
        "pubmed_results": {
            "total_found": results["total"],
            "n_pmids": len(all_pmids),
            # Danh sách PMID THẬT — g1_quality_gate đọc khóa này.
            "all_pmids": all_pmids,
            "n_sr": gaps["n_sr"],
            "n_rct": gaps["n_rct"],
            "n_guideline": gaps["n_guide"],
            "n_observational": gaps.get("n_observational", 0),
            "n_recent": gaps["n_recent"],
            "most_recent_year": gaps["most_recent_year"],
            # Độ TIN CẬY của chính các con số trên — trước đây bị bỏ rơi, nên cổng
            # sau nhận "n_sr = 0" mà không có cách nào biết đó là "đã tra, không có"
            # hay "không tra được".
            "counts_are_real": gaps.get("counts_are_real", False),
            "counts_unavailable": gaps.get("counts_unavailable", []),
            "query_errors": results.get("query_errors") or {},
        },
        # ── Bản sao TOP-LEVEL cho các cổng đang đọc ở cấp này (xem docstring) ──
        "n_sr": gaps["n_sr"],
        "n_rct": gaps["n_rct"],
        "n_pmids": len(all_pmids),
        "pmids_verified": all_pmids,
        "evidence_note": gaps["evidence_level"],
        "evidence_level": gaps["evidence_level"],
        "research_gaps": gaps["gaps"],
        "design_suggestion": gaps["design_hint"],
        "novelty_concern": gaps.get("novelty_concern"),
        # Kết quả tra đăng ký — g0_quality_gate đọc khóa này (G0-AUTO-06).
        "registry_check": registry or {"checked": False, "error": "chưa tra"},
        "guardrail": {
            "passed": guardrail["passed"],
            "n_errors": len(guardrail["errors"]),
            "errors": guardrail["errors"],
        },
        "artifacts": {
            "A1_markdown": _duong_dan_luu(artifact_path),
            "A1_docx": _duong_dan_luu(docx_path),
        },
        "pending_doctor_actions": [
            "Điền PICO 4 thành phần vào study_meta.json → gate_params.G0",
            "Ấn định kết cục chính DUY NHẤT + thang đo + thời điểm đo",
            "Điền giả thuyết H0/H1 + chiều kỳ vọng + loại kiểm định",
            "Đánh giá FINER đủ 5 tiêu chí (F và E máy không tự làm được)",
            "Đọc lại bằng chứng §3 + §3.6 rồi biện minh tính mới",
            f"Chạy: python tools/g0_quality_gate.py --study {study_name}",
        ],
        "next_gate": "G1 — Thiết kế nghiên cứu (CHỈ sau khi G0 đạt PASS_G0_CONFIRMED)",
        "disclaimer": "Cần bác sĩ kiểm chứng.",
    }
    # 11/10/2026: danh mục đọc bổ sung mà A1 trình bày (dấu vân tay G0 băm nó) — xem dung_lai_a1.
    ds, _loi_ds = GT.doc_danh_muc_bo_sung(out_dir, study_name)
    if ds is not None:
        checkpoint["danh_muc_doc_bo_sung"] = ds
    cp_path = out_dir / "G0_checkpoint.json"
    cp_path.write_text(json.dumps(checkpoint, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n")
    return cp_path


# ════════════════════════════════════════════════════════════════════════════
# 9. MAIN — CLI ENTRY POINT
# ════════════════════════════════════════════════════════════════════════════

def _duong_dan_luu(p: Optional[Path]) -> Optional[str]:
    """Đường dẫn ghi vào checkpoint: TƯƠNG ĐỐI theo gốc repo y khoa (dạng POSIX) — đường tuyệt đối làm lộ thư mục máy
    và worktree tạm vào tệp theo dõi git (đo 10/10/2026 trên C1a). Ngoài gốc repo ⇒ giữ nguyên."""
    if p is None:
        return None
    try:
        return Path(p).resolve().relative_to(_REPO_ROOT.resolve()).as_posix()
    except ValueError:
        return str(p)


def _bai_tu_raw(d: dict):
    """Một bản ghi của G0_pubmed_raw.json → đối tượng có đúng các thuộc tính _format_article_list đọc."""
    from types import SimpleNamespace  # noqa: PLC0415

    return SimpleNamespace(pmid=d.get("pmid"), title=d.get("title"), publication_date=d.get("year"),
                           journal_or_organization=d.get("journal"), url=d.get("url"), authors=d.get("authors"))


def dung_lai_a1(study: str, out_dir: Path, chi_van_ban: bool = False) -> int:
    """Dựng lại A1 (+ DOCX) từ `G0_pubmed_raw.json` + `G0_checkpoint.json` ĐÃ CÓ — KHÔNG tra lại PubMed (10/10/2026).

    Vì sao: «chấm lại ≠ dựng lại nền bằng chứng» (09/10). Khi bộ sinh A1 đổi khuôn, hoặc agent G0-T3/T4 cập nhật hai
    tệp `G0_TONG_HOP_BANG_CHUNG_<mã>.json` / `G0_KHOANG_TRONG_<mã>.json`, cần dựng lại BẢN ĐỌC mà giữ nguyên tập PMID
    (đổi tập PMID làm dấu vân tay G0 đổi ⇒ PI phải xác nhận lại). Chỉ cập nhật các khoá SUY RA của checkpoint
    (khoảng trống, mức bằng chứng, gợi ý thiết kế, guardrail, đường dẫn artifact, `danh_muc_doc_bo_sung` — từ
    11/10/2026 dấu vân tay G0 băm danh mục này nên danh mục ĐỔI thì PI phải chốt lại) rồi chấm lại bằng g0_quality_gate.
    Guardrail R1C (kiểm rút bài) vẫn chạy và CÓ THỂ gọi mạng — đó là kiểm liêm chính, không phải tìm bằng chứng mới.
    Thiếu tệp nền ⇒ mã 2, không ghi gì.

    `chi_van_ban` (20/11/2026, kiểm toàn hệ nghiên cứu): CHỈ dựng lại văn bản A1 (.md + .docx), KHÔNG ghi checkpoint
    và KHÔNG chấm có ghi — dùng khi đổi CÁCH TRÌNH BÀY trên đề tài đã chốt. Ghi checkpoint (dù chỉ đổi câu chữ suy ra,
    vd «xem §3.6» → «xem §3.6 của G0_A1») làm G0 mới hơn mọi cổng sau ⇒ pipeline_freshness báo cả chuỗi «cũ»."""
    out_dir = Path(out_dir)
    cp_path, raw_path = out_dir / "G0_checkpoint.json", out_dir / "G0_pubmed_raw.json"
    if not cp_path.is_file() or not raw_path.is_file():
        print(f"🚧 Không dựng lại được A1: thiếu {cp_path.name if not cp_path.is_file() else raw_path.name} — chạy G0 "
              "đầy đủ (có --topic) để dựng nền bằng chứng trước.")
        return GC.EXIT_BLOCKED
    cp = json.loads(cp_path.read_text(encoding="utf-8"))
    cp_goc = json.loads(json.dumps(cp))  # bản gốc để biết nội dung suy ra có đổi không
    raw = json.loads(raw_path.read_text(encoding="utf-8"))
    pr = cp.get("pubmed_results") if isinstance(cp.get("pubmed_results"), dict) else {}
    results = {k: [_bai_tu_raw(x) for x in raw.get(k) or [] if isinstance(x, dict)]
               for k in ("sr_ma", "rct", "guideline", "recent", "observational")}
    results["true_counts"] = raw.get("true_counts") or {}
    # 17/10/2026 (hội đồng G0 C1a, G0-DG-20261017T100649-43a39c66): không nạp provenance thì A1 dựng lại luôn in
    # «Nhánh KHÔNG lọc thiết kế: chưa có…» dù raw có nhánh đó — PI mất lời nhắc rà bài bộ lọc đã loại.
    results["provenance"] = dict((raw.get("search_provenance") or {}).get("nhanh") or {})
    results["all_pmids"] = list(pr.get("all_pmids") or cp.get("pmids_verified") or [])
    results["total"] = pr.get("total_found", sum(len(results[k]) for k in ("sr_ma", "rct", "guideline", "recent",
                                                                          "observational")))
    results["query_errors"] = ((raw.get("search_provenance") or {}).get("loi_nhanh")
                               or pr.get("query_errors") or {})
    topic, base = str(cp.get("topic") or ""), str(cp.get("base_query") or "")
    registry = cp.get("registry_check") if isinstance(cp.get("registry_check"), dict) else None
    meta = GC.load_study_meta(out_dir)
    gaps = analyze_evidence_gaps(results, topic, registry=registry, meta=meta, base_query=base)
    run_date = datetime.now().strftime("%Y-%m-%d %H:%M")
    gia_lap = _nguon_gia_lap_da_luu(raw)  # 10/12/2026: nhãn theo NGUỒN GỐC lượt tra, không theo cấu hình lúc dựng lại
    if gia_lap is not None:
        print(f"  ⚠ Lượt tra đã lưu KHÔNG phải PubMed thật ({gia_lap}) — §3 của A1 gắn nhãn GIẢ LẬP.")
    artifact_md = generate_a1_artifact(topic, study, {"base": base}, results, gaps, run_date,
                                       registry=registry, meta=meta, out_dir=out_dir,
                                       ngay_tra=(raw.get("search_provenance") or {}).get("ngay_tra"),
                                       ly_do_gia_lap=gia_lap)
    md_path = out_dir / f"G0_A1_PICO_FINER_{study}.md"
    if chi_van_ban:  # chỉ văn bản: guardrail TRƯỚC khi ghi — lỗi thì không đụng bản đang có
        guardrail = guardrail_check_g0(artifact_md, results)
        if not guardrail["passed"]:
            print("  🔴 Guardrail lỗi — KHÔNG ghi văn bản A1: " + "; ".join(guardrail["errors"][:3]))
            return GC.EXIT_BLOCKED
    if md_path.exists():
        backup = out_dir / f"G0_A1_PICO_FINER_{study}.bak-{datetime.now():%Y%m%d-%H%M%S}.md"
        backup.write_text(md_path.read_text(encoding="utf-8"), encoding="utf-8", newline="\n")
        print(f"  ↩ Đã sao lưu bản A1 cũ: {backup.name}")
    md_path.write_text(artifact_md, encoding="utf-8", newline="\n")
    if not chi_van_ban:  # chỉ văn bản đã chạy guardrail ở trên (R1C có thể gọi mạng — không chạy lại)
        guardrail = guardrail_check_g0(artifact_md, results)
    docx_path = export_docx(artifact_md, study, out_dir)
    if chi_van_ban:
        quality = G0Q.evaluate_study(study, out_dir, write=False)
        print(f"  📝 Đã dựng lại {md_path.name} (+ .docx) — CHỈ văn bản, checkpoint G0 giữ nguyên")
        print("  🔴 Guardrail: ✅ PASS")
        print(f"  🧭 G0 quality (chấm không ghi): {quality['status']}")
        print("  Cần bác sĩ kiểm chứng.")
        return GC.EXIT_OK
    pr = dict(pr)
    pr["most_recent_year"] = gaps["most_recent_year"]
    cp.update({
        "pubmed_results": pr,
        "evidence_note": gaps["evidence_level"], "evidence_level": gaps["evidence_level"],
        "research_gaps": gaps["gaps"], "design_suggestion": gaps["design_hint"],
        "novelty_concern": gaps.get("novelty_concern"),
        "guardrail": {"passed": guardrail["passed"], "n_errors": len(guardrail["errors"]),
                      "errors": guardrail["errors"]},
        "artifacts": {"A1_markdown": _duong_dan_luu(md_path), "A1_docx": _duong_dan_luu(docx_path)},
        "a1_dung_lai_luc": datetime.now().isoformat(timespec="seconds"),
    })
    # 11/10/2026: ghi danh mục đọc bổ sung mà A1 vừa trình bày — dấu vân tay G0 băm nó (g0_quality_gate). Tệp tổng hợp
    # hỏng ⇒ KHÔNG ghi đè khoá cũ (không đo được ≠ rỗng); G0-AUTO-05 báo lệch để agent sửa rồi dựng lại.
    ds, loi_ds = GT.doc_danh_muc_bo_sung(out_dir, study)
    if ds is not None:
        cp["danh_muc_doc_bo_sung"] = ds
    else:
        print(f"  ⚠ Không đọc được danh mục đọc bổ sung ({loi_ds}) — checkpoint giữ danh mục cũ.")
    # 20/11/2026 (kiểm toàn hệ nghiên cứu): chỉ ghi checkpoint khi nội dung SUY RA đổi (bỏ qua dấu giờ dựng lại).
    # Ghi mỗi lần làm G0 mới hơn mọi cổng sau ⇒ pipeline_freshness báo cả chuỗi «cũ», G10-AUTO-03 chặn — đo trên bản
    # sao C1a: dựng lại A1 chỉ để đổi câu chữ đã làm G10 READY thành BLOCKED.
    _khong_gio = {"a1_dung_lai_luc"}
    doi = ({k: v for k, v in cp.items() if k not in _khong_gio}
           != {k: v for k, v in cp_goc.items() if k not in _khong_gio})
    if doi:
        cp_path.write_text(json.dumps(cp, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n")
    else:
        print("  ⏸ G0_checkpoint.json giữ nguyên — nội dung suy ra không đổi (không làm các cổng sau thành «cũ»)")
    quality = G0Q.evaluate_study(study, out_dir, write=doi)
    print(f"  📝 Đã dựng lại {md_path.name} từ {len(results['all_pmids'])} PMID đã lưu (không tra lại PubMed)")
    print(f"  🔴 Guardrail: {'✅ PASS' if guardrail['passed'] else str(len(guardrail['errors'])) + ' LỖI'}")
    print(f"  🧭 G0 quality: {quality['status']}")
    print("  Cần bác sĩ kiểm chứng.")
    if not guardrail["passed"] or quality["status"] == G0Q.STATUS_BLOCKED:
        return GC.EXIT_GUARDRAIL_FAIL
    return GC.EXIT_OK


def _thu_muc_de_tai(study: str) -> Path:
    """Thư mục đề tài exports/<study>/ — neo theo GỐC REPO y khoa (_REPO_ROOT), KHÔNG theo thư mục đang đứng.

    06/10/2026: bản cũ dùng Path("exports")/study ⇒ chạy `python medical-ebm-automation/tools/run_gN_auto.py` từ repo
    gốc (đúng lệnh vài agent hướng dẫn) đẻ exports/ ở repo gốc, trong khi G3–G10 (BASE/"exports") đọc
    medical-ebm-automation/exports/ ⇒ hồ sơ MỘT đề tài tách làm hai nơi. Test cô lập bằng cách vá _REPO_ROOT.
    """
    return _REPO_ROOT / "exports" / study


def main():
    parser = argparse.ArgumentParser(
        description="G0 Auto — Tự động hóa cổng G0: câu hỏi nghiên cứu + PubMed search thật"
    )
    parser.add_argument("--topic", required=False, default=None,
                        help="Chủ đề nghiên cứu (tiếng Việt hoặc Anh)")
    parser.add_argument("--study", required=True,
                        help="Mã/tên đề tài (dùng đặt tên file, không dấu, không khoảng trắng)")
    parser.add_argument("--query-en", default=None,
                        help="Truy vấn PubMed tiếng Anh (tuỳ chọn — nếu không có, tự chuyển)")
    parser.add_argument("--max-results", type=int, default=15,
                        help="Số kết quả tối đa mỗi loại query (mặc định: 15)")
    parser.add_argument("--email", default=None,
                        help="Email NCBI (mặc định: NCBI_EMAIL từ biến môi trường/kho secrets)")
    parser.add_argument("--skip-registry", action="store_true",
                        help="Bỏ qua bước tra ClinicalTrials.gov (chạy offline/nhanh). "
                             "Khi bỏ qua, artifact GHI RÕ là CHƯA TRA — không coi như "
                             "'không có nghiên cứu trùng'.")
    parser.add_argument("--repo-root", default=None,
                        help="Gốc repo chứa exports/ (mặc định: repo y khoa chứa công cụ này — KHÔNG theo thư mục đang "
                             "đứng). Dùng cho test cô lập hoặc bản sao đo thử.")
    parser.add_argument("--dung-lai-a1", action="store_true",
                        help="Dựng lại A1 (+DOCX) từ G0_pubmed_raw.json + G0_checkpoint.json đã có — KHÔNG tra lại "
                             "PubMed; đọc hai tệp agent G0-T3/T4 (10/10/2026). Không cần --topic.")
    parser.add_argument("--chi-van-ban", action="store_true",
                        help="Đi cùng --dung-lai-a1: CHỈ dựng lại văn bản A1 (.md + .docx), KHÔNG ghi checkpoint G0 "
                             "(đổi cách trình bày trên đề tài đã chốt mà không làm các cổng sau thành «cũ»).")
    args = parser.parse_args()
    # --topic chỉ được bỏ khi dựng lại: thiếu --topic ở lượt chạy đầy đủ từng ghi checkpoint BLOCKED đè hồ sơ có sẵn.
    if args.topic is None and not args.dung_lai_a1:
        parser.error("cần --topic (hoặc --dung-lai-a1 để dựng lại A1 từ dữ liệu đã lưu)")
    if args.chi_van_ban and not args.dung_lai_a1:
        parser.error("--chi-van-ban chỉ đi cùng --dung-lai-a1")
    if args.repo_root:
        global _REPO_ROOT
        _REPO_ROOT = Path(args.repo_root).resolve()
    GC.ensure_utf8_stdout()
    import so_khoa as SK  # noqa: PLC0415 — chặn ghi đè cổng đang KHOÁ (sổ khoá; CAPA-20261202-01)
    SK.dung_neu_cong_khoa(_thu_muc_de_tai(re.sub(r'[^\w\-]', '_', args.study.strip().replace(" ", "-"))), "G0")
    import cua_vao_cong as CV  # noqa: PLC0415 — cửa vào chung G0–G10 (06/12/2026): đầu vào sai hợp đồng ⇒ dừng TRƯỚC mọi bước ghi
    CV.chan_neu_loi(_thu_muc_de_tai(re.sub(r'[^\w\-]', '_', args.study.strip().replace(" ", "-"))), "G0")
    if args.dung_lai_a1:
        _ma = re.sub(r'[^\w\-]', '_', args.study.strip().replace(" ", "-"))
        return dung_lai_a1(_ma, _thu_muc_de_tai(_ma), chi_van_ban=args.chi_van_ban)

    # Ghi đè email nếu có
    if args.email:
        os.environ["NCBI_EMAIL"] = args.email
        # `settings` đã dựng lúc import app.sources.pubmed — chỉ gán biến môi trường thì --email VÔ TÁC DỤNG (27/09/2026)
        from app.config import settings as _cau_hinh
        _cau_hinh.ncbi_email = args.email
    if _ly_do_gia_lap() == "thiếu NCBI_EMAIL":
        print("⚠ Thiếu NCBI_EMAIL — PubMed sẽ trả dữ liệu GIẢ LẬP, §3 của A1 bị gắn nhãn «KHÔNG DÙNG». "
              "Khai NCBI_EMAIL trong kho secrets hoặc chạy lại với --email.")

    run_date = datetime.now().strftime("%Y-%m-%d %H:%M")
    # SỬA: --study chỉ thay khoảng trắng, không loại "/", ".." — có thể ghi
    # file ra ngoài exports/ nếu ai đó gõ study chứa ký tự đường dẫn đặc biệt.
    study = re.sub(r'[^\w\-]', '_', args.study.strip().replace(" ", "-"))

    print(f"\n{'='*65}")
    print(f"  G0 AUTO — {study}")
    print(f"  Topic: {args.topic}")
    print(f"  Thời gian: {run_date}")
    print(f"{'='*65}\n")

    # ★ VÁ 2026-07-28: topic rỗng trước đây dừng bằng SystemExit(2) NGAY trong
    # build_pubmed_query — đúng mã thoát nhưng KHÔNG tạo thư mục, KHÔNG ghi
    # checkpoint, KHÔNG có needs_input, tức vi phạm chính hợp đồng gate_contract
    # ("BLOCKED = ĐÃ ghi checkpoint DRAFT + needs_input"). Pipeline đọc vào không
    # thấy gì để chẩn đoán. Nay dừng ở tầng CLI và để lại dấu vết máy đọc được.
    if not (args.topic or "").strip():
        out_dir = _thu_muc_de_tai(study)
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / "G0_checkpoint.json").write_text(json.dumps({
            "study": study, "gate": "G0",
            "gate_status": "BLOCKED — chưa có chủ đề nghiên cứu",
            "generated_at": datetime.now().isoformat(),
            "topic": "", "base_query": "",
            "core_value": GC.core_value("topic", "", is_empty=True),
            "needs_input": GC.needs_input(
                GC.REASON_MISSING_PUBMED,
                "G0 không thể tìm bằng chứng cho một đề tài chưa có tên. "
                "--topic rỗng hoặc chỉ có khoảng trắng.",
                f'python tools/run_g0_auto.py --study {study} --topic "<chủ đề nghiên cứu>"',
                must_not_fabricate=["topic", "PMID"],
                study_meta_patch={"topic": "<chủ đề nghiên cứu>"},
            ),
            "guardrail": {"passed": False, "n_errors": 1,
                          "errors": ["R1 🔴 Không có chủ đề — không có nguồn nào để tra"]},
            "disclaimer": "Cần bác sĩ kiểm chứng.",
        }, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n")
        print("🚧 G0 DỪNG: --topic rỗng. Đã ghi checkpoint BLOCKED tại "
              f"{out_dir / 'G0_checkpoint.json'}")
        return GC.EXIT_BLOCKED

    # THÊM 2026-07-17: mỗi đề tài PHẢI có 1 thư mục riêng exports/<study>/ dùng
    # xuyên suốt G0-G10 (lưu trữ + theo dõi tại đó) — nhưng trước đây KHÔNG có
    # gì cảnh báo nếu bác sĩ gõ nhầm --study trùng với MÃ đã dùng cho MỘT ĐỀ TÀI
    # KHÁC (topic khác hẳn) — hệ sẽ âm thầm ghi đè/pha trộn 2 đề tài vào cùng 1
    # thư mục. Phát hiện thật: đề tài hài lòng bệnh nhân C1a từng có 2 thư mục
    # riêng biệt (KKB-HAI-LONG-2026 rỗng + hai-long-benh-nhan-C1a-BVQY175 thật)
    # do gõ mã khác nhau cho CÙNG 1 đề tài — chiều ngược (gõ TRÙNG mã cho khác
    # đề tài) nguy hiểm hơn vì âm thầm trộn lẫn dữ liệu, không tự lộ ra. Cảnh
    # báo (không chặn cứng — bác sĩ có thể đang hợp lệ chạy lại G0 với topic đã
    # diễn đạt lại cho CÙNG đề tài).
    _warn_if_topic_collision(_thu_muc_de_tai(study), args.topic)

    # 1. Xây truy vấn
    print("📋 Bước 1/7: Xây dựng truy vấn PubMed...")
    _meta = GC.load_study_meta(_thu_muc_de_tai(study))
    if not args.query_en:
        # 28/12/2026: chạy THẲNG lệnh này mà không gõ --query-en thì câu tìm đã khai trong study_meta từng bị bỏ qua (chỉ
        # run_pipeline đọc), G0 tra bằng câu máy dịch còn G0-AUTO-08 lại coi là câu do người viết. Một luật đọc cho cả hai.
        from run_pipeline import _query_en_mong_muon  # noqa: PLC0415
        args.query_en = _query_en_mong_muon(_meta)[0]
    queries = build_pubmed_query(args.topic, args.query_en, meta=_meta)
    if queries["nguon"] == NGUON_CHUA_DICH:
        return _dung_vi_chua_dich(study, args.topic, queries["chu_chung"])
    print(f"  Base query: {queries['base']}  (nguồn: {queries.get('nguon')})")

    # 2. Tìm kiếm PubMed thật
    print("\n🔍 Bước 2/8: Tìm kiếm PubMed thật (có thể mất 10-30 giây)...")
    results = run_pubmed_searches(queries, args.max_results)
    print(f"  → Tổng cộng: {results['total']} bài / {len(results['all_pmids'])} PMIDs duy nhất")

    # 2b. Tra đăng ký nghiên cứu — "đã có ai ĐANG LÀM chưa"
    print("\n🧾 Bước 3/8: Tra đăng ký nghiên cứu đang tiến hành (ClinicalTrials.gov)...")
    if args.skip_registry:
        registry = TR.empty_registry(queries.get("base", ""),
                                     "bị bỏ qua bằng --skip-registry")
        print("  ⏭  Bỏ qua theo yêu cầu (--skip-registry)")
    else:
        registry = check_trial_registry(queries.get("base", args.topic))
        if registry.get("checked"):
            print(f"  → {registry['n_trials']} hồ sơ khớp, "
                  f"{registry['n_active']} đang/sắp tuyển")
        else:
            print(f"  ⚠ CHƯA TRA ĐƯỢC: {registry.get('error')}")
            print("     (KHÔNG được đọc thành 'không có ai đang làm')")

    # 3. Phân tích khoảng trống
    print("\n📊 Bước 4/8: Phân tích bằng chứng & khoảng trống...")
    gaps = analyze_evidence_gaps(results, args.topic, registry=registry, meta=_meta,
                                 base_query=queries.get("base", ""))
    print(f"  → Mức độ evidence: {gaps['evidence_level']}")
    print(f"  → Khoảng trống: {len(gaps['gaps'])} điểm")

    # 4. Sinh artifact A1
    print("\n✍️  Bước 5/8: Sinh artifact A1 (PICO + Giả thuyết + FINER + Evidence + Gap)...")
    artifact_md = generate_a1_artifact(args.topic, study, queries, results, gaps, run_date,
                                       registry=registry, meta=_meta, out_dir=_thu_muc_de_tai(study))

    # 5. Lưu artifact
    out_dir = _thu_muc_de_tai(study)
    out_dir.mkdir(parents=True, exist_ok=True)
    md_path = out_dir / f"G0_A1_PICO_FINER_{study}.md"
    # ★ THÊM 2026-07-28: chạy lại G0 GHI ĐÈ file này. Nếu bác sĩ đã điền tay PICO
    # vào bản .md cũ (chính artifact cũ từng dặn làm vậy), lần chạy lại xoá sạch mà
    # không cảnh báo. Nay giữ một bản sao trước khi ghi đè. (Nơi chốt chính thức đã
    # chuyển sang study_meta.json — file này chỉ là bản đọc.)
    if md_path.exists():
        backup = out_dir / f"G0_A1_PICO_FINER_{study}.bak-{datetime.now():%Y%m%d-%H%M%S}.md"
        try:
            backup.write_text(md_path.read_text(encoding="utf-8"), encoding="utf-8", newline="\n")
            print(f"  ↩ Đã sao lưu bản A1 cũ: {backup.name}")
        except OSError as e:
            print(f"  ⚠ Không sao lưu được bản A1 cũ ({e}) — vẫn tiếp tục ghi đè")
    md_path.write_text(artifact_md, encoding="utf-8", newline="\n")
    print(f"  → Lưu: {md_path}")

    # 6. Guardrail
    print("\n🛡️  Bước 6/8: Kiểm guardrail R1-R7...")
    guardrail = guardrail_check_g0(artifact_md, results)
    for msg in guardrail["warnings"]:
        print(f"  {msg}")
    for err in guardrail["errors"]:
        print(f"  {err}")
    status = "✅ PASS" if guardrail["passed"] else f"⚠ {len(guardrail['errors'])} LỖI"
    print(f"  → Guardrail: {status}")

    # 7. Xuất DOCX
    print("\n📄 Bước 7/8: Xuất DOCX...")
    docx_path = export_docx(artifact_md, study, out_dir)
    if docx_path:
        print(f"  → Lưu: {docx_path}")

    # 8. Checkpoint
    print("\n💾 Bước 8/8: Ghi checkpoint...")
    n_pmids = len(results["all_pmids"])
    blocked = (n_pmids == 0)
    cp_path = write_checkpoint(study, out_dir, results, gaps, guardrail, md_path, docx_path,
                              topic=args.topic, base_query=queries.get("base", ""),
                              registry=registry, blocked=blocked)
    print(f"  → Lưu: {cp_path}")

    # ── SEED study_meta.json (D4) — NƠI PIN durable cho cả chuỗi ──────────────
    # G0 là cổng ĐẦU nên là nơi tự nhiên tạo file PIN. ensure_study_meta KHÔNG
    # phá dữ liệu bác sĩ đã điền; nó tạo skeleton gate_params + cờ đời-thực để
    # bác sĩ chỉ cần điền effect size vào đúng chỗ (đóng vòng param-loss ở re-run).
    GC.ensure_study_meta(out_dir, seed={
        "title": args.topic, "topic": args.topic,
        "query_en": args.query_en, "base_query": queries.get("base", ""),
    })

    # ── HỢP ĐỒNG DỪNG: 0 PMID = GIÁ TRỊ LÕI RỖNG (không có bằng chứng thật) ────
    # Ghi needs_input MÁY-ĐỌC-ĐƯỢC vào checkpoint (không chỉ để pipeline đoán) +
    # exit 2. Nguyên nhân thường gặp: chủ đề tiếng Việt → PubMed (index tiếng Anh)
    # trả 0 kết quả; cần --query-en. Hệ KHÔNG bịa PMID để "đi tiếp".
    if blocked:
        try:
            cp = json.loads(cp_path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            cp = {}
        cp["core_value"] = GC.core_value("n_pmids", 0, is_empty=True)
        cp["needs_input"] = GC.needs_input(
            GC.REASON_MISSING_PUBMED,
            "G0 tìm được 0 PMID — truy vấn PubMed từ chủ đề tiếng Việt thường "
            "KHÔNG khớp (PubMed đánh chỉ mục tiếng Anh). Cần TỪ KHÓA TIẾNG ANH.",
            f'python tools/run_g0_auto.py --study {study} --topic "{args.topic}" '
            '--query-en "<từ khóa tiếng Anh>"',
            must_not_fabricate=["PMID"],
            study_meta_patch={"query_en": "<từ khóa PubMed tiếng Anh>"},
        )
        cp_path.write_text(json.dumps(cp, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n")
        print("  🚧 G0 DỪNG: 0 PMID — cần --query-en (hệ KHÔNG bịa PMID).")

    # Lưu JSON kết quả PubMed thô
    raw_path = out_dir / "G0_pubmed_raw.json"
    raw_results = {
        "sr_ma": [{"pmid": r.pmid, "title": r.title, "year": r.publication_date,
                   "journal": r.journal_or_organization, "url": r.url,
                   "authors": getattr(r, "authors", None)}
                  for r in results["sr_ma"]],
        "rct": [{"pmid": r.pmid, "title": r.title, "year": r.publication_date,
                 "journal": r.journal_or_organization, "url": r.url,
                   "authors": getattr(r, "authors", None)}
                for r in results["rct"]],
        "guideline": [{"pmid": r.pmid, "title": r.title, "year": r.publication_date,
                       "journal": r.journal_or_organization, "url": r.url,
                   "authors": getattr(r, "authors", None)}
                      for r in results["guideline"]],
        "recent": [{"pmid": r.pmid, "title": r.title, "year": r.publication_date,
                    "journal": r.journal_or_organization, "url": r.url,
                   "authors": getattr(r, "authors", None)}
                   for r in results["recent"]],
        # VÁ 2026-07-27: PHẢI ghi — trước đây nhánh này đếm mà không lưu, nên "bằng chứng"
        # mở được cổng lại không tồn tại ở bất kỳ file nào bác sĩ đọc được.
        "observational": [{"pmid": r.pmid, "title": r.title, "year": r.publication_date,
                           "journal": r.journal_or_organization, "url": r.url,
                   "authors": getattr(r, "authors", None)}
                          for r in results.get("observational", [])],
        # 14/10/2026 (BD-G0-T2 việc 3): nhánh không lọc thiết kế — CHỈ để đối chiếu recall, không phải nhóm bằng chứng.
        "khong_loc": [{"pmid": r.pmid, "title": r.title, "year": r.publication_date,
                       "journal": r.journal_or_organization, "url": r.url}
                      for r in results.get("khong_loc", [])],
        "true_counts": results.get("true_counts", {}),
        # VÁ 09/10/2026 (hội đồng BD-G0-T2): chiến lược tìm tái lập được — CSDL, giao diện, ngày tra, truy vấn gốc,
        # từng nhánh (chuỗi hiệu lực, bộ lọc, trần, số hit thật, PMID lấy về) và lỗi nhánh nếu có.
        "search_provenance": {
            "co_so_du_lieu": "PubMed (MEDLINE và phần còn lại của PubMed)",
            "giao_dien": "NCBI E-utilities (esearch/efetch) qua app.sources.pubmed.PubMedClient",
            "ngay_tra": datetime.now().isoformat(timespec="seconds"),
            # 10/12/2026: nguồn gốc của CHÍNH lượt tra này (None = PubMed thật) — dựng lại A1 đọc khoá này để gắn nhãn §3,
            # không đọc cấu hình của lượt dựng lại (xem _nguon_gia_lap_da_luu).
            "nguon_gia_lap": _ly_do_gia_lap(),
            "truy_van_goc": queries.get("base", ""),
            "query_en_do_nguoi_cung_cap": bool(args.query_en),
            "nhanh": results.get("provenance", {}),
            "loi_nhanh": results.get("query_errors") or {},
        },
    }
    raw_path.write_text(json.dumps(raw_results, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n")

    # ── HỢP ĐỒNG CHẤT LƯỢNG G0 (mới 2026-07-28) ──────────────────────────────
    # G0 từng là cổng DUY NHẤT không có bước này: nó in "✅ G0 HOÀN THÀNH" và thoát
    # mã 0 kể cả khi PICO còn nguyên placeholder, tức cổng khởi đầu tuyên bố hoàn
    # thành khi CÂU HỎI NGHIÊN CỨU chưa tồn tại. Nay trạng thái do g0_quality_gate
    # quyết định, và nó ĐỌC quyết định thật của bác sĩ trong study_meta.json.
    quality = G0Q.evaluate_study(study, out_dir)
    G0Q.write_quality_report(study, out_dir, quality)
    try:
        cp = json.loads(cp_path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        cp = {}
    # Vá 2026-09-06 (audit vòng 33, phát hiện #1 — CRITICAL, cùng lỗi với
    # g0_quality_gate.py::refresh_checkpoint()): thiếu khóa cấp cao nhất
    # "quality_contract_version" mà G10-AUTO-02B (tools/g10_quality_gate.py)
    # dùng để nhận diện checkpoint "hiện hành" — xem comment đầy đủ ở
    # refresh_checkpoint(). Không thêm ở đây thì G10 vẫn chặn oan vĩnh viễn dù
    # đã sửa nhánh chấm-lại-độc-lập, vì đây là đường CHẠY TRỌN G0 mặc định.
    cp["quality_contract_version"] = quality.get("contract_version")
    cp["quality_gate"] = {
        "status": quality["status"],
        "contract_version": quality.get("contract_version"),
        "automated_checks_passed": quality.get("automated_checks_passed"),
        "human_confirmation_complete": quality.get("human_confirmation_complete"),
        "pending_actions": quality.get("pending_actions", []),
        # VÁ 04/10/2026 (G0-01): dấu nội dung lúc chấm — cổng sau so với dấu hiện tại để biết bản lưu đã cũ.
        "dau_van_tay_luc_cham": quality.get("dau_van_tay_hien_tai"),
    }
    # needs_input do quality gate sinh (REASON_MISSING_PICO) chỉ ghi khi cổng CHƯA
    # bị chặn vì lý do nặng hơn (0 PMID) — không đè lý do dừng gốc.
    if not blocked and quality.get("needs_input"):
        cp["needs_input"] = quality["needs_input"]
    # VÁ 09/10/2026 (hội đồng BD-G0-T1 P2): gate_status + pending_doctor_actions lấy từ KẾT QUẢ CHẤM, không giữ hằng số
    # in cứng ở write_checkpoint — cùng một hàm với lượt chấm lại độc lập (g0_quality_gate.refresh_checkpoint).
    G0Q.dong_bo_trang_thai_checkpoint(cp, quality, study)
    cp_path.write_text(json.dumps(cp, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n")

    # Tóm tắt cuối — banner NÓI ĐÚNG trạng thái, không còn "HOÀN THÀNH" vô điều kiện.
    print(f"\n{'='*65}")
    if blocked:
        print(f"  🚧 G0 BỊ CHẶN — {study} (0 PMID: chưa có nền bằng chứng thật)")
    elif not guardrail["passed"]:
        print(f"  🚧 G0 CHƯA ĐẠT GUARDRAIL LIÊM CHÍNH — {study}")
    elif quality["status"] == G0Q.STATUS_CONFIRMED:
        print(f"  ✅ G0 ĐÃ ĐƯỢC BÁC SĨ CHỐT — {study}")
    elif quality["status"] == G0Q.STATUS_BLOCKED:
        print(f"  🚧 G0 CHƯA ĐẠT KIỂM TỰ ĐỘNG — {study}")
    else:
        print(f"  🟡 G0 ĐÃ DỰNG NỀN BẰNG CHỨNG — CHỜ BÁC SĨ CHỐT CÂU HỎI — {study}")
    print(f"{'='*65}")
    print(f"\n  📁 Đầu ra tại: {out_dir}/")
    print(f"  📝 A1 Markdown: {md_path.name}")
    if docx_path:
        print(f"  📄 A1 DOCX:     {docx_path.name}")
    _real_tag = "số hit thật" if gaps.get("counts_are_real") else "⚠ ước lượng dưới"
    print(f"  🔢 PubMed:      {gaps['n_sr']} SR | {gaps['n_rct']} RCT | "
          f"{gaps['n_guide']} Guideline | {gaps.get('n_observational', 0)} quan sát ({_real_tag})")
    if registry.get("checked"):
        print(f"  🧾 Đăng ký:     {registry['n_trials']} hồ sơ | "
              f"{registry['n_active']} đang/sắp tuyển")
    else:
        print(f"  🧾 Đăng ký:     ⚠ CHƯA TRA ĐƯỢC ({registry.get('error')})")
    print(f"  📊 Evidence:    {gaps['evidence_level']}")
    print(f"  🔴 Guardrail:   {status}")
    print(f"  🧭 G0 quality:  {quality['status']}")
    if quality.get("pending_actions"):
        print("\n  VIỆC CÒN LẠI TRƯỚC KHI ĐƯỢC GHI PASS_G0_CONFIRMED:")
        for i, action in enumerate(quality["pending_actions"], 1):
            print(f"  {i}. {action}")
    else:
        print(f"\n  Bước kế: chạy G1 (thiet-ke-nghien-cuu) cho đề tài {study}.")
    print("\n  Cần bác sĩ kiểm chứng.")
    print(f"{'='*65}\n")

    # ── NÂNG CẤP C (15/08/2026, bác sĩ duyệt): G0 xong là TỰ GOM TOÀN VĂN OA ─
    # cho nền y văn vừa dựng — đề tài mới nhận trọn sức mạnh đọc-bài-hộ/
    # đối-chiếu-số ngay từ cửa (C1a phải chạy tay mới có). FAIL-SOFT tuyệt đối:
    # gom là TIỆN ÍCH, không phải điều kiện cổng — lỗi mạng không được đổi
    # mã thoát/trạng thái G0. Bỏ qua dưới pytest (không gọi mạng trong test).
    if not blocked and "PYTEST_CURRENT_TEST" not in os.environ:
        try:
            import subprocess as _sp
            _r = _sp.run([sys.executable, str(Path(__file__).parent / "gom_toan_van_oa.py"),
                          "--study", study], capture_output=True, text=True,
                         encoding="utf-8", errors="replace", timeout=600)
            _dong = [x for x in (_r.stdout or "").splitlines() if "OA " in x or "🔴" in x]
            if _dong:
                print(f"  📚 Toàn văn OA: {_dong[-1].strip()}")
        except Exception as _e:  # noqa: BLE001 — tiện ích không được giết cổng
            print(f"  📚 Toàn văn OA: chưa gom được lượt này ({type(_e).__name__}) — "
                  "chạy lại: python3 tools/gom_toan_van_oa.py --study " + study)

    # Mã thoát rời nghĩa theo gate_contract:
    #   3 = artifact vi phạm liêm chính / kiểm tự động của G0 chưa sạch
    #   2 = DỪNG chờ input đời thực (0 PMID, hoặc PICO chưa được bác sĩ chốt)
    #   0 = G0 đã được bác sĩ chốt
    # ★ VÁ 2026-07-28: trước đây guardrail đỏ vẫn trả 0 — G0 là cổng DUY NHẤT
    # trong chuỗi thiếu EXIT_GUARDRAIL_FAIL (G1/G2/G4/G6/G7/G8/G9 đều có).
    if not guardrail["passed"] or quality["status"] == G0Q.STATUS_BLOCKED:
        return GC.EXIT_GUARDRAIL_FAIL
    if blocked or quality["status"] != G0Q.STATUS_CONFIRMED:
        return GC.EXIT_BLOCKED
    return GC.EXIT_OK


if __name__ == "__main__":
    raise SystemExit(main() or 0)
