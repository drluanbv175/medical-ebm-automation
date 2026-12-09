"""Khoá hệ G5 (08/12/2026) — chốt nạp đòi IRB (G2) đã duyệt + test bắt các đột biến từng sống sót của bộ chấm G5.

Bác sĩ yêu cầu (nguyên văn 08/12/2026): «Hãy hoàn thiện cổng G5 sau đó khóa lại cho tôi». Khoá mức HỆ = mọi dòng quyết
định của cổng G5 có đột biến trong sổ `config/dot_bien_dinh_ky.json` và đột biến nào cũng bị một test bắt.

Phần A — lỗi thật tìm thấy khi rà: `import_real_dataset.import_dataset` chỉ chặn SAP (G4) chưa khoá; G4 khoá được khi
IRB chưa duyệt ⇒ dữ liệu thật được chép vào 02_raw_readonly trước phê duyệt đạo đức, trái NTC-G5-1. Nay chặn
`irb_chua_duyet` bằng đúng phép đo của bước khoá.

Ngoại tuyến, không gọi mạng. Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))

import import_real_dataset as RDI  # noqa: E402
from _chuoi_da_chot import danh_dau_de_tai_thu  # noqa: E402


def _csv(path: Path) -> Path:
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["record_id", "tuoi", "gioi"])
        w.writerow(["BN001", "54", "1"])
        w.writerow(["BN002", "61", "2"])
    return path


def _gia_lap_cong(monkeypatch, *, g2: bool, g4: bool) -> None:
    """G4 chấm SAP khoá = `g4`; G2 có chữ ký sổ cái + đạt hợp đồng = `g2` (không dựng chuỗi ký thật — kiểm CƠ CHẾ)."""
    monkeypatch.setattr(RDI.GC, "g4_quality_contract_satisfied", lambda *a, **k: g4)
    monkeypatch.setattr(RDI.GC, "ledger_approved", lambda gate, *a, **k: g2 if gate == "G2" else False)
    monkeypatch.setattr(RDI.GC, "g2_quality_contract_satisfied", lambda *a, **k: g2)


def test_nap_khi_sap_khoa_ma_irb_chua_duyet_bi_chan_khong_chep_ban_tho(tmp_path, monkeypatch):
    _gia_lap_cong(monkeypatch, g2=False, g4=True)
    m = RDI.import_dataset("G5-KH-IRB", _csv(tmp_path / "nguon.csv"), exports_root=tmp_path / "exports")
    assert m["status"] == RDI.BLOCKED_STATUS
    assert [i["type"] for i in m["pii_scan"]["issues"]] == ["irb_chua_duyet"], m["pii_scan"]["issues"]
    assert m["irb_da_duyet_luc_nap"] is False and m["sap_da_khoa_luc_nap"] is True
    assert m["raw_readonly_path"] is None
    assert not (tmp_path / "exports" / "G5-KH-IRB" / "02_raw_readonly").exists()


def test_nap_khi_irb_va_sap_deu_dat_thi_san_sang_va_chep_chi_doc(tmp_path, monkeypatch):
    _gia_lap_cong(monkeypatch, g2=True, g4=True)
    m = RDI.import_dataset("G5-KH-DU", _csv(tmp_path / "nguon.csv"), exports_root=tmp_path / "exports")
    assert m["status"] == RDI.READY_STATUS, m["pii_scan"]["issues"]
    assert m["irb_da_duyet_luc_nap"] is True
    assert m["raw_readonly_path"] and (tmp_path / "exports" / "G5-KH-DU" / m["raw_readonly_path"]).exists()


def test_chu_ky_g2_co_ma_hop_dong_g2_chua_dat_van_bi_chan(tmp_path, monkeypatch):
    """Chữ ký sổ cái thôi chưa đủ — gói G2 phải đạt hợp đồng chất lượng (cùng phép đo bước khoá)."""
    _gia_lap_cong(monkeypatch, g2=True, g4=True)
    monkeypatch.setattr(RDI.GC, "g2_quality_contract_satisfied", lambda *a, **k: False)
    m = RDI.import_dataset("G5-KH-HD", _csv(tmp_path / "nguon.csv"), exports_root=tmp_path / "exports")
    assert any(i["type"] == "irb_chua_duyet" for i in m["pii_scan"]["issues"])


def test_bo_do_g2_hong_thi_coi_la_chua_duyet(tmp_path, monkeypatch):
    _gia_lap_cong(monkeypatch, g2=True, g4=True)

    def _hong(*a, **k):
        raise RuntimeError("sổ cái hỏng")

    monkeypatch.setattr(RDI.GC, "ledger_approved", _hong)
    m = RDI.import_dataset("G5-KH-HONG", _csv(tmp_path / "nguon.csv"), exports_root=tmp_path / "exports")
    assert m["irb_da_duyet_luc_nap"] is False
    assert any(i["type"] == "irb_chua_duyet" for i in m["pii_scan"]["issues"])


def test_de_tai_tong_hop_duoc_mien_nhu_chot_sap(tmp_path, monkeypatch):
    _gia_lap_cong(monkeypatch, g2=False, g4=False)
    danh_dau_de_tai_thu(tmp_path / "exports", "G5-KH-TONG-HOP")
    m = RDI.import_dataset("G5-KH-TONG-HOP", _csv(tmp_path / "nguon.csv"), exports_root=tmp_path / "exports")
    assert m["status"] == RDI.READY_STATUS, m["pii_scan"]["issues"]


# ── Phần B — xanh giả ở bằng chứng/tiêu chí khi CHƯA có hồ sơ (thấy khi chấm sống BTM 08/12/2026) ─────────────────────
import g5_quality_gate as G5Q  # noqa: E402


def test_thieu_ho_so_van_hanh_thi_04b_khong_bao_da_khai(tmp_path):
    kq = G5Q.evaluate_operational_readiness(tmp_path / G5Q.OPERATIONAL_READINESS_JSON)
    assert kq["valid"] is False and kq["issues"] == ["missing_or_invalid_record"]
    assert kq["canh_bao"] and "sdv_chua_khai" in kq["canh_bao"][0], kq


def test_cham_de_tai_chua_co_ho_so_van_hanh_04b_la_review(tmp_path):
    out = tmp_path / "exports" / "G5-KH-04B"
    out.mkdir(parents=True)
    r = G5Q.evaluate_study("G5-KH-04B", out, repo_root=tmp_path, write=False)
    c = next(x for x in r["automatic_criteria"] if x["id"] == "G5-AUTO-04b")
    assert c["status"] == "REVIEW" and "đã khai" not in c["evidence"], c


def test_bang_chung_bam_khong_in_true_khi_hai_ve_deu_trong():
    assert G5Q._khop_bam(None, None) == "chưa có"
    assert G5Q._khop_bam("", None) == "chưa có"
    assert G5Q._khop_bam("ab12", "ab12") == "True"
    assert G5Q._khop_bam("ab12", None) == "False"
    assert G5Q._khop_bam(None, "ab12") == "False"
    assert G5Q._khop_bam("ab12", "cd34") == "False"


def test_bao_cao_de_tai_chua_co_du_lieu_khong_in_hash_match_true(tmp_path):
    out = tmp_path / "exports" / "G5-KH-BAM"
    out.mkdir(parents=True)
    r = G5Q.evaluate_study("G5-KH-BAM", out, repo_root=tmp_path, write=False)
    for ma in ("G5-AUTO-06", "G5-AUTO-07", "G5-AUTO-08", "G5-AUTO-09"):
        ev = next(x for x in r["automatic_criteria"] if x["id"] == ma)["evidence"]
        assert "=True" not in ev.replace("giai_quyet_khop=True", ""), (ma, ev)


# ── Phần C — test bắt đột biến từng SỐNG SÓT trên bộ chấm G5 (đo 08/12/2026, bộ thử 8 tệp test G5) ──
import copy  # noqa: E402
import json  # noqa: E402
from datetime import datetime, timedelta  # noqa: E402

import pytest  # noqa: E402


def _ops_hop_le() -> dict:
    hom_nay = datetime.now().date().isoformat()
    return {
        "schema_version": G5Q.OPERATIONAL_SCHEMA_VERSION,
        "status": "VERIFIED",
        "access_control_review": {"completed": True, "reviewed_at": hom_nay, "least_privilege_confirmed": True,
                                  "evidence_ref": "PYTEST-ACCESS-001"},
        "backup_restore_test": {"completed": True, "tested_at": hom_nay, "restore_verified": True,
                                "checksum_verified": True, "evidence_ref": "PYTEST-BACKUP-001"},
        "retention_plan": {"confirmed": True, "retention_rule": "Lưu 10 năm sau khi kết thúc đề tài tại kho khoa."},
        "protocol_deviations": {"reconciled": True, "open_count": 0, "log_ref": "PYTEST-DEVIATION-001"},
        "audit_trail_review": {"completed": True, "reviewed_at": hom_nay, "evidence_ref": "PYTEST-AUDIT-001"},
        "source_data_verification": {"method": "Kiểm ngẫu nhiên 10% hồ sơ", "fraction_or_n": "10%", "completed": True,
                                     "evidence_ref": "PYTEST-SDV-001"},
        "reviewer_role": "DATA_GOVERNANCE_QA_REVIEWER",
        "reviewer_ref": "PYTEST-G5-REVIEWER",
    }


def _ghi_ops(tmp_path: Path, payload: dict) -> dict:
    p = tmp_path / G5Q.OPERATIONAL_READINESS_JSON
    p.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8", newline="\n")
    return G5Q.evaluate_operational_readiness(p)


def test_ho_so_van_hanh_hop_le_la_valid_khong_canh_bao(tmp_path):
    kq = _ghi_ops(tmp_path, _ops_hop_le())
    assert kq["valid"] is True and kq["issues"] == [] and kq["canh_bao"] == [], kq


def _dat(d: dict, duong: str, gia_tri) -> dict:
    d = copy.deepcopy(d)
    *cha, la = duong.split(".")
    o = d
    for k in cha:
        o = o[k]
    o[la] = gia_tri
    return d


_NGAY_MAI = (datetime.now().date() + timedelta(days=2)).isoformat()


@pytest.mark.parametrize("duong, gia_tri, ma_loi", [
    ("status", "DRAFT", "status_not_verified"),
    ("access_control_review.least_privilege_confirmed", False, "access_control_not_verified"),
    ("backup_restore_test.checksum_verified", False, "backup_restore_not_verified"),
    ("retention_plan.retention_rule", "", "retention_plan_not_confirmed"),
    ("protocol_deviations.open_count", 2, "protocol_deviations_not_reconciled"),
    ("protocol_deviations.log_ref", "", "thieu_bang_chung:protocol_deviations.log_ref"),
    ("access_control_review.evidence_ref", "", "thieu_bang_chung:access_control_review.evidence_ref"),
    ("reviewer_role", "STATISTICIAN", "invalid_reviewer_role"),
    ("reviewer_ref", "", "missing_reviewer_ref"),
    ("access_control_review.reviewed_at", _NGAY_MAI, "future_reviewed_at"),
    ("backup_restore_test.tested_at", "khong-phai-ngay", "invalid_tested_at"),
    ("retention_plan.retention_rule", "[CẦN PI điền]", "retention_plan_not_confirmed"),
])
def test_moi_dieu_kien_ho_so_van_hanh_deu_chan(tmp_path, duong, gia_tri, ma_loi):
    kq = _ghi_ops(tmp_path, _dat(_ops_hop_le(), duong, gia_tri))
    assert kq["valid"] is False and ma_loi in kq["issues"], kq["issues"]


def test_ho_so_van_hanh_con_o_trong_la_loi(tmp_path):
    kq = _ghi_ops(tmp_path, _dat(_ops_hop_le(), "ghi_chu", "[CẦN quản trị dữ liệu bổ sung]"))
    assert "unresolved_placeholder" in kq["issues"], kq["issues"]


def test_sdv_chua_xong_thi_canh_bao_khai_khong_ap_dung_co_ly_do_thi_khong(tmp_path):
    kq = _ghi_ops(tmp_path, _dat(_ops_hop_le(), "source_data_verification.completed", False))
    assert kq["valid"] is True and kq["canh_bao"], kq
    kq2 = _ghi_ops(tmp_path, _dat(_ops_hop_le(), "source_data_verification",
                                   {"not_applicable_reason": "Người tham gia tự nhập e-CRF, không có bước chép tay"}))
    assert kq2["canh_bao"] == [], kq2


@pytest.mark.parametrize("guardrail, ky_vong", [
    ({"passed": True}, True), ({"passed": False}, False), ({"passed": "true"}, False),
    ("✅ PASS", True), ("⚠ 2 LỖI", False), ("PASS kèm LỖI R5", False), ("PASS (ERROR R2)", False),
    ("PASS nhưng FAIL R1", False), ("PASS sau BLOCK", False), ("", False), (None, False),
])
def test_guardrail_ok_doc_dung_moi_dang(guardrail, ky_vong):
    assert G5Q._guardrail_ok({"guardrail": guardrail}) is ky_vong


def test_auto00_guardrail_ban_thi_block_va_ca_cong_blocked(tmp_path):
    out = tmp_path / "exports" / "G5-KH-GR"
    out.mkdir(parents=True)
    (out / "G5_checkpoint.json").write_text(json.dumps({"guardrail": "⚠ 1 LỖI"}), encoding="utf-8", newline="\n")
    r = G5Q.evaluate_study("G5-KH-GR", out, repo_root=tmp_path, write=False)
    c = next(x for x in r["automatic_criteria"] if x["id"] == "G5-AUTO-00")
    assert c["status"] == "BLOCK" and r["status"] == G5Q.STATUS_BLOCKED, c


_COT_TU_DIEN = ["Variable / Field Name", "Form Name", "Field Type", "Field Label", "Identifier?", "Required Field?"]


def _tu_dien(tmp_path: Path, dong: list) -> dict:
    p = tmp_path / "tu_dien.csv"
    with p.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(_COT_TU_DIEN)
        w.writerows(dong)
    return G5Q._read_redcap_dictionary(p)


def test_truong_calc_bat_buoc_khong_thuoc_bien_bat_buoc_cua_du_lieu_khoa(tmp_path):
    kq = _tu_dien(tmp_path, [["record_id", "f", "text", "Mã", "", "y"], ["fib4", "f", "calc", "FIB-4", "", "y"]])
    assert kq["required_names"] == ["record_id"], kq


def test_dong_tu_dien_khong_ten_bien_la_loi(tmp_path):
    kq = _tu_dien(tmp_path, [["record_id", "f", "text", "Mã", "", "y"], ["", "f", "text", "Không tên", "", ""]])
    assert any(i.startswith("empty_variable_name_rows") for i in kq["issues"]), kq["issues"]


@pytest.mark.parametrize("ten", ["lien_he_phone", "nguoi_than_email", "noi_o_address", "bn_dob", "the_cccd",
                                 "so_cmnd_cu", "ho_chieu_passport", "bn_mrn", "us_ssn"])
def test_thanh_phan_dinh_danh_trong_ten_bien_la_pii(ten):
    """Luật THÀNH PHẦN của G5 bắt tên mà danh sách của bước nạp không bắt (đo 08/12: cả 9 thành phần)."""
    assert G5Q._la_ten_bien_dinh_danh(ten) is True


def test_ten_thuoc_khong_bi_coi_la_dinh_danh():
    assert G5Q._la_ten_bien_dinh_danh("drug_name") is False


def _qlog(tmp_path: Path, cot: list, dong: list) -> dict:
    p = tmp_path / "query_log.csv"
    with p.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(cot)
        w.writerows(dong)
    return G5Q._query_log_report(p)


def test_query_trang_thai_mo_hoac_la_thi_dem_la_mo(tmp_path):
    kq = _qlog(tmp_path, ["issue_type", "status"], [["range", "closed"], ["range", "open"], ["logic", "đang xem"]])
    assert kq["open"] == 2 and any(i.startswith("query_not_closed_rows") for i in kq["issues"]), kq


def test_query_log_thieu_cot_trang_thai_thi_moi_dong_la_mo(tmp_path):
    kq = _qlog(tmp_path, ["issue_type", "ghi_chu"], [["range", "ok"], ["logic", "ok"]])
    assert kq["open"] == 2 and kq["issues"] == ["missing_query_status_column"], kq


def test_duong_dan_ra_ngoai_thu_muc_de_tai_bi_tu_choi(tmp_path):
    base = tmp_path / "de_tai"
    base.mkdir()
    (tmp_path / "ngoai.csv").write_text("x", encoding="utf-8", newline="\n")
    assert G5Q._safe_child(base, "../ngoai.csv") is None
    assert G5Q._safe_child(base, str(tmp_path / "ngoai.csv")) is None
    assert G5Q._safe_child(base, "con/tep.csv") == (base / "con" / "tep.csv").resolve()


# ── Phần D — DMP và mốc ký sổ cái (đột biến G5M-DMP-NGUONG · G5M-DMP-KHONG-KHOI · G5M-SO-CAI-APPROVED sống sót) ──
def test_than_muc_dmp_qua_ngan_bi_coi_la_thieu_du_nguong_thi_khong():
    ngan = "## LƯU TRỮ\nCó ghi.\n## SAO LƯU\nSao lưu hằng ngày ra ổ mã hoá, kiểm khôi phục mỗi quý.\n"
    thieu = G5Q._dmp_noi_dung_thieu_duoi_nhan(ngan, ["LƯU TRỮ", "SAO LƯU"])
    assert thieu == ["LƯU TRỮ"], thieu
    # Đúng ngưỡng: 20 ký tự thật là đủ, 19 là thiếu.
    assert G5Q._dmp_noi_dung_thieu_duoi_nhan("## LƯU TRỮ\n" + "a" * 20 + "\n", ["LƯU TRỮ"]) == []
    assert G5Q._dmp_noi_dung_thieu_duoi_nhan("## LƯU TRỮ\n" + "a" * 19 + "\n", ["LƯU TRỮ"]) == ["LƯU TRỮ"]


def test_dmp_khong_co_muc_khoa_csdl_thi_chua_hoan_tat():
    dmp = "# KẾ HOẠCH QUẢN LÝ DỮ LIỆU\n**Trạng thái:** FINAL\n## LƯU TRỮ\nLưu 10 năm tại kho khoa.\n"
    ly_do = G5Q.dmp_chua_hoan_tat_khi_khoa(dmp)
    assert any("không có mục KHÓA CƠ SỞ DỮ LIỆU" in x for x in ly_do), ly_do


def test_moc_ky_so_cai_chi_tinh_lan_ky_approved(tmp_path):
    study = "G5-KH-MOC"
    art = tmp_path / "exports" / study / "G4_SAP.md"
    art.parent.mkdir(parents=True)
    art.write_text("SAP đã khoá", encoding="utf-8", newline="\n")
    bam = G5Q._sha256(art)
    so_cai = [
        {"gate_id": "G4", "decision": "REJECTED", "timestamp_utc": "2026-01-01T00:00:00+00:00", "evidence_hash": bam},
        {"gate_id": "G4", "decision": "APPROVED", "timestamp_utc": "2026-03-01T00:00:00+00:00", "evidence_hash": bam},
        {"gate_id": "G2", "decision": "APPROVED", "timestamp_utc": "2025-12-01T00:00:00+00:00", "evidence_hash": bam},
    ]
    (art.parent / "approval_ledger.json").write_text(json.dumps(so_cai), encoding="utf-8", newline="\n")
    som_nhat, hien_hanh = G5Q._moc_ky_so_cai(study, "G4", art, tmp_path)
    assert som_nhat == hien_hanh == datetime.fromisoformat("2026-03-01T00:00:00+00:00"), (som_nhat, hien_hanh)


def test_moc_ky_so_cai_tra_lan_ky_som_nhat_va_lan_ky_khop_bam_hien_tai(tmp_path):
    study = "G5-KH-MOC2"
    art = tmp_path / "exports" / study / "G4_SAP.md"
    art.parent.mkdir(parents=True)
    art.write_text("SAP v2", encoding="utf-8", newline="\n")
    so_cai = [
        {"gate_id": "G4", "decision": "APPROVED", "timestamp_utc": "2026-03-01T00:00:00+00:00", "evidence_hash": "cu"},
        {"gate_id": "G4", "decision": "APPROVED", "timestamp_utc": "2026-05-01T00:00:00+00:00",
         "evidence_hash": G5Q._sha256(art)},
    ]
    (art.parent / "approval_ledger.json").write_text(json.dumps(so_cai), encoding="utf-8", newline="\n")
    som_nhat, hien_hanh = G5Q._moc_ky_so_cai(study, "G4", art, tmp_path)
    assert som_nhat == datetime.fromisoformat("2026-03-01T00:00:00+00:00"), som_nhat
    assert hien_hanh == datetime.fromisoformat("2026-05-01T00:00:00+00:00"), hien_hanh


@pytest.fixture()
def _mui_gio_vn(monkeypatch):
    import time
    if not hasattr(time, "tzset"):
        pytest.skip("time.tzset chỉ có trên POSIX")
    monkeypatch.setenv("TZ", "Asia/Ho_Chi_Minh")
    time.tzset()
    yield
    monkeypatch.undo()
    time.tzset()


def test_moc_khong_mui_gio_la_gio_dia_phuong_cua_may_ghi(_mui_gio_vn):
    from datetime import timezone
    assert G5Q._moc_utc("2026-03-01T10:00:00") == datetime(2026, 3, 1, 3, 0, tzinfo=timezone.utc)
    assert G5Q._moc_utc("2026-03-01T10:00:00Z") == datetime(2026, 3, 1, 10, 0, tzinfo=timezone.utc)


def test_tu_dien_con_o_can_la_con_cho_trong(tmp_path):
    p = tmp_path / "tu_dien.csv"
    p.write_text("field_name,field_label\ntuoi,[CẦN PI điền nhãn]\n", encoding="utf-8", newline="\n")
    assert G5Q._contains_placeholder([p]) is True
    p.write_text("field_name,field_label\ntuoi,Tuổi (năm)\n", encoding="utf-8", newline="\n")
    assert G5Q._contains_placeholder([p]) is False
