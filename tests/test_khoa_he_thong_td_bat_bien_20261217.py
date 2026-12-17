"""Mục kiểm soát thay đổi (TD) đã commit KHÔNG được sửa tại chỗ — chốt theo LỊCH SỬ GIT (17/12/2026).

Sự cố thật 17/12/2026: commit 4d9496ab (nhánh yk #693) sửa tại chỗ mục TD-20261216-v1-61 sau khi mục đã ghi vết — thêm
`config/phan_cong_cong_cu.json` vào `tep` (sổ 38 tệp, vết 37). Chốt đối chiếu vết (`doi_chieu_vet`) chỉ chạy được ở cây
chính vì vết `qms/VET_KIEM_TOAN.jsonl` là hồ sơ ngoài git ⇒ CI của #693 xanh, khoá hệ thống 🔴 sau khi gộp (a0373cda).
`khoa_he_thong.py bat-bien-td` lấy chuẩn so từ chính lịch sử git nên chạy được ở CI (lịch sử đầy đủ) và pre-commit.

Chốt ở đây:
  (a) sửa tại chỗ `phien_ban` / `tep` (kể cả chỉ đổi thứ tự) / `ly_do` của mục đã commit — ở mảng cũ lẫn tệp mục ⇒ 🔴,
      in mã TD, commit gốc và commit đã sửa; thêm TD MỚI ⇒ 🟢; xoá mục đã commit ⇒ 🔴;
  (b) đúng hình sự cố: mục được thêm rồi sửa TRONG PR trước khi gộp ⇒ 🔴 trên commit gộp (như CI của PR); không
      sửa ⇒ 🟢;
  (c) các ca lịch sử thật không phải sửa tại chỗ không báo đỏ giả: hai nhánh cùng cấp một mã, khi gộp chọn một bản
      (TD-20261215-v1-39); đổi mã trên nhánh trước khi gộp (TD-20261215-v1-41 → 46); gộp ra nội dung mới vẫn 🔴;
  (d) pre-commit (`--staged`) đọc CHỈ MỤC: sửa đã stage ⇒ 🔴 «chi_muc»; sửa chỉ ở cây làm việc không chặn commit;
  (e) lịch sử nông / không phải repo git ⇒ ⚪ CHUA_DO (mã 2), không bao giờ xanh;
  (f) dây nối: pre-commit gọi chốt trên DÒNG THI HÀNH và chặn ở mã 1; CI có một làn lấy đủ lịch sử chạy `--rev HEAD`.
Ngoại tuyến; chỉ dùng tmp_path (git cục bộ, không mạng).
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import khoa_he_thong as KH  # noqa: E402

pytestmark = pytest.mark.skipif(shutil.which("git") is None, reason="chốt đọc lịch sử git — cần git")

MA_CU = "TD-20261216-v1-01"      # mục ở mảng cũ `thay_doi` của tệp khoá
MA_TEP = "TD-20261217-v1-02"     # mục dạng một tệp


def _git(goc: Path, *a: str, kiem: bool = True) -> subprocess.CompletedProcess:
    lenh = ["git", "-C", str(goc), "-c", "user.name=kiem-thu", "-c", "user.email=kiem-thu@example.invalid",
            "-c", "commit.gpgsign=false", "-c", "core.autocrlf=false", *a]
    return subprocess.run(lenh, capture_output=True, text=True, encoding="utf-8", errors="replace", check=kiem,
                          timeout=60)


def _muc(ma: str, ly_do: str = "sửa công cụ a sau khoá hệ thống", tep=("tools/a.py", "tests/test_a.py")) -> dict:
    return {"ma": ma, "phien_ban": 1, "luc": "2026-12-17T00:00:00Z", "ly_do": ly_do, "tep": list(tep),
            "can_cu": [{"loai": "pr", "gia_tri": "yk#1"}], "capa": None,
            "tac_nhan": {"vai": "he_thong", "ma": "khoa_he_thong"}}


def _ghi(p: Path, d) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")


def _ghi_tep_muc(goc: Path, m: dict) -> Path:
    p = goc / KH.THU_MUC_THAY_DOI / f"{m['ma']}.json"
    _ghi(p, m)
    return p


def _sua_mang(goc: Path, fn) -> None:
    p = goc / KH.TEP_KHOA
    bk = json.loads(p.read_text(encoding="utf-8"))
    fn(bk["thay_doi"])
    _ghi(p, bk)


def _sua_tep_muc(goc: Path, ma: str, fn) -> None:
    p = goc / KH.THU_MUC_THAY_DOI / f"{ma}.json"
    m = json.loads(p.read_text(encoding="utf-8"))
    fn(m)
    _ghi(p, m)


def _commit(goc: Path, thong_diep: str) -> str:
    _git(goc, "add", "-A")
    _git(goc, "commit", "-q", "-m", thong_diep)
    return _git(goc, "rev-parse", "HEAD").stdout.strip()


def _gop(goc: Path, nhanh: str, *them: str) -> str:
    """Gộp như GitHub (commit gộp, cha đầu = nhánh nền)."""
    _git(goc, "merge", "-q", "--no-ff", "--no-edit", *them, nhanh)
    return _git(goc, "rev-parse", "HEAD").stdout.strip()


@pytest.fixture()
def goc(tmp_path):
    """Repo git: nhánh nền `nen` đã có khoá v1 + một mục ở mảng cũ + một tệp mục, đã commit."""
    g = tmp_path / "repo"
    (g / "tools").mkdir(parents=True)
    _git(g, "init", "-q")
    _git(g, "checkout", "-q", "-b", "nen")
    _ghi(g / KH.TEP_KHOA, {"schema": KH.SCHEMA, "phien_ban": [{"so": 1}], "thay_doi": [_muc(MA_CU)]})
    _ghi_tep_muc(g, _muc(MA_TEP, "thêm chốt b", ("tools/b.py", "tests/test_b.py")))
    (g / "tools" / "a.py").write_text("x = 1\n", encoding="utf-8", newline="\n")
    _commit(g, "khoá hệ thống v1 + hai mục TD")
    return g


def _kiem(goc: Path, nguon: str = "rev") -> dict:
    return KH.kiem_bat_bien_td(goc, nguon=nguon, rev="HEAD")


def _ma_lech(kq: dict) -> list:
    return [x["ma"] for x in kq.get("lech") or []]


# ═════════════════════════════════ (a) sửa tại chỗ · thêm mới · xoá ════════════════════════════════
def test_so_chua_sua_la_sach(goc):
    kq = _kiem(goc)
    assert kq["trang_thai"] == "SACH" and kq["tt"] == KH.XANH, kq["chi_tiet"]
    assert kq["tong"] == 2


@pytest.mark.parametrize("truong, sua", [
    ("phien_ban", lambda m: m.__setitem__("phien_ban", 2)),
    ("tep", lambda m: m["tep"].append("config/phan_cong_cong_cu.json")),     # đúng hình 4d9496ab
    ("tep", lambda m: m["tep"].reverse()),                                     # chỉ đổi thứ tự cũng là sửa
    ("ly_do", lambda m: m.__setitem__("ly_do", m["ly_do"] + " (bổ sung)")),
])
@pytest.mark.parametrize("o", ["mang_cu", "tep_muc"])
def test_sua_tai_cho_muc_da_commit_la_do(goc, o, truong, sua):
    goc_sha = _git(goc, "rev-parse", "HEAD").stdout.strip()
    if o == "mang_cu":
        _sua_mang(goc, lambda ds: sua(ds[0]))
        ma = MA_CU
    else:
        _sua_tep_muc(goc, MA_TEP, sua)
        ma = MA_TEP
    sha = _commit(goc, f"sửa tại chỗ {ma}")
    kq = _kiem(goc)
    assert kq["trang_thai"] == "HONG" and kq["tt"] == KH.DO, kq["chi_tiet"]
    lech = {x["ma"]: x for x in kq["lech"]}
    assert set(lech) == {ma}
    assert lech[ma]["truong"] == [truong]
    assert lech[ma]["goc"] == [goc_sha[:8]] and lech[ma]["sua"] == [sha[:8]]
    assert any(ma in c and goc_sha[:8] in c and sha[:8] in c and "TD MỚI" in c for c in kq["chi_tiet"])


def test_them_td_moi_la_xanh(goc):
    _ghi_tep_muc(goc, _muc("TD-20261217-v1-03", "thay đổi phát sinh sau ghi bằng TD mới", ("tools/a.py",)))
    assert _kiem(goc, "cay")["moi"] == 1          # chưa commit: mục mới chưa vào nhánh nền
    _commit(goc, "TD mới")
    kq = _kiem(goc)
    assert kq["trang_thai"] == "SACH", kq["chi_tiet"]
    assert kq["tong"] == 3


@pytest.mark.parametrize("o", ["mang_cu", "tep_muc"])
def test_xoa_muc_da_commit_la_do(goc, o):
    if o == "mang_cu":
        _sua_mang(goc, lambda ds: ds.clear())
        ma = MA_CU
    else:
        (goc / KH.THU_MUC_THAY_DOI / f"{MA_TEP}.json").unlink()
        ma = MA_TEP
    _commit(goc, f"xoá {ma}")
    kq = _kiem(goc)
    assert kq["trang_thai"] == "HONG"
    assert [x["truong"] for x in kq["lech"] if x["ma"] == ma] == [["xoa"]]


def test_tra_ve_dung_ban_goc_thi_het_do(goc):
    # Đúng đường vá dữ liệu của yk #707: trả mục về nguyên bản gốc ⇒ xanh lại (so HEAD với bản gốc, không với từng
    # bước sửa).
    _sua_mang(goc, lambda ds: ds[0]["tep"].append("config/x.json"))
    _commit(goc, "sửa tại chỗ")
    assert _kiem(goc)["trang_thai"] == "HONG"
    _sua_mang(goc, lambda ds: ds[0]["tep"].remove("config/x.json"))
    _commit(goc, "trả về bản gốc")
    assert _kiem(goc)["trang_thai"] == "SACH"


def test_truong_ngoai_ba_truong_bat_bien_khong_tinh(goc):
    _sua_tep_muc(goc, MA_TEP, lambda m: m.__setitem__("can_cu", [{"loai": "pr", "gia_tri": "yk#2"}]))
    _commit(goc, "bổ sung căn cứ")
    assert _kiem(goc)["trang_thai"] == "SACH"


# ═════════════════════════════════ (b) đúng hình sự cố: sửa trong PR trước khi gộp ══════════════════
@pytest.mark.parametrize("sua_trong_pr", [True, False])
def test_muc_them_roi_sua_trong_pr_bi_bat_tren_commit_gop(goc, sua_trong_pr):
    ma = "TD-20261216-v1-61"
    _git(goc, "checkout", "-q", "-b", "pr", "nen")
    _ghi_tep_muc(goc, _muc(ma, "phạm vi mọi loại nghiên cứu 3/23", ("tools/a.py",)))
    ghi = _commit(goc, f"kiểm-soát-thay-đổi: {ma}")                   # eabf7ade
    (goc / "tools" / "a.py").write_text("x = 2\n", encoding="utf-8", newline="\n")
    if sua_trong_pr:
        _sua_tep_muc(goc, ma, lambda m: m["tep"].append("config/phan_cong_cong_cu.json"))
    sua = _commit(goc, "sửa thêm trong PR")                            # 4d9496ab
    _git(goc, "checkout", "-q", "nen")
    _gop(goc, "pr")                                                    # a0373cda / refs/pull/N/merge của CI
    kq = _kiem(goc)
    if not sua_trong_pr:
        assert kq["trang_thai"] == "SACH", kq["chi_tiet"]
        return
    assert kq["trang_thai"] == "HONG", kq["chi_tiet"]
    x = next(x for x in kq["lech"] if x["ma"] == ma)
    assert x["goc"] == [ghi[:8]] and x["sua"] == [sua[:8]] and x["truong"] == ["tep"]


def test_sua_muc_cua_nhanh_nen_trong_pr_sau_bi_bat(goc):
    _git(goc, "checkout", "-q", "-b", "pr2", "nen")
    _sua_mang(goc, lambda ds: ds[0].__setitem__("ly_do", "lý do viết lại"))
    sua = _commit(goc, "PR sau sửa mục của nền")
    _git(goc, "checkout", "-q", "nen")
    _gop(goc, "pr2")
    x = next(x for x in _kiem(goc)["lech"] if x["ma"] == MA_CU)
    assert x["truong"] == ["ly_do"] and sua[:8] in x["sua"]


# ═════════════════════════════════ (c) ca lịch sử thật không phải sửa tại chỗ ══════════════════════
def test_hai_nhanh_cung_ma_gop_chon_mot_ban_khong_do_gia(goc):
    # TD-20261215-v1-39: hai phiên cấp CÙNG mã cho hai mục khác nhau; gộp chọn một bản (2f8e2671), bản kia cấp lại mã
    # mới (TD-20261216-v1-43). Bên bị thay là mục KHÁC cùng mã, không phải dòng dõi của mục được giữ.
    ma, ma_moi = "TD-20261215-v1-39", "TD-20261216-v1-43"
    _git(goc, "checkout", "-q", "-b", "pr-a", "nen")
    _ghi_tep_muc(goc, _muc(ma, "QT-08/QT-09 + gói ký chờ dữ kiện", ("tools/a.py",)))
    _commit(goc, "pr-a")
    _git(goc, "checkout", "-q", "-b", "pr-b", "nen")
    _ghi_tep_muc(goc, _muc(ma, "KTC trung gian bootstrap theo cụm", ("tools/b.py",)))
    _commit(goc, "pr-b")
    _git(goc, "checkout", "-q", "pr-a")
    _git(goc, "merge", "-q", "--no-ff", "--no-edit", "-X", "ours", "pr-b")
    _ghi_tep_muc(goc, _muc(ma_moi, "KTC trung gian bootstrap theo cụm", ("tools/b.py",)))
    _commit(goc, "cấp lại mã cho mục của pr-b")
    _git(goc, "checkout", "-q", "nen")
    _gop(goc, "pr-a")
    kq = _kiem(goc)
    assert kq["trang_thai"] == "SACH", kq["chi_tiet"]


def test_gop_ra_noi_dung_moi_khong_trung_cha_nao_la_do(goc):
    # Đối chứng của ca trên: commit gộp tự viết ra nội dung thứ ba ⇒ là sửa tại chỗ.
    ma = "TD-20261215-v1-39"
    _git(goc, "checkout", "-q", "-b", "pr-a", "nen")
    _ghi_tep_muc(goc, _muc(ma, "bản A của mục", ("tools/a.py",)))
    _commit(goc, "pr-a")
    _git(goc, "checkout", "-q", "-b", "pr-b", "nen")
    _ghi_tep_muc(goc, _muc(ma, "bản B của mục", ("tools/b.py",)))
    _commit(goc, "pr-b")
    _git(goc, "checkout", "-q", "pr-a")
    _git(goc, "merge", "-q", "--no-ff", "--no-edit", "-X", "ours", "pr-b")
    _sua_tep_muc(goc, ma, lambda m: m.__setitem__("ly_do", "bản C trộn từ A và B"))
    _git(goc, "add", "-A")
    _git(goc, "commit", "-q", "--amend", "--no-edit")
    _git(goc, "checkout", "-q", "nen")
    _gop(goc, "pr-a")
    kq = _kiem(goc)
    assert kq["trang_thai"] == "HONG" and ma in _ma_lech(kq), kq["chi_tiet"]


def test_doi_ma_tren_nhanh_truoc_khi_gop_khong_tinh_la_xoa(goc):
    # TD-20261215-v1-41 → TD-20261216-v1-46 (e811f0ed): đổi mã trên nhánh PR, mã cũ chưa từng vào nhánh nền.
    _git(goc, "checkout", "-q", "-b", "pr", "nen")
    _ghi_tep_muc(goc, _muc("TD-20261215-v1-41", "khoá cổng ổn định", ("tools/a.py",)))
    _commit(goc, "mã 41")
    (goc / KH.THU_MUC_THAY_DOI / "TD-20261215-v1-41.json").unlink()
    _ghi_tep_muc(goc, _muc("TD-20261216-v1-46", "khoá cổng ổn định", ("tools/a.py",)))
    _commit(goc, "đổi sang mã 46")
    _git(goc, "checkout", "-q", "nen")
    _gop(goc, "pr")
    kq = _kiem(goc)
    assert kq["trang_thai"] == "SACH", kq["chi_tiet"]


# ═════════════════════════════════ (d) pre-commit đọc chỉ mục ═════════════════════════════════════
def test_staged_bat_sua_da_stage(goc):
    _sua_tep_muc(goc, MA_TEP, lambda m: m.__setitem__("phien_ban", 2))
    assert _kiem(goc, "chi_muc")["trang_thai"] == "SACH"          # chưa stage ⇒ commit này không mang sửa
    kq_cay = _kiem(goc, "cay")
    assert kq_cay["trang_thai"] == "HONG" and kq_cay["lech"][0]["sua"] == ["cay_lam_viec"]
    _git(goc, "add", "-A")
    kq = _kiem(goc, "chi_muc")
    assert kq["trang_thai"] == "HONG" and kq["lech"][0]["sua"] == ["chi_muc"], kq["chi_tiet"]


def test_staged_them_moi_la_xanh(goc):
    _ghi_tep_muc(goc, _muc("TD-20261217-v1-03", "mục mới của commit đang làm", ("tools/a.py",)))
    _git(goc, "add", "-A")
    kq = _kiem(goc, "chi_muc")
    assert kq["trang_thai"] == "SACH" and kq["moi"] == 1, kq["chi_tiet"]


def test_tep_muc_hong_hoac_doi_ten_la_do(goc):
    (goc / KH.THU_MUC_THAY_DOI / "TD-20261217-v1-09.json").write_text("{", encoding="utf-8", newline="\n")
    _ghi(goc / KH.THU_MUC_THAY_DOI / "TD-20261217-v1-10.json", _muc("TD-20261217-v1-11"))
    kq = _kiem(goc, "cay")
    assert kq["trang_thai"] == "HONG"
    assert sum("v1-09" in c or "v1-10" in c for c in kq["chi_tiet"]) == 2


# ═════════════════════════════════ (e) không đo được ⇒ ⚪ ═══════════════════════════════════════════
def test_lich_su_nong_la_chua_do(goc, tmp_path):
    nong = tmp_path / "nong"
    r = subprocess.run(["git", "clone", "-q", "--depth", "1", "--branch", "nen", goc.resolve().as_uri(), str(nong)],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
    assert r.returncode == 0, r.stderr
    kq = KH.kiem_bat_bien_td(nong, nguon="rev")
    assert kq["trang_thai"] == "CHUA_DO" and kq["tt"] == KH.CHUA_DO_TT
    assert any("NÔNG" in c for c in kq["chi_tiet"])
    assert KH.main(["bat-bien-td", "--goc", str(nong), "--rev", "HEAD"]) == 2


def test_khong_phai_repo_git_la_chua_do(tmp_path):
    (tmp_path / "tools").mkdir()
    assert KH.kiem_bat_bien_td(tmp_path, nguon="cay")["trang_thai"] == "CHUA_DO"


def test_ma_thoat_cli(goc, capsys):
    assert KH.main(["bat-bien-td", "--goc", str(goc), "--rev", "HEAD"]) == 0
    _sua_mang(goc, lambda ds: ds[0]["tep"].append("config/x.json"))
    _commit(goc, "sửa tại chỗ")
    assert KH.main(["bat-bien-td", "--goc", str(goc), "--rev", "HEAD"]) == 1
    assert MA_CU in capsys.readouterr().out
    assert KH.main(["bat-bien-td", "--goc", str(goc), "--staged", "--rev", "HEAD"]) == 3
    assert KH.main(["bat-bien-td", "--goc", str(goc), "--json"]) == 1
    assert json.loads(capsys.readouterr().out)["trang_thai"] == "HONG"


# ═════════════════════════════════ (f) dây nối pre-commit + CI ══════════════════════════════════════
def _dong_thi_hanh(van_ban: str) -> list:
    return [d for d in van_ban.splitlines() if d.strip() and not d.lstrip().startswith("#")]


def test_pre_commit_goi_chot_tren_dong_thi_hanh_va_chan_ma_1():
    d = (ROOT / ".githooks" / "pre-commit").read_text(encoding="utf-8")
    dong = _dong_thi_hanh(d)
    i = dong.index("  python3 tools/khoa_he_thong.py bat-bien-td --staged")
    khoi = dong[i:i + 6]
    assert khoi[1] == "  MA_TD=$?" and khoi[2] == '  if [ "$MA_TD" -eq 1 ]; then'
    assert any(x.strip() == "exit 1" for x in dong[i:i + 8]), "mã 1 phải CHẶN commit"
    assert dong.index("exit 0") > i, "chốt phải nằm trước lệnh thoát cuối"


def test_ci_mot_lan_lay_du_lich_su_va_chay_chot_rev_head():
    d = (ROOT / ".github" / "workflows" / "offline-ci.yml").read_text(encoding="utf-8")
    job = d[d.index("\n  offline-hermetic-tests:\n"):d.index("\n  ci-ok:\n")]
    thi_hanh = "\n".join(_dong_thi_hanh(job))
    assert len(re.findall(r"(?m)^            lich_su_day_du: true$", thi_hanh)) == 1, "đúng một làn lấy đủ lịch sử"
    assert "          fetch-depth: ${{ matrix.lich_su_day_du && '0' || '1' }}" in thi_hanh.splitlines()
    buoc = re.search(r"(?m)^      - name: Bất biến mục kiểm soát thay đổi.*\n        if: \$\{\{ matrix\.lich_su_day_du "
                     r"\}\}\n        run: \$PYTHON tools/khoa_he_thong\.py bat-bien-td --rev HEAD$", thi_hanh)
    assert buoc, "thiếu bước CI chạy chốt trên làn có lịch sử đầy đủ"
    assert thi_hanh.index("bat-bien-td --rev HEAD") < thi_hanh.index("bash scripts/run_offline_ci.sh")
