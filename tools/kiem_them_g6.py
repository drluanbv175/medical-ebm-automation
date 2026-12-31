#!/usr/bin/env python3
"""Hai phép kiểm thêm của lượt phân tích G6 (30/12/2026, người chấm độc lập tính lại ba đề tài giả lập).

1. `theo_doi_toi_moc` — kết cục «trong 3 năm» phân tích như có/không: người không có biến cố mà theo dõi chưa tới mốc
   thì CHƯA BIẾT kết cục, không phải «không». Đề tài thuần tập giả lập có 4.231/4.757 người như vậy (88,9%) mà bảng kết
   quả vẫn ghi «nguy cơ 3 năm» và tính số người cần theo dõi. Hàm đếm, nêu số, tính tỷ suất theo người-thời gian và một
   mô hình độ vững có số hạng bù thời gian theo dõi, DÁN NHÃN ngoài kế hoạch. Mô hình chính của SAP giữ nguyên.
2. `tuyen_tinh` — dạng tuyến tính của biến liên tục trong mô hình log hoặc logit: thêm số hạng bình phương, Wald. SAP
   hứa phép kiểm này ở §5 mà bộ máy chưa từng chạy. Lệch thì không đổi mô hình đã khoá: báo ước lượng của biến chính
   khi có thêm số hạng bình phương, dán nhãn ngoài kế hoạch; và chạy phân tích độ nhạy bằng đường cong bậc ba hạn chế mà
   khuôn SAP §5 định trước cho trường hợp này (31/12/2026: SAP hứa, bộ máy chưa chạy, bài vẫn khai «không có thay đổi»).

Không đo được thì ghi lý do, không bao giờ coi là đạt. Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import csv
import math
import re
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence

import numpy as np
import pandas as pd

NHAN_NGOAI_KE_HOACH = "phân tích thêm, ngoài kế hoạch"
NGUONG_CHUA_TOI_MOC = 5.0   # % người chưa tới mốc; tới đây thì vẫn gọi được là nguy cơ tới mốc
NGUONG_P = 0.05
SO_MUC_LIEN_TUC = 5         # dưới 5 giá trị khác nhau thì số hạng bình phương không cho biết gì thêm
_Z = 1.959963984540054
_NGAY = {"năm": 365.25, "tháng": 30.4375, "tuần": 7.0, "ngày": 1.0}
_MOC = re.compile(r"\btrong (?:vòng )?(\d+(?:[.,]\d+)?) (năm|tháng|tuần|ngày)\b(?! (?:qua|gần|trước))", re.I)
_THEO_DOI = re.compile(r"\s*(?:tổng )?thời gian theo dõi[^()]*\((?:tính bằng )?(năm|tháng|tuần|ngày)\)", re.I)


def _cot_tu_dien(study_dir: Path, study: str) -> List[Dict[str, str]]:
    for p in (Path(study_dir) / f"G5_REDCap_dictionary_{study}.csv", Path(study_dir) / "_bo-bien-rieng.csv"):
        try:
            with open(p, encoding="utf-8-sig", newline="") as f:
                hang = list(csv.DictReader(f))
        except (OSError, UnicodeDecodeError):
            continue
        if hang:
            return hang
    return []


def _o(r: Mapping[str, Any], *mau: str) -> str:
    return next((str(v or "").strip() for k, v in r.items() if k and any(m in k.lower() for m in mau)), "")


def nhan_bien(study_dir: Path, study: str) -> Dict[str, str]:
    """{tên biến: nhãn câu hỏi} của từ điển G5 (hoặc bộ biến riêng); không đọc được ⇒ {}."""
    return {_o(r, "variable"): _o(r, "field label") for r in _cot_tu_dien(study_dir, study) if _o(r, "variable")}


def nhan_nhom(study_dir: Path, study: str, cot: Optional[str]) -> Optional[Dict[str, Any]]:
    """{"bien", "nhan", "muc": {mã: chữ}} của biến chia nhóm — bảng ghi «Nhóm 0», «Nhóm 1» mà không nói 0 và 1 là ai."""
    r = next((r for r in _cot_tu_dien(study_dir, study) if cot and _o(r, "variable") == cot), None)
    if r is None:
        return None
    muc = {a.strip(): b.strip() for a, dau, b in (x.partition(",") for x in _o(r, "choices").split("|")) if dau}
    return {"bien": cot, "nhan": re.sub(r"\s*\([A-ZÀ-Ỹ\s]+\)$", "", _o(r, "field label")), "muc": muc} if muc else None


def bien_so_dem(study_dir: Path, study: str) -> set:
    """Biến ghi bằng SỐ thật (ô chữ có kiểm kiểu số nguyên hoặc số), không phải mã lựa chọn: ít mức vẫn là số đếm."""
    return {_o(r, "variable") for r in _cot_tu_dien(study_dir, study)
            if _o(r, "field type").lower() == "text" and re.match(r"integer|number", _o(r, "validation type"), re.I)}


def moc_ket_cuc(chu: Any) -> Optional[tuple]:
    """(số, đơn vị) của «trong 3 năm» trong nhãn kết cục; không có ⇒ None."""
    m = _MOC.search(str(chu or ""))
    return (float(m[1].replace(",", ".")), m[2].lower()) if m else None


def _so_gon(x: float) -> Any:
    return int(x) if float(x) == int(x) else x


def _ktc_ty_suat(d: int, t: float) -> List[float]:
    """KTC 95% chính xác (Garwood) của tỷ suất d biến cố trên t đơn vị thời gian."""
    from scipy import stats  # noqa: PLC0415

    return [0.0 if d == 0 else float(stats.chi2.ppf(0.025, 2 * d) / 2 / t),
            float(stats.chi2.ppf(0.975, 2 * (d + 1)) / 2 / t)]


def theo_doi_toi_moc(df: pd.DataFrame, outcome: str, group: Optional[str], covariates: Sequence[str],
                     nhan: Mapping[str, str], cum: Optional[str] = None) -> Optional[Dict[str, Any]]:
    """Khối `theo_doi_toi_moc` của tóm tắt G6. None khi kết cục không phải 0/1, nhãn không nêu mốc «trong X năm», hoặc
    dữ liệu không có biến «Thời gian theo dõi (đơn vị)»."""
    moc = moc_ket_cuc(nhan.get(outcome))
    cot = next((c for c in df.columns if _THEO_DOI.match(nhan.get(c, ""))), None)
    if not moc or not cot or outcome not in df.columns:
        return None
    don_vi = _THEO_DOI.match(nhan[cot])[1].lower()  # type: ignore[index]
    d = df[[outcome, cot] + ([group] if group and group in df.columns else [])].copy()
    d[outcome], d[cot] = pd.to_numeric(d[outcome], errors="coerce"), pd.to_numeric(d[cot], errors="coerce")
    d = d.dropna()
    if d.empty or not set(d[outcome].unique()) <= {0, 1} or (d[cot] < 0).any():
        return None
    toi = moc[0] * _NGAY[moc[1]] / _NGAY[don_vi]
    khong, chua = d[outcome] == 0, (d[outcome] == 0) & (d[cot] < toi * (1 - 1e-9))

    def dem(m: pd.Series) -> Dict[str, Any]:
        n, k = int(m.sum()), int((m & chua).sum())
        return {"n": n, "so_bien_co": int((m & ~khong).sum()), "khong_bien_co_du_moc": int((m & khong & ~chua).sum()),
                "khong_bien_co_chua_toi_moc": k, "pct_chua_toi_moc": round(k / n * 100, 1) if n else None}

    tat = pd.Series(True, index=d.index)
    ra: Dict[str, Any] = {"moc": {"so": _so_gon(moc[0]), "don_vi": moc[1]}, "cot": cot, "don_vi": don_vi,
                          "moc_theo_don_vi": round(toi, 2), **dem(tat),
                          "trung_vi_theo_doi": round(float(d[cot].median()), 2)}
    ra["du_moc"] = bool(int(chua.sum()) / len(d) * 100 <= NGUONG_CHUA_TOI_MOC)
    muc = sorted(d[group].unique()) if group in d.columns else []
    hai = len(muc) == 2
    if hai:
        ra["nhom"] = {str(_so_gon(g) if isinstance(g, (int, float, np.number)) else g): dem(d[group] == g) for g in muc}
    ra["ty_suat"] = _ty_suat(d, outcome, cot, group if hai else None, muc, _NGAY[don_vi] / _NGAY["năm"])
    if not ra["du_moc"]:
        if hai:
            ra["do_vung"] = _mo_hinh_bu(df, outcome, group, covariates, cot, cum)
        ten = f"{str(ra['moc']['so']).replace('.', ',')} {moc[1]}"
        pct = str(ra["pct_chua_toi_moc"]).replace(".", ",")
        ra["canh_bao"] = (f"{ra['khong_bien_co_chua_toi_moc']}/{ra['n']} người "
                          f"({pct}%) không ghi nhận biến cố nhưng được theo dõi ngắn hơn {ten}, nên chưa biết kết cục "
                          f"của họ ở mốc {ten}; tỷ lệ trong bảng là tỷ lệ ghi nhận trong "
                          f"thời gian theo dõi, không phải nguy cơ {ten}")
    return ra


def _ty_suat(d: pd.DataFrame, outcome: str, cot: str, group: Optional[str], muc: Sequence[Any],
             he_so_nam: float) -> Dict[str, Any]:
    ra: Dict[str, Any] = {"don_vi": "100 người–năm", "nhom": {}}
    tung = []
    for g in muc if group else [None]:
        x = d if group is None else d[d[group] == g]
        k, t = int(x[outcome].sum()), float(x[cot].sum()) * he_so_nam
        if t <= 0:
            return {"don_vi": "100 người–năm", "ly_do": "tổng thời gian theo dõi bằng 0"}
        ten = "Toàn bộ" if group is None else str(_so_gon(g) if isinstance(g, (int, float, np.number)) else g)
        ra["nhom"][ten] = {"so_bien_co": k, "nguoi_nam": round(t, 1), "ty_suat": round(k / t * 100, 2),
                           "CI_95": [round(v * 100, 2) for v in _ktc_ty_suat(k, t)]}
        tung.append((k, t))
    if len(tung) == 2 and all(k for k, _ in tung):
        (k0, t0), (k1, t1) = tung
        b, se = math.log(k1 / t1 / (k0 / t0)), math.sqrt(1 / k0 + 1 / k1)
        ra["ty_so_ty_suat"] = {"IRR": round(math.exp(b), 4),
                               "CI_95": [round(math.exp(b - _Z * se), 4), round(math.exp(b + _Z * se), 4)]}
    return ra


def _mo_hinh_bu(df: pd.DataFrame, outcome: str, group: str, covariates: Sequence[str], cot: str,
                cum: Optional[str]) -> Dict[str, Any]:
    """Poisson sai số vững với số hạng bù log(thời gian theo dõi), cùng hiệp biến với mô hình chính."""
    nen = {"nhan": NHAN_NGOAI_KE_HOACH, "bien": group,
           "mo_hinh": "Poisson sai số vững, có số hạng bù log(thời gian theo dõi)"}
    try:
        import statsmodels.api as sm  # noqa: PLC0415

        bien = [group, *[c for c in covariates if c in df.columns and c not in (group, cot)]]
        d = df[[outcome, cot, *bien]].apply(pd.to_numeric, errors="coerce")
        d = d.assign(_cum_=df[cum]).dropna() if cum else d.dropna()
        bo = int((d[cot] <= 0).sum())
        d = d[d[cot] > 0]
        kw: Dict[str, Any] = ({"cov_type": "cluster", "cov_kwds": {"groups": pd.factorize(d["_cum_"])[0]}} if cum
                              else {"cov_type": "HC0"})
        m = sm.GLM(d[outcome].astype(float), sm.add_constant(d[bien].astype(float), has_constant="add"),
                   family=sm.families.Poisson(), offset=np.log(d[cot].astype(float))).fit(maxiter=200, **kw)
        lo, hi = m.conf_int().loc[group]
        if not m.converged or not all(math.isfinite(v) for v in (lo, hi)):
            return {**nen, "error": "mô hình không hội tụ"}
        return {**nen, "n": int(len(d)), "IRR": round(float(np.exp(m.params[group])), 4),
                "CI_95": [round(float(np.exp(lo)), 4), round(float(np.exp(hi)), 4)],
                "p": round(float(m.pvalues[group]), 4),
                **({"bo_thoi_gian_0": bo} if bo else {})}
    except Exception as e:  # noqa: BLE001 — phân tích thêm hỏng thì ghi lý do, không đụng tới phân tích chính
        return {**nen, "error": str(e)[:200]}


def _duong_cong(khop: Any, X: pd.DataFrame, bien: Sequence[str], nhom: str) -> Dict[str, Any]:
    """Đưa từng biến trong `bien` vào mô hình bằng đường cong bậc ba hạn chế bốn nút (phân vị 5, 35, 65, 95) thay dạng
    đường thẳng, trả ước lượng của biến chính `nhom`. Không đặt được nút hoặc không khớp được ⇒ ghi lý do, không bịa
    số."""
    from phan_tich_thiet_ke_dac_thu import PHAN_VI_NUT, co_so_spline  # noqa: PLC0415

    ra: Dict[str, Any] = {"bien": nhom, "bien_cong": list(bien), "so_nut": len(PHAN_VI_NUT),
                          "phan_vi_nut": [round(100 * v) for v in PHAN_VI_NUT]}
    them: Dict[str, pd.Series] = {}
    for c in bien:
        z = ((X[c] - X[c].mean()) / X[c].std()).to_numpy()  # thang độ lệch chuẩn: cùng không gian cột, ổn định số hơn
        nut = [float(v) for v in np.quantile(z, PHAN_VI_NUT)]
        if min(np.diff(nut)) <= 0:
            return {**ra, "ly_do": f"{c} có quá ít giá trị khác nhau để đặt {len(PHAN_VI_NUT)} nút"}
        them.update({f"_dc{j}_{c}": pd.Series(cot, index=X.index) for j, cot in enumerate(co_so_spline(z, nut).T, 1)})
    try:
        m = khop(them)
    except Exception as e:  # noqa: BLE001 — phân tích thêm hỏng thì ghi lý do, không đụng tới phân tích chính
        return {**ra, "ly_do": str(e)[:160]}
    if m is None:
        return {**ra, "ly_do": "mô hình có đường cong bậc ba không hội tụ"}
    lo, hi = m.conf_int().loc[nhom]
    return {**ra, "uoc_luong": round(float(np.exp(m.params[nhom])), 4),
            "CI_95": [round(float(np.exp(lo)), 4), round(float(np.exp(hi)), 4)], "p": round(float(m.pvalues[nhom]), 4)}


def tuyen_tinh(df: pd.DataFrame, outcome: str, nhom: Sequence[str], covariates: Sequence[str], ho: str,
               cum: Optional[str] = None) -> Optional[Dict[str, Any]]:
    """Kiểm dạng tuyến tính của từng biến liên tục (biến nhóm liên tục cũng xét) trong mô hình `ho` = "poisson" (log,
    sai số vững) hoặc "logistic" (logit). `nhom`: cột của biến chính. Không có biến liên tục ⇒ None."""
    bien = [c for c in dict.fromkeys([*nhom, *covariates]) if c in df.columns]
    lien_tuc = [c for c in bien if pd.api.types.is_numeric_dtype(df[c]) and df[c].dropna().nunique() > 2]
    if not lien_tuc:
        return None
    ra: Dict[str, Any] = {"phep_kiem": "thêm số hạng bình phương vào mô hình đầy đủ, kiểm định Wald"
                                       + (" với sai số vững" if ho == "poisson" or cum else ""), "bien": []}
    import statsmodels.api as sm  # noqa: PLC0415

    d = df[[outcome, *bien]].apply(pd.to_numeric, errors="coerce")
    d = d.assign(_cum_=df[cum]).dropna() if cum else d.dropna()
    kw: Dict[str, Any] = ({"cov_type": "cluster", "cov_kwds": {"groups": pd.factorize(d["_cum_"])[0]}} if cum
                          else {"cov_type": "HC0"} if ho == "poisson" else {})
    y, X = d[outcome].astype(float), d[bien].astype(float)

    def khop(them: Dict[str, pd.Series]) -> Any:
        Z = sm.add_constant(X.assign(**them), has_constant="add")
        if ho == "poisson":
            m = sm.GLM(y, Z, family=sm.families.Poisson()).fit(maxiter=200, **kw)
            return m if m.converged else None
        m = sm.Logit(y, Z).fit(disp=False, maxiter=200, **kw)
        return m if m.mle_retvals.get("converged") else None

    vuong = {}
    for c in lien_tuc:
        so_muc = int(X[c].nunique())
        if so_muc < SO_MUC_LIEN_TUC:
            ra["bien"].append({"bien": c, "ly_do": f"chưa đo: chỉ có {so_muc} giá trị khác nhau"})
            continue
        z = (X[c] - X[c].mean()) / X[c].std()
        try:
            m = khop({"_bp_": z ** 2})
            p = float(m.pvalues["_bp_"]) if m is not None else math.nan
        except Exception as e:  # noqa: BLE001 — một biến không khớp được thì ghi lý do, biến khác vẫn kiểm
            ra["bien"].append({"bien": c, "ly_do": f"chưa đo: {str(e)[:120]}"})
            continue
        if not math.isfinite(p):
            ra["bien"].append({"bien": c, "ly_do": "chưa đo: mô hình có số hạng bình phương không hội tụ"})
            continue
        lech = p < NGUONG_P
        ra["bien"].append({"bien": c, "p": round(p, 4), "ket_qua": "lech" if lech else "khong_thay_lech"})
        if lech and c not in nhom:
            vuong[f"_bp_{c}"] = z ** 2
    if vuong and len(nhom) == 1:
        try:
            m = khop(vuong)
        except Exception:  # noqa: BLE001
            m = None
        if m is not None:
            lo, hi = m.conf_int().loc[nhom[0]]
            ra["do_vung"] = {"nhan": NHAN_NGOAI_KE_HOACH, "bien": nhom[0],
                             "them": [k[4:] + "²" for k in vuong],
                             "uoc_luong": round(float(np.exp(m.params[nhom[0]])), 4),
                             "CI_95": [round(float(np.exp(lo)), 4), round(float(np.exp(hi)), 4)],
                             "p": round(float(m.pvalues[nhom[0]]), 4)}
        ra["duong_cong"] = _duong_cong(khop, X, [k[4:] for k in vuong], nhom[0])
    return ra


def dong_theo_doi(k: Any) -> List[str]:
    """Các dòng chữ ghi dưới Bảng 2 (tệp .txt)."""
    if not isinstance(k, dict) or not k.get("canh_bao"):
        return []
    ra = [f"  ⚠ {k['canh_bao']}."]
    for g, x in ((k.get("ty_suat") or {}).get("nhom") or {}).items():
        ra.append(f"    Nhóm {g}: {x['so_bien_co']} biến cố / {x['nguoi_nam']} người–năm = {x['ty_suat']} trên 100 "
                  f"người–năm (KTC 95% {x['CI_95'][0]}–{x['CI_95'][1]})")
    v = k.get("do_vung") or {}
    if v.get("IRR") is not None:
        ra.append(f"    {v['mo_hinh']}: IRR {v['IRR']} (KTC 95% {v['CI_95'][0]}–{v['CI_95'][1]}); p = {v['p']} "
                  f"[{v['nhan']}]")
    return ra


def bo_nnt(res: Dict[str, Any], k: Any) -> Dict[str, Any]:
    """Gỡ NNT khỏi kết quả kết cục chính khi phần theo dõi chưa tới mốc là đáng kể; ghi lý do."""
    if not isinstance(k, dict) or k.get("du_moc") is not False or not isinstance(res, dict):
        return res
    m = k["moc"]
    pct, moc = str(k["pct_chua_toi_moc"]).replace(".", ","), f"{str(m['so']).replace('.', ',')} {m['don_vi']}"
    return {**{a: b for a, b in res.items() if a not in ("nnt", "nnt_chinh_xac", "nnt_ci_95", "nnt_tu")},
            "nnt_ghi_chu": f"không tính: {pct}% người không có biến cố và được theo dõi ngắn hơn {moc}, nên hiệu số "
                           "nguy cơ tới mốc này chưa ước lượng được"}
