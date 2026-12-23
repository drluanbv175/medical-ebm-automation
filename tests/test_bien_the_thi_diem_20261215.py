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
import re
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

from tests.de_tai_tam import ten_tam  # noqa: E402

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
    art.write_text("", encoding="utf-8", newline="\n")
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
    study = ten_tam("TEST-G3-THI-DIEM-20261215")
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


# ═══════════════════════════════════ 15/12/2026 (tối) — lượt giả lập trọn vòng rct_thi_diem
# Lượt giả lập lộ: (1) sơ đồ luồng dùng khuôn RCT chung trừ người mất theo dõi khỏi luồng ⇒ «Phân bổ ngẫu nhiên: 65
# người» khi dữ liệu khoá có 60 người được ngẫu nhiên hoá; (2) đề cương thiếu khung so sánh (SPIRIT 2025 mục 12),
# cách xác định người tham gia (CONSORT Pilot 4c) và số theo bước của 13a; (3) bản thảo K18 13a/16/17a đòi câu KẾ
# HOẠCH, CONSORT 2025 mục 26 đòi hiệu ứng tuyệt đối/tương đối mà CONSORT Pilot ghi 17b «Not applicable», mục 28 thiếu
# «định trước». Bản thảo mẫu `ban_thao_thi_diem.md` do hệ viết để kiểm tiêu chí (số liệu ví dụ, không người bệnh thật).
import bieu_do_bao_cao as BB  # noqa: E402
import tieu_chi_ban_thao as TBT  # noqa: E402
import ve_bieu_do as VB  # noqa: E402

BT_MAU = (BASE / "tests" / "fixtures" / "k17_bien_the" / "ban_thao_thi_diem.md").read_text(encoding="utf-8")
META_TD = {"gate_params": {"G1": {BT.KHOA_G1: {"ma": "pilot_feasibility"}}}}


def _hop_thi_diem(so: dict) -> list:
    """Khuôn sơ đồ thí điểm điền số theo tên bước (khoá: (nhánh, tiền tố bước)); lý do để trống (không chia số)."""
    hop = VB.mau_so_do_luong("rct", bien_the=BT.mau_so_do_luong(META_TD))
    for r in hop:
        r["n"] = str(next(v for (nh, tt), v in so.items() if nh == r["nhanh"] and r["buoc"].startswith(tt)))
        r["ly_do"] = ""
    return hop


_SO_TD = {("", "Đánh giá"): 84, ("", "Loại trừ"): 24, ("", "Phân bổ"): 60,
          **{x: v for nh, mat in (("Can thiệp", 5), ("Chứng", 4)) for x, v in (
              ((nh, "Được phân bổ"), 30), ((nh, "Không nhận"), 1), ((nh, "Nhận can thiệp"), 29),
              ((nh, "Mất theo dõi"), mat), ((nh, "Đưa vào"), 30))}}


def test_so_do_luong_thi_diem_giu_moi_nguoi_duoc_phan_bo_trong_mau_so():
    assert BT.mau_so_do_luong(META_TD) == "thi_diem"
    hop = _hop_thi_diem(_SO_TD)
    loai = {r["buoc"]: r["loai"] for r in hop if r["nhanh"] == "Can thiệp"}
    assert [lo for b, lo in loai.items() if not b.startswith(("Được phân bổ", "Đưa vào"))] == ["ghi_nhan"] * 3
    k = BB.kiem_so_hoc_luong(hop)
    assert not k["loi"], k["loi"]
    # cùng số mà người không nhận can thiệp, người mất theo dõi bị TRỪ khỏi luồng (khuôn RCT chung tới 23/12/2026) ⇒
    # lệch số học — đúng lỗi lượt giả lập
    chung = [r for r in VB.mau_so_do_luong("rct") if r["buoc"] != VB.LOAI_PHAN_TICH_RCT]
    for r in chung:
        r["loai"] = {"Nhận can thiệp theo phân bổ": "chinh"}.get(r["buoc"], r["loai"].replace("ghi_nhan", "loai"))
        r["n"] = str(next(v for (nh, tt), v in _SO_TD.items() if nh == r["nhanh"] and r["buoc"].startswith(tt)))
        r["ly_do"] = ""
    assert BB.kiem_so_hoc_luong(chung)["loi"]


def test_g7_can_thiep_thuc_te_doc_hop_ghi_nhan_cua_thi_diem(tmp_path):
    import csv  # noqa: PLC0415

    import run_g7_auto as G7  # noqa: PLC0415

    with (tmp_path / G7.TEP_SO_DO_LUONG_G7.format(study="TD")).open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["buoc", "n", "loai", "nhanh", "ly_do"])
        w.writeheader()
        w.writerows(_hop_thi_diem(_SO_TD))
    ra = " ".join(G7._can_thiep_thuc_te_g7(tmp_path, "TD"))
    assert "29/30 người ở nhóm can thiệp" in ra and "29/30 người ở nhóm chứng" in ra, ra


def _cham_bt(md: str, chuan: str = CHUAN) -> dict:
    bt = TBT.tach_ban_thao(md, nghiem=True)
    return {m.ma: K.cham_muc(m, bt.md_sach, bt.cac_phan, khoi_fn=bt.khoi, co_so_lieu=True)
            for m in TBT.danh_sach_muc_ban_thao(chuan, "rct", "pilot_feasibility")}


def test_k18_consort_pilot_dat_tren_ban_thao_mau():
    chua = {ma: r.thieu for ma, r in _cham_bt(BT_MAU).items() if r.trang_thai != "dat"}
    assert not chua, chua


@pytest.mark.parametrize("ma, cap, thieu", [
    ("13a", [("Có 112 người được đánh giá tiêu chuẩn chọn", "Có người được đánh giá tiêu chuẩn chọn")],
     "số được tiếp cận/đánh giá tiêu chuẩn có số"),
    ("13a", [("30 người nhóm can thiệp nhận can thiệp", "nhóm can thiệp nhận can thiệp")], "số nhận can thiệp có số"),
    ("13a", [("51 người được đánh giá ở tuần 12", "người được đánh giá ở tuần 12")],
     "số được đánh giá cho các mục tiêu khả thi có số"),
    ("17a", [("85,0% (51/60; KTC 95% 73,9% đến 91,9%)", "85,0%"), ("(KTC 95% 62,7% đến 90,5%)", "")],
     "chỉ số khả thi kèm KTC có số"),
])
def test_k18_consort_pilot_ket_qua_doi_so_gan_dung_buoc(ma, cap, thieu):
    r = _cham_bt(_sua(BT_MAU, *cap))[ma]
    assert r.trang_thai == "thieu" and thieu in r.thieu, (r.trang_thai, r.thieu)


def test_k18_consort_pilot_cau_ke_hoach_khong_dat_ket_qua():
    """Câu KẾ HOẠCH của đề cương chép sang Kết quả (không có số) không làm 13a đạt."""
    md = BT_MAU.replace(BT_MAU[BT_MAU.index("Có 112 người"):BT_MAU.index("Mẫu số của tỷ lệ")],
                        "Số người được tiếp cận, ngẫu nhiên hoá, nhận can thiệp và số người được đánh giá cho từng mục "
                        "tiêu sẽ được báo cáo theo nhóm. ")
    assert _cham_bt(md)["13a"].trang_thai == "thieu"


def test_k18_consort_2025_muc_26_thi_diem_khong_doi_hieu_ung_so_sanh():
    """CONSORT Pilot 2016 mục 17b «Not applicable»: thí điểm không đòi hiệu ứng tuyệt đối + tương đối; RCT thường
    vẫn đòi."""
    ten = lambda bt: {y.ten for m in TBT._muc_consort(bt) if m.ma == "26" for y in m.yeu_to}  # noqa: E731
    assert "hiệu ứng tuyệt đối (kết cục nhị phân)" in ten(None)
    assert {"chỉ số khả thi kèm KTC có số", "theo nhóm phân bổ"} <= ten("pilot_feasibility")
    assert "hiệu ứng tương đối (kết cục nhị phân)" not in ten("pilot_feasibility")
    assert _cham_bt(BT_MAU, "CONSORT 2025")["26"].trang_thai == "dat"


def test_khung_so_sanh_tham_do_cho_khung_do_chinh_xac():
    import run_g7_auto as G7  # noqa: PLC0415
    import sinh_de_cuong_nop_hoi_dong as SD  # noqa: PLC0415

    muc12 = next(m for m in K.danh_sach_muc("SPIRIT 2025", "rct") if m.ma == "12")
    mau = next(y.mau for y in muc12.yeu_to if y.ten == "khung so sánh")
    assert re.search(mau, f"- Khung so sánh: thử nghiệm {SD._KHUNG_SO_SANH['descriptive_precision']}.", re.I)
    assert re.search(mau, G7._KHUNG_SO_SANH["descriptive_precision"], re.I)


def test_k17_4c_tuyen_lien_tiep_o_muc_chon_mau():
    """Câu xác định người tham gia nằm ở mục chọn mẫu («Tuyển liên tiếp … tại phòng khám»); «tuyển người đủ tiêu
    chuẩn» trơn không nói cách xác định."""
    muc = next(m for m in K.danh_sach_muc(CHUAN, "rct") if m.ma == "4c")
    assert "chon_mau" in muc.phan
    xd = next(y.mau for y in muc.yeu_to if y.ten == "cách xác định người tham gia")
    dy = next(y.mau for y in muc.yeu_to if y.ten == "cách lấy đồng ý")
    assert re.search(xd, "Tuyển liên tiếp người bệnh đủ tiêu chuẩn tại phòng khám ngoại trú.", re.I)
    assert re.search(xd, "Tuyển liên tiếp người bệnh đủ tiêu chuẩn đến khám trong thời gian nghiên cứu.", re.I)
    assert re.search(xd, "Tuyển người đủ tiêu chuẩn tại phòng khám ngoại trú.", re.I)
    assert not re.search(xd, "Điều dưỡng nghiên cứu tuyển người đủ tiêu chuẩn; người tham gia ký phiếu.", re.I)
    assert re.search(dy, "Người tham gia ký phiếu đồng thuận trước khi phân bổ.", re.I)


def test_ghi_chu_so_do_de_cuong_thi_diem_neu_so_theo_buoc():
    import khung_bieu_bang as KBB  # noqa: PLC0415

    nguon = Path(KBB.__file__).read_text(encoding="utf-8")
    i = nguon.index('if nc.bien_the == "pilot_feasibility"')
    cau = nguon[nguon.rindex('"Theo từng nhóm', 0, i):i]
    muc = next(m for m in K.danh_sach_muc(CHUAN, "rct") if m.ma == "13a")
    van = re.sub(r'"\s*\n\s*"', "", cau).strip('"\n ')
    assert all(re.search(y.mau, van, re.I) for y in muc.yeu_to), van


def test_g7_tieu_de_do_nhay_noi_dinh_truoc():
    import run_g7_auto as G7  # noqa: PLC0415

    nguon = Path(G7.__file__).read_text(encoding="utf-8")
    assert '"*Phân tích độ nhạy định trước theo SAP đã khoá"' in nguon
    muc28 = next(m for m in TBT._muc_consort(None) if m.ma == "28")
    mau = next(y.mau for y in muc28.yeu_to if y.ten == "định trước/hậu kiểm")
    assert re.search(mau, "*Phân tích độ nhạy định trước theo SAP đã khoá — chép từ chỉ mục SAP G6*", re.I)


def test_gia_lap_dien_so_do_luong_thi_diem_theo_du_lieu_khoa(tmp_path):
    """Nghiên cứu viên giả lập điền sổ thí điểm: hộp cuối = mọi người được phân bổ theo nhóm của dữ liệu khoá (32/28,
    không chia đều), mất theo dõi = người có cột giữ chân = 0 theo nhóm, nhận can thiệp = phân bổ − không nhận."""
    import csv  # noqa: PLC0415
    import json  # noqa: PLC0415

    import hinh_g6 as HG6  # noqa: PLC0415

    out = tmp_path / "TD"
    (out / "05_clean_locked").mkdir(parents=True)
    hang = ([{"nhom": "1", "giu_chan_t3": "0"}] * 6 + [{"nhom": "1", "giu_chan_t3": "1"}] * 26
            + [{"nhom": "0", "giu_chan_t3": "0"}] * 3 + [{"nhom": "0", "giu_chan_t3": "1"}] * 25)
    with (out / "05_clean_locked" / "du_lieu.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["nhom", "giu_chan_t3"])
        w.writeheader()
        w.writerows(hang)
    VB.ghi_mau_so_do_luong("rct", out / HG6.TEP_LUONG.format(study="TD"), bien_the="thi_diem")
    (out / "G6_SAP_ket_qua.json").write_text(json.dumps({"phan_tich": [{"vai": "chinh",
                                                                        "uoc_luong": {"n_total": 60}}]}),
                                             encoding="utf-8", newline="\n")
    tv = object.__new__(GL.TronVong)
    tv.ma, tv.study, tv.out, tv.thiet_ke, tv.du_lieu, tv.buoc = "rct_thi_diem", "TD", out, "rct", {"n": 60}, []
    tv.kb = {"bien_the": {"thi_diem": {"cot_giu_chan": "giu_chan_t3", "cot_nhom": "nhom"}}}
    dt = {"phan_tich": [{"vai": "chinh", "tham_so": {"ty_le": ["giu_chan_t3"]}}]}
    assert tv._dien_so_do_luong(dt)
    with (out / HG6.TEP_LUONG.format(study="TD")).open(encoding="utf-8", newline="") as f:
        dong = list(csv.DictReader(f))
    k = BB.kiem_so_hoc_luong(dong)
    assert not k["loi"], k["loi"]
    so = {(r["nhanh"], r["buoc"].split(" (")[0]): int(r["n"]) for r in dong}
    assert so[("", "Phân bổ ngẫu nhiên")] == 60
    assert (so[("Can thiệp", "Đưa vào phân tích chỉ số khả thi")], so[("Chứng", "Đưa vào phân tích chỉ số khả thi")]) \
        == (32, 28)
    assert (so[("Can thiệp", "Mất theo dõi trước mốc cuối")], so[("Chứng", "Mất theo dõi trước mốc cuối")]) == (6, 3)
    for nh in ("Can thiệp", "Chứng"):
        assert so[(nh, "Nhận can thiệp theo phân bổ")] == so[(nh, "Được phân bổ nhóm " + nh.lower())] - so[
            (nh, "Không nhận can thiệp theo phân bổ")]


# ═══════════ 15/12 (lượt giả lập trọn vòng rct_thi_diem): CONSORT Pilot 14b · SAP kết cục phụ · biến nhóm · kịch bản
def _meta_g7(thu_muc: Path, g7: dict | None = None, bien_the: str | None = "pilot_feasibility") -> Path:
    import json  # noqa: PLC0415

    gp = {"G1": {BT.KHOA_G1: {"ma": bien_the}} if bien_the else {}, "G7": g7 or {}}
    (thu_muc / "study_meta.json").write_text(json.dumps({"gate_params": gp}, ensure_ascii=False),
        encoding="utf-8", newline="\n")
    return thu_muc


def _dong_ket_thuc(thu_muc: Path) -> list:
    import run_g7_auto as G7  # noqa: PLC0415

    return [d for d in G7.khoi_consort_bo_sung_g7(thu_muc, "TD", "rct")["ket_qua"] if "Lý do thử nghiệm kết thúc" in d]


CAU_KET_THUC = ("thí điểm kết thúc theo kế hoạch khi người tham gia cuối cùng hoàn tất lần đánh giá tháng 3; không "
                "dừng sớm và không có phân tích giữa kỳ")


def test_g7_thi_diem_chua_khai_ly_do_ket_thuc_thi_o_can(tmp_path):
    """CONSORT Pilot 2016 mục 14b bắt buộc với thí điểm: chưa có lời khai ⇒ ô [CẦN] chỉ đúng khoá cần khai."""
    d = _dong_ket_thuc(_meta_g7(tmp_path))
    assert len(d) == 1 and "[CẦN" in d[0] and "trial_end_statement" in d[0], d


def test_g7_thi_diem_co_khai_ly_do_ket_thuc_thi_in_cau_khai(tmp_path):
    d = _dong_ket_thuc(_meta_g7(tmp_path, {"trial_end_statement": CAU_KET_THUC}))
    assert len(d) == 1 and CAU_KET_THUC in d[0] and "[CẦN" not in d[0], d


def test_g7_rct_thuong_chi_in_ly_do_ket_thuc_khi_da_khai(tmp_path):
    """CONSORT 2025 mục 23b chỉ đòi khi dừng sớm ⇒ RCT thường không khai thì không sinh ô [CẦN]; khai thì vẫn in."""
    assert _dong_ket_thuc(_meta_g7(tmp_path, bien_the=None)) == []
    d = _dong_ket_thuc(_meta_g7(tmp_path, {"trial_end_statement": "thử nghiệm dừng sớm vì tuyển chậm"}, None))
    assert len(d) == 1 and "dừng sớm vì tuyển chậm" in d[0]


def test_khoa_trial_end_statement_nam_trong_hang_khoa_tac_gia():
    import run_g7_auto as G7  # noqa: PLC0415

    assert "trial_end_statement" in G7.KHOA_TAC_GIA_BAN_THAO


def test_k18_consort_pilot_14b_theo_dong_khai_cua_bo_sinh():
    """Dòng bộ sinh G7 là bằng chứng 14b khi đã khai; chỉ ô [CẦN] (chế độ nộp ⇒ ô trống) thì 14b thiếu — lời hướng dẫn
    trong ô không được tính là lời khai."""
    import run_g7_auto as G7  # noqa: PLC0415

    cu = "Thí điểm kết thúc theo kế hoạch khi đủ thời gian theo dõi 12 tuần. "
    assert cu in BT_MAU
    viec = "thử nghiệm kết thúc theo kế hoạch (đủ thời gian theo dõi, đủ số người) hay bị dừng sớm, kèm lý do"
    bo = BT_MAU.replace(cu, "")
    assert _cham_bt(bo)["14b"].trang_thai == "thieu"
    can = bo.replace("Không ghi nhận hệ quả", "\n\n" + G7._dong_khai("Lý do thử nghiệm kết thúc", "", viec)
                     + "\n\nKhông ghi nhận hệ quả", 1)
    assert "[CẦN" in can and _cham_bt(can)["14b"].trang_thai == "thieu"
    khai = bo.replace("Không ghi nhận hệ quả", "\n\n" + G7._dong_khai("Lý do thử nghiệm kết thúc", CAU_KET_THUC, viec)
                      + "\n\nKhông ghi nhận hệ quả", 1)
    assert _cham_bt(khai)["14b"].trang_thai == "dat"


def test_sap_in_du_ket_cuc_phu_thu_ba_tro_di():
    """Khuôn SAP có HAI ô kết cục phụ; G1 chốt 4 ⇒ kết cục phụ 3–4 nối ngay sau ô 2 (trước đây bị cắt ⇒ MT-09)."""
    import run_g4_auto as G4  # noqa: PLC0415

    sap = "- **Kết cục phụ 1:** [CẦN]  \n- **Kết cục phụ 2:** [CẦN]  \n- **Kết cục an toàn:** [CẦN]  "
    phu = ["Tỷ lệ tuân thủ tin nhắn", "Tỷ lệ đủ dữ liệu tháng 3", "Kiểm soát huyết áp tháng 3",
           "Huyết áp tâm thu tháng 3"]
    ra = G4._dien_khung(sap, {"ket_cuc_phu": phu}, "rct")
    for i, ten in enumerate(phu, 1):
        assert f"**Kết cục phụ {i}:** {ten}" in ra, ra
    assert ra.index("Kết cục phụ 2:") < ra.index("Kết cục phụ 3:") < ra.index("Kết cục phụ 4:")


_SAP_MAU = "### §3 Mô tả\n- **Trình bày:** n (%)\n### §4 Phân tích chính\n- **Trình bày:** tỷ lệ kèm KTC 95%\n"


def test_sap_goi_ten_bien_nhom_khi_chua_co_ten_lan_khai_niem():
    import run_g4_auto as G4  # noqa: PLC0415

    ra = G4._them_bien_vai_tro(_SAP_MAU, {"bien_phoi_nhiem": ["nhom"], "khai_niem": {"nhom": "Nhóm phân bổ"}})
    assert "biến nhóm phân bổ/phơi nhiễm `nhom` (Nhóm phân bổ)" in ra
    assert ra.index("Biến cấu trúc của phân tích") > ra.index("### §4")


@pytest.mark.parametrize("sap", [
    _SAP_MAU.replace("tỷ lệ kèm KTC 95%", "tỷ lệ theo `nhom` kèm KTC 95%"),
    _SAP_MAU.replace("tỷ lệ kèm KTC 95%", "tỷ lệ theo nhóm phân bổ kèm KTC 95%"),
])
def test_sap_khong_lap_bien_nhom_khi_da_nhac_ten_hoac_khai_niem(sap):
    import run_g4_auto as G4  # noqa: PLC0415

    ra = G4._them_bien_vai_tro(sap, {"bien_phoi_nhiem": ["nhom"], "khai_niem": {"nhom": "Nhóm phân bổ"}})
    assert "biến nhóm phân bổ/phơi nhiễm" not in ra


def test_kich_ban_thi_diem_co_chu_de_va_nen_g0_rieng():
    """Thí điểm đổi MỤC ĐÍCH nghiên cứu (khả thi, không hiệu quả) ⇒ mã, chủ đề, câu tìm và nền G0 riêng — kế thừa nền
    của rct_nhi_phan từng đưa «Hiệu quả … sau 6 tháng» vào Giới thiệu, A1, G1, G2 và thư gửi tạp chí."""
    import gia_lap_bien_the_kho as GBK  # noqa: PLC0415
    import gia_lap_dinh_ky as GLD  # noqa: PLC0415

    kb = GBK.kich_ban_kho()["rct_thi_diem"]
    assert kb["study"] == f"{GLD.TIEN_TO_DE_TAI}RCT-THI-DIEM" and not kb.get("nen_g0_tu")
    assert re.search(r"khả thi", kb["topic"]) and re.search(r"pilot|feasibility", kb["query_en"], re.I)
    nen = BASE / "tests" / "fixtures" / "gia_lap_nen_g0" / "rct_thi_diem"
    import json  # noqa: PLC0415

    ghi = json.loads((nen / "_nen.json").read_text(encoding="utf-8"))
    assert (ghi["study"], ghi["topic"], ghi["base_query"]) == (kb["study"], kb["topic"], kb["query_en"])


def test_kich_ban_thi_diem_moc_thoi_gian_nhat_quan_thang_3():
    """Mốc theo dõi của thí điểm là tháng 3; «6 tháng/tháng 6» chỉ được nằm ở mô tả thử nghiệm xác định dự kiến."""
    import json  # noqa: PLC0415

    import gia_lap_bien_the_kho as GBK  # noqa: PLC0415

    kb = GBK.kich_ban_kho()["rct_thi_diem"]
    hs = kb["ho_so_tron_vong"]
    for ten, gia_tri in (("kịch bản", {k: v for k, v in kb.items() if k != "ho_so_tron_vong"}), ("hồ sơ", hs)):
        van = json.dumps(gia_tri, ensure_ascii=False, default=str)
        van = re.sub(r'"thu_nghiem_xac_dinh": "[^"]*"', "", van)
        assert not re.search(r"\b6 tháng|tháng 6\b|tháng thứ 6", van, re.I), (
            ten, re.findall(r".{60}(?:6 tháng|tháng 6).{20}", van))
    assert "tháng 3" in hs["tac_gia_G7"]["trial_end_statement"]
    assert any("tháng 3" in str(v) for v in hs["ke_hoach_an_toan"].values())


def test_kich_ban_thi_diem_ket_luan_nhac_ket_cuc_chinh():
    """G7-AUTO-10: câu Kết luận phải mang ≥ 60 % từ cốt lõi tên kết cục chính đã chốt."""
    import g7_quality_gate as G7Q  # noqa: PLC0415
    import gia_lap_bien_the_kho as GBK  # noqa: PLC0415

    kb = GBK.kich_ban_kho()["rct_thi_diem"]
    ten = kb["pi"]["G1"]["primary_outcome"]["name"]
    ket_luan = next(v for k, v in kb["ho_so_tron_vong"]["tra_loi_G7"] if k.startswith("^conclusions"))
    assert G7Q._co_nhac(ket_luan, ten), (ten, ket_luan)


# ═══════════ 15/12 (lượt giả lập trọn vòng thứ hai): quần thể phân tích SAP · giả thuyết ở hai đề cương
_O_QUAN_THE = ("- **Quần thể phân tích CHÍNH:** [CẦN THỐNG KÊ VIÊN/PI CHỐT — phải khớp chiến lược biến cố xen ngang "
               "của estimand (vd treatment-policy ⇒ ITT); quần thể khác (vd per-protocol) chỉ là phân tích độ nhạy ở "
               "§9]  ")


def test_sap_dien_quan_the_phan_tich_cua_bien_the_khi_estimand_khong_phai_treatment_policy():
    """Thí điểm coi rút lui/mất liên lạc là sự kiện của chỉ số giữ chân (không phải treatment-policy): ô quần thể phân
    tích từng để [CẦN] hỏi lại estimand G1 đã chốt — nay điền câu của biến thể."""
    import run_g4_auto as G4  # noqa: PLC0415

    qt = BT.sap_g4(META_TD, "quan_the_phan_tich")
    assert qt and "Mọi người được ngẫu nhiên hoá" in qt
    ra = G4._dien_khung(_O_QUAN_THE, {"quan_the_phan_tich_bien_the": qt, "itt_tu_estimand": False}, "rct")
    assert ra.startswith(f"- **Quần thể phân tích CHÍNH:** {qt}") and "[CẦN" not in ra
    assert "[CẦN THỐNG KÊ VIÊN/PI CHỐT" in G4._dien_khung(_O_QUAN_THE, {"itt_tu_estimand": False,
                                                                       "ket_cuc_phu": ["x"]}, "rct")


def _meta_gt(tmp_path: Path, bien_the: str | None) -> Path:
    import json  # noqa: PLC0415

    g1 = {"design": "rct", **({BT.KHOA_G1: {"ma": bien_the}} if bien_the else {})}
    meta = {"design_code": "rct", "gate_params": {"G1": g1, "G3": {"hypothesis_type": "descriptive_precision"}}}
    (tmp_path / "study_meta.json").write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8", newline="\n")
    return tmp_path


def test_de_cuong_g10_thi_diem_giai_thich_khong_co_gia_thuyet():
    """G10-AUTO-09 từng chặn gói vì «Giả thuyết: [CẦN BỔ SUNG]» ở đề cương thống nhất của thí điểm."""
    import run_g10_assemble as G10A  # noqa: PLC0415

    ra = G10A.sec_cauhoi({"G1": {}, "G3": {}}, {"research_question": "q", **META_TD})
    assert "**Giả thuyết:** Không áp dụng — thử nghiệm ngẫu nhiên thí điểm/khả thi" in ra and "CONSORT Pilot" in ra
    assert G10A.TAG_BS not in ra.split("**Giả thuyết:**")[1].split("\n")[0]
    thuong = G10A.sec_cauhoi({"G1": {}, "G3": {}}, {"research_question": "q", "gate_params": {"G1": {}}})
    assert f"**Giả thuyết:** {G10A.TAG_BS}" in thuong
    co = G10A.sec_cauhoi({"G1": {}, "G3": {}}, {"research_question": "q", "hypothesis": "H0: a H1: b", **META_TD})
    assert "**Giả thuyết:** H0: a H1: b" in co


def test_de_cuong_nop_hoi_dong_thi_diem_khong_goi_la_nghien_cuu_mo_ta(tmp_path):
    import sinh_de_cuong_nop_hoi_dong as SDC  # noqa: PLC0415

    van = "\n".join(SDC.chuong_muc_tieu(SDC.Nguon(_meta_gt(tmp_path, "pilot_feasibility"), "ZZ")))
    doan = van.split("## 2.3. Giả thuyết nghiên cứu")[1]
    assert "Đây là thử nghiệm ngẫu nhiên thí điểm/khả thi, không kiểm định giả thuyết hiệu quả" in doan
    assert "nghiên cứu mô tả" not in doan
    (tmp_path / "khac").mkdir()
    van2 = "\n".join(SDC.chuong_muc_tieu(SDC.Nguon(_meta_gt(tmp_path / "khac", None), "ZZ")))
    assert "Đây là nghiên cứu mô tả" in van2.split("## 2.3. Giả thuyết nghiên cứu")[1]


def test_kich_ban_thi_diem_chot_muc_tieu_chung():
    """Ba mục tiêu cụ thể ⇒ G10 chỉ in mục tiêu chung khi G1 khai `aim` (quyet_dinh_da_chot suy khi có MỘT mục tiêu)."""
    import gia_lap_bien_the_kho as GBK  # noqa: PLC0415

    g1 = GBK.kich_ban_kho()["rct_thi_diem"]["pi"]["G1"]
    assert len(g1["objectives"]) > 1 and re.search(r"khả thi", g1["aim"])


def test_kich_ban_thi_diem_gia_tri_muc_khong_lap_nhan():
    """Bộ sinh in «<nhãn mục>: <giá trị>» ⇒ giá trị mở đầu bằng chính nhãn thành nhãn lặp trong đề cương và SAP."""
    import unicodedata  # noqa: PLC0415

    import gia_lap_bien_the_kho as GBK  # noqa: PLC0415

    khoi = GBK.kich_ban_kho()["rct_thi_diem"]["pi"]["G1"][BT.KHOA_G1]
    for khoa, nhan in BT.BIEN_THE["pilot_feasibility"]["muc"]:
        dau = unicodedata.normalize("NFC", nhan.split(":")[0]).casefold()
        gia_tri = unicodedata.normalize("NFC", str(khoi.get(khoa) or "")).casefold()
        assert not gia_tri.startswith(dau), (khoa, gia_tri[:80])
