"""Bộ giả lập: «lấy mẫu lại» (bootstrap) không phải «thu mẫu sinh học» (01/12/2026, CI gia-lap rct_cum — PR #453).

Dòng khuôn SAP §5 cho thiết kế CỤM (`g4_quality_gate.DONG_KHUON_BIEN_CO_HIEM_CUM`) nêu «KTC bootstrap theo cụm (lấy mẫu
lại cả cụm có hoàn lại…)». Luật «không áp dụng» của `gia_lap_tron_vong.khong_ap_dung` khớp «lay mau» trần ⇒ coi ô biến
cố hiếm là ô thu mẫu sinh học, điền «Không áp dụng — đề tài không thu mẫu sinh học» ⇒ G4-AUTO-04 REVIEW, kịch bản
rct_cum dừng ở bản nháp G4. Mỗi test khoá MỘT hành vi. Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

import g4_quality_gate as G4  # noqa: E402
import gia_lap_tron_vong as GL  # noqa: E402

META = {"gate_params": {"G1": {"objectives": ["a", "b"]}}}


def test_dong_khuon_bien_co_hiem_cum_van_ap_dung():
    # ô biến cố hiếm của thiết kế cụm phải tới tay «thống kê viên» giả lập, không bị gạt là «không áp dụng»
    dong = G4.dong_khuon_bien_co_hiem(co_cum=True)
    assert "lấy mẫu lại" in dong  # tiền đề: chính dòng khuôn mang cụm từ gây lỗi
    assert GL.khong_ap_dung("Biến cố hiếm", dong, "rct", META) is None


def test_lay_mau_lai_trong_cau_thong_ke_khong_phai_mau_sinh_hoc():
    assert GL.khong_ap_dung("KTC", "KTC bách phân vị sau khi lấy mẫu lại 1.000 lần", "cohort", META) is None


def test_dong_thu_mau_sinh_hoc_van_khong_ap_dung():
    # luật cũ giữ nguyên cho dòng thu mẫu thật (lấy mẫu máu, mẫu sinh học, lấy mẫu trần)
    for dong in ("Lấy mẫu máu tĩnh mạch 5 ml lúc đói", "Mẫu sinh học thu thập sẽ được dùng cho: [CẦN]",
                 "Lấy mẫu: [CẦN CHỦ NHIỆM ĐIỀN]"):
        assert GL.khong_ap_dung("x", dong, "rct", META) == "đề tài không thu mẫu sinh học", dong


def test_chan_doan_van_ap_dung_lay_mau():
    assert GL.khong_ap_dung("x", "Lấy mẫu máu tĩnh mạch 5 ml lúc đói", "diagnostic", META) is None
