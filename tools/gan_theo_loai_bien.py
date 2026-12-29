"""Gán dữ liệu thiếu THEO LOẠI BIẾN (29/12/2026): hồi quy logistic cho biến hai mức, hồi quy logistic đa danh cho biến
định danh từ ba mức; biến còn lại giữ so khớp trung bình dự đoán (`run_stats_analysis.BoGanPMM`).

Nguồn: White, Royston & Wood 2011 (PMID 21225900) mục 2.2 và 2.3 — mô hình và cách rút giá trị (một số ngẫu nhiên đều so
với xác suất cộng dồn). Mỗi lần gán khớp lại mô hình trên một mẫu bootstrap mới, lấy từ những người đã có giá trị ở cột
đó; bộ gán so khớp đang dùng cũng làm vậy (White, Daniel & Royston 2010, PMID 24748700, mục 3.2.2: bootstrap cho phép
gán đúng quy tắc Rubin mà không cần xấp xỉ chuẩn).

Mức quá ít người: mẫu bootstrap có thể mất hẳn một mức, hoặc một ô của bảng chéo trống làm hợp lý cực đại không tồn
tại (hệ số chạy ra vô cực, xác suất 0 hoặc 1 giả). Khi đó, và CHỈ khi đó, khớp lại trên dữ liệu tăng cường như hàm
`augment` của mice: thêm 2 × số biến dự báo × số mức dòng có tổng trọng số bằng số biến dự báo cộng 1. Không tăng
cường mọi lần như mice vì cách đó kéo tỷ lệ của mức hiếm lên khi phần thêm không nhỏ so với số người của mức (PMID
24748700, mục 8).

Phần Python này là lượt GÁN LẠI để kiểm chéo; lượt chính gán bằng gói mice của R với cùng cách gán, cài đặt độc lập
(khối hàm R dùng chung của `cau_noi_r`: glm.fit và nnet::multinom). Không PII. Cần bác sĩ kiểm chứng.

Numpy nhập trong từng hàm tính, không nhập ở đầu tệp: `cau_noi_r` và các cổng chỉ cần tên cách gán, và phải nạp được
trên máy không có numpy (kho gốc chạy canary chuỗi cổng bằng Python hệ thống).
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import numpy as np

PMM, THEO_LOAI_BIEN = "pmm", "theo_loai_bien"
#: giá trị của `cach_gan` trong đặc tả G6; vắng ⇒ như `pmm`: mọi biến gán bằng so khớp trung bình dự đoán
CACH_GAN = (PMM, THEO_LOAI_BIEN)
SO_KHOP, LOGISTIC, DA_DANH = "so_khop", "logistic", "da_danh"
TEN_CACH = {LOGISTIC: "hồi quy logistic", DA_DANH: "hồi quy logistic đa danh", SO_KHOP: "so khớp trung bình dự đoán"}
NGUON = ("White, Royston & Wood 2011 (PMID 21225900) mục 2.2, 2.3; White, Daniel & Royston 2010 (PMID 24748700) cho dữ "
         "liệu tăng cường")
NGUON_SO_KHOP = "10 người cho; Morris, White & Royston 2014, PMID 24903709"

#: Newton trên hợp lý có nghiệm hội tụ bậc hai sau 5–10 bước; không có nghiệm thì mỗi bước vẫn đẩy trung bình dự đoán
#: tuyến tính của nhóm bị tách thêm khoảng 1 đơn vị ⇒ quá số bước này mà còn đổi là không có nghiệm
SO_BUOC_NEWTON = 25
SAI_SO_HOI_TU = 1e-8


def cach_theo_loai(khung, phan_loai=(), bo_qua=()) -> dict[str, str]:
    """{cột còn thiếu: cách gán} theo loại biến: đúng hai giá trị quan sát được ⇒ logistic; khai là phân loại và có từ
    ba mức ⇒ đa danh; còn lại ⇒ so khớp. `bo_qua`: biến phái sinh được tính lại, không gán trực tiếp."""
    ra = {}
    for c in khung.columns:
        if c in bo_qua or not khung[c].isna().any():
            continue
        so_muc = khung[c].nunique()
        ra[c] = LOGISTIC if so_muc == 2 else DA_DANH if so_muc > 2 and c in phan_loai else SO_KHOP
    return ra


def mo_ta(cach: dict[str, str]) -> str:
    """Câu mô tả cách gán của từng biến kèm nguồn, in ở Bảng 5."""
    phan = [f"{ten}{f' ({NGUON_SO_KHOP})' if k == SO_KHOP else ''}: {', '.join(cot)}" for k, ten in TEN_CACH.items()
            if (cot := [c for c, v in cach.items() if v == k])]
    return ("theo loại biến — " + "; ".join(phan) + "; hệ số của mỗi lần gán ước lượng trên một mẫu bootstrap của "
            "người có số liệu" + (f" — {NGUON}" if set(cach.values()) - {SO_KHOP} else ""))


def thiet_ke(x: np.ndarray) -> np.ndarray:
    """Hệ số chặn + các cột dự báo đã chuẩn hoá theo toàn bộ hàng, bỏ cột hằng và cột phụ thuộc tuyến tính vào các cột
    đứng trước (không đổi mô hình, chỉ bỏ hệ số không xác định)."""
    import numpy as np  # noqa: PLC0415

    x = np.asarray(x, dtype=float)
    cot, goc = [np.ones(len(x))], [np.full(len(x), len(x) ** -0.5)]
    for j in range(x.shape[1]):
        v = x[:, j] - x[:, j].mean()
        do_lech = v.std(ddof=1)
        if do_lech <= 1e-12 * max(1.0, float(np.abs(x[:, j]).max())):
            continue
        v = v / do_lech
        Q = np.column_stack(goc)
        du = v - Q @ (Q.T @ v)
        du = du - Q @ (Q.T @ du)
        dai = float(np.linalg.norm(du))
        if dai > 1e-7 * float(np.linalg.norm(v)):
            cot.append(v)
            goc.append(du / dai)
    return np.column_stack(cot)


def tang_cuong(X: np.ndarray, so_muc: int) -> tuple:
    """Các dòng thêm vào của `mice:::augment` trên ma trận `thiet_ke` (cột đã chuẩn hoá: trung bình 0, độ lệch chuẩn
    1): mỗi biến dự báo × mỗi mức có một dòng cao hơn và một dòng thấp hơn trung bình nửa độ lệch chuẩn (không vượt
    khoảng quan sát), các biến khác ở trung bình. Trả (X thêm, mức thêm, trọng số mỗi dòng)."""
    import numpy as np  # noqa: PLC0415

    p = X.shape[1] - 1
    if not p:
        return np.ones((so_muc, 1)), np.arange(so_muc), 1.0 / so_muc
    them = np.zeros((2 * p * so_muc, p + 1))
    them[:, 0] = 1.0
    muc = np.tile(np.repeat(np.arange(so_muc), 2), p)
    for j in range(p):
        hang = slice(2 * so_muc * j, 2 * so_muc * (j + 1))
        them[hang, j + 1] = np.clip(np.tile([0.5, -0.5], so_muc), X[:, j + 1].min(), X[:, j + 1].max())
    return them, muc, (p + 1) / len(them)


def xac_suat(X: np.ndarray, B: np.ndarray) -> np.ndarray:
    """Xác suất từng mức (mức đầu là tham chiếu) của mô hình logistic đa danh; hai mức ⇒ hồi quy logistic."""
    import numpy as np  # noqa: PLC0415

    eta = np.column_stack([np.zeros(len(X)), X @ B])
    e = np.exp(eta - eta.max(axis=1, keepdims=True))
    return e / e.sum(axis=1, keepdims=True)


def khop(X: np.ndarray, z: np.ndarray, so_muc: int, w: np.ndarray | None = None) -> np.ndarray | None:
    """Hợp lý cực đại (có trọng số) của hồi quy logistic đa danh bằng Newton; `z` là chỉ số mức 0…so_muc − 1. Trả ma
    trận hệ số (số cột X × (so_muc − 1)), hoặc None khi không có nghiệm hữu hạn."""
    import numpy as np  # noqa: PLC0415

    n, p = X.shape
    q = so_muc - 1
    w = np.ones(n) if w is None else np.asarray(w, dtype=float)
    Z = (z[:, None] == np.arange(1, so_muc)).astype(float)
    if np.any(w @ (z[:, None] == np.arange(so_muc)) <= 0):
        return None  # một mức không có người nào
    tri = np.linalg.eigvalsh((X * w[:, None]).T @ X)
    if tri[0] < 1e-10 * tri[-1]:
        return None  # một biến dự báo mất hết biến thiên trong mẫu bootstrap
    B = np.zeros((p, q))

    def hop_ly(B_: np.ndarray) -> float:
        return float(w @ np.log(np.maximum(xac_suat(X, B_)[np.arange(n), z], 1e-300)))

    cu = hop_ly(B)
    for _ in range(SO_BUOC_NEWTON):
        P = xac_suat(X, B)[:, 1:]
        G = X.T @ (w[:, None] * (Z - P))
        H = np.empty((p * q, p * q))
        for a in range(q):
            for b in range(a, q):
                khoi = X.T @ ((w * P[:, a] * ((a == b) - P[:, b]))[:, None] * X)
                H[a * p:(a + 1) * p, b * p:(b + 1) * p] = khoi
                H[b * p:(b + 1) * p, a * p:(a + 1) * p] = khoi.T
        try:
            D = np.linalg.solve(H, G.T.ravel()).reshape(q, p).T
        except np.linalg.LinAlgError:
            return None
        doi = float(np.abs(X @ D).max())
        if not np.isfinite(doi):
            return None
        buoc = 1.0
        moi = hop_ly(B + D)
        while moi < cu - 1e-9 * abs(cu) and buoc > 1e-3:  # bước đủ dài quá đà ⇒ chia đôi
            buoc /= 2
            moi = hop_ly(B + buoc * D)
        B, cu = B + buoc * D, moi
        if doi < SAI_SO_HOI_TU:
            return B
    return None


def gan(x: np.ndarray, y: np.ndarray, quan_sat: np.ndarray, thieu: np.ndarray, rng: np.random.Generator) -> tuple:
    """Giá trị gán cho các hàng `thieu` của MỘT biến phân loại `y` (mã số), dự báo bằng các cột `x` (không kèm hệ số
    chặn, biến phân loại đã mở thành biến giả). Trả (giá trị gán, có phải dùng dữ liệu tăng cường không).

    Các mức lấy từ TOÀN BỘ người có số liệu, không từ mẫu bootstrap: mức hiếm vắng trong mẫu vẫn có xác suất."""
    import numpy as np  # noqa: PLC0415

    muc = np.unique(y[quan_sat])
    b = quan_sat[rng.integers(0, len(quan_sat), len(quan_sat))]
    u = rng.random(len(thieu))
    if len(muc) == 1:
        return np.full(len(thieu), muc[0]), False
    X, z = thiet_ke(x), np.searchsorted(muc, y[b])
    B = khop(X[b], z, len(muc))
    them = B is None
    if them:
        Xt, zt, trong_so = tang_cuong(X, len(muc))
        B = khop(np.vstack([X[b], Xt]), np.concatenate([z, zt]), len(muc),
                 np.concatenate([np.ones(len(b)), np.full(len(zt), trong_so)]))
        if B is None:
            raise ValueError("mô hình gán không ước lượng được kể cả với dữ liệu tăng cường")
    # làm tròn 10 chữ số: sai khác bit cuối giữa các máy không đổi giá trị gán
    cong_don = np.round(np.cumsum(xac_suat(X[thieu], B), axis=1), 10)[:, :-1]
    return muc[(u[:, None] > cong_don).sum(axis=1)], them
