# -*- coding: utf-8 -*-
"""Đoạn Cỡ mẫu phải tính lại được, và bài nói vì sao tuyển khác cỡ mẫu kế hoạch (26/12/2026).

Đọc bản gửi đi của 60 bài giả lập như một phản biện: bài bắt chéo không nêu độ lệch chuẩn, bài bậc thang không nêu ICC,
bảy bài nêu hiệu số không có đơn vị; ba thử nghiệm phân bổ nhiều người hơn cỡ mẫu đã duyệt mà không nói vì sao.
Căn cứ: CONSORT 2025, bản giải thích mục 16a (PMID 40228832).
"""
from __future__ import annotations

import ast
import inspect
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
for _p in (str(REPO / "tools"), str(REPO / "tests"), str(REPO)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import ban_nop_g7 as BN  # noqa: E402
import bien_the_thiet_ke as BTTK  # noqa: E402
import co_mau_bien_the as CMB  # noqa: E402
import gia_lap_bien_the_kho as KHO  # noqa: E402
import run_g7_auto as G7  # noqa: E402

HA = {"name": "Huyết áp tâm thu phòng khám", "measure": "Trung bình 2 lần đo huyết áp tâm thu (mmHg)",
      "timepoint": "Tháng 0 (trước ngẫu nhiên hoá), 2, 4 và 6", "type": "liên tục"}
TY_LE_THANG = {"name": "Tỷ lệ kiểm soát hằng tháng", "measure": "Số người đạt < 140/90 mmHg trên số người khám (%)",
               "timepoint": "Mỗi tháng trong 48 tháng", "type": "liên tục"}
LIEU = {"name": "Số liều bỏ lỡ", "measure": "Số liều bỏ lỡ trên số ngày theo dõi (liều bỏ lỡ mỗi ngày theo dõi)",
        "timepoint": "Tháng 6", "type": "đếm"}
KIEM_SOAT = {"name": "Kiểm soát huyết áp", "measure": "Huyết áp trung bình 2 lần đo < 140/90 mmHg", "type": "nhị phân",
             "timepoint": "Tháng thứ 6"}


# ───────────────────────────── đơn vị khai ở G1 ─────────────────────────────
@pytest.mark.parametrize("kc, ra", [
    (HA, ("mmHg", "tháng")), (TY_LE_THANG, ("điểm phần trăm", "tháng")), (LIEU, ("", "ngày")),
    (KIEM_SOAT, ("", "tháng")), ({"measure": "Điểm hài lòng", "type": "liên tục"}, ("", "")), (None, ("", "")),
    ({"measure": "Lọc cầu thận ước tính (mL/phút/1,73 m²)", "type": "liên tục"}, ("mL/phút/1,73 m²", "")),
    ({"measure": "Mô hình hiệu chỉnh giá trị nền (ANCOVA)", "type": "liên tục"}, ("", "")),
    # kết cục nhị phân dựng trên một số đo có đơn vị: hiệu số là hiệu hai tỷ lệ, không phải mmHg
    ({"measure": "Người có huyết áp tâm thu dưới 140 (mmHg)", "type": "nhị phân", "timepoint": "Tháng 6"},
     ("", "tháng"))])
def test_don_vi_doc_tu_loi_khai(kc, ra):
    assert CMB.don_vi_ket_cuc(kc) == ra


# ───────────────────────────── bộ tính nêu đủ tham số ─────────────────────────────
BC = {"sd_trong": 8, "hieu_ung": -4, "alpha": 0.05, "luc": 0.8}
BT = {"so_buoc": 4, "n_moi_cum_ky": 8, "icc": 0.05, "sd": 0.497, "hieu_ung": 0.15, "so_cum": 24, "luc": 0.8}
N1 = {"sd_trong": 8, "sd_tuong_tac": 4, "so_chu_ky": 3, "hieu_ung": 4, "luc": 0.8}
DL = {"sd": 20, "tuong_quan": 0.5, "hieu_ung": 1, "thoi_diem": [0, 2, 4, 6], "luc": 0.8}
GT = {"delta_a": 5, "delta_b": 5, "sd": 22, "luc": 0.8}
DEM = {"r0": 0.1, "irr": 0.8, "k": 1.0, "mu_t": 170, "luc": 0.8}


@pytest.mark.parametrize("ma, ts, kc, co", [
    ("crossover", BC, HA, ["phát hiện hiệu số 4 mmHg giữa hai can thiệp", "độ lệch chuẩn trong người 8 mmHg (Julious"]),
    ("stepped_wedge", BT, KIEM_SOAT, ["8 người mỗi cụm mỗi giai đoạn", "hiệu số tỷ lệ 0,15 với",
                                      "độ lệch chuẩn của kết cục 0,497 và ICC 0,05"]),
    ("n_of_1", N1, HA, ["trong người mỗi giai đoạn 8 mmHg (σ)", "đáp ứng giữa người 4 mmHg (ψ)", "hiệu số 4 mmHg"]),
    ("repeated_measures", DL, HA, ["0; 2; 4; 6 (tháng);", "hiệu độ dốc 1 mmHg mỗi tháng", "độ lệch chuẩn 20 mmHg,"]),
    ("factorial_rct", GT, HA, ["hiệu số 5 mmHg của yếu tố A", "hiệu số 5 mmHg của yếu tố B",
                               "độ lệch chuẩn 22 mmHg ("]),
    ("count_outcome", DEM, LIEU, ["tỷ suất nhóm chứng 0,1 mỗi ngày,", "theo dõi trung bình 170 ngày,"])])
def test_loi_cong_thuc_du_tham_so_va_don_vi(ma, ts, kc, co):
    khoi = {"ma": ma, "co_mau": {"tham_so": ts}}
    meta = {"gate_params": {"G1": {"primary_outcome": kc, "bien_the_thiet_ke": khoi}}}
    cho_g3, de_cuong = BTTK.co_mau_cho_g3(meta)["mo_ta"], BTTK.mo_ta_bo_tinh(meta)
    assert [x for x in co if x not in cho_g3] == [] == [x for x in co if x not in de_cuong], cho_g3
    assert "đơn vị thời gian" not in cho_g3


def test_chuoi_thoi_gian_mang_diem_phan_tram():
    cau = "phát hiện thay đổi mức 10 (mô phỏng 2000 chuỗi, độ lệch chuẩn 4; hồi quy)"
    assert CMB.them_don_vi(cau, TY_LE_THANG) == (
        "phát hiện thay đổi mức 10 điểm phần trăm (mô phỏng 2000 chuỗi, độ lệch chuẩn 4 điểm phần trăm; hồi quy)")
    doc = CMB.them_don_vi("phát hiện thay đổi độ dốc −0,5 (mô phỏng)", TY_LE_THANG)
    assert doc == "phát hiện thay đổi độ dốc −0,5 điểm phần trăm mỗi tháng (mô phỏng)"


def test_don_vi_khong_them_hai_lan_va_khong_doan():
    mot = CMB.them_don_vi("phát hiện hiệu số 5 với độ lệch chuẩn 12,5, tương quan 0,5", HA)
    assert mot == "phát hiện hiệu số 5 mmHg với độ lệch chuẩn 12,5 mmHg, tương quan 0,5"
    assert CMB.them_don_vi(mot, HA) == mot
    tran = "phát hiện hiệu số 5 với độ lệch chuẩn 12,5"
    assert CMB.them_don_vi(tran, {"measure": "Điểm hài lòng", "type": "liên tục"}) == tran
    assert CMB.them_don_vi(tran, None) == tran


# ───────────────────────────── đoạn Cỡ mẫu của bài ─────────────────────────────
def test_hieu_can_phat_hien_neu_mot_lan():
    ct = "Montgomery 2003: 608 người — phát hiện hiệu số 5 mmHg của yếu tố A, độ lệch chuẩn 22 mmHg"
    assert G7.hieu_qua_co_mau_g7("MD", -5.0, "PMID: 35342691 (Bhandari 2022)", ct) == (
        "với hiệu cần phát hiện lấy theo PMID: 35342691")
    assert G7.hieu_qua_co_mau_g7("MD", 5, "Giả định thận trọng của nhóm", ct) == (
        "với hiệu cần phát hiện lấy theo giả định thận trọng của nhóm")
    # số khác, hoặc lời công thức chưa nêu: giữ con số
    assert G7.hieu_qua_co_mau_g7("MD", 6, "PMID: 35342691", ct) == "với MD = 6 (theo PMID: 35342691)"
    assert G7.hieu_qua_co_mau_g7("MD", 5, "PMID: 35342691", "hai trung bình") == "với MD = 5 (theo PMID: 35342691)"
    assert G7.hieu_qua_co_mau_g7("RR", 5, "PMID: 1", ct) == "với RR = 5 (theo PMID: 1)"


def test_don_vi_diem_thoi_gian_noi_mot_lan():
    ct = "Turner 2021: 40 điểm. Tổng 40 điểm thời gian (đơn vị là điểm của chuỗi tổng hợp, không phải người)"
    assert G7.chi_tiet_co_mau_g7(40, None, "α = 0,05", 0.8, True, ct).startswith("N = 40 điểm thời gian, α")
    assert "không bù bỏ cuộc" in G7.chi_tiet_co_mau_g7(40, None, "α = 0,05", 0.8, True, "Turner 2021: 40 điểm")


# ───────────────────────────── số người phân bổ khác kế hoạch ─────────────────────────────
@pytest.fixture()
def lech(monkeypatch, tmp_path):
    def dat(tong, khai=""):
        monkeypatch.setattr(G7, "so_phan_bo_ngau_nhien_g7", lambda *_a: {"tong": tong, "nhanh": []} if tong else {})
        monkeypatch.setattr(G7, "_doc_meta_g7", lambda *_a: {"gate_params": {"G7": {
            "sample_size_deviation_statement": khai}}})
        return lambda n: G7.cau_lech_so_phan_bo_g7(tmp_path, "ZZ", n)
    return dat


def test_tuyen_khac_ke_hoach_phai_noi_vi_sao(lech):
    assert lech(736, "Vì tuyển bù người mất theo dõi")(676) == (
        " Số người được phân bổ nhiều hơn cỡ mẫu kế hoạch 60 người vì tuyển bù người mất theo dõi.")
    assert lech(600, "tuyển chậm nên đóng sớm")(676) == (
        " Số người được phân bổ ít hơn cỡ mẫu kế hoạch 76 người vì tuyển chậm nên đóng sớm.")


def test_chua_khai_ly_do_thi_la_o_cho(lech):
    cau = lech(736)(676)
    assert "nhiều hơn cỡ mẫu kế hoạch 60 người [CẦN" in cau and "sample_size_deviation_statement" in cau
    assert "Hội đồng Đạo đức" in cau


@pytest.mark.parametrize("tong, n", [(676, 676), (0, 676), (736, None), (736, 0), (736, True)])
def test_khong_lech_hoac_khong_do_duoc_thi_im(lech, tong, n):
    assert lech(tong)(n) == ""


def test_cau_lech_dung_canh_co_mau_ke_hoach():
    dong = G7._dong_co_mau_ke_hoach(676, "rct", None, "người tham gia", " Số người được phân bổ nhiều hơn.")
    assert dong == "Cỡ mẫu kế hoạch (G3): N = 676. Số người được phân bổ nhiều hơn.  "


def test_ban_thao_in_cau_lech_ngay_sau_co_mau_ke_hoach():
    from test_its_gia_lap_20261204 import _kw_ban_thao  # noqa: PLC0415

    kq = {"da_dung": True, "nguon": "G6", "n_total_txt": "218", "s1": ["x"], "s2": ["y"], "s3": ["z"], "s5": [],
          "tom_tat_g6": {}}
    kw = _kw_ban_thao(design_code="rct", ket_qua_g6=kq, n_total=200, n_adjusted=218, don_vi_diem=False)
    van = G7.generate_manuscript(**kw, cau_lech_phan_bo=lambda n: f" Lệch so với {n}.")
    assert "Cỡ mẫu kế hoạch (G3): N = 218. Lệch so với 218." in van
    assert "Lệch so với" not in G7.generate_manuscript(**kw)


def test_main_do_lech_o_thu_nghiem_ngau_nhien():
    """Nối dây ở main(): chỉ thử nghiệm mới so số người phân bổ, và so bằng đúng thư mục, đúng mã đề tài."""
    cay = ast.parse(inspect.getsource(G7.main))
    (goi,) = [n for n in ast.walk(cay) if isinstance(n, ast.Call)
              and getattr(n.func, "id", "") == "generate_manuscript"]
    bieu_thuc = compile(ast.Expression({k.arg: k.value for k in goi.keywords}["cau_lech_phan_bo"]), "main", "eval")
    ten = {"out_dir": "D", "study": "S", "cau_lech_so_phan_bo_g7": lambda *a: a}
    assert eval(bieu_thuc, {**ten, "design_code": "rct"})(676) == ("D", "S", 676)  # noqa: S307
    assert eval(bieu_thuc, {**ten, "design_code": "cohort"}) is None  # noqa: S307


def test_khoa_do_tac_gia_khai_va_ba_kich_ban_deu_khai():
    assert "sample_size_deviation_statement" in G7.KHOA_TAC_GIA_BAN_THAO
    kho = KHO.kich_ban_kho()
    for ten in ("rct_bat_cheo", "rct_giai_thua", "rct_do_lap"):
        khai = kho[ten]["ho_so_tron_vong"]["tac_gia_G7"]
        assert khai["sample_size_deviation_statement"] == KHO.LY_DO_TUYEN_BU


# ───────────────────────────── cách viết ở bản gửi đi ─────────────────────────────
def test_muc_sau_dau_cham_phay_viet_thuong():
    vao = ("*Tiêu chí nhận:* Tuổi ≥ 60; Có dùng thuốc; Ca: xuất huyết; SNP đạt chuẩn; HbA1c ≥ 7%; Helicobacter âm\n"
           "*Tiêu chí loại:* Xơ gan; Ung thư\n*Kết cục phụ:*  \nTuân thủ; Biến cố bất lợi\nCâu khác; Không đổi")
    assert BN._liet_ke_giua_cau(vao) == (
        "*Tiêu chí nhận:* Tuổi ≥ 60; có dùng thuốc; ca: xuất huyết; SNP đạt chuẩn; HbA1c ≥ 7%; Helicobacter âm\n"
        "*Tiêu chí loại:* Xơ gan; ung thư\n*Kết cục phụ:*  \nTuân thủ; biến cố bất lợi\nCâu khác; Không đổi")
    assert "; có dùng thuốc" in BN._mot_kieu_viet(vao)


@pytest.mark.parametrize("vao, ra", [
    ("tần số alen của nhóm bệnh và nhóm chứng", "tần số alen của nhóm ca bệnh và nhóm chứng"),
    ("ở nhóm bệnh so với nhóm chứng", "ở nhóm ca bệnh so với nhóm chứng"),
    ("số chênh phơi nhiễm ở nhóm bệnh cao hơn nhóm chứng", "số chênh phơi nhiễm ở nhóm ca bệnh cao hơn nhóm chứng"),
    ("ở nhóm bệnh ít hơn so với nhóm chứng", "ở nhóm ca bệnh ít hơn so với nhóm chứng"),
    ("| Kiểu gen | Nhóm bệnh | Nhóm chứng |", "| Kiểu gen | Nhóm ca bệnh | Nhóm chứng |"),
    ("theo nhóm bệnh–chứng", "theo nhóm bệnh–chứng"), ("nhóm bệnh tim mạch", "nhóm bệnh tim mạch"),
    ("Được phân bổ nhóm Chỉ A: 185 người", "Được phân bổ nhóm chỉ A: 185 người"),
    ("| Nhóm Chứng kép (N = 169) |", "| Nhóm chứng kép (N = 169) |"),
    ("nhóm Kinh và nhóm A + B", "nhóm Kinh và nhóm A + B")])
def test_ten_nhom_mot_cach_goi(vao, ra):
    assert BN._mot_kieu_viet(vao) == ra


def test_p_bang_mot_co_ba_chu_so_le():
    assert BN._p_cua_ban_nop(["kiểm định chính xác: p = 1,0; dị hợp", "p = 1,05", "p = 0,50"]) == [
        "kiểm định chính xác: p = 1,000; dị hợp", "p = 1,05", "p = 0,50"]
