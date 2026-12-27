# -*- coding: utf-8 -*-
"""Kiểm nhanh lỗi cơ học trước khi đẩy — `tools/kiem_nhanh_truoc_day.py` + `.githooks/pre-push` (16/12/2026).

Bác sĩ 16/12/2026: «Giải quyết từng vấn đề theo từng phiên riêng một cách hoàn chỉnh cho tôi để không bị quên làm quá
trình hoàn thiện bị nhầm lẫn». Vấn đề: CI 40–90 phút/PR đỏ vì lỗi cơ học (newline write_text, sổ đột biến lệch «cu»,
ruff, manifest, thiếu mục kiểm soát thay đổi, sổ phân công chưa ghi). Test chứng minh: (1) mỗi lỗi cơ học trên một repo
git giả bị bắt ĐỎ, sửa xong thì xanh; (2) kiểm ĐÚNG commit (thay đổi chưa commit không lẫn vào), `--tai-cho` thì có;
(3) fail-closed — công cụ con chết, in lỗi mà mã 0, bước hỏng đều là ĐỎ; công cụ vắng là ⚪ không bao giờ xanh;
(4) hook pre-push chặn đúng mã 1, cho qua mã 0/2; (5) pre-commit y khoa tìm được hook gốc qua `ebm.cayChinh` khi chạy từ
worktree ngoài cây (nguyên nhân `core.hooksPath=/dev/null`). Ngoại tuyến, dữ liệu giả.
"""
from __future__ import annotations

import importlib.util
import io
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
_sp = importlib.util.spec_from_file_location("kiem_nhanh_truoc_day", ROOT / "tools" / "kiem_nhanh_truoc_day.py")
KN = importlib.util.module_from_spec(_sp)
sys.modules["kiem_nhanh_truoc_day"] = KN
_sp.loader.exec_module(KN)

CO_GIT = shutil.which("git") is not None
can_git = pytest.mark.skipif(not CO_GIT, reason="không có git — test dựng repo giả cần git")
DANH_TINH = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}
NHANH = "feat/r1-1-2-design-gap-remediation"


def _git(repo: Path, *a: str) -> str:
    r = subprocess.run(["git", "-C", str(repo), *a], capture_output=True, text=True, encoding="utf-8",
                       env=KN.moi_truong_sach(DANH_TINH))
    assert r.returncode == 0, r.stderr
    return r.stdout.strip()


def _ghi(p: Path, s: str) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(s, encoding="utf-8", newline="\n")


def _commit(repo: Path, thong_diep: str) -> str:
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", thong_diep)
    return _git(repo, "rev-parse", "HEAD")


DONG_GHI_THIEU = 'Path("x").write_text("a", encoding="utf-8")\n'  # da-nen: bo-qua — mẫu vi phạm cho repo giả


@pytest.fixture()
def repo_gia(tmp_path, monkeypatch):
    """Repo y khoa giả: chốt newline + kiểm sổ đột biến THẬT (chép từ repo), một chốt, một sổ, nền origin."""
    repo = tmp_path / "yk"
    repo.mkdir()
    _git(repo, "init", "-q")
    _git(repo, "config", "core.autocrlf", "false")
    _ghi(repo / "runtime" / "agent_registry.py", "X = 1\n")
    for ten in ("kiem_newline_vung_ky.py", "kiem_dot_bien_dinh_ky.py"):
        _ghi(repo / "tools" / ten, (ROOT / "tools" / ten).read_text(encoding="utf-8"))
    _ghi(repo / "tools" / "chot.py", "def chot(x):\n    return x > 0\n")
    _ghi(repo / "config" / "dot_bien_dinh_ky.json", json.dumps({"dot_bien": [
        {"ma": "T-1", "chot": "chốt giả", "tep": "tools/chot.py", "cu": "return x > 0", "moi": "return x >= 0",
         "test": "tests/test_chot.py"}]}, ensure_ascii=False))
    _ghi(repo / "tests" / "test_chot.py", "from pathlib import Path\n\n\ndef test_a(tmp_path):\n"
         "    Path(tmp_path / 'a').write_text('a', encoding='utf-8', newline='\\n')\n")
    nen = _commit(repo, "nền")
    _git(repo, "update-ref", f"refs/remotes/origin/{NHANH}", nen)
    monkeypatch.setenv("EBM_KIEM_NHANH_TAM", str(tmp_path / "tam"))
    return repo


def _tt(kq: dict) -> dict:
    return {b["ma"]: b["trang_thai"] for b in kq["buoc"]}


# ───────────── đơn vị ─────────────

def test_doc_pre_push_bo_ref_xoa_tag_va_trung():
    z = "0" * 40
    dong = [f"refs/heads/a {'1' * 40} refs/heads/a {z}",
            f"refs/heads/b {z} refs/heads/b {'2' * 40}",          # xoá nhánh
            f"refs/tags/v1 {'3' * 40} refs/tags/v1 {z}",          # tag
            f"refs/heads/c {'1' * 40} refs/heads/c {z}",          # trùng sha
            "rác"]
    assert KN.doc_pre_push(dong) == ["1" * 40]


def test_ket_qua_lenh_fail_closed():
    assert KN.ket_qua_lenh(None, "hết giờ").trang_thai == KN.DO
    assert KN.ket_qua_lenh(3, "x").trang_thai == KN.DO
    assert KN.ket_qua_lenh(0, "  🔴 a.py:3 — vi phạm\nKẾT: xong").trang_thai == KN.DO
    assert KN.ket_qua_lenh(0, "SỔ LỆCH: M-1 khớp 0 lần").trang_thai == KN.DO
    assert KN.ket_qua_lenh(0, "Traceback (most recent call last):\n  x").trang_thai == KN.DO
    kq = KN.ket_qua_lenh(0, "dòng 1\nKẾT: 🟢 0 vi phạm")
    assert kq.trang_thai == KN.XANH and kq.chi_tiet == ["KẾT: 🟢 0 vi phạm"]
    assert KN.ket_qua_lenh(1, "ổn", ma_xanh=(0, 1)).trang_thai == KN.XANH
    assert "in dấu lỗi mà mã thoát 0" in KN.ket_qua_lenh(0, "✗ hỏng").chi_tiet[0]


def test_ma_thoat_do_thang_chua_do():
    K = KN.KetQua
    assert KN.ma_thoat([("a", K(KN.XANH)), ("b", K(KN.BO_QUA)), ("c", K(KN.CANH_BAO))]) == 0
    assert KN.ma_thoat([("a", K(KN.XANH)), ("b", K(KN.CHUA_DO))]) == 2
    assert KN.ma_thoat([("a", K(KN.CHUA_DO)), ("b", K(KN.DO))]) == 1


def test_chi_du_lieu_chi_khi_moi_tep_la_du_lieu():
    assert KN.chi_du_lieu("y_khoa", [("M", "exports/a/b.md"), ("A", "reports/x.json")])
    assert not KN.chi_du_lieu("y_khoa", [("M", "exports/a/b.md"), ("M", "tools/x.py")])
    assert not KN.chi_du_lieu("y_khoa", [])
    assert KN.chi_du_lieu("goc", [("M", "cloud-mirror/a.json"), ("M", "data/sources.json")])


def test_buoc_hong_la_do(monkeypatch):
    def hong(bc):
        raise RuntimeError("vỡ")
    monkeypatch.setitem(KN.HO_SO, "y_khoa", [("hong", hong)])
    bc = KN.BoiCanh(goc=ROOT, ho_so="y_khoa", sha="x", nen="y", doi=[("M", "tools/a.py")])
    (ma, kq), = KN.chay_cac_buoc(bc)
    assert kq.trang_thai == KN.DO and "bước hỏng" in kq.chi_tiet[0]


def test_nut_he_that_vang_la_chua_do(tmp_path):
    bc = KN.BoiCanh(goc=tmp_path, ho_so="y_khoa", sha="x", nen="y", doi=[("M", "tools/a.py")])
    kq = KN.b_he_that(bc, ("tests/test_khong_co.py::test_x",))
    assert kq.trang_thai == KN.CHUA_DO


def test_newline_ma_2_la_do_ke_ca_khi_khong_in_dau_loi(tmp_path):
    """Mã 2 của chốt newline LÀ vi phạm — không phụ thuộc định dạng dòng in (đổi 🔴 sang chữ khác vẫn phải đỏ)."""
    _ghi(tmp_path / "tools" / "kiem_newline_vung_ky.py",
         "import sys\nprint('vi pham: a.py:3 thieu newline')\nsys.exit(2)\n")
    bc = KN.BoiCanh(goc=tmp_path, ho_so="y_khoa", sha="x", nen="y", doi=[("M", "tools/a.py")])
    kq = KN.b_newline(bc)
    assert kq.trang_thai == KN.DO and "vi pham" in " ".join(kq.chi_tiet)


def test_moi_nut_he_that_co_that_o_repo():
    """Đổi tên/xoá một test hệ thật mà không sửa danh sách ⇒ bước he_that lặng lẽ thành ⚪ — chặn ở đây."""
    vang = [n for n in KN.NUT_HE_THAT_Y_KHOA if not KN.nut_co_that(ROOT, n)]
    assert vang == []


def test_he_that_gom_phep_thu_can_manh_dot_bien():
    """26/12/2026: sổ đột biến vượt trần giờ một mảnh CI mà bộ kiểm nhanh vẫn xanh, vì hai phép thử này không có trong
    danh sách; 23/12/2026 cũng từng vấp đúng chỗ này."""
    goc = "tests/test_can_manh_thoi_gian_20261210.py::"
    assert {goc + "test_bang_that_phu_so_va_bon_manh_can_theo_gio",
            goc + "test_manh_nang_nhat_du_bao_duoi_tran_job"} <= set(KN.NUT_HE_THAT_Y_KHOA)


def test_nhan_ho_so():
    assert KN.nhan_ho_so(ROOT) == "y_khoa"


def test_repo_goc_chay_phep_thu_quet_ca_cay_truoc_khi_day(tmp_path, monkeypatch):
    """25/12/2026: PR gốc 952 đỏ ở cả ba lane vì một phép thử quét cả cây mã; tên nó không dính gì tới tệp mới nên lượt
    «phép thử liên quan» chạy ở máy không gặp."""
    assert dict(KN.HO_SO["goc"])["quet_cay"] is KN.b_quet_cay
    _ghi(tmp_path / "tools" / "test_quet.py", "from pathlib import Path\n\n\ndef test_cam():\n"
         "    assert [p.name for p in Path(__file__).parent.glob('moi*.py') if 'CAM' in p.read_text()] == []\n")
    monkeypatch.setattr(KN, "NUT_QUET_CAY_GOC", ("tools/test_quet.py::test_cam",))
    bc = KN.BoiCanh(goc=tmp_path, ho_so="goc", sha="x", nen="y", doi=[("A", "tools/moi.py")])
    _ghi(tmp_path / "tools" / "moi.py", "X = 'CAM'\n")
    kq = KN.b_quet_cay(bc)
    assert kq.trang_thai == KN.DO and "test_cam" in " ".join(kq.chi_tiet) and "tệp" in kq.goi_y
    _ghi(tmp_path / "tools" / "moi.py", "X = 'duoc'\n")
    assert KN.b_quet_cay(bc).trang_thai == KN.XANH


# ───────────── tích hợp trên repo git giả ─────────────

@can_git
def test_loi_co_hoc_bi_bat_roi_sua_thi_xanh(repo_gia, tmp_path):
    # chèn mã mới làm gãy «cu» của đột biến cũ + write_text thiếu newline + lỗi cú pháp
    _ghi(repo_gia / "tools" / "chot.py", "def chot(x):\n    return x >= 1\n")
    _ghi(repo_gia / "tests" / "test_moi.py", "from pathlib import Path\n" + DONG_GHI_THIEU)
    _ghi(repo_gia / "tools" / "hong.py", "def f(:\n    pass\n")
    sha = _commit(repo_gia, "lỗi")
    kq = KN.kiem_mot(repo_gia, sha, None, None, ["bien_dich", "newline", "so_dot_bien"], False)
    assert _tt(kq) == {"bien_dich": KN.DO, "newline": KN.DO, "so_dot_bien": KN.DO}
    assert kq["ma_thoat"] == 1 and kq["so_tep_doi"] == 3
    chi = {b["ma"]: " ".join(b["chi_tiet"]) for b in kq["buoc"]}
    assert "tools/hong.py" in chi["bien_dich"] and "test_moi.py" in chi["newline"] and "T-1" in chi["so_dot_bien"]
    assert list((tmp_path / "tam").glob(f"{KN.TIEN_TO_TAM}*")) == []        # worktree tạm đã gỡ
    # sửa tại nguồn: sổ theo mã mới, newline, cú pháp
    so = json.loads((repo_gia / "config" / "dot_bien_dinh_ky.json").read_text(encoding="utf-8"))
    so["dot_bien"][0].update(cu="return x >= 1", moi="return x >= 0")
    _ghi(repo_gia / "config" / "dot_bien_dinh_ky.json", json.dumps(so, ensure_ascii=False))
    _ghi(repo_gia / "tests" / "test_moi.py",
         "from pathlib import Path\nPath('x').write_text('a', encoding='utf-8', newline='\\n')\n")
    _ghi(repo_gia / "tools" / "hong.py", "def f():\n    pass\n")
    sha2 = _commit(repo_gia, "sửa")
    kq2 = KN.kiem_mot(repo_gia, sha2, None, None, ["bien_dich", "newline", "so_dot_bien"], False)
    assert _tt(kq2) == {"bien_dich": KN.XANH, "newline": KN.XANH, "so_dot_bien": KN.XANH} and kq2["ma_thoat"] == 0


@can_git
def test_kiem_dung_commit_khong_lan_thay_doi_chua_commit(repo_gia):
    _ghi(repo_gia / "tools" / "them.py", "X = 2\n")
    sha = _commit(repo_gia, "sạch")
    _ghi(repo_gia / "tests" / "test_ban.py", "from pathlib import Path\n" + DONG_GHI_THIEU)
    kq = KN.kiem_mot(repo_gia, sha, None, None, ["newline"], False)
    assert _tt(kq) == {"newline": KN.XANH}                       # tệp chưa track không thuộc commit
    kq_tai_cho = KN.kiem_mot(repo_gia, None, None, None, ["newline"], True)
    assert _tt(kq_tai_cho) == {"newline": KN.DO}                 # --tai-cho thì thấy


@can_git
@pytest.mark.parametrize("ma,tt", [(None, KN.CHUA_DO), (0, KN.XANH), (1, KN.DO), (2, KN.CHUA_DO)])
def test_chi_doi_du_lieu_thi_chi_con_buoc_chep_ho_so(repo_gia, ma, tt):
    """26/12/2026: chỉ đổi dữ liệu thì mọi bước bỏ qua, trừ bước dò câu của hồ sơ đề tài thật; nó xanh khi công cụ mã
    0, đỏ kèm vị trí khi mã 1, chưa đo được khi mã 2 (không có kho riêng) hoặc khi vắng công cụ."""
    if ma is not None:
        _ghi(repo_gia / "tools" / "kiem_chep_ho_so.py",
             "import sys\nfrom pathlib import Path\n\na = sys.argv[1:]\n"
             "assert a[:2] == ['--tat-ca', '--repo'] and (Path(a[2]) / 'exports/de-tai/ghi.md').is_file()\n"
             f"print('kết quả\\n      exports/de-tai/ghi.md:1 · 20 từ trùng')\nsys.exit({ma})\n")
        _git(repo_gia, "update-ref", f"refs/remotes/origin/{NHANH}", _commit(repo_gia, "có công cụ"))
    _ghi(repo_gia / "exports" / "de-tai" / "ghi.md", "dữ liệu\n")
    kq = KN.kiem_mot(repo_gia, _commit(repo_gia, "dữ liệu"), None, None, None, False)
    cac = _tt(kq)
    assert cac.pop("chep_ho_so") == tt and set(cac.values()) == {KN.BO_QUA}
    assert kq["ma_thoat"] == {KN.XANH: 0, KN.DO: 1, KN.CHUA_DO: 2}[tt]
    if tt == KN.DO:
        assert "ghi.md:1" in " ".join(kq["buoc"][-1]["chi_tiet"]) and "viết lại" in kq["buoc"][-1]["goi_y"]


@can_git
def test_cong_cu_vang_la_chua_do_khong_phai_xanh(repo_gia):
    _ghi(repo_gia / "tools" / "them.py", "X = 2\n")
    sha = _commit(repo_gia, "thêm")
    kq = KN.kiem_mot(repo_gia, sha, None, None, ["manifest", "kiem_soat_thay_doi", "quan_tri_agent"], False)
    assert set(_tt(kq).values()) == {KN.CHUA_DO} and kq["ma_thoat"] == 2


@can_git
def test_kiem_soat_thay_doi_ngoai_kiem_soat_la_do(repo_gia):
    _ghi(repo_gia / "tools" / "khoa_he_thong.py",
         "def kiem_thay_doi(g):\n"
         "    return {'trang_thai': 'NGOAI_KIEM_SOAT', 'chi_tiet': ['1/1 tệp đổi không có mục']}\n")
    sha = _commit(repo_gia, "khoá giả")
    kq = KN.kiem_mot(repo_gia, sha, None, None, ["kiem_soat_thay_doi"], False)
    b = kq["buoc"][0]
    assert b["trang_thai"] == KN.DO and "them-thay-doi" in b["goi_y"]
    _ghi(repo_gia / "tools" / "khoa_he_thong.py",
         "def kiem_thay_doi(g):\n    return {'trang_thai': 'CO_KIEM_SOAT', 'chi_tiet': []}\n")
    sha2 = _commit(repo_gia, "có mục")
    kq2 = KN.kiem_mot(repo_gia, sha2, None, None, ["kiem_soat_thay_doi"], False)
    assert _tt(kq2) == {"kiem_soat_thay_doi": KN.XANH}


@can_git
def test_ruff_bat_loi_tep_doi(repo_gia):
    if KN.tim_ruff(sys.executable) is None:
        pytest.skip("máy này không có ruff")
    _ghi(repo_gia / "tools" / "thua.py", "import os\n")
    sha = _commit(repo_gia, "import thừa")
    kq = KN.kiem_mot(repo_gia, sha, None, None, ["ruff"], False)
    assert kq["buoc"][0]["trang_thai"] == KN.DO and "F401" in " ".join(kq["buoc"][0]["chi_tiet"])


@can_git
def test_nap_ca_bo_phep_thu_trong_dieu_kien_khong_co_r(repo_gia, monkeypatch):
    """25/12/2026: phép thử dò R lúc nạp chỉ hỏng trên máy không có R, nên bước này phải giấu R mới bắt được."""
    monkeypatch.delenv("EBM_RSCRIPT", raising=False)
    _ghi(repo_gia / "tests" / "test_can_r.py",
         "import os\nfrom pathlib import Path\n\nif not Path(os.environ.get('EBM_RSCRIPT') or os.sep).exists():\n"
         "    raise RuntimeError('khong co Rscript')\n\n\ndef test_a():\n    pass\n")
    kq = KN.kiem_mot(repo_gia, _commit(repo_gia, "phép thử dò R lúc nạp"), None, None, ["nap_test"], False)
    b = kq["buoc"][0]
    assert b["trang_thai"] == KN.DO and "tests/test_can_r.py" in " ".join(b["chi_tiet"]) and "tim_r" in b["goi_y"]
    _ghi(repo_gia / "tests" / "test_can_r.py", "def test_a():\n    pass\n")
    kq2 = KN.kiem_mot(repo_gia, _commit(repo_gia, "sửa"), None, None, ["nap_test"], False)
    assert _tt(kq2) == {"nap_test": KN.XANH} and "2 tests collected" in kq2["buoc"][0]["chi_tiet"][0]


@can_git
@pytest.mark.parametrize("cach", ["doi_ten_ham", "xoa_mo_dun"])
def test_nap_ca_phep_thu_khong_doi_khi_mo_dun_no_dung_da_doi(repo_gia, cach):
    """CI nạp cả bộ: mô-đun đổi hoặc bị xoá làm hỏng phép thử KHÔNG nằm trong tệp đổi."""
    _ghi(repo_gia / "tests" / "conftest.py",
         "import sys\nfrom pathlib import Path\n\nsys.path.insert(0, str(Path(__file__).parents[1] / 'tools'))\n")
    _ghi(repo_gia / "tests" / "test_dung_chot.py",
         "from chot import chot\n\n\ndef test_c():\n    assert chot(1)\n")
    _git(repo_gia, "update-ref", f"refs/remotes/origin/{NHANH}", _commit(repo_gia, "nền mới"))
    if cach == "doi_ten_ham":
        _ghi(repo_gia / "tools" / "chot.py", "def chot_moi(x):\n    return x > 0\n")
    else:
        (repo_gia / "tools" / "chot.py").unlink()
    kq = KN.kiem_mot(repo_gia, _commit(repo_gia, "đổi"), None, None, ["nap_test"], False)
    b = kq["buoc"][0]
    assert b["trang_thai"] == KN.DO and "tests/test_dung_chot.py" in " ".join(b["chi_tiet"])


def test_ca_hai_ho_so_co_buoc_chay_tep_thu_vua_doi():
    for ho in KN.HO_SO.values():
        assert dict(ho)["thu_doi"] is KN.b_thu_doi


def test_ca_hai_ho_so_co_buoc_chep_ho_so():
    for ho in KN.HO_SO.values():
        assert dict(ho)["chep_ho_so"] is KN.b_chep_ho_so


@can_git
def test_chay_tep_thu_vua_doi_va_chi_tep_do(repo_gia):
    """26/12/2026: PR y khoa 784 đỏ vì một tệp thử đổi dữ liệu mẫu mà con số mong đợi chưa đổi; bước này chạy đúng tệp
    vừa đổi, không đụng tệp thử hỏng sẵn ở nền."""
    _ghi(repo_gia / "tests" / "test_hong_san.py", "def test_b():\n    assert False\n")
    _git(repo_gia, "update-ref", f"refs/remotes/origin/{NHANH}", _commit(repo_gia, "nền có tệp hỏng sẵn"))
    _ghi(repo_gia / "tools" / "chot.py", "def chot(x):\n    return x > 1\n")
    assert _tt(KN.kiem_mot(repo_gia, _commit(repo_gia, "đổi mã"), None, None, ["thu_doi"], False)) == {
        "thu_doi": KN.BO_QUA}
    _ghi(repo_gia / "tests" / "test_mau.py", "MAU = '[CẦN] [CẦN] [CẦN]'\n\n\ndef test_dem():\n"
         "    assert MAU.count('[CẦN') == 2\n")
    b = KN.kiem_mot(repo_gia, _commit(repo_gia, "đổi mẫu"), None, None, ["thu_doi"], False)["buoc"][0]
    assert b["trang_thai"] == KN.DO and "tests/test_mau.py::test_dem" in " ".join(b["chi_tiet"])
    assert "test_hong_san" not in " ".join(b["chi_tiet"])
    _ghi(repo_gia / "tests" / "test_mau.py", "def test_dem():\n    assert '[CẦN] [CẦN] [CẦN]'.count('[CẦN') == 3\n")
    b = KN.kiem_mot(repo_gia, _commit(repo_gia, "sửa"), None, None, ["thu_doi"], False)["buoc"][0]
    assert b["trang_thai"] == KN.XANH and b["chi_tiet"] == ["1 tệp phép thử đã đổi đều xanh"]


@can_git
def test_tep_thu_do_vi_chay_cung_luc_thi_chay_lai_mot_minh(repo_gia):
    """26/12/2026: hai lượt pytest cùng cây thấy thư mục tạm của nhau nên lượt đạt hết phép thử vẫn mã 1. Tệp đỏ chạy
    lại một mình; xanh thì tính xanh và nêu tên, vẫn đỏ thì là đỏ."""
    than = ("import time\nfrom pathlib import Path\n\nDAU = Path(__file__).resolve().parents[1] / 'dau'\n\n\n"
            "def test_mot_minh():\n    DAU.mkdir(exist_ok=True)\n    toi = DAU / Path(__file__).stem\n"
            "    lan_dau = not (DAU / (toi.name + '.roi')).exists()\n    (DAU / (toi.name + '.roi')).touch()\n"
            "    assert not lan_dau, 'lượt đầu thấy thư mục của lượt khác'\n    toi.touch()\n    time.sleep(0.6)\n"
            "    khac = [d.name for d in DAU.iterdir() if d.suffix != '.roi' and d != toi]\n    toi.unlink()\n"
            "    assert khac == []\n")
    _ghi(repo_gia / "tests" / "test_cap_mot.py", than)
    _ghi(repo_gia / "tests" / "test_cap_hai.py", than)
    b = KN.kiem_mot(repo_gia, _commit(repo_gia, "hai tệp"), None, None, ["thu_doi"], False)["buoc"][0]
    assert b["trang_thai"] == KN.XANH, b
    ghi = " ".join(b["chi_tiet"])
    assert "2 tệp phép thử đã đổi đều xanh" in ghi and "xanh khi chạy một mình: tests/test_cap_mot.py" in ghi, b
    _ghi(repo_gia / "tests" / "test_do_that.py", "def test_do():\n    assert False\n")
    b = KN.kiem_mot(repo_gia, _commit(repo_gia, "đỏ thật"), None, None, ["thu_doi"], False)["buoc"][0]
    assert b["trang_thai"] == KN.DO and "test_do_that.py::test_do" in " ".join(b["chi_tiet"]), b


def test_doi_tep_chi_dan_thi_phep_thu_doc_tep_do_phai_chay(tmp_path):
    """27/12/2026: PR gốc 1013 đỏ cả ba máy vì một phép thử gác chữ trong tệp quy trình; không tệp .py nào đổi theo nên
    bước này bỏ qua và lượt kiểm trước khi đẩy vẫn xanh. Tên agent dùng làm dữ liệu mẫu thì không kéo tệp thử vào."""
    def _bc(*doi):
        return KN.BoiCanh(goc=tmp_path, ho_so="y_khoa", sha="x", nen="y", doi=list(doi))
    _ghi(tmp_path / "tests" / "test_gac_chu.py",
         'TEP = ".claude/agents/_QUY-TRINH.md"\n\n\ndef test_a():\n    assert False\n')
    _ghi(tmp_path / "tests" / "test_nhac_ten.py",
         '"""Xem _QUY-TRINH.md và agents/README.md."""\nTEN = ("dieu-phoi-g3", "README.md")\n')
    _ghi(tmp_path / "tests" / "test_bang_agent.py", 'TEP = "agents/README.md"\n\n\ndef test_a():\n    assert True\n')
    doc = KN.tep_thu_doc_chi_dan
    assert doc(_bc(("M", ".claude/agents/_QUY-TRINH.md"))) == ["tests/test_gac_chu.py"]
    assert doc(_bc(("D", ".claude/agents/_QUY-TRINH.md"))) == ["tests/test_gac_chu.py"]
    assert doc(_bc(("M", ".claude/agents/README.md"))) == ["tests/test_bang_agent.py"]
    assert doc(_bc(("M", ".claude/agents/dieu-phoi-g3.md"))) == doc(_bc(("M", "docs/_QUY-TRINH.md"))) == []
    kq = KN.b_thu_doi(_bc(("M", ".claude/agents/_QUY-TRINH.md")))
    assert kq.trang_thai == KN.DO and "tests/test_gac_chu.py" in " ".join(kq.chi_tiet)
    kq = KN.b_thu_doi(_bc(("M", ".claude/agents/README.md")))
    assert kq.trang_thai == KN.XANH and kq.chi_tiet == ["1 tệp phép thử đọc tệp chỉ dẫn vừa đổi đều xanh"]


@can_git
def test_tep_thu_chua_kip_chay_la_chua_do(repo_gia, monkeypatch):
    monkeypatch.setattr(KN, "TRAN_GIAY_THU_DOI", 0)
    _ghi(repo_gia / "tests" / "test_mau.py", "def test_dem():\n    pass\n")
    b = KN.kiem_mot(repo_gia, _commit(repo_gia, "thêm"), None, None, ["thu_doi"], False)["buoc"][0]
    assert b["trang_thai"] == KN.CHUA_DO and "tests/test_mau.py" in b["chi_tiet"][0]


@can_git
def test_tep_thu_doi_chay_trong_dieu_kien_khong_co_r(repo_gia, monkeypatch):
    monkeypatch.setenv("EBM_RSCRIPT", sys.executable)
    _ghi(repo_gia / "tests" / "test_can_r.py", "import os\nfrom pathlib import Path\n\n\ndef test_r():\n"
         "    assert Path(os.environ['EBM_RSCRIPT']).is_file()\n")
    b = KN.kiem_mot(repo_gia, _commit(repo_gia, "cần R"), None, None, ["thu_doi"], False)["buoc"][0]
    assert b["trang_thai"] == KN.DO, "CI không có R, nên phép thử đòi R phải đỏ ở đây"


@can_git
def test_nap_test_bo_qua_khi_khong_doi_ma_va_chua_do_khi_khong_co_phep_thu(repo_gia):
    _ghi(repo_gia / "docs" / "ghi.md", "chữ\n")
    assert _tt(KN.kiem_mot(repo_gia, _commit(repo_gia, "chữ"), None, None, ["nap_test"], False)) == {
        "nap_test": KN.BO_QUA}
    (repo_gia / "tests" / "test_chot.py").unlink()
    assert _tt(KN.kiem_mot(repo_gia, _commit(repo_gia, "bỏ phép thử"), None, None, ["nap_test"], False)) == {
        "nap_test": KN.CHUA_DO}


@can_git
def test_main_pre_push_chan_khi_do_cho_qua_khi_xoa_ref(repo_gia, monkeypatch, capsys):
    _ghi(repo_gia / "tests" / "test_moi.py", "from pathlib import Path\n" + DONG_GHI_THIEU)
    sha = _commit(repo_gia, "lỗi")
    z = "0" * 40
    monkeypatch.setattr(sys, "stdin", io.StringIO(f"refs/heads/x {sha} refs/heads/x {z}\n"))
    assert KN.main(["--pre-push", "--repo", str(repo_gia), "--chi", "newline"]) == 1
    assert "CÓ LỖI CƠ HỌC" in capsys.readouterr().out
    monkeypatch.setattr(sys, "stdin", io.StringIO(f"refs/heads/x {z} refs/heads/x {sha}\n"))
    assert KN.main(["--pre-push", "--repo", str(repo_gia)]) == 0


# ───────────── hook git ─────────────

can_sh = pytest.mark.skipif(shutil.which("sh") is None or os.name == "nt",
                            reason="cần sh POSIX (hook git chạy bằng sh) — không đo trên Windows")


def _cong_cu_gia(repo: Path, ma: int) -> None:
    _ghi(repo / "tools" / "kiem_nhanh_truoc_day.py", f"import sys\nsys.stdin.read()\nsys.exit({ma})\n")


@can_git
@can_sh
@pytest.mark.parametrize("ma, mong", [(0, 0), (1, 1), (2, 0)])
def test_hook_pre_push_chan_dung_ma_1(tmp_path, ma, mong):
    repo = tmp_path / "r"
    repo.mkdir()
    _git(repo, "init", "-q")
    _cong_cu_gia(repo, ma)
    hook = repo / ".githooks" / "pre-push"
    _ghi(hook, (ROOT / ".githooks" / "pre-push").read_text(encoding="utf-8"))
    env = KN.moi_truong_sach({"HOME": str(tmp_path / "home")})    # không có ~/.ebm-venv ⇒ dùng python3 của PATH
    env["PATH"] = os.pathsep.join([str(Path(sys.executable).parent), env.get("PATH", "")])
    r = subprocess.run(["sh", str(hook), "origin", "x"], cwd=repo, input="", capture_output=True, text=True,
                       encoding="utf-8", env=env)
    assert r.returncode == mong, r.stderr
    if ma == 1:
        assert "CHAN PUSH" in r.stderr


@can_git
def test_hook_pre_push_thuc_thi_trong_git():
    if not (ROOT / ".git").exists():
        pytest.skip("không có kho git")
    r = subprocess.run(["git", "-C", str(ROOT), "ls-files", "-s", ".githooks/pre-push"], capture_output=True,
                       text=True, encoding="utf-8", env=KN.moi_truong_sach())
    assert r.stdout.startswith("100755 "), r.stdout


@can_git
@can_sh
def test_pre_commit_tim_hook_goc_qua_cay_chinh_tu_worktree_ngoai_cay(tmp_path):
    """Worktree ở ~/.ebm-worktrees/<tên> có cha không chứa hook gốc ⇒ trước 16/12 CHẶN mọi commit; nay đi qua
    `git config ebm.cayChinh` tới repo gốc (hook giả để dấu vết) — không nới cổng: vẫn chạy hook gốc."""
    ws = tmp_path / "ws"
    cay = ws / "medical-ebm-automation"
    cay.mkdir(parents=True)
    dau = tmp_path / "da_chay_hook_goc"
    _ghi(ws / ".githooks" / "pre-commit", f"#!/bin/sh\necho hook-goc > '{dau}'\nexit 0\n")
    (ws / ".githooks" / "pre-commit").chmod(0o755)
    _git(cay, "init", "-q")
    _ghi(cay / "a.txt", "a\n")
    _commit(cay, "a")
    _git(cay, "config", "ebm.cayChinh", str(cay))
    wt = tmp_path / "worktrees" / "wt"
    _git(cay, "worktree", "add", "-q", "--detach", str(wt))
    hook = wt / ".githooks" / "pre-commit"
    _ghi(hook, (ROOT / ".githooks" / "pre-commit").read_text(encoding="utf-8"))
    env = KN.moi_truong_sach()
    env.pop("EBM_WORKSPACE_ROOT", None)
    r = subprocess.run(["sh", str(hook)], cwd=wt, capture_output=True, text=True, encoding="utf-8", env=env)
    assert "khong tim thay hook dong bo workspace" not in r.stderr
    assert dau.is_file() and dau.read_text(encoding="utf-8").strip() == "hook-goc"


def _repo_y_khoa_gia_co_hook(tmp_path, ma_hook_goc):
    """Cây y khoa giả lồng trong workspace gốc giả; stub hai chốt bắt buộc (manifest, governance) mã 0."""
    ws = tmp_path / "ws"
    cay = ws / "medical-ebm-automation"
    cay.mkdir(parents=True)
    if ma_hook_goc is not None:
        _ghi(ws / ".githooks" / "pre-commit", f"#!/bin/sh\necho 'LECH AGENT cay chinh (gia)'\nexit {ma_hook_goc}\n")
        (ws / ".githooks" / "pre-commit").chmod(0o755)
    _git(cay, "init", "-q")
    _ghi(cay / "scripts" / "regenerate_agent_manifest.py", "import sys\nsys.exit(0)\n")
    _ghi(cay / "tools" / "agent_gate_governance.py", "import sys\nsys.exit(0)\n")
    _commit(cay, "nền")
    hook = cay / ".githooks" / "pre-commit"
    _ghi(hook, (ROOT / ".githooks" / "pre-commit").read_text(encoding="utf-8"))
    env = KN.moi_truong_sach()
    env.pop("EBM_WORKSPACE_ROOT", None)
    return subprocess.run(["sh", str(hook)], cwd=cay, capture_output=True, text=True, encoding="utf-8", env=env)


@can_git
@can_sh
def test_pre_commit_hook_goc_do_chi_tham_khao_khong_chan_commit_y_khoa(tmp_path):
    """Điều kiện 3 (phiên chủ 16/12): hook gốc chấm CÂY CHÍNH repo gốc, không chấm commit này ⇒ đỏ chỉ in 🟡."""
    r = _repo_y_khoa_gia_co_hook(tmp_path, 1)
    assert r.returncode == 0, r.stderr
    assert "LECH AGENT cay chinh (gia)" in r.stderr and "CHI THAM KHAO" in r.stderr
    assert "CHAN COMMIT repo y khoa" not in r.stderr
    r_xanh = _repo_y_khoa_gia_co_hook(tmp_path / "xanh", 0)
    assert r_xanh.returncode == 0 and "CHI THAM KHAO" not in r_xanh.stderr


@can_git
@can_sh
def test_pre_commit_van_chan_khi_khong_tim_thay_repo_goc(tmp_path):
    """Không nới cổng: thiếu hẳn repo gốc (chốt bí mật/PII của repo này dùng công cụ ở đó) ⇒ vẫn CHẶN."""
    r = _repo_y_khoa_gia_co_hook(tmp_path, None)
    assert r.returncode == 1 and "khong tim thay hook dong bo workspace" in r.stderr
