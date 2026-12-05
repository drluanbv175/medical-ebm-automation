"""Hồi quy 05/12/2026 — nền Retraction Watch phải được tải lại TRƯỚC khi quá hạn.

Sự cố đo thật 05/12/2026: bản tải 07/11 quá hạn 30 ngày vào 07/12; tác vụ tháng `kiem-rut-bai-kho-thang` chạy
04/12 chỉ tải lại khi «> 30 ngày» (lúc đó 27) ⇒ kỳ tải kế 04/01 ⇒ ~4 tuần canh rút bài EndNote/dashboard/Obsidian
chạy trên nền quá hạn. Nguyên nhân gốc: ngưỡng làm mới bằng đúng chu kỳ tác vụ. Sửa: `--kiem` mã 1 cả khi còn
≤ DU_PHONG_NGAY ngày; `--neu-can` chỉ tải khi cần; `--phong-nen` cho lượt tự sửa mỗi phiên.
Test KHÔNG gọi mạng, KHÔNG phóng tiến trình thật."""
from __future__ import annotations

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(REPO_ROOT / "tools"))

import tai_retraction_watch as trw  # noqa: E402


class _ChiMuc:
    """Chỉ mục giả: tuổi (ngày) cố định, có/không có bản."""

    def __init__(self, tuoi: float | None, san_sang: bool = True) -> None:
        self._tuoi, self._san = tuoi, san_sang

    def san_sang(self) -> bool:
        return self._san

    def tuoi_ngay(self) -> float | None:
        return self._tuoi

    def so_ban_ghi(self) -> int:
        return 31952


def test_han_khong_doi_va_du_phong_nho_hon_chu_ky_thang():
    # HAN_NGAY giữ 30 (khớp so_xac_minh_nguon / kiem_rut_bai_endnote); dự phòng > 0 và đủ để kỳ tháng
    # (≥ 28 ngày) tới trước hạn
    assert trw.HAN_NGAY == 30
    assert 0 < trw.DU_PHONG_NGAY < trw.HAN_NGAY
    assert trw.HAN_NGAY - trw.DU_PHONG_NGAY < 28


def test_ngay_27_la_sap_qua_han_ma_1_ca_su_co_04_12(capsys):
    # đúng ca 04/12: 27 ngày tuổi — bản cũ trả 0 nên tác vụ tháng KHÔNG tải
    assert trw.in_trang_thai(_ChiMuc(27.0)) == 1
    out = capsys.readouterr().out
    assert "SẮP QUÁ HẠN" in out and "QUÁ HẠN, tải lại" not in out


def test_con_xa_han_thi_tuoi_ma_0(capsys):
    assert trw.in_trang_thai(_ChiMuc(trw.HAN_NGAY - trw.DU_PHONG_NGAY - 0.5)) == 0
    assert "còn tươi" in capsys.readouterr().out


def test_ranh_gioi_du_phong_dung_mot_phia():
    moc = trw.HAN_NGAY - trw.DU_PHONG_NGAY
    assert trw.in_trang_thai(_ChiMuc(moc)) == 0          # đúng mốc: chưa tới vùng sắp quá hạn
    assert trw.in_trang_thai(_ChiMuc(moc + 0.01)) == 1   # qua mốc: phải tải sớm


def test_qua_han_van_ma_1_va_noi_qua_han(capsys):
    assert trw.in_trang_thai(_ChiMuc(31.0)) == 1
    assert "QUÁ HẠN, tải lại" in capsys.readouterr().out


def test_vang_ban_ma_2():
    assert trw.in_trang_thai(_ChiMuc(None, san_sang=False)) == 2


def test_neu_can_tuoi_thi_khong_goi_tai():
    goi = []
    assert trw.neu_can(_ChiMuc(3.0), "", "tu-dong", ham_tai=lambda e, n: goi.append((e, n)) or 0) == 0
    assert goi == []


def test_neu_can_sap_qua_han_thi_tai_va_tra_ma_cua_lan_tai():
    goi = []
    assert trw.neu_can(_ChiMuc(27.0), "", "gitlab", ham_tai=lambda e, n: goi.append((e, n)) or 0) == 0
    assert goi == [("", "gitlab")]
    # tải hỏng ⇒ mã 2 lan ra (không nuốt thành «ổn»)
    assert trw.neu_can(_ChiMuc(40.0), "", "tu-dong", ham_tai=lambda e, n: 2) == 2


def test_neu_can_vang_ban_cung_tai():
    goi = []
    trw.neu_can(_ChiMuc(None, san_sang=False), "", "tu-dong", ham_tai=lambda e, n: goi.append(n) or 0)
    assert goi == ["tu-dong"]


def test_phong_nen_dung_lenh_neu_can_trong_nen_va_giu_khoa(tmp_path):
    khoa = tmp_path / "rw.lock"
    lenh = []
    assert trw.phong_nen(spawner=lenh.append, tep_khoa=khoa) is True
    assert lenh and lenh[0][1].endswith("tai_retraction_watch.py")
    assert lenh[0][2:] == ["--neu-can", "--trong-nen"]
    assert khoa.exists()
    # lượt thứ hai trong lúc lượt đầu còn giữ khoá ⇒ không phóng
    assert trw.phong_nen(spawner=lenh.append, tep_khoa=khoa) is False
    assert len(lenh) == 1


def test_khoa_cu_qua_han_duoc_chiem_lai(tmp_path):
    import os
    import time
    khoa = tmp_path / "rw.lock"
    khoa.write_text("1", encoding="utf-8", newline="\n")
    cu = time.time() - trw.HAN_KHOA_GIAY - 5
    os.utime(khoa, (cu, cu))
    assert trw.lay_khoa(khoa) is True


def test_duoi_pytest_khong_phong_tien_trinh_that(tmp_path, monkeypatch):
    goi = []
    import subprocess
    monkeypatch.setattr(subprocess, "Popen", lambda *a, **k: goi.append(a))
    assert trw.phong_nen(tep_khoa=tmp_path / "rw.lock") is False
    assert goi == [] and not (tmp_path / "rw.lock").exists()


def test_python_nen_uu_tien_venv_co_certifi(tmp_path, monkeypatch):
    venv = tmp_path / ".ebm-venv" / "bin"
    venv.mkdir(parents=True)
    (venv / "python").write_text("", encoding="utf-8", newline="\n")
    monkeypatch.setattr(trw.Path, "home", classmethod(lambda cls: tmp_path))
    assert trw._python_nen() == str(venv / "python")
    (venv / "python").unlink()
    assert trw._python_nen() == sys.executable
