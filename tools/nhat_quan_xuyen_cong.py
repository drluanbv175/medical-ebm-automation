#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""NHẤT QUÁN XUYÊN CỔNG G0–G10 — thông số then chốt của đề tài phải mang CÙNG giá trị ở mọi cổng dùng nó (04/10/2026).

VÌ SAO CÓ. Mỗi cổng giữ bản sao RIÊNG của cùng một thông số:
  • kết cục chính: gate_params.G0 · gate_params.G1 · mục TRDS 19 của bản đăng ký G2 · §2 SAP (G4) · gate_params.G8;
  • cỡ mẫu kế hoạch: checkpoint G3 · gate_params.G3 · mục TRDS 17 · n_from_g3 của G4 · §12 SAP;
  • thiết kế: study_meta · gate_params.G1 · checkpoint G1/G2/G3/G4/… · mục TRDS 15 (Interventional/Observational).
Các phép so trước đây RẢI RÁC theo cặp (G4 so SAP với G3 và G0/G1; G8 so kết cục) — không chỗ nào nhìn CẢ chuỗi, nên
một thông số lệch giữa hồ sơ đạo đức, SAP và đề cương chỉ lộ ra khi Hội đồng hay tạp chí đọc. Bác sĩ yêu cầu
04/10/2026: các cổng phải «có sự điều phối giữa các cổng một cách thống nhất».

LÀM GÌ (CHỈ ĐỌC exports/<study>/, không sửa artifact nào, không chọn giá trị «đúng» thay chủ nhiệm):
  • Gom giá trị của từng thông số từ MỌI nơi nó xuất hiện (cổng · nơi đọc · giá trị).
  • Xếp mức:
    - LỆCH CỨNG (G10 CHẶN — phải sửa trước khi phát hành): cỡ mẫu kế hoạch · alpha · power · mã thiết kế · loại
      nghiên cứu khai ở đăng ký (Interventional/Observational) trái với thiết kế · loại giả thuyết (G0 ↔ G3 ↔ SAP §12) ·
      sai số cho phép d của thiết kế theo độ chính xác (G3 ↔ SAP §12) — hai trục cuối thêm 06/10/2026.
    - LỆCH MỀM (G10 giữ ở DRAFT — chủ nhiệm xác nhận/giải trình): kết cục chính khác nhau giữa các cổng (so theo mã
      biến/định danh trước, rồi theo độ trùng từ). Đổi kết cục chính là lỗi liêm chính kinh điển (outcome switching).
      Phép so từ CỐ Ý CHẶT («tử vong» ≠ «tử vong do tim mạch»): bỏ sót đổi kết cục nguy hơn một lần chủ nhiệm giải
      trình. Khi các mô tả thật ra là MỘT kết cục, chủ nhiệm ghi `gate_params.G10.xac_nhan_ket_cuc_chinh` gồm
      `giai_trinh` + `reviewed_at` (ISO, không ở tương lai) + `dau_van_tay` (CLI in ra) — xác nhận GẮN với đúng tập mô
      tả lúc xác nhận; mô tả đổi sau đó ⇒ xác nhận hết hiệu lực. Có xác nhận hợp lệ ⇒ hạ xuống CẦN XEM (vẫn hiện ra).
      Khi kết cục chính ĐÃ ĐỔI THẬT (06/10/2026, G10-07): chủ nhiệm khai `gate_params.G10.sua_doi_ket_cuc_chinh` (danh
      sách theo thời gian; mỗi lần: ket_cuc_cu · ket_cuc_moi · ly_do ≥ 30 ký tự · ma_sua_doi · ngay_sua_doi ·
      irb_chap_thuan · dang_ky_cap_nhat · ngay_cap_nhat_dang_ky · reviewed_by_role=PI · reviewed_at; lần cuối gắn
      dau_van_tay; tới bản thảo thì thêm cong_bo_trong_ban_thao). Hợp lệ khi: chuỗi nối tiếp, mọi nơi ghi thuộc chuỗi,
      SAP §2 và khai báo G8 là kết cục MỚI nhất (G0/G1/bản nháp đăng ký được giữ kết cục cũ — không sửa ngược hồ sơ
      cổng), sửa TRƯỚC ngày khoá dữ liệu, bản thảo có câu báo cáo thay đổi (CONSORT 2025 mục 10; SPIRIT 2025 mục 31)
      ⇒ CẦN XEM; thiếu bất kỳ điều nào ⇒ LỆCH MỀM kèm lý do.
    - CẦN XEM (chỉ báo, không đổi trạng thái cổng): quần thể diễn đạt khác xa nhau; cỡ mẫu được tính cho một kết cục
      mà G1 xếp là THỨ CẤP; thiết kế chẩn đoán khai «Interventional» ở đăng ký (cơ quan đăng ký xếp khác nhau).
  • Thông số có ở < 2 nơi ⇒ «chưa đủ để so» — KHÔNG phải «khớp». Ở G10, thông số BẮT BUỘC theo thiết kế (mã thiết kế ·
    cỡ mẫu trừ định tính/tổng quan · kết cục chính trừ định tính) mà «chưa đủ để so» ⇒ REVIEW.

Mã thoát CLI (theo trạng thái G10): 0 PASS · 1 REVIEW (lệch mềm / thông số bắt buộc chưa đủ để so) · 2 BLOCK (lệch
cứng) · 3 không đọc được đề tài hoặc bộ đối chiếu hỏng.
Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
import math
import re
import sys
import unicodedata
from datetime import date, datetime
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

BASE = Path(__file__).resolve().parents[1]
TOOLS = BASE / "tools"
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

import han_bien_nhan_de_tai as HB  # noqa: E402 — 14/12/2026: hạn biên nhận rút bài chỉ chặn khi khoá đề tài
import hop_dong_sap as HD  # noqa: E402 — 24/11/2026: phía SAP của mọi trục đọc HỢP ĐỒNG SAP máy đọc
import placeholder_contract as PC  # noqa: E402

MUC_KHOP = "khop"
MUC_LECH_CUNG = "lech_cung"
MUC_LECH_MEM = "lech_mem"
MUC_CAN_XEM = "can_xem"
MUC_CHUA_DU = "chua_du"
_THU_TU_MUC = {MUC_LECH_CUNG: 4, MUC_LECH_MEM: 3, MUC_CAN_XEM: 2, MUC_KHOP: 1, MUC_CHUA_DU: 0}
BIEU_TUONG = {MUC_LECH_CUNG: "🔴", MUC_LECH_MEM: "🟠", MUC_CAN_XEM: "🟡", MUC_KHOP: "🟢", MUC_CHUA_DU: "⚪"}

# Loại nghiên cứu mục TRDS 15 suy từ thiết kế — chỉ hai tập CHẮC CHẮN; thiết kế khác không so (tránh lệch cứng giả).
THIET_KE_CAN_THIEP = frozenset({"rct", "non_randomized"})
THIET_KE_QUAN_SAT = frozenset({"case_control", "cohort", "cross_sectional", "case_report", "prediction"})


def loai_dang_ky_mong_doi(tk: Optional[str], meta: Optional[Dict[str, Any]]) -> Tuple[Optional[str], str]:
    """Loại nghiên cứu TRDS 15 MONG ĐỢI cho thiết kế ``tk`` của CHÍNH đề tài (08/12/2026) ⇒ («interventional» /
    «observational» / None, lý do).

    Trước đây chỉ theo MÃ CHUỖI: thử nghiệm một nhánh / bán thực nghiệm chạy trên mã «cohort» bị mong đợi Observational
    ⇒ đăng ký khai ĐÚNG «Interventional» lại bị báo LỆCH CỨNG, còn khai sai «Observational» thì «khớp». Nay qua nguồn
    chung ``bien_the_thiet_ke.phan_loai_de_tai`` (cùng hàm G2 và G8 dùng): thử nghiệm theo ICMJE ⇒ interventional; biến
    thể trước–sau/ITS mà PI chưa khai ``gate_params.G1.interventional`` ⇒ None kèm lý do (CẦN XEM, không so cứng); thiết
    kế quan sát chắc chắn ⇒ observational; còn lại ⇒ None."""
    import bien_the_thiet_ke as BTTK  # noqa: PLC0415

    tn, ly_do = BTTK.phan_loai_de_tai(meta if isinstance(meta, dict) else {}, tk)
    if tn is True or tk in THIET_KE_CAN_THIEP:
        return "interventional", ly_do
    if tn is None:
        return None, ly_do
    if tk in THIET_KE_QUAN_SAT:
        return "observational", ""
    return None, ""


# Nghiên cứu độ chính xác chẩn đoán: cơ quan đăng ký xếp khi Interventional khi Observational ⇒ chỉ CẦN XEM.
THIET_KE_DANG_KY_MO_HO = frozenset({"diagnostic"})
# Thông số mà G10 đòi phải SO ĐƯỢC (≥ 2 nơi) theo thiết kế — thiếu ⇒ REVIEW, không phải PASS im lặng.
_KHONG_CO_CO_MAU = frozenset({"qualitative", "sr_ma", "systematic_review"})
_KHONG_CO_KET_CUC = frozenset({"qualitative"})
# Thông số không áp dụng theo khung §12 (g4_quality_gate.loai_muc_12): độ chính xác / SR–dự báo không có power; định
# tính không có alpha lẫn power.
# 17/11/2026: thêm «loai_gia_thuyet» cho định tính và N theo phương pháp riêng (tổng quan–gộp, mô hình dự báo) — không
# kiểm định giả thuyết theo lực nên chỉ có ≤ 1 nơi ghi (mặc định của G0) ⇒ «chưa đủ» vĩnh viễn; hai nơi LỆCH vẫn báo.
_KHONG_AP_DUNG_THEO_MUC_12 = {"chinh_xac": frozenset({"power"}),
                              "khong_power": frozenset({"power", "loai_gia_thuyet"}),
                              "dinh_tinh": frozenset({"alpha", "power", "loai_gia_thuyet"})}

_DINH_DANH = re.compile(r"\b[A-Za-z][A-Za-z0-9]*_[A-Za-z0-9_]+\b")
_TU = re.compile(r"[0-9]+/[0-9]+|>=|<=|≥|≤|\w+", re.UNICODE)
_TU_DUNG = frozenset("""của và cho theo là có các được trong khi với một những để từ này đó thì ở trên dưới bằng hay
hoặc nếu chỉ cũng như đã sẽ đang the of and for in to a an with on by or at from""".split())
_O_TRONG = re.compile(
    r"^\s*(\[\s*CẦN|\[\s*CAN\s|TBD\b|TODO\b|N/?A\b|none\b|null\b|chưa\s+(có|xác định)\b|[—–\-]+\s*$)", re.I)
# Số đầu tiên trong một chuỗi; nhận dấu phân cách nghìn kiểu Việt («1.000») lẫn kiểu Anh («1,000»), khoảng trắng mỏng.
_SO = re.compile(r"[-+]?\d+(?:[.,   ]\d{3})*(?:[.,]\d+)?")
_NGHIN = re.compile(r"^[-+]?\d{1,3}(?:[.,   ]\d{3})+$")


# ----------------------------------------------------------------------------------------------- đọc
def _doc_json(p: Path) -> Dict[str, Any]:
    try:
        v = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return {}
    return v if isinstance(v, dict) else {}


def _doc_text(p: Path) -> str:
    try:
        return p.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return ""


def _co_that(v: Any) -> bool:
    """Giá trị THẬT (không rỗng, không ô mẫu «[CẦN …]», không «None»/«—»). Số 0 vẫn là giá trị thật ở tầng này —
    bộ chuẩn hoá của từng thông số tự loại số vô nghĩa (N = 0, α = 0)."""
    if v is None or isinstance(v, bool):
        return False
    if isinstance(v, (int, float)):
        return True
    if isinstance(v, (list, dict)):
        return any(_co_that(x) for x in (v.values() if isinstance(v, dict) else v))
    s = PC.chu_sach(str(v)).strip()
    return bool(s) and not _O_TRONG.match(s) and "[CẦN" not in s.upper()


def _van_ban(v: Any) -> str:
    """Mọi kiểu giá trị (chuỗi, dict, list, repr dict) ⇒ một chuỗi để so từ. dict/list không làm hỏng bộ so."""
    v = _mo_repr(v)
    if isinstance(v, dict):
        return "; ".join(_van_ban(x) for x in v.values() if _co_that(x))
    if isinstance(v, (list, tuple, set)):
        return "; ".join(_van_ban(x) for x in v if _co_that(x))
    return str(v).strip() if _co_that(v) else ""


def _gp(meta: Dict[str, Any], gate: str) -> Dict[str, Any]:
    gps = meta.get("gate_params")
    v = (gps if isinstance(gps, dict) else {}).get(gate) or {}
    return v if isinstance(v, dict) else {}


def _mo_repr(v: Any) -> Any:
    """Giá trị mục TRDS có thể là repr của dict/list (str(dict)) — mở an toàn bằng literal_eval, hỏng thì giữ chuỗi."""
    if isinstance(v, str) and v.strip()[:1] in "{[":
        try:
            return ast.literal_eval(v.strip())
        except (ValueError, SyntaxError, MemoryError, RecursionError):
            return v
    return v


def _ten_ket_cuc(v: Any) -> str:
    v = _mo_repr(v)
    if isinstance(v, dict):
        for k in ("name", "ten", "label", "outcome"):
            if _co_that(v.get(k)):
                return _van_ban(v[k])
        return ""
    if isinstance(v, list):
        return "; ".join(_ten_ket_cuc(x) for x in v if _co_that(x))
    return str(v).strip() if _co_that(v) else ""


def _trds(out_dir: Path, study: str) -> Dict[str, Any]:
    """{số mục TRDS: giá trị} của bản đăng ký G2 (nếu có)."""
    d = _doc_json(out_dir / f"G2_REGISTRATION_DRAFT_{study}.json")
    ra: Dict[str, Any] = {}
    items = d.get("items")
    for it in items if isinstance(items, list) else []:
        if isinstance(it, dict) and str(it.get("number", "")).strip():
            ra[str(it["number"]).strip()] = it.get("value")
    return ra


def _sap(out_dir: Path, study: str) -> Tuple[Dict[str, Any], Dict[str, Any], List[str]]:
    """(nội dung hợp đồng SAP máy đọc, số liệu đã ký §12/§1/chứng chỉ, lỗi hợp đồng) — 24/11/2026: phía SAP của mọi trục
    đọc HỢP ĐỒNG G4_SAP_CONTRACT_<mã>.json (hop_dong_sap), không tự dò chữ SAP. Không có SAP ⇒ ({}, {}, []); có SAP mà
    hợp đồng thiếu/cũ/lệch ⇒ trục `hop_dong_sap` báo LỆCH CỨNG kèm lỗi, còn các trục khác so với hợp đồng TẠM lập từ SAP
    hiện tại (22/12/2026, `HD.doc_de_so`) — trước đây chúng «coi như chưa có SAP» nên lệch mới bị che."""
    out_dir = Path(out_dir)
    if not (out_dir / HD.ten_sap(study)).is_file():
        return {}, {}, []
    hd, loi = HD.doc_de_so(out_dir, study)
    nd = hd.get("noi_dung") if hd is not None and isinstance(hd.get("noi_dung"), dict) else {}
    return nd, (nd.get("so_lieu_ky") or {}), list(loi)


def _nd_sap(sap: Any) -> Dict[str, Any]:
    """Nội dung hợp đồng SAP từ đối số trục: hợp đồng/nội dung (đường chạy thật) hoặc chữ SAP (kiểm đơn vị — suy qua bộ
    đọc SAP DUY NHẤT hop_dong_sap, không dò chữ ở đây)."""
    if isinstance(sap, dict):
        nd = sap.get("noi_dung") if "noi_dung" in sap else sap
        return nd if isinstance(nd, dict) else {}
    return HD.rut_noi_dung(str(sap)) if sap else {}


def _ket_cuc_chinh_sap(sap: Any) -> str:
    """Nguyên văn sau «**Kết cục chính[ (MTk)]:**» ở SAP §2 — từ hợp đồng SAP (`ket_cuc_sap.nguyen_van`)."""
    return str((_nd_sap(sap).get("ket_cuc_sap") or {}).get("nguyen_van") or "")


def _ten_ket_cuc_sap(sap: Any) -> str:
    """Phần TÊN kết cục chính ở SAP §2 (bỏ chú thích điền sẵn và đuôi máy điền «; đo bằng …; thời điểm: … — biến `x`»)
    — từ hợp đồng SAP (`ket_cuc_sap.ten`). Thước đo/thời điểm có trục riêng (`thoi_diem_ket_cuc`)."""
    return str((_nd_sap(sap).get("ket_cuc_sap") or {}).get("ten") or "")


# --------------------------------------------------------------------- thời điểm đo kết cục chính (PICO-T)
# THÊM 15/11/2026 (bác sĩ «Tiếp tục vấn đề còn lại» sau kiểm toàn hệ theo khung 12 bước): chữ T của PICO(T) là mục DUY
# NHẤT của khung chưa có trục máy (lần kiểm trước chỉ soi tay). Đổi thời điểm đo kết cục chính là một dạng đổi kết cục.
_KHOANG_TG_RE = HD.KHOANG_TG_RE
_NGAY_RE = HD.NGAY_RE


def moc_thoi_gian(v: Any) -> Tuple[frozenset, frozenset]:
    """(khoảng thời gian «12 tháng», mốc ngày «01/01», «31/12», «2026») trong một mô tả thời điểm đo — bộ đọc chung."""
    return HD.moc_thoi_gian(_van_ban(v))


def _thoi_diem_sap(sap: Any) -> Tuple[str, bool]:
    """(mô tả thời điểm đo kết cục chính trong SAP §2, SAP §2 có dòng kết cục chính?) — từ hợp đồng SAP."""
    kc = _nd_sap(sap).get("ket_cuc_sap") or {}
    return str(kc.get("thoi_diem") or ""), bool(kc.get("co_dong_chinh"))


def truc_thoi_diem_ket_cuc(meta: Dict[str, Any], trds: Dict[str, Any], sap_text: str,
                           thiet_ke: Optional[str] = None) -> Dict[str, Any]:
    """Thời điểm đo kết cục chính G0 ↔ G1 ↔ TRDS mục 19 ↔ SAP §2.

    Nghiên cứu ĐỊNH TÍNH (`thiet_ke == "qualitative"`): «kết cục chính» của SAP định tính là hiện tượng/câu hỏi nghiên
    cứu, không có thời điểm đo kiểu định lượng ⇒ KHÔNG đòi SAP §2 nêu thời điểm (đo trên 8 thiết kế giả 15/11/2026: trục
    từng báo «cần xem» sai cho định tính). Mốc thời gian nếu có ở các nơi vẫn được so như thường."""
    kc_g1 = _mo_repr(_gp(meta, "G1").get("primary_outcome"))
    kc19 = _mo_repr(trds.get("19"))
    tp_sap, co_kc_sap = _thoi_diem_sap(sap_text or "")
    nguon = [n for n in (
        {"cong": "G0", "noi": "study_meta.gate_params.G0.primary_outcome_timepoint",
         "gia_tri": _van_ban(_gp(meta, "G0").get("primary_outcome_timepoint"))},
        {"cong": "G1", "noi": "study_meta.gate_params.G1.primary_outcome.timepoint",
         "gia_tri": _van_ban(kc_g1.get("timepoint")) if isinstance(kc_g1, dict) else ""},
        {"cong": "G2", "noi": "đăng ký TRDS mục 19 (timepoint)",
         "gia_tri": _van_ban(kc19.get("timepoint")) if isinstance(kc19, dict) else ""},
        {"cong": "G4", "noi": "SAP §2 (thời điểm đo kết cục chính)", "gia_tri": tp_sap},
    ) if _co_that(n["gia_tri"])]
    ten = "Thời điểm đo kết cục chính (PICO-T)"
    if len(nguon) < 2:
        return _ket("thoi_diem_ket_cuc", ten, nguon, MUC_CHUA_DU, "chỉ có ≤ 1 nơi ghi thời điểm đo — chưa đủ để so")
    moc = {n["cong"]: moc_thoi_gian(n["gia_tri"]) for n in nguon}
    ghi: List[str] = []
    muc = MUC_KHOP
    for i, loai in ((0, "khoảng thời gian"), (1, "mốc ngày")):
        tap = {c: m[i] for c, m in moc.items() if m[i]}
        if len(set(tap.values())) > 1:
            muc = MUC_LECH_MEM
            ghi.append(f"{loai} khác nhau: " + "; ".join(f"{c} {sorted(v)}" for c, v in tap.items()))
    co_moc = [c for c, m in moc.items() if m[0] or m[1]]
    khong_moc = [c for c, m in moc.items() if not (m[0] or m[1])]
    if muc == MUC_KHOP and co_moc and khong_moc:
        muc = MUC_CAN_XEM
        ghi.append(f"{', '.join(khong_moc)} không nêu mốc thời gian, {', '.join(co_moc)} có — chủ nhiệm đọc lại")
    if muc == MUC_KHOP and not co_moc:
        phu = min(_bao_ham(nguon[0]["gia_tri"], n["gia_tri"]) for n in nguon[1:])
        if phu < 0.5:
            muc = MUC_CAN_XEM
            ghi.append(f"mô tả thời điểm đo trùng từ thấp ({phu:.2f}) giữa các nơi — chủ nhiệm đọc lại")
    if co_kc_sap and not tp_sap and thiet_ke != "qualitative":
        muc = MUC_CAN_XEM if muc == MUC_KHOP else muc
        ghi.append("SAP §2 chưa nêu thời điểm đo kết cục chính — thêm dòng «**Thời điểm đo:**» theo G1")
    if not ghi:
        tat_ca = sorted(set().union(*[m[0] | m[1] for m in moc.values()]))
        ghi.append(f"{len(nguon)} nơi cùng một thời điểm đo" + (f" (mốc: {', '.join(tat_ca)})" if tat_ca else ""))
    return _ket("thoi_diem_ket_cuc", ten, nguon, muc, " · ".join(ghi))


# ----------------------------------------------------------------------------------------------- so
def _so_dau(v: Any) -> Optional[float]:
    """Số đầu tiên của giá trị: số thật giữ nguyên; chuỗi «N = 1.000 người» ⇒ 1000.0; «0,05» ⇒ 0.05; «80%» ⇒ 80.0."""
    if isinstance(v, bool) or v is None:
        return None
    if isinstance(v, (int, float)):
        return float(v)
    m = _SO.search(unicodedata.normalize("NFC", str(v)))
    if not m:
        return None
    t = m.group(0)
    if _NGHIN.match(t):
        t = re.sub(r"[.,   ]", "", t)
    else:
        t = t.replace(" ", "").replace(" ", "").replace(" ", "").replace(",", ".")
    try:
        return float(t)
    except ValueError:
        return None


def _so_nguyen(v: Any) -> Optional[int]:
    """Cỡ mẫu: số nguyên dương; 0/âm/không đọc được ⇒ None (không phải một giá trị để so)."""
    x = _so_dau(v)
    if x is None or x <= 0:
        return None
    return int(round(x))


def _ty_le(v: Any) -> Optional[float]:
    """alpha/power về dạng phân số (80 hoặc «80%» ⇒ 0.8). 0 hoặc > 100 ⇒ None (vô nghĩa, không đem so)."""
    x = _so_dau(v)
    if x is None or x <= 0 or x > 100:
        return None
    return round(x / 100.0, 6) if x > 1 else round(x, 6)


def _tu(s: Any) -> set:
    s = unicodedata.normalize("NFC", _van_ban(s)).lower()
    return {t for t in _TU.findall(s) if t not in _TU_DUNG and (len(t) > 1 or t.isdigit())}


def _dinh_danh(s: Any) -> set:
    return {t.lower() for t in _DINH_DANH.findall(_van_ban(s))}


def cung_ket_cuc(a: Any, b: Any) -> bool:
    """Hai mô tả có cùng chỉ MỘT kết cục? Mã biến/định danh trùng ⇒ cùng; cả hai có định danh mà rời nhau ⇒ khác; còn
    lại xét độ trùng từ (Jaccard ≥ 0,5). CỐ Ý CHẶT — xem docstring module (xác nhận của chủ nhiệm)."""
    da, db = _dinh_danh(a), _dinh_danh(b)
    if da and db:
        return bool(da & db)
    ta, tb = _tu(a), _tu(b)
    if not ta or not tb:
        return False
    return len(ta & tb) / len(ta | tb) >= 0.5


def _bao_ham(con: Any, cha: Any) -> float:
    """Tỉ lệ từ của `con` có mặt trong `cha` (độ bao hàm, dùng cho văn bản dài–ngắn lệch nhau)."""
    tc = _tu(con)
    return (len(tc & _tu(cha)) / len(tc)) if tc else 0.0


#: Ngưỡng phủ khi so quần thể theo CHIỀU CỔNG (bản trước → bản sau): dưới ngưỡng ⇒ cần xem.
NGUONG_PHU_QUAN_THE = 0.7


_NGUONG_RE = re.compile(
    r"(?:(≥|≤|>=|<=|>|<|từ|đủ|trên|dưới|ít nhất|tối thiểu|tối đa|không quá|hơn)\s*)?(\d+(?:[.,]\d+)?)\s*"
    r"(tuổi|tháng|năm|tuần|ngày|giờ|kg|mmhg|%|lần)?",
    re.IGNORECASE)


def _nguong_quan_the(s: Any) -> set:
    """Các NGƯỠNG tiêu chí chọn trong mô tả quần thể: con số đi kèm dấu so sánh («≥18», «từ 18») hoặc đơn vị
    («3 tháng», «60 tuổi»). Con số trơn (tên bệnh viện «175», số mục «4.3», mã khoa «C1») KHÔNG phải ngưỡng."""
    ra = set()
    van = unicodedata.normalize("NFC", _van_ban(s)).lower()
    for m in _NGUONG_RE.finditer(van):
        so_sanh, so, don_vi = m.group(1) or "", m.group(2), m.group(3) or ""
        # Ngày/tháng/năm («01/2026», «1/2026», «2026-01») KHÔNG phải ngưỡng tiêu chí (sửa theo thẩm định #268).
        if van[m.end(2):m.end(2) + 1] in ("/", "-") or van[max(0, m.start(2) - 1):m.start(2)] in ("/", "-"):
            continue
        if not (so_sanh or don_vi):
            continue
        so_sanh = {">=": "≥", "<=": "≤", "từ": "≥", "đủ": "≥", "ít nhất": "≥", "tối thiểu": "≥", "trên": ">",
                   "hơn": ">",
                   "dưới": "<", "tối đa": "≤", "không quá": "≤"}.get(so_sanh, so_sanh)
        ra.add(f"{so_sanh}{so.replace(',', '.')}{(' ' + don_vi) if don_vi else ''}".strip())
    return ra


def _so_quan_the_hai_chieu(nguon_qt: List[Dict[str, Any]]) -> Dict[str, Any]:
    """So quần thể THEO CẢ HAI CHIỀU (bác sĩ duyệt 15/11/2026, kiểm đồng bộ xuyên cổng).

    Bản cũ lấy max(bao_hàm(a⊂b), bao_hàm(b⊂a)) cho mỗi cặp ⇒ bản sau CHỈ cần là tập con của bản trước là «khớp 1.00»:
    G1 bỏ hẳn «đang điều trị ≥3 tháng… tại phòng khám nội tim mạch» của G0 vẫn 🟢 (đo trên giả lập
    ZZSIM-DONGBO-TUANTHU-THA-20261115). Nay xét chiều CỔNG: từ của bản TRƯỚC có còn trong bản SAU không.
      • mất NGƯỠNG SỐ (con số/so sánh ≥ ≤ của bản trước vắng ở bản sau) ⇒ LỆCH MỀM — đổi tiêu chí chọn là đổi quần thể,
        chủ nhiệm giải trình như đổi kết cục (G10-AUTO-11 giữ REVIEW);
      • phủ < NGUONG_PHU_QUAN_THE ⇒ CẦN XEM, kèm danh sách từ bị mất (không đổi trạng thái cổng — diễn đạt khác nhau tự
        nhiên).
    Nguồn đến theo thứ tự cổng (G0 → G1 → G2), nên cặp (i, j>i) đúng chiều trước → sau."""
    mat_so: List[str] = []
    ghi: List[str] = []
    thap = 1.0
    for i, a in enumerate(nguon_qt):
        for b in nguon_qt[i + 1:]:
            phu = _bao_ham(a["gia_tri"], b["gia_tri"])
            thap = min(thap, phu)
            thieu = sorted(_tu(a["gia_tri"]) - _tu(b["gia_tri"]))
            # So theo CON SỐ của ngưỡng: «≥18» (G0) và «đủ 18 tuổi» (G1) là cùng ngưỡng — diễn đạt khác không phải mất;
            # con số của ngưỡng bản trước VẮNG HẲN ở bản sau («≥3 tháng» bị bỏ) mới là mất ngưỡng.
            so_b = set(re.findall(r"\d+(?:[.,]\d+)?", _van_ban(b["gia_tri"]).replace(",", ".")))
            so_thieu = sorted(t for t in _nguong_quan_the(a["gia_tri"])
                              if (re.search(r"\d+(?:\.\d+)?", t) or [None])[0] not in so_b)
            if so_thieu:
                mat_so.append(f"{b['cong']} mất ngưỡng của {a['cong']}: {', '.join(so_thieu)}")
            if phu < NGUONG_PHU_QUAN_THE and thieu:
                ghi.append(f"{b['cong']} thiếu so với {a['cong']} (phủ {phu:.2f}): {', '.join(thieu[:12])}")
    if mat_so:
        return _ket("quan_the", "Quần thể nghiên cứu", nguon_qt, MUC_LECH_MEM,
                    "; ".join(mat_so + ghi) + " — tiêu chí chọn bị mất/đổi giữa các cổng; thống nhất tại cổng gốc "
                    "hoặc chủ nhiệm giải trình")
    if ghi:
        return _ket("quan_the", "Quần thể nghiên cứu", nguon_qt, MUC_CAN_XEM,
                    "; ".join(ghi) + " — chủ nhiệm đọc lại xem có tiêu chí nào bị mất")
    return _ket("quan_the", "Quần thể nghiên cứu", nguon_qt, MUC_KHOP,
                f"phủ theo chiều cổng thấp nhất {thap:.2f} (từ của bản trước còn trong bản sau)")


def _muc_cao_nhat(muc: Iterable[str]) -> str:
    ds = list(muc)
    return max(ds, key=lambda m: _THU_TU_MUC[m]) if ds else MUC_CHUA_DU


def _ket(ma: str, ten: str, nguon: List[Dict[str, Any]], muc: str, ghi_chu: str) -> Dict[str, Any]:
    return {"ma": ma, "ten": ten, "muc": muc, "nguon": nguon, "ghi_chu": ghi_chu}


def _so_bang_nhau(ma: str, ten: str, nguon: List[Dict[str, Any]], chuan) -> Dict[str, Any]:
    """Thông số số học: mọi nguồn có giá trị phải TRÙNG nhau sau chuẩn hoá — lệch ⇒ LỆCH CỨNG."""
    co = [n for n in nguon if chuan(n["gia_tri"]) is not None]
    if len(co) < 2:
        return _ket(ma, ten, nguon, MUC_CHUA_DU, "chỉ có ≤ 1 nơi ghi — chưa đủ để so (KHÔNG phải «khớp»)")
    khac = sorted({chuan(n["gia_tri"]) for n in co})
    if len(khac) == 1:
        return _ket(ma, ten, nguon, MUC_KHOP, f"{len(co)} nơi cùng giá trị {khac[0]}")
    return _ket(ma, ten, nguon, MUC_LECH_CUNG,
                f"{len(khac)} giá trị khác nhau {khac} — sửa về MỘT giá trị (nguồn gốc là cổng tính ra nó) rồi chạy "
                "lại các cổng sau")


def _loai_dang_ky(loai: Any) -> Optional[str]:
    """Loại nghiên cứu khai ở TRDS 15 ⇒ «interventional»/«observational»/None. So theo TỪ, không theo chuỗi con:
    «Non-interventional» là quan sát (bản cũ so chuỗi con nên «interventional» lọt qua cho thiết kế RCT)."""
    s = unicodedata.normalize("NFC", _van_ban(loai)).lower()
    s = re.sub(r"\bnon[\s\-_]*interventional\b", "observational", s)
    s = re.sub(r"\bkhông\s+can\s+thiệp\b", "quan sát", s)
    tu = set(re.findall(r"\w+", s))
    can_thiep = "interventional" in tu or "can thiệp" in s
    quan_sat = "observational" in tu or "quan sát" in s
    if can_thiep and not quan_sat:
        return "interventional"
    if quan_sat and not can_thiep:
        return "observational"
    return None


def dau_van_tay_ket_cuc(nguon_kc: List[Dict[str, Any]]) -> str:
    """Dấu vân tay của TẬP mô tả kết cục chính đang có (cổng · nơi · giá trị đã chuẩn hoá NFC + bỏ khoảng trắng thừa).
    Chủ nhiệm xác nhận «cùng một kết cục» phải chép đúng dấu này — mô tả đổi ⇒ dấu đổi ⇒ xác nhận hết hiệu lực."""
    phan = sorted(f"{n['cong']}|{n['noi']}|{' '.join(unicodedata.normalize('NFC', str(n['gia_tri'])).split())}"
                  for n in nguon_kc)
    return hashlib.sha256("\n".join(phan).encode("utf-8")).hexdigest()[:16]


def _iso_khong_tuong_lai(v: Any) -> bool:
    text = str(v or "").strip()
    if not text:
        return False
    try:
        t = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        return False
    return t <= (datetime.now(tz=t.tzinfo) if t.tzinfo else datetime.now())


def _gia_tri_chuan(n: Dict[str, Any]) -> str:
    return " ".join(unicodedata.normalize("NFC", str(n.get("gia_tri"))).split())


def ban_sao_nguyen_van_cua_tap_da_xac_nhan(nguon_kc: List[Dict[str, Any]], dau_xn: str) -> Optional[List[str]]:
    """Các cổng chỉ CHÉP NGUYÊN VĂN một mô tả trong tập chủ nhiệm đã xác nhận (None nếu không có tập con khớp dấu).

    THÊM 15/11/2026 (chạy G2 cho BTM): chủ nhiệm xác nhận {G0, G1} là cùng một kết cục (dấu ea600fdb…); G2 sinh ra
    TRDS mục 19 chép NGUYÊN VĂN G1 ⇒ dấu cả tập đổi ⇒ xác nhận bị coi là hết hiệu lực dù TẬP MÔ TẢ không đổi. Hợp lệ khi
    có tập con ≥ 2 nguồn mang đúng dấu đã xác nhận và mọi nguồn còn lại trùng nguyên văn (NFC, gộp khoảng trắng) một
    mô tả trong tập con. Diễn đạt mới (khác dù một chữ) ⇒ None ⇒ vẫn phải xác nhận lại như cũ.
    """
    from itertools import combinations

    for k in range(len(nguon_kc) - 1, 1, -1):
        for tap in combinations(nguon_kc, k):
            if dau_van_tay_ket_cuc(list(tap)) != dau_xn:
                continue
            da_xn = {_gia_tri_chuan(n) for n in tap}
            them = [n for n in nguon_kc if n not in tap]
            if all(_gia_tri_chuan(n) in da_xn for n in them):
                return [n["cong"] for n in them]
    return None


NOI_KET_CUC_SAP = "SAP §2 «Kết cục chính»"


def _xac_nhan_ket_cuc(meta: Dict[str, Any], dau: str,
                      nguon_kc: Optional[List[Dict[str, Any]]] = None) -> Tuple[bool, str]:
    """(hợp lệ?, lý do) của `gate_params.G10.xac_nhan_ket_cuc_chinh` cho tập mô tả có dấu `dau`."""
    xn = _gp(meta, "G10").get("xac_nhan_ket_cuc_chinh")
    if not isinstance(xn, dict):
        return False, "chưa có xác nhận của chủ nhiệm"
    gt = str(xn.get("giai_trinh") or "").strip()
    if not _co_that(gt) or len(gt) < 15:
        return False, "xác nhận thiếu `giai_trinh` có nội dung"
    if not _iso_khong_tuong_lai(xn.get("reviewed_at")):
        return False, "xác nhận thiếu `reviewed_at` ISO hợp lệ (không ở tương lai)"
    dau_xn = str(xn.get("dau_van_tay") or "").strip().lower()
    if dau_xn != dau:
        sao = ban_sao_nguyen_van_cua_tap_da_xac_nhan(nguon_kc or [], dau_xn)
        if sao is None:
            return False, f"xác nhận gắn với tập mô tả KHÁC (dấu hiện tại {dau}) — mô tả đã đổi sau khi xác nhận"
        return True, f"[{', '.join(sao)} chép nguyên văn mô tả đã xác nhận] {gt}"
    return True, gt


# ── SỬA ĐỔI kết cục chính có kiểm chứng (06/10/2026 — bác sĩ yêu cầu giải quyết G10-07 «triệt để») ──────────────────
# Trước đây lệch kết cục chính chỉ có MỘT lối ra: chủ nhiệm xác nhận «cùng một kết cục, khác diễn đạt». Đổi kết cục THẬT
# (có lý do chính đáng) thì không có đường đi — hoặc nói dối «cùng kết cục», hoặc kẹt REVIEW mãi. Đổi kết cục chỉ chính
# đáng khi đủ: sửa đổi đề cương có MÃ + LÝ DO, Hội đồng đạo đức chấp thuận, bản đăng ký được cập nhật, bản thảo BÁO CÁO
# thay đổi — CONSORT 2025 mục 10 «Important changes to the trial after it commenced including any outcomes or analyses
# that were not prespecified, with reason» (PMID 40228477) · SPIRIT 2025 mục 31 (kế hoạch truyền đạt sửa đổi đề cương
# quan trọng; PMID 40294593) — và sửa TRƯỚC khi khoá dữ liệu (đã thấy dữ liệu ⇒ kết cục mới là HẬU KIỂM, không được
# trình bày như kết cục tiền định). Hồ sơ cổng cũ KHÔNG sửa ngược: G0/G1 và bản nháp đăng ký G2 được giữ kết cục cũ; kế
# hoạch HIỆN HÀNH — SAP §2 (G4) và khai báo bản thảo (G8) — phải là kết cục MỚI nhất của chuỗi sửa đổi.
TRUONG_SUA_DOI_KET_CUC = ("ket_cuc_cu", "ket_cuc_moi", "ly_do", "ma_sua_doi", "ngay_sua_doi", "irb_chap_thuan",
                          "dang_ky_cap_nhat", "ngay_cap_nhat_dang_ky", "reviewed_by_role", "reviewed_at")
_CONG_KE_HOACH_HIEN_HANH = frozenset({"G4", "G8"})
_LY_DO_SUA_DOI_TOI_THIEU = 30
_TU_THAY_DOI = re.compile(r"thay\s*đổi|sửa\s*đổi|điều\s*chỉnh|chang(?:e|ed|es)|amend|modif", re.IGNORECASE)


def _ngay(v: Any) -> Optional[date]:
    """Ngày từ chuỗi ISO «YYYY-MM-DD[...]»; None nếu không phải."""
    text = str(v or "").strip()
    if not re.match(r"^\d{4}-\d{2}-\d{2}", text):
        return None
    try:
        return datetime.fromisoformat(text.replace("Z", "+00:00")).date()
    except ValueError:
        return None


def ngay_khoa_du_lieu(out_dir: Path, meta: Dict[str, Any]) -> Optional[date]:
    """Ngày khoá dữ liệu SỚM NHẤT đã ghi (study_meta.data_lock_date · manifest khoá dữ liệu `lock_date`); None nếu
    chưa khoá."""
    rdl = meta.get("real_data_lock") if isinstance(meta.get("real_data_lock"), dict) else {}
    man = _doc_json(Path(out_dir) / (rdl.get("manifest") or "DATA_LOCK_manifest.json"))
    ung = [d for d in (_ngay(meta.get("data_lock_date")), _ngay(man.get("lock_date"))) if d]
    return min(ung) if ung else None


def danh_sach_sua_doi_ket_cuc(meta: Dict[str, Any]) -> Optional[List[Any]]:
    """Khối `gate_params.G10.sua_doi_ket_cuc_chinh` dạng danh sách (một lần sửa đổi ghi dạng dict cũng nhận); None
    nếu vắng."""
    ds = _gp(meta, "G10").get("sua_doi_ket_cuc_chinh")
    if ds is None:
        return None
    return [ds] if isinstance(ds, dict) else (ds if isinstance(ds, list) else [ds])


def _ban_thao_bao_cao_thay_doi(ban_thao: str, ket_cuc_cu: Any) -> bool:
    """Bản thảo có MỘT dòng vừa nói «thay đổi/sửa đổi/changed…» vừa nêu kết cục cũ (≥ nửa số từ) — CONSORT 2025
    mục 10."""
    return any(_TU_THAY_DOI.search(d) and _bao_ham(ket_cuc_cu, d) >= 0.5 for d in ban_thao.splitlines())


def kiem_sua_doi_ket_cuc(meta: Dict[str, Any], out_dir: Path, study: str, nguon_kc: List[Dict[str, Any]],
                         dau: str) -> Tuple[Optional[str], str]:
    """(mức, ghi chú) của chuỗi sửa đổi kết cục chính khai ở G10; (None, "") nếu không khai. CHỈ ĐỌC.

    Hợp lệ ⇒ CẦN XEM (vẫn hiện ra để Hội đồng/tạp chí thấy, không chặn). Thiếu trường / chuỗi đứt / kế hoạch hiện hành
    còn kết cục cũ / sửa SAU khi khoá dữ liệu / bản thảo không báo cáo / dấu vân tay cũ ⇒ LỆCH MỀM kèm lý do."""
    ds = danh_sach_sua_doi_ket_cuc(meta)
    if ds is None:
        return None, ""
    if not ds or not all(isinstance(x, dict) for x in ds):
        return MUC_LECH_MEM, "khối sua_doi_ket_cuc_chinh không đúng dạng (danh sách các lần sửa đổi, mỗi lần một dict)"
    loi: List[str] = []
    ngay_truoc: Optional[date] = None
    for i, sd in enumerate(ds, 1):
        thieu = [k for k in TRUONG_SUA_DOI_KET_CUC if not _co_that(sd.get(k))]
        if thieu:
            loi.append(f"lần {i} thiếu {', '.join(thieu)}")
            continue
        if len(str(sd["ly_do"]).strip()) < _LY_DO_SUA_DOI_TOI_THIEU:
            loi.append(f"lần {i}: lý do quá ngắn — CONSORT 2025 mục 10 đòi nêu lý do")
        if str(sd["reviewed_by_role"]).strip().upper() != "PI":
            loi.append(f"lần {i}: reviewed_by_role phải là PI (chủ nhiệm chịu trách nhiệm sửa đổi)")
        if not _iso_khong_tuong_lai(sd["reviewed_at"]):
            loi.append(f"lần {i}: reviewed_at không phải ISO hợp lệ hoặc ở tương lai")
        ngay_sd, ngay_dk = _ngay(sd["ngay_sua_doi"]), _ngay(sd["ngay_cap_nhat_dang_ky"])
        if ngay_sd is None or ngay_sd > date.today():
            loi.append(f"lần {i}: ngay_sua_doi không phải ngày ISO hợp lệ hoặc ở tương lai")
        if ngay_dk is None or ngay_dk > date.today():
            loi.append(f"lần {i}: ngay_cap_nhat_dang_ky không phải ngày ISO hợp lệ hoặc ở tương lai")
        if ngay_sd and ngay_truoc and ngay_sd < ngay_truoc:
            loi.append(f"lần {i}: ngày sửa đổi sớm hơn lần trước — chuỗi phải theo thời gian")
        ngay_truoc = ngay_sd or ngay_truoc
        if cung_ket_cuc(sd["ket_cuc_cu"], sd["ket_cuc_moi"]):
            loi.append(f"lần {i}: kết cục cũ và mới là MỘT kết cục — khác diễn đạt thì dùng xac_nhan_ket_cuc_chinh")
        if i > 1 and _co_that(ds[i - 2].get("ket_cuc_moi")) and not cung_ket_cuc(ds[i - 2]["ket_cuc_moi"],
                                                                                  sd["ket_cuc_cu"]):
            loi.append(f"lần {i}: ket_cuc_cu không nối tiếp ket_cuc_moi của lần {i - 1}")
    if str(ds[-1].get("dau_van_tay") or "").strip().lower() != dau:
        loi.append(f"lần sửa đổi cuối chưa gắn dấu vân tay hiện tại {dau} — mô tả kết cục đã đổi sau khi khai")
    if loi:
        return MUC_LECH_MEM, "khối sửa đổi kết cục chính CHƯA hợp lệ: " + "; ".join(loi)

    phien_ban = [ds[0]["ket_cuc_cu"], *[sd["ket_cuc_moi"] for sd in ds]]
    moi_nhat = phien_ban[-1]
    ngoai_chuoi = [n for n in nguon_kc if not any(cung_ket_cuc(n["gia_tri"], v) for v in phien_ban)]
    if ngoai_chuoi:
        return MUC_LECH_MEM, ("nơi ghi kết cục KHÔNG thuộc chuỗi sửa đổi: "
                              + ", ".join(f"{n['cong']} ({n['noi']})" for n in ngoai_chuoi))
    cu_hien_hanh = [n for n in nguon_kc if n["cong"] in _CONG_KE_HOACH_HIEN_HANH
                    and not cung_ket_cuc(n["gia_tri"], moi_nhat)]
    if cu_hien_hanh:
        return MUC_LECH_MEM, ("kế hoạch HIỆN HÀNH vẫn ghi kết cục cũ ("
                              + ", ".join(f"{n['cong']} {n['noi']}" for n in cu_hien_hanh)
                              + f") — sửa đổi phải đưa «{str(moi_nhat)[:60]}» vào SAP (SAP AMENDMENT) và khai báo "
                              "bản thảo")
    khoa = ngay_khoa_du_lieu(out_dir, meta)
    sau_khoa = [i for i, sd in enumerate(ds, 1) if khoa and _ngay(sd["ngay_sua_doi"]) >= khoa]
    if sau_khoa:
        return MUC_LECH_MEM, (f"sửa đổi lần {sau_khoa} vào/sau ngày khoá dữ liệu {khoa.isoformat()} — kết cục mới là "
                              "HẬU KIỂM: giữ kết cục tiền định làm kết cục chính, báo cáo kết cục mới như phân tích "
                              "không tiền định (CONSORT 2025 mục 10)")
    ban_thao = _doc_text(Path(out_dir) / f"G7_A8_MANUSCRIPT_{study}.md")
    if any(n["cong"] == "G8" for n in nguon_kc) or ban_thao.strip():
        thieu_cb = [i for i, sd in enumerate(ds, 1) if not _co_that(sd.get("cong_bo_trong_ban_thao"))]
        if thieu_cb:
            return MUC_LECH_MEM, (f"đã tới bản thảo nhưng lần {thieu_cb} thiếu cong_bo_trong_ban_thao (vị trí báo cáo "
                                  "thay đổi trong bài — CONSORT 2025 mục 10)")
        if ban_thao.strip():
            chua_bao = [i for i, sd in enumerate(ds, 1) if not _ban_thao_bao_cao_thay_doi(ban_thao, sd["ket_cuc_cu"])]
            if chua_bao:
                return MUC_LECH_MEM, (f"bản thảo G7 không có câu nào báo cáo thay đổi kết cục ở lần {chua_bao} (cần "
                                      "một câu nêu kết cục cũ kèm «thay đổi/sửa đổi» — CONSORT 2025 mục 10)")
    tom = "; ".join(f"«{str(sd['ket_cuc_cu'])[:50]}» → «{str(sd['ket_cuc_moi'])[:50]}» ({sd['ma_sua_doi']}, "
                    f"{sd['ngay_sua_doi']}; HĐĐĐ: {str(sd['irb_chap_thuan'])[:40]}; đăng ký: "
                    f"{str(sd['dang_ky_cap_nhat'])[:40]})" for sd in ds)
    return MUC_CAN_XEM, (f"kết cục chính ĐÃ SỬA ĐỔI có kiểm chứng: {tom} — báo cáo thay đổi kèm lý do (CONSORT 2025 "
                         "mục 10 · SPIRIT 2025 mục 31)")


def doi_chieu(out_dir: Path, study: Optional[str] = None) -> Dict[str, Any]:
    """Đối chiếu các thông số then chốt xuyên cổng của MỘT đề tài. CHỈ ĐỌC."""
    out_dir = Path(out_dir)
    study = study or out_dir.name
    meta = _doc_json(out_dir / "study_meta.json")
    cp = {g: _doc_json(out_dir / f"{g}_checkpoint.json") for g in (f"G{i}" for i in range(11))}
    trds = _trds(out_dir, study)
    sap_text, sap12, loi_hop_dong = _sap(out_dir, study)  # sap_text: NỘI DUNG hợp đồng SAP (không phải chữ SAP)
    ket: List[Dict[str, Any]] = []
    if loi_hop_dong:
        # 24/11/2026: SAP có mà hợp đồng máy đọc không dùng được ⇒ LỆCH CỨNG (sửa ở G4: `hop_dong_sap.py ghi`).
        # 22/12/2026: các trục còn lại vẫn so với SAP hiện tại (hợp đồng tạm) — không bị dòng này che.
        ket.append(_ket("hop_dong_sap", "Hợp đồng SAP máy đọc (nguồn phía SAP của mọi trục)",
                        [{"cong": "G4", "noi": HD.ten_tep(study), "gia_tri": "; ".join(loi_hop_dong[:2])}],
                        MUC_LECH_CUNG, "hợp đồng SAP máy đọc không dùng được — " + " | ".join(loi_hop_dong[:3])))

    # 1) Cỡ mẫu kế hoạch.
    g3 = cp["G3"]
    n_g3_noi, n_g3 = ("G3_checkpoint.confirmed_n", g3.get("confirmed_n"))
    if _so_nguyen(n_g3) is None:
        if _so_nguyen(g3.get("n_adjusted")) is not None:
            n_g3_noi, n_g3 = ("G3_checkpoint.n_adjusted", g3.get("n_adjusted"))
        else:
            n_g3_noi, n_g3 = ("G3_checkpoint.n_total", g3.get("n_total"))
    nguon_n = [
        {"cong": "G3", "noi": n_g3_noi, "gia_tri": n_g3},
        {"cong": "G3", "noi": "study_meta.gate_params.G3.confirmed_n", "gia_tri": _gp(meta, "G3").get("confirmed_n")},
        {"cong": "G2", "noi": "đăng ký TRDS mục 17 (Target Sample Size)", "gia_tri": trds.get("17")},
        {"cong": "G4", "noi": "G4_checkpoint.n_from_g3", "gia_tri": cp["G4"].get("n_from_g3")},
        {"cong": "G4", "noi": "SAP §12 «Cỡ mẫu: N = …»", "gia_tri": sap12.get("n")},
    ]
    ket.append(_so_bang_nhau("co_mau", "Cỡ mẫu kế hoạch (N)", [n for n in nguon_n if _co_that(n["gia_tri"])],
                             _so_nguyen))

    # 2) Alpha · power.
    for ma, ten, khoa_g3, gt_sap in (("alpha", "Alpha (α)", "alpha", sap12.get("alpha")),
                                     ("power", "Power (1−β)", "power", sap12.get("power_pct"))):
        nguon = [{"cong": "G3", "noi": f"G3_checkpoint.{khoa_g3}", "gia_tri": g3.get(khoa_g3)},
                 {"cong": "G4", "noi": f"SAP §12 {ten}", "gia_tri": gt_sap}]
        ket.append(_so_bang_nhau(ma, ten, [n for n in nguon if _co_that(n["gia_tri"])], _ty_le))

    # 3) Thiết kế.
    try:
        import skill_standards as SK  # noqa: PLC0415
        canon = SK.canonical_design_code
    except Exception:  # noqa: BLE001
        def canon(x):  # type: ignore[no-redef]
            return str(x).strip().lower() if x else None
    g1_design = cp["G1"].get("design")
    nguon_tk = [{"cong": "—", "noi": "study_meta.design_code", "gia_tri": meta.get("design_code")},
                {"cong": "G1", "noi": "study_meta.gate_params.G1.design", "gia_tri": _gp(meta, "G1").get("design")},
                {"cong": "G1", "noi": "G1_checkpoint.design.internal_code",
                 "gia_tri": g1_design.get("internal_code") if isinstance(g1_design, dict) else None}]
    for g in ("G2", "G3", "G4", "G5", "G6", "G7", "G8", "G9", "G10"):
        nguon_tk.append({"cong": g, "noi": f"{g}_checkpoint.design_code", "gia_tri": cp[g].get("design_code")})
    nguon_tk = [n for n in nguon_tk if isinstance(n["gia_tri"], str) and _co_that(n["gia_tri"])]
    ket_tk = _so_bang_nhau("thiet_ke", "Mã thiết kế", nguon_tk, lambda v: canon(v) if _co_that(v) else None)
    # Loại nghiên cứu khai ở đăng ký (TRDS 15) phải hợp với thiết kế.
    loai = _mo_repr(trds.get("15"))
    loai = (loai.get("design") or loai.get("type") if isinstance(loai, dict) else loai) or ""
    ma_tk = {canon(n["gia_tri"]) for n in nguon_tk}
    if _co_that(loai) and len(ma_tk) == 1:
        tk = next(iter(ma_tk))
        mong, ly_do_tn = loai_dang_ky_mong_doi(tk, meta)
        thuc = _loai_dang_ky(loai)
        ket_tk["nguon"].append({"cong": "G2", "noi": "đăng ký TRDS mục 15 (Study Type)", "gia_tri": loai})
        vi_bien_the = f"; {ly_do_tn}" if ly_do_tn and tk not in THIET_KE_CAN_THIEP else ""
        if mong and thuc and mong != thuc:
            ket_tk = _ket("thiet_ke", "Mã thiết kế", ket_tk["nguon"], MUC_LECH_CUNG,
                          f"thiết kế «{tk}» nhưng đăng ký khai «{loai}» (mong đợi {mong.title()}{vi_bien_the}) — sửa "
                          "bản đăng ký G2")
        elif mong and not thuc:
            ket_tk = _ket("thiet_ke", "Mã thiết kế", ket_tk["nguon"], _muc_cao_nhat([ket_tk["muc"], MUC_CAN_XEM]),
                          f"{ket_tk['ghi_chu']}; không đọc được loại nghiên cứu ở đăng ký («{loai}») — chủ nhiệm "
                          "đọc lại")
        elif not mong and ly_do_tn:
            ket_tk = _ket("thiet_ke", "Mã thiết kế", ket_tk["nguon"], _muc_cao_nhat([ket_tk["muc"], MUC_CAN_XEM]),
                          f"{ket_tk['ghi_chu']}; đăng ký khai «{loai}» nhưng chưa đối chiếu được — {ly_do_tn}")
        elif tk in THIET_KE_DANG_KY_MO_HO and thuc == "interventional":
            ket_tk = _ket("thiet_ke", "Mã thiết kế", ket_tk["nguon"], _muc_cao_nhat([ket_tk["muc"], MUC_CAN_XEM]),
                          f"{ket_tk['ghi_chu']}; nghiên cứu chẩn đoán khai «Interventional» ở đăng ký — đúng "
                          "khi có can thiệp theo đề cương (vd test quyết định xử trí), chủ nhiệm xác nhận")
        # run_pipeline._con_lech_trong đọc lại loại MONG ĐỢI này (không tự suy lại theo mã chuỗi — 08/12/2026).
        ket_tk["mong_dang_ky"] = mong
    ket.append(ket_tk)

    # 4) Kết cục chính.
    nguon_kc = [{"cong": "G0", "noi": "study_meta.gate_params.G0.primary_outcome",
                 "gia_tri": _ten_ket_cuc(_gp(meta, "G0").get("primary_outcome"))},
                {"cong": "G1", "noi": "study_meta.gate_params.G1.primary_outcome",
                 "gia_tri": _ten_ket_cuc(_gp(meta, "G1").get("primary_outcome"))},
                {"cong": "G2", "noi": "đăng ký TRDS mục 19 (Primary Outcome)", "gia_tri": _ten_ket_cuc(trds.get("19"))},
                {"cong": "G4", "noi": NOI_KET_CUC_SAP, "gia_tri": _ten_ket_cuc_sap(sap_text)},
                {"cong": "G8", "noi": "study_meta.gate_params.G8.primary_outcome",
                 "gia_tri": _ten_ket_cuc(_gp(meta, "G8").get("primary_outcome"))}]
    nguon_kc = [n for n in nguon_kc if _co_that(n["gia_tri"])]
    if len(nguon_kc) < 2:
        ket.append(_ket("ket_cuc_chinh", "Kết cục chính", nguon_kc, MUC_CHUA_DU, "chỉ có ≤ 1 nơi ghi — chưa đủ để so"))
    else:
        goc = nguon_kc[0]
        lech = [n for n in nguon_kc[1:] if not cung_ket_cuc(goc["gia_tri"], n["gia_tri"])]
        dau = dau_van_tay_ket_cuc(nguon_kc)
        muc_sd, ghi_sd = kiem_sua_doi_ket_cuc(meta, out_dir, study, nguon_kc, dau)
        if muc_sd == MUC_CAN_XEM:
            # Sửa đổi THẬT có kiểm chứng (06/10/2026, G10-07) — hiện ra cả khi mọi nơi đã thống nhất về kết cục mới.
            ket.append(_ket("ket_cuc_chinh", "Kết cục chính", nguon_kc, MUC_CAN_XEM, ghi_sd))
        elif lech:
            ok, ly_do = _xac_nhan_ket_cuc(meta, dau, nguon_kc)
            # 03/12/2026 (BTM: hợp đồng SAP cũ làm tập mô tả thiếu một nơi ⇒ báo nhầm đổi kết cục): từ 22/12/2026 phía
            # SAP của MỌI trục đọc SAP hiện tại (`_sap`), nên tập mô tả luôn đủ nơi — không cần đường vá riêng ở đây.
            ghi_sap = (" — phía SAP đọc từ SAP HIỆN TẠI (hợp đồng SAP cũ hơn SAP, chờ lập lại)" if loi_hop_dong
                       and any(n.get("cong") == "G4" for n in nguon_kc) else "")
            noi_lech = ", ".join(n["cong"] + " (" + n["noi"] + ")" for n in nguon_kc[1:]
                                 if not cung_ket_cuc(goc["gia_tri"], n["gia_tri"]))
            if ok:
                # 18/11/2026 (bác sĩ đồng ý): khác CÁCH DIỄN ĐẠT mà chủ nhiệm đã xác nhận cùng một kết cục, gắn đúng
                # dấu vân tay của tập mô tả hiện tại ⇒ trục ĐÓNG (khớp) nhưng vẫn in lời xác nhận cho người đọc. Trước
                # đây để «cần xem» vĩnh viễn ⇒ đề tài không bao giờ tự báo được «đồng bộ hoàn toàn» dù không còn việc
                # gì để làm. Diễn đạt đổi ⇒ dấu đổi ⇒ xác nhận hết hiệu lực ⇒ quay về lệch mềm (nhánh dưới).
                ket.append(_ket("ket_cuc_chinh", "Kết cục chính", nguon_kc, MUC_KHOP,
                                f"{noi_lech} diễn đạt khác «{goc['cong']}» — chủ nhiệm ĐÃ xác nhận là cùng một kết cục "
                                f"(dấu {dau}): «{ly_do[:120]}»{ghi_sap}"))
            else:
                k_kc = _ket("ket_cuc_chinh", "Kết cục chính", nguon_kc, MUC_LECH_MEM,
                            f"{noi_lech} khác «{goc['cong']}» — đổi kết cục chính phải có chủ nhiệm giải trình "
                            "công khai (outcome switching); thống nhất về MỘT kết cục; nếu chỉ khác cách diễn đạt "
                            f"thì ghi gate_params.G10.xac_nhan_ket_cuc_chinh với dau_van_tay={dau} ({ly_do}); nếu "
                            "ĐÃ ĐỔI kết cục thật (sửa đổi đề cương có lý do, Hội đồng đạo đức chấp thuận, đăng ký "
                            "cập nhật) thì khai gate_params.G10.sua_doi_ket_cuc_chinh với dau_van_tay="
                            f"{dau}" + (f" — {ghi_sd}" if ghi_sd else ""))
                # 03/12/2026: lối ra DUY NHẤT của lệch này là lời của chủ nhiệm (xác nhận «cùng kết cục» hoặc khai sửa
                # đổi đề cương) — máy không có đường sửa. Khai vai cho nơi tiêu thụ đọc qua JSON (governor xếp 👤 [PI],
                # không xếp «việc hệ» — việc hệ máy không làm được thì nằm mãi trên hòm việc như việc của máy).
                k_kc["vai_giai_quyet"] = "PI"
                ket.append(k_kc)
        else:
            ket.append(_ket("ket_cuc_chinh", "Kết cục chính", nguon_kc, MUC_KHOP if muc_sd is None else MUC_CAN_XEM,
                            f"{len(nguon_kc)} nơi cùng chỉ một kết cục" + (f" — {ghi_sd}" if ghi_sd else "")))

    # 4b) Thời điểm đo kết cục chính (PICO-T) — 15/11/2026.
    ket.append(truc_thoi_diem_ket_cuc(meta, trds, sap_text, thiet_ke=next(iter(ma_tk)) if len(ma_tk) == 1 else None))

    # 5) Quần thể (chỉ báo — văn bản tiêu chí dài ngắn khác nhau tự nhiên).
    tc = _mo_repr(trds.get("14"))
    # 15/11/2026 (chạy G2 cho BTM): WHO TRDS mục 14 là «Key Inclusion AND Exclusion Criteria» — trước đây chỉ đọc phần
    # chọn vào ⇒ quần thể G0 có câu «loại trừ: …» báo nhầm «G2 thiếu: lọc, máu, ghép, thai…» dù bản đăng ký đã có đủ.
    tc_txt = ("; ".join(x for x in (_van_ban(tc.get("population")), _van_ban(tc.get("inclusion")),
                                    _van_ban(tc.get("exclusion"))) if x)
              if isinstance(tc, dict) else _van_ban(tc))
    nguon_qt = [n for n in (
        {"cong": "G0", "noi": "study_meta.gate_params.G0.population",
         "gia_tri": _van_ban(_gp(meta, "G0").get("population"))},
        # 15/11/2026: phía G1 gồm cả tiêu chí chọn vào — G1 hay chuyển ngưỡng («≥18 tuổi») từ câu quần thể sang danh
        # sách tiêu chí; so riêng câu quần thể sẽ báo nhầm «mất ngưỡng» (phép so hai chiều).
        {"cong": "G1", "noi": "study_meta.gate_params.G1.population + inclusion_criteria + exclusion_criteria",
         "gia_tri": " ".join(x for x in (_van_ban(_gp(meta, "G1").get("population")),
                                         _van_ban(_gp(meta, "G1").get("inclusion_criteria")),
                                         _van_ban(_gp(meta, "G1").get("exclusion_criteria"))) if x)},
        {"cong": "G2", "noi": "đăng ký TRDS mục 14 (quần thể + tiêu chí chọn + loại)", "gia_tri": tc_txt},
    ) if _co_that(n["gia_tri"])]
    if len(nguon_qt) < 2:
        ket.append(_ket("quan_the", "Quần thể nghiên cứu", nguon_qt, MUC_CHUA_DU, "chỉ có ≤ 1 nơi ghi — chưa đủ để so"))
    else:
        ket.append(_so_quan_the_hai_chieu(nguon_qt))

    # 6) Cỡ mẫu tính cho kết cục nào (chỉ báo).
    powered = _van_ban(_gp(meta, "G3").get("powered_for_outcome"))
    chinh = next((n["gia_tri"] for n in nguon_kc if n["cong"] == "G1"), nguon_kc[0]["gia_tri"] if nguon_kc else "")
    phu = _mo_repr(_gp(meta, "G1").get("secondary_outcomes")) or _mo_repr(trds.get("20")) or []
    phu = [_van_ban(x) for x in (phu if isinstance(phu, list) else [phu]) if _co_that(x)]
    if _co_that(powered) and chinh and phu:
        d_chinh = _bao_ham(chinh, powered)
        d_phu, ket_phu = max((_bao_ham(p, powered), p) for p in phu)
        nguon_pw = [{"cong": "G3", "noi": "study_meta.gate_params.G3.powered_for_outcome", "gia_tri": powered}]
        if d_phu >= 0.4 and d_phu > d_chinh + 0.15:
            ket.append(_ket("co_mau_cho_ket_cuc", "Cỡ mẫu được tính cho kết cục nào",
                            nguon_pw + [{"cong": "G1", "noi": "kết cục chính (G1)", "gia_tri": chinh},
                                        {"cong": "G1", "noi": "kết cục thứ cấp gần nhất (G1)", "gia_tri": ket_phu}],
                            MUC_CAN_XEM,
                            f"cỡ mẫu có vẻ tính cho một kết cục G1 xếp là THỨ CẤP (độ bao hàm {d_phu:.2f} so với kết "
                            f"cục chính {d_chinh:.2f}) — chủ nhiệm xác nhận estimand/mục tiêu mà N phục vụ và cách xếp "
                            "kết cục"))
        else:
            ket.append(_ket("co_mau_cho_ket_cuc", "Cỡ mẫu được tính cho kết cục nào", nguon_pw, MUC_KHOP,
                            "kết cục mà N phục vụ khớp kết cục chính hơn các kết cục thứ cấp"))

    # 7) Loại giả thuyết (ưu thế / không kém hơn / tương đương / mô tả theo độ chính xác) — THÊM 06/10/2026 (G0-06):
    # G0 chốt loại kiểm định, G3 tính N theo nó, SAP §12 ký nó (SAP chỉ in dòng này cho không-kém-hơn/tương đương). Lệch
    # (vd G0 «không kém hơn» mà G3 tính N ưu thế) là N và phép kiểm sai cho câu hỏi đã chốt ⇒ LỆCH CỨNG. G3 chỉ là
    # nguồn khi N THẬT SỰ tính theo giả thuyết (khung §12 «power»); tính theo độ chính xác ⇒ «mô tả»; định tính /
    # tổng quan / mô hình dự báo (N theo phương pháp riêng) ⇒ hypothesis_type chỉ là mặc định của bộ tính, KHÔNG đem so.
    try:
        import skill_standards as SK2  # noqa: PLC0415
        chuan_gt = SK2.chuan_hoa_hypothesis_type
    except Exception:  # noqa: BLE001
        def chuan_gt(x):  # type: ignore[no-redef]
            return str(x).strip().lower() if x else None
    try:
        import g4_quality_gate as G4Q2  # noqa: PLC0415
        loai12 = G4Q2.loai_muc_12(next(iter(ma_tk)) if len(ma_tk) == 1 else g3.get("design_code"), g3)
    except Exception:  # noqa: BLE001 — thiếu bộ đọc ⇒ không đem G3 ra so (vẫn so G0 ↔ SAP)
        loai12 = None
    g3_gt = {"chinh_xac": "descriptive_precision", "power": g3.get("hypothesis_type")}.get(loai12)
    # 25/10/2026: thông số KHÔNG ÁP DỤNG cho cách N được quyết định (g4_quality_gate.loai_muc_12) thì SAP §12 không in
    # dòng của nó, G3 chỉ lưu mặc định của bộ tính ⇒ «⚪ chưa đủ để so» vĩnh viễn (C1a cắt ngang theo độ chính xác:
    # kiem_chi_tiet ⚪ «Power» không bao giờ hết). Bỏ trục đó khi nó «chưa đủ để so» — cùng cách trục «sai số d» chỉ
    # có ở thiết kế độ chính xác. Hai nơi ghi mà LỆCH nhau thì vẫn báo (cố ý bi quan).
    khong_ap_dung = _KHONG_AP_DUNG_THEO_MUC_12.get(loai12, frozenset())
    nguon_gt = [
        {"cong": "G0", "noi": "study_meta.gate_params.G0.test_type", "gia_tri": _gp(meta, "G0").get("test_type")},
        {"cong": "G3", "noi": "G3_checkpoint.hypothesis_type" + (" (N theo độ chính xác ⇒ mô tả)"
                                                                  if loai12 == "chinh_xac" else ""),
         "gia_tri": g3_gt},
        {"cong": "G4", "noi": "SAP §12 «Loại giả thuyết»", "gia_tri": sap12.get("hypothesis_type")},
    ]
    nguon_gt = [n for n in nguon_gt if isinstance(n["gia_tri"], str) and chuan_gt(n["gia_tri"])]
    if nguon_gt:
        ket.append(_so_bang_nhau("loai_gia_thuyet", "Loại giả thuyết", nguon_gt,
                                 lambda v: chuan_gt(v) if isinstance(v, str) else None))
    ket = [k for k in ket if not (k["ma"] in khong_ap_dung and k["muc"] == MUC_CHUA_DU)]

    # 8) Sai số cho phép d của thiết kế tính theo độ chính xác — THÊM 06/10/2026 (G4 → G10): N do d quyết định; G3 tính
    # và SAP §12 ký phải cùng một d.
    if loai12 == "chinh_xac" or sap12.get("precision") is not None:
        nguon_d = [{"cong": "G3", "noi": "G3_checkpoint.precision", "gia_tri": g3.get("precision")},
                   {"cong": "G3", "noi": "study_meta.gate_params.G3.precision",
                    "gia_tri": _gp(meta, "G3").get("precision")},
                   {"cong": "G4", "noi": "SAP §12 «Sai số tuyệt đối cho phép (d)»", "gia_tri": sap12.get("precision")}]
        ket.append(_so_bang_nhau("sai_so_d", "Sai số cho phép d", [n for n in nguon_d if _co_that(n["gia_tri"])],
                                 _ty_le))

    ket += truc_chuoi(out_dir, study, meta, sap_text)  # 15/11/2026: chuỗi đầy đủ vấn đề → … → đề cương
    for k in ket:
        # 03/12/2026: cổng chịu trách nhiệm của trục (TRUC_THEO_CONG) đi kèm trong JSON — governor đọc qua tiến trình
        # con (không import) để biết nguồn còn thiếu thuộc khâu nào (khâu chưa được làm tiếp ⇒ «chưa tới lượt»).
        k.setdefault("cong_trach_nhiem", list(TRUC_THEO_CONG.get(k["ma"], ())))
    tong = {m: sum(1 for k in ket if k["muc"] == m) for m in _THU_TU_MUC}
    thiet_ke = next(iter(ma_tk)) if len(ma_tk) == 1 else None
    return {"study": study, "thiet_ke": thiet_ke, "thong_so": ket, "tong": tong,
            "muc_cao_nhat": _muc_cao_nhat(k["muc"] for k in ket)}


# ─────────────── CHUỖI ĐẦY ĐỦ (15/11/2026) ───────────────
# Bác sĩ 15/11/2026: «Phải đạt sự đồng bộ giữa các cổng, từ vấn đề nghiên cứu, câu hỏi, tổng quan, mục tiêu, thiết kế,
# cỡ mẫu, chọn mẫu, biến, công cụ nghiên cứu và đề cương» — «đã có kiểm tra chéo, điều phối nhưng đã không thực hiện
# được và được báo cáo hoàn thiện». 8 trục cũ không đo biến ↔ công cụ ↔ đề cương, mục tiêu ↔ SAP, chọn mẫu chùm ↔ cỡ
# mẫu; hội đồng chấm RQ4 trên tập PMID vì không có báo cáo nào khác để chấm. Các trục dưới đây lấp đúng chỗ đó.
# Nguyên tắc mức: lệch làm SAI NHẬP LIỆU hoặc làm thiết kế không chạy được ⇒ LỆCH CỨNG; cần chủ nhiệm quyết ⇒ LỆCH MỀM;
# truy nguyên/văn phong ⇒ CẦN XEM; thiếu nguồn để so ⇒ CHƯA ĐỦ ĐỂ SO (không bao giờ là «khớp»).
TRUC_CHUOI = ("bien_de_cuong", "cong_cu_tu_dien", "muc_tieu_phan_tich", "chon_mau_co_mau", "dac_ta_cho_bo_bien",
              "tong_quan_khoang_trong", "co_mau_tinh_lai", "ky_thuat_chon_mau", "tai_lieu_nop_co_mau", "ten_de_tai",
              "cau_hoi_gia_thuyet", "trich_dan_tong_quan", "ma_tran_muc_tieu", "chuan_bao_cao", "mo_ta_thiet_ke",
              "kiem_soat_sai_lech", "quy_trinh_du_lieu", "cong_cu_do_luong", "de_cuong_nop",
              "dac_ta_phan_tich", "muc_tieu_ho_so_g2", "phan_bo_ngau_nhien", "dieu_da_trinh_hoi_dong")
# Trục nào là trách nhiệm của cổng nào (hoi_dong_cong.trach_nhiem dùng — «hoàn thiện» của cổng phải qua trục của nó).
TRUC_THEO_CONG = {
    "co_mau": ("G3", "G4", "G10"), "alpha": ("G3", "G4", "G10"), "power": ("G3", "G4", "G10"),
    "sai_so_d": ("G3", "G4", "G10"), "loai_gia_thuyet": ("G0", "G3", "G4", "G10"),
    "thiet_ke": ("G1", "G2", "G3", "G4", "G10"),
    "ket_cuc_chinh": ("G0", "G1", "G4", "G8", "G10"), "quan_the": ("G0", "G1", "G2", "G10"),
    "thoi_diem_ket_cuc": ("G0", "G1", "G2", "G4", "G10"),
    "co_mau_cho_ket_cuc": ("G3", "G4", "G10"),
    "bien_de_cuong": ("G3", "G5", "G10"), "cong_cu_tu_dien": ("G3", "G5", "G10"),
    "muc_tieu_phan_tich": ("G1", "G4", "G10"), "chon_mau_co_mau": ("G1", "G3", "G4", "G10"),
    "dac_ta_cho_bo_bien": ("G4", "G6"), "tong_quan_khoang_trong": ("G0", "G1", "G10"),
    "co_mau_tinh_lai": ("G3", "G4", "G10"), "ky_thuat_chon_mau": ("G1", "G3", "G4", "G10"),
    "tai_lieu_nop_co_mau": ("G10",), "ten_de_tai": ("G0", "G2", "G10"), "cau_hoi_gia_thuyet": ("G0", "G1", "G10"),
    "trich_dan_tong_quan": ("G0", "G1", "G10"),
    "ma_tran_muc_tieu": ("G1", "G3", "G4", "G10"),
    "chuan_bao_cao": ("G1", "G2", "G4", "G10"), "mo_ta_thiet_ke": ("G1", "G2", "G4", "G10"),
    "kiem_soat_sai_lech": ("G1", "G4", "G10"),
    "quy_trinh_du_lieu": ("G1", "G2", "G5", "G10"), "cong_cu_do_luong": ("G1", "G3", "G10"),
    "de_cuong_nop": ("G2", "G4", "G10"), "dac_ta_phan_tich": ("G4", "G6", "G10"),
    "muc_tieu_ho_so_g2": ("G1", "G2", "G10"),
    "phan_bo_ngau_nhien": ("G1", "G6", "G10"),
    "dieu_da_trinh_hoi_dong": ("G2", "G4", "G10"),
}


def _tu_dien(out_dir: Path, study: str) -> Dict[str, Dict[str, str]]:
    import csv  # noqa: PLC0415

    for p in (out_dir / f"G5_REDCap_dictionary_{study}.csv", out_dir / "_bo-bien-rieng.csv"):
        if p.is_file():
            try:
                with open(p, encoding="utf-8-sig", newline="") as f:
                    return {(r.get("Variable / Field Name") or "").strip(): r for r in csv.DictReader(f)
                            if (r.get("Variable / Field Name") or "").strip()}
            except (OSError, ValueError):
                return {}
    return {}


def _ma_lua_chon(r: Dict[str, str]) -> List[int]:
    if (r.get("Field Type") or "").strip() in ("yesno", "truefalse"):
        return [0, 1]
    lua_chon = r.get("Choices, Calculations, OR Slider Labels") or ""
    return sorted(int(x) for x in re.findall(r"(?:^|\|)\s*(-?\d+)\s*,", lua_chon))


def _truc_bien_de_cuong(out_dir: Path, study: str) -> Dict[str, Any]:
    ten = "Biến ↔ đề cương/bộ biến đã duyệt"
    try:
        import doi_chieu_bien_de_cuong as DCB  # noqa: PLC0415

        kq = DCB.doi_chieu(out_dir, study)
    except Exception as e:  # noqa: BLE001 — thiếu bộ đối chiếu / hỏng ⇒ chưa đủ để so, không phải khớp
        return _ket("bien_de_cuong", ten, [], MUC_CHUA_DU, f"không đối chiếu được ({type(e).__name__})")
    if kq.khong_do_duoc:
        return _ket("bien_de_cuong", ten, [], MUC_CHUA_DU, kq.khong_do_duoc)
    nguon = [{"cong": "G5" if p.pham_vi == DCB.PV_NHAP else "G6", "noi": f"{p.luat} {p.bien}", "gia_tri": p.chi_tiet}
             for p in kq.phat_hien if p.muc == DCB.LECH][:12]
    nhap, pt = kq.lech(DCB.PV_NHAP), kq.lech(DCB.PV_PHAN_TICH)
    if nhap:
        return _ket("bien_de_cuong", ten, nguon, MUC_LECH_CUNG,
                    f"{len(nhap)} lệch NHẬP LIỆU (thiếu biến/sai mã/G3 ≠ G5) — mẫu nhập sẽ sai; sửa theo "
                    f"{', '.join(kq.nguon_nguoi_duyet)}")  # fmt: skip
    if pt:
        return _ket("bien_de_cuong", ten, nguon, MUC_LECH_MEM,
                    f"{len(pt)} lệch PHÂN TÍCH (biến phái sinh ngoài đề cương / calc chưa có công thức / đặc tả dùng "
                    "biến lạ) — chủ nhiệm quyết bổ sung đề cương/bộ biến; G6 tự chặn")  # fmt: skip
    return _ket("bien_de_cuong", ten, [], MUC_KHOP,
                f"{kq.so_bien_nguon} biến của {', '.join(kq.nguon_nguoi_duyet)} khớp bản máy")


def _truc_cong_cu(out_dir: Path, study: str, td: Dict[str, Dict[str, str]]) -> Dict[str, Any]:
    ten = "Công cụ thu thập ↔ từ điển nhập liệu"
    if not td:
        return _ket("cong_cu_tu_dien", ten, [], MUC_CHUA_DU, "chưa có từ điển máy")
    phieu = out_dir / f"PHIEU_THU_THAP_SO_LIEU_{study}.md"
    if phieu.is_file():
        tp = _doc_text(phieu)
        vang = [k for k in td if k != "record_id"
                and not re.search(rf"(?<![A-Za-z0-9_]){re.escape(k)}(?![A-Za-z0-9_])", tp)]
        if vang:
            return _ket("cong_cu_tu_dien", ten, [{"cong": "G3", "noi": phieu.name, "gia_tri": ", ".join(vang[:15])}],
                        MUC_LECH_CUNG, f"{len(vang)} trường của từ điển không có trên phiếu thu thập")
        return _ket("cong_cu_tu_dien", ten, [], MUC_KHOP, f"{len(td)} trường đều có trên {phieu.name}")
    dc = _doc_text(out_dir / f"DE_CUONG_NOP_HOI_DONG_{study}.md")
    a, b = dc.find("# PHỤ LỤC C"), dc.find("# PHỤ LỤC D")
    e = dc.find("# PHỤ LỤC E")
    if a < 0 or e < 0:
        return _ket("cong_cu_tu_dien", ten, [], MUC_CHUA_DU,
                    "không có phiếu thu thập (PHIEU_THU_THAP_SO_LIEU_<mã>.md) lẫn phiếu trong đề cương nộp "
                    "(Phụ lục C + bảng biến số Phụ lục E)")  # fmt: skip
    pc = dc[a:b if b > a else None]
    p1 = pc[:pc.find("PHẦN 2")] if "PHẦN 2" in pc else pc
    cau = {int(m[1]): m[2] for m in re.finditer(r"(?m)^(\d{1,2})\. (.+)$", p1)}
    thap = {k.lower(): k for k in td}
    lech, so = [], 0
    for dong in dc[e:].splitlines():
        m = re.search(r"Phiếu – câu (\d+)", dong)
        if not m:
            continue
        o = [x.strip() for x in dong.strip().strip("|").split("|")]
        k = thap.get(o[0].strip("`").lower())
        q = cau.get(int(m[1]))
        if k is None or q is None:
            ly_do = "không có trong từ điển" if k is None else "không thấy câu trên phiếu"
            lech.append(f"câu {m[1]} ({o[0]}): {ly_do}")
            continue
        if (td[k].get("Field Type") or "").strip() not in ("radio", "dropdown", "checkbox", "yesno", "truefalse"):
            continue
        so += 1
        co_so = [int(x) for x in re.findall(r"☐\s*(\d+)\b", q)]
        khong_so = q.count("☐") - len(co_so)
        ma = _ma_lua_chon(td[k])
        if set(co_so) - set(ma) or len([x for x in ma if x not in co_so]) != khong_so:
            lech.append(f"câu {m[1]} ({k}): phiếu {co_so}+{khong_so} ô không số ≠ từ điển {ma}")
    p2 = pc[pc.find("PHẦN 2"):pc.find("PHẦN 3")] if "PHẦN 2" in pc and "PHẦN 3" in pc else ""
    hdr = next((d for d in p2.splitlines() if d.startswith("|") and "KSD" in d), "")
    if hdr:
        cot = [x.strip() for x in hdr.strip().strip("|").split("|")].index("KSD")
        ksd = set()
        for dong in p2.splitlines():
            mm = re.match(r"\|\s*([A-F]\d{1,2})\b", dong)
            if mm:
                o = [x.strip() for x in dong.strip().strip("|").split("|")]
                if len(o) > cot and o[cot] not in ("", "—", "-"):
                    ksd.add(mm[1].lower())
        co7 = {k.lower() for k in td if re.fullmatch(r"[a-fA-F]\d{1,2}", k) and 7 in _ma_lua_chon(td[k])}
        if ksd != co7:
            lech.append(f"ô KSD trên phiếu {sorted(ksd)} ≠ mục có mã 7 trong từ điển {sorted(co7)}")
    if lech:
        return _ket("cong_cu_tu_dien", ten, [{"cong": "G5", "noi": "phiếu ↔ từ điển", "gia_tri": x} for x in lech[:12]],
                    MUC_LECH_CUNG, f"{len(lech)} chỗ phiếu (Phụ lục C) khác từ điển nhập liệu")
    if not so:
        return _ket("cong_cu_tu_dien", ten, [], MUC_CHUA_DU, "không đọc được câu nào của phiếu theo bảng biến số")
    return _ket("cong_cu_tu_dien", ten, [], MUC_KHOP, f"{so} câu chọn đáp án của phiếu khớp mã từ điển (kể cả ô KSD)")


def _truc_muc_tieu(meta: Dict[str, Any], sap_text: str) -> Optional[Dict[str, Any]]:
    ob = _gp(meta, "G1").get("objectives") or []
    if not ob or not sap_text:
        return None
    ten = "Mục tiêu (G1) ↔ phân tích (SAP)"
    # 24/12/2026: mô hình dự báo — số yếu tố ứng viên G1 khác số biến SAP §5 mà không nói cách chọn
    du_bao = HD.kiem_yeu_to_du_bao(_nd_sap(sap_text), meta)
    if du_bao:
        return _ket("muc_tieu_phan_tich", ten, [{"cong": "G1", "noi": "candidate_predictors",
                                                 "gia_tri": _gp(meta, "G1").get("candidate_predictors")}],
                    MUC_LECH_MEM, "; ".join(du_bao))
    thieu = []
    for o in ob:
        m = re.match(r"\s*(MT\s*\d+)", str(o))
        if not m:
            continue
        so = re.sub(r"\D", "", m[1])
        if so not in ((_nd_sap(sap_text).get("nhac") or {}).get("muc_tieu") or []):
            thieu.append(str(o)[:90])
    if thieu:
        return _ket("muc_tieu_phan_tich", ten, [{"cong": "G1", "noi": "objectives", "gia_tri": x} for x in thieu],
                    MUC_CAN_XEM, f"{len(thieu)}/{len(ob)} mục tiêu không được SAP gọi tên — ghi rõ phân tích nào "
                    "trả lời mục tiêu nào (truy nguyên mục tiêu → phân tích)")  # fmt: skip
    return _ket("muc_tieu_phan_tich", ten, [], MUC_KHOP, f"{len(ob)}/{len(ob)} mục tiêu có trong SAP")


def _chuan_muc_tieu(s: str) -> str:
    """Khoá so mục tiêu: bỏ nhãn «MTn:», dấu câu, hoa/thường, khoảng trắng — chỉ còn chữ và số."""
    s = re.sub(r"^\s*MT\s*\d+\s*[:.–—-]?\s*", "", str(s))
    return " ".join(re.sub(r"[^\w\s]", " ", s.lower()).split())


def _truc_muc_tieu_ho_so_g2(out_dir: Path, study: str, meta: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Mục tiêu G1 đã chốt ↔ hồ sơ đạo đức G2 (20/11/2026, kiểm toàn hệ nghiên cứu).

    Đo thật BTM: G1 sửa 20/11 (MT1 thu hẹp «được theo dõi đều», thêm MT3) nhưng G2 giữ bản đã biên tập ⇒ hồ sơ trình
    Hội đồng thiếu MT3 và MT1 còn câu cũ; không trục nào bắt. Mục tiêu G1 vắng hẳn khỏi hồ sơ G2 (cả nhãn MTn lẫn nội
    dung) ⇒ LỆCH MỀM (Hội đồng duyệt sai phạm vi); có nhãn mà câu chữ khác bản G1 ⇒ CẦN XEM; chưa có hồ sơ G2 ⇒ None;
    hồ sơ không có mục mục tiêu nào (bản rút gọn) ⇒ CHƯA ĐỦ ĐỂ SO."""
    ob = [str(x) for x in (_gp(meta, "G1").get("objectives") or []) if _co_that(x)]
    p = out_dir / f"G2_A3_ETHICS_PACKAGE_{study}.md"
    if not ob or not p.is_file():
        return None
    ten = "Mục tiêu (G1) ↔ hồ sơ đạo đức (G2)"
    g2 = p.read_text(encoding="utf-8", errors="replace")
    if not re.search(r"^\s*(?:\d+(?:\.\d+)*\.?\s+)?(?:(?:MỤC TIÊU|Mục tiêu)[^\n]*:|MT\s*\d+\s*:)", g2,
                     re.M):
        return _ket("muc_tieu_ho_so_g2", ten, [], MUC_CHUA_DU, f"{p.name} không có mục mục tiêu để so")
    g2_chuan = _chuan_muc_tieu(g2)
    vang, khac = [], []
    for o in ob:
        if _chuan_muc_tieu(o) in g2_chuan:
            continue
        m = re.match(r"\s*MT\s*(\d+)", o)
        # có dòng mục tiêu «[2.3] MTn: …» ⇒ khác câu chữ; nhãn MTn giữa câu khác («biến … cho MT3») không tính
        co_dong = bool(m and re.search(rf"^\s*(?:\d+(?:\.\d+)*\.?\s+)?MT\s*{m[1]}\s*:", g2, re.M))
        (khac if co_dong else vang).append(o[:90])
    nguon = [{"cong": "G1", "noi": "objectives", "gia_tri": x} for x in vang + khac]
    if vang:
        return _ket("muc_tieu_ho_so_g2", ten, nguon, MUC_LECH_MEM,
                    f"{len(vang)}/{len(ob)} mục tiêu G1 không có trong {p.name}" + (f"; {len(khac)} mục tiêu khác câu "
                    "chữ" if khac else "") + " — cập nhật hồ sơ G2 theo G1 trước khi nộp Hội đồng")
    if khac:
        return _ket("muc_tieu_ho_so_g2", ten, nguon, MUC_CAN_XEM,
                    f"{len(khac)}/{len(ob)} mục tiêu có trong hồ sơ G2 nhưng câu chữ khác bản G1 đã chốt")
    return _ket("muc_tieu_ho_so_g2", ten, [], MUC_KHOP, f"{len(ob)}/{len(ob)} mục tiêu G1 có nguyên văn trong hồ sơ G2")


def _truc_chon_mau(meta: Dict[str, Any], sap_text: str, td: Dict[str, Dict[str, str]]) -> Optional[Dict[str, Any]]:
    tk = _gp(meta, "G1").get("sampling_design") or []
    tk = tk if isinstance(tk, list) else [tk]
    nhac = _nd_sap(sap_text).get("nhac") or {}
    co_chum = "cum" in tk or bool(nhac.get("chon_mau_chum"))
    if not co_chum:
        return None
    ten = "Chọn mẫu chùm ↔ cỡ mẫu ↔ biến chùm"
    g3 = _gp(meta, "G3")
    m, icc, k = _so_dau(g3.get("cluster_size")), _so_dau(g3.get("icc")), _so_dau(g3.get("n_clusters"))
    if m is None or icc is None:
        return _ket("chon_mau_co_mau", ten, [{"cong": "G1", "noi": "sampling_design", "gia_tri": tk}], MUC_LECH_CUNG,
                    "chọn mẫu theo chùm nhưng G3 không có cỡ chùm/ICC — cỡ mẫu chưa hiệu chỉnh hiệu ứng thiết kế")
    cv = _so_dau(g3.get("cluster_size_cv")) or 0.0
    de = 1 + ((cv ** 2 + 1) * m - 1) * icc
    gia_tri = f"m={m:g} CV={cv:g} ICC={icc:g} ⇒ DE={de:.2f}"
    lech, nguon = [], [{"cong": "G3", "noi": "cluster_size·cv·icc", "gia_tri": gia_tri}]
    sap_de = [float(x) for x in nhac.get("de") or []]
    # 15/11/2026: MỌI giá trị DE trong SAP phải là DE chính (CV G3), DE độ nhạy CV = 1,0 hoặc DE cỡ chùm đều (CV = 0);
    # luật cũ «chỉ cần MỘT giá trị khớp» để lọt SAP vừa ghi DE đúng vừa ghi DE cũ ở chỗ khác.
    hop_le = _de_hop_le(m, icc, cv)
    la = sorted({round(x, 2) for x in sap_de if not any(abs(x - a) < 0.015 for a in hop_le)})
    if la:
        lech.append(f"SAP nêu DE {la} không thuộc DE hợp lệ từ G3 {sorted(round(a, 2) for a in hop_le)}")
    n = _so_nguyen(_gp(meta, "G3").get("confirmed_n"))
    if k and n and abs(k * m - n) > 0.5:
        nguon.append({"cong": "G3", "noi": "K×m vs N", "gia_tri": f"{k:g}×{m:g} ≠ {n}"})
        lech.append(f"số chùm × cỡ chùm {k:g}×{m:g} = {k * m:g} ≠ N đã chốt {n} (DE tính với m sai)")
    # định danh đứng sau «chùm» trong SAP: có thể là biến chùm (`ma_ban_kham`) hoặc tên hàm R (`vcovCL`) ⇒ chỉ cần MỘT
    # định danh có trong từ điển; không tên nào có ⇒ biến chùm không nhập được.
    # 17/11/2026: nhận cả «cụm» (cùng nghĩa; SAP dùng «Hiệu chỉnh cụm», run_g4_auto ghi «biến cụm `…`») — trục
    # _KY_THUAT cạnh đây vốn đã nhận «chùm|cụm|cluster».
    ung_vien = list(nhac.get("bien_sau_chum") or [])
    thap = {x.lower() for x in td}
    bien = [b for b in ung_vien if b.lower() in thap]
    if td and not bien:
        return _ket("chon_mau_co_mau", ten, nguon + [{"cong": "G5", "noi": "định danh sau «chùm» trong SAP",
                                                         "gia_tri": ", ".join(ung_vien) or "(không có)"}],
                    MUC_LECH_CUNG, "SAP không nêu biến chùm nào có trong từ điển — không nhập được thì không "
                    "hiệu chỉnh chùm")  # fmt: skip
    if lech:
        return _ket("chon_mau_co_mau", ten, nguon, MUC_LECH_MEM, "; ".join(lech))
    return _ket("chon_mau_co_mau", ten, nguon, MUC_KHOP, f"DE {de:.2f} khớp SAP; biến chùm {bien} có trong từ điển")


def _truc_dac_ta(out_dir: Path) -> Optional[Dict[str, Any]]:
    dt = _doc_json(out_dir / "G6_DAC_TA_SAP.json")
    cho = [p.get("id") for p in dt.get("phan_tich") or []
           if "BỔ SUNG BỘ BIẾN" in str(p.get("chua_tu_dong") or "").upper()]
    if not cho:
        return None
    return _ket("dac_ta_cho_bo_bien", "Phân tích SAP chờ bổ sung bộ biến", [{"cong": "G4", "noi": "G6_DAC_TA_SAP.json",
                "gia_tri": ", ".join(map(str, cho))}], MUC_LECH_MEM,
                f"{len(cho)} phân tích SAP cần biến mà bộ biến G3 chưa có — chủ nhiệm duyệt bổ sung "
                "bộ biến")  # fmt: skip


def _truc_tong_quan(out_dir: Path, study: str, meta: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    # Không dùng `_co_that`: câu khoảng trống hay mở bằng «Chưa có nghiên cứu …» — đúng mẫu ô trống của `_O_TRONG`.
    kg_raw = _gp(meta, "G1").get("knowledge_gap")
    kg_raw = " ".join(map(str, kg_raw)) if isinstance(kg_raw, list) else str(kg_raw or "")
    kg = (bool(re.search(r"\w{3}", kg_raw)) and "[CẦN" not in kg_raw.upper()) or (
        out_dir / f"G0_KHOANG_TRONG_{study}.json").is_file()
    dc = _doc_text(out_dir / f"DE_CUONG_NOP_HOI_DONG_{study}.md")
    ten = "Tổng quan/khoảng trống ↔ đề cương"
    if not dc:
        return _ket("tong_quan_khoang_trong", ten, [], MUC_CHUA_DU, "chưa có đề cương nộp để so")
    co = bool(re.search(r"(?im)^#+\s.*khoảng trống", dc))
    if kg and not co:
        return _ket("tong_quan_khoang_trong", ten, [], MUC_CAN_XEM,
                    "G0/G1 có khoảng trống nghiên cứu nhưng đề cương nộp không có mục «khoảng trống»")
    return _ket("tong_quan_khoang_trong", ten, [], MUC_KHOP if co else MUC_CHUA_DU,
                "đề cương có mục khoảng trống (chỉ kiểm có mặt — nội dung do hội đồng chấm RQ3/RQ4)" if co
                else "không có khoảng trống ở G0/G1 lẫn đề cương")


def _de_hop_le(m: float, icc: float, cv: float) -> List[float]:
    """DE chính (CV khai ở G3) + DE độ nhạy CV = 1,0 + DE cỡ chùm đều (CV = 0).

    Eldridge 2006, doi:10.1093/ije/dyl129."""
    return sorted({1 + ((c * c + 1) * m - 1) * icc for c in (cv, 1.0, 0.0)})


def _mau_so(n: int) -> str:
    """Mẫu nhận một số nguyên trong văn bản Việt: 1000 ⇒ «1000», «1.000», «1 000», «1,000»; 24/11/2026: mọi nhóm nghìn
    (1234567 ⇒ «1.234.567» — quy ước số tiếng Việt của bộ sinh từ 23/11/2026), không chỉ nhóm cuối."""
    s = str(n)
    nhom = [s[max(0, i - 3):i] for i in range(len(s), 0, -3)][::-1]
    return rf"(?<![\d.,]){'[.,  ]?'.join(nhom)}(?![\d]|[.,]\d)"


def _so_n_toi_thieu_van_ban(out_dir: Path, study: str, sap_text: str, n_can: int, nguon: List[Dict[str, Any]],
                            mem: List[str]) -> None:
    """«N tối thiểu» trong SAP / đề cương nộp: ít nhất MỘT lần nhắc phải chứa N cần (lần khác có thể là kịch bản độ
    nhạy) — lệch ⇒ ghi vào `mem` (LỆCH MỀM) và nối nguồn."""
    dc_nop = _doc_text(out_dir / f"DE_CUONG_NOP_HOI_DONG_{study}.md")
    for ten_vb, doan in (("SAP", (_nd_sap(sap_text).get("nhac") or {}).get("n_toi_thieu") or []),
                         ("đề cương nộp", HD.doan_n_toi_thieu(dc_nop))):
        if doan and not any(re.search(_mau_so(n_can), t) for t in doan):
            mem.append(f"{ten_vb} ghi «N/cỡ mẫu tối thiểu» nhưng không lần nào là {n_can}")
            nguon.append({"cong": "G4" if ten_vb == "SAP" else "G10", "noi": ten_vb, "gia_tri": doan[0].strip()[:80]})


def _truc_tinh_lai_co_mau_bien_the(out_dir: Path, study: str, meta: Dict[str, Any], sap_text: str, lay,
                                   cp: Dict[str, Any], bt: Dict[str, Any]) -> Dict[str, Any]:
    """06/12/2026 (trọn vòng đồng thuận M5): G3 đã tính N bằng BỘ TÍNH của biến thể G1 (checkpoint `bien_the_co_mau`,
    vd đồng thuận hai phương pháp đo — Lu 2016) ⇒ TÍNH LẠI bằng chính bộ tính đó với α/lực của G3, không bằng công thức
    tỷ lệ p(1−p)/d² của mã chuỗi. Bản cũ tính lại 385/406 cho đề tài mà G3 chốt 140/148 theo Lu 2016 ⇒ LỆCH CỨNG giả
    chặn ký G4. Cùng luật: lệch số học ở G3 hoặc N chốt < N cần ⇒ LỆCH CỨNG; SAP/đề cương ghi N tối thiểu khác ⇒ LỆCH
    MỀM; bộ tính không ra số ⇒ CHƯA ĐỦ (không xanh giả)."""
    import bien_the_thiet_ke as BTTK  # noqa: PLC0415
    import co_mau_bien_the as CMB  # noqa: PLC0415

    ten = f"Cỡ mẫu tính lại từ tham số G3 (bộ tính biến thể «{bt.get('ma')}»)"
    alpha, luc = _ty_le(lay("alpha")) or 0.05, _ty_le(lay("power"))
    kq = BTTK.co_mau_cho_g3(meta, luc=luc, alpha=alpha)
    if not kq or kq.get("loi") or not kq.get("n"):
        return _ket("co_mau_tinh_lai", ten, [], MUC_CHUA_DU,
                    "bộ tính biến thể không ra số khi tính lại: " + "; ".join((kq or {}).get("loi") or ["không áp"]))
    n_loi = int(kq["n"])
    drop = _so_dau(lay("dropout")) or 0.0
    drop = drop / 100 if drop >= 1 else drop
    diem = kq.get("don_vi") == "diem_thoi_gian"  # ITS: điểm thời gian không bù bỏ cuộc (như run_g3_auto)
    boi = CMB.boi_so(kq.get("phan_bo") or {}) if isinstance(cp.get("chia_nhom"), dict) else 1  # 24/12: bội số nhóm
    n_can = n_loi if diem else CMB.n_sau_du_phong(n_loi, drop, boi)
    tinh = f"{kq.get('nguon')}: N phân tích được {n_loi}" + ("" if diem else f" · ÷(1−{drop:g}) ⇒ N cần {n_can}")
    nguon = [{"cong": "G3", "noi": "tính lại", "gia_tri": tinh}]
    cung, mem = [], []
    for khoa, dung in (("n_total", n_loi), ("n_adjusted", n_can)):
        v = _so_nguyen(cp.get(khoa))
        if v is not None and abs(v - dung) > 1:
            cung.append(f"G3_checkpoint.{khoa} = {v} ≠ tính lại {dung}")
    n_chot = _so_nguyen(lay("confirmed_n"))
    if n_chot is not None and n_chot < n_can:
        (mem if _co_that(_gp(meta, "G3").get("underpowered_acceptance_justification")) else cung).append(
            f"N đã chốt {n_chot} < N cần {n_can}")
    _so_n_toi_thieu_van_ban(out_dir, study, sap_text, n_can, nguon, mem)
    if cung:
        return _ket("co_mau_tinh_lai", ten, nguon, MUC_LECH_CUNG, "; ".join(cung + mem))
    if mem:
        return _ket("co_mau_tinh_lai", ten, nguon, MUC_LECH_MEM, "; ".join(mem))
    return _ket("co_mau_tinh_lai", ten, nguon, MUC_KHOP,
                f"{tinh}; khớp checkpoint G3" + (f", N chốt {n_chot} ≥ N cần" if n_chot else ""))


def _truc_tinh_lai_co_mau(out_dir: Path, study: str, meta: Dict[str, Any], sap_text: str) -> Optional[Dict[str, Any]]:
    """15/11/2026 (bác sĩ: «kiểm tra và đánh giá sự đồng bộ Tính Cỡ Mẫu … trung thực nhất» + «mỗi vấn đề … phải được cập
    nhật vào hệ thống»): TÍNH LẠI cỡ mẫu của nghiên cứu MÔ TẢ theo độ chính xác từ CHÍNH tham số G3 — n₀ = z²p(1−p)/d²,
    DE = 1 + ((CV²+1)·m − 1)·ICC khi có gom cụm, N cần = ⌈n₀·DE⌉ ÷ (1 − tỷ lệ không đáp ứng) — rồi so với checkpoint G3,
    «N tối thiểu» của SAP và đề cương nộp, và N đã chốt. Lệch số học ở G3 hoặc N chốt < N cần ⇒ LỆCH CỨNG; văn bản ghi N
    tối thiểu khác ⇒ LỆCH MỀM. Thiết kế khác (so sánh, chẩn đoán…) ⇒ None — công thức riêng do run_g3_auto/G3 chấm."""
    from math import ceil  # noqa: PLC0415
    from statistics import NormalDist  # noqa: PLC0415

    g3, cp = _gp(meta, "G3"), _doc_json(out_dir / "G3_checkpoint.json")
    lay = lambda *k: next((v for v in (g3.get(x, cp.get(x)) for x in k) if v not in (None, "")), None)  # noqa: E731
    if str(lay("hypothesis_type") or "") != "descriptive_precision":
        return None
    bt = cp.get("bien_the_co_mau")
    if isinstance(bt, dict) and bt.get("n") and not bt.get("loi"):
        return _truc_tinh_lai_co_mau_bien_the(out_dir, study, meta, sap_text, lay, cp, bt)
    p, d = _so_dau(lay("prevalence")), _so_dau(lay("precision"))
    if p is None or d is None or p <= 0 or d <= 0:
        return None
    p, d = (p / 100 if p > 1 else p), (d / 100 if d >= 1 else d)
    alpha = _ty_le(lay("alpha")) or 0.05
    z = NormalDist().inv_cdf(1 - alpha / 2)
    n0 = ceil(z * z * p * (1 - p) / (d * d) - 1e-9)
    icc, m = _so_dau(lay("icc")), _so_dau(lay("cluster_size"))
    cv = _so_dau(lay("cluster_size_cv", "cluster_cv")) or 0.0
    de = 1 + ((cv * cv + 1) * m - 1) * icc if icc and m else 1.0
    n_de = ceil(n0 * de - 1e-9)
    drop = _so_dau(lay("dropout")) or 0.0
    drop = drop / 100 if drop >= 1 else drop
    n_can = ceil(n_de / (1 - drop) - 1e-9)
    ten = "Cỡ mẫu tính lại từ tham số G3 (mô tả theo độ chính xác)"
    tinh = f"n₀={n0} · DE={de:.3f} · ⌈n₀·DE⌉={n_de} · ÷(1−{drop:g}) ⇒ N cần {n_can}"
    nguon = [{"cong": "G3", "noi": "tính lại", "gia_tri": tinh}]
    cung, mem = [], []
    for khoa, dung, sai_so in (("n_total_truoc_de", n0, 1), ("n_total", n_de, 1), ("n_adjusted", n_can, 1)):
        v = _so_nguyen(cp.get(khoa))
        if v is not None and abs(v - dung) > sai_so:
            cung.append(f"G3_checkpoint.{khoa} = {v} ≠ tính lại {dung}")
    v = _so_dau(cp.get("design_effect"))
    if v is not None and icc and m and abs(v - de) > 0.005:
        cung.append(f"G3_checkpoint.design_effect = {v:g} ≠ tính lại {de:.4f}")
    n_chot = _so_nguyen(lay("confirmed_n"))
    if n_chot is not None and n_chot < n_can:
        (mem if _co_that(g3.get("underpowered_acceptance_justification")) else cung).append(
            f"N đã chốt {n_chot} < N cần {n_can}")
    _so_n_toi_thieu_van_ban(out_dir, study, sap_text, n_can, nguon, mem)
    if cung:
        return _ket("co_mau_tinh_lai", ten, nguon, MUC_LECH_CUNG, "; ".join(cung + mem))
    if mem:
        return _ket("co_mau_tinh_lai", ten, nguon, MUC_LECH_MEM, "; ".join(mem))
    return _ket("co_mau_tinh_lai", ten, nguon, MUC_KHOP,
                f"{tinh}; khớp checkpoint G3" + (f", N chốt {n_chot} ≥ N cần" if n_chot else ""))


# mã G1.sampling_design (g1_design_blocks._O_DANH_DAU) ⇒ dấu hiệu trong văn bản
# 24/11/2026: mẫu nhận diện kỹ thuật chọn mẫu, cụm «chọn mẫu <cách>», phủ định, thuật lại, giải trình — sống ở bộ đọc
# chung (hop_dong_sap.phan_tich_chon_mau) để phía SAP lấy từ HỢP ĐỒNG còn chiến lược tuyển chọn G1/đề cương nộp dùng
# CÙNG bộ phân tích. Tên dưới đây là bí danh.
_KY_THUAT = HD.KY_THUAT_CHON_MAU
# 17/11/2026: G1 khai cách phi xác suất qua «khac:<mô tả>» — nhận ra ba cách hay gặp.
_KHAC_MA = {"lien_tiep": r"liên\s+tiếp|consecutive", "chu_dich": r"chủ\s+đích|purposive",
            "thuan_tien": r"thuận\s+tiện|convenience"}
_CUM_CHON_MAU = HD.CUM_CHON_MAU
_PHU_DINH = HD.PHU_DINH_CHON_MAU
_PHI_XAC_SUAT = ("thuan_tien", "chu_dich")
_THUAT_LAI = HD.THUAT_LAI
_da_giai_trinh = HD.da_giai_trinh
_ma_cum = HD.ma_cum_chon_mau


def _truc_ky_thuat_chon_mau(out_dir: Path, study: str, meta: Dict[str, Any], sap_text: str) -> Optional[Dict[str, Any]]:
    """15/11/2026: kỹ thuật chọn mẫu G1 ↔ chiến lược tuyển chọn ↔ đề cương nộp ↔ SAP (mọi thiết kế, không chỉ chùm).
    Mỗi mã G1 phải hiện ở đề cương nộp; mã quyết định CÁCH CHỌN (toàn bộ/ngẫu nhiên đơn/hệ thống/phân tầng) phải hiện ở
    G1.recruitment_strategy; mã làm ĐỔI PHƯƠNG SAI (phân tầng, chùm) phải được SAP nhắc tới (trọng số/sai số chuẩn) —
    thiếu ⇒ CẦN XEM. Văn bản tả «chọn mẫu <cách khác mã G1>» ⇒ LỆCH MỀM; cách phi xác suất (thuận tiện, chủ đích) trong
    khi G1 chốt cách xác suất ⇒ LỆCH CỨNG (cỡ mẫu theo độ chính xác giả định mẫu xác suất). Câu phủ định («không…»,
    «thay vì …») không tính; câu thuật lại tài liệu khác (thuyết minh, bản cũ) ⇒ CẦN XEM."""
    g1 = _gp(meta, "G1")
    tk = g1.get("sampling_design") or []
    tk = [str(x) for x in (tk if isinstance(tk, list) else [tk]) if _co_that(x)]
    ma = [x for x in tk if not x.startswith("khac")]
    khac = [unicodedata.normalize("NFC", x.split(":", 1)[1]) for x in tk if x.startswith("khac") and ":" in x]
    if not ma and khac and all(re.search(r"không\s+áp\s+dụng", k, re.I) for k in khac):
        return None  # vd tổng quan hệ thống: dữ liệu đã công bố, không chọn mẫu người tham gia
    ma += [ma_k for k in khac for ma_k, rx in _KHAC_MA.items() if re.search(rx, k, re.I) and ma_k not in ma]
    rs = unicodedata.normalize("NFC", str(g1.get("recruitment_strategy") or ""))
    dc = unicodedata.normalize("NFC", _doc_text(out_dir / f"DE_CUONG_NOP_HOI_DONG_{study}.md"))
    sap = _nd_sap(sap_text)
    if not ma and not rs and not dc:
        return None
    ten = "Kỹ thuật chọn mẫu G1 ↔ tuyển chọn ↔ đề cương ↔ SAP"
    if not ma:
        return _ket("ky_thuat_chon_mau", ten, [], MUC_CHUA_DU, "G1 chưa khai sampling_design — không có chuẩn để so")
    can, cung, mem = [], [], []
    da_giai_trinh: List[str] = []
    # phía SAP: phân tích chọn mẫu đã nằm trong HỢP ĐỒNG SAP (`nhac.chon_mau`); hai văn bản kia dùng CÙNG bộ phân tích
    for ten_vb, ptich, can_ma in (("chiến lược tuyển chọn G1", HD.phan_tich_chon_mau(rs) if rs else None,
                                   [x for x in ma if x in ("toan_bo", "ngau_nhien_don", "he_thong", "phan_tang")]),
                                  ("đề cương nộp", HD.phan_tich_chon_mau(dc) if dc else None, ma),
                                  ("SAP", (sap.get("nhac") or {}).get("chon_mau") if sap else None,
                                   [x for x in ma if x in ("phan_tang", "cum")])):
        if not ptich:
            continue
        thieu = [x for x in can_ma if x in _KY_THUAT and not (ptich.get("nhac") or {}).get(x)]
        if thieu:
            can.append(f"{ten_vb} không nhắc {', '.join(thieu)}")
        for c in ptich.get("cum") or []:
            if c.get("phu_dinh"):
                continue
            k = c.get("ma")
            if k in ma:
                continue
            if c.get("thuat_lai"):
                if c.get("da_giai_trinh"):
                    da_giai_trinh.append(ten_vb)
                    continue
                can.append(f"{ten_vb} thuật lại tài liệu khác dùng «{c.get('cum')}» (khác mã G1 {', '.join(ma)}) — "
                           "đối chiếu và giải trình chênh lệch giữa hai tài liệu")
                continue
            if k in _PHI_XAC_SUAT:
                cung.append(f"{ten_vb} tả «{c.get('cum')}» (phi xác suất) trong khi G1 chốt {', '.join(ma)}")
            else:
                mem.append(f"{ten_vb} tả «{c.get('cum')}» — không thuộc mã G1 {', '.join(ma)}")
    nguon = [{"cong": "G1", "noi": "sampling_design", "gia_tri": ", ".join(tk)}]
    if cung:
        return _ket("ky_thuat_chon_mau", ten, nguon, MUC_LECH_CUNG, "; ".join(dict.fromkeys(cung + mem)))
    if mem:
        return _ket("ky_thuat_chon_mau", ten, nguon, MUC_LECH_MEM, "; ".join(dict.fromkeys(mem)))
    if can:
        return _ket("ky_thuat_chon_mau", ten, nguon, MUC_CAN_XEM, "; ".join(can))
    return _ket("ky_thuat_chon_mau", ten, nguon, MUC_KHOP,
                f"{', '.join(ma)} hiện đúng ở " + ", ".join(t for t, v in (("tuyển chọn G1", rs), ("đề cương nộp", dc),
                                                                         ("SAP", sap)) if v)
                + (f"; {', '.join(dict.fromkeys(da_giai_trinh))} thuật lại tài liệu khác và ĐÃ giải trình chênh lệch"
                   if da_giai_trinh else ""))


TAI_LIEU_NOP_TIEN_TO = ("DE_CUONG_NOP_HOI_DONG_", "DE_CUONG_THONG_NHAT_", "De-cuong_", "Bai-bao-giao-thuc_")
_BAN_CU = re.compile(r"BẢN\s+CŨ\s*[—–-]+\s*ĐÃ\s+THAY", re.I)


def _truc_tai_lieu_nop(out_dir: Path, study: str, meta: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """15/11/2026: mọi TÀI LIỆU NỘP có bàn về cỡ mẫu phải ghi đúng N đã chốt và — khi có gom cụm — DE hiện hành của G3.
    Bản cũ đã thay (C1a: De-cuong_ 04/10, Bai-bao-giao-thuc_ 03/08 giả định 8–20 bàn khám, DE thiếu CV) chỉ được bỏ qua
    khi đầu tệp có dấu «BẢN CŨ — ĐÃ THAY BẰNG <tệp>»; không dấu mà số lệch ⇒ LỆCH MỀM (người đọc/Hội đồng có thể cầm
    nhầm)."""
    g3 = _gp(meta, "G3")
    cp = _doc_json(out_dir / "G3_checkpoint.json")
    n = _so_nguyen(g3.get("confirmed_n")) or _so_nguyen(cp.get("confirmed_n")) or _so_nguyen(cp.get("n_adjusted"))
    icc, m = _so_dau(g3.get("icc")), _so_dau(g3.get("cluster_size"))
    cv = _so_dau(g3.get("cluster_size_cv")) or 0.0
    de = 1 + ((cv * cv + 1) * m - 1) * icc if icc and m else None
    # 04/12/2026: G3 tính bằng bộ tính của BIẾN THỂ (bậc thang — Hussey & Hughes) ⇒ hiệu ứng thiết kế của RCT cụm
    # song song KHÔNG áp dụng; tài liệu nộp bàn về ICC (CONSORT-SW 7a) không phải ghi một DE không ai dùng
    btcm = cp.get("bien_the_co_mau")
    if isinstance(btcm, dict) and not btcm.get("loi") and btcm.get("n"):
        de = None
    tep = sorted({p for t in TAI_LIEU_NOP_TIEN_TO for p in out_dir.glob(f"{t}*.md")})
    if not tep or n is None:
        return None
    ten = "Tài liệu nộp ↔ cỡ mẫu và hiệu ứng thiết kế hiện hành"
    lech, cu, xet = [], [], 0
    for p in tep:
        vb = unicodedata.normalize("NFC", _doc_text(p))
        if _BAN_CU.search("\n".join(vb.splitlines()[:40])):
            cu.append(p.name)
            continue
        if not re.search(r"cỡ\s+mẫu", vb, re.I):
            continue
        xet += 1
        if not re.search(_mau_so(n), vb):
            lech.append(f"{p.name}: không ghi N đã chốt {n}")
        if de is not None and re.search(r"hiệu\s+ứng\s+thiết\s+kế|\bICC\b", vb, re.I):
            dd = f"{de:.2f}"
            if not re.search(dd.replace(".", "[.,]"), vb):
                lech.append(f"{p.name}: bàn về gom cụm nhưng không ghi DE hiện hành {dd.replace('.', ',')}")
    ghi_cu = f"; bỏ qua bản cũ đã đánh dấu: {', '.join(cu)}" if cu else ""
    nguon = [{"cong": "G10", "noi": "tài liệu nộp", "gia_tri": x} for x in lech[:8]]
    if lech:
        return _ket("tai_lieu_nop_co_mau", ten, nguon, MUC_LECH_MEM,
                    "; ".join(lech) + " — cập nhật theo đề cương nộp, hoặc đánh dấu đầu tệp «BẢN CŨ — ĐÃ THAY BẰNG …»"
                    + ghi_cu)
    if not xet:
        return _ket("tai_lieu_nop_co_mau", ten, [], MUC_CHUA_DU, "không tài liệu nộp nào bàn về cỡ mẫu" + ghi_cu)
    return _ket("tai_lieu_nop_co_mau", ten, [], MUC_KHOP,
                f"{xet} tài liệu nộp ghi đúng N {n}" + (f" và DE {de:.2f}" if de else "") + ghi_cu)


_DONG_TEN = re.compile(r"(?im)^\s*(?:\*\*)?(?:TÊN\s+ĐỀ\s+TÀI|Tên\s+đề\s+tài|Đề\s+tài)(?:\*\*)?\s*[:：]\s*"
                       r"(?:\*\*)?\s*(.+?)\s*$")


def _chuan_ten(t: str) -> str:
    # bỏ MỌI dấu câu: bộ chuẩn trình bày của G2 đổi «—» thành «,» — cùng một tên, chỉ khác dấu
    t = unicodedata.normalize("NFC", str(t or "")).lower()
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s]|_", " ", t)).strip()


def _ten_trong_van_ban(vb: str, tieu_de_h2: bool = False) -> List[str]:
    dau = "\n".join((vb or "").splitlines()[:60])
    # cắt phần đuôi cùng dòng kiểu «… | Phiên bản: 1.0 | Ngày: …» (hồ sơ đạo đức C1a)
    ra = [re.split(r"\s+\|\s+", m.group(1))[0] for m in _DONG_TEN.finditer(vb or "")]
    if not ra and tieu_de_h2:
        m = re.search(r"(?m)^##\s+(.+)$", dau)
        ra = [m.group(1)] if m else []
    return ra


def _truc_ten_de_tai(out_dir: Path, study: str, meta: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """15/11/2026 (giai đoạn «Xác định vấn đề & hình thành câu hỏi nghiên cứu»): MỘT tên đề tài chính thức
    (`study_meta.title`) trên mọi văn bản. Đề cương nộp, bản đăng ký WHO TRDS mục 10 (Scientific Title — phải trùng tên
    đề cương), hồ sơ đạo đức lệch ⇒ LỆCH MỀM. Văn bản do máy sinh (SAP, đề cương thống nhất G10, G3, G5) lệch ⇒ CẦN XEM:
    bộ sinh nay in tên chính thức (tools/ten_de_tai.py) — văn bản đã ký chỉ đổi ở lượt sửa đổi/ký sau. Trước vá, các bộ
    sinh in `topic` (chuỗi chủ đề tìm y văn của G0) làm tên đề tài."""
    ten = str(meta.get("title") or "").strip()
    nguon_vb = [("đề cương nộp", f"DE_CUONG_NOP_HOI_DONG_{study}.md", True, True),
                ("hồ sơ đạo đức", f"G2_A3_ETHICS_PACKAGE_{study}.md", False, True),
                ("SAP", f"G4_A5_SAP_FINAL_{study}.md", False, False),
                ("đề cương thống nhất G10", f"DE_CUONG_THONG_NHAT_{study}.md", True, False),
                ("G3", f"G3_A4_SAMPLE_SIZE_{study}.md", False, False),
                ("G5", f"G5_A6_DATA_MGMT_{study}.md", False, False)]
    co_vb = [x for x in nguon_vb if (out_dir / x[1]).is_file()]
    reg = sorted(out_dir.glob("G2_REGISTRATION_DRAFT_*.json"))
    if not co_vb and not reg:
        return None
    ten_dt = "Tên đề tài chính thức ↔ đề cương ↔ đăng ký ↔ hồ sơ đạo đức ↔ văn bản cổng"
    if not _co_that(ten):
        return _ket("ten_de_tai", ten_dt, [], MUC_CHUA_DU, "study_meta.title chưa có — không có tên chính thức để so")
    chuan = _chuan_ten(ten)
    mem, can, nguon, so = [], [], [], 0
    for nhan, tep, h2, chinh in co_vb:
        for t in _ten_trong_van_ban(_doc_text(out_dir / tep), h2):
            so += 1
            if _chuan_ten(t) != chuan:
                (mem if chinh else can).append(f"{nhan}: «{t[:90]}»")
                nguon.append({"cong": "G10" if chinh else "—", "noi": nhan, "gia_tri": t[:120]})
    for p in reg:
        d = _doc_json(p)
        for it in d.get("items") or []:
            if isinstance(it, dict) and it.get("number") == 10:
                so += 1
                if _chuan_ten(it.get("value")) != chuan:
                    mem.append(f"bản đăng ký mục 10 (Scientific Title): «{str(it.get('value'))[:90]}»")
                    nguon.append({"cong": "G2", "noi": p.name, "gia_tri": str(it.get("value"))[:120]})
    if mem:
        return _ket("ten_de_tai", ten_dt, nguon[:10], MUC_LECH_MEM,
                    "khác tên chính thức — " + "; ".join(mem + can) + ". Sửa theo study_meta.title (G2: sinh lại bản "
                    "đăng ký; tên khoa học riêng thì khai gate_params.G2.scientific_title)")
    if can:
        return _ket("ten_de_tai", ten_dt, nguon[:10], MUC_CAN_XEM,
                    "văn bản do máy sinh còn mang tên chủ đề G0 — " + "; ".join(can)
                    + " (bộ sinh đã sửa; cập nhật ở lượt sinh/sửa đổi/ký sau)")
    if not so:
        return _ket("ten_de_tai", ten_dt, [], MUC_CHUA_DU, "không đọc được dòng tên đề tài nào trong các văn bản")
    return _ket("ten_de_tai", ten_dt, [], MUC_KHOP, f"{so} nơi ghi đúng tên chính thức")


_MUC_TIEU_PHAN_TICH = re.compile(r"yếu\s+tố|mối\s+liên\s+quan|liên\s+quan\s+(?:đến|với|giữa)|so\s+sánh|ảnh\s+hưởng|"
                                 r"hiệu\s+quả|nguy\s+cơ|tác\s+động", re.I)
_THAM_DO = re.compile(r"thăm\s+dò|không\s+kiểm\s+định|exploratory", re.I)
_MUC_TIEU_MO_HINH = re.compile(r"(?:phát\s+triển|xây\s+dựng|kiểm\s+định)\b.{0,40}mô\s+hình\s+(?:dự\s+báo|tiên\s+lượng)",
                               re.I)
_LOAI_CO_GIA_THUYET = frozenset({"treatment", "diagnosis", "prognosis", "harm"})


def _truc_cau_hoi_gia_thuyet(meta: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """15/11/2026: câu hỏi nghiên cứu (G0 loại câu hỏi · G1 research_question) ↔ mục tiêu G1 ↔ giả thuyết G0.
    - Câu hỏi MÔ TẢ có mục tiêu PHÂN TÍCH (yếu tố liên quan, so sánh, ảnh hưởng…) ⇒ mục tiêu đó phải có giả thuyết định
      trước (`G0.hypothesis_secondary`) hoặc tự ghi «thăm dò / không kiểm định» — thiếu ⇒ CẦN XEM (nguy cơ diễn giải p
      như kiểm định khẳng định).
    - Câu hỏi điều trị/chẩn đoán/tiên lượng/tác hại không khai mô tả ⇒ phải có H0 và H1 — thiếu ⇒ LỆCH MỀM.
    - Mục tiêu nói «yếu tố…» mà câu hỏi nghiên cứu không hỏi ⇒ CẦN XEM (câu hỏi không phủ mục tiêu)."""
    g0, g1 = _gp(meta, "G0"), _gp(meta, "G1")
    ob = [str(x) for x in (g1.get("objectives") or []) if _co_that(x)]
    rq = str(g1.get("research_question") or "")
    if not ob and not _co_that(rq):
        return None
    ten = "Câu hỏi nghiên cứu ↔ mục tiêu ↔ giả thuyết"
    qt = str(g0.get("question_type") or "").strip().lower()
    mo_ta = str(g0.get("test_type") or "").strip().lower() in ("descriptive", "mô tả") or qt == "descriptive"
    mem, can = [], []
    if not _co_that(rq):
        can.append("G1 chưa có research_question")
    # 17/11/2026: mục tiêu PHÁT TRIỂN/KIỂM ĐỊNH MÔ HÌNH dự báo (TRIPOD+AI) đánh giá hiệu năng mô hình, không kiểm định
    # giả thuyết — chữ «nguy cơ» trong tên mô hình từng xếp nó là mục tiêu phân tích cần giả thuyết định trước.
    pt = [o for o in ob if _MUC_TIEU_PHAN_TICH.search(o) and not _MUC_TIEU_MO_HINH.search(o)]
    if mo_ta and pt and not _co_that(g0.get("hypothesis_secondary")):
        thieu = [o[:70] for o in pt if not _THAM_DO.search(o)]
        if thieu:
            can.append(f"câu hỏi mô tả nhưng {len(thieu)} mục tiêu phân tích chưa có giả thuyết định trước "
                       f"(G0.hypothesis_secondary) hay ghi «thăm dò»: {'; '.join(thieu)}")
    if qt in _LOAI_CO_GIA_THUYET and not mo_ta and not (_co_that(g0.get("hypothesis_h0"))
                                                         and _co_that(g0.get("hypothesis_h1"))):
        mem.append(f"câu hỏi loại {qt} (không mô tả) nhưng G0 thiếu H0/H1")
    if _co_that(rq) and any(re.search(r"yếu\s+tố", o, re.I) for o in ob) and not re.search(r"yếu\s+tố", rq, re.I):
        can.append("mục tiêu có «yếu tố …» mà câu hỏi nghiên cứu không hỏi về yếu tố")
    nguon = [{"cong": "G0", "noi": "question_type/test_type", "gia_tri": f"{qt or '—'} / {g0.get('test_type') or '—'}"},
             {"cong": "G1", "noi": "objectives", "gia_tri": f"{len(ob)} mục tiêu, {len(pt)} phân tích"}]
    if mem:
        return _ket("cau_hoi_gia_thuyet", ten, nguon, MUC_LECH_MEM, "; ".join(mem + can))
    if can:
        return _ket("cau_hoi_gia_thuyet", ten, nguon, MUC_CAN_XEM, "; ".join(can))
    return _ket("cau_hoi_gia_thuyet", ten, nguon, MUC_KHOP,
                f"{len(ob)} mục tiêu ({len(pt)} phân tích) khớp loại câu hỏi và giả thuyết; câu hỏi nghiên cứu phủ "
                "mục tiêu")


# ── Giai đoạn «Tổng quan tài liệu» (15/11/2026) ─────────────────────────────────────────────────────────────────────
# Bác sĩ 15/11/2026: «… Tổng Quan Tài Liệu … Hãy đảm bảo sự đồng bộ xuyên suốt và chính xác nhất» + «mỗi vấn đề … phải
# được cập nhật vào hệ thống». Kiểm tay C1a: TLTK đề cương nộp sạch (52 mục, đúng Vancouver, biên nhận A12 phủ đủ 35
# PMID + 14 DOI) nhưng biên nhận rút bài đã quá hạn 30 ngày. Kiểm tay BTM: danh mục trích dẫn mà chủ nhiệm đã loại
# 19 bài (25/10) không được công cụ nào của repo y khoa đọc — sổ chứng cứ G1 (A2b, 28/10) vẫn liệt kê cả 19 bài đã
# loại; 28/47 trích dẫn không có bản ghi kiểm rút bài theo từng mã; nguồn phương pháp dẫn ở SAP/G3/G1 chưa vào danh
# mục. Trục dưới đây đo đúng các chỗ đó cho MỌI đề tài.
# Văn bản cổng soi nguồn dẫn: danh_muc_trich_dan.VAN_BAN_CONG_TRICH (dùng chung với bộ sinh đề cương và A12).
HAN_RUT_BAI_NGAY = 30  # cùng hạn trạng thái rút bài của sổ xác minh nguồn (CLAUDE.md §6.4)
_MUC_A2B_NGOAI_SO = re.compile(r"^##\s*Đã (?:loại khỏi danh mục|sàng ở G0)", re.M)


def _hom_nay() -> date:
    return date.today()


def _da_kiem_rut_bai(out_dir: Path, study: str) -> Tuple[Dict[str, Optional[str]], Dict[str, str]]:
    """({khoá «pmid:/doi:» → ngày kiểm GẦN NHẤT có bản ghi theo TỪNG định danh}, {khoá → trạng thái DƯƠNG}).

    Nguồn — CHỈ bản ghi CÓ CẤU TRÚC: `KIEM_RUT_BAI_TRICH_DAN_<mã>.json` (tools/kiem_rut_bai_trich_dan.py — chỉ mã có
    phán quyết), biên nhận máy A12 (`pmids_checked`), danh sách `rut_bai.pmid_da_kiem`/`doi_da_kiem` của tổng hợp G0,
    `G0_checkpoint.pmids_verified` (bước R1C của G0).

    19/11/2026 (bác sĩ duyệt): KHÔNG đọc CÂU VĂN nữa — cả khoá `rut_bai` của G0 lẫn báo cáo
    `A12_CITATION_VERIFICATION_<mã>.md`. Trước đây mọi dãy 7–8 chữ số trong `rut_bai` và mọi «PMID x»/DOI trong báo cáo
    A12 (kể cả bảng đối chiếu NỘI DUNG, câu «chưa kiểm được», ngày viết liền «20261017») đều tính là «đã kiểm rút bài»
    ⇒ báo xanh giả về an toàn. DOI chỉ có trong báo cáo A12 nay phải được kiểm bằng
    `tools/kiem_rut_bai_trich_dan.py --study <mã> --ghi` (Crossref `updated-by` + Retraction Watch theo DOI)."""
    import danh_muc_trich_dan as DMT  # noqa: PLC0415
    import g0_tong_hop as GT  # noqa: PLC0415
    import kiem_rut_bai_trich_dan as KRB  # noqa: PLC0415

    ngay: Dict[str, Optional[str]] = {}

    def _them(khoa: Iterable[str], luc: Optional[str]) -> None:
        for k in khoa:
            cu = ngay.get(k)
            ngay[k] = max(x for x in (cu, luc) if x) if (cu or luc) else None

    rec = _doc_json(out_dir / "A12_RETRACTION_RECEIPT.json")
    luc_a12 = str(rec.get("checked_at_utc") or "")[:10] or None
    _them({f"pmid:{str(p).strip()}" for p in rec.get("pmids_checked") or []}, luc_a12)
    rb =_doc_json(out_dir / f"G0_TONG_HOP_BANG_CHUNG_{study}.json").get("rut_bai")
    if isinstance(rb, dict):
        pm, do = GT.ma_da_kiem_rut_bai(rb)
        _them(set().union(*(DMT.khoa_cua({"pmid": p}) for p in pm), *(DMT.khoa_cua({"doi": d}) for d in do)),
              str(rb.get("ngay") or "")[:10] or None)
    cp0 = _doc_json(out_dir / "G0_checkpoint.json")
    _them({f"pmid:{str(p).strip()}" for p in cp0.get("pmids_verified") or []},
          str(cp0.get("generated_at") or "")[:10] or None)
    kq = KRB.doc_ket_qua(out_dir, study)
    duong: Dict[str, str] = {}
    for k, v in (kq.get("ket_qua") or {}).items():
        st = str((v or {}).get("status") or "")
        if st in KRB.CO_PHAN_QUYET:
            _them({k}, KRB.luc_kiem(kq, v)[:10] or None)
        if st in KRB.DUONG_TINH:
            duong[k] = st
    return ngay, duong


def _khong_lien_quan_g0(out_dir: Path, study: str) -> set:
    """Khoá bài G0 sàng là LẠC ĐỀ (lien_quan «khong» hoặc nhánh không lọc).

    14/12/2026 (CAPA-20261214-01 BTM): bài «không liên quan» với KHOẢNG TRỐNG vẫn có thể được đề cương dẫn hợp lệ làm
    tài liệu phương pháp/định nghĩa (vd ADA Standards mục 2 định nghĩa ĐTĐ típ 2). Ô sàng lọc G0 khai rõ việc dùng đó ở
    «dung_lam_phuong_phap» (văn bản: dùng ở đâu, để làm gì) thì KHÔNG tính là lạc đề ở trục trích dẫn. Khai nằm trong
    bảng G0 (git theo dõi, PI đọc lại ở G0-HUMAN-06) — dấu vân tay G0 KHÔNG băm ô này, nên miễn trừ chỉ có hiệu lực ở
    sàng lọc nền, không áp cho nhánh không lọc."""
    import danh_muc_trich_dan as DMT  # noqa: PLC0415

    th = _doc_json(out_dir / f"G0_TONG_HOP_BANG_CHUNG_{study}.json")
    ra: set = set()
    for x in th.get("sang_loc") or []:
        if isinstance(x, dict) and x.get("lien_quan") == "khong" \
                and not str(x.get("dung_lam_phuong_phap") or "").strip():
            ra |= DMT.khoa_cua(x)
    for x in th.get("sang_loc_khong_loc") or []:
        if isinstance(x, dict):
            ra |= DMT.khoa_cua(x)
    return ra


def _ma_ngan(khoa: Iterable[str], n: int = 8) -> str:
    ds = sorted(khoa)
    return ", ".join(k.split(":", 1)[1] for k in ds[:n]) + (f" (+{len(ds) - n})" if len(ds) > n else "")


def _dinh_danh_khuon_sap() -> set:
    """Định danh nằm trong CHỮ KHUÔN của bộ sinh SAP — tiêu đề §19 dẫn Gamble 2017 (PMID 29260229) và Hiemstra 2019
    (PMID 31818263), hướng dẫn NỘI DUNG SAP mà khuôn bám theo, không phải nguồn bằng chứng của đề tài ⇒ không đòi có
    trong TLTK đề cương. 13/12/2026: SAP C1a vừa bổ sung §19 bị báo «SAP dẫn nguồn chưa có trong TLTK đề cương nộp:
    29260229, 31818263» — mọi SAP mang §19 đều sẽ bị báo như vậy. Chỉ miễn đúng định danh của chữ khuôn; nguồn khác SAP
    dẫn vẫn phải có trong TLTK."""
    import danh_muc_trich_dan as DMT  # noqa: PLC0415
    import g4_khung_gamble as G19  # noqa: PLC0415

    return set(DMT.dinh_danh(G19.TIEU_DE_19))


def _truc_trich_dan(out_dir: Path, study: str, meta: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """TLTK đề cương nộp ↔ trích dẫn trong thân ↔ danh mục trích dẫn (gồm quyết định LOẠI của chủ nhiệm) ↔ văn bản
    cổng ↔ bản ghi kiểm rút bài. LỆCH MỀM: số trích thiếu mục/mục không được trích/sai thứ tự Vancouver/trùng định danh;
    dùng bài chủ nhiệm đã loại trong TLTK, danh mục hay văn bản cổng; mục TLTK có định danh mà chưa có bản ghi kiểm rút
    bài. CẦN XEM: biên nhận rút bài quá 30 ngày (CHỈ khi khoá đề tài — trước đó là ghi chú, bác sĩ 14/12/2026);
    trích bài G0 sàng là lạc đề; nguồn dẫn ở SAP/G3/G1/khoảng trống chưa
    vào TLTK (hay danh mục khi chưa có đề cương); sổ A2b còn liệt kê bài đã loại; mục danh mục chưa kiểm rút bài theo
    từng mã. Không có cả đề cương nộp lẫn danh mục ⇒ None (chưa tới giai đoạn này)."""
    import danh_muc_trich_dan as DMT  # noqa: PLC0415

    ten = "Tổng quan tài liệu — TLTK ↔ danh mục trích dẫn ↔ kiểm rút bài"
    dc = _doc_text(out_dir / f"DE_CUONG_NOP_HOI_DONG_{study}.md")
    tach = DMT.tach_tltk(dc) if dc else None
    td, lb = DMT.trich_dan(out_dir, study), DMT.loai_bo(out_dir, study)
    if tach is None and not td and not lb:
        return None if not dc else _ket("trich_dan_tong_quan", ten, [], MUC_CHUA_DU,
                                        "đề cương nộp không có mục TÀI LIỆU THAM KHẢO đánh số — chưa đủ để so")
    mem: List[str] = []
    can: List[str] = []
    ghi: List[str] = []  # ghi chú không đổi mức (biên nhận quá hạn khi chưa khoá đề tài)
    nguon: List[Dict[str, Any]] = []
    ngay_rb, duong = _da_kiem_rut_bai(out_dir, study)
    da = set(ngay_rb)
    lac_de = _khong_lien_quan_g0(out_dir, study)

    def _ly_do_loai(k: str) -> str:
        x = lb.get(k) or {}
        return f"{k.split(':', 1)[1]} ({str(x.get('ly_do') or x.get('nhom_ly_do') or '')[:60]}; {x.get('ngay') or '?'})"

    tltk_khoa: set = set()
    if tach is not None:
        muc, than = tach
        so = DMT.so_trich_dan(than)
        thieu, khong_trich = sorted(set(so) - set(muc)), sorted(set(muc) - set(so))
        if thieu:
            mem.append(f"thân đề cương trích số không có trong TLTK: {thieu[:10]}")
        if khong_trich:
            mem.append(f"TLTK có mục không được trích trong thân: {khong_trich[:10]}")
        if sorted(muc) != list(range(1, len(muc) + 1)):
            mem.append("TLTK đánh số không liên tục")
        dau = list(dict.fromkeys(x for x in so if x in muc))
        sai = next((i for i in range(1, len(dau)) if dau[i] < dau[i - 1]), None)
        # đề cương theo khuôn hướng dẫn chung BVQY175 (có «# CHƯƠNG 1.», 21/11/2026) xếp TLTK theo ngôn ngữ rồi ABC —
        # số trích theo danh mục, không theo thứ tự xuất hiện; thứ tự ABC do K14 của bộ kiểm đề cương nộp kiểm
        if sai is not None and not re.search(r"^# CHƯƠNG 1\.", dc or "", re.M):
            mem.append(f"thứ tự trích lần đầu không theo Vancouver: [{dau[sai]}] xuất hiện sau [{dau[sai - 1]}]")
        theo_khoa: Dict[str, List[int]] = {}
        chua_rb: List[int] = []
        for n, dong in sorted(muc.items()):
            k = DMT.dinh_danh(dong)
            tltk_khoa |= k
            for kk in k:
                theo_khoa.setdefault(kk, []).append(n)
            if k and not (k & da):
                chua_rb.append(n)
        trung = {kk: ns for kk, ns in theo_khoa.items() if len(ns) > 1}
        if trung:
            mem.append("TLTK trùng định danh: " + "; ".join(f"{kk.split(':', 1)[1]} ở số {ns}"
                                                          for kk, ns in sorted(trung.items())[:5]))
        if tltk_khoa & set(lb):
            mem.append("TLTK dùng bài chủ nhiệm đã LOẠI khỏi danh mục trích dẫn: "
                       + "; ".join(_ly_do_loai(k) for k in sorted(tltk_khoa & set(lb))[:5]))
        if tltk_khoa & lac_de:
            can.append(f"TLTK trích bài G0 đã sàng là lạc đề: {_ma_ngan(tltk_khoa & lac_de)} — chủ nhiệm xem lại")
        if chua_rb:
            mem.append(f"{len(chua_rb)} mục TLTK có PMID/DOI mà chưa có bản ghi kiểm rút bài theo từng định danh "
                       f"(số {chua_rb[:12]}) — chạy python tools/kiem_rut_bai_trich_dan.py --study {study} --ghi")
        cu: List[int] = []
        khong_do: List[int] = []  # mốc kiểm thiếu/hỏng/ở tương lai — «không đo được», luôn CẦN XEM (không phải hạn)
        for n, dong in sorted(muc.items()):
            k = DMT.dinh_danh(dong) & da
            if not k:
                continue
            luc = max((ngay_rb[x] for x in k if ngay_rb.get(x)), default=None)
            try:
                tuoi = (_hom_nay() - date.fromisoformat(luc)).days if luc else None
            except ValueError:
                tuoi = None
            if tuoi is None or tuoi < 0:
                khong_do.append(n)
            elif tuoi > HAN_RUT_BAI_NGAY:
                cu.append(n)
        if khong_do:
            can.append(f"{len(khong_do)} mục TLTK có bản ghi kiểm rút bài mà mốc kiểm thiếu/hỏng/ở tương lai (số "
                       f"{khong_do[:12]}) — không đo được tuổi; kiểm lại: python tools/kiem_rut_bai_trich_dan.py "
                       f"--study {study} --ghi")
        if cu:
            dong_cu = (f"{len(cu)} mục TLTK có lần kiểm rút bài gần nhất quá {HAN_RUT_BAI_NGAY} ngày (số {cu[:12]}) — "
                       f"kiểm lại: python tools/kiem_rut_bai_trich_dan.py --study {study} --ghi (tệp riêng, không ghi "
                       "đè biên nhận A12 đã băm trong gói G10)")
            # 14/12/2026 (bác sĩ, `han_bien_nhan_de_tai`): hạn chỉ chặn khi khoá đề tài; trước đó là ghi chú.
            if HB.dang_ap_han():
                can.append(dong_cu)
            else:
                ghi.append(HB.ghi_chu_qua_han(dong_cu))
        nguon.append({"cong": "G10", "noi": f"DE_CUONG_NOP_HOI_DONG_{study}.md — TÀI LIỆU THAM KHẢO",
                      "gia_tri": f"{len(muc)} mục, {len(so)} lượt trích, {len(tltk_khoa)} định danh"})
    if td or lb:
        n_td = len({id(v) for v in td.values()})
        n_lb = len({id(v) for v in lb.values()})
        if set(td) & set(lb):
            mem.append(f"mục vừa ở «trich_dan» vừa ở «loai_bo» của danh mục: {_ma_ngan(set(td) & set(lb))}")
        if set(td) & lac_de:
            can.append(f"danh mục trích dẫn giữ bài G0 đã sàng là lạc đề: {_ma_ngan(set(td) & lac_de)}")
        if tach is None:
            chua = {id(v): v for k, v in td.items() if not (DMT.khoa_cua(v) & da)}
            if chua:
                can.append(f"{len(chua)}/{n_td} mục danh mục trích dẫn chưa có bản ghi kiểm rút bài theo TỪNG định "
                           "danh (bản ghi G0 chỉ ghi tổng số hoặc ghi «chưa kiểm») — chạy python "
                           "tools/kiem_rut_bai_trich_dan.py "
                           f"--study {study} --ghi trước khi đưa vào TLTK: "
                           + _ma_ngan({sorted(DMT.khoa_cua(v))[0] for v in chua.values()}))
        nguon.append({"cong": "G0", "noi": DMT.TEP.format(study=study),
                      "gia_tri": f"{n_td} trích dẫn, {n_lb} đã loại"})
    rut = {k: v for k, v in duong.items() if k in tltk_khoa or k in td}
    if rut:
        mem.append("trích dẫn có tín hiệu RÚT BÀI/expression of concern (KIEM_RUT_BAI_TRICH_DAN): "
                   + "; ".join(f"{k.split(':', 1)[1]} {v}" for k, v in sorted(rut.items())[:5])
                   + " — không dựa vào bài này; cổng A12 chặn ở G10")
    tham_chieu, ten_tc = (tltk_khoa, "TLTK đề cương nộp") if tach is not None else (set(td), "danh mục trích dẫn")
    for _g, mau, nhan in DMT.VAN_BAN_CONG_TRICH:
        k = DMT.dinh_danh(_doc_text(out_dir / mau.format(s=study)))
        if k & set(lb):
            mem.append(f"{nhan} dẫn bài chủ nhiệm đã LOẠI: "
                       + "; ".join(_ly_do_loai(x) for x in sorted(k & set(lb))[:4]))
        ngoai = k - tham_chieu - set(lb) - (_dinh_danh_khuon_sap() if _g == "G4" else set())
        if tham_chieu and ngoai:
            can.append(f"{nhan} dẫn nguồn chưa có trong {ten_tc}: {_ma_ngan(ngoai)}")
    a2b = _doc_text(out_dir / f"G1_A2b_EVIDENCE_LEDGER_{study}.md")
    m_ngoai = _MUC_A2B_NGOAI_SO.search(a2b)
    trong_so = DMT.dinh_danh(a2b[:m_ngoai.start()] if m_ngoai else a2b) & set(lb)
    if trong_so:
        can.append(f"sổ chứng cứ G1 (A2b) còn liệt kê {len(trong_so)} bài đã loại như chứng cứ "
                   f"({_ma_ngan(trong_so, 5)}) — dựng lại: python tools/run_g1_auto.py --study {study} "
                   "--dung-lai-ho-tro")
    if tham_chieu:
        g3 = _gp(meta, "G3")
        k3 = DMT.dinh_danh(" ".join(str(v) for kk, v in g3.items() if str(kk).endswith("_source")))
        if k3 - tham_chieu:
            can.append(f"nguồn tham số G3 (*_source) chưa có trong {ten_tc}: {_ma_ngan(k3 - tham_chieu)}")
        for g in _doc_json(out_dir / f"G0_KHOANG_TRONG_{study}.json").get("guideline_lien_quan") or []:
            if not isinstance(g, dict):
                continue
            # Dòng hồ sơ khoảng trống tự khai CHƯA dùng («PARTIAL — chưa đọc văn bản …», «chưa rà») không phải guideline
            # làm căn cứ ⇒ không đòi trích (đo C1a 15/11/2026: dòng «Hướng dẫn quốc tế … PARTIAL» bị báo nhầm).
            if re.search(r"^\s*PARTIAL\b|chưa\s+(?:đọc|rà)", f"{g.get('noi_dung') or ''} {g.get('muc') or ''}", re.I):
                continue
            kg = DMT.dinh_danh(f"{g.get('nguon') or ''} {g.get('ten') or ''}")
            if kg and not (kg & tham_chieu):
                can.append(f"guideline của khoảng trống «{str(g.get('ten') or '')[:50]}» chưa có trong {ten_tc}")
    if mem:
        return _ket("trich_dan_tong_quan", ten, nguon, MUC_LECH_MEM, "; ".join(mem + can + ghi))
    if can:
        return _ket("trich_dan_tong_quan", ten, nguon, MUC_CAN_XEM, "; ".join(can + ghi))
    thu_tu = ("thứ tự theo danh mục (khuôn BVQY175: TLTK xếp theo ngôn ngữ rồi ABC)"
              if re.search(r"^# CHƯƠNG 1\.", dc or "", re.M) else "thứ tự Vancouver")
    return _ket("trich_dan_tong_quan", ten, nguon, MUC_KHOP,
                f"TLTK/danh mục khớp trích dẫn trong thân, {thu_tu}, quyết định loại của chủ nhiệm và bản ghi "
                "kiểm rút bài; nguồn dẫn ở văn bản cổng đều có trong danh mục" + "".join(f"; {x}" for x in ghi))


#: Khâu GIỮ từng cảnh báo của ma trận mục tiêu – biến (27/12/2026): loại dữ liệu kết cục chính chốt ở G1; bảng bộ biến
#: và ghép kết cục phụ ↔ biến ở G3; tên biến trong SAP ở G4; duyệt công thức biến phái sinh ở G6 (cùng luật với
#: governor `_MT_KHAU` và `nguyen_tac_duyet` của repo gốc). Mã lạ ⇒ không khai, người đọc xem ngay.
CONG_CANH_BAO_MA_TRAN = {"MT-05": "G1", "MT-08": "G6", "MT-09": "G4", "MT-12": "G3", "MT-15": "G3",
                         "MT-17": "G3"}


def _truc_ma_tran_muc_tieu(out_dir: Path, study: str, meta: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Giai đoạn «Mục tiêu» (15/11/2026): đọc kết quả `ma_tran_muc_tieu_bien.kiem` (MT-01…MT-11 — mục tiêu → biến →
    câu hỏi → phân tích SAP → bảng giả) vào cùng bảng đồng bộ. Chưa có ma trận ⇒ CHƯA ĐỦ ĐỂ SO (không bao giờ «khớp»);
    có lỗi ⇒ LỆCH MỀM; đạt nhưng còn cảnh báo (công thức biến phái sinh chưa duyệt, SAP chưa gọi đúng tên biến) ⇒ CẦN
    XEM. Chưa chốt mục tiêu ở G1 ⇒ None (chưa tới giai đoạn)."""
    import ma_tran_muc_tieu_bien as MTB  # noqa: PLC0415

    if not MTB.muc_tieu_g1(meta):
        return None
    kq = MTB.kiem(out_dir, study, meta=meta)
    ten = "Mục tiêu → biến → câu hỏi → phân tích SAP → bảng giả (ma trận MT)"
    nguon = [{"cong": "G1–G4", "noi": MTB.TEP_MA_TRAN, "gia_tri": kq.get("tom_tat") or kq.get("trang_thai")}]
    loi = [f"{x['ma']}: {x['noi_dung']}" for x in kq.get("loi") or []]
    cb = kq.get("canh_bao") or []
    if kq.get("trang_thai") == MTB.TRANG_THAI_KHONG_CO:
        return _ket("ma_tran_muc_tieu", ten, nguon, MUC_CHUA_DU, "; ".join(loi) or "chưa có ma trận mục tiêu → biến")
    if loi:
        return _ket("ma_tran_muc_tieu", ten, nguon, MUC_LECH_MEM, "; ".join(loi[:5]))
    if cb:
        dem: Dict[str, int] = {}
        for x in cb:
            dem[x["ma"]] = dem.get(x["ma"], 0) + 1
        k = _ket("ma_tran_muc_tieu", ten, nguon, MUC_CAN_XEM,
                 "ma trận đạt; còn cảnh báo " + ", ".join(f"{k} ×{v}" for k, v in sorted(dem.items()))
                 + " (MT-08 = công thức biến phái sinh chờ thống kê viên/PI duyệt; MT-09 = SAP chưa gọi đúng tên "
                   "biến)")
        if all(m in CONG_CANH_BAO_MA_TRAN for m in dem):
            k["cong_canh_bao"] = sorted({CONG_CANH_BAO_MA_TRAN[m] for m in dem}, key=lambda g: int(g[1:]))
        return k
    return _ket("ma_tran_muc_tieu", ten, nguon, MUC_KHOP, "ma trận đạt, không còn cảnh báo")


# ─────────────── GIAI ĐOẠN 4 «THIẾT KẾ» (15/11/2026) ───────────────
# Kiểm tay C1a/BTM: (1) chuẩn báo cáo — đề cương nộp C1a «STROBE và CROSS», G1/gói G2/SAP chỉ «STROBE»; SAP BTM
# «STROBE +
# RECORD», G1 chỉ «STROBE»; (2) nhãn thiết kế «Cắt ngang Mô tả (Prevalence)» ở G1/G2/SAP/đăng ký khi đề tài có mục tiêu
# PHÂN TÍCH và đề cương ghi «có phân tích»; tiêu đề SAP C1a ghi phiên bản 1.4 khi bảng lịch sử đã có 1.5 (G10 in
# phiên bản
# từ tiêu đề); (3) bảng kiểm soát sai lệch G1 hứa phân tích SAP không có. Trục `thiet_ke` cũ chỉ so MÃ thiết kế.
_DONG_CHUAN_BOLD = HD.DONG_CHUAN_BOLD
_DONG_CHUAN_BANG = HD.DONG_CHUAN_BANG
_DONG_THIET_KE_BANG = HD.DONG_THIET_KE_BANG
_DONG_THIET_KE_G10 = re.compile(r"^\*\*Thiết kế(?: \(tự động từ G1\))?:\*\*(.*)$", re.M)
_CUM_CAT_NGANG_DC = re.compile(r"[Nn]ghiên cứu (?:mô tả )?cắt ngang[^.\n|]{0,60}")
_CO_PHAN_TICH = re.compile(r"ph[âa]n\s+t[íi]ch|analytic", re.I)
_KHONG_AP_DUNG_CHUAN = re.compile(r"\b(RECORD|CROSS)\b[^.\n]{0,80}kh[ôo]ng\s+[áa]p\s+d[ụu]ng", re.I)
_PHIEN_BAN_TIEU_DE = HD.PHIEN_BAN_TIEU_DE
_DONG_LICH_SU = HD.DONG_LICH_SU
_dong_dau = HD.dong_dau


def _nguon_chuan_bao_cao(out_dir: Path, study: str, sap_text: str) -> List[Dict[str, Any]]:
    """Mỗi nơi khai chuẩn báo cáo một dòng (đọc đúng DÒNG khai báo, không cả tệp — bình luận cùng chữ không làm xanh
    giả)."""
    g1 = _doc_json(out_dir / "G1_checkpoint.json").get("design")
    nguon = [("G1", "G1_checkpoint.design.reporting_standard",
              g1.get("reporting_standard") if isinstance(g1, dict) else None),
             ("G1", "A2 «Chuẩn báo cáo:»",
              _dong_dau(_DONG_CHUAN_BOLD, _doc_text(out_dir / f"G1_A2_PROTOCOL_DESIGN_{study}.md"))),
             ("G2", "gói đạo đức «| Chuẩn báo cáo |»",
              _dong_dau(_DONG_CHUAN_BANG, _doc_text(out_dir / f"G2_A3_ETHICS_PACKAGE_{study}.md"))),
             ("G4", "SAP tiêu đề «Chuẩn báo cáo:»", (_nd_sap(sap_text).get("dong_khai") or {}).get(
                 "chuan_bao_cao_tieu_de")),
             ("G4", "SAP bảng «| Chuẩn báo cáo |»", (_nd_sap(sap_text).get("dong_khai") or {}).get(
                 "chuan_bao_cao_bang")),
             ("G10", "đề cương nộp «Chuẩn báo cáo áp dụng»",
              _dong_dau(_DONG_CHUAN_BANG, _doc_text(out_dir / f"DE_CUONG_NOP_HOI_DONG_{study}.md"))),
             ("G10", "đề cương thống nhất G10 «Chuẩn báo cáo áp dụng:»",
              _dong_dau(re.compile(r"^\*\*Chuẩn báo cáo áp dụng:\*\*(.*)$", re.M),
                        _doc_text(out_dir / f"DE_CUONG_THONG_NHAT_{study}.md")))]
    return [{"cong": c, "noi": n, "gia_tri": str(v).strip()} for c, n, v in nguon if isinstance(v, str) and v.strip()]


def _thiet_ke_dang_dung(out_dir: Path, meta: Dict[str, Any]) -> Optional[str]:
    """Thiết kế ĐANG DÙNG cho các trục chuẩn báo cáo / mô tả thiết kế: G1.design → design_code → checkpoint G1.

    Thẩm định #281 (V3): run_g2_auto thôi gieo study_meta.design_code ⇒ đề tài chưa ghim từng mất hai trục này IM LẶNG
    (trả None, không vào báo cáo). Nay đọc thiết kế G1 đang dùng ở checkpoint — đúng giá trị G2 từng gieo."""
    g1d = _gp(meta, "G1").get("design") or meta.get("design_code")
    if g1d:
        return g1d
    tk = _doc_json(out_dir / "G1_checkpoint.json").get("design")
    return tk.get("internal_code") if isinstance(tk, dict) else None


def _truc_chuan_bao_cao(out_dir: Path, study: str, meta: Dict[str, Any], sap_text: str) -> Optional[Dict[str, Any]]:
    """Chuẩn báo cáo CỦA ĐỀ TÀI phải giống nhau ở mọi nơi khai và hợp với nguồn dữ liệu.

    Chuẩn CHÍNH theo thiết kế thiếu ở một nơi ⇒ LỆCH CỨNG (sai checklist báo cáo). Chuẩn MỞ RỘNG (CROSS/RECORD…) có ở
    nơi
    này mà thiếu ở nơi khác ⇒ LỆCH MỀM. Nguồn dữ liệu đòi chuẩn mở rộng mà chưa nơi nào ghi, hoặc PI còn phải quyết
    (vừa thu mới vừa ghép dữ liệu thường quy) ⇒ CẦN XEM. Chưa có thiết kế ⇒ None."""
    import skill_standards as SK  # noqa: PLC0415

    g1m = _gp(meta, "G1")
    code = SK.canonical_design_code(_thiet_ke_dang_dung(out_dir, meta))
    if not code:
        return None
    cb = SK.chuan_bao_cao_de_tai(code, g1m)
    nguon = _nguon_chuan_bao_cao(out_dir, study, sap_text)
    ten = "Chuẩn báo cáo của đề tài (chính + mở rộng theo nguồn dữ liệu)"
    if not nguon:
        return _ket("chuan_bao_cao", ten, [], MUC_CHUA_DU, "chưa tài liệu nào khai chuẩn báo cáo")
    token = {i: set(SK.chuan_trong_dong(n["gia_tri"])) for i, n in enumerate(nguon)}
    chinh = set(cb["chinh"])
    muc: List[str] = [MUC_KHOP]
    ghi: List[str] = []
    thieu_chinh = [nguon[i]["noi"] for i, t in token.items() if chinh and not chinh <= t]
    if thieu_chinh:
        muc.append(MUC_LECH_CUNG)
        ghi.append(f"chuẩn chính {'/'.join(sorted(chinh))} (theo thiết kế {code}) thiếu ở: " + "; ".join(thieu_chinh))
    da_khai = set().union(*token.values()) - chinh
    if cb["pi_khai"]:
        mong = set(cb["mo_rong"])
        for i, t in token.items():
            lech = sorted((mong - t) | ((t - chinh) - mong))
            if lech:
                muc.append(MUC_LECH_MEM)
                ghi.append(f"{nguon[i]['noi']} lệch danh sách PI khai ({', '.join(sorted(mong)) or 'không mở rộng'}): "
                           + ", ".join(lech))
    else:
        for i, t in token.items():
            thieu = sorted(da_khai - t)
            if thieu:
                muc.append(MUC_LECH_MEM)
                ghi.append(f"{nguon[i]['noi']} thiếu {', '.join(thieu)} (nơi khác đã ghi)")
        chua_ai_ghi = [c for c in cb["mo_rong"] if c not in da_khai]
        if chua_ai_ghi:
            muc.append(MUC_CAN_XEM)
            ghi.append("nguồn dữ liệu đòi " + ", ".join(f"{c} ({cb['nguon'].get(c, '')})" for c in chua_ai_ghi)
                       + " nhưng chưa tài liệu nào ghi")
        dc = unicodedata.normalize("NFC", _doc_text(out_dir / f"DE_CUONG_NOP_HOI_DONG_{study}.md"))
        bo_qua = {m.group(1).upper() for m in _KHONG_AP_DUNG_CHUAN.finditer(dc)}
        for c, ly in cb["can_xem"]:
            if c not in da_khai and c not in bo_qua:
                muc.append(MUC_CAN_XEM)
                ghi.append(f"cân nhắc {c}: {ly}")
    m = _muc_cao_nhat(muc)
    if m == MUC_KHOP:
        return _ket("chuan_bao_cao", ten, nguon, MUC_KHOP,
                    f"{len(nguon)} nơi cùng khai {cb['chuoi'] or ', '.join(sorted(chinh | da_khai))}")
    return _ket("chuan_bao_cao", ten, nguon, m, "; ".join(ghi))


def _truc_mo_ta_thiet_ke(out_dir: Path, study: str, meta: Dict[str, Any], sap_text: str) -> Optional[Dict[str, Any]]:
    """Mô tả thiết kế nhất quán: (TK-01) cắt ngang có mục tiêu phân tích ⇒ mọi nhãn ghi «có phân tích» (CẦN XEM nếu
    không); (TK-02) thu mới ↔ G2 tuyển mới tiến cứu, chỉ dữ liệu có sẵn ↔ G2 dữ liệu thứ cấp hồi cứu (ngược ⇒ LỆCH CỨNG:
    sai lộ trình đồng thuận/đạo đức); (TK-03) phiên bản ở tiêu đề SAP = dòng cuối bảng lịch sử (lệch ⇒ LỆCH MỀM: G10 in
    phiên bản từ tiêu đề)."""
    import skill_standards as SK  # noqa: PLC0415

    g1m = _gp(meta, "G1")
    code = SK.canonical_design_code(_thiet_ke_dang_dung(out_dir, meta))
    if not code:
        return None
    ten = "Mô tả thiết kế (nhãn theo mục tiêu · tuyển mẫu ↔ thu thập · phiên bản SAP)"
    nguon: List[Dict[str, Any]] = []
    muc: List[str] = []
    ghi: List[str] = []
    # TK-01
    import bien_the_thiet_ke as BTTK  # noqa: PLC0415

    # 05/12/2026: biến thể có nhãn riêng (ITS trên mã chuỗi cắt ngang) — nhãn G1 là của biến thể, không phải «cắt ngang
    # có phân tích» (run_g1_auto._ap_chuan_bao_cao_de_tai) ⇒ không đòi chữ «có phân tích»
    if code == "cross_sectional" and SK.co_muc_tieu_phan_tich(g1m.get("objectives")) and not BTTK.nhan_thiet_ke(meta):
        g1 = _doc_json(out_dir / "G1_checkpoint.json").get("design")
        trds15 = _mo_repr(_trds(out_dir, study).get("15"))
        nhan = [("G1", "G1_checkpoint.design.primary", g1.get("primary") if isinstance(g1, dict) else None),
                ("G2", "gói đạo đức «| Thiết kế |»",
                 _dong_dau(_DONG_THIET_KE_BANG, _doc_text(out_dir / f"G2_A3_ETHICS_PACKAGE_{study}.md"))),
                ("G2", "đăng ký TRDS mục 15 (description)",
                 trds15.get("description") if isinstance(trds15, dict) else None),
                ("G4", "SAP «| Thiết kế |»", (_nd_sap(sap_text).get("dong_khai") or {}).get("thiet_ke_bang")),
                ("G10", "đề cương thống nhất G10 «Thiết kế (tự động từ G1)»",
                 _dong_dau(_DONG_THIET_KE_G10, _doc_text(out_dir / f"DE_CUONG_THONG_NHAT_{study}.md")))]
        dc = unicodedata.normalize("NFC", _doc_text(out_dir / f"DE_CUONG_NOP_HOI_DONG_{study}.md"))
        cum = [m.group(0) for m in _CUM_CAT_NGANG_DC.finditer(dc)]
        if cum:
            nhan.append(("G10", "đề cương nộp (cụm «nghiên cứu … cắt ngang …»)",
                         next((c for c in cum if _CO_PHAN_TICH.search(c)), cum[0])))
        thieu = []
        for c, n, v in nhan:
            if isinstance(v, str) and v.strip():
                nguon.append({"cong": c, "noi": n, "gia_tri": v.strip()})
                if not _CO_PHAN_TICH.search(v):
                    thieu.append(n)
        if thieu:
            muc.append(MUC_CAN_XEM)
            ghi.append("đề tài có mục tiêu PHÂN TÍCH nhưng nhãn thiết kế chưa ghi «có phân tích» ở: "
                       + "; ".join(thieu))
        elif nguon:
            muc.append(MUC_KHOP)
    # TK-02
    nd = SK.nguon_du_lieu(g1m.get("data_collection_method"))
    che_do = _gp(meta, "G2").get("recruitment_mode")
    if nd["co_thong_tin"] and _co_that(che_do):
        nguon.append({"cong": "G2", "noi": "gate_params.G2.recruitment_mode", "gia_tri": che_do})
        if nd["thu_moi"] and che_do == "RETROSPECTIVE_SECONDARY_DATA":
            muc.append(MUC_LECH_CUNG)
            ghi.append("G1 thu MỚI từ người tham gia nhưng G2 khai dữ liệu thứ cấp hồi cứu — sai lộ trình đồng thuận")
        elif not nd["thu_moi"] and nd["thuong_quy"] and che_do == "PROSPECTIVE_NEW_PARTICIPANTS":
            muc.append(MUC_LECH_CUNG)
            ghi.append("G1 chỉ dùng dữ liệu có sẵn nhưng G2 khai tuyển mới tiến cứu — sai lộ trình đồng thuận")
        else:
            muc.append(MUC_KHOP)
    # TK-03
    if sap_text:
        dk = _nd_sap(sap_text).get("dong_khai") or {}
        tieu_de, ls = dk.get("phien_ban_tieu_de"), list(dk.get("phien_ban_lich_su") or [])
        if tieu_de and ls:
            nguon.append({"cong": "G4", "noi": "SAP tiêu đề «Phiên bản SAP» / dòng cuối bảng lịch sử",
                          "gia_tri": f"{tieu_de} / {ls[-1]}"})
            if tieu_de != ls[-1]:
                muc.append(MUC_LECH_MEM)
                ghi.append(f"tiêu đề SAP ghi phiên bản {tieu_de} nhưng bảng lịch sử đã tới {ls[-1]} — G10 in phiên bản "
                           "theo tiêu đề")
            else:
                muc.append(MUC_KHOP)
        # 22/12/2026 (C1a, L6): bảng thông tin và chứng chỉ khoá — bản được ký — cũng phải cùng số phiên bản; bản kế
        # hoạch phân tích tách riêng nộp Hội đồng phải là đúng phiên bản SAP đang có.
        # Đọc thẳng tệp SAP: `sap_text` ở đề tài đã lập hợp đồng là NỘI DUNG HỢP ĐỒNG (dict), không phải văn bản.
        van_sap = _doc_text(out_dir / f"G4_A5_SAP_FINAL_{study}.md")
        lech_khac = [x for x in HD.lech_phien_ban(van_sap) if "lịch sử" not in x]
        kh = _dong_dau(HD.PHIEN_BAN_BANG, _doc_text(out_dir / f"KE_HOACH_PHAN_TICH_THONG_KE_{study}.md"))
        if tieu_de and kh:
            nguon.append({"cong": "G4", "noi": "kế hoạch phân tích thống kê nộp Hội đồng «Phiên bản»", "gia_tri": kh})
            if kh != tieu_de:
                lech_khac.append(f"kế hoạch phân tích thống kê nộp Hội đồng ghi phiên bản {kh}, tiêu đề SAP ghi "
                                 f"{tieu_de}")
        if lech_khac:
            muc.append(MUC_LECH_MEM)
            ghi.extend(lech_khac)
    if not muc:
        return _ket("mo_ta_thiet_ke", ten, nguon, MUC_CHUA_DU, "chưa đủ nguồn để so")
    m = _muc_cao_nhat(muc)
    return _ket("mo_ta_thiet_ke", ten, nguon, m,
                "; ".join(ghi) if ghi else "nhãn, tuyển mẫu ↔ thu thập và phiên bản SAP nhất quán")


def _truc_kiem_soat_sai_lech(out_dir: Path, study: str, meta: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Bảng kiểm soát sai lệch G1 ↔ phân tích SAP (`doi_chieu_sai_lech_sap.kiem`, SL-01…SL-10). Chưa có bảng ⇒ CHƯA ĐỦ
    ĐỂ
    SO; có lỗi (G1 hứa phân tích SAP không có) ⇒ LỆCH MỀM; chỉ cảnh báo ⇒ CẦN XEM. G1 chưa có bảng sai lệch ⇒ None."""
    import doi_chieu_sai_lech_sap as DSL  # noqa: PLC0415

    kq = DSL.kiem(out_dir, study, meta=meta)
    if kq.get("khong_ap_dung"):
        return None
    ten = "Kiểm soát sai lệch G1 ↔ phân tích SAP"
    nguon = [{"cong": "G1–G4", "noi": DSL.TEP, "gia_tri": kq.get("tom_tat")}]
    loi = [f"{x['ma']}: {x['noi_dung']}" for x in kq.get("loi") or []]
    cb = [f"{x['ma']}: {x['noi_dung']}" for x in kq.get("canh_bao") or []]
    if kq.get("trang_thai") in (DSL.TRANG_THAI_KHONG_CO, DSL.TRANG_THAI_KHONG_DO):
        return _ket("kiem_soat_sai_lech", ten, nguon, MUC_CHUA_DU, kq.get("tom_tat") or "chưa đối chiếu")
    if loi:
        return _ket("kiem_soat_sai_lech", ten, nguon, MUC_LECH_MEM, "; ".join(loi[:5]))
    if cb:
        return _ket("kiem_soat_sai_lech", ten, nguon, MUC_CAN_XEM, "; ".join(cb[:5]))
    return _ket("kiem_soat_sai_lech", ten, nguon, MUC_KHOP, kq.get("tom_tat") or "đạt")


# ─────────────── GIAI ĐOẠN 5 «CÔNG CỤ & PHƯƠNG PHÁP THU THẬP» (15/11/2026) ───────────────
# Kiểm tay: (1) đề cương nộp C1a + phiếu thông tin G2 hứa «nhập kép», «hủy bảng đối chiếu trong 30 ngày», «lưu 2 năm»,
# «hai người ngoài khoa mã hoá câu hỏi mở» nhưng DMP G5 chỉ có khuôn chung; (2) khối COSMIN của A2 ghi «[CẦN … CVI]»
# trong khi đề cương 4.5 đã có CVI, EFA/CFA, Cronbach. Trục `cong_cu_tu_dien` cũ chỉ so phiếu ↔ từ điển nhập liệu.
def _truc_quy_trinh_du_lieu(out_dir: Path, study: str, meta: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Quy trình thu thập/nhập liệu/lưu trữ đã chốt ↔ đề cương ↔ G2 ↔ DMP G5 (`quy_trinh_du_lieu.kiem`, QT-01…QT-09).
    Số năm lưu trữ/số ngày hủy bảng nối mâu thuẫn ⇒ LỆCH CỨNG (hứa với người tham gia khác nhau); tài liệu không mang
    quyết định ⇒ LỆCH MỀM; quyết định còn chờ PI ⇒ CẦN XEM; chưa có bảng ⇒ CHƯA ĐỦ ĐỂ SO. Chưa chốt G1 ⇒ None."""
    import quy_trinh_du_lieu as QTD  # noqa: PLC0415

    if not _co_that(_gp(meta, "G1").get("data_collection_method")):
        return None
    kq = QTD.kiem(out_dir, study, meta=meta)
    ten = "Quy trình thu thập · nhập liệu · lưu trữ đã chốt ↔ đề cương ↔ G2 ↔ DMP G5"
    nguon = [{"cong": "G1–G5", "noi": QTD.TEP, "gia_tri": kq.get("tom_tat")}]
    if kq.get("trang_thai") == QTD.TRANG_THAI_KHONG_CO:
        return _ket("quy_trinh_du_lieu", ten, nguon, MUC_CHUA_DU, kq.get("tom_tat") or "chưa có bảng quy trình")
    if kq.get("mau_thuan"):
        return _ket("quy_trinh_du_lieu", ten, nguon, MUC_LECH_CUNG,
                    "; ".join(f"{x['ma']}: {x['noi_dung']}" for x in kq["mau_thuan"][:4]))
    if kq.get("loi"):
        return _ket("quy_trinh_du_lieu", ten, nguon, MUC_LECH_MEM,
                    "; ".join(f"{x['ma']}: {x['noi_dung']}" for x in kq["loi"][:4]))
    if kq.get("canh_bao"):
        return _ket("quy_trinh_du_lieu", ten, nguon, MUC_CAN_XEM,
                    "; ".join(f"{x['ma']}: {x['noi_dung']}" for x in kq["canh_bao"][:4]))
    return _ket("quy_trinh_du_lieu", ten, nguon, MUC_KHOP, kq.get("tom_tat") or "đạt")


def _truc_cong_cu_do_luong(out_dir: Path, study: str, meta: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Khối COSMIN của A2 (mô-đun «prom_tool») ↔ bảng truy nguyên dựng lại từ đề cương nộp + SAP
    (`run_g1_auto.bang_truy_nguyen_cong_cu` — COSMIN, hoặc bảng phiếu trích khi đề tài khai loai_cong_cu). A2 khác
    bảng dựng lại ⇒ CẦN XEM (dựng lại G1); còn ô «[CẦN …]» ⇒ CẦN XEM (đề cương
    chưa nói tới đặc tính đó); khớp và không còn ô trống ⇒ KHỚP. Đề tài không có cấu phần công cụ đo ⇒ None."""
    import run_g1_auto as G1A  # noqa: PLC0415

    if "prom_tool" not in G1A.mo_dun_chuyen_biet(str(meta.get("topic") or study), meta, out_dir):
        return None
    ten = "Công cụ đo lường (COSMIN) ở A2 ↔ đề cương nộp ↔ SAP"
    # THÊM 08/12/2026: phiếu trích hồ sơ (gate_params.G1.loai_cong_cu) dựng bảng ba câu hỏi đo lường (CVI · trích thử ·
    # tin cậy giữa người trích — GRRAS) thay cho COSMIN — cùng hàm với A2 để hai bên không lệch.
    try:
        pt = G1A.loai_cong_cu_g1(out_dir) == "phieu_trich"
    except ValueError as exc:
        return _ket("cong_cu_do_luong", ten, [], MUC_CAN_XEM, f"khai loại công cụ không hợp lệ: {exc}")
    if pt:
        ten = "Phiếu trích hồ sơ (CVI · trích thử · tin cậy giữa người trích — GRRAS) ở A2 ↔ đề cương nộp ↔ SAP"
    bang = G1A.bang_truy_nguyen_cong_cu(out_dir, study)
    if bang is None:
        return _ket("cong_cu_do_luong", ten, [], MUC_CHUA_DU, "chưa có đề cương nộp để truy nguyên đặc tính đo lường")
    a2 = unicodedata.normalize("NFC", _doc_text(out_dir / f"G1_A2_PROTOCOL_DESIGN_{study}.md"))
    nguon = [{"cong": "G1", "noi": "A2 PHẦN 8 — MÔ-ĐUN " + ("PHIẾU TRÍCH" if pt else "COSMIN"),
              "gia_tri": f"{len(bang)} đặc tính"}]
    thieu = [d for d in bang if d not in a2]
    con_can = [d.split(":")[0].lstrip("- ") for d in bang if "[CẦN" in d]
    if thieu:
        return _ket("cong_cu_do_luong", ten, nguon, MUC_CAN_XEM,
                    f"A2 chưa mang bảng truy nguyên {'phiếu trích' if pt else 'COSMIN'} mới ({len(thieu)}/{len(bang)} "
                    "dòng khác) — dựng lại G1 (`run_g1_auto.py --khong-tra-pubmed`)")
    if con_can:
        return _ket("cong_cu_do_luong", ten, nguon, MUC_CAN_XEM,
                    "đề cương chưa nói tới: " + "; ".join(con_can)
                    + " — nhóm nghiên cứu bổ sung hoặc ghi «không áp dụng»")
    return _ket("cong_cu_do_luong", ten, nguon, MUC_KHOP,
                f"{len(bang)} đặc tính đều truy nguyên được về đề cương/SAP hoặc ghi rõ ngoài phạm vi")


# ─────────────── GIAI ĐOẠN 6 «VIẾT ĐỀ CƯƠNG» (15/11/2026) ───────────────
# Kiểm tay C1a: bìa đề cương nộp không ghi phiên bản/ngày (G1/G2 khai protocol_version 1.0; phiếu đồng ý có «Phiên bản
# 1.0, ngày …»); đề cương trỏ «kế hoạch phân tích … phiên bản 1.4» khi SAP đã là 1.5. kiem_de_cuong_nop_hoi_dong (K1–K7)
# chỉ kiểm HÌNH THỨC (đủ chương, Word khớp md, ký hiệu nội bộ, N, PMID, PII) — không đối chiếu phiên bản/thời gian/
# kinh phí.
_PB_SO = r"([0-9]+(?:\.[0-9]+)*)"
_PB_BIA = re.compile(r"[Pp]hiên bản(?:\s+đề cương)?\s*:?\**\s*" + _PB_SO)
_PB_TRONG_DONG = re.compile(r"phiên bản\s*" + _PB_SO, re.I)
_THANG_NAM = re.compile(r"(?:tháng\s*)?(\d{1,2})/(20\d{2})")


def _so_phien_ban(s: str) -> Tuple[int, ...]:
    return tuple(int(x) for x in s.split(".") if x.isdigit())


def _bang_hai_cot(van_ban: str, nhan: str) -> Optional[str]:
    m = re.search(r"^\|\s*" + re.escape(nhan) + r"\s*\|([^|\n]*)\|", van_ban, re.M)
    return m.group(1).strip() if m else None


def _bang_sau(van_ban: str, moc: str) -> str:
    """Bảng markdown ĐẦU TIÊN sau dòng chứa `moc` (các dòng «|…» liền nhau) — không tràn sang bảng của mục sau."""
    i = van_ban.find(moc)
    if i < 0:
        return ""
    dong, trong_bang = [], False
    for d in van_ban[i:].splitlines()[1:]:
        if d.lstrip().startswith("|"):
            dong.append(d)
            trong_bang = True
        elif trong_bang:
            break
    return "\n".join(dong)


def _truc_de_cuong_nop(out_dir: Path, study: str, meta: Dict[str, Any], sap_text: str) -> Optional[Dict[str, Any]]:
    """Đề cương nộp ↔ quyết định đã chốt: (DC-01) bìa ghi phiên bản = protocol_version G1/G2; (DC-02) phiên bản kế hoạch
    phân tích được đề cương trích = phiên bản ở tiêu đề SAP; (DC-03) phiên bản phiếu thông tin/đồng ý ở phụ lục = G2
    icf_version; (DC-04) «Thời gian thực hiện» = G1 study_period; (DC-05) khoản chi bảng kinh phí = G1 budget; (DC-06)
    SAP khai Firth + KTC bootstrap theo cụm thì đề cương không còn ghi Firth với KTC hợp lý phạt. Thiếu/lệch
    phiên bản, thời gian, cách tính KTC Firth ⇒ LỆCH MỀM; khoản chi khác ⇒ CẦN XEM. Chưa có đề cương nộp ⇒ CHƯA ĐỦ ĐỂ
    SO."""
    dc = unicodedata.normalize("NFC", _doc_text(out_dir / f"DE_CUONG_NOP_HOI_DONG_{study}.md"))
    ten = "Đề cương nộp ↔ phiên bản · SAP · phiếu đồng ý · thời gian · kinh phí đã chốt"
    if not dc.strip():
        return _ket("de_cuong_nop", ten, [], MUC_CHUA_DU, "chưa có đề cương nộp Hội đồng")
    g1, g2 = _gp(meta, "G1"), _gp(meta, "G2")
    nguon: List[Dict[str, Any]] = []
    muc: List[str] = [MUC_KHOP]
    ghi: List[str] = []
    # DC-01
    bia_dong = []
    for d in dc.splitlines()[:40]:  # bìa = trước đường kẻ «---» đầu tiên; bỏ dòng nói về SAP/phiếu
        if d.strip() == "---":
            break
        if not re.search(r"kế hoạch phân tích|phiếu", d, re.I):
            bia_dong.append(d)
    m = _PB_BIA.search("\n".join(bia_dong))
    pv = {c: str(v).strip() for c, v in (("G1", g1.get("protocol_version")), ("G2", g2.get("protocol_version")))
          if _co_that(v)}
    nguon.append({"cong": "G10", "noi": "bìa đề cương nộp «Phiên bản»", "gia_tri": m.group(1) if m else None})
    if not m:
        muc.append(MUC_LECH_MEM)
        ghi.append("bìa đề cương chưa ghi phiên bản/ngày (Hội đồng đòi trên mọi tài liệu nộp)"
                   + (f"; G1/G2 khai {', '.join(sorted(set(pv.values())))}" if pv else ""))
    elif pv and any(_so_phien_ban(v) != _so_phien_ban(m.group(1)) for v in pv.values()):
        muc.append(MUC_LECH_MEM)
        ghi.append(f"bìa ghi phiên bản {m.group(1)} nhưng " + ", ".join(f"{c} khai {v}" for c, v in pv.items()))
    # DC-02
    pb_sap = (_nd_sap(sap_text).get("dong_khai") or {}).get("phien_ban_tieu_de") if sap_text else None
    trich = [x for d in dc.splitlines() if re.search(r"kế hoạch phân tích", d, re.I)
             for x in _PB_TRONG_DONG.findall(d)]
    if pb_sap and trich:
        cao = max(trich, key=_so_phien_ban)
        nguon.append({"cong": "G4", "noi": "đề cương trích phiên bản kế hoạch phân tích / tiêu đề SAP",
                      "gia_tri": f"{cao} / {pb_sap}"})
        if _so_phien_ban(cao) != _so_phien_ban(pb_sap):
            muc.append(MUC_LECH_MEM)
            ghi.append(f"đề cương trích kế hoạch phân tích phiên bản {cao}, SAP hiện là {pb_sap} — sửa đề cương "
                       "sau khi "
                       "thống kê viên ký phiên bản SAP hiện hành")
    # DC-03
    i_icf = max(dc.find("ĐỒNG Ý THAM GIA"), dc.find("PHIẾU ĐỒNG Ý"))
    icf_dc = _PB_TRONG_DONG.findall(dc[i_icf:i_icf + 1500]) if i_icf >= 0 else []
    if icf_dc and _co_that(g2.get("icf_version")):
        nguon.append({"cong": "G2", "noi": "phụ lục phiếu đồng ý «Phiên bản» / G2 icf_version",
                      "gia_tri": f"{icf_dc[0]} / {g2.get('icf_version')}"})
        if _so_phien_ban(icf_dc[0]) != _so_phien_ban(str(g2.get("icf_version"))):
            muc.append(MUC_LECH_MEM)
            ghi.append(f"phụ lục phiếu đồng ý ghi phiên bản {icf_dc[0]}, G2 khai icf_version {g2.get('icf_version')}")
    # DC-04
    tg = _bang_hai_cot(dc, "Thời gian thực hiện")
    if tg and _co_that(g1.get("study_period")):
        a, b = _THANG_NAM.findall(tg)[:2], _THANG_NAM.findall(str(g1.get("study_period")))[:2]
        nguon.append({"cong": "G1", "noi": "«Thời gian thực hiện» đề cương / G1 study_period", "gia_tri": tg})
        if a and b and [(int(t), n) for t, n in a] != [(int(t), n) for t, n in b]:
            muc.append(MUC_LECH_MEM)
            ghi.append(f"thời gian thực hiện ở đề cương «{tg}» khác G1 study_period")
    # DC-05
    ngan = g1.get("budget")
    if isinstance(ngan, list) and ngan:
        khoan_dc = {re.sub(r"\s+", " ", r.group(1)).strip().casefold()
                    for r in re.finditer(r"^\|\s*\d+\s*\|([^|\n]+)\|", _bang_sau(dc, "Dự trù kinh phí"), re.M)}
        khoan_g1 = {re.sub(r"\s+", " ", str(x.get("nhom", ""))).strip().casefold() for x in ngan if isinstance(x, dict)}
        if khoan_dc:
            lech = sorted(khoan_g1 ^ khoan_dc)
            nguon.append({"cong": "G1", "noi": "khoản chi bảng kinh phí đề cương / G1 budget",
                          "gia_tri": f"{len(khoan_dc)} / {len(khoan_g1)}"})
            if lech:
                muc.append(MUC_CAN_XEM)
                ghi.append(f"{len(lech)} khoản chi chỉ có ở một bên (đề cương ↔ G1 budget): " + "; ".join(lech[:3]))
    # DC-06 (30/11/2026, C1a): SAP §5 khai Firth + KTC bootstrap theo cụm mà đề cương nộp còn ghi Firth với KTC hợp lý
    # phạt (coi người bệnh độc lập) ⇒ Hội đồng duyệt một cách tính, G6 chạy cách khác.
    if (_nd_sap(sap_text).get("bien_co_hiem") or {}).get("phuong_phap") == "firth_bootstrap_cum":
        trai = HD.dong_firth_ktc_phat(dc)
        nguon.append({"cong": "G4", "noi": "SAP §5 biến cố hiếm / đề cương nộp", "gia_tri":
                      "Firth + KTC bootstrap theo cụm" + (f" / dòng {trai[0]} ghi KTC hợp lý phạt" if trai else "")})
        if trai:
            muc.append(MUC_LECH_MEM)
            ghi.append(f"đề cương nộp (dòng {', '.join(map(str, trai[:5]))}) ghi KTC hợp lý phạt cho mô hình Firth, "
                       "SAP §5 khai KTC bootstrap theo cụm — sửa đề cương theo SAP")
    m_cao = _muc_cao_nhat(muc)
    return _ket("de_cuong_nop", ten, nguon, m_cao,
                "; ".join(ghi) if ghi else "phiên bản, kế hoạch phân tích, phiếu đồng ý, thời gian, kinh phí khớp")


# ─────────────── GIAI ĐOẠN 7 «PHÂN TÍCH SỐ LIỆU» — độ sẵn sàng (15/11/2026) ───────────────
# Kiểm tay: đặc tả máy đọc G6 (`G6_DAC_TA_SAP.json`) của C1a/BTM soạn trên SAP cũ (SHA khác) và THIẾU các phân tích SAP
# mới bổ sung (C1a: đáp ứng/người từ chối, đặc tính đo lường, thăm dò kỳ vọng; BTM: so sánh nhóm 1 lượt khám) — chưa
# trục nào đo; `chay_sap_g6 kiem` chỉ báo «đặc tả cũ» khi có người chạy, không nói thiếu phân tích nào.
def _khau_sua_dac_ta(out_dir: Path) -> str:
    """Khâu có agent phải sửa đặc tả phân tích còn lỗi. SAP chưa khoá ⇒ G4: lỗi có thể nằm ở chính câu SAP, còn sửa được
    trước khi ký. SAP đã khoá ⇒ G6: tệp đặc tả thuộc gói G6, sửa nó không phá khoá G4 nên không được báo khoá G4 hỏng.
    «Đã khoá» là có trong sổ khoá: chữ ký lấy bằng lệnh ký rời không hề qua phép kiểm này. Đang mở lại bởi CAPA hoặc
    không đọc được sổ ⇒ G4 (chiều chặn)."""
    import so_khoa as K  # noqa: PLC0415

    try:
        muc = (K.doc_so(Path(out_dir) / "qms").get("cong") or {}).get("G4")
        khoa = bool(muc) and not muc.get("mo_boi_capa")
    except Exception:  # noqa: BLE001 — sổ khoá hỏng: không đoán là «đã khoá»
        khoa = False
    return "G6" if khoa else "G4"


def _truc_dac_ta_phan_tich(out_dir: Path, study: str, sap_text: str) -> Optional[Dict[str, Any]]:
    """SAP ↔ đặc tả phân tích G6 HAI CHIỀU (`chay_sap_g6.kiem_dac_ta` + `kiem_phu_sap`): SHA SAP lệch, cụm neo không còn
    trong SAP, phân tích SAP bắt buộc chưa vào đặc tả ⇒ LỆCH MỀM; mục chưa neo hoặc đặc tả chưa được thống kê viên/PI
    duyệt ⇒ CẦN XEM; chưa có SAP ⇒ None; có SAP mà chưa có đặc tả ⇒ CHƯA ĐỦ ĐỂ SO.

    Đặc tả còn lỗi thì khai luôn khâu có agent phải sửa (`khau_xu_ly`, 27/12/2026): tệp đặc tả dùng từ G4 tới G6 nên
    «khâu muộn nhất đã ghi» là G6, và lệch mềm bị đọc thành «chờ chủ nhiệm»; đặc tả C1a còn 20 lỗi mà G4 vẫn báo đủ
    chuẩn để ký."""
    import chay_sap_g6 as CSG6  # noqa: PLC0415

    if not sap_text:
        return None
    ten = "SAP ↔ đặc tả phân tích G6 (đủ phân tích, neo vào SAP, đúng phiên bản)"
    p = out_dir / CSG6.TEP_DAC_TA
    if not p.is_file():
        return _ket("dac_ta_phan_tich", ten, [], MUC_CHUA_DU, f"chưa có {CSG6.TEP_DAC_TA}")
    try:
        k = CSG6.kiem_dac_ta(out_dir, json.loads(p.read_text(encoding="utf-8")))
    except (OSError, ImportError) as e:
        return _ket("dac_ta_phan_tich", ten, [], MUC_CHUA_DU, f"không đọc được đặc tả: {type(e).__name__}")
    except Exception as e:  # noqa: BLE001 — có tệp mà phép kiểm sập là đặc tả hỏng, không phải «chưa có gì để so»
        sap = f"phép kiểm dừng giữa chừng ({type(e).__name__}: {str(e)[:90]}); tệp hỏng hoặc có ô khai sai kiểu"
        k = {"loi": [sap], "phan_tich": [], "duyet": "chưa đọc được", "sap_khop": "chưa đọc được"}
    nguon = [{"cong": "G4–G6", "noi": CSG6.TEP_DAC_TA,
              "gia_tri": f"{len(k['phan_tich'])} phân tích · duyệt: {k['duyet']} · SAP khớp: {k['sap_khop']}"}]
    if k["loi"]:
        ghi_chu = f"{len(k['loi'])} lỗi: " + "; ".join(k["loi"][:4])
        return {**_ket("dac_ta_phan_tich", ten, nguon, MUC_LECH_MEM, ghi_chu),
                "khau_xu_ly": _khau_sua_dac_ta(out_dir)}
    if k["canh_bao"]:
        return _ket("dac_ta_phan_tich", ten, nguon, MUC_CAN_XEM, "; ".join(k["canh_bao"][:3]))
    return _ket("dac_ta_phan_tich", ten, nguon, MUC_KHOP,
                f"{len(k['phan_tich'])} phân tích đều neo vào SAP hiện tại, phủ đủ, đã duyệt")


#: thiết kế không tuyển người tham gia: khoảng thời gian ở G1 là khoảng tra cứu hoặc khoảng của hồ sơ
_KHONG_TUYEN_NGUOI = frozenset({"sr_ma", "systematic_review", "case_report"})
#: thử nghiệm mà nhánh của sổ sàng lọc không phải nhóm phân bổ từng người (cụm chuyển theo bậc, chu kỳ của một người)
_PHAN_BO_KHONG_THEO_NGUOI = frozenset({"stepped_wedge", "n_of_1"})


def _so_nguoi_phan_bo(out_dir: Path, study: str) -> Dict[str, int]:
    """{nhánh: số người được phân bổ} = hộp chính ĐẦU của mỗi nhánh trong `SO_DO_LUONG_<mã>.csv`; {} khi chưa có sổ, còn
    ô trống, hoặc số học của sổ chưa khớp (bộ kiểm sơ đồ luồng báo riêng)."""
    import csv  # noqa: PLC0415

    p = out_dir / f"SO_DO_LUONG_{study}.csv"
    if not p.is_file():
        return {}
    with p.open(encoding="utf-8-sig", newline="") as f:
        dong = [{k: (v or "") for k, v in r.items() if k} for r in csv.DictReader(f)]
    if not dong or any(not str(r.get("n") or "").strip() for r in dong):
        return {}
    import bieu_do_bao_cao as BB  # noqa: PLC0415 — chỉ nạp khi có sổ

    k = BB.kiem_so_hoc_luong(dong)
    dau = {t: next((b["n"] for b in ds if b["loai"] == "chinh"), None) for t, ds in k["nhanh"].items() if t}
    return dau if not k["loi"] and len(dau) >= 2 and all(isinstance(n, int) for n in dau.values()) else {}


def _truc_phan_bo_ngau_nhien(out_dir: Path, study: str, meta: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Số người phân bổ mỗi nhóm có THỂ xảy ra với khối hoán vị đã khai không (29/12/2026).

    Hồ sơ thi có 100 người so với 118 người trong khi đề cương khai khối 4 tới 6, tỷ lệ 1:1, là cách phân bổ chỉ cho
    chênh nhiều nhất 3 người; mười một cổng và mọi agent đều bỏ qua. Không thể xảy ra thì hoặc số ở sổ sàng lọc sai,
    hoặc cách phân bổ khai thiếu (phân tầng), hoặc danh sách không được tuân thủ: chủ nhiệm phải nói rõ là cái nào ⇒
    LỆCH MỀM. Không khai khối, hoặc chưa có sổ sàng lọc ⇒ None (chưa có gì để so)."""
    import bien_the_thiet_ke as BTTK  # noqa: PLC0415
    import khung_de_tai as KDT  # noqa: PLC0415

    ma, ten = "phan_bo_ngau_nhien", "Số người phân bổ mỗi nhóm ↔ khối hoán vị đã khai"
    if (_thiet_ke_dang_dung(out_dir, meta) != "rct" or BTTK.ngau_nhien_theo_cum(meta)
            or BTTK.khoi(meta).get("ma") in _PHAN_BO_KHONG_THEO_NGUOI):
        return None
    ds = meta.get("design_specific") if isinstance(meta.get("design_specific"), dict) else {}
    khai = [str(v).strip().rstrip(".") for v in (_gp(meta, "G1").get("randomisation"), meta.get("randomization_type"),
                                                 ds.get("randomization_type")) if isinstance(v, str) and _co_that(v)]
    kh = KDT.khoi_hoan_vi(". ".join(khai))
    so = _so_nguoi_phan_bo(out_dir, study) if kh else {}
    if not so:
        return None
    nguon = [{"cong": "G1", "noi": "randomisation", "gia_tri": khai[0][:160]},
             {"cong": "G6", "noi": f"SO_DO_LUONG_{study}.csv",
              "gia_tri": " · ".join(f"{t}: {n}" for t, n in so.items())}]
    if not kh["co"]:
        return _ket(ma, ten, nguon, MUC_CHUA_DU,
                    "lời khai có khối hoán vị mà không ghi cỡ khối (CONSORT 2025 mục 17b)")
    ty_le = kh["ty_le"] or (1,) * len(so)
    if len(ty_le) != len(so):
        return _ket(ma, ten, nguon, MUC_CHUA_DU,
                    f"tỷ lệ {':'.join(map(str, ty_le))} không cùng số nhóm với sổ sàng lọc")
    hong = [c for c in kh["co"] if c % sum(ty_le)]
    if hong:
        return _ket(ma, ten, nguon, MUC_LECH_MEM, f"khối {', '.join(map(str, hong))} người không chia được theo tỷ lệ "
                    f"{':'.join(map(str, ty_le))}: sửa cỡ khối hoặc tỷ lệ phân bổ đã khai")
    lech, tran = KDT.lech_phan_bo_theo_khoi(list(so.values()), ty_le, max(kh["co"]), kh["tang"] or 1)
    mo_ta = (f"khối lớn nhất {max(kh['co'])} người, tỷ lệ {':'.join(map(str, ty_le))}: mỗi tầng chênh nhiều nhất "
             f"{tran / (kh['tang'] or 1):g}, số thật chênh {lech:g}")
    if lech <= tran + 1e-9:
        return _ket(ma, ten, nguon, MUC_KHOP, mo_ta)
    if kh["ty_le"] is None:
        return _ket(ma, ten, nguon, MUC_CHUA_DU, mo_ta + "; lời khai chưa ghi tỷ lệ phân bổ nên chưa kết luận được")
    if kh["tang"] is None:
        can = math.ceil(lech / tran - 1e-9)
        return _ket(ma, ten, nguon, MUC_CAN_XEM, f"{mo_ta}; phải có ít nhất {can} tầng mới ra số này. Lời khai có phân "
                    "tầng mà không ghi mấy tầng: ghi số tầng ở `randomization_type`")
    return _ket(ma, ten, nguon, MUC_LECH_MEM, f"{mo_ta}: không thể xảy ra. Kiểm lại số ở sổ sàng lọc; có phân tầng thì "
                "ghi mấy tầng; có người bị xếp sai nhóm hoặc danh sách không được theo đúng thì nói rõ trong bản thảo")


def _truc_dieu_da_trinh(out_dir: Path, study: str, meta: Dict[str, Any], sap_text: str,
                        hom_nay: Optional[date] = None) -> Optional[Dict[str, Any]]:
    """Điều Hội đồng Đạo đức đã nhận ↔ các cổng sau (30/12/2026, `doi_chieu_ho_so_g2`): HD-01 định nghĩa tổn hại ở SAP
    §15 và ở kế hoạch an toàn G2; HD-02 số phê duyệt in ở hồ sơ và ở phụ lục phê duyệt; HD-03 (chỉ nghiên cứu có tuyển
    người) thời gian nghiên cứu và ngày phê duyệt. Cả ba đọc câu chữ nên cao nhất là CẦN XEM; có chỗ không đọc được thì
    CHƯA ĐỦ và nói rõ chỗ nào, không bao giờ gộp thành khớp. Chưa có gì để so ⇒ None."""
    import doi_chieu_ho_so_g2 as DHS  # noqa: PLC0415
    import g2_quality_gate as G2Q  # noqa: PLC0415
    import ve_bieu_do as VBD  # noqa: PLC0415

    nguon: List[Dict[str, Any]] = []
    xem, chua, da_so = [], [], []  # type: List[str], List[str], List[str]
    # đề tài đã lập hợp đồng SAP: `sap_text` là nội dung hợp đồng (dict), nên đọc thẳng tệp SAP
    chu_sap = sap_text if isinstance(sap_text, str) else _doc_text(out_dir / f"G4_A5_SAP_FINAL_{study}.md")
    g2_ton, sap_ton = DHS.dinh_nghia_an_toan_g2(out_dir, study), DHS.dinh_nghia_ton_hai_sap(chu_sap)
    if sap_ton and (g2_ton or (out_dir / f"G2_SAFETY_PLAN_{study}.md").is_file()):
        nguon += [{"cong": "G2", "noi": "kế hoạch an toàn mục 1", "gia_tri": g2_ton[:200]},
                  {"cong": "G4", "noi": "SAP §15 định nghĩa tổn hại", "gia_tri": sap_ton[:200]}]
        kq, ly_do = DHS.so_dinh_nghia_ton_hai(g2_ton, sap_ton) if g2_ton else ("khong_doc", "")
        if kq == "khop":
            da_so.append("định nghĩa tổn hại")
        elif kq == "khong_doc":
            chua.append("định nghĩa tổn hại (mục 1 kế hoạch an toàn còn trống, hoặc viết bằng bảng hay mục con): đọc "
                        "hai nơi cạnh nhau")
        else:
            xem.append(f"định nghĩa tổn hại: {ly_do}. SAP hẹp hơn điều Hội đồng đã nhận thì sửa SAP hoặc trình sửa "
                       "đổi; cùng nghĩa thì chép nguyên câu của G2 vào SAP")
    ct = G2Q.extract_attestation(_doc_text(out_dir / f"G2_A3_ETHICS_PACKAGE_{study}.md"))
    if _co_that(ct.get("approval_number")):
        khop, lech = DHS.so_phe_duyet_in(out_dir, study, ct, G2Q.strip_attestation)
        nguon.append({"cong": "G2", "noi": "phụ lục phê duyệt approval_number", "gia_tri": ct["approval_number"]})
        if lech:
            xem.append("số phê duyệt in khác phụ lục phê duyệt: " + "; ".join(lech[:4])
                       + ". Mở quyết định gốc, nơi nào chép sai thì sửa nơi đó, kể cả phụ lục")
        elif khop:
            da_so.append(f"số phê duyệt ({khop} chỗ in)")
        else:
            chua.append("số phê duyệt: chưa thấy tệp nào in số của Hội đồng để so")
    ky = _gp(meta, "G1").get("study_period")
    lay_ho_so = VBD.la_hoi_cuu(meta) or re.search(
        r"hồ sơ|bệnh án|cơ sở dữ liệu|trích xuất", str(_gp(meta, "G1").get("data_collection_method") or ""), re.I)
    if _co_that(ky) and not lay_ho_so and _thiet_ke_dang_dung(out_dir, meta) not in _KHONG_TUYEN_NGUOI:
        ngay = DHS.ngay_iso(_gp(meta, "G2").get("ngay_chap_thuan_lan_dau")) or DHS.ngay_iso(ct.get("approval_date"))
        kq, ly_do = DHS.tinh_trang_bat_dau(ky, ngay, hom_nay or date.today(),
                                           DHS.ngay_iso(ct.get("first_enrolment_date")))
        if ngay or kq in ("truoc_duyet", "da_qua"):
            nguon.append({"cong": "G1", "noi": "study_period", "gia_tri": ky})
            {"ok": da_so, "khong_doc": chua}.get(kq, xem).append(ly_do or "ngày bắt đầu")
    if not nguon:
        return None
    ghi = [*xem, *([f"chưa so được: {'; '.join(chua)}"] if chua else []),
           *([f"đã so và khớp: {', '.join(da_so)}"] if da_so else [])]
    return _ket("dieu_da_trinh_hoi_dong", "Điều đã trình Hội đồng Đạo đức ↔ SAP, phiếu đồng ý, bản đăng ký", nguon,
                MUC_CAN_XEM if xem else MUC_CHUA_DU if chua else MUC_KHOP, ". ".join(ghi))


def truc_chuoi(out_dir: Path, study: str, meta: Dict[str, Any], sap_text: str) -> List[Dict[str, Any]]:
    """Các trục chuỗi đầy đủ, cùng thứ tự `TRUC_CHUOI` (mỗi trục tự bắt lỗi của mình — một trục hỏng không làm mất các
    trục khác). Trục hỏng giữ nguyên MÃ (27/12/2026): trước đây nó mang mã chung «chuoi_loi», không thuộc cổng nào trong
    `TRUC_THEO_CONG`, nên không cổng nào thấy là chưa đo được."""
    td = _tu_dien(out_dir, study)
    ra: List[Dict[str, Any]] = []
    for ma, ham in zip(TRUC_CHUOI, (
                lambda: _truc_bien_de_cuong(out_dir, study), lambda: _truc_cong_cu(out_dir, study, td),
                lambda: _truc_muc_tieu(meta, sap_text), lambda: _truc_chon_mau(meta, sap_text, td),
                lambda: _truc_dac_ta(out_dir), lambda: _truc_tong_quan(out_dir, study, meta),
                lambda: _truc_tinh_lai_co_mau(out_dir, study, meta, sap_text),
                lambda: _truc_ky_thuat_chon_mau(out_dir, study, meta, sap_text),
                lambda: _truc_tai_lieu_nop(out_dir, study, meta),
                lambda: _truc_ten_de_tai(out_dir, study, meta), lambda: _truc_cau_hoi_gia_thuyet(meta),
                lambda: _truc_trich_dan(out_dir, study, meta),
                lambda: _truc_ma_tran_muc_tieu(out_dir, study, meta),
                lambda: _truc_chuan_bao_cao(out_dir, study, meta, sap_text),
                lambda: _truc_mo_ta_thiet_ke(out_dir, study, meta, sap_text),
                lambda: _truc_kiem_soat_sai_lech(out_dir, study, meta),
                lambda: _truc_quy_trinh_du_lieu(out_dir, study, meta),
                lambda: _truc_cong_cu_do_luong(out_dir, study, meta),
                lambda: _truc_de_cuong_nop(out_dir, study, meta, sap_text),
                lambda: _truc_dac_ta_phan_tich(out_dir, study, sap_text),
                lambda: _truc_muc_tieu_ho_so_g2(out_dir, study, meta),
                lambda: _truc_phan_bo_ngau_nhien(out_dir, study, meta),
                lambda: _truc_dieu_da_trinh(out_dir, study, meta, sap_text))):
        try:
            k = ham()
        except Exception as e:  # noqa: BLE001
            k = _ket(ma, f"Trục {ma} (phép đo hỏng)", [], MUC_CHUA_DU, f"{type(e).__name__}: {str(e)[:120]}")
        if k:
            ra.append(k)
    return ra


def thong_so_bat_buoc(thiet_ke: Optional[str]) -> List[str]:
    """Mã thông số G10 đòi SO ĐƯỢC theo thiết kế (chưa rõ thiết kế ⇒ đòi đủ cả ba — cố ý bi quan)."""
    ds = ["thiet_ke"]
    if thiet_ke not in _KHONG_CO_CO_MAU:
        ds.append("co_mau")
    if thiet_ke not in _KHONG_CO_KET_CUC:
        ds.append("ket_cuc_chinh")
    return ds


def tieu_chi_g10(ket: Dict[str, Any]) -> Tuple[str, str]:
    """(trạng thái G10 «PASS|BLOCK|REVIEW», bằng chứng ngắn) — LỆCH CỨNG chặn; LỆCH MỀM hoặc thông số BẮT BUỘC chưa đủ
    để so ⇒ giữ chờ chủ nhiệm; CẦN XEM không đổi trạng thái. Bằng chứng không chứa «|» (ô bảng Markdown)."""
    cung = [k["ten"] for k in ket["thong_so"] if k["muc"] == MUC_LECH_CUNG]
    mem = [k["ten"] for k in ket["thong_so"] if k["muc"] == MUC_LECH_MEM]
    bat_buoc = set(thong_so_bat_buoc(ket.get("thiet_ke")))
    thieu = [k["ten"] for k in ket["thong_so"] if k["ma"] in bat_buoc and k["muc"] == MUC_CHUA_DU]
    bang = "; ".join(f"{k['ma']}={k['muc']}" for k in ket["thong_so"])
    if cung:
        return "BLOCK", f"LỆCH CỨNG: {', '.join(cung)} — {bang}"
    if mem or thieu:
        phan = []
        if mem:
            phan.append(f"LỆCH MỀM (chủ nhiệm giải trình): {', '.join(mem)}")
        if thieu:
            phan.append(f"thông số bắt buộc CHƯA ĐỦ NƠI ĐỂ SO (không phải «khớp»): {', '.join(thieu)}")
        return "REVIEW", " · ".join(phan) + f" — {bang}"
    return "PASS", bang


def ket_luan_trung_thuc(ket: Dict[str, Any]) -> str:
    """Một câu kết luận KHÔNG được đọc «PASS» thành «đồng bộ hoàn toàn» (15/11/2026).

    Bác sĩ 15/11/2026: «Hệ thống … đã kết luận về tính hoàn thiện nhưng kiểm lại thì không đạt được sự thống nhất, đồng
    bộ» — G10-AUTO-11 chỉ chặn LỆCH CỨNG và giữ LỆCH MỀM; mục CẦN XEM và CHƯA ĐỦ ĐỂ SO không đổi trạng thái cổng nên
    «PASS» vẫn đi cùng việc còn mở. Câu này buộc mọi bản in nêu đúng phần còn mở."""
    mo = [k for k in ket["thong_so"] if k["muc"] in (MUC_LECH_CUNG, MUC_LECH_MEM, MUC_CAN_XEM, MUC_CHUA_DU)]
    if not mo:
        return f"Kết luận: {len(ket['thong_so'])}/{len(ket['thong_so'])} trục khớp — trong PHẠM VI các trục đã đo."
    return (f"Kết luận: CHƯA đồng bộ hoàn toàn — còn {len(mo)}/{len(ket['thong_so'])} trục mở ("
            + ", ".join(f"{k['ma']}={k['muc']}" for k in mo) + "); trạng thái cổng G10 không thay cho việc xử lý "
            "các trục này. Không báo «hoàn thiện» khi còn trục mở.")


# ─────────────── TÔN TRỌNG KHÂU ĐANG MỞ (05/12/2026) ───────────────
# NGUYÊN TẮC TỔNG (a): «sửa đúng khâu rồi khoá» — không sửa khâu sau khi khâu trước còn mở. Kiểm toán 05/12/2026: đề tài
# BTM đang mở G1 (CAPA-20261203-01) mà bản in của công cụ này (và kiem_chi_tiet) vẫn hiện 🔴 «chạy lại hop_dong_sap
# ghi» ở G4 — mời người đọc/agent làm khâu SAU trước khâu trước (cùng họ lỗi #467 của Governor). Trục mà MỌI cổng
# nguồn có giá trị đều thuộc diện «chưa được làm tiếp»/«chưa tới lượt» (vị trí do `buoc_dang_mo.phan_tich` xếp) được
# đánh dấu `cho_khau_mo`: mức đo GIỮ NGUYÊN (lệch vẫn là lệch — không xanh giả), hợp đồng mã thoát và `tieu_chi_g10`
# KHÔNG đổi (G10-AUTO-11 vẫn chặn đúng như cũ); chỉ HÀNH ĐỘNG đổi thành «chờ khâu mở khoá rồi sinh lại». Không đọc
# được khâu đang mở ⇒ không hoãn trục nào (fail-closed về phía BÁO, không về phía im lặng).
VI_TRI_CHUA_TOI_LUOT = frozenset({"CHUA_LAM_TIEP", "CHUA_TOI_LUOT"})  # khớp hằng cùng tên của buoc_dang_mo
MUC_CO_HANH_DONG = (MUC_LECH_CUNG, MUC_LECH_MEM, MUC_CAN_XEM)
_NHAN_CONG = re.compile(r"\s*G(\d{1,2})\s*(?:[–-]\s*G(\d{1,2})\s*)?")


def cong_cua_nhan(nhan: Any) -> Optional[List[str]]:
    """Nhãn cổng của một nguồn ⇒ danh sách cổng: «G4» ⇒ [G4]; «G1–G4» ⇒ [G1, G2, G3, G4] (cả khoảng — khoảng chạm khâu
    đang mở thì trục KHÔNG được hoãn). Nhãn không phải cổng («—» của design_code, chuỗi lạ) ⇒ None."""
    m = _NHAN_CONG.fullmatch(str(nhan or ""))
    if not m:
        return None
    a = int(m.group(1))
    b = int(m.group(2)) if m.group(2) else a
    if a > b or b > 10:
        return None
    return [f"G{i}" for i in range(a, b + 1)]


def cong_cho_khau_mo(k: Dict[str, Any], vi_tri: Dict[str, str]) -> List[str]:
    """Các cổng nguồn của trục `k` nếu TẤT CẢ đều chưa tới lượt theo `vi_tri` ({cổng: vị trí của buoc_dang_mo}); ngược
    lại []. Chỉ xét trục có hành động (lệch cứng/mềm, cần xem) và chỉ nguồn có GIÁ TRỊ THẬT. Một nguồn không gắn cổng,
    một cổng không có vị trí, hoặc không có nguồn nào ⇒ [] (không hoãn — thà báo thừa còn hơn giấu lệch)."""
    if k.get("muc") not in MUC_CO_HANH_DONG or not vi_tri:
        return []
    cong: List[str] = []
    for n in k.get("nguon") or []:
        if not isinstance(n, dict) or not _co_that(n.get("gia_tri")):
            continue
        ds = cong_cua_nhan(n.get("cong"))
        if ds is None:
            return []
        cong.extend(g for g in ds if g not in cong)
    if not cong or not all(vi_tri.get(g) in VI_TRI_CHUA_TOI_LUOT for g in cong):
        return []
    return sorted(cong, key=lambda g: int(g[1:]))


def doc_khau_mo(study: str, out_dir: Path, phan_tich: Any = None) -> Dict[str, Any]:
    """Khâu đang mở của đề tài từ `buoc_dang_mo.phan_tich` (chỉ đọc; tiêm `phan_tich` được để kiểm thử). Hỏng ⇒ vị trí
    rỗng + `loi` (không hoãn trục nào). KHÔNG gọi trong `doi_chieu` — `hoi_dong_cong` dùng `doi_chieu` bên trong chính
    `buoc_dang_mo`, gọi ngược sẽ thành vòng."""
    try:
        if phan_tich is None:
            import buoc_dang_mo as BDM  # noqa: PLC0415 — import lười: tránh vòng nhập buoc_dang_mo → hoi_dong_cong → NQ

            phan_tich = BDM.phan_tich
        r = phan_tich(study, Path(out_dir))
        vi_tri = {str(c["gate"]): str(c["vi_tri"]) for c in r.get("cong") or []
                  if isinstance(c, dict) and c.get("gate") and c.get("vi_tri")}
        return {"vi_tri": vi_tri, "khau_dang_mo": r.get("khau_dang_mo"),
                "khau_can_hoan_thien": r.get("khau_can_hoan_thien"), "loi": None}
    except Exception as exc:  # noqa: BLE001 — không đọc được khâu ⇒ không hoãn, nói rõ lý do
        return {"vi_tri": {}, "khau_dang_mo": None, "khau_can_hoan_thien": None,
                "loi": f"{type(exc).__name__}: {str(exc)[:160]}"}


def gan_cho_khau_mo(ket: Dict[str, Any], km: Dict[str, Any]) -> Dict[str, Any]:
    """Gắn `cho_khau_mo` = {khau, cong} cho trục chưa tới lượt (theo `km` của `doc_khau_mo`) và tóm tắt
    `ket["khau_mo"]`.
    Không đổi `muc`, `tong` hay trạng thái G10."""
    vi_tri = km.get("vi_tri") if isinstance(km.get("vi_tri"), dict) else {}
    khau = km.get("khau_can_hoan_thien") or km.get("khau_dang_mo")
    so = 0
    for k in ket["thong_so"]:
        cho = cong_cho_khau_mo(k, vi_tri) if khau else []
        if cho:
            k["cho_khau_mo"] = {"khau": khau, "cong": cho}
            so += 1
        else:
            k.pop("cho_khau_mo", None)
    ket["khau_mo"] = {"khau_dang_mo": km.get("khau_dang_mo"), "khau_can_hoan_thien": km.get("khau_can_hoan_thien"),
                      "loi": km.get("loi"), "so_truc_cho": so}
    return ket


def mo_ta_cho_khau_mo(cho: Dict[str, Any]) -> str:
    """Một câu hành động cho trục chờ khâu mở — dùng chung cho bản in CLI, kiem_chi_tiet và Governor."""
    return (f"⏸ chưa tới lượt — chờ {cho['khau']} khoá: {', '.join(cho['cong'])} chưa được làm tiếp; sửa khi các khâu "
            "đó được sinh lại theo thứ tự, không sửa khâu sau trước (NGUYÊN TẮC TỔNG (a))")


def in_bang(ket: Dict[str, Any]) -> None:
    print(f"NHẤT QUÁN XUYÊN CỔNG — {ket['study']}")
    for k in ket["thong_so"]:
        cho = k.get("cho_khau_mo")
        print(f"  {'⏸' if cho else ''}{BIEU_TUONG[k['muc']]} {k['ten']}: {k['ghi_chu']}")
        if cho:
            print(f"      {mo_ta_cho_khau_mo(cho)}")
        if k["muc"] in (MUC_LECH_CUNG, MUC_LECH_MEM, MUC_CAN_XEM):
            for n in k["nguon"]:
                print(f"      · {n['cong']:<3} {n['noi']}: {str(n['gia_tri'])[:110]}")
    t = ket["tong"]
    print(f"  Tổng: 🔴 {t[MUC_LECH_CUNG]} lệch cứng · 🟠 {t[MUC_LECH_MEM]} lệch mềm · 🟡 {t[MUC_CAN_XEM]} cần xem · "
          f"🟢 {t[MUC_KHOP]} khớp · ⚪ {t[MUC_CHUA_DU]} chưa đủ để so")
    km = ket.get("khau_mo") or {}
    if km.get("so_truc_cho"):
        khau = km.get("khau_can_hoan_thien") or km.get("khau_dang_mo")
        print(f"  ⏸ {km['so_truc_cho']} trục (đã tính trong các mức trên) chưa tới lượt — mọi cổng nguồn sau khâu mở "
              f"{khau}: không sửa lúc này, làm khi {khau} khoá và các khâu sau được sinh lại.")
    elif km.get("loi"):
        print(f"  (không đọc được khâu đang mở — không hoãn trục nào: {km['loi']})")
    trang_thai, _ = tieu_chi_g10(ket)
    print(f"  Áp ở G10-AUTO-11: {trang_thai}")
    print("  " + ket_luan_trung_thuc(ket))
    print("Chỉ ĐỌC và BÁO — không sửa artifact, không chọn giá trị thay chủ nhiệm. Cần bác sĩ kiểm chứng.")


def _km_tu_tham_so(chuoi: str) -> Dict[str, Any]:
    """`--khau-mo-json` (Governor đã đo buoc_dang_mo — tránh đo lại): JSON {vi_tri, khau_dang_mo, khau_can_hoan_thien}.
    Hỏng ⇒ không hoãn trục nào, ghi lỗi."""
    try:
        d = json.loads(chuoi)
        if not isinstance(d, dict) or not isinstance(d.get("vi_tri", {}), dict):
            raise ValueError("cần một bảng JSON có «vi_tri» là bảng")
        return {"vi_tri": {str(g): str(v) for g, v in (d.get("vi_tri") or {}).items()},
                "khau_dang_mo": d.get("khau_dang_mo"), "khau_can_hoan_thien": d.get("khau_can_hoan_thien"),
                "loi": d.get("loi")}
    except ValueError as exc:
        return {"vi_tri": {}, "khau_dang_mo": None, "khau_can_hoan_thien": None,
                "loi": f"--khau-mo-json hỏng: {str(exc)[:120]}"}


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Đối chiếu thông số then chốt xuyên cổng G0–G10 (chỉ đọc)")
    ap.add_argument("--study", required=True)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--khau-mo-json", default=None,
                    help="vị trí khâu đã đo sẵn (JSON {vi_tri, khau_dang_mo, khau_can_hoan_thien}); vắng ⇒ tự đo "
                         "bằng buoc_dang_mo")
    a = ap.parse_args(argv)
    out_dir = BASE / "exports" / a.study
    if not (out_dir / "study_meta.json").is_file():
        print(f"KHÔNG ĐỌC ĐƯỢC: không có {out_dir}/study_meta.json", file=sys.stderr)
        return 3
    try:
        ket = doi_chieu(out_dir, a.study)
        trang_thai, _ = tieu_chi_g10(ket)
    except Exception as exc:  # noqa: BLE001 — hỏng ⇒ KHÔNG ĐO ĐƯỢC (mã 3), không bao giờ mã 0
        print(f"KHÔNG ĐO ĐƯỢC: bộ đối chiếu hỏng — {type(exc).__name__}: {exc}", file=sys.stderr)
        return 3
    km = _km_tu_tham_so(a.khau_mo_json) if a.khau_mo_json is not None else doc_khau_mo(a.study, out_dir)
    gan_cho_khau_mo(ket, km)
    if a.json:
        print(json.dumps(dict(ket, trang_thai_g10=trang_thai), ensure_ascii=False, indent=1, default=str))
    else:
        in_bang(ket)
    return {"BLOCK": 2, "REVIEW": 1}.get(trang_thai, 0)


if __name__ == "__main__":
    import moi_truong_venv as _MV  # bảo đảm Python đủ thư viện: thiếu ⇒ chạy lại bằng ~/.ebm-venv (18/11/2026)
    _MV.dam_bao_moi_truong(__file__)
    sys.exit(main())
