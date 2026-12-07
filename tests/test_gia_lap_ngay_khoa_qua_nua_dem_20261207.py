"""Bộ giả lập trọn vòng: ngày khoá dữ liệu ghi ĐÚNG LÚC khoá, không phải ngày bắt đầu lượt (07/12/2026).

CI của PR #548: kịch bản cohort_its chạy 23:47 → 00:07 UTC. Ngày khoá là `hom_nay` lúc BẮT ĐẦU lượt (06/12), còn chữ
ký G4 trên sổ cái mang giờ thật (07/12) ⇒ chốt HARKing G4-HUMAN-06 («ký G4 SAU ngày khoá dữ liệu») hạ G4 khỏi PASS ⇒ ký
G5 bị từ chối vì khâu trước chưa khoá ⇒ G6.5 sập. Chốt ở đây: ngày khoá không bao giờ sớm hơn ngày máy lúc khoá, chốt
HARKing không bắt chữ ký ký trước khoá trong cùng lượt, và lệnh khoá THẬT SỰ nhận ngày đó (dòng thi hành của
`TronVong.g5`).
"""
from __future__ import annotations

import ast
import sys
from datetime import date, timedelta
from pathlib import Path

GOC = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(GOC / "tools"))

import g4_quality_gate as G4Q  # noqa: E402
import gia_lap_tron_vong as TV  # noqa: E402


def _tv(tmp_path: Path, hom_nay: date) -> "TV.TronVong":
    return TV.TronVong("thuan_tap_its", tmp_path / "repo", hom_nay=hom_nay,
                       chay=lambda *a, **k: {"ma": 0, "ra": "", "crash": False})


class _NgayMai(date):
    """Đồng hồ máy đã sang ngày 07/12/2026 (lượt bắt đầu 06/12)."""

    @classmethod
    def today(cls) -> date:
        return date(2026, 12, 7)


def test_ngay_khoa_theo_dong_ho_luc_khoa_khi_luot_qua_nua_dem(tmp_path, monkeypatch):
    monkeypatch.setattr(TV, "date", _NgayMai)
    tv = _tv(tmp_path, date(2026, 12, 6))
    assert tv._ngay_khoa() == "2026-12-07"
    # ký G4 lúc 00:01 UTC ngày 07/12, khoá dữ liệu sau đó: với ngày khoá ĐÚNG LÚC, chốt HARKing không bắt ...
    assert G4Q.ky_sau_khoa_du_lieu("", tv._ngay_khoa(), "2026-12-07T00:01:00+00:00") is None
    # ... còn ngày bắt đầu lượt (cách cũ) làm chính chữ ký đó thành «ký SAU ngày khoá» — đúng cơ chế sự cố
    assert "SAU ngày khoá dữ liệu" in (G4Q.ky_sau_khoa_du_lieu("", tv.hom_nay.isoformat(),
                                                               "2026-12-07T00:01:00+00:00") or "")


def test_ngay_khoa_giu_ngay_tiem_khi_muon_hon_va_hom_nay_khi_cung_ngay(tmp_path):
    tuong_lai = date.today() + timedelta(days=3)
    assert _tv(tmp_path, tuong_lai)._ngay_khoa() == tuong_lai.isoformat()
    assert _tv(tmp_path, date.today())._ngay_khoa() == date.today().isoformat()
    assert _tv(tmp_path, date.today() - timedelta(days=1))._ngay_khoa() == date.today().isoformat()


def test_lenh_khoa_cua_g5_nhan_ngay_khoa_dung_luc():
    """Dòng THI HÀNH: giá trị sau «--lock-date» trong `TronVong.g5` là biến gán từ `self._ngay_khoa()` (không khớp chuỗi
    cả tệp — bình luận cùng chữ sẽ làm xanh giả)."""
    cay = ast.parse((GOC / "tools" / "gia_lap_tron_vong.py").read_text(encoding="utf-8"))
    lop = next(n for n in cay.body if isinstance(n, ast.ClassDef) and n.name == "TronVong")
    g5 = next(n for n in lop.body if isinstance(n, ast.FunctionDef) and n.name == "g5")
    bien = []
    for nut in ast.walk(g5):
        if isinstance(nut, ast.List):
            for i, ph in enumerate(nut.elts[:-1]):
                if isinstance(ph, ast.Constant) and ph.value == "--lock-date":
                    bien.append(nut.elts[i + 1])
    assert len(bien) == 1 and isinstance(bien[0], ast.Name), bien
    gan = [n for n in ast.walk(g5) if isinstance(n, ast.Assign)
           and any(isinstance(t, ast.Name) and t.id == bien[0].id for t in n.targets)]
    assert gan and all(isinstance(n.value, ast.Call) and isinstance(n.value.func, ast.Attribute)
                       and n.value.func.attr == "_ngay_khoa" for n in gan), [ast.unparse(n) for n in gan]
