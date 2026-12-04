# -*- coding: utf-8 -*-
"""Mốc sinh checkpoint G3 = lúc BẮT ĐẦU đọc thượng nguồn (05/12/2026, CI kịch bản trọn vòng ITS — PR #510).

CI đỏ: «⛔ cohort_its G10 = BLOCKED ['G10-AUTO-03', 'G10-HUMAN-05']» — bộ giả lập chạy lại G3 sau khi G2 ký (độ tươi
chuỗi). G3 của chuỗi thời gian ngắt quãng mô phỏng REML-AR(1) cho N chính + 9 ô bảng độ nhạy (đo trên Mac: 86 s riêng
bảng độ nhạy, ô lực 90 % × hiệu ứng 0,8 tới 186 điểm sau mất 37 s; máy CI chậm ≈ 2,2 lần) rồi mới ghi checkpoint ⇒ G3
«mới hơn» G2 quá dung sai cùng đợt 120 s ⇒ G2 — phụ thuộc HAI CHIỀU G2↔G3 (nhúng N của G3) — bị báo cũ dù G3 đọc G2
SAU khi G2 ký ⇒ G10-AUTO-03 chặn. Nhớ đệm mô phỏng không cứu được (59/67 lượt là duy nhất). Vá tại ngữ nghĩa mốc sinh:
mtime = lúc bộ sinh bắt đầu đọc thượng nguồn (bảo thủ — thượng nguồn đổi trong lúc G3 chạy vẫn bị bắt).
"""
from __future__ import annotations

import contextlib
import io
import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for _p in (ROOT / "tools", ROOT / "tests"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import cong_song as CS  # noqa: E402
import pipeline_freshness as PF  # noqa: E402
import run_g3_auto as R  # noqa: E402
from _chuoi_da_chot import dung_g0_g1_da_chot  # noqa: E402


def _ghi(d: Path, gate: str, mtime: float) -> None:
    p = d / f"{gate}_checkpoint.json"
    p.write_text(json.dumps({"gate": gate}), encoding="utf-8", newline="\n")
    os.utime(p, (mtime, mtime))


def _cu(d: Path) -> dict:
    return {r["gate"]: sorted(r["offending_upstream"]) for r in PF.find_stale_gates(d, dung_git=False)}


def test_moc_doc_dat_mtime_dung_luc_doc_va_khong_bao_gio_o_tuong_lai(tmp_path):
    p = tmp_path / "G3_checkpoint.json"
    moc = time.time() - 300
    PF.ghi_checkpoint_moc_doc_dau_vao(p, '{"n": 40}', moc)
    assert p.read_text(encoding="utf-8") == '{"n": 40}'
    assert abs(p.stat().st_mtime - moc) < 1e-3, (p.stat().st_mtime, moc)
    # đồng hồ lệch: mốc đọc ở tương lai ⇒ giữ mtime lúc ghi, không đặt mốc sinh muộn hơn lúc ghi thật
    PF.ghi_checkpoint_moc_doc_dau_vao(p, '{"n": 41}', time.time() + 3600)
    assert p.read_text(encoding="utf-8") == '{"n": 41}' and p.stat().st_mtime <= time.time() + 0.01


def test_g3_chay_lau_sau_khi_g2_ky_khong_lam_g2_cu(tmp_path):
    """Đúng dòng thời gian CI: G2 ký lúc T−300, G3 bắt đầu đọc lúc T−290, mô phỏng xong và ghi lúc T."""
    T = time.time()
    for g in ("G0", "G1"):
        _ghi(tmp_path, g, T - 1000)
    _ghi(tmp_path, "G2", T - 300)
    PF.ghi_checkpoint_moc_doc_dau_vao(tmp_path / "G3_checkpoint.json", json.dumps({"gate": "G3"}), T - 290)
    assert _cu(tmp_path) == {}, _cu(tmp_path)
    # đối chứng — mốc cuối lượt (ghi thường) tái hiện đúng lỗi CI: G2 «cũ» vì G3
    (tmp_path / "G3_checkpoint.json").write_text(json.dumps({"gate": "G3"}), encoding="utf-8", newline="\n")
    assert _cu(tmp_path) == {"G2": ["G3"]}, _cu(tmp_path)


def test_thuong_nguon_doi_trong_luc_g3_chay_van_bi_bat(tmp_path):
    """G3 bắt đầu đọc lúc T−290; G2 sửa lại lúc T−100 (G3 đang mô phỏng) ⇒ G3 có thể đã dùng G2 cũ ⇒ phải báo cũ.
    Mốc cuối lượt che mất (G3 trông mới hơn G2) — chiều nguy hiểm của ngữ nghĩa cũ."""
    T = time.time()
    for g in ("G0", "G1"):
        _ghi(tmp_path, g, T - 1000)
    _ghi(tmp_path, "G2", T - 100)
    PF.ghi_checkpoint_moc_doc_dau_vao(tmp_path / "G3_checkpoint.json", json.dumps({"gate": "G3"}), T - 290)
    assert _cu(tmp_path) == {"G3": ["G2"]}, _cu(tmp_path)
    (tmp_path / "G3_checkpoint.json").write_text(json.dumps({"gate": "G3"}), encoding="utf-8", newline="\n")
    assert "G3" not in _cu(tmp_path)


def test_run_g3_auto_ghi_checkpoint_voi_moc_bat_dau_doc(tmp_path, monkeypatch):
    """run_g3_auto.main() thật: chen một quãng «tính lâu» giữa lúc đọc thượng nguồn và lúc ghi checkpoint ⇒ mtime
    checkpoint G3 phải là lúc bắt đầu lượt (trước quãng đó), không phải lúc ghi."""
    study = "S-MOC-DOC"
    monkeypatch.setattr(R, "BASE", tmp_path)
    d = tmp_path / "exports" / study
    dung_g0_g1_da_chot(d, study, thiet_ke="rct", mau_hieu_qua=[], chot_g1=True)
    CS.xoa_dem()
    moc: dict = {}
    goc = R.ap_co_mau_bien_the

    def tinh_lau(*a, **k):
        time.sleep(0.4)
        moc["sau_tinh"] = time.time()
        return goc(*a, **k)

    monkeypatch.setattr(R, "ap_co_mau_bien_the", tinh_lau)
    monkeypatch.setattr(sys, "argv", ["run_g3_auto.py", "--study", study, "--effect-size", "0.75",
                                      "--effect-type", "HR"])
    truoc = time.time()
    with contextlib.redirect_stdout(io.StringIO()):
        R.main()
    mt = (d / "G3_checkpoint.json").stat().st_mtime
    assert "sau_tinh" in moc, "bộ sinh không đi qua bước tính N biến thể — phép thử nhầm nhánh"
    assert truoc - 0.01 <= mt <= moc["sau_tinh"] - 0.35, (truoc, mt, moc["sau_tinh"])
