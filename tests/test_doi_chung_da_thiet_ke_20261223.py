"""Đối chứng công khai theo thiết kế (23/12/2026): bộ máy G6 chạy trên dữ liệu THẬT, so với số bài báo in.

Mỗi thiết kế khoá đúng tập ô trùng / lệch đã đo. Bộ máy đổi làm một ô trùng thành lệch (hoặc ngược lại) ⇒ đỏ. Bộ không
tái lập được vẫn nằm trong test với kết KHONG_DAT, để không ai đọc nhầm thành đạt.
"""
from __future__ import annotations

import csv
import re
import sys
from collections import Counter
from pathlib import Path

import pytest

GOC = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(GOC / "tools"))
import doi_chung_da_thiet_ke as D  # noqa: E402

BO = sorted(D.CHAY)


@pytest.fixture(scope="module")
def kq():
    nho: dict = {}

    def lay(bo: str) -> dict:
        if bo not in nho:
            nho[bo] = D.chay(bo)
        return nho[bo]

    return lay


def _theo(k: dict) -> dict:
    ra: dict = {}
    for d in k["dong"]:
        ra.setdefault(d["trang_thai"], set()).add(d["ma"])
    return ra


# ───────────────────────────── phép so và tệp dữ liệu ─────────────────────────────


def test_dung_sai_dung_nua_don_vi_cuoi():
    assert D.khop(0.8249, 0.82, 2) and D.khop(0.825, 0.82, 2)
    assert not D.khop(0.8251, 0.82, 2) and not D.khop(0.8149, 0.82, 2)
    assert not D.khop(None, 0.82, 2) and not D.khop(float("nan"), 0.82, 2)
    assert D.cat_duoi(1.4299, 2) == 1.42 and D.cat_duoi(1.43, 2) == 1.43


def test_moi_bo_da_dang_ky_deu_co_loi_ra():
    khai = D.khai_tep()
    khong = {b for b in khai if khai[b].get("khong_chay_duoc")}
    assert set(D.CHAY) == set(D.DUNG) and not set(D.CHAY) & khong
    assert set(D.CHAY) | khong == set(D.dang_ky()) == set(khai)


@pytest.mark.parametrize("bo", BO)
def test_tep_dan_xuat_dung_bam_va_khong_ma_nguoi(bo):
    k = D.khai_tep()[bo]
    assert all(re.fullmatch(r"[0-9a-f]{64}", t["sha256"]) and t["byte"] > 0 and t["url"].startswith("https://")
               for t in k["tep_goc"])
    assert len(D.doc(bo)) == k["dan_xuat"]["so_dong"]
    with (D.THU_MUC_CSV / k["dan_xuat"]["tep"]).open(encoding="utf-8", newline="") as f:
        cot = next(csv.reader(f))
    cam = re.compile(r"(^|_)(id|stt|ma|ten|name|email|ngay_sinh|dob|dia_chi|record)($|_)")
    assert not [c for c in cot if cam.search(c)]


def test_tep_bi_sua_thi_tu_choi_doc(tmp_path):
    bo = "thuan_tap_suy_tim"
    p = tmp_path / "x.csv"
    nd = (D.THU_MUC_CSV / f"{bo}.csv").read_text(encoding="utf-8")
    p.write_text(nd, encoding="utf-8", newline="\r\n")
    assert len(D.doc(bo, p)) == 299  # đổi xuống dòng kiểu Windows vẫn là cùng dữ liệu
    p.write_text(nd.replace("97,0,43.0", "97,1,43.0", 1), encoding="utf-8", newline="\n")
    with pytest.raises(D.LoiDuLieu):
        D.doc(bo, p)


def test_nguyen_nhan_sau_chi_nhan_dung_phan_da_chung_minh(monkeypatch):
    uoc = {"ma": "x", "gia_tri": 1.0, "ktc": [0.5, 2.0], "so_le": 1, "vai_tro": "bat_buoc", "mo_hinh_chinh": True}
    gia = {"g": {"thiet_ke": "COHORT", "nguon": {"pmid": "1"}, "uoc_luong": [uoc], "nguyen_nhan_khai_truoc": []}}
    monkeypatch.setattr(D, "dang_ky", lambda: gia)

    def tt(gt, ktc, sau=None):
        k = D.doi_chieu("g", {"x": {"gia_tri": gt, "ktc": ktc}} if gt else {}, sau or {})
        return k["dong"][0]["trang_thai"], k["ket"]

    cm = {"x": {"ly_do": "a", "bang_chung": "b", "phan": ["gia_tri"]}}
    assert tt(1.0, [0.5, 2.0]) == ("TRUNG", "DAT")
    assert tt(1.2, [0.5, 2.0]) == ("LECH_CHUA_RO", "KHONG_DAT")
    assert tt(1.2, [0.5, 2.0], cm) == ("LECH_CHUNG_MINH_SAU", "DAT")
    assert tt(1.2, [0.5, 2.2], cm) == ("LECH_CHUA_RO", "KHONG_DAT")  # KTC lệch thêm, chưa ai chứng minh
    assert tt(1.0, None) == ("LECH_CHUA_RO", "KHONG_DAT")
    assert tt(None, None) == ("KHONG_CO_SO", "KHONG_DAT")
    gia["g"]["nguyen_nhan_khai_truoc"] = [{"ma": ["x"], "phan": "so_le_cuoi", "ly_do": "c"}]
    assert tt(1.2, [0.5, 2.0]) == ("LECH_CHUA_RO", "KHONG_DAT")  # khai trước có điều kiện: phải chứng minh được
    assert tt(1.2, [0.5, 2.2], cm) == ("LECH_KHAI_TRUOC", "DAT")
    gia["g"]["nguyen_nhan_khai_truoc"] = [{"ma": ["x"], "phan": "ktc", "ly_do": "c"}]
    assert tt(1.0, [0.5, 2.2]) == ("LECH_KHAI_TRUOC", "DAT")
    assert tt(1.2, [0.5, 2.0]) == ("LECH_CHUA_RO", "KHONG_DAT")


def test_bang_tong_hop_du_moi_bo_va_cong_du(kq):
    ds = [kq(b) for b in BO]
    bang = D.bang_tong_hop(ds)
    for k in ds:
        assert sum(k["dem"].values()) == k["tong"] == len(D.dang_ky()[k["bo"]]["uoc_luong"])
        assert any(k["bo"] in d and d.rstrip(" |").endswith(k["ket"]) for d in bang.splitlines())


# ───────────────────────────── thuần tập sống còn ─────────────────────────────


def test_suy_tim_bo_may_trung_r_nhung_khong_ra_so_bai(kq):
    """Bộ máy trùng R coxph ở cả 13 HR và KTC, còn số bài in thì chỉ HR của tuổi tái lập được ⇒ KHÔNG ĐẠT, chưa rõ."""
    k = kq("thuan_tap_suy_tim")
    r = D.khai_tep()["thuan_tap_suy_tim"]["r_tham_chieu"]["gia_tri"]
    assert len(r) == 13
    for d in k["dong"]:
        assert (d["he"]["n"], d["he"]["bien_co"]) == (299, 96)
        for he, ref in zip([d["he"]["gia_tri"], *d["he"]["ktc"]], r[d["ma"][3:]]):
            assert abs(he - ref) <= 0.00051, (d["ma"], he, ref)
    assert _theo(k)["TRUNG"] == {"hr_tuoi"}
    assert Counter(d["trang_thai"] for d in k["dong"]) == {"TRUNG": 1, "LECH_CHUA_RO": 12}
    assert k["ket"] == "KHONG_DAT"


# ───────────────────────────── bệnh chứng ─────────────────────────────


def test_sinh_non_trung_r_va_lech_do_bai_cat_duoi(kq):
    k = kq("benh_chung_sinh_non_vn")
    r = D.khai_tep()["benh_chung_sinh_non_vn"]["r_tham_chieu"]["gia_tri"]
    assert len(r) == 10 and k["tong"] == 10
    for d in k["dong"]:
        for he, ref in zip([d["he"]["gia_tri"], *d["he"]["ktc"]], r[d["ma"][3:]]):
            assert abs(he - ref) <= 0.00051, (d["ma"], he, ref)
    theo = _theo(k)
    assert theo["TRUNG"] == {"or_nong_dan", "or_tien_su_sinh_non"} and set(theo) == {"TRUNG", "LECH_CHUNG_MINH_SAU"}
    assert k["ket"] == "DAT"
    assert all("cắt đuôi khớp 30/30" in d["bang_chung"] for d in k["dong"] if d["trang_thai"] != "TRUNG")


def test_cat_duoi_sai_mot_so_thi_bo_ca_phep_chung_minh():
    """Đổi một người trong dữ liệu ⇒ cắt đuôi không còn khớp trọn 30 số ⇒ mọi ô lệch quay về CHƯA RÕ."""
    bo = "benh_chung_sinh_non_vn"
    df = D.doc(bo).copy()
    df.loc[0, "thuoc_la_thu_dong"] = 1 - df.loc[0, "thuoc_la_thu_dong"]
    k = D.chay(bo, df)
    assert k["dem"]["LECH_CHUNG_MINH_SAU"] == 0 and k["ket"] == "KHONG_DAT"


# ───────────────────────────── độ chính xác chẩn đoán ─────────────────────────────


def test_dengue_trung_moi_o_tru_hai_ppv_da_khai_truoc(kq):
    k = kq("chan_doan_dengue")
    theo = _theo(k)
    assert theo["LECH_KHAI_TRUOC"] == {"ppv_hct", "ppv_li_bi"} and len(theo["TRUNG"]) == 30
    assert k["ket"] == "DAT"
    bai = D.dang_ky()["chan_doan_dengue"]["so_dem_bai"]
    he = {d["ma"]: d["he"] for d in k["dong"]}
    for dau, (tp, tn) in bai["duong_tinh_that_am_tinh_that"].items():
        assert (he[f"se_{dau}"]["k"], he[f"se_{dau}"]["n"]) == (tp, 23)
        assert (he[f"sp_{dau}"]["k"], he[f"sp_{dau}"]["n"]) == (tn, 127)
    assert (he["ppv_li_bi"]["k"], he["ppv_li_bi"]["n"]) == (1, 2)  # 50,0 %, bài in 15,3
    assert (he["ppv_hct"]["k"], he["ppv_hct"]["n"]) == (3, 7)  # 42,857 %, bài in 42,8


def test_bo_khong_chay_duoc_van_hien_trong_bang(kq):
    khai = D.khai_tep()
    bang = D.bang_tong_hop([kq(b) for b in BO])
    hong = [b for b in khai if khai[b].get("khong_chay_duoc")]
    assert hong
    for b in hong:
        assert b not in D.CHAY and f"| {b} |" in bang
    assert bang.count("KHÔNG CHẠY ĐƯỢC") == len(hong)


# ───────────────────────────── mô hình dự báo ─────────────────────────────


def test_pacd_he_so_trung_auc_con_ba_o_chua_ro(kq):
    k = kq("du_bao_pacd")
    he = {d["ma"]: d["he"] for d in k["dong"]}
    assert (he["or_pacd"]["n"], he["or_pacd"]["bien_co"]) == (1342, 150)
    assert (he["auc_than_kinh_pacd"]["n"], he["auc_than_kinh_pacd"]["bien_co"]) == (402, 94)
    r = D.khai_tep()["du_bao_pacd"]["r_tham_chieu"]["gia_tri"]
    for b in ("pacd", "spi"):
        assert [he[f"or_{b}"]["gia_tri"], *he[f"or_{b}"]["ktc"]] == pytest.approx(r[b], abs=1e-5)
    assert _theo(k) == {
        "TRUNG": {"or_pacd", "or_spi"}, "LECH_KHAI_TRUOC": {"ktc_or_pacd", "ktc_or_spi"},
        "LECH_CHUNG_MINH_SAU": {"auc_noi_khoa_pacd"},
        "LECH_CHUA_RO": {"auc_noi_khoa_pacd_spi", "auc_than_kinh_pacd", "auc_than_kinh_pacd_spi"}}
    assert k["ket"] == "KHONG_DAT"


# ───────────────────────────── phân tích gộp ─────────────────────────────


def test_polyphenol_lech_chi_do_cach_tinh_q_cua_revman(kq):
    k = kq("gop_polyphenol")
    assert _theo(k) == {
        "TRUNG": {"rr_so_bismuth", "rr_them_phac_do_4"},
        "LECH_KHAI_TRUOC": {"rr_gop", "rr_so_gia_duoc", "rr_them_phac_do_3"},
        "LECH_CHUNG_MINH_SAU": {"i2_gop"}, "KHONG_CO_SO": {"rr_tac_dung_phu"}}
    assert k["ket"] == "DAT"  # ô không có số là ước lượng phụ
    he = {d["ma"]: d["he"] for d in k["dong"]}
    assert he["rr_gop"]["k"] == 12 and he["rr_gop"]["gia_tri"] == pytest.approx(1.1707, abs=1e-4)
    rm = D.gop_revman(D.doc("gop_polyphenol"))
    assert [rm["rr"], *rm["ktc"], rm["i2"]] == pytest.approx([1.193, 1.030, 1.382, 68.27], abs=1e-2)


def test_polyphenol_cong_thuc_revman_khong_ra_so_bai_thi_khong_nhan():
    """Sửa một số đếm ⇒ công thức RevMan không còn ra số bài ⇒ nguyên nhân «phần mềm» không được nhận."""
    bo = "gop_polyphenol"
    df = D.doc(bo).copy()
    df.loc[df["nghien_cuu"] == "Zhang L", "bien_co_can_thiep"] += 6
    k = D.chay(bo, df)
    tt = {d["ma"]: d["trang_thai"] for d in k["dong"]}
    assert tt["rr_gop"] == tt["rr_so_gia_duoc"] == "LECH_CHUA_RO" and k["ket"] == "KHONG_DAT"


# ───────────────────────────── thử nghiệm ngẫu nhiên ─────────────────────────────


def test_prospect_rr_trung_het_hr_lech_do_mo_hinh_chung_breslow(kq):
    k = kq("rct_prospect")
    theo = _theo(k)
    assert theo["LECH_CHUNG_MINH_SAU"] == {"hr_hiv_so_chuan", "hr_hivlao_so_chuan"}
    assert set(theo) == {"TRUNG", "LECH_CHUNG_MINH_SAU"} and len(theo["TRUNG"]) == 10
    assert all(d["phan_lech"] == ["ktc"] for d in k["dong"] if d["trang_thai"] != "TRUNG")
    assert k["ket"] == "DAT"
    he = {d["ma"]: d["he"] for d in k["dong"]}
    assert [he[f"hr_{c}"]["bien_co"] for c in D.PROSPECT_CAP] == [13, 23, 20]
    assert he["rr_tu_vong_hivlao_so_chuan"]["n"] == 870


def test_prospect_doi_mot_bien_co_thi_khong_con_nhan_nguyen_nhan():
    bo = "rct_prospect"
    df = D.doc(bo).copy()
    i = df.index[(df["nhanh"] == 0) & (df["khoi_tri_lao"] == 1)][0]
    df.loc[i, "khoi_tri_lao"] = 0
    k = D.chay(bo, df)
    tt = {d["ma"]: d["trang_thai"] for d in k["dong"]}
    assert tt["hr_hiv_so_chuan"] == tt["hr_hivlao_so_chuan"] == "LECH_CHUA_RO" and k["ket"] == "KHONG_DAT"


def test_me_sang_auc_trung_he_so_lech_do_tep_thua_mot_ca(kq):
    k = kq("du_bao_me_sang")
    he = {d["ma"]: d["he"] for d in k["dong"]}
    assert (he["auc"]["n"], he["auc"]["bien_co"]) == (300, 82)
    assert _theo(k) == {"TRUNG": {"auc"}, "LECH_KHAI_TRUOC": {"ktc_auc"},
                        "LECH_CHUNG_MINH_SAU": {f"or_{b}" for b in D.ME_SANG_BIEN}}
    assert k["ket"] == "DAT"


def test_me_sang_ca_thua_phai_dung_so_ca_bai_ghi_moi_duoc_nhan():
    """Bớt sẵn một ca thì cả 15 số trùng thẳng; bớt nhầm một người không mê sảng thì nguyên nhân không còn được nhận."""
    bo = "du_bao_me_sang"
    df = D.doc(bo)
    ho_so = (df == [1, 0, 1, 1, 6, 30]).all(axis=1)
    assert ho_so.sum() == 3
    k = D.chay(bo, df.drop(index=df.index[ho_so][0]))
    assert {d["ma"] for d in k["dong"] if d["ma"].startswith("or_")} <= _theo(k)["TRUNG"]
    k = D.chay(bo, df.drop(index=df.index[df["me_sang"] == 0][0]))
    assert k["ket"] == "KHONG_DAT" and "LECH_CHUNG_MINH_SAU" not in _theo(k)


# ───────────────────────────── thuần tập thứ hai ─────────────────────────────


def test_ckd_route_bo_may_trung_r_nhung_bai_khong_tai_lap_duoc(kq):
    k = kq("thuan_tap_ckd_route")
    he = {d["ma"]: d["he"] for d in k["dong"]}
    r = D.khai_tep()["thuan_tap_ckd_route"]["r_tham_chieu"]["gia_tri"]
    assert len(r) == 9
    for ma, so in r.items():
        assert [he[f"hr_{ma}"]["gia_tri"], *he[f"hr_{ma}"]["ktc"]] == pytest.approx(so, abs=6e-4)
    assert (he["hr_tu_vong_tho"]["n"], he["hr_tu_vong_mh2"]["n"]) == (926, 920)
    theo = _theo(k)
    assert theo["TRUNG"] == {"hr_tim_mach_mh1", "hr_tu_vong_mh1"} and len(theo["LECH_CHUA_RO"]) == 7
    assert set(theo) == {"TRUNG", "LECH_CHUA_RO"} and k["ket"] == "KHONG_DAT"


def test_moi_thiet_ke_goc_co_it_nhat_mot_bo_chay_duoc():
    dk = D.dang_ky()
    assert {dk[b]["thiet_ke"] for b in D.CHAY} == {"RCT", "COHORT", "CASE_CONTROL", "DIAGNOSTIC", "PREDICTION", "META"}
