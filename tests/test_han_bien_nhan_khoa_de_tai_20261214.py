"""Hạn biên nhận chất lượng chứng cứ chỉ áp khi KHOÁ ĐỀ TÀI (bác sĩ 14/12/2026, `tools/han_bien_nhan_de_tai.py`).

Lời bác sĩ (nguyên văn): «hạn hiệu lực biên nhận, kiểm rút bài và toàn văn thuộc chất lượng chứng cứ đối có thể kéo dài
trong thời gian thực hiện đề tài và đừng để các biên nhận này làm tắc nghẽn giữa các cổng» · «Áp hạn khi tới giai đoạn
khoá đề tài thì sẽ có ý nghĩa hơn,lúc đó sẽ kiểm tra toàn diện lại tát cả từ cổng G0-G10 và tất cả vấn đề của nghiên
cứu».

Kiểm: (1) biến ngữ cảnh mặc định TẮT, chỉ `giai_doan_khoa_de_tai()` bật và luôn trả lại; (2) `chan_vi_tuoi` — không
đo được tuổi luôn chặn, quá hạn chỉ chặn khi khoá đề tài; (3) trục trích dẫn của chuẩn khoá: quá hạn ⇒ DAT kèm ghi chú
trước khoá đề tài, CHUA_DO khi khoá đề tài, bài đã rút luôn CHUA_DAT; (4) `khoa_de_tai.danh_gia` chạy MỌI nguồn đo
trong ngữ cảnh áp hạn (kể cả khi nguồn ném lỗi) — đó là lượt kiểm lại toàn diện G0–G10.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
for _p in (ROOT / "tools", ROOT / "tests", ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import chuan_khoa as CK  # noqa: E402
import han_bien_nhan_de_tai as HB  # noqa: E402
import khoa_de_tai as KD  # noqa: E402
import test_khoa_de_tai_20261210 as TKD  # noqa: E402
import toan_van_trich_dan as TV  # noqa: E402

ST = "de-tai-han-bien-nhan"
PMID = "12345678"


# ───────────────────────────────────────────────────────────────────────────── (1)(2) mô-đun
def test_mac_dinh_khong_ap_han_va_ngu_canh_tra_lai():
    assert HB.dang_ap_han() is False
    with HB.giai_doan_khoa_de_tai():
        assert HB.dang_ap_han() is True
        with HB.giai_doan_khoa_de_tai():
            assert HB.dang_ap_han() is True
        assert HB.dang_ap_han() is True
    assert HB.dang_ap_han() is False
    with pytest.raises(RuntimeError):
        with HB.giai_doan_khoa_de_tai():
            raise RuntimeError("lỗi giữa chừng")
    assert HB.dang_ap_han() is False  # lỗi không được để rò ngữ cảnh áp hạn sang lượt sau


@pytest.mark.parametrize("tuoi,ap_han,chan", [
    (None, False, True), (None, True, True),      # không đo được tuổi ⇒ luôn chặn
    (-0.5, False, True), (-3, True, True),        # mốc ở tương lai ⇒ luôn chặn
    (10, False, False), (10, True, False),        # trong hạn ⇒ không chặn
    (30, True, False),                            # đúng hạn ⇒ không chặn
    (31, False, False), (31, True, True),         # quá hạn ⇒ chỉ chặn khi khoá đề tài
    (400, False, False), (400, True, True),
])
def test_chan_vi_tuoi(tuoi, ap_han, chan):
    if ap_han:
        with HB.giai_doan_khoa_de_tai():
            assert HB.chan_vi_tuoi(tuoi, 30) is chan
    else:
        assert HB.chan_vi_tuoi(tuoi, 30) is chan


def test_loi_bac_si_nguyen_van_va_ghi_chu():
    assert HB.LOI_BAC_SI[0].startswith("hạn hiệu lực biên nhận, kiểm rút bài và toàn văn")
    assert "đừng để các biên nhận này làm tắc nghẽn giữa các cổng" in HB.LOI_BAC_SI[0]
    assert HB.LOI_BAC_SI[1].startswith("Áp hạn khi tới giai đoạn khoá đề tài")
    assert "G0-G10" in HB.LOI_BAC_SI[1]
    gc = HB.ghi_chu_qua_han("biên nhận 45 ngày")
    assert gc.startswith("biên nhận 45 ngày — ") and "khoá đề tài" in gc and "14/12/2026" in gc


# ───────────────────────────────────────────────────────────────────────────── (3) trục trích dẫn chuẩn khoá
@pytest.fixture
def out(tmp_path, monkeypatch):
    """Khâu G0 dẫn MỘT PMID đã có toàn văn; kết luận rút bài lấy từ sổ giả (tuổi/trạng thái do từng test đặt)."""
    import danh_muc_trich_dan as DMT
    import so_khoa as K

    d = tmp_path / "exports" / ST
    d.mkdir(parents=True)
    monkeypatch.setattr(K, "van_ban_luan_cu", lambda *_a, **_k: f"Theo PMID {PMID}.")
    monkeypatch.setattr(DMT, "loai_bo", lambda *_a: {})
    monkeypatch.setattr(TV, "doc_bien_nhan", lambda *_a: ({"muc": []}, None))
    monkeypatch.setattr(TV, "doc_giu", lambda *_a: (None, None))
    monkeypatch.setattr(TV, "tltk_de_tai", lambda *_a: ([], ""))
    monkeypatch.setattr(TV, "_tim_muc", lambda khoa, bn: {"khoa": [f"pmid:{PMID}"]})
    monkeypatch.setattr(TV, "ket_luan_muc", lambda muc: "co")
    return d


def _so_rut(monkeypatch, trang_thai: str, tuoi):
    monkeypatch.setattr(TV, "so_xac_minh", lambda *_a: {
        "meta": {}, "rut": {f"pmid:{PMID}": (trang_thai, "A12_RETRACTION_RECEIPT.json", tuoi)}})


def test_truc_trich_dan_qua_han_truoc_khoa_de_tai_dat_kem_ghi_chu(out, monkeypatch):
    _so_rut(monkeypatch, "ok", TV.HAN_RUT_BAI_NGAY + 15)
    kq = CK.truc_trich_dan(out, ST, "G0")
    assert kq["ket"] == CK.DAT and not kq["chua_do"], kq
    assert any(PMID in g and "quá hạn" in g and "khoá đề tài" in g for g in kq["ghi_chu"]), kq["ghi_chu"]


def test_truc_trich_dan_qua_han_khi_khoa_de_tai_la_chua_do(out, monkeypatch):
    _so_rut(monkeypatch, "ok", TV.HAN_RUT_BAI_NGAY + 15)
    with HB.giai_doan_khoa_de_tai():
        kq = CK.truc_trich_dan(out, ST, "G0")
    assert kq["ket"] == CK.CHUA_DO and any("quá hạn" in x for x in kq["chua_do"]), kq


def test_truc_trich_dan_trong_han_dat_khong_ghi_chu_qua_han(out, monkeypatch):
    _so_rut(monkeypatch, "ok", 3)
    for ngu_canh in (False, True):
        if ngu_canh:
            with HB.giai_doan_khoa_de_tai():
                kq = CK.truc_trich_dan(out, ST, "G0")
        else:
            kq = CK.truc_trich_dan(out, ST, "G0")
        assert kq["ket"] == CK.DAT and not any("quá hạn" in g for g in kq["ghi_chu"]), kq


@pytest.mark.parametrize("ap_han", [False, True])
def test_truc_trich_dan_bai_da_rut_luon_chua_dat_du_bien_nhan_cu(out, monkeypatch, ap_han):
    _so_rut(monkeypatch, "retracted", 400)
    if ap_han:
        with HB.giai_doan_khoa_de_tai():
            kq = CK.truc_trich_dan(out, ST, "G0")
    else:
        kq = CK.truc_trich_dan(out, ST, "G0")
    assert kq["ket"] == CK.CHUA_DAT and "ĐÃ RÚT" in kq["do"][0], kq


@pytest.mark.parametrize("tuoi", [None, -4])
def test_truc_trich_dan_moc_khong_do_duoc_van_chua_do_truoc_khoa_de_tai(out, monkeypatch, tuoi):
    _so_rut(monkeypatch, "ok", tuoi)
    kq = CK.truc_trich_dan(out, ST, "G0")
    assert kq["ket"] == CK.CHUA_DO, kq


def test_kiem_rut_chua_tung_kiem_van_la_chua_o_moi_giai_doan():
    """Luật chỉ kéo dài HẠN, không miễn KIỂM: không có kết luận rút bài ⇒ «chua»."""
    so = {"meta": {}, "rut": {}}
    assert TV._kiem_rut([f"pmid:{PMID}"], so)[0] == "chua"
    with HB.giai_doan_khoa_de_tai():
        assert TV._kiem_rut([f"pmid:{PMID}"], so)[0] == "chua"


# ───────────────────────────────────────────────────────────────────────────── (4) khoá đề tài bật áp hạn
def _nguon_do_ngu_canh(gia: "TKD.Gia", thay: dict):
    """Bọc MỌI nguồn đo: ghi lại `dang_ap_han()` lúc nguồn chạy."""
    da_thay: dict = {}
    n = gia.nguon()

    def boc(ten, fn):
        def _f(*a):
            da_thay[ten] = HB.dang_ap_han()
            return fn(*a)
        return _f

    return {k: boc(k, v) for k, v in {**n, **thay}.items()}, da_thay


def test_khoa_de_tai_chay_moi_nguon_do_trong_ngu_canh_ap_han(tmp_path):
    (tmp_path / "exports" / TKD.STUDY).mkdir(parents=True)
    n, da_thay = _nguon_do_ngu_canh(TKD.Gia(), {})
    kq = KD.danh_gia(TKD.STUDY, tmp_path, nguon=n)
    assert kq["ket"] == KD.DAT
    assert set(da_thay) == set(KD.nguon_that()) and all(da_thay.values()), da_thay
    assert HB.dang_ap_han() is False  # ra khỏi lượt khoá đề tài thì trả lại


def test_khoa_de_tai_nguon_nem_loi_van_tra_ngu_canh(tmp_path):
    (tmp_path / "exports" / TKD.STUDY).mkdir(parents=True)

    def ngat(*_a):
        raise KeyboardInterrupt

    n, _ = _nguon_do_ngu_canh(TKD.Gia(), {"so_cai": ngat})
    with pytest.raises(KeyboardInterrupt):
        KD.danh_gia(TKD.STUDY, tmp_path, nguon=n)
    assert HB.dang_ap_han() is False


def test_khoa_de_tai_kiem_toan_that_ap_han_cho_moi_khau(tmp_path, monkeypatch):
    """Nguồn THẬT `chuan_khoa.kiem_toan_de_tai` được gọi trong ngữ cảnh áp hạn — kiểm lại toàn diện mọi khâu G0–G10."""
    (tmp_path / "exports" / TKD.STUDY).mkdir(parents=True)
    goi: list = []
    monkeypatch.setattr(CK, "kiem_toan_de_tai", lambda study, goc, **_k: goi.append(HB.dang_ap_han()) or
                        TKD._kiem_toan())
    gia = TKD.Gia()
    n = gia.nguon()
    del n["kiem_toan"]  # dùng nguồn thật `_kiem_toan_that` ⇒ `CK.kiem_toan_de_tai`
    kq = KD.danh_gia(TKD.STUDY, tmp_path, nguon=n)
    assert goi == [True] and kq["ket"] == KD.DAT
