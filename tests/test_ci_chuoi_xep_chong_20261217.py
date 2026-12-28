"""CI cho chuỗi PR xếp chồng (17/12/2026) — `tools/ci_doi_nen.py` + luật kích hoạt của bốn workflow.

Đo 17/12/2026 06:25: 30 lượt CI xếp hàng, trần 20 job đồng thời; chuỗi 7 PR xếp chồng chạy đủ ba workflow ở MỌI lần đẩy
(kết quả không dùng được để gộp vào nền); lượt push nền 17:46Z vẫn xếp hàng khi đã có commit 20:27Z mới hơn. Chốt:
  • ba workflow CI chỉ nhận `pull_request` nhắm nhánh nền và KHÔNG nghe `edited` (lượt «chỉ sửa tiêu đề» toàn job bị
    bỏ qua làm check bắt buộc thành «expected» / huỷ lượt thật);
  • `ci-doi-nen.yml` nghe `edited`, chỉ làm việc khi base đổi, phát lại CI trên ĐÚNG bản gộp thử với nền;
  • lượt phát lại kiểm lại trong từng job: check gắn đúng đầu PR, mã lấy đúng bản gộp đó (lệch ⇒ ĐỎ);
  • push nền mới huỷ push nền cũ; lượt định kỳ/chạy tay không bị huỷ.
Văn bản workflow kiểm bằng chuỗi (CI không cần PyYAML cho phần này); công cụ kiểm HÀNH VI, git thật trong thư mục tạm.
"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

import pytest

GOC = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(GOC / "tools"))
import ci_doi_nen as C  # noqa: E402

NEN = "feat/r1-1-2-design-gap-remediation"
WF = GOC / ".github" / "workflows"
REPO = "chu/kho"
A, B, D, G, X = "a" * 40, "b" * 40, "d" * 40, "9" * 40, "e" * 40


def _doc(tep: str) -> str:
    return (WF / tep).read_text(encoding="utf-8")


# ══════════════════════════════ luật kích hoạt ba workflow CI ══════════════════════════════
@pytest.mark.parametrize("tep", C.WORKFLOW_CI)
def test_ci_chi_nhan_pr_nham_nhanh_nen_va_khong_nghe_edited(tep):
    d = _doc(tep)
    assert C.doc_nhanh_pr(d) == [NEN], f"{tep}: PR xếp chồng lại chạy đủ CI ở mọi lần đẩy (đo 17/12: 30 lượt xếp hàng)"
    loai = C.doc_loai_pr(d)
    assert loai is None or "edited" not in loai, (
        f"{tep} nghe `edited`: sửa tiêu đề/mô tả sinh lượt toàn job bỏ qua trên đầu PR (check bắt buộc thành "
        "«expected», lượt cùng nhóm concurrency huỷ lượt thật) — để `ci-doi-nen.yml` lo việc đổi base")


@pytest.mark.parametrize("tep", C.WORKFLOW_CI)
def test_ci_co_ba_dau_vao_phat_lai_mac_dinh_trong(tep):
    d = _doc(tep)
    khoi = d[d.index("\n  workflow_dispatch:\n"):]
    khoi = khoi[:khoi.index("\n\n") if "\n\n" in khoi else len(khoi)]
    for ten in ("pr", "merge_sha", "head_sha"):
        assert re.search(rf'(?m)^      {ten}:\n        description: .+\n        required: false\n        default: ""$',
                         khoi), f"{tep}: thiếu đầu vào {ten} (không bắt buộc, mặc định trống — chạy tay giữ hành vi cũ)"


@pytest.mark.parametrize("tep", C.WORKFLOW_CI)
def test_moi_checkout_lay_ban_gop_thu_khi_phat_lai(tep):
    d = _doc(tep)
    cho = [m.start() for m in re.finditer(r"(?m)^      - uses: actions/checkout@", d)]
    assert cho, tep
    for i in cho:
        sau = d[i:].split("\n")[1:4]
        assert sau[0] == "        with:" and "          ref: ${{ inputs.merge_sha }}" in sau, (
            f"{tep}: checkout không lấy bản gộp thử khi phát lại ⇒ check xanh gắn vào đầu PR cho mã KHÁC "
            "bản gộp với nền")


CANH_IF = ("        if: ${{ github.event_name == 'workflow_dispatch' && format('{0}{1}{2}', inputs.pr, "
           "inputs.merge_sha, inputs.head_sha) != '' }}")


def _cac_buoc(d: str, job: str) -> str:
    i = d.index(f"\n  {job}:\n")
    m = re.search(r"\n  [\w-]+:\n", d[i + 3:])
    return d[i: i + 3 + m.start()] if m else d[i:]


@pytest.mark.parametrize("tep,job,py,truoc", [
    ("offline-ci.yml", "offline-hermetic-tests", "$PYTHON", "bash scripts/run_offline_ci.sh"),
    ("gia-lap-16.yml", "kich-ban", "python", "Chạy trọn G0→G10"),
    ("dot-bien-dinh-ky.yml", "manh", "python", "tools/kiem_dot_bien_dinh_ky.py --tai-cho"),
])
def test_job_thu_kiem_lai_luot_phat_lai_truoc_khi_chay_test(tep, job, py, truoc):
    khoi = _cac_buoc(_doc(tep), job)
    buoc = khoi[khoi.index("      - name: Lượt phát lại sau đổi base"):]
    buoc = buoc[:buoc.index("\n\n")]
    assert CANH_IF in buoc, f"{tep}/{job}: bước kiểm lượt phát lại không chạy đúng lúc"
    for dong in ("SHA_LUOT: ${{ github.sha }}", "SO_PR: ${{ inputs.pr }}", "DAU_PR: ${{ inputs.head_sha }}",
                 "BAN_GOP: ${{ inputs.merge_sha }}", f"run: {py} tools/ci_doi_nen.py kiem-luot"):
        assert dong in buoc, f"{tep}/{job}: thiếu «{dong}»"
    assert khoi.index("actions/checkout@") < khoi.index("Lượt phát lại sau đổi base") < khoi.index(truoc), (
        f"{tep}/{job}: phải kiểm SAU checkout và TRƯỚC khi chạy test")


@pytest.mark.parametrize("tep,tien_to", [("offline-ci.yml", "offline-ci"), ("gia-lap-16.yml", "gia-lap-16"),
                                         ("dot-bien-dinh-ky.yml", "dot-bien-dinh-ky")])
def test_nhom_concurrency_theo_so_pr_va_huy_push_nen_cu_khong_huy_dinh_ky(tep, tien_to):
    """PR và lượt phát lại của nó chung nhóm theo SỐ PR (đẩy commit mới huỷ lượt phát lại cũ và ngược lại); lượt khác
    theo nhánh + LOẠI sự kiện — push nền mới huỷ push nền cũ (khoá hệ thống chỉ đọc `ci-ok` của HEAD, hòm việc bỏ qua
    lượt bị huỷ), còn lượt định kỳ/chạy tay nằm nhóm riêng và không bao giờ bị huỷ."""
    d = _doc(tep)
    assert (f"\n  group: {tien_to}-${{{{ github.event.pull_request.number || inputs.pr || "
            "format('{0}-{1}', github.ref, github.event_name) }}\n") in d, tep
    assert ("\n  cancel-in-progress: ${{ github.event_name == 'pull_request' || github.event_name == 'push' || "
            "(github.event_name == 'workflow_dispatch' && inputs.pr != '') }}\n") in d, tep


def test_ci_ok_van_la_mot_ten_on_dinh_khong_phu_thuoc_su_kien():
    d = _doc("offline-ci.yml")
    assert re.search(r"(?m)^  ci-ok:\n    name: ci-ok\n    if: always\(\)\n    needs: \[offline-hermetic-tests\]", d)


# ══════════════════════════════ ci-doi-nen.yml ══════════════════════════════
def test_ci_doi_nen_chi_nghe_edited_cua_pr_vao_nen_va_chi_lam_khi_base_doi():
    d = _doc("ci-doi-nen.yml")
    assert C.doc_nhanh_pr(d) == [NEN]
    assert C.doc_loai_pr(d) == ["edited"]
    assert "    if: ${{ github.event_name == 'workflow_dispatch' || github.event.changes.base }}\n" in d, (
        "sửa tiêu đề/mô tả không được phát lại CI")
    assert "\n  actions: write\n" in d and "\n  contents: read\n" in d
    assert "\nconcurrency:" not in d, "nhóm chung để lượt «chỉ sửa mô tả» đang chờ huỷ lượt đổi base đang chờ"
    assert "          ref: feat/r1-1-2-design-gap-remediation\n" in d, (
        "công cụ chạy với actions:write phải là bản đã gộp")
    assert 'run: python3 tools/ci_doi_nen.py chay --pr "$SO_PR" --repo "$GITHUB_REPOSITORY"' in d
    assert "SO_PR: ${{ github.event.pull_request.number || inputs.pr }}" in d


def test_hanh_dong_ci_doi_nen_ghim_sha():
    for u in re.findall(r"(?m)^\s+(?:- )?uses:\s*(\S+)", _doc("ci-doi-nen.yml")):
        assert re.search(r"@[0-9a-f]{40}$", u), u


# ══════════════════════════════ đọc khối pull_request + glob ══════════════════════════════
def test_doc_paths_hai_dang_va_tu_choi_luat_chua_ho_tro():
    on = "name: x\non:\n  push:\n    paths: [ \"khac/**\" ]\n  pull_request:\n    branches: [ \"%s\" ]\n%s\njobs:\n"
    assert C.doc_paths(on % (NEN, "")) is None
    assert C.doc_paths(on % (NEN, '    paths:\n      - "tools/**"   # ghi chú\n      - \'a?.txt\'')) == ["tools/**",
                                                                                                    "a?.txt"]
    assert C.doc_paths(on % (NEN, '    paths: [ "x/**", "y" ]')) == ["x/**", "y"]
    with pytest.raises(ValueError):
        C.doc_paths(on % (NEN, '    paths-ignore:\n      - "docs/**"'))
    # 21/12/2026 («Duyệt A», A2): mẫu `!…` được hỗ trợ theo luật GitHub, GIỮ thứ tự; chỉ-phủ-định thì GitHub không nhận.
    assert C.doc_paths(on % (NEN, '    paths:\n      - "tools/**"\n      - "!tools/x.py"')) == ["tools/**",
                                                                                     "!tools/x.py"]
    with pytest.raises(ValueError):
        C.doc_paths(on % (NEN, '    paths:\n      - "!tools/x.py"'))
    with pytest.raises(ValueError):
        C.doc_paths("on:\n  push:\n")


@pytest.mark.parametrize("mau,duong,khop", [
    ("tools/**", "tools/a/b.py", True), ("tools/**", "toolsx/a.py", False),
    ("tests/test_gia_lap*", "tests/test_gia_lap_x.py", True), ("tests/test_gia_lap*", "tests/test_gia_lap/x.py", False),
    ("tests/fixtures/gia_lap_*/**", "tests/fixtures/gia_lap_a12/sau/x.json", True),
    ("config/dot_bien/**", "config/dot_bien/x.json", True),
    ("config/dot_bien/**", "config/dot_bien_thoi_gian.json", False),
    ("a?.txt", "ab.txt", True), ("a?.txt", "a/.txt", False), ("requirements.lock.txt", "requirementsXlock.txt", False),
])
def test_glob_dung_luat_github(mau, duong, khop):
    assert bool(C.glob_sang_regex(mau).match(duong)) is khop


def test_can_chay_theo_paths_cua_workflow_that():
    chon = dict((w, co) for w, co, _ in C.chon_workflow(GOC, ["tools/kiem_gia_lap_16.py"]))
    assert chon == {"offline-ci.yml": True, "gia-lap-16.yml": True, "dot-bien-dinh-ky.yml": False}
    # 21/12/2026 («Duyệt A», A2): sổ đột biến là tệp HỒ SƠ — giả lập không đọc ⇒ không kích hoạt giả lập.
    chon = dict((w, co) for w, co, _ in C.chon_workflow(GOC, ["config/dot_bien/x-20261217.json"]))
    assert chon == {"offline-ci.yml": True, "gia-lap-16.yml": False, "dot-bien-dinh-ky.yml": True}
    chon = dict((w, co) for w, co, _ in C.chon_workflow(GOC, ["README.md"]))
    assert chon == {"offline-ci.yml": True, "gia-lap-16.yml": False, "dot-bien-dinh-ky.yml": False}
    assert C.can_chay(None, []) is True


# ══════════════════════════════ kiểm bản gộp thử ══════════════════════════════
def _pr(**doi):
    pr = {"state": "open", "base": {"ref": NEN, "sha": B}, "mergeable": True, "merge_commit_sha": G,
          "head": {"sha": D, "ref": "claude/x", "repo": {"full_name": REPO}}}
    pr.update(doi)
    return pr


@pytest.mark.parametrize("pr,cha,tren,kq", [
    (_pr(), [B, D], True, C.OK),
    (_pr(state="closed"), [B, D], True, C.HONG),
    (_pr(base={"ref": "claude/pr-duoi", "sha": B}), [B, D], True, C.HONG),
    (_pr(head={"sha": D, "ref": "x", "repo": {"full_name": "nguoi-khac/kho"}}), [B, D], True, C.HONG),
    (_pr(mergeable=None), None, None, C.CHO),
    (_pr(mergeable=False, merge_commit_sha=None), None, None, C.HONG),
    (_pr(merge_commit_sha=None), None, None, C.CHO),
    (_pr(), None, None, C.CHO),
    (_pr(), [X, D], True, C.CHO),          # cha thứ nhất ≠ base.sha
    (_pr(), [B, X], True, C.CHO),          # cha thứ hai ≠ đầu PR (bản gộp của commit cũ)
    (_pr(), [B, D, X], True, C.CHO),
    (_pr(), [B, D], None, C.CHO),          # chưa đo được đường first-parent
    (_pr(), [B, D], False, C.CHO),         # bản gộp còn với nhánh base cũ
])
def test_kiem_ban_gop(pr, cha, tren, kq):
    assert C.kiem_ban_gop(pr, cha, tren, REPO)[0] == kq


# ══════════════════════════════ chay(): chờ rồi phát ══════════════════════════════
class _GiaGh:
    def __init__(self, chuoi):
        self.chuoi, self.lan, self.phat, self.ngu = list(chuoi), 0, [], 0

    def doc(self, repo, so):
        assert (repo, so) == (REPO, 697)
        x = self.chuoi[min(self.lan, len(self.chuoi) - 1)]
        self.lan += 1
        return x

    def lam_phat(self, lenh):
        self.phat.append(lenh)
        return ""


def test_chay_cho_ban_gop_moi_roi_phat_dung_workflow_dung_dau_vao():
    g = _GiaGh([(_pr(), [X, D], True), (_pr(), [B, D], False), (_pr(), [B, D], True)])
    ma = C.chay(697, REPO, doc=g.doc, lay_tep=lambda r, s: ["tools/a.py"], phat=g.lam_phat,
                ngu=lambda s: setattr(g, "ngu", g.ngu + 1), so_cay=lambda *a: False)
    assert ma == 0 and g.lan == 3 and g.ngu == 2
    assert [x[2] for x in g.phat] == ["offline-ci.yml", "gia-lap-16.yml"], "dot-bien không khớp paths ⇒ không phát"
    assert g.phat[0] == ["workflow", "run", "offline-ci.yml", "--repo", REPO, "--ref", "claude/x",
                         "-f", "pr=697", "-f", f"merge_sha={G}", "-f", f"head_sha={D}"]


def test_chay_hong_hoac_het_gio_thi_khong_phat_gi():
    g = _GiaGh([(_pr(mergeable=False, merge_commit_sha=None), None, None)])
    assert C.chay(697, REPO, doc=g.doc, lay_tep=lambda r, s: ["tools/a.py"], phat=g.lam_phat, ngu=lambda s: None) == 1
    assert g.phat == []
    g = _GiaGh([(_pr(), [B, D], False)])
    assert C.chay(697, REPO, cho_toi_da=0, doc=g.doc, lay_tep=lambda r, s: ["tools/a.py"], phat=g.lam_phat,
                  ngu=lambda s: None) == 1
    assert g.phat == []


def test_chay_phat_loi_tra_ma_2_va_goi_y_nhanh_cu(capsys):
    def hong(lenh):
        raise RuntimeError("could not create workflow dispatch event: HTTP 422: Unexpected inputs provided: [pr]")
    g = _GiaGh([(_pr(), [B, D], True)])
    assert C.chay(697, REPO, doc=g.doc, lay_tep=lambda r, s: ["README.md"], phat=hong, ngu=lambda s: None) == 2
    assert "gộp nền vào nhánh" in capsys.readouterr().err


def test_chay_thu_chi_in_khong_phat(capsys):
    g = _GiaGh([(_pr(), [B, D], True)])
    assert C.chay(697, REPO, thu=True, doc=g.doc, lay_tep=lambda r, s: ["README.md"], phat=g.lam_phat,
                  ngu=lambda s: None) == 0
    assert g.phat == [] and "(thử) gh workflow run offline-ci.yml" in capsys.readouterr().out


# ══════════════════════════════ kiểm lượt phát lại (trong job CI) ══════════════════════════════
@pytest.mark.parametrize("so_pr,sha_luot,dau,gop,head,cha,dat", [
    ("697", D, D, G, G, [B, D], True),
    ("", D, D, G, G, [B, D], False),        # chạy tay điền thiếu
    ("697", D, "", G, G, [B, D], False),
    ("697", D, D, "", G, [B, D], False),
    ("697", X, D, G, G, [B, D], False),     # nhánh vừa có commit mới: check gắn sang commit khác
    ("697", D, D, G, X, [B, D], False),     # mã đã lấy không phải bản gộp đã kiểm
    ("697", D, D, G, G, [B, X], False),     # bản gộp của commit khác
    ("697", D, D, G, G, [D], False),        # không phải commit gộp
])
def test_kiem_luot(so_pr, sha_luot, dau, gop, head, cha, dat):
    assert C.kiem_luot(so_pr, sha_luot, dau, gop, head, cha)[0] is dat


def _git(thu_muc: Path, *a: str) -> str:
    return subprocess.run(["git", "-C", str(thu_muc), *a], capture_output=True, text=True, check=True).stdout.strip()


def _commit(thu_muc: Path, ten: str) -> str:
    (thu_muc / ten).write_text(ten, encoding="utf-8", newline="\n")
    _git(thu_muc, "add", ten)
    _git(thu_muc, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", ten)
    return _git(thu_muc, "rev-parse", "HEAD")


@pytest.fixture()
def kho_nen(tmp_path):
    """Kho «origin» có nhánh nền: c0 → gộp PR dưới (cha thứ hai = đầu PR dưới x1) → gộp PR trên-cũ."""
    o = tmp_path / "origin"
    o.mkdir()
    _git(o, "init", "-q", "-b", NEN)
    c0 = _commit(o, "c0")
    _git(o, "checkout", "-q", "-b", "pr-duoi")
    x1 = _commit(o, "x1")
    _git(o, "checkout", "-q", NEN)
    _commit(o, "c1")
    _git(o, "-c", "user.name=t", "-c", "user.email=t@t", "merge", "-q", "--no-ff", "-m", "gop", "pr-duoi")
    m1 = _git(o, "rev-parse", "HEAD")
    return o, {"c0": c0, "x1": x1, "m1": m1}


@pytest.mark.parametrize("nong", [False, True])
def test_tren_duong_nen_chi_nhan_duong_first_parent(kho_nen, tmp_path, nong):
    o, sha = kho_nen
    ban = tmp_path / ("nong" if nong else "day")
    lenh = ["git", "clone", "-q", "--no-local"] + (["--depth", "1"] if nong else []) + ["-b", NEN, o.as_uri(), str(ban)]
    subprocess.run(lenh, check=True, capture_output=True)
    assert C.tren_duong_nen(ban, sha["m1"]) is True
    assert C.tren_duong_nen(ban, sha["c0"]) is True
    assert C.tren_duong_nen(ban, sha["x1"]) is False, "đầu PR dưới vào nền qua cha THỨ HAI — không phải đỉnh nền"
    assert C.tren_duong_nen(tmp_path / "khong-co", sha["m1"]) is None


def test_cha_cua_head_doc_duoc_tren_ban_sao_nong(kho_nen, tmp_path):
    o, sha = kho_nen
    ban = tmp_path / "nong"
    subprocess.run(["git", "clone", "-q", "--no-local", "--depth", "1", "-b", NEN, o.as_uri(), str(ban)], check=True,
                   capture_output=True)
    head, cha = C._cha_cua_head(ban)
    assert head == sha["m1"] and cha[1] == sha["x1"] and len(cha) == 2
    assert C.kiem_luot("1", sha["x1"], sha["x1"], sha["m1"], head, cha)[0] is True


def test_lenh_kiem_luot_ma_thoat_theo_ket_qua(monkeypatch, capsys):
    """Bước CI chỉ đỏ được nếu MÃ THOÁT đỏ — in «⛔» mà trả 0 thì job vẫn xanh."""
    monkeypatch.setattr(C, "_cha_cua_head", lambda goc: (G, [B, D]))
    for k, v in {"SO_PR": "697", "SHA_LUOT": D, "DAU_PR": D, "BAN_GOP": G}.items():
        monkeypatch.setenv(k, v)
    assert C.main(["kiem-luot"]) == 0
    monkeypatch.setenv("SHA_LUOT", X)
    assert C.main(["kiem-luot"]) == 1
    assert "⛔" in capsys.readouterr().err
