"""Kịch bản trọn vòng CAN THIỆP CÓ NHÓM CHỨNG KHÔNG NGẪU NHIÊN (06/12/2026, M7 — biến thể quasi_experimental).

Vì sao có tệp này: `thuan_tap_ban_thuc_nghiem` (gia_lap_bien_the_kho, id_test `cohort_quasi`) là kịch bản trọn vòng đầu
tiên có NHÓM CHỨNG đồng thời mà phân nhóm không ngẫu nhiên (xen kẽ theo tuần lịch). Lượt chạy đầu (06/12) bắt được:

* G3: bảng độ nhạy nhân thẳng tỷ số với 0,8 — RR 1,25 × 0,8 = 1,00 là «không hiệu ứng» ⇒ 3/9 ô N/A không lý do
  (G3-AUTO-09) ⇒ G3 không PASS ⇒ G4-AUTO-12 chặn cả dây chuyền. Với tỷ số bảo vệ phép nhân còn ĐẢO nghĩa (OR 0,5 × 0,8
  = 0,4 là hiệu ứng lớn hơn trong cột «80 %»). Nay tỷ số biến thiên trên thang log (`run_g3_auto.bien_thien_hieu_ung`).
* G1-AUTO-07: kịch bản để trống kết cục phụ ⇒ «Kết cục phụ: [CẦN BỔ SUNG]». Nay có kết cục phụ thật (huyết áp tâm thu
  tháng 6, hồi quy tuyến tính hiệu chỉnh) và lời văn lấy hiệu trung bình hiệu chỉnh («md_hieu_chinh») từ phân tích vai
  «phu» khi phân tích chính nhị phân không có thước đo đó.
* Bộ sinh: nguy cơ kiểm soát trừ theo trung bình CỦA TỪNG NHÓM ⇒ độ lệch huyết áp nền giữa hai nhóm bị triệt tiêu khỏi
  kết cục (không phải nhiễu). Nay trừ theo mức nền chung ⇒ so sánh thô kéo hiệu về phía không so với RR hiệu chỉnh.

Lượt 2 (06/12) — K11/K17/K18 trên đề cương và bản thảo:

* K11: SAP §9 chép dòng «Complete case vs MI» nhưng G6 không có mục khớp ⇒ đặc tả G6 dựng mục chờ làm tay mang nguyên
  chữ «vs» lên Bảng 5.5. Kịch bản nay khai phân tích độ nhạy ca đầy đủ (`_CC_MI`) như mọi kịch bản thuần tập khác.
* STROBE 4 (đề cương + bản thảo): tên thiết kế «can thiệp có nhóm chứng không ngẫu nhiên / bán thực nghiệm» không khớp
  mẫu (chỉ nhận cắt ngang/thuần tập/bệnh–chứng) ⇒ báo thiếu dù đã nêu đúng tên.
* RECORD 6.2: biến đái tháo đường lấy từ mã ICD-10 E11 nhưng đề cương không có câu kiểm định mã. Kịch bản khai biện
  pháp đối chiếu mã với đơn thuốc và HbA1c (lời PI — máy không dựng).
* G7 gọi nghiên cứu là «đoàn hệ (Cohort)» — mã chuỗi chỉ là khuôn phân tích. Nay tên lấy từ sổ biến thể
  (`run_g7_auto.ten_thiet_ke_g7`).
* STROBE 12d/14c (bản thảo): biến thể chưa có câu xử lý mất theo dõi và thời gian theo dõi ⇒ `ban_thao_g7` của biến thể.
* STROBE 19: «kéo ước lượng về phía không» (toward the null) là chiều tác động — mẫu cũ không nhận.
* TREND 2004: bật đo thật cho biến thể này (`TC.DA_KIEM_CHUNG_THEO_BIEN_THE`) lộ TREND 4/8/9 thiếu — đề cương nộp in
  khuôn «Nhóm phơi nhiễm / không phơi nhiễm». Nay mục «Can thiệp và nhóm chứng» riêng
  (`sinh_de_cuong_nop_hoi_dong.khoi_can_thiep_co_nhom_chung`).

Lượt 3 (06/12) — G0 và K17/K18 còn sót:

* G10-AUTO-03: khối «Non-Randomized Controlled Trials as Topic[MeSH] OR quasi-experimental OR non-randomized OR
  nonrandomized OR controlled before-after» chỉ có 1/5 thuật ngữ trong sổ thiết kế ⇒ bị tính là KHÁI NIỆM ⇒ 0 bài trực
  tiếp ⇒ G0 soạn lại sau G2 ⇒ gói phát hành không khoá được (cùng họ lỗi với trước–sau ts3). Sổ
  `gia_lap_van_ban_tac_tu.TU_THIET_KE` nay có thuật ngữ bán thực nghiệm.
* STROBE 7 (đề cương nộp): mục «Can thiệp và nhóm chứng» thay mục «Phơi nhiễm…» ⇒ mục Biến số không còn nơi nào định
  nghĩa biến so sánh chính. Nay có dòng «Biến độc lập (nhóm can thiệp so với nhóm chứng)» lấy từ ma trận mục tiêu–biến.
* STROBE 8: câu đo lường như nhau gọi hai nhóm là «nhóm phơi nhiễm / không phơi nhiễm» ⇒ nay «nhóm can thiệp và nhóm
  chứng».
* TREND 2004 mục 20, 22 (bản thảo): ba ô diễn giải cuối Bàn luận là lời tác giả — kịch bản cung cấp qua `tra_loi_G7`
  (diễn giải xét giả thuyết, triển khai/mức trung thành, chứng cứ và logic chương trình).
"""

from __future__ import annotations

import json
import math
import random
import re
import statistics
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import bien_the_thiet_ke as BTTK  # noqa: E402
import gia_lap_bien_the_kho as BTK  # noqa: E402
import gia_lap_tron_vong as TV  # noqa: E402
import gia_lap_van_ban_tac_tu as VB  # noqa: E402
import kiem_chuan_de_cuong_theo_muc as K  # noqa: E402
import kiem_gia_lap_16 as K16  # noqa: E402
import run_g3_auto as G3  # noqa: E402
import run_g7_auto as G7  # noqa: E402
import sinh_de_cuong_nop_hoi_dong as SDC  # noqa: E402
import tieu_chi_ban_thao as TB  # noqa: E402
import tieu_chi_chuan_de_cuong as TC  # noqa: E402

KB = BTK.kich_ban_kho()["thuan_tap_ban_thuc_nghiem"]
BT = KB["bien_the"]["ban_thuc_nghiem"]
G1 = KB["pi"]["G1"]
P = BTK.BAN_THUC_NGHIEM


def _sinh(n: int = 600, hat: int = 20261206, bt: dict = BT) -> list:
    rows = [{"record_id": f"R{i + 1:04d}"} for i in range(n)]
    TV._sinh_ban_thuc_nghiem(rows, bt, random.Random(hat))
    return rows


# ── G3: tỷ số biến thiên trên thang log
@pytest.mark.parametrize("ev,et,m,mong", [
    (1.25, "RR", 0.8, 1.25 ** 0.8), (1.25, "RR", 1.2, 1.25 ** 1.2),
    (0.5, "OR", 0.8, 0.5 ** 0.8), (0.7, "HR", 1.2, 0.7 ** 1.2),
    (0.80, "AUC", 0.8, 0.74), (12.0, "MD", 0.8, 9.6), (1.0, "RR", 0.8, 1.0),
])
def test_bien_thien_hieu_ung(ev, et, m, mong):
    assert G3.bien_thien_hieu_ung(ev, et, m) == pytest.approx(mong)


@pytest.mark.parametrize("ev,et", [(1.25, "RR"), (0.5, "OR"), (0.7, "HR"), (1.5, "OR")])
def test_bang_do_nhay_ty_so_khong_na_va_hieu_ung_nho_can_n_lon(ev, et):
    """Hiệu ứng «80 %» luôn nhỏ hơn cơ sở (cả tỷ số > 1 lẫn bảo vệ < 1) ⇒ mỗi hàng N giảm dần từ trái sang phải; không
    còn ô N/A do tỷ số bị nhân về 1."""
    rows, mults = G3.sensitivity_table("cohort", 0, ev, et, 0.05, 0.30, 0.48, None)
    assert mults == [0.80, 1.00, 1.20]
    for _pwr, row in rows:
        assert "N/A" not in row
        assert row[0] > row[1] > row[2], row


def test_ty_so_tren_thang_log_khong_doi_o_co_so():
    """Ô (power đang dùng, × 1,0) vẫn bằng N chính (G3-06): m = 1 không đổi hiệu ứng."""
    assert G3.bien_thien_hieu_ung(1.25, "RR", 1.0) == 1.25
    rows, _ = G3.sensitivity_table("cohort", 0, 1.25, "RR", 0.05, 0.30, 0.48, None, power=0.80)
    kq = G3.tinh_n_loi("cohort", "RR", 1.25, 0.05, 0.80, p0=0.48, p_event=0.30)
    assert dict(rows)[0.8][1] == kq["n_total"]


# ── đăng ký kịch bản
def test_kich_ban_dang_ky_tren_ci_va_bo_kiem():
    assert KB["id_test"] == "cohort_quasi" and KB["thiet_ke"] == "cohort"
    assert K16.KICH_BAN["cohort_quasi"] == "thuan_tap_ban_thuc_nghiem"
    wf = (ROOT / ".github/workflows/gia-lap-16.yml").read_text(encoding="utf-8")
    assert 'node: "test_gia_lap_bien_the_kho[cohort_quasi]"' in wf and "kb: cohort_quasi" in wf


def test_bien_the_thiet_ke_la_ban_thuc_nghiem_co_nhom_chung():
    bt = G1["bien_the_thiet_ke"]
    assert bt["ma"] == "quasi_experimental"
    assert BTTK.kiem({"gate_params": {"G1": {"bien_the_thiet_ke": bt}}}, "cohort") == []
    assert "ĐỒNG THỜI" in bt["nhom_chung"] and "KHÔNG ngẫu nhiên" in bt["phan_nhom"]


def test_ket_cuc_phu_khai_o_g0_g1_ma_tran_va_g6():
    assert G1["secondary_outcomes"] and G1["secondary_outcomes"][0] in KB["pi"]["G0"]["outcomes"]
    phu = [r for r in KB["bien_so"]["ma_tran"] if r[2] == "ket_cuc_phu"]
    assert [(r[3], r[4]) for r in phu] == [(BT["ha_sau"], "lien_tuc")]
    g6 = {x["id"]: x for x in KB["ho_so_tron_vong"]["g6"]}
    assert g6["MT2_ha_tt"]["vai"] == "phu" and g6["MT2_ha_tt"]["tham_so"]["outcome"] == BT["ha_sau"]
    assert G1["secondary_outcomes"][0].startswith(g6["MT2_ha_tt"]["sap_neo"])
    dong = [d for d in KB["ho_so_tron_vong"]["dien_giai"]["bang"] if d["lay"] == "md_hieu_chinh"]
    assert [d["gate"] for d in dong] == ["G6_MT2_ha_tt"]


# ── bộ sinh
def test_moi_dong_tu_nhat_quan_va_dung_so_mat_dau():
    rows = _sinh()
    lo, hi = BT["khoang"]
    mat = [r for r in rows if r[BT["theo_doi"]] == 0]
    assert len(mat) == round(len(rows) * BT["bo_cuoc"])
    assert all(r[BT["ha_sau"]] is None and r[BT["ks_sau"]] is None for r in mat)
    for r in rows:
        tuan = r[BT["tuan"]]
        assert 1 <= tuan <= BT["so_tuan"] and r[BT["nhom"]] == tuan % 2
        assert max(lo, BT["nguong"]) <= r[BT["ha_vao"]] <= hi
        ngay = r[BT["ngay"]]
        ngay0 = 7 * (tuan - 1)
        from datetime import date  # noqa: PLC0415
        assert ngay0 <= (date.fromisoformat(ngay) - date(2027, 4, 5)).days <= ngay0 + 4
        if r[BT["theo_doi"]] == 1:
            assert r[BT["ks_sau"]] == int(r[BT["ha_sau"]] < BT["nguong"])


def test_cung_hat_cung_du_lieu():
    assert _sinh(hat=7) == _sinh(hat=7) and _sinh(hat=7) != _sinh(hat=8)


def _rr_poisson(rows: list, hieu_chinh: bool) -> float:
    sm = pytest.importorskip("statsmodels.api")
    np = pytest.importorskip("numpy")
    du = [r for r in rows if r[BT["theo_doi"]] == 1]
    y = np.array([float(r[BT["ks_sau"]]) for r in du])
    cot = [[1.0, float(r[BT["nhom"]])] + ([float(r[BT["ha_vao"]])] if hieu_chinh else []) for r in du]
    fit = sm.GLM(y, np.array(cot), family=sm.families.Poisson()).fit(cov_type="HC0")
    return math.exp(fit.params[1])


def test_huyet_ap_nen_la_nhieu_that():
    """Nhóm chương trình có huyết áp nền cao hơn VÀ huyết áp nền tiên lượng kết cục theo mốc chung ⇒ RR thô thấp hơn
    rõ RR hiệu chỉnh (trừ theo trung bình từng nhóm thì hai RR gần như bằng nhau)."""
    rows = _sinh(n=40000, hat=1)
    nen = {g: statistics.fmean(r[BT["ha_vao"]] for r in rows if r[BT["nhom"]] == g) for g in (0, 1)}
    assert 1.5 < nen[1] - nen[0] < BT["lech_nen"] + 0.5
    tho, hc = _rr_poisson(rows, False), _rr_poisson(rows, True)
    assert hc - tho > 0.03, (tho, hc)
    assert abs(hc - P["rr"]) < 0.06, hc


def test_ap_bien_the_goi_bo_sinh_ban_thuc_nghiem(monkeypatch):
    goi = []
    monkeypatch.setattr(TV, "_sinh_ban_thuc_nghiem", lambda rows, bt, rng: goi.append(bt))
    TV._ap_bien_the([{"record_id": "R1"}], KB["bien_the"], BT["ks_sau"], BT["nhom"], {}, random.Random(1))
    assert goi == [BT]


# ── lời văn: hiệu trung bình hiệu chỉnh lấy từ phân tích phụ
def _tom(out: Path, gate: str, khoi: dict) -> None:
    (out / f"{gate}_analysis_summary.json").write_text(json.dumps(
        {"n_total": 540, "dac_ta_phan_tich": {"group": BT["nhom"]}, **khoi}), encoding="utf-8", newline="\n")


def test_gia_tri_ket_qua_lay_md_hieu_chinh_tu_phan_tich_phu(tmp_path):
    _tom(tmp_path, "G6", {"multivariate": {"model": "logistic", "results": [
        {"variable": BT["nhom"], "OR_adj": 1.6, "CI_95": [1.1, 2.3], "p": 0.01}]}})
    _tom(tmp_path, "G6_MT2_ha_tt", {"multivariate": {"model": "linear", "results": [
        {"variable": BT["nhom"], "beta": -3.42, "CI_95": [-5.1, -1.7], "p": 0.0001}]}})
    tv = object.__new__(TV.TronVong)
    tv.out, tv.kb, tv.study = tmp_path, KB, "GIA-LAP"
    gt = tv._gia_tri_ket_qua()
    assert (gt["md_hieu_chinh"], gt["md_hieu_chinh_duoi"], gt["md_hieu_chinh_tren"]) == ("-3,42", "-5,10", "-1,70")
    assert gt["md_hieu_chinh_p"] == "< 0,001"
    for k in ("muc_2", "muc_3", "muc_4", "muc_5"):
        str(KB["ho_so_tron_vong"]["dien_giai"][k]).format(**gt)


def test_md_hieu_chinh_khong_lay_tu_mo_hinh_khong_tuyen_tinh(tmp_path):
    _tom(tmp_path, "G6", {})
    _tom(tmp_path, "G6_MT2_ha_tt", {"multivariate": {"model": "logistic", "results": [
        {"variable": BT["nhom"], "beta": -3.42, "CI_95": [-5.1, -1.7], "p": 0.0001}]}})
    tv = object.__new__(TV.TronVong)
    tv.out, tv.kb, tv.study = tmp_path, KB, "GIA-LAP"
    assert "md_hieu_chinh" not in tv._gia_tri_ket_qua()


# ── lượt 2: K11 «vs» và RECORD 6.2 — lời khai của kịch bản
def test_g6_co_phan_tich_do_nhay_ca_day_du_khop_dong_sap():
    """SAP §9 chép «Complete case vs MI»; G6 phải có mục khớp neo đó, không để đặc tả G6 dựng mục chờ làm tay."""
    g6 = KB["ho_so_tron_vong"]["g6"]
    cc = [x for x in g6 if x.get("sap_neo") == "Complete case vs MI"]
    assert len(cc) == 1 and cc[0]["vai"] == "do_nhay" and cc[0]["sap_muc"] == "§9"


def test_kiem_dinh_ma_icd10_e11_la_loi_khai_cua_pi():
    dong = [b for b in G1["bias_controls"] if "E11" in b["sai_lech"]]
    assert len(dong) == 1
    y = {x.ten: x.mau for x in K._RECORD_TIEU_CHI["6.2"][3]}["kiểm định mã/thuật toán"]
    assert re.search(y, dong[0]["bien_phap"], re.I)


# ── lượt 2: tên thiết kế (STROBE 4) và chiều sai lệch (STROBE 19)
@pytest.mark.parametrize("cau", ["Nghiên cứu can thiệp có nhóm chứng không ngẫu nhiên, tiến cứu.",
                                 "Thiết kế bán thực nghiệm có nhóm chứng đồng thời.",
                                 "A quasi-experimental design."])
def test_ten_thiet_ke_ban_thuc_nghiem_khop_strobe_4(cau):
    y = {x.ten: x.mau for x in K._STROBE_TIEU_CHI[("4", "chung")][3]}["tên thiết kế"]
    assert re.search(y, cau, re.I)
    assert re.search(TB.THIET_KE_QS, cau, re.I)


def test_ten_thiet_ke_strobe_4_khong_nhan_khong_ngau_nhien_tron():
    """«không ngẫu nhiên» một mình (vd «chọn mẫu không ngẫu nhiên») không phải tên thiết kế."""
    y = {x.ten: x.mau for x in K._STROBE_TIEU_CHI[("4", "chung")][3]}["tên thiết kế"]
    assert not re.search(y, "Chọn mẫu thuận tiện không ngẫu nhiên tại phòng khám.", re.I)
    assert not re.search(TB.THIET_KE_QS, "Chọn mẫu thuận tiện không ngẫu nhiên tại phòng khám.", re.I)


def test_strobe_19_nhan_sai_lech_ve_phia_khong():
    y = {x.ten: x.mau for x in K._STROBE_TIEU_CHI[("19", "chung")][3]}["chiều tác động của sai lệch"]
    assert re.search(y, "Phân loại sai không khác biệt kéo ước lượng về phía không.", re.I)
    assert re.search(y, "lệch về phía giá trị không", re.I)
    assert not re.search(y, "Kết quả không có ý nghĩa thống kê.", re.I)


# ── lượt 2: bản thảo G7
def test_ten_thiet_ke_g7_lay_tu_so_bien_the():
    assert G7.ten_thiet_ke_g7("Cohort", "quasi_experimental") == (
        "Nghiên cứu can thiệp có nhóm chứng không ngẫu nhiên (quasi-experimental)")
    assert G7.ten_thiet_ke_g7("Cohort", "") == "Cohort"
    assert G7.ten_thiet_ke_g7("Cohort", None) == "Cohort"
    assert G7.ten_thiet_ke_g7("Cohort", "khong_co_trong_so") == "Cohort"


def _meta_bt(ma: str) -> dict:
    return {"gate_params": {"G1": {"design": "cohort", "bien_the_thiet_ke": {"ma": ma}}}}


def test_ban_thao_g7_mat_va_thoi_gian_theo_doi_cua_ban_thuc_nghiem():
    m = _meta_bt("quasi_experimental")
    mat, tg = BTTK.ban_thao_g7(m, "mat_theo_doi"), BTTK.ban_thao_g7(m, "thoi_gian_theo_doi")
    assert "dữ liệu thiếu" in mat and "nhóm can thiệp và nhóm chứng" in mat  # STROBE 12d
    assert "cố định" in tg and "như nhau" in tg  # STROBE 14c — không có người-năm, không số tự viết
    assert not re.search(r"\d", tg)
    ts = BTTK.ban_thao_g7(_meta_bt("before_after"), "thoi_gian_theo_doi")  # 25/12/2026: một nhóm đo hai lần cũng có mốc
    assert "cố định" in ts and "lúc vào chương trình" in ts and "nhóm chứng" not in ts and not re.search(r"\d", ts)
    assert BTTK.ban_thao_g7(_meta_bt("competing_risks"), "thoi_gian_theo_doi") is None  # có người-năm ⇒ khuôn chung


def test_khoi_chuan_bao_cao_g7_in_thoi_gian_theo_doi_kem_lich_g1(tmp_path, monkeypatch):
    m = _meta_bt("quasi_experimental")
    m["gate_params"]["G1"]["follow_up_schedule"] = "Tháng 0 và tháng 6."
    monkeypatch.setattr(G7, "_doc_meta_g7", lambda out_dir: m)
    ra = G7.khoi_chuan_bao_cao_g7(tmp_path, "ZZ", "cohort")
    dong = [d for d in ra["ket_qua"] if d.startswith("*Thời gian theo dõi:*")]
    assert len(dong) == 1 and "lịch đánh giá theo đề cương: tháng 0 và tháng 6" in dong[0]


# ── lượt 2: đề cương nộp — mục «Can thiệp và nhóm chứng» (TREND 4/8/9)
def _n(meta: dict, g1: dict) -> SimpleNamespace:
    return SimpleNamespace(meta=meta, thiet_ke="cohort", g1=dict(g1), g3={}, g3cp={},
                           td=SDC.TrichDan({}, []), s=lambda *a: "", ma_tran=[])


def test_khoi_can_thiep_co_nhom_chung_dung_ten_nhom_va_loi_khai_g1():
    m = {"gate_params": {"G1": {"design": "cohort", "bien_the_thiet_ke": dict(G1["bien_the_thiet_ke"])}}}
    van = "\n".join(SDC.khoi_can_thiep_co_nhom_chung(_n(m, {
        "intervention_or_exposure": "Chương trình chuẩn hoá", "comparator": "Chăm sóc thường quy",
        "blinding": "Không làm mù người bệnh"})))
    assert "Nhóm phơi nhiễm" not in van and "Nhóm không phơi nhiễm" not in van
    assert "- Nhóm can thiệp: Chương trình chuẩn hoá" in van and "- Nhóm chứng: Chăm sóc thường quy" in van
    # TREND 8 — lời PI ở G1 (đề cương nộp hạ chữ in hoa nhấn mạnh: «KHÔNG» ⇒ «không»)
    assert "- Đơn vị và cách phân bổ: Phân nhóm không ngẫu nhiên theo tuần lịch đến khám" in van
    assert "- Biện pháp giảm sai lệch do không phân bổ ngẫu nhiên:" in van
    assert "- Làm mù: Không làm mù người bệnh" in van  # TREND 9
    assert f"- Người thực hiện can thiệp: {SDC.CHAM}" in van  # TREND 4 chưa khai ⇒ ô chấm, máy không dựng


def test_khoi_can_thiep_co_nhom_chung_chua_khai_phan_nhom_la_o_cham():
    m = {"gate_params": {"G1": {"design": "cohort", "bien_the_thiet_ke": {"ma": "quasi_experimental"}}}}
    van = "\n".join(SDC.khoi_can_thiep_co_nhom_chung(_n(m, {})))
    assert f"- Nhóm can thiệp: {SDC.CHAM}" in van and f"- Đơn vị và cách phân bổ: {SDC.CHAM}" in van


@pytest.mark.parametrize("ma,muc,nhom", [
    ("quasi_experimental", "Can thiệp và nhóm chứng", "- Nhóm can thiệp: Chương trình X."),
    ("before_after", "Can thiệp và điều kiện so sánh", "- Can thiệp: Chương trình X."),
    ("", "Phơi nhiễm và nhóm so sánh", "- Nhóm phơi nhiễm: Chương trình X."),
])
def test_chuong_phuong_phap_re_nhanh_theo_bien_the(tmp_path, ma, muc, nhom):
    """Chương 4 của đề cương nộp chọn mục can thiệp theo biến thể (đề tài thật dựng từ study_meta tối thiểu)."""
    g1 = {"design": "cohort", "intervention_or_exposure": "Chương trình X", "comparator": "Chăm sóc thường quy"}
    if ma:
        g1["bien_the_thiet_ke"] = {"ma": ma}
    (tmp_path / "study_meta.json").write_text(json.dumps({"gate_params": {"G1": g1}}, ensure_ascii=False),
                                              encoding="utf-8", newline="\n")
    van = "\n".join(SDC.chuong_phuong_phap(SDC.Nguon(tmp_path, "ZZ")))
    assert re.search(rf"^## 4\.\d+\. {muc}$", van, re.M) and nhom in van
    if ma == "quasi_experimental":
        assert "Nhóm phơi nhiễm" not in van and "- Nhóm chứng: Chăm sóc thường quy." in van


# ── lượt 2: TREND đo thật cho biến thể này
def test_trend_da_kiem_chung_cho_ban_thuc_nghiem_nhung_chua_cho_ma_khong_bien_the():
    # 08/12/2026 (việc 3): thử nghiệm một nhánh đã kiểm chứng trên đề cương trọn vòng `cohort_mot_nhanh`
    assert TC.DA_KIEM_CHUNG_THEO_BIEN_THE["TREND 2004"] == ("before_after", "quasi_experimental", "single_arm")
    md = "# ĐỀ CƯƠNG\n\n# 1. ĐẶT VẤN ĐỀ\n\nNội dung.\n"
    kq = K.doi_chieu(md, "cohort", bien_the="quasi_experimental")
    assert "TREND 2004" not in dict(kq["chua_do"])
    assert any(r.trang_thai == "thieu" for r in kq["ket_qua"] if r.chuan == "TREND 2004")
    assert "TREND 2004" not in dict(K.doi_chieu(md, "cohort", bien_the="single_arm")["chua_do"])
    assert "TREND 2004" in dict(K.doi_chieu(md, "non_randomized")["chua_do"])


# ── lượt 3: G0 — khối thiết kế bán thực nghiệm không phải khái niệm (G10-AUTO-03)
_Q_QE = ('("Quality Improvement"[MeSH] OR "quality improvement"[tiab]) AND (hypertension[MeSH] OR hypertension[tiab]) '
         'AND ("Non-Randomized Controlled Trials as Topic"[MeSH] OR "quasi-experimental"[tiab] OR '
         '"non-randomized"[tiab] OR "nonrandomized"[tiab] OR "controlled before-after"[tiab])')


def test_g0_khoi_thiet_ke_ban_thuc_nghiem_khong_tinh_la_khai_niem():
    """Khối thiết kế (4/5 thuật ngữ trong sổ) bị bỏ; hai khối khái niệm còn nguyên ⇒ bài trực tiếp được đếm đúng."""
    assert VB.khoi_khai_niem(_Q_QE) == [["quality improvement"], ["hypertension"]]


def test_g0_truy_van_nen_cua_kich_ban_con_ba_khoi_khai_niem():
    """Truy vấn gốc thật của nền G0 (fixture) — ba khối khái niệm, không khối nào mang thuật ngữ thiết kế."""
    p = ROOT / "tests" / "fixtures" / "gia_lap_nen_g0" / "thuan_tap_ban_thuc_nghiem" / "G0_checkpoint.json"
    kn = VB.khoi_khai_niem(json.loads(p.read_text(encoding="utf-8"))["base_query"])
    assert len(kn) == 3, kn
    assert not any(t in VB.TU_THIET_KE for khoi in kn for t in khoi), kn


# ── lượt 3: đề cương nộp — STROBE 7 (biến độc lập) và STROBE 8 (tên nhóm)
def _ghi_ma_tran(thu_muc: Path, dong: list) -> None:
    import csv  # noqa: PLC0415

    with (thu_muc / "_ma-tran-muc-tieu-bien.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["muc_tieu", "khai_niem", "vai_tro", "bien"])
        w.writerows(dong)


@pytest.mark.parametrize("ma,co_dong", [("quasi_experimental", True), ("", False)])
def test_bien_doc_lap_strobe_7_chi_cho_ban_thuc_nghiem(tmp_path, ma, co_dong):
    """Bán thực nghiệm: biến vai trò phơi nhiễm của ma trận là biến nhóm can thiệp/nhóm chứng ⇒ dòng «Biến độc lập»
    ở mục Biến số (một lần dù ma trận lặp khái niệm). Thuần tập thường đã định nghĩa ở mục «Phơi nhiễm…» ⇒ không
    thêm."""
    g1 = {"design": "cohort", "intervention_or_exposure": "Chương trình X", "comparator": "Chăm sóc thường quy"}
    if ma:
        g1["bien_the_thiet_ke"] = {"ma": ma}
    (tmp_path / "study_meta.json").write_text(json.dumps({"gate_params": {"G1": g1}}, ensure_ascii=False),
                                              encoding="utf-8", newline="\n")
    _ghi_ma_tran(tmp_path, [["MT1", "Chương trình X", "phoi_nhiem", "nhom"],
                            ["MT2", "Chương trình X", "phoi_nhiem", "nhom"],
                            ["MT1", "Kiểm soát huyết áp", "ket_cuc_chinh", "kiem_soat"]])
    van = "\n".join(SDC.chuong_phuong_phap(SDC.Nguon(tmp_path, "ZZ")))
    dong = [d for d in van.splitlines() if d.startswith("- Biến độc lập (nhóm can thiệp so với nhóm chứng):")]
    assert dong == (["- Biến độc lập (nhóm can thiệp so với nhóm chứng): Chương trình X."] if co_dong else [])
    if co_dong:  # STROBE 8 — cùng tên nhóm với mục «Can thiệp và nhóm chứng»
        assert "nhóm can thiệp và nhóm chứng được thu thập bằng cùng một phiếu" in van
        assert "nhóm phơi nhiễm và nhóm không phơi nhiễm" not in van


# ── lượt 3: bản thảo — ba ô diễn giải TREND 20, 22 là lời tác giả của kịch bản
def _tl_qe() -> dict:
    return dict(BTK.kich_ban_kho()["thuan_tap_ban_thuc_nghiem"]["ho_so_tron_vong"]["tra_loi_G7"])


def test_kich_ban_khai_ba_o_dien_giai_trend():
    tl = _tl_qe()
    for k in (r"dien giai xet ky vong dinh truoc", r"thanh cong, rao can va muc trung thanh",
              r"boi canh chung cu va ly thuyet hien hanh"):
        assert k in tl and "[CẦN" not in tl[k], k
    assert "giả thuyết không" in tl[r"dien giai xet ky vong dinh truoc"]
    assert "[1]" in tl[r"boi canh chung cu va ly thuyet hien hanh"]  # chứng cứ dẫn bằng tài liệu đã có của bản thảo


def test_k18_trend_20_22_dat_voi_loi_tac_gia_cua_kich_ban():
    """Ghép ba ô của kịch bản vào khung Bàn luận tối thiểu ⇒ TREND 20 và 22 ĐẠT (không còn «thiếu»/«chưa đo»)."""
    tl = _tl_qe()
    gt = tl[r"dien giai xet ky vong dinh truoc"].format(rr="1,32", rr_duoi="1,10", rr_tren="1,58")
    md = ("# Chương trình chuẩn hoá: nghiên cứu can thiệp có nhóm chứng không ngẫu nhiên\n\n## III. KẾT QUẢ\n\n"
          "RR hiệu chỉnh 1,32 (KTC 95% 1,10–1,58).\n\n## IV. BÀN LUẬN\n\n**§1 Tóm tắt phát hiện chính:**  \n"
          f"{gt}.\n\n**§2 Đối chiếu với y văn:**  \nThay đổi tương tự các chương trình khác [1].\n\n"
          "**§3 Giải thích cơ chế:**  \nCơ chế giả định là phác đồ theo bậc rút ngắn thời gian tăng liều.\n\n"
          "**§6 Ý nghĩa:**  \nHàm ý cho thực hành: duy trì chương trình.\n\n"
          f"*Thành công, rào cản và mức trung thành khi triển khai:* {tl[r'thanh cong, rao can va muc trung thanh']}"
          "  \n*Kết quả trong bối cảnh chứng cứ và lý thuyết hiện hành:* "
          f"{tl[r'boi canh chung cu va ly thuyet hien hanh']}  \n")
    kq = TB.doi_chieu_ban_thao(md, "cohort", co_so_lieu=True, bien_the="quasi_experimental")
    tt = {r.ma: r.trang_thai for r in kq["ket_qua"] if r.chuan == "TREND 2004" and r.ma in ("20", "22")}
    assert tt == {"20": "dat", "22": "dat"}, tt
