"""Kho công khai không chép nguyên văn hồ sơ đề tài thật (26/12/2026) — `tools/kiem_chep_ho_so.py`.

Khoá: (1) câu của hồ sơ nằm trong tệp sắp commit bị chặn dù đổi cách ngắt dòng, dấu câu, kiểu chữ, mã hoá; (2) so với
mọi phiên bản: bản cũ, bản nháp, bản trên đĩa chưa chụp; (3) chữ mẫu của bộ sinh và chữ của bài báo được trích không báo
oan, còn chú thích trong mã thì vẫn báo; (4) không đo được thì nói chưa đo, không xanh; (5) không in chữ của hồ sơ;
(6) hook và CI gọi thật. Mọi kho là kho tạm, câu «hồ sơ» là chuyện trồng rau tự đặt. Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import io
import json
import os
import shutil
import subprocess
import sys
import unicodedata
import zipfile
from pathlib import Path
from typing import List

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import ho_so_rieng as HSR  # noqa: E402
import kiem_chep_ho_so as KC  # noqa: E402

from tests import de_tai_mau as DTM  # noqa: E402

DC, SAP = f"exports/{DTM.BTM}/G1_A2.md", f"exports/{DTM.BTM}/G4_A5.md"
CAU = ("Nhóm làm vườn của trường chọn hai mươi luống cải ở khu đất phía đông, tưới mỗi sáng bằng nước giếng và ghi "
       "chiều cao cây vào sổ mỗi thứ sáu.")
CAU_CU = ("Bản đầu tiên định trồng cà chua trên sân thượng, che lưới đen suốt mùa hè rồi đếm số quả rụng dưới gốc vào "
          "chiều chủ nhật.")
CAU_MOI = ("Sổ tay tháng này đổi sang giống rau muống nước, thả bè tre giữa ao nhỏ sau nhà bếp và cắt ngọn cứ mười hai "
           "ngày một lần.")
BAI = ("Bui VH, Phan TK, Dang QL. Watering schedules and leaf growth of cabbage in small school gardens. "
       "J Gard. 2019;4:1-9.")
TU = CAU.replace(",", "").replace(".", "").split()


def _git(noi: Path, *args: str, env: dict | None = None) -> str:
    r = subprocess.run(["git", *args], cwd=str(noi), capture_output=True, text=True, encoding="utf-8",
                       env={**os.environ, **(env or {})})
    assert r.returncode == 0, (args, r.stderr)
    return r.stdout


class Kho:
    """Một kho công khai giả (cũng là cây chính có `exports/` bị bỏ qua) và kho riêng trần giả."""

    def __init__(self, goc: Path):
        self.cay, self.kho = goc / "cay", goc / "ho-so.git"

    def dung(self) -> None:
        goc = self.cay.parent
        _git(goc, "init", "-q", "--bare", "--template=", "-b", "main", str(self.kho))
        _git(goc, "init", "-q", "--template=", "-b", "chinh", str(self.cay))
        for d in (self.kho / "config", self.cay / ".git" / "config"):
            with d.open("a", encoding="utf-8", newline="\n") as f:
                f.write("[user]\n\temail = t@example.invalid\n\tname = t\n")
        self.dat(".gitignore", "/exports/\n")
        self.commit("nền")
        self.ho_so(DC, f"# ĐỀ CƯƠNG\n\n{CAU_CU}\n")
        self.ho_so(DC, f"# ĐỀ CƯƠNG\n\n{CAU}\n")

    def ghi(self, ten: str, noi: str | bytes) -> None:
        p = self.cay / ten
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(noi.encode("utf-8") if isinstance(noi, str) else noi)

    def dat(self, ten: str, noi: str | bytes) -> None:
        """Ghi một tệp của kho công khai rồi đưa vào chỉ mục."""
        self.ghi(ten, noi)
        _git(self.cay, "add", "--", ten)

    def commit(self, ly_do: str) -> None:
        _git(self.cay, "commit", "-q", "-m", ly_do)

    def ho_so(self, ten: str, noi: str, nhanh: str = "main", lam_lai: bool = False) -> None:
        """Ghi một tệp hồ sơ lên đĩa rồi lưu một phiên bản ở kho riêng; `lam_lai` ⇒ kho riêng chỉ còn phiên bản này."""
        self.ghi(ten, noi)
        env = {"GIT_DIR": str(self.kho), "GIT_WORK_TREE": str(self.cay), "GIT_INDEX_FILE": str(self.kho / "index")}
        if lam_lai:
            _git(self.cay, "read-tree", "--empty", env=env)
        _git(self.cay, "add", "-f", "--", ten, env=env)
        cha = [] if lam_lai else _git(self.kho, "for-each-ref", "--format=%(objectname)", "refs/heads/main").split()
        ma = _git(self.kho, "commit-tree", _git(self.cay, "write-tree", env=env).strip(),
                  *[y for x in cha for y in ("-p", x)], "-m", "bản").strip()
        _git(self.kho, "update-ref", f"refs/heads/{nhanh}", ma)

    def do(self, che_do: str = "--staged") -> int:
        return KC.main([che_do, "--repo", str(self.cay)])


@pytest.fixture(scope="module")
def khuon(tmp_path_factory) -> Path:
    goc = tmp_path_factory.mktemp("khuon")
    with pytest.MonkeyPatch.context() as m:
        for b in HSR._BIEN_GIT:
            m.delenv(b, raising=False)
        Kho(goc).dung()
    return goc


@pytest.fixture
def kho(khuon, tmp_path, monkeypatch) -> Kho:
    for b in (*HSR._BIEN_GIT, "GITHUB_ACTIONS"):
        monkeypatch.delenv(b, raising=False)
    shutil.copytree(khuon, tmp_path / "k")
    k = Kho(tmp_path / "k")
    _git(k.kho, "config", "ebm.cayChinh", str(k.cay))
    monkeypatch.setenv(HSR.BIEN_KHO, str(k.kho))
    monkeypatch.setattr(KC, "BASE", k.cay)  # chữ mẫu lấy ở kho giả, không băm cả repo thật
    return k


def _sach(k: Kho, capsys) -> None:
    ma, ra = k.do(), capsys.readouterr().out
    assert ma == 0 and "🟢" in ra, ra


# ───────────────────────── câu của hồ sơ bị chặn ─────────────────────────
def test_chan_va_khong_in_chu_cua_ho_so(kho, capsys):
    kho.dat("audit/goi.md", f"# Gói\n\nCâu cần quyết:\n{CAU}\n")
    assert kho.do() == 1
    ra = capsys.readouterr().out
    assert "audit/goi.md:4 ·" in ra and DTM.BTM in ra and f"{len(TU)} từ trùng" in ra
    assert not [i for i in range(len(TU) - 2) if " ".join(TU[i:i + 3]).lower() in ra.lower()]


@pytest.mark.parametrize("noi", [
    "\n".join(" ".join(CAU.split()[i:i + 4]) for i in range(0, 32, 4)),
    "> " + CAU.replace("luống cải", "**luống cải**").replace("mỗi sáng", "«mỗi sáng»"),
    json.dumps({"cau": CAU}),
    CAU.upper(),
    unicodedata.normalize("NFD", CAU),
    'CAU = ("' + CAU[:40] + '"\n       "' + CAU[40:] + '")\n',
    "đoạn trước " + CAU.replace(" ", "  ") + " đoạn sau",
], ids=["ngat-dong", "dinh-dang", "json-u", "chu-hoa", "nfd", "chuoi-ngat", "nhieu-cach"])
def test_doi_hinh_thuc_van_bi_chan(kho, noi):
    kho.dat("tests/mau.txt", noi)
    assert kho.do() == 1


def test_viet_lai_va_trich_ngan_thi_qua(kho, capsys):
    kho.dat("a.md", "Tổ làm vườn chọn hai mươi luống cải phía đông, tưới buổi sáng, đo chiều cao cây mỗi tuần.\n")
    kho.dat("b.md", " ".join(TU[:KC.DAI - 1]) + "\n")
    _sach(kho, capsys)
    kho.dat("b.md", " ".join(TU[:KC.DAI]) + "\n")
    assert kho.do() == 1


def test_tep_word_dang_commit_duoc_doc(kho):
    goi = io.BytesIO()
    with zipfile.ZipFile(goi, "w") as z:
        z.writestr("word/document.xml", f"<w:p><w:t>{CAU[:50]}</w:t><w:t>{CAU[50:]}</w:t></w:p>")
    kho.dat("don.docx", goi.getvalue())
    assert kho.do() == 1


# ───────────────────────── so với mọi phiên bản ─────────────────────────
def test_ban_cu_ban_nhap_va_ban_tren_dia(kho, capsys):
    kho.dat("cu.md", CAU_CU)
    assert kho.do() == 1
    kho.dat("cu.md", "không có gì\n")
    kho.dat("moi.md", CAU_MOI)
    _sach(kho, capsys)
    kho.ghi(DC, f"{CAU}\n{CAU_MOI}\n")  # đã sửa trên đĩa, chưa chụp vào kho riêng
    assert kho.do() == 1
    kho.ghi(DC, f"# ĐỀ CƯƠNG\n\n{CAU}\n")
    _sach(kho, capsys)
    kho.ghi(SAP, CAU_MOI)  # tệp mới trên đĩa, kho riêng chưa có
    assert kho.do() == 1
    kho.ghi(SAP, "trống\n")
    _sach(kho, capsys)
    kho.ho_so(SAP, CAU_MOI, nhanh="nhap")
    kho.ghi(SAP, "trống\n")  # chỉ còn ở nhánh nháp
    assert kho.do() == 1


def test_ban_bam_luu_san_dung_lai_noi_tiep_va_bo_khi_khong_con_dung(kho, monkeypatch, capsys):
    kho.dat("cu.md", CAU_CU)
    kho.dat("moi.md", CAU_MOI)
    goc, doc = KC.doc_blob, []

    def dem(kho_git, ma):
        doc.extend(ma if "--git-dir" in kho_git else [])
        return goc(kho_git, ma)

    monkeypatch.setattr(KC, "doc_blob", dem)
    assert kho.do() == 1 and len(doc) == 2 and "🔴 1 đoạn" in capsys.readouterr().out
    assert kho.do() == 1 and len(doc) == 2  # không đọc lại hồ sơ khi kho riêng không đổi
    kho.ho_so(SAP, CAU_MOI)
    capsys.readouterr()
    assert kho.do() == 1 and len(doc) == 3 and "🔴 2 đoạn" in capsys.readouterr().out
    (kho.kho / "kiem-chep" / "lich-su.bin").write_bytes(b"hong" * 2)
    assert kho.do() == 1 and len(doc) == 6  # tệp lưu sẵn hỏng ⇒ băm lại từ đầu
    capsys.readouterr()
    (kho.cay / SAP).unlink()
    kho.ho_so(DC, f"{CAU}\n", lam_lai=True)  # nhánh không nối tiếp bản đã băm: hai câu kia không còn ở hồ sơ nào
    _sach(kho, capsys)
    monkeypatch.setattr(KC, "_ban", lambda: "công cụ đã đổi")
    assert kho.do() == 0 and len(doc) == 8


# ───────────────────────── chữ không phải của đề tài ─────────────────────────
MA_NGUON = 'def in_ra():\n    return ("' + CAU[:60] + '"\n            "' + CAU[60:] + '")\n'


def test_chu_mau_cua_bo_sinh_da_co_o_head_thi_khong_bao(kho, capsys):
    kho.dat("tools/sinh.py", MA_NGUON)
    assert kho.do() == 1  # câu mới viết vào bộ sinh mà hồ sơ đã có trước là chép từ hồ sơ sang
    kho.commit("bộ sinh in câu này vào mọi đề tài")
    capsys.readouterr()
    kho.dat("audit/goi.md", CAU)
    _sach(kho, capsys)


@pytest.mark.parametrize("ten,ma", [
    ("tools/a.py", f"x = 1  # {CAU}\n"),
    ("tools/a.py", f'def f():\n    """{CAU}"""\n    return 1\n'),
    ("tools/test_a.py", MA_NGUON),
    ("tests/mau_a.py", MA_NGUON),
], ids=["chu-thich", "docstring", "phep-thu-o-tools", "phep-thu"])
def test_chu_thich_docstring_va_phep_thu_khong_phai_chu_mau(kho, ten, ma):
    kho.dat(ten, ma)
    kho.commit("có sẵn ở HEAD")
    kho.dat("audit/goi.md", CAU)
    assert kho.do() == 1


def test_chi_dem_tu_rieng_ngoai_chu_mau(kho, capsys):
    kho.dat("tools/khung.py", f'KHUNG = "{" ".join(TU[:-KC.RIENG])}"\n')
    kho.commit("khung chung")
    kho.dat("a.md", CAU)
    assert kho.do() == 1 and f"{len(TU)} từ trùng, {KC.RIENG} từ riêng" in capsys.readouterr().out
    kho.dat("tools/khung.py", f'KHUNG = "{" ".join(TU[:1 - KC.RIENG])}"\n')
    kho.dat("a.md", "tạm\n")
    kho.commit("khung chung dài thêm một từ")
    kho.dat("a.md", CAU)
    _sach(kho, capsys)


def test_bai_bao_duoc_trich_khong_phai_chu_cua_de_tai(kho, capsys):
    trich = f"Theo Bui VH và cộng sự (2019), {CAU[0].lower()}{CAU[1:]}"
    kho.ho_so(DC, f"# ĐỀ CƯƠNG\n\n{trich}\n\n## TÀI LIỆU THAM KHẢO\n\n1. {BAI}\n{CAU_MOI}\n\n## PHỤ LỤC\n\nmột\n")
    kho.dat("tltk.md", f"{BAI}\n{CAU_MOI}\n")
    _sach(kho, capsys)
    kho.dat("cau.md", trich)  # câu của đề tài có trích dẫn vẫn là câu của đề tài
    assert kho.do() == 1


def test_tieu_de_hang_tieu_de_bang_va_loi_bac_si_khong_tinh(kho, capsys):
    cac = [f"## {CAU}\n\nmột\n\n{CAU}\n", f"| {' | '.join(TU)} |\n|---|\n", f"Căn cứ: bác sĩ dặn «{CAU}» hôm trước.\n",
           f'{{\n"loi_bac_si": "{CAU}",\n"khac": 1\n}}\n']
    kho.dat("a.md", CAU)
    for noi in cac:
        kho.ho_so(DC, noi, lam_lai=True)
        _sach(kho, capsys)
    for noi in (f"một\n{CAU}\n", f"| {' | '.join(TU)} |\n| một |\n", f"Căn cứ: sổ tay ghi «{CAU}» hôm trước.\n",
                f'{{\n"mo_ta": "{CAU}",\n"khac": 1\n}}\n'):
        kho.ho_so(DC, noi, lam_lai=True)
        assert kho.do() == 1, noi


def test_ten_bien_va_so_khong_phai_mach_van(kho, capsys):
    bien = ", ".join(f'"bien_so_{i}"' for i in range(30))
    so = " ".join(str(i) for i in range(40, 80))
    kho.ho_so(SAP, f"[{bien}]\n{so}\n")
    kho.dat("a.json", f"[{bien}]\n{so}\n")
    _sach(kho, capsys)


# ───────────────────────── phần đang commit ─────────────────────────
def test_staged_chi_xet_dong_them_con_tat_ca_xet_moi_tep(kho, capsys):
    kho.dat("cu.md", f"{CAU}\n\nmột\n")
    kho.commit("câu đã có từ trước")
    kho.dat("cu.md", f"{CAU}\n\nhai\n")
    _sach(kho, capsys)
    assert kho.do("--tat-ca") == 1 and "cu.md:1 ·" in capsys.readouterr().out
    kho.dat("cu.md", f"{CAU[:-1]}\n\nhai\n")  # sửa đúng dòng có câu
    assert kho.do() == 1


def test_nhanh_dang_gop_vao_cung_la_chu_mau(kho, capsys):
    kho.dat("x.md", "một\n")
    kho.commit("x")
    _git(kho.cay, "checkout", "-q", "-b", "khac")
    kho.dat("tools/sinh.py", MA_NGUON)
    kho.dat("x.md", "hai\n")
    kho.commit("bộ sinh ở nhánh kia")
    _git(kho.cay, "checkout", "-q", "chinh")
    kho.dat("x.md", "ba\n")
    kho.commit("x khác")
    assert subprocess.run(["git", "merge", "-q", "khac"], cwd=kho.cay, capture_output=True).returncode == 1
    kho.dat("x.md", "bốn\n")  # gỡ xung đột rồi `git commit`: hook thấy mọi dòng của nhánh kia là dòng thêm
    _sach(kho, capsys)


def test_doc_chi_muc_tam_cua_git_commit_a(kho, tmp_path, monkeypatch, capsys):
    kho.dat("a.md", "một\n")
    kho.commit("a")
    kho.ghi("a.md", CAU)
    _sach(kho, capsys)
    tam = tmp_path / "chi-muc-tam"
    tam.write_bytes((kho.cay / ".git" / "index").read_bytes())
    _git(kho.cay, "add", "--", "a.md", env={"GIT_INDEX_FILE": str(tam)})
    monkeypatch.setenv("GIT_INDEX_FILE", str(tam))  # như hook của `git commit -a` và `git commit <tệp>`
    assert kho.do() == 1


# ───────────────────────── không đo được ≠ sạch ─────────────────────────
def test_khong_co_kho_rieng_la_chua_do(kho, monkeypatch, tmp_path, capsys):
    kho.dat("a.md", CAU)
    monkeypatch.setenv(HSR.BIEN_KHO, str(tmp_path / "khong-co"))
    assert kho.do("--tat-ca") == 2
    ra = capsys.readouterr().out
    assert ra.startswith("⚪ CHƯA ĐO ĐƯỢC") and "🟢" not in ra
    monkeypatch.setenv("GITHUB_ACTIONS", "true")
    assert kho.do("--tat-ca") == 2 and capsys.readouterr().out.startswith("::warning title=")


def test_kho_rieng_rong_hoac_khong_phai_repo_la_chua_do(kho, tmp_path, monkeypatch, capsys):
    kho.dat("a.md", CAU)
    assert KC.main(["--staged", "--repo", str(tmp_path)]) == 2
    rong = tmp_path / "rong.git"
    _git(tmp_path, "init", "-q", "--bare", "-b", "main", str(rong))
    monkeypatch.setenv(HSR.BIEN_KHO, str(rong))
    assert kho.do() == 2 and "🟢" not in capsys.readouterr().out
    cay = _git(rong, "hash-object", "-t", "tree", "-w", "/dev/null" if os.name != "nt" else "NUL").strip()
    _git(rong, "config", "user.email", "t@example.invalid")
    _git(rong, "config", "user.name", "t")
    _git(rong, "update-ref", "refs/heads/main", _git(rong, "commit-tree", cay, "-m", "rỗng").strip())
    assert kho.do() == 2 and "🟢" not in capsys.readouterr().out


def test_chay_song_song_va_tuan_tu_cho_cung_ket_qua():
    viec = [list(range(n)) for n in range(5)]
    assert KC._chia(len, viec) == [0, 1, 2, 3, 4] and KC._chia(len, viec[:1]) == [0]


def test_chu_mau_py_bo_chu_thich_giu_chuoi():
    ma = ('"""mô tả đầu tệp"""\nX = "chữ ấy"  # ghi chú Đ\n\n\ndef f():\n    \'\'\'mô tả\n    hàm\'\'\'\n'
          '    y = f"đây {X} kia"\n    return ("một "\n            "hai")\n')
    ra = KC.chu_mau_py(ma)
    assert "chữ ấy" in ra and "một hai" in ra and "đây " in ra and " kia" in ra
    assert not [x for x in ("mô tả", "ghi chú", "hàm") if x in ra]
    assert KC.chu_mau_py("def (") == ""


# ───────────────────────── có người gọi thật ─────────────────────────
def _dong(ten: str) -> List[str]:
    dong = [x.strip() for x in (ROOT / ten).read_text(encoding="utf-8").splitlines()]
    return [x for x in dong if x and not x.startswith("#")]


def test_pre_commit_goi_chot_tren_dong_thi_hanh():
    th = _dong(".githooks/pre-commit")
    i = th.index("python3 tools/kiem_chep_ho_so.py --staged")
    assert th[i - 1] == "if [ -f tools/kiem_chep_ho_so.py ]; then"
    assert th[i + 1: i + 3] == ["MA_CHEP=$?", 'if [ "$MA_CHEP" -eq 1 ]; then']
    assert th[i + 3:].index("exit 1") < th[i + 3:].index('elif [ "$MA_CHEP" -ne 0 ]; then')


def test_ci_goi_chot_va_khong_nuot_ma_1():
    assert "run: $PYTHON tools/kiem_chep_ho_so.py --tat-ca || [ \"$?\" -eq 2 ]" in _dong(
        ".github/workflows/offline-ci.yml")
