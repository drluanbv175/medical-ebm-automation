# -*- coding: utf-8 -*-
"""Sổ đột biến = tệp gốc + mảnh `config/dot_bien/*.json` (08/12/2026). Repo tạm, ngoại tuyến.

Vì sao có tệp này: đo ngày 08/12/2026, 16 PR mở cùng NỐI mục vào cuối mảng `dot_bien` của MỘT tệp
`config/dot_bien_dinh_ky.json` ⇒ hai PR bất kỳ xung đột văn bản; gộp một PR là mọi PR còn lại phải gộp lại nhánh gốc và
chạy lại CI 40–60 phút. Bảo vệ nhánh `strict=false` ⇒ PR không xung đột văn bản gộp được ngay. Nay mỗi PR thêm một tệp
mảnh riêng; bộ đọc chung (`kiem_dot_bien_dinh_ky.doc_so`) gộp tệp gốc + mảnh, fail-closed khi mã trùng / mảnh hỏng /
mảnh rỗng. Chốt: mọi nơi đọc sổ (kiểm đột biến, chia mảnh CI, kiểm chứng hệ thống, gợi ý «chưa commit», kích hoạt CI)
đều thấy mảnh. Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest
import yaml

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT / "tools") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "tools"))

import chia_manh_dot_bien as CM  # noqa: E402
import kiem_chung_he_thong as KC  # noqa: E402
import kiem_dot_bien_dinh_ky as KDB  # noqa: E402


def _db(ma: str, test: str = "tests/test_a.py") -> dict:
    return {"ma": ma, "chot": f"chốt {ma}", "tep": "tools/a.py", "cu": "x = 1", "moi": "x = 2", "test": test}


def _ghi(p: Path, du) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(du if isinstance(du, str) else json.dumps(du, ensure_ascii=False), encoding="utf-8", newline="\n")


def _repo(tmp: Path, goc: list, manh: dict | None = None) -> Path:
    _ghi(tmp / KDB.SO, {"dot_bien": goc})
    for ten, du in (manh or {}).items():
        _ghi(tmp / KDB.THU_MUC_MANH / ten, du)
    return tmp


# ── bộ đọc chung
def test_khong_co_thu_muc_manh_giu_nguyen_hanh_vi_cu(tmp_path):
    goc = _repo(tmp_path, [_db("A1"), _db("A2")])
    assert [m["ma"] for m in KDB.doc_so(goc)] == ["A1", "A2"]
    assert KDB.cac_tep_so(goc) == [goc / KDB.SO]


def test_gop_tep_goc_roi_manh_theo_ten_tep(tmp_path):
    goc = _repo(tmp_path, [_db("A1")], {
        "z-sau.json": {"dot_bien": [_db("Z1"), _db("Z2")]},
        "b-truoc.json": {"ghi_chu": "mảnh", "dot_bien": [_db("B1")]},
    })
    assert [m["ma"] for m in KDB.doc_so(goc)] == ["A1", "B1", "Z1", "Z2"]
    assert [p.name for p in KDB.cac_tep_so(goc)] == ["dot_bien_dinh_ky.json", "b-truoc.json", "z-sau.json"]


def test_tep_khong_phai_json_trong_thu_muc_manh_khong_duoc_doc(tmp_path):
    goc = _repo(tmp_path, [_db("A1")], {"b.json": {"dot_bien": [_db("B1")]}})
    _ghi(goc / KDB.THU_MUC_MANH / "README.md", "# không phải sổ")
    _ghi(goc / KDB.THU_MUC_MANH / "c.json.bak", "{hỏng")
    assert [m["ma"] for m in KDB.doc_so(goc)] == ["A1", "B1"]


@pytest.mark.parametrize("manh", [
    {"b.json": {"dot_bien": [_db("A1")]}},                                       # trùng tệp gốc
    {"b.json": {"dot_bien": [_db("B1")]}, "b 2.json": {"dot_bien": [_db("B1")]}},  # bản sao xung đột OneDrive
])
def test_ma_trung_giua_cac_nguon_la_so_hong(tmp_path, manh):
    goc = _repo(tmp_path, [_db("A1")], manh)
    with pytest.raises(ValueError, match="mã trùng"):
        KDB.doc_so(goc)


def test_ma_trung_trong_tep_goc_cung_la_so_hong(tmp_path):
    with pytest.raises(ValueError, match="mã trùng.*A1"):
        KDB.doc_so(_repo(tmp_path, [_db("A1"), _db("A1")]))


@pytest.mark.parametrize("du", [{"dot_bien": []}, {"ghi_chu": "quên mảng"}, [_db("B1")], "{hỏng"])
def test_manh_rong_hoac_hong_la_so_hong(tmp_path, du):
    goc = _repo(tmp_path, [_db("A1")], {"b.json": du})
    with pytest.raises(ValueError):
        KDB.doc_so(goc)


def test_manh_thieu_khoa_la_so_hong(tmp_path):
    hong = _db("B1")
    del hong["test"]
    with pytest.raises(ValueError, match="B1 thiếu khoá"):
        KDB.doc_so(_repo(tmp_path, [_db("A1")], {"b.json": {"dot_bien": [hong]}}))


# ── mọi nơi đọc sổ đều thấy mảnh
def test_chia_manh_ci_phu_ca_ma_trong_manh(tmp_path):
    goc = _repo(tmp_path, [_db("A1", "tests/t1.py"), _db("A2", "tests/t2.py")],
                {"b.json": {"dot_bien": [_db("B1", "tests/t3.py"), _db("B2", "tests/t4.py")]}})
    ds = KDB.doc_so(goc)
    cac_manh = CM.chia(ds, 3)
    assert sorted(ma for m in cac_manh for ma in m) == ["A1", "A2", "B1", "B2"]


def test_chia_manh_ci_cli_in_ma_cua_manh(tmp_path, capsys):
    goc = _repo(tmp_path, [_db("A1")], {"b.json": {"dot_bien": [_db("B1")]}})
    assert CM.main(["--so-manh", "1", "--manh", "0", "--goc", str(goc)]) == 0
    assert capsys.readouterr().out.strip() == "A1,B1"


def test_chia_manh_ci_tu_choi_so_co_ma_trung_qua_manh(tmp_path):
    goc = _repo(tmp_path, [_db("A1")], {"b.json": {"dot_bien": [_db("A1")]}})
    assert CM.main(["--so-manh", "1", "--manh", "0", "--goc", str(goc)]) == 2


def test_kiem_chung_he_thong_doc_ca_manh(tmp_path):
    goc = _repo(tmp_path, [_db("A1")], {"b.json": {"dot_bien": [_db("B1")]}})
    _, _, so = KC.doc_nguon(goc)
    assert sorted(so) == ["A1", "B1"]


def test_kiem_chung_he_thong_ma_trung_qua_manh_la_khong_doc_duoc(tmp_path):
    goc = _repo(tmp_path, [_db("A1")], {"b.json": {"dot_bien": [_db("A1")]}})
    assert KC.doc_nguon(goc)[2] is None


def test_goi_y_chua_commit_thay_ma_trong_manh(tmp_path):
    goc = _repo(tmp_path, [_db("A1")], {"b.json": {"dot_bien": [_db("B1")]}})
    assert KDB.ma_chi_o_thu_muc_lam_viec(goc, ["B1", "X9"]) == ["B1"]


def test_ci_kich_hoat_khi_pr_chi_them_manh():
    wf = yaml.safe_load((REPO_ROOT / ".github" / "workflows" / "dot-bien-dinh-ky.yml").read_text(encoding="utf-8"))
    tren = wf.get("on", wf.get(True))   # PyYAML đọc khoá «on» thành True
    assert "config/dot_bien/**" in tren["pull_request"]["paths"]


def test_so_that_cua_repo_doc_duoc_va_khong_trung_ma():
    ds = KDB.doc_so(REPO_ROOT)
    assert len({m["ma"] for m in ds}) == len(ds) > 0
