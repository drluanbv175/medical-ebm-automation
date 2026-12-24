"""Mỗi lúc một lượt SPSS (24/12/2026).

Sự cố thật: bốn nhóm phép thử chạy song song, kiểm chéo chuỗi thời gian báo LỆCH vì SPSS trả hệ số không phải của tệp đã
đưa vào; đo lại 4 tiến trình cùng lúc thì 1/20 lượt SPSS hỏng ngay khi khởi động (errLevel 99103); chạy từng lượt thì
khớp mọi lần. Khoá: `mot_luot_spss` giữ một khoá chung của người dùng trên máy quanh `chay_spss`; lõi SPSS còn sót sau
lượt chạy bị dừng hẳn.
"""
from __future__ import annotations

import ast
import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import cau_noi_spss as C  # noqa: E402


@pytest.fixture()
def khoa_rieng(tmp_path, monkeypatch):
    """Khoá riêng của phép thử — không chờ lượt SPSS thật của người khác trên máy."""
    p = tmp_path / "luot.khoa"
    monkeypatch.setattr(C, "tep_khoa_luot_spss", lambda: p)
    monkeypatch.setenv("EBM_SPSS_PYTHON", sys.executable)  # trình thông dịch này đóng vai Python của SPSS
    return p


def test_luot_thu_hai_phai_cho_luot_dau_xong(khoa_rieng):
    with C.mot_luot_spss() as dau:
        assert dau is True
        t0 = time.monotonic()
        with C.mot_luot_spss(cho_toi_da=0.5) as sau:
            assert sau is False
        assert time.monotonic() - t0 >= 0.45
    with C.mot_luot_spss(cho_toi_da=0.5) as lai:
        assert lai is True


def test_tien_trinh_khac_cung_bi_chan_va_khoa_tu_nha_khi_no_sap(khoa_rieng):
    ma = ("import sys, time, pathlib; sys.path.insert(0, sys.argv[1]); import cau_noi_spss as C\n"
          "C.tep_khoa_luot_spss = lambda: pathlib.Path(sys.argv[2])\n"
          "with C.mot_luot_spss() as d:\n    print('GIU' if d else 'KHONG', flush=True); time.sleep(60)\n")
    p = subprocess.Popen([sys.executable, "-c", ma, str(ROOT / "tools"), str(khoa_rieng)], stdout=subprocess.PIPE,
                         text=True)
    try:
        assert p.stdout.readline().strip() == "GIU"
        with C.mot_luot_spss(cho_toi_da=0.4) as d:
            assert d is False
    finally:
        p.kill()
        p.wait(timeout=10)
        p.stdout.close()
    with C.mot_luot_spss(cho_toi_da=5) as d:
        assert d is True


def test_chay_spss_giu_khoa_suot_luot_chay(khoa_rieng, tmp_path, monkeypatch):
    thay = []

    def chay_gia(lenh, *, thu_muc, thoi_han, nhan):
        with C.mot_luot_spss(cho_toi_da=0.0) as d:
            thay.append(d)
        return 0, "xong", ""

    monkeypatch.setattr(C, "_chay_lenh", chay_gia)
    assert C.chay_spss(Path(sys.executable), ["--kiem", "x"], thu_muc=tmp_path) == (0, "xong", "")
    assert thay == [False]


def test_cho_qua_han_thi_bao_loi_va_khong_chay(khoa_rieng, tmp_path, monkeypatch):
    that = C.mot_luot_spss
    monkeypatch.setattr(C, "mot_luot_spss", lambda: that(cho_toi_da=0.2))
    monkeypatch.setattr(C, "_chay_lenh", lambda *a, **k: pytest.fail("không được chạy khi chưa tới lượt"))
    with that():
        ma, out, err = C.chay_spss(Path(sys.executable), [], thu_muc=tmp_path)
    assert ma == 1 and out == "" and "chưa tới lượt" in err


def test_ban_dong_vai_khong_phai_spss_thi_khong_xep_hang(khoa_rieng, tmp_path, monkeypatch):
    """Phép thử thay SPSS bằng một tệp giả từng chờ khoá của lượt SPSS thật đang chạy rồi báo đỏ vì quá giờ."""
    monkeypatch.setenv("EBM_SPSS_PYTHON", str(tmp_path / "khong-co"))
    monkeypatch.setattr(C, "_chay_lenh", lambda lenh, **k: (0, lenh[1], ""))
    that = C.mot_luot_spss
    monkeypatch.setattr(C, "mot_luot_spss", lambda: that(cho_toi_da=0.2))  # xếp hàng nhầm thì đỏ ngay, không treo
    with that() as dau:
        assert dau is True
        assert C.chay_spss(Path(sys.executable), [], thu_muc=tmp_path) == (0, "-I", "")


def _goi_spss_ngoai_cua(nguon: str) -> list[int]:
    """Dòng gọi `subprocess.*` có dùng `tim_spss()` hoặc tên biến gán từ nó — SPSS chạy ngoài khoá từng lượt."""
    cay = ast.parse(nguon)

    def co_tim(nut: ast.AST) -> bool:
        return any(isinstance(x, ast.Call) and getattr(x.func, "attr", getattr(x.func, "id", "")) == "tim_spss"
                   for x in ast.walk(nut))

    ten = {t.id for x in ast.walk(cay) if isinstance(x, ast.Assign) and co_tim(x.value)
           for t in x.targets if isinstance(t, ast.Name)}
    return [x.lineno for x in ast.walk(cay) if isinstance(x, ast.Call) and isinstance(x.func, ast.Attribute)
            and getattr(x.func.value, "id", "") == "subprocess"
            and (co_tim(x) or ten & {n.id for n in ast.walk(x) if isinstance(n, ast.Name)})]


def test_khong_cong_cu_nao_goi_spss_ngoai_khoa():
    """24/12/2026: bộ giả lập ghi tệp .sav bằng một lệnh `subprocess` riêng nên chạy chồng lên lượt đang giữ khoá."""
    xau = "py = S.tim_spss()\nsubprocess.run([str(py), 'x'])\nsubprocess.run([str(S.tim_spss())])\n"
    assert _goi_spss_ngoai_cua(xau) == [2, 3]
    sai = {p.name: d for p in sorted((ROOT / "tools").glob("*.py"))
           if "tim_spss" in (chu := p.read_text(encoding="utf-8")) and (d := _goi_spss_ngoai_cua(chu))}
    assert sai == {}


@pytest.mark.skipif(os.name == "nt", reason="Windows dùng thư mục tạm của người dùng")
def test_khoa_chung_khong_theo_tmpdir_cua_tung_phien(tmp_path, monkeypatch):
    a = C.tep_khoa_luot_spss()
    monkeypatch.setenv("TMPDIR", str(tmp_path))
    assert C.tep_khoa_luot_spss() == a and a.parent == Path("/tmp")


@pytest.mark.skipif(os.name == "nt", reason="nhóm tiến trình POSIX")
def test_loi_con_sot_bo_qua_sigterm_van_bi_dung(tmp_path):
    con = tmp_path / "con.txt"
    ma = ("import subprocess, sys, time, pathlib\n"
          "m = 'import signal, time, sys; signal.signal(signal.SIGTERM, signal.SIG_IGN); print(1, flush=True); "
          "time.sleep(60)'\n"
          "p = subprocess.Popen([sys.executable, '-c', m], stdout=subprocess.PIPE)\n"
          "p.stdout.readline()\n"
          "pathlib.Path(sys.argv[1]).write_text(str(p.pid), encoding='utf-8', newline='\\n')\n")
    p = subprocess.Popen([sys.executable, "-c", ma, str(con)], start_new_session=True)
    p.wait(timeout=30)
    pid = int(con.read_text(encoding="utf-8"))
    os.kill(pid, 0)  # con còn sống khi trình nền đã thoát
    C._don_con_sot(p, cho_giay=0.3)
    han = time.monotonic() + 5
    while time.monotonic() < han:
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return
        time.sleep(0.05)
    os.kill(pid, 9)
    pytest.fail("lõi còn sót vẫn sống sau _don_con_sot")
