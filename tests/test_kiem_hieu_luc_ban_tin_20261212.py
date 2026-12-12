"""Chốt đánh giá hiệu lực CAPA-20261212-01: `tools/kiem_hieu_luc_ban_tin.py`.

Bốn tiêu chí đo trên dấu vết THẬT sau mốc: có lượt tuần kết thúc (không có ⇒ CHƯA ĐO ĐƯỢC, mã 2 — không bao giờ
báo đạt); không bước nào thoát 120; mỗi ngày tối đa 1 lần gửi không-force; mỗi việc tự phóng tối đa 2 lần/ngày.
Dấu vết dựng trong tmp_path theo đúng khuôn dòng của weekly_safety.sh / tu_khoi_dong.py / notify.ghi_so_da_gui.
"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT / "tools") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "tools"))

import kiem_hieu_luc_ban_tin as K  # noqa: E402

MOC = datetime(2026, 12, 12, 13, 5, 0)


def _ket_thuc(luc: datetime, rc=(0, 0, 0, 0)) -> str:
    buoc = " ".join(f"({i})={ma}" for i, ma in enumerate(rc, 1))
    return (f"===== {luc:%Y-%m-%d %H:%M:%S} : KẾT THÚC — bước {buoc}, "
            f"tổng thể={'PASS' if not any(rc) else 'CÓ BƯỚC LỖI'} =====")


def _gui(luc_may: datetime, ngay: str, force: bool = False) -> str:
    luc = luc_may.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    return json.dumps({"ngay": ngay, "days": 7, "bam": "x", "so_muc": 3, "force": force, "luc": luc})


def _phong(luc: datetime, ma: str = "tuan") -> str:
    return f"===== {luc:%Y-%m-%d %H:%M:%S} : TỰ PHÓNG {ma} ====="


def _chay(tmp_path, tuan=(), gui=(), phong=()):
    log, so, nk = tmp_path / "launchd_weekly.log", tmp_path / "alert_da_gui.jsonl", tmp_path / "tu_khoi_dong.log"
    for duong, dong in ((log, tuan), (so, gui), (nk, phong)):
        if dong:
            duong.write_text("\n".join(dong) + "\n", encoding="utf-8", newline="\n")
    return K.danh_gia(MOC, log, so, nk)


def test_chua_co_luot_sau_moc_la_chua_do_duoc(tmp_path):
    """Lượt hỏng TRƯỚC mốc (sáng 12/12) không tính; không có lượt sau mốc ⇒ mã 2, không bao giờ «đạt»."""
    ma, dong = _chay(tmp_path, tuan=[_ket_thuc(MOC - timedelta(hours=3), (120, 120, 20, 0))])
    assert ma == 2 and "CHƯA ĐO ĐƯỢC" in dong[-2]


def test_khong_co_tep_nao_la_chua_do_duoc(tmp_path):
    assert _chay(tmp_path)[0] == 2


def test_luot_sach_sau_moc_dat(tmp_path):
    ma, dong = _chay(tmp_path, tuan=[_ket_thuc(MOC - timedelta(hours=3), (120, 120, 20, 0)),
                                     _ket_thuc(MOC + timedelta(hours=20), (2, 0, 0, 0))],
                     gui=[_gui(MOC + timedelta(hours=20), "2026-12-13")],
                     phong=[_phong(MOC - timedelta(hours=3))] * 15 + [_phong(MOC + timedelta(hours=19))])
    assert ma == 0, dong
    assert dong[-2] == "KẾT: ĐẠT"


def test_buoc_thoat_120_sau_moc_khong_dat(tmp_path):
    ma, dong = _chay(tmp_path, tuan=[_ket_thuc(MOC + timedelta(hours=20), (0, 120, 0, 0))])
    assert ma == 1 and any("❌ (2)" in d for d in dong)


def test_hai_lan_gui_mot_ngay_khong_dat(tmp_path):
    ma, dong = _chay(tmp_path, tuan=[_ket_thuc(MOC + timedelta(hours=20))],
                     gui=[_gui(MOC + timedelta(hours=20), "2026-12-13"),
                          _gui(MOC + timedelta(hours=21), "2026-12-13")])
    assert ma == 1 and any("❌ (3)" in d for d in dong)


def test_gui_force_khong_tinh(tmp_path):
    ma, _ = _chay(tmp_path, tuan=[_ket_thuc(MOC + timedelta(hours=20))],
                  gui=[_gui(MOC + timedelta(hours=20), "2026-12-13"),
                       _gui(MOC + timedelta(hours=21), "2026-12-13", force=True)])
    assert ma == 0


def test_gui_truoc_moc_khong_tinh(tmp_path):
    """Năm email sáng 12/12 (trước khi có sổ) không làm đỏ phép đo sau sửa."""
    ma, _ = _chay(tmp_path, tuan=[_ket_thuc(MOC + timedelta(hours=20))],
                  gui=[_gui(MOC - timedelta(hours=1), "2026-12-12")] * 2
                  + [_gui(MOC + timedelta(hours=1), "2026-12-12")])
    assert ma == 0


def test_dong_so_hong_khong_dat(tmp_path):
    ma, dong = _chay(tmp_path, tuan=[_ket_thuc(MOC + timedelta(hours=20))], gui=["{hỏng"])
    assert ma == 1 and any("dòng hỏng" in d for d in dong)


def test_tu_phong_vuot_tran_khong_dat(tmp_path):
    ma, dong = _chay(tmp_path, tuan=[_ket_thuc(MOC + timedelta(hours=20))],
                     phong=[_phong(MOC + timedelta(hours=h)) for h in (11, 18, 19)])
    assert ma == 1 and any("❌ (4)" in d for d in dong)


def test_tu_phong_dem_theo_tung_viec(tmp_path):
    ma, _ = _chay(tmp_path, tuan=[_ket_thuc(MOC + timedelta(hours=20))],
                  phong=[_phong(MOC + timedelta(hours=11)), _phong(MOC + timedelta(hours=18)),
                         _phong(MOC + timedelta(hours=19), "thang")])
    assert ma == 0


def test_cli_nhan_moc_khong_giay(tmp_path, capsys):
    (tmp_path / "w.log").write_text(_ket_thuc(MOC + timedelta(hours=1)) + "\n", encoding="utf-8", newline="\n")
    ma = K.main(["--tu", "2026-12-12 13:05", "--log-tuan", str(tmp_path / "w.log"),
                 "--so-da-gui", str(tmp_path / "khong-co.jsonl"), "--nhat-ky-phong", str(tmp_path / "k.log")])
    assert ma == 0 and "KẾT: ĐẠT" in capsys.readouterr().out


def test_hop_dong_khuon_dong_voi_nguon_ghi():
    """Hằng số/khuôn dòng phải khớp nơi GHI: tên sổ của notify, dòng KẾT THÚC của weekly_safety.sh."""
    from app.services import notify

    assert K.TEN_SO_DA_GUI == notify.TEN_SO_DA_GUI
    script = (REPO_ROOT / "scripts/weekly_safety.sh").read_text(encoding="utf-8")
    assert "===== $(date '+%Y-%m-%d %H:%M:%S') : KẾT THÚC — bước (1)=$rc1 (2)=$rc2" in script
