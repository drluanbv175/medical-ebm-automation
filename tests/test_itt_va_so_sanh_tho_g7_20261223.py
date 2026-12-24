# -*- coding: utf-8 -*-
"""Đọc bản thảo thử nghiệm giả lập như một phản biện, phần hai (23/12/2026).

1. SAP chốt ý định điều trị mà bài phân tích 218 trong 234 người đã phân bổ, lại viết «không có thay đổi nào so với đề
   cương», và mọi cổng xanh ⇒ bản thảo phải khai chỗ lệch; thiếu câu khai hoặc còn lời «không có thay đổi» thì G7 chặn.
2. Khuôn sơ đồ luồng thử nghiệm: người mất theo dõi vẫn ở tập phân tích, chỉ hộp «Loại khỏi phân tích» mới trừ.
3. So sánh thô trong bản gửi tạp chí: hiệu số trung bình một chiều kèm khoảng tin cậy, không để tỷ số chênh thô cạnh tỷ
   số nguy cơ, tác hại chỉ mô tả, số trích dẫn liền nhau gộp một ngoặc.
4. Bảng 1: một biến định lượng một cách trình bày cho mọi nhóm.
"""
from __future__ import annotations

import csv
import sys
from pathlib import Path

import pandas as pd
import pytest

REPO = Path(__file__).resolve().parent.parent
for _p in (str(REPO / "tools"), str(REPO)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import ban_nop_g7 as BN  # noqa: E402
import bieu_do_bao_cao as BB  # noqa: E402
import g7_quality_gate as G7Q  # noqa: E402
import gia_lap_tron_vong as GL  # noqa: E402
import run_g7_auto as G7  # noqa: E402
import run_stats_analysis as RSA  # noqa: E402
import ve_bieu_do as VB  # noqa: E402

MA = "ZZ-ITT"
ITT = "ITT — mọi người được ngẫu nhiên hoá, phân tích theo nhóm được phân bổ"
CAU_KHONG_DOI = "Không có thay đổi nào so với đề cương và kế hoạch phân tích đã khoá sau khi bắt đầu nghiên cứu"


def _so(loai_ct: int, loai_ch: int, mat_ct: int = 9, mat_ch: int = 12) -> list:
    """Sổ sàng lọc theo đúng khuôn G6 tạo: 117 người mỗi nhóm; người mất theo dõi chỉ ghi nhận."""
    so = {"Can thiệp": (117, 3, mat_ct, loai_ct), "Chứng": (117, 0, mat_ch, loai_ch)}
    dong = VB.mau_so_do_luong("rct")
    for r in dong:
        pb, khong, mat, loai = so.get(r["nhanh"], (0, 0, 0, 0))
        r["n"] = str({"Đánh giá đủ tiêu chuẩn": 300, "Loại trừ": 66, "Phân bổ ngẫu nhiên": 234}.get(r["buoc"], {
            "Không nhận can thiệp theo phân bổ": khong, "Nhận can thiệp theo phân bổ": pb - khong,
            VB.MAT_THEO_DOI_RCT: mat, VB.LOAI_PHAN_TICH_RCT: loai, "Đưa vào phân tích": pb - loai}.get(r["buoc"], pb)))
        ly = [x.split(":")[0].strip() for x in r["ly_do"].split(";") if x.strip()]
        r["ly_do"] = "; ".join(f"{a}: {r['n'] if i == 0 else 0}" for i, a in enumerate(ly))
    return dong


@pytest.fixture()
def de_tai(tmp_path, monkeypatch):
    """Thư mục đề tài với sổ sàng lọc thật và quần thể chính của SAP §4 đặt được."""
    d = tmp_path / "exports" / MA
    d.mkdir(parents=True)

    def dat(dong: list, quan_the: str = ITT, khai: str = CAU_KHONG_DOI, thiet_ke: str = "rct") -> Path:
        with (d / f"SO_DO_LUONG_{MA}.csv").open("w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=["buoc", "n", "loai", "nhanh", "ly_do"], lineterminator="\n")
            w.writeheader()
            w.writerows(dong)
        monkeypatch.setattr(G7, "_hop_dong_sap", lambda *_a: {"noi_dung": {"muc": {"4": {"nhan": {
            "Quần thể phân tích CHÍNH": quan_the}}}}})
        monkeypatch.setattr(G7, "_sap_tom_tat", lambda *_a: {})
        monkeypatch.setattr(G7, "mat_na_g7", lambda *_a: {"quy_tac": {"trang_thai": "KHONG"}, "luong": None})
        meta = {"gate_params": {"G7": {"protocol_changes_statement": khai}}}
        monkeypatch.setattr(G7, "_doc_meta_g7", lambda *_a: meta)
        monkeypatch.setattr(G7Q.GC, "resolve_design_code", lambda *_a, **_k: (thiet_ke, "thu"))
        return d
    return dat


# ═══════════════════════════════════════ 1. Ý định điều trị ═══════════════════════════════════════
def test_khuon_luong_giu_nguoi_mat_theo_doi_trong_tap_phan_tich(de_tai):
    k = BB.kiem_so_hoc_luong(_so(0, 0))
    assert not k["loi"], k["loi"]
    d = de_tai(_so(0, 0))
    assert G7.lech_quan_the_itt_g7(d, MA) is None                      # 21 người mất theo dõi vẫn được phân tích
    assert G7.khoi_lech_itt_g7(d, MA, "rct") == [] and G7Q.doi_chieu_quan_the_itt(d, "") is None
    khoi = " ".join(G7.khoi_tuyen_chon_g7(G7.doc_so_do_luong_g7(d, MA), "rct"))
    assert "Mất theo dõi / ngừng can thiệp: 9 người, vì mất liên lạc (9)." in khoi
    assert "234 người được đưa vào phân tích (117 người ở nhóm can thiệp, 117 người ở nhóm chứng)." in khoi


def test_ban_thao_khai_so_nguoi_ngoai_tap_phan_tich(de_tai):
    d = de_tai(_so(9, 7))
    assert G7.lech_quan_the_itt_g7(d, MA) == {"phan_bo": 234, "phan_tich": 218, "ngoai": 16, "che": False}
    khoi = G7.khoi_lech_itt_g7(d, MA, "rct")[0]
    assert "16 trong 234 người đã phân bổ (6,8%) không có trong tập phân tích" in khoi
    assert "chưa phải phân tích ý định điều trị đầy đủ" in khoi


def test_han_che_neu_so_nguoi_ngoai_tap_phan_tich(de_tai):
    cau = G7.khoi_chuan_bao_cao_g7(de_tai(_so(9, 7)), MA, "rct")["ban_luan_han_che"]
    assert any("16 trong 234 người đã phân bổ (6,8%)" in x and "sai lệch" in x for x in cau)
    khong = G7.khoi_chuan_bao_cao_g7(de_tai(_so(0, 0)), MA, "rct")["ban_luan_han_che"]
    assert not any("đã phân bổ" in x for x in khong)


@pytest.mark.parametrize("quan_the, thiet_ke", [
    ("mITT — người có ít nhất một lần đo", "rct"), ("ITT điều chỉnh — người có ít nhất một lần đo", "rct"),
    ("Per-protocol", "rct"), ("", "rct"), (ITT, "cohort")])
def test_quan_the_khac_thi_khong_bao(de_tai, quan_the, thiet_ke):
    assert G7.lech_quan_the_itt_g7(de_tai(_so(9, 7), quan_the, thiet_ke=thiet_ke), MA) is None


def test_loi_khai_khong_doi_thanh_o_can_khai_lai(de_tai):
    pp = "\n".join(G7.khoi_consort_bo_sung_g7(de_tai(_so(9, 7)), MA, "rct")["phuong_phap"])
    assert "kế hoạch chốt phân tích mọi người đã phân bổ ngẫu nhiên (ý định điều trị); 16 trong 234 người" in pp
    assert CAU_KHONG_DOI not in pp and "[CẦN" in pp and "mâu thuẫn với số người phân tích" in pp
    khai = "Phân tích chính chạy trên 218 trong 234 người đã phân bổ vì 16 người thiếu kết cục"
    pp = "\n".join(G7.khoi_consort_bo_sung_g7(de_tai(_so(9, 7), khai=khai), MA, "rct")["phuong_phap"])
    assert khai in pp and "[CẦN" not in pp
    assert CAU_KHONG_DOI in "\n".join(G7.khoi_consort_bo_sung_g7(de_tai(_so(0, 0)), MA, "rct")["phuong_phap"])


def test_cong_g7_chan_khi_thieu_cau_khai_hoac_con_loi_khong_doi(de_tai):
    d = de_tai(_so(9, 7))
    khoi = G7.khoi_lech_itt_g7(d, MA, "rct")[0]
    im = G7Q.doi_chieu_phan_tich_sap_g6(d, "218 người được phân tích theo ý định điều trị.")
    assert im["status"] == "BLOCK" and "218/234" in im["evidence"] and "gán đa trị" in im["evidence"]
    assert G7Q.doi_chieu_phan_tich_sap_g6(d, khoi)["status"] == "PASS"
    trai = G7Q.doi_chieu_phan_tich_sap_g6(d, f"{khoi}\n\n{CAU_KHONG_DOI}.")
    assert trai["status"] == "BLOCK" and "lại khai không có thay đổi" in trai["evidence"]


def test_khong_do_duoc_thi_noi_chua_do(de_tai, monkeypatch):
    d = de_tai(_so(9, 7))
    monkeypatch.setattr(G7, "lech_quan_the_itt_g7", lambda *_a: 1 / 0)
    kq = G7Q.doi_chieu_quan_the_itt(d, "")
    assert kq["status"] == "REVIEW" and "chưa đo được" in kq["evidence"]


def test_o_nho_da_che_thi_cau_khai_khong_lo_so(de_tai, monkeypatch):
    d = de_tai(_so(2, 1))
    goc = G7._so_do_luong_goc_g7(d, MA)
    che = {**goc, "nhanh": {t: [{**b, "n": G7.CON.SoChe(5)} if b["buoc"] == VB.LOAI_PHAN_TICH_RCT else b for b in ds]
                            for t, ds in goc["nhanh"].items()}}
    monkeypatch.setattr(G7, "doc_so_do_luong_g7", lambda *_a: che)
    khoi = G7.khoi_lech_itt_g7(d, MA, "rct")[0]
    assert "một số người đã phân bổ" in khoi and "3 trong 234" not in khoi and "231" not in khoi
    assert G7Q.doi_chieu_quan_the_itt(d, khoi)["status"] == "PASS"


def test_khong_ai_mat_theo_doi_thi_noi_ro(de_tai):
    khoi = " ".join(G7.khoi_tuyen_chon_g7(G7.doc_so_do_luong_g7(de_tai(_so(0, 0, 0, 0)), MA), "rct"))
    assert "Không có người mất theo dõi hoặc ngừng can thiệp ở nhóm nào." in khoi


@pytest.mark.parametrize("n_cuoi, mong", [
    (6, {"Can thiệp": {"phan_tich": 3, "loai": 0, "mat": 1}, "Chứng": {"phan_tich": 3, "loai": 0, "mat": 1}}),
    (3, {"Can thiệp": {"phan_tich": 1, "loai": 2, "mat": 1}, "Chứng": {"phan_tich": 2, "loai": 1, "mat": 1}}),
    (5, {})])
def test_gia_lap_dem_luong_tu_du_lieu_da_khoa(tmp_path, n_cuoi, mong):
    """6 người đủ tiêu chuẩn: gán đa trị thì cả 6 vào phân tích; ca đầy đủ thì 3; số khác thì không đoán."""
    (tmp_path / "05_clean_locked").mkdir()
    (tmp_path / "05_clean_locked" / "x.csv").write_text(
        "nhom,kc,tuoi,du\n1,1,50,1\n1,,60,1\n1,0,,1\n0,1,55,1\n0,0,58,1\n0,,61,1\n1,1,70,0\n", encoding="utf-8",
        newline="\n")
    tv = GL.TronVong.__new__(GL.TronVong)
    tv.out, tv.study = tmp_path, MA
    dt = {"phan_tich": [{"vai": "chinh", "tham_so": {"outcome": "kc", "group": "nhom", "covariates": ["tuoi"],
                                                     "loc": "du == 1"}}]}
    assert tv._dem_nhanh_rct(["Can thiệp", "Chứng"], n_cuoi, dt) == mong
    assert tv._dem_nhanh_rct(["Ca bệnh", "Chứng"], 6, dt) == {}


# ═══════════════════════════════════════ 2. So sánh thô, trích dẫn ═══════════════════════════════════════
def test_hieu_so_trung_binh_mot_chieu_kem_khoang_tin_cay():
    ra = BN._gon_so_sanh_tho([
        "Hiệu số trung bình thô (can thiệp so với chăm sóc thường quy): MD = -9,42",
        "Ước lượng của phép kiểm (chăm sóc thường quy trừ can thiệp, ngược chiều MD thô ở trên): MD=9,420 (KTC 95% "
        "5,673–13,167)"], False)
    assert ra == ["Hiệu số trung bình thô (can thiệp so với chăm sóc thường quy): MD = -9,42 (KTC 95% -13,167 đến "
                  "-5,673)  "]


@pytest.mark.parametrize("rr_chinh, con", [(True, False), (False, True)])
def test_bo_ty_so_chenh_tho_khi_uoc_luong_chinh_la_ty_so_nguy_co(rr_chinh, con):
    ra = BN._gon_so_sanh_tho(["Ước lượng thô (can thiệp so với chứng): OR = 2,10 (KTC 95% 1,20–3,60)", "Câu khác."],
                             rr_chinh)
    assert (len(ra) == 2) is con and ra[-1] == "Câu khác."


def test_tac_hai_chi_mo_ta():
    khoi = ["**`TH_CHONG_MAT`** (SAP §15) — Tác hại: chóng mặt", "Chóng mặt: 6/109 so với 4/109 người.",
            "Hiệu số nguy cơ thô: 1,8 điểm phần trăm", "| Biến | OR hiệu chỉnh |", "|---|---|", "| Nhóm | 1,53 |",
            "p = 0,52", "**Kết cục khác**", "| Biến | RR |"]
    assert BN._gon_so_sanh_tho(khoi, True) == [khoi[0], khoi[1], khoi[2], khoi[7], khoi[8]]


@pytest.mark.parametrize("cu, moi", [
    ("ngoại trú[1][2][3].", "ngoại trú [1–3]."), ("đã nêu [2] [1].", "đã nêu [1, 2]."),
    ("ba bài [1][3][4][5]", "ba bài [1, 3–5]"), ("[1] Nguyen A. Bài một [2].", "[1] Nguyen A. Bài một [2].")])
def test_gop_so_trich_dan_lien_nhau(cu, moi):
    assert BN._gop_trich_dan(cu) == moi


# ═══════════════════════════════════════ 3. Bảng 1 ═══════════════════════════════════════
def test_bang1_mot_bien_mot_cach_trinh_bay_cho_moi_nhom():
    can = [130, 140, 145, 150, 155, 160, 170] * 6
    lech = [100, 100, 101, 101, 102, 103, 190] * 6
    df = pd.DataFrame({"nhom": [1] * len(can) + [0] * len(lech), "ha": can + lech})
    assert RSA.gan_chuan(pd.Series(can), 1.0) and not RSA.gan_chuan(pd.Series(lech), 1.0)
    hang = RSA.table1_descriptive(df, "nhom", ["ha"], nguong_do_lech=1.0)["rows"][0]
    o = [v for k, v in hang.items() if k.startswith("grp_")]
    assert len(o) == 2 and all("[" in x and "±" not in x for x in o), o


def test_chu_dau_ha_khi_chu_sau_la_tu_viet_tat():
    assert G7._ha_dau_giua_cau("Thiếu RCT tại Việt Nam") == "thiếu RCT tại Việt Nam"
    assert G7._ha_dau_giua_cau("Việt Nam chưa có số liệu") == "Việt Nam chưa có số liệu"
