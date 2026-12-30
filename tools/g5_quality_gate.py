#!/usr/bin/env python3
"""Hợp đồng chất lượng G5 cho quản trị và khóa dữ liệu nghiên cứu.

G5 không được coi là đạt chỉ vì đã sinh CRF hoặc vì checkpoint chứa chữ
``LOCKED``. Cổng có năm trạng thái:

- ``BLOCKED``: lỗi liêm chính, provenance hoặc khóa dữ liệu.
- ``DRAFT_READY_NEEDS_REAL_DATA``: bộ công cụ đã sẵn sàng nhưng chưa có dữ liệu.
- ``DRAFT_LOCKED_NEEDS_HUMAN_REVIEW``: đã khoá kỹ thuật nhưng còn mục người phải rà (DMP còn ô trống ở mục sống,
  kế hoạch SDV chưa khai, SAP ký lại sau khi nạp dữ liệu chưa khai sửa đổi…) — approve_gate chỉ ký khi READY.
  (Thêm 04/10/2026 — soát từng cổng G5: trước đó REVIEW không ảnh hưởng trạng thái nên không chặn được gì.)
- ``READY_FOR_G5_APPROVAL``: dataset đã khóa kỹ thuật, chờ người có thẩm quyền ký.
- ``PASS_G5_DATA_LOCKED``: khóa kỹ thuật hợp lệ và approval ledger khớp hash.

Module chỉ đọc dữ liệu khử định danh và metadata kiểm toán; không lưu giá trị
người tham gia trong báo cáo chất lượng.
"""

from __future__ import annotations

import csv
import json
import re
import stat
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List, Mapping, Optional

import clean_research_dataset as CRD
import gate_contract as GC
import hien_chuong_dmc as DMC
import import_real_dataset as RDI
import pipeline_freshness as PF
import placeholder_contract as PC

STATUS_BLOCKED = "BLOCKED"
STATUS_DRAFT = "DRAFT_READY_NEEDS_REAL_DATA"
STATUS_DRAFT_REVIEW = "DRAFT_LOCKED_NEEDS_HUMAN_REVIEW"
STATUS_READY = "READY_FOR_G5_APPROVAL"
STATUS_LOCKED = "PASS_G5_DATA_LOCKED"
QUALITY_CONTRACT_VERSION = "G5-2026.3"  # 04/10/2026: khoá gắn DMP, giải quyết query, bản gỡ băng
# 08/12/2026 (bác sĩ duyệt nguyên văn «duyệt A» gói NTD-00 của audit/KHOA-CONG-G5_20261208.md): G5-2026.3 thêm
# G5-AUTO-15 giữ mù (ICH E6(R3) Phụ lục 1 §4.1.1/§4.1.4; ICH E9 §5.1) và G5-AUTO-16 thẩm định hệ thống thu thập dữ
# liệu trước khi dùng (ICH E6(R3) Phụ lục 1 §4.3.4). Manifest khoá G5-2026.2 cũ ⇒ lock_analysis_dataset chặn, đòi
# di trú + người rà lại (P-13: cổng khoá chỉ thay bằng phiên bản mới).
# VÁ 04/10/2026 (soát từng cổng, G5-07): hồ sơ vận hành phiên bản 2 — bằng chứng (evidence_ref/log_ref) bắt buộc, thêm
# rà soát audit trail và kế hoạch kiểm dữ liệu nguồn (SDV/spot-check, QĐ-10).
# 08/12/2026: hồ sơ vận hành phiên bản 3 — thêm system_validation (G5-AUTO-16) và blinding (G5-AUTO-15).
OPERATIONAL_SCHEMA_VERSION = "G5-OPS-2026.3"
# 08/12/2026 (G5-AUTO-15): mốc gỡ mù THEO KẾ HOẠCH ghi SAU khi khoá — tệp riêng, KHÔNG gắn băm vào khoá (hồ sơ vận
# hành đã đóng băng lúc khoá). Bộ chấm G5 đọc lại tệp này mỗi lần chấm (chốt khoá phân tích chấm G5 trực tiếp).
UNBLINDING_RECORD_JSON = "G5_UNBLINDING_RECORD.json"
# Mã chuỗi thiết kế có PHÂN BỔ can thiệp (ngẫu nhiên) — phải khai tường minh có làm mù hay không. Thiết kế khác
# không có danh sách phân bổ để gỡ mù ⇒ «không áp dụng» trừ khi hồ sơ khai applicable=true.
THIET_KE_PHAN_BO = frozenset({"rct"})
# VÁ 04/10/2026 (G5-08): bản gỡ băng/ghi âm của thiết kế định tính — dữ liệu thô nhạy PII nhất — vào manifest có băm.
TRANSCRIPT_MANIFEST_JSON = "TRANSCRIPT_manifest.json"
# VÁ 04/10/2026 (G5-04, QĐ-9): mã đóng query hợp lệ (kèm lý do, người đóng, thời điểm ISO).
MA_DONG_QUERY = frozenset({"da_sua", "xac_nhan_dung", "khong_ap_dung_co_ly_do"})

REPORT_JSON = "G5_QUALITY_REPORT.json"
REPORT_MD = "G5_QUALITY_REPORT.md"
OPERATIONAL_READINESS_JSON = "G5_OPERATIONAL_READINESS.json"

_LOCKED_STATUS = "LOCKED_FOR_ANALYSIS"
_INTAKE_READY_STATUS = "READY_FOR_CLEANING_NOT_LOCKED"
_CLEAN_READY_STATUS = "CLEAN_READY_FOR_LOCK"
_CLOSED_QUERY_STATUSES = {
    "closed",
    "resolved",
    "verified",
    "complete",
    "done",
    "dong",
    "da_dong",
}
_DIRECT_IDENTIFIER_TOKENS = {
    "name",
    "full_name",
    "patient_name",
    "phone",
    "email",
    "address",
    "dob",
    "date_of_birth",
    "cccd",
    "cmnd",
    "passport",
    "mrn",
    "medical_record_number",
    "patient_id",
    "ssn",
    "ho_ten",
    "ngay_sinh",
    "dia_chi",
    "so_dien_thoai",
}
_DIRECT_IDENTIFIER_COMPONENTS = {
    "phone",
    "email",
    "address",
    "dob",
    "cccd",
    "cmnd",
    "passport",
    "mrn",
    "ssn",
}
_REQUIRED_DMP_TOKENS = (
    "CẤU TRÚC CRF",
    "REDCAP DATA DICTIONARY",
    "LUẬT KIỂM TRA DỮ LIỆU",
    "AUDIT TRAIL",
    "KHỬ ĐỊNH DANH",
    "PHÂN QUYỀN",
    "SAO LƯU",
    "LƯU TRỮ",
    "KHÓA CƠ SỞ DỮ LIỆU",
    "CHIA SẺ DỮ LIỆU",
    "ICH E6(R3)",
)
# Nhãn THAM CHIẾU (chuẩn được viện dẫn) chỉ cần có mặt — không phải một MỤC có thân nội dung (G5-01).
_DMP_NHAN_THAM_CHIEU = frozenset({"ICH E6(R3)"})
_DMP_NHAN_KHOA = "KHÓA CƠ SỞ DỮ LIỆU"

STANDARDS_BASIS = (
    {
        # 15/12/2026: thi hành ở hien_chuong_dmc (DAMOCLES Study Group, Lancet 2005;365:711-22).
        "standard": "DAMOCLES 2005",
        "scope": "Sổ khuyến nghị của hội đồng giám sát dữ liệu trước khi khoá dữ liệu (G5-AUTO-17)",
        "pmid": "15721478",
        "doi": "10.1016/S0140-6736(05)17965-3",
    },
    {
        "standard": "ICH E6(R3), Principles and Annex 1",
        "scope": (
            "Data governance, metadata/audit trail, correction có lý do, "
            "finalisation trước phân tích, bảo mật và validation hệ thống"
        ),
        "url": (
            "https://www.ema.europa.eu/en/ich-e6-good-clinical-practice-"
            "scientific-guideline"
        ),
    },
    # 08/12/2026 (G5-2026.3, G5-AUTO-15): SAP hoàn tất trước khi gỡ mù, ghi hồ sơ chính thức thời điểm hoàn tất SAP và
    # thời điểm gỡ mù (ICH E9 §5.1; «blind review» định nghĩa ở §7.1).
    {
        "standard": "ICH E9 — Statistical Principles for Clinical Trials (1998), §5.1",
        "scope": "SAP hoàn tất trước khi gỡ mù; ghi thời điểm hoàn tất SAP và thời điểm gỡ mù (G5-AUTO-15)",
        "url": "https://www.ema.europa.eu/en/ich-e9-statistical-principles-clinical-trials-scientific-guideline",
    },
    {
        "standard": "FDA Electronic Systems, Electronic Records and Signatures (2024)",
        "scope": "Hồ sơ điện tử tin cậy, audit trail và chữ ký điện tử",
        "url": (
            "https://www.fda.gov/regulatory-information/search-fda-guidance-"
            "documents/electronic-systems-electronic-records-and-electronic-"
            "signatures-clinical-investigations-questions"
        ),
    },
    # 03/12/2026 (lớp quy chuẩn Q6): vết kiểm toán + sổ khoá (`vet_kiem_toan.py`, `so_khoa.py`) thi hành §11.10(e) và
    # Annex 11 §9 cho hồ sơ khoá — cổng khoá dữ liệu khai làm cơ sở để sổ quy chuẩn và cổng khớp hai chiều.
    {
        "standard": "21 CFR Part 11 — Electronic Records; Electronic Signatures",
        "scope": "Audit trail máy sinh, có dấu thời gian, không xoá dấu vết khi sửa hồ sơ điện tử (§11.10(e))",
        "url": "https://www.govinfo.gov/content/pkg/CFR-2024-title21-vol1/pdf/CFR-2024-title21-vol1-part11.pdf",
    },
    {
        "standard": "EU GMP Annex 11 — Computerised Systems",
        "scope": "Audit trail cho thay đổi dữ liệu trọng yếu của hệ thống máy tính (§9)",
        "url": "https://health.ec.europa.eu/system/files/2016-11/annex11_01-2011_en_0.pdf",
    },
    # 07/12/2026 (lớp quy chuẩn — yêu cầu bác sĩ «FAIR + ALCOA+ + GRADE (chuẩn dữ liệu và bằng chứng)», sổ yêu cầu
    # YC-19D): nguyên tắc NTC-G5-2 «Dữ liệu đạt ALCOA+» viện dẫn ALCOA+; nguồn chính thức cho thử nghiệm lâm sàng là
    # hướng dẫn GCP IWG của EMA, mục 4.5 «ALCOA++ principles» (10 thuộc tính). Phạm vi chỉ ghi điều máy THI HÀNH.
    {
        "standard": "ALCOA++ — EMA Guideline on computerised systems and electronic data in clinical trials "
                    "(EMA/INS/GCP/112288/2023, mục 4.5)",
        "scope": "NTC-G5-2: Original/Enduring — bản thô khử định danh có checksum, chỉ đọc (G5-AUTO-06); Traceable — "
                 "làm sạch có provenance + checksum (G5-AUTO-07); Accurate/Complete — mọi query đóng, băm khớp "
                 "(G5-AUTO-08); Consistent/Available — manifest khoá liên kết toàn bộ hồ sơ, dataset chỉ đọc "
                 "(G5-AUTO-09). Attributable/Contemporaneous/Legible thi hành ở khâu nhập liệu cục bộ "
                 "(nhap_lieu_cuc_bo.py — người ghi, thời điểm có múi giờ, UTF-8), không phải ở cổng này.",
        "url": "https://www.ema.europa.eu/en/documents/regulatory-procedural-guideline/guideline-computerised-systems-and-electronic-data-clinical-trials_en.pdf",
    },
    {
        "standard": "CDISC CDASH",
        "scope": "Metadata và cấu trúc biến thu thập dữ liệu lâm sàng",
        "url": "https://www.cdisc.org/standards/foundational/cdash",
    },
    {
        "standard": "NIH Data Management and Sharing Policy / 2026 format",
        "scope": "Quản lý, bảo tồn, quyền riêng tư, repository và giám sát chia sẻ",
        "url": (
            "https://www.grants.nih.gov/policy-and-compliance/policy-topics/"
            "sharing-policies/dms/writing-dms-plan"
        ),
    },
    {
        "standard": "FAIR Guiding Principles",
        "scope": "Dữ liệu và metadata tìm được, truy cập được, liên thông và tái sử dụng",
        "pmid": "26978244",
        "doi": "10.1038/sdata.2016.18",
    },
    {
        "standard": "WMA Declaration of Helsinki 2024",
        "scope": "NTC-G5-1: dữ liệu thật của người tham gia — đồng thuận và bảo mật",
        "url": "https://www.wma.net/policies-post/wma-declaration-of-helsinki/",
    },
    {
        "standard": "ICH E9 — Statistical Principles for Clinical Trials (1998)",
        "scope": "NTC-G5-1: khoá dữ liệu trước khi phân tích",
        "url": "https://www.ema.europa.eu/en/scientific-guidelines/ich-e9-statistical-principles-clinical-trials",
    },
    {
        "standard": "SPIRIT 2025",
        "scope": "NTC-G5-3: kế hoạch quản lý dữ liệu trong đề cương",
        "pmid": "40294953",
        "doi": "10.1136/bmj-2024-081477",
    },
    {
        "standard": "Luật 91/2025/QH15 và Nghị định 356/2025/NĐ-CP",
        "scope": "NTC-G5-4: bảo vệ dữ liệu cá nhân, khử định danh",
        "url": "https://vanban.chinhphu.vn/?classid=1&docid=214590&pageid=27160&typegroup=",
    },
    # 22/12/2026 — đọc từ bản gốc (`can_cu_dao_duc.NOI_DUNG_THEO_ND_330`)
    {
        "standard": "Nghị định 330/2026/NĐ-CP",
        "scope": "Hành vi về lưu trữ, khử nhận dạng, tái nhận dạng dữ liệu cá nhân bị xử phạt",
        "url": "https://vanban.chinhphu.vn/?pageid=27160&docid=219266",
    },
    {
        # chỉ áp cho hành vi KHÔNG thuộc Nghị định 330 (Điều 1 khoản 2): tính trung thực của dữ liệu và nhật ký
        "standard": "Nghị định 363/2026/NĐ-CP",
        "scope": "Hành vi về thu thập, truy cập, chia sẻ, bàn giao và huỷ dữ liệu bị xử phạt — Nghị định "
                 "363/2026/NĐ-CP, Điều 1 khoản 2; Điều 8 khoản 1 điểm a–c; khoản 2 điểm a–c; Điều 11 khoản 1 điểm b; "
                 "Điều 12 khoản 1 điểm a–c; khoản 2 điểm b–d; Điều 13 khoản 1 điểm b; Điều 21 khoản 1 điểm a, c; "
                 "khoản 2 điểm c",
        "url": "https://congbao.chinhphu.vn/van-ban/nghi-dinh-so-363-2026-nd-cp-470550.htm",
    },
    # 23/12/2026 — nghĩa vụ gốc mà Nghị định 363 xử phạt; chỉ khai cơ sở chuẩn, không thêm tiêu chí cổng
    {
        "standard": "Luật Dữ liệu số 60/2024/QH15",
        "scope": "Dữ liệu chính xác, toàn vẹn; không giả mạo, cố ý làm sai lệch; lưu trữ, truy cập đúng mục đích; chia "
                 "sẻ theo thoả thuận — Luật Dữ liệu số 60/2024/QH15, Điều 5 khoản 3; Điều 10 khoản 3, 4; Điều 14 "
                 "khoản 2; Điều 16 khoản 1; Điều 17 khoản 1; Điều 27 khoản 1, 3",
        "url": "https://congbao.chinhphu.vn/van-ban/van-ban-hop-nhat-so-42-vbhn-vpqh-469127.htm",
    },
    {
        "standard": "Luật An ninh dữ liệu số 39/2026/QH16 (sửa đổi Luật Dữ liệu số 60/2024/QH15)",
        "scope": "Từ 01/07/2027: bảo vệ dữ liệu theo cấp độ rủi ro; tập dữ liệu hỗn hợp theo cấp cao nhất nếu không "
                 "phân vùng — Luật An ninh dữ liệu số 39/2026/QH16, Điều 9 khoản 1, 2",
        "url": "https://vanban.chinhphu.vn/?pageid=27160&docid=220652",
    },
    {
        "standard": "Nghị định 165/2025/NĐ-CP",
        "scope": "Thời hạn lưu trữ do chủ sở hữu quy định, truy cập trong phạm vi quyền, xoá và huỷ có hồ sơ; dữ liệu "
                 "cốt lõi, quan trọng: đánh giá trước khi thu thập, truy xuất nguồn gốc — Nghị định 165/2025/NĐ-CP, "
                 "Điều 5 khoản 1; Điều 6 khoản 3 điểm b; Điều 13 khoản 1 điểm b; Điều 17 khoản 2 điểm a, b; khoản 7",
        "url": "https://vanban.chinhphu.vn/?pageid=27160&docid=214331",
    },
    {
        "standard": "Quyết định 20/2025/QĐ-TTg (danh mục dữ liệu quan trọng, dữ liệu cốt lõi)",
        "scope": "Tập dữ liệu có thuộc danh mục hay không quyết định mức bảo vệ khi thu thập, lưu trữ, bàn giao",
        "url": "https://vanban.chinhphu.vn/?pageid=27160&docid=214354",
    },
    {
        "standard": "Thông tư 230/2026/TT-BQP (dữ liệu cá nhân thuộc phạm vi quản lý của Bộ Quốc phòng)",
        "scope": "Đề tài tại đơn vị quân đội, từ 01/02/2027: chỉnh sửa trong 05 ngày làm việc, giám sát khử nhận dạng, "
                 "báo vi phạm trong 48 giờ, kiểm tra ít nhất mỗi năm một lần, dùng cho trí tuệ nhân tạo phải có quyết "
                 "định — Thông tư 230/2026/TT-BQP, Điều 7 khoản 2; Điều 8 khoản 4; Điều 12 khoản 1; Điều 13 khoản 3; "
                 "Điều 14 khoản 3; Điều 27 khoản 2",
        "url": "https://bqp.vn/wcm/connect/af12e6c3-c0c4-42b1-9c11-0571e0ba80b9/TT230.2026BQP.pdf?MOD=AJPERES",
    },
)


def _criterion(
    criterion_id: str,
    label: str,
    status: str,
    evidence: str,
    action: str,
) -> Dict[str, str]:
    return {
        "id": criterion_id,
        "label": label,
        "status": status,
        "evidence": evidence,
        "action": action,
    }


def _read_json(path: Path) -> Dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return {}
    return value if isinstance(value, dict) else {}


def _sha256(path: Path) -> Optional[str]:
    try:
        return RDI._sha256_file(path)
    except OSError:
        return None


def _guardrail_ok(checkpoint: Mapping[str, Any]) -> bool:
    guardrail = checkpoint.get("guardrail")
    if isinstance(guardrail, Mapping):
        return guardrail.get("passed") is True
    text = str(guardrail or "").strip().upper()
    return "PASS" in text and not any(
        token in text for token in ("FAIL", "LỖI", "ERROR", "BLOCK")
    )


def _status_is_locked(value: Any) -> bool:
    # SỬA 2026-07-30 (audit toàn diện G0-G10, G5-F5 — LOW): regex cũ chỉ
    # nhận đúng dấu ("CHƯA"/"KHÔNG"), lệch với bản ở run_g5_auto.py (chấp
    # nhận cả không dấu "CHUA"/"KHONG"). Đồng bộ để 3 hàm cùng tên
    # _status_is_locked() không kết luận khác nhau về cùng một chuỗi.
    text = str(value or "").strip().upper()
    if re.search(r"(UN|CH[ƯU]A|KH[ÔO]NG|NOT)\s*LOCKED", text):
        return False
    return bool(re.match(r"^LOCKED\b", text))


def _safe_child(base: Path, value: Any) -> Optional[Path]:
    if not str(value or "").strip():
        return None
    candidate = Path(str(value))
    if not candidate.is_absolute():
        candidate = base / candidate
    try:
        resolved = candidate.resolve()
        resolved.relative_to(base.resolve())
    except (OSError, RuntimeError, ValueError):
        return None
    return resolved


def _normalise_key(value: Any) -> str:
    return RDI._normalize_header(str(value or ""))


def _la_ten_bien_dinh_danh(name: Any) -> bool:
    """Tên biến là định danh trực tiếp — HỢP NHẤT danh sách của G5 với PII_HEADER_EXACT/CONTAINS của bước nạp
    (import_real_dataset).

    VÁ 04/10/2026 (soát từng cổng, G5-06): danh sách cũ của G5 hẹp hơn bước nạp (thiếu ma_benh_an, sdt, ten_benh_nhan,
    hoten, ma_bn, initials…) ⇒ dictionary khai biến định danh vẫn PASS rồi mới bị chặn ở intake. Không dùng luật TOKEN
    «name»/«ten» của bước nạp: «drug_name» (tên thuốc) không phải định danh người (đã có test chống báo nhầm)."""
    norm = _normalise_key(name)
    if norm in _DIRECT_IDENTIFIER_TOKENS or set(norm.split("_")) & _DIRECT_IDENTIFIER_COMPONENTS:
        return True
    # 15/11/2026: «bhyt»/«co_bhyt» là biến tình trạng; chỉ SỐ/MÃ thẻ BHYT là định danh (luật chung với cổng nạp).
    return (norm in RDI.PII_HEADER_EXACT or any(tok in norm for tok in RDI.PII_HEADER_CONTAINS)
            or RDI.la_ten_bhyt_dinh_danh(norm))


def _bien_bat_buoc_vang(required_names: List[str], header: List[str]) -> List[str]:
    """Biến Required=y của dictionary KHÔNG có mặt trong header bộ dữ liệu (G5-AUTO-07b).

    17/11/2026 (giả lập dữ liệu trên khung BTM): câu chọn nhiều BẮT BUỘC xuất thành `<biến>___<mã>`, không bao giờ có
    cột tên gốc ⇒ bản cũ chặn G5-AUTO-07b mãi với mọi checkbox Required=y (BTM có 5 câu như vậy). Có ít nhất một cột
    con ⇒ biến có mặt. So tên THÔ: `_normalise_key` có thể gộp «___»."""
    ten_cot = {_normalise_key(c) for c in header}
    con_checkbox = {str(c).strip().casefold().split("___", 1)[0] for c in header if "___" in str(c)}
    return [n for n in required_names
            if _normalise_key(n) not in ten_cot and str(n).strip().casefold() not in con_checkbox]


def _read_redcap_dictionary(path: Path) -> Dict[str, Any]:
    """Đọc data dictionary CSV thật và trả kiểm tra cấu trúc không chứa dữ liệu."""
    if not path.exists():
        return {"rows": 0, "names": [], "issues": ["missing_dictionary"]}
    try:
        with path.open("r", encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle)
            rows = list(reader)
    except (OSError, UnicodeDecodeError, csv.Error):
        return {"rows": 0, "names": [], "issues": ["unreadable_dictionary"]}

    headers = {_normalise_key(name): name for name in (reader.fieldnames or [])}
    required_headers = {
        "variable_field_name",
        "form_name",
        "field_type",
        "field_label",
        "identifier?",
    }
    missing_headers = sorted(required_headers - set(headers))
    name_header = next(
        (
            headers[key]
            for key in ("variable_field_name", "variable_name", "field_name", "variable")
            if key in headers
        ),
        None,
    )
    issues: list[str] = []
    if missing_headers:
        issues.append(f"missing_core_headers:{missing_headers}")
    if not name_header:
        issues.append("missing_variable_field_name_header")
        return {"rows": len(rows), "names": [], "issues": issues}

    names = [str(row.get(name_header) or "").strip() for row in rows]
    empty = [idx + 2 for idx, name in enumerate(names) if not name]
    duplicates = sorted({name for name in names if name and names.count(name) > 1})
    # 17/11/2026 (giả lập chân thực, RCT): trường PHÂN LOẠI có mã (yesno/radio/dropdown/checkbox — vd «tc_dien_thoai»
    # = «có điện thoại nhận tin nhắn — Có/Không») không phải biến định danh theo tên — cùng quy tắc cổng nạp
    # (`import_real_dataset.cot_phan_loai_tu_dien`); giá trị ô vẫn được quét PII khi nạp/làm sạch/khoá.
    _loai_h = headers.get("field_type")
    phan_loai = {str(row.get(name_header) or "").strip() for row in rows
                 if _loai_h and str(row.get(_loai_h) or "").strip().casefold()
                 in {"yesno", "truefalse", "radio", "dropdown", "checkbox"}}
    pii_names = sorted({name for name in names if name and name not in phan_loai and _la_ten_bien_dinh_danh(name)})
    required_header = headers.get("required_field?")
    # 16/11/2026: trường TÍNH TOÁN («calc») tính SAU khi khoá (bien_phai_sinh → G6) — không thuộc «biến bắt buộc phải có
    # trong bộ dữ liệu khoá» (cùng quy tắc bộ làm sạch); giả lập đề tài chẩn đoán bị chặn G5-AUTO-07b vì thiếu FIB-4.
    loai_header = headers.get("field_type")
    required_names = [
        str(row.get(name_header) or "").strip()
        for row in rows
        if required_header and str(row.get(required_header) or "").strip().casefold() in {"1", "true", "y", "yes"}
        and str(row.get(name_header) or "").strip()
        and not (loai_header and str(row.get(loai_header) or "").strip().casefold() == "calc")
    ]
    identifier_header = headers.get("identifier?")
    flagged_identifiers = [
        idx + 2
        for idx, row in enumerate(rows)
        if identifier_header
        and str(row.get(identifier_header) or "").strip().casefold()
        in {"1", "true", "y", "yes"}
    ]
    if empty:
        issues.append(f"empty_variable_name_rows:{empty[:10]}")
    if duplicates:
        issues.append(f"duplicate_variable_names:{duplicates[:10]}")
    if pii_names:
        issues.append(f"direct_identifier_fields:{pii_names[:10]}")
    if flagged_identifiers:
        issues.append(f"redcap_identifier_rows:{flagged_identifiers[:10]}")
    if not names:
        issues.append("empty_dictionary")
    # VÁ 16/10/2026 (diễn tập C1a, F6): cột XUẤT của trường checkbox REDCap là `<biến>___<mã>` — tính là có khai.
    type_header = headers.get("field_type")
    choice_header = headers.get("choices,_calculations,_or_slider_labels")
    export_names = list(names)
    for row in rows:
        ten = str(row.get(name_header) or "").strip()
        if ten and type_header and str(row.get(type_header) or "").strip().casefold() == "checkbox" and choice_header:
            for lua in str(row.get(choice_header) or "").split("|"):
                ma = lua.split(",", 1)[0].strip()
                if re.fullmatch(r"[A-Za-z0-9_-]+", ma):
                    export_names.append(f"{ten}___{ma}")
    # 22/12/2026 (diễn tập form lặp BTM): bộ dữ liệu khoá là bảng RỘNG sau xoay ⇒ cột ảo của biểu mẫu lặp là «có khai»,
    # trường gốc dạng dài không đòi có mặt — cùng một cách mở rộng với bộ làm sạch và bộ khoá.
    if (Path(path).parent / CRD.TEP_NHOM_LAP).is_file():
        luat = CRD._load_dictionary(Path(path))
        if luat.get("blocker"):
            issues.append(str(luat["blocker"]))
        chi_dai = {r["name"] for r in luat["variables"] if r.get("chi_dang_dai")}
        ao = [r for r in luat["variables"] if r.get("o_lap")]
        export_names += [r["name"] for r in ao]
        required_names = [n for n in required_names if n not in chi_dai] + [r["name"] for r in ao if r.get("required")]
    return {
        "rows": len(rows),
        "names": names,
        "export_names": export_names,
        "required_names": required_names,
        "issues": issues,
        "headers": list(reader.fieldnames or []),
    }


def _query_log_report(path: Optional[Path]) -> Dict[str, Any]:
    if path is None or not path.exists():
        return {"rows": 0, "open": 0, "issues": ["missing_query_log"]}
    try:
        with path.open("r", encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle)
            rows = list(reader)
    except (OSError, UnicodeDecodeError, csv.Error):
        return {"rows": 0, "open": 0, "issues": ["unreadable_query_log"]}
    fields = {_normalise_key(name): name for name in (reader.fieldnames or [])}
    status_header = fields.get("status") or fields.get("trang_thai")
    issues: list[str] = []
    if not status_header:
        issues.append("missing_query_status_column")
        return {"rows": len(rows), "open": len(rows), "issues": issues}
    unresolved = [
        idx + 2
        for idx, row in enumerate(rows)
        if _normalise_key(row.get(status_header)) not in _CLOSED_QUERY_STATUSES
    ]
    if unresolved:
        issues.append(f"query_not_closed_rows:{unresolved[:20]}")
    return {"rows": len(rows), "open": len(unresolved), "issues": issues}


def _khop_bam(a: Any, b: Any) -> str:
    """Chữ cho BẰNG CHỨNG so băm: «chưa có» khi CẢ HAI vế trống (VÁ 08/12/2026, khoá hệ G5 — bản cũ in
    ``hash_match=True`` vì None == None, dễ đọc nhầm là đã khớp). Chỉ để hiển thị; phán quyết vẫn ở biểu thức gốc."""
    if not a and not b:
        return "chưa có"
    return str(bool(a) and a == b)


def _readonly(path: Optional[Path]) -> bool:
    if path is None or not path.exists():
        return False
    try:
        return not bool(path.stat().st_mode & stat.S_IWUSR)
    except OSError:
        return False


def _ngay_hop_le(value: Any) -> Optional[str]:
    """None nếu `value` là ngày/giờ ISO không ở tương lai; ngược lại trả mã lỗi ngắn ("invalid"/"future")."""
    text = str(value or "").strip()
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return "invalid"
    # Ngày lịch không kèm múi giờ do người duyệt gõ theo NGÀY ĐỊA PHƯƠNG (cùng quy ước lock_date) — so với UTC sẽ báo
    # sai «future_» với múi giờ trước UTC (VD UTC+7) suốt khoảng nửa đêm tới rạng sáng giờ địa phương.
    if parsed.date() > datetime.now().date():
        return "future"
    return None


def evaluate_operational_readiness(path: Path) -> Dict[str, Any]:
    """Kiểm hồ sơ vận hành G5 mà không đọc dữ liệu người tham gia.

    VÁ 04/10/2026 (soát từng cổng, G5-07 — hồ sơ ``G5-OPS-2026.2``): (a) evidence_ref của rà quyền truy cập/thử phục hồi
    và log_ref của sai lệch đề cương BẮT BUỘC có nội dung thật — bản cũ để chuỗi rỗng vẫn valid=True; (b) thêm
    ``audit_trail_review`` {completed, reviewed_at, evidence_ref} — checklist khoá CSDL của chính DMP đòi «Audit trail
    REDCap đầy đủ» mà không tiêu chí nào kiểm; (c) ``source_data_verification`` {method, fraction_or_n, completed,
    evidence_ref} HOẶC {not_applicable_reason} — QĐ-10: thiếu ⇒ cảnh báo (REVIEW ở G5-AUTO-04b), không phải lỗi cứng.
    Trả thêm ``canh_bao`` (mục chỉ REVIEW)."""
    payload = _read_json(path)
    issues: list[str] = []
    canh_bao: list[str] = []
    if not payload:
        # VÁ 08/12/2026 (khoá hệ G5): thiếu hồ sơ thì SDV cũng CHƯA khai — bản cũ trả canh_bao rỗng nên G5-AUTO-04b báo
        # PASS «source_data_verification đã khai» khi tệp không tồn tại (xanh giả, thấy ở BTM 08/12). Chưa đo ≠ đạt.
        return {"valid": False, "issues": ["missing_or_invalid_record"],
                "canh_bao": [f"sdv_chua_khai: chưa có {path.name} hợp lệ để đọc source_data_verification"],
                "sha256": None}
    if payload.get("schema_version") != OPERATIONAL_SCHEMA_VERSION:
        issues.append(f"schema_version_khong_phai_{OPERATIONAL_SCHEMA_VERSION}")
    if payload.get("status") != "VERIFIED":
        issues.append("status_not_verified")

    def _muc(ten: str) -> Mapping[str, Any]:
        value = payload.get(ten)
        return value if isinstance(value, Mapping) else {}

    access = _muc("access_control_review")
    if not (access.get("completed") is True and access.get("least_privilege_confirmed") is True):
        issues.append("access_control_not_verified")
    backup = _muc("backup_restore_test")
    if not (
        backup.get("completed") is True
        and backup.get("restore_verified") is True
        and backup.get("checksum_verified") is True
    ):
        issues.append("backup_restore_not_verified")
    retention = _muc("retention_plan")
    if not (retention.get("confirmed") is True and PC.co_noi_dung_that(retention.get("retention_rule"))):
        issues.append("retention_plan_not_confirmed")
    deviations = _muc("protocol_deviations")
    try:
        open_count = int(deviations.get("open_count"))
    except (TypeError, ValueError):
        open_count = -1
    if not (deviations.get("reconciled") is True and open_count == 0):
        issues.append("protocol_deviations_not_reconciled")
    audit = _muc("audit_trail_review")
    if audit.get("completed") is not True:
        issues.append("audit_trail_not_reviewed")
    for ten, section in (("access_control_review.evidence_ref", access.get("evidence_ref")),
                         ("backup_restore_test.evidence_ref", backup.get("evidence_ref")),
                         ("protocol_deviations.log_ref", deviations.get("log_ref")),
                         ("audit_trail_review.evidence_ref", audit.get("evidence_ref"))):
        if not PC.co_noi_dung_that(section):
            issues.append(f"thieu_bang_chung:{ten}")
    reviewer_role = str(payload.get("reviewer_role") or "")
    if not GC.reviewer_role_satisfies_gate("G5", reviewer_role):
        issues.append("invalid_reviewer_role")
    if not PC.co_noi_dung_that(payload.get("reviewer_ref")):
        issues.append("missing_reviewer_ref")
    for field, section in (("reviewed_at", access), ("tested_at", backup), ("audit_reviewed_at", audit)):
        loi = _ngay_hop_le(section.get("reviewed_at" if field == "audit_reviewed_at" else field))
        if loi:
            issues.append(f"{loi}_{field}")
    sdv = _muc("source_data_verification")
    if PC.co_noi_dung_that(sdv.get("not_applicable_reason")):
        pass  # khai «không áp dụng» kèm lý do là câu trả lời hợp lệ (QĐ-10)
    elif not (
        sdv.get("completed") is True
        and PC.co_noi_dung_that(sdv.get("method"))
        and PC.co_noi_dung_that(sdv.get("fraction_or_n"))
        and PC.co_noi_dung_that(sdv.get("evidence_ref"))
    ):
        canh_bao.append("sdv_chua_khai_hoac_chua_xong: khai source_data_verification {method, fraction_or_n, "
                        "completed, "
                        "evidence_ref} hoặc not_applicable_reason")
    try:
        raw_text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        raw_text = ""
    if PC.co_o_trong(raw_text):
        issues.append("unresolved_placeholder")
    return {
        "valid": not issues,
        "issues": issues,
        "canh_bao": canh_bao,
        "sha256": _sha256(path),
        "reviewer_group": GC.role_group_for(reviewer_role),
    }


_NGUONG_NOI_DUNG_THAT_SAU_NHAN = 20  # ký tự, sau khi đã bỏ mọi placeholder


_RE_TIEU_DE = re.compile(r"^\s*#{1,6}\s+(.*)$")
_RE_NHAN_DAM = re.compile(r"^\s*[-*]\s+\*\*([^*\n]+)\*\*")


def _phan_nhan_cua_dong(line: str) -> Optional[str]:
    """Phần NHÃN của một dòng cấu trúc: cả tiêu đề, hoặc chỉ phần in đậm đầu gạch đầu dòng — None nếu là câu văn."""
    m = _RE_TIEU_DE.match(line)
    if m:
        return m.group(1)
    m = _RE_NHAN_DAM.match(line)
    return m.group(1) if m else None


def _dmp_neo_nhan(dmp_text: str, tokens: Iterable[str]) -> Dict[str, int]:
    """{nhãn: chỉ số DÒNG cấu trúc đầu tiên chứa nhãn} — dòng cấu trúc = tiêu đề Markdown («# …») hoặc gạch đầu dòng
    in đậm («- **Nhãn:** …»). Nhãn THAM CHIẾU (ICH E6(R3)) không có neo.

    VÁ 04/10/2026 (soát từng cổng, G5-01): bản cũ dùng ``find()`` lấy lần xuất hiện ĐẦU TIÊN ở BẤT KỲ đâu — «KHỬ ĐỊNH
    DANH» khớp câu cảnh báo bảo mật đầu tệp, «ICH E6(R3)» khớp dòng tham chiếu, nên văn mẫu bộ sinh (≥ 20 ký tự sau mỗi
    lần xuất hiện) luôn PASS kể cả DMP nháp còn 20 ô [CẦN]. Nay chỉ neo ở dòng cấu trúc."""
    lines = dmp_text.splitlines()
    neo: Dict[str, int] = {}
    for tok in tokens:
        if tok in _DMP_NHAN_THAM_CHIEU:
            continue
        for i, line in enumerate(lines):
            nhan = _phan_nhan_cua_dong(line)
            if nhan is not None and tok.casefold() in nhan.casefold():
                neo[tok] = i
                break
    return neo


def _bo_o_trong(text: str) -> str:
    """Bỏ mọi ô trống dạng ngoặc mà hợp đồng chung nhận ra («[CẦN…]», «[REQUIRE_HUMAN…]», «[TBD]»…)."""
    return re.sub(r"\[[^\]\n]*\]", lambda m: "" if PC.co_o_trong(m.group(0), PC.TAT_CA_HO) else m.group(0), text)


def _dmp_noi_dung_thieu_duoi_nhan(dmp_text: str, tokens: Iterable[str]) -> list:
    """Nhãn (không kể nhãn tham chiếu) mà thân mục RỖNG/chỉ ô trống, hoặc KHÔNG có dòng cấu trúc riêng.

    Thân mục = phần dòng neo sau nhãn + các dòng tới neo kế tiếp (theo vị trí thật trong văn bản). Nhãn chỉ xuất hiện
    trong câu văn (không có tiêu đề/gạch đầu dòng riêng) bị coi là THIẾU MỤC (G5-01). Khuôn BH97: phân biệt «thiếu nhãn»
    (missing_dmp, xử lý riêng) với «có nhãn nhưng thân mục trống rỗng»."""
    tokens = [t for t in tokens if t not in _DMP_NHAN_THAM_CHIEU]
    lines = dmp_text.splitlines()
    neo = _dmp_neo_nhan(dmp_text, tokens)
    thieu = [tok for tok in tokens if tok.casefold() in dmp_text.casefold() and tok not in neo]
    thu_tu = sorted(neo.items(), key=lambda kv: kv[1])
    for i, (tok, idx) in enumerate(thu_tu):
        dong_neo = lines[idx]
        sau_nhan = dong_neo[dong_neo.casefold().index(tok.casefold()) + len(tok):]
        ket_thuc = thu_tu[i + 1][1] if i + 1 < len(thu_tu) else len(lines)
        than_muc = "\n".join([sau_nhan, *lines[idx + 1:ket_thuc]])
        that = re.sub(r"[*#|\-\s:()]+", " ", _bo_o_trong(than_muc)).strip()
        if len(that) < _NGUONG_NOI_DUNG_THAT_SAU_NHAN:
            thieu.append(tok)
    return thieu


def _dmp_khoi_khoa(dmp_text: str) -> str:
    """Thân mục KHOÁ CƠ SỞ DỮ LIỆU: từ dòng neo tới tiêu đề cùng cấp hoặc cao hơn kế tiếp."""
    lines = dmp_text.splitlines()
    idx = _dmp_neo_nhan(dmp_text, (_DMP_NHAN_KHOA,)).get(_DMP_NHAN_KHOA)
    if idx is None:
        return ""
    m = re.match(r"^\s*(#{1,6})\s", lines[idx])
    cap = len(m.group(1)) if m else 6
    ket_thuc = len(lines)
    for j in range(idx + 1, len(lines)):
        m2 = re.match(r"^\s*(#{1,6})\s", lines[j])
        if m2 and len(m2.group(1)) <= cap:
            ket_thuc = j
            break
    return "\n".join(lines[idx:ket_thuc])


def dmp_chua_hoan_tat_khi_khoa(dmp_text: str) -> list:
    """Lý do DMP CHƯA được hoàn tất cho thời điểm khoá dữ liệu (rỗng = đã hoàn tất).

    VÁ 04/10/2026 (soát từng cổng, G5-01): G5 từng tới PASS_G5_DATA_LOCKED khi DMP vẫn «Trạng thái: DRAFT» và checklist
    khoá còn «Ngày khóa DB: [CẦN]», «Người khóa DB (chữ ký): [CẦN]». Khi đã có dữ liệu khoá: tiêu đề/dòng trạng thái còn
    DRAFT, mục khoá CSDL còn ô trống hoặc ô tick chưa đánh dấu ⇒ BLOCK (lock_analysis_dataset cũng từ chối khoá)."""
    ly_do: list = []
    for line in dmp_text.splitlines()[:15]:
        if (line.startswith("# ") or re.search(r"\*\*Trạng thái:\*\*", line)) and re.search(r"\bDRAFT\b", line):
            ly_do.append(f"DMP còn nhãn bản nháp: {line.strip()[:90]!r}")
            break
    khoi = _dmp_khoi_khoa(dmp_text)
    if not khoi:
        ly_do.append("DMP không có mục KHÓA CƠ SỞ DỮ LIỆU (checklist khoá) có tiêu đề riêng")
        return ly_do
    o_trong = PC.dong_con_trong(khoi, PC.TAT_CA_HO)
    if o_trong:
        ly_do.append("mục KHÓA CƠ SỞ DỮ LIỆU còn ô trống: " + " | ".join(o_trong[:3]))
    chua_tick = [ln.strip() for ln in khoi.splitlines() if re.match(r"^\s*[-*]\s+\[\s\]", ln)]
    if chua_tick:
        ly_do.append(f"checklist khoá còn {len(chua_tick)} mục chưa đánh dấu: " + " | ".join(chua_tick[:2]))
    return ly_do


# Nhãn NGƯỜI LÀM ở đầu một việc của danh sách DMP: «- [x] **[CẦN BÁC SĨ + ĐỘI NC]** Thu thập dữ liệu thật…».
_VIEC_DA_DANH_DAU_RE = re.compile(r"^(\s*[-*]\s+\[[xX]\]\s+)\*\*\[CẦN BÁC SĨ[^\]\n]*\]\*\*(?=\s+\S)", re.M)


def dmp_o_trong_muc_song(dmp_text: str) -> list:
    """Dòng còn ô trống NGOÀI mục khoá CSDL (mục «sống» — lưu đồ N, ngưỡng thiếu…) — chỉ REVIEW sau khi khoá.

    22/12/2026 (diễn tập G5 đúng bộ biến C1a/BTM): việc trong danh sách ĐÃ ĐÁNH DẤU XONG thì nhãn «[CẦN BÁC SĨ]» đứng
    đầu dòng là tên người làm, không phải ô trống — bản cũ vẫn đếm nên G5 không bao giờ tới lượt ký dù mọi việc đã xong.
    Ô trống nằm trong phần chữ của việc đó, và việc CHƯA đánh dấu, vẫn bị đếm."""
    khoi = _dmp_khoi_khoa(dmp_text)
    phan_con_lai = dmp_text.replace(khoi, "") if khoi else dmp_text
    return PC.dong_con_trong(_VIEC_DA_DANH_DAU_RE.sub(r"\1", phan_con_lai))


def dmp_lech_tu_dien(dmp_text: str, dictionary_path: Path) -> list:
    """Bảng luật kiểm tra của DMP lệch từ điển đang dùng — [] ⇒ khớp, hoặc DMP không có bảng luật để so.

    22/12/2026 (C1a): từ điển lên 76 biến (thêm «được hẹn giờ», «diện ưu tiên», ba biến thời gian chờ) mà DMP lập ngày
    22/11 còn 71 biến; không phép kiểm nào thấy vì G5-AUTO-03 chỉ hỏi đủ mục. So đúng bảng mà bộ sinh dựng từ từ điển:
    biến thiếu/thừa, bắt buộc, điều kiện hiện."""
    khoi = re.search(r"^## [^\n]*LUẬT KIỂM TRA DỮ LIỆU.*?(?=^## |\Z)", dmp_text or "", re.M | re.S)
    dong = re.finditer(r"^\| `(\w+)` \|[^\n]*", khoi.group(0) if khoi else "", re.M)
    trong_dmp = {m.group(1): m.group(0) for m in dong}
    if not trong_dmp or not Path(dictionary_path).is_file():
        return []
    import run_g5_auto as RG5  # noqa: PLC0415 — run_g5_auto nạp module này lúc khởi động

    cot = ("Variable / Field Name", "Form Name", "Section Header", "Field Type", "Field Label",
           "Choices, Calculations, OR Slider Labels", "Field Note", "Text Validation Type OR Show Slider Number",
           "Text Validation Min", "Text Validation Max", "Required Field?", "Branching Logic (Show field only if...)")
    try:
        with Path(dictionary_path).open("r", encoding="utf-8-sig", newline="") as handle:
            hang = [tuple(str(r.get(c) or "").strip() for c in cot) for r in csv.DictReader(handle)]
    except (OSError, UnicodeDecodeError, csv.Error):
        return []
    luat = {r[0]: r for r in RG5.bang_luat_kiem_tra([h for h in hang if h[0]])[0]}
    loi = []
    if thieu := [v for v in luat if v not in trong_dmp]:
        loi.append("DMP thiếu luật cho biến có trong từ điển: " + ", ".join(thieu[:8]))
    ten = {h[0] for h in hang}
    if thua := [v for v in trong_dmp if v not in ten]:
        loi.append("DMP còn luật cho biến không có trong từ điển: " + ", ".join(thua[:8]))
    dk = {h[0]: h[11].replace("|", "/") for h in hang}
    khac = [v for v, r in luat.items() if v in trong_dmp and (
        ("bắt buộc" in r[3]) != ("bắt buộc" in trong_dmp[v]) or ("chỉ hiện khi" in trong_dmp[v]) != bool(dk[v])
        or (dk[v] and dk[v] not in trong_dmp[v]))]
    if khac:
        loi.append("bắt buộc/điều kiện hiện ở DMP khác từ điển: " + ", ".join(khac[:8]))
    return loi


def _moc_utc(value: Any) -> Optional[datetime]:
    """Mốc thời gian ISO → UTC. Không kèm múi giờ ⇒ coi là giờ ĐỊA PHƯƠNG của máy ghi (imported_at/cleaned_at cũ)."""
    text = str(value or "").strip()
    if not text:
        return None
    try:
        moc = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        return None
    if moc.tzinfo is None:
        moc = moc.astimezone()
    return moc.astimezone(timezone.utc)


def _som_hon(moc: datetime, moc_ky: datetime) -> bool:
    """``moc`` (nạp/làm sạch) có SỚM HƠN ``moc_ky`` không — so ở đúng độ chính xác của ``moc``.

    Mốc nạp/làm sạch cũ ghi tới GIÂY (timespec=seconds) còn mốc ký sổ cái có micro-giây: lần nạp diễn ra ngay sau khi ký
    (cùng giây) từng bị coi là «trước khi ký». Mốc không có phần lẻ giây ⇒ làm tròn mốc ký xuống giây trước khi so."""
    if moc.microsecond == 0:
        moc_ky = moc_ky.replace(microsecond=0)
    return moc < moc_ky


def _moc_ky_so_cai(study: str, gate: str, artifact: Path, repo_root: Path) -> tuple:
    """(lần ký APPROVED SỚM NHẤT của cổng — mọi phiên bản, lần ký MỚI NHẤT khớp băm artifact HIỆN TẠI) theo UTC.

    Chỉ đọc sổ cái để lấy MỐC — phán «đã ký hợp lệ» vẫn là việc của gate_contract.ledger_approved (G5-AUTO-05)."""
    try:
        records = json.loads((Path(repo_root) / "exports" / str(study) / "approval_ledger.json")
                             .read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return None, None
    if not isinstance(records, list):
        return None, None
    approved = [r for r in records if isinstance(r, dict)
                and str(r.get("gate_id") or "").upper() == gate and str(r.get("decision") or "").upper() == "APPROVED"]
    moc_tat_ca = [m for m in (_moc_utc(r.get("timestamp_utc")) for r in approved) if m]
    bam = _sha256(artifact) if artifact.exists() else None
    moc_hien_hanh = [m for m in (_moc_utc(r.get("timestamp_utc")) for r in approved
                                 if bam and r.get("evidence_hash") == bam) if m]
    return (min(moc_tat_ca) if moc_tat_ca else None), (max(moc_hien_hanh) if moc_hien_hanh else None)


def _doc_header_csv(path: Optional[Path]) -> list:
    if path is None or not path.exists():
        return []
    try:
        with path.open("r", encoding="utf-8-sig", newline="") as handle:
            return list(next(csv.reader(handle), []) or [])
    except (OSError, UnicodeDecodeError, csv.Error):
        return []


def danh_gia_transcript(out_dir: Path, du_lieu: Optional[Path]) -> Dict[str, Any]:
    """Kiểm TRANSCRIPT_manifest.json của thiết kế định tính (G5-08): mỗi transcript_id có trong dataset phải có mục
    {file (tương đối trong thư mục đề tài), sha256, deidentified=true, reviewer_ref}; tệp tồn tại, băm khớp, CHỈ ĐỌC, và
    nội dung (.txt/.md; .docx nếu có python-docx) không còn mẫu PII mà bước nạp quét (RDI.VALUE_PATTERNS)."""
    out_dir = Path(out_dir)
    mf_path = out_dir / TRANSCRIPT_MANIFEST_JSON
    mf = _read_json(mf_path)
    issues: list = []
    if not mf:
        return {"issues": [f"thieu_{TRANSCRIPT_MANIFEST_JSON}"], "sha256": None, "n": 0}
    try:
        if PC.co_o_trong(mf_path.read_text(encoding="utf-8")):
            issues.append("manifest_con_o_trong")
    except (OSError, UnicodeDecodeError):
        issues.append("manifest_khong_doc_duoc")
    entries = [e for e in (mf.get("transcripts") or []) if isinstance(e, Mapping)]
    if not entries:
        # Đề tài định tính đã có dữ liệu thật mà manifest không khai bản gỡ băng nào = bản gỡ băng nằm ngoài kiểm soát.
        issues.append("manifest_khong_co_ban_go_bang")
    da_khai: set = set()
    for e in entries:
        tid = str(e.get("transcript_id") or "").strip()
        if not tid:
            issues.append("muc_thieu_transcript_id")
            continue
        da_khai.add(tid)
        tep = _safe_child(out_dir, e.get("file"))
        if tep is None or not tep.exists():
            issues.append(f"{tid}:thieu_tep")
            continue
        if _sha256(tep) != str(e.get("sha256") or "").strip().lower():
            issues.append(f"{tid}:bam_lech")
        if not _readonly(tep):
            issues.append(f"{tid}:chua_chi_doc")
        if e.get("deidentified") is not True:
            issues.append(f"{tid}:chua_khu_dinh_danh")
        if not PC.co_noi_dung_that(e.get("reviewer_ref")):
            issues.append(f"{tid}:thieu_reviewer_ref")
        noi_dung = ""
        if tep.suffix.lower() in {".txt", ".md"}:
            try:
                noi_dung = tep.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError):
                issues.append(f"{tid}:khong_doc_duoc")
        elif tep.suffix.lower() == ".docx":
            try:
                from docx import Document  # noqa: PLC0415
                noi_dung = "\n".join(par.text for par in Document(str(tep)).paragraphs)
            except Exception:  # noqa: BLE001 — không đọc được ⇒ không kiểm được PII ⇒ không phải «sạch»
                issues.append(f"{tid}:khong_doc_duoc_docx")
        else:
            issues.append(f"{tid}:dinh_dang_khong_ho_tro")
        noi_dung = PC.chu_sach(noi_dung)
        for ten, mau in RDI.VALUE_PATTERNS.items():
            if noi_dung and mau.search(noi_dung):
                issues.append(f"{tid}:pii_{ten}")
    if du_lieu is not None and du_lieu.exists():
        try:
            with du_lieu.open("r", encoding="utf-8-sig", newline="") as handle:
                reader = csv.DictReader(handle)
                cot = next((c for c in (reader.fieldnames or []) if _normalise_key(c) == "transcript_id"), None)
                trong_du_lieu = {str(r.get(cot) or "").strip() for r in reader if cot} - {""}
            if cot is None:
                # Không có cột nối dữ liệu ↔ bản gỡ băng thì không đối chiếu được — không phải «mọi bản đã khai».
                issues.append("dataset_thieu_cot_transcript_id")
        except (OSError, UnicodeDecodeError, csv.Error):
            trong_du_lieu = set()
            issues.append("khong_doc_duoc_dataset")
        thieu = sorted(trong_du_lieu - da_khai)
        if thieu:
            issues.append(f"transcript_chua_co_trong_manifest:{thieu[:10]}")
    return {"issues": issues, "sha256": _sha256(mf_path), "n": len(entries)}


def _contains_placeholder(paths: Iterable[Path]) -> bool:
    for path in paths:
        try:
            text = PC.chu_sach(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError):
            continue
        if "[CẦN" in text or "[REQUIRE_HUMAN" in text:
            return True
    return False


def vai_da_ky_g5(study: str, checkpoint_path: Path, repo_root: Path) -> list:
    """Nhóm vai đã ký G5 cho ĐÚNG nội dung checkpoint hiện tại — báo cáo ĐỒNG KÝ khoá dữ liệu (quản trị dữ liệu + PI).

    THÊM 16/10/2026 (diễn tập C1a): G5 đòi MỘT chữ ký của DATA_MANAGER HOẶC PI (gate_contract); người thứ hai đồng ký
    được (approve_gate) nhưng báo cáo trước đây không cho biết ai đã ký. Chỉ gọi khi GC.ledger_approved("G5") = True —
    khi đó mọi bản ghi G5 đã qua xác minh chữ ký/vai trò (bất thường ⇒ chưa duyệt), nên ở đây chỉ lọc theo hash và
    quyết định; một quyết định khác APPROVED xoá các chữ ký đứng trước nó (thu hồi). Chỉ ĐỌC, không phán «đã duyệt»."""
    hash_hien_tai = _sha256(Path(checkpoint_path))
    try:
        records = json.loads((Path(repo_root) / "exports" / str(study) / "approval_ledger.json")
                             .read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return []
    vai: list = []
    for record in records if isinstance(records, list) else []:
        if not isinstance(record, dict) or str(record.get("gate_id") or "").strip() != "G5":
            continue
        if record.get("decision") != "APPROVED":
            vai = []
            continue
        nhom = GC.role_group_for(str(record.get("reviewer_role") or ""))
        if hash_hien_tai and record.get("evidence_hash") == hash_hien_tai and nhom and nhom not in vai:
            vai.append(nhom)
    return vai


def _write_markdown(path: Path, report: Mapping[str, Any]) -> None:
    lines = [
        "# Báo cáo chất lượng G5",
        "",
        f"- Hợp đồng: `{report.get('quality_contract_version')}`",
        f"- Trạng thái: **{report.get('status')}**",
        f"- Sinh lúc: {report.get('generated_at')}",
        f"- Vai đã ký G5: {' + '.join(report.get('vai_da_ky') or []) or 'chưa có'}"
        f"{' (đồng ký đủ quản trị dữ liệu + PI)' if report.get('dong_ky_du') else ''}",
        "",
        "## Tiêu chí tự động",
        "",
        "| ID | Tiêu chí | Kết quả | Bằng chứng |",
        "|---|---|---|---|",
    ]
    for row in report.get("automatic_criteria", []):
        evidence = str(row.get("evidence") or "").replace("|", "/")
        lines.append(
            f"| {row.get('id')} | {row.get('label')} | {row.get('status')} | {evidence} |"
        )
    lines.extend(["", "## Hành động còn lại", ""])
    actions = report.get("actions") or ["Không có."]
    lines.extend(f"- {action}" for action in actions)
    lines.extend(["", "Cần bác sĩ kiểm chứng.", ""])
    path.write_text("\n".join(lines), encoding="utf-8", newline="\n")


def _tieu_chi_tu_dien_ma_tran(study: str, out_dir: Path, checkpoint: Mapping[str, Any], dictionary_path: Path,
                              meta: Mapping[str, Any]) -> Dict[str, str]:
    """G5-AUTO-12 — từ điển G5 dựng từ BỘ BIẾN RIÊNG và phủ đủ ma trận mục tiêu–biến ĐẠT."""
    nhan = "Từ điển G5 dựng từ bộ biến riêng và phủ đủ ma trận mục tiêu–biến (không từ bộ mẫu chung)"
    hanh = (f"agent bien-so-nghien-cuu hoàn tất _bo-bien-rieng.csv + _ma-tran-muc-tieu-bien.csv; kiểm python "
            f"tools/ma_tran_muc_tieu_bien.py kiem --study {study}; rồi chạy lại run_g5_auto.py (trước khi nạp dữ liệu)")
    van_de: list = []
    spec = checkpoint.get("specialty")
    if spec and spec != "bo_bien_rieng":
        van_de.append(f"từ điển dựng từ BỘ MẪU CHUNG (`{spec}`)")
    try:
        import ma_tran_muc_tieu_bien as MT  # noqa: PLC0415

        kq = MT.kiem(Path(out_dir), study, meta=meta,
                     tu_dien=dictionary_path if Path(dictionary_path).is_file() else None)
    except Exception as exc:  # noqa: BLE001
        return _criterion("G5-AUTO-12", nhan, "REVIEW", f"không chạy được bộ kiểm ma trận: {type(exc).__name__}", hanh)
    if kq["trang_thai"] != MT.TRANG_THAI_DAT:
        van_de += [x["noi_dung"] for x in kq["loi"][:4]] or [kq["trang_thai"]]
    if not Path(dictionary_path).is_file():
        van_de.append("chưa có từ điển G5")
    return _criterion("G5-AUTO-12", nhan, "REVIEW" if van_de else "PASS",
                      "; ".join(van_de) if van_de else
                      f"từ điển từ bộ biến riêng; ma trận ĐẠT ({kq['tom_tat']['so_dong']} dòng, "
                      f"{kq['tom_tat']['so_muc_tieu']} mục tiêu) và mọi biến ma trận có trong từ điển", hanh)


def _tieu_chi_phieu_hoi_dong(study: str, out_dir: Path, meta: Mapping[str, Any]) -> Dict[str, str]:
    """G5-AUTO-13 — mã câu hỏi của ma trận có trong phiếu đã nộp Hội đồng Đạo đức (hồ sơ G2 + tệp khai)."""
    nhan = "Phiếu nộp Hội đồng Đạo đức (G2) khớp các câu hỏi dùng để nhập liệu"
    hanh = ("Đính phiếu/công cụ đúng bản nộp Hội đồng vào hồ sơ G2 hoặc khai đường dẫn ở "
            "gate_params.G2.phieu_nop_hoi_dong; câu hỏi thêm/sửa sau khi Hội đồng duyệt ⇒ sửa đổi đề cương trình lại.")
    try:
        import ma_tran_muc_tieu_bien as MT  # noqa: PLC0415

        kq = MT.kiem_phieu_hoi_dong(Path(out_dir), study, meta=meta)
    except Exception as exc:  # noqa: BLE001
        return _criterion("G5-AUTO-13", nhan, "REVIEW", f"không chạy được bộ đối chiếu phiếu: {type(exc).__name__}",
                          hanh)
    if kq["trang_thai"] == "DAT":
        return _criterion("G5-AUTO-13", nhan, "PASS", f"{kq.get('so_ma')} mã câu hỏi có trong {', '.join(kq['nguon'])}",
                          hanh)
    if kq["trang_thai"] == "KHONG_AP_DUNG":
        return _criterion("G5-AUTO-13", nhan, "PASS", kq.get("ghi_chu", "không áp dụng"), hanh)
    return _criterion("G5-AUTO-13", nhan, "REVIEW", "; ".join(kq["loi"]) or kq["trang_thai"], hanh)


# ── G5-AUTO-14 — sai số nhập liệu ĐƯỢC ĐO so với ngưỡng định trước (NTC-G5-6, bác sĩ duyệt nguyên văn 30/11/2026) ──
# «Nhập kép (hoặc kiểm mẫu) có tỷ lệ sai lệch giữa hai lượt nhập và ngưỡng chấp nhận định trước; vượt ngưỡng
# ⇒ nhập lại.»
# Số đo lấy từ tóm tắt nhập kép mà nhap_lieu_excel.py so-sanh / nhap_lieu_cuc_bo.py bao-cao-lech ghi vào
# exports/<mã>/nhap_lieu/ (chỉ số đếm, không giá trị), hoặc từ kiểm mẫu khai trong source_data_verification.
_TEN_TOM_TAT_NHAP_KEP = re.compile(r"^NHAP_KEP_tom_tat_(?:cuc_bo_)?(\d{8}-\d{6})\.json$")
NGUONG_SAI_TOI_DA_HOP_LE = 0.05  # khai ngưỡng > 5 % ô sai không còn là kiểm soát chất lượng ⇒ coi như chưa khai
# Lý do «không áp dụng» thay cho số đo phải nói được VÌ SAO không có bước chép (vd «người tham gia tự nhập e-CRF») —
# một chữ «ok»/«n/a» không phải lý do, rơi về nhánh đo bình thường (chưa có số đo ⇒ REVIEW).
LY_DO_KHONG_AP_DUNG_TOI_THIEU = 20


def nguong_sai_nhap_lieu(meta: Optional[Mapping[str, Any]]) -> Dict[str, Any]:
    """Ngưỡng PI/người quản trị dữ liệu khai TRƯỚC khi nhập: gate_params.G5.nguong_sai_nhap_lieu =
    {ty_le_toi_da: tỷ lệ ô sai tối đa (0 < x ≤ 0,05), khai_luc: mốc ISO}. Trả {ty_le, luc, loi}."""
    g5 = ((meta or {}).get("gate_params") or {}).get("G5") or {}
    ng = g5.get("nguong_sai_nhap_lieu") if isinstance(g5, Mapping) else None
    if not isinstance(ng, Mapping):
        return {"ty_le": None, "luc": None, "loi": "chưa khai gate_params.G5.nguong_sai_nhap_lieu"}
    try:
        tl = float(ng.get("ty_le_toi_da"))
    except (TypeError, ValueError):
        return {"ty_le": None, "luc": None, "loi": "nguong_sai_nhap_lieu.ty_le_toi_da không phải số"}
    if not 0 < tl <= NGUONG_SAI_TOI_DA_HOP_LE:
        return {"ty_le": None, "luc": None, "loi": f"ty_le_toi_da={tl} ngoài khoảng (0; {NGUONG_SAI_TOI_DA_HOP_LE}]"}
    luc = _moc_utc(ng.get("khai_luc"))
    if luc is None:
        return {"ty_le": None, "luc": None, "loi": "nguong_sai_nhap_lieu.khai_luc không đọc được (ISO 8601)"}
    return {"ty_le": tl, "luc": luc, "loi": ""}


def nhac_khai_nguong(study: str, out_dir: Path) -> str:
    """Câu nhắc khai ngưỡng sai nhập liệu TRƯỚC khi đo; rỗng = đã khai hợp lệ hoặc thư mục chưa có `study_meta.json`.

    22/12/2026 (diễn tập G5 đúng bộ biến): không công cụ nhập liệu nào nhắc ⇒ người dùng nhập kép, đo xong mới gặp
    G5-AUTO-14, mà ngưỡng khai SAU khi thấy số đo lại bị chính tiêu chí đó chặn — không còn đường sửa hợp lệ."""
    p = Path(out_dir) / "study_meta.json"
    if not p.is_file():
        return ""
    loi = nguong_sai_nhap_lieu(_read_json(p))["loi"]
    return "" if not loi else (
        f"{loi} — ngưỡng phải khai TRƯỚC lần so nhập kép đầu tiên (G5-AUTO-14 chặn ngưỡng khai sau khi thấy số đo). "
        f"Người quản lý dữ liệu khai trong exports/{study}/study_meta.json: gate_params.G5.nguong_sai_nhap_lieu = "
        '{"ty_le_toi_da": <tỷ lệ ô sai tối đa, 0 < x ≤ 0.05>, "khai_luc": "<thời điểm ISO>", "can_cu": "<mục DMP>"}')


def _ty_le_truoc(ds: list) -> Optional[float]:
    """Tỷ lệ ô lệch của lần so nhập kép ngay trước lần mới nhất; không có hoặc bằng 0 thì None."""
    tom = ds[-2][2] if len(ds) > 1 else {}
    so_o, lech = tom.get("so_o_so_sanh") or 0, tom.get("so_o_lech")
    return lech / so_o if so_o and isinstance(lech, int) and lech else None


def so_do_sai_nhap_lieu(out_dir: Path, sdv: Mapping[str, Any]) -> Optional[Dict[str, Any]]:
    """Số đo sai nhập liệu: tóm tắt nhập kép MỚI NHẤT (theo mốc trong tên tệp), không có thì kiểm mẫu đã khai
    (so_o_kiem, so_o_sai, kiem_luc). Trả None khi chưa có số đo nào. «dau_tien» = mốc số đo SỚM NHẤT (để kiểm ngưỡng
    có thật sự khai trước khi thấy số liệu)."""
    ds = []
    thu_muc = Path(out_dir) / "nhap_lieu"
    if thu_muc.is_dir():
        for tep in thu_muc.iterdir():
            m = _TEN_TOM_TAT_NHAP_KEP.match(tep.name)
            if not m:
                continue
            tom = _read_json(tep)
            if tom.get("kind") not in (None, "nhap_kep_tom_tat") or not isinstance(tom.get("so_o_so_sanh"), int):
                continue
            moc = datetime.strptime(m.group(1), "%Y%m%d-%H%M%S").astimezone().astimezone(timezone.utc)
            ds.append((moc, tep.name, tom))
    if ds:
        ds.sort(key=lambda x: (x[0], x[1]))
        moc, ten, tom = ds[-1]
        so_o, so_lech = tom.get("so_o_so_sanh") or 0, tom.get("so_o_lech")
        return {"nguon": f"nhập kép — nhap_lieu/{ten}", "so_o": so_o, "so_sai": so_lech,
                "ty_le": (so_lech / so_o) if so_o and isinstance(so_lech, int) else None,
                "chua_giai_quyet": tom.get("trang_thai") == "CON_LECH_CHUA_GIAI_QUYET",
                "lan_truoc": _ty_le_truoc(ds) if so_lech == 0 else None,
                "chua_thay_sua": tom.get("trang_thai") == "CO_LECH" and bool(so_lech),
                "dau_tien": ds[0][0], "so_lan": len(ds)}
    try:
        so_o, so_sai = int(sdv.get("so_o_kiem")), int(sdv.get("so_o_sai"))
    except (TypeError, ValueError):
        return None
    if so_o <= 0 or so_sai < 0 or so_sai > so_o:
        return None
    return {"nguon": "kiểm mẫu — source_data_verification", "so_o": so_o, "so_sai": so_sai, "ty_le": so_sai / so_o,
            "chua_giai_quyet": False, "dau_tien": _moc_utc(sdv.get("kiem_luc")), "so_lan": 1}


def tieu_chi_sai_nhap_lieu(out_dir: Path, meta: Mapping[str, Any], sdv: Mapping[str, Any],
                           co_du_lieu_khoa: bool) -> Dict[str, str]:
    """G5-AUTO-14. Đo được mà vượt ngưỡng / ngưỡng khai sau khi thấy số / còn ô lệch chưa giải quyết ⇒ BLOCK. Chưa có
    số đo ⇒ REVIEW («chưa đo được» — không bao giờ PASS). Trong ngưỡng mà còn ô lệch ⇒ PASS, nêu rõ số ô phải sửa.
    Khai «không áp dụng» kèm lý do (vd
    người tham gia tự nhập điện tử, không có bước chép) ⇒ PASS có ghi rõ."""
    nhan = "Sai số nhập liệu được đo (nhập kép/kiểm mẫu) và nằm trong ngưỡng chấp nhận khai trước"
    hanh = ("Khai gate_params.G5.nguong_sai_nhap_lieu {ty_le_toi_da, khai_luc} TRƯỚC khi nhập; đo bằng "
            "nhap_lieu_excel.py so-sanh hoặc nhap_lieu_cuc_bo.py bao-cao-lech (hoặc kiểm mẫu: "
            "source_data_verification.{so_o_kiem, so_o_sai, kiem_luc}); vượt ngưỡng ⇒ nhập lại rồi đo lại.")
    _ly_do = sdv.get("not_applicable_reason")
    if PC.co_noi_dung_that(_ly_do) and len(str(_ly_do).strip()) >= LY_DO_KHONG_AP_DUNG_TOI_THIEU:
        return _criterion("G5-AUTO-14", nhan, "PASS",
                          f"không áp dụng — {str(sdv.get('not_applicable_reason'))[:300]}", hanh)
    ng = nguong_sai_nhap_lieu(meta)
    do = so_do_sai_nhap_lieu(out_dir, sdv)
    if do is None:
        return _criterion("G5-AUTO-14", nhan, "REVIEW",
                          "chưa đo được — chưa có tóm tắt nhập kép hay số kiểm mẫu"
                          + (" (dữ liệu ĐÃ khoá mà sai số chưa được đo)" if co_du_lieu_khoa else "")
                          + (f"; {ng['loi']}" if ng["loi"] else ""), hanh)
    so = (f"{do['nguon']}: {do['so_sai']}/{do['so_o']} ô"
          + (f" = {do['ty_le']:.4%}" if do["ty_le"] is not None else ""))
    loi = []
    if ng["loi"]:
        loi.append(ng["loi"])
    elif do["dau_tien"] is None:
        loi.append("số đo không có mốc thời gian — không xác minh được ngưỡng khai trước")
    elif ng["luc"] > do["dau_tien"]:
        loi.append("ngưỡng khai SAU khi đã có số đo — không phải ngưỡng định trước")
    if do["ty_le"] is None:
        loi.append("tóm tắt không có số ô lệch")
    elif ng["ty_le"] is not None and do["ty_le"] > ng["ty_le"]:
        loi.append(f"VƯỢT ngưỡng {ng['ty_le']:.4%} ⇒ nhập lại rồi đo lại")
    if do["chua_giai_quyet"]:
        loi.append("còn ô lệch chưa giải quyết theo phiếu gốc")
    if loi:
        return _criterion("G5-AUTO-14", nhan, "BLOCK", f"{so}; " + "; ".join(loi), hanh)
    # số đo giữ nguyên của lần so thật; so lại hai bản đã sửa thì ra 0 và che mất sai số, nên máy nói cả hai điều
    them = (f"; {do['so_sai']} ô lệch phải sửa theo phiếu gốc trước khi khoá, máy không kiểm được đã sửa chưa"
            if do.get("chua_thay_sua") else "")
    if do.get("lan_truoc"):
        them += f"; lần so trước đó lệch {do['lan_truoc']:.4%}, đó mới là sai số nhập thật nếu lần này so bản đã sửa"
    return _criterion("G5-AUTO-14", nhan, "PASS", f"{so} ≤ ngưỡng {ng['ty_le']:.4%} khai trước{them}", hanh)


def _muc_ops(payload: Mapping[str, Any], ten: str) -> Mapping[str, Any]:
    value = payload.get(ten) if isinstance(payload, Mapping) else None
    return value if isinstance(value, Mapping) else {}


def _ly_do_khong_ap_dung(value: Any) -> bool:
    return PC.co_noi_dung_that(value) and len(str(value).strip()) >= LY_DO_KHONG_AP_DUNG_TOI_THIEU


def tieu_chi_tham_dinh_he_thong(payload: Mapping[str, Any], intake: Mapping[str, Any],
                                has_real_data: bool) -> Dict[str, str]:
    """G5-AUTO-16 (NTC-G5-8, bác sĩ duyệt 08/12/2026): hệ thống thu thập dữ liệu (REDCap/eCRF/hệ nhập liệu cục bộ) được
    thẩm định TRƯỚC khi dùng — ICH E6(R3) Phụ lục 1 §4.3.4 «Systems should be appropriately validated prior to use».

    Hồ sơ vận hành ``system_validation`` {completed, system, version, validated_at, evidence_ref} — HOẶC
    ``not_applicable_reason`` (≥ 20 ký tự thật, vd không dùng hệ thống máy tính nào để thu thập). Thẩm định SAU lần nạp
    dữ liệu thật đầu tiên ⇒ BLOCK (dữ liệu đã đi qua hệ chưa thẩm định). Thiếu/chưa xong ⇒ REVIEW khi chưa có dữ liệu,
    BLOCK khi đã có (không đo được ≠ đạt)."""
    nhan = "Hệ thống thu thập dữ liệu (eCRF/REDCap/nhập liệu cục bộ) được thẩm định trước khi dùng"
    hanh = (f"Khai system_validation {{completed=true, system, version, validated_at, evidence_ref}} trong "
            f"{OPERATIONAL_READINESS_JSON} — thẩm định TRƯỚC lần nạp đầu; hệ nhập liệu cục bộ: evidence_ref trỏ hồ sơ "
            "`nhap_lieu_cuc_bo.py ho-so-tham-dinh`; không dùng hệ máy tính ⇒ not_applicable_reason kèm lý do.")
    sv = _muc_ops(payload, "system_validation")
    if _ly_do_khong_ap_dung(sv.get("not_applicable_reason")):
        return _criterion("G5-AUTO-16", nhan, "PASS",
                          f"không áp dụng — {str(sv.get('not_applicable_reason')).strip()[:300]}", hanh)
    thieu = [k for k in ("system", "version", "evidence_ref") if not PC.co_noi_dung_that(sv.get(k))]
    if sv.get("completed") is not True:
        thieu.insert(0, "completed=true")
    loi_ngay = _ngay_hop_le(sv.get("validated_at"))
    if loi_ngay:
        thieu.append(f"validated_at ({loi_ngay})")
    if thieu:
        return _criterion("G5-AUTO-16", nhan, "BLOCK" if has_real_data else "REVIEW",
                          "system_validation chưa đủ: " + ", ".join(thieu), hanh)
    ngay_tham_dinh = datetime.fromisoformat(str(sv.get("validated_at")).strip()).date()
    he, ban = str(sv.get("system")).strip()[:60], str(sv.get("version")).strip()[:30]
    bang_chung = f"{he} {ban} thẩm định {ngay_tham_dinh}"
    if intake:
        moc_nap = _moc_utc(intake.get("imported_at_utc") or intake.get("imported_at"))
        if moc_nap is None:
            return _criterion("G5-AUTO-16", nhan, "REVIEW",
                              f"{bang_chung}; không đọc được mốc nạp để so thứ tự", hanh)
        ngay_nap = moc_nap.astimezone().date()
        if ngay_tham_dinh > ngay_nap:
            return _criterion("G5-AUTO-16", nhan, "BLOCK",
                              f"{bang_chung} — SAU lần nạp dữ liệu thật ngày {ngay_nap}", hanh)
        bang_chung += f" ≤ ngày nạp {ngay_nap}"
    return _criterion("G5-AUTO-16", nhan, "PASS", bang_chung, hanh)


def doc_ban_ghi_go_mu(out_dir: Path) -> Dict[str, Any]:
    """Đọc ``G5_UNBLINDING_RECORD.json`` (mốc gỡ mù theo kế hoạch): {co, moc (UTC|None), loi[]}. Tệp vắng ⇒ co=False."""
    path = Path(out_dir) / UNBLINDING_RECORD_JSON
    if not path.exists():
        return {"co": False, "moc": None, "loi": []}
    rec = _read_json(path)
    loi: list = []
    moc = _moc_utc(rec.get("unblinded_at_utc"))
    if moc is None:
        loi.append("unblinded_at_utc không đọc được")
    for k in ("authorised_by_role", "evidence_ref"):
        if not PC.co_noi_dung_that(rec.get(k)):
            loi.append(f"thiếu {k}")
    return {"co": True, "moc": moc, "loi": loi}


def tieu_chi_giu_mu(study: str, out_dir: Path, design_code: str, payload: Mapping[str, Any],
                    lock: Mapping[str, Any], has_real_data: bool, repo_root: Path) -> Dict[str, str]:
    """G5-AUTO-15 (NTC-G5-7, bác sĩ duyệt 08/12/2026): với thiết kế có làm mù — rà soát dữ liệu và KHOÁ TRƯỚC khi gỡ mù,
    ghi mốc gỡ mù; SAP hoàn tất trước mốc gỡ mù. ICH E6(R3) Phụ lục 1 §4.1.1 («database review prior to planned
    unblinding»), §4.1.4 (ghi nhận mọi lần gỡ mù, có kế hoạch hay không); ICH E9 §5.1.

    Áp dụng: mã chuỗi thiết kế có phân bổ (THIET_KE_PHAN_BO) phải khai ``blinding.applicable`` true/false (false ⇒ lý
    do, vd nhãn mở); thiết kế khác ⇒ không áp dụng trừ khi khai applicable=true. Khi áp dụng, hồ sơ vận hành (đóng băng
    lúc khoá) phải có rà soát mù đã xong (blind_review_at ≤ ngày khoá), trạng thái lúc khoá «chua_go_mu», kế hoạch gỡ
    mù, và mọi lần gỡ mù khẩn cấp ghi đủ {at, reason, evidence_ref}. Mốc gỡ mù theo kế hoạch ghi SAU khoá ở
    ``G5_UNBLINDING_RECORD.json``: gỡ mù khi chưa khoá / không sau mốc khoá / không sau lần ký SAP (G4) đầu tiên ⇒
    BLOCK."""
    nhan = "Thiết kế có làm mù: rà soát và khoá dữ liệu TRƯỚC khi gỡ mù, ghi mốc gỡ mù, SAP hoàn tất trước gỡ mù"
    hanh = (f"Khai blinding trong {OPERATIONAL_READINESS_JSON}: applicable; khi có làm mù — blind_review_completed, "
            "blind_review_at, evidence_ref, status_at_lock=\"chua_go_mu\", unblinding_plan, unblinding_events (gỡ mù "
            "khẩn cấp: at, reason, evidence_ref); gỡ mù theo kế hoạch CHỈ sau khi G5 khoá ⇒ ghi "
            f"{UNBLINDING_RECORD_JSON} "
            "{unblinded_at_utc, authorised_by_role, evidence_ref}.")
    bl = _muc_ops(payload, "blinding")
    ap_dung = bl.get("applicable")
    thiet_ke = str(design_code or "").strip().lower()
    xau = "BLOCK" if has_real_data else "REVIEW"
    if thiet_ke in THIET_KE_PHAN_BO and not isinstance(ap_dung, bool):
        return _criterion("G5-AUTO-15", nhan, xau,
                          f"thiết kế {thiet_ke} có phân bổ can thiệp — chưa khai blinding.applicable (true/false)",
                          hanh)
    if ap_dung is not None and not isinstance(ap_dung, bool):
        # Ô khuôn «[CẦN true/false …]» (hoặc chữ bất kỳ) không bao giờ được hiểu là «không áp dụng».
        return _criterion("G5-AUTO-15", nhan, xau,
                          f"blinding.applicable phải là true/false, đang là {str(ap_dung)[:60]!r}", hanh)
    if ap_dung is not True:
        if thiet_ke in THIET_KE_PHAN_BO and not _ly_do_khong_ap_dung(bl.get("not_applicable_reason")):
            return _criterion("G5-AUTO-15", nhan, xau,
                              f"thiết kế {thiet_ke} khai không làm mù mà thiếu not_applicable_reason (≥ "
                              f"{LY_DO_KHONG_AP_DUNG_TOI_THIEU} ký tự, vd nhãn mở)", hanh)
        ly_do = str(bl.get("not_applicable_reason") or "").strip()
        if not ly_do:
            ly_do = f"thiết kế {thiet_ke or 'chưa rõ'} không phân bổ can thiệp mù"
        return _criterion("G5-AUTO-15", nhan, "PASS", f"không áp dụng — {ly_do[:200]}", hanh)
    thieu: list = []
    if bl.get("blind_review_completed") is not True:
        thieu.append("blind_review_completed=true")
    loi_ngay = _ngay_hop_le(bl.get("blind_review_at"))
    if loi_ngay:
        thieu.append(f"blind_review_at ({loi_ngay})")
    for k in ("evidence_ref", "unblinding_plan"):
        if not PC.co_noi_dung_that(bl.get(k)):
            thieu.append(k)
    trang_thai = str(bl.get("status_at_lock") or "").strip()
    su_kien = bl.get("unblinding_events")
    if su_kien is None:
        su_kien = []
    if not isinstance(su_kien, list):
        thieu.append("unblinding_events phải là danh sách")
        su_kien = []
    for i, ev in enumerate(su_kien, 1):
        ev = ev if isinstance(ev, Mapping) else {}
        if _ngay_hop_le(ev.get("at")) or not PC.co_noi_dung_that(ev.get("reason")) \
                or not PC.co_noi_dung_that(ev.get("evidence_ref")):
            thieu.append(f"gỡ mù khẩn cấp #{i} ghi chưa đủ {{at, reason, evidence_ref}}")
    vi_pham: list = []
    if trang_thai and trang_thai != "chua_go_mu":
        vi_pham.append(f"status_at_lock={trang_thai!r} — dữ liệu khoá khi phân bổ đã bị gỡ mù")
    elif not trang_thai:
        thieu.append('status_at_lock="chua_go_mu"')
    moc_khoa = _moc_utc(lock.get("locked_at")) if lock else None
    if moc_khoa is not None and not loi_ngay:
        ngay_ra = datetime.fromisoformat(str(bl.get("blind_review_at")).strip()).date()
        if ngay_ra > moc_khoa.astimezone().date():
            vi_pham.append(f"rà soát mù ngày {ngay_ra} SAU khi khoá {moc_khoa.isoformat(timespec='seconds')}")
    go_mu = doc_ban_ghi_go_mu(out_dir)
    trang_go_mu = "chưa gỡ mù theo kế hoạch"
    if go_mu["co"]:
        thieu.extend(f"{UNBLINDING_RECORD_JSON}: {x}" for x in go_mu["loi"])
        moc = go_mu["moc"]
        if moc is not None:
            trang_go_mu = f"gỡ mù {moc.isoformat(timespec='seconds')}"
            if moc_khoa is None:
                vi_pham.append(f"gỡ mù lúc {moc.isoformat(timespec='seconds')} khi dữ liệu CHƯA khoá")
            elif not moc > moc_khoa:
                vi_pham.append(f"gỡ mù lúc {moc.isoformat(timespec='seconds')} KHÔNG sau mốc khoá "
                               f"{moc_khoa.isoformat(timespec='seconds')}")
            sap_dau, _ = _moc_ky_so_cai(study, "G4", Path(out_dir) / f"G4_A5_SAP_FINAL_{study}.md", repo_root)
            if sap_dau is None or not moc > sap_dau:
                vi_pham.append(f"SAP (G4) chưa được ký hoàn tất trước mốc gỡ mù {moc.isoformat(timespec='seconds')}")
    if vi_pham:
        return _criterion("G5-AUTO-15", nhan, "BLOCK", "; ".join(vi_pham + thieu), hanh)
    if thieu:
        return _criterion("G5-AUTO-15", nhan, xau, "blinding chưa đủ: " + "; ".join(thieu), hanh)
    return _criterion("G5-AUTO-15", nhan, "PASS",
                      f"rà soát mù {bl.get('blind_review_at')}; lúc khoá: chưa gỡ mù; {len(su_kien)} lần gỡ mù "
                      "khẩn cấp "
                      f"đã ghi; {trang_go_mu}", hanh)


def go_mu_chua_ghi(study: str, repo_root: Optional[Path] = None) -> Optional[str]:
    """Lý do chặn PHÂN TÍCH khi đề tài khai có làm mù mà chưa ghi mốc gỡ mù (None = không chặn). Gọi từ
    gate_contract.locked_analysis_dataset_blockers — chốt dùng chung của mọi khuôn phân tích và đường R (G5-AUTO-15:
    «ghi mốc gỡ mù»; thứ tự gỡ mù ↔ khoá ↔ SAP do G5-AUTO-15 chấm, mà phân tích luôn đòi G5 chấm trực tiếp là khoá)."""
    root = Path(repo_root) if repo_root else Path(__file__).resolve().parents[1]
    out_dir = root / "exports" / str(study)
    bl = _muc_ops(_read_json(out_dir / OPERATIONAL_READINESS_JSON), "blinding")
    if bl.get("applicable") is not True:
        return None
    go_mu = doc_ban_ghi_go_mu(out_dir)
    if not go_mu["co"] or go_mu["loi"]:
        return (f"go_mu_chua_ghi: thiết kế có làm mù — ghi {UNBLINDING_RECORD_JSON} {{unblinded_at_utc, "
                "authorised_by_role, evidence_ref}} SAU khi G5 khoá, trước khi chạy phân tích")
    return None


def tieu_chi_dmc(study: str, out_dir: Path, design_code: str, meta: Optional[Mapping[str, Any]],
                 has_real_data: bool) -> Dict[str, str]:
    """G5-AUTO-17 (15/12/2026, DAMOCLES 2005 — PMID 15721478): thử nghiệm có hội đồng giám sát dữ liệu phải lưu sổ
    khuyến nghị của hội đồng (phiên họp, khuyến nghị kèm căn cứ, phản hồi của ban điều hành) TRƯỚC khi khoá dữ liệu.

    Có lập hay không đọc từ mục 4 kế hoạch an toàn G2 (`hien_chuong_dmc.lap_dmc_theo_ke_hoach`). Không phải thử nghiệm
    can thiệp ⇒ không áp dụng; khai không lập ⇒ không áp dụng; chưa khai rõ ⇒ REVIEW (không suy «không lập»)."""
    import g2_quality_gate as G2Q  # noqa: PLC0415 — nạp muộn: G2 nặng, chỉ cần khi chấm tiêu chí này

    nhan = f"Hội đồng giám sát dữ liệu ({DMC.VERSION}): sổ khuyến nghị lưu trước khi khoá dữ liệu"
    hanh = (f"Điền {DMC.ten_so_khuyen_nghi(study)} đủ 3 mục theo biên bản thật của hội đồng (phiên họp; khuyến nghị và "
            "căn cứ; phản hồi của ban điều hành).")
    if not G2Q.can_ke_hoach_an_toan(design_code, meta):
        return _criterion("G5-AUTO-17", nhan, "PASS", "không áp dụng — không phải thử nghiệm can thiệp", hanh)
    lap = DMC.lap_dmc_theo_ke_hoach(out_dir, study)
    if lap is False:
        return _criterion("G5-AUTO-17", nhan, "PASS", "không áp dụng — kế hoạch an toàn G2 khai không lập DSMB/DMC",
                          hanh)
    if lap is None:
        return _criterion("G5-AUTO-17", nhan, "REVIEW",
                          f"mục 4 của {DMC.ten_ke_hoach_an_toan(study)} chưa khai rõ có hay không lập DSMB/DMC — "
                          "không đo được (G2-AUTO-07 chấm mục này)", hanh)
    van_de = DMC.kiem_so_khuyen_nghi(out_dir, study)
    if van_de:
        return _criterion("G5-AUTO-17", nhan, "BLOCK" if has_real_data else "REVIEW",
                          f"{DMC.ten_so_khuyen_nghi(study)}: " + "; ".join(van_de), hanh)
    return _criterion("G5-AUTO-17", nhan, "PASS", f"{DMC.ten_so_khuyen_nghi(study)} đủ 3 mục", hanh)


def evaluate_study(
    study: str,
    out_dir: Path,
    *,
    repo_root: Optional[Path] = None,
    write: bool = True,
) -> Dict[str, Any]:
    """Chấm G5 từ artifact nháp đến khóa dữ liệu và phê duyệt cuối."""
    out_dir = Path(out_dir)
    root = Path(repo_root) if repo_root else Path(__file__).resolve().parents[1]
    checkpoint_path = out_dir / "G5_checkpoint.json"
    checkpoint = _read_json(checkpoint_path)
    meta = GC.load_study_meta(out_dir)

    dmp_path = out_dir / f"G5_A6_DATA_MGMT_{study}.md"
    dictionary_path = out_dir / f"G5_REDCap_dictionary_{study}.csv"
    cleaning_report_path = out_dir / "DATA_CLEANING_report.json"
    intake_manifest_path = out_dir / "DATA_INTAKE_manifest.json"
    lock_manifest_path = out_dir / "DATA_LOCK_manifest.json"
    operational_path = out_dir / OPERATIONAL_READINESS_JSON

    dmp_text = ""
    try:
        dmp_text = PC.chu_sach(dmp_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError):
        pass
    dictionary = _read_redcap_dictionary(dictionary_path)
    intake = _read_json(intake_manifest_path)
    cleaning = _read_json(cleaning_report_path)
    lock = _read_json(lock_manifest_path)
    operational = evaluate_operational_readiness(operational_path)
    has_real_data = bool(intake or cleaning or lock)
    has_locked_data = lock.get("status") == _LOCKED_STATUS

    automatic: list[Dict[str, str]] = []
    automatic.append(
        _criterion(
            "G5-AUTO-00",
            "Guardrail liêm chính G5 sạch",
            "PASS" if _guardrail_ok(checkpoint) else "BLOCK",
            f"guardrail={checkpoint.get('guardrail')!r}",
            "Sửa lỗi nguồn, PII, vượt cổng hoặc disclaimer trước khi dùng bộ công cụ.",
        )
    )

    artifacts = {
        "DMP": dmp_path.exists(),
        "dictionary": dictionary_path.exists(),
        "cleaning_script": (out_dir / "scripts" / "data_cleaning.py").exists(),
        "quality_script": (out_dir / "scripts" / "data_quality_report.py").exists(),
    }
    artifact_ok = all(artifacts.values())
    automatic.append(
        _criterion(
            "G5-AUTO-01",
            "Đủ DMP, data dictionary và script QC tái lập",
            "PASS" if artifact_ok else "BLOCK",
            ", ".join(f"{key}={value}" for key, value in artifacts.items()),
            "Chạy lại run_g5_auto.py để sinh đủ bộ công cụ G5.",
        )
    )

    dictionary_issues = list(dictionary.get("issues") or [])
    # DMP là tài liệu sống nên có thể còn mục [CẦN] không liên quan tới schema
    # (vd số người loại sau tuyển). Trước data lock, phần không được còn
    # placeholder là chính data dictionary dùng để thu thập/làm sạch.
    placeholder = _contains_placeholder((dictionary_path,))
    if dictionary_issues:
        dictionary_status = "BLOCK"
    elif has_real_data and placeholder:
        dictionary_status = "BLOCK"
    elif placeholder:
        dictionary_status = "REVIEW"
    else:
        dictionary_status = "PASS"
    automatic.append(
        _criterion(
            "G5-AUTO-02",
            "Data dictionary là CSV có cấu trúc, tên biến duy nhất và không có định danh trực tiếp",
            dictionary_status,
            (
                "; ".join(dictionary_issues)
                if dictionary_issues
                else f"rows={dictionary.get('rows')}; placeholder={placeholder}"
            ),
            "Hoàn thiện CRF/codebook, xóa placeholder và đối chiếu với G3/SAP trước thu thập.",
        )
    )

    # LƯU Ý PHẠM VI (audit toàn diện G0-G10, 2026-07-30, G5-F3 — MEDIUM).
    # ⛔ ĐÃ VÁ 10/09/2026 (audit toàn diện hệ nghiên cứu, xác nhận độc lập lỗ hổng
    # vẫn còn nguyên tính đến hôm đó): trước đây _REQUIRED_DMP_TOKENS chỉ hỏi "11
    # tiêu đề mục cố định có xuất hiện ĐÂU ĐÓ trong toàn văn bản không" — bộ sinh
    # `generate_artifact()` luôn in đủ 11 nhãn vô điều kiện nên tiêu chí này CHƯA
    # BAO GIỜ có thể BLOCK về mặt cấu trúc, kể cả khi thân mỗi mục toàn placeholder
    # rỗng. Nay gọi thêm `_dmp_noi_dung_thieu_duoi_nhan()` (khuôn BH97: phân biệt
    # "thiếu nhãn" khỏi "có nhãn nhưng thân mục rỗng") — luật CÓ THỂ BLOCK thật, đã
    # kiểm bằng đột biến (xem tests/test_g5_auto03_content_check_20260910.py).
    missing_dmp = [
        token for token in _REQUIRED_DMP_TOKENS if token.casefold() not in dmp_text.casefold()
    ]
    content_thieu = _dmp_noi_dung_thieu_duoi_nhan(dmp_text, _REQUIRED_DMP_TOKENS)
    # VÁ 04/10/2026 (soát từng cổng, G5-01): khi dữ liệu ĐÃ KHOÁ, DMP phải được hoàn tất cho thời điểm khoá (hết nhãn
    # DRAFT, mục khoá CSDL không còn ô trống/ô tick trống) ⇒ BLOCK; mục «sống» khác còn ô trống ⇒ REVIEW.
    khoa_chua_xong = dmp_chua_hoan_tat_khi_khoa(dmp_text) if has_locked_data else []
    muc_song = dmp_o_trong_muc_song(dmp_text) if has_locked_data else []
    if missing_dmp:
        dmp_status, bang_chung = "BLOCK", "thiếu nhãn: " + ", ".join(missing_dmp)
    elif content_thieu:
        dmp_status = "BLOCK"
        bang_chung = ("mục không có tiêu đề/gạch đầu dòng riêng hoặc thân mục rỗng/chỉ ô trống: "
                      + ", ".join(content_thieu))
    elif khoa_chua_xong:
        dmp_status, bang_chung = "BLOCK", "đã khoá dữ liệu nhưng DMP chưa hoàn tất: " + "; ".join(khoa_chua_xong)
    elif lech_td := dmp_lech_tu_dien(dmp_text, dictionary_path):
        dmp_status, bang_chung = "REVIEW", "DMP cũ hơn từ điển: " + "; ".join(lech_td)
    elif muc_song:
        dmp_status, bang_chung = "REVIEW", "mục sống của DMP còn ô trống: " + " | ".join(muc_song[:3])
    else:
        dmp_status = "PASS"
        bang_chung = (
            "đủ 11 nhãn, mỗi mục có tiêu đề riêng và nội dung thật "
            "(capture/QC/audit/privacy/access/backup/retention/lock/sharing)"
            + ("; DMP đã hoàn tất cho thời điểm khoá" if has_locked_data else "")
        )
    automatic.append(
        _criterion(
            "G5-AUTO-03",
            "DMP phủ vòng đời dữ liệu theo ICH E6(R3), có NỘI DUNG thật dưới mỗi mục; hoàn tất khi khoá dữ liệu",
            dmp_status,
            bang_chung,
            "Bổ sung mục còn thiếu/viết nội dung thật dưới các phần vòng đời dữ liệu; từ điển đổi thì lập lại PHẦN 1–3 "
            "của DMP theo từ điển mới (run_g5_auto.py); trước khi khoá dữ liệu: bỏ nhãn "
            "DRAFT, điền ngày khoá + người khoá/người chứng kiến (mã, không PII) và đánh dấu đủ checklist khoá CSDL.",
        )
    )

    operational_ok = operational.get("valid") is True
    automatic.append(
        _criterion(
            "G5-AUTO-04",
            "Hồ sơ vận hành xác minh access, backup/restore, retention và deviation",
            "PASS" if operational_ok else ("BLOCK" if has_real_data else "REVIEW"),
            (
                f"valid={operational_ok}; issues={operational.get('issues')}; "
                f"sha256={operational.get('sha256')}"
            ),
            (
                f"Hoàn tất {OPERATIONAL_READINESS_JSON} bằng bằng chứng vận hành "
                "và người quản trị dữ liệu/PI xác nhận."
            ),
        )
    )
    canh_bao_ops = list(operational.get("canh_bao") or [])
    automatic.append(
        _criterion(
            "G5-AUTO-04b",
            "Kế hoạch kiểm dữ liệu nguồn (SDV/spot-check) đã khai và hoàn tất, hoặc khai không áp dụng kèm lý do",
            "REVIEW" if canh_bao_ops else "PASS",
            "; ".join(canh_bao_ops) or "source_data_verification đã khai",
            f"Ghi source_data_verification trong {OPERATIONAL_READINESS_JSON} (QĐ-10).",
        )
    )

    g2_cp = _read_json(out_dir / "G2_checkpoint.json")
    g2_artifact = out_dir / f"G2_A3_ETHICS_PACKAGE_{study}.md"
    # SỬA 2026-07-30 (audit toàn diện G0-G10, G10-01 — CRITICAL, bản sao thứ 4 của
    # cùng lỗi cũng đã vá ở lock_analysis_dataset.py/g9_quality_gate.py/
    # g10_quality_gate.py): _status_is_locked đọc g2_status/g4_status — chuỗi mà
    # run_g2_auto.py/run_g4_auto.py KHÔNG BAO GIỜ ghi "LOCKED". g4_ok vì vậy vĩnh
    # viễn False, G5-AUTO-05 không bao giờ PASS cho một đề tài SAP đã ký hợp lệ thật.
    g2_ok = (
        _status_is_locked(g2_cp.get("g2_status") or g2_cp.get("G2_STATUS"))
        and GC.ledger_approved("G2", study, g2_artifact, repo_root=root)
        and GC.g2_quality_contract_satisfied(g2_cp, meta, study=study, out_dir=out_dir)
    )
    g4_ok = GC.g4_quality_contract_satisfied(study, repo_root=root)
    upstream_status = "PASS" if g2_ok and g4_ok else ("BLOCK" if has_real_data else "REVIEW")
    automatic.append(
        _criterion(
            "G5-AUTO-05",
            "G2 và G4 đã khóa bằng phê duyệt hợp lệ trước xử lý dữ liệu thật",
            upstream_status,
            f"G2={g2_ok}; G4={g4_ok}",
            "Hoàn tất G2 IRB/IEC và G4 SAP trong approval ledger trước intake/lock.",
        )
    )

    # ── G5-AUTO-05b — THỨ TỰ THỜI GIAN: dữ liệu chỉ được nạp/làm sạch SAU khi IRB (G2) và SAP (G4) được ký ──────────
    # VÁ 04/10/2026 (soát từng cổng, G5-02): AUTO-05 chỉ hỏi trạng thái G2/G4 HIỆN TẠI — nạp + làm sạch dữ liệu TRƯỚC,
    # rồi mới ký SAP vẫn khoá và qua G5 (chính là HARKing mà chốt G4→G5 sinh ra để chặn). Nay so mốc nạp (imported_at)
    # và mốc làm sạch (cleaned_at) — giờ địa phương không kèm múi giờ được quy về UTC — với lần ký APPROVED đầu tiên
    # của G2/G4 trên sổ cái: sớm hơn ⇒ BLOCK. SAP ký LẠI sau khi đã nạp dữ liệu ⇒ REVIEW trừ khi PHẦN 4 của SAP có
    # dòng «SAP AMENDMENT».
    sap_path = out_dir / f"G4_A5_SAP_FINAL_{study}.md"
    tg_van_de: list = []
    tg_status = "PASS"
    if has_real_data:
        t_nap = _moc_utc(intake.get("imported_at_utc") or intake.get("imported_at"))
        t_sach = _moc_utc(cleaning.get("cleaned_at_utc") or cleaning.get("cleaned_at")) if cleaning else None
        if intake and t_nap is None:
            tg_status = "REVIEW"
            tg_van_de.append("không đọc được mốc nạp dữ liệu (imported_at) để so với lúc ký")
        for cong, tep in (("G2", g2_artifact), ("G4", sap_path)):
            dau_tien, hien_hanh = _moc_ky_so_cai(study, cong, tep, root)
            if dau_tien is None:
                continue  # chưa ký — G5-AUTO-05 đã chặn
            for nhan, moc in (("nạp", t_nap), ("làm sạch", t_sach)):
                if moc is not None and _som_hon(moc, dau_tien):
                    tg_status = "BLOCK"
                    tg_van_de.append(f"{nhan} dữ liệu lúc {moc.isoformat(timespec='seconds')} TRƯỚC lần ký {cong} đầu "
                                     f"tiên {dau_tien.isoformat(timespec='seconds')}")
            if cong == "G4" and hien_hanh is not None and t_nap is not None and _som_hon(t_nap, hien_hanh):
                try:
                    import g4_quality_gate as G4Q  # noqa: PLC0415 — import lười
                    co_sua_doi = bool(G4Q._dong_sua_doi_sap(sap_path.read_text(encoding="utf-8")))
                except (ImportError, OSError, UnicodeDecodeError):
                    co_sua_doi = False
                if not co_sua_doi:
                    tg_status = "BLOCK" if tg_status == "BLOCK" else "REVIEW"
                    tg_van_de.append(f"SAP được ký LẠI lúc {hien_hanh.isoformat(timespec='seconds')} sau khi đã nạp dữ "
                                     "liệu mà PHẦN 4 không có dòng «SAP AMENDMENT»")
    automatic.append(
        _criterion(
            "G5-AUTO-05b",
            "Dữ liệu được nạp/làm sạch SAU khi G2 (IRB) và G4 (SAP) được ký",
            tg_status,
            "; ".join(tg_van_de) or ("mốc nạp/làm sạch sau mốc ký G2/G4" if has_real_data else "chưa có dữ liệu"),
            "Không nạp dữ liệu trước khi IRB và SAP được ký; SAP sửa sau khi đã thấy dữ liệu phải ghi SAP AMENDMENT.",
        )
    )

    intake_path = _safe_child(out_dir, intake.get("raw_readonly_path"))
    intake_sha = _sha256(intake_path) if intake_path else None
    intake_ok = bool(
        intake.get("status") == _INTAKE_READY_STATUS
        and intake.get("pii_scan", {}).get("passed") is True
        and intake_sha
        and intake_sha == intake.get("sha256")
        and _readonly(intake_path)
    )
    automatic.append(
        _criterion(
            "G5-AUTO-06",
            "Bản raw khử định danh có checksum và chỉ đọc",
            "PASS" if intake_ok else ("BLOCK" if has_real_data else "REVIEW"),
            (
                f"status={intake.get('status')}; hash_match={_khop_bam(intake_sha, intake.get('sha256'))}; "
                f"readonly={_readonly(intake_path)}"
            ),
            "Nạp dữ liệu qua import_real_dataset.py; không khóa file ngoài provenance intake.",
        )
    )

    clean_path = _safe_child(out_dir, cleaning.get("clean_dataset_path"))
    clean_sha = _sha256(clean_path) if clean_path else None
    cleaning_ok = bool(
        cleaning.get("status") == _CLEAN_READY_STATUS
        and cleaning.get("ready_for_lock") is True
        and cleaning.get("dictionary_loaded") is True
        and clean_sha
        and clean_sha == cleaning.get("output_sha256")
        and intake.get("sha256")
        and cleaning.get("source_sha256") == intake.get("sha256")
        and cleaning.get("dictionary_sha256") == _sha256(dictionary_path)
    )
    automatic.append(
        _criterion(
            "G5-AUTO-07",
            "Làm sạch có provenance, dictionary và checksum khớp",
            "PASS" if cleaning_ok else ("BLOCK" if has_real_data else "REVIEW"),
            (
                f"status={cleaning.get('status')}; output_hash_match="
                f"{_khop_bam(clean_sha, cleaning.get('output_sha256'))}; "
                f"source_matches_intake={_khop_bam(cleaning.get('source_sha256'), intake.get('sha256'))}; "
                f"dictionary_loaded={cleaning.get('dictionary_loaded')}"
            ),
            "Chạy clean_research_dataset.py trên raw readonly với đúng data dictionary G5.",
        )
    )

    # ── G5-AUTO-07b — cột dữ liệu KHỚP dictionary (G5-03) ─────────────────────────────────────────────────────────────
    # VÁ 04/10/2026 (soát từng cổng): cột không có trong dictionary thì không luật range/category nào được áp
    # (clean_research_dataset bỏ qua «if not rule: continue») mà cổng vẫn PASS — tuoi_nam=450 lọt vì dictionary khai
    # «age». Nay so header bộ dữ liệu (bản khoá, chưa khoá thì bản sạch) với tên biến dictionary: cột ngoài dictionary
    # hoặc biến Required=y vắng ⇒ BLOCK; ghi tỷ lệ phủ.
    locked_path = _safe_child(out_dir, lock.get("locked_dataset_path"))
    du_lieu_path = locked_path if (locked_path and locked_path.exists()) else clean_path
    header = _doc_header_csv(du_lieu_path)
    ten_dict = {_normalise_key(n) for n in (dictionary.get("export_names") or dictionary.get("names") or []) if n}
    ngoai_dict = [c for c in header if _normalise_key(c) not in ten_dict]
    thieu_bat_buoc = _bien_bat_buoc_vang(dictionary.get("required_names") or [], header)
    if not header:
        phu_status = "BLOCK" if has_real_data and cleaning else "REVIEW" if has_real_data else "PASS"
        phu_bang_chung = "chưa có bộ dữ liệu sạch/khoá để đối chiếu" if has_real_data else "chưa có dữ liệu"
    elif ngoai_dict or thieu_bat_buoc:
        phu_status = "BLOCK"
        phu_bang_chung = (f"cột ngoài dictionary: {ngoai_dict[:10]}; biến bắt buộc vắng: {thieu_bat_buoc[:10]}; "
                          f"phủ {len(header) - len(ngoai_dict)}/{len(header)} cột")
    else:
        phu_status, phu_bang_chung = "PASS", f"{len(header)}/{len(header)} cột có trong dictionary; đủ biến bắt buộc"
    automatic.append(
        _criterion(
            "G5-AUTO-07b",
            "Mọi cột của bộ dữ liệu có trong data dictionary và đủ biến bắt buộc",
            phu_status,
            phu_bang_chung,
            "Khai mọi biến trong G5_REDCap_dictionary (kèm loại/phạm vi) hoặc bỏ cột ngoài kế hoạch; không khoá cột "
            "không có luật kiểm.",
        )
    )

    query_path = _safe_child(out_dir, cleaning.get("query_log"))
    query = _query_log_report(query_path)
    query_sha = _sha256(query_path) if query_path else None
    # VÁ 04/10/2026 (G5-04): query đóng bằng tệp giải quyết (clean_dataset --query-resolutions) — băm tệp đó phải khớp
    # báo cáo làm sạch (sửa tệp giải quyết sau khi làm sạch ⇒ không còn khớp).
    qr_path = _safe_child(out_dir, cleaning.get("query_resolutions"))
    qr_sha = _sha256(qr_path) if qr_path else None
    qr_ok = (not cleaning.get("query_resolutions") and not cleaning.get("query_resolutions_sha256")) or bool(
        qr_sha and qr_sha == cleaning.get("query_resolutions_sha256"))
    query_ok = bool(
        query_path
        and not query.get("issues")
        and query.get("open") == 0
        and query_sha
        and cleaning.get("query_log_sha256") == query_sha
        and qr_ok
    )
    automatic.append(
        _criterion(
            "G5-AUTO-08",
            "Query log tồn tại, mọi query đã đóng và hash khớp",
            "PASS" if query_ok else ("BLOCK" if has_real_data else "REVIEW"),
            (
                f"rows={query.get('rows')}; open={query.get('open')}; "
                f"issues={query.get('issues')}; hash_match="
                f"{_khop_bam(cleaning.get('query_log_sha256'), query_sha)}; giai_quyet_khop={qr_ok}"
            ),
            "Đối chiếu nguồn rồi ghi tệp giải quyết query (clean_research_dataset.py --query-resolutions: mã "
            "da_sua/xac_nhan_dung/khong_ap_dung_co_ly_do + lý do + người đóng + thời điểm ISO); không tự sửa giá trị.",
        )
    )

    locked_sha = _sha256(locked_path) if locked_path else None
    confirmations = lock.get("confirmations")
    confirmations = confirmations if isinstance(confirmations, Mapping) else {}
    required_confirmations = {
        "deidentified",
        "clean_copy_not_raw",
        "no_open_query",
        "sap_locked",
        "dictionary_crf_aligned",
        "access_control_reviewed",
        "backup_restore_tested",
        "retention_plan_confirmed",
        "protocol_deviations_reconciled",
        # VÁ 04/10/2026 (G5-07): rà soát audit trail trước khoá — checklist khoá CSDL của DMP đòi mà trước đây không ai
        # xác nhận.
        "audit_trail_reviewed",
    }
    confirmations_ok = all(confirmations.get(key) is True for key in required_confirmations)
    reviewer_group = GC.role_group_for(str(lock.get("reviewer_role") or ""))
    checkpoint_hashes_ok = bool(
        checkpoint.get("locked_dataset_sha256") == locked_sha
        and checkpoint.get("raw_dataset_sha256") == intake_sha
        and checkpoint.get("data_dictionary_sha256") == _sha256(dictionary_path)
        and checkpoint.get("cleaning_report_sha256")
        == _sha256(cleaning_report_path)
        and checkpoint.get("query_log_sha256") == query_sha
        and checkpoint.get("operational_readiness_sha256")
        == operational.get("sha256")
        # VÁ 04/10/2026 (G5-01/G5-04/G5-08): DMP, tệp giải quyết query và manifest bản gỡ băng (định tính) gắn vào
        # checkpoint được ký.
        and checkpoint.get("dmp_sha256") == _sha256(dmp_path)
        and checkpoint.get("query_resolutions_sha256") == cleaning.get("query_resolutions_sha256")
        and checkpoint.get("transcript_manifest_sha256") == lock.get("transcript_manifest_sha256")
    )
    lock_ok = bool(
        has_locked_data
        and lock.get("quality_contract_version") == QUALITY_CONTRACT_VERSION
        and lock.get("analysis_allowed") is True
        and locked_path
        and locked_sha
        and locked_sha == lock.get("sha256")
        and clean_sha == lock.get("sha256")
        and _readonly(locked_path)
        and int(lock.get("row_count") or 0) > 0
        and int(lock.get("column_count") or 0) > 0
        and reviewer_group in {"DATA_MANAGER", "PI"}
        and str(lock.get("reviewer_ref") or "").strip()
        and confirmations_ok
        and lock.get("dictionary_sha256") == _sha256(dictionary_path)
        and lock.get("cleaning_report_sha256") == _sha256(cleaning_report_path)
        and lock.get("query_log_sha256") == query_sha
        and lock.get("operational_readiness_sha256") == operational.get("sha256")
        and lock.get("dmp_sha256") == _sha256(dmp_path)
        and lock.get("query_resolutions_sha256") == cleaning.get("query_resolutions_sha256")
        and operational_ok
        and checkpoint_hashes_ok
        and lock.get("upstream_approvals", {}).get("G2") is True
        and lock.get("upstream_approvals", {}).get("G4") is True
    )
    automatic.append(
        _criterion(
            "G5-AUTO-09",
            "Manifest khóa liên kết toàn bộ hồ sơ và dataset chỉ đọc",
            "PASS" if lock_ok else ("BLOCK" if lock else "REVIEW"),
            (
                f"status={lock.get('status')}; checksum={_khop_bam(locked_sha, lock.get('sha256'))}; "
                f"readonly={_readonly(locked_path)}; reviewer_group={reviewer_group}; "
                f"confirmations={confirmations_ok}; "
                f"checkpoint_hashes={checkpoint_hashes_ok if lock else 'chưa có'}"
            ),
            "Khóa lại qua lock_analysis_dataset.py sau khi mọi điều kiện đã đủ.",
        )
    )

    # ── G5-AUTO-10 — định tính: bản gỡ băng/ghi âm có manifest băm, khử định danh, chỉ đọc (G5-08) ─────────────────
    # VÁ 04/10/2026 (soát từng cổng): với thiết kế định tính, G5 chỉ khoá CSV siêu dữ liệu (transcript_id…) trong khi
    # bản gỡ băng — dữ liệu thô nhạy PII nhất — nằm ngoài mọi kiểm soát.
    thiet_ke_g5 = str(GC.resolve_design_code(out_dir, default="")[0] or "").strip().lower()
    if thiet_ke_g5 == "qualitative" and has_real_data:
        tr = danh_gia_transcript(out_dir, du_lieu_path)
        if has_locked_data and lock.get("transcript_manifest_sha256") != tr.get("sha256"):
            tr["issues"].append("manifest_ban_go_bang_doi_sau_khi_khoa")
        tr_status = "BLOCK" if tr["issues"] else "PASS"
        tr_bang_chung = "; ".join(tr["issues"][:8]) or f"{tr['n']} bản gỡ băng có băm, khử định danh, chỉ đọc"
    else:
        tr_status = "PASS"
        tr_bang_chung = "không áp dụng (không phải định tính hoặc chưa có dữ liệu)"
    automatic.append(
        _criterion(
            "G5-AUTO-10",
            "Định tính: bản gỡ băng có TRANSCRIPT_manifest (băm, khử định danh, chỉ đọc, không còn mẫu PII)",
            tr_status,
            tr_bang_chung,
            f"Lập {TRANSCRIPT_MANIFEST_JSON} cho mọi transcript_id (tệp đã khử định danh, chỉ đọc, sha256, "
            "reviewer_ref không PII) rồi khoá lại.",
        )
    )

    # G5-AUTO-11 (15/11/2026 — bác sĩ: «biến xác định không đúng, nhập liệu không đúng thì không thể phân tích được»;
    # «đã có kiểm tra chéo, điều phối nhưng đã không thực hiện được»). Trước đây đồng bộ từ điển ↔ phiếu ↔ đề cương CHỈ
    # là ô người tự xác nhận (`dictionary_crf_aligned` lúc khoá) — không có phép đo máy. Nay đo bằng hai trục của
    # nhat_quan_xuyen_cong: biến ↔ đề cương/bộ biến đã duyệt và công cụ thu thập ↔ từ điển. Lệch NHẬP LIỆU ⇒ BLOCK;
    # lệch phân tích / chưa đủ để so ⇒ REVIEW (không ký khoá được khi chưa biết từ điển có đúng đề cương không).
    try:
        import nhat_quan_xuyen_cong as NQ  # noqa: PLC0415

        tu_dien_nq = NQ._tu_dien(out_dir, study)
        truc_nq = [NQ._truc_bien_de_cuong(out_dir, study), NQ._truc_cong_cu(out_dir, study, tu_dien_nq)]
        # KHÔNG dùng `_muc_cao_nhat`: nó xếp «chưa đủ» dưới «khớp» (đúng cho một thông số có nhiều nơi khai), nên một
        # trục không đo được sẽ ra PASS. Ở đây: có trục lệch cứng ⇒ BLOCK; mọi trục đạt mới PASS; còn lại REVIEW.
        # G5 khoá DỮ LIỆU NHẬP: lệch PHÂN TÍCH của trục biến (biến phái sinh ngoài đề cương, calc chưa có công thức —
        # mức `lech_mem`) không làm sai mẫu nhập; G6 tự chặn biến phái sinh chưa duyệt và bảng trách nhiệm G5 vẫn liệt
        # kê nó ở việc chờ PI. Nên ở đây `lech_mem` của trục biến được coi là đạt CHO PHẠM VI NHẬP LIỆU (ghi rõ trong
        # bằng chứng); mọi mức khác ngoài `khop` (chưa đủ / cần xem) vẫn REVIEW.
        muc_nq = [t["muc"] for t in truc_nq]
        dat_nhap = [m == NQ.MUC_KHOP or (t["ma"] == "bien_de_cuong" and m == NQ.MUC_LECH_MEM)
                    for t, m in zip(truc_nq, muc_nq)]
        if NQ.MUC_LECH_CUNG in muc_nq:
            dong_bo_status = "BLOCK"
        elif all(dat_nhap):
            dong_bo_status = "PASS"
        else:
            dong_bo_status = "REVIEW"
        dong_bo_bang_chung = "; ".join(f"{t['ten']}: {t['muc']} — {t['ghi_chu']}" for t in truc_nq)
    except Exception as exc:  # noqa: BLE001 — không đo được ≠ đạt
        dong_bo_status, dong_bo_bang_chung = "REVIEW", f"không đo được ({type(exc).__name__}: {str(exc)[:120]})"
    automatic.append(
        _criterion(
            "G5-AUTO-11",
            "Từ điển nhập liệu ↔ đề cương/bộ biến đã duyệt ↔ phiếu thu thập đồng bộ (máy đo, không chỉ người xác nhận)",
            dong_bo_status,
            dong_bo_bang_chung[:900],
            "Chạy python3 tools/doi_chieu_bien_de_cuong.py --study <mã> và python3 tools/nhat_quan_xuyen_cong.py "
            "--study <mã>; sửa bản máy theo đề cương/bộ biến đã duyệt (hoặc chủ nhiệm duyệt sửa đề cương/bộ biến "
            "trước).",
        )
    )

    # ── G5-AUTO-12 / G5-AUTO-13 — đồng bộ biến xuyên cổng (bác sĩ duyệt 15/11/2026) ───────────────────────────────
    # Bản cũ chỉ kiểm dữ liệu ↔ từ điển (G5-AUTO-07b) — không kiểm từ điển có đúng MỤC TIÊU không: từ điển dựng từ bộ
    # mẫu chung vẫn qua, rồi SPSS/R báo «✓ khớp» trên bộ biến sai. REVIEW (không BLOCK): G5 chưa ký thì không READY,
    # G5 đã ký trước luật không bị hạ cấp (trạng thái LOCKED giữ nguyên).
    automatic.append(_tieu_chi_tu_dien_ma_tran(study, out_dir, checkpoint, dictionary_path, meta))
    automatic.append(_tieu_chi_phieu_hoi_dong(study, out_dir, meta))
    # THÊM 30/11/2026 (NTC-G5-6, bác sĩ duyệt): sai số nhập liệu được đo, không chỉ được tin.
    _sdv = _read_json(operational_path).get("source_data_verification")
    automatic.append(tieu_chi_sai_nhap_lieu(out_dir, meta, _sdv if isinstance(_sdv, Mapping) else {}, has_locked_data))
    # THÊM 08/12/2026 (G5-2026.3, bác sĩ duyệt «duyệt A»): NTC-G5-7 giữ mù · NTC-G5-8 thẩm định hệ thống.
    _ops_tho = _read_json(operational_path)
    _thiet_ke = str(GC.resolve_design_code(out_dir, default="")[0] or "").strip().lower()
    automatic.append(tieu_chi_giu_mu(study, out_dir, _thiet_ke, _ops_tho, lock, has_real_data, root))
    automatic.append(tieu_chi_tham_dinh_he_thong(_ops_tho, intake, has_real_data))
    # THÊM 15/12/2026 (DAMOCLES 2005): thử nghiệm có DSMB/DMC lưu sổ khuyến nghị trước khoá dữ liệu.
    automatic.append(tieu_chi_dmc(study, out_dir, _thiet_ke, meta, has_real_data))

    g5_approved = bool(
        checkpoint_path.exists()
        and GC.ledger_approved("G5", study, checkpoint_path, repo_root=root)
    )
    vai_ky = vai_da_ky_g5(study, checkpoint_path, root) if g5_approved else []
    automatic.append(
        _criterion(
            "G5-HUMAN-01",
            "Người quản trị dữ liệu/PI phê duyệt G5 gắn với hash checkpoint",
            "PASS" if g5_approved else "REVIEW",
            f"approval_ledger_G5={g5_approved}" + (f"; vai đã ký: {' + '.join(vai_ky)}" if vai_ky else ""),
            (
                "Người có thẩm quyền tự chạy approve_gate.py cho G5 sau khi đọc "
                "DATA_LOCK_memo và G5_QUALITY_REPORT; agent không tự phê duyệt."
            ),
        )
    )

    any_block = any(row["status"] == "BLOCK" for row in automatic)
    # VÁ 04/10/2026 (soát từng cổng G5): REVIEW sau khi đã khoá kỹ thuật (DMP mục sống còn ô trống, SDV chưa khai, SAP
    # ký lại sau khi nạp…) từng KHÔNG ảnh hưởng trạng thái ⇒ vẫn READY và ký được. Nay chặn ký (approve_gate chỉ
    # ký READY).
    # G5 đã ký trước luật mới không bị hạ cấp vì REVIEW (chỉ hiển thị).
    con_review = any(row["status"] == "REVIEW" for row in automatic if row["id"] != "G5-HUMAN-01")
    if any_block:
        status = STATUS_BLOCKED
    elif not lock_ok:
        status = STATUS_DRAFT
    elif g5_approved:
        status = STATUS_LOCKED
    elif con_review:
        status = STATUS_DRAFT_REVIEW
    else:
        status = STATUS_READY

    actions = [
        row["action"]
        for row in automatic
        if row["status"] != "PASS" and row.get("action")
    ]
    report: Dict[str, Any] = {
        "kind": "g5_quality_report",
        "study": study,
        "quality_contract_version": QUALITY_CONTRACT_VERSION,
        "status": status,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "automatic_criteria": automatic,
        "actions": list(dict.fromkeys(actions)),
        "standards_basis": list(STANDARDS_BASIS),
        "real_data_present": has_real_data,
        "technical_lock_valid": lock_ok,
        "human_approval_valid": g5_approved,
        "vai_da_ky": vai_ky,
        "dong_ky_du": {"DATA_MANAGER", "PI"} <= set(vai_ky),
        "release_rule": (
            "Chỉ PASS_G5_DATA_LOCKED khi khóa kỹ thuật hợp lệ và approval ledger "
            "G5 khớp hash; không tự phê duyệt."
        ),
        "disclaimer": "Cần bác sĩ kiểm chứng.",
    }

    if write:
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / REPORT_JSON).write_text(
            json.dumps(report, ensure_ascii=False, indent=2),
            encoding="utf-8", newline="\n"
        )
        _write_markdown(out_dir / REPORT_MD, report)
        meta_for_write = GC.ensure_study_meta(out_dir)
        meta_for_write["g5_quality_status"] = status
        real_lock = meta_for_write.get("real_data_lock")
        if isinstance(real_lock, dict):
            real_lock["g5_quality_status"] = status
        (out_dir / "study_meta.json").write_text(
            json.dumps(meta_for_write, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8", newline="\n"
        )

        # Không sửa checkpoint sau khi đã ký: sửa dù chỉ một byte sẽ làm ledger
        # G5 mất hiệu lực. Trước chữ ký, ghi trạng thái chất lượng để người duyệt
        # biết chính xác artifact mình sắp ký.
        if checkpoint and not g5_approved:
            checkpoint["quality_contract_version"] = QUALITY_CONTRACT_VERSION
            checkpoint["quality_gate"] = {
                "status": status,
                "report": REPORT_JSON,
                "technical_lock_valid": lock_ok,
                "human_approval_valid": False,
            }
            checkpoint["g5_status"] = (
                "LOCKED" if lock_ok else checkpoint.get("g5_status", "PENDING")
            )
            PF.ghi_checkpoint_giu_moc_sinh(checkpoint_path, json.dumps(checkpoint, ensure_ascii=False, indent=2))
    return report


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser(description="Chấm hợp đồng chất lượng G5.")
    parser.add_argument("--study", required=True, help="Mã đề tài")
    parser.add_argument("--no-write", action="store_true",
                        help="chỉ chấm và in, KHÔNG ghi báo cáo/checkpoint (đo trên checkout chính, 20/11/2026)")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    study = RDI._sanitize_study(args.study)
    report = evaluate_study(
        study,
        root / "exports" / study,
        repo_root=root,
        write=not args.no_write,
    )
    print(f"G5 quality status: {report['status']}")
    print(f"Report: exports/{study}/{REPORT_JSON}")
    return 0 if report["status"] != STATUS_BLOCKED else GC.EXIT_GUARDRAIL_FAIL


if __name__ == "__main__":
    import moi_truong_venv as _MV  # bảo đảm Python đủ thư viện: thiếu ⇒ chạy lại bằng ~/.ebm-venv (18/11/2026)
    _MV.dam_bao_moi_truong(__file__)
    raise SystemExit(main())
