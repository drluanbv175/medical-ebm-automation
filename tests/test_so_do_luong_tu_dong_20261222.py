"""Sơ đồ luồng tự điền từ tệp đi kèm và dữ liệu đã khoá (22/12/2026): đúng số, mỗi hồ sơ đếm một lần, không đoán, không
đè số người gõ, không vẽ khi lệch; tệp và dòng số cần cho sơ đồ bị đòi trước khi khoá dữ liệu. Dữ liệu tổng hợp."""

import csv
import json
import sys
from pathlib import Path

import pandas as pd
import pytest

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE / "tools"))

import hinh_g6 as HG  # noqa: E402
import so_do_luong_tu_dong as SDL  # noqa: E402
import so_lieu_kem as SLK  # noqa: E402

MA = "ZZCANARY-SO-DO-LUONG"
KHUNG = {"tep": "so_khung.csv", "khoa": "N_khung"}
KHAC = {"tep": "so_khung.csv", "khoa": "N_khac"}
HOP = ["Nguồn", "Mã khác", "Khung mẫu", "Không mở", "Đã mở", "Không đủ tiêu chuẩn", "Loại trừ", "Đưa vào phân tích"]
KHAI = {"hop": [
    {"buoc": HOP[0], "n": {"tong": [KHUNG, KHAC]}},
    {"buoc": HOP[1], "n": KHAC},
    {"buoc": HOP[2], "n": KHUNG},
    {"buoc": HOP[3], "n": {"hieu": [KHUNG, {"so_ho_so": True}]},
     "ly_do": [{"nhan": "Hồ sơ tập", "n": {"tep": "so_khung.csv", "khoa": "N_tap"}, "chi_khi_co": True},
               {"nhan": "Đủ cỡ mẫu", "con_lai": True}]},
    {"buoc": HOP[4], "n": {"so_ho_so": True}},
    {"buoc": HOP[5], "ly_do": [{"nhan": "Không mở được", "dk": "mo == 0", "chi_khi_co": True},
                               {"nhan": "Dưới 18", "dk": "tuoi < 18"}, {"nhan": "Một lượt khám", "dk": "luot == 1"}]},
    {"buoc": HOP[6], "ly_do": [{"nhan": "Có thai", "dk": "thai == 1"}]},
    {"buoc": HOP[7], "n": {"con_trong_luong": True}}]}
LOAI = ["chinh", "loai", "chinh", "loai", "chinh", "loai", "loai", "chinh"]
#: 10 hồ sơ; hồ sơ 2 vừa dưới 18 vừa một lượt khám vừa có thai, hồ sơ 4 vừa một lượt vừa có thai
DU_LIEU = pd.DataFrame({"mo": [1] * 10, "tuoi": [50, 17, 60, 40, 30, 70, 55, 44, 33, 66],
                        "luot": [2, 1, 1, 1, 3, 2, 2, 5, 2, 2], "thai": [0, 1, 0, 1, 1, 0, 0, 0, 0, 0]})


def _csv(p, cot, *dong):
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(cot)
        w.writerows(dong)
    return p


def _json(p, x):
    p.write_text(json.dumps(x, ensure_ascii=False), encoding="utf-8", newline="\n")


@pytest.fixture()
def d(tmp_path):
    goc = tmp_path / MA
    goc.mkdir()
    _json(goc / SDL.TEP_KHAI, KHAI)
    _csv(goc / "so_khung.csv", ["chi_so", "gia_tri"], ["N_khung", 200], ["N_khac", 7], ["N_tap", 3])
    _csv(goc / SDL.TEP_LUONG.format(study=MA), SDL.COT, *[[b, "", lo, "", ""] for b, lo in zip(HOP, LOAI)])
    return goc


def _nap(_cot=None):
    return DU_LIEU.copy()


def _bang(d):
    with (d / SDL.TEP_LUONG.format(study=MA)).open(encoding="utf-8", newline="") as fh:
        return {r["buoc"]: r for r in csv.DictReader(fh)}


def _go(d, buoc, n, ly_do=""):
    p = d / SDL.TEP_LUONG.format(study=MA)
    dong = list(_bang(d).values())
    for r in dong:
        if r["buoc"] == buoc:
            r["n"], r["ly_do"] = n, ly_do
    SDL._ghi_bang(p, dong)


def test_dien_dung_so_va_moi_ho_so_dem_mot_lan(d):
    kq = SDL.dien(MA, d, _nap)
    b = _bang(d)
    assert [b[x]["n"] for x in HOP] == ["207", "7", "200", "190", "10", "3", "1", "6"]
    # hồ sơ 2 chỉ tính ở lý do đầu tiên; «Không mở được» bằng 0 thì không in
    assert b[HOP[5]]["ly_do"] == "Dưới 18: 1; Một lượt khám: 2"
    assert b[HOP[6]]["ly_do"] == "Có thai: 1"
    assert b[HOP[3]]["ly_do"] == "Hồ sơ tập: 3; Đủ cỡ mẫu: 187"
    assert not kq["chua_co"]
    ng = json.loads((d / SDL.TEP_NGUON.format(study=MA)).read_text(encoding="utf-8"))
    assert "N_khung" in ng["hop"][2]["nguon"] and "tuoi < 18" in ng["hop"][5]["nguon_ly_do"]["Dưới 18"]


def test_ve_luon_va_doi_chieu_voi_phan_tich_chinh(d):
    ket = []
    chi_muc = {"phan_tich": [{"vai": "chinh", "uoc_luong": {"n_total": 6}}]}
    (d / "bieu-bang").mkdir()
    HG._so_do_luong(MA, d, d / "bieu-bang", chi_muc, "cross_sectional", ket, "vi", lambda s, c, loc: _nap())
    assert ket[0]["trang_thai"] == "DA_VE" and "tệp đi kèm và dữ liệu đã khoá" in ket[0]["mo_ta"]
    ket.clear()
    chi_muc["phan_tich"][0]["uoc_luong"]["n_total"] = 5
    HG._so_do_luong(MA, d, d / "bieu-bang", chi_muc, "cross_sectional", ket, "vi", lambda s, c, loc: _nap())
    assert ket[0]["trang_thai"] == "LOI" and "N = 5" in ket[0]["ly_do"]


def test_giu_so_nguoi_go_va_bao_khi_lech(d):
    _go(d, HOP[4], "10")
    SDL.dien(MA, d, _nap)
    assert _bang(d)[HOP[4]]["n"] == "10"
    _json(d / SDL.TEP_NGUON.format(study=MA), {"hop": []})  # số nay coi như của người
    _go(d, HOP[4], "11")
    with pytest.raises(SDL.LechSo, match="đã gõ 11, nguồn cho 10"):
        SDL.dien(MA, d, _nap)
    assert _bang(d)[HOP[4]]["n"] == "11"


def test_so_may_dien_duoc_cap_nhat_khi_nguon_doi(d):
    SDL.dien(MA, d, _nap)
    _csv(d / "so_khung.csv", ["chi_so", "gia_tri"], ["N_khung", 300], ["N_khac", 7], ["N_tap", 0])
    SDL.dien(MA, d, _nap)
    b = _bang(d)
    assert b[HOP[2]]["n"] == "300" and b[HOP[3]]["ly_do"] == "Đủ cỡ mẫu: 290"


def test_thieu_nguon_thi_de_trong_khong_doan(d):
    SDL.dien(MA, d, _nap)
    (d / "so_khung.csv").unlink()
    kq = SDL.dien(MA, d, _nap)
    b = _bang(d)
    assert [b[x]["n"] for x in HOP[:4]] == ["", "", "", ""] and b[HOP[7]]["n"] == "6"  # số cũ hết căn cứ ⇒ bỏ
    assert set(kq["chua_co"]) == set(HOP[:4]) and "so_khung.csv" in kq["chua_co"][HOP[2]]


def test_tep_khac_ban_khoa_khong_duoc_dung(d):
    _json(d / SLK.TEP_KHOA, {SLK.KHOA_MANIFEST: {"so_khung.csv": "0" * 64}})
    kq = SDL.dien(MA, d, _nap)
    assert "đã đổi sau khi khoá" in kq["chua_co"][HOP[2]] and _bang(d)[HOP[2]]["n"] == ""


def test_nguon_mau_thuan_thi_tu_choi(d):
    _csv(d / "so_khung.csv", ["chi_so", "gia_tri"], ["N_khung", 8], ["N_khac", 7], ["N_tap", 0])
    with pytest.raises(SDL.LechSo, match="Không mở"):  # mở 10 hồ sơ trong khung 8 người
        SDL.dien(MA, d, _nap)
    assert _bang(d)[HOP[2]]["n"] == ""


def test_ly_do_khong_cong_dung_so_cua_hop_thi_tu_choi(d):
    """Sổ ghi 5 người bị loại vì có thai, dữ liệu khoá đếm được 1 ⇒ dừng để đối chiếu, không in cả hai số."""
    khai = json.loads(json.dumps(KHAI))
    khai["hop"][6]["n"] = {"tep": "so_khung.csv", "khoa": "N_loai_tru"}
    _json(d / SDL.TEP_KHAI, khai)
    dong = [["N_khung", 200], ["N_khac", 7], ["N_tap", 0]]
    _csv(d / "so_khung.csv", ["chi_so", "gia_tri"], *dong, ["N_loai_tru", 5])
    with pytest.raises(SDL.LechSo, match="Loại trừ"):
        SDL.dien(MA, d, _nap)
    _csv(d / "so_khung.csv", ["chi_so", "gia_tri"], *dong, ["N_loai_tru", 1])
    assert SDL.dien(MA, d, _nap)["hop"][HOP[6]]["n"] == 1


def test_tong_cot_theo_loc(d):
    _csv(d / "so_chon.csv", ["loai", "moi"], ["tong", 5], ["tong", 6], ["tu_choi", 99])
    may = SDL._Tinh(d, _nap, [])
    ng = {"tep": "so_chon.csv", "cot": "moi", "loc": {"loai": "tong"}}
    assert may.gia_tri(ng)[0] == 11
    _csv(d / "so_chon.csv", ["loai", "moi"], ["tong", 5], ["tong", ""])
    with pytest.raises(SDL.ChuaCo):  # một ngày chưa ghi số ⇒ chưa có tổng, không cộng thiếu
        may.gia_tri(ng)


@pytest.mark.parametrize("sua, cau", [
    (lambda h: h.pop(), "chưa khai nguồn"),
    (lambda h: h[0].update(buoc="Lạ"), "không có trong sơ đồ"),
    (lambda h: h[4].update(n={"so_ho_so": True, "hop": HOP[0]}), "đúng một trong"),
    (lambda h: h[4].update(n={"hop": HOP[7]}), "không phải hộp đứng trên"),
    (lambda h: h[5].pop("ly_do"), "chưa khai «n»"),
    (lambda h: h[6]["ly_do"][0].update(dk="cot_la == 1"), "cột không có trong từ điển"),
    (lambda h: h[6]["ly_do"][0].update(dk="thai = = 1"), "điều kiện sai"),
])
def test_ban_khai_sai_bi_bat(d, sua, cau):
    khai = json.loads(json.dumps(KHAI))
    sua(khai["hop"])
    dong = [{"buoc": x} for x in HOP]
    loi = SDL.kiem_khai(khai, dong, set(DU_LIEU.columns))
    assert any(cau in x for x in loi), loi
    assert SDL.kiem_khai(KHAI, dong, set(DU_LIEU.columns)) == []


def test_ban_khai_khong_khop_so_do_thi_khong_dien(d):
    khai = json.loads(json.dumps(KHAI))
    khai["hop"].pop(1)
    _json(d / SDL.TEP_KHAI, khai)
    with pytest.raises(SDL.LoiKhai):
        SDL.dien(MA, d, _nap)


def test_khong_khai_thi_nguoi_dien_nhu_truoc(d):
    (d / SDL.TEP_KHAI).unlink()
    assert SDL.dien(MA, d, _nap) is None
    ket = []
    HG._so_do_luong(MA, d, d, None, "cross_sectional", ket, "vi", lambda s, c, loc: _nap())
    assert ket[0]["trang_thai"] == "CHUA_DU_SO"


def test_so_lieu_kem_doi_du_dong_truoc_khi_khoa_va_dung_khuon(d):
    _json(d / SLK.TEP_DAC_TA, {"phan_tich": [{"id": "P1", "tham_so": {"cau_hinh": {
        "tep_khung": "so_khung.csv", "khoa_khung": "N_khung"}}}]})
    assert SLK.danh_gia(d)["loi"] == []
    _csv(d / "so_khung.csv", ["chi_so", "gia_tri"], ["N_khung", 200], ["N_khac", 0], ["N_tap", ""])
    loi = SLK.danh_gia(d)["loi"]
    assert len(loi) == 1 and "N_tap" in loi[0]  # 0 là số thật, ô trống thì chưa có số
    (d / "so_khung.csv").unlink()
    assert SLK.dung_mau(d) == [(d / "so_khung.csv").resolve()] and SLK.dung_mau(d) == []
    with (d / "so_khung.csv").open(encoding="utf-8-sig", newline="") as fh:
        assert list(csv.reader(fh)) == [["chi_so", "gia_tri"], ["N_khung", ""], ["N_khac", ""], ["N_tap", ""]]
    assert SLK.danh_gia(d)["loi"]
    assert "có dòng N_khung, N_khac, N_tap" in SLK.mo_ta_can(d)[0]


@pytest.mark.parametrize("ma", ["btm-dtd2-ngoai-tru-BVQY175", "hai-long-benh-nhan-C1a-BVQY175"])
def test_ban_khai_hai_de_tai_that_khop_so_do_va_tu_dien(ma):
    d = BASE / "exports" / ma
    if not (d / SDL.TEP_KHAI).is_file():
        pytest.skip("bản sao kho không có đề tài thật")
    dong = SDL._doc_bang(d / SDL.TEP_LUONG.format(study=ma))
    khai = SDL.doc_khai(d)
    assert SDL.kiem_khai(khai, dong, SDL.cot_cua_de_tai(d, ma)) == []
    mau = {r["buoc"]: [x.split(":")[0].strip() for x in r["ly_do"].split("; ") if x.strip()] for r in dong}
    for h in khai["hop"]:  # mọi lý do của khuôn đã thống nhất đều có nguồn
        assert set(mau[h["buoc"]]) <= {x["nhan"] for x in h.get("ly_do") or []}
    assert set(SDL.tep_can(khai)) <= set(SLK.tep_can(SLK._doc_json(d / SLK.TEP_DAC_TA)))
