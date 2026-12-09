# -*- coding: utf-8 -*-
"""G4-AUTO-04 phát «CHỜ NGƯỜI (vai):» khi phần còn thiếu CHỈ là ô gửi đích danh người trên dòng biến cố hiếm.

Đo trên C1a (30/11/2026): SAP §5 đã nhắc EPV, dòng «Biến cố hiếm» ghi Firth (lựa chọn đã có ở §2) và đúng một ô
«[CẦN THỐNG KÊ VIÊN CHỌN — KTC bootstrap theo cụm | KTC hợp lý có phạt không hiệu chỉnh cụm …]». Bộ chấm vẫn ghi bằng
chứng không tiền tố ⇒ `hoi_dong_cong.trach_nhiem` xếp G4-AUTO-04 vào «AGENT_CON_VIEC» và `buoc_dang_mo` báo «chỗ DUY
NHẤT được sửa lúc này» là G4 — giao agent một lựa chọn agent không được điền. Cùng khuôn đã có cho G4-AUTO-10
(10/10/2026).
Trạng thái tiêu chí KHÔNG đổi (vẫn REVIEW — cổng vẫn chưa khoá); chỉ đổi bên chịu trách nhiệm. Không gọi mạng.
Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
for _p in (str(REPO_ROOT / "tools"), str(REPO_ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import cong_song as CS  # noqa: E402
import g4_quality_gate as G4Q  # noqa: E402
import hoi_dong_cong as HD  # noqa: E402

NHAN = G4Q.NHAN_BIEN_CO_HIEM
#: dòng đúng dáng C1a 30/11 — Firth đã chọn + ô thống kê viên chọn cách tính gom cụm
DONG_C1A = (f"- **{NHAN}:** hồi quy logistic Firth (logistf), KTC hợp lý có phạt — áp cho mọi phân tích nhị phân "
            "của SAP. Hồi quy Firth không có sai số chuẩn theo cụm; cách tính đến gom cụm khi dùng Firth: "
            "[CẦN THỐNG KÊ VIÊN CHỌN — KTC bootstrap theo cụm | KTC hợp lý có phạt không hiệu chỉnh cụm, "
            "báo kèm hiệu ứng thiết kế]  ")


#: 08/12/2026 — SAP quan sát phải nêu chiến lược kiểm soát nhiễu (G4-AUTO-04, Hiemstra 2019 PMID 31818263): fixture
#: §5 tối thiểu thêm lời khai để vẫn là SAP hợp lệ (sửa fixture, không nới assertion).
_NHIEU = "- Biến gây nhiễu chọn trước theo DAG (nguyên nhân của phơi nhiễm hoặc kết cục)\n"


def _auto04(dong5: str, co_epv: bool = True, ky: bool = False) -> dict:
    epv = "- EPV ≈ 20; VIF < 5\n" + _NHIEU if co_epv else "- Chọn biến theo DAG\n"
    text = ("### §4 PHÂN TÍCH CHÍNH\n- **Phương pháp:** Hồi quy logistic → OR\n\n### §5 PHÂN TÍCH ĐA BIẾN\n"
            f"{epv}{dong5}\n\n### §6 DỮ LIỆU THIẾU\n")
    bao = G4Q.evaluate_g4_quality(study="S", checkpoint={"design_code": "cohort"}, artifact_text=text,
                                  g3_checkpoint={"design_code": "cohort"}, g1_checkpoint={}, meta={}, ledger_signed=ky,
                                  ledger_reason="", signature_scope=None, role_key_available=False, cross_gate_refs={})
    return next(c for c in bao["automatic_criteria"] if c["id"] == "G4-AUTO-04")


@pytest.mark.parametrize("dong", [DONG_C1A, G4Q.DONG_KHUON_BIEN_CO_HIEM], ids=["c1a", "dong_khuon"])
def test_chi_con_o_thong_ke_vien_la_cho_nguoi(dong):
    c = _auto04(dong)
    assert c["status"] == "REVIEW", "trạng thái tiêu chí không đổi — cổng vẫn chưa khoá"
    assert c["evidence"].startswith("CHỜ NGƯỜI (STATISTICIAN): "), c["evidence"]
    m = HD._CHO_NGUOI.match(c["evidence"])
    assert m and m.group(1).strip() == "STATISTICIAN"


@pytest.mark.parametrize("dong,ly_do", [
    (f"- **{NHAN}:** [CẦN BỔ SUNG]", "ô chung — việc agent"),
    (f"- **{NHAN}:** [CẦN THỐNG KÊ VIÊN CHỌN — Firth | mô tả]; mã ___", "còn ô họ khác"),
    (f"- **{NHAN}:** [CẦN THỐNG KÊ VIÊN CHỌN — Firth | mô tả]; [CẦN CHỦ NHIỆM XÁC NHẬN]", "hai vai khác nhau"),
    ("", "thiếu dòng — agent khôi phục khuôn"),
    (f"- **{NHAN}:** Đã xác định trong đề cương (tổng hợp)", "dòng không nêu phương pháp — agent sửa"),
])
def test_con_viec_agent_khong_duoc_goi_la_cho_nguoi(dong, ly_do):
    c = _auto04(dong)
    assert c["status"] == "REVIEW"
    assert not c["evidence"].startswith("CHỜ NGƯỜI"), ly_do


def test_thieu_epv_van_la_viec_agent_du_dong_chi_con_o_thong_ke_vien():
    c = _auto04(DONG_C1A, co_epv=False)
    assert c["status"] == "REVIEW" and not c["evidence"].startswith("CHỜ NGƯỜI"), c["evidence"]


def test_da_khai_du_van_pass_va_sap_da_ky_khong_ha_cap():
    du = f"- **{NHAN}:** {G4Q.BIEN_CO_HIEM['firth'][0]}"
    assert _auto04(du)["status"] == "PASS"
    da_ky = _auto04(DONG_C1A, ky=True)
    assert da_ky["status"] == "PASS" and not da_ky["evidence"].startswith("CHỜ NGƯỜI"), da_ky


def test_vai_o_bien_co_hiem_doc_dung_dong():
    assert G4Q._vai_o_bien_co_hiem(G4Q.phuong_phap_bien_co_hiem_sap(DONG_C1A)) == "STATISTICIAN"
    assert G4Q._vai_o_bien_co_hiem({"o_trong": False, "dong": DONG_C1A}) is None
    assert G4Q._vai_o_bien_co_hiem({"o_trong": True, "dong": f"- **{NHAN}:** [cần bổ sung]"}) is None


def test_trach_nhiem_xep_g4_auto04_vao_cho_nguoi(monkeypatch, tmp_path):
    """Nối dây tới bảng trách nhiệm: bằng chứng của bộ chấm thật ⇒ AGENT_XONG_CHO_NGUOI, không còn «agent còn việc»."""
    c = _auto04(DONG_C1A)
    bao = {"automatic_criteria": [{**c, "status": "REVIEW"}]}
    monkeypatch.setattr(CS, "trang_thai_song", lambda *a, **k: {"status": "DRAFT_X", "nguon": "song", "bao_cao": bao})
    kq = HD.trach_nhiem("S-G4-BCH", "G4", tmp_path)
    assert not any(m["id"] == "G4-AUTO-04" for m in kq["agent_con_viec"]), kq["agent_con_viec"]
    m = next(x for x in kq["cho_nguoi"] if x["id"] == "G4-AUTO-04")
    assert m["vai"] == "STATISTICIAN"
