#!/usr/bin/env python3
"""Điền số vào sơ đồ luồng người tham gia từ tệp số liệu đi kèm và dữ liệu ĐÃ KHOÁ (22/12/2026).

Vì sao có (diễn tập trọn chuỗi hai đề tài): số người ở từng bước tuyển chọn đã nằm trong sổ khung mẫu, sổ chọn mẫu,
số tổng hợp HIS và dữ liệu khoá, nhưng `SO_DO_LUONG_<mã>.csv` vẫn đòi người gõ lại bằng tay.

Đề tài khai MỘT lần nguồn của từng hộp trong `exports/<mã>/_nguon-so-do-luong.json`:

  {"hop": [{"buoc": "<đúng tên hộp>", "n": <NGUỒN>, "ly_do": [<LÝ DO>, …]}, …]}

  NGUỒN  {"tep": "so_khung_mau.csv", "khoa": "N_khung_mau"}       dòng chi_so = khoá, cột gia_tri
         {"tep": "_so-chon.csv", "cot": "so_moi", "loc": {"loai_dong": "tong_hop"}}   tổng cột, các dòng đúng loc
         {"so_ho_so": true}                                       số hồ sơ trong dữ liệu khoá
         {"con_trong_luong": true}                                số hồ sơ chưa bị lý do nào ở các hộp trên loại
         {"tong": [<NGUỒN>, …]}  ·  {"hieu": [<NGUỒN>, <trừ>, …]}  ·  {"hop": "<tên hộp đứng trên>"}
         không khai "n" mà mọi lý do đều có số ⇒ n = tổng các lý do
  LÝ DO  {"nhan": "Dưới 18 tuổi", "dk": "tc_tuoi18 == 0"}         đếm trong dữ liệu khoá; mỗi hồ sơ chỉ tính ở lý do ĐẦU
                                                                  TIÊN gặp theo thứ tự sơ đồ, nên các lý do cộng đúng n
         {"nhan": …, "n": <NGUỒN>}  ·  {"nhan": …, "con_lai": true}   phần còn lại của n hộp
         thêm "chi_khi_co": true ⇒ chỉ in khi số khác 0

  python3 tools/so_do_luong_tu_dong.py kiem --study <mã>     # bản khai khớp sơ đồ, tệp, cột chưa (trước khi có dữ liệu)
  python3 tools/so_do_luong_tu_dong.py dien --study <mã>     # điền; `hinh_g6.py` tự gọi trước khi vẽ

Luật: không đoán số — hộp thiếu nguồn để trống cho người điền; số người đã gõ được GIỮ, lệch số máy tính ⇒ báo lệch,
không vẽ; tệp đi kèm phải đúng bản đã khoá cùng dữ liệu. Nguồn từng số ghi ở `NGUON_SO_DO_LUONG_<mã>.json`; số học và
số đưa vào phân tích vẫn do `hinh_g6.py` đối chiếu như với số người gõ.
Mã: 0 đạt/đã điền đủ · 1 còn hộp trống hoặc bản khai chưa khớp · 3 từ chối. Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import sys
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

TOOLS = Path(__file__).resolve().parent
BASE = TOOLS.parent
for _p in (str(TOOLS), str(BASE)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

CAN_KIEM = "Cần bác sĩ kiểm chứng."
TEP_KHAI = "_nguon-so-do-luong.json"
TEP_LUONG = "SO_DO_LUONG_{study}.csv"
TEP_NGUON = "NGUON_SO_DO_LUONG_{study}.json"
COT = ("buoc", "n", "loai", "nhanh", "ly_do")
KHOA_NGUON = ("tep", "so_ho_so", "con_trong_luong", "tong", "hieu", "hop")


class LoiKhai(ValueError):
    """Bản khai nguồn sai khuôn hoặc không khớp sơ đồ."""


class ChuaCo(Exception):
    """Chưa có số để điền (tệp chưa đưa vào, chưa khoá dữ liệu): hộp để trống, không phải lỗi."""


class LechSo(ValueError):
    """Số người đã gõ khác số tính từ nguồn, hoặc số nguồn mâu thuẫn nhau."""


def doc_khai(d: Path) -> Optional[Dict[str, Any]]:
    """Bản khai của đề tài; None = đề tài không khai (sơ đồ do người điền như trước)."""
    p = Path(d) / TEP_KHAI
    if not p.is_file():
        return None
    try:
        k = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise LoiKhai(f"không đọc được {TEP_KHAI}: {e}") from e
    if not isinstance(k, dict) or not isinstance(k.get("hop"), list) or not k["hop"]:
        raise LoiKhai(f"{TEP_KHAI} phải có danh sách «hop»")
    return k


def _nguon_trong(ng: Any) -> List[Dict[str, Any]]:
    """Mọi nguồn lá (gồm cả bản thân) của một biểu thức nguồn."""
    if not isinstance(ng, dict):
        return []
    con = [x for k in ("tong", "hieu") if isinstance(ng.get(k), list) for x in ng[k]]
    return [ng] + [y for x in con for y in _nguon_trong(x)]


def nguon_cua(khai: Dict[str, Any]) -> List[Dict[str, Any]]:
    return [y for h in khai["hop"] for ng in [h.get("n"), *(x.get("n") for x in h.get("ly_do") or [])]
            for y in _nguon_trong(ng)]


def dieu_kien(khai: Dict[str, Any]) -> List[str]:
    return [str(x["dk"]) for h in khai["hop"] for x in h.get("ly_do") or [] if x.get("dk")]


def tep_can(khai: Dict[str, Any]) -> Dict[str, Dict[str, List[str]]]:
    """{tệp: {"khoa": [dòng chi_so phải có], "cot": [cột phải có]}} — `so_lieu_kem.py` đòi đủ trước khi khoá dữ liệu."""
    ra: Dict[str, Dict[str, List[str]]] = {}
    for ng in nguon_cua(khai):
        if not ng.get("tep"):
            continue
        m = ra.setdefault(str(ng["tep"]), {"khoa": [], "cot": []})
        if ng.get("khoa"):
            them = {"khoa": [str(ng["khoa"])], "cot": ["chi_so", "gia_tri"]}
        else:
            them = {"khoa": [], "cot": [str(ng.get("cot")), *map(str, ng.get("loc") or {})]}
        for k, v in them.items():
            m[k] += [x for x in v if x not in m[k]]
    return ra


def _kiem_nguon(ng: Any, nhan: str, tren: Sequence[str]) -> List[str]:
    if not isinstance(ng, dict) or sum(k in ng for k in KHOA_NGUON) != 1:
        return [f"{nhan}: nguồn phải có đúng một trong {', '.join(KHOA_NGUON)}"]
    if "tep" in ng and bool(ng.get("khoa")) == bool(ng.get("cot")):
        return [f"{nhan}: nguồn từ tệp cần «khoa» hoặc «cot» (một trong hai)"]
    if "hop" in ng and ng["hop"] not in tren:
        return [f"{nhan}: «{ng['hop']}» không phải hộp đứng trên"]
    loi: List[str] = []
    for k in ("tong", "hieu"):
        if k in ng:
            if not isinstance(ng[k], list) or len(ng[k]) < 2:
                return [f"{nhan}: «{k}» cần từ hai nguồn"]
            loi += [x for con in ng[k] for x in _kiem_nguon(con, nhan, tren)]
    return loi


def kiem_khai(khai: Dict[str, Any], dong: Optional[Sequence[Dict[str, str]]] = None,
              cot_co: Optional[set] = None) -> List[str]:
    """Lỗi của bản khai: sai khuôn, hộp không khớp sơ đồ `dong`, điều kiện dùng cột ngoài `cot_co`."""
    import bien_phai_sinh as BPS  # noqa: PLC0415

    loi: List[str] = []
    ten = [str(h.get("buoc") or "") for h in khai["hop"]]
    if dong is not None:
        hop = [r["buoc"] for r in dong]
        loi += [f"hộp «{x}» không có trong sơ đồ" for x in ten if x not in hop]
        loi += [f"hộp «{x}» của sơ đồ chưa khai nguồn" for x in hop if x not in ten]
        if not loi and ten != hop:
            loi.append("thứ tự hộp khác sơ đồ")
    if len(set(ten)) != len(ten):
        loi.append("tên hộp lặp lại — bản khai chỉ dùng cho sơ đồ mỗi hộp một tên")
    for i, h in enumerate(khai["hop"]):
        nhan, ly = f"hộp «{ten[i]}»", h.get("ly_do") or []
        if h.get("n") is not None:
            loi += _kiem_nguon(h["n"], nhan, ten[:i])
        elif not ly or any(x.get("con_lai") for x in ly):
            loi.append(f"{nhan}: chưa khai «n» và lý do không đủ để cộng ra n")
        if sum(bool(x.get("con_lai")) for x in ly) > 1:
            loi.append(f"{nhan}: chỉ một lý do được là phần còn lại")
        for x in ly:
            n2 = f"{nhan}, lý do «{x.get('nhan')}»"
            if not str(x.get("nhan") or "").strip() or any(c in str(x.get("nhan")) for c in ";="):
                loi.append(f"{n2}: nhãn trống hoặc có dấu «;», «=»")
            if sum(bool(x.get(k)) for k in ("dk", "n", "con_lai")) != 1:
                loi.append(f"{n2}: cần đúng một trong dk, n, con_lai")
            elif x.get("n"):
                loi += _kiem_nguon(x["n"], n2, ten[:i])
            elif x.get("dk"):
                try:
                    cot = BPS.cot_cua_cay(BPS.phan_tich(str(x["dk"])))
                except BPS.LoiCongThuc as e:
                    loi.append(f"{n2}: điều kiện sai — {e}")
                    continue
                la = [c for c in cot if cot_co is not None and c not in cot_co]
                if la:
                    loi.append(f"{n2}: cột không có trong từ điển hay biến phái sinh: {', '.join(la)}")
    return loi


def _so_nguyen(v: Any, nhan: str) -> int:
    try:
        x = float(str(v).strip().replace(",", "."))
    except ValueError as e:
        raise ChuaCo(f"{nhan} chưa có số") from e
    if x != int(x) or x < 0:
        raise LechSo(f"{nhan} = {v}: phải là số nguyên không âm")
    return int(x)


class _Tinh:
    """Tính lần lượt từng hộp; nhớ hồ sơ đã bị loại để một hồ sơ không bị đếm hai lần."""

    def __init__(self, d: Path, nap_df: Callable[[Sequence[str]], Any], cot: Sequence[str]):
        self.d, self._nap, self._cot = Path(d), nap_df, list(cot)
        self._df: Any = None
        self.con: Any = None
        self.n_hop: Dict[str, int] = {}

    @property
    def df(self) -> Any:
        if self._df is None:
            import numpy as np  # noqa: PLC0415

            self._df = self._nap(self._cot)
            self.con = np.ones(len(self._df), dtype=bool)
        return self._df

    def tep(self, rel: str) -> List[Dict[str, str]]:
        import phan_tich_sap_bo_sung as PTS  # noqa: PLC0415

        try:
            return PTS.doc_csv(PTS.tep_de_tai(self.d, rel))
        except (PTS.KhongDoDuoc, PTS.TuChoi) as e:
            raise ChuaCo(str(e)) from e

    def gia_tri(self, ng: Dict[str, Any]) -> Tuple[int, str]:
        """(số, câu nói số đó lấy ở đâu)."""
        if "tep" in ng:
            hang, rel = self.tep(str(ng["tep"])), str(ng["tep"])
            if ng.get("khoa"):
                v = [r.get("gia_tri") for r in hang if (r.get("chi_so") or "").strip() == ng["khoa"]]
                if len(v) != 1:
                    raise ChuaCo(f"{rel} {'chưa có' if not v else 'lặp'} dòng «{ng['khoa']}»")
                return _so_nguyen(v[0], f"{rel} dòng «{ng['khoa']}»"), f"{rel}, dòng {ng['khoa']}"
            loc = ng.get("loc") or {}
            chon = [r for r in hang if all((r.get(k) or "").strip() == str(v) for k, v in loc.items())]
            if not chon:
                raise ChuaCo(f"{rel} chưa có dòng số liệu nào cho cột {ng['cot']}")
            return (sum(_so_nguyen(r.get(ng["cot"]), f"{rel} cột {ng['cot']}") for r in chon),
                    f"{rel}, tổng cột {ng['cot']}" + (f" ({len(chon)} dòng)" if len(chon) > 1 else ""))
        if "so_ho_so" in ng:
            return len(self.df), "số hồ sơ trong dữ liệu đã khoá"
        if "con_trong_luong" in ng:
            _ = self.df
            return int(self.con.sum()), "số hồ sơ trong dữ liệu đã khoá sau khi trừ các lý do loại ở trên"
        if "hop" in ng:
            if ng["hop"] not in self.n_hop:
                raise ChuaCo(f"hộp «{ng['hop']}» chưa có số")
            return self.n_hop[ng["hop"]], f"hộp «{ng['hop']}»"
        dau, ds = ("+", ng["tong"]) if "tong" in ng else ("−", ng["hieu"])
        gt = [self.gia_tri(x) for x in ds]
        so = sum(x for x, _ in gt) if dau == "+" else gt[0][0] - sum(x for x, _ in gt[1:])
        return so, f" {dau} ".join(f"{x} ({c})" for x, c in gt)

    def dem(self, dk: str) -> int:
        """Số hồ sơ CÒN trong luồng thoả điều kiện; các hồ sơ đó ra khỏi luồng từ đây."""
        import phan_tich_sap_bo_sung as PTS  # noqa: PLC0415

        mat_na = PTS.danh_gia(self.df, dk) & self.con
        self.con = self.con & ~mat_na
        return int(mat_na.sum())

    def hop(self, h: Dict[str, Any]) -> Dict[str, Any]:
        ly: List[Dict[str, Any]] = []
        for x in h.get("ly_do") or []:
            if x.get("dk"):
                ly.append({**x, "so": self.dem(str(x["dk"])), "cau": f"dữ liệu đã khoá, {x['dk']}"})
            elif x.get("n"):
                so, cau = self.gia_tri(x["n"])
                ly.append({**x, "so": so, "cau": cau})
            else:
                ly.append({**x, "so": None, "cau": "phần còn lại của hộp"})
        da = sum(x["so"] for x in ly if x["so"] is not None)
        n, cau = self.gia_tri(h["n"]) if h.get("n") is not None else (da, "tổng các lý do")
        for x in ly:
            if x["so"] is None:
                x["so"] = n - da
        if n < 0 or any(x["so"] < 0 for x in ly) or (ly and sum(x["so"] for x in ly) != n):
            raise LechSo(f"hộp «{h['buoc']}»: n = {n} ({cau}) không khớp các lý do "
                         + "; ".join(f"{x['nhan']}: {x['so']}" for x in ly))
        self.n_hop[h["buoc"]] = n
        in_ra = [x for x in ly if x["so"] or not x.get("chi_khi_co")]
        return {"buoc": h["buoc"], "n": n, "nguon": cau, "ly_do": "; ".join(f"{x['nhan']}: {x['so']}" for x in in_ra),
                "nguon_ly_do": {x["nhan"]: x["cau"] for x in in_ra}}


def tinh(d: Path, khai: Dict[str, Any], nap_df: Callable[[Sequence[str]], Any]) -> Dict[str, Any]:
    """{"hop": {tên: {...}}, "chua_co": {tên: lý do}}; ném LechSo khi các nguồn mâu thuẫn."""
    import bien_phai_sinh as BPS  # noqa: PLC0415

    cot = list(dict.fromkeys(c for dk in dieu_kien(khai) for c in BPS.cot_cua_cay(BPS.phan_tich(dk))))
    may, ra, cho = _Tinh(d, nap_df, cot), {}, {}
    for h in khai["hop"]:
        try:
            ra[h["buoc"]] = may.hop(h)
        except ChuaCo as e:
            cho[h["buoc"]] = str(e)
    return {"hop": ra, "chua_co": cho}


def _doc_bang(p: Path) -> List[Dict[str, str]]:
    with p.open(encoding="utf-8-sig", newline="") as fh:
        return [{c: (r.get(c) or "") for c in COT} for r in csv.DictReader(fh)]


def _ghi_bang(p: Path, dong: Sequence[Dict[str, str]]) -> None:
    dem = io.StringIO()
    w = csv.DictWriter(dem, COT, lineterminator="\n")
    w.writeheader()
    w.writerows(dong)
    p.write_text(dem.getvalue(), encoding="utf-8", newline="\n")


def _bo_so(ly_do: str) -> str:
    """Chuỗi lý do đã có số nào chưa: mẫu trống «A: ; B: » ⇒ rỗng."""
    return ly_do.strip() if any(x.strip().rstrip(".")[-1:].isdigit() for x in ly_do.split(";")) else ""


def dien(study: str, d: Path, nap_df: Callable[[Sequence[str]], Any]) -> Optional[Dict[str, Any]]:
    """Điền sơ đồ của đề tài; None = đề tài không khai nguồn. Ném LoiKhai/LechSo khi không được phép điền."""
    khai = doc_khai(d)
    p = Path(d) / TEP_LUONG.format(study=study)
    if khai is None or not p.is_file():
        return None
    dong = _doc_bang(p)
    loi = kiem_khai(khai, dong)
    if loi:
        raise LoiKhai(f"{TEP_KHAI}: " + " | ".join(loi[:4]))
    p_ng = Path(d) / TEP_NGUON.format(study=study)
    try:
        truoc = {h["buoc"]: h for h in json.loads(p_ng.read_text(encoding="utf-8")).get("hop") or []}
    except (OSError, ValueError, AttributeError, KeyError, TypeError):
        truoc = {}
    kq = tinh(d, khai, nap_df)
    lech: List[str] = []
    for r in dong:
        h = kq["hop"].get(r["buoc"])
        cu = truoc.get(r["buoc"]) or {}
        may_ghi = bool(cu) and (r["n"].strip(), r["ly_do"]) == (str(cu.get("n")), cu.get("ly_do"))
        if h is None:
            if may_ghi:  # nguồn không còn dùng được ⇒ số máy ghi lần trước cũng không còn căn cứ
                r["n"] = ""
            continue
        if r["n"].strip() and not may_ghi and r["n"].strip() != str(h["n"]):
            lech.append(f"«{r['buoc']}»: đã gõ {r['n'].strip()}, nguồn cho {h['n']} ({h['nguon']})")
            continue
        r["n"] = str(h["n"])
        if may_ghi or not _bo_so(r["ly_do"]):
            r["ly_do"] = h["ly_do"]
    if lech:
        raise LechSo("số trong sơ đồ khác số tính từ nguồn — " + " | ".join(lech[:4]))
    _ghi_bang(p, dong)
    p_ng.write_text(json.dumps({"ghi_chu": "Nguồn của từng số máy điền vào sơ đồ luồng. " + CAN_KIEM,
                                "hop": list(kq["hop"].values()), "chua_co": kq["chua_co"]},
                               ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    return kq


def cot_cua_de_tai(d: Path, study: str) -> set:
    """Cột dùng được trong điều kiện: từ điển G5/bộ biến (không định danh) và biến phái sinh."""
    import phan_tich_sap_bo_sung as PTS  # noqa: PLC0415

    tu, ps = PTS._cot_duoc_phep(Path(d), study)
    return tu | ps


def main(argv: Optional[List[str]] = None) -> int:
    for luong in (sys.stdout, sys.stderr):
        try:
            luong.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
        except (AttributeError, ValueError):
            pass
    ap = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    ap.add_argument("lenh", choices=("kiem", "dien"))
    ap.add_argument("--study", required=True)
    a = ap.parse_args(argv)
    d = BASE / "exports" / a.study
    try:
        khai = doc_khai(d)
        if khai is None:
            print(f"Đề tài chưa khai {TEP_KHAI}: sơ đồ luồng do người điền.")
            return 1
        if a.lenh == "kiem":
            p = d / TEP_LUONG.format(study=a.study)
            loi = kiem_khai(khai, _doc_bang(p) if p.is_file() else None, cot_cua_de_tai(d, a.study))
            for x in loi:
                print(f"🔴 {x}")
            for rel, m in tep_can(khai).items():
                print(f"   cần {rel}: " + "; ".join(([f"dòng {', '.join(m['khoa'])}"] if m["khoa"] else [])
                                                    + [f"cột {', '.join(m['cot'])}"]))
            print(("🔴 chưa khớp" if loi else f"✅ {len(khai['hop'])} hộp đều có nguồn") + f". {CAN_KIEM}")
            return 1 if loi else 0
        import hinh_g6 as HG  # noqa: PLC0415

        kq = dien(a.study, d, lambda cot: HG._nap_mac_dinh(a.study, cot, None))
    except (LoiKhai, LechSo) as e:
        print(f"⛔ {e}")
        return 3
    except Exception as e:  # noqa: BLE001 — chưa khoá dữ liệu, SAP chưa khoá…: nói lý do, không điền
        print(f"⛔ chưa điền được: {type(e).__name__}: {str(e)[:300]}")
        return 3
    if kq is None:
        print("Chưa có sơ đồ để điền: chạy phân tích G6 một lần để hệ dựng mẫu.")
        return 1
    for h in kq["hop"].values():
        print(f"✅ {h['buoc']}: {h['n']} ← {h['nguon']}")
    for ten, ly in kq["chua_co"].items():
        print(f"🟠 {ten}: {ly}")
    print(CAN_KIEM)
    return 1 if kq["chua_co"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
