#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""SỔ KHOÁ (Locking) — khâu đã khoá thì nội dung đứng yên; muốn sửa phải MỞ KHOÁ CÓ KIỂM SOÁT qua CAPA (30/11/2026).

VÌ SAO CÓ. `buoc_dang_mo.py` đo SỐNG khâu nào đang khoá (chấm cổng + chữ ký/xác nhận gắn dấu vân tay). Nhưng khi nội
dung của một khâu đã khoá bị sửa, cổng chỉ «rơi khỏi trạng thái khoá» — không ai biết đó là sửa CÓ KIỂM SOÁT (có lý
do, có CAPA, có kiểm lại) hay sửa ngoài quy trình, và các khâu sau dựa trên nó cũng không được báo phải chấm lại.
Chỉ thị bác sĩ 22/11/2026: «…quay lại bước đó để sửa, kiểm tra lại, sau khi đạt chuẩn thì "khóa" bước đó và mới cho
phép chuyển sang bước tiếp theo». Căn cứ: ICH E6(R3) 2025 (kiểm soát tài liệu, quản trị dữ liệu); ICH Q10 2008
§3.2.3 (quản lý thay đổi); 21 CFR Part 11 §11.10.

THIẾT KẾ.
  • NỘI DUNG KHOÁ của cổng GN = các tệp `GN_*` ở thư mục đề tài (đuôi .md/.json/.csv/.R/.py/.txt/.yaml), TRỪ tệp do
    bộ chấm tự ghi lại (`*QUALITY_REPORT*`, `GN_checkpoint.json`), bản sao lưu `.bak*` và bản dựng .docx/.xlsx (sinh
    từ .md) — CỘNG `study_meta.json → gate_params.GN`. Dấu vân tay = `cong_song.dau_van_tay`.
  • `chup`: với mỗi cổng chấm sống ĐANG KHOÁ — chưa có trong sổ ⇒ ghi KHOA; có, cùng dấu ⇒ giữ; khác dấu mà cổng ĐANG
    MỞ BỞI CAPA ⇒ khoá lại với dấu mới (sửa có kiểm soát) và đánh dấu các khâu SAU đã khoá «cần chấm lại»; khác dấu
    mà KHÔNG có CAPA ⇒ KHÔNG nhận dấu mới, ghi sự kiện KHOA_BI_PHA.
  • `kiem` (rẻ, không chạy bộ chấm): tính lại dấu từng cổng trong sổ — khớp 🟢 · khác + mở bởi CAPA 🟡 · khác không
    CAPA 🔴 KHOÁ BỊ PHÁ · sổ bị sửa tay (băm sổ ≠ băm ghi ở vết kiểm toán) 🔴.
  • `mo`: mở khoá MỘT cổng cần CAPA chưa đóng của cùng phạm vi, có cổng đó trong `anh_huong.khau_phai_mo_lai` hoặc
    `pham_vi.cong`. CAPA không đóng được khi khâu nó mở chưa khoá lại.
  • CHẶN TRƯỚC (02/12/2026): `dung_neu_cong_khoa(out_dir, gate)` ở đầu main() của MỌI công cụ ghi tài liệu cổng
    (run_g0…g9_auto, run_g10_assemble) — cổng đang KHOÁ trong sổ mà không mở bởi CAPA ⇒ dừng mã 2, không ghi đè;
    sổ có mà không đọc được ⇒ dừng (fail-closed). Lý do đo được: CAPA-20261202-01 của C1a — G1 khoá 00:07Z, lúc
    04:20Z `run_g1_auto.py --khong-tra-pubmed` sinh lại A1b/A2/A2b mà không mở CAPA; sổ chỉ PHÁT HIỆN sau, không chặn.
Sổ: `exports/<mã>/qms/SO_KHOA.json`. Không ký, không đổi cờ cổng, không sửa tài liệu cổng.

Lệnh:
  python3 tools/so_khoa.py kiem --study <mã>                              # mã 1 khi 🔴
  python3 tools/so_khoa.py chup --study <mã> [--ghi] --vai he_thong --ma so_khoa   # chạy bộ chấm sống (chậm)
  python3 tools/so_khoa.py mo   --study <mã> --cong G4 --capa CAPA-YYYYMMDD-NN --ly-do "…" --vai agent --ma dieu-phoi-g4
Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import argparse
import copy
import re
import sys
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent))
import qms_chung as Q  # noqa: E402
import vet_kiem_toan as V  # noqa: E402

SCHEMA = "so_khoa/v1"
TEN_TEP = "SO_KHOA.json"
DUOI_NOI_DUNG = (".md", ".json", ".csv", ".r", ".py", ".txt", ".yaml", ".yml")
_LOAI_TRU = re.compile(r"QUALITY_REPORT|\.bak|~\$")
CAPA_MO_DUOC = ("MO", "DA_PHAN_TICH", "DANG_KHAC_PHUC")
MA_THOAT_CONG_KHOA = 2  # trùng gate_contract.EXIT_BLOCKED — cổng bị chặn, không phải lỗi công cụ


def tep_so(qms_dir: Path) -> Path:
    return Path(qms_dir) / TEN_TEP


def doc_so(qms_dir: Path) -> Dict[str, Any]:
    p = tep_so(qms_dir)
    if not p.is_file():
        return {"schema": SCHEMA, "cong": {}}
    return Q.doc_json(p)


def tep_noi_dung(out_dir: Path, gate: str) -> List[Path]:
    """Tệp nội dung của cổng (tên bắt đầu «GN_» — «G1_» không khớp «G10_» vì ký tự sau là «0»)."""
    ra = []
    for p in sorted(Path(out_dir).iterdir()) if Path(out_dir).is_dir() else []:
        if not p.is_file() or not p.name.startswith(f"{gate}_"):
            continue
        if p.name == f"{gate}_checkpoint.json" or _LOAI_TRU.search(p.name):
            continue
        if p.suffix.lower() in DUOI_NOI_DUNG:
            ra.append(p)
    return ra


def noi_dung_khoa(out_dir: Path, gate: str, meta: Optional[Dict[str, Any]] = None) -> Tuple[str, List[str]]:
    """(dấu vân tay, danh sách tên tệp) của nội dung khoá cổng `gate`."""
    import cong_song as CS  # noqa: PLC0415

    if meta is None:
        try:
            meta = Q.doc_json(Path(out_dir) / "study_meta.json")
        except (OSError, ValueError):
            meta = {}
    gp = ((meta or {}).get("gate_params") or {}).get(gate)
    tep = tep_noi_dung(out_dir, gate)
    return CS.dau_van_tay(gate, gp, [p.name for p in tep], CS.dau_van_tay_tep(*tep)), [p.name for p in tep]


def _luu_so(qms_dir: Path, so: Dict[str, Any], loai: str, doi_tuong: str, tac_nhan: Dict[str, str], ly_do: str,
            chi_tiet: Dict[str, Any]) -> None:
    ok, loi, _ = V.kiem_chuoi(qms_dir)
    if not ok:
        raise ValueError(f"vết kiểm toán đang hỏng ({loi[0]}) — dừng, không ghi sổ khoá")
    Q.ghi_json(tep_so(qms_dir), so)
    ct = dict(chi_tiet)
    ct["bam_so"] = Q.bam(so)
    V.ghi_su_kien(qms_dir, loai, doi_tuong, tac_nhan, ly_do, ct)


def _bam_so_ghi_cuoi(qms_dir: Path) -> Optional[str]:
    for s in reversed(V.doc(qms_dir)):
        if "bam_so" in (s.get("chi_tiet") or {}):
            return s["chi_tiet"]["bam_so"]
    return None


def kiem(qms_dir: Path, out_dir: Path, meta: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Kiểm RẺ — không chạy bộ chấm. Trả {do, vang, xanh, chua_chup}."""
    so = doc_so(qms_dir)
    do: List[str] = []
    vang: List[str] = []
    xanh: List[str] = []
    ok, loi, n = V.kiem_chuoi(qms_dir)
    if not ok:
        do.append(f"vết kiểm toán hỏng: {loi[0]}")
    if tep_so(qms_dir).is_file() and ok:
        ghi = _bam_so_ghi_cuoi(qms_dir)
        if ghi is None:
            do.append("sổ khoá có mà vết kiểm toán không có sự kiện nào của nó — sổ tạo ngoài công cụ")
        elif ghi != Q.bam(so):
            do.append("sổ khoá khác băm ghi ở vết kiểm toán — sổ bị SỬA TAY ngoài công cụ")
    if not (so.get("cong") or {}):
        return {"do": do, "vang": vang, "xanh": xanh, "chua_chup": True}
    import capa as C  # noqa: PLC0415

    for gate in Q.CONG:
        e = (so.get("cong") or {}).get(gate)
        if not e:
            continue
        bam_nay, _ = noi_dung_khoa(out_dir, gate, meta)
        mo_boi = e.get("mo_boi_capa")
        if mo_boi:
            try:
                tt = C.doc_capa(qms_dir, mo_boi).get("trang_thai")
            except ValueError:
                tt = None
            if tt not in CAPA_MO_DUOC + ("CHO_DANH_GIA_HIEU_LUC",):
                do.append(f"{gate}: đang mở bởi {mo_boi} nhưng CAPA đó {tt or 'không tồn tại'} — mở khoá mồ côi")
            else:
                vang.append(f"{gate}: đang MỞ CÓ KIỂM SOÁT bởi {mo_boi} — sửa tại nguồn, kiểm lại, rồi khoá lại")
            continue
        if bam_nay != e.get("bam"):
            do.append(f"{gate}: KHOÁ BỊ PHÁ — nội dung đổi sau khi khoá mà không có CAPA mở khoá")
        elif e.get("can_cham_lai_vi"):
            vang.append(f"{gate}: khâu trước ({e['can_cham_lai_vi']}) đã sửa có kiểm soát — cần chấm sống lại {gate}")
        else:
            xanh.append(gate)
    return {"do": do, "vang": vang, "xanh": xanh, "chua_chup": False}


TrangThaiKhoa = Callable[[str, Path], Dict[str, bool]]


def trang_thai_khoa_that(study: str, out_dir: Path) -> Dict[str, bool]:
    import buoc_dang_mo as BDM  # noqa: PLC0415

    kq = BDM.phan_tich(study, out_dir)
    return {r["gate"]: r["da_khoa"] is True for r in kq["cong"]}


def chup(qms_dir: Path, out_dir: Path, study: str, tac_nhan: Dict[str, str], *, ghi: bool = False,
         trang_thai: TrangThaiKhoa = trang_thai_khoa_that, meta: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Đồng bộ sổ với trạng thái khoá SỐNG. `ghi=False` ⇒ chỉ báo kế hoạch."""
    khoa = trang_thai(study, out_dir)
    so = copy.deepcopy(doc_so(qms_dir))
    so.setdefault("schema", SCHEMA)
    so["study"] = study
    cong = so.setdefault("cong", {})
    viec: List[Tuple[str, str, str, Dict[str, Any]]] = []  # (loại, cổng, lý do, chi tiết)
    for i, gate in enumerate(Q.CONG):
        e = cong.get(gate)
        if e and e.get("can_cham_lai_vi") and khoa.get(gate):
            e.pop("can_cham_lai_vi", None)
            viec.append(("KHOA", gate, f"{gate}: chấm sống lại đã khoá sau khi khâu trước sửa có kiểm soát", {}))
        if not khoa.get(gate):
            continue
        bam_nay, tep = noi_dung_khoa(out_dir, gate, meta)
        if not e:
            cong[gate] = {"bam": bam_nay, "tep": tep, "khoa_luc": Q.bay_gio(), "mo_boi_capa": None}
            viec.append(("KHOA", gate, f"{gate}: ghi khoá (chấm sống đang khoá)", {"bam": bam_nay}))
            continue
        if bam_nay == e.get("bam"):
            if e.get("mo_boi_capa"):
                ma = e["mo_boi_capa"]
                e.update({"mo_boi_capa": None, "khoa_luc": Q.bay_gio()})
                viec.append(("KHOA", gate, f"{gate}: khoá lại không đổi nội dung (đóng phần mở của {ma})",
                             {"capa": ma}))
            continue
        if e.get("mo_boi_capa"):
            ma = e["mo_boi_capa"]
            bam_cu = e.get("bam")
            e.update({"bam": bam_nay, "tep": tep, "khoa_luc": Q.bay_gio(), "mo_boi_capa": None})
            viec.append(("KHOA", gate, f"{gate}: khoá lại sau sửa có kiểm soát ({ma})",
                         {"capa": ma, "bam_cu": bam_cu, "bam_moi": bam_nay}))
            for sau in Q.CONG[i + 1:]:
                if sau in cong and not cong[sau].get("mo_boi_capa"):
                    cong[sau]["can_cham_lai_vi"] = gate
            continue
        da_bao = any(s.get("loai") == "KHOA_BI_PHA" and s.get("doi_tuong") == gate
                     and (s.get("chi_tiet") or {}).get("bam_moi") == bam_nay for s in V.doc(qms_dir))
        if not da_bao:
            viec.append(("KHOA_BI_PHA", gate, f"{gate}: nội dung đổi sau khi khoá mà KHÔNG có CAPA mở khoá — giữ dấu "
                         "cũ; mở CAPA, đánh giá ảnh hưởng", {"bam_khoa": e.get("bam"), "bam_moi": bam_nay}))
    if ghi:
        for loai, gate, ly_do, ct in viec:
            _luu_so(qms_dir, so, loai, gate, tac_nhan, ly_do, ct)
        if not viec and not tep_so(qms_dir).is_file():
            pass  # chưa khâu nào khoá — không tạo sổ rỗng
    return {"viec": [(lo, g, ly) for lo, g, ly, _ in viec], "khoa_song": khoa, "da_ghi": ghi}


def chan_ghi_cong_khoa(out_dir: Path, gate: str) -> Optional[str]:
    """Lý do CHẶN ghi tài liệu cổng `gate` của đề tài ở `out_dir`; None khi được ghi.

    Được ghi khi: chưa có sổ khoá, cổng chưa vào sổ, hoặc cổng đang MỞ bởi CAPA (sửa có kiểm soát). Chặn khi cổng
    đang KHOÁ trong sổ. Sổ có mà không đọc được / sai cấu trúc ⇒ chặn (fail-closed — không đoán là «chưa khoá»).
    """
    p = tep_so(Path(out_dir) / "qms")
    if not p.is_file():
        return None
    try:
        so = Q.doc_json(p)
    except (OSError, ValueError) as exc:
        return (f"sổ khoá {p.name} không đọc được ({exc.__class__.__name__}) — dừng, không ghi tài liệu {gate} "
                "(fail-closed)")
    cong = so.get("cong") if isinstance(so, dict) else None
    if not isinstance(cong, dict):
        return f"sổ khoá {p.name} sai cấu trúc (thiếu «cong») — dừng, không ghi tài liệu {gate} (fail-closed)"
    e = cong.get(gate)
    if e is None:
        return None
    if not isinstance(e, dict):
        return f"sổ khoá {p.name}: mục {gate} sai cấu trúc — dừng, không ghi tài liệu {gate} (fail-closed)"
    if e.get("mo_boi_capa"):
        return None
    return (f"{gate} đang KHOÁ trong sổ khoá (khoá lúc {e.get('khoa_luc') or '?'}) — công cụ không ghi đè tài liệu "
            f"của cổng đã khoá. Muốn sửa: mở CAPA (`capa.py mo`), rồi `so_khoa.py mo --study <mã> --cong {gate} "
            f"--capa <mã CAPA> --ly-do …`; sửa xong khoá lại bằng `so_khoa.py chup --study <mã> --ghi`.")


def dung_neu_cong_khoa(out_dir: Path, gate: str) -> None:
    """Gọi ở đầu main() của công cụ ghi tài liệu cổng, TRƯỚC mọi thao tác ghi: bị chặn ⇒ in lý do ra stderr và thoát
    mã MA_THOAT_CONG_KHOA."""
    ly_do = chan_ghi_cong_khoa(out_dir, gate)
    if ly_do:
        print(f"⛔ {ly_do}", file=sys.stderr)
        raise SystemExit(MA_THOAT_CONG_KHOA)


def mo(qms_dir: Path, gate: str, ma_capa: str, tac_nhan: Dict[str, str], ly_do: str) -> Dict[str, Any]:
    import capa as C  # noqa: PLC0415

    if gate not in Q.CONG:
        raise ValueError(f"cổng lạ {gate!r}")
    if not Q.co_noi_dung(ly_do):
        raise ValueError("mở khoá cần lý do")
    so = copy.deepcopy(doc_so(qms_dir))
    e = (so.get("cong") or {}).get(gate)
    if not e:
        raise ValueError(f"{gate} chưa có trong sổ khoá — chưa khoá thì không cần mở")
    if e.get("mo_boi_capa"):
        raise ValueError(f"{gate} đang mở bởi {e['mo_boi_capa']}")
    capa = C.doc_capa(qms_dir, ma_capa)
    if capa.get("trang_thai") not in CAPA_MO_DUOC:
        raise ValueError(f"{ma_capa} đang {capa.get('trang_thai')} — chỉ mở khoá khi CAPA ở {CAPA_MO_DUOC}")
    pham = set((capa.get("anh_huong") or {}).get("khau_phai_mo_lai") or []) | set(
        (capa.get("pham_vi") or {}).get("cong") or [])
    if gate not in pham:
        raise ValueError(f"{ma_capa} không nêu {gate} trong anh_huong.khau_phai_mo_lai/pham_vi.cong — cập nhật CAPA "
                         "(đánh giá ảnh hưởng) trước khi mở")
    e["mo_boi_capa"] = ma_capa
    e["mo_luc"] = Q.bay_gio()
    sau = [g for g in Q.CONG[Q.CONG.index(gate) + 1:] if g in so["cong"]]
    _luu_so(qms_dir, so, "MO_KHOA", gate, tac_nhan, f"mở khoá {gate} theo {ma_capa}: {ly_do}",
            {"capa": ma_capa, "khau_sau_da_khoa": sau})
    return {"gate": gate, "capa": ma_capa, "khau_sau_da_khoa": sau}


def main(argv: Optional[List[str]] = None) -> int:
    Q.ep_utf8()
    ap = argparse.ArgumentParser(description="Sổ khoá khâu nghiên cứu (Locking).")
    sub = ap.add_subparsers(dest="viec", required=True)
    p = sub.add_parser("kiem")
    p.add_argument("--study", required=True)
    p = sub.add_parser("chup")
    p.add_argument("--study", required=True)
    p.add_argument("--ghi", action="store_true")
    p.add_argument("--vai", default="he_thong", choices=[v for v in Q.VAI if v != "PI"])
    p.add_argument("--ma", default="so_khoa")
    p = sub.add_parser("mo")
    p.add_argument("--study", required=True)
    p.add_argument("--cong", required=True)
    p.add_argument("--capa", required=True)
    p.add_argument("--ly-do", required=True)
    p.add_argument("--vai", required=True, choices=[v for v in Q.VAI if v != "PI"])
    p.add_argument("--ma", required=True)
    a = ap.parse_args(argv)
    out = Q.thu_muc_de_tai(a.study)
    if not out.is_dir():
        print(f"❌ không có exports/{a.study}", file=sys.stderr)
        return 2
    qd = Q.thu_muc_qms(a.study)
    try:
        if a.viec == "kiem":
            kq = kiem(qd, out)
            if kq["chua_chup"] and not kq["do"]:
                print(f"⚪ {a.study}: chưa có sổ khoá — chạy `so_khoa.py chup --study {a.study} --ghi`")
                return 0
            nhan = "🔴" if kq["do"] else ("🟡" if kq["vang"] else "🟢")
            print(f"{nhan} sổ khoá {a.study}: nguyên vẹn {len(kq['xanh'])} cổng ({', '.join(kq['xanh']) or '—'})")
            for x in kq["do"]:
                print(f"  🔴 {x}")
            for x in kq["vang"]:
                print(f"  🟡 {x}")
            return 1 if kq["do"] else 0
        if a.viec == "chup":
            kq = chup(qd, out, a.study, {"vai": a.vai, "ma": a.ma}, ghi=a.ghi)
            dang = [g for g, k in kq["khoa_song"].items() if k]
            print(f"Chấm sống: đang khoá {', '.join(dang) or '—'}")
            for lo, g, ly in kq["viec"]:
                print(f"  {'🔴' if lo == 'KHOA_BI_PHA' else '•'} {ly}")
            if not kq["viec"]:
                print("  (sổ đã khớp — không có gì ghi)")
            elif not a.ghi:
                print("  (chạy thử — thêm --ghi để ghi sổ + vết kiểm toán)")
            return 1 if any(lo == "KHOA_BI_PHA" for lo, _, _ in kq["viec"]) else 0
        kq = mo(qd, a.cong, a.capa, {"vai": a.vai, "ma": a.ma}, a.ly_do)
        print(f"✅ đã mở khoá {kq['gate']} theo {kq['capa']}"
              + (f" — khâu sau đã khoá sẽ phải chấm lại khi {kq['gate']} khoá lại: {', '.join(kq['khau_sau_da_khoa'])}"
                 if kq["khau_sau_da_khoa"] else ""))
        return 0
    except ValueError as exc:
        print(f"❌ {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
