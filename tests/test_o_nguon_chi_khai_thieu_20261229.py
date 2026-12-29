"""Ô đòi nguồn ghi «chưa có nguồn», «chưa có thông tin» là ô CHƯA điền (29/12/2026).

Ca thật: bài thi có cài lỗi cho thấy G3-AUTO-08 báo «các tham số phụ đang dùng đều có khai nguồn» trong khi ô nguồn ghi
«chưa có nguồn»; G4 nhận «chưa có thông tin» làm biện minh biên Δ. Hai bộ chấm chỉ hỏi ô có chữ hay không. Luật mới xét
từng mệnh đề: câu trả lời có chữ «chưa» vẫn là câu trả lời. Chỗ đem bản ghim SO với bản tính không được nới theo.
Dữ liệu tổng hợp. Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
for _p in (ROOT / "tools", ROOT / "tests"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import g3_quality_gate as G3Q  # noqa: E402
import g4_quality_gate as G4Q  # noqa: E402
import placeholder_contract as PC  # noqa: E402

from tests import test_g3_quality_gate as B3  # noqa: E402
from tests import test_g4_quality_gate as B4  # noqa: E402

THIEU = (
    "chưa có nguồn", "Chưa có nguồn.", "chưa có thông tin", "Chưa có thông tin về nguồn", "không có nguồn",
    "không rõ nguồn", "thiếu nguồn", "còn thiếu nguồn", "hiện chưa có nguồn", "chưa có nguồn cho SD của kết cục",
    "chưa có nguồn, sẽ bổ sung sau", "Chưa có nguồn (chờ chủ nhiệm xác nhận)", "chưa tìm được nguồn",
    "chưa tìm thấy bằng chứng nào", "sẽ bổ sung sau", "cần bổ sung", "Cần chủ nhiệm xác nhận", "bổ sung sau", "để sau",
    "đang tra cứu", "đang chờ xác nhận", "chưa xác định", "chưa rõ", "chưa chốt", "chưa quyết định", "không áp dụng",
    "N/A", "không", "Không có", "chưa biết", "no source yet", "not available", "to be determined", "unknown",
    "chưa có căn cứ — sẽ tra PubMed", "Chưa có nguồn; chưa có thông tin", "chưa được xác nhận", "chưa có ước lượng",
    "chưa chốt cách hiệu chỉnh bội", "source needed", "chua co nguon", "Chua co thong tin", "se bo sung sau",
    "chưa có nguồn vì chưa tra", "Chưa có nguồn\nSẽ bổ sung", "Chưa có\u200b nguồn",
)
TRA_LOI = (
    "Không áp dụng: khảo sát này chỉ ước lượng một tỷ lệ, không so sánh hai nhóm",
    "không có người từ chối trả lời; phiếu hỏng được thay bằng phiếu rút thêm",
    "Lấy một nửa cho chắc, vì chưa có con số của phòng khám này",
    "chưa có nguồn nên lấy p = 0,5 để phương sai lớn nhất", "chua co nguon nen lay p = 0.5",
    "Chưa có nguồn tại chỗ, lấy theo kinh nghiệm của nhóm nghiên cứu", "Không có tái phát trong 12 tháng",
    "chưa có nguồn trong nước; PMID 12345678 báo cáo 24%", "MCID 5 điểm", "pilot 30 người bệnh",
    "không hiệu chỉnh vì chỉ một kết cục chính", "Không hiệu chỉnh bội: các kết cục phụ là thăm dò", "không thua kém",
    "chấp nhận N thấp hơn vì là nghiên cứu thí điểm", "không có mã mới trong ba cuộc phỏng vấn liên tiếp",
    "Chưa kiểm soát huyết áp", "không có biến chứng", "Đang điều trị metformin", "Cần 200 người bệnh",
    "Chưa làm đủ xét nghiệm trong 12 tháng", "Chưa đạt HbA1c mục tiêu", "không biết chữ",
    "không có dữ liệu thiếu ở kết cục chính vì đọc từ hồ sơ", "không áp dụng vì thiết kế không dùng công thức lực mẫu",
    "Làm sau khi có kết quả pilot n = 50: tính lại N", "No recurrence at 12 months", "treatment policy",
    # một mệnh đề duy nhất, không dấu câu: chỉ chữ nối sang câu trả lời, hoặc mã nguồn, cho biết đây là câu trả lời
    "chưa có nguồn trong nước nên lấy theo kinh nghiệm của nhóm", "chua co nguon nen lay ty le mot nua",
    "chưa có nguồn nào khác ngoài PMID 12345678", "không có bằng chứng nào mới hơn 10.1000/abc123",
)


# ───────────────────────────── vị từ dùng chung ─────────────────────────────


@pytest.mark.parametrize("v", THIEU)
def test_cau_chi_khai_thieu_hoac_hen_lam_sau_bi_nhan_ra(v):
    assert PC.chi_khai_thieu(v)
    assert not G3Q._present(v) and not G4Q._present(v)


@pytest.mark.parametrize("v", TRA_LOI)
def test_cau_tra_loi_co_chu_chua_hay_khong_thi_khong_bi_bat_oan(v):
    assert not PC.chi_khai_thieu(v)
    assert G3Q._present(v) and G4Q._present(v)


def test_bieu_mau_co_hay_khong_van_nhan_khong_lam_cau_tra_loi():
    """Vị từ chung không đổi: biểu mẫu hội đồng hỏi «có … không?», «Không.» là câu trả lời đúng."""
    for v in ("Không.", "Không áp dụng"):
        assert PC.co_noi_dung_that(v)


@pytest.mark.parametrize("v", ["", "   ", None, [], {}, "[CẦN PMID/DOI]", False])
def test_o_trong_va_o_con_nhan_van_la_chua_dien(v):
    assert not G3Q._present(v) and not G4Q._present(v)


def test_chuoi_long_trong_danh_sach_cung_xet():
    assert not G3Q._present(["chưa có nguồn", ""]) and not G3Q._present({"nguon": "chưa có nguồn"})
    assert G3Q._present(["chưa có nguồn", "PMID 12345678"]) and G3Q._present(0.5) and G3Q._present(True)


# ───────────────────────────── G3 ─────────────────────────────


@pytest.mark.parametrize("o", ["p0_source", "dropout_source"])
def test_g3_auto_08_doi_nguon_that_cho_tham_so_dang_dung(tmp_path, o):
    r = B3._evaluate(tmp_path, meta=B3._full_meta(**{o: "chưa có nguồn"}))
    dong = B3._row(r, "G3-AUTO-08")
    assert dong["status"] == "REVIEW" and "thiếu nguồn" in dong["evidence"]


def test_g3_auto_08_van_dat_khi_co_nguon(tmp_path):
    assert B3._row(B3._evaluate(tmp_path), "G3-AUTO-08")["status"] == "PASS"
    r = B3._evaluate(tmp_path, meta=B3._full_meta(dropout_source="Quy ước 20% khi chưa có số liệu tại chỗ"))
    assert B3._row(r, "G3-AUTO-08")["status"] == "PASS"


def test_g3_auto_11_bien_minh_bien_khong_thua_kem_phai_la_bien_minh(tmp_path):
    cp = B3._checkpoint(hypothesis_type="non_inferiority", margin=0.10, outcome_direction="higher_better")
    r = B3._evaluate(tmp_path, checkpoint=cp,
                     meta=B3._full_meta(**{**B3._NI_FDA, "margin_justification": "chưa có thông tin"}))
    dong = B3._row(r, "G3-AUTO-11")
    assert dong["status"] == "REVIEW" and "BIỆN MINH" in dong["evidence"]


def test_g3_auto_13_giai_trinh_thieu_luc_phai_la_giai_trinh(tmp_path):
    cp = B3._checkpoint(confirmed_n=300)
    for o, trang_thai in (("sẽ bổ sung sau", "REVIEW"), ("Nghiên cứu thí điểm", "PASS")):
        r = B3._evaluate(tmp_path, checkpoint=cp, meta=B3._full_meta(underpowered_acceptance_justification=o))
        assert B3._row(r, "G3-AUTO-13")["status"] == trang_thai, o


@pytest.mark.parametrize("ghim,trang_thai", [({"hypothesis_type": "chưa chốt"}, "BLOCK"),
                                             ({"effect_type": "TBD"}, "REVIEW"), ({"sd": "chưa rõ"}, "REVIEW")])
def test_ban_ghim_ghi_chu_gi_cung_van_bi_so_voi_ban_tinh(tmp_path, ghim, trang_thai):
    """Siết ô nguồn không được nới phép so: bản ghim «chưa chốt» mà máy đã tính thì vẫn là lệch."""
    dong = B3._row(B3._evaluate(tmp_path, meta=B3._full_meta(**ghim)), "G3-AUTO-18")
    assert dong["status"] == trang_thai and "ghim" in dong["evidence"]


def test_ket_cuc_g1_ghi_chua_chot_van_bi_so_voi_ket_cuc_tinh_co_mau(tmp_path):
    meta = B3._full_meta()
    meta["gate_params"]["G1"]["primary_outcome"] = "chưa chốt"
    dong = B3._row(B3._evaluate(tmp_path, meta=meta), "G3-HUMAN-04")
    assert dong["status"] == "REVIEW" and "khác kết cục chính" in dong["evidence"]


# ───────────────────────────── G4 ─────────────────────────────


@pytest.mark.parametrize("o", ["margin_source", "margin_justification"])
def test_g4_auto_09_nguon_va_bien_minh_bien_phai_that(o):
    du = {"margin_source": "PMID:12345678", "margin_justification": "MCID đã công bố"}
    cp = B4._g3_checkpoint(hypothesis_type="non_inferiority", margin=0.1)
    dat = B4._evaluate(g3_checkpoint=cp, meta=B4._meta(g3_overrides=du))
    thieu = B4._evaluate(g3_checkpoint=cp, meta=B4._meta(g3_overrides={**du, o: "chưa có thông tin"}))
    assert B4._row(dat, "G4-AUTO-09")["status"] == "PASS"
    assert B4._row(thieu, "G4-AUTO-09")["status"] == "REVIEW"


def test_g4_auto_14_giai_trinh_hen_lam_sau_khong_phai_giai_trinh():
    cp = B4._g3_checkpoint(n_adjusted=453, confirmed_n=300)
    sap = B4._filled_comparative_sap(n_adjusted=300, n_statistical_min=453)
    for o, trang_thai in (("sẽ bổ sung sau", "REVIEW"), ("Giới hạn nguồn lực", "PASS")):
        r = B4._evaluate(artifact_text=sap, g3_checkpoint=cp,
                         meta=B4._meta(g3_overrides={"underpowered_acceptance_justification": o}))
        assert B4._row(r, "G4-AUTO-14")["status"] == trang_thai, o


def test_g4_auto_15_estimand_ghi_chua_xac_dinh_la_chua_khai():
    est = {**B4._ESTIMAND, "intercurrent_events_strategy": "chưa xác định"}
    sap = B4._filled_comparative_sap(estimand=est)  # kế hoạch phân tích chép đúng chữ của G1, nên chỉ ô G1 là thiếu
    dong = B4._row(B4._evaluate(artifact_text=sap, dac_ta={"estimand": est}), "G4-AUTO-15")
    assert dong["status"] == "REVIEW" and "G1 chưa khai đủ estimand (intercurrent_events_strategy)" in dong["evidence"]
