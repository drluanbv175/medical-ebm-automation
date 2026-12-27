#!/usr/bin/env python3
"""Bộ kiểm TUÂN THỦ CHUẨN TRÌNH BÀY của hệ nghiên cứu y khoa (06/12/2026).

Bác sĩ 06/12/2026: «…hãy kiểm tra toàn bộ vấn đề trình bày của cả hệ thống, đảm bảo đã được xây dựng đúng chuẩn chứ
không thể đi tìm và sửa từng vấn đề nhỏ nhặt được». Chuẩn chỉ bền khi (a) MỌI tệp ra đi qua MỘT cửa ra và (b) có phép
đo trên tệp thật chứ không trên trí nhớ. Bộ kiểm này đo cả hai, KHÔNG dùng danh sách tay (danh sách tay là chỗ sót —
`BO_SINH_DOCX` cũ chỉ liệt kê 11 bộ sinh trong khi đo AST ngày 06/12 thấy 19 điểm lưu Word đi vòng).

① PHỦ MÃ — tự dò bằng AST trên `tools/`, `scripts/`, `app/`:
   · mọi lệnh lưu bản trình chiếu python-pptx phải có `ap_chuan_chu_vn_pptx` trước nó (cùng quy tắc);
   · mọi lệnh lưu tài liệu python-docx (`<tài liệu>.save(...)`) phải có lệnh cửa ra (`ap_dinh_dang_tai_lieu`,
     `lam_sach_tai_lieu`, `chuan_hoa_docx`) TRƯỚC nó trong cùng hàm — trực tiếp, hoặc qua hàm trợ giúp cùng mô-đun có
     gọi cửa ra;
   · lưu hình (`savefig`) chỉ được nằm trong `bieu_do_chung.py` (cửa ra hình: phông có chân, dấu phẩy thập phân,
     300 dpi, siêu dữ liệu tối thiểu); mọi bộ vẽ khác gọi `bieu_do_chung.luu`;
   · khuôn script dạng CHUỖI (vd `run_g6_auto._RUN_CLI_TEMPLATE` — script độc lập ghi vào exports/) được dựng lại rồi
     soi như mã thường; khuôn R có `ggsave(`/`png(` chưa chú thích ⇒ vi phạm (phía R chưa có cửa ra hình chung);
   · tệp .md NGƯỜI ĐỌC (06/12/2026): AST không phân biệt được `write_text` ghi .md người đọc với ghi JSON/nhật ký, nên
     đây là chỗ DUY NHẤT dùng sổ đăng ký (`BO_GHI_MD_NGUOI_DOC`): mỗi hàm đã đăng ký phải ghi qua `luu_md`, không còn
     `write_text` chữ thô. Lưới đỡ cho bộ sinh chưa đăng ký là ② — tệp .md lớp nộp ra sai chuẩn thì ② đỏ.
② ĐO TÀI LIỆU của đề tài (`exports/<mã>/`), theo LỚP tài liệu:
   · `mau_chinh_thuc` (hồ sơ Hội đồng Đạo đức, đề tài cơ sở theo mẫu BVQY175): K11 trừ luật chữ in hoa (chữ hoa là
     lời văn của mẫu, cửa ra giữ nguyên) + K8 + K22;
   · `nop` (đề cương nộp, hồ sơ nộp, bản thảo, phiếu thu thập, SOP…): K11 + K8 + K22;
   · `lam_viec` (artifact cổng G<n>_A<m>): K11 + K22 trên bản WORD (bản người đọc). Bản .md cùng tên là bản MÁY
     ĐỌC và là nội dung khoá P-13 (bộ chấm đọc ký hiệu «0.50», ngày ISO trong đó) ⇒ không đo, không sửa; thiếu bản
     Word ⇒ không đo được;
   · `van_hanh` (tệp Word khác của đề tài): K11; tệp .md vận hành (danh mục máy, nhật ký) không đo;
   · `noi_bo` (tệp soạn cho chủ nhiệm, tự khai ở đầu tệp là không nộp): K11 + K22, không K8 — nó được phép nói tới máy
   soạn, tên tệp, «Cần bác sĩ kiểm chứng» (27/12/2026: gói câu hỏi bảo vệ của hai đề tài chiếm 376 trong 962 lỗi, toàn
   bộ là K8 báo nhầm);
   · `luu_tru` (bản sao lưu, bản lưu bất biến P-13, hội đồng tư vấn): KHÔNG đo — không được sửa.
   Word được trích THEO CẤU TRÚC: đề mục theo kiểu đoạn ⇒ «#», chữ số chỉ số trên ⇒ «²», đề mục tài liệu tham khảo theo
   chữ, hàng tiêu đề bảng có dòng phân cách (để luật cột nguyên văn/định danh nhận đúng), ô nhiều đoạn ⇒ dòng con cùng
   số cột (khối ký, ô danh sách không bị dồn thành một câu giả).

CLI:
    python3 tools/kiem_trinh_bay_nghien_cuu.py                 # ① phủ mã
    python3 tools/kiem_trinh_bay_nghien_cuu.py --study <mã>    # ① + ② cho một đề tài
    python3 tools/kiem_trinh_bay_nghien_cuu.py --tat-ca        # ① + ② cho mọi đề tài trong exports/
    thêm --json để in JSON. Mã thoát: 0 đạt · 1 có vi phạm · 2 không đo được (thiếu python-docx, không có đề tài…).
"""
from __future__ import annotations

import argparse
import ast
import json
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Set, Tuple

for _luong in (sys.stdout, sys.stderr):  # Windows: ép UTF-8 cho stdout (luật §0.9)
    try:
        _luong.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

TOOLS = Path(__file__).resolve().parent
BASE = TOOLS.parent
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

# ─────────────────────────────── ① PHỦ MÃ ───────────────────────────────
CUA_RA_DOCX = frozenset({"ap_dinh_dang_tai_lieu", "lam_sach_tai_lieu", "chuan_hoa_docx"})
CUA_RA_PPTX = frozenset({"ap_chuan_chu_vn_pptx"})
CUA_RA_MD = frozenset({"luu_md"})
#: bộ sinh tệp .md NGƯỜI ĐỌC (lớp nộp, mẫu chính thức, danh mục hồ sơ) — (tệp, hàm ghi): hàm phải ghi qua cửa ra
#: `chuan_trinh_bay.luu_md` và không còn `write_text` chữ thô. Bộ sinh mới ⇒ thêm vào đây; tệp .md lớp nộp do bộ sinh
#: chưa đăng ký vẫn bị ② ĐO TÀI LIỆU bắt ở đầu ra. Artifact G<n>_A<m>.md là bản máy đọc — không thuộc diện này.
BO_GHI_MD_NGUOI_DOC = (("tools/goi_bao_ve_hoi_dong.py", "main"), ("tools/ho_so_hdd_bvqy175.py", "sinh_danh_muc"),
                       ("tools/ho_so_dtcs_bvqy175.py", "sinh_danh_muc"),
                       ("tools/sinh_de_cuong_nop_hoi_dong.py", "sinh"))
#: thuộc tính chỉ bản trình chiếu python-pptx có — nhận diện biến giữ tệp .pptx
THUOC_TINH_PPTX = frozenset({"slides", "slide_layouts", "slide_width", "slide_height"})
TEP_CUA_RA_HINH = "bieu_do_chung.py"
#: thuộc tính chỉ tài liệu python-docx có (openpyxl/pptx/matplotlib không có) — nhận diện biến giữ tài liệu Word
THUOC_TINH_DOCX = frozenset({"add_paragraph", "add_heading", "add_table", "add_picture", "add_page_break",
                             "paragraphs", "tables", "sections", "inline_shapes", "core_properties"})
#: tên biến quen dùng cho tài liệu Word trong repo — chỉ dùng khi mô-đun có nạp python-docx
TEN_DOCX_QUEN = frozenset({"doc", "tai_lieu", "tl", "document"})
THU_MUC_MA = ("tools", "scripts", "app")
_BO_QUA_MA = ("__pycache__", "/tests/", "/node_modules/", "/.venv/")
_KHUON_DAU_RE = re.compile(r"__[A-Z][A-Z0-9_]*__")


def _ten_goi(c: ast.Call) -> str:
    f = c.func
    return f.attr if isinstance(f, ast.Attribute) else (f.id if isinstance(f, ast.Name) else "")


def _ham(cay: ast.AST) -> List[ast.AST]:
    """Mọi hàm (kể cả lồng, phương thức) + thân mô-đun (phần ngoài định nghĩa hàm/lớp) như một «hàm» giả."""
    ra: List[ast.AST] = [n for n in ast.walk(cay) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
    if isinstance(cay, ast.Module):
        ra.append(cay)
    return ra


def _nut_trong(fn: ast.AST) -> Iterable[ast.AST]:
    """Nút thuộc RIÊNG hàm `fn` (không đi vào hàm/lớp lồng — chúng được xét như hàm riêng)."""
    ngan = [fn]
    while ngan:
        n = ngan.pop()
        for con in ast.iter_child_nodes(n):
            if isinstance(con, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda)):
                continue
            yield con
            ngan.append(con)


def _ham_tao_docx(cay: ast.AST) -> Set[str]:
    """Tên hàm cùng mô-đun TRẢ VỀ tài liệu Word (thân có gọi Document(...)) — vd `_docx_moi()`."""
    ra: Set[str] = set()
    for fn in _ham(cay):
        if isinstance(fn, ast.Module):
            continue
        if any(isinstance(n, ast.Call) and _ten_goi(n) == "Document" for n in _nut_trong(fn)):
            ra.add(fn.name)  # type: ignore[attr-defined]
    return ra


def _cau_noi_cua_ra(cay: ast.AST, cua_ra: frozenset = CUA_RA_DOCX) -> Set[str]:
    """Hàm cùng mô-đun gọi cửa ra — trực tiếp hoặc bắc cầu qua hàm cùng mô-đun khác (bao đóng bắc cầu)."""
    goi: Dict[str, Set[str]] = {}
    for fn in _ham(cay):
        if isinstance(fn, ast.Module):
            continue
        goi.setdefault(fn.name, set()).update(  # type: ignore[attr-defined]
            _ten_goi(n) for n in _nut_trong(fn) if isinstance(n, ast.Call))
    co = {t for t, g in goi.items() if g & cua_ra}
    doi = True
    while doi:
        moi = {t for t, g in goi.items() if t not in co and g & co}
        doi = bool(moi)
        co |= moi
    return co


def _bien_docx(fn: ast.AST, ham_tao: Set[str], co_docx: bool) -> Set[str]:
    ra: Set[str] = set()
    for n in _nut_trong(fn):
        if isinstance(n, ast.Assign) and isinstance(n.value, ast.Call):
            t = _ten_goi(n.value)
            if t == "Document" or t in ham_tao:
                ra |= {x.id for x in n.targets if isinstance(x, ast.Name)}
        elif (isinstance(n, ast.Attribute) and n.attr in THUOC_TINH_DOCX and isinstance(n.value, ast.Name)):
            ra.add(n.value.id)
    if co_docx:
        ra |= {n.func.value.id for n in _nut_trong(fn) if isinstance(n, ast.Call) and _ten_goi(n) == "save"
               and isinstance(n.func, ast.Attribute) and isinstance(n.func.value, ast.Name)
               and n.func.value.id in TEN_DOCX_QUEN}
    return ra


def _bien_pptx(fn: ast.AST) -> Set[str]:
    ra: Set[str] = set()
    for n in _nut_trong(fn):
        if isinstance(n, ast.Assign) and isinstance(n.value, ast.Call) and _ten_goi(n.value) == "Presentation":
            ra |= {x.id for x in n.targets if isinstance(x, ast.Name)}
        elif isinstance(n, ast.Attribute) and n.attr in THUOC_TINH_PPTX and isinstance(n.value, ast.Name):
            ra.add(n.value.id)
    return ra


def soi_ma_nguon(src: str, ten: str, la_cua_ra_hinh: bool = False) -> List[Dict[str, Any]]:
    """Soi MỘT mã nguồn Python: trả mọi điểm lưu Word/hình kèm `ok`. `ten` để ghi vào kết quả."""
    try:
        cay = ast.parse(src)
    except SyntaxError as e:
        return [{"tep": ten, "dong": e.lineno or 0, "loai": "cu_phap", "ham": "", "ok": False,
                 "ly_do": f"không phân tích được mã ({e.msg})"}]
    co_docx = bool(re.search(r"^\s*(?:import docx|from docx\b)", src, re.M)) or "docx.Document" in src
    ham_tao = _ham_tao_docx(cay)
    cau_noi = _cau_noi_cua_ra(cay)
    cau_noi_pptx = _cau_noi_cua_ra(cay, CUA_RA_PPTX)
    ra: List[Dict[str, Any]] = []
    for fn in _ham(cay):
        ten_ham = getattr(fn, "name", "<mô-đun>")
        goi = [n for n in _nut_trong(fn) if isinstance(n, ast.Call)]
        bien = _bien_docx(fn, ham_tao, co_docx)
        bien_pptx = _bien_pptx(fn)
        for c in goi:
            t = _ten_goi(c)
            if (t == "save" and isinstance(c.func, ast.Attribute) and isinstance(c.func.value, ast.Name)
                    and c.func.value.id in bien_pptx):
                truoc = {_ten_goi(x) for x in goi if x.lineno <= c.lineno and x is not c}
                ok = bool(truoc & (CUA_RA_PPTX | cau_noi_pptx))
                ra.append({"tep": ten, "dong": c.lineno, "loai": "pptx", "ham": ten_ham, "ok": ok,
                           "ly_do": "" if ok else "lưu trình chiếu không qua cửa ra ap_chuan_chu_vn_pptx"})
                continue
            if (t == "save" and isinstance(c.func, ast.Attribute) and isinstance(c.func.value, ast.Name)
                    and c.func.value.id in bien):
                truoc = {_ten_goi(x) for x in goi if x.lineno <= c.lineno and x is not c}
                ok = bool(truoc & (CUA_RA_DOCX | cau_noi))
                ra.append({"tep": ten, "dong": c.lineno, "loai": "docx", "ham": ten_ham, "ok": ok,
                           "ly_do": "" if ok else "lưu Word không qua cửa ra (ap_dinh_dang_tai_lieu/"
                                                  "lam_sach_tai_lieu/chuan_hoa_docx) trước lệnh lưu"})
            elif t == "savefig":
                ra.append({"tep": ten, "dong": c.lineno, "loai": "hinh", "ham": ten_ham, "ok": la_cua_ra_hinh,
                           "ly_do": "" if la_cua_ra_hinh else "lưu hình bằng savefig rời — dùng bieu_do_chung.luu"})
    return ra


def soi_ghi_md(src: str, ten: str, ham: str) -> Dict[str, Any]:
    """Soi MỘT hàm ghi .md người đọc: phải gọi cửa ra `luu_md`, và mọi `write_text` còn lại chỉ được ghi JSON
    (`json.dumps(...)`). Không thấy hàm (đổi tên/xoá) ⇒ không đo được ⇒ không coi là đạt."""
    try:
        cay = ast.parse(src)
    except SyntaxError as e:
        return {"tep": ten, "dong": e.lineno or 0, "loai": "md", "ham": ham, "ok": False,
                "ly_do": f"không phân tích được mã ({e.msg})"}
    fn = next((n for n in ast.walk(cay) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name == ham),
              None)
    if fn is None:
        return {"tep": ten, "dong": 0, "loai": "md", "ham": ham, "ok": False,
                "ly_do": "không thấy hàm ghi .md đã đăng ký — sửa BO_GHI_MD_NGUOI_DOC theo tên mới"}
    goi = [n for n in ast.walk(fn) if isinstance(n, ast.Call)]
    tho = [c for c in goi if _ten_goi(c) == "write_text"
           and not (c.args and isinstance(c.args[0], ast.Call) and _ten_goi(c.args[0]) == "dumps")]
    co_cua = any(_ten_goi(c) in CUA_RA_MD for c in goi)
    ok = co_cua and not tho
    ly_do = "" if ok else ("ghi .md bằng write_text chữ thô — dùng chuan_trinh_bay.luu_md" if tho
                           else "hàm ghi .md người đọc không gọi cửa ra chuan_trinh_bay.luu_md")
    return {"tep": ten, "dong": (tho[0].lineno if tho else fn.lineno), "loai": "md", "ham": ham, "ok": ok,
            "ly_do": ly_do}


def _khuon_chuoi(cay: ast.AST) -> Iterable[Tuple[str, int, str]]:
    """(tên hằng, dòng, nội dung) của mọi hằng chuỗi cấp mô-đun có dáng một script (lưu Word/hình, ggsave)."""
    for n in getattr(cay, "body", []):
        if isinstance(n, ast.Assign) and isinstance(n.value, ast.Constant) and isinstance(n.value.value, str):
            s = n.value.value
            if ".save(" in s or "savefig(" in s or "ggsave(" in s or re.search(r"(?<![\w.])png\(", s):
                ten = next((x.id for x in n.targets if isinstance(x, ast.Name)), "?")
                yield ten, n.lineno, s


def soi_khuon(src_khuon: str, ten: str) -> List[Dict[str, Any]]:
    """Soi một KHUÔN script dạng chuỗi: khuôn Python (có dòng import) dựng lại bằng cách thay dấu chỗ `__X__` rồi soi
    như mã thường; khuôn R: `ggsave(`/`png(` ở dòng không chú thích ⇒ vi phạm."""
    ra: List[Dict[str, Any]] = []
    for i, d in enumerate(src_khuon.splitlines(), 1):
        if re.search(r"(?<![\w.])(?:ggsave|png)\(", d) and not d.lstrip().startswith("#"):
            ra.append({"tep": ten, "dong": i, "loai": "hinh_r", "ham": "", "ok": False,
                       "ly_do": "khuôn R lưu hình — phía R chưa có cửa ra hình chung (dùng bieu_do_chung phía Python)"})
    if re.search(r"^\s*(?:import |from \w+ import )", src_khuon, re.M):
        dung = _KHUON_DAU_RE.sub("X", src_khuon)
        try:
            ast.parse(dung)
        except SyntaxError:
            if ".save(" in src_khuon or "savefig(" in src_khuon:
                ra.append({"tep": ten, "dong": 0, "loai": "khuon", "ham": "", "ok": False,
                           "ly_do": "không dựng lại được khuôn Python để soi — không đo được thì không coi là đạt"})
            return ra
        ra += soi_ma_nguon(dung, ten)
    return ra


def do_phu_ma(goc: Path = BASE) -> List[Dict[str, Any]]:
    """① PHỦ MÃ trên toàn repo y khoa: mọi điểm lưu Word/hình kèm `ok`."""
    ra: List[Dict[str, Any]] = []
    for thu_muc in THU_MUC_MA:
        for p in sorted((goc / thu_muc).rglob("*.py")):
            rel = p.relative_to(goc).as_posix()
            if p.name.startswith("test_") or any(b in "/" + rel for b in _BO_QUA_MA):
                continue
            try:
                src = p.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError):
                continue
            if not any(k in src for k in (".save(", "savefig(", "ggsave(", "png(")):
                continue
            ra += soi_ma_nguon(src, rel, la_cua_ra_hinh=p.name == TEP_CUA_RA_HINH)
            try:
                cay = ast.parse(src)
            except SyntaxError:
                continue
            for ten, dong, s in _khuon_chuoi(cay):
                for x in soi_khuon(s, f"{rel}::{ten}"):
                    x["dong_khuon"] = dong
                    ra.append(x)
    for rel, ham in BO_GHI_MD_NGUOI_DOC:
        p = goc / rel
        try:
            src = p.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            ra.append({"tep": rel, "dong": 0, "loai": "md", "ham": ham, "ok": False,
                       "ly_do": "không đọc được bộ sinh .md đã đăng ký"})
            continue
        ra.append(soi_ghi_md(src, rel, ham))
    return ra


# ─────────────────────────────── ② ĐO TÀI LIỆU ───────────────────────────────
#: thư mục/tên tệp của bản LƯU (bất biến, sao lưu, hội đồng tư vấn) — không đo, không được sửa
#: tài liệu soạn cho người trong nhóm, nhận theo tên: README gói nộp, thể lệ tóm tắt, bảng tự kiểm, mục lục dự kiến
NOI_BO = ("README", "THE_LE_", "BANG_KIEM_NOP", "MUC_LUC_DU_KIEN")
#: «SOP_X_QUYET_DINH_20260101.md»: lời chủ nhiệm chép nguyên văn để truy vết ⇒ lưu trữ
_LOI_CHU_NHIEM_RE = re.compile(r"_QUYET_DINH_20\d{6}\.")
LUU_TRU = ("_sao_luu", "_khong-nop", "_tai-lieu-mo-coi", "backup", "luu_tru", "hoi_dong/", "_reskin_backup")
MAU_CHINH_THUC = ("ho_so_hdd/", "ho_so_dtcs/")
#: báo cáo phản biện máy của đề cương (tên có «DE_CUONG_NOP» nhưng KHÔNG phải văn bản nộp) — vận hành
VAN_HANH_TRUOC = ("PHAN_BIEN_",)
NOP = ("HO-SO-NOP-IRB", "tap_chi/", "DE_CUONG_NOP", "PHIEU_THU_THAP", "GOI_BAO_VE", "Bai-bao", "SOP_",
       "du_lieu_his/", "De-cuong_")
LUAT_THEO_LOP = {"mau_chinh_thuc": ("K11-hoa", "K8", "K22"), "nop": ("K11", "K8", "K22"),
                 "lam_viec": ("K11", "K22"), "van_hanh": ("K11",), "noi_bo": ("K11", "K22")}
#: lời tự khai ở đầu tệp: «không nộp Hội đồng», «KHÔNG nộp.», «không phải văn bản nộp», «Tài liệu nội bộ của nhóm tác
#: giả»
_TU_KHAI_NOI_BO_RE = re.compile(
    r"không nộp(?= Hội đồng|[.;,]|\s*$)|không phải (?:là )?(?:văn bản|bản|tài liệu) (?:để )?nộp|"
    r"tài liệu (?:chuẩn bị )?nội bộ", re.IGNORECASE | re.MULTILINE)
SO_DONG_TU_KHAI = 12
#: bản đã có bản thay thế, tự ghi ở dòng đầu («BẢN CŨ — ĐÃ THAY BẰNG DE_CUONG_NOP_…») ⇒ lưu trữ: không đo, không sửa
_TU_KHAI_BAN_CU_RE = re.compile(r"\bbản cũ\W{1,6}đã thay bằng\b", re.IGNORECASE)
_ARTIFACT_RE = re.compile(r"^G\d{1,2}_A\d")
#: bản sao lưu cạnh tệp gốc («G0_A1_….bak-20261120-202126.md», «x.docx.bak», «x.bak.md») — lưu trữ, không đo
#: (06/12/2026: đo thật C1a/BTM tính 3 bản .bak của G0_A1 như tài liệu làm việc, cộng 233 vi phạm không ai đọc).
_BAN_SAO_LUU_RE = re.compile(r"\.bak(?:[-.]|$)")
_SUP = str.maketrans("0123456789-+", "⁰¹²³⁴⁵⁶⁷⁸⁹⁻⁺")
_TLTK_RE = re.compile(r"(?:[IVX\d]+\.?\s*)?(?:TÀI LIỆU THAM KHẢO|Tài liệu tham khảo|REFERENCES|References)\s*:?")


def lop_tai_lieu(rel: str) -> str:
    """Lớp của một tệp theo đường dẫn tương đối trong exports/<mã>/ (dùng «/» làm dấu phân cách)."""
    rel = rel.replace("\\", "/")
    ten = Path(rel).name
    if any(x in rel for x in LUU_TRU) or _BAN_SAO_LUU_RE.search(ten) or _LOI_CHU_NHIEM_RE.search(ten):
        return "luu_tru"
    if any(x in rel for x in MAU_CHINH_THUC):
        return "mau_chinh_thuc"
    if ten.startswith(VAN_HANH_TRUOC):
        return "van_hanh"
    if any(x in rel for x in NOP):
        return "noi_bo" if any(x in ten for x in NOI_BO) else "nop"
    if _ARTIFACT_RE.match(ten):
        return "lam_viec"
    return "van_hanh"


_PHONG_MA = ("Consolas", "Courier New", "Menlo", "Monaco")


def _la_run_ma(r: Any) -> bool:
    """Run in phông mã (tên tệp, khoá, lệnh) — cửa ra Word in `mã` như vậy, KHÔNG kèm dấu «`»."""
    return (r.font.name or "") in _PHONG_MA


def _chu_run(p: Any) -> str:
    s = ""
    for r in p.runs:
        x = r.text
        if r.font.superscript and x.strip() and all(c in "0123456789-+" for c in x.strip()):
            x = x.translate(_SUP)
        elif x and _la_run_ma(r):
            # Run mã ⇒ bọc lại «`…`» để luật K bỏ qua đúng như khi đo bản Markdown (`quet_dien_sai_kieu._sach`).
            x = "`" + x.replace("`", "'") + "`"
        s += x
    return s if p.runs else p.text


#: W2 — dấu vết cú pháp Markdown lọt vào chữ Word (đo trên CHỮ THƯỜNG, bỏ run mã).
_W2_MAU = (
    ("dòng ghi chú «>» in nguyên ký hiệu", re.compile(r"^>(?:\s|$)")),
    ("dấu «`» của mã nội dòng in nguyên", re.compile(r"`")),
    ("dấu «**» in nguyên", re.compile(r"\*\*")),
    ("ô danh sách việc «[ ]»/«[x]» in nguyên", re.compile(r"^\s*(?:[-*+]\s+|\d+[.)]\s+)?\[[ xX]\]\s")),
    ("dấu «#» đề mục in nguyên", re.compile(r"^#{1,6}\s")),
    # chỉ gồm «_» là chỗ điền tay của phiếu, không phải đường kẻ
    ("đường kẻ/khung vẽ bằng ký tự in thành chữ", re.compile(r"^(?![_\s]+$)[─-╿\-=_*+\s]{5,}$")),
)


def loi_cau_truc_word(doc: Any) -> List[str]:
    """W1 + W2 — cấu trúc của bản WORD người đọc (06/12/2026; bộ đo cũ chỉ đọc CHỮ nên xanh giả trên Word dựng lại của
    hai đề tài thật dù Mục lục rỗng và còn ký hiệu Markdown):

    * **W1 — đề mục mang cấp.** Đoạn định dạng đề mục (toàn đoạn đậm, cỡ ≥ 14 pt) mà KHÔNG mang cấp (`w:outlineLvl`
      hoặc kiểu Heading/Title) ⇒ trường Mục lục `TOC \\o \\u` và ngăn Điều hướng của Word không thấy. Đo theo TÀI LIỆU:
      có đoạn dạng đề mục nhưng 0 đoạn mang cấp ⇒ một lỗi; có trường Mục lục mà 0 đoạn mang cấp ⇒ Mục lục rỗng.
    * **W2 — không dấu vết Markdown** (`_W2_MAU`) trong chữ thường của thân bài và bảng.
    * **W3 — mũi tên trong mã đã đổi theo luật chung** (07/12/2026): luật K bỏ qua run mã (bọc «`…`»), nhưng luật chung
      «→» thành «đến» của bác sĩ (17/10/2026) áp cho MỌI Word cổng, kể cả trong mã — mẫu chung
      `chuan_trinh_bay.MUI_TEN_RE`."""
    import chuan_trinh_bay as CTB  # noqa: PLC0415
    from docx.oxml.ns import qn  # noqa: PLC0415

    loi: List[str] = []
    co_cap = dang_de_muc = 0
    for p in doc.paragraphs:
        st = (p.style.name if p.style is not None else "") or ""
        ppr = p._p.pPr
        if st.startswith(("Heading", "Title")) or (ppr is not None and ppr.find(qn("w:outlineLvl")) is not None):
            co_cap += 1
            continue
        runs = [r for r in p.runs if r.text.strip()]
        if runs and len(p.text.strip()) <= 200 and all(r.font.bold for r in runs) and all(
                r.font.size is not None and r.font.size.pt >= 14 for r in runs):
            dang_de_muc += 1
    co_muc_luc = "TOC \\o" in doc.element.body.xml
    if co_muc_luc and co_cap == 0:
        loi.append("W1 · Mục lục RỖNG: có trường Mục lục (TOC) nhưng 0 đề mục mang cấp — dựng lại Word qua cửa ra")
    elif dang_de_muc and co_cap == 0:
        loi.append(f"W1 · {dang_de_muc} đoạn định dạng đề mục nhưng 0 đoạn mang cấp — Mục lục/ngăn Điều hướng "
                   "không thấy")
    doan = list(doc.paragraphs) + [q for t in doc.tables for h in t.rows for c in h.cells for q in c.paragraphs]
    for p in doan:
        chu = "".join(r.text for r in p.runs if not _la_run_ma(r)) if p.runs else p.text
        for r in p.runs:
            if _la_run_ma(r) and CTB.MUI_TEN_RE.search(r.text):
                loi.append(f"W3 · mũi tên trong mã chưa đổi theo luật chung «đến»: «{r.text.strip()[:80]}»")
        for dong in chu.split("\n"):
            for ten, mau in _W2_MAU:
                if mau.search(dong.strip() if ten.startswith("đường kẻ") else dong):
                    loi.append(f"W2 · {ten}: «{dong.strip()[:80]}»")
    return loi


def chu_docx(doc: Any) -> str:
    """Trích chữ Word THEO CẤU TRÚC (thân bài theo đúng thứ tự, bảng xen đúng chỗ) thành văn bản kiểu Markdown để các
    luật K đọc như đọc đề cương .md."""
    from docx.oxml.ns import qn  # noqa: PLC0415

    doan = {p._p: p for p in doc.paragraphs}
    bang = {b._tbl: b for b in doc.tables}
    ra: List[str] = []
    for el in doc.element.body.iterchildren():
        if el.tag == qn("w:p") and el in doan:
            p = doan[el]
            chu = _chu_run(p)
            st = (p.style.name if p.style is not None else "") or ""
            gon = chu.strip()
            if st.startswith(("Title", "Heading 1")) or (gon.isupper() and gon.startswith("PHỤ LỤC")):
                ra.append("# " + gon)
            elif st.startswith("Heading") or _TLTK_RE.fullmatch(gon) or (
                    gon and gon == gon.upper() and len(gon) < 120 and any(c.isalpha() for c in gon)):
                ra.append("## " + gon)
            else:
                ra.extend(chu.split("\n"))
        elif el.tag == qn("w:tbl") and el in bang:
            for i, hang in enumerate(bang[el].rows):
                o = [[_chu_run(q) for q in c.paragraphs] or [""] for c in hang.cells]
                cao = max(len(x) for x in o)
                for k in range(cao):
                    ra.append("| " + " | ".join((x[k] if k < len(x) else "").replace("|", "/") for x in o) + " |")
                if i == 0:
                    ra.append("|" + "---|" * len(o))
    return "\n".join(ra)


_NGOAC_CONG_RE = re.compile(r"“[^“”\n]*”")                       # cùng mẫu với cửa ra `chuan_trinh_bay`
#: gán giá trị kiểu mã trong văn xuôi («cov_type="HC0"») và chuỗi tìm kiếm có toán tử Boole — chữ của máy/cơ sở dữ liệu
_GAN_MA_RE = re.compile(r"\b\w+\s*=\s*\"[^\"\n]*\"")
_TIM_KIEM_BOOLE_RE = re.compile(r"\"[^\"\n]+\"[^|]*\b(?:OR|AND|NOT)\b|\b(?:OR|AND|NOT)\b[^|]*\"[^\"\n]+\"")


def _trang(m: "re.Match[str]") -> str:
    return " " * len(m.group(0))


def loc_theo_cua_ra(chu: str) -> str:
    """Bỏ khỏi phép đo (thay bằng khoảng trắng cùng độ dài, giữ số dòng) đúng những vùng CỬA RA cố ý giữ nguyên — để bộ
    đo và cửa ra theo MỘT quy tắc, không có «đỏ vĩnh viễn» do hai bên hiểu khác nhau:
      · lời trích trong “…” (nguyên văn của nguồn/biên bản);
      · đoạn/ô tiếng nước ngoài đủ dài (`chuan_trinh_bay.la_doan_tieng_nuoc_ngoai`), cả mục tóm tắt tiếng Anh;
      · gán giá trị kiểu mã («cov_type="HC0"») và ô chuỗi tìm kiếm có toán tử Boole (giữ ngoặc thẳng của cú pháp)."""
    import chuan_trinh_bay as CTB  # noqa: PLC0415

    ra: List[str] = []
    trong_abstract = False
    for d in chu.split("\n"):
        if CTB.DE_MUC_TOM_TAT_ANH_RE.fullmatch(d.strip()):
            trong_abstract = True
        elif d.startswith("#"):
            trong_abstract = False
        if trong_abstract:
            ra.append(" " * len(d))
            continue
        if d.lstrip().startswith("|") and not re.match(r"^\|[-\s|:]+\|$", d.strip()):
            o = d.split("|")
            o = [(" " * len(x) if (0 < i < len(o) - 1 and (CTB.la_doan_tieng_nuoc_ngoai(x)
                                                           or _TIM_KIEM_BOOLE_RE.search(x))) else x)
                 for i, x in enumerate(o)]
            d = "|".join(o)
        elif CTB.la_doan_tieng_nuoc_ngoai(d):
            d = " " * len(d)
        d = _GAN_MA_RE.sub(_trang, _NGOAC_CONG_RE.sub(_trang, d))
        ra.append(d)
    return "\n".join(ra)


def lop_theo_chu(lop: str, chu: str) -> str:
    """Lớp sau khi đọc lời tự khai ở đầu tệp: bản đã có bản thay thế ⇒ `luu_tru`; tệp xếp lớp nộp/mẫu theo tên mà tự
    khai không nộp ⇒ `noi_bo`."""
    dau = [d for d in chu.split("\n") if d.strip()][:SO_DONG_TU_KHAI]
    if dau and _TU_KHAI_BAN_CU_RE.search(dau[0]):
        return "luu_tru"
    return "noi_bo" if lop in ("nop", "mau_chinh_thuc") and _TU_KHAI_NOI_BO_RE.search("\n".join(dau)) else lop


def ap_luat(chu: str, luat: Iterable[str]) -> List[str]:
    import kiem_de_cuong_nop_hoi_dong as K  # noqa: PLC0415

    chu = loc_theo_cua_ra(chu)
    loi: List[str] = []
    for ten in luat:
        if ten in ("K11", "K11-hoa"):
            r = K.loi_k11(chu)
            if ten == "K11-hoa":
                r = [x for x in r if "chữ IN HOA để nhấn mạnh" not in x]
            loi += r
        elif ten == "K8":
            loi += K.loi_k8(chu)
        elif ten == "K22":
            loi += K.loi_k22(chu)
    return loi


def do_tep(p: Path, rel: str) -> Optional[Dict[str, Any]]:
    """Đo MỘT tệp (.docx hoặc .md) theo lớp. None ⇒ tệp không thuộc diện đo (lưu trữ, .md vận hành)."""
    kq = _do_tep(p, rel)
    if kq and "PHIEU_THU_THAP" in rel:  # «(phần A: đủ tiêu chuẩn = 1)» chỉ cho người điền phiếu biết phải ghi mã nào
        kq["loi"] = [x for x in kq["loi"] if "mã biến trong văn xuôi" not in x]
    return kq


def _do_tep(p: Path, rel: str) -> Optional[Dict[str, Any]]:
    lop = lop_tai_lieu(rel)
    if lop == "luu_tru" or p.name.startswith(("~", ".")):
        return None
    if p.suffix == ".md":
        if lop in ("van_hanh",):
            return None
        if lop == "lam_viec":
            # Artifact cổng G<n>_A<m>.md là bản MÁY ĐỌC (ranh giới đã khai ở `chuan_trinh_bay.luu_md`) và thuộc NỘI
            # DUNG KHOÁ P-13: bộ chấm đọc đúng ký hiệu trong đó — vd `g3_quality_gate.parse_sensitivity_table` nhận ô
            # «0.50 (cơ sở)» bằng mẫu `0?\.\d+`; đổi sang «0,50» ⇒ G3-AUTO-09 không đọc được bảng, cổng bị chặn
            # (đo 06/12/2026). Người đọc nhận artifact qua bản Word cùng tên (cửa ra `ap_dinh_dang_tai_lieu`) ⇒ chuẩn
            # trình bày đo trên bản Word đó. Thiếu bản Word ⇒ KHÔNG ĐO ĐƯỢC, không bao giờ coi là đạt.
            if p.with_suffix(".docx").is_file():
                return None
            return {"tep": rel, "lop": lop, "loi": [],
                    "khong_do_duoc": "bản máy đọc chưa có bản Word người đọc cùng tên — dựng Word qua cửa ra"}
        chu = p.read_text(encoding="utf-8", errors="replace")
        lop = lop_theo_chu(lop, chu)
        if lop == "luu_tru":
            return None
    else:
        try:
            import docx  # noqa: PLC0415
        except ImportError:
            return {"tep": rel, "lop": lop, "khong_do_duoc": "thiếu python-docx", "loi": []}
        try:
            tai_lieu = docx.Document(str(p))
            chu = chu_docx(tai_lieu)
        except Exception as e:  # noqa: BLE001 — tệp hỏng/khoá ⇒ không đo được, KHÔNG coi là đạt
            return {"tep": rel, "lop": lop, "khong_do_duoc": f"không mở được ({type(e).__name__})", "loi": []}
        lop = lop_theo_chu(lop, chu)
        if lop == "luu_tru":
            return None
        # W1/W2 chỉ đo bản Word do HỆ dựng (nộp + làm việc + nội bộ); mẫu chính thức của cơ quan giữ nguyên định dạng
        # gốc.
        cau_truc = loi_cau_truc_word(tai_lieu) if lop in ("nop", "lam_viec", "noi_bo") else []
        return {"tep": rel, "lop": lop, "loi": ap_luat(chu, LUAT_THEO_LOP[lop]) + cau_truc}
    return {"tep": rel, "lop": lop, "loi": ap_luat(chu, LUAT_THEO_LOP[lop])}


def do_de_tai(study: str, exports: Optional[Path] = None) -> Dict[str, Any]:
    """② ĐO TÀI LIỆU của một đề tài: mọi .docx/.md thuộc diện đo, kèm lỗi theo luật của lớp."""
    goc = (exports or BASE / "exports") / study
    if not goc.is_dir():
        return {"study": study, "khong_do_duoc": f"không có exports/{study}", "tep": []}
    tep: List[Dict[str, Any]] = []
    for p in sorted(list(goc.rglob("*.docx")) + list(goc.rglob("*.md"))):
        kq = do_tep(p, p.relative_to(goc).as_posix())
        if kq is not None:
            tep.append(kq)
    return {"study": study, "tep": tep}


def tom_tat_de_tai(kq: Dict[str, Any]) -> Dict[str, Any]:
    theo_lop: Counter = Counter()
    so_tep_loi: Counter = Counter()
    luat: Counter = Counter()
    khong_do = 0
    for t in kq.get("tep", []):
        if t.get("khong_do_duoc"):
            khong_do += 1
            continue
        theo_lop[t["lop"]] += len(t["loi"])
        if t["loi"]:
            so_tep_loi[t["lop"]] += 1
        for x in t["loi"]:
            luat[x.split(" ", 1)[0]] += 1
    return {"vi_pham": sum(theo_lop.values()), "theo_lop": dict(theo_lop), "tep_loi_theo_lop": dict(so_tep_loi),
            "theo_luat": dict(luat), "khong_do_duoc": khong_do, "so_tep": len(kq.get("tep", []))}


def _de_tai(exports: Path) -> List[str]:
    return sorted(p.name for p in exports.iterdir() if p.is_dir() and (p / "study_meta.json").is_file())


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Kiểm tuân thủ chuẩn trình bày của hệ nghiên cứu (phủ mã + đo tài liệu).")
    ap.add_argument("--study", action="append", default=[], help="mã đề tài (lặp được)")
    ap.add_argument("--tat-ca", action="store_true", help="đo mọi đề tài có study_meta.json trong exports/")
    ap.add_argument("--json", action="store_true", help="in JSON")
    ap.add_argument("--exports", type=Path, default=BASE / "exports",
                    help="thư mục exports (mặc định exports/ của repo; worktree đo kho thật thì trỏ về cây chính)")
    a = ap.parse_args(argv)

    phu = do_phu_ma()
    vp_ma = [x for x in phu if not x["ok"]]
    de_tai = list(a.study)
    exports = a.exports
    if a.tat_ca:
        de_tai = _de_tai(exports) if exports.is_dir() else []
        if not de_tai:
            print("⚪ không có đề tài nào trong exports/ — phần ② không đo được")
            return 2
    ket_qua_dt = [do_de_tai(s, exports) for s in de_tai]
    tom = {k["study"]: tom_tat_de_tai(k) for k in ket_qua_dt}
    khong_do = any(k.get("khong_do_duoc") for k in ket_qua_dt) or any(t["khong_do_duoc"] for t in tom.values())
    vp_tl = sum(t["vi_pham"] for t in tom.values())

    if a.json:
        print(json.dumps({"phu_ma": {"tong": len(phu), "vi_pham": vp_ma}, "de_tai": ket_qua_dt, "tom_tat": tom},
                         ensure_ascii=False, indent=1))
    else:
        dem = Counter(x["loai"] for x in phu)
        print(f"① PHỦ MÃ: {len(phu)} điểm lưu ({dict(dem)}) · {len(vp_ma)} đi vòng cửa ra")
        for x in vp_ma:
            print(f"   ✗ {x['tep']}:{x['dong']} ({x['ham']}) — {x['ly_do']}")
        for s, t in tom.items():
            k = next(k for k in ket_qua_dt if k["study"] == s)
            if k.get("khong_do_duoc"):
                print(f"② {s}: ⚪ {k['khong_do_duoc']}")
                continue
            print(f"② {s}: {t['so_tep']} tệp · {t['vi_pham']} vi phạm · theo lớp {t['theo_lop']} · theo luật "
                  f"{t['theo_luat']}" + (f" · ⚪ {t['khong_do_duoc']} tệp không đo được" if t["khong_do_duoc"] else ""))
            for f in k["tep"]:
                if f.get("khong_do_duoc"):
                    print(f"   ⚪ [{f['lop']}] {f['tep']} — {f['khong_do_duoc']}")
                elif f["loi"]:
                    print(f"   ✗ [{f['lop']}] {f['tep']} — {len(f['loi'])} lỗi; vd {f['loi'][0][:110]}")
    if vp_ma or vp_tl:
        return 1
    return 2 if khong_do else 0


if __name__ == "__main__":
    raise SystemExit(main())
