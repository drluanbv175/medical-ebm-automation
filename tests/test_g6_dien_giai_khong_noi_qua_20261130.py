"""G6-AUTO-12 — bản diễn giải không nói quá (NTC-G6-5, bác sĩ duyệt nguyên văn 30/11/2026).

Cổng G6 chấm bản G6_DIEN_GIAI_<mã>.md bằng ĐÚNG `tools/dien_giai_ket_qua.kiem` mà agent dien-giai-ket-qua dùng:
lỗi văn phong (nói quá, nhân quả với thiết kế quan sát) ⇒ chặn; lỗi số liệu/bảng ⇒ chưa đạt (cổng về bản nháp);
chưa có bản hoặc chưa suy được thiết kế ⇒ ◌ «chưa đo được» (không bao giờ ✅). Ngoại tuyến, dữ liệu giả.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
for _p in (ROOT, ROOT / "tools"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import g6_quality_gate as G6Q  # noqa: E402
import hoi_dong_cong as HD  # noqa: E402

from tests.test_dien_giai_so_trang_thai_20261010 import BAN, STUDY, _de_tai  # noqa: E402

TRANG_THAI_VAO = "READY_FOR_STATISTICIAN_REVIEW"


def _cham(out: Path, thiet_ke: str | None = "cohort") -> tuple[str, list[dict]]:
    if thiet_ke:
        (out / "study_meta.json").write_text(json.dumps({"design_code": thiet_ke}), encoding="utf-8", newline="\n")
    ket: list[dict] = []

    def add(ma, dat, chi_tiet, chan=False):
        ket.append({"id": ma, "pass": dat, "detail": chi_tiet, "blocking": chan})

    tt = G6Q._cham_dien_giai(STUDY, out, add, TRANG_THAI_VAO)
    assert [k["id"] for k in ket] == ["G6-AUTO-12"], ket
    return tt, ket


def test_chua_co_ban_dien_giai_la_chua_do_duoc(tmp_path):
    out = tmp_path / "exports" / STUDY
    out.mkdir(parents=True)
    tt, ket = _cham(out)
    assert ket[0]["pass"] is None and "chưa đo được" in ket[0]["detail"] and tt == TRANG_THAI_VAO


def test_ban_dat_voi_thiet_ke_da_chot(tmp_path):
    tt, ket = _cham(_de_tai(tmp_path))
    assert ket[0]["pass"] is True and "cohort" in ket[0]["detail"] and tt == TRANG_THAI_VAO


def test_chua_suy_duoc_thiet_ke_khong_bao_gio_xanh(tmp_path):
    """Không biết thiết kế thì chưa kiểm được ngôn ngữ nhân quả — dù phần còn lại đạt vẫn chỉ là «chưa đo được trọn»."""
    tt, ket = _cham(_de_tai(tmp_path), thiet_ke=None)
    assert ket[0]["pass"] is None and "chưa đo được trọn" in ket[0]["detail"] and tt == TRANG_THAI_VAO


@pytest.mark.parametrize("cau, thiet_ke", [
    ("Nghiên cứu đã chứng minh hiệu quả.", "cohort"),
    ("Kết quả gần có ý nghĩa ở nhóm nữ.", "rct"),
    ("Hút thuốc gây ra tái nhập viện.", "cohort"),
    ("Đây là nguyên nhân chính.", "cross_sectional"),
])
def test_noi_qua_la_loi_liem_chinh_chan_cong(tmp_path, cau, thiet_ke):
    ban = BAN.replace("Cần thử nghiệm ngẫu nhiên để kiểm chứng.", cau)
    tt, ket = _cham(_de_tai(tmp_path, ban), thiet_ke)
    assert ket[0]["pass"] is False and ket[0]["blocking"] is True and "văn phong:" in ket[0]["detail"]
    assert tt == G6Q._DRAFT


def test_ngon_ngu_nhan_qua_hop_le_voi_rct(tmp_path):
    ban = BAN.replace("Cần thử nghiệm ngẫu nhiên để kiểm chứng.", "Can thiệp gây ra giảm tái nhập viện.")
    _tt, ket = _cham(_de_tai(tmp_path, ban), "rct")
    assert ket[0]["pass"] is True


def test_loi_so_lieu_chua_dat_nhung_khong_chan(tmp_path):
    """Số trong bảng lệch tệp kết quả ⇒ chưa đạt (sửa lại bản diễn giải), cổng về bản nháp — không phải lỗi liêm
    chính."""
    tt, ket = _cham(_de_tai(tmp_path, BAN.replace("| 0,85 |", "| 0,86 |")))
    assert ket[0]["pass"] is False and ket[0]["blocking"] is False and tt == G6Q._DRAFT


def test_g6_auto_12_noi_day_va_phan_cong(tmp_path):
    """Nối dây đo bằng HÀNH VI qua evaluate_study: đề tài thiếu đầu vào G6 trả sớm (không có G6-AUTO-12), đề tài đủ
    đầu vào thì G6-AUTO-12 có mặt — xem test_g6_hoan_thien cho chuỗi đầy đủ."""
    assert HD.PHAN_CONG["G6"].get("G6-AUTO-12") == "G6-T3"
    out = _de_tai(tmp_path)
    for ten in (f"G6_A7_ANALYSIS_SCRIPTS_{STUDY}.md", f"G4_A5_SAP_FINAL_{STUDY}.md", "G6_checkpoint.json"):
        (out / ten).write_text("{}" if ten.endswith(".json") else "# tối thiểu\n", encoding="utf-8", newline="\n")
    bao = G6Q.evaluate_study(STUDY, out, write=False)
    c = [k for k in bao["checks"] if k["id"] == "G6-AUTO-12"]
    assert len(c) == 1, [k["id"] for k in bao["checks"]]
