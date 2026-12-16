"""Biến thể CA–THUẦN TẬP — case_cohort (17/12/2026, phạm vi mọi loại nghiên cứu, loại 8/23).

Sổ phạm vi (`config/pham_vi_loai_nghien_cuu.json`) ghi «thiết kế ca–thuần tập» (STROBE 2007) là loại chưa có đường
trong chuỗi G0–G10, mã chuỗi dự kiến thuần tập. Thiết kế đo phơi nhiễm cho một TIỂU THUẦN TẬP ngẫu nhiên đơn của thuần
tập nguồn (chọn lúc vào, không phụ thuộc biến cố — gồm cả người về sau thành ca) cùng MỌI ca; ca bị chọn thừa nên Cox
thường cho HR và sai số chuẩn sai ⇒ bộ máy RIÊNG `mo_hinh_ca_thuan_tap.py`: Cox có trọng số Prentice (chính) và Barlow
(độ nhạy), sai số chuẩn vững theo người (Barlow 1994, PMID 7786988; Barlow 1999, PMID 10580779; Therneau & Li 1999,
PMID 10408179); cỡ mẫu theo Hu 2014 (PMID 24889145). Mỗi test khoá một hành vi:

  · mục sổ: mã chuỗi thuần tập, cỡ mẫu RIÊNG có bộ tính, 7 mục, nguồn đã tra; bí danh; KHÔNG vào tập ICMJE;
  · bộ tính Hu 2014: lực thuần tập đầy đủ đúng Bảng 1 của bài; cỡ tiểu thuần tập là số nhỏ nhất đạt lực;
  · bộ máy: HR Prentice/Barlow trên dữ liệu mô phỏng tìm lại HR sinh; khớp số tham chiếu R survival (không cần
    Rscript); hàm R của G6 khớp Python (khi có Rscript);
  · G6: cổng nhận họ «ca_thuan_tap» trên dòng thi hành; G6 DỪNG khi thiếu vai ma trận hay N thuần tập nguồn;
  · nhóm con giữ tỷ lệ chọn chung (N nhóm con ước theo tỷ lệ tiểu thuần tập);
  · bộ sinh giả lập: chỉ giữ tiểu thuần tập ∪ ca, đúng cỡ tiểu thuần tập, gồm cả người về sau thành ca;
  · kịch bản kế thừa thuần tập sống còn không đổi gốc; sổ phạm vi đo loại này trọn vòng.
"""
from __future__ import annotations

import csv
import math
import random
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
import gia_lap_tron_vong as GL  # noqa: E402
import ma_tran_muc_tieu_bien as MT  # noqa: E402
import mo_hinh_ca_thuan_tap as M  # noqa: E402
import pham_vi_nghien_cuu as PV  # noqa: E402
import phan_tich_thiet_ke_dac_thu as PT  # noqa: E402
import run_g6_auto as G6  # noqa: E402

CC = "case_cohort"
_KB = BTK.kich_ban_kho()
KB_CT, KB_SC = _KB["thuan_tap_ca_thuan_tap"], _KB["thuan_tap_song_con"]
RIENG = ["thuan_tap_nguon", "dinh_nghia_ca", "chon_tieu_thuan_tap", "phoi_nhiem_cung_cach_do",
         "trong_so_sai_so_vung", "kiem_hazard_ti_le", "mo_ta_phan_mau"]


def _meta(kb: dict) -> dict:
    return {"gate_params": {"G1": {"design": "cohort", BT.KHOA_G1: kb["pi"]["G1"]["bien_the_thiet_ke"]}}}


def _du_lieu_kich_ban() -> list:
    kb = KB_CT
    return GL.sinh_du_lieu(kb["thiet_ke"], kb["bien_so"], kb["pi"]["G3"], 1827, 20261115, kb["bien_the"])


# ═══════════════════════════════════ sổ biến thể
def test_ca_thuan_tap_ma_chuoi_thuan_tap_co_bo_tinh_va_bay_muc():
    cc = BT.BIEN_THE[CC]
    assert cc["ma_chuoi"] == ("cohort",) and cc["co_mau"] == "rieng"
    assert CC in CM.BIEN_THE_CO_BO_TINH
    assert [k for k, _ in cc["muc"]] == RIENG
    assert {c[2] for c in cc["nguon_co_mau"]} == {"24889145", "15606422"}
    assert {c[2] for c in cc["nguon_phuong_phap"]} == {"24972092", "10580779", "7786988", "10408179"}
    assert cc["danh_gia_sai_lech"][0].startswith("ROBINS-E (PMID 38555664)")
    assert cc["thiet_ke_hinh"] == cc["mau_so_do_luong"] == "ca_thuan_tap"


@pytest.mark.parametrize("pin", ["case_cohort", "case-cohort", "ca–thuần tập", "ca_thuan_tap",
                                 "thuan_tap_ca_thuan_tap"])
def test_bi_danh_ca_thuan_tap(pin):
    assert BT.goi_y_tu_pin(pin) == (CC, "cohort")


def test_ca_thuan_tap_khong_vao_tap_icmje():
    """Quan sát: người nghiên cứu không phân bổ phơi nhiễm ⇒ không phải thử nghiệm lâm sàng theo ICMJE."""
    assert CC not in BT.BIEN_THE_CAN_KHAI_ICMJE and CC not in BT.BIEN_THE_THU_NGHIEM_ICMJE


def test_khoi_kich_ban_dat_va_thieu_muc_thi_bao():
    assert BT.kiem(_meta(KB_CT)) == []
    k = dict(KB_CT["pi"]["G1"]["bien_the_thiet_ke"])
    for khoa in ("chon_tieu_thuan_tap", "trong_so_sai_so_vung"):
        k2 = {x: v for x, v in k.items() if x != khoa}
        loi = BT.kiem({"gate_params": {"G1": {"design": "cohort", BT.KHOA_G1: k2}}})
        assert any(f"thiếu «{khoa}»" in x for x in loi), (khoa, loi)


# ═══════════════════════════════════ bộ tính cỡ mẫu (Hu 2014)
def test_luc_thuan_tap_day_du_dung_bang_1_hu_2014():
    """Bảng 1 của Hu 2014: n 2000, p_D ≈ 9,8%, γ 0,3, θ 0,5 ⇒ lực thuần tập đầy đủ 0,894; n 10000, p_D 1%, θ 1 ⇒ 0,996.
    Ca–thuần tập một tầng (L = 1) gần giá trị phân tầng tỷ lệ của bảng (0,634 ở p 10%; 0,898 ở p 1%)."""
    f = CM.luc_ca_thuan_tap
    assert round(f(2000, 0.098, 0.3, math.exp(0.5), 1.0), 3) == 0.894
    assert round(f(10000, 0.01, 0.3, math.exp(1.0), 1.0), 3) == 0.996
    assert abs(f(2000, 0.098, 0.3, math.exp(0.5), 0.10) - 0.634) < 0.005
    assert abs(f(10000, 0.01, 0.3, math.exp(1.0), 0.01) - 0.898) < 0.005
    assert f(2000, 0.098, 0.3, math.exp(0.5), 0.20) > f(2000, 0.098, 0.3, math.exp(0.5), 0.10)


def test_co_tieu_thuan_tap_la_so_nho_nhat_dat_luc():
    kq = CM.co_mau_ca_thuan_tap(14000, 0.08, 0.3, 1.33)
    assert (kq["n"], kq["n_tieu_thuan_tap"], kq["so_ca"]) == (1827, 768, 1120)
    assert kq["luc"] >= 0.80 > CM.luc_ca_thuan_tap(14000, 0.08, 0.3, 1.33, 767 / 14000)
    with pytest.raises(ValueError):
        CM.co_mau_ca_thuan_tap(14000, 0.08, 0.3, 1.0)
    # cả thuần tập 12.000 người chỉ đạt lực 0,8996 ở HR 1,33^0,8 ⇒ không tiểu thuần tập nào đạt 90% ⇒ từ chối (ô «N/A»
    # của bảng độ nhạy G3), không trả một cỡ vô nghĩa
    with pytest.raises(ValueError, match="không tiểu thuần tập nào đạt lực"):
        CM.co_mau_ca_thuan_tap(12000, 0.08, 0.3, 1.33 ** 0.8, luc=0.90)
    cm = KB_CT["pi"]["G1"]["bien_the_thiet_ke"]["co_mau"]
    ts = cm["tham_so"]
    assert BT._kiem_bo_tinh(CC, cm) == []
    assert KB_CT["pi"]["G3"]["confirmed_n"] == ts["n"] == 1827


# ═══════════════════════════════════ bộ máy
def test_bo_may_tim_lai_hr_sinh_tren_du_lieu_kich_ban():
    hang = _du_lieu_kich_ban()
    kq = M.phan_tich(hang, "thoi_gian_den_gay", "gay_xuong", "tieu_thuan_tap", "ppi_dai_han", 14000,
                     ["tuoi", "corticoid", "loang_xuong"])
    assert kq["n_tieu_thuan_tap"] == 768 and kq["ty_le_chon"] == pytest.approx(768 / 14000)
    for cach in ("prentice", "barlow"):
        lo, hi = kq[cach]["nhom"]["hr_ci_95"]
        assert lo < 1.33 < hi and lo > 1.0, (cach, kq[cach]["nhom"])
    assert kq["n_ca_trong"] > 0 and kq["n_ca"] == kq["n_ca_trong"] + kq["n_ca_ngoai"]
    # câu phương pháp đi thẳng vào bản thảo G7: «α = số» ở đó là mức ý nghĩa đã chốt (G7-AUTO-06) ⇒ tỷ lệ chọn tiểu
    # thuần tập không được viết dạng «α = 768/14000» (giả lập trọn vòng 17/12 từng dừng G7 vì câu này)
    assert "α" not in kq["phuong_phap"] and "tỷ lệ chọn tiểu thuần tập 768/14000" in kq["phuong_phap"]


def test_g6_nhan_dien_script_ngoai_pham_vi_ca_thuan_tap():
    """Hai mục ngoài phạm vi của ca–thuần tập (hợp đồng SAP) phải có mẫu nhận diện lời gọi trong script của thống kê
    viên — thiếu mẫu ⇒ G6-AUTO-09 đỏ vĩnh viễn kể cả khi chạy đúng phương pháp (fail-closed)."""
    import g6_quality_gate as G6Q  # noqa: PLC0415

    f = G6Q.phuong_phap_npv_thieu_trong_script
    pt, ct = [{"ma": "ca_thuan_tap_phan_tang", "ten": "pt"}], [{"ma": "ca_thuan_tap_canh_tranh", "ten": "ct"}]
    assert f(pt, 'fit <- cch(Surv(t, d) ~ x, data = dl, subcoh = ~sub, id = ~id, stratum = ~tang, '
                 'cohort.size = n_tang, method = "I.Borgan")') == []
    assert f(pt, "d2 <- twophase(id = list(~id, ~id), strata = list(NULL, ~tang), subset = ~sub, data = dl)") == []
    assert f(pt, 'fit <- cch(Surv(t, d) ~ x, data = dl, subcoh = ~sub, id = ~id, method = "Prentice")') == ["pt"]
    assert f(ct, "fg <- finegray(Surv(t, ev) ~ ., data = dl)\n"
                 "fit <- coxph(Surv(fgstart, fgstop, fgstatus) ~ x, data = fg, weights = fgwt * w, cluster = id)") == []
    assert f(ct, "fit <- coxph(Surv(t, d) ~ x, data = dl, weights = w, cluster = id)") == ["ct"]
    assert f(ct, "fg <- finegray(Surv(t, ev) ~ ., data = dl)\nfit <- coxph(Surv(fgstart, fgstop, fgstatus) ~ x, "
                 "data = fg)") == ["ct"]


def _mau_tham_chieu() -> list:
    """800 người, nhóm 30%, HR sinh 1,5, tiểu thuần tập ~20% — sinh tất định bằng random.Random(11)."""
    rd = random.Random(11)
    hang = []
    for _ in range(800):
        g, tuoi = int(rd.random() < 0.3), rd.gauss(65, 8)
        t = min(rd.expovariate(0.03 * math.exp(math.log(1.5) * g + 0.04 * (tuoi - 65))), 10.0)
        hang.append({"tg": max(round(t, 6), 0.001), "ca": int(t < 10.0), "s": int(rd.random() < 0.2), "nhom": g,
                     "tuoi": round(tuoi, 1)})
    return [r for r in hang if r["s"] or r["ca"]]


#: Tham chiếu tính 17/12/2026 bằng R survival 3.8.12 trên `_mau_tham_chieu()` (337 người: 151 tiểu thuần tập, 233
#: ca, 186 ca ngoài): β Prentice khớp `cch(method = "Prentice")`; β Barlow và mọi sai số chuẩn VỮNG từ `coxph` dạng đếm
#: quá trình có trọng số, `cluster = id`, Breslow, `timefix = FALSE` (Therneau & Li 1999, PMID 10408179) — viết độc
#: lập với bộ máy Python. Thứ tự: β nhóm, β tuổi, SE nhóm, SE tuổi.
THAM_CHIEU_R = {"prentice": (0.2933226925, 0.0224256436, 0.2148521861, 0.0129225409),
                "barlow": (0.2956841983, 0.0225739528, 0.2169958388, 0.0130306416)}


def test_bo_may_khop_tham_chieu_r_survival_khong_can_rscript():
    """Khoá trọng số Prentice/Barlow, α = tiểu thuần tập/N và sai số chuẩn vững bằng số của một cài đặt độc lập (R
    survival) — chạy cả trên máy không có R. SE dựa mô hình (I⁻¹) khác SE vững ⇒ test này bắt việc lẫn hai loại."""
    mau = _mau_tham_chieu()
    assert (len(mau), sum(r["s"] for r in mau), sum(r["ca"] for r in mau)) == (337, 151, 233)
    kq = M.phan_tich(mau, "tg", "ca", "s", "nhom", 800, ["tuoi"])
    assert kq["ty_le_chon"] == pytest.approx(151 / 800)
    for cach, ref in THAM_CHIEU_R.items():
        b = kq[cach]
        assert [b["nhom"]["uoc"], b["tuoi"]["uoc"], b["nhom"]["se"], b["tuoi"]["se"]] == pytest.approx(ref, abs=1e-8)


def test_bo_may_tu_choi_nguoi_ngoai_mau_va_n_nho():
    """Người ngoài tiểu thuần tập mà không phải ca không thuộc mẫu ca–thuần tập; N thuần tập nhỏ hơn tiểu thuần tập
    cộng ca ngoài là mâu thuẫn — bộ máy từ chối, không tự sửa."""
    mau = _mau_tham_chieu()
    with pytest.raises(M.TuChoi, match="ngoài tiểu thuần tập mà không phải ca"):
        M.phan_tich(mau + [{**mau[0], "s": 0, "ca": 0}], "tg", "ca", "s", "nhom", 800, ["tuoi"])
    with pytest.raises(M.TuChoi, match="nhỏ hơn số người tiểu thuần tập"):
        M.phan_tich(mau, "tg", "ca", "s", "nhom", 336, ["tuoi"])


@pytest.mark.skipif(shutil.which("Rscript") is None, reason="cần Rscript + gói survival")
def test_ham_r_g6_khop_python(tmp_path):
    """Hàm R G6 chép vào 00_setup.R (`cox_ca_thuan_tap`) cho hệ số và sai số chuẩn vững như bộ máy Python."""
    rd = random.Random(7)
    hang = []
    for _ in range(3000):
        g, tuoi = int(rd.random() < 0.3), rd.gauss(65, 8)
        t = min(rd.expovariate(0.02 * math.exp(math.log(1.4) * g + 0.03 * (tuoi - 65))), 10.0)
        hang.append({"tg": max(round(t, 3), 0.1), "ca": int(t < 10.0), "s": int(rd.random() < 0.15), "nhom": g,
                     "tuoi": round(tuoi, 1)})
    mau = [r for r in hang if r["s"] or r["ca"]]
    with (tmp_path / "d.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(mau[0]))
        w.writeheader()
        w.writerows(mau)
    ma_r = G6.HAM_R_CA_THUAN_TAP + (
        f'df <- read.csv("{(tmp_path / "d.csv").as_posix()}")\n'
        'for (cc in c("prentice", "barlow")) { k <- cox_ca_thuan_tap(df, "tg", "ca", "s", "nhom", "tuoi", N = 3000, '
        'cach = cc)\n  cat(cc, coef(k$mo_hinh), sqrt(diag(k$mo_hinh$var)), "\\n") }\n')
    (tmp_path / "r.R").write_text(ma_r, encoding="utf-8", newline="\n")
    ra = subprocess.run(["Rscript", str(tmp_path / "r.R")], capture_output=True, text=True, check=True).stdout
    py = M.phan_tich(mau, "tg", "ca", "s", "nhom", 3000, ["tuoi"])
    dong = [x.split() for x in ra.strip().splitlines()]
    assert [d[0] for d in dong] == ["prentice", "barlow"]
    for d in dong:
        b = py[d[0]]
        so = [float(x) for x in d[1:5]]
        assert so == pytest.approx([b["nhom"]["uoc"], b["tuoi"]["uoc"], b["nhom"]["se"], b["tuoi"]["se"]], abs=1e-5)


# ═══════════════════════════════════ G6
def _v() -> dict:
    return {"time_col": "tg", "su_kien_col": "ca", "ctt_s": "s", "exposure": "nhom", "ctt_N": 3000,
            "covariates": ["tuoi"], "ca_thuan_tap": True}


def test_cong_g6_nhan_ho_ca_thuan_tap_tren_dong_thi_hanh():
    s03 = G6.bat_dong_thi_hanh(G6._r03_ca_thuan_tap_with_vars(_v()))
    assert Q._ho_mo_hinh_script("\n".join(Q._dong_thi_hanh(s03))) == ["ca_thuan_tap"]
    assert G6.ham_r_setup(_v()) is G6.HAM_R_CA_THUAN_TAP
    assert "ca_thuan_tap" in Q._HO_DAC_THU["ca_thuan_tap"]


def test_vai_tieu_thuan_tap_cua_ma_tran():
    assert "tieu_thuan_tap" in MT.VAI_TRO
    assert any(d[2] == "tieu_thuan_tap" for d in KB_CT["bien_so"]["ma_tran"])


def _v_g6(**ghi_de) -> dict:
    v = {"outcome": "thoi_gian_den_gay", "exposure": "ppi_dai_han",
         "vai_tro_ma_tran": {"ket_cuc": "thoi_gian_den_gay", "ket_cuc_kieu": "thoi_gian_den_su_kien",
                             "su_kien": "gay_xuong", "tieu_thuan_tap": "tieu_thuan_tap"},
         "all_vars": ["thoi_gian_den_gay", "gay_xuong", "tieu_thuan_tap", "ppi_dai_han"]}
    v.update(ghi_de)
    return v


def test_g6_dung_khi_thieu_vai_hoac_n_thuan_tap_nguon():
    meta = {"gate_params": {"G1": {"bien_the_thiet_ke": KB_CT["pi"]["G1"]["bien_the_thiet_ke"]}}}
    v = _v_g6()
    assert G6.ap_ca_thuan_tap(v, meta) is None
    assert (v["time_col"], v["su_kien_col"], v["ctt_s"], v["ctt_N"]) == ("thoi_gian_den_gay", "gay_xuong",
                                                                         "tieu_thuan_tap", 14000)
    vt = dict(_v_g6()["vai_tro_ma_tran"])
    vt.pop("tieu_thuan_tap")
    assert "cờ tiểu thuần tập" in G6.ap_ca_thuan_tap(_v_g6(vai_tro_ma_tran=vt), meta)
    assert "thuần tập nguồn" in G6.ap_ca_thuan_tap(_v_g6(), {"gate_params": {"G1": {}}})
    assert "mã" in G6.ap_ca_thuan_tap(_v_g6(lua_chon_bien={"gay_xuong": "1, Có | 2, Không"}), meta)


def _kiem_gd(dt: dict) -> dict:
    return {x["kiem"]: x for x in GD._ca_thuan_tap(dt)}


def test_gia_dinh_ph_vi_pham_doi_xu_ly():
    """Nhóm × log t có ý nghĩa ⇒ «vi_pham» kèm xử lý cần «cox_thoi_gian»; EPV ≥ ngưỡng ⇒ đạt; α là thông tin."""
    k = _kiem_gd({"ti_le": {"uoc": 0.2, "p": 0.001}, "epv": 40.0, "n_ca_ngoai": 10, "ty_le_chon": 0.07})
    assert k["nguy_co_ty_le"]["ket_qua"] == "vi_pham" and k["nguy_co_ty_le"]["xu_ly_can"] == "cox_thoi_gian"
    assert k["epv"]["ket_qua"] == "dat" and k["ty_le_chon"]["ket_qua"] == "thong_tin"
    k = _kiem_gd({"ti_le": {"uoc": 0.01, "p": 0.6}, "epv": 5.0, "n_ca_ngoai": 0, "ty_le_chon": 0.07})
    assert k["nguy_co_ty_le"]["ket_qua"] == "dat" and k["epv"]["ket_qua"] == "vi_pham"
    assert k["ca_ngoai"]["ket_qua"] == "thong_tin" and "ty_le_chon" not in k
    k = _kiem_gd({})
    assert k["nguy_co_ty_le"]["ket_qua"] == k["epv"]["ket_qua"] == "chua_do"


# ═══════════════════════════════════ nhóm con
def test_nhom_con_giu_ty_le_chon_chung():
    chung = [{"s": 1}] * 100 + [{"s": 0}] * 50
    con = [{"s": 1}] * 40 + [{"s": 0}] * 20
    ts = PT.n_thuan_tap_nhom_con({"tieu_thuan_tap": "s", "n_thuan_tap": 2000, "loc": "gioi == 1"}, con, chung)
    assert ts["n_thuan_tap"] == 800 and ts["n_thuan_tap_chung"] == 2000
    assert 40 / ts["n_thuan_tap"] == pytest.approx(100 / 2000)
    assert PT.n_thuan_tap_nhom_con({"tieu_thuan_tap": "s", "n_thuan_tap": 2000, "loc": "x"}, [{"s": 0}], chung)[
        "n_thuan_tap"] == 2000


# ═══════════════════════════════════ bộ sinh giả lập + kịch bản
def test_bo_sinh_chi_giu_tieu_thuan_tap_va_ca():
    hang = _du_lieu_kich_ban()
    s = [r for r in hang if r["tieu_thuan_tap"] == 1]
    assert len(s) == 768
    assert all(r["tieu_thuan_tap"] == 1 or r["gay_xuong"] == 1 for r in hang)
    assert any(r["tieu_thuan_tap"] == 1 and r["gay_xuong"] == 1 for r in hang)  # người về sau thành ca vẫn trong mẫu
    assert [r["record_id"] for r in hang] == [f"R{i + 1:04d}" for i in range(len(hang))]
    assert all(0 < r["thoi_gian_den_gay"] <= 36 for r in hang)
    assert 1700 < len(hang) < 1950


def test_kich_ban_ke_thua_song_con_khong_doi_goc():
    assert KB_CT["study"] == KB_SC["study"] and KB_CT["nen_g0_tu"] == "thuan_tap_song_con"
    assert KB_CT["id_test"] == "cohort_ca_thuan_tap" and "ca–thuần tập" in KB_CT["tieu_de"]
    assert KB_CT["pi"]["G1"][BT.KHOA_G1]["ma"] == CC
    assert BT.KHOA_G1 not in KB_SC["pi"]["G1"] and "song_con" in KB_SC["bien_the"]
    assert "tieu_thuan_tap" not in {b[0] for b in KB_SC["bien_so"]["bo_bien"]}
    assert KB_CT["ho_so_tron_vong"]["g6"][0]["tham_so"]["loai_dac_thu"] == "ca_thuan_tap"
    assert "ý nghĩa thống kê không đồng nghĩa với độ lớn lâm sàng" in KB_CT["ho_so_tron_vong"]["dien_giai"]["muc_2"]


def test_so_pham_vi_do_ca_thuan_tap_tron_vong():
    x = {r["ma"]: r for r in PV.do(BASE)["loai"]}[CC]
    assert x["trang_thai"] == PV.TRON_VONG, x["ly_do"]
    assert x["kich_ban_dat"] == ["cohort_ca_thuan_tap"]
