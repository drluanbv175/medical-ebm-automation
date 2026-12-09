"""Dựng lại A1 phải gắn nhãn §3 theo NGUỒN GỐC lượt tra đã lưu, không theo cấu hình lúc dựng lại (10/12/2026).

Lỗi có thật 10/12/2026 (CAPA-20261209-01, khắc phục #1): dựng lại A1 của C1a và BTM trong một shell đặt
USE_MOCK_SOURCES=true đã đổi «PHẦN 3 — BẰNG CHỨNG HIỆN CÓ (THẬT — từ PubMed — 2026-10-14)» thành
«(⚠ DỮ LIỆU GIẢ LẬP — KHÔNG DÙNG …)» cho lượt tra PubMed THẬT — guardrail vẫn PASS, suýt lọt vào commit.
Chiều ngược lại là xanh giả: raw của một lượt giả lập dựng lại ở máy có PubMed thật sẽ in «THẬT — PMID được xác minh».
Nguồn sự thật: `G0_pubmed_raw.json → search_provenance.nguon_gia_lap` (None = thật) do lượt tra ghi; tệp raw cũ chưa có
khoá thì suy từ dữ liệu (mọi PMID ∈ kho minh hoạ ⇒ giả lập; không PMID nào ⇒ không xác định ⇒ không bao giờ «THẬT»).
Fixture tổng hợp, không dữ liệu người bệnh. Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import ast
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "tools"))
sys.path.insert(0, str(REPO_ROOT / "tests"))

import run_g0_auto as G0  # noqa: E402
import test_g0_tong_hop_bien_ban_20261010 as KHUNG  # noqa: E402

from app.config import settings  # noqa: E402
from app.sources._fixtures import MOCK_EVIDENCE  # noqa: E402

STUDY = KHUNG.STUDY
THAT = "THẬT — từ PubMed"
GIA = "DỮ LIỆU GIẢ LẬP"


def _cau_hinh(monkeypatch, gia_lap: bool) -> None:
    """Đặt cấu hình của LƯỢT DỰNG LẠI (không phải của lượt tra)."""
    monkeypatch.setattr(settings, "use_mock_sources", gia_lap)
    monkeypatch.setattr(settings, "ncbi_email", "tester@example.org")


def _dung_lai(tmp_path, monkeypatch, provenance: dict | None) -> str:
    d = KHUNG._de_tai(tmp_path)
    if provenance is not None:
        raw_p = d / "G0_pubmed_raw.json"
        raw = json.loads(raw_p.read_text(encoding="utf-8"))
        raw["search_provenance"] = provenance
        raw_p.write_text(json.dumps(raw), encoding="utf-8", newline="\n")
    monkeypatch.setattr(G0, "_REPO_ROOT", tmp_path.parent)
    monkeypatch.setattr(G0, "guardrail_check_g0", lambda *_a, **_k: {"passed": True, "errors": [], "warnings": []})
    monkeypatch.setattr(G0, "PubMedClient", None)  # gọi PubMed ⇒ TypeError ⇒ test đỏ
    assert G0.dung_lai_a1(STUDY, d, chi_van_ban=True) == G0.GC.EXIT_OK
    return (d / f"G0_A1_PICO_FINER_{STUDY}.md").read_text(encoding="utf-8")


def _dong(a1: str, dau: str) -> str:
    return next(x for x in a1.splitlines() if x.startswith(dau))


def test_luot_tra_that_dung_lai_trong_shell_gia_lap_van_ghi_that(tmp_path, monkeypatch):
    """Đúng ca 10/12: lượt tra thật (nguon_gia_lap=None), shell dựng lại đặt USE_MOCK_SOURCES=true."""
    _cau_hinh(monkeypatch, gia_lap=True)
    a1 = _dung_lai(tmp_path, monkeypatch, {"ngay_tra": "2026-10-14T18:22:29", "nguon_gia_lap": None})
    p3 = _dong(a1, "## PHẦN 3 — BẰNG CHỨNG HIỆN CÓ")
    assert THAT in p3 and GIA not in p3, p3
    assert "Dựng lại văn bản từ lượt tra PubMed thật ngày 2026-10-14" in _dong(a1, "> Tạo tự động:")
    assert "USE_MOCK_SOURCES=true" not in a1, "không được in cảnh báo giả lập cho lượt tra thật"


def test_luot_tra_gia_lap_dung_lai_o_may_that_khong_bao_gio_ghi_that(tmp_path, monkeypatch):
    """Chiều xanh giả: raw từ lượt giả lập, máy dựng lại có PubMed thật ⇒ vẫn GIẢ LẬP."""
    _cau_hinh(monkeypatch, gia_lap=False)
    a1 = _dung_lai(tmp_path, monkeypatch, {"ngay_tra": "2026-10-14T18:22:29", "nguon_gia_lap": "USE_MOCK_SOURCES=true"})
    p3 = _dong(a1, "## PHẦN 3 — BẰNG CHỨNG HIỆN CÓ")
    assert GIA in p3 and THAT not in p3, p3
    tao = _dong(a1, "> Tạo tự động:")
    assert "PubMed ⚠ GIẢ LẬP" in tao and "PubMed thật" not in tao, tao
    assert "PMID được xác minh TỒN TẠI" not in a1


def test_raw_cu_khong_co_khoa_suy_tu_du_lieu(tmp_path, monkeypatch):
    """Tệp raw cũ (C1a/BTM trước 10/12) không có khoá: PMID thật ⇒ THẬT dù shell dựng lại đặt giả lập."""
    _cau_hinh(monkeypatch, gia_lap=True)
    a1 = _dung_lai(tmp_path, monkeypatch, {"ngay_tra": "2026-10-25T17:26:14"})
    assert THAT in _dong(a1, "## PHẦN 3 — BẰNG CHỨNG HIỆN CÓ")


def test_nguon_gia_lap_da_luu_moi_nhanh():
    kho = [str(i["pmid"]) for i in MOCK_EVIDENCE if i.get("pmid")]
    assert kho, "kho minh hoạ phải có PMID để suy nguồn tệp raw cũ"
    f = G0._nguon_gia_lap_da_luu
    assert f({"search_provenance": {"nguon_gia_lap": None}}) is None
    assert f({"search_provenance": {"nguon_gia_lap": "thiếu NCBI_EMAIL"}}) == "thiếu NCBI_EMAIL"
    assert f({"search_provenance": {"nguon_gia_lap": "  "}}) is not None, "giá trị rỗng/hỏng không được coi là thật"
    assert f({"search_provenance": {"nguon_gia_lap": 0}}) is not None
    # tệp raw cũ: suy từ dữ liệu
    assert f({"observational": [{"pmid": "34445940"}, {"pmid": kho[0]}]}) is None, "lẫn PMID thật ⇒ thật"
    assert f({"rct": [{"pmid": p} for p in kho[:3]]}) is not None, "mọi PMID ∈ kho minh hoạ ⇒ giả lập"
    assert f({"khong_loc": [{"pmid": kho[0]}]}) is not None, "nhánh không lọc cũng được xét"
    assert f({"khong_loc": [{"pmid": "34445940"}], "rct": [{"pmid": kho[0]}]}) is None, "PMID thật ở BẤT KỲ nhánh nào"
    assert f({"sr_ma": [], "search_provenance": {"ngay_tra": "2026-10-14"}}) is not None, "không PMID ⇒ không xác định"
    assert f({}) is not None


def test_canh_bao_theo_ly_do_truyen_vao_khong_theo_cau_hinh(monkeypatch):
    _cau_hinh(monkeypatch, gia_lap=True)
    assert G0._evidence_source_label(None) == THAT
    assert "kết quả THẬT từ PubMed" in G0._evidence_source_warning(None)
    _cau_hinh(monkeypatch, gia_lap=False)
    assert GIA in G0._evidence_source_label("mọi PMID trùng kho dữ liệu minh hoạ")
    w = G0._evidence_source_warning("mọi PMID trùng kho dữ liệu minh hoạ")
    assert "KHÔNG phải PubMed thật" in w and "THẬT từ PubMed" not in w
    # không truyền ⇒ hành vi cũ: theo cấu hình lúc chạy (lượt tra đầy đủ)
    assert G0._evidence_source_label() == THAT
    _cau_hinh(monkeypatch, gia_lap=True)
    assert GIA in G0._evidence_source_label()


def test_luot_tra_day_du_ghi_nguon_goc_vao_raw():
    """Lượt tra đầy đủ PHẢI ghi `search_provenance.nguon_gia_lap = _ly_do_gia_lap()` — khớp DÒNG THI HÀNH (AST)."""
    cay = ast.parse((REPO_ROOT / "tools" / "run_g0_auto.py").read_text(encoding="utf-8"))
    thay = []
    for nut in ast.walk(cay):
        if not isinstance(nut, ast.Dict):
            continue
        for k, v in zip(nut.keys, nut.values):
            if isinstance(k, ast.Constant) and k.value == "search_provenance" and isinstance(v, ast.Dict):
                for kk, vv in zip(v.keys, v.values):
                    if (isinstance(kk, ast.Constant) and kk.value == "nguon_gia_lap" and isinstance(vv, ast.Call)
                            and isinstance(vv.func, ast.Name) and vv.func.id == "_ly_do_gia_lap"):
                        thay.append(nut.lineno)
    assert len(thay) == 1, f"raw G0 phải ghi nguon_gia_lap từ _ly_do_gia_lap() đúng một chỗ, thấy {thay}"


def test_luot_tra_day_du_chay_gia_lap_khong_ghi_truy_van_that(monkeypatch):
    """Lượt tra đầy đủ chạy giả lập: dòng «Tạo tự động» cũng không được nói «Truy vấn PubMed thật»."""
    _cau_hinh(monkeypatch, gia_lap=True)
    res = KHUNG._results()
    gaps = G0.analyze_evidence_gaps(res, "x", meta=KHUNG.META_GHIM, base_query="q")
    a1 = G0.generate_a1_artifact("x", STUDY, {"base": "q"}, res, gaps, "2026-12-10 10:00", meta=KHUNG.META_GHIM)
    assert _dong(a1, "> Tạo tự động:") == "> Tạo tự động: 2026-12-10 10:00 | Truy vấn PubMed ⚠ GIẢ LẬP"
    assert GIA in _dong(a1, "## PHẦN 3 — BẰNG CHỨNG HIỆN CÓ")
