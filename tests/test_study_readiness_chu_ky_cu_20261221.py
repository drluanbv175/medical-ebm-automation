# -*- coding: utf-8 -*-
"""F6 (đánh giá khoá cổng 21/12/2026) — study_readiness hiện «⌛ CÓ CHỮ KÝ CŨ — gắn bản đã thay» thay vì «📝 CHƯA AI
KÝ» khi bản ghi có thẩm quyền mới nhất của cổng là APPROVED nhưng không khớp tệp hiện có (chữ ký «ngủ»: khôi phục đúng
byte cũ thì sống lại). Mọi luồng ký chạy với khoá giả tạm của conftest. Không PII."""
from __future__ import annotations

import os
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
for _p in (str(REPO_ROOT / "tools"), str(REPO_ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import cong_song as CS  # noqa: E402
import g4_quality_gate as G4Q  # noqa: E402
import study_readiness as SR  # noqa: E402

from tests.g5_test_helpers import append_signed_approval  # noqa: E402
from tests.test_g10_hoan_thien_20261005 import _de_tai_truoc_irb  # noqa: E402


def _dong(rows, gate: str) -> str:
    return next(state for g, _nhan, state in rows if g == gate)


def _ky_g4(tmp_path, monkeypatch):
    study, out, goc = _de_tai_truoc_irb(tmp_path, monkeypatch)
    khoa_vai = Path(os.environ["EBM_GATE_KEY_PATH"])
    khoa_vai.with_name(khoa_vai.name + "_STATISTICIAN").write_text("pytest-g4-statistician-role-key", encoding="utf-8",
                                                                    newline="\n")
    sap = out / G4Q.sap_artifact_name(study)
    append_signed_approval(study, sap, "G4", "METHODS_STATISTICS_REVIEWER", repo_root=goc)
    CS.xoa_dem()
    return study, out, sap


def test_chu_ky_gan_ban_da_thay_hien_dong_ho_cat_khong_phai_chua_ai_ky(tmp_path, monkeypatch, capsys):
    study, out, sap = _ky_g4(tmp_path, monkeypatch)
    assert _dong(SR._gate_state(study, out), "G4").startswith("🔒 ĐÃ KHOÁ")
    goc_byte = sap.read_bytes()
    sap.write_bytes(goc_byte + "\n<!-- sửa sau khi ký -->\n".encode("utf-8"))
    CS.xoa_dem()
    dong = _dong(SR._gate_state(study, out), "G4")
    assert dong.startswith("⌛ CÓ CHỮ KÝ CŨ — gắn bản đã thay"), dong
    assert "vai STATISTICIAN" in dong or "vai METHODS_STATISTICS_REVIEWER" in dong, dong
    monkeypatch.setattr(SR, "_study_dir", lambda _s: out)
    SR.report(study)
    ra = capsys.readouterr().out
    assert "chữ ký thật: 0/6" in ra and "⌛ Có chữ ký CŨ gắn bản đã thay: G4" in ra, ra
    # khôi phục ĐÚNG byte đã ký ⇒ chữ ký sống lại (đó là lý do không được gọi là «chưa ai ký»)
    sap.write_bytes(goc_byte)
    CS.xoa_dem()
    assert _dong(SR._gate_state(study, out), "G4").startswith("🔒 ĐÃ KHOÁ")


def test_chua_co_so_cai_van_la_chua_ai_ky(tmp_path, monkeypatch):
    study, out, _goc = _de_tai_truoc_irb(tmp_path, monkeypatch)
    CS.xoa_dem()
    assert _dong(SR._gate_state(study, out), "G4").startswith("📝 CHƯA AI KÝ")


def test_ban_ghi_moi_nhat_la_thu_hoi_hoac_bat_thuong_thi_khong_bao_chu_ky_cu(tmp_path, monkeypatch):
    study, out, sap = _ky_g4(tmp_path, monkeypatch)
    # băm khớp tệp hiện có ⇒ không phải chữ ký cũ (hợp đồng của hàm, độc lập với nhánh 🔒 ở _trang_thai_cong)
    assert SR._chu_ky_cu("G4", study, out, [sap]) is None
    sap.write_text(sap.read_text(encoding="utf-8") + "\nđổi\n", encoding="utf-8", newline="\n")
    arts = [sap]
    assert SR._chu_ky_cu("G4", study, out, arts) is not None
    monkeypatch.setattr(SR.GC, "_latest_authoritative_record", lambda *a, **k: {"decision": "REJECTED"})
    assert SR._chu_ky_cu("G4", study, out, arts) is None
    monkeypatch.setattr(SR.GC, "_latest_authoritative_record", lambda *a, **k: None)
    assert SR._chu_ky_cu("G4", study, out, arts) is None

    def _no(*_a, **_k):
        raise RuntimeError("khoá không đọc được")

    monkeypatch.setattr(SR.GC, "_latest_authoritative_record", _no)
    assert SR._chu_ky_cu("G4", study, out, arts) is None


def test_so_cai_hong_thi_khong_bao_chu_ky_cu(tmp_path):
    d = tmp_path / "exports" / "PYTEST-SRCK"
    d.mkdir(parents=True)
    (d / "approval_ledger.json").write_text("{không phải json", encoding="utf-8", newline="\n")
    assert SR._chu_ky_cu("G4", "PYTEST-SRCK", d, []) is None
    (d / "approval_ledger.json").write_text("{}", encoding="utf-8", newline="\n")
    assert SR._chu_ky_cu("G4", "PYTEST-SRCK", d, []) is None


def test_tep_sao_luu_mang_byte_ky_khong_tinh_la_da_ky_va_duoc_neu_ten(tmp_path, monkeypatch):
    """Đo 21/12/2026 (C1a): «G4_A5_SAP_FINAL_<mã>.md.bak-20261122-161314» mang byte ký 18/11 ⇒ G4 từng hiện «CÓ CHỮ KÝ»
    chỉ nhờ tệp sao lưu. Cổng thật chỉ đọc tệp chuẩn ⇒ sao lưu không phải artifact; nhưng phải NÊU TÊN nó vì chép đè
    lên tệp chuẩn là chữ ký sống lại."""
    study, out, sap = _ky_g4(tmp_path, monkeypatch)
    sao_luu = sap.with_name(sap.name + ".bak-20261122-161314")
    sao_luu.write_bytes(sap.read_bytes())
    sap.write_bytes(sap.read_bytes() + "\n<!-- sửa sau khi ký -->\n".encode("utf-8"))
    CS.xoa_dem()
    dong = _dong(SR._gate_state(study, out), "G4")
    assert dong.startswith("⌛ CÓ CHỮ KÝ CŨ"), dong
    assert f"tệp sao lưu {sao_luu.name} mang ĐÚNG byte đã ký" in dong, dong
    assert SR._la_sao_luu(sao_luu) and SR._la_sao_luu(Path("G4_x.md.orig")) and SR._la_sao_luu(Path("G4_x.md~"))
    assert not SR._la_sao_luu(sap) and not SR._la_sao_luu(Path("G4_baker_scale.md"))
