"""Phát lại CI khi GitHub tự đổi nền mà KHÔNG tính lại bản gộp thử (28/12/2026) — `tools/ci_doi_nen.py`.

Đo trên nhật ký của mọi lượt `ci-doi-nen` chạy thật từ 17/12/2026: 11/17 lượt đỏ, tất cả vì chờ hết 10 phút mà
`merge_commit_sha` vẫn là bản gộp với nhánh của PR dưới (#693–#697, #700–#702, #705, #807). Ở 5/10 PR đó, bản gộp cũ có
cây tệp TRÙNG TỪNG BYTE với cây git tự gộp từ nền mới + đầu PR: mã đem thử chính là mã sẽ vào nền, nên phát lại được.
5 PR kia nền đã có thêm việc khác: phải đỏ, và lời khuyên phải là gộp nền vào nhánh (chạy lại lệnh cũng đỏ, đo ở #693).
Git thật trong thư mục tạm, không mạng.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

GOC = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(GOC / "tools"))
import ci_doi_nen as C  # noqa: E402

NEN = "feat/r1-1-2-design-gap-remediation"
REPO = "chu/kho"
CU, B, D, G, X = "c" * 40, "b" * 40, "d" * 40, "9" * 40, "e" * 40


def _pr(**doi):
    pr = {"state": "open", "base": {"ref": NEN, "sha": B}, "mergeable": True, "merge_commit_sha": G, "draft": False,
          "head": {"sha": D, "ref": "claude/x", "repo": {"full_name": REPO}}}
    pr.update(doi)
    return pr


# ══════════════════════════════ luật nhận bản gộp cũ ══════════════════════════════
@pytest.mark.parametrize("cha,tren,cung_cay,kq", [
    ([CU, D], True, True, C.OK),          # #807: bản gộp với nhánh cũ, cây trùng từng byte
    ([CU, D], True, False, C.CHO),        # #695: nền có thêm việc khác
    ([CU, D], True, None, C.CHO),         # chưa đo được ⇒ không phải trùng
    ([CU, X], True, True, C.CHO),         # bản gộp của commit cũ, không phải đầu PR
    ([CU, D, X], True, True, C.CHO),      # không phải bản gộp hai cha
    ([CU, D], False, True, C.CHO),        # `base.sha` chưa phải đỉnh của nền
    ([CU, D], None, True, C.CHO),
])
def test_ban_gop_cu_chi_nhan_khi_cay_tep_trung(cha, tren, cung_cay, kq):
    assert C.kiem_ban_gop(_pr(), cha, tren, REPO, cung_cay=cung_cay)[0] == kq


def test_cung_cay_khong_mo_duoc_pr_hong():
    for pr in (_pr(state="closed"), _pr(mergeable=False), _pr(base={"ref": "claude/pr-duoi", "sha": B})):
        assert C.kiem_ban_gop(pr, [CU, D], True, REPO, cung_cay=True)[0] == C.HONG


# ══════════════════════════════ so cây bằng git thật ══════════════════════════════
def _git(thu_muc: Path, *a: str) -> str:
    return subprocess.run(["git", "-C", str(thu_muc), "-c", "user.name=t", "-c", "user.email=t@t", *a],
                          capture_output=True, text=True, check=True).stdout.strip()


def _commit(thu_muc: Path, ten: str, chu: str = "") -> str:
    (thu_muc / ten).write_text(chu or ten, encoding="utf-8", newline="\n")
    _git(thu_muc, "add", ten)
    _git(thu_muc, "commit", "-q", "-m", ten)
    return _git(thu_muc, "rev-parse", "HEAD")


SAU = 4


def _kho(tmp_path: Path, nen_co_viec_khac: bool, xung_dot: bool = False) -> tuple[Path, dict]:
    """Kho «origin» như GitHub để lại sau khi tự đổi nền: PR dưới (x1) đã gộp vào nền, `refs/pull/7/merge` của PR trên
    (y1) vẫn là bản gộp với x1. Sáu commit đầu để bản sao kéo sâu `SAU` vẫn còn nông như trên máy GitHub."""
    o = tmp_path / "origin"
    o.mkdir()
    _git(o, "init", "-q", "-b", NEN)
    for i in range(6):
        _git(o, "commit", "-q", "--allow-empty", "-m", f"c{i}")
    _git(o, "checkout", "-q", "-b", "pr-duoi")
    x1 = _commit(o, "x1")
    _git(o, "checkout", "-q", "-b", "pr-tren")
    y1 = _commit(o, "y1")
    cay = _git(o, "rev-parse", f"{y1}^{{tree}}")
    gop_cu = _git(o, "commit-tree", cay, "-p", x1, "-p", y1, "-m", "gop thu cu")
    _git(o, "update-ref", "refs/pull/7/head", y1)
    _git(o, "update-ref", "refs/pull/7/merge", gop_cu)
    _git(o, "checkout", "-q", NEN)
    if nen_co_viec_khac:
        _commit(o, "y1" if xung_dot else "viec-khac", "noi dung khac")
    _git(o, "merge", "-q", "--no-ff", "-m", "gop pr duoi", "pr-duoi")
    return o, {"nen": _git(o, "rev-parse", "HEAD"), "dau": y1, "gop": gop_cu, "x1": x1}


@pytest.fixture(scope="module")
def kho(tmp_path_factory):
    """Dựng mỗi loại kho «origin» một lần, dùng chung: các phép thử chỉ đọc nó."""
    da_dung: dict = {}

    def lay(loai: str):
        if loai not in da_dung:
            da_dung[loai] = _kho(tmp_path_factory.mktemp(loai), loai != "trung", loai == "xung-dot")
        return da_dung[loai]
    return lay


def _ban_sao(o: Path, tmp_path: Path, nong: bool) -> Path:
    ban = tmp_path / ("nong" if nong else "day")
    subprocess.run(["git", "clone", "-q", "--no-local", *(["--depth", "1"] if nong else []), "-b", NEN, o.as_uri(),
                    str(ban)], check=True, capture_output=True)
    return ban


@pytest.mark.parametrize("nong", [False, True])
@pytest.mark.parametrize("khac", [False, True])
def test_so_cay_voi_ban_git_tu_gop(kho, tmp_path, nong, khac):
    """Máy GitHub lấy bản sao nông (sâu 1), lịch sử kho dài hơn mức kéo: vẫn phải tìm được gốc chung để tự gộp."""
    o, sha = kho("khac" if khac else "trung")
    ban = _ban_sao(o, tmp_path, nong)
    assert C.tren_duong_nen(ban, sha["nen"], so_commit=SAU) is True
    assert (_git(ban, "rev-parse", "--is-shallow-repository") == "true") is nong
    assert C.cay_ban_gop_trung(ban, 7, sha["nen"], sha["dau"], sha["gop"], so_commit=SAU) is (not khac)


def test_so_cay_khong_do_duoc_thi_tra_none(kho, tmp_path):
    o, sha = kho("trung")
    ban = _ban_sao(o, tmp_path, False)
    assert C.cay_ban_gop_trung(ban, 8, sha["nen"], sha["dau"], sha["gop"]) is None      # GitHub không có PR này
    assert C.cay_ban_gop_trung(ban, 7, sha["nen"], X, sha["gop"]) is None               # đầu PR không có trong kho
    assert C.cay_ban_gop_trung(tmp_path / "khong-co", 7, sha["nen"], sha["dau"], sha["gop"]) is None


def test_so_cay_xung_dot_khong_bao_gio_la_trung(kho, tmp_path):
    o, sha = kho("xung-dot")
    ban = _ban_sao(o, tmp_path, False)
    assert C.cay_ban_gop_trung(ban, 7, sha["nen"], sha["dau"], sha["gop"]) is None


def test_so_cay_khong_de_lai_nhanh_hay_ref_trong_ban_sao(kho, tmp_path):
    o, sha = kho("trung")
    ban = _ban_sao(o, tmp_path, False)
    truoc = _git(ban, "for-each-ref")
    assert C.cay_ban_gop_trung(ban, 7, sha["nen"], sha["dau"], sha["gop"]) is True
    assert _git(ban, "for-each-ref") == truoc


# ══════════════════════════════ chay(): phát ngay, hoặc đỏ kèm lời khuyên đúng ══════════════════════════════
def _chay(doc_ra, so_cay, cho_toi_da=600.0, ngu=lambda s: None):
    phat, lan = [], []

    def doc(repo, so):
        lan.append(so)
        assert len(lan) <= 12, "chờ mãi ở một trạng thái đã đủ dữ kiện để kết luận"
        return doc_ra[min(len(lan) - 1, len(doc_ra) - 1)]
    ma = C.chay(807, REPO, cho_toi_da=cho_toi_da, doc=doc, lay_tep=lambda r, s: ["README.md"],
                phat=lambda lenh: phat.append(lenh) or "", ngu=ngu, so_cay=so_cay)
    return ma, phat, len(lan)


def test_chay_phat_ngay_khi_ban_gop_cu_cung_cay(capsys):
    goi = []
    ma, phat, lan = _chay([(_pr(), [CU, D], True)], lambda *a: goi.append(a) or True)
    assert ma == 0 and lan == 1, "đã chứng minh trùng cây thì không chờ thêm"
    assert goi == [(807, B, D, G)]
    assert phat == [["workflow", "run", "offline-ci.yml", "--repo", REPO, "--ref", "claude/x",
                     "-f", "pr=807", "-f", f"merge_sha={G}", "-f", f"head_sha={D}"]]
    assert "trùng từng byte" in capsys.readouterr().out


def test_chay_khac_cay_thi_do_va_khuyen_gop_nen_vao_nhanh(capsys):
    ma, phat, _ = _chay([(_pr(), [CU, D], True)], lambda *a: False, cho_toi_da=0)
    assert ma == 1 and phat == []
    loi = capsys.readouterr().err
    assert "gộp nền vào nhánh PR rồi đẩy" in loi and "claude/x" in loi


def test_chay_khac_cay_chi_so_mot_lan_va_van_nhan_ban_gop_moi():
    """Khác cây thì vẫn chờ GitHub (có lượt GitHub tính lại thật), không kéo git lại ở mỗi vòng."""
    goi = []
    ma, phat, lan = _chay([(_pr(), [CU, D], True)] * 3 + [(_pr(), [B, D], True)], lambda *a: goi.append(a) or False)
    assert ma == 0 and lan == 4 and len(goi) == 1 and len(phat) == 1


def test_chay_chua_do_duoc_thi_do_lai_vong_sau():
    ra = iter([None, None, True])
    ma, phat, lan = _chay([(_pr(), [CU, D], True)], lambda *a: next(ra))
    assert ma == 0 and lan == 3 and len(phat) == 1


@pytest.mark.parametrize("doc_ra", [
    (_pr(mergeable=None), None, None), (_pr(), None, None), (_pr(), [CU, D], False), (_pr(), [CU, X], True)])
def test_chay_khong_so_cay_khi_chua_du_du_kien(doc_ra):
    def khong_duoc_goi(*a):
        raise AssertionError("không được so cây ở trạng thái này")
    assert _chay([doc_ra], khong_duoc_goi, cho_toi_da=0)[0] == 1


def test_luot_phat_lai_tren_ban_gop_cu_qua_duoc_buoc_kiem_trong_job():
    """Bước «Lượt phát lại sau đổi base» của ba workflow kiểm cha THỨ HAI là đầu PR — bản gộp cũ vẫn đúng điều đó."""
    assert C.kiem_luot("807", D, D, G, G, [CU, D])[0] is True
