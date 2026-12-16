#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PHÂN TÍCH TÁC ĐỘNG GIỮA CÁC CỔNG (Impact Analysis) — sửa MỘT khâu/thông số thì phải làm lại những gì (01/12/2026).

VÌ SAO CÓ. Bác sĩ 01/12/2026: «Có cần hoàn thiện Cơ chế đánh giá tác động giữa các cổng (Impact Analysis), hệ thống
chấm điểm chất lượng nghiên cứu (Scoring Engine) và Data Governance để hệ thống trở thành Research Operating System».
Nguyên tắc duyệt NTD-00 (bác sĩ duyệt 01/12): «đủ thông tin + tiêu chí rõ ràng + đánh giá khách quan + XEM XÉT TÁC
ĐỘNG». Đo sống trước khi xây: hệ đã có các mảnh rời nhưng chỉ nói SAU KHI đã sửa —
  • `pipeline_freshness.GATE_DEPS` (cổng nào đọc checkpoint của cổng nào) ⇒ phát hiện checkpoint CŨ sau khi sửa;
  • `nhat_quan_xuyen_cong` (một thông số nằm ở những nơi nào) ⇒ phát hiện LỆCH sau khi sửa;
  • `so_khoa` (khâu đã khoá bị đổi) ⇒ phát hiện VỠ KHOÁ sau khi sửa;
  • sổ cái phê duyệt (chữ ký gắn băm tài liệu) ⇒ chữ ký mất hiệu lực sau khi sửa.
Không công cụ nào trả lời TRƯỚC khi sửa: «sửa G2 (hay kết cục chính, hay tệp SAP) thì những cổng nào, khoá nào, chữ ký
nào bị kéo theo, và phải làm lại theo trình tự nào». Công cụ này gộp bốn nguồn trên thành MỘT báo cáo tác động, CHỈ
ĐỌC — không sửa, không mở khoá, không ký.

MỨC TÁC ĐỘNG (tiêu chí rõ ràng, không cảm tính):
  CAO        — có cổng bị ảnh hưởng ĐÃ KHOÁ hoặc ĐÃ CÓ CHỮ KÝ ở sổ cái (sửa ⇒ mở khoá có kiểm soát + ký/xác nhận lại);
  TRUNG_BINH — không khoá/ký nào bị kéo theo nhưng có cổng bị ảnh hưởng đã có tài liệu (phải sinh lại và kiểm lại);
  THAP       — chưa cổng bị ảnh hưởng nào có tài liệu;
  KHONG_DO_DUOC — không đo được trạng thái khoá/sổ cái (⚪ không bao giờ hạ thành THẤP).

Lệnh:
  python3 tools/phan_tich_tac_dong.py --study <mã> --cong G2 [--json]
  python3 tools/phan_tich_tac_dong.py --study <mã> --thong-so ket_cuc_chinh [--json]
  python3 tools/phan_tich_tac_dong.py --study <mã> --tep G4_A5_SAP_FINAL_<mã>.md [--json]
  python3 tools/phan_tich_tac_dong.py --study <mã> --liet-ke-thong-so
Mã thoát: 0 THẤP · 1 TRUNG_BINH/CAO (có việc phải làm lại) · 2 không đo được · 3 tham số sai. Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import qms_chung as Q  # noqa: E402

CONG = list(Q.CONG)
MUC = ("THAP", "TRUNG_BINH", "CAO")
_TEP_CONG = re.compile(r"^(G(?:10|[0-9]))(?:[_\-.]|$)", re.I)
_DAI_CONG = re.compile(r"^G(10|[0-9])\s*[–-]\s*G(10|[0-9])$")


def phu_thuoc() -> Dict[str, List[str]]:
    """Bản đồ cổng → cổng thượng nguồn nó ĐỌC (nguồn duy nhất: pipeline_freshness.GATE_DEPS, đối chiếu mã sống)."""
    import pipeline_freshness as PF  # noqa: PLC0415

    return {g: list(v) for g, v in PF.GATE_DEPS.items()}


def ha_nguon(goc: List[str], deps: Dict[str, List[str]]) -> List[str]:
    """Bao đóng bắc cầu các cổng đọc (trực tiếp hay gián tiếp) một trong các cổng gốc — trừ chính cổng gốc."""
    con: Dict[str, List[str]] = {g: [] for g in deps}
    for g, tren in deps.items():
        for t in tren:
            con.setdefault(t, []).append(g)
    thay, ngan = set(), list(goc)
    while ngan:
        g = ngan.pop()
        for c in con.get(g, []):
            if c not in thay:
                thay.add(c)
                ngan.append(c)
    return [g for g in CONG if g in thay and g not in goc]


def cong_cua_tep(ten: str) -> Optional[str]:
    """Tệp `GN_*` thuộc cổng GN; tệp khác (study_meta, đề cương nộp…) ⇒ None (không đoán)."""
    m = _TEP_CONG.match(Path(ten).name)
    return m.group(1).upper() if m else None


def _mo_rong_cong(gt: Any) -> List[str]:
    """«G2» ⇒ [G2]; «G1–G4» ⇒ [G1, G2, G3, G4]; giá trị khác ⇒ []."""
    s = str(gt or "").strip().upper()
    m = _DAI_CONG.match(s)
    if m:
        a, b = int(m.group(1)), int(m.group(2))
        return [f"G{i}" for i in range(min(a, b), max(a, b) + 1)]
    return [s] if s in CONG else []


def trang_thai_tu_so_khoa(so_cong: Dict[str, Any], out_dir: Path) -> Dict[str, Any]:
    """Bảng trạng thái từ SỔ KHOÁ: khâu ĐÃ KHOÁ ⇔ có mục trong sổ (kể cả đang mở phiên bản mới theo CAPA — vN vẫn khoá,
    dấu khoá/chữ ký gắn vN; chỉ thay bằng v(N+1) sau khi khoá lại — P-13)."""
    import buoc_dang_mo as BDM  # noqa: PLC0415 — «có tài liệu» dùng ĐÚNG định nghĩa của buoc_dang_mo (checkpoint + GN_*)

    o = Path(out_dir)
    return {"cong": [{"gate": g, "da_khoa": g in so_cong, "co_tai_lieu": BDM.co_tai_lieu(o, g)} for g in CONG],
            "nguon": "so_khoa"}


def _trang_thai_that(study: str, out_dir: Path) -> Dict[str, Any]:
    """KHOÁ = SỔ KHOÁ (03/12/2026, bước 3 bác sĩ duyệt): «khâu đã khoá» là khâu có phiên bản khoá trong
    `qms/SO_KHOA.json` — đúng thứ `so_khoa.py mo` đòi và đúng nghĩa trong lời bác sĩ. Trước đây lấy `buoc_dang_mo` (tiến
    độ quy trình): đo C1a 03/12 — G0/G1/G3 đang mở theo CAPA bị báo «chưa khoá», G4/G5/G10 chấm sống chưa đo ⇒ None ⇒ cả
    báo cáo KHONG_DO_DUOC, danh sách trình bác sĩ thiếu đúng các khâu đã khoá. Chưa có sổ (worktree — sổ bị gitignore,
    R-04; hoặc đề tài chưa khoá khâu nào) ⇒ dùng `buoc_dang_mo` như cũ. Sổ hỏng ⇒ ném lỗi ⇒ «không đo được»."""
    import so_khoa as K  # noqa: PLC0415

    qms = Path(out_dir) / Q.THU_MUC_QMS
    if not K.tep_so(qms).is_file():
        import buoc_dang_mo as BDM  # noqa: PLC0415

        return {**BDM.phan_tich(study, out_dir), "nguon": "buoc_dang_mo"}
    return trang_thai_tu_so_khoa(dict(K.doc_so(qms).get("cong") or {}), out_dir)


def _so_cai_that(out_dir: Path) -> Dict[str, List[str]]:
    """{cổng: [vai đã ký APPROVED]} — CHỈ ĐỌC sổ cái (đọc nghiêm ngặt; hỏng ⇒ ném lỗi ⇒ coi là không đo được)."""
    from runtime.approval_ledger import read_ledger_raw_strict  # noqa: PLC0415

    p = out_dir / "approval_ledger.json"
    if not p.is_file():
        return {}
    ra: Dict[str, List[str]] = {}
    for r in read_ledger_raw_strict(p):
        if isinstance(r, dict) and str(r.get("decision", "")).upper() == "APPROVED" and r.get("gate_id") in CONG:
            ra.setdefault(r["gate_id"], []).append(str(r.get("reviewer_role") or "?"))
    return ra


def _thong_so_that(study: str, out_dir: Path) -> List[Dict[str, Any]]:
    import nhat_quan_xuyen_cong as NQ  # noqa: PLC0415

    return list(NQ.doi_chieu(out_dir, study).get("thong_so") or [])


def _noi_cua(ts: Dict[str, Any]) -> List[Dict[str, Any]]:
    return [{"cong": g, "noi": str(n.get("noi") or "")} for n in ts.get("nguon") or [] if isinstance(n, dict)
            for g in _mo_rong_cong(n.get("cong"))]


def nguon_chuan(ts: Dict[str, Any]) -> Optional[str]:
    """Cổng NGUỒN CHUẨN của thông số = cổng của nơi khai ĐẦU TIÊN trong nhat_quan_xuyen_cong.

    Quy ước đo trên mã sống 01/12/2026: mỗi thông số khai nơi tính ra nó trước, các bản chép sau (co_mau ⇒ G3 rồi
    TRDS G2, SAP G4; ket_cuc_chinh/quan_the ⇒ G0; thiet_ke/chuan_bao_cao/ma_tran ⇒ G1) — khớp lời dặn trong chính
    công cụ đó «nguồn gốc là cổng tính ra nó». Dải «G1–G4» ⇒ cổng thấp nhất của dải. Không có nơi gắn cổng ⇒ None.
    """
    noi = _noi_cua(ts)
    return noi[0]["cong"] if noi else None


def phan_tich(study: str, out_dir: Path, *, cong: Optional[str] = None, thong_so: Optional[str] = None,
              tep: Optional[str] = None,
              trang_thai: Optional[Callable[[str, Path], Dict[str, Any]]] = None,
              so_cai: Optional[Callable[[Path], Dict[str, List[str]]]] = None,
              ds_thong_so: Optional[Callable[[str, Path], List[Dict[str, Any]]]] = None,
              deps: Optional[Dict[str, List[str]]] = None) -> Dict[str, Any]:
    """Báo cáo tác động của MỘT thay đổi dự kiến (đúng một trong cong/thong_so/tep). Chỉ đọc; bộ đo tiêm được."""
    trang_thai = trang_thai or _trang_thai_that
    so_cai = so_cai or _so_cai_that
    ds_thong_so = ds_thong_so or _thong_so_that
    deps = deps or phu_thuoc()
    kq: Dict[str, Any] = {"study": study, "diem_goc": None, "cong_goc": [], "anh_huong": [], "thong_so_lien_quan": [],
                          "muc_do": "KHONG_DO_DUOC", "ly_do_muc_do": [], "trinh_tu": [], "khong_do": [],
                          "canh_bao_nguon": [], "nguon_khoa": None}
    try:
        tat_ca_ts = ds_thong_so(study, out_dir)
    except Exception as exc:  # noqa: BLE001 — không đo được ⇒ ghi rõ, không đoán
        tat_ca_ts = None
        kq["khong_do"].append(f"nhất quán xuyên cổng: {type(exc).__name__}: {str(exc)[:120]}")
    if thong_so:
        ts = next((t for t in tat_ca_ts or [] if t.get("ma") == thong_so), None)
        kq["diem_goc"] = {"loai": "thong_so", "gia_tri": thong_so}
        if ts is None:
            kq["khong_do"].append(f"không có thông số «{thong_so}» trong nhat_quan_xuyen_cong (xem --liet-ke-thong-so)")
            return kq
        g0 = nguon_chuan(ts)
        goc = [g0] if g0 else []
        if not goc:
            kq["khong_do"].append(f"thông số «{thong_so}» chưa có nơi nào gắn cổng — không xác định được cổng gốc")
            return kq
    elif tep:
        g = cong_cua_tep(tep)
        kq["diem_goc"] = {"loai": "tep", "gia_tri": Path(tep).name}
        if g is None:
            kq["khong_do"].append(f"tệp «{Path(tep).name}» không mang tiền tố cổng GN_ — chỉ rõ --cong hoặc --thong-so")
            return kq
        goc = [g]
    else:
        if cong not in CONG:
            kq["khong_do"].append(f"cổng «{cong}» không thuộc G0–G10")
            return kq
        kq["diem_goc"] = {"loai": "cong", "gia_tri": cong}
        goc = [str(cong)]
    kq["cong_goc"] = goc
    ha = ha_nguon(goc, deps)
    # Thông số có NGUỒN CHUẨN ở cổng gốc ⇒ mọi bản chép ở cổng khác phải sửa cùng (nhất quán xuyên cổng).
    # Thông số cổng gốc chỉ CHÉP từ khâu khác ⇒ không kéo cổng nào theo, mà CẢNH BÁO: đổi nó thì phải sửa tại
    # nguồn chuẩn (nguyên tắc «sửa đúng khâu») — tuyệt đối không sửa bản chép ở khâu sau.
    cong_ts: Dict[str, List[str]] = {}
    kq["canh_bao_nguon"] = []
    for t in tat_ca_ts or []:
        noi = _noi_cua(t)
        if thong_so and t.get("ma") != thong_so:
            continue
        if not thong_so and not any(x["cong"] in goc for x in noi):
            continue
        g_chuan = nguon_chuan(t)
        kq["thong_so_lien_quan"].append({"ma": t.get("ma"), "ten": t.get("ten"), "muc": t.get("muc"),
                                         "nguon_chuan": g_chuan, "noi": noi})
        if g_chuan is not None and CONG.index(g_chuan) < min(CONG.index(g) for g in goc):
            # Nguồn chuẩn ở khâu SỚM hơn ⇒ ở cổng gốc chỉ là bản chép. Nguồn ở khâu muộn hơn (vd đề cương nộp G10)
            # thì ngược lại: chính cổng gốc là thượng nguồn ⇒ bản ở khâu sau phải đồng bộ theo (nhánh dưới).
            kq["canh_bao_nguon"].append({"ma": t.get("ma"), "nguon_chuan": g_chuan})
            continue
        moc = min(CONG.index(g) for g in goc)
        for x in noi:
            # Chỉ lan về khâu SAU cổng gốc: thay đổi ở khâu sau không bao giờ bắt khâu trước sinh lại (đo sống
            # 01/12: «de_cuong_nop» từng kéo G1 đã khoá vào danh sách khi sửa SAP G4 — sai chiều).
            if x["cong"] not in goc and CONG.index(x["cong"]) > moc:
                cong_ts.setdefault(x["cong"], []).append(str(t.get("ma")))
    try:
        tt = trang_thai(study, out_dir)
        hang = {r.get("gate"): r for r in tt.get("cong") or [] if isinstance(r, dict)}
        # Nguồn trạng thái khoá khai RÕ để bên đọc (gói trình ở repo gốc) phân biệt bản lấy khoá từ SỔ KHOÁ với bản cũ
        # lấy theo tiến độ (báo sai khâu đang mở theo CAPA là «chưa khoá») — thiếu trường ⇒ bên đọc coi là chưa đủ tin.
        kq["nguon_khoa"] = tt.get("nguon")
    except Exception as exc:  # noqa: BLE001
        hang = None
        kq["khong_do"].append(f"trạng thái khoá (sổ khoá · buoc_dang_mo): {type(exc).__name__}: {str(exc)[:120]}")
    try:
        ky = so_cai(out_dir)
    except Exception as exc:  # noqa: BLE001
        ky = None
        kq["khong_do"].append(f"sổ cái phê duyệt: {type(exc).__name__}: {str(exc)[:120]}")
    for g in CONG:
        if g not in goc and g not in ha and g not in cong_ts:
            continue
        r = (hang or {}).get(g) or {}
        da_khoa = r.get("da_khoa") if hang is not None else None
        co_tl = r.get("co_tai_lieu") if hang is not None else None
        # Mỗi vai MỘT lần (sổ cái giữ mọi lần ký lại — đo C1a 03/12: «STATISTICIAN» ×4 trong danh sách trình).
        vai = sorted({str(v) for v in (ky or {}).get(g) or []}) if ky is not None else None
        quan_he = "goc" if g in goc else ("ha_nguon" if g in ha else "chua_thong_so")
        hau_qua: List[str] = []
        if quan_he == "goc":
            hau_qua.append("cổng được sửa — sửa TẠI NGUỒN của chính cổng này, không vá ở khâu sau")
        elif quan_he == "ha_nguon":
            hau_qua.append("đọc checkpoint của cổng gốc — checkpoint sẽ CŨ (pipeline_freshness) ⇒ sinh lại và chấm lại")
        if g in cong_ts:
            hau_qua.append("chứa cùng thông số (" + ", ".join(sorted(set(cong_ts[g]))) + ") ⇒ sửa ĐỒNG BỘ, kiểm "
                           "nhat_quan_xuyen_cong")
        if da_khoa is True:
            hau_qua.append("ĐANG KHOÁ — sửa phải mở khoá có kiểm soát (CAPA + so_khoa mo), kiểm lại rồi khoá lại"
                           if quan_he == "goc" else "ĐANG KHOÁ — dấu khoá/xác nhận sẽ rơi khi nguồn đổi ⇒ khoá lại")
        if vai:
            hau_qua.append(f"có chữ ký ở sổ cái ({', '.join(sorted(set(vai)))}) gắn băm tài liệu ⇒ tài liệu đổi thì "
                           "chữ ký mất hiệu lực — chuẩn bị GÓI KÝ lại")
        if co_tl is False:
            hau_qua.append("chưa có tài liệu — chỉ cần sinh từ nguồn đã sửa")
        kq["anh_huong"].append({"gate": g, "quan_he": quan_he, "da_khoa": da_khoa, "co_tai_lieu": co_tl,
                                "chu_ky": vai, "hau_qua": hau_qua})
    # Mức tác động — tiêu chí rõ ràng. CAO dựa trên sự thật ĐÃ ĐO (khoá/chữ ký) thì giữ dù phần khác thiếu đo
    # (cận dưới đúng); còn lại mà thiếu bất kỳ phép đo nào ⇒ KHONG_DO_DUOC (⚪ không bao giờ hạ thành THẤP).
    for a in kq["anh_huong"]:
        if hang is not None and (a["da_khoa"] is None or a["co_tai_lieu"] is None):
            kq["khong_do"].append(f"{a['gate']}: trạng thái khoá/tài liệu không đo được")
    khoa = [a["gate"] for a in kq["anh_huong"] if a["da_khoa"] is True]
    ky_ds = [a["gate"] for a in kq["anh_huong"] if a["chu_ky"]]
    co = [a["gate"] for a in kq["anh_huong"] if a["co_tai_lieu"]]
    if khoa or ky_ds:
        kq["muc_do"] = "CAO"
        if khoa:
            kq["ly_do_muc_do"].append("cổng đã khoá bị kéo theo: " + ", ".join(khoa))
        if ky_ds:
            kq["ly_do_muc_do"].append("cổng có chữ ký bị kéo theo: " + ", ".join(ky_ds))
        if kq["khong_do"]:
            kq["ly_do_muc_do"].append("(mức CAO là cận dưới — còn phần chưa đo được)")
    elif kq["khong_do"]:
        kq["muc_do"] = "KHONG_DO_DUOC"
        kq["ly_do_muc_do"].append("thiếu phép đo: " + "; ".join(kq["khong_do"]))
    elif co:
        kq["muc_do"] = "TRUNG_BINH"
        kq["ly_do_muc_do"].append("cổng đã có tài liệu phải sinh lại/kiểm lại: " + ", ".join(co))
    else:
        kq["muc_do"] = "THAP"
        kq["ly_do_muc_do"].append("chưa cổng bị ảnh hưởng nào có tài liệu, khoá hay chữ ký")
    kq["trinh_tu"] = trinh_tu(study, kq)
    return kq


def _nhom_canh_bao(kq: Dict[str, Any]) -> Dict[str, List[str]]:
    """Gom cảnh báo «bản chép» theo cổng nguồn chuẩn, theo thứ tự cổng."""
    nhom: Dict[str, List[str]] = {}
    for c in kq.get("canh_bao_nguon") or []:
        nhom.setdefault(c["nguon_chuan"], []).append(str(c["ma"]))
    return {g: nhom[g] for g in CONG if g in nhom}


def trinh_tu(study: str, kq: Dict[str, Any]) -> List[str]:
    """Trình tự làm lại theo nguyên tắc tổng: sửa đúng khâu → kiểm → khoá → mới sinh lại khâu sau."""
    buoc: List[str] = []
    for g, ds in _nhom_canh_bao(kq).items():
        buoc.append(f"Nếu thay đổi chạm {', '.join(ds)} (nguồn chuẩn {g}): DỪNG — đó là bản chép; sửa TẠI {g}, chạy "
                    f"lại `python3 tools/phan_tich_tac_dong.py --study {study} --thong-so <mã>`")
    goc = [a for a in kq["anh_huong"] if a["quan_he"] == "goc"]
    for a in goc:
        if a["da_khoa"] is True:
            buoc.append(f"Mở khoá CÓ KIỂM SOÁT {a['gate']}: `python3 tools/capa.py mo --study {study} …` rồi "
                        f"`python3 tools/so_khoa.py mo --study {study} --cong {a['gate']} --capa <mã> --nguyen-nhan … "
                        "--nhom-mo <nhóm gốc> [--dot DC-… khi chuẩn đổi]`")
    for a in goc:
        buoc.append(f"Sửa tại nguồn {a['gate']} → kiểm: `python3 tools/nguyen_tac_cong.py ba-truc --study {study} "
                    f"--cong {a['gate']}` (khoa học · đạo đức & nguyên tắc · chất lượng)")
        buoc.append(f"Đủ ba trục ⇒ khoá lại {a['gate']}" + (" (gói ký lại: " + ", ".join(sorted(set(a["chu_ky"])))
                                                         + ")" if a["chu_ky"] else ""))
    for a in kq["anh_huong"]:
        if a["quan_he"] == "goc" or a["co_tai_lieu"] is False:
            continue
        buoc.append(f"{a['gate']}: sinh lại từ nguồn đã sửa → ba trục → khoá lại"
                    + (" (gói ký lại: " + ", ".join(sorted(set(a["chu_ky"]))) + ")" if a["chu_ky"] else ""))
    if kq["thong_so_lien_quan"]:
        buoc.append(f"Kiểm đồng bộ: `python3 tools/nhat_quan_xuyen_cong.py --study {study}` — 0 lệch cứng")
    buoc.append(f"Kiểm vỡ khoá: `python3 tools/so_khoa.py kiem --study {study}`")
    return buoc


def in_bao_cao(kq: Dict[str, Any]) -> str:
    dg = kq.get("diem_goc") or {}
    dong = [f"PHÂN TÍCH TÁC ĐỘNG — {kq['study']} · thay đổi {dg.get('loai', '?')} «{dg.get('gia_tri', '?')}»",
            f"Mức tác động: {kq['muc_do']} — " + "; ".join(kq["ly_do_muc_do"] or kq["khong_do"] or ["—"]),
            "Trạng thái khoá theo: " + {"so_khoa": "SỔ KHOÁ (qms/SO_KHOA.json)",
                                         "buoc_dang_mo": "tiến độ buoc_dang_mo (đề tài chưa có sổ khoá)"}.get(
                str(kq.get("nguon_khoa")), "không rõ")]
    for a in kq["anh_huong"]:
        nhan = {"goc": "● gốc", "ha_nguon": "↳ hạ nguồn", "chua_thong_so": "≡ cùng thông số"}[a["quan_he"]]
        dong.append(f"  {nhan} {a['gate']}: " + " · ".join(a["hau_qua"]))
    for t in kq["thong_so_lien_quan"]:
        dong.append(f"  thông số {t['ma']} ({t.get('muc')}; nguồn chuẩn {t.get('nguon_chuan')}): "
                    + ", ".join(f"{x['cong']} {x['noi']}" for x in t["noi"]))
    for g, ds in _nhom_canh_bao(kq).items():
        dong.append(f"  ⚠ ở {', '.join(kq['cong_goc'])} chỉ là BẢN CHÉP (nguồn chuẩn {g}): {', '.join(ds)}")
    for x in kq["khong_do"]:
        dong.append(f"  ⚪ {x}")
    if kq["trinh_tu"]:
        dong.append("Trình tự làm lại:")
        dong += [f"  {i}. {b}" for i, b in enumerate(kq["trinh_tu"], 1)]
    dong.append("Chỉ đọc — không sửa, không mở khoá, không ký. Cần bác sĩ kiểm chứng.")
    return "\n".join(dong)


def ma_thoat(kq: Dict[str, Any]) -> int:
    return {"THAP": 0, "TRUNG_BINH": 1, "CAO": 1}.get(kq["muc_do"], 2)


def main(argv: Optional[List[str]] = None) -> int:
    Q.ep_utf8()
    ap = argparse.ArgumentParser(description="Phân tích tác động giữa các cổng — chỉ đọc.")
    ap.add_argument("--study", required=True)
    nhom = ap.add_mutually_exclusive_group(required=True)
    nhom.add_argument("--cong", choices=CONG)
    nhom.add_argument("--thong-so")
    nhom.add_argument("--tep")
    nhom.add_argument("--liet-ke-thong-so", action="store_true")
    ap.add_argument("--json", action="store_true")
    try:
        a = ap.parse_args(argv)
    except SystemExit:
        return 3
    if not Q.ma_de_tai_hop_le(a.study) or not Q.thu_muc_de_tai(a.study).is_dir():
        print(f"❌ không có exports/{a.study}", file=sys.stderr)
        return 3
    out = Q.thu_muc_de_tai(a.study)
    if a.liet_ke_thong_so:
        for t in _thong_so_that(a.study, out):
            print(f"{t.get('ma')}: {t.get('ten')} — " + ", ".join(f"{x['cong']}" for x in _noi_cua(t)))
        return 0
    kq = phan_tich(a.study, out, cong=a.cong, thong_so=a.thong_so, tep=a.tep)
    print(json.dumps(kq, ensure_ascii=False, indent=1) if a.json else in_bao_cao(kq))
    return ma_thoat(kq)


if __name__ == "__main__":
    raise SystemExit(main())
