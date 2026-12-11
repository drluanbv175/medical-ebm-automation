# -*- coding: utf-8 -*-
"""Bộ tính cỡ mẫu LOẠT thử nghiệm N-of-1 (11/12/2026 — YC-06, biến thể n_of_1 phải có kịch bản trọn vòng).

Trước bản này `n_of_1` nằm trong `BIEN_THE_CHUA_CO_BO_TINH` ⇒ G3 không tính lại được cỡ mẫu của đề tài N-of-1 (⚪ mãi).
Nguồn: mô hình hiệu trong chu kỳ của Jiang, Arnold, Betensky 2025 (Stat Med, PMID 40690192 — toàn văn PMC12917751,
phương trình (1)–(2)) và thành phần tương tác điều trị × người của Senn 2019 (PMID 28882093). Test khoá:
  • số chu kỳ một người tái lập ĐÚNG ba ví dụ của Jiang 2025 (7 · 10 · 3 chu kỳ);
  • lực t một mẫu khớp `statsmodels.stats.power.TTestPower` (đối chiếu ngoài, độc lập với scipy.nct của bộ tính);
  • m nhỏ nhất: m đạt lực, m − 1 không; ψ tăng ⇒ m tăng; thêm chu kỳ ⇒ m giảm;
  • `tinh`/`n_toi_thieu` nối vào sổ biến thể; n khai thiếu lực ⇒ lỗi; tham số sai ⇒ lỗi, không chạy.
Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "tools") not in sys.path:
    sys.path.insert(0, str(ROOT / "tools"))

import co_mau_bien_the as C  # noqa: E402

TS = {"sd_trong": 8, "sd_tuong_tac": 4, "so_chu_ky": 3, "hieu_ung": 4}


def test_so_chu_ky_mot_nguoi_tai_lap_ba_vi_du_jiang_2025():
    # Jiang 2025 mục 5.1: σ 3,54, τ − Δ = 6,9 − 2,1 = 4,8, α một phía 0,05, lực 80% ⇒ 7 chu kỳ
    assert C.so_chu_ky_mot_nguoi(3.54, 6.9 - 2.1, 0.05, 0.80, mot_phia=True) == 7
    # mục 3 (ví dụ MPH): σ 4,2, τ − Δ = 15,89 − 11,1 ⇒ 10 chu kỳ
    assert C.so_chu_ky_mot_nguoi(4.2, 15.89 - 11.1, 0.05, 0.80, mot_phia=True) == 10
    # tương đương: lực 1 − β₀/2 = 0,9 với Δ 11,1 ⇒ 3 chu kỳ
    assert C.so_chu_ky_mot_nguoi(4.2, 11.1, 0.05, 0.90, mot_phia=True) == 3


def test_luc_khop_statsmodels_ttestpower():
    from statsmodels.stats.power import TTestPower

    for sd, psi, k, d in ((8, 4, 3, 4), (8, 0, 4, 3), (2.5, 1.5, 5, 1.2), (12, 6, 2, 5)):
        es = d / math.sqrt(C.phuong_sai_moi_nguoi_n_cua_1(sd, psi, k))
        for m in (5, 17, 40):
            ky_vong = TTestPower().power(effect_size=es, nobs=m, alpha=0.05, alternative="two-sided")
            assert C.luc_n_cua_1(m, sd, psi, k, d) == pytest.approx(ky_vong, abs=1e-9)


def test_m_nho_nhat_va_chieu_tham_so():
    kq = C.co_mau_n_cua_1(**TS)
    assert kq["n"] == 31 and kq["luc"] >= 0.80
    assert C.luc_n_cua_1(30, **TS) < 0.80
    assert kq["phuong_sai_nguoi"] == pytest.approx(16 + 2 * 64 / 3)
    assert C.co_mau_n_cua_1(8, 6, 3, 4)["n"] > 31          # dị biệt đáp ứng lớn hơn ⇒ cần nhiều người hơn
    assert C.co_mau_n_cua_1(8, 4, 6, 4)["n"] < 31          # thêm chu kỳ ⇒ ít người hơn
    assert C.co_mau_n_cua_1(8, 4, 3, -4)["n"] == 31        # hai phía: dấu của hiệu không đổi N


def test_tinh_va_n_toi_thieu_noi_so_bien_the():
    assert "n_of_1" in C.BIEN_THE_CO_BO_TINH and "n_of_1" not in C.BIEN_THE_CHUA_CO_BO_TINH
    kq = C.tinh("n_of_1", TS)
    assert kq["loi"] == [] and kq["can_co"] == ["31 người"]
    assert "Jiang 2025" in kq["mo_ta"] and "Senn 2019" in kq["mo_ta"] and "lực mẫu 80,3%" in kq["mo_ta"]
    nt = C.n_toi_thieu("n_of_1", {**TS, "n": 40})          # n khai bị bỏ khi tìm N tối thiểu
    assert nt["n"] == 31 and nt["so_nhom"] == 1 and "PMID 40690192" in nt["nguon"] and not nt["chua_do"]
    assert C.n_toi_thieu("n_of_1", TS, he_so=0.8)["n"] > 31  # hiệu ứng nhỏ hơn (độ nhạy) ⇒ N lớn hơn


def test_n_khai_thieu_luc_va_tham_so_sai():
    kq = C.tinh("n_of_1", {**TS, "n": 25})
    assert any("n=25 chỉ đạt lực" in x and "cần ≥ 31 người" in x for x in kq["loi"])
    assert C.tinh("n_of_1", {**TS, "n": 31})["loi"] == []
    assert any("«so_chu_ky»" in x for x in C.tinh("n_of_1", {k: v for k, v in TS.items() if k != "so_chu_ky"})["loi"])
    for sai in ({"so_chu_ky": 1}, {"so_chu_ky": 2.5}, {"sd_trong": 0}, {"sd_tuong_tac": -1}, {"hieu_ung": 0}):
        assert any("bộ tính không chạy được" in x for x in C.tinh("n_of_1", {**TS, **sai})["loi"]), sai
