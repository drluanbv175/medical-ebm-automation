#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Dấu neo xuyên cổng: mỗi phân tích của đặc tả G6 gắn với ĐÚNG câu SAP (G4) và ĐÚNG định nghĩa biến (G3/G5) đã soát.

Vì sao có công cụ này (22/12/2026, lời bác sĩ: «đặc tả BTM lệch kế hoạch phân tích vấn đề này hay xảy ra mặc dù đã xây
dựng và báo cáo tất cả vấn đề phải đồng bộ xuyên cổng. Giải quyết đừng để các vấn đề đã sửa lại bị lặp đi lặp lại»):
trước đây đặc tả chỉ ghi MỘT mã băm của cả tệp SAP. SAP đổi một chữ ⇒ cả đặc tả «cũ»; người sửa thay mã băm mới bằng tay
là hết đỏ, không ai biết phân tích nào đã thật sự được soát lại theo câu SAP mới. Bộ biến đổi (G3 chuyển creatinin, UACR
sang form lặp) thì đặc tả không có dấu nào để đỏ. Nay mỗi phân tích giữ riêng:
  • các CÂU của SAP chứa cụm neo của nó (nguyên văn + băm);
  • băm định nghĩa từng BIẾN nó dùng, kể cả biến nguồn theo dây công thức;
  • băm chính mục đặc tả (tham số, vai, cụm neo);
và cả SAP giữ băm từng câu — câu mới/đổi mà không phân tích nào neo vào cũng phải được soát. Bản kế hoạch phân tích dẫn
xuất từ SAP để nộp (`KE_HOACH_PHAN_TICH_THONG_KE_<mã>.md`) phải khai ở `dan_xuat`.

Lưu ở `exports/<mã>/G6_NEO_XUYEN_CONG_<mã>.json` — TỆP RIÊNG, không nằm trong đặc tả, để đóng dấu không làm mất lời
duyệt của thống kê viên/PI khi nội dung đặc tả không đổi.

Lệnh:
  python tools/neo_xuyen_cong.py kiem --study <mã> [--json]     mã 0 khớp · 1 lệch · 2 không đo được
  python tools/neo_xuyen_cong.py kiem --tat-ca | --staged       mọi đề tài thật có đặc tả · đề tài có tệp đang stage
  python tools/neo_xuyen_cong.py ghi --study <mã> --khoi-tao --ly-do "<…>"          lập lần đầu
  python tools/neo_xuyen_cong.py ghi --study <mã> --da-soat <id,…,§5> --ly-do "<…>"  đóng dấu ĐÚNG mục đã soát
  python tools/neo_xuyen_cong.py ghi --study <mã> --dan-xuat <tệp> --ly-do "<…>"     bản dẫn xuất đã đồng bộ SAP

`ghi` không nhận «tất cả»: phải nêu tên từng mục đã soát; mục không lệch mà nêu tên ⇒ từ chối. `sha256_sap` của đặc tả
CHỈ được cập nhật ở đây, khi không còn mục nào lệch. Công cụ không duyệt thay thống kê viên/PI (`chay_sap_g6.py duyet`).
Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import subprocess
import sys
import unicodedata
from collections import Counter
from datetime import date
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

BASE = Path(__file__).resolve().parents[1]
if str(BASE / "tools") not in sys.path:
    sys.path.insert(0, str(BASE / "tools"))

import bien_phai_sinh as BPS  # noqa: E402
import hop_dong_sap as HD  # noqa: E402

SCHEMA = "neo_xuyen_cong/v1"
TEP_DAC_TA = "G6_DAC_TA_SAP.json"
CAN_KIEM = "Cần bác sĩ kiểm chứng."
#: Tệp mà thay đổi của nó có thể làm đặc tả phân tích lệch — chạm ⇒ pre-commit chấm lại cả đề tài.
TEP_LIEN_QUAN = re.compile(
    r"^exports/([^/]+)/(?:G4_A5_SAP_FINAL_[^/]*\.md|G4_SAP_CONTRACT_[^/]*\.json|G6_DAC_TA_SAP\.json"
    r"|G6_NEO_XUYEN_CONG_[^/]*\.json|_bien-phai-sinh\.csv|_bo-bien-rieng\.csv|_nhom-lap\.csv"
    r"|G5_REDCap_dictionary_[^/]*\.csv|KE_HOACH_PHAN_TICH_THONG_KE_[^/]*\.md)$")
#: Cột định nghĩa của biến nhập (nhãn câu chữ, ghi chú trình bày không đổi cách tính ⇒ không băm).
COT_NHAP = ("Form Name", "Field Type", "Choices, Calculations, OR Slider Labels",
            "Text Validation Type OR Show Slider Number", "Text Validation Min", "Text Validation Max",
            "Branching Logic (Show field only if...)")
#: Cột định nghĩa của biến phái sinh (`nguoi_duyet`, `nhan`, `dung_o`, `nguon` không đổi cách tính ⇒ không băm).
COT_PHAI_SINH = ("kieu", "dinh_nghia", "bien_nguon", "quy_tac_ma_thieu", "cong_thuc", "lap_k", "nhan_gia_tri")
LY_DO_TOI_THIEU = 15


class TuChoi(RuntimeError):
    """Yêu cầu không hợp lệ — không ghi gì."""


def ten_tep(study: str) -> str:
    return f"G6_NEO_XUYEN_CONG_{study}.json"


def _bam(x: Any) -> str:
    s = x if isinstance(x, str) else json.dumps(x, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(unicodedata.normalize("NFC", s).encode("utf-8")).hexdigest()[:16]


def _cf(s: str) -> str:
    return unicodedata.normalize("NFC", s).casefold()


# ─────────────────────────── phía SAP (G4) ───────────────────────────
_HET_CAU_RE = re.compile(r"(?<=[.!?])\s+(?=[^\s\d])")


def cac_cau(dong: str) -> List[str]:
    """Các câu của một dòng SAP (khoảng trắng chuẩn hoá). Số thập phân kiểu «0.05» và mã mục «2.6.1» không bị cắt."""
    return [c for c in (" ".join(x.split()) for x in _HET_CAU_RE.split(dong)) if c]


def cau_sap(hd: Dict[str, Any]) -> Dict[str, List[str]]:
    """{§: [câu]} của mọi § trong hợp đồng SAP (tiêu đề § tính là một câu)."""
    muc = ((hd.get("noi_dung") or {}).get("muc") or {}) if isinstance(hd, dict) else {}
    return {str(so): [c for d in [str(m.get("tieu_de") or ""), *(m.get("dong") or [])] for c in cac_cau(str(d))]
            for so, m in muc.items()}


def cau_cua_neo(sap: Dict[str, List[str]], neo: str) -> List[Tuple[str, str]]:
    """[(§, câu)] chứa cụm neo; cụm neo vắt qua hai câu liền nhau ⇒ cả hai câu."""
    n = _cf(" ".join(neo.split()))
    ra: List[Tuple[str, str]] = []
    for so in sorted(sap, key=lambda s: int(s) if s.isdigit() else 99):
        ds = sap[so]
        co = [(so, c) for c in ds if n in _cf(c)]
        if not co:
            for a, b in zip(ds, ds[1:]):
                if n in _cf(f"{a} {b}"):
                    co += [(so, a), (so, b)]
        ra += co
    return ra


# ─────────────────────────── phía bộ biến (G3/G5) ───────────────────────────
def _doc_csv(p: Path) -> List[Dict[str, str]]:
    with open(p, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def _dang_goc(ten: str) -> str:
    """Tên dùng trong công thức ⇒ tên khai ở bộ biến: «creat_{k}_gt» ⇒ «creat_gt»; «thuoc___3» ⇒ «thuoc»."""
    return re.sub(r"___(?:\{k\}|\w+)$", "", re.sub(r"_\{k\}(?=_|$)", "", ten)).lower()


def _ten_trong(x: Any) -> List[str]:
    """Mọi từ có thể là tên biến trong một giá trị đặc tả (chuỗi, biểu thức, danh sách, đối tượng lồng nhau)."""
    if isinstance(x, str):
        return [_dang_goc(t) for t in re.findall(r"[^\W\d](?:\w|\{k\})*", x)]
    if isinstance(x, dict):
        return [t for k, v in x.items() for t in [*_ten_trong(str(k)), *_ten_trong(v)]]
    if isinstance(x, (list, tuple)):
        return [t for v in x for t in _ten_trong(v)]
    return []


def dinh_nghia_bien(d: Path, study: str) -> Dict[str, str]:
    """{tên thường: băm định nghĩa} của mọi biến nhập, nhóm lặp và biến phái sinh. Băm của biến phái sinh gồm cả băm các
    biến nguồn theo dây công thức ⇒ biến nguồn đổi thì mọi biến phái sinh và mọi phân tích dùng nó đều đổi dấu."""
    nhap: Dict[str, str] = {}
    nhom = {}
    p_nl = d / BPS.TEP_NHOM_LAP
    if p_nl.is_file():
        nhom = {(r.get("form") or "").strip(): [r.get(c) for c in ("nhom", "form", "truong_ngay", "so_o", "truong_dem")]
                for r in _doc_csv(p_nl)}
    p = next((x for x in (d / f"G5_REDCap_dictionary_{study}.csv", d / "_bo-bien-rieng.csv") if x.is_file()), None)
    for r in _doc_csv(p) if p else []:
        ten = (r.get("Variable / Field Name") or "").strip()
        if ten:
            nhap[ten.lower()] = _bam([[(r.get(c) or "").strip() for c in COT_NHAP],
                                      nhom.get((r.get("Form Name") or "").strip())])
    p_ps = d / BPS.TEP_DAC_TA
    ps = {re.sub(r"_k(?=_|$)", "", (r.get("ten_bien") or "").strip()).lower(): r
          for r in (_doc_csv(p_ps) if p_ps.is_file() else []) if (r.get("ten_bien") or "").strip()}
    ra = dict(nhap)
    dang: set = set()

    def bam_ps(ten: str) -> str:
        if ten in dang:
            return "vong"  # vòng phụ thuộc: bien_phai_sinh.kiem báo lỗi riêng
        dang.add(ten)
        r = ps[ten]
        nguon = sorted({t for t in _ten_trong(r.get("cong_thuc") or "") if t != ten and (t in ps or t in nhap)})
        v = _bam([[(r.get(c) or "").strip() for c in COT_PHAI_SINH],
                  [[t, bam_ps(t) if t in ps else nhap[t]] for t in nguon]])
        dang.discard(ten)
        return v

    for ten in ps:
        ra[ten] = bam_ps(ten)
    return ra


# ─────────────────────────── dấu hiện tại của cả đề tài ───────────────────────────
def _neo_cua(pt: Dict[str, Any]) -> List[str]:
    import chay_sap_g6 as CS6  # noqa: PLC0415 — chay_sap_g6 nhập module này lúc chạy

    return CS6.neo_cua(pt)


def _dau_phan_tich(pt: Dict[str, Any], sap: Dict[str, List[str]], dn: Dict[str, str]) -> Dict[str, Any]:
    cau = list(dict.fromkeys(c for n in _neo_cua(pt) for c in cau_cua_neo(sap, n)))
    ten = sorted({t for t in _ten_trong(pt.get("tham_so") or {}) if t in dn})
    return {"muc": _bam({k: v for k, v in pt.items() if k != "mo_ta"}),
            "cau": [{"sap_muc": f"§{so}", "cau": c, "bam": _bam(c)} for so, c in cau],
            "bien": {t: dn[t] for t in ten}}


def dau_hien_tai(d: Path, study: str, dt: Dict[str, Any], hd: Dict[str, Any]) -> Dict[str, Any]:
    """{sap: {§: [băm câu]}, phan_tich: {id: dấu}, cau: {§: [câu]}} tính từ SAP, bộ biến và đặc tả đang có trên đĩa."""
    sap = cau_sap(hd)
    dn = dinh_nghia_bien(d, study)
    return {"cau": sap, "sap": {f"§{so}": [_bam(c) for c in ds] for so, ds in sap.items()},
            "phan_tich": {str(pt["id"]): _dau_phan_tich(pt, sap, dn) for pt in dt.get("phan_tich") or []
                          if isinstance(pt, dict) and pt.get("id")}}


def _doc(p: Path) -> Optional[Dict[str, Any]]:
    try:
        v = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError, UnicodeDecodeError):
        return None
    return v if isinstance(v, dict) else None


def _cat(s: str, n: int = 150) -> str:
    return s if len(s) <= n else s[: n - 1] + "…"


def so_dau(luu: Dict[str, Any], nay: Dict[str, Any], dt: Dict[str, Any]) -> Dict[str, List[str]]:
    """{mục: [lý do lệch]} — mục là id phân tích hoặc «§k» (câu SAP mới/đổi mà không phân tích nào neo vào)."""
    lech: Dict[str, List[str]] = {}
    cu_pt, moi_pt = luu.get("phan_tich") or {}, nay["phan_tich"]
    for pid, m in moi_pt.items():
        c = cu_pt.get(pid)
        if not isinstance(c, dict):
            lech[pid] = ["phân tích MỚI trong đặc tả, chưa soát"]
            continue
        ly_do = []
        cu_cau, moi_cau = {x["bam"]: x for x in c.get("cau") or []}, {x["bam"]: x for x in m["cau"]}
        mat = [x for b, x in cu_cau.items() if b not in moi_cau]
        them = [x for b, x in moi_cau.items() if b not in cu_cau]
        if mat or them:
            ly_do.append("câu SAP đã đổi: " + " | ".join([f"cũ {x['sap_muc']} «{_cat(x['cau'])}»" for x in mat]
                                                       + [f"nay {x['sap_muc']} «{_cat(x['cau'])}»" for x in them]))
        cu_b, moi_b = c.get("bien") or {}, m["bien"]
        doi = sorted(t for t in set(cu_b) & set(moi_b) if cu_b[t] != moi_b[t])
        mat_b = sorted(set(cu_b) - set(moi_b))
        if doi:
            ly_do.append("định nghĩa biến đã đổi: " + ", ".join(doi))
        if c.get("muc") != m["muc"]:
            ly_do.append("mục đặc tả đã sửa sau lần soát")
        elif mat_b:
            ly_do.append("biến không còn trong bộ biến: " + ", ".join(mat_b))
        if ly_do:
            lech[pid] = ly_do
    for pid in cu_pt:
        if pid not in moi_pt:
            lech[pid] = ["phân tích đã BỎ khỏi đặc tả, chưa soát"]
    co_neo = {x["bam"] for m in moi_pt.values() for x in m["cau"]}
    muc_cua = {str(p.get("id")): str(p.get("sap_muc") or "") for p in dt.get("phan_tich") or [] if isinstance(p, dict)}
    for so in sorted({*nay["sap"], *(luu.get("sap") or {})}):
        cu, moi = Counter((luu.get("sap") or {}).get(so) or []), Counter(nay["sap"].get(so) or [])
        cau = {_bam(x): x for x in nay["cau"].get(so.lstrip("§")) or []}
        them = [cau[b] for b in (moi - cu) if b not in co_neo]
        # câu cũ mất đi: chỉ tính khi không có câu mới nào ở § đó thay nó (câu thay đã được liệt kê ở trên)
        mat = sum((cu - moi).values()) if not (moi - cu) else 0
        if them or mat:
            lien = [i for i, s in muc_cua.items() if re.search(rf"{re.escape(so)}(?!\d)", s)]
            lech[so] = ([f"câu SAP mới/đổi chưa gắn phân tích nào: «{_cat(x)}»" for x in them]
                        + ([f"{mat} câu SAP đã bỏ"] if mat else [])
                        + ([f"phân tích cùng mục cần xem lại: {', '.join(lien[:12])}"] if lien else []))
    return lech


def _ban_dan_xuat(d: Path, study: str) -> List[str]:
    """Bản dẫn xuất từ SAP bắt buộc khai: kế hoạch phân tích thống kê để nộp."""
    p = d / f"KE_HOACH_PHAN_TICH_THONG_KE_{study}.md"
    return [p.name] if p.is_file() else []


def _bam_sap_noi_dung(nay: Dict[str, Any]) -> str:
    return _bam(nay["sap"])


def _lech_dan_xuat(d: Path, study: str, luu: Dict[str, Any], nay: Dict[str, Any]) -> Dict[str, List[str]]:
    khai = {str(x.get("tep")): x for x in luu.get("dan_xuat") or [] if isinstance(x, dict)}
    ra: Dict[str, List[str]] = {}
    for ten in dict.fromkeys([*khai, *_ban_dan_xuat(d, study)]):
        x = khai.get(ten)
        try:
            bam = hashlib.sha256((d / ten).read_bytes()).hexdigest()[:16]
        except OSError:
            ra[ten] = ["bản dẫn xuất đã khai nhưng không còn tệp"]
            continue
        if x is None:
            ra[ten] = ["bản dẫn xuất từ SAP chưa khai dấu neo"]
        elif x.get("sap") != _bam_sap_noi_dung(nay):
            ra[ten] = ["SAP đã đổi sau khi dựng bản này — sửa bản nộp theo SAP hiện tại"]
        elif x.get("bam") != bam:
            ra[ten] = ["bản nộp đã sửa sau lần soát với SAP"]
    return ra


def ap_dung_cho(d: Path) -> bool:
    """Đề tài phải có dấu neo: có hồ sơ (`study_meta.json`) và không phải đề tài tổng hợp (giả lập, kiểm thử)."""
    return (Path(d) / "study_meta.json").is_file() and not HD._la_de_tai_tong_hop(Path(d))


def kiem(d: Path, study: str, dt: Optional[Dict[str, Any]] = None, hd: Optional[Dict[str, Any]] = None
         ) -> Dict[str, Any]:
    """{ap_dung, lech: {mục: [lý do]}, loi: [câu], thieu_tep}. Chỉ đọc.

    `hd`: hợp đồng SAP để so (nơi gọi đã đọc sẵn); vắng ⇒ `HD.doc_de_so` (SAP hiện tại, kể cả khi hợp đồng cũ)."""
    d = Path(d)
    dt = dt if dt is not None else _doc(d / TEP_DAC_TA)
    if dt is None:
        return {"ap_dung": False, "lech": {}, "loi": [], "thieu_tep": False}
    luu = _doc(d / ten_tep(study))
    if not (d / ten_tep(study)).exists():
        if not ap_dung_cho(d):
            return {"ap_dung": False, "lech": {}, "loi": [], "thieu_tep": True}
        return {"ap_dung": True, "lech": {}, "thieu_tep": True,
                "loi": [f"thiếu {ten_tep(study)} — chưa có dấu neo xuyên cổng (soát từng phân tích với SAP rồi chạy "
                        f"`python3 tools/neo_xuyen_cong.py ghi --study {study} --khoi-tao --ly-do …`)"]}
    if luu is None or luu.get("schema") != SCHEMA or luu.get("study") != study:
        return {"ap_dung": True, "lech": {}, "thieu_tep": False,
                "loi": [f"{ten_tep(study)} hỏng hoặc sai schema/đề tài — không đo được dấu neo"]}
    hd = hd if hd is not None else HD.doc_de_so(d, study)[0]
    if hd is None:
        return {"ap_dung": True, "lech": {}, "thieu_tep": False, "loi": ["không đọc được SAP để đối chiếu dấu neo"]}
    nay = dau_hien_tai(d, study, dt, hd)
    lech = {**so_dau(luu, nay, dt), **_lech_dan_xuat(d, study, luu, nay)}
    return {"ap_dung": True, "lech": lech, "thieu_tep": False,
            "loi": [f"{m}: " + "; ".join(ds) for m, ds in lech.items()]}


# ─────────────────────────── ghi ───────────────────────────
def _loi_ngoai_neo(d: Path, study: str, dt: Dict[str, Any]) -> List[str]:
    """Lỗi đặc tả/hợp đồng SAP KHÁC dấu neo — còn lỗi thì chưa được đóng dấu (bỏ qua riêng sha256_sap, do ghi cập nhật).
    """
    import chay_sap_g6 as CS6  # noqa: PLC0415

    return [x for x in CS6.kiem_dac_ta(d, dt, xet_neo=False)["loi"] if not x.startswith(CS6.LOI_SAP_DA_DOI)]


def ghi(d: Path, study: str, *, khoi_tao: bool = False, da_soat: Sequence[str] = (), dan_xuat: Sequence[str] = (),
        ly_do: str = "", ngay: Optional[str] = None) -> Dict[str, Any]:
    """Đóng dấu đúng các mục đã soát. Trả {con_lech, da_dong, cap_nhat_sha}. Từ chối ⇒ TuChoi, không ghi gì."""
    d = Path(d)
    dt = _doc(d / TEP_DAC_TA)
    if dt is None:
        raise TuChoi(f"không đọc được {TEP_DAC_TA}")
    if len(" ".join((ly_do or "").split())) < LY_DO_TOI_THIEU:
        raise TuChoi(f"--ly-do phải nêu đã soát gì (≥ {LY_DO_TOI_THIEU} ký tự)")
    hd, loi_hd = HD.doc(d, study)
    if hd is None or loi_hd:
        raise TuChoi("hợp đồng SAP chưa hợp lệ — lập lại trước: " + " | ".join(loi_hd[:2]))
    loi = _loi_ngoai_neo(d, study, dt)
    if loi:
        raise TuChoi("đặc tả còn lỗi, sửa trước khi đóng dấu: " + " | ".join(loi[:3]))
    p = d / ten_tep(study)
    nay = dau_hien_tai(d, study, dt, hd)
    ngay = ngay or date.today().isoformat()
    soat = {"ngay_soat": ngay, "ly_do": " ".join(ly_do.split())}
    luu = _doc(p)
    if khoi_tao:
        if p.exists():
            raise TuChoi(f"{p.name} đã có — đóng dấu từng mục đã soát bằng --da-soat, không lập lại cả tệp")
        luu = {"schema": SCHEMA, "study": study, "sap": nay["sap"], "sap_soat": {}, "dan_xuat": [],
               "phan_tich": {i: {**m, **soat} for i, m in nay["phan_tich"].items()}}
        da_dong = list(nay["phan_tich"])
    else:
        if luu is None or luu.get("schema") != SCHEMA:
            raise TuChoi(f"chưa có {p.name} hợp lệ — lập lần đầu bằng --khoi-tao")
        lech = so_dau(luu, nay, dt)
        la = [m for m in da_soat if m not in lech]
        if la:
            raise TuChoi("mục không lệch hoặc không tồn tại: " + ", ".join(la) + " — chỉ đóng dấu mục đang lệch: "
                         + (", ".join(lech) or "(không có)"))
        da_dong = list(da_soat)
        for m in da_soat:
            if m.startswith("§"):
                if nay["sap"].get(m):
                    luu["sap"][m] = nay["sap"][m]
                else:
                    luu["sap"].pop(m, None)
                luu.setdefault("sap_soat", {})[m] = soat
            elif m in nay["phan_tich"]:
                luu["phan_tich"][m] = {**nay["phan_tich"][m], **soat}
            else:
                luu["phan_tich"].pop(m, None)
        # câu có neo đã được soát cùng phân tích của nó ⇒ cập nhật băm câu của § khi § không còn câu lạ nào chờ soát
        con = so_dau(luu, nay, dt)
        for so in nay["sap"]:
            if so not in con:
                luu["sap"][so] = nay["sap"][so]
    for ten in dan_xuat:
        if not (d / ten).is_file() or Path(ten).name != ten:
            raise TuChoi(f"bản dẫn xuất {ten} không có trong thư mục đề tài")
        muc = {"tep": ten, "sap": _bam_sap_noi_dung(nay), **soat,
               "bam": hashlib.sha256((d / ten).read_bytes()).hexdigest()[:16]}
        luu["dan_xuat"] = [x for x in luu.get("dan_xuat") or [] if x.get("tep") != ten] + [muc]
        da_dong.append(ten)
    if not da_dong:
        raise TuChoi("không nêu mục nào để đóng dấu (--da-soat, --dan-xuat hoặc --khoi-tao)")
    p.write_text(json.dumps(luu, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    con = {**so_dau(luu, nay, dt), **_lech_dan_xuat(d, study, luu, nay)}
    cap_nhat = False
    if not con:
        import chay_sap_g6 as CS6  # noqa: PLC0415

        sap_p = d / HD.ten_sap(study)
        if not CS6.sap_khop_bam(sap_p, str(dt.get("sha256_sap") or "")):
            tho = (d / TEP_DAC_TA).read_text(encoding="utf-8")
            cu, moi = str(dt.get("sha256_sap") or ""), HD.bam_sap(sap_p.read_text(encoding="utf-8"))
            if not re.fullmatch(r"[0-9a-f]{64}", cu) or tho.count(cu) != 1:
                raise TuChoi("sha256_sap của đặc tả thiếu/sai dạng/lặp — không cập nhật được tự động")
            (d / TEP_DAC_TA).write_text(tho.replace(cu, moi), encoding="utf-8", newline="\n")
            cap_nhat = True
    return {"con_lech": con, "da_dong": da_dong, "cap_nhat_sha": cap_nhat}


# ─────────────────────────── chấm trọn đề tài (pre-commit · CI) ───────────────────────────
def cham_de_tai(d: Path, study: str) -> List[str]:
    """MỌI lỗi làm đặc tả phân tích lệch SAP/bộ biến của một đề tài (rỗng = đồng bộ): hợp đồng SAP, phủ SAP ↔ đặc tả,
    dấu neo. Lời duyệt của thống kê viên/PI không tính là lỗi (việc của người, có trạng thái riêng)."""
    import chay_sap_g6 as CS6  # noqa: PLC0415

    d = Path(d)
    dt = _doc(d / TEP_DAC_TA)
    if dt is None:
        if (d / TEP_DAC_TA).exists():
            return [f"{TEP_DAC_TA} hỏng (không đọc được JSON)"]
        if not (d / HD.ten_sap(study)).is_file():
            return []
        return [f"hợp đồng SAP: {x}" for x in HD.doc(d, study)[1]]
    return list(CS6.kiem_dac_ta(d, dt)["loi"])


def de_tai_that(repo: Path) -> List[str]:
    """Đề tài có đặc tả G6 theo dõi trong git, cộng đề tài thật đã khai có đặc tả trên đĩa (hồ sơ của chúng ở kho riêng
    từ 23/12/2026 nên git của repo này không còn thấy); bỏ đề tài tổng hợp."""
    import thu_muc_test_exports as TMTE  # noqa: PLC0415

    r = subprocess.run(["git", "-C", str(repo), "ls-files", "-z", "--", f"exports/*/{TEP_DAC_TA}"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
    if r.returncode != 0:
        raise RuntimeError(f"git ls-files lỗi: {r.stderr.strip()[:200]}")
    ds = sorted({x.split("/")[1] for x in r.stdout.split("\0") if x}
                | {d.name for d in TMTE.thu_muc_de_tai_that(repo / "exports") if (d / TEP_DAC_TA).is_file()})
    return [m for m in ds if ap_dung_cho(repo / "exports" / m)]


def _tep_doi(repo: Path, stage: bool) -> List[str]:
    """Đường dẫn đổi ở index (`stage`) hoặc đổi ở cây làm việc mà chưa `git add` (tên giữ nguyên, kể cả tệp xoá)."""
    r = subprocess.run(["git", "-C", str(repo), "diff", *(["--cached"] if stage else []), "--name-only", "--no-renames",
                        "-z"], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
    if r.returncode != 0:
        raise RuntimeError(f"git diff lỗi: {r.stderr.strip()[:200]}")
    return [x for x in r.stdout.split("\0") if x]


def de_tai_dang_stage(repo: Path) -> List[str]:
    """Đề tài có tệp nguồn của đặc tả phân tích trong phần stage (thêm, sửa, đổi tên hoặc xoá)."""
    ds = {m.group(1) for x in _tep_doi(repo, True) if (m := TEP_LIEN_QUAN.match(x))}
    return sorted(m for m in ds if ap_dung_cho(repo / "exports" / m))


def chua_stage(study: str, repo: Path) -> List[str]:
    """Phép chấm đọc cây làm việc ⇒ tệp nguồn sửa mà chưa `git add` làm phép chấm nói về bản KHÔNG nằm trong commit."""
    return [f"{x} đã sửa ở cây làm việc nhưng chưa git add — commit sẽ mang bản khác bản vừa chấm"
            for x in _tep_doi(repo, False) if (m := TEP_LIEN_QUAN.match(x)) and m.group(1) == study]


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Dấu neo xuyên cổng: đặc tả phân tích G6 ↔ câu SAP ↔ định nghĩa biến")
    sub = ap.add_subparsers(dest="lenh", required=True)
    k = sub.add_parser("kiem", help="đo lệch (chỉ đọc)")
    g = k.add_mutually_exclusive_group(required=True)
    g.add_argument("--study")
    g.add_argument("--tat-ca", action="store_true", help="mọi đề tài thật có đặc tả G6 trong git")
    g.add_argument("--staged", action="store_true", help="đề tài có tệp SAP/đặc tả/bộ biến đang stage (pre-commit)")
    k.add_argument("--json", action="store_true")
    w = sub.add_parser("ghi", help="đóng dấu đúng mục đã soát")
    w.add_argument("--study", required=True)
    w.add_argument("--khoi-tao", action="store_true")
    w.add_argument("--da-soat", default="", help="id phân tích hoặc §k, cách nhau dấu phẩy")
    w.add_argument("--dan-xuat", action="append", default=[], help="tên tệp bản dẫn xuất đã đồng bộ SAP")
    w.add_argument("--ly-do", default="")
    a = ap.parse_args(argv)
    if a.lenh == "ghi":
        try:
            kq = ghi(BASE / "exports" / a.study, a.study, khoi_tao=a.khoi_tao, dan_xuat=a.dan_xuat, ly_do=a.ly_do,
                     da_soat=[x.strip() for x in a.da_soat.split(",") if x.strip()])
        except TuChoi as e:
            print(f"⛔ {e}")
            return 1
        print(f"✓ đã đóng dấu {len(kq['da_dong'])} mục" + (" · sha256_sap của đặc tả đã cập nhật theo SAP hiện tại — "
              "lời duyệt cũ hết hiệu lực, thống kê viên/PI duyệt lại" if kq["cap_nhat_sha"] else ""))
        for m, ds in kq["con_lech"].items():
            print(f"  ✗ {m}: {'; '.join(ds)}")
        return 1 if kq["con_lech"] else 0
    try:
        ds = [a.study] if a.study else de_tai_that(BASE) if a.tat_ca else de_tai_dang_stage(BASE)
        ket = {m: cham_de_tai(BASE / "exports" / m, m) + (chua_stage(m, BASE) if a.staged else []) for m in ds}
    except (RuntimeError, OSError, subprocess.SubprocessError, BPS.LoiCongThuc) as e:
        print(f"KHÔNG ĐO ĐƯỢC: {type(e).__name__}: {e}", file=sys.stderr)
        return 2
    if a.json:
        print(json.dumps(ket, ensure_ascii=False, indent=1))
    else:
        for m, loi in ket.items():
            print(f"{'✗' if loi else '✓'} {m}: " + (f"{len(loi)} chỗ đặc tả phân tích lệch SAP/bộ biến" if loi else
                                                     "đặc tả phân tích ↔ SAP ↔ bộ biến đồng bộ"))
            for x in loi:
                print(f"    • {x}")
        if ds:
            print(CAN_KIEM)
    return 1 if any(ket.values()) else 0


if __name__ == "__main__":
    import moi_truong_venv as _MV  # bảo đảm Python đủ thư viện: thiếu ⇒ chạy lại bằng ~/.ebm-venv
    _MV.dam_bao_moi_truong(__file__)
    sys.exit(main())
