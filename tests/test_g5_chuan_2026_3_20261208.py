"""G5-2026.3 (08/12/2026) — bác sĩ duyệt nguyên văn «duyệt A» gói NTD-00 (audit/KHOA-CONG-G5_20261208.md, repo gốc).

NTC-G5-7 · G5-AUTO-15 — giữ mù: rà soát + khoá dữ liệu TRƯỚC khi gỡ mù, ghi mốc gỡ mù, SAP ký trước gỡ mù
(ICH E6(R3) Phụ lục 1 §4.1.1, §4.1.4; ICH E9 §5.1). Phân tích bị chặn khi đề tài có làm mù mà chưa ghi mốc gỡ mù.
NTC-G5-8 · G5-AUTO-16 — hệ thống thu thập dữ liệu được thẩm định TRƯỚC khi dùng (ICH E6(R3) Phụ lục 1 §4.3.4).

Mỗi test nhắm MỘT dòng quyết định (sổ đột biến G5M3-*). Fixture tổng hợp, không dữ liệu người bệnh.
Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import json
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))

import g5_quality_gate as G5Q  # noqa: E402
import gate_contract as GC  # noqa: E402
import run_g5_auto as G5A  # noqa: E402

HOM_NAY = date.today()
# Ngày TƯƠNG LAI cách 2 ngày, không phải «ngày mai»: hằng số tính lúc nạp module (thu thập test),
# còn cổng so với đồng hồ lúc CHẤM — lượt CI dài vắt qua nửa đêm UTC biến «ngày mai» thành
# «hôm nay» và test đỏ giả (CI #605, 11/12/2026). Đệm 2 ngày giữ đúng ý «tương lai bị từ chối».
NGAY_TUONG_LAI = (HOM_NAY + timedelta(days=2)).isoformat()
HOM_QUA = (HOM_NAY - timedelta(days=1)).isoformat()
LY_DO_DU = "Không dùng hệ máy tính — phiếu giấy"  # ≥ 20 ký tự
assert len(LY_DO_DU) >= G5Q.LY_DO_KHONG_AP_DUNG_TOI_THIEU


def _iso_utc(d: datetime) -> str:
    return d.astimezone(timezone.utc).isoformat()


# ── G5-AUTO-16 — thẩm định hệ thống thu thập ─────────────────────────────────────────────────────────────────────────

def _sv(**ghi_de) -> dict:
    sv = {"completed": True, "system": "REDCap", "version": "14.0", "validated_at": HOM_QUA, "evidence_ref": "CSV-01"}
    sv.update(ghi_de)
    return {"system_validation": sv}


def _cham16(payload, intake=None, co_du_lieu=False):
    return G5Q.tieu_chi_tham_dinh_he_thong(payload, intake or {}, co_du_lieu)


def test_a16_du_truong_chua_nap_la_pass():
    r = _cham16(_sv())
    assert r["id"] == "G5-AUTO-16" and r["status"] == "PASS", r


def test_a16_ly_do_khong_ap_dung_du_dai_la_pass_ngan_thi_khong():
    assert _cham16({"system_validation": {"not_applicable_reason": LY_DO_DU}})["status"] == "PASS"
    ngan = "x" * (G5Q.LY_DO_KHONG_AP_DUNG_TOI_THIEU - 1)
    assert _cham16({"system_validation": {"not_applicable_reason": ngan}})["status"] == "REVIEW"
    vua = "x" * G5Q.LY_DO_KHONG_AP_DUNG_TOI_THIEU
    assert _cham16({"system_validation": {"not_applicable_reason": vua}})["status"] == "PASS"


def test_a16_ly_do_la_o_khuon_khong_tinh():
    assert _cham16({"system_validation": {"not_applicable_reason": "[CẦN LÝ DO KHÔNG DÙNG HỆ MÁY TÍNH NÀO]"}}
                   )["status"] == "REVIEW"


@pytest.mark.parametrize("truong", ["system", "version", "evidence_ref"])
def test_a16_thieu_truong_review_khi_chua_nap_block_khi_da_nap(truong):
    assert _cham16(_sv(**{truong: ""}))["status"] == "REVIEW"
    assert _cham16(_sv(**{truong: ""}), co_du_lieu=True)["status"] == "BLOCK"


def test_a16_chua_hoan_tat_la_khong_dat():
    r = _cham16(_sv(completed=False))
    assert r["status"] == "REVIEW" and "completed=true" in r["evidence"]
    assert _cham16(_sv(completed="true"), co_du_lieu=True)["status"] == "BLOCK", "chuỗi «true» không phải True"


@pytest.mark.parametrize("ngay", ["", "[CẦN NGÀY]", "2026-13-40", NGAY_TUONG_LAI])
def test_a16_ngay_tham_dinh_sai_hoac_tuong_lai_la_khong_dat(ngay):
    assert _cham16(_sv(validated_at=ngay))["status"] == "REVIEW"


def test_a16_tham_dinh_sau_ngay_nap_la_block():
    nap = datetime.now(timezone.utc) - timedelta(days=3)
    r = _cham16(_sv(validated_at=HOM_QUA), {"imported_at_utc": _iso_utc(nap)}, co_du_lieu=True)
    assert r["status"] == "BLOCK" and "SAU lần nạp" in r["evidence"], r


def test_a16_tham_dinh_cung_ngay_nap_la_pass():
    nap = datetime.now(timezone.utc)
    r = _cham16(_sv(validated_at=nap.astimezone().date().isoformat()), {"imported_at_utc": _iso_utc(nap)},
                co_du_lieu=True)
    assert r["status"] == "PASS", r


def test_a16_moc_nap_doc_tu_imported_at_khi_thieu_utc():
    nap = datetime.now(timezone.utc) - timedelta(days=3)
    r = _cham16(_sv(validated_at=HOM_QUA), {"imported_at": _iso_utc(nap)}, co_du_lieu=True)
    assert r["status"] == "BLOCK", r


def test_a16_khong_doc_duoc_moc_nap_la_review():
    r = _cham16(_sv(), {"imported_at_utc": "khong-phai-ngay"}, co_du_lieu=True)
    assert r["status"] == "REVIEW" and "mốc nạp" in r["evidence"], r


# ── G5-AUTO-15 — giữ mù ─────────────────────────────────────────────────────────────────────────────────────────────

def _bl(**ghi_de) -> dict:
    bl = {"applicable": True, "blind_review_completed": True, "blind_review_at": HOM_QUA, "evidence_ref": "BR-01",
          "status_at_lock": "chua_go_mu", "unblinding_plan": "PI gỡ mù sau khoá G5", "unblinding_events": []}
    bl.update(ghi_de)
    return {"blinding": bl}


def _cham15(tmp_path, payload, *, thiet_ke="rct", lock=None, co_du_lieu=False, study="S-MU"):
    return G5Q.tieu_chi_giu_mu(study, tmp_path, thiet_ke, payload, lock or {}, co_du_lieu, tmp_path)


def _ghi_go_mu(out_dir: Path, moc: datetime | None, **ghi_de) -> None:
    rec = {"unblinded_at_utc": _iso_utc(moc) if moc else "", "authorised_by_role": "PI", "evidence_ref": "UB-01"}
    rec.update(ghi_de)
    (out_dir / G5Q.UNBLINDING_RECORD_JSON).write_text(json.dumps(rec, ensure_ascii=False), encoding="utf-8",
                                                      newline="\n")


@pytest.fixture()
def g4_ky(monkeypatch):
    """Giả lập mốc ký SAP (G4) sớm nhất trên sổ cái — chỉ trả mốc khi được hỏi ĐÚNG cổng G4."""
    moc = {"G4": datetime.now(timezone.utc) - timedelta(days=10)}

    def _gia(study, gate, artifact, repo_root):
        return (moc.get(gate), None)
    monkeypatch.setattr(G5Q, "_moc_ky_so_cai", _gia)
    return moc


def test_a15_thiet_ke_rct_thieu_applicable_la_review_block(tmp_path):
    assert _cham15(tmp_path, {})["status"] == "REVIEW"
    assert _cham15(tmp_path, {}, co_du_lieu=True)["status"] == "BLOCK"


def test_a15_rct_bo_trong_applicable_ma_co_ly_do_van_khong_dat(tmp_path):
    """RCT phải KHAI applicable (true/false); có sẵn lý do «không áp dụng» mà bỏ trống applicable không được coi là đã
    khai nhãn mở — tránh hồ sơ thiếu quyết định mù lọt qua bằng một câu lý do (đột biến G5M3-A15-RCT-PHAI-KHAI)."""
    payload = {"blinding": {"not_applicable_reason": "Nhãn mở — so sánh tư vấn với chăm sóc thường"}}
    r = _cham15(tmp_path, payload)
    assert r["status"] == "REVIEW" and "chưa khai blinding.applicable" in r["evidence"], r
    assert _cham15(tmp_path, payload, co_du_lieu=True)["status"] == "BLOCK"


def test_a15_applicable_la_o_khuon_khong_bao_gio_pass(tmp_path):
    payload = {"blinding": {"applicable": "[CẦN true/false — RCT bắt buộc khai]"}}
    assert _cham15(tmp_path, payload, thiet_ke="")["status"] == "REVIEW"
    assert _cham15(tmp_path, payload, thiet_ke="cohort", co_du_lieu=True)["status"] == "BLOCK"


def test_a15_rct_khai_khong_lam_mu_can_ly_do(tmp_path):
    assert _cham15(tmp_path, {"blinding": {"applicable": False}})["status"] == "REVIEW"
    ngan = {"blinding": {"applicable": False, "not_applicable_reason": "x" * 19}}
    assert _cham15(tmp_path, ngan, co_du_lieu=True)["status"] == "BLOCK"
    du = {"blinding": {"applicable": False, "not_applicable_reason": "Nhãn mở — so sánh tư vấn với chăm sóc thường"}}
    r = _cham15(tmp_path, du)
    assert r["status"] == "PASS" and "Nhãn mở" in r["evidence"], r


def test_a15_thiet_ke_khong_phan_bo_khong_khai_la_khong_ap_dung(tmp_path):
    r = _cham15(tmp_path, {}, thiet_ke="cross_sectional", co_du_lieu=True)
    assert r["status"] == "PASS" and "cross_sectional" in r["evidence"], r


def test_a15_day_du_chua_khoa_chua_go_mu_la_pass(tmp_path):
    r = _cham15(tmp_path, _bl())
    assert r["status"] == "PASS" and "chưa gỡ mù" in r["evidence"], r


@pytest.mark.parametrize(("ghi_de", "chu"), [
    ({"blind_review_completed": False}, "blind_review_completed"),
    ({"blind_review_completed": "true"}, "blind_review_completed"),
    ({"blind_review_at": ""}, "blind_review_at"),
    ({"blind_review_at": NGAY_TUONG_LAI}, "blind_review_at"),
    ({"evidence_ref": "[CẦN MÃ]"}, "evidence_ref"),
    ({"unblinding_plan": ""}, "unblinding_plan"),
    ({"status_at_lock": ""}, "status_at_lock"),
    ({"unblinding_events": "không"}, "unblinding_events"),
    ({"unblinding_events": [{"at": HOM_QUA, "reason": "SAE cần biết nhóm"}]}, "khẩn cấp #1"),
    ({"unblinding_events": [{"at": "", "reason": "SAE", "evidence_ref": "EV-1"}]}, "khẩn cấp #1"),
    ({"unblinding_events": [{"at": HOM_QUA, "reason": "", "evidence_ref": "EV-1"}]}, "khẩn cấp #1"),
    ({"unblinding_events": ["chuỗi"]}, "khẩn cấp #1"),
])
def test_a15_thieu_tung_truong_la_review_block(tmp_path, ghi_de, chu):
    r = _cham15(tmp_path, _bl(**ghi_de))
    assert r["status"] == "REVIEW" and chu in r["evidence"], r
    assert _cham15(tmp_path, _bl(**ghi_de), co_du_lieu=True)["status"] == "BLOCK"


def test_a15_su_kien_khan_cap_ghi_du_va_none_la_hop_le(tmp_path):
    ev = [{"at": HOM_QUA, "reason": "SAE cần biết nhóm", "evidence_ref": "EV-1"}]
    r = _cham15(tmp_path, _bl(unblinding_events=ev))
    assert r["status"] == "PASS" and "1 lần gỡ mù" in r["evidence"], r
    assert _cham15(tmp_path, _bl(unblinding_events=None))["status"] == "PASS"


def test_a15_khoa_khi_da_go_mu_la_block_ca_khi_chua_co_du_lieu(tmp_path):
    r = _cham15(tmp_path, _bl(status_at_lock="da_go_mu"))
    assert r["status"] == "BLOCK" and "da_go_mu" in r["evidence"], r


def test_a15_ra_soat_mu_sau_ngay_khoa_la_block(tmp_path):
    khoa = datetime.now(timezone.utc) - timedelta(days=5)
    r = _cham15(tmp_path, _bl(blind_review_at=HOM_QUA), lock={"locked_at": _iso_utc(khoa)})
    assert r["status"] == "BLOCK" and "SAU khi khoá" in r["evidence"], r
    ra_dung = (khoa.astimezone().date()).isoformat()
    assert _cham15(tmp_path, _bl(blind_review_at=ra_dung), lock={"locked_at": _iso_utc(khoa)})["status"] == "PASS"


def test_a15_go_mu_khi_chua_khoa_la_block(tmp_path, g4_ky):
    _ghi_go_mu(tmp_path, datetime.now(timezone.utc))
    r = _cham15(tmp_path, _bl())
    assert r["status"] == "BLOCK" and "CHƯA khoá" in r["evidence"], r


def test_a15_go_mu_khong_sau_moc_khoa_la_block(tmp_path, g4_ky):
    khoa = datetime.now(timezone.utc) - timedelta(days=2)
    lock = {"locked_at": _iso_utc(khoa)}
    _ghi_go_mu(tmp_path, khoa)  # trùng mốc khoá — không «sau»
    r = _cham15(tmp_path, _bl(blind_review_at=(HOM_NAY - timedelta(days=3)).isoformat()), lock=lock)
    assert r["status"] == "BLOCK" and "KHÔNG sau mốc khoá" in r["evidence"], r
    _ghi_go_mu(tmp_path, khoa - timedelta(hours=1))
    assert _cham15(tmp_path, _bl(blind_review_at=(HOM_NAY - timedelta(days=3)).isoformat()), lock=lock
                   )["status"] == "BLOCK"


def test_a15_go_mu_sau_khoa_va_sau_ky_sap_la_pass(tmp_path, g4_ky):
    khoa = datetime.now(timezone.utc) - timedelta(days=2)
    _ghi_go_mu(tmp_path, khoa + timedelta(hours=1))
    r = _cham15(tmp_path, _bl(blind_review_at=(HOM_NAY - timedelta(days=3)).isoformat()),
                lock={"locked_at": _iso_utc(khoa)}, co_du_lieu=True)
    assert r["status"] == "PASS" and "gỡ mù 20" in r["evidence"], r


def test_a15_sap_ky_sau_go_mu_hoac_chua_ky_la_block(tmp_path, g4_ky):
    khoa = datetime.now(timezone.utc) - timedelta(days=2)
    moc_go = khoa + timedelta(hours=1)
    _ghi_go_mu(tmp_path, moc_go)
    bl = _bl(blind_review_at=(HOM_NAY - timedelta(days=3)).isoformat())
    g4_ky["G4"] = moc_go + timedelta(minutes=5)
    r = _cham15(tmp_path, bl, lock={"locked_at": _iso_utc(khoa)})
    assert r["status"] == "BLOCK" and "SAP (G4)" in r["evidence"], r
    g4_ky["G4"] = moc_go  # cùng mốc — không «trước»
    assert _cham15(tmp_path, bl, lock={"locked_at": _iso_utc(khoa)})["status"] == "BLOCK"
    g4_ky.pop("G4")
    assert _cham15(tmp_path, bl, lock={"locked_at": _iso_utc(khoa)})["status"] == "BLOCK"


def test_a15_ban_ghi_go_mu_thieu_truong_la_khong_dat(tmp_path, g4_ky):
    khoa = datetime.now(timezone.utc) - timedelta(days=2)
    bl = _bl(blind_review_at=(HOM_NAY - timedelta(days=3)).isoformat())
    _ghi_go_mu(tmp_path, khoa + timedelta(hours=1), evidence_ref="")
    r = _cham15(tmp_path, bl, lock={"locked_at": _iso_utc(khoa)})
    assert r["status"] == "REVIEW" and "thiếu evidence_ref" in r["evidence"], r
    _ghi_go_mu(tmp_path, khoa + timedelta(hours=1), authorised_by_role="[CẦN VAI]")
    assert "thiếu authorised_by_role" in _cham15(tmp_path, bl, lock={"locked_at": _iso_utc(khoa)})["evidence"]
    _ghi_go_mu(tmp_path, None)
    r = _cham15(tmp_path, bl, lock={"locked_at": _iso_utc(khoa)}, co_du_lieu=True)
    assert r["status"] == "BLOCK" and "không đọc được" in r["evidence"], r


def test_doc_ban_ghi_go_mu_vang_tep(tmp_path):
    assert G5Q.doc_ban_ghi_go_mu(tmp_path) == {"co": False, "moc": None, "loi": []}


# ── go_mu_chua_ghi + chốt phân tích dùng chung ──────────────────────────────────────────────────────────────────────

def _de_tai(tmp_path: Path, study: str, blinding) -> Path:
    out = tmp_path / "exports" / study
    out.mkdir(parents=True)
    if blinding is not None:
        (out / G5Q.OPERATIONAL_READINESS_JSON).write_text(json.dumps({"blinding": blinding}), encoding="utf-8",
                                                          newline="\n")
    return out


@pytest.mark.parametrize("blinding", [None, {"applicable": False}, {"applicable": "true"}, {}])
def test_go_mu_chua_ghi_khong_lam_mu_thi_khong_chan(tmp_path, blinding):
    _de_tai(tmp_path, "S1", blinding)
    assert G5Q.go_mu_chua_ghi("S1", repo_root=tmp_path) is None


def test_go_mu_chua_ghi_co_lam_mu_chua_ghi_thi_chan(tmp_path):
    out = _de_tai(tmp_path, "S2", {"applicable": True})
    ly_do = G5Q.go_mu_chua_ghi("S2", repo_root=tmp_path)
    assert ly_do and ly_do.startswith("go_mu_chua_ghi:"), ly_do
    _ghi_go_mu(out, datetime.now(timezone.utc), evidence_ref="")
    assert G5Q.go_mu_chua_ghi("S2", repo_root=tmp_path), "bản ghi thiếu trường vẫn chặn"
    _ghi_go_mu(out, datetime.now(timezone.utc))
    assert G5Q.go_mu_chua_ghi("S2", repo_root=tmp_path) is None


def test_chot_phan_tich_dung_chung_chan_khi_chua_ghi_go_mu(tmp_path):
    out = _de_tai(tmp_path, "S3", {"applicable": True})
    chan, _ = GC.locked_analysis_dataset_blockers("S3", str(out / "khong_co.csv"), repo_root=tmp_path)
    assert any(str(x).startswith("go_mu_chua_ghi:") for x in chan), chan
    _ghi_go_mu(out, datetime.now(timezone.utc))
    chan, _ = GC.locked_analysis_dataset_blockers("S3", str(out / "khong_co.csv"), repo_root=tmp_path)
    assert not any("go_mu" in str(x) for x in chan), chan


def test_chot_phan_tich_khong_nap_duoc_bo_cham_g5_thi_chan(tmp_path, monkeypatch):
    import builtins
    nap_goc = builtins.__import__

    def _nap(name, *a, **k):
        if name == "g5_quality_gate":
            raise ImportError("giả lập")
        return nap_goc(name, *a, **k)
    monkeypatch.setattr(builtins, "__import__", _nap)
    _de_tai(tmp_path, "S4", None)
    chan, _ = GC.locked_analysis_dataset_blockers("S4", "", repo_root=tmp_path)
    assert any(str(x).startswith("go_mu_khong_do_duoc") for x in chan), chan


# ── khuôn hồ sơ vận hành 2026.3 (run_g5_auto) ───────────────────────────────────────────────────────────────────────

def test_khuon_thiet_ke_khong_phan_bo_ghi_san_khong_ap_dung():
    m = G5A._muc_van_hanh_2026_3("cross_sectional")
    assert m["blinding"]["applicable"] is False
    assert G5Q._ly_do_khong_ap_dung(m["blinding"]["not_applicable_reason"])
    assert m["system_validation"]["completed"] is False


@pytest.mark.parametrize("thiet_ke", ["rct", "RCT", "", "  "])
def test_khuon_rct_hoac_chua_ro_de_o_trong_fail_closed(thiet_ke, tmp_path):
    m = G5A._muc_van_hanh_2026_3(thiet_ke)
    assert not isinstance(m["blinding"]["applicable"], bool)
    assert m["blinding"]["status_at_lock"] == "chua_go_mu"
    assert _cham15(tmp_path, {"blinding": m["blinding"]}, thiet_ke=thiet_ke.strip().lower())["status"] == "REVIEW"
    assert _cham16({"system_validation": m["system_validation"]})["status"] == "REVIEW"


def test_khuon_nang_2026_2_len_2026_3_giu_gia_tri_chi_them_muc(tmp_path):
    cu = {"schema_version": "G5-OPS-2026.2", "status": "VERIFIED", "access_control_review": {"completed": True},
          "audit_trail_review": {"completed": True, "evidence_ref": "AT-1"},
          "system_validation": {"completed": True, "system": "REDCap", "evidence_ref": "GIU"}}
    (tmp_path / G5Q.OPERATIONAL_READINESS_JSON).write_text(json.dumps(cu), encoding="utf-8", newline="\n")
    nang = json.loads(G5A.write_operational_readiness_template(tmp_path, "cross_sectional").read_text(encoding="utf-8"))
    assert nang["schema_version"] == G5Q.OPERATIONAL_SCHEMA_VERSION == "G5-OPS-2026.3"
    assert nang["audit_trail_review"] == cu["audit_trail_review"]
    assert nang["system_validation"] == cu["system_validation"], "mục người đã điền không bị khuôn đè"
    assert nang["blinding"]["applicable"] is False, "mục thiếu được thêm theo thiết kế"


def test_khuon_moi_mang_thiet_ke_vao_muc_giu_mu(tmp_path):
    moi = json.loads(G5A.write_operational_readiness_template(tmp_path, "cohort").read_text(encoding="utf-8"))
    assert moi["schema_version"] == G5Q.OPERATIONAL_SCHEMA_VERSION
    assert moi["blinding"]["applicable"] is False and "cohort" in moi["blinding"]["not_applicable_reason"]


# ── bộ chấm phát cả hai tiêu chí, theo mã thiết kế thật của đề tài ─────────────────────────────────────────────────

def test_evaluate_study_phat_auto15_auto16_theo_thiet_ke(tmp_path):
    out = tmp_path / "exports" / "S-RCT"
    out.mkdir(parents=True)
    # mã thiết kế đọc ĐÚNG chỗ resolve_design_code đọc: G1 design.internal_code (suy luận) / G2 design_code (ghim)
    (out / "G1_checkpoint.json").write_text(json.dumps({"design": {"internal_code": "rct"}}), encoding="utf-8",
                                            newline="\n")
    r = G5Q.evaluate_study("S-RCT", out, repo_root=tmp_path, write=False)
    tc = {c["id"]: c for c in r["automatic_criteria"]}
    assert tc["G5-AUTO-15"]["status"] == "REVIEW" and "rct" in tc["G5-AUTO-15"]["evidence"]
    assert tc["G5-AUTO-16"]["status"] == "REVIEW"
    (out / "G2_checkpoint.json").write_text(json.dumps({"design_code": "cross_sectional"}), encoding="utf-8",
                                            newline="\n")
    r = G5Q.evaluate_study("S-RCT", out, repo_root=tmp_path, write=False)
    tc = {c["id"]: c for c in r["automatic_criteria"]}
    assert tc["G5-AUTO-15"]["status"] == "PASS"


def test_phien_ban_hop_dong_va_ho_so():
    assert G5Q.QUALITY_CONTRACT_VERSION == "G5-2026.3"
    assert G5Q.OPERATIONAL_SCHEMA_VERSION == "G5-OPS-2026.3"
    assert G5Q.THIET_KE_PHAN_BO == frozenset({"rct"})
    assert any("ICH E9" in str(x) for x in G5Q.STANDARDS_BASIS)
