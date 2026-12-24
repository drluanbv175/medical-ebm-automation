# -*- coding: utf-8 -*-
"""Khoá hệ cổng G4 (08/12/2026) — mỗi test nhắm ĐÚNG MỘT dòng quyết định của bộ chấm G4.

Vì sao có tệp này
─────────────────
Bác sĩ (08/12/2026): «Hãy hoàn thiện cổng G4 sau đó khóa lại cho tôi … chuẩn quốc tế». Trước ngày này sổ đột biến
`config/dot_bien_dinh_ky.json` KHÔNG có mục nào cho `tools/g4_quality_gate.py` (G0 có 55, G6 có 73) — tức là không
có bằng chứng bộ test bắt được khi một dòng quyết định của cổng ký SAP bị gỡ hoặc đảo. Tệp này là test đích của các
mục `G4M-*` trong sổ: gỡ một dòng thì đúng test tương ứng phải đỏ.

Nguyên tắc: gọi thẳng `evaluate_g4_quality` (và vài hàm thuần) với đầu vào tối thiểu, ngoại tuyến, không ghi tệp
ngoài `tmp_path`. Fixture SAP đầy đủ lấy từ `test_g4_quality_gate` (đi qua đúng `run_g4_auto.generate`). Không nới
chốt nào; fixture phải hợp lệ thật (BH: «fixture sai thì sửa fixture, không nới assertion»).
Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
for _p in (ROOT / "tools", ROOT / "tests"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import cong_song as CS  # noqa: E402
import g4_quality_gate as G4Q  # noqa: E402
import run_g4_auto as R4  # noqa: E402
import test_g4_quality_gate as B  # noqa: E402  — chỉ dùng helper gạch dưới, không kéo test sang tệp này

NHAN = G4Q.NHAN_BIEN_CO_HIEM
G3_DRAFT = {"gate": "G3", "status": "DRAFT_NEEDS_HUMAN_PARAMETERS", "muc": "DRAFT", "dat": False,
            "bao_cao": {"automatic_criteria": [{"id": "G3-AUTO-01", "status": "REVIEW"}], "human_criteria": []}}


# ════════════════════════════════════════════════════════════════════════════
# Tiện ích
# ════════════════════════════════════════════════════════════════════════════

def _cham(text: str, design: str = "cohort", **kw) -> dict:
    """Chấm G4 với đầu vào tối thiểu (không sổ cái, không hợp đồng) — trả nguyên báo cáo."""
    args = dict(study="S", checkpoint={"design_code": design}, artifact_text=text,
                g3_checkpoint={"design_code": design}, g1_checkpoint={}, meta={}, ledger_signed=False,
                ledger_reason="", signature_scope=None, role_key_available=False, cross_gate_refs={})
    args.update(kw)
    return G4Q.evaluate_g4_quality(**args)


def _auto(report: dict, ma: str) -> dict:
    return B._row(report, ma)


def _bo_dong(text: str, chua: str) -> str:
    """Bỏ MỌI dòng chứa `chua` — giả lập người sửa tay xoá một dòng số liệu ký."""
    assert chua in text, chua
    return "\n".join(ln for ln in text.splitlines() if chua not in ln)


def _thay(text: str, cu: str, moi: str) -> str:
    assert cu in text, cu
    return text.replace(cu, moi)


def _sap() -> str:
    return B._filled_comparative_sap()


# ════════════════════════════════════════════════════════════════════════════
# AUTO-00 · AUTO-01 · AUTO-02
# ════════════════════════════════════════════════════════════════════════════

def test_a00_guardrail_ban_chan_cong_va_tong_hop_blocked():
    r = B._evaluate(artifact_text=_sap() + "\nAPPROVED_EXTERNALLY\n")
    assert _auto(r, "G4-AUTO-00")["status"] == "BLOCK"
    assert r["status"] == G4Q.STATUS_BLOCKED


def test_a01_g4_dang_dung_cho_g3_la_block():
    cp = B._checkpoint(needs_input={"blocked": True, "human_message": "Thiếu effect size"})
    assert _auto(B._evaluate(checkpoint=cp), "G4-AUTO-01")["status"] == "BLOCK"


def test_a02_thieu_design_code_la_review_khong_phai_block():
    row = _auto(B._evaluate(checkpoint=B._checkpoint(design_code="")), "G4-AUTO-02")
    assert row["status"] == "REVIEW" and "thiếu design_code" in row["evidence"]


def test_a02_lech_thiet_ke_g3_g4_la_block():
    row = _auto(B._evaluate(g3_checkpoint=B._g3_checkpoint(design_code="cohort")), "G4-AUTO-02")
    assert row["status"] == "BLOCK"


def test_a02_lech_thiet_ke_g1_g4_la_review():
    row = _auto(B._evaluate(g1_checkpoint={"design": {"internal_code": "cohort"}}), "G4-AUTO-02")
    assert row["status"] == "REVIEW" and "G1 suy luận" in row["evidence"]


# ════════════════════════════════════════════════════════════════════════════
# AUTO-03 — số liệu ký khớp G3 hiện tại
# ════════════════════════════════════════════════════════════════════════════

def _a03(**kw) -> dict:
    return _auto(B._evaluate(**kw), "G4-AUTO-03")


def test_a03_khong_co_muc_12_bao_dung_ly_do():
    text = re.sub(r"### §12 ALPHA \+ POWER", "### MỤC MƯỜI HAI", _sap())
    row = _a03(artifact_text=text)
    assert row["status"] == "REVIEW" and "không tìm thấy mục §12" in row["evidence"]


def test_a03_khong_co_g3_checkpoint_la_review():
    row = _a03(g3_checkpoint={})
    assert row["status"] == "REVIEW" and "không có G3_checkpoint" in row["evidence"]


def test_a03_thieu_alpha_power_n_effect_la_review():
    for dong, ten in (("**Alpha (two-sided):** 0,05", "Alpha"), ("- **Power:** 80%", "Power"),
                      ("**Cỡ mẫu:** N = 400", "Cỡ mẫu N"), ("**Effect size dự kiến:**", "effect size")):
        row = _a03(artifact_text=_bo_dong(_sap(), dong))
        assert row["status"] == "REVIEW" and ten in row["evidence"], (ten, row)


@pytest.mark.parametrize("g3_sua,nhan", [
    ({"alpha": 0.04}, "alpha"), ({"power": 0.9}, "power"), ({"effect_val": 0.8}, "effect_val"),
    ({"effect_type": "OR"}, "effect_type"),
])
def test_a03_so_ky_lech_g3_la_block(g3_sua, nhan):
    row = _a03(g3_checkpoint=B._g3_checkpoint(**g3_sua))
    assert row["status"] == "BLOCK" and nhan in row["evidence"], row


def test_a03_n_hieu_luc_la_confirmed_n_khi_da_chot():
    text = B._filled_comparative_sap(n_adjusted=300)
    row = _a03(artifact_text=text, g3_checkpoint=B._g3_checkpoint(n_adjusted=400, confirmed_n=300))
    assert row["status"] == "PASS", row


def test_a03_thiet_ke_khong_power_chi_doi_chieu_confirmed_n():
    text = B._fresh_sap(design_code="prediction", n_adjusted=300, effect_type="AUC", effect_val=0.75)
    g3 = B._g3_checkpoint(design_code="prediction", n_adjusted=500, confirmed_n=None, power=None,
                          effect_type="AUC", effect_val=0.75)
    row = _a03(checkpoint=B._checkpoint(design_code="prediction"), artifact_text=text, g3_checkpoint=g3)
    assert row["status"] != "BLOCK" and "N ký" not in row["evidence"], row


def test_a03_n_muc_12_lech_g3_la_block_khi_khong_con_n_cho_khac():
    text = _bo_dong(_bo_dong(_sap(), "**Cỡ mẫu cuối:**"), "Cỡ mẫu   : N")
    text = _thay(text, "**Cỡ mẫu:** N = 400", "**Cỡ mẫu:** N = 999")
    row = _a03(artifact_text=text)
    assert row["status"] == "BLOCK" and "N ký ở §12=999" in row["evidence"], row


def test_a03_n_muc_1_lech_g3_la_block_du_muc_12_vang():
    text = _bo_dong(_sap(), "**Cỡ mẫu:** N = 400")
    text = _thay(text, "**Cỡ mẫu cuối:** N = 400", "**Cỡ mẫu cuối:** N = 999")
    row = _a03(artifact_text=text)
    assert row["status"] == "BLOCK" and "N ở §1=999" in row["evidence"], row


def test_a03_n_muc_1_lech_n_muc_12_la_block_khi_g3_chua_co_n():
    text = _thay(_sap(), "**Cỡ mẫu cuối:** N = 400", "**Cỡ mẫu cuối:** N = 999")
    row = _a03(artifact_text=text, g3_checkpoint=B._g3_checkpoint(n_adjusted=None, confirmed_n=None))
    assert row["status"] == "BLOCK" and "≠ N ở §12" in row["evidence"], row


def _sap_mo_ta() -> str:
    return B._fresh_sap(design_code="cross_sectional", effect_type="PREVALENCE", effect_val=0.5, n_adjusted=482,
                        g3={"precision": 0.05, "dropout": 0.2})


def _g3_mo_ta(**kw) -> dict:
    g = B._g3_checkpoint(design_code="cross_sectional", effect_type="PREVALENCE", effect_val=0.5, n_adjusted=482,
                         precision=0.05, dropout=0.2, hypothesis_type="descriptive_precision")
    g.update(kw)
    return g


def _a03_mo_ta(text=None, **g3) -> dict:
    return _a03(checkpoint=B._checkpoint(design_code="cross_sectional"), artifact_text=text or _sap_mo_ta(),
                g3_checkpoint=_g3_mo_ta(**g3))


def test_a03_thiet_ke_chinh_xac_nen_dat():
    assert _a03_mo_ta()["status"] == "PASS"


def test_a03_thiet_ke_chinh_xac_thieu_d_va_p_la_review():
    row = _a03_mo_ta(_bo_dong(_sap_mo_ta(), "Sai số tuyệt đối cho phép (d)"))
    assert row["status"] == "REVIEW" and "sai số tuyệt đối cho phép d" in row["evidence"]
    row = _a03_mo_ta(_bo_dong(_sap_mo_ta(), "Tỷ lệ ước lượng (p)"))
    assert row["status"] == "REVIEW" and "tỷ lệ ước lượng p" in row["evidence"]


def test_a03_thiet_ke_chinh_xac_lech_d_p_la_block():
    assert "sai số d" in _a03_mo_ta(precision=0.04)["evidence"]
    assert _a03_mo_ta(precision=0.04)["status"] == "BLOCK"
    row = _a03_mo_ta(effect_val=0.4)
    assert row["status"] == "BLOCK" and "tỷ lệ ước lượng p" in row["evidence"]


def test_a03_in_power_cho_thiet_ke_chinh_xac_la_review():
    text = _thay(_sap_mo_ta(), "- **Power:** không dùng", "- **Power:** 80% — không dùng")
    row = _a03_mo_ta(text)
    assert row["status"] == "REVIEW" and "khung ký sai" in row["evidence"]


def test_a03_sap_dinh_tinh_in_alpha_la_review():
    text = B._filled_qualitative_sap(n_adjusted=25)
    body12 = G4Q._section_body(text, "§12")
    text = text.replace(body12, body12 + "\n- **Alpha (two-sided):** 0,05")
    g3 = {"design_code": "qualitative", "alpha": 0.05}
    row = _auto(_cham(text, design="qualitative", g3_checkpoint=g3), "G4-AUTO-03")
    assert row["status"] == "REVIEW" and "định tính" in row["evidence"], row


def _sap_ni(**kw) -> str:
    return B._fresh_sap(hypothesis_type="non_inferiority", margin=0.1, effect_type="NI_PROPORTION",
                        effect_val=0.85, g3={"outcome_direction": "higher_better", "p0": 0.8}, **kw)


def _g3_ni(**kw) -> dict:
    g = B._g3_checkpoint(hypothesis_type="non_inferiority", margin=0.1, effect_type="NI_PROPORTION",
                         effect_val=0.85, outcome_direction="higher_better", p0=0.8)
    g.update(kw)
    return g


def test_a03_ni_khop_thi_dat_lech_margin_gia_thuyet_chieu_la_block():
    assert _a03(artifact_text=_sap_ni(), g3_checkpoint=_g3_ni())["status"] == "PASS"
    for sua, nhan in (({"margin": 0.15}, "margin"), ({"hypothesis_type": "equivalence"}, "hypothesis_type"),
                      ({"outcome_direction": "lower_better"}, "chiều kết cục"), ({"p0": 0.7}, "p0")):
        row = _a03(artifact_text=_sap_ni(), g3_checkpoint=_g3_ni(**sua))
        assert row["status"] == "BLOCK" and nhan in row["evidence"], (sua, row)


def test_a03_ni_thieu_margin_la_review():
    text = _bo_dong(_sap_ni(), "**Biên (margin, Δ):**")
    row = _a03(artifact_text=text, g3_checkpoint=_g3_ni())
    assert row["status"] == "REVIEW" and "biên margin" in row["evidence"], row


def test_a03_md_thieu_va_lech_sd():
    text = B._fresh_sap(effect_type="MD", effect_val=5, sd=10)
    g3 = B._g3_checkpoint(effect_type="MD", effect_val=5, sd=10)
    assert _a03(artifact_text=text, g3_checkpoint=g3)["status"] == "PASS"
    row = _a03(artifact_text=_bo_dong(text, "Độ lệch chuẩn (SD) kết cục"), g3_checkpoint=g3)
    assert row["status"] == "REVIEW" and "SD kết cục" in row["evidence"]
    row = _a03(artifact_text=text, g3_checkpoint=dict(g3, sd=12))
    assert row["status"] == "BLOCK" and "SD" in row["evidence"]


# ════════════════════════════════════════════════════════════════════════════
# AUTO-04 — EPV/VIF + phương pháp biến cố hiếm
# ════════════════════════════════════════════════════════════════════════════

NHIEU = ("- **Chiến lược kiểm soát nhiễu:** chọn trước theo DAG "
         "(nguyên nhân của phơi nhiễm hoặc kết cục)")


def _van(s4: str = "- **Phương pháp:** Hồi quy logistic → OR", s5: str = "- EPV ≈ 20; VIF < 5",
         them: str = "", nhieu: str = NHIEU) -> str:
    return (f"### §4 PHÂN TÍCH CHÍNH\n{s4}\n\n### §5 PHÂN TÍCH ĐA BIẾN\n{nhieu}\n{s5}\n\n### §6 DỮ LIỆU THIẾU\n"
            f"- MAR\n{them}")


def _a04(text: str, design: str = "cohort", **kw) -> dict:
    return _auto(_cham(text, design=design, **kw), "G4-AUTO-04")


DONG_FIRTH = f"- **{NHAN}:** {G4Q.BIEN_CO_HIEM['firth'][0]}"
DONG_FIRTH_CUM = f"- **{NHAN}:** {G4Q.BIEN_CO_HIEM['firth_bootstrap_cum'][0]}"
DONG_FIRTH_DK = f"- **{NHAN}:** {G4Q.BIEN_CO_HIEM['firth_dk'][0]}"
S4_CUM = "- **Phương pháp:** Hồi quy logistic → OR\n- **Hiệu chỉnh cụm:** sai số chuẩn theo cụm phòng khám"


def test_a04_dinh_tinh_va_sr_ma_khong_ap_epv():
    assert _a04("### §5 CHIẾN LƯỢC MÃ HOÁ\n- mã hoá mở", design="qualitative")["status"] == "PASS"
    assert _a04("### §5 TỔNG HỢP\n- mô hình hiệu ứng ngẫu nhiên", design="sr_ma")["status"] == "PASS"


def test_a04_khong_nhac_epv_la_review_du_da_khai_bien_co_hiem():
    row = _a04(_van(s5=f"- Chọn biến theo DAG\n{DONG_FIRTH}"))
    assert row["status"] == "REVIEW" and "chưa nhắc EPV" in row["evidence"]


def test_a04_thieu_dong_bien_co_hiem_truoc_khi_ky_la_review():
    assert _a04(_van(s5=f"- EPV ≈ 20; VIF < 5\n{DONG_FIRTH}"))["status"] == "PASS"
    row = _a04(_van())
    assert row["status"] == "REVIEW" and "chưa khai phương pháp biến cố hiếm" in row["evidence"]


def test_a04_chi_con_o_thong_ke_vien_la_cho_nguoi():
    row = _a04(_van(s5=f"- EPV ≈ 20; VIF < 5\n{G4Q.DONG_KHUON_BIEN_CO_HIEM}"))
    assert row["status"] == "REVIEW" and row["evidence"].startswith("CHỜ NGƯỜI (STATISTICIAN): "), row


def test_a04_phuong_phap_co_dieu_kien_cho_thiet_ke_khong_ghep_cap_la_review():
    row = _a04(_van(s5=f"- EPV ≈ 20; VIF < 5\n{DONG_FIRTH_DK}"))
    assert row["status"] == "REVIEW" and "firth_dk" in row["evidence"], row


def test_a04_firth_thuong_cho_thiet_ke_cum_la_review():
    row = _a04(_van(s4=S4_CUM, s5=f"- EPV ≈ 20; VIF < 5\n{DONG_FIRTH}"))
    assert row["status"] == "REVIEW" and "thiết kế có cụm" in row["evidence"], row


def test_a04_bootstrap_cum_khi_khong_co_cum_la_review():
    row = _a04(_van(s5=f"- EPV ≈ 20; VIF < 5\n{DONG_FIRTH_CUM}"))
    assert row["status"] == "REVIEW" and "không có cấu trúc cụm" in row["evidence"], row


def test_a04_dong_firth_ktc_phat_trai_dong_bien_co_hiem_la_review():
    s5 = f"- EPV ≈ 20; VIF < 5\n{DONG_FIRTH_CUM}"
    assert _a04(_van(s4=S4_CUM, s5=s5))["status"] == "PASS"
    them = "### §9 PHÂN TÍCH ĐỘ NHẠY\n- Kết cục nhị phân: hồi quy Firth, KTC hợp lý có phạt\n"
    row = _a04(_van(s4=S4_CUM, s5=s5, them=them))
    assert row["status"] == "REVIEW" and "KTC hợp lý phạt" in row["evidence"], row


def test_a04_cat_ngang_mo_ta_khong_muc_tieu_phu_mien_bien_co_hiem():
    text = _van(s4="- **Phương pháp:** Ước lượng tỷ lệ + KTC 95% Wilson")
    assert _a04(text, design="cross_sectional")["status"] == "PASS"


def test_a04_thiet_ke_khong_hoi_quy_nhi_phan_mien_bien_co_hiem():
    assert _a04(_van(), design="diagnostic")["status"] == "PASS"


# ── chiến lược kiểm soát nhiễu (08/12/2026 — Hiemstra 2019, PMID 31818263) ────
S5_DU = f"- EPV ≈ 20; VIF < 5\n{DONG_FIRTH}"


def test_a04_quan_sat_khong_neu_chien_luoc_nhieu_la_review():
    for ma in ("cohort", "case_control"):
        row = _a04(_van(s5=S5_DU, nhieu=""), design=ma)
        assert row["status"] == "REVIEW" and "chưa nêu cách xử lý hiệu chỉnh nhiễu" in row["evidence"], (ma, row)
    row = _a04(_van(s5=S5_DU))
    assert row["status"] == "PASS" and "chiến lược kiểm soát nhiễu: «DAG»" in row["evidence"], row


def test_a04_chu_trong_o_giu_cho_khong_tinh_la_loi_khai():
    o = "- **Biến độc lập đưa vào:** [CẦN BÁC SĨ LIỆT KÊ — kèm lý do lâm sàng / DAG]"
    assert _a04(_van(s5=S5_DU, nhieu=o))["status"] == "REVIEW"


def test_a04_khai_ro_khong_suy_nhan_qua_duoc_nhan():
    for khai in ("- **Mục tiêu:** thăm dò, không suy nhân quả",
                 "- Không ước lượng tác động nhân quả của một phơi nhiễm chính",
                 "- Không biến nào được chọn với vai trò biến nhiễu",
                 "- Hiệu chỉnh bằng điểm xu hướng"):
        assert _a04(_van(s5=S5_DU, nhieu=khai))["status"] == "PASS", khai


def test_a04_chien_luoc_nhieu_khong_ap_cho_rct_va_cat_ngang_mo_ta():
    assert _a04(_van(s5=S5_DU, nhieu=""), design="rct")["status"] == "PASS"
    mo_ta = _van(s4="- **Phương pháp:** Ước lượng tỷ lệ + KTC 95% Wilson", s5=S5_DU, nhieu="")
    assert _a04(mo_ta, design="cross_sectional")["status"] == "PASS"
    co_phu = mo_ta + f"\n- **{G4Q.NHAN_GIA_THUYET_PHU}):** yếu tố liên quan\n"
    row = _a04(co_phu, design="cross_sectional")
    assert row["status"] == "REVIEW" and "hiệu chỉnh nhiễu" in row["evidence"], row


def test_a04_chien_luoc_nhieu_khong_ha_cap_sap_da_ky():
    row = _a04(_van(s5=S5_DU, nhieu=""), ledger_signed=True)
    assert row["status"] == "PASS" and "chỉ hiển thị; SAP sửa đổi phải khai" in row["evidence"], row


def test_hai_de_tai_that_qua_chot_nhieu():
    """§5 nguyên văn kiểu C1a (DAG) và BTM (khai không suy nhân quả) đều được nhận — luật mới không tạo việc giả."""
    c1a = ("Ba nhóm biến đã KHÓA theo lập luận nhân quả trên DAG (Phụ lục D đề cương) — KHÔNG chọn bằng ngưỡng p "
           "đơn biến")
    btm = ("MT3 không ước lượng tác động nhân quả của một phơi nhiễm chính nên không biến nào được chọn với vai trò "
           "biến nhiễu")
    assert G4Q.chien_luoc_nhieu_sap(c1a) == "DAG"
    assert G4Q.chien_luoc_nhieu_sap(btm)
    assert G4Q.chien_luoc_nhieu_sap("Tuổi, HbA1c — EPV=15 cho 8 biến, VIF<5") is None


def test_co_so_chuan_g4_khai_sap_quan_sat():
    """Căn cứ của chốt nhiễu phải nằm trong cơ sở chuẩn của cổng (lớp quy chuẩn Q1 đọc STANDARDS_BASIS)."""
    pmid = {b.get("pmid") for b in G4Q.STANDARDS_BASIS}
    assert {"29260229", "31818263", "30840181"} <= pmid


# ════════════════════════════════════════════════════════════════════════════
# AUTO-05 · AUTO-06 · AUTO-07 · AUTO-08
# ════════════════════════════════════════════════════════════════════════════

def _muc(so: str, than: str) -> str:
    return f"### §{so} MỤC\n{than}\n\n### §99 KẾT\n- x\n"


def test_a05_dinh_tinh_mien_sr_ma_o_trong_la_review():
    assert _auto(_cham(_muc(6, "- bão hoà"), design="qualitative"), "G4-AUTO-05")["status"] == "PASS"
    assert _auto(_cham(_muc(6, "- [CẦN BÁC SĨ ĐIỀN]"), design="sr_ma"), "G4-AUTO-05")["status"] == "REVIEW"


def test_a05_o_trong_va_mat_co_che_la_review():
    assert _auto(_cham(_muc(6, "- MAR; biến: tuổi, giới")), "G4-AUTO-05")["status"] == "PASS"
    assert _auto(_cham(_muc(6, "- MAR; biến: [CẦN BÁC SĨ ĐIỀN]")), "G4-AUTO-05")["status"] == "REVIEW"
    row = _auto(_cham(_muc(6, "- Gán đa trị 20 lần; biến: tuổi, giới")), "G4-AUTO-05")
    assert row["status"] == "REVIEW" and "MCAR/MAR/MNAR" in row["evidence"]


def _a06(than: str) -> dict:
    return _auto(_cham(_muc(8, than), g3_checkpoint={"design_code": "cohort", "alpha": 0.05}), "G4-AUTO-06")


def test_a06_rong_va_o_trong_la_review():
    assert _a06("")["status"] == "REVIEW"
    assert _a06("- [CẦN BỔ SUNG]")["status"] == "REVIEW"
    assert _a06("- Một kết cục chính, không hiệu chỉnh")["status"] == "PASS"


def test_a06_bonferroni_so_hoc():
    assert _a06("- Bonferroni cho 4 kết cục: alpha điều chỉnh = 0.02")["status"] == "REVIEW"
    assert _a06("- Bonferroni cho 4 kết cục chính: alpha gốc 0.05, alpha điều chỉnh = 0.0125")["status"] == "PASS"
    row = _a06("- Hiệu chỉnh Bonferroni")
    assert row["status"] == "REVIEW" and "không đọc được" in row["evidence"]


def test_a07_rong_va_o_trong_la_review():
    assert _auto(_cham(_muc(7, "")), "G4-AUTO-07")["status"] == "REVIEW"
    assert _auto(_cham(_muc(7, "- [CẦN BÁC SĨ]")), "G4-AUTO-07")["status"] == "REVIEW"
    assert _auto(_cham(_muc(7, "- Tuổi <65/≥65 — TIỀN ĐỊNH")), "G4-AUTO-07")["status"] == "PASS"


def _a08(pm: str, seed: str, design: str = "cohort") -> dict:
    than = f"- **Phần mềm:** {pm}\n- **Random seed:** {seed}"
    return _auto(_cham(_muc(10, than), design=design), "G4-AUTO-08")


def test_a08_phan_mem_seed():
    assert _a08("R 4.3.1", "set.seed(2026)")["status"] == "PASS"
    assert _a08("R 4.3.1 [CẦN XÁC NHẬN]", "set.seed(2026)")["status"] == "REVIEW"
    assert _a08("OK", "seed 2026")["status"] == "REVIEW", "phiên bản phải ở dòng Phần mềm"
    assert _a08("OK, seed 42", "42")["status"] == "REVIEW", "«seed 42» không phải phiên bản phần mềm"


def test_a08_seed_khong_ap_dung_chi_cho_dinh_tinh_sr_ma():
    assert _a08("R 4.3", "KHÔNG ÁP DỤNG", design="qualitative")["status"] == "PASS"
    assert _a08("R 4.3", "KHÔNG ÁP DỤNG", design="cohort")["status"] == "REVIEW"


# ════════════════════════════════════════════════════════════════════════════
# AUTO-09 · AUTO-10 · AUTO-11
# ════════════════════════════════════════════════════════════════════════════

def test_a09_margin_ni():
    ni = B._g3_checkpoint(hypothesis_type="non_inferiority", margin=None)
    assert _auto(B._evaluate(g3_checkpoint=ni), "G4-AUTO-09")["status"] == "BLOCK"
    co = B._g3_checkpoint(hypothesis_type="non_inferiority", margin=0.1)
    chi_bien_minh = B._meta(g3_overrides={"margin_justification": "MCID 10%"})
    assert _auto(B._evaluate(g3_checkpoint=co, meta=chi_bien_minh), "G4-AUTO-09")["status"] == "REVIEW"
    nguon_o_trong = B._meta(g3_overrides={"margin_justification": "MCID 10%", "margin_source": "[CẦN BỔ SUNG]"})
    assert _auto(B._evaluate(g3_checkpoint=co, meta=nguon_o_trong), "G4-AUTO-09")["status"] == "REVIEW"
    du = B._meta(g3_overrides={"margin_justification": "MCID 10%", "margin_source": "PMID 12345678"})
    assert _auto(B._evaluate(g3_checkpoint=co, meta=du), "G4-AUTO-09")["status"] == "PASS"


def test_a10_muc_bat_buoc_cu_con_o_trong_ha_cap_ca_khi_da_ky():
    text = _thay(_sap(), "Tuổi, HbA1c —", "Tuổi, [CẦN BÁC SĨ LIỆT KÊ] —")
    r = B._evaluate(artifact_text=text, ledger_signed=True)
    assert _auto(r, "G4-AUTO-10")["status"] == "REVIEW"
    assert r["status"] == G4Q.STATUS_DRAFT
    assert B._evaluate(artifact_text=text, ledger_signed=False)["status"] == G4Q.STATUS_DRAFT


def test_a10_sap_da_ky_chi_thieu_muc_moi_khong_ha_cap():
    import test_g4_hoan_thien_20261004 as H  # noqa: PLC0415

    text = H._bo_muc(_sap(), "§9")
    r = B._evaluate(artifact_text=text, ledger_signed=True)
    assert _auto(r, "G4-AUTO-10")["status"] == "REVIEW"
    assert r["status"] == G4Q.STATUS_LOCKED, r["status"]


def test_a10_o_gui_dich_danh_nguoi_la_cho_nguoi():
    text = _thay(_sap(), "Tuổi, HbA1c —", "Tuổi, [CẦN CHỦ NHIỆM XÁC NHẬN] —")
    row = _auto(B._evaluate(artifact_text=text, ledger_signed=False), "G4-AUTO-10")
    assert row["evidence"].startswith("CHỜ NGƯỜI (PI): "), row


def test_a10_g1_khai_pls_sem_ma_sap_thieu_khoi_la_review():
    meta = B._meta()
    meta["gate_params"]["G1"] = {"pls_sem": {"mo_hinh_do_luong": {"X": ["x1", "x2"]}}}
    row = _auto(B._evaluate(meta=meta), "G4-AUTO-10")
    assert row["status"] == "REVIEW" and "PLS-SEM" in row["evidence"], row


def _a11(meta, text=None) -> dict:
    return _auto(B._evaluate(meta=meta, **({"artifact_text": text} if text else {})), "G4-AUTO-11")


def test_a11_ket_cuc_chinh():
    m = B._meta()
    m["gate_params"]["G1"] = {"primary_outcome": "Tử vong do mọi nguyên nhân sau 5 năm"}
    assert _a11(m)["status"] == "REVIEW"
    m["gate_params"]["G1"] = {"primary_outcome": {"name": "Tỷ lệ nhập viện tim mạch trong 12 tháng",
                                                  "measure": "tỷ lệ"}}
    assert _a11(m)["status"] == "PASS", "kết cục G1 dạng dict lấy «name»"
    m["gate_params"]["G1"] = {"primary_outcome": "Tỷ lệ nhập viện tim mạch trong 12 tháng"}
    m["gate_params"]["G0"] = {"primary_outcome": "Tử vong do mọi nguyên nhân sau 5 năm"}
    assert _a11(m)["status"] == "PASS", "kết cục ghim ở G1 được ưu tiên hơn G0"


def test_a11_muc_2_con_o_trong_nhuong_auto10():
    m = B._meta()
    m["gate_params"]["G1"] = {"primary_outcome": "Tử vong do mọi nguyên nhân sau 5 năm"}
    text = _thay(_sap(), "- **Kết cục phụ 1:** Tử vong toàn bộ — biến `tu_vong`; phân tích: tỷ lệ từng nhóm, RR kèm "
                         "KTC 95%  ", "- **Kết cục phụ 1:** [CẦN BÁC SĨ ĐIỀN]  ")
    row = _a11(m, text)
    assert row["status"] == "PASS" and "G4-AUTO-10" in row["evidence"], row


# ════════════════════════════════════════════════════════════════════════════
# AUTO-12 · AUTO-13 · AUTO-14 · AUTO-15 · AUTO-16
# ════════════════════════════════════════════════════════════════════════════

def test_a12_g3_cham_song():
    assert _auto(B._evaluate(g3_song=None), "G4-AUTO-12")["status"] == "REVIEW"
    assert _auto(B._evaluate(g3_song=G3_DRAFT), "G4-AUTO-12")["status"] == "REVIEW"
    chan = {"muc": "BLOCKED", "status": "BLOCKED", "bao_cao": {"automatic_criteria": []}}
    assert _auto(B._evaluate(g3_song=chan), "G4-AUTO-12")["status"] == "BLOCK"
    kdd = {"muc": CS.KHONG_DO_DUOC, "status": "?", "ly_do": "thiếu tệp"}
    assert _auto(B._evaluate(g3_song=kdd), "G4-AUTO-12")["status"] == "REVIEW"


def _p5(text: str, kq: str, pt: str) -> str:
    text = re.sub(r"║ KQ chính  : [^║]*║", f"║ KQ chính  : {kq} ║", text)
    return re.sub(r"║ Phân tích : [^║]*║", f"║ Phân tích : {pt} ║", text)


def test_a13_chung_chi_khoa():
    base = dict(hop_dong_loi=[])
    assert _auto(B._evaluate(**base), "G4-AUTO-13")["status"] == "PASS"
    khong_p5 = _sap().split("## PHẦN 5")[0]
    assert _auto(B._evaluate(artifact_text=khong_p5, **base), "G4-AUTO-13")["status"] == "REVIEW"
    o_trong = _p5(_sap(), "Tỷ lệ nhập viện tim mạch trong 12 tháng", "[CẦN BÁC SĨ ĐIỀN — quần thể phân tích]")
    assert _auto(B._evaluate(artifact_text=o_trong, **base), "G4-AUTO-13")["status"] == "REVIEW"
    khac = _p5(_sap(), "Tử vong toàn bộ sau năm năm theo dõi dài hạn", "Intention-to-treat (ITT)")
    assert _auto(B._evaluate(artifact_text=khac, **base), "G4-AUTO-13")["status"] == "REVIEW"


def test_a13_hop_dong_sap_may_doc():
    assert _auto(B._evaluate(hop_dong_loi=None), "G4-AUTO-13")["status"] == "REVIEW"
    row = _auto(B._evaluate(hop_dong_loi=["băm trong chứng chỉ khác tệp hợp đồng"]), "G4-AUTO-13")
    assert row["status"] == "REVIEW" and "băm trong chứng chỉ" in row["evidence"]


def _a14(text: str, meta: dict | None = None) -> dict:
    g3 = {"design_code": "cohort", "n_adjusted": 400, "confirmed_n": 300}
    return _auto(_cham(text, g3_checkpoint=g3, meta=meta or {}), "G4-AUTO-14")


def test_a14_thieu_luc():
    giai = {"gate_params": {"G3": {"underpowered_acceptance_justification": "Thí điểm — báo cáo ước lượng"}}}
    assert _a14("§12 N = 300")["status"] == "REVIEW"
    assert _a14("N ở trên lớn hơn mức tối thiểu", giai)["status"] == "BLOCK"
    assert _a14("N = 300", giai)["status"] == "REVIEW", "SAP phải NÓI THẬT là thấp hơn N tối thiểu"
    assert _a14(f"N = 300 — {G4Q.NHAN_LOAI_THIEU_LUC}")["status"] == "REVIEW", "thiếu giải trình người thật"
    assert _a14(f"N = 300 — {G4Q.NHAN_LOAI_THIEU_LUC}", giai)["status"] == "PASS"


def test_a15_estimand_rct():
    assert _auto(B._evaluate(dac_ta={"estimand": {}}), "G4-AUTO-15")["status"] == "REVIEW"
    sai = dict(B._ESTIMAND, variable="Tử vong do mọi nguyên nhân")
    assert _auto(B._evaluate(dac_ta={"estimand": sai}), "G4-AUTO-15")["status"] == "REVIEW"
    khong_qt = _thay(_sap(), "**Quần thể phân tích CHÍNH:**", "**Quần thể phân tích:**")
    row = _auto(B._evaluate(artifact_text=khong_qt), "G4-AUTO-15")
    assert row["status"] == "REVIEW" and "Quần thể phân tích CHÍNH" in row["evidence"]


def test_a15_doc_estimand_tu_dac_ta_g1_khoa():
    r = B._evaluate()  # dac_ta có estimand, gate_params.G1 rỗng
    assert _auto(r, "G4-AUTO-15")["status"] == "PASS"


def test_a16_bien_the_thiet_ke(monkeypatch):
    import bien_the_thiet_ke as BT  # noqa: PLC0415

    monkeypatch.setattr(BT, "khoi", lambda meta: {"ma": "its"})
    monkeypatch.setattr(BT, "kiem_sap", lambda meta, text: ["§18 thiếu mô hình tự tương quan"])
    row = _auto(B._evaluate(), "G4-AUTO-16")
    assert row["status"] == "REVIEW" and "tự tương quan" in row["evidence"]


# ════════════════════════════════════════════════════════════════════════════
# HUMAN-01 … HUMAN-08
# ════════════════════════════════════════════════════════════════════════════

def _h(ma: str, **kw) -> dict:
    return _auto(B._evaluate(**kw), ma)


def test_h01_h02_so_cai_va_pham_vi_khoa():
    assert _h("G4-HUMAN-01", ledger_signed=False)["status"] == "REVIEW"
    assert _h("G4-HUMAN-02", signature_scope="shared")["status"] == "REVIEW"
    assert _h("G4-HUMAN-02", signature_scope=None)["status"] == "REVIEW"
    assert _h("G4-HUMAN-02", signature_scope="role")["status"] == "PASS"


def test_h03_doi_chieu_theo_vai():
    f = G4Q._doi_chieu_doc_lap_g4
    st, ev = f({}, {"G4/PI": "PI-01"})
    assert st == "REVIEW" and "chưa có bản ký G4 của vai thống kê viên" in ev
    assert f({}, {"G4/STATISTICIAN": "", "G4/PI": "PI-01"})[0] == "REVIEW"
    assert f({}, {"G4/STATISTICIAN": "An Nguyen", "G2/PI": "an-nguyen"})[0] == "REVIEW"
    assert f({}, {"G4/STATISTICIAN": "STAT-01", "G5/STATISTICIAN": "STAT-01", "G4/PI": "PI-01"})[0] == "PASS"


def test_h03_doi_chieu_kieu_cu_theo_cong():
    f = G4Q._doi_chieu_doc_lap_g4
    assert f({"G4": "X-01", "G5": "x01"}, None)[0] == "REVIEW"
    assert f({"G2": "IRB"}, None)[0] == "REVIEW"
    assert f({"G4": "STAT", "G2": "IRB"}, None)[0] == "PASS"


def test_h03_ban_ky_moi_nhat_va_chi_approved():
    def ky(ref, ts, quyet="APPROVED"):
        return {"gate_id": "G4", "decision": quyet, "reviewer_role": "STATISTICIAN", "timestamp_utc": ts,
                "reviewer_ref": ref}
    assert G4Q.doc_ban_ky_theo_vai([ky("CU", "2026-01-01"), ky("MOI", "2026-02-01")])["G4/STATISTICIAN"] == "MOI"
    assert G4Q.doc_ban_ky_theo_vai([ky("A", "2026-01-01"), ky("B", "2026-02-01", "REJECTED")]) == \
        {"G4/STATISTICIAN": "A"}


def test_h03_chi_hien_thi_sau_khi_ky():
    r = B._evaluate(ban_ky_theo_vai={"G4/STATISTICIAN": "AN", "G4/PI": "an"})
    assert _auto(r, "G4-HUMAN-03")["status"] == "REVIEW"
    assert r["status"] == G4Q.STATUS_LOCKED


def test_h04_h05_xac_nhan_phai_dung_true():
    assert _h("G4-HUMAN-04", meta=B._meta({"epv_vif_reviewed": False}))["status"] == "REVIEW"
    assert _h("G4-HUMAN-04", meta=B._meta({"epv_vif_reviewed": "true"}))["status"] == "REVIEW"
    assert _h("G4-HUMAN-05", meta=B._meta({"missing_data_mechanism_confirmed": False}))["status"] == "REVIEW"


@pytest.mark.parametrize("g4,top,ly_do", [
    ({"subgroup_multiplicity_predefined_confirmed": False}, {}, "chưa bật"),
    ({"reviewed_at": "15/09/2026"}, {}, "không phải ISO"),
    ({"reviewed_at": "2026-11-01T08:00:00+00:00"}, {"data_lock_date": "9/12/2026"}, "data_lock_date"),
    ({"reviewed_at": None}, {"data_lock_date": "2026-12-01"}, "không có reviewed_at"),
    ({"reviewed_at": "2026-09-01T08:00:00+00:00"}, {"data_lock_date": "2026-08-01"}, "HARKing"),
])
def test_h06_tien_dinh_truoc_khoa_du_lieu(g4, top, ly_do):
    row = _h("G4-HUMAN-06", meta=B._meta(g4, top_level=top))
    assert row["status"] == "REVIEW" and ly_do in row["evidence"], row


def test_h06_ky_so_cai_sau_khoa_du_lieu_khong_amendment():
    meta = B._meta({"reviewed_at": "2026-11-20T08:00:00+00:00"}, top_level={"data_lock_date": "2026-12-01"})
    row = _h("G4-HUMAN-06", meta=meta, ledger_signed=True, ledger_lock_timestamp="2026-12-05T08:00:00Z")
    assert row["status"] == "REVIEW" and "SAU ngày khoá dữ liệu" in row["evidence"], row


PHAN4 = ("## PHẦN 4 — THAY ĐỔI SAU KHI KHÓA\n\n| Ngày | Mô tả thay đổi | Loại | Người duyệt |\n|---|---|---|---|\n"
         "| 2026-12-04 | {mo_ta} | SAP AMENDMENT | PI |\n\n## PHẦN 5 — X\n")


def test_ky_sau_khoa_du_lieu():
    f = G4Q.ky_sau_khoa_du_lieu
    assert f(PHAN4.format(mo_ta="Thêm phân tích độ nhạy"), "2026-12-01", "2026-12-05") is None
    assert f(PHAN4.format(mo_ta="[CẦN MÔ TẢ]"), "2026-12-01", "2026-12-05")
    assert "không đúng dạng ISO YYYY-MM-DD" in (f("", "01/12/2026", "2026-12-05") or "")
    assert "thời điểm ký" in (f("", "2026-12-01", "05/12/2026") or "")


def test_h07_vai_phai_thuoc_nhom_thong_ke_pi():
    assert _h("G4-HUMAN-07", meta=B._meta({"reviewed_by_role": "DATA_MANAGER"}))["status"] == "REVIEW"


def test_h08_xac_nhan_gan_dau_noi_dung():
    assert _h("G4-HUMAN-08", meta=B._meta({"dau_van_tay_chot": "0" * 16}))["status"] == "REVIEW"
    text = _sap()
    ky_tay = text.replace("Chủ nhiệm đề tài: _________________________", "Chủ nhiệm đề tài: BS. Nguyễn Văn A______")
    assert ky_tay != text and G4Q.dau_van_tay_g4(ky_tay) == G4Q.dau_van_tay_g4(text), \
        "ký tay ở chứng chỉ (PHẦN 5) không làm mất xác nhận phương pháp (PHẦN 3)"


# ════════════════════════════════════════════════════════════════════════════
# Tổng hợp trạng thái · checkpoint · loại §12
# ════════════════════════════════════════════════════════════════════════════

def test_tong_hop_bon_trang_thai():
    assert B._evaluate()["status"] == G4Q.STATUS_LOCKED
    assert B._evaluate(ledger_signed=False)["status"] == G4Q.STATUS_READY
    assert B._evaluate(g3_song=G3_DRAFT)["status"] == G4Q.STATUS_DRAFT


def test_tong_hop_auto11_chi_hien_thi_sau_khi_ky():
    m = B._meta()
    m["gate_params"]["G1"] = {"primary_outcome": "Tử vong do mọi nguyên nhân sau 5 năm"}
    assert B._evaluate(meta=m)["status"] == G4Q.STATUS_LOCKED
    assert B._evaluate(meta=m, ledger_signed=False)["status"] == G4Q.STATUS_DRAFT


def test_refresh_checkpoint_g4_lock_date(tmp_path):
    (tmp_path / "G4_checkpoint.json").write_text(json.dumps({"g4_lock_date": "2026-01-01T00:00:00Z"}),
                                                 encoding="utf-8", newline="\n")
    G4Q.refresh_checkpoint(study="S", out_dir=tmp_path, report={"status": G4Q.STATUS_DRAFT},
                           quality_report_path=Path("x"), ledger_lock_timestamp="2026-02-01T00:00:00Z")
    assert json.loads((tmp_path / "G4_checkpoint.json").read_text(encoding="utf-8"))["g4_lock_date"] is None
    G4Q.refresh_checkpoint(study="S", out_dir=tmp_path, report={"status": G4Q.STATUS_LOCKED},
                           quality_report_path=Path("x"), ledger_lock_timestamp="2026-02-01T00:00:00Z")
    assert json.loads((tmp_path / "G4_checkpoint.json").read_text(encoding="utf-8"))["g4_lock_date"] == \
        "2026-02-01T00:00:00Z"


def test_loai_muc_12():
    assert G4Q.loai_muc_12("cross_sectional", {"effect_type": "PREVALENCE"}) == "chinh_xac"
    assert G4Q.loai_muc_12("systematic_review", {}) == "khong_power"
    assert G4Q.loai_muc_12("qualitative", {}) == "dinh_tinh"
    assert G4Q.loai_muc_12("cohort", {"effect_type": "RR"}) == "power"


# ════════════════════════════════════════════════════════════════════════════
# guardrail() của run_g4_auto — chạy lại trên văn bản sống ở G4-AUTO-00
# ════════════════════════════════════════════════════════════════════════════

NEN_GUARD = "DRAFT — CHỜ KÝ\nTRẠNG THÁI: DRAFT\nCần bác sĩ kiểm chứng.\n"


def _loi(text: str) -> list:
    return R4.guardrail(text)[0]


def test_guardrail_nen_sach():
    assert _loi(NEN_GUARD) == []


@pytest.mark.parametrize("text,luat", [
    (NEN_GUARD + "APPROVED_EXTERNALLY\n", "R3"),
    ("CHỜ KÝ\nCần bác sĩ kiểm chứng.\n", "R4"),
    ("DRAFT — CHỜ KÝ\nTRẠNG THÁI: DRAFT\n", "R7"),
    (NEN_GUARD + "SAP đã khóa thành công.\n", "R3"),
])
def test_guardrail_bat_loi(text, luat):
    assert any(e.startswith(luat) for e in _loi(text)), _loi(text)


def test_guardrail_cau_quy_trinh_va_dong_cho_ky_khong_phai_cong_bo():
    assert _loi(NEN_GUARD + "Nếu SAP đã được duyệt bởi PI, hệ thống sẽ cập nhật.\n") == []
    assert _loi(NEN_GUARD + "SAP đã được duyệt [CẦN PI KÝ]\n") == []
