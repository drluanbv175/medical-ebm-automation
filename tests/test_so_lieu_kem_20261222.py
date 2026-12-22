"""Tệp số liệu đi kèm bộ dữ liệu chính (22/12/2026): biết cần tệp nào từ đặc tả, kiểm trước khi khoá, gắn băm bản khoá,
từ chối phân tích khi tệp khác bản đã khoá. Dữ liệu tổng hợp, không mạng."""

import csv
import json
import sys
from pathlib import Path

import pytest

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE / "tools"))
sys.path.insert(0, str(BASE / "tests"))

import g5_test_helpers as H  # noqa: E402
import lock_analysis_dataset as LAD  # noqa: E402
import phan_tich_sap_bo_sung as PTS  # noqa: E402
import so_lieu_kem as SLK  # noqa: E402

MA = "ZZCANARY-SO-LIEU-KEM"
DAC_TA = {"phan_tich": [
    {"id": "P1", "tham_so": {"cau_hinh": {"bien": "x", "tep_khung": "so_khung_mau.csv", "khoa_khung": "N_khung"}}},
    {"id": "P2", "tham_so": {"cau_hinh": {"tep_a": "trich_lai/a.csv", "tep_b": "trich_lai/b.csv", "khoa": "record_id",
                                          "bien_phan_loai": ["tha", "phan_loai"], "bien_dem": ["so_lan"]}}},
    {"id": "P3", "tham_so": {"cau_hinh": {"tep_so": "_so-chon.csv",
                                          "so_sanh": {"Giới": {"mau": "gioi", "so": "gioi"}}}}},
    {"id": "P4", "tham_so": {"cau_hinh": {"tep_n_tang": "his/N.csv", "tep_bo_ve": "his/bo_ve.csv", "bien_ngay": "thu",
                                          "bien_khung": "khung"}}},
    {"id": "P5", "tham_so": {"cau_hinh": {"tep_n_tang": "his/N.csv", "bien_ngay": "thu", "bien_khung": "khung"}}},
    {"id": "P6", "tham_so": {"loc": "x == 1"}}]}
RUT = {"phan_tich": [{"id": "P7", "tham_so": {"cau_hinh": {"tep_rut": "_so-rut.csv", "khoa_rut": "so_phieu_rut"}}}]}
SO = list(SLK.COT_SO_CHON_MAU)


def _csv(p, cot, *dong):
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(cot)
        w.writerows(dong)
    return p


@pytest.fixture()
def d(tmp_path):
    goc = tmp_path / "exports" / MA
    goc.mkdir(parents=True)
    (goc / SLK.TEP_DAC_TA).write_text(json.dumps(DAC_TA, ensure_ascii=False), encoding="utf-8", newline="\n")
    _csv(goc / SLK.TEP_PHAI_SINH, ["ten_bien", "nhan"], ["phan_loai", "Phân loại"])
    return goc


def _du(d):
    _csv(d / "so_khung_mau.csv", ["chi_so", "gia_tri"], ["N_khung", "4200"], ["ho_so_da_mo", "500"])
    for t in "ab":
        _csv(d / f"trich_lai/{t}.csv", ["record_id", "tha", "so_lan", "ngay_trich"], ["H1", 1, 2, "2027-02-01"],
             ["H2", 0, 1, "2027-02-02"])
    _csv(d / "_so-chon.csv", [*SO, "gioi", "ngay_khao_sat"], ["tong_hop", 9, 1, 0, 0, 8, 7, 1, "", "2027-02-01"],
         ["tu_choi", *[""] * 7, "1", "2027-02-01"])
    _csv(d / "his/N.csv", ["thu", "khung", "N_h"], [1, 1, 30])
    _csv(d / "his/bo_ve.csv", SLK.COT_BO_VE, [100, 5, 40, 30, 60])


def test_can_tep_nao_doc_tu_dac_ta():
    can = SLK.tep_can(DAC_TA)
    assert set(can) == {"so_khung_mau.csv", "trich_lai/a.csv", "trich_lai/b.csv", "_so-chon.csv", "his/N.csv",
                        "his/bo_ve.csv"}
    assert can["his/N.csv"]["phan_tich"] == ["P4", "P5"] and can["his/N.csv"]["cot"] == ["thu", "khung", "N_h"]
    assert can["_so-chon.csv"]["cot"] == [*SO, "gioi"]


def test_so_phieu_rut_khong_la_so_that_o_trong_thi_doi(tmp_path):
    """22/12/2026: 0 phiếu rút là số đếm hợp lệ; ô trống hoặc thiếu dòng thì chưa đạt."""
    can = SLK.tep_can(RUT)["_so-rut.csv"]
    p = tmp_path / "_so-rut.csv"
    _csv(p, ["chi_so", "gia_tri"], ["so_phieu_rut", 0])
    assert SLK.kiem_mot_tep(p, can) == []
    for dong in (["so_phieu_rut", ""], ["khac", 1]):
        _csv(p, ["chi_so", "gia_tri"], dong)
        assert any("so_phieu_rut" in x for x in SLK.kiem_mot_tep(p, can))


def test_moi_khoa_tep_cua_dac_ta_deu_duoc_kiem():
    assert set(SLK.TEN) == set(SLK.KHOA_TEP) and PTS.KHOA_TEP is SLK.KHOA_TEP


def test_chua_co_dac_ta_thi_khong_doi_tep_nao(tmp_path):
    assert SLK.danh_gia(tmp_path) == {"tep": {}, "loi": []}


def test_dac_ta_hong_thi_khong_im_lang(d):
    (d / SLK.TEP_DAC_TA).write_text("{hỏng", encoding="utf-8", newline="\n")
    assert SLK.danh_gia(d)["loi"]


def test_thieu_het_thi_bao_du_sau_tep(d):
    kq = SLK.danh_gia(d)
    assert len(kq["loi"]) == 6 and all("chưa có tệp" in x for x in kq["loi"])
    mo_ta = "\n".join(SLK.mo_ta_can(d))
    assert "N_khung" in mo_ta and "so_lan" in mo_ta and "phan_loai" not in mo_ta  # biến phái sinh máy tự tính


def test_du_tep_thi_dat(d):
    _du(d)
    kq = SLK.danh_gia(d)
    assert kq["loi"] == [] and all(m["sha256"] for m in kq["tep"].values()) and SLK.mo_ta_can(d) == []


@pytest.mark.parametrize("tep,cot,dong,ly", [
    ("so_khung_mau.csv", ["chi_so", "gia_tri"], [["ho_so_da_mo", "5"]], "N_khung"),
    ("so_khung_mau.csv", ["chi_so", "gia_tri"], [["N_khung", "0"]], "N_khung"),
    ("so_khung_mau.csv", ["chi_so"], [["N_khung"]], "thiếu cột: gia_tri"),
    ("trich_lai/a.csv", ["record_id", "tha", "so_lan"], [], "chưa có số liệu"),
    ("trich_lai/a.csv", ["record_id", "tha", "so_lan"], [["H1", 1, 1], ["H1", 1, 1]], "đúng một dòng"),
    ("trich_lai/a.csv", ["record_id", "tha", "so_lan"], [["", 1, 1]], "đúng một dòng"),
    ("trich_lai/a.csv", ["record_id", "tha", "so_lan", "ghi_chu"], [["H1", 1, 1, "gọi 0912345678"]], "định danh"),
    ("_so-chon.csv", [*SO, "gioi"], [["tu_choi", *[""] * 7, "1"]], "tong_hop"),
    ("his/N.csv", ["thu", "khung"], [[1, 1]], "thiếu cột: N_h")])
def test_tep_chua_dat_neu_dung_ly_do(d, tep, cot, dong, ly):
    _du(d)
    _csv(d / tep, cot, *dong)
    kq = SLK.danh_gia(d)
    assert len(kq["loi"]) == 1 and tep in kq["loi"][0] and ly in kq["loi"][0]
    assert kq["tep"][tep]["sha256"] is None


def test_tep_json_so_khung(d):
    dt = {"phan_tich": [{"id": "P1", "tham_so": {"cau_hinh": {"tep_khung": "so.json", "khoa_khung": "N"}}}]}
    (d / SLK.TEP_DAC_TA).write_text(json.dumps(dt), encoding="utf-8", newline="\n")
    for noi_dung, dat in (({"N": 4200}, True), ({"M": 1}, False), ({"N": 0}, False)):
        (d / "so.json").write_text(json.dumps(noi_dung), encoding="utf-8", newline="\n")
        assert (SLK.danh_gia(d)["loi"] == []) is dat


def _khoa(d, monkeypatch, tmp_path):
    H.configure_test_signing_key(tmp_path, monkeypatch)
    sach = _csv(tmp_path / "df_clean.csv", ["record_id", "age", "primary_outcome"], ["S001", 45, 1.2],
                ["S002", 50, 2.1])
    return H.prepare_locked_g5_study(MA, sach, exports_root=d.parent, repo_root=tmp_path)


def test_ban_khoa_ghi_bam_tep_kem_va_phan_tich_tu_choi_tep_khac(d, monkeypatch, tmp_path):
    _du(d)
    _khoa(d, monkeypatch, tmp_path)
    mf = json.loads((d / SLK.TEP_KHOA).read_text(encoding="utf-8"))
    assert mf["status"] == LAD.LOCKED_STATUS and set(mf[SLK.KHOA_MANIFEST]) == set(SLK.tep_can(DAC_TA))
    assert PTS.tep_de_tai(d, "so_khung_mau.csv").is_file()
    _csv(d / "so_khung_mau.csv", ["chi_so", "gia_tri"], ["N_khung", "9999"])
    with pytest.raises(PTS.TuChoi, match="đã đổi sau khi khoá"):
        PTS.tep_de_tai(d, "so_khung_mau.csv")
    _csv(d / "them_sau.csv", ["a"], [1])
    with pytest.raises(PTS.TuChoi, match="không có trong bản khoá"):
        PTS.tep_de_tai(d, "them_sau.csv")


def test_thieu_tep_kem_thi_khong_khoa_duoc(d, monkeypatch, tmp_path):
    _du(d)
    (d / "his/bo_ve.csv").unlink()
    with pytest.raises(AssertionError) as e:
        _khoa(d, monkeypatch, tmp_path)
    assert "so_lieu_kem" in str(e.value) and "his/bo_ve.csv" in str(e.value)
    assert SLK.KHOA_MANIFEST == "so_lieu_kem"


def test_ban_khoa_lap_truoc_quy_dinh_van_doc_duoc(d):
    _du(d)
    (d / SLK.TEP_KHOA).write_text(json.dumps({"status": LAD.LOCKED_STATUS}), encoding="utf-8", newline="\n")
    assert SLK.lech_ban_khoa(d, "his/N.csv") is None


# ── nhận tệp vào đúng chỗ
def test_nhan_tep_theo_ten_va_giu_ban_cu(d, tmp_path):
    moi = _csv(tmp_path / "vao/N.csv", ["thu", "khung", "N_h"], [1, 1, 31])
    _du(d)
    dich = SLK.nhan(MA, moi, exports=d.parent)
    assert dich == d / "his/N.csv" and dich.read_bytes() == moi.read_bytes()
    cu = list((d / "his").glob("N.thay-*.csv"))
    assert len(cu) == 1 and "30" in cu[0].read_text(encoding="utf-8")
    SLK.nhan(MA, moi, exports=d.parent)  # đưa lại đúng tệp đó: không sinh thêm bản cũ
    assert len(list((d / "his").glob("N.thay-*.csv"))) == 1


def test_nhan_tu_choi_dung_ly_do(d, tmp_path):
    la = _csv(tmp_path / "vao/la.csv", ["thu", "khung", "N_h"], [1, 1, 31])
    with pytest.raises(ValueError, match="--cho"):
        SLK.nhan(MA, la, exports=d.parent)
    with pytest.raises(ValueError, match="không cần tệp"):
        SLK.nhan(MA, la, "khac.csv", exports=d.parent)
    with pytest.raises(ValueError, match="thiếu cột"):
        SLK.nhan(MA, la, "so_khung_mau.csv", exports=d.parent)
    assert not (d / "so_khung_mau.csv").exists()
    xl = tmp_path / "vao/N.xlsx"
    xl.write_bytes(b"x")
    with pytest.raises(ValueError, match="CSV"):
        SLK.nhan(MA, xl, exports=d.parent)
    (d / SLK.TEP_KHOA).write_text(json.dumps({"status": LAD.LOCKED_STATUS}), encoding="utf-8", newline="\n")
    with pytest.raises(ValueError, match="đã khoá"):
        SLK.nhan(MA, la, "his/N.csv", exports=d.parent)


def test_ban_trich_lai_excel_va_dang_dai_duoc_chuyen(d, tmp_path, monkeypatch):
    goi = []

    def gia_nhap(lenh):
        goi.append(lenh[0])
        _csv(Path(lenh[lenh.index("--ra") + 1]) / "a.csv", ["record_id", "redcap_repeat_instrument", "tha", "so_lan"],
             ["H1", "", 1, 2], ["H1", "xn", "", ""])
        return 0

    def gia_xoay(lenh):
        goi.append(lenh[0])
        _csv(Path(lenh[lenh.index("--ra") + 1]), ["record_id", "tha", "so_lan"], ["H1", 1, 2])
        return 0

    import bien_phai_sinh as BPS
    import nhap_lieu_excel as NLE

    monkeypatch.setattr(NLE, "main", gia_nhap)
    monkeypatch.setattr(BPS, "main", gia_xoay)
    xl = tmp_path / "vao/a.xlsx"
    xl.parent.mkdir()
    xl.write_bytes(b"x")
    dich = SLK.nhan(MA, xl, exports=d.parent)
    assert goi == ["nhap", "xoay"] and dich == d / "trich_lai/a.csv"
    assert dich.read_text(encoding="utf-8") == "record_id,tha,so_lan\nH1,1,2\n"
    monkeypatch.setattr(BPS, "main", lambda _l: 1)
    dich.unlink()
    with pytest.raises(ValueError, match="xoay"):
        SLK.nhan(MA, xl, exports=d.parent)
    monkeypatch.setattr(NLE, "main", lambda _l: 1)
    with pytest.raises(ValueError, match="bộ nhập liệu"):
        SLK.nhan(MA, xl, exports=d.parent)


def test_dong_lenh_bao_ma_thoat(d, tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(SLK, "BASE", tmp_path)
    assert SLK.main(["xem", "--study", MA]) == 1 and "chưa có tệp" in capsys.readouterr().out
    _du(d)
    assert SLK.main(["xem", "--study", MA, "--json"]) == 0
    la = _csv(tmp_path / "vao/la.csv", ["a"], [1])
    assert SLK.main(["nhan", "--study", MA, "--tep", str(la)]) == 3
