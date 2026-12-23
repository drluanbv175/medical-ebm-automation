# -*- coding: utf-8 -*-
"""R-31 — Research Governor chạy khi có vấn đề, không theo lịch (bác sĩ 23/12/2026).

Hiến chương phải khai đúng thứ tự xác thực → khuyến nghị → bác sĩ xác thực, tác vụ lịch đã bỏ không được quay lại sổ
lịch nền, công cụ phóng ở repo gốc phải chạy đúng lượt rà và không được tự gọi vòng tự thi công."""
from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import governor_nghien_cuu as G  # noqa: E402

HC = json.loads((ROOT / "config" / "research_governor.json").read_text(encoding="utf-8"))
KCV = HC["nhip"]["khi_co_van_de"]
PHONG = 'ma = chay_lenh([py, str(goc / "tools" / "governor_nghien_cuu.py"), "luot", "--ghi"])'
LICH = {"ky_vong": {"tac_vu": [{"id": "goi-duyet-tuan-ebm"}]}, "kich_hoat": PHONG}


def _kiem(sua=None, lich=LICH):
    loi: list = []
    chua_do: list = []
    G._kiem_khi_co_van_de({**copy.deepcopy(KCV), **(sua or {})}, lich, loi, chua_do)
    return loi, chua_do


def test_hien_chuong_that_dat():
    assert _kiem() == ([], [])
    assert KCV["quy_trinh"] == ["xac_thuc", "khuyen_nghi", "bac_si_xac_thuc"]
    assert KCV["tac_vu_lich_da_bo"] == ["ebm-governor-nghien-cuu-tuan", "ebm-governor-tu-thi-cong"]
    assert "đưa khuyến nghị tôi xác thực" in KCV["duyet"]["loi_bac_si"]
    assert "luot_tuan" not in HC["nhip"]


@pytest.mark.parametrize("sua,chu", [
    ({"lenh": "python3 tools/governor_nghien_cuu.py luot"}, "khi_co_van_de.lenh"),
    ({"toi_da_ngay": 0}, "số nguyên 1–14"), ({"toi_da_ngay": 15}, "số nguyên 1–14"),
    ({"toi_da_ngay": True}, "số nguyên 1–14"), ({"toi_da_ngay": None}, "số nguyên 1–14"),
    ({"quy_trinh": ["khuyen_nghi", "xac_thuc", "bac_si_xac_thuc"]}, "đúng thứ tự"),
    ({"quy_trinh": ["xac_thuc", "khuyen_nghi"]}, "đúng thứ tự"),
    ({"duyet": {"loi_bac_si": " "}}, "lời duyệt nguyên văn")])
def test_khai_sai_la_loi(sua, chu):
    loi, _ = _kiem(sua)
    assert len(loi) == 1 and chu in loi[0], loi


@pytest.mark.parametrize("tv", KCV["tac_vu_lich_da_bo"])
def test_tac_vu_da_bo_quay_lai_so_lich_la_loi(tv):
    loi, _ = _kiem(lich={**LICH, "ky_vong": {"tac_vu": [{"id": tv}]}})
    assert loi == [f"tác vụ lịch «{tv}» đã bỏ mà sổ lịch nền còn khai"]


def test_thieu_hoac_sai_cong_cu_phong():
    assert "không có công cụ phóng" in _kiem(lich={**LICH, "kich_hoat": None})[0][0]
    # nhắc lệnh trong lời văn không tính là có chạy
    assert "không chạy" in _kiem(lich={**LICH, "kich_hoat": "# governor_nghien_cuu.py luot --ghi"})[0][0]


def test_cong_cu_phong_khong_duoc_goi_tu_thi_cong():
    loi, _ = _kiem(lich={**LICH, "kich_hoat": PHONG + '\nchay_lenh([py, "tu-thi-cong"])'})
    assert len(loi) == 1 and "chờ bác sĩ xác thực" in loi[0]


@pytest.mark.parametrize("lich", [None, {"ky_vong": None, "kich_hoat": None}])
def test_vang_repo_goc_la_chua_do_khong_phai_dat(lich):
    loi, chua_do = _kiem(lich=lich)
    assert loi == [] and len(chua_do) == 1 and "chưa đối chiếu" in chua_do[0]


@pytest.mark.parametrize("gia_tri", [None, "lich", "tu_dong"])
def test_tu_thi_cong_chi_chay_khi_bac_si_xac_thuc(gia_tri):
    hc = copy.deepcopy(HC)
    assert hc["nhip"]["tu_thi_cong"]["kich_hoat"] == "bac_si_xac_thuc"
    hc["nhip"]["tu_thi_cong"]["kich_hoat"] = gia_tri
    kq = G.kiem_hien_chuong(hc, repo=ROOT, goc=ROOT / "khong-co", agent_md=None, phan_cong=None,
                           so_khoa_nt=None, ntd=None)
    assert any("tu_thi_cong.kich_hoat" in x for x in kq["loi"])


def test_doc_tep_that_tu_repo_goc(tmp_path):
    goc = tmp_path / "goc"
    (goc / "sync").mkdir(parents=True)
    (goc / "tools").mkdir()
    (goc / "sync" / "lich-nen-ky-vong.json").write_text(
        json.dumps({"tac_vu": [{"id": KCV["tac_vu_lich_da_bo"][0]}]}), encoding="utf-8", newline="\n")
    (goc / "tools" / "governor_khi_co_van_de.py").write_text(PHONG, encoding="utf-8", newline="\n")
    loi = G.kiem_hien_chuong_tep(goc=goc)["loi"]
    assert any("đã bỏ mà sổ lịch nền còn khai" in x for x in loi)
    assert not any("công cụ phóng" in x or "không chạy" in x for x in loi), loi


def test_bao_cao_cu_dung_han_cua_hien_chuong(tmp_path, capsys):
    tep = tmp_path / "luot.json"
    tep.write_text(json.dumps({"schema": G.SCHEMA_LUOT, "luc": "2026-01-01T00:00:00+00:00", "de_tai": [],
                               "ma_thoat": 0}),
                   encoding="utf-8", newline="\n")
    assert G.main(["bao-cao", "--tep", str(tep)]) == 2
    assert "(hạn 8)" in capsys.readouterr().out
