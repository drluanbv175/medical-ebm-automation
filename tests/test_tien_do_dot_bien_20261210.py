# -*- coding: utf-8 -*-
"""Tiến độ + thời gian từng đột biến — tools/kiem_dot_bien_dinh_ky.py (10/12/2026). Repo tạm, ngoại tuyến.

Vì sao: cân mảnh CI cần thời gian THẬT trên máy CI (Mac nhanh hơn ≈ ≥ 1,8×). Chốt: (1) mỗi đột biến xong in ngay
«[i/n] ✅|❌ <mã> <giây> s» ra stderr, stdout sạch; (2) kết quả có `giay` từng đột biến, `nen_giay`, `tong_giay`;
(3) bản in cuối nêu tổng thời gian và đột biến chậm nhất, xếp từ chậm tới nhanh. Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT / "tools") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "tools"))

import kiem_dot_bien_dinh_ky as KDB  # noqa: E402

MA_NGUON = "def chan(x):\n    if x > 10:\n        return True\n    return False\n"
TEST_TOT = "from tools.mod import chan\n\ndef test_chan():\n    assert chan(11) and not chan(3)\n"


def _repo(tmp: Path, dot_bien: list) -> Path:
    (tmp / "tools").mkdir(parents=True)
    (tmp / "tests").mkdir()
    (tmp / "config").mkdir()
    (tmp / "tools" / "__init__.py").write_text("", encoding="utf-8", newline="\n")
    (tmp / "tools" / "mod.py").write_text(MA_NGUON, encoding="utf-8", newline="\n")
    (tmp / "tests" / "test_mod.py").write_text(TEST_TOT, encoding="utf-8", newline="\n")
    (tmp / "config" / "dot_bien_dinh_ky.json").write_text(json.dumps({"dot_bien": dot_bien}),
                                                            encoding="utf-8", newline="\n")
    return tmp


def _db(ma: str, cu: str, moi: str) -> dict:
    return {"ma": ma, "tep": "tools/mod.py", "cu": cu, "moi": moi, "test": "tests/test_mod.py"}


def test_tien_do_ra_stderr_va_thoi_gian_tung_dot_bien(tmp_path, capsys):
    goc = _repo(tmp_path, [_db("M1", "    if x > 10:", "    if False:"),
                           _db("M2", "        return True", "        return False")])
    ket = KDB.chay(goc)
    ra = capsys.readouterr()
    assert "[1/2] ✅ M1 " in ra.err and "[2/2] ✅ M2 " in ra.err
    assert "[1/2]" not in ra.out
    assert all(isinstance(x["giay"], float) and x["giay"] > 0 for x in ket["ket_qua"])
    assert set(ket["nen_giay"]) == {"tests/test_mod.py"} and ket["nen_giay"]["tests/test_mod.py"] > 0
    assert ket["tong_giay"] >= max(x["giay"] for x in ket["ket_qua"])


def test_dong_tien_do_danh_dau_song_sot(tmp_path, capsys):
    goc = _repo(tmp_path, [_db("M3", "    if x > 10:", "    if x > 10.5:")])
    KDB.chay(goc)
    assert "[1/1] ❌ M3 " in capsys.readouterr().err


def test_tom_tat_xep_cham_nhat_truoc():
    ket = {"tong_giay": 9.0, "nen_giay": {"t": 1.5},
           "ket_qua": [{"ma": "A", "giay": 1.0}, {"ma": "B", "giay": 3.0}, {"ma": "C", "giay": 2.0}]}
    dong = KDB.tom_tat_thoi_gian(ket, so_cham=2)
    assert dong.startswith("Thời gian: tổng 9.0 s · nền 1.5 s · 3 đột biến")
    assert dong.endswith("chậm nhất: B 3.0 s, C 2.0 s")


def test_ban_in_cuoi_co_dong_thoi_gian(tmp_path, capsys):
    goc = _repo(tmp_path, [_db("M4", "    if x > 10:", "    if False:")])
    ma = KDB.main(["--goc", str(goc), "--tai-cho"])
    ra = capsys.readouterr().out
    assert ma == 0
    assert "Thời gian: tổng " in ra and "chậm nhất: M4 " in ra
    assert "(pytest mã 1, " in ra
