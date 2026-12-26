"""Bộ tính lực của chuỗi thời gian ngắt quãng chạy nhiều luồng mà số ra không đổi (26/12/2026).

Lỗi suýt gặp: kịch bản giả lập `cohort_cai_tien_chat_luong` từng chạy 36 phút trên máy GitHub, trần 40. Bảng độ nhạy của
G3 mô phỏng khoảng 60 lượt, mỗi lượt 2.000 chuỗi, và mỗi tiến trình tính lại từ đầu. Nay các khối của một lượt chạy cùng
lúc. Điều phải giữ: chuỗi sai số sinh một lần trước khi chia khối, nên lực, sai lầm loại I và số điểm tối thiểu không
phụ thuộc số luồng.

Cần bác sĩ kiểm chứng.
"""

from __future__ import annotations

import importlib.util
import os
import threading
from pathlib import Path

import pytest

np = pytest.importorskip("numpy")
stats = pytest.importorskip("scipy.stats")

ROOT = Path(__file__).resolve().parent.parent


def _nap(ten: str):
    """Bản nạp riêng của mô-đun (không đụng bản mà phép thử khác đang dùng)."""
    spec = importlib.util.spec_from_file_location(ten, ROOT / "tools" / "hoi_quy_phan_doan.py")
    md = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(md)
    return md


# (điểm trước, điểm sau, độ lệch chuẩn, ρ, đổi mức, đổi độ dốc, hệ số, số chuỗi); 1.250 không chia hết cho khối
THIET_KE = [(24, 17, 4.0, 0.3, 10.0, 0.0, "muc", 2000), (12, 3, 1.0, 0.2, 3.5, 0.0, "muc", 1250),
            (10, 20, 2.0, 0.4, 0.0, 0.5, "doc", 600)]


@pytest.mark.parametrize("n1,n2,sd,rho,muc,doc,he_so,so_lan", THIET_KE)
def test_so_ra_trung_voi_tinh_tuan_tu(n1, n2, sd, rho, muc, doc, he_so, so_lan, monkeypatch):
    H = _nap("hqpd_nhieu_luong")
    nhieu, mot = {}, {}
    for so_luong, dich in ((4, nhieu), (1, mot)):
        monkeypatch.setattr(H, "SO_LUONG_MO_PHONG", so_luong)
        dich.update(H.luc_mo_phong.__wrapped__(n1, n2, sd, rho, muc, doc, he_so, 0.05, so_lan, 7))
    assert nhieu == mot
    # tính tay, tuần tự từng khối, từ chính chuỗi sai số đó
    X = H.ma_tran_thiet_ke(n1, n2)
    c = np.array([0.0, 0.0, 1.0, 0.0] if he_so == "muc" else [0.0, 0.0, 0.0, 1.0])
    e = H._sai_so_ar1(np.random.default_rng(7), so_lan, n1 + n2, rho, sd)
    p = {}
    for ten, Y in (("co", e + X @ np.array([0.0, 0.0, muc, doc])), ("khong", e)):
        r = [H.reml_ar1_nhieu(X, Y[i:i + H.KHOI_MO_PHONG], c) for i in range(0, so_lan, H.KHOI_MO_PHONG)]
        p[ten] = np.concatenate([2 * stats.t.sf(np.abs(k["uoc"] / k["se"]), k["df"]) for k in r])
        assert len(p[ten]) == so_lan
    assert nhieu["alpha_thuc"] == float(np.mean(p["khong"] < 0.05))
    assert nhieu["luc_danh_nghia"] == float(np.mean(p["co"] < 0.05))
    assert nhieu["luc"] == float(np.mean(p["co"] < min(0.05, np.sort(p["khong"])[int(0.05 * so_lan)])))


def test_cac_khoi_chay_cung_luc(monkeypatch):
    """Hai khối phải có mặt cùng lúc mới qua được rào; chạy tuần tự thì rào hết giờ và phép thử đỏ."""
    H = _nap("hqpd_rao")
    rao, goc = threading.Barrier(2, timeout=20), H.reml_ar1_nhieu

    def co_rao(X, Y, c):
        rao.wait()
        return goc(X, Y, c)

    monkeypatch.setattr(H, "SO_LUONG_MO_PHONG", 4)
    monkeypatch.setattr(H, "reml_ar1_nhieu", co_rao)
    assert 0 < H.luc_mo_phong.__wrapped__(12, 6, 1.0, 0.2, 3.0, 0.0, "muc", 0.05, 1000, 7)["luc"] <= 1


def test_loi_trong_mot_khoi_khong_bi_nuot(monkeypatch):
    H = _nap("hqpd_loi")

    def hong(X, Y, c):
        raise np.linalg.LinAlgError("ma trận suy biến")

    monkeypatch.setattr(H, "reml_ar1_nhieu", hong)
    with pytest.raises(np.linalg.LinAlgError, match="suy biến"):
        H.luc_mo_phong.__wrapped__(12, 6, 1.0, 0.2, 3.0, 0.0, "muc", 0.05, 1000, 7)


@pytest.mark.parametrize("nhan,mong", [(64, 4), (2, 2), (None, 1)])
def test_so_luong_theo_may_va_co_tran(nhan, mong, monkeypatch):
    monkeypatch.setattr(os, "cpu_count", lambda: nhan)
    assert _nap("hqpd_nhan").SO_LUONG_MO_PHONG == mong
