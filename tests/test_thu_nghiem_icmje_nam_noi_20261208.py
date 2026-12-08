"""Định nghĩa thử nghiệm lâm sàng theo ICMJE nối vào G8 và bốn công cụ (08/12/2026, nối tiếp khoá hệ G9).

Vì sao có: G9-HUMAN-05 đã đọc MỘT nguồn `bien_the_thiet_ke.la_thu_nghiem_lam_sang` (PR khoá hệ G9), nhưng năm nơi
khác vẫn so cứng mã «rct» (hoặc {rct, non_randomized}):
  - G8 G8-AUTO-07/08: thử nghiệm một nhánh, can thiệp có nhóm chứng không ngẫu nhiên (mã chuỗi «cohort») và mã
    «non_randomized» không bị đòi đăng ký lẫn tuyên bố chia sẻ dữ liệu (ICMJE §III.L.1, §III.L.3);
  - đối chiếu xuyên cổng (TRDS 15) báo LỆCH CỨNG GIẢ khi bản đăng ký khai đúng «Interventional»;
  - run_pipeline (K2) suy lại giá trị mong đợi từ mã trần — cùng lệch giả;
  - tám nguyên tắc đề cương (`_can_thiep`) bỏ các đòi hỏi của thử nghiệm can thiệp;
  - hồ sơ sau chấp thuận kết luận «không phải thử nghiệm» chỉ vì mã chuỗi là «cohort».
Thêm: `placeholder_contract` bỏ lọt chữ giữ chỗ bỏ dấu chữ thường «[can xac nhan]».

Mọi ca dùng đề tài tổng hợp (không PII, không khoá thật). Mỗi mục `TN5-*` của `config/dot_bien_dinh_ky.json` khai tệp
này làm test bắt. Cần bác sĩ kiểm chứng.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Dict, Optional

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
TOOLS_DIR = REPO_ROOT / "tools"
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import bien_the_thiet_ke as BT  # noqa: E402
import g8_quality_gate as G8Q  # noqa: E402
import ho_so_sau_chap_thuan as HS  # noqa: E402
import nhat_quan_xuyen_cong as NQ  # noqa: E402
import placeholder_contract as PC  # noqa: E402
import run_pipeline as RP  # noqa: E402
import tam_nguyen_tac_de_cuong as TN  # noqa: E402

from tests.test_g8_quality_gate import _evaluate, _meta, _row  # noqa: E402

STUDY = "PYTEST-TN5"


def _m(ma_chuoi: Optional[str] = "cohort", bien_the: Optional[str] = None,
       g8: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """study_meta tối thiểu: thiết kế G1, biến thể (nếu có), khai G8 (nếu có)."""
    g1: Dict[str, Any] = {}
    if ma_chuoi:
        g1["design"] = ma_chuoi
    if bien_the:
        g1[BT.KHOA_G1] = {"ma": bien_the}
    gp: Dict[str, Any] = {"G1": g1}
    if g8 is not None:
        gp["G8"] = g8
    return {"gate_params": gp}


# ───────────────────────────────────────────────────────────── 1) nguồn chung `la_can_thiep`
@pytest.mark.parametrize("meta, ma_chuoi, mong, cum", [
    (_m("cohort", "single_arm"), "cohort", True, "single_arm"),
    (_m("cohort", "quasi_experimental"), "cohort", True, "quasi_experimental"),
    (_m("rct"), "rct", True, "rct"),
    (_m("non_randomized"), "non_randomized", True, "non_randomized"),
    (_m("non_randomized"), None, True, "non_randomized"),  # vắng mã ⇒ đọc G1.design
    (_m("cohort", g8={"interventional": True}), "cohort", True, "PI khai gate_params.G8.interventional"),
    (_m("cohort", g8={"interventional": "true"}), "cohort", False, ""),  # chỉ nhận bool True
    (_m("cohort", "before_after"), "cohort", False, ""),
    (_m("cohort", "interrupted_time_series"), "cohort", False, ""),
    (_m("cohort"), "cohort", False, ""),
    (None, "cohort", False, ""),
])
def test_la_can_thiep_mot_nguon(meta, ma_chuoi, mong, cum):
    co, ly = BT.la_can_thiep(meta, ma_chuoi)
    assert co is mong, (meta, ma_chuoi, ly)
    assert cum in ly


def test_la_can_thiep_bien_the_dung_truoc_loi_khai_g8():
    """Có cả biến thể lẫn lời khai G8 ⇒ lý do nêu biến thể (nguồn cụ thể hơn)."""
    co, ly = BT.la_can_thiep(_m("cohort", "single_arm", g8={"interventional": True}), "cohort")
    assert co and "single_arm" in ly


# ───────────────────────────────────────────────────────────── 2) G8 — đăng ký + chia sẻ dữ liệu
_G8_KHONG_DANG_KY: Dict[str, Any] = {}


@pytest.mark.parametrize("ma, meta, muc", [
    ("cohort", _m("cohort", "single_arm"), "REVIEW"),
    ("cohort", _m("cohort", "quasi_experimental"), "REVIEW"),
    ("non_randomized", None, "REVIEW"),
    ("cohort", _m("cohort", "before_after"), "PASS"),
    ("cohort", _m("cohort"), "PASS"),
    ("cohort", None, "PASS"),
])
def test_g8_dang_ky_theo_dinh_nghia_icmje(ma, meta, muc):
    st, van_de = G8Q.registration_issues(ma, _G8_KHONG_DANG_KY, {}, None, meta=meta)
    assert st == muc, (ma, meta, van_de)
    if muc == "REVIEW":
        assert any("thiếu mã đăng ký hợp lệ" in v for v in van_de), van_de


@pytest.mark.parametrize("ma, meta, muc", [
    ("cohort", _m("cohort", "single_arm"), "REVIEW"),
    ("non_randomized", None, "REVIEW"),
    ("cohort", _m("cohort", "before_after"), "PASS"),
    ("cohort", None, "PASS"),
])
def test_g8_chia_se_du_lieu_theo_dinh_nghia_icmje(ma, meta, muc):
    st, van_de = G8Q.data_sharing_issues(ma, _G8_KHONG_DANG_KY, meta=meta)
    assert st == muc, (ma, meta, van_de)
    if muc == "REVIEW":
        assert any("thiếu tuyên bố chia sẻ dữ liệu" in v for v in van_de), van_de


def _meta_g8_mot_nhanh(bien_the: Optional[str]) -> Dict[str, Any]:
    """Meta đủ của fixture G8 nhưng BỎ khai đăng ký/chia sẻ/interventional; thêm biến thể G1."""
    meta = _meta(interventional=None, registration_id=None, registration_date=None, first_enrolment_date=None,
                 data_sharing_statement=None)
    g1: Dict[str, Any] = {"design": "cohort"}
    if bien_the:
        g1[BT.KHOA_G1] = {"ma": bien_the}
    meta["gate_params"]["G1"] = g1
    return meta


def test_g8_cong_thu_nghiem_mot_nhanh_bi_doi_dang_ky_va_chia_se():
    """Mức cổng: evaluate_g8_quality PHẢI chuyền meta xuống hai hàm — bỏ thì thử nghiệm một nhánh lọt qua."""
    bao_cao = _evaluate(design_code="cohort", meta=_meta_g8_mot_nhanh("single_arm"))
    assert _row(bao_cao, "G8-AUTO-07")["status"] == "REVIEW", _row(bao_cao, "G8-AUTO-07")
    assert _row(bao_cao, "G8-AUTO-08")["status"] == "REVIEW", _row(bao_cao, "G8-AUTO-08")


def test_g8_cong_thuan_tap_khong_bi_doi():
    bao_cao = _evaluate(design_code="cohort", meta=_meta_g8_mot_nhanh(None))
    assert _row(bao_cao, "G8-AUTO-07")["status"] == "PASS", _row(bao_cao, "G8-AUTO-07")
    assert _row(bao_cao, "G8-AUTO-08")["status"] == "PASS", _row(bao_cao, "G8-AUTO-08")


# ───────────────────────────────────────────────────────────── 3) đối chiếu xuyên cổng TRDS 15
def _ghi(p: Path, v: Any) -> None:
    p.write_text(v if isinstance(v, str) else json.dumps(v, ensure_ascii=False), encoding="utf-8", newline="\n")


def _de_tai(tmp_path: Path, *, thiet_ke: str = "cohort", bien_the: Optional[str] = None,
            g8: Optional[Dict[str, Any]] = None, loai_trds: str = "Interventional") -> Path:
    out = tmp_path / "exports" / STUDY
    out.mkdir(parents=True)
    kc = "Tỷ lệ đạt đích HbA1c sau 6 tháng (biến DatDich_6T)"
    g1: Dict[str, Any] = {"design": thiet_ke, "primary_outcome": {"name": kc}}
    if bien_the:
        g1[BT.KHOA_G1] = {"ma": bien_the}
    gp: Dict[str, Any] = {"G0": {"primary_outcome": kc}, "G1": g1, "G3": {"confirmed_n": 120}}
    if g8 is not None:
        gp["G8"] = g8
    _ghi(out / "study_meta.json", {"design_code": thiet_ke, "study_kind": "synthetic_test", "gate_params": gp})
    _ghi(out / "G3_checkpoint.json", {"design_code": thiet_ke, "confirmed_n": 120, "alpha": 0.05, "power": 0.8})
    _ghi(out / f"G2_REGISTRATION_DRAFT_{STUDY}.json", {"items": [
        {"number": "15", "label": "Study Type", "value": str({"design": loai_trds})},
        {"number": "17", "label": "Target Sample Size", "value": "120"}]})
    return out


def _tk(ket: Dict[str, Any]) -> Dict[str, Any]:
    return next(k for k in ket["thong_so"] if k["ma"] == "thiet_ke")


@pytest.mark.parametrize("bien_the, g8", [("single_arm", None), ("quasi_experimental", None),
                                          (None, {"interventional": True})])
def test_doi_chieu_thu_nghiem_tren_cohort_khai_interventional_la_khop(tmp_path, bien_the, g8):
    tk = _tk(NQ.doi_chieu(_de_tai(tmp_path, bien_the=bien_the, g8=g8), STUDY))
    assert tk["muc"] == NQ.MUC_KHOP, tk
    assert tk["mong_doi_dang_ky"] == {"cohort": "interventional"}, tk


def test_doi_chieu_thuan_tap_khai_interventional_van_lech_cung_va_chi_loi_ra(tmp_path):
    tk = _tk(NQ.doi_chieu(_de_tai(tmp_path), STUDY))
    assert tk["muc"] == NQ.MUC_LECH_CUNG, tk
    assert "sửa bản đăng ký G2" in tk["ghi_chu"] and "gate_params.G8.interventional = true" in tk["ghi_chu"], tk
    assert tk["mong_doi_dang_ky"] == {"cohort": "observational"}, tk


def test_doi_chieu_thu_nghiem_mot_nhanh_khai_observational_la_lech_cung(tmp_path):
    tk = _tk(NQ.doi_chieu(_de_tai(tmp_path, bien_the="single_arm", loai_trds="Observational"), STUDY))
    assert tk["muc"] == NQ.MUC_LECH_CUNG, tk
    # mong đợi Interventional ⇒ chỉ một lối ra: sửa đăng ký (không gợi ý khai interventional)
    assert "gate_params.G8.interventional" not in tk["ghi_chu"], tk


@pytest.mark.parametrize("tk, meta, mong", [
    ("rct", None, "interventional"),
    ("non_randomized", None, "interventional"),
    ("cohort", None, "observational"),
    ("cohort", _m("cohort", "single_arm"), "interventional"),
    ("cohort", _m("cohort", g8={"interventional": True}), "interventional"),
    ("cohort", _m("cohort", "before_after"), "observational"),
    ("diagnostic", None, None),
    ("diagnostic", _m("diagnostic", g8={"interventional": True}), "interventional"),
])
def test_loai_dang_ky_mong_doi(tk, meta, mong):
    assert NQ.loai_dang_ky_mong_doi(tk, meta) == mong


# ───────────────────────────────────────────────────────────── 4) run_pipeline K2 — tập nguồn con
_NGUON_CON = [{"cong": "G1", "noi": "study_meta.gate_params.G1.design", "gia_tri": "cohort"},
              {"cong": "G2", "noi": "đăng ký TRDS mục 15 (Study Type)", "gia_tri": "Interventional"}]


@pytest.mark.parametrize("bang, lech", [
    ({"cohort": "interventional"}, False),   # giá trị đã đọc biến thể ⇒ không lệch
    ({"cohort": "observational"}, True),
    (None, True),                            # thiếu bảng ⇒ suy từ mã trần (đường cũ)
    ({"rct": "interventional"}, True),       # mã không có trong bảng ⇒ suy từ mã trần
])
def test_con_lech_trong_dung_bang_mong_doi_theo_ma(bang, lech):
    k: Dict[str, Any] = {"ma": "thiet_ke", "nguon": _NGUON_CON + [{"cong": "G3", "noi": "G3_checkpoint.design_code",
                                                                   "gia_tri": "cohort"}]}
    if bang is not None:
        k["mong_doi_dang_ky"] = bang
    assert RP._con_lech_trong(k, _NGUON_CON) is lech


def test_con_lech_trong_dung_ket_qua_doi_chieu_that(tmp_path):
    """Đầu cuối: bảng do doi_chieu ghi được run_pipeline dùng lại — thử nghiệm một nhánh không bị quy lệch cho G1/G2."""
    tk = _tk(NQ.doi_chieu(_de_tai(tmp_path, bien_the="single_arm"), STUDY))
    assert RP._con_lech_trong(tk, _NGUON_CON) is False


# ───────────────────────────────────────────────────────────── 5) tám nguyên tắc đề cương
@pytest.mark.parametrize("thiet_ke, meta, mong", [
    ("rct", {}, True),
    ("non_randomized", {}, True),
    ("cohort", _m("cohort", "single_arm"), True),
    ("cohort", _m("cohort", "quasi_experimental"), True),
    ("cohort", _m("cohort", g8={"interventional": True}), True),
    ("cohort", _m("cohort", "before_after"), False),
    ("cohort", {}, False),
    ("cross_sectional", {}, False),
])
def test_tam_nguyen_tac_can_thiep(thiet_ke, meta, mong):
    assert TN._can_thiep(SimpleNamespace(thiet_ke=thiet_ke, meta=meta)) is mong


# ───────────────────────────────────────────────────────────── 6) hồ sơ sau chấp thuận
@pytest.mark.parametrize("meta, mong, cum", [
    (_m("cohort", "single_arm"), None, "Phụ lục 11"),
    (_m("cohort", g8={"interventional": True}), None, "Phụ lục 11"),
    (_m("cohort"), False, "không có can thiệp"),
    (_m("cohort", "before_after"), False, "không có can thiệp"),
])
def test_ho_so_khong_ket_luan_khong_phai_thu_nghiem_khi_co_can_thiep(meta, mong, cum):
    kq, ly = HS.pham_vi_thu_nghiem(SimpleNamespace(meta=meta, thiet_ke_ma="cohort"))
    assert kq is mong, (kq, ly)
    assert cum in ly


# ───────────────────────────────────────────────────────────── 7) chữ giữ chỗ bỏ dấu chữ thường
@pytest.mark.parametrize("gia_tri", ["[can xac nhan]", "[can bo sung]", "[CAN dien]", "[can_pi]", "[Can ghi]",
                                     "[can nhap]", "[can kiem tra]", "[can cap nhat]", "[can chu nhiem xac nhan]",
                                     "[can bac si duyet]", "[can thong ke vien]"])
def test_giu_cho_bo_dau_chu_thuong_khong_tinh_da_dien(gia_tri):
    assert PC.co_noi_dung_that(gia_tri) is False, gia_tri
    assert PC.co_o_trong(f"Ngày đăng ký: {gia_tri}"), gia_tri


@pytest.mark.parametrize("gia_tri", ["[can thiệp]", "[Canxi]", "IPD [can be shared upon request]",
                                     "[cancer registry]", "[can pin]"])
def test_noi_dung_that_co_chu_can_khong_bi_bat(gia_tri):
    assert PC.co_noi_dung_that(gia_tri) is True, gia_tri
