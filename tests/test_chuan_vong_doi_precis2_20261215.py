"""PRECIS-2 (Loudon 2015, BMJ 350:h2147, PMID 25956159) thi hành ở G1 khi thử nghiệm khai yếu tố pragmatic (15/12/2026).

Trước đó sổ phạm vi đo PRECIS-2 «CHUA_CO»: Annex 2 chỉ đòi mô tả hoạt động chăm sóc thường quy; nhãn «pragmatic» không
kèm thang chín miền thì không ai kiểm được thiết kế khớp mục đích ở miền nào.
"""

from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

GOC = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(GOC / "tools"))

import annex2_quality_gate as A2X  # noqa: E402
import g1_quality_gate as G1Q  # noqa: E402

_MIEN = ("eligibility", "recruitment", "setting", "organisation", "flexibility_delivery", "flexibility_adherence",
         "follow_up", "primary_outcome", "primary_analysis")


def _meta(precis2=None, methods=("pragmatic",)):
    cfg = {"applicable": True, "methodologies": list(methods),
           "fit_for_purpose_justification": "Can thiệp triển khai trong phòng khám ngoại trú thường quy",
           "participant_burden_and_access": "Không thêm lượt khám ngoài lịch tái khám",
           "roles_and_oversight": "Điều dưỡng phòng khám thực hiện, chủ nhiệm giám sát theo rủi ro",
           "safety_information_flow": "Biến cố ghi vào hồ sơ thường quy và báo chủ nhiệm trong 24 giờ",
           "usual_care_activities": "Bác sĩ khám theo lịch tái khám thường quy",
           "data_variability_and_sap": "Dữ liệu hồ sơ thường quy; SAP xử lý thiếu theo đa điền khuyết"}
    if precis2 is not None:
        cfg["precis2"] = precis2
    return {"gate_params": {"G1": {"annex2": cfg}}}


def _bang(diem=4):
    return {k: {"diem": diem, "ly_do": f"Lý do thiết kế cho miền {k}"} for k in _MIEN}


def test_chin_mien_dung_thu_tu_va_ten_chuan():
    assert tuple(A2X.PRECIS2_MIEN) == _MIEN
    assert A2X.PRECIS2_VERSION == "PRECIS-2 2015"
    assert A2X.PRECIS2_PMID == "25956159"


def test_pragmatic_thieu_bang_precis2_bi_chan():
    kq = A2X.evaluate(_meta(), "rct", "G1")
    assert kq["status"] == "BLOCK"
    assert any(m.startswith("precis2:") for m in kq["missing"])


def test_pragmatic_du_bang_precis2_dat():
    assert A2X.evaluate(_meta(_bang()), "rct", "G1")["status"] == "PASS"


def test_thieu_mot_mien_bi_goi_ten():
    bang = _bang()
    del bang["follow_up"]
    kq = A2X.evaluate(_meta(bang), "rct", "G1")
    assert kq["status"] == "BLOCK"
    assert any(m.startswith("precis2.follow_up:") for m in kq["missing"])


def test_diem_ngoai_thang_hoac_khong_nguyen_bi_chan():
    for sai in (0, 6, 3.5, "4", True, None):
        bang = _bang()
        bang["setting"]["diem"] = sai
        kq = A2X.evaluate(_meta(bang), "rct", "G1")
        assert any(m.startswith("precis2.setting.diem") for m in kq["missing"]), sai
    for dung in (1, 5):
        assert A2X.evaluate(_meta(_bang(dung)), "rct", "G1")["status"] == "PASS"


def test_ly_do_o_can_khong_tinh_la_co():
    bang = _bang()
    bang["primary_analysis"]["ly_do"] = "[CẦN CHỦ NHIỆM ẤN ĐỊNH]"
    kq = A2X.evaluate(_meta(bang), "rct", "G1")
    assert any(m.startswith("precis2.primary_analysis.ly_do") for m in kq["missing"])


def test_khoa_mien_la_bi_bao():
    bang = _bang()
    bang["follow-up"] = bang.pop("follow_up")
    kq = A2X.evaluate(_meta(bang), "rct", "G1")
    assert any("precis2.follow-up: miền không thuộc PRECIS-2 2015" == m for m in kq["missing"])
    assert any(m.startswith("precis2.follow_up:") for m in kq["missing"])


def test_khong_pragmatic_thi_khong_doi_precis2():
    meta = _meta(methods=("decentralised",))
    meta["gate_params"]["G1"]["annex2"]["remote_data_collection_plan"] = "Thu số đo huyết áp tại nhà qua ứng dụng"
    assert A2X.evaluate(meta, "rct", "G1")["status"] == "PASS"


def test_g2_khong_doi_precis2():
    """PRECIS-2 là công cụ THIẾT KẾ (G1); G2 giữ đúng các mục Annex 2 của đạo đức."""
    kq = A2X.evaluate(_meta(), "rct", "G2")
    assert not any(m.startswith("precis2") for m in kq["missing"])


def test_co_so_chuan_g1_va_so_quy_chuan_khai_precis2():
    co_so = [x for x in G1Q._STANDARDS_BASIS if x.get("standard") == "PRECIS-2 2015"]
    assert co_so and co_so[0]["pmid"] == "25956159" and co_so[0]["doi"] == "10.1136/bmj.h2147"
    so = json.loads((GOC / "config" / "lop_quy_chuan.json").read_text(encoding="utf-8"))
    muc = [c for c in so["chuan"] if c["ma"] == "PRECIS-2-2015"]
    assert muc and muc[0]["ap_dung_cong"] == ["G1"] and muc[0]["pmid"] == ["25956159"]


def test_khong_sua_dau_vao():
    meta = _meta(_bang())
    truoc = copy.deepcopy(meta)
    A2X.evaluate(meta, "rct", "G1")
    assert meta == truoc
