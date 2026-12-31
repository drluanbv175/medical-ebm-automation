# -*- coding: utf-8 -*-
"""Các điểm người chấm độc lập tìm ra khi đọc ba bản đề cương nộp Hội đồng, gói G2 và SAP (30/12/2026).

Mỗi phép thử giữ một điểm; hồ sơ dựng trong tmp_path hoặc gọi hàm trực tiếp, không cần hồ sơ đề tài nào."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

GOC = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(GOC / "tools"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import do_tong_quan_de_cuong as DTQ  # noqa: E402
import doi_chieu_ho_so_g2 as DHS  # noqa: E402
import g1_quality_gate as G1Q  # noqa: E402
import khung_bieu_bang as KBB  # noqa: E402
import khuon_de_cuong_bvqy175 as KDC  # noqa: E402
import kiem_de_cuong_nop_hoi_dong as KDN  # noqa: E402
import research_study_spec as RS  # noqa: E402
import run_g2_auto as G2A  # noqa: E402
import run_g4_auto as G4A  # noqa: E402
import run_g10_assemble as G10A  # noqa: E402
import sinh_de_cuong_nop_hoi_dong as SDC  # noqa: E402
from test_khung_bieu_bang_20261119 import _ngu_canh  # noqa: E402
from test_sinh_de_cuong_dat_k17_20261121 import _nguon  # noqa: E402
from test_sinh_de_cuong_nop_hoi_dong_20261116 import MA  # noqa: E402


# ───────────────────────────── khuôn đề cương: tham chiếu mục của phiếu đồng ý, năm bìa
@pytest.mark.parametrize("cau", ["nguồn tài trợ: mục 4b", "phân nhóm ngẫu nhiên (mục 2b)", "NGOẠI LỆ ở mục 5b"])
def test_1_muc_co_chu_cai_cua_phieu_dong_y_khong_bi_danh_so_lai(cau):
    assert not KDC._DS_MUC_RE.search(cau) and not KDC._THAM_CHIEU_MUC_RE.search(cau)


def test_1_muc_so_cua_de_cuong_van_duoc_doi():
    assert KDC._DS_MUC_RE.search("xem mục 4.3").group(2) == "4.3"
    assert KDC._PHU_LUC_PHIEU_RE.search("PHỤ LỤC B. PHIẾU ĐỒNG Ý THAM GIA NGHIÊN CỨU")


# ───────────────────────────── cỡ mẫu
def _g3(**kw):
    return {"n_per_group": 87, "n_total": 174, "formula_used": "Two-proportion. Đã áp hiệu chỉnh liên tục Fleiss", **kw}


def test_3_cong_thuc_in_ra_tinh_lai_dung_so_cua_g3(tmp_path):
    from math import ceil, sqrt
    from statistics import NormalDist

    n = SimpleNamespace(g3={}, meta={}, thiet_ke="rct")
    chu = SDC._cong_thuc_hai_ty_le(n, _g3())
    assert "p̄ = (p₁ + p₂)/2" in chu and "hiệu chỉnh liên tục theo Fleiss" in chu
    z = NormalDist().inv_cdf
    p1, p2 = 0.70, 0.48
    pb = (p1 + p2) / 2
    n0 = ((z(0.975) * sqrt(2 * pb * (1 - pb)) + z(0.8) * sqrt(p1 * (1 - p1) + p2 * (1 - p2))) / (p1 - p2)) ** 2
    assert ceil(n0) == 78  # công thức chưa hiệu chỉnh: số Hội đồng tính ra trước đây
    assert ceil(n0 / 4 * (1 + sqrt(1 + 4 / (n0 * (p1 - p2)))) ** 2) == 87
    assert "Fleiss" not in SDC._cong_thuc_hai_ty_le(n, _g3(formula_used="Two-proportion"))


def test_3_boi_canh_cua_con_so_bo_loi_ghi_cua_nguoi_tra():
    assert SDC._boi_canh_nguon("tỷ lệ đạt đích 70% so với 48% sau 3 tháng ⇒ RR ≈ 1,46") == (
        "tỷ lệ đạt đích 70% so với 48% sau 3 tháng")
    assert SDC._boi_canh_nguon("ghi chú không có số") == ""


def test_2_ty_le_nen_do_nhom_nghien_cuu_gia_dinh_khong_gan_cho_bai_bao(tmp_path):
    n = _nguon(tmp_path, "cohort")
    n.g3["p0_source"] = "Giả định — chưa có số liệu tại cơ sở"
    van = SDC.doan_co_mau(n)[0]
    assert "48% (giả định của nhóm nghiên cứu, chưa có số liệu tại cơ sở)" in van
    assert "tỷ số này dựa trên TRIAL" in van and "cả hai số" not in van


def test_25_du_tru_dung_ly_do_cua_thiet_ke(tmp_path):
    n = _nguon(tmp_path, "cohort", g2={"recruitment_mode": "RETROSPECTIVE_SECONDARY_DATA"})
    assert "20% hồ sơ thiếu dữ liệu" in SDC.doan_co_mau(n)[0]


def test_18_nam_tren_bia_la_nam_cua_phien_ban(tmp_path):
    n = _nguon(tmp_path, "cohort", g1={"study_period": "2020-01 đến 2025-12"})
    van = KDC.chuyen(SDC.dung_de_cuong(n)).md
    phien_ban = re.search(r"Phiên bản đề cương:[^\n]*?(20\d{2})", van)
    nam = set(KDN._DIA_DANH_NAM_RE.findall(van))
    assert nam and "2020" not in nam and (not phien_ban or nam == {phien_ban.group(1)})


# ───────────────────────────── trích dẫn và tổng quan
def test_16_cau_tim_o_so_dang_ky_khong_mang_the_truong_cua_pubmed(tmp_path):
    n = _nguon(tmp_path, "cohort")
    n.cps["G0"] = {**(n.cps.get("G0") or {}), "registry_check": {
        "checked": True, "n_trials": 3, "query": "(hypertension[MeSH] OR SMS[tiab])", "checked_at": "2026-11-15"}}
    hang = next(h for h in SDC.hang_tim_kiem(n) if "ClinicalTrials.gov" in h)
    assert "`(hypertension OR SMS)`" in hang


def test_22_du_lieu_ho_so_co_san_theo_ca_record(tmp_path):
    n = _nguon(tmp_path, "cohort", g2={"recruitment_mode": "RETROSPECTIVE_SECONDARY_DATA"})
    assert "cùng phần mở rộng RECORD" in SDC.dung_de_cuong(n)
    assert "phần mở rộng RECORD" not in SDC.dung_de_cuong(_nguon(tmp_path / "b", "cohort"))


def test_23_hai_pmid_trong_mot_ngoac_deu_duoc_danh_so():
    md = {"11111111": {"title": "a", "authors": "A"}, "22222222": {"title": "b", "authors": "B"}}
    td = SDC.TrichDan(md, {"11111111", "22222222"})
    van = td.thay("Nguy cơ tăng (PMID 11111111, 22222222).")
    assert set(td.thu_tu) == {"11111111", "22222222"} and "22222222" not in van


@pytest.mark.parametrize("ten,loai", [
    ("Vertebral fracture efficacy during risedronate therapy in patients using proton pump inhibitors",
     "Nghiên cứu khác"),
    ("Proton pump inhibitors and risk of fractures: a meta-analysis", "Tổng quan hệ thống/phân tích gộp")])
def test_17_bai_gan_nhan_meta_analysis_ma_ten_khong_noi_tong_hop(ten, loai):
    n = SimpleNamespace(td=SimpleNamespace(md={"21365461": {"title": ten}}), g0raw={"sr_ma": [{"pmid": "21365461"}]})
    assert SDC._loai_bai(n, "21365461") == loai


def _tong_hop(tmp_path, **kw):
    n = _nguon(tmp_path, "cohort")
    th = {"cach_doc": "Sàng lọc theo tiêu đề", "tong_hop": "",
          "sang_loc": [{"pmid": "11111111", "lien_quan": "truc_tiep"}], **kw}
    (n.out / f"G0_TONG_HOP_BANG_CHUNG_{MA}.json").write_text(
        json.dumps(th, ensure_ascii=False), encoding="utf-8", newline="\n")
    return "\n".join(SDC.cau_bang_chung_g0(SDC.Nguon(n.out, MA)))


def test_13_khong_khai_da_doc_tom_tat_khi_chi_doc_tieu_de(tmp_path):
    van = _tong_hop(tmp_path)
    assert "theo tiêu đề, chưa đọc tóm tắt," in van and "tiêu đề và tóm tắt" not in van


def test_14_cau_chi_ke_ma_so_khong_vao_tong_quan(tmp_path):
    assert "tiêu biểu" not in _tong_hop(tmp_path, tong_hop="Bài trực tiếp tiêu biểu: PMID 11111111.")


def test_28_tai_lieu_cho_loai_nghien_cuu_khac_khong_duoc_gan_va_khong_de_lai_so_thua():
    md = {"1": {"title": "Controlling bias in randomized trials"}, "2": {"title": "Sample size basics"},
          "3": {"title": "Guidelines for the Content of Statistical Analysis Plans in Clinical Trials"}}
    so = []

    class TD:
        def __init__(self):
            self.md = md

        def so(self, p):
            so.append(p)
            return len(so)
    n = SimpleNamespace(pp_con_lai=["1", "2", "3"], td=TD(), thiet_ke="cohort", g1={}, meta={})
    van = " ".join(SDC._cau_phuong_phap_hoc(n))
    assert so == ["2", "3"] and "randomized trials" not in van and "các mục không riêng cho thử nghiệm" in van


# ───────────────────────────── câu của đề cương khớp với đề tài
def test_24_de_tai_mo_ta_khong_noi_ung_ho_gia_thuyet():
    n = SimpleNamespace(thiet_ke="cross_sectional", g3={"hypothesis_type": "descriptive_precision"})
    assert "giả thuyết" not in SDC.cam_ket_cong_bo_moi_ket_qua(n, [])[0]
    n = SimpleNamespace(thiet_ke="rct", g3={"hypothesis_type": "superiority"})
    assert "ủng hộ giả thuyết" in SDC.cam_ket_cong_bo_moi_ket_qua(n, [])[0]


def test_29_so_do_cac_buoc_khong_phai_tien_do():
    assert SDC._tien_do("Sàng lọc → ngẫu nhiên hoá → can thiệp 6 tháng") == [f"- Tiến độ: {SDC.CHAM}"]
    assert any("| chuẩn bị" in d.lower() for d in SDC._tien_do("chuẩn bị 2 tháng; thu thập 6 tháng"))


def test_33_loi_may_thanh_loi_nguoi_doc_hieu():
    van = SDC.lam_sach("khoá dữ liệu có manifest SHA-256; thử phục hồi và kiểm checksum")
    assert "manifest" not in van and "checksum" not in van and "mã băm" not in van


def test_35_mot_nghia_mot_chu_viet_tat():
    assert SDC.lam_sach("trung bình ± SD hoặc trung vị [IQR]") == "trung bình ± ĐLC hoặc trung vị [KTPV]"
    assert {"TB", "ĐLC", "KTPV"} <= set(SDC._VIET_TAT)


KE_HOACH = """## 1. Định nghĩa biến cố bất lợi

Mọi biến cố.

## 2. Mốc và quy trình báo cáo an toàn

Biến cố nghiêm trọng: báo chủ nhiệm trong 24 giờ.

## 5. Biểu mẫu ghi nhận biến cố bất lợi

{o5}
"""


def test_19_de_cuong_neu_moc_bao_cao_va_bieu_mau_cua_ke_hoach_an_toan(tmp_path):
    n = _nguon(tmp_path, "rct")
    p = n.out / f"G2_SAFETY_PLAN_{MA}.md"
    p.write_text(KE_HOACH.format(o5="Phiếu biến cố bất lợi của nghiên cứu."), encoding="utf-8", newline="\n")
    van = "\n".join(SDC.dao_duc(n))
    assert "- Báo cáo an toàn: Biến cố nghiêm trọng: báo chủ nhiệm trong 24 giờ." in van
    assert "- Biểu mẫu ghi nhận biến cố bất lợi: Phiếu biến cố" in van
    p.write_text(KE_HOACH.format(o5="[CẦN — biểu mẫu]"), encoding="utf-8", newline="\n")
    assert DHS.muc_an_toan_g2(n.out, MA, 5) == "" and "Biểu mẫu ghi nhận" not in "\n".join(SDC.dao_duc(n))


# ───────────────────────────── G1, SAP
@pytest.mark.parametrize("xen,co", [("Tử vong trước gãy xương: biến cố cạnh tranh", True),
                                    ("Không áp dụng (một lần đo)", False), ("", False), (None, False)])
def test_6_bien_co_xen_ngang_da_khai_khong_mat_o_sap(xen, co):
    dong = G4A._dong_xen_ngang({"intercurrent_events_strategy": xen}, "Hồi quy Poisson")
    assert bool(dong) is co
    if co:
        assert xen in dong[0] and "[CẦN THỐNG KÊ VIÊN" in dong[1]
        assert len(G4A._dong_xen_ngang({"intercurrent_events_strategy": xen}, "Mô hình Fine–Gray, cạnh tranh")) == 1


def _sap(design, khung=None, **kw):
    return G4A.generate("S", "Chủ đề", design, design, "STROBE", 300, 0.05, 0.8, 1.5, "RR", "2026-12-30",
                        khung=khung, **kw)


def test_6_dong_xen_ngang_nam_ngoai_muc_4_nen_khong_doi_ho_mo_hinh():
    import hop_dong_sap as HD

    est = {"intercurrent_events_strategy": "Tử vong trước kết cục: biến cố cạnh tranh"}
    co, khong = _sap("cohort", estimand=est), _sap("cohort")
    assert "Tử vong trước kết cục" in co

    def muc4(s):
        return re.search(r"### §4.*?(?=### §5)", s, re.S).group(0)
    assert muc4(co) == muc4(khong) and HD.ho_mo_hinh(muc4(co)) == HD.ho_mo_hinh(muc4(khong))


def test_6_g1_in_loi_khai_cua_de_tai_quan_sat():
    nguon = Path(G1Q.__file__).read_text(encoding="utf-8")
    assert "Biến cố xen ngang và cách xử lý đã khai" in nguon


def test_9_mo_hinh_gan_co_hiep_bien_va_bien_phan_nhom():
    vt = {"ket_cuc": "kq", "phan_tang": ["gioi"], "mo_ta": ["ghi_chu", "bmi"]}
    assert G4A._bien_gan(vt, ["nhom", "tuoi"], {}) == ["kq", "nhom", "tuoi", "gioi"]
    vt = {"ket_cuc": "kq", "phan_tang": [], "mo_ta": ["tuoi", "ghi_chu"]}
    assert G4A._bien_gan(vt, [], {"tuoi": "lien_tuc", "ghi_chu": "van_ban"}) == ["kq", "tuoi"]


def test_9_gioi_co_trong_bo_bien_thi_vao_mo_hinh_gan(tmp_path):
    assert G4A._bien_gioi(tmp_path) == ""
    (tmp_path / "_bo-bien-rieng.csv").write_text(
        "Variable / Field Name,Field Label\nso_gioi_thieu,Giới thiệu từ khoa khác\ngioi,Giới\n",
        encoding="utf-8", newline="\n")
    assert G4A._bien_gioi(tmp_path) == "gioi"
    assert G4A._bien_gan({"ket_cuc": "kq"}, ["nhom"], {}, "gioi") == ["kq", "nhom", "gioi"]
    assert G4A._bien_gan({"ket_cuc": "kq"}, ["gioi"], {}, "gioi") == ["kq", "gioi"]


def test_9_sap_nhac_them_bien_phan_nhom_o_muc_7():
    van = _sap("cohort", {"bien_imputation": ["kq", "tuoi"]})
    assert "`kq`, `tuoi`" in van and "biến của phân tích nhóm nhỏ ở mục 7" in van


def test_sap_neu_se_lam_gi_khi_khong_tuyen_tinh():
    van = _sap("cohort", {"bien_lien_tuc_mo_hinh": ["tuoi"]})
    dong = next(d for d in van.splitlines() if "Khi giả định tuyến tính không đạt" in d)
    assert "`tuoi`" in dong and "đường cong bậc ba hạn chế" in dong and "không đổi mô hình chính" in dong
    assert "Khi giả định tuyến tính không đạt" not in _sap("cohort", {"bien_lien_tuc_mo_hinh": []})


# ───────────────────────────── khung bảng và sơ đồ
def _thuan_tap(**bien):
    nc = _ngu_canh("cohort")
    nc.bien["tg"] = KBB.Bien("tg", "Thời gian theo dõi", "lien_tuc", [], "tháng")
    nc.bien.update(bien)
    return nc


def test_7_khong_hua_ty_suat_khi_khong_biet_bien_co_xay_ra_luc_nao():
    cot = KBB._bang_bien_co(_thuan_tap()).cot
    assert not any("Tỷ suất" in c for c in cot)
    cot = KBB._bang_bien_co(_thuan_tap(ngay=KBB.Bien("ngay", "Ngày xảy ra biến cố", "ngay"))).cot
    assert any("Tỷ suất" in c for c in cot)


def test_8_bang_dac_diem_co_gioi_du_ma_tran_khong_giao_vai():
    nc = _thuan_tap()
    nc.ma_tran = [r for r in nc.ma_tran if r["bien"] != "gioi"]
    ten = [b for b, _ in KBB._bien_nen(nc)]
    assert ten[:2] == ["tuoi", "gioi"]


def test_27_tuoi_gioi_khong_phai_ket_qua_cua_muc_tieu_mo_ta():
    nc = _ngu_canh("cross_sectional")
    nc.muc_tieu = ["Xác định tỷ lệ kiểm soát huyết áp"]
    nc.ma_tran = [nc.ma_tran[0]] + [
        {"muc_tieu": "1", "khai_niem": k, "vai_tro": "mo_ta", "bien": b, "kieu": nc.bien[b].kieu}
        for k, b in (("tuổi", "tuoi"), ("giới", "gioi"), ("đái tháo đường", "dtd"))]
    nc.phan_tich = []
    chu = json.dumps([k.dong for k in KBB._khung_muc_tieu(nc, 1, nc.muc_tieu[0]) if k.loai == "bang"],
                     ensure_ascii=False)
    assert "Kiểm soát huyết áp" in chu and "Đái tháo đường" in chu and "Tuổi" not in chu and "Giới" not in chu
    assert {b for b, _ in KBB._bien_nen(nc)} == {"tuoi", "gioi"}


def test_10_thieu_ket_cuc_khong_la_ly_do_loai_khi_gan_da_tri():
    nc = _ngu_canh("cohort")
    thuong = json.dumps(KBB._so_do(nc).dac_ta, ensure_ascii=False)
    nc.gan_da_tri = True
    k = KBB._so_do(nc)
    assert "gán đa trị" not in thuong and "được gán đa trị và vẫn được phân tích" in json.dumps(
        k.dac_ta, ensure_ascii=False)
    ly_do = next(g for g in k.ghi_chu if g.startswith(KBB.GHI_LY_DO_LOAI))
    assert "thiếu" not in ly_do.lower() or "kết cục chính" not in ly_do


def test_31_hang_ngung_can_thiep_chi_khi_phieu_co_ghi():
    nc = _ngu_canh("rct")
    assert KBB._hang_ton_hai_mac_dinh(nc) == ("Biến cố bất lợi nghiêm trọng",)
    nc.bien["ngung"] = KBB.Bien("ngung", "Ngừng can thiệp vì biến cố", "nhi_phan")
    assert len(KBB._hang_ton_hai_mac_dinh(nc)) == 2


# ───────────────────────────── gói G2
def test_20_phieu_dong_y_khong_in_rui_ro_cua_nghien_cuu_va_chu_viet_tat():
    ra = G2A.rui_ro_cho_nguoi_tham_gia(G2A.RISK_PROFILES["rct"]["risks"] + [
        ("Hiểu nhầm can thiệp", "Thấp", "Nhẹ", "ICF nói rõ NTG vẫn được khám; NTG dừng được")])
    chu = json.dumps(ra, ensure_ascii=False)
    assert "NTG" not in chu and "Phiếu này nói rõ anh/chị vẫn được khám; anh/chị dừng được" in chu
    assert not any(G2A._RUI_RO_CUA_NGHIEN_CUU.match(r[0]) for r in ra)


def _phieu(design, **g1):
    from test_g2_coi_quan_tri_du_lieu_20261122 import _gen

    qt = [{"muc": "huy_bang_noi", "gia_tri": "Bảng nối mã huỷ sau khi khoá dữ liệu"}]
    doc = _gen(design, {"gate_params": {"G1": g1, "G2": {"intervention_type": "behavioral"}}}, qt)
    return " ".join(doc.split())


def test_11_12_21_34_phieu_dong_y_cua_thu_nghiem_tin_nhan():
    van = _phieu("rct", intervention_or_exposure="Tin nhắn SMS nhắc uống thuốc", comparator="Chăm sóc thường quy",
                 follow_up_schedule="Ban đầu, tháng 3 và tháng 6", stopping_rescue_rules="Huyết áp ≥ 180/110 mmHg "
                 "chuyển xử trí theo phác đồ", data_collection_method="Nghiên cứu viên đo huyết áp chuẩn hoá")
    assert "dữ liệu đã thu thập được xử lý như nêu ở mục 6g" in van  # 11
    assert "Khi bảng nối mã số với tên chưa bị huỷ, anh/chị có quyền yêu cầu xem" in van  # 12
    assert "Nếu vào nhóm can thiệp: tin nhắn SMS nhắc uống thuốc" in van and "lưu số điện thoại" in van  # 21
    assert "lấy 5 mL máu" not in van
    assert "Cách thu thập: nghiên cứu viên đo huyết áp" in van and "chuyển xử trí theo phác đồ" in van  # 4
    assert "ANH/CHỊ GIỮ MỘT BẢN" in van  # 34


def test_4_phieu_cat_ngang_noi_ca_viec_do_huyet_ap():
    van = _phieu("cross_sectional", data_collection_method="Phỏng vấn và đo huyết áp một lần tại phòng khám")
    assert "Cách thu thập: phỏng vấn và đo huyết áp một lần" in van and "1 lần (lần khám khảo sát)" in van


def test_30_luu_tru_va_phan_quyen_viet_nhu_ke_hoach():
    nguon = (GOC / "tools" / "quyet_dinh_da_chot.py").read_text(encoding="utf-8")
    assert "đã thử phục hồi" not in nguon and "có rà soát quyền truy cập" in nguon


def test_26_loi_ich_cua_de_tai_mo_ta_khong_noi_hien_mac():
    meta = {"gate_params": {"G1": {"objectives": ["Xác định tỷ lệ kiểm soát huyết áp"]}}}
    ra = G2A.ap_loi_ich_theo_muc_tieu(G2A.RISK_PROFILES["cross_sectional"], "cross_sectional", meta)["benefits"]
    assert "hiện mắc" not in ra and G2A.LOI_ICH_CAT_NGANG_MO_TA in ra


# ───────────────────────────── K23: đặt vấn đề và tổng quan đã đủ chưa
def _md(dvd: str, tq: str) -> str:
    return (f"# ĐẶT VẤN ĐỀ\n\n{dvd}\n\n## MỤC TIÊU NGHIÊN CỨU\n\n1. ***Mục tiêu.***\n\n"
            "# CHƯƠNG 1. TỔNG QUAN TÀI LIỆU\n\n"
            f"## 1.1. Chiến lược tìm kiếm tài liệu\n\n{'Tìm trên PubMed. ' * 400}\n\n## 1.2. Bằng chứng\n\n{tq}\n\n"
            "# CHƯƠNG 2. PHƯƠNG PHÁP\n\n# TÀI LIỆU THAM KHẢO\n\n1. A. Tên. J. 2020. PMID: 11111111.\n"
            "2. B. Tên. J. 2021. PMID: 40751466.\n")


VN = {"40751466": {"ten": "Blood pressure control in Vietnamese older adults", "tom_tat": "", "lien_quan": "gian_tiep"}}
KHONG_HQ = {"33333333": {"ten": "SMS reminders did not improve control", "tom_tat": "", "lien_quan": "truc_tiep"}}


def _ma(kq):
    return {x["ma"] for x in kq["thieu"]}


def test_k23_ban_ngan_bi_nhac_du_nam_dieu_va_khong_tinh_chien_luoc_tim_kiem():
    kq = DTQ.do(_md("Vấn đề chưa được đo.", "Tổng quan hệ thống [1] cho thấy có lợi."), {**VN, **KHONG_HQ})
    assert kq["dat"] is False and _ma(kq) == {"TQ-1", "TQ-2", "TQ-3", "TQ-4", "TQ-5"}
    chu = "\n".join(DTQ.canh_bao(kq))
    assert "40751466" in chu and "33333333" in chu and "[1] thiếu cỡ mẫu, kết quả bằng số" in chu
    assert "tong-quan-y-van" in chu and "máy không viết hộ" in chu
    assert kq["so_do"]["ky_tu_tong_quan"] < 100


def test_k23_khai_khong_co_trong_nuoc_ma_g0_co():
    kq = DTQ.do(_md("Chưa có nghiên cứu nào trong nước về vấn đề này.", "x"), VN)
    tq2 = next(x["thieu"] for x in kq["thieu"] if x["ma"] == "TQ-2")
    assert "G0 của chính đề tài có bài làm ở Việt Nam" in tq2 and "40751466" in tq2
    # khai không có và G0 cũng không có ⇒ lời khai được chấp nhận
    assert "TQ-2" not in _ma(DTQ.do(_md("Chưa có nghiên cứu nào trong nước về vấn đề này.", "x"), {}))


def test_k23_ban_viet_du_thi_dat():
    cau = ("Nghiên cứu cắt ngang trên 400 người bệnh [1] ghi nhận tỷ lệ kiểm soát 41% (KTC 95%: 36–46). Nghiên cứu cắt "
           "ngang ở Việt Nam trên 300 người bệnh [2] ghi nhận 38%; không thấy khác biệt giữa nam và nữ. Hướng dẫn của "
           "Bộ Y tế khuyến cáo đích dưới 140/90 mmHg. ")
    kq = DTQ.do(_md(cau * 6, "\n\n".join([cau * 5] * 6)), {**VN, **KHONG_HQ})
    assert kq["dat"] is True, kq["thieu"]
    assert DTQ.canh_bao(kq) == [] and DTQ.dong_trang_thai(kq).startswith("đạt mức nhắc")


def test_k23_chi_nhac_khong_vao_danh_sach_loi_chan(tmp_path):
    n = _nguon(tmp_path, "cross_sectional")
    kq = SDC.sinh(n.out, MA, ghi=True)
    assert kq["canh_bao"] and all(d.startswith("K23 ") for d in kq["canh_bao"])
    assert not any("K23" in d for d in kq["loi"]) and KDN.canh_bao_k23(n.out, MA) == kq["canh_bao"]


def test_k23_chua_do_khong_phai_la_du(tmp_path):
    kq = DTQ.do_de_tai(tmp_path, "X")
    assert kq["dat"] is None and "chưa đo không phải là đủ" in DTQ.dong_trang_thai(kq)


def _danh_gia(tmp_path):
    return RS.evaluate_study_spec({"study_id": "X"}, {}, {"vietnamese_references_not_applicable":
                                  "PubMed không có nghiên cứu trong nước cùng câu hỏi"}, thu_muc=tmp_path)


def test_k23_goi_quyet_dinh_khong_ghi_nhu_da_du(tmp_path, monkeypatch):
    # mọi ô dữ liệu đã đủ, chỉ còn phần tổng quan: nhãn không được là «đã đủ nội dung»
    monkeypatch.setattr(RS, "missing_requirements", lambda spec: [])
    monkeypatch.setattr(RS, "semantic_issues", lambda *a, **k: [])
    monkeypatch.setattr(RS, "protocol_coverage", lambda spec: [
        {"id": x, "title": "", "status": "ĐỦ DỮ LIỆU DỰ THẢO", "missing": [], "source": ""}
        for x in range(len(RS.S.PROTOCOL_CORE_ITEMS))])
    assert _danh_gia(tmp_path)["readiness_level"] == "DATA_FIELDS_COMPLETE_LITERATURE_REVIEW_OPEN"  # chưa đo
    (tmp_path / "G0_pubmed_raw.json").write_text(json.dumps({"observational": [
        {"pmid": "40751466", "title": VN["40751466"]["ten"]}]}), encoding="utf-8", newline="\n")
    (tmp_path / "DE_CUONG_NOP_HOI_DONG_X.md").write_text(_md("Ngắn.", "Ngắn."), encoding="utf-8", newline="\n")
    dg = _danh_gia(tmp_path)
    assert dg["readiness_level"] == "DATA_FIELDS_COMPLETE_LITERATURE_REVIEW_OPEN"
    assert dg["scientific_content_complete"] is True  # chỉ đổi nhãn: cổng G10 không bị phép đọc câu chữ giữ
    ma = {i["code"] for i in dg["semantic_issues"]}
    assert "LITERATURE_REVIEW_TQ_1" in ma and "DOMESTIC_LITERATURE_CONFLICT" in ma
    assert {i["severity"] for i in dg["semantic_issues"]} == {"WARNING"}
    bang = G10A.build_protocol_coverage(dg) + G10A.build_semantic_audit(dg)
    assert "40751466" not in bang and "Vietnamese older adults" in bang  # R4: số chưa qua A12 không vào đề cương
    assert "CHƯA ĐỦ: còn" in bang and "Chưa phát hiện mâu thuẫn" not in bang


def test_15_loi_khai_khong_co_tai_lieu_trong_nuoc_trai_voi_g0(tmp_path):
    (tmp_path / "G0_pubmed_raw.json").write_text(json.dumps({"rct": [
        {"pmid": "40751466", "title": VN["40751466"]["ten"]}]}), encoding="utf-8", newline="\n")
    khai = "PubMed không có nghiên cứu trong nước cùng câu hỏi"
    assert "40751466" in DTQ.lech_khai_trong_nuoc(tmp_path, "X", khai)
    assert DTQ.lech_khai_trong_nuoc(tmp_path, "X", None) == ""
    (tmp_path / "G0_pubmed_raw.json").write_text("{}", encoding="utf-8", newline="\n")
    assert DTQ.lech_khai_trong_nuoc(tmp_path, "X", khai) == ""
