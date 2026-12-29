"""Số người phân bổ hai nhóm phải CÓ THỂ xảy ra với khối hoán vị đã khai (29/12/2026).

Ca thật: hồ sơ thi (tổng hợp) khai ngẫu nhiên hoá theo khối 4 tới 6, tỷ lệ 1:1, mà sổ sàng lọc ghi 100 so với 118
người. Khối cỡ 6 chỉ cho chênh nhiều nhất 3 người. Mười một cổng và mọi agent đều bỏ qua. Nguồn của con số lại là bộ
sinh số liệu giả: nó tung đồng xu từng người dù đề cương giả khai khối.
Dữ liệu tổng hợp. Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import csv
import sys
from collections import Counter
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
for _p in (ROOT / "tools", ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import gia_lap_chan_thuc as GCT  # noqa: E402
import gia_lap_dinh_ky as GL  # noqa: E402
import gia_lap_tron_vong as TV  # noqa: E402
import khung_de_tai as KDT  # noqa: E402
import nhat_quan_xuyen_cong as NQ  # noqa: E402

KHOI = "Danh sách ngẫu nhiên khối hoán vị cỡ 4–6 sinh bằng phần mềm, tỷ lệ 1:1"


# ───────────────────────────── đọc lời khai, tính độ lệch lớn nhất ─────────────────────────────


@pytest.mark.parametrize("khai,mong", [
    (KHOI, ([4, 6], (1, 1), 1)),
    ("Danh sách ngẫu nhiên khối hoán vị (cỡ khối 4–6) sinh bằng phần mềm, phân tầng theo cơ sở", ([4, 6], None, None)),
    ("Ngẫu nhiên khối hoán vị cỡ 4–6, tỷ lệ 1:1, không phân tầng (SPIRIT 21b)", ([4, 6], (1, 1), 1)),
    ("Ngẫu nhiên theo khối cỡ 4 tỷ lệ 1:1, phân tầng theo giới và cơ sở, 6 tầng", ([4], (1, 1), 6)),
    ("Permuted blocks of 4 and 6, 1:1 ratio, stratified by site (3 strata)", ([4, 6], (1, 1), 3)),
    ("Block randomisation with block size 6, allocation 2:1", ([6], (2, 1), 1)),
    ("Khối hoán vị, tỷ lệ 1:1", ([], (1, 1), 1)),
])
def test_doc_co_khoi_ty_le_va_so_tang(khai, mong):
    k = KDT.khoi_hoan_vi(khai)
    assert (k["co"], k["ty_le"], k["tang"]) == mong


@pytest.mark.parametrize("khai", ["Ngẫu nhiên đơn giản bằng phần mềm, tỷ lệ 1:1", "khối u nguyên phát ≥ 4 cm", "", None,
                                  "Ngẫu nhiên hoá theo CỤM: danh sách phòng khám ngẫu nhiên tỷ lệ 1:1"])
def test_loi_khai_khong_noi_khoi_thi_khong_co_gi_de_tinh(khai):
    assert KDT.khoi_hoan_vi(khai) is None


@pytest.mark.parametrize("so,ty_le,co,tang,lech,tran", [
    ([100, 118], (1, 1), 6, 1, 18, 3), ([117, 117], (1, 1), 6, 1, 0, 3), ([156, 78], (2, 1), 6, 1, 0, 2),
    ([78, 160], (2, 1), 6, 1, 2, 2), ([100, 118], (1, 1), 6, 6, 18, 18), ([50, 50, 49, 52], (1, 1, 1, 1), 8, 1, 3, 2),
])
def test_do_lech_lon_nhat_cua_khoi_hoan_vi(so, ty_le, co, tang, lech, tran):
    assert KDT.lech_phan_bo_theo_khoi(so, ty_le, co, tang) == (lech, tran)


# ───────────────────────────── trục nhất quán ─────────────────────────────


def _truc(tmp_path: Path, khai: str, a=100, b=118, *, thiet_ke="rct", g3=None, them=None):
    meta = {"gate_params": {"G1": {"design": thiet_ke, "randomisation": khai}, "G3": g3 or {}}, **(them or {})}
    if a is not None:
        dong = [("Đánh giá đủ tiêu chuẩn", a + b + 40, "chinh", ""), ("Loại trừ", 40, "loai", ""),
                ("Phân bổ ngẫu nhiên", a + b, "chinh", "")]
        for nhom, n in (("Can thiệp", a), ("Chứng", b)):
            dong += [(f"Được phân bổ nhóm {nhom.lower()}", n, "chinh", nhom), ("Loại khỏi phân tích", 2, "loai", nhom),
                     ("Đưa vào phân tích", n - 2, "chinh", nhom)]
        with (tmp_path / "SO_DO_LUONG_X.csv").open("w", encoding="utf-8", newline="") as fh:
            w = csv.writer(fh, lineterminator="\n")
            w.writerow(["buoc", "n", "loai", "nhanh", "ly_do"])
            w.writerows([[*d, ""] for d in dong])
    return NQ._truc_phan_bo_ngau_nhien(tmp_path, "X", meta)


@pytest.mark.parametrize("khai,a,b,muc", [
    (KHOI, 100, 118, NQ.MUC_LECH_MEM), (KHOI, 117, 117, NQ.MUC_KHOP), (KHOI, 118, 115, NQ.MUC_KHOP),
    (KHOI, 118, 114, NQ.MUC_LECH_MEM), (KHOI + ", phân tầng theo cơ sở", 100, 118, NQ.MUC_CAN_XEM),
    (KHOI + ", phân tầng theo cơ sở, 6 tầng", 100, 118, NQ.MUC_KHOP), ("Khối hoán vị, tỷ lệ 1:1", 100, 118,
                                                                     NQ.MUC_CHUA_DU),
    ("khối hoán vị cỡ 4", 100, 118, NQ.MUC_CHUA_DU), ("khối hoán vị cỡ 4", 100, 102, NQ.MUC_KHOP),
    ("khối hoán vị cỡ 5, tỷ lệ 1:1", 100, 102, NQ.MUC_LECH_MEM),
    ("khối hoán vị cỡ 6, tỷ lệ 2:1", 80, 158, NQ.MUC_KHOP), ("khối hoán vị cỡ 6, tỷ lệ 2:1", 118, 118,
                                                             NQ.MUC_LECH_MEM),
])
def test_truc_phan_bo_ngau_nhien(tmp_path, khai, a, b, muc):
    k = _truc(tmp_path, khai, a, b)
    assert k["ma"] == "phan_bo_ngau_nhien" and k["muc"] == muc, k["ghi_chu"]


def test_khong_the_xay_ra_thi_noi_ro_con_so_va_viec_can_lam(tmp_path):
    k = _truc(tmp_path, KHOI)
    assert "chênh nhiều nhất 3, số thật chênh 18" in k["ghi_chu"] and "không thể xảy ra" in k["ghi_chu"]
    assert [n["noi"] for n in k["nguon"]] == ["randomisation", "SO_DO_LUONG_X.csv"]


@pytest.mark.parametrize("bo", [
    {"a": None, "b": None},                             # chưa có sổ sàng lọc
    {"khai": "Ngẫu nhiên đơn giản, tỷ lệ 1:1"},         # không khai khối
    {"thiet_ke": "cohort"},                             # không ngẫu nhiên hoá
    {"g3": {"icc": 0.05, "cluster_size": 20}},          # ngẫu nhiên hoá theo cụm: khối tính trên cụm
])
def test_khong_du_chuyen_de_so_thi_truc_khong_ap_dung(tmp_path, bo):
    assert _truc(tmp_path, **{"khai": KHOI, **bo}) is None


def test_loi_khai_o_study_meta_cu_cung_duoc_doc(tmp_path):
    k = _truc(tmp_path, "", them={"randomization_type": "Ngẫu nhiên khối hoán vị cỡ 4–6, tỷ lệ 1:1, không phân tầng"})
    assert k["muc"] == NQ.MUC_LECH_MEM


def test_truc_co_cong_chu_va_nam_trong_chuoi():
    assert "phan_bo_ngau_nhien" in NQ.TRUC_CHUOI
    assert NQ.TRUC_THEO_CONG["phan_bo_ngau_nhien"] == ("G1", "G6", "G10")


# ───────────────────────────── bộ sinh số liệu giả theo đúng khối đã khai ─────────────────────────────


def _hop_le(dem: Counter, khai: str) -> bool:
    k = KDT.khoi_hoan_vi(khai)
    lech, tran = KDT.lech_phan_bo_theo_khoi(list(dem.values()), k["ty_le"], max(k["co"]), k["tang"])
    return lech <= tran


def test_bo_sinh_tron_vong_phan_bo_theo_khoi_da_khai():
    kb = GL.KICH_BAN["rct_nhi_phan"]
    khai = kb["pi"]["G1"]["randomisation"]
    pn = next(d[3] for d in kb["bien_so"]["ma_tran"] if d[2] == "phoi_nhiem")
    for seed in range(5):
        hang = TV.sinh_du_lieu("rct", kb["bien_so"], kb["pi"]["G3"], 234, seed=seed, khai_phan_bo=khai)
        assert _hop_le(Counter(r[pn] for r in hang), khai), seed


def test_bo_sinh_khong_khai_khoi_thi_giu_cach_cu():
    kb = GL.KICH_BAN["rct_nhi_phan"]
    a = TV.sinh_du_lieu("rct", kb["bien_so"], kb["pi"]["G3"], 60)
    b = TV.sinh_du_lieu("rct", kb["bien_so"], kb["pi"]["G3"], 60, khai_phan_bo="Ngẫu nhiên đơn giản, tỷ lệ 1:1")
    assert a == b


def test_luot_tron_vong_dua_loi_khai_g1_cho_bo_sinh(monkeypatch, tmp_path):
    """Bộ sinh biết xếp theo khối mà bước G5 của lượt trọn vòng không đưa lời khai sang thì số liệu vẫn tung đồng xu."""
    class Dung(Exception):
        pass

    nhan = {}

    def bo_sinh(*_a, **k):
        nhan.update(k)
        raise Dung

    tv = object.__new__(TV.TronVong)
    tv.kb, tv.study, tv.out, tv.thiet_ke = {"bien_so": {}}, "PYTEST-KHOI", tmp_path, "rct"
    tv.lich = {"tu": "2026-01-01", "tuyen_den": "2026-06-30"}
    for ten, tra in (("chay", None), ("hoan_thien_tep", None), ("_n_g3", 40), ("_dong_moi_nguoi", 1),
                     ("_meta", {"gate_params": {"G1": {"randomisation": KHOI}}})):
        monkeypatch.setattr(tv, ten, lambda *_a, _tra=tra, **_k: _tra, raising=False)
    monkeypatch.setattr(TV, "sinh_du_lieu", bo_sinh)
    with pytest.raises(Dung):
        tv.g5()
    assert nhan["khai_phan_bo"] == KHOI


def test_bo_sinh_theo_tu_dien_redcap_phan_bo_theo_khoi_da_khai():
    """Kịch bản thử nghiệm ngẫu nhiên chân thực: danh sách khối chỉ cấp cho người đủ tiêu chuẩn, và hình mẫu số liệu
    dùng đúng cỡ khối, tỷ lệ mà G1 của kịch bản khai."""
    from tests.test_gia_lap_chan_thuc_20261117 import SR, _tu_dien  # noqa: PLC0415

    kb = GCT.kich_ban_chan_thuc()["rct_chan_thuc"]
    khai = kb["pi"]["G1"]["randomisation"]
    k = KDT.khoi_hoan_vi(khai)
    hm = GCT.HINH_MAU_RCT["nhom"]
    assert hm["khoi"] == k["co"] and tuple(hm["phan_bo"].values()) == k["ty_le"]
    for seed in range(5):
        hang = SR.sinh(_tu_dien(kb), 1000, GCT.HINH_MAU_RCT, seed=seed, dung_khi=[GCT.DU, 233])
        dem = Counter(r["nhom"] for r in hang if r["nhom"] is not None)
        assert sum(dem.values()) == 233 and _hop_le(dem, khai), (seed, dem)
