"""Biến thể trước–sau không nhóm chứng — các khoảng hở lượt giả lập trọn vòng (M7 bước 3, 05/12/2026) bắt được.

Mỗi phép thử khoá MỘT khoảng hở có thật của lượt `cohort_truoc_sau` (ts1–ts3), sửa tại nguồn:

* SAP G4 §3/§4/§5/§6/§9 vẫn mang câu của thiết kế có nhóm và có mô hình hồi quy (so sánh đặc điểm nền giữa các nhóm,
  «complete case + MI», hỏi bác sĩ liệt kê biến đa biến, gán đa trị, «Complete case vs MI») — mâu thuẫn với phân tích
  chính là ca đủ ghép cặp không hiệu chỉnh. Nay các câu đó lấy từ sổ biến thể (`bien_the_thiet_ke.sap_g4`).
* G4-AUTO-04 đòi EPV/VIF cho mọi thiết kế ⇒ bộ giả lập phải chèn «EPV ≈ 62 biến cố / 1 tham số» vào SAP. Nay biến thể
  không có mô hình đa biến được miễn CHỈ khi §5 mang trọn lời khai của sổ (bất kể dấu câu bị bộ văn phong đổi).
* Đề cương nộp: khuôn thuần tập in «Nhóm phơi nhiễm / không phơi nhiễm» và bỏ trống TREND 2004 mục 4/8/9; STROBE 8
  «đo lường như nhau giữa các nhóm» không có nhóm nào. TREND chỉ kiểm chứng trên văn bản trước–sau ⇒ miễn «chưa đo
  được» RIÊNG biến thể này.
* G7 §2 Giới thiệu: `_cite(pmids[3:], 2)` đánh số lại từ [1]; ≤ 3 PMID ⇒ nhãn dính chữ («thế giớichưa có thông tin»).
* G6: trước–sau không có biến phơi nhiễm ⇒ khuôn Cox/logistic sai phương pháp; cặp lần đo chỉ lấy theo ma trận (MT-13).
* SAP §6: câu chiến lược cũ («ca đủ… không gán đa trị») làm hợp đồng SAP đọc thành gán đa trị (khớp «gán đa trị») và
  thiếu cụm «dữ liệu thiếu» mà K17 STROBE 12c / TREND 11 đòi cùng dòng — nay «phân tích chính là complete case (ca đầy
  đủ) cho dữ liệu thiếu».
* Chương dự kiến kết quả của đề cương (`khung_bieu_bang`): Bảng 5.1/5.2 và sơ đồ chọn chia «nhóm phơi nhiễm / không
  phơi nhiễm» của mã chuỗi thuần tập; sổ sơ đồ luồng G6 ghi «Loại khỏi phân tích: thiếu dữ liệu kết cục chính» thay vì
  «không có lần đo sau». Nay khuôn sơ đồ riêng của trước–sau (`ve_bieu_do.MAU_SO_DO_LUONG["truoc_sau"]`) là nguồn chung
  của G6, khung đề cương, đề cương nộp và bộ giả lập; bảng mục tiêu in hai lần đo + hiệu sau − trước.
* K9 (hình bắt buộc): tên sơ đồ ghép cặp phải khớp tên hình bắt buộc của khung đề cương («Sơ đồ chọn đối tượng nghiên
  cứu và theo dõi qua hai lần đo (theo TREND)»).
* STROBE 14c: bảng đặc điểm tóm tắt thời gian theo dõi từ HAI ngày đo — ngày lúc vào (không logic nhánh) và ngày lần
  sau CÙNG nhánh với kết cục lần sau (đọc «Branching Logic» của từ điển); chỉ khi ghép cặp. Kịch bản giả lập khai
  `ngay_do_sau` cùng nhánh tái khám và bộ sinh đặt nó trong cửa sổ 6 tháng ± 14 ngày, mất dấu thì để trống.
* STROBE 15: bảng mục tiêu nêu SỐ NGƯỜI CÓ KẾT CỤC theo từng lần đo khi kết cục nhị phân (ghi chú cuối bảng).
* G0 (G10-AUTO-03): `TU_THIET_KE` thiếu thuật ngữ trước–sau/ITS ⇒ khối «before-after OR pre-post…» của truy vấn bị
  tính là KHÁI NIỆM ⇒ 0 bài trực tiếp ⇒ G0 bị soạn lại sau G2. Nay khối thiết kế không là khái niệm.
* Năm xuất bản dạng `MedlineDate` (số phát hành theo quý) — khoá riêng ở `tests/test_pubmed_medline_date_20261205.py`.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import bien_the_thiet_ke as BT  # noqa: E402
import co_mau_bien_the as CMB  # noqa: E402
import dien_giai_ket_qua as DG  # noqa: E402
import g4_quality_gate as G4Q  # noqa: E402
import kiem_chuan_de_cuong_theo_muc as K  # noqa: E402
import quyet_dinh_da_chot as QD  # noqa: E402
import run_g4_auto as G4  # noqa: E402
import run_g6_auto as G6  # noqa: E402
import run_g7_auto as G7  # noqa: E402
import sinh_de_cuong_nop_hoi_dong as SDC  # noqa: E402
import tieu_chi_chuan_de_cuong as TC  # noqa: E402
import ve_bieu_do as VBD  # noqa: E402


def _meta(ghep_cap=None, ma="before_after", g1=None):
    k = {"ma": ma}
    if ghep_cap is not None:
        k["co_mau"] = {"tham_so": {"ghep_cap": ghep_cap}}
    return {"gate_params": {"G1": {"design": "cohort", "bien_the_thiet_ke": k, **(g1 or {})}}}


# ── (1) sổ biến thể: câu SAP/đề cương theo ghép cặp
def test_sap_g4_ghep_cap_du_bon_khoa():
    m = _meta()
    assert "Người đủ hai lần đo" in BT.sap_g4(m, "quan_the")
    chien_luoc, gia_dinh = BT.sap_g4(m, "du_lieu_thieu")
    # K17 STROBE 12c/TREND 11 đòi «dữ liệu thiếu» CÙNG dòng với cách xử lý; hợp đồng SAP khớp «gán đa trị» thành MI
    assert "complete case" in chien_luoc and "dữ liệu thiếu" in chien_luoc and "không điền khuyết" in chien_luoc
    assert "gán đa trị" not in chien_luoc
    # G4-AUTO-05 đòi tên cơ chế THẬT trong nội dung (không phải nhãn khuôn «MAR (missing at random)»)
    assert gia_dinh.startswith("MCAR") and "(MAR)" in gia_dinh and "(MNAR)" in gia_dinh
    assert "người thiếu lần đo sau với người đủ hai lần đo" in BT.sap_g4(m, "mo_ta")
    assert BT.sap_g4(m, "da_bien").startswith("không có mô hình đa biến")


@pytest.mark.parametrize("doi_dau", [False, True])
def test_hop_dong_sap_doc_chien_luoc_truoc_sau_la_complete_case(doi_dau):
    """Bộ văn phong đổi « — » thành «. » và viết hoa đầu câu — hợp đồng SAP vẫn đọc ra phân tích chính complete case."""
    import hop_dong_sap as HD
    cl = BT.sap_g4(_meta(), "du_lieu_thieu")[0]
    if doi_dau:
        cl = cl.replace(" — ", ". ").capitalize()
    kq = HD._du_lieu_thieu({"Chiến lược xử lý dữ liệu thiếu": cl}, "")
    assert kq["phuong_phap"] == "complete_case" and kq["phan_tich_chinh"] == "complete_case"


def test_sap_g4_khong_ap_cho_hai_mau_doc_lap_hay_de_tai_khong_khai():
    """Hai mẫu độc lập (không ghép cặp) có so sánh giữa hai thời kỳ và có thể có mô hình ⇒ không câu biến thể;
    đề tài không khai biến thể ⇒ None (giữ câu của mã chuỗi)."""
    for khoa in ("quan_the", "du_lieu_thieu", "mo_ta", "da_bien"):
        assert BT.sap_g4(_meta(ghep_cap=False), khoa) is None
        assert BT.sap_g4({}, khoa) is None
        assert BT.sap_g4(_meta(ma="its"), khoa) is None


def test_loi_khai_da_bien_khong_chua_tu_khoa_epv():
    """G4-AUTO-04 miễn bằng nhánh đọc ĐÚNG câu — câu không được chứa EPV/VIF/EPP để không lọt nhánh khớp từ khoá."""
    import re
    assert not re.search(r"\b(EPV|EPP|VIF|pmsampsize)\b", BT.sap_g4(_meta(), "da_bien"), re.IGNORECASE)


def test_de_cuong_nop_theo_ghep_cap():
    assert "mỗi người là đối chứng của chính mình" in BT.de_cuong_nop(_meta(), "phan_bo")
    assert "hai mẫu khác nhau" in BT.de_cuong_nop(_meta(ghep_cap=False), "phan_bo")
    assert "lần đo lúc vào và lần đo sau" in BT.de_cuong_nop(_meta(), "do_luong")
    assert "mẫu trước và mẫu sau" in BT.de_cuong_nop(_meta(ghep_cap=False), "do_luong")
    assert BT.de_cuong_nop({}, "phan_bo") is None and BT.de_cuong_nop(_meta(), "khoa_la") is None


# ── (2) SAP §3 và chốt G4-AUTO-04
def test_sap3_cau_so_sanh_bien_the_thay_so_sanh_giua_cac_nhom():
    cau = BT.sap_g4(_meta(), "mo_ta")
    dong = G4._thong_ke_mo_ta("cohort", None, cau)
    assert dong[-1] == f"- {cau}  " and not any("giữa các nhóm: t-test" in d for d in dong)
    assert any("giữa các nhóm: t-test" in d for d in G4._thong_ke_mo_ta("cohort", None))


def _sap(than5: str) -> str:
    return (f"### §4 PHÂN TÍCH CHÍNH\n\n- **Phương pháp:** McNemar\n\n### §5 PHÂN TÍCH ĐA BIẾN\n\n{than5}\n\n"
            "### §6 DỮ LIỆU THIẾU\n")


def test_g4_auto04_mien_khi_par5_mang_loi_khai_ke_ca_khi_dau_cau_bi_doi():
    khai = BT.sap_g4(_meta(), "da_bien")
    # bộ chuẩn văn phong đổi « — » thành «. » và viết hoa đầu câu (đo được ở lượt ts3)
    doi = ". ".join(x[:1].upper() + x[1:] for x in khai.split(" — "))
    for than in (f"- **Biến độc lập đưa vào:** Không áp dụng — {khai}  ",
                 f"- **Biến độc lập đưa vào:** Không áp dụng. {doi}  "):
        tt, bc = G4Q.epv_bien_the_khong_da_bien(_meta(), _sap(than))
        assert tt == "PASS" and "không có mô hình đa biến" in bc


def test_g4_auto04_review_khi_par5_thieu_hoac_cat_loi_khai():
    khai = BT.sap_g4(_meta(), "da_bien")
    for than in ("- **Biến độc lập đưa vào:** [CẦN BÁC SĨ LIỆT KÊ]  ",
                 f"- **Biến độc lập đưa vào:** Không áp dụng — {khai[:40]}  ",  # cắt cụt lời khai
                 "- **Biến độc lập đưa vào:** Không áp dụng — EPV/VIF không cần  "):  # từ khoá không thay lời khai
        tt, _bc = G4Q.epv_bien_the_khong_da_bien(_meta(), _sap(than))
        assert tt == "REVIEW"
    # lời khai nằm ở §4 chứ không ở §5 ⇒ không tính
    sap = _sap("- **Giả định:** chuẩn  ").replace("- **Phương pháp:** McNemar", f"- **Phương pháp:** {khai}")
    assert G4Q.epv_bien_the_khong_da_bien(_meta(), sap)[0] == "REVIEW"


def test_g4_auto04_khong_dung_nhanh_bien_the_khi_khong_khai():
    sap = _sap(f"- {BT.sap_g4(_meta(), 'da_bien')}")
    assert G4Q.epv_bien_the_khong_da_bien({}, sap) is None
    assert G4Q.epv_bien_the_khong_da_bien(_meta(ghep_cap=False), sap) is None


# ── (3) G7 §2 Giới thiệu: số trích dẫn
@pytest.mark.parametrize("so, mong", [(0, " [CẦN PMID]"), (1, "[1]"), (3, "[1][2][3]"), (4, "[4]"), (5, "[4][5]"),
                                      (10, "[4][5]")])
def test_trich_dan_gioi_thieu_2_khong_danh_lai_tu_1(so, mong):
    assert G7._cite_gioi_thieu_2([str(1000 + i) for i in range(so)]) == mong


# ── (4) K17: TREND theo biến thể
def test_trend_chi_mien_chua_do_cho_bien_the_da_kiem_chung():
    """06/12/2026 (M7, trọn vòng `cohort_quasi`): can thiệp có nhóm chứng không ngẫu nhiên đã kiểm chứng tiêu chí TREND
    trên đề cương trọn vòng của nó ⇒ cũng được đo thật. 08/12/2026 (việc 3, trọn vòng `cohort_mot_nhanh`): thử nghiệm
    một nhánh cũng vậy; mã thiết kế non_randomized không khai biến thể vẫn chưa có văn bản kiểm chứng."""
    assert TC.DA_KIEM_CHUNG_THEO_BIEN_THE == {"TREND 2004": ("before_after", "quasi_experimental", "single_arm")}
    assert "TREND 2004" in TC.CHUAN_CHUA_CO_VAN_BAN  # chuẩn vẫn chưa kiểm chứng cho mã thiết kế không khai biến thể
    for bt in ("before_after", "quasi_experimental", "single_arm"):
        kq = K.doi_chieu("# Đề cương", "cohort", bien_the=bt)
        assert "TREND 2004" in [c for c, _ in kq["chuan"]] and "TREND 2004" not in [c for c, _ in kq["chua_do"]], bt
    kq = K.doi_chieu("# Đề cương", "non_randomized")
    assert "TREND 2004" in [c for c, _ in kq["chua_do"]]


def test_trend4_nhan_dieu_kien_so_sanh_cua_thiet_ke_mot_nhom():
    y = {x.ten: x.mau for x in TC._TREND["4"][3]}["nhóm/điều kiện so sánh"]
    import re
    assert re.search(y, "- Điều kiện so sánh: huyết áp lúc vào của chính người đó", re.I)
    assert re.search(y, "Nhóm chứng nhận chăm sóc thường quy", re.I)
    assert not re.search(y, "So sánh với y văn", re.I)


# ── (5) đề cương nộp: mục can thiệp và STROBE 8 của trước–sau
def _n(meta, g1=None):
    return SimpleNamespace(meta=meta, thiet_ke="cohort", g1=dict(g1 or {}), g3={}, g3cp={},
                           td=SDC.TrichDan({}, []), s=lambda *a: "", ma_tran=[])


def test_khoi_can_thiep_truoc_sau_khong_in_nhom_phoi_nhiem_va_de_o_cho_yeu_to_chua_khai():
    d = SDC.khoi_can_thiep_truoc_sau(_n(_meta(), {"intervention_or_exposure": "Chương trình chuẩn hoá",
                                                  "comparator": "Lần đo lúc vào", "blinding": "Không làm mù"}))
    van = "\n".join(d)
    assert "Nhóm phơi nhiễm" not in van and "Nhóm không phơi nhiễm" not in van
    assert "- Can thiệp: Chương trình chuẩn hoá" in van and "- Điều kiện so sánh: Lần đo lúc vào" in van
    assert "- Đơn vị và cách phân bổ: Không phân bổ" in van
    assert "- Làm mù: Không làm mù" in van
    assert f"- Người thực hiện can thiệp: {SDC.CHAM}" in van  # chưa khai ⇒ ô chấm, không câu dựng thay


def test_do_luong_nhu_nhau_giua_hai_lan_do_hoac_hai_thoi_ky():
    a = SDC.do_luong_nhu_nhau(_n(_meta()))
    b = SDC.do_luong_nhu_nhau(_n(_meta(ghep_cap=False)))
    assert any(x.startswith("- Đo lường như nhau giữa hai lần đo:") for x in a)
    assert any(x.startswith("- Đo lường như nhau giữa hai thời kỳ:") for x in b)
    assert not any("giữa các nhóm" in x for x in a + b)


# ── (6) G10: «yếu tố chính» của ma trận truy xuất
def test_g10_phoi_nhiem_la_can_thiep_va_dieu_kien_so_sanh(tmp_path):
    ghi = {}
    m = _meta(g1={"intervention_or_exposure": "Chương trình chuẩn hoá tăng huyết áp.",
                  "comparator": "Huyết áp lúc vào của chính người đó."})
    QD._theo_thiet_ke(tmp_path, "ZZ", m, None, lambda k, v, nguon: ghi.setdefault(k, (v, nguon)))
    assert ghi["exposure"][0] == ("Can thiệp: Chương trình chuẩn hoá tăng huyết áp — điều kiện so sánh: Huyết áp lúc "
                                  "vào của chính người đó")
    ghi.clear()
    QD._theo_thiet_ke(tmp_path, "ZZ", _meta(), None, lambda k, v, nguon: ghi.setdefault(k, (v, nguon)))
    assert "exposure" not in ghi  # G1 chưa chốt can thiệp ⇒ không dựng câu


# ── (7) G6: phân tích đặc thù, cặp theo ma trận, script R
def _v(**k):
    v = {"paired": True, "outcome": "kiem_soat_sau",
         "vai_tro_ma_tran": {"do_truoc": {"kiem_soat_sau": "kiem_soat_truoc"}, "ket_cuc": "kiem_soat_sau",
                             "ket_cuc_kieu": "nhi_phan", "mo_ta": ["tuoi", "kiem_soat_truoc"]}}
    v.update(k)
    return v


def test_cap_truoc_sau_chi_theo_ma_tran():
    v = _v()
    assert G6.ap_cap_truoc_sau(v) is None
    assert v["cap_truoc"] == "kiem_soat_truoc" and v["ket_cuc_kieu"] == "nhi_phan"
    assert v["exposure"] is None and v["covariates"] == [] and v["bien_bang1"] == ["kiem_soat_truoc", "tuoi"]
    ly_do = G6.ap_cap_truoc_sau(_v(vai_tro_ma_tran={"ket_cuc": "kiem_soat_sau", "ket_cuc_kieu": "nhi_phan"}))
    assert ly_do and "MT-13" in ly_do  # không đoán cặp theo tên biến
    vt = dict(_v()["vai_tro_ma_tran"], ket_cuc_kieu="thu_bac")
    assert "chỉ nhận" in G6.ap_cap_truoc_sau(_v(vai_tro_ma_tran=vt))


def test_dac_thu_va_nhan_cua_truoc_sau():
    v = _v(cap_truoc="kiem_soat_truoc", ket_cuc_kieu="nhi_phan")
    dt = G6._dac_thu(v)
    assert dt["nhan"] == "trước–sau ghép cặp" and "Newcombe" in dt["phuong_phap"]
    assert "t ghép cặp" in G6._dac_thu(_v(ket_cuc_kieu="lien_tuc"))["phuong_phap"]
    assert G6._dac_thu({"paired": False}) is None
    assert G6._nhan_hiep_bien([], "cohort", paired=True).startswith("Không áp dụng — trước–sau ghép cặp")
    assert G6._nhan_hiep_bien([], "cohort") == "[xem SAP §5]"
    assert G6._nhan_phoi_nhiem(v).startswith("không có — trước–sau ghép cặp")


def test_checklist_va_vai_bien_a7_khong_mang_cox():
    ds = "\n".join(G6._phan5_checklist("cohort", "HR", paired=True))
    assert "Bảng cặp" in ds and "ca đủ hai lần đo" in ds
    assert "cox.zph" not in ds and "E-value" not in ds and "Kaplan" not in ds
    vai = "\n".join(G6._dong_bien_a7(_v(cap_truoc="kiem_soat_truoc", ket_cuc_kieu="nhi_phan"), None,
                                     "kiem_soat_sau", None))
    assert "`kiem_soat_truoc`" in vai and "Phơi nhiễm (exposure)" not in vai
    assert any("Dẫn đường" in d for d in G6._dong_py_a7("cohort", None, "y", None, G6._dac_thu(_v())))


def test_script_r03_truoc_sau_co_ktc_newcombe_chung_ban_kiem_cheo():
    import phan_tich_thiet_ke_dac_thu as PTDT
    r = G6._r03_truoc_sau_with_vars(_v(cap_truoc="kiem_soat_truoc", ket_cuc_kieu="nhi_phan"))
    assert "mcnemar.test(tab, correct = FALSE)" in r and "◆ MÔ HÌNH CHÍNH" in r
    for dong in PTDT.R_NEWCOMBE_GHEP_CAP.splitlines():  # guardrail R6: script phân tích phải có KTC
        assert f"# {dong}" in r
    r2 = G6._r03_truoc_sau_with_vars(_v(outcome="ha_sau", cap_truoc="ha_truoc", ket_cuc_kieu="lien_tuc"))
    assert "t.test(d$ha_sau, d$ha_truoc, paired = TRUE)" in r2


def test_ban_r_newcombe_dung_chung_cho_kich_ban_kiem_cheo():
    assert "ci_lo <-" in PTDT_R() and "ci_hi <-" in PTDT_R()


def PTDT_R() -> str:  # noqa: N802 — trợ giúp nhỏ, đọc hằng một chỗ
    import phan_tich_thiet_ke_dac_thu as PTDT
    return PTDT.R_NEWCOMBE_GHEP_CAP


# ── (8) hình G6, truy nguồn số diễn giải, mô tả cỡ mẫu
def test_hinh_bat_buoc_cua_truoc_sau_khong_doi_forest():
    dm = VBD.DANH_MUC["truoc_sau"]
    assert dm["bat_buoc"] == ["so_do_luong", "cot_ktc"] and "TREND 2004" in dm["chuan"]
    assert VBD.BI_DANH["before_after"] == "truoc_sau"


# ── (9) sơ đồ luồng: khuôn riêng của trước–sau là nguồn chung G6 · khung đề cương · đề cương nộp · giả lập
def _buoc(hang):
    return [(r["buoc"], r["loai"], r["nhanh"]) for r in hang]


def test_khuon_so_do_truoc_sau_co_hop_khong_co_lan_do_sau():
    ghep = VBD.mau_so_do_luong("truoc_sau")
    assert VBD.mau_so_do_luong("before_after") == ghep
    assert ("Không có lần đo sau", "loai", "") in _buoc(ghep)
    assert ghep[-1]["buoc"] == "Đủ hai lần đo, đưa vào phân tích ghép cặp"
    assert ghep != VBD.mau_so_do_luong("cohort")
    hc = VBD.mau_so_do_luong("truoc_sau", hoi_cuu=True)
    assert "Từ chối" not in str(hc) and ("Không có lần đo sau", "loai", "") in _buoc(hc)
    for hoi_cuu in (False, True):  # hai mẫu độc lập: mỗi thời kỳ một nhánh, không có «lần đo sau» của cùng người
        hai = VBD.mau_so_do_luong("truoc_sau", hoi_cuu=hoi_cuu, ghep_cap=False)
        assert {r["nhanh"] for r in hai} == {"Thời kỳ trước", "Thời kỳ sau"} and "lần đo sau" not in str(hai)
    # ghep_cap=False chỉ đổi khuôn của thiết kế có khuôn hai mẫu
    assert VBD.mau_so_do_luong("cohort", ghep_cap=False) == VBD.mau_so_do_luong("cohort")


def test_quy_tac_chon_khuon_ghep_cap_mot_cho():
    assert VBD.ghep_cap_luong("truoc_sau", _meta()) is True
    assert VBD.ghep_cap_luong("before_after", _meta(ghep_cap=False)) is False
    assert VBD.ghep_cap_luong("cohort", _meta(ghep_cap=False)) is True


def test_gia_lap_dien_hop_mat_lan_do_sau_theo_du_lieu_khoa():
    """Hộp loại cuối của trục trước–sau phải nằm trong danh sách hộp bộ giả lập suy số từ dữ liệu khoá — lệch tên ⇒ số
    người thiếu lần đo sau bị bịa theo tỷ lệ, không khớp n tham gia trong dữ liệu."""
    import gia_lap_tron_vong as GLT
    hop = [r["buoc"].casefold() for r in VBD.mau_so_do_luong("truoc_sau") if r["loai"] == "loai"][-1]
    assert any(x in hop for x in GLT.TronVong._HOP_LOAI_THEO_DU_LIEU)


def test_de_cuong_nop_lay_khuon_so_do_cua_bien_the_khi_chua_co_so(tmp_path):
    n = SimpleNamespace(out=tmp_path, study="ZZ", meta=_meta(), thiet_ke="cohort")
    chinh, ly_do = SDC.so_do_chon(n)
    assert chinh[-1] == "Đủ hai lần đo, đưa vào phân tích ghép cặp" and "Mất liên lạc" in ly_do
    assert "Thiếu dữ liệu kết cục chính" not in ly_do
    n.meta = {"gate_params": {"G1": {"design": "cohort"}}}  # không khai biến thể ⇒ khuôn của mã chuỗi như cũ
    assert "Thiếu dữ liệu kết cục chính" in SDC.so_do_chon(n)[1]


# ── (10) khung chương dự kiến kết quả của đề cương
def _ngu_canh(ghep=True, bien_the="before_after", luong=None):
    import khung_bieu_bang as KBB
    mt = [{"muc_tieu": "1", "khai_niem": "Kiểm soát huyết áp", "vai_tro": "ket_cuc_chinh", "bien": "ks_sau",
           "kieu": "nhi_phan"},
          {"muc_tieu": "1", "khai_niem": "Kiểm soát huyết áp", "vai_tro": "do_truoc", "bien": "ks_truoc",
           "kieu": "nhi_phan"},
          {"muc_tieu": "1", "khai_niem": "Huyết áp tâm thu", "vai_tro": "ket_cuc_phu", "bien": "ha_sau",
           "kieu": "lien_tuc"},
          {"muc_tieu": "1", "khai_niem": "Huyết áp tâm thu", "vai_tro": "do_truoc", "bien": "ha_truoc",
           "kieu": "lien_tuc"},
          {"muc_tieu": "1", "khai_niem": "Tuổi", "vai_tro": "mo_ta", "bien": "tuoi", "kieu": "lien_tuc"}]
    bien = {r["bien"]: KBB.Bien(r["bien"], r["khai_niem"], r["kieu"]) for r in mt}
    return KBB, KBB.NguCanh("cohort", ["Ước lượng thay đổi kiểm soát huyết áp sau 6 tháng"], bien, mt, [], 120,
                            luong=list(luong or []), bien_the=bien_the, ghep_cap=ghep)


def test_so_do_de_cuong_truoc_sau_cung_hop_voi_khuon_g6():
    KBB, ngu = _ngu_canh()
    kh = KBB._so_do(ngu)
    assert "TREND" in kh.ten and KBB._SO_DO_TEN_RE.search(kh.ten)
    chu = str(kh.dac_ta["buoc"])
    assert "Không có lần đo sau" in chu and "phân tích ghép cặp" in chu and "phơi nhiễm" not in chu
    assert kh.dac_ta["tach"] == []
    assert KBB.GHI_MOT_LAN in kh.ghi_chu  # ô có nhiều lý do ⇒ quy ước tính một lần như G6 kiểm số học
    KBB, hai = _ngu_canh(ghep=False)
    kh2 = KBB._so_do(hai)
    assert len(kh2.dac_ta["tach"]) == 2 and "thời kỳ" in kh2.ten


def test_mau_g6_cua_bien_the_la_mau_chung_khong_phai_so_rieng():
    KBB, _ = _ngu_canh()
    mau = VBD.mau_so_do_luong("truoc_sau")
    assert KBB._la_mau_chung_luong(mau, "truoc_sau")
    assert not KBB._la_mau_chung_luong(mau, "cohort")  # đây là lý do nap_ngu_canh phải hỏi thêm khuôn biến thể
    co_so = [dict(r, n="5") for r in mau]
    assert KBB._la_mau_chung_luong(co_so, "truoc_sau")  # n không thuộc khoá so — chỉ hộp/lý do mới là thông tin riêng
    rieng = [dict(r, ly_do="Chuyển nơi điều trị: ") if r["loai"] == "loai" else r for r in mau]
    assert not KBB._la_mau_chung_luong(rieng, "truoc_sau")


def test_bang_dac_diem_truoc_sau_khong_chia_nhom_phoi_nhiem():
    KBB, ngu = _ngu_canh()
    b = KBB._bang_dac_diem(ngu)
    assert b.cot[1:4] == ["Toàn bộ người tham gia (n = …)", "Đủ hai lần đo (n = …)", "Thiếu lần đo sau (n = …)"]
    assert "phơi nhiễm" not in b.ten + " ".join(b.ghi_chu)
    hang = [d[0] for d in b.dong]
    assert hang[0].startswith("Kiểm soát huyết áp") and any(h.startswith("Tuổi") for h in hang)  # lần đo trước + mô tả
    assert KBB._bang_bien_co(ngu) is None
    KBB, hai = _ngu_canh(ghep=False)
    assert KBB._bang_dac_diem(hai).cot[1:3] == ["Thời kỳ trước (n = …)", "Thời kỳ sau (n = …)"]


def test_bang_muc_tieu_truoc_sau_hai_lan_do_va_hieu():
    KBB, ngu = _ngu_canh()
    ds = KBB._khung_muc_tieu(ngu, 1, ngu.muc_tieu[0])
    bang, cheo, bd = ds
    assert bang.cot == ["Kết cục", "Lúc vào", "Lần đo sau", "Hiệu sau − trước (KTC 95%)", "p"]
    assert "người đủ hai lần đo" in bang.ten and "McNemar" in " ".join(bang.ghi_chu) and \
        "t ghép" in " ".join(bang.ghi_chu)
    assert [d[0].split(" (")[0] for d in bang.dong] == ["Kiểm soát huyết áp", "Huyết áp tâm thu"]
    assert cheo.loai == "bang" and cheo.ten.startswith("Bảng chéo") and len(cheo.dong) == 3
    assert bd.loai == "bieu_do" and bd.dac_ta["nhan"] == ["Lúc vào", "Lần đo sau"]
    KBB, hai = _ngu_canh(ghep=False)
    ds2 = KBB._khung_muc_tieu(hai, 1, hai.muc_tieu[0])
    assert [k.loai for k in ds2] == ["bang", "bieu_do"] and ds2[0].cot[1:3] == ["Thời kỳ trước", "Thời kỳ sau"]


def _mau_k17(ma: str):
    """Mẫu yếu tố của tiêu chí K17 STROBE thuần tập — test đọc ĐÚNG mẫu của chốt, không chép lại regex."""
    return K._STROBE_TIEU_CHI[(ma, "thuan_tap")][3][0].mau


def _ngu_canh_hai_ngay(nhanh_ngay_sau="[tai_kham] = '1'", co_ngay_dau=True, ghep=True, nhanh_kc="[tai_kham] = '1'"):
    """Ngữ cảnh có logic nhánh: kết cục lần sau chỉ hỏi khi `[tai_kham] = '1'`; biến ngày lúc vào và ngày lần đo sau."""
    KBB, ngu = _ngu_canh(ghep=ghep)
    for b in ("ks_sau", "ha_sau"):
        ngu.bien[b].nhanh = nhanh_kc
    if co_ngay_dau:
        ngu.bien["ngay_vao"] = KBB.Bien("ngay_vao", "Ngày vào nghiên cứu (đo lần 1)", "ngay")
    ngu.bien["ngay_do_2"] = KBB.Bien("ngay_do_2", "Ngày đo lần 2", "ngay", nhanh=nhanh_ngay_sau)
    return KBB, ngu


def test_ten_so_do_truoc_sau_dat_hinh_bat_buoc_k9():
    """ts3: K9 «thiếu hình bắt buộc của thiết kế (STROBE): STROBE|chọn đối tượng» — tên ghép cặp «Sơ đồ chọn và theo
    dõi đối tượng…» không chứa cụm «chọn đối tượng» liền nhau."""
    for ghep in (True, False):
        KBB, ngu = _ngu_canh(ghep=ghep)
        ten = KBB._so_do(ngu).ten
        assert re.search(KBB.BAT_BUOC["cohort"][0][1], ten), ten
        assert "TREND" in ten and KBB._SO_DO_TEN_RE.search(ten)


def test_bang_dac_diem_truoc_sau_tom_tat_thoi_gian_theo_doi_tu_hai_ngay_do():
    """ts3: K17 STROBE 14c «thiếu thời gian theo dõi». Ghép cặp: thời gian theo dõi = khoảng giữa hai lần đo, chỉ tính
    trên người đủ hai lần đo — hàng chỉ lập khi bộ biến tính được (ngày lần đo sau cùng nhánh với kết cục lần sau)."""
    KBB, ngu = _ngu_canh_hai_ngay()
    b = KBB._bang_dac_diem(ngu)
    hang = [d for d in b.dong if d[0].startswith("Khoảng thời gian giữa hai lần đo")]
    assert len(hang) == 1 and hang[0][1:] == ["—", "… […]", "—", "—"]
    chu = " ".join(d[0] for d in b.dong) + " " + " ".join(b.ghi_chu)
    assert re.search(_mau_k17("14c"), chu, re.I)
    assert "«ngày đo lần 2» − «ngày vào nghiên cứu (đo lần 1)»" in chu
    for KBB, khong in (_ngu_canh(), _ngu_canh_hai_ngay(nhanh_ngay_sau=""), _ngu_canh_hai_ngay(co_ngay_dau=False),
                       _ngu_canh_hai_ngay(nhanh_ngay_sau="[khac] = '1'"), _ngu_canh_hai_ngay(ghep=False),
                       _ngu_canh_hai_ngay(nhanh_ngay_sau="", nhanh_kc="")):  # kết cục không nhánh ⇒ không suy được
        b2 = KBB._bang_dac_diem(khong)
        assert not any(d[0].startswith("Khoảng thời gian") for d in b2.dong)
        assert not re.search(_mau_k17("14c"), " ".join(d[0] for d in b2.dong) + " ".join(b2.ghi_chu), re.I)


def test_nap_ngu_canh_doc_logic_nhanh_cua_tu_dien(tmp_path):
    import csv

    import khung_bieu_bang as KBB
    cot = ["Variable / Field Name", "Field Type", "Field Label", "Choices, Calculations, OR Slider Labels",
           "Text Validation Type OR Show Slider Number", "Branching Logic (Show field only if...)"]
    with open(tmp_path / "G5_REDCap_dictionary_X.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(cot)
        w.writerow(["ngay_do_2", "text", "Ngày đo lần 2", "", "date_dmy", "[tai_kham] = '1'"])
        w.writerow(["tuoi", "text", "Tuổi", "", "integer", ""])
    ngu = KBB.nap_ngu_canh(tmp_path, "X", "cohort", muc_tieu=["a"], ma_tran=[])
    assert ngu.bien["ngay_do_2"].kieu == "ngay" and ngu.bien["ngay_do_2"].nhanh == "[tai_kham] = '1'"
    assert ngu.bien["tuoi"].nhanh == ""


def test_bang_muc_tieu_truoc_sau_neu_so_bien_co_theo_lan_do():
    """ts3: K17 STROBE 15 (thuần tập) «thiếu số biến cố theo thời gian» — kết cục nhị phân báo số người có kết cục
    (số biến cố) ở từng lần đo; kết cục liên tục là chỉ số tóm tắt ở từng lần đo."""
    KBB, ngu = _ngu_canh()
    bang = KBB._khung_muc_tieu(ngu, 1, ngu.muc_tieu[0])[0]
    chu = " ".join(d[0] for d in bang.dong) + " " + " ".join(bang.ghi_chu)
    assert re.search(_mau_k17("15"), chu, re.I)
    assert bang.dong[0][0].endswith("số người có kết cục, n (%)") and bang.dong[1][0].endswith("TB ± ĐLC")
    assert "chỉ số tóm tắt (TB ± ĐLC) ở lần đo lúc vào và lần đo sau" in chu
    KBB, lt = _ngu_canh()
    lt.ma_tran = [r for r in lt.ma_tran if r["kieu"] != "nhi_phan"]
    lt.ma_tran[0] = dict(lt.ma_tran[0], vai_tro="ket_cuc_chinh")
    bang_lt = KBB._khung_muc_tieu(lt, 1, lt.muc_tieu[0])[0]
    assert "số biến cố" not in " ".join(bang_lt.ghi_chu)  # không có kết cục nhị phân thì không nói «biến cố»
    KBB, hai = _ngu_canh(ghep=False)
    assert "ở thời kỳ trước và thời kỳ sau" in " ".join(KBB._khung_muc_tieu(hai, 1, hai.muc_tieu[0])[0].ghi_chu)


def test_kich_ban_ghi_ngay_lan_do_sau_cung_nhanh_va_bo_sinh_dung_cua_so():
    """Kịch bản trước–sau hẹn «đo lần 2 ở tháng 6 (± 2 tuần)»: bộ biến có ngày đo lần 2 cùng logic nhánh với kết cục
    lần sau (để khung lập hàng thời gian theo dõi), bộ sinh đặt ngày đó trong cửa sổ, mất dấu ⇒ trống; biến sinh riêng
    không xê dịch số ngẫu nhiên của các biến sẵn có."""
    import datetime as dt

    import gia_lap_bien_the_kho as BTK
    import gia_lap_tron_vong as GLT
    bs = BTK.kich_ban_kho()["thuan_tap_truoc_sau"]["bien_so"]
    assert "ngay_do_sau" in {b[0] for b in bs["bo_bien"]}
    assert bs["meta_bien"]["ngay_do_sau"]["nhanh"] == bs["meta_bien"]["kiem_soat_sau"]["nhanh"]
    assert "ngay_do_sau" in GLT.BIEN_SINH_RIENG
    rows = [{"ngay_vao": "2027-04-01", "tai_kham_t6": 1}, {"ngay_vao": "2027-04-01", "tai_kham_t6": 0}]
    GLT._sinh_bien_rieng(rows, {"bo_bien": [("ngay_do_sau",)]}, "cohort", None, 7)
    khoang = (dt.date.fromisoformat(rows[0]["ngay_do_sau"]) - dt.date(2027, 4, 1)).days
    assert 168 <= khoang <= 196 and rows[1]["ngay_do_sau"] is None


def test_thuan_tap_khong_khai_bien_the_giu_khuon_cu():
    KBB, ngu = _ngu_canh(bien_the="")
    assert "phơi nhiễm" in KBB._bang_dac_diem(ngu).ten
    assert "STROBE" in KBB._so_do(ngu).ten


def test_so_diem_phan_tram_truy_duoc_ve_tep_ket_qua_engine():
    for ten in ("G6_ket_qua.md", "G6_MT1_ha_tt_ket_qua.md", "G6_analysis_summary.json"):
        assert DG.TEP_KET_QUA_GOC.fullmatch(ten), ten
    for ten in ("G6_ghi_chu.md", "ket_qua.md", "G7_ket_qua.md"):
        assert not DG.TEP_KET_QUA_GOC.fullmatch(ten), ten


def test_mo_ta_co_mau_truoc_sau_neu_cong_thuc():
    a = CMB.tinh("before_after", {"hieu_ung": 5, "sd_hieu": 12})["mo_ta"]
    b = CMB.tinh("before_after", {"ket_cuc": "nhi_phan", "p_chi_sau": 0.25, "p_chi_truoc": 0.10})["mo_ta"]
    assert "công thức của Dupont & Plummer 1990" in a and "lực mẫu" in a
    assert "công thức của Connor 1987" in b and "lực mẫu" in b


def _ghi_meta(d, meta):
    import json
    (d / "study_meta.json").write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8", newline="\n")


def test_nap_ngu_canh_coi_mau_g6_cua_bien_the_la_mau_chung(tmp_path):
    """G6 tạo mẫu theo khuôn biến thể (`thiet_ke_hinh`) — nạp ngữ cảnh không được coi mẫu đó là sổ riêng của đề tài."""
    import khung_bieu_bang as KBB
    m = _meta()
    m["gate_params"]["G1"]["bien_the_thiet_ke"]["co_mau"] = {"tham_so": {"ket_cuc": "nhi_phan"}}
    _ghi_meta(tmp_path, m)
    VBD.ghi_mau_so_do_luong("truoc_sau", tmp_path / "SO_DO_LUONG_ZZ.csv")
    ngu = KBB.nap_ngu_canh(tmp_path, "ZZ", ma_tran=[], tu_dien=[])
    assert ngu.bien_the == "before_after" and ngu.ghep_cap and ngu.luong == []


def test_g6_tao_mau_so_do_theo_ghep_cap(tmp_path):
    import hinh_g6 as HG6
    for ghep, co_nhanh in ((None, False), (False, True)):
        d = tmp_path / str(ghep)
        d.mkdir()
        _ghi_meta(d, _meta(ghep_cap=ghep))
        ket: list = []
        HG6._so_do_luong("ZZ", d, d, None, "truoc_sau", ket, "vi")
        import csv
        with (d / "SO_DO_LUONG_ZZ.csv").open(encoding="utf-8") as f:
            hang = list(csv.DictReader(f))
        assert any(r["nhanh"] for r in hang) is co_nhanh
        assert ("Không có lần đo sau" in str(hang)) is (not co_nhanh)
        assert ket and ket[0]["trang_thai"] == "CHUA_DU_SO"


def test_khoi_thiet_ke_truoc_sau_khong_la_khai_niem_cua_tong_hop_g0():
    """G0-T3/T4 (ts3): khối «before-after/pre-post/ITS» là THIẾT KẾ, không là khái niệm của truy vấn.

    Trước vá, khối đó bị tính là khái niệm ⇒ bài phải nêu «before-after» ở tiêu đề mới «trực tiếp» ⇒ 0 bài trực tiếp ⇒
    `kiem_tong_hop` lỗi ⇒ giả lập soạn lại tổng hợp và dựng lại A1 sau G2 ⇒ G0 mới hơn G1 ⇒ G10-AUTO-03 chặn.
    """
    import json

    import gia_lap_van_ban_tac_tu as V

    nen = ROOT / "tests" / "fixtures" / "gia_lap_nen_g0"

    def _q(d):
        return json.loads((nen / d / "_nen.json").read_text(encoding="utf-8"))["query_en"]

    khoi = V.khoi_khai_niem(_q("thuan_tap_truoc_sau"))
    assert len(khoi) == 3
    assert not any(t in V.TU_THIET_KE for k in khoi for t in k)
    for t in ("before-after", "before and after", "pre-post", "controlled before-after studies",
              "uncontrolled before-after", "interrupted time series", "interrupted time series analysis"):
        assert V.khoi_khai_niem(f'(hypertension[tiab]) AND ("{t}"[tiab])') == [["hypertension"]], t
    # truy vấn của thiết kế khác không mang khối trước–sau: số khối khái niệm giữ nguyên
    for d in ("thuan_tap_its", "rct_bat_cheo", "rct_cum", "thuan_tap_song_con"):
        assert len(V.khoi_khai_niem(_q(d))) == 3, d
    # nền G0 thật của biến thể có bài trực tiếp (chạm cả ba khối khái niệm)
    raw = json.loads((nen / "thuan_tap_truoc_sau" / "G0_pubmed_raw.json").read_text(encoding="utf-8"))
    bai = {b["pmid"]: b["title"] for v in raw.values() if isinstance(v, list) for b in v}
    truc_tiep = [p for p, td in bai.items() if V.xep_lien_quan(td, khoi)[0] == "truc_tiep"]
    assert "19321009" in truc_tiep


# ── (CI #529, 05/12/2026) STROBE 1a: tên thiết kế trước–sau trong tiêu đề/tóm tắt
def _strobe_1a(tieu_de: str):
    import tieu_chi_ban_thao as TBT  # noqa: PLC0415

    md = (f"# {tieu_de}\n\n## TIÊU ĐỀ\n\n{tieu_de}\n\n## TÓM TẮT CÓ CẤU TRÚC\n\n**Objective:** Ước lượng thay đổi "
          "tỷ lệ kiểm soát huyết áp.\n\n## PHƯƠNG PHÁP\n\nĐo huyết áp chuẩn hoá lúc vào và sau 6 tháng.\n")
    kq = TBT.doi_chieu_ban_thao(md, "cohort")
    return next(r for r in kq["ket_qua"] if (r.chuan, r.ma) == ("STROBE 2007", "1a"))


@pytest.mark.parametrize("tieu_de, mong", [
    ("Kiểm soát huyết áp sau 6 tháng tham gia chương trình so với lúc vào: nghiên cứu trước–sau không nhóm chứng",
     "dat"),
    ("Blood pressure control after a standardised programme: an uncontrolled before-after study", "dat"),
    ("Kiểm soát huyết áp trước và sau 6 tháng tham gia chương trình chuẩn hoá", "thieu"),
])
def test_strobe_1a_nhan_ten_thiet_ke_truoc_sau(tieu_de, mong):
    """Lượt CI của #529: bản thảo cohort_truoc_sau ghi đúng «nghiên cứu trước–sau không nhóm chứng» ở tiêu đề và tóm tắt
    nhưng K18 báo STROBE 1a «thiếu» vì `THIET_KE_QS` chỉ nhận tên ba thiết kế quan sát cổ điển và ITS. Lời mô tả «trước
    và sau …» không phải tên thiết kế nên vẫn thiếu."""
    r = _strobe_1a(tieu_de)
    assert r.trang_thai == mong, (r.trang_thai, r.thieu)


# ── (CI #529, 05/12/2026) G6-AUTO-15 nhận họ «paired» — G6 của cohort_truoc_sau kẹt nháp sau khi gộp #526
def _tom_ts(**dt):
    return {"loai_dac_thu": "truoc_sau", "dac_thu": dt}


def _nhi_phan(b=14, c=37, p=0.00128, p_mid=0.0012):
    return _tom_ts(kieu_ket_cuc="nhi_phan", n=120, p=p, p_mid=p_mid,
                   bang_cap={"ca_hai_duong": 29, "truoc_duong_sau_am": b, "truoc_am_sau_duong": c,
                             "ca_hai_am": 120 - 29 - b - c})


def test_g6_auto_15_truoc_sau_nhi_phan_mcnemar_doi_chieu_mid_p():
    """Lượt CI của #529: `gia_dinh_mo_hinh.chan_doan` không có nhánh cho phân tích chính trước–sau (họ «paired») ⇒
    «không nhận ra họ mô hình» ⇒ G6-AUTO-15 «chưa đo được» mãi ⇒ G6 DRAFT, G7–G10 bị chặn theo thứ tự. McNemar không có
    mô hình hồi quy; xấp xỉ tiệm cận đối chiếu bằng mid-p bộ máy luôn tính (Fagerland 2013, PMID 23848987)."""
    import gia_dinh_mo_hinh as GD  # noqa: PLC0415

    kiem = GD.chan_doan(_nhi_phan())
    assert [(k["ho"], k["kiem"], k["ket_qua"]) for k in kiem] == [("paired", "mcnemar", "dat")], kiem
    assert "b + c = 51" in kiem[0]["gia_tri"] and "23848987" in kiem[0]["ghi_chu"]
    assert GD.phan_quyet(kiem, None) == (True, [])


def test_g6_auto_15_truoc_sau_nhi_phan_khong_cap_bat_tuong_hop_la_chua_do():
    import gia_dinh_mo_hinh as GD  # noqa: PLC0415

    kiem = GD.chan_doan(_nhi_phan(b=0, c=0, p=None, p_mid=None))
    assert [k["ket_qua"] for k in kiem] == ["chua_do"]
    assert GD.phan_quyet(kiem, None) == (None, [])


@pytest.mark.parametrize("ch, mong, dat", [
    ({"phep": "Shapiro–Wilk", "p": 0.41}, "dat", True),
    ({"phep": "Shapiro–Wilk", "p": 0.003}, "vi_pham", False),
    (None, "chua_do", None),
])
def test_g6_auto_15_truoc_sau_lien_tuc_chuan_cua_hieu(ch, mong, dat):
    """t ghép cặp giả định HIỆU sau − trước chuẩn; bác bỏ ⇒ bộ máy chưa chạy Wilcoxon dấu-hạng ⇒ chặn (không tự đổi
    phép kiểm); tóm tắt không ghi phép kiểm ⇒ chưa đo được (không bao giờ đạt)."""
    import gia_dinh_mo_hinh as GD  # noqa: PLC0415

    kiem = GD.chan_doan(_tom_ts(kieu_ket_cuc="lien_tuc", n=40, chuan_hieu=ch))
    assert [(k["ho"], k["kiem"], k["ket_qua"]) for k in kiem] == [("paired", "chuan_hieu", mong)], kiem
    ket, loi = GD.phan_quyet(kiem, None)
    assert ket is dat
    assert bool(loi) is (dat is False)


@pytest.mark.parametrize("n, phep", [(20, "Shapiro–Wilk"), (60, "D'Agostino–Pearson")])
def test_bo_may_truoc_sau_lien_tuc_ghi_kiem_chuan_cua_hieu(n, phep):
    """Bộ máy ghi phép kiểm chuẩn của hiệu theo cùng quy ước `run_stats_analysis.detect_normality` (n < 50 Shapiro–Wilk,
    n ≥ 50 D'Agostino–Pearson) để G6-AUTO-15 phán từ con số THẬT, không tính lại."""
    import phan_tich_thiet_ke_dac_thu as PT  # noqa: PLC0415
    from scipy import stats  # noqa: PLC0415

    hang = [{"t": 100 + i, "s": 100 + i + (i % 7) - 2.5} for i in range(n)]
    kq = PT.truoc_sau(hang, "t", "s", "lien_tuc")
    d = [r["s"] - r["t"] for r in hang]
    p = (stats.shapiro(d) if n < 50 else stats.normaltest(d))[1]
    assert kq["chuan_hieu"] == {"phep": phep, "p": pytest.approx(float(p))}
    assert PT.truoc_sau(hang[:2], "t", "s", "lien_tuc")["chuan_hieu"] is None
