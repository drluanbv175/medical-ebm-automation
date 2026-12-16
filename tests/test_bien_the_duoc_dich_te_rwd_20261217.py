"""Biến thể DƯỢC DỊCH TỄ HỌC trên dữ liệu thường quy — pharmacoepi_rwd (17/12/2026, phạm vi mọi loại nghiên cứu, loại
6/23).

Sổ phạm vi (`config/pham_vi_loai_nghien_cuu.json`) ghi «dược dịch tễ học trên dữ liệu thu thập thường quy» (RECORD
2015 + RECORD-PE 2018, Langan 2018 BMJ PMID 30429167) là loại chưa có đường trong chuỗi G0–G10. RECORD-PE là phần MỞ
RỘNG của RECORD (vốn mở rộng STROBE) ⇒ K17/K18 CỘNG 15 mục RECORD-PE, giữ STROBE và RECORD. Thiết kế chuẩn của ngành
— người dùng mới, so sánh hoạt chất (Ray 2003 PMID 14585769; Lund 2015 PMID 26954351) — hiệu chỉnh nhiễu còn lại bằng
điểm xu hướng ⇒ biến thể KẾ THỪA bộ máy IPTW (`propensity_weighting`, cơ chế `bien_the_thiet_ke._ke_thua`).
Mỗi test khoá một hành vi:

  · mục sổ kế thừa đủ khoá của gốc, thêm 9 mục RECORD-PE và chuẩn báo cáo riêng; bí danh; KHÔNG vào tập ICMJE;
  · bộ tính G3 của biến thể kế thừa ra đúng số của gốc;
  · K17/K18 CỘNG RECORD-PE 2018 vào STROBE + RECORD (không thay, không kéo sang IPTW thường); bảng kiểm chính G7 vẫn
    là STROBE; bảng K17 đủ 15 mục; 7.1.e chỉ bật khi đề tài phân tích theo liều;
  · mục biến thể in ở ĐÚNG phần đề cương mà RECORD-PE chấm — tiêu chuẩn vào ở 4.x.1 (6.1.a), định nghĩa phơi nhiễm
    thuốc ở 4.5 (7.1.a); dồn ở 4.1 ⇒ K17 báo thiếu; hai mục kế hoạch bàn luận (19.1.a, 20.a) đạt nhờ đoạn Hạn chế;
  · bản thảo G7: hệ thống y tế–nguồn đơn ở Tóm tắt, lời khai tác giả cho 19.1.a và 20.a ở Bàn luận;
  · kịch bản giả lập dùng nền G0 của thuần tập phơi nhiễm, người dùng mới PPI so với người dùng mới thuốc kháng H2.
"""
from __future__ import annotations

import re
import sys
import types
from pathlib import Path

import pytest

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE / "tools"))

import bien_the_thiet_ke as BT  # noqa: E402
import co_mau_bien_the as CMB  # noqa: E402
import gia_lap_bien_the_kho as BTK  # noqa: E402
import kiem_chuan_de_cuong_theo_muc as K  # noqa: E402
import pham_vi_nghien_cuu as PV  # noqa: E402
import run_g7_auto as G7  # noqa: E402
import sinh_de_cuong_nop_hoi_dong as SD  # noqa: E402
import tieu_chi_ban_thao as TBT  # noqa: E402
import tieu_chi_chuan_de_cuong as TCD  # noqa: E402

RW, PW = "pharmacoepi_rwd", "propensity_weighting"
_KB = BTK.kich_ban_kho()
KB_RW, KB_PW = _KB["thuan_tap_duoc_dich_te_rwd"], _KB["thuan_tap_diem_xu_huong"]
RIENG = ["thiet_ke_duoc_dich_te", "so_do_thiet_ke", "tieu_chuan_vao_nghien_cuu", "dinh_nghia_phoi_nhiem_thuoc",
         "cua_so_phoi_nhiem", "nhom_so_sanh_hoat_chat", "he_thong_y_te_nguon_don", "kiem_gia_dinh_phan_tich",
         "nhieu_cach_phan_tich"]
MUC_RECORD_PE = {"4.a", "4.b", "6.1.a", *(f"7.1.{c}" for c in "abcdefg"), "8.a", "12.1.a", "12.1.b", "19.1.a",
                 "20.a"}


def _meta(kb: dict) -> dict:
    return {"gate_params": {"G1": {"design": "cohort", BT.KHOA_G1: kb["pi"]["G1"]["bien_the_thiet_ke"]}}}


# ═══════════════════════════════════ sổ biến thể
def test_duoc_dich_te_ke_thua_bo_may_iptw_va_them_muc_record_pe():
    rw, pw = BT.BIEN_THE[RW], BT.BIEN_THE[PW]
    assert rw["bo_may"] == PW and BT.bo_may(RW) == PW
    for khoa in ("phuong_phap_sap4", "thiet_ke_hinh", "hinh_2_g10", "co_mau", "nguon_co_mau", "danh_gia_sai_lech",
                 "ma_chuoi"):
        assert rw[khoa] == pw[khoa], khoa
    assert rw["sap_g4"]["quan_the"] == pw["sap_g4"]["quan_the"]
    assert [k for k, _ in BT.muc_rieng(RW)] == RIENG
    assert rw["muc"][len(RIENG):] == pw["muc"]  # vẫn phải khai đủ yếu tố thiết kế của bộ máy IPTW
    assert [c[0] for c in rw["chuan_bao_cao"]] == ["RECORD-PE 2018"] and rw["chuan_bao_cao"][0][2] == "30429167"
    assert "new-user" in rw["nhan_thiet_ke"] and "routinely collected" in rw["nhan_thiet_ke"]
    assert {"14585769", "26954351"} <= {c[2] for c in rw["nguon_phuong_phap"]}  # Ray 2003 · Lund 2015


@pytest.mark.parametrize("pin", ["pharmacoepi_rwd", "pharmacoepidemiology", "dược dịch tễ học", "duoc_dich_te",
                                 "active_comparator_new_user", "acnu"])
def test_bi_danh_duoc_dich_te(pin):
    assert BT.goi_y_tu_pin(pin) == (RW, "cohort")


def test_duoc_dich_te_khong_vao_tap_icmje():
    """Quan sát: người nghiên cứu không phân bổ thuốc ⇒ không phải thử nghiệm lâm sàng theo ICMJE."""
    assert RW not in BT.BIEN_THE_CAN_KHAI_ICMJE and RW not in BT.BIEN_THE_THU_NGHIEM_ICMJE


def test_khoi_kich_ban_dat_va_thieu_yeu_to_record_pe_thi_bao():
    assert BT.kiem(_meta(KB_RW)) == []
    k = dict(KB_RW["pi"]["G1"]["bien_the_thiet_ke"])
    for khoa in ("nhom_so_sanh_hoat_chat", "cua_so_phoi_nhiem", "can_bang"):  # 2 mục RECORD-PE + 1 của IPTW
        k2 = {x: v for x, v in k.items() if x != khoa}
        loi = BT.kiem({"gate_params": {"G1": {"design": "cohort", BT.KHOA_G1: k2}}})
        assert any(f"thiếu «{khoa}»" in x for x in loi), (khoa, loi)


def test_bo_tinh_g3_duoc_dich_te_ra_dung_so_cua_iptw():
    ts = KB_PW["pi"]["G1"]["bien_the_thiet_ke"]["co_mau"]["tham_so"]
    a, b = CMB.tinh(RW, ts), CMB.tinh(PW, ts)
    assert a["ket_qua"] == b["ket_qua"] and a["ket_qua"] is not None
    assert RW in CMB.BIEN_THE_CO_BO_TINH
    assert BT._kiem_bo_tinh(RW, {}) and BT._kiem_bo_tinh(RW, {}) == [
        x.replace(PW, RW) for x in BT._kiem_bo_tinh(PW, {})]


def test_k17_k18_cong_record_pe_giu_strobe_record_khong_keo_sang_iptw():
    van = KB_RW["pi"]["G1"]["bien_the_thiet_ke"]["he_thong_y_te_nguon_don"]  # nêu nguồn dữ liệu thường quy
    k17_rw = [c for c, _ in K.chuan_ap_dung("cohort", van, RW)]
    k17_pw = [c for c, _ in K.chuan_ap_dung("cohort", van, PW)]
    assert {"STROBE 2007", "RECORD 2015", "RECORD-PE 2018"} <= set(k17_rw)
    assert "RECORD-PE 2018" not in k17_pw and "STROBE 2007" in k17_pw
    k18_rw = [c for c, _ in TBT.chuan_ap_dung_ban_thao("cohort", van, bien_the=RW)]
    k18_pw = [c for c, _ in TBT.chuan_ap_dung_ban_thao("cohort", van, bien_the=PW)]
    assert {"STROBE 2007", "RECORD-PE 2018"} <= set(k18_rw)
    assert "RECORD-PE 2018" not in k18_pw and "STROBE 2007" in k18_pw


def test_bang_kiem_chinh_g7_cua_duoc_dich_te_van_la_strobe():
    """RECORD-PE là phần mở rộng ⇒ không có bảng thay bài báo: bảng kiểm CHÍNH đính kèm bản thảo vẫn là STROBE."""
    assert G7.CHUAN_K18_BANG_KIEM["cohort"] == "STROBE 2007"
    assert G7.chuan_bai_bao_bien_the_g7("cohort", RW) == ""
    assert "RECORD-PE 2018" not in K._THAY_BOI_BIEN_THE


def test_k17_record_pe_du_15_muc_bo_sung_cua_bang_1():
    assert set(TCD.BANG["RECORD-PE 2018"][0]) == MUC_RECORD_PE
    assert {m.ma for m in K.danh_sach_muc("RECORD-PE 2018", "cohort")} == MUC_RECORD_PE


def test_k17_record_pe_7_1_e_chi_bat_khi_phan_tich_theo_lieu():
    """7.1.e chỉ áp khi đề tài xét liều thuốc — đề tài so nhóm khởi trị không phân tích liều thì mục không được chấm
    thiếu (nếu không, mọi đề cương dược dịch tễ đều đỏ oan)."""
    m = next(x for x in K.danh_sach_muc("RECORD-PE 2018", "cohort") if x.ma == "7.1.e")
    khong_lieu = "So sánh nhóm khởi trị PPI với kháng H2 theo nhóm ban đầu."
    assert m.ap_dung_khi and not re.search(m.ap_dung_khi, khong_lieu, re.I)
    assert re.search(m.ap_dung_khi, "Phân tích nguy cơ theo liều tích luỹ của thuốc.", re.I)


def test_sap_6_khai_xu_ly_nguoi_mat_dau_va_van_la_ca_day_du():
    """Lượt trọn vòng 3 (17/12/2026): đề cương nộp đỏ K17 STROBE 12d «xử lý mất theo dõi» — khối SAP §6 của bộ máy IPTW
    không nói về người mất dấu, kịch bản (đúng) không loại người theo thời gian theo dõi tương lai. Biến thể khai riêng
    câu §6: người mất dấu trước mốc đánh giá kết cục thiếu kết cục, phân tích chính vẫn là ca đầy đủ (bộ đọc hợp đồng
    SAP phải hiểu là complete_case); IPTW thường giữ câu cũ."""
    import hop_dong_sap as HDS  # noqa: PLC0415

    cl, gd = BT.BIEN_THE[RW]["sap_g4"]["du_lieu_thieu"]
    assert re.search(r"mất dấu", cl) and gd == BT.BIEN_THE[PW]["sap_g4"]["du_lieu_thieu"][1]
    assert "mất dấu" not in BT.BIEN_THE[PW]["sap_g4"]["du_lieu_thieu"][0]
    kq = HDS._du_lieu_thieu({"Chiến lược": cl}, cl)
    assert kq["phuong_phap"] == "complete_case" and kq["phan_tich_chinh"] == "complete_case"
    n = types.SimpleNamespace(thiet_ke="cohort", sap_text=f"### §6 DỮ LIỆU THIẾU\n\n- **Chiến lược:** {cl}  \n",
                              g1={"exclusion_criteria": []}, ma_tran=[])
    dong = SD.xu_ly_mat_theo_doi(n)
    assert len(dong) == 1 and "người mất dấu" in dong[0] and "………" not in dong[0]


# ═══════════════════════════════════ đặt mục đúng phần đề cương
def _n_gia(kb: dict) -> types.SimpleNamespace:
    return types.SimpleNamespace(meta=_meta(kb), thiet_ke="cohort", g3cp={}, sap_text="",
                                 g1={"objectives": ["Ước lượng hiệu nguy cơ"]}, s=lambda *_a: None,
                                 td=types.SimpleNamespace(thay=lambda x: x, so=lambda _p: 21, thu_tu=[]))


def test_nhom_dat_cho_record_pe_dung_phan_chuan_cham():
    rw = BT.BIEN_THE[RW]
    assert rw["muc_tieu_chuan_chon"] == ("tieu_chuan_vao_nghien_cuu",)
    assert rw["muc_tai_phoi_nhiem"] == ("dinh_nghia_phoi_nhiem_thuoc", "cua_so_phoi_nhiem", "nhom_so_sanh_hoat_chat")
    assert rw["muc_tai_tom_tat"] == ("he_thong_y_te_nguon_don",)
    assert not rw.get("muc_tai_tong_quan") and not rw.get("muc_tai_cau_hoi") and not rw.get("muc_tai_bien_so")
    assert [(k, c) for k, _n, c in rw["bao_cao_tac_gia"]] == [
        ("muc_ghi_nhan_thuoc", "ban_luan_ap_dung"), ("nhieu_do_chi_dinh", "ban_luan_ap_dung")]


def test_khoi_4_1_giu_thiet_ke_so_do_he_thong_gia_dinh_nhieu_cach_phan_tich():
    khoi41 = "\n".join(SD.khoi_bien_the_thiet_ke(_n_gia(KB_RW)))
    for nhan in ("Thiết kế cụ thể và các đặc điểm thiết kế", "Sơ đồ thiết kế minh hoạ", "Hệ thống y tế và cơ chế",
                 "Phương pháp kiểm các giả định", "Mô tả và biện minh việc dùng nhiều thiết kế",
                 "Chuẩn báo cáo riêng của thiết kế: RECORD-PE 2018"):
        assert nhan in khoi41, nhan
    for nhan in ("Tiêu chuẩn vào nghiên cứu theo thứ tự", "Cách xây dựng định nghĩa phơi nhiễm thuốc",
                 "Cửa sổ thời gian một người", "Nhóm so sánh và lý do chọn"):
        assert nhan not in khoi41, nhan


def _md(o_41: bool, n: types.SimpleNamespace, han_che: str = "") -> str:
    tc = SD.dong_tieu_chuan_bien_the(n)
    pn = SD.dong_muc_bien_the(n, "muc_tai_phoi_nhiem")

    def o(x):
        return [] if o_41 else x
    return "\n".join([
        "# 1. ĐẶT VẤN ĐỀ", "", "Khoảng trống bằng chứng.", "",
        "# 4. ĐỐI TƯỢNG VÀ PHƯƠNG PHÁP", "", "## 4.1. Thiết kế nghiên cứu", "", *((tc + pn) if o_41 else []), "",
        "## 4.3. Đối tượng nghiên cứu", "", "### 4.3.1. Tiêu chuẩn lựa chọn", "", *o(tc), "",
        "## 4.5. Phơi nhiễm và nhóm so sánh", "", *o(pn), "",
        "# 5. DỰ KIẾN BÀN LUẬN", "", "## 5.5. Hạn chế", "", han_che, ""])


def _trang_thai(van: str) -> dict:
    kq = K.doi_chieu(van, "cohort", bien_the=RW)
    return {r.ma: r.trang_thai for r in kq["ket_qua"] if r.chuan == "RECORD-PE 2018"}


def test_k17_record_pe_dat_khi_muc_o_dung_phan_va_thieu_khi_don_o_4_1():
    """Khuôn đề cương nhỏ: cùng các câu ở phần đúng ⇒ 6.1.a (tiêu chuẩn vào) và 7.1.a, 7.1.b (định nghĩa phơi nhiễm
    thuốc, nguồn đơn) đạt; dồn ở 4.1 ⇒ thiếu (tiêu chuẩn vào không thuộc Đối tượng, định nghĩa phơi nhiễm không thuộc
    mục Phơi nhiễm)."""
    n = _n_gia(KB_RW)
    dat, don = _trang_thai(_md(False, n)), _trang_thai(_md(True, n))
    for ma in ("6.1.a", "7.1.a", "7.1.b"):
        assert dat[ma] == "dat", (ma, dat[ma])
        assert don[ma] == "thieu", (ma, don[ma])


def test_k17_record_pe_ke_hoach_ban_luan_dat_nho_doan_han_che_cua_g10():
    """19.1.a (mức ghi nhận thuốc) và 20.a (nhiễu do chỉ định) là KẾ HOẠCH bàn luận ở đề cương — đoạn Hạn chế của đề
    cương nộp lấy từ `dac_ta_G10.limitations`; câu viết KHÔNG có chữ phủ định ngay trước cụm khớp
    (`_PHU_DINH_TRUOC`)."""
    n = _n_gia(KB_RW)
    han_che = KB_RW["ho_so_tron_vong"]["dac_ta_G10"]["limitations"]
    co, khong = _trang_thai(_md(False, n, han_che)), _trang_thai(_md(False, n, "Một cơ sở ngoại trú."))
    for ma in ("19.1.a", "20.a"):
        assert co[ma] == "dat", (ma, co[ma])
        assert khong[ma] != "dat", (ma, khong[ma])


def test_kich_ban_gia_tri_muc_khong_lap_nhan():
    """Bộ sinh in «<nhãn mục>: <giá trị>» ⇒ giá trị mở đầu bằng hai chữ đầu của nhãn thành nhãn lặp (đề cương, G7)."""
    import unicodedata  # noqa: PLC0415

    khoi = KB_RW["pi"]["G1"][BT.KHOA_G1]
    for khoa, nhan in BT.muc_rieng(RW):
        dau = " ".join(unicodedata.normalize("NFC", nhan).casefold().split()[:2])
        gia_tri = unicodedata.normalize("NFC", str(khoi.get(khoa) or "")).casefold()
        assert gia_tri and not gia_tri.startswith(dau), (khoa, gia_tri[:80])


def test_kich_ban_nguoi_dung_moi_so_sanh_hoat_chat_quy_bien_co_theo_khoi_tri():
    """Người dùng mới (khoảng rửa 12 tháng), nhóm so sánh hoạt chất cùng chỉ định, biến cố quy theo thuốc khởi trị ban
    đầu — điều RECORD-PE 4.a, 7.1.c–d, 7.1.f–g đòi khai rõ; mọi mục RECORD-PE 4.a–12.1.b có yếu tố khớp."""
    khoi = KB_RW["pi"]["G1"][BT.KHOA_G1]
    assert re.search(r"khoảng rửa thuốc\s+12 tháng", khoi["thiet_ke_duoc_dich_te"])
    assert "cùng chỉ định" in khoi["nhom_so_sanh_hoat_chat"]
    assert "quy cho thuốc khởi trị ban đầu" in khoi["cua_so_phoi_nhiem"]
    assert "cùng ngày mốc 0 bị loại" in khoi["nhom_so_sanh_hoat_chat"]
    van = "\n".join(str(v) for v in khoi.values())
    for m in K.danh_sach_muc("RECORD-PE 2018", "cohort"):
        if m.ma in ("7.1.e", "19.1.a", "20.a"):
            continue
        for y in m.yeu_to:
            assert re.search(y.mau, van, re.IGNORECASE), (m.ma, y.ten)


def test_kich_ban_menh_de_nhieu_cach_phan_tich_neo_vao_dac_ta_g6():
    """Mục RECORD-PE 12.1.b in ở SAP §18 là mệnh đề phân tích PHỤ (`chay_sap_g6.kiem_phu_sap`): phải chép NGUYÊN VĂN
    cụm neo của phân tích ATT (đặc tả `DN_att`, SAP §9), nếu không G6 từ chối chạy, G6.5 sập (KeyError dx_smd_max)."""
    van = KB_RW["pi"]["G1"][BT.KHOA_G1]["nhieu_cach_phan_tich"].casefold()
    neo = {a["id"]: a["sap_neo"] for a in KB_RW["ho_so_tron_vong"]["g6"]}
    assert neo["DN_att"].casefold() in van


# ═══════════════════════════════════ bản thảo G7
def _meta_g7(loi: dict | None) -> dict:
    m = _meta(KB_RW)
    m["gate_params"]["G7"] = {"bien_the_bao_cao": loi or {}}
    return m


def test_g7_tom_tat_va_ban_luan_co_dung_muc():
    loi = KB_RW["ho_so_tron_vong"]["tac_gia_G7"]["bien_the_bao_cao"]
    ra = G7._khoi_bien_the_ke_thua_g7(_meta_g7(loi), "cohort")
    pp, bl = ("\n".join(ra[k]) for k in ("phuong_phap_3", "ban_luan_ap_dung"))
    assert "RECORD-PE 2018" in pp and "*Nhóm so sánh và lý do chọn;" in pp
    assert "*Mức cơ sở dữ liệu ghi nhận đầy đủ phơi nhiễm thuốc" in bl and "*Khả năng nhiễu do chỉ định" in bl
    assert "[CẦN" not in bl
    tt = [x for x in ra["tom_tat"] if x]
    assert len(tt) == 1 and "hệ thống thông tin bệnh viện" in tt[0]


def test_g7_thieu_loi_khai_thi_hai_o_can():
    ra = G7._khoi_bien_the_ke_thua_g7(_meta_g7({}), "cohort")
    dong = [x for x in ra["ban_luan_ap_dung"] if x]
    assert len(dong) == 2 and all("[CẦN —" in x and "gate_params.G7.bien_the_bao_cao." in x for x in dong)


# ═══════════════════════════════════ kịch bản + sổ phạm vi
def test_kich_ban_dung_nen_g0_thuan_tap_va_hai_nhom_nguoi_dung_moi():
    assert KB_RW["study"] == KB_PW["study"] and KB_RW["nen_g0_tu"] == "thuan_tap_phoi_nhiem"
    assert KB_RW["id_test"] == "cohort_duoc_dich_te_rwd"
    assert KB_RW["pi"]["G1"]["bien_the_thiet_ke"]["ma"] == RW
    g1 = KB_RW["pi"]["G1"]
    assert "kháng thụ thể H2" in g1["comparator"] and "người dùng mới" in g1["inclusion_criteria"][2]
    assert set(KB_RW["ho_so_tron_vong"]["tac_gia_G7"]["bien_the_bao_cao"]) == {
        k for k, _n, _c in BT.BIEN_THE[RW]["bao_cao_tac_gia"]}
    assert "RECORD-PE 2018" in KB_RW["ho_so_tron_vong"]["phan_bien_G8"]["checklist"]
    assert KB_PW["pi"]["G1"]["bien_the_thiet_ke"]["ma"] == PW  # kịch bản gốc không bị đổi
    assert KB_PW["pi"]["G1"]["comparator"] != g1["comparator"]


def test_so_pham_vi_do_duoc_dich_te_tron_vong():
    x = {r["ma"]: r for r in PV.do(BASE)["loai"]}[RW]
    assert x["trang_thai"] == PV.TRON_VONG, x["ly_do"]
    assert x["kich_ban_dat"] == ["cohort_duoc_dich_te_rwd"]
