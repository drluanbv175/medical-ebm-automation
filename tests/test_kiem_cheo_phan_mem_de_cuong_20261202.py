"""Kiểm tra chéo kết quả phân tích (TN-QC-08) và phần mềm khai đúng phần mềm thực chạy (TN-TT-08) — 02/12/2026.

Vì sao: ma trận 8 nguyên tắc để ⚪ ô TN-QC-08 ở cả hai đề tài thật («đề cương chưa nêu») dù G6 luôn có bước kiểm chéo
bằng phần mềm thứ hai (`tools/kiem_cheo_g6.py`). Khi sửa ô này agent thấy thêm: đề cương + SAP §10 của C1a khai
«R ≥ 4.3» trong khi đặc tả G6 chạy mô hình chính và thống kê mô tả bằng Python (`run_stats_analysis.py`,
OrderedModel), R chỉ chạy loại `LOAI_R` và phân tích nhân tố. Không phép đo nào so hai thứ đó ⇒ thêm TN-TT-08.

Kiểm: dữ liệu thật hai đề tài xanh cả hai phép đo (máy có hồ sơ — hồ sơ ở kho riêng từ 23/12/2026); trên đề tài mẫu, đề
cương kiểu C1a CŨ («chỉ R») phải đỏ, nêu Python; câu phần mềm còn
chỗ trống hoặc thiếu đặc tả ⇒ không tạo kết quả; khuôn §10 của `run_g4_auto.generate` mang dòng kiểm tra chéo mà lớp làm
sạch của bộ sinh đề cương giữ lại và TN-QC-08 nhận ra. Cần bác sĩ kiểm chứng.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

_GOC = Path(__file__).resolve().parents[1]
for _p in (str(_GOC / "tools"),):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import hop_dong_sap as HD  # noqa: E402
import phan_tich_sap_bo_sung as PSB  # noqa: E402
import run_g4_auto as G4  # noqa: E402
import sinh_de_cuong_nop_hoi_dong as SDC  # noqa: E402
import tam_nguyen_tac_de_cuong as T  # noqa: E402

from tests import de_tai_mau as DTM  # noqa: E402

MA = "PYTEST-PHAN-MEM"
DONG_R_CU = "**Phần mềm:** R phiên bản 4.3 trở lên.\n"
DE_CUONG = """# Đề cương mẫu

## {de_muc}

Mô hình chính là hồi quy tuyến tính bội.

**Phần mềm:** Python 3.14 (statsmodels) và R phiên bản 4.3 trở lên.

- **Kiểm tra chéo:** kết quả của phân tích chính được phân tích lại độc lập bằng phần mềm thứ hai.
"""


def _de_tai_mau(goc: Path) -> Path:
    """Hồ sơ mẫu gồm đúng ba tệp NguCanh + TN-TT-08 đọc; đặc tả G6 có cả phân tích Python lẫn phân tích R."""
    d = goc / MA
    d.mkdir(parents=True)
    de_muc = "4.7. Phân tích số liệu"
    (d / f"DE_CUONG_NOP_HOI_DONG_{MA}.md").write_text(DE_CUONG.format(de_muc=de_muc), encoding="utf-8", newline="\n")
    (d / "study_meta.json").write_text(json.dumps({"gate_params": {"G1": {"design": "cross_sectional"}}}),
                                       encoding="utf-8", newline="\n")
    dac_ta = {"phan_tich": [{"id": "chinh", "tham_so": {"outcome": "y"}},
                            {"id": "bien_the", "tham_so": {"loai_bo_sung": PSB.LOAI_R[0]}}]}
    (d / "G6_DAC_TA_SAP.json").write_text(json.dumps(dac_ta), encoding="utf-8", newline="\n")
    return d


def _thay_dong_phan_mem(dich: Path, moi: str) -> None:
    p = dich / f"DE_CUONG_NOP_HOI_DONG_{MA}.md"
    van = p.read_text(encoding="utf-8").split("\n")
    vi_tri = [i for i, d in enumerate(van) if T._DONG_PHAN_MEM_RE.match(d)]
    assert len(vi_tri) == 1, "không thấy câu phần mềm trong đề cương"
    van[vi_tri[0]] = moi.rstrip("\n")
    p.write_text("\n".join(van), encoding="utf-8", newline="\n")


# ───────────────────────────────────────────────────────────── dữ liệu thật (máy có hồ sơ)
@pytest.mark.parametrize("study", [DTM.C1A, DTM.BTM])
def test_du_lieu_that_hai_phep_do_xanh(study):
    ctx = T.NguCanh(DTM.ho_so_that(study, f"DE_CUONG_NOP_HOI_DONG_{study}.md", "G6_DAC_TA_SAP.json"), study)
    qc = T.tn_qc_08(ctx)
    tt = T.tn_tt_08(ctx)
    assert qc is not None and qc.trang_thai == T.XANH, qc
    assert tt is not None and tt.trang_thai == T.XANH, tt


def test_de_tai_mau_hai_phep_do_xanh(tmp_path):
    ctx = T.NguCanh(_de_tai_mau(tmp_path), MA)
    assert T.tn_qc_08(ctx).trang_thai == T.XANH and T.tn_tt_08(ctx).trang_thai == T.XANH


def test_de_cuong_chi_khai_R_la_do_va_neu_python(tmp_path):
    dich = _de_tai_mau(tmp_path)
    _thay_dong_phan_mem(dich, DONG_R_CU)
    k = T.tn_tt_08(T.NguCanh(dich, MA))
    assert k is not None and k.trang_thai == T.DO
    assert any("bằng Python" in x for x in k.chi_tiet), k.chi_tiet
    assert not any("bằng R" in x for x in k.chi_tiet), k.chi_tiet  # R có khai ⇒ không bị nêu


def test_cho_trong_hoac_thieu_dac_ta_khong_tao_ket_qua(tmp_path):
    dich = _de_tai_mau(tmp_path)
    _thay_dong_phan_mem(dich, "**Phần mềm:** [CẦN — R v4.x / Stata v18 / SPSS v29]")
    assert T.tn_tt_08(T.NguCanh(dich, MA)) is None
    dich2 = _de_tai_mau(tmp_path / "x")
    (dich2 / "G6_DAC_TA_SAP.json").unlink()
    assert T.tn_tt_08(T.NguCanh(dich2, MA)) is None


# ───────────────────────────────────────────────────────────── phân loại động cơ của đặc tả (một nguồn: PSB.LOAI_R)
def test_dong_co_dac_ta_theo_loai():
    r_loai = PSB.LOAI_R[0]
    dac_ta = {"phan_tich": [
        {"id": "chinh", "tham_so": {"outcome": "y", "outcome_type": "ordinal"}},
        {"id": "mo_ta", "tham_so": {"loai_bo_sung": "bang_cheo"}},
        {"id": "bien_the", "tham_so": {"loai_bo_sung": r_loai}},
        {"id": "efa", "tham_so": {"phan_tich_nhan_to": {"x": 1}}},
        {"id": "pls", "tham_so": {"pls_sem": {"x": 1}}},
        {"id": "dac_thu", "tham_so": {"loai_dac_thu": "roc"}},
        {"id": "dinh_tinh", "tham_so": {"bang_chung": {"x": 1}}},
        {"id": "tay", "chua_tu_dong": "lý do"},
    ]}
    d = T._dong_co_dac_ta(dac_ta)
    assert d["Python"] == ["chinh", "mo_ta", "dac_thu"]
    assert d["R"] == ["bien_the", "efa", "pls"]


@pytest.mark.parametrize("khai,can_do", [
    ("**Phần mềm:** Python 3.14 (statsmodels).", ["R"]),
    ("**Phần mềm:** R ≥ 4.3.", ["Python"]),
    ("**Phần mềm:** Python 3.14 và R ≥ 4.3.", []),
    ("- Phần mềm dự kiến: Python 3.14.6; R² báo cáo theo mô hình.", ["R"]),  # «R²» không phải phần mềm R
])
def test_khai_so_voi_can(tmp_path, khai, can_do):
    dich = _de_tai_mau(tmp_path)
    _thay_dong_phan_mem(dich, khai)
    k = T.tn_tt_08(T.NguCanh(dich, MA))
    assert k is not None
    if can_do:
        assert k.trang_thai == T.DO
        for dc in can_do:
            assert any(f"bằng {dc}" in x for x in k.chi_tiet), k.chi_tiet
    else:
        assert k.trang_thai == T.XANH, k.chi_tiet


# ───────────────────────────────────────────────────────────── phòng tái diễn: khuôn SAP của đề tài mới
def test_khuon_sap_moi_co_kiem_tra_cheo_va_qua_lop_lam_sach():
    sap = G4.generate("S", "Chủ đề", "cohort", "cohort", "STROBE", 300, 0.05, 0.8, 1.5, "OR", "2026-12-02")
    doan = sap[sap.index("### §10 PHẦN MỀM + SEED"):]
    doan = doan[:doan.index("\n### ", 5)]
    dong = [d for d in doan.split("\n") if d.startswith("- **Kiểm tra chéo:**")]
    assert len(dong) == 1, doan
    sach = SDC.lam_sach(dong[0].lstrip("- ").replace("**", ""))
    assert "tools/" not in sach and "kiem_cheo_g6" not in sach  # văn bản nộp không mang dấu vết máy
    assert T.re.search(r"kiểm tra chéo", sach, T.re.IGNORECASE)


@pytest.mark.parametrize("thiet_ke", ["cohort", "cross_sectional", "rct", "diagnostic", "sr_ma", "qualitative"])
def test_khuon_sap_khai_dung_dong_co_g6(thiet_ke):
    """Gốc của lệch C1a là CHÍNH khuôn §10: ô «[CẦN — R v4.x / Stata v18 / SPSS v29]» mời khai phần mềm mà G6 không
    chạy (đo trên CI 02/12/2026: 6 kịch bản giả lập đỏ ở TN-TT-08). Mọi nhánh khuôn phải nêu Python — động cơ của
    `run_stats_analysis.py`/`phan_tich_thiet_ke_dac_thu.py` — trong câu phần mềm đã qua lớp làm sạch của đề cương nộp;
    ô còn lại (định tính) chỉ dành cho phần mềm mã hoá định tính."""
    sap = G4.generate("S", "Chủ đề", thiet_ke, "Thiết kế", "STROBE", 300, 0.05, 0.8, 1.5, "OR", "2026-12-02")
    doan = sap[sap.index("### §10 PHẦN MỀM + SEED"):]
    doan = doan[:doan.index("\n### ", 5)]
    dong = [d for d in doan.split("\n") if T._DONG_PHAN_MEM_RE.match(d)]
    assert len(dong) == 1, doan
    da_dien = T.re.sub(r"\[CẦN[^\]]*\]", "NVivo 14", dong[0])  # người điền ô phần mềm định tính
    sach = SDC.lam_sach(da_dien.lstrip("- ").replace("**", ""))
    assert T._PYTHON_RE.search(sach), sach
    assert "tools/" not in sach, sach
    if thiet_ke == "sr_ma":  # R metafor là kiểm chéo — câu phải cam kết đúng vai đó (TN-QC-08)
        assert T.re.search(r"kiểm tra chéo", sach, T.re.IGNORECASE) and T._R_RE.search(sach), sach
    # câu phần mềm không phải lời hứa phân tích phụ: bộ dò hợp đồng SAP không được bắt gì ở §10 (giả lập cohort
    # 02/12/2026 đỏ K20 «Tính tái lập» vì câu khuôn mang cụm «các phân tích phụ»)
    assert [x for x in HD.menh_de_phan_tich_phu(sap) if x[0] == "§10"] == []


def test_khuon_sap_pls_sem_giu_kiem_cheo_csem():
    """Nhánh PLS-SEM đã có kiểm chéo cSEM — không thêm dòng thứ hai trùng ý."""
    nguon = (_GOC / "tools" / "run_g4_auto.py").read_text(encoding="utf-8")
    assert "cSEM v0.7.1 (kiểm chéo độc lập)" in nguon


def test_phep_do_duoc_dang_ky_trong_ma_tran(tmp_path):
    ma = {k.ma for k in T.do_phep_do_moi(T.NguCanh(_de_tai_mau(tmp_path), MA))}
    assert {"TN-TT-08", "TN-QC-08"} <= ma
    assert T.VI_TRI_PHEP_DO_MOI["TN-TT-08"] == ("sap", "trung_thuc")
