"""Biến thể BÁO CÁO CA LÂM SÀNG — case_report (16/12/2026, phạm vi mọi loại nghiên cứu, loại 3/23).

Sổ phạm vi (`config/pham_vi_loai_nghien_cuu.json`) ghi «báo cáo ca» (CARE 2013, Gagnier 2013, PMID 24228906) là loại
chưa có đường trong chuỗi G0–G10. Biến thể chạy trên mã chuỗi cắt ngang nhưng MỘT người bệnh: mọi bộ máy suy luận của
mã chuỗi (tỷ lệ + KTC Wilson, hồi quy) suy biến khi n = 1 và sai đối tượng ⇒ bộ máy riêng `mo_hinh_mo_ta_ca` chỉ MÔ TẢ
diễn tiến theo dòng thời gian (CARE 7, 10a). Mỗi test khoá một hành vi:

  · sổ biến thể: CARE 2013 là chuẩn báo cáo, bí danh, nhóm đặt chỗ (Tổng quan · Trình bày ca · Bàn luận · Đạo đức);
  · G3: bộ tính n = 1 + lịch mốc định trước (từ chối n ≠ 1, lịch không tăng ngặt);
  · K17/K18: CARE THAY STROBE (và RECORD, CROSS) của mã chuỗi cắt ngang — không chấm hai lần;
  · bộ máy G6: giá trị đầu/cuối/thay đổi/nhỏ nhất/lớn nhất đúng; từ chối nhiều dòng, ô trống, ngày không tăng;
  · G6 ghép cột mốc từ ma trận (vai «lan_do» + kết cục chính) và ngày mốc từ G1 — không đoán theo tên biến;
  · hợp đồng SAP §4 «báo cáo ca lâm sàng» ⇒ họ «mo_ta_ca» độc quyền; script phải gọi `dien_tien_ca(`;
  · bảng diễn giải G6.5: «—» ở cột KTC chỉ được nhận cho biến thể case_report;
  · G7: khối CARE (Điều ca này bổ sung · Trình bày ca 5–10 · đồng ý công bố · lời khai tác giả) và bảng dòng thời gian
    của G6; K18 lấy CARE làm bảng kiểm bài báo;
  · đề cương: «Trình bày ca» là tiểu mục riêng của chương 4, đồng ý công bố ở mục Đạo đức;
  · kịch bản giả lập `cat_ngang_bao_cao_ca` một dòng dữ liệu, lịch mốc G1 khớp cột ma trận.
"""
from __future__ import annotations

import json
import sys
import types
from pathlib import Path

import pytest

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE / "tools"))

import bien_the_thiet_ke as BT  # noqa: E402
import co_mau_bien_the as CMB  # noqa: E402
import dien_giai_ket_qua as DG  # noqa: E402
import g6_quality_gate as G6Q  # noqa: E402
import gia_lap_bien_the_kho as BTK  # noqa: E402
import gia_lap_tron_vong as GLT  # noqa: E402
import hop_dong_sap as HD  # noqa: E402
import kiem_chuan_de_cuong_theo_muc as K  # noqa: E402
import mo_hinh_mo_ta_ca as MTC  # noqa: E402
import run_g6_auto as G6  # noqa: E402
import run_g7_auto as G7  # noqa: E402
import sinh_de_cuong_nop_hoi_dong as SD  # noqa: E402
import tieu_chi_ban_thao as TBT  # noqa: E402

CA = "case_report"
KB = BTK.kich_ban_kho()["cat_ngang_bao_cao_ca"]
KHOI = KB["pi"]["G1"]["bien_the_thiet_ke"]


def _meta(khoi: dict | None = None) -> dict:
    return {"gate_params": {"G1": {"design": "cross_sectional", BT.KHOA_G1: khoi if khoi is not None else KHOI}}}


# ═══════════════════════════════════ sổ biến thể
def test_so_bien_the_bao_cao_ca_chuan_care_va_nhom_dat_cho():
    bt = BT.BIEN_THE[CA]
    assert bt["ma_chuoi"] == ("cross_sectional",) and "bo_may" not in bt
    assert [c[0] for c in bt["chuan_bao_cao"]] == ["CARE 2013"] and bt["chuan_bao_cao"][0][2] == "24228906"
    assert bt["muc_tai_tong_quan"] == ("ly_do_bao_cao",)
    assert bt["muc_tai_trinh_bay_ca"] == ("thong_tin_nguoi_benh", "tien_su_benh_kem", "kham_lam_sang", "dong_thoi_gian",
                                          "danh_gia_chan_doan", "can_thiep_dieu_tri", "theo_doi_ket_cuc",
                                          "quan_diem_nguoi_benh")
    assert bt["muc_tai_ban_luan"] == ("ke_hoach_ban_luan",) and bt["muc_tai_dao_duc"] == ("dong_y_cong_bo",)
    assert [(k, c) for k, _n, c in bt["bao_cao_tac_gia"]] == [("quan_diem_thuc_te", "ket_qua"),
                                                              ("bai_hoc_chinh", "ban_luan_ap_dung")]
    assert bt["thiet_ke_hinh"] == "mo_ta_ca"


@pytest.mark.parametrize("pin", ["case_report", "bao_cao_ca", "báo cáo ca", "CARE"])
def test_bi_danh_bao_cao_ca(pin):
    assert BT.goi_y_tu_pin(pin) == (CA, "cross_sectional")


def test_khoi_kich_ban_dat_va_thieu_muc_care_thi_bao():
    assert BT.kiem(_meta()) == []
    for khoa in ("dong_thoi_gian", "dong_y_cong_bo"):
        loi = BT.kiem(_meta({x: v for x, v in KHOI.items() if x != khoa}))
        assert any(f"thiếu «{khoa}»" in x for x in loi), (khoa, loi)


# ═══════════════════════════════════ G3
def test_bo_tinh_g3_bao_cao_ca_mot_nguoi_va_lich_moc():
    kq = CMB.tinh(CA, {"n": 1, "thoi_diem": [0, 14, 90, 180]})
    assert kq["loi"] == [] and kq["ket_qua"] == {"n": 1, "so_moc": 4, "thoi_diem": [0.0, 14.0, 90.0, 180.0]}
    assert kq["can_co"] == ["1 người bệnh"]
    assert any("MỘT người bệnh" in x for x in CMB.tinh(CA, {"n": 2, "thoi_diem": [0, 14]})["loi"])
    for xau in ([14, 0], [0], [0, 0, 5], [-1, 3]):
        assert CMB.tinh(CA, {"thoi_diem": xau})["loi"], xau


def test_moc_thoi_gian_ca_doc_tu_g1_chi_khi_bien_the_bao_cao_ca():
    assert BT.moc_thoi_gian_ca(_meta()) == [0.0, 14.0, 90.0, 180.0]
    assert BT.moc_thoi_gian_ca({"gate_params": {"G1": {"design": "cross_sectional"}}}) is None
    khac = {**KHOI, "ma": "case_series"}
    assert BT.moc_thoi_gian_ca(_meta(khac)) is None


# ═══════════════════════════════════ K17 / K18
def test_k17_k18_care_thay_strobe_cua_ma_chuoi_cat_ngang():
    ds = [c for c, _ in K.chuan_ap_dung("cross_sectional", "", CA)]
    assert "CARE 2013" in ds and "STROBE 2007" not in ds
    assert "STROBE 2007" in [c for c, _ in K.chuan_ap_dung("cross_sectional", "", "case_series")]
    ban = [c for c, _ in TBT.chuan_ap_dung_ban_thao("cross_sectional", "", bien_the=CA)]
    assert "CARE 2013" in ban and "STROBE 2007" not in ban
    assert TBT.THAY_BAI_BAO_BOI_BIEN_THE["CARE 2013"] == ("STROBE 2007", "RECORD 2015", "CROSS 2021")


# ═══════════════════════════════════ bộ máy G6
HANG = [{"a0": 168, "a1": 158, "a2": 134, "a3": 128, "k0": 3.1, "k1": 3.6, "k2": 4.3, "k3": 4.4}]
COT, NGAY, PHU = ["a0", "a1", "a2", "a3"], [0, 14, 90, 180], ["k0", "k1", "k2", "k3"]


def test_mo_hinh_mo_ta_ca_dien_tien_dung_so():
    kq = MTC.phan_tich(HANG, COT, NGAY, PHU)
    assert kq["n_nguoi"] == 1 and kq["so_moc"] == 4 and kq["thoi_gian_theo_doi"] == 180 and kq["so_chi_so"] == 2
    c1, c2 = kq["chi_so"]
    assert (c1["dau"], c1["cuoi"], c1["thay_doi"]) == (168, 128, -40)
    assert c1["thay_doi_pt"] == pytest.approx(-40 / 168 * 100)
    assert (c1["nho_nhat"], c1["ngay_nho_nhat"], c1["lon_nhat"], c1["ngay_lon_nhat"]) == (128, 180, 168, 0)
    assert c2["ten"] == "k3" and c2["thay_doi"] == pytest.approx(1.3)
    assert [x["ngay"] for x in c1["chuoi"]] == [0, 14, 90, 180]
    so = MTC.so_doi_chieu(kq)
    assert so["td_1"] == -40 and so["min_2"] == 3.1 and so["n_2"] == 4
    assert set(MTC.ten_khoa_doi_chieu({"cot_moc": COT, "cot_phu": PHU})) == set(so)
    assert "dien_tien" not in MTC.kich_ban_r({"cot_moc": COT, "ngay_moc": NGAY, "cot_phu": PHU})  # base R, không gói


@pytest.mark.parametrize("hang,cot,ngay,phu,thong_diep", [
    (HANG * 2, COT, NGAY, None, "MỘT người bệnh"),
    ([{**HANG[0], "a2": ""}], COT, NGAY, None, "trống"),
    (HANG, COT, [0, 90, 14, 180], None, "TĂNG dần"),
    (HANG, COT, [0, 14, 14, 180], None, "TĂNG dần"),  # hai mốc cùng ngày — không tăng NGẶT
    (HANG, COT, [0, 14, 90], None, "mỗi mốc một ngày"),
    (HANG, ["a0"], [0], None, "≥ 2 mốc"),
    (HANG, COT, NGAY, ["k0", "k1", "k2"], "không chia hết"),
    (HANG, COT, NGAY, ["a0", "a1", "a2", "a3"], "khai trùng"),
])
def test_mo_hinh_mo_ta_ca_tu_choi(hang, cot, ngay, phu, thong_diep):
    with pytest.raises(MTC.TuChoi, match=thong_diep):
        MTC.phan_tich(hang, cot, ngay, phu)


def test_g6_ghep_cot_moc_tu_ma_tran_va_ngay_tu_g1():
    v = {"vai_tro_ma_tran": {"ket_cuc": "ha_tt_n180", "lan_do": {"ha_tt_n180": ["ha_tt_n0", "ha_tt_n14", "ha_tt_n90"],
                                                                 "kali_n180": ["kali_n0", "kali_n14", "kali_n90"]},
                             "ket_cuc_phu": ["kali_n180"]},
         "all_vars": [f"{b}_n{d}" for b in ("ha_tt", "kali") for d in NGAY]}
    assert G6.ap_mo_ta_ca(v, _meta()) is None
    assert v["ca_cot"] == ["ha_tt_n0", "ha_tt_n14", "ha_tt_n90", "ha_tt_n180"] and v["ca_ngay"] == [0, 14, 90, 180]
    assert v["ca_phu"] == ["kali_n0", "kali_n14", "kali_n90", "kali_n180"] and v["outcome"] == "ha_tt_n180"
    # dòng thời gian G1 lệch số mốc ⇒ DỪNG; không có vai lan_do ⇒ DỪNG (không đoán theo tên biến)
    lech = {**KHOI, "co_mau": {**KHOI["co_mau"], "tham_so": {"n": 1, "thoi_diem": [0, 90, 180]}}}
    assert "không khớp" in (G6.ap_mo_ta_ca(json.loads(json.dumps(v)), _meta(lech)) or "")
    assert "vai ma trận" in (G6.ap_mo_ta_ca({"vai_tro_ma_tran": {"ket_cuc": "ha_tt_n180"}}, _meta()) or "")


def test_hop_dong_sap_ho_mo_ta_ca_doc_quyen_va_script_phai_goi_dien_tien_ca():
    sap4 = BT.BIEN_THE[CA]["phuong_phap_sap4"]
    assert HD.ho_mo_hinh(sap4) == {"mo_ta_ca"}
    assert HD.ho_mo_hinh("Tỷ lệ kiểm soát kèm KTC 95% Wilson; chuỗi ca") != {"mo_ta_ca"}
    assert G6Q._ho_mo_hinh_script("kq <- dien_tien_ca(df, cot_moc = c('a'))\n") == ["mo_ta_ca"]
    assert "mo_ta_ca" not in G6Q._ho_mo_hinh_script("binom.test(1, 1)\n")
    assert "dien_tien_ca <- function" in G6.HAM_R_MO_TA_CA


# ═══════════════════════════════════ bảng diễn giải G6.5
def _bang(ktc: str) -> list:
    return [list(DG.COT_BANG_CHINH), ["Huyết áp tâm thu", "mmHg", "128,0", ktc, "—", "Đạt đích", "G6_ket_qua.json"]]


@pytest.mark.parametrize("ma,nhan", [("case_report", True), ("case_series", False), ("", False)])
def test_dien_giai_ktc_gach_chi_nhan_cho_bao_cao_ca(tmp_path, ma, nhan):
    meta = json.dumps(_meta({"ma": ma} if ma else {}))
    (tmp_path / "study_meta.json").write_text(meta, encoding="utf-8", newline="\n")
    (tmp_path / "G6_ket_qua.json").write_text('{"cuoi": 128.0}', encoding="utf-8", newline="\n")
    ra: list = []
    DG._kiem_bang_chinh(tmp_path, _bang("—"), ra)
    assert (not any("phải ghi hai cận" in x for x in ra)) is nhan, ra
    ra2: list = []
    DG._kiem_bang_chinh(tmp_path, _bang("130,0–140,0"), ra2)  # có KTC thì vẫn phải chứa ước lượng
    assert any("nằm ngoài KTC" in x for x in ra2)


# ═══════════════════════════════════ G7 + K18
KQ = MTC.phan_tich(HANG, COT, NGAY, PHU)


def test_g7_khoi_g6_bao_cao_ca_chep_dong_thoi_gian_khong_ktc():
    van = "\n".join(G7._khoi_mo_ta_ca_g6(KQ, "G6_tom_tat.json", ""))
    # số chép NGUYÊN VĂN tóm tắt G6 (bộ tự kiểm `kiem_so_trich_g6` đòi khớp chuỗi) — không làm tròn ở G7; dấu ⟦0⟧
    # chỉ báo bản nộp in ngày không phần thập phân. Tên chỉ số là MỌI cột của nó: chỉ ghi cột của mốc cuối thì bài gọi
    # cả dòng thời gian bằng tên của ngày 180 (25/12/2026)
    assert "| `a0+a1+a2+a3` | 168.0 (0.0⟦0⟧) | 128.0 (180.0⟦0⟧) | -40.0 |" in van
    assert "| `a0+a1+a2+a3` | 3 | 90.0⟦0⟧ | `a2` | 134.0 |" in van
    assert "| `a3` | 168.0" not in van
    assert "95%" not in van and "p =" not in van
    assert G7._khoi_dac_thu_g6("mo_ta_ca", KQ, "G6_tom_tat.json")  # nhánh định tuyến họ «mo_ta_ca»


def test_g7_khoi_care_co_muc_trinh_bay_ca_dong_y_va_loi_khai_tac_gia():
    m = _meta()
    m["gate_params"]["G7"] = {"bien_the_bao_cao": KB["ho_so_tron_vong"]["tac_gia_G7"]["bien_the_bao_cao"]}
    ra = G7._khoi_bao_cao_ca_g7(m)
    tom, pp, kq, bl = ("\n".join(ra[k]) for k in ("tom_tat", "phuong_phap_3", "ket_qua", "ban_luan_ap_dung"))
    assert tom.startswith("**Điều ca này bổ sung:** ") and "[CẦN" not in tom
    assert "Báo cáo theo CARE 2013" in pp and "Đồng ý cho công bố" in pp
    assert "**Trình bày ca (CARE 2013 mục 5–10):**" in kq
    for nhan in ("Thông tin người bệnh", "Dòng thời gian", "Đánh giá chẩn đoán", "Theo dõi và kết cục",
                 "Quan điểm và trải nghiệm người bệnh đã chia sẻ"):
        assert nhan in kq, nhan
    assert "Bài học chính rút ra từ ca" in bl and "[CẦN" not in kq + bl
    # lời khai vắng ⇒ ô [CẦN] (K18 vẫn báo thiếu); biến thể khác ⇒ rỗng
    assert "[CẦN" in "\n".join(G7._khoi_bao_cao_ca_g7(_meta())["ket_qua"])
    assert not any(G7._khoi_bao_cao_ca_g7(_meta({**KHOI, "ma": "case_series"})).values())


def test_g7_bang_kiem_bai_bao_la_care():
    assert G7.chuan_bai_bao_bien_the_g7("cross_sectional", CA) == "CARE 2013"
    assert G7.chuan_bai_bao_bien_the_g7("cross_sectional", "case_series") == ""


# ═══════════════════════════════════ đề cương
def _n_gia() -> types.SimpleNamespace:
    return types.SimpleNamespace(meta=_meta(), thiet_ke="cross_sectional", g3cp={}, sap_text="",
                                 g1={"objectives": ["Mô tả diễn tiến"]}, s=lambda *_a: None,
                                 td=types.SimpleNamespace(thay=lambda x: x, so=lambda _p: 21, thu_tu=[]))


def test_de_cuong_trinh_bay_ca_va_dong_y_cong_bo_khong_don_o_4_1():
    n = _n_gia()
    khoi41 = "\n".join(SD.khoi_bien_the_thiet_ke(n))
    for nhan in ("Thông tin người bệnh", "Dòng thời gian", "Đồng ý cho công bố", "Lý do báo cáo ca"):
        assert nhan not in khoi41, nhan
    ca = "\n".join(SD.dong_muc_bien_the(n, "muc_tai_trinh_bay_ca"))
    assert "Thông tin người bệnh" in ca and "Dòng thời gian" in ca and "Đồng ý cho công bố" not in ca
    assert "Đồng ý cho công bố" in "\n".join(SD.dong_muc_bien_the(n, "muc_tai_dao_duc"))
    assert {"muc_tai_trinh_bay_ca", "muc_tai_dao_duc"} <= set(SD.NHOM_NGOAI_4_1)


# ═══════════════════════════════════ kịch bản giả lập
def test_kich_ban_mot_dong_du_lieu_va_lich_moc_khop_ma_tran():
    hang = GLT.sinh_du_lieu("cross_sectional", KB["bien_so"], KB["pi"]["G3"], 1, 1, KB["bien_the"])
    assert len(hang) == 1 and hang[0]["ha_tt_n0"] == 168 and hang[0]["kali_n180"] == 4.4
    moc = KHOI["co_mau"]["tham_so"]["thoi_diem"]
    lan_do = [r[3] for r in KB["bien_so"]["ma_tran"] if r[2] == "lan_do" and r[3].startswith("ha_tt")]
    assert len(lan_do) + 1 == len(moc) and KB["ho_so_tron_vong"]["g6"][0]["tham_so"]["ngay_moc"] == moc
    assert KB["ho_so_tron_vong"]["ky_G2"]["--g2-recruitment-mode"] == "RETROSPECTIVE_SECONDARY_DATA"
    assert "--g2-icf-version" in KB["ho_so_tron_vong"]["ky_G2"]  # đồng ý công bố là ICF — không xin miễn


def test_gia_tri_cho_giu_loi_van_bao_cao_ca():
    tv = types.SimpleNamespace(_so_vn=GLT.TronVong._so_vn)  # staticmethod — không cần dựng cả lượt giả lập
    gt = GLT.TronVong._gia_tri_mo_ta_ca(tv, KQ)
    assert gt["ca1_dau"] == "168,0" and gt["ca1_thay_doi"] == "−40,0" and gt["ca_theo_doi"] == "180"
    assert gt["ca_so_moc"] == 4 and gt["ca2_cuoi"] == "4,4"


# ═══════════════════════════════════ G3 — N theo định nghĩa thiết kế (không đòi nguồn tỷ lệ p của mã chuỗi)
def _cham_g3(tmp_path, co_bien_the: bool):
    import g3_quality_gate as G3Q  # noqa: PLC0415

    art = tmp_path / "A4.md"
    art.write_text("", encoding="utf-8", newline="\n")
    g1 = dict(KB["pi"]["G1"])
    if not co_bien_the:
        g1.pop("bien_the_thiet_ke", None)
    g3 = {k: v for k, v in KB["pi"]["G3"].items() if k not in ("prevalence", "precision", "prevalence_source")}
    meta = {"gate_params": {"G1": g1, "G3": {**g3, "effect_source_confirmed": True}}}
    cp = {"design_code": "cross_sectional", "effect_type": "PREVALENCE", "n_total": 1, "n_adjusted": 1,
          "alpha": 0.05, "dropout": 0.0,
          "bien_the_co_mau": {"ma": CA, "n": 1, "so_nhom": 1, "don_vi": "nguoi", "nguon": "CARE 2013, PMID 24228906",
                              "loi": [], "n_adjusted": 1}}
    kq = G3Q.evaluate_g3_quality(study="S", checkpoint=cp, artifact_path=art, g0_checkpoint={}, g1_checkpoint={},
                                 meta=meta)
    return {c["id"]: c for c in kq["automatic_criteria"] + kq["human_criteria"]}


def test_g3_bao_cao_ca_khong_doi_nguon_ty_le_p_cua_ma_chuoi(tmp_path):
    co = _cham_g3(tmp_path, True)
    for ma in ("G3-AUTO-05", "G3-AUTO-08", "G3-AUTO-14", "G3-HUMAN-01"):
        assert co[ma]["status"] == "PASS", co[ma]
    assert "định nghĩa thiết kế" in co["G3-AUTO-05"]["evidence"]
    # không khai biến thể ⇒ vẫn là cắt ngang mô tả: đòi nguồn và ghim tỷ lệ p như cũ
    khong = _cham_g3(tmp_path, False)
    for ma in ("G3-AUTO-05", "G3-AUTO-08", "G3-AUTO-14", "G3-HUMAN-01"):
        assert khong[ma]["status"] == "REVIEW", khong[ma]


def test_g6_guardrail_r6_khong_doi_ktc_cho_bao_cao_ca():
    # một người bệnh ⇒ không có khoảng tin cậy (Murad 2018) — R6 ⚪ chỉ khi dòng «Phân tích chính» là báo cáo ca
    ca = ("**Thiết kế:** cross_sectional | **Chuẩn báo cáo:** STROBE\n"
          "**Phân tích chính:** Báo cáo ca lâm sàng — giá trị từng chỉ số ở mỗi mốc\n[CẦN A] [CẦN B] [CẦN C] DRAFT\n")
    loi, canh = G6.guardrail(ca, "")
    assert not [e for e in loi if e.startswith("R6")], loi
    assert any(w.startswith("R6 ⚪") and "báo cáo ca" in w for w in canh)
    # cắt ngang thường (không phải báo cáo ca) vẫn bị đòi ≥ 3 lần 95%CI
    loi2, _ = G6.guardrail(ca.replace("Báo cáo ca lâm sàng —", "Tỷ lệ hiện mắc —"), "")
    assert any(e.startswith("R6 🔴") for e in loi2), loi2


def test_tong_quan_g10_bao_cao_ca_chi_dan_nguon_cua_ban_thao():
    # trường kế thừa từ cắt ngang mô tả dẫn NCD-RisC (PMID 34450083) — chỉ có ở đề cương G10 ⇒ A12 quét muộn ⇒ vỡ G9
    g10 = KB["ho_so_tron_vong"]["dac_ta_G10"]
    van = " ".join(str(v) for v in g10.values())
    assert "34450083" not in van
    for k in ("literature_review", "literature_consensus", "literature_disagreements"):
        assert "26934393" in g10[k] or "18539224" in g10[k], k


def test_chuong_phuong_phap_that_in_trinh_bay_ca_va_dong_y_cong_bo_o_dao_duc(tmp_path):
    g1 = {"design": "cross_sectional", "objectives": ["Mô tả diễn tiến"], BT.KHOA_G1: KHOI}
    (tmp_path / "study_meta.json").write_text(json.dumps({"gate_params": {"G1": g1}}, ensure_ascii=False),
                                              encoding="utf-8", newline="\n")
    pp = "\n".join(SD.chuong_phuong_phap(SD.Nguon(tmp_path, "ZZ")))
    assert "Trình bày ca" in pp, "thiếu tiểu mục «Trình bày ca» (CARE 5–10)"
    trinh_bay = pp.split("Trình bày ca", 1)[1].split("Biến số và chỉ số nghiên cứu", 1)[0]
    assert "Thông tin người bệnh" in trinh_bay and "Dòng thời gian" in trinh_bay
    dao_duc = pp.split("Đạo đức trong nghiên cứu", 1)[1]
    assert "Đồng ý cho công bố" in dao_duc and "Đồng ý cho công bố" not in trinh_bay
