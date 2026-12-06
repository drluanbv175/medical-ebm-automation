#!/usr/bin/env python3
"""Ma trận CHUỖI CHUẨN theo cổng G0–G10 (06/12/2026): cửa vào → bộ sinh → cửa ra nội dung → cửa ra trình bày.

Bác sĩ 06/12/2026: «…với vấn đề về chuẩn hoá từ dữ liệu đầu vào, có bộ sinh riêng và cửa ra hay đầu ra đã được đúng
tiêu chuẩn, chuẩn mực quốc tế của từng cổng chưa». Công cụ này trả lời câu đó bằng PHÉP ĐO trên mã sống, mỗi cổng bốn ô:

  V    CỬA VÀO — `cua_vao_cong.HOP_DONG_VAO` có hợp đồng cho cổng; `main()` của bộ sinh gọi `CV.chan_neu_loi(…, cổng)`
       đúng một lần và TRƯỚC dòng ghi đầu tiên; `approve_gate._ky` gọi `_chot_cua_vao` (ký dùng cùng phép kiểm).
  S    BỘ SINH RIÊNG — bộ sinh của cổng có thật, đúng tệp mà `run_pipeline._script_for` gọi, có một `main()`; cổng chất
       lượng `tools/gN_quality_gate.py` có thật và khai `STANDARDS_BASIS`.
  R-ND CỬA RA NỘI DUNG — `STANDARDS_BASIS` của cổng không rỗng, mỗi mục truy được (PMID/DOI/URL); lớp quy chuẩn Q1–Q7
       (`lop_quy_chuan.kiem`) không có phát hiện nào nêu tên cổng.
  R-TB CỬA RA TRÌNH BÀY — làn riêng của bộ kiểm `kiem_trinh_bay_nghien_cuu.py` (PR y khoa #540): không có điểm lưu
       Word/trình chiếu/hình nào của bộ sinh hay cổng chất lượng đi vòng cửa ra. Bộ kiểm chưa có trên nhánh ⇒ ⚪.

Dòng «Toàn hệ» gom phát hiện không gắn được cho cổng nào (phát hiện quy chuẩn chung, điểm lưu đi vòng ở mô-đun dùng
chung). Bốn trạng thái, KHÔNG gộp: 🟢 đạt · 🔴 lỗi · 🟡 cần rà soát · ⚪ chưa đo được. ⚪ KHÔNG BAO GIỜ tính là đạt.

Dùng:
    python3 tools/chuoi_chuan_cong.py                # ma trận 11 cổng + Toàn hệ
    python3 tools/chuoi_chuan_cong.py --cong G3      # một cổng (lặp được)
    python3 tools/chuoi_chuan_cong.py --json
Mã thoát: 0 mọi ô 🟢 · 1 có 🔴/🟡 · 2 không lỗi nhưng còn ô ⚪ (chưa đo được).
Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import argparse
import ast
import importlib
import json
import re
import sys
from datetime import date
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence

for _luong in (sys.stdout, sys.stderr):  # Windows: ép UTF-8 cho stdout (luật §0.9)
    try:
        _luong.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

TOOLS = Path(__file__).resolve().parent
REPO = TOOLS.parent
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

SCHEMA = "chuoi_chuan_cong/v1"
CONG = tuple(f"G{i}" for i in range(11))
DAT, LOI, VIEC, KHONG_DO = "DAT", "LOI", "CAN_RA_SOAT", "KHONG_DO_DUOC"
KY_HIEU = {DAT: "🟢", LOI: "🔴", VIEC: "🟡", KHONG_DO: "⚪"}
COT = ("V", "S", "R-ND", "R-TB")
TEN_COT = {"V": "cửa vào", "S": "bộ sinh riêng", "R-ND": "cửa ra nội dung (chuẩn quốc tế, Q1–Q7)",
           "R-TB": "cửa ra trình bày"}
#: dòng ghi tệp đầu tiên trong main() — lời gọi cửa vào phải đứng TRƯỚC (cùng quy tắc test cửa vào)
_GHI_RE = re.compile(r"\.(mkdir|write_text|write_bytes)\(|\bopen\([^)]*[\"'][wa]")
BO_KIEM_TRINH_BAY = "kiem_trinh_bay_nghien_cuu"
_CHUA_DO = object()


def bo_sinh(cong: str) -> str:
    """Đường dẫn tương đối của bộ sinh cổng (khớp `run_pipeline._script_for`)."""
    return "tools/run_g10_assemble.py" if cong == "G10" else f"tools/run_{cong.lower()}_auto.py"


def cong_chat_luong(cong: str) -> str:
    return f"tools/{cong.lower()}_quality_gate.py"


def _o(trang_thai: str, chi_tiet: Optional[List[str]] = None, **so_lieu: Any) -> Dict[str, Any]:
    return {"trang_thai": trang_thai, "chi_tiet": list(chi_tiet or []), "so_lieu": so_lieu}


def _gop(loi: List[str], khong_do: List[str], viec: Optional[List[str]] = None, **so_lieu: Any) -> Dict[str, Any]:
    """Thứ tự ưu tiên: lỗi > cần rà soát > chưa đo được > đạt — ⚪ không bao giờ thành 🟢."""
    viec = viec or []
    if loi:
        return _o(LOI, loi + viec + khong_do, **so_lieu)
    if viec:
        return _o(VIEC, viec + khong_do, **so_lieu)
    if khong_do:
        return _o(KHONG_DO, khong_do, **so_lieu)
    return _o(DAT, [], **so_lieu)


def _ham_dinh(src: str, ten: str) -> List[ast.FunctionDef]:
    return [n for n in ast.parse(src).body if isinstance(n, ast.FunctionDef) and n.name == ten]


def _nhac_cong(cong: str, s: str) -> bool:
    """Chuỗi có nêu đúng cổng không — «G1» không khớp «G10», «g1_quality_gate» khớp G1."""
    return bool(re.search(rf"(?<![A-Za-z0-9]){cong}(?![0-9])", s)
                or re.search(rf"(?<![A-Za-z0-9_]){cong.lower()}_quality_gate", s)
                or bo_sinh(cong).split("/")[-1] in s)


# ───────────────────────────────────────────────────────────────────────────── V — cửa vào
def o_cua_vao(repo: Path, cong: str, nap: Callable[[str], Any]) -> Dict[str, Any]:
    loi: List[str] = []
    khong_do: List[str] = []
    so_truong = None
    try:
        hop_dong = nap("cua_vao_cong").HOP_DONG_VAO
        if cong not in hop_dong or not isinstance(hop_dong[cong], dict):
            loi.append(f"cua_vao_cong.HOP_DONG_VAO chưa có hợp đồng cho {cong}")
        else:
            so_truong = len(hop_dong[cong])
    except Exception as exc:  # noqa: BLE001 — không nạp được hợp đồng ⇒ chưa đo được, không phải đạt
        khong_do.append(f"không nạp được cua_vao_cong: {type(exc).__name__}")
    tep = repo / bo_sinh(cong)
    try:
        src = tep.read_text(encoding="utf-8")
        mains = _ham_dinh(src, "main")
    except (OSError, UnicodeDecodeError, SyntaxError) as exc:
        khong_do.append(f"không đọc/phân tích được {bo_sinh(cong)}: {type(exc).__name__}")
    else:
        if len(mains) != 1:
            loi.append(f"{bo_sinh(cong)}: cần đúng một main() cấp đỉnh (thấy {len(mains)})")
        else:
            m = mains[0]
            goi = [n for n in ast.walk(m) if isinstance(n, ast.Call) and getattr(n.func, "attr", "") == "chan_neu_loi"
                   and isinstance(n.func.value, ast.Name) and n.func.value.id == "CV"]
            dung_cong = [n for n in goi if len(n.args) >= 2 and isinstance(n.args[1], ast.Constant)
                         and n.args[1].value == cong]
            if len(goi) != 1 or len(dung_cong) != 1:
                loi.append(f"{bo_sinh(cong)}: main() phải gọi CV.chan_neu_loi(…, \"{cong}\") đúng một lần "
                           f"(thấy {len(goi)} lời gọi, {len(dung_cong)} đúng mã cổng)")
            else:
                dong = src.splitlines()
                ghi_dau = next((i + 1 for i in range(m.lineno - 1, m.end_lineno or m.lineno)
                                if _GHI_RE.search(dong[i]) and not dong[i].lstrip().startswith("#")), None)
                if ghi_dau is not None and dung_cong[0].lineno > ghi_dau:
                    loi.append(f"{bo_sinh(cong)}: cửa vào (dòng {dung_cong[0].lineno}) đứng SAU dòng ghi đầu tiên "
                               f"(dòng {ghi_dau}) — đầu vào sai vẫn ghi được tệp")
    try:
        ky = _ham_dinh((repo / "tools" / "approve_gate.py").read_text(encoding="utf-8"), "_ky")
    except (OSError, UnicodeDecodeError, SyntaxError) as exc:
        khong_do.append(f"không đọc/phân tích được tools/approve_gate.py: {type(exc).__name__}")
    else:
        ten = {n.func.id for f in ky for n in ast.walk(f) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)}
        if "_chot_cua_vao" not in ten:
            loi.append("approve_gate._ky không gọi _chot_cua_vao — ký không dùng cùng phép kiểm đầu vào với bộ sinh")
    return _gop(loi, khong_do, so_truong=so_truong)


# ───────────────────────────────────────────────────────────────────────────── S — bộ sinh riêng
def _co_so_chuan(mod: Any) -> Optional[Sequence[Any]]:
    ds = getattr(mod, "STANDARDS_BASIS", None)
    return ds if ds is not None else getattr(mod, "_STANDARDS_BASIS", None)


def o_bo_sinh(repo: Path, cong: str, nap: Callable[[str], Any]) -> Dict[str, Any]:
    loi: List[str] = []
    khong_do: List[str] = []
    if not (repo / bo_sinh(cong)).is_file():
        loi.append(f"chưa có bộ sinh {bo_sinh(cong)}")
    try:
        goi = nap("run_pipeline")._script_for(cong)
        if Path(goi).resolve() != (repo / bo_sinh(cong)).resolve():
            loi.append(f"run_pipeline gọi {Path(goi).name} cho {cong}, không phải bộ sinh riêng {bo_sinh(cong)}")
    except Exception as exc:  # noqa: BLE001
        khong_do.append(f"không nạp được run_pipeline._script_for: {type(exc).__name__}")
    if not (repo / cong_chat_luong(cong)).is_file():
        loi.append(f"chưa có cổng chất lượng {cong_chat_luong(cong)}")
    else:
        try:
            if _co_so_chuan(nap(f"{cong.lower()}_quality_gate")) is None:
                loi.append(f"{cong_chat_luong(cong)} không khai STANDARDS_BASIS")
        except Exception as exc:  # noqa: BLE001
            khong_do.append(f"không nạp được {cong_chat_luong(cong)}: {type(exc).__name__}")
    return _gop(loi, khong_do)


# ───────────────────────────────────────────────────────────────────────────── R-ND — cửa ra nội dung
def o_cua_ra_noi_dung(cong: str, nap: Callable[[str], Any], ket_lq: Optional[Dict[str, Any]],
                      nguyen_tac: Any) -> Dict[str, Any]:
    loi: List[str] = []
    viec: List[str] = []
    khong_do: List[str] = []
    so_co_so = None
    try:
        ds = _co_so_chuan(nap(f"{cong.lower()}_quality_gate"))
    except Exception as exc:  # noqa: BLE001
        ds = None
        khong_do.append(f"không nạp được {cong_chat_luong(cong)}: {type(exc).__name__}")
    else:
        if not ds:
            loi.append(f"{cong_chat_luong(cong)}: STANDARDS_BASIS rỗng hoặc không khai")
        else:
            so_co_so = len(ds)
            for x in ds:
                if not isinstance(x, dict) or not any(str(x.get(k) or "").strip() for k in ("pmid", "doi", "url")):
                    ten = x.get("standard") if isinstance(x, dict) else x
                    loi.append(f"{cong_chat_luong(cong)}: «{str(ten)[:70]}» không có PMID/DOI/URL truy được")
    if not isinstance(ket_lq, dict) or not ket_lq.get("phep_do"):
        khong_do.append("không có kết quả lớp quy chuẩn Q1–Q7 (lop_quy_chuan.kiem)")
    else:
        for q in ket_lq["phep_do"]:
            tt, ma = q.get("trang_thai"), q.get("ma")
            nhac = [c for c in q.get("chi_tiet") or [] if _nhac_cong(cong, str(c))]
            if tt == LOI and nhac:
                loi += [f"{ma}: {c}" for c in nhac]
            elif tt == VIEC and nhac:
                viec += [f"{ma}: {c}" for c in nhac]
            elif tt == KHONG_DO:
                khong_do.append(f"{ma} chưa đo được — {'; '.join(map(str, q.get('chi_tiet') or []))[:160]}")
    so_nguyen_tac = len((nguyen_tac or {}).get("cong", {}).get(cong) or []) if isinstance(nguyen_tac, dict) else None
    return _gop(loi, khong_do, viec, so_co_so_chuan=so_co_so, so_nguyen_tac=so_nguyen_tac)


# ───────────────────────────────────────────────────────────────────────────── R-TB — cửa ra trình bày
def _tep_vi_pham(x: Dict[str, Any]) -> str:
    return str(x.get("tep") or "").split("::")[0]


def o_cua_ra_trinh_bay(cong: str, phu_ma: Any) -> Dict[str, Any]:
    if not isinstance(phu_ma, list):
        return _o(KHONG_DO, [str(phu_ma) if isinstance(phu_ma, str) else "chưa đo được cửa ra trình bày"])
    cua_cong = {bo_sinh(cong), cong_chat_luong(cong)}
    sai = [x for x in phu_ma if isinstance(x, dict) and not x.get("ok") and _tep_vi_pham(x) in cua_cong]
    so_diem = sum(1 for x in phu_ma if isinstance(x, dict) and _tep_vi_pham(x) in cua_cong)
    loi = [f"{x.get('tep')}:{x.get('dong')} ({x.get('loai')}) — {x.get('ly_do')}" for x in sai]
    return _gop(loi, [], so_diem_luu=so_diem)


def do_phu_ma_trinh_bay(repo: Path, nap: Callable[[str], Any]) -> Any:
    """Danh sách điểm lưu của bộ kiểm trình bày, hoặc CHUỖI lý do chưa đo được (⚪)."""
    try:
        mod = nap(BO_KIEM_TRINH_BAY)
    except ModuleNotFoundError:
        return (f"chưa đo được — bộ kiểm cửa ra trình bày tools/{BO_KIEM_TRINH_BAY}.py (làn PR y khoa #540) chưa có "
                "trên nhánh này")
    except Exception as exc:  # noqa: BLE001
        return f"chưa đo được — không nạp được {BO_KIEM_TRINH_BAY}: {type(exc).__name__}"
    try:
        kq = mod.do_phu_ma(repo)
    except Exception as exc:  # noqa: BLE001
        return f"chưa đo được — {BO_KIEM_TRINH_BAY}.do_phu_ma lỗi: {type(exc).__name__}"
    return kq if isinstance(kq, list) else f"chưa đo được — {BO_KIEM_TRINH_BAY}.do_phu_ma trả kiểu lạ"


# ───────────────────────────────────────────────────────────────────────────── tổng hợp
def _toan_he(ket_lq: Any, phu_ma: Any) -> Dict[str, Dict[str, Any]]:
    """Phát hiện không gắn được cho cổng nào — vẫn đỏ, không bị bỏ sót vì «không thuộc cổng»."""
    loi_nd: List[str] = []
    viec_nd: List[str] = []
    if isinstance(ket_lq, dict):
        for q in ket_lq.get("phep_do") or []:
            mo_coi = [c for c in q.get("chi_tiet") or [] if not any(_nhac_cong(g, str(c)) for g in CONG)]
            if q.get("trang_thai") == LOI:
                loi_nd += [f"{q.get('ma')}: {c}" for c in mo_coi]
            elif q.get("trang_thai") == VIEC:
                viec_nd += [f"{q.get('ma')}: {c}" for c in mo_coi]
    nd = _gop(loi_nd, [] if isinstance(ket_lq, dict) else ["không có kết quả lớp quy chuẩn"], viec_nd)
    if not isinstance(phu_ma, list):
        tb = _o(KHONG_DO, [str(phu_ma)])
    else:
        cua_cong = {p for g in CONG for p in (bo_sinh(g), cong_chat_luong(g))}
        sai = [x for x in phu_ma if isinstance(x, dict) and not x.get("ok") and _tep_vi_pham(x) not in cua_cong]
        tb = _gop([f"{x.get('tep')}:{x.get('dong')} ({x.get('loai')}) — {x.get('ly_do')}" for x in sai], [],
                  so_diem_luu=len(phu_ma))
    return {"R-ND": nd, "R-TB": tb}


def ma_thoat(trang_thai: Sequence[str]) -> int:
    if LOI in trang_thai or VIEC in trang_thai:
        return 1
    if KHONG_DO in trang_thai:
        return 2
    return 0


def do(repo: Path = REPO, *, chi_cong: Optional[Sequence[str]] = None, nap: Callable[[str], Any] = None,
       ket_lq: Any = _CHUA_DO, phu_ma: Any = _CHUA_DO, nguyen_tac: Any = _CHUA_DO) -> Dict[str, Any]:
    """Đo ma trận. `ket_lq`/`phu_ma`/`nguyen_tac` truyền sẵn được (kiểm thử); mặc định tự đo trên `repo`."""
    nap = nap or importlib.import_module
    if ket_lq is _CHUA_DO:
        try:
            ket_lq = nap("lop_quy_chuan").kiem(repo)
        except Exception:  # noqa: BLE001 — không đo được ⇒ ⚪, không phải 🟢
            ket_lq = None
    if phu_ma is _CHUA_DO:
        phu_ma = do_phu_ma_trinh_bay(repo, nap)
    if nguyen_tac is _CHUA_DO:
        try:
            nguyen_tac = json.loads((repo / "config" / "nguyen_tac_cong.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            nguyen_tac = None
    dong: List[Dict[str, Any]] = []
    for cong in chi_cong or CONG:
        dong.append({"cong": cong, "o": {"V": o_cua_vao(repo, cong, nap), "S": o_bo_sinh(repo, cong, nap),
                                          "R-ND": o_cua_ra_noi_dung(cong, nap, ket_lq, nguyen_tac),
                                          "R-TB": o_cua_ra_trinh_bay(cong, phu_ma)}})
    toan_he = _toan_he(ket_lq, phu_ma)
    tat_ca = [o["trang_thai"] for d in dong for o in d["o"].values()] + [o["trang_thai"] for o in toan_he.values()]
    tong = {tt: tat_ca.count(tt) for tt in (DAT, LOI, VIEC, KHONG_DO)}
    return {"schema": SCHEMA, "ngay": date.today().isoformat(), "cong": dong, "toan_he": toan_he, "tong": tong,
            "ma_thoat": ma_thoat(tat_ca)}


def in_ma_tran(kq: Dict[str, Any]) -> None:
    print("CHUỖI CHUẨN THEO CỔNG — " + " · ".join(f"{c} {TEN_COT[c]}" for c in COT))
    print(f"{'Cổng':<8}" + "".join(f"{c:<6}" for c in COT))
    for d in kq["cong"]:
        print(f"{d['cong']:<8}" + "".join(f"{KY_HIEU[d['o'][c]['trang_thai']]:<5}" for c in COT))
    th = kq["toan_he"]
    print(f"{'Toàn hệ':<8}{'—':<5}{'—':<5}{KY_HIEU[th['R-ND']['trang_thai']]:<5}{KY_HIEU[th['R-TB']['trang_thai']]:<5}")
    chi_tiet = [(d["cong"], c, d["o"][c]) for d in kq["cong"] for c in COT if d["o"][c]["trang_thai"] != DAT]
    chi_tiet += [("Toàn hệ", c, o) for c, o in th.items() if o["trang_thai"] != DAT]
    if chi_tiet:
        print("Chi tiết các ô chưa đạt:")
        for cong, c, o in chi_tiet:
            for s in o["chi_tiet"][:6] or ["(không có chi tiết)"]:
                print(f"  {cong} {c} {KY_HIEU[o['trang_thai']]}: {s}")
    t = kq["tong"]
    ket = {0: "mọi ô đạt", 1: "CÒN Ô LỖI/CẦN RÀ SOÁT — sửa tại nguồn khâu đó",
           2: "không có lỗi nhưng CÒN Ô CHƯA ĐO ĐƯỢC — ⚪ không phải đạt"}[kq["ma_thoat"]]
    print(f"KẾT: {ket} (🟢 {t[DAT]} · 🔴 {t[LOI]} · 🟡 {t[VIEC]} · ⚪ {t[KHONG_DO]})")
    print("Cần bác sĩ kiểm chứng.")


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Ma trận chuỗi chuẩn theo cổng G0–G10")
    ap.add_argument("--cong", action="append", choices=CONG, help="chỉ đo cổng này (lặp được)")
    ap.add_argument("--json", action="store_true", help="in JSON")
    a = ap.parse_args(argv)
    kq = do(chi_cong=a.cong)
    if a.json:
        print(json.dumps(kq, ensure_ascii=False, indent=1))
    else:
        in_ma_tran(kq)
    return kq["ma_thoat"]


if __name__ == "__main__":
    raise SystemExit(main())
