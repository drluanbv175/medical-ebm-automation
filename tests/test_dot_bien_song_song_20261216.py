# -*- coding: utf-8 -*-
"""Kiểm đột biến SONG SONG — `tools/kiem_dot_bien_dinh_ky.py --song-song N` (16/12/2026). Repo tạm, ngoại tuyến.

Vì sao: đo 13–16/12/2026 (299 lượt CI), tài khoản GitHub có trần 20 job đồng thời và chạm trần ~60% thời gian hoạt
động; workflow `dot-bien-dinh-ky` chiếm 31% phút-runner mà mỗi job chỉ chạy một pytest một lúc trên máy 4 nhân.
Chạy song song trong job chỉ được phép nếu KẾT QUẢ y hệt chạy tuần tự. Chốt:
  1. Chia luồng theo TỆP TEST, hợp các nhóm = đúng tập đột biến, rời nhau; lệch ⇒ ValueError (không chạy thiếu/trùng).
  2. Mỗi nhóm chạy trên MỘT cây riêng, thư mục tạm (TMPDIR/TMP/TEMP) riêng — đột biến không lọt sang luồng khác.
  3. Kết quả song song = tuần tự (cùng mã, cùng bắt/sống sót, cùng thứ tự sổ, cùng mã thoát), kể cả nền đỏ.
  4. CLI `--tai-cho --song-song N` chép cây rồi dọn sạch; `--song-song 0` ⇒ mã 2.
  5. Workflow `dot-bien-dinh-ky` chạy 4 luồng mỗi mảnh, vẫn đủ 6 mảnh, và huỷ lượt cũ của CÙNG PR khi có commit mới.
Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT / "tools") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "tools"))

import chia_manh_dot_bien as CM  # noqa: E402
import kiem_dot_bien_dinh_ky as KDB  # noqa: E402

# bốn hàm, bốn tệp test — mỗi tệp test bắt đúng đột biến của hàm mình
MA_NGUON = ("def a(x):\n    return x + 1\n\n\ndef b(x):\n    return x * 2\n\n\n"
            "def c(x):\n    return x - 1\n\n\ndef d(x):\n    return x > 0\n")
TEST = {
    "a": "from tools.mod import a\n\ndef test_a():\n    assert a(1) == 2\n",
    "b": "from tools.mod import b\n\ndef test_b():\n    assert b(3) == 6\n",
    "c": "from tools.mod import c\n\ndef test_c():\n    assert c(5) == 4\n",
    # d chỉ thử một giá trị dương ⇒ đột biến «x >= 0» SỐNG SÓT (để so mã thoát 1 giữa hai cách chạy)
    "d": "from tools.mod import d\n\ndef test_d():\n    assert d(5)\n",
}
SO = [
    {"ma": "A1", "tep": "tools/mod.py", "cu": "return x + 1", "moi": "return x + 2", "test": "tests/test_a.py"},
    {"ma": "B1", "tep": "tools/mod.py", "cu": "return x * 2", "moi": "return x * 3", "test": "tests/test_b.py"},
    {"ma": "A2", "tep": "tools/mod.py", "cu": "def a(x):", "moi": "def a(x, y=1):\n    x = x + y\n",
     "test": "tests/test_a.py"},
    {"ma": "C1", "tep": "tools/mod.py", "cu": "return x - 1", "moi": "return x - 2", "test": "tests/test_c.py"},
    {"ma": "D1", "tep": "tools/mod.py", "cu": "return x > 0", "moi": "return x >= 0", "test": "tests/test_d.py"},
]


def _repo(tmp: Path, so: list = SO, test: dict = TEST) -> Path:
    for d in ("tools", "tests", "config"):
        (tmp / d).mkdir(parents=True, exist_ok=True)
    (tmp / "tools" / "__init__.py").write_text("", encoding="utf-8", newline="\n")
    (tmp / "tools" / "mod.py").write_text(MA_NGUON, encoding="utf-8", newline="\n")
    for k, v in test.items():
        (tmp / "tests" / f"test_{k}.py").write_text(v, encoding="utf-8", newline="\n")
    (tmp / "config" / "dot_bien_dinh_ky.json").write_text(json.dumps({"dot_bien": so}), encoding="utf-8",
                                                            newline="\n")
    return tmp


def _cay(goc: Path, tmp: Path, n: int) -> list:
    """`n` cây giống hệt `goc` (phần tử đầu là chính `goc`)."""
    ra = [goc]
    for i in range(1, n):
        dich = tmp / f"cay{i}"
        shutil.copytree(goc, dich)
        ra.append(dich)
    return ra


def _tom(ket: dict) -> list:
    return [(x["ma"], x["ket_qua"]) for x in ket["ket_qua"]]


# ── 1. chia luồng ──────────────────────────────────────────────────────────────────────────────────────────────────
def test_chia_luong_so_that_phu_kin_roi_nhau_mot_tep_test_mot_nhom():
    ds = KDB.doc_so(REPO_ROOT)
    nhom = KDB.chia_luong(REPO_ROOT, ds, 4)
    assert len(nhom) == 4 and all(nhom)
    ma = [m["ma"] for n in nhom for m in n]
    assert len(ma) == len(set(ma)) == len(ds) and set(ma) == {m["ma"] for m in ds}
    test_cua_nhom = [{m["test"] for m in n} for n in nhom]
    for i, a in enumerate(test_cua_nhom):
        for b in test_cua_nhom[i + 1:]:
            assert not (a & b), "một tệp test nằm ở hai luồng ⇒ lượt nền chạy hai lần trên hai cây"


def test_chia_luong_it_tep_test_hon_so_luong_thi_bo_nhom_rong(tmp_path):
    ds = KDB.doc_so(_repo(tmp_path))
    nhom = KDB.chia_luong(tmp_path, ds, 8)
    assert len(nhom) == 4 and all(nhom)   # 4 tệp test ⇒ 4 nhóm, không nhóm rỗng
    with pytest.raises(ValueError):
        KDB.chia_luong(tmp_path, ds, 0)


def test_chia_luong_lech_thi_tu_choi(tmp_path, monkeypatch):
    ds = KDB.doc_so(_repo(tmp_path))
    that = CM.chia
    monkeypatch.setattr(CM, "chia", lambda d, n, t=None: [x[:-1] if len(x) > 1 else x for x in that(d, n, t)])
    with pytest.raises(ValueError, match="chia luồng lệch"):
        KDB.chia_luong(tmp_path, ds, 2)
    monkeypatch.setattr(CM, "chia", lambda d, n, t=None: [[m["ma"] for m in d], [d[0]["ma"]]])
    with pytest.raises(ValueError, match="chia luồng lệch"):
        KDB.chia_luong(tmp_path, ds, 2)


def test_moi_truong_luong_rieng_thu_muc_tam(tmp_path):
    env = KDB.moi_truong_luong(tmp_path)
    assert env["TMPDIR"] == env["TMP"] == env["TEMP"] == str(tmp_path)
    assert env.get("PATH") == os.environ.get("PATH")


# ── 2. mỗi nhóm một cây, một thư mục tạm ──────────────────────────────────────────────────────────────────────────
def test_moi_nhom_mot_cay_rieng_va_thu_muc_tam_rieng(tmp_path, monkeypatch):
    goc = _repo(tmp_path / "goc")
    cay = _cay(goc, tmp_path, 3)
    ghi = []

    def gia(noi, test, env=None):
        """Thay pytest: đỏ khi tệp mod.py của CHÍNH cây này đã bị đột biến; ghi cây + thư mục tạm của lượt."""
        da_dot_bien = (Path(noi) / "tools" / "mod.py").read_text(encoding="utf-8") != MA_NGUON
        ghi.append((Path(noi), test, (env or {}).get("TMPDIR"), da_dot_bien))
        return 1 if da_dot_bien else 0

    monkeypatch.setattr(KDB, "chay_test", gia)
    ket = KDB.chay(goc, None, cay)
    assert ket["so_luong"] == 3 and _tom(ket) == [(m["ma"], "bat_duoc") for m in SO]
    cay_cua_test = {}
    for noi, test, tam, _d in ghi:
        cay_cua_test.setdefault(test, set()).add(noi)
        assert tam and tam != os.environ.get("TMPDIR"), "luồng phải có thư mục tạm riêng"
    assert all(len(v) == 1 for v in cay_cua_test.values()), "một tệp test chạy trên nhiều cây"
    cay_dung = {noi for noi, *_ in ghi}
    assert len(cay_dung) == 3, f"3 luồng phải dùng 3 cây khác nhau, thấy {len(cay_dung)}"
    tam_theo_cay = {}
    for noi, _t, tam, _d in ghi:
        tam_theo_cay.setdefault(noi, set()).add(tam)
    assert all(len(v) == 1 for v in tam_theo_cay.values())
    assert len({next(iter(v)) for v in tam_theo_cay.values()}) == 3, "hai luồng dùng chung thư mục tạm"
    for c in cay:   # mọi cây phục hồi nguyên byte
        assert (c / "tools" / "mod.py").read_text(encoding="utf-8") == MA_NGUON


# ── 3. song song = tuần tự (pytest thật) ──────────────────────────────────────────────────────────────────────────
def test_ket_qua_song_song_y_het_tuan_tu(tmp_path):
    goc = _repo(tmp_path / "goc")
    tuan_tu = KDB.chay(goc)
    song_song = KDB.chay(goc, None, _cay(goc, tmp_path, 4))
    assert _tom(tuan_tu) == [("A1", "bat_duoc"), ("B1", "bat_duoc"), ("A2", "bat_duoc"), ("C1", "bat_duoc"),
                             ("D1", "song_sot")]
    assert _tom(song_song) == _tom(tuan_tu), "song song phải cho đúng kết quả và thứ tự sổ như tuần tự"
    assert KDB.ma_thoat(song_song) == KDB.ma_thoat(tuan_tu) == 1
    assert set(song_song["nen_giay"]) == set(tuan_tu["nen_giay"]) and not song_song["nen_do"]
    assert (goc / "tools" / "mod.py").read_text(encoding="utf-8") == MA_NGUON


def test_nen_do_o_mot_luong_van_ma_1(tmp_path):
    test = dict(TEST, c="from tools.mod import c\n\ndef test_c():\n    assert c(5) == 99\n")
    goc = _repo(tmp_path / "goc", test=test)
    ket = KDB.chay(goc, None, _cay(goc, tmp_path, 4))
    assert ket["nen_do"] == ["tests/test_c.py (mã 1)"] and KDB.ma_thoat(ket) == 1
    assert "C1" not in {x["ma"] for x in ket["ket_qua"]}, "nền đỏ thì không đột biến nào của tệp đó được tính"


# ── 4. CLI ─────────────────────────────────────────────────────────────────────────────────────────────────────────
def test_cli_tai_cho_song_song_chep_cay_roi_don_sach(tmp_path, monkeypatch, capsys):
    so = [m for m in SO if m["ma"] != "D1"]
    goc = _repo(tmp_path / "goc", so=so)
    tam = tmp_path / "tam"
    tam.mkdir()
    monkeypatch.setattr(tempfile, "tempdir", str(tam))
    assert KDB.main(["--goc", str(goc), "--tai-cho", "--song-song", "3", "--json"]) == 0
    ket = json.loads(capsys.readouterr().out)
    assert ket["so_luong"] == 3 and len(ket["ket_qua"]) == 4
    assert list(tam.iterdir()) == [], "bản chép cây/thư mục tạm của luồng phải được dọn"
    assert (goc / "tools" / "mod.py").read_text(encoding="utf-8") == MA_NGUON
    assert KDB.main(["--goc", str(goc), "--tai-cho", "--song-song", "0"]) == 2


def test_chep_cay_luong_giong_het_tung_byte(tmp_path):
    goc = _repo(tmp_path / "goc")
    (goc / ".git").mkdir()
    (goc / ".git" / "HEAD").write_text("ref: refs/heads/x\n", encoding="utf-8", newline="\n")
    (goc / "tools" / "__pycache__").mkdir()
    ban = KDB.chep_cay_luong(goc, 1)
    try:
        tep = sorted(p.relative_to(goc).as_posix() for p in goc.rglob("*") if p.is_file() and "__pycache__" not in
                     p.parts)
        assert sorted(p.relative_to(ban).as_posix() for p in ban.rglob("*") if p.is_file()) == tep
        assert all((ban / t).read_bytes() == (goc / t).read_bytes() for t in tep)
        assert not (ban / "tools" / "__pycache__").exists()
    finally:
        shutil.rmtree(ban.parent, ignore_errors=True)


# ── 5. workflow ────────────────────────────────────────────────────────────────────────────────────────────────────
def _wf() -> str:
    return (REPO_ROOT / ".github" / "workflows" / "dot-bien-dinh-ky.yml").read_text(encoding="utf-8")


def test_workflow_bon_luong_moi_manh_van_du_sau_manh():
    yaml = pytest.importorskip("yaml")
    wf = yaml.safe_load(_wf())
    manh = wf["jobs"]["manh"]
    assert manh["strategy"]["matrix"]["manh"] == list(range(1, 9)), (
        "8 mảnh từ 29/12 (sổ 9582 mã); trước đó 7 mảnh («Duyệt thêm mảnh 7», 21/12), 6 mảnh («A — 6 mảnh», 11/12)")
    lenh = [s["run"] for s in manh["steps"] if "kiem_dot_bien_dinh_ky.py" in str(s.get("run", ""))]
    dong = [d.split("#", 1)[0].strip() for d in lenh[0].splitlines() if d.strip() and not d.strip().startswith("#")]
    assert dong[1] == 'python tools/kiem_dot_bien_dinh_ky.py --tai-cho --chi "$MA" --song-song 4', dong[1]


def test_workflow_huy_luot_cu_cung_pr_khong_huy_luot_dinh_ky():
    d = _wf()
    # 17/12/2026: nhóm mở rộng cho lượt phát lại sau đổi base (theo SỐ PR) — chi tiết ở
    # tests/test_ci_chuoi_xep_chong_20261217.py
    assert "\nconcurrency:\n" in d
    assert ("\n  group: dot-bien-dinh-ky-${{ github.event.pull_request.number || inputs.pr || "
            "format('{0}-{1}', github.ref, github.event_name) }}\n") in d
    assert ("  cancel-in-progress: ${{ github.event_name == 'pull_request' || github.event_name == 'push' || "
            "(github.event_name == 'workflow_dispatch' && inputs.pr != '') }}\n") in d
