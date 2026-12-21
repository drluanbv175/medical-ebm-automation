"""Trọn vòng cắt ngang ĐỒNG THUẬN hai phương pháp đo (06/12/2026 — phần B M5 của
`audit/DANH-GIA-CONG-G6-PHAN-TICH-THONG-KE_20261205.md`, bác sĩ duyệt phương án (b)).

Kiểm các khoảng hở đã vá tại nguồn:
- G3: bộ tính cỡ mẫu Bland–Altman theo quy tắc Lu 2016 (PMID 27838682) tính LỰC CHÍNH XÁC (tích phân theo phân phối
  χ² của s²) — tái hiện ví dụ của Lu 2016 mà sổ tay MedCalc in lại (83 người; 82 chưa đạt 80%); bản đầu dùng xấp xỉ t
  không trung tâm cho 79 (thiếu cỡ mẫu). Lực kiểm bằng Monte Carlo độc lập; KTC giới hạn mặc định √(3s²/n) — cùng
  công thức G6 tính; nhãn bảng độ nhạy nói đúng đại lượng được nhân (khoảng đệm, không phải Δ);
- biến thể `method_agreement` + hợp đồng SAP nhận họ «dong_thuan» độc quyền; chuẩn báo cáo GRRAS 2011;
- K17 GRRAS 2011: 14 mục đề cương đạt trên văn bản mẫu, bỏ từng yếu tố ⇒ mục thiếu;
- chương «Dự kiến kết quả»: bảng người đo (GRRAS 4/11/12), bảng giá trị + hiệu, bảng độ chệch/giới hạn/ICC kèm KTC
  (GRRAS 13), biểu đồ Bland–Altman có ±Δ; ICC là «nội lớp», không «nội cụm»;
- bảng chữ viết tắt bỏ ô mã (câu tìm PubMed có «OR» không phải «tỷ số chênh»);
- bộ sinh `_sinh_dong_thuan` đúng độ chệch và độ lệch chuẩn của hiệu sau làm tròn; kịch bản 148 → 156 người.
Mọi số liệu là mô phỏng. Cần bác sĩ kiểm chứng.
"""

from __future__ import annotations

import math
import random
import statistics
import sys
from pathlib import Path

import pytest

GOC = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(GOC / "tools"))
sys.path.insert(0, str(GOC / "tests"))

import bien_the_thiet_ke as BT  # noqa: E402
import co_mau_bien_the as C  # noqa: E402
import hop_dong_sap as HD  # noqa: E402

from tests.de_tai_tam import ten_tam  # noqa: E402

#: Ví dụ của Lu 2016 do sổ tay MedCalc in lại («Sample size calculation: Bland-Altman plot») — độ chệch kỳ vọng,
#: độ lệch chuẩn của hiệu, ngưỡng chấp nhận; α 0,05, lực 80%, giới hạn đồng thuận 95% ⇒ 83 người.
LU_MEDCALC = {"nguong": 0.004, "sd_hieu": 0.001129, "chech": 0.001167}
#: Tham số kịch bản trọn vòng (huyết áp tâm thu, mmHg).
KB = {"nguong": 10.0, "sd_hieu": 3.8, "chech": 1.0}


# ───────────────────────────── G3: bộ tính Bland–Altman (Lu 2016, lực chính xác) ─────────────────────────────
def test_tai_hien_vi_du_lu_2016_medcalc_83_nguoi():
    pytest.importorskip("scipy")
    kq = C.co_mau_bland_altman(**LU_MEDCALC, se_gioi_han="lu_2016")
    assert kq["n"] == 83 and kq["luc"] >= 0.80
    assert C.luc_bland_altman(82, **LU_MEDCALC, se_gioi_han="lu_2016") < 0.80
    # bản xấp xỉ t không trung tâm đầu tiên cho 79 — lực thật của 79 chỉ ~78,6% (thiếu cỡ mẫu)
    assert C.luc_bland_altman(79, **LU_MEDCALC, se_gioi_han="lu_2016") < 0.79


def test_co_mau_kich_ban_148_nho_nhat_dat_luc():
    pytest.importorskip("scipy")
    kq = C.co_mau_bland_altman(**KB)
    assert kq["n"] == 148 and kq["se_gioi_han"] == "bland_altman_1999"
    assert 0.80 <= kq["luc"] < 0.81
    assert C.luc_bland_altman(147, **KB) < 0.80
    duoi, tren = kq["gioi_han_ky_vong"]
    assert duoi == pytest.approx(1.0 - 1.959964 * 3.8, abs=1e-4)
    assert tren == pytest.approx(1.0 + 1.959964 * 3.8, abs=1e-4)


def test_he_so_se_lu_nho_hon_bland_altman_1999_khi_n_lon():
    """√(1/n + z²/(2(n − 1))) ≈ √(2,92/n) < √(3/n) khi n lớn ⇒ cùng tham số, quy tắc Lu cần ít người hơn một chút."""
    pytest.importorskip("scipy")
    assert C.co_mau_bland_altman(**KB, se_gioi_han="lu_2016")["n"] < C.co_mau_bland_altman(**KB)["n"]
    assert C._he_so_se(148, 1.96, "lu_2016") < C._he_so_se(148, 1.96, "bland_altman_1999")


def test_khong_chech_xap_xi_t_chi_thua_mot_nguoi():
    """μ = 0, σ 3,3, Δ 8 (ví dụ của gói R SimplyAgree): xấp xỉ t không trung tâm cho 145; lực chính xác 144."""
    pytest.importorskip("scipy")
    assert C.co_mau_bland_altman(8, 3.3, 0.0, se_gioi_han="lu_2016")["n"] == 144


@pytest.mark.parametrize("n, se", [(40, "bland_altman_1999"), (60, "lu_2016")])
def test_luc_chinh_xac_khop_monte_carlo(n, se):
    """Mô phỏng ĐỘC LẬP quy tắc kết luận: d₁…dₙ ~ N(μ, σ²); đồng thuận khi d̄ ± (z + t·c(n))·s nằm trong ±Δ."""
    np = pytest.importorskip("numpy")
    stats = pytest.importorskip("scipy.stats")
    mu, sd, d = 1.0, 3.8, 10.0
    z = stats.norm.ppf(0.975)
    k = z + stats.t.ppf(0.975, n - 1) * C._he_so_se(n, z, se)
    rng = np.random.default_rng(20261206)
    x = rng.normal(mu, sd, size=(40_000, n))
    tb, s = x.mean(axis=1), x.std(axis=1, ddof=1)
    mc = float(np.mean((tb + k * s < d) & (tb - k * s > -d)))
    assert C.luc_bland_altman(n, d, sd, mu, se_gioi_han=se) == pytest.approx(mc, abs=0.01)


def test_luc_tang_theo_n():
    pytest.importorskip("scipy")
    luc = [C.luc_bland_altman(n, **KB) for n in (30, 60, 120, 240, 480)]
    assert luc == sorted(luc) and luc[-1] > 0.95


@pytest.mark.parametrize("kw, chu", [
    ({"nguong": 10.0, "sd_hieu": 5.0, "chech": 1.0}, "đã chạm/vượt Δ"),
    ({"nguong": 0.0, "sd_hieu": 3.8, "chech": 1.0}, "phải > 0"),
    ({"nguong": 10.0, "sd_hieu": -1.0, "chech": 1.0}, "phải > 0"),
    ({"nguong": 10.0, "sd_hieu": 3.8, "chech": float("nan")}, "hữu hạn"),
])
def test_bo_tinh_tu_choi_tham_so_sai(kw, chu):
    with pytest.raises(ValueError, match=chu):
        C.co_mau_bland_altman(**kw)


def test_se_gioi_han_la_bi_tu_choi():
    pytest.importorskip("scipy")
    with pytest.raises(ValueError, match="se_gioi_han"):
        C.co_mau_bland_altman(**KB, se_gioi_han="carkeet")
    with pytest.raises(ValueError, match="se_gioi_han"):
        C.luc_bland_altman(100, **KB, se_gioi_han="")
    kq = C.tinh("method_agreement", {"nguong_lam_sang": 10, "sd_hieu": 3.8, "chech": 1, "se_gioi_han": "carkeet"})
    # chốt sớm của `tinh` (trước khi cần scipy) nêu ĐÚNG đường khoá trong study_meta để sửa; không có chốt này tên lạ
    # chỉ bị tầng dưới từ chối với «bộ tính không chạy được…», và máy thiếu scipy trả ⚪ chưa đo thay vì lỗi đỏ
    assert kq["ket_qua"] is None and kq["loi"][0].startswith("co_mau.tham_so.se_gioi_han phải là một trong ")


def test_tinh_method_agreement_va_bao_thieu_luc_khi_n_khai_nho():
    pytest.importorskip("scipy")
    ts = {"nguong_lam_sang": 10, "sd_hieu": 3.8, "chech": 1.0, "n": 148, "alpha": 0.05, "luc": 0.80}
    kq = C.tinh("method_agreement", ts)
    assert kq["loi"] == [] and kq["ket_qua"]["n"] == 148
    assert "lực chính xác" in kq["mo_ta"] and "√(3s²/n)" in kq["mo_ta"] and "−6,4479" in kq["mo_ta"]
    thieu = C.tinh("method_agreement", {**ts, "n": 120})
    assert thieu["loi"] and "cần ≥ 148 người" in thieu["loi"][0]


@pytest.mark.parametrize("bo", ["nguong_lam_sang", "sd_hieu", "chech"])
def test_tinh_thieu_tham_so_bao_loi(bo):
    """Độ chệch kỳ vọng phải KHAI (0 nếu không kỳ vọng chệch) — không mặc định ngầm."""
    ts = {"nguong_lam_sang": 10, "sd_hieu": 3.8, "chech": 1.0}
    del ts[bo]
    kq = C.tinh("method_agreement", ts)
    assert kq["ket_qua"] is None and bo in kq["loi"][0]


def test_n_toi_thieu_nhan_he_so_tren_khoang_dem():
    """Bảng độ nhạy G3: nhân KHOẢNG ĐỆM Δ − |μ| − z·σ (nhân thẳng Δ × 0,8 = 8 < giới hạn kỳ vọng 8,45 ⇒ vô nghiệm)."""
    pytest.importorskip("scipy")
    ts = {"nguong_lam_sang": 10, "sd_hieu": 3.8, "chech": 1.0, "n": 148}
    goc = C.n_toi_thieu("method_agreement", ts)
    nho, lon = (C.n_toi_thieu("method_agreement", ts, he_so=h) for h in (0.8, 1.2))
    assert goc["n"] == 148 and goc["loi"] == [] and nho["loi"] == [] and lon["loi"] == []
    assert nho["n"] > 148 > lon["n"]
    import run_g3_auto as G3  # noqa: PLC0415

    assert G3._THAM_BANG_BIEN_THE["method_agreement"] == "(Δ − |μ| − z·σ)"


def test_dang_ky_bo_tinh():
    assert "method_agreement" in C.BIEN_THE_CO_BO_TINH
    assert "27838682" in C.NGUON_BO_TINH["method_agreement"]
    assert C.SO_NHOM["method_agreement"] == 1


def test_cli_dong_thuan(capsys):
    pytest.importorskip("scipy")
    assert C.main(["dong-thuan", "--nguong", "10", "--sd-hieu", "3.8", "--chech", "1"]) == 0
    assert "148 người" in capsys.readouterr().out
    assert C.main(["dong-thuan", "--nguong", "0.004", "--sd-hieu", "0.001129", "--chech", "0.001167",
                   "--se-gioi-han", "lu_2016"]) == 0
    assert "83 người" in capsys.readouterr().out


# ───────────────────────────── biến thể + hợp đồng SAP ─────────────────────────────
def test_bien_the_method_agreement():
    bt = BT.BIEN_THE["method_agreement"]
    assert bt["ma_chuoi"] == ("cross_sectional",) and bt["co_mau"] == "rieng" and bt["thiet_ke_hinh"] == "dong_thuan"
    assert {k for k, _n in bt["muc"]} == {"phuong_phap_thu", "phuong_phap_so_sanh", "nguong_chap_nhan",
                                         "dong_thoi_mu", "pham_vi_gia_tri", "nguoi_do_lap_lai"}
    assert [x[0] for x in bt["chuan_bao_cao"]] == ["GRRAS 2011"]
    assert {x[2] for x in bt["nguon_co_mau"]} == {"27838682"}
    assert {x[2] for x in bt["nguon_phuong_phap"]} == {"2868172", "10501650", "27330520"}
    for bd in ("method_agreement", "dong_thuan", "bland_altman", "method_comparison", "agreement"):
        assert BT.BI_DANH[bd] == "method_agreement"


def test_cau_sap4_vao_dung_ho_dong_thuan():
    sap4 = BT.BIEN_THE["method_agreement"]["phuong_phap_sap4"]
    assert HD.ho_mo_hinh(sap4) == {"dong_thuan"}
    assert HD.phuong_phap_ngoai_pham_vi(sap4) == []
    assert "Pearson" in sap4  # nói rõ KHÔNG dùng Pearson để kết luận đồng thuận


def test_sap_da_bien_khong_mang_khoa_epv():
    """§5 đồng thuận không có mô hình đa biến — câu không được chứa EPV/VIF/EPP (G4-AUTO-04 miễn bằng nhánh đọc câu)."""
    import re  # noqa: PLC0415

    db = BT.BIEN_THE["method_agreement"]["sap_g4"]["da_bien"]
    assert not re.search(r"\bEPV\b|\bVIF\b|\bEPP\b", db)
    assert "complete case" in BT.BIEN_THE["method_agreement"]["sap_g4"]["du_lieu_thieu"][0]


# ───────────────────────────── K17 GRRAS 2011 ─────────────────────────────
import kiem_chuan_de_cuong_theo_muc as K  # noqa: E402
import tieu_chi_chuan_de_cuong as TC  # noqa: E402

DT = (GOC / "tests" / "fixtures" / "k17_bien_the" / "de_cuong_dong_thuan.md").read_text(encoding="utf-8")


def _muc(md: str) -> dict:
    return {r.ma: r for r in K.doi_chieu(md, "cross_sectional", bien_the="method_agreement")["ket_qua"]
            if r.chuan == "GRRAS 2011"}


def _sua(md: str, cu: str, moi: str) -> str:
    assert cu in md, cu  # câu bị đột biến phải có thật trong văn bản mẫu
    return md.replace(cu, moi)


def test_grras_dat_tren_de_cuong_dong_thuan_mau():
    kq = _muc(DT)
    assert len(kq) == 15
    chua = {ma: r.thieu for ma, r in kq.items() if r.muc_do != "bao_cao" and r.trang_thai != "dat"}
    assert not chua, chua
    assert kq["15"].trang_thai == "bao_cao"
    assert all(r.nguyen_van is None for r in kq.values())  # bài gốc cần thuê bao — chỉ mã mục + tên phần
    assert not [x for x in K.loi_k17(DT, "cross_sectional", "method_agreement") if "GRRAS" in x]


@pytest.mark.parametrize("ma, cu, moi", [
    ("1", "CẮT NGANG ĐỒNG THUẬN HAI PHƯƠNG PHÁP ĐO:", "CẮT NGANG:"),
    ("2", "Phương pháp cần đánh giá là", "Phương pháp thứ nhất là"),
    ("3", "### Tiêu chuẩn loại trừ\n\n", ""),
    ("4", "Hai điều dưỡng đã tập huấn đo huyết áp theo quy trình chuẩn, kinh nghiệm ít nhất 2 năm.",
     "Hai điều dưỡng đo huyết áp theo quy trình chuẩn."),
    ("5", " [1]", ""),
    ("6", "; mỗi máy đo 2 lần trên mỗi người", ""),
    ("6", ": 148 người phân tích được", ""),
    ("7", "Chọn mẫu liên tiếp người bệnh", "Chọn mẫu người bệnh"),
    ("8", "trong cùng lần khám, cách nhau không quá 5 phút, ", ""),
    ("9", "Mỗi điều dưỡng đọc và ghi kết quả độc lập, không biết kết quả máy kia.", "Mỗi điều dưỡng ghi kết quả."),
    ("10", " kèm khoảng tin cậy 95%; hệ số tương quan nội lớp ICC(A,1) kèm KTC 95%", "; hệ số tương quan nội lớp"),
    ("11", " Bảng người đo báo cáo số điều dưỡng đã đo và số lần đo đã thực hiện của từng máy.", ""),
    ("12", "; đặc điểm người đo gồm tập huấn và số năm kinh nghiệm của từng điều dưỡng", ""),
    ("13", "| Chỉ số | Ước lượng (KTC 95%) |", "| Chỉ số | Ước lượng |"),
    ("14", "Kết quả được so với ngưỡng chấp nhận ±10 mmHg để bàn ý nghĩa lâm sàng của việc dùng máy cổ tay thay "
           "cho máy bắp tay.", "Kết quả được so với y văn."),
])
def test_grras_bo_yeu_to_thi_muc_thieu(ma, cu, moi):
    assert _muc(_sua(DT, cu, moi))[ma].trang_thai == "thieu"


def test_grras_muc_4_khong_ap_dung_khi_do_tu_dong_khong_nguoi_do():
    """GRRAS 4 «nếu áp dụng»: phép đo tự động không có người đo/đọc ⇒ không đòi quần thể người đánh giá."""
    md = _sua(DT, "Hai điều dưỡng đo, mỗi điều dưỡng chỉ đo một máy; mỗi máy đo 2 lần trên mỗi người.",
              "Mỗi máy đo 2 lần trên mỗi người.")
    md = _sua(md, "Hai điều dưỡng đã tập huấn đo huyết áp theo quy trình chuẩn, kinh nghiệm ít nhất 2 năm. ", "")
    md = _sua(md, "Mỗi điều dưỡng đọc và ghi kết quả độc lập, không biết kết quả máy kia.",
              "Hai máy ghi kết quả độc lập vào hai tệp riêng.")
    md = _sua(md, " Bảng người đo báo cáo số điều dưỡng đã đo và số lần đo đã thực hiện của từng máy.", "")
    md = _sua(md, "; đặc điểm người đo gồm tập huấn và số năm kinh nghiệm của từng điều dưỡng", "")
    assert _muc(md)["4"].trang_thai == "khong_ap_dung"


def test_grras_dang_ky_bang_va_nguon():
    assert TC.danh_sach_muc_them("GRRAS 2011")
    assert "GRRAS 2011" not in TC.CHUAN_CHUA_CO_VAN_BAN
    assert "21130355" in TC.NGUON_CHUAN_THEM["GRRAS 2011"]


# ───────────────────────────── chương «Dự kiến kết quả» ─────────────────────────────
import khung_bieu_bang as KBB  # noqa: E402


def _nc_dong_thuan(nguong=10.0) -> "KBB.NguCanh":
    bien = {"ha_tt_co_tay": KBB.Bien("ha_tt_co_tay", "Huyết áp tâm thu đo bằng máy cổ tay tự động", "lien_tuc", [],
                                     "mmHg"),
            "ha_tt_bap_tay": KBB.Bien("ha_tt_bap_tay", "Huyết áp tâm thu đo bằng máy bắp tay tự động", "lien_tuc", [],
                                      "mmHg"),
            "tuoi": KBB.Bien("tuoi", "Tuổi", "lien_tuc", [], "năm")}
    ma_tran = [{"muc_tieu": "1", "khai_niem": "huyết áp tâm thu đo bằng máy cổ tay", "vai_tro": "ket_cuc_chinh",
                "bien": "ha_tt_co_tay", "kieu": "lien_tuc"},
               {"muc_tieu": "1", "khai_niem": "huyết áp tâm thu đo bằng máy bắp tay", "vai_tro": "phep_do_so_sanh",
                "bien": "ha_tt_bap_tay", "kieu": "lien_tuc"},
               {"muc_tieu": "1", "khai_niem": "tuổi", "vai_tro": "mo_ta", "bien": "tuoi", "kieu": "lien_tuc"}]
    pt = [{"id": "MT1_chinh", "vai": "chinh", "mo_ta": "Bland–Altman",
           "tham_so": {"loai_dac_thu": "dong_thuan", "phuong_phap_a": "ha_tt_co_tay",
                       "phuong_phap_b": "ha_tt_bap_tay", "nguong_lam_sang": nguong}}]
    return KBB.NguCanh("cross_sectional", ["Đánh giá đồng thuận huyết áp tâm thu máy cổ tay với máy bắp tay"], bien,
                       ma_tran, pt, 148, bien_the="method_agreement", nguong_dong_thuan=nguong)


def _khung(nc) -> list:
    return [kh for m in KBB.dung_khung(nc) for kh in m.khung]


def test_khung_dong_thuan_bang_gia_tri_bang_chi_so_va_bland_altman():
    kh = _khung(_nc_dong_thuan())
    ten = [k.ten for k in kh]
    gt = next(k for k in kh if k.ten.startswith("Giá trị đo bằng hai phương pháp"))
    assert [d[0] for d in gt.dong][2:] == ["Hiệu hai phép đo (A − B)", "Trung bình hai phép đo ((A + B)/2)"]
    assert "(phương pháp cần đánh giá, A)" in gt.dong[0][0] and "máy cổ tay" in gt.dong[0][0]
    cs = next(k for k in kh if k.ten.startswith("Độ chệch, giới hạn đồng thuận 95%"))
    assert cs.cot == ["Chỉ số đồng thuận", "Ước lượng (mmHg)", "KTC 95%"]
    hang = [d[0] for d in cs.dong]
    assert any(h.startswith("Hệ số tương quan nội lớp ICC(A,1)") for h in hang)
    assert any(h.startswith("Chệch tỷ lệ") for h in hang) and any("ngoài giới hạn" in h for h in hang)
    gc = " ".join(cs.ghi_chu)
    assert "√(3s²/n)" in gc and "Bland và Altman 1999" in gc and "±10 mmHg" in gc
    assert "nội lớp" in gc and "nội cụm" not in gc
    ba = next(k for k in kh if k.loai == "bieu_do" and k.dac_ta.get("kieu") == "bland_altman")
    assert ba.dac_ta["nguong"] == 10.0 and "(mmHg)" in ba.dac_ta["truc_y"]
    # khuôn cắt ngang mô tả (tỷ lệ + biểu đồ cột) KHÔNG được in cho thiết kế đo cùng người bằng hai phương pháp
    assert not any("tỷ lệ các chỉ số" in t.lower() for t in ten)


def test_khung_dong_thuan_khong_nguong_ghi_delta():
    kh = _khung(_nc_dong_thuan(nguong=None))
    cs = next(k for k in kh if k.ten.startswith("Độ chệch, giới hạn đồng thuận 95%"))
    assert "±Δ" in " ".join(cs.ghi_chu)


def test_bang_nguoi_do_chi_cho_bien_the_dong_thuan():
    nc = _nc_dong_thuan()
    b = KBB._bang_nguoi_do(nc)
    assert b is not None and b.ten == "Người đo và số lần đo của từng phương pháp"
    assert any("tập huấn" in c for c in b.cot) and any("Kinh nghiệm" in c for c in b.cot)
    assert b.cot[-1] == "Số lần đo trên mỗi người tham gia: đã định / đã thực hiện"
    assert len(b.dong) == 2 and "(phương pháp so sánh)" in b.dong[1][0]
    assert any(k.ten == b.ten for k in _khung(nc))
    nc.bien_the = ""
    assert KBB._bang_nguoi_do(nc) is None


def test_ve_hinh_bland_altman_khung_khong_so_lieu(tmp_path):
    pytest.importorskip("matplotlib")
    ba = next(k for k in _khung(_nc_dong_thuan()) if k.dac_ta.get("kieu") == "bland_altman")
    p = KBB.ve_hinh(ba, tmp_path / "ba.png")
    assert p.is_file() and p.stat().st_size > 0
    assert KBB._mo_ta_hinh(ba)


# ───────────────────────────── bảng chữ viết tắt ─────────────────────────────
def test_viet_tat_bo_o_ma_va_icc_noi_lop():
    import sinh_de_cuong_nop_hoi_dong as SD  # noqa: PLC0415

    than = ("Câu tìm: `wrist[tiab] OR sphygmomanomet*[tiab]`. Báo hệ số tương quan nội lớp ICC(A,1) kèm KTC 95%.")
    bang = "\n".join(SD.viet_tat(than))
    assert "| OR |" not in bang  # «OR» trong câu tìm PubMed không phải tỷ số chênh
    assert "| ICC | Hệ số tương quan nội lớp" in bang and "nội cụm" not in bang
    cum = "\n".join(SD.viet_tat("Thiết kế mẫu cụm, hệ số tương quan nội cụm ICC giả định 0,05."))
    assert "| ICC | Hệ số tương quan nội cụm" in cum


# ───────────────────────────── bộ sinh dữ liệu + kịch bản ─────────────────────────────
DTS = {"phuong_phap_a": "a", "phuong_phap_b": "b", "chech": 1.0, "sd_hieu": 3.8, "tb_that": 140.0, "sd_that": 18.0,
       "min_that": 95.0, "max_that": 210.0}


def _sinh(n: int, hat: int) -> list:
    import gia_lap_tron_vong as GT  # noqa: PLC0415

    rows = [{} for _ in range(n)]
    GT._sinh_dong_thuan(rows, DTS, random.Random(hat))
    return rows


def test_bo_sinh_do_chech_va_do_lech_chuan_cua_hieu_sau_lam_tron():
    rows = _sinh(40_000, 5)
    hieu = [r["a"] - r["b"] for r in rows]
    assert statistics.fmean(hieu) == pytest.approx(1.0, abs=0.06)
    assert statistics.stdev(hieu) == pytest.approx(3.8, abs=0.05)
    assert all(isinstance(r["a"], int) and isinstance(r["b"], int) for r in rows)
    tb = [(r["a"] + r["b"]) / 2 for r in rows]
    assert 85 < min(tb) and max(tb) < 220


def test_bo_sinh_hieu_chinh_phuong_sai_lam_tron_khi_sd_hieu_nho():
    """sd_hieu 1,5: bỏ số hạng −1/6 (hai lần làm tròn) đẩy SD của hiệu lên ≈ 1,555 — sai số mẫu ở n = 100 000 chỉ ≈
    0,003 nên ngưỡng 0,015 bắt được, còn ở sd_hieu 3,8 độ lệch đó lẫn vào sai số mẫu."""
    import gia_lap_tron_vong as GT  # noqa: PLC0415

    rows = [{} for _ in range(100_000)]
    GT._sinh_dong_thuan(rows, {**DTS, "sd_hieu": 1.5}, random.Random(3))
    hieu = [r["a"] - r["b"] for r in rows]
    assert statistics.stdev(hieu) == pytest.approx(1.5, abs=0.015)
    assert statistics.fmean(hieu) == pytest.approx(1.0, abs=0.02)


def test_bo_sinh_tat_dinh_theo_hat():
    assert _sinh(50, 9) == _sinh(50, 9) != _sinh(50, 10)


def test_khoa_dong_thuan_trong_thuoc_do():
    import gia_lap_tron_vong as GT  # noqa: PLC0415

    assert {"dt_chech", "dt_loa_duoi", "dt_loa_tren", "dt_icc"} <= set(GT.TronVong.THUOC_DO)


def test_kich_ban_kho_dong_thuan_cung_bo_tinh():
    pytest.importorskip("scipy")
    import gia_lap_bien_the_kho as KHO  # noqa: PLC0415

    kb = KHO.kich_ban_kho()["cat_ngang_dong_thuan"]
    assert kb["id_test"] == "cross_sectional_dong_thuan" and kb["goc"] == "cat_ngang_mo_ta"
    g1 = kb["pi"]["G1"]["bien_the_thiet_ke"]
    assert g1["ma"] == "method_agreement"
    ts = g1["co_mau"]["tham_so"]
    kq = C.tinh("method_agreement", ts)
    assert kq["loi"] == [] and kq["ket_qua"]["n"] == ts["n"] == 148
    assert ts["se_gioi_han"] == "bland_altman_1999"
    assert "80,2%" in g1["co_mau"]["ket_qua"] and "lực chính xác" in g1["co_mau"]["phuong_phap"]
    # bù 5% không đủ hai phép đo: ⌈148 / 0,95⌉
    assert kb["pi"]["G3"]["confirmed_n"] == math.ceil(148 / 0.95) == 156
    vai = {d[3]: d[2] for d in kb["bien_so"]["ma_tran"]}
    assert vai["ha_tt_co_tay"] == "ket_cuc_chinh" and vai["ha_tt_bap_tay"] == "phep_do_so_sanh"
    chinh = next(a for a in kb["ho_so_tron_vong"]["g6"] if a["vai"] == "chinh")
    assert chinh["tham_so"]["loai_dac_thu"] == "dong_thuan" and chinh["tham_so"]["nguong_lam_sang"] == 10.0
    assert g1["nguoi_do_lap_lai"]  # GRRAS 6: PI khai số người đo và số lần đo lặp


def test_nen_g0_dong_thuan_khong_mang_ban_luu_bak():
    """`GiaLap.luu_nen_g0` bỏ bản lưu «.bak-<thời điểm>» (lượt có mạng đầu tiên chép cả tệp .bak vào nền)."""
    nen = GOC / "tests" / "fixtures" / "gia_lap_nen_g0"
    assert (nen / "cat_ngang_dong_thuan" / "_nen.json").is_file()
    assert not [p for p in nen.rglob("*") if ".bak-" in p.name]


def test_danh_muc_hinh_dong_thuan():
    import ve_bieu_do as VB  # noqa: PLC0415

    assert VB.DANH_MUC["dong_thuan"]["bat_buoc"] == ["so_do_luong", "bland_altman"]
    assert VB.MAU_SO_DO_LUONG["dong_thuan"] == VB.MAU_SO_DO_LUONG["cross_sectional"]


# ───────────── lượt 4 có mạng (07/12/2026): K10 · STROBE 9/10 · SANRA 1 của đề cương nộp — sửa tại nguồn ─────────────
def test_k10_giu_gioi_han_dong_thuan_95_la_quy_uoc_nhung_bat_khi_co_can_so():
    import kiem_de_cuong_nop_hoi_dong as KDC  # noqa: PLC0415

    md = ("# 1. ĐẶT VẤN ĐỀ\n\n1. Xác định độ chệch và giới hạn đồng thuận 95% của huyết áp tâm thu máy cổ tay so với "
          "máy bắp tay.\n")
    assert KDC.loi_k10(md) == []
    co_so = md.replace("giới hạn đồng thuận 95% của", "giới hạn đồng thuận 95%: −6,4 đến 8,4 mmHg của")
    assert KDC.loi_k10(co_so)
    assert KDC.loi_k10(md.replace("giới hạn đồng thuận 95% của", "95% limits of agreement −6.4 to 8.4 của"))


def test_mo_ta_bo_tinh_neu_cong_thuc_va_luc_mau_cho_strobe_10():
    pytest.importorskip("scipy")
    import re  # noqa: PLC0415

    mo_ta = C.tinh("method_agreement", {"nguong_lam_sang": 10, "sd_hieu": 3.8, "chech": 1.0})["mo_ta"]
    yt = next(y for y in K._STROBE_TIEU_CHI[("10", "chung")][3] if y.ten == "công thức/phương pháp")
    assert re.search(yt.mau, mo_ta, K._C)
    assert "lực mẫu 80,2%" in mo_ta


def test_kich_ban_dat_van_de_va_sai_lech_neu_tam_quan_trong_va_loai_sai_lech():
    import re  # noqa: PLC0415

    import gia_lap_bien_the_kho as KHO  # noqa: PLC0415

    g1 = KHO.kich_ban_kho()["cat_ngang_dong_thuan"]["pi"]["G1"]
    assert re.search(TC.TAM_QUAN_TRONG, g1["background_problem"], K._C)  # SANRA 1
    yt = next(y for y in K._STROBE_TIEU_CHI[("9", "chung")][3] if y.ten == "nguồn sai lệch cụ thể")
    assert all(re.search(yt.mau, b["sai_lech"], K._C) for b in g1["bias_controls"])  # STROBE 9: nêu LOẠI sai lệch


def test_g10_yeu_to_nhieu_va_yeu_to_chinh_cua_dong_thuan(monkeypatch, tmp_path):
    """Lượt l5 (07/12/2026): đề cương thống nhất G10 in «Yếu tố nhiễu: [CẦN BỔ SUNG]» và «phơi nhiễm/yếu tố chính:
    [CẦN BỔ SUNG]» ⇒ G10-AUTO-06/09 REVIEW. Hai phép đo trên cùng người: không nhiễu, yếu tố chính = phép đo so sánh."""
    import quyet_dinh_da_chot as Q  # noqa: PLC0415

    meta = {"gate_params": {"G1": {BT.KHOA_G1: {"ma": "method_agreement"}}}}
    assert BT.nhieu_g10(meta).startswith("Không áp dụng — hai phương pháp đo trên cùng người")
    assert BT.nhieu_g10({"gate_params": {"G1": {BT.KHOA_G1: {"ma": "count_outcome"}}}}) is None
    mt = [{"vai_tro": "ket_cuc_chinh", "bien": "ha_a", "khai_niem": "huyết áp máy cổ tay"},
          {"vai_tro": "phep_do_so_sanh", "bien": "ha_b", "khai_niem": "huyết áp máy bắp tay"},
          {"vai_tro": "mo_ta", "bien": "tuoi", "khai_niem": "tuổi"}]
    monkeypatch.setattr(Q, "ma_tran", lambda *_a: mt)
    monkeypatch.setattr(Q, "ma_thiet_ke", lambda *_a: "cross_sectional")
    kq: dict = {}
    Q._theo_thiet_ke(tmp_path, "ZZ", meta, None, lambda k, v, _n: kq.setdefault(k, v))
    assert kq["confounders"] == [BT.nhieu_g10(meta)]
    assert kq["exposure"] == ("Không có phơi nhiễm — đối chiếu hai phương pháp đo trên cùng người; phương pháp so "
                              "sánh: huyết áp máy bắp tay (`ha_b`)")
    kq.clear()
    monkeypatch.setattr(Q, "ma_tran", lambda *_a: mt[:1])
    Q._theo_thiet_ke(tmp_path, "ZZ", meta, None, lambda k, v, _n: kq.setdefault(k, v))
    assert kq["exposure"] == "Không có phơi nhiễm — đối chiếu hai phương pháp đo trên cùng người"


def test_run_g3_auto_bang_do_nhay_theo_bo_tinh_dong_thuan_khi_ma_chuoi_cat_ngang_ty_le():
    """Lượt 3 (06/12/2026): mã chuỗi cắt ngang + effect_type PREVALENCE ⇒ G3 in bảng p × d (ô cơ sở 385) trong khi N
    chính theo Lu 2016 = 148 ⇒ G3-AUTO-09 REVIEW. Bảng độ nhạy phải là bảng của bộ tính biến thể, nhãn đúng đại lượng
    đã nhân (khoảng đệm Δ − |μ| − z·σ)."""
    pytest.importorskip("scipy")
    import copy  # noqa: PLC0415
    import json  # noqa: PLC0415
    import subprocess  # noqa: PLC0415

    import test_g3_quality_gate as TG  # noqa: PLC0415

    study = ten_tam("TEST-G3-DONG-THUAN-DO-NHAY-20261207")
    study_dir = TG.REPO_ROOT / "exports" / study
    TG._rmtree_retry(study_dir)
    try:
        TG._seed_g0_g1(study_dir, "cross_sectional")
        p_meta = study_dir / "study_meta.json"
        meta = json.loads(p_meta.read_text(encoding="utf-8"))
        meta.setdefault("gate_params", {}).setdefault("G1", {})[BT.KHOA_G1] = copy.deepcopy(
            {"ma": "method_agreement", "co_mau": {"tham_so": {"nguong_lam_sang": 10, "sd_hieu": 3.8, "chech": 1.0}}})
        p_meta.write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
        kq = subprocess.run(
            [TG.PYTHON, str(GOC / "tools" / "run_g3_auto.py"), "--study", study, "--effect-type", "PREVALENCE",
             "--prevalence", "0.5", "--precision", "0.05", "--dropout", "0.05"],
            cwd=TG.REPO_ROOT, capture_output=True, text=True, timeout=180)
        assert kq.returncode in (0, 3) and "G3 TÍNH XONG" in kq.stdout, kq.stdout + kq.stderr
        cp = json.loads((study_dir / "G3_checkpoint.json").read_text(encoding="utf-8"))
        assert cp["n_total"] == 148 and cp["bien_the_co_mau"]["ma"] == "method_agreement"
        a4 = (study_dir / f"G3_A4_SAMPLE_SIZE_{study}.md").read_text(encoding="utf-8")
        phan3 = a4.split("PHẦN 3", 1)[1].split("PHẦN 4", 1)[0]
        assert "Bảng: Power × (Δ − |μ| − z·σ) → N tổng" in phan3 and "theo bộ tính biến thể «method_agreement»" in phan3
        assert "p ước lượng" not in phan3
        dong_80 = next(d for d in phan3.splitlines() if d.startswith("| 80% |"))
        assert [o.strip() for o in dong_80.split("|")[2:5]] == ["228", "148", "104"], dong_80  # ô cơ sở = N
    finally:
        TG._rmtree_retry(study_dir)


# ───────────────────────────── G6 · lời văn kịch bản · G7 · nhất quán xuyên cổng ─────────────────────────────
TS_DT = {"phuong_phap_a": "a", "phuong_phap_b": "b", "nguong_lam_sang": 10.0}


def _kq_dt(**sua) -> dict:
    """Kết quả THẬT của bộ máy đồng thuận (`phan_tich_thiet_ke_dac_thu.tinh("dong_thuan")`) trên 300 người mô phỏng."""
    pytest.importorskip("scipy")
    import phan_tich_thiet_ke_dac_thu as P  # noqa: PLC0415

    kq = P.tinh("dong_thuan", _sinh(300, 21), dict(TS_DT))
    kq.update(sua)
    return kq


def _v_g6(**sua) -> dict:
    v = {"outcome": "ha_a", "vai_tro_ma_tran": {"phep_do_so_sanh": "ha_b"}, "all_vars": ["ha_a", "ha_b", "tuoi"],
         "exposure": "nhom", "covariates": ["tuoi"]}
    v.update(sua)
    return v


META_DT = {"gate_params": {"G1": {BT.KHOA_G1: {"ma": "method_agreement",
                                               "co_mau": {"tham_so": {"nguong_lam_sang": 10, "sd_hieu": 3.8,
                                                                      "chech": 1.0}}}}}}


def test_g6_ap_dong_thuan_lay_cap_theo_ma_tran_va_nguong_g1():
    import run_g6_auto as RG6  # noqa: PLC0415

    v = _v_g6()
    assert RG6.ap_dong_thuan(v, META_DT) is None
    assert (v["dt_phuong_phap_b"], v["dt_nguong"], v["exposure"], v["covariates"]) == ("ha_b", 10.0, None, [])
    assert any("hiệu = ha_a − ha_b" in d for d in v["detection_log"])
    v2 = _v_g6()
    assert RG6.ap_dong_thuan(v2, {}) is None and v2["dt_nguong"] is None  # vắng Δ ⇒ vẫn tính, không đối chiếu ±Δ


@pytest.mark.parametrize("sua, chu", [
    ({"vai_tro_ma_tran": {}}, "phep_do_so_sanh"),
    ({"outcome": None}, "không xác định được kết cục chính"),
    ({"vai_tro_ma_tran": {"phep_do_so_sanh": "HA_A"}}, "cùng một biến"),
    ({"all_vars": ["ha_a", "tuoi"]}, "KHÔNG có trong từ điển G5: ha_b"),
])
def test_g6_ap_dong_thuan_dung_khi_thieu_cap(sua, chu):
    import run_g6_auto as RG6  # noqa: PLC0415

    v = _v_g6(**sua)
    ly_do = RG6.ap_dong_thuan(v, META_DT)
    assert ly_do and chu in ly_do and "dt_phuong_phap_b" not in v


def test_g6_nhan_hiep_bien_dac_thu_va_bang_a7_dong_thuan():
    import run_g6_auto as RG6  # noqa: PLC0415

    # ap_dong_thuan đã xoá hiệp biến ⇒ nhãn nói rõ «không áp dụng» thay ô chờ điền «[xem SAP §5]» (G6-AUTO-07)
    assert RG6._nhan_hiep_bien([], "cross_sectional", dong_thuan=True).startswith(
        "Không áp dụng — đồng thuận hai phương pháp đo trên cùng người")
    assert RG6._nhan_hiep_bien_v([], "cross_sectional", {"dong_thuan": True}).startswith("Không áp dụng — đồng thuận")
    assert not RG6._nhan_hiep_bien_v([], "cross_sectional", {}).startswith("Không áp dụng — đồng thuận")
    v = {"dong_thuan": True, "outcome": "ha_a", "dt_phuong_phap_b": "ha_b", "dt_nguong": 10.0}
    dt = RG6._dac_thu(v)
    assert dt["nhan"].startswith("đồng thuận hai phương pháp đo") and "±10 định trước" in dt["phuong_phap"]
    assert dt["bien"] == "ha_a − ha_b (cùng người)" and "√(3s²/n)" in dt["phuong_phap"]
    assert "định trước" not in RG6._dac_thu({**v, "dt_nguong": None})["phuong_phap"]
    bang = dict(RG6._bang_dong_thuan(v))
    b3 = next(h for t, h in bang.items() if t.startswith("Bảng 3"))
    assert [h[3] for h in b3[2:4]] == ["cận dưới KTC so −10", "cận trên KTC so +10"]
    assert [h[3] for h in dict(RG6._bang_dong_thuan({**v, "dt_nguong": None})).popitem()[1][2:4]] == ["—", "—"]
    assert any("`ha_b`" in d for d in RG6._dong_bien_a7(v, None, "ha_a", None))


def test_loi_van_kich_ban_dong_thuan_ba_nhanh_ket_luan():
    from types import SimpleNamespace  # noqa: PLC0415

    import gia_lap_tron_vong as GT  # noqa: PLC0415

    gia = SimpleNamespace(_so_vn=GT.TronVong._so_vn)
    kq = _kq_dt()
    gt = GT.TronVong._gia_tri_dong_thuan(gia, kq)
    assert gt["dt_n"] == 300 and gt["dt_ngoai"] == kq["ngoai_gioi_han"]["so"]
    assert gt["dt_ngoai_pct"] == GT.TronVong._so_vn(100 * kq["ngoai_gioi_han"]["ty_le"], 1)
    assert gt["dt_ket_luan_ngan"] == "đạt (cận ngoài KTC 95% nằm trong ngưỡng)"
    lo = GT.TronVong._so_vn(kq["gioi_han_dong_thuan"]["duoi"]["ci_95"][0], 2).replace("-", "−")
    assert lo.startswith("−") and f"({lo} và " in gt["dt_ket_luan"] and "±10 mmHg" in gt["dt_ket_luan"]
    assert gt["dt_icc_xep_loai"] == kq["icc"]["xep_loai"]["uoc"]
    giua = GT.TronVong._gia_tri_dong_thuan(gia, _kq_dt(nguong_lam_sang={"delta": 10.0, "gioi_han_trong_nguong": True,
                                                                        "ktc_trong_nguong": False}))
    assert giua["dt_ket_luan_ngan"] == "chưa đủ chắc (cận ngoài KTC 95% vượt ngưỡng)"
    vuot = GT.TronVong._gia_tri_dong_thuan(gia, _kq_dt(nguong_lam_sang={"delta": 10.0, "gioi_han_trong_nguong": False,
                                                                        "ktc_trong_nguong": False}))
    assert vuot["dt_ket_luan_ngan"] == "không đạt (giới hạn đồng thuận vượt ngưỡng)"
    p_nho = GT.TronVong._gia_tri_dong_thuan(gia, _kq_dt(chech_ty_le={"do_doc": -0.0312, "p": 0.0002}))
    assert p_nho["dt_ct_p"] == "p < 0,001" and p_nho["dt_ct_doc"].startswith("−")


def _tt_dt(**sua) -> dict:
    kq = _kq_dt(**sua)
    return {"loai_dac_thu": "dong_thuan", "dac_thu": kq, "n_total": kq["n"],
            "dac_ta_phan_tich": {"loai_dac_thu": "dong_thuan", **TS_DT}}


def test_khoi_g7_dong_thuan_chep_nguyen_van_grras_13_va_qua_tu_kiem():
    import json  # noqa: PLC0415

    import run_g7_auto as G7  # noqa: PLC0415

    tt = _tt_dt()
    kq = tt["dac_thu"]
    van = "\n".join(G7._khoi_dac_thu_g6("dong_thuan", kq, "G6_analysis_summary.json", chinh="dong_thuan"))
    dc, gh = kq["do_chech"], kq["gioi_han_dong_thuan"]
    assert (f"Ước lượng chính — phân tích chính theo SAP: độ chệch (trung bình của hiệu a − b) = "
            f"{G7._so_g6(dc['uoc'])} (95% CI {G7._ci_g6(dc['ci_95'])})") in van
    for k, ten in (("duoi", "Giới hạn dưới"), ("tren", "Giới hạn trên")):
        assert f"| {ten} | {G7._so_g6(gh[k]['uoc'])} | {G7._ci_g6(gh[k]['ci_95'])} |" in van
    assert f"Đối chiếu ngưỡng chấp nhận định trước Δ = {G7._so_g6(10.0)}: cả hai cận ngoài của KTC 95%" in van
    icc = G7._so_g6(kq["icc"]["uoc"])
    assert f"ICC (mô hình hai chiều ngẫu nhiên, đồng thuận tuyệt đối, một lần đo) = {icc}" in van
    assert "Chệch tỷ lệ (hồi quy hiệu theo trung bình hai phép đo)" in van and "Shapiro–Wilk" in van
    assert G7.kiem_so_trich_g6(van, json.dumps(tt, ensure_ascii=False)) == []
    khac = "\n".join(G7._khoi_dac_thu_g6("dong_thuan", kq, "x.json", chinh=None))
    assert "Ước lượng chính: độ chệch" in khac and "phân tích chính theo SAP" not in khac
    giua = _kq_dt(nguong_lam_sang={"delta": 10.0, "gioi_han_trong_nguong": True, "ktc_trong_nguong": False})
    assert "nhưng cận ngoài KTC 95% của chúng vượt ngưỡng" in "\n".join(G7._khoi_dong_thuan_g6(giua, "x", ""))
    vuot = _kq_dt(nguong_lam_sang={"delta": 10.0, "gioi_han_trong_nguong": False, "ktc_trong_nguong": False})
    assert f"giới hạn đồng thuận vượt ngưỡng ±{G7._so_g6(10.0)}" in "\n".join(G7._khoi_dong_thuan_g6(vuot, "x", ""))


def test_phan_tich_chinh_g6_dong_thuan_doi_cap_phuong_phap():
    import run_g7_auto as G7  # noqa: PLC0415

    tt = _tt_dt()
    dac_ta = {"loai_dac_thu": "dong_thuan", "phuong_phap_a": "a", "phuong_phap_b": "b"}
    assert G7._phan_tich_chinh_g6(tt, dac_ta) == "dong_thuan"
    assert G7._phan_tich_chinh_g6(tt, {**dac_ta, "phuong_phap_b": "c"}) is None
    assert G7._phan_tich_chinh_g6(tt, {**dac_ta, "phuong_phap_a": "c"}) is None


def test_g6_doc_du_lieu_dem_thieu_theo_tung_cot_truoc_khi_loai(monkeypatch):
    """STROBE 14b (lượt trọn vòng l7, 07/12/2026): G6 đếm số ca thiếu của TỪNG cột cần trên quần thể sau lọc, trước khi
    loại listwise; `doc_du_lieu` giữ nguyên chữ ký cũ."""
    import pandas as pd  # noqa: PLC0415
    import phan_tich_thiet_ke_dac_thu as PT  # noqa: PLC0415

    df = pd.DataFrame({"a": [1, "", 3, None, 5, 6], "b": [1, 2, "", None, 5, 6], "khac": ["", "", "", "", "", ""]})
    monkeypatch.setattr(PT, "_doc_df_khoa", lambda study, can, loc: (df, Path("khoa.csv"), {}))
    hang, csv_khoa, bo, thieu = PT.doc_du_lieu_dem_thieu("ZZ", ["a", "b"])
    assert thieu == {"a": 2, "b": 2} and bo == 3 and len(hang) == 3 and csv_khoa.name == "khoa.csv"
    assert PT.doc_du_lieu("ZZ", ["a", "b"]) == (hang, csv_khoa, bo)
    with pytest.raises(PT.TuChoi, match="thiếu cột"):
        PT.doc_du_lieu_dem_thieu("ZZ", ["a", "khong_co"])


def test_g6_chay_dong_thuan_ghi_thieu_theo_bien_vao_tom_tat(tmp_path, monkeypatch):
    """Đường THẬT của `chay` (dữ liệu khoá giả lập, không kiểm chéo): tóm tắt G6 ghi `thieu_theo_bien` cạnh
    `n_loai_thieu` — nguồn của câu STROBE 14b ở bản thảo G7."""
    import json  # noqa: PLC0415

    import cau_noi_spss as S  # noqa: PLC0415
    import pandas as pd  # noqa: PLC0415
    import phan_tich_thiet_ke_dac_thu as P  # noqa: PLC0415

    pytest.importorskip("scipy")
    df = pd.DataFrame(_sinh(60, 5)).astype({"a": object, "b": object})
    df.loc[[0, 1, 2], "a"] = ""
    df.loc[[2, 3], "b"] = None
    monkeypatch.setattr(P, "_g4_da_khoa", lambda study: None)
    monkeypatch.setattr(P, "_doc_df_khoa", lambda study, can, loc: (df, tmp_path / "khoa.csv", {}))
    monkeypatch.setattr(P, "thu_muc_de_tai", lambda study: tmp_path)
    monkeypatch.setattr(P, "bang1_dac_thu", lambda study, loai, ts: None)
    monkeypatch.setattr(S, "tim_du_lieu_khoa", lambda study: (None, {}))
    P.chay("ZZ", "G6", "dong_thuan", dict(TS_DT), kiem_cheo_bat=False)
    tom = json.loads((tmp_path / "G6_analysis_summary.json").read_text(encoding="utf-8"))
    assert tom["thieu_theo_bien"] == {"a": 3, "b": 2} and tom["n_loai_thieu"] == 4 and tom["n_total"] == 56


def test_khoi_g7_dong_thuan_bao_thieu_theo_tung_phep_do_strobe_14b():
    """Lượt l7: tóm tắt G6 chỉ có tổng `n_loai_thieu` ⇒ §3 không có số thiếu theo biến, K18 chặn STROBE 2007 14b dù G10
    đã khoá. Khối đồng thuận chép nguyên văn `thieu_theo_bien` + `n_loai_thieu`, qua bộ tự kiểm số G6 và tiêu chí K18;
    tóm tắt không có số theo cột ⇒ không in (không suy từ n tổng)."""
    import json  # noqa: PLC0415
    import re  # noqa: PLC0415

    import run_g7_auto as G7  # noqa: PLC0415
    import tieu_chi_ban_thao as TB  # noqa: PLC0415

    tt = {**_tt_dt(), "n_loai_thieu": 4, "thieu_theo_bien": {"a": 3, "b": 2}}
    van = "\n".join(G7._khoi_dac_thu_g6("dong_thuan", tt["dac_thu"], "G6_analysis_summary.json",
                                        chinh="dong_thuan", tom=tt))
    assert ("Dữ liệu thiếu theo từng phép đo (đếm trước khi loại, G6): `a` thiếu ở 3 người · `b` thiếu ở 2 người; "
            "4 người không đủ cả hai phép đo bị loại khỏi phân tích (phân tích ca đầy đủ, không điền khuyết)") in van
    assert G7.kiem_so_trich_g6(van, json.dumps(tt, ensure_ascii=False)) == []
    mau = TB._GHI_DE[("STROBE 2007", "14b")]["yeu_to"][0].mau
    dong = [d for d in van.split("\n") if d.startswith("Dữ liệu thiếu theo từng phép đo")]
    assert len(dong) == 1 and re.search(mau, dong[0])
    # đường thật của §3 (và §5 độ nhạy): khối ước lượng của MỘT tóm tắt G6 chuyển chính tóm tắt đó vào khối đồng thuận
    s3 = "\n".join(G7._khoi_uoc_luong_g6(tt, "G6_analysis_summary.json", chinh="dong_thuan"))
    assert "`a` thiếu ở 3 người · `b` thiếu ở 2 người; 4 người không đủ cả hai phép đo" in s3
    khong = "\n".join(G7._khoi_dac_thu_g6("dong_thuan", tt["dac_thu"], "x.json", chinh="dong_thuan"))
    assert "Dữ liệu thiếu theo từng phép đo" not in khong
    chi_cot = "\n".join(G7._khoi_dong_thuan_g6(tt["dac_thu"], "x", "", {"thieu_theo_bien": {"a": 0, "b": 0}}))
    assert "`a` thiếu ở 0 người · `b` thiếu ở 0 người " in chi_cot and "bị loại khỏi phân tích" not in chi_cot


def _g3_dt(tmp_path, **sua):
    import json  # noqa: PLC0415

    cp = {"hypothesis_type": "descriptive_precision", "bien_the_co_mau": {"ma": "method_agreement", "n": 148},
          "n_total": 148, "n_adjusted": 156, "alpha": 0.05, "power": 0.80, "dropout": 0.05, "confirmed_n": 156}
    cp.update(sua)
    (tmp_path / "G3_checkpoint.json").write_text(json.dumps(cp), encoding="utf-8", newline="\n")


def test_nhat_quan_tinh_lai_co_mau_bang_bo_tinh_bien_the(tmp_path):
    """Lượt 3 (06/12/2026): trục tính lại cỡ mẫu dùng p(1−p)/d² của mã chuỗi ⇒ 385/406 so với 148/156 theo Lu 2016 ⇒
    LỆCH CỨNG giả chặn ký G4. Đúng: tính lại bằng CHÍNH bộ tính biến thể."""
    pytest.importorskip("scipy")
    import nhat_quan_xuyen_cong as NQ  # noqa: PLC0415

    _g3_dt(tmp_path)
    kq = NQ._truc_tinh_lai_co_mau(tmp_path, "ZZ", META_DT, "")
    assert kq["muc"] == NQ.MUC_KHOP and "bộ tính biến thể «method_agreement»" in kq["ten"], kq
    assert "N phân tích được 148" in kq["ghi_chu"] and "N cần 156" in kq["ghi_chu"]
    _g3_dt(tmp_path, n_total=385)
    kq = NQ._truc_tinh_lai_co_mau(tmp_path, "ZZ", META_DT, "")
    assert kq["muc"] == NQ.MUC_LECH_CUNG and "n_total = 385 ≠ tính lại 148" in kq["ghi_chu"]
    _g3_dt(tmp_path, confirmed_n=150)
    kq = NQ._truc_tinh_lai_co_mau(tmp_path, "ZZ", META_DT, "")
    assert kq["muc"] == NQ.MUC_LECH_CUNG and "N đã chốt 150 < N cần 156" in kq["ghi_chu"]
    (tmp_path / "DE_CUONG_NOP_HOI_DONG_ZZ.md").write_text("Cỡ mẫu tối thiểu là 140 người.\n", encoding="utf-8",
                                                          newline="\n")
    _g3_dt(tmp_path)
    kq = NQ._truc_tinh_lai_co_mau(tmp_path, "ZZ", META_DT, "")
    assert kq["muc"] == NQ.MUC_LECH_MEM and "không lần nào là 156" in kq["ghi_chu"], kq


def test_vai_phep_do_so_sanh_trong_spss_va_sap_g4():
    import cau_noi_spss as CS  # noqa: PLC0415
    import run_g4_auto as G4  # noqa: PLC0415

    assert CS._VAI_TRO_SPSS["phep_do_so_sanh"] == "TARGET"
    assert CS.UU_TIEN_VAI_TRO.index("phep_do_so_sanh") < CS.UU_TIEN_VAI_TRO.index("mo_ta")
    sap = "### §3 Mô tả\n- a\n### §4 Phân tích chính\n- **Trình bày:** bảng\n"
    khung = {"bien_cau_truc": {"phep_do_so_sanh": "ha_b"}, "khai_niem": {"ha_b": "máy bắp tay"}}
    ra = G4._them_bien_vai_tro(sap, khung)
    assert "biến đo bằng phương pháp so sánh `ha_b` (máy bắp tay)" in ra


def test_ve_bland_altman_ve_duong_nguong_dinh_truoc(tmp_path):
    pytest.importorskip("matplotlib")
    import bieu_do_do_luong as BL  # noqa: PLC0415

    rows = _sinh(120, 4)
    a = [float(r["a"]) for r in rows]
    b = [float(r["b"]) for r in rows]
    co = BL.ve_bland_altman(a, b, tmp_path / "co.png", nguong=10.0)
    khong = BL.ve_bland_altman(a, b, tmp_path / "khong.png")
    assert co["nguong_lam_sang"] == 10.0 and "nguong_lam_sang" not in khong
    assert (tmp_path / "co.png").stat().st_size > 0


def test_luu_nen_g0_bo_ban_luu_bak(tmp_path):
    """`GiaLap.luu_nen_g0` chép tệp G0_* làm nền ngoại tuyến nhưng bỏ bản lưu «.bak-<thời điểm>» và hai tệp agent."""
    from types import SimpleNamespace  # noqa: PLC0415

    import gia_lap_dinh_ky as GL  # noqa: PLC0415

    out, nen = tmp_path / "out", tmp_path / "nen"
    out.mkdir()
    for ten in ("G0_A1_PICO_FINER_ZZ.md", "G0_A1_PICO_FINER_ZZ.bak-20261207-043144.md", "G0_pubmed_raw.json",
                "G0_TONG_HOP_BANG_CHUNG_ZZ.json", "G1_checkpoint.json"):
        (out / ten).write_text("{}", encoding="utf-8", newline="\n")
    gia = SimpleNamespace(kb={}, _cp=lambda _g: {"n_pmids": 5}, _g0_bi_chan_vi_nguon=lambda: False,
                          _nen_g0=lambda: nen, out=out, study="ZZ", _meta=lambda: {"topic": "t", "query_en": "q"},
                          _luu_nhanh_day_du=lambda: None)
    GL.GiaLap.luu_nen_g0(gia)
    assert sorted(p.name for p in nen.iterdir()) == ["G0_A1_PICO_FINER_ZZ.md", "G0_pubmed_raw.json", "_nen.json"]


def test_ma_tran_nhan_vai_phep_do_so_sanh():
    import ma_tran_muc_tieu_bien as MT  # noqa: PLC0415

    assert "phep_do_so_sanh" in MT.VAI_TRO
    vt = MT.vai_tro_tu_dong([{"vai_tro": "ket_cuc_chinh", "bien": "ha_a", "kieu": "lien_tuc"},
                             {"vai_tro": "phep_do_so_sanh", "bien": "ha_b", "kieu": "lien_tuc"},
                             {"vai_tro": "phep_do_so_sanh", "bien": "ha_c", "kieu": "lien_tuc"}])
    assert vt["ket_cuc"] == "ha_a" and vt["phep_do_so_sanh"] == "ha_b"
    assert MT.vai_tro_tu_dong([{"vai_tro": "ket_cuc_chinh", "bien": "ha_a", "kieu": "lien_tuc"}])[
        "phep_do_so_sanh"] is None


def test_k18_grras_15_ket_qua_chi_tiet_bo_sung_chi_canh_bao():
    """GRRAS 2011 mục 15 («Auxiliary material», chỉ áp khi viết bài báo) có tiêu chí K18 (07/12/2026 — gộp chuỗi M2–M5
    với nền #538, nơi chốt «mọi mục bản thảo có yếu tố» bắt mục rỗng). Chuẩn ghi «if possible» ⇒ thiếu là CẢNH BÁO,
    không chặn; câu ở Bàn luận không là bằng chứng (chương của mục: Kết quả · Phụ lục · tuyên bố cuối bài)."""
    import tieu_chi_ban_thao as TB  # noqa: PLC0415

    muc = next(m for m in TB.danh_sach_muc_ban_thao("GRRAS 2011", "cross_sectional", "method_agreement") or []
               if m.ma == "15")
    assert muc.yeu_to and muc.chan is False and "if possible" in muc.ly_do_khong_chan

    def cham(ket_qua: str, ban_luan: str = "Bàn luận.") -> object:
        md = (f"## PHƯƠNG PHÁP\n\nMô tả.\n\n## KẾT QUẢ\n\n{ket_qua}\n\n## BÀN LUẬN\n\n{ban_luan}\n\n"
              "## KẾT LUẬN\n\nKết luận.\n")
        bt = TB.tach_ban_thao(md, nghiem=True)
        return K.cham_muc(muc, bt.md_sach, bt.cac_phan, khoi_fn=bt.khoi, co_so_lieu=True)

    co = "Số đo từng cặp của 148 người được trình bày ở tài liệu bổ sung S1."
    assert cham(co).trang_thai == "dat"
    assert cham("Kết quả chi tiết theo từng người đo xem phụ lục 2.").trang_thai == "dat"
    r = cham("Độ chệch 1,2 mmHg.")
    assert r.trang_thai == "canh_bao" and r.thieu == ["kết quả chi tiết ở tài liệu bổ sung/trực tuyến"], r
    assert cham("Độ chệch 1,2 mmHg.", ban_luan=co).trang_thai == "canh_bao"


_THU = ("Máy đo huyết áp cổ tay tự động (dao động kế), cổ tay trái ngang tim, người bệnh ngồi nghỉ 5 phút; điều dưỡng "
        "thứ nhất đo 2 lần cách 1 phút, ghi trung bình")
_SO_SANH = ("Máy đo huyết áp bắp tay tự động đã kiểm định, băng quấn theo chu vi cánh tay, tay phải; điều dưỡng thứ "
            "hai đo 2 lần cách 1 phút, ghi trung bình")
_THUC_TE = ("2 điều dưỡng thực hiện toàn bộ 4 lần đo trên mỗi người tham gia (mỗi điều dưỡng chỉ đo một máy, đo 2 "
            "lần cách 1 phút); cả hai đã tập huấn đo huyết áp theo quy trình chuẩn của phòng khám, kinh nghiệm đo "
            "huyết áp 6 năm và 9 năm")


def _meta_grras(**g7) -> dict:
    return {"gate_params": {"G1": {BT.KHOA_G1: {"ma": "method_agreement", "phuong_phap_thu": _THU,
                                                "phuong_phap_so_sanh": _SO_SANH}},
                            "G7": dict(g7)}}


def _ban_thao_grras(khoi: dict) -> str:
    """Bản thảo tối thiểu: khối GRRAS đặt đúng chỗ bộ sinh đặt (Phương pháp §3, cuối Kết quả)."""
    return ("# Đồng thuận máy đo huyết áp cổ tay và bắp tay\n\n## PHƯƠNG PHÁP\n\n" + "\n".join(khoi["phuong_phap_3"])
            + "\n\n## KẾT QUẢ\n\n**Đặc điểm nền — Bảng 1:**\n\nN = 156 người đủ hai phép đo.\n\n"
            + "\n".join(khoi["ket_qua"]) + "\n\n## BÀN LUẬN\n\nBàn luận.\n\n## KẾT LUẬN\n\nKết luận.\n")


def _grras_k18(md: str) -> dict:
    import tieu_chi_ban_thao as TB  # noqa: PLC0415

    kq = TB.doi_chieu_ban_thao(md, "cross_sectional", co_so_lieu=True, bien_the="method_agreement")
    return {r.ma: r for r in kq["ket_qua"] if r.chuan == "GRRAS 2011"}


def test_khoi_grras_g7_chep_phuong_phap_g1_va_loi_khai_thuc_te():
    """Gộp chuỗi M2–M5 với nền (07/12/2026): từ #534 K18 áp GRRAS cho bản thảo; trọn vòng thiếu GRRAS 2, 11, 12 vì G7
    chưa chép dữ kiện. Khối mới: mục 2 chép tên + mô tả từng phương pháp G1 trên CÙNG một dòng; mục 11, 12 chép lời khai
    tác giả về người đo THỰC TẾ — không chép số đã định vào Kết quả; vắng lời khai ⇒ ô [CẦN] và K18 vẫn báo thiếu."""
    import run_g7_auto as G7  # noqa: PLC0415

    assert "measurement_conduct_actual" in G7.KHOA_TAC_GIA_BAN_THAO
    k = G7._khoi_grras_g7(_meta_grras(measurement_conduct_actual=_THUC_TE), "cross_sectional")
    assert f"*Phương pháp đo cần đánh giá:* {_THU}.  " in k["phuong_phap_3"]
    assert f"*Phương pháp so sánh:* {_SO_SANH}.  " in k["phuong_phap_3"]
    assert f"*Triển khai đo thực tế:* {_THUC_TE}.  " in k["ket_qua"]
    r = _grras_k18(_ban_thao_grras(k))
    assert [r[m].trang_thai for m in ("2", "11", "12")] == ["dat"] * 3, {m: r[m].thieu for m in ("2", "11", "12")}
    # vắng lời khai: ô [CẦN] cùng dòng nhãn — mục 11, 12 thiếu, không đạt nhờ chữ của ô hay của nhãn
    k0 = G7._khoi_grras_g7(_meta_grras(), "cross_sectional")
    dong = [d for d in k0["ket_qua"] if d.startswith("*Triển khai đo thực tế:*")]
    assert len(dong) == 1 and "[CẦN" in dong[0] and "measurement_conduct_actual" in dong[0]
    r0 = _grras_k18(_ban_thao_grras(k0))
    assert r0["11"].trang_thai == "thieu" and r0["12"].trang_thai == "thieu", (r0["11"].thieu, r0["12"].thieu)
    assert r0["2"].trang_thai == "dat"


def test_khoi_grras_g7_khong_ap_cho_bien_the_khac():
    import run_g7_auto as G7  # noqa: PLC0415

    meta = {"gate_params": {"G1": {BT.KHOA_G1: {"ma": "crossover"}}}}
    assert G7._khoi_grras_g7(meta, "rct") == {"phuong_phap_3": [], "ket_qua": []}
    assert G7._khoi_grras_g7({}, "cross_sectional") == {"phuong_phap_3": [], "ket_qua": []}


def test_kich_ban_dong_thuan_khai_trien_khai_do_thuc_te():
    """Kịch bản kho khai lời tác giả về người đo thực tế (bộ giả lập chép `KHOA_TAC_GIA_BAN_THAO` trước lượt G7)."""
    import gia_lap_bien_the_kho as GBK  # noqa: PLC0415

    kb = GBK.kich_ban_kho()["cat_ngang_dong_thuan"]
    tg = kb["ho_so_tron_vong"]["tac_gia_G7"]
    assert tg["measurement_conduct_actual"].startswith(_THUC_TE)


def test_khoi_chuan_bao_cao_g7_noi_khoi_grras(tmp_path):
    """Đường thật: `khoi_chuan_bao_cao_g7` (bộ sinh G7 gọi) nối khối GRRAS vào Phương pháp §3 và cuối Kết quả."""
    import json  # noqa: PLC0415

    import run_g7_auto as G7  # noqa: PLC0415

    (tmp_path / "study_meta.json").write_text(json.dumps(_meta_grras(measurement_conduct_actual=_THUC_TE),
                                                         ensure_ascii=False), encoding="utf-8", newline="\n")
    ra = G7.khoi_chuan_bao_cao_g7(tmp_path, "ZZ", "cross_sectional")
    assert f"*Phương pháp đo cần đánh giá:* {_THU}.  " in ra["phuong_phap_3"]
    assert f"*Triển khai đo thực tế:* {_THUC_TE}.  " in ra["ket_qua"]
