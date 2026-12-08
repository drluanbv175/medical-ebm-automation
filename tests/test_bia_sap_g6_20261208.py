"""Chip «Hỗ trợ BIA trong SAP §16 và G6» (08/12/2026).

Lỗi gốc: (1) `run_g4_auto.muc_kinh_te` luôn in khuôn CEA (ICER/NMB/CEAC, CHEERS 2022) kể cả khi «Loại phân tích» là phân
tích TÁC ĐỘNG NGÂN SÁCH (BIA) — BIA báo cáo theo ISPOR BIA GPP II (Sullivan 2014, PMID 24438712); (2) `health_econ_calc`
không có lệnh tính BIA; (3) G6 «kinh_te» chỉ có CEA hai nhánh, chạy cho đề tài BIA sẽ ra số trả lời sai câu hỏi.

Bản vá: khuôn §16 riêng cho BIA thuần (CEA/CUA/CBA giữ nguyên chữ), lệnh con `bia` tất định, G6 từ chối BIA
(fail-closed) và chỉ đúng công cụ, G7 chép §16 BIA không gắn nhãn CHEERS.
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "tools") not in sys.path:
    sys.path.insert(0, str(ROOT / "tools"))

import approve_gate as AG  # noqa: E402
import chay_sap_g6 as CS  # noqa: E402
import health_econ_calc as HE  # noqa: E402
import phan_tich_thiet_ke_dac_thu as PTD  # noqa: E402
import run_g4_auto as G4A  # noqa: E402
import run_g7_auto as G7  # noqa: E402

from tests import _so_cai_g4_thu as _SC4  # noqa: E402 — dấu vết ký G4 cho SAP của đồ gá

STUDY = "X"

BIA_DU = {"loai_phan_tich": "BIA", "perspective": "Quỹ bảo hiểm y tế tỉnh",
          "eligible_population": "Người lớn ĐTĐ típ 2 quản lý ngoại trú tại tỉnh: 1000, 1050, 1100 người/năm",
          "current_mix": "100% chăm sóc thường quy", "new_mix": "Chương trình mới: 10%, 25%, 40% theo năm 1–3",
          "time_horizon": "3 năm, báo theo từng năm",
          "cost_items": "Chi phí chương trình + khám + xét nghiệm (bảng giá BHYT)",
          "currency_year": "VND, giá năm 2026", "discounting": "Không chiết khấu — báo ngân sách danh nghĩa theo năm",
          "scenarios": "Mức chấp nhận ×0,5 và ×1,5; đơn giá chương trình ±25%",
          "validation": "Rà face validity với phòng kế hoạch; kiểm tra lại phép tính bằng hai người",
          "bien_tham_so": "Số người: sổ quản lý bệnh mạn 2026; đơn giá: bảng giá BHYT 2026"}
CEA = {"loai_phan_tich": "CEA", "perspective": "Cơ sở y tế", "wtp": "1 lần GDP/người"}


def _ghi(p: Path, s: str) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(s, encoding="utf-8", newline="\n")


def _de_tai(tmp_path: Path, kt: dict) -> Path:
    """Đề tài đồ gá: SAP có §16 sinh bằng CHÍNH bộ sinh G4, sổ cái mang dấu vết ký G4 (hợp đồng SAP đọc được)."""
    d = tmp_path / STUDY
    _ghi(d / "study_meta.json", json.dumps({"gate_params": {"G1": {"economic_evaluation": kt}}}, ensure_ascii=False))
    _ghi(d / f"G4_A5_SAP_FINAL_{STUDY}.md", "## PHẦN 3, SAP\n\n### §15 TỔN HẠI\n\n- **Cách đánh giá:** Hỏi chủ động\n"
         + "\n".join(G4A.muc_kinh_te(kt)) + "\n## PHẦN 4, THAY ĐỔI SAU KHI KHÓA\n")
    _SC4.ghi(d)
    return d


# ───────────────────────── §16 của SAP (G4) ─────────────────────────
def test_bia_thuan_sinh_khuon_ispor_khong_co_icer():
    sap = "\n".join(G4A.muc_kinh_te({"loai_phan_tich": "BIA"}))
    assert "### §16 PHÂN TÍCH TÁC ĐỘNG NGÂN SÁCH (ISPOR BIA GPP II — PMID 24438712)" in sap
    for _k, nhan, _g in G4A.KINH_TE_O_BIA:
        assert f"- **{nhan}:**" in sap
    for cam in ("ICER =", "CEAC", "NMB", "CHEERS 2022 (28 mục)", "Ngưỡng sẵn lòng chi trả"):
        assert cam not in sap, cam
    assert "health_econ_calc.py bia" in sap


def test_nhan_dien_loai_kinh_te():
    assert G4A.loai_kinh_te({"loai_phan_tich": "Phân tích tác động ngân sách"}) == {"BIA"}
    assert G4A.loai_kinh_te({"loai_phan_tich": "budget impact analysis"}) == {"BIA"}
    assert G4A.loai_kinh_te({"loai_phan_tich": "CEA + BIA"}) == {"CEA", "BIA"}
    assert G4A.la_bia_thuan({"loai_phan_tich": "bia"}) is True
    assert G4A.la_bia_thuan({"loai_phan_tich": "CUA kèm BIA"}) is False
    assert G4A.la_bia_thuan({"loai_phan_tich": ""}) is False and G4A.loai_kinh_te(None) == set()


def test_cea_giu_khuon_cu():
    sap = G4A.muc_kinh_te(CEA)
    assert sap[1] == "### §16 ĐÁNH GIÁ KINH TẾ Y TẾ (CHEERS 2022 — PMID 35017145)"
    assert sap[-2] == "- **Chuẩn báo cáo:** CHEERS 2022 (28 mục) kèm chuẩn báo cáo của thiết kế chính  "
    assert sap[-1] == "" and not any("tác động ngân sách kèm theo" in x for x in sap)
    assert any(x.startswith("- **Phân tích chính:** ICER = ΔC/ΔE") for x in sap)


def test_cea_kem_bia_them_dong_bia():
    thieu = "\n".join(G4A.muc_kinh_te({**CEA, "loai_phan_tich": "CEA + BIA"}))
    assert "CHEERS 2022 — PMID 35017145" in thieu
    assert "- **Phân tích tác động ngân sách kèm theo:** [CẦN BÁC SĨ — khai ở gate_params.G1.economic_evaluation.bia" \
        in thieu
    du = G4A.muc_kinh_te({**CEA, "loai_phan_tich": "CEA + BIA", "bia": BIA_DU})
    dong = next(x for x in du if x.startswith("- **Phân tích tác động ngân sách kèm theo:**"))
    assert "[CẦN" not in dong and "ISPOR BIA GPP II" in dong


def test_approve_gate_van_chan_bia_con_o_trong():
    trong = "\n".join(G4A.muc_kinh_te({"loai_phan_tich": "BIA"}))
    du = "\n".join(G4A.muc_kinh_te(BIA_DU))
    assert any(x.startswith("§16") for x in AG._g4_sections_still_draft(trong, "cohort", co_kinh_te=True))
    assert not any(x.startswith("§16") for x in AG._g4_sections_still_draft(du, "cohort", co_kinh_te=True))


# ───────────────────────── lệnh bia (health_econ_calc) ─────────────────────────
def test_budget_impact_tinh_tay():
    kq = HE.budget_impact([100, 200], [0.5, 0.5], cost_new=10, cost_current=4, uptake_current=[0.1, 0.1],
                          discount_rate=0.1)
    n1, n2 = kq["years"]
    k = ("cost_current_scenario", "cost_new_scenario", "budget_impact")
    assert tuple(n1[x] for x in k) == pytest.approx((460, 700, 240))
    assert tuple(n2[x] for x in k) == pytest.approx((920, 1400, 480))
    assert n2["cumulative_budget_impact"] == pytest.approx(720) and kq["total_budget_impact"] == pytest.approx(720)
    assert n1["discount_factor"] == 1.0 and n2["budget_impact_discounted"] == pytest.approx(480 / 1.1)
    assert kq["total_budget_impact_discounted"] == pytest.approx(240 + 480 / 1.1)
    khong_ck = HE.budget_impact([100], [0.5], 10, 4)
    assert khong_ck["years"][0]["uptake_current"] == 0.0 and "total_budget_impact_discounted" not in khong_ck
    assert khong_ck["total_budget_impact"] == pytest.approx(300)


@pytest.mark.parametrize("kw, mau", [
    ({"population": [100, 200], "uptake_new": [0.5]}, "cùng số năm"),
    ({"uptake_new": [1.2]}, "trong [0, 1]"),
    ({"population": [-1]}, "không được âm"),
    ({"cost_new": -5}, "không được âm"),
    ({"discount_rate": 1.0}, "discount_rate"),
    ({"population": []}, "ít nhất 1 năm"),
])
def test_budget_impact_tu_choi_dau_vao_sai(kw, mau):
    co_so = {"population": [100], "uptake_new": [0.5], "cost_new": 10, "cost_current": 4}
    with pytest.raises(HE.HealthEconError, match=mau.replace("[", r"\[").replace("]", r"\]")):
        HE.budget_impact(**{**co_so, **kw})


def _co_so() -> dict:
    return {"population": [1000, 1000], "uptake_new": [0.1, 0.2], "uptake_current": [0.0, 0.0], "cost_new": 1200.0,
            "cost_current": 800.0}


def test_tornado_bia_xep_theo_do_rong():
    kq = HE.budget_impact_tornado(_co_so(), {"uptake_scale": (0.5, 1.5), "cost_new": (1000, 1500),
                                             "population_scale": (0.9, 1.1)})
    assert kq["base_case_total_budget_impact"] == pytest.approx(120000)
    assert [r["parameter"] for r in kq["tornado_ranked"]] == ["cost_new", "uptake_scale", "population_scale"]
    dau = kq["tornado_ranked"][0]
    assert (dau["budget_impact_at_low"], dau["budget_impact_at_high"]) == pytest.approx((60000, 210000))
    with pytest.raises(HE.HealthEconError, match="chuỗi theo năm"):
        HE.budget_impact_tornado(_co_so(), {"uptake_new": (0.1, 0.2)})
    with pytest.raises(HE.HealthEconError, match="không hợp lệ"):
        HE.budget_impact_tornado(_co_so(), {"wtp": (1, 2)})
    with pytest.raises(HE.HealthEconError, match=r"trong \[0, 1\]"):  # hệ số đẩy tỷ lệ quá 1 ⇒ báo, không cắt
        HE.budget_impact_tornado({**_co_so(), "uptake_new": [0.8, 0.9]}, {"uptake_scale": (0.5, 1.5)})


def test_kich_ban_bia():
    kq = HE.budget_impact_scenarios(_co_so(), {"nhanh": {"uptake_new": [0.3, 0.5]}, "re": {"cost_new": 1000.0}})
    nhanh, re_ = kq["scenarios"]
    assert nhanh["total_budget_impact"] == pytest.approx(320000) and nhanh["difference_from_base"] == pytest.approx(
        200000)
    assert re_["total_budget_impact"] == pytest.approx(60000)
    assert HE._doc_kich_ban("nhanh|uptake=0.3,0.5|cost_new=900") == ("nhanh", {"uptake_new": [0.3, 0.5],
                                                                               "cost_new": 900.0})
    with pytest.raises(HE.HealthEconError):
        HE._doc_kich_ban("thiếu dấu bằng|uptake")


def test_cli_bia_json(monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["health_econ_calc.py", "bia", "--population", "1000,1000", "--uptake",
                                      "0.1,0.2", "--cost-new", "1200", "--cost-current", "800", "--param",
                                      "cost_new", "1000", "1500", "--scenario", "nhanh|uptake=0.3,0.5", "--json"])
    assert HE.main() == 0
    kq = json.loads(capsys.readouterr().out)
    assert kq["total_budget_impact"] == pytest.approx(120000) and "PMID 24438712" in kq["standard"]
    assert kq["tornado"]["tornado_ranked"][0]["parameter"] == "cost_new"
    assert kq["scenario_analysis"]["scenarios"][0]["total_budget_impact"] == pytest.approx(320000)
    monkeypatch.setattr(sys, "argv", ["health_econ_calc.py", "bia", "--population", "1000", "--uptake", "1.5",
                                      "--cost-new", "1", "--cost-current", "1"])
    assert HE.main() == 1 and "❌ LỖI" in capsys.readouterr().out


# ───────────────────────── G6: từ chối BIA (fail-closed) ─────────────────────────
def test_g6_nhan_ra_sap_bia_thuan(tmp_path):
    assert PTD.sap_bia_thuan(_de_tai(tmp_path / "a", BIA_DU), STUDY) is True
    assert PTD.sap_bia_thuan(_de_tai(tmp_path / "b", {**BIA_DU, "loai_phan_tich": "CEA + BIA"}), STUDY) is False
    assert PTD.sap_bia_thuan(tmp_path / "khong_co", STUDY) is False


def test_g6_chay_kinh_te_tu_choi_de_tai_bia(tmp_path, monkeypatch):
    d = _de_tai(tmp_path, BIA_DU)
    monkeypatch.setattr(PTD, "thu_muc_de_tai", lambda _s: d)
    with pytest.raises(PTD.TuChoi, match="health_econ_calc.py bia"):
        PTD.chay(STUDY, "G6", "kinh_te", {"nhom": "g", "chi_phi": "c", "hieu_qua": "e", "nguong_wtp": 1.0}, False)


def test_g6_chay_kinh_te_cea_khong_bi_chot_bia(tmp_path, monkeypatch):
    d = _de_tai(tmp_path, {**BIA_DU, "loai_phan_tich": "CEA"})
    monkeypatch.setattr(PTD, "thu_muc_de_tai", lambda _s: d)
    with pytest.raises(PTD.TuChoi, match="thiếu tham số"):  # qua chốt BIA, dừng ở kiểm tham số như cũ
        PTD.chay(STUDY, "G6", "kinh_te", {"nhom": "g"}, False)


def _dac_ta_kt(d: Path) -> dict:
    sap = d / f"G4_A5_SAP_FINAL_{STUDY}.md"
    return {"nguon_sap": sap.name, "sha256_sap": hashlib.sha256(sap.read_bytes()).hexdigest(), "phan_tich": [
        {"id": "kt", "vai": "chinh", "sap_muc": "§16", "mo_ta": "kinh tế",
         "tham_so": {"loai_dac_thu": "kinh_te", "nhom": "g", "chi_phi": "c", "hieu_qua": "e", "nguong_wtp": 1000.0}}]}


def test_kiem_dac_ta_g6_bao_loi_bia(tmp_path):
    d = _de_tai(tmp_path / "a", BIA_DU)
    assert any(PTD.BIA_TU_CHOI in x for x in CS.kiem_dac_ta(d, _dac_ta_kt(d))["loi"])
    d2 = _de_tai(tmp_path / "b", {**BIA_DU, "loai_phan_tich": "CEA"})
    assert not any(PTD.BIA_TU_CHOI in x for x in CS.kiem_dac_ta(d2, _dac_ta_kt(d2))["loi"])


# ───────────────────────── G7: chép §16 BIA, không nhãn CHEERS ─────────────────────────
def test_g7_phuong_phap_bia_chep_sap(tmp_path):
    d = _de_tai(tmp_path, BIA_DU)
    pp = "\n".join(G7._khoi_kinh_te_g7(d, STUDY))
    assert pp.startswith("**Phân tích tác động ngân sách (ISPOR BIA GPP II):**")
    assert "*Quần thể đủ điều kiện và quy mô:* Người lớn ĐTĐ típ 2" in pp
    assert "*Chiết khấu:* Không chiết khấu" in pp and "[CẦN" not in pp
    assert "CHEERS" not in pp and "ICER =" not in pp and "không tính ICER" in pp
    khoi = G7.khoi_chuan_bao_cao_g7(d, STUDY, "cohort", None, [])
    assert any("tác động ngân sách" in x for x in khoi["goi_y_tieu_de"])
    assert not any("CHEERS" in x for x in khoi["goi_y_tieu_de"] + khoi["ket_qua"])
    assert any(x.startswith("**Budget impact:** [CẦN KẾT QUẢ THẬT") for x in khoi["tom_tat"])


def test_g7_bia_thieu_o_thi_can(tmp_path):
    d = _de_tai(tmp_path, {"loai_phan_tich": "BIA", "perspective": "Quỹ BHYT"})
    pp = "\n".join(G7._khoi_kinh_te_g7(d, STUDY))
    assert pp.count("[CẦN — ") == len(G4A.KINH_TE_O_BIA) - 2 and "khai ở SAP §16" in pp


def test_g7_cea_giu_khoi_cheers(tmp_path):
    d = _de_tai(tmp_path, CEA)
    pp = "\n".join(G7._khoi_kinh_te_g7(d, STUDY))
    assert pp.startswith("**Đánh giá kinh tế y tế (CHEERS 2022):**")
    khoi = G7.khoi_chuan_bao_cao_g7(d, STUDY, "cohort", None, [])
    assert any("CHEERS 2022 mục 1" in x for x in khoi["goi_y_tieu_de"])
