# -*- coding: utf-8 -*-
"""Q7 lớp quy chuẩn — căn cứ nguyên tắc cổng ↔ sổ quy chuẩn ↔ `STANDARDS_BASIS` của cổng (06/12/2026).

Bác sĩ hỏi 06/12/2026 «đầu ra đã đúng tiêu chuẩn, chuẩn mực quốc tế của từng cổng chưa». Đo trước khi vá: căn cứ của
57 nguyên tắc cổng (bộ bác sĩ duyệt 30/11) viện dẫn 22 chuẩn không có trong sổ và 53 cặp (chuẩn, cổng) mà cổng không
khai trong `STANDARDS_BASIS` — Q1–Q6 vẫn xanh vì chỉ nhìn những gì sổ đã biết. Test này khoá:
  • tách căn cứ đúng (ngoặc, « + », «TRIPOD+AI»);
  • mỗi mảnh căn cứ khớp một chuẩn trong sổ hoặc là căn cứ nội bộ đúng mẫu; chuẩn khớp phải gắn đúng cổng;
  • chuỗi KHÉP KÍN trên dữ liệu thật: nguyên tắc ở cổng G viện dẫn chuẩn X ⇒ cổng G khai X trong STANDARDS_BASIS;
  • định danh đã xác minh 06/12/2026 không lệch cặp PMID–DOI (lỗi có thật ở G10 trước đó).
Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import importlib
import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "tools") not in sys.path:
    sys.path.insert(0, str(ROOT / "tools"))

import lop_quy_chuan as LQ  # noqa: E402

SO_THAT = json.loads((ROOT / "config" / "lop_quy_chuan.json").read_text(encoding="utf-8"))
NT_THAT = json.loads((ROOT / "config" / "nguyen_tac_cong.json").read_text(encoding="utf-8"))


def _co_so(i: int):
    m = importlib.import_module(f"g{i}_quality_gate")
    return list(getattr(m, "STANDARDS_BASIS", None) or getattr(m, "_STANDARDS_BASIS", None) or [])


def _chuan(**k):
    c = {"ma": "CHUAN-A", "khop_can_cu": r"Chuẩn A", "ap_dung_cong": ["G2"]}
    c.update(k)
    return c


def _so(*chuan, noi_bo=r"^Nguyên tắc tổng"):
    so = {"schema": LQ.SCHEMA, "chuan": list(chuan)}
    if noi_bo is not None:
        so["can_cu_noi_bo"] = {"mau": noi_bo}
    return so


def _nt(can_cu, cong="G2", xuyen=None):
    return {"cong": {cong: [{"ma": f"NTC-{cong}-1", "can_cu": can_cu}]},
            "nguyen_tac_xuyen_cong": [{"ma": "NTC-XN", "can_cu": xuyen}] if xuyen else []}


# ───────────────────────────────────────────────────────────────────────────── tách căn cứ
@pytest.mark.parametrize("s, ky_vong", [
    ("A; B", ["A", "B"]),
    ("A (x; y); B", ["A (x; y)", "B"]),
    ("Luật 91/2025/QH15 + Nghị định 356/2025/NĐ-CP; ICH", ["Luật 91/2025/QH15", "Nghị định 356/2025/NĐ-CP", "ICH"]),
    ("EQUATOR (SPIRIT/TRIPOD+AI/PRISMA); GRAMMS", ["EQUATOR (SPIRIT/TRIPOD+AI/PRISMA)", "GRAMMS"]),
    ("TRIPOD+AI 2024; PRISMA 2020", ["TRIPOD+AI 2024", "PRISMA 2020"]),
    ("ICH E9 1998 + E9(R1) 2019; ", ["ICH E9 1998", "E9(R1) 2019"]),
    ("", []),
])
def test_tach_can_cu(s, ky_vong):
    assert LQ.tach_can_cu(s) == ky_vong


# ───────────────────────────────────────────────────────────────────────────── Q7 trên dữ liệu thử
def test_q7_khop_va_gan_dung_cong_la_dat():
    x = LQ.do_q7(_so(_chuan()), _nt("Chuẩn A 2024 (mục 3)"))
    assert x["trang_thai"] == LQ.DAT and x["so_manh"] == 1


def test_q7_manh_khong_khop_chuan_nao_la_loi():
    x = LQ.do_q7(_so(_chuan()), _nt("Chuẩn A; Chuẩn B 2025"))
    assert x["trang_thai"] == LQ.LOI
    assert x["chi_tiet"] == ["NTC-G2-1: căn cứ «Chuẩn B 2025» không khớp chuẩn nào trong sổ — thêm chuẩn (nguồn đã "
                             "đọc, rà soát) hoặc sửa mẫu khop_can_cu"]


def test_q7_chuan_khop_nhung_so_chua_gan_cong_la_loi():
    x = LQ.do_q7(_so(_chuan(ap_dung_cong=["G5"])), _nt("Chuẩn A"))
    assert x["trang_thai"] == LQ.LOI
    assert x["chi_tiet"] == ["NTC-G2-1: viện dẫn CHUAN-A nhưng sổ chưa gắn G2 — cổng G2 phải khai chuẩn này trong "
                             "STANDARDS_BASIS (Q6) và sổ gắn cổng"]


def test_q7_moi_chuan_ma_manh_khop_deu_phai_gan_cong():
    """Một mảnh viện dẫn nhiều chuẩn (vd «EQUATOR: CONSORT / STROBE») ⇒ từng chuẩn khớp đều phải gắn cổng."""
    so = _so(_chuan(), _chuan(ma="CHUAN-B", khop_can_cu=r"\bB\b", ap_dung_cong=["G9"]))
    x = LQ.do_q7(so, _nt("Chuẩn A / B"))
    assert x["trang_thai"] == LQ.LOI and len(x["chi_tiet"]) == 1 and "CHUAN-B" in x["chi_tiet"][0]


@pytest.mark.parametrize("rx", ["", None, "Chuẩn ("])
def test_q7_chuan_thieu_hoac_hong_mau_khop_can_cu_la_loi(rx):
    x = LQ.do_q7(_so(_chuan(), _chuan(ma="CHUAN-X", khop_can_cu=rx)), _nt("Chuẩn A"))
    assert x["trang_thai"] == LQ.LOI and any(c.startswith("CHUAN-X: ") for c in x["chi_tiet"])


def test_q7_can_cu_noi_bo_dung_mau_duoc_mien_sai_mau_thi_khong():
    nt = _nt("Nguyên tắc tổng nghiên cứu (bác sĩ 30/11/2026); Chuẩn A")
    assert LQ.do_q7(_so(_chuan()), nt)["trang_thai"] == LQ.DAT
    assert LQ.do_q7(_so(_chuan(), noi_bo=None), nt)["trang_thai"] == LQ.LOI  # sổ không khai mẫu ⇒ không miễn
    assert LQ.do_q7(_so(_chuan(), noi_bo="^Lời duyệt"), nt)["trang_thai"] == LQ.LOI
    assert LQ.do_q7(_so(_chuan(), noi_bo="("), nt)["trang_thai"] == LQ.LOI  # mẫu hỏng ⇒ lỗi, không miễn ngầm


def test_q7_xuyen_cong_chi_kiem_manh_khong_kiem_cong():
    assert LQ.do_q7(_so(_chuan(ap_dung_cong=["G2"])), _nt("Chuẩn A", xuyen="Chuẩn A"))["trang_thai"] == LQ.DAT
    x = LQ.do_q7(_so(_chuan()), _nt("Chuẩn A", xuyen="Chuẩn Z"))
    assert x["trang_thai"] == LQ.LOI and x["chi_tiet"][0].startswith("NTC-XN: căn cứ «Chuẩn Z»")


@pytest.mark.parametrize("nt", [None, {}, {"cong": {}}, "rác"])
def test_q7_khong_co_bo_nguyen_tac_la_chua_do(nt):
    assert LQ.do_q7(_so(_chuan()), nt)["trang_thai"] == LQ.KHONG_DO


def test_kiem_doc_bo_nguyen_tac_tu_repo(tmp_path):
    (tmp_path / "config").mkdir()
    (tmp_path / "config" / "nguyen_tac_cong.json").write_text(json.dumps(_nt("Chuẩn A")),
        encoding="utf-8", newline="\n")
    kq = LQ.kiem(tmp_path, so=_so(_chuan()), ket_quet={}, nap=lambda t: (_ for _ in ()).throw(ImportError(t)))
    assert next(x for x in kq["phep_do"] if x["ma"] == "Q7")["trang_thai"] == LQ.DAT


# ───────────────────────────────────────────────────────────────────────────── DỮ LIỆU THẬT
def test_q7_that_dat_va_moi_manh_deu_co_chu():
    assert LQ.do_q7(SO_THAT, NT_THAT)["trang_thai"] == LQ.DAT
    dong, loi = LQ.bang_can_cu(SO_THAT, NT_THAT)
    assert not loi
    assert len(dong) >= 100  # 57 nguyên tắc cổng + xuyên cổng — đo 06/12/2026: 110 mảnh
    assert all(d["chuan"] or d["noi_bo"] for d in dong)
    assert {d["nguyen_tac"] for d in dong if d["noi_bo"]} == {"NTC-G10-1", "NTC-XN"}


def test_chuoi_khep_kin_nguyen_tac_den_standards_basis_cua_cong():
    """Không qua sổ: nguyên tắc ở cổng G viện dẫn chuẩn X ⇒ STANDARDS_BASIS của G có mục khớp `khop_co_so` của X."""
    mau = {c["ma"]: c["khop_co_so"] for c in SO_THAT["chuan"]}
    ten = {f"G{i}": [str(x.get("standard")) for x in _co_so(i)] for i in range(11)}
    thieu = []
    for d in LQ.bang_can_cu(SO_THAT, NT_THAT)[0]:
        for ma in d["chuan"] if d["cong"] else []:
            if not any(re.search(mau[ma], t) for t in ten[d["cong"]]):
                thieu.append((d["nguyen_tac"], ma))
    assert not thieu, thieu


def test_moi_chuan_trong_so_co_mau_khop_can_cu_va_ra_soat():
    assert len(SO_THAT["chuan"]) >= 36
    for c in SO_THAT["chuan"]:
        assert str(c.get("khop_can_cu") or "").strip(), c["ma"]
        re.compile(c["khop_can_cu"])
        assert c.get("ngay_ra_soat") and str(c.get("can_cu_ra_soat") or "").strip(), c["ma"]
    assert SO_THAT["can_cu_noi_bo"]["mau"].startswith("^")


# Định danh đã xác minh 06/12/2026 qua PubMed (PMID ↔ DOI cùng một bản đăng). Bản đồng xuất bản có PMID/DOI riêng.
DA_XAC_MINH = {
    "40294953": "10.1136/bmj-2024-081477",  # SPIRIT 2025 — BMJ
    "40294593": "10.1001/jama.2025.4486",  # SPIRIT 2025 — JAMA
    "42290521": "10.1016/S0140-6736(25)00770-6",  # SPIRIT 2025 — Lancet
    "40228833": "10.1136/bmj-2024-081123",  # CONSORT 2025 — BMJ
    "40228499": "10.1001/jama.2025.4347",  # CONSORT 2025 — JAMA
    "18064739": "10.1016/S0140-6736(07)61602-X",  # STROBE
    "26511519": "10.1136/bmj.h5527",  # STARD 2015
    "38626948": "10.1136/bmj-2023-078378",  # TRIPOD+AI
    "33782057": "10.1136/bmj.n71",  # PRISMA 2020
    "24411643": "10.1016/S0140-6736(13)62329-6",  # REWARD
    "21390871": "10.1080/08989621.2011.557296",  # Singapore Statement
    "18416914": "10.1258/jhsrp.2007.007074",  # GRAMMS
    "20494804": "10.1016/j.jclinepi.2010.02.006",  # COSMIN
    "25441757": "10.1016/j.ijnurstu.2014.09.006",  # SAMPL
    "29531025": "10.1073/pnas.1710755115",  # Boutron 2018
    "26978244": "10.1038/sdata.2016.18",  # FAIR
    "29260229": "10.1001/jama.2017.18556",  # Gamble SAP
    "31462805": "10.4103/ija.IJA_198_19",  # FINER (Fandino 2019)
}


@pytest.mark.parametrize("i", range(11))
def test_cap_pmid_doi_khong_lech_ban_dang(i):
    """Hồi quy: G10 từng ghi PMID bản Lancet/JAMA kèm DOI bản BMJ cho SPIRIT/CONSORT 2025."""
    nguoc = {v: k for k, v in DA_XAC_MINH.items()}
    for x in _co_so(i):
        pmid, doi = str(x.get("pmid") or ""), str(x.get("doi") or "")
        if pmid in DA_XAC_MINH and doi:
            assert doi == DA_XAC_MINH[pmid], (f"G{i}", x["standard"], pmid, doi)
        if doi in nguoc and pmid:
            assert pmid == nguoc[doi], (f"G{i}", x["standard"], pmid, doi)


def test_g0_finer_khong_tro_nham_thu_vien_equator():
    x = next(x for x in _co_so(0) if "FINER" in x["standard"])
    assert x.get("pmid") == "31462805" and "equator" not in str(x.get("url") or "")


def test_cli_can_cu_in_moi_manh_khong_co_khong_khop(capsys):
    assert LQ.main(["can-cu"]) == 0
    out = capsys.readouterr().out
    assert "NTC-G7-2 [G7]" in out and "KHÔNG KHỚP" not in out
    assert LQ.main(["can-cu", "--json"]) == 0
    assert isinstance(json.loads(capsys.readouterr().out), list)
