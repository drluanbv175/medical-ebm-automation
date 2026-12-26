#!/usr/bin/env python3
"""KHO CÔNG KHAI KHÔNG CHÉP NGUYÊN VĂN HỒ SƠ ĐỀ TÀI THẬT (26/12/2026).

Vì sao có. Từ 23/12/2026 hồ sơ hai đề tài thật ở kho riêng tư và `ho_so_rieng.py chan-cong-khai` chặn TỆP hồ sơ. Câu của
hồ sơ vẫn vào kho công khai theo đường khác: gói quyết định, nhật ký, phép thử, chú thích trong mã chép nguyên một đoạn.

Phép đo. Tách chữ thành từ (bỏ dấu câu, xuống dòng, nháy, mã `\\uXXXX`), tìm mọi chuỗi ≥ DAI từ liên tiếp của một tệp
trong kho công khai có trong hồ sơ: mọi phiên bản ở kho riêng cộng tệp trên đĩa ở cây chính mà kho riêng chưa có. Chuỗi
trùng chỉ tính là câu của hồ sơ khi còn ≥ RIENG từ không thuộc hai loại chữ không phải của đề tài:
  · chữ mẫu của hệ: chuỗi trong mã nguồn (không gồm chú thích và docstring) và tệp cấu hình ĐÃ ở HEAD, vì bộ sinh in
    chúng vào mọi đề tài. Câu mới viết vào bộ sinh mà hồ sơ đã có trước là chép từ hồ sơ sang, vẫn báo;
  · chữ của bài báo được trích: danh sách tài liệu tham khảo, tiêu đề, tóm tắt.

Dùng:
    python3 tools/kiem_chep_ho_so.py --staged [--repo <kho>]   # chỉ dòng THÊM đang chờ commit (hook gọi)
    python3 tools/kiem_chep_ho_so.py --tat-ca [--repo <kho>]   # mọi tệp đang theo dõi

Mã 0 sạch · 1 có đoạn chép · 2 không đo được (máy không có kho riêng, vd CI): ⚪ không phải đạt.
Chỉ in tệp, dòng, số từ và mã đề tài; KHÔNG BAO GIỜ in chữ của hồ sơ. Bản băm lưu cạnh kho riêng, không vào git.
Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import html
import io
import json
import os
import re
import sys
import tokenize
import unicodedata
import zipfile
from array import array
from multiprocessing import Pool
from pathlib import Path
from typing import Callable, Dict, Iterable, Iterator, List, NamedTuple, Optional, Sequence, Set, Tuple

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE / "tools"))
import ho_so_rieng as HSR  # noqa: E402

DAI, MANH, RIENG = 14, 6, 8
TOI_DA_IN = 40
_MOD = (1 << 61) - 1
_CO_SO = 1_000_003_000_037
#: Chữ, số, mã lệnh và đường dẫn nối bằng - . / : _ là MỘT từ: lệnh dài không thành «đoạn văn».
RE_TU = re.compile(r"\d+(?:[.,]\d+)+(?!\w)|\w+(?:[-./:_]+\w+)*")
RE_U = re.compile(r"\\u([0-9a-fA-F]{4})")
RE_THOAT = re.compile(r"\\[nrt]")
RE_NGAT = re.compile(r"[\"'`\[\]{}<>|=\\+*$#@]")
#: Nơi bộ sinh lấy chữ, và hồ sơ giả lập do chính bộ sinh in ra.
VUNG_MAU = ("tools", "app", "config", "scripts", "runtime", "templates", "prompts", "data", "knowledge-packs", "sync",
            ".claude", "tests/fixtures/gia_lap_nen_g0", "tests/fixtures/gia_lap_a12",
            "tests/fixtures/de_tai_mau/ZZCANARY-CAT-NGANG-MO-TA")
#: Tệp có chữ của hồ sơ (mã nguồn không phải văn bản của đề tài).
RE_TEP_CHU = re.compile(r"^exports/[^/]+/.+\.(?:md|json|jsonl|csv|txt|html)$", re.I)
#: Tệp bản ghi y văn, và các trường mang chữ của bài báo trong đó. Ở tệp khác, cùng tên trường là chữ của đề tài
#: (tên đề tài ở `study_meta`, tiêu đề mục ở hợp đồng SAP).
RE_TEP_BAI = re.compile(
    r"/(?:G0_pubmed_raw|A12_\w+_RECEIPT|SO_DINH_DANH_TLTK|BAN_GHI_NGUON_G0|TOM_TAT_NGUON_G0)[^/]*\.json$")
RE_TRUONG_BAI = re.compile(r'^\s*"(?:tieu_de|title|abstract|tac_gia|authors?|journal|tap_chi|trich)\w*"\s*:')
#: Một mục tài liệu tham khảo: họ tên viết hoa, chữ tắt tên, rồi năm hoặc DOI. Câu của đề tài có trích dẫn ở giữa câu
#: thì vẫn là câu của đề tài.
RE_TLTK = re.compile(
    r"^\W*(?:\d{1,3}\W+)?((?:[^\W\d_][\w'’.-]*\s+){1,4})[A-Z]{1,3}[,.].{0,600}?(?:(?:19|20)\d\d|10\.\d{4,}/)")
TRO_TU_HO = {"de", "van", "der", "den", "von", "la", "le", "di", "da", "el", "al", "bin", "ter", "dos", "du"}
RE_HANG_KE = re.compile(r"^\s*\|[\s:|-]+$")
RE_MUC_TLTK = re.compile(r"^#{1,6}\s.*TÀI LIỆU THAM KHẢO", re.I)
#: Lời bác sĩ dặn hệ, chép vào hồ sơ làm căn cứ: «…» đứng ngay sau tên vai, hoặc trường `loi_…`.
RE_LOI_BAC_SI = re.compile(r"(?:bác sĩ|chủ nhiệm|\bPI\b)[^«»]{0,60}«[^»]*(?:»|$)", re.I)
RE_TRUONG_LOI = re.compile(r'^\s*"loi_\w+"\s*:')
_ma: Dict[str, int] = {}


class ThamChieu(NamedTuple):
    cau: Dict[str, Set[int]]  # mã đề tài → băm mọi chuỗi DAI từ
    bai: Set[int]             # băm mọi chuỗi MANH từ của chữ bài báo được trích


class Doan(NamedTuple):
    tep: str
    dau: int
    cuoi: int
    so_tu: int
    de_tai: str
    van: Tuple[bool, ...]
    manh: Tuple[int, ...]


def ma_tu(t: str) -> int:
    v = _ma.get(t)
    if v is None:
        b = hashlib.blake2b(t.encode("utf-8", "surrogatepass"), digest_size=8).digest()
        v = _ma[t] = int.from_bytes(b, "big") % _MOD
    return v


def chuan(chu: str) -> str:
    if "\\" in chu:
        chu = RE_THOAT.sub("  ", RE_U.sub(lambda m: chr(int(m.group(1), 16)), chu))
    return chu if chu.isascii() else unicodedata.normalize("NFC", chu)


def tu_cua(chu: str) -> List[int]:
    return [ma_tu(t) for t in (m.strip("_").lower() for m in RE_TU.findall(chuan(chu))) if t]


def bam(ma: Sequence[int], k: int) -> List[int]:
    """Băm mọi chuỗi k từ liên tiếp; phần tử i là chuỗi bắt đầu ở từ i."""
    if len(ma) < k:
        return []
    mu, h = pow(_CO_SO, k - 1, _MOD), 0
    for x in ma[:k]:
        h = (h * _CO_SO + x) % _MOD
    ra = [h]
    for cu, moi in zip(ma, ma[k:]):
        h = ((h - cu * mu) * _CO_SO + moi) % _MOD
        ra.append(h)
    return ra


# ───────────────────────── đọc tệp ─────────────────────────
def chu_goi(b: bytes) -> str:
    """Chữ trong tệp Word, Excel, PowerPoint; tệp hỏng ⇒ chuỗi rỗng."""
    try:
        with zipfile.ZipFile(io.BytesIO(b)) as z:
            cac = [z.read(n).decode("utf-8", "replace") for n in sorted(z.namelist()) if re.fullmatch(
                r"word/(?:document|(?:foot|end)notes|header\d*|footer\d*|comments)\.xml|xl/sharedStrings\.xml"
                r"|ppt/(?:slides|notesSlides)/\w+\.xml", n)]
    except (zipfile.BadZipFile, OSError, RuntimeError, EOFError):
        return ""
    chu = "\n".join(re.sub(r"</w:p>|</w:tc>|</a:p>|</si>", "\n", x) for x in cac)
    return html.unescape(re.sub(r"<[^>]+>", "", chu))


def chu_cua(ten: str, b: bytes) -> str:
    """Chữ của một tệp; chuỗi rỗng khi là tệp nhị phân không đọc được chữ."""
    if ten.lower().endswith((".docx", ".xlsx", ".pptx")):
        return chu_goi(b)
    return "" if b"\0" in b[:8000] else b.decode("utf-8", "replace")


def tach(chu: str) -> Tuple[List[int], List[int], List[bool]]:
    """(mã từ, dòng của từng từ, từ có nằm trong mạch văn không). Trong mạch văn = chữ đứng cạnh một chữ khác, giữa hai
    chữ chỉ có dấu cách và dấu câu: tên biến trong mảng JSON, công thức và số không phải câu."""
    ma: List[int] = []
    dong: List[int] = []
    van: List[bool] = []
    for i, d in enumerate(chu.split("\n"), 1):
        d = chuan(d)
        cuoi, chu_truoc, dau = 0, False, len(ma)
        for m in RE_TU.finditer(d):
            t = m.group().strip("_").lower()
            if not t:
                continue
            la_chu = t.isalpha()
            lien = la_chu and chu_truoc and len(ma) > dau and not RE_NGAT.search(d, cuoi, m.start())
            if lien:
                van[-1] = True
            ma.append(ma_tu(t))
            dong.append(i)
            van.append(lien)
            cuoi, chu_truoc = m.end(), la_chu
    return ma, dong, van


def doc_blob(kho_git: Sequence[str], ma_blob: Sequence[str]) -> Iterator[Tuple[str, bytes]]:
    """Đọc nhiều blob bằng một tiến trình `git cat-file --batch`."""
    if not ma_blob:
        return
    ra = io.BytesIO(HSR._git(*kho_git, "cat-file", "--batch", dua_vao=("\n".join(ma_blob) + "\n").encode()))
    for m in ma_blob:
        dau = ra.readline().split()
        if len(dau) != 3:
            raise HSR.Loi(f"git cat-file không đọc được blob {m[:8]}")
        yield m, ra.read(int(dau[2]))
        ra.read(1)


# ───────────────────────── bản băm lưu cạnh kho riêng ─────────────────────────
def _ban() -> str:
    """Đổi một chữ trong tệp này là bản băm cũ hết hiệu lực; đổi phiên bản Python cũng vậy (cách tách mã nguồn khác)."""
    return hashlib.blake2b(Path(__file__).read_bytes() + repr(sys.version_info[:2]).encode(), digest_size=8).hexdigest()


def _doc_dem(tep: Path) -> Tuple[dict, array]:
    a = array("Q")
    try:
        so = json.loads(tep.with_suffix(".json").read_text(encoding="utf-8"))
        b = tep.with_suffix(".bin").read_bytes()
        if so.get("ban") == _ban() and hashlib.blake2b(b, digest_size=8).hexdigest() == so.get("bam"):
            a.frombytes(b)
            return so, a
    except (OSError, ValueError):
        pass
    return {}, array("Q")


def _ghi_dem(tep: Path, so: dict, a: array) -> None:
    """Ghi qua tệp tạm rồi đổi tên. Hai hook chạy cùng lúc thì bản sau thắng; sổ và dữ liệu lệch nhau thì tính lại."""
    tep.parent.mkdir(parents=True, exist_ok=True)
    b = a.tobytes()
    so = {**so, "ban": _ban(), "bam": hashlib.blake2b(b, digest_size=8).hexdigest()}
    for duoi, noi in ((".bin", b), (".json", json.dumps(so).encode())):
        tam = tep.with_name(f"{tep.stem}.{os.getpid()}{duoi}.tam")
        tam.write_bytes(noi)
        os.replace(tam, tep.with_suffix(duoi))


def _chia(ham: Callable, viec: Sequence, khoi: Optional[Callable] = None, ts: tuple = ()) -> List:
    """Chạy song song khi đủ việc, tuần tự khi ít; kết quả như nhau."""
    n = min(6, os.cpu_count() or 1, len(viec))
    if n < 2:
        if khoi:
            khoi(*ts)
        return [ham(x) for x in viec]
    with Pool(n, initializer=khoi, initargs=ts) as p:
        return p.map(ham, viec, chunksize=1)


def _phan(ds: Sequence, n: int) -> List[Sequence]:
    return [ds[i:i + n] for i in range(0, len(ds), n)]


# ───────────────────────── chữ của hồ sơ ─────────────────────────
def la_tltk(d: str) -> bool:
    m = RE_TLTK.search(d)
    return bool(m) and all(w[0].isupper() or w in TRO_TU_HO for w in m.group(1).split())


def dong_ho_so(ten: str, chu: str) -> Iterator[Tuple[str, str]]:
    """Từng mảnh chữ của một tệp hồ sơ kèm loại: "cau" chữ của đề tài · "bai" chữ của bài báo được trích · "cat" tiêu đề
    mục, dòng mục lục, hàng tiêu đề bảng (khung chung của mọi đề cương), lời bác sĩ. Chữ hai bên một mảnh không phải
    "cau" không nối thành một chuỗi."""
    cac, ban_ghi = chu.split("\n"), bool(RE_TEP_BAI.search(ten))
    tieu_de = {d.lstrip("# ").strip() for d in cac if d.startswith("#")}
    trong_tltk = False
    for d, sau in zip(cac, [*cac[1:], ""]):
        if d.startswith("#"):
            trong_tltk = bool(RE_MUC_TLTK.match(d))
            yield "cat", d
        elif trong_tltk or (ban_ghi and RE_TRUONG_BAI.match(d)) or la_tltk(d):
            yield "bai", d
        elif RE_HANG_KE.match(sau) or RE_TRUONG_LOI.match(d) or d.strip().lstrip("-*• ").rstrip() in tieu_de - {""}:
            yield "cat", d
        else:
            for i, x in enumerate(RE_LOI_BAC_SI.split(d)):
                if i:
                    yield "cat", ""
                yield "cau", x


def bam_ho_so(cac: Iterable[Tuple[str, str]]) -> Tuple[Set[int], Set[int]]:
    """(chuỗi DAI từ của đề tài, chuỗi MANH từ của bài báo) trong các tệp (tên, chữ). Các phiên bản của một tệp giống
    nhau gần hết nên cụm dòng đã gặp thì bỏ qua."""
    cau: Set[int] = set()
    bai: Set[int] = set()
    da: Set[tuple] = set()
    da_bai: Set[str] = set()
    tu: Dict[str, List[int]] = {}
    for ten, chu in cac:
        khuc: List[List[List[int]]] = [[]]
        for loai, d in dong_ho_so(ten, chu):
            if loai == "bai" and d not in da_bai:
                da_bai.add(d)
                bai.update(bam(tu_cua(d), MANH))
            if loai != "cau":
                khuc.append([])
            else:
                t = tu.get(d)
                if t is None:
                    t = tu[d] = tu_cua(d)
                if t:
                    khuc[-1].append(t)
        for ds in khuc:
            for i in range(len(ds)):
                j, dai = i + 1, 0
                while j < len(ds) and dai < DAI - 1:
                    dai += len(ds[j])
                    j += 1
                khoa = tuple(id(x) for x in ds[i:j])
                if khoa not in da:
                    da.add(khoa)
                    cau.update(bam([*ds[i], *[x for y in ds[i + 1:j] for x in y][:DAI - 1]], DAI))
    return cau, bai


def _de_tai(ten: str) -> str:
    return ten.split("/")[1]


def _goi(tc: ThamChieu) -> Tuple[dict, array]:
    a = array("Q")
    for dt in sorted(tc.cau):
        a.extend(tc.cau[dt])
    a.extend(tc.bai)
    return {"cau": {dt: len(tc.cau[dt]) for dt in sorted(tc.cau)}}, a


def _mo(so: dict, a: array) -> ThamChieu:
    i, cau = 0, {}
    for dt, n in so.get("cau", {}).items():
        cau[dt] = set(a[i:i + n])
        i += n
    return ThamChieu(cau, set(a[i:]))


def _gop(cac: Iterable[ThamChieu]) -> ThamChieu:
    ra = ThamChieu({}, set())
    for t in cac:
        for dt, s in t.cau.items():
            ra.cau.setdefault(dt, set()).update(s)
        ra.bai.update(t.bai)
    return ra


def _theo_de_tai(cac: Iterable[Tuple[str, str]]) -> ThamChieu:
    """Băm từng đề tài riêng để báo được đoạn chép là của đề tài nào."""
    theo: Dict[str, List[Tuple[str, str]]] = {}
    for ten, chu in cac:
        theo.setdefault(_de_tai(ten), []).append((ten, chu))
    kq = {dt: bam_ho_so(ds) for dt, ds in theo.items()}
    return ThamChieu({dt: c for dt, (c, _) in kq.items()}, set().union(*(b for _, b in kq.values())))


def _viec_lich_su(x: Tuple[str, List[Tuple[str, str]]]) -> ThamChieu:
    k, ds = x
    ten = dict(ds)
    return _theo_de_tai((ten[m], chu_cua(ten[m], b)) for m, b in doc_blob(("--git-dir", k), list(ten)))


def _lich_su(k: Path) -> ThamChieu:
    """Mọi phiên bản hồ sơ ở mọi nhánh của kho riêng (bản chính, bản nháp); lần sau chỉ đọc phần commit mới."""
    git, tep = ("--git-dir", str(k)), k / "kiem-chep" / "lich-su"
    dau = sorted(set(HSR._git(*git, "for-each-ref", "--format=%(objectname)", "refs/heads", "refs/remotes")
                     .decode().split()))
    if not dau:
        raise HSR.Loi("kho riêng chưa có nhánh nào")
    so, a = _doc_dem(tep)
    if so.get("dau") == dau:
        return _mo(so, a)
    if so:
        try:  # chỉ đọc nối tiếp khi mọi commit đã băm còn thuộc một nhánh; không thì băm lại từ đầu
            if HSR._git(*git, "rev-list", "--max-count=1", *so["dau"], "--not", *dau).strip():
                so = {}
        except HSR.Loi:
            so = {}
    ten: Dict[str, str] = {}
    for d in HSR._git(*git, "rev-list", "--objects", *dau, *(["--not", *so["dau"]] if so else [])).decode(
            "utf-8", "replace").splitlines():
        m, _, p = d.partition(" ")
        if RE_TEP_CHU.search(p):
            ten.setdefault(m, p)
    ds = sorted(ten.items(), key=lambda x: x[1])  # các phiên bản của một tệp đứng cạnh nhau
    viec = [(str(k), x) for x in _phan(ds, max(40, len(ds) // 12 + 1))]
    tc = _gop([*([_mo(so, a)] if so else []), *_chia(_viec_lich_su, viec)])
    so_moi, a = _goi(tc)
    _ghi_dem(tep, {**so_moi, "dau": dau}, a)
    return tc


def cay_ho_so(k: Path) -> Optional[Path]:
    """Cây chính có hồ sơ trên đĩa: `ebm.cayChinh` của chính kho riêng, không có thì của repo này (chỉ kho mặc định)."""
    for noi in (("--git-dir", str(k)), *((("-C", str(BASE)),) if k == HSR.KHO_MAC_DINH else ())):
        try:
            p = Path(HSR._git(*noi, "config", "--get", "ebm.cayChinh").decode("utf-8", "replace").strip()).expanduser()
        except HSR.Loi:
            continue
        if (p / "exports").is_dir():
            return p
    return None


def _tren_dia(k: Path) -> ThamChieu:
    """Tệp hồ sơ trên đĩa mà kho riêng chưa có: tệp đã đổi, và tệp mới thuộc loại `ho_so_rieng.py chup` nhận."""
    cay = cay_ho_so(k)
    if cay is None:
        print("⚪ không thấy cây chính có hồ sơ: chỉ so với các phiên bản đã vào kho riêng")
        return ThamChieu({}, set())
    da_co, ten = HSR.tep_kho(k), set(HSR.so_dia(k, cay)["doi"])
    thu_muc = {os.path.dirname(p) for p in da_co}
    for d in thu_muc:
        if (cay / d).is_dir():
            ten.update(p for p in (f"{d}/{x}" for x in os.listdir(cay / d))
                       if p not in da_co and HSR._duong_hop_le(p, thu_muc) is None)
    noi = {p: (cay / p).read_bytes() for p in sorted(ten) if RE_TEP_CHU.search(p) and (cay / p).is_file()}
    khoa = hashlib.blake2b(b"".join(hashlib.blake2b(p.encode() + b).digest() for p, b in noi.items())).hexdigest()
    luu = k / "kiem-chep" / "tren-dia"
    so, a = _doc_dem(luu)
    if so.get("khoa") == khoa:
        return _mo(so, a)
    tc = _theo_de_tai((p, chu_cua(p, b)) for p, b in noi.items())
    so, a = _goi(tc)
    _ghi_dem(luu, {**so, "khoa": khoa}, a)
    return tc


# ───────────────────────── chữ mẫu của hệ ─────────────────────────
def chu_mau_py(chu: str) -> str:
    """Chữ mà một tệp Python có thể in ra: mã nguồn bỏ chú thích và docstring, rồi mọi chuỗi theo thứ tự (chuỗi ngắt
    dòng được nối liền). Chú thích và docstring không phải chữ mẫu: bộ sinh không in chúng."""
    try:
        cay = ast.parse(chu)
    except (SyntaxError, ValueError, RecursionError):
        return ""
    dong = chu.encode("utf-8").split(b"\n")
    bo = {id(n.value) for n in ast.walk(cay)
          if isinstance(n, ast.Expr) and isinstance(n.value, (ast.Constant, ast.JoinedStr))}
    xoa: List[Tuple[int, int, int, int]] = []
    ra: List[Tuple[int, int, str]] = []
    cho: List[ast.AST] = [cay]
    while cho:
        n = cho.pop()
        if id(n) in bo:
            xoa.append((n.lineno, n.col_offset, n.end_lineno, n.end_col_offset))  # type: ignore[attr-defined]
        elif isinstance(n, ast.Constant):
            if isinstance(n.value, str):
                ra.append((n.lineno, n.col_offset, n.value))
        else:
            cho.extend(ast.iter_child_nodes(n))
    try:
        for t in tokenize.tokenize(io.BytesIO(chu.encode("utf-8")).readline):
            if t.type == tokenize.COMMENT:
                b = len(t.line[:t.start[1]].encode("utf-8"))
                xoa.append((t.start[0], b, t.end[0], b + len(t.string.encode("utf-8"))))
    except (tokenize.TokenError, SyntaxError):
        return ""
    for d1, c1, d2, c2 in sorted(xoa, reverse=True):
        duoi = dong[d2 - 1][c2:]
        dong[d1 - 1:d2] = [dong[d1 - 1][:c1] + b" " + duoi] + [b""] * (d2 - d1)
    return b"\n".join(dong).decode("utf-8", "replace") + "\n" + "\n".join(x for _, _, x in sorted(ra))


def bam_mau(ten: str, b: bytes) -> array:
    chu = chu_cua(ten, b)
    return array("Q", sorted(set(bam(tu_cua(chu_mau_py(chu) if ten.endswith(".py") else chu), MANH))))


def _viec_mau(x: Tuple[str, List[Tuple[str, str]]]) -> List[Tuple[str, bytes]]:
    noi, ds = x
    ten = dict(ds)
    return [(m, bam_mau(ten[m], b).tobytes()) for m, b in doc_blob(("-C", noi), list(ten))]


def _co(noi: Path, tham_chieu: str) -> bool:
    try:
        HSR._git("-C", str(noi), "rev-parse", "-q", "--verify", f"{tham_chieu}^{{commit}}")
        return True
    except HSR.Loi:
        return False


def trong_chu_mau(k: Path, manh: Set[int], cac_repo: Iterable[Path]) -> Set[int]:
    """Phần của `manh` có trong chữ mẫu ở HEAD (và nhánh đang gộp vào) của các repo."""
    can: Dict[str, Tuple[str, str]] = {}
    for noi in dict.fromkeys(cac_repo):
        for nhanh in ("HEAD", "MERGE_HEAD"):
            if not _co(noi, nhanh):
                continue
            for x in HSR._z(HSR._git("-C", str(noi), "ls-tree", "-r", "-z", nhanh, "--", *VUNG_MAU)):
                dau, _, ten = x.partition("\t")
                loai, blob = dau.split()[1:3]
                if loai == "blob" and not Path(ten).name.startswith("test_"):
                    can.setdefault(blob, (str(noi), ten))
    luu = k / "kiem-chep" / "chu-mau"
    so, a = _doc_dem(luu)
    co, i = {}, 0
    for blob, n in so.get("blob", {}).items():
        co[blob] = a[i:i + n]
        i += n
    thieu: Dict[str, List[Tuple[str, str]]] = {}
    for blob, (noi, ten) in can.items():
        if blob not in co:
            thieu.setdefault(noi, []).append((blob, ten))
    if thieu:
        for ds in _chia(_viec_mau, [(noi, x) for noi, ds in thieu.items() for x in _phan(ds, 60)]):
            for blob, b in ds:
                co[blob] = array("Q")
                co[blob].frombytes(b)
        if len(co) > 4 * len(can):
            co = {m: x for m, x in co.items() if m in can}
        a = array("Q")
        for x in co.values():
            a.extend(x)
        _ghi_dem(luu, {"blob": {m: len(x) for m, x in co.items()}}, a)
    ra: Set[int] = set()
    for blob in can:
        ra.update(manh.intersection(co[blob]))
    return ra


# ───────────────────────── quét kho công khai ─────────────────────────
def tim(ten: str, chu: str, tc: ThamChieu, dong_them: Optional[Set[int]] = None) -> List[Doan]:
    """Mọi đoạn ≥ DAI từ của `chu` trùng hồ sơ; có `dong_them` thì chỉ đoạn chạm một dòng vừa thêm."""
    nhanh = bam(tu_cua(chu), DAI)
    trung = {dt: x for dt, s in tc.cau.items() for x in [s.intersection(nhanh)] if x}
    if not trung:
        return []
    ma, dong, van = tach(chu)
    h = bam(ma, DAI)
    tr = [any(x in s for s in trung.values()) for x in h]
    ra, i = [], 0
    while i < len(tr):
        if not tr[i]:
            i += 1
            continue
        j = i
        while j + 1 < len(tr) and tr[j + 1]:
            j += 1
        cuoi = j + DAI
        if dong_them is None or not dong_them.isdisjoint(dong[i:cuoi]):
            ra.append(Doan(ten, dong[i], dong[cuoi - 1], cuoi - i,
                           "+".join(sorted(dt for dt, s in trung.items() if any(x in s for x in h[i:j + 1]))),
                           tuple(van[i:cuoi]), tuple(bam(ma[i:cuoi], MANH))))
        i = j + 1
    return ra


def so_tu_rieng(d: Doan, chung: Set[int]) -> int:
    """Số từ trong mạch văn không nằm trong chuỗi MANH từ nào của `chung`."""
    phu = [False] * d.so_tu
    for i, x in enumerate(d.manh):
        if x in chung:
            phu[i:i + MANH] = [True] * MANH
    return sum(v and not p for v, p in zip(d.van, phu))


_TC: Optional[ThamChieu] = None


def _nap(k: str) -> None:
    global _TC
    goc = Path(k) / "kiem-chep"
    _TC = _gop(_mo(*_doc_dem(goc / x)) for x in ("lich-su", "tren-dia"))


def _viec_quet(x: Tuple[str, List[Tuple[str, str]]]) -> List[Doan]:
    noi, ds = x
    assert _TC is not None
    noi_dung = dict(doc_blob(("-C", noi), sorted({m for m, _ in ds})))
    return [d for m, ten in ds for d in tim(ten, chu_cua(ten, noi_dung[m]), _TC)]


def _tep_theo_doi(repo: Path, env: Dict[str, str]) -> List[Tuple[str, str]]:
    ra = []
    for x in HSR._z(HSR._git("ls-files", "-s", "-z", env=env, cwd=repo)):
        dau, _, ten = x.partition("\t")
        che_do, blob, _tang = dau.split()
        if che_do != "160000":
            ra.append((blob, ten))
    return ra


RE_KHUC = re.compile(rb"^@@ -\S+ \+(\d+)(?:,(\d+))? @@")


def _tep_dang_commit(repo: Path, env: Dict[str, str]) -> List[Tuple[str, str, Set[int]]]:
    """(blob, tên, các dòng thêm) của phần đang chờ commit. Hỏi git bằng đúng biến môi trường của hook: `git commit -a`
    và `git commit <tệp>` dùng một chỉ mục tạm (`GIT_INDEX_FILE`)."""
    lenh = ("diff", "--cached", "--no-renames", "--no-ext-diff", "--no-textconv", "--diff-filter=AMT")
    goi = HSR._z(HSR._git(*lenh, "--raw", "-z", "--abbrev=64", env=env, cwd=repo))
    ra = []
    for dau, ten in zip(goi[::2], goi[1::2]):
        che_do, blob = dau.split()[1], dau.split()[3]
        if che_do == "160000":
            continue
        them: Set[int] = set()
        doi = HSR._git(*lenh, "-U0", "--text", "--no-color", "--", f":(top,literal){ten}", env=env, cwd=repo)
        for d in doi.split(b"\n"):
            m = RE_KHUC.match(d)
            if m:
                them.update(range(int(m.group(1)), int(m.group(1)) + int(m.group(2) or 1)))
        ra.append((blob, ten, them))
    return ra


def quet(k: Path, repo: Path, tat_ca: bool) -> List[Tuple[Doan, int]]:
    """Các đoạn chép kèm số từ riêng của hồ sơ."""
    env = dict(os.environ)
    tep = _tep_theo_doi(repo, env) if tat_ca else _tep_dang_commit(repo, env)
    if not tep:
        return []
    cac = [_lich_su(k), _tren_dia(k)]
    if not any(t.cau for t in cac):
        raise HSR.Loi("kho riêng không có tệp hồ sơ nào đọc được chữ")
    if tat_ca:
        doan = [d for ds in _chia(_viec_quet, [(str(repo), x) for x in _phan(tep, 150)], _nap, (str(k),)) for d in ds]
        bai = set().union(*(t.bai for t in cac))
    else:
        tc = _gop(cac)
        noi = dict(doc_blob(("-C", str(repo)), sorted({m for m, _, _ in tep})))
        doan = [d for m, ten, them in tep for d in tim(ten, chu_cua(ten, noi[m]), tc, None if ten.lower().endswith(
            (".docx", ".xlsx", ".pptx")) else them)]
        bai = tc.bai
    doan = [d for d in doan if so_tu_rieng(d, bai) >= RIENG]
    if not doan:
        return []
    chung = bai | trong_chu_mau(k, {x for d in doan for x in d.manh}, (repo, BASE))
    return sorted((d, n) for d in doan for n in [so_tu_rieng(d, chung)] if n >= RIENG)


def chua_do(ly_do: str) -> int:
    """Không đo được thì nói rõ là chưa đo; trên GitHub Actions hiện thành cảnh báo của lượt chạy."""
    dau = "::warning title=Chép hồ sơ đề tài thật::" if os.environ.get("GITHUB_ACTIONS") else ""
    print(f"{dau}⚪ CHƯA ĐO ĐƯỢC chép hồ sơ đề tài thật: {ly_do}. Không phải đạt; phép đo chạy ở hook trước commit của "
          "máy có kho riêng.")
    return 2


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Kho công khai không chép nguyên văn hồ sơ đề tài thật")
    che_do = ap.add_mutually_exclusive_group(required=True)
    che_do.add_argument("--staged", action="store_true", help="chỉ dòng thêm đang chờ commit")
    che_do.add_argument("--tat-ca", action="store_true", help="mọi tệp đang theo dõi")
    ap.add_argument("--repo", type=Path, default=BASE, help="kho công khai cần quét (mặc định repo này)")
    a = ap.parse_args(argv)
    k, repo = HSR.kho(), a.repo.expanduser().resolve()
    if k is None:
        return chua_do("máy này không có kho riêng")
    try:
        kq = quet(k, repo, a.tat_ca)
    except (HSR.Loi, OSError) as exc:
        return chua_do(str(exc))
    if not kq:
        print(f"🟢 {'mọi tệp ở chỉ mục' if a.tat_ca else 'phần đang commit'}: không có đoạn nào chép hồ sơ đề tài thật")
        return 0
    print(f"🔴 {len(kq)} đoạn chép hồ sơ đề tài thật vào kho CÔNG KHAI:")
    for d, n in kq[:TOI_DA_IN]:
        dong = f"{d.dau}–{d.cuoi}" if d.cuoi != d.dau else str(d.dau)
        print(f"      {d.tep}:{dong} · {d.so_tu} từ trùng, {n} từ riêng · {d.de_tai}")
    if len(kq) > TOI_DA_IN:
        print(f"      … (+{len(kq) - TOI_DA_IN})")
    print("      viết lại bằng câu tự đặt giữ đúng cấu trúc; gói trình bác sĩ ở kho gốc thì lưu vào kho riêng bằng\n"
          "      ho_so_rieng.py chup-goi, nêu đích danh ở .gitignore, rồi git rm --cached -- <tệp>")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
