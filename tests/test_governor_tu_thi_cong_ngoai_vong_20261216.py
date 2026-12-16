# -*- coding: utf-8 -*-
"""RESEARCH GOVERNOR — vòng tự thi công (YC-12): việc NGOÀI VÒNG (repo gốc) không được chọn (16/12/2026).

Vì sao có (đo 16/12/2026): việc hệ DUY NHẤT Governor đo được là GS-02 (bản sao agent lệch nguồn) với lệnh
«python3 ../tools/dong_bo_agent_y_khoa.py» — công cụ ở REPO GỐC. Bộ chọn cũ vẫn CHỌN việc đó; SKILL tự thi công
(bước 4) từ chối mọi việc mà phần sửa nằm ngoài medical-ebm-automation ⇒ lượt kết thúc không thi công gì, và vì
«mỗi lượt tối đa một việc» nên mọi việc xếp sau nó bị «để lượt sau» MÃI. Vòng tự thi công kẹt dù tác vụ có chạy.

Test khoá:
  • việc có lệnh chạy công cụ repo gốc («../») ⇒ vào «ngoai_vong», KHÔNG được chọn, KHÔNG thành 👤;
  • việc ngoài vòng KHÔNG chiếm suất một-việc-mỗi-lượt: việc kế tiếp trong repo y khoa được chọn;
  • lệnh trong repo y khoa (kể cả «tools/../x») không bị coi là ngoài vòng;
  • vùng cấm thắng ngoài vòng (việc vừa ở repo gốc vừa chạm vùng cấm ⇒ 👤);
  • `.claude/hooks/` là vùng cấm (hook được bảo vệ, CLAUDE.md §0.5);
  • chỉ còn việc ngoài vòng ⇒ mã 0 (không còn việc vòng làm được), phiếu + vết mang danh sách «ngoai_vong»;
  • CLI in dòng «🤖 ngoài vòng (repo gốc)» để báo cáo lượt không mất việc đó.
Ngoại tuyến. Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import datetime as dt
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "tools") not in sys.path:
    sys.path.insert(0, str(ROOT / "tools"))

import governor_nghien_cuu as G  # noqa: E402

CH = {"lenh": "python3 tools/governor_nghien_cuu.py tu-thi-cong --ghi", "toi_da_moi_luot": 1,
      "dung_khi_ci_do_lien_tiep": 2, "thu_nghiem": {"tu": "2026-12-12", "den": "2027-01-09", "che_do": "pr_nhap"},
      "duyet": {"loi_bac_si": "Duyệt cả ba"}}
HC = {"nhip": {"tu_thi_cong": CH}}
NGAY = dt.date(2026, 12, 20)
LUC = dt.datetime(2026, 12, 20, 13, 30, tzinfo=dt.timezone.utc)
# Nguyên văn việc hệ đo sống 16/12/2026 (lop-he): GS-02, lệnh ở repo gốc.
GS02 = {"nguon": "giam_sat_agent", "mo_ta": "Giám sát agent: 1 mục cần sửa (GS-02) — bản sao lệch nguồn",
        "lenh": "python3 ../tools/dong_bo_agent_y_khoa.py"}


def _v(nguon, lenh="python3 tools/x.py", mo_ta="sửa"):
    return {"nguon": nguon, "mo_ta": mo_ta, "lenh": lenh}


def _lh(viec):
    return lambda *a, **k: {"viec_he": viec, "khong_do": [], "viec_nguoi": [], "tom_tat": {}, "ma_thoat": 1}


def test_viec_repo_goc_khong_duoc_chon_khong_thanh_nguoi():
    kq = G.chon_viec_tu_thi_cong([GS02, _v("a")], CH, {}, NGAY)
    assert kq["chon"]["nguon"] == "a"
    assert [x["nguon"] for x in kq["ngoai_vong"]] == ["giam_sat_agent"]
    assert kq["ngoai_vong"][0]["khoa"] == "giam_sat_agent|python3 ../tools/dong_bo_agent_y_khoa.py"
    assert "repo gốc" in kq["ngoai_vong"][0]["ly_do"]
    assert not kq["chuyen_nguoi"] and not kq["bo_qua"] and not kq["loi"]


def test_ngoai_vong_khong_chiem_suat_mot_viec():
    kq = G.chon_viec_tu_thi_cong([GS02, _v("a"), _v("b")], CH, {}, NGAY)
    assert kq["chon"]["nguon"] == "a"
    assert [x["nguon"] for x in kq["bo_qua"]] == ["b"]


@pytest.mark.parametrize("lenh", ["python3 ../tools/x.py", "../tools/x.sh", "bash -c \"../tools/x.sh\"",
                                  "python3 tools/y.py --goc=../", "(cd ../tools && ls)"])
def test_nhan_dien_lenh_repo_goc(lenh):
    assert G._ngoai_vong({"lenh": lenh}) is True


@pytest.mark.parametrize("lenh", ["python3 tools/x.py", "tools/../tools/x.py", "python3 -m pytest tests/",
                                  "", None])
def test_lenh_trong_repo_y_khoa_khong_ngoai_vong(lenh):
    assert G._ngoai_vong({"lenh": lenh}) is False


def test_vung_cam_thang_ngoai_vong():
    kq = G.chon_viec_tu_thi_cong([_v("a", lenh="python3 ../tools/x.py exports/C1a")], CH, {}, NGAY)
    assert kq["chon"] is None and not kq["ngoai_vong"]
    assert [x["nguon"] for x in kq["chuyen_nguoi"]] == ["a"]


def test_hook_duoc_bao_ve_la_vung_cam():
    kq = G.chon_viec_tu_thi_cong([_v("a", lenh="sửa .claude/hooks/session-start.sh"), _v("b")], CH, {}, NGAY)
    assert kq["chon"]["nguon"] == "b"
    assert [x["nguon"] for x in kq["chuyen_nguoi"]] == ["a"]
    assert ".claude/hooks/" in kq["chuyen_nguoi"][0]["ly_do"]


def test_chi_con_viec_ngoai_vong_ma_0_phieu_va_vet_mang_danh_sach(tmp_path, monkeypatch):
    monkeypatch.setattr(G, "lop_he_song", _lh([GS02]))
    kq = G.tu_thi_cong(hien_chuong=HC, thu_muc=tmp_path, bay_gio=LUC, ghi=True)
    assert kq["ma_thoat"] == 0 and kq["chon"] is None
    phieu = json.loads((tmp_path / "tu-thi-cong-gan-nhat.json").read_text(encoding="utf-8"))
    assert [x["nguon"] for x in phieu["ngoai_vong"]] == ["giam_sat_agent"]
    vet = json.loads((tmp_path / "tu-thi-cong-vet.jsonl").read_text(encoding="utf-8").splitlines()[-1])
    assert vet["ngoai_vong"] == ["giam_sat_agent|python3 ../tools/dong_bo_agent_y_khoa.py"]
    assert vet["chon"] is None


def test_cli_in_dong_ngoai_vong(monkeypatch, capsys):
    monkeypatch.setattr(G, "lop_he_song", _lh([GS02]))
    monkeypatch.setattr(G, "_doc_json", lambda p: HC if p == G.TEP_HIEN_CHUONG else None)
    assert G.main(["tu-thi-cong"]) == 0
    ra = capsys.readouterr().out
    assert "🟢 không còn việc 🤖 nào hệ tự thi công được" in ra
    assert "🤖 ngoài vòng (repo gốc): Giám sát agent" in ra and "`python3 ../tools/dong_bo_agent_y_khoa.py`" in ra
