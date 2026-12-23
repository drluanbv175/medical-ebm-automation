# -*- coding: utf-8 -*-
"""Bài tổng quan gộp: Bảng 1, cỡ thông tin cần thiết, độ nhạy hiệu ứng cố định đọc được như một bài báo (24/12/2026).

Đọc trọn bài `sr_ma_chan_thuc`: mọi cổng xanh nhưng Bảng 1 in tên biến máy `nguon_so_lieu___1`, mã 0/1 và bảy cột tiêu
chí chọn giống nhau ở mọi dòng; «N = 12» đứng cạnh «cỡ mẫu 25.462» không đơn vị; độ nhạy cố định ghi «bằng đúng phân
tích chính» thay cho ước lượng của nó. Ngoại tuyến, dữ liệu mô phỏng.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
for _p in (ROOT / "tools", ROOT / "tests"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import phan_tich_thiet_ke_dac_thu as P  # noqa: E402
import run_g7_auto as G7  # noqa: E402
from test_g6_gop_prisma_ket_qua_20261122 import HANG, TS, _gop, _tom_tat, _vb  # noqa: E402

TU_DIEN = ('Variable / Field Name,Form Name,Section Header,Field Type,Field Label,'
           '"Choices, Calculations, OR Slider Labels"\n') + """\
s,phieu,,text,Mã thử nghiệm,
g,phieu,,dropdown,Thuốc ức chế SGLT2,"1, Empagliflozin | 2, Dapagliflozin | 3, Canagliflozin | 4, Ertugliflozin"
tc_rct,phieu,,yesno,Thử nghiệm ngẫu nhiên có đối chứng,
lt_ngan,phieu,,yesno,Theo dõi < 24 tuần,
da_quoc_gia,phieu,,yesno,Thử nghiệm đa quốc gia,
tq_a,phieu,,yesno,Có trong tổng quan A,
du_tc,phieu,,calc,Đưa vào tổng hợp (máy tự tính),"if([tc_rct] = '1', 1, 0)"
nguon,phieu,,checkbox,Nguồn số liệu,"1, Bài báo chính | 2, Phụ lục | 3, Sổ đăng ký"
rob_d2,phieu,,radio,Miền 2 — lệch khỏi can thiệp,"1, Thấp | 2, Có lo ngại | 3, Cao"
"""


@pytest.fixture
def bang(tmp_path, monkeypatch):
    import pandas as pd

    d = tmp_path / "exports" / "GOP"
    d.mkdir(parents=True)
    (d / "G5_REDCap_dictionary_GOP.csv").write_text(TU_DIEN, encoding="utf-8", newline="\n")
    n = len(HANG)
    df = pd.DataFrame(HANG).assign(tc_rct=1, lt_ngan=0, da_quoc_gia=[1, 0] * 7 + [1], tq_a=1, du_tc=1,
                                   nguon___1=1, nguon___2=[0, 1] * 7 + [0], nguon___3=[0] * (n - 1) + [1], rob_d2=1)
    monkeypatch.setattr(P, "thu_muc_de_tai", lambda study: d)
    monkeypatch.setattr(P, "_doc_df_khoa", lambda study, can, loc=None: (df, d / "khoa.csv", {}))
    return P.bang_dac_diem_nghien_cuu("GOP", dict(TS, cot_tong_quan=["tq_a", "tq_b"]), [r["s"] for r in HANG])


def test_o_nhieu_lua_chon_ve_mot_cot_co_nhan(bang):
    bien = [c["bien"] for c in bang["cot"]]
    assert "nguon" in bien and not [b for b in bien if "___" in b]
    assert next(c["nhan"] for c in bang["cot"] if c["bien"] == "nguon") == "Nguồn số liệu"
    assert [bang["dong"][i]["gia_tri"]["nguon"] for i in (0, 1, 14)] == [
        "Bài báo chính", "Bài báo chính; Phụ lục", "Bài báo chính; Sổ đăng ký"]


def test_truong_co_khong_in_chu(bang):
    assert [bang["dong"][i]["gia_tri"]["da_quoc_gia"] for i in (0, 1)] == ["Có", "Không"]


def test_tieu_chi_giong_nhau_roi_bang_cot_phan_tich_va_rob_o_lai(bang):
    bien = [c["bien"] for c in bang["cot"]]
    assert {"tc_rct", "lt_ngan", "du_tc"}.isdisjoint(bien)
    assert "tq_a" in bien and "rob_d2" in bien  # tham số phân tích và miền nguy cơ sai lệch không bao giờ dời
    assert [(x["bien"], x["gia_tri"]) for x in bang["giong_nhau"]] == [("tc_rct", "Có"), ("lt_ngan", "Không"),
                                                                       ("du_tc", 1)]


def test_cau_giong_nhau_bo_truong_may_tinh(bang):
    cau = "\n".join(G7._cau_giong_nhau_nc_g6(bang))
    assert "Thử nghiệm ngẫu nhiên có đối chứng — có; Theo dõi < 24 tuần — không." in cau
    assert "máy tự tính" not in cau
    assert G7._cau_giong_nhau_nc_g6({"dong": [], "giong_nhau": []}) == [] == G7._cau_giong_nhau_nc_g6(None)


def _g6(tmp_path, bang) -> dict:
    from test_g7_tu_dien_ket_qua_g6_20261115 import _manifest

    out = tmp_path / "exports" / "THU"
    _manifest(out)
    (out / "G6_analysis_summary.json").write_text(_vb(_tom_tat(_gop(), bang_dac_diem_nghien_cuu=bang)),
                                                  encoding="utf-8", newline="\n")
    kq = G7.dung_ket_qua_tu_g6(G7.doc_tom_tat_g6_hop_le(out))
    assert kq["da_dung"], kq.get("ly_do")
    return kq


def test_g7_bang_1_va_so_nghien_cuu_co_don_vi(tmp_path, bang):
    kq = _g6(tmp_path, bang)
    s2 = "\n".join(kq["s2"])
    assert "___" not in s2 and "| Bài báo chính; Phụ lục |" in s2 and "Giống nhau ở mọi nghiên cứu" in s2
    tong = _gop()["tong"]["nguoi"]
    assert kq["nguoi_gop"] == tong
    assert f"N = 15 nghiên cứu, {G7.n_viet(tong)} người tham gia" in kq["s1"][0]


@pytest.mark.parametrize("n, nguoi, can", [(25462, 77672, "phân tích gộp có 77.672 người, đạt"),
                                           (99000, 77672, "phân tích gộp có 77.672 người, chưa đạt")])
def test_co_thong_tin_can_thiet_neu_don_vi_va_dat_hay_chua(n, nguoi, can):
    dong = G7._dong_co_mau_ke_hoach(n, "sr_ma", nguoi)
    assert "Cỡ thông tin cần thiết" in dong and dong.rstrip().endswith(can + ".")
    assert G7._dong_co_mau_ke_hoach(400, "cohort").startswith("Cỡ mẫu kế hoạch (G3): N = 400.")


def test_bien_trich_xuat_khong_ke_truong_may_tinh(tmp_path, monkeypatch):
    trong = {"nguon": "", "ngay_tim": "", "chien_luoc": "", "chon_nc": "", "tong_hop": [], "phan_nhom": [],
             "trinh_bay": [], "tai_tro": ""}
    monkeypatch.setattr(G7, "_du_kien_tong_quan_g7", lambda *_a: trong)
    ds = [{"variable": "n1", "label": "Số người", "type": "text"},
          {"variable": "du_tc", "label": "Đưa vào tổng hợp (máy tự tính)", "type": "calc"}]
    van = "\n".join(G7._khoi_tong_quan_g7(tmp_path, "THU", ds))
    assert "Số người." in van and "máy tự tính" not in van


def _diem_manh(nguoi):
    return G7.diem_manh_tu_du_kien_g7(
        n_adjusted=0, formula_used="", sample_size_detail="", effect_text="", g3_n_chot=25462, design_code="sr_ma",
        bias_controls=None, tom_tat_g6={"dac_thu": {"tong": {"nguoi": nguoi}}}, sap_tom_tat=None,
        diem_manh_g6="Kiểm chéo khớp.")


def test_chi_ke_diem_manh_khi_dat_co_thong_tin():
    dat = _diem_manh(77672)
    assert "(77.672) đạt cỡ thông tin cần thiết tính trước (25.462)" in dat[0] and dat[1].startswith("*(3)*")
    chua = _diem_manh(9000)
    assert len(chua) == 1 and chua[0].startswith("*(2)* Kiểm chéo khớp")


def test_do_nhay_co_dinh_neu_uoc_luong_cua_no(tmp_path, monkeypatch):
    tt = json.loads(_vb(_tom_tat(_gop())))
    (tmp_path / "G6_analysis_summary.json").write_text(json.dumps(tt), encoding="utf-8", newline="\n")
    monkeypatch.setattr(G7, "dung_ket_cuc_phu_g6", lambda *_a, **k: k["khoi_fn_dt"](tt, "x", "G6_DN", {}))
    van = "\n".join(G7.hien_so_g6(G7.dung_do_nhay_g6(tmp_path)))
    dt = tt["dac_thu"]
    assert "gộp theo hiệu ứng cố định: RR = " + f"{dt['rr_gop_co_dinh']:.2f}".replace(".", ",") in van
    assert "bằng đúng phân tích chính" not in van
    assert G7.kiem_so_trich_g6("\n".join(G7._cau_do_nhay_co_dinh_g6(tt)), _vb(tt)) == []
