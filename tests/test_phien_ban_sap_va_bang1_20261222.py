# -*- coding: utf-8 -*-
"""Số phiên bản SAP ở chứng chỉ khoá (L6) và biến của Bảng 1 (B1) — hai lỗi đo được trên hồ sơ C1a 22/12/2026.

L6: SAP lên 1.6 ở tiêu đề, bảng thông tin, lịch sử mà chứng chỉ — văn bản người ký đặt bút — còn in 1.4; không phép
kiểm nào so chứng chỉ. B1: SAP §11 đòi «Ngày trong tuần» ở Bảng 1, bộ phân tích bỏ lặng lẽ vì tên biến bắt đầu bằng
«ngay». Mỗi test khoá MỘT hành vi. Dữ liệu tổng hợp, không mạng.
"""
from __future__ import annotations

import contextlib
import hashlib
import io
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
for _p in (ROOT / "tools", ROOT / "tests"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import hop_dong_sap as HD  # noqa: E402
import nhat_quan_xuyen_cong as NQ  # noqa: E402
import run_g4_auto as R4  # noqa: E402
import run_stats_analysis as RSA  # noqa: E402
from test_g4_quality_gate import _evaluate, _filled_comparative_sap, _row  # noqa: E402
from test_thiet_ke_20261115 import STUDY as DE_TAI_NQ  # noqa: E402
from test_thiet_ke_20261115 import _de_tai, _sap, _truc  # noqa: E402

CHUNG_CHI = ("## PHẦN 5, SAP LOCK CERTIFICATE\n\n```\n╔═══╗\n║ SAP LOCK CERTIFICATE, PHIÊN BẢN {} ║\n"
             "║ KQ chính : hài lòng chung ║\n╚═══╝\n```\n")


def _van_ban(tieu_de="1.6", bang="1.6 (gộp các sửa nháp 1.5)", lich_su=("1.0", "1.4", "1.6"), chung_chi="1.6") -> str:
    ls = "\n".join(f"| {v} | 2026-11-0{i + 1} | máy | đổi |" for i, v in enumerate(lich_su))
    return (f"# SAP\n**Mã:** X | **Phiên bản SAP:** {tieu_de} | **Ngày sinh:** 2026-07-31\n\n## PHẦN 1\n"
            f"| Phiên bản | {bang} |\n\n## PHẦN 2\n| Phiên bản | Ngày | Người soạn | Thay đổi |\n|---|---|---|---|\n"
            f"{ls}\n\n" + CHUNG_CHI.format(chung_chi))


# ───────────────────────── L6 — số phiên bản ─────────────────────────
def test_bon_cho_trung_nhau_thi_khong_lech():
    assert HD.lech_phien_ban(_van_ban()) == []


@pytest.mark.parametrize("tham_so,cho,so", [
    ({"chung_chi": "1.4"}, "chứng chỉ khoá (PHẦN 5)", "1.4"),
    ({"bang": "1.5"}, "bảng thông tin (PHẦN 1)", "1.5"),
    ({"lich_su": ("1.0", "1.6", "1.7")}, "dòng cuối bảng lịch sử (PHẦN 2)", "1.7")])
def test_moi_cho_lech_deu_bi_neu_ten(tham_so, cho, so):
    lech = HD.lech_phien_ban(_van_ban(**tham_so))
    assert lech == [f"{cho} ghi phiên bản {so}, tiêu đề SAP ghi 1.6"]


def test_cong_g4_khong_cho_ky_chung_chi_sai_phien_ban():
    goc = _filled_comparative_sap()
    tieu_de = HD.dong_dau(HD.PHIEN_BAN_TIEU_DE, goc[:4000])
    cc = HD.PHIEN_BAN_CHUNG_CHI.search(goc)
    assert tieu_de and cc and cc.group(2) == tieu_de
    sai = goc[:cc.start(2)] + "0.9" + goc[cc.end(2):]
    # hop_dong_loi=[]: hợp đồng khớp — cô lập đúng luật phiên bản (bộ dựng của test tự lập lại hợp đồng, mà lập hợp
    # đồng nay cũng sửa chứng chỉ theo tiêu đề)
    r = _row(_evaluate(artifact_text=sai, hop_dong_loi=[], ledger_signed=False, ledger_reason="x"), "G4-AUTO-13")
    assert r["status"] == "REVIEW"
    assert f"chứng chỉ khoá (PHẦN 5) ghi phiên bản 0.9, tiêu đề SAP ghi {tieu_de}" in r["evidence"]
    assert "số phiên bản trùng tiêu đề SAP" in _row(_evaluate(), "G4-AUTO-13")["evidence"]


def test_lap_hop_dong_lay_phien_ban_chung_chi_theo_tieu_de():
    moi, hd = HD.gan_vao_sap(_van_ban(chung_chi="1.4"), "X", None)
    assert moi is not None and "PHIÊN BẢN 1.6 ║" in moi and "PHIÊN BẢN 1.4" not in moi
    assert HD.lech_phien_ban(moi) == [] and HD.bam_sap(moi) == hd["sha256_sap_noi_dung"]


def test_sap_sinh_tu_dong_mot_nguon_phien_ban():
    src = (ROOT / "tools" / "run_g4_auto.py").read_text(encoding="utf-8")
    assert R4.PHIEN_BAN_SAP_DAU == "1.0"
    for dong in ("**Phiên bản SAP:** {PHIEN_BAN_SAP_DAU}", "| Phiên bản | {PHIEN_BAN_SAP_DAU} |",
                 "| {PHIEN_BAN_SAP_DAU} | {run_date} |", "PHIÊN BẢN {PHIEN_BAN_SAP_DAU} "):
        assert src.count(dong) == 1, dong


def test_truc_nhat_quan_neu_chung_chi_va_ban_nop_lech_phien_ban(tmp_path):
    sap = _sap().replace("## PHẦN 4\n", "## PHẦN 4\n" + CHUNG_CHI.format("1.1"))
    d = _de_tai(tmp_path, sap=sap)
    kh = d / f"KE_HOACH_PHAN_TICH_THONG_KE_{DE_TAI_NQ}.md"
    kh.write_text("# KẾ HOẠCH\n| Phiên bản | 1.1, ngày 19/12/2026 |\n", encoding="utf-8", newline="\n")
    assert _truc(d, "mo_ta_thiet_ke")["muc"] == NQ.MUC_KHOP
    kh.write_text("# KẾ HOẠCH\n| Phiên bản | 1.0, ngày 19/12/2026 |\n", encoding="utf-8", newline="\n")
    k = _truc(d, "mo_ta_thiet_ke")
    assert k["muc"] == NQ.MUC_LECH_MEM and "nộp Hội đồng ghi phiên bản 1.0, tiêu đề SAP ghi 1.1" in k["ghi_chu"]
    kh.unlink()
    p = d / f"G4_A5_SAP_FINAL_{DE_TAI_NQ}.md"
    p.write_text(sap.replace("CERTIFICATE, PHIÊN BẢN 1.1", "CERTIFICATE, PHIÊN BẢN 1.0"), encoding="utf-8",
                 newline="\n")
    k = _truc(d, "mo_ta_thiet_ke")
    assert k["muc"] == NQ.MUC_LECH_MEM and "chứng chỉ khoá (PHẦN 5) ghi phiên bản 1.0" in k["ghi_chu"]
    # đường chạy thật: đề tài đã lập hợp đồng SAP ⇒ trục nhận nội dung hợp đồng (dict), không phải chữ SAP
    noi_dung = HD.rut_noi_dung(p.read_text(encoding="utf-8"))
    k = NQ._truc_mo_ta_thiet_ke(d, DE_TAI_NQ, json.loads((d / "study_meta.json").read_text(encoding="utf-8")),
                                {"noi_dung": noi_dung})
    assert k["muc"] == NQ.MUC_LECH_MEM and "chứng chỉ khoá (PHẦN 5) ghi phiên bản 1.0" in k["ghi_chu"]


# ───────────────────────── B1 — biến của Bảng 1 ─────────────────────────
def test_thu_trong_tuan_la_bien_mo_ta_con_ngay_thang_thi_khong():
    n = 60
    df = pd.DataFrame({
        "ngay_trong_tuan": [1 + i % 7 for i in range(n)], "ngay_kham": [f"2026-10-{1 + i % 28:02d}" for i in range(n)],
        "ngay_so_serial": [46000 + i for i in range(n)], "ngay_le": [0.5 * (i % 4) for i in range(n)],
        "tuoi": [30 + i for i in range(n)]})
    assert RSA.bien_bang1_mo_ta(df, list(df.columns)) == ["ngay_trong_tuan", "tuoi"]


def _chay(tmp_path: Path, monkeypatch, *them) -> tuple[dict, str, str]:
    """run_stats_analysis.main thật, phơi nhiễm liên tục + kết cục thứ bậc (khung C1a), cổng trước giả đã khoá."""
    pytest.importorskip("statsmodels")
    monkeypatch.setattr(RSA, "BASE", tmp_path)
    monkeypatch.setattr(RSA, "_load_checkpoint", lambda study, gate: {"g2_status": "LOCKED", "g5_status": "LOCKED"})
    monkeypatch.setattr(RSA, "_ledger_approved", lambda *a, **k: True)
    monkeypatch.setattr(RSA, "_g4_khoa_song", lambda study: (True, "giả lập: G4 khoá sống"))
    monkeypatch.setattr(RSA.GC, "g2_quality_contract_satisfied", lambda *a, **k: True)
    monkeypatch.setattr(RSA.GC, "resolve_design_code", lambda *a, **k: ("cross_sectional", None))
    monkeypatch.setattr(RSA.G5Q, "evaluate_study", lambda *a, **k: {"status": RSA.G5Q.STATUS_LOCKED})
    d = tmp_path / "exports" / "RS"
    (d / "05_clean_locked").mkdir(parents=True)
    rng = np.random.default_rng(11)
    n = 300
    cho = rng.gamma(3, 15, n).round(1)
    g1 = np.clip(np.round(4 - cho / 60 + rng.normal(0, 0.8, n)), 1, 5).astype(int)
    k = d / "05_clean_locked" / "k.csv"
    pd.DataFrame({"record_id": [f"R{i:03d}" for i in range(n)], "cho": cho, "g1": g1,
                  "tuoi": rng.integers(20, 80, n), "ngay_trong_tuan": rng.integers(1, 7, n),
                  "dung_bacsi": rng.choice([1, 2, 7], n)}).to_csv(k, index=False)
    man = {"locked_dataset_path": "05_clean_locked/k.csv", "sha256": hashlib.sha256(k.read_bytes()).hexdigest(),
           "status": "LOCKED_FOR_ANALYSIS", "analysis_allowed": True}
    monkeypatch.setattr(RSA, "_require_locked_analysis_dataset", lambda study, _d: man)
    monkeypatch.setattr(sys, "argv", [
        "run_stats_analysis.py", "--data", str(k), "--study", "RS", "--gate", "G6", "--outcome", "g1", "--group", "cho",
        "--don-vi-phoi-nhiem", "1", "--covariates", "tuoi", "--outcome-type", "ordinal", *them])
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        RSA.main()
    tom = json.loads((d / "G6_analysis_summary.json").read_text(encoding="utf-8"))
    return tom, (d / "G6_table1_descriptive.txt").read_text(encoding="utf-8"), buf.getvalue()


def test_bang1_dung_danh_sach_sap_khai_va_neu_ten_bien_khong_vao(tmp_path, monkeypatch):
    tom, bang, ra = _chay(tmp_path, monkeypatch, "--vars", "tuoi,ngay_trong_tuan,dung_bacsi,cho,cot_khong_co")
    assert [r["variable"] for r in tom["table1"]["rows"]] == ["tuoi", "ngay_trong_tuan", "dung_bacsi", "cho"]
    assert tom["table1"]["bien_khai_khong_vao_bang"] == ["cot_khong_co"]
    assert "KHÔNG vào bảng" in bang and "cot_khong_co" in bang and "cot_khong_co" in ra


def test_bang1_khong_khai_thi_khong_canh_bao(tmp_path, monkeypatch):
    tom, bang, _ = _chay(tmp_path, monkeypatch)
    assert [r["variable"] for r in tom["table1"]["rows"]] == ["cho", "tuoi"]
    assert "bien_khai_khong_vao_bang" not in tom["table1"] and "KHÔNG vào bảng" not in bang
