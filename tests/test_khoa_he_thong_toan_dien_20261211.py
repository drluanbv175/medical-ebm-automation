"""Kiểm toàn diện khoá hệ thống nghiên cứu — ba lớp gia cố `tools/khoa_he_thong.py` (11/12/2026).

Bác sĩ 11/12/2026: «Kiểm tra toàn diện để vấn đề khoá hệ thống nghiên cứu y khoa của tôi được tốt nhất».
Đo trên mã sống trước khi vá:
  (a) vùng khoá thiếu workflow CI (chính định nghĩa `ci-ok`), `.githooks`, requirements*.txt, pytest.ini, ruff.toml và
      MỌI tệp `app/` mà công cụ cổng nhập (app.config · app.sources.retraction_chain …) ⇒ sửa sau khoá không bị
      kiểm soát;
  (b) điều kiện (5) chỉ kiểm sổ đột biến VIẾT ĐÚNG, không kiểm lượt đột biến toàn sổ đã CHẠY và bắt hết trên đúng bộ
      máy định khoá (workflow chạy hằng tuần/PR, không chạy khi push) ⇒ trục chất lượng thêm phép đo riêng;
  (c) bản khoá `config/khoa_he_thong.json` không đối chiếu với vết kiểm toán ⇒ sửa tay lời bác sĩ/điều kiện/mục thay
      đổi sau khi ghi không ai bắt.
Ngoại tuyến; git thật chỉ trong tmp_path; không gọi GitHub; không đọc khoá ký.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import khoa_he_thong as KH  # noqa: E402
import kiem_dot_bien_dinh_ky as KDB  # noqa: E402
import vet_kiem_toan as V  # noqa: E402

LOI = "Hoàn thiện hệ thống nghiên cứu với các vấn đề còn lại sau khi khóa các cổng và sau đó Khóa hệ thống nghiên cứu"
TN = {"vai": "he_thong", "ma": "khoa_he_thong"}
CO_GIT = shutil.which("git") is not None


def _viet(goc: Path, duong: str, noi_dung: str = "") -> Path:
    p = goc / duong
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(noi_dung, encoding="utf-8", newline="\n")
    return p


def _git(goc: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(goc), "-c", "user.email=t@t", "-c", "user.name=t", *args],
                          check=True, capture_output=True, text=True).stdout


# ═════════════════════════════════ (a) vùng khoá ═══════════════════════════════════════════════
@pytest.mark.parametrize("muc", [".github/workflows", ".githooks", "requirements.txt", "requirements.lock.txt",
                                 "pytest.ini", "ruff.toml"])
def test_vung_khoa_tinh_gom_ci_hook_phu_thuoc(muc):
    assert muc in KH.VUNG_KHOA


def test_bao_dong_app_that_gom_chuoi_rut_bai_va_cau_hinh():
    bd = KH.bao_dong_app(ROOT)
    assert "app/sources/retraction_chain.py" in bd and "app/config.py" in bd
    assert all(t.startswith("app/") and t.endswith(".py") for t in bd)


def _repo_app(goc: Path) -> Path:
    _viet(goc, "tools/a.py", "from app.sources.x import f\n")
    _viet(goc, "scripts/s.py", "import app.util\nfrom app import util2\n")
    for t in ("app/__init__.py", "app/sources/__init__.py", "app/sources/base.py", "app/config.py", "app/util.py",
              "app/util2.py", "app/khac.py"):
        _viet(goc, t)
    _viet(goc, "app/sources/x.py", "from .base import g\nfrom ..config import C\n")
    return goc


def test_bao_dong_app_nhap_tuong_doi_de_quy_va_bo_tep_khong_dung(tmp_path):
    assert KH.bao_dong_app(_repo_app(tmp_path)) == [
        "app/__init__.py", "app/config.py", "app/sources/__init__.py", "app/sources/base.py", "app/sources/x.py",
        "app/util.py", "app/util2.py"]


def test_bao_dong_app_tep_hong_cu_phap_la_nem(tmp_path):
    _repo_app(tmp_path)
    _viet(tmp_path, "tools/b.py", "def (:\n")
    with pytest.raises(RuntimeError, match="không phân tích được tools/b.py"):
        KH.bao_dong_app(tmp_path)


def test_vung_khoa_day_du_la_tinh_cong_bao_dong(tmp_path):
    _repo_app(tmp_path)
    assert KH.vung_khoa(tmp_path) == KH.VUNG_KHOA + tuple(KH.bao_dong_app(tmp_path))


@pytest.mark.skipif(not CO_GIT, reason="không có git")
def test_bang_ke_va_git_dung_vung_day_du(tmp_path):
    _repo_app(tmp_path)
    _viet(tmp_path, ".github/workflows/ci.yml", "on: push\n")
    _viet(tmp_path, "docs/doc.md", "x\n")
    _git(tmp_path, "init", "-q")
    _git(tmp_path, "add", "-A")
    _git(tmp_path, "commit", "-qm", "m")
    bk = KH._bang_ke_that(tmp_path)
    assert {".github/workflows/ci.yml", "app/sources/x.py", "app/config.py", "tools/a.py"} <= set(bk)
    assert "app/khac.py" not in bk and "docs/doc.md" not in bk
    assert KH._git_that(tmp_path)["ban"] == []
    _viet(tmp_path, "app/sources/x.py", "from .base import g\nfrom ..config import C\nX = 1\n")
    assert any("app/sources/x.py" in d for d in KH._git_that(tmp_path)["ban"])


# ═════════════════════════════════ (b) lượt đột biến toàn sổ ═══════════════════════════════════
def _luot(sha, ket, luc="2026-12-11T00:00:00Z"):
    return {"id": 1, "sha": sha, "ket": ket, "luc": luc, "su_kien": "workflow_dispatch"}


@pytest.mark.parametrize("ket, ky_vong", [("success", KH.XANH), ("failure", KH.DO), ("cancelled", KH.CHUA_DO_TT),
                                          ("timed_out", KH.CHUA_DO_TT)])
def test_luot_cung_bo_may_quyet_theo_ket_luan(ket, ky_vong):
    assert KH.danh_gia_luot_dot_bien([_luot("a" * 40, ket)], lambda s: True)["tt"] == ky_vong


def test_luot_thanh_cong_tren_bo_may_khac_khong_phai_bang_chung():
    x = KH.danh_gia_luot_dot_bien([_luot("a" * 40, "success")], lambda s: False, "nhanh-x")
    assert x["tt"] == KH.CHUA_DO_TT
    assert any("gh workflow run dot-bien-dinh-ky.yml --ref nhanh-x" in c for c in x["chi_tiet"])


def test_luot_commit_vang_khong_tinh_la_cung_bo_may():
    x = KH.danh_gia_luot_dot_bien([_luot("a" * 40, "success")], lambda s: None)
    assert x["tt"] == KH.CHUA_DO_TT and any("git fetch origin" in c for c in x["chi_tiet"])


def test_luot_moi_nhat_cung_bo_may_quyet_dinh():
    cu = _luot("a" * 40, "success", "2026-12-01T00:00:00Z")
    moi = _luot("b" * 40, "failure", "2026-12-10T00:00:00Z")
    assert KH.danh_gia_luot_dot_bien([cu, moi], lambda s: True)["tt"] == KH.DO


def test_khong_co_luot_la_chua_do():
    assert KH.danh_gia_luot_dot_bien([], lambda s: True)["tt"] == KH.CHUA_DO_TT


def test_do_luot_dot_bien_so_ca_vung_khoa_lan_moi_tep_dich_cua_so(monkeypatch):
    bat: dict = {}

    def cung(goc, sha, duong):
        bat["duong"] = list(duong)
        return True

    monkeypatch.setattr(KH, "_luot_dot_bien_gh", lambda goc: [_luot("a" * 40, "success")])
    monkeypatch.setattr(KH, "_cung_bo_may", cung)
    assert KH._do_luot_dot_bien(ROOT)["tt"] == KH.XANH
    ngoai_vung = sorted({m["tep"] for m in KDB.doc_so(ROOT)} - set(KH.vung_khoa(ROOT)))
    assert ngoai_vung, "sổ đột biến phải có tệp đích ngoài vùng khoá để phép thử có nghĩa"
    assert set(ngoai_vung) <= set(bat["duong"]) and ".github/workflows" in bat["duong"]


@pytest.mark.skipif(not CO_GIT, reason="không có git")
def test_cung_bo_may_so_noi_dung_theo_duong(tmp_path):
    _viet(tmp_path, "tools/a.py", "A = 1\n")
    _viet(tmp_path, "config/c.json", "{}\n")
    _git(tmp_path, "init", "-q")
    _git(tmp_path, "add", "-A")
    _git(tmp_path, "commit", "-qm", "1")
    sha1 = _git(tmp_path, "rev-parse", "HEAD").strip()
    _viet(tmp_path, "tools/a.py", "A = 2\n")
    _git(tmp_path, "commit", "-qam", "2")
    assert KH._cung_bo_may(tmp_path, sha1, ["tools"]) is False
    assert KH._cung_bo_may(tmp_path, sha1, ["config"]) is True
    assert KH._cung_bo_may(tmp_path, "f" * 40, ["tools"]) is None


def test_truc_chat_luong_co_phep_do_luot_dot_bien(monkeypatch):
    def phep(ten):
        return lambda *a: KH._phep(ten, KH.XANH, ["đạt"])

    monkeypatch.setattr(KH, "_do_phu_cong", lambda goc: {t: KH._phep("khung", KH.XANH, ["đạt"])
                                                           for t, _ in KH.NAM_TRUC_HE})
    for ten in ("_do_quy_chuan", "_do_ed1", "_do_hien_chuong", "_do_vet", "_do_lock", "_do_khoi_agent",
                "_do_ban_ke_agent"):
        monkeypatch.setattr(KH, ten, phep(ten))
    monkeypatch.setattr(KH, "_do_luot_dot_bien", phep("LUOT-DOT-BIEN"))
    assert "LUOT-DOT-BIEN" in [x["nguon"] for x in KH.do_nam_truc_rieng(ROOT)["chat_luong"]]

    def hong(goc):
        raise RuntimeError("gh vắng")

    monkeypatch.setattr(KH, "_do_luot_dot_bien", hong)
    x = [x for x in KH.do_nam_truc_rieng(ROOT)["chat_luong"] if x["nguon"] == "lượt đột biến toàn sổ"]
    assert x and x[0]["tt"] == KH.CHUA_DO_TT


# ═════════════════════════════════ (c) bản khoá ↔ vết kiểm toán ════════════════════════════════
class Gia:
    """Bộ nguồn đo giả — mọi điều kiện ĐẠT (giống tests/test_khoa_he_thong_20261210.py)."""

    def __init__(self):
        self.bk = {"tools/a.py": "1" * 40, "config/b.json": "2" * 40, "tests/test_c.py": "3" * 40}
        x = {"tt": KH.XANH, "chi_tiet": ["đạt"]}
        self.v = {
            "lop_he": {"viec_he": [], "viec_nguoi": [], "khong_do": [], "tom_tat": {"k": {"ten": "k", "dat": 1}}},
            "tieu_chuan": {"dat": True, "tong": {}, "bao_cao": ""},
            "nguyen_tac": {"kq": {"bo": [{"ma": "KNT-01", "trang_thai": "KHOA"}], "loi_so": [], "co_do": False},
                           "KHOA": "KHOA", "KDD": "KHONG_DO_DUOC"},
            "capa_he": ([{"ma": "C", "trang_thai": "DONG"}], {"do": [], "vang": []}), "dot_bien": (5, []),
            "agent": {"so": ["1"], "lech": [], "thieu_nguon": []},
            "git": {"head": "a" * 40, "ban": [], "theo_doi": "origin/f", "truoc": "0", "sau": "0"}, "ci": "success",
            "nam_truc": {t: [dict(x, nguon=t)] for t, _ in KH.NAM_TRUC_HE}}

    def nguon(self):
        n = {k: (lambda v: (lambda *a: v))(v) for k, v in self.v.items()}
        n["bang_ke"] = lambda *a: dict(self.bk)
        return n


@pytest.fixture()
def goc(tmp_path):
    (tmp_path / "tools").mkdir()
    (tmp_path / "config").mkdir()
    return tmp_path


def _khoa(goc, g):
    return KH.ghi_khoa(KH.danh_gia(goc, nguon=g.nguon()), goc, LOI, TN, nguon=g.nguon())


def _sua_ban_khoa(goc, fn):
    p = goc / KH.TEP_KHOA
    bk = json.loads(p.read_text(encoding="utf-8"))
    fn(bk)
    p.write_text(json.dumps(bk, ensure_ascii=False), encoding="utf-8", newline="\n")


def _td(goc, g, bat_buoc=True):
    return KH.kiem_thay_doi(goc, nguon=g.nguon(), doi_vet_bat_buoc=bat_buoc)


def test_khoa_moi_ghi_khop_vet_la_sach(goc):
    g = Gia()
    assert _khoa(goc, g)["ghi"]
    assert _td(goc, g)["trang_thai"] == "SACH"


@pytest.mark.parametrize("truong, gia_tri", [("loi_bac_si", "bác sĩ đồng ý khoá hệ thống ngay"),
                                             ("dieu_kien", {"ci": "xanh"})])
def test_sua_tay_phien_ban_sau_khoa_la_hong(goc, truong, gia_tri):
    g = Gia()
    _khoa(goc, g)
    _sua_ban_khoa(goc, lambda bk: bk["phien_ban"][0].__setitem__(truong, gia_tri))
    td = _td(goc, g)
    assert td["trang_thai"] == "HONG" and td["tt"] == KH.DO
    assert any("khác băm ở vết kiểm toán" in c for c in td["chi_tiet"])


def test_mat_vet_khi_danh_gia_day_du_la_hong_checkout_ci_chi_ghi_chu(goc):
    g = Gia()
    _khoa(goc, g)
    V.tep_so(goc / "qms").unlink()
    assert _td(goc, g, bat_buoc=True)["trang_thai"] == "HONG"
    td = _td(goc, g, bat_buoc=False)
    assert td["trang_thai"] == "SACH" and any("không có ở bản checkout này" in c for c in td["chi_tiet"])
    assert KH.danh_gia(goc, nguon=g.nguon())["thay_doi"]["trang_thai"] == "HONG"


def test_vet_hong_chuoi_la_hong(goc):
    g = Gia()
    _khoa(goc, g)
    p = V.tep_so(goc / "qms")
    p.write_text(p.read_text(encoding="utf-8").replace("khoá hệ thống nghiên cứu v1", "khoá hệ thống nghiên cứu V1"),
                 encoding="utf-8", newline="\n")
    td = _td(goc, g)
    assert td["trang_thai"] == "HONG" and any("vết kiểm toán hệ thống hỏng" in c for c in td["chi_tiet"])


def test_muc_thay_doi_ghi_tay_khong_co_vet_la_hong(goc):
    g = Gia()
    _khoa(goc, g)
    g.bk["tools/a.py"] = "9" * 40
    _sua_ban_khoa(goc, lambda bk: bk["thay_doi"].append(
        {"ma": "TD-GIA-v1-01", "phien_ban": 1, "ly_do": "ghi tay cho xanh", "tep": ["tools/a.py"]}))
    td = _td(goc, g)
    assert td["trang_thai"] == "HONG" and any("TD-GIA-v1-01: 0 sự kiện" in c for c in td["chi_tiet"])


def _doi_ve_mang_cu(goc, ma):
    """Dời mục `ma` từ tệp mục riêng về mảng cũ `thay_doi` của tệp khoá = dạng sổ trước 17/12/2026."""
    p = goc / KH.THU_MUC_THAY_DOI / f"{ma}.json"
    m = json.loads(p.read_text(encoding="utf-8"))
    p.unlink()
    _sua_ban_khoa(goc, lambda bk: bk["thay_doi"].append(m))


@pytest.mark.parametrize("noi", ["tep_rieng", "mang_cu"])
@pytest.mark.parametrize("truong, gia_tri", [("ly_do", "lý do khác hẳn lý do đã ghi vào vết"),
                                             ("tep", ["tools/*"])])
def test_sua_muc_thay_doi_sau_khi_ghi_la_hong(goc, truong, gia_tri, noi):
    # Sửa mục sau khi ghi ⇒ HONG ở CẢ hai nơi lưu: tệp mục riêng (17/12/2026) lẫn mảng cũ trong tệp khoá.
    g = Gia()
    _khoa(goc, g)
    g.bk["tools/a.py"] = "9" * 40
    m = KH.them_thay_doi(goc, "sửa lỗi phân loại của công cụ a", ["tools/a.py"], [{"loai": "pr", "gia_tri": "x#1"}], TN)
    if noi == "mang_cu":
        _doi_ve_mang_cu(goc, m["ma"])
    assert _td(goc, g)["trang_thai"] == "CO_KIEM_SOAT"
    if noi == "mang_cu":
        _sua_ban_khoa(goc, lambda bk: bk["thay_doi"][0].__setitem__(truong, gia_tri))
    else:
        p = goc / KH.THU_MUC_THAY_DOI / f"{m['ma']}.json"
        x = json.loads(p.read_text(encoding="utf-8"))
        x[truong] = gia_tri
        p.write_text(json.dumps(x, ensure_ascii=False), encoding="utf-8", newline="\n")
    td = _td(goc, g)
    assert td["trang_thai"] == "HONG" and any("khác vết kiểm toán" in c for c in td["chi_tiet"])


def _hai_phien_ban(goc, g):
    _khoa(goc, g)
    g.bk["tools/a.py"] = "9" * 40
    KH.them_thay_doi(goc, "đổi công cụ a trước khoá v2", ["tools/*"], [{"loai": "pr", "gia_tri": "x#1"}], TN)
    KH.ghi_khoa(KH.danh_gia(goc, nguon=g.nguon()), goc, LOI, TN, nguon=g.nguon())
    assert len(KH.doc_ban_khoa(goc)["phien_ban"]) == 2


def test_xoa_phien_ban_khoi_ban_khoa_la_hong(goc):
    g = Gia()
    _hai_phien_ban(goc, g)
    _sua_ban_khoa(goc, lambda bk: bk["phien_ban"].pop())
    td = _td(goc, g)
    assert td["trang_thai"] == "HONG" and any("phiên bản bị xoá" in c for c in td["chi_tiet"])


def test_dao_thu_tu_phien_ban_la_hong(goc):
    g = Gia()
    _hai_phien_ban(goc, g)
    _sua_ban_khoa(goc, lambda bk: bk["phien_ban"].reverse())
    td = _td(goc, g)
    assert td["trang_thai"] == "HONG" and any("thứ tự phiên bản" in c for c in td["chi_tiet"])


def test_phien_ban_bia_them_khong_co_vet_la_hong(goc):
    g = Gia()
    _khoa(goc, g)

    def bia(bk):
        v2 = dict(bk["phien_ban"][0], so=2, thay_the=1)
        bk["phien_ban"].append(v2)

    _sua_ban_khoa(goc, bia)
    shutil.copy(goc / KH.THU_MUC_BANG_KE / "v1.tsv", goc / KH.THU_MUC_BANG_KE / "v2.tsv")
    td = _td(goc, g)
    assert td["trang_thai"] == "HONG" and any("v2: 0 sự kiện" in c for c in td["chi_tiet"])
