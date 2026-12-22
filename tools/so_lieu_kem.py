#!/usr/bin/env python3
"""Tệp số liệu thực địa ĐI KÈM bộ dữ liệu chính: sổ khung mẫu, sổ chọn mẫu và từ chối, số tổng hợp HIS, bản trích lại.

Vì sao có (22/12/2026, diễn tập trọn chuỗi BTM): SAP có phân tích đọc thêm tệp ngoài bộ dữ liệu chính, nhưng tới khi
chạy xong SAP hệ mới báo «chưa có tệp đầu vào» — lúc đó dữ liệu đã khoá, tệp đưa vào sau không được bản khoá nào
chứng nhận.

  1. Danh sách tệp cần và khuôn cột đọc từ CHÍNH đặc tả phân tích `G6_DAC_TA_SAP.json` (không có danh sách thứ hai).
  2. Kiểm trước khi khoá: có tệp, đúng cột, có dòng số liệu, không định danh. Thiếu ⇒ `lock_analysis_dataset.py` từ
     chối khoá. Tệp và dòng số mà sơ đồ luồng cần (`_nguon-so-do-luong.json`) cũng được đòi ở đây.
  3. Bản khoá ghi SHA-256 từng tệp; khi phân tích, tệp khác bản khoá ⇒ từ chối chạy.

  python3 tools/so_lieu_kem.py xem --study <mã>                     # cần tệp nào, đã có chưa
  python3 tools/so_lieu_kem.py mau --study <mã>                     # dựng sẵn khuôn tệp còn thiếu để người điền
  python3 tools/so_lieu_kem.py nhan --study <mã> --tep <TỆP> [--cho trich_lai/ban_trich_lai.csv]

`nhan` chép tệp CSV vào đúng chỗ trong thư mục đề tài sau khi kiểm đạt; bản trích lại gõ trong mẫu Excel của đề tài
(.xlsx/.sav) được chuyển sang CSV bằng cùng bộ kiểm từng ô của `nhap_lieu_excel.py`; bản xuất REDCap dạng dài được xoay
thành một dòng mỗi hồ sơ. Tệp cũ khác nội dung được giữ lại (đổi tên), không xoá. Dữ liệu đã khoá ⇒ từ chối.
`mau` tạo tệp chỉ có tiêu đề cột và tên chỉ số, ô số để trống, không ghi đè tệp đã có.
Mã: 0 đủ/đã nhận · 1 còn thiếu hoặc chưa đạt · 3 từ chối.
Cần bác sĩ kiểm chứng.
"""

from __future__ import annotations

import argparse
import contextlib
import csv
import hashlib
import io
import json
import shutil
import sys
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

TOOLS = Path(__file__).resolve().parent
BASE = TOOLS.parent
for _p in (str(TOOLS), str(BASE)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

CAN_KIEM = "Cần bác sĩ kiểm chứng."
TEP_DAC_TA = "G6_DAC_TA_SAP.json"
TEP_PHAI_SINH = "_bien-phai-sinh.csv"
TEP_KHOA = "DATA_LOCK_manifest.json"
KHOA_MANIFEST = "so_lieu_kem"
#: khoá cấu hình của đặc tả mang đường dẫn tệp (cùng tên với `phan_tich_sap_bo_sung.kiem_cau_hinh`)
KHOA_TEP = ("tep_khung", "tep_so", "tep_rut", "tep_n_tang", "tep_bo_ve", "tep_a", "tep_b")
COT_SO_CHON_MAU = ("loai_dong", "so_duoc_chon", "so_khong_vao_kham", "so_khong_du_tieu_chuan", "so_khong_gap", "so_moi",
                   "so_dong_y", "so_tu_choi")
COT_BO_VE = ("luot_lay_so", "luot_bo_ve", "cho_trung_vi", "cho_p25", "cho_p75")
TEN = {"tep_khung": "sổ khung mẫu (số tổng hợp)", "tep_so": "sổ chọn mẫu và từ chối",
       "tep_rut": "số phiếu rút theo yêu cầu",
       "tep_n_tang": "số lượt khám theo ngày × khung giờ từ HIS", "tep_bo_ve": "số tổng hợp người bỏ về từ HIS",
       "tep_a": "bản chụp số liệu của người trích chính", "tep_b": "bản trích lại độc lập"}


def _doc_json(p: Path) -> Dict[str, Any]:
    try:
        d = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return d if isinstance(d, dict) else {}


def bam(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def tep_can(dt: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
    """{đường dẫn tương đối: {ten, phan_tich, cot, khoa_khung?, khoa_luong?, trich_lai?}} đọc từ đặc tả phân tích."""
    ra: Dict[str, Dict[str, Any]] = {}
    for p in dt.get("phan_tich") or []:
        ch = ((p or {}).get("tham_so") or {}).get("cau_hinh") if isinstance(p, dict) else None
        if not isinstance(ch, dict):
            continue
        for k in KHOA_TEP:
            rel = ch.get(k)
            if not isinstance(rel, str) or not rel:
                continue
            m = ra.setdefault(rel, {"ten": TEN[k], "phan_tich": [], "cot": []})
            m["phan_tich"].append(str(p.get("id")))
            cot: List[str] = []
            if k == "tep_khung":
                cot, m["khoa_khung"] = ["chi_so", "gia_tri"], str(ch.get("khoa_khung") or "")
            elif k == "tep_so":
                cot = [*COT_SO_CHON_MAU, *(str(v.get("so")) for v in (ch.get("so_sanh") or {}).values()
                                           if isinstance(v, dict) and v.get("so"))]
            elif k == "tep_rut":
                cot, m["khoa_luong"] = ["chi_so", "gia_tri"], [str(ch.get("khoa_rut") or "")]
            elif k == "tep_n_tang":
                cot = [str(ch.get("bien_ngay")), str(ch.get("bien_khung")), "N_h"]
            elif k == "tep_bo_ve":
                cot = list(COT_BO_VE)
            else:
                m["trich_lai"] = str(ch.get("khoa"))
                cot = [m["trich_lai"], *map(str, ch.get("bien_phan_loai") or []), *map(str, ch.get("bien_dem") or [])]
            m["cot"] += [c for c in cot if c not in m["cot"]]
    return ra


def can_cua_de_tai(d: Path) -> Dict[str, Dict[str, Any]]:
    """Tệp đi kèm của đề tài: theo đặc tả phân tích, cộng cột và dòng số mà sơ đồ luồng lấy (một tệp khai một lần)."""
    import so_do_luong_tu_dong as SDL  # noqa: PLC0415

    ra = tep_can(_doc_json(Path(d) / TEP_DAC_TA))
    for rel, m in SDL.tep_can(SDL.doc_khai(d) or {"hop": []}).items():
        x = ra.setdefault(rel, {"ten": "số tổng hợp cho sơ đồ luồng", "phan_tich": [], "cot": []})
        x["phan_tich"].append("sơ đồ luồng")
        x["cot"] += [c for c in m["cot"] if c not in x["cot"]]
        x["khoa_luong"] = list(dict.fromkeys([*(x.get("khoa_luong") or []), *m["khoa"]]))
    return ra


def _phai_sinh(d: Path) -> set:
    """Tên biến phái sinh: vắng trong bản trích là đúng, công cụ phân tích tự tính trên từng bản."""
    p = d / TEP_PHAI_SINH
    return {(r.get("ten_bien") or "").strip() for r in _doc_bang(p)} - {""} if p.is_file() else set()


def _doc_bang(p: Path) -> List[Dict[str, str]]:
    with p.open(encoding="utf-8-sig", newline="") as fh:
        return [r for r in csv.DictReader(fh) if any((v or "").strip() for v in r.values() if isinstance(v, str))]


def _so_duong(v: Any) -> bool:
    try:
        return float(str(v).strip().replace(",", ".")) > 0
    except ValueError:
        return False


def _so_dem(v: Any) -> bool:
    """Số đếm: nguyên, không âm (0 là số thật, ô trống thì không)."""
    try:
        x = float(str(v).strip().replace(",", "."))
    except ValueError:
        return False
    return x >= 0 and x == int(x)


def _kiem_dinh_danh(p: Path) -> List[str]:
    """Quét định danh bằng đúng bộ quét của cổng tiếp nhận; chỉ miễn mẫu ngày cho cột ngày thực địa (tên «ngay…»)."""
    import import_real_dataset as RDI  # noqa: PLC0415

    with p.open(encoding="utf-8-sig", newline="") as fh:
        cot = next(csv.reader(fh), [])
    ngay = frozenset(c for c in map(RDI._normalize_header, cot) if c.startswith("ngay"))
    return [f"cột «{x.get('column')}»: {x.get('type')}" for x in RDI._scan_csv(p, exempt_date_columns=ngay)["issues"]
            if x.get("severity") == "blocker"]


def kiem_mot_tep(p: Path, can: Dict[str, Any], phai_sinh: Sequence[str] = ()) -> List[str]:
    """Lý do tệp chưa dùng được (rỗng = đạt)."""
    try:
        if p.suffix.lower() == ".json":
            return [] if _so_duong(_doc_json(p).get(can.get("khoa_khung") or "")) else [
                f"chưa ghi số dương ở khoá «{can.get('khoa_khung')}»"]
        dong = _doc_bang(p)
        with p.open(encoding="utf-8-sig", newline="") as fh:
            co = {c.strip() for c in next(csv.reader(fh), [])}
    except (OSError, UnicodeDecodeError, csv.Error) as e:
        return [f"không đọc được ({type(e).__name__})"]
    thieu = [c for c in can["cot"] if c not in co and c not in phai_sinh]
    if thieu:
        return ["thiếu cột: " + ", ".join(thieu)]
    if not dong:
        return ["mới có dòng tiêu đề, chưa có số liệu"]
    loi: List[str] = []
    if can.get("trich_lai"):
        ma = [(r.get(can["trich_lai"]) or "").strip() for r in dong]
        if "" in ma or len(set(ma)) != len(ma):
            loi.append(f"mỗi hồ sơ phải đúng một dòng: cột «{can['trich_lai']}» có ô trống hoặc mã lặp")
    if can.get("khoa_khung") and not any((r.get("chi_so") or "").strip() == can["khoa_khung"]
                                         and _so_duong(r.get("gia_tri")) for r in dong):
        loi.append(f"chưa có dòng «{can['khoa_khung']}» với số dương")
    for k in can.get("khoa_luong") or []:
        so = [r.get("gia_tri") for r in dong if (r.get("chi_so") or "").strip() == k]
        if k != can.get("khoa_khung") and (len(so) != 1 or not _so_dem(so[0])):
            loi.append(f"cần đúng một dòng «{k}» với số đếm (0 nếu không có ai)")
    if "loai_dong" in can["cot"] and not any((r.get("loai_dong") or "").strip() == "tong_hop" for r in dong):
        loi.append("chưa có dòng tong_hop nào")
    return loi + [f"có dấu hiệu định danh — {x}" for x in _kiem_dinh_danh(p)]


def danh_gia(d: Path) -> Dict[str, Any]:
    """Đo mọi tệp đi kèm của đề tài ở thư mục `d`: {"tep": {rel: {...}}, "loi": [câu lý do]}; không cần tệp ⇒ rỗng."""
    dt_p = Path(d) / TEP_DAC_TA
    if not dt_p.is_file():
        return {"tep": {}, "loi": []}
    dt = _doc_json(dt_p)
    if not dt:
        return {"tep": {}, "loi": [f"không đọc được {TEP_DAC_TA}"]}
    ps, ra, loi = _phai_sinh(Path(d)), {}, []
    try:
        can_het = can_cua_de_tai(Path(d))
    except ValueError as e:
        return {"tep": {}, "loi": [str(e)]}
    for rel, can in can_het.items():
        p = (Path(d) / rel).resolve()
        if not p.is_relative_to(Path(d).resolve()):
            ly = ["đường dẫn ra ngoài thư mục đề tài"]
        else:
            ly = kiem_mot_tep(p, can, ps) if p.is_file() else ["chưa có tệp"]
        ra[rel] = {**can, "co": p.is_file(), "loi": ly, "sha256": bam(p) if p.is_file() and not ly else None}
        loi += [f"{rel} ({can['ten']}; dùng cho {', '.join(can['phan_tich'])}): {x}" for x in ly]
    return {"tep": ra, "loi": loi}


def _dong_can(m: Dict[str, Any]) -> List[str]:
    """Tên các dòng chỉ số phải có trong tệp hai cột chi_so, gia_tri."""
    return list(dict.fromkeys([x for x in [m.get("khoa_khung"), *(m.get("khoa_luong") or [])] if x]))


def khuon_thieu(d: Path) -> Dict[Path, Dict[str, Any]]:
    """Tệp số tổng hợp chưa có mà máy dựng khuôn được. Bản trích lại không ở đây: nó dùng mẫu nhập liệu Excel."""
    ra = {(Path(d) / rel).resolve(): m for rel, m in can_cua_de_tai(d).items() if not m.get("trich_lai")}
    return {p: m for p, m in ra.items()
            if p.suffix.lower() == ".csv" and not p.exists() and p.is_relative_to(Path(d).resolve())}


def dung_mau(d: Path) -> List[Path]:
    """Dựng khuôn các tệp còn thiếu: tiêu đề cột và tên chỉ số, ô số để trống."""
    ra: List[Path] = []
    for p, m in khuon_thieu(d).items():
        dem = io.StringIO()
        w = csv.writer(dem, lineterminator="\n")
        w.writerow(m["cot"])
        w.writerows([k, ""] for k in _dong_can(m))
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(dem.getvalue(), encoding="utf-8-sig", newline="\n")
        ra.append(p)
    return ra


def mo_ta_can(d: Path) -> List[str]:
    """Câu nhắc người đưa dữ liệu: tệp nào còn thiếu, gồm cột gì."""
    ps = _phai_sinh(Path(d))
    return [f"{rel} — {m['ten']}; cột: {', '.join(c for c in m['cot'] if c not in ps)}"
            + (f"; có dòng {', '.join(_dong_can(m))}" if _dong_can(m) else "") + f" ({'; '.join(m['loi'])})"
            for rel, m in danh_gia(d)["tep"].items() if m["loi"]]


def lech_ban_khoa(d: Path, rel: str) -> Optional[str]:
    """Lý do tệp `rel` không phải bản đã khoá cùng dữ liệu; None = khớp, hoặc bản khoá lập trước khi có quy định này."""
    mf = _doc_json(Path(d) / TEP_KHOA)
    if not isinstance(mf.get(KHOA_MANIFEST), dict):
        return None
    cu = mf[KHOA_MANIFEST].get(rel)
    if not cu:
        return (f"{rel} không có trong bản khoá dữ liệu — đưa tệp vào rồi khoá lại (đã ký G5 thì mở phiên bản mới "
                "qua CAPA)")
    return None if bam(Path(d) / rel) == cu else f"{rel} đã đổi sau khi khoá dữ liệu (SHA-256 khác bản khoá)"


def _sang_csv(study: str, tep: Path, tam: Path) -> Path:
    """Bản trích lại gõ trong mẫu Excel/SPSS của đề tài ⇒ CSV, qua đúng bộ kiểm từng ô của hệ nhập liệu."""
    import nhap_lieu_excel as NLE  # noqa: PLC0415

    ra = io.StringIO()
    with contextlib.redirect_stdout(ra):
        ma = NLE.main(["nhap", "--study", study, "--excel", str(tep), "--ra", str(tam)])
    csvs = sorted(p for p in tam.rglob("*.csv") if "loi" not in p.name.lower())
    if ma or len(csvs) != 1:
        raise ValueError("bộ nhập liệu chưa nhận tệp này:\n" + "\n".join(ra.getvalue().strip().splitlines()[-12:]))
    return csvs[0]


def _xoay_neu_dai(study: str, tep: Path, tam: Path) -> Path:
    """Bản xuất REDCap dạng dài (dòng gốc + dòng form lặp) ⇒ một dòng mỗi hồ sơ, bằng chính `bien_phai_sinh xoay`."""
    with tep.open(encoding="utf-8-sig", newline="") as fh:
        if "redcap_repeat_instrument" not in next(csv.reader(fh), []):
            return tep
    import bien_phai_sinh as BPS  # noqa: PLC0415

    ra, dich = io.StringIO(), tam / "rong" / tep.name
    with contextlib.redirect_stdout(ra), contextlib.redirect_stderr(ra):
        ma = BPS.main(["xoay", "--study", study, "--vao", str(tep), "--ra", str(dich)])
    if ma or not dich.is_file():
        raise ValueError("chưa xoay được bản dạng dài:\n" + "\n".join(ra.getvalue().strip().splitlines()[-12:]))
    return dich


def nhan(study: str, tep: Path, cho: Optional[str] = None, *, exports: Optional[Path] = None) -> Path:
    """Kiểm rồi chép một tệp đi kèm vào đúng chỗ. ValueError khi không nhận được (kèm lý do)."""
    d = (exports or BASE / "exports") / study
    if _doc_json(d / TEP_KHOA).get("status") == "LOCKED_FOR_ANALYSIS":
        raise ValueError("dữ liệu đã khoá: không nhận thêm tệp; muốn sửa phải mở phiên bản mới qua CAPA")
    can = can_cua_de_tai(d)
    if not cho:
        hop = [r for r in can if Path(r).stem.lower().lstrip("_") == tep.stem.lower().lstrip("_")]
        if len(hop) != 1:
            raise ValueError(f"không rõ «{tep.name}» là tệp nào — thêm --cho; các tệp cần: "
                             f"{', '.join(can) or '(không có)'}")
        cho = hop[0]
    if cho not in can:
        raise ValueError(f"kế hoạch phân tích không cần tệp «{cho}»; các tệp cần: {', '.join(can) or '(không có)'}")
    if not tep.is_file():
        raise ValueError(f"không thấy tệp {tep}")
    with tempfile.TemporaryDirectory(prefix="so_lieu_kem_") as tam:
        nguon = tep
        if tep.suffix.lower() in (".xlsx", ".xlsm", ".sav"):
            if not can[cho].get("trich_lai"):
                raise ValueError("tệp số tổng hợp cần ở dạng CSV (Excel: Lưu thành → CSV UTF-8)")
            nguon = _sang_csv(study, tep, Path(tam))
        elif tep.suffix.lower() != Path(cho).suffix.lower():
            raise ValueError(f"cần tệp {Path(cho).suffix}, nhận được {tep.suffix or '(không đuôi)'}")
        if can[cho].get("trich_lai"):
            nguon = _xoay_neu_dai(study, nguon, Path(tam))
        loi = kiem_mot_tep(nguon, can[cho], _phai_sinh(d))
        if loi:
            raise ValueError(f"{tep.name} chưa đạt: " + "; ".join(loi))
        dich = d / cho
        if dich.is_file() and bam(dich) != bam(nguon):
            dich.rename(dich.with_name(f"{dich.stem}.thay-{datetime.now():%Y%m%d-%H%M%S}{dich.suffix}"))
        dich.parent.mkdir(parents=True, exist_ok=True)
        if not dich.is_file():
            shutil.copyfile(nguon, dich)
    return dich


def main(argv: Optional[List[str]] = None) -> int:
    for luong in (sys.stdout, sys.stderr):
        try:
            luong.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
        except (AttributeError, ValueError):
            pass
    ap = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0] + " " + CAN_KIEM)
    sub = ap.add_subparsers(dest="lenh", required=True)
    x = sub.add_parser("xem", help="cần tệp nào, đã đạt chưa")
    x.add_argument("--study", required=True)
    x.add_argument("--json", action="store_true")
    m = sub.add_parser("mau", help="dựng khuôn tệp số tổng hợp còn thiếu (ô số trống)")
    m.add_argument("--study", required=True)
    n = sub.add_parser("nhan", help="kiểm rồi chép một tệp vào đúng chỗ")
    n.add_argument("--study", required=True)
    n.add_argument("--tep", type=Path, required=True)
    n.add_argument("--cho", help="tên tệp trong đặc tả (khi tên tệp đưa vào không trùng)")
    a = ap.parse_args(argv)
    if a.lenh == "nhan":
        try:
            dich = nhan(a.study, a.tep.expanduser().resolve(), a.cho)
        except ValueError as e:
            print(f"⛔ {e}")
            return 3
        print(f"✅ đã nhận: {dich}")
        return 0
    if a.lenh == "mau":
        if not (BASE / "exports" / a.study).is_dir():
            print(f"⛔ không có đề tài «{a.study}»")
            return 3
        try:
            tao = dung_mau(BASE / "exports" / a.study)
        except ValueError as e:
            print(f"⛔ {e}")
            return 3
        for p in tao:
            print(f"✅ đã dựng khuôn, điền số rồi lưu lại: {p}")
        if not tao:
            print("Không còn tệp số tổng hợp nào cần dựng khuôn.")
        return 0
    kq = danh_gia(BASE / "exports" / a.study)
    if a.json:
        print(json.dumps(kq, ensure_ascii=False, indent=1))
    else:
        for rel, m in kq["tep"].items():
            print(f"{'🟠' if m['loi'] else '✅'} {rel} — {m['ten']}" + (f": {'; '.join(m['loi'])}" if m["loi"] else ""))
        if not kq["tep"] and not kq["loi"]:
            print("Kế hoạch phân tích không cần tệp số liệu đi kèm.")
        print(CAN_KIEM)
    return 1 if kq["loi"] else 0


if __name__ == "__main__":
    import moi_truong_venv as _MV  # thiếu thư viện ⇒ chạy lại bằng ~/.ebm-venv

    _MV.dam_bao_moi_truong(__file__)
    sys.exit(main())
