"""Câu tìm G0 do MÁY dịch từ chủ đề tiếng Việt (28/12/2026) — báo cáo kiểm tháng 12, việc K4.

Đo trên tám chủ đề của canary: «thuốc ức chế bơm proton kéo dài và nguy cơ gãy xương…» rút còn đúng «treatment» mà G0
vẫn tra và dựng nền chứng cứ từ đó. Không mạng. Cần bác sĩ kiểm chứng."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import gate_contract as GC  # noqa: E402
import run_g0_auto as R0  # noqa: E402

PPI = "Sử dụng thuốc ức chế bơm proton kéo dài và nguy cơ gãy xương ở người từ 60 tuổi điều trị ngoại trú"


class _DaTra(Exception):
    """G0 đã đi tới bước gọi PubMed."""


def _chay_g0(monkeypatch, goc: Path, topic: str, *them: str):
    da_tra = []

    def _tra(queries, _toi_da):
        da_tra.append(queries["base"])
        raise _DaTra

    monkeypatch.setattr(R0, "run_pubmed_searches", _tra)
    monkeypatch.setattr(R0, "_REPO_ROOT", goc)
    monkeypatch.setattr(sys, "argv", ["run_g0_auto.py", "--study", "ZZTEST-CAU-TIM", "--topic", topic,
                                      "--repo-root", str(goc), *them])
    try:
        return R0.main(), da_tra
    except _DaTra:
        return None, da_tra


@pytest.mark.parametrize("topic, chu_chung", [(PPI, "treatment"), ("Ghi nhận ban đầu về một vấn đề mới", "")])
def test_chu_de_khong_dich_duoc_thi_khong_co_cau_tim(topic, chu_chung):
    q = R0.build_pubmed_query(topic)
    assert q == {"base": topic, "nguon": R0.NGUON_CHUA_DICH, "chu_chung": chu_chung}


def test_con_mot_chu_noi_chu_de_thi_van_co_cau_tim():
    q = R0.build_pubmed_query("Điều trị tăng huyết áp ngoại trú")
    assert q["nguon"] == "tu_dien" and "hypertension" in q["base"] and q["rct"].startswith(q["base"])


@pytest.mark.parametrize("topic, co, khong", [
    ("Suy tim ở người cao tuổi", "heart failure", "Suy"),
    ("Hen phế quản và tăng huyết áp", "hypertension", "Hen"),
    ("Helicobacter pylori ở người tăng huyết áp", "Helicobacter", None),
    ("Giá trị của FIB-4 ở người đái tháo đường", "FIB-4", None)])
def test_chu_dau_cau_tieng_viet_khong_lot_vao_cau_tim(topic, co, khong):
    base = R0.build_pubmed_query(topic)["base"].split(" AND ")[0]
    assert co in base and (khong is None or khong not in base.split()), base


def test_g0_dung_truoc_khi_tra_va_noi_ro_chua_tra(monkeypatch, tmp_path):
    ma, da_tra = _chay_g0(monkeypatch, tmp_path, PPI)
    assert ma == GC.EXIT_BLOCKED and da_tra == []
    out = tmp_path / "exports" / "ZZTEST-CAU-TIM"
    cp = json.loads((out / "G0_checkpoint.json").read_text(encoding="utf-8"))
    assert GC.is_blocked(cp) and cp["needs_input"]["reason_code"] == GC.REASON_MISSING_PUBMED
    assert "CHƯA TRA PubMed" in cp["needs_input"]["human_message"] and "treatment" in cp["needs_input"]["human_message"]
    assert cp["topic"] == PPI and cp["base_query"] == "" and not cp["guardrail"]["passed"]
    assert not list(out.glob("G0_A1*")), "chưa tra thì không có A1 để viết «không thấy RCT»"


@pytest.mark.parametrize("meta", [{"query_en": "ppi[tiab]"}, {"gate_params": {"G0": {"query_en": "ppi[tiab]"}}}])
def test_chay_thang_g0_dung_cau_tim_da_khai_trong_study_meta(monkeypatch, tmp_path, meta):
    out = tmp_path / "exports" / "ZZTEST-CAU-TIM"
    out.mkdir(parents=True)
    (out / "study_meta.json").write_text(json.dumps(meta), encoding="utf-8", newline="\n")
    assert _chay_g0(monkeypatch, tmp_path, PPI)[1] == ["ppi[tiab]"]
    assert _chay_g0(monkeypatch, tmp_path, PPI, "--query-en", "khac[tiab]")[1] == ["khac[tiab]"], "gõ tay vẫn thắng"
