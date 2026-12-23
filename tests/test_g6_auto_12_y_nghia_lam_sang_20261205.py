"""G6-AUTO-12 mở rộng — Ý NGHĨA LÂM SÀNG của bản diễn giải (Đ6, NTC-G6-5; bác sĩ duyệt phương án (b) 05/12/2026).

Ba luật (`tools/dien_giai_ket_qua.kiem_y_nghia_lam_sang`), một engine (`tools/run_stats_analysis.them_nnt`):
  (1) số MCID nêu trong bản diễn giải phải TRÙNG ngưỡng có nguồn đã khoá ở G3 (giá trị `G3_checkpoint.effect_val` khi
      `gate_params.G3.effect_source` là MCID) và PMID/DOI của nguồn đó phải được dẫn — G3 không khoá MCID thì không
      được nêu một ngưỡng chọn sau khi xem dữ liệu;
  (2) G3 khoá MCID ⇒ dòng kết cục chính cùng thang ghi đúng MỘT nhãn KTC so với MCID (vượt hẳn · chồng lấn · dưới
      ngưỡng), trùng nhãn máy tính (thang tỷ số so trên log);
  (3) kết cục nhị phân chính của thử nghiệm/thuần tập song song chuẩn: dòng hiệu số nguy cơ + KTC 95%, và NNT/NNH
      trùng số engine ghi (⌈1/|hiệu số|⌉; KTC = nghịch đảo hai cận; Altman 1998 BMJ 317:1309, PMID 9804726; Laupacis
      1988 NEJM 318:1728, PMID 3374545) — KTC hiệu số chứa 0 thì không báo NNT.
Ngoại tuyến, dữ liệu giả.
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

import dien_giai_ket_qua as DG  # noqa: E402
import g6_quality_gate as G6Q  # noqa: E402
import run_stats_analysis as R  # noqa: E402

from tests.test_dien_giai_so_trang_thai_20261010 import BAN, STUDY, _de_tai  # noqa: E402

TIEU_DE = list(DG.COT_BANG_CHINH)
NGUON_MCID = "MCID 5 mmHg của huyết áp tâm thu (PMID 12345678)"


def _ghi(p: Path, d: dict) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8", newline="\n")


def _de(tmp_path: Path, *, nguon=None, loai=None, gia=None, po=None, bien_the=None, thiet_ke="rct") -> Path:
    out = tmp_path / "exports" / STUDY
    meta: dict = {"design_code": thiet_ke, "gate_params": {}}
    if nguon is not None:
        meta["gate_params"]["G3"] = {"effect_source": nguon}
    if bien_the:
        meta["gate_params"]["G1"] = {"bien_the_thiet_ke": {"ma": bien_the}}
    _ghi(out / "study_meta.json", meta)
    if loai is not None:
        _ghi(out / "G3_checkpoint.json", {"effect_type": loai, "effect_val": gia})
    if po is not None:
        _ghi(out / "G6_analysis_summary.json", {"primary_outcome": po})
    return out


def _dong(thuoc_do: str, diem: str, ktc: str, y_nghia: str, ket_cuc: str = "Kết cục chính") -> list:
    return [ket_cuc, thuoc_do, diem, ktc, "< 0,001", y_nghia, "`06_ket_qua/x.txt`"]


PO_NNT = {"outcome_type": "binary", "risk_diff": 0.22, "risk_diff_ci_95": [0.10, 0.34],
          "nnt": 5, "nnt_chinh_xac": 4.5455, "nnt_ci_95": [2.9, 10.0], "nnt_tu": "tho"}
BANG_RD = [TIEU_DE, _dong("RR", "1,85", "1,30–2,60", "Tăng khả năng đạt đích"),
           _dong("Hiệu số nguy cơ thô", "0,22", "0,10–0,34", "Thêm 22 người đạt đích trên 100")]


# ── engine: NNT ───────────────────────────────────────────────────────────────────────────────────────────────────
def test_nnt_lam_tron_len_va_ktc_nghich_dao_hai_can():
    r = R.them_nnt({"outcome_type": "binary", "risk_diff": 0.22, "risk_diff_ci_95": (0.10, 0.34)})
    assert (r["nnt"], r["nnt_chinh_xac"], r["nnt_ci_95"], r["nnt_tu"]) == (5, 4.5455, (2.9, 10.0), "tho")
    assert "NNT = 5" in R.dong_nnt(r) and "9804726" in R.dong_nnt(r)
    # hiệu số âm (giảm biến cố) — NNT tính trên |hiệu số|, KTC vẫn (nhỏ, lớn)
    r = R.them_nnt({"outcome_type": "binary", "risk_diff": -0.25, "risk_diff_ci_95": (-0.40, -0.10)})
    assert (r["nnt"], r["nnt_ci_95"]) == (4, (2.5, 10.0))
    # 1/0,3 = 3,33 ⇒ làm tròn LÊN 4 (làm tròn gần nhất cho 3 — đánh giá thấp số người cần điều trị)
    assert R.them_nnt({"outcome_type": "binary", "risk_diff": 0.3, "risk_diff_ci_95": (0.2, 0.4)})["nnt"] == 4


def test_nnt_khong_lech_do_sai_so_dau_phay_dong():
    """1/0,5 = 2 đúng; `ceil` thẳng trên số dấu phẩy động có thể ra 3 khi 1/hiệu số = 2,0000000001."""
    assert R.them_nnt({"outcome_type": "binary", "risk_diff": 0.5, "risk_diff_ci_95": (0.3, 0.7)})["nnt"] == 2
    assert R.them_nnt({"outcome_type": "binary", "risk_diff": 0.1, "risk_diff_ci_95": (0.05, 0.15)})["nnt"] == 10
    # 0,3 − 0,2 = 0,09999999999999998 ⇒ 1/… = 10,000000000000002 ⇒ ceil thẳng ra 11
    assert R.them_nnt({"outcome_type": "binary", "risk_diff": 0.3 - 0.2, "risk_diff_ci_95": (0.05, 0.15)})["nnt"] == 10


def test_ktc_chua_0_thi_khong_bao_nnt():
    r = R.them_nnt({"outcome_type": "binary", "risk_diff": -0.05, "risk_diff_ci_95": (-0.12, 0.02)})
    assert "nnt" not in r and "nnt_ci_95" not in r and r["nnt_ghi_chu"] == R.NNT_KHONG_BAO
    assert R.dong_nnt(r).strip().startswith("NNT: không báo")


def test_uu_tien_hieu_so_theo_cum():
    r = R.them_nnt({"outcome_type": "binary", "risk_diff": -0.25, "risk_diff_ci_95": (-0.40, -0.10),
                    "cum": {"risk_diff_cum": -0.2, "risk_diff_ci_95_cum": (-0.38, -0.02)}})
    assert (r["nnt"], r["nnt_ci_95"], r["nnt_tu"]) == (5, (2.6, 50.0), "cum") and "theo cụm" in R.dong_nnt(r)
    # KTC theo cụm chứa 0 ⇒ không báo, dù KTC thô không chứa 0
    r = R.them_nnt({"outcome_type": "binary", "risk_diff": -0.2, "risk_diff_ci_95": (-0.3, -0.1),
                    "cum": {"risk_diff_cum": -0.2, "risk_diff_ci_95_cum": (-0.45, 0.05)}})
    assert "nnt" not in r and "nnt_ghi_chu" in r


@pytest.mark.parametrize("res", [
    {"outcome_type": "continuous", "mean_diff": 3.0},
    {"outcome_type": "binary", "error": "x"},
    {"outcome_type": "binary"},
])
def test_khong_nhi_phan_hoac_khong_co_hieu_so_giu_nguyen(res):
    assert R.them_nnt(res) == res and R.dong_nnt(res) == ""


def _dong_thi_hanh(tep: str) -> list[str]:
    return [d.strip() for d in (ROOT / "tools" / tep).read_text(encoding="utf-8").splitlines()
            if d.strip() and not d.strip().startswith("#")]


def test_engine_chi_tinh_nnt_cho_song_song_chuan_vuot_troi():
    """Chốt khớp DÒNG THI HÀNH: rct/cohort, giả thuyết vượt trội, không khai biến thể G1 — NI/tương đương so với biên;
    bắt chéo/bậc thang/trước–sau có cặp/đo lặp nên NNT từ so sánh thô hai nhóm sai phương pháp."""
    d = _dong_thi_hanh("run_stats_analysis.py")
    i = d.index("res = them_nnt(res)")
    dk = " ".join(d[i - 2:i])
    assert "design_code in THIET_KE_NGUY_CO_TICH_LUY" in dk and "hypothesis_type not in GIA_THUYET_SO_VOI_BIEN" in dk
    assert "and not bien_the_g1" in dk
    assert 'bien_the_g1 = str(BTT.khoi(GC.load_study_meta(_thu_muc_de_tai(args.study))).get("ma") or "")' in d
    assert R.GIA_THUYET_SO_VOI_BIEN == ("non_inferiority", "equivalence")
    assert "if dong_nnt(res):" in d and 'res_txt = res_txt.rstrip("\\n") + "\\n" + dong_nnt(res)' in d


def test_kiem_ban_dien_giai_goi_luat_y_nghia_lam_sang():
    assert ("ra.extend(kiem_y_nghia_lam_sang(out_dir, van, bang_chinh[0] if bang_chinh else None, ma_thiet_ke))"
            in _dong_thi_hanh("dien_giai_ket_qua.py"))


# ── phân loại KTC so với MCID ─────────────────────────────────────────────────────────────────────────────────────
@pytest.mark.parametrize("duoi, tren, nhan", [
    (5.2, 7.1, "vuot_han"), (-8.0, -5.5, "vuot_han"), (5.0, 9.0, "vuot_han"),
    (1.0, 6.0, "chong_lan"), (-6.0, -1.0, "chong_lan"), (-6.0, 6.0, "chong_lan"),
    (-2.0, 3.0, "duoi_nguong"), (0.5, 4.9, "duoi_nguong"),
])
def test_phan_loai_thang_hieu(duoi, tren, nhan):
    assert DG.phan_loai_mcid((duoi + tren) / 2, duoi, tren, 5, False) == nhan
    assert DG.phan_loai_mcid((duoi + tren) / 2, duoi, tren, -5, False) == nhan  # ngưỡng ghi âm: so |ngưỡng|


def test_phan_loai_thang_ty_so_tren_log():
    assert DG.phan_loai_mcid(0.6, 0.5, 0.7, 0.8, True) == "vuot_han"     # cả KTC < 0,8
    assert DG.phan_loai_mcid(1.5, 1.3, 1.8, 0.8, True) == "vuot_han"     # đối xứng log: > 1/0,8 = 1,25
    assert DG.phan_loai_mcid(0.9, 0.85, 0.95, 0.8, True) == "duoi_nguong"
    assert DG.phan_loai_mcid(0.75, 0.6, 0.9, 0.8, True) == "chong_lan"
    assert DG.phan_loai_mcid(0.9, 0.0, 1.2, 0.8, True) is None           # cận 0 trên thang tỷ số
    assert DG.phan_loai_mcid(0.9, 0.8, 1.0, 1.0, True) is None           # ngưỡng tỷ số 1 vô nghĩa


# ── bộ dò lời nhắc ────────────────────────────────────────────────────────────────────────────────────────────────
def test_nhac_mcid_bo_phu_dinh_va_so_khong_phai_nguong():
    ra = DG._nhac_mcid_co_so("MCID là 5 mmHg (PMID 12345678). Không có MCID nào được khai cho thang này. "
                             "MCID (PMID 23456789) chưa rõ. Ngưỡng ý nghĩa lâm sàng 0,5 điểm. MCID | G6_x")
    assert [(so, le) for _d, so, le in ra] == [(5.0, 0), (0.5, 1)]
    # «chưa có ngưỡng khác biệt tối thiểu» (kịch bản PLS-SEM) — phủ định, không có số
    assert DG._nhac_mcid_co_so("thang tuân thủ chưa có ngưỡng khác biệt tối thiểu có ý nghĩa lâm sàng nên") == []
    assert DG._nhac_mcid_co_so("Không có MCID 3 điểm cho thang này.") == []          # phủ định CÓ số theo sau


@pytest.mark.parametrize("cau, so", [
    ("NNT 5", ["5"]), ("NNT khoảng 5", ["5"]), ("NNT = 4,5", ["4,5"]), ("(NNH 12)", ["12"]), ("NNT: 7", ["7"]),
    ("NNT là 9", ["9"]), ("NNT xấp xỉ 3", ["3"]), ("NNTB 5", ["5"]), ("NNTH ước tính 20", ["20"]),
    ("cứ 5 người thì thêm 1 (NNT) | G6_table2", []), ("NNT — không báo", []),
    ("Số người cần can thiệp (NNT) khoảng 5", ["5"]), ("số người cần điều trị (NNT) là 12", ["12"]),
])
def test_bo_do_nnt_chi_bat_so_ngay_sau(cau, so):
    assert [m.group(3) for m in DG._NHAC_NNT.finditer(cau)] == so


# ── luật (1) MCID khớp G3 ─────────────────────────────────────────────────────────────────────────────────────────
def test_mcid_trung_g3_va_dan_nguon_thi_dat(tmp_path):
    out = _de(tmp_path, nguon=NGUON_MCID, loai="MD", gia=5)
    van = "Hiệu vượt MCID 5 mmHg (PMID 12345678)."
    bang = [TIEU_DE, _dong("MD (mmHg)", "-6,8", "-9,0–-5,5", "vượt hẳn MCID")]
    assert DG.kiem_y_nghia_lam_sang(out, van, bang, "rct") == []


def test_mcid_khac_g3_thi_loi(tmp_path):
    out = _de(tmp_path, nguon=NGUON_MCID, loai="MD", gia=5)
    loi = DG.kiem_y_nghia_lam_sang(out, "So với MCID 3 mmHg (PMID 12345678).", None, "rct")
    assert any("MCID 3 khác ngưỡng đã khoá ở G3 (5)" in x for x in loi)


def test_mcid_dung_so_nhung_khong_dan_nguon_g3_thi_loi(tmp_path):
    out = _de(tmp_path, nguon=NGUON_MCID, loai="MD", gia=5)
    loi = DG.kiem_y_nghia_lam_sang(out, "So với MCID 5 mmHg (PMID 99999999).", None, "rct")
    assert any("PMID 12345678" in x and "chưa được dẫn" in x for x in loi)


@pytest.mark.parametrize("nguon", [
    "PMID: 35342691 (TEXT4BP) — tỷ lệ đạt đích 70% so với 48%",   # hiệu ứng kỳ vọng, KHÔNG phải ngưỡng lâm sàng
    "không có MCID cho thang này",                                 # phủ định — G3 không nhận là nguồn
    None,                                                          # không khai
])
def test_g3_khong_khoa_mcid_thi_khong_duoc_neu_nguong(tmp_path, nguon):
    out = _de(tmp_path, nguon=nguon, loai="MD", gia=5)
    loi = DG.kiem_y_nghia_lam_sang(out, "Hiệu vượt MCID 5 mmHg.", None, "rct")
    assert any("G3 không khoá ngưỡng MCID có nguồn" in x for x in loi)


def test_arr_phan_tram_so_ca_thang_ty_le(tmp_path):
    out = _de(tmp_path, nguon="MCID 10 điểm phần trăm (DOI 10.1000/abc123)", loai="ARR%", gia=10)
    van = "Ngưỡng ý nghĩa lâm sàng 0,10 (DOI 10.1000/abc123)."
    bang = [TIEU_DE, _dong("Hiệu số nguy cơ", "0,22", "0,15–0,30", "vượt hẳn ngưỡng")]
    assert DG.kiem_y_nghia_lam_sang(out, van, bang, "cross_sectional") == []


# ── luật (2) nhãn KTC so với MCID ─────────────────────────────────────────────────────────────────────────────────
def test_nhan_sai_thi_loi(tmp_path):
    out = _de(tmp_path, nguon=NGUON_MCID, loai="MD", gia=5)
    bang = [TIEU_DE, _dong("MD (mmHg)", "-3,0", "-6,0–-0,5", "vượt hẳn MCID")]
    loi = DG.kiem_y_nghia_lam_sang(out, "", bang, "rct")
    assert any("ghi «vượt hẳn» nhưng KTC -6–-0.5 so với MCID 5 là «chồng lấn»" in x for x in loi)


@pytest.mark.parametrize("o", ["có ý nghĩa lâm sàng", "chồng lấn hoặc vượt hẳn"])
def test_phai_dung_mot_nhan(tmp_path, o):
    out = _de(tmp_path, nguon=NGUON_MCID, loai="MD", gia=5)
    bang = [TIEU_DE, _dong("MD (mmHg)", "-3,0", "-6,0–-0,5", o)]
    loi = DG.kiem_y_nghia_lam_sang(out, "", bang, "rct")
    assert any("phải ghi đúng MỘT nhãn" in x and "«chồng lấn»" in x for x in loi)


def test_khong_co_dong_cung_thang_thi_loi(tmp_path):
    out = _de(tmp_path, nguon=NGUON_MCID, loai="MD", gia=5)
    bang = [TIEU_DE, _dong("RR", "0,80", "0,70–0,90", "vượt hẳn")]
    assert any("không có dòng thước đo cùng thang" in x for x in DG.kiem_y_nghia_lam_sang(out, "", bang, "rct"))


def test_thang_ty_so_nhan_dung_thi_dat(tmp_path):
    out = _de(tmp_path, nguon="MID tỷ số nguy cơ 0,8 (PMID 12345678)", loai="RR", gia=0.8)
    bang = [TIEU_DE, _dong("RR hiệu chỉnh", "0,90", "0,85–0,95", "dưới ngưỡng MID")]
    assert DG.kiem_y_nghia_lam_sang(out, "", bang, "rct") == []


# ── luật (3) hiệu số nguy cơ + NNT ────────────────────────────────────────────────────────────────────────────────
def test_nnt_dung_thi_dat(tmp_path):
    out = _de(tmp_path, po=PO_NNT)
    assert DG.kiem_y_nghia_lam_sang(out, "Hiệu số 22 điểm %, NNT 5.", BANG_RD, "rct") == []
    assert DG.kiem_y_nghia_lam_sang(out, "1/hiệu số = 4,5 (NNT = 4,5).", BANG_RD, "cohort") == []
    assert DG.kiem_y_nghia_lam_sang(out, "NNT = 4,55 (clinical_calc 4,545…).", BANG_RD, "rct") == []


def test_nnt_le_so_theo_so_le_da_viet(tmp_path):
    """1/0,22 = 4,545… ⇒ «4,5» và «4,55» đúng, «4,6» sai (làm tròn 1 lẻ là 4,5)."""
    out = _de(tmp_path, po=PO_NNT)
    assert any("khác NNT trong tệp kết quả" in x for x in DG.kiem_y_nghia_lam_sang(out, "NNT 4,6.", BANG_RD, "rct"))


def test_thieu_dong_hieu_so_thi_loi(tmp_path):
    out = _de(tmp_path, po=PO_NNT)
    loi = DG.kiem_y_nghia_lam_sang(out, "NNT 5.", BANG_RD[:2], "rct")
    assert any("chưa có dòng hiệu số nguy cơ + KTC 95%" in x for x in loi)


def test_thieu_nnt_thi_loi(tmp_path):
    out = _de(tmp_path, po=PO_NNT)
    loi = DG.kiem_y_nghia_lam_sang(out, "Cứ khoảng 5 người thì thêm 1 người đạt (NNT).", BANG_RD, "rct")
    assert any("phải báo NNT/NNH (= 5" in x for x in loi)


def test_nnt_tu_tinh_lam_tron_gan_nhat_thi_loi(tmp_path):
    """Người viết từng tự tính round(1/0,22) = 4 — engine ghi ⌈4,5⌉ = 5 (Altman 1998)."""
    out = _de(tmp_path, po=PO_NNT)
    loi = DG.kiem_y_nghia_lam_sang(out, "NNT khoảng 4.", BANG_RD, "rct")
    assert any("khác NNT trong tệp kết quả (5" in x for x in loi)


def test_so_nguyen_phai_dung_nnt_lam_tron_len(tmp_path):
    """1/0,4 = 2,5 ⇒ NNT 3; «NNT 2» lệch đúng 0,5 so với 2,5 — dung sai ±0,5 của số không lẻ từng nhận nó."""
    po = {"outcome_type": "binary", "risk_diff": 0.4, "risk_diff_ci_95": [0.3, 0.5], "nnt": 3, "nnt_chinh_xac": 2.5}
    out = _de(tmp_path, po=po)
    assert any("khác NNT trong tệp kết quả (3" in x for x in DG.kiem_y_nghia_lam_sang(out, "NNT 2.", BANG_RD, "rct"))
    assert DG.kiem_y_nghia_lam_sang(out, "NNT 3 (1/hiệu số = 2,5).", BANG_RD, "rct") == []


def test_ktc_chua_0_ma_van_bao_nnt_thi_loi(tmp_path):
    po = {"outcome_type": "binary", "risk_diff": -0.05, "risk_diff_ci_95": [-0.12, 0.02],
          "nnt_ghi_chu": R.NNT_KHONG_BAO}
    out = _de(tmp_path, po=po)
    assert any("chứa 0 nhưng bản diễn giải báo NNT/NNH" in x
               for x in DG.kiem_y_nghia_lam_sang(out, "NNT 20.", BANG_RD, "rct"))
    assert DG.kiem_y_nghia_lam_sang(out, "Không báo NNT vì KTC hiệu số chứa 0.", BANG_RD, "rct") == []
    # dạng KTC của Altman 1998 khi KTC chứa 0 — hợp lệ, không phải NNT điểm
    assert DG.kiem_y_nghia_lam_sang(out, "KTC của NNT: NNTB 9 → vô cực → NNTH 50.", BANG_RD, "rct") == []


@pytest.mark.parametrize("ten, gia_tri", [
    ("bien_the", "crossover"), ("bien_the", "stepped_wedge"), ("thiet_ke", "cross_sectional"),
    ("thiet_ke", "case_control"),
])
def test_luat_3_khong_ap_dung(tmp_path, ten, gia_tri):
    """Biến thể G1 có cặp/đo lặp/cụm theo thời gian, hoặc thiết kế không báo nguy cơ tích luỹ ⇒ không đòi (không đỏ
    giả) — cùng điều kiện với engine."""
    kw = {"po": PO_NNT, "bien_the": gia_tri if ten == "bien_the" else None}
    tk = gia_tri if ten == "thiet_ke" else "rct"
    out = _de(tmp_path, thiet_ke=tk, **kw)
    assert DG.kiem_y_nghia_lam_sang(out, "Không có số NNT.", BANG_RD[:2], tk) == []


def test_tom_tat_vang_hoac_ket_cuc_lien_tuc_khong_ap_dung(tmp_path):
    assert DG.kiem_y_nghia_lam_sang(_de(tmp_path), "", BANG_RD[:2], "rct") == []
    out = _de(tmp_path / "b", po={"outcome_type": "continuous", "mean_diff": 3.0})
    assert DG.kiem_y_nghia_lam_sang(out, "", BANG_RD[:2], "rct") == []


# ── qua cổng G6 ───────────────────────────────────────────────────────────────────────────────────────────────────
def _cham(out: Path) -> list[dict]:
    ket: list[dict] = []
    G6Q._cham_dien_giai(STUDY, out, lambda ma, dat, ct, chan=False: ket.append(
        {"id": ma, "pass": dat, "detail": ct, "blocking": chan}), "READY_FOR_STATISTICIAN_REVIEW")
    return ket


def test_cong_g6_bat_mcid_chon_sau_khi_xem_du_lieu(tmp_path):
    """Bản diễn giải mẫu (đạt mọi luật cũ) + một câu nêu MCID khi G3 không khoá MCID ⇒ G6-AUTO-12 chưa đạt."""
    out = _de_tai(tmp_path)
    _ghi(out / "study_meta.json", {"design_code": "cohort"})
    assert _cham(out)[0]["pass"] is True
    p = out / f"G6_DIEN_GIAI_{STUDY}.md"
    p.write_text(BAN.replace("Cần thử nghiệm ngẫu nhiên để kiểm chứng.",
                             "So với MCID 4 điểm, hiệu ứng nhỏ. Cần thử nghiệm ngẫu nhiên để kiểm chứng."),
                 encoding="utf-8", newline="\n")
    k = _cham(out)[0]
    assert k["pass"] is False and "ý nghĩa lâm sàng" in k["detail"] and "MCID" in k["detail"]


def test_cong_g6_phien_ban_va_mo_ta():
    # phiên bản cổng KHÔNG thấp hơn bản mang luật G6-AUTO-12 (1.8.0) — khối sau nâng tiếp (05/12/2026 khối 5: 1.9.0)
    assert tuple(int(x) for x in G6Q.VERSION.split(".")) >= (1, 8, 0), G6Q.VERSION
    src = (ROOT / "tools" / "g6_quality_gate.py").read_text(encoding="utf-8")
    assert "số liệu · văn phong · bảng biểu · ý nghĩa lâm sàng" in src


# ── giả lập trọn vòng: lời văn dùng NNT của engine ──────────────────────────────────────────────────────────────────
def test_gia_lap_lay_nnt_tu_engine_khong_tu_tinh():
    assert '"nnh": pc["nnt"] if pc.get("nnt") is not None else "—",' in _dong_thi_hanh("gia_lap_tron_vong.py")
    assert not any("round(1 / rd" in d for d in _dong_thi_hanh("gia_lap_tron_vong.py"))
    import gia_lap_ho_so_sau_g6 as HS  # noqa: PLC0415

    rct = HS.ho_so_sau_g6()["rct_nhi_phan"]["dien_giai"]
    o = next(d["y_nghia"] for d in rct["bang"] if d["lay"] == "hieu_so_nguy_co")
    assert "(NNT {nnh})" in o and "NNT {nnh}" in rct["muc_2"]
    # bậc thang: hiệu số THÔ bị thời gian lịch gây nhiễu — không quy đổi NNT (engine không tính khi G1 khai biến thể)
    assert any("Thô, chưa hiệu chỉnh giai đoạn — không quy đổi NNT" in d
               for d in _dong_thi_hanh("gia_lap_bien_the_kho.py"))
