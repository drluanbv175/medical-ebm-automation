"""Dữ liệu GIẢ ba nhóm mã số 0/1/2 dùng chung cho phép thử nhóm phân loại (23/12/2026): nhóm 1 khác hẳn, nhóm 0 và 2
như nhau — đưa mã nhóm vào mô hình như một số thì hiệu ứng thật biến mất. Không phải dữ liệu đề tài nào."""

import numpy as np
import pandas as pd


def tao(n: int = 600, hat: int = 20261223) -> pd.DataFrame:
    rng = np.random.default_rng(hat)
    g = np.repeat([0, 1, 2], n // 3)
    x = rng.normal(size=n).round(4)
    y = (rng.random(n) < np.array([0.2, 0.6, 0.2])[g]).astype(int)
    t, c = rng.exponential(10 / np.array([1.0, 3.0, 1.0])[g]), rng.exponential(25, n)
    df = pd.DataFrame({"nhom": g, "x": x, "y": y, "tg": np.minimum(t, c).round(3) + 0.001, "bc": (t <= c).astype(int),
                       "lt": (np.array([0.0, 3.0, 0.0])[g] + x + rng.normal(size=n)).round(4)})
    df["tt"] = np.digitize(np.array([0.0, 1.5, 0.0])[g] + rng.logistic(size=n), [-1, 0, 1, 2]) + 1
    df["bo"] = np.arange(n) % (n // 6)
    df["cum"] = rng.integers(0, 20, n)
    return df
