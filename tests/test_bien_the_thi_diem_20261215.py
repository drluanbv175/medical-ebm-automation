"""Biến thể THỬ NGHIỆM NGẪU NHIÊN THÍ ĐIỂM/KHẢ THI — pilot_feasibility (15/12/2026).

Bác sĩ giao «Hãy hoàn chỉnh mọi vấn đề của mọi loại nghiên cứu y khoa»: sổ phạm vi
(`config/pham_vi_loai_nghien_cuu.json`) ghi thí điểm/khả thi là loại chưa phủ — CONSORT Pilot 2016 (Eldridge 2016,
PMID 27777223) nằm ở tập «chưa có nguồn», G3 không có bộ tính theo độ chính xác cho RCT, SAP §4 chỉ có khuôn kiểm
định hai nhóm. Mỗi test khoá một hành vi:

  · bộ tính cỡ mẫu thí điểm (Cocks & Torgerson 2013, PMID 23195919; sàn Teare 2014, PMID 24993581): N theo nửa độ
    rộng KTC Wilson, chẵn cho 1:1, sàn 70 khi ước lượng độ lệch chuẩn;
  · K17 CONSORT Pilot 2016 đạt trên văn bản mẫu; bỏ một yếu tố ⇒ mục thiếu; RCT thường không bị kéo chuẩn thí điểm;
  · G3 nhận RCT khung «descriptive_precision» (tỷ lệ ước lượng + sai số), không mượn hiệu ứng y văn; cổng G3-AUTO-03
    chỉ cho PREVALENCE trên RCT khi khung là độ chính xác;
  · SAP §4 của biến thể khoá đúng MỘT họ «proportion» (không kéo hiệu nguy cơ/logistic/ROC);
  · bộ sinh dữ liệu giả lập: đúng số người mất, tuân thủ chỉ ở nhóm can thiệp, logic nhánh trống đúng chỗ.

Văn bản mẫu `tests/fixtures/k17_bien_the/de_cuong_thi_diem.md` do hệ viết để kiểm chứng tiêu chí (số liệu ví dụ, không
có thông tin người bệnh). Bảng CONSORT Pilot chỉ lưu mã mục + tên phần tiếng Anh + tiêu chí hệ viết (không chép nguyên
văn bảng gốc)."""
from __future__ import annotations

import random
import sys
from pathlib import Path

import pytest

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE / "tools"))

import bien_the_thiet_ke as BT  # noqa: E402
import co_mau_bien_the as CMB  # noqa: E402
import g3_quality_gate as G3Q  # noqa: E402
import gia_lap_tron_vong as GL  # noqa: E402
import hop_dong_sap as HD  # noqa: E402
import kiem_chuan_de_cuong_theo_muc as K  # noqa: E402
import run_g3_auto as G3  # noqa: E402

MAU = (BASE / "tests" / "fixtures" / "k17_bien_the" / "de_cuong_thi_diem.md").read_text(encoding="utf-8")
CHUAN = "CONSORT Pilot 2016"


# ═══════════════════════════════════ bộ tính cỡ mẫu thí điểm
def test_co_mau_thi_diem_theo_nua_do_rong_wilson():
    kq = CMB.co_mau_thi_diem(0.8, 0.1)
    assert (kq["n"], kq["n_moi_nhom"], kq["san_teare"]) == (60, 30, False)
    assert kq["nua_do_rong"] <= 0.1
    lo, hi = kq["khoang"]
    assert (round(lo, 3), round(hi, 3)) == (0.682, 0.882)


def test_co_mau_thi_diem_chan_cho_hai_nhom_va_san_teare():
    for p, d in ((0.8, 0.1), (0.7, 0.12), (0.9, 0.08), (0.5, 0.15)):
        assert CMB.co_mau_thi_diem(p, d)["n"] % 2 == 0
    sd = CMB.co_mau_thi_diem(0.8, 0.1, uoc_luong_sd=True)
    assert (sd["n"], sd["san_teare"]) == (CMB.SAN_TEARE_SD, True)


def test_bien_the_thi_diem_co_bo_tinh_va_nguon():
    bt = BT.BIEN_THE["pilot_feasibility"]
    assert bt["ma_chuoi"] == ("rct",) and bt["co_mau"] == "rieng"
    assert [c[2] for c in bt["chuan_bao_cao"]] == ["27777223"]
    assert {x[2] for x in bt["nguon_co_mau"]} >= {"23195919", "24993581"}
    assert "pilot_feasibility" in CMB.BIEN_THE_CO_BO_TINH


# ═══════════════════════════════════ K17 CONSORT Pilot 2016
def _muc(md: str) -> dict:
    return {r.ma: r for r in K.doi_chieu(md, "rct", bien_the="pilot_feasibility")["ket_qua"] if r.chuan == CHUAN}


def _sua(md: str, *cap) -> str:
    for cu, moi in cap:
        assert cu in md, cu  # câu bị đột biến phải có thật trong văn bản mẫu
        md = md.replace(cu, moi)
    return md


def test_consort_pilot_dat_tren_de_cuong_mau():
    kq = _muc(MAU)
    assert len(kq) == 26
    chua = {ma: r.thieu for ma, r in kq.items() if r.muc_do != "bao_cao" and r.trang_thai != "dat"}
    assert not chua, chua
    assert not [x for x in K.loi_k17(MAU, "rct", "pilot_feasibility") if CHUAN in x]


@pytest.mark.parametrize("ma, cap", [
    ("1a", [("THỬ NGHIỆM NGẪU NHIÊN THÍ ĐIỂM KHẢ THI:", "THỬ NGHIỆM NGẪU NHIÊN:")]),
    ("1a", [("THỬ NGHIỆM NGẪU NHIÊN THÍ ĐIỂM", "THỬ NGHIỆM THÍ ĐIỂM")]),
    ("2a", [("Một thử nghiệm ngẫu nhiên xác định tại phòng khám cần vài trăm người. ", ""),
            ("thì tiến hành thử nghiệm xác định;", "thì tiến hành;")]),
    ("2a", [("được làm trước vì còn bất định về", "được làm trước. Còn bất định về")]),
    ("2b", [("1. Ước lượng tỷ lệ giữ chân người tham gia tới tháng 3, tỷ lệ tuân thủ tin nhắn ở nhóm can thiệp "
             "và tỷ lệ đủ dữ liệu kết cục lâm sàng.", "1. Ước lượng tác dụng của tin nhắn lên huyết áp.")]),
    ("3a", [("song song hai nhánh, ", "")]),
    ("3a", [("tỷ lệ phân bổ 1:1", "phân bổ đều")]),
    ("4c", [("sàng lọc danh sách người bệnh tăng huyết áp tái khám tại phòng khám và mời người đủ tiêu chuẩn",
             "tuyển người đủ tiêu chuẩn")]),
    ("4c", [("; người tham gia ký phiếu đồng ý trước khi ngẫu nhiên hoá", "")]),
    ("6a", [("người tham gia tới tháng 3,", "người tham gia,"),
            ("người còn ở lại và tới lần khám tháng 3. Tuân thủ tin nhắn: đọc ít nhất 80% số tin nhắn, đo ở lần khám "
             "tháng 3. Đủ dữ liệu: đo đủ hai lần huyết áp chuẩn hoá ở lần khám tháng 3.",
             "người còn ở lại nghiên cứu. Tuân thủ tin nhắn: đọc ít nhất 80% số tin nhắn. Đủ dữ liệu: đo đủ hai lần "
             "huyết áp chuẩn hoá.")]),
    ("6c", [("Tiêu chí chuyển tiếp ấn định trước:", "Ngưỡng ấn định trước:"),
            ("thì tiến hành thử nghiệm xác định;", "thì làm tiếp;"), (" và đặt cạnh tiêu chí chuyển tiếp", "")]),
    ("6c", [("thì tiến hành có sửa đổi", "thì cân nhắc")]),
    ("6c", [("thì không tiến hành khi chưa thiết kế lại", "thì dừng")]),
    ("7a", [("theo độ chính xác của ước lượng tỷ lệ giữ chân", "theo kinh nghiệm")]),
    ("12a", [("Mỗi chỉ số khả thi được ước lượng bằng tỷ lệ kèm khoảng tin cậy 95% Wilson và đặt cạnh tiêu chí chuyển "
              "tiếp. ", "")]),
    ("12a", [("Thí điểm không kiểm định giả thuyết hiệu quả; kiểm soát", "Kiểm soát")]),
    ("13a", [("số người được sàng lọc, được ngẫu nhiên hoá", "số người được ngẫu nhiên hoá")]),
    ("13a", [("số người được đánh giá cho từng mục tiêu", "số người được phân tích")]),
    ("16", [("Mẫu số của từng chỉ số khả thi được báo cáo. ", ""),
            (" và số người được đánh giá cho từng mục tiêu", "")]),
    ("17a", [("Kết quả từng chỉ số khả thi được trình bày kèm khoảng tin cậy 95%, theo nhóm khi phù hợp.",
              "Kết quả được trình bày theo nhóm."),
             ("Mỗi chỉ số khả thi được ước lượng bằng tỷ lệ", "Các chỉ số khả thi được ước lượng bằng tỷ lệ")]),
])
def test_consort_pilot_bo_yeu_to_thi_muc_thieu(ma, cap):
    md = _sua(MAU, *cap)
    assert _muc(md)[ma].trang_thai == "thieu"
    assert any(CHUAN in x and ma in x for x in K.loi_k17(md, "rct", "pilot_feasibility"))


def test_rct_thuong_khong_keo_consort_pilot():
    """«Tính khả thi» (FINER) của RCT thường không phải thiết kế thí điểm — không thêm chuẩn thí điểm."""
    md = MAU.replace("THÍ ĐIỂM KHẢ THI", "").replace("Thử nghiệm ngẫu nhiên thí điểm khả thi", "Thử nghiệm ngẫu nhiên")
    md = md.replace("Thử nghiệm thí điểm ngẫu nhiên", "Nghiên cứu").replace("Thí điểm không", "Nghiên cứu không")
    md += "\nTính khả thi: phòng khám tiếp nhận đủ người bệnh trong 6 tháng.\n"
    assert not [r for r in K.doi_chieu(md, "rct")["ket_qua"] if r.chuan == CHUAN]


# ═══════════════════════════════════ G3 — RCT theo độ chính xác
def test_g3_rct_do_chinh_xac_dung_cong_thuc_mot_ty_le():
    kq = G3.tinh_n_loi("rct", "PREVALENCE", 0.8, 0.05, 0.8, precision=0.1, hypothesis_type="descriptive_precision")
    assert kq["n_total"] == G3.n_prevalence(0.8, 0.1, 0.05) and "độ chính xác" in kq["formula"]
    # khung vượt trội: tỷ lệ đơn KHÔNG phải hiệu ứng ⇒ không vào nhánh độ chính xác
    assert G3.tinh_n_loi("rct", "PREVALENCE", 0.8, 0.05, 0.8, precision=0.1)["n_total"] == 0


@pytest.mark.parametrize("ht, ky_vong", [("descriptive_precision", "PASS"), ("superiority", "REVIEW")])
def test_g3_auto_03_prevalence_tren_rct_chi_khi_khung_do_chinh_xac(tmp_path, ht, ky_vong):
    art = tmp_path / "A4.md"
    art.write_text("", encoding="utf-8")
    kq = G3Q.evaluate_g3_quality(study="S", checkpoint={"design_code": "rct", "effect_type": "PREVALENCE",
                                                         "effect_val": 0.8, "hypothesis_type": ht, "n_total": 60,
                                                         "n_adjusted": 60, "alpha": 0.05},
                                 artifact_path=art, g0_checkpoint={}, g1_checkpoint={}, meta={})
    muc = next(c for c in kq["automatic_criteria"] if c["id"] == "G3-AUTO-03")
    assert muc["status"] == ky_vong, muc


# ═══════════════════════════════════ SAP §4 — một họ «proportion»
def test_sap4_thi_diem_chi_mot_ho_uoc_luong_ty_le():
    sap4 = BT.BIEN_THE["pilot_feasibility"]["phuong_phap_sap4"]
    assert HD.ho_mo_hinh(sap4) == {"proportion"}
    assert "newcombe" not in HD.bo_dau(sap4)  # «Newcombe» kéo họ hiệu nguy cơ


def test_sap6_thi_diem_complete_case_va_neu_co_che_thieu():
    """§6: bộ đọc hợp đồng SAP nhận complete case là phân tích chính; câu giả định phải nêu cơ chế thiếu (G4-AUTO-05
    REVIEW khi §6 không còn MCAR/MAR/MNAR) — kết cục lâm sàng trên ca đầy đủ giả định MCAR."""
    import re  # noqa: PLC0415

    chien_luoc, gia_dinh = BT.BIEN_THE["pilot_feasibility"]["sap_g4"]["du_lieu_thieu"]
    assert HD._du_lieu_thieu({"Chiến lược": chien_luoc}, "")["phan_tich_chinh"] == "complete_case"
    assert re.search(r"\bMCAR\b", gia_dinh) and re.search(r"\b(MAR|MNAR)\b", gia_dinh)


# ═══════════════════════════════════ bộ sinh dữ liệu giả lập
def test_sinh_thi_diem_dung_so_mat_va_logic_nhanh():
    td = {"cot_giu_chan": "g", "cot_tuan_thu": "t", "cot_du_du_lieu": "d", "ket_cuc": "k", "ha": "h", "nguong": 140,
          "giu_chan": 0.85, "tuan_thu": 0.75, "du_du_lieu": 0.92, "p_nhom": {"1": 0.55, "0": 0.42},
          "mat_khi_khong_giu": ["t", "k", "h"]}
    rows = [{} for _ in range(60)]
    GL._sinh_thi_diem(rows, td, "nhom", random.Random(7))
    assert sum(r["nhom"] for r in rows) == 30
    mat = [r for r in rows if r["g"] == 0]
    assert len(mat) == round(0.15 * 60)
    # logic nhánh của bộ biến: đủ dữ liệu chỉ hỏi người ở lại ⇒ người không ở lại để TRỐNG (không phải 0)
    assert all(r["d"] is None and r["t"] is None and r["k"] is None and r["h"] is None for r in mat)
    o_lai = [r for r in rows if r["g"] == 1]
    assert all(r["t"] is None for r in o_lai if r["nhom"] == 0)
    assert all(r["t"] in (0, 1) for r in o_lai if r["nhom"] == 1)
    for r in o_lai:
        if r["d"] == 1:
            assert r["k"] in (0, 1) and (r["h"] < 140) == (r["k"] == 1)
        else:
            assert r["k"] is None and r["h"] is None


# ═══════════════════════════════════ chạy thật run_g3_auto (pipeline G3 trên đề tài RCT có khối thí điểm)
def test_run_g3_auto_that_thi_diem_tinh_theo_do_chinh_xac():
    """G0–G1 đã chốt (RCT, G1 có RR 0,80 trích từ y văn) + khối biến thể pilot_feasibility, khung
    descriptive_precision ⇒ G3 tính theo độ chính xác: KHÔNG mượn RR của G1 làm tham số, N = bộ tính thí điểm (60,
    chẵn cho 1:1), G3-AUTO-03 nhận PREVALENCE trên RCT."""
    import copy  # noqa: PLC0415
    import json  # noqa: PLC0415
    import subprocess  # noqa: PLC0415

    sys.path.insert(0, str(BASE / "tests"))
    import gia_lap_bien_the_kho as GLK  # noqa: PLC0415
    import test_g3_quality_gate as TG  # noqa: PLC0415

    khoi = copy.deepcopy(GLK.kich_ban_kho()["rct_thi_diem"]["pi"]["G1"]["bien_the_thiet_ke"])
    study = "TEST-G3-THI-DIEM-20261215"
    study_dir = TG.REPO_ROOT / "exports" / study
    TG._rmtree_retry(study_dir)
    try:
        from _chuoi_da_chot import dung_g0_g1_da_chot  # noqa: PLC0415

        dung_g0_g1_da_chot(study_dir, study, thiet_ke="rct")  # mẫu hiệu quả mặc định: một RR 0,80 có PMID ở G1
        p_meta = study_dir / "study_meta.json"
        meta = json.loads(p_meta.read_text(encoding="utf-8"))
        meta.setdefault("gate_params", {}).setdefault("G1", {})[BT.KHOA_G1] = khoi
        p_meta.write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
        kq = subprocess.run(
            [TG.PYTHON, str(BASE / "tools" / "run_g3_auto.py"), "--study", study, "--hypothesis-type",
             "descriptive_precision", "--prevalence", "0.8", "--precision", "0.1", "--dropout", "0"],
            cwd=TG.REPO_ROOT, capture_output=True, text=True, timeout=120)
        assert kq.returncode in (0, 3) and "G3 TÍNH XONG" in kq.stdout, kq.stdout + kq.stderr
        cp = json.loads((study_dir / "G3_checkpoint.json").read_text(encoding="utf-8"))
        assert cp["effect_type"] == "PREVALENCE" and cp["bien_the_co_mau"]["ma"] == "pilot_feasibility", cp
        assert (cp["n_total"], cp["n_per_group"], cp["n_adjusted"]) == (60, 30, 60), cp
        bao_cao = json.loads((study_dir / "G3_QUALITY_REPORT.json").read_text(encoding="utf-8"))
        r03 = next(r for r in bao_cao["automatic_criteria"] if r["id"] == "G3-AUTO-03")
        assert r03["status"] == "PASS", r03
    finally:
        TG._rmtree_retry(study_dir)


# ═══════════════════════════════════ G6: script phân tích chính theo SAP §4 (ước lượng tỷ lệ, không Cox)
def test_g6_co_thi_diem_chi_khi_rct_va_sap_chi_ho_ty_le():
    import run_g6_auto as G6  # noqa: PLC0415

    assert G6.la_thi_diem_ty_le("rct", ["proportion"]) is True
    assert G6.la_thi_diem_ty_le("rct", ["proportion", "risk_diff"]) is False  # có hiệu nguy cơ ⇒ không phải thí điểm
    assert G6.la_thi_diem_ty_le("cross_sectional", ["proportion"]) is False  # cắt ngang mô tả có nhánh riêng
    assert G6.la_thi_diem_ty_le("rct", None) is False  # hợp đồng SAP lỗi ⇒ không đoán


def test_g6_script_thi_diem_la_ho_ty_le_khong_phai_cox():
    """Khuôn RCT theo effect_type (PREVALENCE không thuộc nhánh nào) từng rơi về Cox — G6-AUTO-09 chặn vì SAP §4 khoá
    «proportion». Cờ thí điểm ⇒ dòng mô hình chính là BinomCI (Wilson), không coxph/p."""
    import g6_quality_gate as G6Q  # noqa: PLC0415
    import run_g6_auto as G6  # noqa: PLC0415

    v = {"outcome": "giu_chan_t3", "exposure": "nhom", "time_col": "follow_time", "covariates": [],
         "thi_diem_ty_le": True}
    r = G6.R_ANALYSIS_MAP_FUNC("rct", v, 60, 0.05, None, None, "PREVALENCE")
    assert G6Q._ho_mo_hinh_script(r)[:1] == ["proportion"], r
    assert "coxph" not in r and 'method = "wilson"' in r
    assert G6._dac_thu(v)["nhan"].startswith("thử nghiệm ngẫu nhiên thí điểm")
    assert G6._nhan_hiep_bien_v([], "rct", v).startswith("Không áp dụng — thử nghiệm ngẫu nhiên thí điểm")
    v_cu = {**v, "thi_diem_ty_le": False}
    assert "proportion" not in G6Q._ho_mo_hinh_script(G6.R_ANALYSIS_MAP_FUNC("rct", v_cu, 60, 0.05, None, None,
                                                                             "PREVALENCE"))[:1]
