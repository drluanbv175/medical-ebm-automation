# -*- coding: utf-8 -*-
"""Thử nghiệm ngẫu nhiên THEO CỤM: bản thảo, sơ đồ luồng, tác hại và diễn giải không kém hơn (23/12/2026).

Đọc bản thảo giả lập của thử nghiệm cụm như một phản biện khó tính (mọi cổng đều xanh):
1. Bài tự gọi là «thử nghiệm ngẫu nhiên đối chứng (RCT)», chỉ khai CONSORT 2025 và viết người bệnh «được phân bổ ngẫu
   nhiên» trong khi đơn vị được phân bổ là phòng khám (CONSORT mở rộng cho cụm 2012, PMID 22951546, mục 1a, 1b, 13a).
2. Khoảng tin cậy của tác hại tính như quan sát độc lập; đặc tả thiếu cột cụm mà không cổng nào báo.
3. Diễn giải «không kém hơn» so biên với khoảng tin cậy bỏ qua cụm — hẹp giả, dễ kết luận đạt sai.
4. Bản nộp còn chữ nội bộ của hệ («G6 hiệu chỉnh cụm…», «engine») mà không ai báo.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
for _p in (str(REPO / "tools"), str(REPO)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import ban_nop_g7 as BN  # noqa: E402
import bien_the_thiet_ke as BTTK  # noqa: E402
import chay_sap_g6 as CS6  # noqa: E402
import khung_bieu_bang as KBB  # noqa: E402
import run_g7_auto as G7  # noqa: E402
import run_stats_analysis as RS  # noqa: E402
import ve_bieu_do as VB  # noqa: E402

CUM = {"gate_params": {"G1": {"design": "rct"}, "G3": {"icc": 0.05, "cluster_size": 8}}}


def _meta(g1=None, g3=None) -> dict:
    return {"gate_params": {"G1": {"design": "rct", **(g1 or {})}, "G3": {**CUM["gate_params"]["G3"], **(g3 or {})}}}


@pytest.mark.parametrize("meta, dung", [
    (CUM, True),
    (_meta(g3={"icc": None}), False),
    (_meta(g3={"cluster_size": "[CẦN]"}), False),
    (_meta(g3={"icc": True}), False),
    (_meta(g1={"design": "cross_sectional"}), False),
    (_meta(g1={"bien_the_thiet_ke": {"ma": "rct_buoc_thang"}}), False),
    (None, False),
])
def test_nhan_dung_thu_nghiem_theo_cum_song_song(meta, dung):
    assert BTTK.ngau_nhien_theo_cum(meta) is dung


def test_so_do_luong_dem_nguoi_duoc_tuyen_o_cum():
    assert BTTK.mau_so_do_luong(CUM) == "rct_cum"
    assert BTTK.mau_so_do_luong(_meta(g3={"icc": None})) is None
    hop = VB.mau_so_do_luong("rct", bien_the="rct_cum")
    chinh = [h["buoc"] for h in hop if h["loai"] == "chinh"]
    assert chinh[:2] == ["Đánh giá đủ tiêu chuẩn", "Được tuyển vào nghiên cứu"]
    dau = {nh: next(h["buoc"] for h in hop if h["nhanh"] == nh) for nh in {h["nhanh"] for h in hop} - {""}}
    assert dau and all(b == f"Được tuyển ở các cụm thuộc nhóm {nh.lower()}" for nh, b in dau.items())
    assert not any("ngẫu nhiên" in h["buoc"].casefold() for h in hop)
    # các hộp sau phân bổ giữ nguyên khuôn chung của mã «rct»
    assert len(hop) == len(VB.mau_so_do_luong("rct"))


def test_khung_so_do_cua_de_cuong_dem_ca_cum_lan_nguoi():
    def _khung(theo_cum: bool):
        return KBB._so_do(KBB.NguCanh("rct", ["Hiệu quả của tin nhắn"], [], [], [], 320, theo_cum=theo_cum))

    cum, thuong = _khung(True), _khung(False)
    chu = json.dumps(cum.dac_ta, ensure_ascii=False) + cum.ten
    assert "Cụm được phân bổ ngẫu nhiên" in chu and "Người đủ tiêu chuẩn được tuyển" in chu
    assert "CONSORT mở rộng cho thử nghiệm cụm" in cum.ten
    assert "Cụm" not in json.dumps(thuong.dac_ta, ensure_ascii=False) + thuong.ten


def test_ban_thao_goi_dung_ten_chuan_va_don_vi_phan_bo(tmp_path):
    (tmp_path / "study_meta.json").write_text(json.dumps(CUM), encoding="utf-8", newline="\n")
    assert G7.chuan_kem_g7(tmp_path) == " và phần mở rộng CONSORT 2010 cho thử nghiệm theo cụm"
    assert G7.ten_thiet_ke_g7("RCT", "", True) == "Thử nghiệm ngẫu nhiên có đối chứng theo cụm (cluster RCT)"
    assert G7.ten_thiet_ke_g7("RCT", "", False) == "RCT"
    assert G7._cau_phan_bo_luong_g7(tmp_path) == "được tuyển ở các cụm đã phân bổ ngẫu nhiên"
    # câu Tóm tắt «N người được phân bổ ngẫu nhiên» chỉ dành cho ngẫu nhiên hoá từng người
    assert G7.so_phan_bo_ngau_nhien_g7(tmp_path, "X") == {}
    (tmp_path / "study_meta.json").write_text(json.dumps(_meta(g3={"icc": None})), encoding="utf-8", newline="\n")
    assert G7.chuan_kem_g7(tmp_path) == ""
    assert G7._cau_phan_bo_luong_g7(tmp_path) == "được phân bổ ngẫu nhiên"


def test_khong_kem_hon_so_bien_voi_khoang_tin_cay_da_tinh_cum():
    kq = {"outcome_type": "binary", "groups": ["0", "1"], "risk_diff_ci_95": [-0.08, 0.10]}
    assert "ĐẠT non-inferiority (cận dưới" in RS.interpret_hypothesis_type(kq, "non_inferiority", 0.1)["note"]
    cum = kq | {"cum": {"risk_diff_ci_95_cum": [-0.14, 0.16]}}
    ra = RS.interpret_hypothesis_type(cum, "non_inferiority", 0.1)
    assert ra["risk_diff_ci_95"] == [-0.14, 0.16] and "CHƯA ĐẠT non-inferiority (cận dưới" in ra["note"]
    assert "CHƯA ĐẠT equivalence" in RS.interpret_hypothesis_type(cum, "equivalence", 0.1)["note"]
    for thieu in ({}, {"risk_diff_ci_95_cum": None}, {"risk_diff_ci_95_cum": [None, 0.1]}):
        ra = RS.interpret_hypothesis_type(kq | {"cum": thieu}, "non_inferiority", 0.1)
        assert set(ra) == {"note"} and "[CẦN THỐNG KÊ VIÊN" in ra["note"]


def _pt(ma: str, vai: str, cum=None, **khac) -> dict:
    ts = {"outcome": "kq", "group": "nhom"} | ({"cot_cum": cum} if cum else {})
    return {"id": ma, "vai": vai, "tham_so": ts} | khac


def test_so_sanh_hai_nhom_phai_theo_cum_nhu_phan_tich_chinh():
    chinh = _pt("MT1", "chinh", "phong_kham")
    loi = CS6.kiem_cum_sap([chinh, _pt("TH", "tac_hai")], None)
    assert len(loi) == 1 and loi[0].startswith("TH: phân tích chính tính cụm `phong_kham` nhưng cot_cum trống")
    assert CS6.kiem_cum_sap([chinh, _pt("TH", "tac_hai", "phong_kham")], None) == []
    assert CS6.kiem_cum_sap([chinh, _pt("TH", "tac_hai", sap_neo="không hiệu chỉnh theo cụm")], None) == []
    assert CS6.kiem_cum_sap([_pt("MT1", "chinh"), _pt("TH", "tac_hai")], None) == []


KHOI_CUM = """**Tác hại: người có biến cố bất lợi, theo nhóm** — _Phân tích thăm dò: p chưa hiệu chỉnh_ (n = 320)
Nhóm chăm sóc thường quy: 7/160 (4,4%); nhóm tin nhắn: 14/160 (8,8%)
Hiệu chỉnh cụm (nhóm tin nhắn so với nhóm chăm sóc thường quy): OR = 2,096 (KTC 95% 0,8–5,5), p = 0,1300
Hiệu chỉnh cụm (nhóm tin nhắn − nhóm chăm sóc thường quy): RD = 0,0438 (KTC 95% -0,0131 đến 0,1006), p = 0,1280
Hiệu số nguy cơ thô = 0,044 (KTC 95% -0,010 đến 0,098)
p chính xác (Fisher) = 0,176
[CẦN THỐNG KÊ VIÊN — xét cảnh báo số cụm]""".splitlines()


def test_tac_hai_cua_ban_nop_giu_hieu_so_da_tinh_cum_khong_p():
    ra = "\n".join(BN._gon_so_sanh_tho(KHOI_CUM, True))
    assert ("Hiệu số nguy cơ, sai số chuẩn theo cụm (nhóm tin nhắn − nhóm chăm sóc thường quy): RD = 0,0438 (KTC 95% "
            "-0,0131 đến 0,1006)") in ra
    assert "7/160 (4,4%)" in ra and "[CẦN THỐNG KÊ VIÊN" in ra
    assert "p = " not in ra and "OR = " not in ra and "thô" not in ra and "Fisher" not in ra


def test_ban_nop_khong_con_chu_cua_he_va_bao_khi_con():
    dong = ("Ước lượng thô — G6 hiệu chỉnh cụm «Mã phòng khám» (SE sandwich theo cụm; 40 cụm; n phân tích = 320)",
            "*Đơn vị phân bổ:* cụm (cỡ mẫu G3 tính theo cụm).",
            "Thống kê viên đã xét cảnh báo số cụm của G6: giữ sai số chuẩn theo cụm",
            "*Bảng 1. Đặc điểm từng nguồn (n = 42 nguồn — G6)*",
            "**Hình 7. Mặt phẳng chi phí – hiệu quả (bootstrap như G6)**",
            "Phần mềm: R; phiên bản thực chạy ghi trong tóm tắt G6. Phương pháp phân tích kết cục chính: PLS-SEM")
    sach = "\n".join(str(BN._lam_sach_dong(d, {}, {})) for d in dong)
    assert "sai số chuẩn vững theo cụm «Mã phòng khám», 40 cụm, n = 320" in sach
    assert BN.chu_cua_he_con_lai(sach) == []
    con = "Kết quả do engine tính\n## PHỤ LỤC — BẢNG KIỂM\nG7 điền\n## THẢO LUẬN\nTheo G6 thì đạt\nThang G8% và IgG4"
    # 24/12/2026: phụ lục bảng kiểm gửi kèm bài nên cũng soi (trước đó bỏ qua, 28 bài còn «K18» ở phụ lục)
    assert BN.chu_cua_he_con_lai(con) == ["Kết quả do engine tính", "G7 điền", "Theo G6 thì đạt"]


def test_ghi_word_tra_ve_va_in_canh_bao_chu_cua_he(tmp_path, monkeypatch, capsys):
    (tmp_path / "G7_A8_MANUSCRIPT_X.md").write_text("# Bài\n", encoding="utf-8", newline="\n")
    monkeypatch.setattr(BN, "_dung_word", lambda *a: ("# Bài\n", "Theo G6 thì đạt\n", []))
    monkeypatch.setattr(BN, "dong_dau", lambda *a: None)
    monkeypatch.setattr(BN, "giu_ban_sua_tay", lambda *a: None)
    kq = BN.ghi_word(tmp_path, "X")
    assert kq["chu_cua_he"] == ["Theo G6 thì đạt"]
    BN.bao_ket_qua(kq)
    assert "Bản Word còn chữ nội bộ của hệ: Theo G6 thì đạt" in capsys.readouterr().out
