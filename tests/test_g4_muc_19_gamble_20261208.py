"""Test đích của §19 SAP G4 — các mục Gamble 2017 (+ Hiemstra 2019) trước đây không có ô trong khuôn (08/12/2026).

Một nguồn `tools/g4_khung_gamble.py` cho khuôn (run_g4_auto), chốt ký (approve_gate) và ma trận đo
(config/g4_gamble_2017_ma_tran.json). Mỗi test nhắm đúng MỘT dòng quyết định (sổ đột biến `G4M-K19-*`). Ngoại tuyến,
không đọc exports/ thật.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "tools"))
sys.path.insert(0, str(REPO / "tests"))

import approve_gate as AG  # noqa: E402
import g4_khung_gamble as G19  # noqa: E402
import g4_quality_gate as G4Q  # noqa: E402
import run_g4_auto as R4  # noqa: E402
import test_g4_quality_gate as B  # noqa: E402  — chỉ dùng helper gạch dưới

META = {"gate_params": {"G1": {"research_question": "Tỷ lệ X ở người Y là bao nhiêu?"},
                        "G2": {"registration_id": "NCT01234567", "registration_registry": "ClinicalTrials.gov",
                               "registration_date": "2026-11-01"}}}


def _sinh(design: str, meta=None) -> str:
    return R4.generate("S19", "Đề tài §19", design, "tk", "chuẩn", 400, 0.05, 0.8, 0.7, "RR", "2026-12-08",
                       hon_hop=meta)


def _than_19(text: str) -> str:
    dau = text.index("### §19")
    return text[dau:text.index("## PHẦN 4", dau)]


def _dien_19(text: str) -> str:
    dau, cuoi = text.index("### §19"), text.index("## PHẦN 4")
    return text[:dau] + re.sub(r"\[CẦN[^\]]*\]", "điền thật", text[dau:cuoi]) + text[cuoi:]


def _bo_dong_gamble(text: str, ma: str) -> str:
    mau = rf"^- \*\*[^\n]*\(Gamble {re.escape(ma)}\):\*\*[^\n]*\n"
    assert re.search(mau, text, re.M), ma
    return re.sub(mau, "", text, count=1, flags=re.M)


def _nhap_19(text: str, design: str) -> list[str]:
    return [m for m in AG._g4_sections_still_draft(text, design) if m.startswith("§19")]


# ── danh mục dòng ────────────────────────────────────────────────────────────
def test_ma_dong_la_ma_gamble_that():
    import g4_doi_chieu_gamble as GB  # noqa: PLC0415

    for ma_dong, _nhan, _ap in G19.DONG_19:
        for ma in ma_dong.split(","):
            assert ma.strip() in GB.MA_GAMBLE_2017, ma_dong


def test_dong_cua_nhom_rct_va_quan_sat():
    rct = {ma for ma, _ in G19.dong_cua_nhom("rct")}
    qs = {ma for ma, _ in G19.dong_cua_nhom("quan_sat")}
    assert {"10", "19a, 19b"} <= rct and not {"13a, 13b, 13c", "30"} & rct
    assert {"13a, 13b, 13c", "30"} <= qs and not {"10", "19a, 19b"} & qs
    assert len(rct) == len(qs) == 17


def test_nhom_khong_ro_chi_dong_chung():
    chung = {ma for ma, _ in G19.dong_cua_nhom(None)}
    assert chung == {ma for ma, _, ap in G19.DONG_19 if ap == frozenset(G19.NHOM)}
    assert "10" not in chung and "30" not in chung and "1b" in chung


def test_ma_tran_khop_khuon_19():
    """Mỗi ô ma trận trỏ vào g4_khung_gamble đúng là mục có dòng §19 cho nhóm đó — và ngược lại."""
    mt = json.loads((REPO / "config" / "g4_gamble_2017_ma_tran.json").read_text(encoding="utf-8"))
    tro = {(m["ma"], n) for m in mt["muc"] for n in G19.NHOM
           if isinstance(m[n], dict) and m[n].get("moc_tep") == "tools/g4_khung_gamble.py"}
    co_dong = {(ma.strip(), n) for ma_dong, _nhan, ap in G19.DONG_19 for ma in ma_dong.split(",") for n in ap}
    assert tro == co_dong


# ── dòng thiếu ───────────────────────────────────────────────────────────────
def test_dong_thieu_bat_dong_vang():
    than = _than_19(_sinh("cohort"))
    assert G19.dong_thieu(than, "quan_sat") == []
    assert G19.dong_thieu(_bo_dong_gamble(than, "23"), "quan_sat") == ["23"]


def test_dong_thieu_chi_nhan_dong_in_dam():
    than = _than_19(_sinh("cohort")).replace("- **Sơ đồ dòng người tham gia (Gamble 23):**",
                                              "Sơ đồ dòng người tham gia (Gamble 23):")
    assert G19.dong_thieu(than, "quan_sat") == ["23"]


# ── khuôn ────────────────────────────────────────────────────────────────────
@pytest.mark.parametrize("design", ["diagnostic", "qualitative", "sr_ma", None])
def test_thiet_ke_ngoai_pham_vi_khong_co_19(design):
    assert G19.dong_muc_19(design, "S") == []


def test_khuon_rct_va_quan_sat_co_19_du_dong():
    for design, nhom in (("rct", "rct"), ("cohort", "quan_sat"), ("case_control", "quan_sat"),
                         ("cross_sectional", "quan_sat")):
        text = _sinh(design)
        assert G19.TIEU_DE_19 in text, design
        assert G19.dong_thieu(_than_19(text), nhom) == [], design
    assert "### §19" not in _sinh("diagnostic")


def test_khuon_nhan_study_meta():
    assert "NCT01234567" in _sinh("cohort", META)
    assert "NCT01234567" not in _sinh("cohort", None)


def test_khuon_19_nam_cuoi_phan_3():
    text = _sinh("rct")
    assert text.index("### §15") < text.index("### §19") < text.index("## PHẦN 4")


def test_so_dang_ky_lay_tu_g2():
    dong = "\n".join(G19.dong_muc_19("cohort", "S", META))
    assert "ClinicalTrials.gov: NCT01234567 (ngày 2026-11-01)" in dong
    assert "[CẦN số đăng ký" in "\n".join(G19.dong_muc_19("cohort", "S", {}))


def test_g2_khai_khong_bat_buoc_dang_ky_van_doi_ly_do():
    meta = {"gate_params": {"G2": {"registration_required": False}}}
    dong = next(x for x in G19.dong_muc_19("cohort", "S", meta) if "(Gamble 1b)" in x)
    assert "không bắt buộc đăng ký" in dong and "[CẦN lý do" in dong


def test_boi_canh_mang_cau_hoi_g1():
    dong = next(x for x in G19.dong_muc_19("cohort", "S", META) if "(Gamble 7)" in x)
    assert "Câu hỏi nghiên cứu (G1): Tỷ lệ X ở người Y là bao nhiêu?" in dong and "[CẦN" in dong


def test_boi_canh_o_trong_dung_sau_nhan_con_khong_sau_cau_hoi():
    """Ô trống của Gamble 7 đứng ngay sau nhãn con — không để câu hỏi G1 thành nhãn ô (giả lập case_control 09/12)."""
    meta = {"gate_params": {"G1": {"research_question": "Phơi nhiễm NSAID có liên quan với xuất huyết không?"}}}
    dong = next(x for x in G19.dong_muc_19("case_control", "S", meta) if "(Gamble 7)" in x)
    assert dong.split("[CẦN")[0].rstrip().endswith("Tóm tắt bối cảnh và lý do:"), dong
    assert "không?." not in dong and "không? Tóm tắt" in dong


def test_boi_canh_cau_hoi_chua_co_dau_ket_cau_duoc_them_dau_cham():
    meta = {"gate_params": {"G1": {"research_question": "Tỷ lệ X ở người Y"}}}
    dong = next(x for x in G19.dong_muc_19("cohort", "S", meta) if "(Gamble 7)" in x)
    assert "Câu hỏi nghiên cứu (G1): Tỷ lệ X ở người Y. Tóm tắt bối cảnh và lý do: [CẦN" in dong, dong


def test_so_do_theo_chuan_cua_thiet_ke():
    def dong23(d):
        return next(x for x in G19.dong_muc_19(d, "S") if "(Gamble 23)" in x)

    assert "CONSORT 2025" in dong23("rct") and "được phân bổ" in dong23("rct")
    assert "STROBE" in dong23("cohort") and "được chọn vào mẫu" in dong23("cohort")


def test_rct_trinh_bay_theo_tung_nhom():
    def dong(d, ma):
        return next(x for x in G19.dong_muc_19(d, "S") if f"(Gamble {ma})" in x)

    assert "theo từng nhóm" in dong("rct", "19c, 19d") and "theo từng nhóm" in dong("rct", "24a, 24b, 24c")
    assert "theo từng nhóm" not in dong("cohort", "19c, 19d")


def test_noi_dung_ma_la_bao_loi():
    with pytest.raises(KeyError):
        G19._noi_dung("99", "rct", "S", None)


def test_chuoi_muc_bat_buoc_phan_6():
    assert R4.chuoi_muc_bat_buoc("rct") == "§1/§2/§4/§5/§9/§10/§13/§14/§15/§19"
    assert R4.chuoi_muc_bat_buoc("cohort") == "§1/§2/§4/§5/§9/§10/§19"
    assert R4.chuoi_muc_bat_buoc("diagnostic") == "§1/§2/§4/§5/§9/§10"
    assert "mục bắt buộc §1/§2/§4/§5/§9/§10/§19" in _sinh("cohort")


# ── chốt ký (approve_gate) ───────────────────────────────────────────────────
def test_muc_bat_buoc_theo_thiet_ke():
    assert "§19" in AG._g4_muc_bat_buoc("", "rct") and "§19" in AG._g4_muc_bat_buoc("", "Cohort")
    assert "§19" not in AG._g4_muc_bat_buoc("", "diagnostic")
    assert "§19" in AG._g4_muc_bat_buoc("### §19 X\n", "diagnostic"), "SAP mang §19 thì phải điền"


def test_sap_moi_19_con_o_trong_la_nhap():
    for design in ("rct", "cohort"):
        assert _nhap_19(_sinh(design), design) == [f"§19 ({G19.NHAN_MUC_19})"], design
        assert _nhap_19(_dien_19(_sinh(design)), design) == [], design


def test_xoa_dong_giu_tieu_de_van_bi_bat():
    text = _bo_dong_gamble(_dien_19(_sinh("cohort")), "30")
    assert _nhap_19(text, "cohort") == [f"§19 ({G19.NHAN_MUC_19}) — THIẾU DÒNG Gamble 30"]


def test_sap_cu_vang_19_bi_bat():
    import test_g4_hoan_thien_20261004 as H  # noqa: PLC0415

    text = H._bo_muc(_dien_19(_sinh("cohort")), "§19")
    assert _nhap_19(text, "cohort") == [f"§19 ({G19.NHAN_MUC_19}) — VẮNG"]


# ── bộ chấm: SAP đã ký trước mốc không bị hạ cấp vì §19 ─────────────────────────
def test_sap_da_ky_chi_thieu_19_khong_ha_cap():
    import test_g4_hoan_thien_20261004 as H  # noqa: PLC0415

    text = H._bo_muc(B._filled_comparative_sap(), "§19")
    r = B._evaluate(artifact_text=text, ledger_signed=True)
    assert B._row(r, "G4-AUTO-10")["status"] == "REVIEW"
    assert r["status"] == G4Q.STATUS_LOCKED, r["status"]
    assert B._evaluate(artifact_text=text, ledger_signed=False)["status"] == G4Q.STATUS_DRAFT


def test_sap_rct_day_du_19_dat():
    r = B._evaluate()
    assert B._row(r, "G4-AUTO-10")["status"] == "PASS", B._row(r, "G4-AUTO-10")


# ── 09/12/2026: không hỏi lại điều G1 đã chốt (giả lập RCT đếm «hỏi lại» ở Gamble 3 và 10) ─────────────
def _meta_g1(**g1):
    return {"gate_params": {"G1": g1}}


def test_gamble_3_co_phien_ban_g1_may_dien():
    nd = G19._noi_dung("3", "rct", "S", _meta_g1(protocol_version="1.2"))
    assert nd == "đề cương phiên bản 1.2 — theo hồ sơ G1 (`protocol_version`)"


def test_gamble_3_chua_co_phien_ban_van_la_o_trong():
    assert G19._noi_dung("3", "cohort", "S", _meta_g1(protocol_version="  ")).startswith("[CẦN số phiên bản")


def test_gamble_10_co_ngau_nhien_g1_may_dien_kem_che_giau():
    nd = G19._noi_dung("10", "rct", "S", _meta_g1(randomisation="Khối 4, phân tầng theo cơ sở.",
                                                  allocation_concealment="phong bì kín đánh số"))
    assert nd == ("Khối 4, phân tầng theo cơ sở; che giấu phân bổ: phong bì kín đánh số — theo đề cương "
                  "(hồ sơ G1, `randomisation`, `allocation_concealment`)")


def test_gamble_10_chi_co_ngau_nhien_khong_bia_che_giau():
    nd = G19._noi_dung("10", "rct", "S", _meta_g1(randomisation="Ngẫu nhiên đơn 1:1"))
    assert nd == "Ngẫu nhiên đơn 1:1 — theo đề cương (hồ sơ G1, `randomisation`)"
    assert "che giấu" not in nd


def test_gamble_10_chua_co_ngau_nhien_van_la_o_trong():
    assert G19._noi_dung("10", "rct", "S", _meta_g1(allocation_concealment="x")).startswith("[CẦN cách sinh chuỗi")


def test_sap_rct_co_g1_khong_con_o_gamble_3_10_va_khong_loi_dien_sai_kieu():
    import quet_dien_sai_kieu as Q  # noqa: PLC0415

    meta = _meta_g1(protocol_version="1.0", randomisation="Ngẫu nhiên theo cụm 1:1", allocation_concealment="tập trung")
    than = _than_19(_sinh("rct", meta))
    for nhan in ("Phiên bản đề cương tham chiếu (Gamble 3)", "Ngẫu nhiên hoá (Gamble 10)"):
        dong = next(d for d in than.splitlines() if f"**{nhan}:**" in d)
        assert "[CẦN" not in dong, dong
    assert not [x for x in Q.quet(than) if x.startswith("Q4")], Q.quet(than)


# ── bộ quét điền sai kiểu: số phiên bản sau NHÃN in đậm là phiên bản (dòng gạch đầu) ───────────────────
def test_quet_nhan_dam_phien_ban_khong_bao_q4():
    import quet_dien_sai_kieu as Q  # noqa: PLC0415

    assert Q.quet("- **Phiên bản đề cương tham chiếu (Gamble 3):** 1.0  ") == []
    # nhãn có «version» cách số hơn 30 ký tự (luật nhìn ngược cũ không với tới) — dòng tiếng Việt nên vẫn bị quét
    assert Q.quet("* **Số version của đề cương mà bản SAP này tham chiếu tới:** 1.2") == []  # «2.1.3» vốn không bị Q4


def test_quet_nhan_dam_phien_ban_van_quet_phan_con_lai():
    import quet_dien_sai_kieu as Q  # noqa: PLC0415

    loi = Q.quet("- **Phiên bản đề cương tham chiếu (Gamble 3):** 1.0; tỷ lệ mất dự kiến 0.15")
    assert loi == ["Q4 dòng 1: dấu chấm thập phân «0.15» — viết dấu phẩy (0,15)"], loi


def test_quet_nhan_dam_khong_phai_phien_ban_van_bao_q4():
    import quet_dien_sai_kieu as Q  # noqa: PLC0415

    assert Q.quet("- **Tỷ lệ mất theo dõi dự kiến của nghiên cứu này (Gamble 24):** 0.15") == [
        "Q4 dòng 1: dấu chấm thập phân «0.15» — viết dấu phẩy (0,15)"]
