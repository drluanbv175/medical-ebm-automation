"""Khoá hệ G9 (08/12/2026) — mỗi dòng quyết định của `tools/g9_quality_gate.py` có một ca bắt được nó.

Vì sao có: sổ đột biến định kỳ chỉ có 1 mục cho G9 (bộ sinh `run_g9_auto.py`), 0 mục cho bộ chấm 1 537 dòng với 22
tiêu chí — nghĩa là chưa chứng minh được bộ chấm bắt lỗi (như G0 trước khoá hệ #560). Bộ test hiện có chạy 103 giây
mỗi lượt, quá chậm để đo đột biến; tệp này dựng gói READY tổng hợp MỘT lần cho mỗi ca rồi lật ĐÚNG MỘT dữ kiện, đòi
đúng tiêu chí đổi mức (và trạng thái chung đổi theo). Mỗi mục `G9M-*` trong `config/dot_bien_dinh_ky.json` khai tệp
này làm test bắt.

Cách đọc một ca: (mã ca, hàm sửa ngữ cảnh, tiêu chí phải đổi, mức mong đợi). Ngữ cảnh `K` giữ readiness, checkpoint,
study_meta, thư mục đề tài và trạng thái phê duyệt giả lập (không khoá thật, không PII, đề tài tổng hợp).
Cần bác sĩ kiểm chứng.
"""

from __future__ import annotations

import contextlib
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable, Dict, Optional

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
TOOLS_DIR = REPO_ROOT / "tools"
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import bien_the_thiet_ke as BT  # noqa: E402
import g9_quality_gate as G9Q  # noqa: E402
import han_bien_nhan_de_tai as HB  # noqa: E402
import run_g10_assemble as G10  # noqa: E402

from tests.test_g9_quality_gate import _patch_upstream, _prepare_study, _write_json  # noqa: E402

STUDY = "PYTEST-G9KH"


class K:
    """Ngữ cảnh một ca: sửa tại chỗ rồi `_cham` ghi lại tệp."""

    def __init__(self, out: Path) -> None:
        self.out = out
        self.r: Dict[str, Any] = json.loads((out / G9Q.READINESS_JSON).read_text(encoding="utf-8"))
        self.cp: Dict[str, Any] = json.loads((out / G9Q.CHECKPOINT_JSON).read_text(encoding="utf-8"))
        self.meta: Dict[str, Any] = {}
        self.duyet: Dict[str, bool] = {}
        self.g8_song: Optional[str] = None      # mức sống G8 riêng (khác sổ cái) khi ca cần
        self.g5: bool = True
        self.trich_dan: tuple = (True, "")

    def tep(self, ten: str) -> Path:
        return self.out / ten.format(s=STUDY)

    def noi(self, ten: str, them: str) -> None:
        p = self.tep(ten)
        p.write_text(p.read_text(encoding="utf-8") + them, encoding="utf-8", newline="\n")


def _cham(tmp_path: Path, monkeypatch, sua: Optional[Callable[[K], None]] = None, *, write: bool = False,
          k: Optional[K] = None) -> tuple[K, dict]:
    out = tmp_path / "exports" / STUDY
    if k is None:
        _prepare_study(out, STUDY)
        k = K(out)
        if sua:
            sua(k)
        _write_json(out / G9Q.READINESS_JSON, k.r)
        _write_json(out / G9Q.CHECKPOINT_JSON, k.cp)
        if k.meta:
            _write_json(out / "study_meta.json", k.meta)
    _patch_upstream(monkeypatch, k.duyet)
    monkeypatch.setattr(G9Q.GC, "g5_quality_contract_satisfied", lambda *_a, **_k: k.g5)
    monkeypatch.setattr(G10, "citation_verification_ok", lambda *_a, **_k: k.trich_dan)
    if k.g8_song is not None:
        monkeypatch.setattr(G9Q.CS, "trang_thai_song",
                            lambda gate, *_a, **_k: {"muc": k.g8_song, "status": f"G8 {k.g8_song} (giả lập)"})
    return k, G9Q.evaluate_study(STUDY, out, repo_root=tmp_path, write=write)


def _dong(report: dict, cid: str) -> dict:
    for row in report["automatic_criteria"]:
        if row["id"] == cid:
            return row
    raise AssertionError(f"không có tiêu chí {cid}")


def _dat(duong: str, gia_tri: Any) -> Callable[[K], None]:
    """Hàm sửa readiness theo đường chấm «a.0.b» (số = chỉ số danh sách)."""
    def sua(k: K) -> None:
        nut: Any = k.r
        phan = duong.split(".")
        for p in phan[:-1]:
            nut = nut[int(p)] if p.isdigit() else nut[p]
        cuoi = phan[-1]
        if cuoi.isdigit():
            nut[int(cuoi)] = gia_tri
        else:
            nut[cuoi] = gia_tri
    return sua


def _nhieu(*ham: Callable[[K], None]) -> Callable[[K], None]:
    def sua(k: K) -> None:
        for h in ham:
            h(k)
    return sua


def _thiet_ke(ma_chuoi: str, bien_the: Optional[str] = None, g8: Optional[dict] = None) -> Callable[[K], None]:
    """Thiết kế sống: G1_checkpoint (resolve_design_code) + study_meta (biến thể, khai G8)."""
    def sua(k: K) -> None:
        _write_json(k.out / "G1_checkpoint.json", {"gate": "G1", "design": {"internal_code": ma_chuoi}})
        g1: Dict[str, Any] = {"design": ma_chuoi}
        if bien_the:
            g1[BT.KHOA_G1] = {"ma": bien_the}
        k.meta.setdefault("gate_params", {})["G1"] = g1
        if g8 is not None:
            k.meta["gate_params"]["G8"] = g8
    return sua


def _g8(**khai: Any) -> Callable[[K], None]:
    def sua(k: K) -> None:
        k.meta.setdefault("gate_params", {})["G8"] = dict(khai)
    return sua


_NAY = datetime.now(timezone.utc).isoformat()
_THU_NGHIEM_DU = {
    "clinical_trial": True, "decision": "OPEN", "what_data": "Dữ liệu cá thể đã khử định danh",
    "related_documents": ["Đề cương", "SAP"], "available_from": "Ngay khi công bố",
    "availability_duration": "5 năm", "access_criteria": "Đề xuất có phương pháp hợp lệ",
    "access_mechanism": "Kho dữ liệu có kiểm soát", "registry_statement_consistent": True,
}


def _thu_nghiem_du(**doi: Any) -> Callable[[K], None]:
    def sua(k: K) -> None:
        k.r["data_availability"].update({**_THU_NGHIEM_DU, **doi})
    return sua


_TN_KHONG_CHIA_SE = {"clinical_trial": True, "decision": "NOT_SHARED_WITH_JUSTIFICATION",
                     "access_criteria": "Cam kết bảo mật với người tham gia", "registry_statement_consistent": True}

# (mã ca, sửa, tiêu chí, mức mong đợi). Mức REVIEW ⇒ trạng thái chung DRAFT; BLOCK ⇒ BLOCKED; PASS ⇒ READY.
CA = [
    # ── G9-HUMAN-01: từng tác giả ─────────────────────────────────────────────────────────────────────────────────
    ("A01-thieu-tac-gia", lambda k: k.r["authors"].pop(), "G9-HUMAN-01", "REVIEW"),
    ("A01-tac-gia-khong-phai-dict", _dat("authors.0", "AUTHOR-01"), "G9-HUMAN-01", "REVIEW"),
    *[(f"A01-icmje-{t}", _dat(f"authors.0.icmje_criteria.{t}", False), "G9-HUMAN-01", "REVIEW")
      for t in ("substantial_contribution", "drafting_or_critical_revision", "final_approval", "accountability")],
    ("A01-credit-sai-ten", _dat("authors.0.credit_roles", ["Leadership"]), "G9-HUMAN-01", "REVIEW"),
    ("A01-credit-rong", _dat("authors.0.credit_roles", []), "G9-HUMAN-01", "REVIEW"),
    ("A01-credit-khong-phai-ds", _dat("authors.0.credit_roles", "Investigation"), "G9-HUMAN-01", "REVIEW"),
    ("A01-credit-gach-dai-hop-le", _dat("authors.0.credit_roles", ["Writing – review  & editing"]),
     "G9-HUMAN-01", "PASS"),
    ("A01-credit-viet-thuong-hop-le", _dat("authors.0.credit_roles", ["writing - Review & Editing"]),
     "G9-HUMAN-01", "PASS"),
    ("A01-ref-trong", _nhieu(_dat("authors.1.author_ref", "")), "G9-HUMAN-01", "REVIEW"),
    ("A01-coi-form", _dat("authors.0.coi_form_completed", False), "G9-HUMAN-01", "REVIEW"),
    ("A01-coi-ref", _dat("authors.0.coi_evidence_ref", ""), "G9-HUMAN-01", "REVIEW"),
    ("A01-truy-cap", _dat("authors.0.data_access_confirmed", False), "G9-HUMAN-01", "REVIEW"),
    ("A01-ngay-ky", _dat("authors.0.attested_at", "chưa ký"), "G9-HUMAN-01", "REVIEW"),
    ("A01-ref-xac-nhan", _dat("authors.0.attestation_evidence_ref", "TBD"), "G9-HUMAN-01", "REVIEW"),
    ("A01-ref-trung", _dat("authors.1.author_ref", "AUTHOR-01"), "G9-HUMAN-01", "REVIEW"),
    # ── G9-HUMAN-02: tư cách tác giả ──────────────────────────────────────────────────────────────────────────────
    *[(f"A02-{t}", _dat(f"authorship.{t}", False), "G9-HUMAN-02", "REVIEW")
      for t in ("order_confirmed", "credit_mapping_confirmed", "acknowledgements_permission_confirmed",
                "dispute_absent_or_resolved")],
    ("A02-guarantor-la", _dat("authorship.guarantor_author_ref", "AUTHOR-99"), "G9-HUMAN-02", "REVIEW"),
    # ── G9-HUMAN-03: COI, tài trợ ─────────────────────────────────────────────────────────────────────────────────
    ("A03-form", _dat("coi_funding.all_author_forms_complete", False), "G9-HUMAN-03", "REVIEW"),
    ("A03-coi-tap-the", _dat("coi_funding.collective_coi_statement", ""), "G9-HUMAN-03", "REVIEW"),
    ("A03-tai-tro", _dat("coi_funding.funding_statement", "unknown"), "G9-HUMAN-03", "REVIEW"),
    ("A03-vai-nha-tai-tro", _dat("coi_funding.sponsor_role_statement", "[CẦN ghi]"), "G9-HUMAN-03", "REVIEW"),
    ("A03-khong-han-che", _dat("coi_funding.sponsor_no_publication_restriction_confirmed", False),
     "G9-HUMAN-03", "REVIEW"),
    # ── G9-HUMAN-04: khai AI ──────────────────────────────────────────────────────────────────────────────────────
    ("A04-ai-used-none", _dat("ai_disclosure.ai_used", None), "G9-HUMAN-04", "REVIEW"),
    ("A04-nguoi-kiem", _dat("ai_disclosure.human_verification_confirmed", False), "G9-HUMAN-04", "REVIEW"),
    ("A04-nhay-cam-chua-khai", _dat("ai_disclosure.sensitive_or_confidential_data_uploaded", None),
     "G9-HUMAN-04", "REVIEW"),
    ("A04-nhay-cam-da-tai", _dat("ai_disclosure.sensitive_or_confidential_data_uploaded", True),
     "G9-HUMAN-04", "BLOCK"),
    ("A04-ai-khong-tac-gia", _dat("ai_disclosure.ai_not_author_confirmed", False), "G9-HUMAN-04", "REVIEW"),
    ("A04-cau-ban-thao", _dat("ai_disclosure.manuscript_statement_final", False), "G9-HUMAN-04", "REVIEW"),
    ("A04-cau-thu-ngo", _dat("ai_disclosure.cover_letter_statement_final", False), "G9-HUMAN-04", "REVIEW"),
    ("A04-ngay", _dat("ai_disclosure.confirmed_at", "x"), "G9-HUMAN-04", "REVIEW"),
    ("A04-co-ai-thieu-cong-cu", _dat("ai_disclosure.ai_used", True), "G9-HUMAN-04", "REVIEW"),
    ("A04-co-ai-thieu-muc-dich", _nhieu(_dat("ai_disclosure.ai_used", True), _dat("ai_disclosure.tools", ["Claude"]),
                                        _dat("ai_disclosure.purposes", [])), "G9-HUMAN-04", "REVIEW"),
    # Danh sách công cụ RỖNG (all() trên [] là True) — đột biến G9M-A04-10 sống sót ở lượt đầu
    ("A04-co-ai-ds-cong-cu-rong", _nhieu(_dat("ai_disclosure.ai_used", True), _dat("ai_disclosure.tools", []),
                                         _dat("ai_disclosure.purposes", ["soạn nháp"])), "G9-HUMAN-04", "REVIEW"),
    ("A04-co-ai-cong-cu-trong", _nhieu(_dat("ai_disclosure.ai_used", True), _dat("ai_disclosure.tools", [""]),
                                       _dat("ai_disclosure.purposes", ["soạn nháp"])), "G9-HUMAN-04", "REVIEW"),
    ("A04-co-ai-muc-dich-trong", _nhieu(_dat("ai_disclosure.ai_used", True), _dat("ai_disclosure.tools", ["Claude"]),
                                        _dat("ai_disclosure.purposes", ["TBD"])), "G9-HUMAN-04", "REVIEW"),
    ("A04-co-ai-du", _nhieu(_dat("ai_disclosure.ai_used", True), _dat("ai_disclosure.tools", ["Claude"]),
                            _dat("ai_disclosure.purposes", ["soạn nháp"])), "G9-HUMAN-04", "PASS"),
    ("A04-lech-g8", _g8(ai_use_declared=True), "G9-HUMAN-04", "REVIEW"),
    ("A04-khop-g8", _g8(ai_use_declared=False), "G9-HUMAN-04", "PASS"),
    # ── G9-HUMAN-05: tuyên bố dữ liệu ─────────────────────────────────────────────────────────────────────────────
    ("A05-chua-quyet", _dat("data_availability.decision", "UNDECIDED"), "G9-HUMAN-05", "REVIEW"),
    ("A05-chua-chot", _dat("data_availability.statement_final", False), "G9-HUMAN-05", "REVIEW"),
    ("A05-tn-chua-khai", _dat("data_availability.clinical_trial", None), "G9-HUMAN-05", "REVIEW"),
    ("A05-mo-thieu-du-lieu", _dat("data_availability.what_data", ""), "G9-HUMAN-05", "REVIEW"),
    ("A05-mo-thieu-co-che", _dat("data_availability.access_mechanism", ""), "G9-HUMAN-05", "REVIEW"),
    ("A05-kiem-soat-du", _dat("data_availability.decision", "CONTROLLED_ACCESS"), "G9-HUMAN-05", "PASS"),
    ("A05-khong-chia-se-thieu-ly-do", _dat("data_availability.decision", "NOT_SHARED_WITH_JUSTIFICATION"),
     "G9-HUMAN-05", "REVIEW"),
    ("A05-khong-chia-se-du", _nhieu(_dat("data_availability.decision", "NOT_SHARED_WITH_JUSTIFICATION"),
                                    _dat("data_availability.access_criteria", "Bảo mật người tham gia")),
     "G9-HUMAN-05", "PASS"),
    ("A05-tn-du", _thu_nghiem_du(), "G9-HUMAN-05", "PASS"),
    *[(f"A05-tn-thieu-{t}", _thu_nghiem_du(**{t: ([] if t == "related_documents" else
                                                 (None if t == "registry_statement_consistent" else ""))}),
       "G9-HUMAN-05", "REVIEW")
      for t in ("what_data", "related_documents", "available_from", "availability_duration", "access_criteria",
                "access_mechanism", "registry_statement_consistent")],
    ("A05-tn-khong-chia-se-du", _thu_nghiem_du(**_TN_KHONG_CHIA_SE), "G9-HUMAN-05", "PASS"),
    # ICMJE (PMID 28582414, Bảng 1 Ví dụ 4): thử nghiệm KHÔNG chia sẻ IPD trả lời «Not available/Not applicable» cho
    # dữ liệu gì/khi nào/cơ chế ⇒ vẫn hợp lệ khi có lý do + khớp đăng ký (đột biến G9M-A05-14 sống sót ở lượt đầu vì
    # ca trên mang sẵn đủ trường chi tiết).
    ("A05-tn-khong-chia-se-not-available", _thu_nghiem_du(**{
        **_TN_KHONG_CHIA_SE, "what_data": "", "related_documents": [], "available_from": "",
        "availability_duration": "", "access_mechanism": ""}), "G9-HUMAN-05", "PASS"),
    ("A05-tn-khong-chia-se-thieu-ly-do", _thu_nghiem_du(**{**_TN_KHONG_CHIA_SE, "access_criteria": ""}),
     "G9-HUMAN-05", "REVIEW"),
    ("A05-tn-khong-chia-se-thieu-dang-ky", _thu_nghiem_du(**{**_TN_KHONG_CHIA_SE,
                                                            "registry_statement_consistent": None}),
     "G9-HUMAN-05", "REVIEW"),
    ("A05-rct-khai-khong-tn", _thiet_ke("rct"), "G9-HUMAN-05", "REVIEW"),
    ("A05-mot-nhanh-khai-khong-tn", _thiet_ke("cohort", "single_arm"), "G9-HUMAN-05", "REVIEW"),
    ("A05-quasi-khai-khong-tn", _thiet_ke("cohort", "quasi_experimental"), "G9-HUMAN-05", "REVIEW"),
    ("A05-mot-nhanh-khai-tn-du", _nhieu(_thiet_ke("cohort", "single_arm"), _thu_nghiem_du()), "G9-HUMAN-05", "PASS"),
    ("A05-truoc-sau-khong-ep", _thiet_ke("cohort", "before_after"), "G9-HUMAN-05", "PASS"),
    ("A05-thuan-tap-khong-ep", _thiet_ke("cohort"), "G9-HUMAN-05", "PASS"),
    ("A05-g8-khai-can-thiep", _thiet_ke("cohort", g8={"interventional": True}), "G9-HUMAN-05", "REVIEW"),
    # 08/12/2026 (nối tiếp): mã «non_randomized» — can thiệp có nhóm chứng không ngẫu nhiên — là thử nghiệm theo ICMJE.
    ("A05-khong-ngau-nhien-khai-khong-tn", _thiet_ke("non_randomized"), "G9-HUMAN-05", "REVIEW"),
    ("A05-g8-khai-chuoi-true-khong-tinh", _thiet_ke("cohort", g8={"interventional": "true"}), "G9-HUMAN-05", "PASS"),
    ("A05-g8-khong-chia-se-g9-mo", _g8(ipd_sharing=False), "G9-HUMAN-05", "REVIEW"),
    ("A05-g8-chia-se-g9-khong", _nhieu(_g8(ipd_sharing=True),
                                       _dat("data_availability.decision", "NOT_SHARED_WITH_JUSTIFICATION"),
                                       _dat("data_availability.access_criteria", "Bảo mật")), "G9-HUMAN-05", "REVIEW"),
    ("A05-g8-chia-se-g9-mo", _g8(ipd_sharing=True), "G9-HUMAN-05", "PASS"),
    # ── G9-HUMAN-05A: quyền truy cập dữ liệu (ICMJE 1/2026) ─────────────────────────────────────────────────────
    ("A05A-moi-tac-gia-ra", _dat("data_access_governance.all_authors_can_review_supporting_data", False),
     "G9-HUMAN-05A", "REVIEW"),
    ("A05A-ref-la", _dat("data_access_governance.primary_data_access_author_ref", "AUTHOR-99"),
     "G9-HUMAN-05A", "REVIEW"),
    ("A05A-truy-cap-goc", _dat("data_access_governance.primary_data_access_confirmed", False),
     "G9-HUMAN-05A", "REVIEW"),
    ("A05A-phan-tich", _dat("data_access_governance.analysis_participation_confirmed", False),
     "G9-HUMAN-05A", "REVIEW"),
    ("A05A-hop-tac-chua-khai", _dat("data_access_governance.academic_nonacademic_collaboration", None),
     "G9-HUMAN-05A", "REVIEW"),
    ("A05A-tai-tro-chua-khai", _dat("data_access_governance.sponsored_research", None), "G9-HUMAN-05A", "REVIEW"),
    ("A05A-ngay", _dat("data_access_governance.confirmed_at", "x"), "G9-HUMAN-05A", "REVIEW"),
    ("A05A-hop-tac-thieu-hoc-thuat", _dat("data_access_governance.academic_nonacademic_collaboration", True),
     "G9-HUMAN-05A", "REVIEW"),
    ("A05A-hop-tac-du", _nhieu(_dat("data_access_governance.academic_nonacademic_collaboration", True),
                               _dat("data_access_governance.primary_data_access_author_is_academic", True)),
     "G9-HUMAN-05A", "PASS"),
    ("A05A-tai-tro-thieu", _dat("data_access_governance.sponsored_research", True), "G9-HUMAN-05A", "REVIEW"),
    *[(f"A05A-tai-tro-thieu-{t}", _nhieu(
        _dat("data_access_governance.sponsored_research", True),
        *[_dat(f"data_access_governance.{x}", v) for x, v in (
            ("sponsor_agreement_preserves_data_access", True),
            ("sponsor_agreement_preserves_publication_independence", True),
            ("sponsor_agreement_evidence_ref", "HOP-DONG-01")) if x != t]),
       "G9-HUMAN-05A", "REVIEW")
      for t in ("sponsor_agreement_preserves_data_access", "sponsor_agreement_preserves_publication_independence",
                "sponsor_agreement_evidence_ref")],
    ("A05A-tai-tro-du", _nhieu(_dat("data_access_governance.sponsored_research", True),
                               _dat("data_access_governance.sponsor_agreement_preserves_data_access", True),
                               _dat("data_access_governance.sponsor_agreement_preserves_publication_independence",
                                    True),
                               _dat("data_access_governance.sponsor_agreement_evidence_ref", "HOP-DONG-01")),
     "G9-HUMAN-05A", "PASS"),
    ("A05A-tai-tro-chung-cu-giu-cho", _nhieu(
        _dat("data_access_governance.sponsored_research", True),
        _dat("data_access_governance.sponsor_agreement_preserves_data_access", True),
        _dat("data_access_governance.sponsor_agreement_preserves_publication_independence", True),
        _dat("data_access_governance.sponsor_agreement_evidence_ref", "<Filled by PI>")),
     "G9-HUMAN-05A", "REVIEW"),
    # Lời khai có/không phải TƯỜNG MINH (bool) dù các trường phụ đã đủ — trường phụ không thay được lời khai
    # (đột biến G9M-A05A-05/06 sống sót ở lượt đầu vì các ca «chưa khai» trên để trường phụ trống).
    *[(f"A05A-hop-tac-khong-bool-{i}", _nhieu(_dat("data_access_governance.academic_nonacademic_collaboration", v),
                                              _dat("data_access_governance.primary_data_access_author_is_academic",
                                                   True)),
       "G9-HUMAN-05A", "REVIEW") for i, v in enumerate((None, "khong", 0))],
    *[(f"A05A-tai-tro-khong-bool-{i}", _nhieu(
        _dat("data_access_governance.sponsored_research", v),
        _dat("data_access_governance.sponsor_agreement_preserves_data_access", True),
        _dat("data_access_governance.sponsor_agreement_preserves_publication_independence", True),
        _dat("data_access_governance.sponsor_agreement_evidence_ref", "HOP-DONG-01")),
       "G9-HUMAN-05A", "REVIEW") for i, v in enumerate((None, "co", 1))],
    # ── G9-HUMAN-06: nguyên gốc, trùng lặp, similarity ───────────────────────────────────────────────────────────
    *[(f"A06-{t}", _dat(f"publication_integrity.{t}", False), "G9-HUMAN-06", "REVIEW")
      for t in ("original_work_confirmed", "duplicate_submission_absent", "overlap_disclosed",
                "preprint_status_declared", "plagiarism_review_completed", "human_similarity_review_confirmed",
                "image_integrity_reviewed", "results_match_locked_analysis", "analysis_deviations_disclosed")],
    ("A06-bao-cao-similarity", _dat("publication_integrity.plagiarism_report_ref", ""), "G9-HUMAN-06", "REVIEW"),
    ("A06-tieu-chi-tap-chi", _dat("publication_integrity.journal_or_institution_criterion", "___"),
     "G9-HUMAN-06", "REVIEW"),
    # ── G9-HUMAN-07: tạp chí đích ─────────────────────────────────────────────────────────────────────────────────
    ("A07-ten-tap-chi", _dat("venue_due_diligence.target_journal", ""), "G9-HUMAN-07", "REVIEW"),
    ("A07-url-http", _dat("venue_due_diligence.official_journal_url", "http://journal.example.test/"),
     "G9-HUMAN-07", "REVIEW"),
    ("A07-url-hoa-hop-le", _dat("venue_due_diligence.official_journal_url", "HTTPS://journal.example.test/"),
     "G9-HUMAN-07", "PASS"),
    *[(f"A07-{t}", _dat(f"venue_due_diligence.{t}", False), "G9-HUMAN-07", "REVIEW")
      for t in ("scope_fit_confirmed", "peer_review_process_checked", "fees_checked", "archiving_checked",
                "correction_retraction_policy_checked", "indexing_verified_from_primary_source")],
    ("A07-ngay", _dat("venue_due_diligence.checked_at", ""), "G9-HUMAN-07", "REVIEW"),
    # ── G9-HUMAN-08: đạo đức, riêng tư ────────────────────────────────────────────────────────────────────────────
    *[(f"A08-{t}", _dat(f"ethics_and_privacy.{t}", False), "G9-HUMAN-08", "REVIEW")
      for t in ("ethics_statement_final", "consent_or_waiver_statement_final", "registration_statement_final",
                "no_identifiable_participant_content_confirmed")],
    # ── G9-HUMAN-11: xác nhận thể chế ─────────────────────────────────────────────────────────────────────────────
    *[(f"A11-{g}-chua-tra-loi", _dat(f"institutional_confirmation.{g}_required", None), "G9-HUMAN-11", "REVIEW")
      for g in ("department_head", "internal_review", "sponsor_review")],
    ("A11-can-chua-xac-nhan", _dat("institutional_confirmation.department_head_required", True),
     "G9-HUMAN-11", "REVIEW"),
    # Có ngày mà CHƯA xác nhận — ngày không thay được lời xác nhận (đột biến G9M-A11-02 sống sót ở lượt đầu)
    ("A11-can-co-ngay-chua-xac-nhan", _nhieu(_dat("institutional_confirmation.department_head_required", True),
                                             _dat("institutional_confirmation.department_head_confirmed", False),
                                             _dat("institutional_confirmation.department_head_confirmed_at",
                                                  "2026-12-01")),
     "G9-HUMAN-11", "REVIEW"),
    ("A11-can-xac-nhan-thieu-ngay", _nhieu(_dat("institutional_confirmation.department_head_required", True),
                                           _dat("institutional_confirmation.department_head_confirmed", True)),
     "G9-HUMAN-11", "REVIEW"),
    ("A11-can-du", _nhieu(_dat("institutional_confirmation.department_head_required", True),
                          _dat("institutional_confirmation.department_head_confirmed", True),
                          _dat("institutional_confirmation.department_head_confirmed_at", "2026-12-01")),
     "G9-HUMAN-11", "PASS"),
    # ── G9-AUTO-01: schema ────────────────────────────────────────────────────────────────────────────────────────
    ("M01-cp-cong", lambda k: k.cp.update(gate="G8"), "G9-AUTO-01", "BLOCK"),
    ("M01-cp-de-tai", lambda k: k.cp.update(study="KHAC"), "G9-AUTO-01", "BLOCK"),
    ("M01-cp-phien-ban", lambda k: k.cp.update(quality_contract_version="G9-2026.1"), "G9-AUTO-01", "BLOCK"),
    ("M01-r-phien-ban", _dat("schema_version", "G9-2026.1"), "G9-AUTO-01", "BLOCK"),
    ("M01-r-de-tai", _dat("study", "KHAC"), "G9-AUTO-01", "BLOCK"),
    ("M01-r-mien-tru", _dat("disclaimer", ""), "G9-AUTO-01", "BLOCK"),
    # ── G9-AUTO-02: guardrail chấm lại trên A10 ───────────────────────────────────────────────────────────────────
    ("M02-pii", lambda k: k.noi("G9_A10_AUTHOR_INTEGRITY_{s}.md", "\nCCCD: 012345678901\n"), "G9-AUTO-02", "BLOCK"),
    ("M02-tu-nhan-pass", lambda k: k.noi("G9_A10_AUTHOR_INTEGRITY_{s}.md", "\nG9 STATUS: PASSED\n"),
     "G9-AUTO-02", "BLOCK"),
    ("M02-mat-a10", lambda k: k.tep("G9_A10_AUTHOR_INTEGRITY_{s}.md").unlink(), "G9-AUTO-02", "BLOCK"),
    # ── G9-AUTO-03: cổng tiền đề ──────────────────────────────────────────────────────────────────────────────────
    ("M03-g2", lambda k: k.duyet.update(G2=False), "G9-AUTO-03", "REVIEW"),
    ("M03-g4", lambda k: k.duyet.update(G4=False), "G9-AUTO-03", "REVIEW"),
    ("M03-g5", lambda k: setattr(k, "g5", False), "G9-AUTO-03", "REVIEW"),
    ("M03-g8-so-cai", lambda k: k.duyet.update(G8=False), "G9-AUTO-03", "REVIEW"),
    ("M03-g8-song-draft", lambda k: setattr(k, "g8_song", "DRAFT"), "G9-AUTO-03", "REVIEW"),
    ("M03-g8-mat-a9", lambda k: k.tep("G8_A9_PRESUBMISSION_{s}.md").unlink(), "G9-AUTO-03", "REVIEW"),
    # ── G9-AUTO-04: trích dẫn + rút bài còn hạn ───────────────────────────────────────────────────────────────────
    ("M04-trich-dan", lambda k: setattr(k, "trich_dan", (False, "A12 chưa đạt")), "G9-AUTO-04", "REVIEW"),
    ("M04-rut-bai-het-han", lambda k: _write_json(k.tep("A12_RETRACTION_RECEIPT.json"), {
        "all_clean": True, "checked_at_utc": (datetime.now(timezone.utc) - timedelta(days=40)).isoformat()}),
     "G9-AUTO-04", "REVIEW"),
    # ── G9-AUTO-05: gói cuối ──────────────────────────────────────────────────────────────────────────────────────
    ("M05-mat-ban-thao", lambda k: k.tep("G7_A8_MANUSCRIPT_{s}.md").unlink(), "G9-AUTO-05", "REVIEW"),
    ("M05-ban-thao-ngoai-thu-muc", _dat("final_package.manuscript_path", "../ngoai.md"), "G9-AUTO-05", "REVIEW"),
    ("M05-mat-checklist", lambda k: k.tep("REPORTING_CHECKLIST_{s}.md").unlink(), "G9-AUTO-05", "REVIEW"),
    ("M05-mat-thu-ngo", lambda k: k.tep("G9_COVER_LETTER_{s}.md").unlink(), "G9-AUTO-05", "REVIEW"),
    ("M05-mat-a9", lambda k: k.tep("G8_A9_PRESUBMISSION_{s}.md").unlink(), "G9-AUTO-05", "REVIEW"),
    ("M05-mat-bien-nhan-rut-bai", lambda k: k.tep("A12_RETRACTION_RECEIPT.json").unlink(), "G9-AUTO-05", "REVIEW"),
    ("M05-mat-a12", lambda k: k.tep("A12_CITATION_VERIFICATION_{s}.md").unlink(), "G9-AUTO-05", "REVIEW"),
    ("M05-mat-bien-nhan-metadata", lambda k: k.tep("A12_METADATA_RECEIPT.json").unlink(), "G9-AUTO-05", "REVIEW"),
    ("M05-checklist-la-a9", _dat("final_package.reporting_checklist_path", f"G8_A9_PRESUBMISSION_{STUDY}.md"),
     "G9-AUTO-05", "REVIEW"),
    ("M05-thu-ngo-o-can", lambda k: k.noi("G9_COVER_LETTER_{s}.md", "\nNgười liên hệ: [CẦN điền]\n"),
     "G9-AUTO-05", "REVIEW"),
    ("M05-thu-ngo-dong-ky", lambda k: k.noi("G9_COVER_LETTER_{s}.md", "\nKý tên: ______________\n"),
     "G9-AUTO-05", "REVIEW"),
    ("M05-checklist-tbd", lambda k: k.noi("REPORTING_CHECKLIST_{s}.md", "\n| 4 | Kết quả | [TBD] |\n"),
     "G9-AUTO-05", "REVIEW"),
    ("M05-ban-thao-o-can", lambda k: k.noi("G7_A8_MANUSCRIPT_{s}.md", "\nTỷ lệ đáp ứng: ___ người.\n"),
     "G9-AUTO-05", "REVIEW"),
    ("M05-ban-thao-vet-g8", lambda k: k.noi("G7_A8_MANUSCRIPT_{s}.md", "\nKết quả: [CẦN BỔ SUNG số liệu]\n"),
     "G9-AUTO-05", "BLOCK"),
    ("M05-vet-noi-bo-a10", lambda k: k.noi("G9_A10_AUTHOR_INTEGRITY_{s}.md", "\nchain-of-thought của agent\n"),
     "G9-AUTO-05", "BLOCK"),
    ("M05-phien-ban-ban-thao", _dat("final_package.manuscript_version", ""), "G9-AUTO-05", "REVIEW"),
    ("M05-phien-ban-goi", _dat("final_package.package_version", "TBD"), "G9-AUTO-05", "REVIEW"),
    ("M05-ngay-chot", _dat("final_package.finalized_at", "x"), "G9-AUTO-05", "REVIEW"),
    ("M05-trinh-pi", _dat("final_package.prepared_for_pi_review", False), "G9-AUTO-05", "REVIEW"),
    # ── G9-AUTO-06: không email/điện thoại ───────────────────────────────────────────────────────────────────────
    ("M06-email-readiness", _dat("coi_funding.funding_statement", "Liên hệ tacgia@example.org"),
     "G9-AUTO-06", "BLOCK"),
    ("M06-dien-thoai-a10", lambda k: k.noi("G9_A10_AUTHOR_INTEGRITY_{s}.md", "\nGọi 0912 345 678\n"),
     "G9-AUTO-06", "BLOCK"),
]


# Ca chỉ có nghĩa khi KHOÁ ĐỀ TÀI (bác sĩ 14/12/2026 — hạn biên nhận rút bài chỉ áp lúc đó; `han_bien_nhan_de_tai`).
CA_KHOA_DE_TAI = {"M04-rut-bai-het-han"}


@pytest.mark.parametrize("ma,sua,tieu_chi,muc", CA, ids=[c[0] for c in CA])
def test_moi_dong_quyet_dinh_co_ca_bat(tmp_path, monkeypatch, ma, sua, tieu_chi, muc):
    # write=True: trước chữ ký, bộ chấm được ghi manifest ⇒ G9-AUTO-07 PASS, trạng thái chung chỉ do ca quyết định
    with HB.giai_doan_khoa_de_tai() if ma in CA_KHOA_DE_TAI else contextlib.nullcontext():
        _, bc = _cham(tmp_path, monkeypatch, sua, write=True)
    dong = _dong(bc, tieu_chi)
    assert dong["status"] == muc, (ma, dong)
    mong = {"PASS": G9Q.STATUS_READY, "REVIEW": G9Q.STATUS_DRAFT, "BLOCK": G9Q.STATUS_BLOCKED}[muc]
    assert bc["status"] == mong, (ma, bc["status"], [r for r in bc["automatic_criteria"] if r["status"] != "PASS"])


def test_nen_ready_va_hai_chi_dau_khong_chan(tmp_path, monkeypatch):
    """Gói nền READY dù G9-HUMAN-10 REVIEW (chưa có sổ cái G9) — hai chỉ dấu không kéo trạng thái xuống."""
    _, bc = _cham(tmp_path, monkeypatch, write=True)
    assert bc["status"] == G9Q.STATUS_READY
    assert _dong(bc, "G9-HUMAN-10")["status"] == "REVIEW"
    assert _dong(bc, "G9-HUMAN-09")["status"] == "REVIEW"
    assert bc["human_approval_valid"] is False


def _ky(tmp_path: Path, monkeypatch, sua: Optional[Callable[[K], None]] = None) -> tuple[K, dict]:
    """READY + ghi manifest, rồi giả lập PI ký G9 trên checkpoint."""
    k, bc = _cham(tmp_path, monkeypatch, sua, write=True)
    assert bc["status"] == G9Q.STATUS_READY, bc
    k.duyet["G9"] = True
    return _cham(tmp_path, monkeypatch, write=True, k=k)


def test_ky_dung_checkpoint_thi_khoa_va_khong_ghi_lai_checkpoint(tmp_path, monkeypatch):
    k, _ = _cham(tmp_path, monkeypatch, write=True)
    truoc = (k.out / G9Q.CHECKPOINT_JSON).read_bytes()
    k.duyet["G9"] = True
    _, bc = _cham(tmp_path, monkeypatch, write=True, k=k)
    assert bc["status"] == G9Q.STATUS_LOCKED
    assert _dong(bc, "G9-HUMAN-09")["status"] == "PASS"
    assert _dong(bc, "G9-AUTO-07")["status"] == "PASS"
    assert (k.out / G9Q.CHECKPOINT_JSON).read_bytes() == truoc, "đã ký thì không ghi lại checkpoint"


def test_manifest_truoc_ky_chua_ghi_la_review_ghi_roi_moi_pass(tmp_path, monkeypatch):
    k, bc = _cham(tmp_path, monkeypatch, write=False)
    assert _dong(bc, "G9-AUTO-07")["status"] == "REVIEW", "chưa ghi manifest thì chưa ràng buộc gói"
    assert bc["status"] == G9Q.STATUS_DRAFT
    k, bc = _cham(tmp_path, monkeypatch, write=True, k=k)
    assert _dong(bc, "G9-AUTO-07")["status"] == "PASS"
    k.noi("G7_A8_MANUSCRIPT_{s}.md", "\nSửa sau khi chốt manifest.\n")
    _, bc = _cham(tmp_path, monkeypatch, write=False, k=k)
    assert _dong(bc, "G9-AUTO-07")["status"] == "REVIEW"
    assert bc["status"] == G9Q.STATUS_DRAFT


def test_sua_sau_khi_ky_thi_chan(tmp_path, monkeypatch):
    k, bc = _ky(tmp_path, monkeypatch)
    assert bc["status"] == G9Q.STATUS_LOCKED
    k.noi("G9_COVER_LETTER_{s}.md", "\nĐổi sau khi PI ký.\n")
    _, bc = _cham(tmp_path, monkeypatch, write=True, k=k)
    assert _dong(bc, "G9-AUTO-07")["status"] == "BLOCK"
    assert bc["status"] == G9Q.STATUS_BLOCKED


def test_rut_bai_het_han_sau_khi_ky_chi_canh_bao(tmp_path, monkeypatch):
    k, bc = _ky(tmp_path, monkeypatch)
    assert bc["status"] == G9Q.STATUS_LOCKED
    p = k.tep("A12_RETRACTION_RECEIPT.json")
    du = json.loads(p.read_text(encoding="utf-8"))
    # ghi lại biên nhận làm đổi manifest ⇒ đo riêng hàm hạn: đã khoá ⇒ AUTO-04 vẫn PASS (chỉ cảnh báo) — đo trong lượt
    # khoá đề tài, lúc duy nhất hạn còn chặn (bác sĩ 14/12/2026)
    monkeypatch.setattr(G10, "han_bien_nhan_rut_bai", lambda *_a, **_k: ("biên nhận 40 ngày", 40.0))
    with HB.giai_doan_khoa_de_tai():
        _, bc = _cham(tmp_path, monkeypatch, write=True, k=k)
    assert _dong(bc, "G9-AUTO-04")["status"] == "PASS"
    assert "đã khoá" in _dong(bc, "G9-AUTO-04")["evidence"]
    assert du["all_clean"] is True


def test_rut_bai_het_han_truoc_ky_khong_chan_khi_chua_khoa_de_tai(tmp_path, monkeypatch):
    """Ca M04-rut-bai-het-han ngoài lượt khoá đề tài: PASS kèm ghi chú quá hạn (bác sĩ 14/12/2026)."""
    sua = next(c[1] for c in CA if c[0] == "M04-rut-bai-het-han")
    _, bc = _cham(tmp_path, monkeypatch, sua, write=True)
    dong = _dong(bc, "G9-AUTO-04")
    assert dong["status"] == "PASS" and "khoá đề tài" in dong["evidence"], dong


def _so_cai(out: Path, ban_ghi: list) -> None:
    (out / "approval_ledger.json").write_text(json.dumps(ban_ghi, ensure_ascii=False), encoding="utf-8",
                                              newline="\n")


def _ban_ghi(cong: str, ref: str, ngay: str) -> dict:
    return {"gate_id": cong, "decision": "APPROVED", "timestamp_utc": f"2026-07-{ngay}T00:00:00+00:00",
            "reviewer_identity_reference": ref}


def test_nguoi_ky_g9_trung_cong_khac_la_chi_dau_khong_chan_khoa(tmp_path, monkeypatch):
    k, bc = _ky(tmp_path, monkeypatch)
    _so_cai(k.out, [_ban_ghi("G2", "DR-A", "01"), _ban_ghi("G9", "DR-A", "02")])
    _, bc = _cham(tmp_path, monkeypatch, write=True, k=k)
    dong = _dong(bc, "G9-HUMAN-10")
    assert dong["status"] == "REVIEW" and "G2" in dong["evidence"]
    assert bc["status"] == G9Q.STATUS_LOCKED, "chỉ dấu độc lập không huỷ khoá"
    _so_cai(k.out, [_ban_ghi("G2", "DR-B", "01"), _ban_ghi("G9", "DR-A", "02")])
    _, bc = _cham(tmp_path, monkeypatch, write=True, k=k)
    assert _dong(bc, "G9-HUMAN-10")["status"] == "PASS"


def test_phan8_da_ky_ma_to_chua_tich_la_chi_dau_khong_chan_khoa(tmp_path, monkeypatch):
    _, bc = _ky(tmp_path, monkeypatch)
    assert _dong(bc, "G9-AUTO-08")["status"] == "REVIEW"
    assert bc["status"] == G9Q.STATUS_LOCKED


def test_phan8_tich_som_khi_con_thieu_la_review(tmp_path, monkeypatch):
    def sua(k: K) -> None:
        k.noi("G9_A10_AUTHOR_INTEGRITY_{s}.md", "\n☑ Đã đủ\n")
        k.r["coi_funding"]["funding_statement"] = ""
    _, bc = _cham(tmp_path, monkeypatch, sua, write=True)
    assert _dong(bc, "G9-AUTO-08")["status"] == "REVIEW"
    _, bc2 = _cham(tmp_path / "b", monkeypatch, lambda k: k.noi("G9_A10_AUTHOR_INTEGRITY_{s}.md", "\n☑ Đã đủ\n"),
                   write=True)
    assert _dong(bc2, "G9-AUTO-08")["status"] == "PASS"


@pytest.mark.parametrize("found,ticked,unticked,pending,approved,muc", [
    (None, 0, 0, False, False, "REVIEW"),
    (True, 2, 0, True, False, "REVIEW"),
    (True, 2, 0, True, True, "PASS"),
    (True, 0, 3, False, True, "REVIEW"),
    (True, 1, 0, False, True, "PASS"),
    (True, 0, 3, True, False, "PASS"),
    (True, 2, 0, False, False, "PASS"),
])
def test_phan8_bon_nhanh(found, ticked, unticked, pending, approved, muc):
    assert G9Q._part8_consistency(found, ticked, unticked, pending, approved)[0] == muc


def test_dem_tich_phan8(tmp_path):
    p = tmp_path / "a10.md"
    p.write_text("# A10\n✅ G2 đã khoá\n☑ ngoài mục 8\n## PHẦN 8\n☑ một\n☒ hai\n[x] ba\n☐ bốn\n[ ] năm\n",
                 encoding="utf-8", newline="\n")
    assert G9Q._part8_tick_state(p) == (True, 3, 2)
    p.write_text("# A10 không có mục cuối\n☑\n", encoding="utf-8", newline="\n")
    assert G9Q._part8_tick_state(p) == (None, 0, 0)
    assert G9Q._part8_tick_state(tmp_path / "vang.md") == (None, 0, 0)


@pytest.mark.parametrize("gia_tri,co", [
    ("___", False), ("-", False), ("none", False), ("Chưa quyết định", False), ("[CẦN ghi]", False),
    ("[TBD]", False), ("<điền ngày>", False), ("", False), ("[Todorov 2020]", True), ("Không có tài trợ", True),
    # Mẫu ngoặc nhọn riêng của G9 bắt được chữ giữ chỗ mà vị từ dùng chung placeholder_contract bỏ lọt
    # (đột biến G9M-RT-01 sống sót ở lượt đầu — hai lớp KHÔNG trùng nhau, cả hai đều cần).
    ("<Filled by PI>", False), ("<username>", False), ("<nickname>", False),
])
def test_noi_dung_that(gia_tri, co):
    assert G9Q._real_text(gia_tri) is co


@pytest.mark.parametrize("gia_tri,co", [("", False), ("x", False), ("2026-12-08", True),
                                        ("2026-12-08T00:00:00Z", True)])
def test_ngay_iso(gia_tri, co):
    assert G9Q._iso_date(gia_tri) is co


def test_duong_dan_ra_ngoai_thu_muc_bi_tu_choi(tmp_path):
    (tmp_path / "con").mkdir()
    assert G9Q._safe_child(tmp_path / "con", "../ngoai.md") is None
    assert G9Q._safe_child(tmp_path / "con", "trong.md") == (tmp_path / "con" / "trong.md").resolve()
    assert G9Q._safe_child(tmp_path / "con", "TBD") is None


def test_quet_lien_he_ba_trang_thai(tmp_path):
    assert G9Q.quet_lien_he(tmp_path / "vang.json")[0] is None
    p = tmp_path / "r.json"
    p.write_text('{"a": "AUTHOR-01"}', encoding="utf-8", newline="\n")
    assert G9Q.quet_lien_he(p)[0] is False
    p.write_text('{"a": "+84 912 345 678"}', encoding="utf-8", newline="\n")
    assert G9Q.quet_lien_he(p)[0] is True


def test_nguon_thu_nghiem_lam_sang_mot_noi():
    """`la_thu_nghiem_lam_sang`: rct · một nhánh · giả thực nghiệm là thử nghiệm; trước–sau, ITS, thuần tập: không."""
    def meta(ma_chuoi: str, bt: Optional[str] = None) -> dict:
        g1: Dict[str, Any] = {"design": ma_chuoi}
        if bt:
            g1[BT.KHOA_G1] = {"ma": bt}
        return {"gate_params": {"G1": g1}}
    assert BT.la_thu_nghiem_lam_sang(meta("rct"))[0] is True
    assert BT.la_thu_nghiem_lam_sang(meta("cohort", "single_arm"))[0] is True
    assert BT.la_thu_nghiem_lam_sang(meta("cohort", "quasi_experimental"))[0] is True
    assert BT.la_thu_nghiem_lam_sang(meta("cohort", "before_after"))[0] is False
    assert BT.la_thu_nghiem_lam_sang(meta("cohort", "interrupted_time_series"))[0] is False
    assert BT.la_thu_nghiem_lam_sang(meta("cohort"))[0] is False
    assert BT.la_thu_nghiem_lam_sang(meta("cohort"), "rct")[0] is True
    assert BT.la_thu_nghiem_lam_sang({})[0] is False
