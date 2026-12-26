"""Mọi lệnh hệ in ra phải chạy được (26/12/2026). Ngoại tuyến, không công cụ nào được chạy quá bước đọc tham số.

Hai lỗi thật là lý do của phép thử này: danh sách việc của cả hai đề tài thật in lệnh xem CAPA bằng cờ không có; ba nơi
in lệnh khoá dữ liệu (cổng G5) còn cờ `--approved-by` đã bỏ và thiếu sáu cờ xác nhận.
"""

from __future__ import annotations

import argparse
import json
import shlex
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import capa  # noqa: E402
import kiem_lenh_in_ra as L  # noqa: E402
import lock_analysis_dataset as LAD  # noqa: E402

# Công cụ có thật nhưng không dùng argparse nên không có bộ đọc tham số để đối chiếu.
KHONG_ARGPARSE = {"gate_contract.py", "goi_y_thiet_ke.py", "thu_dau_cuoi_cong_nghien_cuu.py"}


def test_moi_lenh_he_in_ra_dung_cu_phap():
    r = subprocess.run([sys.executable, "-B", str(ROOT / "tools" / "kiem_lenh_in_ra.py"), "--json"], cwd=ROOT,
                       capture_output=True, text=True, encoding="utf-8", timeout=600)
    assert r.returncode in (0, 1), r.stderr[-800:]
    kq = json.loads(r.stdout)
    assert not kq["loi"], "lệnh in ra sai cú pháp:\n" + "\n".join(
        f"{x['noi']}: tools/{x['cong_cu']}{x['duoi'][:80]} — {x['loi']}" for x in kq["loi"])
    assert kq["so_cong_cu"] > 150 and kq["so_lenh"] > 1000, "đọc được quá ít — phép kiểm có thể đang mù"
    assert set(kq["chua_do_duoc"]) <= KHONG_ARGPARSE, kq["chua_do_duoc"]


def _bo() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser()
    ap.add_argument("--goc")
    con = ap.add_subparsers(dest="lenh")
    xem = con.add_parser("xem")
    xem.add_argument("ma")
    xem.add_argument("--study")
    mau = con.add_parser("mau").add_subparsers(dest="kieu")
    mau.add_parser("capa").add_argument("--study")
    return ap


@pytest.mark.parametrize("duoi, mong", [
    (" xem CAPA-1 --study <mã>", []),
    (" xem CAPA-1 --stu {x}", []),                       # argparse nhận cờ viết tắt
    (" --goc . xem CAPA-1", []),
    (" mau capa --study x", []),
    (" xem CAPA-1 --study x → rồi chạy --khong-co", []),  # chữ sau câu lệnh không phải tham số
    (" xem --ma CAPA-1", ["không có cờ --ma"]),
    (" xem CAPA-1 --goc .", ["không có cờ --goc"]),       # cờ của lệnh mẹ đứng sau lệnh con thì argparse từ chối
    (" kiem --study x", ["không có lệnh con «kiem»"]),
    (" mau vd --study x", ["không có lệnh con «vd»"]),
])
def test_doi_chieu_voi_bo_doc_tham_so_that(duoi, mong):
    assert L.soi(_bo(), duoi) == mong


def test_doc_ca_cau_lenh_ghep_tu_nhieu_chuoi(tmp_path):
    (tmp_path / "tools").mkdir()
    (tmp_path / "tools" / "a.py").write_text(
        'st = "x"\nprint(f"chạy `python3 tools/b.py xem --study {st} "\n      "--ma CAPA-1`, xong")\n',
        encoding="utf-8", newline="\n")
    lenh = L.lenh_trong_kho(tmp_path)
    assert [(x["cong_cu"], x["duoi"]) for x in lenh] == [("b.py", " xem --study {x} --ma CAPA-1")]


def test_khong_chay_viec_cua_cong_cu(tmp_path):
    dau = tmp_path / "da_chay.txt"
    cc = tmp_path / "cc.py"
    cc.write_text("import argparse, pathlib\n\n\ndef main():\n    ap = argparse.ArgumentParser()\n"
                  "    ap.add_argument('--study')\n    ap.parse_args()\n"
                  f"    pathlib.Path({str(dau)!r}).write_text('x')\n\n\nif __name__ == '__main__':\n    main()\n",
                  encoding="utf-8", newline="\n")
    truoc = (argparse.ArgumentParser.parse_args, subprocess.Popen.__init__, sys.argv)
    bo = L.bo_doc_tham_so(cc)
    assert bo is not None and "--study" in bo._option_string_actions
    assert not dau.exists(), "phép kiểm đã chạy việc của công cụ"
    assert (argparse.ArgumentParser.parse_args, subprocess.Popen.__init__, sys.argv) == truoc


def test_cong_cu_khong_co_tham_so_thi_khong_duoc_chay(tmp_path):
    """Chạy nó là làm việc thật: bản nháp của phép kiểm đã lỡ sinh lại ba trang của repo gốc theo đường này."""
    cc = tmp_path / "tron.py"
    cc.write_text("import sys\nsys.da_chay_cong_cu_tron = True\n", encoding="utf-8", newline="\n")
    assert L.bo_doc_tham_so(cc) is None
    assert not hasattr(sys, "da_chay_cong_cu_tron"), "công cụ không có tham số vẫn bị chạy"


def test_thu_vien_tempfile_van_dung_duoc_va_khong_de_lai_tep(tmp_path, monkeypatch):
    """Chặn cả việc xoá thì `tempfile` để lại tệp thử ở mọi thư mục nó dò (đã gặp: 20 tệp rác ở gốc repo)."""
    cc = tmp_path / "tam.py"
    cc.write_text("import argparse, tempfile\ntempfile.tempdir = None\ntempfile.gettempdir()\n"
                  "argparse.ArgumentParser().parse_args()\n", encoding="utf-8", newline="\n")
    noi = tmp_path / "noi_tam"
    noi.mkdir()
    monkeypatch.setenv("TMPDIR", str(noi))
    monkeypatch.setattr("tempfile.tempdir", None)
    assert L.bo_doc_tham_so(cc) is not None
    assert list(noi.iterdir()) == []


@pytest.mark.parametrize("viec", ["pathlib.Path({dau!r}).write_text('x')", "open({dau!r}, 'a').write('x')",
                                  "subprocess.run([sys.executable, '-c', 'open(' + repr({dau!r}) + ',\"w\")'])"])
def test_viec_lam_truoc_khi_doc_tham_so_cung_bi_chan(tmp_path, viec):
    dau = str(tmp_path / "da_ghi.txt")
    cc = tmp_path / "som.py"
    cc.write_text("import argparse, pathlib, subprocess, sys\n" + viec.format(dau=dau)
                  + "\nargparse.ArgumentParser().parse_args()\n", encoding="utf-8", newline="\n")
    L.bo_doc_tham_so(cc)
    assert not Path(dau).exists()


def test_lenh_khoa_du_lieu_mau_doc_duoc_bang_chinh_cong_cu():
    lenh = LAD.lenh_mau("ma-de-tai")
    a = LAD._bo_doc_tham_so().parse_args(shlex.split(lenh)[2:])
    assert a.study == "ma-de-tai"
    xac_nhan = {k: v for k, v in vars(a).items() if k.startswith("confirm_")}
    assert len(xac_nhan) == 10 and all(xac_nhan.values()), xac_nhan


@pytest.mark.parametrize("tham_so", [["xem", "CAPA-1", "--he-thong"], ["xem", "--he-thong", "--ma", "CAPA-1"]])
def test_xem_capa_nhan_ca_hai_cach_viet(monkeypatch, tham_so):
    da_xem = []
    monkeypatch.setattr(capa, "doc_capa", lambda _thu_muc, ma: da_xem.append(ma) or {})
    monkeypatch.setattr(capa, "bao_cao_md", lambda _capa: "")
    capa.main(tham_so)
    assert da_xem == ["CAPA-1"]
