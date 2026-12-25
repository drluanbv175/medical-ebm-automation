# -*- coding: utf-8 -*-
"""Lỗi thấy khi đọc bài mô hình dự báo và bài tổng quan giả lập như một phản biện (24/12/2026), mọi cổng vẫn cho qua.

G1 khai mười yếu tố dự báo, mô hình dùng bốn, không nơi nào nói vì sao; Phương pháp chép câu «logistic/Cox hoặc ML»;
Bảng 1 in «Nhóm 0», «Nhóm 1»; hệ số của biến thang lớn làm tròn còn một chữ số; độ nhạy bootstrap in lại bảng của phân
tích chính mà không có chỉ số sau hiệu chỉnh; SAP hứa REML và Hartung–Knapp trong khi máy chạy DerSimonian–Laird. Dữ
liệu tổng hợp, không mạng."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pytest

TOOLS = Path(__file__).resolve().parent.parent / "tools"
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

import ban_nop_g7 as BN  # noqa: E402
import chay_sap_g6 as CS6  # noqa: E402
import hop_dong_sap as HD  # noqa: E402
import nhat_quan_xuyen_cong as NQ  # noqa: E402
import run_g4_auto as G4  # noqa: E402
import run_g7_auto as G7  # noqa: E402
import tieu_chi_ban_thao as TC  # noqa: E402


# ── yếu tố dự báo: G1 ↔ biến vào mô hình ─────────────────────────────────────────────────────────────────────────────
def _hd(bien: list) -> dict:
    return {"noi_dung": {"phan_tich_chinh": {"bien_doc_lap": bien}}}


def _meta(**g1) -> dict:
    return {"gate_params": {"G1": {"design": "prediction_model", **g1}}}


@pytest.mark.parametrize("v, n", [(["a", "b", ""], 2), ("tuổi (năm; làm tròn), giới; eGFR", 3), ("[CẦN — liệt kê]", 0),
                                  ("", 0), (None, 0)])
def test_dem_yeu_to_ung_vien(v, n):
    assert HD.so_yeu_to_ung_vien(v) == n


def test_mo_hinh_dung_it_yeu_to_hon_phai_noi_cach_chon():
    ung = ["tuổi", "giới", "LVEF", "eGFR", "natri"]
    loi = HD.kiem_yeu_to_du_bao(_hd(["tuoi", "lvef"]), _meta(candidate_predictors=ung))
    assert len(loi) == 1 and "5 yếu tố" in loi[0] and "2 biến" in loi[0] and "predictor_selection" in loi[0]
    khai = _meta(candidate_predictors=ung, predictor_selection="Hai yếu tố rõ vai trò nhất, chốt trước khi xem số liệu")
    assert HD.kiem_yeu_to_du_bao(_hd(["tuoi", "lvef"]), khai) == []
    cho = _meta(candidate_predictors=ung, predictor_selection="[CẦN — cách chọn]")
    assert HD.kiem_yeu_to_du_bao(_hd(["tuoi", "lvef"]), cho)  # ô chờ chưa phải lời khai
    assert HD.kiem_yeu_to_du_bao(_hd(["a", "b", "c", "d", "e"]), _meta(candidate_predictors=ung)) == []


def test_thieu_mot_trong_hai_so_hoac_thiet_ke_khac_thi_khong_ket_luan():
    ung = ["tuổi", "giới", "LVEF"]
    assert HD.kiem_yeu_to_du_bao(_hd([]), _meta(candidate_predictors=ung)) == []
    assert HD.kiem_yeu_to_du_bao(_hd(["tuoi"]), _meta()) == []
    assert HD.kiem_yeu_to_du_bao(None, None) == []
    thuan_tap = {"gate_params": {"G1": {"design": "cohort", "candidate_predictors": ung}}}
    assert HD.kiem_yeu_to_du_bao(_hd(["tuoi"]), thuan_tap) == []


def test_truc_muc_tieu_bao_lech_mem(monkeypatch):
    monkeypatch.setattr(NQ, "_nd_sap", lambda _t: _hd(["tuoi", "lvef"])["noi_dung"])
    meta = _meta(candidate_predictors=["a", "b", "c"], objectives=["MT1: xây dựng mô hình"])
    kq = NQ._truc_muc_tieu(meta, "SAP")
    assert kq["muc"] == NQ.MUC_LECH_MEM and "3 yếu tố" in kq["ghi_chu"]


def test_ban_thao_in_cach_chon_yeu_to(monkeypatch):
    g1 = {"candidate_predictors": ["tuổi", "giới"], "predictor_selection": "Chọn theo y văn, chốt từ đề cương"}
    monkeypatch.setattr(G7, "_g1_g2_g7", lambda _d: (g1, {}))
    khoi = "\n".join(G7._khoi_chan_doan_du_bao_g7(Path("."), "prediction"))
    assert "Cách chọn yếu tố vào mô hình:* Chọn theo y văn" in khoi


# ── câu phương pháp ở SAP: một phương pháp ───────────────────────────────────────────────────────────────────────────
def test_phuong_phap_du_bao_theo_loai_ket_cuc():
    assert G4._phuong_phap_du_bao({"ket_cuc": {"type": "nhị phân"}}).startswith("Hồi quy logistic;")
    assert G4._phuong_phap_du_bao({"ket_cuc": {"type": "thời gian tới biến cố"}}).startswith("Hồi quy Cox;")
    assert G4._phuong_phap_du_bao({}).startswith("[CẦN CHỐT loại kết cục")
    nguon = (TOOLS / "run_g4_auto.py").read_text(encoding="utf-8")
    assert "(hoặc log-binomial) → RR\"" not in nguon and '"Random/Fixed effects meta-analysis"' not in nguon


def _sap_gop(phuong_phap: str, mo_hinh: str) -> dict:
    return {"noi_dung": {"muc": {"4": {"nhan": {"Phương pháp": phuong_phap}}, "5": {"nhan": {"Mô hình gộp": mo_hinh}}}}}


GOP = [{"id": "MT1", "vai": "chinh", "tham_so": {"loai_dac_thu": "gop"}}]


@pytest.mark.parametrize("mo_hinh, chu", [
    ("hiệu ứng ngẫu nhiên, Paule–Mandel", "Paule–Mandel"),
    ("hiệu ứng ngẫu nhiên, phương sai theo Sidik–Jonkman", "Sidik–Jonkman"),
])
def test_sap_hua_cach_gop_may_khong_chay_thi_loi(mo_hinh, chu):
    loi = CS6.kiem_cach_tinh_sap(GOP, _sap_gop("Phân tích gộp", mo_hinh))
    assert len(loi) == 1 and f"SAP định trước {chu} nhưng" in loi[0]


def test_sap_gop_dung_cach_may_chay_thi_khong_bao():
    for mo_hinh in ("hiệu ứng ngẫu nhiên, REML và khoảng tin cậy Hartung–Knapp–Sidik–Jonkman là chính",
                    "DerSimonian–Laird là chính", ""):
        assert CS6.kiem_cach_tinh_sap(GOP, _sap_gop("Phân tích gộp", mo_hinh)) == []
    khac = [{"id": "MT1", "vai": "chinh", "tham_so": {"outcome": "y", "group": "g"}}]
    assert CS6.kiem_cach_tinh_sap(khac, _sap_gop("Mô hình hỗn hợp, REML", "")) == []


# ── bản thảo ─────────────────────────────────────────────────────────────────────────────────────────────────────────
def test_gia_thuyet_khong_ap_dung_khong_thanh_cau_chung_toi_gia_thuyet(tmp_path):
    def cau(design: str, h1: str) -> object:
        (tmp_path / "study_meta.json").write_text(json.dumps({"gate_params": {
            "G0": {"hypothesis_h1": h1}, "G1": {"design": design}}}, ensure_ascii=False),
            encoding="utf-8", newline="\n")
        return G7._cau_gia_thuyet_g7(tmp_path)

    assert cau("prediction_model", "Không áp dụng — nghiên cứu dự báo") == (
        "Nghiên cứu phát triển mô hình dự báo, không kiểm định giả thuyết định trước.")
    assert cau("cohort", "Không áp dụng") == "Nghiên cứu không đặt giả thuyết thống kê định trước."
    assert cau("cohort", "Phơi nhiễm làm tăng nguy cơ") is None


def test_bang1_cua_bai_du_bao_va_chan_doan_co_ten_nhom():
    tu_dien = [{"variable": "nhap_vien", "label": "Nhập viện trong 12 tháng", "field_type": "yesno"},
               {"variable": "sinh_thiet", "label": "Xơ hoá trên sinh thiết", "choices": "0, Không xơ | 1, Xơ nặng"}]
    t1 = {"n_per_group": {"0": 718, "1.0": 182}}
    du_bao = {"loai_dac_thu": "du_bao", "dac_ta_phan_tich": {"outcome": "nhap_vien"}, "table1": t1}
    assert G7.nhan_nhom_bang1(du_bao, tu_dien) == {"0": "Nhập viện trong 12 tháng: không",
                                                   "1.0": "Nhập viện trong 12 tháng: có"}
    chan_doan = {"loai_dac_thu": "chan_doan", "dac_ta_phan_tich": {"tham_chieu": "sinh_thiet"}, "table1": t1}
    assert G7.nhan_nhom_bang1(chan_doan, tu_dien) == {"0": "Không xơ", "1.0": "Xơ nặng"}
    # hồi quy thường không có `group` ⇒ không tự lấy kết cục làm nhóm
    assert G7.nhan_nhom_bang1({**du_bao, "loai_dac_thu": None}, tu_dien) == {}


@pytest.mark.parametrize("beta, chu", [(0.0003305432, "0,0003305"), (-2.5531, "-2,553"), (0.038354, "0,03835"),
                                       (0.0, "0,000"), (12.34567, "12,346")])
def test_he_so_mo_hinh_du_chu_so_co_nghia(beta, chu):
    assert G7.hien_so_g6(f"x = {G7._le_g6(beta, G7._le_he_so(beta))}; y") == f"x = {chu}; y"


def test_he_so_nho_khong_bi_cat_con_mot_chu_so(tmp_path, monkeypatch):
    tt = {"dac_thu": {"he_so": [{"bien": "(hằng số)", "beta": -2.5531}, {"bien": "ntprobnp", "beta": 0.0003305432}]}}
    monkeypatch.setattr(G7, "doc_tom_tat_g6_hop_le", lambda _d: {"hop_le": True, "tom_tat": tt})
    dong = G7._he_so_mo_hinh_g7(tmp_path)
    assert "`ntprobnp` = 0,0003305" in dong and "hằng số = -2,553" in dong


def _dac_thu(**them) -> dict:
    return {"loai_dac_thu": "du_bao", "n_total": 900,
            "dac_thu": {"n": 900, "c_statistic": {"auc": 0.7059}, "he_so": [{"bien": "tuoi", "or": 1.04}], **them}}


BOOT = {"B": 500, "B_hop_le": 498, "bieu_kien": {"c": 0.7059, "do_doc": 1.0, "citl": 0.0},
        "lac_quan_tb": {"c": 0.0079, "do_doc": 0.037, "citl": -0.003}, "c_hieu_chinh": 0.698,
        "do_doc_hieu_chinh": 0.963, "citl_hieu_chinh": 0.003}


def _khoi_do_nhay(monkeypatch, tmp_path, tt: dict) -> str:
    (tmp_path / "G6_analysis_summary.json").write_text(json.dumps(_dac_thu()), encoding="utf-8", newline="\n")
    monkeypatch.setattr(G7, "dung_ket_cuc_phu_g6", lambda *_a, **k: k["khoi_fn_dt"](tt, "x", "G6_DN", {}))
    return "\n".join(G7.hien_so_g6(G7.dung_do_nhay_g6(tmp_path)))


def test_do_nhay_bootstrap_in_chi_so_hieu_chinh_khong_lap_bang(monkeypatch, tmp_path):
    van = _khoi_do_nhay(monkeypatch, tmp_path, _dac_thu(bootstrap=BOOT))
    assert "| C-statistic | 0,706 | 0,008 | 0,698 |" in van and "| Độ dốc hiệu chuẩn | 1,000 | 0,037 | 0,963 |" in van
    assert "498 mẫu bootstrap" in van and "Yếu tố dự báo" not in van


def test_do_nhay_trung_phan_tich_chinh_chi_mot_cau(monkeypatch, tmp_path):
    van = _khoi_do_nhay(monkeypatch, tmp_path, _dac_thu())
    assert van.startswith("Ước lượng bằng đúng phân tích chính") and "|" not in van
    khac = _dac_thu()
    khac["dac_thu"]["he_so"][0]["or"] = 1.07  # hệ số khác ⇒ in đủ bảng
    assert "| Yếu tố dự báo | OR |" in _khoi_do_nhay(monkeypatch, tmp_path, khac)


def test_bang_lac_quan_thieu_so_thi_khong_dung():
    assert G7._bang_lac_quan_g6({**BOOT, "citl_hieu_chinh": None}) == [] and G7._bang_lac_quan_g6(None) == []


def test_ket_cuc_phu_khong_phan_tich_chi_noi_mot_lan():
    sap = {"phu_khong_phan_tich": [("Nhập viện vì suy tim", "Bộ biến không ghi nguyên nhân")]}

    def cau(khoi_phu: str, phu: list) -> str:
        khung = G7.khung_theo_thiet_ke_g7("prediction", phu, sap_tom_tat=sap)
        return "\n".join(khung["muc_ket_cuc"]("x", "chính", khoi_phu))

    mot = cau("- Nhập viện vì suy tim", ["Nhập viện vì suy tim"])
    assert mot.count("Nhập viện vì suy tim") == 1 and "Kết cục phụ x" not in mot and "không được phân tích" in mot
    hai = cau("- Nhập viện vì suy tim\n- Tử vong", ["Nhập viện vì suy tim", "Tử vong"])
    assert "Kết cục phụ x" in hai and "- Tử vong" in hai and hai.count("Nhập viện vì suy tim") == 1


def test_muc_ma_chu_xep_theo_thu_tu():
    o = "III: 212(30%); IV: 189(26%); II: 169(24%); I: 148(21%)"
    assert G7._o_muc_bang1(o, {}) == "I: 148 (21%); II: 169 (24%); III: 212 (30%); IV: 189 (26%)"
    ma = {"nhe": "Nhẹ", "nang": "Nặng"}
    assert G7._o_muc_bang1("nang: 5(50%); nhe: 5(50%)", ma) == "Nhẹ: 5 (50%); Nặng: 5 (50%)"
    assert G7._o_muc_bang1("12,5 [3–20]", {}) == "12,5 [3–20]"


def test_ten_bien_khong_gach_duoi_sau_chu_thay():
    nhan = {"ntprobnp": {"nhan": "NT-proBNP (pg/mL)"}}
    assert "thay «NT-proBNP (pg/mL)» — căn" in G7.gon_ten_may_g7("Định nghĩa thay thế: can2 thay ntprobnp — căn", nhan)
    assert G7.gon_ten_may_g7("dùng để thay thuoc — cũ", nhan) == "dùng để thay thuoc — cũ"


def test_cau_hoi_du_bao_khong_neu_vang_thu_nghiem_ngau_nhien():
    for tk in ("prediction", "diagnostic", "qualitative"):
        assert "ngẫu nhiên" not in G7.cau_so_nguon_g7(1, 0, design_code=tk)
        assert "chưa ghi nhận tổng quan hệ thống" in G7.cau_so_nguon_g7(0, 0, design_code=tk)
    assert "chưa ghi nhận thử nghiệm ngẫu nhiên" in G7.cau_so_nguon_g7(1, 0, design_code="rct")
    assert "2 thử nghiệm ngẫu nhiên" in G7.cau_so_nguon_g7(1, 2, design_code="prediction")


# ── đọc lần hai: hiệu chuẩn gần 0, dữ liệu thiếu, nhãn yếu tố dự báo, mục «không áp dụng» ─────────────────────────────
def test_hieu_chuan_chung_gan_khong_in_so_khong():
    van = "\n".join(G7.hien_so_g6(G7._bang_lac_quan_g6({**BOOT, "bieu_kien": {**BOOT["bieu_kien"], "citl": 1.2e-15}})))
    assert "| Hiệu chuẩn chung (calibration-in-the-large) | 0,000 |" in van and "0,0001" not in van
    assert G7.hien_so_g6("-0.0001⟦z⟧ và -0.0031⟦z⟧") == "0,000 và -0,003"


def _tom_thieu(n: int, loai: str = "du_bao") -> dict:
    return {"loai_dac_thu": loai, "n_loai_thieu": n, "thieu_theo_bien": {"tuoi": 0, "egfr": n}}


MI_SAP = {"du_lieu_thieu": "Multiple Imputation (MI, m=20, method=pmm)"}


@pytest.mark.parametrize("loai", ["du_bao", "chan_doan"])
def test_khong_ai_thieu_du_lieu_thi_noi_khong_can_gan(loai):
    mot = "\n".join(G7._dong_thieu_dac_thu(_tom_thieu(0, loai), MI_SAP))
    assert "Không người nào thiếu dữ liệu" in mot and "gán đa trị định trước trong SAP không cần dùng" in mot
    assert "gán đa trị" not in "\n".join(G7._dong_thieu_dac_thu(_tom_thieu(0, loai), {"du_lieu_thieu": "Ca đầy đủ"}))


def test_co_nguoi_bi_loai_ma_sap_dinh_gan_thi_cho_thong_ke_vien():
    van = "\n".join(G7._dong_thieu_dac_thu(_tom_thieu(37), MI_SAP))
    # 25/12/2026 (STROBE 14b đòi số thiếu của TỪNG biến): biến đủ dữ liệu được nói là không thiếu, không bị kể là thiếu
    assert "vì thiếu dữ liệu: 37" in van and "`egfr` (37 người)" in van
    assert "`tuoi` không thiếu" in van and "`tuoi` (" not in van
    assert "[CẦN THỐNG KÊ VIÊN" in van
    assert "[CẦN THỐNG KÊ" not in "\n".join(G7._dong_thieu_dac_thu(_tom_thieu(37), {"du_lieu_thieu": "Ca đầy đủ"}))
    assert G7._dong_thieu_dac_thu(_tom_thieu(37, "gop"), MI_SAP) == []  # loại hình khác có câu riêng
    assert G7._dong_thieu_dac_thu({"loai_dac_thu": "du_bao"}, MI_SAP) == []  # tóm tắt cũ: không suy


@pytest.mark.parametrize("loai, don_vi", [
    ("ca_thuan_tap", "người"), ("sccs", "người"), ("canh_tranh", "người"), ("diem_xu_huong", "người"),
    ("di_truyen", "người"), ("sinh_thai", "khu vực"), ("chuoi_thoi_gian", "điểm thời gian")])
def test_thiet_ke_quan_sat_dac_thu_ke_du_lieu_thieu_theo_don_vi(loai, don_vi):
    """STROBE 14b: không ai bị loại vẫn phải nói rõ; đơn vị theo hàng dữ liệu của phân tích."""
    khong = "\n".join(G7._dong_thieu_dac_thu(_tom_thieu(0, loai), {"du_lieu_thieu": "Ca đầy đủ"}))
    assert khong.startswith(f"Không {don_vi} nào thiếu dữ liệu ở các biến của phân tích chính")
    assert re.search(TC._GHI_DE[("STROBE 2007", "14b")]["yeu_to"][0].mau, khong, re.IGNORECASE)  # như bộ chấm K18
    co = "\n".join(G7._dong_thieu_dac_thu(_tom_thieu(37, loai), {"du_lieu_thieu": "Ca đầy đủ"}))
    assert co.startswith(f"Số {don_vi} không vào phân tích chính vì thiếu dữ liệu: 37") and f"(37 {don_vi})" in co


def test_ket_qua_mang_cau_du_lieu_thieu_va_ten_bang_mo_hinh():
    tt = {**_dac_thu(), **_tom_thieu(0), "table1": {}}
    kq = G7.dung_ket_qua_tu_g6({"hop_le": True, "tom_tat": tt, "nguon": "x", "van_ban": json.dumps(tt)}, sap=MI_SAP)
    assert kq["da_dung"] and any("Không người nào thiếu dữ liệu" in d for d in kq["s1"]), kq
    # 25/12/2026: sổ luồng kể người bị loại ở bước trước, nên câu «không ai thiếu» phải nói trong số ai
    assert any(f"trong số {tt['n_total']} người được phân tích" in G7.hien_so_g6(d) for d in kq["s1"]), kq["s1"]
    assert any("tỷ số chênh của từng yếu tố dự báo" in d for d in kq["s3"])


@pytest.mark.parametrize("tk, tom_tat, muc", [("prediction", "Predictors", "Yếu tố dự báo"),
                                              ("diagnostic", "Index test", "Xét nghiệm đánh giá"),
                                              ("cohort", "Exposure", "Phơi nhiễm"),
                                              ("case_control", "Exposure", "Phơi nhiễm"),
                                              ("rct", "Intervention", "Can thiệp")])
def test_nhan_phoi_nhiem_theo_thiet_ke(tk, tom_tat, muc):
    from tests.test_g7_khung_thiet_ke_20261123 import _sinh  # noqa: PLC0415 — chung bộ tham số bản thảo tối thiểu

    van = _sinh(tk)
    assert f"**{tom_tat}:**" in van and f"**§3 {muc}:**" in van
    assert "Mô tả can thiệp/phơi nhiễm" not in van and "Intervention/Exposure" not in van


@pytest.mark.parametrize("tk, bt, nhan", [
    ("cohort", "before_after", "Can thiệp"), ("cohort", "interrupted_time_series", "Can thiệp"),
    ("cohort", "competing_risks", "Phơi nhiễm"), ("non_randomized", "", "Can thiệp"),
    ("cross_sectional", "case_series", "Phơi nhiễm/Can thiệp"), ("sr_ma", "", "Phơi nhiễm/Can thiệp")])
def test_nhan_phoi_nhiem_theo_bien_the(tk, bt, nhan):
    """25/12/2026: mọi bài thử nghiệm và quan sát từng dùng chung một nhãn «Can thiệp/phơi nhiễm»; đánh giá một chương
    trình trên mã thuần tập là can thiệp, không phải phơi nhiễm."""
    assert G7.nhan_phoi_nhiem_g7(tk, bt)[1] == nhan


def test_ban_nop_bo_muc_co_che_khong_ap_dung():
    import ban_nop_g7 as BN  # noqa: PLC0415

    van = "**Giải thích cơ chế:**  \n{}  \n\n**Điểm mạnh:**  \nMột.\n"
    assert BN._CO_CHE_BO.sub("", van.format("Không áp dụng — mô hình dự báo")) == "**Điểm mạnh:**  \nMột.\n"
    giu = van.format("Cơ chế giả định là giảm tiền gánh")
    assert BN._CO_CHE_BO.sub("", giu) == giu
    assert BN.NHAN_TOM_TAT["Predictors"] == "Yếu tố dự báo"


def test_muc_thieu_bao_dung_yeu_to_con_thieu():
    import kiem_chuan_de_cuong_theo_muc as K  # noqa: PLC0415

    muc = K.MucKiem("PRISMA 2020", "23c", "Bàn luận", None, "Hạn chế của quy trình", ("ban_luan",),
                    (K.YeuTo("hạn chế", "hạn chế"), K.YeuTo("quy trình tổng quan", "quy trình tổng quan")),
                    cung_doan=True)
    van = "Tổng quan theo quy trình tổng quan chuẩn.\n\nHạn chế: ít thử nghiệm.\n"
    kq = K.cham_muc(muc, van, [], khoi_fn=lambda _p: [K.Phan("Bàn luận", 1, van)])
    assert kq.trang_thai == "thieu" and len(kq.thieu) == 1 and kq.thieu[0].startswith("quy trình tổng quan")


# ── người bị loại vì không biết kết cục ──────────────────────────────────────────────────────────────────────────────
def _so_luong(tmp_path, ly_do: str, n_loai: int = 218, dau: int = 1118) -> Path:
    (tmp_path / "SO_DO_LUONG_X.csv").write_text(
        f"buoc,n,loai,nhanh,ly_do\nNgười trong nguồn dữ liệu,{dau},chinh,,\nLoại trừ,{n_loai},loai,,{ly_do}\n"
        f"Đưa vào phân tích,{dau - n_loai},chinh,,\n", encoding="utf-8", newline="\n")
    return tmp_path


def test_nguoi_thieu_ket_cuc_phai_duoc_ban_o_han_che(tmp_path):
    d = _so_luong(tmp_path, "Không đủ tiêu chuẩn: 152; Thiếu kết cục: 66")
    cau = G7.han_che_thieu_ket_cuc_g7(d, "X", "Một cơ sở, chưa kiểm định ngoài")
    assert len(cau) == 1
    assert cau[0].startswith("66 trong 966 người") and "(6,8%)" in cau[0] and "vì thiếu kết cục" in cau[0]
    assert "152" not in cau[0]  # người không đủ tiêu chuẩn không phải người thiếu kết cục
    assert G7.han_che_thieu_ket_cuc_g7(d, "X", "66 người thiếu dữ liệu kết cục đã bị loại") == []


@pytest.mark.parametrize("tk, co", [("prediction", True), ("cohort", True), ("diagnostic", True),
                                    ("cross_sectional", True), ("sr_ma", False)])
def test_cau_thieu_ket_cuc_vao_ban_thao_theo_thiet_ke(tmp_path, tk, co):
    d = _so_luong(tmp_path, "Không đủ tiêu chuẩn: 152; Thiếu kết cục: 66")
    (d / "study_meta.json").write_text(json.dumps({"gate_params": {"G1": {"design": tk}}}), encoding="utf-8",
                                       newline="\n")
    han_che = "".join(G7.khoi_chuan_bao_cao_g7(d, "X", tk)["ban_luan_han_che"])
    assert ("66 trong 966 người" in han_che) is co


def test_nguoi_thieu_bien_khac_cua_mo_hinh_cung_duoc_ban_o_han_che(tmp_path):
    ly_do = "Thiếu dữ liệu kết cục chính: 6; Thiếu biến khác của phân tích chính: 10; Lý do khác: 0"
    d = _so_luong(tmp_path, ly_do, 16, 219)
    [cau] = G7.han_che_thieu_ket_cuc_g7(d, "X", "")
    assert cau.startswith("16 trong 219 người") and "và thiếu biến khác của phân tích chính" in cau


def test_khong_ai_thieu_ket_cuc_thi_khong_them_cau(tmp_path):
    assert G7.han_che_thieu_ket_cuc_g7(_so_luong(tmp_path, "Không đủ tiêu chuẩn: 218"), "X", "") == []
    assert G7.han_che_thieu_ket_cuc_g7(_so_luong(tmp_path, "Từ chối: 218; Thiếu dữ liệu kết cục chính: 0"), "X") == []
    assert G7.han_che_thieu_ket_cuc_g7(tmp_path / "khong-co", "X", "") == []


def test_thieu_ket_cuc_hai_nhanh_cong_ca_hai_mau_so(tmp_path):
    (tmp_path / "SO_DO_LUONG_X.csv").write_text(
        "buoc,n,loai,nhanh,ly_do\nVào nghiên cứu,110,chinh,Dùng,\nLoại,10,loai,Dùng,Mất theo dõi: 10\n"
        "Phân tích,100,chinh,Dùng,\nVào nghiên cứu,205,chinh,Không,\nLoại,5,loai,Không,Mất liên lạc: 5\n"
        "Phân tích,200,chinh,Không,\n", encoding="utf-8", newline="\n")
    cau = G7.han_che_thieu_ket_cuc_g7(tmp_path, "X", "")
    assert cau and cau[0].startswith("15 trong 315 người") and "mất theo dõi và mất liên lạc" in cau[0]


def test_o_da_che_thi_khong_neu_so(tmp_path, monkeypatch):
    so = {"nhanh": {"": [{"buoc": "Vào", "n": 60, "loai": "chinh"},
                         {"buoc": "Loại", "n": None, "loai": "loai", "ly_do": [{"ly_do": "Mất theo dõi", "n": None}]},
                         {"buoc": "Phân tích", "n": 57, "loai": "chinh"}]}}
    monkeypatch.setattr(G7, "doc_so_do_luong_g7", lambda *a, **k: so)
    cau = G7.han_che_thieu_ket_cuc_g7(tmp_path, "X", "")
    assert cau and cau[0].startswith("Một số người") and not any(c.isdigit() for c in cau[0])


# ── bản nộp: giá trị p, tên bảng và hình, tên biến máy ───────────────────────────────────────────────────────────────
@pytest.mark.parametrize("o, chu", [("0,0068", "0,007"), ("0,73", "0,730"), ("1,0", "1,000"), ("0,3685", "0,369"),
                                    ("< 0,0001", "< 0,001"), ("0,0003", "< 0,001"), ("0,0497", "0,0497"),
                                    ("0,05", "0,050"), ("—", "—"), ("< 0,001", "< 0,001")])
def test_gia_tri_p_ba_chu_so_le(o, chu):
    assert BN._p_ba_so(o) == chu


def test_chi_doi_cot_p_va_p_trong_cau():
    ra = BN._p_cua_ban_nop([
        "| Biến | OR | KTC 95% | p |", "|---|---|---|---|", "| Tuổi | 1,0391 | 1,0252–1,0533 | 0,0011 |", "",
        "p = 0,0236 (kiểm định χ²)", "p = 0,0002 (kiểm định χ²)", "tỷ lệ hiện mắc p = 0,50"])
    assert ra[2] == "| Tuổi | 1,0391 | 1,0252–1,0533 | 0,001 |"
    assert ra[4].startswith("p = 0,024 ") and ra[5].startswith("p < 0,001 ") and ra[6].endswith("p = 0,50")


def test_so_nguoi_theo_nhom_da_co_o_tieu_de_cot_thi_bo():
    dong = "Số người theo nhóm: nhóm ca: 193; nhóm chứng: 384"
    assert BN._bo_so_nguoi_lap([dong, "", "| Biến | Ca (N=193) | Chứng (N=384) | p |"]) == [
        "", "| Biến | Ca (N=193) | Chứng (N=384) | p |"]
    assert dong in BN._bo_so_nguoi_lap([dong, "", "| Biến | Ca | Chứng | p |"])


def test_ten_bang_va_hinh_bo_ly_do_dai():
    ten = "Định nghĩa thay thế: «A» thay «B» — hiệu ứng trên mỗi 1 SD — thang đo gốc (Shah 2009 [6])"
    bang = BN._danh_so_bang(["## KẾT QUẢ BỔ SUNG", "", f"**{ten}** (n = 53)", "", "| a |", "|---|", "| 1 |"])
    assert "*Bảng S1. Định nghĩa thay thế: «A» thay «B»*  " in bang and f"**{ten}** (n = 53)" in bang
    hinh = BN._ten_hinh_gon([f"**{ten}** (n = 53)", f"![Hình 1. {ten} — Đường cong ROC](h.png)",
                             "![Hình 2. Khác](k.png)"])
    assert hinh == [f"**{ten}** (n = 53)", "![Hình 1. Định nghĩa thay thế: «A» thay «B» — Đường cong ROC](h.png)",
                    "![Hình 2. Khác](k.png)"]


def test_ten_bien_may_cua_bai_du_bao():
    nhan = {"lvef": {"nhan": "Phân suất tống máu thất trái (%)"}, "ntprobnp": {"nhan": "NT-proBNP (pg/mL)"}}
    assert BN._doi_khoi_ten_may("Theo lvef (Phân suất tống máu).", nhan, {}) == "Theo phân suất tống máu."
    assert BN._doi_khoi_ten_may("thay thế yếu tố dự báo ntprobnp: bỏ biến", nhan, {}).startswith(
        "thay thế yếu tố dự báo NT-proBNP:")
    assert "yếu tố dự báo creatinin:" in BN._doi_khoi_ten_may("yếu tố dự báo creatinin: bỏ", nhan, {})
