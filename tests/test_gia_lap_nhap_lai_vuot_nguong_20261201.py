"""Bộ giả lập trọn vòng đi đúng NTC-G5-6 (bác sĩ duyệt nguyên văn 30/11/2026): «vượt ngưỡng ⇒ nhập lại».

01/12/2026: kịch bản ít ô (định tính 140 ô, tổng quan gộp 120 ô) cài 4 lỗi nhập ⇒ 2,9–3,3 % > ngưỡng 1 % QLDL khai
trước ⇒ G5-AUTO-14 BLOCK (đúng). Bộ giả lập phải làm như người thật: nhập lại TOÀN BỘ từ phiếu gốc rồi so lần nữa —
KHÔNG hạ ngưỡng, KHÔNG so lại hai bản đã sửa (trùng khớp hiển nhiên). Ngoại tuyến, dữ liệu giả, không chạy công cụ.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent.parent
for _p in (ROOT, ROOT / "tools"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import gia_lap_tron_vong as GL  # noqa: E402

HANG = [{"record_id": f"P{i:03d}", "tuoi": 40 + (i % 50), "nam": i % 2} for i in range(1, 41)]


def test_cai_loi_nhap_mac_dinh_hai_cong_hai_va_toi_da():
    lan1, lan2 = GL.cai_loi_nhap(HANG)
    assert (len(lan1), len(lan2)) == (2, 2)
    assert tuple(map(len, GL.cai_loi_nhap(HANG, toi_da=(1, 0)))) == (1, 0)
    assert tuple(map(len, GL.cai_loi_nhap(HANG, toi_da=(0, 0)))) == (0, 0)
    assert tuple(map(len, GL.cai_loi_nhap(HANG, toi_da=(3, 1)))) == (3, 1)


def _gia(tmp_path: Path, so_o: int, so_lech: int, nguong=0.01, so_lech_lai: int = 0):
    """Đối tượng giả lập tối thiểu: ghi tóm tắt lượt đầu; `chay` ghi tóm tắt lượt nhập lại với `so_lech_lai` ô lệch."""
    nl = tmp_path / "nhap_lieu"
    (nl / "so_sanh_1").mkdir(parents=True)
    (nl / "so_sanh_1" / "NHAP_KEP_tom_tat.json").write_text(json.dumps(
        {"so_o_so_sanh": so_o, "so_o_lech": so_lech, "ty_le_lech": so_lech / so_o}), encoding="utf-8", newline="\n")
    goi: list = []
    excel: list = []

    def chay(ten, tool, *tham):
        goi.append(tham)
        ra = Path(tham[tham.index("--ra") + 1])
        ra.mkdir(parents=True, exist_ok=True)
        (ra / "NHAP_KEP_tom_tat.json").write_text(json.dumps(
            {"so_o_so_sanh": so_o, "so_o_lech": so_lech_lai, "ty_le_lech": so_lech_lai / so_o}), encoding="utf-8",
            newline="\n")
        return {"ma": 0}

    meta = {"gate_params": {"G5": {"nguong_sai_nhap_lieu": {"ty_le_toi_da": nguong}}}}
    gia = SimpleNamespace(study="DT", buoc=[], du_lieu={}, dung=None, _meta=lambda: meta, chay=chay,
                          _ghi_excel=lambda mau, ra, hang, sai: excel.append((ra.name, dict(sai))))
    return gia, nl, goi, excel


def test_duoi_nguong_khong_nhap_lai(tmp_path):
    gia, nl, goi, excel = _gia(tmp_path, so_o=1000, so_lech=4)  # 0,4 % ≤ 1 %
    GL.TronVong._nhap_lai_neu_vuot_nguong(gia, nl, HANG)
    assert goi == [] and excel == [] and gia.dung is None and "nhap_lai" not in gia.du_lieu


def test_bang_nguong_khong_nhap_lai(tmp_path):
    gia, nl, goi, _ = _gia(tmp_path, so_o=400, so_lech=4)  # đúng 1 % — «vượt» là lớn hơn hẳn
    GL.TronVong._nhap_lai_neu_vuot_nguong(gia, nl, HANG)
    assert goi == [] and gia.dung is None


def test_vuot_nguong_nhap_lai_toan_bo_va_so_lai(tmp_path):
    gia, nl, goi, excel = _gia(tmp_path, so_o=140, so_lech=4)  # 2,86 % > 1 %
    GL.TronVong._nhap_lai_neu_vuot_nguong(gia, nl, HANG)
    assert len(goi) == 1 and str(nl / "so_sanh_2") in goi[0]
    assert [t for t, _ in excel] == ["lan1_nhap_lai.xlsx", "lan2_nhap_lai.xlsx"]
    assert sum(len(s) for _, s in excel) == int(140 * GL.TY_LE_LOI_NHAP_LAI_GIA_LAP)  # 140 ô ⇒ 0 lỗi
    assert gia.du_lieu["nhap_lai"]["luot_dau"] == {"so_o": 140, "so_lech": 4} and gia.dung is None
    assert any("VƯỢT ngưỡng" in b["buoc"] for b in gia.buoc)


def test_nhap_lai_van_co_loi_that_khi_du_lieu_lon(tmp_path):
    gia, nl, _, excel = _gia(tmp_path, so_o=380, so_lech=8)  # 2,1 % > 1 % ⇒ nhập lại với ⌊380 × 0,4 %⌋ = 1 lỗi
    GL.TronVong._nhap_lai_neu_vuot_nguong(gia, nl, HANG)
    assert sum(len(s) for _, s in excel) == 1 == gia.du_lieu["nhap_lai"]["nhap_lai"]["loi_cai"]


def test_nhap_lai_van_vuot_thi_dung_de_cong_chan(tmp_path):
    gia, nl, _, _ = _gia(tmp_path, so_o=140, so_lech=4, so_lech_lai=2)  # lượt lại 1,43 % vẫn > 1 %
    GL.TronVong._nhap_lai_neu_vuot_nguong(gia, nl, HANG)
    assert gia.dung == "G5:sai_nhap_lieu_van_vuot_nguong_sau_nhap_lai"


def test_nhap_lai_bang_nguong_la_dat(tmp_path):
    gia, nl, _, _ = _gia(tmp_path, so_o=200, so_lech=4, so_lech_lai=2)  # lượt đầu 2 %, lượt lại đúng 1 % ⇒ đạt
    GL.TronVong._nhap_lai_neu_vuot_nguong(gia, nl, HANG)
    assert gia.dung is None and gia.du_lieu["nhap_lai"]["nhap_lai"]["so_lech"] == 2


def test_chua_khai_nguong_thi_khong_tu_nhap_lai(tmp_path):
    gia, nl, goi, _ = _gia(tmp_path, so_o=140, so_lech=4)
    gia._meta = lambda: {"gate_params": {"G5": {}}}
    GL.TronVong._nhap_lai_neu_vuot_nguong(gia, nl, HANG)
    assert goi == [] and gia.dung is None
