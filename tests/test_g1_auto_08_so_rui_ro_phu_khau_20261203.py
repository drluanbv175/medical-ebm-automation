"""G1-AUTO-08 — sổ rủi ro G1 phải phủ khâu phân tích số liệu và khâu khống chế sai lệch (03/12/2026).

Sự cố gốc (CAPA-20261203-01, btm-dtd2-ngoai-tru-BVQY175): sổ rủi ro G1 có 9 dòng, toàn rủi ro triển khai, thiếu hẳn
rủi ro của khâu phân tích số liệu và khâu sai lệch. Vậy mà G1 vẫn PASS_G1_CONFIRMED và được khoá, vì bộ chấm chỉ kiểm
HÌNH THỨC sổ (G1-AUTO-05: đủ các phần). Ma trận 8 nguyên tắc đã đo được lỗ hổng (TN-QC-10 ⚪), nhưng phép đo đó không
nằm trên đường quyết định của cổng.

Các chốt dưới đây khoá bốn điều:
  (1) cổng và ma trận dùng CHUNG MỘT bảng nhận diện khâu (`so_rui_ro.KHAU_RUI_RO`), không có hai bản lệch nhau;
  (2) sổ chưa khai ⇒ REVIEW, không bao giờ PASS: chưa chứng minh được ≠ đạt;
  (3) thiếu khâu nào thì báo đúng tên khâu đó, và G1 không thể PASS_G1_CONFIRMED;
  (4) phủ đủ hai khâu ⇒ PASS, bằng chứng liệt kê mã rủi ro của từng khâu.
"""

from __future__ import annotations

import sys
import unicodedata
from pathlib import Path

import pytest

TOOLS_DIR = Path(__file__).resolve().parent.parent / "tools"
TESTS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS_DIR))
sys.path.insert(0, str(TESTS_DIR))

import g1_quality_gate as G1Q  # noqa: E402
import hoi_dong_cong as HD  # noqa: E402
import so_rui_ro as RR  # noqa: E402
import tam_nguyen_tac_de_cuong as TN  # noqa: E402
import test_g1_quality_gate as T  # noqa: E402 — dùng lại đồ gá ca G1 đầy đủ


def _dong(i: str, loai: str, rui_ro: str) -> dict:
    return {"id": i, "loai": loai, "rui_ro": rui_ro, "xac_suat": "Trung bình", "tac_dong": "Trung bình",
            "giam_thieu": "Biện pháp giảm thiểu", "capa": "Hành động khắc phục", "chu_nhan": "Chủ nhiệm đề tài",
            "trang_thai": "Mở"}


# Sổ 9 dòng toàn rủi ro TRIỂN KHAI — đúng dạng sổ BTM trước CAPA-20261203-01.
SO_TRIEN_KHAI = [
    _dong("R1", "Dữ liệu", "eHospital không lập được danh sách khung mẫu"),
    _dong("R2", "Tuyển mẫu", "Không đủ hồ sơ đạt tiêu chuẩn chọn"),
    _dong("R3", "Đạo đức", "Hội đồng chậm phê duyệt"),
    _dong("R4", "Nhân lực", "Người trích xuất nghỉ giữa chừng"),
    _dong("R5", "Bảo mật", "Lộ mã người bệnh khi chép tệp"),
    _dong("R6", "Tiến độ", "Chậm mốc nộp đề cương"),
    _dong("R7", "Kinh phí", "Vượt dự toán in ấn"),
    _dong("R8", "Công cụ", "Phần mềm thống kê hết bản quyền"),
    _dong("R9", "Trích dẫn", "Nguồn bị rút sau khi nộp"),
]
DONG_SAP = _dong("R12", "Phân tích số liệu", "Dữ liệu thiếu không ngẫu nhiên ở biến giải thích")
DONG_SAI_LECH = _dong("R10", "Sai lệch", "Sai lệch chọn do chỉ lấy người còn theo dõi")


def _hang(report: dict) -> dict:
    return next(r for r in report["automatic_criteria"] if r["id"] == "G1-AUTO-08")


def _bao_cao(tmp_path: Path, so) -> dict:
    meta = T._confirmed_meta()
    if so is None:
        meta["gate_params"]["G1"].pop("risk_register", None)  # sổ CHƯA KHAI (khoá vắng hẳn)
    else:
        meta["gate_params"]["G1"]["risk_register"] = so
    meta = T._chot_g1(meta, T._design())
    return T._evaluate(T._build_case(tmp_path, meta=meta))


# ─────────────────────────────────────────────────────────── (1) MỘT bảng nhận diện khâu
def test_cong_va_ma_tran_dung_chung_mot_bang_khau():
    assert TN._KHAU_RUI_RO is RR.KHAU_RUI_RO
    phan = [p for p, _m, _k in RR.KHAU_RUI_RO]
    assert len(phan) == len(set(phan))
    assert set(RR.KHAU_BAT_BUOC_G1) <= set(phan)
    assert RR.KHAU_BAT_BUOC_G1 == ("sap", "sailech")
    assert RR.ten_khau("sap") == "phân tích số liệu" and RR.ten_khau("sailech") == "khống chế sai lệch"


def test_phan_cong_hoi_dong_giao_tieu_chi_cho_ke_hoach_trien_khai():
    assert HD.PHAN_CONG["G1"]["G1-AUTO-08"] == "G1-T3"


# ─────────────────────────────────────────────────────────── hàm nhận diện (thuần)
@pytest.mark.parametrize("so,thieu", [
    (None, ["sap", "sailech"]),
    ([], ["sap", "sailech"]),
    ("không phải danh sách", ["sap", "sailech"]),
    (SO_TRIEN_KHAI, ["sap", "sailech"]),
    (SO_TRIEN_KHAI + [DONG_SAP], ["sailech"]),
    (SO_TRIEN_KHAI + [DONG_SAI_LECH], ["sap"]),
    (SO_TRIEN_KHAI + [DONG_SAP, DONG_SAI_LECH], []),
])
def test_khau_g1_con_thieu(so, thieu):
    assert RR.khau_g1_con_thieu(so) == thieu


def test_nhan_dien_khong_phu_thuoc_dang_unicode_va_hoa_thuong():
    nfd = _dong("R20", unicodedata.normalize("NFD", "PHÂN TÍCH"), unicodedata.normalize("NFD", "Báo cáo chọn lọc"))
    assert [r["id"] for r in RR.rui_ro_cua_khau([nfd], "sap")] == ["R20"]
    bias = _dong("R21", "Khác", "Selection BIAS ở nhóm chứng")
    assert [r["id"] for r in RR.rui_ro_cua_khau([bias], "sailech")] == ["R21"]


def test_dong_khong_phai_dict_bi_bo_qua():
    assert RR.rui_ro_cua_khau(["phân tích", 3, None, DONG_SAP], "sap") == [DONG_SAP]


# ─────────────────────────────────────────────────────────── (2)(3)(4) tiêu chí cổng
def test_so_chua_khai_la_review_khong_bao_gio_pass(tmp_path):
    rep = _bao_cao(tmp_path, None)
    h = _hang(rep)
    assert h["status"] == "REVIEW"
    assert "chưa khai" in h["evidence"] and "KHUÔN MẶC ĐỊNH" in h["evidence"]
    assert "«phân tích số liệu»" in h["evidence"] and "«khống chế sai lệch»" in h["evidence"]
    assert rep["status"] == G1Q.STATUS_DRAFT_READY


def test_so_rong_cung_la_review(tmp_path):
    h = _hang(_bao_cao(tmp_path, []))
    assert h["status"] == "REVIEW" and "chưa khai" in h["evidence"]


def test_so_chi_co_rui_ro_trien_khai_bi_chan_dung_ten_khau(tmp_path):
    rep = _bao_cao(tmp_path, SO_TRIEN_KHAI)
    h = _hang(rep)
    assert h["status"] == "REVIEW"
    assert "9 dòng" in h["evidence"]
    assert "«phân tích số liệu»" in h["evidence"] and "«khống chế sai lệch»" in h["evidence"]
    # REVIEW (không BLOCK): lớp máy không «hỏng kỹ thuật», nhưng G1 dừng ở bản nháp chờ sửa — không bao giờ xác nhận.
    assert rep["status"] == G1Q.STATUS_DRAFT_READY
    assert any("risk_register" in a for a in rep["pending_actions"])
    assert "so_khoa mo" in h["action"]


@pytest.mark.parametrize("them,con_thieu,khong_con", [
    ([DONG_SAP], "«khống chế sai lệch»", "«phân tích số liệu»"),
    ([DONG_SAI_LECH], "«phân tích số liệu»", "«khống chế sai lệch»"),
])
def test_thieu_mot_khau_chi_bao_khau_do(tmp_path, them, con_thieu, khong_con):
    h = _hang(_bao_cao(tmp_path, SO_TRIEN_KHAI + them))
    assert h["status"] == "REVIEW"
    assert con_thieu in h["evidence"] and khong_con not in h["evidence"]


def test_phu_du_hai_khau_thi_pass_va_g1_xac_nhan_duoc(tmp_path):
    rep = _bao_cao(tmp_path, SO_TRIEN_KHAI + [DONG_SAP, DONG_SAI_LECH])
    h = _hang(rep)
    assert h["status"] == "PASS"
    assert "«phân tích số liệu»: R12" in h["evidence"] and "«khống chế sai lệch»: R10" in h["evidence"]
    assert rep["automated_checks_passed"] is True
    assert rep["status"] == G1Q.STATUS_CONFIRMED


def test_tieu_chi_luon_co_mat_trong_bao_cao(tmp_path):
    rep = _bao_cao(tmp_path, SO_TRIEN_KHAI)
    assert [r["id"] for r in rep["automatic_criteria"]].count("G1-AUTO-08") == 1


# ─────────────────────────────────────────────────────────── ma trận 8NT vẫn đo đúng sau khi dời bảng
@pytest.mark.parametrize("so,khau_xanh,khau_chua_do", [
    (SO_TRIEN_KHAI, set(), {"sap", "sailech"}),
    (SO_TRIEN_KHAI + [DONG_SAP], {"sap"}, {"sailech"}),
    (SO_TRIEN_KHAI + [DONG_SAP, DONG_SAI_LECH], {"sap", "sailech"}, set()),
])
def test_tn_qc_10_cung_ket_luan_voi_cong_cho_hai_khau_bat_buoc(tmp_path, so, khau_xanh, khau_chua_do):
    """Cùng một sổ: ô TN-QC-10 của ma trận (đo trên đề cương mẫu) và G1-AUTO-08 nói cùng một điều về hai khâu."""
    import test_tam_nguyen_tac_de_cuong_20261122 as G  # noqa: PLC0415 — đồ gá đề cương + ngữ cảnh ma trận

    meta = G._meta()
    meta["gate_params"]["G1"]["risk_register"] = so
    ds = TN.tn_qc_10(G._ctx(tmp_path, G.DE_CUONG, meta))
    o = {k.phan: k.trang_thai for k in ds if k.ma == "TN-QC-10" and k.phan in RR.KHAU_BAT_BUOC_G1}
    assert set(o) == set(RR.KHAU_BAT_BUOC_G1), "đề cương mẫu phải có cả phần phân tích và phần sai lệch"
    assert {p for p, t in o.items() if t == TN.XANH} == khau_xanh
    assert {p for p, t in o.items() if t == TN.CHUA_DO} == khau_chua_do
    assert set(RR.khau_g1_con_thieu(so)) == khau_chua_do
