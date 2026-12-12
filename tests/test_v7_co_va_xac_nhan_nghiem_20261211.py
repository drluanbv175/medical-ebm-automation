"""Cờ tính năng V7 và xác nhận khẳng định của policy engine — fail-closed (11/12/2026).

Lỗ hổng đã bịt: `merge_feature_flags` dùng `bool(v)` nên chuỗi "false"/"0" BẬT nhầm cờ rủi ro cao (v7_clinical_release,
v7_emr_write…), và P004/P006/P008 dùng truthiness nên chuỗi "false" được coi là đã duyệt/đã xác minh/đã khoá dữ liệu.
"""
from __future__ import annotations

import pytest

from app.core.feature_flags import (
    DEFAULT_FEATURE_FLAGS,
    HIGH_RISK_FEATURE_FLAGS,
    FeatureFlags,
    flag_value,
    high_risk_flags_enabled,
    merge_feature_flags,
)
from app.core.policy_engine import PolicyEngine

GIA_TRI_KHONG_PHAI_TRUE = ["false", "False", "0", "off", "no", "", "true", "1", 1, 2, [True], {"x": 1}, None, 0]


def _ma(context):
    return {v.code for v in PolicyEngine().evaluate(context).violations}


def test_moi_co_rui_ro_cao_tat_mac_dinh_va_co_trong_bo_mac_dinh():
    assert set(HIGH_RISK_FEATURE_FLAGS) <= set(DEFAULT_FEATURE_FLAGS)
    assert all(DEFAULT_FEATURE_FLAGS[k] is False for k in HIGH_RISK_FEATURE_FLAGS)
    assert high_risk_flags_enabled() == {}


@pytest.mark.parametrize("v", GIA_TRI_KHONG_PHAI_TRUE)
def test_chi_true_moi_bat_co(v):
    assert flag_value(v) is False
    assert merge_feature_flags({"v7_clinical_release": v})["v7_clinical_release"] is False
    ff = FeatureFlags({"v7_emr_write": v})
    assert ff.enabled("v7_emr_write") is False and ff.as_dict()["v7_emr_write"] is False


def test_true_van_bat_co_va_bao_ro():
    assert merge_feature_flags({"v7_clinical_release": True})["v7_clinical_release"] is True
    assert high_risk_flags_enabled({"v7_emr_write": True}) == {"v7_emr_write": True}


@pytest.mark.parametrize("v", ["true", "1", 1, "yes"])
def test_chuoi_khong_bat_duoc_clinical_release(v):
    ma = _ma({"action": "clinical_release", "physician_approved": True, "feature_flags": {"v7_clinical_release": v}})
    assert "EBM-V7-P007" in ma


@pytest.mark.parametrize("v", ["false", "0", 1, "yes"])
def test_chuoi_khong_phai_la_bac_si_da_duyet(v):
    ma = _ma({"action": "clinical_release", "physician_approved": v, "feature_flags": {"v7_clinical_release": True}})
    assert "EBM-V7-P006" in ma


@pytest.mark.parametrize("v", ["false", "0", 1])
def test_chuoi_khong_phai_la_trich_dan_da_xac_minh(v):
    assert "EBM-V7-P004" in _ma({"citation_required": True, "citation_verified": v})


@pytest.mark.parametrize("v", ["false", "0", 1])
def test_chuoi_khong_phai_la_du_lieu_da_khoa(v):
    assert "EBM-V7-P008" in _ma({"action": "research_official_analysis", "data_locked": v})


def test_hanh_dong_co_khoang_trang_van_bi_chan():
    assert {"EBM-V7-P006", "EBM-V7-P007"} <= _ma({"action": " Clinical_Release "})
    assert "EBM-V7-P012" in _ma({"lane": " Clinical", "red_flag_unresolved": True})


def test_dung_kieu_van_cho_qua():
    ok = PolicyEngine().evaluate({"action": "clinical_release", "physician_approved": True,
                                  "feature_flags": {"v7_clinical_release": True}})
    assert ok.allowed
    assert PolicyEngine().evaluate({"action": "research_official_analysis", "data_locked": True}).allowed
