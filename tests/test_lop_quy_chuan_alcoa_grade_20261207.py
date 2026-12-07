"""ALCOA++ và GRADE vào lớp quy chuẩn (07/12/2026 — sổ yêu cầu hoàn thiện YC-19D, việc 4).

Bác sĩ (nguyên văn): «FAIR + ALCOA+ + GRADE (chuẩn dữ liệu và bằng chứng).» Trước 07/12 FAIR đã là mục sổ; ALCOA+ chỉ
nằm trong căn cứ nguyên tắc NTC-G5-2, GRADE chỉ nằm trong mã G7 — chưa chuẩn nào là mục của `config/lop_quy_chuan.json`.

Test khoá điều mà Q4/Q6 một mình không giữ được: xoá ĐỒNG THỜI mục sổ lẫn mục cơ sở chuẩn của cổng thì Q1–Q7 vẫn xanh.
  • sổ có ALCOA-PLUS-EMA-2023 (chỉ G5) và GRADE-2008 (chỉ G7), nguồn chính thức + phiên bản + ngày rà soát có căn cứ;
  • G5 khai ALCOA++ đúng mã tài liệu EMA; phạm vi nêu đủ 10 thuộc tính ALCOA++ và đúng bốn tiêu chí NTC-G5-2;
  • G7 khai GRADE kèm PMID/DOI; mọi hàm/chốt mà phạm vi viện dẫn có thật trong mã sống (AST/chuỗi thi hành);
  • GRADE KHÔNG được gắn G4/G8 khi hai cổng đó chưa có tiêu chí nào đọc GRADE (không tuyên bố phạm vi không có chốt).
Cần bác sĩ kiểm chứng.
"""

from __future__ import annotations

import ast
import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "tools") not in sys.path:
    sys.path.insert(0, str(ROOT / "tools"))

import g5_quality_gate as G5  # noqa: E402
import g7_quality_gate as G7  # noqa: E402
import tieu_chi_ban_thao as TCBT  # noqa: E402

SO = json.loads((ROOT / "config" / "lop_quy_chuan.json").read_text(encoding="utf-8"))
NTC = json.loads((ROOT / "config" / "nguyen_tac_cong.json").read_text(encoding="utf-8"))
MA_EMA = "EMA/INS/GCP/112288/2023"
#: EMA Guideline on computerised systems and electronic data in clinical trials, mục 4.5 «ALCOA++ principles».
ALCOA_PP = ("Attributable", "Legible", "Contemporaneous", "Original", "Accurate", "Complete", "Consistent",
            "Enduring", "Available", "Traceable")


def _chuan(ma: str) -> dict:
    ds = [c for c in SO["chuan"] if c["ma"] == ma]
    assert len(ds) == 1, f"sổ phải có đúng một mục {ma}"
    return ds[0]


def _ntc(ma: str) -> dict:
    tim = []

    def di(x):
        if isinstance(x, dict):
            if x.get("ma") == ma:
                tim.append(x)
            for v in x.values():
                di(v)
        elif isinstance(x, list):
            for v in x:
                di(v)
    di(NTC)
    assert len(tim) == 1
    return tim[0]


def _ham(tep: str) -> set:
    cay = ast.parse((ROOT / "tools" / tep).read_text(encoding="utf-8"))
    return {n.name for n in ast.walk(cay) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}


# ───────────────────────────────────────────────────────────────────────────── SỔ
@pytest.mark.parametrize("ma, cong", [("ALCOA-PLUS-EMA-2023", ["G5"]), ("GRADE-2008", ["G7"])])
def test_so_co_muc_dung_cong_nguon_va_ra_soat(ma, cong):
    c = _chuan(ma)
    assert c["ap_dung_cong"] == cong
    assert c["nguon"].startswith("https://")
    assert c["ngay_ra_soat"] and c["can_cu_ra_soat"], "đã ghi ngày rà soát thì phải ghi căn cứ đã đọc gì"
    assert c["phien_ban_trong_ma"], "phiên bản phải ghim vào chuỗi thi hành của cổng (Q4)"


def test_grade_khong_gan_cong_chua_co_tieu_chi_doc_grade():
    # G4/G8 chưa có tiêu chí cổng nào đọc GRADE ⇒ không được khai phạm vi (bài học 04/10: không tuyên bố khi không đo).
    assert set(_chuan("GRADE-2008")["ap_dung_cong"]) == {"G7"}


def test_yc_19d_fair_alcoa_grade_deu_la_muc_so():
    ma = [c["ma"] for c in SO["chuan"]]
    for mau in ("^FAIR", "^ALCOA", "^GRADE"):
        assert any(re.search(mau, m) for m in ma), mau


# ───────────────────────────────────────────────────────────────────────────── G5 — ALCOA++
def _muc_alcoa() -> dict:
    ds = [x for x in G5.STANDARDS_BASIS if "ALCOA" in x["standard"]]
    assert len(ds) == 1
    return ds[0]


def test_g5_khai_alcoa_dung_ma_tai_lieu_ema():
    x = _muc_alcoa()
    assert MA_EMA in x["standard"]
    assert x["url"] == _chuan("ALCOA-PLUS-EMA-2023")["nguon"]


@pytest.mark.parametrize("thuoc_tinh", ALCOA_PP)
def test_g5_pham_vi_anh_xa_du_10_thuoc_tinh(thuoc_tinh):
    assert thuoc_tinh in _muc_alcoa()["scope"]


def test_g5_pham_vi_dung_bon_tieu_chi_cua_ntc_g5_2_va_tieu_chi_co_that():
    ntc = _ntc("NTC-G5-2")
    assert "ALCOA" in ntc["can_cu"]
    pham_vi = _muc_alcoa()["scope"]
    nguon = (ROOT / "tools" / "g5_quality_gate.py").read_text(encoding="utf-8")
    for tc in ntc["tieu_chi"]:
        assert tc in pham_vi
        assert f'"{tc}",' in nguon, f"{tc} phải là tiêu chí thi hành của cổng, không chỉ là chữ trong phạm vi"


def test_g5_pham_vi_nhap_lieu_cuc_bo_co_that():
    assert (ROOT / "tools" / "nhap_lieu_cuc_bo.py").is_file()


# ───────────────────────────────────────────────────────────────────────────── G7 — GRADE
def _muc_grade() -> dict:
    ds = [x for x in G7._STANDARDS_BASIS if re.search(r"\bGRADE\b", x["standard"])]
    assert len(ds) == 1
    return ds[0]


def test_g7_khai_grade_kem_pmid_doi():
    x = _muc_grade()
    assert x["pmid"] == "18436948" and x["doi"] == "10.1136/bmj.39489.470347.AD"
    assert _chuan("GRADE-2008")["nguon"].endswith(x["doi"])


def test_g7_pham_vi_vien_dan_ham_va_chot_co_that():
    pham_vi = _muc_grade()["scope"]
    ham = _ham("run_g7_auto.py")
    for ten in re.findall(r"run_g7_auto\.(\w+)", pham_vi):
        assert ten in ham, f"phạm vi viện dẫn run_g7_auto.{ten} nhưng mã sống không có hàm này"
    assert "_muc_grade_da_khai" in ham
    for khoa in ("grade_certainty", "grade_rationale"):
        assert khoa in pham_vi
    # K18 chấm PRISMA 2020 mục 15/22 bằng mẫu mức chắc chắn — mẫu phải bắt chữ GRADE.
    assert re.search(TCBT.CHAC_CHAN_TQ, "Mức chắc chắn theo GRADE: thấp", re.IGNORECASE)
