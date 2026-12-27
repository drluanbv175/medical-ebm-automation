"""Lỗi tìm được khi đọc bản sạch bài không kém hơn như phản biện (24/12/2026): kết luận theo biên của kết cục chính in
lại dưới kết cục phụ, phân nhóm, tác hại; câu cỡ mẫu mang tên tham số lệnh; phân tích theo đề cương chỉ nằm ở phần bổ
sung; Tóm tắt không nhắc tác hại (CONSORT cho tóm tắt, PMID 18215107); Bàn luận im lặng về kết cục phụ khác nhau giữa
hai nhóm; tên nhóm lặp và chữ hoa nhấn mạnh."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tests")]

import ban_nop_g7 as BN  # noqa: E402
import run_g3_auto as G3  # noqa: E402
import run_g7_auto as G7  # noqa: E402
from test_g7_bang1_ket_cuc_phu_tu_g6_20261115 import _chi_muc, _de_tai  # noqa: E402
from test_g7_so_do_luong_bang1_20261122 import TH  # noqa: E402
from test_g7_tu_dien_ket_qua_g6_20261115 import _ghi_tom_tat, _sinh, _tom_tat_nhi_phan  # noqa: E402

NI = {"hypothesis_type": "non_inferiority", "margin": 0.1, "note": "Cận dưới KTC so với biên của kết cục chính"}
TEN = {"0": "Tái khám trực tiếp", "1": "Tái khám qua điện thoại"}


# ───────────────────────────── kết luận theo biên chỉ ở kết cục chính ─────────────────────────────
@pytest.mark.parametrize("vai, muc, ton_hai", [("phu", "§8", False), ("phu", "§15", True)])
def test_ket_luan_theo_bien_khong_in_duoi_ket_cuc_khac(tmp_path, vai, muc, ton_hai):
    out = _de_tai(tmp_path)
    _ghi_tom_tat(out, _tom_tat_nhi_phan(primary_outcome=TH, multivariate=None, multiple_imputation=None, table1=None,
                                        hypothesis_interpretation=NI), "G6_X_analysis_summary.json")
    _chi_muc(out, [{"id": "X", "vai": vai, "sap_muc": muc, "mo_ta": "Nhập viện", "trang_thai": "DA_CHAY",
                    "gate": "G6_X"}])
    van = "\n".join(G7.dung_ket_cuc_phu_g6(out, ton_hai=ton_hai))
    assert "Nhập viện" in van and "11/100" in van
    assert "diễn giải" not in van and NI["note"] not in van


def test_ket_cuc_chinh_van_giu_o_dien_giai_theo_bien(tmp_path):
    out = _de_tai(tmp_path)
    _ghi_tom_tat(out, _tom_tat_nhi_phan(hypothesis_interpretation=NI))
    s3 = "\n".join(G7.dung_ket_qua_tu_g6(G7.doc_tom_tat_g6_hop_le(out))["s3"])
    assert "[CẦN THỐNG KÊ VIÊN — diễn giải non_inferiority" in s3 and NI["note"] in s3


# ───────────────────────────── câu cỡ mẫu ─────────────────────────────
@pytest.mark.parametrize("chieu, chu", [("higher_better", "cao"), ("lower_better", "thấp")])
def test_cau_co_mau_khong_kem_la_cau_van(chieu, chu):
    """Chuỗi công thức lấy từ chính bộ tính G3 ⇒ G3 đổi chữ thì phép thử này đỏ."""
    f = G3.tinh_n_loi("rct", "NI_PROPORTION", 0.6, 0.025, 0.8, p0=0.55, margin=0.1, hypothesis_type="non_inferiority",
                      outcome_direction=chieu)["formula"]
    assert "p_test=" in f
    assert G7._cong_thuc_g3_sach(f).rstrip(". ") == (
        "công thức không kém hơn cho hai tỷ lệ (xấp xỉ chuẩn, một phía), tỷ lệ kỳ vọng 0,60 ở nhóm can thiệp và 0,55 ở "
        f"nhóm chứng, biên không kém hơn 0,10, tỷ lệ {chu} hơn là tốt hơn")


def test_loai_hieu_ung_khong_kem_co_ten_tieng_viet():
    md = _sinh(effect_type="NI_PROPORTION", effect_val=0.6)
    assert "tỷ lệ kỳ vọng ở nhóm can thiệp = 0,6" in md and "NI_PROPORTION" not in md


# ───────────────────────────── tác hại ở Tóm tắt ─────────────────────────────
def _ton_hai(out: Path) -> list:
    for ma in ("A", "B"):
        _ghi_tom_tat(out, _tom_tat_nhi_phan(primary_outcome=TH, multivariate=None, multiple_imputation=None,
                                            table1=None), f"G6_{ma}_analysis_summary.json")
    _chi_muc(out, [
        {"id": "A", "vai": "phu", "sap_muc": "§15", "mo_ta": "Tác hại: người có biến cố bất lợi, theo nhóm",
         "trang_thai": "DA_CHAY", "gate": "G6_A"},
        {"id": "B", "vai": "phu", "sap_muc": "§15", "mo_ta": "Tác hại: người có biến cố nghiêm trọng, theo nhóm",
         "trang_thai": "DA_CHAY", "gate": "G6_B"}])
    return G7.gan_ten_nhom(G7.dung_ket_cuc_phu_g6(out, ton_hai=True), TEN)


def test_tom_tat_co_dong_tac_hai_theo_nhom(tmp_path):
    dong = G7.dong_tac_hai_tom_tat_g7(_ton_hai(_de_tai(tmp_path)))
    assert len(dong) == 2 and dong[1] == ""
    assert dong[0].startswith("**Harms:** Người có biến cố bất lợi — nhóm tái khám trực tiếp: ")
    assert "7/118 (5,9%); nhóm tái khám qua điện thoại: 11/100 (11,0%). Người có biến cố nghiêm trọng — " in dong[0]
    assert dong[0].endswith(f"{G7.NHAN_DOI_CHIEU_G6}  ")


@pytest.mark.parametrize("ds", [None, [], ["**`A`** (SAP §15) — Tác hại: ngã, theo nhóm — `x.json`, n = 9  ",
                                          "[CẦN THỐNG KÊ VIÊN — chưa chạy]"]])
def test_tac_hai_chua_co_so_thi_khong_them_dong(ds):
    assert G7.dong_tac_hai_tom_tat_g7(ds) == []


@pytest.mark.parametrize("thiet_ke, co", [("rct", True), ("cohort", False)])
def test_dong_tac_hai_chi_o_tom_tat_thu_nghiem(tmp_path, thiet_ke, co):
    kq = {"da_dung": True, "nguon": "G6_analysis_summary.json", "n_total_txt": "218", "n_theo_nhom": None,
          "bien_bang1": [], "s1": [], "s2": [], "s3": [], "s5": [], "ton_hai": _ton_hai(_de_tai(tmp_path))}
    md = _sinh(ket_qua_g6=kq, design_code=thiet_ke)
    tom = md.split("**Results:**")[1].split("**Conclusions:**")[0]
    assert ("**Harms:**" in tom) is co and md.count("**Harms:**") == int(co)
    assert BN.NHAN_TOM_TAT["Harms"] == "Tác hại"


# ───────────────────────────── kết cục phụ ở Bàn luận ─────────────────────────────
def _phu(**de) -> dict:
    return {"id": "P", "vai": "phu", "sap_muc": "§8", "mo_ta": "Huyết áp tâm thu tháng 6", "trang_thai": "DA_CHAY",
            "gate": "G6_P", "uoc_luong": {"da_bien": {"variable": "nhom", "beta": 4.4478, "CI_95": [2.1427, 6.7529],
                                                    "p": 0.0002}}, **de}


def test_ban_luan_neu_ket_cuc_phu_khac_nhau(tmp_path):
    out = _de_tai(tmp_path)
    _chi_muc(out, [_phu()])
    van = " ".join(G7.cau_ket_cuc_phu_g7(out, "Lời bàn chỉ nói kết cục chính.", TEN))
    # 27/12/2026: chênh lệch giữa hai nhóm gọi là «hiệu số trung bình», không gọi là «β»
    assert van.startswith("Kết cục phụ khác nhau giữa hai nhóm: huyết áp tâm thu tháng 6 (hiệu số trung bình hiệu "
                          "chỉnh của nhóm tái khám qua điện thoại so với nhóm tái khám trực tiếp = 4,4478; 95% CI "
                          "2,1427–6,7529)."), van
    assert "đọc cùng kết cục chính" in van and G7.NHAN_DOI_CHIEU_G6 in van


def _ul(**de) -> dict:
    return {"uoc_luong": {"da_bien": {**_phu()["uoc_luong"]["da_bien"], **de}}}


@pytest.mark.parametrize("de, da_viet", [
    (_ul(p=0.2), ""), (_ul(p=None), ""), (_ul(CI_95=None), ""), (_ul(CI_95=[None, 2.0]), ""), (_ul(khong_ktc=True), ""),
    ({"vai": "nhom_con"}, ""), ({"sap_muc": "§15"}, ""), ({"trang_thai": "LOI"}, ""),
    ({}, "Riêng HUYẾT ÁP tâm thu  tháng 6 cao hơn ở nhóm điện thoại.")])
def test_ban_luan_khong_them_cau_khi_khong_dung_dieu_kien(tmp_path, de, da_viet):
    out = _de_tai(tmp_path)
    _chi_muc(out, [_phu(**de)])
    assert G7.cau_ket_cuc_phu_g7(out, da_viet, TEN) == []


@pytest.mark.parametrize("bien, ma, cau", [
    ("nhom", {"0": "a", "1": "b"}, " của nhóm `1` so với nhóm `0`"),
    ("nhom_2", {"1": "a", "2": "b"}, " của nhóm `2` so với nhóm `1`"),
    ("nhom_1", {"1": "a", "2": "b"}, " của nhóm `1` so với nhóm `2`"),
    ("nhom", {"A": "a", "B": "b"}, ""), ("nhom", {"0": "a", "1": "b", "2": "c"}, ""), ("nhom", None, "")])
def test_chieu_so_sanh_chi_ghi_khi_doc_duoc_ma_nhom(bien, ma, cau):
    assert G7._cap_nhom_so_sanh(bien, ma) == cau


# ───────────────────────────── theo đề cương ở phần chính của Kết quả ─────────────────────────────
KHOI = ["**§5 Phân tích độ nhạy:**", "",
        "**`DN1`** (SAP §9) — Phân tích ca đầy đủ — `G6_DN1_analysis_summary.json`, n = 90  ",
        "Hiệu số nguy cơ thô (nhóm A − nhóm B): RD = -0,05 (95% CI -0,12–0,02)  ", "",
        "**`DN2`** (SAP §9) — Phân tích theo đề cương — `G6_DN2_analysis_summary.json`, n = 80  ",
        "Nhóm A: 10/40 (25,0%); nhóm B: 11/40 (27,5%)  ",
        "Hiệu số nguy cơ thô (nhóm A − nhóm B): RD = -0,025 (95% CI -0,21–0,16)  ", "| Biến | OR |", "|---|---|"]


@pytest.mark.parametrize("bien", [{"margin": 0.1}, None])
def test_bai_khong_kem_giu_so_theo_de_cuong_o_phan_chinh(bien):
    chinh, phu = BN._rut_ket_qua(list(KHOI), ["| a |"], khung_bien=bien)
    van, bs = "\n".join(chinh), "\n".join(phu)
    assert ("RD = -0,025" in van) is bool(bien) and ("biên định trước Δ = 0,1" in van) is bool(bien)
    assert "RD = -0,05 " not in van and "| Biến | OR |" not in van
    assert "RD = -0,025" in bs and "| Biến | OR |" in bs


def test_khong_co_phan_tich_theo_de_cuong_thi_khong_them_khoi():
    assert BN._khoi_theo_de_cuong(KHOI[:5], 0.1) == []


def test_ban_sach_doc_bien_tu_tom_tat_g6(tmp_path, monkeypatch):
    monkeypatch.setattr(BN, "_bang_dien_giai", lambda *a: ["| a |"])
    out = _de_tai(tmp_path)
    (out / "study_meta.json").write_text(json.dumps({"study_type": "rct"}), encoding="utf-8", newline="\n")
    _ghi_tom_tat(out, _tom_tat_nhi_phan(hypothesis_interpretation=NI, ty_le=None))
    van = "\n".join(["## TIÊU ĐỀ", "Bài thử", "", "## III. KẾT QUẢ", "", "Đưa vào phân tích: 90 người.  ",
                     "90 người được đưa vào phân tích.  ", *KHOI, "", "## IV. BÀN LUẬN", "",
                     "**Tóm tắt:** cận dưới chạm biên — CHƯA chứng minh được không kém hơn.  ", "",
                     "| Kết cục | Diễn giải |", "|---|---|", "| Đạt đích | dưới biên — CHƯA chứng minh được |", ""])
    sach, _ = BN.ban_sach(van, out, "THU")
    kq = sach.split("KẾT QUẢ BỔ SUNG")[0] if "KẾT QUẢ BỔ SUNG" in sach else sach
    assert "đọc cùng phân tích chính" in kq and "RD = −0,025" in kq
    assert "— chưa chứng minh được" in sach and "CHƯA" not in sach
    assert "Đưa vào phân tích: 90 người." in sach and "90 người được đưa vào phân tích" not in sach


# ───────────────────────────── tên lặp và chữ hoa nhấn mạnh ─────────────────────────────
@pytest.mark.parametrize("vao, ra", [
    ("Nhóm tái khám qua điện thoại (tái khám qua điện thoại) là nhóm thử", "Nhóm tái khám qua điện thoại là nhóm thử"),
    ("nhóm chứng (tái khám trực tiếp)", "nhóm chứng (tái khám trực tiếp)")])
def test_ten_nhom_khong_lap_trong_ngoac(vao, ra):
    assert BN._chuan_thuat_ngu(vao, "rct") == ra


@pytest.mark.parametrize("vao, ra", [
    ("| dưới biên — CHƯA chứng minh được | KHÔNG đạt |", "| dưới biên — chưa chứng minh được | KHÔNG đạt |"),
    ("kết quả KHÔNG đủ căn cứ", "kết quả không đủ căn cứ"), ("Nhóm KHÔNG DÙNG thuốc", "Nhóm KHÔNG DÙNG thuốc"),
    ("mã CHƯA RÕ", "mã CHƯA RÕ")])
def test_ha_chu_hoa_nhan_manh_ca_trong_bang(vao, ra):
    assert BN._HOA_NHAN_MANH.sub(BN._ha_nhan_manh, vao) == ra


# ───────────────────────────── đồ gá giả lập ─────────────────────────────
def test_kich_ban_khong_kem_khong_con_chu_cua_thu_nghiem_tin_nhan():
    import gia_lap_bien_the_kho as KHO

    k = KHO.kich_ban_kho()["rct_khong_kem"]
    g1, hs = k["pi"]["G1"], k["ho_so_tron_vong"]
    chu = json.dumps([g1["inclusion_criteria"], g1["exclusion_criteria"], g1["stopping_rescue_rules"],
                      k["bien_so"]["bo_bien"], hs["dien_giai"]["muc_4"], hs["dac_ta_G10"]["ppi_plan"]],
                     ensure_ascii=False)
    assert "tin nhắn" not in chu and "kiểm chéo" not in chu and "{ni_ham_y}" in hs["dien_giai"]["muc_5"]
