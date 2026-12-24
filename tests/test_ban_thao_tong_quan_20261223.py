# -*- coding: utf-8 -*-
"""Bài tổng quan đọc như một phản biện (23/12/2026).

Bản thảo tổng quan phạm vi giả lập qua mọi cổng nhưng gọi 42 nguồn tài liệu là «42 người được phân tích», để nhãn tiếng
Anh trong tóm tắt, in tên bộ máy nội bộ, nêu một nhóm là «nhiều nhất» khi hai nhóm bằng nhau, và để trống trích dẫn của
các nguồn đưa vào bằng chữ «chưa có thông tin».
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
for _p in (str(REPO / "tools"), str(REPO)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import ban_nop_g7 as BN  # noqa: E402
import g7_quality_gate as G7Q  # noqa: E402
import mo_hinh_ban_do as MBD  # noqa: E402
import run_g7_auto as G7  # noqa: E402

PHAM_VI = {"design_code": "sr_ma",
           "gate_params": {"G1": {"design": "sr_ma", "bien_the_thiet_ke": {"ma": "scoping_review"}}}}
GOP = {"design_code": "sr_ma", "gate_params": {"G1": {"design": "sr_ma"}}}


@pytest.fixture(params=[(PHAM_VI, "nguồn bằng chứng"), (GOP, "nghiên cứu")], ids=["pham-vi", "gop"])
def de_tai(tmp_path, request):
    meta, dv = request.param
    (tmp_path / "study_meta.json").write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8", newline="\n")
    return tmp_path, dv


def test_tom_tat_dem_nguon_khong_dem_nguoi(de_tai):
    d, dv = de_tai
    kq6 = {"da_dung": True, "n_total_txt": "42"}
    assert G7.so_nguoi_tom_tat_g7(d, "ZZ", "sr_ma", kq6, None) == f"42 {dv} được phân tích"
    assert G7.so_nguoi_tom_tat_g7(d, "ZZ", "cross_sectional", kq6, None) == "42 người được phân tích"


def test_ban_sach_goi_dung_don_vi_cua_tong_quan(de_tai):
    d, dv = de_tai
    van = ("**Tuyển chọn người tham gia:**  \nSố người được phân tích: 42   \n"
           "**Hình 2. Sơ đồ luồng người tham gia/nghiên cứu**\n")
    sach = BN._chuan_thuat_ngu(van, "sr_ma", BN._don_vi_tong_quan(d))
    assert f"**Tuyển chọn {dv}:**" in sach and f"Số {dv} được phân tích: 42" in sach
    assert f"Sơ đồ luồng chọn {dv}**" in sach and "người" not in sach
    khac = BN._chuan_thuat_ngu(van, "cohort", dv)
    assert "Số người được phân tích: 42" in khac and "Hình 2. Sơ đồ luồng người tham gia**" in khac


def test_moi_nhan_tom_tat_tieng_anh_co_chu_tieng_viet():
    ma = (REPO / "tools" / "run_g7_auto.py").read_text(encoding="utf-8")
    nhan = set(re.findall(r"\*\*([A-Z][A-Za-z/ ]+):\*\*", ma))
    assert len(nhan) > 20 and not nhan - set(BN.NHAN_TOM_TAT)
    assert BN._lam_sach_dong("**Risk of bias:** RoB 2.  ", {}, {}).startswith("**Nguy cơ sai lệch:** RoB 2")


def test_ten_bo_may_noi_bo_khong_vao_bai():
    ra = BN._lam_sach_dong("Phần mềm: Python 3 (bộ máy mo_hinh_ban_do) cho đếm nguồn; R 4.6 kiểm chéo.", {}, {})
    assert ra == "Phần mềm: Python 3 cho đếm nguồn; R 4.6 kiểm chéo."


def test_cau_tro_muc_cua_bai_khong_thanh_ke_hoach_phan_tich():
    dong = "\n".join(G7._ket_qua_ban_do_g7({}, {}))
    assert "§" not in dong and "phần Tuyển chọn" in dong and "phần Kết cục phụ" in dong


@pytest.mark.parametrize("ma, dong_hang", [([1, 1, 2, 2, 3], ["A", "B"]), ([1, 1, 1, 2, 2], [])])
def test_nhom_bang_nhau_neu_du_ten(ma, dong_hang):
    kq = MBD.phan_tich([{"loai": m} for m in ma], "loai", nhan={"1": "A", "2": "B", "3": "C"})
    assert kq["nhom_dong_hang"] == dong_hang and kq["nhom_nhieu_nhat"]["nhan"] == "A"


CHUA_CO = "*Trích dẫn từng nghiên cứu được đưa vào:* chưa có thông tin  \n*(2)* chưa có thông tin  \n"
CO_NOI_DUNG = "Bài gốc chưa có thông tin về liều.\nNăm nguồn ghi «chưa có thông tin» ở cột tài trợ.\n"


def test_nhan_chua_co_thong_tin_la_o_trong():
    assert G7Q.nhan_chua_co_thong_tin(CHUA_CO) == ["Trích dẫn từng nghiên cứu được đưa vào", "(2)"]
    assert G7Q.nhan_chua_co_thong_tin(CO_NOI_DUNG) == []


@pytest.mark.parametrize("gia_lap, trang_thai", [(False, "REVIEW"), (True, "PASS")])
def test_cong_g7_khong_cho_de_tai_that_de_nhan_trong(gia_lap, trang_thai):
    kq = G7Q.evaluate_g7_quality(manuscript_text=CHUA_CO, checkpoints={}, meta={}, la_gia_lap=gia_lap)
    tc = next(c for c in kq["automatic_criteria"] if c["id"] == "G7-AUTO-05")
    assert tc["status"] == trang_thai and "chưa có" in tc["evidence"]


def test_evaluate_study_doc_dung_loai_de_tai(tmp_path, monkeypatch):
    d = tmp_path / "exports" / "ZZ-THAT"
    d.mkdir(parents=True)
    (d / "study_meta.json").write_text(json.dumps(PHAM_VI, ensure_ascii=False), encoding="utf-8", newline="\n")
    (d / "G7_A8_MANUSCRIPT_ZZ-THAT.md").write_text(CHUA_CO, encoding="utf-8", newline="\n")
    nhan = {}
    that = G7Q.evaluate_g7_quality
    monkeypatch.setattr(G7Q, "evaluate_g7_quality", lambda **k: nhan.update(k) or that(**k))
    monkeypatch.setattr(G7Q.GC, "is_synthetic_test_study", lambda s, r=None: s == "ZZ-GIA")
    G7Q.evaluate_study("ZZ-THAT", d, write=False, repo_root=tmp_path)
    assert nhan["la_gia_lap"] is False


def test_o_diem_manh_cua_tong_quan_hoi_quy_trinh_khong_hoi_co_mau():
    dm = G7.diem_manh_tu_du_kien_g7(n_adjusted=0, formula_used="", sample_size_detail="", effect_text="",
                                    g3_n_chot=None, design_code="sr_ma", bias_controls=None, tom_tat_g6=None,
                                    sap_tom_tat=None)
    assert dm[0].startswith("*(2)* [CẦN — điểm mạnh khác của quy trình tổng quan") and "cỡ mẫu" not in dm[0]
