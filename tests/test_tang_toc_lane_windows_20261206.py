"""Khoá ba bản tăng tốc lane Windows của offline-ci (06/12/2026) — mỗi bản giữ NGUYÊN hành vi được kiểm.

Đo trên JUnit của CI (lượt 47644271552): lane Windows 70,7 phút test / trần 90; PR #544 bị huỷ đúng phút 90 mà không
test nào trượt. Ba họ lãng phí đo được, vá tại nguồn:
  1. `tests/sqlite_tam_nhanh.py` — DB SQLite tạm: 30 câu DDL tự commit của init_db() ⇒ 30 vòng tạo/fsync/xoá tệp
     -journal; ~3,5 s/test trên Windows (Ubuntu 0,3 s). Móc conftest đặt journal RAM + bỏ fsync, CHỈ cho DB trong thư
     mục tạm.
  2. `tests/dong_ho_ao.py` — giãn nhịp 0,5 s của SciteClient quay bận tới hạn thật khi test thay sleep bằng hàm rỗng.
  3. `tools/moi_truong_venv.py` — đo cây import của 32 điểm vào parse lại cùng một tệp tới 32 lần (4.661 lần, 150 s
     trên Windows) ⇒ đệm tên-import theo tệp (khoá có mtime_ns + kích thước).
"""
from __future__ import annotations

import ast
import os
import sys
import tempfile
import time
from pathlib import Path

import pytest
from sqlalchemy import create_engine, text

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "tools") not in sys.path:
    sys.path.insert(0, str(ROOT / "tools"))

import moi_truong_venv as MV  # noqa: E402

from app.utils import http as http_mod  # noqa: E402
from tests import sqlite_tam_nhanh as STN  # noqa: E402
from tests.dong_ho_ao import gan_dong_ho_ao  # noqa: E402

# ════════════════════════════════════════════════════════════════════════════
# 1. SQLite tạm: journal RAM + bỏ fsync, chỉ trong thư mục tạm
# ════════════════════════════════════════════════════════════════════════════


def _pragma(engine, ten: str):
    with engine.connect() as c:
        return c.execute(text(f"PRAGMA {ten}")).scalar()


def test_moc_da_dang_ky_tu_conftest():
    assert STN._DA_DANG_KY["co"] is True
    # gọi lại không gắn thêm móc thứ hai
    STN.dang_ky()
    assert STN._DA_DANG_KY["co"] is True


def test_db_tep_trong_thu_muc_tam_duoc_dat_journal_ram_va_bo_fsync(tmp_path):
    """Engine MỚI tạo trong test (không qua app.database) vẫn nhận móc ⇒ móc gắn ở cấp lớp Engine."""
    e = create_engine(f"sqlite:///{tmp_path / 'tam.db'}")
    try:
        assert str(_pragma(e, "journal_mode")).lower() == "memory"
        assert _pragma(e, "synchronous") == 0
    finally:
        e.dispose()


def test_db_ngoai_thu_muc_tam_khong_bi_dong_toi(tmp_path, monkeypatch):
    """Rào: DB không nằm dưới thư mục tạm (vd DB thật ở data/ hay OneDrive) giữ nguyên chế độ mặc định của sqlite.

    Không ghi tệp ra ngoài thư mục tạm: giả định thư mục tạm là một thư mục KHÁC để tmp_path thành «ngoài tạm»."""
    khac = tmp_path / "thu_muc_tam_khac"
    khac.mkdir()
    monkeypatch.setattr(STN, "_thu_muc_tam", lambda: os.path.normcase(os.path.realpath(str(khac))))
    e = create_engine(f"sqlite:///{tmp_path / 'that.db'}")
    try:
        assert str(_pragma(e, "journal_mode")).lower() == "delete"
        assert _pragma(e, "synchronous") == 2  # FULL — mặc định của sqlite
    finally:
        e.dispose()


def test_la_db_tam_phan_biet_ram_tam_va_ngoai():
    assert STN.la_db_tam("") is True and STN.la_db_tam(None) is True
    assert STN.la_db_tam(os.path.join(tempfile.gettempdir(), "x", "a.db")) is True
    assert STN.la_db_tam(str(ROOT / "data" / "processed" / "ebm.db")) is False


def test_ket_noi_khong_phai_sqlite3_bi_bo_qua():
    assert STN.ap_cho_ket_noi(object()) is False


# ════════════════════════════════════════════════════════════════════════════
# 2. Đồng hồ ảo: giãn nhịp không quay bận, lượt ngủ ghi lại vẫn đúng
# ════════════════════════════════════════════════════════════════════════════


def test_dong_ho_ao_khong_cho_that_ma_van_ghi_dung_khoang_gian(monkeypatch):
    ngu: list = []
    goc = http_mod._last_request_at
    da_ngu = gan_dong_ho_ao(monkeypatch, ngu)
    assert http_mod._last_request_at is not goc and http_mod._last_request_at == {}
    url = "https://api.vi-du-dong-ho-ao.test/a"
    bat_dau = time.perf_counter()
    http_mod._throttle(url, 0.5)
    http_mod._throttle(url, 0.5)
    http_mod._throttle(url, 0.5)
    that = time.perf_counter() - bat_dau
    assert that < 0.25, f"giãn nhịp phải chạy trên đồng hồ ảo, không chờ thật ({that:.2f}s)"
    # hai lượt chờ, mỗi lượt đúng một lần ngủ ≈ 0,5 s (không có hàng triệu lượt ngủ vụn của vòng quay bận)
    assert len(ngu) == 2 and all(0.4 < s <= 0.5 for s in ngu), ngu
    assert da_ngu() == pytest.approx(sum(ngu))


@pytest.mark.parametrize("goc", [4094.5, 4095.0, 1_048_575.0])
def test_dong_ho_ao_chinh_xac_khi_gio_that_dung_yen_quanh_luy_thua_2(monkeypatch, goc):
    """Hồi quy CI Windows PR y khoa #578 (09/12/2026): lượt ngủ ra 0.5000000000004547 > 0,5.

    Giả đúng đồng hồ Windows (GetTickCount64): bội số 1 ms, ĐỨNG YÊN giữa các lần gọi, giá trị cỡ thời gian máy đã chạy
    ngay dưới một lũy thừa 2 (4096 s ≈ phút 67 của lane; 2²⁰ s cho máy chạy lâu). Trước bản sửa fixture: 248/2000 mốc
    quanh 4095 s cho [0.5, 0.5000000000004547]. Khoảng giãn nhị phân phải ra ĐÚNG 0,5 ở mọi mốc — so bằng `==`, không
    dung sai: lệch 1 ulp ở đây là lỗi của đồng hồ ảo, không phải của mã giãn nhịp.
    """
    for i in range(1000):
        t = round(goc + i * 0.001, 3)
        with monkeypatch.context() as mp:
            mp.setattr(time, "monotonic", lambda t=t: t)
            ngu: list = []
            gan_dong_ho_ao(mp, ngu)
            url = "https://api.vi-du-luy-thua-2.test/a"
            for _ in range(3):
                http_mod._throttle(url, 0.5)
            assert ngu == [0.5, 0.5], (t, ngu)


# ════════════════════════════════════════════════════════════════════════════
# 3. Đệm cây import theo tệp: nhanh, nhưng tệp sửa thì phải đo lại
# ════════════════════════════════════════════════════════════════════════════


def test_tep_sua_sau_lan_do_dau_thi_do_lai(tmp_path):
    p = tmp_path / "s.py"
    p.write_text("import json\nimport thu_vien_gia_a\n", encoding="utf-8", newline="\n")
    assert MV.thu_vien_cua_script(p) == {"thu_vien_gia_a"}
    p.write_text("import thu_vien_gia_bbb\n", encoding="utf-8", newline="\n")
    st = p.stat()
    os.utime(p, ns=(st.st_atime_ns, st.st_mtime_ns + 2_000_000_000))
    assert MV.thu_vien_cua_script(p) == {"thu_vien_gia_bbb"}, "đệm cũ không được che nội dung mới của tệp"


def test_cung_noi_dung_cung_kich_thuoc_nhung_mtime_moi_van_do_lai(tmp_path):
    p = tmp_path / "s2.py"
    p.write_text("import thu_vien_gia_x\n", encoding="utf-8", newline="\n")
    assert MV.thu_vien_cua_script(p) == {"thu_vien_gia_x"}
    p.write_text("import thu_vien_gia_y\n", encoding="utf-8", newline="\n")  # cùng độ dài
    st = p.stat()
    os.utime(p, ns=(st.st_atime_ns, st.st_mtime_ns + 2_000_000_000))
    assert MV.thu_vien_cua_script(p) == {"thu_vien_gia_y"}


def test_hai_diem_vao_chung_module_chi_parse_module_chung_mot_lan(tmp_path, monkeypatch):
    """Chống hồi quy tốc độ: đo nhiều điểm vào không parse lại tệp đã parse (trước đây 4.661 lần cho 32 điểm vào)."""
    dem = {"n": 0}
    goc = ast.parse

    def _dem(*a, **k):
        dem["n"] += 1
        return goc(*a, **k)

    monkeypatch.setattr(MV.ast, "parse", _dem)
    monkeypatch.setattr(MV, "_TEN_IMPORT_DEM", {})
    for ten in ("g0_quality_gate.py", "g1_quality_gate.py"):
        MV.thu_vien_cua_script(MV.TOOLS / ten)
    lan_dau = dem["n"]
    dem["n"] = 0
    for ten in ("g0_quality_gate.py", "g1_quality_gate.py"):
        MV.thu_vien_cua_script(MV.TOOLS / ten)
    assert lan_dau > 0 and dem["n"] == 0, f"lượt đo lại phải dùng đệm: parse {dem['n']} lần (lượt đầu {lan_dau})"


# ════════════════════════════════════════════════════════════════════════════
# 4. nhac(): lọc chuỗi con trước regex — cùng kết quả, không quét regex khi tên vắng mặt
# ════════════════════════════════════════════════════════════════════════════


def test_nhac_giu_nguyen_ranh_gioi_tu():
    import tieu_chuan_hoan_thien as TC

    assert TC.nhac("dùng tools/run_g3_auto.py để tính", "tools/run_g3_auto.py") is True
    assert TC.nhac("dùng run_g3_auto_cu để tính", "tools/run_g3_auto.py") is False, "chuỗi con dính chữ không tính"
    assert TC.nhac("chốt G2-AUTO-07 đạt", "G2-AUTO-07") is True
    assert TC.nhac("chốt G2-AUTO-070 đạt", "G2-AUTO-07") is False


def test_nhac_khong_quet_regex_khi_ten_vang_mat(monkeypatch):
    """Chống hồi quy tốc độ: C1–C6 gọi nhac() ~4.800 lần, đa số cặp không nhắc nhau — không quét regex cho chúng."""
    import tieu_chuan_hoan_thien as TC

    dem = {"n": 0}
    goc = TC._rx_ten

    def _dem(ten):
        dem["n"] += 1
        return goc(ten)

    monkeypatch.setattr(TC, "_rx_ten", _dem)
    van = "một agent dài " * 2000
    assert TC.nhac(van, "tools/run_g3_auto.py") is False
    assert dem["n"] == 0, "tên vắng mặt nguyên văn ⇒ không cần regex"
    assert TC.nhac(van + " run_g3_auto ", "tools/run_g3_auto.py") is True and dem["n"] == 1
