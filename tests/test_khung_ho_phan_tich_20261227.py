# -*- coding: utf-8 -*-
"""Khung biểu bảng dự kiến theo HỌ PHÂN TÍCH (`tools/khung_ho_phan_tich.py`), 27/12/2026.

Rà trước khi khoá hệ thống: chương «Dự kiến kết quả» của đề cương chỉ có hai khuôn cho mọi phân tích so sánh. Nguy cơ
cạnh tranh ghi OR thay SHR, kết cục đếm ghi «n/N (%)», đo lặp không có cột thời điểm, ngẫu nhiên Mendel in tuổi và giới
của người không có thật, báo cáo ca in trung bình và khoảng tin cậy của một người. Khâu phân tích và bản thảo vẫn in
đúng, nên đề cương hứa một loại bảng còn bài báo trình bày loại khác.

Mọi biến, nhãn và con số ở đây do phép thử tự đặt.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
for _p in (str(REPO / "tools"), str(REPO)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import bieu_do_bao_cao as BDC  # noqa: E402
import chay_sap_g6 as CS6  # noqa: E402
import khung_bieu_bang as KBB  # noqa: E402
import khung_ho_phan_tich as KHP  # noqa: E402
import kiem_chuan_de_cuong_theo_muc as KCM  # noqa: E402
import kiem_de_cuong_nop_hoi_dong as KDC  # noqa: E402
import tieu_chi_ban_thao as TBT  # noqa: E402
import ve_bieu_do as VB  # noqa: E402

CO_KHONG = [("0", "Không"), ("1", "Có")]


def _bien(*ds) -> dict:
    return {b.ten: b for b in ds}


def _b(ten, nhan, kieu="lien_tuc", muc=(), don_vi="") -> KBB.Bien:
    return KBB.Bien(ten, nhan, kieu, list(muc), don_vi)


#: bộ biến giả dùng chung: hai nhóm can thiệp, một số đo, một kết cục nhị phân, một cặp thời gian – biến cố
CHUNG = _bien(
    _b("nhom", "Nhóm can thiệp", "nhi_phan", [("1", "Tin nhắn nhắc thuốc"), ("0", "Chăm sóc thường quy")]),
    _b("ha_tt", "Huyết áp tâm thu", don_vi="mmHg"),
    _b("dat_mt", "Đạt huyết áp mục tiêu", "nhi_phan", CO_KHONG),
    _b("thang_td", "Thời gian theo dõi", "thoi_gian_den_su_kien", don_vi="tháng"),
    _b("co_bc", "Nhập viện vì suy tim (chỉ báo biến cố: 1 = có, 0 = kiểm duyệt)", "nhi_phan", CO_KHONG),
    _b("loai_kt", "Loại kết thúc theo dõi", "danh_dinh",
       [("0", "Kiểm duyệt (hết theo dõi)"), ("1", "Nhập viện vì suy tim"), ("2", "Tử vong trước nhập viện")]),
    _b("so_dot", "Số đợt cấp", "dem"),
    _b("tuoi", "Tuổi", don_vi="năm"),
    _b("gioi", "Giới", "nhi_phan", [("0", "Nữ"), ("1", "Nam")]),
)


def _mt(bien, vai, khai_niem="", muc_tieu="1") -> dict:
    return {"muc_tieu": muc_tieu, "khai_niem": khai_niem, "vai_tro": vai, "bien": bien, "kieu": ""}


def _nc(thiet_ke, ma_tran, pt=(), bien=None, mt=("So sánh hai nhóm",), **kw) -> KBB.NguCanh:
    return KBB.NguCanh(thiet_ke, list(mt), {**CHUNG, **(bien or {})}, list(ma_tran), list(pt), **kw)


def _pt(vai="chinh", ma="MT1_chinh", mo_ta="Phân tích chính", **ts) -> dict:
    return {"id": ma, "vai": vai, "mo_ta": mo_ta, "tham_so": ts}


def _cot(khung) -> str:
    return " | ".join(c for k in khung for c in k.cot)


def _hang(khung) -> str:
    return "\n".join(" | ".join(d) for k in khung for d in k.dong)


def _tron(khung) -> str:
    return "\n".join([*(k.ten for k in khung), _cot(khung), _hang(khung), *(g for k in khung for g in k.ghi_chu),
                      *(str(k.dac_ta) for k in khung)])


def _muc_tieu(nc, k=1) -> list:
    return KBB._khung_muc_tieu(nc, k, nc.muc_tieu[k - 1])


NHOM = _mt("nhom", "phoi_nhiem", "nhóm can thiệp")
HB = _mt("tuoi", "hiep_bien", "tuổi")


# ───────────────────────── phủ đủ các họ ─────────────────────────
def test_moi_ho_phan_tich_deu_co_khung():
    """Thêm một họ phân tích ở khâu G6 mà quên khung đề cương thì phép thử này đỏ."""
    co = set(KHP.KHUNG) | set(KHP.KHUNG_SAN_CO)
    assert set(CS6.DAC_THU) <= co, sorted(set(CS6.DAC_THU) - co)
    assert not set(KHP.KHUNG) & set(KHP.KHUNG_SAN_CO)
    for ten in KHP.KHUNG_SAN_CO.values():
        assert callable(getattr(KBB, ten)), ten


@pytest.mark.parametrize("loai", sorted(KHP.KHUNG))
def test_khung_dung_duoc_khi_chua_co_dac_ta_va_o_so_lieu_de_trong(loai):
    """Đề cương trình Hội đồng trước khi có đặc tả: họ nào cũng dựng được khung, và không ô nào mang con số kết quả."""
    kh = KHP.KHUNG[loai](_nc("cohort", []), 1, {}, "")
    assert any(k.loai == "bang" and k.dong for k in kh) and any(k.loai == "bieu_do" for k in kh)
    for k in kh:
        assert "(Mục tiêu 1)" in k.ten
        if k.loai == "bang":
            assert all(len(d) == len(k.cot) for d in k.dong), k.ten
            so = [o for d in k.dong for o in d[1:] if re.search(r"\d", re.sub(r"KTC 95%|7–9|1–3|mốc \d+", "", o))]
            assert not [o for o in so if not o.startswith("1 (khoảng tham chiếu)")], (k.ten, so)


# ───────────────────────── đúng thước đo của từng họ ─────────────────────────
TG_SK = dict(thoi_gian="thang_td", su_kien="loai_kt")
HO = [
    ("canh_tranh", "cohort", dict(**TG_SK, nhom="nhom", covariates=["tuoi"], moc_cif=[12, 24]),
     ["SHR hiệu chỉnh (KTC 95%)", "Nhập viện vì suy tim: HR (KTC 95%)", "Tử vong trước nhập viện: HR", "Aalen–Johansen",
      "Mốc (tháng)", "| 24 |"], ["OR ", "Có kết cục"]),
    ("ca_thuan_tap", "cohort", dict(thoi_gian="thang_td", bien_co="co_bc", nhom="nhom", covariates=["tuoi"]),
     ["HR hiệu chỉnh, trọng số Prentice (KTC 95%)", "trọng số Prentice là phân tích chính", "trọng số Barlow",
      "người–tháng", "tiểu thuần tập"],
     ["OR ", "n/N"]),
    ("sccs", "cohort", dict(bien_co="so_dot", quan_sat="thang_td", cua_so_dau=1, cua_so_cuoi=21),
     ["IRR (KTC 95%)", "Người–ngày", "ngày 1–21 sau ngày bắt đầu phơi nhiễm", "đối chứng của chính mình"], ["OR "]),
    ("chuoi_thoi_gian", "cohort", dict(outcome="ha_tt"),
     ["Thay đổi mức ngay sau can thiệp", "Thay đổi độ dốc sau can thiệp", "tự tương quan"],
     ["OR ", "n/N", "người tham gia"]),
    ("diem_xu_huong", "cohort", dict(outcome="dat_mt", nhom="nhom", covariates=["tuoi"], kieu_ket_cuc="nhi_phan"),
     ["SMD sau trọng số", "RD có trọng số, ước lượng chính", "Cỡ mẫu hiệu dụng", "toàn quần thể nghiên cứu (ATE)",
      "Kết cục thô, chưa trọng số: n/N (%)", "chưa trọng số và chưa hiệu chỉnh"],
     ["MD có trọng số", "hiệu chuẩn hoá"]),
    ("diem_xu_huong", "cohort", dict(outcome="ha_tt", nhom="nhom", uoc_luong="ATT", kieu_ket_cuc="lien_tuc"),
     ["MD có trọng số, ước lượng chính", "người thuộc nhóm phơi nhiễm (ATT)", "Kết cục thô, chưa trọng số: TB ± ĐLC",
      "chưa trọng số và chưa hiệu chỉnh"], ["RD có trọng số", "OR có trọng số"]),
    ("nhi_thuc_am", "rct", dict(outcome="so_dot", nhom="nhom", thoi_gian_phoi_nhiem="thang_td"),
     ["IRR hiệu chỉnh (KTC 95%)", "Tổng số biến cố", "Tỷ suất thô", "Tổng thời gian theo dõi (tháng)"],
     ["n/N (%)", " RR "]),
    ("do_lap", "rct", dict(outcome="ha_tt", nhom="nhom", cot_lan_do=["ha_tt"], moc_lan_do=[0, 3, 6], thoi_diem="thang"),
     ["Tháng 0 |", "Tháng 6 |", "Khác biệt độ dốc giữa hai nhóm, ước lượng chính", "Mô hình hỗn hợp tuyến tính"],
     ["n/N", "RR "]),
    ("do_lap", "cohort", dict(outcome="dat_mt", nhom="nhom", kieu_ket_cuc="nhi_phan", mo_hinh_do_lap="gee"),
     ["Phương trình ước lượng tổng quát (GEE)", "tỷ lệ (KTC 95%)"], ["TB ± ĐLC (KTC 95% của TB)"]),
    ("mr", "cross_sectional", {},
     ["IVW, phân tích chính", "MR-Egger (độ dốc)", "Thống kê F trung bình", "Ước lượng nhân quả β (KTC 95%)"],
     ["OR ", "Tuổi", "người tham gia"]),
    ("delphi", "cross_sectional", dict(so_vong=3, nguong_dong_thuan=0.75),
     ["Trung vị [KTPV]", "Chấm 7–9 (%)", "ít nhất 75% thành viên chấm 7–9", "Vòng 3"], ["(KTC 95%)", "OR "]),
    ("di_truyen", "case_control", dict(nhom="dat_mt", kieu_gen="", covariates=["tuoi"]),
     ["Cân bằng Hardy–Weinberg", "Tần số alen thứ yếu", "Cộng tính: mỗi bản sao alen thứ yếu"], ["RR "]),
    ("kinh_te", "rct", dict(chi_phi="ha_tt", hieu_qua="dat_mt", nhom="nhom", nguong_wtp=100000000),
     ["ICER", "NMB tại ngưỡng sẵn sàng chi trả 100.000.000", "bootstrap", "Mặt phẳng chi phí – hiệu quả"], ["| p |"]),
    ("sinh_thai", "cross_sectional", dict(outcome="so_dot", phoi_nhiem="ha_tt", delta=10),
     ["SMR (KTC 95%)", "IRR hiệu chỉnh (KTC 95%)", "mỗi 10 mmHg tăng thêm", "quasi-Poisson"], ["OR ", "n/N"]),
    ("mo_ta_ca", "cross_sectional", dict(cot_moc=["ha_tt", "ha_tt"], ngay_moc=[0, 14]),
     ["Dòng thời gian", "Ngày 14", "Thay đổi tuyệt đối"], ["TB ± ĐLC", "OR ", "n (%)"]),
]


@pytest.mark.parametrize("loai, tk, ts, co, khong", HO, ids=[f"{h[0]}-{i}" for i, h in enumerate(HO)])
def test_khung_dung_thuoc_do_cua_ho(loai, tk, ts, co, khong):
    ma_tran = [NHOM, _mt(ts.get("outcome") or "ha_tt", "ket_cuc_chinh"), HB]
    kh = _muc_tieu(_nc(tk, ma_tran, [_pt(loai_dac_thu=loai, **ts)]))
    chu = _tron(kh)
    assert [c for c in co if c not in chu] == [], chu
    bang = _cot(kh) + "\n" + _hang(kh)
    assert [c for c in khong if c in bang] == [], bang


def test_giai_thua_moi_muc_tieu_in_dung_yeu_to_cua_no():
    """Yếu tố B từng bị in vào cột của yếu tố A."""
    bien = _bien(_b("tin_nhan", "Tin nhắn", "nhi_phan", CO_KHONG), _b("tu_do", "Tự đo", "nhi_phan", CO_KHONG))
    ma_tran = [_mt("ha_tt", "ket_cuc_chinh", "huyết áp tâm thu"), _mt("tin_nhan", "phoi_nhiem", "tin nhắn (yếu tố A)"),
               _mt("tu_do", "phoi_nhiem", "tự đo tại nhà (yếu tố B)", "2")]
    pt = [_pt(loai_dac_thu="giai_thua", outcome="ha_tt", yeu_to_a="tin_nhan", yeu_to_b="tu_do")]
    nc = _nc("rct", ma_tran, pt, bien, ("Hiệu quả của tin nhắn", "Hiệu quả của tự đo"), bien_the="factorial_rct")
    a, b = _tron(_muc_tieu(nc, 1)), _tron(_muc_tieu(nc, 2))
    assert "Hiệu ứng chính của A" in a and "Hiệu ứng chính của B" not in a
    assert "Hiệu ứng chính của B" in b and "Hiệu ứng chính của A" not in b
    assert "yếu tố B (tự đo tại nhà)" in b and "Tương tác A × B" in b
    assert "theo bốn nhóm điều trị" in a and "theo bốn nhóm điều trị" not in b  # bảng bốn nhóm chỉ in một lần


def test_dinh_nghia_thay_the_khong_trung_ten_voi_bien_chinh():
    """Hàng định nghĩa thay thế mang khái niệm của biến chính ⇒ hai biến khác nhau từng in cùng một tên."""
    bien = _bien(_b("ha_tai_nha", "Huyết áp đo tại nhà", don_vi="mmHg"))
    nc = _nc("cohort", [_mt("ha_tt", "ket_cuc_chinh", "huyết áp tâm thu"),
                        _mt("ha_tai_nha", "dinh_nghia_thay_the", "huyết áp tâm thu")], bien=bien)
    assert KHP.nhan(nc, "ha_tt") == "Huyết áp tâm thu" and KHP.nhan(nc, "ha_tai_nha") == "Huyết áp đo tại nhà"


# ───────────────────────── suy từ thiết kế khi chưa có đặc tả ─────────────────────────
@pytest.mark.parametrize("ma, loai", sorted(KHP.HO_CUA_BIEN_THE.items()))
def test_chua_co_dac_ta_thi_suy_ho_tu_bien_the(ma, loai):
    nc = _nc("cohort", [_mt("ha_tt", "ket_cuc_chinh")], bien_the=ma)
    assert KHP.ho(KHP.phan_tich_chinh(nc)) == loai
    # đã có đặc tả thì đặc tả là nguồn duy nhất
    nc.phan_tich = [_pt(outcome="ha_tt", outcome_type="continuous", group="nhom")]
    assert KHP.ho(KHP.phan_tich_chinh(nc)) == ""


def test_da_co_dac_ta_thi_khung_theo_dac_ta_khong_theo_bien_the():
    """Đề tài khai biến thể điểm xu hướng mà đặc tả đã khoá là hồi quy thường ⇒ khung theo đặc tả."""
    ma_tran = [NHOM, _mt("dat_mt", "ket_cuc_chinh", "đạt huyết áp mục tiêu"), HB]
    nc = _nc("cohort", ma_tran, bien_the="propensity_weighting")
    assert "có trọng số" in _tron(_muc_tieu(nc))
    nc.phan_tich = [_pt(outcome="dat_mt", outcome_type="binary", group="nhom", covariates=["tuoi"])]
    assert "có trọng số" not in _tron(_muc_tieu(nc))


def test_phan_tich_phu_khac_ho_co_cho_dien():
    """Kế hoạch phân tích có mô hình đo lặp bổ sung mà chương dự kiến không có bảng nào cho nó."""
    ma_tran = [NHOM, _mt("ha_tt", "ket_cuc_chinh", "huyết áp tâm thu"), HB]
    chinh = _pt(outcome="ha_tt", outcome_type="continuous", group="nhom")
    phu = _pt("phu", "BS_do_lap", "Mô hình đo lặp", loai_dac_thu="do_lap", outcome="ha_tt", nhom="nhom",
              moc_lan_do=[0, 6], thoi_diem="thang")
    muc = {m.tieu_de: m.khung for m in KBB.dung_khung(_nc("rct", ma_tran, [chinh, phu]))}
    assert "Khác biệt độ dốc giữa hai nhóm" in _tron(muc["Phân tích bổ sung"])
    assert "Phân tích bổ sung" not in {m.tieu_de for m in KBB.dung_khung(_nc("rct", ma_tran, [chinh]))}


def test_chua_co_dac_ta_thi_thoi_gian_den_bien_co_dung_hr():
    ma_tran = [_mt("thang_td", "ket_cuc_chinh", "thời gian tới nhập viện"), _mt("co_bc", "su_kien"), NHOM, HB]
    nc = _nc("cohort", ma_tran, mt=("Xác định mối liên quan giữa tin nhắn và nhập viện vì suy tim",))
    kh = _muc_tieu(nc)
    chu = _tron(kh)
    assert "HR hiệu chỉnh (KTC 95%)" in _cot(kh) and "OR " not in _cot(kh) and "Có kết cục" not in chu
    assert any("Kaplan–Meier" in k.ten for k in kh)
    assert "các yếu tố liên quan đến nhập viện vì suy tim" in chu.lower()  # tên biến cố, không phải «số tháng»
    bc = KBB._bang_bien_co(nc)
    assert {"Nguy cơ tích luỹ tại mốc báo cáo, % (KTC 95%)", "Tổng thời gian theo dõi (người–tháng)"} <= set(bc.cot)


# ───────────────────────── thử nghiệm ngẫu nhiên: mỗi loại kết cục một cách trình bày ─────────────────────────
def test_thu_nghiem_ket_cuc_so_do_khong_in_n_tren_n():
    nc = _nc("rct", [NHOM, _mt("ha_tt", "ket_cuc_chinh", "huyết áp tâm thu"), HB],
             [_pt(outcome="ha_tt", outcome_type="continuous", group="nhom")])
    kh = _muc_tieu(nc)
    assert kh[0].cot == ["Kết cục", "Nhóm chăm sóc thường quy", "Nhóm tin nhắn nhắc thuốc", "MD (KTC 95%)", "p"]
    assert "n/N" not in _tron(kh[:1]) and "RR" not in _cot(kh) and "TB ± ĐLC" in kh[0].dong[0][0]
    assert kh[1].dac_ta["an_vach"] and "(mmHg)" in kh[1].dac_ta["truc_y"]


def test_thu_nghiem_ket_cuc_nhi_phan_co_hieu_so_va_hieu_ung_tuong_doi():
    nc = _nc("rct", [NHOM, _mt("dat_mt", "ket_cuc_chinh", "đạt huyết áp mục tiêu"), _mt("ha_tt", "ket_cuc_phu"), HB],
             [_pt(outcome="dat_mt", outcome_type="poisson_pr", group="nhom")])
    kh = _muc_tieu(nc)
    assert kh[0].cot[-3:] == ["Hiệu số tuyệt đối (KTC 95%)", "RR (KTC 95%)", "p"]
    chinh, phu = kh[0].dong
    assert "n/N (%)" in chinh[0] and "điểm %" in chinh[3] and phu[4] == "—" and "TB ± ĐLC" in phu[0]
    assert "tuổi" not in _hang(kh[:1]).lower()  # hiệp biến và đặc điểm lúc vào không phải kết cục


@pytest.mark.parametrize("tk, nhom, mt", [("rct", [NHOM], "So sánh hai nhóm"),
                                          ("cohort", [], "Mô tả tỷ lệ đạt mục tiêu")])
def test_dac_diem_luc_vao_khong_thanh_ket_cuc(tk, nhom, mt):
    ma_tran = [*nhom, _mt("gioi", "mo_ta", "giới"), _mt("dat_mt", "ket_cuc_chinh", "đạt huyết áp mục tiêu")]
    nc = _nc(tk, ma_tran, [_pt(outcome="dat_mt", outcome_type="binary", group="nhom")], mt=(mt,))
    hang = _hang(_muc_tieu(nc)[:1]).lower()
    assert "đạt huyết áp mục tiêu" in hang and "giới" not in hang


def test_bang_an_toan_bo_vai_ton_hai_cua_ma_tran():
    nc = _nc("rct", [NHOM])
    assert KBB._ten_ton_hai(nc, _mt("co_bc", "bien_co_bat_loi", "ngất (tổn hại)")) == "Ngất"


def test_thu_nghiem_song_con_co_hr_va_kaplan_meier():
    nc = _nc("rct", [NHOM, _mt("thang_td", "ket_cuc_chinh"), _mt("co_bc", "su_kien")],
             [_pt(time="thang_td", event="co_bc", group="nhom")])
    kh = _muc_tieu(nc)
    assert "HR (KTC 95%)" in kh[0].cot and kh[0].dong[0][0].startswith("Nhập viện vì suy tim (kết cục chính)")
    assert "Kaplan–Meier" in kh[1].ten and kh[1].dac_ta["truc_x"] == "Thời gian theo dõi (tháng)"


def test_thu_nghiem_thi_diem_chi_mo_ta():
    """CONSORT thí điểm 2016 (PMID 27777223) mục 12a, 17a: không kiểm định, không kết luận hiệu quả."""
    nc = _nc("rct", [NHOM, _mt("dat_mt", "ket_cuc_chinh", "đạt huyết áp mục tiêu"), _mt("ha_tt", "ket_cuc_phu")],
             [_pt(outcome="dat_mt", outcome_type="binary", group="nhom")], bien_the="pilot_feasibility")
    kh = _muc_tieu(nc)
    assert kh[0].cot == ["Kết cục", "Nhóm chăm sóc thường quy", "Nhóm tin nhắn nhắc thuốc"]
    assert "không kết luận về hiệu quả" in " ".join(kh[0].ghi_chu)


@pytest.mark.parametrize("loai, chieu, bien", [("non_inferiority", "higher_better", ["−10"]),
                                               ("non_inferiority", "lower_better", ["10"]),
                                               ("equivalence", "", ["−10", "10"])])
def test_thu_nghiem_khong_kem_hon_ve_dung_phia_bien(loai, chieu, bien):
    """CONSORT cho không kém hơn và tương đương 2012 (PMID 23268518) mục 17a: đặt hiệu số cạnh biên đã chốt."""
    kk = KBB._khung_khong_kem({"hypothesis_type": loai, "margin": 0.1, "alpha": 0.025, "outcome_direction": chieu})
    assert kk["muc"] == "95"
    nc = _nc("rct", [NHOM, _mt("dat_mt", "ket_cuc_chinh", "đạt huyết áp mục tiêu")],
             [_pt(outcome="dat_mt", outcome_type="binary", group="nhom")], khong_kem=kk)
    bang, hinh = _muc_tieu(nc)
    assert "biên 10 điểm %" in " ".join(bang.ghi_chu) and "KTC hai phía 95%" in " ".join(bang.ghi_chu)
    vach = [str(m).replace("-", "−").replace(".0", "") for m, ten in hinh.dac_ta["vach_doc"] if ten]
    assert vach == bien and "so với biên" in hinh.ten


@pytest.mark.parametrize("g3", [{"hypothesis_type": "superiority", "margin": 0.1},
                                {"hypothesis_type": "non_inferiority"},
                                {"hypothesis_type": "non_inferiority", "margin": True}, None])
def test_chua_khai_bien_hoac_vuot_troi_thi_khong_co_khung_khong_kem(g3):
    assert KBB._khung_khong_kem(g3) == {}


# ───────────────────────── thiết kế có khuôn riêng ─────────────────────────
def test_muc_tieu_dinh_tinh_cua_thiet_ke_hon_hop():
    nc = _nc("rct", [NHOM, _mt("dat_mt", "ket_cuc_chinh")],
             [_pt(outcome="dat_mt", outcome_type="binary", group="nhom")],
             mt=("So sánh hai nhóm", "Tìm hiểu trải nghiệm nhận tin nhắn"), dinh_tinh=frozenset({2}))
    chu = _tron(_muc_tieu(nc, 2))
    assert "chủ đề" in chu.lower() and "KTC" not in chu and "n/N" not in chu
    assert "n/N (%)" in _tron(_muc_tieu(nc, 1))


def _nc_ca() -> KBB.NguCanh:
    bien = _bien(_b("crp_n0", "CRP ngày 0", don_vi="mg/L"), _b("crp_n14", "CRP ngày 14", don_vi="mg/L"),
                 _b("dong_y", "Đồng ý cho công bố ca bệnh", "nhi_phan", CO_KHONG))
    ma_tran = [_mt("crp_n0", "lan_do", "CRP"), _mt("crp_n14", "ket_cuc_chinh", "CRP"), _mt("tuoi", "mo_ta", "tuổi"),
               _mt("dong_y", "mo_ta", "đồng ý cho công bố ca bệnh")]
    return _nc("cross_sectional", ma_tran, bien=bien, mt=("Mô tả diễn tiến của ca bệnh",), bien_the="case_report",
               moc_ca=[0, 14])


def test_bao_cao_ca_trinh_bay_mot_nguoi_benh():
    """CARE 2013: không sơ đồ chọn mẫu, không trung bình, không khoảng tin cậy; đủ bộ biểu bảng bắt buộc riêng."""
    nc = _nc_ca()
    muc = KBB.dung_khung(nc)
    assert not any(k.loai == "hinh" for m in muc for k in m.khung)
    tt = muc[0].khung[0]
    assert muc[0].tieu_de == "Thông tin của người bệnh" and "Đồng ý" not in _hang([tt])
    dong, loi = KBB.ve_chuong(muc, ve_anh=False, mo_dau=KBB.gioi_thieu(nc))
    md = "\n".join(dong)
    assert not loi and "Ngày 0 | Ngày 14" in md and "không tính trung bình" in md
    assert KBB.kiem_bieu_bang(md, "cross_sectional", 1, bien_the="case_report") == []
    assert any("STROBE" in x for x in KBB.kiem_bieu_bang(md, "cross_sectional", 1))  # bộ bắt buộc của cắt ngang khác


def test_can_thiep_khong_ngau_nhien_chia_theo_nhom_can_thiep():
    nc = _nc("cohort", [NHOM, _mt("dat_mt", "ket_cuc_chinh", "đạt huyết áp mục tiêu"), HB],
             [_pt(outcome="dat_mt", outcome_type="binary", group="nhom", covariates=["tuoi"])],
             bien_the="quasi_experimental")
    del nc.bien["thang_td"]  # bộ biến không có thời gian theo dõi: kết cục đo ở một mốc
    dau = KBB.dung_khung(nc)[0].khung
    chu = _tron(dau)
    assert "theo nhóm can thiệp và nhóm chứng" in chu and "phơi nhiễm" not in chu
    so_do = next(k for k in dau if k.loai == "hinh")
    assert "TREND" in so_do.ten and len(so_do.dac_ta["tach"]) == 2
    assert "Tỷ lệ, % (KTC 95%)" in chu and "nguy cơ tích luỹ" not in chu.lower()
    assert "Thời gian theo dõi cố định theo đề cương" in chu and "Số biến cố là số người có kết cục" in chu
    nc.bien_the = ""
    assert "theo tình trạng phơi nhiễm" in _tron(KBB.dung_khung(nc)[0].khung)


def test_hop_chi_ghi_so_khong_thanh_ly_do_ra_khoi_nghien_cuu():
    luong = [{"buoc": "Nhận can thiệp theo phân nhóm", "loai": "ghi_nhan", "nhanh": "Can thiệp", "ly_do": ""},
             {"buoc": "Mất theo dõi", "loai": "loai", "nhanh": "Can thiệp", "ly_do": "Chuyển nơi ở: 3; Từ chối: 2"}]
    assert KBB._buoc_tu_luong(luong)[2] == ["Chuyển nơi ở", "Từ chối"]


def test_ket_cuc_so_do_khong_co_bang_so_bien_co():
    pt = [_pt(outcome="ha_tt", outcome_type="continuous", group="nhom")]
    assert "Số biến cố" not in KBB._bang_bien_co(_nc("cohort", [NHOM, _mt("ha_tt", "ket_cuc_chinh")], pt)).cot
    pt = [_pt(outcome="dat_mt", outcome_type="binary", group="nhom")]
    assert "Số biến cố" in KBB._bang_bien_co(_nc("cohort", [NHOM, _mt("dat_mt", "ket_cuc_chinh")], pt)).cot


def test_so_do_luong_khong_ngau_nhien_theo_tung_nhom():
    """TREND 2004 mục 13: khuôn một trục cộng hai nhóm làm một nên bài giấu 60 người mất dấu."""
    hop = VB.mau_so_do_luong("cohort", bien_the="khong_ngau_nhien")
    ten = [(h["nhanh"], h["buoc"]) for h in hop]
    for nh in ("Can thiệp", "Chứng"):
        assert (nh, f"Người tham gia thuộc nhóm {nh.lower()}") in ten and (nh, "Nhận can thiệp theo phân nhóm") in ten
        assert (nh, VB.MAT_THEO_DOI_RCT) in ten and (nh, "Đưa vào phân tích") in ten
    assert not any("phân bổ" in b or "ngẫu nhiên" in b for _, b in ten)
    # lấy số liệu từ hồ sơ có sẵn: vẫn theo từng nhóm, không kể người được mời hay từ chối
    hop = VB.mau_so_do_luong("cohort", True, bien_the="khong_ngau_nhien")
    chu = " ".join(h["buoc"] + h["ly_do"] for h in hop).lower()
    assert "tiếp cận" not in chu and "từ chối" not in chu and "hồ sơ" in chu
    assert {h["nhanh"] for h in hop if h["buoc"] == "Đưa vào phân tích"} == {"Can thiệp", "Chứng"}
    so = {"Hồ sơ trong khung chọn mẫu": 500, "Không đủ tiêu chuẩn lựa chọn": 60, "Hồ sơ đủ tiêu chuẩn lựa chọn": 440,
          "Thuộc tiêu chuẩn loại trừ": 40, "Hồ sơ đủ điều kiện nghiên cứu": 400, "Hồ sơ thuộc nhóm can thiệp": 180,
          "Hồ sơ thuộc nhóm chứng": 220, "Không có kết cục ở mốc đánh giá": 10}
    dien = [{**h, "n": str(so.get(h["buoc"], 170 if h["nhanh"] == "Can thiệp" else 210)), "ly_do": ""} for h in hop]
    assert BDC.kiem_so_hoc_luong(dien)["loi"] == []


@pytest.mark.parametrize("ma", sorted(KHP.SO_DO_RIENG))
def test_so_do_rieng_lay_dung_khuon_g6(ma):
    tk, bt, ten = KHP.SO_DO_RIENG[ma]
    hop = VB.mau_so_do_luong(tk, bien_the=bt)
    assert hop and (tk not in ("rct", "cohort", "cross_sectional") or hop != VB.mau_so_do_luong(tk))
    assert re.search(r"STROBE|CONSORT|TREND|Delphi", ten)


# ───────────────────────── chữ in ra ─────────────────────────
@pytest.mark.parametrize("nhan, ten, dv", [("Huyết áp tâm thu (KẾT CỤC CHÍNH)", "Huyết áp tâm thu", ""),
                                           ("Huyết áp tâm thu (mmHg, máy tự tính)", "Huyết áp tâm thu", "mmHg"),
                                           ("Huyết áp tâm thu (mmHg)", "Huyết áp tâm thu", "mmHg")])
def test_loi_dan_nguoi_nhap_lieu_khong_thanh_don_vi(nhan, ten, dv):
    assert KBB._tach_don_vi(nhan) == (ten, dv)


def test_ten_dai_dung_o_ranh_gioi_ve_cau():
    dai = ("Loại người vi phạm tiêu chuẩn chọn hoặc dùng thuốc cấm trong thời gian theo dõi; chỉ giữ người có đủ các "
           "lần khám theo lịch đã định trong đề cương và không đổi nhóm điều trị giữa chừng vì bất kỳ lý do nào khác")
    assert KBB._cat_ranh_gioi_ve(dai, 150) == dai.split(";")[0]
    assert KBB._cat_ranh_gioi_ve("Ngắn thì giữ nguyên") == "Ngắn thì giữ nguyên"
    ngoac = f"Điểm chất lượng giấc ngủ của người tham gia trong bốn tuần ({'; '.join(f'mặt {i}' for i in range(40))})"
    assert KBB._cat_ranh_gioi_ve(ngoac) == ngoac.split(" (")[0]  # không dừng ở dấu trong ngoặc
    lien = "x" * 210  # không có ranh giới nào ⇒ giữ nguyên, không cắt giữa từ
    assert KBB._cat_ranh_gioi_ve(lien) == lien


def test_nhom_tham_chieu_theo_ma_khong_va_buoc_tang_theo_diem_phan_tram():
    assert KBB._muc_theo_tham_chieu(CHUNG["nhom"])[0] == ("0", "Chăm sóc thường quy")
    assert KBB._cot_nhom(_nc("rct", []), "nhom", ("a", "b"))[0].startswith("Nhóm chăm sóc thường quy")
    b = _b("tl_tuan_thu", "Tỷ lệ ngày dùng thuốc", don_vi="%")
    assert KBB._buoc_tang(b, {"group": "tl_tuan_thu", "don_vi_phoi_nhiem": 10}, "tl_tuan_thu") == \
        "mỗi 10 điểm % tăng thêm"


def test_ten_muc_phan_tich_them_chi_neu_loai_co_that():
    nn, dn = _pt("nhom_con", "NN1", "Nam", outcome="dat_mt"), _pt("do_nhay", "DN1", "Ca đủ dữ liệu", outcome="dat_mt")
    for pt, ten in (([nn], "phân tích nhóm nhỏ"), ([dn], "phân tích độ nhạy"),
                    ([nn, dn], "phân tích nhóm nhỏ và phân tích độ nhạy")):
        nc = _nc("cohort", [_mt("dat_mt", "ket_cuc_chinh")], [_pt(outcome="dat_mt", outcome_type="binary"), *pt])
        assert KBB._ten_phan_tich_them(nc) == ten
        assert KBB._khung_nhom_nho_do_nhay(nc)[0].ten == f"Kết quả {ten}"


def test_bang_do_nhay_theo_dung_uoc_luong_cua_ho():
    chinh = _pt(loai_dac_thu="chuoi_thoi_gian", outcome="ha_tt")
    dn = _pt("do_nhay", "DN1", "Bỏ tháng đầu", loai_dac_thu="chuoi_thoi_gian", outcome="ha_tt")
    nc = _nc("cohort", [_mt("ha_tt", "ket_cuc_chinh")], [chinh, dn])
    assert KBB._khung_nhom_nho_do_nhay(nc)[0].cot == [
        "Phân tích", "Loại", "Số điểm thời gian", "Thay đổi mức (KTC 95%)", "Thay đổi độ dốc (KTC 95%)",
        "So với phân tích chính"]
    nc.phan_tich[1] = _pt("do_nhay", "DN1", "Hồi quy tuyến tính", outcome="ha_tt", outcome_type="continuous")
    assert any("Ước lượng" in c for c in KBB._khung_nhom_nho_do_nhay(nc)[0].cot)  # khác họ ⇒ cột chung


def test_ghi_chu_chi_tro_cot_gan_da_tri_khi_co_cot_do():
    nc = _nc("rct", [_mt("dat_mt", "ket_cuc_chinh")], [_pt(outcome="dat_mt", outcome_type="binary"),
                                                       _pt("do_nhay", "DN1", "Ca đủ dữ liệu", outcome="dat_mt")])
    cau = "gán đa trị (dữ liệu thiếu) trình bày ở cột cuối bảng mô hình"
    assert cau not in _tron(KBB._khung_nhom_nho_do_nhay(nc)) and cau in _tron(KBB._khung_nhom_nho_do_nhay(nc, True))
    assert cau not in "\n".join(_tron(m.khung) for m in KBB.dung_khung(nc))


def test_loi_thay_hinh_cua_so_do_khong_co_truc_chung():
    kh = KBB.Khung("hinh", "Sơ đồ", dac_ta={"kieu": "so_do", "buoc": [], "tach": [["Ca bệnh\n(n = …)", "Phân tích"],
                                                                               ["Nhóm chứng", "Phân tích"]]})
    assert KBB._mo_ta_hinh(kh) == "sơ đồ các bước Ca bệnh → Phân tích; Nhóm chứng → Phân tích."


def test_bang_ty_le_noi_ro_muc_duoc_dem():
    """«Giới | n/N» không cho biết tỷ lệ của nam hay của nữ."""
    nc = _nc("cross_sectional", [_mt("gioi", "ket_cuc_chinh", "giới"), _mt("dat_mt", "ket_cuc_phu", "đạt mục tiêu")],
             mt=("Mô tả tỷ lệ",))
    hang = _hang(k for k in _muc_tieu(nc) if k.loai == "bang")
    assert "Giới: nam" in hang and "Đạt mục tiêu:" not in hang


def test_k9_chi_coi_them_bien_dau_o_la_hang_giu_cho():
    """«Mô hình có thêm biến tuổi» là tên phân tích thật; «Thêm biến…» đứng đầu ô mới là hàng giữ chỗ."""
    assert KBB._O_GIU_CHO.search("Thêm biến khác") and KBB._O_GIU_CHO.search("…")
    assert not KBB._O_GIU_CHO.search("Mô hình có thêm biến tuổi")


@pytest.mark.parametrize("vt", ["SHR", "IRR", "SMR", "IVW", "ICER", "NMB", "SMD"])
def test_chu_viet_tat_cua_ho_co_nghia_va_duoc_k9_kiem(vt):
    assert KBB.CHU_VIET_TAT[vt] and vt in KBB._VIET_TAT_KIEM


def test_ve_duoc_hinh_khung_truc_va_khong_in_vach_gia(tmp_path):
    """Trục chưa biết thang thì không in vạch 0–1 giả; vạch tham chiếu và tên mốc vẫn có."""
    matplotlib = pytest.importorskip("matplotlib")
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt  # noqa: PLC0415

    kh = KHP._truc("Đường", 1, [], "mô tả", chu_giai=["A", "B"], truc_x="Tháng", truc_y="Điểm",
                   vach_doc=[[0.5, "Can thiệp"]])
    fig = KBB._ve_khung_truc(plt, kh.dac_ta)
    ax = fig.axes[0]
    assert list(ax.get_xticks()) == [] and list(ax.get_yticks()) == [] and ax.get_xlabel() == "Tháng"
    assert [t.get_text() for t in ax.texts] == ["Can thiệp"]
    plt.close(fig)
    kh.dac_ta["vach_x"] = ["Tháng 0", "Tháng 6"]
    fig = KBB._ve_khung_truc(plt, kh.dac_ta)
    assert [t.get_text().replace("\n", " ") for t in fig.axes[0].get_xticklabels()] == ["Tháng 0", "Tháng 6"]
    plt.close(fig)
    dich = KBB.ve_hinh(kh, tmp_path / "h.png")
    assert Path(dich).is_file() and Path(dich).stat().st_size > 2000


# ───────────────────────── chương dự kiến tự đủ mục «kế hoạch» của STROBE ─────────────────────────
#: (27/12/2026) dựng trọn 50 đề cương diễn tập thì chín thiết kế đổi khung là mất mục chuẩn: chữ của mục nằm ở khung cũ
MUC_KE_HOACH = ("14a", "14b", "14c", "15", "16a")


def _chuong(nc) -> str:
    dong, _loi = KBB.ve_chuong(KBB.dung_khung(nc), 5, None, False)
    return "# 1. ĐẶT VẤN ĐỀ\n\nPhân tích các yếu tố liên quan.\n\n" + "\n".join(dong)


def _thieu_strobe(nc, muc=MUC_KE_HOACH) -> list:
    md = _chuong(nc)
    phan = KCM.tach_phan(md)
    return [f"{m.ma}: {r.thieu}" for m in KCM._muc_strobe(nc.thiet_ke) if m.ma in muc
            for r in [KCM.cham_muc(m, md, phan)] if r.trang_thai == "thieu"]


@pytest.mark.parametrize("tk", ["cohort", "case_control", "cross_sectional"])
@pytest.mark.parametrize("kc, loai", [("ha_tt", "continuous"), ("dat_mt", "binary")])
@pytest.mark.parametrize("co_tg", [False, True])
@pytest.mark.parametrize("co_dac_ta", [False, True])
def test_chuong_du_kien_du_muc_strobe_o_moi_to_hop(tk, kc, loai, co_tg, co_dac_ta):
    mt = [NHOM, _mt(kc, "ket_cuc_chinh", "kết cục chính"), HB]
    mt += [_mt("thang_td", "thoi_gian", "thời gian theo dõi")] if co_tg else []
    pt = [_pt(outcome=kc, group="nhom", covariates=["tuoi"], outcome_type=loai)] if co_dac_ta else []
    assert not _thieu_strobe(_nc(tk, mt, pt))


@pytest.mark.parametrize("loai, tk, ts", [
    ("diem_xu_huong", "cohort", dict(outcome="dat_mt", nhom="nhom", covariates=["tuoi"], kieu_ket_cuc="nhi_phan")),
    ("diem_xu_huong", "cohort", dict(outcome="ha_tt", nhom="nhom", covariates=["tuoi"])),
    ("sccs", "cohort", dict(quan_sat="thang_td", bien_co="so_dot", phoi_nhiem="tuoi")),
    ("chuoi_thoi_gian", "cohort", dict(outcome="ha_tt", thoi_diem="thang_td", sau_can_thiep="nhom")),
    ("do_lap", "cohort", dict(outcome="ha_tt", nhom="nhom", cot_lan_do=["ha_tt"])),
    ("do_lap", "cohort", dict(outcome="ha_tt", cot_lan_do=["ha_tt"])),
    ("nhi_thuc_am", "cohort", dict(outcome="so_dot", nhom="nhom", offset="thang_td")),
    ("ca_thuan_tap", "cohort", dict(time="thang_td", event="co_bc", nhom="nhom")),
    ("canh_tranh", "cohort", dict(thoi_gian="thang_td", bien_co="co_bc", nhom="nhom")),
    ("di_truyen", "case_control", dict(nhom="nhom", kieu_gen="gioi")),
    ("mr", "cross_sectional", {}),
    ("sinh_thai", "cross_sectional", dict(outcome="so_dot", phoi_nhiem="tuoi")),
], ids=["dxh-nhi-phan", "dxh-so-do", "sccs", "its", "do-lap", "do-lap-mot-nhom", "nhi-thuc-am", "ca-thuan-tap",
        "canh-tranh", "di-truyen", "mr", "sinh-thai"])
def test_khung_cua_ho_giu_du_muc_strobe(loai, tk, ts):
    """Mỗi họ có khung riêng vẫn phải tự mang đủ các mục «kế hoạch» của STROBE. Phép thử này từng chỉ hỏi những mục đã
    biết là thiếu: chuỗi thời gian và đo lặp thiếu mục 14c mà vẫn xanh, vì kịch bản gốc có chữ «thời gian theo dõi» ở
    kế hoạch phân tích; đề tài cải tiến chất lượng không có câu ấy nên đỏ ở lượt trọn vòng."""
    mt = [NHOM, _mt("ha_tt", "ket_cuc_chinh", "huyết áp tâm thu"), HB, _mt("gioi", "mo_ta", "giới")]
    assert not _thieu_strobe(_nc(tk, mt, [_pt(loai_dac_thu=loai, **ts)]))


def test_k17_nhan_kieu_gen_la_muc_phoi_nhiem_cua_benh_chung():
    """STREGA 2009 mục 15: nghiên cứu di truyền báo số người theo kiểu gen. Chương không có chữ «phơi nhiễm» vẫn đạt nhờ
    kiểu gen; bỏ cả kiểu gen thì thiếu."""
    nc = _nc("case_control", [NHOM, HB], [_pt(loai_dac_thu="di_truyen", nhom="nhom", kieu_gen="gioi")])
    m15 = next(m for m in KCM._muc_strobe("case_control") if m.ma == "15")
    md = _chuong(nc).replace("phơi nhiễm", "yếu tố")
    assert KCM.cham_muc(m15, md, KCM.tach_phan(md)).trang_thai == "dat"
    bo = re.sub(r"kiểu gen|alen", "yếu tố", md, flags=re.I)
    assert KCM.cham_muc(m15, bo, KCM.tach_phan(bo)).trang_thai == "thieu"


def test_thuan_tap_ket_cuc_so_do_co_bang_theo_doi_va_so_tom_tat():
    """Kết cục là số đo: không có «số biến cố, nguy cơ tích luỹ»; bảng nêu số người đo được, thời gian theo dõi và số
    tóm tắt của kết cục."""
    nc = _nc("cohort", [NHOM, _mt("ha_tt", "ket_cuc_chinh", "huyết áp tâm thu"), HB,
                        _mt("thang_td", "thoi_gian", "thời gian theo dõi")])
    b = KBB._bang_bien_co(nc)
    assert b.ten.startswith("Thời gian theo dõi và huyết áp tâm thu") and "biến cố" not in _tron([b])
    assert b.cot[2] == "Số người đo được kết cục" and "Thời gian theo dõi (tháng), trung vị [KTPV]" in b.cot
    nc.bien.pop("thang_td")  # mốc đánh giá cố định, không có biến thời gian
    khong_tg = KBB._bang_bien_co(nc)
    assert "như nhau ở mọi người" in " ".join(khong_tg.ghi_chu) and len(khong_tg.cot) == len(b.cot) - 1


@pytest.mark.parametrize("co_dac_ta", [False, True])
def test_ket_cuc_so_do_dung_hieu_so_va_moc_tham_chieu_0(co_dac_ta):
    """Nhóm tham chiếu của hiệu số là 0, không phải 1; «mỗi năm tăng thêm» không có trung bình của kết cục."""
    mt = [NHOM, _mt("ha_tt", "ket_cuc_chinh", "huyết áp tâm thu"), HB]
    pt = [_pt(outcome="ha_tt", group="nhom", covariates=["tuoi"], outcome_type="continuous")] if co_dac_ta else []
    kh = _muc_tieu(_nc("cohort", mt, pt, mt=("Phân tích các yếu tố liên quan đến huyết áp",)))
    chu = _tron(kh)
    assert "MD thô (KTC 95%)" in chu and "MD hiệu chỉnh (KTC 95%)" in chu and "OR" not in chu
    assert "0 (nhóm tham chiếu)" in chu and "1 (nhóm tham chiếu)" not in chu
    tuoi = next(d for d in kh[0].dong if d[1] == "mỗi năm tăng thêm")
    assert tuoi[2] == "—"


def test_chua_co_dac_ta_thi_ket_cuc_dem_dung_irr():
    mt = [NHOM, _mt("so_dot", "ket_cuc_chinh", "số đợt cấp"), HB]
    kh = _muc_tieu(_nc("cohort", mt, mt=("Phân tích các yếu tố liên quan đến số đợt cấp",)))
    assert "IRR thô (KTC 95%)" in _cot(kh) and "1 (nhóm tham chiếu)" in _hang(kh) and "OR" not in _tron(kh)


def test_ghi_chu_kaplan_meier_khong_bi_doc_thanh_con_so():
    """«= 1 − ước lượng…» đứng giữa câu bị K8 đọc thành một con số kết quả viết sẵn."""
    pt = [_pt(time="thang_td", event="co_bc", group="nhom", covariates=["tuoi"])]
    ds = [_nc(tk, [NHOM, _mt("thang_td", "ket_cuc_chinh", "nhập viện vì suy tim"), _mt("co_bc", "su_kien"), HB], pt)
          for tk in ("cohort", "rct")]
    for nc in ds:
        md = _chuong(nc)
        assert "Kaplan–Meier" in md and not re.search(r"=\s*1\s*[−-]", md)
        assert not KDC.loi_k8(md)


# ───────────────────────── câu hỏi của tổng quan ─────────────────────────
CAU_HOI_PCC = ("# 2. MỤC TIÊU NGHIÊN CỨU\n\nDân số (Population) là người lớn đái tháo đường típ 2; khái niệm (Concept) "
               "là cách đo tuân thủ điều trị; bối cảnh (Context) là chăm sóc ban đầu. Kết cục của các nghiên cứu được "
               "mô tả theo thuốc đang dùng.\n")


def _muc(chuan, ma, md, bien_the=None):
    m = next(x for x in KCM.danh_sach_muc(chuan, "systematic_review", bien_the) if x.ma == ma)
    return KCM.khong_ap_dung_theo_bien_the(m, bien_the) or KCM.cham_muc(m, md, KCM.tach_phan(md))


def test_tong_quan_pham_vi_hoi_theo_pcc_khong_doi_nhom_so_sanh():
    """Tổng quan phạm vi đặt câu hỏi theo dân số, khái niệm, bối cảnh: mục 7 của PRISMA-P nhường cho mục 4 của
    PRISMA-ScR, và mục 4 đó vẫn được chấm."""
    assert _muc("PRISMA-P 2015", "7", CAU_HOI_PCC, "scoping_review").trang_thai == "khong_ap_dung"
    assert _muc("PRISMA-P 2015", "7", CAU_HOI_PCC).trang_thai == "thieu"
    assert _muc("PRISMA-ScR 2018", "4", CAU_HOI_PCC, "scoping_review").trang_thai == "dat"
    bo = CAU_HOI_PCC.replace("khái niệm (Concept) là", "việc cần xem là")
    assert _muc("PRISMA-ScR 2018", "4", bo, "scoping_review").trang_thai == "thieu"


def test_nhom_chung_la_ten_nhom_so_sanh():
    co = ("# 2. MỤC TIÊU NGHIÊN CỨU\n\nỞ người lớn đái tháo đường típ 2, thuốc mới làm giảm nhập viện vì suy tim ở "
          "nhóm dùng thuốc hơn nhóm chứng không?\n")
    assert _muc("PRISMA-P 2015", "7", co).trang_thai == "dat"
    assert _muc("PRISMA-P 2015", "7", co.replace(" hơn nhóm chứng", "")).trang_thai == "thieu"


@pytest.mark.parametrize("cau, dat", [
    ("Huyết áp tâm thu — nhóm chăm sóc thường quy: n = 57, trung bình 138,4 (SD 12,1); nhóm nhắn tin: n = 60, trung "
     "bình 131,2 (SD 11,8).", True),
    ("Số đợt cấp — nhóm A: n = 40, trung vị 2 [1–3]; nhóm B: n = 41, trung vị 1 [0–2].", True),
    ("Có 117 người đủ dữ liệu; nhóm chăm sóc thường quy n = 57, nhóm nhắn tin n = 60.", False)])
def test_ban_thao_thuan_tap_nhan_so_tom_tat_cua_ket_cuc_so_do(cau, dat):
    assert bool(re.search(TBT.BIEN_CO_CO_SO, cau, re.I | re.M)) is dat
