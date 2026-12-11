"""P7 (verify_personal_production_hardening): cờ nguy hiểm phải đo trên GIÁ TRỊ thật, không dò chữ (11/12/2026).

Trước đây `_dangerous_feature_flags_disabled` tìm chuỗi ``"cờ": False`` trong mã nguồn và chỉ xét 5 cờ. Các ca dưới
đều qua kiểm tra cũ dù cờ rủi ro cao thực sự BẬT; nay mỗi ca phải bị bắt.
"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
MODULE_PATH = REPO / "tools" / "verify_personal_production_hardening.py"
FLAGS_PATH = REPO / "app" / "core" / "feature_flags.py"
NAM_CO_CU = {
    "v7_clinical_release",
    "v7_research_official_analysis",
    "v7_auto_apply_recommendations",
    "v7_emr_write",
    "v7_production_pathway",
}


def _load_module():
    spec = importlib.util.spec_from_file_location("verify_pph_co_nguy_hiem_20261211", MODULE_PATH)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def mod():
    return _load_module()


def _ghi(tmp_path: Path, noi_dung: str) -> Path:
    p = tmp_path / "feature_flags.py"
    p.write_text(noi_dung, encoding="utf-8", newline="\n")
    return p


def _goc() -> str:
    return FLAGS_PATH.read_text(encoding="utf-8")


def test_tep_that_dat_va_xet_du_bay_co_rui_ro_cao(mod) -> None:
    ok, bad = mod._dangerous_feature_flags_disabled()
    assert ok is True and bad == []
    # bản sao y hệt cũng đạt — hàm đo đúng tệp được chỉ
    ok2, bad2 = mod._dangerous_feature_flags_disabled(FLAGS_PATH)
    assert ok2 is True and bad2 == []


def test_gan_lai_cuoi_tep_bi_bat(mod, tmp_path: Path) -> None:
    p = _ghi(tmp_path, _goc() + '\nDEFAULT_FEATURE_FLAGS["v7_clinical_release"] = True\n')
    ok, bad = mod._dangerous_feature_flags_disabled(p)
    assert ok is False and "v7_clinical_release" in bad


def test_chu_thich_gia_khong_che_duoc_gia_tri_that(mod, tmp_path: Path) -> None:
    src = _goc().replace('"v7_emr_write": False,', '# "v7_emr_write": False,\n    "v7_emr_write": True,', 1)
    assert '"v7_emr_write": True' in src
    p = _ghi(tmp_path, src)
    ok, bad = mod._dangerous_feature_flags_disabled(p)
    assert ok is False and "v7_emr_write" in bad


@pytest.mark.parametrize("co", ["v7_patient_education_export", "v7_chatgpt_project_export"])
def test_co_rui_ro_cao_ngoai_nam_co_cu_cung_duoc_xet(mod, tmp_path: Path, co: str) -> None:
    assert co not in NAM_CO_CU
    src = _goc().replace(f'"{co}": False,', f'"{co}": True,', 1)
    assert f'"{co}": True' in src
    ok, bad = mod._dangerous_feature_flags_disabled(_ghi(tmp_path, src))
    assert ok is False and co in bad


def test_mac_dinh_la_chuoi_false_khong_duoc_coi_la_tat(mod, tmp_path: Path) -> None:
    src = _goc().replace('"v7_production_pathway": False,', '"v7_production_pathway": "False",', 1)
    ok, bad = mod._dangerous_feature_flags_disabled(_ghi(tmp_path, src))
    assert ok is False and "v7_production_pathway" in bad


def test_thieu_khoa_co_bi_bat(mod, tmp_path: Path) -> None:
    src = _goc().replace('    "v7_auto_apply_recommendations": False,\n', "", 1)
    assert '"v7_auto_apply_recommendations": False' not in src.split("HIGH_RISK_FEATURE_FLAGS")[0]
    ok, bad = mod._dangerous_feature_flags_disabled(_ghi(tmp_path, src))
    assert ok is False and "v7_auto_apply_recommendations" in bad


def test_ep_kieu_long_trong_merge_bi_bat(mod, tmp_path: Path) -> None:
    src = _goc().replace("    return value is True\n", "    return bool(value)\n", 1)
    assert "return bool(value)" in src
    ok, bad = mod._dangerous_feature_flags_disabled(_ghi(tmp_path, src))
    assert ok is False
    assert NAM_CO_CU <= set(bad)


def test_tep_hong_hoac_mat_la_fail_closed(mod, tmp_path: Path) -> None:
    ok, bad = mod._dangerous_feature_flags_disabled(_ghi(tmp_path, "def (:\n"))
    assert ok is False and set(bad) == NAM_CO_CU
    ok, bad = mod._dangerous_feature_flags_disabled(tmp_path / "khong_co.py")
    assert ok is False and set(bad) == NAM_CO_CU


def test_khong_de_lai_mo_dun_tam_trong_sys_modules(mod) -> None:
    mod._dangerous_feature_flags_disabled()
    assert "_verify_pph_feature_flags" not in sys.modules


def test_p7_bao_do_khi_co_bat(mod, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    p = _ghi(tmp_path, _goc() + '\nDEFAULT_FEATURE_FLAGS["v7_emr_write"] = True\n')
    goc_ham = mod._dangerous_feature_flags_disabled
    monkeypatch.setattr(mod, "_dangerous_feature_flags_disabled", lambda: goc_ham(p))
    check = mod.check_mode_separation()
    assert check.status != mod.PASS
    assert "dangerous_flags_disabled=false" in check.findings
    assert "dangerous_flag_not_disabled:v7_emr_write" in check.findings
