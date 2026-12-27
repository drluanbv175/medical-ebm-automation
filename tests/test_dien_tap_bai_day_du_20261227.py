# -*- coding: utf-8 -*-
"""Bài dựng trọn từ kết quả của một đề tài cắt ngang, đọc lại khi chạy thử (27/12/2026).

Kết cục chính từng đứng sau mười hai bảng phụ; câu số cụm nói về cả mẫu thay cho mô hình; ô đã chốt chép «Không can
thiệp» làm phơi nhiễm; trang kết quả in mã trần. Dữ liệu tự đặt, không PII. Cần bác sĩ kiểm chứng."""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
for _p in (ROOT / "tools", ROOT / "tests", ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import ban_nop_g7 as BN  # noqa: E402
import bieu_do_mo_ta as MT  # noqa: E402
import hinh_g6 as HG  # noqa: E402
import phan_tich_sap_bo_sung as P  # noqa: E402
import run_g7_auto as G7  # noqa: E402
import run_stats_analysis as RSA  # noqa: E402
from test_bien_phai_sinh_20261114 import COT_TD  # noqa: E402
from test_g7_du_phan_tich_sap_20261222 import PP, _da_chay, _tt  # noqa: E402
from test_g7_du_phan_tich_sap_20261222 import _de_tai as _de_tai_g7  # noqa: E402
from test_g7_tu_dien_ket_qua_g6_20261115 import _sinh  # noqa: E402
from test_phan_tich_sap_bo_sung_20261122 import _de_tai, _vao_tien_trinh  # noqa: E402
from test_run_stats_ty_le_wilson_cum_20260928 import _gia_lap_cong  # noqa: E402

DOI = G7.NHAN_DOI_CHIEU_G6


# ───────────────────────── thứ tự các khối của mục Kết quả ─────────────────────────
def _kq6(**them) -> dict:
    return {"da_dung": True, "nguon": "G6_analysis_summary.json", "n_total_txt": "200", "s1": ["Số người: 200."],
            "s2": ["CÂU BẢNG MỘT  "], "s3": [f"Tỷ lệ: 50/200 = 25% (95% CI 19,5–31,4) {DOI}  "],
            "s4": [], "s5": [], **them}


def test_ket_cuc_chinh_dung_truoc_cac_bang_mo_ta_tuyen_chon_dung_sau_bang_1():
    van = _sinh(design_code="cross_sectional", design_primary="Cắt ngang", reporting_std="STROBE", ket_qua_g6=_kq6(
        tuyen_chon_sap=["KHỐI TUYỂN CHỌN  "], mo_ta=["**§3a Kết quả mô tả theo SAP:**  ", "KHỐI MÔ TẢ  "],
        phan_nhom=["KHỐI PHÂN NHÓM  "]))
    kq = van[van.index("## III. KẾT QUẢ"):]
    vi_tri = [kq.index(x) for x in ("CÂU BẢNG MỘT", "KHỐI TUYỂN CHỌN", "50/200", "KHỐI MÔ TẢ", "KHỐI PHÂN NHÓM")]
    assert vi_tri == sorted(vi_tri)
    # Tóm tắt chép đúng câu kết cục chính đã có số
    assert "**Results:** Tỷ lệ: 50/200 = 25%" in van[:van.index("## III. KẾT QUẢ")]
    # hạn chế gợi ý phải đúng thiết kế: nghiên cứu cắt ngang không có mất theo dõi
    assert "LTFU" not in van and "không nói được cái nào có trước" in van
    assert "LTFU" in _sinh(design_code="cohort", design_primary="Thuần tập", reporting_std="STROBE", ket_qua_g6=_kq6())


def test_bai_bat_cheo_giu_o_cho_o_tom_tat_va_khong_noi_da_co_cau_ket_qua():
    dau = {bt: _sinh(design_code="rct", design_primary="RCT", reporting_std="CONSORT", bien_the=bt, ket_qua_g6=_kq6())
           for bt in ("crossover", "")}
    dau = {bt: van[:van.index("## III. KẾT QUẢ")] for bt, van in dau.items()}
    for bt, co in (("crossover", False), ("", True)):
        assert ("**Results:** Tỷ lệ: 50/200 = 25%" in dau[bt]) is co, bt
        assert ("Dòng **Results** của Tóm tắt có câu kết cục chính" in dau[bt]) is co, bt


# ───────────────────────── câu số cụm ─────────────────────────
NK = {"cot": "phong", "quy_tac": {}, "n": 400, "so_cum": 27, "co_cum_lon_nhat": 40, "so_thieu_ma": 0,
      "kich_hoat": False, "ly_do": [], "sai_so_chuan": "vững theo cụm"}


@pytest.mark.parametrize("so_cum, rieng", [(22, 1), (27, 0), (None, 0)])
def test_cau_so_cum_noi_so_cum_cua_chinh_mo_hinh(so_cum, rieng):
    mh = {"n": 210, "cluster": {"so_cum": so_cum}}
    chu = "\n".join(G7._dong_cum_g6({"quy_tac_cum": NK, "poisson_pr": mh, "bo_sung": {"tuyen_tinh": mh}}))
    assert chu.count("riêng mô hình trên 210 người đủ dữ liệu có 22 cụm") == rieng  # hai khối cùng số chỉ nói một lần
    assert "27 cụm" in chu and ".." not in chu and chu.count("bậc tự do tính theo số cụm này") == rieng


# ───────────────────────── mục phân tích độ nhạy ─────────────────────────
def test_muc_do_nhay_noi_mot_lan_moc_va_cau_chung(tmp_path):
    """Nối dây qua tệp G6 trên đĩa: ba độ nhạy cùng cụm, cùng mốc ⇒ mốc và câu số cụm chỉ nói một lần ở đầu mục."""
    ma = ("D1", "D2", "D3")
    dt = [{"id": "chinh", "vai": "chinh", "sap_muc": "§4", "mo_ta": "chính", "tham_so": {}},
          *({"id": i, "vai": "do_nhay", "sap_muc": "§9", "mo_ta": f"cách làm {i}", "tham_so": {}} for i in ma)]
    out = _de_tai_g7(tmp_path, dt)
    sv = {"id": "chinh", "moc": {"ty_le": 5.0, "ty_so": 10.0}, "nhay": [], "chi_mot_ben": [], "hang": [
        {"ten": "nhom", "loai": "ty_so", "goc": 1.0702, "do_nhay": 1.1046, "chenh": 3.2, "doi_chieu": False,
         "nhay": False}]}
    _da_chay(out, dt, {i: _tt(poisson_pr={**PP, "cluster": {"cot": "phong", "so_cum": 27}}, quy_tac_cum=NK)
                       for i in ma}, **{i: {"so_voi_goc": sv} for i in ma})
    chu = "\n".join(G7.dung_do_nhay_g6(out))
    assert chu.count("Mốc định trước để coi một phân tích độ nhạy") == 1 == chu.count(G7.DAU_CAU_CHUNG_G7)
    assert chu.count("Cụm «phong»") == 1 and chu.count("So với phân tích chính (`chinh`), không qua mốc") == 3
    assert chu.index("Mốc định trước") < chu.index("Cụm «phong»") < chu.index("**`D1`**")


# ───────────────────────── câu «không so sánh thô hai nhóm» ─────────────────────────
@pytest.mark.parametrize("vai_phu, co_mo_hinh, con_cau", [
    (True, True, False), (True, False, True), (False, True, True)])
def test_phan_tich_phu_co_mo_hinh_thi_bo_cau_khong_so_sanh_tho(vai_phu, co_mo_hinh, con_cau):
    tt = {"n_total": 200, "primary_outcome": {"skipped": True, "reason": "biến nhóm «tuoi» có 60 mức"}}
    if co_mo_hinh:
        tt["poisson_pr"] = {"model": "poisson", "n": 200, "results": [
            {"variable": "tuoi", "PR_adj": 1.1, "CI_95": [1.0, 1.2], "p": 0.04}]}
    chu = "\n".join(G7._khoi_uoc_luong_g6(tt, "G6_x_analysis_summary.json", "G6_x", vai_phu=vai_phu))
    assert ("có 60 mức" in chu) is con_cau and ("| `tuoi` | 1.1 |" in chu) is co_mo_hinh


# ───────────────────────── ô lắp từ quyết định đã chốt ở G1 ─────────────────────────
def _g1(d: Path, **g1) -> None:
    (d / "study_meta.json").write_text(json.dumps({"gate_params": {"G1": g1}}), encoding="utf-8", newline="\n")


@pytest.mark.parametrize("khai, con", [
    ("Không can thiệp. Biến giải thích: tuổi và số thuốc", "Biến giải thích: tuổi và số thuốc"),
    ("Không có can thiệp; phơi nhiễm là tuổi", "phơi nhiễm là tuổi"), ("Không can thiệp.", "Không can thiệp.")])
def test_phoi_nhiem_khong_chep_ve_khong_can_thiep(tmp_path, khai, con):
    _g1(tmp_path, intervention_or_exposure=khai)
    o = "[CẦN — từ PICO I: tên/liều/thời gian can thiệp hoặc phơi nhiễm]"
    moi, da = G7.lap_o_da_chot_g7(f"Phơi nhiễm: {o}\n", tmp_path, "X")
    assert moi == f"Phơi nhiễm: {con}\n" and "phoi_nhiem" in da


@pytest.mark.parametrize("ds, dau_dong", [
    (["Phụ 1: được đo lại sau 3 tháng. Đo bằng máy A; ghi vào sổ.", "Phụ 2: nhập viện"], True),   # định nghĩa nhiều câu
    (["tử vong", "nhập viện"], False), (["Phụ 1: một định nghĩa dài. Có hai câu."], False)])
def test_danh_sach_ket_cuc_phu_co_dinh_nghia_thi_moi_ket_cuc_mot_dong(tmp_path, ds, dau_dong):
    _g1(tmp_path, secondary_outcomes=ds)
    van, _ = G7.lap_o_da_chot_g7("[CẦN — liệt kê từ SAP §2]\n", tmp_path, "X")
    assert (van.count("\n- ") + van.startswith("- ") == len(ds)) is dau_dong
    assert all(x.split(". ")[0] in van for x in ds)


# ───────────────────────── bản gửi tạp chí ─────────────────────────
def test_tieu_de_ban_sach_khong_lay_dong_goi_y_cua_khung(tmp_path, monkeypatch):
    monkeypatch.setattr(G7, "nhan_bien_g7", lambda *_a: {})
    monkeypatch.setattr(G7, "mat_na_g7", lambda *_a: {"quy_tac": {"trang_thai": "KHONG"}})
    monkeypatch.setattr(BN, "_nhom_cua", lambda *_a: {})
    van = ("# Khung bản thảo\n\n## TIÊU ĐỀ\n\n> Gợi ý: nêu thiết kế trong tên bài.\n\nTỷ lệ được đo lại: nghiên cứu "
           "cắt ngang\n\n## III. KẾT QUẢ\n\nCó 12 người.\n")
    sach, _ = BN.ban_sach(van, tmp_path, "X", the_le=False)
    assert sach.startswith("# Tỷ lệ được đo lại: nghiên cứu cắt ngang") and "Gợi ý" not in sach


def test_cau_ma_hoa_cua_ke_hoach_viet_thanh_loi():
    van = "Được đo đủ — = 1 khi có cả hai trị số; = 0 khi thiếu một trị số."
    for mau, thay in BN._THUAT_NGU:
        van = mau.sub(thay, van)
    assert van == "Được đo đủ: bằng 1 khi có cả hai trị số; bằng 0 khi thiếu một trị số."


def test_ban_sach_tach_doan_thong_ke_va_danh_so_muc_tieu(tmp_path, monkeypatch):
    """Nối dây: hai bước viết lại này nằm trong đường dựng bản gửi tạp chí, không chỉ đúng khi gọi riêng."""
    monkeypatch.setattr(G7, "nhan_bien_g7", lambda *_a: {})
    monkeypatch.setattr(G7, "mat_na_g7", lambda *_a: {"quy_tac": {"trang_thai": "KHONG"}})
    monkeypatch.setattr(BN, "_nhom_cua", lambda *_a: {})
    van = ("## TIÊU ĐỀ\n\nMột bài\n\n## I. ĐẶT VẤN ĐỀ\n\nMục tiêu: MT1: Mô tả tỷ lệ; MT2: Phân tích yếu tố.\n\n"
           "## II. PHƯƠNG PHÁP\n\n**Phân tích thống kê:**  \nTỷ lệ kèm khoảng tin cậy. Phân tích độ nhạy: ĐN1 — định "
           "nghĩa khác; ĐN2 — dữ liệu thiếu; ĐN3 — dạng biến. Dữ liệu thiếu: gán đa trị "
           + "từng biến theo thứ tự đã định " * 90 + ".\n\n## III. KẾT QUẢ\n\nCó 12 người.\n")
    sach, _ = BN.ban_sach(van, tmp_path, "X", the_le=False)
    assert "\n- ĐN1 — định nghĩa khác." in sach and "(1) mô tả tỷ lệ; (2) phân tích yếu tố" in sach


# ───────────────────────── trang kết quả của từng phân tích ─────────────────────────
def test_trang_ket_qua_in_nhan_muc_khong_in_ma():
    kq = P.bang_cheo(pd.DataFrame({"nhom_g": [1] * 12 + [2] * 18}), "nhom_g")
    dac_ta = {"cau_hinh": {"hang": "nhom_g"}}
    nhan = {"nhom_g": {"nhan": "Nhóm eGFR", "ma": {"1": "Bình thường", "2": "Giảm nhẹ"}}}
    co, khong = (P.md_ket_qua("X", "G6_a", "bang_cheo", kq, dac_ta, n).split("## Số nguyên văn")[0]
                 for n in (nhan, None))
    assert "Bình thường" in co and "Giảm nhẹ" in co and "nhom_g" not in co and "nhom_g" in khong


def test_luot_chay_that_ghi_trang_ket_qua_bang_nhan_cua_tu_dien(tmp_path, monkeypatch):
    d = _de_tai(tmp_path)
    td = d / "G5_REDCap_dictionary_BS.csv"
    td.write_text(td.read_text(encoding="utf-8").replace("kg,f,radio,kg,", "kg,f,radio,Khu khám,"), encoding="utf-8",
                  newline="\n")
    _vao_tien_trinh(monkeypatch, tmp_path, d)
    assert P.chay("BS", "G6_bang", "bang_cheo", {"hang": "kg"}, None) == 0
    trang = (d / "G6_bang_ket_qua.md").read_text(encoding="utf-8").split("## Số nguyên văn")[0]
    assert "hu khám" in trang and "`kg" not in trang


# ───────────────────────── ngưỡng đếm cả mã ngoài thang ─────────────────────────
def _de_tai_co_ma_9(tmp_path, monkeypatch, *co: str):
    """Đề tài giả có biến kq mang mã 9 «Không phân loại được»; đặt sẵn dòng lệnh cho run_stats_analysis."""
    _gia_lap_cong(monkeypatch)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(RSA, "BASE", tmp_path)
    d = tmp_path / "exports" / "SYN"
    d.mkdir(parents=True)
    with open(d / "_bo-bien-rieng.csv", "w", encoding="utf-8", newline="") as f:
        csv.writer(f).writerows([COT_TD, ["kq", "f", "radio", "kq", "0, Không bệnh | 1, Nghi bệnh | 2, Bệnh | 9, "
                                          "Không phân loại được", "", "", ""]])
    rng = np.random.default_rng(3)
    df = pd.DataFrame({"kq": rng.choice([0, 1, 2, 9], 200), "y": rng.integers(0, 2, 200), "x": rng.normal(0, 1, 200)})
    df.to_csv(tmp_path / "d.csv", index=False)
    monkeypatch.setattr(sys, "argv", ["run_stats_analysis.py", "--data", str(tmp_path / "d.csv"), "--group", "x",
                                      "--don-vi-phoi-nhiem", "1", *co, "--study", "SYN", "--gate", "G6"])
    return d, df


@pytest.mark.parametrize("co", [("--outcome", "kq", "--outcome-type", "ordinal"),
                                ("--outcome", "y", "--outcome-type", "binary", "--covariates", "kq",
                                 "--hiep-bien-so", "kq")])
def test_lenh_chay_dung_truoc_khi_tinh_neu_ma_9_thanh_diem_so(tmp_path, monkeypatch, capsys, co):
    d, _df = _de_tai_co_ma_9(tmp_path, monkeypatch, *co)
    with pytest.raises(SystemExit) as e:
        RSA.main()
    ra = capsys.readouterr().out
    assert e.value.code == 1 and "«kq» được tính như điểm số mà còn mã 9 «Không phân loại được»" in ra
    assert not (d / "G6_analysis_summary.json").exists()


@pytest.mark.parametrize("loc, dung", [(None, True), ("kq != 9", False)])
def test_lenh_chay_dung_truoc_khi_tinh_neu_nguong_dem_ma_khong_phan_loai(tmp_path, monkeypatch, capsys, loc, dung):
    d, df = _de_tai_co_ma_9(tmp_path, monkeypatch, "--outcome", "y", "--outcome-type", "binary", "--ty-le", "kq",
                            "--nguong-ty-le", "2", *(["--loc", loc] if loc else []))
    if dung:
        with pytest.raises(SystemExit) as e:
            RSA.main()
        assert e.value.code == 1 and "mã 9 «Không phân loại được»" in capsys.readouterr().out
        assert not (d / "G6_analysis_summary.json").exists()
    else:
        RSA.main()
        tl = json.loads((d / "G6_analysis_summary.json").read_text(encoding="utf-8"))["ty_le"][0]
        assert (tl["so_su_kien"], tl["n"]) == (int((df["kq"] == 2).sum()), int((df["kq"] != 9).sum()))


# ───────────────────────── hình cột của tỷ lệ ─────────────────────────
def test_hinh_cot_ty_le_dung_khoang_wilson_nhu_bang(tmp_path, monkeypatch):
    goi: list[dict] = []
    monkeypatch.setattr(MT, "ve_cot_ktc", lambda *a, **k: goi.append(k) or {})
    df = pd.DataFrame({"a": [1, 0] * 30, "b": [1, 1, 0] * 20})
    HG.hinh_cua_phan_tich("X", {"id": "MT1", "vai": "chinh", "tham_so": {"ty_le": ["a", "b"]}}, tmp_path / "hinh",
                          lambda _s, cot, _loc: df[[c for c in cot if c]], thiet_ke="cross_sectional")
    assert [k.get("ktc") for k in goi] == ["wilson"]
