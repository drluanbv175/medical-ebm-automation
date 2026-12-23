"""Luật khai «phân loại hay là số» cho biến mã số nhiều mức (23/12/2026) — phần KHÔNG nạp bộ máy hồi quy, để mỗi đột
biến chạy lại nhanh: câu lỗi, loại biến theo từ điển, câu SAP, kiểm đặc tả, cổng G6, cầu nối SPSS/R, bảng và hình G7.
Số của từng họ mô hình ở test_nhom_ba_muc_20261223.py. Dữ liệu giả, không PII."""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import pytest

np = pytest.importorskip("numpy")
pd = pytest.importorskip("pandas")

ROOT = Path(__file__).resolve().parents[1]
for _p in (str(ROOT / "tools"), str(ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import cau_noi_r as R  # noqa: E402
import cau_noi_spss as S  # noqa: E402
import chay_sap_g6 as CS  # noqa: E402
import g6_quality_gate as G6Q  # noqa: E402
import hinh_g6 as H  # noqa: E402
import nhom_nhieu_muc as NM  # noqa: E402
import run_g7_auto as G7  # noqa: E402

from tests import _g6_luot_chay_tron as G6LT  # noqa: E402
from tests.test_chay_sap_g6_20261114 import COT_TD, _dac_ta, _de_tai  # noqa: E402

BA = [0, 1, 2, 0, 1, 2]


# ───────────────────────── biến nhóm ─────────────────────────
@pytest.mark.parametrize("cot, khai, mau", [
    (BA, {}, "có 3 mức (0, 1, 2) mà chưa khai"),
    ([0, 2, 0, 2], {}, "hai mã 0, 2 cách nhau 2"),
    (["A", "B", "C"], {}, "3 mức chữ (A, B, C)"),
    (["A", "B", "C"], {"kieu_nhom": "xu_huong"}, "không có xu hướng tuyến tính theo chữ"),
    (BA, {"kieu_nhom": "phan_loai", "don_vi": 1.0}, "vừa khai phân loại vừa khai đơn vị"),
    (BA, {"kieu_nhom": "xu_huong", "cox_chung": True}, "hai cách trái nhau"),
    (BA, {"kieu_nhom": "la"}, "không hợp lệ"),
])
def test_bien_nhom_chua_khai_hoac_khai_trai_nhau_thi_co_cau_loi(cot, khai, mau):
    cau = NM.loi_khai_nhom(cot, "nhom", **khai)
    assert cau and mau in cau


@pytest.mark.parametrize("cot, khai", [
    ([0, 1, 0, 1], {}), ([1, 2, math.nan, 2], {}), (["A", "B"], {}), ([1, 1], {}), (BA, {"kieu_nhom": "phan_loai"}),
    (BA, {"kieu_nhom": "xu_huong"}), (BA, {"don_vi": 5.0}), (BA, {"cox_chung": True}),
    ([0, 2, 0, 2], {"kieu_nhom": "phan_loai"})])
def test_bien_nhom_hai_ma_lien_nhau_hoac_da_khai_thi_chay(cot, khai):
    assert NM.loi_khai_nhom(cot, "nhom", **khai) is None


def test_cau_loi_neu_du_hai_cach_khai():
    cau = NM.loi_khai_nhom(BA, "nhom")
    for x in ('"kieu_nhom": "phan_loai"', "--kieu-nhom phan_loai", '"don_vi_phoi_nhiem"', "xu_huong", '"chung"'):
        assert x in cau


# ───────────────────────── hiệp biến ─────────────────────────
def test_hiep_bien_ma_nguyen_ba_toi_muoi_muc_phai_khai():
    n = 110
    df = pd.DataFrame({"hai": np.arange(n) % 2, "ba": np.arange(n) % 3, "muoi": np.arange(n) % 10,
                       "muoi_mot": np.arange(n) % 11, "am": np.arange(n) % 3 - 1, "le": (np.arange(n) % 4) / 2,
                       "chu": [["A", "B", "C"][i % 3] for i in range(n)]})
    assert set(NM.hiep_bien_chua_khai(df, list(df))) == {"ba", "muoi"}
    assert NM.hiep_bien_chua_khai(df, list(df), ["ba"], ["muoi"]) == {}
    cau = NM.loi_khai_hiep_bien(NM.hiep_bien_chua_khai(df, ["ba"]))
    assert "«ba» (3 mức: 0, 1, 2)" in cau and "hiep_bien_phan_loai" in cau and "hiep_bien_so" in cau
    assert NM.loi_khai_hiep_bien({}) is None


# ───────────────────────── loại biến theo từ điển, câu SAP ─────────────────────────
def _tu_dien(d: Path, hang: list) -> None:
    dau = ('Variable / Field Name,Field Type,"Choices, Calculations, OR Slider Labels",'
           "Text Validation Type OR Show Slider Number,Text Validation Min,Text Validation Max\n")
    (d / f"G5_REDCap_dictionary_{d.name}.csv").write_text(dau + "".join(f"{h}\n" for h in hang), encoding="utf-8",
                                                          newline="\n")


def test_loai_bien_doc_tu_dien_bien_phai_sinh_va_ma_tran(tmp_path):
    _tu_dien(tmp_path, ['ba,radio,"0, A | 1, B | 2, C",,,', "co,yesno,,,,", "tuoi,text,,integer,18,120",
                        "nhi,text,,integer,0,1", "diem,slider,,,,", 'o,checkbox,"1, a | 2, b",,,', "tinh,calc,a+b,,,",
                        "bac,text,,integer,1,9"])
    (tmp_path / "_bien-phai-sinh.csv").write_text(
        'ten_bien,kieu,nhan_gia_tri\nps3,,"0, a | 1, b | 2, c"\npslt,liên tục,\n', encoding="utf-8", newline="\n")
    (tmp_path / "_ma-tran-muc-tieu-bien.csv").write_text("bien,kieu\nbac,thứ bậc\ntuoi,liên tục\n", encoding="utf-8",
                                                          newline="\n")
    loai = NM.loai_bien_tu_dien(tmp_path, tmp_path.name)
    assert loai == {"ba": 3, "co": 2, "tuoi": 0, "nhi": 2, "diem": 0, "o___1": 2, "o___2": 2, "ps3": 3, "pslt": 0,
                    "bac": None}
    assert [NM.la_phan_loai_nhieu_muc(loai, b) for b in ("ba", "BAC", "tuoi", "co", "khong_co")] == [
        True, True, False, False, False]


@pytest.mark.parametrize("dong, ket", [
    ("xu hướng tuyến tính theo `nhom` (mỗi mức tăng)", True), ("p for trend cho nhom", True),
    ("không kiểm xu hướng tuyến tính theo nhom", False), ("xu hướng tuyến tính theo nhom_tuoi", False),
    ("so sánh các nhom. xu hướng tuyến tính theo tuổi", False)])
def test_xu_huong_phai_noi_ve_dung_bien_trong_cung_cau(dong, ket):
    assert NM.sap_xu_huong([dong], "nhom") is ket


@pytest.mark.parametrize("dong, ket", [
    ("ngân sách 7 tham số (1 `sk` + 4 `hv` + 2 `kg`)", True), ("`sk` (dạng số)", True), ("`sk` giữ liên tục", True),
    ("ngân sách 7 tham số (4 `sk` + 1 `hv`)", False), ("hiệu chỉnh theo `sk`", None)])
def test_sap_noi_bien_vao_mo_hinh_dang_nao(dong, ket):
    assert NM.sap_dang_so([dong], "sk") is ket


# ───────────────────────── kiểm đặc tả ─────────────────────────
LOAI = {"nhom": 3, "hv": 4, "tuoi": 0, "gioi": 2, "bac": None}


def _pt(**ts) -> list:
    return [{"id": "PT", "tham_so": ts}]


@pytest.mark.parametrize("ho", [
    {"outcome": "y", "outcome_type": "binary"}, {"outcome": "y", "outcome_type": "poisson_pr"},
    {"outcome": "y", "outcome_type": "continuous"}, {"outcome": "y", "outcome_type": "ordinal"},
    {"outcome": "y", "bo_ghep": "bo"}, {"outcome": "y", "bien_co_hiem": "firth"}, {"time": "t", "event": "e"},
    {"outcome": "y", "n_imputations": 20}])
def test_dac_ta_nhom_ba_muc_chua_khai_la_loi_o_moi_ho_mo_hinh(ho):
    loi, _ = NM.kiem_dac_ta(_pt(group="nhom", **ho), LOAI, [])
    assert len(loi) == 1 and loi[0].startswith("PT: biến nhóm «nhom» là biến phân loại 3 mức")
    for khai in ({"kieu_nhom": "phan_loai"}, {"don_vi_phoi_nhiem": 1}, {"don_vi_phoi_nhiem": "1SD"}):
        assert NM.kiem_dac_ta(_pt(group="nhom", **ho, **khai), LOAI, [])[0] == []


def test_dac_ta_xu_huong_doi_sap_viet_ra():
    pt = _pt(group="nhom", outcome="y", kieu_nhom="xu_huong")
    assert "SAP không viết xu hướng tuyến tính" in NM.kiem_dac_ta(pt, LOAI, ["so sánh theo nhom"])[0][0]
    assert NM.kiem_dac_ta(pt, LOAI, ["xu hướng tuyến tính theo nhom"])[0] == []


def test_dac_ta_hiep_bien_ma_so_chua_khai_la_loi_bien_tu_dien_noi_la_so_thi_nhan():
    chung = {"group": "gioi", "outcome": "y", "covariates": ["hv", "tuoi", "la"]}
    loi, so = NM.kiem_dac_ta(_pt(**chung), LOAI, [])
    assert len(loi) == 1 and "hiệp biến «hv» là biến phân loại 4 mức" in loi[0] and so == {"PT": ["tuoi"]}
    assert NM.kiem_dac_ta(_pt(**chung, hiep_bien_phan_loai=["hv"]), LOAI, []) == ([], {"PT": ["tuoi"]})
    assert NM.kiem_dac_ta(_pt(**chung, hiep_bien_so=["hv"]), LOAI, []) == ([], {"PT": ["hv", "tuoi"]})
    assert NM.kiem_dac_ta(_pt(**chung), LOAI, ["5 tham số (1 `hv` + 4 `x`)"]) == ([], {"PT": ["hv", "tuoi"]})
    trai = NM.kiem_dac_ta(_pt(**chung, hiep_bien_so=["hv"]), LOAI, ["5 tham số (3 `hv` + 2 `x`)"])[0]
    assert len(trai) == 1 and "SAP đếm biến này từ hai tham số" in trai[0]
    ngoai = NM.kiem_dac_ta(_pt(**chung, hiep_bien_phan_loai=["hv"], hiep_bien_so=["hv", "zz"]), LOAI, [])[0]
    assert any("không có trong covariates: zz" in x for x in ngoai) and any("vừa phân loại vừa số" in x for x in ngoai)


def test_dac_ta_loc_theo_chinh_bien_do_thi_de_bo_may_kiem_tren_du_lieu():
    assert NM.kiem_dac_ta(_pt(group="nhom", outcome="y", loc="nhom != 2"), LOAI, [])[0] == []
    assert NM.kiem_dac_ta(_pt(group="nhom", outcome="y", loc="nhom_khac != 2"), LOAI, [])[0] != []


@pytest.mark.parametrize("ts, mau", [
    ({"loai_dac_thu": "do_lap", "covariates": ["hv"]}, "hiệp biến «hv»"),
    ({"loai_bo_sung": "poisson_chia_nhom", "cau_hinh": {"group": "nhom", "covariates": ["tuoi"]}},
     "cau_hinh.group «nhom»"),
    ({"loai_bo_sung": "poisson_chia_nhom", "cau_hinh": {"group": "gioi", "covariates": ["hv"]}}, "hiệp biến «hv»")])
def test_dac_ta_phan_tich_dac_thu_va_bo_sung_cung_phai_khai(ts, mau):
    loi = NM.kiem_dac_ta([{"id": "B", "tham_so": ts}], LOAI, [])[0]
    assert len(loi) == 1 and mau in loi[0]


def test_kiem_cua_chay_sap_g6_do_truoc_khi_chay(tmp_path):
    """Đường thật: đặc tả của đề tài giả, `kg` là radio ba mức trong từ điển."""
    d = _de_tai(tmp_path)
    assert COT_TD[0] == "Variable / Field Name"
    dt = _dac_ta(d)
    dt["phan_tich"][0]["tham_so"] = {"outcome": "nhom", "group": "kg", "covariates": ["cho"], "outcome_type": "binary"}
    dt["phan_tich"][1]["tham_so"] = {"outcome": "nhom", "group": "mode", "covariates": ["kg"], "outcome_type": "binary"}
    loi = [x for x in CS.kiem_dac_ta(d, dt)["loi"] if "phân loại 3 mức" in x]
    assert [x.split(":")[0] for x in loi] == ["chinh", "dn_tu"] and "biến nhóm «kg»" in loi[0]
    dt["phan_tich"][0]["tham_so"]["kieu_nhom"] = "phan_loai"
    dt["phan_tich"][1]["tham_so"]["hiep_bien_phan_loai"] = ["kg"]
    assert not [x for x in CS.kiem_dac_ta(d, dt)["loi"] if "phân loại" in x]


def test_chay_truyen_hiep_bien_so_da_nhan_cho_bo_may():
    pt = {"id": "PT", "tham_so": {"outcome": "y", "group": "nhom", "kieu_nhom": "phan_loai", "covariates": ["a", "b"],
                                  "hiep_bien_phan_loai": ["b"]}}
    moi = CS.voi_hiep_bien_so(pt, {"PT": ["a", "b", "ngoai"]})
    assert moi["tham_so"]["hiep_bien_so"] == ["a"] and "hiep_bien_so" not in pt["tham_so"]
    lenh = CS.doi_so_run_stats(moi)
    assert lenh[lenh.index("--kieu-nhom") + 1] == "phan_loai" and lenh[lenh.index("--hiep-bien-so") + 1] == "a"


# ───────────────────────── chỉ mục: từng cặp + một p chung ─────────────────────────
def _khoi(do: str = "OR_adj", dau: float = 3.0, p: float = 0.0004) -> dict:
    return {"bien": "nhom", "tham_chieu": "0", "kiem_dinh_chung": {
        "phuong_phap": "Wald χ²", "thong_ke": "chi2", "gia_tri": 15.6, "bac_tu_do": 2, "p": p},
        "cap": [{"nhom": "1", "chuan": "0", do: dau, "CI_95": [2.1, 4.3], "p": 0.001},
                {"nhom": "2", "chuan": "0", do: 1.02, "CI_95": [0.7, 1.5], "p": 0.91}]}


def _tom(**k) -> dict:
    return {"n_total": 600, "dac_ta_phan_tich": {"group": "nhom", "so_muc_nhom": 3, "kieu_nhom": "phan_loai"}, **k}


def test_chi_muc_giu_moi_cap_va_p_cua_kiem_dinh_chung():
    tom = _tom(multivariate={"model": "logistic", "n": 600, "nhom_phan_loai": _khoi(),
                             "results": [{"variable": "nhom_1", "OR_adj": 3.0, "CI_95": [2.1, 4.3], "p": 0.001}]})
    u = CS._tom_tat_uoc_luong(tom, {})
    assert "da_bien" not in u  # không lấy cặp đầu làm «ước lượng của biến»
    assert [(c["nhom"], c["uoc_luong"]) for c in u["nhom_cap"]["cap"]] == [("1", 3.0), ("2", 1.02)]
    assert CS.p_chinh(u) == 0.0004 and CS.ty_so_g6(u) is None
    chu = CS.dinh_dang_uoc_luong(u)
    assert "nhóm 1 so với 0" in chu and "nhóm 2 so với 0" in chu and "kiểm định chung" in chu


def test_chi_muc_khai_gan_da_tri_thi_lay_khoi_gop_rubin():
    tom = _tom(poisson_pr={"n": 500, "nhom_phan_loai": _khoi("PR_adj")},
               multiple_imputation={"n_imputations": 20, "nhom_phan_loai": _khoi("PR_adj", 2.5, 0.002)})
    u = CS._tom_tat_uoc_luong(tom, {"n_imputations": 20})["nhom_cap"]
    assert (u["cap"][0]["uoc_luong"], u["p_chung"], u["gan_da_tri"]) == (2.5, 0.002, 20)
    assert (u["ca_day_du"]["cap"][0]["uoc_luong"], u["ca_day_du"]["p_chung"]) == (3.0, 0.0004)
    assert CS._tom_tat_uoc_luong(tom, {})["nhom_cap"]["cap"][0]["uoc_luong"] == 3.0


def test_forest_va_bang_g7_co_moi_nhom_va_kiem_dinh_chung():
    tom = _tom(poisson_pr={"model": "poisson_robust_hc0", "n": 500, "nhom_phan_loai": _khoi("PR_adj"), "results": [
        {"variable": "nhom_1", "PR_adj": 3.0, "CI_95": [2.1, 4.3], "p": 0.001}]})
    u = CS._tom_tat_uoc_luong(tom, {})
    hang = H._bang_tho_hieu_chinh({"phan_tich": [{"id": "A", "vai": "chinh", "mo_ta": "Chính", "uoc_luong": u}]})
    assert [(r["bien"], r["uoc_luong"]) for r in hang["PR"]] == [("Chính: 1 so với 0", "3.0"),
                                                                 ("Chính: 2 so với 0", "1.02")] and not hang["OR"]
    bang = "\n".join(G7._bang_mo_hinh_g6("Mô hình", tom["poisson_pr"]))
    assert "mỗi hàng `nhom_1`, `nhom_2` so nhóm mang mã đó với nhóm tham chiếu `0`" in bang
    assert "Wald χ²: χ² = 15.6; bậc tự do = 2; p = 0.0004" in bang
    assert G7.kiem_so_trich_g6(bang, json.dumps(tom, ensure_ascii=False)) == []


def test_bang_g7_khong_co_kiem_dinh_chung_thi_de_o_cho_thong_ke_vien():
    k = _khoi()
    k["kiem_dinh_chung"] = {"loi": "không hội tụ"}
    dong = "\n".join(G7._dong_nhom_phan_loai_g7(k))
    assert "[CẦN THỐNG KÊ VIÊN — không có kiểm định chung cho mọi nhóm: không hội tụ]" in dong
    assert G7._dong_nhom_phan_loai_g7(None) == []


# ───────────────────────── kết quả cũ thiếu khai báo: cổng G6 chặn ─────────────────────────
MV = {"multivariate": {"model": "logistic", "n": 9, "results": [{"variable": "nhom", "OR_adj": 1.0}]}}


@pytest.mark.parametrize("them, loai, ket", [
    ({"primary_outcome": {"skipped": True, "reason": "biến nhóm có 3 mức"}}, None, False),
    ({"kaplan_meier": {"groups": {"0": {}, "1": {}, "2": {}}}}, None, False),
    ({"table1": {"groups": ["0", "2"]}}, None, False),  # hai mã không liền nhau
    ({}, {"nhom": 3}, False), ({}, {"nhom": 0}, False), ({}, {"nhom": 2}, "on"), ({}, None, None),
    ({"table1": {"groups": ["0", "1"]}}, None, "on"), ({"primary_outcome": {"or_crude": 1.2}}, None, "on")])
def test_tom_tat_cu_thieu_khai_bao(them, loai, ket):
    kq = NM.loi_tom_tat_cu({"dac_ta_phan_tich": {"group": "nhom"}, **MV, **them}, loai)
    assert (kq if ket == "on" else kq[0]) is (None if ket == "on" else ket)


@pytest.mark.parametrize("khai", [{"so_muc_nhom": 3}, {"don_vi_phoi_nhiem": 1.0}, {"cox_nhieu_nhanh": "chung"},
                                  {"kieu_nhom": "phan_loai"}])
def test_tom_tat_da_khai_thi_khong_chan(khai):
    assert NM.loi_tom_tat_cu({"dac_ta_phan_tich": {"group": "nhom", **khai}, **MV}, {"nhom": 3}) is None


def test_cong_g6_auto_09_chan_ket_qua_cu():
    tom = {"dac_ta_phan_tich": {"group": "nhom"}, **MV}
    hd = {"phan_tich_chinh": {"ho_mo_hinh": ["logistic"]}}
    dat, chi_tiet = G6Q.doi_chieu_hop_dong_da_chay(hd, tom, {"nhom": 3})
    assert dat is False and "không ghi là phân loại hay là số" in chi_tiet
    assert G6Q.doi_chieu_hop_dong_da_chay(hd, tom, {"nhom": 2})[0] is True
    assert G6Q.doi_chieu_hop_dong_da_chay(hd, tom, {})[0] is None  # không biết số nhóm: chưa đối chiếu được
    tom["dac_ta_phan_tich"]["so_muc_nhom"] = 3
    assert G6Q.doi_chieu_hop_dong_da_chay(hd, tom, {"nhom": 3})[0] is True


def test_cong_g6_auto_13_ket_qua_cu_cua_tung_phan_tich(tmp_path):
    d = _de_tai(tmp_path)
    tom = {"dac_ta_phan_tich": {"group": "kg", "so_muc_nhom": 3, "kieu_nhom": "phan_loai"}, **MV}
    G6LT.ghi(d, "SAP", tom_tat=tom, phan_tich=[
        {"id": "chinh", "vai": "chinh", "sap_muc": "§4", "mo_ta": "m", "tham_so": {
            "outcome": "nhom", "group": "kg", "kieu_nhom": "phan_loai", "outcome_type": "binary"}}])

    def cham() -> tuple:
        ket = []
        G6Q._cham_chay_tron_sap(d, lambda ma, dat, ct, *a, **k: ket.append((ma, dat, ct)),
                                "READY_FOR_STATISTICIAN_REVIEW", co_ket_qua=True)
        return next(x[1:] for x in ket if x[0] == "G6-AUTO-13")

    assert cham()[0] is True
    p = d / "G6_analysis_summary.json"
    tom = {**json.loads(p.read_text(encoding="utf-8")), "dac_ta_phan_tich": {"group": "kg"}}
    p.write_text(json.dumps(tom, ensure_ascii=False), encoding="utf-8", newline="\n")
    dat, chi_tiet = cham()
    assert dat is False and "kết quả không ghi là phân loại hay là số (chinh)" in chi_tiet


# ───────────────────────── kiểm định chung: công thức ─────────────────────────
def test_wald_va_d1_dung_cong_thuc():
    V = np.array([[0.04, 0.01], [0.01, 0.09]])
    b = np.array([0.5, -0.3])
    w = float(b @ np.linalg.inv(V) @ b)
    chi = NM.wald(b, V)
    f = NM.wald(b, V, 19)
    assert chi["gia_tri"] == round(w, 3) and chi["p"] == round(math.exp(-w / 2), 4)  # χ²(2): p = e^(−w/2)
    assert (f["thong_ke"], f["gia_tri"], f["bac_tu_do_mau"]) == ("F", round(w / 2, 3), 19.0)
    assert f["p"] == round((1 + w / 19) ** (-9.5), 4)  # F(2; ν): p = (1 + 2F/ν)^(−ν/2)
    assert "loi" in NM.wald(b, np.zeros((2, 2)))
    mot = NM.d1([b, b, b], [V, V, V])  # các bộ gán giống nhau ⇒ F = W/q, không có phương sai giữa các bộ
    assert mot["gia_tri"] == round(w / 2, 3) and "bac_tu_do_mau" not in mot
    assert NM.d1([b, b + 0.1, b - 0.1], [V, V, V], 5)["bac_tu_do_mau"] <= 5


# ───────────────────────── cầu nối SPSS và R ─────────────────────────
DT = {"outcome": "tt", "group": "nhom", "covariates": ["x"], "outcome_type": "ordinal",
      "nhom_phan_loai": {"tham_chieu": "0", "muc": ["1", "2"], "ten": ["nhom_1", "nhom_2"]}, "kieu_nhom": "phan_loai"}


def test_cau_noi_spss_khoi_ty_le_odds_dung_bien_gia_cua_nhom(tmp_path):
    muc = {"nhom": ["0", "1", "2"], "tt": ["1", "2", "3"], "nhom_1": ["0", "1"], "nhom_2": ["0", "1"]}
    man = {"bien": [{"cot": c, "ten": c, "so": True, "muc_do": "SCALE", "nhan": c, "muc": muc.get(c), "ma_chu": {}}
                    for c in ("nhom", "tt", "x", "nhom_1", "nhom_2")], "sav": "x.sav"}
    assert S.nhom_mo_hinh(DT) == ["nhom_1", "nhom_2"] and S.nhom_mo_hinh({"group": "nhom"}) == ["nhom"]
    vb = S.cu_phap_bo_sung("BA", man, DT, tmp_path, sav="x.sav")[0]
    assert "/METHOD=ENTER nhom_1 nhom_2 x" in vb and "ENTER nhom x" not in vb
    # không khai phân loại: giữ một cột như trước
    khong = {k: v for k, v in DT.items() if k not in ("nhom_phan_loai", "kieu_nhom")}
    assert "/METHOD=ENTER nhom x" in S.cu_phap_bo_sung("BA", man, khong, tmp_path, sav="x.sav")[0]


def test_cau_noi_r_so_ca_kiem_dinh_chung():
    kd = {"thong_ke": "chi2", "gia_tri": 96.302, "bac_tu_do": 2, "p": 0.0}
    khop = R._kiem_dinh_chung("Đa biến", kd, {"n": 600, "nhom_chung": {"uoc_luong": 96.3025, "p": 1e-21}}, 600)
    lech = R._kiem_dinh_chung("Đa biến", kd, {"n": 600, "nhom_chung": {"uoc_luong": 60.0, "p": 1e-13}}, 600)
    assert [x["trang_thai"] for x in khop] == ["khop"] and [x["trang_thai"] for x in lech] == ["lech"]
    assert R._kiem_dinh_chung("Đa biến", kd, {"n": 600}, 600)[0]["trang_thai"] == "khong_so_duoc"
    assert R._kiem_dinh_chung("Đa biến", None, {"n": 600}, 600) == []
