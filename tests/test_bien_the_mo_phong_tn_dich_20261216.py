"""Biến thể MÔ PHỎNG THỬ NGHIỆM ĐÍCH — target_trial_emulation (16/12/2026, phạm vi mọi loại nghiên cứu, loại 5/23).

Sổ phạm vi (`config/pham_vi_loai_nghien_cuu.json`) ghi «mô phỏng thử nghiệm đích» (TARGET 2025, Cashin 2025, BMJ PMID
40903028 · JAMA PMID 40899949) là loại chưa có đường trong chuỗi G0–G10. TARGET phạm vi «thử nghiệm đích song song,
phân bổ ngẫu nhiên từng người, hiệu chỉnh nhiễu nền» ⇒ biến thể mới KẾ THỪA bộ máy IPTW (`propensity_weighting`, cơ
chế `bien_the_thiet_ke._ke_thua`). TARGET tự nhận là hướng dẫn ĐỘC LẬP ⇒ K17/K18 chấm TARGET THAY STROBE/RECORD.
Mỗi test khoá một hành vi:

  · mục sổ kế thừa đủ khoá của gốc, thêm 10 cặp «đặc tả | mô phỏng» của TARGET và chuẩn báo cáo riêng; bí danh; KHÔNG
    vào tập ICMJE (quan sát, không phân bổ can thiệp);
  · bộ tính G3 của biến thể kế thừa ra đúng số của gốc;
  · K17/K18 áp TARGET 2025 THAY STROBE/RECORD cho biến thể (không kéo sang IPTW thường);
  · mục biến thể in ở ĐÚNG phần đề cương mà TARGET chấm — lý do mô phỏng ở Tổng quan (mục 4), câu hỏi nhân quả cạnh
    câu hỏi nghiên cứu (3), tiêu chuẩn chọn ở 4.x.1 (6a/7a), chiến lược điều trị ở 4.5 (6b/7b), kết cục và giả định
    định danh ở Biến số (6e/7e, 7g.ii); nguồn dữ liệu, phân nhóm–mốc 0, tương phản nhân quả, phân tích bổ sung ở 4.1.
    Cùng các câu dồn ở 4.1 ⇒ K17 báo thiếu;
  · bản thảo G7: lý do mô phỏng + câu hỏi nhân quả ở Giới thiệu, nguồn dữ liệu ở Tóm tắt (TARGET 1b), lời khai tác
    giả cho TARGET 10, 11 (Kết quả) và 16 (Bàn luận); K18 ghi đè TARGET 1a, 1b, 1c, 10, 15;
  · kịch bản giả lập dùng nền G0 của thuần tập phơi nhiễm, thiết kế người mới khởi trị, mốc 0 thẳng hàng.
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

TT, PW = "target_trial_emulation", "propensity_weighting"
_KB = BTK.kich_ban_kho()
KB_TT, KB_PW = _KB["thuan_tap_mo_phong_tn_dich"], _KB["thuan_tap_diem_xu_huong"]
RIENG = ["ly_do_mo_phong", "cau_hoi_nhan_qua", "nguon_du_lieu", "tieu_chuan_thu_nghiem_dich", "chien_luoc_dieu_tri",
         "phan_nhom_moc_khoi_dau", "ket_cuc_thu_nghiem_dich", "tuong_phan_nhan_qua", "gia_dinh_dinh_danh",
         "phan_tich_bo_sung_mo_phong"]


def _meta(kb: dict) -> dict:
    return {"gate_params": {"G1": {"design": "cohort", BT.KHOA_G1: kb["pi"]["G1"]["bien_the_thiet_ke"]}}}


# ═══════════════════════════════════ sổ biến thể
def test_mo_phong_ke_thua_bo_may_iptw_va_them_cap_dac_ta_mo_phong():
    tt, pw = BT.BIEN_THE[TT], BT.BIEN_THE[PW]
    assert tt["bo_may"] == PW and BT.bo_may(TT) == PW
    for khoa in ("phuong_phap_sap4", "sap_g4", "thiet_ke_hinh", "hinh_2_g10", "co_mau", "nguon_co_mau",
                 "danh_gia_sai_lech", "ma_chuoi"):
        assert tt[khoa] == pw[khoa], khoa
    assert [k for k, _ in BT.muc_rieng(TT)] == RIENG
    assert tt["muc"][len(RIENG):] == pw["muc"]  # vẫn phải khai đủ yếu tố thiết kế của bộ máy IPTW
    assert [c[0] for c in tt["chuan_bao_cao"]] == ["TARGET 2025"] and tt["chuan_bao_cao"][0][2] == "40903028"
    assert "emulating a target trial" in tt["nhan_thiet_ke"]
    assert "26994063" in {c[2] for c in tt["nguon_phuong_phap"]}  # Hernán & Robins 2016 — khung hai bước


@pytest.mark.parametrize("pin", ["target_trial_emulation", "target_trial", "tte", "mô phỏng thử nghiệm đích",
                                 "thu_nghiem_dich"])
def test_bi_danh_mo_phong(pin):
    assert BT.goi_y_tu_pin(pin) == (TT, "cohort")


def test_bi_danh_target_tran_khong_nhan():
    """«TARGET» trần là từ thường (đích, mục tiêu) — không được tự hiểu thành biến thể."""
    assert BT.goi_y_tu_pin("TARGET") is None


def test_mo_phong_khong_vao_tap_icmje():
    """Quan sát: người nghiên cứu không phân bổ can thiệp ⇒ không phải thử nghiệm lâm sàng theo ICMJE."""
    assert TT not in BT.BIEN_THE_CAN_KHAI_ICMJE and TT not in BT.BIEN_THE_THU_NGHIEM_ICMJE


def test_khoi_kich_ban_dat_va_thieu_yeu_to_target_thi_bao():
    assert BT.kiem(_meta(KB_TT)) == []
    k = dict(KB_TT["pi"]["G1"]["bien_the_thiet_ke"])
    for khoa in ("tuong_phan_nhan_qua", "phan_nhom_moc_khoi_dau", "can_bang"):  # 2 mục TARGET + 1 của IPTW
        k2 = {x: v for x, v in k.items() if x != khoa}
        loi = BT.kiem({"gate_params": {"G1": {"design": "cohort", BT.KHOA_G1: k2}}})
        assert any(f"thiếu «{khoa}»" in x for x in loi), (khoa, loi)


def test_bo_tinh_g3_mo_phong_ra_dung_so_cua_iptw():
    ts = KB_PW["pi"]["G1"]["bien_the_thiet_ke"]["co_mau"]["tham_so"]
    a, b = CMB.tinh(TT, ts), CMB.tinh(PW, ts)
    assert a["ket_qua"] == b["ket_qua"] and a["ket_qua"] is not None
    assert TT in CMB.BIEN_THE_CO_BO_TINH
    # cửa G3 (`_kiem_bo_tinh`): biến thể có bộ tính ⇒ thiếu tham số là lỗi, không im lặng qua
    assert BT._kiem_bo_tinh(TT, {}) and BT._kiem_bo_tinh(TT, {}) == [
        x.replace(PW, TT) for x in BT._kiem_bo_tinh(PW, {})]


def test_k17_k18_ap_target_thay_strobe_record_khong_keo_sang_iptw():
    k17_tt = [c for c, _ in K.chuan_ap_dung("cohort", "", TT)]
    k17_pw = [c for c, _ in K.chuan_ap_dung("cohort", "", PW)]
    assert "TARGET 2025" in k17_tt and "STROBE 2007" not in k17_tt and "RECORD 2015" not in k17_tt
    assert "TARGET 2025" not in k17_pw and "STROBE 2007" in k17_pw
    k18_tt = [c for c, _ in TBT.chuan_ap_dung_ban_thao("cohort", "", bien_the=TT)]
    k18_pw = [c for c, _ in TBT.chuan_ap_dung_ban_thao("cohort", "", bien_the=PW)]
    assert "TARGET 2025" in k18_tt and "STROBE 2007" not in k18_tt
    assert "TARGET 2025" not in k18_pw and "STROBE 2007" in k18_pw


def test_bang_kiem_chinh_g7_cua_mo_phong_la_target_khong_phai_strobe():
    """Bảng thay K18 (`THAY_BAI_BAO_BOI_BIEN_THE`) quyết định bảng kiểm CHÍNH đính kèm bản thảo G7/G8: K18 tự lọc
    STROBE qua bảng K17 nên chỉ ở đây mới thấy bảng thay bài báo — thiếu nó, bản thảo mô phỏng kèm bảng kiểm STROBE."""
    assert G7.CHUAN_K18_BANG_KIEM["cohort"] == "STROBE 2007"
    assert G7.chuan_bai_bao_bien_the_g7("cohort", TT) == "TARGET 2025"
    assert G7.chuan_bai_bao_bien_the_g7("cohort", PW) == ""


def test_k17_target_du_21_muc_va_hai_cot_dac_ta_mo_phong():
    ma = list(TCD.BANG["TARGET 2025"][0])
    so = {re.match(r"\d+", x).group() for x in ma}
    assert so == {str(i) for i in range(1, 22)}  # đủ 21 mục của Bảng 2 TARGET
    for chu in "abcdefgh":  # mục 6a–h (đặc tả) có cặp 7a–h (mô phỏng)
        assert f"6{chu}" in ma and any(x.startswith(f"7{chu}") for x in ma), chu
    assert {"7g.i", "7g.ii", "7h.i", "7h.ii"} <= set(ma)


# ═══════════════════════════════════ đặt mục đúng phần đề cương
def _n_gia(kb: dict) -> types.SimpleNamespace:
    return types.SimpleNamespace(meta=_meta(kb), thiet_ke="cohort", g3cp={}, sap_text="",
                                 g1={"objectives": ["Ước lượng hiệu nguy cơ"]}, s=lambda *_a: None,
                                 td=types.SimpleNamespace(thay=lambda x: x, so=lambda _p: 21, thu_tu=[]))


def test_nhom_dat_cho_target_dung_phan_chuan_cham():
    tt = BT.BIEN_THE[TT]
    assert tt["muc_tai_tong_quan"] == ("ly_do_mo_phong",) and tt["muc_tai_cau_hoi"] == ("cau_hoi_nhan_qua",)
    assert tt["muc_tieu_chuan_chon"] == ("tieu_chuan_thu_nghiem_dich",)
    assert tt["muc_tai_phoi_nhiem"] == ("chien_luoc_dieu_tri",)
    assert tt["muc_tai_bien_so"] == ("ket_cuc_thu_nghiem_dich", "gia_dinh_dinh_danh")
    assert tt["muc_tai_tom_tat"] == ("nguon_du_lieu",)
    assert [(k, c) for k, _n, c in tt["bao_cao_tac_gia"]] == [
        ("theo_doi_thuc_te", "ket_qua"), ("du_lieu_thieu_thuc_te", "ket_qua"),
        ("khac_biet_dich_mo_phong", "ban_luan_ap_dung")]


def test_khoi_4_1_chi_con_nguon_phan_nhom_tuong_phan_phan_tich_bo_sung():
    khoi41 = "\n".join(SD.khoi_bien_the_thiet_ke(_n_gia(KB_TT)))
    for nhan in ("Nguồn dữ liệu:", "Phân nhóm và mốc khởi đầu theo dõi", "Tương phản nhân quả quan tâm",
                 "Phân tích bổ sung đánh giá độ vững", "Chuẩn báo cáo riêng của thiết kế: TARGET 2025"):
        assert nhan in khoi41, nhan
    for nhan in ("Lý do mô phỏng thử nghiệm đích", "Câu hỏi nhân quả theo đề cương", "Tiêu chuẩn chọn của thử nghiệm",
                 "Các chiến lược điều trị so sánh", "Kết cục của thử nghiệm đích", "Giả định định danh"):
        assert nhan not in khoi41, nhan


def test_k17_target_dat_khi_muc_o_dung_phan_va_thieu_khi_don_o_4_1():
    """Khuôn đề cương nhỏ: cùng các câu ở phần đúng ⇒ TARGET 3, 4, 6a, 7a, 6e, 7e, 7g.ii đạt; dồn ở 4.1 ⇒ thiếu (lý do
    mô phỏng ở 4.1 không thuộc Tổng quan; câu hỏi nhân quả không nằm trong chương Mục tiêu…)."""
    n = _n_gia(KB_TT)
    tq = SD.dong_muc_bien_the(n, "muc_tai_tong_quan", gach_dau=False)
    ch = SD.dong_muc_bien_the(n, "muc_tai_cau_hoi", gach_dau=False)
    tc = SD.dong_tieu_chuan_bien_the(n)
    pn = SD.dong_muc_bien_the(n, "muc_tai_phoi_nhiem")
    bs = SD.dong_muc_bien_the(n, "muc_tai_bien_so")

    def md(o_41: bool) -> str:
        def o(x):
            return [] if o_41 else x
        return "\n".join([
            "# 1. ĐẶT VẤN ĐỀ", "", "Khoảng trống bằng chứng.", "",
            "# 2. MỤC TIÊU NGHIÊN CỨU", "", "## 2.1. Mục tiêu", "", "1. Ước lượng hiệu nguy cơ.", "",
            "## 2.2. Câu hỏi nghiên cứu", "", *o(ch), "",
            "# 3. TỔNG QUAN", "", "Bằng chứng [3].", "", *o(tq), "",
            "# 4. ĐỐI TƯỢNG VÀ PHƯƠNG PHÁP", "", "## 4.1. Thiết kế nghiên cứu", "",
            *((tq + ch + tc + pn + bs) if o_41 else []), "",
            "## 4.3. Đối tượng nghiên cứu", "", "### 4.3.1. Tiêu chuẩn lựa chọn", "", *o(tc), "",
            "## 4.5. Phơi nhiễm và nhóm so sánh", "", *o(pn), "",
            "## 4.6. Biến số và chỉ số nghiên cứu", "", *o(bs), ""])

    def trang_thai(van: str) -> dict:
        kq = K.doi_chieu(van, "cohort", bien_the=TT)
        return {r.ma: r.trang_thai for r in kq["ket_qua"] if r.chuan == "TARGET 2025"}

    dat, don = trang_thai(md(False)), trang_thai(md(True))
    for ma in ("3", "4", "6a", "7a", "6e", "7e", "7g.ii"):
        assert dat[ma] == "dat", (ma, dat[ma])
        assert don[ma] == "thieu", (ma, don[ma])
    for ma in ("1a", "1b", "1c", "10", "15"):  # chỉ có ở bài báo — K17 không chấm đề cương
        assert dat[ma] == "bao_cao", (ma, dat[ma])


def test_kich_ban_gia_tri_muc_khong_lap_nhan():
    """Bộ sinh in «<nhãn mục>: <giá trị>» ⇒ giá trị mở đầu bằng hai chữ đầu của nhãn thành nhãn lặp (đề cương, G7)."""
    import unicodedata  # noqa: PLC0415

    khoi = KB_TT["pi"]["G1"][BT.KHOA_G1]
    for khoa, nhan in BT.muc_rieng(TT):
        dau = " ".join(unicodedata.normalize("NFC", nhan).casefold().split()[:2])
        gia_tri = unicodedata.normalize("NFC", str(khoi.get(khoa) or "")).casefold()
        assert gia_tri and not gia_tri.startswith(dau), (khoa, gia_tri[:80])


def test_kich_ban_nguoi_moi_khoi_tri_moc_0_thang_hang_khong_an_han():
    """Thiết kế người mới khởi trị (khoảng rửa 12 tháng), mốc 0 trùng lúc đủ tiêu chuẩn–phân nhóm–bắt đầu theo dõi
    (tránh thời gian bất tử), không khoảng ân hạn — điều TARGET 6c–6d/7c–7d đòi khai rõ."""
    khoi = KB_TT["pi"]["G1"][BT.KHOA_G1]
    assert re.search(r"chưa dùng[^.;]{0,60}12 tháng trước", khoi["tieu_chuan_thu_nghiem_dich"])
    assert "mốc 0 trùng lúc đủ tiêu chuẩn, lúc phân nhóm và lúc bắt" in khoi["phan_nhom_moc_khoi_dau"]
    assert "không dùng khoảng ân hạn" in khoi["chien_luoc_dieu_tri"]
    assert re.search(r"thước đo tuyệt đối[^.;]{0,40}hiệu nguy cơ", khoi["tuong_phan_nhan_qua"])
    assert re.search(r"thước đo tương đối[^.;]{0,40}tỷ số nguy cơ", khoi["tuong_phan_nhan_qua"])
    g1 = KB_TT["pi"]["G1"]
    assert not any("Theo dõi < 6 tháng" in x for x in g1.get("exclusion_criteria") or [])  # loại theo tương lai


def test_kich_ban_menh_de_phan_tich_bo_sung_neo_vao_dac_ta_g6():
    """Lượt trọn vòng 1 (16/12/2026): G6 từ chối chạy, G6.5 sập (KeyError dx_smd_max) — mục TARGET 7h in ở SAP §18 là
    mệnh đề phân tích PHỤ (`chay_sap_g6.kiem_phu_sap`) mà không chứa cụm neo của mục đặc tả nào. Câu mục 7h phải chép
    NGUYÊN VĂN cụm neo của phân tích ATT (đặc tả `DN_att`, SAP §9)."""
    van = KB_TT["pi"]["G1"][BT.KHOA_G1]["phan_tich_bo_sung_mo_phong"].casefold()
    neo = {a["id"]: a["sap_neo"] for a in KB_TT["ho_so_tron_vong"]["g6"]}
    assert neo["DN_att"].casefold() in van


# ═══════════════════════════════════ bản thảo G7 + K18
def _meta_g7(loi: dict | None) -> dict:
    m = _meta(KB_TT)
    m["gate_params"]["G7"] = {"bien_the_bao_cao": loi or {}}
    return m


def test_g7_gioi_thieu_tom_tat_ket_qua_ban_luan_co_dung_muc():
    # 24/12/2026: bộ giả lập điền hai ô số từ dữ liệu đã khoá (`TronVong._dem_theo_doi`) trước khi dựng bản thảo
    loi = {k: v.replace("{THEO_DOI}", "nhóm khởi trị: 12 người mất dấu, 7 người tử vong; nhóm không dùng: 20 người mất "
                        "dấu, 9 người tử vong").replace("{THIEU}", "không người nào thiếu ở cả hai nhóm")
           for k, v in KB_TT["ho_so_tron_vong"]["tac_gia_G7"]["bien_the_bao_cao"].items()}
    ra = G7._khoi_bien_the_ke_thua_g7(_meta_g7(loi), "cohort")
    gt, pp, kq, bl = ("\n".join(ra[k]) for k in ("gioi_thieu", "phuong_phap_3", "ket_qua", "ban_luan_ap_dung"))
    assert gt.startswith("Lý do mô phỏng thử nghiệm đích") and "Câu hỏi nhân quả theo đề cương" in gt
    assert "TARGET 2025" in pp and "Lý do mô phỏng" not in pp and "Câu hỏi nhân quả" not in pp
    assert "*Các chiến lược điều trị so sánh:*" in pp and "*Tương phản nhân quả quan tâm:*" in pp
    for nhan in ("*Thời gian theo dõi và số người kết thúc theo dõi", "*Tần suất dữ liệu thiếu"):
        assert nhan in kq, nhan
    assert "*Khác biệt giữa thử nghiệm đích và bản mô phỏng" in bl
    assert "[CẦN" not in kq + bl
    tt = [x for x in ra["tom_tat"] if x]
    assert len(tt) == 1 and tt[0].startswith("**Nguồn dữ liệu:** hồ sơ bệnh án điện tử")


def test_g7_thieu_loi_khai_thi_ba_o_can():
    ra = G7._khoi_bien_the_ke_thua_g7(_meta_g7({}), "cohort")
    dong = [x for x in ra["ket_qua"] + ra["ban_luan_ap_dung"] if x]
    assert len(dong) == 3 and all("[CẦN —" in x and "gate_params.G7.bien_the_bao_cao." in x for x in dong)


@pytest.mark.parametrize("ma,phan,dat,khong", [
    ("1a", {"tom_tat"}, "Nghiên cứu mô phỏng thử nghiệm đích bằng dữ liệu quan sát từ hồ sơ điện tử.",
     "Nghiên cứu thuần tập hồi cứu về khởi trị thuốc ức chế bơm proton."),
    ("1b", {"tom_tat"}, "**Nguồn dữ liệu:** hồ sơ bệnh án điện tử ngoại trú 2020–2025.",
     "Người từ 60 tuổi khám ngoại trú."),
    ("10", {"ket_qua"}, "Thời gian theo dõi trung vị 2,9 năm; 32 người mất dấu, 16 người tử vong.",
     "Thời gian theo dõi trung vị 2,9 năm; người mất dấu và tử vong được ghi riêng."),
    ("15", {"ban_luan", "ket_luan"}, "Kết quả chỉ có nghĩa nhân quả dưới giả định không nhiễu không đo được.",
     "Kết quả gợi ý thận trọng khi kê thuốc kéo dài."),
])
def test_k18_target_ghi_de_muc_chi_co_o_bai_bao(ma, phan, dat, khong):
    m = next(x for x in TBT.danh_sach_muc_ban_thao("TARGET 2025", "cohort", TT) if x.ma == ma)
    assert set(m.phan) == phan and m.yeu_to

    def du(van: str) -> bool:
        return all(re.search(y.mau, van, re.IGNORECASE) for y in m.yeu_to)
    assert du(dat) and not du(khong)


def test_k18_target_1c_doi_gia_dinh_phuong_phap_ket_qua_ket_luan():
    m = next(x for x in TBT.danh_sach_muc_ban_thao("TARGET 2025", "cohort", TT) if x.ma == "1c")
    assert {y.ten for y in m.yeu_to} == {"giả định chính", "phương pháp thống kê", "phần kết quả", "phần kết luận"}


# ═══════════════════════════════════ kịch bản + sổ phạm vi
def test_kich_ban_dung_nen_g0_thuan_tap_va_tieu_de_neu_mo_phong():
    assert KB_TT["study"] == KB_PW["study"] and KB_TT["nen_g0_tu"] == "thuan_tap_phoi_nhiem"
    assert KB_TT["id_test"] == "cohort_mo_phong_thu_nghiem_dich"
    assert re.search(TBT.TTE_BT, KB_TT["tieu_de"], re.IGNORECASE)  # TARGET 1a ở tiêu đề
    assert KB_TT["pi"]["G1"]["bien_the_thiet_ke"]["ma"] == TT
    assert set(KB_TT["ho_so_tron_vong"]["tac_gia_G7"]["bien_the_bao_cao"]) == {
        k for k, _n, _c in BT.BIEN_THE[TT]["bao_cao_tac_gia"]}
    assert KB_PW["pi"]["G1"]["bien_the_thiet_ke"]["ma"] == PW  # kịch bản gốc không bị đổi


def test_so_pham_vi_do_mo_phong_tron_vong():
    x = {r["ma"]: r for r in PV.do(BASE)["loai"]}[TT]
    assert x["trang_thai"] == PV.TRON_VONG, x["ly_do"]
    assert x["kich_ban_dat"] == ["cohort_mo_phong_thu_nghiem_dich"]
