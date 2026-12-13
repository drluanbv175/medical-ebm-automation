#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""BỘ CHẤM ĐIỂM CHẤT LƯỢNG NGHIÊN CỨU (Scoring Engine) — từng cổng × ba trục, có công thức công khai (01/12/2026).

VÌ SAO CÓ. Bác sĩ 01/12/2026 yêu cầu «hệ thống chấm điểm chất lượng nghiên cứu (Scoring Engine)» để hệ thành Research
Operating System; cùng ngày bác sĩ chỉ thị «Không cho phép bất kỳ nghiên cứu nào chuyển sang bước tiếp theo cho đến khi
bước hiện tại đáp ứng đầy đủ các tiêu chuẩn khoa học, đạo đức và chất lượng đã được định nghĩa trước, đồng thời mọi
quyết định phải có khả năng giải thích và truy vết.» Đo sống trước khi xây: hệ đã có bộ chấm từng cổng
(`hoi_dong_cong.cham_song` + `hang_tieu_chi`), màu nguyên tắc (`nguyen_tac_cong.cham_nguyen_tac`), sổ khoá
(`so_khoa.kiem`), CAPA (`capa.ds_capa`), vết kiểm toán (`vet_kiem_toan.kiem_chuoi`) — nhưng KHÔNG nơi nào gộp thành
một bảng điểm có thể so giữa các cổng/đề tài. Công cụ này CHỈ GỘP các phép đo sẵn có (không viết lại tiêu chí), chỉ đọc.

BA TRỤC CỦA MỘT CỔNG (cùng ba trục của chốt ký `nguyen_tac_cong.kiem_ba_truc`):
  khoa_hoc   — tiêu chí bộ chấm cổng: PASS = đạt · chưa PASS mà BẢNG TRÁCH NHIỆM (hoi_dong_cong.trach_nhiem) gán
               cho người có thẩm quyền = chờ người · chưa PASS khác = chưa đạt (hệ còn việc);
  nguyen_tac — nguyên tắc của cổng (config/nguyen_tac_cong.json): 🟢 đạt · 🟡/🔴 mà mọi tiêu chí chưa đạt đều thuộc
               người = chờ người · 🟡/🔴 khác = chưa đạt · ⚪ = chưa đo;
  chat_luong — vết kiểm toán nguyên vẹn · sổ khoá giữ nguyên nội dung cổng đã khoá (cổng chưa khoá ⇒ không áp dụng;
               sổ chưa khởi tạo ⇒ chưa đo) · không CAPA chính/nghiêm trọng còn mở phạm vi cổng.

CÔNG THỨC (CONG_THUC, in kèm mọi báo cáo):
  tỷ lệ đạt của trục = đạt / (tổng − chưa đo)        độ phủ của trục = (tổng − chưa đo) / tổng
  điểm cổng = 100 × trung bình tỷ lệ đạt ba trục — CHỈ khi cả ba trục độ phủ = 100 %; còn ⚪ ⇒ KHÔNG có điểm
  điểm đề tài = trung bình điểm các cổng đã bắt đầu — CHỈ khi mọi cổng đã bắt đầu đều có điểm
  trạng thái cổng: CHUA_DAT (còn mục chưa đạt) > CHUA_DO_DU (còn ⚪) > CHO_NGUOI (chỉ còn việc của người) > DAT.
Đây là THANG NỘI BỘ của hệ, KHÔNG phải chuẩn quốc tế; không thay thẩm định độc lập, không mở/khoá cổng nào.

CỔNG KHÔNG CHẤM (không tính «đã bắt đầu»):
  CHUA_TOI      — chưa có checkpoint lẫn tài liệu;
  CHUA_LAM_TIEP — cổng đứng SAU khâu cần hoàn thiện, đã có tài liệu nhưng chưa khoá (`buoc_dang_mo` vị trí
                  CHUA_LAM_TIEP): tài liệu đó phải SINH LẠI sau khi khâu mở được khoá, nên chấm nó là chấm bản sẽ bị
                  thay. Vá 02/12/2026 sau đo sống: bảng điểm từng chấm G4 của BTM «CHO_NGUOI 60,8» (mời người ký G4)
                  khi G2 còn mở, và chấm G6/G10 «CHUA_DAT» khiến điểm đề tài không bao giờ tính được — trái nguyên
                  tắc tổng «chỉ chuyển sang bước tiếp theo khi bước hiện tại đã đạt chuẩn».
  Không đo được chuỗi khoá ⇒ không biết vị trí ⇒ vẫn chấm cổng có tài liệu (kèm ⚪ «chuỗi khoá») — không đoán.

Lệnh:  python3 tools/cham_diem_nghien_cuu.py --study <mã> [--cong G2 G4] [--json]
Mã thoát: 0 không còn CHUA_DAT/CHUA_DO_DU · 1 có CHUA_DAT · 2 có CHUA_DO_DU (không CHUA_DAT) · 3 tham số sai.
Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import qms_chung as Q  # noqa: E402

CONG = list(Q.CONG)
TRUC = ("khoa_hoc", "nguyen_tac", "chat_luong")
TRANG_THAI = ("CHUA_TOI", "CHUA_LAM_TIEP", "CHUA_DAT", "CHUA_DO_DU", "CHO_NGUOI", "DAT")
# Hai trạng thái KHÔNG chấm — không tính vào «cổng đã bắt đầu».
KHONG_CHAM = ("CHUA_TOI", "CHUA_LAM_TIEP")
# Phải trùng buoc_dang_mo.CHUA_LAM_TIEP (test khoá sự trùng khớp — không import ở đầu tệp để công cụ nhẹ).
VI_TRI_CHUA_LAM_TIEP = "CHUA_LAM_TIEP"
THANG = "thang nội bộ của hệ — KHÔNG phải chuẩn quốc tế; không thay thẩm định độc lập, không mở/khoá cổng"
CONG_THUC = ("tỷ lệ đạt trục = đạt/(tổng − chưa đo); độ phủ trục = (tổng − chưa đo)/tổng; điểm cổng = 100 × trung "
             "bình tỷ lệ đạt 3 trục, chỉ khi 3 trục độ phủ 100%; điểm đề tài = trung bình điểm các cổng đã bắt đầu "
             "(không tính CHUA_TOI, CHUA_LAM_TIEP — cổng đứng sau khâu đang mở), chỉ khi mọi cổng đã bắt đầu có "
             "điểm; ⚪ không bao giờ tính đạt")
# Chỉ CAPA mức này giữ cổng ở «chưa đạt» — cùng ngưỡng chốt trình ký (nguyen_tac_cong.TRANG_THAI_KHOA_CAPA).
MUC_CAPA_CHAN = ("nghiem_trong", "chinh")


def _truc_rong() -> Dict[str, Any]:
    return {"dat": 0, "cho_nguoi": 0, "chua_dat": 0, "chua_do": 0, "tong": 0, "ty_le_dat": None, "do_phu": None,
            "chi_tiet": []}


def _chot(t: Dict[str, Any]) -> Dict[str, Any]:
    do = t["tong"] - t["chua_do"]
    t["ty_le_dat"] = round(t["dat"] / do, 4) if do > 0 else None
    t["do_phu"] = round(do / t["tong"], 4) if t["tong"] > 0 else None
    return t


def truc_khoa_hoc(hang: List[Dict[str, Any]], do_duoc: bool, cho_nguoi: Optional[set] = None) -> Dict[str, Any]:
    """`cho_nguoi` = mã tiêu chí mà BẢNG TRÁCH NHIỆM (hoi_dong_cong.trach_nhiem) gán cho người có thẩm quyền — chỉ
    những mã này là «chờ người»; mọi tiêu chí chưa đạt khác là hệ còn việc. None = không đo được bảng ⇒ không suy
    «chờ người» cho mã nào (tính chưa đạt — thận trọng, không đẩy việc của hệ sang người)."""
    t = _truc_rong()
    if not do_duoc:
        t.update(tong=1, chua_do=1)
        t["chi_tiet"].append("⚪ bộ chấm cổng không đo được — không có tỷ lệ")
        return _chot(t)
    for r in hang:
        t["tong"] += 1
        st, ma = r.get("status"), str(r.get("id") or "")
        if st == "PASS":
            t["dat"] += 1
        elif cho_nguoi is not None and ma in cho_nguoi:
            t["cho_nguoi"] += 1
            t["chi_tiet"].append(f"🟡 {ma} chờ người có thẩm quyền ({st})")
        else:
            t["chua_dat"] += 1
            t["chi_tiet"].append(f"🔴 {ma} BLOCK" if st == "BLOCK" else f"🟠 {ma} cần xem — hệ còn việc")
    return _chot(t)


def truc_nguyen_tac(mau: List[Dict[str, Any]], hang: List[Dict[str, Any]],
                    cho_nguoi: Optional[set] = None) -> Dict[str, Any]:
    """🟡/🔴 mà MỌI tiêu chí chưa đạt đều thuộc người (bảng trách nhiệm) ⇒ chờ người; còn lại chưa đạt."""
    import nguyen_tac_cong as NTC  # noqa: PLC0415

    st = {str(r.get("id")): r.get("status") for r in hang}
    t = _truc_rong()
    for n in mau:
        t["tong"] += 1
        if n["mau"] == NTC.XANH:
            t["dat"] += 1
        elif n["mau"] == NTC.XAM:
            t["chua_do"] += 1
            t["chi_tiet"].append(f"⚪ {n['ma']} {n['ly_do']}")
        elif cho_nguoi is not None and _chi_con_viec_nguoi(n, st, cho_nguoi):
            t["cho_nguoi"] += 1
            t["chi_tiet"].append(f"🟡 {n['ma']} chờ người có thẩm quyền: {n['ly_do']}")
        else:
            t["chua_dat"] += 1
            t["chi_tiet"].append(f"{n['mau']} {n['ma']} {n['ly_do']}")
    return _chot(t)


def _chi_con_viec_nguoi(n: Dict[str, Any], st: Dict[str, Any], cho_nguoi: set) -> bool:
    chua = [m for m in n.get("tieu_chi") or [] if m in st and st[m] != "PASS"]
    return bool(chua) and all(m in cho_nguoi for m in chua)


def truc_chat_luong(gate: str, qms: Dict[str, Any], da_khoa: Optional[bool]) -> Dict[str, Any]:
    """`qms` = {vet_ok: bool|None, so_khoa: dict|None, capa: list|None} (None = không đo được); `da_khoa` = cổng đã
    khoá chưa (None = không đo được). Sổ khoá chỉ áp dụng cho cổng ĐÃ khoá: cổng chưa khoá không có gì để giữ."""
    t = _truc_rong()
    t["tong"] += 1
    if qms.get("vet_ok") is None:
        t["chua_do"] += 1
        t["chi_tiet"].append("⚪ vết kiểm toán: không đọc được")
    elif qms["vet_ok"]:
        t["dat"] += 1
    else:
        t["chua_dat"] += 1
        t["chi_tiet"].append("🔴 vết kiểm toán HỎNG")
    kk = qms.get("so_khoa")
    if da_khoa is None:
        t["tong"] += 1
        t["chua_do"] += 1
        t["chi_tiet"].append("⚪ không đo được cổng đã khoá hay chưa ⇒ không biết sổ khoá có áp dụng")
    elif da_khoa is False:
        pass  # chưa khoá ⇒ sổ khoá không áp dụng cho cổng này (vẫn kiểm vết + CAPA bên dưới)
    elif kk is None or kk.get("chua_chup"):
        t["tong"] += 1
        t["chua_do"] += 1
        t["chi_tiet"].append("⚪ cổng ĐÃ khoá nhưng sổ khoá " + ("không đo được" if kk is None else
                                                                 "chưa khởi tạo (so_khoa.py chup)")
                             + " — chưa có bằng chứng máy rằng nội dung không bị sửa sau khoá")
    else:
        rieng_do = [x for x in kk.get("do") or [] if str(x).startswith(f"{gate}:")]
        chung_do = [x for x in kk.get("do") or [] if not any(str(x).startswith(f"{g}:") for g in CONG)]
        rieng_vang = [x for x in kk.get("vang") or [] if str(x).startswith(f"{gate}:")]
        if rieng_do or chung_do or rieng_vang:
            t["tong"] += 1
            t["chua_dat"] += 1
            t["chi_tiet"] += [f"🔴 sổ khoá: {x}" for x in rieng_do + chung_do]
            t["chi_tiet"] += [f"🟡 sổ khoá: {x}" for x in rieng_vang]
        elif gate in (kk.get("xanh") or []):
            t["tong"] += 1
            t["dat"] += 1
        else:  # đã khoá mà sổ chưa ghi cổng này ⇒ chưa có bằng chứng giữ khoá
            t["tong"] += 1
            t["chua_do"] += 1
            t["chi_tiet"].append(f"⚪ {gate} đã khoá nhưng chưa vào sổ khoá (so_khoa.py chup)")
    t["tong"] += 1
    ds = qms.get("capa")
    if ds is None:
        t["chua_do"] += 1
        t["chi_tiet"].append("⚪ CAPA: không đọc được")
    else:
        import capa as C  # noqa: PLC0415 — cùng luật phân định với chốt trình ký (nguyen_tac_cong._phan_dinh_capa)

        mo_pv = [c for c in ds if c.get("trang_thai") not in ("DONG", "HUY") and c.get("muc_do") in MUC_CAPA_CHAN
                 and gate in ((c.get("pham_vi") or {}).get("cong") or [])]
        mo = [c for c in mo_pv if C.khau_khac_phuc_con_do(c, gate) != []]
        t["chi_tiet"] += [f"ℹ CAPA {c.get('ma')} còn mở ở khâu sau ({', '.join(C.khau_khac_phuc_sau(c, gate)) or '—'}) "
                          f"— khắc phục ở khâu ≤ {gate} đã xong có căn cứ" for c in mo_pv if c not in mo]
        if mo:
            t["chua_dat"] += 1
            t["chi_tiet"] += [f"🔴 CAPA {c.get('ma')} ({c.get('muc_do')}, {c.get('trang_thai')}) còn mở" for c in mo]
        else:
            t["dat"] += 1
    return _chot(t)


def trang_thai_cong(truc: Dict[str, Dict[str, Any]]) -> str:
    if any(t["chua_dat"] for t in truc.values()):
        return "CHUA_DAT"
    if any(t["chua_do"] or t["do_phu"] is None for t in truc.values()):
        return "CHUA_DO_DU"
    if any(t["cho_nguoi"] for t in truc.values()):
        return "CHO_NGUOI"
    return "DAT"


def diem_cong(truc: Dict[str, Dict[str, Any]]) -> Optional[float]:
    if any(t["do_phu"] != 1.0 or t["ty_le_dat"] is None for t in truc.values()):
        return None
    return round(100 * sum(t["ty_le_dat"] for t in truc.values()) / len(truc), 1)


# ── bộ đo thật (tiêm được để kiểm thử) ──────────────────────────────────────────────────────────────────────────────
def _trang_thai_that(study: str, out_dir: Path) -> Dict[str, Dict[str, Any]]:
    """{cổng: {co_tai_lieu, da_khoa, vi_tri}} — cùng nguồn chuỗi khoá với chốt thứ tự khâu (buoc_dang_mo.phan_tich);
    `vi_tri` cho biết cổng có đứng sau khâu cần hoàn thiện (CHUA_LAM_TIEP) hay không."""
    import buoc_dang_mo as BDM  # noqa: PLC0415

    return {r["gate"]: {"co_tai_lieu": r.get("co_tai_lieu"), "da_khoa": r.get("da_khoa"), "vi_tri": r.get("vi_tri")}
            for r in BDM.phan_tich(study, out_dir)["cong"]}


def _co_tai_lieu_that(out_dir: Path, gate: str) -> bool:
    import buoc_dang_mo as BDM  # noqa: PLC0415

    return bool(BDM.co_tai_lieu(out_dir, gate))


def _cham_cong_that(study: str, gate: str, out_dir: Path) -> Dict[str, Any]:
    import hoi_dong_cong as HD  # noqa: PLC0415

    song = HD.cham_song(study, gate, out_dir)
    hang = HD.hang_tieu_chi(song.get("_bao_cao"))
    try:
        tn = HD.trach_nhiem(study, gate, out_dir)
        cho_nguoi: Optional[List[str]] = ([str(r.get("id")) for r in tn.get("cho_nguoi") or []]
                                          if tn.get("ket_luan") != "KHONG_DO_DUOC" else None)
    except Exception:  # noqa: BLE001 — không đo được bảng trách nhiệm ⇒ không suy «chờ người»
        cho_nguoi = None
    return {"status": song.get("status"), "hang": hang, "cho_nguoi": cho_nguoi,
            "do_duoc": song.get("status") not in (None, "KHONG_DO_DUOC") and bool(hang)}


def _nguyen_tac_that(gate: str, hang: List[Dict[str, Any]], do_duoc: bool) -> List[Dict[str, Any]]:
    import nguyen_tac_cong as NTC  # noqa: PLC0415

    return NTC.cham_nguyen_tac(NTC.cua_cong(gate), hang, do_duoc)


def _qms_that(study: str, out_dir: Path) -> Dict[str, Any]:
    import capa as C  # noqa: PLC0415
    import so_khoa as K  # noqa: PLC0415
    import vet_kiem_toan as V  # noqa: PLC0415

    qd = Q.thu_muc_qms(study, Path(out_dir).parent.parent)
    ra: Dict[str, Any] = {"vet_ok": None, "so_khoa": None, "capa": None}
    try:
        ra["vet_ok"] = bool(V.kiem_chuoi(qd)[0])
    except Exception:  # noqa: BLE001 — không đọc được ⇒ ⚪, không đoán
        pass
    try:
        ra["so_khoa"] = K.kiem(qd, Path(out_dir))
    except Exception:  # noqa: BLE001
        pass
    try:
        ra["capa"] = list(C.ds_capa(qd))
    except Exception:  # noqa: BLE001
        pass
    return ra


def cham(study: str, out_dir: Path, *, cong: Optional[List[str]] = None,
         trang_thai: Optional[Callable[[str, Path], Dict[str, Dict[str, Any]]]] = None,
         cham_cong: Optional[Callable[[str, str, Path], Dict[str, Any]]] = None,
         nguyen_tac: Optional[Callable[[str, List[Dict[str, Any]], bool], List[Dict[str, Any]]]] = None,
         qms: Optional[Callable[[str, Path], Dict[str, Any]]] = None) -> Dict[str, Any]:
    """Bảng điểm của MỘT đề tài (chỉ đọc). Bộ đo tiêm được; mặc định là bộ đo thật của hệ."""
    trang_thai = trang_thai or _trang_thai_that
    cham_cong = cham_cong or _cham_cong_that
    nguyen_tac = nguyen_tac or _nguyen_tac_that
    qms = qms or _qms_that
    out_dir = Path(out_dir)
    q = qms(study, out_dir)
    khong_do: List[str] = []
    try:
        tt_khoa: Optional[Dict[str, Dict[str, Any]]] = trang_thai(study, out_dir)
    except Exception as exc:  # noqa: BLE001 — không đo được chuỗi khoá ⇒ ⚪ ở trục chất lượng, không đoán
        tt_khoa = None
        khong_do.append(f"chuỗi khoá (buoc_dang_mo): {type(exc).__name__}: {str(exc)[:120]}")
    bang: List[Dict[str, Any]] = []
    for g in cong or CONG:
        r_k = (tt_khoa or {}).get(g) or {}
        co = r_k.get("co_tai_lieu") if tt_khoa is not None else _co_tai_lieu_that(out_dir, g)
        if not co:
            bang.append({"gate": g, "trang_thai": "CHUA_TOI", "diem": None, "truc": None,
                         "ly_do": "chưa có checkpoint lẫn tài liệu — chưa tới khâu này, không chấm"})
            continue
        if tt_khoa is not None and r_k.get("vi_tri") == VI_TRI_CHUA_LAM_TIEP:
            bang.append({"gate": g, "trang_thai": "CHUA_LAM_TIEP", "diem": None, "truc": None,
                         "ly_do": "chưa được làm tiếp — đứng sau khâu cần hoàn thiện (buoc_dang_mo); tài liệu có sẵn "
                                  "phải sinh lại sau khi khâu mở được khoá, không chấm"})
            continue
        try:
            c = cham_cong(study, g, out_dir)
        except Exception as exc:  # noqa: BLE001
            c = {"status": None, "hang": [], "do_duoc": False, "loi": f"{type(exc).__name__}: {str(exc)[:120]}"}
        hang, do_duoc = list(c.get("hang") or []), bool(c.get("do_duoc"))
        cn = set(c["cho_nguoi"]) if c.get("cho_nguoi") is not None else None
        truc = {"khoa_hoc": truc_khoa_hoc(hang, do_duoc, cn),
                "nguyen_tac": truc_nguyen_tac(nguyen_tac(g, hang, do_duoc), hang, cn),
                "chat_luong": truc_chat_luong(g, q, r_k.get("da_khoa") if tt_khoa is not None else None)}
        tt, d = trang_thai_cong(truc), diem_cong(truc)
        ly = ("đủ ba trục, độ phủ 100%" if d is not None
              else "chưa đo đủ ba trục — KHÔNG chấm điểm (⚪ không bao giờ tính đạt)")
        bang.append({"gate": g, "trang_thai": tt, "diem": d, "truc": truc, "status_bo_cham": c.get("status"),
                     "ly_do": ly + (f"; bộ chấm lỗi: {c['loi']}" if c.get("loi") else "")})
    bat_dau = [r for r in bang if r["trang_thai"] not in KHONG_CHAM]
    co_diem = [r for r in bat_dau if r["diem"] is not None]
    diem_de_tai = (round(sum(r["diem"] for r in co_diem) / len(co_diem), 1)
                   if bat_dau and len(co_diem) == len(bat_dau) else None)
    dem = {t: sum(1 for r in bang if r["trang_thai"] == t) for t in TRANG_THAI}
    ly_de_tai = ("mọi cổng đã bắt đầu đều đo đủ" if diem_de_tai is not None
                 else f"chỉ {len(co_diem)}/{len(bat_dau)} cổng đã bắt đầu đo đủ — không có điểm đề tài")
    return {"study": study, "cong": bang, "dem": dem, "diem_de_tai": diem_de_tai,
            "do_phu_cong": f"{len(co_diem)}/{len(bat_dau)}", "ly_do_diem_de_tai": ly_de_tai, "khong_do": khong_do,
            "cong_thuc": CONG_THUC, "thang": THANG,
            "luu_y": "Chỉ đọc — không ghi tệp, không ký, không khoá. Cần bác sĩ kiểm chứng."}


def _pct(x: Optional[float]) -> str:
    return "—" if x is None else f"{100 * x:.0f}%"


def in_bao_cao(kq: Dict[str, Any]) -> str:
    dong = [f"BẢNG ĐIỂM CHẤT LƯỢNG — {kq['study']} · điểm đề tài: "
            f"{kq['diem_de_tai'] if kq['diem_de_tai'] is not None else '— (' + kq['ly_do_diem_de_tai'] + ')'}",
            "  " + " · ".join(f"{t} {n}" for t, n in kq["dem"].items() if n)]
    for r in kq["cong"]:
        if r["truc"] is None:
            dong.append(f"  {r['gate']:<4} {r['trang_thai']}"
                        + (" — sinh lại sau khi khâu mở được khoá" if r["trang_thai"] == "CHUA_LAM_TIEP" else ""))
            continue
        o = " | ".join(f"{t[:10]} {_pct(r['truc'][t]['ty_le_dat'])} phủ {_pct(r['truc'][t]['do_phu'])}" for t in TRUC)
        diem = r["diem"] if r["diem"] is not None else "—"
        dong.append(f"  {r['gate']:<4} {r['trang_thai']:<10} điểm {diem:>5} · {o}")
        for t in TRUC:
            for x in r["truc"][t]["chi_tiet"][:4]:
                dong.append(f"         [{t}] {x[:150]}")
    dong += [f"  ⚪ {x}" for x in kq.get("khong_do") or []]
    dong += [f"Công thức: {kq['cong_thuc']}.", f"Thang: {kq['thang']}.", kq["luu_y"]]
    return "\n".join(dong)


def ma_thoat(kq: Dict[str, Any]) -> int:
    if kq["dem"].get("CHUA_DAT"):
        return 1
    if kq["dem"].get("CHUA_DO_DU"):
        return 2
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    Q.ep_utf8()
    ap = argparse.ArgumentParser(description="Bảng điểm chất lượng nghiên cứu — chỉ đọc.")
    ap.add_argument("--study", required=True)
    ap.add_argument("--cong", nargs="+", choices=CONG)
    ap.add_argument("--json", action="store_true")
    try:
        a = ap.parse_args(argv)
    except SystemExit:
        return 3
    if not Q.ma_de_tai_hop_le(a.study) or not Q.thu_muc_de_tai(a.study).is_dir():
        print(f"❌ không có exports/{a.study}", file=sys.stderr)
        return 3
    kq = cham(a.study, Q.thu_muc_de_tai(a.study), cong=a.cong)
    print(json.dumps(kq, ensure_ascii=False, indent=1) if a.json else in_bao_cao(kq))
    return ma_thoat(kq)


if __name__ == "__main__":
    raise SystemExit(main())
