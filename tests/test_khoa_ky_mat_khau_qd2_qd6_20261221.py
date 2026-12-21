"""QĐ-2 khoá ký Ed25519 có mật khẩu + QĐ-6 bỏ đường lùi `EBM_ED1_BAT_BUOC=0` ngoài kiểm thử (21/12/2026).

Bác sĩ duyệt nguyên văn nhãn đã chọn: QĐ-2 «Duyệt B — mã hoá bằng mật khẩu (Khuyến nghị)»; QĐ-6 «Duyệt A — từ chối tắt
(Khuyến nghị)» (gói audit/GOI-QUYET-DINH-KHOA-CONG-CON-LAI_20261221.md của repo gốc). Căn cứ đo 21/12: khoá riêng
năm vai nằm cùng tài khoản macOS agent chạy, nạp password=None ⇒ ai chạy lệnh là ký được; biến tắt YC-22 nhận lại
HMAC chung.

Khoá giả sinh trong tmp_path; không đọc, không chạm ~/.ebm-secrets. Ngoài-kiểm-thử được giả lập bằng monkeypatch
`_test_context_active` + `_ed_private_dir` (in-process) và một tiến trình con không mang dấu pytest (QĐ-6)."""
from __future__ import annotations

import ast
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT))

import approve_gate as AG  # noqa: E402
import gate_contract as GC  # noqa: E402
import ma_hoa_khoa_ed25519 as MH  # noqa: E402

from tests import canh_bi_mat_that as CBM  # noqa: E402

ed = pytest.importorskip("cryptography.hazmat.primitives.asymmetric.ed25519")
ser = pytest.importorskip("cryptography.hazmat.primitives.serialization")

MK = b"mat-khau-kiem-thu-qd2"
TS = "2026-12-21T00:00:00+00:00"


@pytest.fixture()
def khoa(tmp_path, monkeypatch):
    d = tmp_path / "keys"
    d.mkdir()
    monkeypatch.setenv("EBM_GATE_KEY_PATH", str(CBM.tao_khoa_gia(d)))
    pub = tmp_path / "pub"
    pub.mkdir()
    monkeypatch.setattr(GC, "_ED_PUBLIC_DIR", pub)
    monkeypatch.setattr(GC, "_nguon_mat_khau_ed", None)
    assert GC._ed_private_dir() == d
    return d, pub


def _tao(d: Path, pub: Path, nhom: str = "IRB", mk: bytes | None = None):
    priv = ed.Ed25519PrivateKey.generate()
    enc = ser.BestAvailableEncryption(mk) if mk else ser.NoEncryption()
    (d / f"gate_ed25519_{nhom}.key").write_bytes(priv.private_bytes(ser.Encoding.PEM, ser.PrivateFormat.PKCS8, enc))
    (pub / f"{nhom}.pub").write_bytes(priv.public_key().public_bytes(ser.Encoding.PEM,
                                                                     ser.PublicFormat.SubjectPublicKeyInfo))
    return priv


def _ngoai_kiem_thu(monkeypatch, d: Path) -> None:
    monkeypatch.setattr(GC, "_test_context_active", lambda: False)
    monkeypatch.setattr(GC, "_ed_private_dir", lambda: d)


def _ky(nhom_vai: str = "IRB"):
    return GC.sign_approval_ed25519("G2", "DE-TAI-THAT-QD2", "a" * 64, TS, reviewer_role=nhom_vai,
                                    reviewer_ref="r", decision="APPROVED")


# ───────────────────────────────────────────────────────────────────────────── QĐ-2: nạp khoá
def test_khoa_tran_ngoai_kiem_thu_bi_tu_choi(khoa, monkeypatch):
    d, pub = khoa
    _tao(d, pub)
    _ngoai_kiem_thu(monkeypatch, d)
    assert GC._load_ed_private("IRB") is None and _ky() is None
    assert "CHƯA mã hoá" in GC.ly_do_khong_nap_khoa_ed("IRB")


def test_khoa_tran_trong_kiem_thu_van_nap(khoa):
    d, pub = khoa
    _tao(d, pub)
    assert _ky().startswith("ed1:role:") and GC.ly_do_khong_nap_khoa_ed("IRB") is None


def test_khoa_ma_hoa_khong_co_nguon_mat_khau_khong_ky(khoa, monkeypatch):
    d, pub = khoa
    _tao(d, pub, mk=MK)
    _ngoai_kiem_thu(monkeypatch, d)
    assert _ky() is None and "có mật khẩu" in GC.ly_do_khong_nap_khoa_ed("IRB")


def test_khoa_ma_hoa_dung_mat_khau_ky_duoc_ngoai_kiem_thu(khoa, monkeypatch):
    d, pub = khoa
    _tao(d, pub, mk=MK)
    _ngoai_kiem_thu(monkeypatch, d)
    GC.dat_nguon_mat_khau_ed(lambda nhom: MK)
    assert _ky().startswith("ed1:role:")


def test_khoa_ma_hoa_sai_mat_khau_khong_ky(khoa, monkeypatch):
    d, pub = khoa
    _tao(d, pub, mk=MK)
    GC.dat_nguon_mat_khau_ed(lambda nhom: b"sai-mat-khau-hoan-toan")
    assert _ky() is None and "không đúng" in GC.ly_do_khong_nap_khoa_ed("IRB")


def test_la_pem_ma_hoa():
    assert GC.la_pem_ma_hoa(b"-----BEGIN ENCRYPTED PRIVATE KEY-----\nabc")  # bimat-mien: tiêu đề PEM giả
    assert not GC.la_pem_ma_hoa(b"-----BEGIN PRIVATE KEY-----\nabc")  # bimat-mien: tiêu đề PEM giả


# ───────────────────────────────────────────────────────────────────────────── QĐ-2: approve_gate hỏi mật khẩu
class _Vao:
    def __init__(self, tty: bool):
        self._tty = tty

    def isatty(self) -> bool:
        return self._tty


def test_hoi_mat_khau_ed_khong_tty_tra_none(monkeypatch):
    monkeypatch.setattr(sys, "stdin", _Vao(False))
    import getpass

    monkeypatch.setattr(getpass, "getpass", lambda *a, **k: pytest.fail("không được hỏi khi không có TTY"))
    assert AG.hoi_mat_khau_ed("IRB") is None


def test_hoi_mat_khau_ed_co_tty(monkeypatch):
    monkeypatch.setattr(sys, "stdin", _Vao(True))
    import getpass

    monkeypatch.setattr(getpass, "getpass", lambda *a, **k: "mk-cua-bac-si")
    assert AG.hoi_mat_khau_ed("IRB") == b"mk-cua-bac-si"


def test_approve_gate_dat_nguon_mat_khau_truoc_khi_ky():
    """Dòng THI HÀNH (AST, không khớp chuỗi bình luận): hàm ký `_ky()` đặt nguồn mật khẩu trước lệnh ký đầu tiên."""
    cay = ast.parse((ROOT / "tools" / "approve_gate.py").read_text(encoding="utf-8"))
    main = next(n for n in cay.body if isinstance(n, ast.FunctionDef) and n.name == "_ky")
    goi = [(n.lineno, ast.unparse(n.func)) for n in ast.walk(main) if isinstance(n, ast.Call)]
    dat = [ln for ln, f in goi if f == "GC.dat_nguon_mat_khau_ed"]
    ky = [ln for ln, f in goi if f == "GC.sign_approval"]
    assert dat and ky and min(dat) < min(ky)
    nguon = [n for n in ast.walk(main) if isinstance(n, ast.Call) and ast.unparse(n.func) == "GC.dat_nguon_mat_khau_ed"]
    assert ast.unparse(nguon[0].args[0]) == "hoi_mat_khau_ed"


# ───────────────────────────────────────────────────────────────────────────── QĐ-2: công cụ mã hoá
def test_ma_hoa_khoa_tran_thanh_khoa_co_mat_khau(khoa):
    d, pub = khoa
    priv = _tao(d, pub)
    assert MH.trang_thai("IRB") == MH.TRAN
    ok, tb = MH.ma_hoa("IRB", MK)
    assert ok, tb
    assert MH.trang_thai("IRB") == MH.MA_HOA
    du = (d / "gate_ed25519_IRB.key").read_bytes()
    lai = ser.load_pem_private_key(du, password=MK)
    assert lai.public_key().public_bytes(ser.Encoding.Raw, ser.PublicFormat.Raw) == \
        priv.public_key().public_bytes(ser.Encoding.Raw, ser.PublicFormat.Raw)
    assert not list(d.glob("*.dang-ma-hoa"))


def test_ma_hoa_tu_choi_khi_lech_khoa_cong(khoa):
    d, pub = khoa
    _tao(d, pub)
    cu = (d / "gate_ed25519_IRB.key").read_bytes()
    khac = ed.Ed25519PrivateKey.generate()
    (pub / "IRB.pub").write_bytes(khac.public_key().public_bytes(ser.Encoding.PEM,
                                                                 ser.PublicFormat.SubjectPublicKeyInfo))
    ok, tb = MH.ma_hoa("IRB", MK)
    assert not ok and "KHÔNG khớp" in tb and (d / "gate_ed25519_IRB.key").read_bytes() == cu


def test_ma_hoa_tu_choi_khi_thieu_khoa_cong(khoa):
    d, pub = khoa
    _tao(d, pub)
    (pub / "IRB.pub").unlink()
    ok, tb = MH.ma_hoa("IRB", MK)
    assert not ok and "thiếu khoá công" in tb


def test_ma_hoa_khoa_da_ma_hoa_khong_doi(khoa):
    d, pub = khoa
    _tao(d, pub, mk=MK)
    cu = (d / "gate_ed25519_IRB.key").read_bytes()
    ok, _ = MH.ma_hoa("IRB", b"mat-khau-khac-12345")
    assert ok and (d / "gate_ed25519_IRB.key").read_bytes() == cu


def test_kiem_bao_ba_trang_thai(khoa):
    d, pub = khoa
    _tao(d, pub, "IRB")
    _tao(d, pub, "PI", mk=MK)
    kq = MH.kiem()
    assert (kq["IRB"], kq["PI"], kq["STATISTICIAN"]) == (MH.TRAN, MH.MA_HOA, MH.VANG)


@pytest.mark.parametrize("tty, vao, mong", [
    (False, ["a" * 12, "a" * 12], None),
    (True, ["a" * 12, "b" * 12], None),
    (True, ["ngan", "ngan"], None),
    (True, ["mat-khau-du-dai", "mat-khau-du-dai"], b"mat-khau-du-dai")])
def test_hoi_mat_khau_moi(monkeypatch, tty, vao, mong):
    monkeypatch.setattr(sys, "stdin", _Vao(tty))
    import getpass

    it = iter(vao)
    monkeypatch.setattr(getpass, "getpass", lambda *a, **k: next(it))
    assert MH.hoi_mat_khau_moi("IRB") == mong


# ───────────────────────────────────────────────────────────────────────────── QĐ-6
def test_ed1_bien_tat_bi_bo_qua_ngoai_kiem_thu(monkeypatch, capsys):
    monkeypatch.setattr(GC, "_test_context_active", lambda: False)
    monkeypatch.setattr(GC, "_DA_CANH_BAO_ED1_TAT", False)
    monkeypatch.setenv(GC.ED1_BAT_BUOC_ENV, "0")
    assert GC.ed1_bat_buoc() is True
    assert "BỎ QUA" in capsys.readouterr().err


def test_ed1_bien_tat_con_hieu_luc_trong_kiem_thu(monkeypatch):
    monkeypatch.setenv(GC.ED1_BAT_BUOC_ENV, "0")
    assert GC.ed1_bat_buoc() is False


def test_ed1_tien_trinh_con_khong_dau_pytest_van_bat_buoc():
    """Tiến trình vận hành thật (không có pytest, không PYTEST_CURRENT_TEST) đặt biến tắt ⇒ luật vẫn BẬT."""
    env = {k: v for k, v in os.environ.items() if k not in ("PYTEST_CURRENT_TEST", "EBM_GATE_KEY_PATH")}
    env[GC.ED1_BAT_BUOC_ENV] = "0"
    ma = ("import sys; sys.path.insert(0, %r); import gate_contract as GC; print(GC.ed1_bat_buoc())"
          % str(ROOT / "tools"))
    r = subprocess.run([sys.executable, "-c", ma], env=env, capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stderr[-400:]
    assert r.stdout.strip().splitlines()[-1] == "True" and "BỎ QUA" in r.stderr


def test_ly_do_ed1_khong_con_goi_y_tat_luat(tmp_path, monkeypatch):
    monkeypatch.delenv(GC.ED1_BAT_BUOC_ENV, raising=False)  # conftest tắt cờ cho cả phiên — bật lại cho ca này
    ly = GC.ly_do_chua_ky_ed1({"approver_signature": None}, "DE-TAI-THAT-QD6", tmp_path)
    assert ly is not None and "=0" not in ly and "QĐ-6" in ly
