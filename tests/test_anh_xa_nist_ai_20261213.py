# -*- coding: utf-8 -*-
"""Chốt cho tools/anh_xa_nist_ai.py — ánh xạ NIST AI RMF 1.0 / AI 600-1 ↔ chốt của hệ + kiểm kê mô hình (13/12/2026).

Mỗi test dựng một repo giả tối thiểu trong thư mục tạm (sổ + tệp mã + tệp chốt) rồi làm hỏng ĐÚNG một chỗ, để phép
đo đỏ đúng lý do. Test cuối chạy trên sổ THẬT của repo: không lỗi, dòng CHUA_DO giữ mã 2 (không bao giờ xanh).
"""
from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import anh_xa_nist_ai as N  # noqa: E402

HEX = "a" * 64

SO_MAU = {
    "schema": "anh_xa_nist_ai/v1",
    "nguon": [{"ma": "NIST-AI-100-1", "ten": "AI RMF 1.0", "phien_ban": "1.0 (01/2023)",
               "doi": "https://doi.org/10.6028/NIST.AI.100-1", "sha256_pdf": HEX, "ngay_doc": "2026-12-13"}],
    "anh_xa": [
        {"ma_nist": ["600-1 GV-1.6-003", "RMF GOVERN 1.6"], "noi_dung": "kiểm kê", "co_che": "sổ kiểm kê",
         "trang_thai": "DAT", "chot": ["tests/test_mau.py"]},
    ],
    "kiem_ke_mo_hinh": [
        {"tep": "tools/a.py", "hang": "MODEL_MAC_DINH", "mo_hinh": "claude-sonnet-5-5", "pham_vi": "nghiên cứu",
         "muc_dich": "soạn nháp", "giam_sat_nguoi": "bác sĩ duyệt"},
    ],
}


def _repo(tmp_path: Path, so: dict | None = None, ma_a: str = 'MODEL_MAC_DINH = "claude-sonnet-5-5"\n') -> Path:
    goc = tmp_path / "goc"
    (goc / "config").mkdir(parents=True)
    (goc / "tools").mkdir()
    (goc / "tests").mkdir()
    (goc / "app").mkdir()
    (goc / "tools" / "a.py").write_text(ma_a, encoding="utf-8", newline="\n")
    (goc / "tests" / "test_mau.py").write_text("def test_x():\n    assert True\n", encoding="utf-8", newline="\n")
    (goc / N.TEP_SO).write_text(json.dumps(so if so is not None else SO_MAU, ensure_ascii=False),
                                encoding="utf-8", newline="\n")
    return goc


def _so(**sua) -> dict:
    s = copy.deepcopy(SO_MAU)
    for k, v in sua.items():
        s[k] = v
    return s


def test_repo_mau_dat(tmp_path):
    kq = N.kiem(_repo(tmp_path))
    assert kq["loi"] == [] and kq["chua_do"] == [] and kq["dat"] == 1 and kq["ma_thoat"] == 0


def test_schema_sai_la_loi(tmp_path):
    kq = N.kiem(_repo(tmp_path, _so(schema="anh_xa_nist_ai/v0")))
    assert kq["ma_thoat"] == 1 and "schema" in kq["loi"][0]


def test_n1_sha256_sai_khuon(tmp_path):
    s = _so()
    s["nguon"][0]["sha256_pdf"] = "abc"
    kq = N.kiem(_repo(tmp_path, s))
    assert kq["ma_thoat"] == 1 and any("sha256_pdf" in x for x in kq["loi"])


def test_n1_doi_khong_https(tmp_path):
    s = _so()
    s["nguon"][0]["doi"] = "10.6028/NIST.AI.100-1"
    kq = N.kiem(_repo(tmp_path, s))
    assert any("«doi»" in x for x in kq["loi"])


def test_n1_nguon_khong_doi_can_url_va_isbn(tmp_path):
    s = _so()
    n = s["nguon"][0]
    del n["doi"]
    kq = N.kiem(_repo(tmp_path, s))
    assert any("«isbn»" in x for x in kq["loi"])
    n["url"], n["isbn"] = "https://iris.example/handle/1", "978-92-4-008475-9"
    assert N.kiem(_repo(tmp_path / "b", s))["loi"] == []


def test_n2_ma_who_dung_khuon_va_sai_khuon(tmp_path):
    s = _so()
    s["anh_xa"][0]["ma_nist"] = ["WHO-LMM-2024 tr.18 bia-trich-dan"]
    assert N.kiem(_repo(tmp_path, s))["dat"] == 1
    s["anh_xa"][0]["ma_nist"] = ["WHO-LMM-2024 trang 18 bia-trich-dan"]
    kq = N.kiem(_repo(tmp_path / "b", s))
    assert kq["dat"] == 0 and any("ma_nist" in x for x in kq["loi"])


def test_n2_ma_nist_sai_khuon(tmp_path):
    s = _so()
    s["anh_xa"][0]["ma_nist"] = ["600-1 GV-1.6-3"]
    kq = N.kiem(_repo(tmp_path, s))
    assert any("ma_nist" in x for x in kq["loi"]) and kq["dat"] == 0


def test_n2_trang_thai_la_khong_tinh_dat(tmp_path):
    s = _so()
    s["anh_xa"][0]["trang_thai"] = "XANH"
    kq = N.kiem(_repo(tmp_path, s))
    assert any("trang_thai" in x for x in kq["loi"]) and kq["dat"] == 0


def test_n2_chot_khong_ton_tai(tmp_path):
    s = _so()
    s["anh_xa"][0]["chot"] = ["tests/test_vang.py"]
    kq = N.kiem(_repo(tmp_path, s))
    assert any("không tồn tại" in x for x in kq["loi"]) and kq["dat"] == 0


def test_n2_chot_khong_co_test(tmp_path):
    goc = _repo(tmp_path)
    (goc / "tests" / "test_mau.py").write_text("# chỉ có chú thích def test_ trong dòng\nX = 1\n",
                                               encoding="utf-8", newline="\n")
    kq = N.kiem(goc)
    assert any("không có test" in x for x in kq["loi"])


def test_n2_chot_ra_ngoai_repo(tmp_path):
    s = _so()
    s["anh_xa"][0]["chot"] = ["../ngoai/test_y.py"]
    goc = _repo(tmp_path, s)
    (tmp_path / "ngoai").mkdir()
    (tmp_path / "ngoai" / "test_y.py").write_text("def test_y():\n    pass\n", encoding="utf-8", newline="\n")
    kq = N.kiem(goc)
    assert any("không hợp lệ" in x for x in kq["loi"]) and kq["dat"] == 0


def test_n2_chua_do_khong_bao_gio_xanh(tmp_path):
    s = _so()
    s["anh_xa"][0] = {"ma_nist": ["RMF MEASURE 1.3"], "noi_dung": "rà độc lập", "co_che": "chưa có",
                      "trang_thai": "CHUA_DO", "ly_do_chua_do": "chưa có người rà hệ độc lập"}
    kq = N.kiem(_repo(tmp_path, s))
    assert kq["loi"] == [] and len(kq["chua_do"]) == 1 and kq["ma_thoat"] == 2


def test_n2_chua_do_thieu_ly_do_la_loi(tmp_path):
    s = _so()
    s["anh_xa"][0] = {"ma_nist": ["RMF MEASURE 1.3"], "noi_dung": "rà độc lập", "co_che": "chưa có",
                      "trang_thai": "CHUA_DO"}
    kq = N.kiem(_repo(tmp_path, s))
    assert kq["ma_thoat"] == 1 and any("ly_do_chua_do" in x for x in kq["loi"])


def test_n3_ma_lech_so(tmp_path):
    kq = N.kiem(_repo(tmp_path, ma_a='MODEL_MAC_DINH = "claude-opus-5-5"\n'))
    assert any("sổ khai claude-sonnet-5-5 nhưng mã là claude-opus-5-5" in x for x in kq["loi"])


def test_n3_hang_mo_hinh_chua_kiem_ke(tmp_path):
    goc = _repo(tmp_path)
    (goc / "app" / "con").mkdir()
    (goc / "app" / "con" / "b.py").write_text('MODEL_ANH: str = "claude-fable-5-2"\nTEN = "claude-ghi-chu"\n',
                                             encoding="utf-8", newline="\n")
    kq = N.kiem(goc)
    loi = [x for x in kq["loi"] if "CHƯA kiểm kê" in x]
    assert len(loi) == 1 and "app/con/b.py::MODEL_ANH" in loi[0]


def test_main_json_tra_ma(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(N, "BASE", _repo(tmp_path))
    monkeypatch.setattr(N, "kiem", lambda goc=None: {"ma_thoat": 2, "loi": [], "chua_do": ["x"], "dat": 0})
    assert N.main(["--json"]) == 2
    assert json.loads(capsys.readouterr().out)["ma_thoat"] == 2


def test_so_that_cua_repo():
    kq = N.kiem()
    assert kq["loi"] == [], kq["loi"]
    assert kq["ma_thoat"] == (2 if kq["chua_do"] else 0)
    assert kq["dat"] >= 8
