# -*- coding: utf-8 -*-
"""Kiểm đột biến: KHÔNG CÓ GÌ ĐỂ ĐO ⇒ ⚪ mã 2, không bao giờ «mọi đột biến bị bắt» (07/12/2026). Repo tạm, ngoại tuyến.

Lỗi gốc (đo 06/12/2026): `kiem_dot_bien_dinh_ky.py --chi LANE-SQLITE-MOC,…` khi mục mới của sổ CHƯA COMMIT — lượt mặc
định đo bản HEAD, nơi các mã đó chưa có ⇒ bị lọc im lặng ⇒ «KIỂM ĐỘT BIẾN ĐỊNH KỲ — 0 đột biến», «KẾT: mọi đột biến bị
bắt», mã 0. Cùng họ: `--chi LANE-` (tiền tố) cũng ra 0 đột biến mà xanh.

Chốt: (1) mọi mã `--chi` vắng ⇒ liệt kê mã vắng, không chạy pytest, mã 2; (2) một phần mã vắng ⇒ vẫn đo mã có, nhưng mã
2; (3) đỏ (1) thắng ⚪ (2); (4) 0 đột biến đã chạy ⇒ mã 2 kể cả khi không có mã vắng; (5) có đột biến thật ⇒ hành vi cũ
(mã 0); (6) qua `main()`: mã chỉ có trong sổ chưa commit ⇒ in «CHƯA COMMIT», tiền tố ⇒ gợi ý mã đầy đủ, không bao giờ
in «mọi đột biến bị bắt». Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT / "tools") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "tools"))

import kiem_dot_bien_dinh_ky as KDB  # noqa: E402

MA_NGUON = "def chan(x):\n    if x > 10:\n        return True\n    return False\n"
TEST_TOT = "from tools.mod import chan\n\ndef test_chan():\n    assert chan(11) and not chan(3)\n"


def _db(ma: str, cu: str = "    if x > 10:", moi: str = "    if False:") -> dict:
    return {"ma": ma, "tep": "tools/mod.py", "cu": cu, "moi": moi, "test": "tests/test_mod.py"}


def _ghi_so(goc: Path, dot_bien: list) -> None:
    (goc / "config" / "dot_bien_dinh_ky.json").write_text(json.dumps({"dot_bien": dot_bien}),
                                                          encoding="utf-8", newline="\n")


def _repo(tmp: Path, dot_bien: list) -> Path:
    for d in ("tools", "tests", "config"):
        (tmp / d).mkdir(parents=True)
    (tmp / "tools" / "__init__.py").write_text("", encoding="utf-8", newline="\n")
    (tmp / "tools" / "mod.py").write_text(MA_NGUON, encoding="utf-8", newline="\n")
    (tmp / "tests" / "test_mod.py").write_text(TEST_TOT, encoding="utf-8", newline="\n")
    _ghi_so(tmp, dot_bien)
    return tmp


def _git_commit(goc: Path) -> None:
    for lenh in (["init", "-q", "-b", "main"], ["config", "user.email", "t@t.invalid"], ["config", "user.name", "t"],
                 ["config", "core.hooksPath", "/dev/null"], ["add", "-A"], ["commit", "-q", "-m", "khoi tao"]):
        subprocess.run(["git", "-C", str(goc), *lenh], check=True, capture_output=True)


def test_moi_ma_chi_vang_thi_chua_do_duoc_ma_2_va_khong_chay_pytest(tmp_path, monkeypatch):
    goc = _repo(tmp_path, [_db("M1")])
    goi = []
    monkeypatch.setattr(KDB, "chay_test", lambda g, t: goi.append(t) or 0)
    ket = KDB.chay(goc, ["KHONG-CO", "KHONG-CO-2"])
    assert ket["so_dot_bien"] == 0 and ket["ma_vang"] == ["KHONG-CO", "KHONG-CO-2"]
    assert ket["ket_qua"] == [] and goi == [], "không có gì để đo thì không chạy lượt nền"
    assert KDB.ma_thoat(ket) == 2


def test_mot_phan_ma_vang_van_do_ma_co_nhung_ma_2(tmp_path):
    goc = _repo(tmp_path, [_db("M1")])
    ket = KDB.chay(goc, ["M1", "KHONG-CO"])
    assert [x["ma"] for x in ket["ket_qua"]] == ["M1"] and ket["ket_qua"][0]["ket_qua"] == "bat_duoc"
    assert ket["ma_vang"] == ["KHONG-CO"]
    assert KDB.ma_thoat(ket) == 2, "đo thiếu mã yêu cầu ≠ «mọi đột biến bị bắt»"


def test_do_thang_chua_do_duoc(tmp_path):
    # đột biến tương đương (11 vẫn > 10.5) ⇒ sống sót; cùng lúc có mã vắng ⇒ đỏ (1) thắng ⚪ (2)
    goc = _repo(tmp_path, [_db("M2", moi="    if x > 10.5:")])
    ket = KDB.chay(goc, ["M2", "KHONG-CO"])
    assert ket["ket_qua"][0]["ket_qua"] == "song_sot" and KDB.ma_thoat(ket) == 1


def test_khong_dot_bien_nao_da_chay_thi_ma_2_ke_ca_khong_co_ma_vang():
    ket = {"so_dot_bien": 0, "ma_vang": [], "loi_so": [], "nen_do": [], "ket_qua": []}
    assert KDB.ma_thoat(ket) == 2


def test_co_dot_bien_that_thi_hanh_vi_cu_khong_doi(tmp_path):
    goc = _repo(tmp_path, [_db("M1")])
    for chi in (None, ["M1"], ["M1", "M1"]):
        ket = KDB.chay(goc, chi)
        assert ket["ma_vang"] == [] and [x["ket_qua"] for x in ket["ket_qua"]] == ["bat_duoc"]
        assert KDB.ma_thoat(ket) == 0


def test_main_ma_chua_commit_bao_chua_do_duoc_va_goi_y_commit(tmp_path, monkeypatch, capsys):
    """Đúng ca 06/12: mục mới chỉ có trong sổ ở thư mục làm việc, lượt mặc định đo HEAD."""
    goc = _repo(tmp_path / "r", [_db("M1")])
    _git_commit(goc)
    _ghi_so(goc, [_db("M1"), _db("LANE-MOI")])   # thêm mục mới, CHƯA commit
    goc_tao = KDB.tao_ban_sao
    monkeypatch.setattr(KDB, "tao_ban_sao", lambda g: goc_tao(g, tmp_path / "wt"))
    ma = KDB.main(["--chi", "LANE-MOI", "--goc", str(goc)])
    ra = capsys.readouterr().out
    assert ma == 2
    assert "CHƯA ĐO ĐƯỢC" in ra and "LANE-MOI" in ra and "CHƯA COMMIT" in ra
    assert "mọi đột biến bị bắt" not in ra
    assert not any((tmp_path / "wt").glob("dot-bien-*")), "worktree tạm phải được xoá"


def test_main_tien_to_goi_y_ma_day_du_ca_hai_che_do(tmp_path, monkeypatch, capsys):
    """Đường MẶC ĐỊNH (worktree tạm bị xoá trước khi in) lẫn --tai-cho đều phải in gợi ý mã đầy đủ."""
    goc = _repo(tmp_path / "r", [_db("LANE-A"), _db("LANE-B"), _db("KHAC")])
    _git_commit(goc)
    goc_tao = KDB.tao_ban_sao
    monkeypatch.setattr(KDB, "tao_ban_sao", lambda g: goc_tao(g, tmp_path / "wt"))
    for them in ([], ["--tai-cho"]):
        ma = KDB.main(["--chi", "LANE-", "--goc", str(goc), *them])
        ra = capsys.readouterr().out
        assert ma == 2 and "MÃ ĐẦY ĐỦ" in ra and "LANE-A, LANE-B" in ra and "KHAC" not in ra, (them, ra)


def test_main_json_mang_ma_vang(tmp_path, capsys):
    goc = _repo(tmp_path, [_db("M1")])
    ma = KDB.main(["--chi", "KHONG-CO", "--goc", str(goc), "--tai-cho", "--json"])
    du = json.loads(capsys.readouterr().out)
    assert ma == 2 and du["ma_vang"] == ["KHONG-CO"] and du["so_dot_bien"] == 0 and "goi_y_tien_to" in du
