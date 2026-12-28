# -*- coding: utf-8 -*-
"""LỚP QUY CHUẨN (Regulatory Layer) — `tools/lop_quy_chuan.py` (03/12/2026).

Bác sĩ 03/12/2026: «… Regulatory Layer (gắn chặt với các chuẩn quốc tế).»

Test khoá:
  • SỔ THẬT: Q1–Q4 đạt trên mã sống — thêm trích dẫn điều khoản vào công cụ mà không đăng ký vào
    `config/lop_quy_chuan.json` (mồ côi), gỡ chốt của điều khoản đã đăng ký (mất chốt), hay đổi phiên bản trong mã mà
    không sửa sổ ⇒ test này đỏ; cổng G0–G10 nào bỏ `STANDARDS_BASIS` ⇒ đỏ;
  • Q1 cổng không khai / mục không truy được nguồn (url https · PMID · DOI) ⇒ lỗi; cổng không nạp được ⇒ ⚪;
  • Q2 sổ thiếu nguồn mà không ghi lý do, trùng mã, cổng áp dụng lạ ⇒ lỗi;
  • Q3 quét phân biệt chuỗi THI HÀNH với chú thích/docstring; mồ côi, mất chốt ⇒ lỗi;
  • Q4 phiên bản chỉ có trong chú thích/docstring KHÔNG tính là có trong mã;
  • Q5 chưa rà, quá hạn, có ngày mà thiếu căn cứ ⇒ việc rà soát (mã 1), không bao giờ «đạt»;
  • Q6 sổ ↔ `STANDARDS_BASIS` của cổng HAI CHIỀU: cổng khai mà sổ chưa gắn, sổ gắn mà cổng không khai ⇒ lỗi;
  • sổ hỏng ⇒ Q2–Q7 ⚪ (mã 2); mã thoát CLI khớp `ma_thoat` trong JSON.
Ngoại tuyến. Đầu ra không phải ý kiến pháp lý. Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import copy
import datetime as dt
import importlib
import json
import re
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "tools") not in sys.path:
    sys.path.insert(0, str(ROOT / "tools"))

import lop_quy_chuan as LQ  # noqa: E402

HOM_NAY = dt.date(2026, 12, 3)
SO_THAT = json.loads((ROOT / "config" / "lop_quy_chuan.json").read_text(encoding="utf-8"))


def _q(kq, ma):
    return next(x for x in kq["phep_do"] if x["ma"] == ma)


# ───────────────────────────────────────────────────────────────────────────── SỔ THẬT ↔ MÃ SỐNG
@pytest.fixture(scope="module")
def kq_that():
    return LQ.kiem(LQ.REPO, bay_gio=HOM_NAY)


@pytest.mark.parametrize("q", ["Q1", "Q2", "Q3", "Q4", "Q6", "Q7"])
def test_so_that_khop_ma_song(kq_that, q):
    x = _q(kq_that, q)
    assert x["trang_thai"] == LQ.DAT, x["chi_tiet"]


def test_so_that_ra_soat_chi_con_viec_khong_loi(kq_that):
    x = _q(kq_that, "Q5")
    assert x["trang_thai"] in (LQ.DAT, LQ.VIEC)
    # Chuẩn đã ghi ngày rà soát thì phải ghi căn cứ (đã đọc gì) — không ghi ngày khi chưa đọc được nguồn.
    assert not any("thiếu căn cứ" in c for c in x["chi_tiet"])
    for c in SO_THAT["chuan"]:
        if c.get("ngay_ra_soat"):
            assert str(c.get("can_cu_ra_soat") or "").strip(), c["ma"]
        else:
            assert str(c.get("ghi_chu_ra_soat") or "").strip(), c["ma"]


def test_moi_cong_g0_g10_co_chuan_trong_so():
    cong = {g for c in SO_THAT["chuan"] for g in c["ap_dung_cong"]}
    assert cong == set(LQ.CONG)


def test_q3_that_co_ca_muc_thi_hanh(kq_that):
    assert _q(kq_that, "Q3")["muc"]["thi_hanh"] > 0


# ───────────────────────────────────────────────────────────────────────────── Q1
def _nap(cs_theo_cong=None, loi=()):
    cs_theo_cong = cs_theo_cong or {}

    def nap(ten):
        if not re.fullmatch(r"g\d+_quality_gate", ten):
            # 10/12/2026 (Q8): danh mục chuẩn mã thi hành của thế giới thử — RỖNG (không tên, không PMID), để các
            # test tổng hợp đo đúng Q1–Q7 của sổ thử; Q8 có bộ test riêng (test_lop_quy_chuan_q8_20261210.py).
            return SimpleNamespace(**{t: {} for _, t, _ in LQ.DANH_MUC_THI_HANH}, CHUAN_BAO_CAO_RE=None)
        i = int(ten[1:].split("_")[0])
        if i in loi:
            raise ImportError(ten)
        cs = cs_theo_cong.get(i, [{"standard": "ICH E9(R1)", "url": "https://database.ich.org/e9"}])
        return SimpleNamespace(STANDARDS_BASIS=cs)
    return nap


def test_q1_moi_cong_khai_va_truy_duoc_la_dat():
    assert LQ.do_q1(_nap())["trang_thai"] == LQ.DAT


def test_q1_cong_khong_khai_co_so_chuan_la_loi():
    x = LQ.do_q1(_nap({6: []}))
    assert x["trang_thai"] == LQ.LOI and any("G6" in c and "STANDARDS_BASIS" in c for c in x["chi_tiet"])


@pytest.mark.parametrize("muc", [{"standard": "CONSORT", "url": "http://consort"}, {"standard": "CONSORT"},
                                 {"standard": "", "url": "https://x"}, {"standard": "X", "pmid": "abc"}])
def test_q1_muc_khong_truy_duoc_nguon_la_loi(muc):
    assert LQ.do_q1(_nap({2: [muc]}))["trang_thai"] == LQ.LOI


@pytest.mark.parametrize("muc", [{"standard": "X", "pmid": "29260229"}, {"standard": "X", "doi": "10.1001/x"},
                                 {"standard": "X", "url": "https://x"}])
def test_q1_truy_duoc_bang_pmid_doi_url_https(muc):
    assert LQ.do_q1(_nap({2: [muc]}))["trang_thai"] == LQ.DAT


def test_q1_cong_khong_nap_duoc_la_chua_do():
    assert LQ.do_q1(_nap(loi=(9,)))["trang_thai"] == LQ.KHONG_DO


# ───────────────────────────────────────────────────────────────────────────── Q2
def _chuan(**k):
    c = {"ma": "CHUAN-A", "ten": "Chuẩn A", "phien_ban": "2024", "nguon": "https://a", "ap_dung_cong": ["G2"],
         "dieu_khoan": [], "phien_ban_trong_ma": [{"tep": "tools/a.py", "chuoi": "Chuẩn A 2024"}],
         "ngay_ra_soat": "2026-12-01", "can_cu_ra_soat": "đọc bản PDF chính thức"}
    c.update(k)
    return c


def _so(*chuan, han=365):
    return {"schema": LQ.SCHEMA, "han_ra_soat_ngay": han, "chuan": list(chuan)}


def test_q2_so_hop_le_la_dat():
    assert LQ.do_q2(_so(_chuan()))["trang_thai"] == LQ.DAT


@pytest.mark.parametrize("sua", [{"nguon": ""}, {"ten": ""}, {"phien_ban": " "}, {"ap_dung_cong": ["G11"]},
                                 {"ap_dung_cong": []}, {"nguon": "http://a"}, {"trang_theo_doi": "http://a"},
                                 {"trang_theo_doi": ""}])
def test_q2_muc_thieu_hoac_sai_la_loi(sua):
    assert LQ.do_q2(_so(_chuan(**sua)))["trang_thai"] == LQ.LOI


def test_q2_trang_theo_doi_https_la_hop_le():
    assert LQ.do_q2(_so(_chuan(trang_theo_doi="https://a/ban-moi")))["trang_thai"] == LQ.DAT


def test_q2_thieu_nguon_co_ly_do_thi_hop_le_trung_ma_la_loi():
    assert LQ.do_q2(_so(_chuan(nguon="", ly_do_chua_co_nguon="cổng công báo chỉ chạy JS")))["trang_thai"] == LQ.DAT
    assert LQ.do_q2(_so(_chuan(), _chuan()))["trang_thai"] == LQ.LOI
    assert LQ.do_q2(_so())["trang_thai"] == LQ.LOI


# ───────────────────────────────────────────────────────────────────────────── QUÉT + Q3
def _cong_cu(tmp_path, ten, nguon):
    d = tmp_path / "tools"
    d.mkdir(exist_ok=True)
    (d / ten).write_text(nguon, encoding="utf-8", newline="\n")
    return d


def test_quet_tach_thi_hanh_voi_chu_thich_va_docstring(tmp_path):
    d = _cong_cu(tmp_path, "a.py", '"""Helsinki §26 trong docstring."""\n# DoH §8 trong chú thích\n'
                                   'LY_DO = "vi phạm Helsinki 2024 §25"\n')
    _cong_cu(tmp_path, "test_b.py", 'X = "Helsinki §99"\n')  # tệp test không phải chốt
    kq = LQ.quet(d)["HELSINKI-2024"]
    assert kq["25"]["thi_hanh"] == ["tools/a.py:3"] and not kq["25"]["chu_thich"]
    assert kq["26"]["chu_thich"] and not kq["26"]["thi_hanh"]
    assert kq["8"]["chu_thich"] and "99" not in kq


def test_quet_ma_hoa_dieu_khoan_vn(tmp_path):
    d = _cong_cu(tmp_path, "a.py", 'A = "Thông tư 43/2024/TT-BYT Điều 7 khoản 1 điểm b"\n'
                                   'B = "Luật 91/2025/QH15 Điều 23 khoản 1"\nC = "21 CFR Part 11 §11.10(e)"\n')
    kq = LQ.quet(d)
    assert "7.1.b" in kq["TT-43-2024-BYT"] and "23.1" in kq["LUAT-91-2025"]
    assert "11.10(e)" in kq["CFR-21-PART-11"]


def test_quet_ich_khong_bat_nham_so_muc_cua_sap(tmp_path):
    d = _cong_cu(tmp_path, "a.py", 'A = "theo ICH E9(R1) — §4 SAP khoá trước"\nB = "ICH E9(R1) mục A.5.2"\n')
    kq = LQ.quet(d).get("ICH-E9R1", {})
    assert set(kq) == {"A.5.2"}


def test_doan_thi_hanh_loi_cu_phap_coi_la_chu_thich():
    th, ct = LQ._doan_thi_hanh('X = "Helsinki §26"\nif :\n')
    assert th == [] and ct


def test_q3_mo_coi_va_mat_chot_la_loi():
    quet = {"HELSINKI-2024": {"26": {"thi_hanh": ["tools/a.py:1"], "chu_thich": []}}}
    so = _so(_chuan(ma="HELSINKI-2024", dieu_khoan=["26"]))
    assert LQ.do_q3(so, quet)["trang_thai"] == LQ.DAT
    x = LQ.do_q3(_so(_chuan(ma="HELSINKI-2024", dieu_khoan=[])), quet)
    assert x["trang_thai"] == LQ.LOI and "mồ côi" in x["chi_tiet"][0]
    x = LQ.do_q3(_so(_chuan(ma="HELSINKI-2024", dieu_khoan=["26", "35"])), quet)
    assert x["trang_thai"] == LQ.LOI and any("35" in c and "mất chốt" in c for c in x["chi_tiet"])


def test_q3_dem_muc_truy_nguyen():
    quet = {"A": {"1": {"thi_hanh": ["x"], "chu_thich": []}, "2": {"thi_hanh": [], "chu_thich": ["y"]}}}
    x = LQ.do_q3(_so(_chuan(ma="A", dieu_khoan=["1", "2"])), quet)
    assert x["muc"] == {"thi_hanh": 1, "chi_chu_thich": 1}


# ───────────────────────────────────────────────────────────────────────────── Q4
@pytest.mark.parametrize("nguon,tt", [
    ('A = "Chuẩn A 2024"\n', LQ.DAT),
    ('# Chuẩn A 2024\nA = "khác"\n', LQ.LOI),
    ('"""Chuẩn A 2024"""\nA = "khác"\n', LQ.LOI),
    ('A = "Chuẩn A 2013"\n', LQ.LOI),
])
def test_q4_phien_ban_phai_nam_trong_chuoi_thi_hanh(tmp_path, nguon, tt):
    _cong_cu(tmp_path, "a.py", nguon)
    assert LQ.do_q4(_so(_chuan()), tmp_path)["trang_thai"] == tt


def test_q4_khong_khai_phien_ban_la_loi_tep_vang_la_chua_do(tmp_path):
    assert LQ.do_q4(_so(_chuan(phien_ban_trong_ma=[])), tmp_path)["trang_thai"] == LQ.LOI
    assert LQ.do_q4(_so(_chuan()), tmp_path)["trang_thai"] == LQ.KHONG_DO


# ───────────────────────────────────────────────────────────────────────────── Q5
@pytest.mark.parametrize("sua,y", [
    ({"ngay_ra_soat": None, "ghi_chu_ra_soat": "vbpl.vn chỉ chạy JS"}, "chưa rà soát"),
    ({"ngay_ra_soat": "2025-11-01"}, "rà lại"),
    ({"can_cu_ra_soat": ""}, "thiếu căn cứ"),
    ({"ngay_ra_soat": "03/12/2026"}, "sai định dạng"),
])
def test_q5_chua_ra_qua_han_thieu_can_cu_la_viec(sua, y):
    x = LQ.do_q5(_so(_chuan(**sua)), HOM_NAY)
    assert x["trang_thai"] == LQ.VIEC and y in x["chi_tiet"][0]


def test_q5_trong_han_co_can_cu_la_dat_bien_han():
    assert LQ.do_q5(_so(_chuan(ngay_ra_soat="2025-12-03")), HOM_NAY)["trang_thai"] == LQ.DAT  # đúng 365 ngày
    assert LQ.do_q5(_so(_chuan(ngay_ra_soat="2025-12-02")), HOM_NAY)["trang_thai"] == LQ.VIEC


# ───────────────────────────────────────────────────────────────────────────── Q6
def test_q6_khop_hai_chieu_la_dat():
    so = _so(_chuan(khop_co_so="CONSORT", ap_dung_cong=["G2", "G3"]))
    cs = {2: [{"standard": "CONSORT 2025", "url": "https://x"}], 3: [{"standard": "CONSORT 2025 — mục 16a"}]}
    assert LQ.do_q6(so, _nap(cs))["trang_thai"] == LQ.DAT


def test_q6_cong_khai_ma_so_chua_gan_la_loi():
    so = _so(_chuan(khop_co_so="CONSORT", ap_dung_cong=["G2"]))
    cs = {2: [{"standard": "CONSORT 2025"}], 10: [{"standard": "CONSORT 2025"}]}
    x = LQ.do_q6(so, _nap(cs))
    assert x["trang_thai"] == LQ.LOI and x["chi_tiet"] == [
        "CHUAN-A: cổng G10 khai chuẩn này trong STANDARDS_BASIS nhưng sổ chưa gắn G10"]


def test_q6_so_gan_ma_cong_khong_khai_la_loi():
    so = _so(_chuan(khop_co_so="CONSORT", ap_dung_cong=["G2", "G5"]))
    x = LQ.do_q6(so, _nap({2: [{"standard": "CONSORT 2025"}]}))
    assert x["trang_thai"] == LQ.LOI and x["chi_tiet"] == [
        "CHUAN-A: sổ gắn G5 nhưng cổng G5 không khai chuẩn này trong STANDARDS_BASIS"]


@pytest.mark.parametrize("khop", ["", "CONSORT(", None])
def test_q6_thieu_hoac_hong_mau_khop_la_loi(khop):
    assert LQ.do_q6(_so(_chuan(khop_co_so=khop)), _nap())["trang_thai"] == LQ.LOI


def test_q6_cong_khong_nap_duoc_la_chua_do_khong_suy_khop():
    so = _so(_chuan(khop_co_so="ICH E9", ap_dung_cong=[f"G{i}" for i in range(11)]))
    x = LQ.do_q6(so, _nap(loi=(4,)))
    assert x["trang_thai"] == LQ.KHONG_DO


def test_q6_that_g2_khai_cioms_g5_khai_part11_annex11():
    import g2_quality_gate as g2
    import g5_quality_gate as g5
    assert any("CIOMS" in x["standard"] for x in g2.STANDARDS_BASIS)
    assert any("21 CFR Part 11" in x["standard"] for x in g5.STANDARDS_BASIS)
    assert any("Annex 11" in x["standard"] for x in g5.STANDARDS_BASIS)


def test_ich_e6r3_cac_cong_dan_dung_nguon_trong_so():
    """28/12/2026: ICH gộp phụ lục 2 vào bản E6(R3) hợp nhất và chỉ giữ bản rời tới hết 2026. Cổng còn dẫn tệp PDF rời
    trong khi sổ đã đổi thì người đọc bấm vào bản cũ, sau đó là trang lỗi."""
    nguon = {c["ma"]: c["nguon"] for c in SO_THAT["chuan"]}
    thay_duoc = 0
    for i in range(11):
        m = importlib.import_module(f"g{i}_quality_gate")
        for x in getattr(m, "STANDARDS_BASIS", None) or getattr(m, "_STANDARDS_BASIS", None) or []:
            if "E6(R3)" in str(x.get("standard")) and "ich.org" in str(x.get("url")):
                ma = "ICH-E6R3-ANNEX2" if "Annex 2" in x["standard"] else "ICH-E6R3"
                assert x["url"] == nguon[ma], f"G{i}: {x['standard']}"
                thay_duoc += 1
    assert thay_duoc >= 4  # không cổng nào khớp là phép thử mù, không phải «đạt»
    import annex2_quality_gate as a2
    assert a2.SOURCE_URL == nguon["ICH-E6R3-ANNEX2"]


# ───────────────────────────────────────────────────────────────────────────── TỔNG + MÃ THOÁT
def test_so_hong_thi_q2_q7_chua_do_ma_2(tmp_path):
    kq = LQ.kiem(tmp_path, so={"schema": "sai"}, ket_quet={}, nap=_nap(), bay_gio=HOM_NAY)
    # Q2–Q8 (Q8 thêm 10/12/2026) đều «chưa đo được» khi sổ hỏng — không phép đo nào được suy «đạt».
    assert [x["trang_thai"] for x in kq["phep_do"]] == [LQ.DAT] + [LQ.KHONG_DO] * 7
    assert kq["ma_thoat"] == 2


def test_chi_con_viec_ra_soat_van_la_ma_1(tmp_path):
    _cong_cu(tmp_path, "a.py", 'A = "Chuẩn A 2024"\n')
    # Q7 (06/12/2026) đọc bộ nguyên tắc cổng: truyền một bộ tối thiểu viện dẫn đúng chuẩn của sổ thử.
    nt = {"cong": {"G2": [{"ma": "NTC-G2-1", "can_cu": "ICH E9 1998"}]}}
    so = _so(_chuan(ngay_ra_soat=None, khop_co_so="ICH E9", khop_can_cu="ICH E9",
                    ap_dung_cong=[f"G{i}" for i in range(11)]))
    kq = LQ.kiem(tmp_path, so=so, ket_quet={}, nap=_nap(), bay_gio=HOM_NAY, nguyen_tac=nt)
    assert kq["tong"][LQ.VIEC] == 1 and kq["tong"][LQ.LOI] == 0 and kq["ma_thoat"] == 1
    so = _so(_chuan(khop_co_so="ICH E9", khop_can_cu="ICH E9", ap_dung_cong=[f"G{i}" for i in range(11)]))
    kq = LQ.kiem(tmp_path, so=so, ket_quet={}, nap=_nap(), bay_gio=HOM_NAY, nguyen_tac=nt)
    assert kq["ma_thoat"] == 0
    # Đối chứng: thiếu bộ nguyên tắc ⇒ Q7 chưa đo được ⇒ mã 2, không bao giờ 0.
    assert LQ.kiem(tmp_path, so=so, ket_quet={}, nap=_nap(), bay_gio=HOM_NAY)["ma_thoat"] == 2


@pytest.mark.parametrize("ma", [0, 1, 2])
def test_main_ma_thoat_khop_json(monkeypatch, capsys, ma):
    monkeypatch.setattr(LQ, "kiem", lambda: {"ngay": "x", "phep_do": [], "tong": {}, "so_chuan": 0, "ma_thoat": ma})
    assert LQ.main(["kiem", "--json"]) == ma
    assert json.loads(capsys.readouterr().out)["ma_thoat"] == ma


def test_khong_sua_so_that_khi_kiem():
    truoc = copy.deepcopy(SO_THAT)
    LQ.kiem(LQ.REPO, so=SO_THAT, ket_quet={}, nap=_nap(), bay_gio=HOM_NAY)
    assert SO_THAT == truoc
