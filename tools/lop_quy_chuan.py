#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""LỚP QUY CHUẨN (Regulatory Layer) — gắn chặt hệ nghiên cứu G0–G10 với chuẩn quốc tế và văn bản pháp quy (03/12/2026).

VÌ SAO CÓ
=========
Bác sĩ yêu cầu 03/12/2026: «… Regulatory Layer (gắn chặt với các chuẩn quốc tế).» Đo trước khi xây: chuẩn được trích
RẢI RÁC — 10 cổng khai `STANDARDS_BASIS` riêng, G6 không khai gì; điều khoản (Helsinki §26, TT43 Điều 7 khoản 1 điểm b,
Luật 91/2025 Điều 23 khoản 1, WHO TRDS mục 19, 21 CFR Part 11 §11.10(e)…) nằm trong mã của nhiều công cụ nhưng không
có MỘT sổ nào cho biết hệ cam kết tuân thủ chuẩn nào, phiên bản nào, rà nguồn chính thức lúc nào, và điều khoản nào
được chốt nào thi hành. Trích dẫn đổi trong mã (nâng phiên bản, thêm điều khoản) không ai đối chiếu.

LÀM GÌ — bảy phép đo, mỗi phép có kết quả riêng
================================================
  Q1 Cơ sở chuẩn của TỪNG cổng G0–G10: cổng phải khai `STANDARDS_BASIS`; mỗi mục có tên chuẩn và truy được nguồn
     (url https · PMID · DOI). Cổng không khai ⇒ lỗi; mục không truy được ⇒ lỗi.
  Q2 Sổ quy chuẩn `config/lop_quy_chuan.json` hợp lệ: mỗi chuẩn có mã, tên, phiên bản, nguồn chính thức (hoặc ghi rõ
     vì sao chưa có), cổng áp dụng.
  Q3 Truy nguyên điều khoản ↔ mã: quét mã `tools/*.py` tìm trích dẫn cấp điều khoản; điều khoản có trong mã mà sổ
     chưa đăng ký ⇒ «mồ côi»; điều khoản đã đăng ký mà không còn trong mã công cụ nào ⇒ «mất chốt». Mỗi điều khoản ghi
     MỨC truy nguyên: «thi_hanh» (có trong hằng chuỗi mà công cụ phát ra) hay chỉ «chu_thich» (chú thích/docstring —
     vd danh mục WHO TRDS được thi hành bằng bảng mục số nên chú thích là chỗ duy nhất ghi số mục). Mức chỉ để báo
     cáo; không bao giờ suy «đạt chuẩn» từ việc có trích dẫn. Từ 04/12/2026: văn bản pháp quy Việt Nam (Thông tư
     43/2024, Luật 91/2025, Nghị định 356/2025) được bắt CẢ CHUỖI điều khoản sau tiền tố (`chuoi_dieu_khoan`, quy ước
     mã ở chú thích trên `TIEN_TO_VN`), và hằng chuỗi nối ngầm qua nhiều dòng được quét như MỘT chuỗi — trước đó chỉ
     điều khoản đầu tiên của mỗi câu căn cứ được đối chiếu.
  Q4 Phiên bản khớp mã: chuỗi phiên bản khai trong sổ phải có trong chuỗi thi hành của tệp được khai (đổi phiên bản
     trong mã mà không sửa sổ, hay ngược lại ⇒ lệch).
  Q5 Rà soát nguồn chính thức: `ngay_ra_soat` trong hạn `han_ra_soat_ngay`; chưa rà (null) hoặc quá hạn ⇒ việc của
     hệ (đọc lại nguồn chính thức, ghi ngày + căn cứ). Không bao giờ ghi ngày rà soát khi chưa đọc được nguồn.
  Q6 Sổ ↔ cơ sở chuẩn của cổng, HAI CHIỀU: mỗi chuẩn khai mẫu `khop_co_so` (regex trên tên chuẩn trong
     `STANDARDS_BASIS`); cổng khai chuẩn đó mà sổ chưa gắn cổng ⇒ lỗi; sổ gắn cổng mà cổng không khai ⇒ lỗi. Đo
     03/12/2026 trước khi có Q6: sổ gắn Helsinki cho G1, CIOMS cho G2, Part 11/Annex 11 cho G5 mà cổng không khai; còn
     G0/G7/G10 khai ICMJE, G10 khai ICH E6(R3) + WHO TRDS, G1 khai E6(R3) Annex 2 mà sổ không gắn — hai nguồn trôi
     lệch nhau, không chỗ nào báo.
  Q7 Căn cứ nguyên tắc cổng ↔ sổ ↔ cổng (06/12/2026): mỗi nguyên tắc ở `config/nguyen_tac_cong.json` (bộ bác sĩ duyệt
     30/11 — chỉ ĐỌC) ghi `can_cu` là chuẩn quốc tế; tách `can_cu` thành mảnh (dấu «;» và « + » ngoài ngoặc), mỗi mảnh
     phải khớp `khop_can_cu` của ÍT NHẤT một chuẩn trong sổ, trừ căn cứ nội bộ đúng mẫu `can_cu_noi_bo` của sổ (Nguyên
     tắc tổng của bác sĩ). MỌI chuẩn mà mảnh khớp phải gắn cổng của nguyên tắc trong `ap_dung_cong` — cộng với Q6
     (sổ gắn cổng ⇔ cổng khai trong `STANDARDS_BASIS`) thành chuỗi khép kín: nguyên tắc viện dẫn chuẩn nào thì cổng
     đó phải khai chuẩn đó, có nguồn truy được (Q1), có rà soát (Q5). Đo 06/12/2026 trước khi có Q7: căn cứ của 57
     nguyên tắc viện dẫn 22 chuẩn không có trong sổ (SPIRIT 2025, CONSORT 2025, STROBE, STARD, TRIPOD+AI, PRISMA,
     ICH E8(R1), ICH E9, TOP 2025, Singapore Statement, SAMPL…) và 53 cặp (chuẩn, cổng) chưa khai trong
     `STANDARDS_BASIS` — Q1–Q6 vẫn xanh vì chúng chỉ nhìn những gì sổ đã biết. Nguyên tắc xuyên cổng chỉ kiểm mảnh.

Mã thoát (khớp `ma_thoat` trong JSON): 0 mọi phép đo đạt · 1 có phát hiện cần sửa (lỗi hoặc việc rà soát) ·
2 chưa đo được (thiếu sổ, không đọc được mã nguồn, không nạp được cổng) mà không có phát hiện loại 1.
Ranh giới: chỉ đọc; không sửa chuẩn, không đổi cổng, không ký. Đầu ra không phải ý kiến pháp lý — Cần bác sĩ kiểm chứng.

Dùng:  python3 tools/lop_quy_chuan.py kiem [--json]
       python3 tools/lop_quy_chuan.py can-cu [--json]   # bảng mảnh căn cứ của từng nguyên tắc → chuẩn khớp
       python3 tools/lop_quy_chuan.py quet            # liệt kê mọi trích dẫn điều khoản tìm thấy trong mã
Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import argparse
import ast
import datetime as dt
import importlib
import io
import json
import re
import sys
import tokenize
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Set, Tuple

REPO = Path(__file__).resolve().parents[1]
if str(REPO / "tools") not in sys.path:
    sys.path.insert(0, str(REPO / "tools"))

TEP_SO = REPO / "config" / "lop_quy_chuan.json"
TEP_NGUYEN_TAC = REPO / "config" / "nguyen_tac_cong.json"
SCHEMA = "ebm.lop_quy_chuan/1"
SCHEMA_KQ = "ebm.lop_quy_chuan_ket_qua/1"
DAT, LOI, VIEC, KHONG_DO = "DAT", "LOI", "CAN_RA_SOAT", "KHONG_DO_DUOC"
CONG = tuple(f"G{i}" for i in range(11))
_BO_QUA = {"lop_quy_chuan.py"}  # chính công cụ này chứa mẫu nhận dạng — không phải trích dẫn

# Mẫu nhận dạng trích dẫn cấp điều khoản theo từng chuẩn quốc tế. Nhóm bắt ⇒ mã điều khoản chuẩn hoá.
_SO_DS = r"\d+(?:\s*(?:,|/|và)\s*§?\s*\d+)*"
MAU: Dict[str, List[re.Pattern]] = {
    "HELSINKI-2024": [re.compile(r"(?:Helsinki|DoH)[^\n§]{0,60}?§\s*(" + _SO_DS + ")")],
    "CIOMS-2016": [re.compile(r"CIOMS[^\n]{0,30}?(?:Hướng dẫn|Guideline)\s*(" + _SO_DS + ")")],
    "WHO-TRDS-1.3.1": [re.compile(r"TRDS[^\n]{0,20}?(?:mục|items?)\s*(" + _SO_DS + ")")],
    "CFR-21-PART-11": [re.compile(r"Part\s*11\s*§\s*(11\.\d+(?:\([a-z]\))?)")],
    "EU-GMP-ANNEX-11": [re.compile(r"Annex\s*11\s*§\s*(\d+)")],
    "ICH-E6R3": [re.compile(r"E6\(R3\)[\s,]{0,3}(?:mục|section|§)\s*(\d+(?:\.\d+)*)")],
    "ICH-E9R1": [re.compile(r"E9\(R1\)[\s,]{0,3}(?:mục|section|§)\s*([A-Z](?:\.\d+)+|\d+(?:\.\d+)*)")],
}
_TACH_SO = re.compile(r"\d+")


def _ma_dieu(ma_chuan: str, m: re.Match) -> List[str]:
    """Chuẩn hoá nhóm bắt thành danh sách mã điều khoản."""
    nhom = [g for g in m.groups() if g]
    if ma_chuan in ("HELSINKI-2024", "CIOMS-2016", "WHO-TRDS-1.3.1"):
        return _TACH_SO.findall(nhom[0])
    return [".".join(nhom)]


# Văn bản pháp quy Việt Nam — bắt CẢ CHUỖI điều khoản (04/12/2026). Một câu căn cứ thường trích nhiều điều khoản nối
# tiếp sau MỘT tiền tố văn bản: «Thông tư 43/2024/TT-BYT, Điều 7 khoản 1 điểm a; Điều 18 khoản 2 điểm a–đ; Phụ lục I
# mục 6 khoản 4 và 5». Mẫu cũ (một «Điều» mỗi lần khớp tiền tố) chỉ bắt điều khoản ĐẦU TIÊN — phần còn lại lọt qua Q3.
# Bộ phân tích đi tiếp qua dấu nối «;» «,» «và» «·» (cho phép một chú giải trong ngoặc đứng trước dấu nối) và dừng ở
# chữ đầu tiên không phải điều khoản — nên «…; Luật 91/2025 Điều 23» không bị tính cho Thông tư 43.
# QUY ƯỚC MÃ: «Điều N» ⇒ «N» · «khoản K» ⇒ «N.K» · «điểm x» ⇒ «N.K.x» · viết tắt «Điều 7.1b» ⇒ «7.1.b» · «Phụ lục I
# mục 6 khoản 3» ⇒ «PL-I.6.3». DẢI được TÁCH thành từng phần tử: «khoản 2–3» ⇒ N.2 và N.3; «điểm a–đ» ⇒ a, b, c, d, đ
# theo thứ tự chữ cái đặt tên điểm của văn bản quy phạm pháp luật (không có f, j, w, z); «Phụ lục I–VI» ⇒ PL-I…PL-VI.
# Dải không hợp lệ (đầu sau cuối, chữ ngoài bảng) ⇒ chỉ ghi hai đầu, không suy phần tử giữa.
TIEN_TO_VN: Dict[str, re.Pattern] = {
    "TT-43-2024-BYT": re.compile(r"(?:TT|Thông tư)\s*(?:số\s*)?43/2024(?:/TT-BYT)?"),
    "LUAT-91-2025": re.compile(r"Luật\s*(?:số\s*)?91/2025(?:/QH15)?"),
    "ND-356-2025": re.compile(r"(?:Nghị định|NĐ)\s*(?:số\s*)?356/2025(?:/NĐ-CP)?"),
}
_VB_KHAC = r"(?:Thông tư|TT|Luật|Nghị định|NĐ|Quyết định|QĐ)\s*(?:số\s*)?\d+/\d{4}"
# Khoảng từ tiền tố tới điều khoản đầu tiên: ≤ 40 ký tự (được qua MỘT chỗ xuống dòng của docstring/chuỗi dài — tiền
# tố cuối dòng, điều khoản đầu dòng sau), không vượt qua tiền tố của văn bản KHÁC.
_KHE_DAU = re.compile(r"(?:(?!" + _VB_KHAC + r")[^\n]){0,40}?(?:\n\s*)?(?=Điều\s*\d|Phụ lục\s*[IVXLC])")
_CHU_DIEM = "abcdđeghiklmnopqrstuvxy"
_DIEM = r"[a-zđ](?![^\W\d_])"
_NOI_DAI = r"\s*(?:,|và|–|—|-|đến)\s*"
_RX_DIEU = re.compile(r"Điều\s*(\d+)(?:\.(\d+)(?:\.?(" + _DIEM + r"))?)?")
_RX_PL = re.compile(r"Phụ lục\s*([IVXLC]+)(?![^\W\d_])(?:\s*(?:–|—|-|đến)\s*([IVXLC]+)(?![^\W\d_]))?"
                    r"(?:\s*mục\s*(\d+))?")
_RX_KHOAN = re.compile(r"\s*khoản\s*(\d+(?:" + _NOI_DAI + r"\d+(?!\d|/|\.\d))*)")
_RX_DIEM = re.compile(r"\s*điểm\s*(" + _DIEM + r"(?:" + _NOI_DAI + _DIEM + r")*)")
_RX_NOI = re.compile(r"\s*(?:\([^()\n]{0,160}\)\s*)?(?:;|,|và|·)\s*")
_LA_MA = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100}


def _so_la_ma(s: str) -> int:
    """«IV» ⇒ 4. Chuỗi La Mã không hợp lệ ⇒ 0."""
    tong = 0
    for i, c in enumerate(s):
        v = _LA_MA.get(c, 0)
        tong += -v if i + 1 < len(s) and _LA_MA.get(s[i + 1], 0) > v else v
    return tong if s and tong > 0 else 0


def _la_ma(n: int) -> str:
    bang = ((100, "C"), (90, "XC"), (50, "L"), (40, "XL"), (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I"))
    ra = ""
    for v, k in bang:
        while n >= v:
            ra, n = ra + k, n - v
    return ra


def _tach_dai(ds: str, la_chu: bool) -> List[str]:
    """«2–3» ⇒ [2, 3] · «a–đ» ⇒ [a, b, c, d, đ] · «4 và 5» ⇒ [4, 5]; dải không hợp lệ ⇒ chỉ hai đầu."""
    phan = re.split(r"\s*(,|và|–|—|-|đến)\s*", ds.strip())
    ra = [phan[0]]
    for i in range(1, len(phan) - 1, 2):
        noi, cuoi = phan[i], phan[i + 1]
        dau = ra[-1]
        if noi not in (",", "và"):
            if la_chu and dau in _CHU_DIEM and cuoi in _CHU_DIEM and _CHU_DIEM.index(dau) < _CHU_DIEM.index(cuoi):
                ra += list(_CHU_DIEM[_CHU_DIEM.index(dau) + 1:_CHU_DIEM.index(cuoi)])
            elif not la_chu and dau.isdigit() and cuoi.isdigit() and int(dau) < int(cuoi) <= int(dau) + 30:
                ra += [str(k) for k in range(int(dau) + 1, int(cuoi))]
        ra.append(cuoi)
    return list(dict.fromkeys(ra))


def chuoi_dieu_khoan(tien_to: re.Pattern, chuoi: str) -> List[str]:
    """Mọi mã điều khoản trích sau MỖI lần xuất hiện tiền tố văn bản trong `chuoi` (xem QUY ƯỚC MÃ ở trên)."""
    ra: List[str] = []
    for mt in tien_to.finditer(chuoi):
        k = _KHE_DAU.match(chuoi, mt.end())
        if not k:
            continue
        vt, goc, khoan = k.end(), "", [""]  # goc: «N» (điều) hoặc «PL-I.6» (phụ lục); khoan: khoản đang mở
        while True:
            m = _RX_DIEU.match(chuoi, vt)
            p = None if m else _RX_PL.match(chuoi, vt)
            if m:
                goc, khoan, vt = m.group(1), [m.group(2) or ""], m.end()
                diem = [m.group(3)] if m.group(3) else []
            elif p:
                dau = _so_la_ma(p.group(1))
                cuoi = _so_la_ma(p.group(2) or "") if p.group(2) else dau
                pl = [_la_ma(n) for n in range(dau, cuoi + 1)] if 0 < dau < cuoi <= dau + 20 else \
                    [x for x in (p.group(1), p.group(2)) if x]
                if len(pl) > 1:  # «Phụ lục I–VI …»: mục/khoản theo sau không gán được cho MỘT phụ lục ⇒ dừng
                    ra += [f"PL-{x}" for x in pl]
                    break
                goc = f"PL-{pl[0]}" + (f".{p.group(3)}" if p.group(3) else "")
                khoan, diem, vt = [""], [], p.end()
            elif goc and chuoi.startswith(("khoản", "điểm"), vt):
                diem = []  # khoản/điểm nối tiếp kế thừa điều (hoặc phụ lục) đang mở
            else:
                break
            mk = _RX_KHOAN.match(chuoi, vt)
            if mk:
                khoan, vt = _tach_dai(mk.group(1), False), mk.end()
            md = _RX_DIEM.match(chuoi, vt) if khoan != [""] else None
            if md:
                diem, vt = _tach_dai(md.group(1), True), md.end()
            for kh in khoan:
                if not kh:
                    ra.append(goc)
                elif diem:
                    ra += [f"{goc}.{kh}.{d}" for d in diem]
                else:
                    ra.append(f"{goc}.{kh}")
            n = _RX_NOI.match(chuoi, vt)
            if not n:
                break
            vt = n.end()
    return list(dict.fromkeys(x for x in ra if x))


# ───────────────────────────────────────────────────────────────────────────── quét mã
def _doan_thi_hanh(nguon: str) -> Tuple[List[Tuple[int, str]], List[Tuple[int, str]]]:
    """(chuỗi THI HÀNH, chú thích + docstring) kèm số dòng. Lỗi cú pháp ⇒ cả tệp coi là chú thích (không làm xanh).

    Chuỗi lấy từ cây cú pháp (04/12/2026), không từ từng token: hằng chuỗi viết bằng phép NỐI NGẦM qua nhiều dòng
    («…Điều 19 khoản 2;» « Phụ lục I mục 6 khoản 3.») là MỘT giá trị — trước đây mỗi mảnh là một token riêng nên điều
    khoản ở mảnh sau tiền tố văn bản không bao giờ được quét. Phần chữ của f-string là các hằng chuỗi con của nó.
    """
    try:
        cay = ast.parse(nguon)
    except SyntaxError:
        return [], [(1, nguon)]
    doc: Set[int] = set()
    for nut in ast.walk(cay):
        if isinstance(nut, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and nut.body:
            dau = nut.body[0]
            if isinstance(dau, ast.Expr) and isinstance(dau.value, ast.Constant) and isinstance(dau.value.value, str):
                doc.add(id(dau.value))
    thi_hanh: List[Tuple[int, str]] = []
    chu_thich: List[Tuple[int, str]] = []
    for nut in ast.walk(cay):
        if isinstance(nut, ast.Constant) and isinstance(nut.value, str):
            (chu_thich if id(nut) in doc else thi_hanh).append((nut.lineno, nut.value))
    try:
        for tk in tokenize.generate_tokens(io.StringIO(nguon).readline):
            if tk.type == tokenize.COMMENT:
                chu_thich.append((tk.start[0], tk.string))
    except (tokenize.TokenError, IndentationError):
        return [], [(1, nguon)]
    return sorted(thi_hanh), sorted(chu_thich)


def quet(thu_muc: Path = REPO / "tools") -> Dict[str, Dict[str, Dict[str, List[str]]]]:
    """{chuẩn: {điều khoản: {"thi_hanh": [tệp:dòng…], "chu_thich": [tệp:dòng…]}}} trên mọi tools/*.py (trừ test)."""
    ra: Dict[str, Dict[str, Dict[str, List[str]]]] = {}
    for p in sorted(Path(thu_muc).glob("*.py")):
        if p.name in _BO_QUA or p.name.startswith("test_"):
            continue
        try:
            nguon = p.read_text(encoding="utf-8")
        except OSError:
            continue
        th, ct = _doan_thi_hanh(nguon)
        for loai, ds in (("thi_hanh", th), ("chu_thich", ct)):
            for dong, chuoi in ds:
                tim: List[Tuple[str, str]] = [(ma, dk) for ma, mau in MAU.items() for rx in mau
                                              for m in rx.finditer(chuoi) for dk in _ma_dieu(ma, m)]
                tim += [(ma, dk) for ma, tt in TIEN_TO_VN.items() for dk in chuoi_dieu_khoan(tt, chuoi)]
                for ma, dk in tim:
                    o = ra.setdefault(ma, {}).setdefault(dk, {"thi_hanh": [], "chu_thich": []})
                    o[loai].append(f"tools/{p.name}:{dong}")
    return ra


# ───────────────────────────────────────────────────────────────────────────── các phép đo
def _ket(ma: str, ten: str, loi: List[str], viec: Optional[List[str]] = None, khong_do: Optional[List[str]] = None,
         lenh: str = "") -> Dict[str, Any]:
    viec, khong_do = viec or [], khong_do or []
    tt = LOI if loi else (VIEC if viec else (KHONG_DO if khong_do else DAT))
    return {"ma": ma, "ten": ten, "trang_thai": tt, "chi_tiet": loi + viec + khong_do, "lenh": lenh}


def _truy_duoc(x: Any) -> bool:
    if not hasattr(x, "get"):
        return False
    url, pmid, doi = str(x.get("url") or ""), str(x.get("pmid") or ""), str(x.get("doi") or "")
    return url.startswith("https://") or pmid.isdigit() or doi.startswith("10.")


def do_q1(nap: Any = importlib.import_module) -> Dict[str, Any]:
    """Q1 — cơ sở chuẩn của từng cổng."""
    loi: List[str] = []
    khong: List[str] = []
    for i in range(11):
        ten = f"g{i}_quality_gate"
        try:
            m = nap(ten)
        except Exception as e:  # noqa: BLE001 — cổng không nạp được là «chưa đo được», không phải «đạt»
            khong.append(f"G{i}: không nạp được {ten} ({type(e).__name__})")
            continue
        cs = getattr(m, "STANDARDS_BASIS", None) or getattr(m, "_STANDARDS_BASIS", None)
        if not cs:
            loi.append(f"G{i}: cổng chưa khai cơ sở chuẩn (STANDARDS_BASIS)")
            continue
        for x in cs:
            if not (hasattr(x, "get") and str(x.get("standard") or "").strip()):
                loi.append(f"G{i}: mục cơ sở chuẩn không có tên chuẩn")
            elif not _truy_duoc(x):
                loi.append(f"G{i}: «{str(x.get('standard'))[:70]}» không truy được nguồn (url https/PMID/DOI)")
    return _ket("Q1", "Cơ sở chuẩn của từng cổng truy được nguồn", loi, khong_do=khong,
                lenh="tools/gN_quality_gate.py::STANDARDS_BASIS")


def do_q2(so: Any) -> Dict[str, Any]:
    """Q2 — sổ quy chuẩn hợp lệ."""
    loi: List[str] = []
    ma_gap: Set[str] = set()
    for c in so.get("chuan") or []:
        ma = str(c.get("ma") or "")
        if not ma or ma in ma_gap:
            loi.append(f"chuẩn thiếu mã hoặc trùng mã «{ma}»")
        ma_gap.add(ma)
        for k in ("ten", "phien_ban"):
            if not str(c.get(k) or "").strip():
                loi.append(f"{ma}: thiếu «{k}»")
        nguon = str(c.get("nguon") or "")
        if not (nguon.startswith("https://") or str(c.get("ly_do_chua_co_nguon") or "").strip()):
            loi.append(f"{ma}: thiếu nguồn chính thức (https) và không ghi lý do")
        cong = c.get("ap_dung_cong") or []
        if not cong or any(g not in CONG for g in cong):
            loi.append(f"{ma}: «ap_dung_cong» phải là danh sách cổng G0–G10")
    if not so.get("chuan"):
        loi.append("sổ không có chuẩn nào")
    return _ket("Q2", "Sổ quy chuẩn hợp lệ", loi, lenh="config/lop_quy_chuan.json")


def do_q3(so: Any, ket_quet: Dict[str, Dict[str, Dict[str, List[str]]]]) -> Dict[str, Any]:
    """Q3 — điều khoản trong mã ↔ sổ ↔ chốt thi hành."""
    loi: List[str] = []
    dk_so = {str(c.get("ma")): {str(d) for d in c.get("dieu_khoan") or []} for c in so.get("chuan") or []}
    for ma, ds in sorted(ket_quet.items()):
        for dk in sorted(ds):
            if dk not in dk_so.get(ma, set()):
                vt = (ds[dk]["thi_hanh"] + ds[dk]["chu_thich"])[0]
                loi.append(f"{ma} {dk}: trích dẫn trong mã ({vt}) nhưng sổ chưa đăng ký — mồ côi")
    for ma, ds in sorted(dk_so.items()):
        for dk in sorted(ds):
            o = (ket_quet.get(ma) or {}).get(dk)
            if not o:
                loi.append(f"{ma} {dk}: đã đăng ký nhưng không còn trong mã công cụ nào — mất chốt")
    kq = _ket("Q3", "Điều khoản ↔ mã", loi, lenh="python3 tools/lop_quy_chuan.py quet")
    kq["muc"] = {"thi_hanh": sum(1 for ds in ket_quet.values() for o in ds.values() if o["thi_hanh"]),
                 "chi_chu_thich": sum(1 for ds in ket_quet.values() for o in ds.values() if not o["thi_hanh"])}
    return kq


def do_q4(so: Any, repo: Path = REPO) -> Dict[str, Any]:
    """Q4 — chuỗi phiên bản khai trong sổ có trong chuỗi thi hành của tệp được khai."""
    loi: List[str] = []
    khong: List[str] = []
    for c in so.get("chuan") or []:
        ds = c.get("phien_ban_trong_ma") or []
        if not ds:
            loi.append(f"{c.get('ma')}: chưa khai phiên bản trong mã (phien_ban_trong_ma)")
        for x in ds:
            p = repo / str(x.get("tep") or "")
            try:
                th, _ = _doan_thi_hanh(p.read_text(encoding="utf-8"))
            except OSError:
                khong.append(f"{c.get('ma')}: không đọc được {x.get('tep')}")
                continue
            if not any(str(x.get("chuoi")) in s for _, s in th):
                loi.append(f"{c.get('ma')}: phiên bản «{x.get('chuoi')}» không còn trong chuỗi thi hành của "
                           f"{x.get('tep')} — sổ và mã lệch")
    return _ket("Q4", "Phiên bản chuẩn khớp mã", loi, khong_do=khong, lenh="config/lop_quy_chuan.json")


def do_q5(so: Any, bay_gio: dt.date) -> Dict[str, Any]:
    """Q5 — rà soát nguồn chính thức trong hạn."""
    han = int(so.get("han_ra_soat_ngay") or 365)
    viec: List[str] = []
    for c in so.get("chuan") or []:
        ngay = c.get("ngay_ra_soat")
        if not ngay:
            viec.append(f"{c.get('ma')}: chưa rà soát nguồn chính thức"
                        + (f" — {c['ghi_chu_ra_soat']}" if c.get("ghi_chu_ra_soat") else ""))
            continue
        try:
            tuoi = (bay_gio - dt.date.fromisoformat(str(ngay))).days
        except ValueError:
            viec.append(f"{c.get('ma')}: ngày rà soát sai định dạng «{ngay}»")
            continue
        if tuoi > han:
            viec.append(f"{c.get('ma')}: rà soát lần cuối {ngay} ({tuoi} ngày, hạn {han}) — rà lại nguồn chính thức")
        elif not str(c.get("can_cu_ra_soat") or "").strip():
            viec.append(f"{c.get('ma')}: có ngày rà soát nhưng thiếu căn cứ (đã đọc gì, thấy phiên bản nào)")
    return _ket("Q5", "Rà soát nguồn chính thức trong hạn", [], viec=viec, lenh="config/lop_quy_chuan.json")


def do_q6(so: Any, nap: Any = importlib.import_module) -> Dict[str, Any]:
    """Q6 — sổ quy chuẩn ↔ `STANDARDS_BASIS` của từng cổng, hai chiều."""
    loi: List[str] = []
    khong: List[str] = []
    ten_cong: Dict[str, List[str]] = {}
    for i in range(11):
        try:
            m = nap(f"g{i}_quality_gate")
        except Exception as e:  # noqa: BLE001 — cổng không nạp được ⇒ chiều đó chưa đo được, không phải «khớp»
            khong.append(f"G{i}: không nạp được g{i}_quality_gate ({type(e).__name__})")
            continue
        cs = getattr(m, "STANDARDS_BASIS", None) or getattr(m, "_STANDARDS_BASIS", None) or []
        ten_cong[f"G{i}"] = [str(x.get("standard") or "") for x in cs if hasattr(x, "get")]
    for c in so.get("chuan") or []:
        ma = str(c.get("ma"))
        try:
            rx = re.compile(str(c.get("khop_co_so") or ""))
        except re.error:
            loi.append(f"{ma}: «khop_co_so» không phải regex hợp lệ")
            continue
        if not str(c.get("khop_co_so") or "").strip():
            loi.append(f"{ma}: chưa khai «khop_co_so» — không đối chiếu được với cơ sở chuẩn của cổng")
            continue
        co = {g for g, ds in ten_cong.items() if any(rx.search(t) for t in ds)}
        gan = {str(g) for g in c.get("ap_dung_cong") or []}
        for g in sorted(co - gan, key=lambda x: int(x[1:])):
            loi.append(f"{ma}: cổng {g} khai chuẩn này trong STANDARDS_BASIS nhưng sổ chưa gắn {g}")
        for g in sorted((gan - co) & set(ten_cong), key=lambda x: int(x[1:])):
            loi.append(f"{ma}: sổ gắn {g} nhưng cổng {g} không khai chuẩn này trong STANDARDS_BASIS")
    return _ket("Q6", "Sổ ↔ cơ sở chuẩn của cổng (hai chiều)", loi, khong_do=khong,
                lenh="config/lop_quy_chuan.json::ap_dung_cong ↔ tools/gN_quality_gate.py::STANDARDS_BASIS")


def tach_can_cu(s: str) -> List[str]:
    """«A (x; y); B + C» ⇒ [«A (x; y)», «B», «C»]: tách ở «;» và « + » NẰM NGOÀI ngoặc (giữ chú giải trong ngoặc).

    «TRIPOD+AI» không bị tách (dấu cộng không có khoảng trắng hai bên)."""
    ra: List[str] = []
    buf: List[str] = []
    sau, i = 0, 0
    while i < len(s):
        c = s[i]
        sau += 1 if c == "(" else (-1 if c == ")" else 0)
        if sau <= 0 and (c == ";" or s.startswith(" + ", i)):
            ra.append("".join(buf).strip())
            buf, i = [], i + (3 if c == " " else 1)
            continue
        buf.append(c)
        i += 1
    ra.append("".join(buf).strip())
    return [x for x in ra if x]


def bang_can_cu(so: Any, nguyen_tac: Any) -> Tuple[List[Dict[str, Any]], List[str]]:
    """([{nguyên tắc, cổng, mảnh, chuẩn khớp, nội bộ}], lỗi mẫu). Cổng = None với nguyên tắc xuyên cổng."""
    loi: List[str] = []
    mau: List[Tuple[str, re.Pattern]] = []
    for c in so.get("chuan") or []:
        ma, rx = str(c.get("ma")), str(c.get("khop_can_cu") or "")
        if not rx.strip():
            loi.append(f"{ma}: chưa khai «khop_can_cu» — không nhận ra được khi nguyên tắc viện dẫn chuẩn này")
            continue
        try:
            mau.append((ma, re.compile(rx)))
        except re.error:
            loi.append(f"{ma}: «khop_can_cu» không phải regex hợp lệ")
    nb = (so.get("can_cu_noi_bo") or {}).get("mau") if isinstance(so.get("can_cu_noi_bo"), dict) else None
    try:
        rx_nb = re.compile(str(nb)) if nb else None
    except re.error:
        loi.append("«can_cu_noi_bo.mau» không phải regex hợp lệ")
        rx_nb = None
    dong: List[Dict[str, Any]] = []
    ds = [(g, x) for g, xs in (nguyen_tac.get("cong") or {}).items() for x in xs or []]
    ds += [(None, x) for x in nguyen_tac.get("nguyen_tac_xuyen_cong") or []]
    for g, x in ds:
        for m in tach_can_cu(str(x.get("can_cu") or "")):
            dong.append({"nguyen_tac": str(x.get("ma")), "cong": g, "manh": m,
                         "chuan": [ma for ma, rx in mau if rx.search(m)],
                         "noi_bo": bool(rx_nb and rx_nb.search(m))})
    return dong, loi


def do_q7(so: Any, nguyen_tac: Any) -> Dict[str, Any]:
    """Q7 — căn cứ của từng nguyên tắc cổng phải là chuẩn có trong sổ VÀ sổ gắn đúng cổng của nguyên tắc."""
    ten = "Căn cứ nguyên tắc cổng ↔ sổ ↔ cổng"
    lenh = "config/nguyen_tac_cong.json::can_cu ↔ config/lop_quy_chuan.json::khop_can_cu/ap_dung_cong"
    if not isinstance(nguyen_tac, dict) or not nguyen_tac.get("cong"):
        return _ket("Q7", ten, [], khong_do=["không đọc được bộ nguyên tắc cổng (config/nguyen_tac_cong.json)"],
                    lenh=lenh)
    dong, loi = bang_can_cu(so, nguyen_tac)
    gan = {str(c.get("ma")): {str(g) for g in c.get("ap_dung_cong") or []} for c in so.get("chuan") or []}
    for d in dong:
        if not d["chuan"] and not d["noi_bo"]:
            loi.append(f"{d['nguyen_tac']}: căn cứ «{d['manh'][:80]}» không khớp chuẩn nào trong sổ — thêm chuẩn "
                       "(nguồn đã đọc, rà soát) hoặc sửa mẫu khop_can_cu")
            continue
        if d["cong"] is None:
            continue
        for ma in d["chuan"]:
            if d["cong"] not in gan.get(ma, set()):
                loi.append(f"{d['nguyen_tac']}: viện dẫn {ma} nhưng sổ chưa gắn {d['cong']} — cổng {d['cong']} phải "
                           "khai chuẩn này trong STANDARDS_BASIS (Q6) và sổ gắn cổng")
    kq = _ket("Q7", ten, list(dict.fromkeys(loi)), lenh=lenh)
    kq["so_manh"] = len(dong)
    return kq


def kiem(repo: Path = REPO, *, so: Any = None, ket_quet: Any = None, nap: Any = importlib.import_module,
         bay_gio: Optional[dt.date] = None, nguyen_tac: Any = None) -> Dict[str, Any]:
    """Chạy Q1–Q7. Sổ hỏng ⇒ Q2–Q7 «chưa đo được», không bao giờ đạt. Thiếu bộ nguyên tắc ⇒ Q7 «chưa đo được»."""
    hom_nay = bay_gio or dt.date.today()
    if nguyen_tac is None:
        try:
            nguyen_tac = json.loads((repo / "config" / "nguyen_tac_cong.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            nguyen_tac = None
    if so is None:
        try:
            so = json.loads((repo / "config" / "lop_quy_chuan.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            so = None
    ds = [do_q1(nap)]
    if not isinstance(so, dict) or so.get("schema") != SCHEMA:
        ly = [f"không đọc được sổ quy chuẩn (schema {SCHEMA})"]
        ds += [_ket(q, t, [], khong_do=ly) for q, t in (("Q2", "Sổ quy chuẩn hợp lệ"),
                                                         ("Q3", "Điều khoản ↔ mã"),
                                                         ("Q4", "Phiên bản chuẩn khớp mã"),
                                                         ("Q5", "Rà soát nguồn chính thức trong hạn"),
                                                         ("Q6", "Sổ ↔ cơ sở chuẩn của cổng (hai chiều)"),
                                                         ("Q7", "Căn cứ nguyên tắc cổng ↔ sổ ↔ cổng"))]
    else:
        ds += [do_q2(so), do_q3(so, quet(repo / "tools") if ket_quet is None else ket_quet), do_q4(so, repo),
               do_q5(so, hom_nay), do_q6(so, nap), do_q7(so, nguyen_tac)]
    tong = {k: sum(1 for x in ds if x["trang_thai"] == k) for k in (DAT, LOI, VIEC, KHONG_DO)}
    ma = 1 if tong[LOI] or tong[VIEC] else (2 if tong[KHONG_DO] else 0)
    return {"schema": SCHEMA_KQ, "ngay": hom_nay.isoformat(), "phep_do": ds, "tong": tong,
            "so_chuan": len((so or {}).get("chuan") or []) if isinstance(so, dict) else 0, "ma_thoat": ma}


_NHAN = {DAT: "🟢 đạt", LOI: "🔴 lỗi", VIEC: "🤖 cần rà soát", KHONG_DO: "⚪ chưa đo được"}


def bao_cao_md(kq: Dict[str, Any]) -> str:
    d = [f"# Lớp quy chuẩn — {kq.get('ngay')} ({kq.get('so_chuan')} chuẩn trong sổ)", ""]
    for x in kq["phep_do"]:
        d.append(f"## {x['ma']} {x['ten']} — {_NHAN[x['trang_thai']]}")
        d += [f"- {c}" for c in x["chi_tiet"]]
        d.append("")
    d.append("Đầu ra không phải ý kiến pháp lý; ⚪ không bao giờ là đạt. Cần bác sĩ kiểm chứng.")
    return "\n".join(d)


def _in_quet(kq: Dict[str, Dict[str, Dict[str, List[str]]]]) -> Iterable[str]:
    for ma, ds in sorted(kq.items()):
        for dk, o in sorted(ds.items()):
            yield f"{ma} {dk}: thi hành {len(o['thi_hanh'])} · chú thích {len(o['chu_thich'])} · " \
                  f"{(o['thi_hanh'] + o['chu_thich'])[0]}"


def main(argv: Optional[List[str]] = None) -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
    except (AttributeError, ValueError):
        pass
    ap = argparse.ArgumentParser(description="Lớp quy chuẩn — chuẩn quốc tế ↔ cổng ↔ chốt thi hành")
    sub = ap.add_subparsers(dest="lenh", required=True)
    k = sub.add_parser("kiem")
    k.add_argument("--json", action="store_true")
    q = sub.add_parser("quet")
    q.add_argument("--json", action="store_true")
    cc = sub.add_parser("can-cu")
    cc.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    if a.lenh == "can-cu":
        try:
            so_cc = json.loads(TEP_SO.read_text(encoding="utf-8"))
            nt_cc = json.loads(TEP_NGUYEN_TAC.read_text(encoding="utf-8"))
        except (OSError, ValueError) as e:
            print(f"⚪ chưa đo được: {type(e).__name__}: {e}")
            return 2
        dong, _ = bang_can_cu(so_cc, nt_cc)
        if a.json:
            print(json.dumps(dong, ensure_ascii=False, indent=1))
        else:
            for d in dong:
                dich = ", ".join(d["chuan"]) or ("(căn cứ nội bộ)" if d["noi_bo"] else "⛔ KHÔNG KHỚP")
                print(f"{d['nguyen_tac']} [{d['cong'] or 'xuyên cổng'}] «{d['manh']}» → {dich}")
        return 0
    if a.lenh == "quet":
        kq_q = quet()
        print(json.dumps(kq_q, ensure_ascii=False, indent=1) if a.json else "\n".join(_in_quet(kq_q)))
        return 0
    kq = kiem()
    print(json.dumps(kq, ensure_ascii=False, indent=1) if a.json else bao_cao_md(kq))
    return kq["ma_thoat"]


if __name__ == "__main__":
    sys.exit(main())
