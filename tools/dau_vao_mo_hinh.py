#!/usr/bin/env python3
"""Luật đầu vào chung cho MỌI họ mô hình của khâu G6 (23/12/2026) — chặn số sai trước khi khớp mô hình.

Ba lỗi đã tái hiện trên dữ liệu giả, mã thoát 0, không cảnh báo:
  • cột biến cố của Cox mã 1/2 ⇒ HR 2,40 thay vì 3,06 và đếm 1061 biến cố trên 600 người; mã 0/1/2 ⇒ mã 2 (biến cố
    khác) bị tính là biến cố; gán đa trị ghép cặp còn đảo chiều tỷ số chênh;
  • hai hiệp biến cộng tuyến hoàn toàn ⇒ mô hình tuyến tính chia hệ số cho hai biến, KTC hẹp như thật;
  • hiệp biến gõ sai tên bị bỏ khỏi mô hình mà không nói gì ⇒ bảng «hiệu chỉnh» thiếu biến SAP đã định.

Luật ở đây, bộ máy (`run_stats_analysis.py`) và lớp kiểm đặc tả (`chay_sap_g6.py kiem`) chỉ GỌI:
  • `kiem_01`      — biến cố và kết cục nhị phân chỉ nhận 0/1 (True/False); dùng đúng `ma_01` của bộ máy đặc thù;
  • `hiep_bien_co` — hiệp biến không có trong dữ liệu ⇒ dừng, nêu tên;
  • `cot_phu_thuoc`, `loi_thieu_hang` — ma trận thiếu hạng ⇒ nêu cột hằng và các biến phụ thuộc nhau;
  • `kiem_dac_ta`  — hiệp biến của đặc tả không có trong từ điển biến ⇒ lỗi trước khi chạy.

Mô-đun nhẹ (không nạp statsmodels/lifelines) để phép thử và kiểm đột biến chạy nhanh. Không đọc hay in dữ liệu cá
nhân: câu lỗi chỉ nêu tên cột và mã gặp phải."""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Any, Iterable, Sequence

if str(Path(__file__).resolve().parent) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np
import pandas as pd
import phan_tich_thiet_ke_dac_thu as PTD

#: phần dư tương đối dưới ngưỡng này ⇒ cột là tổ hợp tuyến tính của các cột trước (cùng mức `tol` của lm trong R)
NGUONG_PHU_THUOC = 1e-7
#: gợi ý khi biến cố sống còn mang cả 0, 1 và mã khác
GOI_Y_CANH_TRANH = (" — nếu mã 2 là biến cố cạnh tranh (vd tử vong do nguyên nhân khác) thì khai phân tích nguy cơ "
                    'cạnh tranh (loai_dac_thu: "canh_tranh"), không gộp vào biến cố chính')


class LoiDauVao(ValueError):
    """Đầu vào của mô hình trái luật (mã khác 0/1, hiệp biến vắng) — lỗi đặc tả, không phải mô hình không hội tụ."""


# ── biến cố, kết cục nhị phân ────────────────────────────────────────────────────────────────────────
def kiem_01(cot: pd.Series, ten: str, vai: str, *, song_con: bool = False) -> None:
    """Giá trị không trống của `cot` phải là 0/1 (hoặc True/False); khác ⇒ LoiDauVao nêu mã gặp phải."""
    muc = list(pd.unique(cot.dropna()))
    try:
        PTD.ma_01(muc, ten, vai)
    except PTD.TuChoi as e:
        so = {float(v) for v in muc if _la_so(v)}
        raise LoiDauVao(str(e) + (GOI_Y_CANH_TRANH if song_con and {0.0, 1.0, 2.0} <= so else "")) from None


def _la_so(v: Any) -> bool:
    try:
        float(v)
    except (TypeError, ValueError):
        return False
    return True


def ve_so_01(cot: pd.Series) -> pd.Series:
    """Cột 0/1 đã qua `kiem_01`: kiểu số giữ nguyên; True/False và «0»/«1» dạng chữ ⇒ số (ô trống vẫn trống)."""
    if pd.api.types.is_numeric_dtype(cot) and not pd.api.types.is_bool_dtype(cot):
        return cot
    so = cot.map(lambda v: np.nan if pd.isna(v) else float(v)).astype(float)
    return so if so.isna().any() else so.astype(int)


# ── hiệp biến vắng ───────────────────────────────────────────────────────────────────────────────────
def hiep_bien_co(covariates: Iterable[str], cot_du_lieu: Iterable[str]) -> list[str]:
    """Danh sách hiệp biến nguyên vẹn; biến không có trong dữ liệu ⇒ LoiDauVao nêu tên (trước đây bị bỏ im lặng)."""
    ds, co = list(covariates), set(cot_du_lieu)
    vang = [c for c in ds if c not in co]
    if vang:
        raise LoiDauVao(f"hiệp biến không có trong dữ liệu: {', '.join(map(str, vang))} — sửa tên trong đặc tả; bộ máy "
                        "không tự bỏ biến SAP đã định khỏi mô hình")
    return ds


# ── ma trận thiếu hạng ───────────────────────────────────────────────────────────────────────────────
def cot_phu_thuoc(X: pd.DataFrame, bo_ghep: Sequence[Any] | None = None) -> list[list[str]]:
    """Các nhóm cột làm ma trận dự báo thiếu hạng; [] khi đủ hạng. Nhóm MỘT tên = cột hằng; nhóm nhiều tên = cột đầu là
    tổ hợp tuyến tính của các cột sau. Mọi mô hình có hằng số (hoặc nguy cơ nền) ⇒ xét sau khi trừ trung bình; mô hình
    ghép cặp khử hằng số của từng bộ ⇒ trừ trung bình TRONG bộ (`bo_ghep`)."""
    ten = [str(c) for c in X.columns]
    M = X.to_numpy(dtype=float)
    if not len(M) or not ten:
        return []
    co = np.abs(M).max(axis=0)
    if bo_ghep is None:
        M = M - M.mean(axis=0)
    else:
        M = M - pd.DataFrame(M).groupby(pd.factorize(pd.Series(list(bo_ghep)))[0]).transform("mean").to_numpy()
    do_dai = np.linalg.norm(M, axis=0)
    ra: list[list[str]] = []
    giu: list[int] = []
    Q = np.zeros((len(M), len(ten)))  # cơ sở trực chuẩn của các cột đã giữ
    for j in range(len(ten)):
        if do_dai[j] <= NGUONG_PHU_THUOC * max(co[j], np.finfo(float).tiny):
            ra.append([ten[j]])
            continue
        v = u = M[:, j] / do_dai[j]
        for _ in range(2):  # trực giao hoá hai lần: sai số làm tròn không tích luỹ
            u = u - Q[:, :len(giu)] @ (Q[:, :len(giu)].T @ u)
        con_lai = float(np.linalg.norm(u))
        if con_lai <= NGUONG_PHU_THUOC:
            he = np.linalg.lstsq(M[:, giu] / do_dai[giu], v, rcond=None)[0]
            ra.append([ten[j], *(ten[g] for g, h in zip(giu, he) if abs(h) > NGUONG_PHU_THUOC)])
            continue
        Q[:, len(giu)] = u / con_lai
        giu.append(j)
    return ra


def cau_thieu_hang(nhom: list[list[str]]) -> str:
    """Câu lỗi nêu tên cột hằng và các biến phụ thuộc nhau (cùng lời với bộ máy thiết kế đặc thù)."""
    ve = []
    hang = [n[0] for n in nhom if len(n) == 1]
    if hang:
        ve.append(f"cột hằng (một giá trị duy nhất): {', '.join(hang)}")
    ve += [f"«{n[0]}» là tổ hợp tuyến tính của {', '.join(f'«{t}»' for t in n[1:])}" for n in nhom if len(n) > 1]
    return ("ma trận dự báo suy biến (một biến là hằng số hoặc tổ hợp tuyến tính của các biến khác): " + "; ".join(ve)
            + " — bỏ biến thừa khỏi mô hình theo SAP rồi chạy lại")


def loi_thieu_hang(X: pd.DataFrame, bo_ghep: Sequence[Any] | None = None) -> str:
    """Câu lỗi khi `X` thiếu hạng, "" khi đủ hạng."""
    nhom = cot_phu_thuoc(X, bo_ghep)
    return cau_thieu_hang(nhom) if nhom else ""


def ma_tran(df: pd.DataFrame, cot: Sequence[str]) -> pd.DataFrame:
    """Ma trận dự báo như các mô hình dựng: cột chữ ⇒ biến giả bỏ mức đầu, ép float."""
    return pd.get_dummies(df[list(dict.fromkeys(cot))], drop_first=True).astype(float)


def he_so_vif(X: pd.DataFrame, nhom: dict[str, Sequence[str]] | None = None) -> list[dict[str, Any]]:
    """Hệ số phóng đại phương sai của từng biến trong ma trận dự báo `X` (không có hằng số), lớn trước.

    Biến một cột: VIF = 1/(1 − R²). Biến phân loại nhiều cột giả (`nhom` = {tên biến: các cột}): GVIF^(1/bậc tự do) của
    Fox và Monette 1992 (J Am Stat Assoc 87:178–183), so được với cùng ngưỡng của VIF; tính riêng từng cột giả thì kết
    quả đổi theo mức tham chiếu. Dưới hai biến, hoặc thiếu hạng ⇒ []."""
    nhom = {str(k): [c for c in v if c in X.columns] for k, v in (nhom or {}).items()}
    trong = {c for v in nhom.values() for c in v}
    khoi = [(k, v) for k, v in nhom.items() if v] + [(str(c), [c]) for c in X.columns if c not in trong]
    if len(khoi) < 2:
        return []
    with np.errstate(all="ignore"):
        R = np.corrcoef(np.asarray(X, float), rowvar=False)
    tt = {c: i for i, c in enumerate(X.columns)}
    dau, tong = np.linalg.slogdet(R)
    if not (np.isfinite(R).all() and dau > 0):
        return []
    ra = []
    for ten, cot in khoi:
        a = [tt[c] for c in cot]
        b = [i for i in range(len(R)) if i not in a]
        log_gvif = np.linalg.slogdet(R[np.ix_(a, a)])[1] + np.linalg.slogdet(R[np.ix_(b, b)])[1] - tong
        ra.append({"bien": ten, "vif": round(float(np.exp(log_gvif / len(a))), 2), "bac_tu_do": len(a)})
    return sorted(ra, key=lambda r: -r["vif"])


def da_cong_tuyen(df: pd.DataFrame, cot: Sequence[str], can_du: Sequence[str],
                  nhom: dict[str, Sequence[str]] | None = None, bo_ghep: str | None = None) -> dict[str, Any] | None:
    """Khối `da_cong_tuyen` của tóm tắt G6 (27/12/2026: SAP khuôn hứa «VIF < 5» mà chưa lượt nào tính): VIF của các biến
    trong mô hình hiệu chỉnh, trên người có đủ kết cục (`can_du`) và mọi biến. Ghép cặp cá thể ⇒ tính trên chênh lệch
    với trung bình của bộ, vì mô hình có điều kiện chỉ dùng khác biệt trong bộ. Một biến, thiếu hạng ⇒ None."""
    cot = [c for c in dict.fromkeys(cot) if c in df.columns and c != bo_ghep]
    ghep = [bo_ghep] if bo_ghep and bo_ghep in df.columns else []
    du = df[list(dict.fromkeys([*cot, *(c for c in can_du if c in df.columns), *ghep]))].dropna()
    if len(cot) < 2 or len(du) <= len(cot) + 1:
        return None
    X = ma_tran(du, cot)
    chu = {c: [t for t in X.columns if str(t).startswith(f"{c}_")] for c in cot if c not in X.columns}
    nhom = {**chu, **(nhom or {})}
    if ghep:
        X = X - X.groupby(du[bo_ghep]).transform("mean")
    vif = he_so_vif(X, nhom)
    return {"n": len(du), "bien": vif} if vif else None


def loi_thieu_hang_du_lieu(df: pd.DataFrame, cot: Sequence[str], bo_ghep: str | None = None) -> str:
    """Thiếu hạng NGAY TRONG DỮ LIỆU: quan hệ còn đúng trên mọi người có đủ các cột dính líu, nên phân tích ca đầy đủ
    hay gán đa trị đều hỏng ⇒ dừng cả lượt. Quan hệ chỉ xuất hiện vì bỏ người thiếu số liệu ⇒ "" (hàm mô hình ca đầy đủ
    tự báo lỗi, gán đa trị vẫn chạy). `bo_ghep` = tên cột mã bộ ghép: xét thêm quan hệ TRONG bộ — gán đa trị gán riêng
    từng biến nên làm mờ quan hệ đó và ra số vô nghĩa; biến hằng trong mọi bộ đã có câu lỗi riêng của bộ máy."""
    bo_ghep = bo_ghep if bo_ghep in df.columns else None  # cột bộ ghép vắng: hàm mô hình đã có câu lỗi riêng
    cot = [c for c in dict.fromkeys(cot) if c != bo_ghep]
    ghep = [bo_ghep] if bo_ghep else []
    day_du = df[cot + ghep].dropna()
    if len(day_du) <= len(cot) + 1:
        return ""
    X = ma_tran(day_du, cot)
    goc = {t: c for c in cot for t in X.columns if t == c or (c not in X.columns and str(t).startswith(f"{c}_"))}
    that: list[list[str]] = []
    for trong_bo in ([False, True] if bo_ghep else [False]):
        for n in cot_phu_thuoc(X, day_du[bo_ghep] if trong_bo else None):
            if n in that or (trong_bo and len(n) == 1):
                continue
            lien = list(dict.fromkeys(goc.get(t, t) for t in n))
            d2 = df[lien + ghep].dropna()
            if any(set(m) <= set(n) for m in cot_phu_thuoc(ma_tran(d2, lien), d2[bo_ghep] if trong_bo else None)):
                that.append(n)
    return cau_thieu_hang(that) if that else ""


# ── lớp kiểm đặc tả ──────────────────────────────────────────────────────────────────────────────────
def kiem_dac_ta(ds: list, da_khai: set[str]) -> list[str]:
    """Hiệp biến của đặc tả (gồm biến thay thế trong quy tắc EPV) không có trong từ điển biến của đề tài ⇒ lỗi trước khi
    chạy. `da_khai` = tên thường của mọi biến đã khai; rỗng (chưa có từ điển) ⇒ không kết luận."""
    loi: list[str] = []
    if not da_khai:
        return loi
    for pt in ds:
        ts = pt.get("tham_so") if isinstance(pt, dict) else None
        if not isinstance(ts, dict):
            continue
        ch = ts.get("cau_hinh") if isinstance(ts.get("cau_hinh"), dict) else {}
        cov = [c for noi in (ts, ch) if isinstance(noi.get("covariates"), list) for c in noi["covariates"]]
        epv = ts.get("quy_tac_epv") if isinstance(ts.get("quy_tac_epv"), dict) else {}
        thay = [moi for bu in epv.get("buoc") or [] if isinstance(bu, dict) and isinstance(bu.get("thay"), dict)
                for moi in bu["thay"].values()]
        vang = [str(c) for c in dict.fromkeys([*cov, *thay]) if str(c).casefold() not in da_khai]
        if vang:
            loi.append(f"{pt.get('id')}: hiệp biến không có trong từ điển biến của đề tài: {', '.join(vang)} — sửa tên "
                       "trong đặc tả hoặc khai biến (từ điển G5 / `_bien-phai-sinh.csv`)")
    return loi
