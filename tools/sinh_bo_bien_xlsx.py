#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""BỘ SINH TẤT ĐỊNH `exports/<mã>/G3_BO_BIEN_SO_<mã>.xlsx` TỪ NGUỒN ĐÃ DUYỆT (02/12/2026).

Vì sao: tệp xlsx 5 sheet của bộ biến G3 trước đây chép tay một lần (28/10/2026) và không có bộ sinh, nên trôi khỏi nguồn
khi bộ biến được bổ sung. Đo ngày 02/12/2026 trên đề tài BTM: sheet `Bo_bien_REDCap` còn 74/77 trường (thiếu
`sl_tuoi`, `sl_gioi`, `sl_nhom_doi_tuong`), `Bien_phai_sinh` còn 32/40 biến. Người mở xlsx (nhập liệu, thống kê viên)
đọc một bộ biến đã cũ mà không có chốt nào báo.

Nguồn chuẩn từng sheet — không ô nào do bộ sinh tự nghĩ ra:
  Bo_bien_REDCap     18 cột REDCap ← `_bo-bien-rieng.csv` (giữ thứ tự dòng của CSV); 4 cột «Nhóm · Vai trò · Mã chuẩn ·
                     Lý do» ← bảng ở mục «Bảng bộ biến» của `G3_BO_BIEN_SO_<mã>.md`, ghép theo tên biến.
  Bien_phai_sinh     8 cột đầu của `_bien-phai-sinh.csv` (ten_bien … nguon); cột công thức và dấu duyệt KHÔNG chép.
  Ma_thieu           `_ma-thieu-theo-bien.csv`, đủ 5 cột.
  Danh_muc_ma        bảng ở mục «Danh mục mã» của G3 .md.
  Anh_xa_xet_nghiem  bảng ở mục «Bảng ánh xạ tên xét nghiệm» của G3 .md (tiêu đề sheet giữ bản rút gọn đã dùng).

Luật:
  • Chỉ sinh khi G3 .md là NGUỒN NGƯỜI DUYỆT (`bang_bien_g3.trang_thai`: NGUOI_SOAN hoặc DA_DUYET). Bản máy soạn chưa
    duyệt ⇒ từ chối: máy chép bảng do chính máy soạn sang xlsx là vòng tròn.
  • Nguồn tự mâu thuẫn — biến có ở CSV mà không có ở bảng .md hoặc ngược lại, tên biến trùng, bảng đổi khuôn tiêu đề,
    dòng bảng sai số ô — ⇒ DỪNG và báo từng chỗ. Không đoán, không ghi tệp dở.
  • Tất định: cùng nguồn ⇒ cùng giá trị ô, cùng thứ tự sheet/cột/dòng, cùng định dạng (tiêu đề đậm nền DDEBF7, ngắt
    dòng, canh trên, rộng cột 28, cố định ô B2), cùng ngày tạo tệp. `kiem` so GIÁ TRỊ ô và cấu trúc, không so byte
    (xlsx là tệp zip mang dấu thời gian lúc lưu).
  • `ghi` chỉ ghi khi lệch. Không đụng `study_meta.json`, sổ cái, dấu duyệt, định nghĩa biến hay công thức.

Lệnh:
  python3 tools/sinh_bo_bien_xlsx.py kiem --study <mã> [--json]
      mã 0 khớp nguồn, hoặc đề tài không có xlsx (⚪ không áp dụng) · 1 lệch · 2 nguồn thiếu/mâu thuẫn/chưa duyệt
  python3 tools/sinh_bo_bien_xlsx.py ghi --study <mã> [--json]
      mã 0 đã ghi hoặc đã khớp · 2 không ghi (nguồn thiếu/mâu thuẫn/chưa duyệt)

Chỉ đọc nguồn; không ký, không đổi cổng. Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

try:  # stdout UTF-8 trên Windows
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
except (AttributeError, ValueError):
    pass

sys.path.insert(0, str(Path(__file__).resolve().parent))

BASE = Path(__file__).resolve().parent.parent

TEP_BO_BIEN = "_bo-bien-rieng.csv"
TEP_PHAI_SINH = "_bien-phai-sinh.csv"
TEP_MA_THIEU = "_ma-thieu-theo-bien.csv"

SHEET_BO_BIEN = "Bo_bien_REDCap"
SHEET_PHAI_SINH = "Bien_phai_sinh"
SHEET_MA_THIEU = "Ma_thieu"
SHEET_DANH_MUC = "Danh_muc_ma"
SHEET_ANH_XA = "Anh_xa_xet_nghiem"
#: Thứ tự sheet là hợp đồng với tệp đã phát (28/10/2026) — không đổi.
THU_TU_SHEET = (SHEET_BO_BIEN, SHEET_PHAI_SINH, SHEET_MA_THIEU, SHEET_DANH_MUC, SHEET_ANH_XA)

#: 18 cột chuẩn của từ điển dữ liệu REDCap, đúng thứ tự REDCap xuất/nhập.
COT_REDCAP = (
    "Variable / Field Name", "Form Name", "Section Header", "Field Type", "Field Label",
    "Choices, Calculations, OR Slider Labels", "Field Note", "Text Validation Type OR Show Slider Number",
    "Text Validation Min", "Text Validation Max", "Identifier?", "Branching Logic (Show field only if...)",
    "Required Field?", "Custom Alignment", "Question Number (surveys only)", "Matrix Group Name", "Matrix Ranking?",
    "Field Annotation",
)
COT_THEM_BO_BIEN = ("Nhóm", "Vai trò", "Mã chuẩn", "Lý do")
COT_TEN_MD = "Tên biến"
COT_PHAI_SINH = ("ten_bien", "nhan", "kieu", "dinh_nghia", "bien_nguon", "quy_tac_ma_thieu", "dung_o", "nguon")
COT_MA_THIEU = ("bien", "ma", "nhan", "pham_vi", "nguon")
COT_DANH_MUC = ("Dùng cho", "Nội dung", "Mã", "Hệ mã")
MD_ANH_XA = ("Xét nghiệm của đề tài", "Tính là", "KHÔNG tính là", "Tên xét nghiệm trên eHospital",
             "Đơn vị trên eHospital")
COT_ANH_XA = ("Xét nghiệm", "Tính là", "Không tính là", "Tên trên eHospital", "Đơn vị trên eHospital")

MUC_BO_BIEN_RE = re.compile(r"^##\s+\d+\.\s*Bảng bộ biến\b")
MUC_DANH_MUC_RE = re.compile(r"^##\s+\d+\.\s*Danh mục mã\b")
MUC_ANH_XA_RE = re.compile(r"^##\s+\d+\.\s*Bảng ánh xạ tên xét nghiệm\b")
_DONG_KE_RE = re.compile(r"^\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)*\|?$")
_TEN_TRONG_NHAY_RE = re.compile(r"^`([^`]+)`$")

#: Định dạng của tệp đã phát — giữ y hệt để người dùng không thấy tệp «đổi mặt» khi sinh lại.
MAU_NEN_TIEU_DE = "DDEBF7"
DO_RONG_COT = 28
O_CO_DINH = "B2"
#: Ngày tạo của tệp đã phát; cố định để thuộc tính tệp không đổi theo lần sinh.
NGAY_TAO = datetime(2026, 10, 28, 10, 56, 52)

#: Cột khoá của sheet có khoá (0-based) — đối chiếu theo khoá thay vì vị trí dòng.
KHOA_SHEET: Dict[str, Tuple[int, ...]] = {SHEET_BO_BIEN: (0,), SHEET_PHAI_SINH: (0,), SHEET_MA_THIEU: (0, 1)}

KHOP = "KHOP"
LECH = "LECH"
KHONG_AP_DUNG = "KHONG_AP_DUNG"
NGUON_LOI = "NGUON_LOI"
SO_LECH_TOI_DA = 40

Bang = Tuple[List[str], List[List[Optional[str]]]]


def ten_tep(study: str) -> str:
    """Tên tệp xlsx của đề tài (hợp đồng tên artifact)."""
    return f"G3_BO_BIEN_SO_{study}.xlsx"


def ten_tep_md(study: str) -> str:
    """Tên bảng bộ biến người duyệt của đề tài."""
    return f"G3_BO_BIEN_SO_{study}.md"


def _o(v: Optional[str]) -> Optional[str]:
    """Ô rỗng ghi None (đúng như tệp đã phát); còn lại giữ nguyên chuỗi."""
    return None if v is None or v == "" else v


def _doc_csv(p: Path) -> Tuple[Optional[List[str]], List[List[str]], Optional[str]]:
    """(tiêu đề, các dòng, lỗi). Đọc utf-8-sig để chịu BOM của Excel trên Windows."""
    if not p.is_file():
        return None, [], f"thiếu {p.name}"
    try:
        with p.open(encoding="utf-8-sig", newline="") as f:
            dong = list(csv.reader(f))
    except (OSError, UnicodeDecodeError, csv.Error) as exc:
        return None, [], f"không đọc được {p.name}: {type(exc).__name__}"
    if not dong:
        return None, [], f"{p.name} rỗng"
    tieu_de, than = dong[0], [d for d in dong[1:] if any(x != "" for x in d)]
    loi_dong = [i + 2 for i, d in enumerate(dong[1:]) if any(x != "" for x in d) and len(d) != len(tieu_de)]
    if loi_dong:
        return None, [], f"{p.name}: dòng {loi_dong[:5]} sai số cột so với tiêu đề ({len(tieu_de)} cột)"
    return tieu_de, than, None


def _tach_o(dong: str) -> List[str]:
    """Tách một dòng bảng Markdown thành ô; `\\|` là ký tự «|» trong ô, không phải vách ngăn."""
    s = dong.strip()
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|") and not s.endswith("\\|"):
        s = s[:-1]
    o: List[str] = []
    cur: List[str] = []
    i = 0
    while i < len(s):
        ch = s[i]
        if ch == "\\" and i + 1 < len(s) and s[i + 1] == "|":
            cur.append("|")
            i += 2
            continue
        if ch == "|":
            o.append("".join(cur).strip())
            cur = []
        else:
            cur.append(ch)
        i += 1
    o.append("".join(cur).strip())
    return o


def bang_trong_muc(chu: str,
                   muc_re: "re.Pattern[str]") -> Tuple[List[Tuple[List[str], List[List[str]]]], Optional[str]]:
    """Mọi bảng Markdown trong mục có tiêu đề khớp `muc_re`, tới tiêu đề cấp 2 («## ») kế tiếp.

    Trả (danh sách (tiêu đề, các dòng), lỗi). Mục không có ⇒ lỗi «không có mục».
    """
    dong = chu.splitlines()
    bd = next((i for i, d in enumerate(dong) if muc_re.match(d.strip())), None)
    if bd is None:
        return [], "không có mục"
    kt = next((i for i in range(bd + 1, len(dong)) if dong[i].startswith("## ")), len(dong))
    bang: List[Tuple[List[str], List[List[str]]]] = []
    i = bd + 1
    while i < kt:
        if dong[i].lstrip().startswith("|") and i + 1 < kt and _DONG_KE_RE.match(dong[i + 1].strip()):
            tieu_de = _tach_o(dong[i])
            than: List[List[str]] = []
            i += 2
            while i < kt and dong[i].lstrip().startswith("|"):
                than.append(_tach_o(dong[i]))
                i += 1
            bang.append((tieu_de, than))
            continue
        i += 1
    return bang, None


def _bang_md_mot_khuon(chu: str, muc_re: "re.Pattern[str]", ten_muc: str, tieu_de_md: Sequence[str],
                       loi: List[str]) -> List[List[str]]:
    """Dòng của MỌI bảng trong mục, đòi tiêu đề đúng `tieu_de_md` và đủ số ô; sai khuôn ⇒ ghi lỗi, trả []."""
    ds, loi_doc = bang_trong_muc(chu, muc_re)
    if loi_doc:
        loi.append(f"G3 .md {loi_doc} «{ten_muc}»")
        return []
    if not ds:
        loi.append(f"G3 .md mục «{ten_muc}» không có bảng")
        return []
    dong: List[List[str]] = []
    for tieu_de, than in ds:
        if tuple(tieu_de) != tuple(tieu_de_md):
            loi.append(f"G3 .md mục «{ten_muc}»: tiêu đề bảng {tieu_de} khác khuôn {list(tieu_de_md)} — nguồn đổi "
                       "khuôn, không đoán cột")
            return []
        for d in than:
            if len(d) != len(tieu_de):
                loi.append(f"G3 .md mục «{ten_muc}»: dòng «{d[0][:40]}» có {len(d)} ô, tiêu đề có {len(tieu_de)}")
                return []
            dong.append(d)
    return dong


def _cot_them_tu_md(chu: str, loi: List[str]) -> Dict[str, Dict[str, str]]:
    """Tên biến → {Nhóm, Vai trò, Mã chuẩn, Lý do} từ mọi bảng của mục «Bảng bộ biến» (mỗi biểu mẫu một bảng)."""
    ds, loi_doc = bang_trong_muc(chu, MUC_BO_BIEN_RE)
    if loi_doc:
        loi.append(f"G3 .md {loi_doc} «Bảng bộ biến»")
        return {}
    if not ds:
        loi.append("G3 .md mục «Bảng bộ biến» không có bảng")
        return {}
    ket: Dict[str, Dict[str, str]] = {}
    can = (COT_TEN_MD,) + COT_THEM_BO_BIEN
    for tieu_de, than in ds:
        thieu = [c for c in can if c not in tieu_de]
        if thieu:
            loi.append(f"G3 .md mục «Bảng bộ biến»: bảng thiếu cột {thieu} — nguồn đổi khuôn, không đoán cột")
            return {}
        vt = {c: tieu_de.index(c) for c in can}
        for d in than:
            if len(d) != len(tieu_de):
                loi.append(f"G3 .md mục «Bảng bộ biến»: dòng «{d[0][:40]}» có {len(d)} ô, tiêu đề có {len(tieu_de)}")
                return {}
            ten_o = d[vt[COT_TEN_MD]]
            m = _TEN_TRONG_NHAY_RE.match(ten_o)
            ten = m.group(1) if m else ten_o
            if ten in ket:
                loi.append(f"G3 .md mục «Bảng bộ biến»: biến «{ten}» xuất hiện hơn một lần")
                continue
            ket[ten] = {c: d[vt[c]] for c in COT_THEM_BO_BIEN}
    return ket


def du_lieu(out_dir: Path, study: str, *, kiem_duyet: bool = True) -> Tuple[Dict[str, Bang], List[str]]:
    """Dựng nội dung 5 sheet từ nguồn. Trả ({sheet: (tiêu đề, dòng)}, lỗi). Có lỗi ⇒ dict rỗng — không trả nửa vời.

    `kiem_duyet=False` chỉ dành cho kiểm thử khối ghép bảng; đường chạy thật luôn đòi G3 .md là nguồn người duyệt.
    """
    out_dir = Path(out_dir)
    loi: List[str] = []
    p_md = out_dir / ten_tep_md(study)
    if not p_md.is_file():
        return {}, [f"thiếu {p_md.name} — chưa có nguồn người duyệt cho các cột/bảng lấy từ .md"]
    if kiem_duyet:
        import bang_bien_g3 as BG  # noqa: PLC0415 — chỉ cần khi chạy thật

        st = BG.trang_thai(out_dir, study)
        if not st.get("la_nguon_nguoi_duyet"):
            return {}, [f"{p_md.name} chưa là nguồn người duyệt ({st.get('trang_thai')}: {st.get('ly_do')}) — "
                        "không sinh xlsx từ bản chưa duyệt"]
    try:
        chu = p_md.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        return {}, [f"không đọc được {p_md.name}: {type(exc).__name__}"]

    # ── Bo_bien_REDCap ────────────────────────────────────────────────────────────────────────────────────────────
    td_bb, dong_bb, loi_doc = _doc_csv(out_dir / TEP_BO_BIEN)
    if loi_doc:
        loi.append(loi_doc)
    elif tuple(td_bb or ()) != COT_REDCAP:
        loi.append(f"{TEP_BO_BIEN}: tiêu đề khác 18 cột REDCap chuẩn — nguồn đổi khuôn, không đoán cột")
    them = _cot_them_tu_md(chu, loi)
    bo_bien: List[List[Optional[str]]] = []
    if td_bb is not None and tuple(td_bb) == COT_REDCAP and them:
        ten_csv = [d[0] for d in dong_bb]
        trung = sorted({t for t in ten_csv if ten_csv.count(t) > 1})
        if trung:
            loi.append(f"{TEP_BO_BIEN}: biến trùng tên {trung}")
        thieu_md = [t for t in ten_csv if t not in them]
        thua_md = [t for t in them if t not in set(ten_csv)]
        if thieu_md:
            loi.append(f"nguồn tự mâu thuẫn: {len(thieu_md)} biến có ở {TEP_BO_BIEN} mà không có ở bảng bộ biến "
                       f"{p_md.name}: {thieu_md[:8]}")
        if thua_md:
            loi.append(f"nguồn tự mâu thuẫn: {len(thua_md)} biến có ở bảng bộ biến {p_md.name} mà không có ở "
                       f"{TEP_BO_BIEN}: {thua_md[:8]}")
        if not (trung or thieu_md or thua_md):
            bo_bien = [[_o(x) for x in d] + [_o(them[d[0]][c]) for c in COT_THEM_BO_BIEN] for d in dong_bb]

    # ── Bien_phai_sinh ────────────────────────────────────────────────────────────────────────────────────────────
    td_ps, dong_ps, loi_doc = _doc_csv(out_dir / TEP_PHAI_SINH)
    phai_sinh: List[List[Optional[str]]] = []
    if loi_doc:
        loi.append(loi_doc)
    elif tuple((td_ps or [])[:len(COT_PHAI_SINH)]) != COT_PHAI_SINH:
        loi.append(f"{TEP_PHAI_SINH}: {len(COT_PHAI_SINH)} cột đầu khác khuôn {list(COT_PHAI_SINH)}")
    else:
        ten_ps = [d[0] for d in dong_ps]
        trung = sorted({t for t in ten_ps if ten_ps.count(t) > 1})
        if trung:
            loi.append(f"{TEP_PHAI_SINH}: biến trùng tên {trung}")
        phai_sinh = [[_o(x) for x in d[:len(COT_PHAI_SINH)]] for d in dong_ps]

    # ── Ma_thieu ──────────────────────────────────────────────────────────────────────────────────────────────────
    td_mt, dong_mt, loi_doc = _doc_csv(out_dir / TEP_MA_THIEU)
    ma_thieu: List[List[Optional[str]]] = []
    if loi_doc:
        loi.append(loi_doc)
    elif tuple(td_mt or ()) != COT_MA_THIEU:
        loi.append(f"{TEP_MA_THIEU}: tiêu đề khác khuôn {list(COT_MA_THIEU)}")
    else:
        ma_thieu = [[_o(x) for x in d] for d in dong_mt]

    # ── Danh_muc_ma · Anh_xa_xet_nghiem (bảng của G3 .md) ─────────────────────────────────────────────────────────
    danh_muc = [[_o(x) for x in d] for d in _bang_md_mot_khuon(chu, MUC_DANH_MUC_RE, "Danh mục mã", COT_DANH_MUC, loi)]
    anh_xa = [[_o(x) for x in d]
              for d in _bang_md_mot_khuon(chu, MUC_ANH_XA_RE, "Bảng ánh xạ tên xét nghiệm", MD_ANH_XA, loi)]

    if loi:
        return {}, loi
    return {
        SHEET_BO_BIEN: (list(COT_REDCAP) + list(COT_THEM_BO_BIEN), bo_bien),
        SHEET_PHAI_SINH: (list(COT_PHAI_SINH), phai_sinh),
        SHEET_MA_THIEU: (list(COT_MA_THIEU), ma_thieu),
        SHEET_DANH_MUC: (list(COT_DANH_MUC), danh_muc),
        SHEET_ANH_XA: (list(COT_ANH_XA), anh_xa),
    }, []


def _so_cot_chu(n: int) -> str:
    """1 → A, 27 → AA (tên cột Excel)."""
    s = ""
    while n:
        n, r = divmod(n - 1, 26)
        s = chr(65 + r) + s
    return s


def dung_workbook(bang: Mapping[str, Bang]) -> Any:
    """Workbook openpyxl đúng thứ tự sheet và định dạng của tệp đã phát."""
    from openpyxl import Workbook  # noqa: PLC0415 — thư viện nặng, chỉ nạp khi sinh
    from openpyxl.styles import Alignment, Font, PatternFill  # noqa: PLC0415

    wb = Workbook()
    wb.remove(wb.active)
    wb.properties.creator = "openpyxl"
    wb.properties.created = NGAY_TAO
    dam = Font(bold=True)
    nen = PatternFill(fill_type="solid", start_color=MAU_NEN_TIEU_DE, end_color=MAU_NEN_TIEU_DE)
    can = Alignment(wrap_text=True, vertical="top")
    for ten in THU_TU_SHEET:
        tieu_de, dong = bang[ten]
        ws = wb.create_sheet(ten)
        ws.append(list(tieu_de))
        for d in dong:
            ws.append(list(d))
        for hang in ws.iter_rows(min_row=1, max_row=ws.max_row, max_col=len(tieu_de)):
            for o in hang:
                o.alignment = can
        for o in ws[1]:
            o.font = dam
            o.fill = nen
        for i in range(1, len(tieu_de) + 1):
            ws.column_dimensions[_so_cot_chu(i)].width = DO_RONG_COT
        ws.freeze_panes = O_CO_DINH
    return wb


def _doc_xlsx(p: Path) -> Tuple[Optional[Dict[str, List[List[Any]]]], List[str], Optional[str]]:
    """({sheet: các dòng giá trị}, thứ tự sheet, lỗi) của tệp xlsx đang có."""
    try:
        from openpyxl import load_workbook  # noqa: PLC0415

        wb = load_workbook(p, read_only=True, data_only=True)
    except Exception as exc:  # noqa: BLE001 — tệp hỏng phải báo, không ném ngược
        return None, [], f"không mở được {p.name}: {type(exc).__name__}"
    try:
        ket: Dict[str, List[List[Any]]] = {}
        for ws in wb.worksheets:
            dong = [list(r) for r in ws.iter_rows(values_only=True)]
            while dong and all(v is None for v in dong[-1]):
                dong.pop()
            ket[ws.title] = dong
        return ket, list(wb.sheetnames), None
    finally:
        wb.close()


def _chuan_o(v: Any) -> Optional[str]:
    """So giá trị ô: None và chuỗi rỗng là một; số đọc từ xlsx so dưới dạng chuỗi."""
    if v is None:
        return None
    s = v if isinstance(v, str) else str(v)
    return None if s == "" else s


def _dong_chuan(r: Sequence[Any], rong: int) -> List[Optional[str]]:
    """Dòng đã chuẩn hoá giá trị ô, đệm None cho đủ `rong` cột (openpyxl cắt ô rỗng cuối dòng)."""
    return [_chuan_o(r[j]) if j < len(r) else None for j in range(rong)]


def _khoa_dong(r: Sequence[Optional[str]], vi_tri: Sequence[int]) -> Tuple[Optional[str], ...]:
    return tuple(r[i] for i in vi_tri)


def so_sanh(bang: Mapping[str, Bang], co: Mapping[str, List[List[Any]]], thu_tu_co: Sequence[str]) -> List[str]:
    """Danh sách lệch giữa nội dung phải có (`bang`) và tệp đang có (`co`); rỗng ⇒ khớp.

    Sheet có khoá (tên biến; cặp biến–mã ở Ma_thieu) đối chiếu THEO KHOÁ — nguồn chèn một dòng ở giữa thì báo đúng một
    dòng thiếu, không dồn lệch cả bảng; thứ tự dòng khác nguồn báo riêng. Sheet không khoá đối chiếu theo vị trí.
    """
    lech: List[str] = []

    def them(x: str) -> bool:
        lech.append(x)
        if len(lech) >= SO_LECH_TOI_DA:
            lech.append(f"… dừng liệt kê ở {SO_LECH_TOI_DA} chỗ lệch")
            return True
        return False

    if list(thu_tu_co) != list(THU_TU_SHEET) and them(f"thứ tự/tên sheet {list(thu_tu_co)} ≠ {list(THU_TU_SHEET)}"):
        return lech
    for ten in THU_TU_SHEET:
        if ten not in co:
            if them(f"thiếu sheet {ten}"):
                return lech
            continue
        tieu_de, dong = bang[ten]
        dang_tho = co[ten]
        rong = max([len(tieu_de)] + [len(r) for r in dang_tho])
        tieu_de_dang = _dong_chuan(dang_tho[0], rong) if dang_tho else [None] * rong
        tieu_de_phai = _dong_chuan(tieu_de, rong)
        if tieu_de_dang != tieu_de_phai:
            if them(f"{ten}: tiêu đề cột {[x for x in tieu_de_dang if x is not None]} ≠ nguồn {list(tieu_de)}"):
                return lech
            continue  # cột đã lệch thì so ô không còn nghĩa
        phai = [_dong_chuan(d, rong) for d in dong]
        dang = [_dong_chuan(r, rong) for r in dang_tho[1:]]
        vi_tri = KHOA_SHEET.get(ten)
        if vi_tri is None:
            if len(dang) != len(phai) and them(f"{ten}: {len(dang)} dòng dữ liệu, nguồn có {len(phai)}"):
                return lech
            for i in range(max(len(phai), len(dang))):
                a = phai[i] if i < len(phai) else [None] * rong
                b = dang[i] if i < len(dang) else [None] * rong
                for j in range(rong):
                    if a[j] != b[j] and them(f"{ten}!{_so_cot_chu(j + 1)}{i + 2}: tệp «{(b[j] or '')[:60]}» ≠ nguồn "
                                             f"«{(a[j] or '')[:60]}»"):
                        return lech
            continue
        khoa_phai = [_khoa_dong(r, vi_tri) for r in phai]
        khoa_dang = [_khoa_dong(r, vi_tri) for r in dang]
        trung = sorted({k for k in khoa_dang if khoa_dang.count(k) > 1}, key=str)
        if trung and them(f"{ten}: khoá lặp trong tệp {[' · '.join(str(x) for x in k) for k in trung[:8]]}"):
            return lech
        theo_khoa = {}
        for k, r, i in zip(khoa_dang, dang, range(len(dang))):
            theo_khoa.setdefault(k, (r, i))
        thieu = [k for k in khoa_phai if k not in theo_khoa]
        thua = [k for k in theo_khoa if k not in set(khoa_phai)]
        if thieu and them(f"{ten}: thiếu {len(thieu)} dòng so với nguồn: "
                          f"{[' · '.join(str(x) for x in k) for k in thieu[:8]]}"):
            return lech
        if thua and them(f"{ten}: thừa {len(thua)} dòng không có ở nguồn: "
                         f"{[' · '.join(str(x) for x in k) for k in thua[:8]]}"):
            return lech
        chung_phai = [k for k in khoa_phai if k in theo_khoa]
        chung_dang = [k for k in khoa_dang if k in set(khoa_phai)]
        if chung_phai != list(dict.fromkeys(chung_dang)) and them(f"{ten}: thứ tự dòng khác nguồn"):
            return lech
        for k, a in zip(khoa_phai, phai):
            if k not in theo_khoa:
                continue
            b, i = theo_khoa[k]
            for j in range(rong):
                if a[j] != b[j] and them(f"{ten}!{_so_cot_chu(j + 1)}{i + 2} [{' · '.join(str(x) for x in k)} · "
                                         f"{tieu_de[j]}]: tệp «{(b[j] or '')[:60]}» ≠ nguồn «{(a[j] or '')[:60]}»"):
                    return lech
    return lech


def kiem(out_dir: Path, study: str, *, kiem_duyet: bool = True) -> Dict[str, Any]:
    """Đối chiếu xlsx đang có với nguồn. Trạng thái: KHOP · LECH · KHONG_AP_DUNG (không có xlsx) · NGUON_LOI."""
    out_dir = Path(out_dir)
    p = out_dir / ten_tep(study)
    if not p.is_file():
        return {"trang_thai": KHONG_AP_DUNG, "tep": p.name, "lech": [], "loi": [],
                "ly_do": f"đề tài không có {p.name} — không áp dụng"}
    bang, loi = du_lieu(out_dir, study, kiem_duyet=kiem_duyet)
    if loi:
        return {"trang_thai": NGUON_LOI, "tep": p.name, "lech": [], "loi": loi,
                "ly_do": "nguồn thiếu, mâu thuẫn hoặc chưa duyệt — chưa đo được độ khớp"}
    co, thu_tu, loi_doc = _doc_xlsx(p)
    if loi_doc or co is None:
        return {"trang_thai": LECH, "tep": p.name, "lech": [loi_doc or "không đọc được tệp"], "loi": [],
                "ly_do": "tệp xlsx hỏng"}
    lech = so_sanh(bang, co, thu_tu)
    tom = {t: len(bang[t][1]) for t in THU_TU_SHEET}
    if lech:
        return {"trang_thai": LECH, "tep": p.name, "lech": lech, "loi": [], "so_dong_nguon": tom,
                "ly_do": f"{len(lech)} chỗ lệch nguồn — sinh lại: python3 tools/sinh_bo_bien_xlsx.py ghi "
                         f"--study {study}"}
    return {"trang_thai": KHOP, "tep": p.name, "lech": [], "loi": [], "so_dong_nguon": tom,
            "ly_do": "khớp nguồn từng ô"}


def ghi(out_dir: Path, study: str, *, kiem_duyet: bool = True) -> Dict[str, Any]:
    """Sinh tệp xlsx khi chưa có hoặc đang lệch nguồn; đã khớp thì không ghi (tránh đổi tệp vô cớ)."""
    out_dir = Path(out_dir)
    p = out_dir / ten_tep(study)
    bang, loi = du_lieu(out_dir, study, kiem_duyet=kiem_duyet)
    if loi:
        return {"da_ghi": False, "tep": p.name, "loi": loi,
                "ly_do": "nguồn thiếu, mâu thuẫn hoặc chưa duyệt — không ghi"}
    if p.is_file():
        co, thu_tu, loi_doc = _doc_xlsx(p)
        if not loi_doc and co is not None and not so_sanh(bang, co, thu_tu):
            return {"da_ghi": False, "tep": p.name, "loi": [], "ly_do": "đã khớp nguồn — không ghi lại"}
    wb = dung_workbook(bang)
    tam = p.with_name(p.name + ".tmp")
    wb.save(tam)
    tam.replace(p)
    return {"da_ghi": True, "tep": p.name, "loi": [],
            "ly_do": "đã sinh từ nguồn: " + ", ".join(f"{t} {len(bang[t][1])} dòng" for t in THU_TU_SHEET)}


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Bộ sinh tất định G3_BO_BIEN_SO_<mã>.xlsx từ nguồn đã duyệt.")
    sub = ap.add_subparsers(dest="lenh", required=True)
    for ten, tro_giup in (("kiem", "đối chiếu xlsx với nguồn (mã 1 khi lệch)"),
                          ("ghi", "sinh lại xlsx từ nguồn khi lệch hoặc chưa có")):
        s = sub.add_parser(ten, help=tro_giup)
        s.add_argument("--study", required=True)
        s.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    study = re.sub(r"[^\w\-]", "_", a.study.strip())
    out = BASE / "exports" / study
    if a.lenh == "kiem":
        kq = kiem(out, study)
        if a.json:
            print(json.dumps(kq, ensure_ascii=False, indent=1))
        else:
            bieu = {KHOP: "🟢", LECH: "🔴", KHONG_AP_DUNG: "⚪", NGUON_LOI: "🟡"}
            print(f"XLSX BỘ BIẾN G3 — {study}: {bieu[kq['trang_thai']]} {kq['trang_thai']} — {kq['ly_do']}")
            for x in kq["loi"] + kq["lech"]:
                print(f"  • {x}")
            print("Chỉ ĐỌC. Cần bác sĩ kiểm chứng.")
        return {KHOP: 0, KHONG_AP_DUNG: 0, LECH: 1}.get(kq["trang_thai"], 2)
    kq = ghi(out, study)
    if a.json:
        print(json.dumps(kq, ensure_ascii=False, indent=1))
    else:
        print(("✓ " if kq["da_ghi"] else "• ") + f"{kq['tep']}: {kq['ly_do']}")
        for x in kq["loi"]:
            print(f"  • {x}")
    return 2 if kq["loi"] else 0


if __name__ == "__main__":
    sys.exit(main())
