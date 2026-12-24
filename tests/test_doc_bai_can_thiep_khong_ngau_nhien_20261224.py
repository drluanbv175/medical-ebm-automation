"""Đọc bài can thiệp có nhóm chứng KHÔNG ngẫu nhiên như một phản biện — 24/12/2026.

Bản nộp của kịch bản `cohort_quasi` ghi «Phân bổ ngẫu nhiên: Khoa Khám bệnh…» ở Tóm tắt và «Đơn vị và cách phân bổ:
không áp dụng» ở Phương pháp, trong khi đề cương cùng đề tài nêu rõ cơ chế phân nhóm theo tuần lịch. Mục TREND 1 và 8
 (Des Jarlais 2004, PMID 14998794) vẫn «đạt» vì bộ kiểm nhận nhãn suông. Bảng gán đa trị xếp hiệp biến trước biến can
thiệp. Tệp này giữ bốn chỗ đó."""
from __future__ import annotations

import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import ban_nop_g7 as BN  # noqa: E402
import run_g7_auto as G7  # noqa: E402
import run_stats_analysis as RSA  # noqa: E402
import tieu_chi_ban_thao as TBT  # noqa: E402
import tieu_chi_chuan_de_cuong as TC  # noqa: E402

PHAN_NHOM = "Phân nhóm không ngẫu nhiên theo ngày khám: ngày chẵn vào nhóm can thiệp; đơn vị phân nhóm là từng người"
HIEU_CHINH = "Hiệu chỉnh hồi quy đa biến theo sơ đồ nhân quả"


def _trend(tmp_path, bt: dict) -> dict:
    g1 = {"design": "cohort", "comparator": "Chăm sóc thường quy", "bien_the_thiet_ke": bt}
    return G7._khoi_trend_g7(tmp_path, "ZZ", {"gate_params": {"G1": g1}}, g1, "cohort")


def test_cach_phan_nhom_khong_ngau_nhien_lay_loi_khai_g1(tmp_path):
    ra = _trend(tmp_path, {"ma": "quasi_experimental", "phan_nhom": PHAN_NHOM, "hieu_chinh": HIEU_CHINH})
    tt, pp = "\n".join(ra["tom_tat"]), "\n".join(ra["phuong_phap_3"])
    assert "**Allocation:** Phân nhóm không ngẫu nhiên theo ngày khám: ngày chẵn vào nhóm can thiệp." in tt
    assert f"*Đơn vị và cách phân bổ:* {PHAN_NHOM}." in pp
    assert f"*Biện pháp giảm sai lệch do không phân bổ ngẫu nhiên:* {HIEU_CHINH}." in pp


def test_chua_khai_phan_nhom_van_la_o_cho(tmp_path):
    ra = _trend(tmp_path, {"ma": "quasi_experimental"})
    assert "**Allocation:** [CẦN —" in "\n".join(ra["tom_tat"])
    pp = "\n".join(ra["phuong_phap_3"])
    assert "*Đơn vị và cách phân bổ:* [CẦN —" in pp and "Biện pháp giảm sai lệch" not in pp


def test_tom_tat_khong_goi_thiet_ke_khong_ngau_nhien_la_phan_bo_ngau_nhien():
    assert BN.NHAN_TOM_TAT["Allocation"] == "Cách phân bổ"


@pytest.mark.parametrize("cau, dat", [
    ("Cách phân bổ: Phân nhóm không ngẫu nhiên theo tuần lịch đến khám", True),
    ("Cách phân bổ: không phân bổ — mọi người đủ tiêu chuẩn đều nhận can thiệp", True),
    ("Phân bổ ngẫu nhiên: Khoa Khám bệnh, bệnh viện chủ trì", False),
    ("Cách phân bổ: ………", False)])
def test_trend_1_chi_nhan_cau_neu_cach_phan_bo(cau, dat):
    mau = TBT._GHI_DE[("TREND 2004", "1")]["yeu_to"][0].mau
    assert bool(re.search(mau, cau, re.I)) is dat


@pytest.mark.parametrize("cau, dat", [
    ("Đơn vị và cách phân bổ: phân nhóm theo tuần lịch, đơn vị là từng người", True),
    ("Đơn vị và cách phân bổ: không phân bổ — mọi người đều nhận can thiệp", True),
    ("Đơn vị và cách phân bổ: Không áp dụng — chỉ áp dụng cho thử nghiệm ngẫu nhiên", False),
    ("*Đơn vị và cách phân bổ:* Không áp dụng", False),
    ("Đơn vị và cách phân bổ: ………", False)])
def test_trend_8_khong_nhan_nhan_suong(cau, dat):
    mau = next(y for y in TC._TREND["8"][3] if y.ten == "đơn vị/cách phân bổ").mau
    assert bool(re.search(mau, cau, re.I)) is dat


def test_bang_gan_da_tri_xep_bien_nhom_dau_tien():
    rng = np.random.default_rng(7)
    n = 240
    d = pd.DataFrame({"kc": rng.integers(0, 2, n).astype(float), "nhom": rng.integers(0, 2, n),
                      "tuoi": rng.normal(60, 8, n).round(), "gioi": rng.integers(0, 2, n)})
    d.loc[rng.choice(n, 24, replace=False), "kc"] = np.nan
    kq = RSA.multiple_imputation_model(d, "kc", "nhom", ["tuoi", "gioi"], "poisson_pr", n_imputations=3,
                                       bien_gia={"gioi": {"tham_chieu": "0", "muc": ["1"], "ten": ["gioi_1"]}})
    assert [r["variable"] for r in kq["results"]] == ["nhom", "tuoi", "gioi_1"], kq
