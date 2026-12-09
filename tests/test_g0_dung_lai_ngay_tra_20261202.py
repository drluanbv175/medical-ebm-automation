"""Dựng lại A1 từ dữ liệu đã lưu phải ghi NGÀY TRA PubMed thật, không ghi ngày dựng lại (02/12/2026).

Lỗi có thật: BTM dựng lại A1 ngày 02/12/2026 (CAPA-20261202-01, đổi tên Hội đồng Y đức) in
«PHẦN 3 — BẰNG CHỨNG HIỆN CÓ (THẬT — từ PubMed — 2026-12-02)» cho lượt tra ngày 25/10/2026
(`G0_pubmed_raw.json → search_provenance.ngay_tra`). Người đọc tưởng bằng chứng được tra mới hôm đó.
Fixture tổng hợp, không dữ liệu người bệnh. Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "tools"))
sys.path.insert(0, str(REPO_ROOT / "tests"))

import run_g0_auto as G0  # noqa: E402
import test_g0_tong_hop_bien_ban_20261010 as KHUNG  # noqa: E402

STUDY = KHUNG.STUDY


def _dung_lai(tmp_path, monkeypatch, ngay_tra):
    d = KHUNG._de_tai(tmp_path)
    if ngay_tra is not None:
        raw_p = d / "G0_pubmed_raw.json"
        raw = json.loads(raw_p.read_text(encoding="utf-8"))
        raw["search_provenance"] = {"ngay_tra": ngay_tra}
        raw_p.write_text(json.dumps(raw), encoding="utf-8", newline="\n")
    monkeypatch.setattr(G0, "_REPO_ROOT", tmp_path.parent)
    monkeypatch.setattr(G0, "guardrail_check_g0", lambda *_a, **_k: {"passed": True, "errors": [], "warnings": []})
    monkeypatch.setattr(G0, "PubMedClient", None)  # gọi PubMed ⇒ TypeError ⇒ test đỏ
    G0.dung_lai_a1(STUDY, d, chi_van_ban=True)
    return (d / f"G0_A1_PICO_FINER_{STUDY}.md").read_text(encoding="utf-8")


def _dong(a1: str, dau: str) -> str:
    return next(x for x in a1.splitlines() if x.startswith(dau))


def test_dung_lai_ghi_ngay_tra_that_o_phan_3_va_khoang_nam(tmp_path, monkeypatch):
    a1 = _dung_lai(tmp_path, monkeypatch, "2019-10-25T17:26:14")
    p3 = _dong(a1, "## PHẦN 3 — BẰNG CHỨNG HIỆN CÓ")
    assert p3.endswith("— 2019-10-25)"), p3
    assert "gần đây 2014-2019" in a1, "khoảng năm §3.5 phải theo năm của lượt tra"
    tao = _dong(a1, "> Tạo tự động:")
    assert "Dựng lại văn bản từ lượt tra PubMed thật ngày 2019-10-25 (không tra lại)" in tao, tao


def test_khong_co_ngay_tra_thi_giu_ngay_chay(tmp_path, monkeypatch):
    a1 = _dung_lai(tmp_path, monkeypatch, None)
    hom_nay = G0.datetime.now().strftime("%Y-%m-%d")
    assert _dong(a1, "## PHẦN 3 — BẰNG CHỨNG HIỆN CÓ").endswith(f"— {hom_nay})")
    assert _dong(a1, "> Tạo tự động:").endswith("| Truy vấn PubMed thật")


def test_ngay_tra_sai_dang_khong_duoc_in(tmp_path, monkeypatch):
    a1 = _dung_lai(tmp_path, monkeypatch, "chưa rõ")
    assert "chưa rõ" not in _dong(a1, "## PHẦN 3 — BẰNG CHỨNG HIỆN CÓ")
    assert _dong(a1, "> Tạo tự động:").endswith("| Truy vấn PubMed thật")


def test_luot_chay_day_du_khong_truyen_ngay_tra_van_nhu_cu(monkeypatch):
    """Lượt tra đầy đủ: ngày PHẦN 3 = ngày chạy (tra ngay lúc đó) — hành vi cũ giữ nguyên.

    10/12/2026: lượt tra đầy đủ gắn nhãn theo cấu hình lúc chạy; conftest ép USE_MOCK_SOURCES=true nên fixture phải đặt
    cấu hình PubMed THẬT thì mới đúng ca «lượt tra thật» mà test này kiểm
    (ca giả lập: test_g0_nhan_nguon_dung_lai_20261210).
    """
    from app.config import settings  # noqa: PLC0415
    monkeypatch.setattr(settings, "use_mock_sources", False)
    monkeypatch.setattr(settings, "ncbi_email", "tester@example.org")
    res = KHUNG._results()
    gaps = G0.analyze_evidence_gaps(res, "x", meta=KHUNG.META_GHIM, base_query="q")
    a1 = G0.generate_a1_artifact("x", STUDY, {"base": "q"}, res, gaps, "2026-12-02 10:00", meta=KHUNG.META_GHIM)
    assert _dong(a1, "## PHẦN 3 — BẰNG CHỨNG HIỆN CÓ").endswith("— 2026-12-02)")
    assert _dong(a1, "> Tạo tự động:") == "> Tạo tự động: 2026-12-02 10:00 | Truy vấn PubMed thật"
