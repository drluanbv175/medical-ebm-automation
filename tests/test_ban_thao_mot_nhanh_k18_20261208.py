"""Bản thảo G7 của biến thể một nhánh / trước–sau / can thiệp có nhóm chứng — 08/12/2026 (việc 3, lỗi phán
`kiem_gia_lap_16` 0/3 sau khi siết TREND 8/10/15 khỏi xanh giả).

Đọc bản thảo lượt trọn vòng thấy bốn chỗ bộ sinh viết THIẾU hoặc SAI sự thật — sửa tại nguồn, không nới tiêu chí:
(a) G7 không đọc kết quả loại «mot_nhanh» của G6 ⇒ §3 kết cục chính và §5 độ nhạy in «chưa có thông tin» dù G6 đã tính
    đủ (`_khoi_mot_nhanh_g6`); số KTC/p của thiết kế Simon không đổi sang quy ước tiếng Việt vì chữ «giai đoạn» đứng
    ngay trước số bị `quet_dien_sai_kieu` coi là số hiệu tham chiếu;
(b) SAP §12 in «Alpha (two-sided)» cho thiết kế Simon kiểm định MỘT phía ⇒ bản thảo «α = 0,05 (hai phía)»;
(c) TREND 2004 mục 10 (đơn vị phân tích) và 15 (tương đồng ban đầu) đã khoá ở SAP §1/§3 nhưng bản thảo không có câu;
    câu cố định «mọi ước lượng kèm 95%CI» sai với KTC chính 90% của thiết kế Simon;
(d) STROBE 12d (xử lý mất theo dõi) — khuôn thuần tập chỉ nói khi phân tích sống còn.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import bien_the_thiet_ke as BTTK  # noqa: E402
import hop_dong_sap as HD  # noqa: E402
import kiem_chuan_de_cuong_theo_muc as K17  # noqa: E402
import mo_hinh_mot_nhanh as M  # noqa: E402
import quyet_dinh_da_chot as QD  # noqa: E402
import run_g7_auto as G7  # noqa: E402
import tieu_chi_chuan_de_cuong as TC  # noqa: E402


def _hang(x1: int, n1: int, x2: int, n2: int) -> list[dict]:
    return ([{"y": 1, "gd": 1}] * x1 + [{"y": 0, "gd": 1}] * (n1 - x1)
            + [{"y": 1, "gd": 2}] * x2 + [{"y": 0, "gd": 2}] * (n2 - x2))


def _tom_tat(kq: dict, loc: str | None = None) -> dict:
    """Tóm tắt G6 tối thiểu của loại «mot_nhanh» (đúng khoá `phan_tich_thiet_ke_dac_thu` ghi)."""
    tt = {"loai_dac_thu": "mot_nhanh", "dac_thu": kq, "thieu_theo_bien": {"y": 0, "gd": 0}, "n_loai_thieu": 0}
    if loc:
        tt["loc"] = loc
    return tt


def _meta(ma: str) -> dict:
    k = {"ma": ma}
    if ma == "before_after":
        k["co_mau"] = {"tham_so": {"ghep_cap": True}}
    return {"gate_params": {"G1": {"design": "cohort", "bien_the_thiet_ke": k}}}


def _sap(ma: str | None) -> str:
    import run_g4_auto as G4  # noqa: PLC0415

    meta = _meta(ma) if ma else {"gate_params": {"G1": {"design": "cohort"}}}
    return G4.generate("S", "Chủ đề", "cohort", "cohort", "STROBE", 46, 0.05, 0.8, 1.67, "RR", "2026-12-08",
                       hon_hop=meta)


# ─────────────────────────────── (a) khối kết quả một nhánh của G7 ───────────────────────────────
def test_khoi_simon_chep_dung_so_g6_va_doi_quy_uoc_tieng_viet():
    kq = M.phan_tich(_hang(6, 15, 19, 31), "y", 0.30, n1=15, r1=5, n_ke_hoach=46, r=18, giai_doan="gd")
    tt = _tom_tat(kq)
    van = json.dumps(tt, ensure_ascii=False)
    dong = G7._khoi_dac_thu_g6("mot_nhanh", kq, "G6_analysis_summary.json", chinh="mot_nhanh", tom=tt)
    txt = "\n".join(dong)
    assert G7.kiem_so_trich_g6(txt, van) == []  # mọi số nguyên văn G6
    hien = "\n".join(G7.hien_so_g6(dong))
    # không còn số máy dấu chấm thập phân dài (KTC/p sau chữ «giai đoạn» từng bị bỏ qua)
    assert not re.search(r"\d\.\d{5,}", hien), hien
    assert "| Cỡ mẫu giai đoạn đầu (n1) | 15 |" in hien and "| Ngưỡng bác bỏ H0 (r) | 18 |" in hien
    assert "bác bỏ H0 (π ≤ p0)" in hien and "không bác bỏ" not in hien
    # STROBE 14b: thiếu theo từng biến — mẫu của K18
    assert re.search(r"thiếu[^.\n]{0,60}(\d|biến|ở)", hien)


def test_khoi_mot_giai_doan_cua_phan_tich_do_nhay():
    kq = M.phan_tich(_hang(12, 30, 0, 0), "y", 0.25)
    tt = _tom_tat(kq, loc="tai_kham_t6 == 1")
    dong = G7._khoi_dac_thu_g6("mot_nhanh", kq, "G6_DN_x_analysis_summary.json", chinh=None, tom=tt)
    txt = "\n".join(dong)
    assert G7.kiem_so_trich_g6(txt, json.dumps(tt, ensure_ascii=False)) == []
    assert "nhị thức chính xác" in txt and "Simon" not in txt.split("\n", 1)[1]


def test_khoi_khong_in_90_phan_tram_tu_che():
    """Mức KTC chép từ `muc_ktc_chinh` (0.9) — không in «90%» là số không có trong tóm tắt G6."""
    kq = M.phan_tich(_hang(6, 15, 19, 31), "y", 0.30, n1=15, r1=5, n_ke_hoach=46, r=18, giai_doan="gd")
    kq["phuong_phap"] = "tỷ lệ đáp ứng so với p0"  # bỏ chữ của bộ máy để chỉ đo phần G7 tự viết
    txt = "\n".join(G7._khoi_dac_thu_g6("mot_nhanh", kq, "t.json", chinh="mot_nhanh", tom=_tom_tat(kq)))
    assert "90%" not in txt


@pytest.mark.parametrize("doi, mong", [({}, "mot_nhanh"), ({"p0": 0.25}, None), ({"outcome": "khac"}, None),
                                       ({"loc": "tai_kham_t6 == 1"}, None)])
def test_nhan_phan_tich_chinh_mot_nhanh_chi_khi_khop_dac_ta(doi, mong):
    kq = M.phan_tich(_hang(6, 15, 19, 31), "y", 0.30, n1=15, r1=5, n_ke_hoach=46, r=18, giai_doan="gd")
    tt = _tom_tat(kq)
    tt["dac_thu"]["cot"] = {"outcome": "y", "giai_doan": "gd"}
    ts = {"loai_dac_thu": "mot_nhanh", "outcome": "y", "giai_doan": "gd", "p0": 0.30}
    ts.update({k: v for k, v in doi.items() if k != "loc"})
    if "loc" in doi:  # tóm tắt của phân tích độ nhạy mang bộ lọc — không phải phân tích chính
        tt["dac_ta_phan_tich"] = {"loc": doi["loc"]}
    assert G7._phan_tich_chinh_g6(tt, ts) == mong


# ─────────────────────────────── (b) số phía của α ở SAP §12 ───────────────────────────────
def test_sap_mot_nhanh_alpha_mot_phia_theo_thiet_ke_simon():
    sap = _sap("single_arm")
    assert "- **Alpha (one-sided):** 0,05" in sap and "Alpha (two-sided)" not in sap
    assert HD.tom_tat_g7({"noi_dung": HD.rut_noi_dung(sap)})["alpha_phia"] == "một phía"


@pytest.mark.parametrize("ma", [None, "before_after", "quasi_experimental"])
def test_sap_khong_khai_so_phia_giu_hai_phia(ma):
    assert "- **Alpha (two-sided):** 0,05" in _sap(ma)


def test_so_phia_la_bi_bo_qua(monkeypatch):
    goc = BTTK.sap_g4
    monkeypatch.setattr(BTTK, "sap_g4", lambda meta, k: "ba-phia" if k == "alpha_phia" else goc(meta, k))
    assert "- **Alpha (two-sided):** 0,05" in _sap("single_arm")


# ─────────────────────────────── (c) TREND 10/15 và trình bày KTC ───────────────────────────────
def _yeu_to(ma: str, ten: str) -> str:
    return {y.ten: y.mau for y in TC._TREND[ma][3]}[ten]


@pytest.mark.parametrize("ma", ["single_arm", "before_after", "quasi_experimental"])
def test_hop_dong_chuyen_don_vi_phan_tich_sang_g7(ma):
    tt = HD.tom_tat_g7({"noi_dung": HD.rut_noi_dung(_sap(ma))})
    assert re.search(_yeu_to("10", "đơn vị phân tích"), tt["quan_the"], re.I)
    assert "phơi nhiễm" not in tt["quan_the"]


def test_hop_dong_khuon_thuan_tap_khong_co_quan_the():
    assert "quan_the" not in HD.tom_tat_g7({"noi_dung": HD.rut_noi_dung(_sap(None))})


@pytest.mark.parametrize("ma", ["single_arm", "before_after"])
def test_tuong_dong_ban_dau_chi_lay_menh_de_va_dat_trend_15(ma):
    td = HD.tom_tat_g7({"noi_dung": HD.rut_noi_dung(_sap(ma))})["tuong_dong"]
    assert re.search(_yeu_to("15", "tương đồng ban đầu"), td, re.I)
    assert "p0" not in td  # dòng §3 của một nhánh còn câu so với p0 — không chép cả dòng


def test_muc_phan_tich_in_don_vi_va_trinh_bay_ktc_cua_sap():
    sap = HD.tom_tat_g7({"noi_dung": HD.rut_noi_dung(_sap("single_arm"))})
    khung = G7.khung_theo_thiet_ke_g7("cohort", None, sap)
    txt = "\n".join(khung["muc_phan_tich"]("kế hoạch phân tích thống kê (SAP) đã khoá", "PP. ", "",
                                           "α = 0,05 (một phía)"))
    assert "Quần thể và đơn vị phân tích (SAP §1): mọi người đủ tiêu chuẩn" in txt
    assert "trình bày ước lượng theo SAP §4: ước lượng không chệch trung vị kèm KTC 90%" in txt
    assert "mọi ước lượng kèm 95%CI" not in txt


def test_muc_phan_tich_thuan_tap_giu_cau_95_va_khong_them_quan_the():
    sap = HD.tom_tat_g7({"noi_dung": HD.rut_noi_dung(_sap(None))})
    txt = "\n".join(G7.khung_theo_thiet_ke_g7("cohort", None, sap)["muc_phan_tich"]("SAP", "PP. ", "", "α = 0,05"))
    assert "mọi ước lượng kèm 95%CI" in txt and "Quần thể và đơn vị phân tích" not in txt


def test_ban_thao_dat_cau_tuong_dong_ngay_sau_bang_1():
    td = "không có nhóm đồng thời nên không đánh giá tương đồng ban đầu giữa các nhóm"
    assert G7._dong_tuong_dong_g7({"tuong_dong": td})[0] == (
        "*Tương đồng ban đầu (SAP §3 đã khoá):* Không có nhóm đồng thời nên không đánh giá tương đồng ban đầu giữa "
        "các nhóm.  ")
    assert G7._dong_tuong_dong_g7({}) == [] and G7._dong_tuong_dong_g7(None) == []
    tham_so = dict(study="X", topic="Chủ đề", n_sr=1, n_rct=1, n_guideline=0, research_gaps=["g"], pmids=["11111111"],
                   pmid_meta={}, design_code="cohort", design_primary="Thiết kế", reporting_std="STROBE",
                   irb_number="GL-1/2026", icf_version="1.0", registration="Không đăng ký", n_total=46, n_adjusted=46,
                   alpha=0.05, power=0.8, effect_val=None, effect_type="", formula_used="", g4_status="LOCKED",
                   g4_lock_date="2026-11-01", target_journal="J", word_limit=3500, run_date="2026-12-08",
                   sap_tom_tat={"tuong_dong": td})
    kq = G7.generate_manuscript(**tham_so).split("## III. KẾT QUẢ", 1)[1].split("## IV.", 1)[0]
    assert kq.index("*Tương đồng ban đầu (SAP §3 đã khoá):*") > kq.index("**§2 Đặc điểm nền — Bảng 1:**")
    assert re.search(_yeu_to("15", "tương đồng ban đầu"), kq, re.I)


# ─────────────────────────────── (d) STROBE 12d ───────────────────────────────
def test_mot_nhanh_co_cau_xu_ly_mat_theo_doi_dat_12d():
    mat = BTTK.ban_thao_g7(_meta("single_arm"), "mat_theo_doi")
    assert mat and "không đáp ứng" in mat and "ý định điều trị" in mat
    mau = {y.ten: y.mau for y in K17._STROBE_TIEU_CHI[("12d", "thuan_tap")][3]}["xử lý mất theo dõi"]
    # đúng cách K17/K18 tìm bằng chứng, trên RIÊNG mệnh đề nêu cách xử lý (không dựa vào vế «báo cáo ở sơ đồ luồng»):
    # lượt mn8 — «không đánh giá được kết cục» sát lần khớp làm luật `khong_cung_cap_thong_tin` bỏ cả mệnh đề
    dau = mat.split(";")[0]
    assert K17._tim(mau, [(1, f"*Xử lý mất theo dõi:* {dau}.  ")]), dau
    assert not K17._tim(mau, [(1, "*Xử lý mất theo dõi:* người mất dấu hoặc không đánh giá được kết cục.  ")])


def test_quasi_sap1_khong_in_nhom_phoi_nhiem():
    qt = next(d for d in _sap("quasi_experimental").splitlines() if d.startswith("- **Quần thể chính:**"))
    assert "phơi nhiễm" not in qt and "nhóm chứng" in qt and "đơn vị phân tích là từng người" in qt


# ── G10-AUTO-09: «phơi nhiễm/yếu tố chính» của ma trận truy xuất (lượt trọn vòng mn9 in «[CẦN BỔ SUNG]»)
def _meta_g10(ma="single_arm", g1=None):
    return {"gate_params": {"G1": {"design": "cohort", "bien_the_thiet_ke": {"ma": ma}, **(g1 or {})}}}


_G1_MOT_NHANH = {"intervention_or_exposure": "Chương trình chuẩn hoá kiểm soát tăng huyết áp.",
                 "comparator": "Không có nhóm chứng — tỷ lệ đáp ứng so với ngưỡng không chấp nhận p0 = 30% định trước"}


def test_g10_yeu_to_chinh_mot_nhanh_la_can_thiep_va_nguong_p0(tmp_path):
    ghi = {}
    QD._theo_thiet_ke(tmp_path, "ZZ", _meta_g10(g1=_G1_MOT_NHANH), None,
                      lambda k, v, nguon: ghi.setdefault(k, (v, nguon)))
    assert ghi["exposure"][0] == ("Can thiệp: Chương trình chuẩn hoá kiểm soát tăng huyết áp — điều kiện so sánh: "
                                  + _G1_MOT_NHANH["comparator"])
    assert ghi["exposure"][1].endswith("biến thể một nhánh)")


def test_g10_yeu_to_chinh_mot_nhanh_chua_chot_can_thiep_khong_dung_cau(tmp_path):
    ghi = {}
    QD._theo_thiet_ke(tmp_path, "ZZ", _meta_g10(), None, lambda k, v, nguon: ghi.setdefault(k, (v, nguon)))
    assert "exposure" not in ghi  # G1 chưa chốt can thiệp ⇒ ô để [CẦN BỔ SUNG], không dựng câu thay


def test_g10_yeu_to_chinh_bien_the_co_nhom_chung_khong_lay_can_thiep(tmp_path):
    # quasi có nhóm chứng đồng thời: phơi nhiễm là biến phân nhóm của ma trận G3, không phải câu can thiệp G1
    ghi = {}
    QD._theo_thiet_ke(tmp_path, "ZZ", _meta_g10(ma="quasi_experimental", g1=_G1_MOT_NHANH), None,
                      lambda k, v, nguon: ghi.setdefault(k, (v, nguon)))
    assert not str((ghi.get("exposure") or ("",))[0]).startswith("Can thiệp:")
