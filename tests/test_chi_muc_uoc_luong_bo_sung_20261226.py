# -*- coding: utf-8 -*-
"""Chỉ mục và trang kết quả G6 nói đủ, nói đúng con số của mọi phân tích (26/12/2026).

Đọc chỉ mục của một lượt chạy trọn kế hoạch phân tích lộ các lỗi mà mỗi test dưới đây khoá:
  • phân tích bổ sung chỉ để lại tên khoá: cột ước lượng trống, biểu đồ thiếu dòng;
  • phân tích phụ loại bổ sung có p mà không mang nhãn thăm dò ở chỉ mục lẫn bản thảo;
  • ô dài bị cắt giữa một con số và mất luôn nhãn thăm dò;
  • lượt có hai tỷ lệ chỉ in tỷ lệ đầu, không nói của câu hỏi nào;
  • cận 0,996 in thành «1,00»; p làm tròn về 0 in «p = 0» hoặc để ô chờ người;
  • hàng của bản thảo có p kèm dấu in thì ước lượng in dấu chấm («2.345»), đọc thành hơn hai nghìn;
  • biểu đồ chép nguyên câu mô tả của kế hoạch làm nhãn, trục 0,2–5 dồn mọi điểm vào một chỗ;
  • đề tài khảo sát nhiều yếu tố có nhiều ô cùng in «PR hiệu chỉnh» mà không nói của biến nào;
  • «VIF lớn nhất» nhỏ hơn VIF của biến giả ngay trong bảng; trang in cả ô rất ít người mà không nói là bản nội bộ;
  • trang kết quả của phân tích bổ sung chỉ là một khối JSON cắt ở ký tự 20.000;
  • bảng của mô hình chỉ có phơi nhiễm ghi cột «OR hiệu chỉnh»; câu số cụm in hai lần; bảng gán đa trị lặp y nguyên
    bảng ca đủ dữ liệu khi không ai thiếu số;
  • hai ngưỡng thang đo treo nhãn chưa đối chiếu nguyên văn.

Mẫu G6 ở `fixtures/g7_khoi_bo_sung/` sinh bằng bộ máy thật trên DỮ LIỆU TỔNG HỢP; không PII.
"""
from __future__ import annotations

import copy
import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "tools") not in sys.path:
    sys.path.insert(0, str(ROOT / "tools"))

import chay_sap_g6 as CS  # noqa: E402
import g7_quality_gate as G7Q  # noqa: E402
import gia_dinh_mo_hinh as GD  # noqa: E402
import khung_bieu_bang as KBB  # noqa: E402
import kiem_tin_cay_thang_do as KTC  # noqa: E402
import pha_phat_trien_cong_cu as PPT  # noqa: E402
import phan_tich_sap_bo_sung as PSB  # noqa: E402
import run_g7_auto as G7  # noqa: E402

MAU = json.loads((ROOT / "tests/fixtures/g7_khoi_bo_sung/mau_g6_tong_hop.json").read_text(encoding="utf-8"))
BO_SUNG = sorted(k for k, t in MAU.items() if "loai_bo_sung" in t)


def _u(ma: str, **cau_hinh) -> dict:
    t = copy.deepcopy(MAU[ma])
    t["dac_ta_phan_tich"]["cau_hinh"].update(cau_hinh)
    return CS._tom_tat_uoc_luong(t, {})


def _chi_muc(*muc: dict) -> dict:
    ket = [{"trang_thai": "DA_CHAY", "sap_muc": "§5", "mo_ta": x["id"], "gate": f"G6_{x['id']}", **x} for x in muc]
    dt = [{"id": x["id"], "vai": x["vai"], "tham_so": {}} for x in ket]
    return {"study": "THU", "luc": "2026-12-26", "dac_ta": {"tep": "a", "dau": "b", "duyet": "DA_DUYET"},
            "du_lieu_khoa": {"sha256": "0" * 64}, "kiem_cheo": False, "phan_tich": ket,
            "da_so_sanh": CS.khoi_da_so_sanh({"phuong_phap": "khong", "so_ket_cuc_chinh": 1}, dt, ket)}


def _hang(md: str, id_: str) -> list[str]:
    (d,) = [x for x in md.splitlines() if x.startswith(f"| {id_} |")]
    return [o.strip() for o in d.strip("|").split("|")]


# ── ước lượng của phân tích bổ sung ──────────────────────────────────────────────────────────────────────────────
def test_bang_tom_phu_dung_danh_sach_loai():
    assert set(PSB.TOM_CHI_MUC) == set(PSB.LOAI)


@pytest.mark.parametrize("ma", BO_SUNG)
def test_moi_loai_co_cau_uoc_luong_va_khu_hoi_json(ma):
    u = _u(ma)
    chu = CS.dinh_dang_uoc_luong(u)
    assert re.search(r"\d", chu) and "None" not in chu and "nan" not in chu.lower(), chu
    assert chu.startswith("n = ") or chu[0].upper() == chu[0]
    # G7 tính lại ước lượng từ tóm tắt rồi so bằng với chỉ mục đã qua JSON ⇒ phải khứ hồi đúng
    assert json.loads(json.dumps(u)) == u


@pytest.mark.parametrize("ma, mong", [
    ("thu_tu", "OR chung hiệu chỉnh, mức 2: 0,80 (KTC 95% 0,63–1,01); p = 0,061; gán đa trị m = 20: 0,80 "
               "(KTC 95% 0,64–1,02); p = 0,066"),
    ("firth", "OR hiệu chỉnh, phạt Firth (mỗi 15 đơn vị) 0,92 (KTC 95% 0,86–0,98); p = 0,008"),
    ("trong_so", "OR chung hiệu chỉnh có trọng số khảo sát (mỗi 15 đơn vị) 0,91 (KTC 95% 0,87–0,96); p < 0,001; tỷ lệ "
                 "có trọng số 81,0% (KTC 95% 78,4–83,5)"),
    ("trung_gian", "Tác động gián tiếp (mỗi 15 đơn vị) -0,036 (KTC 95% -0,045 đến -0,028); trực tiếp 0,017 (KTC 95% "
                   "0,006–0,028); chung -0,019 (KTC 95% -0,029 đến -0,010)"),
    ("poisson_chia_nhom", "PR hiệu chỉnh, nhóm 2 so với nhóm 1: 1,10 (KTC 95% 0,80–1,49); p = 0,548; nhóm 3: 1,10 "
                          "(KTC 95% 0,85–1,41); p = 0,446; nhóm 4: 1,26 (KTC 95% 0,94–1,68); p = 0,113; 4 nhóm thay "
                          "cho đường thẳng, n = 287"),
    ("tin_cay", "Cronbach α: A 0,89; B 0,92; C 0,93; D 0,80; E 0,75; G 0,89"),
    ("bang_cheo", "n = 150; mức 0: 39,3%; mức 1: 39,3%; mức 2: 21,3%"),
    ("vif", "GVIF lớn nhất 1,13 (`nhom_doi_tuong`); VIF lớn nhất của biến còn lại 1,31 (`so_nhom_ha_glucose`)"),
])
def test_cau_uoc_luong(ma, mong):
    assert CS.dinh_dang_uoc_luong(_u(ma)) == mong


def test_uoc_luong_cua_phoi_nhiem_do_bang_so_noi_ro_cho_moi_bao_nhieu_don_vi(tmp_path, monkeypatch):
    """Tỷ số cho mỗi k đơn vị mà chỉ mục không nói k thì đọc thành mỗi một đơn vị."""
    od = {"model": "ordinal_logit_po", "results": [{"variable": "x", "OR_adj": 0.7, "CI_95": [0.6, 0.8], "p": 0.0}]}
    dt = {"group": "x", "covariates": ["z"]}
    u15 = CS._tom_tat_uoc_luong({"ordinal": {**od, "don_vi_phoi_nhiem": {"cot": "x", "don_vi": 15}},
                                 "dac_ta_phan_tich": dt}, {})
    u1 = CS._tom_tat_uoc_luong({"ordinal": od, "dac_ta_phan_tich": dt}, {})
    assert CS.dinh_dang_uoc_luong(u15).startswith("OR chung hiệu chỉnh (mỗi 15 đơn vị) 0,70 (KTC 95% 0,60–0,80)")
    assert CS.dinh_dang_uoc_luong(u1).startswith("OR chung hiệu chỉnh 0,70 (KTC 95% 0,60–0,80)")
    ve = {}
    monkeypatch.setattr(KBB, "ve_hinh", lambda kh, p, du_lieu: ve.update(kh.dac_ta))
    a, b = ({"id": k, "vai": "do_nhay", "uoc_luong": u} for k, u in (("a", u15), ("b", u1)))
    assert CS.ve_forest_g6(_chi_muc(a, {**a, "id": "c"}), tmp_path) and "(mỗi 15 đơn vị)" in ve["truc_x"]
    assert CS.ve_forest_g6(_chi_muc(a, b), tmp_path) and "[OR chung hiệu chỉnh (mỗi 15 đơn vị)]" in ve["nhan"][0]


def test_moi_o_noi_ro_uoc_luong_cua_bien_nao(tmp_path, monkeypatch):
    """Đề tài khảo sát nhiều yếu tố lấy yếu tố đầu làm `group`: nhiều dòng cùng in «PR hiệu chỉnh» mà không nói là của
    yếu tố nào, nên đọc thành hiệu ứng chính."""
    u = {"poisson_pr": {"PR_adj": 1.2, "CI_95": [1.1, 1.3], "p": 0.004}, "don_vi_phoi_nhiem": 5}
    a, b = ({"id": k, "vai": "do_nhay", "uoc_luong": u, "bien": v} for k, v in (("dn8", "gio_ngu"), ("dn9", "di_bo")))
    cm = _chi_muc(a, b, {"id": "vif", "vai": "phu", "uoc_luong": _u("vif")})
    cm["nhan_bien"] = {"gio_ngu": "Giấc ngủ (giờ)", "di_bo": "Quãng đường đi bộ (km), tính từ máy đếm bước đeo tay"}
    md = CS.md_chi_muc(cm)
    assert _hang(md, "dn8")[5].startswith("`gio_ngu`: PR hiệu chỉnh (mỗi 5 đơn vị) 1,20 (KTC 95% 1,10–1,30)")
    assert not _hang(md, "vif")[5].startswith("`")
    assert "bảng đầy đủ. `gio_ngu`: Giấc ngủ (giờ); `di_bo`: Quãng đường đi bộ (km), tính từ" in md
    assert "*Biến:*" not in CS.md_chi_muc(_chi_muc({"id": "vif", "vai": "phu", "uoc_luong": _u("vif")}))
    ve = {}
    monkeypatch.setattr(KBB, "ve_hinh", lambda kh, p, du_lieu: ve.update(kh.dac_ta))
    assert CS.ve_forest_g6(cm, tmp_path) and [x.split(" [")[1] for x in ve["nhan"]] == [
        "PR hiệu chỉnh (mỗi 5 đơn vị) của giấc ngủ (giờ)]", "PR hiệu chỉnh (mỗi 5 đơn vị) của quãng đường đi bộ]"]
    cm = _chi_muc(a, {**a, "id": "dn10"})
    assert CS.ve_forest_g6(cm, tmp_path) and ve["truc_x"] == "PR hiệu chỉnh (mỗi 5 đơn vị) của gio_ngu (KTC 95%)"


_HIEU_UNG = {"poisson_pr": {"PR_adj": 1.2, "CI_95": [1.1, 1.3]}}


@pytest.mark.parametrize("ts, u, mong", [
    ({"group": "a"}, _HIEU_UNG, "a"), ({"group": "a"}, {"nhi_thuc_am": {"irr": 1.2}}, "a"),
    ({"cau_hinh": {"group": "a"}}, "poisson_chia_nhom", "a"), ({"cau_hinh": {"x": "a"}}, "firth", "a"),
    ({"cau_hinh": {"x": "a"}}, "trung_gian", "a"), ({"cau_hinh": {"x": "a", "y": "b"}}, "tuong_quan", "a"),
    # ô mở đầu bằng tỷ lệ, chỉ số đo lường, p của chẩn đoán hay câu tóm: không phải hiệu ứng của biến nào
    ({"group": "a", "ty_le": ["y"]}, {"ty_le": [{"cot": "y", "ty_le": 80.0, "n": 9}]}, None),
    ({"cau_hinh": {"x": "a"}}, "vif", None), ({"cau_hinh": {"x": "a"}}, "chan_doan_logistic", None),
    ({}, _HIEU_UNG, None), (None, None, None)])
def test_chi_hieu_ung_moi_mang_ten_bien(ts, u, mong):
    assert CS.bien_cua_uoc_luong(ts, _u(u) if isinstance(u, str) else u) == mong


def test_ty_le_co_trong_so_dung_dau_o_thi_o_khong_mang_ten_phoi_nhiem():
    """Lượt tính cả người bỏ về mở đầu ô bằng TỶ LỆ của kết cục; cấu hình của nó vẫn có phơi nhiễm `x`."""
    t = copy.deepcopy(MAU["trong_so"])
    ts = {"cau_hinh": t["dac_ta_phan_tich"]["cau_hinh"]}
    assert CS.bien_cua_uoc_luong(ts, CS._tom_tat_uoc_luong(t, {})) == ts["cau_hinh"]["x"]
    del t["bo_sung"]["svyolr"]
    assert CS.bien_cua_uoc_luong(ts, CS._tom_tat_uoc_luong(t, {})) is None


def test_tuong_quan_noi_ro_voi_bien_nao():
    assert CS.dinh_dang_uoc_luong(_u("tuong_quan", x="a", y="b")).startswith("Spearman ρ với b 0,66 (KTC 95% ")


def test_vif_lon_nhat_khong_lam_nguoi_doc_tuong_ca_bien_gia():
    """Bảng có biến giả VIF 2,40 mà chỉ mục ghi «VIF lớn nhất 1,30»: số đó chỉ của các biến không có GVIF."""
    co = PSB.tom_chi_muc("vif", {"vif": {"a_2": 2.4, "b": 1.3}, "gvif": {"a": {"gvif": 1.2}}}, {})["chu"]
    khong = PSB.tom_chi_muc("vif", {"vif": {"b": 1.3}}, {})["chu"]
    assert co == "GVIF lớn nhất 1,20 (`a`); VIF lớn nhất của biến còn lại 1,30 (`b`)"
    assert khong == "VIF lớn nhất 1,30 (`b`)"


def test_so_hai_phan_vi_khong_gan_don_vi():
    ch = {"x": "a", "x_don_vi": 15, "covariates": ["c"], "z": "b", "z_don_vi": 10}
    x = {"uoc_luong": 0.5, "ci_95": [0.4, 0.6], "p": 0.0}
    dong = lambda b: PSB.tom_chi_muc("thu_tu", b, ch)["dong"][0]["nhan"]  # noqa: E731
    assert dong({"bien_the": "rcs", "or_p75_so_p25": x}) == "OR chung hiệu chỉnh, phân vị 75 so với phân vị 25"
    assert dong({"bien_the": "phan_vi", "nhom_phan_vi": {"Q2": x}}) == "OR chung hiệu chỉnh, Q2"
    assert dong({"bien_the": "tuong_tac", "tuong_tac": x}) == (
        "tương tác, tỷ số của hai OR (mỗi 15 đơn vị của a, mỗi 10 đơn vị của b)")


def test_phan_tich_nhan_to_co_cau_o_chi_muc():
    chu = CS.dinh_dang_uoc_luong(CS._tom_tat_uoc_luong(copy.deepcopy(MAU["efa_cfa"]), {}))
    assert "nhân tố theo phân tích song song" in chu and "CFI" in chu and "RMSEA" in chu


def test_phan_tich_khong_chay_thi_khong_bia_uoc_luong():
    assert PSB.tom_chi_muc("firth", {"khong_chay": {"ma": "x", "ly_do": "y"}}, {}) == {
        "dong": [], "chu": None, "co_p": False}
    assert PSB.tom_chi_muc("loai_la", {"n": 3}, {})["dong"] == []


# ── p và nhãn thăm dò ────────────────────────────────────────────────────────────────────────────────────────────
def _nhieu_muc(bien_the: str | None = None) -> dict:
    t = copy.deepcopy(MAU["thu_tu"])
    t["bo_sung"]["bien_the"] = bien_the or t["bo_sung"]["bien_the"]
    x = t["bo_sung"]["x"]
    goc = next(iter(x.values()))
    ten = t["dac_ta_phan_tich"]["cau_hinh"]["x"]
    t["bo_sung"]["x"] = {f"{ten}_{k}": {**goc, "p": 0.01 * k} for k in range(2, 8)}
    t["bo_sung"].pop("mi", None)
    t["bo_sung"]["tham_chieu"] = {ten: "1"}
    return CS._tom_tat_uoc_luong(t, {})


@pytest.mark.parametrize("ma, p, co", [("firth", 0.007992, True), ("trung_gian", None, False), ("ppo", None, False),
                                       ("don_bien", None, True), ("chan_doan_logistic", None, False),
                                       ("poisson_chia_nhom", None, True), ("ty_le_khau", None, False)])
def test_p_dai_dien_va_co_p(ma, p, co):
    u = _u(ma)
    assert CS.p_chinh(u) == (None if p is None else pytest.approx(p, abs=1e-5)) and CS.co_p_so_sanh(u) is co


def test_ty_le_co_trong_so_khong_bi_doc_thanh_gia_tri_p():
    """`ty_le_chinh.p` của nguồn là TỶ LỆ 0,81: không được thành p của phép so."""
    t = copy.deepcopy(MAU["trong_so"])
    del t["bo_sung"]["svyolr"]
    u = CS._tom_tat_uoc_luong(t, {})
    assert CS.p_chinh(u) is None and CS.co_p_so_sanh(u) is False
    assert CS.dinh_dang_uoc_luong(u) == "Tỷ lệ có trọng số 81,0% (KTC 95% 78,4–83,5)"


def test_yeu_to_nhieu_muc_van_la_tham_do_con_chan_doan_thi_khong():
    cm = _chi_muc({"id": "yt", "vai": "phu", "uoc_luong": _nhieu_muc()},
                  {"id": "cd", "vai": "phu", "uoc_luong": _u("chan_doan_logistic")},
                  {"id": "dn", "vai": "do_nhay", "uoc_luong": _u("firth")},
                  {"id": "db", "vai": "nhom_con", "uoc_luong": _u("don_bien")})
    assert cm["da_so_sanh"]["tham_do"] == ["db", "yt"]
    md = CS.md_chi_muc(cm)
    o = _hang(md, "yt")
    assert o[1] == "phụ" and o[3] == "đã chạy"
    assert "… (đủ ở tệp của phân tích)" in o[5] and o[5].endswith("*thăm dò*"), "ô bị cắt vẫn giữ nhãn"
    assert "thăm dò" not in _hang(md, "cd")[5] and "thăm dò" not in _hang(md, "dn")[5]
    assert o[5].startswith("OR chung hiệu chỉnh, mức 2 so với mức 1: 0,80")


def test_cong_g6_dem_ca_phan_tich_bo_sung_co_nhieu_p():
    cm = _chi_muc({"id": "yt", "vai": "phu", "uoc_luong": _nhieu_muc()})
    dat, ct = CS.cham_da_so_sanh(None, [], cm)
    assert dat is not True, ct  # SAP §8 chưa đọc được mà có p ⇒ không được coi là «không có kiểm định»


@pytest.mark.parametrize("chu", ["a 1,40 (KTC 95% 0,90–2,20); " * 12, "x " * 300, "ý một · ý hai · " * 40])
def test_cat_gon_khong_cat_giua_con_so(chu):
    chu = chu.strip()
    ra = CS._cat_gon(chu)
    than, _, duoi = ra.partition("; … (đủ ở tệp của phân tích)")
    assert _ and not duoi and len(than) <= 160 and chu.startswith(than)
    assert not chu[len(than):len(than) + 1].isalnum()
    assert CS._cat_gon("ngắn") == "ngắn"


# ── khoảng tin cậy, tỷ lệ nhiều cột, p nhỏ ───────────────────────────────────────────────────────────────────────
@pytest.mark.parametrize("ci, mong", [
    ([0.412, 0.996], " (KTC 95% 0,412–0,996)"), ([1.0042, 1.75], " (KTC 95% 1,004–1,750)"),
    ([0.6, 0.8], " (KTC 95% 0,60–0,80)"), ([0.5, 1], " (KTC 95% 0,50–1,00)"), ([None, 1.2], ""), (None, "")])
def test_can_lam_tron_thanh_mot_thi_in_ba_chu_so(ci, mong):
    assert CS._ktc(ci) == mong


def test_luot_nhieu_ty_le_in_du_tung_cot_kem_ten():
    tl = [{"cot": f"g{k}", "n": 400, "ty_le": 0.8 + k / 100, "CI_95": [0.7 + k / 100, 0.9]} for k in range(8)]
    u = CS._tom_tat_uoc_luong({"n_total": 400, "ty_le": tl}, {})
    chu = CS.dinh_dang_uoc_luong(u)
    assert chu.startswith("Tỷ lệ `g0`: 80,0% (KTC 95% 70,0–90,0); n = 400; `g1`: 81,0%") and "`g7`: 87,0%" in chu
    mot = CS._tom_tat_uoc_luong({"n_total": 400, "ty_le": tl[:1]}, {})
    assert CS.dinh_dang_uoc_luong(mot) == "Tỷ lệ 80,0% (KTC 95% 70,0–90,0); n = 400"


def test_cum_giong_nhau_gom_mot_dong():
    nk = {"cot": "lop", "quy_tac": {"thieu_ma": "cum_rieng"}, "n": 300, "so_cum": 30, "co_cum_lon_nhat": 12,
          "so_thieu_ma": 0, "kich_hoat": False, "ly_do": [], "sai_so_chuan": "vững theo cụm «lop»"}
    md = CS.md_quy_tac_cum([{"id": k, "uoc_luong": {"quy_tac_cum": nk}} for k in ("a", "b", "c")]
                           + [{"id": "d", "uoc_luong": {"quy_tac_cum": {**nk, "so_cum": 25}}}, {"id": "e"}])
    dong = [x for x in md if x.startswith("- ")]
    assert len(dong) == 2 and dong[0].startswith("- **a, b, c**: ") and dong[1].startswith("- **d**: ")


@pytest.mark.parametrize("p, mong", [(0.0, "p < 0,001"), (0.0004, "p < 0,001"), (0.0312, "p = 0,0312"),
                                     (None, "p = —")])
def test_bang_gia_dinh_khong_in_p_bang_0(p, mong):
    assert GD._chu_p(p) == mong


def test_bang_gia_dinh_nhanh_vi_pham_cung_in_theo_nguong():
    (k, *_) = GD._n_cua_1({"shapiro": {"W": 0.812, "p": 0.0}, "phan_bo_so_chu_ky": {"3": 9}})
    assert k["ket_qua"] == "vi_pham" and "p < 0,001" in json.dumps(k, ensure_ascii=False)


# ── biểu đồ ──────────────────────────────────────────────────────────────────────────────────────────────────────
def test_bieu_do_co_dong_bo_sung_va_do_nhay_gan_da_tri_lay_so_gop(tmp_path, monkeypatch):
    ve = {}
    monkeypatch.setattr(KBB, "ve_hinh", lambda kh, p, du_lieu: ve.update(nhan=kh.dac_ta["nhan"], **du_lieu))
    t = copy.deepcopy(MAU["thu_tu"])
    x = next(iter(t["bo_sung"]["x"].values()))
    t["dac_ta_phan_tich"]["cau_hinh"] |= {"x": "phoi_nhiem", "x_phan_loai": False}
    t["bo_sung"] |= {"bien_the": "thuong", "x": {"phoi_nhiem": {**x, "uoc_luong": 0.70, "ci_95": [0.60, 0.80]}}}
    t["bo_sung"]["mi"]["x"] = {"phoi_nhiem": {**x, "uoc_luong": 0.75, "ci_95": [0.65, 0.85]}}
    u = CS._tom_tat_uoc_luong(t, {})
    cm = _chi_muc({"id": "phu1", "vai": "phu", "uoc_luong": u}, {"id": "dn1", "vai": "do_nhay", "uoc_luong": u},
                  {"id": "yt", "vai": "phu", "uoc_luong": _nhieu_muc()},
                  {"id": "pn", "vai": "phu", "uoc_luong": _nhieu_muc("thuong")},  # không mức nào đại diện
                  {"id": "tl", "vai": "mo_ta", "uoc_luong": _u("ty_le_huu_han")})
    assert CS.ve_forest_g6(cm, tmp_path)
    assert ve["uoc_luong"] == [0.70, 0.75] and ve["duoi"] == [0.60, 0.65]
    assert len(ve["nhan"]) == 2


_DAI = ("Phép thứ hai (cách một, cách hai, k = 20) cho các biến loại một, biến loại hai giữ nguyên; làm từng phần rồi "
        "gộp lại")


@pytest.mark.parametrize("mo_ta, mong", [
    ("Mô hình thô", "Mô hình thô"),
    (_DAI, "Phép thứ hai (cách một, cách hai, k = 20) cho các biến loại một, biến loại hai giữ nguyên (PT9)"),
    ("Quy tắc mẫu (điều kiện thứ nhất kèm điều kiện thứ hai, gộp các nhóm nhỏ, ngưỡng đặt trước khi có số) rồi chạy",
     "Quy tắc mẫu (PT9)"),
    ("chữ " * 30, "chữ " * 21 + "chữ … (PT9)")])
def test_ten_tren_hinh_rut_ve_y_dau_khong_cat_trong_ngoac(mo_ta, mong):
    assert CS._ten_tren_hinh(mo_ta.strip(), "PT9") == mong


def test_thuoc_do_cua_da_so_dong_len_ten_truc(tmp_path, monkeypatch):
    ve = {}
    monkeypatch.setattr(KBB, "ve_hinh", lambda kh, p, du_lieu: ve.update(kh.dac_ta))

    def muc(k, khoa):
        return {"id": f"P{k}", "vai": "do_nhay", "uoc_luong": {khoa: {"OR_adj": 0.8, "CI_95": [0.7, 0.9]}}}

    cm = _chi_muc(*[muc(k, "thu_tu") for k in range(4)], muc(4, "da_bien"))
    assert CS.ve_forest_g6(cm, tmp_path)
    assert ve["truc_x"].startswith("OR chung hiệu chỉnh; dòng khác thước đo ghi trong ngoặc vuông")
    assert [("[" in x) for x in ve["nhan"]] == [False] * 4 + [True] and ve["nhan"][4].endswith("[OR hiệu chỉnh]")
    cm = _chi_muc(*[muc(k, "thu_tu") for k in range(3)], muc(3, "da_bien"), muc(4, "da_bien"))
    assert CS.ve_forest_g6(cm, tmp_path) and ve["truc_x"] == "Tỷ số (KTC 95%)" and all("[" in x for x in ve["nhan"])


@pytest.mark.parametrize("ma, thuoc_do", [("hon_hop", "OR chung hiệu chỉnh (mỗi 15 đơn vị)"),
                                          ("trong_so", "OR chung hiệu chỉnh (mỗi 15 đơn vị)"),
                                          ("firth", "OR hiệu chỉnh (mỗi 15 đơn vị)")])
def test_thuoc_do_tren_hinh_khong_kem_cach_uoc_luong(ma, thuoc_do):
    assert CS._ty_so_bo_sung(_u(ma), "do_nhay")[0] == thuoc_do


def test_truc_bieu_do_thu_ve_nua_den_hai_khi_moi_khoang_nam_gon():
    assert KBB._pham_vi_forest_log({"uoc_luong": [0.8], "duoi": [0.6], "tren": [0.9]})[:2] == (0.5, 2)
    assert KBB._pham_vi_forest_log({"uoc_luong": [0.8], "duoi": [0.4], "tren": [0.9]})[:2] == (0.2, 5)
    assert KBB._pham_vi_forest_log({})[:2] == (0.2, 5)


# ── trang kết quả của từng phân tích bổ sung ─────────────────────────────────────────────────────────────────────
@pytest.mark.parametrize("ma", BO_SUNG)
def test_trang_ket_qua_co_bang_doc_duoc_va_du_so_nguyen_van(ma):
    t = MAU[ma]
    md = PSB.md_ket_qua("THU", "G6_x", t["loai_bo_sung"], t["bo_sung"], t["dac_ta_phan_tich"])
    tren, duoi = md.split("## Số nguyên văn")
    assert "⟦" not in tren and "đối chiếu G6" not in tren and "Chưa dựng được bảng" not in tren
    assert "|---|" in tren or re.search(r"\d,\d", tren), tren
    cau = [d for d in tren.splitlines() if d[:1].isalpha()]
    assert all(d.rstrip()[-1] in ".:;)" for d in cau), [d[-60:] for d in cau if d.rstrip()[-1] not in ".:;)"]
    assert json.loads(duoi.split("```json")[1].split("```")[0]) == t["bo_sung"], "số nguyên văn không bị cắt"
    assert "Cần bác sĩ kiểm chứng" in md and f"- {PSB.NOI_BO}" in tren


def test_chi_muc_noi_ro_la_ban_noi_bo_chua_che_o_nho():
    """Trang in cả ô rất ít người: chép thẳng ra báo cáo thì quy tắc công bố của SAP không được áp."""
    assert PSB.NOI_BO in CS.md_chi_muc(_chi_muc({"id": "vif", "vai": "phu", "uoc_luong": _u("vif")}))


def test_so_nguyen_van_dai_khong_bi_cat():
    """Bản cũ cắt khối JSON ở ký tự 20.000 mà không báo: số sau chỗ cắt không truy được từ trang kết quả."""
    kq = {**MAU["firth"]["bo_sung"], "vet": [f"hàng {k}" for k in range(3000)]}
    md = PSB.md_ket_qua("THU", "G6_x", "firth", kq, None)
    assert json.loads(md.split("```json")[1].split("```")[0]) == kq and "Cần bác sĩ kiểm chứng" in md


def test_trang_ket_qua_canh_bao_thanh_cau_va_khong_chay_noi_ro_ly_do():
    t = copy.deepcopy(MAU["hon_hop"])
    t["bo_sung"]["canh_bao"] = ["ước lượng ở biên"]
    md = PSB.md_ket_qua("THU", "G6_x", "hon_hop", t["bo_sung"], t["dac_ta_phan_tich"])
    assert "*Cảnh báo gắn với số ở trên:* ước lượng ở biên" in md and "[CẦN THỐNG KÊ VIÊN" not in md
    md = PSB.md_ket_qua("THU", "G6_x", "firth", {"khong_chay": {"ma": "x", "ly_do": "dưới mức đã định"}}, {})
    assert "Không chạy, theo điều kiện SAP định trước: dưới mức đã định." in md


def test_trang_ket_qua_khong_dung_duoc_bang_van_con_so(monkeypatch):
    def hong(*_a, **_k):
        raise KeyError("x")

    monkeypatch.setattr(G7, "_khoi_bo_sung_g6", hong)
    md = PSB.md_ket_qua("THU", "G6_x", "firth", MAU["firth"]["bo_sung"], None)
    assert "Chưa dựng được bảng cho loại này (KeyError" in md and '"quy_tac": "firth"' in md


@pytest.mark.parametrize("ma", ["thu_tu", "hon_hop", "firth", "trong_so", "poisson_chia_nhom"])
def test_cot_uoc_luong_chi_ghi_hieu_chinh_khi_co_hiep_bien(ma):
    t = copy.deepcopy(MAU[ma])
    ten = "PR" if ma == "poisson_chia_nhom" else "OR"
    co = "\n".join(G7._khoi_bo_sung_g6(t, "x", "G6_x"))
    t["dac_ta_phan_tich"]["cau_hinh"]["covariates"] = []
    khong = "\n".join(G7._khoi_bo_sung_g6(t, "x", "G6_x"))
    assert f"| {ten} hiệu chỉnh |" in co and "hiệu chỉnh |" not in khong and f"| {ten} |" in khong


def test_mo_hinh_thu_tu_chi_co_phoi_nhiem_ghi_or():
    mh = {"model": "ordinal_logit_po", "n": 500, "results": [
        {"variable": "phoi_nhiem", "OR_adj": 0.7, "CI_95": [0.6, 0.8], "p": 0.0}]}
    for hiep_bien, cot in (([], "| Biến | OR | 95% CI | p |"), (["z"], "| Biến | OR hiệu chỉnh | 95% CI | p |")):
        tt = {"ordinal": mh, "dac_ta_phan_tich": {"covariates": hiep_bien}, "n_total": 500}
        assert cot in "\n".join(G7._khoi_mac_dinh_g6(tt, "G6_x_analysis_summary.json", "G6_x", {}))


def test_cau_so_cum_in_dung_mot_lan():
    t = copy.deepcopy(MAU["tuong_quan_2"])
    t["quy_tac_cum"] = {"cot": "lop", "quy_tac": {}, "n": 90, "so_cum": 30, "co_cum_lon_nhat": 7, "so_thieu_ma": 0,
                        "kich_hoat": False, "ly_do": [], "cach_ktc": "khoảng tin cậy bootstrap, mỗi lần lấy lại cả cụm"}
    khoi = G7._khoi_mac_dinh_g6(t, "G6_x_analysis_summary.json", "G6_x", {})
    assert sum(x.startswith("Cụm «lop»") for x in G7._them_cau_cum_g6(khoi, t)) == 1
    assert sum(x.startswith("Cụm «lop»") for x in G7._them_cau_cum_g6(["Khối khác"], t)) == 1


@pytest.mark.parametrize("thieu, co_bang", [(0, False), (12, True)])
def test_gan_da_tri_khong_ai_thieu_so_thi_khong_lap_bang(thieu, co_bang):
    t = copy.deepcopy(MAU["thu_tu"])
    t["bo_sung"]["mi"]["so_dong_co_thieu"] = thieu
    chu = "\n".join(G7._khoi_bo_sung_g6(t, "x", "G6_x"))
    assert chu.count("| `noicutru_2` |") == 1 + co_bang and ("không đổi gì" in chu) is not co_bang
    assert ("gán đa trị" in CS.dinh_dang_uoc_luong(CS._tom_tat_uoc_luong(t, {}))) is co_bang


# ── p làm tròn về 0 ở bản thảo ───────────────────────────────────────────────────────────────────────────────────
def test_p_lam_tron_ve_0_in_theo_nguong_o_ban_thao_va_cong():
    assert G7.hien_so_g6(G7._p_g6(0.0)) == "< 0,001" == G7Q.so_p_ban_thao(0.0)
    assert G7.hien_so_g6(f"p = {G7._p_g6(0.0)}") == "p < 0,001" and "[CẦN" not in G7._p_g6(0.0)
    assert G7.hien_so_g6(G7._p_g6(0.0004)) == "0,0004" == G7Q.so_p_ban_thao(0.0004)


@pytest.mark.parametrize("p", [0.0, 0.00145, 0.0145])
def test_hang_co_p_kem_dau_in_van_viet_dau_phay_thap_phan(p):
    """Số kèm dấu in đổi sang dấu phẩy trước, dòng mất bằng chứng «máy viết dấu chấm thập phân» ⇒ OR từng in «2.345»,
    người đọc Việt hiểu là hơn hai nghìn. Số máy đã nhóm nghìn ở dòng KHÁC thì giữ."""
    ra = G7.hien_so_g6(f"| `nhom` | 2.345 | 1.234–4.567 | {G7._p_g6(p)} |\n| Chi phí gia tăng | 712.345 |")
    assert ra.startswith("| `nhom` | 2,345 | 1,234–4,567 | ") and ra.endswith("| Chi phí gia tăng | 712.345 |")


def test_tu_kiem_chi_nhan_nguong_khi_tep_g6_co_p_bang_0():
    assert G7.kiem_so_trich_g6("| nhom | < 0,001 |", '{"p": 0.0}') == []
    assert G7.kiem_so_trich_g6(f"p = {G7._p_g6(0.0)}", '{"p": 0.0}') == []
    assert G7.kiem_so_trich_g6("| nhom | < 0,001 |", '{"p": 0.0312}') == ["0,001"]
    assert G7.kiem_so_trich_g6("tỷ lệ 0,001", '{"p": 0.0}') == ["0,001"], "chỉ nhận ở dạng ngưỡng «< 0,001»"


# ── ngưỡng thang đo đã đối chiếu toàn văn ────────────────────────────────────────────────────────────────────────
def test_nguong_thang_do_neu_nguon_khong_con_nhan_cho_doi_chieu():
    r = np.random.default_rng(7)
    thap = pd.DataFrame(r.integers(1, 6, (120, 4)), columns=list("abcd"))
    goc = r.integers(1, 6, 120)
    cao = pd.DataFrame({k: goc for k in "abcd"})
    cao.loc[0, "a"] = goc[0] % 5 + 1
    cb = [x for d in (thap, cao) for x in KTC.phan_tich_thang("T", d, 1, 5)["canh_bao"]]
    assert any("< 0.7 (Terwee 2007, PMID 17161752)" in x for x in cb), cb
    assert any("> 0.95" in x and "COSMIN 2018, PMID 29435801" in x for x in cb), cb
    assert not any("[CẦN" in x for x in cb) and "[CẦN" not in PPT.NGUON_POLIT_2006
