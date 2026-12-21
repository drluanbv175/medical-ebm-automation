#!/usr/bin/env python3
"""KHOÁ HỆ THỐNG NGHIÊN CỨU (Research Lock) — khoá khi MỌI lớp năng lực đạt; mọi thay đổi sau khoá có kiểm soát.

VÌ SAO (bác sĩ, nguyên văn):
  09/12/2026 — «Một cổng được khóa khi đạt chuẩn của cổng đó; một nghiên cứu được khóa khi toàn bộ các cổng đã được
  khóa và vượt qua kiểm tra cuối cùng về tính khoa học, đạo đức, chất lượng, truy vết và khả năng tái lập.Sau đó sẽ là
  Khóa hệ thống nghiên cứu (Study Lock / Research Lock)».
  10/12/2026 — «Hoàn thiện hệ thống nghiên cứu với các vấn đề còn lại sau khi khóa các cổng và sau đó Khóa hệ thống
  nghiên cứu (Study Lock / Research Lock).»
Tầng khoá CỔNG (`chuan_khoa.py` + `so_khoa.py`) và tầng khoá ĐỀ TÀI (`khoa_de_tai.py`) khoá HỒ SƠ của một đề tài. Công
cụ này khoá BỘ MÁY dùng chung cho mọi đề tài (công cụ cổng, cấu hình chuẩn, agent, sổ cái, bộ kiểm): đạt chuẩn thì đóng
băng một phiên bản có băm; sau đó mọi thay đổi phải đi qua kiểm soát thay đổi (ICH E6(R3) — kiểm soát phiên bản hệ
thống máy tính; tương tự P-13 «cổng khoá chỉ thay bằng phiên bản mới»). Khoá hệ thống KHÔNG đòi đề tài đã khoá — tiến độ
đề tài đo riêng bằng `khoa_de_tai.py` (`--kem-de-tai` in kèm để đối chiếu, không tính vào kết luận).

ĐIỀU KIỆN (fail-closed — đủ cả chín mới DAT):
  (1) lop_he      bốn lớp hệ của Research Governor (`governor_nghien_cuu.lop_he_song`): kiểm chứng hệ thống (test +
                  đột biến mỗi yêu cầu), giám sát agent, lớp quy chuẩn, YÊU CẦU HOÀN THIỆN của bác sĩ. Mục 🤖 cần
                  sửa ⇒ 🔴; mục 👤 chờ bác sĩ duyệt ⇒ 🔴 (chưa hoàn thiện — việc thẩm quyền); chưa đo được ⇒ ⚪.
  (2) tieu_chuan  tiêu chuẩn hoàn thiện agent · điều phối · công cụ (`tieu_chuan_hoan_thien.do` + `dat_tron`).
  (3) nguyen_tac  mọi bộ nguyên tắc đã KHOÁ bằng lời bác sĩ (`<repo gốc>/tools/khoa_nguyen_tac.py`): dự thảo/đổi sau
                  duyệt/lệch nơi áp dụng ⇒ 🔴; không đo được hoặc không thấy repo gốc ⇒ ⚪.
  (4) capa_he     sổ CAPA phạm vi HỆ THỐNG (`qms/` của repo này): mọi CAPA DONG/HUY và `capa.kiem_so` sạch.
  (5) dot_bien    sổ đột biến (tệp gốc + mảnh) hợp lệ: không trùng mã, mỗi đoạn «cu» xuất hiện đúng một lần.
  (6) agent       bản sao agent ở repo này trùng TỪNG BYTE bản nguồn ở repo gốc (`.claude/agents/`). Lệch mà một PR
                  cặp ĐANG MỞ mang đúng byte bên kia (`pr_cap_agent.py`, 16/12/2026) ⇒ ⏳ CHỜ PR CẶP — không xanh
                  (khoá chỉ ghi khi trùng byte), không đỏ; không PR cặp / PR xếp chồng mang byte khác / quá 72 giờ /
                  không tra được GitHub ⇒ 🔴.
  (7) git         cây làm việc sạch ở các vùng bị khoá và HEAD trùng nhánh theo dõi (khoá gắn với commit đã công bố).
                  VÙNG KHOÁ (11/12/2026 — kiểm toàn diện): tools · config · scripts · .claude/agents · runtime · tests +
                  workflow CI (định nghĩa `ci-ok`) · .githooks (pre-commit fail-closed) · requirements*.txt ·
                  pytest.ini · ruff.toml + BAO ĐÓNG IMPORT `app/` của tools·scripts·runtime (`bao_dong_app` — vd
                  chuỗi rút bài A12 `app/sources/retraction_chain.py`): mã bộ máy thực sự chạy đều nằm dưới kiểm soát
                  thay đổi.
  (8) ci          check bắt buộc `ci-ok` của HEAD trên GitHub thành công (không tra được ⇒ ⚪).
  (9) nam_truc    KIỂM CUỐI NĂM TRỤC của hệ thống — bác sĩ 10/12/2026: «Một cổng ,một hệ thống nghiên cứu y khoa và
                  một nghiên cứu y khoa được khoá sau khi vượt qua kiểm tra cuối cùng về tính khoa học, đạo đức, chất
                  lượng, truy vết và khả năng tái lập.» Mỗi trục có phép đo RIÊNG của hệ (`do_nam_truc_rieng`): khung
                  năm trục phủ đủ 11 cổng (`chuan_khoa.phu_nam_truc`) + khoa học: lớp quy chuẩn Q1–Q8 · đạo đức: luật
                  ed1 cho đề tài thật (YC-22) đang bật · chất lượng: lượt đột biến TOÀN SỔ gần nhất chạy trên bộ máy Y
                  HỆT HEAD (vùng khoá + mọi tệp đích của sổ) và thành công — sổ hợp lệ (5) chưa chứng minh chốt
                  bắt lỗi · truy vết: hiến chương truy nguyên P→R→F + chuỗi vết kiểm toán
                  hệ thống · tái lập: requirements.lock ghim phiên bản, khối agent khớp bộ sinh, bản kê agent không
                  lệch. Điều kiện (1)–(8) PHẢN CHIẾU vào trục cùng nghĩa (quyết kết luận trục, không nhân lý do).
                  Trục không có phép đo riêng ⇒ ⚪ «hệ phải xây phép đo» — không bao giờ xanh.
  Mỗi điều kiện: phép đo hỏng ⇒ ⚪ «chưa đo được» — KHÔNG BAO GIỜ xanh.
KẾT LUẬN: có 🔴 ⇒ CHUA_DAT (mã 1) · không 🔴 mà còn ⚪ ⇒ CHUA_DO (mã 2) · không 🔴/⚪ mà còn ⏳ ⇒ CHO_PR_CAP (mã 4 —
  chỉ còn bản sao agent chờ PR cặp gộp, tự hết khi gộp; KHÔNG BAO GIỜ ghi khoá được) · còn lại DAT (mã 0) · tham số
  sai ⇒ mã 3.
VÌ SAO CÓ ⏳ (16/12/2026): mỗi lần dạy agent, PR cặp gốc ↔ y khoa gộp lệch nhịp ⇒ (1) GS-02 · (6) · (9) đỏ cùng màu với
  bản sao bị quên thật; người đọc không biết phải làm gì. Nay lệch tạm có tên riêng, lệch thật vẫn 🔴.

BẢN KHOÁ (theo dõi bằng git, CI đọc được):
  `config/khoa_he_thong.json`        mỗi phiên bản: số, lúc khoá, commit, nhánh, số tệp + băm bảng kê, kết quả chín điều
                                     kiện, băm đánh giá, lời bác sĩ nguyên văn, tác nhân; mảng `thay_doi` = SỔ CŨ (đóng
                                     băng từ 17/12/2026, chỉ đọc — không nối thêm).
  `config/khoa_he_thong/v<N>.tsv`    bảng kê `đường-dẫn<TAB>blob-sha` của mọi tệp git theo dõi trong VUNG_KHOA (lấy từ
                                     `git ls-files -s`, chạy được cả trên bản checkout nông của CI).
  `config/khoa_he_thong/thay_doi/<mã>.json`  MỖI mục kiểm soát thay đổi MỘT TỆP (17/12/2026).
  Các tệp này không nằm trong bảng kê (tránh vòng). `--ghi` chỉ khi DAT; nối phiên bản mới, phiên bản cũ giữ nguyên.
VÌ SAO MỖI MỤC MỘT TỆP (17/12/2026): `them-thay-doi` từng nối mục vào CUỐI mảng `thay_doi` ⇒ hai PR bất kỳ cùng thêm mục
  đều sửa cùng một khúc tệp; PR nào gộp trước làm MỌI PR đang mở khác xung đột, phải gộp lại nền và chạy lại CI từ đầu
  (yk #685 phải gộp lại nền 3 lần trong đêm 16–17/12 chỉ vì tệp này). Hai tệp MỚI khác tên thì git gộp sạch — cả máy gộp
  của GitHub (merge driver tự khai trong `.gitattributes` không chạy ở phía GitHub nên không giải được). Mảng cũ giữ
  nguyên để không bắt các PR đang mở xung đột thêm một lần; sổ đầy đủ = mảng cũ + mọi tệp mục (`gop_thay_doi`).

KIỂM SOÁT THAY ĐỔI SAU KHOÁ (`kiem-thay-doi`, chạy trong CI qua tests/test_khoa_he_thong_rang_buoc_20261210.py):
  so bảng kê hiện tại với bảng kê phiên bản cuối ⇒ tệp thêm/sửa/xoá trong VUNG_KHOA phải được phủ bởi một mục
  `thay_doi` của đúng phiên bản đó (mẫu fnmatch + lý do + căn cứ). Tệp không được phủ ⇒ 🔴 «thay đổi ngoài kiểm soát».
  Ghi mục: `khoa_he_thong.py them-thay-doi --ly-do ... --tep <mẫu> --can-cu pr:<...>` ⇒ một tệp mục mới trong
  `config/khoa_he_thong/thay_doi/` của cây đang đứng (worktree của PR) + một sự kiện ở vết CHUNG: chạy trong worktree
  không có vết thì vết là của cây chính (`git config ebm.cayChinh`) — cũng là nơi cấp số TD (`thu_muc_vet_ghi`). Gom đủ
  thay đổi, đạt lại chín điều kiện thì `--ghi` phiên bản mới (bảng kê mới làm mốc).
  ĐỐI CHIẾU VẾT (11/12/2026): mỗi phiên bản khoá phải khớp ĐÚNG MỘT sự kiện KHOA_HE_THONG của vết kiểm toán hệ thống
  (băm phiên bản + băm bảng kê), mỗi mục `thay_doi` khớp đúng một sự kiện THAY_DOI_HE_THONG (mã · phiên bản · mẫu tệp ·
  lý do) — sửa tay lời bác sĩ, kết quả điều kiện, mục thay đổi hay xoá phiên bản sau khi ghi ⇒ HONG 🔴 (21 CFR Part 11
  §11.10(e) · EU GMP Annex 11 §9). Vết kiểm toán là hồ sơ ở OneDrive (ngoài git): đánh giá đầy đủ (`kiem`) đòi có vết;
  bản checkout CI không có vết thì chỉ ghi chú.

RANH GIỚI: chạy khô mặc định. KHÔNG ký sổ cái, KHÔNG đổi gate_params, KHÔNG đổi nguyên tắc đã khoá, KHÔNG mở cổng hay
đề tài. Mục 👤 chỉ được liệt kê kèm lệnh của nó — quyết định vẫn của bác sĩ.

Lệnh:
  python3 tools/khoa_he_thong.py [kiem] [--json] [--kem-de-tai]      # chín điều kiện + kiểm soát thay đổi
  python3 tools/khoa_he_thong.py nam-truc-rieng --json               # chỉ phép đo riêng năm trục (JSON)
  python3 tools/khoa_he_thong.py ghi --loi-bac-si "<nguyên văn>" [--vai he_thong --ma khoa_he_thong]
  python3 tools/khoa_he_thong.py kiem-thay-doi [--json]              # chỉ kiểm soát thay đổi (nhanh, ngoại tuyến)
  python3 tools/khoa_he_thong.py them-thay-doi --ly-do "<...>" --tep "<mẫu>" [--tep ...] --can-cu loai:giá-trị
  python3 tools/khoa_he_thong.py dinh-chinh-vet --stt <n> --ly-do "<vì sao nhầm, mục đúng>"   # bản ghi TRÙNG MÃ (16/12)
  python3 tools/khoa_he_thong.py bat-bien-td [--staged | --rev HEAD] [--json]   # mục TD đã commit không sửa tại chỗ
Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import argparse
import ast
import fnmatch
import hashlib
import json
import os
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pr_cap_agent as PC  # noqa: E402
import qms_chung as Q  # noqa: E402
import vet_kiem_toan as V  # noqa: E402

BASE = Path(__file__).resolve().parents[1]
SCHEMA = "khoa_he_thong/v1"
TEP_KHOA = "config/khoa_he_thong.json"
THU_MUC_BANG_KE = "config/khoa_he_thong"
# Mỗi mục kiểm soát thay đổi một tệp `<mã>.json` (17/12/2026). Nằm DƯỚI THU_MUC_BANG_KE nên `la_tep_khoa` đã loại khỏi
# bảng kê và khỏi phép đo cây sạch (7): thêm mục không tự sinh ra «thay đổi cần mục».
THU_MUC_THAY_DOI = THU_MUC_BANG_KE + "/thay_doi"
LOAI_SU_KIEN = "KHOA_HE_THONG"
LOAI_THAY_DOI = "THAY_DOI_HE_THONG"
CHECK_BAT_BUOC = "ci-ok"
# Vùng bộ máy bị khoá: công cụ cổng, cấu hình chuẩn, script, agent, sổ cái thật (runtime), bộ kiểm.
VUNG_KHOA: Tuple[str, ...] = ("tools", "config", "scripts", ".claude/agents", "runtime", "tests",
                               # 11/12/2026 kiểm toàn diện: định nghĩa CI/`ci-ok`, chốt pre-commit, phụ thuộc, cấu
                               # hình test/lint đổi được hành vi kiểm chứng mà trước đây không nằm trong bảng kê.
                               ".github/workflows", ".githooks", "requirements.txt", "requirements.lock.txt",
                               # 11/12/2026 (#608): feature flags, policy engine, chính sách export (lớp V7 governance).
                               "app/core",
                               "pytest.ini", "ruff.toml")
# Mã `app/` mà bộ máy đã khoá THỰC SỰ chạy = bao đóng import từ các thư mục này (đo 11/12/2026: 105/207 tệp app/, gồm
# app.config · app.sources.pubmed · app.sources.retraction_chain mà công cụ cổng nhập) — trước đây không tệp nào bị
# khoá.
GOC_BAO_DONG: Tuple[str, ...] = ("tools", "scripts", "runtime")
GOI_APP = "app"
WORKFLOW_DOT_BIEN = "dot-bien-dinh-ky.yml"
LOAI_CAN_CU = ("pr", "commit", "capa", "lenh", "tep", "tieu_chi", "su_kien")

DAT, CHUA_DAT, CHUA_DO, CHO_PR_CAP = "DAT", "CHUA_DAT", "CHUA_DO", PC.CHO_PR_CAP
XANH, DO, CHUA_DO_TT, KAD, CHO = "xanh", "do", "chua_do", "khong_ap_dung", "cho_pr_cap"
BIEU_TUONG = {XANH: "🟢", DO: "🔴", CHUA_DO_TT: "⚪", KAD: "▫️", CHO: "⏳", DAT: "🟢", CHUA_DAT: "🔴", CHUA_DO: "⚪",
              CHO_PR_CAP: "⏳"}
MA_THOAT = {DAT: 0, CHUA_DAT: 1, CHUA_DO: 2, CHO_PR_CAP: 4}
CAPA_XONG = ("DONG", "HUY")
DIEU_KIEN: Tuple[Tuple[str, str], ...] = (
    ("lop_he", "(1) Bốn lớp hệ của Research Governor (kiểm chứng · agent · quy chuẩn · yêu cầu hoàn thiện)"),
    ("tieu_chuan", "(2) Tiêu chuẩn hoàn thiện agent · điều phối · công cụ"),
    ("nguyen_tac", "(3) Mọi bộ nguyên tắc đã khoá bằng lời bác sĩ"),
    ("capa_he", "(4) Không còn CAPA hệ thống mở"),
    ("dot_bien", "(5) Sổ đột biến hợp lệ"),
    ("agent", "(6) Bản sao agent trùng byte bản nguồn"),
    ("git", "(7) Cây sạch ở vùng khoá, HEAD trùng nhánh theo dõi"),
    ("ci", f"(8) Check bắt buộc «{CHECK_BAT_BUOC}» của HEAD thành công"),
    ("nam_truc", "(9) Kiểm cuối năm trục của hệ thống (khoa học · đạo đức · chất lượng · truy vết · tái lập)"),
)
Nguon = Dict[str, Callable[..., Any]]


def _do(nguon: str, tt: str, chi_tiet: List[str], **them: Any) -> Dict[str, Any]:
    d = {"nguon": nguon, "tt": tt, "chi_tiet": [str(c) for c in chi_tiet]}
    d.update(them)
    return d


def _loi(nguon: str, exc: BaseException) -> Dict[str, Any]:
    if isinstance(exc, (KeyboardInterrupt, SystemExit)):
        raise exc
    return _do(nguon, CHUA_DO_TT, [f"phép đo hỏng — {type(exc).__name__}: {str(exc)[:200]}"])


def _goi_nguon(nguon: str, fn: Callable[..., Any], *args: Any) -> Tuple[Optional[Any], Optional[Dict[str, Any]]]:
    try:
        return fn(*args), None
    except BaseException as exc:  # noqa: BLE001 — lỗi đo ⇒ ⚪, không bao giờ xanh; ngắt/thoát vẫn ném lại
        return None, _loi(nguon, exc)


def _git(goc: Path, *args: str) -> str:
    r = subprocess.run(["git", "-C", str(goc), *args], capture_output=True, text=True, encoding="utf-8",
                       errors="replace", timeout=120)
    if r.returncode != 0:
        raise RuntimeError(f"git {' '.join(args[:3])}: mã {r.returncode} — {(r.stderr or '').strip()[:160]}")
    return r.stdout


def goc_he(goc: Path) -> Optional[Path]:
    """Repo gốc (nguồn agent + `tools/khoa_nguyen_tac.py`): biến EBM_WORKSPACE_ROOT, rồi thư mục cha của repo này."""
    ung_vien = [os.environ.get("EBM_WORKSPACE_ROOT", ""), str(Path(goc).resolve().parent)]
    for u in ung_vien:
        if u and (Path(u) / "tools" / "khoa_nguyen_tac.py").is_file():
            return Path(u)
    return None


def la_tep_khoa(duong: str) -> bool:
    """Tệp của chính bản khoá — không nằm trong bảng kê (tránh vòng)."""
    return duong == TEP_KHOA or duong.startswith(THU_MUC_BANG_KE + "/")


# ═════════════════════════════════ vùng khoá: tĩnh + bao đóng import app/ ═══════════════════════
def _module_cua(goc: Path, p: Path) -> List[str]:
    phan = list(p.relative_to(goc).with_suffix("").parts)
    return phan[:-1] if phan and phan[-1] == "__init__" else phan


def _tep_module(goc: Path, ten: str) -> Optional[Path]:
    co_so = Path(goc).joinpath(*ten.split("."))
    for p in (co_so.with_suffix(".py"), co_so / "__init__.py"):
        if p.is_file():
            return p
    return None


def _import_app(goc: Path, p: Path) -> List[str]:
    """Tên module `app…` mà tệp `p` nhập — kể cả nhập TƯƠNG ĐỐI trong gói app (`from .base import x`). Tệp không phân
    tích được ⇒ ném (fail-closed: bỏ qua sẽ âm thầm rút mã khỏi vùng khoá)."""
    try:
        cay = ast.parse(p.read_text(encoding="utf-8"), filename=str(p))
    except (SyntaxError, ValueError, UnicodeDecodeError) as exc:
        raise RuntimeError(f"không phân tích được {p.relative_to(goc).as_posix()}: {type(exc).__name__}") from exc
    goi = _module_cua(goc, p)
    if p.name != "__init__.py":
        goi = goi[:-1]
    ra: List[str] = []
    for n in ast.walk(cay):
        if isinstance(n, ast.Import):
            ra.extend(a.name for a in n.names)
        elif isinstance(n, ast.ImportFrom):
            if n.level:
                if n.level - 1 > len(goi):
                    continue
                ten = ".".join(goi[:len(goi) - (n.level - 1)] + ([n.module] if n.module else []))
            else:
                ten = n.module or ""
            ra.append(ten)
            ra.extend(f"{ten}.{a.name}" for a in n.names if a.name != "*")
    return [t for t in ra if t == GOI_APP or t.startswith(GOI_APP + ".")]


def bao_dong_app(goc: Path) -> List[str]:
    """Mọi tệp `app/…` (đường dẫn posix, đã sắp) nằm trong bao đóng import của tools · scripts · runtime."""
    goc = Path(goc)
    hang: List[str] = []
    for thu_muc in GOC_BAO_DONG:
        d = goc / thu_muc
        if d.is_dir():
            for p in sorted(d.rglob("*.py")):
                if "__pycache__" not in p.parts:
                    hang.extend(_import_app(goc, p))
    tep: set = set()
    da: set = set()
    while hang:
        ten = hang.pop()
        if ten in da:
            continue
        da.add(ten)
        phan = ten.split(".")
        for i in range(1, len(phan) + 1):
            f = _tep_module(goc, ".".join(phan[:i]))
            if f is not None and f.relative_to(goc).as_posix() not in tep:
                tep.add(f.relative_to(goc).as_posix())
                hang.extend(_import_app(goc, f))
    return sorted(tep)


def vung_khoa(goc: Path) -> Tuple[str, ...]:
    """Vùng khoá đầy đủ của repo `goc`: vùng tĩnh + bao đóng import app/."""
    return VUNG_KHOA + tuple(bao_dong_app(goc))


# ═════════════════════════════════ nguồn đo thật (tiêm được để kiểm thử) ═══════════════════════
def cung_repo(goc: Path) -> bool:
    """`goc` có phải chính repo chứa công cụ này không."""
    return Path(goc).resolve() == BASE


def json_tu_repo(goc: Path, lenh: List[str], chay: Optional[Callable[..., Any]] = None) -> Any:
    """Chạy công cụ của CHÍNH repo `goc` (cwd = goc) và đọc JSON từ stdout.

    10/12/2026 (đo thật `--goc <cây chính>` từ một worktree): lớp hệ và tiêu chuẩn từng import module của repo CHỨA
    công cụ ⇒ đọc `state/` của worktree (không có lượt kiểm chứng nào) và báo «29 mục chưa đo được» trong khi cây chính
    vừa ghi 29/29 🟢 — đo sai chỗ. Không đọc được JSON ⇒ ném lỗi ⇒ điều kiện ⚪, không bao giờ xanh."""
    r = (chay or subprocess.run)([sys.executable, "-B", *lenh], cwd=str(goc), capture_output=True, text=True,
                                 encoding="utf-8", errors="replace", timeout=1800)
    ra = r.stdout or ""
    try:
        return json.loads(ra[ra.index("{"):])
    except ValueError as exc:
        raise RuntimeError(f"{lenh[0]} của repo {goc}: không đọc được JSON (mã {r.returncode})") from exc


def _lop_he_that(goc: Path) -> Dict[str, Any]:
    if not cung_repo(goc):
        return json_tu_repo(goc, ["tools/governor_nghien_cuu.py", "lop-he", "--json"])
    import governor_nghien_cuu as G  # noqa: PLC0415

    return G.lop_he_song()


def _tieu_chuan_that(goc: Path) -> Dict[str, Any]:
    import tieu_chuan_hoan_thien as TC  # noqa: PLC0415

    kq = TC.do() if cung_repo(goc) else json_tu_repo(goc, ["tools/tieu_chuan_hoan_thien.py", "--json"])
    return {"dat": TC.dat_tron(kq), "tong": kq.get("tong") or {}, "bao_cao": TC.in_bao_cao(kq)}


def _nguyen_tac_that(goc: Path) -> Optional[Dict[str, Any]]:
    g = goc_he(goc)
    if g is None:
        return None
    import importlib.util  # noqa: PLC0415

    spec = importlib.util.spec_from_file_location("khoa_nguyen_tac_goc", g / "tools" / "khoa_nguyen_tac.py")
    if spec is None or spec.loader is None:
        raise RuntimeError("không nạp được tools/khoa_nguyen_tac.py của repo gốc")
    mod = importlib.util.module_from_spec(spec)
    duong_cu, mo_cu = list(sys.path), set(sys.modules)
    try:
        spec.loader.exec_module(mod)
        kq = mod.danh_gia(mod.nap(), g)
    finally:
        # 11/12/2026 (đo thật từ worktree): mô-đun repo gốc chèn `<gốc>/medical-ebm-automation/tools` (cây chính — mã có
        # thể cũ hơn) lên đầu sys.path ⇒ mọi import sau đó (capa, kiem_dot_bien_dinh_ky, chuan_khoa…) nạp NHẦM bản cây
        # chính — điều kiện (4)(5)(9) đo sai chỗ. Trả sys.path và bỏ mô-đun vừa nạp từ repo gốc (ngoài repo này).
        sys.path[:] = duong_cu
        goc_g, ban_than = Path(g).resolve(), BASE.resolve()
        for ten in set(sys.modules) - mo_cu:
            f = getattr(sys.modules.get(ten), "__file__", None) or ""
            if f and Path(f).resolve().is_relative_to(goc_g) and not Path(f).resolve().is_relative_to(ban_than):
                del sys.modules[ten]
    return {"kq": kq, "KHOA": mod.KHOA, "KDD": mod.KDD}


def _capa_he_that(goc: Path) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    import capa as C  # noqa: PLC0415

    qd = Q.thu_muc_qms(None, Path(goc))
    return C.ds_capa(qd), C.kiem_so(qd)


def _dot_bien_that(goc: Path) -> Tuple[int, List[str]]:
    import kiem_dot_bien_dinh_ky as KDB  # noqa: PLC0415

    ds = KDB.doc_so(Path(goc))
    return len(ds), KDB.kiem_so(Path(goc), ds)


def _agent_that(goc: Path) -> Optional[Dict[str, List[str]]]:
    g = goc_he(goc)
    if g is None:
        return None
    nguon, ban = g / ".claude" / "agents", Path(goc) / ".claude" / "agents"
    lech, thieu = [], []
    so = 0
    for p in sorted(ban.glob("*.md")):
        q = nguon / p.name
        if not q.is_file():
            thieu.append(p.name)
            continue
        so += 1
        if p.read_bytes() != q.read_bytes():
            lech.append(p.name)
    pl = PC.phan_loai_song(lech, Path(goc), g)
    return {"so": [str(so)], "lech": [x["tep"] for x in pl["that"]],
            "ly_do": [f"{x['tep']}: {x['ly_do']}" for x in pl["that"]], "cho_cap": pl["cho"], "thieu_nguon": thieu}


def _git_that(goc: Path) -> Dict[str, Any]:
    bam = _git(goc, "status", "--porcelain", "--", *vung_khoa(goc)).splitlines()
    bam = [d for d in bam if not la_tep_khoa(d[3:].strip().strip('"'))]
    head = _git(goc, "rev-parse", "HEAD").strip()
    try:
        theo_doi = _git(goc, "rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{u}").strip()
        trai, phai = _git(goc, "rev-list", "--left-right", "--count", "HEAD...@{u}").split()
    except RuntimeError:
        theo_doi, trai, phai = "", "?", "?"
    return {"head": head, "ban": bam, "theo_doi": theo_doi, "truoc": trai, "sau": phai}


def _ci_that(goc: Path, sha: str) -> Optional[str]:
    """Kết luận check `ci-ok` của commit trên GitHub; None khi không tra được (mạng/gh vắng)."""
    url = _git(goc, "remote", "get-url", "origin").strip()
    slug = url.split("github.com")[-1].lstrip(":/").removesuffix(".git")
    if slug.count("/") != 1:
        return None
    r = subprocess.run(["gh", "api", f"repos/{slug}/commits/{sha}/check-runs?check_name={CHECK_BAT_BUOC}",
                        "--jq", "[.check_runs[] | (.conclusion // .status)] | join(\",\")"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
    if r.returncode != 0:
        return None
    return r.stdout.strip()


def _bang_ke_that(goc: Path) -> Dict[str, str]:
    """{đường-dẫn: blob-sha} của mọi tệp git theo dõi trong vùng khoá (`vung_khoa`), trừ tệp của bản khoá."""
    ra: Dict[str, str] = {}
    for dong in _git(goc, "ls-files", "-s", "--", *vung_khoa(goc)).splitlines():
        meta, _, duong = dong.partition("\t")
        phan = meta.split()
        if len(phan) >= 2 and duong and not la_tep_khoa(duong):
            ra[duong] = phan[1]
    return ra


# ═════════════════════════════════ (9) kiểm cuối năm trục của HỆ THỐNG ═══════════════════════════
NAM_TRUC_HE: Tuple[Tuple[str, str], ...] = (("khoa_hoc", "khoa học"), ("dao_duc", "đạo đức"),
                                            ("chat_luong", "chất lượng"), ("truy_vet", "truy vết"),
                                            ("tai_lap", "tái lập"))
# Điều kiện (1)–(8) phản chiếu vào trục cùng nghĩa: quyết kết luận trục, KHÔNG tính là phép đo riêng của trục.
PHAN_CHIEU_TRUC: Dict[str, Tuple[str, ...]] = {
    "khoa_hoc": ("lop_he", "tieu_chuan"), "dao_duc": ("nguyen_tac",), "chat_luong": ("capa_he", "dot_bien", "ci"),
    "truy_vet": ("agent", "git"), "tai_lap": ()}
TEP_LOCK = "requirements.lock.txt"


def _phep(nguon: str, tt: str, chi_tiet: List[str]) -> Dict[str, Any]:
    return {"nguon": nguon, "tt": tt, "chi_tiet": [str(c) for c in chi_tiet]}


def _phep_an_toan(nguon: str, fn: Callable[[], Dict[str, Any]]) -> Dict[str, Any]:
    try:
        return fn()
    except BaseException as exc:  # noqa: BLE001 — phép đo hỏng ⇒ ⚪; ngắt/thoát vẫn ném lại
        if isinstance(exc, (KeyboardInterrupt, SystemExit)):
            raise
        return _phep(nguon, CHUA_DO_TT, [f"phép đo hỏng — {type(exc).__name__}: {str(exc)[:200]}"])


def _do_phu_cong(goc: Path) -> Dict[str, Dict[str, Any]]:
    """Khung năm trục: mỗi trục phải có phép đo riêng ở ĐỦ 11 cổng (thiếu ⇒ 🔴 — hệ chưa đo được trục đó ở cổng đó)."""
    import chuan_khoa as CK  # noqa: PLC0415
    import nguyen_tac_cong as NTC  # noqa: PLC0415

    phu = CK.phu_nam_truc(NTC.doc(goc / "config" / "nguyen_tac_cong.json"),
                          CK.doc_nam_truc(goc / "config" / "nam_truc_khoa.json"))
    ra = {}
    for t, _ in NAM_TRUC_HE:
        thieu = [g for g in CK.Q.CONG if not (phu.get(g) or {}).get(t)]
        ra[t] = _phep("khung năm trục ở 11 cổng", DO if thieu else XANH,
                      [f"cổng không có phép đo riêng cho trục: {', '.join(thieu)}"] if thieu
                      else [f"{len(CK.Q.CONG)}/{len(CK.Q.CONG)} cổng có phép đo riêng"])
    return ra


def _do_quy_chuan(goc: Path) -> Dict[str, Any]:
    import lop_quy_chuan as LQ  # noqa: PLC0415

    kq = LQ.kiem(goc)
    xau = [x for x in kq.get("phep_do") or [] if x.get("trang_thai") != LQ.DAT]
    ct = [f"{x.get('ma')} {x.get('trang_thai')}: {'; '.join(map(str, x.get('chi_tiet') or []))[:160]}" for x in xau]
    tt = (DO if any(x.get("trang_thai") in (LQ.LOI, LQ.VIEC) for x in xau) else CHUA_DO_TT) if xau else XANH
    return _phep("lớp quy chuẩn Q1–Q8 (chuẩn quốc tế ↔ mã ↔ cổng)", tt,
                 ct or [f"Q1–Q8 🟢 · {kq.get('so_chuan')} chuẩn trong sổ"])


def _do_ed1() -> Dict[str, Any]:
    import gate_contract as GC  # noqa: PLC0415

    if GC.ed1_bat_buoc():
        return _phep("YC-22 — đề tài thật chỉ nhận chữ ký ed1", XANH, ["luật đang BẬT"])
    return _phep("YC-22 — đề tài thật chỉ nhận chữ ký ed1", DO,
                 [f"luật đang TẮT ({GC.ED1_BAT_BUOC_ENV}) — phê duyệt đề tài thật nhận cả HMAC chung"])


# Sàn cờ rủi ro cao đo ở cấp hệ thống — hợp với HIGH_RISK_FEATURE_FLAGS của app/core/feature_flags.py, để xoá cờ khỏi
# bộ đó không làm phép đo «xanh» theo.
CO_RUI_RO_TOI_THIEU: Tuple[str, ...] = (
    "v7_clinical_release", "v7_production_pathway", "v7_auto_apply_recommendations", "v7_patient_education_export",
    "v7_emr_write", "v7_chatgpt_project_export", "v7_research_official_analysis",
)
TEP_CO = "app/core/feature_flags.py"


def _do_co_rui_ro(goc: Path) -> Dict[str, Any]:
    """V7 governance: mọi cờ rủi ro cao TẮT mặc định, chỉ ``True`` mới bật được (thử sống trên tệp của goc)."""
    import importlib.util  # noqa: PLC0415

    ten = "V7 — cờ rủi ro cao tắt mặc định, bật chỉ bằng True"
    tep = Path(goc) / TEP_CO
    if not tep.is_file():
        return _phep(ten, DO, [f"không có {TEP_CO} — không còn lớp cờ tính năng V7"])
    spec = importlib.util.spec_from_file_location("_khoa_he_thong_co_v7", tep)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod  # dataclass cần mô-đun có trong sys.modules lúc nạp; gỡ ngay sau khi đo
    try:
        spec.loader.exec_module(mod)  # type: ignore[union-attr]
    finally:
        sys.modules.pop(spec.name, None)
    mac_dinh = dict(getattr(mod, "DEFAULT_FEATURE_FLAGS", {}) or {})
    bo = sorted(set(CO_RUI_RO_TOI_THIEU) | set(getattr(mod, "HIGH_RISK_FEATURE_FLAGS", ()) or ()))
    sai: List[str] = []
    for k in bo:
        if k not in mac_dinh:
            sai.append(f"{k}: không có trong DEFAULT_FEATURE_FLAGS")
        elif mac_dinh[k] is not False:
            sai.append(f"{k}: mặc định = {mac_dinh[k]!r} (phải False)")
        elif mod.merge_feature_flags({k: "false"}).get(k) is not False:
            sai.append(f"{k}: chuỗi \"false\" lại BẬT cờ — ép kiểu lỏng")
        elif mod.merge_feature_flags({k: True}).get(k) is not True:
            sai.append(f"{k}: True không bật được cờ — merge_feature_flags hỏng")
    if sai:
        return _phep(ten, DO, sai[:10])
    return _phep(ten, XANH, [f"{len(bo)} cờ rủi ro cao tắt mặc định; chuỗi/số không bật được cờ"])


def _do_hien_chuong(goc: Path) -> Dict[str, Any]:
    import governor_nghien_cuu as G  # noqa: PLC0415

    kq = G.kiem_hien_chuong_tep(repo=goc, goc=goc_he(goc) or goc.parent)
    loi, chua = list(kq.get("loi") or []), list(kq.get("chua_do") or [])
    dm = kq.get("dem") or {}
    return _phep("hiến chương truy nguyên P → R → F → công cụ/test", DO if loi else CHUA_DO_TT if chua else XANH,
                 loi + chua or [f"{dm.get('nguyen_tac', 0)} P · {dm.get('yeu_cau', 0)} R · {dm.get('chuc_nang', 0)} F"])


def _do_vet(goc: Path) -> Dict[str, Any]:
    nguyen, loi, n = V.kiem_chuoi(Q.thu_muc_qms(None, goc))
    return _phep("chuỗi vết kiểm toán hệ thống", XANH if nguyen else DO, loi[:10] or [f"{n} sự kiện, chuỗi nguyên vẹn"])


def _do_lock(goc: Path) -> Dict[str, Any]:
    p = goc / TEP_LOCK
    if not p.is_file():
        return _phep(f"{TEP_LOCK} ghim phiên bản", DO, [f"không có {TEP_LOCK} — môi trường không tái lập được"])
    dong = [d.split("#", 1)[0].strip() for d in p.read_text(encoding="utf-8").splitlines()]
    dong = [d for d in dong if d and not d.startswith("-")]
    lech = [d for d in dong if "==" not in d and " @ " not in d]
    if not dong:
        return _phep(f"{TEP_LOCK} ghim phiên bản", DO, [f"{TEP_LOCK} không có gói nào"])
    return _phep(f"{TEP_LOCK} ghim phiên bản", DO if lech else XANH,
                 [f"chưa ghim: {d}" for d in lech[:10]] or [f"{len(dong)} gói ghim «==»"])


def _do_khoi_agent(goc: Path) -> Dict[str, Any]:
    import sinh_tai_lieu_trach_nhiem as S  # noqa: PLC0415

    kh = S.ke_hoach(goc / ".claude" / "agents")
    lech = [p.name for p, cu, moi in kh if cu != moi]
    return _phep("khối trách nhiệm agent khớp bộ sinh", DO if lech else XANH,
                 [f"lệch bản sinh: {t}" for t in lech] or [f"{len(kh)}/{len(kh)} tệp agent khớp"])


def _do_ban_ke_agent(goc: Path) -> Dict[str, Any]:
    r = subprocess.run([sys.executable, "-B", "scripts/regenerate_agent_manifest.py", "--check"], cwd=str(goc),
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300)
    if r.returncode == 0:
        return _phep("bản kê agent sinh lại không lệch", XANH, ["--check đạt"])
    duoi = [d for d in (r.stdout or "").splitlines() if d.strip()][-3:]
    return _phep("bản kê agent sinh lại không lệch", DO, duoi or [f"--check mã {r.returncode}"])


def _luot_dot_bien_gh(goc: Path) -> List[Dict[str, Any]]:
    """Các lượt ĐÃ XONG của workflow đột biến toàn sổ trên GitHub — ném khi không tra được (⇒ ⚪, không xanh)."""
    url = _git(goc, "remote", "get-url", "origin").strip()
    slug = url.split("github.com")[-1].lstrip(":/").removesuffix(".git")
    if slug.count("/") != 1:
        raise RuntimeError(f"remote origin không phải GitHub: {url[:80]}")
    duong_api = f"repos/{slug}/actions/workflows/{WORKFLOW_DOT_BIEN}/runs?status=completed&per_page=30"
    r = subprocess.run(["gh", "api", duong_api,
                        "--jq", "[.workflow_runs[] | {id, sha: .head_sha, ket: .conclusion, luc: .created_at, "
                                "su_kien: .event}]"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
    if r.returncode != 0:
        raise RuntimeError(f"gh api mã {r.returncode}: {(r.stderr or '').strip()[:160]}")
    return json.loads(r.stdout or "[]")


def _cung_bo_may(goc: Path, sha: str, duong: List[str]) -> Optional[bool]:
    """Commit `sha` có CÙNG nội dung với HEAD ở mọi đường dẫn `duong` không; None khi commit vắng ở kho cục bộ."""
    if subprocess.run(["git", "-C", str(goc), "cat-file", "-e", f"{sha}^{{commit}}"],
                      capture_output=True, timeout=60).returncode != 0:
        return None
    r = subprocess.run(["git", "-C", str(goc), "diff", "--quiet", sha, "HEAD", "--", *duong],
                       capture_output=True, timeout=120)
    if r.returncode not in (0, 1):
        raise RuntimeError(f"git diff {sha[:8]}..HEAD: mã {r.returncode}")
    return r.returncode == 0


def danh_gia_luot_dot_bien(luot: List[Dict[str, Any]], cung: Callable[[str], Optional[bool]],
                           nhanh: str = "<nhánh>") -> Dict[str, Any]:
    """Lượt MỚI NHẤT chạy trên bộ máy y hệt HEAD quyết định: success ⇒ 🟢 · failure ⇒ 🔴 · kết thúc khác (huỷ/hết giờ…)
    ⇒ ⚪ lượt không trọn. Không lượt nào cùng bộ máy ⇒ ⚪ kèm lệnh chạy — sổ hợp lệ chưa chứng minh chốt bắt lỗi."""
    nguon = "lượt đột biến toàn sổ trên đúng bộ máy định khoá"
    lenh = f"gh workflow run {WORKFLOW_DOT_BIEN} --ref {nhanh}"
    vang = 0
    for x in sorted(luot, key=lambda x: str(x.get("luc") or ""), reverse=True):
        sha = str(x.get("sha") or "")
        c = cung(sha) if sha else None
        if c is None:
            vang += 1
            continue
        if c is not True:
            continue
        mo_ta = f"lượt {x.get('id')} ({x.get('su_kien')}, {str(x.get('luc') or '')[:10]}) trên {sha[:8]}"
        if x.get("ket") == "success":
            return _phep(nguon, XANH, [f"{mo_ta}: mọi đột biến bị bắt, bộ máy y hệt HEAD"])
        if x.get("ket") == "failure":
            return _phep(nguon, DO, [f"{mo_ta}: THẤT BẠI — còn đột biến sống sót hoặc test đỏ", f"chạy lại: `{lenh}`"])
        return _phep(nguon, CHUA_DO_TT, [f"{mo_ta}: kết thúc «{x.get('ket')}» — lượt không trọn, chưa chứng minh",
                                         f"chạy lại: `{lenh}`"])
    ct = ["chưa có lượt đột biến toàn sổ nào chạy trên bộ máy y hệt HEAD (vùng khoá + mọi tệp đích của sổ)",
          f"chạy: `{lenh}`"]
    if vang:
        ct.append(f"{vang} lượt có commit không có trong kho cục bộ — `git fetch origin` rồi đo lại")
    return _phep(nguon, CHUA_DO_TT, ct)


def _do_luot_dot_bien(goc: Path) -> Dict[str, Any]:
    import kiem_dot_bien_dinh_ky as KDB  # noqa: PLC0415

    duong = sorted(set(vung_khoa(goc)) | {str(m.get("tep")) for m in KDB.doc_so(Path(goc)) if m.get("tep")})
    try:
        nhanh = _git(goc, "rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{u}").strip().split("/", 1)[-1]
    except RuntimeError:
        nhanh = "<nhánh>"
    return danh_gia_luot_dot_bien(_luot_dot_bien_gh(goc), lambda sha: _cung_bo_may(goc, sha, duong), nhanh)


def do_nam_truc_rieng(goc: Path) -> Dict[str, List[Dict[str, Any]]]:
    """Phép đo RIÊNG của từng trục ở cấp hệ thống (đo trên chính repo `goc`). Mỗi phép đo hỏng ⇒ ⚪ riêng phép đó."""
    goc = Path(goc)
    if not cung_repo(goc):
        return json_tu_repo(goc, ["tools/khoa_he_thong.py", "nam-truc-rieng", "--json"])
    ra: Dict[str, List[Dict[str, Any]]] = {t: [] for t, _ in NAM_TRUC_HE}
    try:
        phu = _do_phu_cong(goc)
    except BaseException as exc:  # noqa: BLE001
        if isinstance(exc, (KeyboardInterrupt, SystemExit)):
            raise
        phu = {t: _phep("khung năm trục ở 11 cổng", CHUA_DO_TT, [f"phép đo hỏng — {type(exc).__name__}: {exc}"[:200]])
               for t, _ in NAM_TRUC_HE}
    for t, _ in NAM_TRUC_HE:
        ra[t].append(phu[t])
    ra["khoa_hoc"].append(_phep_an_toan("lớp quy chuẩn Q1–Q8", lambda: _do_quy_chuan(goc)))
    ra["dao_duc"].append(_phep_an_toan("YC-22 ed1", _do_ed1))
    ra["dao_duc"].append(_phep_an_toan("cờ rủi ro cao V7", lambda: _do_co_rui_ro(goc)))
    ra["chat_luong"].append(_phep_an_toan("lượt đột biến toàn sổ", lambda: _do_luot_dot_bien(goc)))
    ra["truy_vet"].append(_phep_an_toan("hiến chương", lambda: _do_hien_chuong(goc)))
    ra["truy_vet"].append(_phep_an_toan("vết kiểm toán", lambda: _do_vet(goc)))
    ra["tai_lap"].append(_phep_an_toan(TEP_LOCK, lambda: _do_lock(goc)))
    ra["tai_lap"].append(_phep_an_toan("khối agent", lambda: _do_khoi_agent(goc)))
    ra["tai_lap"].append(_phep_an_toan("bản kê agent", lambda: _do_ban_ke_agent(goc)))
    return ra


def nguon_that() -> Nguon:
    return {"lop_he": _lop_he_that, "tieu_chuan": _tieu_chuan_that, "nguyen_tac": _nguyen_tac_that,
            "capa_he": _capa_he_that, "dot_bien": _dot_bien_that, "agent": _agent_that, "git": _git_that,
            "ci": _ci_that, "bang_ke": _bang_ke_that, "nam_truc": do_nam_truc_rieng}


# ═════════════════════════════════ chín điều kiện ══════════════════════════════════════════════
def dieu_kien_lop_he(lh: Dict[str, Any]) -> Dict[str, Any]:
    """🤖 cần sửa ⇒ 🔴 · 👤 chờ bác sĩ ⇒ 🔴 (chưa hoàn thiện) · chưa đo được ⇒ ⚪ · chỉ còn ⏳ chờ PR cặp (`viec_cho`,
    16/12/2026) ⇒ ⏳ · còn lại 🟢."""
    viec_he, nguoi, chua, cho = (list(lh.get(k) or []) for k in ("viec_he", "viec_nguoi", "khong_do", "viec_cho"))
    ct = [f"🤖 {v.get('mo_ta')} — `{v.get('lenh')}`" for v in viec_he]
    ct += [f"👤 {v.get('mo_ta')} — `{v.get('lenh')}`" for v in nguoi]
    ct += [f"⚪ {v.get('mo_ta')}" for v in chua]
    ct += [f"⏳ {v.get('mo_ta')}" for v in cho]
    tom = lh.get("tom_tat") or {}
    if not tom:
        return _do("lop_he", CHUA_DO_TT, ct + ["không có lớp hệ nào được đo"])
    tt = DO if (viec_he or nguoi) else (CHUA_DO_TT if chua else (CHO if cho else XANH))
    tom_dong = [f"{v.get('ten')}: 🟢 {v.get('dat', 0)} · 🤖 {v.get('can_sua', 0)} · 👤 {v.get('cho_bac_si', 0)} · "
                f"⚪ {v.get('chua_do', 0)}" + (f" · ⏳ {v['cho_pr_cap']}" if v.get("cho_pr_cap") else "")
                for v in tom.values() if isinstance(v, dict)]
    return _do("lop_he", tt, ct, tom_tat=tom_dong)


def dieu_kien_tieu_chuan(tc: Dict[str, Any]) -> Dict[str, Any]:
    t = tc.get("tong") or {}
    dong = (f"agent {t.get('agent_dat')}/{t.get('agent')} · điều phối {t.get('dieu_phoi_dat')}/{t.get('dieu_phoi')} · "
            f"công cụ {t.get('cong_cu_dat')}/{t.get('cong_cu')}")
    if tc.get("dat") is True:
        return _do("tieu_chuan", XANH, [dong])
    loi = [d.strip() for d in str(tc.get("bao_cao") or "").splitlines() if "❌" in d][:12]
    return _do("tieu_chuan", DO, [dong] + loi)


def dieu_kien_nguyen_tac(nt: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    if nt is None:
        return _do("nguyen_tac", CHUA_DO_TT,
                   ["không thấy repo gốc (tools/khoa_nguyen_tac.py) — đặt EBM_WORKSPACE_ROOT"])
    kq, khoa, kdd = nt["kq"], nt["KHOA"], nt["KDD"]
    bo = list(kq.get("bo") or [])
    if not bo:
        return _do("nguyen_tac", CHUA_DO_TT, ["danh mục bộ nguyên tắc rỗng"])
    chua_khoa = [b for b in bo if b.get("trang_thai") != khoa]
    ct = [f"{b.get('ma')} {b.get('trang_thai')}: {'; '.join(map(str, b.get('ghi_chu') or []))[:160]}"
          for b in chua_khoa]
    ct += [f"sổ duyệt: {x}" for x in kq.get("loi_so") or []]
    # Dự thảo chưa duyệt · đổi sau duyệt · lệch nguyên văn · sổ duyệt hỏng ⇒ 🔴; chỉ «không đo được» ⇒ ⚪.
    if kq.get("co_do") or kq.get("loi_so") or any(b.get("trang_thai") != kdd for b in chua_khoa):
        return _do("nguyen_tac", DO, ct)
    if chua_khoa:
        return _do("nguyen_tac", CHUA_DO_TT, ct)
    return _do("nguyen_tac", XANH, [f"{len(bo)}/{len(bo)} bộ nguyên tắc đã khoá"])


def dieu_kien_capa(ds: List[Dict[str, Any]], kiem: Dict[str, Any]) -> Dict[str, Any]:
    mo = [c for c in ds if c.get("trang_thai") not in CAPA_XONG]
    if not isinstance(kiem, dict):
        return _do("capa_he", CHUA_DO_TT, ["không đọc được kết quả kiểm sổ CAPA"])
    do_so = [str(x) for x in kiem.get("do") or []]
    vang = [str(x) for x in kiem.get("vang") or []]
    ct = [f"{c.get('ma')} {c.get('trang_thai')} (hạn {c.get('han_xu_ly')})" for c in mo]
    ct += [f"sổ CAPA 🔴: {x}" for x in do_so] + [f"sổ CAPA 🟡: {x}" for x in vang]
    if mo or do_so:
        return _do("capa_he", DO, ct)
    if vang:
        return _do("capa_he", CHUA_DO_TT, ct)
    return _do("capa_he", XANH, [f"{len(ds)} CAPA hệ thống, tất cả DONG/HUY"])


def dieu_kien_dot_bien(so: int, loi: List[str]) -> Dict[str, Any]:
    if loi:
        return _do("dot_bien", DO, loi[:20] + ([f"… +{len(loi) - 20}"] if len(loi) > 20 else []))
    if so <= 0:
        return _do("dot_bien", CHUA_DO_TT, ["sổ đột biến rỗng — không có gì chứng minh chốt bắt lỗi"])
    return _do("dot_bien", XANH, [f"{so} đột biến, không trùng mã, mỗi đoạn «cu» khớp đúng một chỗ"])


def dieu_kien_agent(ag: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """Lệch thật / thiếu nguồn ⇒ 🔴 · chỉ còn lệch có PR cặp đang mở mang đúng byte (`cho_cap`) ⇒ ⏳ · còn lại 🟢.
    Mục `cho_cap` khuôn lạ ⇒ coi là lệch thật (fail-closed)."""
    if ag is None:
        return _do("agent", CHUA_DO_TT, ["không thấy repo gốc — không so được bản sao agent với nguồn"])
    so = int((ag.get("so") or ["0"])[0])
    ly = {str(x).partition(":")[0]: str(x) for x in ag.get("ly_do") or []}
    ct = [f"lệch byte: {ly.get(t, t)}" for t in ag.get("lech") or []]
    ct += [f"không có ở nguồn: {t}" for t in ag.get("thieu_nguon") or []]
    cho: List[str] = []
    for x in ag.get("cho_cap") or []:
        try:
            cho.append(PC.dong_cho(x))
        except (KeyError, TypeError, ValueError, AttributeError):
            ct.append(f"lệch byte: mục chờ PR cặp khuôn lạ {x!r}"[:200])
    if ct:
        return _do("agent", DO, ct + cho)
    if cho:
        return _do("agent", CHO, cho + [f"{so - len(cho)}/{so} bản sao trùng byte; {len(cho)} chờ PR cặp gộp — tự hết "
                                        "khi gộp, khoá chỉ ghi khi trùng byte"])
    if so == 0:
        return _do("agent", CHUA_DO_TT, ["không có bản sao agent nào để so"])
    return _do("agent", XANH, [f"{so}/{so} bản sao agent trùng byte nguồn"])


def dieu_kien_git(g: Dict[str, Any]) -> Dict[str, Any]:
    ct = [f"chưa commit: {d}" for d in (g.get("ban") or [])[:15]]
    if not g.get("theo_doi"):
        return _do("git", CHUA_DO_TT if not ct else DO, ct + ["nhánh không theo dõi nhánh nào — khoá phải gắn commit "
                                                               "đã công bố"])
    if str(g.get("truoc")) != "0" or str(g.get("sau")) != "0":
        ct.append(f"HEAD lệch {g.get('theo_doi')}: trước {g.get('truoc')} · sau {g.get('sau')} commit")
    if ct:
        return _do("git", DO, ct)
    return _do("git", XANH, [f"HEAD {str(g.get('head'))[:8]} = {g.get('theo_doi')}, vùng khoá sạch"])


def dieu_kien_ci(ket: Optional[str]) -> Dict[str, Any]:
    if ket is None:
        return _do("ci", CHUA_DO_TT, ["không tra được GitHub (mạng/gh) — CI chưa đo được"])
    ds = [k for k in ket.split(",") if k]
    if not ds:
        return _do("ci", CHUA_DO_TT, [f"HEAD chưa có check «{CHECK_BAT_BUOC}»"])
    if all(k == "success" for k in ds):
        return _do("ci", XANH, [f"«{CHECK_BAT_BUOC}» success"])
    if any(k in ("failure", "cancelled", "timed_out", "action_required", "startup_failure", "stale") for k in ds):
        return _do("ci", DO, [f"«{CHECK_BAT_BUOC}»: {ket}"])
    return _do("ci", CHUA_DO_TT, [f"«{CHECK_BAT_BUOC}» đang chạy: {ket}"])


# ═════════════════════════════════ bản khoá + kiểm soát thay đổi ═══════════════════════════════
def dieu_kien_nam_truc(rieng: Any, dk: Dict[str, Dict[str, Any]]) -> Dict[str, Any]:
    """Trục: có phép đo riêng 🔴 hoặc điều kiện phản chiếu 🔴 ⇒ 🔴 · còn ⚪ (kể cả trục KHÔNG có phép đo riêng nào) ⇒ ⚪
    · còn ⏳ phản chiếu (chờ PR cặp, 16/12/2026) ⇒ ⏳ · còn lại 🟢. Chỉ phép đo riêng chưa đạt nêu chi tiết; phản
    chiếu chỉ nêu tên điều kiện (lý do đã ở đó). Phép đo riêng không bao giờ được tự khai ⏳ (lạ ⇒ ⚪)."""
    if not isinstance(rieng, dict):
        return _do("nam_truc", CHUA_DO_TT, ["không đọc được phép đo năm trục của hệ"])
    ct: List[str] = []
    nam: Dict[str, Any] = {}
    for t, ten in NAM_TRUC_HE:
        ds = [x for x in rieng.get(t) or [] if isinstance(x, dict)]
        for x in ds:
            if x.get("tt") not in (XANH, DO, CHUA_DO_TT):
                x["tt"] = CHUA_DO_TT
        pc = {k: dk[k]["tt"] for k in PHAN_CHIEU_TRUC[t] if k in dk}
        tts = [x["tt"] for x in ds] + list(pc.values())
        if not ds:
            ct.append(f"⚪ {ten}: trục không có phép đo riêng của hệ — hệ phải xây phép đo")
        ket = DO if DO in tts else (CHUA_DO_TT if (CHUA_DO_TT in tts or not ds) else (CHO if CHO in tts else XANH))
        for x in ds:
            if x["tt"] != XANH:
                ct.append(f"{BIEU_TUONG[x['tt']]} {ten} — {x.get('nguon')}: {'; '.join(x.get('chi_tiet') or [])}"[:240])
        xau = [k for k, v in pc.items() if v != XANH]
        if xau:
            ct.append(f"{BIEU_TUONG[ket]} {ten} — phản chiếu điều kiện {', '.join(xau)}")
        nam[t] = {"ten": ten, "ket": ket, "rieng": ds, "phan_chieu": pc}
    kets = [v["ket"] for v in nam.values()]
    tt = DO if DO in kets else (CHUA_DO_TT if CHUA_DO_TT in kets else (CHO if CHO in kets else XANH))
    tom = " · ".join(f"{v['ten']} {BIEU_TUONG[v['ket']]}" for v in nam.values())
    return _do("nam_truc", tt, ct or ["mỗi trục có phép đo riêng của hệ và đều đạt"], nam=nam, tom_tat=[tom])


def doc_ban_khoa(goc: Path) -> Optional[Dict[str, Any]]:
    p = Path(goc) / TEP_KHOA
    return Q.doc_json(p) if p.is_file() else None


def doc_bang_ke(goc: Path, so: int) -> Dict[str, str]:
    p = Path(goc) / THU_MUC_BANG_KE / f"v{so}.tsv"
    ra: Dict[str, str] = {}
    for dong in p.read_text(encoding="utf-8").splitlines():
        if dong and not dong.startswith("#"):
            duong, _, sha = dong.partition("\t")
            ra[duong] = sha
    return ra


def doc_muc_tep_rieng(goc: Path) -> Tuple[List[Dict[str, Any]], List[str]]:
    """(mục, lỗi) của sổ thay đổi dạng MỖI MỤC MỘT TỆP `config/khoa_he_thong/thay_doi/<mã>.json` (17/12/2026).

    Mỗi tệp đúng MỘT mục (đối tượng JSON) và tên tệp = mã mục — bản sao xung đột của OneDrive («… 2.json»), tệp đổi tên
    hay tệp lạ (không phải .json) đều là lỗi, không bị bỏ qua âm thầm. Bỏ qua tệp ẩn (tệp tạm của ghi nguyên tử,
    .DS_Store): tệp ẩn không bao giờ được tính là mục nên không phủ được thay đổi nào."""
    d = Path(goc) / THU_MUC_THAY_DOI
    muc: List[Dict[str, Any]] = []
    loi: List[str] = []
    if not d.is_dir():
        return muc, loi
    for p in sorted(d.iterdir()):
        if p.name.startswith("."):
            continue
        ten = f"{THU_MUC_THAY_DOI}/{p.name}"
        if p.suffix != ".json" or not p.is_file():
            loi.append(f"{ten}: tệp lạ trong sổ thay đổi — chỉ nhận tệp mục <mã>.json")
            continue
        try:
            m = json.loads(p.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            loi.append(f"{ten}: tệp mục đọc hỏng — {type(exc).__name__}")
            continue
        if not isinstance(m, dict) or m.get("ma") != p.stem:
            ma = m.get("ma") if isinstance(m, dict) else None
            loi.append(f"{ten}: mã mục {ma!r} khác tên tệp — mỗi tệp đúng một mục, tên tệp = mã")
            continue
        muc.append(m)
    return muc, loi


def _khoa_sap_muc(m: Dict[str, Any]) -> Tuple[int, int, str]:
    ma = str(m.get("ma") or "")
    k = _MAU_SO_TD.search(ma)
    return (int(k.group(1)), int(k.group(2)), ma) if k else (10 ** 9, 10 ** 9, ma)


def gop_thay_doi(goc: Path, bk: Dict[str, Any]) -> Tuple[Dict[str, Any], List[str]]:
    """(bản sao `bk` mang SỔ THAY ĐỔI ĐẦY ĐỦ, lỗi) — nguồn đọc DUY NHẤT của mọi phép kiểm mục thay đổi (17/12/2026).

    Sổ đầy đủ = mảng cũ `thay_doi` trong tệp khoá (đóng băng, giữ thứ tự) + mọi tệp mục (`doc_muc_tep_rieng`, sắp theo
    phiên bản · số). Lỗi khi tệp mục hỏng/lạ hoặc một mã xuất hiện quá một lần (giữa hai nguồn hay trong một nguồn) —
    hai mục cùng mã cùng khớp MỘT sự kiện vết nên đối chiếu vết không tự bắt được. Không bao giờ ghi lại `bk`."""
    tep, loi = doc_muc_tep_rieng(goc)
    cu = [m for m in bk.get("thay_doi") or [] if isinstance(m, dict)]
    dem = Counter(str(m.get("ma")) for m in cu + tep)
    loi += [f"mục thay đổi {k}: {v} bản ghi trong sổ (mảng cũ + tệp mục) — mỗi mã đúng một mục"
            for k, v in sorted(dem.items()) if v > 1]
    ra = dict(bk)
    ra["thay_doi"] = cu + sorted(tep, key=_khoa_sap_muc)
    return ra, loi


def _cay_chinh(goc: Path) -> Optional[Path]:
    """Cây chính của repo (`git config --local ebm.cayChinh`, .git ngoài cây) khi `goc` là MỘT worktree KHÁC nó."""
    try:
        r = subprocess.run(["git", "-C", str(goc), "config", "--local", "--get", "ebm.cayChinh"], capture_output=True,
                           text=True, encoding="utf-8", errors="replace", timeout=30)
    except (OSError, subprocess.SubprocessError):
        return None
    duong = (r.stdout or "").strip()
    if r.returncode != 0 or not duong:
        return None
    cay = Path(duong)
    if not cay.is_dir() or cay.resolve() == Path(goc).resolve():
        return None
    return cay


def thu_muc_vet_ghi(goc: Path) -> Path:
    """Thư mục QMS mang vết kiểm toán hệ thống để GHI sự kiện và CẤP SỐ TD (17/12/2026).

    Vết là hồ sơ chung (gitignored) ở CÂY CHÍNH; worktree của một PR không có vết. Trước đây `them-thay-doi` chạy trong
    worktree sẽ cấp số chỉ theo sổ của nhánh (trùng số với PR khác) và tạo một chuỗi vết MỚI trong worktree ⇒ các phiên
    phải đặt tạm sổ của PR vào cây chính để ghi (gốc sự cố trùng mã 16/12). Nay: `goc` có vết ⇒ vết đó; không có mà cây
    chính (`ebm.cayChinh`) có ⇒ vết cây chính; không có nơi nào ⇒ `<goc>/qms` như cũ. Chỉ dùng cho GHI/CẤP SỐ — phép
    KIỂM vẫn đọc vết của chính `goc` (bản checkout CI không có vết chỉ ghi chú)."""
    qd = Q.thu_muc_qms(None, Path(goc))
    if V.tep_so(qd).is_file():
        return qd
    cay = _cay_chinh(goc)
    if cay is not None and V.tep_so(Q.thu_muc_qms(None, cay)).is_file():
        return Q.thu_muc_qms(None, cay)
    return qd


def bam_bang_ke(bk: Dict[str, str]) -> str:
    return hashlib.sha256("".join(f"{k}\t{bk[k]}\n" for k in sorted(bk)).encode("utf-8")).hexdigest()


def bam_phien_ban(pb: Dict[str, Any]) -> str:
    return Q.bam(pb)


def _dinh_chinh_vet(sk: List[Dict[str, Any]]) -> Tuple[set, List[str]]:
    """(stt các sự kiện THAY_DOI_HE_THONG đã được ĐÍNH CHÍNH, ghi chú) — 16/12/2026.

    Đính chính kiểu ALCOA+ (bản gốc giữ nguyên trong chuỗi băm; đính chính nối SAU kèm lý do · người · lúc): một
    sự kiện GHI_CHU trên `config/khoa_he_thong.json` mang `chi_tiet.dinh_chinh = {"stt": n, "bam": <bam sự kiện n>}`
    loại sự kiện n khỏi phép đối chiếu mục ↔ vết. Chỉ áp khi stt VÀ bam trỏ đúng một sự kiện THAY_DOI_HE_THONG; trỏ
    sai ⇒ không áp, ghi chú. Đính chính không bao giờ che được một mục: mục còn 0 sự kiện vẫn là lỗi ở
    `doi_chieu_vet`. Ghi bằng `dinh_chinh_vet` (từ chối khi sự kiện đích là bản ghi DUY NHẤT của mã đó)."""
    theo_stt = {e.get("stt"): e for e in sk}
    bo: set = set()
    ghi: List[str] = []
    for e in sk:
        dc = (e.get("chi_tiet") or {}).get("dinh_chinh") if e.get("loai") == "GHI_CHU" else None
        if dc is None:
            continue
        dich = theo_stt.get(dc.get("stt")) if isinstance(dc, dict) else None
        if dich is None or dich.get("loai") != LOAI_THAY_DOI or dich.get("bam") != dc.get("bam"):
            ghi.append(f"đính chính ở sự kiện #{e.get('stt')} trỏ sai (stt/bam không khớp một sự kiện {LOAI_THAY_DOI}) "
                       "— không áp")
            continue
        bo.add(dich["stt"])
        ma_dich = (dich.get("chi_tiet") or {}).get("ma")
        ghi.append(f"sự kiện #{dich['stt']} ({ma_dich}) đã đính chính ở #{e.get('stt')}: "
                   f"{str(e.get('ly_do') or '')[:140]}")
    return bo, ghi


def doi_chieu_vet(goc: Path, bk: Dict[str, Any], bat_buoc: bool) -> Tuple[List[str], List[str]]:
    """(lỗi, ghi chú) khi đối chiếu bản khoá với vết kiểm toán hệ thống. Mỗi phiên bản ↔ đúng MỘT sự kiện KHOA_HE_THONG
    (băm phiên bản + băm bảng kê); mỗi mục `thay_doi` ↔ đúng MỘT sự kiện THAY_DOI_HE_THONG (phiên bản · mẫu tệp · lý
    do); sự kiện khoá không còn phiên bản tương ứng ⇒ phiên bản bị xoá. Không có tệp vết: `bat_buoc` ⇒ lỗi, không thì
    ghi chú (bản checkout CI — vết là hồ sơ OneDrive ngoài git). Mục đối chiếu = sổ ĐẦY ĐỦ (`gop_thay_doi`: mảng cũ
    của `bk` + tệp mục của `goc`, 17/12/2026) — truyền `bk` thô như đọc từ tệp khoá."""
    qd = Q.thu_muc_qms(None, Path(goc))
    if not V.tep_so(qd).is_file():
        if bat_buoc:
            return ["mất vết kiểm toán hệ thống — bản khoá không còn đối chiếu được với sự kiện đã ghi"], []
        return [], ["vết kiểm toán hệ thống không có ở bản checkout này — đối chiếu bản khoá ↔ vết chạy ở cây chính"]
    nguyen, loi_chuoi, _ = V.kiem_chuoi(qd)
    if not nguyen:
        return [f"vết kiểm toán hệ thống hỏng: {loi_chuoi[0]}"], []
    sk = V.su_kien_cua(qd, TEP_KHOA)
    da_dinh_chinh, ghi_dc = _dinh_chinh_vet(sk)
    loi: List[str] = []
    pbs = list(bk.get("phien_ban") or [])
    for i, pb in enumerate(pbs, 1):
        so = pb.get("so")
        if so != i:
            loi.append(f"phiên bản thứ {i} mang số {so} — thiếu/chèn/đổi thứ tự phiên bản")
        ev = [e for e in sk if e.get("loai") == LOAI_SU_KIEN and (e.get("chi_tiet") or {}).get("phien_ban") == so]
        if len(ev) != 1:
            loi.append(f"v{so}: {len(ev)} sự kiện {LOAI_SU_KIEN} ở vết kiểm toán (phải đúng 1)")
            continue
        ct = ev[0].get("chi_tiet") or {}
        if ct.get("bam_phien_ban") != bam_phien_ban(pb) or ct.get("bam_bang_ke") != pb.get("bam_bang_ke"):
            loi.append(f"v{so} khác băm ở vết kiểm toán — bản khoá bị sửa sau khi ghi (lời bác sĩ/điều kiện/bảng kê)")
    so_co = {pb.get("so") for pb in pbs}
    for e in sk:
        if e.get("loai") == LOAI_SU_KIEN and (e.get("chi_tiet") or {}).get("phien_ban") not in so_co:
            loi.append(f"sự kiện khoá v{(e.get('chi_tiet') or {}).get('phien_ban')} không còn phiên bản trong bản khoá "
                       "— phiên bản bị xoá")
    for m in gop_thay_doi(goc, bk)[0]["thay_doi"]:
        ev = [e for e in sk if e.get("loai") == LOAI_THAY_DOI and (e.get("chi_tiet") or {}).get("ma") == m.get("ma")
              and e.get("stt") not in da_dinh_chinh]
        if len(ev) != 1:
            loi.append(f"mục thay đổi {m.get('ma')}: {len(ev)} sự kiện {LOAI_THAY_DOI} ở vết (phải đúng 1)")
            continue
        ct = ev[0].get("chi_tiet") or {}
        if (ct.get("phien_ban") != m.get("phien_ban") or ct.get("tep") != m.get("tep")
                or ev[0].get("ly_do") != f"{m.get('ma')}: {str(m.get('ly_do') or '')[:160]}"):
            loi.append(f"mục thay đổi {m.get('ma')} khác vết kiểm toán — bị sửa sau khi ghi (phiên bản/mẫu tệp/lý do)")
    return loi, ghi_dc


def kiem_thay_doi(goc: Path = BASE, *, nguon: Optional[Nguon] = None, doi_vet_bat_buoc: bool = False) -> Dict[str, Any]:
    """CHUA_KHOA (chưa khoá) · HONG · SACH (không đổi) · CO_KIEM_SOAT (mọi tệp đổi được phủ) · NGOAI_KIEM_SOAT.
    `doi_vet_bat_buoc` (đánh giá đầy đủ ở cây chính): thiếu vết kiểm toán khi đã có bản khoá ⇒ HONG."""
    n = nguon or nguon_that()
    try:
        bk = doc_ban_khoa(goc)
    except (OSError, ValueError) as exc:
        return {"trang_thai": "HONG", "tt": DO, "chi_tiet": [f"bản khoá đọc hỏng: {type(exc).__name__}"]}
    if bk is None:
        return {"trang_thai": "CHUA_KHOA", "tt": KAD, "chi_tiet": ["hệ thống chưa có phiên bản khoá nào"]}
    pbs = bk.get("phien_ban") or []
    if bk.get("schema") != SCHEMA or not pbs:
        return {"trang_thai": "HONG", "tt": DO, "chi_tiet": ["bản khoá sai lược đồ hoặc không có phiên bản"]}
    cuoi = pbs[-1]
    so = cuoi.get("so")
    day_du, loi_so = gop_thay_doi(goc, bk)
    if loi_so:
        return {"trang_thai": "HONG", "tt": DO, "so": so, "chi_tiet": loi_so[:12]}
    loi_vet, ghi_vet = doi_chieu_vet(goc, bk, doi_vet_bat_buoc)
    if loi_vet:
        return {"trang_thai": "HONG", "tt": DO, "so": so, "chi_tiet": loi_vet[:12]}
    try:
        cu = doc_bang_ke(goc, int(so))
    except (OSError, ValueError, TypeError) as exc:
        return {"trang_thai": "HONG", "tt": DO, "chi_tiet": [f"bảng kê v{so} đọc hỏng: {type(exc).__name__}"]}
    if bam_bang_ke(cu) != cuoi.get("bam_bang_ke"):
        return {"trang_thai": "HONG", "tt": DO, "so": so,
                "chi_tiet": [f"bảng kê v{so} khác băm ghi trong bản khoá — sửa tay bảng kê"]}
    moi, loi = _goi_nguon("bang_ke", n["bang_ke"], goc)
    if loi:
        return {"trang_thai": "CHUA_DO", "tt": CHUA_DO_TT, "so": so, "chi_tiet": loi["chi_tiet"]}
    doi = sorted({k for k in set(cu) | set(moi) if cu.get(k) != moi.get(k)})
    if not doi:
        return {"trang_thai": "SACH", "tt": XANH, "so": so, "doi": [],
                "chi_tiet": [f"khoá hệ thống v{so} ({cuoi.get('khoa_luc')}): vùng khoá không đổi"] + ghi_vet}
    muc = [m for m in day_du["thay_doi"] if m.get("phien_ban") == so]
    ngoai = [t for t in doi if not any(fnmatch.fnmatch(t, mau) for m in muc for mau in m.get("tep") or [])]
    if ngoai:
        return {"trang_thai": "NGOAI_KIEM_SOAT", "tt": DO, "so": so, "doi": doi, "ngoai": ngoai,
                "chi_tiet": [f"{len(ngoai)}/{len(doi)} tệp đổi sau khoá hệ thống v{so} KHÔNG có mục kiểm soát thay "
                             "đổi: " + ", ".join(ngoai[:12]) + (" …" if len(ngoai) > 12 else ""),
                             "ghi mục: python3 tools/khoa_he_thong.py them-thay-doi --ly-do \"<vì sao>\" "
                             "--tep \"<mẫu>\" --can-cu pr:<repo#số>"]}
    return {"trang_thai": "CO_KIEM_SOAT", "tt": XANH, "so": so, "doi": doi,
            "chi_tiet": [f"{len(doi)} tệp đổi sau khoá v{so}, đều có mục kiểm soát thay đổi ({len(muc)} mục)",
                         *ghi_vet]}


_MAU_SO_TD = re.compile(r"-v(\d+)-(\d+)$")


def ma_thay_doi_moi(goc: Path, bk: Dict[str, Any], so: int) -> str:
    """Mã mục kiểm soát thay đổi kế tiếp cho phiên bản khoá `so` — số thứ tự = số LỚN NHẤT đã dùng + 1, tính trên CẢ sổ
    `thay_doi` của nhánh đang đứng LẪN vết kiểm toán hệ (hồ sơ chung ở cây chính, mọi phiên đều ghi vào đó).

    Nguyên nhân gốc sự cố 15–16/12/2026: số cũ = ĐẾM mục trên nhánh + 1. Các phiên song song, mỗi phiên một nhánh chưa
    gộp, cùng đếm ra một số ⇒ TD-20261215-v1-33, -35, -39 mỗi mã có HAI sự kiện ở vết, phải đính chính tay và hai PR
    mang cùng mã không gộp chung được. Vết là điểm tuần tự hoá duy nhất giữa các phiên nên số phải lấy từ đó; không có
    vết (bản checkout CI) thì lấy theo sổ. Dùng số lớn nhất chứ không đếm: sổ của nhánh có thể thiếu mục của PR khác.
    17/12/2026: sổ = mảng cũ trong `bk` + tệp mục của `goc`; vết = `thu_muc_vet_ghi` (worktree ⇒ vết cây chính)."""
    da_dung: List[int] = []
    for m in list(bk.get("thay_doi") or []) + doc_muc_tep_rieng(goc)[0]:
        k = _MAU_SO_TD.search(str(m.get("ma") or ""))
        if m.get("phien_ban") == so and k:
            da_dung.append(int(k.group(2)))
    qd = thu_muc_vet_ghi(goc)
    if V.tep_so(qd).is_file():
        for e in V.su_kien_cua(qd, TEP_KHOA):
            ct = e.get("chi_tiet") or {}
            k = _MAU_SO_TD.search(str(ct.get("ma") or ""))
            if e.get("loai") == LOAI_THAY_DOI and ct.get("phien_ban") == so and k:
                da_dung.append(int(k.group(2)))
    return f"TD-{Q.bay_gio()[:10].replace('-', '')}-v{so}-{max(da_dung, default=0) + 1:02d}"


def them_thay_doi(goc: Path, ly_do: str, mau: List[str], can_cu: List[Dict[str, str]], tac_nhan: Dict[str, str],
                  capa: Optional[str] = None) -> Dict[str, Any]:
    """Ghi MỘT mục kiểm soát thay đổi cho phiên bản khoá cuối: MỘT TỆP MỚI `config/khoa_he_thong/thay_doi/<mã>.json`
    (+ sự kiện THAY_DOI_HE_THONG ở vết chung `thu_muc_vet_ghi`). Không sửa tệp khoá: hai nhánh cùng thêm mục chỉ thêm
    hai tệp khác tên ⇒ git gộp không xung đột (17/12/2026). Vết ghi TRƯỚC tệp: sự kiện giữ chỗ số TD ở hồ sơ chung;
    tệp mục ghi hỏng chỉ để lại một sự kiện thừa vô hại, không bao giờ một mục không có vết."""
    loi = Q.kiem_tac_nhan(tac_nhan)
    if loi:
        raise ValueError("; ".join(loi))
    if len(ly_do.strip()) < 10:
        raise ValueError("lý do thay đổi quá ngắn (≥ 10 ký tự) — ghi vì sao đổi")
    mau = [m.strip() for m in mau if m and m.strip()]
    if not mau:
        raise ValueError("cần ít nhất một mẫu tệp (--tep)")
    xau = [m for m in mau if m in ("*", "**", "*/*") or not m.split("/")[0].replace("*", "")]
    if xau:
        raise ValueError(f"mẫu quá rộng {xau} — phải bắt đầu bằng thư mục cụ thể (vd tools/ten_cong_cu.py)")
    if not can_cu or any(c.get("loai") not in LOAI_CAN_CU or not str(c.get("gia_tri") or "").strip() for c in can_cu):
        raise ValueError(f"căn cứ phải dạng loai:giá-trị với loai thuộc {LOAI_CAN_CU}")
    bk = doc_ban_khoa(goc)
    if bk is None or not bk.get("phien_ban"):
        raise ValueError("hệ thống chưa khoá — chưa cần kiểm soát thay đổi")
    _, loi_so = gop_thay_doi(goc, bk)
    if loi_so:
        raise ValueError("sổ thay đổi đang hỏng — xử lý trước, không ghi thêm: " + "; ".join(loi_so[:3]))
    so = bk["phien_ban"][-1]["so"]
    ma = ma_thay_doi_moi(goc, bk, so)
    p = Path(goc) / THU_MUC_THAY_DOI / f"{ma}.json"
    if p.exists():
        raise ValueError(f"{THU_MUC_THAY_DOI}/{p.name} đã có — không ghi đè mục đã ghi")
    muc = {"ma": ma, "phien_ban": so, "luc": Q.bay_gio(), "ly_do": ly_do.strip(), "tep": mau, "can_cu": can_cu,
           "capa": capa, "tac_nhan": {"vai": tac_nhan["vai"], "ma": tac_nhan["ma"]}}
    V.ghi_su_kien(thu_muc_vet_ghi(goc), LOAI_THAY_DOI, TEP_KHOA, tac_nhan, f"{ma}: {ly_do.strip()[:160]}",
                  {"ma": ma, "phien_ban": so, "tep": mau})
    Q.ghi_json(p, muc)
    return muc


def dinh_chinh_vet(goc: Path, stt: int, ly_do: str, tac_nhan: Dict[str, str]) -> Dict[str, Any]:
    """Nối MỘT sự kiện GHI_CHU đính chính sự kiện THAY_DOI_HE_THONG #stt ghi nhầm (16/12/2026 — xem `_dinh_chinh_vet`).

    Chỉ cho đính chính bản ghi TRÙNG MÃ: mã của sự kiện đích phải còn ≥ 2 sự kiện chưa đính chính (nên mục của mã đó vẫn
    còn bản ghi). Không sửa/xoá sự kiện nào; lý do ≥ 20 ký tự, nêu vì sao nhầm và mục đúng là gì."""
    loi = Q.kiem_tac_nhan(tac_nhan)
    if loi:
        raise ValueError("; ".join(loi))
    if len(ly_do.strip()) < 20:
        raise ValueError("lý do đính chính quá ngắn (≥ 20 ký tự) — nêu vì sao ghi nhầm và mục đúng")
    qd = thu_muc_vet_ghi(goc)
    sk = V.su_kien_cua(qd, TEP_KHOA)
    dich = next((e for e in sk if e.get("stt") == stt), None)
    if dich is None or dich.get("loai") != LOAI_THAY_DOI:
        raise ValueError(f"sự kiện #{stt} không phải {LOAI_THAY_DOI} trên {TEP_KHOA}")
    bo, _ = _dinh_chinh_vet(sk)
    if stt in bo:
        raise ValueError(f"sự kiện #{stt} đã được đính chính")
    ma = (dich.get("chi_tiet") or {}).get("ma")
    cung_ma = [e for e in sk if e.get("loai") == LOAI_THAY_DOI and (e.get("chi_tiet") or {}).get("ma") == ma
               and e.get("stt") not in bo]
    if len(cung_ma) < 2:
        raise ValueError(f"{ma} chỉ còn MỘT sự kiện — đính chính sẽ làm mục mất bản ghi; "
                         "chỉ đính chính bản ghi trùng mã")
    return V.ghi_su_kien(qd, "GHI_CHU", TEP_KHOA, tac_nhan, f"ĐÍNH CHÍNH #{stt} ({ma}): {ly_do.strip()}"[:V.TRAN_LY_DO],
                         {"dinh_chinh": {"stt": stt, "bam": dich.get("bam"), "ma": ma}})


def ghi_khoa(kq: Dict[str, Any], goc: Path, loi_bac_si: str, tac_nhan: Dict[str, str], *,
             nguon: Optional[Nguon] = None) -> Dict[str, Any]:
    """Nối MỘT phiên bản khoá hệ thống + bảng kê vN + MỘT sự kiện KHOA_HE_THONG. Từ chối khi kết luận không DAT."""
    if kq.get("ket") != DAT:
        raise ValueError(f"kết luận {kq.get('ket')} — chỉ khoá hệ thống khi DAT")
    loi = Q.kiem_tac_nhan(tac_nhan)
    if loi:
        raise ValueError("; ".join(loi))
    if len(loi_bac_si.strip()) < 10:
        raise ValueError("cần lời bác sĩ nguyên văn (--loi-bac-si) — khoá hệ thống là quyết định của bác sĩ")
    td = kq.get("thay_doi") or {}
    if td.get("tt") == DO:
        raise ValueError("bản khoá hiện có hỏng hoặc có thay đổi ngoài kiểm soát — xử lý trước, không ghi đè")
    if td.get("trang_thai") == "SACH":
        return {"ghi": False, "ly_do": f"khoá v{td.get('so')} còn hiệu lực và vùng khoá không đổi — không ghi thêm"}
    n = nguon or nguon_that()
    bk_moi = n["bang_ke"](goc)
    if not bk_moi:
        raise ValueError("bảng kê rỗng — không khoá được hệ không có tệp")
    bk = doc_ban_khoa(goc) or {"schema": SCHEMA, "phien_ban": [], "thay_doi": []}
    so = len(bk.get("phien_ban") or []) + 1
    p_bk = Path(goc) / THU_MUC_BANG_KE / f"v{so}.tsv"
    p_bk.parent.mkdir(parents=True, exist_ok=True)
    noi = "".join(f"{k}\t{bk_moi[k]}\n" for k in sorted(bk_moi))
    p_bk.write_text(f"# bảng kê khoá hệ thống v{so} — đường-dẫn<TAB>blob-sha (git ls-files -s)\n" + noi,
                    encoding="utf-8", newline="\n")
    pb = {"so": so, "khoa_luc": Q.bay_gio(), "commit": kq.get("head"), "theo_doi": kq.get("theo_doi"),
          "vung": list(VUNG_KHOA), "bao_dong_app": sum(1 for k in bk_moi if k.startswith(GOI_APP + "/")),
          "so_tep": len(bk_moi), "bam_bang_ke": bam_bang_ke(bk_moi),
          "dieu_kien": {k: v["tt"] for k, v in kq["dieu_kien"].items()}, "bam_danh_gia": kq["bam"],
          "loi_bac_si": loi_bac_si.strip(), "tac_nhan": {"vai": tac_nhan["vai"], "ma": tac_nhan["ma"]},
          "thay_the": (so - 1) if so > 1 else None}
    bk["phien_ban"] = list(bk.get("phien_ban") or []) + [pb]
    bk.setdefault("thay_doi", [])
    Q.ghi_json(Path(goc) / TEP_KHOA, bk)
    V.ghi_su_kien(Q.thu_muc_qms(None, Path(goc)), LOAI_SU_KIEN, TEP_KHOA, tac_nhan,
                  f"khoá hệ thống nghiên cứu v{so}: chín điều kiện 🟢, {len(bk_moi)} tệp vùng khoá",
                  {"phien_ban": so, "bam_phien_ban": bam_phien_ban(pb), "bam_bang_ke": pb["bam_bang_ke"],
                   "commit": pb["commit"]})
    return {"ghi": True, "phien_ban": so, "tep": [TEP_KHOA, p_bk.relative_to(goc).as_posix()]}


# ═════════════════════════════════ bất biến mục TD theo lịch sử git (17/12/2026) ═══════════════════
# Sự cố thật 17/12/2026: commit 4d9496ab (nhánh yk #693) sửa TẠI CHỖ mục TD-20261216-v1-61 sau khi mục đã ghi vết —
# thêm `config/phan_cong_cong_cu.json` vào `tep` (sổ 38 tệp, vết 37). Chốt duy nhất bắt được là đối chiếu vết
# (`doi_chieu_vet`), mà vết là hồ sơ OneDrive ngoài git ⇒ chỉ chạy được ở cây chính, SAU khi gộp (a0373cda): CI của #693
# xanh, khoá hệ thống 🔴 sau gộp. Chốt này lấy chuẩn so từ chính LỊCH SỬ GIT nên chạy được ở CI (lịch sử đầy đủ) và
# pre-commit, không cần vết.
TRUONG_BAT_BIEN: Tuple[str, ...] = ("phien_ban", "tep", "ly_do")
DUONG_SO_TD: Tuple[str, ...] = (TEP_KHOA, THU_MUC_THAY_DOI)
NGUON_UNG_VIEN = ("cay", "chi_muc", "rev")


class LoiLichSu(RuntimeError):
    """Không đọc được lịch sử git đủ để đo (không có git, lịch sử nông, tệp sổ hỏng ở một commit) ⇒ ⚪ chưa đo được."""


def _muc_tu_noi_dung(duong: str, noi_dung: str, kiem_ten: bool) -> List[Dict[str, Any]]:
    """Mục TD trong MỘT tệp sổ: tệp khoá ⇒ mảng cũ `thay_doi`; tệp mục ⇒ đúng một mục. `kiem_ten`: tên tệp phải = mã
    (luật của `doc_muc_tep_rieng`, áp cho bản ứng viên); lịch sử chỉ đọc mã ghi trong tệp. Hỏng ⇒ ValueError."""
    d = json.loads(noi_dung)
    if duong == TEP_KHOA:
        if not isinstance(d, dict):
            raise ValueError(f"{duong}: không phải đối tượng JSON")
        return [m for m in d.get("thay_doi") or [] if isinstance(m, dict)]
    ten = duong.rsplit("/", 1)[-1]
    if not isinstance(d, dict) or not d.get("ma") or (kiem_ten and d.get("ma") != ten[:-len(".json")]):
        raise ValueError(f"{duong}: mã mục {d.get('ma') if isinstance(d, dict) else None!r} khác tên tệp")
    return [d]


def _la_tep_muc(duong: str) -> bool:
    ten = duong.rsplit("/", 1)[-1]
    return duong.startswith(THU_MUC_THAY_DOI + "/") and ten.endswith(".json") and not ten.startswith(".")


class LichSuTD:
    """Ảnh chụp sổ thay đổi (mảng cũ + tệp mục) ở từng commit, đọc thẳng từ đối tượng git (đệm theo commit và blob).

    Không cần cây làm việc, không cần vết kiểm toán: mọi thứ lấy từ `git ls-tree` / `git cat-file` của repo `goc`."""

    def __init__(self, goc: Path) -> None:
        self.goc = Path(goc)
        self._anh: Dict[str, Dict[str, Dict[str, Any]]] = {}
        self._blob: Dict[str, List[Dict[str, Any]]] = {}
        self._do_thi: Dict[Tuple[str, Optional[str]], Dict[str, List[str]]] = {}

    def git(self, *args: str) -> str:
        try:
            return _git(self.goc, *args)
        except (OSError, RuntimeError, subprocess.SubprocessError) as exc:
            raise LoiLichSu(str(exc)[:200]) from exc

    def _doc_blob(self, sha: str, duong: str) -> List[Dict[str, Any]]:
        if sha not in self._blob:
            try:
                self._blob[sha] = _muc_tu_noi_dung(duong, self.git("cat-file", "blob", sha), kiem_ten=False)
            except ValueError as exc:
                raise LoiLichSu(f"{duong} ở blob {sha[:8]} đọc hỏng — {str(exc)[:120]}") from exc
        return self._blob[sha]

    def anh(self, commit: str) -> Dict[str, Dict[str, Any]]:
        """{mã: mục} của sổ ở `commit` (mục cùng mã xuất hiện hai lần trong một commit: giữ bản đầu)."""
        if commit not in self._anh:
            ra: Dict[str, Dict[str, Any]] = {}
            for dong in self.git("ls-tree", "-r", "-z", commit, "--", *DUONG_SO_TD).split("\0"):
                dau, _, duong = dong.partition("\t")
                phan = dau.split()
                if len(phan) != 3 or phan[1] != "blob" or not (duong == TEP_KHOA or _la_tep_muc(duong)):
                    continue
                for m in self._doc_blob(phan[2], duong):
                    ra.setdefault(str(m.get("ma")), m)
            self._anh[commit] = ra
        return self._anh[commit]

    def do_thi(self, dau: str, loai_tru: Optional[str]) -> Dict[str, List[str]]:
        """{commit: cha đã viết lại} của các commit trong `dau ^loai_tru` chạm sổ TD (`--full-history --parents`: cha
        được viết lại về commit chạm sổ gần nhất; commit gộp luôn có mặt)."""
        if (dau, loai_tru) not in self._do_thi:
            args = ["rev-list", "--full-history", "--parents", dau] + ([f"^{loai_tru}"] if loai_tru else [])
            ra: Dict[str, List[str]] = {}
            for dong in self.git(*args, "--", *DUONG_SO_TD).splitlines():
                phan = dong.split()
                if phan:
                    ra[phan[0]] = phan[1:]
            self._do_thi[(dau, loai_tru)] = ra
        return self._do_thi[(dau, loai_tru)]


def _nd(m: Dict[str, Any]) -> Tuple[str, ...]:
    """Nội dung bất biến của một mục (so khớp chính xác, `tep` giữ thứ tự)."""
    return tuple(json.dumps(m.get(k), ensure_ascii=False, sort_keys=True) for k in TRUONG_BAT_BIEN)


def _dong_doi(ls: LichSuTD, dau: str, loai_tru: Optional[str], ma: str) -> Tuple[Dict[Tuple[str, ...], str], List[str]]:
    """Dòng dõi của mục `ma` trong khoảng `dau ^loai_tru`: đi lùi từ `dau` qua các cha CÓ mục đó.

    Trả (gốc, sửa): gốc = {nội dung: commit} của các commit đưa mục vào mà không cha nào có nó; sửa = commit có nội dung
    khác cha (sửa tại chỗ). Commit GỘP mà nội dung trùng ít nhất một cha ⇒ chỉ đi theo các cha trùng: bên kia là một
    mục KHÁC mang cùng mã (trùng số giữa hai nhánh, đã giải khi gộp — TD-20261215-v1-39 ở 2f8e2671, bản kia cấp lại
    thành TD-20261216-v1-43), không phải dòng dõi của mục này; gộp ra nội dung mới không trùng cha nào ⇒ là sửa. Mục bị
    đổi tên/xoá trên nhánh phụ trước khi về nhánh nền (TD-20261215-v1-41 → 46, TD-20261216-v1-51 → 53) không nằm trên
    dòng dõi nên không bị tính."""
    g = ls.do_thi(dau, loai_tru)
    goc_: Dict[Tuple[str, ...], str] = {}
    sua: List[str] = []
    da: set = set()
    cho = [dau]
    while cho:
        c = cho.pop()
        if c in da:
            continue
        da.add(c)
        m = ls.anh(c)[ma]
        cha = [q for q in g.get(c, []) if ma in ls.anh(q)]
        if not cha:
            goc_.setdefault(_nd(m), c)
            continue
        trung = [q for q in cha if _nd(ls.anh(q)[ma]) == _nd(m)]
        if len(cha) > 1 and trung:
            cha = trung
        elif len(trung) < len(cha):
            sua.append(c)
        cho.extend(q for q in cha if q in g)
        for q in cha:
            if q not in g:                       # cha nằm ngoài khoảng (biên) mà có mục: gốc nằm trước khoảng
                goc_.setdefault(_nd(ls.anh(q)[ma]), q)
    return goc_, sua


def _ung_vien(ls: LichSuTD, nguon: str, rev: str) -> Tuple[List[Dict[str, Any]], List[str]]:
    """(mục, lỗi) của bản đang kiểm: `cay` = cây làm việc, `chi_muc` = chỉ mục (pre-commit), `rev` = cây của commit."""
    muc: List[Dict[str, Any]] = []
    loi: List[str] = []
    if nguon == "rev":
        return list(ls.anh(rev).values()), loi
    if nguon == "chi_muc":
        tep = []
        for dong in ls.git("ls-files", "-s", "-z", "--", *DUONG_SO_TD).split("\0"):
            dau, _, duong = dong.partition("\t")
            phan = dau.split()
            if len(phan) == 3:
                tep.append((duong, lambda sha=phan[1]: ls.git("cat-file", "blob", sha)))
    else:
        tep = []
        p = ls.goc / TEP_KHOA
        if p.is_file():
            tep.append((TEP_KHOA, lambda p=p: p.read_text(encoding="utf-8")))
        d = ls.goc / THU_MUC_THAY_DOI
        if d.is_dir():
            tep += [(f"{THU_MUC_THAY_DOI}/{x.name}", lambda x=x: x.read_text(encoding="utf-8"))
                    for x in sorted(d.iterdir()) if x.is_file()]
    for duong, doc in tep:
        if duong != TEP_KHOA and not _la_tep_muc(duong):
            if not duong.rsplit("/", 1)[-1].startswith("."):
                loi.append(f"{duong}: tệp lạ trong sổ thay đổi — chỉ nhận tệp mục <mã>.json")
            continue
        try:
            muc += _muc_tu_noi_dung(duong, doc(), kiem_ten=True)
        except (OSError, ValueError) as exc:
            loi.append(f"{duong}: đọc hỏng — {str(exc)[:160]}")
    return muc, loi


def kiem_bat_bien_td(goc: Path = BASE, *, nguon: str = "cay", rev: str = "HEAD") -> Dict[str, Any]:
    """Mỗi mục TD đã commit KHÔNG được sửa tại chỗ (17/12/2026) — SACH · HONG · CHUA_DO.

    Chuẩn so của một mục = nội dung của nó tại lần ĐẦU nó vào nhánh nền: commit đầu tiên trên chuỗi cha-đầu
    (`--first-parent`) của `rev`/HEAD có mục đó, rồi lùi theo dòng dõi trong khoảng commit đó mang vào (các commit của
    PR, `_dong_doi`) tới commit đã viết ra mục. Nhờ vậy sửa TRONG PR trước khi gộp (sự cố 4d9496ab) cũng bị bắt: CI chạy
    trên commit gộp thử của PR, khoảng của nó là mọi commit của PR. Bản đang kiểm (`nguon`) lệch chuẩn so ở `phien_ban`,
    `tep` (kể cả thứ tự) hay `ly_do` ⇒ 🔴 kèm mã TD, commit gốc và commit đã sửa; mục đã vào chuỗi mà nay vắng ⇒ 🔴 (xoá
    cũng là sửa); mục chưa từng vào chuỗi là mục MỚI ⇒ hợp lệ. Lịch sử nông / không có git / sổ hỏng ở một commit ⇒ ⚪
    CHUA_DO (không bao giờ xanh). Không cần vết kiểm toán (`qms/VET_KIEM_TOAN.jsonl` chỉ có ở cây chính)."""
    if nguon not in NGUON_UNG_VIEN:
        raise ValueError(f"nguồn ứng viên phải thuộc {NGUON_UNG_VIEN}")
    ls = LichSuTD(goc)
    try:
        if ls.git("rev-parse", "--is-shallow-repository").strip() == "true":
            raise LoiLichSu("bản checkout có lịch sử NÔNG — cần lịch sử đầy đủ (actions/checkout fetch-depth: 0)")
        dinh = ls.git("rev-parse", "--verify", "--quiet", f"{rev if nguon == 'rev' else 'HEAD'}^{{commit}}").strip()
        ung_vien, loi_uv = _ung_vien(ls, nguon, dinh)
        chuoi = [d.split() for d in ls.git("log", "--first-parent", "--reverse", "--format=%H %P", dinh, "--",
                                            *DUONG_SO_TD).splitlines() if d.strip()]
        vao: Dict[str, Tuple[str, Optional[str]]] = {}
        for c in chuoi:
            for ma in ls.anh(c[0]):
                vao.setdefault(ma, (c[0], c[1] if len(c) > 1 else None))
        loi: List[str] = list(loi_uv)
        lech: List[Dict[str, Any]] = []
        moi = 0
        dau_cuoi = ls.anh(dinh)
        for m in ung_vien:
            ma = str(m.get("ma"))
            if ma not in vao:
                moi += 1
                continue
            bk, p = vao[ma]
            goc_, sua = _dong_doi(ls, bk, p, ma)
            if len(goc_) != 1:
                loi.append(f"{ma}: {len(goc_)} bản gốc khác nhau cùng vào nhánh nền ở {bk[:8]} "
                           f"({', '.join(c[:8] for c in goc_.values())}) — một bản đã bị thay khi gộp")
                lech.append({"ma": ma, "goc": sorted(c[:8] for c in goc_.values()), "sua": [bk[:8]], "truong": []})
                continue
            nd_goc, c_goc = next(iter(goc_.items()))
            if _nd(m) == nd_goc:
                continue
            truong = [k for k, a, b in zip(TRUONG_BAT_BIEN, nd_goc, _nd(m)) if a != b]
            # commit đã sửa: trong khoảng mục vào nhánh nền, rồi mọi commit chuỗi sau đó làm đổi nội dung của mục
            truoc = nd_goc
            for c in chuoi[next(i for i, x in enumerate(chuoi) if x[0] == bk) + 1:]:
                mc = ls.anh(c[0]).get(ma)
                if mc is not None and _nd(mc) != truoc:
                    sua += _dong_doi(ls, c[0], c[1] if len(c) > 1 else None, ma)[1] or [c[0]]
                    truoc = _nd(mc)
            if nguon != "rev" and (ma not in dau_cuoi or _nd(dau_cuoi[ma]) != _nd(m)):
                sua.append("chi_muc" if nguon == "chi_muc" else "cay_lam_viec")
            sua_ngan = list(dict.fromkeys(s if s in ("chi_muc", "cay_lam_viec") else s[:8] for s in sua))
            lech.append({"ma": ma, "goc": [c_goc[:8]], "sua": sua_ngan or ["?"], "truong": truong})
            loi.append(f"{ma} bị sửa tại chỗ ({', '.join(truong)}) — bản gốc ở {c_goc[:8]}, sửa ở "
                       f"{', '.join(sua_ngan) or '?'}; thay đổi sau phải đi bằng TD MỚI (them-thay-doi)")
        co = {str(m.get("ma")) for m in ung_vien}
        for ma in sorted(set(vao) - co):
            lech.append({"ma": ma, "goc": [vao[ma][0][:8]], "sua": [], "truong": ["xoa"]})
            loi.append(f"{ma} đã vào nhánh nền ở {vao[ma][0][:8]} mà nay vắng khỏi sổ — mục đã commit không được xoá")
    except LoiLichSu as exc:
        return {"trang_thai": "CHUA_DO", "tt": CHUA_DO_TT, "chi_tiet": [f"chưa đo được bất biến mục TD — {exc}"]}
    tong = len(ung_vien)
    if loi:
        return {"trang_thai": "HONG", "tt": DO, "lech": lech, "tong": tong, "moi": moi,
                "chi_tiet": loi[:20] + ([f"… +{len(loi) - 20} lỗi"] if len(loi) > 20 else [])}
    return {"trang_thai": "SACH", "tt": XANH, "lech": [], "tong": tong, "moi": moi,
            "chi_tiet": [f"{tong} mục TD khớp bản gốc ở lần đầu vào nhánh nền ({moi} mục mới chưa vào nhánh nền)"]}


# ═════════════════════════════════ đánh giá ════════════════════════════════════════════════════
def danh_gia(goc: Path = BASE, *, nguon: Optional[Nguon] = None) -> Dict[str, Any]:
    n = nguon or nguon_that()
    goc = Path(goc)
    dk: Dict[str, Dict[str, Any]] = {}

    v, loi = _goi_nguon("lop_he", n["lop_he"], goc)
    dk["lop_he"] = loi or dieu_kien_lop_he(v)
    v, loi = _goi_nguon("tieu_chuan", n["tieu_chuan"], goc)
    dk["tieu_chuan"] = loi or dieu_kien_tieu_chuan(v)
    v, loi = _goi_nguon("nguyen_tac", n["nguyen_tac"], goc)
    dk["nguyen_tac"] = loi or dieu_kien_nguyen_tac(v)
    v, loi = _goi_nguon("capa_he", n["capa_he"], goc)
    dk["capa_he"] = loi or dieu_kien_capa(*v)
    v, loi = _goi_nguon("dot_bien", n["dot_bien"], goc)
    dk["dot_bien"] = loi or dieu_kien_dot_bien(*v)
    v, loi = _goi_nguon("agent", n["agent"], goc)
    dk["agent"] = loi or dieu_kien_agent(v)
    g, loi = _goi_nguon("git", n["git"], goc)
    dk["git"] = loi or dieu_kien_git(g)
    head = (g or {}).get("head")
    if head:
        v, loi = _goi_nguon("ci", n["ci"], goc, head)
        dk["ci"] = loi or dieu_kien_ci(v)
    else:
        dk["ci"] = _do("ci", CHUA_DO_TT, ["không biết HEAD — không tra được CI"])
    if "nam_truc" in n:
        v, loi = _goi_nguon("nam_truc", n["nam_truc"], goc)
        dk["nam_truc"] = loi or dieu_kien_nam_truc(v, dk)
    else:
        dk["nam_truc"] = _do("nam_truc", CHUA_DO_TT, ["nguồn đo năm trục vắng — kiểm cuối năm trục chưa đo được"])
    td = kiem_thay_doi(goc, nguon=n, doi_vet_bat_buoc=True)

    tts = [x["tt"] for x in dk.values()] + ([td["tt"]] if td["tt"] != KAD else [])
    ket = CHUA_DAT if DO in tts else (CHUA_DO if CHUA_DO_TT in tts else (CHO_PR_CAP if CHO in tts else DAT))
    kq = {"schema": SCHEMA, "luc": Q.bay_gio(), "ket": ket, "head": head, "theo_doi": (g or {}).get("theo_doi"),
          "dieu_kien": dk, "thay_doi": td,
          "luu_y": "Chỉ đọc — không ký, không đổi gate_params, không đổi nguyên tắc đã khoá. Cần bác sĩ kiểm chứng."}
    kq["bam"] = Q.bam({k: kq[k] for k in ("ket", "head", "dieu_kien", "thay_doi")})
    return kq


def in_bao_cao(kq: Dict[str, Any], toi_da: int = 10) -> str:
    d = [f"KHOÁ HỆ THỐNG NGHIÊN CỨU (Research Lock) — {BIEU_TUONG[kq['ket']]} {kq['ket']}"]
    for k, ten in DIEU_KIEN:
        x = kq["dieu_kien"][k]
        d.append(f"{BIEU_TUONG[x['tt']]} {ten}")
        for c in x.get("tom_tat") or []:
            d.append(f"    · {c}")
        ct = x.get("chi_tiet") or []
        for c in ct[:toi_da]:
            d.append(f"    • {c[:240]}")
        if len(ct) > toi_da:
            d.append(f"    … +{len(ct) - toi_da} dòng (--json để xem đủ)")
    td = kq["thay_doi"]
    d.append(f"{BIEU_TUONG[td['tt']]} Kiểm soát thay đổi sau khoá: {td['trang_thai']} — {'; '.join(td['chi_tiet'])}")
    if kq.get("de_tai"):
        d.append("Đối chiếu tiến độ đề tài (KHÔNG tính vào kết luận khoá hệ thống):")
        for s in kq["de_tai"]:
            d.append(f"    {BIEU_TUONG.get(s.get('ket'), '?')} {s.get('study')}: {s.get('ket')}")
    d.append("⚪ không bao giờ là đạt; ⏳ chờ PR cặp gộp cũng không — khoá chỉ ghi khi mọi bản sao trùng byte. "
             "Chỉ đọc — không ký, không đổi gate_params, không đổi nguyên tắc đã khoá. "
             "Cần bác sĩ kiểm chứng.")
    return "\n".join(d)


def _de_tai(goc: Path) -> List[Dict[str, Any]]:
    import khoa_de_tai as KDT  # noqa: PLC0415

    return [{"study": s, "ket": KDT.danh_gia(s, goc)["ket"]} for s in KDT._de_tai_that(goc)]


def main(argv: Optional[List[str]] = None) -> int:
    Q.ep_utf8()
    ap = argparse.ArgumentParser(description="Khoá hệ thống nghiên cứu (Research Lock) — chín điều kiện + kiểm soát "
                                             "thay đổi sau khoá.")
    ap.add_argument("lenh", nargs="?", default="kiem",
                    choices=("kiem", "ghi", "kiem-thay-doi", "them-thay-doi", "nam-truc-rieng", "dinh-chinh-vet",
                             "bat-bien-td"))
    ap.add_argument("--goc", default=str(BASE), help="repo y khoa (mặc định repo này)")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--kem-de-tai", action="store_true", help="in kèm kết luận khoá đề tài (không tính vào kết luận)")
    ap.add_argument("--loi-bac-si", default="", help="ghi: lời bác sĩ NGUYÊN VĂN cho lần khoá này")
    ap.add_argument("--ly-do", default="", help="them-thay-doi: vì sao đổi")
    ap.add_argument("--tep", action="append", default=[], help="them-thay-doi: mẫu tệp (fnmatch), lặp được")
    ap.add_argument("--can-cu", action="append", default=[], help="them-thay-doi: loai:giá-trị, lặp được")
    ap.add_argument("--capa", default=None, help="them-thay-doi: mã CAPA liên quan (nếu có)")
    ap.add_argument("--stt", type=int, default=None, help="dinh-chinh-vet: stt sự kiện THAY_DOI_HE_THONG ghi nhầm")
    ap.add_argument("--staged", action="store_true", help="bat-bien-td: kiểm bản ở CHỈ MỤC (pre-commit)")
    ap.add_argument("--rev", default=None, help="bat-bien-td: kiểm cây của một commit (CI: --rev HEAD)")
    ap.add_argument("--vai", default="he_thong")
    ap.add_argument("--ma", default="khoa_he_thong")
    a = ap.parse_args(argv)
    goc = Path(a.goc)
    if not (goc / "tools").is_dir():
        print(f"--goc không phải repo y khoa: {goc}", file=sys.stderr)
        return 3
    tn = {"vai": a.vai, "ma": a.ma}

    if a.lenh == "them-thay-doi":
        cc = []
        for c in a.can_cu:
            loai, _, gt = c.partition(":")
            cc.append({"loai": loai.strip(), "gia_tri": gt.strip()})
        try:
            muc = them_thay_doi(goc, a.ly_do, a.tep, cc, tn, a.capa)
        except ValueError as exc:
            print(f"không ghi — {exc}", file=sys.stderr)
            return 3
        print(json.dumps(muc, ensure_ascii=False, indent=1) if a.json
              else f"✍️ đã ghi {muc['ma']} ⇒ {THU_MUC_THAY_DOI}/{muc['ma']}.json ({', '.join(muc['tep'])}) · vết: "
                   f"{V.tep_so(thu_muc_vet_ghi(goc))}")
        return 0

    if a.lenh == "dinh-chinh-vet":
        try:
            if a.stt is None:
                raise ValueError("cần --stt <số thứ tự sự kiện ghi nhầm>")
            sk = dinh_chinh_vet(goc, a.stt, a.ly_do, tn)
        except ValueError as exc:
            print(f"không ghi — {exc}", file=sys.stderr)
            return 3
        print(f"✍️ đã ghi đính chính #{sk['stt']} cho sự kiện #{a.stt} ({sk['bam'][:16]})")
        return 0

    if a.lenh == "bat-bien-td":
        if a.staged and a.rev:
            print("--staged và --rev loại trừ nhau", file=sys.stderr)
            return 3
        bb = kiem_bat_bien_td(goc, nguon="chi_muc" if a.staged else ("rev" if a.rev else "cay"), rev=a.rev or "HEAD")
        print(json.dumps(bb, ensure_ascii=False, indent=1) if a.json
              else "\n".join([f"{BIEU_TUONG[bb['tt']]} bất biến mục TD: {bb['trang_thai']}"]
                              + [f"    • {c}" for c in bb["chi_tiet"]]))
        return 1 if bb["tt"] == DO else (2 if bb["tt"] == CHUA_DO_TT else 0)

    if a.lenh == "nam-truc-rieng":
        print(json.dumps(do_nam_truc_rieng(goc), ensure_ascii=False, indent=1))
        return 0

    if a.lenh == "kiem-thay-doi":
        td = kiem_thay_doi(goc)
        print(json.dumps(td, ensure_ascii=False, indent=1) if a.json
              else f"{BIEU_TUONG[td['tt']]} {td['trang_thai']} — {'; '.join(td['chi_tiet'])}")
        return 1 if td["tt"] == DO else (2 if td["tt"] == CHUA_DO_TT else 0)

    if a.lenh == "ghi":
        # CHỐT TOÀN VẸN BỘ MÁY (21/12/2026 — P0, F3): điều kiện (7) đã đòi vùng khoá = HEAD = origin; chốt thêm vế
        # (a) sync_safety không 🔴 — đo TRƯỚC danh_gia (mã cũ/OneDrive dở thì cả chín điều kiện đo sai, như lần đo
        # đầu 21/12).
        import toan_ven_bo_may as TVBM  # noqa: PLC0415

        TVBM.dung_neu_bo_may_lech(goc / TEP_KHOA, "khoa_he_thong ghi", goc=goc)
    kq = danh_gia(goc)
    if a.kem_de_tai:
        v, loi = _goi_nguon("de_tai", _de_tai, goc)
        kq["de_tai"] = v if loi is None else [{"study": "?", "ket": CHUA_DO, "loi": loi["chi_tiet"]}]
    ghi_kq: Optional[Dict[str, Any]] = None
    if a.lenh == "ghi":
        try:
            ghi_kq = ghi_khoa(kq, goc, a.loi_bac_si, tn)
        except ValueError as exc:
            ghi_kq = {"ghi": False, "ly_do": str(exc)}
    print(json.dumps(kq, ensure_ascii=False, indent=1, default=str) if a.json else in_bao_cao(kq))
    if ghi_kq is not None:
        print(("✍️ đã ghi khoá hệ thống v{phien_ban}: {tep}".format(**ghi_kq) if ghi_kq.get("ghi")
               else f"không ghi khoá — {ghi_kq.get('ly_do')}"), file=sys.stderr if a.json else sys.stdout)
        if not ghi_kq.get("ghi") and kq["ket"] == DAT:
            return 3
    return MA_THOAT[kq["ket"]]


if __name__ == "__main__":
    sys.exit(main())
