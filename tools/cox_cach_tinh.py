"""Cox với CÁCH TÍNH do SAP định trước — trùng thời điểm Breslow, và một mô hình Cox chung cho biến nhóm từ ba mức.

Vì sao (23/12/2026): đối chứng khâu G6 bằng dữ liệu công khai (tools/doi_chung_da_thiet_ke.py, bài PROSPECT) cho thấy bộ
máy thiếu hai cách tính bài báo hay dùng. Đường mặc định (lifelines, Efron, biến nhóm là một cột số) giữ NGUYÊN; mô-đun
này chỉ chạy khi SAP §4 định trước, qua `run_stats_analysis --trung-thoi-diem breslow` hoặc `--cox-nhieu-nhanh chung`.
Bộ đọc DUY NHẤT của chữ SAP là `hop_dong_sap.cach_tinh_sap`; `chay_sap_g6.kiem_cach_tinh_sap` đối chiếu hai chiều.

  • Khả năng riêng phần Breslow hoặc Efron, Newton–Raphson có chia đôi bước, phương sai = nghịch đảo thông tin quan sát.
    Kiểm chéo R: `survival::coxph(Surv(t, e) ~ …, ties = "breslow" | "efron")` — số tham chiếu ghim trong test.
  • Mô hình chung: biến nhóm K mức ⇒ K−1 biến giả trong MỘT mô hình (mọi nhóm cùng một đường nguy cơ nền); tỷ số nguy cơ
    từng cặp «mức cao so với mức thấp» lấy bằng tương phản tuyến tính của hệ số và ma trận phương sai, nên không phụ
    thuộc mức nào được chọn làm chuẩn. Kèm kiểm định Wald K−1 bậc tự do cho cả biến nhóm.
  • Phần dư Schoenfeld (Grambsch & Therneau 1994, Biometrika 81:515–526) theo ĐÚNG cách xử lý trùng thời điểm của mô
    hình; biến đổi thời gian theo hạng (hạng trung bình khi trùng). Biến nhóm nhiều mức ⇒ một kiểm định K−1 bậc tự do.

Không có PII; chỉ nhận mảng số đã khoá. Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

from itertools import combinations
from typing import Any, Dict, List, Sequence

import numpy as np

CACH = ("efron", "breslow")
TEN_CACH = {"efron": "Efron", "breslow": "Breslow"}
SO_VONG_TOI_DA = 60
BETA_PHAN_KY = 30.0  # |β| trên thang hiệp biến đã chuẩn hoá — vượt ngưỡng là tách hoàn toàn (HR tràn số)


class KhongHoiTu(ValueError):
    """Mô hình không có nghiệm hữu hạn hoặc ma trận thông tin suy biến — không trả số nào."""


def ma_chu(v: Any) -> str:
    """Mã nhóm đọc được: 1.0 ⇒ «1», 1.5 ⇒ «1.5»."""
    x = float(v)
    return str(int(x)) if x.is_integer() else repr(x)


class _DuLieu:
    """Dữ liệu đã sắp theo thời gian + chỉ số cho tổng tích luỹ (tính một lần, dùng cho mọi vòng lặp)."""

    def __init__(self, t: Sequence[float], e: Sequence[int], X: np.ndarray, cach: str):
        if cach not in CACH:
            raise ValueError(f"cách xử lý trùng thời điểm phải thuộc {CACH}")
        t, e, X = np.asarray(t, float), np.asarray(e, float), np.asarray(X, float)
        if X.ndim != 2 or X.shape[0] != t.size or e.size != t.size:
            raise ValueError("kích thước thời gian/biến cố/hiệp biến không khớp")
        if not (np.isfinite(t).all() and np.isfinite(X).all() and np.isin(e, (0.0, 1.0)).all()):
            raise ValueError("cần thời gian, hiệp biến hữu hạn và biến cố mã 0/1")
        if not (e == 1).any():
            raise ValueError("không có biến cố")
        thu_tu = np.argsort(t, kind="stable")
        self.t, self.e = t[thu_tu], e[thu_tu] == 1
        self.tam = X.mean(axis=0)
        self.thang = X.std(axis=0)
        if (self.thang <= 1e-12 * np.maximum(1.0, np.abs(self.tam))).any():
            raise KhongHoiTu("ma trận thông tin suy biến: có hiệp biến là hằng số")
        self.X = (X[thu_tu] - self.tam) / self.thang
        self.i_bc = np.flatnonzero(self.e)                            # vị trí các biến cố, theo thời gian tăng
        moc, self.nhom_moc, dem = np.unique(self.t[self.i_bc], return_inverse=True, return_counts=True)
        self.dau = np.searchsorted(self.t, moc, side="left")          # tập nguy cơ tại mốc j = các dòng từ dau[j]
        bat_dau = np.concatenate([[0], np.cumsum(dem)[:-1]])
        thu_tu_trong_moc = np.arange(self.i_bc.size) - bat_dau[self.nhom_moc]
        # Efron: biến cố thứ l (0…d−1) của mốc bớt phần l/d của nhóm cùng biến cố khỏi tập nguy cơ; Breslow: không bớt
        self.c = thu_tu_trong_moc / dem[self.nhom_moc] if cach == "efron" else np.zeros(self.i_bc.size)
        self.dem, self.so_moc = dem, moc.size

    def _tong(self, gia_tri: np.ndarray) -> np.ndarray:
        """Σ trên tập nguy cơ trừ c·Σ trên nhóm cùng biến cố, tại từng biến cố."""
        nguy_co = np.cumsum(gia_tri[::-1], axis=0)[::-1][self.dau]
        cung = np.zeros((self.so_moc,) + gia_tri.shape[1:])
        np.add.at(cung, self.nhom_moc, gia_tri[self.i_bc])
        c = self.c.reshape((-1,) + (1,) * (gia_tri.ndim - 1))
        return nguy_co[self.nhom_moc] - c * cung[self.nhom_moc]

    def tinh(self, b: np.ndarray):
        """(ℓ, ∇ℓ, thông tin, x̄ tại từng biến cố)."""
        eta = self.X @ b
        m = float(eta.max())
        w = np.exp(eta - m)
        s0 = self._tong(w)
        tb = self._tong(w[:, None] * self.X) / s0[:, None]
        s2 = self._tong(w[:, None, None] * self.X[:, :, None] * self.X[:, None, :]) / s0[:, None, None]
        ll = float(eta[self.i_bc].sum() - (np.log(s0) + m).sum())
        return ll, (self.X[self.i_bc] - tb).sum(axis=0), s2.sum(axis=0) - tb.T @ tb, tb


def khop(t: Sequence[float], e: Sequence[int], X: np.ndarray, cach: str = "breslow") -> Dict[str, Any]:
    """Khớp Cox bằng Newton–Raphson. Trả β, ma trận phương sai (thang gốc của X) và phần dư Schoenfeld chưa co giãn kèm
    thời điểm biến cố. Không hội tụ, tách hoàn toàn, thông tin suy biến ⇒ KhongHoiTu (không trả số dở dang)."""
    d = _DuLieu(t, e, X, cach)
    b = np.zeros(d.X.shape[1])
    ll, grad, tt, tb = d.tinh(b)
    for _ in range(SO_VONG_TOI_DA):
        try:
            buoc = np.linalg.solve(tt, grad)
        except np.linalg.LinAlgError as exc:
            raise KhongHoiTu("ma trận thông tin suy biến: hiệp biến cộng tuyến hoặc không đổi trong tập "
                             "nguy cơ") from exc
        if not np.isfinite(buoc).all():
            raise KhongHoiTu("ma trận thông tin suy biến")
        he = 1.0
        while True:
            moi = b + he * buoc
            if np.abs(moi).max() > BETA_PHAN_KY:
                raise KhongHoiTu("hệ số phân kỳ: tách hoàn toàn hoặc gần hoàn toàn (một nhóm gần như không có biến cố)")
            ll_moi, g_moi, tt_moi, tb_moi = d.tinh(moi)
            if ll_moi >= ll - 1e-10 * (1 + abs(ll)) or he < 1e-4:
                break
            he /= 2
        b, ll, grad, tt, tb = moi, ll_moi, g_moi, tt_moi, tb_moi
        if np.abs(he * buoc).max() < 1e-11:
            break
    else:
        raise KhongHoiTu(f"Newton–Raphson không hội tụ sau {SO_VONG_TOI_DA} vòng")
    if np.linalg.cond(tt) > 1e12:
        raise KhongHoiTu("ma trận thông tin gần suy biến: hiệp biến cộng tuyến")
    V = np.linalg.inv(tt)
    tb_moc = np.zeros((d.so_moc, b.size))                             # Efron: trung bình x̄ của các biến cố cùng mốc
    np.add.at(tb_moc, d.nhom_moc, tb)
    phan_du = d.X[d.i_bc] - (tb_moc / d.dem[:, None])[d.nhom_moc]
    return {"beta": b / d.thang, "V": V / np.outer(d.thang, d.thang), "ll": ll, "so_bien_co": int(d.i_bc.size),
            "phan_du": phan_du * d.thang, "t_bien_co": d.t[d.i_bc]}


def kiem_schoenfeld(kq: Dict[str, Any], cot: Sequence[int]) -> Dict[str, Any]:
    """Kiểm định nguy cơ tỷ lệ cho KHỐI hệ số `cot` (một cột ⇒ đúng thống kê của lifelines/Grambsch–Therneau; K−1 biến
    giả của biến nhóm ⇒ một kiểm định K−1 bậc tự do, không phụ thuộc mức chuẩn). Thời gian đổi theo hạng trung bình."""
    from scipy import stats as st  # noqa: PLC0415

    g = st.rankdata(kq["t_bien_co"])
    g = g - g.mean()
    ss = float(g @ g)
    if ss <= 0:
        raise ValueError("mọi biến cố cùng một thời điểm — không kiểm được nguy cơ tỷ lệ")
    J = list(cot)
    u = (g @ kq["phan_du"]) @ kq["V"]
    chi2 = float(u[J] @ np.linalg.solve(kq["V"][np.ix_(J, J)], u[J]) * kq["so_bien_co"] / ss)
    return {"chi2": chi2, "bac_tu_do": len(J), "p": float(st.chi2.sf(chi2, len(J)))}


def cap_nhom(muc: Sequence[float]) -> List[tuple]:
    """Mọi cặp (mức so sánh, mức chuẩn) với mức so sánh > mức chuẩn, xếp theo chuẩn rồi theo mức so sánh."""
    return [(b, a) for a, b in combinations(sorted(muc), 2)]


def tuong_phan(kq: Dict[str, Any], so_cot_nhom: int, muc: Sequence[float]) -> List[Dict[str, Any]]:
    """Log HR, sai số chuẩn, p Wald của từng cặp nhóm từ MỘT mô hình chung (biến giả các mức trừ mức nhỏ nhất, xếp đầu
    ma trận hiệp biến)."""
    from scipy import stats as st  # noqa: PLC0415

    muc = sorted(muc)
    if so_cot_nhom != len(muc) - 1:
        raise ValueError("số cột biến giả không khớp số mức")
    ra = []
    for cao, thap in cap_nhom(muc):
        L = np.zeros(kq["beta"].size)
        for m, dau in ((cao, 1.0), (thap, -1.0)):
            if muc.index(m):
                L[muc.index(m) - 1] = dau
        b, se = float(L @ kq["beta"]), float(np.sqrt(L @ kq["V"] @ L))
        ra.append({"nhom": ma_chu(cao), "chuan": ma_chu(thap), "b": b, "se": se,
                   "p": float(2 * st.norm.sf(abs(b / se)))})
    return ra


def wald_chung(kq: Dict[str, Any], cot: Sequence[int]) -> Dict[str, Any]:
    """Kiểm định Wald «mọi nhóm có cùng nguy cơ» trên khối hệ số của biến nhóm."""
    from scipy import stats as st  # noqa: PLC0415

    J = list(cot)
    b = kq["beta"][J]
    chi2 = float(b @ np.linalg.solve(kq["V"][np.ix_(J, J)], b))
    return {"chi2": chi2, "bac_tu_do": len(J), "p": float(st.chi2.sf(chi2, len(J)))}


def mo_ta(trung_thoi_diem: str, cox_nhieu_nhanh: Any = None) -> str:
    """Câu «cách tính đã dùng» — in ở bảng kết quả, tóm tắt và bản thảo."""
    return (("một mô hình Cox chung cho mọi nhóm (tỷ số nguy cơ từng cặp), " if cox_nhieu_nhanh else "Cox, ")
            + f"trùng thời điểm theo {TEN_CACH[trung_thoi_diem]}")
