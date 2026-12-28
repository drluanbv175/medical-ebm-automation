"""Cầu nối R và SPSS hiểu bảng rộng của đề tài có biểu mẫu lặp (28/12/2026).

Diễn tập trọn kế hoạch phân tích trên phiếu giả: bộ dữ liệu khoá là bảng rộng sau xoay (`hba_1_gt`, `hba_2_gt`…) còn
từ điển khai trường dạng dài (`hba_gt`). Bộ làm sạch, bộ khoá và cổng G5 hiểu quan hệ này từ 22/12/2026; cầu nối R từ
chối cả bộ dữ liệu, cầu nối SPSS lấy tên cột làm nhãn, và khối tính lại biến phái sinh từ chối mọi biến đọc cả nhóm
lặp. Cùng lượt ấy, mô hình có biến đầu tiên là tuổi ra Bảng 1 chia mỗi tuổi một cột, và lệnh SPSS của bảng này vượt số
biến tối đa. Số liệu ở đây dựng riêng cho kiểm thử."""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import bien_phai_sinh as BPS  # noqa: E402
import cau_noi_r as R  # noqa: E402
import cau_noi_spss as S  # noqa: E402
import run_stats_analysis as RSA  # noqa: E402
import test_chay_sap_g6_20261114 as CSG  # noqa: E402

MA = "ZZLAP"
COT = ["Variable / Field Name", "Form Name", "Field Type", "Field Label", "Choices, Calculations, OR Slider Labels",
       "Text Validation Type OR Show Slider Number", "Text Validation Min", "Text Validation Max", "Identifier?",
       "Branching Logic (Show field only if...)", "Field Annotation"]
SO_O = 3


def _ghi(p: Path, dong: list) -> None:
    with p.open("w", encoding="utf-8", newline="") as f:
        csv.writer(f).writerows(dong)


@pytest.fixture()
def de_tai(tmp_path, monkeypatch):
    """Đề tài có một biểu mẫu lặp ba ô, bộ dữ liệu là bảng rộng, biến phái sinh đọc cả nhóm."""
    d = tmp_path / MA
    d.mkdir()
    monkeypatch.setattr(S, "EXPORTS", tmp_path)

    def tu_dien(dinh_danh: str = "") -> Path:
        p = d / f"G5_REDCap_dictionary_{MA}.csv"
        _ghi(p, [COT, ["record_id", "goc", "text", "Mã hồ sơ", "", "", "", "", "", "", ""],
                 ["so_lan_hba", "goc", "text", "Số lần làm HbA1c", "", "integer", "0", "", "", "", ""],
                 ["hba_ngay", "ket_qua_hba", "text", "HbA1c: ngày", "", "date_dmy", "", "", dinh_danh, "", ""],
                 ["hba_gt", "ket_qua_hba", "text", "HbA1c: giá trị", "", "number", "3", "20", "", "",
                  "Tên SPSS: hba_goc"],
                 ["hba_may", "ket_qua_hba", "radio", "Máy xét nghiệm", "1, Máy A | 2, Máy B", "", "", "", "", "", ""]])
        return p

    _ghi(d / "_nhom-lap.csv", [["nhom", "form", "truong_ngay", "so_o", "truong_dem", "ghi_chu"],
                               ["hba", "ket_qua_hba", "hba_ngay", str(SO_O), "so_lan_hba", ""]])
    cot = ["record_id", "so_lan_hba"] + [f"hba_{k}_{t}" for k in range(1, SO_O + 1) for t in ("ngay", "gt", "may")]
    _ghi(d / "khoa.csv", [cot, ["1", "2", "2026-01-05", "7.5", "1", "2026-06-05", "8.1", "2", "", "", ""],
                          ["2", "1", "2026-02-01", "6.2", "1", "", "", "", "", "", ""],
                          ["3", "0"] + [""] * 9])
    return d, tu_dien


def test_tu_dien_kem_cot_rong_mang_thuoc_tinh_cua_truong_goc(de_tai):
    d, tu_dien = de_tai
    p = tu_dien()
    td = S.them_cot_rong(S.doc_tu_dien(p), p)
    assert td["hba_2_gt"]["nhan"] == "HbA1c: giá trị (lần 2)"
    assert (td["hba_2_gt"]["min"], td["hba_2_gt"]["max"]) == ("3", "20")
    assert S.lua_chon(td["hba_3_may"]) == {"1": "Máy A", "2": "Máy B"}
    assert "hba_4_gt" not in td                                 # số ô theo khai báo, không đoán thêm
    assert S.ten_spss_tu_chu_thich(td["hba_1_gt"]) is None      # ba ô không được mang cùng một tên SPSS
    assert S.ten_spss_tu_chu_thich(td["hba_gt"]) == "hba_goc"   # trường gốc giữ nguyên


def test_khong_khai_nhom_lap_thi_tu_dien_giu_nguyen(de_tai):
    d, tu_dien = de_tai
    p = tu_dien()
    (d / "_nhom-lap.csv").unlink()
    goc = S.doc_tu_dien(p)
    assert S.them_cot_rong(goc, p) is goc


def test_khai_nhom_lap_sai_thi_tu_choi(de_tai):
    d, tu_dien = de_tai
    p = tu_dien()
    _ghi(d / "_nhom-lap.csv", [["nhom", "form", "truong_ngay", "so_o", "truong_dem", "ghi_chu"],
                               ["hba", "form_khong_co", "hba_ngay", "3", "", ""]])
    with pytest.raises(S.TuChoi, match="_nhom-lap.csv"):
        S.them_cot_rong(S.doc_tu_dien(p), p)


def test_cau_noi_r_nhan_bang_rong_va_van_chan_cot_la(de_tai):
    """Cột rộng của nhóm lặp là «có khai»; cột lạ vẫn bị từ chối; trường gốc định danh thì cột rộng cũng định danh."""
    d, tu_dien = de_tai
    p = tu_dien()
    assert R.kiem_pii(MA, d / "khoa.csv") == p
    van = (d / "khoa.csv").read_text(encoding="utf-8").splitlines()
    (d / "la.csv").write_text("\n".join([van[0] + ",hba_4_gt", *(x + "," for x in van[1:])]) + "\n",
                              encoding="utf-8", newline="\n")
    with pytest.raises(R.TuChoi, match="1 cột KHÔNG có trong từ điển"):
        R.kiem_pii(MA, d / "la.csv")
    tu_dien("y")
    with pytest.raises(R.TuChoi, match="ĐỊNH DANH.*hba_1_ngay"):
        R.kiem_pii(MA, d / "khoa.csv")


def _dac_ta(d: Path) -> None:
    _ghi(d / BPS.TEP_DAC_TA, [
        ["ten_bien", "cong_thuc", "kieu", "nhan", "nhan_gia_tri", "dinh_nghia", "quy_tac_ma_thieu"],
        ["hba_cao", 'co_it_nhat(ho("hba_{k}_gt", 1, "hba"), ">", 7) == 1', "nhi_phan", "Có HbA1c trên 7%", "", "", ""]])


def test_khoi_tinh_lai_cho_cau_noi_biet_nhom_lap(de_tai):
    """Biến đọc cả nhóm lặp: lượt Python tính được thì khối R, SPSS cũng phải sinh được."""
    d, tu_dien = de_tai
    tu_dien()
    _dac_ta(d)
    bien = {b.ten: b for b in BPS.doc_dac_ta(d)}
    tom = {"bien_phai_sinh": {"bien": {"hba_cao": {"dau": bien["hba_cao"].dau}}, "cot_ngay": []}}
    ma, ds, muc = BPS.khoi_cho_cau_noi(d, tom, "r", d / "khoa.csv")
    assert ds == ["hba_cao"] and muc["hba_cao"] == ["0", "1"] and "hba_3_gt" in ma
    assert "hba_3_gt" in BPS.ma_r_tinh_lai(d, d / "khoa.csv", ["hba_cao"])
    (d / "_nhom-lap.csv").unlink()                              # không khai nhóm: luật «mất kết quả» vẫn chặn
    with pytest.raises((BPS.TuChoi, BPS.LoiCongThuc)):
        BPS.khoi_cho_cau_noi(d, tom, "r", d / "khoa.csv")


@pytest.mark.parametrize("bo, cau, khong_co", [
    (["--khong-spss"], "✓ Python = R từng ô; SPSS không chạy", "= SPSS"),
    (["--khong-r", "--khong-spss"], "⚪ Chưa đối chiếu với phần mềm nào", "✓")])
def test_cau_ket_luan_doi_chieu_chi_ke_phan_mem_da_chay(de_tai, monkeypatch, capsys, bo, cau, khong_co):
    d, tu_dien = de_tai
    tu_dien()
    _dac_ta(d)
    monkeypatch.setattr(BPS, "_study_dir", lambda _ma: d)
    monkeypatch.setattr(BPS, "chay_r", lambda kq, ds, data, dm, _t: BPS.tinh_df(BPS._doc_csv_chu(data), kq, dm, ds))
    assert BPS.main(["doi-chieu", "--study", MA, "--data", str(d / "khoa.csv"), "--chi", "hba_cao", *bo]) == 0
    dong = capsys.readouterr().out.strip().splitlines()
    assert cau in dong[-1] and khong_co not in dong[-1], json.dumps(dong[-3:], ensure_ascii=False)


def test_dong_lenh_spss_qua_dai_duoc_ngat_va_giu_du_chu():
    """SPSS cắt đuôi dòng quá dài: lệnh xoá 800 biến tạm phải thành nhiều dòng ngắn, đủ tên, đúng thứ tự, một lệnh."""
    ten = [f"ebm_bps_{i}" for i in range(1, 801)]
    dai = "DELETE VARIABLES " + " ".join(ten) + "."
    ra = S.ngat_dong_dai(f"COMPUTE a = 1.\n{dai}\nEXECUTE.\n")
    dong = ra.split("\n")
    assert dong[0] == "COMPUTE a = 1." and dong[-2:] == ["EXECUTE.", ""]
    giua = dong[1:-2]
    assert len(giua) > 40 and max(map(len, giua)) <= S.DONG_SPSS_NGAT
    assert " ".join(" ".join(giua).split()) == dai
    assert all(x.startswith("  ") and not x.startswith("   ") for x in giua[1:])   # dòng nối phải thụt vào
    assert not any(x.endswith(".") for x in giua[:-1])


def test_ngat_dong_khong_dung_nhay_dau_cham_dau_sao_va_khoi_du_lieu():
    """Không ngắt trong nháy, sau dấu chấm hay trước dấu sao; khối dữ liệu và dòng vừa thì giữ nguyên."""
    nhan = "'" + "chữ có dấu cách " * 20 + "'"
    dai = "VALUE LABELS a " + " ".join(f"{i} {nhan}" for i in range(4)) + "."
    assert len(dai) > S.DONG_SPSS_TOI_DA
    cat = S.ngat_dong_dai(dai).split("\n")
    assert len(cat) > 1 and sum(x.count(nhan) for x in cat) == 4
    for so_hang, phep in (("1.", "+"), ("a", "*")):     # mỗi luật một phép tính riêng, để luật này không che luật kia
        cat = S.ngat_dong_dai("COMPUTE b = " + f" {phep} ".join([so_hang] * 600) + ".").split("\n")
        assert len(cat) > 5 and not any(x.endswith(".") for x in cat[:-1])
        assert not any(x.lstrip().startswith("*") for x in cat)
    khoi = "BEGIN DATA\n" + "1 " * 900 + "\nEND DATA.\n" + "A " * 900 + "B."
    cat = S.ngat_dong_dai(khoi).split("\n")
    assert cat[1] == "1 " * 900 and max(map(len, cat[3:])) <= S.DONG_SPSS_NGAT
    le = "* it's " + "x " * 900                       # nháy lẻ: không tách được trọn chữ thì để nguyên
    assert S.ngat_dong_dai(le) == le
    vua = "A " * (S.DONG_SPSS_TOI_DA // 2)
    assert S.ngat_dong_dai(vua) == vua


def test_moi_noi_sinh_cu_phap_spss_deu_qua_buoc_ngat_dong(de_tai, monkeypatch, tmp_path):
    """Cú pháp nhãn biến, phân tích, phân tích bổ sung và đối chiếu biến phái sinh: chỗ nào cũng qua bước ngắt dòng."""
    d, tu_dien = de_tai
    tu_dien()
    _dac_ta(d)
    dau = "* DA QUA BUOC NGAT DONG.\n"
    monkeypatch.setattr(S, "ngat_dong_dai", lambda s: dau + s)
    bien = [{"cot": c, "ten": c, "so": True, "bo": False, "muc_do": "SCALE", "nhan": c, "muc": m, "nhan_gia_tri": {},
             "ma_chu": {}, "ma_thieu_so": []} for c, m in (("kq", ["0", "1"]), ("nhom", ["0", "1"]), ("a", None),
                                                           ("b", None))]
    man = {"sav": str(tmp_path / "x.sav"), "bien": bien}
    dt = {"outcome": "kq", "group": "nhom", "covariates": ["a"], "outcome_type": "binary", "time": None, "event": None,
          "cot_cum": None, "thang_do": {"T": ["a", "b"]}, "vars_bang1": ["a"], "ty_le": ["kq"]}
    assert S.cu_phap_phan_tich("X", man, dt, tmp_path)[0].startswith(dau)
    assert S.cu_phap_bo_sung("X", man, dt, tmp_path)[0].startswith(dau)
    ghi = {}

    def gia(_py, doi_so, *, thu_muc, thoi_han=0):
        ghi["vb"] = Path(doi_so[1]).read_text(encoding="utf-8")
        return 1, "", "dừng ở đây"

    monkeypatch.setattr(S, "tim_spss", lambda: Path("python-cua-spss"))
    monkeypatch.setattr(S, "chay_spss", gia)
    monkeypatch.setattr(BPS, "doc_danh_muc_tu_dien", lambda *_a, **_k: BPS.DanhMuc(
        cot=set(BPS._doc_csv_chu(d / "khoa.csv").columns), ngay=set(), nguon="thử", nhom_lap=BPS.doc_nhom_lap(d)))
    dm = BPS.doc_danh_muc_tu_dien()
    kq = BPS.kiem_dac_ta(BPS.doc_dac_ta(d), dm)
    with pytest.raises(RuntimeError, match="dừng ở đây"):
        BPS.chay_spss_doi_chieu(kq, ["hba_cao"], d / "khoa.csv", d, MA, tmp_path)
    assert ghi["vb"].startswith(dau) and ghi["vb"].count(dau) == 2      # nhãn biến một lần, trọn tệp một lần


@pytest.mark.parametrize("k, n, mong", [(9, 22, "khop"), (8, 22, "lech"), (9, 21, "lech")])
def test_nhom_chi_bao_so_dem_thi_spss_so_so_dem_nhu_r(k, n, mong):
    """Mẫu số dưới mức SAP định trước: Python chỉ báo n/N, nên phần mềm thứ hai so số đếm, không ghi «không so được»."""
    tom = {"ty_le": [{"cot": "dat", "n": 22, "so_su_kien": 9, "ty_le": None, "chi_dem": "dưới 30 người"}]}
    dong = S.doi_chieu_ty_le(tom, {"ty_le": {"dat": {"n": n, "so_su_kien": k, "ty_le": k / n,
                                                     "ci_doc_lap": [0.23, 0.61]}}})
    assert [x["trang_thai"] for x in dong] == [mong] and dong[0]["muc"].startswith("Số đếm")


# ── Bảng 1 khi phơi nhiễm là con số nhiều giá trị, và khi bảng rộng có hàng trăm cột ───────────────────────
@pytest.mark.parametrize("gia_tri, kieu, mo_hinh, phan_loai, mong", [
    (range(40), "poisson_pr", True, False, True),       # tuổi là biến đầu tiên của mô hình
    (range(40), "ordinal", True, True, True),           # luật cũ của kết cục thứ bậc giữ nguyên
    (range(10), "binary", True, False, False),          # mười giá trị trở xuống: vẫn chia cột
    (range(12), "binary", True, True, False),           # mười hai khoa, khai phân loại
    (range(12), "binary", False, False, False),         # mô tả theo tháng, không kèm mô hình
    ([f"khoa {i}" for i in range(12)], "binary", True, False, False)])
def test_phoi_nhiem_la_con_so_thi_bang_1_khong_chia_cot(gia_tri, kieu, mo_hinh, phan_loai, mong):
    assert RSA.phoi_nhiem_khong_chia_cot(pd.Series(list(gia_tri) * 3), kieu, mo_hinh, phan_loai) is mong


def test_mo_hinh_co_bien_dau_la_con_so_ra_bang_1_mot_nhom(tmp_path, monkeypatch):
    """Lượt chạy thật: kết cục nhị phân, biến đầu tiên có hàng trăm giá trị ⇒ một cột «Toàn bộ», đủ biến của mô hình."""
    CSG._de_tai(tmp_path)
    d = tmp_path / "exports" / "SAP"
    CSG._vao_tien_trinh(monkeypatch, tmp_path, d)
    monkeypatch.setattr(sys, "argv", ["run_stats_analysis.py", "--data", str(d / "05_clean_locked" / "k.csv"),
                                      "--study", "SAP", "--gate", "G6", "--outcome", "nhom", "--group", "cho",
                                      "--covariates", "kg", "--hiep-bien-phan-loai", "kg", "--outcome-type", "binary",
                                      "--n-imputations", "2", "--don-vi-phoi-nhiem", "10"])
    RSA.main()
    t1 = json.loads((d / "G6_analysis_summary.json").read_text(encoding="utf-8"))["table1"]
    assert list(t1["n_per_group"].values()) == [300] and {r["variable"] for r in t1["rows"]} == {"cho", "kg"}


def _man_spss(tmp_path, so_cot: int, muc_nhom) -> dict:
    cot = [("kq", ["0", "1"]), ("nhom", muc_nhom), *((f"c{i}", ["0", "1"]) for i in range(so_cot))]
    return {"sav": str(tmp_path / "x.sav"), "bien": [
        {"cot": c, "ten": c, "so": True, "bo": False, "muc_do": "NOMINAL" if m else "SCALE", "nhan": c, "muc": m,
         "nhan_gia_tri": {}, "ma_chu": {}, "ma_thieu_so": []} for c, m in cot]}


def test_bang_1_cua_bang_rong_chia_thanh_nhieu_lenh_spss(tmp_path):
    """SPSS nhận tối đa 200 biến ở một lệnh CROSSTABS: 420 cột phải thành nhiều lệnh, đủ cột, không trùng."""
    dt = {"outcome": "kq", "group": "nhom", "covariates": [], "outcome_type": "binary", "time": None, "event": None,
          "cot_cum": None}
    vb = S.cu_phap_phan_tich("X", _man_spss(tmp_path, 420, ["0", "1"]), dt, tmp_path)[0]
    khoi = vb.split("/TAG='bang1'.")[1].split("OMSEND TAG='bang1'.")[0]
    ds = [x.split("BY nhom")[0].split() for x in khoi.split("CROSSTABS /TABLES=")[1:]]
    assert len(ds) > 2 and max(map(len, ds)) < 200
    assert [c for x in ds for c in x] == [f"c{i}" for i in range(420)]


@pytest.mark.parametrize("muc, them, co_bang", [
    (None, {}, False),                                                      # tuổi: không chia cột, như Python
    ([str(i) for i in range(12)], {}, False),
    ([str(i) for i in range(12)], {"kieu_nhom": "phan_loai"}, True),        # mười hai khoa khai phân loại
    (["0", "1"], {}, True)])
def test_spss_theo_cung_luat_bang_1_voi_python(tmp_path, muc, them, co_bang):
    dt = {"outcome": "kq", "group": "nhom", "covariates": [], "outcome_type": "binary", "time": None, "event": None,
          "cot_cum": None, **them}
    vb, canh_bao, _ = S.cu_phap_phan_tich("X", _man_spss(tmp_path, 3, muc), dt, tmp_path)
    assert ("/TAG='bang1'" in vb) is co_bang
    assert any("bỏ phân nhóm theo nhom" in c for c in canh_bao) is not co_bang
