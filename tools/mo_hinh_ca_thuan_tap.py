#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""mo_hinh_ca_thuan_tap.py — phân tích thiết kế CA–THUẦN TẬP (case-cohort) cho thời gian đến biến cố.

Vì sao (17/12/2026, loại 8/23 của phạm vi mọi loại nghiên cứu): thiết kế ca–thuần tập chọn NGẪU NHIÊN một tiểu thuần
tập (subcohort) từ thuần tập gốc ngay từ đầu, rồi thêm MỌI ca xảy ra trong thuần tập; phơi nhiễm và hiệp biến chỉ cần
thu ở mẫu này. Nhánh sống còn thường của G6 (Kaplan–Meier + Cox) coi mẫu như một thuần tập: ca bị lấy dư so với người
không ca nên HR, và nhất là sai số chuẩn dựa mô hình, SAI (Sharp và cs. 2014, PLoS One 9:e101176, PMID 24972092 —
«the usual standard errors are not valid»). Phải dùng Cox có trọng số với sai số chuẩn vững (Barlow 1994, PMID 7786988;
Therneau & Li 1999, PMID 10408179).

Dữ liệu: MỘT dòng mỗi người trong mẫu ca–thuần tập — thời gian (> 0, tới biến cố hoặc kiểm duyệt), biến cố 0/1, cờ
tiểu thuần tập 0/1 (1 = được chọn ngẫu nhiên vào tiểu thuần tập; ca ngoài tiểu thuần tập mang 0), nhóm phơi nhiễm 0/1
(bắt buộc — ước lượng chính), hiệp biến số (tuỳ chọn). Đặc tả còn khai cỡ thuần tập gốc `n_thuan_tap` ⇒ tỷ lệ chọn
α = số người tiểu thuần tập / cỡ thuần tập gốc (Sharp 2014 khuyến nghị 1: báo cỡ thuần tập gốc và tỷ lệ chọn).

Hai cách đặt trọng số — tính CẢ HAI trong một lượt, SAP chọn cách báo chính (`phuong_phap_chinh`, mặc định Prentice):
  prentice  Prentice 1986: tập nguy cơ tại thời điểm biến cố u gồm người tiểu thuần tập còn nguy cơ (trọng số 1) và ca
            ngoài tiểu thuần tập CHỈ tại chính thời điểm biến cố của họ (trọng số 1) — «cases outside the subcohort
            only included in the risk set at the time of their event» (Sharp 2014).
  barlow    Barlow 1994: người tiểu thuần tập mang trọng số 1/α (kể cả ca trong tiểu thuần tập TRƯỚC khi thành ca);
            mọi ca tại thời điểm biến cố của chính mình trọng số 1; ca ngoài tiểu thuần tập chỉ có mặt tại thời điểm
            đó — Sharp 2014: «the inverse of the sampling fraction is used to weight subcohort non-cases and cases in
            the subcohort before they become a case».
Cả hai: Cox Breslow có trọng số (Newton–Raphson; trùng thời điểm Breslow = coxph ties = "breslow", SPSS, SAS mặc
định), sai số chuẩn VỮNG theo người — phần dư điểm có trọng số gộp theo người D = Ur·I⁻¹, Var = DᵀD (Barlow 1994;
= survival::coxph(weights, cluster = id) trên dữ liệu dạng đếm).

Kiểm giả định (Sharp 2014 khuyến nghị 5 — kiểm hazard tỷ lệ của Cox có trọng số): khớp lại mô hình chính thêm hiệp
biến phụ thuộc thời gian nhóm × log t, kiểm định Wald vững (= coxph tt()); EPV = số ca / số hệ số ≥ 10 (Peduzzi và
cs. 1995, PMID 8543964). Mô tả (Sharp 2014 khuyến nghị 2): số người tiểu thuần tập, số ca trong/ngoài tiểu thuần tập
theo nhóm; tỷ suất mắc ước lượng cho thuần tập gốc theo nhóm = số ca / (người–thời gian tiểu thuần tập / α) — tiểu
thuần tập là mẫu ngẫu nhiên của thuần tập gốc và mọi ca đã được thu, nên tỷ suất tuyệt đối ước lượng được (khác
bệnh–chứng lồng) — làm nền cho nguy cơ tuyệt đối khi diễn giải ý nghĩa lâm sàng.

Từ chối (TuChoi — không đoán): giá trị không phải số; thời gian ≤ 0; biến cố, cờ tiểu thuần tập hay nhóm ngoài 0/1;
người ngoài tiểu thuần tập mà không phải ca (không thuộc mẫu ca–thuần tập); không có ca; tiểu thuần tập rỗng hoặc
thiếu một nhóm; một nhóm không có ca (HR không ước lượng được); cỡ thuần tập gốc không phải số nguyên hoặc nhỏ hơn số
người tiểu thuần tập + số ca ngoài tiểu thuần tập; phương pháp chính lạ; ma trận hiệp biến suy biến; Newton–Raphson
không hội tụ / hệ số phân kỳ.

Kiểm chéo (phan_tich_thiet_ke_dac_thu, loại `ca_thuan_tap`): R survival — coxph(Surv(start, stop, event), weights,
cluster = id, ties = "breslow") trên dữ liệu dạng đếm dựng lại cho từng cách đặt trọng số (ca ngoài tiểu thuần tập ⇒
khoảng (t − ε, t]; ca trong tiểu thuần tập theo Barlow ⇒ hai dòng (0, t − ε] trọng số 1/α và (t − ε, t] trọng số 1) +
tt(); SPSS MATRIX (SPSS không có Cox có trọng số với sai số chuẩn vững gốc — COXREG không nhận dạng đếm) cùng thuật
toán Newton–Raphson cho cả hai cách. nhóm × log t chỉ R kiểm. Cần bác sĩ kiểm chứng.

Ngoài phạm vi (từ chối hoặc ghi rõ, không tự chọn thay): tiểu thuần tập PHÂN TẦNG (trọng số theo tầng — Borgan
1999), phương sai Self–Prentice / Lin–Ying / Borgan (survival::cch), nhiều loại biến cố / nguy cơ cạnh tranh, hiệp
biến phân loại > 2 mức (mã hoá biến giả trước), cắt trái. Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import json
import math
from typing import Any, Dict, List, Mapping, Optional, Sequence

PHUONG_PHAP = ("prentice", "barlow")
NHAN_PHUONG_PHAP = {"prentice": "Prentice", "barlow": "Barlow"}
#: tiền tố khoá đối chiếu của từng cách đặt trọng số (R ghi, SPSS MATRIX lưu cùng tên)
TIEN_TO = {"prentice": "pr", "barlow": "ba"}
#: Peduzzi và cs. 1995 (PMID 8543964): dưới 10 biến cố mỗi biến, hệ số Cox lệch và KTC sai độ phủ
EPV_TOI_THIEU = 10
#: hệ số vượt ngưỡng này (|β| — HR > e²⁵) coi là phân kỳ: tách hoàn toàn/gần hoàn toàn
BETA_PHAN_KY = 25.0
Z975 = 1.959963984540054
#: tỷ suất mắc báo trên 1000 đơn vị người–thời gian (đơn vị của cột thời gian)
HE_SO_TY_SUAT = 1000.0
NGUON = [
    "Sharp SJ và cs. PLoS One 2014;9:e101176 (PMID 24972092, doi:10.1371/journal.pone.0101176) — phân tích và báo "
    "cáo thiết kế ca–thuần tập: Prentice, Barlow, sai số chuẩn vững, 5 khuyến nghị dùng cùng STROBE",
    "Barlow WE. Biometrics 1994;50:1064-72 (PMID 7786988) — trọng số nghịch đảo tỷ lệ chọn và phương sai vững",
    "Barlow WE và cs. J Clin Epidemiol 1999;52:1165-72 (PMID 10580779, doi:10.1016/s0895-4356(99)00102-x) — phân tích "
    "dữ liệu ca–thuần tập",
    "Therneau TM, Li H. Lifetime Data Anal 1999;5:99-112 (PMID 10408179, doi:10.1023/a:1009691327335) — tính mô hình "
    "ca–thuần tập bằng phần mềm Cox chuẩn (dạng đếm + trọng số + sai số chuẩn vững)",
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
        raise TuChoi(f"ca–thuần tập — dòng {i}: «{ten}» phải là số ({e})") from e
    if not math.isfinite(x):
        raise TuChoi(f"ca–thuần tập — dòng {i}: «{ten}» không hữu hạn")
    return x


def _nhi_phan(v: Any, ten: str, i: int, nghia: str) -> int:
    x = _so(v, ten, i)
    if x not in (0.0, 1.0):
        raise TuChoi(f"ca–thuần tập — dòng {i}: «{ten}» = {x:g}; phải là 0 hoặc 1 ({nghia})")
    return int(x)


def chuan_bi(hang: List[Dict[str, Any]], thoi_gian: str, bien_co: str, tieu_thuan_tap: str, nhom: str,
             n_thuan_tap: Any, hiep_bien: Optional[Sequence[str]] = None) -> Dict[str, Any]:
    """Mảng t, biến cố, cờ tiểu thuần tập, ma trận hiệp biến Z (cột đầu = nhóm) + tỷ lệ chọn α + kiểm hợp lệ."""
    np = _np()
    hb = list(hiep_bien or [])
    if nhom in hb:
        raise TuChoi(f"ca–thuần tập — «{nhom}» vừa là nhóm vừa là hiệp biến")
    t, e, s, Z = [], [], [], []
    for i, r in enumerate(hang, 1):
        ti = _so(r[thoi_gian], thoi_gian, i)
        if ti <= 0:
            raise TuChoi(f"ca–thuần tập — dòng {i}: «{thoi_gian}» = {ti:g} (thời gian phải > 0)")
        ei = _nhi_phan(r[bien_co], bien_co, i, "1 = ca, 0 = kiểm duyệt")
        si = _nhi_phan(r[tieu_thuan_tap], tieu_thuan_tap, i, "1 = trong tiểu thuần tập chọn ngẫu nhiên")
        if si == 0 and ei == 0:
            raise TuChoi(f"ca–thuần tập — dòng {i}: ngoài tiểu thuần tập mà không phải ca — người này không thuộc "
                         "mẫu ca–thuần tập (mẫu = tiểu thuần tập + mọi ca); kiểm lại cờ tiểu thuần tập")
        gi = _nhi_phan(r[nhom], nhom, i, "nhóm phơi nhiễm")
        t.append(ti)
        e.append(ei)
        s.append(si)
        Z.append([float(gi)] + [_so(r[c], c, i) for c in hb])
    if not t:
        raise TuChoi("ca–thuần tập — không có dòng dữ liệu")
    t, e, s, Z = np.array(t), np.array(e), np.array(s), np.array(Z, float)
    g = Z[:, 0]
    n_tieu = int(s.sum())
    n_ca_ngoai = int(((s == 0) & (e == 1)).sum())
    if not (e == 1).any():
        raise TuChoi("ca–thuần tập — không có ca nào")
    if n_tieu == 0:
        raise TuChoi("ca–thuần tập — tiểu thuần tập rỗng (không dòng nào có cờ 1)")
    for gg in (0.0, 1.0):
        if not ((s == 1) & (g == gg)).any():
            raise TuChoi(f"ca–thuần tập — tiểu thuần tập không có ai ở nhóm {gg:g}: không có tập nguy cơ so sánh")
        if not ((e == 1) & (g == gg)).any():
            raise TuChoi(f"ca–thuần tập — nhóm {gg:g} không có ca: HR không ước lượng được (tách hoàn toàn)")
    try:
        N = float(n_thuan_tap)
    except (TypeError, ValueError) as ex:
        raise TuChoi(f"ca–thuần tập — cỡ thuần tập gốc «n_thuan_tap» phải là số nguyên ({ex})") from ex
    if not math.isfinite(N) or N != int(N):
        raise TuChoi(f"ca–thuần tập — cỡ thuần tập gốc «n_thuan_tap» = {n_thuan_tap!r} phải là số nguyên")
    if N < n_tieu + n_ca_ngoai:
        raise TuChoi(f"ca–thuần tập — cỡ thuần tập gốc {int(N)} nhỏ hơn số người tiểu thuần tập ({n_tieu}) + số ca "
                     f"ngoài tiểu thuần tập ({n_ca_ngoai}) — mẫu phải nằm trong thuần tập gốc")
    if np.linalg.matrix_rank(np.column_stack([np.ones(len(t)), Z])) < Z.shape[1] + 1:
        raise TuChoi("ca–thuần tập — ma trận hiệp biến suy biến (hiệp biến hằng hoặc tổ hợp tuyến tính của nhau)")
    return {"t": t, "e": e, "s": s, "Z": Z, "he_so": ["nhom"] + hb, "N": int(N), "alpha": n_tieu / N,
            "n_tieu": n_tieu, "n_ca_ngoai": n_ca_ngoai}


# ─────────────────────────────── trọng số tập nguy cơ ───────────────────────────────
def trong_so(u, t, e, s, phuong_phap: str, alpha: float):
    """Ma trận trọng số W (số thời điểm × số người): W[c, i] = trọng số của người i trong tập nguy cơ tại thời điểm
    biến cố u[c] (0 = không thuộc tập nguy cơ). Ca tại chính thời điểm biến cố của mình luôn trọng số 1."""
    sau = t[None, :] > u[:, None]
    bang = t[None, :] == u[:, None]
    tieu = (s == 1)[None, :]
    ca = (e == 1)[None, :]
    if phuong_phap == "prentice":
        return ((tieu & (sau | bang)) | (~tieu & ca & bang)).astype(float)
    if phuong_phap == "barlow":
        return (tieu & (sau | (bang & ~ca))) / alpha + (bang & ca).astype(float)
    raise TuChoi(f"ca–thuần tập — phương pháp «{phuong_phap}» không có; chọn {' | '.join(PHUONG_PHAP)}")


def _khoi(m: int, n: int, p: int) -> int:
    """Số ca mỗi khối — giới hạn bộ nhớ ma trận khối × người × hệ số (~32 MB)."""
    return max(1, min(m, int(4e6 // max(1, n * (p + 1)))))


# ─────────────────────────────── Cox có trọng số (Breslow) ───────────────────────────────
def khop_cox(t, e, s, Z, phuong_phap: str, alpha: float, tt: Optional[int] = None) -> Dict[str, Any]:
    """Cox Breslow có trọng số tập nguy cơ theo `phuong_phap` bằng Newton–Raphson.

    Tính theo TỪNG ca (Breslow với trùng thời điểm = cộng từng ca với cùng tập nguy cơ): U = Σ_c (Z_c − Z̄_c),
    I = Σ_c (S2_c/S0_c − Z̄_c Z̄_cᵀ), phần dư điểm theo người Ur_i = 1{i là ca}(Z_i − Z̄_{c(i)}) − Σ_c P_ci (Z_i − Z̄_c)
    với P_ci = W_ci e^{η_i}/S0_c. `tt`: chỉ số cột của Z nhân log u thành hiệp biến phụ thuộc thời gian thêm vào cuối
    (kiểm định tỷ lệ). Trả β̂, Var vững DᵀD (D = Ur I⁻¹) và Var dựa mô hình I⁻¹ (chỉ để đối chiếu — KHÔNG hợp lệ cho
    ca–thuần tập)."""
    np = _np()
    ca = np.flatnonzero(e == 1)
    u_ca = t[ca]
    n, m = len(t), len(ca)
    p = Z.shape[1] + (tt is not None)
    B = _khoi(m, n, p)

    def zb(u):
        if tt is None:
            return np.broadcast_to(Z, (len(u),) + Z.shape)
        return np.concatenate([np.broadcast_to(Z, (len(u),) + Z.shape),
                               (Z[None, :, tt] * np.log(u)[:, None])[:, :, None]], axis=2)

    def tong(b, phan_du: bool = False):
        U, Info = np.zeros(p), np.zeros((p, p))
        Ur = np.zeros((n, p)) if phan_du else None
        for c0 in range(0, m, B):
            c1 = min(m, c0 + B)
            u, chi = u_ca[c0:c1], ca[c0:c1]
            W = trong_so(u, t, e, s, phuong_phap, alpha)
            Zb = zb(u)
            eta = np.einsum("bnp,p->bn", Zb, b)
            if eta.max() > 700:
                raise TuChoi("ca–thuần tập — hệ số phân kỳ (exp tràn số): tách hoàn toàn hoặc gần hoàn toàn")
            wr = W * np.exp(eta)
            S0 = wr.sum(1)
            Zbar = np.einsum("bn,bnp->bp", wr, Zb) / S0[:, None]
            Zc = Zb[np.arange(len(u)), chi, :]
            U += (Zc - Zbar).sum(0)
            S2 = np.einsum("bn,bnp,bnq->bpq", wr, Zb, Zb)
            Info += (S2 / S0[:, None, None] - np.einsum("bp,bq->bpq", Zbar, Zbar)).sum(0)
            if phan_du:
                np.add.at(Ur, chi, Zc - Zbar)
                Ur -= np.einsum("bn,bnp->np", wr / S0[:, None], Zb - Zbar[:, None, :])
        return U, Info, Ur

    b = np.zeros(p)
    buoc = np.full(p, np.inf)
    for _ in range(100):
        U, Info, _u = tong(b)
        try:
            buoc = np.linalg.solve(Info, U)
        except np.linalg.LinAlgError as ex:
            raise TuChoi("ca–thuần tập — ma trận thông tin suy biến (hiệp biến không thay đổi trong tập nguy "
                         "cơ)") from ex
        b = b + buoc
        if not np.all(np.isfinite(b)) or np.max(np.abs(b)) > BETA_PHAN_KY:
            raise TuChoi("ca–thuần tập — hệ số phân kỳ: tách hoàn toàn hoặc gần hoàn toàn (một nhóm/mức gần như "
                         "không có ca)")
        if np.max(np.abs(buoc)) < 1e-12:
            break
    if np.max(np.abs(buoc)) > 1e-8:
        raise TuChoi("ca–thuần tập — Newton–Raphson không hội tụ sau 100 vòng")
    _U, Info, Ur = tong(b, phan_du=True)
    Ii = np.linalg.inv(Info)
    D = Ur @ Ii
    return {"beta": b, "var_vung": D.T @ D, "var_mo_hinh": Ii, "n_ca": m}


# ─────────────────────────────── kiểm định tỷ lệ ───────────────────────────────
def kiem_ti_le(t, e, s, Z, phuong_phap: str, alpha: float) -> Dict[str, Any]:
    """Hazard tỷ lệ theo nhóm (Sharp 2014 khuyến nghị 5): mô hình chính thêm nhóm × log t, Wald vững cho hệ số đó.
    p nhỏ ⇒ HR của nhóm đổi theo thời gian — một con số HR là trung bình có trọng số khó diễn giải."""
    from scipy import stats  # noqa: PLC0415

    try:
        kq = khop_cox(t, e, s, Z, phuong_phap, alpha, tt=0)
    except TuChoi as ex:
        return {"ly_do": f"không khớp được mô hình có nhóm × log t ({ex})"}
    b = float(kq["beta"][-1])
    se = float(math.sqrt(kq["var_vung"][-1, -1]))
    z = b / se
    return {"uoc": b, "se": se, "z": z, "p": float(2 * stats.norm.sf(abs(z))),
            "phep": (f"Wald vững cho hệ số nhóm × log t trong mô hình {NHAN_PHUONG_PHAP[phuong_phap]} (hiệp biến phụ "
                     "thuộc thời gian)")}


# ─────────────────────────────── phân tích ───────────────────────────────
def _bang(ten: Sequence[str], beta, V) -> Dict[str, Any]:
    from scipy import stats  # noqa: PLC0415

    ra = {}
    for k, nm in enumerate(ten):
        b, sd = float(beta[k]), float(math.sqrt(V[k, k]))
        z = b / sd
        ra[nm] = {"uoc": b, "se": sd, "z": z, "p": float(2 * stats.norm.sf(abs(z))),
                  "ci_95": [b - Z975 * sd, b + Z975 * sd],
                  "hr": math.exp(b), "hr_ci_95": [math.exp(b - Z975 * sd), math.exp(b + Z975 * sd)]}
    return ra


def phan_tich(hang: List[Dict[str, Any]], thoi_gian: str, bien_co: str, tieu_thuan_tap: str, nhom: str,
              n_thuan_tap: Any, hiep_bien: Optional[Sequence[str]] = None,
              phuong_phap_chinh: Optional[str] = None) -> Dict[str, Any]:
    """Phân tích ca–thuần tập (xem docstring mô-đun). Trả kết quả đầy đủ cho tóm tắt G6 + bảng kết quả."""
    np = _np()
    chinh = (phuong_phap_chinh or "prentice").strip().lower()
    if chinh not in PHUONG_PHAP:
        raise TuChoi(f"ca–thuần tập — phương pháp chính «{phuong_phap_chinh}» không có; chọn "
                     f"{' | '.join(PHUONG_PHAP)} (SAP §4 khai)")
    d = chuan_bi(hang, thoi_gian, bien_co, tieu_thuan_tap, nhom, n_thuan_tap, hiep_bien)
    t, e, s, Z, ten, a = d["t"], d["e"], d["s"], d["Z"], d["he_so"], d["alpha"]
    g = Z[:, 0]
    dem = {}
    for nhan, m in (("0", g == 0), ("1", g == 1), ("tong", np.ones(len(t), bool))):
        dem[nhan] = {"mau": int(m.sum()), "tieu_thuan_tap": int((m & (s == 1)).sum()),
                     "ca": int((m & (e == 1)).sum()), "ca_trong": int((m & (e == 1) & (s == 1)).sum()),
                     "ca_ngoai": int((m & (e == 1) & (s == 0)).sum()),
                     "khong_ca_tieu": int((m & (e == 0) & (s == 1)).sum())}
    canh_bao: List[str] = []
    kq = {pp: khop_cox(t, e, s, Z, pp, a) for pp in PHUONG_PHAP}
    epv = dem["tong"]["ca"] / Z.shape[1]
    if epv < EPV_TOI_THIEU:
        canh_bao.append(f"EPV = {epv:.1f} (< {EPV_TOI_THIEU} ca mỗi hệ số): hệ số có thể lệch và KTC sai độ phủ "
                        "(Peduzzi và cs. 1995, PMID 8543964) — đọc thận trọng, cân nhắc bớt hiệp biến")
    # STROBE 14c (thời gian theo dõi) tính trên TIỂU THUẦN TẬP — mẫu ngẫu nhiên đại diện thuần tập gốc; ca ngoài tiểu
    # thuần tập chỉ góp mặt tại thời điểm biến cố nên không thuộc người–thời gian quan sát
    theo_doi = {nhan: {"tong": float(t[m & (s == 1)].sum()), "trung_vi": float(np.median(t[m & (s == 1)]))}
                for nhan, m in (("0", g == 0), ("1", g == 1), ("tong", np.ones(len(t), bool)))}
    ty_suat = {}
    for nhan in ("0", "1", "tong"):
        pt = theo_doi[nhan]["tong"] / a
        ty_suat[nhan] = {"ca": dem[nhan]["ca"], "nguoi_thoi_gian_uoc": pt,
                         "ty_suat": HE_SO_TY_SUAT * dem[nhan]["ca"] / pt}
    return {
        "cot": {"thoi_gian": thoi_gian, "bien_co": bien_co, "tieu_thuan_tap": tieu_thuan_tap, "nhom": nhom,
                "hiep_bien": list(hiep_bien or [])},
        "n": int(len(t)), "n_thuan_tap": d["N"], "ty_le_chon": a, "n_tieu_thuan_tap": d["n_tieu"],
        "n_ca": dem["tong"]["ca"], "n_ca_trong": dem["tong"]["ca_trong"], "n_ca_ngoai": d["n_ca_ngoai"],
        "dem": dem, "thoi_gian_khoang": [float(t.min()), float(t.max())], "theo_doi": theo_doi,
        "ty_suat": ty_suat, "he_so_ty_suat": HE_SO_TY_SUAT, "he_so": ten, "epv": epv,
        # số ca thêm mỗi đơn vị người–thời gian — số đo tuyệt đối cạnh HR (STROBE 2007 mục 16c)
        "chenh_ty_suat": ty_suat["1"]["ty_suat"] - ty_suat["0"]["ty_suat"],
        "prentice": _bang(ten, kq["prentice"]["beta"], kq["prentice"]["var_vung"]),
        "barlow": _bang(ten, kq["barlow"]["beta"], kq["barlow"]["var_vung"]),
        "phuong_phap_chinh": chinh, "uoc_luong_chinh": f"{chinh}.nhom",
        "ti_le": kiem_ti_le(t, e, s, Z, chinh, a),
        "nguon": list(NGUON), "canh_bao": canh_bao,
        "phuong_phap": (f"Cox có trọng số cho thiết kế ca–thuần tập — {NHAN_PHUONG_PHAP[chinh]} (phân tích chính) và "
                        f"{NHAN_PHUONG_PHAP[next(x for x in PHUONG_PHAP if x != chinh)]} (độ nhạy); sai số chuẩn "
                        "vững theo người (Barlow 1994); trùng thời điểm Breslow; KTC 95% và p của HR theo z (Wald); "
                        # câu này đi thẳng vào bản thảo G7 — KHÔNG viết «α = …»: ở đó α là mức ý nghĩa đã chốt
                        # (G7-AUTO-06 đối chiếu mọi «α = số» với SAP §12)
                        f"tỷ lệ chọn tiểu thuần tập {d['n_tieu']}/{d['N']}")}


def so_doi_chieu(kq: Dict[str, Any]) -> Dict[str, float]:
    """Đại lượng so với R/SPSS (cùng khoá ở kịch bản R và tệp CSV của SPSS MATRIX) — MỘT nguồn tên khoá.
    n · n_tieu · n_ca · n_ca_ngoai · alpha · ts_<nhóm> (tỷ suất) · pr_*/ba_* (Prentice/Barlow) · tt_* nhóm × log t."""
    ra: Dict[str, float] = {"n": kq["n"], "n_tieu": kq["n_tieu_thuan_tap"], "n_ca": kq["n_ca"],
                            "n_ca_ngoai": kq["n_ca_ngoai"], "alpha": kq["ty_le_chon"],
                            "ts_0": kq["ty_suat"]["0"]["ty_suat"], "ts_1": kq["ty_suat"]["1"]["ty_suat"]}
    for pp, tien_to in TIEN_TO.items():
        for k, h in kq[pp].items():
            ra |= {f"{tien_to}_{k}_uoc": h["uoc"], f"{tien_to}_{k}_se": h["se"]}
    tl = kq.get("ti_le") or {}
    if tl.get("uoc") is not None:
        ra |= {"tt_uoc": tl["uoc"], "tt_se": tl["se"]}
    return ra


def khoa_spss(py: Mapping[str, float]) -> List[str]:
    """SPSS MATRIX so mọi khoá trừ nhóm × log t (hiệp biến phụ thuộc thời gian — chỉ R tt() kiểm)."""
    return [k for k in py if not k.startswith("tt_")]


def ten_khoa_doi_chieu(ts: Dict[str, Any]) -> Sequence[str]:
    """Tên khoá R ghi ra (phụ thuộc hiệp biến đã khai — không phụ thuộc dữ liệu)."""
    he_so = ["nhom", *list(ts.get("covariates") or [])]
    return ("n", "n_tieu", "n_ca", "n_ca_ngoai", "alpha", "ts_0", "ts_1",
            *[f"{tt}_{k}_{x}" for tt in TIEN_TO.values() for k in he_so for x in ("uoc", "se")], "tt_uoc", "tt_se")


# ─────────────────────────────── kịch bản R (survival, dạng đếm) ───────────────────────────────
def kich_ban_r(ts: Dict[str, Any]) -> str:
    """Thân kịch bản R (sau phần đầu chung đọc `df` và hàm `ghi`) — tính ĐỘC LẬP với Python: dựng dữ liệu dạng đếm cho
    từng cách đặt trọng số (Therneau & Li 1999) rồi survival::coxph(weights, cluster = id, ties = "breslow").
    timefix = FALSE: khoảng (t − ε, t] không bị gộp với t khi ε nhỏ."""
    cv = list(ts.get("covariates") or [])
    ten = ["nhom", *cv]
    hb = "".join(f', ct_h{i} = as.numeric(df[["{c}"]])' for i, c in enumerate(cv))
    vp = " + ".join(["ct_g", *[f"ct_h{i}" for i in range(len(cv))]])
    chinh = (ts.get("phuong_phap_chinh") or "prentice").strip().lower()
    return "\n".join([
        "suppressPackageStartupMessages(library(survival))",
        f'd <- data.frame(id = seq_len(nrow(df)), ct_t = as.numeric(df[["{ts["thoi_gian"]}"]]), '
        f'ct_e = as.numeric(df[["{ts["bien_co"]}"]]), ct_s = as.numeric(df[["{ts["tieu_thuan_tap"]}"]]), '
        f'ct_g = as.numeric(df[["{ts["nhom"]}"]]){hb})',
        f'N <- {int(float(ts["n_thuan_tap"]))}; a <- sum(d$ct_s) / N',
        "ut <- sort(unique(d$ct_t[d$ct_e == 1])); eps <- min(c(diff(ut), ut[1])) / 2",
        "dem_prentice <- function(d) {",
        "  x <- d[d$ct_s == 1, ]; x$start <- 0; x$stop <- x$ct_t; x$ev <- x$ct_e; x$w <- 1",
        "  y <- d[d$ct_s == 0 & d$ct_e == 1, ]; y$start <- y$ct_t - eps; y$stop <- y$ct_t; y$ev <- 1; y$w <- 1",
        "  rbind(x, y) }",
        "dem_barlow <- function(d) {",
        "  x <- d[d$ct_s == 1 & d$ct_e == 0, ]; x$start <- 0; x$stop <- x$ct_t; x$ev <- 0; x$w <- 1 / a",
        "  y1 <- d[d$ct_s == 1 & d$ct_e == 1, ]; y1$start <- 0; y1$stop <- y1$ct_t - eps; y1$ev <- 0; y1$w <- 1 / a",
        "  y2 <- d[d$ct_e == 1, ]; y2$start <- y2$ct_t - eps; y2$stop <- y2$ct_t; y2$ev <- 1; y2$w <- 1",
        "  rbind(x, y1, y2) }",
        f"ten <- c({', '.join(json.dumps(x, ensure_ascii=False) for x in ten)})",
        "ctl <- coxph.control(timefix = FALSE, eps = 1e-12, iter.max = 100)",
        "for (pp in c(\"pr\", \"ba\")) {",
        "  dd <- if (pp == \"pr\") dem_prentice(d) else dem_barlow(d)",
        f"  m <- coxph(Surv(start, stop, ev) ~ {vp}, data = dd, weights = w, cluster = id, ties = \"breslow\", "
        "control = ctl)",
        "  for (k in seq_along(ten)) { ghi(paste0(pp, \"_\", ten[k], \"_uoc\"), coef(m)[k])",
        "    ghi(paste0(pp, \"_\", ten[k], \"_se\"), sqrt(m$var[k, k])) }",
        "  print(summary(m)) }",
        f'dd <- {"dem_prentice" if chinh == "prentice" else "dem_barlow"}(d)',
        f"mt <- coxph(Surv(start, stop, ev) ~ {vp} + tt(ct_g), data = dd, weights = w, cluster = id, "
        "ties = \"breslow\", tt = function(x, t, ...) x * log(t), control = ctl)",
        'ghi("tt_uoc", coef(mt)[["tt(ct_g)"]]); ghi("tt_se", sqrt(mt$var[length(coef(mt)), length(coef(mt))]))',
        'ghi("n", nrow(d)); ghi("n_tieu", sum(d$ct_s)); ghi("n_ca", sum(d$ct_e))',
        'ghi("n_ca_ngoai", sum(d$ct_s == 0 & d$ct_e == 1)); ghi("alpha", a)',
        "for (gg in 0:1) { pt <- sum(d$ct_t[d$ct_s == 1 & d$ct_g == gg]) / a",
        f'  ghi(paste0("ts_", gg), {HE_SO_TY_SUAT!r} * sum(d$ct_e[d$ct_g == gg]) / pt) }}',
        "print(table(tieu_thuan_tap = d$ct_s, ca = d$ct_e))",
    ]) + "\n"


# ─────────────────────────────── kịch bản SPSS (MATRIX) ───────────────────────────────
def _spss_newton(tien_to: str) -> List[str]:
    """Khối MATRIX: Newton–Raphson Cox Breslow có trọng số trên ma trận trọng số W (ca × người) đã dựng, phần dư điểm
    gộp theo người, Var vững DᵀD — cùng công thức `khop_cox` (không tt)."""
    return [
        "COMPUTE B = MAKE(P, 1, 0).", "COMPUTE BUOC = MAKE(P, 1, 1).", "COMPUTE VONG = 0.",
        "LOOP IF (MMAX(ABS(BUOC)) >= 1E-12 AND VONG < 100).",
        "COMPUTE VONG = VONG + 1.",
        "COMPUTE WR = W &* (ONES1M * T(EXP(X * B))).", "COMPUTE S0 = RSUM(WR).",
        "COMPUTE ZB = (WR * X) &/ (S0 * ONES1P).", "COMPUTE PW = WR &/ (S0 * ONES1N).",
        "COMPUTE A = T(CSUM(PW)).",
        "COMPUTE U = T(CSUM(XC - ZB)).",
        "COMPUTE INF = T(X &* (A * ONES1P)) * X - T(ZB) * ZB.",
        "COMPUTE BUOC = SOLVE(INF, U).", "COMPUTE B = B + BUOC.",
        "END LOOP.",
        "COMPUTE WR = W &* (ONES1M * T(EXP(X * B))).", "COMPUTE S0 = RSUM(WR).",
        "COMPUTE ZB = (WR * X) &/ (S0 * ONES1P).", "COMPUTE PW = WR &/ (S0 * ONES1N).",
        "COMPUTE A = T(CSUM(PW)).",
        "COMPUTE INF = T(X &* (A * ONES1P)) * X - T(ZB) * ZB.",
        "COMPUTE UR = MAKE(N, P, 0).", "COMPUTE UR(1:M, :) = XC - ZB.",
        "COMPUTE UR = UR - (X &* (A * ONES1P) - T(PW) * ZB).",
        "COMPUTE D = UR * INV(INF).", "COMPUTE V = T(D) * D.",
        f"COMPUTE KQ_{tien_to} = {{T(B), T(SQRT(DIAG(V)))}}.",
    ]


def kich_ban_spss(ts: Dict[str, Any], ra_csv: str) -> List[str]:
    """Thân cú pháp SPSS (sau GET DATA chung) — SPSS không có Cox có trọng số + sai số chuẩn vững gốc (COXREG không
    nhận dạng đếm hay trọng số tập nguy cơ đổi theo thời gian) ⇒ ngôn ngữ MATRIX: sắp ca lên đầu, dựng ma trận trọng
    số W (ca × người) theo từng cách đặt trọng số bằng phép so sánh từng phần tử, Newton–Raphson cùng công thức bộ
    máy; số đếm, tỷ lệ chọn và tỷ suất tính trong cùng MATRIX. CSV một dòng cùng tên khoá với `so_doi_chieu` (trừ
    tt_* — nhóm × log t chỉ R kiểm)."""
    import cau_noi_spss as CNS  # noqa: PLC0415

    cv = list(ts.get("covariates") or [])
    ten = ["nhom", *cv]
    N = int(float(ts["n_thuan_tap"]))
    khoa = ["n", "n_tieu", "n_ca", "n_ca_ngoai", "alpha", "ts_0", "ts_1",
            *[f"{TIEN_TO[pp]}_{k}_{x}" for pp in PHUONG_PHAP for x in ("uoc", "se") for k in ten]]
    luu = f"SAVE TRANSLATE /OUTFILE='{ra_csv}' /TYPE=CSV /ENCODING='UTF8' /FIELDNAMES /CELLS=VALUES /REPLACE /KEEP="
    return [
        "SET WORKSPACE=1000000.",
        f"COMPUTE ct_t = {ts['thoi_gian']}.", f"COMPUTE ct_e = {ts['bien_co']}.",
        f"COMPUTE ct_s = {ts['tieu_thuan_tap']}.", f"COMPUTE ct_g = {ts['nhom']}.",
        "SORT CASES BY ct_e (D).",
        "EXECUTE.",
        "MATRIX.",
        "GET TT /VARIABLES=ct_t.", "GET E /VARIABLES=ct_e.", "GET S /VARIABLES=ct_s.",
        f"GET X /VARIABLES={' '.join(['ct_g', *cv])}.",
        "COMPUTE N = NROW(TT).", "COMPUTE P = NCOL(X).", "COMPUTE M = CSUM(E).",
        f"COMPUTE ALF = CSUM(S) / {N}.",
        "COMPUTE G = X(:, 1).",
        f"COMPUTE TS0 = {HE_SO_TY_SUAT!r} * CSUM(E &* (1 - G)) / (CSUM(TT &* S &* (1 - G)) / ALF).",
        f"COMPUTE TS1 = {HE_SO_TY_SUAT!r} * CSUM(E &* G) / (CSUM(TT &* S &* G) / ALF).",
        "COMPUTE DEM = {N, CSUM(S), M, CSUM((1 - S) &* E), ALF, TS0, TS1}.",
        "COMPUTE UC = TT(1:M, 1).", "COMPUTE XC = X(1:M, :).",
        "COMPUTE ONES1M = MAKE(M, 1, 1).", "COMPUTE ONES1P = MAKE(1, P, 1).", "COMPUTE ONES1N = MAKE(1, N, 1).",
        "COMPUTE TN = ONES1M * T(TT).", "COMPUTE UM = UC * ONES1N.",
        "COMPUTE SAU = (TN > UM).", "COMPUTE BANG = (TN = UM).",
        "COMPUTE SM = ONES1M * T(S).", "COMPUTE EM = ONES1M * T(E).",
        "RELEASE TN, UM.",
        "* Prentice: tiểu thuần tập còn nguy cơ (trọng số 1) + ca ngoài tiểu thuần tập tại thời điểm biến cố của mình.",
        "COMPUTE W = SM &* (SAU + BANG) + (1 - SM) &* EM &* BANG.",
        *_spss_newton("PR"),
        "* Barlow: tiểu thuần tập trọng số 1/alpha trước khi thành ca; mọi ca tại thời điểm biến cố trọng số 1.",
        "COMPUTE W = SM &* (SAU + BANG &* (1 - EM)) / ALF + BANG &* EM.",
        *_spss_newton("BA"),
        "COMPUTE KQ = {DEM, KQ_PR, KQ_BA}.",
        "SAVE KQ /OUTFILE=* /VARIABLES=\n    " + CNS.goi_ds(khoa) + ".",
        "END MATRIX.",
        "FORMATS\n    " + CNS.goi_ds(khoa) + " (F24.15).",
        luu + "\n    " + CNS.goi_ds(khoa) + ".",
    ]
