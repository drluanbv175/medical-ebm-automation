#!/usr/bin/env python3
"""Guardrail: kiểm ĐỀ CƯƠNG THỐNG NHẤT (G10) có tuân thủ chuẩn skill không.

Chạy sau khi run_g10_assemble.py lắp ráp, TRƯỚC khi giao cho bác sĩ. Bắt các
lỗi liêm chính/cấu trúc mà mắt thường dễ bỏ sót:

R1. ĐỦ MỌI MỤC CẤP 1 của mẫu đề cương skill (templates/01) — số mục lấy từ
    skill_standards.DE_CUONG_SECTIONS (18 từ 06/09/2026; trước đó 16).
R2. Có Bảng trạng thái cổng G0-G9 (đủ 10 cổng skill) + Kết luận sẵn sàng (4 mốc).
R3. Mọi NHÃN dạng '[CẦN.../ĐÃ.../DỰ THẢO...]' phải là nhãn skill HỢP LỆ
    (không có nhãn tự chế sai chuẩn).
R4. KHÔNG trích PMID BỊA: mọi PMID xuất hiện phải truy được về checkpoint pipeline
    (G0 raw / G7 seed) HOẶC biên nhận xác minh ngoài-pipeline
    (`_bien-nhan-xac-minh-pmid.json`, hạn 180 ngày — mức bảo đảm tự-khai-có-dấu-vết,
    chỉ hạ FAIL→WARN). PMID không ở đâu cả = cờ đỏ citation washing.
R5. Có disclaimer 'Cần bác sĩ kiểm chứng'.
R6. KHÔNG nhồi số liệu KẾT QUẢ vào đề cương (đề cương = trước khi có dữ liệu):
    cảnh báo nếu thấy mẫu 'OR/RR/HR = <số> ... KTC 95%: <số>–<số>' với số cụ thể
    (khác tham số thiết kế α/power/N).
R7. Có danh mục bảng/hình chuẩn xuất bản: tối thiểu Bảng 1, Bảng 2, Hình 1, Hình 2
    và checklist caption/trục/đơn vị/n/95%CI để nối SAP → bản thảo.
R8. Có ma trận tuân thủ tiêu chuẩn quốc tế: reporting checklist đúng thiết kế
    (CONSORT/STROBE/...), ICH-GCP/IRB khi áp dụng, SAP, minh bạch và tái lập.
R9. Có bảng kiểm hoàn thành kỹ thuật: khóa phạm vi, phân biệt nguồn thông tin,
    đủ 10 bước, đủ bộ 16 đầu ra, kiểm định cuối và quy tắc chỉ ghi HOÀN THÀNH
    KỸ THUẬT khi mọi lỗi nghiêm trọng đã xử lý.
R10. Không tự tuyên bố “HOÀN THÀNH KỸ THUẬT” nếu chưa có đủ tín hiệu đời thực:
     IRB thật, SAP khóa, dữ liệu khóa, kết quả thật, gói liêm chính ký.
R11. Có danh sách thông tin còn thiếu và quyết định cần xác nhận: mỗi tín hiệu
     đời thực còn thiếu phải có ảnh hưởng, phương án an toàn và người quyết định.
R12. Có kiểm soát phiên bản và lịch sử thay đổi: phiên bản, ngày cập nhật, nguồn
     thay đổi và người phê duyệt/chủ nhiệm phải hiện rõ trong đầu ra chính.
R13. Có ma trận truy xuất mục tiêu-biến-công cụ-phân tích-bảng để đồng bộ
     protocol, CRF/codebook, SAP, bảng/hình và kết luận.
R14. Có ma trận bao phủ đủ MỌI thành phần protocol lõi (PROTOCOL_CORE_ITEMS —
     23 từ 06/09/2026; trước đó 20), không đánh đồng số tiêu đề với độ đầy đủ
     nội dung.
R15. Không có mâu thuẫn ngữ nghĩa nghiêm trọng giữa thiết kế, kết cục chính,
     CRF, cỡ mẫu và SAP.
R16. Có một gói quyết định hợp nhất liệt kê mọi trường khoa học còn thiếu.
R17. Không tự tuyên bố nội dung khoa học đầy đủ khi StudySpec vẫn thiếu quyết
     định cốt lõi hoặc còn lỗi ngữ nghĩa.
R18. (CẢNH BÁO, thêm 06/09/2026) Thiết kế có checklist đề cương theo mục (RCT →
     SPIRIT 2025, 34 mục/53 dòng từ bài E&E chính thức) phải in đủ bảng item;
     thiết kế không có checklist như vậy (quan sát) hoặc kho chưa có danh mục
     (PRISMA-P) ghi N/A — không bịa.

Trả về report dict{passed, errors[], warnings[], checks{}}. Lỗi R1-R5, R7-R17 = ĐỎ
(passed=False). R6 = cảnh báo (không chặn, vì một số tham số giả định hợp lệ).

Dùng: python3 tools/check_de_cuong.py --study <MÃ>   (hoặc import validate()).
"""

from __future__ import annotations

import argparse
import datetime as _dt
import json
import re
import sys

# Windows: stdout mặc định cp1252 giết print() tiếng Việt — ép UTF-8 (chốt BH55/R4)
import sys as _sys_r4
from pathlib import Path
from typing import Dict, List, Set

for _s_r4 in (_sys_r4.stdout, _sys_r4.stderr):
    try:
        _s_r4.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

BASE = Path(__file__).resolve().parents[1]
TOOLS = BASE / "tools"
sys.path.insert(0, str(TOOLS))

import han_bien_nhan_de_tai as HB  # noqa: E402 — 14/12/2026: hạn biên nhận chỉ chặn khi khoá đề tài
import research_study_spec as RS  # noqa: E402
import skill_standards as S  # noqa: E402

try:  # cùng tinh thần rào của R18: thiếu module ⇒ luật dùng nó báo N/A, không sập cả bộ kiểm
    import protocol_checklist_items as PCI  # noqa: E402
except ImportError:  # pragma: no cover
    PCI = None

# Nhãn "trông giống marker": mở ngoặc vuông + bắt đầu bằng các từ khoá này.
_MARKER_WORD_RE = re.compile(r"\[\s*(CẦN|ĐÃ|DỰ THẢO|CHƯA)\b[^\]]*\]")
# THÊM 2026-07-06: "[CẦN — giải thích tự do]" (CẦN + em-dash + văn bản) là quy
# ước CHÚ THÍCH TỰ DO đã dùng phổ biến (118+ chỗ) khắp G0-G9 — KHÁC với 6 nhãn
# TRẠNG THÁI cố định của S.VALID_STATUS_TAGS (vd "[CẦN BỔ SUNG]"). R3 trước đây
# coi CẢ HAI loại là "nhãn" và chỉ chấp nhận 6 nhãn cố định, nên MỌI chú thích
# tự do (rất phổ biến, hợp lệ, không phải "nhãn tự chế sai chuẩn" mà R3 muốn
# bắt) đều bị báo lỗi — phát hiện qua chạy thật G0→G10 thiết kế chẩn đoán
# (n_auc's formula_used message) khiến G10 CRASH thật lần đầu tiên đề tài loại
# này chạy hết pipeline. Chỉ "CẦN —" dùng quy ước này (grep xác nhận ĐÃ/DỰ
# THẢO/CHƯA không có biến thể em-dash tự do nào trong codebase).
_FREEFORM_CAN_RE = re.compile(r"^\[CẦN\s+—\s+.+\]$")
# PMID trong văn bản: 'PMID: 12345' hoặc '[PMID:12345]' hoặc 'PMID 12345'.
_PMID_RE = re.compile(r"PMID[:\s]*?(\d{5,9})")
# Mẫu số liệu KẾT QUẢ (chỉ xuất hiện ở phần kết quả, KHÔNG phải tham số thiết kế).
# Sửa #3: mở rộng để bắt nhiều dạng hơn — nhưng CHỈ dạng đặc thù kết quả để
# tránh báo nhầm tham số thiết kế (α=0.05, p=0.50 prevalence, power=0.80).
_RESULT_PATTERNS = [
    # Đo lường hiệu ứng + KTC/CI có số: 'OR = 1.9 (KTC 95%: 1.2-3.1)', 'aOR 2,3 CI'
    re.compile(r"\b(?:OR|RR|HR|aOR|aHR|SMD|MD)\b\s*[=:]?\s*\d+[.,]\d+.{0,40}?(?:KTC|CI|95\s*%)",
               re.IGNORECASE),
    # p-value rất nhỏ (p<0.001, p = 0,0001) — không bao giờ là tham số thiết kế.
    re.compile(r"\bp\s*[<>=]\s*0[.,]0{2,}\d*", re.IGNORECASE),
    # Tỷ lệ % kèm KTC/CI (kết quả tỷ lệ hiện mắc thật): '61,95% (KTC 95%: 53-70)'
    re.compile(r"\d+[.,]\d+\s*%\s*\(?\s*(?:KTC|CI|95\s*%)", re.IGNORECASE),
]
_DISPLAY_REQUIRED_ITEMS = ("Bảng 1", "Bảng 2", "Hình 1", "Hình 2")
_DISPLAY_REQUIRED_TERMS = ("caption", "trục", "đơn vị", "n", "95% CI")
_COMPLIANCE_REQUIRED_TERMS = (
    "CONSORT", "STROBE", "ICH-GCP", "GCP", "IRB", "SAP",
    "data availability", "code availability", "COI", "AI disclosure",
    "minh bạch", "tái lập",
)
_TECHNICAL_COMPLETION_TERMS = (
    "Nội dung đã được khóa",
    "Phân biệt nguồn thông tin",
    "Quy trình 10 bước",
    "Bộ đầu ra bắt buộc",
    "Kiểm định cuối trước khi ký",
    "Cấu trúc báo cáo cuối",
    "HOÀN THÀNH KỸ THUẬT",
)
_COMPLETION_CLAIM_RE = re.compile(
    r"(?im)^\s*(?:[-*]\s*)?"
    r"(?:kết luận[^:\n]{0,80}|trạng thái[^:\n]{0,80}|verdict|final status|decision)"
    r"\s*[:：-]\s*(?!CHƯA\b)(?:ĐÃ\s*)?HOÀN THÀNH KỸ THUẬT\b"
)
_COMPLETION_REQUIRED_SIGNALS = (
    "irb_approved", "sap_locked", "db_locked", "results_final",
    "peer_review_approved", "integrity_signed",
)
_MISSING_INFO_REQUIRED_TERMS = (
    "Thông tin còn thiếu", "Ảnh hưởng", "Phương án an toàn", "Người quyết định",
)
_DOCUMENT_CONTROL_REQUIRED_TERMS = (
    "Phiên bản tài liệu",
    "Ngày tạo/cập nhật",
    "Nguồn thay đổi",
    "Người phê duyệt/chủ nhiệm",
    "Nhật ký thay đổi",
)
_TRACEABILITY_REQUIRED_TERMS = (
    "Mục tiêu/câu hỏi",
    "Biến/kết cục",
    "Công cụ/nguồn dữ liệu",
    "Phân tích định trước",
    "Bảng/hình đầu ra",
    "Cổng nguồn",
)


def _meta_co_lop_phu(out_dir: Path, meta: Dict) -> Dict:
    """study_meta + quyết định đã chốt ở cổng trước (chỉ lấp khoá trống) — cùng hàm bộ lắp/cổng G10 dùng."""
    try:
        import quyet_dinh_da_chot as QD  # noqa: PLC0415

        moi, _ = QD.lop_phu(meta if isinstance(meta, dict) else {}, out_dir)
        return moi
    except Exception as exc:  # noqa: BLE001 — không rút được ⇒ chấm trên study_meta thô (cổng vẫn báo ô thiếu)
        print(f"  ⚠ Không rút được quyết định đã chốt: {type(exc).__name__}: {exc}", file=sys.stderr)
        return meta if isinstance(meta, dict) else {}


def _load_json(path: Path) -> Dict:
    try:
        if path.exists():
            return json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return {}
    return {}


def _load_checkpoints(out_dir: Path) -> Dict[str, Dict]:
    cps: Dict[str, Dict] = {}
    for g in range(11):
        p = out_dir / f"G{g}_checkpoint.json"
        if p.exists():
            cps[f"G{g}"] = _load_json(p)
    return cps


def _raw_pmids(out_dir: Path) -> Set[str]:
    """PMID có NGUỒN THẬT = truy hồi từ PubMed (G0_pubmed_raw.json) mà thôi.

    Sửa #1/#2: chỉ những PMID này mới là 'đã đối chiếu nguồn'. KHÔNG gộp seed."""
    raw: Set[str] = set()
    g0raw = out_dir / "G0_pubmed_raw.json"
    if g0raw.exists():
        try:
            raw |= _harvest_pmids_from_obj(json.loads(g0raw.read_text(encoding="utf-8")))
        except (json.JSONDecodeError, OSError):
            pass
    return raw


def _seed_pmids(out_dir: Path) -> Set[str]:
    """PMID 'hạt giống' = có trong checkpoint (G7 seed, v.v.) nhưng CHƯA chắc đối
    chiếu PubMed raw. Tách riêng để không tự chứng nhận là 'đã truy nguồn'."""
    seed: Set[str] = set()
    for g in range(11):
        p = out_dir / f"G{g}_checkpoint.json"
        if p.exists():
            try:
                seed |= _harvest_pmids_from_obj(json.loads(p.read_text(encoding="utf-8")))
            except (json.JSONDecodeError, OSError):
                pass
    return seed


BIEN_NHAN_XAC_MINH = "_bien-nhan-xac-minh-pmid.json"
# Hạn dùng biên nhận = 180 ngày, ĐÚNG bậc "tồn tại + metadata" của sổ xác minh
# nguồn (so_xac_minh_nguon). Biên nhận KHÔNG bảo đảm trạng thái RÚT BÀI (bậc
# 30 ngày, kiểm bằng chuỗi 3 tầng riêng) và không được tự chứng nhận vĩnh viễn.
# 14/12/2026 (bác sĩ): hạn này CHỈ chặn khi khoá đề tài (`han_bien_nhan_de_tai`);
# trước đó biên nhận quá hạn vẫn được tính, kèm ghi chú.
BIEN_NHAN_HAN_NGAY = 180


def _receipt_pmids(out_dir: Path):
    """PMID có BIÊN NHẬN xác minh NGOÀI pipeline (kênh MCP/tra tay có ghi vết).

    Vì sao tồn tại (vá 2026-08-30, họ BH08): trích dẫn phương pháp luận
    (STROBE, COSMIN, I-CVI...) vào đề cương qua vòng tổng quan/bình duyệt được
    xác minh sống nhưng KHÔNG đi qua phép tra của run_g0_auto, nên vắng mặt
    trong G0_pubmed_raw.json — R4 cũ gắn nhãn "nghi bịa" cho toàn bộ nhóm này,
    tức biến "xác minh không để lại biên nhận máy-đọc" thành "bịa". Nay kênh
    ngoài-pipeline để biên nhận ở BIEN_NHAN_XAC_MINH (mỗi mục: pmid · ngày ·
    kênh · tiêu đề tuỳ chọn). Mức bảo đảm là TỰ KHAI CÓ DẤU VẾT — thấp hơn
    raw-PubMed — nên chỉ hạ FAIL→WARN, KHÔNG bao giờ thành PASS im lặng.

    Trả (hợp_lệ, hết_hạn, số_mục_hỏng). Mục thiếu pmid/ngày hay ngày không đọc
    được ⇒ đếm vào số_mục_hỏng, KHÔNG lặng lẽ tính hợp lệ (fail-closed).
    """
    valid: Set[str] = set()
    expired: Set[str] = set()
    invalid = 0
    p = out_dir / BIEN_NHAN_XAC_MINH
    if not p.exists():
        return valid, expired, invalid
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return valid, expired, 1
    for muc in data.get("muc", []) if isinstance(data, dict) else []:
        pmid = str(muc.get("pmid", "")).strip() if isinstance(muc, dict) else ""
        ngay = str(muc.get("ngay", "")).strip() if isinstance(muc, dict) else ""
        if not re.fullmatch(r"\d{5,9}", pmid):
            invalid += 1
            continue
        try:
            d = _dt.date.fromisoformat(ngay)
        except ValueError:
            invalid += 1
            continue
        if (_dt.date.today() - d).days > BIEN_NHAN_HAN_NGAY:
            expired.add(pmid)
        else:
            valid.add(pmid)
    return valid, expired, invalid


def _a12_pmids(out_dir: Path) -> Set[str]:
    """PMID đã PHÂN GIẢI metadata gốc qua cổng A12 — `check_citation_metadata.py` tra PubMed EFetch và ghi
    A12_METADATA_RECEIPT.json (có chữ ký; G7/G8/G9/G10 kiểm chữ ký + độ phủ qua citation_verification_ok).

    THÊM 05/10/2026 (soát từng cổng G10 — lộ khi chạy chuỗi THẬT tới G10): nguồn THẬT ngang raw G0 (cùng PubMed, máy
    tra). R4 cũ chỉ biết raw G0 + seed checkpoint + biên nhận tự khai ⇒ PMID chủ nhiệm thêm vào đề cương và ĐÃ được
    A12 xác minh vẫn bị gắn «nghi bịa» — đề cương đúng không bao giờ qua guardrail."""
    try:
        data = json.loads((out_dir / "A12_METADATA_RECEIPT.json").read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return set()
    md = data.get("metadata") if isinstance(data, dict) else None
    if not isinstance(md, dict):
        return set()
    return {str(k) for k, v in md.items()
            if isinstance(v, dict) and v.get("status") == "resolved" and re.fullmatch(r"\d{5,9}", str(k))}


def _a12_chua_tra_duoc(out_dir: Path) -> Set[str]:
    """PMID mà lượt A12 gần nhất KHÔNG tra được (trạng thái «unknown_*»: lỗi gọi PubMed, chế độ giả, thiếu email).

    17/11/2026 (giả lập trên khung BTM): mạng tới NCBI không thông lúc chạy A12 ⇒ biên nhận ghi «unknown» cho cả 26 PMID
    nhưng R4 vẫn gắn 6 PMID thật (KDIGO 2022/2024, ADA 2026…) là «nghi bịa». «Không đo được» khác «có vấn đề»: nhóm này
    vẫn CHẶN (chưa xác minh) nhưng thông điệp nói đúng nguyên nhân và cách gỡ (chạy lại A12)."""
    try:
        data = json.loads((out_dir / "A12_METADATA_RECEIPT.json").read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return set()
    md = data.get("metadata") if isinstance(data, dict) else None
    if not isinstance(md, dict):
        return set()
    return {str(k) for k, v in md.items()
            if isinstance(v, dict) and str(v.get("status") or "").startswith("unknown")}


def _harvest_pmids_from_obj(obj) -> Set[str]:
    """Đệ quy gom mọi chuỗi số 5-9 chữ số nằm ở key/giá trị liên quan 'pmid'."""
    out: Set[str] = set()

    def walk(o, key_hint=""):
        if isinstance(o, dict):
            for k, v in o.items():
                walk(v, str(k).lower())
        elif isinstance(o, list):
            for v in o:
                walk(v, key_hint)
        else:
            s = str(o)
            if "pmid" in key_hint and re.fullmatch(r"\d{5,9}", s):
                out.add(s)
            # Chuỗi có 'PMID: 12345'
            for m in _PMID_RE.finditer(s):
                out.add(m.group(1))
    walk(obj)
    return out


def validate(md_path, out_dir) -> Dict:
    """Kiểm 1 file đề cương .md. Trả report dict."""
    md_path = Path(md_path)
    out_dir = Path(out_dir)
    text = md_path.read_text(encoding="utf-8")

    errors: List[str] = []
    warnings: List[str] = []
    checks: Dict[str, str] = {}

    # R1 — đủ mọi mục cấp 1 (số mục = len(DE_CUONG_SECTIONS); 18 từ 06/09/2026).
    # Khoá kiểm đổi tên "R1_16_sections" → "R1_sections" cùng ngày: tên cũ ghim
    # con số vào hợp đồng, nên lần đổi khuôn nào cũng phải đổi tên khoá — sai chỗ.
    n_sections = len(S.DE_CUONG_SECTIONS)
    missing_sections = []
    for num, title, _sub in S.DE_CUONG_SECTIONS:
        # Heading dạng "# {num}. {title}" — khớp linh hoạt dấu cách.
        pat = re.compile(rf"^#\s*{re.escape(num)}\.\s*{re.escape(title)}",
                         re.MULTILINE)
        if not pat.search(text):
            missing_sections.append(f"{num}. {title}")
    if missing_sections:
        errors.append(f"R1 THIẾU MỤC ĐỀ CƯƠNG: {', '.join(missing_sections)}")
        checks["R1_sections"] = (
            f"FAIL (thiếu {len(missing_sections)}/{n_sections} mục)"
        )
    else:
        checks["R1_sections"] = f"PASS (đủ {n_sections} mục)"

    # R2 — bảng cổng + kết luận sẵn sàng.
    n_skill_gates_in_table = sum(
        1 for sg in S.SKILL_GATES if re.search(rf"\|\s*{sg}\s*\|", text)
    )
    has_readiness = all(
        milestone[0] in text for milestone in S.READINESS_MILESTONES
    )
    if n_skill_gates_in_table < len(S.SKILL_GATES):
        errors.append(
            f"R2 BẢNG CỔNG thiếu: chỉ thấy {n_skill_gates_in_table}/"
            f"{len(S.SKILL_GATES)} cổng skill.")
        checks["R2_gate_table"] = f"FAIL ({n_skill_gates_in_table}/10 cổng)"
    elif not has_readiness:
        errors.append("R2 THIẾU đủ 4 mốc kết luận sẵn sàng.")
        checks["R2_gate_table"] = "FAIL (thiếu mốc sẵn sàng)"
    else:
        checks["R2_gate_table"] = "PASS (10 cổng + 4 mốc)"

    # R3 — nhãn hợp lệ.
    bad_tags = set()
    for m in _MARKER_WORD_RE.finditer(text):
        tag = m.group(0).strip()
        if S.is_valid_status_tag(tag):
            continue
        if _FREEFORM_CAN_RE.match(tag):
            continue
        bad_tags.add(tag)
    if bad_tags:
        errors.append("R3 NHÃN KHÔNG HỢP LỆ (không thuộc bộ nhãn skill): "
                      + "; ".join(sorted(bad_tags)[:10]))
        checks["R3_valid_tags"] = f"FAIL ({len(bad_tags)} nhãn lạ)"
    else:
        checks["R3_valid_tags"] = "PASS"

    # R4 — PMID truy nguồn (sửa #1/#2: tách raw-PubMed thật vs seed-only;
    # sửa 2026-08-30: thêm tầng BIÊN NHẬN ngoài-pipeline, họ BH08 — trước đó
    # trích dẫn phương pháp luận đã xác minh sống qua kênh MCP vẫn bị gắn
    # "nghi bịa" chỉ vì kênh đó không để lại dấu vết mà R4 đọc được).
    raw = _raw_pmids(out_dir)          # nguồn THẬT (đã truy hồi PubMed)
    # 05/10/2026: PMID đã phân giải metadata qua A12 (máy tra PubMed, có chữ ký) cũng là nguồn THẬT.
    raw = raw | _a12_pmids(out_dir)
    seed = _seed_pmids(out_dir)        # chỉ có trong checkpoint (chưa chắc đối chiếu raw)
    receipt, receipt_expired, receipt_invalid = _receipt_pmids(out_dir)
    doc_pmids = {m.group(1) for m in _PMID_RE.finditer(text)}
    # 14/12/2026 (bác sĩ, `han_bien_nhan_de_tai`): biên nhận QUÁ HẠN chỉ mất hiệu lực khi khoá đề tài; trong thời gian
    # thực hiện đề tài vẫn tính là biên nhận (mức TỰ KHAI CÓ DẤU VẾT như mọi biên nhận) kèm ghi chú — không «nghi bịa».
    gia_han = sorted((doc_pmids & receipt_expired) - receipt) if not HB.dang_ap_han() else []
    if gia_han:
        receipt = receipt | set(gia_han)
        warnings.append(HB.ghi_chu_qua_han(
            f"R4 GHI CHÚ: {len(gia_han)} PMID có biên nhận xác minh QUÁ HẠN {BIEN_NHAN_HAN_NGAY} ngày "
            f"({', '.join(gia_han[:10])})"))
    # 06/10/2026 (CHUNG-H): bài chuẩn đề cương do HỆ chèn (SPIRIT 2025/PRISMA-P 2015) có nguồn — không phải «nghi bịa».
    chuan_he_thong = PCI.pmid_tai_lieu_chuan() if PCI is not None else frozenset()
    he_thong = sorted((doc_pmids & chuan_he_thong) - raw - seed - receipt)
    khong_nguon = doc_pmids - raw - seed - receipt - set(he_thong)
    chua_tra = sorted(khong_nguon & _a12_chua_tra_duoc(out_dir))  # A12 lỗi gọi — chưa đo được, KHÔNG phải bịa
    fabricated = sorted(khong_nguon - set(chua_tra))  # không ở đâu cả, A12 cũng không báo lỗi gọi → nghi bịa
    seed_only = sorted((doc_pmids & seed) - raw)  # ở seed nhưng KHÔNG ở raw
    receipt_only = sorted((doc_pmids & receipt) - raw - seed)  # chỉ biên nhận
    expired_hit = sorted((doc_pmids & receipt_expired) - raw - seed - receipt)
    raw_verified = sorted(doc_pmids & raw)
    if receipt_invalid:
        warnings.append(
            f"R4 CẢNH BÁO: {BIEN_NHAN_XAC_MINH} có {receipt_invalid} mục hỏng "
            "(thiếu/sai pmid hoặc ngày) — các mục đó KHÔNG được tính là đã xác minh.")
    if fabricated:
        _exp_note = (
            f" (riêng {len(expired_hit)} PMID có biên nhận nhưng ĐÃ QUÁ HẠN "
            f"{BIEN_NHAN_HAN_NGAY} ngày — xác minh lại rồi ghi biên nhận mới: "
            f"{', '.join(expired_hit[:5])})" if expired_hit else "")
        errors.append(
            f"R4 PMID KHÔNG TRUY ĐƯỢC VỀ BẤT KỲ NGUỒN NÀO (nghi bịa): "
            f"{', '.join(fabricated[:10])}.{_exp_note}")
        checks["R4_pmid_traceable"] = f"FAIL ({len(fabricated)} PMID không nguồn)"
    if chua_tra:
        errors.append(
            f"R4 PMID CHƯA XÁC MINH ĐƯỢC — lượt A12 gần nhất không tra được PubMed (lỗi mạng/khoá/chế độ giả), chưa "
            f"thể kết luận bịa: {', '.join(chua_tra[:10])}. Chạy lại A12 khi có mạng rồi kiểm lại.")
        checks["R4_pmid_traceable"] = (checks.get("R4_pmid_traceable", "") + " · " if fabricated else "") + (
            f"FAIL ({len(chua_tra)} PMID chưa xác minh được — A12 lỗi gọi)")
    if not (fabricated or chua_tra):
        if seed_only or receipt_only or he_thong:
            if he_thong:
                warnings.append(
                    f"R4 GHI CHÚ: {len(he_thong)} PMID là bài chuẩn đề cương do hệ thống chèn (SPIRIT 2025/"
                    f"PRISMA-P 2015 — nguồn đã xác minh trong protocol_checklist_items): {', '.join(he_thong)}. Vẫn "
                    "phải chạy A12 (kiểm rút bài + metadata) trên các PMID này trước khi phát hành (G10-AUTO-05).")
            # KHÔNG fail, nhưng PHẢI cảnh báo rõ từng mức bảo đảm — không được báo
            # 'đều truy được' như cũ (bug tự-chứng-nhận).
            if seed_only:
                warnings.append(
                    f"R4 CẢNH BÁO: {len(seed_only)}/{len(doc_pmids)} PMID chỉ có trong "
                    f"'seed' checkpoint, CHƯA đối chiếu PubMed raw ({len(raw)} PMID raw "
                    f"thật): {', '.join(seed_only[:10])}. Có thể là seed MỒ CÔI từ đề tài "
                    "khác — bác sĩ PHẢI kiểm chứng từng PMID (nối `kiem-chung-trich-dan`) "
                    "trước khi đưa vào TLTK.")
            if receipt_only:
                warnings.append(
                    f"R4 CẢNH BÁO: {len(receipt_only)}/{len(doc_pmids)} PMID truy được "
                    f"qua BIÊN NHẬN ngoài-pipeline ({BIEN_NHAN_XAC_MINH}) — mức bảo đảm "
                    "TỰ KHAI CÓ DẤU VẾT (khác raw-PubMed), và biên nhận KHÔNG bảo đảm "
                    "trạng thái rút bài (kiểm chuỗi 3 tầng riêng): "
                    f"{', '.join(receipt_only[:10])}.")
            checks["R4_pmid_traceable"] = (
                f"WARN ({len(raw_verified)} đối chiếu raw, {len(seed_only)} chỉ-seed, "
                f"{len(receipt_only)} biên-nhận cần bác sĩ kiểm, {len(he_thong)} chuẩn đề cương của hệ thống)")
        else:
            checks["R4_pmid_traceable"] = (
                f"PASS ({len(raw_verified)}/{len(doc_pmids)} PMID đối chiếu PubMed raw)")

    # R5 — disclaimer.
    if "kiểm chứng" not in text.lower():
        errors.append("R5 THIẾU disclaimer 'Cần bác sĩ kiểm chứng'.")
        checks["R5_disclaimer"] = "FAIL"
    else:
        checks["R5_disclaimer"] = "PASS"

    # R6 — cảnh báo số liệu kết quả (không chặn; mở rộng mẫu — sửa #3).
    result_hits = []
    for pat in _RESULT_PATTERNS:
        result_hits.extend(pat.findall(text))
    if result_hits:
        warnings.append(
            f"R6 CẢNH BÁO: thấy {len(result_hits)} mẫu số liệu KẾT QUẢ (OR/RR/HR+CI, "
            "p<0.00x, hoặc %+KTC) trong ĐỀ CƯƠNG — đề cương là TRƯỚC khi có dữ "
            "liệu, kiểm lại xem có số liệu thật/bịa lọt vào không.")
        checks["R6_no_results"] = f"WARN ({len(result_hits)} mẫu)"
    else:
        checks["R6_no_results"] = "PASS"

    # R7 — danh mục bảng/hình và checklist trình bày đồ thị.
    has_display_section = re.search(
        r"^#\s*Danh mục bảng và hình chuẩn xuất bản\b", text, re.MULTILINE)
    missing_display_items = [
        item for item in _DISPLAY_REQUIRED_ITEMS
        if not re.search(rf"\|\s*{re.escape(item)}\s*\|", text)
    ]
    lowered = text.lower()
    missing_terms = [
        term for term in _DISPLAY_REQUIRED_TERMS
        if term.lower() not in lowered
    ]
    if not has_display_section:
        errors.append("R7 THIẾU mục 'Danh mục bảng và hình chuẩn xuất bản'.")
        checks["R7_display_items"] = "FAIL (thiếu mục bảng/hình)"
    elif missing_display_items:
        errors.append("R7 DANH MỤC BẢNG/HÌNH thiếu: "
                      + ", ".join(missing_display_items))
        checks["R7_display_items"] = (
            f"FAIL (thiếu {len(missing_display_items)} mục bắt buộc)")
    elif missing_terms:
        errors.append("R7 CHECKLIST HÌNH/BẢNG thiếu thuật ngữ bắt buộc: "
                      + ", ".join(missing_terms))
        checks["R7_display_items"] = (
            f"FAIL (thiếu {len(missing_terms)} tiêu chí)")
    else:
        checks["R7_display_items"] = "PASS (Bảng 1/2 + Hình 1/2 + checklist)"

    # R8 — ma trận tuân thủ quốc tế và khả năng tái lập.
    has_compliance_section = re.search(
        r"^#\s*Ma trận tuân thủ tiêu chuẩn quốc tế\b", text, re.MULTILINE)
    missing_compliance_terms = [
        term for term in _COMPLIANCE_REQUIRED_TERMS
        if term.lower() not in lowered
    ]
    if not has_compliance_section:
        errors.append("R8 THIẾU mục 'Ma trận tuân thủ tiêu chuẩn quốc tế'.")
        checks["R8_international_compliance"] = "FAIL (thiếu ma trận)"
    elif missing_compliance_terms:
        errors.append("R8 MA TRẬN TUÂN THỦ thiếu thuật ngữ bắt buộc: "
                      + ", ".join(missing_compliance_terms))
        checks["R8_international_compliance"] = (
            f"FAIL (thiếu {len(missing_compliance_terms)} tiêu chí)")
    else:
        checks["R8_international_compliance"] = (
            "PASS (reporting + ICH-GCP/IRB + SAP + transparency + reproducibility)")

    # R9 — bảng kiểm hoàn thành kỹ thuật theo đặc tả vận hành.
    has_completion_section = re.search(
        r"^#\s*Bảng kiểm hoàn thành kỹ thuật\b", text, re.MULTILINE)
    missing_completion_terms = [
        term for term in _TECHNICAL_COMPLETION_TERMS
        if term.lower() not in lowered
    ]
    missing_steps = [
        step_id for step_id, _name, _criterion in S.RESEARCH_COMPLETION_STEPS
        if not re.search(rf"\|\s*{re.escape(step_id)}\s*\|", text)
    ]
    missing_outputs = [
        item for item in S.RESEARCH_OUTPUT_PACKAGE_ITEMS
        if item.lower() not in lowered
    ]
    missing_final_checks = [
        item for item in S.FINAL_TECHNICAL_CHECKS
        if item.lower() not in lowered
    ]
    if not has_completion_section:
        errors.append("R9 THIẾU mục 'Bảng kiểm hoàn thành kỹ thuật'.")
        checks["R9_technical_completion"] = "FAIL (thiếu bảng kiểm)"
    elif missing_completion_terms:
        errors.append("R9 BẢNG KIỂM HOÀN THÀNH thiếu mục bắt buộc: "
                      + ", ".join(missing_completion_terms))
        checks["R9_technical_completion"] = (
            f"FAIL (thiếu {len(missing_completion_terms)} mục lõi)")
    elif missing_steps:
        errors.append("R9 THIẾU bước quy trình: " + ", ".join(missing_steps))
        checks["R9_technical_completion"] = (
            f"FAIL (thiếu {len(missing_steps)} bước)")
    elif missing_outputs:
        errors.append("R9 THIẾU tài liệu đầu ra bắt buộc: "
                      + "; ".join(missing_outputs[:5]))
        checks["R9_technical_completion"] = (
            f"FAIL (thiếu {len(missing_outputs)} đầu ra)")
    elif missing_final_checks:
        errors.append("R9 THIẾU câu hỏi kiểm định cuối: "
                      + "; ".join(missing_final_checks[:5]))
        checks["R9_technical_completion"] = (
            f"FAIL (thiếu {len(missing_final_checks)} kiểm định)")
    else:
        checks["R9_technical_completion"] = (
            "PASS (10 bước + 16 đầu ra + kiểm định cuối + quy tắc hoàn thành)")

    # R10 — chống tự tuyên bố hoàn thành kỹ thuật khi cổng đời thực chưa đủ.
    completion_claims = [m.group(0).strip() for m in _COMPLETION_CLAIM_RE.finditer(text)]
    cps = _load_checkpoints(out_dir)
    meta = _load_json(out_dir / "study_meta.json")
    signals = S.real_world_signals(cps, meta, out_dir=out_dir)  # 06/10/2026: chấm đúng thư mục đề tài đang kiểm
    missing_signals = [s for s in _COMPLETION_REQUIRED_SIGNALS if not signals.get(s)]
    if completion_claims and missing_signals:
        errors.append(
            "R10 TỰ TUYÊN BỐ HOÀN THÀNH KỸ THUẬT khi thiếu tín hiệu đời thực: "
            + ", ".join(missing_signals)
            + ". Chỉ được ghi 'CHƯA HOÀN THÀNH KỸ THUẬT' hoặc mô tả điều kiện còn thiếu.")
        checks["R10_no_false_completion"] = (
            f"FAIL ({len(completion_claims)} tuyên bố, thiếu {len(missing_signals)} tín hiệu)")
    elif completion_claims:
        checks["R10_no_false_completion"] = (
            "PASS (có tuyên bố hoàn thành và đủ tín hiệu đời thực)")
    else:
        checks["R10_no_false_completion"] = (
            "PASS (không tự tuyên bố hoàn thành kỹ thuật)")

    # R11 — bảng thông tin còn thiếu/cần xác nhận để bác sĩ biết điểm chặn.
    has_missing_info_section = re.search(
        r"^#\s*Danh sách thông tin còn thiếu và quyết định cần xác nhận\b",
        text, re.MULTILINE)
    missing_info_terms = [
        term for term in _MISSING_INFO_REQUIRED_TERMS if term.lower() not in lowered
    ]
    missing_signal_rows = [
        s for s in missing_signals if f"`{s}`".lower() not in lowered
    ]
    if not has_missing_info_section:
        errors.append(
            "R11 THIẾU mục 'Danh sách thông tin còn thiếu và quyết định cần xác nhận'.")
        checks["R11_missing_information"] = "FAIL (thiếu bảng thiếu sót)"
    elif missing_info_terms:
        errors.append("R11 BẢNG THIẾU SÓT thiếu cột/thuật ngữ bắt buộc: "
                      + ", ".join(missing_info_terms))
        checks["R11_missing_information"] = (
            f"FAIL (thiếu {len(missing_info_terms)} thuật ngữ)")
    elif missing_signal_rows:
        errors.append(
            "R11 BẢNG THIẾU SÓT chưa liệt kê tín hiệu đời thực còn thiếu: "
            + ", ".join(missing_signal_rows))
        checks["R11_missing_information"] = (
            f"FAIL (thiếu {len(missing_signal_rows)} tín hiệu)")
    else:
        checks["R11_missing_information"] = (
            "PASS (thiếu sót/cổng chờ được liệt kê với ảnh hưởng và phương án an toàn)")

    # R12 — tài liệu chính phải có audit trail phiên bản/ngày/thay đổi.
    has_document_control_section = re.search(
        r"^#\s*Kiểm soát phiên bản và lịch sử thay đổi\b",
        text, re.MULTILINE)
    missing_document_terms = [
        term for term in _DOCUMENT_CONTROL_REQUIRED_TERMS if term.lower() not in lowered
    ]
    if not has_document_control_section:
        errors.append(
            "R12 THIẾU mục 'Kiểm soát phiên bản và lịch sử thay đổi'.")
        checks["R12_document_control"] = "FAIL (thiếu audit trail phiên bản)"
    elif missing_document_terms:
        errors.append("R12 KIỂM SOÁT PHIÊN BẢN thiếu thuật ngữ bắt buộc: "
                      + ", ".join(missing_document_terms))
        checks["R12_document_control"] = (
            f"FAIL (thiếu {len(missing_document_terms)} thuật ngữ)")
    else:
        checks["R12_document_control"] = (
            "PASS (phiên bản/ngày/nguồn thay đổi/người duyệt/nhật ký hiện rõ)")

    # R13 — đồng bộ mục tiêu -> biến/công cụ -> phân tích -> bảng/hình -> kết luận.
    has_traceability_section = re.search(
        r"^#\s*Ma trận truy xuất mục tiêu-biến-công cụ-phân tích-bảng\b",
        text, re.MULTILINE)
    traceability_text = ""
    if has_traceability_section:
        after_heading = text[has_traceability_section.end():]
        next_section = re.search(r"^#\s+", after_heading, re.MULTILINE)
        traceability_text = (
            after_heading[:next_section.start()] if next_section else after_heading
        )
    traceability_header = ""
    if traceability_text:
        header_match = re.search(
            r"^\|\s*Mục tiêu/câu hỏi\s*\|.*$",
            traceability_text,
            re.MULTILINE,
        )
        traceability_header = header_match.group(0) if header_match else ""
    traceability_header_lowered = traceability_header.lower()
    missing_traceability_terms = [
        term for term in _TRACEABILITY_REQUIRED_TERMS
        if term.lower() not in traceability_header_lowered
    ]
    if not has_traceability_section:
        errors.append(
            "R13 THIẾU mục 'Ma trận truy xuất mục tiêu-biến-công cụ-phân tích-bảng'.")
        checks["R13_traceability_matrix"] = "FAIL (thiếu ma trận truy xuất)"
    elif missing_traceability_terms:
        errors.append("R13 MA TRẬN TRUY XUẤT thiếu thuật ngữ bắt buộc: "
                      + ", ".join(missing_traceability_terms))
        checks["R13_traceability_matrix"] = (
            f"FAIL (thiếu {len(missing_traceability_terms)} thuật ngữ)")
    else:
        checks["R13_traceability_matrix"] = (
            "PASS (mục tiêu-biến-công cụ-phân tích-bảng được nối trong một ma trận)")

    # R14 — đủ mọi thành phần protocol lõi, độc lập với bố cục chương.
    # Tiêu đề ma trận mang CON SỐ (G10 in len(PROTOCOL_CORE_ITEMS)); regex nhận
    # \d+ để validator không gãy khi số thành phần đổi (20 → 23 ngày 06/09/2026).
    n_items = len(S.PROTOCOL_CORE_ITEMS)
    last_item_id = S.PROTOCOL_CORE_ITEMS[-1][0]
    has_protocol_matrix = re.search(
        r"^#\s*Ma trận bao phủ \d+ thành phần protocol lõi\b",
        text,
        re.MULTILINE,
    )
    missing_protocol_items = [
        item_id for item_id, _title in S.PROTOCOL_CORE_ITEMS
        if not re.search(rf"\|\s*{re.escape(item_id)}\s*\|", text)
    ]
    if not has_protocol_matrix:
        errors.append(
            f"R14 THIẾU mục 'Ma trận bao phủ {n_items} thành phần protocol lõi'."
        )
        checks["R14_protocol_core_coverage"] = "FAIL (thiếu ma trận)"
    elif missing_protocol_items:
        errors.append(
            "R14 MA TRẬN PROTOCOL thiếu: " + ", ".join(missing_protocol_items)
        )
        checks["R14_protocol_core_coverage"] = (
            f"FAIL (thiếu {len(missing_protocol_items)}/{n_items} mục)"
        )
    else:
        checks["R14_protocol_core_coverage"] = f"PASS (đủ P01-{last_item_id})"

    # R15 — kiểm mâu thuẫn ngữ nghĩa từ cùng StudySpec mà assembler sử dụng.
    # SỬA 16/11/2026: bộ lắp và cổng G10 dựng StudySpec từ study_meta + lớp phủ quyết định đã chốt
    # (`quyet_dinh_da_chot.lop_phu`); bản kiểm này từng đọc study_meta THÔ ⇒ giả lập trọn vòng thấy R16/R17 chặn
    # D08/D11/D12/D13/D15/D18 trên đề cương mà bộ lắp đã lấp đúng từ SAP/G2/G5. Ba nơi phải cùng một nguồn.
    meta_spec = _meta_co_lop_phu(out_dir, meta)
    spec = RS.build_study_spec(md_path.stem, cps, meta_spec)
    spec_evaluation = RS.evaluate_study_spec(spec, cps, meta_spec, thu_muc=out_dir)
    semantic_errors = [
        issue for issue in spec_evaluation["semantic_issues"]
        if issue["severity"] == "ERROR"
    ]
    semantic_warnings = [
        issue for issue in spec_evaluation["semantic_issues"]
        if issue["severity"] == "WARNING"
    ]
    if semantic_errors:
        errors.append(
            "R15 MÂU THUẪN NGỮ NGHĨA: "
            + "; ".join(
                f"{issue['code']}: {issue['message']}"
                for issue in semantic_errors
            )
        )
        checks["R15_semantic_consistency"] = (
            f"FAIL ({len(semantic_errors)} lỗi nghiêm trọng)"
        )
    else:
        checks["R15_semantic_consistency"] = "PASS"
    for issue in semantic_warnings:
        warnings.append(
            f"R15 CẢNH BÁO {issue['code']}: {issue['message']}"
        )

    # R16 — gói quyết định duy nhất phải liệt kê mọi requirement còn thiếu.
    has_decision_package = re.search(
        r"^#\s*Gói quyết định hoàn thiện đề cương\b",
        text,
        re.MULTILINE,
    )
    missing_decision_rows = [
        row["id"] for row in spec_evaluation["missing_requirements"]
        if not re.search(rf"\|\s*{re.escape(row['id'])}\s*\|", text)
    ]
    if not has_decision_package:
        errors.append("R16 THIẾU 'Gói quyết định hoàn thiện đề cương'.")
        checks["R16_decision_package"] = "FAIL (thiếu gói quyết định)"
    elif missing_decision_rows:
        errors.append(
            "R16 GÓI QUYẾT ĐỊNH chưa liệt kê: "
            + ", ".join(missing_decision_rows)
        )
        checks["R16_decision_package"] = (
            f"FAIL (thiếu {len(missing_decision_rows)} quyết định)"
        )
    else:
        checks["R16_decision_package"] = "PASS"

    # R17 — tách "sinh đủ cấu trúc" khỏi "đủ nội dung khoa học".
    false_scientific_claim = bool(re.search(
        r"(?im)^\s*\*\*Kết luận nội dung khoa học:\*\*\s*"
        r"(?:ĐÃ\s*)?ĐỦ(?:\s+DỮ LIỆU)?\b",
        text,
    ))
    if false_scientific_claim and not spec_evaluation["scientific_content_complete"]:
        errors.append(
            "R17 TỰ TUYÊN BỐ ĐỦ NỘI DUNG KHOA HỌC khi StudySpec vẫn thiếu "
            + ", ".join(
                row["id"] for row in spec_evaluation["missing_requirements"]
            )
            + "."
        )
        checks["R17_scientific_readiness"] = "FAIL (tuyên bố quá mức)"
    elif spec_evaluation["scientific_content_complete"]:
        checks["R17_scientific_readiness"] = (
            "PASS (đủ trường khoa học cốt lõi; vẫn cần người duyệt)"
        )
    else:
        checks["R17_scientific_readiness"] = (
            "PASS (trung thực: còn quyết định khoa học mở)"
        )

    # R18 — CẢNH BÁO (không chặn): thiết kế có checklist đề cương theo mục (RCT →
    # SPIRIT 2025) phải in đủ bảng item. Cố ý KHÔNG fail-closed: đề cương lắp trước
    # 06/09/2026 chưa có bảng này, và thiếu bảng không làm nội dung khoa học sai —
    # nó chỉ làm hội đồng khó tick. Dùng cùng nguồn item với G10 (một sự thật).
    try:
        if PCI is None:
            raise ImportError("protocol_checklist_items")
        design_code = (spec.get("design") or {}).get("code")
        found = PCI.items_for_design(design_code)
        if found:
            name, items, _prov = found
            has_block = re.search(
                r"^#\s*Checklist chuẩn đề cương theo từng mục\b", text, re.MULTILINE
            )
            missing_items = [
                item_id for item_id, _t, _h in items
                if not re.search(rf"^\|\s*{re.escape(item_id)}\s*\|", text, re.MULTILINE)
            ]
            if not has_block:
                warnings.append(
                    f"R18 THIẾU bảng checklist {name} theo từng mục cho thiết kế "
                    f"`{design_code}` — chạy lại G10 để sinh."
                )
                checks["R18_protocol_checklist"] = "WARN (thiếu bảng)"
            elif missing_items:
                warnings.append(
                    f"R18 bảng {name} thiếu {len(missing_items)}/{len(items)} dòng: "
                    + ", ".join(missing_items[:8])
                    + ("…" if len(missing_items) > 8 else "")
                )
                checks["R18_protocol_checklist"] = (
                    f"WARN (thiếu {len(missing_items)}/{len(items)} dòng)"
                )
            else:
                checks["R18_protocol_checklist"] = f"PASS ({name}: đủ {len(items)} dòng)"
        else:
            checks["R18_protocol_checklist"] = (
                "N/A (thiết kế không có checklist đề cương theo mục trong kho)"
            )
    except ImportError:
        checks["R18_protocol_checklist"] = "N/A (thiếu module protocol_checklist_items)"

    passed = len(errors) == 0
    return {"passed": passed, "errors": errors, "warnings": warnings,
            "checks": checks, "n_raw_pmids": len(raw), "n_seed_pmids": len(seed),
            "n_receipt_pmids": len(receipt),
            "seed_only_pmids": seed_only, "raw_verified_pmids": raw_verified,
            "doc_pmids": sorted(doc_pmids),
            "study_spec_readiness": spec_evaluation["readiness_level"],
            "scientific_content_complete": spec_evaluation[
                "scientific_content_complete"
            ],
            "protocol_content_complete": spec_evaluation[
                "protocol_content_complete"
            ],
            "protocol_complete_items": spec_evaluation[
                "protocol_complete_items"
            ],
            "protocol_total_items": spec_evaluation["protocol_total_items"]}


def print_report(report: Dict) -> None:
    status = "✅ PASS" if report["passed"] else "❌ FAIL"
    print(f"  Guardrail đề cương (skill): {status}")
    if report.get("study_spec_readiness"):
        print(
            "    - Mức StudySpec: "
            f"{report['study_spec_readiness']} "
            f"({report.get('protocol_complete_items', 0)}/"
            f"{report.get('protocol_total_items', 20)} mục protocol)"
        )
    for name, res in report["checks"].items():
        print(f"    - {name}: {res}")
    for e in report["errors"]:
        print(f"    ❌ {e}")
    for w in report["warnings"]:
        print(f"    ⚠ {w}")


def main() -> int:
    ap = argparse.ArgumentParser(description="Kiểm đề cương thống nhất (G10).")
    ap.add_argument("--study", required=True, help="Mã đề tài")
    ap.add_argument("--file", default=None,
                    help="Đường dẫn .md (mặc định: DE_CUONG_THONG_NHAT_<study>.md)")
    args = ap.parse_args()

    out_dir = BASE / "exports" / args.study
    md_path = Path(args.file) if args.file else out_dir / f"DE_CUONG_THONG_NHAT_{args.study}.md"
    if not md_path.exists():
        print(f"❌ Không thấy file {md_path}")
        return 2

    report = validate(md_path, out_dir)
    print_report(report)
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
