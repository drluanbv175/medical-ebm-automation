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
  • Dữ liệu theo cụm (24/12/2026): phương sai sandwich của Lin & Wei (J Am Stat Assoc 1989;84:1074–1078) cộng phần dư
    điểm (score residual) trong từng cụm; hệ số không đổi. Phần dư điểm theo ĐÚNG cách xử lý trùng thời điểm, nên khớp
    R `coxph(…, cluster = )` ở cả Efron lẫn Breslow (statsmodels và lifelines chỉ khớp ở Breslow). Không có hệ số chỉnh
    ít cụm, như R.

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
        self.thu_tu = thu_tu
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

    def phan_du_diem(self, b: np.ndarray) -> np.ndarray:
        """Phần dư điểm của từng người (thứ tự dòng gốc), thang hiệp biến đã chuẩn hoá; tổng theo người = ∇ℓ(b).

        Người i đóng góp δᵢ(xᵢ − x̄) trừ wᵢ·Σ(xᵢ − x̄ₗ)/S0ₗ trên mọi biến cố xảy ra khi i còn trong tập nguy cơ. Efron: ở
        chính mốc có biến cố của mình, người i chỉ còn phần (1 − l/d) trong tập nguy cơ của biến cố thứ l."""
        eta = self.X @ b
        w = np.exp(eta - float(eta.max()))
        s0 = self._tong(w)
        tb = self._tong(w[:, None] * self.X) / s0[:, None]
        h, g = 1.0 / s0, tb / s0[:, None]
        den = np.searchsorted(self.t[self.i_bc], self.t, side="right")          # số biến cố có thời điểm ≤ tᵢ
        a = np.concatenate([[0.0], np.cumsum(h)])[den]
        c = np.concatenate([np.zeros((1, b.size)), np.cumsum(g, axis=0)])[den]
        bot_h, bot_g = np.zeros(self.so_moc), np.zeros((self.so_moc, b.size))
        tb_moc = np.zeros((self.so_moc, b.size))
        np.add.at(bot_h, self.nhom_moc, self.c * h)
        np.add.at(bot_g, self.nhom_moc, self.c[:, None] * g)
        np.add.at(tb_moc, self.nhom_moc, tb)
        a[self.i_bc] -= bot_h[self.nhom_moc]
        c[self.i_bc] -= bot_g[self.nhom_moc]
        u = -w[:, None] * (self.X * a[:, None] - c)
        u[self.i_bc] += self.X[self.i_bc] - (tb_moc / self.dem[:, None])[self.nhom_moc]
        ra = np.empty_like(u)
        ra[self.thu_tu] = u
        return ra


def khop(t: Sequence[float], e: Sequence[int], X: np.ndarray, cach: str = "breslow",
         cum: Sequence[Any] | None = None) -> Dict[str, Any]:
    """Khớp Cox bằng Newton–Raphson. Trả β, ma trận phương sai (thang gốc của X) và phần dư Schoenfeld chưa co giãn kèm
    thời điểm biến cố. Không hội tụ, tách hoàn toàn, thông tin suy biến ⇒ KhongHoiTu (không trả số dở dang).

    `cum` (mã cụm từng người) ⇒ `V` là phương sai sandwich theo cụm và `V_mo_hinh` giữ phương sai của mô hình (kiểm định
    Schoenfeld dùng ma trận này). Số cụm không nhiều hơn số hệ số ⇒ ma trận sandwich thiếu hạng ⇒ KhongHoiTu."""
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
    don_vi = np.outer(d.thang, d.thang)
    kq = {"beta": b / d.thang, "V": V / don_vi, "V_mo_hinh": V / don_vi, "ll": ll, "so_bien_co": int(d.i_bc.size),
          "phan_du": phan_du * d.thang, "t_bien_co": d.t[d.i_bc]}
    if cum is not None:
        ma = np.unique(np.asarray(cum), return_inverse=True)[1].ravel()
        if ma.size != d.t.size:
            raise ValueError("số mã cụm khác số người")
        so_cum = int(ma.max()) + 1
        if so_cum <= b.size:
            raise KhongHoiTu(f"chỉ có {so_cum} cụm cho {b.size} hệ số: không ước lượng được phương sai theo cụm")
        anh_huong = np.zeros((so_cum, b.size))
        np.add.at(anh_huong, ma, d.phan_du_diem(b) @ V)
        kq.update(V=anh_huong.T @ anh_huong / don_vi, so_cum=so_cum)
    return kq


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
    V = kq["V_mo_hinh"]                                               # kiểm định dựa trên thông tin của mô hình
    u = (g @ kq["phan_du"]) @ V
    chi2 = float(u[J] @ np.linalg.solve(V[np.ix_(J, J)], u[J]) * kq["so_bien_co"] / ss)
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


def mo_ta(trung_thoi_diem: str, cox_nhieu_nhanh: Any = None, theo_cum: str = "") -> str:
    """Câu «cách tính đã dùng» — in ở bảng kết quả, tóm tắt và bản thảo. `theo_cum`: câu nói đơn vị cộng phương sai."""
    return (("một mô hình Cox chung cho mọi nhóm (tỷ số nguy cơ từng cặp), " if cox_nhieu_nhanh else "Cox, ")
            + f"trùng thời điểm theo {TEN_CACH[trung_thoi_diem]}" + (f", {theo_cum}" if theo_cum else ""))
