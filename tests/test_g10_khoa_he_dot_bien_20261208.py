"""Khoá hệ G10 (M1, 08/12/2026): mỗi dòng quyết định của bộ chấm G10 có một phép thử bắt được khi bị làm yếu.

VÌ SAO CÓ
=========
Sổ đột biến định kỳ (`config/dot_bien_dinh_ky.json`) trước ngày 08/12/2026 chỉ có MỘT mục cho
`tools/g10_quality_gate.py` (cặp PMID–DOI SPIRIT 2025) — tức bộ chấm cổng khoá gói phát hành gần như chưa
được chứng minh là bắt được lỗi khi một chốt bị nới. Cùng cách khoá hệ G0 (#560): soạn đột biến cho từng dòng
quyết định của 18 tiêu chí G10, đo, rồi viết phép thử nhắm đúng dòng cho mọi đột biến sống sót. KHÔNG nới chốt.

Mọi đồ gá là tổng hợp, ngoại tuyến, không PII, không chữ ký thật (dùng lại đồ gá «sẵn sàng» của
tests/test_g10_quality_gate.py: chấm sống cổng tiền đề, StudySpec, check_de_cuong được giả lập; từng phép thử
ghi đè đúng một tầng).
Cần bác sĩ kiểm chứng.
"""

from __future__ import annotations

import json
import sys
import zipfile
from pathlib import Path

import pytest

TOOLS = Path(__file__).resolve().parents[1] / "tools"
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

import check_de_cuong  # noqa: E402
import g10_quality_gate as G10Q  # noqa: E402
import gate_contract as GC  # noqa: E402
import han_bien_nhan_de_tai as HB  # noqa: E402
import nhat_quan_xuyen_cong as NQ  # noqa: E402
import pipeline_freshness as PF  # noqa: E402
import research_study_spec as RS  # noqa: E402
import run_g10_assemble as G10A  # noqa: E402
import toan_van_trich_dan as TVT  # noqa: E402

from tests.test_g10_quality_gate import _patch_upstream, _write_ready_fixture  # noqa: E402

STUDY = "SYNTH-G10-KHOA-HE"
TRUOC_DL = "ETHICS_SUBMISSION"
DAY_DU = "RESEARCH_DOSSIER"


# ----------------------------------------------------------------------------------------------------------------
# Đồ gá
# ----------------------------------------------------------------------------------------------------------------
def _sua_json(path: Path, fn) -> None:
    du = json.loads(path.read_text(encoding="utf-8"))
    fn(du)
    path.write_text(json.dumps(du, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n")


def _sua_readiness(out: Path, fn) -> None:
    _sua_json(out / G10Q.READINESS_JSON, fn)


def _dat_muc_dich(out: Path, purpose: str) -> None:
    _sua_readiness(out, lambda d: d["release"].__setitem__("purpose", purpose))


def _ghi_lai_dau_lap(out: Path) -> None:
    """Ghi lại dấu lắp ráp .md/.docx như run_g10_assemble (để cô lập đúng một tiêu chí khi sửa nội dung)."""
    def _f(cp):
        cp["artifacts"] = {
            "de_cuong_md_sha256": G10Q._sha256(out / f"DE_CUONG_THONG_NHAT_{STUDY}.md"),
            "de_cuong_docx_sha256": G10Q._sha256(out / f"DE_CUONG_THONG_NHAT_{STUDY}.docx"),
        }
    _sua_json(out / G10Q.CHECKPOINT_JSON, _f)


def _ghi_docx(path: Path, chu: str) -> None:
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("word/document.xml", f"<w:document><w:body><w:p>{chu}</w:p></w:body></w:document>")


@pytest.fixture
def goi(tmp_path, monkeypatch):
    """Gói G10 «sẵn sàng» (mục đích đầy đủ), tầng tiền đề giả lập đạt. Trả (thư mục, trạng thái duyệt)."""
    _write_ready_fixture(tmp_path, STUDY)
    approval = {"g10": False, "song": {}}
    _patch_upstream(monkeypatch, approval)
    return tmp_path, approval


def _cham(out: Path, write: bool = False) -> dict:
    return G10Q.evaluate_study(STUDY, out, repo_root=out, write=write)


def _tc(report: dict, ma: str) -> dict:
    return next(r for r in report["automatic_criteria"] if r["id"] == ma)


def _st(report: dict, ma: str) -> str:
    return _tc(report, ma)["status"]


def _khoa_manifest(out: Path) -> None:
    """Lượt ghi trước ký: lưu manifest hiện hành vào checkpoint (như PI thấy lúc READY)."""
    assert _cham(out, write=True)["status"] == G10Q.STATUS_READY


# ----------------------------------------------------------------------------------------------------------------
# Đối chứng dương: gói đủ ⇒ READY (không LOCKED khi chưa có chữ ký PI)
# ----------------------------------------------------------------------------------------------------------------
def test_doi_chung_goi_du_la_ready_khong_locked(goi):
    out, _ = goi
    _khoa_manifest(out)
    r = _cham(out)
    assert r["status"] == G10Q.STATUS_READY
    assert all(row["status"] == "PASS" for row in r["automatic_criteria"] if row["id"] != "G10-HUMAN-05")


def test_doi_chung_goi_truoc_du_lieu_ready(goi):
    out, _ = goi
    _dat_muc_dich(out, TRUOC_DL)
    _khoa_manifest(out)
    assert _cham(out)["status"] == G10Q.STATUS_READY


# ----------------------------------------------------------------------------------------------------------------
# Mục đích phát hành → tiền đề
# ----------------------------------------------------------------------------------------------------------------
def test_muc_dich_ngoai_danh_muc_la_chua_chon():
    assert G10Q.muc_dich_phat_hanh({"release": {"purpose": "nop-cho-vui"}}) is None
    assert G10Q.muc_dich_phat_hanh({"release": {"purpose": " ethics_submission "}}) == TRUOC_DL


def test_muc_dich_chua_chon_doi_du_g0_g9():
    yc = G10Q.yeu_cau_tien_de(None)
    assert yc["cong"] == G10Q.CONG_DAY_DU
    assert yc["khoa"] == ("G2", "G4", "G5", "G8", "G9")
    assert G10Q.yeu_cau_tien_de(DAY_DU)["khoa"] == ("G2", "G4", "G5", "G8", "G9")


def test_truoc_du_lieu_chi_g2_g4_duoc_o_muc_ready():
    yc = G10Q.yeu_cau_tien_de(TRUOC_DL)
    assert yc["cong"] == ("G0", "G1", "G2", "G3", "G4")
    assert yc["chap_nhan_san_sang"] == frozenset({"G2", "G4"})
    assert yc["khoa"] == ()


def test_checkpoint_theo_muc_dich_bo_cong_sau_du_lieu():
    assert G10Q.checkpoint_theo_muc_dich({"G0": 1, "G4": 4, "G5": 5}, TRUOC_DL) == {"G0": 1, "G4": 4, "G5": None}
    assert G10Q.checkpoint_theo_muc_dich({"G5": 5}, DAY_DU) == {"G5": 5}


def test_loc_do_tuoi_truoc_du_lieu_giu_van_de_cua_g0_g4():
    vao = [
        {"gate": "G4", "kind": "stale"},
        {"gate": "G6", "kind": "stale"},
        {"gate": "G10", "kind": "stale", "offending_upstream": ["G3"]},
        {"gate": "G10", "kind": "stale", "offending_upstream": ["G6", "G7"]},
    ]
    ra = G10Q.loc_do_tuoi_truoc_du_lieu(vao)
    assert {"gate": "G4", "kind": "stale"} in ra
    assert {"gate": "G10", "kind": "stale", "offending_upstream": ["G3"]} in ra
    assert len(ra) == 2


def test_tien_de_song_g7_g9_ready_khong_phai_dat_blocked_la_block(goi):
    out, approval = goi
    approval["song"].update({"G7": "READY", "G8": "BLOCKED"})
    td = G10Q.tien_de_song(STUDY, out, out)
    assert td["G7"]["status"] == "REVIEW"
    assert td["G8"]["status"] == "BLOCK"
    assert td["G9"]["status"] == "PASS"


# ----------------------------------------------------------------------------------------------------------------
# G10-AUTO-01 — schema
# ----------------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("tep,khoa,gia_tri", [
    (G10Q.CHECKPOINT_JSON, "gate", "G9"),
    (G10Q.CHECKPOINT_JSON, "study", "DE-TAI-KHAC"),
    (G10Q.CHECKPOINT_JSON, "quality_contract_version", "G10-2025.0"),
    (G10Q.READINESS_JSON, "schema_version", "G10-2025.0"),
    (G10Q.READINESS_JSON, "study", "DE-TAI-KHAC"),
    (G10Q.READINESS_JSON, "disclaimer", ""),
])
def test_auto01_sai_schema_la_block(goi, tep, khoa, gia_tri):
    out, _ = goi
    _sua_json(out / tep, lambda d: d.__setitem__(khoa, gia_tri))
    assert _st(_cham(out), "G10-AUTO-01") == "BLOCK"


# ----------------------------------------------------------------------------------------------------------------
# G10-AUTO-02 — đủ checkpoint + guardrail đề cương chấm lại
# ----------------------------------------------------------------------------------------------------------------
def test_auto02_thieu_checkpoint_cong_tien_de_la_block(goi):
    out, _ = goi
    (out / "G7_checkpoint.json").unlink()
    tc = _tc(_cham(out), "G10-AUTO-02")
    assert tc["status"] == "BLOCK" and "'G7'" in tc["evidence"]


def test_auto02_de_cuong_cham_lai_hong_la_block(goi, monkeypatch):
    out, _ = goi
    monkeypatch.setattr(G10Q, "_guardrail_de_cuong_song", lambda *_a, **_k: (False, "check_de_cuong sống: lỗi"))
    assert _st(_cham(out), "G10-AUTO-02") == "BLOCK"


def test_guardrail_de_cuong_song_fail_closed(tmp_path, monkeypatch):
    ok, ly_do = G10Q._guardrail_de_cuong_song(STUDY, tmp_path)
    assert ok is False and "chưa có" in ly_do
    (tmp_path / f"DE_CUONG_THONG_NHAT_{STUDY}.md").write_text("x\n", encoding="utf-8", newline="\n")

    def _hong(*_a, **_k):
        raise RuntimeError("hỏng")
    monkeypatch.setattr(check_de_cuong, "validate", _hong)
    assert G10Q._guardrail_de_cuong_song(STUDY, tmp_path)[0] is False
    monkeypatch.setattr(check_de_cuong, "validate", lambda *_a, **_k: {"passed": False, "errors": ["thiếu §Đạo đức"]})
    assert G10Q._guardrail_de_cuong_song(STUDY, tmp_path)[0] is False
    monkeypatch.setattr(check_de_cuong, "validate", lambda *_a, **_k: {"passed": True, "errors": []})
    assert G10Q._guardrail_de_cuong_song(STUDY, tmp_path)[0] is True


# ----------------------------------------------------------------------------------------------------------------
# G10-AUTO-02B — cổng tiền đề chấm sống
# ----------------------------------------------------------------------------------------------------------------
def test_auto02b_goi_day_du_g3_ready_chua_dat(goi):
    out, approval = goi
    approval["song"]["G3"] = "READY"
    tc = _tc(_cham(out), "G10-AUTO-02B")
    assert tc["status"] == "REVIEW" and "G3" in tc["evidence"]


def test_auto02b_truoc_du_lieu_g3_ready_chua_dat_g4_ready_dat_g4_draft_chua(goi):
    out, approval = goi
    _dat_muc_dich(out, TRUOC_DL)
    approval["song"]["G4"] = "READY"
    assert _st(_cham(out), "G10-AUTO-02B") == "PASS"
    approval["song"]["G4"] = "DRAFT"
    assert _st(_cham(out), "G10-AUTO-02B") == "REVIEW"
    approval["song"].update({"G4": "PASS", "G3": "READY"})
    assert _st(_cham(out), "G10-AUTO-02B") == "REVIEW"


def test_auto02b_cong_khong_cham_duoc_la_review(goi, monkeypatch):
    out, _ = goi
    that = G10Q.tien_de_song
    monkeypatch.setattr(G10Q, "tien_de_song", lambda *a, **k: {g: v for g, v in that(*a, **k).items() if g != "G3"})
    tc = _tc(_cham(out), "G10-AUTO-02B")
    assert tc["status"] == "REVIEW" and "không chấm được" in tc["evidence"]


def test_auto02b_cong_tien_de_blocked_la_block(goi):
    out, approval = goi
    approval["song"]["G3"] = "BLOCKED"
    assert _st(_cham(out), "G10-AUTO-02B") == "BLOCK"


# ----------------------------------------------------------------------------------------------------------------
# G10-AUTO-03 — độ tươi
# ----------------------------------------------------------------------------------------------------------------
def test_auto03_khong_tuoi_la_block_va_chi_truoc_du_lieu_moi_loc(goi, monkeypatch):
    out, _ = goi
    monkeypatch.setattr(PF, "stale_report", lambda *_a, **_k: {
        "fresh": False, "issues": [{"gate": "G6", "kind": "stale", "offending_upstream": ["G5"]}]})
    assert _st(_cham(out), "G10-AUTO-03") == "BLOCK"
    _dat_muc_dich(out, TRUOC_DL)
    assert _st(_cham(out), "G10-AUTO-03") == "PASS"


def test_auto03_bo_do_hong_la_block(goi, monkeypatch):
    out, _ = goi

    def _hong(*_a, **_k):
        raise RuntimeError("bộ đo hỏng")
    monkeypatch.setattr(PF, "stale_report", _hong)
    assert _st(_cham(out), "G10-AUTO-03") == "BLOCK"


# ----------------------------------------------------------------------------------------------------------------
# G10-AUTO-04 — cổng cứng còn khoá
# ----------------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("ham,cong", [
    ("g4_quality_contract_satisfied", "G4"),
    ("g5_quality_contract_satisfied", "G5"),
    ("g9_quality_contract_satisfied", "G9"),
])
def test_auto04_hop_dong_cong_cung_mat_hieu_luc(goi, monkeypatch, ham, cong):
    out, _ = goi
    monkeypatch.setattr(GC, ham, lambda *_a, **_k: False)
    tc = _tc(_cham(out), "G10-AUTO-04")
    assert tc["status"] == "REVIEW" and f"{cong}=False" in tc["evidence"]


def test_auto04_g8_cham_song_chua_pass(goi):
    out, approval = goi
    approval["song"]["G8"] = "READY"
    tc = _tc(_cham(out), "G10-AUTO-04")
    assert tc["status"] == "REVIEW" and "G8=False" in tc["evidence"]


# ----------------------------------------------------------------------------------------------------------------
# G10-AUTO-05 — A12
# ----------------------------------------------------------------------------------------------------------------
def test_auto05_pham_vi_a12_theo_muc_dich(goi, monkeypatch):
    out, _ = goi
    goi_cong = []
    monkeypatch.setattr(G10A, "citation_verification_ok",
                        lambda *_a, **k: (goi_cong.append(k.get("cong")), (True, ""))[1])
    _cham(out)
    _dat_muc_dich(out, TRUOC_DL)
    _cham(out)
    assert goi_cong == ["G10", None]


def test_auto05_bien_nhan_het_han_luc_ky_la_review(goi, monkeypatch):
    """Khi KHOÁ ĐỀ TÀI (bác sĩ 14/12/2026 — lúc duy nhất hạn biên nhận chặn)."""
    out, approval = goi
    monkeypatch.setattr(G10A, "han_bien_nhan_rut_bai", lambda *_a, **_k: ("biên nhận rút bài quá 30 ngày", 45))
    with HB.giai_doan_khoa_de_tai():
        tc = _tc(_cham(out), "G10-AUTO-05")
        assert tc["status"] == "REVIEW" and "30 ngày" in tc["evidence"]
        approval["g10"] = True
        assert _st(_cham(out), "G10-AUTO-05") == "PASS"  # đã khoá ⇒ chỉ cảnh báo


def test_auto05_bien_nhan_het_han_truoc_khoa_de_tai_chi_ghi_chu(goi, monkeypatch):
    """Trong thời gian thực hiện đề tài: quá hạn ⇒ PASS kèm ghi chú; mốc không đo được (tuổi None) vẫn REVIEW."""
    out, _approval = goi
    monkeypatch.setattr(G10A, "han_bien_nhan_rut_bai", lambda *_a, **_k: ("biên nhận rút bài quá 30 ngày", 45))
    tc = _tc(_cham(out), "G10-AUTO-05")
    assert tc["status"] == "PASS" and "30 ngày" in tc["evidence"] and "khoá đề tài" in tc["evidence"], tc
    monkeypatch.setattr(G10A, "han_bien_nhan_rut_bai", lambda *_a, **_k: ("không đọc được mốc kiểm", None))
    assert _st(_cham(out), "G10-AUTO-05") == "REVIEW"
    monkeypatch.setattr(G10A, "han_bien_nhan_rut_bai", lambda *_a, **_k: ("mốc ở tương lai", -5.0))
    assert _st(_cham(out), "G10-AUTO-05") == "REVIEW"


def test_auto05_bo_kiem_hong_la_review(goi, monkeypatch):
    out, _ = goi

    def _hong(*_a, **_k):
        raise RuntimeError("A12 hỏng")
    monkeypatch.setattr(G10A, "citation_verification_ok", _hong)
    assert _st(_cham(out), "G10-AUTO-05") == "REVIEW"


# ----------------------------------------------------------------------------------------------------------------
# G10-AUTO-12 — toàn văn
# ----------------------------------------------------------------------------------------------------------------
def test_auto12_chua_khoa_khong_ha_thanh_canh_bao(goi, monkeypatch):
    out, approval = goi
    monkeypatch.setattr(TVT, "tieu_chi_g10", lambda *_a, **_k: ("BLOCK", "còn trích bài đã loại"))
    assert _st(_cham(out), "G10-AUTO-12") == "BLOCK"
    approval["g10"] = True
    assert _st(_cham(out), "G10-AUTO-12") == "PASS"


def test_auto12_bo_chot_hong_la_review(goi, monkeypatch):
    out, _ = goi

    def _hong(*_a, **_k):
        raise RuntimeError("bộ chốt hỏng")
    monkeypatch.setattr(TVT, "tieu_chi_g10", _hong)
    assert _st(_cham(out), "G10-AUTO-12") == "REVIEW"


# ----------------------------------------------------------------------------------------------------------------
# G10-AUTO-06 — StudySpec tính lại
# ----------------------------------------------------------------------------------------------------------------
_SPEC_DU = {"scientific_content_complete": True, "protocol_content_complete": True,
            "missing_requirements": [], "semantic_issues": []}


@pytest.mark.parametrize("sua,lech", [
    ({"scientific_content_complete": False}, None),
    ({"protocol_content_complete": False}, None),
    ({"missing_requirements": [{"id": "D12"}]}, None),
    ({"semantic_issues": [{"code": "SEM-01", "severity": "ERROR"}]}, None),
    ({}, "StudySpec tính lại khác bản đã lắp"),
])
def test_auto06_studyspec_chua_hoan_chinh(goi, monkeypatch, sua, lech):
    out, _ = goi
    monkeypatch.setattr(G10Q, "_study_spec_song", lambda *_a, **_k: (dict(_SPEC_DU, **sua), lech))
    assert _st(_cham(out), "G10-AUTO-06") == "REVIEW"


def test_auto06_canh_bao_khong_chan(goi, monkeypatch):
    out, _ = goi
    monkeypatch.setattr(G10Q, "_study_spec_song", lambda *_a, **_k: (
        dict(_SPEC_DU, semantic_issues=[{"code": "SEM-02", "severity": "WARNING"}]), None))
    assert _st(_cham(out), "G10-AUTO-06") == "PASS"


def test_auto06_khong_tinh_lai_duoc_la_review(goi, monkeypatch):
    out, _ = goi

    def _hong(*_a, **_k):
        raise RuntimeError("StudySpec hỏng")
    monkeypatch.setattr(G10Q, "_study_spec_song", _hong)
    assert _st(_cham(out), "G10-AUTO-06") == "REVIEW"


def test_study_spec_song_so_voi_ban_da_lap(tmp_path, monkeypatch):
    monkeypatch.setattr(G10A, "load_checkpoints", lambda *_a, **_k: {})
    monkeypatch.setattr(G10A, "load_meta", lambda *_a, **_k: {})
    monkeypatch.setattr(RS, "sap_song", lambda *_a, **_k: None)
    monkeypatch.setattr(RS, "build_study_spec", lambda *_a, **_k: {"design": "rct", "n": 200})
    monkeypatch.setattr(RS, "evaluate_study_spec", lambda *_a, **_k: {"ok": True})
    tep = tmp_path / f"STUDY_SPEC_{STUDY}.json"
    tep.write_text(json.dumps({"design": "rct", "n": 200, "_evaluation": {"x": 1}}), encoding="utf-8", newline="\n")
    assert G10Q._study_spec_song(STUDY, tmp_path)[1] is None
    tep.write_text(json.dumps({"design": "rct", "n": 150}), encoding="utf-8", newline="\n")
    assert G10Q._study_spec_song(STUDY, tmp_path)[1]


# ----------------------------------------------------------------------------------------------------------------
# G10-AUTO-11 — nhất quán xuyên cổng
# ----------------------------------------------------------------------------------------------------------------
def test_auto11_bo_doi_chieu_hong_la_review(goi, monkeypatch):
    out, _ = goi

    def _hong(*_a, **_k):
        raise RuntimeError("đối chiếu hỏng")
    monkeypatch.setattr(NQ, "doi_chieu", _hong)
    assert _st(_cham(out), "G10-AUTO-11") == "REVIEW"


# ----------------------------------------------------------------------------------------------------------------
# G10-HUMAN-01 — khối release
# ----------------------------------------------------------------------------------------------------------------
def _release_du() -> dict:
    return {"release": {
        "purpose": DAY_DU, "package_version": "1.0.0", "target_system_or_recipient_ref": "REPO-REF-01",
        "target_requirements_checked": True, "prepared_at": "2026-12-08T00:00:00+00:00", "owner_ref": "PI-REF-01",
        "change_log_reviewed": True, "final_files_confirmed": True, "no_unresolved_critical_issues": True,
        "prepared_for_pi_review": True}}


def test_human01_release_du_la_dat():
    assert G10Q._release_readiness_ok(_release_du())[0] is True


@pytest.mark.parametrize("khoa,sai", [
    ("purpose", "NOP-CHO-VUI"),
    ("package_version", "[CẦN phiên bản]"),
    ("target_system_or_recipient_ref", None),
    ("target_requirements_checked", "yes"),
    ("prepared_at", "hôm qua"),
    ("owner_ref", "___"),
    ("change_log_reviewed", "yes"),
    ("final_files_confirmed", False),
    ("no_unresolved_critical_issues", None),
    ("prepared_for_pi_review", 1),
])
def test_human01_moi_truong_phai_that(khoa, sai):
    p = _release_du()
    p["release"][khoa] = sai
    ok, bang = G10Q._release_readiness_ok(p)
    assert ok is False and "completed=9/10" in bang


def test_iso_datetime_sai_dang():
    assert G10Q._iso_datetime("hôm qua") is False
    assert G10Q._iso_datetime("2026-12-08T10:00:00Z") is True


def test_real_text_tu_rong_va_o_trong_chung():
    for v in ("N/A", "n/a", "none", "chưa quyết định", "___", "TO BE COMPLETED", "[CẦN mã]"):
        assert G10Q._real_text(v) is False, v
    assert G10Q._real_text("ARCHIVE-REF-01") is True


def test_real_text_mau_rieng_g10_ngoac_nhon_ten_ngay():
    """Ô mẫu ngoặc nhọn chứa «name/date» mà hợp đồng chung KHÔNG nhận ra (đo 08/12: «<username>», «<datetime>»,
    «exports/<study_name>/…») — CHỈ mẫu riêng _PLACEHOLDER_RE chặn; bỏ nó thì mã tham chiếu giả thành «thật»."""
    for v in ("<username>", "<datetime>", "<update_date>"):
        assert G10Q._real_text(v) is False, v
    assert G10Q._real_text("exports/<study_name>/f.md", ho=G10Q._HO_DUONG_DAN) is False


def test_human01_ma_tham_chieu_la_o_mau_ngoac_nhon(goi):
    out, _ = goi
    _sua_readiness(out, lambda d: d["release"].__setitem__("owner_ref", "<username>"))
    assert _st(_cham(out), "G10-HUMAN-01") == "REVIEW"


# ----------------------------------------------------------------------------------------------------------------
# G10-HUMAN-02/03/04
# ----------------------------------------------------------------------------------------------------------------
def test_human02_goi_day_du_doi_ban_thao_truoc_du_lieu_thi_mien(goi):
    out, _ = goi
    _sua_readiness(out, lambda d: d["cross_document_consistency"].__setitem__("manuscript_results_consistent", False))
    assert _st(_cham(out), "G10-HUMAN-02") == "REVIEW"
    _dat_muc_dich(out, TRUOC_DL)
    assert _st(_cham(out), "G10-HUMAN-02") == "PASS"


def test_human02_xac_nhan_phai_la_true_that(goi):
    out, _ = goi
    _sua_readiness(out, lambda d: d["cross_document_consistency"].__setitem__("protocol_sap_consistent", "yes"))
    assert _st(_cham(out), "G10-HUMAN-02") == "REVIEW"


def test_human03_quyen_phat_hanh_phai_xac_nhan(goi):
    out, _ = goi
    _sua_readiness(out, lambda d: d["privacy_and_permissions"].__setitem__("external_release_permissions_confirmed",
                                                                          False))
    tc = _tc(_cham(out), "G10-HUMAN-03")
    assert tc["status"] == "REVIEW" and "external_release_permissions_confirmed" in tc["evidence"]


def test_human04_moi_truong_phan_mem_chi_mien_truoc_du_lieu(goi):
    out, _ = goi
    _sua_readiness(out, lambda d: d["archive_and_reproducibility"].__setitem__("software_environment_captured", False))
    assert _st(_cham(out), "G10-HUMAN-04") == "REVIEW"
    _dat_muc_dich(out, TRUOC_DL)
    assert _st(_cham(out), "G10-HUMAN-04") == "PASS"


def test_human04_co_va_ma_phai_that(goi):
    out, _ = goi
    _sua_readiness(out, lambda d: d["archive_and_reproducibility"].__setitem__("audit_trail_preserved", "yes"))
    assert _st(_cham(out), "G10-HUMAN-04") == "REVIEW"
    _sua_readiness(out, lambda d: d["archive_and_reproducibility"].update(
        {"audit_trail_preserved": True, "archive_location_ref": "[CẦN nơi lưu]"}))
    assert _st(_cham(out), "G10-HUMAN-04") == "REVIEW"


# ----------------------------------------------------------------------------------------------------------------
# G10-AUTO-07/08 — không tự xưng, không PII liên hệ
# ----------------------------------------------------------------------------------------------------------------
def test_auto07_vang_co_hoac_tu_xung_la_block(goi):
    out, _ = goi
    _sua_readiness(out, lambda d: d.__setitem__("automation_limits", {}))
    assert _st(_cham(out), "G10-AUTO-07") == "BLOCK"
    _sua_readiness(out, lambda d: d.__setitem__("automation_limits", {
        "external_submission_performed_by_g10": True, "receipt_or_acceptance_claimed_by_g10": False}))
    assert _st(_cham(out), "G10-AUTO-07") == "BLOCK"


def test_auto08_chua_co_readiness_van_chan(goi):
    out, _ = goi
    (out / G10Q.READINESS_JSON).unlink()
    tc = _tc(_cham(out), "G10-AUTO-08")
    assert tc["status"] == "BLOCK" and "chưa đo" in tc["evidence"]
    assert G10Q.quet_lien_he(out / G10Q.READINESS_JSON)[0] is None


def test_quet_lien_he_bat_email_va_dien_thoai(tmp_path):
    t = tmp_path / "r.json"
    t.write_text('{"owner_ref": "lien-he a.b@vien.vn"}\n', encoding="utf-8", newline="\n")
    assert G10Q.quet_lien_he(t)[0] is True
    t.write_text('{"owner_ref": "goi 0912 345 678"}\n', encoding="utf-8", newline="\n")
    assert G10Q.quet_lien_he(t)[0] is True
    t.write_text('{"owner_ref": "PI-REF-01"}\n', encoding="utf-8", newline="\n")
    assert G10Q.quet_lien_he(t)[0] is False


def test_lien_lac_ca_nhan_tai_lieu():
    assert G10Q._co_lien_lac_ca_nhan("doi:10.1007/s11606-026-10477-5") is False
    assert G10Q._co_lien_lac_ca_nhan("liên hệ a.b@vien.vn") is True
    # Chữ hiển thị .docx nối các ô bảng bằng xuống dòng: ô «1.0» rồi ô «2026-11-16 17:34» — dò CẢ khối thì ghép thành
    # «0⏎2026-11-16 17» khớp mẫu số điện thoại (báo nhầm 16/11/2026); dò TỪNG DÒNG thì không.
    assert G10Q._PHONE_RE.search("1.0\n2026-11-16 17:34")  # tiền đề: mẫu thật sự vắt qua dòng
    assert G10Q._co_lien_lac_ca_nhan("1.0\n2026-11-16 17:34") is False
    assert G10Q._co_lien_lac_ca_nhan("| 1.0 |\n2026-11-16 17:34") is False
    assert G10Q._co_lien_lac_ca_nhan("gọi 0912 345 678") is True


# ----------------------------------------------------------------------------------------------------------------
# G10-AUTO-09 — tài liệu gói
# ----------------------------------------------------------------------------------------------------------------
def test_auto09_tep_goi_vang_la_thieu(goi):
    out, _ = goi
    (out / f"G4_A5_SAP_FINAL_{STUDY}.md").unlink()
    tc = _tc(_cham(out), "G10-AUTO-09")
    assert tc["status"] != "PASS" and "g4_sap_final" in tc["evidence"]


def test_auto09_o_trong_goi_quyet_dinh_la_review(goi):
    out, _ = goi
    (out / f"GOI_QUYET_DINH_{STUDY}.md").write_text("Quyết định: [CẦN điền số]\n", encoding="utf-8", newline="\n")
    tc = _tc(_cham(out), "G10-AUTO-09")
    assert tc["status"] == "REVIEW" and "placeholders=['decision_package']" in tc["evidence"]


@pytest.mark.parametrize("noi_dung,danh_sach", [
    ("Theo system prompt của agent.\n", "internal_traces=['decision_package']"),
    ("Liên hệ a.b@vien.vn\n", "contact_pii=['decision_package']"),
])
def test_auto09_dau_vet_noi_bo_va_lien_he_trong_md_la_block(goi, noi_dung, danh_sach):
    out, _ = goi
    (out / f"GOI_QUYET_DINH_{STUDY}.md").write_text(noi_dung, encoding="utf-8", newline="\n")
    tc = _tc(_cham(out), "G10-AUTO-09")
    assert tc["status"] == "BLOCK" and danh_sach in tc["evidence"]


@pytest.mark.parametrize("chu,danh_sach,muc", [
    ("[CẦN điền nơi thực hiện]", "placeholders=['final_protocol_docx']", "REVIEW"),
    ("agent scratchpad", "internal_traces=['final_protocol_docx']", "BLOCK"),
    ("liên hệ a.b@vien.vn", "contact_pii=['final_protocol_docx']", "BLOCK"),
])
def test_auto09_chu_hien_thi_docx(goi, chu, danh_sach, muc):
    out, _ = goi
    _ghi_docx(out / f"DE_CUONG_THONG_NHAT_{STUDY}.docx", chu)
    _ghi_lai_dau_lap(out)
    tc = _tc(_cham(out), "G10-AUTO-09")
    assert tc["status"] == muc and danh_sach in tc["evidence"]


def test_auto09_docx_hong_la_block(goi):
    out, _ = goi
    (out / f"DE_CUONG_THONG_NHAT_{STUDY}.docx").write_bytes(b"khong phai zip")
    _ghi_lai_dau_lap(out)
    tc = _tc(_cham(out), "G10-AUTO-09")
    assert tc["status"] == "BLOCK" and "invalid_docx_container=true" in tc["evidence"]


@pytest.mark.parametrize("md,docx_hong,danh_sach,muc", [
    ("Số quyết định: [CẦN số quyết định]\n", False, "placeholders=['irb_protocol_md']", "REVIEW"),
    ("Liên hệ a.b@vien.vn\n", False, "contact_pii=['irb_protocol_md']", "BLOCK"),
    ("Đề cương nộp.\n", True, "unreadable_irb_protocol=true", "BLOCK"),
])
def test_auto09_ban_nop_hoi_dong(goi, md, docx_hong, danh_sach, muc):
    out, _ = goi
    ten = G10Q._TEN_DE_CUONG_NOP.format(study=STUDY)
    (out / f"{ten}.md").write_text(md, encoding="utf-8", newline="\n")
    if docx_hong:
        (out / f"{ten}.docx").write_bytes(b"khong phai zip")
    else:
        _ghi_docx(out / f"{ten}.docx", "Đề cương nộp")
    tc = _tc(_cham(out), "G10-AUTO-09")
    assert tc["status"] == muc and danh_sach in tc["evidence"]


def test_auto09_de_cuong_sua_tay_sau_lap(goi):
    out, _ = goi
    (out / f"DE_CUONG_THONG_NHAT_{STUDY}.md").write_text("Final protocol, sửa tay.\n", encoding="utf-8", newline="\n")
    tc = _tc(_cham(out), "G10-AUTO-09")
    assert tc["status"] == "REVIEW" and "KHÁC bản đã lắp" in tc["evidence"]


def test_auto09_duong_dan_ngoai_thu_muc_la_block(goi):
    out, _ = goi
    _sua_readiness(out, lambda d: d.__setitem__("additional_artifacts", ["../ngoai_de_tai.md"]))
    tc = _tc(_cham(out), "G10-AUTO-09")
    assert tc["status"] == "BLOCK" and "additional_artifact_1:unsafe_or_placeholder" in tc["evidence"]


def test_placeholder_hits_tung_ho():
    assert "L1:[TODO viết]" in G10Q._placeholder_hits("[TODO viết]")
    assert G10Q._placeholder_hits("Nơi: [nơi thực hiện]") == ["L1:[nơi thực hiện]"]
    assert G10Q._placeholder_hits("| N | ? | 200 |") == ["L1:? | 200 |"]
    assert G10Q._placeholder_hits("Mã thiết kế `None`") == ["L1:`None`"]
    assert G10Q._placeholder_hits("🚧 BẢN NHÁP — CHƯA SẴN SÀNG NỘP") == ["L1:BẢN NHÁP —"]
    assert G10Q._placeholder_hits("| Phiên bản tài liệu |  |") == ["L1:Phiên bản tài liệu: ô giá trị trống"]
    assert G10Q._placeholder_hits("nằm viện < 3 ngày hoặc tuổi > 80") == []


# ----------------------------------------------------------------------------------------------------------------
# Gói & manifest
# ----------------------------------------------------------------------------------------------------------------
def test_package_files_theo_muc_dich(goi):
    out, _ = goi
    rd = json.loads((out / G10Q.READINESS_JSON).read_text(encoding="utf-8"))
    files, invalid = G10Q._package_files(STUDY, out, rd)
    can = {"g7_manuscript", "g8_peer_review_report", "g9_checkpoint", "g4_sap_final", "g2_ethics_package"}
    assert can <= set(files)
    assert invalid == []
    rd["release"]["purpose"] = TRUOC_DL
    files, _ = G10Q._package_files(STUDY, out, rd)
    assert "g4_sap_final" in files and "g7_manuscript" not in files


def test_package_files_ban_nop_mot_nua_doi_du_cap(goi):
    out, _ = goi
    (out / (G10Q._TEN_DE_CUONG_NOP.format(study=STUDY) + ".md")).write_text("x\n", encoding="utf-8", newline="\n")
    rd = json.loads((out / G10Q.READINESS_JSON).read_text(encoding="utf-8"))
    files, _ = G10Q._package_files(STUDY, out, rd)
    assert "irb_protocol_docx" in files
    assert "irb_protocol_docx" in _tc(_cham(out), "G10-AUTO-09")["evidence"]


def test_package_files_additional_artifacts_sai_kieu(goi):
    out, _ = goi
    rd = json.loads((out / G10Q.READINESS_JSON).read_text(encoding="utf-8"))
    rd["additional_artifacts"] = "phu_luc.md"
    assert G10Q._package_files(STUDY, out, rd)[1] == ["additional_artifacts:not_list"]


def test_safe_child(tmp_path):
    (tmp_path.parent / "ngoai.md").write_text("x\n", encoding="utf-8", newline="\n")
    assert G10Q._safe_child(tmp_path, "../ngoai.md") is None
    assert G10Q._safe_child(tmp_path, "[CẦN tên tệp]") is None
    assert G10Q._safe_child(tmp_path, "phu_luc.md") == (tmp_path / "phu_luc.md").resolve()


def test_manifest_ghi_sha_tung_tep_va_so_khop_tung_tep(tmp_path):
    a = tmp_path / "a.md"
    a.write_text("a\n", encoding="utf-8", newline="\n")
    m = G10Q._manifest(tmp_path, {"a": a})
    assert m["files"]["a"]["sha256"] == G10Q._sha256(a) and len(m["files"]["a"]["sha256"]) == 64
    assert G10Q._manifest_matches({"a": 1}, {"a": 2}) is False
    assert G10Q._manifest_matches(m, dict(m)) is True


# ----------------------------------------------------------------------------------------------------------------
# G10-AUTO-10 — manifest trước/sau ký
# ----------------------------------------------------------------------------------------------------------------
def test_auto10_doi_tep_truoc_ky_ma_khong_ghi_lai_la_review(goi):
    out, _ = goi
    _khoa_manifest(out)
    (out / f"GOI_QUYET_DINH_{STUDY}.md").write_text("Đổi sau READY.\n", encoding="utf-8", newline="\n")
    assert _st(_cham(out), "G10-AUTO-10") == "REVIEW"


def test_auto10_doi_tep_sau_ky_la_block(goi):
    out, approval = goi
    _khoa_manifest(out)
    approval["g10"] = True
    (out / f"GOI_QUYET_DINH_{STUDY}.md").write_text("Đổi sau khi PI ký.\n", encoding="utf-8", newline="\n")
    r = _cham(out)
    assert _st(r, "G10-AUTO-10") == "BLOCK" and r["status"] == G10Q.STATUS_BLOCKED


# ----------------------------------------------------------------------------------------------------------------
# Kết luận + lượt ghi
# ----------------------------------------------------------------------------------------------------------------
def test_ket_luan_da_ky_ma_tien_de_mat_hieu_luc_la_blocked(goi, monkeypatch):
    out, approval = goi
    _khoa_manifest(out)
    approval["g10"] = True
    monkeypatch.setattr(GC, "g9_quality_contract_satisfied", lambda *_a, **_k: False)
    r = _cham(out)
    assert not any(row["status"] == "BLOCK" for row in r["automatic_criteria"])
    assert r["status"] == G10Q.STATUS_BLOCKED


def test_ket_luan_co_block_chua_ky_la_blocked(goi, monkeypatch):
    out, _ = goi
    _khoa_manifest(out)
    monkeypatch.setattr(PF, "stale_report", lambda *_a, **_k: {"fresh": False, "issues": [{"gate": "G3"}]})
    assert _cham(out)["status"] == G10Q.STATUS_BLOCKED


def test_ket_luan_review_chua_ky_la_draft(goi):
    out, _ = goi
    _khoa_manifest(out)
    _sua_readiness(out, lambda d: d["privacy_and_permissions"].__setitem__("access_controls_confirmed", False))
    _khoa_manifest_lai = _cham(out, write=True)
    assert _khoa_manifest_lai["status"] == G10Q.STATUS_DRAFT
    assert _cham(out)["status"] == G10Q.STATUS_DRAFT


def test_luot_ghi_khong_dong_checkpoint_da_ky(goi):
    out, approval = goi
    _khoa_manifest(out)
    approval["g10"] = True
    truoc = (out / G10Q.CHECKPOINT_JSON).read_bytes()
    (out / f"GOI_QUYET_DINH_{STUDY}.md").write_text("Đổi sau khi PI ký.\n", encoding="utf-8", newline="\n")
    _cham(out, write=True)
    assert (out / G10Q.CHECKPOINT_JSON).read_bytes() == truoc


def test_cli_no_write_cham_chi_doc(monkeypatch, capsys):
    """THÊM 08/12/2026: `--no-write` chấm lại không ghi báo cáo/không đổi checkpoint (tái lập, kiểm toán)."""
    goi_ghi = []

    def _gia(study, out_dir, *, repo_root=None, write=False):
        goi_ghi.append(write)
        return {"status": G10Q.STATUS_DRAFT, "automatic_criteria": [{"id": "G10-AUTO-01", "status": "PASS"}]}
    monkeypatch.setattr(G10Q, "evaluate_study", _gia)
    monkeypatch.setattr(sys, "argv", ["g10_quality_gate.py", "--study", STUDY, "--no-write"])
    G10Q.main()
    assert "CHỈ ĐỌC" in capsys.readouterr().out
    monkeypatch.setattr(sys, "argv", ["g10_quality_gate.py", "--study", STUDY])
    G10Q.main()
    assert goi_ghi == [False, True]


def test_luot_ghi_truoc_ky_cap_nhat_dung_co(goi):
    out, _ = goi
    r = _cham(out, write=True)
    cp = json.loads((out / G10Q.CHECKPOINT_JSON).read_text(encoding="utf-8"))
    assert r["status"] == G10Q.STATUS_READY
    assert cp["release_manifest"]["package_sha256"] == r["package_sha256"]
    assert cp["release_package_ready"] is True and cp["release_package_locked"] is False
    _sua_readiness(out, lambda d: d["privacy_and_permissions"].__setitem__("access_controls_confirmed", False))
    r = _cham(out, write=True)
    cp = json.loads((out / G10Q.CHECKPOINT_JSON).read_text(encoding="utf-8"))
    assert r["status"] == G10Q.STATUS_DRAFT
    assert cp["release_package_ready"] is False and cp["release_package_locked"] is False


# ================================================================================================================
# LÔ 2 — cổng con A12 (kiểm trích dẫn/rút bài, tools/run_g10_assemble.py) mà G10-AUTO-05 dựa vào
# ================================================================================================================
from datetime import datetime, timedelta, timezone  # noqa: E402

import check_citation_metadata as CCM  # noqa: E402
import check_citation_retraction as CCR  # noqa: E402

A12S = "SYNTH-G10-A12"
THAT = "hai-long-benh-nhan-C1a-BVQY175"  # chỉ dùng TÊN để thử nhánh đề tài thật — mọi tệp nằm trong tmp_path


@pytest.fixture
def a12(tmp_path, monkeypatch):
    """Thư mục đề tài tổng hợp + khoá ký GIẢ dưới pytest (EBM_GATE_KEY_PATH chỉ hiệu lực dưới pytest)."""
    khoa = tmp_path / "gate_approval_key"
    khoa.write_text("pytest-khoa-gia-khoa-he-g10", encoding="utf-8", newline="\n")
    monkeypatch.setenv("EBM_GATE_KEY_PATH", str(khoa))
    assert GC.signing_key_configured() is True
    out = tmp_path / "exports" / A12S
    out.mkdir(parents=True)
    return out


def _ghi(path: Path, text: str) -> None:
    path.write_text(text, encoding="utf-8", newline="\n")


def _bien_nhan(out: Path, study: str, pmids, *, all_clean=True, bam=None, chu_ky=None, luc=None) -> None:
    checked = sorted(pmids)
    h = CCR.pmids_hash(checked) if bam is None else bam
    t = (luc or datetime.now(timezone.utc)).isoformat()
    rc = {"study": study, "checked_at_utc": t, "pmids_checked": checked, "pmids_hash": h}
    if all_clean is not None:
        rc["all_clean"] = all_clean
    rc["receipt_signature"] = chu_ky if chu_ky is not None else GC.sign_approval("A12", study, h, t)
    _ghi(out / "A12_RETRACTION_RECEIPT.json", json.dumps(rc, ensure_ascii=False))


def _artifact(out: Path, study: str, pmids, *, xac_nhan=True, them="") -> None:
    dong = "\n".join(f"- PMID: {p}" for p in pmids)
    _ghi(out / f"A12_CITATION_VERIFICATION_{study}.md",
         dong + "\n" + them + ("KẾT QUẢ CỔNG A12: ĐÃ XÁC MINH TOÀN BỘ TRÍCH DẪN\n" if xac_nhan else ""))


def _metadata(out: Path, study: str, pmids, *, all_resolved=True, bam=None) -> None:
    checked = sorted(pmids)
    h = CCM.pmids_hash(checked) if bam is None else bam
    t = datetime.now(timezone.utc).isoformat()
    rc = {"study": study, "checked_at_utc": t, "pmids_checked": checked, "pmids_hash": h,
          "receipt_signature": GC.sign_approval(CCM.METADATA_GATE_ID, study, h, t)}
    if all_resolved is not None:
        rc["all_resolved"] = all_resolved
    _ghi(out / "A12_METADATA_RECEIPT.json", json.dumps(rc, ensure_ascii=False))


def _a12_sach(out: Path, study: str = A12S, pmids=("12345678",)) -> None:
    _artifact(out, study, pmids)
    _bien_nhan(out, study, pmids)


def test_a12_doi_chung_bien_nhan_ky_dung_la_dat(a12):
    _a12_sach(a12)
    assert G10A.citation_verification_ok(A12S, a12) == (True, "")


def test_a12_thieu_artifact_partial_hoac_chua_xac_nhan(a12):
    ok, ly_do = G10A.citation_verification_ok(A12S, a12)
    assert ok is False and "thiếu artifact A12" in ly_do
    _artifact(a12, A12S, ["12345678"], them="⚠ PARTIAL\n")
    _bien_nhan(a12, A12S, ["12345678"])
    assert G10A.citation_verification_ok(A12S, a12)[0] is False
    _artifact(a12, A12S, ["12345678"], xac_nhan=False)
    assert G10A.citation_verification_ok(A12S, a12)[0] is False


def test_a12_tu_khai_sach_ma_thieu_bien_nhan(a12):
    _artifact(a12, A12S, ["12345678"])
    ok, ly_do = G10A.citation_verification_ok(A12S, a12)
    assert ok is False and "THIẾU receipt" in ly_do


@pytest.mark.parametrize("all_clean", [None, False, "true"])
def test_a12_all_clean_phai_true_that(a12, all_clean):
    _artifact(a12, A12S, ["12345678"])
    _bien_nhan(a12, A12S, ["12345678"], all_clean=all_clean)
    assert G10A.citation_verification_ok(A12S, a12)[0] is False


def test_a12_bam_lech_dau_chu_ky_dung(a12):
    _artifact(a12, A12S, ["12345678"])
    _bien_nhan(a12, A12S, ["12345678"], bam="0" * 64)
    ok, ly_do = G10A.citation_verification_ok(A12S, a12)
    assert ok is False and "pmids_hash" in ly_do


def test_a12_chu_ky_sai(a12):
    _artifact(a12, A12S, ["12345678"])
    _bien_nhan(a12, A12S, ["12345678"], chu_ky="deadbeef")
    ok, ly_do = G10A.citation_verification_ok(A12S, a12)
    assert ok is False and "chữ ký" in ly_do


def test_a12_khong_khoa_de_tai_khong_synthetic_fail_closed(a12, monkeypatch, tmp_path):
    _a12_sach(a12)
    monkeypatch.setenv("EBM_GATE_KEY_PATH", str(tmp_path / "khong_ton_tai"))
    assert GC.signing_key_configured() is False
    ok, ly_do = G10A.citation_verification_ok(A12S, a12)
    assert ok is False and "fail-closed" in ly_do


def test_a12_artifact_nhac_pmid_chua_kiem(a12):
    _artifact(a12, A12S, ["12345678", "23456789"])
    _bien_nhan(a12, A12S, ["12345678"])
    ok, ly_do = G10A.citation_verification_ok(A12S, a12)
    assert ok is False and "23456789" in ly_do


def test_a12_de_cuong_g10_nhac_pmid_chua_kiem(a12):
    _a12_sach(a12)
    _ghi(a12 / f"DE_CUONG_THONG_NHAT_{A12S}.md", "Tài liệu tham khảo: PMID: 99999999\n")
    ok, ly_do = G10A.citation_verification_ok(A12S, a12)
    assert ok is False and "99999999" in ly_do
    assert G10A.citation_verification_ok(A12S, a12, kiem_ban_g10=False)[0] is True


def test_a12_tep_cua_goi_nhac_pmid_chua_kiem(a12):
    _a12_sach(a12)
    _ghi(a12 / f"G7_A8_MANUSCRIPT_{A12S}.md", "Kết quả … (PMID: 88888888)\n")
    ok, ly_do = G10A.citation_verification_ok(A12S, a12, cong="G10")
    assert ok is False and "88888888" in ly_do
    assert G10A.citation_verification_ok(A12S, a12, cong=None)[0] is True


def test_a12_dieu_kien_metadata(a12):
    _a12_sach(a12)
    _metadata(a12, A12S, ["12345678"], all_resolved=False)
    ok, ly_do = G10A.citation_verification_ok(A12S, a12)
    assert ok is False and "all_resolved" in ly_do


def test_a12_doi_khong_pmid_da_rut_la_chan(a12):
    doi = "10.1000/rut.2020.1"
    _artifact(a12, A12S, ["12345678"], them=f"- doi:{doi}\n")
    _bien_nhan(a12, A12S, ["12345678"])
    _ghi(a12 / f"KIEM_RUT_BAI_TRICH_DAN_{A12S}.json", json.dumps({
        "study": A12S, "checked_at": datetime.now(timezone.utc).isoformat(),
        "ket_qua": {f"doi:{doi}": {"status": "retracted"}}}))
    ok, ly_do = G10A.citation_verification_ok(A12S, a12)
    assert ok is False and "ĐÃ RÚT" in ly_do


def test_han_bien_nhan_rut_bai(a12):
    bay_gio = datetime(2026, 12, 8, tzinfo=timezone.utc)
    canh_bao, _ = G10A.han_bien_nhan_rut_bai(a12, bay_gio=bay_gio)
    assert canh_bao and "không đọc được" in canh_bao
    for tuoi, het in ((1, False), (29, False), (40, True), (-5, True)):
        _bien_nhan(a12, A12S, ["12345678"], luc=bay_gio - timedelta(days=tuoi))
        assert bool(G10A.han_bien_nhan_rut_bai(a12, bay_gio=bay_gio)[0]) is het, tuoi
    assert G10A.A12_RUT_BAI_HAN_NGAY == 30


def test_han_bien_nhan_thieu_mui_gio(a12):
    rc = {"checked_at_utc": datetime.now().replace(microsecond=0).isoformat()}  # không múi giờ
    _ghi(a12 / "A12_RETRACTION_RECEIPT.json", json.dumps(rc))
    canh_bao, _ = G10A.han_bien_nhan_rut_bai(a12)
    assert canh_bao and "múi giờ" in canh_bao


def test_metadata_de_tai_that_thieu_bien_nhan(tmp_path):
    ok, ly_do = G10A.metadata_verification_ok(THAT, tmp_path, {"12345678"})
    assert ok is False and "đề tài THẬT" in ly_do
    assert G10A.metadata_verification_ok(A12S, tmp_path, {"12345678"}) == (True, "")


@pytest.mark.parametrize("sua", [{"all_resolved": None}, {"bam": "0" * 64}])
def test_metadata_all_resolved_va_bam(a12, sua):
    _metadata(a12, A12S, ["12345678"], **sua)
    assert G10A.metadata_verification_ok(A12S, a12, {"12345678"})[0] is False


def test_metadata_pmid_bat_buoc_chua_phan_giai(a12):
    _metadata(a12, A12S, ["12345678"])
    assert G10A.metadata_verification_ok(A12S, a12, {"12345678"}) == (True, "")
    ok, ly_do = G10A.metadata_verification_ok(A12S, a12, {"12345678", "23456789"})
    assert ok is False and "23456789" in ly_do
