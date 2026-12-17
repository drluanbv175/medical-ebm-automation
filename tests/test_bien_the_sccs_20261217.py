"""Biến thể CHUỖI CA TỰ ĐỐI CHỨNG — self_controlled_case_series (17/12/2026, phạm vi mọi loại nghiên cứu, loại 10/23).

Sổ phạm vi (`config/pham_vi_loai_nghien_cuu.json`) ghi «chuỗi ca tự đối chứng» là loại chưa có đường trong chuỗi
G0–G10, mã chuỗi dự kiến thuần tập. Thiết kế chỉ gồm CA; tỷ suất biến cố trong CỬA SỔ NGUY CƠ sau ngày bắt đầu phơi
nhiễm được so với mọi thời gian còn lại của CHÍNH người đó — Poisson có điều kiện theo người, offset log độ dài khoảng
(Farrington 1995, PMID 7766778; Whitaker 2006, PMID 16220518) ⇒ bộ máy RIÊNG `mo_hinh_sccs.py`, họ SAP «sccs» độc
quyền. Mỗi test khoá một hành vi:

  · mục sổ: mã chuỗi thuần tập, cỡ mẫu RIÊNG có bộ tính, 7 mục, nguồn đã tra; bí danh; KHÔNG vào tập ICMJE;
  · bộ tính: lực CHÍNH XÁC (liệt kê nhị thức) khớp mô phỏng độc lập và xấp xỉ chuẩn; số ca là số nhỏ nhất đạt lực;
  · bộ máy: khớp số tham chiếu R `coxph(strata(id))` — một cài đặt ĐỘC LẬP (hợp lý riêng phần phân tầng, dữ liệu dạng
    khoảng dựng theo ngày) — không cần Rscript; hàm R của G6 khớp Python (khi có Rscript); từ chối dữ liệu sai;
  · G6: cổng nhận họ «sccs» trên dòng thi hành; G6 DỪNG khi thiếu vai ma trận hay cửa sổ G1; kiểm giả định;
  · hợp đồng SAP: §4 của biến thể chỉ ra họ «sccs»; ba phương pháp ngoài phạm vi được nhận diện;
  · bộ sinh giả lập: ngày trong giai đoạn quan sát, cửa sổ nằm trọn; IRR sinh được tìm lại;
  · kịch bản kế thừa bệnh–chứng không đổi gốc; sổ phạm vi đo loại này trọn vòng.
"""
from __future__ import annotations

import csv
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
import hop_dong_sap as HD  # noqa: E402
import mo_hinh_sccs as M  # noqa: E402
import pham_vi_nghien_cuu as PV  # noqa: E402
import run_g6_auto as G6  # noqa: E402

SC = "self_controlled_case_series"
_KB = BTK.kich_ban_kho()
KB_SC = _KB["benh_chung_sccs"]
RIENG = ["nguon_ca_giai_doan_quan_sat", "cua_so_nguy_co", "thoi_gian_doi_chung", "do_cung_cach", "gia_dinh_thiet_ke",
         "phan_tich_tu_doi_chung", "mo_ta_chuoi_ca"]


def _goc() -> dict:
    import gia_lap_dinh_ky as GLD  # noqa: PLC0415

    return GLD.KICH_BAN["benh_chung"]


def _meta(kb: dict) -> dict:
    return {"gate_params": {"G1": {"design": "cohort", BT.KHOA_G1: kb["pi"]["G1"]["bien_the_thiet_ke"]}}}


def _mau_tham_chieu() -> list:
    """300 ca phơi nhiễm, giai đoạn quan sát 365 ngày, IRR sinh 2,0 ở ngày 0–29 — sinh tất định bằng random.Random(17);
    thêm 2 ca không phơi nhiễm (ô trống) và 1 ca có cửa sổ nguy cơ bị cắt ở cuối giai đoạn quan sát."""
    rd = random.Random(17)
    hang = []
    for _ in range(300):
        e = rd.randint(31, 336)
        trong = [2.0 if e <= d <= e + 29 else 1.0 for d in range(1, 366)]
        hang.append({"qs": 365, "ngay": rd.choices(range(1, 366), weights=trong)[0], "pn": e})
    return hang + [{"qs": 365, "ngay": 100, "pn": ""}, {"qs": 365, "ngay": 200, "pn": ""},
                   {"qs": 365, "ngay": 50, "pn": 350}]


# ═══════════════════════════════════ sổ biến thể
def test_sccs_ma_chuoi_thuan_tap_co_bo_tinh_va_bay_muc():
    sc = BT.BIEN_THE[SC]
    assert sc["ma_chuoi"] == ("cohort",) and sc["co_mau"] == "rieng"
    assert SC in CM.BIEN_THE_CO_BO_TINH
    assert [k for k, _ in sc["muc"]] == RIENG
    assert {c[2] for c in sc["nguon_co_mau"]} == {"16220518", "7766778"}
    assert {c[2] for c in sc["nguon_phuong_phap"]} == {"7766778", "16220518", "27618829"}
    assert sc["danh_gia_sai_lech"][0].startswith("ROBINS-E (PMID 38555664)")
    assert sc["thiet_ke_hinh"] == sc["mau_so_do_luong"] == "sccs"


@pytest.mark.parametrize("pin", ["self_controlled_case_series", "sccs", "chuoi_ca_tu_doi_chung",
                                 "nghien_cuu_chuoi_ca_tu_doi_chung", "benh_chung_sccs"])
def test_bi_danh_sccs(pin):
    assert BT.goi_y_tu_pin(pin) == (SC, "cohort")


def test_sccs_khong_vao_tap_icmje():
    """Quan sát: người nghiên cứu không phân bổ phơi nhiễm ⇒ không phải thử nghiệm lâm sàng theo ICMJE."""
    assert SC not in BT.BIEN_THE_CAN_KHAI_ICMJE and SC not in BT.BIEN_THE_THU_NGHIEM_ICMJE


def test_khoi_kich_ban_dat_va_thieu_muc_thi_bao():
    assert BT.kiem(_meta(KB_SC)) == []
    k = dict(KB_SC["pi"]["G1"]["bien_the_thiet_ke"])
    for khoa in ("cua_so_nguy_co", "gia_dinh_thiet_ke"):
        k2 = {x: v for x, v in k.items() if x != khoa}
        loi = BT.kiem({"gate_params": {"G1": {"design": "cohort", BT.KHOA_G1: k2}}})
        assert any(f"thiếu «{khoa}»" in x for x in loi), (khoa, loi)


# ═══════════════════════════════════ bộ tính cỡ mẫu (Farrington 1995; Whitaker 2006)
def _luc_mo_phong(n: int, irr: float, r: float, so_lan: int, hat: int) -> float:
    """Lực ĐỘC LẬP: mô phỏng từng ca (vị trí biến cố ∝ IRR trong cửa sổ) rồi kiểm định Wald trên log IRR."""
    rd = random.Random(hat)
    pi = r * irr / (r * irr + 1 - r)
    z = 1.959963984540054
    dat = 0
    for _ in range(so_lan):
        k = sum(rd.random() < pi for _ in range(n))
        if 0 < k < n:
            import math  # noqa: PLC0415

            b = math.log(k * (1 - r) / ((n - k) * r))
            dat += abs(b) / math.sqrt(1 / k + 1 / (n - k)) > z
    return dat / so_lan


def test_luc_chinh_xac_khop_mo_phong_va_xap_xi_chuan():
    r = 30 / 365
    luc = CM.luc_sccs(188, 1.84, r)
    assert luc == pytest.approx(_luc_mo_phong(188, 1.84, r, 4000, 20261217), abs=0.025)
    kq = CM.co_mau_sccs(1.84, 30, 365)
    assert abs(kq["n_xap_xi"] - kq["n_phoi_nhiem"]) / kq["n_phoi_nhiem"] < 0.15
    # IRR < 1 KHÔNG đối xứng: ít biến cố rơi vào cửa sổ hơn ⇒ lực thấp hơn — vẫn khớp mô phỏng độc lập
    luc_bv = CM.luc_sccs(188, 1 / 1.84, r)
    assert luc_bv < luc and luc_bv == pytest.approx(_luc_mo_phong(188, 1 / 1.84, r, 4000, 17), abs=0.025)
    assert CM.luc_sccs(400, 1.84, r) > luc


def test_so_ca_la_so_nho_nhat_dat_luc():
    kq = CM.co_mau_sccs(1.84, 30, 365)
    assert (kq["n"], kq["n_phoi_nhiem"]) == (188, 188)
    r = 30 / 365
    assert kq["luc"] >= 0.80 > CM.luc_sccs(187, 1.84, r)
    assert round(kq["bien_co_nguy_co"]) == 27
    assert CM.co_mau_sccs(1.84, 30, 365, ty_le_phoi_nhiem=0.5)["n"] == 376
    for sai in ({"irr": 1.0}, {"cua_so": 365}, {"cua_so": 0}):
        ts = {"irr": 1.84, "cua_so": 30, "quan_sat": 365} | sai
        with pytest.raises(ValueError):
            CM.co_mau_sccs(ts["irr"], ts["cua_so"], ts["quan_sat"])
    cm = KB_SC["pi"]["G1"]["bien_the_thiet_ke"]["co_mau"]
    assert BT._kiem_bo_tinh(SC, cm) == []
    assert KB_SC["pi"]["G3"]["confirmed_n"] == cm["tham_so"]["n"] == 188


# ═══════════════════════════════════ bộ máy
#: Tham chiếu tính 17/12/2026 bằng R 4.6.2 survival 3.8.12 trên `_mau_tham_chieu()`: dữ liệu dạng khoảng dựng THEO NGÀY
#: (mỗi ngày gán nhãn cửa sổ nguy cơ / trước / đối chứng) rồi `coxph(Surv(1, ev) ~ x + offset(log(len)) + strata(id),
#: method = "breslow")` — hợp lý riêng phần phân tầng với một biến cố mỗi tầng bằng hợp lý có điều kiện của Farrington
#: 1995; cài đặt khác hẳn bộ máy Python (Newton–Raphson trên ma trận độ dài) và hàm glm của G6. (log IRR, SE).
THAM_CHIEU_R = {0: {"nguy_co": (0.6761685630, 0.1616524975)},
                30: {"nguy_co": (0.6765029586, 0.1628409502), "truoc": (0.0037280478, 0.2185637921)}}


@pytest.mark.parametrize("w", [0, 30])
def test_bo_may_khop_tham_chieu_r_coxph_phan_tang(w):
    kq = M.phan_tich(_mau_tham_chieu(), "qs", "ngay", "pn", 0, 29, w)
    assert (kq["n"], kq["n_thong_tin"], kq["n_khong_phoi_nhiem"]) == (303, 301, 2)
    for k, (uoc, se) in THAM_CHIEU_R[w].items():
        assert (kq["bang"][k]["uoc"], kq["bang"][k]["se"]) == pytest.approx((uoc, se), abs=1e-8)
    assert kq["dem"]["nguy_co"] == {"bien_co": 45, "nguoi_ngay": 9016.0}
    assert kq["dem"]["tong"]["bien_co"] == 303 and kq["uoc_luong_chinh"] == "nguy_co"
    # mô hình phụ kiểm cửa sổ trước chỉ khi mô hình chính không có cửa sổ trước; mô hình phụ dài bằng cửa sổ nguy cơ (30
    # ngày) ⇒ IRR cửa sổ nguy cơ của nó (ước lượng dùng khi vi phạm) chính là mô hình w = 30 của tham chiếu R
    kt = kq["kiem_truoc"]
    assert kt["mo_hinh"] == ("phu" if w == 0 else "chinh") and kt["do_dai"] == 30
    assert (kt["nguy_co"]["uoc"], kt["nguy_co"]["se"]) == pytest.approx(THAM_CHIEU_R[30]["nguy_co"], abs=1e-8)
    assert (kt["uoc"], kt["se"]) == pytest.approx(THAM_CHIEU_R[30]["truoc"], abs=1e-8)
    # câu phương pháp đi thẳng vào bản thảo G7 — không viết «α = …» (G7-AUTO-06)
    assert "α" not in kq["phuong_phap"]


def test_bo_may_tu_choi_du_lieu_sai():
    mau = _mau_tham_chieu()
    with pytest.raises(M.TuChoi, match="nằm ngoài giai đoạn quan sát"):
        M.phan_tich(mau + [{"qs": 365, "ngay": 400, "pn": 10}], "qs", "ngay", "pn", 0, 29)
    with pytest.raises(M.TuChoi, match="số ngày NGUYÊN"):
        M.phan_tich(mau + [{"qs": 365, "ngay": 10.5, "pn": 10}], "qs", "ngay", "pn", 0, 29)
    with pytest.raises(M.TuChoi, match="không ca nào có cả cửa sổ nguy cơ"):
        M.phan_tich([{"qs": 365, "ngay": 5, "pn": ""}], "qs", "ngay", "pn", 0, 29)
    xa = [r for r in mau if r["pn"] != "" and not r["pn"] <= r["ngay"] <= r["pn"] + 29]
    with pytest.raises(M.TuChoi, match="không có biến cố trong"):
        M.phan_tich(xa, "qs", "ngay", "pn", 0, 29)
    with pytest.raises(M.TuChoi, match="cửa sổ"):
        M.phan_tich(mau, "qs", "ngay", "pn", 10, 5)


@pytest.mark.skipif(shutil.which("Rscript") is None, reason="cần Rscript")
def test_ham_r_g6_khop_python(tmp_path):
    """Hàm R G6 chép vào 00_setup.R (`sccs_poisson_dk`) cho IRR, KTC và số biến cố như bộ máy Python."""
    mau = _mau_tham_chieu()
    with (tmp_path / "d.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(mau[0]))
        w.writeheader()
        w.writerows(mau)
    ma_r = G6.HAM_R_SCCS + (
        f'df <- read.csv("{(tmp_path / "d.csv").as_posix()}")\n'
        'for (w in c(0, 30)) { k <- sccs_poisson_dk(df, "qs", "ngay", "pn", 0, 29, w = w)\n'
        '  cat(w, k$n, sprintf("%.10f", c(k$irr, k$ci)), k$bien_co_nguy_co, k$nguoi_ngay_nguy_co, "\\n") }\n')
    (tmp_path / "r.R").write_text(ma_r, encoding="utf-8", newline="\n")
    ra = subprocess.run(["Rscript", str(tmp_path / "r.R")], capture_output=True, text=True, check=True).stdout
    dong = [x.split() for x in ra.strip().splitlines()]
    assert [d[0] for d in dong] == ["0", "30"]
    for d in dong:
        py = M.phan_tich(mau, "qs", "ngay", "pn", 0, 29, int(d[0]))
        # hàm R lấy ca đầy đủ (bỏ ca không phơi nhiễm — ô trống) như SAP §6; ca đó không mang thông tin nên IRR
        # không đổi
        assert int(d[1]) == py["n"] - py["n_khong_phoi_nhiem"]
        h = py["bang"]["nguy_co"]
        assert [float(x) for x in d[2:5]] == pytest.approx([h["irr"], *h["irr_ci_95"]], abs=1e-6)
        assert (int(d[5]), float(d[6])) == (py["dem"]["nguy_co"]["bien_co"], py["dem"]["nguy_co"]["nguoi_ngay"])


# ═══════════════════════════════════ G6
def _v(**ghi_de) -> dict:
    v = {"outcome": "ngay_xhth", "exposure": "ngay_khoi_nsaid",
         "vai_tro_ma_tran": {"ket_cuc": "ngay_xhth", "thoi_gian": "so_ngay_quan_sat", "phoi_nhiem": "ngay_khoi_nsaid"},
         "all_vars": ["so_ngay_quan_sat", "ngay_xhth", "ngay_khoi_nsaid"], "sccs": True}
    v.update(ghi_de)
    return v


def test_cong_g6_nhan_ho_sccs_tren_dong_thi_hanh():
    v = _v(time_col="so_ngay_quan_sat", sccs_cs=(0, 29))
    s03 = G6.bat_dong_thi_hanh(G6._r03_sccs_with_vars(v))
    assert Q._ho_mo_hinh_script("\n".join(Q._dong_thi_hanh(s03))) == ["sccs"]
    assert G6.ham_r_setup(v) is G6.HAM_R_SCCS
    assert "sccs" in Q._HO_DAC_THU["sccs"]
    # script Poisson GIỮA người (không điều kiện theo người) không được nhận là họ «sccs»
    assert "sccs" not in Q._ho_mo_hinh_script("m <- glm(ev ~ nhom + offset(log(t)), family = poisson, data = df)")


def test_g6_ap_sccs_doc_cua_so_g1_va_dung_khi_thieu():
    meta = {"gate_params": {"G1": {"bien_the_thiet_ke": KB_SC["pi"]["G1"]["bien_the_thiet_ke"]}}}
    v = _v()
    assert G6.ap_sccs(v, meta) is None
    assert (v["time_col"], v["sccs_cs"]) == ("so_ngay_quan_sat", (0, 29))
    vt = {k: x for k, x in _v()["vai_tro_ma_tran"].items() if k != "thoi_gian"}
    assert "vai «thoi_gian»" in G6.ap_sccs(_v(vai_tro_ma_tran=vt), meta)
    assert "KHÔNG có trong từ điển G5" in G6.ap_sccs(_v(all_vars=["ngay_xhth"]), meta)
    assert "cửa sổ nguy cơ định trước ở G1" in G6.ap_sccs(_v(), {"gate_params": {"G1": {}}})


def _kiem_gd(dt: dict) -> dict:
    return {x["kiem"]: x for x in GD._sccs(dt)}


def test_gia_dinh_phoi_nhiem_phu_thuoc_va_so_bien_co():
    k = _kiem_gd({"kiem_truoc": {"do_dai": 30, "irr": 0.4, "irr_ci_95": [0.2, 0.8], "p": 0.01},
                  "dem": {"nguy_co": {"bien_co": 8}}, "n": 100, "n_thong_tin": 98})
    assert k["phoi_nhiem_phu_thuoc"]["ket_qua"] == "vi_pham" and k["bien_co_cua_so"]["ket_qua"] == "vi_pham"
    assert k["ca_mang_thong_tin"]["ket_qua"] == "thong_tin"
    # mô hình có cửa sổ trước không ước lượng được ⇒ cách xử lý CHƯA chạy
    assert (k["phoi_nhiem_phu_thuoc"]["xu_ly_can"], k["phoi_nhiem_phu_thuoc"]["xu_ly_da_chay"]) == (
        "sccs_cua_so_truoc", None)
    k = _kiem_gd({"kiem_truoc": {"do_dai": 30, "irr": 1.0, "irr_ci_95": [0.6, 1.6], "p": 0.9},
                  "dem": {"nguy_co": {"bien_co": 27}}})
    assert k["phoi_nhiem_phu_thuoc"]["ket_qua"] == k["bien_co_cua_so"]["ket_qua"] == "dat"
    k = _kiem_gd({})
    assert k["phoi_nhiem_phu_thuoc"]["ket_qua"] == k["bien_co_cua_so"]["ket_qua"] == "chua_do"


def test_vi_pham_phu_thuoc_da_xu_ly_chi_khi_sap5_dinh_truoc():
    """Phơi nhiễm phụ thuộc biến cố (Farrington 1995; Whitaker 2006): cách xử lý định trước là tách cửa sổ trước phơi
    nhiễm thành tham số riêng — G6-AUTO-15 nhận vi phạm là ĐÃ xử lý chỉ khi SAP §5 «Giả định» khai cách này VÀ bộ máy
    có IRR cửa sổ nguy cơ của mô hình đó; SAP không khai ⇒ CHẶN (không tự chọn cách xử lý sau khi thấy dữ liệu)."""
    kt = {"do_dai": 30, "irr": 0.32, "irr_ci_95": [0.13, 0.78], "p": 0.012,
          "nguy_co": {"irr": 1.53, "irr_ci_95": [1.0, 2.36], "p": 0.05}}
    kiem = GD._sccs({"kiem_truoc": kt, "dem": {"nguy_co": {"bien_co": 24}}})
    vp = {x["kiem"]: x for x in kiem}["phoi_nhiem_phu_thuoc"]
    assert (vp["ket_qua"], vp["xu_ly_can"], vp["xu_ly_da_chay"]) == ("vi_pham", "sccs_cua_so_truoc",
                                                                     "sccs_cua_so_truoc")
    assert "1,53" in vp["ghi_chu"]
    sap5 = ("- **Giả định:** biến cố không làm đổi phơi nhiễm về sau — kiểm bằng IRR cửa sổ 30 ngày trước phơi nhiễm, "
            "vi phạm thì tách cửa sổ trước phơi nhiễm thành tham số riêng")
    gd = HD.gia_dinh_sap(sap5)
    assert gd["xu_ly"] == ["sccs_cua_so_truoc"]
    assert GD.phan_quyet(kiem, {"co_truong": True, "xu_ly": gd["xu_ly"]}) == (True, [])
    dat, loi = GD.phan_quyet(kiem, {"co_truong": True, "xu_ly": []})
    assert dat is False and "không định trước" in loi[0]
    assert HD.gia_dinh_sap("- **Giả định:** không tách cửa sổ trước phơi nhiễm")["xu_ly"] == []
    # khai trong SAP mà mô hình có cửa sổ trước không ước lượng được ⇒ vẫn chặn
    kiem2 = GD._sccs({"kiem_truoc": {**kt, "nguy_co": None}, "dem": {"nguy_co": {"bien_co": 24}}})
    assert GD.phan_quyet(kiem2, {"co_truong": True, "xu_ly": gd["xu_ly"]})[0] is False


# ═══════════════════════════════════ hợp đồng SAP
def test_sap4_bien_the_chi_ra_ho_sccs_va_ngoai_pham_vi():
    sap4 = BT.BIEN_THE[SC]["phuong_phap_sap4"]
    assert HD.ho_mo_hinh(sap4) == {"sccs"}
    assert HD.phuong_phap_ngoai_pham_vi(sap4) == []
    ma = {x["ma"] for x in HD.phuong_phap_ngoai_pham_vi(
        sap4 + ". Hiệu chỉnh theo nhóm tuổi; nhiều đợt phơi nhiễm mỗi ca; kết thúc quan sát phụ thuộc biến cố")}
    assert ma == {"sccs_tuoi_mua", "sccs_nhieu_dot", "sccs_ket_thuc_phu_thuoc"}
    # «chuỗi ca» trần (chuỗi ca mô tả) không phải chuỗi ca tự đối chứng
    assert "sccs" not in HD.ho_mo_hinh("Mô tả chuỗi ca bằng tần suất và tỷ lệ")


# ═══════════════════════════════════ bộ sinh giả lập + kịch bản
def test_bo_sinh_ngay_hop_le_va_tim_lai_irr():
    kb = KB_SC
    sc = kb["bien_the"]["sccs"]
    hang = GL.sinh_du_lieu(kb["thiet_ke"], kb["bien_so"], kb["pi"]["G3"], 3000, 20261217, kb["bien_the"])
    assert len(hang) == 3000
    assert all(r["so_ngay_quan_sat"] == 365 for r in hang)
    assert all(sc["e_min"] <= r["ngay_khoi_nsaid"] <= sc["e_max"] and 1 <= r["ngay_xhth"] <= 365 for r in hang)
    kq = M.phan_tich(hang, "so_ngay_quan_sat", "ngay_xhth", "ngay_khoi_nsaid", 0, 29, 30)
    lo, hi = kq["bang"]["nguy_co"]["irr_ci_95"]
    assert lo < 1.84 < hi and lo > 1.0
    lo, hi = kq["bang"]["truoc"]["irr_ci_95"]
    assert lo < 1.0 < hi  # bộ sinh không tạo phơi nhiễm phụ thuộc biến cố


def test_kich_ban_ke_thua_benh_chung_khong_doi_goc():
    goc = _goc()
    assert KB_SC["study"] == goc["study"] and KB_SC["nen_g0_tu"] == "benh_chung"
    assert KB_SC["id_test"] == "cohort_sccs" and "chuỗi ca tự đối chứng" in KB_SC["tieu_de"]
    assert KB_SC["thiet_ke"] == KB_SC["pi"]["G1"]["design"] == "cohort"
    assert KB_SC["pi"]["G1"][BT.KHOA_G1]["ma"] == SC
    assert not {"case_definition", "control_source", "matching_type"} & set(KB_SC["pi"]["G1"])
    assert goc["thiet_ke"] == goc["pi"]["G1"]["design"] == "case_control" and "control_source" in goc["pi"]["G1"]
    assert BT.KHOA_G1 not in goc["pi"]["G1"] and goc["pi"]["G3"]["p0"] == 0.15
    assert KB_SC["pi"]["G3"]["p0"] == round(30 / 365, 4)  # p0 THEO THIẾT KẾ (r = w/T), không phải tỷ lệ ước lượng
    assert {b[0] for b in goc["bien_so"]["bo_bien"]}.isdisjoint({"ngay_xhth", "ngay_khoi_nsaid"})
    hs = KB_SC["ho_so_tron_vong"]
    assert hs["g6"][0]["tham_so"]["loai_dac_thu"] == "sccs"
    assert hs["G2"]["recruitment_mode"] == "RETROSPECTIVE_SECONDARY_DATA" and "registration_registry" not in hs["G2"]
    assert "ý nghĩa thống kê không đồng nghĩa với độ lớn lâm sàng" in hs["dien_giai"]["muc_2"]


def test_bao_cao_13b_14c_record_12_1():
    """Ba mục chuẩn báo cáo lượt trọn vòng 17/12 từng thiếu ở bản thảo: STROBE 2007 13b (lý do ca không vào mẫu — ô
    loại đầu của sơ đồ luồng), 14c (thời gian theo dõi = giai đoạn quan sát, kèm thấp nhất–cao nhất) và RECORD 2015
    6.2/12.1 (kiểm định mã chọn ca, quyền truy cập cơ sở dữ liệu — khai ở `dac_ta_G10`)."""
    import re  # noqa: PLC0415

    import run_g7_auto as G7  # noqa: PLC0415
    import ve_bieu_do as VB  # noqa: PLC0415
    loai = [b for b in VB.MAU_SO_DO_LUONG["sccs"] if b[1] == "loai"]
    assert loai[0][0].startswith("Không tham gia mẫu chuỗi ca tự đối chứng do không có phơi nhiễm")
    assert VB.MAU_SO_DO_LUONG_HOI_CUU["sccs"] is VB.MAU_SO_DO_LUONG_BIEN_THE["sccs"] is VB.MAU_SO_DO_LUONG["sccs"]
    dt = KB_SC["ho_so_tron_vong"]["dac_ta_G10"]
    assert "biên bản nội soi" in dt["routine_code_validation"]
    assert "khử định danh" in dt["routine_database_access"]
    kq = {"n": 188, "n_thong_tin": 188, "cua_so": {"dau": 0, "cuoi": 29, "do_dai": 30},
          "quan_sat_trung_vi": 365.0, "quan_sat_khoang": [212.0, 365.0],
          "kiem_truoc": {"mo_hinh": "phu", "do_dai": 30, "irr": 0.3197, "irr_ci_95": [0.1313, 0.7787], "p": 0.012,
                         "nguy_co": {"irr": 1.5346, "irr_ci_95": [0.9991, 2.3572], "p": 0.051}}}
    ra = "\n".join(G7._khoi_sccs_g6(kq, "sap.R", ""))
    assert re.search(r"thời gian theo dõi|người[\s-]năm", ra, re.IGNORECASE)
    assert "trung vị 365.0 ngày (thấp nhất 212.0, cao nhất 365.0 ngày)" in ra
    assert "IRR cửa sổ nguy cơ trong mô hình có cửa sổ trước phơi nhiễm tách riêng = 1.5346" in ra
    # đề cương thống nhất G10: dòng «Yếu tố nhiễu» là sự thật cấu trúc của thiết kế tự đối chứng, không phải ô chờ
    meta = {"gate_params": {"G1": {"design": "cohort", BT.KHOA_G1: {"ma": SC}}}}
    assert BT.nhieu_g10(meta).startswith("Không hiệu chỉnh hiệp biến giữa người — mỗi ca là đối chứng")


def test_so_pham_vi_do_sccs_tron_vong():
    x = {r["ma"]: r for r in PV.do(BASE)["loai"]}[SC]
    assert x["trang_thai"] == PV.TRON_VONG, x["ly_do"]
    assert x["kich_ban_dat"] == ["cohort_sccs"]
