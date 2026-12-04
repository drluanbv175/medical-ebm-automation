#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""QUẢN LÝ RỦI RO (Risk Management) — chấm sổ rủi ro của đề tài và của chính hệ nghiên cứu (30/11/2026).

VÌ SAO CÓ. Hai đề tài thật đã có `gate_params.G1.risk_register` (9 rủi ro mỗi đề tài, kèm biện pháp, chủ nhân, kế
hoạch CAPA) nhưng xác suất/tác động là VĂN XUÔI («Cao», «Trung bình (máy ước — chủ nhiệm chỉnh)», «Chưa ước lượng
được…»): không ai tính được mức rủi ro, không biết rủi ro nào thiếu biện pháp, rủi ro đã xảy ra có CAPA chưa, sổ đã
được rà lại sau mốc cổng chưa. Căn cứ: ICH E6(R3) 2025 (quản lý chất lượng dựa trên rủi ro: nhận diện · đánh giá ·
kiểm soát · truyền đạt · rà soát · báo cáo); ICH Q9(R1) 2023 (đánh giá rủi ro = xác suất × mức nặng, rà soát định
kỳ); ISO 9001:2015 §6.1.

CHẤM (đề tài — chỉ ĐỌC sổ ở study_meta, không sửa):
  • Mức = xác suất × tác động trên thang 3 bậc (thấp 1 · trung bình 2 · cao 3) — đọc ở MỆNH ĐỀ ĐẦU; khoảng
    («trung bình – cao») lấy mức cao hơn (thận trọng).
    «Chưa ước lượng» ⇒ ⚪ CHƯA ĐÁNH GIÁ ĐƯỢC (không bao giờ xanh, không đỏ giả). Điểm ≥ 6 cao · 3–4 trung bình ·
    ≤ 2 thấp — ngưỡng MÁY đặt theo ma trận 3×3 thông dụng; bác sĩ chỉnh được.
  • 🔴 thiếu nội dung rủi ro / biện pháp giảm thiểu / chủ nhân · trùng mã · rủi ro CAO thiếu kế hoạch dự phòng (capa)
    · rủi ro ĐÃ XẢY RA mà không có CAPA nào nêu mã rủi ro (`pham_vi.rui_ro`) · thiếu yếu tố trọng yếu chất lượng (CTQ).
  • ⚪ CTQ không có giới hạn chấp nhận máy đọc được (≥, ≤, %, số).
  • 🟡 sổ đổi từ lần đánh giá trước · có khâu khoá SAU lần đánh giá gần nhất (ICH E6(R3): rà lại theo mốc).
  `--ghi` ghi sự kiện RUI_RO_DANH_GIA (băm sổ + tóm tắt) vào vết kiểm toán của đề tài.

CHẤM (hệ thống — `qms/SO_RUI_RO_HE_THONG.json`): rủi ro của chính dây chuyền tự động (trích dẫn ma, rò PII, vượt
cổng, cổng xanh giả…) — mỗi rủi ro phải có ≥ 1 biện pháp là CÔNG CỤ CÓ THẬT trong repo (rủi ro cao ≥ 2); biện pháp trỏ
tới tệp không tồn tại ⇒ 🔴 (biện pháp chết).

Lệnh:
  python3 tools/so_rui_ro.py --study <mã> [--ghi --vai he_thong --ma so_rui_ro]
  python3 tools/so_rui_ro.py --he-thong
Mã thoát: 0 không đỏ · 1 có đỏ · 2 lỗi đầu vào. Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import argparse
import re
import sys
import unicodedata
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent))
import qms_chung as Q  # noqa: E402
import vet_kiem_toan as V  # noqa: E402

TEP_HE_THONG = "SO_RUI_RO_HE_THONG.json"
_MUC_RE = re.compile(r"\b(rat cao|rat thap|trung binh|thap|vua|cao|low|medium|moderate|high)\b")
_GIA_TRI = {"rat cao": 3, "cao": 3, "high": 3, "trung binh": 2, "vua": 2, "medium": 2, "moderate": 2,
            "thap": 1, "rat thap": 1, "low": 1}
_CHUA_UOC = re.compile(r"chua (uoc luong|danh gia|xac dinh|ro)|khong uoc luong")
_DA_XAY_RA = re.compile(r"da xay ra|dang xay ra|kich hoat|\boccurred\b|\bmaterialised\b|\bmaterialized\b")
_GIOI_HAN = re.compile(r"[≥≤<>]|\d+\s*%|\bnguong\b|gioi han")
NGUONG_CAO, NGUONG_TB = 6, 3

# KHÂU VẬN HÀNH ↔ RỦI RO trong sổ A13b (khớp trên «loai» + «rui_ro») — NGUỒN DUY NHẤT (03/12/2026), dùng chung cho
# phép đo TN-QC-10 của ma trận 8 nguyên tắc (`tam_nguyen_tac_de_cuong.py`) và tiêu chí cổng G1-AUTO-08
# (`g1_quality_gate.py`). Mỗi bộ: (phần đề cương, mẫu nhận diện, tên khâu).
KHAU_RUI_RO: Tuple[Tuple[str, str, str], ...] = (
    ("doituong", r"tuyển|chọn mẫu|khung mẫu|sàng lọc", "tuyển/chọn mẫu"),
    ("comau", r"tuyển|từ chối|cỡ mẫu|tỷ lệ (?:đồng ý|tham gia|đáp ứng)", "đạt cỡ mẫu kế hoạch"),
    ("bienso", r"đo lường|xét nghiệm|mã hoá|mã hóa|định nghĩa biến|đồng thuận giữa", "đo biến"),
    ("quantri_dulieu", r"dữ liệu|bảo mật|định danh|trích xuất|nhập liệu|\bHIS\b|eHospital", "quản trị dữ liệu"),
    ("sailech", r"sai lệch|thiên lệch|\bbias\b|mong muốn xã hội|trùng lặp|tham gia trùng", "khống chế sai lệch"),
    ("sap", r"phân tích|dữ liệu thiếu|thiếu dữ liệu", "phân tích số liệu"),
    ("daoduc", r"đạo đức|phê duyệt|hội đồng|đồng ý tham gia|đồng thuận tham gia", "lộ trình đạo đức"),
)
# Khâu sổ rủi ro G1 BẮT BUỘC phải phủ, mọi thiết kế (G1-AUTO-08). Lý do đo được: CAPA-20261203-01 của BTM — sổ 9
# dòng chỉ có rủi ro triển khai, thiếu hẳn khâu phân tích và khâu sai lệch, vẫn đạt G1 và được khoá vì cổng chỉ chấm
# HÌNH THỨC sổ.
# Hai khâu này có ở mọi nghiên cứu định lượng (ICH E6(R3) 2025 — quản lý chất lượng dựa trên rủi ro; ICH E9 — dữ liệu
# thiếu; STROBE mục 9 — sai lệch).
KHAU_BAT_BUOC_G1: Tuple[str, ...] = ("sap", "sailech")


def ten_khau(phan: str) -> str:
    """Tên khâu của một phần (vd «sap» → «phân tích số liệu»)."""
    return {p: k for p, _m, k in KHAU_RUI_RO}[phan]


def rui_ro_cua_khau(so: Any, phan: str) -> List[Dict[str, Any]]:
    """Các dòng sổ rủi ro thuộc khâu của `phan` (khớp mẫu trên «loai» + «rui_ro», chữ chuẩn hoá NFC, không phân biệt
    hoa thường). Sổ không phải danh sách ⇒ []."""
    mau = {p: m for p, m, _k in KHAU_RUI_RO}[phan]
    if not isinstance(so, list):
        return []
    return [r for r in so if isinstance(r, dict) and re.search(
        mau, unicodedata.normalize("NFC", f"{r.get('loai') or ''} {r.get('rui_ro') or ''}"), re.IGNORECASE)]


def khau_g1_con_thieu(so: Any) -> List[str]:
    """Phần (trong KHAU_BAT_BUOC_G1) mà sổ rủi ro chưa có dòng nào — [] khi đủ. Sổ chưa khai vẫn trả đủ danh sách."""
    return [p for p in KHAU_BAT_BUOC_G1 if not rui_ro_cua_khau(so, p)]


def _khong_dau(s: Any) -> str:
    t = unicodedata.normalize("NFD", str(s or "")).replace("đ", "d").replace("Đ", "D")
    return "".join(c for c in t if unicodedata.category(c) != "Mn").lower()


def doc_muc(v: Any) -> Optional[int]:
    """1/2/3 từ số hoặc chữ; None = chưa đánh giá được."""
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return int(v) if 1 <= int(v) <= 3 else None
    t = _khong_dau(v)
    if not t.strip() or _CHUA_UOC.search(t):
        return None
    # chỉ đọc MỆNH ĐỀ ĐẦU (trước «;», «(», «,», «.», gạch dài «—»): phần sau là giải thích, có thể chứa chữ mức khác.
    # Khoảng «trung bình – cao» (gạch ngắn) ⇒ lấy mức CAO HƠN (thận trọng). Mệnh đề đầu không có chữ mức ⇒ None.
    menh_de = re.split(r"[;(,.]|—", t, maxsplit=1)[0]
    muc = [_GIA_TRI[m.group(1)] for m in _MUC_RE.finditer(menh_de)]
    return max(muc) if muc else None


def xep_hang(diem: Optional[int]) -> str:
    if diem is None:
        return "chua_danh_gia"
    return "cao" if diem >= NGUONG_CAO else ("trung_binh" if diem >= NGUONG_TB else "thap")


def _capa_theo_rui_ro(qms_dir: Path) -> Dict[str, List[str]]:
    import capa as C  # noqa: PLC0415

    ra: Dict[str, List[str]] = {}
    for c in C.ds_capa(qms_dir):
        for rid in ((c.get("pham_vi") or {}).get("rui_ro") or []):
            ra.setdefault(str(rid), []).append(c.get("ma"))
    return ra


def cham_de_tai(meta: Dict[str, Any], qms_dir: Optional[Path] = None) -> Dict[str, Any]:
    g1 = ((meta or {}).get("gate_params") or {}).get("G1") or {}
    so = g1.get("risk_register")
    do: List[str] = []
    xam: List[str] = []
    vang: List[str] = []
    hang: List[Dict[str, Any]] = []
    if not isinstance(so, list) or not so:
        do.append("chưa có sổ rủi ro (gate_params.G1.risk_register) — nhận diện rủi ro là bước bắt buộc (ICH E6(R3))")
        so = []
    capa_rr = _capa_theo_rui_ro(qms_dir) if qms_dir else {}
    da_thay = set()
    for i, r in enumerate(so, 1):
        if not isinstance(r, dict):
            do.append(f"rủi ro #{i}: không phải đối tượng")
            continue
        rid = str(r.get("id") or f"#{i}")
        if not Q.co_noi_dung(r.get("id")):
            do.append(f"rủi ro #{i}: thiếu mã")
        elif rid in da_thay:
            do.append(f"{rid}: trùng mã")
        da_thay.add(rid)
        p, t = doc_muc(r.get("xac_suat")), doc_muc(r.get("tac_dong"))
        diem = p * t if p is not None and t is not None else None
        hang_ = xep_hang(diem)
        hang.append({"id": rid, "xac_suat": p, "tac_dong": t, "diem": diem, "muc": hang_,
                     "noi_dung": str(r.get("rui_ro") or "")[:120]})
        for k, nhan in (("rui_ro", "nội dung rủi ro"), ("giam_thieu", "biện pháp giảm thiểu (kiểm soát)"),
                        ("chu_nhan", "chủ nhân (vai chịu trách nhiệm)")):
            if not Q.co_noi_dung(r.get(k)):
                do.append(f"{rid}: thiếu {nhan}")
        if diem is None:
            xam.append(f"{rid}: chưa đánh giá được mức (xác suất={'?' if p is None else p}, tác động="
                       f"{'?' if t is None else t}) — ước lượng khi có dữ kiện (vd sau buổi chạy thử)")
        if hang_ == "cao" and not Q.co_noi_dung(r.get("capa")):
            do.append(f"{rid}: rủi ro CAO (điểm {diem}) thiếu kế hoạch dự phòng/CAPA")
        if _DA_XAY_RA.search(_khong_dau(r.get("trang_thai"))) and not capa_rr.get(rid):
            do.append(f"{rid}: trạng thái «đã xảy ra» nhưng chưa có CAPA nào nêu {rid} (pham_vi.rui_ro)")
    ctq = g1.get("critical_to_quality")
    if not Q.co_noi_dung(ctq):
        do.append("thiếu yếu tố trọng yếu chất lượng (gate_params.G1.critical_to_quality)")
    elif not _GIOI_HAN.search(_khong_dau(Q._van_ban(ctq))):
        xam.append("CTQ chưa có giới hạn chấp nhận máy đọc được (≥, ≤, %, ngưỡng)")
    if not Q.co_noi_dung(g1.get("monitoring_plan")):
        do.append("thiếu kế hoạch giám sát (gate_params.G1.monitoring_plan) — rủi ro cần cách theo dõi")
    bam_so = Q.bam(so)
    if qms_dir is not None:
        ok, _, _ = V.kiem_chuoi(qms_dir)
        sk = V.doc(qms_dir) if ok else []
        dg = [s for s in sk if s.get("loai") == "RUI_RO_DANH_GIA"]
        if not dg:
            xam.append("sổ rủi ro chưa được đánh giá lần nào bằng công cụ (chạy --ghi để lưu mốc)")
        else:
            cuoi = dg[-1]
            if (cuoi.get("chi_tiet") or {}).get("bam_so") != bam_so:
                vang.append("sổ rủi ro đã đổi từ lần đánh giá trước — chạy lại với --ghi")
            khoa_sau = [s["doi_tuong"] for s in sk if s.get("loai") == "KHOA" and s["stt"] > cuoi["stt"]]
            if khoa_sau:
                vang.append(f"có mốc khoá sau lần rà rủi ro gần nhất ({', '.join(sorted(set(khoa_sau)))}) — rà lại sổ")
    dem = {m: sum(1 for h in hang if h["muc"] == m) for m in ("cao", "trung_binh", "thap", "chua_danh_gia")}
    return {"do": do, "xam": xam, "vang": vang, "hang": hang, "dem": dem, "bam_so": bam_so}


def cham_he_thong(repo: Path = Q.BASE) -> Dict[str, Any]:
    p = Q.thu_muc_qms(None, repo) / TEP_HE_THONG
    if not p.is_file():
        return {"do": [f"thiếu sổ rủi ro hệ thống {p.as_posix()}"], "xam": [], "vang": [], "hang": [], "dem": {}}
    so = Q.doc_json(p)
    do: List[str] = []
    xam: List[str] = []
    hang = []
    for r in so.get("rui_ro") or []:
        rid = r.get("id", "?")
        p_, t_ = doc_muc(r.get("xac_suat")), doc_muc(r.get("tac_dong"))
        diem = p_ * t_ if p_ is not None and t_ is not None else None
        muc = xep_hang(diem)
        hang.append({"id": rid, "diem": diem, "muc": muc, "noi_dung": str(r.get("rui_ro") or "")[:120]})
        bp = r.get("bien_phap") or []
        song = [b for b in bp if Q.co_noi_dung(b.get("cong_cu")) and (Path(repo) / b["cong_cu"]).is_file()]
        for b in bp:
            if Q.co_noi_dung(b.get("cong_cu")) and not (Path(repo) / b["cong_cu"]).is_file():
                do.append(f"{rid}: biện pháp trỏ tới công cụ KHÔNG tồn tại — {b['cong_cu']}")
        can = 2 if muc == "cao" else 1
        if len(song) < can:
            do.append(f"{rid}: cần ≥ {can} biện pháp là công cụ có thật (đang {len(song)})")
        if not Q.co_noi_dung(r.get("chu_nhan")):
            do.append(f"{rid}: thiếu chủ nhân")
        if diem is None:
            xam.append(f"{rid}: chưa đánh giá được mức")
    dem = {m: sum(1 for h in hang if h["muc"] == m) for m in ("cao", "trung_binh", "thap", "chua_danh_gia")}
    return {"do": do, "xam": xam, "vang": [], "hang": hang, "dem": dem}


def _in(kq: Dict[str, Any], ten: str) -> None:
    nhan = "🔴" if kq["do"] else ("🟡" if kq["vang"] else ("⚪" if kq["xam"] else "🟢"))
    print(f"{nhan} rủi ro {ten}: {len(kq['hang'])} mục — cao {kq['dem'].get('cao', 0)} · trung bình "
          f"{kq['dem'].get('trung_binh', 0)} · thấp {kq['dem'].get('thap', 0)} · chưa đánh giá "
          f"{kq['dem'].get('chua_danh_gia', 0)}")
    for h in sorted(kq["hang"], key=lambda h: -(h["diem"] or 0)):
        pi = (f"P{h['xac_suat'] or '?'}×I{h['tac_dong'] or '?'}") if "xac_suat" in h else ""
        print(f"   {h['id']:<6} {pi:<8}"
              f" điểm {h['diem'] if h['diem'] is not None else '?':<3} {h['muc']:<14} {h['noi_dung'][:80]}")
    for x in kq["do"]:
        print(f"  🔴 {x}")
    for x in kq["vang"]:
        print(f"  🟡 {x}")
    for x in kq["xam"]:
        print(f"  ⚪ {x}")


def main(argv: Optional[List[str]] = None) -> int:
    Q.ep_utf8()
    ap = argparse.ArgumentParser(description="Chấm sổ rủi ro (ICH E6(R3) · ICH Q9(R1)).")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--study")
    g.add_argument("--he-thong", action="store_true")
    ap.add_argument("--ghi", action="store_true")
    ap.add_argument("--vai", default="he_thong", choices=[v for v in Q.VAI if v != "PI"])
    ap.add_argument("--ma", default="so_rui_ro")
    a = ap.parse_args(argv)
    if a.he_thong:
        kq = cham_he_thong()
        _in(kq, "HỆ THỐNG")
        return 1 if kq["do"] else 0
    out = Q.thu_muc_de_tai(a.study)
    try:
        meta = Q.doc_json(out / "study_meta.json")
    except (OSError, ValueError) as exc:
        print(f"❌ không đọc được study_meta của {a.study}: {exc}", file=sys.stderr)
        return 2
    qd = Q.thu_muc_qms(a.study)
    kq = cham_de_tai(meta, qd)
    _in(kq, a.study)
    if a.ghi:
        try:
            V.ghi_su_kien(qd, "RUI_RO_DANH_GIA", "SO_RUI_RO", {"vai": a.vai, "ma": a.ma},
                          f"đánh giá sổ rủi ro: {kq['dem']} · đỏ {len(kq['do'])} · chưa đánh giá {len(kq['xam'])}",
                          {"bam_so": kq["bam_so"], "dem": kq["dem"], "so_do": len(kq["do"])})
            print("  ✅ đã ghi mốc đánh giá vào vết kiểm toán")
        except ValueError as exc:
            print(f"❌ {exc}", file=sys.stderr)
            return 2
    return 1 if kq["do"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
