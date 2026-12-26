#!/usr/bin/env python3
"""HỒ SƠ ĐỀ TÀI THẬT Ở KHO RIÊNG TƯ — kiểm, chụp, lấy (23/12/2026).

Vì sao có. Repo này để công khai mà từng theo dõi 283 tệp hồ sơ của hai đề tài thật (đề cương, kế hoạch phân tích, hồ
sơ đạo đức). Bác sĩ quyết 23/12/2026: «Đồng ý, tạo kho riêng». Hồ sơ kèm lịch sử chuyển sang một kho git riêng tư; trên
đĩa hồ sơ vẫn ở đúng `exports/<đề tài>/` của cây chính, mọi công cụ đọc như cũ. Lịch sử cũ trên kho công khai không đổi.

Kho riêng là một kho git TRẦN ở máy (mặc định `~/.ebm-git/ho-so-de-tai.git`, đổi bằng `EBM_KHO_HO_SO`), đường dẫn tệp
trong đó giữ nguyên `exports/<đề tài>/…`. Lệnh git cần lịch sử hồ sơ thì chạy với biến môi trường `moi_truong_git()`.

Dùng (chạy ở cây chính):
    python3 tools/ho_so_rieng.py kiem [--tat-ca]                 # chỉ đọc
    python3 tools/ho_so_rieng.py chan-cong-khai                  # chỉ phép (1) của `kiem` — pre-commit gọi
    python3 tools/ho_so_rieng.py chup --ly-do "…" [--them exports/<đề tài>/<tệp mới> …] [--ghi]
    python3 tools/ho_so_rieng.py chup --nhap --ly-do "…" [--ghi]  # hồ sơ đang mở, chờ duyệt: lưu vào nhánh nháp
    python3 tools/ho_so_rieng.py lay [--vao <cây>]               # trải hồ sơ vào cây đang THIẾU (worktree, tệp lỡ mất)
    python3 tools/ho_so_rieng.py chup-goi --ly-do "…" [--ghi] audit/<gói> …   # gói của KHO GỐC chép nguyên văn hồ sơ

`kiem`: (1) kho công khai không theo dõi tệp nào của đề tài thật; (2) kho riêng có ở máy, nhánh `main` đã đẩy hết;
(3) đĩa so với kho riêng: tệp mất, tệp đổi chưa chụp. Mã 0 khớp · 1 có lệch · 2 không đo được (⚪ không phải đạt).
`chup`: chạy khô mặc định; `--ghi` mới commit và đẩy. Chỉ lấy tệp ĐÃ có trong kho riêng và tệp nêu đích danh ở `--them`;
trước khi commit chạy bốn chốt mà pre-commit của repo này chạy cho `exports/` (liêm chính nội dung · dự báo phá khoá ·
neo xuyên cổng · bí mật/PII) và mọi phép thử chấm chính hồ sơ thật (`tests/de_tai_mau.py::CHI_CHAY_KHI_CO_HO_SO` — CI
không có hồ sơ nên đây là nơi chúng chạy thật). Không bao giờ nhận: sổ cái và con dấu, `qms/`, toàn văn bài báo, kết quả
gọi API, số liệu người bệnh. Không xoá tệp khỏi kho riêng: tệp mất trên đĩa là SỰ CỐ, phải `lay` lại hoặc nêu đích danh
ở `--bo`.
`chup --nhap` (26/12/2026): hồ sơ mở qua CAPA nằm chờ bác sĩ duyệt nhiều tuần thì chốt đỏ là đúng, nhưng khi ấy không có
phiên bản nào được lưu. Bản nháp vào nhánh `nhap` của chính kho riêng: chốt bí mật/PII vẫn chặn cứng, bốn chốt còn lại
đỏ thì ghi nguyên vào lời commit. Nhánh `main` không đổi và `kiem` vẫn báo chưa chụp: bản nháp KHÔNG phải bản đạt.
`lay`: chỉ ghi tệp đang THIẾU, không bao giờ ghi đè tệp đang có; lấy từ bản nháp khi nó mới hơn `main`, và nói rõ. KHÔNG
ký, KHÔNG đổi số liệu.
`chup-goi` (26/12/2026): gói trình bác sĩ ở `audit/` của kho gốc (cũng công khai) phải chép nguyên văn hồ sơ thì ở nhánh
`goc` của kho riêng, cùng đường dẫn; kho gốc thôi theo dõi tệp đó và nêu đích danh ở `.gitignore`. Chỉ lưu tệp nêu tên,
sau chốt bí mật/PII; `kiem` so nhánh này với cây chính kho gốc. Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import argparse
import ast
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Set, Tuple

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE / "tools"))
import gate_contract as GC  # noqa: E402

BIEN_KHO = "EBM_KHO_HO_SO"
KHO_MAC_DINH = Path.home() / ".ebm-git" / "ho-so-de-tai.git"
NHANH = "main"
NHANH_NHAP = "nhap"
#: Gói trình bác sĩ của kho gốc, đường dẫn `audit/…`; không chung lịch sử với hồ sơ ở `main`.
NHANH_GOI = "goc"
#: Chốt duy nhất chặn cả bản nháp: bí mật hay dữ liệu định danh đã đẩy lên thì không lấy lại được.
CHOT_BI_MAT = "bí mật/PII"
#: Không bao giờ lên GitHub, kể cả kho riêng (lời duyệt 23/12/2026 chỉ gồm tệp từng ở GitHub).
CAM_LEN_KHO = re.compile(
    r"(^|/)(approval_ledger|qms/|toan_van|kiem_may_api|phan_bien_api|du_lieu|nhap_lieu|_luu_tru|_sao_luu|\.claude/|\.DS_Store)"
    r"|\.seal\.json|\.lock$|\.bak|(^|/)~\$|\.(sav|dta|rds|rdata|sqlite3?|db|parquet|pem|key)$", re.I)
DONG_NGUYEN_BYTE = "* -text !eol"
_BIEN_GIT = ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_COMMON_DIR", "GIT_PREFIX", "GIT_OBJECT_DIRECTORY")


class Loi(RuntimeError):
    """Không đo được hoặc không được phép làm — luôn kèm lý do."""


def kho() -> Optional[Path]:
    """Kho riêng ở máy này; None khi máy không có. Dưới pytest chỉ nhận kho do test khai (không chạm kho thật)."""
    khai = os.environ.get(BIEN_KHO, "").strip()
    if not khai and os.environ.get("PYTEST_CURRENT_TEST"):
        return None
    k = Path(khai).expanduser() if khai else KHO_MAC_DINH
    return k if (k / "HEAD").is_file() else None


def _sach() -> Dict[str, str]:
    return {k: v for k, v in os.environ.items() if k not in _BIEN_GIT}


def _git(*args: str, env: Optional[Dict[str, str]] = None, cwd: Path = BASE, dua_vao: Optional[bytes] = None) -> bytes:
    """Chạy git; mã khác 0 ⇒ Loi (không có đường nào nuốt lỗi thành «không có gì»)."""
    try:
        r = subprocess.run(["git", *args], cwd=str(cwd), env=env or _sach(), capture_output=True, input=dua_vao,
                           timeout=300)
    except (OSError, subprocess.SubprocessError) as exc:
        raise Loi(f"git {args[0]}: {type(exc).__name__}") from exc
    if r.returncode != 0:
        raise Loi(f"git {' '.join(args[:3])}: {r.stderr.decode('utf-8', 'replace').strip()[:200]}")
    return r.stdout


def _z(b: bytes) -> List[str]:
    return [x for x in b.decode("utf-8", "surrogateescape").split("\0") if x]


def ten_de_tai(duong: Path) -> Optional[Tuple[Path, str]]:
    """(gốc repo, mã đề tài) của một đường dẫn nằm trong `exports/<đề tài>/`; None khi không phải."""
    p = Path(duong).resolve()
    for d in (p, *p.parents):
        if d.parent.name == "exports":
            return d.parent.parent, d.name
    return None


def moi_truong_git(duong: Path) -> Optional[Dict[str, str]]:
    """Biến môi trường để `git` hỏi KHO RIÊNG cho hồ sơ ở `duong`; None khi hồ sơ này không thuộc kho riêng.

    Chỉ áp cho đề tài thật (`REAL_STUDY_DENYLIST`) có trong kho riêng ở máy: đề tài giả lập và máy không có kho riêng
    giữ cách hỏi cũ."""
    vt, k = ten_de_tai(duong), kho()
    if vt is None or k is None or not GC.is_real_study_denylisted(vt[1]):
        return None
    env = {**_sach(), "GIT_DIR": str(k), "GIT_WORK_TREE": str(vt[0]), "GIT_INDEX_FILE": str(k / "index")}
    try:
        if not _z(_git("ls-tree", "-z", "--name-only", NHANH, "--", f"exports/{vt[1]}", env=env)):
            return None
        if not (k / "index").is_file():
            _git("read-tree", NHANH, env=env)
    except Loi:
        return None
    return env


def giu_nguyen_byte(k: Path) -> None:
    """Kho riêng lưu tệp ĐÚNG TỪNG BYTE: `.gitattributes` của cây (`* text=auto eol=lf`) đổi CRLF thành LF khi `add`,
    nên bản trong kho khác tệp trên đĩa, `kiem` báo đổi mãi và `lay` trả về tệp khác bản gốc. `info/attributes` của
    chính kho thắng `.gitattributes`. Bit thực thi không theo dõi (như kho công khai): OneDrive đặt bit đó cho tệp văn
    bản mà nội dung không đổi, chốt neo xuyên cổng báo «đã sửa» oan (23/12/2026, một tệp .csv chặn cả lượt chụp)."""
    if _git("--git-dir", str(k), "config", "--default", "true", "--get", "core.fileMode").strip() != b"false":
        _git("--git-dir", str(k), "config", "core.fileMode", "false")
    p = k / "info" / "attributes"
    cu = p.read_text(encoding="utf-8") if p.is_file() else ""
    if DONG_NGUYEN_BYTE not in cu.splitlines():
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(cu + ("" if not cu or cu.endswith("\n") else "\n") + DONG_NGUYEN_BYTE + "\n", encoding="utf-8",
                     newline="\n")


def _ma(k: Path, ref: str) -> str:
    """Mã commit của một ref ở kho riêng; rỗng khi ref không có."""
    try:
        return _git("--git-dir", str(k), "rev-parse", "--verify", "-q", ref + "^{commit}").decode().strip()
    except Loi:
        return ""


def nhap_moi_hon(k: Path) -> str:
    """Mã bản nháp khi nó đi tiếp TỪ `main` hiện tại; rỗng khi không có nháp, hoặc `main` đã đi tiếp nên nháp cũ rồi."""
    chinh, nhap = _ma(k, f"refs/heads/{NHANH}"), _ma(k, f"refs/heads/{NHANH_NHAP}")
    if not nhap or nhap == chinh:
        return ""
    return nhap if _git("--git-dir", str(k), "merge-base", chinh, nhap).decode().strip() == chinh else ""


def tep_kho(k: Path, ban: str = NHANH) -> Dict[str, str]:
    """{đường dẫn: mã blob} ở một bản của kho riêng (mặc định nhánh chính)."""
    ra = _z(_git("--git-dir", str(k), "ls-tree", "-r", "-z", ban))
    return {x.partition("\t")[2]: x.partition("\t")[0].split()[2] for x in ra}


def ho_so_o_kho_cong_khai(repo: Path = BASE) -> List[str]:
    """Tệp của đề tài thật mà kho công khai (repo này) đang theo dõi ở chỉ mục."""
    return [p for p in _z(_git("-C", str(repo), "ls-files", "-z", "--", "exports"))
            if len(p.split("/")) >= 3 and GC.is_real_study_denylisted(p.split("/")[1])]


def so_dia(k: Path, goc: Path, ban: str = NHANH) -> Dict[str, List[str]]:
    """So tệp trên đĩa với kho riêng: {mat, doi}. Băm bằng `git hash-object` nên không phụ thuộc giờ sửa tệp."""
    cu = tep_kho(k, ban)
    con = [p for p in cu if (goc / p).is_file()]
    ra = _git("--git-dir", str(k), "hash-object", "--no-filters", "--stdin-paths",
              dua_vao="".join(f"{goc / p}\n" for p in con).encode("utf-8")).decode().split() if con else []
    if len(ra) != len(con):
        raise Loi("git hash-object trả thiếu dòng")
    return {"mat": sorted(set(cu) - set(con)), "doi": sorted(p for p, b in zip(con, ra) if cu[p] != b)}


def chua_day(k: Path) -> Optional[int]:
    """Số commit ở máy chưa đẩy lên kho riêng trên GitHub; None khi chưa từng đẩy/không đo được."""
    try:
        return int(_git("--git-dir", str(k), "rev-list", "--count", f"refs/remotes/origin/{NHANH}..{NHANH}"))
    except (Loi, ValueError):
        return None


def _ke(ds: Sequence[str], toi_da: Optional[int] = 5) -> str:
    n = len(ds) if toi_da is None else toi_da
    return "".join(f"\n      {x}" for x in ds[:n]) + (f"\n      … (+{len(ds) - n})" if len(ds) > n else "")


def chan_cong_khai(goc: Path = BASE, toi_da: Optional[int] = 5) -> int:
    """Kho công khai không được theo dõi tệp nào của đề tài thật. Đẩy lên rồi mới gỡ thì đã lộ ⇒ chặn trước commit."""
    try:
        lo = ho_so_o_kho_cong_khai(goc)
    except Loi as exc:
        print(f"⚪ không đo được kho công khai: {exc}")
        return 2
    if lo:
        print(f"🔴 kho CÔNG KHAI đang theo dõi {len(lo)} tệp hồ sơ đề tài thật:{_ke(lo, toi_da)}\n"
              "      bỏ khỏi chỉ mục: git rm --cached -- <tệp> (tệp trên đĩa ở lại), rồi chụp vào kho riêng")
        return 1
    print("🟢 kho công khai không theo dõi tệp hồ sơ nào của đề tài thật")
    return 0


def _dong_nhap(k: Path, goc: Path) -> str:
    """Một dòng về bản nháp: lúc nào, còn trùng đĩa không, đã lên GitHub chưa; rỗng khi chưa có. Chỉ là thông tin."""
    nhap = nhap_moi_hon(k)
    if not nhap:
        return ""
    d = so_dia(k, goc, nhap)
    khac = len(d["mat"]) + len(d["doi"])
    luc = _git("--git-dir", str(k), "log", "-1", "--date=format:%d/%m/%Y %H:%M", "--format=%cd", nhap).decode().strip()
    return (f"      bản nháp gần nhất: {nhap[:8]} lúc {luc}, "
            + (f"đĩa đã đổi thêm {khac} tệp" if khac else "trùng đĩa")
            + ("" if _ma(k, f"refs/remotes/origin/{NHANH_NHAP}") == nhap else " · CHƯA đẩy lên GitHub"))


def cay_kho_goc(goc: Path = BASE) -> Optional[Path]:
    """Cây chính của kho gốc đi cùng repo này; None khi không thấy, hoặc chỉ thấy một worktree của nó (ở đó gói vắng là
    đúng, không phải mất)."""
    import goc_ebm  # noqa: PLC0415

    cay = goc_ebm.tim_goc_ebm(goc)
    if not goc_ebm.la_goc_ebm(cay):
        return None
    try:
        chinh = _git("-C", str(cay), "config", "--get", "ebm.cayChinh").decode("utf-8", "replace").strip()
    except Loi:
        return cay
    return cay if Path(chinh).expanduser().resolve() == cay.resolve() else None


def _kiem_goi(k: Path, goc: Path, toi_da: Optional[int]) -> int:
    """So gói ở nhánh `goc` với cây chính kho gốc: 0 trùng, hoặc chưa lưu gói nào · 1 có lệch · 2 không đo được."""
    ban = _ma(k, f"refs/heads/{NHANH_GOI}")
    if not ban:
        return 0
    cay = cay_kho_goc(goc)
    if cay is None:
        print(f"⚪ không thấy cây chính của kho gốc: gói ở nhánh {NHANH_GOI} chưa so với đĩa")
        return 2
    d, tong = so_dia(k, cay, ban), len(tep_kho(k, ban))
    if d["mat"]:
        print(f"🔴 {len(d['mat'])}/{tong} gói của kho gốc MẤT trên đĩa:{_ke(d['mat'], toi_da)}\n"
              f"      lấy lại, ở gốc kho gốc: git --git-dir {k} show {NHANH_GOI}:<tệp> > <tệp>")
    if d["doi"]:
        print(f"🟡 {len(d['doi'])}/{tong} gói của kho gốc đã đổi, chưa lưu vào kho riêng:{_ke(d['doi'], toi_da)}\n"
              "      lưu: python3 tools/ho_so_rieng.py chup-goi --ly-do \"…\" --ghi <tệp>")
    day = _ma(k, f"refs/remotes/origin/{NHANH_GOI}") == ban
    if not day:
        print(f"🟡 nhánh {NHANH_GOI} của kho riêng còn bản chưa đẩy")
    if d["mat"] or d["doi"] or not day:
        return 1
    print(f"🟢 {tong}/{tong} gói của kho gốc trùng từng byte bản ở kho riêng")
    return 0


def kiem(goc: Path = BASE, tat_ca: bool = False) -> int:
    toi_da = None if tat_ca else 5
    ma = chan_cong_khai(goc, toi_da)
    k = kho()
    if k is None:
        print(f"⚪ máy này không có kho riêng ({BIEN_KHO} hoặc {KHO_MAC_DINH}) — phần so với kho riêng chưa đo")
        return ma or 2
    try:
        n, d = chua_day(k), so_dia(k, goc)
        tong = len(tep_kho(k))
        nhap = _dong_nhap(k, goc) if d["mat"] or d["doi"] else ""
        goi = _kiem_goi(k, goc, toi_da)
    except Loi as exc:
        print(f"⚪ không đo được kho riêng: {exc}")
        return ma or 2
    if n is None:
        print("⚪ không đo được kho riêng đã đẩy lên GitHub hay chưa")
        ma = ma or 2
    elif n:
        print(f"🟡 kho riêng còn {n} commit chưa đẩy")
        ma = 1
    if d["mat"]:
        ma = 1
        print(f"🔴 {len(d['mat'])}/{tong} tệp có trong kho riêng mà MẤT trên đĩa:{_ke(d['mat'], toi_da)}\n"
              "      lấy lại: python3 tools/ho_so_rieng.py lay")
    if d["doi"]:
        ma = 1
        print(f"🟡 {len(d['doi'])}/{tong} tệp trên đĩa đã đổi, chưa chụp vào kho riêng:{_ke(d['doi'], toi_da)}\n"
              "      chụp: python3 tools/ho_so_rieng.py chup --ly-do \"…\" --ghi"
              + ("" if nhap else "\n      chốt đỏ vì hồ sơ còn chờ bác sĩ duyệt: thêm --nhap để lưu bản nháp"))
    if nhap:
        print(nhap)
    if not d["mat"] and not d["doi"]:
        print(f"🟢 {tong}/{tong} tệp trên đĩa trùng từng byte bản ở kho riêng")
    return 1 if goi == 1 else ma or goi


def lay(vao: Path) -> int:
    """Ghi những tệp kho riêng có mà cây `vao` đang thiếu. Tệp đang có, dù khác, để nguyên và nêu số lượng."""
    k = kho()
    if k is None:
        print(f"⚪ máy này không có kho riêng ({BIEN_KHO} hoặc {KHO_MAC_DINH})")
        return 2
    nhap = nhap_moi_hon(k)
    d = so_dia(k, vao, nhap or NHANH)
    blob = tep_kho(k, nhap or NHANH)
    for p in d["mat"]:
        dich = vao / p
        dich.parent.mkdir(parents=True, exist_ok=True)
        dich.write_bytes(_git("--git-dir", str(k), "cat-file", "blob", blob[p]))
    print(f"🟢 đã ghi {len(d['mat'])} tệp còn thiếu vào {vao}"
          + (f" (từ BẢN NHÁP {nhap[:8]}, chưa qua đủ chốt)" if nhap else "") + (
        f" · {len(d['doi'])} tệp đang có KHÁC bản kho riêng, để nguyên:{_ke(d['doi'])}" if d["doi"] else ""))
    return 0


def _duong_hop_le(p: str, thu_muc_da_co: Set[str]) -> Optional[str]:
    """Lý do KHÔNG nhận một tệp mới; None khi nhận."""
    phan = p.split("/")
    if len(phan) < 3 or phan[0] != "exports" or ".." in phan or not GC.is_real_study_denylisted(phan[1]):
        return "không nằm trong exports/<đề tài thật>/"
    if CAM_LEN_KHO.search("/".join(phan[2:])):
        return "thuộc nhóm không bao giờ lên GitHub (sổ cái, con dấu, qms, toàn văn, kết quả API, số liệu, bản sao lưu)"
    if os.path.dirname(p) not in thu_muc_da_co:
        return "thư mục này chưa có tệp nào trong kho riêng — loại hồ sơ mới, bác sĩ quyết trước"
    return None


def phep_thu_ho_so(goc: Path) -> List[str]:
    """Mã pytest của các phép thử chấm hồ sơ thật, đọc từ danh sách khai (không nạp pytest)."""
    cay = ast.parse((goc / "tests" / "de_tai_mau.py").read_text(encoding="utf-8"))
    for nut in cay.body:
        if isinstance(nut, ast.Assign) and getattr(nut.targets[0], "id", "") == "CHI_CHAY_KHI_CO_HO_SO":
            ds = sorted(x.value for x in ast.walk(nut.value) if isinstance(x, ast.Constant))
            if ds:
                return [f"tests/{x}" for x in ds]
    raise Loi("tests/de_tai_mau.py không còn danh sách CHI_CHAY_KHI_CO_HO_SO")


def _chot(env: Dict[str, str], goc: Path, chi_bi_mat: bool = False) -> List[str]:
    """Bốn chốt pre-commit của repo cho `exports/` chạy trên phần đã stage của kho riêng, rồi phép thử chấm hồ sơ thật
    chạy trên tệp ở đĩa. Gói của kho gốc (`chi_bi_mat`) không phải hồ sơ nên chỉ qua chốt bí mật/PII. Trả danh sách
    lỗi."""
    import goc_ebm  # noqa: PLC0415
    import moi_truong_venv  # noqa: PLC0415

    bi_mat = goc_ebm.tim_goc_ebm(goc) / "tools" / "kiem_bi_mat_truoc_commit.py"
    # Phép thử không nhận biến GIT_* của kho riêng: nó đọc tệp trên đĩa, và có phép thử tự dựng repo git tạm.
    thu = {**_sach(), "EBM_DOI_HO_SO_THAT": "1"}
    cac = [("liêm chính nội dung", env, ["tools/verify_exports_integrity.py", "--staged"]),
           ("dự báo phá khoá", env, ["tools/so_khoa.py", "du-bao", "--staged"]),
           ("neo xuyên cổng", env, ["tools/neo_xuyen_cong.py", "kiem", "--staged"]),
           (CHOT_BI_MAT, env, [str(bi_mat), "--repo", str(goc)]),
           ("phép thử chấm hồ sơ thật", thu, ["-m", "pytest", "-q", "-p", "no:cacheprovider", *phep_thu_ho_so(goc)])]
    if chi_bi_mat:
        cac = [x for x in cac if x[0] == CHOT_BI_MAT]
    may = str(moi_truong_venv.python_venv() or sys.executable)
    loi = []
    for ten, bien, lenh in cac:
        try:
            r = subprocess.run([may, "-B", *lenh], cwd=str(goc), env={**bien, "PYTHONUTF8": "1"},
                               capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=600)
        except (OSError, subprocess.SubprocessError) as exc:
            loi.append(f"{ten}: không chạy được ({type(exc).__name__})")
            continue
        if r.returncode != 0:
            cuoi = [x for x in (r.stdout + r.stderr).splitlines() if x.strip()][-6:]
            loi.append(f"{ten} (mã {r.returncode}):" + "".join(f"\n        {x[:220]}" for x in cuoi))
    return loi


def _theo_xa(k: Path, nhanh: str) -> bool:
    """Đưa nhánh ở máy lên kịp bản trên GitHub; False khi hai phía cùng có commit riêng (không tự gộp)."""
    may, xa = _ma(k, f"refs/heads/{nhanh}"), _ma(k, f"refs/remotes/origin/{nhanh}")
    if not (may and xa):
        if nhanh == NHANH:
            raise Loi(f"nhánh {NHANH} không có đủ ở máy và trên GitHub")
        if xa:
            _git("--git-dir", str(k), "update-ref", f"refs/heads/{nhanh}", xa)
        return True
    goc_chung = _git("--git-dir", str(k), "merge-base", may, xa).decode().strip()
    if goc_chung not in (may, xa):
        return False
    if goc_chung == may != xa:
        _git("--git-dir", str(k), "update-ref", f"refs/heads/{nhanh}", xa, may)
    return True


def _ghi_nhanh(k: Path, env: Dict[str, str], nhanh: str, cha: Sequence[str], chu: str) -> str:
    """Ghi chỉ mục ở `env` thành một commit trên `nhanh` rồi đẩy; không chạm `HEAD` hay nhánh khác. Trả mã commit."""
    cu = _ma(k, f"refs/heads/{nhanh}")
    cay = _git("write-tree", env=env).decode().strip()
    ma = _git("commit-tree", cay, *[x for c in cha for x in ("-p", c)], "-F", "-", env=env,
              dua_vao=chu.encode("utf-8")).decode().strip()
    _git("update-ref", f"refs/heads/{nhanh}", ma, cu or "0" * len(ma), env=env)
    _git("push", "-q", "origin", f"{nhanh}:{nhanh}", env=env)
    return ma


def _commit_nhap(k: Path, env: Dict[str, str], ly_do: str, loi: Sequence[str]) -> str:
    """Ghi bản nháp lên nhánh `nhap` rồi đẩy; không chạm `HEAD`, chỉ mục hay nhánh `main`. Trả mã commit.

    Bản nháp nối tiếp bản nháp trước. `main` đã đi tiếp thì commit mới nhận cả hai làm cha, nên đẩy lên không bao giờ
    phải ghi đè lịch sử."""
    chinh, cu = _ma(k, f"refs/heads/{NHANH}"), _ma(k, f"refs/heads/{NHANH_NHAP}")
    cha = [cu] if nhap_moi_hon(k) else [x for x in (cu, chinh) if x]
    chu = f"NHÁP: {ly_do}\n\n" + ("Chốt chưa đạt lúc lưu:\n" + "\n".join(f"- {x}" for x in loi) if loi
                                  else "Năm chốt đều đạt lúc lưu.") + "\n"
    return _ghi_nhanh(k, env, NHANH_NHAP, cha, chu)


def chup(ly_do: str, them: Sequence[str], bo: Sequence[str], ghi: bool, goc: Path = BASE, nhap: bool = False) -> int:
    k = kho()
    if k is None:
        print(f"⚪ máy này không có kho riêng ({BIEN_KHO} hoặc {KHO_MAC_DINH})")
        return 2
    env = {**_sach(), "GIT_DIR": str(k), "GIT_WORK_TREE": str(goc), "GIT_INDEX_FILE": str(k / "index-chup")}
    if ghi:
        _git("fetch", "-q", "origin", env=env)
        if not all(_theo_xa(k, x) for x in ((NHANH, NHANH_NHAP) if nhap else (NHANH,))):
            print("🔴 kho riêng ở máy và trên GitHub LỆCH HAI PHÍA — không tự gộp, không ghi gì")
            return 1
    nen = (nhap_moi_hon(k) if nhap else "") or NHANH
    cu, d = tep_kho(k, nen), so_dia(k, goc, nen)
    la = [f"{p}: {ly}" for p in them if p not in cu
          for ly in [_duong_hop_le(p, {os.path.dirname(x) for x in cu})
                     or (None if (goc / p).is_file() else "không có trên đĩa")] if ly]
    la += [f"{p}: không có trong kho riêng" for p in bo if p not in cu]
    mat = [p for p in d["mat"] if p not in bo]
    if la or mat:
        if la:
            print(f"🔴 không nhận:{_ke(la, None)}")
        if mat:
            print(f"🔴 {len(mat)} tệp mất trên đĩa, không tự coi là đã bỏ:{_ke(mat)}\n"
                  "      lấy lại bằng `lay`, hoặc nêu ở --bo")
        return 1
    sua, moi = d["doi"], [p for p in them if p not in cu]
    if not (sua or moi or bo):
        nh = NHANH if nen == NHANH else NHANH_NHAP
        print(f"🟢 không có gì để chụp: đĩa trùng {'kho riêng' if nh == NHANH else 'bản nháp gần nhất'}")
        if ghi and _ma(k, f"refs/heads/{nh}") != _ma(k, f"refs/remotes/origin/{nh}"):  # lần trước mất mạng giữa chừng
            _git("push", "-q", "origin", f"{nh}:{nh}", env=env)
            print(f"🟢 đã đẩy nốt nhánh {nh} còn nằm ở máy")
        return 0
    print(f"{'Lưu BẢN NHÁP' if nhap else 'Chụp'} vào kho riêng: {len(sua)} tệp đổi · {len(moi)} tệp mới · "
          f"{len(bo)} tệp bỏ{_ke([*sua, *moi, *bo], 20)}")
    try:
        _git("read-tree", nen, env=env)
        if sua or moi:
            giu_nguyen_byte(k)
            _git("-c", "core.autocrlf=false", "add", "-f", "--pathspec-from-file=-", "--pathspec-file-nul", env=env,
                 cwd=goc, dua_vao="\0".join(f":(literal){p}" for p in [*sua, *moi]).encode())
        if bo:
            _git("update-index", "--force-remove", "--", *bo, env=env, cwd=goc)
        loi = _chot(env, goc)
        chan = [x for x in loi if x.startswith(CHOT_BI_MAT)] if nhap else loi
        if chan:
            print("🔴 chốt chặn, không commit:" + "".join(f"\n    • {x}" for x in chan)
                  + ("" if nhap else "\n    hồ sơ đang mở, chờ bác sĩ duyệt thì lưu bản nháp: thêm --nhap"))
            return 1
        print("🟢 năm chốt đạt" + (": chụp thẳng được, không cần --nhap" if nhap else "") if not loi else
              "🟡 chốt chưa đạt, ghi kèm vào bản nháp:" + "".join(f"\n    • {x}" for x in loi))
        if not ghi:
            print("Chạy khô — thêm --ghi để commit và đẩy.")
            return 0
        if nhap:
            print(f"🟢 đã lưu và đẩy bản nháp {_commit_nhap(k, env, ly_do, loi)[:8]} (nhánh {NHANH_NHAP}); "
                  f"nhánh {NHANH} không đổi")
            return 0
        _git("-c", "core.hooksPath=/dev/null", "commit", "-q", "-m", ly_do, env=env, cwd=goc)
        _git("read-tree", NHANH, env={**env, "GIT_INDEX_FILE": str(k / "index")})
        _git("push", "-q", "origin", f"{NHANH}:{NHANH}", env=env)
        print(f"🟢 đã commit và đẩy: {_git('rev-parse', '--short=8', NHANH, env=env).decode().strip()}")
        return 0
    finally:
        (k / "index-chup").unlink(missing_ok=True)


def _goi_hop_le(p: str, cay: Path) -> Optional[str]:
    """Lý do KHÔNG nhận một gói của kho gốc; None khi nhận."""
    phan = p.split("/")
    if len(phan) < 2 or phan[0] != "audit" or ".." in phan:
        return "không nằm trong audit/ của kho gốc"
    if CAM_LEN_KHO.search("/".join(phan[1:])):
        return "thuộc nhóm không bao giờ lên GitHub (sổ cái, con dấu, toàn văn, kết quả API, số liệu, bản sao lưu)"
    return None if (cay / p).is_file() else "không có trên đĩa"


def chup_goi(ly_do: str, tep: Sequence[str], ghi: bool, goc: Path = BASE) -> int:
    """Lưu đúng những gói nêu tên của kho gốc vào nhánh `goc`; gói khác đã đổi hay đã mất thì để `kiem` báo."""
    k, cay = kho(), cay_kho_goc(goc)
    if k is None or cay is None:
        print(f"⚪ không lưu được: {'máy này không có kho riêng' if k is None else 'không thấy cây chính của kho gốc'}")
        return 2
    env = {**_sach(), "GIT_DIR": str(k), "GIT_WORK_TREE": str(cay), "GIT_INDEX_FILE": str(k / "index-goi")}
    if ghi:
        _git("fetch", "-q", "origin", env=env)
        if not _theo_xa(k, NHANH_GOI):
            print(f"🔴 nhánh {NHANH_GOI} ở máy và trên GitHub LỆCH HAI PHÍA — không tự gộp, không ghi gì")
            return 1
    la = [f"{p}: {ly}" for p in tep for ly in [_goi_hop_le(p, cay)] if ly]
    if la:
        print(f"🔴 không nhận:{_ke(la, None)}")
        return 1
    ban = _ma(k, f"refs/heads/{NHANH_GOI}")
    cu, doi = (tep_kho(k, ban), so_dia(k, cay, ban)["doi"]) if ban else ({}, [])
    can = sorted({p for p in tep if p not in cu or p in doi})
    if not can:
        print("🟢 không có gì để lưu: các gói nêu tên trùng bản ở kho riêng")
        if ghi and ban != _ma(k, f"refs/remotes/origin/{NHANH_GOI}"):  # lần trước mất mạng giữa chừng
            _git("push", "-q", "origin", f"{NHANH_GOI}:{NHANH_GOI}", env=env)
            print(f"🟢 đã đẩy nốt nhánh {NHANH_GOI} còn nằm ở máy")
        return 0
    print(f"Lưu {len(can)} gói của kho gốc vào kho riêng:{_ke(can, 20)}")
    try:
        _git("read-tree", *([ban] if ban else ["--empty"]), env=env)
        giu_nguyen_byte(k)
        _git("-c", "core.autocrlf=false", "add", "-f", "--pathspec-from-file=-", "--pathspec-file-nul", env=env,
             cwd=cay, dua_vao="\0".join(f":(literal){p}" for p in can).encode())
        loi = _chot(env, goc, chi_bi_mat=True)
        if loi:
            print("🔴 chốt chặn, không lưu:" + "".join(f"\n    • {x}" for x in loi))
            return 1
        if not ghi:
            print("Chạy khô — thêm --ghi để commit và đẩy.")
            return 0
        ma = _ghi_nhanh(k, env, NHANH_GOI, [ban] if ban else [], ly_do + "\n")
        print(f"🟢 đã lưu và đẩy {ma[:8]} (nhánh {NHANH_GOI}). Kho gốc: nêu đích danh tệp ở .gitignore rồi "
              "git rm --cached -- <tệp>; tệp trên đĩa ở lại")
        return 0
    finally:
        (k / "index-goi").unlink(missing_ok=True)


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Hồ sơ đề tài thật ở kho riêng tư: kiểm · chụp · lấy")
    con = ap.add_subparsers(dest="lenh", required=True)
    p = con.add_parser("kiem", help="kho công khai sạch hồ sơ, đĩa trùng kho riêng (chỉ đọc)")
    p.add_argument("--tat-ca", action="store_true", help="in đủ danh sách tệp")
    con.add_parser("chan-cong-khai", help="kho công khai không được theo dõi hồ sơ đề tài thật (pre-commit gọi)")
    p = con.add_parser("chup", help="commit thay đổi hồ sơ vào kho riêng (chạy khô mặc định)")
    p.add_argument("--ly-do", required=True)
    p.add_argument("--them", nargs="+", default=[], help="tệp mới, đường dẫn từ gốc repo")
    p.add_argument("--bo", nargs="+", default=[], help="tệp thôi theo dõi trong kho riêng, nêu đích danh")
    p.add_argument("--nhap", action="store_true", help="hồ sơ đang chờ duyệt: lưu vào nhánh nháp, main không đổi")
    p.add_argument("--ghi", action="store_true")
    p = con.add_parser("lay", help="ghi tệp hồ sơ đang thiếu vào một cây (không ghi đè)")
    p.add_argument("--vao", type=Path, default=BASE)
    p = con.add_parser("chup-goi", help="lưu gói của kho gốc chép nguyên văn hồ sơ (chạy khô mặc định)")
    p.add_argument("--ly-do", required=True)
    p.add_argument("--ghi", action="store_true")
    p.add_argument("tep", nargs="+", help="đường dẫn từ gốc kho gốc, audit/…")
    a = ap.parse_args(argv)
    try:
        if a.lenh == "kiem":
            return kiem(tat_ca=a.tat_ca)
        if a.lenh == "chan-cong-khai":
            return chan_cong_khai()
        if a.lenh == "lay":
            return lay(a.vao.expanduser().resolve())
        if a.lenh == "chup-goi":
            return chup_goi(a.ly_do, a.tep, a.ghi)
        return chup(a.ly_do, a.them, a.bo, a.ghi, nhap=a.nhap)
    except Loi as exc:
        print(f"⚪ không làm được: {exc}")
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
