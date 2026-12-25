"""26/12/2026 — đọc trọn bài thử nghiệm thí điểm giả lập thấy bốn chỗ người đọc phải tự đoán.

1. SAP của biến thể nói hai mẫu số khác nhau cho cùng một chỉ số: «mẫu số chung là mọi người được ngẫu nhiên hoá» và
   «tuân thủ, đủ dữ liệu tính trên người còn ở lại».
2. Bản thảo in «tuân thủ 25/60» trong khi tuân thủ chỉ hỏi ở nhóm nhận tin còn ở lại: 35 người không thuộc diện đo bị
   đọc thành thiếu dữ liệu (CONSORT Pilot 2016 mục 16).
3. Bàn luận in hai tỷ lệ «người có biến cố bất lợi» liền nhau mà không nói của nhóm nào, rồi bảo cân nhắc cùng «lợi ích
   về hiệu quả» mà thí điểm không ước lượng.
4. Kết luận nói «quyết định theo tiêu chí chuyển tiếp» mà không nói chỉ số nào đạt mức nào (mục 22a).
"""
from __future__ import annotations

import contextlib
import csv
import io
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))

import bien_the_thiet_ke as BT  # noqa: E402
import chay_sap_g6 as CS6  # noqa: E402
import gia_lap_bien_the_kho as KHO  # noqa: E402
import gia_lap_tron_vong as TV  # noqa: E402
import run_g7_auto as G7  # noqa: E402
import run_stats_analysis as RSA  # noqa: E402
import test_run_stats_ty_le_wilson_cum_20260928 as KHUNG  # noqa: E402

NHANH = "[nhom] = '1' and [giu_chan] = '1'"


def _dl() -> pd.DataFrame:
    """60 người, 30 mỗi nhóm; 5 người nhóm can thiệp bỏ dở; tuân thủ chỉ hỏi 25 người còn ở lại của nhóm đó."""
    df = pd.DataFrame({"record_id": range(60), "nhom": [1] * 30 + [0] * 30, "giu_chan": [0] * 5 + [1] * 55})
    df["tuan_thu"] = np.where((df["nhom"] == 1) & (df["giu_chan"] == 1), (df["record_id"] % 2).astype(float), np.nan)
    return df


# ── 1. SAP ───────────────────────────────────────────────────────────────────────────────────────────────────────

def test_sap_thi_diem_noi_mot_mau_so_cho_moi_chi_so():
    meta = {"gate_params": {"G1": {"bien_the_thiet_ke": {"ma": "pilot_feasibility"}}}}
    a, b = BT.sap_g4(meta, "quan_the"), BT.sap_g4(meta, "quan_the_phan_tich")
    for cau in (a, b):
        assert "nhóm can thiệp còn ở lại" in cau and "tính trên người còn ở lại" in cau
    assert "mẫu số chung" not in b and "là mẫu số của tỷ lệ giữ chân" in b


# ── 2. G6 đếm người thuộc diện, G7 in đúng mẫu số ─────────────────────────────────────────────────────────────────

def test_g6_dem_nguoi_thuoc_dien_theo_cau_nhanh():
    df = _dl()
    ds = [RSA.ty_le_wilson_cum(df, c) for c in ("giu_chan", "tuan_thu")]
    RSA.them_thuoc_dien(ds, df, {"tuan_thu": NHANH})
    assert [(r["cot"], r["n"], r.get("n_thuoc_dien")) for r in ds] == [("giu_chan", 60, None), ("tuan_thu", 25, 25)]
    df.loc[10, "tuan_thu"] = np.nan  # người thuộc diện mà thiếu số: tử số giảm, mẫu số giữ
    r = RSA.them_thuoc_dien([RSA.ty_le_wilson_cum(df, "tuan_thu")], df, {"tuan_thu": NHANH})[0]
    assert (r["n"], r["n_thuoc_dien"]) == (24, 25)


@pytest.mark.parametrize("nhanh", [NHANH, "[khong_co_cot] = '1'"])
def test_g6_khong_ghi_so_thuoc_dien_khi_khong_chac(nhanh):
    """Người ngoài diện mà vẫn có số, hay câu nhánh hỏi cột không có: không ghi, giữ mẫu số chung."""
    df = _dl()
    df.loc[40, "tuan_thu"] = 1.0
    r = RSA.them_thuoc_dien([RSA.ty_le_wilson_cum(df, "tuan_thu")], df, {"tuan_thu": nhanh})[0]
    assert "n_thuoc_dien" not in r


@pytest.mark.parametrize("co_tu_dien", [True, False])
def test_g6_doc_cau_nhanh_tu_tu_dien_cua_de_tai(tmp_path, monkeypatch, co_tu_dien):
    KHUNG._gia_lap_cong(monkeypatch)
    monkeypatch.setattr(RSA, "BASE", tmp_path)
    d = tmp_path / "exports" / "SYN"
    d.mkdir(parents=True)
    df = _dl()
    df.to_csv(tmp_path / "d.csv", index=False)
    if co_tu_dien:
        with open(d / "G5_REDCap_dictionary_SYN.csv", "w", encoding="utf-8", newline="") as f:
            w = csv.writer(f)
            w.writerow(["Variable / Field Name", "Field Type", "Field Label", "Choices, Calculations, OR Slider Labels",
                        "Text Validation Type OR Show Slider Number", "Branching Logic (Show field only if...)"])
            w.writerows([[c, "text", c, "", "", NHANH if c == "tuan_thu" else ""] for c in df.columns])
    monkeypatch.setattr(sys, "argv", ["run_stats_analysis.py", "--data", str(tmp_path / "d.csv"), "--ty-le", "giu_chan",
                                      "tuan_thu", "--vars", "giu_chan", "--study", "SYN", "--gate", "G6"])
    with contextlib.redirect_stdout(io.StringIO()):
        RSA.main()
    tom = json.loads((d / "G6_analysis_summary.json").read_text(encoding="utf-8"))
    assert [r.get("n_thuoc_dien") for r in tom["ty_le"]] == [None, 25 if co_tu_dien else None]


def _cau_mau_so(ty_le: list) -> str:
    tt = {"n_total": 60, "ty_le": [{"so_su_kien": 1, "ty_le": 0.5, "CI_95_wilson_doc_lap": [0.4, 0.6], **r}
                                   for r in ty_le],
          "dac_ta_phan_tich": {"ty_le": [r["cot"] for r in ty_le]}}
    kq = G7.dung_ket_qua_tu_g6({"hop_le": True, "nguon": "G6_analysis_summary.json", "tom_tat": tt,
                                "van_ban": json.dumps(tt)})
    return next(x for x in kq["s1"] if x.startswith("Số người có dữ liệu"))


def test_ban_thao_in_mau_so_la_nguoi_thuoc_dien():
    cau = _cau_mau_so([{"cot": "giu_chan", "n": 60}, {"cot": "tuan_thu", "n": 24, "n_thuoc_dien": 25}])
    assert "`giu_chan` 60/60; `tuan_thu` 24/25; mẫu số là số người thuộc diện đo chỉ số đó; mỗi tỷ lệ" in cau
    cu = _cau_mau_so([{"cot": "giu_chan", "n": 60}, {"cot": "tuan_thu", "n": 24}])
    assert "`tuan_thu` 24/60; mỗi tỷ lệ tính trên đúng số người có dữ liệu" in cu


# ── 3, 4. Lời văn của kịch bản thí điểm ───────────────────────────────────────────────────────────────────────────

class _TV:
    """Phần của bộ giả lập trọn vòng mà hai câu này cần."""
    thiet_ke = "rct"
    _so_vn = staticmethod(TV.TronVong._so_vn)
    _DUOI_TON_HAI = TV.TronVong._DUOI_TON_HAI
    _ten_ton_hai = TV.TronVong._ten_ton_hai
    _ton_hai_g6 = TV.TronVong._ton_hai_g6
    _ton_hai_ty_le_g6 = TV.TronVong._ton_hai_ty_le_g6
    _tom_ty_le_ton_hai = TV.TronVong._tom_ty_le_ton_hai
    _cau_ton_hai = TV.TronVong._cau_ton_hai
    _gia_tri_chuyen_tiep = TV.TronVong._gia_tri_chuyen_tiep


def _kich_ban() -> dict:
    return KHO.kich_ban_kho()["rct_thi_diem"]


def _tv(tmp_path: Path, kb: dict) -> _TV:
    o = _TV()
    o.out, o.kb = tmp_path, kb
    ds = [pt for pt in kb["ho_so_tron_vong"]["g6"] if pt["sap_muc"] == "§15"]
    (tmp_path / CS6.TEP_DAC_TA).write_text(json.dumps({"phan_tich": ds}), encoding="utf-8", newline="\n")
    for pt, p in zip(ds, (5 / 30, 2 / 30)):
        (tmp_path / f"G6_{pt['id']}_analysis_summary.json").write_text(json.dumps({"ty_le": [
            {"cot": "bien_co_bat_loi", "n": 30, "ty_le": p, "CI_95_wilson_doc_lap": [p / 2, 2 * p]}]}),
            encoding="utf-8", newline="\n")
    return o


def test_cau_tac_hai_cua_thi_diem_neu_nhom_va_khong_noi_loi_ich(tmp_path):
    kb = _kich_ban()
    o = _tv(tmp_path, kb)
    cau = o._cau_ton_hai()
    assert "tỷ lệ người có biến cố bất lợi ở nhóm tin nhắn là 16,7%" in cau
    assert "tỷ lệ người có biến cố bất lợi ở nhóm chăm sóc thường quy là 6,7%" in cau
    assert "lợi ích" not in cau and cau.endswith("chỉ được mô tả, không so sánh giữa hai nhóm.")
    o.kb = {**kb, "bien_the": {}}  # thử nghiệm hiệu quả vẫn phải cân nhắc lợi ích cùng tác hại (CONSORT 2025 mục 29)
    assert "lợi ích về hiệu quả cần được cân nhắc cùng các tác hại này" in o._cau_ton_hai()


def test_mot_phan_tich_thi_ten_bien_co_khong_kem_nhom(tmp_path):
    kb = _kich_ban()
    o = _tv(tmp_path, kb)
    (tmp_path / "G6_TH_chung_analysis_summary.json").unlink()
    assert "tỷ lệ người có biến cố bất lợi là 16,7%" in o._cau_ton_hai()


@pytest.mark.parametrize("so,ket", [
    ((85.0, 75.0, 92.0), "tỷ lệ giữ chân, tuân thủ tin nhắn và đủ dữ liệu đạt mức tiến hành, nên tiến hành thử"),
    ((85.0, 60.0, 92.2), "tỷ lệ giữ chân và đủ dữ liệu đạt mức tiến hành; tỷ lệ tuân thủ tin nhắn ở mức tiến hành có "
                         "sửa đổi, nên thử nghiệm xác định được tiến hành sau khi sửa đổi"),
    ((80.0, 49.9, 85.0), "tỷ lệ tuân thủ tin nhắn ở mức không tiến hành, nên chưa tiến hành thử nghiệm xác định"),
])
def test_muc_dat_cua_tieu_chi_chuyen_tiep_doc_tu_so_g6(tmp_path, so, ket):
    o = _tv(tmp_path, _kich_ban())
    khai = o.kb["bien_the"]["thi_diem"]["chuyen_tiep"]
    theo = dict(zip(khai, so))
    o._uoc_luong = lambda lay, _gate: {"uoc": theo[lay.partition(":")[2]]}
    gt = o._gia_tri_chuyen_tiep()
    assert ket in gt["cau_chuyen_tiep"]
    assert gt["ct_giu_chan_t3"] == "Đạt mức tiến hành"
    o._uoc_luong = lambda *_a: None  # G6 chưa có số: không điền, chỗ giữ trong lời văn sẽ báo lỗi ngay
    assert o._gia_tri_chuyen_tiep() == {}


def test_nguong_cua_kich_ban_khop_cau_tieu_chi_da_khai():
    kb = _kich_ban()
    cau = kb["pi"]["G1"]["bien_the_thiet_ke"]["tieu_chi_chuyen_tiep"]
    for ten, sua, di in kb["bien_the"]["thi_diem"]["chuyen_tiep"].values():
        assert f"{ten} ≥ {di}%" in cau and f"{ten.removesuffix(' tin nhắn')} {sua}–{di - 1}%" in cau, ten


def test_ket_luan_va_ham_y_cua_thi_diem_neu_muc_dat():
    hs = _kich_ban()["ho_so_tron_vong"]
    ket_luan = next(v for k, v in hs["tra_loi_G7"] if "conclusions" in k)
    assert "{cau_chuyen_tiep}" in ket_luan and "{cau_chuyen_tiep}" in hs["dien_giai"]["muc_5"]
    y = [str(d) for d in hs["dien_giai"]["bang"][:3]]
    assert all("{ct_" in x for x in y), y
