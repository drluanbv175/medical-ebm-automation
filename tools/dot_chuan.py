#!/usr/bin/env python3
"""dot_chuan.py — ĐỢT CHUẨN của cổng và ĐÁNH GIÁ TÁC ĐỘNG lên các khoá hiện có (16/12/2026). CHỈ ĐỌC.

★ VÌ SAO TỒN TẠI: `so_khoa.py tan-suat` (16/12/2026) cho thấy 6/25 lần mở cổng của hai đề tài thật (24 %) thuộc nhóm
«chuẩn đổi»: chuẩn G0-2026.2 được duyệt 08/12 thì hai khoá G0 cũ (và G1/G3 kéo theo) bị mở lại qua CAPA-20261209-01
mà không có bước đo trước «khoá nào thật sự không đạt chuẩn mới». Mỗi lần chuẩn đổi phải là MỘT ĐỢT có kiểm soát:
mã, ngày hiệu lực, cổng áp dụng, phép đo máy — rồi đo NỘI DUNG ĐÃ KHOÁ (bản lưu bất biến P-13) của từng khoá hiện hành
theo chuẩn mới trước khi bất kỳ ai mở:
  · đạt ⇒ GIỮ khoá, không mở (chuẩn đổi không tự kéo theo mở lại);
  · chưa đo được ⇒ việc HỆ (hoàn tất phép đo — vd lập bản ghi nguồn), chưa có căn cứ mở;
  · không đạt ⇒ CAPA CÓ CHỦ ĐÍCH do bác sĩ quyết (`so_khoa.py mo --nhom-mo chuan_doi`), danh sách khoá kèm sẵn.

Sổ: `config/dot_chuan_cong.json` (lược đồ dot_chuan_cong/v1). Phép đo của một đợt là hàm `<mo_dun>.<ham>(study, gate,
out_dir, ban_luu)` trả {ket: DAT · KHONG_DAT · CHUA_DO, chi_tiet}; đợt không có phép đo máy ⇒ mọi khoá «chưa đo được».

RANH GIỚI: công cụ KHÔNG mở/khoá cổng, KHÔNG đổi kết luận chuẩn khoá, KHÔNG áp miễn trừ. Áp hiệu lực TIẾN CỨU tổng quát
(khoá trước ngày hiệu lực không tự đỏ ở kiểm toán/khoá đề tài) là quyết định thẩm quyền bác sĩ — gói TQ-11
`audit/GOI-QUYET-DINH-DOT-CHUAN-HIEU-LUC-TIEN-CUU_20261216.md` (repo gốc).

  python3 tools/dot_chuan.py kiem [--json]                      # lược đồ sổ; 0 hợp lệ · 1 sổ hỏng
  python3 tools/dot_chuan.py tac-dong --dot <mã> [--study <mã>] [--exports <thư mục>] [--json]
        # 0 mọi khoá đạt · 1 có khoá không đạt · 2 có khoá chưa đo được (không khoá nào không đạt) · 3 tham số/sổ sai

Cần bác sĩ kiểm chứng.
"""

from __future__ import annotations

import argparse
import datetime as dt
import importlib
import json
import re
import sys
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence

if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (OSError, ValueError):  # luồng không đổi mã hoá được — giữ nguyên
        pass

REPO = Path(__file__).resolve().parents[1]
if str(REPO / "tools") not in sys.path:
    sys.path.insert(0, str(REPO / "tools"))

import qms_chung as Q  # noqa: E402

SCHEMA = "dot_chuan_cong/v1"
TEP_SO = REPO / "config" / "dot_chuan_cong.json"
TRANG_THAI = ("du_thao", "hieu_luc", "da_xu_ly")
DAT, KHONG_DAT, CHUA_DO = "DAT", "KHONG_DAT", "CHUA_DO"
MA_THOAT = {DAT: 0, KHONG_DAT: 1, CHUA_DO: 2}
DE_XUAT = {
    DAT: "giữ khoá — nội dung đã khoá đạt chuẩn mới, không mở",
    CHUA_DO: "giữ khoá; việc HỆ: hoàn tất phép đo trước — chưa có căn cứ mở",
    KHONG_DAT: "CAPA có chủ đích — bác sĩ quyết mở phiên bản mới (so_khoa.py mo --nhom-mo chuan_doi) hoặc giữ khoá "
               "kèm ghi nhận tác động",
}
_MA = re.compile(r"DC-\d{8}-[A-Z0-9][A-Z0-9.\-]*")


def kiem_so(so: Any) -> List[str]:
    """Lỗi lược đồ của sổ đợt chuẩn (rỗng = hợp lệ). Sổ hỏng ⇒ không đo tác động (không đoán)."""
    if not isinstance(so, dict) or so.get("schema") != SCHEMA:
        return [f"sổ phải có schema {SCHEMA}"]
    loi: List[str] = []
    dot = so.get("dot")
    if not isinstance(dot, list) or not dot:
        return ["sổ thiếu mảng «dot»"]
    thay: set = set()
    for i, d in enumerate(dot, 1):
        if not isinstance(d, dict):
            loi.append(f"dot[{i}] không phải đối tượng")
            continue
        ma = str(d.get("ma") or "")
        if not _MA.fullmatch(ma):
            loi.append(f"dot[{i}] mã {ma!r} phải dạng DC-YYYYMMDD-TÊN")
        if ma in thay:
            loi.append(f"dot[{i}] trùng mã {ma}")
        thay.add(ma)
        cong = d.get("cong")
        if not isinstance(cong, list) or not cong or any(g not in Q.CONG for g in cong):
            loi.append(f"{ma}: «cong» phải là danh sách cổng thuộc {list(Q.CONG)}")
        tt = d.get("trang_thai")
        if tt not in TRANG_THAI:
            loi.append(f"{ma}: trang_thai {tt!r} không thuộc {TRANG_THAI}")
        hl = d.get("hieu_luc")
        if hl is None:
            if tt != "du_thao":
                loi.append(f"{ma}: chỉ đợt «du_thao» được để trống ngày hiệu lực")
        else:
            try:
                dt.date.fromisoformat(str(hl)[:10])
            except ValueError:
                loi.append(f"{ma}: hieu_luc {hl!r} không phải ngày ISO")
        for k in ("ten", "duyet"):
            if not Q.co_noi_dung(d.get(k)):
                loi.append(f"{ma}: thiếu «{k}»")
        pd = d.get("phep_do")
        if pd is not None and (not isinstance(pd, dict) or not Q.co_noi_dung(pd.get("mo_dun"))
                               or not Q.co_noi_dung(pd.get("ham"))):
            loi.append(f"{ma}: phep_do phải là null hoặc {{mo_dun, ham}}")
        elif pd is not None and not (REPO / "tools" / f"{pd['mo_dun']}.py").is_file():
            loi.append(f"{ma}: không có tools/{pd['mo_dun']}.py cho phép đo")
        if tt == "da_xu_ly" and not d.get("xu_ly"):
            loi.append(f"{ma}: đợt «da_xu_ly» phải ghi «xu_ly» (CAPA/quyết định cho từng khoá cũ)")
    return loi


def doc_so(tep: Path = TEP_SO) -> Dict[str, Any]:
    so = json.loads(Path(tep).read_text(encoding="utf-8"))
    loi = kiem_so(so)
    if loi:
        raise ValueError("; ".join(loi))
    return so


def tim_dot(so: Dict[str, Any], ma: str) -> Dict[str, Any]:
    for d in so["dot"]:
        if d["ma"] == ma:
            return d
    raise ValueError(f"không có đợt {ma} trong sổ (có: {', '.join(d['ma'] for d in so['dot'])})")


def khoa_hien_hanh(exports: Path, cong: Sequence[str], study: Optional[str] = None) -> List[Dict[str, Any]]:
    """Mọi khoá HIỆN HÀNH của đề tài thật thuộc các cổng `cong` (chỉ đọc `qms/SO_KHOA.json`)."""
    import so_khoa as K  # noqa: PLC0415

    ra: List[Dict[str, Any]] = []
    for st in K._de_tai_that(Path(exports)):
        if study and st != study:
            continue
        so = K.doc_so(Path(exports) / st / Q.THU_MUC_QMS)
        for g in cong:
            e = (so.get("cong") or {}).get(g)
            if not isinstance(e, dict) or not e.get("khoa_luc") or e.get("mo_boi_capa"):
                continue
            ra.append({"study": st, "gate": g, "phien_ban": e.get("phien_ban_hien_hanh"), "khoa_luc": e["khoa_luc"]})
    return ra


def _ham_do(pd: Optional[Dict[str, str]]) -> Optional[Callable[..., Dict[str, Any]]]:
    if not pd:
        return None
    return getattr(importlib.import_module(pd["mo_dun"]), pd["ham"])


def tac_dong(dot: Dict[str, Any], exports: Path, study: Optional[str] = None, *,
             doc_khoa: Optional[Callable[..., List[Dict[str, Any]]]] = None,
             ham_do: Optional[Callable[..., Dict[str, Any]]] = None) -> Dict[str, Any]:
    """Tác động của MỘT đợt lên mọi khoá hiện hành thuộc cổng của đợt. Mỗi khoá: phép đo trên bản lưu bất biến của
    phiên bản hiện hành + trước/sau ngày hiệu lực + đề xuất. Phép đo hỏng ⇒ CHUA_DO (không bao giờ «đạt»). Không có
    khoá nào thuộc cổng của đợt ⇒ DAT (không có khoá nào bị ảnh hưởng)."""
    doc_khoa = doc_khoa or khoa_hien_hanh
    loi: List[str] = []
    try:
        do = ham_do or _ham_do(dot.get("phep_do"))
    except (ImportError, AttributeError) as exc:
        do, loi = None, [f"không nạp được phép đo {dot.get('phep_do')}: {exc}"]
    try:
        ds = doc_khoa(Path(exports), dot["cong"], study)
    except (OSError, ValueError) as exc:
        return {"dot": dot["ma"], "ket": CHUA_DO, "khoa": [], "loi": [f"không đọc được sổ khoá: {exc}"]}
    hl = dot.get("hieu_luc")
    khoa: List[Dict[str, Any]] = []
    for k in ds:
        if do is None:
            r = {"ket": CHUA_DO, "chi_tiet": ["đợt không có phép đo máy — cần phép đo trước khi kết luận tác động"]
                 + loi}
        else:
            try:
                r = do(k["study"], k["gate"], Path(exports) / k["study"], f"v{k['phien_ban']}")
            except Exception as exc:  # noqa: BLE001 — phép đo hỏng = chưa đo được, không phải «đạt»
                r = {"ket": CHUA_DO, "chi_tiet": [f"phép đo hỏng: {type(exc).__name__}: {str(exc)[:160]}"]}
        ket = r.get("ket") if r.get("ket") in MA_THOAT else CHUA_DO
        truoc = None if not hl else str(k["khoa_luc"])[:10] < str(hl)[:10]
        khoa.append({**k, "truoc_hieu_luc": truoc, "ket": ket, "chi_tiet": list(r.get("chi_tiet") or []),
                     "de_xuat": DE_XUAT[ket]})
    kets = {x["ket"] for x in khoa}
    ket = KHONG_DAT if KHONG_DAT in kets else CHUA_DO if (CHUA_DO in kets or loi and not khoa) else DAT
    return {"dot": dot["ma"], "ten": dot.get("ten"), "hieu_luc": hl, "trang_thai": dot.get("trang_thai"),
            "ket": ket, "khoa": khoa, "loi": loi,
            "capa_co_chu_dich": [f"{x['study']} {x['gate']} v{x['phien_ban']}" for x in khoa if x["ket"] == KHONG_DAT]}


#: Trạng thái đợt cho phép MỞ khoá vì chuẩn đổi — đợt «du_thao» là chuẩn CHƯA có hiệu lực ⇒ không có căn cứ mở.
TRANG_THAI_MO_DUOC = ("hieu_luc", "da_xu_ly")


def kiem_mo_chuan_doi(ma_dot: str, study: str, gate: str, out_dir: Path, phien_ban: int, *,
                      tep_so: Optional[Path] = None,
                      ham_do: Optional[Callable[..., Dict[str, Any]]] = None) -> Dict[str, Any]:
    """Điều kiện MỞ một khoá vì CHUẨN ĐỔI (`so_khoa.py mo --nhom-mo chuan_doi --dot <mã>`, 16/12/2026).

    ★ VÌ SAO (đo 16/12/2026 trên vết QMS hai đề tài thật — `so_khoa.py tan-suat`): 6/29 lần mở cổng thuộc nhóm «chuẩn
    đổi» (CAPA-20261209-01), mở KHÔNG có bước đo tác động; 4/6 lần là G1/G3 mở «kéo theo» chuẩn G0 rồi khoá lại KHÔNG
    sinh phiên bản mới (nội dung không đổi) và còn buộc bác sĩ «cho qua» 3 lần lúc khoá lại. Chuẩn đổi chỉ là căn cứ mở
    MỘT khoá khi chính khoá đó KHÔNG ĐẠT chuẩn mới, đo trên NỘI DUNG ĐÃ KHOÁ (bản lưu bất biến P-13):
      · đợt không có trong sổ / sổ hỏng / đợt còn «du_thao» ⇒ không mở (chuẩn chưa hiệu lực);
      · cổng KHÔNG thuộc «cong» của đợt ⇒ không mở — chuẩn của khâu khác không làm khoá này hết đạt; khâu hạ nguồn chỉ
        mở khi nội dung của CHÍNH nó phải đổi (khai nhóm khác kèm căn cứ);
      · phép đo của đợt trên bản lưu v<phien_ban>: DAT ⇒ không mở (khoá đạt chuẩn mới — giữ khoá); CHUA_DO (không có
        phép đo, phép đo hỏng) ⇒ không mở (việc HỆ: hoàn tất phép đo trước); KHONG_DAT ⇒ được mở.
    Trả {cho_mo, ket, ly_do, chi_tiet, ban_luu}. Chỉ đọc."""
    ban_luu = f"v{int(phien_ban)}"
    ra: Dict[str, Any] = {"cho_mo": False, "ket": CHUA_DO, "dot": ma_dot, "ban_luu": ban_luu, "chi_tiet": []}
    try:
        dot = tim_dot(doc_so(tep_so or TEP_SO), ma_dot)
    except (OSError, ValueError) as exc:
        return {**ra, "ly_do": f"không xác định được đợt chuẩn {ma_dot}: {exc}"}
    if dot.get("trang_thai") not in TRANG_THAI_MO_DUOC:
        return {**ra, "ly_do": f"đợt {ma_dot} đang «{dot.get('trang_thai')}» — chuẩn chưa có hiệu lực, chưa có căn cứ "
                               "mở khoá nào"}
    if gate not in dot["cong"]:
        return {**ra, "ly_do": f"đợt {ma_dot} chỉ áp cho {', '.join(dot['cong'])}, không áp cho {gate} — chuẩn đổi của "
                               f"khâu khác không làm khoá {gate} hết đạt. Khâu hạ nguồn chỉ mở khi nội dung của CHÍNH "
                               f"nó phải đổi: khai nhóm nguyên nhân đúng (loi_noi_dung/khac) kèm căn cứ"}
    try:
        do = ham_do or _ham_do(dot.get("phep_do"))
    except (ImportError, AttributeError) as exc:
        return {**ra, "ly_do": f"không nạp được phép đo của đợt {ma_dot}: {exc} — việc HỆ: sửa phép đo trước"}
    if do is None:
        return {**ra, "ly_do": f"đợt {ma_dot} chưa có phép đo máy — chưa đo được khoá {gate} {ban_luu} có đạt "
                               "chuẩn mới không; việc HỆ: dựng phép đo (phep_do) trước, chưa có căn cứ mở"}
    try:
        r = do(study, gate, Path(out_dir), ban_luu)
    except Exception as exc:  # noqa: BLE001 — phép đo hỏng = chưa đo được, không phải căn cứ mở
        r = {"ket": CHUA_DO, "chi_tiet": [f"phép đo hỏng: {type(exc).__name__}: {str(exc)[:160]}"]}
    ket = r.get("ket") if r.get("ket") in MA_THOAT else CHUA_DO
    ct = [str(x) for x in (r.get("chi_tiet") or [])][:8]
    if ket == KHONG_DAT:
        return {**ra, "cho_mo": True, "ket": ket, "chi_tiet": ct,
                "ly_do": f"khoá {gate} {ban_luu} KHÔNG đạt chuẩn của đợt {ma_dot} (đo trên bản lưu bất biến)"}
    return {**ra, "ket": ket, "chi_tiet": ct,
            "ly_do": f"khoá {gate} {ban_luu} — {DE_XUAT[ket]} (phép đo đợt {ma_dot}: {ket})"}


def in_tac_dong(kq: Dict[str, Any]) -> str:
    bt = {DAT: "🟢", KHONG_DAT: "🔴", CHUA_DO: "⚪"}
    dong = [f"{bt[kq['ket']]} Tác động đợt {kq['dot']} ({kq.get('trang_thai')}, hiệu lực {kq.get('hieu_luc') or 'chưa'}"
            f"): {len(kq['khoa'])} khoá hiện hành thuộc cổng của đợt"]
    for x in kq["khoa"]:
        mo = {True: "khoá TRƯỚC hiệu lực", False: "khoá sau hiệu lực", None: "đợt chưa có ngày hiệu lực"}[
            x["truoc_hieu_luc"]]
        dong.append(f"  {bt[x['ket']]} {x['study']} {x['gate']} v{x['phien_ban']} (khoá {x['khoa_luc']}, {mo}) — "
                    f"{x['de_xuat']}")
        dong += [f"      · {c}" for c in x["chi_tiet"][:6]]
    if kq.get("capa_co_chu_dich"):
        dong.append("  ⇒ khoá cần bác sĩ quyết CAPA có chủ đích: " + ", ".join(kq["capa_co_chu_dich"]))
    dong += [f"  ⚪ {x}" for x in kq.get("loi") or []]
    dong.append("Chỉ đọc — không mở/khoá cổng, không đổi chuẩn khoá. Cần bác sĩ kiểm chứng.")
    return "\n".join(dong)


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Đợt chuẩn của cổng và đánh giá tác động lên khoá hiện có (chỉ đọc)")
    sub = ap.add_subparsers(dest="lenh", required=True)
    k = sub.add_parser("kiem")
    k.add_argument("--json", action="store_true")
    t = sub.add_parser("tac-dong")
    t.add_argument("--dot", required=True)
    t.add_argument("--study")
    t.add_argument("--exports", default=str(REPO / "exports"))
    t.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    try:
        so = json.loads(TEP_SO.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        print(f"⚪ không đọc được {TEP_SO.name}: {exc}")
        return 3
    loi = kiem_so(so)
    if a.lenh == "kiem":
        if a.json:
            print(json.dumps({"hop_le": not loi, "loi": loi, "so_dot": len(so.get("dot") or [])}, ensure_ascii=False))
        else:
            print("🟢 sổ đợt chuẩn hợp lệ" if not loi else "🔴 sổ đợt chuẩn hỏng:\n  " + "\n  ".join(loi))
        return 0 if not loi else 1
    if loi:
        print("🔴 sổ đợt chuẩn hỏng — không đo tác động:\n  " + "\n  ".join(loi))
        return 3
    try:
        dot = tim_dot(so, a.dot)
    except ValueError as exc:
        print(f"⚪ {exc}")
        return 3
    kq = tac_dong(dot, Path(a.exports), a.study)
    print(json.dumps(kq, ensure_ascii=False, indent=1) if a.json else in_tac_dong(kq))
    return MA_THOAT[kq["ket"]]


if __name__ == "__main__":
    sys.exit(main())
