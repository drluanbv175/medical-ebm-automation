"""Lỗi tính toán tìm được khi chạy thử trọn khâu phân tích của một đề tài cắt ngang trên dữ liệu giả (27/12/2026).

Khoảng Wilson ở hai đầu, làm tròn hai lần, ngưỡng «≥» đếm cả mã «không phân loại được», đồng thuận hai lần trích, mức
không có người, số biến cố trên tham số của tập hẹp hơn, độ nhạy không so được theo đúng kế hoạch phân tích. Dữ liệu tự
đặt, không PII. Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import csv
import sys
from pathlib import Path

import pytest

np = pytest.importorskip("numpy")
pd = pytest.importorskip("pandas")
pytest.importorskip("statsmodels")

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tests")]
import chay_sap_g6 as CS  # noqa: E402
import nhom_nhieu_muc as NM  # noqa: E402
import phan_tich_sap_bo_sung as P  # noqa: E402
import phan_tich_thiet_ke_dac_thu as DT  # noqa: E402
import run_stats_analysis as RSA  # noqa: E402
from test_bien_phai_sinh_20261114 import COT_TD  # noqa: E402
from test_chay_sap_g6_20261114 import _dac_ta as _dac_ta_g6  # noqa: E402
from test_chay_sap_g6_20261114 import _de_tai as _de_tai_g6  # noqa: E402
from test_phan_tich_sap_bo_sung_20261122 import _de_tai, _vao_tien_trinh  # noqa: E402
from test_quy_tac_sap_nhe_20261223 import CUM, TS, Q, _df_chon, _df_cum  # noqa: E402


# ───────────────────────── khoảng Wilson ─────────────────────────
@pytest.mark.parametrize("n", [5, 27, 150, 385, 469, 1000])
def test_wilson_hai_dau_la_so_dung_o_moi_bo_tinh(n):
    """0/n: cận dưới ĐÚNG 0; n/n: cận trên ĐÚNG 1. Phép trừ dấu phẩy động để lại 10⁻¹⁸ làm bảng in «< 0,1» cho 0/469."""
    for ham in (lambda k: RSA._wilson(k / n, n), lambda k: P.wilson(k, n), lambda k: DT.wilson(k, n)):
        assert ham(0)[0] == 0.0 and ham(n)[1] == 1.0
        assert 0 < ham(0)[1] < 1 and 0 < ham(n)[0] < 1


def test_ty_le_khong_bi_lam_tron_hai_lan():
    """16/40: cận dưới 26,348%. Lưu bốn chữ số (0,2635) rồi in một chữ số lẻ ra 26,4%; bảng khác của bài in 26,3%."""
    df = pd.DataFrame({"y": [1] * 16 + [0] * 24, "c": np.repeat(np.arange(8), 5)})
    r = RSA.ty_le_wilson_cum(df, "y")
    assert f"{100 * r['CI_95_wilson_doc_lap'][0]:.1f}" == f"{100 * P.wilson(16, 40)[0]:.1f}" == "26.3"
    dung = RSA._wilson(0.4, r["n"])
    assert r["CI_95_wilson_doc_lap"] == pytest.approx(dung, abs=1e-6) and r["ty_le"] == 0.4
    theo_cum = RSA.ty_le_wilson_cum(df, "y", cluster_col="c")["CI_95"]
    assert any(abs(v - round(v, 4)) > 1e-7 for v in theo_cum)  # khoảng theo cụm cũng giữ sáu chữ số
    assert RSA.ty_le_wilson_cum(pd.DataFrame({"y": [1, 0, 0]}), "y")["ty_le"] == pytest.approx(1 / 3, abs=1e-6)


def test_canh_bao_so_cum_khong_hoi_lai_dieu_sap_da_quyet():
    """SAP đã định sai số theo cụm và mức chỉ mô tả khi ít cụm ⇒ không để ô hỏi thống kê viên; chưa định thì vẫn hỏi."""
    r = np.random.default_rng(5)
    df = pd.DataFrame({"y": r.integers(0, 2, 200), "g": r.integers(0, 2, 200), "bs": r.integers(0, 12, 200)})
    df2, cot, _nk = P.ap_quy_tac_cum(df.rename(columns={"g": "pk"}), "bs", CUM)
    theo_sap = RSA._so_sanh_hai_nhom_cum(df2, "y", "pk", "binary", cot, 0, dem_cum_co_ma=True)
    chua_dinh = RSA._so_sanh_hai_nhom_cum(df2, "y", "pk", "binary", cot, 0)
    assert not [c for c in theo_sap["canh_bao"] if "cụm" in c] and [c for c in chua_dinh["canh_bao"] if "cụm" in c]
    dc, cot, _nk = P.ap_quy_tac_cum(_df_cum(12, gan_thieu=0.2), "bs", CUM)
    theo_sap, chua_dinh = (RSA.multiple_imputation_model(dc, "y", "pk", ["x1"], "poisson_pr", 2, cot, {},
                                                         dem_cum_co_ma=x)["canh_bao"] for x in (True, False))
    assert theo_sap == [] and "[CẦN THỐNG KÊ VIÊN]" in chua_dinh[0]  # phép gán đa trị theo cùng luật


# ───────────────────────── ngưỡng «≥» trên biến mã số ─────────────────────────
MA = {"kq": {0.0: "Không bệnh", 1.0: "Nghi bệnh", 2.0: "Bệnh đã xác nhận", 9.0: "Không phân loại được"},
      "hl": {1.0: "Rất không hài lòng", 2.0: "Không hài lòng", 3.0: "Không ý kiến", 4.0: "Hài lòng",
             5.0: "Rất hài lòng"},
      "hl9": {1.0: "Kém", 2.0: "Vừa", 3.0: "Tốt", 9.0: "Không trả lời"},
      "kad": {0.0: "Không áp dụng", 1.0: "Rất kém", 2.0: "Kém", 3.0: "Tốt"},
      "dung": {0.0: "Không sử dụng", 1.0: "Ít", 2.0: "Nhiều", 8.0: "Không nhớ"}}


@pytest.mark.parametrize("bieu_thuc, lot", [
    ("kq >= 2", [("kq >= 2", 9.0)]), ("kq > 1", [("kq > 1", 9.0)]), ("kq == 2", []), ("kq >= 2 and kq != 9", []),
    ("kq >= 3", []),  # chỉ có mã ngoài thang thoả: biểu thức hỏi đúng mã đó, không phải ngưỡng của thang
    ("hl >= 4", []), ("hl >= 3", []),  # «Không ý kiến» là một bậc của thang hài lòng
    ("neu(kq >= 8, thieu(), kq >= 2)", []), ("khac >= 2", [])])
def test_nguong_lon_hon_dem_ca_ma_ngoai_thang(bieu_thuc, lot):
    assert [(phep, ma) for phep, ma, _nhan in NM.ma_ngoai_thang_lot(bieu_thuc, MA)] == lot


@pytest.mark.parametrize("bieu_thuc, phep", [
    ("2 <= kq", "kq >= 2"), ("1 < kq", "kq > 1"), ("not (kq < 2)", "kq >= 2"), ("not (kq <= 1)", "kq > 1"),
    ("neu(kq < 2, 0, 1)", "kq >= 2"), ("neu(kq < 2, thieu(), 1)", "kq >= 2"), ("neu(kq >= 2, 1, 2)", "kq >= 2"),
    ("1 - (kq < 2)", "kq >= 2"), ("(kq >= 2) + (khac >= 1) >= 1", "kq >= 2"), ("(kq < 2) + 0 < 1", "kq >= 2"),
    ("khac == 1 and kq >= 2", "kq >= 2"), ("bo_ma(kq, [1]) >= 2", "kq >= 2"), ("nhom(kq, [2], [0, 1])", "kq >= 2"),
    ("nhom(kad, [2, 3], [1, 2, 3])", "kad < 2"), ('co_it_nhat([khac, kq], ">=", 2)', "kq >= 2"),
    ("kad <= 2", "kad <= 2"),  # mã ngoài thang NHỎ hơn mọi bậc: dấu «≤» đếm nhầm
    ("dung >= 0", "dung >= 0")])  # chỉ mã 8 «Không nhớ»; «0, Không sử dụng» là bậc thấp nhất
def test_nguong_viet_cach_nao_cung_nhan_ra(bieu_thuc, phep):
    assert [x[0] for x in NM.ma_ngoai_thang_lot(bieu_thuc, MA)] == [phep]


@pytest.mark.parametrize("bieu_thuc", [
    "kq < 2", "neu(kq >= 2, 0, 1)", "khac == 1 or kq < 2",  # người không phân loại được ở phía KHÔNG đạt
    "neu(kq >= 2, thieu(), 1)",  # từ mức 2 thì bỏ trống: không ai được đếm nhầm
    "bo_ma(kq, [9]) >= 2", "nhom(kq, [2, 9], [0, 1, 9])", "kq >= 1 and kq < 2",  # mã 9 đã loại hoặc thành nhóm riêng
    "dung <= 1", "kq != 0", "kq >= khac", "nhãn có dấu < 5", ""])
def test_nguong_khong_bao_nham(bieu_thuc):
    assert NM.ma_ngoai_thang_lot(bieu_thuc, MA) == []


def test_ma_ngoai_thang_doc_theo_nhan_va_vi_tri_cua_ma():
    assert {b: list(NM.ma_ngoai_thang(m)) for b, m in MA.items()} == {
        "kq": [9.0], "hl": [], "hl9": [9.0], "kad": [0.0], "dung": [8.0]}
    assert list(NM.ma_ngoai_thang({-1.0: "Không biết", 0.0: "Không", 1.0: "Có"})) == [-1.0]


def _bs(loai: str, **ch) -> dict:
    return {"loai_bo_sung": loai, "cau_hinh": ch}


KC = {"outcome": "hl9", "outcome_type": "ordinal"}


@pytest.mark.parametrize("ts, bien", [
    (KC, "«hl9»"), ({**KC, "outcome_type": "binary"}, ""),  # kết cục hai mức có chốt mã 0/1 riêng
    ({**KC, "loc": "hl9 != 9"}, ""), ({**KC, "loc": "khac == 1"}, "«hl9»"), ({**KC, "outcome": "hl"}, ""),
    ({"covariates": ["x", "hl9"]}, "«hl9»"), ({"covariates": ["hl9"], "hiep_bien_phan_loai": ["hl9"]}, ""),
    ({"group": "hl9", "don_vi_phoi_nhiem": 1}, "«hl9»"), ({"group": "hl9", "kieu_nhom": "xu_huong"}, "«hl9»"),
    ({"group": "hl9", "kieu_nhom": "phan_loai"}, ""),
    (_bs("tuong_quan", x="hl9", y="kq"), "«hl9»; «kq»"), (_bs("phan_bo_diem", bien=["hl9"]), "«hl9»"),
    (_bs("thu_tu", outcome="hl9", x="kad", x_don_vi=1, covariates=["kq"], phan_loai=["kq"]), "«hl9»; «kad»"),
    (_bs("don_bien", ket_cuc="hl9", kieu_ket_cuc="thu_tu", yeu_to_phan_loai=["kq"], yeu_to_lien_tuc=["kad"]),
     "«kad»; «hl9»"),
    (_bs("tin_cay", thang={"A": ["hl9", "hl"]}), "«hl9»"), (_bs("tin_cay", thang={"A": ["hl9"]}, ma_thieu=[9]), ""),
    (_bs("bang_cheo", hang="kq", cot="hl9"), "")])
def test_ma_ngoai_thang_khong_duoc_tinh_nhu_diem_so(ts, bien):
    assert "; ".join(x.split(" được tính")[0] for x in NM.loi_ma_tinh_nhu_so(ts, MA)) == bien


def test_bien_cung_ma_ngoai_thang_noi_mot_cau_va_bien_mot_bac_thi_bo_qua():
    ma = {**{f"a{i}": MA["hl9"] for i in (1, 2)}, "mot": {1.0: "Có", 8.0: "Không nhớ"}}
    cau = NM.loi_ma_tinh_nhu_so(_bs("tin_cay", thang={"A": ["a1", "a2", "mot"]}), ma)
    assert len(cau) == 1 and cau[0].startswith("«a1», «a2» được tính như điểm số mà còn mã 9 «Không trả lời»")
    assert "_ma-thieu-theo-bien.csv" in cau[0] and "bo_ma" in cau[0]


def test_dac_ta_nguong_ty_le_nhan_ma_khong_phan_loai_duoc_la_loi():
    ts = {"ty_le": ["kq"], "nguong_ty_le": 2}
    cau = NM.loi_nguong(ts, MA)
    assert len(cau) == 1 and "mã 9 «Không phân loại được»" in cau[0] and "ty_le_khau" in cau[0]
    assert NM.loi_nguong({**ts, "loc": "kq != 9"}, MA) == [] == NM.loi_nguong({"ty_le": ["hl"], "nguong_ty_le": 4}, MA)
    khau = {"cau_hinh": {"khau": [{"nhan": "Bệnh", "su_kien": "kq >= 2", "mau_so": "kq >= 0"}]}}
    assert len(NM.loi_nguong(khau, MA)) == 2  # cả biến cố lẫn mẫu số đều nhận mã 9
    ds = [{"id": "P1", "vai": "phu", "tham_so": ts}]
    assert [x for x in NM.kiem_dac_ta(ds, {}, [], MA)[0] if x.startswith("P1: «kq >= 2»")]
    assert not [x for x in NM.kiem_dac_ta(ds, {}, [])[0] if "kq >= 2" in x]


def test_kiem_dac_ta_g6_ap_luat_nguong_cho_dac_ta_va_bien_phai_sinh(tmp_path):
    """Nối dây: lệnh kiểm đặc tả của G6 đọc mã trong từ điển rồi áp luật ở cả hai nơi có dấu «≥»."""
    d = _de_tai_g6(tmp_path)
    dt = _dac_ta_g6(d)  # có mục «ty_le»: g1 ≥ 4 trên thang 1–5
    assert not [x for x in CS.kiem_dac_ta(d, dt)["loi"] if "nhận cả mã" in x]
    td = d / "G5_REDCap_dictionary_SAP.csv"
    td.write_text(td.read_text(encoding="utf-8").replace("5, e", "5, Không rõ"), encoding="utf-8", newline="\n")
    with open(d / "_bien-phai-sinh.csv", "a", encoding="utf-8", newline="") as f:
        csv.writer(f).writerow(["cao", "cao", *[""] * 6, "g1 >= 4", "", "", ""])
    loi = [x for x in CS.kiem_dac_ta(d, dt)["loi"] if "nhận cả mã 5 «Không rõ»" in x]
    assert [x.split("»")[0] for x in loi] == ["ty_le: «g1 >= 4", "biến phái sinh «cao"]
    # cùng biến đó còn là kết cục thứ tự của hai phân tích
    so = [x for x in CS.kiem_dac_ta(d, dt)["loi"] if "được tính như điểm số mà còn mã 5 «Không rõ»" in x]
    assert [x.split(":")[0] for x in so] == ["chinh", "dn_tu"]


def _ghi_csv(p: Path, cot: list[str], hang: list[list[str]]) -> None:
    with open(p, "w", encoding="utf-8", newline="") as f:
        csv.writer(f).writerows([cot, *hang])


def test_ma_cua_bien_doc_tu_dien_bien_phai_sinh_va_bo_ma_thieu_khai_rieng(tmp_path):
    lc = "1, Có | 2, Không | 9, Không rõ"
    _ghi_csv(tmp_path / "_bo-bien-rieng.csv", COT_TD, [["a", "f", "radio", "a", lc, "", "", ""],
                                                       ["b", "f", "radio", "b", lc, "", "", ""],
                                                       ["t", "f", "text", "t", "", "number", "", ""]])
    _ghi_csv(tmp_path / "_bien-phai-sinh.csv", ["ten_bien", "nhan_gia_tri", "cong_thuc"],
             [["ps", "0, Không | 1, Có", "a >= 2"], ["dung", "0, Không | 1, Có", "b >= 2"]])
    _ghi_csv(tmp_path / "_ma-thieu-theo-bien.csv", ["bien", "ma"], [["b", "9"]])
    ma = NM.ma_cua_bien(tmp_path, "T")
    assert ma["a"] == {1.0: "Có", 2.0: "Không", 9.0: "Không rõ"} and ma["b"] == {1.0: "Có", 2.0: "Không"}
    assert set(ma) == {"a", "b", "ps", "dung"}
    loi = NM.loi_nguong_phai_sinh(tmp_path, ma)  # mã 9 của b đã thành ô trống ở bước làm sạch nên không báo
    assert len(loi) == 1 and loi[0].startswith("biến phái sinh «ps»: «a >= 2» nhận cả mã 9")


# ───────────────────────── đồng thuận hai lần trích ─────────────────────────
CH = {"khoa": "id", "bien_phan_loai": [], "bien_dem": [], "so_lap": 20, "hat_giong": 1}


def test_dong_thuan_hai_o_cung_trong_o_cot_so_la_khop():
    """Cột số gần như trống: pandas đổi None thành NaN, NaN khác chính nó, nên 9 cặp ô trống từng bị đếm là lệch."""
    a = pd.DataFrame({"id": range(10), "hiem": [np.nan] * 9 + [12.0], "day": range(10)})
    b = pd.DataFrame({"id": range(10), "hiem": [np.nan] * 9 + [12.0], "day": [*range(9), 99]})
    kq = P.dong_thuan(a, b, CH)
    assert kq["truong"]["hiem"]["dong_thuan"] == 10 and kq["truong"]["hiem"]["cung_trong"] == 9
    assert kq["truong"]["day"]["dong_thuan"] == 9 and kq["truong"]["day"]["cung_trong"] == 0
    assert kq["tom_truong"]["so_truong"] == 2 and kq["tom_truong"]["co_lech"] == 1 == kq["tom_truong"]["khop_het"]


def _hai_ban_form_lap(d: Path) -> tuple:
    """Form lặp ba ô (ngày, trị số): bản B thiếu lần đo thứ hai của hồ sơ 1 nên mọi ô sau dồn lên một chỗ."""
    _ghi_csv(d / "_bo-bien-rieng.csv", COT_TD, [
        ["ma", "goc", "text", "ma", "", "", "", ""], ["tuoi", "goc", "text", "tuoi", "", "number", "", ""],
        ["tinh", "goc", "calc", "tinh", "[tuoi] * 2", "", "", ""],
        ["xn_ngay", "phieu_xn", "text", "ngày", "", "date_ymd", "", ""],
        ["xn_gt", "phieu_xn", "text", "trị số", "", "number", "", ""]])
    _ghi_csv(d / "_nhom-lap.csv", ["nhom", "form", "truong_ngay", "so_o", "truong_dem", "ghi_chu"],
             [["xn", "phieu_xn", "xn_ngay", "3", "", ""]])

    def ban(o1: list) -> "pd.DataFrame":
        hang = [{"ma": "1", "tuoi": 50, "tinh": 100}, {"ma": "2", "tuoi": 60, "tinh": 120}]
        for k in range(3):
            hang[0][f"xn_{k + 1}_ngay"], hang[0][f"xn_{k + 1}_gt"] = o1[k] if k < len(o1) else (None, None)
            hang[1][f"xn_{k + 1}_ngay"], hang[1][f"xn_{k + 1}_gt"] = (None, None)
        return pd.DataFrame(hang)

    lan = [("2026-01-02", 80.0), ("2026-04-05", 85.0), ("2026-09-07", 90.0)]
    return ban(lan), ban([lan[0], lan[2]]), ban([lan[2], lan[0], lan[1]])


def test_dong_thuan_form_lap_so_theo_ngay_khong_theo_thu_tu_o(tmp_path):
    a, thieu_mot, doi_cho = _hai_ban_form_lap(tmp_path)
    mot_lan, lap = P.truong_nhap_tay(tmp_path, "T", list(a.columns))
    assert mot_lan == ["ma", "tuoi"] and set(lap) == {"xn_ngay", "xn_gt"}  # cột calc chỉ lặp lại trường gốc nên bỏ
    ch = {**CH, "khoa": "ma"}
    kq = P.dong_thuan(a, thieu_mot, ch, nhap=(mot_lan, lap))["truong"]
    assert set(kq) == {"tuoi", "xn_ngay", "xn_gt"} and kq["xn_gt"]["form_lap"] is True
    assert kq["xn_gt"]["dong_thuan"] == 1 == kq["xn_gt"]["cung_trong"]  # hồ sơ 2 cùng không có lần nào
    kq = P.dong_thuan(a, doi_cho, ch, nhap=(mot_lan, lap))["truong"]
    assert kq["xn_gt"]["dong_thuan"] == 2 == kq["xn_ngay"]["dong_thuan"]  # cùng ba lần đo, chỉ khác chỗ ghi


def test_luot_dong_thuan_that_bo_cot_may_tinh_va_so_form_lap_theo_ngay(tmp_path, monkeypatch):
    """Nối dây: lượt chạy thật (đọc hai tệp trích của đề tài) dùng danh sách trường nhập tay của từ điển."""
    d = _de_tai(tmp_path)
    (d / "G5_REDCap_dictionary_BS.csv").unlink()
    a, _thieu, doi_cho = _hai_ban_form_lap(d)
    a.to_csv(d / "a.csv", index=False)
    doi_cho.to_csv(d / "b.csv", index=False)
    _vao_tien_trinh(monkeypatch, tmp_path, d)
    kq = P.tinh("BS", "dong_thuan", {**CH, "khoa": "ma", "tep_a": "a.csv", "tep_b": "b.csv"}, None, "G6_DT")[0]
    assert set(kq["truong"]) == {"tuoi", "xn_ngay", "xn_gt"} and kq["truong"]["xn_gt"]["dong_thuan"] == 2


def test_truong_nhap_tay_khong_doc_duoc_tu_dien_thi_giu_moi_cot(tmp_path):
    assert P.truong_nhap_tay(tmp_path, "T", ["a", "b"]) == (["a", "b"], {})


def test_chi_muc_dong_thuan_noi_so_truong_lech():
    def cau(tl):
        b = {"n_cap": 39, "truong": {f"t{i}": {"ty_le": x} for i, x in enumerate(tl)}}
        return P.tom_chi_muc("dong_thuan", b)["chu"]

    assert ("1/3 trường nhập tay có hồ sơ lệch, đồng thuận thấp nhất 97,4%; 39 hồ sơ trích hai lần"
            in cau([1, 38 / 39, 1]))
    assert "cả 2 trường nhập tay khớp ở mọi hồ sơ" in cau([1, 1])


# ───────────────────────── mức không có người ─────────────────────────
def test_hai_nhom_muc_chi_mot_ben_co_ghi_khong_nguoi():
    df = pd.DataFrame({"n": [1, 1, 1, 2, 2], "k": [1, 2, 3, 1, 1]})
    ch = {"nhom_a": {"nhan": "A", "dieu_kien": "n == 1", "bien": {"k": "k"}},
          "nhom_b": {"nhan": "B", "dieu_kien": "n == 2", "bien": {"k": "k"}}, "bien_phan_loai": ["k"]}
    kq = P.so_sanh_hai_nhom(df, ch, lambda bt: P.danh_gia(df, bt))["nhom"]
    a, b = (kq[x]["bien"]["k"]["muc"] for x in ("nhom_a", "nhom_b"))
    assert list(a) == list(b) and len(b) == 3
    assert [x["n"] for x in b.values()] == [2, 0, 0] and [x["ty_le"] for x in b.values()] == [1.0, 0.0, 0.0]


# ───────────────────────── số biến cố trên tham số của tập hẹp hơn ─────────────────────────
def test_epv_dem_lai_tren_nguoi_cua_chinh_do_nhay():
    day = _df_chon()
    hep = pd.concat([day[day.y == 1].head(70), day[day.y == 0]])
    ts, nk = P.quy_tac_epv(day, TS, Q, hep)
    assert nk["epv_cuoi"] == 20.0 and nk["tap_nay"] == {"so_nguoi_nhom_it_hon": 70, "so_tham_so": 5, "epv": 14.0}
    assert ts["covariates"] == ["k3", "np", "sc"]  # chỉ báo thêm, mô hình đã chọn không đổi
    assert "tap_nay" not in P.quy_tac_epv(day, TS, Q)[1] and "tap_nay" not in P.quy_tac_epv(day, TS, Q, day)[1]


# ───────────────────────── độ nhạy so với phân tích gốc ─────────────────────────
MOC = {"ty_le": 5.0, "ty_so": 10.0}


def _tom_pr(**he_so):
    return {"poisson_pr": {"results": [{"variable": k, "PR_adj": v} for k, v in he_so.items()]}}


def test_do_nhay_chi_dem_theo_sap_khong_phai_viec_cho():
    dem = {"ty_le": [{"cot": "dung", "chi_dem": True, "ly_do_nguong": "mẫu số 9 người, dưới 10 — chỉ báo n/N"}]}
    du = {"ty_le": [{"cot": "dung", "ty_le": 0.4}]}
    x = CS.so_voi_goc(dem, {}, dem, {}, "P3a", MOC)
    assert x["theo_sap"] is True and x["khong_so_duoc"].startswith("phân tích gốc có mẫu số 9 người")
    assert "không so theo SAP" in CS.dong_so_voi_goc(x) and "độ nhạy này có" in x["khong_so_duoc"]
    y = CS.so_voi_goc(_tom_pr(a=1.2), {}, du, {}, "P3a", MOC)
    assert "theo_sap" not in y and "chưa so được" in CS.dong_so_voi_goc(y)  # khác thước đo thật thì vẫn là việc chờ


@pytest.mark.parametrize("goc, moi, cs, chu", [(1.02, 0.998, 3, "1,020 → 0,998"), (1.2, 0.8, 2, "1,20 → 0,80"),
                                               (1.02, 1.01, 2, "1,02 → 1,01")])
def test_ty_so_doi_chieu_ma_lam_tron_thanh_mot_thi_in_ba_chu_so(goc, moi, cs, chu):
    sv = CS.so_voi_goc(_tom_pr(a=moi), {}, _tom_pr(a=goc), {}, "MT3", MOC)
    assert CS.so_le_doi_chieu(sv["hang"][0]) == cs and chu in CS.dong_so_voi_goc(sv)


def test_bien_chia_phan_vi_ke_mot_lan_o_cau_khong_so():
    sv = {"chi_mot_ben": ["tuoi_10", "tuoi_10_q_2", "tuoi_10_q_3", "bmi_q_2", "bmi"]}
    assert CS.bien_chi_mot_ben(sv) == ["tuoi_10", "bmi"] and CS.bien_chi_mot_ben({}) == []


# ───────────────────────── trang chỉ mục ─────────────────────────
def test_phan_tram_khac_khong_ma_lam_tron_thanh_khong_thi_ghi_nho_hon():
    assert [CS._pt(x) for x in (0, 0.0004, 0.0123, 1)] == ["0,0", "< 0,1", "1,2", "100,0"]
    assert "KTC 95% < 0,1–1,2" in CS._dong_ty_le([{"cot": "a", "ty_le": 0.2, "ci_95": [0.04, 1.2], "n": 469}])
    khau = {"nhan": "khâu A", "kieu": "phan_tram", "uoc_luong": 0.0021, "ci_95": [0.0004, 0.012]}
    assert CS._dong_bo_sung({"dong": [khau]}) == "Khâu A 0,2% (KTC 95% < 0,1–1,2)"


def test_muc_da_la_chu_thi_khong_them_chu_muc():
    b = {"loai": "mot_chieu", "bien": "nhom_g", "N": 30, "muc": [{"muc": "1", "ty_le": 0.4},
                                                                 {"muc": "Chưa có kết quả", "ty_le": 0.6}]}
    x = P.tom_chi_muc("bang_cheo", b)
    assert x["chu"] == "n = 30; mức 1: 40,0%; Chưa có kết quả: 60,0%" and x["bien_muc"] == "nhom_g"


def test_trang_chi_muc_in_noi_dung_va_nhan_bien():
    cm = {"study": "T", "luc": "2026-12-27", "dac_ta": {"tep": "x", "dau": "d", "duyet": "nháp"}, "kiem_cheo": False,
          "du_lieu_khoa": {"sha256": "0" * 64}, "dem": {}, "phan_tich": [
              {"id": "NC1", "vai": "mo_ta", "sap_muc": "4", "trang_thai": "DA_CHAY", "gate": "G6_NC1",
               "mo_ta": "Tỷ lệ `dung` trên người đủ điều kiện; mẫu số nhỏ chỉ báo số người",
               "uoc_luong": {"ty_le": [{"cot": "dung", "ty_le": 61.7, "ci_95": [49.0, 72.9], "n": 60}]}},
              {"id": "NC2", "vai": "mo_ta", "trang_thai": "DA_CHAY", "mo_ta": "Hai tỷ lệ",
               "uoc_luong": {"ty_le": [{"cot": x, "ty_le": tl, "n": 60} for x, tl in (("dung", 61.7), ("dat", 20.0))]}},
              {"id": "BC", "vai": "mo_ta", "trang_thai": "DA_CHAY", "mo_ta": "Phân bố nhóm",
               "uoc_luong": {"bo_sung": {"chu": "n = 30; mức 1: 40,0%; mức 2: 60,0%", "bien_muc": "nhom_g"}}},
              {"id": "MT", "vai": "phu", "trang_thai": "DA_CHAY", "mo_ta": "Mô hình", "bien": "dung",
               "uoc_luong": {"bo_sung": {"chu": "xem bảng"}}}]}
    may = CS.md_chi_muc(cm)
    nguoi = CS.md_chi_muc(cm, nhan={"dung": {"nhan": "Đang dùng thuốc A", "ma": {"0": "Không", "1": "Có"}},
                                    "nhom_g": {"nhan": "Nhóm eGFR", "ma": {"1": "Bình thường", "2": "Giảm nhẹ"}}})
    assert "| nội dung |" in may and "| gate |" not in may and "G6_NC1 |" not in may
    assert "| Tỷ lệ đang dùng thuốc A trên người đủ điều kiện; mẫu số nhỏ chỉ báo số người | Tỷ lệ 61,7% (KTC" in nguoi
    assert "`dung`" in may and "`dung`" not in nguoi and "Tỷ lệ đang dùng thuốc A: 61,7%; n = 60" in nguoi
    assert "Bình thường: 40,0%; Giảm nhẹ: 60,0%" in nguoi and "mức 1: 40,0%" in may
    assert "*Biến:*" in may and "*Biến:*" not in nguoi  # đã in nhãn thì không cần dòng giải thích tên
