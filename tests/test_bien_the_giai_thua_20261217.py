"""Biến thể THỬ NGHIỆM NGẪU NHIÊN GIAI THỪA 2 × 2 — factorial_rct (17/12/2026, phạm vi mọi loại nghiên cứu, loại 13/23).

Sổ phạm vi (`config/pham_vi_loai_nghien_cuu.json`) ghi «thử nghiệm giai thừa» là loại chưa có đường trong chuỗi G0–G10,
mã chuỗi RCT. Hai can thiệp được đánh giá trên CÙNG người tham gia: mỗi người được ngẫu nhiên hoá MỘT lần vào một trong
bốn nhóm điều trị (chứng kép · chỉ A · chỉ B · A + B); phân tích chính là phân tích GIAI THỪA định trước «at the
margins» — hồi quy tuyến tính kết cục theo hai yếu tố, hiệu chỉnh yếu tố kia và hiệp biến (Montgomery 2003, PMID
14633287) — báo kèm tương tác A × B và kết quả từng nhóm điều trị (CONSORT giai thừa 2023, Kahan 2023, PMID 38051324)
⇒ bộ máy RIÊNG `mo_hinh_giai_thua.py` (OLS, KTC theo t), họ SAP «giai_thua». Mỗi test khoá một hành vi:

  · mục sổ: mã chuỗi RCT, cỡ mẫu RIÊNG có bộ tính, 6 mục, nguồn đã tra, chuẩn riêng CONSORT giai thừa 2023; bí danh;
    ICMJE qua mã chuỗi «rct» (không bắt PI khai lại);
  · bộ tính: lực khớp mô phỏng ĐỘC LẬP (OLS từng lần rút) cho hiệu ứng chính và tương tác; N là bội số của 4 nhỏ nhất
    đạt lực; n khai thiếu lực/không chia hết cho 4 ⇒ lỗi; độ nhạy nhân CẢ HAI hiệu số;
  · bộ máy: khớp tham chiếu R `lm()` (hiệu chỉnh, tương tác, tổ hợp tuyến tính, nhiều nhánh, thô); kịch bản R của G6 và
    hàm R `giai_thua_lm` khớp Python (khi có Rscript); từ chối dữ liệu sai;
  · G6: cổng nhận họ «giai_thua» trên dòng thi hành; G6 DỪNG khi thiếu yếu tố B trong ma trận hay khi G1 chưa chốt
    thiết kế giai thừa; kiểm giả định (phần dư, phương sai, tương tác, cỡ nhóm);
  · hợp đồng SAP: §4 của biến thể chỉ ra họ «giai_thua» độc quyền; giai thừa bộ phận/nhiều yếu tố/cụm/kết cục khác ⇒
    ngoài phạm vi; «n giai thừa» trong công thức KHÔNG tính;
  · G7: khối kết quả có bảng bốn nhóm điều trị, hai ước lượng chính, tương tác, hiệu ứng trong tầng, nhiều nhánh, thô;
    khối CONSORT giai thừa ở Phương pháp + giới hạn diễn giải ở Bàn luận;
  · giả lập: bộ sinh tìm lại hiệu ứng; chia bốn nhánh của sơ đồ luồng theo dữ liệu khoá; G6.5 đọc đúng ô; kịch bản kế
    thừa RCT không đổi gốc; sổ phạm vi đo trọn vòng.
"""
from __future__ import annotations

import csv
import json
import math
import random
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE / "tools"))

import bien_the_thiet_ke as BT  # noqa: E402
import co_mau_bien_the as CM  # noqa: E402
import g6_quality_gate as Q  # noqa: E402
import gia_dinh_mo_hinh as GD  # noqa: E402
import gia_lap_bien_the_kho as BTK  # noqa: E402
import hop_dong_sap as HD  # noqa: E402
import mo_hinh_giai_thua as M  # noqa: E402
import pham_vi_nghien_cuu as PV  # noqa: E402
import run_g6_auto as G6  # noqa: E402

GT = "factorial_rct"
KB_GT = BTK.kich_ban_kho()["rct_giai_thua"]
RIENG = ["ly_do_giai_thua", "yeu_to_muc", "so_sanh_chinh", "gia_dinh_tuong_tac", "dich_uoc_luong",
         "ngau_nhien_giai_thua"]
HB = ["nen", "tuoi", "gioi"]


def _goc() -> dict:
    import gia_lap_dinh_ky as GLD  # noqa: PLC0415

    return GLD.KICH_BAN["rct_nhi_phan"]


def _meta(kb: dict) -> dict:
    return {"gate_params": {"G1": {"design": "rct", BT.KHOA_G1: kb["pi"]["G1"]["bien_the_thiet_ke"]}}}


def _mau_tham_chieu() -> list:
    """240 người (60 mỗi nhóm điều trị, phân bổ theo i mod 4) sinh tất định bằng random.Random(1217): giá trị nền
    ~ N(155, 10²), tuổi ~ N(60, 10²), giới nhị phân p = 0,5; kết cục = 146 + 0,5(nền − 155) − 5A − 4B + 1,5AB
    + 0,1(tuổi − 60) + N(0, 19²), làm tròn một chữ số thập phân."""
    rd = random.Random(1217)
    hang = []
    for i in range(240):
        a, b = (i % 4) // 2, i % 2
        nen = round(rd.gauss(155, 10), 1)
        tuoi = round(rd.gauss(60, 10), 1)
        gioi = 1 if rd.random() < 0.5 else 0
        y = round(146 + 0.5 * (nen - 155) - 5 * a - 4 * b + 1.5 * a * b + 0.1 * (tuoi - 60) + rd.gauss(0, 19), 1)
        hang.append({"ha": y, "a": a, "b": b, "nen": nen, "tuoi": tuoi, "gioi": gioi})
    return hang


def _ghi_csv(p: Path, hang: list) -> None:
    with p.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(hang[0]))
        w.writeheader()
        w.writerows(hang)


# ═══════════════════════════════════ mục sổ biến thể
def test_giai_thua_ma_chuoi_rct_co_bo_tinh_va_sau_muc():
    st = BT.BIEN_THE[GT]
    assert st["ma_chuoi"] == ("rct",) and st["co_mau"] == "rieng"
    assert GT in CM.BIEN_THE_CO_BO_TINH
    assert [k for k, _ in st["muc"]] == RIENG
    assert {c[2] for c in st["nguon_co_mau"]} == {"14633287"}
    assert {c[2] for c in st["nguon_phuong_phap"]} == {"38051324", "14633287"}
    # RoB 2 cho TỪNG so sánh chính (mỗi yếu tố là một so sánh ngẫu nhiên riêng)
    assert st["danh_gia_sai_lech"][0].startswith("RoB 2 (Sterne 2019, PMID 31462531) cho TỪNG so sánh chính")
    assert st["thiet_ke_hinh"] == st["mau_so_do_luong"] == "giai_thua"
    # chuẩn RIÊNG: CONSORT mở rộng cho thử nghiệm giai thừa 2023
    assert [c[2] for c in st["chuan_bao_cao"]] == ["38051324"]


@pytest.mark.parametrize("pin", ["factorial_rct", "factorial", "giai_thua", "thu_nghiem_giai_thua", "rct_giai_thua"])
def test_bi_danh_giai_thua(pin):
    assert BT.goi_y_tu_pin(pin) == (GT, "rct")


def test_giai_thua_la_thu_nghiem_icmje_qua_ma_chuoi():
    """Phân bổ ngẫu nhiên vào can thiệp ⇒ thử nghiệm lâm sàng theo ICMJE nhờ mã chuỗi «rct» — không cần lời khai PI."""
    assert BT.la_thu_nghiem_icmje("rct", None, GT)[0] is True
    assert BT.la_thu_nghiem_lam_sang(_meta(KB_GT))[0] is True
    assert GT not in BT.BIEN_THE_CAN_KHAI_ICMJE


def test_khoi_kich_ban_dat_va_thieu_muc_thi_bao():
    assert BT.kiem(_meta(KB_GT)) == []
    k = dict(KB_GT["pi"]["G1"]["bien_the_thiet_ke"])
    for khoa in ("gia_dinh_tuong_tac", "dich_uoc_luong", "ngau_nhien_giai_thua"):
        k2 = {x: v for x, v in k.items() if x != khoa}
        loi = BT.kiem({"gate_params": {"G1": {"design": "rct", BT.KHOA_G1: k2}}})
        assert any(f"thiếu «{khoa}»" in x for x in loi), (khoa, loi)


# ═══════════════════════════════════ bộ tính cỡ mẫu (Montgomery 2003)
def _luc_mo_phong(n: int, d_a: float, d_b: float, d_ab: float, sd: float, rho: float, he_so: str, so_lan: int,
                  hat: int) -> float:
    """Lực ĐỘC LẬP: mỗi lần rút một thử nghiệm 2 × 2 cân bằng n người, giá trị nền tương quan ρ với kết cục, khớp OLS
    (lstsq) rồi kiểm t hai phía hệ số «a» của mô hình chính (A + B + nền) hoặc «ab» của mô hình có tương tác — cài đặt
    khác hẳn công thức xấp xỉ chuẩn của bộ tính."""
    np = pytest.importorskip("numpy")
    st = pytest.importorskip("scipy.stats")
    rng = np.random.default_rng(hat)
    m = np.arange(n) % 4
    a, b = (m // 2).astype(float), (m % 2).astype(float)
    tuong_tac = he_so == "ab"
    X0 = np.column_stack([np.ones(n), a, b] + ([a * b] if tuong_tac else []))
    k = 3 if tuong_tac else 1
    nguong = st.t.ppf(0.975, n - X0.shape[1] - 1)
    bac = 0
    for _ in range(so_lan):
        x = rng.standard_normal(n)
        y = d_a * a + d_b * b + d_ab * a * b + sd * (rho * x + math.sqrt(1 - rho * rho) * rng.standard_normal(n))
        X = np.column_stack([X0, x])
        beta, rss, *_ = np.linalg.lstsq(X, y, rcond=None)
        s2 = float(rss[0]) / (n - X.shape[1])
        se = math.sqrt(s2 * float(np.linalg.inv(X.T @ X)[k, k]))
        bac += abs(beta[k] / se) > nguong
    return bac / so_lan


def test_luc_hieu_ung_chinh_va_tuong_tac_khop_mo_phong_doc_lap():
    kq = CM.co_mau_giai_thua(5, 5, 22, 0.0, 0.05, 0.80)
    assert kq["luc_a"] == pytest.approx(_luc_mo_phong(kq["n"], 5, 5, 0, 22, 0.0, "a", 3000, 20261217), abs=0.03)
    # ANCOVA: tương quan nền ρ = 0,5 nhân phương sai với 1 − ρ² ⇒ cần ít người hơn; lực vẫn khớp mô phỏng
    kq2 = CM.co_mau_giai_thua(5, 5, 22, 0.5, 0.05, 0.80)
    assert kq2["n"] < kq["n"]
    assert kq2["luc_a"] == pytest.approx(_luc_mo_phong(kq2["n"], 5, 5, 0, 22, 0.5, "a", 3000, 2026), abs=0.03)
    # tương tác: phương sai β_AB gấp 4 lần hiệu ứng chính (he_so_var = 16) — lực thấp hơn hẳn ở cùng n
    luc_tt = CM.luc_giai_thua(kq["n"], 5, 22, 0.0, 0.05, he_so_var=16.0)
    assert luc_tt == pytest.approx(_luc_mo_phong(kq["n"], 0, 0, 5, 22, 0.0, "ab", 3000, 1217), abs=0.03)
    assert luc_tt < 0.4 < kq["luc"]


def test_n_la_boi_so_cua_4_nho_nhat_dat_luc():
    kq = CM.co_mau_giai_thua(5, 5, 22, 0.0, 0.05, 0.80)
    assert (kq["n"], kq["moi_o"], kq["moi_nhanh_bien"]) == (608, 152, 304) and kq["n"] % 4 == 0
    assert kq["luc"] >= 0.80 > CM.luc_giai_thua(kq["n"] - 4, 5, 22, 0.0, 0.05)
    # yếu tố có hiệu số nhỏ hơn quyết định N
    kq_b = CM.co_mau_giai_thua(6, 4, 22, 0.0, 0.05, 0.80)
    assert kq_b["yeu_to_quyet_dinh"] == "b" and kq_b["n"] > kq["n"]
    for sai in ({"delta_a": 0}, {"sd": 0}, {"rho": 1.0}, {"luc": 1.0}):
        ts = {"delta_a": 5, "delta_b": 5, "sd": 22, "rho": 0.0, "alpha": 0.05, "luc": 0.8} | sai
        with pytest.raises(ValueError):
            CM.co_mau_giai_thua(ts["delta_a"], ts["delta_b"], ts["sd"], ts["rho"], ts["alpha"], ts["luc"])


def test_bo_tinh_tren_kich_ban_va_n_khai_sai():
    cm = KB_GT["pi"]["G1"]["bien_the_thiet_ke"]["co_mau"]
    assert BT._kiem_bo_tinh(GT, cm) == []
    kq = CM.tinh(GT, dict(cm["tham_so"]))
    assert kq["loi"] == [] and kq["can_co"] == ["608 người"]
    # CONSORT giai thừa 2023 mục 7a: câu cỡ mẫu nêu giả định KHÔNG tương tác
    assert "giả định không tương tác" in kq["mo_ta"] and "Montgomery 2003" in kq["mo_ta"]
    # G3 (chủ của N) = N phân tích chia (1 − bỏ cuộc), làm tròn lên: 608 / 0,9 = 675,6 ⇒ 676 = 169 mỗi nhóm
    assert KB_GT["pi"]["G3"]["confirmed_n"] == 676 and 676 % 4 == 0
    assert (KB_GT["pi"]["G3"]["alpha"], KB_GT["pi"]["G3"]["power"]) == (cm["tham_so"]["alpha"], cm["tham_so"]["luc"])
    loi = CM.tinh(GT, dict(cm["tham_so"]) | {"n": 604})["loi"]
    assert loi and "cần ≥ 608 người" in loi[0]
    assert "bội số của 4" in CM.tinh(GT, dict(cm["tham_so"]) | {"n": 610})["loi"][0]
    nt = CM.n_toi_thieu(GT, dict(cm["tham_so"]), luc=0.80, alpha=0.05)
    assert nt["n"] == 608 and nt["nguon"] == "Montgomery 2003, PMID 14633287; Kahan 2023, PMID 38051324"
    # lực cho TƯƠNG TÁC cùng độ lớn: phương sai β_AB gấp bốn hiệu ứng chính (he_so_var 16) ⇒ câu cỡ mẫu nói rõ
    ts = dict(cm["tham_so"])
    kt = CM.tinh(GT, ts | {"delta_tuong_tac": 5})
    assert kt["ket_qua"]["luc_tuong_tac"] == pytest.approx(CM.luc_giai_thua(
        kt["ket_qua"]["n"], 5, ts["sd"], float(ts.get("tuong_quan_nen") or 0.0), ts["alpha"], he_so_var=16.0))
    assert kt["ket_qua"]["luc_tuong_tac"] < 0.4 and "KHÔNG đủ lực phát hiện tương tác" in kt["mo_ta"]


def test_do_nhay_nhan_ca_hai_hieu_so():
    """Nhân riêng delta_a (khoá hiệu ứng) thì yếu tố B vẫn quyết định N ⇒ bảng độ nhạy phẳng; phải nhân cả hai."""
    ts = {"delta_a": 5, "delta_b": 5, "sd": 22}
    goc = CM.n_toi_thieu(GT, dict(ts), he_so=1.0, luc=0.80, alpha=0.05)
    nho = CM.n_toi_thieu(GT, dict(ts), he_so=0.8, luc=0.80, alpha=0.05)
    lon = CM.n_toi_thieu(GT, dict(ts), he_so=1.25, luc=0.80, alpha=0.05)
    assert nho["loi"] == lon["loi"] == goc["loi"] == []
    assert nho["n"] > goc["n"] > lon["n"]
    assert lon["n"] == CM.co_mau_giai_thua(6.25, 6.25, 22, 0.0, 0.05, 0.80)["n"]
    # N luôn là bội số NHỎ NHẤT của 4 đủ lực (bốn ô bằng nhau) — sd = 22 cho đúng 608 nên phải thử nhiều sd
    for sd in (19, 20, 21, 23, 24):
        n = CM.co_mau_giai_thua(5, 5, sd, 0.0, 0.05, 0.80)["n"]
        assert n % 4 == 0 and CM.luc_giai_thua(n, 5, sd) >= 0.80 > CM.luc_giai_thua(n - 4, 5, sd), (sd, n)
    assert CM._KHOA_HIEU_UNG[GT] == "delta_a" and CM._KHOA_SO_KHAI[GT] == "n"


# ═══════════════════════════════════ bộ máy
#: Tham chiếu tính 17/12/2026 bằng R 4.6.2 trên `_mau_tham_chieu()`: `lm(ha ~ a + b + nen + tuoi + gioi)` (mô hình
#: chính), `lm(ha ~ a + b + ab + …)` và `vcov()` cho tổ hợp β_A + β_AB, β_B + β_AB, mô hình nhiều nhánh
#: `lm(ha ~ ca + cb + ab + …)`, mô hình thô `lm(ha ~ a + b)`. Cài đặt độc lập với bộ máy Python ((XᵀX)⁻¹ của numpy).
THAM_CHIEU_R = {
    "b_a_uoc": -3.960953315227, "b_a_se": 2.420672193032, "b_b_uoc": -8.284001911741, "b_b_se": 2.426621758580,
    "b_nen_uoc": 0.410242465796, "b_nen_se": 0.123616119270, "sigma": 18.707362649088, "p_a": 0.103120419856,
    "ci_a_lo": -8.730049453926, "ci_a_hi": 0.808142823472, "tt_uoc": 11.529692622264, "tt_se": 4.823715743098,
    "tt_p": 0.017634385578, "a_co_b_uoc": 1.818162403936, "a_co_b_se": 3.404387371936,
    "b_co_a_uoc": -2.509080859726, "b_co_a_se": 3.407292192333, "nn_ca_hai_uoc": -12.220611078054,
    "nn_ca_hai_se": 3.392805700299, "tho_a_uoc": -4.4375, "tho_a_se": 2.478985866069, "tb_11": 137.265,
    "tb_00": 150.403333333333}


def test_bo_may_khop_tham_chieu_r_lm():
    kq = M.phan_tich(_mau_tham_chieu(), "ha", "a", "b", HB)
    r = THAM_CHIEU_R
    a, b = kq["hieu_ung_a"], kq["hieu_ung_b"]
    assert (a["uoc"], a["se"], b["uoc"], b["se"]) == pytest.approx(
        (r["b_a_uoc"], r["b_a_se"], r["b_b_uoc"], r["b_b_se"]), abs=1e-9)
    assert a["p"] == pytest.approx(r["p_a"], abs=1e-9) and a["ci_95"] == pytest.approx([r["ci_a_lo"], r["ci_a_hi"]],
                                                                                     abs=1e-9)
    assert kq["he_so"]["nen"]["uoc"] == pytest.approx(r["b_nen_uoc"], abs=1e-9)
    assert kq["sigma"] == pytest.approx(r["sigma"], abs=1e-9) and kq["df"] == 240 - 6
    tt = kq["tuong_tac"]
    assert (tt["uoc"]["uoc"], tt["uoc"]["se"], tt["uoc"]["p"]) == pytest.approx(
        (r["tt_uoc"], r["tt_se"], r["tt_p"]), abs=1e-8)
    # hiệu ứng trong tầng = tổ hợp tuyến tính β_A + β_AB, phương sai wᵀ·Var(β)·w (CONSORT giai thừa 2023 hộp 2)
    assert (tt["tang"]["a_khi_co_b"]["uoc"], tt["tang"]["a_khi_co_b"]["se"]) == pytest.approx(
        (r["a_co_b_uoc"], r["a_co_b_se"]), abs=1e-8)
    assert (tt["tang"]["b_khi_co_a"]["uoc"], tt["tang"]["b_khi_co_a"]["se"]) == pytest.approx(
        (r["b_co_a_uoc"], r["b_co_a_se"]), abs=1e-8)
    assert tt["tang"]["a_khi_khong_b"] == tt["he_so"]["yeu_to_a"]
    assert (kq["nhieu_nhanh"]["ca_hai"]["uoc"], kq["nhieu_nhanh"]["ca_hai"]["se"]) == pytest.approx(
        (r["nn_ca_hai_uoc"], r["nn_ca_hai_se"]), abs=1e-8)
    # ước lượng thô (CONSORT 2025 mục 12b) khi có hiệp biến; mẫu cân bằng ⇒ thô của A = hiệu hai trung bình biên
    assert (kq["tho"]["he_so"]["yeu_to_a"]["uoc"], kq["tho"]["he_so"]["yeu_to_a"]["se"]) == pytest.approx(
        (r["tho_a_uoc"], r["tho_a_se"]), abs=1e-9)
    sa = kq["so_sanh_chinh"]["a"]
    assert sa["co"]["trung_binh"] - sa["khong"]["trung_binh"] == pytest.approx(r["tho_a_uoc"], abs=1e-9)
    assert kq["dem_nhom"] == {"00": 60, "10": 60, "01": 60, "11": 60}
    assert (kq["nhom"]["11"]["trung_binh"], kq["nhom"]["00"]["trung_binh"]) == pytest.approx((r["tb_11"], r["tb_00"]))
    # KTC tương tác KHÔNG chứa 0 ⇒ cảnh báo đọc kèm hiệu ứng trong tầng, KHÔNG đổi phân tích chính (mục 12a)
    assert any("tương tác A × B" in x and "KHÔNG đổi phân tích chính" in x for x in kq["canh_bao"])
    # câu phương pháp đi thẳng vào bản thảo G7 — không viết «α = …» (G7-AUTO-06)
    # tên cột nằm trong nháy ngược để bản thảo đổi ra nhãn (25/12/2026)
    assert "α" not in kq["phuong_phap"] and "yếu tố kia và `nen`, `tuoi`, `gioi`;" in kq["phuong_phap"]
    # không hiệp biến ⇒ không có ước lượng thô riêng; khoá đối chiếu thô cũng vắng
    assert M.phan_tich(_mau_tham_chieu(), "ha", "a", "b")["tho"] is None
    assert not any(k.startswith("tho_") for k in M.ten_khoa_doi_chieu({}))
    assert set(M.ten_khoa_doi_chieu({"covariates": HB})) == set(M.so_doi_chieu(kq))
    # SPSS chỉ kiểm hệ số hai mô hình hồi quy (chính + tương tác)
    sp = set(M.khoa_spss(M.so_doi_chieu(kq)))
    assert {"b_yeu_to_a_uoc", "tt_b_tuong_tac_se"} <= sp
    assert not (sp & {"sigma", "nn_b_chi_a_uoc", "tho_b_yeu_to_a_uoc", "tb_00", "n"})


@pytest.mark.skipif(shutil.which("Rscript") is None, reason="cần Rscript")
def test_kiem_cheo_r_khop_so_doi_chieu(tmp_path):
    """Kịch bản R kiểm chéo của G6 (`phan_tich_thiet_ke_dac_thu.kich_ban_r`, loại giai_thua) chạy THẬT: mọi khoá đối
    chiếu khớp bộ máy Python."""
    import phan_tich_thiet_ke_dac_thu as PTD  # noqa: PLC0415

    mau = _mau_tham_chieu()
    _ghi_csv(tmp_path / "d.csv", mau)
    ts = {"outcome": "ha", "yeu_to_a": "a", "yeu_to_b": "b", "covariates": HB}
    (tmp_path / "r.R").write_text(PTD.kich_ban_r("giai_thua", ts, tmp_path / "d.csv", tmp_path / "r.txt"),
                                  encoding="utf-8", newline="\n")
    subprocess.run(["Rscript", str(tmp_path / "r.R")], capture_output=True, text=True, check=True)
    r = dict(x.split("=", 1) for x in (tmp_path / "r.txt").read_text(encoding="utf-8").split())
    py = M.so_doi_chieu(M.phan_tich(mau, "ha", "a", "b", HB))
    assert set(M.ten_khoa_doi_chieu(ts)) <= set(r)
    for k in M.ten_khoa_doi_chieu(ts):
        assert float(r[k]) == pytest.approx(py[k], rel=1e-6, abs=1e-8), k


@pytest.mark.skipif(shutil.which("Rscript") is None, reason="cần Rscript")
def test_ham_r_g6_khop_python(tmp_path):
    """Hàm R G6 chép vào 00_setup.R (`giai_thua_lm`) cho hiệu số từng yếu tố, KTC, tương tác, ước lượng thô như bộ
    máy."""
    mau = _mau_tham_chieu()
    _ghi_csv(tmp_path / "d.csv", mau)
    ma_r = G6.HAM_R_GIAI_THUA + (
        f'df <- read.csv("{(tmp_path / "d.csv").as_posix()}")\n'
        'k <- giai_thua_lm(df, "ha", "a", "b", c("nen", "tuoi", "gioi"))\n'
        'cat(k$n, sprintf("%.10f", c(k$hieu_a, k$ci_a, k$hieu_b, k$tuong_tac, k$ci_tuong_tac, k$tho)), "\\n")\n')
    (tmp_path / "r.R").write_text(ma_r, encoding="utf-8", newline="\n")
    ra = subprocess.run(["Rscript", str(tmp_path / "r.R")], capture_output=True, text=True, check=True).stdout.split()
    py = M.phan_tich(mau, "ha", "a", "b", HB)
    assert int(ra[0]) == py["n"]
    tt = py["tuong_tac"]["uoc"]
    mong = [py["hieu_ung_a"]["uoc"], *py["hieu_ung_a"]["ci_95"], py["hieu_ung_b"]["uoc"], tt["uoc"], *tt["ci_95"],
            py["tho"]["he_so"]["yeu_to_a"]["uoc"], py["tho"]["he_so"]["yeu_to_b"]["uoc"]]
    assert [float(x) for x in ra[1:]] == pytest.approx(mong, rel=1e-7)


def test_bo_may_tu_choi_du_lieu_sai():
    mau = _mau_tham_chieu()
    for sai, khop in (({"a": 2}, r"phải là 0 \(chứng của yếu tố\) hoặc 1"), ({"b": "x"}, "không phải số"),
                      ({"ha": "abc"}, "không phải số"), ({"nen": float("inf")}, "không hữu hạn")):
        with pytest.raises(M.TuChoi, match=khop):
            M.phan_tich([*mau[:-1], {**mau[-1], **sai}], "ha", "a", "b", HB)
    with pytest.raises(M.TuChoi, match="vai trùng"):
        M.phan_tich(mau, "ha", "a", "b", ["a"])
    with pytest.raises(M.TuChoi, match="khoá dành riêng"):
        M.phan_tich([{**r, "tuong_tac": r["gioi"]} for r in mau], "ha", "a", "b", ["tuong_tac"])
    # thiếu nhóm A + B ⇒ không phải giai thừa ĐẦY ĐỦ
    with pytest.raises(M.TuChoi, match="giai thừa ĐẦY ĐỦ"):
        M.phan_tich([r for r in mau if not (r["a"] and r["b"])], "ha", "a", "b")
    with pytest.raises(M.TuChoi, match="suy biến"):
        M.phan_tich([{**r, "nen2": 2 * r["nen"]} for r in mau], "ha", "a", "b", ["nen", "nen2"])
    with pytest.raises(M.TuChoi, match="n − p ≥ 2"):
        M.phan_tich([mau[0], mau[1], mau[2], mau[3], mau[4], mau[5], mau[6], mau[7]], "ha", "a", "b", HB)


# ═══════════════════════════════════ G6
def _v(**ghi_de) -> dict:
    v = {"outcome": "ha_tt_t6", "exposure": "tin_nhan", "covariates": ["ha_tt_nen", "tuoi", "gioi", "tu_do_ha"],
         "vai_tro_ma_tran": {"ket_cuc": "ha_tt_t6", "phoi_nhiem": ["tin_nhan", "tu_do_ha"]},
         "all_vars": ["ha_tt_t6", "tin_nhan", "tu_do_ha", "ha_tt_nen", "tuoi", "gioi"], "giai_thua": True}
    v.update(ghi_de)
    return v


def test_cong_g6_nhan_ho_giai_thua_tren_dong_thi_hanh():
    v = _v(gt_yeu_to_b="tu_do_ha", covariates=["ha_tt_nen", "tuoi", "gioi"])
    s03 = G6.bat_dong_thi_hanh(G6._r03_giai_thua_with_vars(v))
    assert Q._ho_mo_hinh_script("\n".join(Q._dong_thi_hanh(s03))) == ["giai_thua"]
    assert G6.ham_r_setup(v) is G6.HAM_R_GIAI_THUA
    assert Q._HO_DAC_THU["giai_thua"] == {"giai_thua"}
    # lm() theo MỘT biến nhóm (bỏ yếu tố B) KHÔNG được nhận là họ «giai_thua»
    assert "giai_thua" not in Q._ho_mo_hinh_script("m <- lm(y ~ nhom + nen, data = df)")


def test_g6_ap_giai_thua_yeu_to_b_khong_phai_hiep_bien_va_chot_o_g1():
    meta = _meta(KB_GT)
    v = _v()
    assert G6.ap_giai_thua(v, meta) is None
    # yếu tố B là phơi nhiễm thứ hai của ma trận — rút khỏi danh sách hiệp biến
    assert v["gt_yeu_to_b"] == "tu_do_ha" and v["covariates"] == ["ha_tt_nen", "tuoi", "gioi"]
    thieu_b = _v(vai_tro_ma_tran={"ket_cuc": "ha_tt_t6", "phoi_nhiem": ["tin_nhan"]})
    assert "yếu tố B (phơi nhiễm thứ hai)" in G6.ap_giai_thua(thieu_b, meta)
    assert "KHÔNG có trong từ điển G5" in G6.ap_giai_thua(_v(all_vars=["ha_tt_t6", "tin_nhan"]), meta)
    # G1 chưa chốt thiết kế giai thừa ⇒ G6 không tự đổi RCT hai nhánh thành giai thừa
    for m in ({"gate_params": {"G1": {}}}, {"gate_params": {"G1": {BT.KHOA_G1: {"ma": "single_arm"}}}}):
        assert "ĐỊNH TRƯỚC ở G1" in (G6.ap_giai_thua(_v(), m) or "")


def _kiem_gd(dt: dict) -> dict:
    return {x["kiem"]: x for x in GD._giai_thua(dt)}


def test_gia_dinh_phan_du_phuong_sai_tuong_tac_va_co_nhom():
    k = _kiem_gd(M.phan_tich(_mau_tham_chieu(), "ha", "a", "b", HB))
    assert k["phan_du_chuan"]["ket_qua"] in ("dat", "vi_pham") and k["dong_nhat_phuong_sai"]["ket_qua"] == "dat"
    # tương tác có KTC không chứa 0 ⇒ thông tin, GIỮ phân tích giai thừa định trước
    assert k["khong_tuong_tac"]["ket_qua"] == "thong_tin" and "không chứa 0" in str(k["khong_tuong_tac"])
    assert k["o_nhom"]["ket_qua"] == "dat" and "11 = 60" in k["o_nhom"]["gia_tri"]
    assert k["nguoi_moi_tham_so"]["ket_qua"] == "thong_tin"
    # phương sai bốn nhóm khác nhau rõ ⇒ vi phạm (Brown–Forsythe)
    rd = random.Random(7)
    lech = [{"y": rd.gauss(0, 1 + 9 * (i % 4 == 3)), "a": (i % 4) // 2, "b": i % 2} for i in range(400)]
    assert _kiem_gd(M.phan_tich(lech, "y", "a", "b"))["dong_nhat_phuong_sai"]["ket_qua"] == "vi_pham"
    assert {x["ket_qua"] for x in GD._giai_thua({})} == {"chua_do"}


# ═══════════════════════════════════ hợp đồng SAP
def test_sap4_bien_the_chi_ra_ho_giai_thua_doc_quyen():
    sap4 = BT.BIEN_THE[GT]["phuong_phap_sap4"]
    # «hồi quy tuyến tính», «ANCOVA», «hiệu số trung bình» thuộc CÙNG bộ máy — họ linear không được lọt vào
    assert HD.ho_mo_hinh(sap4) == {"giai_thua"}
    assert HD.phuong_phap_ngoai_pham_vi(sap4) == []
    # bộ máy chạy giai thừa ĐẦY ĐỦ 2 × 2, kết cục liên tục, ngẫu nhiên hoá theo người — ngoài phạm vi thì khai rõ
    for cau, ma in (("Thử nghiệm giai thừa bộ phận (fractional factorial), phân tích giai thừa", "giai_thua_bo_phan"),
                    ("Thử nghiệm ngẫu nhiên giai thừa 2 × 2 × 2, phân tích giai thừa", "giai_thua_nhieu_yeu_to"),
                    ("Phân tích giai thừa, ngẫu nhiên hoá theo cụm", "giai_thua_cum"),
                    ("Phân tích giai thừa với hồi quy Cox cho thời gian đến biến cố", "giai_thua_ket_cuc_khac")):
        assert ma in [x["ma"] for x in HD.phuong_phap_ngoai_pham_vi(cau)], cau
    # «giai thừa» trần (n giai thừa của công thức tổ hợp) KHÔNG phải thiết kế giai thừa
    assert HD.ho_mo_hinh("Tính n giai thừa trong công thức tổ hợp; hồi quy tuyến tính") == {"linear"}
    assert not HD._co_giai_thua("[thiết kế giai thừa — mô tả]")


# ═══════════════════════════════════ G7
def test_g7_khoi_ket_qua_bon_nhom_hai_so_sanh_tuong_tac_va_bo_sung():
    import run_g7_auto as G7  # noqa: PLC0415

    kq = M.phan_tich(_mau_tham_chieu(), "ha", "a", "b", HB)
    ra = "\n".join(G7._khoi_giai_thua_g6(kq, "sap.R", " — chính"))
    assert "240 người được phân tích, yếu tố A = `a`, yếu tố B = `b`, 6 tham số hồi quy" in ra
    # CONSORT giai thừa 2023: kết quả từng nhóm điều trị (mục 18b), mỗi so sánh chính kèm KTC 95% (mục 17a)
    assert "| A + B | 60 |" in ra and "| Chứng kép (không A, không B) | 60 |" in ra
    assert "hiệu ứng chính của yếu tố A" in ra and "hiệu ứng chính của yếu tố B" in ra
    assert "hiệu chỉnh yếu tố kia và `nen`, `tuoi`, `gioi`" in ra
    assert "Tương tác A × B" in ra and "không phải bằng chứng KHÔNG có tương tác" in ra
    assert "yếu tố A khi có B" in ra and "nhiều nhánh, A + B so với chứng kép" in ra and "Ước lượng thô" in ra
    assert "Cảnh báo của G6" in ra and "α" not in ra
    ra0 = "\n".join(G7._khoi_giai_thua_g6(M.phan_tich(_mau_tham_chieu(), "ha", "a", "b"), "s.R", ""))
    assert "Ước lượng thô" not in ra0 and "hiệu chỉnh yếu tố kia " in ra0


def test_g7_khoi_consort_giai_thua_va_gioi_han_dien_giai():
    import run_g7_auto as G7  # noqa: PLC0415

    kh = G7._khoi_giai_thua_g7(_meta(KB_GT))
    pp, bl = "\n".join(kh["phuong_phap_3"]), "\n".join(kh["ban_luan_han_che"])
    # 29/12/2026: lý do chọn thiết kế giai thừa là mục 2a của CONSORT giai thừa 2023 (mục 3a là mô tả loại thiết kế)
    for muc in ("mục 2a", "mục 7a", "mục 12a"):
        assert muc in pp, muc
    # chép NGUYÊN VĂN mục G1 đã khoá — không tự viết lại thiết kế
    assert KB_GT["pi"]["G1"]["bien_the_thiet_ke"]["gia_dinh_tuong_tac"][:80] in pp
    assert "hiệu ứng TRUNG BÌNH" in bl and "không đủ lực" in bl
    khac = G7._khoi_giai_thua_g7({"gate_params": {"G1": {"design": "rct", BT.KHOA_G1: {"ma": "crossover"}}}})
    assert khac == {"phuong_phap_3": [], "ban_luan_han_che": []}


# ═══════════════════════════════════ giả lập trọn vòng, kịch bản & sổ phạm vi
def test_bo_sinh_giai_thua_tim_lai_hieu_ung():
    """Bộ sinh của giả lập trọn vòng (`gia_lap_tron_vong._sinh_giai_thua` qua khai `bien_the.giai_thua`) dựng thử
    nghiệm 2 × 2 cân bằng; ước lượng lại trên 20 000 người phải tìm lại hệ số đã khai: hiệu ứng chính «at the
    margins» = βA + βAB/2 (B cân bằng), tương tác = βAB."""
    import gia_lap_tron_vong as GL  # noqa: PLC0415

    gt = dict(KB_GT["bien_the"]["giai_thua"])
    rows = [{} for _ in range(20000)]
    GL._sinh_giai_thua(rows, gt, random.Random(2026))
    assert {(r["tin_nhan"], r["tu_do_ha"]) for r in rows} == {(0, 0), (0, 1), (1, 0), (1, 1)}
    assert sum(r["tin_nhan"] and r["tu_do_ha"] for r in rows) == 5000
    assert all(140 <= r["ha_tt_nen"] <= 179 and 80 <= r["ha_tt_t6"] <= 220 for r in rows)
    kq = M.phan_tich(rows, "ha_tt_t6", "tin_nhan", "tu_do_ha", ["ha_tt_nen"])
    assert kq["hieu_ung_a"]["uoc"] == pytest.approx(gt["hieu_a"] + gt["tuong_tac"] / 2, abs=0.9)
    assert kq["hieu_ung_b"]["uoc"] == pytest.approx(gt["hieu_b"] + gt["tuong_tac"] / 2, abs=0.9)
    assert kq["tuong_tac"]["uoc"]["uoc"] == pytest.approx(gt["tuong_tac"], abs=1.8)
    assert kq["he_so"]["ha_tt_nen"]["uoc"] == pytest.approx(gt["rho"], abs=0.08)


def _tron_vong(tmp_path: Path):
    import gia_lap_tron_vong as GL  # noqa: PLC0415

    tv = object.__new__(GL.TronVong)
    tv.out = tmp_path
    return tv


def test_chia_bon_nhanh_so_do_luong_theo_du_lieu_khoa(tmp_path):
    """Sơ đồ luồng CONSORT giai thừa: n phân tích của TỪNG nhóm điều trị là số người đủ dữ liệu có tổ hợp (A, B) —
    không chia đều; tổng lệch n phân tích chính ⇒ chia lại theo phần dư lớn nhất (tổng luôn đúng)."""
    import ve_bieu_do as VB  # noqa: PLC0415

    (tmp_path / "05_clean_locked").mkdir()
    hang = ([{"y": 1, "a": 1, "b": 1, "x": 1}] * 30 + [{"y": 1, "a": 1, "b": 0, "x": 1}] * 25
            + [{"y": 1, "a": 0, "b": 1, "x": 1}] * 20 + [{"y": 1, "a": 0, "b": 0, "x": 1}] * 15
            + [{"y": "", "a": 1, "b": 1, "x": 1}] * 7 + [{"y": 1, "a": 0, "b": 0, "x": ""}] * 3)
    _ghi_csv(tmp_path / "05_clean_locked" / "khoa.csv", hang)
    ts = {"loai_dac_thu": "giai_thua", "outcome": "y", "yeu_to_a": "a", "yeu_to_b": "b", "covariates": ["x"]}
    nhanh = [t for t, _ in VB.NHANH_GIAI_THUA]
    tv = _tron_vong(tmp_path)
    assert tv._chia_nhanh_giai_thua(nhanh, 90, ts) == {"A + B": 30, "Chỉ A": 25, "Chỉ B": 20, "Chứng kép": 15}
    lai = tv._chia_nhanh_giai_thua(nhanh, 45, ts)
    assert sum(lai.values()) == 45 and lai["A + B"] == 15 and lai["Chứng kép"] in (7, 8)
    assert sum(tv._chia_nhanh_giai_thua(["Nhánh 1", "Nhánh 2"], 9, ts).values()) == 9


def test_uoc_luong_g6_5_doc_o_giai_thua(tmp_path):
    kq = M.phan_tich(_mau_tham_chieu(), "ha", "a", "b", HB)
    tom = {"loai_dac_thu": "giai_thua", "dac_thu": json.loads(json.dumps(kq))}
    (tmp_path / "G6_analysis_summary.json").write_text(json.dumps(tom), encoding="utf-8", newline="\n")
    tv = _tron_vong(tmp_path)
    a = tv._uoc_luong("gt_a", "G6")
    assert a["uoc"] == pytest.approx(kq["hieu_ung_a"]["uoc"]) and a["ci"] == pytest.approx(kq["hieu_ung_a"]["ci_95"])
    assert a["nguon"] == "G6_analysis_summary.json" and a["so_le"] == 2
    assert tv._uoc_luong("gt_tt", "G6")["uoc"] == pytest.approx(kq["tuong_tac"]["uoc"]["uoc"])
    assert tv._uoc_luong("gt_b_tho", "G6")["uoc"] == pytest.approx(kq["tho"]["he_so"]["yeu_to_b"]["uoc"])
    # tóm tắt của lượt KHÁC (không phải giai thừa) ⇒ không đọc nhầm ô
    (tmp_path / "G6_DN_tho_analysis_summary.json").write_text(json.dumps({"dac_thu": tom["dac_thu"]}),
                                                               encoding="utf-8", newline="\n")
    assert tv._uoc_luong("gt_a", "G6_DN_tho") is None


def test_kich_ban_ke_thua_rct_khong_doi_goc():
    goc = _goc()
    assert KB_GT["nen_g0_tu"] == "rct_nhi_phan" and KB_GT["id_test"] == "rct_giai_thua"
    assert "giai thừa 2 × 2" in KB_GT["tieu_de"]
    assert KB_GT["thiet_ke"] == KB_GT["pi"]["G1"]["design"] == "rct"
    assert KB_GT["pi"]["G1"][BT.KHOA_G1]["ma"] == GT
    assert goc["thiet_ke"] == goc["pi"]["G1"]["design"] == "rct" and BT.KHOA_G1 not in goc["pi"]["G1"]
    assert goc["pi"]["G3"].get("confirmed_n") != 676
    assert {b[0] for b in goc["bien_so"]["bo_bien"]}.isdisjoint({"tin_nhan", "tu_do_ha", "ha_tt_nen"})
    hs = KB_GT["ho_so_tron_vong"]
    chinh = next(x for x in hs["g6"] if x["id"] == "MT1_chinh")
    assert chinh["tham_so"]["loai_dac_thu"] == "giai_thua"
    assert chinh["tham_so"]["covariates"] == ["ha_tt_nen", "tuoi", "gioi"]
    # mỗi mục tiêu G1 có dòng của nó trong ma trận (G3-AUTO-19 / MT-03); hai yếu tố là HAI dòng phơi nhiễm
    mt = KB_GT["bien_so"]["ma_tran"]
    assert {d[0] for d in mt} == {"1", "2"} and len(KB_GT["pi"]["G1"]["objectives"]) == 2
    assert [d[3] for d in mt if d[2] == "phoi_nhiem"] == ["tin_nhan", "tu_do_ha"]
    assert sum(d[2] == "ket_cuc_chinh" for d in mt) == 1
    assert hs["G2"]["recruitment_mode"] == "PROSPECTIVE_NEW_PARTICIPANTS"
    import so_rui_ro as RR  # noqa: PLC0415

    assert RR.khau_g1_con_thieu(KB_GT["pi"]["G1"]["risk_register"]) == []


def test_so_do_luong_bon_nhanh_va_nhieu_tuong_tac_g10():
    import ve_bieu_do as VB  # noqa: PLC0415

    hop = VB.MAU_SO_DO_LUONG_BIEN_THE["giai_thua"]
    buoc = [b[0] for b in hop]
    assert buoc.count("Đưa vào phân tích") == 4 and buoc.count("Phân bổ ngẫu nhiên") == 1
    assert [t for t, _ in VB.NHANH_GIAI_THUA] == ["A + B", "Chỉ A", "Chỉ B", "Chứng kép"]
    assert all(f"Được phân bổ nhóm {t}" in buoc for t, _ in VB.NHANH_GIAI_THUA)
    meta = {"gate_params": {"G1": {"design": "rct", BT.KHOA_G1: {"ma": GT}}}}
    assert "tương tác giữa hai can thiệp" in BT.nhieu_g10(meta)
    assert BT.tuong_tac_sap7(meta).startswith("Tương tác A × B định trước")


def test_so_pham_vi_do_giai_thua_tron_vong():
    x = {r["ma"]: r for r in PV.do(BASE)["loai"]}[GT]
    assert x["trang_thai"] == PV.TRON_VONG, x["ly_do"]
    assert x["kich_ban_dat"] == ["rct_giai_thua"]


def test_chuan_consort_giai_thua_trong_so_va_bang_thi_hanh():
    """Q8 của lớp quy chuẩn: PMID viện dẫn phải thuộc chuẩn trong sổ; chuẩn gắn G1/G7 phải có ở bảng chuẩn thi hành."""
    import g1_quality_gate as G1Q  # noqa: PLC0415
    import g7_quality_gate as G7Q  # noqa: PLC0415

    so = json.loads((BASE / "config" / "lop_quy_chuan.json").read_text(encoding="utf-8"))
    vb = json.dumps(so, ensure_ascii=False)
    assert "CONSORT-FACTORIAL-2023" in vb and "38051324" in vb
    for bang in (G1Q._CHUAN_THI_HANH_DE_CUONG, G7Q._CHUAN_THI_HANH_BAN_THAO):
        dong = [c for c in bang if c[0] == "CONSORT factorial 2023"]
        assert len(dong) == 1 and dong[0][1:3] == ("38051324", "10.1001/jama.2023.19793")
    assert math.isclose(KB_GT["pi"]["G3"]["effect_size"], 5)


def _ngu_giai_thua():
    import khung_bieu_bang as KBB  # noqa: PLC0415

    bien = {"ha_tt_t6": KBB.Bien("ha_tt_t6", "Huyết áp tâm thu tháng 6", "lien_tuc", [], "mmHg"),
            "tin_nhan": KBB.Bien("tin_nhan", "Tin nhắn nhắc uống thuốc", "nhi_phan", [("1", "Có"), ("0", "Không")]),
            "tu_do_ha": KBB.Bien("tu_do_ha", "Tự đo huyết áp tại nhà", "nhi_phan", [("1", "Có"), ("0", "Không")]),
            "ha_tu_the": KBB.Bien("ha_tu_the", "Hạ huyết áp tư thế", "nhi_phan", [("1", "Có"), ("0", "Không")])}
    ma_tran = [{"muc_tieu": "1", "khai_niem": "huyết áp tâm thu tháng 6", "vai_tro": "ket_cuc_chinh",
                "bien": "ha_tt_t6", "kieu": "lien_tuc"},
               {"muc_tieu": "1", "khai_niem": "tin nhắn nhắc uống thuốc (yếu tố A)", "vai_tro": "phoi_nhiem",
                "bien": "tin_nhan", "kieu": "nhi_phan"},
               {"muc_tieu": "2", "khai_niem": "tự đo huyết áp tại nhà (yếu tố B)", "vai_tro": "phoi_nhiem",
                "bien": "tu_do_ha", "kieu": "nhi_phan"},
               {"muc_tieu": "1", "khai_niem": "hạ huyết áp tư thế", "vai_tro": "ton_hai", "bien": "ha_tu_the",
                "kieu": "nhi_phan"}]
    pt = [{"id": "MT1_chinh", "vai": "chinh", "mo_ta": "Phân tích chính",
           "tham_so": {"loai_dac_thu": "giai_thua", "outcome": "ha_tt_t6", "yeu_to_a": "tin_nhan",
                       "yeu_to_b": "tu_do_ha"}}]
    return KBB, KBB.NguCanh("rct", ["Hiệu quả của tin nhắn", "Hiệu quả của tự đo"], bien, ma_tran, pt, 676,
                            bien_the=GT)


def test_khung_tac_hai_bon_nhom_dat_k17_muc_19_va_18b():
    """Soát giả lập trọn vòng 17/12/2026: bảng an toàn khuôn song song chỉ có hai cột theo MỘT biến nhóm (yếu tố A) ⇒
    đề cương bỏ mất tác hại của yếu tố B, K17 CONSORT giai thừa mục 19 «tác hại theo so sánh chính» thiếu. Bảng giai
    thừa có cột cho bốn nhóm điều trị và chú thích nói cách đọc từng so sánh chính."""
    import tieu_chi_chuan_de_cuong as TCC  # noqa: PLC0415

    KBB, ngu = _ngu_giai_thua()
    # 30/12/2026: hàng «ngừng can thiệp» chỉ in khi phiếu có trường ghi lý do ngừng
    ngu.bien["ngung"] = KBB.Bien("ngung", "Ngừng can thiệp do biến cố bất lợi", "nhi_phan")
    at = KBB._khung_an_toan(ngu)
    assert len(at) == 1 and at[0].ten == "Biến cố bất lợi theo bốn nhóm điều trị"
    assert at[0].cot == ["Biến cố", "Chứng kép: n (%)", "Chỉ A: n (%)", "Chỉ B: n (%)", "A + B: n (%)"]
    assert [d[0] for d in at[0].dong][-2:] == ["Biến cố bất lợi nghiêm trọng", "Ngừng can thiệp do biến cố bất lợi"]
    assert any("tư thế" in d[0] for d in at[0].dong) and all(len(d) == 5 for d in at[0].dong)
    chu = " ".join(at[0].ghi_chu)
    assert "yếu tố A (tin nhắn nhắc uống thuốc)" in chu and "yếu tố B (tự đo huyết áp tại nhà)" in chu
    assert "(yếu tố A)" not in chu  # 27/12/2026: vai của ma trận từng in lặp trong ngoặc
    for ma in ("19", "18b"):
        for yt in TCC._CONSORT_GIAI_THUA[ma][3]:
            assert re.search(yt.mau, chu, re.IGNORECASE), (ma, yt.ten)
    # biến thể khác vẫn dùng khuôn song song hai cột
    ngu.bien_the = ""
    assert len(KBB._khung_an_toan(ngu)[0].cot) == 3


def test_so_do_luong_g6_co_mau_thiet_ke_giai_thua():
    """Soát giả lập trọn vòng 17/12/2026: `hinh_g6._so_do_luong` dò thiết kế hình trong MAU_SO_DO_LUONG — thiếu khoá
    «giai_thua» ⇒ G6 không tạo mẫu, thiếu hình bắt buộc «so_do_luong» (CONSORT 2025 22a/22b/24a ở bản thảo)."""
    import ve_bieu_do as VB  # noqa: PLC0415

    assert VB.MAU_SO_DO_LUONG["giai_thua"] is VB.MAU_SO_DO_LUONG_BIEN_THE["giai_thua"]
    assert BT.BIEN_THE[GT]["thiet_ke_hinh"] in VB.MAU_SO_DO_LUONG


def test_k18_ban_thao_giai_thua_tom_tat_va_phan_tich_giua_ky():
    """K18 CONSORT giai thừa 2023: mục 1b đọc câu tóm tắt của kịch bản (đã điền số); mục 7b chỉ áp khi bản thảo nói CÓ
    phân tích giữa kỳ — nhãn–giá trị «có phân tích giữa kỳ: không» của G7 không bật mục."""
    import tieu_chi_ban_thao as TCB  # noqa: PLC0415

    khi = TCB._GHI_DE[("CONSORT factorial 2023", "7b")]["khi"]
    assert not re.search(khi, "Có phân tích giữa kỳ: không", re.IGNORECASE)
    assert not re.search(khi, "- có phân tích giữa kỳ : chưa", re.IGNORECASE)
    assert re.search(khi, "Thử nghiệm có phân tích giữa kỳ khi 50% người tham gia hoàn tất", re.IGNORECASE)
    tl = dict(KB_GT["ho_so_tron_vong"]["tra_loi_G7"])[r"khong dien truoc khi phan tich"]
    so = {"n": 676, "gt_a": "-4,1", "gt_a_duoi": "-6,9", "gt_a_tren": "-1,3", "gt_b": "-6,2", "gt_b_duoi": "-9,0",
          "gt_b_tren": "-3,4", "gt_tt": "1,8", "gt_tt_duoi": "-3,8", "gt_tt_tren": "7,4"}
    cau = "Thử nghiệm ngẫu nhiên giai thừa 2 × 2. " + tl.format(**so)
    for yt in TCB._GHI_DE[("CONSORT factorial 2023", "1b")]["yeu_to"]:
        assert re.search(yt.mau, cau, re.IGNORECASE), yt.ten


def _buoc(ten: str, n: int, loai: str = "chinh", ly=()) -> dict:
    return {"buoc": ten, "n": n, "loai": loai, "ly_do": [{"ly_do": a, "n": b} for a, b in ly]}


def test_g7_so_nguoi_theo_tung_so_sanh_chinh_13a_13b_16():
    """Soát giả lập trọn vòng 17/12/2026: §1 Tuyển chọn chỉ kể theo TỪNG nhóm điều trị (18b) ⇒ bản thảo thiếu CONSORT
    giai thừa 13a, 13b, 16 (theo TỪNG so sánh chính). Khối cộng đúng hai nhóm của sổ sàng lọc cho mỗi nhánh của mỗi so
    sánh chính; sổ không phải bốn nhóm giai thừa ⇒ rỗng."""
    import run_g7_auto as G7  # noqa: PLC0415
    import tieu_chi_ban_thao as TCB  # noqa: PLC0415

    so = {"A + B": (183, 5, 178, 9, 169), "Chỉ A": (185, 6, 179, 10, 169), "Chỉ B": (184, 5, 179, 10, 169),
          "Chứng kép": (184, 0, 184, 15, 169)}
    nhanh = {"": [_buoc("Phân bổ ngẫu nhiên", 736)]}
    for t, (pb, kn, nh, mt, pt) in so.items():
        nhanh[t] = [_buoc(f"Được phân bổ nhóm {t}", pb),
                    _buoc("Không nhận can thiệp theo phân bổ", kn, "loai", [("Từ chối can thiệp", kn)]),
                    _buoc("Nhận can thiệp theo phân bổ", nh),
                    _buoc("Mất theo dõi / ngừng can thiệp", mt, "loai", [("Mất liên lạc", mt - 1), ("Rút đồng ý", 1)]),
                    _buoc("Đưa vào phân tích", pt)]
    ra = G7.khoi_so_sanh_chinh_giai_thua_g7({"nhanh": nhanh})
    van = "\n".join(ra)
    # nhánh được phân A = A + B (183) + chỉ A (185); nhánh chứng của A = chỉ B (184) + chứng kép (184)
    assert "nhánh được phân yếu tố A (nhóm A + B và nhóm chỉ A): 368 người được phân bổ, 357 người nhận" in van
    assert "nhánh chứng của yếu tố A (nhóm chỉ B và nhóm chứng kép): 368 người được phân bổ, 363 người" in van
    assert "nhánh được phân yếu tố B (nhóm A + B và nhóm chỉ B): 367 người được phân bổ" in van
    assert "338 người được phân tích" in van and "phân tích theo nhóm đã phân bổ ban đầu" in van
    # mất/loại cộng theo lý do; 0 người ⇒ «không có người nào» (người đọc thấy bước đã xét)
    assert "nhánh chứng của yếu tố A: 5 người không nhận can thiệp theo phân bổ, 25 người mất theo dõi" in van
    assert "(mất liên lạc 23 và rút đồng ý 2)" in van
    assert "nhánh chứng của yếu tố B: 6 người không nhận" in van
    for ma in ("13a", "13b", "16"):
        for yt in TCB._GHI_DE[("CONSORT factorial 2023", ma)]["yeu_to"]:
            assert re.search(yt.mau, van, re.IGNORECASE | re.MULTILINE), (ma, yt.ten)
    so0 = dict(nhanh)
    so0["Chứng kép"] = [*so0["Chứng kép"][:1], _buoc("Không nhận can thiệp theo phân bổ", 0, "loai"),
                        *so0["Chứng kép"][2:]]
    assert "nhánh chứng của yếu tố A: không có người nào không nhận" in "\n".join(
        G7.khoi_so_sanh_chinh_giai_thua_g7({"nhanh": {**so0, "Chỉ B": [*so0["Chỉ B"][:1],
                                                                      _buoc("Không nhận can thiệp theo phân bổ", 0,
                                                                            "loai"), *so0["Chỉ B"][2:]]}}))
    assert G7.khoi_so_sanh_chinh_giai_thua_g7({"nhanh": {"Can thiệp": [], "Chứng": []}}) == []
    assert G7.khoi_so_sanh_chinh_giai_thua_g7(None) == []
