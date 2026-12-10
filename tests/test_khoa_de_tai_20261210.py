"""Khoá đề tài (Study Lock) năm trục — `tools/khoa_de_tai.py` (10/12/2026).

Bác sĩ 09/12/2026: «một nghiên cứu được khóa khi toàn bộ các cổng đã được khóa và vượt qua kiểm tra cuối cùng về tính
khoa học, đạo đức, chất lượng, truy vết và khả năng tái lập». Chốt máy của CAPA-20261209-01 (BTM, phòng ngừa #1): một
khoá lệch chuẩn hiện hành ⇒ đề tài không khoá được và hiện việc CAPA. Mọi nguồn đo được TIÊM — ngoại tuyến, không chạm
exports/ thật, không đọc khoá ký.
"""
from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import khoa_de_tai as KD  # noqa: E402
import qms_chung as Q  # noqa: E402
import vet_kiem_toan as V  # noqa: E402

STUDY = "de-tai-gia-khoa"
NT8 = ("trung_thuc", "khoa_hoc", "dao_duc", "khach_quan", "tai_lap", "hop_le_tin_cay", "ton_trong", "kiem_soat_cl")
TRUC_CK = ("ba_truc", "ma_tran", "nhat_quan", "trich_dan")


def _so():
    return {"cong": {g: {"bam": f"bam-{g}", "phien_ban_hien_hanh": 1} for g in Q.CONG}}


def _so_kiem():
    return {"do": [], "vang": [], "xanh": list(Q.CONG), "chua_chup": False}


NAM5 = ("khoa_hoc", "dao_duc", "chat_luong", "truy_vet", "tai_lap")


def _khau(g, loai="KHOA_DAT", ket="DAT"):
    # Khoá đạt chuẩn hiện hành có đủ năm trục chuẩn khoá, gồm kiểm cuối năm trục (nam_truc) của cổng — 10/12/2026.
    truc = {t: {"do": [], "chua_do": []} for t in TRUC_CK}
    truc["nam_truc"] = {"do": [], "chua_do": [], "ket": "DAT",
                        "nam": {t: {"ket": "DAT", "phep_do": []} for t in NAM5}}
    return {"gate": g, "loai": loai, "ket": ket, "do": [], "chua_do": [], "truc": truc}


def _kiem_toan():
    return {"study": STUDY, "khau": [_khau(g) for g in Q.CONG], "dem": {}, "loi": []}


def _ma_tran(tt="xanh"):
    return {"o": {p: {n: {"trang_thai": tt} for n in NT8} for p in ("datvande", "sap", "bienso")},
            "truc_tong": [{"khoa": k, "trang_thai": "xanh", "thanh_phan": []}
                          for k in ("gia_tri", "phuong_phap", "kha_thi", "dao_duc", "kiem_chung")]}


class Gia:
    """Bộ nguồn đo giả — mặc định mọi thứ ĐẠT; từng test đổi đúng một chỗ."""

    def __init__(self):
        self.so = _so()
        self.so_kiem = _so_kiem()
        self.kt = _kiem_toan()
        self.capa = []
        self.capa_kiem = {"do": [], "vang": [], "dem": {}, "tong": 0}
        self.mt = _ma_tran()
        self.hl = {"ket": "DAT", "do": [], "loi": [], "chi_tieu": "0 lần"}
        self.kc = {"tt": KD.XANH, "chi_tiet": ["khớp"]}
        self.sc = {"tt": KD.XANH, "chi_tiet": ["khớp"]}
        # (e) khoá phân tích đo sống — mặc định XANH: không lý do chặn, G6-AUTO-14 đạt (11/12/2026)
        self.kp = {"chan": [], "sha256": "a" * 64, "tep_khoa": "05_clean_locked/du_lieu.csv",
                   "g6": [{"ma": "G6-AUTO-14", "dat": True, "chi_tiet": "khớp"}]}

    def nguon(self):
        return {"so": lambda qd: self.so, "so_khoa_kiem": lambda qd, od, m: self.so_kiem,
                "kiem_toan": lambda s, g: self.kt, "capa_ds": lambda qd: self.capa,
                "capa_kiem": lambda qd: self.capa_kiem, "ma_tran": lambda od, s: self.mt,
                "hieu_luc": lambda g, s: self.hl, "kiem_cheo": lambda od: self.kc, "so_cai": lambda s, g: self.sc,
                "khoa_phan_tich": lambda s, g: self.kp}


@pytest.fixture
def goc(tmp_path):
    (tmp_path / "exports" / STUDY).mkdir(parents=True)
    return tmp_path


def _dg(goc, gia):
    return KD.danh_gia(STUDY, goc, nguon=gia.nguon())


def test_dat_khi_moi_cong_khoa_dat_chuan_va_nam_truc_xanh(goc):
    kq = _dg(goc, Gia())
    assert kq["ket"] == KD.DAT
    assert all(t["tt"] == KD.XANH for t in kq["truc"].values())
    assert [k for k, _ in KD.TRUC] == ["khoa_hoc", "dao_duc", "chat_luong", "truy_vet", "tai_lap"]
    assert KD.MA_THOAT[kq["ket"]] == 0


def test_thieu_mot_cong_khong_khoa_duoc(goc):
    g = Gia()
    g.so_kiem["xanh"] = [x for x in Q.CONG if x != "G10"]
    kq = _dg(goc, g)
    assert kq["ket"] == KD.CHUA_DAT
    assert kq["dieu_kien"]["cong"]["chua_khoa"] == ["G10"]
    assert any("G10" in c for c in kq["dieu_kien"]["cong"]["chi_tiet"])


def test_so_khoa_vang_dang_mo_co_kiem_soat_la_chua_khoa(goc):
    g = Gia()
    g.so_kiem["vang"] = ["G4: đang MỞ CÓ KIỂM SOÁT bởi CAPA-20261210-01"]
    kq = _dg(goc, g)
    assert kq["dieu_kien"]["cong"]["tt"] == KD.DO
    assert kq["ket"] == KD.CHUA_DAT


def test_khoa_lech_chuan_hien_hanh_hien_viec_capa_vd07(goc):
    g = Gia()
    g.kt["khau"][4] = {**_khau("G4", "KHOA_KHONG_DAT", "CHUA_DAT"), "do": ["[nhat_quan] cỡ mẫu lệch SAP"]}
    kq = _dg(goc, g)
    assert kq["dieu_kien"]["chuan"]["tt"] == KD.DO
    assert kq["ket"] == KD.CHUA_DAT
    assert any("VD-07" in c and "G4" in c for c in kq["dieu_kien"]["chuan"]["chi_tiet"])


def test_khoa_cho_dong_capa_chua_phai_khoa_dat_chuan(goc):
    g = Gia()
    g.kt["khau"][0] = {**_khau("G0", "CHO_DONG_CAPA", "CHUA_DAT"),
                       "theo_capa": {"ghi_chu": "đã khoá lại trong CAPA-20261209-01 — chờ đóng CAPA"}}
    kq = _dg(goc, g)
    assert kq["dieu_kien"]["chuan"]["tt"] == KD.DO
    assert kq["ket"] == KD.CHUA_DAT


def test_khoa_con_o_chua_do_thi_khong_bao_gio_dat(goc):
    g = Gia()
    g.kt["khau"][6] = {**_khau("G6", "KHOA_CON_CHUA_DO", "CHUA_DO"), "chua_do": ["[ma_tran] ô ⚪"]}
    kq = _dg(goc, g)
    assert kq["dieu_kien"]["chuan"]["tt"] == KD.CHUA_DO_TT
    assert kq["ket"] == KD.CHUA_DO


@pytest.mark.parametrize("tt", ["MO", "DA_PHAN_TICH", "DANG_KHAC_PHUC", "CHO_DANH_GIA_HIEU_LUC"])
def test_capa_chua_dong_chan_khoa_de_tai(goc, tt):
    g = Gia()
    g.capa = [{"ma": "CAPA-20261209-01", "trang_thai": tt, "muc_do": "chinh"}]
    kq = _dg(goc, g)
    assert kq["dieu_kien"]["capa"]["tt"] == KD.DO
    assert kq["dieu_kien"]["capa"]["capa_mo"] == ["CAPA-20261209-01"]
    assert kq["ket"] == KD.CHUA_DAT


@pytest.mark.parametrize("tt", ["DONG", "HUY"])
def test_capa_da_dong_hoac_huy_khong_chan(goc, tt):
    g = Gia()
    g.capa = [{"ma": "CAPA-20261209-01", "trang_thai": tt, "muc_do": "chinh"}]
    assert _dg(goc, g)["ket"] == KD.DAT


def test_capa_hong_hoac_so_capa_do_chan(goc):
    g = Gia()
    g.capa = [{"ma": "CAPA-20261209-02", "_hong": True}]
    assert _dg(goc, g)["dieu_kien"]["capa"]["tt"] == KD.DO
    g2 = Gia()
    g2.capa_kiem["do"] = ["CAPA-20261209-01: tệp bị SỬA TAY ngoài công cụ"]
    assert _dg(goc, g2)["ket"] == KD.CHUA_DAT


def test_o_ma_tran_chua_do_lam_truc_chua_do_khong_xanh(goc):
    g = Gia()
    g.mt["o"]["sap"]["tai_lap"] = {"trang_thai": "chua_do"}
    kq = _dg(goc, g)
    assert kq["truc"]["tai_lap"]["tt"] == KD.CHUA_DO_TT
    assert kq["ket"] == KD.CHUA_DO


def test_cot_ma_tran_khong_ap_dung_trung_tinh(goc):
    g = Gia()
    for p in g.mt["o"]:
        g.mt["o"][p]["ton_trong"] = {"trang_thai": "khong_ap_dung"}
    kq = _dg(goc, g)
    assert kq["ket"] == KD.DAT  # «không áp dụng» theo điều kiện của chính hệ — không làm đỏ, không đếm như xanh


def test_truc_khong_co_phep_do_ap_dung_la_chua_do():
    assert KD.gop([]) == KD.CHUA_DO_TT
    assert KD.gop([{"tt": KD.KAD}]) == KD.CHUA_DO_TT
    assert KD.gop([{"tt": KD.XANH}, {"tt": KD.KAD}]) == KD.XANH
    assert KD.gop([{"tt": KD.XANH}, {"tt": KD.CHUA_DO_TT}]) == KD.CHUA_DO_TT
    assert KD.gop([{"tt": KD.CHUA_DO_TT}, {"tt": KD.DO}]) == KD.DO


def test_phep_do_hong_la_chua_do_khong_bao_gio_dat(goc):
    g = Gia()
    n = g.nguon()

    def hong(*a):
        raise RuntimeError("bộ đo vỡ")

    n["ma_tran"] = hong
    kq = KD.danh_gia(STUDY, goc, nguon=n)
    assert kq["ket"] == KD.CHUA_DO
    assert kq["truc"]["khoa_hoc"]["tt"] == KD.CHUA_DO_TT
    assert any("phép đo hỏng" in c for p in kq["truc"]["khoa_hoc"]["phep_do"] for c in p["chi_tiet"])


def test_ngat_ban_phim_van_nem_lai(goc):
    n = Gia().nguon()

    def ngat(*a):
        raise KeyboardInterrupt

    n["so_cai"] = ngat
    with pytest.raises(KeyboardInterrupt):
        KD.danh_gia(STUDY, goc, nguon=n)


def test_truc_chuan_khoa_khau_chua_khoa_la_chua_do_khau_do_la_do():
    kt = _kiem_toan()
    kt["khau"] = [x for x in kt["khau"] if x["gate"] != "G8"]
    r = KD.do_truc_chuan_khoa(kt, "trich_dan")
    assert r["tt"] == KD.CHUA_DO_TT and any("G8" in c for c in r["chi_tiet"])
    kt2 = _kiem_toan()
    kt2["khau"][2]["truc"]["trich_dan"] = {"do": ["luận cứ thiếu toàn văn"], "chua_do": []}
    assert KD.do_truc_chuan_khoa(kt2, "trich_dan")["tt"] == KD.DO


def test_dao_duc_doi_g2_g9_khoa(goc):
    g = Gia()
    g.so_kiem["xanh"] = [x for x in Q.CONG if x != "G9"]
    kq = _dg(goc, g)
    assert kq["truc"]["dao_duc"]["tt"] == KD.DO


def test_so_cai_thieu_tep_do_khong_khoa_ky_la_chua_do(tmp_path, monkeypatch):
    import gate_contract as GC

    (tmp_path / "exports" / STUDY).mkdir(parents=True)
    assert KD._so_cai_that(STUDY, tmp_path)["tt"] == KD.DO
    (tmp_path / "exports" / STUDY / "approval_ledger.json").write_text("[]", encoding="utf-8", newline="\n")
    monkeypatch.setattr(GC, "verify_ledger_chain", lambda r: (True, None))
    monkeypatch.setattr(GC, "any_signing_key_available", lambda: False)
    r = KD._so_cai_that(STUDY, tmp_path)
    assert r["tt"] == KD.CHUA_DO_TT  # không có khoá để xác minh dấu ⇒ không bao giờ xanh
    monkeypatch.setattr(GC, "verify_ledger_chain", lambda r: (False, "đứt ở #2"))
    assert KD._so_cai_that(STUDY, tmp_path)["tt"] == KD.DO


@pytest.mark.parametrize("tt,muc", [("KHOP", "xanh"), ("LECH_NHO", "xanh"), ("LECH", "do"), ("LOI", "do"),
                                    ("TU_CHOI", "do"), ("CHUA_CHAY", "chua_do"), ("CU", "chua_do"),
                                    ("KHONG_DO_DUOC", "chua_do"), ("KHONG_AP_DUNG", "chua_do")])
def test_kiem_cheo_g6_anh_xa(tmp_path, monkeypatch, tt, muc):
    import kiem_cheo_g6 as KC

    monkeypatch.setattr(KC, "trang_thai", lambda d, gate="G6": {"trang_thai": tt, "nhan": tt, "ly_do": ""})
    assert KD._kiem_cheo_that(tmp_path)["tt"] == muc


def test_loai_su_kien_khoa_de_tai_co_trong_vet_kiem_toan():
    assert KD.LOAI_SU_KIEN == "KHOA_DE_TAI" and "KHOA_DE_TAI" in V.LOAI


def test_ghi_tu_choi_khi_chua_dat(goc):
    g = Gia()
    g.capa = [{"ma": "CAPA-20261209-01", "trang_thai": "DANG_KHAC_PHUC", "muc_do": "chinh"}]
    kq = _dg(goc, g)
    with pytest.raises(ValueError):
        KD.ghi_bien_ban(kq, goc, {"vai": "he_thong", "ma": "khoa_de_tai"})
    assert not KD.tep_bien_ban(Q.thu_muc_qms(STUDY, goc)).exists()


def test_ghi_bien_ban_kiem_lai_sua_tay_va_loi_thoi(goc):
    g = Gia()
    tn = {"vai": "he_thong", "ma": "khoa_de_tai"}
    kq = _dg(goc, g)
    assert kq["bien_ban"]["trang_thai"] == "CHUA_CO"
    r = KD.ghi_bien_ban(kq, goc, tn)
    assert r["ghi"] and r["phien_ban"] == 1
    qd = Q.thu_muc_qms(STUDY, goc)
    assert [s["loai"] for s in V.doc(qd)] == ["KHOA_DE_TAI"]
    kq2 = _dg(goc, g)
    assert kq2["bien_ban"]["trang_thai"] == "CON_HIEU_LUC" and kq2["ket"] == KD.DAT
    assert KD.ghi_bien_ban(kq2, goc, tn)["ghi"] is False  # không đổi ⇒ không ghi thêm

    # cổng đổi có kiểm soát sau lúc khoá ⇒ biên bản LỖI THỜI; đạt lại ⇒ nối v2 thay thế v1
    g.so["cong"]["G4"] = {"bam": "bam-G4-v2", "phien_ban_hien_hanh": 2}
    kq3 = _dg(goc, g)
    assert kq3["bien_ban"]["trang_thai"] == "LOI_THOI" and kq3["bien_ban"]["doi"] == ["G4"]
    r3 = KD.ghi_bien_ban(kq3, goc, tn)
    assert r3["phien_ban"] == 2
    bb = Q.doc_json(KD.tep_bien_ban(qd))
    assert [p["so"] for p in bb["phien_ban"]] == [1, 2] and bb["phien_ban"][1]["thay_the"] == 1

    # sửa tay biên bản ngoài công cụ ⇒ 🔴 và đề tài KHÔNG còn khoá
    sua = copy.deepcopy(bb)
    sua["phien_ban"][0]["truc"]["dao_duc"] = "do"
    KD.tep_bien_ban(qd).write_text(json.dumps(sua, ensure_ascii=False), encoding="utf-8", newline="\n")
    kq4 = _dg(goc, g)
    assert kq4["bien_ban"]["trang_thai"] == "SUA_TAY" and kq4["ket"] == KD.CHUA_DAT
    with pytest.raises(ValueError):
        KD.ghi_bien_ban({**kq4, "ket": KD.DAT}, goc, tn)


def test_cli_tham_so_sai_ma_3(goc):
    assert KD.main(["--tat-ca", "--ghi", "--goc", str(goc)]) == 3
    assert KD.main(["--study", "../ra-ngoai", "--goc", str(goc)]) == 3
    assert KD.main(["--study", "khong-co-de-tai", "--goc", str(goc)]) == 3
