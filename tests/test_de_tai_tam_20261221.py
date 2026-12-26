"""Chốt đề tài TẠM trong exports/ thật — tên mới mỗi lần tạo, không bao giờ tạo LẠI tên vừa xoá (21/12/2026).

Bác sĩ: «đừng để lỗi đồng bộ Onedrive» · «Sửa luôn test Repo». Đo 21/12: 56 thư mục `PYTEST-*`/`TEST-*` đã lên máy chủ
OneDrive rồi bị xoá; lượt test sau tạo lại đúng tên ⇒ `HandleRecycledFile` ⇒ OneDrive tự ngắt. Xem tests/de_tai_tam.py.
"""
from __future__ import annotations

import os
import time
from pathlib import Path

import pytest

from tests import de_tai_tam as DTT


def test_ten_tam_cung_test_cung_goc_thi_cung_ten_khac_test_thi_khac(monkeypatch):
    monkeypatch.setenv("PYTEST_CURRENT_TEST", "tests/t.py::a (call)")
    a = DTT.ten_tam("PYTEST-X")
    monkeypatch.setenv("PYTEST_CURRENT_TEST", "tests/t.py::a (teardown)")
    assert DTT.ten_tam("PYTEST-X") == a, "fixture và thân của CÙNG test phải khớp tên"
    assert DTT.ten_tam("PYTEST-Y") != a
    monkeypatch.setenv("PYTEST_CURRENT_TEST", "tests/t.py::b (setup)")
    assert DTT.ten_tam("PYTEST-X") != a, "test khác ⇒ tên khác (không tạo lại tên test trước vừa xoá)"
    monkeypatch.delenv("PYTEST_CURRENT_TEST")
    n1, n2 = DTT.ten_tam("PYTEST-X"), DTT.ten_tam("PYTEST-X")
    assert n1 == n2 and n1 != a, "ngoài test ⇒ cùng gốc cùng tên (hằng mức module khớp nhau), khác tên trong test"


def test_ten_tam_khac_goc_thi_khac_ten_va_mang_dau_luot(monkeypatch):
    monkeypatch.setenv("PYTEST_CURRENT_TEST", "tests/t.py::c (call)")
    a, b = DTT.ten_tam("PYTEST-X"), DTT.ten_tam("PYTEST-X2")
    assert a != b
    for t, goc in ((a, "PYTEST-X"), (b, "PYTEST-X2")):
        assert t.startswith(goc + "-")
        m = DTT.KHUON_TEN_TAM.match(t)
        assert m and m.group("goc") == goc and m.group("dau") == DTT.DAU_LUOT
        assert DTT.cua_luot_nay(t)
    assert len(DTT.DAU_LUOT) == 7
    khac = "zzzzzzz" if DTT.DAU_LUOT != "zzzzzzz" else "yyyyyyy"
    assert not DTT.cua_luot_nay("PYTEST-X")
    assert not DTT.cua_luot_nay("PYTEST-X-%s-1" % khac)
    with pytest.raises(ValueError):
        DTT.ten_tam("  ")


def test_ten_tam_ngan_de_duong_dan_windows_khong_vuot_gioi_han():
    t = DTT.ten_tam("PYTEST-BLOCK-_with_effect_size_passes")
    assert len(t) - len("PYTEST-BLOCK-_with_effect_size_passes") <= 12


def _canh(tmp_path: Path) -> DTT.CanhTenTam:
    ex = tmp_path / "exports"
    ex.mkdir()
    c = DTT.CanhTenTam(ex)
    DTT.dang_ky(c)
    return c


def test_chot_bat_ten_co_dinh_va_ten_lap_nhung_khong_bat_ten_tam_moi(tmp_path):
    c = _canh(tmp_path)
    try:
        ex = tmp_path / "exports"
        c.test_dang_chay = "t::co_dinh"
        (ex / "PYTEST-CO-DINH").mkdir()
        c.test_dang_chay = "t::dung"
        ten = DTT.ten_tam("PYTEST-DUNG")
        (ex / ten).mkdir()
        (ex / ten).mkdir(exist_ok=True)            # mkdir trên thư mục ĐÃ có: không phải tạo mới
        (ex / ten / "G2").mkdir()                   # thư mục cháu: ngoài phạm vi chốt
        (tmp_path / "ngoai").mkdir()                # ngoài exports: ngoài phạm vi
        c.test_dang_chay = "t::lap"
        os.rmdir(ex / ten / "G2")
        os.rmdir(ex / ten)
        (ex / ten).mkdir()                          # tạo LẠI đúng tên vừa xoá trong cùng lượt
        assert [(v.ten, v.ly_do) for v in c.rut_cua_test("t::co_dinh")] == [("PYTEST-CO-DINH", DTT.LY_DO_CO_DINH)]
        assert c.rut_cua_test("t::dung") == []
        assert [(v.ten, v.ly_do) for v in c.rut_cua_test("t::lap")] == [(ten, DTT.LY_DO_LAP)]
        assert c.rut_tat_ca() == []
    finally:
        DTT.huy_dang_ky(c)


def test_chot_bat_ca_makedirs_va_ten_cua_luot_khac(tmp_path):
    c = _canh(tmp_path)
    try:
        ex = tmp_path / "exports"
        c.test_dang_chay = "t::a"
        os.makedirs(ex / "TEST-VONG15-NI-CLI" / "sau")
        khac = "PYTEST-X-%s-1" % ("zzzzzzz" if DTT.DAU_LUOT != "zzzzzzz" else "yyyyyyy")
        (ex / khac).mkdir()
        assert sorted(v.ten for v in c.rut_cua_test("t::a")) == sorted(["TEST-VONG15-NI-CLI", khac])
        # Sự kiện KHÁC os.mkdir (vd đổi tên, xoá) không phải «tạo thư mục» — chốt bỏ qua.
        c.nhan("os.rmdir", (str(ex / "PYTEST-XOA"),))
        c.nhan("os.rename", (str(ex / "PYTEST-A"), str(ex / "PYTEST-B")))
        assert c.vi_pham == []
        # Tạo NGOÀI mọi test (vd lúc nạp module) ⇒ vẫn bị rút ở cuối lượt, rút xong thì sạch.
        c.test_dang_chay = "<ngoài test>"
        (ex / "PYTEST-NGOAI-TEST").mkdir()
        assert [(v.test, v.ten) for v in c.rut_tat_ca()] == [("<ngoài test>", "PYTEST-NGOAI-TEST")]
        assert c.rut_tat_ca() == [] and c.vi_pham == []
    finally:
        DTT.huy_dang_ky(c)


def test_exports_chua_co_thi_lan_tao_hong_khong_tinh_la_tao_lai(tmp_path):
    """26/12/2026: bản sao mới tinh chưa có exports/ ⇒ `mkdir(parents=True)` gọi os.mkdir hai lần cho cùng một tên (lần
    đầu hỏng vì thiếu thư mục cha), chốt đếm cả lần hỏng nên phép thử đầu tiên tạo đề tài bị đánh đỏ oan."""
    ex = tmp_path / "exports"
    c = DTT.dang_ky(DTT.CanhTenTam(ex))
    try:
        c.test_dang_chay = "t::dau"
        ten = DTT.ten_tam("PYTEST-DAU")
        (ex / ten).mkdir(parents=True)
        assert c.rut_tat_ca() == []
        os.rmdir(ex / ten)
        (ex / ten).mkdir()
        assert [v.ly_do for v in c.rut_tat_ca()] == [DTT.LY_DO_LAP]
    finally:
        DTT.huy_dang_ky(c)


def test_don_thu_muc_sot_chi_xoa_dung_khuon_cua_luot_khac_va_da_cu(tmp_path):
    ex = tmp_path / "exports"
    ex.mkdir()
    khac = "zzzzzzz" if DTT.DAU_LUOT != "zzzzzzz" else "yyyyyyy"
    cu_sot = ex / ("PYTEST-G2-%s-3" % khac)
    moi_sot = ex / ("PYTEST-G4-%s-4" % khac)
    cua_luot = ex / DTT.ten_tam("PYTEST-G5")
    that = ex / "btm-dtd2-ngoai-tru-BVQY175"
    co_dinh = ex / "PYTEST-CO-DINH"
    for d in (cu_sot, moi_sot, cua_luot, that, co_dinh):
        d.mkdir()
        (d / "x.json").write_text("{}", encoding="utf-8", newline="\n")
    (ex / ("PYTEST-TEP-%s-9" % khac)).write_text("tệp, không phải thư mục", encoding="utf-8", newline="\n")
    bay_gio = time.time()
    cu = bay_gio - DTT.HAN_DON_SOT_GIAY - 60
    for d in (cu_sot, cua_luot, that, co_dinh):
        os.utime(d, (cu, cu))
    da_xoa = DTT.don_thu_muc_sot(ex, bay_gio=bay_gio)
    assert da_xoa == [cu_sot.name]
    assert not cu_sot.exists()
    for d in (moi_sot, cua_luot, that, co_dinh):
        assert d.is_dir(), d.name
    assert DTT.don_thu_muc_sot(tmp_path / "khong-co") == []


def test_conftest_noi_chot_vao_exports_that_va_don_sot_luc_bat_dau():
    """Chốt phải canh ĐÚNG exports/ thật của cây, và conftest phải gọi dọn sót + đánh đỏ theo test."""
    goc = Path(__file__).resolve().parents[1]
    cac = DTT.cac_canh()
    assert any(c.exports == os.path.normcase(os.path.realpath(goc / "exports")) for c in cac)
    nguon = (goc / "tests" / "conftest.py").read_text(encoding="utf-8")
    dong = [d.strip() for d in nguon.splitlines() if not d.strip().startswith("#")]
    assert "DTT.don_thu_muc_sot(_EXPORTS_THAT)" in dong
    assert "_CANH_TEN_TAM = DTT.dang_ky(DTT.CanhTenTam(_EXPORTS_THAT))" in dong
    assert any("canh.rut_cua_test(item.nodeid)" in d and "DTT.cac_canh()" in d for d in dong)
    assert any("canh.rut_tat_ca()" in d and "DTT.cac_canh()" in d for d in dong)
    # logstart phải gắn đúng test đang chạy cho chốt — không thì vi phạm rơi vào mục «ngoài mọi test».
    dang_chay = os.environ["PYTEST_CURRENT_TEST"].rsplit(" (", 1)[0]
    canh_that = [c for c in cac if c.exports == os.path.normcase(os.path.realpath(goc / "exports"))]
    assert canh_that and all(c.test_dang_chay == dang_chay for c in canh_that)


def test_khuon_ten_rieng_cua_canary_khop_cong_cu_that():
    """Khuôn tên canary chép trong de_tai_tam phải khớp CÔNG CỤ thật — hai bên trôi nhau là chốt đỏ oan hoặc lọt."""
    import sys
    goc = Path(__file__).resolve().parents[1]
    sys.path.insert(0, str(goc / "tools"))
    import thu_dau_cuoi_cong_nghien_cuu as CANARY  # noqa: PLC0415
    assert CANARY._TIEN_TO_WIRING == "CANARY-WIRING-NC-"
    assert CANARY._MAU_TEN_LUOT.pattern == r"-\d+-\d{8}T\d{6}Z-\d+"
    for chk in CANARY.build_wiring_checks():
        assert DTT.ten_rieng_moi_luot(f"{chk.study}-{CANARY._hau_to_luot_wiring()}"), chk.study
        assert not DTT.ten_rieng_moi_luot(chk.study), "tên gốc CỐ ĐỊNH của canary (bản cũ) phải bị bắt"
    assert not DTT.ten_rieng_moi_luot("PYTEST-G2-GUARD")
    assert not DTT.ten_rieng_moi_luot("CANARY-WIRING-NC-G8-20261221")
