"""Người bỏ tái khám là THIẾU kết cục, không phải «không áp dụng» (23/12/2026).

Đọc sản phẩm thử nghiệm giả lập: phân tích độ nhạy đổi ngưỡng đích tính từ huyết áp tháng 6, cột chỉ hiện khi
«[theo_doi] = '1'». SAP định gán đa trị, nhưng bộ gán coi người mất theo dõi là «không áp dụng», không gán được, và chỉ
mục ghi ước lượng ca đầy đủ ở trạng thái DA_CHAY — cổng G6 vẫn đạt. Nay: đặc tả khai `mat_theo_doi`; `chay_sap_g6 kiem`
đòi khai khi kết cục chính mang cùng nhánh; G6-AUTO-13 không đạt khi gán đa trị hỏng. Dữ liệu mô phỏng, không PII.
"""

from __future__ import annotations

import contextlib
import hashlib
import io
import json
import sys
from pathlib import Path

import pytest

TOOLS = Path(__file__).resolve().parents[1] / "tools"
sys.path.insert(0, str(TOOLS))
np = pytest.importorskip("numpy")
pd = pytest.importorskip("pandas")
pytest.importorskip("statsmodels")
import bien_phai_sinh as BPS  # noqa: E402
import chay_sap_g6 as CS  # noqa: E402
import g6_quality_gate as G6Q  # noqa: E402
import run_stats_analysis as RSA  # noqa: E402

from tests.test_chay_sap_g6_20261114 import _dac_ta  # noqa: E402
from tests.test_chay_sap_g6_20261114 import _de_tai as _de_tai_sap  # noqa: E402
from tests.test_g6_auto_13_14_chay_tron_sap_nguon_goc_20261205 import _13, _chay, _sua_json  # noqa: E402
from tests.test_run_stats_mi_nhanh_poisson_cum_20261122 import _PS, _TU_DIEN, _ghi_csv  # noqa: E402

NHANH = "[theo_doi] = '1'"


def _de_tai(d: Path, nhanh_ha: str = NHANH) -> Path:
    d.mkdir(parents=True, exist_ok=True)
    _ghi_csv(d / BPS.TEP_BO_BIEN, _TU_DIEN, [
        ["record_id", "f", "text", "Mã", "", "", ""],
        ["nhom", "f", "radio", "Nhóm", "0, Chứng | 1, Can thiệp", "", ""],
        ["tuoi", "f", "text", "Tuổi", "", "number", ""],
        ["theo_doi", "f", "radio", "Tình trạng tháng 6", "1, Đến khám | 2, Mất dấu", "", ""],
        ["ha_t6", "f", "text", "Huyết áp tháng 6", "", "number", nhanh_ha],
        ["dat_t6", "f", "radio", "Đạt đích tháng 6", "0, Không | 1, Có", "", NHANH],
    ])
    _ghi_csv(d / BPS.TEP_DAC_TA, _PS, [["dat_130", "Đạt đích < 130", "Phân loại", "", "ha_t6", "", "", "",
                                        "neu(ha_t6 < 130, 1, 0)", "", "0, Không | 1, Có", ""]])
    return d


def _du_lieu(n: int = 500, seed: int = 3) -> "pd.DataFrame":
    rng = np.random.default_rng(seed)
    nhom, tuoi = np.repeat([0, 1], n // 2), rng.normal(60, 8, n)
    ha = rng.normal(136 - 6 * nhom + 0.2 * (tuoi - 60), 10)
    df = pd.DataFrame({"nhom": nhom, "tuoi": tuoi, "theo_doi": 1, "ha_t6": ha, "dat_t6": (ha < 140).astype(float)})
    mat = rng.random(n) < 0.12
    df.loc[mat, "theo_doi"] = 2
    df.loc[mat, ["ha_t6", "dat_t6"]] = np.nan
    return df


def _mi(tmp_path: Path, mat_theo_doi, nhanh_ha: str = NHANH, df=None) -> tuple[dict, "pd.DataFrame"]:
    d = _de_tai(tmp_path / "exports" / "MTD", nhanh_ha)
    df = _du_lieu() if df is None else df
    kh = BPS.ke_hoach_gan_thu_dong(d, "MTD", ["dat_130", "nhom", "tuoi"], df.columns)
    df["dat_130"] = kh.tinh_lai(df, ["dat_130"])["dat_130"].to_numpy()
    return RSA.multiple_imputation_model(df, "dat_130", "nhom", ["tuoi"], "poisson_pr", 5, None, {}, kh,
                                         mat_theo_doi=mat_theo_doi), df


def test_nguoi_mat_theo_doi_duoc_gan_khi_dac_ta_khai(tmp_path):
    mi, df = _mi(tmp_path, ["theo_doi"])
    assert "error" not in mi, mi
    assert mi["n_total"] == len(df) and mi["n_missing_rows"] == int((df["theo_doi"] == 2).sum()) > 0
    assert mi["nhanh_mat_theo_doi"] == {"ha_t6": {"nhanh": NHANH, "so_hang": int((df["theo_doi"] == 2).sum())}}
    assert "mất theo dõi" in RSA.format_mi_text(mi) and "không phải «không áp dụng»" in RSA.format_mi_text(mi)


def test_khong_khai_thi_khong_doan_va_loi_chi_ro_cach_khai(tmp_path):
    """Từ điển không phân biệt «mất theo dõi» với «không làm xét nghiệm» ⇒ máy không tự gán."""
    mi, _df = _mi(tmp_path, None)
    assert "mat_theo_doi" in mi["error"], mi


def test_nhanh_con_dieu_kien_khac_thi_van_la_khong_ap_dung(tmp_path):
    """Nhánh vừa hỏi «đã tới khám» vừa hỏi «có làm xét nghiệm»: khai một nửa không đủ để gán cho mọi người."""
    df = _du_lieu().assign(co_do=lambda x: (np.arange(len(x)) % 3 > 0).astype(int))
    df.loc[df["co_do"] == 0, "ha_t6"] = np.nan
    mi, _ = _mi(tmp_path, ["theo_doi"], f"{NHANH} and [co_do] = '1'", df)
    assert "error" in mi, mi


def _ds(**them) -> list:
    chung = {"group": "nhom", "covariates": ["tuoi"], "n_imputations": 20}
    return [{"id": "chinh", "vai": "chinh", "tham_so": {"outcome": "dat_t6", **chung}},
            {"id": "dn", "vai": "do_nhay", "tham_so": {"outcome": "dat_130", **chung, **them}}]


def test_dac_ta_phai_khai_khi_ket_cuc_chinh_mang_cung_nhanh(tmp_path):
    d = _de_tai(tmp_path / "exports" / "MTD")
    assert CS.can_mat_theo_doi(d, _ds()) == {"dn": ["theo_doi"]}
    ds = _ds()
    assert CS.dien_mat_theo_doi(d, ds) == ["dn"] and ds[1]["tham_so"]["mat_theo_doi"] == ["theo_doi"]
    assert "mat_theo_doi" not in ds[0]["tham_so"] and CS.can_mat_theo_doi(d, ds) == {}


@pytest.mark.parametrize("them", [{"n_imputations": 0}, {"loc": "theo_doi == 1"}])
def test_khong_doi_khai_khi_khong_gan_hoac_da_loc(tmp_path, them):
    assert CS.can_mat_theo_doi(_de_tai(tmp_path / "exports" / "MTD"), _ds(**them)) == {}


def test_nhanh_khac_nhanh_cua_ket_cuc_chinh_thi_khong_doi_khai(tmp_path):
    assert CS.can_mat_theo_doi(_de_tai(tmp_path / "exports" / "MTD", "[co_do] = '1'"), _ds()) == {}


def test_kiem_dac_ta_bao_loi_khi_thieu_khai(tmp_path, monkeypatch):
    d = _de_tai_sap(tmp_path)
    dt = _dac_ta(d)
    assert not [x for x in CS.kiem_dac_ta(d, dt)["loi"] if "mat_theo_doi" in x]
    monkeypatch.setattr(CS, "can_mat_theo_doi", lambda *_a: {"dn_tu": ["theo_doi"]})
    (loi,) = [x for x in CS.kiem_dac_ta(d, dt)["loi"] if "mat_theo_doi" in x]
    assert loi.startswith("dn_tu:") and "[theo_doi]" in loi


def test_mat_theo_doi_khong_kem_gan_da_tri_la_loi():
    assert any("mat_theo_doi" in x for x in CS._kiem_tham_so_di_cung({"mat_theo_doi": ["theo_doi"]}))
    assert not CS._kiem_tham_so_di_cung({"mat_theo_doi": ["theo_doi"], "n_imputations": 20})


def test_cong_g6_khong_dat_khi_gan_da_tri_khong_chay_duoc(tmp_path, monkeypatch):
    d = _chay(tmp_path, monkeypatch)
    assert _13(d)[0]["pass"] is True
    _sua_json(d / CS.TEP_KQ_JSON, lambda j: j["phan_tich"][1]["uoc_luong"].update(mi_khong_chay="28 hàng còn thiếu"))
    m, tt = _13(d)
    assert m["pass"] is False and not m["blocking"] and tt == G6Q._DRAFT, m
    assert "gán đa trị nhưng bộ gán không chạy được" in m["detail"] and "28 hàng còn thiếu" in m["detail"]


def _main(tmp_path, monkeypatch, *them) -> tuple[Path, str]:
    d = _de_tai(tmp_path / "exports" / "MTD")
    (d / "study_meta.json").write_text(json.dumps({"study_kind": "synthetic_test"}), encoding="utf-8", newline="\n")
    khoa = {"g2_status": "LOCKED", "g4_status": "LOCKED", "g5_status": "LOCKED"}
    monkeypatch.setattr(RSA, "BASE", tmp_path)
    monkeypatch.setattr(RSA, "_load_checkpoint", lambda study, gate: dict(khoa))
    monkeypatch.setattr(RSA, "_ledger_approved", lambda *a, **k: True)
    monkeypatch.setattr(RSA, "_g4_khoa_song", lambda study: (True, "giả lập: G4 khoá sống"))
    monkeypatch.setattr(RSA.GC, "g2_quality_contract_satisfied", lambda *a, **k: True)
    monkeypatch.setattr(RSA.GC, "resolve_design_code", lambda *a, **k: ("rct", None))
    monkeypatch.setattr(RSA.G5Q, "evaluate_study", lambda *a, **k: {"status": RSA.G5Q.STATUS_LOCKED})
    k = d / "05_clean_locked" / "k.csv"
    k.parent.mkdir(parents=True, exist_ok=True)
    _du_lieu(300).assign(record_id=lambda x: [f"R{i}" for i in range(len(x))]).to_csv(k, index=False)
    man = {"locked_dataset_path": "05_clean_locked/k.csv", "sha256": hashlib.sha256(k.read_bytes()).hexdigest(),
           "status": "LOCKED_FOR_ANALYSIS", "analysis_allowed": True}
    monkeypatch.setattr(RSA, "_require_locked_analysis_dataset", lambda study, _d: man)
    monkeypatch.setattr(sys, "argv", ["run_stats_analysis.py", "--data", str(k), "--study", "MTD", "--gate", "G6",
                                      "--n-imputations", "3", "--outcome", "dat_130", "--group", "nhom",
                                      "--covariates", "tuoi", "--outcome-type", "poisson_pr", *them])
    ra = io.StringIO()
    with contextlib.redirect_stdout(ra):
        RSA.main()
    return d, ra.getvalue()


def test_luot_chay_that_nhan_khai_bao_tu_dac_ta(tmp_path, monkeypatch):
    d, _ = _main(tmp_path, monkeypatch, "--mat-theo-doi", "theo_doi")
    tom = json.loads((d / "G6_analysis_summary.json").read_text(encoding="utf-8"))
    assert tom["multiple_imputation"]["nhanh_mat_theo_doi"]["ha_t6"]["so_hang"] > 0
    assert tom["dac_ta_phan_tich"]["mat_theo_doi"] == ["theo_doi"]


def test_bien_khai_khong_co_trong_du_lieu_thi_dung(tmp_path, monkeypatch):
    with pytest.raises(SystemExit):
        _main(tmp_path, monkeypatch, "--mat-theo-doi", "khong_co")
