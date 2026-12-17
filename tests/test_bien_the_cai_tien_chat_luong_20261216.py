"""Biến thể CẢI TIẾN CHẤT LƯỢNG — quality_improvement (16/12/2026, phạm vi mọi loại nghiên cứu).

Sổ phạm vi (`config/pham_vi_loai_nghien_cuu.json`) ghi «nghiên cứu cải tiến chất lượng» (SQUIRE 2.0, Ogrinc 2016,
PMID 26369893) là loại chưa có đường trong chuỗi G0–G10: G1-AUTO-02c chặn mã «quality_improvement», chuẩn SQUIRE 2.0
có tiêu chí K17/K18 nhưng không đề tài nào chạy tới. Biến thể mới KẾ THỪA bộ máy chuỗi thời gian ngắt quãng (hồi quy
phân đoạn, bộ tính số điểm thời gian Turner 2021) qua cơ chế `bien_the_thiet_ke._ke_thua` / `bo_may`. Mỗi test khoá
một hành vi:

  · mục sổ kế thừa đủ khoá của gốc, thêm yếu tố SQUIRE 2.0 và chuẩn báo cáo riêng; `bo_may` chỉ đổi mã kế thừa;
  · mọi biến thể kế thừa trỏ tới gốc có thật, không kế thừa lồng, và có bộ tính khi gốc có;
  · bộ tính G3 và tham số lấy từ khối (số điểm trước/sau) của biến thể kế thừa ra ĐÚNG số của gốc, nhưng báo lại mã
    đã khai;
  · khung đề cương (sơ đồ luồng) theo bộ máy: cải tiến chất lượng dùng khuôn điểm thời gian của ITS;
  · K17/K18 áp SQUIRE 2.0 cho biến thể (không kéo sang ITS thường); ICMJE: PI phải khai có phân bổ tiến cứu hay không;
  · kịch bản giả lập dùng chung nền G0 của ITS (cùng mã đề tài) với tiêu đề nêu sáng kiến cải tiến (SQUIRE 1);
  · (lượt trọn vòng 1 — K17 báo SQUIRE 5, 8a, 10a, 10b, 13e, 15e, 17b; K18 báo 5, 6, 10a, 10b, 13c, 13e, 14a) mục
    biến thể in ở ĐÚNG phần đề cương mà SQUIRE chấm (Tổng quan, can thiệp, Biến số, Dự kiến bàn luận — không dồn ở
    4.1); bản thảo G7 chép mục riêng của biến thể kế thừa và lời khai tác giả cho mục chỉ có ở bài báo; K18 SQUIRE 6
    chấm câu mục tiêu văn xuôi của bài báo.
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
import khung_bieu_bang as KBB  # noqa: E402
import kiem_chuan_de_cuong_theo_muc as K  # noqa: E402
import pham_vi_nghien_cuu as PV  # noqa: E402
import run_g7_auto as G7  # noqa: E402
import sinh_de_cuong_nop_hoi_dong as SD  # noqa: E402
import tieu_chi_ban_thao as TBT  # noqa: E402

QI, ITS = "quality_improvement", "interrupted_time_series"
_KB = BTK.kich_ban_kho()
KB_QI, KB_ITS = _KB["thuan_tap_cai_tien_cl"], _KB["thuan_tap_its"]
TS_ITS = {"n_truoc": 24, "n_sau": 24, "sd": 4, "rho": 0.3, "hieu_ung": 10, "he_so": "muc", "alpha": 0.05,
          "luc": 0.80}


def _meta(kb: dict) -> dict:
    return {"gate_params": {"G1": {"design": "cohort", BT.KHOA_G1: kb["pi"]["G1"]["bien_the_thiet_ke"]}}}


# ═══════════════════════════════════ sổ biến thể — kế thừa bộ máy
def test_cai_tien_chat_luong_ke_thua_bo_may_its_va_them_yeu_to_squire():
    qi, its = BT.BIEN_THE[QI], BT.BIEN_THE[ITS]
    assert qi["bo_may"] == ITS and BT.bo_may(QI) == ITS
    for khoa in ("phuong_phap_sap4", "tuong_tac_sap7", "nhieu_g10", "thiet_ke_hinh", "hinh_2_g10", "ban_thao_g7",
                 "so_diem", "co_mau", "nguon_co_mau", "danh_gia_sai_lech", "ma_chuoi"):
        assert qi[khoa] == its[khoa], khoa
    rieng = [k for k, _ in qi["muc"][:8]]
    assert rieng == ["van_de_tai_cho", "khung_ly_thuyet", "boi_canh", "can_thiep_cai_tien", "chu_trinh_cai_tien",
                     "thuoc_do", "he_qua_ngoai_y_muon", "ben_vung"]
    assert qi["muc"][8:] == its["muc"]  # vẫn phải khai đủ yếu tố thiết kế của bộ máy ITS
    assert [k for k, _ in BT.muc_rieng(QI)] == rieng and BT.muc_rieng(ITS) == () and BT.muc_rieng("ma_la") == ()
    assert [c[0] for c in qi["chuan_bao_cao"]] == ["SQUIRE 2.0"]
    assert [c[2] for c in qi["chuan_bao_cao"]] == ["26369893"]
    assert "Quality improvement" in qi["nhan_thiet_ke"] and qi["nhan_thiet_ke"] != its["nhan_thiet_ke"]
    assert "bo_may" not in its  # gốc không bị sửa khi dựng biến thể kế thừa


@pytest.mark.parametrize("ma,ky_vong", [(QI, ITS), (ITS, ITS), ("crossover", "crossover"), ("", ""),
                                        (None, ""), ("ma_la", "ma_la")])
def test_bo_may_chi_doi_ma_bien_the_ke_thua(ma, ky_vong):
    assert BT.bo_may(ma) == ky_vong


def test_moi_bien_the_ke_thua_tro_toi_goc_co_that_khong_long_va_co_bo_tinh_khi_goc_co():
    ke_thua = {ma: bt["bo_may"] for ma, bt in BT.BIEN_THE.items() if bt.get("bo_may")}
    assert QI in ke_thua
    for ma, goc in ke_thua.items():
        assert goc in BT.BIEN_THE and not BT.BIEN_THE[goc].get("bo_may"), ma
        assert set(BT.BIEN_THE[goc]["muc"]) <= set(BT.BIEN_THE[ma]["muc"]), ma
        if goc in CMB.BIEN_THE_CO_BO_TINH:
            assert ma in CMB.BIEN_THE_CO_BO_TINH, f"{ma} kế thừa {goc} có bộ tính nhưng G3 không gọi bộ tính"


@pytest.mark.parametrize("pin", ["QI", "Quality improvement", "cải tiến chất lượng", "SQUIRE"])
def test_bi_danh_cai_tien_chat_luong(pin):
    assert BT.goi_y_tu_pin(pin) == (QI, "cohort")


# ═══════════════════════════════════ G1 khối biến thể + G3 bộ tính
def test_khoi_kich_ban_dat_va_thieu_yeu_to_squire_thi_bao():
    meta = _meta(KB_QI)
    assert BT.kiem(meta) == []
    k = dict(KB_QI["pi"]["G1"]["bien_the_thiet_ke"])
    for khoa in ("khung_ly_thuyet", "tu_tuong_quan"):  # một mục SQUIRE, một mục của bộ máy ITS
        k2 = {x: v for x, v in k.items() if x != khoa}
        loi = BT.kiem({"gate_params": {"G1": {"design": "cohort", BT.KHOA_G1: k2}}})
        assert any(f"thiếu «{khoa}»" in x for x in loi), (khoa, loi)


def test_bo_tinh_g3_cua_bien_the_ke_thua_ra_dung_so_cua_goc_va_bao_ma_da_khai():
    a, b = CMB.tinh(QI, TS_ITS), CMB.tinh(ITS, TS_ITS)
    assert a["ket_qua"] == b["ket_qua"] and a["mo_ta"] == b["mo_ta"] and a["ket_qua"] is not None
    na, nb = CMB.n_toi_thieu(QI, TS_ITS), CMB.n_toi_thieu(ITS, TS_ITS)
    assert (na["ma"], nb["ma"]) == (QI, ITS)
    assert (na["n"], na["don_vi"], na["so_nhom"], na["nguon"]) == (nb["n"], "diem_thoi_gian", 1, nb["nguon"])


def test_g3_bien_the_ke_thua_lay_so_diem_tu_khoi_nhu_goc():
    cq, ci = BT.co_mau_cho_g3(_meta(KB_QI)), BT.co_mau_cho_g3(_meta(KB_ITS))
    assert cq and ci and cq["n"] == ci["n"] and cq["n_truoc"] == ci["n_truoc"] == 24
    # tham_so khai số điểm lệch khối ⇒ lỗi như ITS (một chuỗi chỉ có một số điểm)
    k = json.loads(json.dumps(KB_QI["pi"]["G1"]["bien_the_thiet_ke"]))
    k["co_mau"]["tham_so"]["n_truoc"] = 30
    loi = BT.kiem({"gate_params": {"G1": {"design": "cohort", BT.KHOA_G1: k}}})
    assert any("lệch «so_diem_truoc»" in x for x in loi), loi


# ═══════════════════════════════════ khung đề cương theo bộ máy
def test_khung_de_cuong_cai_tien_chat_luong_dung_khuon_diem_thoi_gian(tmp_path):
    (tmp_path / "study_meta.json").write_text(json.dumps(_meta(KB_QI), ensure_ascii=False), encoding="utf-8",
                                              newline="\n")
    nc = KBB.nap_ngu_canh(tmp_path, "X", tu_dien=[], ma_tran=[])
    assert nc.bien_the == ITS
    k = KBB._so_do(nc)
    assert k.ten == "Sơ đồ chọn điểm thời gian của chuỗi trước và sau can thiệp (theo STROBE/RECORD)"
    assert "phơi nhiễm" not in json.dumps(k.dac_ta, ensure_ascii=False)


# ═══════════════════════════════════ chuẩn báo cáo + ICMJE
def test_k17_k18_ap_squire_cho_cai_tien_chat_luong_khong_keo_sang_its():
    k17 = [c for c, _ in K.chuan_ap_dung("cohort", "", QI)]
    assert "SQUIRE 2.0" in k17 and any(c.startswith("STROBE") for c in k17), k17
    assert "SQUIRE 2.0" not in [c for c, _ in K.chuan_ap_dung("cohort", "", ITS)]
    k18 = [c for c, _ in TBT.chuan_ap_dung_ban_thao("cohort", "", bien_the=QI)]
    assert "SQUIRE 2.0" in k18, k18
    assert "SQUIRE 2.0" not in [c for c, _ in TBT.chuan_ap_dung_ban_thao("cohort", "", bien_the=ITS)]


@pytest.mark.parametrize("khai,ky_vong", [(None, None), (False, False), (True, True)])
def test_icmje_cai_tien_chat_luong_pi_phai_khai_phan_bo_tien_cuu(khai, ky_vong):
    assert QI in BT.BIEN_THE_CAN_KHAI_ICMJE and QI not in BT.BIEN_THE_THU_NGHIEM_ICMJE
    assert BT.la_thu_nghiem_icmje("cohort", khai, QI)[0] is ky_vong


# ═══════════════════════════════════ kịch bản giả lập + sổ phạm vi
def test_kich_ban_dung_nen_g0_its_va_tieu_de_neu_sang_kien_cai_tien():
    assert KB_QI["study"] == KB_ITS["study"] and KB_QI["nen_g0_tu"] == "thuan_tap_its"
    assert KB_QI["id_test"] == "cohort_cai_tien_chat_luong"
    assert re.search(TBT.CAI_TIEN_TD, KB_QI["tieu_de"], re.IGNORECASE)  # SQUIRE 2.0 mục 1
    g1 = KB_QI["pi"]["G1"]
    assert g1["bien_the_thiet_ke"]["ma"] == QI and g1["interventional"] is False
    assert KB_QI["ho_so_tron_vong"]["tham_so_G8"]["interventional"] is False
    # kịch bản gốc không bị đổi khi dựng kịch bản kế thừa
    assert KB_ITS["pi"]["G1"]["bien_the_thiet_ke"]["ma"] == ITS and "tieu_de" not in KB_ITS


def test_so_pham_vi_do_cai_tien_chat_luong_tron_vong():
    x = {r["ma"]: r for r in PV.do(BASE)["loai"]}[QI]
    assert x["trang_thai"] == PV.TRON_VONG, x["ly_do"]
    assert x["kich_ban_dat"] == ["cohort_cai_tien_chat_luong"]


# ═══════════════════════════════════ đặt mục biến thể đúng phần đề cương (lượt trọn vòng 1)
def _n_gia(kb: dict) -> types.SimpleNamespace:
    g1 = kb["pi"]["G1"]
    return types.SimpleNamespace(meta=_meta(kb), thiet_ke="cohort", g3cp={}, sap_text="",
                                 g1={"objectives": ["Ước lượng thay đổi mức và độ dốc"]}, s=lambda *_a: None,
                                 td=types.SimpleNamespace(thay=lambda x: x, so=lambda _p: 14, thu_tu=[]),
                                 _g1=g1)


def test_moi_nhom_dat_cho_tro_toi_muc_cua_bien_the_va_chuong_hop_le():
    """Nhóm đặt chỗ trỏ tới khoá không có trong `muc` ⇒ mục im lặng biến khỏi đề cương; chương lời khai sai ⇒ bản thảo
    thiếu dòng."""
    for ma, bt in BT.BIEN_THE.items():
        khoa = {k for k, _ in bt.get("muc", ())}
        for nhom in SD.NHOM_NGOAI_4_1:
            assert set(bt.get(nhom, ())) <= khoa, (ma, nhom)
        for kh, nhan, chuong in bt.get("bao_cao_tac_gia", ()):
            assert chuong in ("ket_qua", "ban_luan_ap_dung") and kh and nhan, (ma, kh)
    qi = BT.BIEN_THE[QI]
    assert qi["muc_tai_tong_quan"] == ("khung_ly_thuyet",) and qi["muc_tai_phoi_nhiem"] == ("can_thiep_cai_tien",)
    assert qi["muc_tai_bien_so"] == ("thuoc_do", "boi_canh")
    assert qi["muc_tai_ban_luan"] == ("he_qua_ngoai_y_muon", "ben_vung")


def test_de_cuong_nop_bo_muc_dat_cho_khoi_4_1_va_in_dung_nhom():
    n = _n_gia(KB_QI)
    khoi41 = "\n".join(SD.khoi_bien_the_thiet_ke(n))
    assert "Vấn đề chất lượng tại chỗ" in khoi41 and "Chuẩn báo cáo riêng của thiết kế: SQUIRE 2.0 [14]" in khoi41
    for nhan in ("Khung lý thuyết hoặc mô hình cải tiến", "Can thiệp cải tiến mô tả", "Thước đo quá trình",
                 "Yếu tố bối cảnh quan trọng", "Cách ghi nhận hệ quả ngoài ý muốn", "Kế hoạch duy trì"):
        assert nhan not in khoi41, nhan
    assert SD.dong_muc_bien_the(n, "muc_tai_tong_quan", gach_dau=False)[0].startswith(
        "Khung lý thuyết hoặc mô hình cải tiến và lý do kỳ vọng can thiệp có hiệu quả")
    assert SD.dong_muc_bien_the(n, "muc_tai_phoi_nhiem")[0].startswith("- Can thiệp cải tiến mô tả đủ chi tiết")
    assert [x.split(":")[0] for x in SD.dong_muc_bien_the(n, "muc_tai_bien_so")] == [
        "- Thước đo quá trình, thước đo kết cục và thước đo cân bằng",
        "- Yếu tố bối cảnh quan trọng lúc bắt đầu và cách đánh giá bối cảnh liên tục trong suốt dự án "
        "(SQUIRE 2.0 mục 7, 10b)"]


def test_de_cuong_nop_ban_luan_co_tieu_muc_rieng_cua_thiet_ke():
    n = _n_gia(KB_QI)
    bl = SD.ban_luan_du_kien(n, [], 4)
    assert "### 5.4.2. Nội dung bàn luận riêng của thiết kế" in bl
    van = "\n".join(bl)
    assert re.search(r"chi phí", van) and re.search(r"bền vững", van) and "ngoài ý muốn" in van
    # biến thể không khai nhóm bàn luận ⇒ không có tiểu mục rỗng
    assert not any("riêng của thiết kế" in x for x in SD.ban_luan_du_kien(_n_gia(KB_ITS), [], 4))


def test_k17_squire_dat_khi_muc_o_dung_phan_va_thieu_khi_don_o_4_1():
    """Khuôn đề cương nhỏ: cùng các câu, đặt ở phần đúng ⇒ SQUIRE 5/8a/10a/10b/13e/15e/17b đạt; dồn ở 4.1 ⇒ thiếu."""
    k = KB_QI["pi"]["G1"]["bien_the_thiet_ke"]
    n = _n_gia(KB_QI)
    tq = SD.dong_muc_bien_the(n, "muc_tai_tong_quan", gach_dau=False)
    pn = SD.dong_muc_bien_the(n, "muc_tai_phoi_nhiem")
    bs = SD.dong_muc_bien_the(n, "muc_tai_bien_so")
    bl = SD.dong_muc_bien_the(n, "muc_tai_ban_luan")

    def md(o_41: bool) -> str:
        dung = [] if o_41 else tq
        return "\n".join(["# 1. ĐẶT VẤN ĐỀ", "", str(k["van_de_tai_cho"]), "", "# 3. TỔNG QUAN", "",
                          "## 3.4. Khung lý thuyết của nghiên cứu", "", *dung, "", "# 4. ĐỐI TƯỢNG VÀ PHƯƠNG PHÁP", "",
                          "## 4.1. Thiết kế nghiên cứu", "", *(tq + pn + bs + bl if o_41 else []), "",
                          "## 4.5. Phơi nhiễm và nhóm so sánh", "", *([] if o_41 else pn), "",
                          "## 4.6. Biến số và chỉ số nghiên cứu", "", *([] if o_41 else bs), "",
                          "# 5. DỰ KIẾN KẾT QUẢ", "", "## 5.4. Dự kiến bàn luận", "", *([] if o_41 else bl), ""])

    def trang_thai(van: str) -> dict:
        kq = K.doi_chieu(van, "cohort", bien_the=QI)
        return {r.ma: r.trang_thai for r in kq["ket_qua"] if r.chuan == "SQUIRE 2.0"}

    dat, don = trang_thai(md(False)), trang_thai(md(True))
    for ma in ("5", "8a", "10a", "10b", "13e", "15e", "17b"):
        assert dat[ma] == "dat", (ma, dat[ma])
        assert don[ma] == "thieu", (ma, don[ma])


# ═══════════════════════════════════ bản thảo G7 + K18
def _meta_g7(loi: dict | None = None) -> dict:
    m = _meta(KB_QI)
    if loi is not None:
        m["gate_params"]["G7"] = {"bien_the_bao_cao": loi}
    return m


def test_g7_khoi_bien_the_ke_thua_chep_muc_rieng_va_loi_khai_tac_gia():
    loi = KB_QI["ho_so_tron_vong"]["tac_gia_G7"]["bien_the_bao_cao"]
    ra = G7._khoi_bien_the_ke_thua_g7(_meta_g7(loi), "cohort")
    gt, pp = "\n".join(ra["gioi_thieu"]), "\n".join(ra["phuong_phap_3"])
    assert gt.startswith("Khung lý thuyết hoặc mô hình cải tiến và lý do kỳ vọng can thiệp có hiệu quả: mô hình")
    assert "Báo cáo theo thêm SQUIRE 2.0" in pp and "*Thước đo quá trình, thước đo kết cục" in pp
    assert "*Kế hoạch duy trì cải tiến" in pp and "Khung lý thuyết" not in pp
    assert "Tự tương quan" not in pp and "Nguồn dữ liệu và đơn vị thời gian" not in pp  # mục của bộ máy ITS không chép
    kq, bl = "\n".join(ra["ket_qua"]), "\n".join(ra["ban_luan_ap_dung"])
    assert "*Yếu tố bối cảnh tương tác với can thiệp" in kq and "*Hệ quả ngoài ý muốn đã ghi nhận:* thời gian" in kq
    assert bl.startswith("*Liên hệ phát hiện chính với lý do thực hiện và mục tiêu cụ thể") and "[CẦN" not in bl


def test_g7_thieu_loi_khai_thi_o_can_va_its_khong_co_khoi():
    ra = G7._khoi_bien_the_ke_thua_g7(_meta_g7({}), "cohort")
    assert all("[CẦN —" in x and "gate_params.G7.bien_the_bao_cao." in x for x in ra["ket_qua"] if x)
    assert len([x for x in ra["ket_qua"] if x]) == 2
    assert all(not v for v in G7._khoi_bien_the_ke_thua_g7(_meta(KB_ITS), "cohort").values())
    assert "bien_the_bao_cao" in G7.KHOA_TAC_GIA_BAN_THAO  # bộ giả lập chép lời khai theo danh sách này


def test_k18_squire_6_cham_cau_muc_tieu_van_xuoi_cua_bai_bao():
    m = next(x for x in TBT.danh_sach_muc_ban_thao("SQUIRE 2.0", "cohort", QI) if x.ma == "6")
    yt = m.yeu_to[0]
    assert yt.mau == TBT.MUC_TIEU_CU_THE_BT and set(m.phan) == {"gioi_thieu", "tom_tat"}
    assert re.search(yt.mau, "Nghiên cứu này nhằm ước lượng thay đổi mức của tỷ lệ kiểm soát", re.IGNORECASE)


def _thu_muc_qi(tmp_path: Path, g7: dict | None = None) -> Path:
    g1 = {"design": "cohort", "intervention_or_exposure": "Chương trình chuẩn hoá kiểm soát tăng huyết áp",
          "comparator": "Xu hướng trước kéo dài", BT.KHOA_G1: KB_QI["pi"]["G1"]["bien_the_thiet_ke"]}
    meta = {"gate_params": {"G1": g1, **({"G7": g7} if g7 is not None else {})}}
    (tmp_path / "study_meta.json").write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8", newline="\n")
    return tmp_path


def _phan(van: str, tieu_de: str) -> str:
    """Thân một mục «## x.y. <tiêu đề>» tới đề mục kế tiếp."""
    m = re.search(rf"^## \d+\.\d+\. {re.escape(tieu_de)}$\n(.*?)(?=^#{{1,3}} |\Z)", van, re.M | re.S)
    assert m, tieu_de
    return m.group(1)


def test_chuong_de_cuong_that_in_muc_squire_o_tong_quan_can_thiep_bien_so(tmp_path):
    n = SD.Nguon(_thu_muc_qi(tmp_path), "ZZ")
    tq = _phan("\n".join(SD.chuong_tong_quan(n)), "Khung lý thuyết của nghiên cứu")
    assert "lý do kỳ vọng can thiệp có hiệu quả" in tq and "PDSA" in tq
    pp = "\n".join(SD.chuong_phuong_phap(n))
    assert "- Can thiệp cải tiến mô tả đủ chi tiết" in _phan(pp, "Phơi nhiễm và nhóm so sánh")
    bs = _phan(pp, "Biến số và chỉ số nghiên cứu")
    assert "- Thước đo quá trình, thước đo kết cục và thước đo cân bằng:" in bs
    assert "- Yếu tố bối cảnh quan trọng lúc bắt đầu" in bs
    tk = _phan(pp, "Thiết kế nghiên cứu")
    assert "Vấn đề chất lượng tại chỗ" in tk and "Thước đo quá trình" not in tk and "Can thiệp cải tiến" not in tk


def test_g7_noi_khoi_bien_the_ke_thua_vao_khoi_chuan_bao_cao(tmp_path):
    loi = KB_QI["ho_so_tron_vong"]["tac_gia_G7"]["bien_the_bao_cao"]
    ra = G7.khoi_chuan_bao_cao_g7(_thu_muc_qi(tmp_path, {"bien_the_bao_cao": loi}), "ZZ", "cohort")
    assert any("Báo cáo theo thêm SQUIRE 2.0" in x for x in ra["phuong_phap_3"])
    assert any(x.startswith("*Hệ quả ngoài ý muốn đã ghi nhận:* thời gian") for x in ra["ket_qua"])
    assert any(x.startswith("*Liên hệ phát hiện chính") for x in ra["ban_luan_ap_dung"])
