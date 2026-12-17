"""Mục kiểm soát thay đổi (TD) — MỖI MỤC MỘT TỆP `config/khoa_he_thong/thay_doi/<mã>.json` (17/12/2026).

Sự cố thật (16–17/12/2026): `khoa_he_thong.py them-thay-doi` nối mục vào CUỐI mảng `thay_doi` của
`config/khoa_he_thong.json`. Mọi PR đụng vùng khoá đều phải ghi mục ⇒ hai PR bất kỳ cùng sửa một khúc tệp; PR nào gộp
trước làm mọi PR đang mở khác xung đột, phải gộp lại nền và chạy lại CI từ đầu (yk #685 gộp lại nền 3 lần trong một đêm
chỉ vì tệp này; 24/60 lượt CI bị huỷ, phần lớn vì đẩy commit mới). Bảo vệ nhánh không đòi nhánh cập nhật nên PR không
xung đột văn bản gộp được ngay — nút thắt là chính tệp dùng chung. Merge driver tự khai không chạy ở máy gộp GitHub.

Chốt ở đây:
  (a) hai nhánh cùng thêm mục ⇒ `git merge` KHÔNG xung đột và sổ sau gộp CO_KIEM_SOAT; đối chứng: cách cũ (nối mảng)
      xung đột thật trên cùng đồ gá — phép thử không rỗng;
  (b) `them_thay_doi` không sửa tệp khoá, ghi đúng một tệp mới tên = mã, không ghi đè;
  (c) sổ đầy đủ = mảng cũ (đóng băng) + tệp mục; tệp hỏng/lạ/đổi tên/bản sao OneDrive/mã trùng ⇒ HONG; tệp ẩn bỏ qua;
  (d) cấp số TD tính cả tệp mục; chạy trong worktree ⇒ cấp số + ghi sự kiện ở vết CHUNG của cây chính
      (`git config ebm.cayChinh`), không tạo chuỗi vết mới trong worktree.
Ngoại tuyến; chỉ dùng tmp_path (git cục bộ, không mạng).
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
import qms_chung as Q  # noqa: E402
import vet_kiem_toan as V  # noqa: E402

from tests.test_khoa_he_thong_toan_dien_20261211 import TN, Gia, _khoa, _td  # noqa: E402 — dùng lại đồ gá

CC = [{"loai": "pr", "gia_tri": "x#1"}]
CO_GIT = shutil.which("git") is not None


@pytest.fixture()
def goc(tmp_path):
    (tmp_path / "tools").mkdir()
    (tmp_path / "config").mkdir()
    return tmp_path


def _so(ma: str) -> int:
    return int(ma.rsplit("-", 1)[1])


def _tep_muc(goc: Path, ma: str) -> Path:
    return goc / KH.THU_MUC_THAY_DOI / f"{ma}.json"


def _git(goc: Path, *a: str, kiem: bool = True) -> subprocess.CompletedProcess:
    lenh = ["git", "-C", str(goc), "-c", "user.name=kiem-thu", "-c", "user.email=kiem-thu@example.invalid",
            "-c", "commit.gpgsign=false", *a]
    return subprocess.run(lenh, capture_output=True, text=True, encoding="utf-8", errors="replace", check=kiem,
                          timeout=60)


def _repo_da_khoa(tmp_path: Path) -> tuple[Path, Gia]:
    """Repo git thật: khoá v1 đã commit ở nhánh `nen`; vết `qms/` bị git bỏ qua như cây chính (hồ sơ chung)."""
    goc = tmp_path / "repo"
    (goc / "tools").mkdir(parents=True)
    (goc / "config").mkdir()
    _git(goc, "init", "-q")
    _git(goc, "checkout", "-q", "-b", "nen")
    (goc / ".gitignore").write_text("qms/\n", encoding="utf-8", newline="\n")
    g = Gia()
    _khoa(goc, g)
    _git(goc, "add", "-A")
    _git(goc, "commit", "-q", "-m", "khoá hệ thống v1")
    return goc, g


def _ghi_tren_nhanh(goc: Path, nhanh: str, ghi) -> dict:
    _git(goc, "checkout", "-q", "-b", nhanh, "nen")
    muc = ghi()
    _git(goc, "add", "-A")
    _git(goc, "commit", "-q", "-m", f"mục kiểm soát thay đổi của {nhanh}")
    return muc


# ═════════════════════════════════ (a) gộp hai nhánh không xung đột ═══════════════════════════════
@pytest.mark.skipif(not CO_GIT, reason="cần git để thử gộp nhánh thật")
def test_hai_nhanh_cung_them_muc_git_gop_khong_xung_dot(tmp_path):
    goc, g = _repo_da_khoa(tmp_path)
    a = _ghi_tren_nhanh(goc, "pr-a", lambda: KH.them_thay_doi(goc, "PR A sửa công cụ a", ["tools/a.py"], CC, TN))
    b = _ghi_tren_nhanh(goc, "pr-b", lambda: KH.them_thay_doi(goc, "PR B thêm công cụ b", ["tools/b.py"], CC, TN))
    assert a["ma"] != b["ma"]                                   # số cấp theo vết chung, không trùng giữa hai nhánh
    r = _git(goc, "merge", "--no-edit", "pr-a", kiem=False)    # như GitHub gộp PR A vào nhánh PR B
    assert r.returncode == 0, r.stdout + r.stderr
    assert _git(goc, "diff", "--name-only", "--diff-filter=U").stdout.strip() == ""
    assert _tep_muc(goc, a["ma"]).is_file() and _tep_muc(goc, b["ma"]).is_file()
    g.bk["tools/a.py"] = "9" * 40
    g.bk["tools/b.py"] = "8" * 40
    td = _td(goc, g)
    assert td["trang_thai"] == "CO_KIEM_SOAT", td["chi_tiet"]
    assert td["doi"] == ["tools/a.py", "tools/b.py"]


@pytest.mark.skipif(not CO_GIT, reason="cần git để thử gộp nhánh thật")
def test_doi_chung_cach_cu_noi_mang_thi_xung_dot(tmp_path):
    # Đối chứng: cùng đồ gá, mỗi nhánh NỐI mục vào cuối mảng `thay_doi` như công cụ trước 17/12/2026 ⇒ git xung đột ở
    # tệp khoá. Chứng minh phép thử trên đo được xung đột thật (không xanh rỗng).
    goc, _ = _repo_da_khoa(tmp_path)

    def noi_mang(ma: str):
        p = goc / KH.TEP_KHOA
        bk = json.loads(p.read_text(encoding="utf-8"))
        bk["thay_doi"].append({"ma": ma, "phien_ban": 1, "ly_do": f"mục {ma}", "tep": ["tools/a.py"]})
        Q.ghi_json(p, bk)

    _ghi_tren_nhanh(goc, "cu-a", lambda: noi_mang("TD-20261217-v1-01"))
    _ghi_tren_nhanh(goc, "cu-b", lambda: noi_mang("TD-20261217-v1-02"))
    r = _git(goc, "merge", "--no-edit", "cu-a", kiem=False)
    assert r.returncode != 0
    assert _git(goc, "diff", "--name-only", "--diff-filter=U").stdout.split() == [KH.TEP_KHOA]


# ═════════════════════════════════ (b) ghi: một tệp mới, không sửa tệp khoá ═════════════════════════
def test_them_thay_doi_ghi_mot_tep_moi_khong_sua_tep_khoa(goc):
    g = Gia()
    _khoa(goc, g)
    truoc = (goc / KH.TEP_KHOA).read_bytes()
    m = KH.them_thay_doi(goc, "sửa công cụ a sau khoá", ["tools/a.py"], CC, TN)
    assert (goc / KH.TEP_KHOA).read_bytes() == truoc
    assert [p.name for p in (goc / KH.THU_MUC_THAY_DOI).iterdir()] == [f"{m['ma']}.json"]
    assert json.loads(_tep_muc(goc, m["ma"]).read_text(encoding="utf-8")) == m
    assert KH.la_tep_khoa(f"{KH.THU_MUC_THAY_DOI}/{m['ma']}.json")   # ngoài bảng kê: thêm mục không tự sinh thay đổi
    g.bk["tools/a.py"] = "9" * 40
    assert _td(goc, g)["trang_thai"] == "CO_KIEM_SOAT"


def test_khong_ghi_de_tep_muc_da_co(goc, monkeypatch):
    g = Gia()
    _khoa(goc, g)
    m = KH.them_thay_doi(goc, "mục đã ghi trước đó", ["tools/a.py"], CC, TN)
    p = _tep_muc(goc, m["ma"])
    truoc, so_sk = p.read_bytes(), len(V.su_kien_cua(goc / "qms", KH.TEP_KHOA))
    monkeypatch.setattr(KH, "ma_thay_doi_moi", lambda *_a: m["ma"])
    with pytest.raises(ValueError, match="đã có"):
        KH.them_thay_doi(goc, "mục khác cùng mã", ["tools/*"], CC, TN)
    assert p.read_bytes() == truoc and len(V.su_kien_cua(goc / "qms", KH.TEP_KHOA)) == so_sk


def test_so_hong_thi_khong_ghi_them(goc):
    g = Gia()
    _khoa(goc, g)
    (goc / KH.THU_MUC_THAY_DOI).mkdir(parents=True)
    (goc / KH.THU_MUC_THAY_DOI / "TD-20261217-v1-01.json").write_text("{hỏng", encoding="utf-8", newline="\n")
    with pytest.raises(ValueError, match="sổ thay đổi đang hỏng"):
        KH.them_thay_doi(goc, "mục mới khi sổ hỏng", ["tools/a.py"], CC, TN)
    assert [e for e in V.su_kien_cua(goc / "qms", KH.TEP_KHOA) if e.get("loai") == KH.LOAI_THAY_DOI] == []


# ═════════════════════════════════ (c) sổ đầy đủ = mảng cũ + tệp mục ═════════════════════════════
def test_so_cu_va_tep_muc_cung_phu_thay_doi(goc):
    g = Gia()
    _khoa(goc, g)
    cu = KH.them_thay_doi(goc, "mục ghi theo kiểu cũ", ["tools/a.py"], CC, TN)
    p = _tep_muc(goc, cu["ma"])                         # dời về mảng cũ = mục ghi trước 17/12/2026
    bk = json.loads((goc / KH.TEP_KHOA).read_text(encoding="utf-8"))
    bk["thay_doi"].append(json.loads(p.read_text(encoding="utf-8")))
    Q.ghi_json(goc / KH.TEP_KHOA, bk)
    p.unlink()
    moi = KH.them_thay_doi(goc, "mục ghi theo kiểu mới", ["tests/test_c.py"], CC, TN)
    assert _so(moi["ma"]) == _so(cu["ma"]) + 1
    g.bk["tools/a.py"] = "9" * 40
    g.bk["tests/test_c.py"] = "7" * 40
    td = _td(goc, g)
    assert td["trang_thai"] == "CO_KIEM_SOAT", td["chi_tiet"]
    day_du, loi = KH.gop_thay_doi(goc, KH.doc_ban_khoa(goc))
    assert loi == [] and [m["ma"] for m in day_du["thay_doi"]] == [cu["ma"], moi["ma"]]


def test_tep_muc_khong_co_vet_la_hong(goc):
    g = Gia()
    _khoa(goc, g)
    g.bk["tools/a.py"] = "9" * 40
    Q.ghi_json(_tep_muc(goc, "TD-20261217-v1-01"),
               {"ma": "TD-20261217-v1-01", "phien_ban": 1, "ly_do": "ghi tay cho xanh", "tep": ["tools/a.py"]})
    td = _td(goc, g)
    assert td["trang_thai"] == "HONG" and any("TD-20261217-v1-01: 0 sự kiện" in c for c in td["chi_tiet"])


def _mot_muc(goc):
    g = Gia()
    _khoa(goc, g)
    g.bk["tools/a.py"] = "9" * 40
    m = KH.them_thay_doi(goc, "sửa công cụ a sau khoá", ["tools/a.py"], CC, TN)
    assert _td(goc, g)["trang_thai"] == "CO_KIEM_SOAT"
    return g, m, _tep_muc(goc, m["ma"])


def test_cung_ma_o_mang_cu_va_tep_muc_la_hong(goc):
    # Hai bản ghi cùng mã cùng khớp MỘT sự kiện vết ⇒ đối chiếu vết không tự bắt; sổ phải bắt.
    g, m, _ = _mot_muc(goc)
    bk = json.loads((goc / KH.TEP_KHOA).read_text(encoding="utf-8"))
    bk["thay_doi"].append(dict(m))
    Q.ghi_json(goc / KH.TEP_KHOA, bk)
    td = _td(goc, g)
    assert td["trang_thai"] == "HONG" and any(f"{m['ma']}: 2 bản ghi" in c for c in td["chi_tiet"])


@pytest.mark.parametrize("ten_moi, thong_diep", [("TD-20261217-v1-99.json", "khác tên tệp"),
                                                 ("{ma}.txt", "tệp lạ")])
def test_tep_muc_doi_ten_hay_doi_duoi_la_hong(goc, ten_moi, thong_diep):
    g, m, p = _mot_muc(goc)
    p.rename(p.with_name(ten_moi.format(ma=m["ma"])))
    td = _td(goc, g)
    assert td["trang_thai"] == "HONG" and any(thong_diep in c for c in td["chi_tiet"]), td["chi_tiet"]


def test_ban_sao_xung_dot_onedrive_la_hong(goc):
    g, m, p = _mot_muc(goc)
    shutil.copy(p, p.with_name(f"{m['ma']} 2.json"))
    td = _td(goc, g)
    assert td["trang_thai"] == "HONG" and any("khác tên tệp" in c for c in td["chi_tiet"])


def test_tep_muc_json_hong_la_hong(goc):
    g, _, p = _mot_muc(goc)
    p.write_text("{\"ma\": ", encoding="utf-8", newline="\n")
    td = _td(goc, g)
    assert td["trang_thai"] == "HONG" and any("đọc hỏng" in c for c in td["chi_tiet"])


def test_tep_an_bi_bo_qua_khong_hong_khong_phu(goc):
    g, _, p = _mot_muc(goc)
    (p.parent / ".DS_Store").write_bytes(b"\x00\x01")
    assert _td(goc, g)["trang_thai"] == "CO_KIEM_SOAT"
    # Tệp ẩn không bao giờ là mục: một «mục» giấu trong tệp ẩn không phủ được thay đổi.
    g.bk["tools/moi.py"] = "6" * 40
    Q.ghi_json(p.parent / ".TD-20261217-v1-50.json",
               {"ma": ".TD-20261217-v1-50", "phien_ban": 1, "ly_do": "giấu", "tep": ["tools/moi.py"]})
    td = _td(goc, g)
    assert td["trang_thai"] == "NGOAI_KIEM_SOAT" and td["ngoai"] == ["tools/moi.py"]


# ═════════════════════════════════ (d) cấp số + vết chung ở cây chính ════════════════════════════
def test_cap_so_tinh_ca_tep_muc(goc):
    Q.ghi_json(_tep_muc(goc, "TD-20261217-v1-07"), {"ma": "TD-20261217-v1-07", "phien_ban": 1})
    assert _so(KH.ma_thay_doi_moi(goc, {"thay_doi": []}, 1)) == 8


def _cay_va_worktree(tmp_path: Path) -> tuple[Path, Path, Gia]:
    """Cây chính mang vết chung (đã có sự kiện TD-…-07 của PR khác) + worktree của PR (git, `ebm.cayChinh` trỏ cây
    chính, đã có tệp khoá v1, KHÔNG có vết)."""
    cay = tmp_path / "cay-chinh"
    wt = tmp_path / "worktree-pr"
    for d in (cay, wt):
        (d / "tools").mkdir(parents=True)
        (d / "config").mkdir()
    _git(wt, "init", "-q")
    _git(wt, "config", "ebm.cayChinh", str(cay))
    g = Gia()
    _khoa(wt, g)
    (cay / "qms").mkdir()
    shutil.move(str(V.tep_so(wt / "qms")), str(V.tep_so(cay / "qms")))   # vết là hồ sơ chung ở cây chính
    V.ghi_su_kien(cay / "qms", KH.LOAI_THAY_DOI, KH.TEP_KHOA, TN, "TD-20261216-v1-07: mục của PR khác",
                  {"ma": "TD-20261216-v1-07", "phien_ban": 1, "tep": ["tools/x.py"]})
    return cay, wt, g


@pytest.mark.skipif(not CO_GIT, reason="cần git config để định vị cây chính")
def test_worktree_ghi_va_cap_so_o_vet_cay_chinh(tmp_path):
    cay, wt, g = _cay_va_worktree(tmp_path)
    assert KH.thu_muc_vet_ghi(wt) == cay / "qms"
    m = KH.them_thay_doi(wt, "mục ghi từ worktree của PR", ["tools/a.py"], CC, TN)
    assert _so(m["ma"]) == 8                                     # số theo vết cây chính, không theo sổ nhánh (01)
    assert _tep_muc(wt, m["ma"]).is_file() and not _tep_muc(cay, m["ma"]).exists()
    assert not V.tep_so(wt / "qms").is_file()                    # không mở chuỗi vết thứ hai trong worktree
    assert [e["chi_tiet"]["ma"] for e in V.su_kien_cua(cay / "qms", KH.TEP_KHOA)
            if e.get("loai") == KH.LOAI_THAY_DOI] == ["TD-20261216-v1-07", m["ma"]]
    ok, loi, _ = V.kiem_chuoi(cay / "qms")
    assert ok, loi
    # Sau khi PR gộp, cây chính có tệp khoá + tệp mục ⇒ đối chiếu đầy đủ với vết khớp.
    shutil.copytree(wt / "config", cay / "config", dirs_exist_ok=True)
    g.bk["tools/a.py"] = "9" * 40
    td = _td(cay, g)
    assert td["trang_thai"] == "CO_KIEM_SOAT", td["chi_tiet"]


@pytest.mark.skipif(not CO_GIT, reason="cần git config để định vị cây chính")
def test_dinh_chinh_tu_worktree_ghi_vao_vet_cay_chinh(tmp_path):
    cay, wt, _ = _cay_va_worktree(tmp_path)
    V.ghi_su_kien(cay / "qms", KH.LOAI_THAY_DOI, KH.TEP_KHOA, TN, "TD-20261216-v1-07: bản ghi trùng mã",
                  {"ma": "TD-20261216-v1-07", "phien_ban": 1, "tep": ["tools/y.py"]})
    nham = [e for e in V.su_kien_cua(cay / "qms", KH.TEP_KHOA) if e.get("loai") == KH.LOAI_THAY_DOI][-1]
    sk = KH.dinh_chinh_vet(wt, nham["stt"], "ghi nhầm mã TD của PR khác; mục đúng mang số kế tiếp", TN)
    assert sk["chi_tiet"]["dinh_chinh"]["stt"] == nham["stt"]
    assert V.su_kien_cua(cay / "qms", KH.TEP_KHOA)[-1]["bam"] == sk["bam"]
    assert not V.tep_so(wt / "qms").is_file()


def test_khong_co_cay_chinh_thi_vet_cua_goc(goc):
    assert KH.thu_muc_vet_ghi(goc) == goc / "qms"


def test_cli_them_thay_doi_in_duong_tep(goc, capsys):
    _khoa(goc, Gia())
    assert KH.main(["them-thay-doi", "--goc", str(goc), "--ly-do", "sửa công cụ a sau khoá", "--tep", "tools/a.py",
                    "--can-cu", "pr:x#1"]) == 0
    ra = capsys.readouterr().out
    assert f"{KH.THU_MUC_THAY_DOI}/TD-" in ra and ".json" in ra
