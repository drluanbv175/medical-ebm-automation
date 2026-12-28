#!/usr/bin/env python3
"""Chạy lại CI cho PR xếp chồng khi GitHub đổi base của nó sang nhánh nền (17/12/2026).

VÌ SAO
  Đo 17/12/2026 06:25: 30 lượt CI xếp hàng, trần 20 job đồng thời của tài khoản. Chuỗi 7 PR xếp chồng
  (#688 → #690 → #693 → #694 → #695 → #696 → #697, mỗi PR nhắm nhánh của PR ngay dưới) chạy ĐỦ ba workflow ở MỌI lần
  đẩy — kết quả không dùng được để gộp vào nhánh nền (bản gộp thử là với nhánh của PR dưới, không phải nhánh nền).
  Nay `offline-ci.yml`, `gia-lap-16.yml`, `dot-bien-dinh-ky.yml` chỉ nhận `pull_request` của PR nhắm NHÁNH NỀN.

  Khi PR dưới gộp và nhánh của nó bị xoá, GitHub tự đổi base của PR trên sang nhánh nền và báo bằng sự kiện
  `pull_request` loại `edited` (kèm `changes.base`). Ba workflow CI KHÔNG nghe `edited`: sự kiện này cũng bắn khi chỉ
  sửa tiêu đề/mô tả, và một lượt «mọi job bị bỏ qua» trên đầu PR đã được ghi nhận làm luật bảo vệ nhánh coi check bắt
  buộc là «expected» (chặn gộp) hoặc che kết quả lượt thật. Thay vào đó workflow nhỏ `ci-doi-nen.yml` nghe `edited`,
  chỉ làm việc khi base thực sự đổi, rồi gọi công cụ này:

    1. chờ GitHub tính xong bản gộp thử MỚI (cha thứ nhất = một đỉnh của nhánh nền, trên đường first-parent; cha thứ
       hai = đầu PR) — ngay sau khi đổi base, `merge_commit_sha` có thể vẫn là bản gộp với nhánh cũ;
    2. chọn workflow cần chạy theo `paths` của chính workflow (đọc văn bản tệp, cùng luật glob của GitHub);
    3. `gh workflow run <wf> --ref <nhánh đầu PR> -f pr -f merge_sha -f head_sha`. Lượt phát lại gắn check vào ĐÚNG
       đầu PR (check bắt buộc `ci-ok` nằm ở đó), lấy mã ở bản gộp thử, và bước «kiem-luot» trong từng job thử lại
       rằng mã đã lấy đúng là bản gộp của đúng đầu PR — lệch ⇒ ĐỎ.

  Không gì ở đây nới chốt: PR thiếu lượt phát lại thì vẫn THIẾU `ci-ok` (bị chặn gộp), không bao giờ được coi là xanh.

BẢN GỘP THỬ CŨ (28/12/2026, đo trên mọi lượt chạy thật từ 17/12)
  11/17 lượt đỏ, đều vì chờ hết 10 phút mà GitHub không tính lại bản gộp thử sau khi TỰ đổi base (lượt nào GitHub có
  tính lại thì xong ngay ở vòng đầu). Ở 5/10 PR đó cây tệp của bản gộp cũ trùng từng byte với cây git tự gộp từ nền
  mới + đầu PR: thử trên bản cũ chính là thử mã sẽ vào nền ⇒ phát ngay.
  Khác cây dù một byte, hay không đo được ⇒ vẫn chờ, hết giờ thì ĐỎ; cách gỡ là gộp nền vào nhánh PR rồi đẩy.

LỆNH
  python3 tools/ci_doi_nen.py chay --pr <số> [--repo <chủ/tên>] [--thu]   # --thu: chỉ in, không phát
  python3 tools/ci_doi_nen.py kiem-luot                                    # trong job CI (biến môi trường bên dưới)

Đường dự phòng: gộp nền vào nhánh PR rồi đẩy (luôn chạy CI như mọi PR). GitHub không bắn `edited`, hay lượt đỏ vì mạng:
`gh workflow run ci-doi-nen.yml -f pr=<số>` (cùng đường kiểm này).
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path
from typing import Callable, Dict, List, Optional, Sequence, Tuple

GOC = Path(__file__).resolve().parent.parent
NHANH_NEN = "feat/r1-1-2-design-gap-remediation"
THU_MUC_WF = Path(".github") / "workflows"
# Ba workflow CI được phát lại, theo thứ tự. `offline-ci.yml` (check bắt buộc `ci-ok`) không có `paths` ⇒ luôn chạy.
WORKFLOW_CI: Tuple[str, ...] = ("offline-ci.yml", "gia-lap-16.yml", "dot-bien-dinh-ky.yml")
# 21/12/2026 (bác sĩ «Duyệt A», gói audit/GOI-QUYET-DINH-GIAM-TAI-CI_20261221.md): hai workflow NẶNG không chạy cho PR
# NHÁP — chạy khi PR chuyển «sẵn sàng» (`ready_for_review`). `offline-ci.yml` (check `ci-ok`) vẫn chạy cho mọi PR.
WORKFLOW_NANG: Tuple[str, ...] = ("gia-lap-16.yml", "dot-bien-dinh-ky.yml")

# Kết luận một lần đo bản gộp thử
OK, CHO, HONG = "OK", "CHO", "HONG"

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")


# ══════════════════════════════ đọc khối `on.pull_request` của workflow ══════════════════════════════
def _khoi_con(dong: Sequence[str], dau: int, thut: int) -> List[str]:
    """Các dòng con (thụt sâu hơn `thut`) ngay sau dòng `dau`; dừng ở dòng cùng hoặc nông hơn mức thụt."""
    ra: List[str] = []
    for d in dong[dau + 1:]:
        if d.strip() and not d.lstrip().startswith("#") and len(d) - len(d.lstrip(" ")) <= thut:
            break
        ra.append(d)
    return ra


def _khoi_pull_request(van_ban: str) -> List[str]:
    """Dòng của khối `pull_request:` nằm trong `on:` ở gốc tệp — không có ⇒ ValueError (workflow không nhận PR)."""
    dong = van_ban.splitlines()
    try:
        i_on = next(i for i, d in enumerate(dong) if d.rstrip() == "on:")
    except StopIteration:
        raise ValueError("không thấy khoá `on:` ở gốc workflow") from None
    khoi_on = _khoi_con(dong, i_on, 0)
    for j, d in enumerate(khoi_on):
        if d.rstrip() == "  pull_request:":
            return _khoi_con(khoi_on, j, 2)
    raise ValueError("workflow không có `on.pull_request`")


def _danh_sach(khoi: Sequence[str], khoa: str) -> Optional[List[str]]:
    """Danh sách của khoá `khoa` (mức thụt 4) trong khối pull_request: dạng `[ "a", "b" ]` hoặc từng dòng `- "a"`.
    None khi khoá vắng."""
    for j, d in enumerate(khoi):
        m = re.match(rf"^    {re.escape(khoa)}:\s*(.*)$", d)
        if not m:
            continue
        sau = m.group(1).split(" #", 1)[0].strip()
        if sau:
            if not (sau.startswith("[") and sau.endswith("]")):
                raise ValueError(f"`{khoa}` dạng lạ: {sau[:60]}")
            return [x.strip().strip("\"'") for x in sau[1:-1].split(",") if x.strip()]
        ra = []
        for c in _khoi_con(khoi, j, 4):
            mc = re.match(r"^\s+- (.+)$", c)
            if mc:
                ra.append(mc.group(1).split(" #", 1)[0].strip().strip("\"'"))
        return ra
    return None


def doc_paths(van_ban: str) -> Optional[List[str]]:
    """`on.pull_request.paths` của workflow, GIỮ THỨ TỰ; None = không lọc theo đường dẫn (mọi PR đều chạy).

    Mẫu phủ định `!…` được hỗ trợ theo luật GitHub (xem `can_chay`); danh sách chỉ có mẫu phủ định thì GitHub không
    nhận ⇒ ValueError. `paths-ignore` chưa được hỗ trợ ⇒ ValueError (không đoán — thà phát lại thừa còn hơn sót)."""
    khoi = _khoi_pull_request(van_ban)
    if _danh_sach(khoi, "paths-ignore") is not None:
        raise ValueError("`paths-ignore` chưa được hỗ trợ — thêm luật vào tools/ci_doi_nen.py trước khi dùng")
    mau = _danh_sach(khoi, "paths")
    if mau is not None and mau and all(m.startswith("!") for m in mau):
        raise ValueError("`paths` chỉ có mẫu phủ định `!…` — GitHub đòi ít nhất một mẫu dương")
    return mau


def doc_nhanh_pr(van_ban: str) -> Optional[List[str]]:
    """`on.pull_request.branches` (lọc theo BASE của PR); None khi không lọc."""
    return _danh_sach(_khoi_pull_request(van_ban), "branches")


def doc_loai_pr(van_ban: str) -> Optional[List[str]]:
    """`on.pull_request.types`; None = mặc định của GitHub (opened, synchronize, reopened)."""
    return _danh_sach(_khoi_pull_request(van_ban), "types")


# ══════════════════════════════ khớp đường dẫn theo luật glob của GitHub ══════════════════════════════
def glob_sang_regex(mau: str) -> "re.Pattern[str]":
    """Mẫu lọc đường dẫn của GitHub Actions: `**` khớp mọi ký tự kể cả `/`; `*` và `?` KHÔNG vượt qua `/`.

    Không dùng `fnmatch`: «*» của nó khớp cả «/», rộng hơn GitHub."""
    ra, i = [], 0
    while i < len(mau):
        if mau.startswith("**", i):
            ra.append(".*")
            i += 2
        elif mau[i] == "*":
            ra.append("[^/]*")
            i += 1
        elif mau[i] == "?":
            ra.append("[^/]")
            i += 1
        else:
            ra.append(re.escape(mau[i]))
            i += 1
    return re.compile("".join(ra) + r"\Z")


def tep_duoc_tinh(mau_paths: Sequence[str], tep: str) -> bool:
    """Một tệp có được `paths` tính là «đổi» không — luật GitHub: xét mẫu THEO THỨ TỰ, mẫu khớp SAU CÙNG quyết định;
    mẫu `!…` khớp ⇒ loại, mẫu dương khớp ⇒ nhận lại. Không mẫu nào khớp ⇒ không tính."""
    duoc = False
    for m in mau_paths:
        phu_dinh = m.startswith("!")
        if glob_sang_regex(m[1:] if phu_dinh else m).match(tep):
            duoc = not phu_dinh
    return duoc


def can_chay(mau_paths: Optional[Sequence[str]], tep_doi: Sequence[str]) -> bool:
    """Workflow có chạy cho PR đổi các tệp `tep_doi` không (None ⇒ luôn chạy): chạy khi ÍT NHẤT MỘT tệp được tính."""
    if mau_paths is None:
        return True
    return any(tep_duoc_tinh(mau_paths, t) for t in tep_doi)


# ══════════════════════════════ kiểm bản gộp thử của PR (thuần, không mạng) ══════════════════════════════
def kiem_ban_gop(pr: Dict, cha_me: Optional[Sequence[str]], tren_nen: Optional[bool], repo: str,
                 cung_cay: Optional[bool] = None) -> Tuple[str, str]:
    """(OK|CHO|HONG, lý do). OK chỉ khi bản gộp thử là gộp ĐẦU PR HIỆN TẠI vào MỘT ĐỈNH CỦA NHÁNH NỀN.

    Đo 17/12/2026 trên PR thật: GitHub KHÔNG tính lại bản gộp thử mỗi khi nhánh nền tiến (#698, #685: cha thứ nhất
    vẫn là f1f11e8d trong khi nền đã ở 33d89c6a) và `base.sha` đi cùng bản gộp đó — nên không đòi «đỉnh nền HIỆN TẠI»
    (chờ vô hạn), mà đòi: cha = [`base.sha`, đầu PR] và `base.sha` nằm trên đường first-parent của nhánh nền
    (`tren_nen`). Bản gộp CŨ sau khi đổi base có cha thứ nhất là đỉnh nhánh của PR dưới — commit đó vào nhánh nền
    qua cha THỨ HAI của commit gộp, không bao giờ nằm trên đường first-parent ⇒ bị loại.

    `cung_cay` (28/12/2026) = `cay_ban_gop_trung` đã đo: bản gộp thử tuy còn với nhánh cũ nhưng cây tệp trùng từng byte
    với bản gộp `base.sha` + đầu PR. Chỉ True mới mở; vẫn đòi đúng hai cha, cha thứ hai là đầu PR, `base.sha` trên nền.

    CHO = GitHub chưa tính xong (thử lại); HONG = không bao giờ thành (PR đóng, sai base, xung đột, nhánh từ fork)."""
    if pr.get("state") != "open":
        return HONG, f"PR không mở (state={pr.get('state')})"
    base = pr.get("base") or {}
    if base.get("ref") != NHANH_NEN:
        return HONG, f"base của PR là «{base.get('ref')}», không phải nhánh nền {NHANH_NEN}"
    dau = pr.get("head") or {}
    if ((dau.get("repo") or {}).get("full_name") or "") != repo:
        return HONG, "nhánh đầu PR không nằm trong repo này (fork) — không phát lại CI"
    if pr.get("mergeable") is None:
        return CHO, "GitHub chưa tính xong khả năng gộp"
    if pr.get("mergeable") is False:
        return HONG, "PR xung đột với nhánh nền — gộp nền vào nhánh PR rồi đẩy (sự kiện synchronize sẽ chạy CI)"
    gop = str(pr.get("merge_commit_sha") or "")
    if not gop:
        return CHO, "chưa có bản gộp thử"
    if not cha_me:
        return CHO, "chưa đọc được cha của bản gộp thử"
    nen, dau_sha = str(base.get("sha") or ""), str(dau.get("sha") or "")
    if list(cha_me) != [nen, dau_sha]:
        if cung_cay is True and tren_nen and len(cha_me) == 2 and cha_me[1] == dau_sha:
            return OK, (f"bản gộp thử {gop[:8]} còn là với nhánh cũ @{str(cha_me[0])[:8]}, nhưng cây tệp trùng từng "
                        f"byte với bản gộp nhánh nền @{nen[:8]} + đầu PR {dau_sha[:8]}")
        return CHO, (f"bản gộp thử {gop[:8]} có cha {[str(c)[:8] for c in cha_me]} ≠ [base.sha {nen[:8]}, "
                     f"đầu PR {dau_sha[:8]}] — GitHub chưa tính lại")
    if tren_nen is None:
        return CHO, f"chưa xác định được {nen[:8]} có trên đường first-parent của {NHANH_NEN} không"
    if not tren_nen:
        return CHO, (f"cha thứ nhất {nen[:8]} KHÔNG nằm trên đường first-parent của {NHANH_NEN} — bản gộp thử còn là "
                     "với nhánh base cũ (GitHub chưa tính lại sau đổi base)")
    return OK, f"bản gộp thử {gop[:8]} = nhánh nền @{nen[:8]} + đầu PR {dau_sha[:8]}"


def tren_duong_nen(goc: Path, sha: str, so_commit: int = 1000) -> Optional[bool]:
    """`sha` có nằm trên đường first-parent (≤ `so_commit` commit gần nhất) của nhánh nền ở origin không.
    None khi git/mạng hỏng. Bản sao nông (checkout CI) thì kéo sâu `so_commit`; bản sao đầy đủ thì kéo thường."""
    def g(*a: str) -> str:
        return subprocess.run(["git", "-C", str(goc), *a], capture_output=True, text=True, check=True,
                              timeout=300).stdout
    try:
        keo = ["fetch", "--quiet", "--no-tags", "origin", f"+refs/heads/{NHANH_NEN}:refs/remotes/origin/{NHANH_NEN}"]
        if g("rev-parse", "--is-shallow-repository").strip() == "true":
            keo.insert(2, f"--depth={so_commit}")
        g(*keo)
        ds = g("rev-list", "--first-parent", f"--max-count={so_commit}", f"refs/remotes/origin/{NHANH_NEN}").split()
    except (subprocess.SubprocessError, OSError):
        return None
    return sha in ds


def cay_ban_gop_trung(goc: Path, so_pr: int, nen: str, dau: str, gop: str, so_commit: int = 1000) -> Optional[bool]:
    """Cây tệp của bản gộp thử `gop` có trùng TỪNG BYTE với cây git tự gộp từ `nen` + `dau` không.
    None khi chưa đo được: git/mạng hỏng, thiếu commit, hoặc hai bên xung đột (`merge-tree` trả mã 1) — không bao giờ
    coi là trùng. Chỉ kéo đối tượng về, không tạo ref nào trong bản sao."""
    def g(*a: str) -> str:
        return subprocess.run(["git", "-C", str(goc), *a], capture_output=True, text=True, check=True,
                              timeout=300).stdout
    try:
        keo = ["fetch", "--quiet", "--no-tags", "origin", f"refs/pull/{so_pr}/head", f"refs/pull/{so_pr}/merge"]
        if g("rev-parse", "--is-shallow-repository").strip() == "true":
            keo.insert(2, f"--depth={so_commit}")
        g(*keo)
        tu_gop = g("merge-tree", "--write-tree", nen, dau).split()
        return tu_gop[:1] == g("rev-parse", "--verify", f"{gop}^{{tree}}").split()
    except (subprocess.SubprocessError, OSError):
        return None


# ══════════════════════════════ gọi GitHub (gh) ══════════════════════════════
def _gh(*tham_so: str) -> str:
    r = subprocess.run(["gh", *tham_so], capture_output=True, text=True, encoding="utf-8", errors="replace",
                       timeout=120)
    if r.returncode != 0:
        raise RuntimeError(f"gh {' '.join(tham_so[:3])}…: mã {r.returncode}: {(r.stderr or r.stdout).strip()[:300]}")
    return r.stdout


def _gh_json(duong: str) -> object:
    return json.loads(_gh("api", duong) or "null")


def doc_trang_thai(repo: str, so_pr: int, goc: Path = GOC) -> Tuple[Dict, Optional[List[str]], Optional[bool]]:
    """(PR, cha của bản gộp thử hoặc None, `base.sha` có trên đường first-parent của nhánh nền) — GitHub + git."""
    pr = _gh_json(f"repos/{repo}/pulls/{so_pr}")
    if not isinstance(pr, dict):
        raise RuntimeError("API PR trả về không phải đối tượng")
    cha, tren = None, None
    if pr.get("merge_commit_sha") and pr.get("mergeable"):
        cm = _gh_json(f"repos/{repo}/commits/{pr['merge_commit_sha']}")
        cha = [p.get("sha") for p in (cm or {}).get("parents") or []] if isinstance(cm, dict) else None
        if cha and (pr.get("base") or {}).get("sha"):
            tren = tren_duong_nen(goc, pr["base"]["sha"])
    return pr, cha, tren


def tep_doi_cua_pr(repo: str, so_pr: int) -> List[str]:
    out = _gh("api", "--paginate", f"repos/{repo}/pulls/{so_pr}/files?per_page=100", "--jq", ".[].filename")
    return [d.strip() for d in out.splitlines() if d.strip()]


def chon_workflow(goc: Path, tep_doi: Sequence[str], nhap: bool = False) -> List[Tuple[str, bool, str]]:
    """[(tệp workflow, có chạy, lý do)] theo `paths` của chính tệp workflow ở cây `goc`.
    `nhap` (PR nháp) ⇒ bỏ qua `WORKFLOW_NANG`, như điều kiện `draft` trong chính các workflow đó."""
    ra = []
    for wf in WORKFLOW_CI:
        if nhap and wf in WORKFLOW_NANG:
            ra.append((wf, False, "PR nháp — CI nặng chạy khi PR chuyển «sẵn sàng» (ready_for_review)"))
            continue
        mau = doc_paths((goc / THU_MUC_WF / wf).read_text(encoding="utf-8"))
        co = can_chay(mau, tep_doi)
        ra.append((wf, co, "không lọc đường dẫn" if mau is None else
                   ("PR đổi tệp khớp `paths`" if co else "PR không đổi tệp nào khớp `paths`")))
    return ra


def chay(so_pr: int, repo: str, goc: Path = GOC, thu: bool = False, cho_toi_da: float = 600, nghi: float = 15,
         doc: Callable[[str, int], Tuple[Dict, Optional[List[str]], Optional[bool]]] = doc_trang_thai,
         lay_tep: Callable[[str, int], List[str]] = tep_doi_cua_pr,
         phat: Callable[[List[str]], str] = lambda lenh: _gh(*lenh),
         ngu: Callable[[float], None] = time.sleep,
         so_cay: Optional[Callable[[int, str, str, str], Optional[bool]]] = None) -> int:
    """Chờ bản gộp thử mới rồi phát lại các workflow CI cần chạy. Mã: 0 xong · 1 hỏng/hết giờ · 2 phát lỗi.
    `doc`, `lay_tep`, `phat`, `ngu`, `so_cay` thay được khi kiểm thử (mặc định: GitHub thật qua `gh`, git ở `goc`)."""
    bat_dau = time.monotonic()
    so_cay = so_cay or (lambda *a: cay_ban_gop_trung(goc, *a))
    da_so: Dict[Tuple[str, str, str], Optional[bool]] = {}      # (nền, đầu PR, bản gộp) → đã so một lần thì thôi
    while True:
        pr, cha, tren = doc(repo, so_pr)
        kq, ly_do = kiem_ban_gop(pr, cha, tren, repo)
        if kq == CHO and tren and cha and cha[-1] == pr["head"]["sha"]:     # bản gộp của đúng đầu PR, với nhánh cũ
            bo_ba = (pr["base"]["sha"], pr["head"]["sha"], pr["merge_commit_sha"])
            if da_so.get(bo_ba) is None:
                da_so[bo_ba] = so_cay(so_pr, *bo_ba)
            kq, ly_do = kiem_ban_gop(pr, cha, tren, repo, cung_cay=da_so[bo_ba])
        print(f"PR #{so_pr}: {kq} — {ly_do}", flush=True)
        if kq == OK:
            break
        if kq == HONG or time.monotonic() - bat_dau >= cho_toi_da:
            nhanh_pr = (pr.get("head") or {}).get("ref")
            print("⛔ KHÔNG phát lại CI — PR vẫn THIẾU `ci-ok` (bị chặn gộp, không bao giờ coi là xanh). "
                  f"Cách gỡ: gộp nền vào nhánh PR rồi đẩy (ở nhánh «{nhanh_pr}»: git merge origin/{NHANH_NEN}), "
                  "CI chạy như mọi PR. Chỉ khi lý do trên là chưa đọc được dữ liệu (mạng, git) mới chạy lại: "
                  f"gh workflow run ci-doi-nen.yml -f pr={so_pr}", file=sys.stderr)
            return 1
        ngu(nghi)
    dau, nhanh, gop = pr["head"]["sha"], pr["head"]["ref"], pr["merge_commit_sha"]
    tep = lay_tep(repo, so_pr)
    loi = 0
    for wf, co, vi_sao in chon_workflow(goc, tep, nhap=bool(pr.get("draft"))):
        if not co:
            print(f"  ⏭ {wf}: {vi_sao}")
            continue
        lenh = ["workflow", "run", wf, "--repo", repo, "--ref", nhanh,
                "-f", f"pr={so_pr}", "-f", f"merge_sha={gop}", "-f", f"head_sha={dau}"]
        if thu:
            print(f"  (thử) gh {' '.join(lenh)}")
            continue
        try:
            phat(lenh)
            print(f"  ▶ {wf}: đã phát trên {nhanh}@{dau[:8]}, mã thử = bản gộp {gop[:8]} ({vi_sao})")
        except RuntimeError as e:
            loi = 2
            goi_y = (" — nhánh đầu PR còn workflow cũ chưa có đầu vào pr/merge_sha/head_sha: gộp nền vào nhánh rồi đẩy"
                     if "Unexpected inputs" in str(e) or "unexpected inputs" in str(e).lower() else "")
            print(f"  ✗ {wf}: {e}{goi_y}", file=sys.stderr)
    return loi


# ══════════════════════════════ kiểm trong job CI của lượt phát lại ══════════════════════════════
def kiem_luot(so_pr: str, sha_luot: str, dau_pr: str, ban_gop: str, head: str,
              cha_me: Sequence[str]) -> Tuple[bool, str]:
    """Lượt phát lại chỉ hợp lệ khi: đủ ba đầu vào (pr, merge_sha, head_sha — chạy tay chỉ điền một phần thì lượt
    vẫn vào nhóm concurrency của PR mà lấy mã sai), check gắn vào đúng đầu PR đã kiểm (`sha_luot` = `dau_pr`), mã đã
    lấy đúng là bản gộp đã kiểm (`head` = `ban_gop`), và bản gộp đó có đúng hai cha với cha thứ hai là đầu PR."""
    if not (so_pr and dau_pr and ban_gop):
        return False, "thiếu đầu vào pr/head_sha/merge_sha — lượt phát lại phải điền đủ cả ba (hoặc để trống cả ba)"
    if sha_luot != dau_pr:
        return False, (f"lượt gắn check vào {sha_luot[:8]} nhưng đầu PR đã kiểm là {dau_pr[:8]} — nhánh vừa có commit "
                       "mới; lượt synchronize của commit đó sẽ chạy CI")
    if head != ban_gop:
        return False, f"mã đã lấy {head[:8]} ≠ bản gộp đã kiểm {ban_gop[:8]}"
    if len(cha_me) != 2 or cha_me[1] != dau_pr:
        return False, f"bản gộp {ban_gop[:8]} có cha {[c[:8] for c in cha_me]} — cha thứ hai phải là đầu PR"
    return True, f"mã thử = bản gộp {ban_gop[:8]} của đầu PR {dau_pr[:8]}"


def _cha_cua_head(goc: Path) -> Tuple[str, List[str]]:
    """(HEAD, cha của HEAD) — đọc thẳng đối tượng commit, chạy được cả trên bản sao nông (fetch-depth 1)."""
    def g(*a: str) -> str:
        return subprocess.run(["git", "-C", str(goc), *a], capture_output=True, text=True, check=True).stdout
    return g("rev-parse", "HEAD").strip(), re.findall(r"(?m)^parent ([0-9a-f]{40})$", g("cat-file", "-p", "HEAD"))


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="lenh", required=True)
    c = sub.add_parser("chay", help="chờ bản gộp thử mới rồi phát lại CI cho một PR")
    c.add_argument("--pr", type=int, required=True)
    c.add_argument("--repo", default=os.environ.get("GITHUB_REPOSITORY", "drluanbv175/medical-ebm-automation"))
    c.add_argument("--thu", action="store_true", help="chỉ in lệnh phát, không phát")
    sub.add_parser("kiem-luot", help="trong job CI: lượt phát lại lấy đúng bản gộp của đúng đầu PR (lệch ⇒ mã 1)")
    a = ap.parse_args(argv)
    if a.lenh == "chay":
        return chay(a.pr, a.repo, thu=a.thu)
    head, cha = _cha_cua_head(GOC)
    hop_le, ly_do = kiem_luot(os.environ.get("SO_PR", ""), os.environ.get("SHA_LUOT", ""), os.environ.get("DAU_PR", ""),
                              os.environ.get("BAN_GOP", ""), head, cha)
    print(("✅ " if hop_le else "⛔ ") + ly_do, file=sys.stdout if hop_le else sys.stderr)
    return 0 if hop_le else 1


if __name__ == "__main__":
    sys.exit(main())
