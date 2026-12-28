"""G0-AUTO-08: chữ mượn của quần thể hay can thiệp không tính là phủ kết cục (28/12/2026).

Đo trên 55 đề tài diễn tập với câu tìm do MÁY dịch: đúng một đề tài lọt cổng dù câu tìm không hỏi kết cục (định tính,
«trải nghiệm và rào cản khi bắt đầu tiêm insulin»: 7,6% bài tìm được nhắc rào cản hay trải nghiệm). Bốn tổng quan SGLT2
có câu máy dịch đúng chủ đề phải tiếp tục qua. Không mạng. Cần bác sĩ kiểm chứng."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import g0_quality_gate as G0Q  # noqa: E402
import gia_lap_dinh_ky as GL  # noqa: E402
import run_g0_auto as R0  # noqa: E402

#: Câu máy dịch của hai chủ đề này không tới được cổng: G0 dừng trước khi tra.
DUNG_TRUOC = {"benh_chung", "thuan_tap_phoi_nhiem"}


def _cham(g0: dict, q: str, query_en: str = "") -> dict:
    meta = {"gate_params": {"G0": {**g0, "pico_confirmed": True}}, **({"query_en": query_en} if query_en else {})}
    return G0Q._tieu_chi_phu_pico({"base_query": q}, meta, {"query": q}, {})


@pytest.mark.parametrize("ma", sorted(GL.KICH_BAN))
def test_tam_kich_ban_giu_dung_cau_lac_de(ma):
    kb = GL.KICH_BAN[ma]
    g0, nguoi = kb["pi"]["G0"], kb["query_en"]
    q = R0.build_pubmed_query(kb["topic"], None, meta={"gate_params": {"G0": g0}})
    assert (q["nguon"] == R0.NGUON_CHUA_DICH) == (ma in DUNG_TRUOC)
    mong = "PASS" if q["base"] == kb.get("cau_may_dich_dung") else "REVIEW"
    assert _cham(g0, q["base"])["status"] == mong, q["base"]
    c = _cham(g0, nguoi, nguoi)
    assert c["status"] == "PASS", c["evidence"]


def test_chi_giu_khi_ket_cuc_khong_con_chu_cua_rieng_no():
    g0 = {"population": "Người bệnh tăng huyết áp", "intervention": "Không can thiệp — mô tả mức hài lòng",
          "primary_outcome": "Mức hài lòng của người bệnh tăng huyết áp"}
    assert _cham(g0, "hypertension patient satisfaction")["status"] == "PASS"
    assert "O (" in _cham(g0, "hypertension")["evidence"]
    g0["primary_outcome"] = "Diễn biến của người bệnh tăng huyết áp"
    c = _cham(g0, "hypertension")
    assert c["status"] == "REVIEW" and "không đối chiếu được O" in c["evidence"]
    assert _cham(g0, "hypertension", "hypertension")["status"] == "PASS", "câu người viết: người viết chịu trách nhiệm"
    assert "O (hypertension)" in _cham(g0, "stroke", "stroke")["evidence"], "câu người viết vẫn chấm như trước"


@pytest.mark.parametrize("quan_the, ket", [
    ("Người đái tháo đường không có suy tim lúc đầu", "PASS"), ("Người đái tháo đường chưa mắc suy tim", "PASS"),
    ("Người đái tháo đường có suy tim", "REVIEW"), ("Người không có triệu chứng, đã biết suy tim", "REVIEW")])
def test_benh_bi_loai_tru_khong_phai_chu_cua_quan_the(quan_the, ket):
    g0 = {"population": quan_the, "intervention": "Không áp dụng", "primary_outcome": "Nhập viện vì suy tim"}
    assert _cham(g0, "heart failure diabetes mellitus")["status"] == ket
