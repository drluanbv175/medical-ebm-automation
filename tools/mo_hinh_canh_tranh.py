#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""mo_hinh_canh_tranh.py — phân tích NGUY CƠ CẠNH TRANH (competing risks) cho thời gian đến biến cố.

Vì sao (06/12/2026, phần B M2 của phương án (b) đánh giá cổng G6 — bác sĩ duyệt 05/12/2026): nhánh sống còn của G6
(run_stats_analysis: Kaplan–Meier + Cox) coi biến cố CẠNH TRANH (vd tử vong do nguyên nhân khác khi kết cục là tái nhập
viện) như KIỂM DUYỆT. Khi đó 1 − KM ước lượng QUÁ tỷ lệ mắc tích luỹ, và HR Cox chỉ là hazard theo nguyên nhân — không
đọc được thành nguy cơ tuyệt đối (Austin, Lee & Fine 2016, PMID 26858290). SAP §4 khai «Fine–Gray» hay «nguy cơ cạnh
tranh» mà G6 không có đường chạy.

Dữ liệu: MỘT dòng mỗi người — thời gian (> 0), mã sự kiện 0 = kiểm duyệt · 1 = biến cố quan tâm · 2 = biến cố cạnh
tranh; nhóm 0/1 (bắt buộc — ước lượng chính); hiệp biến số (tuỳ chọn).

Ba ước lượng — báo CẢ HAI loại HR như Latouche và cs. 2013 (PMID 23415868) khuyến cáo:
  fine_gray    HR dưới phân phối (subdistribution HR; Fine & Gray 1999, doi:10.1080/01621459.1999.10474144): Cox có
               trọng số IPCW — người có biến cố cạnh tranh ở lại tập nguy cơ sau Tᵢ với trọng số G(u−)/G(Tᵢ−), G là
               Kaplan–Meier của kiểm duyệt (biến cố xảy ra TRƯỚC kiểm duyệt khi trùng thời điểm). Sai số chuẩn VỮNG theo
               người — cùng quy ước survival::finegray + coxph(cluster = id); khác cmprsk::crr ở số hạng hiệu chỉnh việc
               ước lượng G (thường nhỏ). Đọc theo hướng tác động lên tỷ lệ mắc tích luỹ (tiên lượng, nguy cơ tuyệt đối).
  nguyen_nhan  HR theo nguyên nhân (cause-specific) cho TỪNG loại biến cố — Cox thường, loại kia coi là kiểm duyệt; sai
               số chuẩn dựa mô hình (nghịch đảo ma trận thông tin). Đọc theo hướng nguyên nhân (etiology).
  cif          tỷ lệ mắc tích luỹ Aalen–Johansen theo nhóm tại mốc thời gian (SAP định trước; vắng ⇒ hết thời gian theo
               dõi chung của hai nhóm, có cảnh báo); sai số chuẩn theo hàm ảnh hưởng (infinitesimal jackknife — cùng
               survival::survfit), KTC 95% thang log (cận trên chặn ở 1).
Trùng thời điểm: Breslow cho cả ba mô hình Cox (= SPSS COXREG, SAS PHREG, Stata stcrreg mặc định; R chạy
coxph(ties = "breslow") — mặc định Efron của R cho số khác khi có trùng).

Kiểm giả định (G6-AUTO-15): hazard dưới phân phối TỶ LỆ — khớp lại Fine–Gray thêm hiệp biến phụ thuộc thời gian
nhóm × log t, kiểm định Wald vững (= coxph tt()); EPV = số biến cố quan tâm / số hệ số ≥ 10 (Peduzzi và cs. 1995, PMID
8543964).

Từ chối (TuChoi — không đoán): giá trị không phải số; thời gian ≤ 0; mã sự kiện ngoài 0/1/2; nhóm không phải 0/1 hoặc
chỉ có một nhóm; không có biến cố quan tâm, hoặc một nhóm không có biến cố quan tâm (HR không ước lượng được); ma trận
hiệp biến suy biến; Newton–Raphson không hội tụ / hệ số phân kỳ; mốc CIF vượt thời gian theo dõi tối đa của một nhóm.

Kiểm chéo (phan_tich_thiet_ke_dac_thu, loại `canh_tranh`): R survival — finegray + coxph(cluster = id), coxph theo
nguyên nhân, survfit Aalen–Johansen, tt(); SPSS COXREG cho HR theo nguyên nhân (SPSS không có Fine–Gray/Aalen–Johansen
gốc — phần đó chỉ R kiểm). Đo 06/12/2026 trên 300 người (có và không có trùng thời điểm): HR dưới phân phối, sai số
chuẩn vững, CIF + sai số chuẩn và hệ số tt() khớp R tới 1e-10; HR theo nguyên nhân khớp SPSS COXREG tới 1e-12.

Ngoài phạm vi (từ chối hoặc ghi rõ, không tự chọn thay): kiểm định Gray so hai CIF (cmprsk — không có bộ máy kiểm
chéo); nhiều hơn một loại biến cố cạnh tranh (gộp hay tách là quyết định của SAP — mã hoá lại 0/1/2); hiệp biến phân
loại > 2 mức (mã hoá biến giả trước); phân tầng, cắt trái, cụm/đo lặp. Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import math
from typing import Any, Dict, List, Optional, Sequence

MA_SU_KIEN = {0: "kiem_duyet", 1: "quan_tam", 2: "canh_tranh"}
NHAN_SU_KIEN = {"quan_tam": "biến cố quan tâm", "canh_tranh": "biến cố cạnh tranh", "kiem_duyet": "kiểm duyệt"}
#: Peduzzi và cs. 1995 (PMID 8543964): dưới 10 biến cố mỗi biến, hệ số Cox lệch và KTC sai độ phủ
EPV_TOI_THIEU = 10
#: hệ số vượt ngưỡng này (|β| — HR > e²⁵) coi là phân kỳ: tách hoàn toàn/gần hoàn toàn
BETA_PHAN_KY = 25.0
Z975 = 1.959963984540054
#: tạp chí không có ở PubMed nên không có PMID. Đối chiếu Crossref 26/12/2026: tên bài, tác giả, tập, số, trang khớp;
#: Crossref không ghi thông báo rút hay đính chính
NGUON_FINE_GRAY = ("Fine JP, Gray RJ. A proportional hazards model for the subdistribution of a competing risk. "
                   "J Am Stat Assoc. 1999;94(446):496-509", "10.1080/01621459.1999.10474144")
NGUON = [
    "Fine JP, Gray RJ. J Am Stat Assoc 1999;94:496-509 (doi:10.1080/01621459.1999.10474144) — mô hình hazard dưới "
    "phân phối",
    "Austin PC, Lee DS, Fine JP. Circulation 2016;133:601-9 (PMID 26858290) — phân tích sống còn khi có nguy cơ cạnh "
    "tranh",
    "Latouche A và cs. J Clin Epidemiol 2013;66:648-53 (PMID 23415868) — báo cả HR theo nguyên nhân lẫn HR dưới phân "
    "phối",
    "Peduzzi P và cs. J Clin Epidemiol 1995;48:1503-10 (PMID 8543964) — EPV ≥ 10 cho hồi quy hazard tỷ lệ",
]


class TuChoi(RuntimeError):
    """Dữ liệu/đặc tả không phân tích được đúng phương pháp — dừng, không đoán."""


def _np():
    import numpy as np  # noqa: PLC0415

    return np


# ─────────────────────────────── dữ liệu ───────────────────────────────
def _so(v: Any, ten: str, i: int) -> float:
    try:
        x = float(v)
    except (TypeError, ValueError) as e:
        raise TuChoi(f"nguy cơ cạnh tranh — dòng {i}: «{ten}» phải là số ({e})") from e
    if not math.isfinite(x):
        raise TuChoi(f"nguy cơ cạnh tranh — dòng {i}: «{ten}» không hữu hạn")
    return x


def chuan_bi(hang: List[Dict[str, Any]], thoi_gian: str, su_kien: str, nhom: str,
             hiep_bien: Optional[Sequence[str]] = None) -> Dict[str, Any]:
    """Mảng t, mã sự kiện, ma trận hiệp biến Z (cột đầu = nhóm) + kiểm hợp lệ."""
    np = _np()
    hb = list(hiep_bien or [])
    if nhom in hb:
        raise TuChoi(f"nguy cơ cạnh tranh — «{nhom}» vừa là nhóm vừa là hiệp biến")
    t, ev, Z = [], [], []
    for i, r in enumerate(hang, 1):
        ti = _so(r[thoi_gian], thoi_gian, i)
        if ti <= 0:
            raise TuChoi(f"nguy cơ cạnh tranh — dòng {i}: «{thoi_gian}» = {ti:g} (thời gian phải > 0)")
        e = _so(r[su_kien], su_kien, i)
        if e not in (0.0, 1.0, 2.0):
            raise TuChoi(f"nguy cơ cạnh tranh — dòng {i}: «{su_kien}» = {e:g}; mã phải là 0 (kiểm duyệt), 1 (biến cố "
                         "quan tâm) hoặc 2 (biến cố cạnh tranh) — nhiều loại cạnh tranh thì SAP quyết gộp/tách rồi mã "
                         "hoá lại")
        g = _so(r[nhom], nhom, i)
        if g not in (0.0, 1.0):
            raise TuChoi(f"nguy cơ cạnh tranh — «{nhom}» phải là 0 hoặc 1; dòng {i} = {g:g}")
        t.append(ti)
        ev.append(int(e))
        Z.append([g] + [_so(r[c], c, i) for c in hb])
    if not t:
        raise TuChoi("nguy cơ cạnh tranh — không có dòng dữ liệu")
    t, ev, Z = np.array(t), np.array(ev), np.array(Z, float)
    n_nhom = {"0": int((Z[:, 0] == 0).sum()), "1": int((Z[:, 0] == 1).sum())}
    if min(n_nhom.values()) == 0:
        raise TuChoi(f"nguy cơ cạnh tranh — «{nhom}» chỉ có một nhóm ({n_nhom})")
    for gg in ("0", "1"):
        if not ((ev == 1) & (Z[:, 0] == float(gg))).any():
            raise TuChoi(f"nguy cơ cạnh tranh — nhóm {gg} không có biến cố quan tâm: HR không ước lượng được "
                         "(tách hoàn toàn)")
    if np.linalg.matrix_rank(np.column_stack([np.ones(len(t)), Z])) < Z.shape[1] + 1:
        raise TuChoi("nguy cơ cạnh tranh — ma trận hiệp biến suy biến (hiệp biến hằng hoặc tổ hợp tuyến tính của nhau)")
    return {"t": t, "ev": ev, "Z": Z, "ten": [nhom] + hb, "he_so": ["nhom"] + hb, "n_nhom": n_nhom}


# ─────────────────────────────── Kaplan–Meier của kiểm duyệt ───────────────────────────────
def km_kiem_duyet(t, ev):
    """G(u) = P(C > u): Kaplan–Meier coi kiểm duyệt là «biến cố»; biến cố (mã 1, 2) tại cùng thời điểm xảy ra TRƯỚC
    kiểm duyệt nên không còn trong tập nguy cơ của kiểm duyệt. Trả (các thời điểm kiểm duyệt tăng dần, G tại đó)."""
    np = _np()
    ts = np.sort(t)
    tc, d = np.unique(t[ev == 0], return_counts=True)
    n_lon_hon = len(t) - np.searchsorted(ts, tc, side="right")
    return tc, np.cumprod(1.0 - d / (n_lon_hon + d))


def g_trai(u, tc, gv):
    """G(u−) — chỉ tính kiểm duyệt xảy ra TRƯỚC u (vector hoá)."""
    np = _np()
    k = np.searchsorted(tc, u, side="left")
    return np.concatenate([[1.0], gv])[k]


# ─────────────────────────────── Cox có trọng số (Breslow) ───────────────────────────────
def _khoi_thoi_diem(J: int, n: int, p: int) -> int:
    """Số thời điểm biến cố mỗi khối — giới hạn bộ nhớ ma trận khối × người × hệ số (~32 MB)."""
    return max(1, min(J, int(4e6 // max(1, n * (p + 1)))))


def khop_cox(t, ev, Z, k: int = 1, fine_gray: bool = False, tt: Optional[int] = None) -> Dict[str, Any]:
    """Cox Breslow cho biến cố mã `k` bằng Newton–Raphson.

    fine_gray=True: người có biến cố mã khác k (≠ 0) ở lại tập nguy cơ sau Tᵢ với trọng số G(u−)/G(Tᵢ−) (Fine–Gray);
    False: biến cố khác coi là kiểm duyệt (HR theo nguyên nhân). `tt`: chỉ số cột của Z nhân log u thành hiệp biến phụ
    thuộc thời gian thêm vào cuối (kiểm định tỷ lệ). Trả β̂, I (thông tin), U (phần dư điểm theo người, n × p) và Var
    dựa mô hình I⁻¹ + Var vững I⁻¹(UᵀU)I⁻¹."""
    np = _np()
    td, d = np.unique(t[ev == k], return_counts=True)
    if not len(td):
        raise TuChoi(f"nguy cơ cạnh tranh — không có biến cố mã {k}")
    n = len(t)
    p = Z.shape[1] + (tt is not None)
    khac = (ev != 0) & (ev != k)
    if fine_gray:
        tc, gv = km_kiem_duyet(t, ev)
        g_t = np.where(khac, g_trai(t, tc, gv), 1.0)
        g_u = g_trai(td, tc, gv)
    B = _khoi_thoi_diem(len(td), n, p)
    la_k = ev == k

    def khoi(j0: int, j1: int):
        u = td[j0:j1]
        W = (t[None, :] >= u[:, None]).astype(float)
        if fine_gray:
            W += (khac[None, :] & (t[None, :] < u[:, None])) * (g_u[j0:j1, None] / g_t[None, :])
        if tt is None:
            Zb = np.broadcast_to(Z, (len(u),) + Z.shape)
        else:
            Zb = np.concatenate([np.broadcast_to(Z, (len(u),) + Z.shape),
                                 (Z[None, :, tt] * np.log(u)[:, None])[:, :, None]], axis=2)
        dm = ((t[None, :] == u[:, None]) & la_k[None, :]).astype(float)
        return W, Zb, dm

    def tong(b, phan_du: bool = False):
        U, Info = np.zeros(p), np.zeros((p, p))
        Ur = np.zeros((n, p)) if phan_du else None
        for j0 in range(0, len(td), B):
            j1 = min(len(td), j0 + B)
            W, Zb, dm = khoi(j0, j1)
            eta = np.einsum("bnp,p->bn", Zb, b)
            if eta.max() > 700:
                raise TuChoi("nguy cơ cạnh tranh — hệ số phân kỳ (exp tràn số): tách hoàn toàn hoặc gần hoàn toàn")
            wr = W * np.exp(eta)
            S0 = wr.sum(1)
            S1 = np.einsum("bn,bnp->bp", wr, Zb)
            S2 = np.einsum("bn,bnp,bnq->bpq", wr, Zb, Zb)
            dd = d[j0:j1]
            Zbar = S1 / S0[:, None]
            U += (np.einsum("bn,bnp->p", dm, Zb) - (dd[:, None] * Zbar).sum(0))
            Info += np.einsum("b,bpq->pq", dd, S2 / S0[:, None, None] - np.einsum("bp,bq->bpq", Zbar, Zbar))
            if phan_du:
                lech = Zb - Zbar[:, None, :]
                Ur += np.einsum("bn,bnp->np", dm, lech) - np.einsum("bn,b,bnp->np", wr, dd / S0, lech)
        return U, Info, Ur

    b = np.zeros(p)
    buoc = np.full(p, np.inf)
    for _ in range(100):
        U, Info, _u = tong(b)
        try:
            buoc = np.linalg.solve(Info, U)
        except np.linalg.LinAlgError as e:
            raise TuChoi("nguy cơ cạnh tranh — ma trận thông tin suy biến (hiệp biến không thay đổi trong tập "
                         "nguy cơ)") from e
        b = b + buoc
        if not np.all(np.isfinite(b)) or np.max(np.abs(b)) > BETA_PHAN_KY:
            raise TuChoi("nguy cơ cạnh tranh — hệ số phân kỳ: tách hoàn toàn hoặc gần hoàn toàn (một nhóm/mức gần như "
                         "không có biến cố)")
        if np.max(np.abs(buoc)) < 1e-12:
            break
    if np.max(np.abs(buoc)) > 1e-8:
        raise TuChoi("nguy cơ cạnh tranh — Newton–Raphson không hội tụ sau 100 vòng")
    _U, Info, Ur = tong(b, phan_du=True)
    Ii = np.linalg.inv(Info)
    D = Ur @ Ii
    return {"beta": b, "var_mo_hinh": Ii, "var_vung": D.T @ D, "n_bien_co": int(d.sum()), "so_thoi_diem": len(td)}


# ─────────────────────────────── Aalen–Johansen ───────────────────────────────
def cif_aalen_johansen(t, ev, moc: Sequence[float]) -> List[Dict[str, Any]]:
    """Tỷ lệ mắc tích luỹ của biến cố 1 và 2 tại từng mốc; sai số chuẩn = √Σᵢ(hàm ảnh hưởng của người i)² — đúng cách
    survival::survfit tính cho mô hình nhiều trạng thái (infinitesimal jackknife)."""
    np = _np()
    n = len(t)
    moc = sorted(float(h) for h in moc)
    ts = np.unique(t[ev > 0])
    S, F = 1.0, {1: 0.0, 2: 0.0}
    iS, iF = np.zeros(n), {1: np.zeros(n), 2: np.zeros(n)}
    ra, j = [], 0

    def chot(h: float) -> Dict[str, Any]:
        x: Dict[str, Any] = {"moc": float(h), "n_rui_ro": int((t >= h).sum())}
        for kk, ten in ((1, "quan_tam"), (2, "canh_tranh")):
            f, se = float(F[kk]), float(np.sqrt(np.sum(iF[kk] ** 2)))  # số Python thuần (JSON/repr)
            ci = ([f * math.exp(-Z975 * se / f), min(1.0, f * math.exp(Z975 * se / f))] if f > 0 else None)
            x[ten] = {"uoc": f, "se": se, "ci_95": ci}
        return x

    for s in ts:
        while j < len(moc) and moc[j] < s:
            ra.append(chot(moc[j]))
            j += 1
        if j == len(moc):
            break
        Yi = (t >= s).astype(float)
        Y = Yi.sum()
        dL, idL = {}, {}
        for kk in (1, 2):
            dNi = ((t == s) & (ev == kk)).astype(float)
            dL[kk] = dNi.sum() / Y
            idL[kk] = (dNi - Yi * dL[kk]) / Y
        for kk in (1, 2):
            iF[kk] = iF[kk] + iS * dL[kk] + S * idL[kk]
            F[kk] += S * dL[kk]
        tong_ = dL[1] + dL[2]
        iS = iS * (1.0 - tong_) - S * (idL[1] + idL[2])
        S *= 1.0 - tong_
    while j < len(moc):
        ra.append(chot(moc[j]))
        j += 1
    return ra


# ─────────────────────────────── kiểm định tỷ lệ ───────────────────────────────
def kiem_ti_le(t, ev, Z) -> Dict[str, Any]:
    """Hazard dưới phân phối tỷ lệ theo nhóm: Fine–Gray thêm nhóm × log t (hiệp biến phụ thuộc thời gian), Wald vững
    cho hệ số đó. p nhỏ ⇒ sHR của nhóm đổi theo thời gian — một con số sHR là trung bình có trọng số khó diễn giải."""
    from scipy import stats  # noqa: PLC0415

    try:
        kq = khop_cox(t, ev, Z, 1, fine_gray=True, tt=0)
    except TuChoi as e:
        return {"ly_do": f"không khớp được mô hình có nhóm × log t ({e})"}
    b = float(kq["beta"][-1])
    se = float(math.sqrt(kq["var_vung"][-1, -1]))
    z = b / se
    return {"uoc": b, "se": se, "z": z, "p": float(2 * stats.norm.sf(abs(z))),
            "phep": "Wald vững cho hệ số nhóm × log t trong mô hình Fine–Gray (hiệp biến phụ thuộc thời gian)"}


# ─────────────────────────────── phân tích ───────────────────────────────
def _bang(ten: Sequence[str], beta, V) -> Dict[str, Any]:
    from scipy import stats  # noqa: PLC0415

    ra = {}
    for k, nm in enumerate(ten):
        b, s = float(beta[k]), float(math.sqrt(V[k, k]))
        z = b / s
        ra[nm] = {"uoc": b, "se": s, "z": z, "p": float(2 * stats.norm.sf(abs(z))), "ci_95": [b - Z975 * s,
                                                                                              b + Z975 * s],
                  "hr": math.exp(b), "hr_ci_95": [math.exp(b - Z975 * s), math.exp(b + Z975 * s)]}
    return ra


def phan_tich(hang: List[Dict[str, Any]], thoi_gian: str, su_kien: str, nhom: str,
              hiep_bien: Optional[Sequence[str]] = None, moc_cif: Optional[Sequence[float]] = None) -> Dict[str, Any]:
    """Phân tích nguy cơ cạnh tranh (xem docstring mô-đun). Trả kết quả đầy đủ cho tóm tắt G6 + bảng kết quả."""
    np = _np()
    d = chuan_bi(hang, thoi_gian, su_kien, nhom, hiep_bien)
    t, ev, Z, ten = d["t"], d["ev"], d["Z"], d["he_so"]
    g = Z[:, 0]
    dem = {}
    for nhan, m in (("0", g == 0), ("1", g == 1), ("tong", np.ones(len(t), bool))):
        dem[nhan] = {ten_: int(((ev == ma) & m).sum()) for ma, ten_ in MA_SU_KIEN.items()}
    canh_bao: List[str] = []
    fg = khop_cox(t, ev, Z, 1, fine_gray=True)
    cs1 = khop_cox(t, ev, Z, 1)
    cs2: Optional[Dict[str, Any]] = None
    ly_do_cs2 = None
    if dem["tong"]["canh_tranh"] == 0:
        ly_do_cs2 = "không có biến cố cạnh tranh nào"
        canh_bao.append("không có biến cố cạnh tranh — Fine–Gray trùng Cox thường; phân tích nguy cơ cạnh tranh không "
                        "cần thiết cho dữ liệu này")
    else:
        try:
            cs2 = khop_cox(t, ev, Z, 2)
        except TuChoi as e:
            ly_do_cs2 = str(e)
            canh_bao.append(f"HR theo nguyên nhân của biến cố cạnh tranh không ước lượng được: {e}")
    tmax = {gg: float(t[g == float(gg)].max()) for gg in ("0", "1")}
    mac_dinh = not moc_cif
    moc = [min(tmax.values())] if mac_dinh else sorted({float(h) for h in moc_cif})
    for h in moc:
        if h <= 0:
            raise TuChoi(f"nguy cơ cạnh tranh — mốc CIF {h:g} phải > 0")
        vuot = [gg for gg in ("0", "1") if h > tmax[gg]]
        if vuot:
            raise TuChoi(f"nguy cơ cạnh tranh — mốc CIF {h:g} vượt thời gian theo dõi tối đa của nhóm "
                         f"{', '.join(vuot)} "
                         f"({', '.join(f'{tmax[x]:g}' for x in vuot)})")
    if mac_dinh:
        canh_bao.append(f"SAP không định trước mốc thời gian cho tỷ lệ mắc tích luỹ — báo tại hết thời gian theo dõi "
                        f"chung {moc[0]:g}; mốc lâm sàng (vd 1 năm) phải khai ở SAP trước khi xem dữ liệu")
    epv = dem["tong"]["quan_tam"] / Z.shape[1]
    if epv < EPV_TOI_THIEU:
        canh_bao.append(f"EPV = {epv:.1f} (< {EPV_TOI_THIEU} biến cố quan tâm mỗi hệ số): hệ số có thể lệch và KTC sai "
                        "độ phủ (Peduzzi và cs. 1995, PMID 8543964) — đọc thận trọng, cân nhắc bớt hiệp biến")
    # 06/12/2026 (trọn vòng thuan_tap_canh_tranh — STROBE 14c «tóm tắt thời gian theo dõi: trung bình và tổng»): tổng
    # thời gian quan sát và trung vị thời gian quan sát (tới biến cố/kiểm duyệt) theo nhóm và toàn mẫu — G7 chép
    # nguyên văn, không tự cộng (bộ tự kiểm số của G7 bỏ bản nháp khi một số không có trong tóm tắt).
    theo_doi = {nhan: {"tong": float(t[m].sum()), "trung_vi": float(np.median(t[m]))}
                for nhan, m in (("0", g == 0), ("1", g == 1), ("tong", np.ones(len(t), bool)))}
    return {
        "cot": {"thoi_gian": thoi_gian, "su_kien": su_kien, "nhom": nhom, "hiep_bien": list(hiep_bien or [])},
        "n": int(len(t)), "n_nhom": d["n_nhom"], "dem": dem, "thoi_gian_khoang": [float(t.min()), float(t.max())],
        "theo_doi": theo_doi,
        "he_so": ten, "epv": epv,
        "fine_gray": _bang(ten, fg["beta"], fg["var_vung"]),
        "nguyen_nhan": {"quan_tam": _bang(ten, cs1["beta"], cs1["var_mo_hinh"]),
                        "canh_tranh": _bang(ten, cs2["beta"], cs2["var_mo_hinh"]) if cs2 else None,
                        "ly_do_canh_tranh": ly_do_cs2},
        "cif": {"moc_mac_dinh": mac_dinh,
                "nhom": {gg: cif_aalen_johansen(t[g == float(gg)], ev[g == float(gg)], moc) for gg in ("0", "1")}},
        "ti_le": kiem_ti_le(t, ev, Z),
        "uoc_luong_chinh": "fine_gray.nhom", "nguon": list(NGUON), "canh_bao": canh_bao,
        "phuong_phap": ("Fine–Gray (HR dưới phân phối, trọng số IPCW, sai số chuẩn vững theo người) + Cox theo nguyên "
                        "nhân cho từng loại biến cố (sai số chuẩn dựa mô hình); trùng thời điểm Breslow; tỷ lệ mắc "
                        "tích luỹ Aalen–Johansen, KTC 95% thang log; KTC 95% và p của HR theo z (Wald)")}


def so_doi_chieu(kq: Dict[str, Any]) -> Dict[str, float]:
    """Đại lượng so với R/SPSS (cùng khoá ở kịch bản R và bộ đọc OXML của SPSS) — MỘT nguồn tên khoá.
    fg_* Fine–Gray · cs1_*/cs2_* theo nguyên nhân · cif_<nhóm>_<1|2>_<mốc> · tt_* nhóm × log t."""
    ra: Dict[str, float] = {"n": kq["n"]}
    for tien_to, bang in (("fg", kq["fine_gray"]), ("cs1", kq["nguyen_nhan"]["quan_tam"]),
                          ("cs2", kq["nguyen_nhan"]["canh_tranh"])):
        for k, h in (bang or {}).items():
            ra |= {f"{tien_to}_{k}_uoc": h["uoc"], f"{tien_to}_{k}_se": h["se"]}
    for gg, ds in kq["cif"]["nhom"].items():
        for j, x in enumerate(ds):
            for kk, ten in ((1, "quan_tam"), (2, "canh_tranh")):
                ra |= {f"cif_{gg}_{kk}_{j}_uoc": x[ten]["uoc"], f"cif_{gg}_{kk}_{j}_se": x[ten]["se"]}
    tl = kq.get("ti_le") or {}
    if tl.get("uoc") is not None:
        ra |= {"tt_uoc": tl["uoc"], "tt_se": tl["se"]}
    return ra
