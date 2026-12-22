"""Ký cổng G xong ⇒ vault Obsidian làm mới ngay (kết nối PHỤ) — 03/12/2026.

Đo trước khi vá: `approve_gate.py` không gọi gì tới bản sao Obsidian; lớp «Nghiên cứu» của vault chỉ làm mới
ở bước ⑩, lúc mở phiên hoặc chạy tay ⇒ ký xong, trang đề tài trong Obsidian vẫn hiện trạng thái cũ.

Chốt:
① điều kiện phóng: chỉ sổ cái trong `exports/` THẬT, repo lồng trong gốc hệ có công cụ xuất + dashboard, ngoài kiểm thử,
  chưa tắt bằng biến môi trường;
② lệnh phóng đúng `xuat_obsidian.py --phong-nen` của gốc hệ; lỗi khi phóng/đăng ký bị NUỐT;
③ đầu–cuối: `approve_gate.main()` (khoá giả trong tmp_path) gọi đăng ký đúng một lần với đúng sổ cái, SAU khi
  ghi + niêm phong; mồi hỏng KHÔNG đổi mã thoát, sổ cái, và các bước sau (thông báo, chấm chất lượng) vẫn chạy.
"""
from __future__ import annotations

import inspect
import json
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
TOOLS_DIR = REPO_ROOT / "tools"
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import approve_gate as AG  # noqa: E402
import gate_contract as GC  # noqa: E402
import lam_moi_obsidian_sau_ky as LMO  # noqa: E402

_STUDY = "PYTEST-LAM-MOI-OBSIDIAN-20261203"
KHONG_KIEM_THU = lambda: False  # noqa: E731


def _cay(tmp_path: Path, *, xuat=True, dash=True, ten_repo="medical-ebm-automation") -> tuple[Path, Path, Path]:
    goc = tmp_path / "goc"
    repo = goc / ten_repo
    so = repo / "exports" / "S1" / "approval_ledger.json"
    so.parent.mkdir(parents=True)
    so.write_text("[]", encoding="utf-8", newline="\n")
    (goc / "tools").mkdir()
    if xuat:
        (goc / "tools" / "xuat_obsidian.py").write_text("# giả\n", encoding="utf-8", newline="\n")
    if dash:
        (goc / "EBM-Dashboards").mkdir()
    return goc, repo, so


# ───────────────────────────── ① điều kiện phóng ─────────────────────────────
def test_du_dieu_kien_tra_goc_he(tmp_path):
    goc, repo, so = _cay(tmp_path)
    assert LMO.co_the_lam_moi(so, repo, moi_truong={}, dang_kiem_thu=KHONG_KIEM_THU) == goc.resolve()


def test_bien_moi_truong_tat_thi_khong_phong(tmp_path):
    _goc, repo, so = _cay(tmp_path)
    assert LMO.co_the_lam_moi(so, repo, moi_truong={LMO.BIEN_TAT: "1"}, dang_kiem_thu=KHONG_KIEM_THU) is None


def test_duoi_pytest_mac_dinh_khong_phong(tmp_path):
    _goc, repo, so = _cay(tmp_path)
    assert LMO.co_the_lam_moi(so, repo, moi_truong={}) is None      # pytest đã nạp ⇒ không phóng tiến trình thật


def test_so_cai_ngoai_exports_that_khong_phong(tmp_path):
    _goc, repo, _so = _cay(tmp_path)
    ngoai = tmp_path / "khac" / "approval_ledger.json"
    ngoai.parent.mkdir()
    ngoai.write_text("[]", encoding="utf-8", newline="\n")
    assert LMO.co_the_lam_moi(ngoai, repo, moi_truong={}, dang_kiem_thu=KHONG_KIEM_THU) is None


@pytest.mark.parametrize("kw", [{"xuat": False}, {"dash": False}, {"ten_repo": "y-khoa-worktree"}])
def test_goc_he_thieu_cong_cu_dashboard_hoac_repo_khong_long_thi_khong_phong(tmp_path, kw):
    _goc, repo, so = _cay(tmp_path, **kw)
    assert LMO.co_the_lam_moi(so, repo, moi_truong={}, dang_kiem_thu=KHONG_KIEM_THU) is None


# ───────────────────────────── ② lệnh phóng + nuốt lỗi ─────────────────────────────
def test_lenh_phong_dung_cong_cu_cua_goc_he(tmp_path):
    lenh = LMO.lenh_lam_moi(tmp_path)
    assert lenh[0] == sys.executable and lenh[1] == str(tmp_path / "tools" / "xuat_obsidian.py")
    assert lenh[2:] == ["--phong-nen", "--im", "--goc-du-lieu", str(tmp_path)]


def test_phong_nuot_loi_spawner():
    da = []
    assert LMO.phong(Path("/g"), spawner=da.append) is True and da and da[0][2] == "--phong-nen"

    def hong(_lenh):
        raise OSError("không phóng được")
    assert LMO.phong(Path("/g"), spawner=hong) is False


def test_dang_ky_mot_lan_va_nuot_loi(tmp_path, monkeypatch):
    goc, repo, so = _cay(tmp_path)
    monkeypatch.setattr(LMO, "_DA_DANG_KY", False)
    da = []
    kw = {"repo_y": repo, "moi_truong": {}, "dang_kiem_thu": KHONG_KIEM_THU}
    assert LMO.dang_ky_khi_thoat(so, dang_ky=lambda f, g: da.append((f, g)), **kw) is True
    assert da == [(LMO.phong, goc.resolve())]
    assert LMO.dang_ky_khi_thoat(so, dang_ky=lambda f, g: da.append((f, g)), **kw) is False   # đã đăng ký ⇒ không lặp
    assert len(da) == 1
    monkeypatch.setattr(LMO, "_DA_DANG_KY", False)

    def hong(*_a):
        raise RuntimeError("atexit hỏng")
    assert LMO.dang_ky_khi_thoat(so, dang_ky=hong, **kw) is False


def test_khong_du_dieu_kien_thi_khong_dang_ky(tmp_path, monkeypatch):
    _goc, repo, so = _cay(tmp_path, dash=False)
    monkeypatch.setattr(LMO, "_DA_DANG_KY", False)
    da = []
    assert LMO.dang_ky_khi_thoat(so, dang_ky=lambda *a: da.append(a), repo_y=repo, moi_truong={},
                                 dang_kiem_thu=KHONG_KIEM_THU) is False
    assert da == []


# ───────────────────────────── ③ nối vào approve_gate ─────────────────────────────
def test_moi_nam_sau_ghi_so_va_niem_phong_trong_khoi_nuot_loi():
    """Khớp DÒNG THI HÀNH (không khớp bình luận): lời gọi nằm SAU khi ghi sổ + niêm phong,
    trong try … except Exception."""
    dong = [d.strip() for d in inspect.getsource(AG._ky).splitlines()]
    i_goi = dong.index("_LMO.dang_ky_khi_thoat(ledger_path)")
    assert dong.index('_TRANG_THAI_KY["da_ghi_so_cai"] = True') < i_goi
    assert max(i for i, d in enumerate(dong) if d.startswith("_sealed = GC.write_ledger_seal(")) < i_goi
    assert dong[i_goi - 2] == "try:" and dong[i_goi - 1] == "import lam_moi_obsidian_sau_ky as _LMO"
    assert dong[i_goi + 1].startswith("except Exception") and dong[i_goi + 2] == "pass"


@pytest.fixture()
def ky_that(tmp_path, monkeypatch):
    """Dựng một lượt ký G2 thật bằng khoá Ed25519 GIẢ trong tmp_path.

    Không chạm ~/.ebm-secrets, không chạm exports/."""
    ed = pytest.importorskip("cryptography.hazmat.primitives.asymmetric.ed25519")
    ser = pytest.importorskip("cryptography.hazmat.primitives.serialization")
    keys = tmp_path / "keys"
    keys.mkdir()
    monkeypatch.setenv("EBM_GATE_KEY_PATH", str(keys / "gate_approval_key"))
    priv = ed.Ed25519PrivateKey.generate()
    (keys / f"gate_ed25519_{GC.role_group_for('IRB')}.key").write_bytes(
        priv.private_bytes(ser.Encoding.PEM, ser.PrivateFormat.PKCS8, ser.NoEncryption()))
    fake_tools = tmp_path / "tools"
    fake_tools.mkdir()
    monkeypatch.setattr(AG, "__file__", str(fake_tools / "approve_gate.py"))
    monkeypatch.setattr(GC, "__file__", str(fake_tools / "gate_contract.py"))
    d = tmp_path / "exports" / _STUDY
    d.mkdir(parents=True)
    artifact = d / f"G2_A3_ETHICS_PACKAGE_{_STUDY}.md"
    artifact.write_text("# Hồ sơ đạo đức\nnội dung\n", encoding="utf-8", newline="\n")
    monkeypatch.setattr(sys, "argv", [
        "approve_gate.py", "--study", _STUDY, "--gate", "G2", "--artifact", str(artifact),
        "--reviewer-role", "IRB", "--reviewer-ref", "IRB-01", "--decision", "REJECTED"])
    return d


def test_dau_cuoi_ky_xong_goi_dang_ky_dung_mot_lan_voi_dung_so_cai(ky_that, monkeypatch):
    goi = []
    monkeypatch.setattr(LMO, "dang_ky_khi_thoat", lambda p, **k: goi.append(Path(p)) or True)
    assert AG.main() == 0
    assert goi == [ky_that / "approval_ledger.json"]
    assert json.loads((ky_that / "approval_ledger.json").read_text(encoding="utf-8"))


def test_dau_cuoi_moi_hong_khong_doi_ma_thoat_so_cai_hay_cac_buoc_sau(ky_that, monkeypatch, capsys):
    def hong(*_a, **_k):
        raise RuntimeError("mồi vault hỏng")
    monkeypatch.setattr(LMO, "dang_ky_khi_thoat", hong)
    assert AG.main() == 0
    so = json.loads((ky_that / "approval_ledger.json").read_text(encoding="utf-8"))
    assert len(so) == 1 and so[-1]["approver_signature"].startswith("ed1:role:")
    out = capsys.readouterr().out
    assert "G2 quality status:" in out   # các bước sau mồi vẫn chạy
    # 22/12/2026: bản ghi REJECTED phải báo đúng là từ chối, không in «Đã ghi phê duyệt THẬT»
    assert "Đã ghi QUYẾT ĐỊNH TỪ CHỐI (REJECTED) cho G2" in out and "phê duyệt THẬT" not in out
