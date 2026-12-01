"""G6 — phân tích LỖI phải tự nói NGUYÊN NHÂN (kiểm chéo + đại lượng lệch) — 01/12/2026.

Lỗi thật: CI giả lập kịch bản PLS-SEM đỏ hai lần ở nhóm nữ (`NC_nu`, n = 59) trên hai commit không đụng PLS-SEM
(2eaf5e72, 9059c2e1), xen ba lượt xanh, cùng phiên bản gói R. `pls_sem.py` ghi đủ tệp rồi trả mã ≠ 0 (kiểm chéo seminr ↔
cSEM); `chay_sap_g6` chỉ giữ ba dòng cuối «✓ …summary.json | ✓ …kiem_cheo.json | Cần bác sĩ kiểm chứng.» và bỏ qua tệp
kiểm chéo ⇒ báo cáo CI không cho biết đại lượng nào lệch, không truy được nguyên nhân gốc. Tái lập trên máy (cùng seminr
2.6.0, cSEM 0.7.1): KHỚP, đại lượng sát nhất dùng 76% dung sai (SD bootstrap HB → NT).

Không nới chốt kiểm chéo: chỉ ghi thêm chẩn đoán. Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

GOC = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(GOC / "tools"))

import chay_sap_g6 as G  # noqa: E402
import kiem_gia_lap_16 as KG  # noqa: E402

DAU_RA_PLS_LECH = """▶ Rscript --vanilla pls_sem.R (seminr + cSEM; thời hạn 3600 giây)…
  GT -> NT: β 0,138 (KTC 95% −0,083–0,365) · R² NT 0,312
• Kiểm chéo cSEM: LECH — 121 khớp · 1 lệch · 3 không so
✓ exports/X/G6_NC_nu_ket_qua.md
✓ exports/X/G6_NC_nu_analysis_summary.json
✓ exports/X/G6_NC_nu_kiem_cheo.json
Cần bác sĩ kiểm chứng."""

KC = {"trang_thai": "LECH", "dong": [
    {"nhom": "bootstrap/duong_dan", "ten": "HB -> NT · SD", "chenh": 0.0121, "dung_sai": 0.0060, "ket": "LECH"},
    {"nhom": "bootstrap/tai", "ten": "gt_2 -> GT · SD", "chenh": 0.0110, "dung_sai": 0.0171, "ket": "KHOP"},
    {"nhom": "bootstrap/duong_dan", "ten": "GT -> TT · KTC cận trên", "chenh": 0.020, "dung_sai": 0.016, "ket": "LECH"},
    {"nhom": "plspredict", "ten": "tt_1 · rmse_pls", "ket": "KHONG_SO"},
]}


def test_ly_do_loi_uu_tien_dong_nguyen_nhan():
    ly = G.ly_do_loi(DAU_RA_PLS_LECH, "")
    assert ly.startswith("• Kiểm chéo cSEM: LECH — 121 khớp · 1 lệch")
    assert "Cần bác sĩ kiểm chứng." in ly          # vẫn giữ dòng cuối để không mất ngữ cảnh


def test_ly_do_loi_khong_co_dong_nguyen_nhan_thi_nhu_cu_ba_dong_cuoi():
    out = "a\nb\nc\nd\n"
    assert G.ly_do_loi(out, "") == "b | c | d"


def test_ly_do_loi_bat_traceback_o_stderr():
    ly = G.ly_do_loi("✓ x\n", "Traceback (most recent call last):\n  File …\nValueError: hỏng")
    assert "Traceback" in ly and "ValueError: hỏng" in ly


def test_lech_kiem_cheo_chi_lay_lech_xep_theo_muc_vuot():
    ds = G.lech_kiem_cheo(KC)
    assert ds == ["bootstrap/duong_dan | HB -> NT · SD chênh 0.0121 > dung sai 0.006",
                  "bootstrap/duong_dan | GT -> TT · KTC cận trên chênh 0.02 > dung sai 0.016"]
    assert G.lech_kiem_cheo({"trang_thai": "KHOP", "dong": KC["dong"][1:2]}) == []
    assert G.lech_kiem_cheo({"dong": KC["dong"][::-1]}) == ds                  # thứ tự theo mức vượt, không theo tệp
    assert len(G.lech_kiem_cheo({"dong": [dict(KC["dong"][0]) for _ in range(9)]})) == 5


def test_tep_kiem_cheo_cu_khong_quy_cho_luot_nay(tmp_path):
    p = tmp_path / "G6_NC_nu_kiem_cheo.json"
    p.write_text(json.dumps(KC), encoding="utf-8", newline="\n")
    bay_gio = time.time()
    os.utime(p, (bay_gio - 3600, bay_gio - 3600))                       # tệp của lượt trước
    assert G.doc_kiem_cheo_trong_luot(p, bay_gio) == {}
    os.utime(p, (bay_gio + 1, bay_gio + 1))                             # ghi trong lượt này
    assert G.doc_kiem_cheo_trong_luot(p, bay_gio)["trang_thai"] == "LECH"
    os.utime(p, (bay_gio - 1, bay_gio - 1))                             # đồng hồ tệp thô — trong dung sai
    assert G.doc_kiem_cheo_trong_luot(p, bay_gio)["trang_thai"] == "LECH"
    assert G.doc_kiem_cheo_trong_luot(tmp_path / "khong_co.json", bay_gio) == {}


def _bao_cao(tmp_path, pt):
    j = {"cong": {"G10": {"trang_thai": "PASS_G10_RELEASE_PACKAGE_LOCKED"}}, "so_o_loi_may": 0,
         "du_lieu": {"de_cuong_nop": {"ma": 0}, "g6": {"phan_tich": pt, "bieu_do": {"dem": {}, "thieu_bat_buoc": []},
                                                        "khong_tu_dong": []}}}
    p = tmp_path / "bc.json"
    p.write_text(json.dumps(j, ensure_ascii=False), encoding="utf-8", newline="\n")
    return KG.kiem_mot(p)


def test_phan_xu_ci_in_nguyen_nhan_kiem_cheo(tmp_path):
    loi = _bao_cao(tmp_path, [{"id": "NC_nu", "trang_thai": "LOI", "kiem_cheo": "LECH",
                               "kiem_cheo_lech": G.lech_kiem_cheo(KC), "ly_do": "✓ a | ✓ b"}])
    assert any(x.startswith("G6 chạy LỖI 1 phân tích SAP: NC_nu") for x in loi)
    assert any(x.startswith("↳ NC_nu: kiểm chéo LECH: bootstrap/duong_dan | HB -> NT · SD chênh") for x in loi)


def test_phan_xu_ci_khong_co_kiem_cheo_thi_in_ly_do(tmp_path):
    loi = _bao_cao(tmp_path, [{"id": "MT1", "trang_thai": "LOI", "ly_do": "Traceback | ValueError: hỏng"}])
    assert "↳ MT1: Traceback | ValueError: hỏng" in loi


def test_phan_xu_ci_khong_loi_thi_khong_them_dong(tmp_path):
    loi = _bao_cao(tmp_path, [{"id": "MT1", "trang_thai": "DA_CHAY", "kiem_cheo": "KHOP"}])
    assert not any("G6 chạy LỖI" in x or x.startswith("↳") for x in loi)


# ───────────────────── nối dây trong vòng chạy thật của chay_sap_g6 (subprocess giả) ─────────────────────


def _khung_chay_sap():
    """Dùng lại khung đề tài giả + cổng giả lập của test F3 (14/11/2026) — không dựng khung thứ hai."""
    import importlib.util

    import pytest

    for goi in ("numpy", "pandas", "statsmodels"):
        pytest.importorskip(goi)
    p = GOC / "tests" / "test_chay_sap_g6_20261114.py"
    spec = importlib.util.spec_from_file_location("_khung_f3_chay_sap_g6", p)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_vong_chay_loi_ghi_kiem_cheo_trong_luot_va_bo_tep_cu(tmp_path, monkeypatch):
    import contextlib
    import io
    import subprocess

    F3 = _khung_chay_sap()
    d = F3._de_tai(tmp_path)
    F3._dac_ta(d)
    F3._vao_tien_trinh(monkeypatch, tmp_path, d)
    chay_that = G.subprocess.run                                         # run_stats chạy trong tiến trình
    cu = d / "G6_dn_tu_kiem_cheo.json"                                   # tệp LECH của lượt TRƯỚC
    cu.write_text(json.dumps(KC), encoding="utf-8", newline="\n")
    os.utime(cu, (time.time() - 3600, time.time() - 3600))

    def gia(lenh, **kw):
        gate = lenh[lenh.index("--gate") + 1]
        if gate == "G6":                                                 # công cụ con ghi kiểm chéo LECH rồi mã 1
            (d / "G6_kiem_cheo.json").write_text(json.dumps(KC), encoding="utf-8", newline="\n")
            return subprocess.CompletedProcess(lenh, 1, DAU_RA_PLS_LECH, "")
        if gate == "G6_dn_tu":                                           # hỏng trước khi ghi gì — tệp cũ còn nằm đó
            return subprocess.CompletedProcess(lenh, 1, "", "Traceback (most recent call last):\nValueError: hỏng")
        return chay_that(lenh, **kw)

    monkeypatch.setattr(G.subprocess, "run", gia)
    with contextlib.redirect_stdout(io.StringIO()):
        assert G.main(["chay", "--study", "SAP"]) == 1
    cm = json.loads((d / G.TEP_KQ_JSON).read_text(encoding="utf-8"))
    pt = {x["id"]: x for x in cm["phan_tich"]}
    assert pt["chinh"]["trang_thai"] == "LOI" and pt["chinh"]["kiem_cheo"] == "LECH"
    assert pt["chinh"]["kiem_cheo_lech"][0].startswith("bootstrap/duong_dan | HB -> NT · SD chênh")
    assert pt["chinh"]["ly_do"].startswith("• Kiểm chéo cSEM: LECH")
    assert pt["dn_tu"]["trang_thai"] == "LOI" and "ValueError: hỏng" in pt["dn_tu"]["ly_do"]
    assert "kiem_cheo" not in pt["dn_tu"] and "kiem_cheo_lech" not in pt["dn_tu"]   # tệp cũ không quy cho lượt này
    assert pt["ty_le"]["trang_thai"] == "DA_CHAY"
    loi = _bao_cao(tmp_path, cm["phan_tich"])                             # phân xử CI đọc đúng khoá vừa ghi
    assert any(x.startswith("↳ chinh (mã 1): kiểm chéo LECH: bootstrap/duong_dan") for x in loi)


def test_phan_xu_ci_in_ma_thoat_phan_biet_lech_voi_khong_do(tmp_path):
    loi = _bao_cao(tmp_path, [{"id": "NC_nu", "trang_thai": "LOI", "ma_thoat": 2, "kiem_cheo": "KHONG_DO_DUOC",
                               "ly_do": "⚪ cSEM: lỗi"}])
    assert "↳ NC_nu (mã 2): kiểm chéo KHONG_DO_DUOC: ⚪ cSEM: lỗi" in loi


def test_bao_cao_gia_lap_chep_ma_thoat_va_dai_luong_lech():
    import inspect

    import gia_lap_tron_vong as TV

    assert {"ma_thoat", "kiem_cheo", "kiem_cheo_lech", "ly_do"} <= set(TV.KHOA_PHAN_TICH_G6)
    nguon = [x.strip() for x in inspect.getsource(TV).splitlines() if not x.strip().startswith("#")]
    i = next(i for i, x in enumerate(nguon) if x.startswith('self.du_lieu["g6"] = {"dem"'))
    assert "for k in KHOA_PHAN_TICH_G6}" in nguon[i + 1]            # dòng THI HÀNH dùng đúng hằng, không bộ khoá riêng
