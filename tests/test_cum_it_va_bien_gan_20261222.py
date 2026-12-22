"""Quy tắc ít cụm và biến phụ trợ của mô hình gán đa trị: khai trong SAP thì bộ máy phải THỰC HIỆN — 22/12/2026.

SAP BTM §5 định trước: người thiếu mã bác sĩ là một cụm riêng; dưới 20 cụm hoặc một cụm hơn nửa mẫu thì dùng sai số vững
cấp người bệnh và báo số cụm. SAP §6 đưa `vao_truoc_0107` vào mô hình gán. Trước bản vá cả hai chỉ nằm trong lời mô tả
của đặc tả: Python loại người thiếu mã, không công cụ nào đếm cụm, mô hình gán thiếu biến. Hai nhóm cuối giữ hai lỗi hệ
lộ ra cùng buổi diễn tập G6 (thời gian theo dõi ở thiết kế một lần đo; công thức từng lần đo bị coi là kết cục vắng).
Dữ liệu GIẢ, không PII. Cần bác sĩ kiểm chứng.
"""

from __future__ import annotations

import csv
import json
import re
import sys
from pathlib import Path

import pytest

np = pytest.importorskip("numpy")
pd = pytest.importorskip("pandas")
pytest.importorskip("statsmodels")

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tests")]
import cau_noi_r as R  # noqa: E402
import cau_noi_spss as S  # noqa: E402
import chay_sap_g6 as CS6  # noqa: E402
import g6_quality_gate as G6Q  # noqa: E402
import phan_tich_sap_bo_sung as P  # noqa: E402
import run_g6_auto as G6  # noqa: E402
import run_g7_auto as G7  # noqa: E402
import run_stats_analysis as RSA  # noqa: E402
from test_cau_noi_r_mi_20261122 import CAN_R, _khung_main, _mi_cua  # noqa: E402
from test_g6_khoa_he_dot_bien_20261208 import PHAN_TICH_R, DeTai, dung  # noqa: E402

QT = {"toi_thieu": 20, "ty_le_lon_nhat": 0.5, "thieu_ma": "cum_rieng"}


# ─────────────────────────── quy tắc cụm: đếm, quyết định, báo cáo ───────────────────────────
def _cum(*co: int, thieu: int = 0) -> "pd.DataFrame":
    ma = [f"BS{i:02d}" for i, n in enumerate(co) for _ in range(n)] + [None] * thieu
    return pd.DataFrame({"bs": ma, "x": range(len(ma))})


@pytest.mark.parametrize("df, cot, so_cum, lon", [
    (_cum(*[5] * 20), "bs", 20, 5),  # đúng 20 cụm ⇒ chưa «dưới 20»
    (_cum(*[5] * 19), None, 19, 5),
    (_cum(*[5] * 15, thieu=5), "bs", 20, 5),  # 15 bác sĩ + 5 người thiếu mã, mỗi người một cụm
    (_cum(25, *[1] * 25), "bs", 26, 25),  # đúng một nửa ⇒ chưa «hơn một nửa»
    (_cum(26, *[1] * 25), None, 26, 26),
])
def test_quy_tac_cum_quyet_dinh_dung_bien(df, cot, so_cum, lon):
    ra, hieu_luc, nk = P.ap_quy_tac_cum(df, "bs", QT)
    assert hieu_luc == cot and nk["so_cum"] == so_cum and nk["co_cum_lon_nhat"] == lon
    assert nk["kich_hoat"] is (cot is None) and bool(nk["ly_do"]) is (cot is None)
    assert ra["bs"].isna().sum() == 0 and len(ra) == len(df)


def test_khong_co_quy_tac_cum_thi_khong_in_gi():
    assert CS6.md_quy_tac_cum([{"id": "a", "uoc_luong": {"n_total": 3}}, {"id": "b"}]) == []
    assert G7._dong_cum_g6({"poisson_pr": {}, "bo_sung": None}) == []
    nk = P.ap_quy_tac_cum(_cum(*[5] * 30), "bs", QT)[2]
    assert "30 cụm" in G7._dong_cum_g6({"bo_sung": {"quy_tac_cum": nk}})[1]  # phân tích bổ sung (chia nhóm)
    cm = {"study": "X", "luc": "", "dac_ta": {"tep": "", "dau": "", "duyet": ""}, "du_lieu_khoa": {"sha256": ""},
          "kiem_cheo": False, "phan_tich": [{"id": "a", "vai": "phu", "trang_thai": "DA_CHAY",
                                             "uoc_luong": CS6._tom_tat_uoc_luong({"quy_tac_cum": nk})}]}
    assert "- **a**: Cụm «bs»: 30 cụm, cụm lớn nhất 5/150 người" in CS6.md_chi_muc(cm)


def test_quy_tac_cum_khong_sua_khung_goc_va_giu_nguoi_thieu_ma_khi_sap_khong_noi():
    df = _cum(5, 5, thieu=3)
    ra, _cot, nk = P.ap_quy_tac_cum(df, "bs", QT)
    assert df["bs"].isna().sum() == 3 and ra["bs"].nunique() == 5 and nk["so_thieu_ma"] == 3
    khac, cot, nk2 = P.ap_quy_tac_cum(df, "bs", {"toi_thieu": 2})
    assert khac is df and cot == "bs" and nk2["so_cum"] == 2 and nk2["so_thieu_ma"] == 3


def test_ma_cum_dang_so_van_nhan_cum_rieng():
    df = pd.DataFrame({"bs": [1.0, 1.0, 2.0, np.nan, np.nan]})
    ra, _c, nk = P.ap_quy_tac_cum(df, "bs", {"thieu_ma": "cum_rieng"})
    assert nk["so_cum"] == 4 and ra["bs"].iloc[0] == ra["bs"].iloc[1] != ra["bs"].iloc[2]


def test_cau_bao_cao_neu_so_cum_co_lon_nhat_va_han_che():
    _df, _c, nk = P.ap_quy_tac_cum(_cum(*[5] * 10, thieu=2), "bs", QT)
    cau = P.dong_quy_tac_cum(nk)
    for chu in ("12 cụm", "cụm lớn nhất 5/52 người", "2 người thiếu mã cụm", "mỗi người một cụm riêng",
                "ở cấp người bệnh", "hạn chế"):
        assert chu in cau, cau
    _df, _c, nk = P.ap_quy_tac_cum(_cum(*[5] * 30), "bs", QT)
    assert "hạn chế" not in P.dong_quy_tac_cum(nk) and "vững theo cụm «bs»" in P.dong_quy_tac_cum(nk)


# ─────────────────────────── mô hình dùng đúng quyết định ───────────────────────────
def _du_lieu(n_cum: int = 40, moi: int = 30, seed: int = 5, nhieu: float = 0.2) -> "pd.DataFrame":
    r = np.random.default_rng(seed)
    n = n_cum * moi
    cum = np.repeat(np.arange(n_cum), moi)
    x2 = r.binomial(1, 0.4, n_cum)[cum]  # mức cụm ⇒ sai số theo cụm khác hẳn HC0
    phu = r.normal(0, 1, n)
    x1 = phu + r.normal(0, nhieu, n)  # biến phụ trợ gần như quyết định x1 (r ≈ 0,98)
    p = np.clip(0.2 * np.exp(0.3 * x1 + 0.4 * x2 + r.normal(0, 0.4, n_cum)[cum]), 0, 0.99)
    df = pd.DataFrame({"record_id": [f"R{i}" for i in range(n)], "y": r.binomial(1, p), "x2": x2, "x1": x1,
                       "phu": phu, "bs": [f"BS{c:02d}" for c in cum]})
    df.loc[r.random(n) < 0.3, "x1"] = np.nan
    return df


def test_poisson_chia_nhom_dung_cum_va_quy_tac():
    df = _du_lieu()
    ch = {"outcome": "y", "group": "x2", "covariates": ["phu"], "chia_nhom": ["phu"]}
    khong = P.poisson_chia_nhom(df, ch)
    co = P.poisson_chia_nhom(df, {**ch, "cum": "bs", "quy_tac_cum": QT})
    it = P.poisson_chia_nhom(df, {**ch, "cum": "bs", "quy_tac_cum": {**QT, "toi_thieu": 41}})

    def kc(k, mo_hinh="tuyen_tinh"):
        h = next(x for x in k[mo_hinh]["results"] if x["variable"] == "x2")
        return h["PR_adj"], h["CI_95"][1] - h["CI_95"][0]

    for mh in ("tuyen_tinh", "chia_nhom"):
        assert kc(co, mh)[0] == pytest.approx(kc(khong, mh)[0]) and kc(co, mh)[1] > 1.3 * kc(khong, mh)[1]
        assert kc(it, mh) == kc(khong, mh)  # quy tắc chuyển về sai số vững cấp người bệnh
    assert khong["quy_tac_cum"] is None and co["quy_tac_cum"]["kich_hoat"] is False
    assert it["quy_tac_cum"]["ly_do"] == ["40 cụm, dưới 41 cụm"]


def test_poisson_chia_nhom_giu_nguoi_thieu_ma_cum():
    df = _du_lieu()
    df.loc[df.index[:50], "bs"] = None
    ch = {"outcome": "y", "group": "x2", "covariates": ["phu"], "chia_nhom": ["phu"], "cum": "bs"}
    assert P.poisson_chia_nhom(df, {**ch, "quy_tac_cum": QT})["n_ca_du"] == len(df)
    assert P.poisson_chia_nhom(df, ch)["n_ca_du"] == len(df) - 50


# ─────────────────────────── biến phụ trợ của mô hình gán ───────────────────────────
def _mi(df, **k):
    return RSA.multiple_imputation_model(df, "y", "x2", ["x1"], "poisson_pr", 20, "bs", {}, **k)


def test_bien_phu_tro_vao_mo_hinh_gan_khong_vao_mo_hinh_phan_tich():
    """Biến phụ trợ gần như quyết định biến thiếu ⇒ phần thông tin mất vì thiếu (λ) gần như hết; không có nó thì λ vẫn
    cỡ tỷ lệ thiếu. Bộ máy bỏ quên biến phụ trợ thì hai λ bằng nhau."""
    df = _du_lieu()
    khong, co = _mi(df), _mi(df, bien_phu_tro=["phu"])
    assert co["ty_le_thong_tin_thieu"]["x1"] < 0.05 < khong["ty_le_thong_tin_thieu"]["x1"]
    assert co["bien_phu_tro"] == ["phu"] and "bien_phu_tro" not in khong
    assert {x["variable"] for x in co["results"]} == {x["variable"] for x in khong["results"]} == {"x1", "x2"}
    assert "phu" in RSA.format_mi_text(co)


def test_bien_phu_tro_hang_hay_trong_thi_bo_co_ghi_va_vang_thi_bao_loi():
    df = _du_lieu().assign(hang=1, trong=np.nan)
    kq = _mi(df, bien_phu_tro=["hang", "trong", "x1"])
    assert kq["bien_phu_tro_bo"] == ["hang", "trong"] and "bien_phu_tro" not in kq and "results" in kq
    assert "không mang thông tin" in RSA.format_mi_text(kq)
    assert "không có trong dữ liệu" in _mi(df, bien_phu_tro=["la"])["error"]


def test_ghep_cap_cung_nhan_bien_phu_tro():
    r = np.random.default_rng(3)
    n = 400
    phu = r.normal(0, 1, 2 * n)
    df = pd.DataFrame({"ca": np.tile([1, 0], n), "bo": np.repeat(np.arange(n), 2), "x2": r.binomial(1, 0.4, 2 * n),
                       "x1": phu + r.normal(0, 0.05, 2 * n), "phu": phu, "tuoi": np.repeat(r.normal(60, 9, n), 2)})
    df.loc[r.random(2 * n) < 0.3, "x1"] = np.nan
    goi = dict(outcome_type="binary", n_imputations=20, bo_ghep="bo", bien_ghep=["tuoi"])
    khong = RSA.multiple_imputation_model(df, "ca", "x2", ["x1"], **goi)
    co = RSA.multiple_imputation_model(df, "ca", "x2", ["x1"], bien_phu_tro=["phu"], **goi)
    assert co["ty_le_thong_tin_thieu"]["x1"] < 0.05 < khong["ty_le_thong_tin_thieu"]["x1"]


# ─────────────────────────── lệnh chạy thật: Python → R cùng số ───────────────────────────
def _tu_dien(df) -> list[list[str]]:
    return [["Variable / Field Name", "Field Type", "Field Label", "Identifier?"]] + [
        [c, "text", c, ""] for c in df.columns]


THAM_SO = ["--outcome", "y", "--group", "x2", "--covariates", "x1", "--outcome-type", "poisson_pr", "--cot-cum", "bs",
           "--bien-phu-tro-gan", "phu", "--quy-tac-cum"]


@CAN_R
def test_that_cum_rieng_va_bien_phu_tro_python_khop_r(tmp_path, monkeypatch):
    df = _du_lieu()
    df.loc[df.index[::15], "bs"] = None  # 80 người thiếu mã ⇒ 80 cụm riêng; bản cũ loại 80 người này
    d, dc = _khung_main(tmp_path, monkeypatch, "CUM-RIENG", df, _tu_dien(df), [*THAM_SO, json.dumps(QT)])
    tom = json.loads((d / "G6_analysis_summary.json").read_text(encoding="utf-8"))
    dt = tom["dac_ta_phan_tich"]
    assert dt["cot_cum"] == "bs" and dt["cum_thieu_ma"] == "cum_rieng" and dt["bien_phu_tro_gan"] == ["phu"]
    assert tom["quy_tac_cum"]["so_cum"] == 120 and tom["quy_tac_cum"]["so_thieu_ma"] == 80
    mi = tom["multiple_imputation"]
    assert mi["n_total"] == len(df) and mi["cluster"]["so_cum"] == 120 and mi["bien_phu_tro"] == ["phu"]
    assert dc["dem"]["lech"] == 0 and dc["dem"]["khong_so_duoc"] == 0, dc["dem"]
    assert set(_mi_cua(dc)) == {"x1", "x2"} and all(x["trang_thai"] == "khop" for x in _mi_cua(dc).values())
    assert CS6._tom_tat_uoc_luong(tom)["quy_tac_cum"]["so_cum"] == 120  # tới được chỉ mục kết quả để báo cáo


@CAN_R
def test_that_it_cum_thi_ca_python_lan_r_dung_sai_so_cap_nguoi_benh(tmp_path, monkeypatch):
    df = _du_lieu(n_cum=12, moi=80)
    d, dc = _khung_main(tmp_path, monkeypatch, "IT-CUM", df, _tu_dien(df), [*THAM_SO, json.dumps(QT)])
    tom = json.loads((d / "G6_analysis_summary.json").read_text(encoding="utf-8"))
    assert tom["quy_tac_cum"]["kich_hoat"] is True and tom["dac_ta_phan_tich"]["cot_cum"] is None
    assert "cluster" not in tom["multiple_imputation"] and tom["icc_cluster"]  # ICC vẫn báo theo cụm SAP khai
    assert "CUM <- NA" in (d / "r" / "IT-CUM_phan_tich.R").read_text(encoding="utf-8")
    # SAP đòi báo số cụm, cỡ cụm lớn nhất và hạn chế: phải tới chỉ mục G6 lẫn bản thảo G7, số nào cũng có ở tóm tắt
    muc = "\n".join(CS6.md_quy_tac_cum([{"id": "chinh", "uoc_luong": CS6._tom_tat_uoc_luong(tom)}, {"id": "khac"}]))
    khoi = "\n".join(G7._khoi_uoc_luong_g6(tom, "G6_analysis_summary.json"))
    for noi in (muc, khoi):
        assert noi.count("12 cụm, cụm lớn nhất") == 1 and "dưới 20 cụm" in noi and "hạn chế: tương quan" in noi, noi
    assert not G7.kiem_so_trich_g6(khoi, (d / "G6_analysis_summary.json").read_text(encoding="utf-8"))
    assert dc["dem"]["lech"] == 0 and dc["dem"]["khong_so_duoc"] == 0, dc["dem"]


@CAN_R
def test_that_mice_bo_bien_gan_trung_thi_canh_bao(tmp_path, monkeypatch):
    """mice tự bỏ biến dự báo tương quan > 0,99 ⇒ mô hình gán của R thiếu biến SAP nêu: phải nói ra, không im lặng."""
    df = _du_lieu(nhieu=0.02)
    try:
        d, _dc = _khung_main(tmp_path, monkeypatch, "TRUNG", df, _tu_dien(df), [*THAM_SO, json.dumps(QT)])
    except AssertionError:  # hai bên lệch cũng được — điều phải có là lời cảnh báo
        d = tmp_path / "exports" / "TRUNG"
    cb = " ".join(json.loads((d / "G6_r_ket_qua.json").read_text(encoding="utf-8"))["canh_bao"])
    ten = re.search(r"mice bỏ biến khỏi mô hình gán \(([^)]*)\)", cb)
    # mice tự chọn bỏ bên nào của cặp gần trùng ⇒ chỉ đòi nêu TÊN THẬT của một trong hai, không phải tên máy v1, v2…
    assert ten and set(ten.group(1).split(", ")) & {"phu", "x1"}, cb


# CI không có R: hai test dưới đây giữ đúng hai điều mà các test «that_» ở trên chỉ đo được trên máy có R.
def test_ma_r_mice_doc_nhat_ky_bo_bien_va_canh_bao():
    ma = [d.strip() for d in Path(R.__file__).read_text(encoding="utf-8").splitlines()]
    i = ma.index("le <- imp$loggedEvents")
    assert ma[i + 1] == "if (!is.null(le) && nrow(le) > 0) {"
    assert any(d.startswith('CANH_BAO <<- c(CANH_BAO, paste0("gán đa trị: mice bỏ biến khỏi mô hình gán (')
               for d in ma[i + 2:i + 6])


def test_khoi_uoc_luong_g7_noi_quy_tac_it_cum():
    _df, _c, nk = P.ap_quy_tac_cum(_cum(*[5] * 10, thieu=2), "bs", QT)
    tt = {"n_total": 52, "quy_tac_cum": nk, "primary_outcome": {"outcome": "y", "type": "binary"}}
    khoi = "\n".join(G7._khoi_uoc_luong_g6(tt, "G6_analysis_summary.json"))
    assert khoi.count("12 cụm, cụm lớn nhất") == 1 and "hạn chế" in khoi, khoi
    assert "cụm lớn nhất" not in "\n".join(G7._khoi_uoc_luong_g6({**tt, "quy_tac_cum": None}, "G6.json"))


@pytest.mark.parametrize("bo, them", [("--cot-cum", []), (None, ["--quy-tac-cum", '{"toi_thieu": 1}']),
                                      (None, ["--quy-tac-cum", "{hỏng"]), (None, ["--bien-phu-tro-gan", "la"])])
def test_lenh_sai_quy_tac_cum_hay_bien_phu_tro_thi_dung(tmp_path, monkeypatch, bo, them):
    df = _du_lieu()
    ts = [*THAM_SO, json.dumps(QT), *them]
    if bo:
        i = ts.index(bo)
        del ts[i: i + 2]
    with pytest.raises(SystemExit) as e:
        _khung_main(tmp_path, monkeypatch, "SAI", df, _tu_dien(df), ts)
    assert e.value.code == 1


def test_dac_ta_lech_bat_cum_rieng_o_ca_hai_cau_noi():
    a, b = {"cot_cum": "bs", "cum_thieu_ma": "cum_rieng"}, {"cot_cum": "bs"}
    assert any("cum_thieu_ma" in x for x in R._dac_ta_lech(a, b))
    assert any("cum_thieu_ma" in x for x in S.lech_dac_ta(b, a, {}))


def test_spss_tao_bien_cum_rieng_dung_kieu():
    so = {"BS": False, "BS_rieng": True}
    ten, lenh = S.cum_rieng_spss("BS", {"cum_thieu_ma": "cum_rieng"}, so)
    assert ten == "BS_rieng_" and lenh[0] == "STRING BS_rieng_ (A64)." and "IF (RTRIM(BS) = '')" in lenh[2]
    assert so[ten] is False
    ten, lenh = S.cum_rieng_spss("BS", {"cum_thieu_ma": "cum_rieng"}, {"BS": True})
    assert "IF (MISSING(BS))" in lenh[1] and "$CASENUM" in lenh[1]
    assert S.cum_rieng_spss("BS", {}, {"BS": True}) == ("BS", []) and S.cum_rieng_spss(None, {}, {}) == (None, [])


# ─────────────────────────── L13: thiết kế một lần đo không có thời gian theo dõi ───────────────────────────
def _td_redcap(p: Path) -> Path:
    cot = ["Variable / Field Name", "Form Name", "Section Header", "Field Type", "Field Label",
           "Choices, Calculations, OR Slider Labels", "Field Note", "Text Validation Type OR Show Slider Number"]
    hang = [["record_id", "a", "", "text", "Mã", "", "", ""], ["tuoi", "a", "", "text", "Tuổi", "", "", "integer"],
            ["phoi_nhiem", "a", "Phơi nhiễm", "yesno", "Phơi nhiễm chính", "", "", ""],
            ["thoi_gian_trich_phut", "a", "", "text", "Thời gian trích hồ sơ (phút)", "", "", "integer"],
            ["ket_cuc", "a", "Kết cục", "yesno", "Kết cục chính", "", "", ""]]
    with p.open("w", encoding="utf-8", newline="") as f:
        csv.writer(f, lineterminator="\n").writerows([cot, *hang])
    return p


@pytest.mark.parametrize("thiet_ke, tg", [("cross_sectional", "follow_time"), ("diagnostic", "follow_time"),
                                          ("cohort", "thoi_gian_trich_phut")])
def test_thiet_ke_mot_lan_do_khong_do_thoi_gian_theo_doi(tmp_path, thiet_ke, tg):
    v = G6.detect_variables_from_redcap(_td_redcap(tmp_path / "td.csv"), thiet_ke)
    assert v["time_col"] == tg
    dong = "\n".join(G6._dong_bien_a7(v, v["exposure"], v["outcome"], v["time_col"]))
    if thiet_ke == "cohort":
        assert "`thoi_gian_trich_phut` | Đơn vị: tháng" in dong and "0=censored" in dong
    else:
        assert "Không áp dụng — mỗi người đo một lần" in dong and "censored" not in dong and "tháng" not in dong


def test_ma_tran_khai_thoi_gian_thi_van_in_o_thiet_ke_mot_lan_do():
    v = {"design_code": "cross_sectional", "all_vars": ["tg_cho"]}
    assert "`tg_cho`" in "\n".join(G6._dong_bien_a7(v, "x", "y", "tg_cho"))


# ─────────────────────────── L12: công thức TỪNG LẦN ĐO không phải kết cục vắng ───────────────────────────
def _ps(d: Path, hang: list[dict]) -> Path:
    cot = ["ten_bien", "nhan", "kieu", "dinh_nghia", "bien_nguon", "quy_tac_ma_thieu", "dung_o", "nguon", "cong_thuc",
           "lap_k", "nhan_gia_tri", "nguoi_duyet"]
    with (d / "_bien-phai-sinh.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, cot, lineterminator="\n", restval="")
        w.writeheader()
        w.writerows(hang)
    return d


def test_cong_thuc_tung_lan_do_chi_duoc_mien_khi_bien_muc_nguoi_co_trong_script(tmp_path):
    hang = [{"ten_bien": "egfr_k", "cong_thuc": "creat_{k}_gt * 2", "lap_k": "1-12"},
            {"ten_bien": "ckd", "cong_thuc": 'neu(dem_co_gt(ho("egfr_{k}", 1, 12)) >= 2, 1, 0)'},
            {"ten_bien": "khac", "cong_thuc": "neu(tuoi > 60, 1, 0)"}]
    d = _ps(tmp_path, hang)
    assert G6Q._la_gia_tri_tung_lan_do(d, "egfr_k", "mo hinh cho ckd") is True
    assert G6Q._la_gia_tri_tung_lan_do(d, "egfr_k", "mo hinh cho khac") is False  # biến dựng từ nó không có mặt
    assert G6Q._la_gia_tri_tung_lan_do(d, "ckd", "mo hinh cho khac") is False  # kết cục mức người thật ⇒ vẫn là vắng
    (d / "_bien-phai-sinh.csv").unlink()
    assert G6Q._la_gia_tri_tung_lan_do(d, "egfr_k", "mo hinh cho ckd") is False


@pytest.mark.parametrize("dung_ckd, dat", [(True, True), (False, False)])
def test_g6_auto_04_khong_coi_cong_thuc_tung_lan_do_la_ket_cuc_vang(tmp_path, monkeypatch, dung_ckd, dat):
    """Đi qua cổng thật: SAP §2 nhắc `egfr_k`; script dùng `ckd` dựng từ nó ⇒ đạt, không dùng ⇒ vẫn chặn."""
    dt = DeTai(tmp_path, monkeypatch)
    _ps(dt.out, [{"ten_bien": "egfr_k", "cong_thuc": "creat_{k}_gt * 2", "lap_k": "1-12"},
                 {"ten_bien": "ckd", "cong_thuc": 'neu(dem_co_gt(ho("egfr_{k}", 1, 12)) >= 2, 1, 0)'}])
    dt.nd["ket_cuc_sap"] = {"ten_trong_muc_2": ["ket_cuc", "egfr_k"], "bien_chinh": "ket_cuc"}
    if dung_ckd:
        dt.ghi("scripts/03_analysis.R", PHAN_TICH_R + "mo_ta <- table(du_lieu$ckd)\n")
    k = dung(dt.cham(), "G6-AUTO-04", dat, None if dat else True)
    assert dat or "egfr_k" in k["detail"]
