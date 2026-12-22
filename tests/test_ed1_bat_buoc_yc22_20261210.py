# -*- coding: utf-8 -*-
"""YC-22 — chữ ký ed1 BẮT BUỘC cho phê duyệt cổng của đề tài thật (10/12/2026).

Bác sĩ duyệt nguyên văn: «YC-22 duyệt A» (gói audit/GOI-QUYET-DINH-ED1-BAT-BUOC_20261210.md). Luật: đề tài thật
(study_kind ≠ synthetic_test) chỉ được tính phê duyệt khi bản ghi ký «ed1» (Ed25519, kiểm bằng khoá CÔNG); cờ
EBM_ED1_BAT_BUOC BẬT mặc định, tắt bằng EBM_ED1_BAT_BUOC=0. Ba trường hợp gói yêu cầu chốt:
  ① bản ghi v4 của đề tài thật ⇒ ĐỎ (ledger_approved False; approve_gate từ chối ghi, nói rõ vai thiếu khoá);
  ② đề tài giả lập (synthetic_test) ký v4 ⇒ XANH;
  ③ con dấu niêm phong v4:shared ⇒ XANH (luật không chạm con dấu).
Kèm đối chứng: bản ghi ed1 của đề tài thật ⇒ XANH; tắt cờ ⇒ bản ghi v4 lại được tính (chỉ luật mới tạo khác biệt).

Bộ test cũ chạy với cờ tắt (tests/conftest.py) vì fixture của chúng ký HMAC giả; tệp này tự xoá/đặt cờ trong từng test.
Khoá GIẢ trong tmp_path — không chạm ~/.ebm-secrets. Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
TOOLS_DIR = REPO_ROOT / "tools"
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import approve_gate as AG  # noqa: E402
import gate_contract as GC  # noqa: E402

from tests import canh_bi_mat_that as CBM  # noqa: E402

CO = "EBM_ED1_BAT_BUOC"
VAI = "IRB"
NHOM = GC.role_group_for(VAI)
TS = "2026-12-10T00:00:00+00:00"


@pytest.fixture()
def khoa(tmp_path, monkeypatch):
    """Thư mục khoá giả: khoá HMAC chung (cho con dấu) + chỗ để khoá vai HMAC/Ed25519 của từng test."""
    d = tmp_path / "keys"
    d.mkdir()
    monkeypatch.setenv("EBM_GATE_KEY_PATH", str(CBM.tao_khoa_gia(d)))
    monkeypatch.delenv(CO, raising=False)
    assert GC._ed_private_dir() == d
    return d


def _khoa_hmac_vai(d: Path) -> None:
    (d / f"gate_approval_key_{NHOM}").write_text("pytest-khoa-hmac-vai-yc22", encoding="utf-8", newline="\n")


def _khoa_ed1(d: Path, tmp_path: Path, monkeypatch) -> None:
    ed = pytest.importorskip("cryptography.hazmat.primitives.asymmetric.ed25519")
    ser = pytest.importorskip("cryptography.hazmat.primitives.serialization")
    priv = ed.Ed25519PrivateKey.generate()
    (d / f"gate_ed25519_{NHOM}.key").write_bytes(
        priv.private_bytes(ser.Encoding.PEM, ser.PrivateFormat.PKCS8, ser.NoEncryption()))
    pub = tmp_path / "pub"
    pub.mkdir()
    (pub / f"{NHOM}.pub").write_bytes(priv.public_key().public_bytes(ser.Encoding.PEM,
                                                                     ser.PublicFormat.SubjectPublicKeyInfo))
    monkeypatch.setattr(GC, "_ED_PUBLIC_DIR", pub)


def _so_cai(root: Path, study: str, *, gia_lap: bool = False) -> Path:
    """Sổ cái 1 bản ghi G2 APPROVED ký đúng như approve_gate ký (khoá đang có trên «máy» giả) + con dấu."""
    d = root / "exports" / study
    d.mkdir(parents=True)
    if gia_lap:
        (d / "study_meta.json").write_text(json.dumps({"study_kind": "synthetic_test"}), encoding="utf-8",
                                           newline="\n")
    artifact = d / f"G2_A3_ETHICS_PACKAGE_{study}.md"
    artifact.write_text("# Hồ sơ đạo đức\nnội dung\n", encoding="utf-8", newline="\n")
    ev = hashlib.sha256(artifact.read_bytes()).hexdigest()
    prev = GC.chain_prev_hash(None)
    sig = GC.sign_approval("G2", study, ev, TS, reviewer_role=VAI, reviewer_ref="IRB-01", decision="APPROVED",
                           is_synthetic=False, prev_hash=prev)
    rec = {"gate_id": "G2", "decision": "APPROVED", "is_synthetic": False, "reviewer_role": VAI,
           "reviewer_ref": "IRB-01", "evidence_hash": ev, "timestamp_utc": TS, "prev_hash": prev,
           "approver_signature": sig}
    (d / "approval_ledger.json").write_text(json.dumps([rec]), encoding="utf-8", newline="\n")
    assert GC.write_ledger_seal(study, [rec], repo_root=root)
    return artifact


def test_co_bat_mac_dinh_va_chi_tat_khi_khai_tuong_minh(monkeypatch):
    monkeypatch.delenv(CO, raising=False)
    assert GC.ed1_bat_buoc() is True
    for tat in ("0", "false", "tắt", " OFF "):
        monkeypatch.setenv(CO, tat)
        assert GC.ed1_bat_buoc() is False, tat
    for bat in ("1", "true", "co", ""):
        monkeypatch.setenv(CO, bat)
        assert GC.ed1_bat_buoc() is True, bat


def test_ly_do_theo_scheme_chu_ky(khoa, tmp_path):
    that = "de-tai-that-yc22"
    assert GC.ly_do_chua_ky_ed1({"approver_signature": "ed1:role:ab"}, that, tmp_path) is None
    v4 = GC.ly_do_chua_ky_ed1({"approver_signature": "v4:role:ab"}, that, tmp_path)
    # QĐ-6 (bác sĩ 21/12/2026 «Duyệt A — từ chối tắt»): thông điệp KHÔNG còn chỉ đường tắt bằng biến môi trường.
    assert v4 and "YC-22" in v4 and "ký v4" in v4 and "QĐ-6" in v4 and f"{CO}=0" not in v4
    assert "không có chữ ký hợp lệ" in GC.ly_do_chua_ky_ed1({"approver_signature": None}, that, tmp_path)


def test_de_tai_that_ban_ghi_v4_do_tat_co_thi_xanh(khoa, tmp_path, monkeypatch):
    _khoa_hmac_vai(khoa)
    study = "de-tai-that-v4-yc22"
    artifact = _so_cai(tmp_path, study)
    rec = json.loads((artifact.parent / "approval_ledger.json").read_text(encoding="utf-8"))[0]
    assert GC.signature_scheme(rec) == "v4"
    assert GC.ledger_approved("G2", study, artifact, repo_root=tmp_path) is False, "① v4 của đề tài thật phải ĐỎ"
    monkeypatch.setenv(CO, "0")
    assert GC.ledger_approved("G2", study, artifact, repo_root=tmp_path) is True, "đối chứng: chỉ luật YC-22 chặn"


def test_de_tai_gia_lap_ky_v4_van_xanh(khoa, tmp_path):
    _khoa_hmac_vai(khoa)
    study = "de-tai-gia-lap-v4-yc22"
    artifact = _so_cai(tmp_path, study, gia_lap=True)
    assert GC.ledger_approved("G2", study, artifact, repo_root=tmp_path) is True, "② giả lập giữ luật cũ"


def test_de_tai_that_ban_ghi_ed1_xanh(khoa, tmp_path, monkeypatch):
    _khoa_ed1(khoa, tmp_path, monkeypatch)
    study = "de-tai-that-ed1-yc22"
    artifact = _so_cai(tmp_path, study)
    rec = json.loads((artifact.parent / "approval_ledger.json").read_text(encoding="utf-8"))[0]
    assert GC.signature_scheme(rec) == "ed1"
    assert GC.ledger_approved("G2", study, artifact, repo_root=tmp_path) is True


def test_con_dau_v4_shared_khong_thuoc_luat(khoa, tmp_path, monkeypatch):
    _khoa_ed1(khoa, tmp_path, monkeypatch)
    study = "de-tai-that-con-dau-yc22"
    artifact = _so_cai(tmp_path, study)
    so = json.loads((artifact.parent / "approval_ledger.json").read_text(encoding="utf-8"))
    dau = json.loads(GC.ledger_seal_path(study, tmp_path).read_text(encoding="utf-8"))
    assert str(dau.get("seal_signature") or "").startswith("v4:shared:"), dau
    assert GC.verify_ledger_seal(study, so, repo_root=tmp_path) == (True, None), "③ con dấu v4:shared XANH"


def _chay_approve_gate(tmp_path, monkeypatch, study: str) -> int:
    fake_tools = tmp_path / "tools"
    fake_tools.mkdir(exist_ok=True)
    monkeypatch.setattr(AG, "__file__", str(fake_tools / "approve_gate.py"))
    monkeypatch.setattr(GC, "__file__", str(fake_tools / "gate_contract.py"))
    d = tmp_path / "exports" / study
    d.mkdir(parents=True, exist_ok=True)
    artifact = d / f"G2_A3_ETHICS_PACKAGE_{study}.md"
    artifact.write_text("# Hồ sơ đạo đức\nnội dung\n", encoding="utf-8", newline="\n")
    monkeypatch.setattr(sys, "argv", [
        "approve_gate.py", "--study", study, "--gate", "G2", "--artifact", str(artifact),
        "--reviewer-role", VAI, "--reviewer-ref", "IRB-01", "--decision", "REJECTED"])
    return AG.main()


def test_approve_gate_tu_choi_ghi_v4_cho_de_tai_that(khoa, tmp_path, monkeypatch, capsys):
    _khoa_hmac_vai(khoa)
    study = "de-tai-that-approve-yc22"
    assert _chay_approve_gate(tmp_path, monkeypatch, study) == 1
    out = capsys.readouterr().out
    assert "TỪ CHỐI ghi phê duyệt" in out and "YC-22" in out and f"Vai {VAI} (nhóm {NHOM})" in out
    assert not (tmp_path / "exports" / study / "approval_ledger.json").exists(), "không ghi gì vào sổ cái"


def test_approve_gate_ghi_v4_khi_tat_co_hoac_gia_lap(khoa, tmp_path, monkeypatch, capsys):
    _khoa_hmac_vai(khoa)
    monkeypatch.setenv(CO, "0")
    assert _chay_approve_gate(tmp_path, monkeypatch, "de-tai-that-tat-co-yc22") == 0
    monkeypatch.delenv(CO)
    gia_lap = "de-tai-gia-lap-approve-yc22"
    (tmp_path / "exports" / gia_lap).mkdir(parents=True)
    (tmp_path / "exports" / gia_lap / "study_meta.json").write_text(
        json.dumps({"study_kind": "synthetic_test"}), encoding="utf-8", newline="\n")
    assert _chay_approve_gate(tmp_path, monkeypatch, gia_lap) == 0
    rec = json.loads((tmp_path / "exports" / gia_lap / "approval_ledger.json").read_text(encoding="utf-8"))[-1]
    assert GC.signature_scheme(rec) == "v4"
    # 22/12/2026: công cụ nay báo đúng tên quyết định đã ghi («QUYẾT ĐỊNH TỪ CHỐI (REJECTED)»); lời máy KHÔNG chịu ghi
    # luôn mở bằng «✗ TỪ CHỐI» — phép thử bắt đúng lời đó và đòi cả hai lượt đều đã ghi thật.
    ra = capsys.readouterr().out
    assert "✗ TỪ CHỐI" not in ra
    assert ra.count("Đã ghi QUYẾT ĐỊNH TỪ CHỐI (REJECTED) cho G2") == 2


def test_approve_gate_ky_ed1_cho_de_tai_that(khoa, tmp_path, monkeypatch):
    _khoa_ed1(khoa, tmp_path, monkeypatch)
    study = "de-tai-that-ed1-approve-yc22"
    assert _chay_approve_gate(tmp_path, monkeypatch, study) == 0
    rec = json.loads((tmp_path / "exports" / study / "approval_ledger.json").read_text(encoding="utf-8"))[-1]
    assert GC.signature_scheme(rec) == "ed1"
