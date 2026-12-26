"""Hồ sơ đề tài thật ở kho riêng tư (bác sĩ 23/12/2026: «Đồng ý, tạo kho riêng»).

Khoá: (1) repo công khai không theo dõi tệp hồ sơ nào của đề tài thật, pre-commit chặn; (2) `ho_so_rieng.py` không để
mất tệp, không ghi đè tệp, không đưa sổ cái/số liệu lên GitHub, chốt đỏ thì không commit; (3) năm công cụ cần lịch sử hồ
sơ hỏi đúng kho riêng; (4) phép thử chấm hồ sơ thật có danh sách khai và có nơi chạy thật.
Mọi kho trong tệp này là kho tạm, nội dung giả. Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import ast
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import giai_trinh_so_cai as GT  # noqa: E402
import ho_so_rieng as HSR  # noqa: E402
import neo_xuyen_cong as NXC  # noqa: E402
import pipeline_freshness as PF  # noqa: E402
import so_khoa as SK  # noqa: E402

from tests import de_tai_mau as DTM  # noqa: E402

THAT, GIA = DTM.BTM, "PYTEST-gia"
DC = f"exports/{THAT}/G1_A2.md"
META = f"exports/{THAT}/study_meta.json"


def _git(noi: Path, *args: str, env: dict | None = None) -> str:
    r = subprocess.run(["git", *args], cwd=str(noi), capture_output=True, text=True, encoding="utf-8",
                       env={**os.environ, **(env or {})})
    assert r.returncode == 0, (args, r.stderr)
    return r.stdout


def _ghi(p: Path, noi: str) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(noi, encoding="utf-8", newline="\n")


class Cay:
    """Cây chính giả (repo công khai, `/exports/` bị bỏ qua) + kho riêng trần đã đẩy lên một «GitHub» giả."""

    def __init__(self, goc: Path, monkeypatch):
        self.cay, self.kho, self.xa = goc / "cay", goc / "ho-so.git", goc / "github.git"
        for d in (self.kho, self.xa):
            _git(goc, "init", "-q", "--bare", "-b", "main", str(d))
        _git(goc, "init", "-q", "-b", "chinh", str(self.cay))
        for d in (self.kho, self.cay):
            _git(d, "config", "user.email", "t@example.invalid")
            _git(d, "config", "user.name", "t")
        _ghi(self.cay / ".gitignore", "/exports/\n")
        _git(self.cay, "add", "-A")
        _git(self.cay, "commit", "-q", "-m", "nền")
        _ghi(self.cay / DC, "đề cương bản 1\n")
        _ghi(self.cay / META, json.dumps({"gate_params": {"G1": {"design": "cross_sectional"}}}) + "\n")
        self.env = {"GIT_DIR": str(self.kho), "GIT_WORK_TREE": str(self.cay), "GIT_INDEX_FILE": str(self.kho / "index")}
        _git(self.kho, "remote", "add", "origin", str(self.xa))
        self.commit("bản 1", DC, META)
        self.day()
        monkeypatch.setenv(HSR.BIEN_KHO, str(self.kho))

    def commit(self, ly_do: str, *tep: str) -> str:
        _git(self.cay, "add", "-f", "--", *tep, env=self.env)
        _git(self.cay, "commit", "-q", "-m", ly_do, env=self.env)
        return self.dau()

    def day(self) -> None:
        _git(self.kho, "push", "-q", "origin", "main:main")
        _git(self.kho, "fetch", "-q", "origin", "+refs/heads/*:refs/remotes/origin/*")

    def dau(self, noi: str = "kho") -> str:
        return _git(getattr(self, noi), "rev-parse", "main").strip()


@pytest.fixture
def cay(tmp_path, monkeypatch) -> Cay:
    for b in HSR._BIEN_GIT:
        monkeypatch.delenv(b, raising=False)
    return Cay(tmp_path, monkeypatch)


# ───────────────────────── kho công khai sạch hồ sơ ─────────────────────────
@pytest.mark.skipif(not (ROOT / ".git").exists(), reason="bản sao không có git")
def test_repo_nay_khong_theo_doi_ho_so_de_tai_that():
    assert HSR.ho_so_o_kho_cong_khai(ROOT) == []


def test_chan_khi_ho_so_that_vao_chi_muc_cong_khai(cay, tmp_path, capsys):
    assert HSR.chan_cong_khai(cay.cay) == 0
    _ghi(cay.cay / f"exports/{GIA}/a.md", "giả lập")
    _git(cay.cay, "add", "-f", f"exports/{GIA}/a.md")
    assert HSR.chan_cong_khai(cay.cay) == 0  # đề tài giả lập được phép
    _git(cay.cay, "add", "-f", DC)
    assert HSR.chan_cong_khai(cay.cay) == 1 and DC in capsys.readouterr().out
    _git(cay.cay, "rm", "-q", "--cached", DC)
    assert HSR.chan_cong_khai(cay.cay) == 0
    assert HSR.chan_cong_khai(tmp_path) == 2  # không phải repo ⇒ không đo được, không phải sạch


def test_pre_commit_goi_chot_tren_dong_thi_hanh():
    dong = [x.strip() for x in (ROOT / ".githooks" / "pre-commit").read_text(encoding="utf-8").splitlines()]
    th = [x for x in dong if x and not x.startswith("#")]
    i = th.index("python3 tools/ho_so_rieng.py chan-cong-khai")
    assert th[i - 1] == "if [ -f tools/ho_so_rieng.py ]; then"
    assert th[i + 1: i + 3] == ["MA_HSR=$?", 'if [ "$MA_HSR" -eq 1 ]; then']
    assert th[i + 3:].index("exit 1") < th[i + 3:].index('elif [ "$MA_HSR" -ne 0 ]; then')


# ───────────────────────── kiem · lay ─────────────────────────
def test_kiem_khop_doi_mat_va_chua_day(cay, capsys):
    assert HSR.kiem(cay.cay) == 0 and "2/2 tệp trên đĩa trùng" in capsys.readouterr().out
    _ghi(cay.cay / DC, "đề cương bản 2\n")
    assert HSR.kiem(cay.cay) == 1 and "đã đổi, chưa chụp" in capsys.readouterr().out
    (cay.cay / DC).unlink()
    assert HSR.kiem(cay.cay) == 1 and "MẤT trên đĩa" in capsys.readouterr().out
    _ghi(cay.cay / DC, "đề cương bản 2\n")
    cay.commit("bản 2", DC)
    assert HSR.kiem(cay.cay) == 1 and "còn 1 commit chưa đẩy" in capsys.readouterr().out
    cay.day()
    assert HSR.kiem(cay.cay) == 0


def test_may_khong_co_kho_rieng_la_khong_do_duoc(cay, monkeypatch, tmp_path):
    monkeypatch.setenv(HSR.BIEN_KHO, str(tmp_path / "khong-co"))
    assert HSR.kho() is None and HSR.kiem(cay.cay) == 2 and HSR.lay(cay.cay) == 2
    assert HSR.chup("x", [], [], True, cay.cay) == 2
    # máy có kho thật ở vị trí mặc định: dưới pytest vẫn không bao giờ rơi về kho đó
    mac_dinh = tmp_path / "kho-that.git"
    _ghi(mac_dinh / "HEAD", "ref: refs/heads/main\n")
    monkeypatch.setattr(HSR, "KHO_MAC_DINH", mac_dinh)
    monkeypatch.delenv(HSR.BIEN_KHO)
    assert HSR.kho() is None
    monkeypatch.delenv("PYTEST_CURRENT_TEST")
    assert HSR.kho() == mac_dinh


def test_lay_chi_ghi_tep_thieu_khong_ghi_de(cay, tmp_path):
    moi = tmp_path / "wt"
    _ghi(moi / META, "bản đang sửa dở\n")
    assert HSR.lay(moi) == 0
    assert (moi / DC).read_bytes() == (cay.cay / DC).read_bytes()
    assert (moi / META).read_text(encoding="utf-8") == "bản đang sửa dở\n"


# ───────────────────────── chup ─────────────────────────
@pytest.fixture
def chot(monkeypatch) -> list:
    """Kết quả giả của các chốt (rỗng = đạt) — chốt thật có phép thử riêng ở dưới."""
    loi: list = []
    monkeypatch.setattr(HSR, "_chot", lambda env, goc, **_: list(loi))
    return loi


def test_chup_chay_kho_khong_commit_ghi_thi_commit_va_day(cay, chot):
    truoc = cay.dau()
    _ghi(cay.cay / DC, "đề cương bản 2\n")
    assert HSR.chup("bản 2", [], [], False, cay.cay) == 0 and cay.dau() == truoc
    assert HSR.chup("bản 2", [], [], True, cay.cay) == 0
    assert cay.dau() != truoc and cay.dau("xa") == cay.dau()
    assert _git(cay.kho, "show", f"main:{DC}") == "đề cương bản 2\n"
    assert HSR.kiem(cay.cay) == 0 and not (cay.kho / "index-chup").exists()


def test_chup_giu_nguyen_tung_byte_du_gitattributes_doi_xuong_dong(cay, chot, tmp_path):
    """23/12/2026: tệp CRLF bị `.gitattributes` (`text=auto eol=lf`) đổi thành LF khi vào kho ⇒ `kiem` báo đổi mãi và
    `lay` trả tệp khác bản gốc. Chụp xong đĩa phải trùng kho, lấy ra phải đúng từng byte."""
    _ghi(cay.cay / ".gitattributes", "* text=auto eol=lf\n")
    goc = "biến,thiếu\r\ntuoi,3\r\n".encode()
    (cay.cay / DC).write_bytes(goc)
    (cay.kho / "info").mkdir(exist_ok=True)
    (cay.kho / "info" / "attributes").write_text("*.bin binary", encoding="utf-8", newline="\n")  # dòng có sẵn được giữ
    assert HSR.chup("CRLF", [], [], True, cay.cay) == 0
    assert HSR.kiem(cay.cay) == 0
    assert (cay.kho / "info" / "attributes").read_text(encoding="utf-8").splitlines() == [
        "*.bin binary", HSR.DONG_NGUYEN_BYTE]
    moi = tmp_path / "wt2"
    assert HSR.lay(moi) == 0 and (moi / DC).read_bytes() == goc
    assert HSR.chup("không đổi gì", [], [], True, cay.cay) == 0  # chụp lại: không còn gì để chụp


@pytest.mark.skipif(os.name == "nt", reason="Windows không có bit thực thi")
def test_chup_khong_theo_doi_bit_thuc_thi(cay, chot):
    """23/12/2026: OneDrive đặt bit thực thi cho một tệp .csv, nội dung không đổi; kho riêng theo dõi bit đó nên chốt
    neo xuyên cổng báo tệp «đã sửa» và chặn cả lượt chụp."""
    _git(cay.kho, "config", "core.fileMode", "true")
    (cay.cay / META).chmod(0o755)
    assert META in _git(cay.cay, "diff", "--name-only", "main", env=cay.env)
    _ghi(cay.cay / DC, "đề cương bản 2\n")
    assert HSR.chup("chỉ đề cương đổi", [], [], True, cay.cay) == 0
    assert _git(cay.kho, "show", "--name-only", "--format=", "main").split() == [DC]
    assert _git(cay.cay, "diff", "--name-only", "main", env=cay.env).split() == []


def test_chup_chot_do_thi_khong_commit(cay, chot):
    truoc = cay.dau()
    _ghi(cay.cay / DC, "đề cương bản 2\n")
    chot.append("neo xuyên cổng: lệch")
    assert HSR.chup("bản 2", [], [], True, cay.cay) == 1 and cay.dau() == truoc == cay.dau("xa")


@pytest.mark.parametrize("tep, ly_do", [
    *[(f"exports/{THAT}/{x}", "không bao giờ lên GitHub") for x in (
        "approval_ledger.json", "approval_ledger.seal.json", "du_lieu.csv", "qms/SO_KHOA.json", "toan_van_1.md",
        "a.sav")],
    (f"exports/{THAT}/thu_muc_moi/a.md", "loại hồ sơ mới"),
    (f"exports/{GIA}/a.md", "không nằm trong exports/<đề tài thật>/"),
    ("README.md", "không nằm trong exports/<đề tài thật>/")])
def test_chup_tu_choi_tep_khong_duoc_len_github(cay, chot, capsys, tep, ly_do):
    truoc = cay.dau()
    _ghi(cay.cay / tep, "x")
    assert HSR.chup("thêm", [tep], [], True, cay.cay) == 1 and cay.dau() == truoc
    assert ly_do in capsys.readouterr().out


def test_chup_nhan_tep_moi_neu_dich_danh_va_khong_tu_nhat(cay, chot, capsys):
    moi, la = f"exports/{THAT}/G2_moi.md", f"exports/{THAT}/ghi_chu_rieng.md"
    _ghi(cay.cay / moi, "mới\n"), _ghi(cay.cay / la, "không nêu tên\n")
    assert HSR.chup("thêm", [moi], [], True, cay.cay) == 0
    co = set(HSR.tep_kho(cay.kho))
    assert moi in co and la not in co
    assert HSR.chup("thêm", [f"exports/{THAT}/khong_co.md"], [], True, cay.cay) == 1
    assert "không có trên đĩa" in capsys.readouterr().out


def test_chup_tep_mat_la_su_co_chi_bo_khi_neu_dich_danh(cay, chot, capsys):
    (cay.cay / DC).unlink()
    assert HSR.chup("x", [], [], True, cay.cay) == 1 and "mất trên đĩa" in capsys.readouterr().out
    assert DC in HSR.tep_kho(cay.kho)
    assert HSR.chup("bỏ đề cương cũ", [], [DC], True, cay.cay) == 0 and DC not in HSR.tep_kho(cay.kho)


def test_chup_may_khac_da_day_truoc(cay, chot, tmp_path):
    """GitHub mới hơn máy ⇒ đi tiếp từ bản trên GitHub; hai phía cùng có commit riêng ⇒ dừng, không tự gộp."""
    khac = tmp_path / "may-khac"
    _git(tmp_path, "clone", "-q", str(cay.xa), str(khac))
    _git(khac, "config", "user.email", "t@example.invalid")
    _git(khac, "config", "user.name", "t")

    def may_khac_day(noi: str) -> str:
        _ghi(khac / META, noi)
        _git(khac, "commit", "-q", "-am", noi)
        _git(khac, "push", "-q", "origin", "main")
        return _git(khac, "rev-parse", "HEAD").strip()

    xa = may_khac_day("máy khác 1")
    _ghi(cay.cay / META, "máy khác 1")
    _ghi(cay.cay / DC, "đề cương bản 2\n")
    assert HSR.chup("bản 2", [], [], True, cay.cay) == 0
    assert _git(cay.kho, "rev-parse", "main~1").strip() == xa
    _git(khac, "pull", "-q", "origin", "main")
    _ghi(cay.cay / DC, "đề cương bản 3\n")
    cay.commit("bản 3 chưa đẩy", DC)
    may_khac_day("máy khác 2")
    truoc = cay.dau()
    _ghi(cay.cay / DC, "đề cương bản 4\n")
    assert HSR.chup("bản 4", [], [], True, cay.cay) == 1 and cay.dau() == truoc


def test_chot_chay_du_nam_buoc_va_phep_thu_khong_nhan_bien_git(monkeypatch):
    goi: list = []

    def gia(lenh, **kw):
        goi.append((lenh, kw["env"]))
        return subprocess.CompletedProcess(lenh, 1 if "pytest" in lenh else 0, "2 failed\n", "")

    monkeypatch.setattr(HSR.subprocess, "run", gia)
    loi = HSR._chot({"GIT_DIR": "/kho", "PATH": ""}, ROOT)
    assert [Path(lenh[2]).name for lenh, _ in goi] == [
        "verify_exports_integrity.py", "so_khoa.py", "neo_xuyen_cong.py", "kiem_bi_mat_truoc_commit.py", "-m"]
    assert all(e.get("GIT_DIR") == "/kho" for _, e in goi[:4])
    assert "GIT_DIR" not in goi[4][1] and goi[4][1][DTM.BIEN_DOI] == "1"
    assert set(HSR.phep_thu_ho_so(ROOT)) <= set(goi[4][0])
    assert len(loi) == 1 and loi[0].startswith("phép thử chấm hồ sơ thật (mã 1)")
    # bản nháp nhận ra chốt bí mật bằng đúng tên này: đổi tên ở một nơi thì chốt chặn cứng biến mất
    monkeypatch.setattr(HSR.subprocess, "run", lambda lenh, **kw: subprocess.CompletedProcess(lenh, 1, "x\n", ""))
    assert [i for i, x in enumerate(HSR._chot({"PATH": ""}, ROOT)) if x.startswith(HSR.CHOT_BI_MAT)] == [3]


# ───────────────────────── chup --nhap (26/12/2026) ─────────────────────────
CHO_DUYET = "phép thử chấm hồ sơ thật (mã 1): bảng bộ biến chưa duyệt"


def _nhap(cay: Cay, noi: str = "kho") -> str:
    return HSR._ma(getattr(cay, noi), "refs/heads/nhap")


def _cha(cay: Cay) -> list:
    return _git(cay.kho, "show", "-s", "--format=%P", "nhap").split()


def test_ban_nhap_luu_duoc_khi_cho_duyet_ma_main_khong_doi(cay, chot, capsys):
    """26/12/2026: hồ sơ mở qua CAPA chờ bác sĩ duyệt nên chốt đỏ là đúng, nhưng 49 tệp đã sửa nằm ba ngày mà không có
    phiên bản nào được lưu. Bản nháp lưu được; nhánh chính, chỉ mục và kết luận «chưa chụp» giữ nguyên."""
    truoc, chi_muc = cay.dau(), (cay.kho / "index").read_bytes()
    _ghi(cay.cay / DC, "đề cương bản 2\n")
    chot.append(CHO_DUYET)
    assert HSR.chup("bản 2", [], [], True, cay.cay) == 1 and "--nhap" in capsys.readouterr().out
    assert HSR.kiem(cay.cay) == 1 and "--nhap" in capsys.readouterr().out
    assert HSR.chup("bản 2", [], [], False, cay.cay, nhap=True) == 0 and not _nhap(cay)  # chạy khô không ghi
    assert HSR.chup("bản 2", [], [], True, cay.cay, nhap=True) == 0
    assert _nhap(cay) and _nhap(cay) == _nhap(cay, "xa")
    assert cay.dau() == truoc == cay.dau("xa") and (cay.kho / "index").read_bytes() == chi_muc
    assert _git(cay.kho, "symbolic-ref", "HEAD").strip() == "refs/heads/main"
    assert _git(cay.kho, "show", f"nhap:{DC}") == "đề cương bản 2\n"
    loi = _git(cay.kho, "log", "-1", "--format=%B", "nhap")
    assert loi.startswith("NHÁP: bản 2\n") and f"- {CHO_DUYET}" in loi
    capsys.readouterr()
    assert HSR.kiem(cay.cay) == 1  # có bản nháp KHÔNG phải là đã chụp
    ra = capsys.readouterr().out
    assert "đã đổi, chưa chụp" in ra and f"bản nháp gần nhất: {_nhap(cay)[:8]}" in ra and "trùng đĩa" in ra
    _ghi(cay.cay / META, "{}\n")
    assert HSR.kiem(cay.cay) == 1 and "đĩa đã đổi thêm 1 tệp" in capsys.readouterr().out


@pytest.mark.parametrize("bi_mat", ["bí mật/PII (mã 1): số điện thoại",
                                    "bí mật/PII: không chạy được (TimeoutExpired)"])
def test_ban_nhap_van_chan_cung_bi_mat(cay, chot, capsys, bi_mat):
    _ghi(cay.cay / DC, "đề cương bản 2\n")
    chot += [CHO_DUYET, bi_mat]
    assert HSR.chup("bản 2", [], [], True, cay.cay, nhap=True) == 1
    assert not _nhap(cay) and not _nhap(cay, "xa") and bi_mat in capsys.readouterr().out


def test_ban_nhap_van_giu_luat_tep_mat_va_tep_cam(cay, chot, capsys):
    chot.append(CHO_DUYET)
    cam = f"exports/{THAT}/approval_ledger.json"
    _ghi(cay.cay / cam, "x")
    assert HSR.chup("x", [cam], [], True, cay.cay, nhap=True) == 1 and "không bao giờ" in capsys.readouterr().out
    (cay.cay / DC).unlink()
    assert HSR.chup("x", [], [], True, cay.cay, nhap=True) == 1 and "mất trên đĩa" in capsys.readouterr().out
    assert not _nhap(cay)


def test_ban_nhap_noi_tiep_giu_tep_moi_va_di_tiep_khi_main_da_di(cay, chot):
    moi = f"exports/{THAT}/G2_moi.md"
    chot.append(CHO_DUYET)
    _ghi(cay.cay / moi, "mới\n")
    assert HSR.chup("nháp 1", [moi], [], True, cay.cay, nhap=True) == 0
    n1 = _nhap(cay)
    assert _cha(cay) == [cay.dau()]
    assert HSR.chup("không đổi", [], [], True, cay.cay, nhap=True) == 0 and _nhap(cay) == n1
    _ghi(cay.cay / DC, "đề cương bản 3\n")
    assert HSR.chup("nháp 2", [], [], True, cay.cay, nhap=True) == 0
    assert _cha(cay) == [n1] and _git(cay.kho, "show", f"nhap:{moi}") == "mới\n"  # tệp mới của nháp trước còn đó
    chot.clear()  # bác sĩ duyệt ⇒ chụp thật, bản nháp hết vai trò
    assert HSR.chup("bản duyệt", [moi], [], True, cay.cay) == 0 and HSR.kiem(cay.cay) == 0
    assert HSR.nhap_moi_hon(cay.kho) == ""
    n2, chinh = _nhap(cay), cay.dau()
    chot.append(CHO_DUYET)
    _ghi(cay.cay / DC, "đề cương bản 4\n")
    assert HSR.chup("nháp 3", [], [], True, cay.cay, nhap=True) == 0
    assert _cha(cay) == [n2, chinh] and _nhap(cay) == _nhap(cay, "xa")  # nối cả hai nên đẩy không phải ghi đè
    assert _git(cay.kho, "show", f"nhap:{DC}") == "đề cương bản 4\n"


def test_lay_lay_tu_ban_nhap_chi_khi_no_moi_hon_main(cay, chot, tmp_path, capsys):
    """Tệp mất mà lấy lại bản ở `main` thì âm thầm lùi về trước lượt sửa đang chờ duyệt."""
    chot.append(CHO_DUYET)
    _ghi(cay.cay / DC, "đề cương bản 2\n")
    assert HSR.chup("nháp", [], [], True, cay.cay, nhap=True) == 0
    capsys.readouterr()
    assert HSR.lay(tmp_path / "w1") == 0 and "BẢN NHÁP" in capsys.readouterr().out
    assert (tmp_path / "w1" / DC).read_text(encoding="utf-8") == "đề cương bản 2\n"
    chot.clear()
    _ghi(cay.cay / DC, "đề cương bản 3\n")
    assert HSR.chup("bản duyệt", [], [], True, cay.cay) == 0
    capsys.readouterr()
    assert HSR.lay(tmp_path / "w2") == 0 and "BẢN NHÁP" not in capsys.readouterr().out
    assert (tmp_path / "w2" / DC).read_text(encoding="utf-8") == "đề cương bản 3\n"


def test_ban_nhap_may_khac_da_day_truoc(cay, chot, tmp_path):
    """Bản nháp trên GitHub mới hơn máy ⇒ nối tiếp từ đó; hai phía cùng có nháp riêng ⇒ dừng, không tự gộp."""
    khac = tmp_path / "may-khac"
    _git(tmp_path, "clone", "-q", str(cay.xa), str(khac))
    _git(khac, "config", "user.email", "t@example.invalid")
    _git(khac, "config", "user.name", "t")
    _git(khac, "checkout", "-q", "-b", "nhap")

    def may_khac_day(noi: str) -> str:
        _ghi(khac / META, noi)
        _git(khac, "commit", "-q", "-am", noi)
        _git(khac, "push", "-q", "origin", "nhap")
        return _git(khac, "rev-parse", "HEAD").strip()

    xa = may_khac_day("nháp máy khác")
    chot.append(CHO_DUYET)
    _ghi(cay.cay / META, "nháp máy khác")
    _ghi(cay.cay / DC, "đề cương bản 2\n")
    assert HSR.chup("nháp máy này", [], [], True, cay.cay, nhap=True) == 0 and _cha(cay) == [xa]
    _git(khac, "pull", "-q", "origin", "nhap")
    may_khac_day("nháp máy khác lần 2")
    rieng = _git(cay.kho, "commit-tree", "nhap^{tree}", "-p", "nhap", "-m", "nháp chưa đẩy").strip()
    _git(cay.kho, "update-ref", "refs/heads/nhap", rieng)
    _ghi(cay.cay / DC, "đề cương bản 3\n")
    assert HSR.chup("nháp máy này", [], [], True, cay.cay, nhap=True) == 1 and _nhap(cay) == rieng


@pytest.mark.parametrize("nhap, nhanh", [(False, "main"), (True, "nhap")])
def test_lan_truoc_day_hong_thi_lan_sau_day_not(cay, chot, capsys, nhap, nhanh):
    """Mất mạng lúc đẩy: bản lưu nằm ở máy, đĩa trùng bản đó nên lần sau «không có gì để chụp» — vẫn phải đẩy nốt."""
    _ghi(cay.cay / DC, "đề cương bản 2\n")
    an = cay.xa.rename(cay.xa.with_name("mat-mang.git"))
    _git(cay.kho, "config", "remote.origin.pushurl", str(cay.xa))
    _git(cay.kho, "config", "remote.origin.url", str(an))  # lấy về được, đẩy đi thì không
    with pytest.raises(HSR.Loi):
        HSR.chup("bản 2", [], [], True, cay.cay, nhap=nhap)
    an.rename(cay.xa)
    _git(cay.kho, "config", "remote.origin.url", str(cay.xa))
    ma = HSR._ma(cay.kho, f"refs/heads/{nhanh}")
    assert ma and HSR._ma(cay.xa, f"refs/heads/{nhanh}") != ma
    if nhap:
        assert HSR.kiem(cay.cay) == 1 and "CHƯA đẩy lên GitHub" in capsys.readouterr().out
    assert HSR.chup("bản 2", [], [], False, cay.cay, nhap=nhap) == 0  # chạy khô không đẩy
    assert HSR._ma(cay.xa, f"refs/heads/{nhanh}") != ma
    assert HSR.chup("bản 2", [], [], True, cay.cay, nhap=nhap) == 0
    assert HSR._ma(cay.xa, f"refs/heads/{nhanh}") == ma


def test_dong_lenh_chuyen_dung_co_nhap(monkeypatch):
    goi: list = []
    monkeypatch.setattr(HSR, "chup", lambda *a, **k: goi.append(k["nhap"]) or 0)
    assert HSR.main(["chup", "--ly-do", "x"]) == 0 and HSR.main(["chup", "--nhap", "--ly-do", "x"]) == 0
    assert goi == [False, True]


# ───────────────────────── chup-goi: gói của kho gốc (26/12/2026) ─────────────────────────
GOI, KICH_BAN = "audit/GOI-KY-thu.md", "audit/goi-thu/b1.py"


@pytest.fixture
def kho_goc(cay, tmp_path, monkeypatch) -> Path:
    """Cây chính giả của kho gốc: dấu nhận diện mà `goc_ebm` tìm, một gói xuống dòng kiểu Windows, một kịch bản."""
    g = tmp_path / "kho-goc"
    _git(tmp_path, "init", "-q", "-b", "master", str(g))
    _git(g, "config", "ebm.cayChinh", str(g))
    _ghi(g / "tools" / "verify_clinical_evidence_update_pipeline.py", "")
    (g / ".claude" / "agents").mkdir(parents=True)
    _ghi(g / ".gitattributes", "* text=auto eol=lf\n")
    _ghi(g / KICH_BAN, "x = 1\n")
    (g / GOI).write_bytes("gói ký\r\ncâu hỏi\r\n".encode())
    monkeypatch.setenv("EBM_REPO_ROOT", str(g))
    return g


def _ma_goi(cay: Cay, noi: str = "kho") -> str:
    return HSR._ma(getattr(cay, noi), "refs/heads/goc")


def test_goi_luu_dung_tung_byte_va_khong_dung_nhanh_ho_so(cay, chot, kho_goc, capsys):
    truoc, chi_muc = cay.dau(), (cay.kho / "index").read_bytes()
    assert HSR.kiem(cay.cay) == 0 and "gói của kho gốc" not in capsys.readouterr().out
    assert HSR.chup_goi("gói", [GOI], False, cay.cay) == 0 and not _ma_goi(cay)  # chạy khô không ghi
    assert HSR.chup_goi("gói", [GOI], True, cay.cay) == 0
    assert _ma_goi(cay) and _ma_goi(cay) == _ma_goi(cay, "xa")
    luu = subprocess.run(["git", "show", f"goc:{GOI}"], cwd=str(cay.kho), capture_output=True).stdout
    assert luu == (kho_goc / GOI).read_bytes()
    assert cay.dau() == truoc == cay.dau("xa") and (cay.kho / "index").read_bytes() == chi_muc
    assert _git(cay.kho, "symbolic-ref", "HEAD").strip() == "refs/heads/main"
    assert not (cay.kho / "index-goi").exists()
    capsys.readouterr()
    assert HSR.kiem(cay.cay) == 0 and "1/1 gói của kho gốc trùng" in capsys.readouterr().out
    dau = _ma_goi(cay)
    assert HSR.chup_goi("gói", [GOI], True, cay.cay) == 0 and _ma_goi(cay) == dau  # không đổi thì không thêm commit


def test_kiem_bao_goi_doi_mat_va_chi_luu_goi_neu_ten(cay, chot, kho_goc, capsys):
    assert HSR.chup_goi("hai gói", [GOI, KICH_BAN], True, cay.cay) == 0
    n1 = _ma_goi(cay)
    _ghi(kho_goc / KICH_BAN, "x = 2\n")
    capsys.readouterr()
    assert HSR.kiem(cay.cay) == 1 and "1/2 gói của kho gốc đã đổi" in capsys.readouterr().out
    (kho_goc / GOI).unlink()
    assert HSR.kiem(cay.cay) == 1
    ra = capsys.readouterr().out
    assert "1/2 gói của kho gốc MẤT" in ra and "show goc:" in ra
    assert HSR.chup_goi("sửa kịch bản", [KICH_BAN], True, cay.cay) == 0  # gói đã mất KHÔNG bị coi là đã bỏ
    assert set(HSR.tep_kho(cay.kho, "goc")) == {GOI, KICH_BAN}
    assert _git(cay.kho, "show", f"goc:{KICH_BAN}") == "x = 2\n"
    assert _git(cay.kho, "rev-parse", "goc^").strip() == n1
    capsys.readouterr()
    assert HSR.kiem(cay.cay) == 1 and "đã đổi" not in capsys.readouterr().out  # chỉ còn gói mất cũng phải đỏ


def test_goi_khong_thay_cay_chinh_la_chua_do(cay, chot, kho_goc, monkeypatch, capsys):
    """Worktree của kho gốc không có gói trên đĩa: vắng ở đó là đúng, báo «mất» là đỏ giả."""
    assert HSR.chup_goi("gói", [GOI], True, cay.cay) == 0
    dau = _ma_goi(cay)
    _ghi(kho_goc / GOI, "bản ở worktree\n")
    capsys.readouterr()
    for thu in ("ebm.cayChinh ở nơi khác", "không có kho gốc"):
        if thu.startswith("ebm"):
            _git(kho_goc, "config", "ebm.cayChinh", str(cay.cay))
        else:
            monkeypatch.setenv("EBM_REPO_ROOT", "")
        assert HSR.kiem(cay.cay) == 2, thu
        assert "chưa so với đĩa" in capsys.readouterr().out
        assert HSR.chup_goi("gói", [GOI], True, cay.cay) == 2 and _ma_goi(cay) == dau, thu


@pytest.mark.parametrize("tep, ly_do", [
    ("README.md", "không nằm trong audit/"), ("audit/../README.md", "không nằm trong audit/"),
    ("audit/approval_ledger.json", "không bao giờ lên GitHub"), ("audit/khong-co.md", "không có trên đĩa")])
def test_goi_tu_choi(cay, chot, kho_goc, capsys, tep, ly_do):
    _ghi(kho_goc / "README.md", "x")
    _ghi(kho_goc / "audit" / "approval_ledger.json", "x")
    assert HSR.chup_goi("gói", [GOI, tep], True, cay.cay) == 1 and not _ma_goi(cay)
    assert ly_do in capsys.readouterr().out


def test_goi_dinh_bi_mat_thi_khong_luu(cay, chot, kho_goc, monkeypatch):
    chot.append("bí mật/PII (mã 1): khoá")
    assert HSR.chup_goi("gói", [GOI], True, cay.cay) == 1 and not _ma_goi(cay) and not _ma_goi(cay, "xa")


def test_goi_chi_chay_chot_bi_mat(monkeypatch):
    goi: list = []
    monkeypatch.setattr(HSR.subprocess, "run", lambda lenh, **kw: goi.append((lenh, kw["env"]))
                        or subprocess.CompletedProcess(lenh, 1, "x\n", ""))
    loi = HSR._chot({"GIT_DIR": "/kho", "PATH": ""}, ROOT, chi_bi_mat=True)
    assert [Path(lenh[2]).name for lenh, _ in goi] == ["kiem_bi_mat_truoc_commit.py"]
    assert goi[0][1]["GIT_DIR"] == "/kho" and len(loi) == 1 and loi[0].startswith(HSR.CHOT_BI_MAT)


def test_goi_day_hong_thi_day_not_va_lech_hai_phia_thi_dung(cay, chot, kho_goc, capsys):
    an = cay.xa.rename(cay.xa.with_name("mat-mang.git"))
    _git(cay.kho, "config", "remote.origin.pushurl", str(cay.xa))
    _git(cay.kho, "config", "remote.origin.url", str(an))  # lấy về được, đẩy đi thì không
    with pytest.raises(HSR.Loi):
        HSR.chup_goi("gói", [GOI], True, cay.cay)
    assert HSR.kiem(cay.cay) == 1 and "còn bản chưa đẩy" in capsys.readouterr().out
    an.rename(cay.xa)
    _git(cay.kho, "config", "remote.origin.url", str(cay.xa))
    assert HSR.chup_goi("gói", [GOI], True, cay.cay) == 0 and _ma_goi(cay) == _ma_goi(cay, "xa") != ""
    ten = {f"GIT_{vai}_{o}": x for vai in ("AUTHOR", "COMMITTER") for o, x in (("NAME", "t"), ("EMAIL", "t@x.invalid"))}
    for noi in (cay.kho, cay.xa):
        ma = _git(noi, "commit-tree", "goc^{tree}", "-p", "goc", "-m", str(noi), env=ten).strip()
        _git(noi, "update-ref", "refs/heads/goc", ma)
    may, xa = _ma_goi(cay), _ma_goi(cay, "xa")
    _ghi(kho_goc / GOI, "bản 2\n")
    assert HSR.chup_goi("bản 2", [GOI], True, cay.cay) == 1 and "LỆCH HAI PHÍA" in capsys.readouterr().out
    assert (may, xa) == (_ma_goi(cay), _ma_goi(cay, "xa"))


def test_dong_lenh_chup_goi(monkeypatch):
    goi: list = []
    monkeypatch.setattr(HSR, "chup_goi", lambda *a: goi.append(a) or 0)
    assert HSR.main(["chup-goi", "--ly-do", "x", GOI]) == 0
    assert HSR.main(["chup-goi", "--ly-do", "x", "--ghi", GOI, KICH_BAN]) == 0
    assert goi == [("x", [GOI], False), ("x", [GOI, KICH_BAN], True)]


# ───────────────────────── phép thử chấm hồ sơ thật ─────────────────────────
def _ham_goi_ho_so_that() -> set:
    """«tệp::[Lớp::]hàm» của mọi phép thử đi tới `ho_so_that` (trực tiếp hoặc qua hàm phụ cùng tệp)."""
    ra = set()
    for p in sorted((ROOT / "tests").glob("test_*.py")):
        van = p.read_text(encoding="utf-8")
        if "ho_so_that(" not in van or p.name == Path(__file__).name:
            continue
        ham = {}
        for nut in ast.parse(van).body:
            for con in (nut.body if isinstance(nut, ast.ClassDef) else [nut]):
                if isinstance(con, ast.FunctionDef):
                    lop = f"{nut.name}::" if isinstance(nut, ast.ClassDef) else ""
                    ham[lop + con.name] = {getattr(x.func, "attr", getattr(x.func, "id", ""))
                                           for x in ast.walk(con) if isinstance(x, ast.Call)}
        toi = {k for k, v in ham.items() if "ho_so_that" in v}
        toi |= {k for k, v in ham.items() if v & {t.rsplit("::", 1)[-1] for t in toi}}
        ra |= {f"{p.name}::{k}" for k in toi if k.rsplit("::", 1)[-1].startswith("test_")}
    return ra


def test_danh_sach_khai_dung_bang_phep_thu_co_that():
    assert _ham_goi_ho_so_that() == set(DTM.CHI_CHAY_KHI_CO_HO_SO)
    assert HSR.phep_thu_ho_so(ROOT) == sorted(f"tests/{x}" for x in DTM.CHI_CHAY_KHI_CO_HO_SO)


def _loi_cua(*tep):
    """Ngoại lệ mà `ho_so_that` ném ra. Bắt cả `skip`: để nó lọt thì phép thử này bị «bỏ qua» thay vì hỏng."""
    try:
        DTM.ho_so_that(THAT, *tep)
    except (Exception, pytest.skip.Exception, pytest.fail.Exception) as exc:
        return type(exc), str(exc)
    return None, ""


def test_khong_co_ho_so_thi_bo_qua_co_khai_hoac_hong(monkeypatch, tmp_path):
    monkeypatch.setattr(DTM, "EXPORTS", tmp_path)
    monkeypatch.delenv(DTM.BIEN_DOI, raising=False)
    loai, chu = _loi_cua()
    assert loai is AssertionError and "chưa khai" in chu
    monkeypatch.setattr(DTM, "dang_chay", lambda: next(iter(DTM.CHI_CHAY_KHI_CO_HO_SO)))
    loai, chu = _loi_cua()
    assert loai is pytest.skip.Exception and "kho riêng" in chu
    monkeypatch.setenv(DTM.BIEN_DOI, "1")
    loai, chu = _loi_cua()
    assert loai is pytest.fail.Exception and "kho riêng" in chu
    _ghi(tmp_path / THAT / "study_meta.json", "{}")
    assert DTM.ho_so_that(THAT) == tmp_path / THAT
    loai, chu = _loi_cua("khong_co.md")
    assert loai is AssertionError and "thiếu" in chu


# ───────────────────────── công cụ hỏi đúng kho ─────────────────────────
def test_moi_truong_git_chi_cho_de_tai_that_co_trong_kho_rieng(cay, monkeypatch, tmp_path):
    ex = cay.cay / "exports"
    assert HSR.moi_truong_git(ex / THAT / "G1_A2.md")["GIT_DIR"] == str(cay.kho)
    assert HSR.moi_truong_git(ex / GIA) is None and HSR.moi_truong_git(ex / DTM.C1A) is None
    _ghi(ex / GIA / "a.md", "lạc vào kho riêng\n")
    cay.commit("đề tài giả lập lạc vào kho riêng", f"exports/{GIA}/a.md")
    assert HSR.moi_truong_git(ex / GIA) is None
    monkeypatch.setenv(HSR.BIEN_KHO, str(tmp_path / "khong-co"))
    assert HSR.moi_truong_git(ex / THAT) is None


def test_so_khoa_tim_ban_khoa_o_kho_rieng(cay):
    out = cay.cay / "exports" / THAT
    c1, bam1 = cay.dau(), SK.noi_dung_khoa(out, "G1")[0]
    _ghi(cay.cay / DC, "đề cương bản 2\n")
    cay.commit("bản 2", DC)
    assert SK.noi_dung_khoa(out, "G1")[0] != bam1
    assert SK.tim_ban_khoa_trong_git(out, "G1", bam1) == c1
    assert SK.tim_ban_khoa_trong_git(out, "G1", "0" * 64) is None


def test_so_khoa_tim_ban_khoa_cu_o_kho_cong_khai(cay):
    """Bản khoá trước ngày tách chỉ có mã commit của kho công khai ⇒ vẫn phải tìm được."""
    out = cay.cay / "exports" / THAT
    _ghi(cay.cay / DC, "đề cương bản 0\n")
    bam0 = SK.noi_dung_khoa(out, "G1")[0]
    _git(cay.cay, "add", "-f", DC, META)
    _git(cay.cay, "commit", "-q", "-m", "bản 0 ở kho công khai")
    c0 = _git(cay.cay, "rev-parse", "HEAD").strip()
    assert SK.tim_ban_khoa_trong_git(out, "G1", bam0) == c0


def test_du_bao_khong_coi_viec_go_tron_ho_so_la_pha_khoa(cay):
    _git(cay.cay, "add", "-f", DC, META)
    _ghi(cay.cay / f"exports/{GIA}/G1_A2.md", "giả")
    _git(cay.cay, "add", "-f", f"exports/{GIA}/G1_A2.md")
    _git(cay.cay, "commit", "-q", "-m", "hồ sơ còn ở kho công khai")
    _git(cay.cay, "rm", "-q", "--cached", DC)
    assert SK.thay_doi(cay.cay, None) == {THAT: {"G1"}}  # gỡ một phần vẫn chấm
    _git(cay.cay, "rm", "-q", "--cached", META, f"exports/{GIA}/G1_A2.md")
    assert set(SK.thay_doi(cay.cay, None)) == {GIA}  # gỡ trọn: đề tài thật không chấm, đề tài khác vẫn chấm


def test_bo_nguon_tltk_khong_tinh_khi_ho_so_roi_kho(cay, monkeypatch):
    dc = f"exports/{THAT}/{SK.TEP_DE_CUONG_NOP.format(s=THAT)}"
    _ghi(cay.cay / dc, "x\n")
    monkeypatch.setattr(SK, "dinh_danh_tltk", lambda van: {"PMID 1"} if van else set())
    _git(cay.cay, "add", "-f", dc, META)
    _git(cay.cay, "commit", "-q", "-m", "có đề cương")
    _git(cay.cay, "rm", "-q", "--cached", dc)
    assert SK.nguon_bo_khoi_tltk(cay.cay, None).get(THAT)
    _git(cay.cay, "rm", "-q", "--cached", META)
    assert not SK.nguon_bo_khoi_tltk(cay.cay, None).get(THAT)


def test_giai_trinh_truy_ban_da_ky_o_ca_hai_kho(cay):
    import hashlib

    tep = cay.cay / DC
    _git(cay.cay, "add", "-f", DC)
    _git(cay.cay, "commit", "-q", "-m", "bản 1 ở kho công khai")
    chung = _git(cay.cay, "rev-parse", "HEAD").strip()
    _ghi(tep, "đề cương bản 2\n")
    rieng = cay.commit("bản 2", DC)
    kq = GT._truy_git(cay.cay, tep)
    b1, b2 = (hashlib.sha256(x.encode()).hexdigest() for x in ("đề cương bản 1\n", "đề cương bản 2\n"))
    assert kq[b1]["commit"] == chung[:8] and kq[b2]["commit"] == rieng[:8]
    assert GT._doc_blob(cay.cay, kq[b2]["blob"], tep) == "đề cương bản 2\n".encode()


def test_do_tuoi_hoi_kho_rieng(cay):
    nc = PF._NhanChungGit(cay.cay / "exports" / THAT)
    assert nc.goc == cay.cay.resolve() and nc.sach(cay.cay / DC)
    assert nc.commit_cuoi(cay.cay / DC)[0] == cay.dau()
    _ghi(cay.cay / DC, "đang sửa dở\n")
    assert not PF._NhanChungGit(cay.cay / "exports" / THAT).sach(cay.cay / DC)


def test_neo_xuyen_cong_van_thay_de_tai_that_ngoai_git(cay):
    assert NXC.de_tai_that(cay.cay) == []
    _ghi(cay.cay / f"exports/{THAT}/{NXC.TEP_DAC_TA}", "{}")
    assert NXC.de_tai_that(cay.cay) == [THAT]
