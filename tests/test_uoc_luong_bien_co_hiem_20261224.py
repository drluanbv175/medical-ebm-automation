"""24/12/2026 — chỉ mục G6, hình rừng và câu đối chiếu độ nhạy phải lấy ước lượng của mô hình biến cố hiếm.

Rào EPV chặn hồi quy thường thì ước lượng của lượt là mô hình phạt Firth mà SAP định trước. Chỉ mục không đọc khối này
nên bài ghép cặp biến cố hiếm nói kết quả chính là 3,45 (số thô) trong khi số đã hiệu chỉnh là 3,22. Cùng lượt soi hình:
mô hình logistic, tuyến tính chỉ có biến nhóm vẫn mang nhãn «hiệu chỉnh» (luật cũ chỉ nhận ra mô hình Poisson).
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT)]

import chay_sap_g6 as CS6  # noqa: E402
import hinh_g6 as H6  # noqa: E402
import nhom_nhieu_muc as NM  # noqa: E402
import run_g3_auto as G3  # noqa: E402
import so_sanh_phan_nhom as SP  # noqa: E402

FIRTH = {"variable": "nhom", "OR_adj": 3.221, "CI_95": [1.362, 7.709], "p": 0.0081, "b": 1.17}


def _tom(pp: str = "firth_dk", hiep_bien=("tuoi",), kq=None, **them) -> dict:
    """Tóm tắt một lượt mà rào EPV đã chặn hồi quy thường (khối `multivariate` chỉ có lý do, không có hệ số)."""
    return {"n_total": 168, "dac_ta_phan_tich": {"group": "nhom", "outcome": "benh", "covariates": list(hiep_bien)},
            "primary_outcome": {"or_crude": 3.45, "ci_95": [1.469, 8.246], "p_value": 0.005},
            "multivariate": {"skipped": True, "reason": "không đủ EPV"},
            "bien_co_hiem": {"phuong_phap": pp, "results": [dict(FIRTH)] if kq is None else kq}, **them}


# ── chỉ mục lấy mô hình biến cố hiếm ────────────────────────────────────────────────────────────────────────────────
@pytest.mark.parametrize("pp, chu", [
    ("firth", "hồi quy logistic phạt Firth"),
    ("firth_dk", "hồi quy có điều kiện phạt Firth"),
    ("firth_bootstrap_cum", "hồi quy logistic phạt Firth, KTC bootstrap theo cụm"),
])
def test_chi_muc_lay_uoc_luong_firth_va_noi_cach_tinh(pp, chu):
    u = CS6._tom_tat_uoc_luong(_tom(pp))
    assert u["da_bien"]["OR_adj"] == 3.221 and u["da_bien"]["bien_co_hiem"] == pp
    assert "chi_bien_nhom" not in u["da_bien"]
    assert CS6.dinh_dang_uoc_luong(u) == f"OR hiệu chỉnh 3,22 (KTC 95% 1,36–7,71); p = 0,008; {chu}"
    assert CS6.p_chinh(u) == 0.0081


def test_firth_chi_co_bien_nhom_la_so_tho():
    u = CS6._tom_tat_uoc_luong(_tom("firth", hiep_bien=()))
    assert u["da_bien"]["chi_bien_nhom"] is True
    assert CS6.dinh_dang_uoc_luong(u).startswith("OR thô 3,22 (KTC 95% 1,36–7,71)")


def test_so_gop_cua_hoi_quy_thuong_khong_de_len_firth():
    """SAP chọn Firth cho biến cố hiếm; bộ gán đa trị chạy hồi quy thường không thay phương pháp đó."""
    mi = {"n_imputations": 20, "results": [{"variable": "nhom", "OR_adj": 3.17, "CI_95": [1.356, 7.407], "p": 0.008}]}
    u = CS6._tom_tat_uoc_luong(_tom("firth", multiple_imputation=mi), {"n_imputations": 20})
    assert u["da_bien"]["OR_adj"] == 3.221 and "gan_da_tri" not in u["da_bien"]


def test_hoi_quy_thuong_chay_duoc_thi_khong_bi_thay():
    tom = _tom("firth")
    tom["multivariate"] = {"results": [{"variable": "nhom", "OR_adj": 2.5, "CI_95": [1.1, 5.6], "p": 0.03}]}
    u = CS6._tom_tat_uoc_luong(tom)
    assert u["da_bien"]["OR_adj"] == 2.5 and "bien_co_hiem" not in u["da_bien"]


def test_firth_loi_thi_ghi_loi_khong_in_so_tho_nhu_ket_qua():
    tom = _tom()
    tom["bien_co_hiem"] = {"phuong_phap": "firth_dk", "error": "không hội tụ"}
    u = CS6._tom_tat_uoc_luong(tom)
    assert u["da_bien"] == {"loi": "không hội tụ"}


@pytest.mark.parametrize("kq, dung", [
    # nhóm chữ mang tên «<cột>_<mức>»
    ([{"variable": "nhom_SMS", "OR_adj": 1.9, "CI_95": [1, 4], "p": 0.05}], 1.9),
    # hiệp biến «nhom_tuoi» đứng trước không được nhận nhầm là nhóm
    ([{"variable": "nhom_tuoi", "OR_adj": 9.0, "CI_95": [1, 80], "p": 0.4}, dict(FIRTH)], 3.221),
    ([{"variable": "nhom_tuoi", "OR_adj": 9.0, "CI_95": [1, 80], "p": 0.4},
      {"variable": "nhom_SMS", "OR_adj": 1.9, "CI_95": [1, 4], "p": 0.05}], 1.9),
])
def test_tim_dung_he_so_cua_bien_nhom(kq, dung):
    assert CS6._tom_tat_uoc_luong(_tom("firth", ("nhom_tuoi",), kq))["da_bien"]["OR_adj"] == dung


def test_chi_co_hiep_bien_cung_tien_to_thi_khong_lay_nham():
    kq = [{"variable": "nhom_tuoi", "OR_adj": 9.0, "CI_95": [1, 80], "p": 0.4}]
    assert "da_bien" not in CS6._tom_tat_uoc_luong(_tom("firth", ("nhom_tuoi",), kq))


def test_thieu_mot_can_thi_noi_ra():
    kq = [{"variable": "nhom", "OR_adj": 12.4, "CI_95": [1.8, None], "p": 0.01}]
    van = CS6.dinh_dang_uoc_luong(CS6._tom_tat_uoc_luong(_tom("firth", kq=kq)))
    assert "OR hiệu chỉnh 12,40" in van and "không tìm được đủ hai cận KTC" in van


def _khoi_cap(*so) -> dict:
    cap = [{"nhom": str(i + 1), "chuan": "0", "OR_adj": s, "CI_95": [s / 2, s * 2], "p": 0.04}
           for i, s in enumerate(so)]
    return {"tham_chieu": "0", "cap": cap, "kiem_dinh_chung": {"p": 0.03}}


def test_nhom_nhieu_muc_doc_khoi_cap_cua_firth_va_khong_lay_so_gop():
    tom = _tom("firth")
    tom["bien_co_hiem"] = {"phuong_phap": "firth", "results": [], NM.KHOA: _khoi_cap(1.4, 2.6)}
    tom["multiple_imputation"] = {"n_imputations": 20, NM.KHOA: _khoi_cap(9.1, 9.2)}
    u = CS6._tom_tat_uoc_luong(tom, {"n_imputations": 20})
    nc = u["nhom_cap"]
    assert [c["uoc_luong"] for c in nc["cap"]] == [1.4, 2.6] and nc["thuoc_do"] == "OR hiệu chỉnh"
    assert "gan_da_tri" not in nc and "da_bien" not in u
    van = CS6.dinh_dang_uoc_luong(u)
    assert "1,40" in van and "2,60" in van and "hồi quy logistic phạt Firth" in van


def test_nhom_nhieu_muc_khong_hiep_bien_goi_la_tho():
    tom = _tom("firth", hiep_bien=())
    del tom["bien_co_hiem"]
    tom["multivariate"] = {"results": [], NM.KHOA: _khoi_cap(1.4, 2.6)}
    nc = CS6._tom_tat_uoc_luong(tom)["nhom_cap"]
    assert nc["thuoc_do"] == "OR thô" and nc["chi_bien_nhom"] is True


# ── nhãn thô hay hiệu chỉnh của mọi họ mô hình ──────────────────────────────────────────────────────────────────────
def _tom_hq(do: str, hiep_bien) -> dict:
    return {"n_total": 218, "dac_ta_phan_tich": {"group": "nhom", **({} if hiep_bien is None else
                                                                    {"covariates": hiep_bien})},
            "multivariate": {"results": [{"variable": "nhom", do: 1.76, "CI_95": [0.65, 4.81], "p": 0.27}]}}


@pytest.mark.parametrize("do, ten", [("OR_adj", "OR"), ("beta", "β")])
@pytest.mark.parametrize("hiep_bien, chu", [([], "thô"), (["tuoi"], "hiệu chỉnh"), (None, "hiệu chỉnh")])
def test_mo_hinh_thuong_chi_co_bien_nhom_la_tho(do, ten, hiep_bien, chu):
    u = CS6._tom_tat_uoc_luong(_tom_hq(do, hiep_bien))
    assert CS6.dinh_dang_uoc_luong(u).startswith(f"{ten} {chu} 1,76")


def test_so_gop_rubin_giu_co_tho():
    tom = _tom_hq("OR_adj", [])
    tom["multiple_imputation"] = {"n_imputations": 20, "results": [
        {"variable": "nhom", "OR_adj": 1.7, "CI_95": [0.6, 4.6], "p": 0.3}]}
    u = CS6._tom_tat_uoc_luong(tom, {"n_imputations": 20})
    assert u["da_bien"]["gan_da_tri"] == 20 and u["da_bien"]["chi_bien_nhom"] is True
    assert CS6.dinh_dang_uoc_luong(u).startswith("OR thô 1,70")


# ── hình rừng ───────────────────────────────────────────────────────────────────────────────────────────────────────
def _hang_or(u: dict) -> list:
    bang = H6._bang_tho_hieu_chinh({"phan_tich": [{"id": "A", "vai": "chinh", "mo_ta": "Chính", "uoc_luong": u}]})
    return [(d["mo_hinh"], d["uoc_luong"]) for d in bang["OR"]]


def test_hinh_ve_so_firth_canh_so_tho():
    assert _hang_or(CS6._tom_tat_uoc_luong(_tom("firth"))) == [("Thô", "3.45"), ("Hiệu chỉnh", "3.221")]


def test_hinh_chi_mot_hang_tho_khi_mo_hinh_chi_co_bien_nhom():
    """Hai hàng «Thô» và «Hiệu chỉnh» cho một mô hình không hiệp biến khiến người đọc tưởng hiệu chỉnh không đổi gì."""
    assert _hang_or(CS6._tom_tat_uoc_luong(_tom("firth", hiep_bien=()))) == [("Thô", "3.221")]


def test_hinh_nhom_nhieu_muc_khong_hiep_bien_ghi_tho():
    tom = _tom("firth", hiep_bien=())
    del tom["bien_co_hiem"], tom["primary_outcome"]
    tom["multivariate"] = {"results": [], NM.KHOA: _khoi_cap(1.4, 2.6)}
    assert _hang_or(CS6._tom_tat_uoc_luong(tom)) == [("Thô", "1.4"), ("Thô", "2.6")]


def _lien_tuc(**them) -> dict:
    """Phơi nhiễm liên tục của bài ghép cặp: không có hai nhóm nên `primary_outcome` bị bỏ qua."""
    tom = _tom("firth_dk", primary_outcome={"skipped": True}, **them)
    tom["dac_ta_phan_tich"]["bo_ghep"] = "ma_bo"
    tom["bien_co_hiem"]["crude"] = [{"variable": "nhom", "OR_adj": 1.42, "CI_95": [1.01, 2.0], "p": 0.04}]
    return tom


def test_phoi_nhiem_lien_tuc_cua_bai_ghep_cap_co_so_tho_va_don_vi():
    u = CS6._tom_tat_uoc_luong(_lien_tuc(don_vi_phoi_nhiem_ap={"cot": "nhom", "don_vi": 6.91516}))
    assert u["or_tho"] == {"uoc_luong": 1.42, "ci_95": [1.01, 2.0], "p": 0.04, "co_dieu_kien": True}
    assert u["don_vi_phoi_nhiem"] == 6.91516
    assert "don_vi_phoi_nhiem" not in CS6._tom_tat_uoc_luong(_lien_tuc())
    thu_tu = {"n_total": 9, "dac_ta_phan_tich": {"group": "cho"}, "ordinal": {"don_vi_phoi_nhiem": {"don_vi": 15}}}
    assert CS6._tom_tat_uoc_luong(thu_tu)["don_vi_phoi_nhiem"] == 15


def test_hinh_noi_uoc_luong_tinh_tren_moi_bao_nhieu_don_vi(tmp_path, monkeypatch):
    """Hình đặt OR mỗi độ lệch chuẩn cạnh OR của phơi nhiễm có/không: thiếu đơn vị thì người đọc so hai số khác
    thang."""
    import bieu_do_hoi_quy as HQ

    ve = []
    monkeypatch.setattr(HQ, "ve_forest_uoc_luong", lambda bang, *a, **k: ve.extend(d["bien"] for d in bang))
    u = CS6._tom_tat_uoc_luong(_lien_tuc(don_vi_phoi_nhiem_ap={"don_vi": 6.91516}))
    H6.sinh("S", tmp_path, [], {"phan_tich": [
        {"id": "A", "vai": "chinh", "mo_ta": "Có hay không", "uoc_luong": CS6._tom_tat_uoc_luong(_tom("firth"))},
        {"id": "B", "vai": "do_nhay", "mo_ta": "Mỗi SD", "uoc_luong": u, "don_vi_1sd": {"sd": 6.91516}},
        {"id": "C", "vai": "do_nhay", "mo_ta": "Mỗi quý giờ", "uoc_luong": {**u, "don_vi_phoi_nhiem": 15}}]})
    assert set(ve) == {"Có hay không", "Mỗi SD (mỗi 1 độ lệch chuẩn, 6,92 đơn vị)", "Mỗi quý giờ (mỗi 15 đơn vị)"}


# ── câu đối chiếu độ nhạy ───────────────────────────────────────────────────────────────────────────────────────────
def _luot(ma: str, vai: str, tom: dict) -> dict:
    return {"id": ma, "vai": vai, "mo_ta": ma, "trang_thai": "DA_CHAY", "uoc_luong": CS6._tom_tat_uoc_luong(tom)}


def test_doi_chieu_do_nhay_lay_so_da_hieu_chinh():
    khac = [{"variable": "nhom", "OR_adj": 1.391, "CI_95": [0.988, 1.949], "p": 0.059}]
    ds = [{"id": m, "tham_so": {"outcome": "benh"}} for m in ("CHINH", "DN")]
    ra = SP.doi_chieu_do_nhay(ds, [_luot("CHINH", "chinh", _tom()), _luot("DN", "do_nhay", _tom(kq=khac))])
    assert ra["tong"] == 1 and len(ra["khac"]) == 1
    assert ra["khac"][0]["chinh"]["uoc_luong"] == 3.221 and ra["khac"][0]["do_nhay"]["uoc_luong"] == 1.391


# ── G3: chuỗi thời gian không có tỷ lệ bỏ cuộc để xin ───────────────────────────────────────────────────────────────
_A4 = "# A4 — KẾ HOẠCH CỠ MẪU (DRAFT)\n\nPHẦN 3 — PHÂN TÍCH ĐỘ NHẠY\n\n{o}\n\n*Cần bác sĩ kiểm chứng.*\n"


@pytest.mark.parametrize("so_o, khong_bo_cuoc, chan", [(3, False, False), (2, False, True), (2, True, False),
                                                      (1, True, True)])
def test_so_o_can_dien_toi_thieu_theo_don_vi_cua_n(so_o, khong_bo_cuoc, chan):
    loi, _ = G3.guardrail_check(_A4.format(o=" ".join(f"[CẦN {i}]" for i in range(so_o))), 48, 10.0,
                                khong_bo_cuoc=khong_bo_cuoc)
    assert any(x.startswith("R6") for x in loi) is chan


# ── OR thô có điều kiện của mô hình phạt: đối chiếu với R, và SPSS nói rõ không so được ─────────────────────────────
def _hai_phia(tho_r=(3.45, 1.47, 8.246, 0.005)) -> tuple:
    tho = {"variable": "x", "OR_adj": 3.45, "CI_95": [1.47, 8.246], "p": 0.005}
    b = {"phuong_phap": "firth_dk", "n": 168, "crude": [tho],
         "results": [{"variable": "x", "OR_adj": 3.221, "CI_95": [1.362, 7.709], "p": 0.0081}]}
    khoi = {k: {"n": 168, "he_so": {"x": {"uoc_luong": v[0], "ci": [v[1], v[2]], "p": v[3]}}}
            for k, v in (("firth_dk", (3.221, 1.362, 7.709, 0.0081)), ("firth_dk_tho", tho_r))}
    return {"bien_co_hiem": b}, khoi


def test_r_so_ca_or_tho_co_dieu_kien_cua_mo_hinh_phat():
    import cau_noi_r as R

    tom, kq = _hai_phia()
    dong = R._firth_r(tom, kq, {})
    assert [x["trang_thai"] for x in dong] == ["khop", "khop"] and "OR thô (chỉ phơi nhiễm)" in dong[1]["muc"]
    assert [x["trang_thai"] for x in R._firth_r(*_hai_phia((3.9, 1.47, 8.246, 0.005)), {})] == ["khop", "lech"]
    thieu = R._firth_r(tom, {"firth_dk": kq["firth_dk"]}, {"firth_dk_tho": "lỗi"})
    assert len(thieu) == 2 and "R KHÔNG ra" in thieu[1]["ghi_chu"]
    # mô hình vốn chỉ có phơi nhiễm: không có khối thô, không sinh dòng thừa
    mot = {"bien_co_hiem": {k: v for k, v in tom["bien_co_hiem"].items() if k != "crude"}}
    assert len(R._firth_r(mot, {"firth_dk": kq["firth_dk"]}, {})) == 1
    ma = [d.strip() for d in R.MAU_R.splitlines()]
    assert 'if (length(hb_dk)) KET$firth_dk_tho <- khoi("firth_dk_tho", firth_dk_mot(NHOM_MH))' in ma


def test_spss_noi_ro_khong_so_duoc_ca_or_tho():
    import cau_noi_spss as S

    dong = S.doi_chieu_firth(_hai_phia()[0]["bien_co_hiem"])
    assert len(dong) == 2 and "OR thô (chỉ phơi nhiễm)" in dong[1]["muc"]
    assert all(d["trang_thai"] not in ("khop", "lech") for d in dong)


def test_spss_bang_1_khong_mo_ta_ma_bo_ghep():
    import cau_noi_spss as S

    man = {"sav": "/tmp/x.sav", "bien": [
        {"cot": c, "ten": c, "so": True, "muc": None if c in ("bo", "tuoi") else ["0", "1"],
         "muc_do": "SCALE" if c in ("bo", "tuoi") else "NOMINAL"} for c in ("benh", "nhom", "bo", "tuoi")]}
    dt = {"outcome": "benh", "group": "nhom", "time": None, "event": None, "cot_cum": None, "covariates": ["tuoi"],
          "outcome_type": "binary", "ty_le": [], "nguong_ty_le": None, "bo_ghep": "bo"}
    for bien_bang1 in (None, ["bo", "tuoi"]):
        them = {} if bien_bang1 is None else {"bien_bang1": bien_bang1}
        vb = S.cu_phap_phan_tich("X", man, dt, Path("/tmp/kq"), **them)[0]
        means = [d for d in vb.splitlines() if d.startswith("MEANS TABLES=")]
        assert means and "tuoi" in means[0] and "bo" not in means[0].split("=")[1].split(), means
