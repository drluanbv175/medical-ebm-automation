#!/usr/bin/env python3
"""
run_g9_auto.py — TỰ ĐỘNG HÓA CỔNG G9: Liêm chính Tác giả (Author Integrity)

Cổng cứng cuối cùng trước khi nộp bản thảo ra bên ngoài.
Đọc tất cả checkpoints G0-G8 -> sinh GÓI LIÊM CHÍNH TÁC GIẢ (A10) gồm 8 phần:
  Phần 1 — ICMJE Tiêu chuẩn Tác giả (4 tiêu chí, từng tác giả)
  Phần 2 — Khai báo quan hệ/hoạt động và xung đột lợi ích
  Phần 3 — Data Availability Statement
  Phần 4 — AI Use Disclosure theo ICMJE 2026
  Phần 5 — Tuyên bố Liêm chính Nghiên cứu
  Phần 6 — Thư gửi Tạp chí (Cover Letter Shell)
  Phần 7 — Bản mẫu Phản hồi Phản biện (Response-to-Reviewers Template)
  Phần 8 — Tiêu chí qua Cổng G9 (Hard Gate — cần ký)

Bác sĩ / PI phải ký TOÀN BỘ trước khi nộp bài.
KHÔNG CÓ gói này -> KHÔNG nộp bản thảo.

Sử dụng:
    python tools/run_g9_auto.py --study "MA-DE-TAI"
    python tools/run_g9_auto.py --study "SGLT2-HFpEF-2026" --n-authors 3 --target-journal "JACC"
"""

import argparse
import json
import re
import sys

# Windows: stdout mặc định cp1252 giết print() tiếng Việt — ép UTF-8 (chốt BH55/R4)
import sys as _sys_r4
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional

for _s_r4 in (_sys_r4.stdout, _sys_r4.stderr):
    try:
        _s_r4.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

# ── Cấu hình đường dẫn ──────────────────────────────────────────────────────
_REPO_ROOT = Path(__file__).resolve().parent.parent
_TOOLS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(_REPO_ROOT))
sys.path.insert(0, str(_TOOLS_DIR))

import g9_quality_gate as G9Q  # noqa: E402
import gate_contract as GC  # noqa: E402  (hợp đồng DỪNG dùng chung — chỉ dùng load_study_meta)


def _ledger_approved(study: str, gate_id: str, artifact_path: Path) -> bool:
    """Audit 2026-07-11: G9 là cổng cứng CUỐI CÙNG trước nộp bài nhưng trước đây
    KHÔNG có xác minh mật mã ledger nào — ethics_locked/sap_locked chỉ kiểm
    checkpoint text tự do (g2_irb_number/sap_signed_date không placeholder), y hệt
    lỗ hổng đã vá ở run_stats_analysis.py/run_g6_auto.py (BL-06, 2026-07-08/09).

    Vá 2026-07-12 (audit toàn diện cổng G0-G9): trước đây hàm này TỰ CÓ một bản
    sao của cùng logic hash+not-synthetic+not-agent (1 trong 5 bản sao gần-giống-
    nhau rải khắp hệ thống — sửa 1 nơi từng quên 3 nơi khác). Nay ủy quyền cho
    gate_contract.ledger_approved() — nơi DUY NHẤT còn giữ logic này, đồng thời
    có thêm xác minh CHỮ KÝ actor thật (HMAC, xem gate_contract.py) nếu máy đã
    thiết lập khóa ký."""
    return GC.ledger_approved(gate_id, study, artifact_path, repo_root=_REPO_ROOT)

_TODAY = datetime.now().strftime("%d/%m/%Y")
_YEAR  = datetime.now().strftime("%Y")


# ════════════════════════════════════════════════════════════════════════════
# 1. ĐỌC CHECKPOINT (hàm dùng chung)
# ════════════════════════════════════════════════════════════════════════════


def load_cp(path: Path) -> dict:
    """
    Đọc file checkpoint JSON; trả về dict rỗng nếu không tồn tại.
    SỬA: JSON hợp lệ nhưng không phải object (vd literal "null"/mảng) từng
    khiến hàm trả về None/list thay vì dict — các nơi gọi .get() ở downstream
    sẽ crash AttributeError. Đồng bộ với guard đã có ở run_g8_auto.py.
    """
    if path.exists():
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            return {}
        return data if isinstance(data, dict) else {}
    return {}


def collect_all_checkpoints(out_dir: Path) -> dict:
    """Đọc tất cả checkpoints G0-G8 từ thư mục xuất."""
    gate_files = {
        "G0": "G0_checkpoint.json",
        "G1": "G1_checkpoint.json",
        "G2": "G2_checkpoint.json",
        "G3": "G3_checkpoint.json",
        "G4": "G4_checkpoint.json",
        "G5": "G5_checkpoint.json",
        "G6": "G6_checkpoint.json",
        "G7": "G7_checkpoint.json",
        "G8": "G8_checkpoint.json",
    }
    result = {}
    for gate, fname in gate_files.items():
        data = load_cp(out_dir / fname)
        if data:
            result[gate] = data
    return result


# ════════════════════════════════════════════════════════════════════════════
# 2. SINH PHẦN 1 — ICMJE TIÊU CHUẨN TÁC GIẢ
# ════════════════════════════════════════════════════════════════════════════

def build_part1_icmje(n_authors: int, study: str) -> str:
    """
    Sinh bảng ICMJE 4 tiêu chí tác giả cho từng tác giả.
    Cả 4 tiêu chí đều phải được đánh dấu ĐỦ mới đủ tư cách tác giả.
    """
    lines = [
        "## PHẦN 1 — TIÊU CHUẨN TÁC GIẢ ICMJE (CẢ 4 TIÊU CHÍ)",
        "",
        "> **Căn cứ:** ICMJE Recommendations for Conduct, Reporting, Editing, and Publication",
        "> of Scholarly Work in Medical Journals (updated January 2026).",
        "> Đứng tên tác giả khi đạt đủ cả 4 tiêu chí; người đạt đủ cả 4 thì phải được đứng tên (mục II.A.2).",
        "> CRediT mô tả vai trò đóng góp nhưng không thay thế 4 tiêu chí ICMJE.",
        "> Người đạt ít hơn cả 4 tiêu chí (kể cả đạt 3) không đứng tên tác giả mà được ghi ở Lời cảm ơn, nêu rõ việc",
        "> đã làm và có văn bản đồng ý của người đó (mục II.A.3).",
        "> Quyền xem dữ liệu (mục III.L.2): mọi tác giả nên rà được dữ liệu làm căn cứ cho kết quả; khi tác giả thuộc cơ",
        "> sở học thuật hợp tác với người ngoài học thuật, ít nhất một tác giả thuộc cơ sở học thuật nên đã truy cập dữ",
        "> liệu gốc và tham gia phân tích được. Hệ này đòi chặt hơn: bài nào cũng phải có ít nhất một tác giả như vậy.",
        "",
        "### Bảng Tiêu chuẩn Tác giả ICMJE",
        "",
        "| Tiêu chí | Mô tả | " + " | ".join(f"Tác giả {i}" for i in range(1, n_authors + 1)) + " |",
        "|----------|-------|" + "---------|" * n_authors,
    ]

    # 4 tiêu chí ICMJE chuẩn
    tieu_chi = [
        ("TC1",
         "Đóng góp đáng kể vào ÍT NHẤT MỘT trong: Xây dựng ý tưởng/thiết kế "
         "HOẶC Thu thập dữ liệu HOẶC Phân tích/giải thích dữ liệu"),
        ("TC2",
         "Viết bản thảo HOẶC rà soát, góp ý phê bình về nội dung khoa học quan trọng"),
        ("TC3",
         "Duyệt lần cuối bản sẽ được công bố"),
        ("TC4",
         "Đồng ý chịu trách nhiệm về mọi khía cạnh của công trình, bảo đảm mọi câu hỏi về tính "
         "chính xác hoặc tính toàn vẹn của bất kỳ phần nào đều được điều tra và giải quyết"),
    ]

    for code, mo_ta in tieu_chi:
        o = " | ".join("☐ Có  ☐ Không" for _ in range(n_authors))
        lines.append(f"| **{code}** | {mo_ta} | {o} |")

    lines += ["", "### Kết luận Tư cách và Chữ ký Từng Tác giả", ""]

    for i in range(1, n_authors + 1):
        lines += [
            # SỬA 05/10/2026 (soát từng cổng G9-09): mã tác giả KHÔNG định danh cho khớp Phần 2 và chính sách không
            # lưu PII — khuôn cũ dạy ghi «HỌ TÊN + ĐƠN VỊ + EMAIL» vào A10 (tệp được manifest băm, lưu trong exports/).
            f"**Tác giả {i} — AUTHOR-{i:02d}** (họ tên/đơn vị/email chỉ điền trong hệ thống nộp bài của tạp chí):",
            "- Đóng góp cụ thể (CRediT): [CẦN — ví dụ: Conceptualization, "
            "Methodology, Writing – original draft]",
            "- Tư cách tác giả: ☐ ĐỦ CẢ 4 tiêu chí -> LÀ TÁC GIẢ  "
            "☐ Không đủ -> ghi Acknowledgment",
            "- Có khả năng rà dữ liệu hỗ trợ kết quả: ☐ Có  ☐ Không",
            f"- Chữ ký xác nhận: _______________  Ngày: ___/___/{_YEAR}",
            "",
        ]

    # Bảng CRediT taxonomy (14 vai trò)
    lines += [
        "### Bảng Đóng góp CRediT (Contributor Roles Taxonomy — 14 vai trò)",
        "",
        "| Vai trò CRediT | " + " | ".join(f"Tác giả {i}" for i in range(1, n_authors + 1)) + " |",
        "|----------------|" + "---------|" * n_authors,
    ]

    credit_roles = [
        "Conceptualization", "Data curation", "Formal analysis",
        "Funding acquisition", "Investigation", "Methodology",
        "Project administration", "Resources", "Software",
        "Supervision", "Validation", "Visualization",
        "Writing – original draft", "Writing – review & editing",
    ]
    for role in credit_roles:
        row = " | ".join("☐" for _ in range(n_authors))
        lines.append(f"| {role} | {row} |")

    lines += [
        "",
        "### Xác nhận quyền truy cập dữ liệu và độc lập công bố",
        "",
        "- Author ref đã truy cập dữ liệu gốc và tham gia phân tích: [CẦN — AUTHOR-__]",
        "- Nếu hợp tác học thuật/ngoài học thuật: tác giả trên thuộc đơn vị học thuật: ☐ Có ☐ Không áp dụng",
        "- Nghiên cứu có nhà tài trợ: ☐ Có ☐ Không",
        "- Nếu có: hợp đồng bảo toàn quyền truy cập dữ liệu và độc lập công bố: ☐ Có ☐ Không",
        "- Mã tham chiếu hợp đồng/xác nhận (không PII): [CẦN — EVIDENCE-REF]",
        "",
        f"*[DRAFT — Cần tất cả {n_authors} tác giả ký xác nhận trước khi nộp bài.]*",
        "",
        "---",
        "",
    ]
    return "\n".join(lines)


# ════════════════════════════════════════════════════════════════════════════
# 3. SINH PHẦN 2 — KHAI BÁO XUNG ĐỘT LỢI ÍCH CUỐI (FINAL COI)
# ════════════════════════════════════════════════════════════════════════════

def build_part2_coi(n_authors: int, study: str) -> str:
    """
    Sinh checklist chuẩn bị khai báo cho từng tác giả + tuyên bố tập thể.
    Tác giả vẫn phải dùng form ICMJE hiện hành của tạp chí tại ngày nộp.
    """
    lines = [
        "## PHẦN 2 — KHAI BÁO XUNG ĐỘT LỢI ÍCH CUỐI (FINAL COI DECLARATION)",
        "",
        "> **Căn cứ:** ICMJE Disclosure Form hiện hành (kiểm lại tại ngày nộp).",
        "> Hỗ trợ cho chính bản thảo phải khai không giới hạn thời gian; các quan hệ/hoạt động",
        "> khác thường được khai trong 36 tháng trước khi nộp. Mỗi tác giả điền riêng.",
        "> Đây chỉ là checklist chuẩn bị, không thay thế form chính thức của tạp chí.",
        "",
        "### A. MẪU KHAI BÁO TỪNG TÁC GIẢ (điền riêng cho mỗi người)",
        "",
    ]

    for i in range(1, n_authors + 1):
        lines += [
            "```",
            "═══════════════════════════════════════════════════════════════",
            f"ICMJE COI DECLARATION — Tác giả {i}",
            f"Đề tài: {study} | Ngày khai báo: {_TODAY}",
            "═══════════════════════════════════════════════════════════════",
            "",
            # SỬA 16/11/2026 (giả lập trọn vòng): mã tác giả đã cấp ở Phần 1 (AUTHOR-NN) — không hỏi lại; họ tên/đơn vị
            # chỉ ghi trên form ICMJE chính thức (chính sách không lưu PII trong A10 — dòng ngay dưới).
            "Họ tên tác giả / Đơn vị: (chỉ ghi trên form ICMJE chính thức của tạp chí — không lưu tại đây)",
            f"Mã tác giả nội bộ (không PII): AUTHOR-{i:02d}",
            "ORCID/tên/email chỉ điền trong hệ thống nộp bài được kiểm soát, không lưu tại đây.",
            "",
            "I. HỖ TRỢ CHO CHÍNH BẢN THẢO (không giới hạn thời gian)",
            "",
            "1. Tài trợ, vật tư, hỗ trợ viết/phân tích, phí xử lý bài hoặc hỗ trợ khác:",
            "   ☐ Không có",
            "   ☐ Có -> Tổ chức/loại hỗ trợ/đơn vị nhận: ___",
            "",
            "II. QUAN HỆ/HOẠT ĐỘNG TRONG 36 THÁNG QUA",
            "",
            "2. Grants/contracts; 3. Royalties/licenses; 4. Consulting fees;",
            "5. Honoraria; 6. Expert testimony; 7. Travel/meeting support;",
            "8. Patents planned/pending/issued; 9. Data Safety Monitoring Board/advisory board;",
            "10. Leadership/fiduciary role; 11. Stock/stock options;",
            "12. Equipment/materials/drugs/writing/gifts/services; 13. Other interests.",
            "",
            "Khai từng mục trên trong form chính thức:",
            "   ☐ Không có",
            "   ☐ Có -> Mục số: ___ | Tổ chức | Bản chất quan hệ | Đơn vị nhận: ___",
            "   Lưu ý: royalties/licenses có thể gồm bản quyền (copyright) hoặc nội dung",
            "   đã cấp phép (licensed); khai theo câu hỏi thực tế của form hiện hành.",
            "",
            "Tôi tuyên bố các thông tin trên là đầy đủ và chính xác.",
            "",
            "Chữ ký: _______________",
            f"Ngày: ___/___/{_YEAR}",
            "═══════════════════════════════════════════════════════════════",
            "```",
            "",
        ]

    lines += [
        "### B. TUYÊN BỐ TẬP THỂ (COLLECTIVE COI STATEMENT)",
        "",
        "*(Điền vào bản thảo, mục Declarations/Conflicts of Interest)*",
        "",
        "```",
        "CONFLICTS OF INTEREST",
        "─────────────────────────────────────────────────────",
        "[CẦN CHỌN MỘT TRONG HAI]",
        "",
        "Option A (Không có COI):",
        "  'The authors declare that they have no known competing financial",
        "   interests or personal relationships that could have appeared to",
        "   influence the work reported in this paper.'",
        "",
        "Option B (Có COI phải khai báo):",
        "  '[CẦN — tên tác giả] reports [CẦN — loại COI] from [CẦN — tổ chức], outside the",
        "   submitted work. All other authors declare no conflicts of interest.'",
        "─────────────────────────────────────────────────────",
        "```",
        "",
        f"*[DRAFT — Cần tất cả {n_authors} tác giả ký form ICMJE gốc riêng.]*",
        "",
        "---",
        "",
    ]
    return "\n".join(lines)


# ════════════════════════════════════════════════════════════════════════════
# 4. SINH PHẦN 3 — DATA AVAILABILITY STATEMENT
# ════════════════════════════════════════════════════════════════════════════

def build_part3_data_availability(cps: dict, study: str) -> str:
    """
    Sinh 3 lựa chọn Data Availability theo FAIR, ICMJE và yêu cầu bảo mật áp dụng.
    Bác sĩ chọn một trong ba và điền thông tin còn thiếu.
    """
    # Lấy số IRB từ G2 để điền vào template
    g2 = cps.get("G2", {})
    irb_number = g2.get("g2_irb_number") or "[CẦN SỐ IRB]"

    lines = [
        "## PHẦN 3 — DATA AVAILABILITY STATEMENT",
        "",
        "> **Căn cứ:** FAIR Data Principles; ICMJE Clinical Trials and Data Sharing;",
        "> điều kiện IRB/IEC và pháp luật bảo vệ dữ liệu áp dụng tại thời điểm nộp.",
        "",
        "> **[CẦN BÁC SĨ CHỌN MỘT TRONG BA LỰA CHỌN VÀ XÓA HAI LỰA CHỌN CÒN LẠI]**",
        "",
        "### ☐ Lựa chọn A — Chia sẻ theo yêu cầu (RECOMMENDED khi có dữ liệu cá nhân)",
        "",
        "```",
        "DATA AVAILABILITY STATEMENT — Option A",
        "─────────────────────────────────────────",
        "The data that support the findings of this study are available from",
        "the corresponding author upon reasonable request. Data are not publicly",
        "available due to privacy/ethical restrictions as specified in the ethics",
        f"approval (Approval No. {irb_number}).",
        "Requests for data access: [CẦN — Tên tác giả liên lạc | Email]",
        "─────────────────────────────────────────",
        "```",
        "",
        "### ☐ Lựa chọn B — Dữ liệu đã lưu kho mở (khi dữ liệu ẩn danh hóa được)",
        "",
        "```",
        "DATA AVAILABILITY STATEMENT — Option B",
        "─────────────────────────────────────────",
        "The data that support the findings of this study are openly available in",
        "[CẦN — OSF / Zenodo / Dryad / Figshare] at [CẦN URL]",
        "under DOI [CẦN DOI]. Dataset deposited: [CẦN NGÀY]",
        "─────────────────────────────────────────",
        "```",
        "",
        "### ☐ Lựa chọn C — Không thể chia sẻ (khi pháp luật không cho phép)",
        "",
        "```",
        "DATA AVAILABILITY STATEMENT — Option C",
        "─────────────────────────────────────────",
        "The data that support the findings of this study are not publicly available",
        "due to applicable legal, consent, privacy, and ethics approval restrictions.",
        "Further inquiries can be directed to the corresponding author.",
        "─────────────────────────────────────────",
        "```",
        "",
        "**[CẦN BÁC SĨ XÁC NHẬN lựa chọn trước khi nộp bài]**",
        "",
        "### Phụ lục bắt buộc nếu là thử nghiệm lâm sàng",
        "",
        "Theo ICMJE mục III.L.3, tuyên bố phải nêu: có chia sẻ dữ liệu cá thể đã khử định danh (kèm từ điển",
        "dữ liệu) hay không, «chưa quyết định» không được chấp nhận; chia sẻ dữ liệu nào; tài liệu liên quan",
        "(đề cương, SAP…); từ khi nào, trong bao lâu; tiêu chí truy cập: cho ai, để phân tích gì, qua cơ chế nào.",
        "Kế hoạch đổi sau khi đăng ký thì ghi vào tuyên bố này và cập nhật ở nơi đăng ký.",
        "",
        "- Dữ liệu sẽ chia sẻ: [CẦN]",
        "- Tài liệu liên quan: [CẦN]",
        "- Bắt đầu/thời hạn: [CẦN]",
        "- Tiêu chí truy cập/cơ chế xét duyệt/repository: [CẦN]",
        "- Đã đối chiếu registry: ☐ Chưa  ☐ Đã đối chiếu",
        "",
        "---",
        "",
    ]
    return "\n".join(lines)


# ════════════════════════════════════════════════════════════════════════════
# 5. SINH PHẦN 4 — AI USE DISCLOSURE
# ════════════════════════════════════════════════════════════════════════════

def build_part4_ai_disclosure(cps: dict, study: str) -> str:
    """Sinh form khai báo AI fail-closed; không tự suy công cụ hay mục đích."""
    gate_descriptions = {
        "G0": "G0 literature/research-question assistance",
        "G1": "G1 protocol/design assistance",
        "G2": "G2 ethics-document drafting assistance",
        "G3": "G3 sample-size scripting assistance",
        "G4": "G4 SAP drafting assistance",
        "G5": "G5 data-management tooling assistance",
        "G6": "G6 analysis-code assistance",
        "G7": "G7 manuscript-drafting assistance",
        "G8": "G8 presubmission-review assistance",
    }
    possible_uses = [f"  ☐ {desc}" for gate, desc in gate_descriptions.items() if gate in cps]
    if not possible_uses:
        possible_uses = ["  ☐ [CẦN XÁC NHẬN các công việc có AI hỗ trợ]"]

    lines = [
        "## PHẦN 4 — KHAI BÁO SỬ DỤNG AI (ICMJE Mục V, cập nhật 01/2026)",
        "",
        "> ICMJE yêu cầu công khai AI trong cover letter và đúng mục của bản thảo;",
        "> tác giả con người phải kiểm nội dung, chịu trách nhiệm và bảo vệ dữ liệu bí mật.",
        "> Việc có checkpoint chỉ cho biết công cụ đã chạy, không chứng minh AI thực sự",
        "> được dùng cho mục đích nào. Tác giả phải xác nhận từng dòng bên dưới.",
        "",
        "### Hồ sơ xác nhận",
        "",
        "```",
        f"AI USE DISCLOSURE — {study}",
        f"Date: {_TODAY}",
        "─────────────────────────────────────────────────────────────",
        "AI used: ☐ No  ☐ Yes",
        "Tool/provider/model/version/date accessed: [CẦN XÁC NHẬN]",
        "Possible EBM Copilot-assisted stages (tick only after human verification):",
        *possible_uses,
        "Other tools/purposes: [CẦN XÁC NHẬN]",
        "Human reviewer reference (no PII): [CẦN XÁC NHẬN]",
        "☐ Every AI-assisted statement/citation/calculation was independently checked.",
        "☐ No confidential, identifiable participant or unpublished restricted data was uploaded.",
        "☐ AI is not listed as an author; human authors accept full responsibility.",
        "☐ The manuscript statement and cover-letter statement match actual use.",
        "─────────────────────────────────────────────────────────────",
        "```",
        "",
        "### Mẫu soạn sau khi xác nhận thực tế",
        "",
        "```",
        "During preparation of this work, the authors used [CẦN — TOOL, PROVIDER, VERSION]",
        "for [CẦN — PURPOSE AND SECTION]. The authors independently reviewed and verified",
        "the output, made all scientific decisions, and accept full responsibility.",
        "```",
        "",
        "---",
        "",
    ]
    return "\n".join(lines)


# ════════════════════════════════════════════════════════════════════════════
# 6. SINH PHẦN 5 — TUYÊN BỐ LIÊM CHÍNH NGHIÊN CỨU
# ════════════════════════════════════════════════════════════════════════════

#: ô in ra khi G5 chưa khoá dữ liệu
O_CHUA_KHOA = "[CẦN — khoá dữ liệu ở G5]"


def khoa_du_lieu(g5: dict) -> Dict[str, str]:
    """{ngay, ma, ma_goc} của bộ dữ liệu đã khoá, đúng trường mà `lock_analysis_dataset` ghi vào G5_checkpoint; thiếu ⇒
    chuỗi rỗng. 29/12/2026: dòng «Dữ liệu gốc: Khóa tại …» của tuyên bố liêm chính từng in SỐ PHÊ DUYỆT ĐẠO ĐỨC vào chỗ
    mã khoá, còn ngày khoá đọc `db_lock_date`, tên không công cụ nào ghi, nên đã khoá mà tờ vẫn để ô trống."""
    def lay(*ten: str) -> str:
        gt = (str(g5.get(t) or "").strip() for t in ten)
        return next((v for v in gt if v and not re.search(r"\[C[ẦA]N", v)), "")

    return {"ngay": lay("data_lock_date", "db_lock_date"), "ma": lay("locked_dataset_sha256"),
            "ma_goc": lay("raw_dataset_sha256")}


def build_part5_integrity(cps: dict, study: str) -> str:
    """
    Sinh tuyên bố liêm chính: không đạo văn, không chia nhỏ bài,
    không nộp song song, không fabrication/falsification, không HARKing.
    Tự điền ngày SAP lock từ G4, số IRB từ G2.
    """
    g4 = cps.get("G4", {})
    g2 = cps.get("G2", {})

    sap_lock_date = g4.get("g4_lock_date") or "[CẦN — ngày ký SAP Lock Certificate tại G4]"
    irb_number    = g2.get("g2_irb_number") or "[CẦN SỐ IRB]"
    irb_date      = g2.get("g2_approval_date") or "[CẦN NGÀY PHÊ DUYỆT]"
    registration  = g2.get("g2_registration") or "[CẦN SỐ ĐĂNG KÝ ClinicalTrials.gov/PROSPERO]"
    khoa          = khoa_du_lieu(cps.get("G5", {}))

    lines = [
        "## PHẦN 5 — TUYÊN BỐ LIÊM CHÍNH NGHIÊN CỨU",
        "",
        "> **Căn cứ:** Committee on Publication Ethics (COPE); Singapore Statement on",
        "> Research Integrity (2010); ICMJE mục III.D về nộp trùng, công bố trùng và nhiều bài từ một bộ dữ liệu.",
        "",
        "```",
        "TUYÊN BỐ LIÊM CHÍNH NGHIÊN CỨU",
        f"Đề tài: {study} | Ngày: {_TODAY}",
        "═══════════════════════════════════════════════════════════════",
        "",
        "1. KIỂM TRA ĐẠO VĂN (PLAGIARISM CHECK)",
        "   Tuyên bố: Bài báo này là sáng tạo gốc của nhóm tác giả.",
        "   Không sao chép không trích dẫn từ bất kỳ nguồn nào.",
        "   Công cụ kiểm tra: [CẦN — iThenticate / Turnitin / CrossCheck]",
        "   Tỷ lệ similarity: [CẦN — ghi kết quả, không tự đồng nhất với đạo văn]",
        "   Tiêu chí của tạp chí/cơ sở và kết luận rà soát con người: [CẦN]",
        "   Ngày kiểm tra: [CẦN]",
        "   ☐ Đã kiểm từng đoạn/nguồn và xử lý trùng lặp không phù hợp",
        "",
        "2. KHÔNG CHIA NHỎ BÀI (NO SALAMI SLICING)",
        f"   Tuyên bố: Đây là báo cáo ĐẦY ĐỦ và DUY NHẤT của tập dữ liệu {study}.",
        "   ☐ Không chia tách một nghiên cứu thành nhiều bài báo nhỏ",
        "   [CẦN BÁC SĨ XÁC NHẬN: ☐ Đây là báo cáo duy nhất từ tập dữ liệu này]",
        "   Nếu có ấn phẩm liên quan: [CẦN — Tên | DOI | Mối liên hệ]",
        "",
        "3. KHÔNG NỘP SONG SONG (NO DUPLICATE SUBMISSION)",
        "   Tuyên bố: Bài báo này CHƯA được nộp đồng thời cho tạp chí nào khác.",
        "   ☐ Xác nhận không nộp song song",
        "   Preprint (nếu đã đăng): [CẦN — server/DOI] hoặc ☐ Không có preprint",
        "",
        "4. KHÔNG GIẢ MẠO/BỊA ĐẶT (NO FABRICATION/FALSIFICATION)",
        "   Tuyên bố: Mọi dữ liệu và kết quả từ dữ liệu THẬT đã thu thập.",
        "   ☐ Mọi số liệu từ dữ liệu thật đã khóa DB",
        f"   Bộ dữ liệu phân tích: khoá ngày {khoa['ngay'] or O_CHUA_KHOA}, mã SHA-256 {khoa['ma'] or O_CHUA_KHOA}",
        *([f"   Dữ liệu gốc trước làm sạch: mã SHA-256 {khoa['ma_goc']}"] if khoa["ma_goc"] else []),
        f"   Phê duyệt đạo đức: {irb_number} (ngày {irb_date})",
        "   Lưu trữ: [CẦN — nơi lưu dataset gốc]",
        "",
        "5. KHÔNG HARKING (NO HYPOTHESIZING AFTER RESULTS KNOWN)",
        "   Tuyên bố: Câu hỏi nghiên cứu và giả thuyết đặt ra TRƯỚC khi phân tích dữ liệu.",
        f"   SAP Lock Date: {sap_lock_date}",
        f"   Số đăng ký nghiên cứu: {registration}",
        "   ☐ Giả thuyết tiền nghiệm — SAP khóa trước khi xem dữ liệu",
        "",
        "6. PHÂN TÍCH HẬU KỲ (nếu có)",
        "   ☐ Không có phân tích hậu kỳ (post-hoc) ngoài SAP",
        "   ☐ Có -> [CẦN — tên phân tích | lý do | ghi nhãn post-hoc rõ trong bản thảo]",
        "",
        "CHỮ KÝ XÁC NHẬN LIÊM CHÍNH:",
        f"PI / Chủ nhiệm đề tài: _______________  Ngày: ___/___/{_YEAR}",
        f"Tác giả liên lạc: _______________  Ngày: ___/___/{_YEAR}",
        "",
        "[DRAFT — Tất cả tác giả phải ký xác nhận liêm chính trước khi nộp.]",
        "═══════════════════════════════════════════════════════════════",
        "```",
        "",
        "---",
        "",
    ]
    return "\n".join(lines)


# ════════════════════════════════════════════════════════════════════════════
# 7. SINH PHẦN 6 — THƯ GỬI TẠP CHÍ (COVER LETTER SHELL)
# ════════════════════════════════════════════════════════════════════════════

# 25/12/2026: thư dựng ở `thu_gui_tap_chi.dung_thu` từ bản gửi đi — bản cũ ghép câu tiếng Anh với chữ tiếng Việt, lấy
# chuẩn báo cáo của mã thiết kế thay vì của bài, và lộ tên cổng, câu truy vấn.


# ════════════════════════════════════════════════════════════════════════════
# 8. SINH PHẦN 7 — BẢN MẪU PHẢN HỒI PHẢN BIỆN
# ════════════════════════════════════════════════════════════════════════════

def build_part6_pointer(study: str) -> str:
    """Phần 6 trong A10 — TRỎ tới tệp cover letter riêng (16/11/2026, giả lập trọn vòng).

    Bản cũ chép NGUYÊN thư gửi tạp chí vào A10 VÀ ghi thêm `G9_COVER_LETTER_<mã>.md` ⇒ ~25 ô hỏi lặp cùng một nội dung ở
    hai tệp (đo trên đề tài thuần tập), sửa một nơi thì nơi kia lệch. Nay một nguồn duy nhất là tệp cover letter (đã
    nằm trong manifest G9 — `final_package.cover_letter_path`)."""
    return "\n".join([
        "## PHẦN 6 — THƯ GỬI TẠP CHÍ (tệp riêng)",
        "",
        f"> Thư gửi tạp chí nằm ở `G9_COVER_LETTER_{study}.md` (một nguồn duy nhất, có trong manifest G9). Khai báo xung",
        "> đột lợi ích, tài trợ, chia sẻ dữ liệu và AI trong thư phải khớp Phần 2–4.",
        "",
        "---",
        "",
    ])


def lap_o_da_chot_g9(a10: str, out_dir: Path, study: str) -> tuple[str, list[str]]:
    """Thay ô hỏi lại điều ĐÃ CHỐT trong gói A10 bằng chính quyết định đó (16/11/2026).

    Nguồn: `G9_PUBLICATION_READINESS.json` (tác giả tự khai — CRediT, người truy cập dữ liệu, tài trợ, AI, chia sẻ dữ
    liệu), gate_params.G7 (COI), gate_params.G8 (AI, chia sẻ dữ liệu). Ô chưa có quyết định giữ nguyên. Trả (A10 mới,
    danh sách ô đã lấp)."""
    import quyet_dinh_da_chot as QD  # noqa: PLC0415

    od = Path(out_dir)
    meta = QD._json(od / "study_meta.json")
    g7, g8 = QD._gp(meta, "G7"), QD._gp(meta, "G8")
    rs = QD._json(od / "G9_PUBLICATION_READINESS.json")
    da: list[str] = []

    def thay(van: str, o: str, gia_tri: Any, ten: str) -> str:
        if QD.co_noi_dung(gia_tri) and o in van:
            da.append(ten)
            return van.replace(o, str(gia_tri))
        return van

    # ── A10 · Phần 1: CRediT từng tác giả, người truy cập dữ liệu, mã hợp đồng tài trợ
    tac_gia = [a for a in (rs.get("authors") or []) if isinstance(a, dict)]
    vai = iter(", ".join(a.get("credit_roles") or []) for a in tac_gia)
    o_credit = "- Đóng góp cụ thể (CRediT): [CẦN — ví dụ: Conceptualization, Methodology, Writing – original draft]"

    def _credit(_m: "re.Match[str]") -> str:
        v = next(vai, "")
        if v:
            da.append("credit")
            return f"- Đóng góp cụ thể (CRediT): {v}"
        return o_credit

    a10 = re.sub(re.escape(o_credit), _credit, a10)
    gov = rs.get("data_access_governance") if isinstance(rs.get("data_access_governance"), dict) else {}
    a10 = thay(a10, "[CẦN — AUTHOR-__]", gov.get("primary_data_access_author_ref"), "nguoi_truy_cap_du_lieu")
    if gov.get("sponsored_research") is False:
        a10 = thay(a10, "[CẦN — EVIDENCE-REF]", "Không áp dụng — không có nhà tài trợ", "hop_dong_tai_tro")
    else:
        a10 = thay(a10, "[CẦN — EVIDENCE-REF]", gov.get("sponsor_agreement_evidence_ref"), "hop_dong_tai_tro")

    # ── A10 · Phần 2: tuyên bố COI tập thể đã khai ở G7
    coi = str(g7.get("coi_declared") or (rs.get("coi_funding") or {}).get("collective_coi_statement") or "")
    if QD.co_noi_dung(coi) and re.search(r"\bkhông\b|\bno\b|none", coi, re.I) and "[CẦN CHỌN MỘT TRONG HAI]" in a10:
        a10 = re.sub(r"\[CẦN CHỌN MỘT TRONG HAI\]\n", f"Đã chọn Option A — khai ở G7: «{coi}»\n", a10)
        a10 = re.sub(r"\nOption B \(Có COI phải khai báo\):\n[^\n]*\n[^\n]*\n", "\n", a10)
        da.append("coi_tap_the")

    # ── A10 · Phần 3: lựa chọn chia sẻ dữ liệu đã khai (G8 ipd_sharing + phiếu sẵn sàng)
    dav = rs.get("data_availability") if isinstance(rs.get("data_availability"), dict) else {}
    quyet = str(dav.get("decision") or "").upper() or ("NOT_SHARED_WITH_JUSTIFICATION"
                                                        if g8.get("ipd_sharing") is False else "")
    chon = {"NOT_SHARED_WITH_JUSTIFICATION": "C", "CONTROLLED_ACCESS": "A", "OPEN": "B"}.get(quyet)
    if chon and "### ☐ Lựa chọn A" in a10:
        khoi = re.split(r"(?=^### ☐ Lựa chọn [ABC])", a10, flags=re.M)
        giu = []
        for k in khoi:
            m = re.match(r"### ☐ Lựa chọn ([ABC])", k)
            if m and m.group(1) != chon:
                tail = re.search(r"\n\*\*\[CẦN BÁC SĨ XÁC NHẬN[^\n]*\n", k)
                if tail:  # khối cuối mang luôn phần sau (phụ lục thử nghiệm…) ⇒ giữ phần sau
                    giu.append(k[tail.start():])
                continue
            giu.append(k.replace(f"### ☐ Lựa chọn {chon}", f"### ☑ Lựa chọn {chon}") if m else k)
        a10 = "".join(giu)
        a10 = a10.replace("> **[CẦN BÁC SĨ CHỌN MỘT TRONG BA LỰA CHỌN VÀ XÓA HAI LỰA CHỌN CÒN LẠI]**\n\n", "")
        a10 = a10.replace("**[CẦN BÁC SĨ XÁC NHẬN lựa chọn trước khi nộp bài]**",
                          f"**Đã chọn Lựa chọn {chon} (G8 `ipd_sharing` + phiếu sẵn sàng công bố)**")
        da.append("chia_se_du_lieu")
    if dav.get("clinical_trial") is False:
        a10 = re.sub(r"(### Phụ lục bắt buộc nếu là thử nghiệm lâm sàng\n)(.*?)(?=\n---)",
                     r"\1\nKhông áp dụng — nghiên cứu không phải thử nghiệm lâm sàng (phiếu sẵn sàng công bố).\n",
                     a10, flags=re.S)
        da.append("phu_luc_thu_nghiem")
    elif chon == "C":  # đã chọn không chia sẻ thì phụ lục không được để ngỏ hay hứa chia sẻ
        for nhan, chu in (("Dữ liệu sẽ chia sẻ", "Không chia sẻ dữ liệu cá thể (lý do ở Lựa chọn C)"),
                          ("Bắt đầu/thời hạn", "Không áp dụng")):
            a10 = thay(a10, f"- {nhan}: [CẦN]", f"- {nhan}: {chu}", "phu_luc_thu_nghiem")
        a10 = re.sub(r"^(- Tiêu chí truy cập[^\n:]*): \[CẦN\]$", r"\1: Không áp dụng", a10, flags=re.M)

    # ── A10 · Phần 4: AI đã khai (phiếu sẵn sàng / G8)
    ai = rs.get("ai_disclosure") if isinstance(rs.get("ai_disclosure"), dict) else {}
    cong_cu = "; ".join(ai.get("tools") or []) or str(g8.get("ai_tools") or "")
    muc_dich = "; ".join(ai.get("purposes") or []) or str(g8.get("ai_purpose") or "")
    if ai.get("ai_used") is True or g8.get("ai_use_declared") is True:
        a10 = thay(a10, "AI used: ☐ No  ☐ Yes", "AI used: ☐ No  ☑ Yes", "ai_dung")
        a10 = thay(a10, "Tool/provider/model/version/date accessed: [CẦN XÁC NHẬN]",
                   f"Tool/provider/model/version/date accessed: {cong_cu}" if cong_cu else None, "ai_cong_cu")
        a10 = thay(a10, "Other tools/purposes: [CẦN XÁC NHẬN]",
                   f"Other tools/purposes: {muc_dich}" if muc_dich else None, "ai_muc_dich")
        a10 = thay(a10, "[CẦN — TOOL, PROVIDER, VERSION]", cong_cu, "ai_mau_cong_cu")
        a10 = thay(a10, "[CẦN — PURPOSE AND SECTION]", muc_dich, "ai_mau_muc_dich")
    nguoi_kiem = (rs.get("authorship") or {}).get("guarantor_author_ref") if isinstance(rs.get("authorship"), dict) \
        else None
    a10 = thay(a10, "Human reviewer reference (no PII): [CẦN XÁC NHẬN]",
               f"Human reviewer reference (no PII): {nguoi_kiem}" if QD.co_noi_dung(nguoi_kiem) else None,
               "ai_nguoi_kiem")
    return a10, da


def build_part7_pointer(study: str) -> str:
    """Phần 7 trong A10 — chỉ TRỎ tới tệp mẫu phản hồi phản biện riêng (05/10/2026, soát từng cổng G9-03).

    Mẫu phản hồi phản biện là việc SAU khi nộp (mã bản thảo, nhận xét của reviewer chỉ có khi tạp chí gửi) — để trong
    A10 thì ~20 ô [CẦN] của nó khiến G9-AUTO-05 («gói cuối không placeholder») không bao giờ đạt, xoá đi thì R6 chặn."""
    return "\n".join([
        "## PHẦN 7 — BẢN MẪU PHẢN HỒI PHẢN BIỆN (tệp riêng)",
        "",
        f"> Mẫu nằm ở `G9_RESPONSE_TEMPLATE_{study}.md` — chỉ dùng SAU khi tạp chí gửi nhận xét phản biện; KHÔNG thuộc",
        "> gói liêm chính trước nộp và không nằm trong manifest G9.",
        "",
        "---",
        "",
    ])


def build_part7_reviewer_response(study: str, target_journal: str) -> str:
    """
    Sinh bản mẫu phản hồi phản biện (Response-to-Reviewers Template).
    Cấu trúc: từng điểm reviewer -> phản hồi -> thay đổi trong bản thảo.
    """
    journal_display = target_journal or "[TÊN TẠP CHÍ]"

    lines = [
        "## PHẦN 7 — BẢN MẪU PHẢN HỒI PHẢN BIỆN (Response-to-Reviewers Template)",
        "",
        "> **Hướng dẫn sử dụng:**",
        "> 1. Điền từng bình luận phản biện vào ô [Bình luận].",
        "> 2. Viết phản hồi học thuật vào [Phản hồi tác giả] — súc tích, tôn trọng.",
        "> 3. Ghi rõ thay đổi cụ thể trong bản thảo: dòng X, trang Y.",
        "> 4. Nếu không đồng ý: lập luận học thuật có căn cứ, không phòng thủ.",
        "",
        "```",
        "RESPONSE TO REVIEWERS",
        "Manuscript: [CẦN — mã bản thảo khi tạp chí cấp]",
        f"Journal: {journal_display}",
        f"Date: {_TODAY}",
        "═══════════════════════════════════════════════════════════════",
        "",
        "Dear Editor and Reviewers,",
        "",
        "We sincerely thank the Editor and Reviewers for their thorough evaluation.",
        "We have carefully addressed all comments. Point-by-point responses below.",
        "Reviewer comments in regular text; responses in [RESPONSE:...];",
        "manuscript changes in [CHANGE:...].",
        "",
        "═══════════════════════════════════════════════════════════════",
        "ASSOCIATE EDITOR'S COMMENTS",
        "═══════════════════════════════════════════════════════════════",
        "",
        "Comment AE-1: [CẦN — bình luận của Associate Editor nếu có]",
        "[RESPONSE: CẦN — phản hồi tác giả]",
        "[CHANGE: CẦN — 'No change required' hoặc 'Line X, page Y: ...']",
        "",
        "───────────────────────────────────────────────────────────────",
        "REVIEWER 1 COMMENTS",
        "───────────────────────────────────────────────────────────────",
        "",
        "Comment R1-1 (Major): [CẦN — bình luận chính 1 của Reviewer 1]",
        "[RESPONSE: CẦN — phản hồi, có tài liệu tham khảo nếu cần]",
        "[CHANGE: CẦN — 'Methods, para 3, page X, line Y: [trích đoạn sửa]']",
        "",
        "Comment R1-2 (Major): [CẦN]",
        "[RESPONSE: CẦN]",
        "[CHANGE: CẦN]",
        "",
        "Comment R1-3 (Minor): [CẦN — typo, phong cách...]",
        "[RESPONSE: Thank you. We have corrected accordingly.]",
        "[CHANGE: CẦN — 'Line X, page Y: corrected from ... to ...']",
        "",
        "───────────────────────────────────────────────────────────────",
        "REVIEWER 2 COMMENTS",
        "───────────────────────────────────────────────────────────────",
        "",
        "Comment R2-1 (Major): [CẦN]",
        "[RESPONSE: CẦN]",
        "[CHANGE: CẦN]",
        "",
        "Comment R2-2 (Minor): [CẦN]",
        "[RESPONSE: CẦN]",
        "[CHANGE: CẦN]",
        "",
        "[THÊM REVIEWER NẾU CÓ — copy block trên]",
        "",
        "═══════════════════════════════════════════════════════════════",
        "SUMMARY OF CHANGES",
        "═══════════════════════════════════════════════════════════════",
        "1. [CẦN — Tóm tắt thay đổi lớn 1]",
        "2. [CẦN — Tóm tắt thay đổi lớn 2]",
        "3. [CẦN — Thay đổi nhỏ về ngôn ngữ/định dạng]",
        "",
        "We remain available to address any further concerns.",
        "Sincerely, [CẦN — Tên Tác giả Liên lạc] | On behalf of all authors",
        "═══════════════════════════════════════════════════════════════",
        "```",
        "",
        "---",
        "",
    ]
    return "\n".join(lines)


# ════════════════════════════════════════════════════════════════════════════
# 9. SINH PHẦN 8 — TIÊU CHÍ QUA CỔNG G9 (HARD GATE)
# ════════════════════════════════════════════════════════════════════════════

#: Mục của tờ «Phần 8» ↔ phép kiểm điện tử của g9_quality_gate (19/11/2026, kiểm toàn diện — VĐ10): mục được tích ☑ khi
#: MỌI phép kiểm ánh xạ của nó PASS lúc dựng gói (TRƯỚC chữ ký — A10 nằm trong manifest băm, tích sau khi ký là phá chữ
#: ký). Tờ giấy chỉ PHẢN ÁNH hồ sơ điện tử, không thay nó.
PHAN8_ANH_XA = {
    "A1": ("G9-HUMAN-01",), "A2": ("G9-HUMAN-03",), "A3": ("G9-HUMAN-06",), "A4": ("G9-HUMAN-04",),
    "A5": ("G9-HUMAN-05",), "A7": ("G9-HUMAN-05A",), "C1": ("G9-AUTO-05",), "C2": ("G9-AUTO-04",),
    "C3": ("G9-HUMAN-06",), "C4": ("G9-AUTO-05",), "C5": ("G9-AUTO-05",),
}


def _trang_thai_kiem_g9(study: str) -> Dict[str, str]:
    """id phép kiểm → trạng thái, chấm SỐNG không ghi (lỗi/thiếu ⇒ rỗng: không tích gì — không bao giờ tích bừa)."""
    try:
        import g9_quality_gate as G9Q  # noqa: PLC0415

        bc = G9Q.evaluate_study(study, _REPO_ROOT / "exports" / study, repo_root=_REPO_ROOT, write=False)
    except Exception:  # noqa: BLE001
        return {}
    ra: Dict[str, str] = {}

    def _di(o: Any) -> None:
        if isinstance(o, dict):
            if str(o.get("id", "")).startswith("G9-") and "status" in o:
                ra[str(o["id"])] = str(o["status"])
            for v in o.values():
                _di(v)
        elif isinstance(o, list):
            for v in o:
                _di(v)

    _di(bc)
    return ra


def dien_ngay_ho_so(van_ban: str, readiness: Optional[dict]) -> str:
    """Điền vào tờ của G9 điều hồ sơ công bố đã khai: ngày xác nhận tác giả muộn nhất, mã phiếu rà trùng lặp, tiêu chí và
    tỷ lệ trùng lặp (`publication_integrity.similarity_percent`, khi có). Không khai thì giữ nguyên ô [CẦN …].
    30/12/2026 (người chấm độc lập): tờ từng tích «Đã ký đầy đủ», «Đã rà từng nguồn» cạnh ô ngày và ô tỷ lệ còn trống."""
    rd = readiness if isinstance(readiness, dict) else {}
    tac_gia = [a for a in rd.get("authors") or [] if isinstance(a, dict)]
    ngay = [str(a.get("attested_at") or "")[:10] for a in tac_gia]
    if ngay and all(re.fullmatch(r"\d{4}-\d{2}-\d{2}", x) for x in ngay):
        n = max(ngay).split("-")
        van_ban = re.sub(r"\[CẦN ngày ký: [^\]]*\]", f"ngày {n[2]}/{n[1]}/{n[0]}", van_ban)
    lc = rd.get("publication_integrity") or {}
    if lc.get("plagiarism_review_completed") is not True:
        return van_ban
    ty_le = lc.get("similarity_percent")
    if isinstance(ty_le, (int, float)) and not isinstance(ty_le, bool) and 0 <= ty_le <= 100:
        so = f"{ty_le:g}".replace(".", ",") + "%"
        van_ban = re.sub(r"(Tỷ lệ similarity: )\[CẦN[^\]]*\]", lambda m: m[1] + so, van_ban)
        van_ban = re.sub(r"(Tỷ lệ thực tế: )\[CẦN[^\]]*\]%", lambda m: m[1] + so, van_ban)
    chuan, phieu = (str(lc.get(k) or "").strip() for k in ("journal_or_institution_criterion", "plagiarism_report_ref"))
    if chuan and phieu:
        van_ban = re.sub(r"(rà soát con người: )\[CẦN\]",
                         lambda m: m[1] + f"{chuan}; phiếu rà {phieu}", van_ban)
    return van_ban


def tich_phan_8(van_ban: str, trang_thai: Dict[str, str], readiness: Optional[dict] = None) -> str:
    """Tích ô «đã xong» của các mục Phần 8 mà phép kiểm điện tử đã PASS; nhóm D theo `institutional_confirmation`."""
    if not trang_thai:
        return van_ban
    ic = ((readiness or {}).get("institutional_confirmation") or {}) if trang_thai.get("G9-HUMAN-11") == "PASS" \
        else {}
    dong = van_ban.split("\n")
    muc = None
    for i, d in enumerate(dong):
        m = re.match(r"^([A-D]\d)\.\s", d)
        if m:
            muc = m.group(1)
            continue
        if "☐" not in d or muc is None:
            continue
        if muc.startswith("D"):
            khoa = {"D1": "department_head", "D2": "internal_review", "D3": "sponsor_review"}[muc]
            can, xong = ic.get(f"{khoa}_required"), ic.get(f"{khoa}_confirmed")
            if can is False:
                dong[i] = d.replace("☐", "☑", 1)
            elif can and xong:
                k = d.rfind("☐")
                dong[i] = d[:k] + "☑" + d[k + 1:]
            continue
        ids = PHAN8_ANH_XA.get(muc)
        if not ids or not all(trang_thai.get(x) == "PASS" for x in ids):
            continue
        # ô ngày trên chính dòng ấy còn trống, hoặc (C3) dòng tỷ lệ ngay trên còn trống ⇒ chưa đủ căn cứ để tích
        if "[CẦN" in d or (muc == "C3" and "[CẦN" in dong[i - 1]):
            continue
        if d.count("☐") >= 2:  # «☐ Chưa …  ☐ Đã …» ⇒ tích ô thứ hai
            k = d.find("☐", d.find("☐") + 1)
            dong[i] = d[:k] + "☑" + d[k + 1:]
        else:  # mục một ô (A7) ⇒ tích ô đó
            dong[i] = d.replace("☐", "☑", 1)
    return "\n".join(dong)


def _cong_song_dat(gate: str, study: str) -> bool:
    """Cổng đã đạt theo chấm SỐNG (cùng nguồn sự thật với mọi nơi khác của hệ — 06/10/2026)."""
    try:
        import cong_song as CS  # noqa: PLC0415

        st = CS.trang_thai_song(gate, study, _REPO_ROOT / "exports" / study, repo_root=_REPO_ROOT).get("status")
    except Exception:  # noqa: BLE001
        return False
    return str(st or "").startswith(f"PASS_{gate}")


def tien_de_da_khoa(cps: dict, study: str) -> Dict[str, bool]:
    """{G2, G4, G5: đã khoá THẬT chưa}: nguồn duy nhất cho Phần 8 của phiếu lẫn G9_checkpoint.json.

    29/12/2026: hai nơi từng chép hai khối tính riêng; khối của checkpoint không có vế chấm SỐNG, nên cùng một lượt chạy
    mà phiếu ghi «LOCKED (SAP đã ký thật)» còn checkpoint xếp «G4 (SAP) chưa LOCKED» lên đầu danh sách việc phải làm.

    Mỗi cổng đạt theo MỘT trong hai đường: chấm sống của chính cổng đó (nguồn sự thật chung của cả hệ); hoặc nội dung
    checkpoint đã điền (không còn nhãn [CẦN], không dựa vào `g2_status`/`g4_status` vì không công cụ nào ghi «LOCKED» vào
    hai trường ấy) VÀ có phê duyệt thật khớp hash trong sổ cái (Audit 11/07/2026: đây là cổng cứng cuối trước khi nộp
    bài). G5: hợp đồng khoá dữ liệu đạt cũng là đủ (23/07/2026: dữ liệu chưa khoá mà vẫn nhận gói đầy đủ)."""
    g2, g4, g5 = (cps.get(g, {}) or {} for g in ("G2", "G4", "G5"))
    od = _REPO_ROOT / "exports" / study

    def da_dien(v: Any) -> bool:
        return bool(v) and "[CẦN" not in str(v) and "[CAN" not in str(v)

    dao_duc = (da_dien(g2.get("g2_irb_number"))
               and _ledger_approved(study, "G2", od / f"G2_A3_ETHICS_PACKAGE_{study}.md")
               and GC.g2_quality_contract_satisfied(g2, GC.load_study_meta(od), study=study, out_dir=od))
    sap = (bool(g4.get("sap_signed_date") or g4.get("sap_locked")) and "[CẦN" not in str(g4.get("sap_signed_date", ""))
           and _ledger_approved(study, "G4", od / f"G4_A5_SAP_FINAL_{study}.md"))
    du_lieu = GC.g5_quality_contract_satisfied(study, repo_root=_REPO_ROOT) or (
        da_dien(g5.get("db_lock_date")) and _ledger_approved(study, "G5", od / f"G5_A6_DATA_MGMT_{study}.md"))
    return {"G2": bool(dao_duc or _cong_song_dat("G2", study)), "G4": bool(sap or _cong_song_dat("G4", study)),
            "G5": bool(du_lieu or _cong_song_dat("G5", study))}


def build_part8_gate_criteria(cps: dict, n_authors: int, study: str) -> str:
    """
    Sinh bảng tiêu chí cứng G9.
    Không thể tự động hóa hoàn toàn — cần chữ ký PI và xác nhận thể chế.
    Hiển thị trạng thái cổng trước (G2, G4) từ checkpoint.
    """
    g4 = cps.get("G4", {})
    g2 = cps.get("G2", {})
    g5 = cps.get("G5", {})
    g7 = cps.get("G7", {})
    g1 = cps.get("G1", {})

    g2_status = g2.get("g2_status", "CHƯA RÕ")
    g4_status = g4.get("g4_status", "CHƯA RÕ")
    # 29/12/2026: phiếu này và G9_checkpoint.json hỏi CÙNG một hàm — xem `tien_de_da_khoa`.
    da_khoa = tien_de_da_khoa(cps, study)
    ethics_locked, sap_locked, db_locked = da_khoa["G2"], da_khoa["G4"], da_khoa["G5"]
    g2_icon = "✅" if ethics_locked else "⚠ CHỜ BÁC SĨ"
    g4_icon = "✅" if sap_locked    else "⚠ CHỜ BÁC SĨ"
    g5_icon = "✅" if db_locked     else "⚠ CHỜ BÁC SĨ"

    # SỬA: g1.get("reporting_standard") đọc sai đường dẫn (lồng trong
    # "design") — nếu G7 chưa chạy, chuỗi fallback nhảy thẳng xuống "[CẦN]"
    # dù G1 đã có chuẩn báo cáo thật.
    reporting_std = (
        g7.get("reporting_standard")
        or (g1.get("design") or {}).get("reporting_standard")
        or "[CẦN]"
    )
    # THÊM 2026-07-23 (vòng lặp kiểm tra-hoàn thiện vòng 12, phát hiện MEDIUM):
    # nếu G1 phát hiện specialist_modules (vd 'economic'), G7 đã tự nối thêm
    # phụ lục CHEERS 2022 riêng vào bản thảo (vòng 11) -- C4 trước đây chỉ nhắc
    # MỘT chuẩn báo cáo chính, khiến bác sĩ có thể tick "Đã điền và đính kèm"
    # mà quên rà phụ lục CHEERS đi kèm.
    specialist_modules = g1.get("specialist_modules") or []
    reporting_std_note = ""
    if "economic" in specialist_modules:
        reporting_std_note = " + CHEERS 2022 (cấu phần kinh tế y tế cộng thêm, xem A8/G7)"

    # THÊM 2026-07-24 (vòng lặp kiểm tra-hoàn thiện vòng 17, phát hiện HIGH):
    # run_g3_auto.py (vòng 15) ghi rõ margin "[CẦN — ...PHẢI có biện minh lâm
    # sàng... và được Hội đồng/thống kê viên xác nhận TRƯỚC khi khóa SAP]",
    # nhưng KHÔNG cổng nào sau G3 (kể cả G9 — cổng liêm chính tác giả CUỐI
    # CÙNG) kiểm tra/bắt xác nhận điều này bằng structured field. Rủi ro: chọn
    # margin lỏng lẻo/thuận tiện SAU khi đã thấy dữ liệu có xu hướng thuận lợi
    # (biến "không đạt superiority" thành "đạt non-inferiority") — cùng loại
    # rủi ro HARKing mà NHÓM A tồn tại để chặn.
    g3 = cps.get("G3", {})
    hypothesis_type = g3.get("hypothesis_type") or "superiority"
    margin = g3.get("margin")
    ni_gate_block = ""
    if hypothesis_type in ("non_inferiority", "equivalence"):
        ni_gate_block = "\n".join([
            "",
            f"A6. [CHỈ {hypothesis_type.upper()}] Margin Δ = {margin if margin is not None else '[CẦN]'} đã "
            "được Hội đồng/thống kê viên xác nhận biện minh lâm sàng TRƯỚC khi khóa SAP (G4)",
            f"    ☐ Chưa xác nhận  ☐ Đã xác nhận, ngày: [CẦN ___/___/{_YEAR}]",
        ])

    lines = [
        "## PHẦN 8 — TIÊU CHÍ QUA CỔNG G9 (HARD GATE — CẦN KÝ)",
        "",
        "> **Cảnh báo:** G9 là Cổng CỨNG cuối cùng. KHÔNG nộp bản thảo ra bên ngoài",
        "> trước khi TẤT CẢ tiêu chí dưới đây được hoàn thành và có chữ ký thật.",
        "> AI KHÔNG THỂ tự động hoàn tất cổng này — cần hành động thực của bác sĩ.",
        "",
        "```",
        "TIÊU CHÍ CỔNG G9 — LIÊM CHÍNH TÁC GIẢ",
        f"Đề tài: {study} | Kiểm tra lúc: {_TODAY}",
        "═══════════════════════════════════════════════════════════════",
        "",
        "NHÓM A — LIÊM CHÍNH TÁC GIẢ (bắt buộc 100%)",
        "─────────────────────────────────────────────",
        f"A1. ICMJE 4 tiêu chí tác giả: Tất cả {n_authors} tác giả đủ tiêu chí",
        f"    ☐ Chưa ký  ☐ Đã ký đầy đủ -> [CẦN ngày ký: ___/___/{_YEAR}]",
        "",
        f"A2. Final COI: Tất cả {n_authors} tác giả khai báo xung đột lợi ích",
        "    ☐ Chưa nộp  ☐ Đã nộp đủ form ICMJE gốc",
        f"    Ngày khai báo cuối: [CẦN ___/___/{_YEAR}]",
        "",
        "A3. Tuyên bố Liêm chính: PI ký xác nhận 5 điểm (Phần 5)",
        f"    ☐ Chưa ký  ☐ PI đã ký  Ngày: [CẦN ___/___/{_YEAR}]",
        "",
        "A4. Khai báo AI đầy đủ (Phần 4) — không thiếu công cụ nào",
        "    ☐ Chưa duyệt  ☐ Đã duyệt và xác nhận",
        "",
        "A5. Data Availability Statement đã chọn (Phần 3)",
        "    ☐ Chưa chọn  ☐ Đã chọn Option A / B / C (ghi rõ)",
        ni_gate_block,
        "",
        "A7. Quyền xem dữ liệu đã xác nhận (ICMJE mục III.L.2; ô thứ hai là đòi hỏi của hệ cho mọi bài)",
        "    ☐ Mọi tác giả rà được dữ liệu làm căn cứ cho kết quả",
        "    ☐ Ít nhất một tác giả đã truy cập dữ liệu gốc và tham gia phân tích",
        "    ☐ Hợp đồng tài trợ không hạn chế truy cập dữ liệu/độc lập công bố (nếu áp dụng)",
        "",
        "NHÓM B — TIỀN ĐỀ CỔNG TRƯỚC (phải LOCKED trước G9)",
        "─────────────────────────────────────────────",
        "B1. G2 (Đạo đức) = LOCKED",
        f"    Hiện tại: {'LOCKED (IRB thật đã điền)' if ethics_locked else g2_status}  {g2_icon}",
        f"    Số IRB: {g2.get('g2_irb_number', '[CẦN]')}",
        "",
        "B2. G4 (SAP khóa) = LOCKED",
        f"    Hiện tại: {'LOCKED (SAP đã ký thật)' if sap_locked else g4_status}  {g4_icon}",
        f"    SAP Lock Date: {g4.get('g4_lock_date', '[CẦN]')}",
        "",
        "B3. G5 (Khóa CSDL) = LOCKED",
        f"    Hiện tại: {'LOCKED (CSDL đã khóa thật)' if db_locked else 'CHƯA KHÓA'}  {g5_icon}",
        f"    DB Lock Date: {khoa_du_lieu(g5)['ngay'] or '[CẦN]'}",
        "",
        "NHÓM C — CHẤT LƯỢNG BẢN THẢO",
        "─────────────────────────────────────────────",
        "C1. Bản thảo IMRAD (G7) đã có kết quả THẬT (không còn [CẦN KẾT QUẢ THẬT])",
        "    ☐ Còn [CẦN]  ☐ Đã hoàn chỉnh",
        "",
        "C2. Tất cả PMID/DOI đã kiểm chứng toàn văn",
        "    ☐ Chưa kiểm  ☐ Đã kiểm chứng đầy đủ",
        "",
        "C3. Similarity/plagiarism đã rà theo chính sách tạp chí/cơ sở",
        "    Tỷ lệ thực tế: [CẦN điền sau khi chạy iThenticate/Turnitin]%",
        "    ☐ Chưa chạy  ☐ Đã rà từng nguồn và có kết luận của người chịu trách nhiệm",
        "",
        f"C4. Checklist báo cáo ({reporting_std}{reporting_std_note}) hoàn chỉnh",
        "    ☐ Chưa điền  ☐ Đã điền và đính kèm",
        "",
        "C5. Thư gửi tạp chí (Phần 6) và mẫu phản biện (Phần 7) hoàn chỉnh",
        "    ☐ Chưa điền  ☐ Đã hoàn chỉnh",
        "",
        "NHÓM D — XÁC NHẬN THỂ CHẾ (nếu bắt buộc)",
        "─────────────────────────────────────────────",
        "D1. Trưởng đơn vị xác nhận cho phép nộp bài",
        f"    ☐ Không cần  ☐ Cần -> ☐ Đã ký  Ngày: [CẦN ___/___/{_YEAR}]",
        "",
        "D2. Hội đồng xét duyệt bài trước khi nộp (nếu đơn vị yêu cầu)",
        "    ☐ Không cần  ☐ Đã qua xét duyệt  Ngày: [CẦN]",
        "",
        "D3. Nhà tài trợ duyệt nội dung (nếu có hợp đồng)",
        "    ☐ Không có tài trợ  ☐ Đã được nhà tài trợ duyệt",
        "",
        "═══════════════════════════════════════════════════════════════",
        "G9 STATUS: DRAFT — CHỜ KÝ TẤT CẢ TÁC GIẢ VÀ PI",
        "",
        "KẾT LUẬN: G9 chỉ PASSED khi TẤT CẢ ô ☐ ở NHÓM A, B, C được tích xong.",
        f"Ngày G9 PASSED dự kiến: [CẦN ___/___/{_YEAR}]",
        "",
        # THÊM 2026-07-30 (audit toàn diện G0-G10, G9-F4 — MEDIUM): checklist
        # trên là văn bản bác sĩ ĐỌC/KÝ trên giấy/Word, nhưng không có mã nào
        # đọc lại trạng thái tick ☐/☑ ở đây — cổng THẬT 100% đến từ
        # G9_PUBLICATION_READINESS.json (chấm bởi g9_quality_gate.py) và chữ
        # ký ledger trên G9_checkpoint.json (qua approve_gate.py --gate G9).
        # Điền/ký đầy đủ bảng trên giấy KHÔNG tự động tiến được bước nào ở
        # cổng thật nếu chưa cập nhật đúng 2 file đó.
        "LƯU Ý: Bảng trên là checklist THAM KHẢO cho bác sĩ tự rà — cổng G9",
        "THẬT (quyết định PASS/BLOCK) đến từ tools/g9_quality_gate.py chấm",
        "G9_PUBLICATION_READINESS.json, và chữ ký PI qua:",
        "  python tools/approve_gate.py --study <mã> --gate G9 ...",
        "Tự tay tick đủ các ô ☐ trên văn bản này KHÔNG thay thế 2 bước đó.",
        "",
        "Chữ ký PI xác nhận G9 PASSED:",
        f"_______________  Ngày: ___/___/{_YEAR}",
        "═══════════════════════════════════════════════════════════════",
        "```",
        "",
        "---",
        "",
    ]
    return "\n".join(lines)


# ════════════════════════════════════════════════════════════════════════════
# 10. GUARDRAIL R1-R7 CHO G9
# ════════════════════════════════════════════════════════════════════════════

def guardrail_check_g9(artifact: str, *, cham_lai: bool = False) -> dict:
    """
    Kiểm guardrail 7 quy tắc R1-R7 cho gói G9.
    Trả về dict: passed (bool), errors (list), warnings (list).

    `cham_lai` (05/10/2026, soát từng cổng G9-03): True khi g9_quality_gate CHẤM LẠI gói người đã điền — R2 (DOI thật
    của Data Availability Option B) và R4 (gỡ nhãn DRAFT/CHỜ khi gói đã chốt) chỉ còn là cảnh báo. Bản cũ: R2 lỗi khi
    DOI không có «[CẦN» gần đó trong khi G9-AUTO-05 đòi không còn «[CẦN» nào — hai luật loại trừ nhau với MỌI DOI thật;
    R4 đòi giữ ≥3 «DRAFT» và ≥2 «CHỜ» — gói đã chốt mà gỡ nhãn nháp bị CHẶN.
    """
    errors, warnings = [], []

    # R1 — Không PII
    pii_patterns = [
        r'\b(CMND|CCCD)\s*[:\-]?\s*\d{9,12}\b',
        r'\bBN\s*\d{5,}\b',
    ]
    if any(re.search(p, artifact, re.IGNORECASE) for p in pii_patterns):
        errors.append("R1 🔴 Phát hiện PII tiềm năng — kiểm tra và xóa")
    else:
        warnings.append("R1 ✅ Không phát hiện PII")

    # R2 — Không bịa DOI/số đăng ký cụ thể ngoài ngữ cảnh [CẦN]
    # 05/10/2026: xét MỌI DOI (bản cũ chỉ DOI đầu tiên — DOI bịa phía sau lọt).
    doi_tran = []
    for doi_match in re.finditer(r'\b10\.\d{4,}/\S{4,}\b', artifact):
        start = max(0, doi_match.start() - 50)
        context = artifact[start:doi_match.end() + 50]
        if "[CẦN" not in context:
            doi_tran.append(doi_match.group())
    if doi_tran and not cham_lai:
        errors.append(
            f"R2 🔴 DOI cụ thể {doi_tran[:3]} không có nhãn [CẦN] — bộ sinh không được tự điền DOI"
        )
    elif doi_tran:
        warnings.append(f"R2 ⚠ DOI {doi_tran[:3]} do người điền — đối chiếu Crossref/kho dữ liệu trước khi nộp")
    else:
        warnings.append("R2 ✅ Không phát hiện DOI bịa đặt")

    # R3 — Không tự claim G9 đã PASSED
    if re.search(r'G9[_\s]?STATUS\s*[:=]\s*PASSED', artifact, re.IGNORECASE):
        errors.append("R3 🔴 Không được tự claim G9 đã PASSED — cần chữ ký PI thật")
    else:
        warnings.append("R3 ✅ Không tự claim G9 PASSED")

    # R4 — Đủ nhãn DRAFT và CHỜ
    # LƯU Ý PHẠM VI (audit tautology vòng 2, 2026-07-31): main() ghép artifact
    # từ header + 8 phần + footer — cả header ("**Trạng thái:** DRAFT — CHỜ KÝ
    # TẤT CẢ TÁC GIẢ"), footer ("[BẢN NHÁP TỰ ĐỘNG — DRAFT]"), build_part1_
    # icmje/build_part2_coi/build_part5_integrity (mỗi hàm 1 dòng "[DRAFT —
    # ...]" cố định), và build_part8_gate_criteria ("G9 STATUS: DRAFT — CHỜ KÝ
    # TẤT CẢ TÁC GIẢ VÀ PI") đều in các chuỗi này VÔ ĐIỀU KIỆN — không phụ
    # thuộc n_authors/target_journal/checkpoint nào. Ngưỡng draft_count>=3 và
    # cho_count>=2 LUÔN đạt qua pipeline thật (xác nhận: 5 nguồn "DRAFT" + 3
    # nguồn "CHỜ" cố định, chưa kể phần điều kiện). Tiêu chí chỉ bắt được nếu
    # ai đó xóa các dòng này SAU KHI sinh (tampering), không thẩm định gói đã
    # thật sự sẵn sàng ký hay chưa — việc đó thuộc g9_quality_gate.py.
    draft_count = artifact.count("DRAFT")
    cho_count   = artifact.count("CHỜ")
    if draft_count >= 3 and cho_count >= 2:
        warnings.append(f"R4 ✅ Nhãn DRAFT ({draft_count}) và CHỜ ({cho_count}) đủ")
    elif cham_lai:
        warnings.append(f"R4 ⚠ Gói đã gỡ bớt nhãn nháp (DRAFT={draft_count}, CHỜ={cho_count}) — chấp nhận khi chấm lại "
                        "gói người đã hoàn tất")
    else:
        errors.append(
            f"R4 🔴 Thiếu nhãn DRAFT/CHỜ (DRAFT={draft_count}, CHỜ={cho_count} — cần >=3/2)"
        )

    # R5 — Đủ trường [CẦN]
    # SỬA 2026-07-30 (audit toàn diện G0-G10, G9-F5 — MEDIUM, phát hiện khi
    # chạy lại guardrail_check_g9() tươi cho G9-AUTO-02): ngưỡng "≥15 [CẦN]"
    # XUNG ĐỘT TRỰC TIẾP với g9_quality_gate.py::_documents_clean() (dùng cho
    # G9-AUTO-05) — hàm đó đòi CHÍNH file A10 này KHÔNG còn "[CẦN..." nào mới
    # được coi "sạch, sẵn sàng nộp". Một gói G9 THỰC SỰ hoàn chỉnh (bác sĩ đã
    # điền hết) sẽ có can_count=0, khiến R5 cũ luôn ERROR đúng lúc gói đã sẵn
    # sàng nhất — cùng lớp "phạt chính việc hoàn thiện" đã sửa ở G8 R6. Hạ
    # xuống cảnh báo thông tin, không còn chặn.
    can_count = len(re.findall(r'\[CẦN', artifact))
    warnings.append(f"R5 ✅ {can_count} trường [CẦN...] còn lại (thông tin, không chặn)")

    # R6 — 8 phần đủ
    # LƯU Ý PHẠM VI (audit tautology vòng 2, 2026-07-31): main() ghép artifact
    # bằng "\n".join([header, part1, ..., part8, footer]) — part1..part8 là
    # kết quả của build_part1_icmje()...build_part8_gate_criteria(), MỖI hàm
    # in tiêu đề "## PHẦN N — ..." VÔ ĐIỀU KIỆN ở đầu, và cả 8 hàm LUÔN được
    # gọi theo đúng thứ tự cố định — không có nhánh nào bỏ qua một phần theo
    # study/n_authors/checkpoint. R6 KHÔNG BAO GIỜ có thể BLOCK qua pipeline
    # thật; giá trị hẹp DUY NHẤT là bắt được nếu ai đó xóa một tiêu đề phần
    # khỏi file .md SAU KHI sinh (tampering/truncation) — không thẩm định nội
    # dung từng phần có đủ/đúng hay chưa (việc đó thuộc g9_quality_gate.py
    # G9-HUMAN-01..10). Cùng dạng lỗi đã đóng ở G7-AUTO-04 (7 mục A8 IMRAD).
    required_sections = [
        "PHẦN 1", "PHẦN 2", "PHẦN 3", "PHẦN 4",
        "PHẦN 5", "PHẦN 6", "PHẦN 7", "PHẦN 8",
    ]
    missing = [s for s in required_sections if s not in artifact]
    if missing:
        errors.append(f"R6 🔴 Thiếu phần: {', '.join(missing)}")
    else:
        warnings.append("R6 ✅ Đủ 8 phần A10")

    # R7 — Disclaimer
    # SỬA 2026-07-31 (audit tautology vòng 2): header ("> Cần bác sĩ kiểm
    # chứng toàn bộ nội dung.") và footer ("Cần bác sĩ kiểm chứng.") của
    # main() đều in dòng này VÔ ĐIỀU KIỆN — R7 chỉ bắt được tampering (xóa
    # dòng sau khi sinh), không thẩm định bác sĩ có thực sự đọc lại nội dung
    # hay chưa. Cùng khuôn R7 đã đóng ở G0/G1/G2/G3/G6/G7/G8 trong đợt audit
    # này.
    if "cần bác sĩ" in artifact.lower() and "kiểm chứng" in artifact.lower():
        warnings.append("R7 ✅ Có disclaimer 'Cần bác sĩ kiểm chứng'")
    else:
        errors.append("R7 🔴 Thiếu disclaimer 'Cần bác sĩ kiểm chứng'")

    return {"passed": len(errors) == 0, "errors": errors, "warnings": warnings}


# ════════════════════════════════════════════════════════════════════════════
# 11. XUẤT DOCX
# ════════════════════════════════════════════════════════════════════════════

def export_docx_g9(artifact_md: str, study: str, out_dir: Path) -> Optional[Path]:
    """Xuất Word của A10 qua CỬA RA WORD CHUNG.

    06/12/2026 — thay bộ dựng riêng của cổng (in nguyên «>», «**», «`», «[x]», bảng Markdown thành chữ, đề mục không
    mang cấp ⇒ Mục lục/ngăn Điều hướng trống) — nguyên nhân gốc Word artifact chưa đạt chuẩn trình bày; mọi cổng nay
    ra Word qua MỘT đường `xuat_docx_chuan.xuat_word`."""
    try:
        import xuat_docx_chuan as XDC  # noqa: PLC0415

        return XDC.xuat_word(artifact_md, Path(out_dir) / f"G9_A10_AUTHOR_INTEGRITY_{study}.docx")
    except ImportError:
        print("  ⚠ python-docx không cài — bỏ qua xuất DOCX")
        return None
    except Exception as e:  # noqa: BLE001
        print(f"  ⚠ Lỗi xuất DOCX: {e}")
        return None


# ════════════════════════════════════════════════════════════════════════════
# 12. GHI CHECKPOINT G9
# ════════════════════════════════════════════════════════════════════════════

def write_g9_checkpoint(
    study: str,
    out_dir: Path,
    n_authors: int,
    target_journal: str,
    guardrail: dict,
    md_path: Path,
    docx_path: Optional[Path],
    cps: dict,
    bam_nop_kem: Optional[Dict[str, str]] = None,
) -> Path:
    """Ghi G9_checkpoint.json với trạng thái DRAFT — CHỜ KÝ TẤT CẢ TÁC GIẢ."""

    # Danh sách việc còn lại của bác sĩ
    pending = [
        f"Tất cả {n_authors} tác giả ký xác nhận ICMJE 4 tiêu chí (Phần 1)",
        f"Tất cả {n_authors} tác giả hoàn tất form disclosure hiện hành và evidence_ref",
        "PI ký Tuyên bố Liêm chính Nghiên cứu 5 điểm (Phần 5)",
        f"Hoàn tất hồ sơ có cấu trúc {G9Q.READINESS_JSON}",
        "Chốt Data Availability và chi tiết ICMJE nếu là thử nghiệm lâm sàng",
        "Điền và ký Thư gửi tạp chí (Phần 6)",
        "Rà similarity theo chính sách tạp chí/cơ sở và phán đoán con người",
        "Xác nhận không nộp song song và không chia nhỏ bài",
        "Duyệt AI Use Disclosure theo công cụ/mục đích thực tế, không tự suy từ checkpoint",
        "G8 phải có phản biện độc lập đã ký và A12 phải còn xác minh hợp lệ",
    ]

    # Ưu tiên thêm blocking actions từ cổng trước nếu chưa locked — cùng phép đo với Phần 8 của phiếu (`tien_de_da_khoa`)
    da_khoa = tien_de_da_khoa(cps, study)
    if not da_khoa["G2"]:
        pending.insert(
            0, "G2 (Đạo đức) chưa LOCKED — cần số IRB thật từ Hội đồng Đạo đức"
        )
    if not da_khoa["G4"]:
        pending.insert(
            0, "G4 (SAP) chưa LOCKED — cần ký SAP Lock Certificate"
        )
    if not da_khoa["G5"]:
        pending.insert(
            0, "G5 (Khóa CSDL) chưa LOCKED — cần ký Biên bản khóa dữ liệu (Data Lock Memo)"
        )

    cp = {
        "gate": "G9",
        "study": study,
        "generated_at": datetime.now().isoformat(),
        "quality_contract_version": G9Q.QUALITY_CONTRACT_VERSION,
        "g9_status": "DRAFT — CHỜ KÝ TẤT CẢ TÁC GIẢ",
        "author_integrity_status": "PENDING",
        "ai_disclosure": "GENERATED — needs author review and verification",
        "submission_package_ready": False,
        "n_authors": n_authors,
        "target_journal": target_journal or "",
        "pending": pending,
        "gates_read": sorted(cps.keys()),
        "guardrail": {
            "passed": guardrail["passed"],
            "errors": guardrail["errors"],
            "n_warnings": len(guardrail["warnings"]),
        },
        "artifacts": {
            "A10_markdown": str(md_path),
            "A10_docx": str(docx_path) if docx_path else None,
            "publication_readiness": G9Q.READINESS_JSON,
            "quality_report": G9Q.REPORT_JSON,
        },
        # tệp nộp kèm còn đúng băm này ⇒ máy được dựng lại; khác ⇒ tác giả đã sửa, giữ nguyên (25/12/2026)
        G9Q.KHOA_BAM_NOP_KEM: bam_nop_kem or {},
        "parts_generated": [
            "Phần 1 — ICMJE Tiêu chuẩn Tác giả (4 tiêu chí)",
            "Phần 2 — Khai báo Xung đột Lợi ích Cuối (Final COI)",
            "Phần 3 — Data Availability Statement (3 lựa chọn)",
            # SỬA 2026-07-30 (audit toàn diện G0-G10, G9-F7 — LOW): nhãn cũ
            # "COPE + Nature Portfolio 2024" là tàn dư từ phiên bản trước khi
            # Phần 4 chuyển sang trích ICMJE Mục V/2026 trực tiếp — header
            # thật của build_part4_ai_disclosure() (dòng ~376) đã ghi đúng
            # "ICMJE Mục V, cập nhật 01/2026", mâu thuẫn nội bộ với nhãn này.
            "Phần 4 — AI Use Disclosure (ICMJE Mục V, cập nhật 01/2026)",
            "Phần 5 — Tuyên bố Liêm chính Nghiên cứu",
            "Phần 6 — Thư gửi tạp chí (tệp riêng, dựng từ bản gửi đi)",
            "Phần 7 — Bản mẫu Phản hồi Phản biện",
            "Phần 8 — Tiêu chí Cổng G9 (Hard Gate)",
        ],
        "lock_instruction": (
            "G9 chỉ khóa khi g9_quality_gate.py chấm READY, tất cả tác giả có "
            "attestation/evidence_ref thật, G2/G4/G5/G8/A12 còn hợp lệ và PI tự "
            "ký đúng G9_checkpoint.json. Không dùng một ngưỡng similarity phổ quát."
        ),
        "next_step": (
            f"Hoàn tất {G9Q.READINESS_JSON}, chạy g9_quality_gate.py, rồi PI tự ký "
            "G9_checkpoint.json nếu trạng thái READY"
        ),
        "disclaimer": "Cần bác sĩ kiểm chứng toàn bộ nội dung trước khi nộp bài.",
    }

    cp_path = out_dir / "G9_checkpoint.json"
    cp_path.write_text(json.dumps(cp, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n")
    return cp_path


# ════════════════════════════════════════════════════════════════════════════
# 13. MAIN
# ════════════════════════════════════════════════════════════════════════════

_MOC_THOI_GIAN_RE = re.compile(r"\d{4}-\d{2}-\d{2}(?:[ T]\d{2}:\d{2}(?::\d{2})?)?")


def _ghi_giu_ban_cu(path: Path, noi_dung: str) -> None:
    """Ghi `noi_dung`; tệp đã có và KHÁC ⇒ sao lưu `<tên>.bak-YYYYMMDD-HHMMSS.md` trước (05/10/2026, soát từng cổng
    G9-06 — bản cũ ghi đè vô điều kiện A10/cover letter mà tác giả đã hoàn tất, theo khuôn sao lưu của run_g7_auto).
    Chỉ khác mốc ngày/giờ sinh («Ngày tạo») thì KHÔNG sao lưu — chạy lại khuôn chưa ai sửa không đẻ .bak rác."""
    if path.exists():
        try:
            cu = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            cu = None
        if cu is not None and _MOC_THOI_GIAN_RE.sub("", cu) == _MOC_THOI_GIAN_RE.sub("", noi_dung):
            path.write_text(noi_dung, encoding="utf-8", newline="\n")
            return
        if cu is not None:
            bak = path.with_name(f"{path.stem}.bak-{datetime.now().strftime('%Y%m%d-%H%M%S')}{path.suffix}")
            bak.write_text(cu, encoding="utf-8", newline="\n")
            print(f"  ⚠ {path.name} đã có bản KHÁC — sao lưu {bak.name} trước khi sinh lại")
    path.write_text(noi_dung, encoding="utf-8", newline="\n")


def dung_tep_nop_kem(out_dir: Path, study: str, tap_chi: str, readiness_path: Path) -> Dict[str, str]:
    """Dựng hai tệp gửi kèm bài từ BẢN GỬI ĐI: bảng kiểm chuẩn báo cáo và thư gửi tạp chí, mỗi tệp một bản .md và một bản
    Word (25/12/2026). Tệp .md khác băm đã ghi ở G9_checkpoint.json là tệp người đã sửa ⇒ giữ nguyên, chỉ dựng lại bản
    Word từ đó. Trả {tên tệp: băm của bản máy dựng} để ghi vào checkpoint."""
    import ban_nop_g7 as BN  # noqa: PLC0415
    import thu_gui_tap_chi as TGTC  # noqa: PLC0415

    ban_thao = out_dir / f"G7_A8_MANUSCRIPT_{study}.md"
    md = ban_thao.read_text(encoding="utf-8") if ban_thao.is_file() else ""
    cu = (load_cp(out_dir / "G9_checkpoint.json") or {}).get(G9Q.KHOA_BAM_NOP_KEM)
    bam: Dict[str, str] = dict(cu) if isinstance(cu, dict) else {}
    for ten, dung in ((f"REPORTING_CHECKLIST_{study}.md", lambda: BN.bang_kiem_nop_kem(md, out_dir, study)),
                      (f"G9_COVER_LETTER_{study}.md", lambda: TGTC.dung_thu(out_dir, study, tap_chi))):
        tep = out_dir / ten
        nguoi_sua = tep.is_file() and G9Q._sha256(tep) != bam.get(ten)
        try:
            if not nguoi_sua:
                moi = dung()
                if not moi:
                    print(f"  -> {ten}: chưa dựng (bản thảo còn ô chờ hoặc chưa có phụ lục bảng kiểm)")
                    continue
                tep.write_text(moi, encoding="utf-8", newline="\n")
                bam[ten] = G9Q._sha256(tep)
            word = BN.ghi_word_nop_kem(tep.read_text(encoding="utf-8"), tep.with_suffix(".docx"),
                                       la_thu=ten.startswith("G9_COVER_LETTER_"))
            print(f"  -> {ten}: {'giữ bản tác giả đã sửa' if nguoi_sua else 'dựng từ bản gửi đi'}; {word}")
        except Exception as exc:  # noqa: BLE001 — tệp kèm hỏng không làm mất gói liêm chính, nhưng phải nói ra
            print(f"  ⚠ {ten}: KHÔNG dựng được ({type(exc).__name__}: {exc})")
    try:
        hs = json.loads(readiness_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return bam
    goi, ten = hs.get("final_package"), f"REPORTING_CHECKLIST_{study}.md"
    if not isinstance(goi, dict):
        return bam
    doi = []
    if (out_dir / ten).is_file() and not str(goi.get("reporting_checklist_path") or "").strip():
        goi["reporting_checklist_path"] = ten
        doi.append(f"reporting_checklist_path tới {ten}")
    # phần bổ sung ở tệp riêng (thể lệ tạp chí đích): có tệp thì gói nộp phải kê, hết dùng thì gỡ khỏi gói
    phu, ds = BN.tep_word_bo_sung(out_dir, study), goi.get("supplements_paths")
    ds = ds if isinstance(ds, list) else []
    if phu.is_file() != (phu.name in ds):
        goi["supplements_paths"] = [*ds, phu.name] if phu.is_file() else [x for x in ds if x != phu.name]
        doi.append(f"supplements_paths {'thêm' if phu.is_file() else 'gỡ'} {phu.name}")
    if doi:
        readiness_path.write_text(json.dumps(hs, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
        print(f"  -> Đã ghi final_package: {'; '.join(doi)}")
    return bam


def dung_lai_tep_nop_kem(out_dir: Path, study: str, tap_chi: str) -> int:
    """`--chi-tep-nop-kem` (25/12/2026): dựng lại bảng kiểm và thư sau khi bài hoặc thư thay đổi. Chạy trọn G9 sinh lại cả
    gói liêm chính từ khuôn, nên lời khai tác giả đã điền chỉ còn ở bản sao lưu."""
    cp_path = out_dir / G9Q.CHECKPOINT_JSON
    cp = load_cp(cp_path)
    if not cp:
        print(f"  ⛔ {study}: chưa có {cp_path.name} — chạy trọn run_g9_auto.py --study {study} trước")
        return 2
    tap_chi = tap_chi or str(cp.get("target_journal") or "")
    bam = dung_tep_nop_kem(out_dir, study, tap_chi, out_dir / G9Q.READINESS_JSON)
    moi = {**cp, G9Q.KHOA_BAM_NOP_KEM: bam, "target_journal": tap_chi}
    if moi != cp:
        cp_path.write_text(json.dumps(moi, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n")
        print(f"  -> Đã ghi băm hai tệp vào {cp_path.name}; đã ký G9 trước đó thì chủ nhiệm ký lại")
    print(f"  Chấm lại: python3 tools/g9_quality_gate.py --study {study}")
    return 0


def main():
    parser = argparse.ArgumentParser(
        description="G9 Auto — Tự động hóa cổng G9: Liêm chính Tác giả (Author Integrity)"
    )
    parser.add_argument(
        "--study", required=True,
        help="Mã đề tài (cùng với --study ở các cổng G0-G8)",
    )
    parser.add_argument(
        "--n-authors", type=int, default=None,
        help="Số tác giả (mặc định: 1 nếu không truyền/không có pin). Sinh form COI và ICMJE cho từng người.",
    )
    parser.add_argument(
        "--target-journal", default="",
        help="Tên tạp chí mục tiêu (ví dụ: JACC / NEJM / Lancet).",
    )
    parser.add_argument(
        "--chi-tep-nop-kem", action="store_true",
        help="Chỉ dựng lại bảng kiểm chuẩn báo cáo và thư gửi tạp chí (bản .md và Word) từ bài hiện tại; giữ nguyên gói "
             "liêm chính tác giả và mọi tệp khác của G9.",
    )
    args = parser.parse_args()

    run_date       = datetime.now().strftime("%Y-%m-%d %H:%M")
    # 2026-07-11: vá path traversal, khớp chuẩn sanitize đã dùng ở G0-G5.
    study          = re.sub(r'[^\w\-]', '_', args.study.strip().replace(" ", "-"))

    # Thư mục xuất — luôn dùng đường dẫn tuyệt đối từ repo root
    out_dir = _REPO_ROOT / "exports" / study
    import so_khoa as SK  # noqa: PLC0415 — chặn ghi đè cổng đang KHOÁ (sổ khoá; CAPA-20261202-01)
    SK.dung_neu_cong_khoa(out_dir, "G9")
    import cua_vao_cong as CV  # noqa: PLC0415 — cửa vào chung G0–G10 (06/12/2026): đầu vào sai hợp đồng ⇒ dừng TRƯỚC mọi bước ghi
    CV.chan_neu_loi(out_dir, "G9")
    out_dir.mkdir(parents=True, exist_ok=True)

    # THÊM 2026-07-08 (CRIT-05): gọi thẳng script (không qua run_pipeline.py)
    # trước đây mất n_authors/target_journal bác sĩ đã pin khi chạy lại.
    # SỬA 2026-07-22 (vòng lặp kiểm tra-hoàn thiện vòng 8, phát hiện MEDIUM): trước đây
    # dùng default=1 làm sentinel cho "bác sĩ không truyền --n-authors" — nhưng 1 cũng là
    # giá trị HỢP LỆ bác sĩ có thể gõ tường minh (vd rút bớt đồng tác giả), nên bị pin cũ
    # đè âm thầm không cảnh báo. Nay default=None phân biệt được "không truyền" (None) với
    # "gõ tường minh 1"; chỉ khôi phục từ pin khi bác sĩ THẬT SỰ không truyền cờ.
    _g9_pinned = (GC.load_study_meta(out_dir).get("gate_params") or {}).get("G9") or {}
    _n_tuong_minh = args.n_authors is not None  # 05/10/2026 (G9-06): gõ tường minh — kể cả 1 — phải ghi đè pin
    if args.n_authors is None and _g9_pinned.get("n_authors") is not None:
        args.n_authors = _g9_pinned["n_authors"]
        print(f"  → Khôi phục n_authors={args.n_authors} từ study_meta.json (pin trước đó)")
    if args.n_authors is None:
        args.n_authors = 1
    if not args.target_journal and _g9_pinned.get("target_journal"):
        args.target_journal = _g9_pinned["target_journal"]

    # PIN durable (2026-07-09): ĐỐI XỨNG với khối ĐỌC ở trên. Vá 07-08 chỉ thêm khối
    # đọc mà KHÔNG có khối ghi tương ứng → gate_params.G9 không bao giờ được điền,
    # "khôi phục khi chạy lại" là no-op (phát hiện qua kiểm định hậu-kiểm 2026-07-09).
    # Ghi giá trị bác sĩ cấp qua CLI (fill-if-missing). n_authors CHỈ pin khi >1 (1 là
    # mặc định/sàn — pin 1 vô nghĩa và dễ khóa nhầm giá trị mặc định vào sổ).
    _seed_g9 = {}
    if _n_tuong_minh or (args.n_authors and args.n_authors > 1):
        _seed_g9["n_authors"] = args.n_authors
    if args.target_journal:
        _seed_g9["target_journal"] = args.target_journal
    if _seed_g9:
        GC.ensure_study_meta(out_dir, seed={"gate_params": {"G9": _seed_g9}})
        # SỬA 05/10/2026 (soát từng cổng G9-06): ensure_study_meta chỉ fill-if-missing ⇒ bác sĩ gõ --n-authors MỚI mà
        # pin cũ vẫn thắng ở lần sau (run_pipeline đọc pin). Giá trị CLI TƯỜNG MINH phải ghi đè pin.
        _meta_p = out_dir / "study_meta.json"
        try:
            _meta = json.loads(_meta_p.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError):
            _meta = None
        if isinstance(_meta, dict):
            _g9p = _meta.setdefault("gate_params", {}).setdefault("G9", {})
            if any(_g9p.get(k) != v for k, v in _seed_g9.items()):
                _g9p.update(_seed_g9)
                _meta_p.write_text(json.dumps(_meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")

    if args.chi_tep_nop_kem:
        return dung_lai_tep_nop_kem(out_dir, study, args.target_journal)

    n_authors      = max(1, args.n_authors)
    target_journal = args.target_journal

    print(f"\n{'='*65}")
    print(f"  G9 AUTO — LIÊM CHÍNH TÁC GIẢ | {study}")
    print(f"  Số tác giả: {n_authors} | Tạp chí: {target_journal or '(chưa xác định)'}")
    print(f"  Thời gian: {run_date}")
    print(f"{'='*65}\n")

    # ── Bước 1: Đọc tất cả checkpoints G0-G8 ──
    print("📂 Bước 1/6: Đọc checkpoints G0-G8...")
    cps = collect_all_checkpoints(out_dir)
    if cps:
        print(f"  -> Tìm thấy checkpoints: {', '.join(sorted(cps.keys()))}")
    else:
        print("  -> Không tìm thấy checkpoint nào (sẽ dùng giá trị mặc định [CẦN])")

    # ── Bước 2: Sinh từng phần ──
    print("\n✍️  Bước 2/6: Sinh 8 phần của gói A10...")

    header = "\n".join([
        "# A10 — GÓI LIÊM CHÍNH TÁC GIẢ (AUTHOR INTEGRITY PACKAGE)",
        f"> Tên file A10 được giữ để tương thích pipeline cũ; hợp đồng {G9Q.QUALITY_CONTRACT_VERSION}",
        "> dùng checkpoint/readiness có cấu trúc làm nguồn quyết định.",
        f"**Mã đề tài:** {study}",
        f"**Số tác giả:** {n_authors}",
        f"**Tạp chí mục tiêu:** {target_journal or '[CẦN XÁC NHẬN]'}",
        f"**Ngày tạo:** {run_date}",
        "**Trạng thái:** DRAFT — CHỜ KÝ TẤT CẢ TÁC GIẢ",
        "",
        "> ⚠️ **CẢNH BÁO:** Gói này CHƯA CÓ HIỆU LỰC cho đến khi TẤT CẢ tác giả ký.",
        "> KHÔNG nộp bản thảo ra bên ngoài trước khi G9 PASSED.",
        # 15/11/2026 (giả lập trọn vòng): lời hướng dẫn KHÔNG chứa ký hiệu ô trống «[CẦN...]» — G9-AUTO-05
        # (_documents_clean) đếm nó là ô chưa điền ⇒ gói đã khai đủ vẫn không qua, tác giả phải sửa câu hướng dẫn.
        "> Mọi ô còn trống phải được điền bởi bác sĩ/tác giả trước khi nộp.",
        "> Cần bác sĩ kiểm chứng toàn bộ nội dung.",
        "",
        "---",
        "",
    ])

    print("  -> Phần 1: ICMJE Tiêu chuẩn Tác giả")
    part1 = build_part1_icmje(n_authors, study)

    print("  -> Phần 2: Khai báo COI Cuối")
    part2 = build_part2_coi(n_authors, study)

    print("  -> Phần 3: Data Availability Statement")
    part3 = build_part3_data_availability(cps, study)

    print("  -> Phần 4: AI Use Disclosure")
    part4 = build_part4_ai_disclosure(cps, study)

    print("  -> Phần 5: Tuyên bố Liêm chính Nghiên cứu")
    part5 = build_part5_integrity(cps, study)

    print("  -> Phần 7: Response-to-Reviewers Template (tệp riêng)")
    part7 = build_part7_pointer(study)
    mau_phan_hoi = build_part7_reviewer_response(study, target_journal)

    print("  -> Phần 8: Tiêu chí Cổng G9")
    part8 = build_part8_gate_criteria(cps, n_authors, study)
    try:
        _rd = json.loads((_REPO_ROOT / "exports" / study / "G9_PUBLICATION_READINESS.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        _rd = None
    part5, part8 = dien_ngay_ho_so(part5, _rd), dien_ngay_ho_so(part8, _rd)
    part8 = tich_phan_8(part8, _trang_thai_kiem_g9(study), _rd)

    # Footer: các bước tới khi ký G9
    footer = "\n".join([
        "---",
        "",
        "## CÁC BƯỚC TỚI KHI KÝ G9",
        "",
        "| # | Việc cần làm | Phần | Bắt buộc |",
        "|---|-------------|------|---------|",
        f"| 1 | Điền họ tên + CRediT roles cho tất cả {n_authors} tác giả | Phần 1 | ✅ Có |",
        "| 2 | Mỗi tác giả ký xác nhận 4 tiêu chí ICMJE | Phần 1 | ✅ Có |",
        "| 3 | Mỗi tác giả điền và ký form COI ICMJE gốc | Phần 2 | ✅ Có |",
        "| 4 | Chọn Data Availability Option A/B/C | Phần 3 | ✅ Có |",
        "| 5 | Duyệt và bổ sung AI Use Disclosure | Phần 4 | ✅ Có |",
        "| 6 | PI ký Tuyên bố Liêm chính 5 điểm | Phần 5 | ✅ Có |",
        "| 7 | Đọc thư gửi tạp chí và bảng kiểm chuẩn báo cáo (dựng từ bản gửi đi), điền ô còn chờ | Phần 6 | ✅ Có |",
        "| 8 | Rà trùng lặp theo chính sách của tạp chí, ghi tỷ lệ vào hồ sơ công bố (`similarity_percent`) | Phần 5 | ✅ Có |",
        f"| 9 | Điền Response-to-Reviewers khi nhận peer review (`G9_RESPONSE_TEMPLATE_{study}.md`) | Phần 7 "
        "| Khi cần |",
        "| 10 | Ký checklist G9 (Phần 8) khi tất cả xong | Phần 8 | ✅ Có |",
        "",
        "---",
        "",
        f"*[BẢN NHÁP TỰ ĐỘNG — DRAFT] · Cần bác sĩ kiểm chứng. · {run_date}*",
    ]).replace("| ✅ Có |", "| Có |")  # cột «Bắt buộc»: dấu ✅ từng bị đọc thành việc đã làm (30/12/2026)

    # Ghép toàn bộ artifact — Phần 6 chỉ TRỎ tới tệp cover letter (một nguồn, 16/11/2026)
    artifact = "\n".join([
        header, part1, part2, part3, part4,
        part5, build_part6_pointer(study), part7, part8, footer,
    ])
    artifact, da_lap_g9 = lap_o_da_chot_g9(artifact, out_dir, study)
    if da_lap_g9:
        print(f"  → Lấy từ quyết định đã chốt (không hỏi lại): {', '.join(sorted(set(da_lap_g9)))}")

    # ── Bước 3: Lưu Markdown ──
    print("\n💾 Bước 3/6: Lưu A10 Markdown...")
    md_path = out_dir / f"G9_A10_AUTHOR_INTEGRITY_{study}.md"
    _ghi_giu_ban_cu(md_path, artifact)
    _ghi_giu_ban_cu(out_dir / f"G9_RESPONSE_TEMPLATE_{study}.md", mau_phan_hoi)
    readiness_path = G9Q.write_readiness_template(
        out_dir,
        study,
        n_authors,
        target_journal,
    )
    n_lines = artifact.count("\n")
    print(f"  -> Lưu: {md_path} ({len(artifact)//1000} KB, {n_lines} dòng)")
    bam_nop_kem = dung_tep_nop_kem(out_dir, study, target_journal, readiness_path)
    cover_letter_path = out_dir / f"G9_COVER_LETTER_{study}.md"

    # ── Bước 4: Guardrail ──
    print("\n🛡️  Bước 4/6: Kiểm guardrail R1-R7...")
    gr = guardrail_check_g9(artifact)
    for msg in gr["warnings"]:
        print(f"  {msg}")
    for err in gr["errors"]:
        print(f"  {err}")
    guardrail_status = "✅ PASS" if gr["passed"] else f"⚠ {len(gr['errors'])} LỖI"
    print(f"  -> Guardrail: {guardrail_status}")

    # ── Bước 5: DOCX ──
    print("\n📄 Bước 5/6: Xuất DOCX...")
    docx_path = export_docx_g9(artifact, study, out_dir)
    if docx_path:
        print(f"  -> Lưu: {docx_path}")
    else:
        print("  -> Bỏ qua DOCX (python-docx chưa cài hoặc lỗi)")

    # ── Bước 6: Checkpoint ──
    print("\n📋 Bước 6/6: Ghi G9_checkpoint.json...")
    cp_path = write_g9_checkpoint(
        study=study,
        out_dir=out_dir,
        n_authors=n_authors,
        target_journal=target_journal,
        guardrail=gr,
        md_path=md_path,
        docx_path=docx_path,
        cps=cps,
        bam_nop_kem=bam_nop_kem,
    )
    print(f"  -> Lưu: {cp_path}")
    quality_report = G9Q.evaluate_study(
        study,
        out_dir,
        repo_root=_REPO_ROOT,
        write=True,
    )

    # ── Tóm tắt ──
    print(f"\n{'='*65}")
    print(f"  G9 DRAFT ĐÃ SINH — {study}")
    print(f"{'='*65}")
    print(f"\n  📁 Đầu ra: {out_dir}/")
    print(f"  📝 A10 Markdown: {md_path.name}")
    if docx_path:
        print(f"  📄 A10 DOCX:     {docx_path.name}")
    print(f"  📋 Checkpoint:   {cp_path.name}")
    print(f"  🧾 Readiness:    {readiness_path.name}")
    print(f"  ✉️  Cover letter: {cover_letter_path.name}")
    print(f"  🔎 Quality:      {quality_report['status']}")
    print("\n  8 PHẦN ĐÃ SINH:")
    print(f"  Phần 1 — ICMJE Tiêu chuẩn Tác giả ({n_authors} tác giả, 4 tiêu chí + CRediT 14 vai trò)")
    print(f"  Phần 2 — Khai báo COI Cuối ({n_authors} form + tuyên bố tập thể)")
    print("  Phần 3 — Data Availability Statement + chi tiết ICMJE cho clinical trial")
    print("  Phần 4 — AI Use Disclosure (ICMJE 01/2026)")
    print("  Phần 5 — Tuyên bố Liêm chính Nghiên cứu (5 điểm)")
    print(f"  Phần 6 — Thư gửi tạp chí, dựng từ bản gửi đi (tạp chí: {target_journal or '[CẦN]'})")
    print(f"  Phần 7 — Response-to-Reviewers Template (tệp riêng G9_RESPONSE_TEMPLATE_{study}.md — dùng sau khi nộp)")
    print("  Phần 8 — Tiêu chí Cổng G9 (Hard Gate)")
    print(f"\n  🛡️  Guardrail: {guardrail_status}")
    print(f"  📊 Checkpoints đọc được: {', '.join(sorted(cps.keys())) or '(không có)'}")
    print("\n  ⚠️  G9 STATUS: DRAFT — CHỜ KÝ TẤT CẢ TÁC GIẢ")
    print("  KHÔNG nộp bản thảo cho đến khi G9 PASSED.")
    print("\n  CÁC BƯỚC TỚI KHI KÝ G9:")
    print("  1. Mở file DOCX, điền TẤT CẢ [CẦN ...] (A10 + cover letter); đọc lại bảng kiểm "
          f"REPORTING_CHECKLIST_{study} (máy dựng từ bản gửi đi; tạp chí đòi số trang thì điền theo bản đã dàn trang)")
    print(f"  2. Tất cả {n_authors} tác giả ký ICMJE + COI (Phần 1-2)")
    print("  3. PI ký Tuyên bố Liêm chính (Phần 5)")
    print(f"  4. Hoàn tất {G9Q.READINESS_JSON} bằng evidence_ref không PII")
    print("  5. Rà similarity theo chính sách tạp chí/cơ sở và phán đoán con người")
    print(f"  6. Chạy: python tools/g9_quality_gate.py --study {study}")
    print("  7. Chỉ khi trạng thái READY, PI tự ký đúng G9_checkpoint.json")
    print("  8. Chạy lại quality gate; chỉ PASS_G9...LOCKED mới được chuyển G10")
    print("\n  Cần bác sĩ kiểm chứng.")
    print(f"{'='*65}\n")


if __name__ == "__main__":
    import moi_truong_venv as _MV  # bảo đảm Python đủ thư viện: thiếu ⇒ chạy lại bằng ~/.ebm-venv (18/11/2026)
    _MV.dam_bao_moi_truong(__file__)
    raise SystemExit(main())
