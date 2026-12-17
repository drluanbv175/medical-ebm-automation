#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""mo_hinh_sccs.py — phân tích CHUỖI CA TỰ ĐỐI CHỨNG (self-controlled case series, SCCS).

Vì sao (17/12/2026, loại 10/23 của phạm vi mọi loại nghiên cứu): SCCS chỉ dùng CA — người có biến cố trong một giai
đoạn quan sát định trước — và so tỷ suất biến cố trong CỬA SỔ NGUY CƠ sau phơi nhiễm với tỷ suất ở mọi thời gian còn lại
của CHÍNH người đó (thời gian đối chứng). Phương pháp dẫn từ mô hình thuần tập Poisson bằng cách lấy điều kiện theo việc
biến cố đã xảy ra và theo lịch sử phơi nhiễm (Farrington 1995, Biometrics 51:228–35, PMID 7766778); suy luận nằm trong
từng người nên ảnh hưởng của đặc điểm không đổi theo thời gian tự triệt tiêu trong khung tỷ suất tỷ lệ (Whitaker và cs.
2006, Stat Med 25:1768–97, PMID 16220518, doi:10.1002/sim.2302). Nhánh thuần tập thường của G6 (Cox/Poisson giữa người)
không dùng được: mọi người trong mẫu đều là ca — không có người «không biến cố» để so.

Dữ liệu: MỘT dòng mỗi ca, đơn vị NGÀY nguyên, đánh số từ ngày đầu của giai đoạn quan sát (ngày 1):
  quan_sat   độ dài giai đoạn quan sát T (nguyên ≥ 1) — định trước, KHÔNG phụ thuộc biến cố;
  bien_co    ngày xảy ra biến cố d (nguyên, 1 ≤ d ≤ T) — biến cố đầu tiên trong giai đoạn quan sát;
  phoi_nhiem ngày bắt đầu phơi nhiễm e (nguyên; để trống = không phơi nhiễm trong giai đoạn quan sát).
Cửa sổ nguy cơ = các ngày e + a … e + b (0 ≤ a ≤ b, khai ở SAP/G1), cắt theo [1, T]. Tuỳ chọn cửa sổ TRƯỚC phơi nhiễm
w ngày (e − w … e − 1) ước lượng thành tham số riêng — dùng khi phơi nhiễm có thể bị hoãn hay bị thúc đẩy vì biến cố
(phơi nhiễm phụ thuộc biến cố — Farrington 1995). Thời gian đối chứng = mọi ngày quan sát còn lại.

Mô hình: tỷ suất của người i ở khoảng k là λᵢ·exp(βₖ) (β₀ = 0 cho thời gian đối chứng); lấy điều kiện theo số biến cố
của người i ⇒ hợp lý đa thức P(biến cố ở khoảng k) = Lᵢₖ·exp(βₖ) / Σⱼ Lᵢⱼ·exp(βⱼ), Lᵢₖ = số ngày của khoảng — đúng là
hồi quy Poisson có điều kiện theo người với offset log độ dài khoảng (= Poisson có hiệu ứng cố định theo người; cùng
ước lượng điểm và phương sai). Newton–Raphson; tỷ số tỷ suất (IRR) = exp(β), KTC 95% và p theo Wald (z). Người chỉ có
một loại khoảng (không phơi nhiễm trong giai đoạn quan sát) không mang thông tin về β — giữ trong số đếm, tự rơi khỏi
hợp lý.

Kiểm giả định «biến cố không làm đổi phơi nhiễm về sau» (Farrington 1995; Whitaker 2006): khi mô hình chính không có
cửa sổ trước phơi nhiễm, khớp thêm một mô hình phụ có cửa sổ trước dài bằng cửa sổ nguy cơ — IRR của cửa sổ trước xa 1
gợi ý phơi nhiễm phụ thuộc biến cố (báo kèm, không đổi ước lượng chính).

Từ chối (TuChoi — không đoán): giá trị không phải số nguyên; T < 1; ngày biến cố ngoài [1, T]; cửa sổ âm hoặc a > b;
không có ca; không ca nào có cả cửa sổ nguy cơ lẫn thời gian đối chứng trong giai đoạn quan sát; không có biến cố trong
cửa sổ nguy cơ (hay cửa sổ trước) hoặc trong thời gian đối chứng của người mang thông tin (IRR không ước lượng được —
tách hoàn toàn); Newton–Raphson không hội tụ / hệ số phân kỳ.

Kiểm chéo (phan_tich_thiet_ke_dac_thu, loại `sccs`): R — dựng dữ liệu dạng khoảng ĐỘC LẬP rồi glm(Poisson, offset log độ
dài, factor(id)) (Poisson hiệu ứng cố định theo người = hợp lý có điều kiện); SPSS MATRIX — cùng Newton–Raphson trên ma
trận độ dài và biến cố dựng trong MATRIX. Mô hình phụ (cửa sổ trước) chỉ R kiểm.

Ngoài phạm vi (từ chối hoặc ghi rõ, không tự chọn thay): hiệu chỉnh tuổi/mùa theo khoảng (R SCCS::standardsccs với
agegrp/seasongrp), nhiều đợt phơi nhiễm mỗi người, nhiều cửa sổ nguy cơ, biến cố tái diễn, giai đoạn quan sát bị biến cố
cắt ngắn (SCCS hiệu chỉnh tử vong). Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import json
import math
from typing import Any, Dict, List, Mapping, Sequence

#: tên khoảng theo thứ tự cột (khoảng 0 là tham chiếu)
KHOANG = ("doi_chung", "nguy_co", "truoc")
NHAN_KHOANG = {"doi_chung": "thời gian đối chứng", "nguy_co": "cửa sổ nguy cơ", "truoc": "cửa sổ trước phơi nhiễm"}
#: tiền tố khoá đối chiếu của từng tham số (R ghi, SPSS MATRIX lưu cùng tên)
TIEN_TO = {"nguy_co": "nc", "truoc": "tr"}
#: dưới ngưỡng này số biến cố trong cửa sổ nguy cơ thì KTC Wald có thể kém chính xác — cảnh báo
BIEN_CO_TOI_THIEU = 10
#: |β| vượt ngưỡng này (IRR > e²⁵) coi là phân kỳ
BETA_PHAN_KY = 25.0
Z975 = 1.959963984540054
NGUON = [
    "Farrington CP. Biometrics 1995;51:228-35 (PMID 7766778) — ước lượng tỷ suất tương đối từ chuỗi ca: dẫn từ mô "
    "hình thuần tập Poisson bằng cách lấy điều kiện theo biến cố và lịch sử phơi nhiễm; phơi nhiễm phụ thuộc biến cố",
    "Whitaker HJ và cs. Stat Med 2006;25:1768-97 (PMID 16220518, doi:10.1002/sim.2302) — hướng dẫn phương pháp "
    "chuỗi ca tự đối chứng: giả định, hợp lý có điều kiện, hiệu ứng hiệp biến cố định tự kiểm soát",
    "Petersen I và cs. BMJ 2016;354:i4515 (PMID 27618829, doi:10.1136/bmj.i4515) — tổng quan phương pháp chuỗi ca "
    "tự đối chứng",
]


class TuChoi(RuntimeError):
    """Dữ liệu/đặc tả không phân tích được đúng phương pháp — dừng, không đoán."""


def _np():
    import numpy as np  # noqa: PLC0415

    return np


# ─────────────────────────────── dữ liệu ───────────────────────────────
def _nguyen(v: Any, ten: str, i: int) -> int:
    try:
        x = float(v)
    except (TypeError, ValueError) as e:
        raise TuChoi(f"chuỗi ca tự đối chứng — dòng {i}: «{ten}» phải là số ngày nguyên ({e})") from e
    if not math.isfinite(x) or x != int(x):
        raise TuChoi(f"chuỗi ca tự đối chứng — dòng {i}: «{ten}» = {v!r} phải là số ngày NGUYÊN")
    return int(x)


def _trong(v: Any) -> bool:
    if v is None:
        return True
    if isinstance(v, float) and v != v:
        return True
    return isinstance(v, str) and not v.strip()


def _cua_so(cua_so_dau: Any, cua_so_cuoi: Any, cua_so_truoc: Any) -> tuple:
    try:
        a, b, w = float(cua_so_dau), float(cua_so_cuoi), float(cua_so_truoc or 0)
    except (TypeError, ValueError) as e:
        raise TuChoi(f"chuỗi ca tự đối chứng — cửa sổ phải là số ngày nguyên ({e})") from e
    if any(not math.isfinite(x) or x != int(x) for x in (a, b, w)):
        raise TuChoi("chuỗi ca tự đối chứng — cửa sổ nguy cơ (đầu, cuối) và cửa sổ trước phải là số ngày NGUYÊN")
    a, b, w = int(a), int(b), int(w)
    if a < 0 or b < a:
        raise TuChoi(f"chuỗi ca tự đối chứng — cửa sổ nguy cơ ngày {a}…{b} sau phơi nhiễm không hợp lệ (cần 0 ≤ đầu "
                     "≤ cuối; ngày 0 = ngày bắt đầu phơi nhiễm)")
    if w < 0:
        raise TuChoi(f"chuỗi ca tự đối chứng — cửa sổ trước phơi nhiễm {w} ngày phải ≥ 0")
    return a, b, w


def chuan_bi(hang: List[Dict[str, Any]], quan_sat: str, bien_co: str, phoi_nhiem: str, cua_so_dau: Any,
             cua_so_cuoi: Any, cua_so_truoc: Any = 0) -> Dict[str, Any]:
    """Ma trận độ dài L (ca × khoảng) và biến cố V (ca × khoảng) theo thứ tự `KHOANG` (bỏ «truoc» khi w = 0)."""
    np = _np()
    a, b, w = _cua_so(cua_so_dau, cua_so_cuoi, cua_so_truoc)
    K = 3 if w > 0 else 2
    L, V, T_ = [], [], []
    n_kpn = n_ngoai = 0
    for i, r in enumerate(hang, 1):
        T = _nguyen(r[quan_sat], quan_sat, i)
        if T < 1:
            raise TuChoi(f"chuỗi ca tự đối chứng — dòng {i}: «{quan_sat}» = {T} (giai đoạn quan sát phải ≥ 1 ngày)")
        d = _nguyen(r[bien_co], bien_co, i)
        if not 1 <= d <= T:
            raise TuChoi(f"chuỗi ca tự đối chứng — dòng {i}: ngày biến cố «{bien_co}» = {d} nằm ngoài giai đoạn quan "
                         f"sát 1…{T} — mẫu chỉ gồm ca có biến cố TRONG giai đoạn quan sát")
        lr = lp = 0
        vr = vp = 0
        if _trong(r.get(phoi_nhiem)):
            n_kpn += 1
        else:
            e = _nguyen(r[phoi_nhiem], phoi_nhiem, i)
            lr = max(0, min(T, e + b) - max(1, e + a) + 1)
            vr = int(e + a <= d <= e + b)
            if w > 0:
                lp = max(0, min(T, e - 1) - max(1, e - w) + 1)
                vp = int(e - w <= d <= e - 1)
            if lr == 0:
                n_ngoai += 1
        lb = T - lr - lp
        hang_l = [lb, lr] + ([lp] if K == 3 else [])
        hang_v = [int(not (vr or vp)), vr] + ([vp] if K == 3 else [])
        L.append(hang_l)
        V.append(hang_v)
        T_.append(T)
    if not L:
        raise TuChoi("chuỗi ca tự đối chứng — không có ca nào")
    L, V = np.array(L, float), np.array(V, float)
    # người mang thông tin: có ít nhất hai loại khoảng độ dài > 0 (một loại ⇒ số hạng hợp lý bằng 1)
    tt = (L > 0).sum(axis=1) >= 2
    if not tt.any():
        raise TuChoi("chuỗi ca tự đối chứng — không ca nào có cả cửa sổ nguy cơ lẫn thời gian đối chứng trong giai "
                     "đoạn quan sát: không có thông tin để ước lượng IRR")
    ten = list(KHOANG[:K])
    for k, nm in enumerate(ten):
        if V[tt, k].sum() == 0:
            raise TuChoi(f"chuỗi ca tự đối chứng — không có biến cố trong {NHAN_KHOANG[nm]} của các ca mang thông tin: "
                         "IRR không ước lượng được (tách hoàn toàn)")
    return {"L": L, "V": V, "T": np.array(T_, float), "he_so": ten[1:], "khoang": ten, "cua_so": (a, b, w),
            "n_khong_phoi_nhiem": n_kpn, "n_phoi_nhiem_ngoai": n_ngoai, "thong_tin": tt}


# ─────────────────────────────── khớp hợp lý có điều kiện ───────────────────────────────
def khop(L, V) -> Dict[str, Any]:
    """Newton–Raphson của hợp lý đa thức theo người (β₀ = 0 cho khoảng tham chiếu, cột 0)."""
    np = _np()
    K = L.shape[1]
    beta = np.zeros(K - 1)
    ni = V.sum(axis=1)
    vong = 0
    for vong in range(1, 101):
        mu = L * np.exp(np.concatenate([[0.0], beta]))[None, :]
        P = mu / mu.sum(axis=1, keepdims=True)
        U = (V - ni[:, None] * P)[:, 1:].sum(axis=0)
        Wp = P * ni[:, None]
        Inf = (np.diag(Wp.sum(axis=0)) - Wp.T @ P)[1:, 1:]
        try:
            buoc = np.linalg.solve(Inf, U)
        except np.linalg.LinAlgError as e:
            raise TuChoi(f"chuỗi ca tự đối chứng — ma trận thông tin suy biến ({e})") from e
        beta = beta + buoc
        if np.max(np.abs(beta)) > BETA_PHAN_KY:
            raise TuChoi("chuỗi ca tự đối chứng — hệ số phân kỳ (IRR vô hạn hoặc bằng 0): biến cố dồn hết vào một "
                         "loại khoảng")
        if np.max(np.abs(buoc)) < 1e-12:
            break
    else:
        raise TuChoi("chuỗi ca tự đối chứng — Newton–Raphson không hội tụ sau 100 vòng")
    mu = L * np.exp(np.concatenate([[0.0], beta]))[None, :]
    P = mu / mu.sum(axis=1, keepdims=True)
    Wp = P * ni[:, None]
    Inf = (np.diag(Wp.sum(axis=0)) - Wp.T @ P)[1:, 1:]
    co = V > 0
    return {"beta": beta, "var": np.linalg.inv(Inf), "log_hop_ly": float((V[co] * np.log(P[co])).sum()),
            "so_vong": vong}


def _bang(ten: Sequence[str], beta, Vb) -> Dict[str, Any]:
    ra = {}
    for k, nm in enumerate(ten):
        b, sd = float(beta[k]), float(math.sqrt(Vb[k, k]))
        z = b / sd
        ra[nm] = {"uoc": b, "se": sd, "z": z, "p": math.erfc(abs(z) / math.sqrt(2)),
                  "ci_95": [b - Z975 * sd, b + Z975 * sd],
                  "irr": math.exp(b), "irr_ci_95": [math.exp(b - Z975 * sd), math.exp(b + Z975 * sd)]}
    return ra


def _kiem_truoc(hang: List[Dict[str, Any]], quan_sat: str, bien_co: str, phoi_nhiem: str, a: int, b: int,
                w: int, kq_chinh: Dict[str, Any]) -> Dict[str, Any]:
    """Kiểm phơi nhiễm phụ thuộc biến cố: IRR của cửa sổ ngay trước phơi nhiễm so với thời gian đối chứng. Mô hình chính
    đã có cửa sổ trước ⇒ dùng chính tham số đó; không ⇒ mô hình phụ với cửa sổ trước dài bằng cửa sổ nguy cơ."""
    if w > 0:
        h, hn = kq_chinh["truoc"], kq_chinh["nguy_co"]
        return {"do_dai": w, "mo_hinh": "chinh", "irr": h["irr"], "irr_ci_95": h["irr_ci_95"], "p": h["p"],
                "uoc": h["uoc"], "se": h["se"],
                "nguy_co": {"irr": hn["irr"], "irr_ci_95": hn["irr_ci_95"], "p": hn["p"], "uoc": hn["uoc"],
                            "se": hn["se"]}}
    w2 = b - a + 1
    try:
        d2 = chuan_bi(hang, quan_sat, bien_co, phoi_nhiem, a, b, w2)
        k2 = khop(d2["L"], d2["V"])
    except TuChoi as e:
        return {"do_dai": w2, "mo_hinh": "phu", "ly_do": str(e)}
    b2 = _bang(d2["he_so"], k2["beta"], k2["var"])
    h, hn = b2["truoc"], b2["nguy_co"]
    # IRR cửa sổ nguy cơ của CHÍNH mô hình có cửa sổ trước tách riêng — cách xử lý định trước khi phơi nhiễm phụ thuộc
    # biến cố (Farrington 1995; Whitaker 2006): G6-AUTO-15 nhận vi phạm là đã xử lý khi SAP §5 khai cách này
    return {"do_dai": w2, "mo_hinh": "phu", "irr": h["irr"], "irr_ci_95": h["irr_ci_95"], "p": h["p"],
            "uoc": h["uoc"], "se": h["se"], "bien_co": int(d2["V"][:, 2].sum()),
            "nguy_co": {"irr": hn["irr"], "irr_ci_95": hn["irr_ci_95"], "p": hn["p"], "uoc": hn["uoc"],
                        "se": hn["se"]}}


def phan_tich(hang: List[Dict[str, Any]], quan_sat: str, bien_co: str, phoi_nhiem: str, cua_so_dau: Any,
              cua_so_cuoi: Any, cua_so_truoc: Any = 0) -> Dict[str, Any]:
    """Phân tích chuỗi ca tự đối chứng (xem docstring mô-đun). Trả kết quả đầy đủ cho tóm tắt G6 + bảng kết quả."""
    np = _np()
    d = chuan_bi(hang, quan_sat, bien_co, phoi_nhiem, cua_so_dau, cua_so_cuoi, cua_so_truoc)
    a, b, w = d["cua_so"]
    L, V, T = d["L"], d["V"], d["T"]
    kq = khop(L, V)
    bang = _bang(d["he_so"], kq["beta"], kq["var"])
    dem = {nm: {"bien_co": int(V[:, k].sum()), "nguoi_ngay": float(L[:, k].sum())}
           for k, nm in enumerate(d["khoang"])}
    dem["tong"] = {"bien_co": int(V.sum()), "nguoi_ngay": float(L.sum())}
    canh_bao: List[str] = []
    if dem["nguy_co"]["bien_co"] < BIEN_CO_TOI_THIEU:
        canh_bao.append(f"chỉ {dem['nguy_co']['bien_co']} biến cố trong cửa sổ nguy cơ (< {BIEN_CO_TOI_THIEU}): KTC "
                        "Wald của IRR có thể kém chính xác — đọc thận trọng")
    if d["n_phoi_nhiem_ngoai"]:
        canh_bao.append(f"{d['n_phoi_nhiem_ngoai']} ca có ngày phơi nhiễm nhưng cửa sổ nguy cơ nằm ngoài giai đoạn "
                        "quan sát — không mang thông tin về IRR; kiểm lại ngày phơi nhiễm và giai đoạn quan sát")
    kt = _kiem_truoc(hang, quan_sat, bien_co, phoi_nhiem, a, b, w, bang)
    nhan = (f"ngày {a}–{b} sau ngày bắt đầu phơi nhiễm ({b - a + 1} ngày)"
            + (f"; cửa sổ trước phơi nhiễm {w} ngày ước lượng riêng" if w else ""))
    return {
        "cot": {"quan_sat": quan_sat, "bien_co": bien_co, "phoi_nhiem": phoi_nhiem},
        "cua_so": {"dau": a, "cuoi": b, "truoc": w, "do_dai": b - a + 1},
        "n": int(len(T)), "n_thong_tin": int(d["thong_tin"].sum()),
        "n_khong_phoi_nhiem": d["n_khong_phoi_nhiem"], "n_phoi_nhiem_ngoai": d["n_phoi_nhiem_ngoai"],
        "dem": dem, "quan_sat_khoang": [float(T.min()), float(T.max())],
        "quan_sat_trung_vi": float(np.median(T)), "he_so": d["he_so"], "bang": bang,
        "uoc_luong_chinh": "nguy_co", "log_hop_ly": kq["log_hop_ly"], "so_vong": kq["so_vong"],
        "kiem_truoc": kt, "nguon": list(NGUON), "canh_bao": canh_bao,
        # câu này đi thẳng vào bản thảo G7 — không viết «α = …» (G7-AUTO-06 đối chiếu mọi «α = số» với SAP §12)
        "phuong_phap": ("Chuỗi ca tự đối chứng — hồi quy Poisson có điều kiện theo người, offset log độ dài khoảng; tỷ "
                        f"số tỷ suất (IRR) của cửa sổ nguy cơ ({nhan}) so với thời gian đối chứng của chính ca; "
                        "KTC 95% và p theo z (Wald); đặc điểm không đổi theo thời gian của người bệnh tự triệt tiêu")}


def so_doi_chieu(kq: Dict[str, Any]) -> Dict[str, float]:
    """Đại lượng so với R/SPSS (cùng khoá ở kịch bản R và tệp CSV của SPSS MATRIX) — MỘT nguồn tên khoá.
    n · bc_<khoảng> (số biến cố) · nn_<khoảng> (người–ngày) · nc_/tr_ (log IRR, SE) · kt_* (mô hình phụ cửa sổ
    trước)."""
    ra: Dict[str, float] = {"n": kq["n"]}
    for nm in KHOANG:
        if nm in kq["dem"]:
            ra |= {f"bc_{nm}": kq["dem"][nm]["bien_co"], f"nn_{nm}": kq["dem"][nm]["nguoi_ngay"]}
    for nm, h in kq["bang"].items():
        ra |= {f"{TIEN_TO[nm]}_uoc": h["uoc"], f"{TIEN_TO[nm]}_se": h["se"]}
    kt = kq.get("kiem_truoc") or {}
    if kt.get("mo_hinh") == "phu" and kt.get("uoc") is not None:
        ra |= {"kt_uoc": kt["uoc"], "kt_se": kt["se"]}
    return ra


def khoa_spss(py: Mapping[str, float]) -> List[str]:
    """SPSS MATRIX so mọi khoá trừ mô hình phụ cửa sổ trước (kt_* — chỉ R kiểm)."""
    return [k for k in py if not k.startswith("kt_")]


def _cs(ts: Mapping[str, Any]) -> tuple:
    return _cua_so(ts.get("cua_so_dau"), ts.get("cua_so_cuoi"), ts.get("cua_so_truoc") or 0)


def ten_khoa_doi_chieu(ts: Dict[str, Any]) -> Sequence[str]:
    """Tên khoá R ghi ra (phụ thuộc cửa sổ đã khai — không phụ thuộc dữ liệu)."""
    w = _cs(ts)[2]
    kh = KHOANG if w else KHOANG[:2]
    return ("n", *[f"{p}_{k}" for k in kh for p in ("bc", "nn")],
            *[f"{TIEN_TO[k]}_{x}" for k in kh[1:] for x in ("uoc", "se")], *(() if w else ("kt_uoc", "kt_se")))


# ─────────────────────────────── kịch bản R (glm Poisson hiệu ứng cố định theo người) ────────────────────────
def kich_ban_r(ts: Dict[str, Any]) -> str:
    """Thân kịch bản R (sau phần đầu chung đọc `df` và hàm `ghi`) — tính ĐỘC LẬP với Python: dựng dữ liệu dạng khoảng
    (mỗi ca × mỗi loại khoảng có độ dài > 0) rồi glm(Poisson, offset log độ dài, factor(id)) — Poisson hiệu ứng cố định
    theo người cho cùng ước lượng và phương sai với hợp lý có điều kiện."""
    a, b, w = _cs(ts)
    return "\n".join([
        f'd <- data.frame(id = seq_len(nrow(df)), T = as.numeric(df[["{ts["quan_sat"]}"]]), '
        f'D = as.numeric(df[["{ts["bien_co"]}"]]), E = suppressWarnings(as.numeric(df[["{ts["phoi_nhiem"]}"]])))',
        f"a <- {a}; b <- {b}",
        "dai_khoang <- function(w) {",
        "  lo <- pmax(1, d$E + a); hi <- pmin(d$T, d$E + b)",
        "  Lr <- ifelse(is.na(d$E), 0, pmax(0, hi - lo + 1))",
        "  Lp <- if (w > 0) ifelse(is.na(d$E), 0, pmax(0, pmin(d$T, d$E - 1) - pmax(1, d$E - w) + 1)) else 0 * Lr",
        "  er <- !is.na(d$E) & d$D >= d$E + a & d$D <= d$E + b",
        "  ep <- if (w > 0) !is.na(d$E) & d$D >= d$E - w & d$D <= d$E - 1 else rep(FALSE, nrow(d))",
        "  x <- rbind(data.frame(id = d$id, nc = 0, tr = 0, len = d$T - Lr - Lp, ev = as.numeric(!er & !ep)),",
        "             data.frame(id = d$id, nc = 1, tr = 0, len = Lr, ev = as.numeric(er)),",
        "             data.frame(id = d$id, nc = 0, tr = 1, len = Lp, ev = as.numeric(ep)))",
        "  x[x$len > 0, ] }",
        "khop <- function(x, w) {",
        "  f <- if (w > 0) ev ~ factor(id) + nc + tr + offset(log(len)) else ev ~ factor(id) + nc + offset(log(len))",
        "  glm(f, family = poisson, data = x, control = glm.control(epsilon = 1e-12, maxit = 100)) }",
        f"w <- {w}",
        "x <- dai_khoang(w); m <- khop(x, w)",
        'ghi("nc_uoc", coef(m)[["nc"]]); ghi("nc_se", sqrt(vcov(m)["nc", "nc"]))',
        'if (w > 0) { ghi("tr_uoc", coef(m)[["tr"]]); ghi("tr_se", sqrt(vcov(m)["tr", "tr"])) }',
        'ghi("n", nrow(d))',
        'ghi("bc_doi_chung", sum(x$ev[x$nc == 0 & x$tr == 0])); ghi("nn_doi_chung", sum(x$len[x$nc == 0 & x$tr == 0]))',
        'ghi("bc_nguy_co", sum(x$ev[x$nc == 1])); ghi("nn_nguy_co", sum(x$len[x$nc == 1]))',
        'if (w > 0) { ghi("bc_truoc", sum(x$ev[x$tr == 1])); ghi("nn_truoc", sum(x$len[x$tr == 1])) }',
        f"if (w == 0) {{ x2 <- dai_khoang({b - a + 1}); m2 <- khop(x2, 1)",
        '  ghi("kt_uoc", coef(m2)[["tr"]]); ghi("kt_se", sqrt(vcov(m2)["tr", "tr"])) }',
        'print(summary(m)$coefficients[c("nc", if (w > 0) "tr"), , drop = FALSE])',
        "print(exp(cbind(IRR = coef(m)[[\"nc\"]], lo = coef(m)[[\"nc\"]] - 1.959964 * sqrt(vcov(m)[\"nc\", \"nc\"]),",
        "                hi = coef(m)[[\"nc\"]] + 1.959964 * sqrt(vcov(m)[\"nc\", \"nc\"]))))",
    ]) + "\n"


# ─────────────────────────────── kịch bản SPSS (MATRIX) ───────────────────────────────
def kich_ban_spss(ts: Dict[str, Any], ra_csv: str) -> List[str]:
    """Thân cú pháp SPSS (sau GET DATA chung) — GENLIN với hiệu ứng cố định cho hàng trăm người chậm và không cho số
    đếm khoảng ⇒ ngôn ngữ MATRIX: dựng ma trận độ dài L và biến cố V (ca × khoảng) bằng phép tính từng phần tử
    (max(x, y) = (x + y + |x − y|)/2), Newton–Raphson cùng công thức `khop`. CSV một dòng cùng tên khoá với
    `so_doi_chieu` (trừ kt_* — mô hình phụ chỉ R kiểm)."""
    import cau_noi_spss as CNS  # noqa: PLC0415

    a, b, w = _cs(ts)
    K = 3 if w else 2
    kh = KHOANG[:K]
    khoa = ["n", *[f"{p}_{k}" for k in kh for p in ("bc", "nn")],
            *[f"{TIEN_TO[k]}_{x}" for x in ("uoc", "se") for k in kh[1:]]]
    luu = f"SAVE TRANSLATE /OUTFILE='{ra_csv}' /TYPE=CSV /ENCODING='UTF8' /FIELDNAMES /CELLS=VALUES /REPLACE /KEEP="
    pn = ts["phoi_nhiem"]
    # MATRIX không có hàm max/min từng phần tử ⇒ max(x, y) = (x + y + |x − y|)/2, min(x, y) = (x + y − |x − y|)/2
    if w:
        truoc = ["COMPUTE HI2 = ((TT + E - 1) - ABS(TT - E + 1)) / 2.",
                 "COMPUTE LO2 = ((ONE + E - CW) + ABS(ONE - E + CW)) / 2.",
                 "COMPUTE LP0 = HI2 - LO2 + 1.", "COMPUTE LP = C &* ((LP0 + ABS(LP0)) / 2).",
                 "COMPUTE VP = C &* (D >= E - CW) &* (D <= E - 1)."]
    else:
        truoc = ["COMPUTE LP = MAKE(N, 1, 0).", "COMPUTE VP = MAKE(N, 1, 0)."]
    return [
        f"COMPUTE sc_t = {ts['quan_sat']}.", f"COMPUTE sc_d = {ts['bien_co']}.",
        f"COMPUTE sc_c = NOT(MISSING({pn})).", "COMPUTE sc_e = 0.", f"IF (sc_c = 1) sc_e = {pn}.",
        "EXECUTE.",
        "MATRIX.",
        "GET TT /VARIABLES=sc_t.", "GET D /VARIABLES=sc_d.", "GET E /VARIABLES=sc_e.", "GET C /VARIABLES=sc_c.",
        "COMPUTE N = NROW(TT).", "COMPUTE ONE = MAKE(N, 1, 1).",
        f"COMPUTE CA = {a}.", f"COMPUTE CB = {b}.", f"COMPUTE CW = {w}.",
        "COMPUTE HI = ((TT + E + CB) - ABS(TT - E - CB)) / 2.",
        "COMPUTE LO = ((ONE + E + CA) + ABS(ONE - E - CA)) / 2.",
        "COMPUTE LR0 = HI - LO + 1.", "COMPUTE LR = C &* ((LR0 + ABS(LR0)) / 2).",
        "COMPUTE VR = C &* (D >= E + CA) &* (D <= E + CB).",
        *truoc,
        "COMPUTE LB = TT - LR - LP.", "COMPUTE VB = ONE - VR - VP.",
        f"COMPUTE L = {{LB, LR{', LP' if w else ''}}}.", f"COMPUTE V = {{VB, VR{', VP' if w else ''}}}.",
        f"COMPUTE K = {K}.", "COMPUTE NI = RSUM(V).", "COMPUTE ONEK = MAKE(1, K, 1).",
        "COMPUTE BT = MAKE(K - 1, 1, 0).", "COMPUTE BUOC = MAKE(K - 1, 1, 1).", "COMPUTE VONG = 0.",
        "LOOP IF (MMAX(ABS(BUOC)) >= 1E-12 AND VONG < 100).",
        "COMPUTE VONG = VONG + 1.",
        "COMPUTE MU = L &* (ONE * T(EXP({0; BT}))).",
        "COMPUTE PP = MU &/ (RSUM(MU) * ONEK).", "COMPUTE WP = PP &* (NI * ONEK).",
        "COMPUTE U = T(CSUM(V - WP)).",
        "COMPUTE INF = MDIAG(T(CSUM(WP))) - T(WP) * PP.",
        "COMPUTE BUOC = SOLVE(INF(2:K, 2:K), U(2:K)).", "COMPUTE BT = BT + BUOC.",
        "END LOOP.",
        "COMPUTE MU = L &* (ONE * T(EXP({0; BT}))).",
        "COMPUTE PP = MU &/ (RSUM(MU) * ONEK).", "COMPUTE WP = PP &* (NI * ONEK).",
        "COMPUTE INF = MDIAG(T(CSUM(WP))) - T(WP) * PP.",
        "COMPUTE VB2 = INV(INF(2:K, 2:K)).",
        "COMPUTE DEM = {N, CSUM(VB), CSUM(LB), CSUM(VR), CSUM(LR)" + (", CSUM(VP), CSUM(LP)" if w else "") + "}.",
        "COMPUTE KQ = {DEM, T(BT), T(SQRT(DIAG(VB2)))}.",
        "SAVE KQ /OUTFILE=* /VARIABLES=\n    " + CNS.goi_ds(khoa) + ".",
        "END MATRIX.",
        "FORMATS\n    " + CNS.goi_ds(khoa) + " (F24.15).",
        luu + "\n    " + CNS.goi_ds(khoa) + ".",
    ]


def mo_ta(kq: Dict[str, Any]) -> str:
    """Một dòng tóm tắt (dùng cho nhật ký CLI)."""
    h = kq["bang"]["nguy_co"]
    return json.dumps({"n": kq["n"], "irr": h["irr"], "ci": h["irr_ci_95"], "p": h["p"]}, ensure_ascii=False)
