"""DMP (A6) in nhãn biến ĐẦY ĐỦ — không cắt cụt đơn vị/ngưỡng (08/12/2026, kịch bản chuỗi ca).

Bảng «10 biến đầu» từng cắt `[:45]` và bảng luật kiểm tra cắt `[:70]`: nhãn «Đạt kiểm soát huyết áp ở tuần 12 (< 140/90
mmHg)» thành «… (< 140/90 mm» ⇒ tài liệu nộp hội đồng ghi số đo thiếu đơn vị (K11 chặn đề cương). Nhãn từ điển là định
nghĩa biến, không được rút gọn; chỉ «|» được đổi thành «/» để giữ bảng Markdown.
"""
from __future__ import annotations

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT / "tools") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "tools"))

import run_g5_auto as RG5  # noqa: E402

NHAN_HA = "Đạt kiểm soát huyết áp ở tuần 12 (< 140/90 mmHg)"
NHAN_DAI = ("Huyết áp tâm thu lúc chẩn đoán, trung bình 2 lần đo chuẩn hoá cách nhau 1 phút, đơn vị mmHg "
            "(máy đã hiệu chuẩn)")
# (biến, form, mục, loại trường, nhãn, lựa chọn, ghi chú, xác thực, min, max, bắt buộc, điều kiện hiện)
_ROWS = [
    ("record_id", "f", "", "text", "Mã phiếu", "", "", "", "", "", "y", ""),
    ("kiem_soat_ha", "f", "", "radio", NHAN_HA, "0, Không | 1, Có", "", "", "", "", "y", ""),
    ("ha_tt_vao", "f", "", "text", NHAN_DAI, "", "", "integer", "60", "260", "y", ""),
    ("lydo_khac", "f", "", "text", "Lý do khác | ghi rõ", "", "", "", "", "", "y", ""),
]


def _dmp() -> str:
    return RG5.generate_artifact(study="PYTEST-NHAN-DAY-DU", topic="Kiểm soát huyết áp", design_code="cross_sectional",
                                 n_adjusted=100, n_total=100, n_per_group=0, run_date="2026-12-08", rows=_ROWS,
                                 specialty="generic")


def _dong_bien(phan: str, bien: str) -> str:
    dong = [d for d in phan.splitlines() if d.startswith(f"| `{bien}` |")]
    assert len(dong) == 1, (bien, dong)
    return dong[0]


def test_bang_10_bien_dau_giu_nguyen_nhan_co_don_vi():
    phan2 = _dmp().split("## PHẦN 2", 1)[1].split("## PHẦN 3", 1)[0]
    assert f"| {NHAN_HA} |" in _dong_bien(phan2, "kiem_soat_ha")
    assert f"| {NHAN_DAI} |" in _dong_bien(phan2, "ha_tt_vao"), "nhãn > 45 ký tự phải còn nguyên"
    d = _dong_bien(phan2, "lydo_khac")
    assert "Lý do khác / ghi rõ" in d and d.count("|") == 6, "«|» trong nhãn phải đổi thành «/» để không vỡ bảng"


def test_bang_luat_kiem_tra_giu_nguyen_nhan_dai_hon_70_ky_tu():
    assert len(NHAN_DAI) > 70
    luat, _ = RG5.bang_luat_kiem_tra(_ROWS)
    theo = {r[0]: r for r in luat}
    assert theo["ha_tt_vao"][3].startswith(NHAN_DAI)
    assert theo["kiem_soat_ha"][3].startswith(NHAN_HA)
    phan3 = _dmp().split("## PHẦN 3", 1)[1].split("## PHẦN 4", 1)[0]
    assert NHAN_DAI in _dong_bien(phan3, "ha_tt_vao")


def test_nhan_o_bang_chi_doi_ky_tu_ong():
    assert RG5._nhan_o_bang("a | b") == "a / b"
    assert RG5._nhan_o_bang(NHAN_DAI) == NHAN_DAI
    assert RG5._nhan_o_bang(12) == "12"
