"""Biến thể NGHIÊN CỨU TRIỂN KHAI — implementation (16/12/2026, phạm vi mọi loại nghiên cứu, loại 2/23).

Sổ phạm vi (`config/pham_vi_loai_nghien_cuu.json`) ghi «nghiên cứu triển khai» (StaRI 2017, Pinnock 2017, PMID
28264797) là loại chưa có đường trong chuỗi G0–G10. StaRI áp cho mọi thiết kế của khoa học triển khai và dẫn sang
chuẩn của thiết kế đánh giá (mục 6) ⇒ biến thể mới KẾ THỪA bộ máy chuỗi thời gian ngắt quãng (cơ chế
`bien_the_thiet_ke._ke_thua`, như cải tiến chất lượng). Trọng tâm là HAI CỘT: chiến lược triển khai và can thiệp có
bằng chứng được triển khai. Mỗi test khoá một hành vi:

  · mục sổ kế thừa đủ khoá của gốc, thêm 12 yếu tố StaRI và chuẩn báo cáo riêng; bí danh; ICMJE như ITS;
  · bộ tính G3 của biến thể kế thừa ra đúng số của gốc;
  · K17/K18 áp StaRI 2017 cho biến thể (không kéo sang ITS thường);
  · mục biến thể in ở ĐÚNG phần đề cương mà StaRI chấm — khung ở Tổng quan (mục 4), mục tiêu triển khai cạnh câu hỏi
    (5), điểm triển khai ở tiêu chuẩn chọn (8), chiến lược + can thiệp ở 4.5 (9), kết cục triển khai + đánh giá quá
    trình ở Biến số (11, 12), dữ liệu quá trình/trung thành/tác hại/mở rộng–bền vững ở Dự kiến bàn luận (19, 20, 22,
    24, 26); bối cảnh (7) và nghiên cứu lồng (10) ở 4.1. Cùng các câu dồn ở 4.1 ⇒ K17 báo thiếu;
  · bản thảo G7: mục tiêu triển khai ở Giới thiệu, lời khai tác giả cho mục Kết quả StaRI 18–24; K18 ghi đè StaRI 1,
    2, 5, 21 (mục chỉ có ở bài báo / câu mục tiêu văn xuôi);
  · kịch bản giả lập dùng nền G0 của ITS, Đặt vấn đề KHÔNG có con số không nguồn (K10).
"""
from __future__ import annotations

import json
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

TK, ITS = "implementation", "interrupted_time_series"
_KB = BTK.kich_ban_kho()
KB_TK, KB_ITS = _KB["thuan_tap_trien_khai"], _KB["thuan_tap_its"]
TS_ITS = {"n_truoc": 24, "n_sau": 24, "sd": 4, "rho": 0.3, "hieu_ung": 10, "he_so": "muc", "alpha": 0.05,
          "luc": 0.80}
RIENG = ["khung_trien_khai", "muc_tieu_trien_khai", "chien_luoc_trien_khai", "can_thiep_bang_chung",
         "boi_canh_trien_khai", "diem_trien_khai", "nghien_cuu_long", "ket_cuc_trien_khai", "danh_gia_qua_trinh",
         "trung_thanh_thich_ung", "tac_hai_ngoai_y_muon", "mo_rong_ben_vung"]


def _meta(kb: dict) -> dict:
    return {"gate_params": {"G1": {"design": "cohort", BT.KHOA_G1: kb["pi"]["G1"]["bien_the_thiet_ke"]}}}


# ═══════════════════════════════════ sổ biến thể
def test_trien_khai_ke_thua_bo_may_its_va_them_yeu_to_stari():
    tk, its = BT.BIEN_THE[TK], BT.BIEN_THE[ITS]
    assert tk["bo_may"] == ITS and BT.bo_may(TK) == ITS
    for khoa in ("phuong_phap_sap4", "tuong_tac_sap7", "nhieu_g10", "thiet_ke_hinh", "ban_thao_g7", "so_diem",
                 "co_mau", "danh_gia_sai_lech", "ma_chuoi"):
        assert tk[khoa] == its[khoa], khoa
    assert [k for k, _ in BT.muc_rieng(TK)] == RIENG
    assert tk["muc"][len(RIENG):] == its["muc"]  # vẫn phải khai đủ yếu tố thiết kế của bộ máy ITS
    assert [c[0] for c in tk["chuan_bao_cao"]] == ["StaRI 2017"] and tk["chuan_bao_cao"][0][2] == "28264797"
    assert "Implementation study" in tk["nhan_thiet_ke"]


@pytest.mark.parametrize("pin", ["implementation", "trien_khai", "nghiên cứu triển khai", "StaRI"])
def test_bi_danh_trien_khai(pin):
    assert BT.goi_y_tu_pin(pin) == (TK, "cohort")


@pytest.mark.parametrize("khai,ky_vong", [(None, None), (False, False), (True, True)])
def test_icmje_trien_khai_pi_phai_khai_phan_bo_tien_cuu(khai, ky_vong):
    assert TK in BT.BIEN_THE_CAN_KHAI_ICMJE and TK not in BT.BIEN_THE_THU_NGHIEM_ICMJE
    assert BT.la_thu_nghiem_icmje("cohort", khai, TK)[0] is ky_vong


def test_khoi_kich_ban_dat_va_thieu_yeu_to_stari_thi_bao():
    assert BT.kiem(_meta(KB_TK)) == []
    k = dict(KB_TK["pi"]["G1"]["bien_the_thiet_ke"])
    for khoa in ("muc_tieu_trien_khai", "tu_tuong_quan"):  # một mục StaRI, một mục của bộ máy ITS
        k2 = {x: v for x, v in k.items() if x != khoa}
        loi = BT.kiem({"gate_params": {"G1": {"design": "cohort", BT.KHOA_G1: k2}}})
        assert any(f"thiếu «{khoa}»" in x for x in loi), (khoa, loi)


def test_bo_tinh_g3_trien_khai_ra_dung_so_cua_its():
    a, b = CMB.tinh(TK, TS_ITS), CMB.tinh(ITS, TS_ITS)
    assert a["ket_qua"] == b["ket_qua"] and a["ket_qua"] is not None
    assert CMB.n_toi_thieu(TK, TS_ITS)["n"] == CMB.n_toi_thieu(ITS, TS_ITS)["n"]
    # cửa G3 (`_kiem_bo_tinh`): biến thể có bộ tính ⇒ thiếu tham số là lỗi, không im lặng qua (đột biến TK-CO-BO-TINH)
    assert BT._kiem_bo_tinh(TK, {}) and BT._kiem_bo_tinh(TK, {}) == [
        x.replace(ITS, TK) for x in BT._kiem_bo_tinh(ITS, {})]


def test_k17_k18_ap_stari_cho_trien_khai_khong_keo_sang_its():
    assert "StaRI 2017" in [c for c, _ in K.chuan_ap_dung("cohort", "", TK)]
    assert "StaRI 2017" not in [c for c, _ in K.chuan_ap_dung("cohort", "", ITS)]
    assert "StaRI 2017" in [c for c, _ in TBT.chuan_ap_dung_ban_thao("cohort", "", bien_the=TK)]
    assert "StaRI 2017" not in [c for c, _ in TBT.chuan_ap_dung_ban_thao("cohort", "", bien_the=ITS)]


# ═══════════════════════════════════ đặt mục đúng phần đề cương
def _n_gia(kb: dict) -> types.SimpleNamespace:
    return types.SimpleNamespace(meta=_meta(kb), thiet_ke="cohort", g3cp={}, sap_text="",
                                 g1={"objectives": ["Ước lượng thay đổi mức và độ dốc"]}, s=lambda *_a: None,
                                 td=types.SimpleNamespace(thay=lambda x: x, so=lambda _p: 21, thu_tu=[]))


def test_nhom_dat_cho_stari_dung_phan_chuan_cham():
    tk = BT.BIEN_THE[TK]
    assert tk["muc_tai_tong_quan"] == ("khung_trien_khai",) and tk["muc_tai_cau_hoi"] == ("muc_tieu_trien_khai",)
    assert tk["muc_tieu_chuan_chon"] == ("diem_trien_khai",)
    assert tk["muc_tai_phoi_nhiem"] == ("chien_luoc_trien_khai", "can_thiep_bang_chung")
    assert tk["muc_tai_bien_so"] == ("ket_cuc_trien_khai", "danh_gia_qua_trinh")
    assert tk["muc_tai_ban_luan"] == ("trung_thanh_thich_ung", "tac_hai_ngoai_y_muon", "mo_rong_ben_vung")
    assert [k for k, _n, c in tk["bao_cao_tac_gia"] if c == "ket_qua"] == [
        "ket_qua_trien_khai", "qua_trinh_trung_thanh", "boi_canh_tac_hai", "nguon_luc_nhom_nho"]


def test_khoi_4_1_chi_con_boi_canh_va_nghien_cuu_long():
    khoi41 = "\n".join(SD.khoi_bien_the_thiet_ke(_n_gia(KB_TK)))
    assert "Bối cảnh triển khai" in khoi41 and "Nhóm được tuyển cho nhiệm vụ nghiên cứu bổ sung" in khoi41
    assert "Chuẩn báo cáo riêng của thiết kế: StaRI 2017 [21]" in khoi41
    for nhan in ("Khung/lý thuyết khoa học triển khai", "Mục tiêu triển khai", "Chiến lược triển khai (đào tạo",
                 "Can thiệp có bằng chứng", "Đặc điểm điểm triển khai", "Kết cục triển khai định trước",
                 "đánh giá quá trình gắn", "Kế hoạch báo cáo dữ liệu quá trình", "Kế hoạch ghi nhận tác hại",
                 "Kế hoạch bàn khả năng mở rộng"):
        assert nhan not in khoi41, nhan


def test_k17_stari_dat_khi_muc_o_dung_phan_va_thieu_khi_don_o_4_1():
    """Khuôn đề cương nhỏ: cùng các câu ở phần đúng ⇒ StaRI 4, 5, 8, 9, 11, 12, 19, 20, 22, 24, 26 đạt; dồn ở 4.1 ⇒
    thiếu (khung ở 4.1 không thuộc Tổng quan; mục tiêu triển khai không nằm trong chương Mục tiêu…)."""
    n = _n_gia(KB_TK)
    tq = SD.dong_muc_bien_the(n, "muc_tai_tong_quan", gach_dau=False)
    ch = SD.dong_muc_bien_the(n, "muc_tai_cau_hoi", gach_dau=False)
    tc = SD.dong_tieu_chuan_bien_the(n)
    pn = SD.dong_muc_bien_the(n, "muc_tai_phoi_nhiem")
    bs = SD.dong_muc_bien_the(n, "muc_tai_bien_so")
    bl = SD.dong_muc_bien_the(n, "muc_tai_ban_luan")

    def md(o_41: bool) -> str:
        def o(x):
            return [] if o_41 else x
        return "\n".join([
            "# 1. ĐẶT VẤN ĐỀ", "", "Khoảng cách giữa bằng chứng và thực hành.", "",
            "# 2. MỤC TIÊU NGHIÊN CỨU", "", "## 2.1. Mục tiêu", "", "1. Ước lượng thay đổi mức và độ dốc.", "",
            "## 2.2. Câu hỏi nghiên cứu", "", *o(ch), "",
            "# 3. TỔNG QUAN", "", "Bằng chứng của can thiệp [3].", "", "## 3.4. Khung lý thuyết của nghiên cứu", "",
            *o(tq), "", "# 4. ĐỐI TƯỢNG VÀ PHƯƠNG PHÁP", "", "## 4.1. Thiết kế nghiên cứu", "",
            *((tq + ch + tc + pn + bs + bl) if o_41 else []), "",
            "## 4.3. Đối tượng nghiên cứu", "", "### 4.3.1. Tiêu chuẩn lựa chọn", "", *o(tc), "",
            "## 4.5. Phơi nhiễm và nhóm so sánh", "", *o(pn), "",
            "## 4.6. Biến số và chỉ số nghiên cứu", "", *o(bs), "",
            "# 5. DỰ KIẾN KẾT QUẢ", "", "## 5.4. Dự kiến bàn luận", "", *o(bl), ""])

    def trang_thai(van: str) -> dict:
        kq = K.doi_chieu(van, "cohort", bien_the=TK)
        return {r.ma: r.trang_thai for r in kq["ket_qua"] if r.chuan == "StaRI 2017"}

    dat, don = trang_thai(md(False)), trang_thai(md(True))
    for ma in ("4", "5", "8", "9", "11", "12", "19", "20", "22", "24", "26"):
        assert dat[ma] == "dat", (ma, dat[ma])
    for ma in ("4", "5", "9", "11", "12", "22", "24", "26"):
        assert don[ma] == "thieu", (ma, don[ma])


def test_kich_ban_gia_tri_muc_khong_lap_nhan():
    """Bộ sinh in «<nhãn mục>: <giá trị>» ⇒ giá trị mở đầu bằng hai chữ đầu của nhãn thành nhãn lặp (đề cương, G7)."""
    import unicodedata  # noqa: PLC0415

    khoi = KB_TK["pi"]["G1"][BT.KHOA_G1]
    for khoa, nhan in BT.muc_rieng(TK):
        dau = " ".join(unicodedata.normalize("NFC", nhan).casefold().split()[:2])
        gia_tri = unicodedata.normalize("NFC", str(khoi.get(khoa) or "")).casefold()
        assert gia_tri and not gia_tri.startswith(dau), (khoa, gia_tri[:80])


def test_kich_ban_dat_van_de_khong_con_so_khong_nguon_va_neu_khoang_cach():
    nen = KB_TK["pi"]["G1"]["background_problem"]
    assert not re.search(r"\d+[,.]?\d*\s*%", nen)  # K10: con số ở Đặt vấn đề phải có trích dẫn cùng mệnh đề
    assert re.search(r"khoảng (trống|cách)|chưa được áp dụng", nen)  # StaRI mục 3


# ═══════════════════════════════════ bản thảo G7 + K18
def _meta_g7(loi: dict | None) -> dict:
    m = _meta(KB_TK)
    m["gate_params"]["G7"] = {"bien_the_bao_cao": loi or {}}
    return m


def test_g7_gioi_thieu_co_khung_va_muc_tieu_trien_khai_ket_qua_co_loi_khai():
    loi = KB_TK["ho_so_tron_vong"]["tac_gia_G7"]["bien_the_bao_cao"]
    ra = G7._khoi_bien_the_ke_thua_g7(_meta_g7(loi), "cohort")
    gt, pp, kq = ("\n".join(ra[k]) for k in ("gioi_thieu", "phuong_phap_3", "ket_qua"))
    assert gt.startswith("Khung/lý thuyết khoa học triển khai") and "Mục tiêu triển khai định trước" in gt
    assert "Báo cáo theo thêm StaRI 2017" in pp and "Mục tiêu triển khai" not in pp and "Khung/lý thuyết" not in pp
    assert "*Chiến lược triển khai:* gồm tập huấn" in pp and "Tự tương quan" not in pp  # mục ITS không chép lại
    for nhan in ("*Kết cục triển khai quan sát được", "*Dữ liệu quá trình theo cơ chế kỳ vọng",
                 "*Thay đổi bối cảnh, tác hại", "*Nguồn lực/chi phí thực tế"):
        assert nhan in kq, nhan
    assert "[CẦN" not in kq and not ra["ban_luan_ap_dung"]


def test_g7_thieu_loi_khai_thi_bon_o_can():
    ra = G7._khoi_bien_the_ke_thua_g7(_meta_g7({}), "cohort")
    dong = [x for x in ra["ket_qua"] if x]
    assert len(dong) == 4 and all("[CẦN —" in x and "gate_params.G7.bien_the_bao_cao." in x for x in dong)


@pytest.mark.parametrize("ma,phan,dat,khong", [
    ("1", {"tieu_de"}, "Triển khai phác đồ: nghiên cứu triển khai đánh giá bằng chuỗi thời gian ngắt quãng",
     "Phác đồ kiểm soát tăng huyết áp: chuỗi thời gian ngắt quãng"),
    ("5", {"gioi_thieu", "tom_tat"}, "Nghiên cứu nhằm ước lượng thay đổi mức; mục tiêu triển khai là tiếp nhận ≥ 80%.",
     "Nghiên cứu nhằm ước lượng thay đổi mức của tỷ lệ kiểm soát."),
    ("21", {"ket_qua"}, "Không có nhóm tuyển cho nhiệm vụ bổ sung; chuỗi đại diện cho quần thể đích.",
     "Tỷ lệ kiểm soát tăng sau mốc."),
])
def test_k18_stari_ghi_de_muc_chi_co_o_bai_bao(ma, phan, dat, khong):
    m = next(x for x in TBT.danh_sach_muc_ban_thao("StaRI 2017", "cohort", TK) if x.ma == ma)
    assert set(m.phan) == phan and m.yeu_to

    def du(van: str) -> bool:
        return all(re.search(y.mau, van, re.IGNORECASE) for y in m.yeu_to)
    assert du(dat) and not du(khong)


def test_k18_stari_2_doi_ca_nghien_cuu_trien_khai_lan_chien_luoc_trien_khai():
    m = next(x for x in TBT.danh_sach_muc_ban_thao("StaRI 2017", "cohort", TK) if x.ma == "2")
    ten = {y.ten for y in m.yeu_to}
    assert {"nghiên cứu triển khai", "chiến lược triển khai"} <= ten and m.phan == ("tom_tat",)


def test_g7_tom_tat_co_dong_chien_luoc_trien_khai_va_dat_stari_2():
    """Lượt trọn vòng `cohort_trien_khai` 1: G10 BLOCKED — tóm tắt bản thảo (và báo cáo tổng hợp chép nó) thiếu StaRI
    2017 mục 2 vì tóm tắt chỉ có dòng Design «nghiên cứu triển khai», không nêu chiến lược triển khai."""
    assert BT.BIEN_THE[TK]["muc_tai_tom_tat"] == ("chien_luoc_trien_khai",)
    ra = G7._khoi_bien_the_ke_thua_g7(_meta_g7({}), "cohort")
    tt = [x for x in ra["tom_tat"] if x]
    assert len(tt) == 1 and tt[0].startswith("**Chiến lược triển khai:** gồm tập huấn")
    m = next(x for x in TBT.danh_sach_muc_ban_thao("StaRI 2017", "cohort", TK) if x.ma == "2")
    khung = ("**Design:** Nghiên cứu triển khai (implementation study) đánh giá bằng chuỗi thời gian ngắt quãng.\n"
             "**Intervention/Exposure:** Phác đồ kiểm soát tăng huyết áp\n{them}"
             "**Results:** Tỷ lệ kiểm soát thay đổi 16 điểm %.\n**Conclusions:** Tỷ lệ kiểm soát tăng sau mốc.")

    def du(van: str) -> bool:
        return all(re.search(y.mau, van, re.IGNORECASE) for y in m.yeu_to)
    assert du(khung.format(them=tt[0] + "\n")) and not du(khung.format(them=""))


# ═══════════════════════════════════ kịch bản + sổ phạm vi
def test_kich_ban_dung_nen_g0_its_va_tieu_de_neu_nghien_cuu_trien_khai():
    assert KB_TK["study"] == KB_ITS["study"] and KB_TK["nen_g0_tu"] == "thuan_tap_its"
    assert KB_TK["id_test"] == "cohort_trien_khai"
    assert re.search(TBT.TRIEN_KHAI_TD, KB_TK["tieu_de"], re.IGNORECASE)  # StaRI 1
    assert KB_TK["pi"]["G1"]["bien_the_thiet_ke"]["ma"] == TK
    assert set(KB_TK["ho_so_tron_vong"]["tac_gia_G7"]["bien_the_bao_cao"]) == {
        k for k, _n, _c in BT.BIEN_THE[TK]["bao_cao_tac_gia"]}
    assert KB_ITS["pi"]["G1"]["bien_the_thiet_ke"]["ma"] == ITS  # kịch bản gốc không bị đổi


def test_so_pham_vi_do_trien_khai_tron_vong():
    x = {r["ma"]: r for r in PV.do(BASE)["loai"]}[TK]
    assert x["trang_thai"] == PV.TRON_VONG, x["ly_do"]
    assert x["kich_ban_dat"] == ["cohort_trien_khai"]


def test_chuong_de_cuong_that_in_muc_stari_o_tong_quan_cau_hoi_tieu_chuan_can_thiep_bien_so(tmp_path):
    g1 = {"design": "cohort", "intervention_or_exposure": "Phác đồ kiểm soát tăng huyết áp",
          "comparator": "Xu hướng trước kéo dài", "research_question": "Triển khai có làm thay đổi mức không?",
          "objectives": ["Ước lượng thay đổi mức"], "inclusion_criteria": ["Người tăng huyết áp từ 18 tuổi"],
          BT.KHOA_G1: KB_TK["pi"]["G1"]["bien_the_thiet_ke"]}
    (tmp_path / "study_meta.json").write_text(json.dumps({"gate_params": {"G1": g1}}, ensure_ascii=False),
                                              encoding="utf-8", newline="\n")
    n = SD.Nguon(tmp_path, "ZZ")
    tq = "\n".join(SD.chuong_tong_quan(n))
    assert "Khung CFIR" in tq
    mt = "\n".join(SD.chuong_muc_tieu(n))
    assert "Mục tiêu triển khai định trước, tách khỏi mục tiêu về can thiệp (StaRI 2017 mục 5): Sau sáu tháng" in (
        mt.split("## 2.2. Câu hỏi nghiên cứu", 1)[1])
    pp = "\n".join(SD.chuong_phuong_phap(n))
    assert "- Chiến lược triển khai (đào tạo" in pp and "- Đặc điểm điểm triển khai" in pp
    assert "- Kết cục triển khai định trước" in pp
