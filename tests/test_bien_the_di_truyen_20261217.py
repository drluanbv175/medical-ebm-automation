"""Biến thể NGHIÊN CỨU LIÊN QUAN DI TRUYỀN — genetic_association (17/12/2026, phạm vi mọi loại nghiên cứu, loại 12/23).

Sổ phạm vi (`config/pham_vi_loai_nghien_cuu.json`) ghi «nghiên cứu liên quan di truyền» là loại chưa có đường trong
chuỗi G0–G10, mã chuỗi dự kiến bệnh–chứng. Phơi nhiễm là KIỂU GEN — số bản sao alen thứ yếu (0/1/2) — nên phân tích đi
theo kiểu gen chứ không theo alen (Sasieni 1997, PMID 9423247), mô hình chính CỘNG TÍNH định trước ở G1, kèm cân bằng
Hardy–Weinberg ở nhóm chứng bằng kiểm định CHÍNH XÁC (Wigginton 2005, PMID 15789306) và các mục bổ sung của STREGA 2009
(PMID 19189221) ⇒ bộ máy RIÊNG `mo_hinh_lien_quan_di_truyen.py` (logistic Newton–Raphson, thông tin Fisher), họ SAP
«di_truyen». Mỗi test khoá một hành vi:

  · mục sổ: mã chuỗi bệnh–chứng, cỡ mẫu RIÊNG có bộ tính, 9 mục, nguồn đã tra, chuẩn riêng STREGA 2009; bí danh;
    KHÔNG vào tập ICMJE;
  · bộ tính: lực khớp mô phỏng ĐỘC LẬP của kiểm định xu hướng; số ca là số nhỏ nhất đạt lực; n khai thiếu lực ⇒ lỗi;
  · bộ máy: khớp tham chiếu R `glm(binomial)` + HWE chính xác + Cochran–Armitage tính ĐỘC LẬP; kịch bản R của G6 và
    hàm R `di_truyen_logistic` khớp Python (khi có Rscript); từ chối dữ liệu sai;
  · G6: cổng nhận họ «di_truyen» trên dòng thi hành; G6 DỪNG khi thiếu vai ma trận hay khi G1 chưa chốt mô hình cộng
    tính; kiểm giả định (HWE, cộng tính, cỡ ô, người mỗi tham số);
  · hợp đồng SAP: §4 của biến thể chỉ ra họ «di_truyen»; mệnh đề phân tích phụ có mục neo trong kịch bản;
  · G7: khối kết quả có bảng tần số kiểu gen, HWE, ước lượng thô đặt cạnh, mô hình bổ sung; khối STREGA ở Phương pháp;
  · bộ sinh giả lập tìm lại tỷ số chênh; kịch bản kế thừa bệnh–chứng không đổi gốc; sổ phạm vi đo trọn vòng.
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
import hop_dong_sap as HD  # noqa: E402
import mo_hinh_lien_quan_di_truyen as M  # noqa: E402
import pham_vi_nghien_cuu as PV  # noqa: E402
import run_g6_auto as G6  # noqa: E402

DT = "genetic_association"
KB_DT = BTK.kich_ban_kho()["benh_chung_di_truyen"]
RIENG = ["chon_gen_bien_the", "dinh_kieu_gen", "hardy_weinberg", "mo_hinh_di_truyen", "phan_tang_quan_the",
         "suy_luan_kieu_gen", "bao_cao_dau_hay_nhan_rong", "nhieu_so_sanh", "quan_he_ho_hang"]


def _goc() -> dict:
    import gia_lap_dinh_ky as GLD  # noqa: PLC0415

    return GLD.KICH_BAN["benh_chung"]


def _meta(kb: dict) -> dict:
    return {"gate_params": {"G1": {"design": "case_control", BT.KHOA_G1: kb["pi"]["G1"]["bien_the_thiet_ke"]}}}


def _mau_tham_chieu() -> list:
    """600 người (240 ca, 360 chứng) sinh tất định bằng random.Random(1217): kiểu gen 0/1/2 rút theo tần số khác nhau
    giữa hai nhóm (ca nghiêng về alen thứ yếu), tuổi ~ N(70, 8²), giới nhị phân p = 0,55."""
    rd = random.Random(1217)
    q, pc = (0.80, 0.18, 0.02), (0.68, 0.27, 0.05)
    hang = []
    for i in range(600):
        ca = 1 if i < 240 else 0
        hang.append({"nhom": ca, "kieu_gen": rd.choices((0, 1, 2), weights=pc if ca else q)[0],
                     "tuoi": round(rd.gauss(70, 8), 1), "gioi": 1 if rd.random() < 0.55 else 0})
    return hang


# ═══════════════════════════════════ mục sổ biến thể
def test_di_truyen_ma_chuoi_benh_chung_co_bo_tinh_va_sau_muc():
    st = BT.BIEN_THE[DT]
    assert st["ma_chuoi"] == ("case_control",) and st["co_mau"] == "rieng"
    assert DT in CM.BIEN_THE_CO_BO_TINH
    assert [k for k, _ in st["muc"]] == RIENG
    assert {c[2] for c in st["nguon_co_mau"]} == {"11588398", "9423247"}
    assert {c[2] for c in st["nguon_phuong_phap"]} == {"19189221", "15789306", "9423247", "16862161"}
    assert st["danh_gia_sai_lech"][0].startswith("ROBINS-E (PMID 38555664)")
    assert st["thiet_ke_hinh"] == st["mau_so_do_luong"] == "di_truyen"
    # chuẩn RIÊNG: STREGA 2009 là phần mở rộng của STROBE cho nghiên cứu liên quan di truyền
    assert [c[2] for c in st["chuan_bao_cao"]] == ["19189221"]


@pytest.mark.parametrize("pin", ["genetic_association", "di_truyen", "lien_quan_di_truyen", "benh_chung_di_truyen"])
def test_bi_danh_di_truyen(pin):
    assert BT.goi_y_tu_pin(pin) == (DT, "case_control")


def test_di_truyen_khong_vao_tap_icmje():
    """Quan sát: không phân bổ can thiệp ⇒ không phải thử nghiệm lâm sàng theo ICMJE."""
    assert DT not in BT.BIEN_THE_CAN_KHAI_ICMJE and DT not in BT.BIEN_THE_THU_NGHIEM_ICMJE


def test_khoi_kich_ban_dat_va_thieu_muc_thi_bao():
    assert BT.kiem(_meta(KB_DT)) == []
    k = dict(KB_DT["pi"]["G1"]["bien_the_thiet_ke"])
    for khoa in ("hardy_weinberg", "mo_hinh_di_truyen", "suy_luan_kieu_gen"):
        k2 = {x: v for x, v in k.items() if x != khoa}
        loi = BT.kiem({"gate_params": {"G1": {"design": "case_control", BT.KHOA_G1: k2}}})
        assert any(f"thiếu «{khoa}»" in x for x in loi), (khoa, loi)


# ═══════════════════════════════════ bộ tính cỡ mẫu (Slager & Schaid 2001; Sasieni 1997)
def _luc_mo_phong(n_ca: int, maf: float, orr: float, k: float, so_lan: int, hat: int) -> float:
    """Lực ĐỘC LẬP của kiểm định xu hướng Cochran–Armitage: mỗi lần rút n_ca ca và k·n_ca chứng từ phân phối kiểu gen
    của từng nhóm (chứng theo Hardy–Weinberg, ca theo pᵢ ∝ qᵢ·OR^xᵢ), rồi tính U²/Var₀ với Var₀ của bảng biên quan
    sát — cài đặt khác hẳn công thức tiệm cận của bộ tính."""
    np = pytest.importorskip("numpy")
    rng = np.random.default_rng(hat)
    q = np.array([(1 - maf) ** 2, 2 * maf * (1 - maf), maf ** 2])
    w = q * np.array([orr ** x for x in (0, 1, 2)])
    p_ca = w / w.sum()
    n_ch = int(round(k * n_ca))
    a = rng.multinomial(n_ca, p_ca, size=so_lan).astype(float)
    b = rng.multinomial(n_ch, q, size=so_lan).astype(float)
    ni, ai = a + b, a
    x = np.array([0.0, 1.0, 2.0])
    nn, rr = ni.sum(1), ai.sum(1)
    u = (x * (ai - ni * (rr / nn)[:, None])).sum(1)
    v = rr * (nn - rr) / nn ** 3 * (nn * (x ** 2 * ni).sum(1) - ((x * ni).sum(1)) ** 2)
    return float(np.mean(u * u / v > 3.8414588206941245))


def test_luc_khop_mo_phong_doc_lap():
    kq = CM.co_mau_di_truyen(0.25, 1.5, 1.0, 0.0, 0.05, 0.80)
    assert kq["luc"] == pytest.approx(_luc_mo_phong(kq["n_ca"], 0.25, 1.5, 1.0, 6000, 20261217), abs=0.025)
    # alen BẢO VỆ cùng độ lớn log KHÔNG đối xứng: phân phối kiểu gen của nhóm ca đổi theo OR nên phương sai dưới giả
    # thuyết đối khác ⇒ cần nhiều ca hơn; lực của số ca đó vẫn khớp mô phỏng độc lập
    kq2 = CM.co_mau_di_truyen(0.25, 1 / 1.5, 1.0, 0.0, 0.05, 0.80)
    assert kq2["n_ca"] > kq["n_ca"]
    assert kq2["luc"] == pytest.approx(_luc_mo_phong(kq2["n_ca"], 0.25, 1 / 1.5, 1.0, 6000, 2026), abs=0.025)


def test_so_ca_la_so_nho_nhat_dat_luc():
    kq = CM.co_mau_di_truyen(0.068, 1.74, 2.0, 0.0, 0.05, 0.90)
    assert (kq["n_ca"], kq["n_chung"], kq["n"]) == (320, 640, 960)
    assert kq["luc"] >= 0.90 > CM.luc_di_truyen(319, 0.068, 1.74, 2.0, 0.0, 0.05)
    # alen càng hiếm càng cần nhiều ca; thêm chứng mỗi ca thì cần ít ca hơn
    assert CM.co_mau_di_truyen(0.02, 1.74, 2.0, 0.0, 0.05, 0.90)["n_ca"] > kq["n_ca"]
    assert CM.co_mau_di_truyen(0.068, 1.74, 4.0, 0.0, 0.05, 0.90)["n_ca"] < kq["n_ca"]
    for sai in ({"maf": 0.0}, {"maf": 1.0}, {"orr": 1.0}, {"k": 0}, {"f": 1.5}, {"luc": 1.0}):
        ts = {"maf": 0.068, "orr": 1.74, "k": 2.0, "f": 0.0, "alpha": 0.05, "luc": 0.90} | sai
        with pytest.raises(ValueError):
            CM.co_mau_di_truyen(ts["maf"], ts["orr"], ts["k"], ts["f"], ts["alpha"], ts["luc"])
    cm = KB_DT["pi"]["G1"]["bien_the_thiet_ke"]["co_mau"]
    assert BT._kiem_bo_tinh(DT, cm) == []
    assert KB_DT["pi"]["G3"]["confirmed_n"] == cm["tham_so"]["n"] == 960
    assert CM.tinh(DT, dict(cm["tham_so"]))["loi"] == []
    assert CM.tinh(DT, dict(cm["tham_so"]))["can_co"] == ["320 ca", "640 chứng"]
    # đề cương nộp chép nguồn bộ tính thành trích dẫn [n] ở đoạn cỡ mẫu — vắng PMID ⇒ K17 STROBE 10 «tham số có nguồn»
    nt = CM.n_toi_thieu(DT, dict(cm["tham_so"]), luc=0.90, alpha=0.05)
    assert nt["nguon"] == "Slager & Schaid 2001, PMID 11588398; Sasieni 1997, PMID 9423247" and nt["n"] == 960
    loi = CM.tinh(DT, dict(cm["tham_so"]) | {"n": 600})["loi"]
    assert loi and "cần ≥ 320 ca và 640 chứng" in loi[0]


def test_do_nhay_he_so_nhan_tren_thang_log_khong_vo_khoa():
    """17/12/2026: `n_toi_thieu` sập KeyError vì loại chưa khai `_KHOA_HIEU_UNG`; và OR phải nhân trên thang LOG —
    nhân thẳng OR × 0,8 kéo OR = 1,74 xuống dưới 1 (đổi CHIỀU liên quan) chứ không phải «hiệu ứng nhỏ hơn»."""
    ts = {"or_moi_alen": 1.74, "maf_chung": 0.068, "ty_le_chung": 2.0, "hwe_f": 0.0}
    goc = CM.n_toi_thieu(DT, dict(ts), he_so=1.0, luc=0.90, alpha=0.05)
    assert (goc["loi"], goc["n"]) == ([], 960)
    nho = CM.n_toi_thieu(DT, dict(ts), he_so=0.8, luc=0.90, alpha=0.05)
    lon = CM.n_toi_thieu(DT, dict(ts), he_so=1.25, luc=0.90, alpha=0.05)
    assert nho["loi"] == lon["loi"] == []
    # hiệu ứng nhỏ hơn ⇒ cần nhiều người hơn; lớn hơn ⇒ ít người hơn (chiều liên quan giữ nguyên)
    assert nho["n"] > goc["n"] > lon["n"]
    assert nho["n"] == CM.co_mau_di_truyen(0.068, 1.74 ** 0.8, 2.0, 0.0, 0.05, 0.90)["n"]
    assert CM._KHOA_HIEU_UNG[DT] == "or_moi_alen" and CM._KHOA_SO_KHAI[DT] == "n"


# ═══════════════════════════════════ bộ máy
#: Tham chiếu tính 17/12/2026 bằng R 4.6.2 trên `_mau_tham_chieu()` (epsilon 1e-14): `glm(nhom ~ kieu_gen + tuoi +
#: gioi, binomial)`, mô hình thô `glm(nhom ~ kieu_gen)`, mô hình trội/lặn trên chỉ báo, `factor(kieu_gen)` cho 2 bậc tự
#: do, HWE chính xác cài ĐỘC LẬP theo Wigginton 2005 (tổng xác suất cấu hình dị hợp), Cochran–Armitage U²/Var₀ trên
#: bảng kiểu gen. Cài đặt độc lập với bộ máy Python (Newton–Raphson + thông tin Fisher).
THAM_CHIEU_R = {
    "b_hang_so_uoc": -0.011204972001, "b_kieu_gen_uoc": 0.328628979764, "b_tuoi_uoc": -0.008826375742,
    "b_gioi_uoc": 0.246203095524, "b_hang_so_se": 0.739032470111, "b_kieu_gen_se": 0.164226903663,
    "b_tuoi_se": 0.010454514490, "b_gioi_se": 0.168800033044, "tho_b_kieu_gen_uoc": 0.343906347870,
    "tho_b_kieu_gen_se": 0.163548709467, "troi_b_uoc": 0.328212324727, "troi_b_se": 0.195488558977,
    "lan_b_uoc": 0.850031783327, "lan_b_se": 0.492825832528, "g2_b_di_hop_uoc": 0.244277996841,
    "g2_b_di_hop_se": 0.206647724288, "g2_b_dong_hop_uoc": 0.903043592603, "g2_b_dong_hop_se": 0.494860095346,
    "g2_lr": 4.460136377255, "ll": -400.217290991873, "hwe_p": 0.198290094708, "xh_chi": 4.479636029573,
    "maf_ca": 0.158333333333, "maf_chung": 0.113888888889, "n": 600, "n_ca": 240, "n_chung": 360}
#: log hợp lý của mô hình CHỈ hiệp biến (tuổi, giới) — mẫu số của kiểm định tỷ số khả dĩ 2 bậc tự do
LL_HIEP_BIEN_R = -402.217671189053


def test_bo_may_khop_tham_chieu_r_glm_binomial():
    kq = M.phan_tich(_mau_tham_chieu(), "nhom", "kieu_gen", ["tuoi", "gioi"])
    so = M.so_doi_chieu(kq)
    assert set(M.ten_khoa_doi_chieu({"covariates": ["tuoi", "gioi"]})) <= set(so)
    for k, v in THAM_CHIEU_R.items():
        assert so[k] == pytest.approx(v, abs=1e-8), k
    assert kq["ll_hang_so"] is not None and kq["ll"] == pytest.approx(THAM_CHIEU_R["ll"], abs=1e-8)
    assert kq["mo_hinh_khac"]["kieu_gen_2df"]["ll"] - LL_HIEP_BIEN_R == pytest.approx(THAM_CHIEU_R["g2_lr"] / 2,
                                                                                     abs=1e-8)
    # tỷ số chênh mỗi bản sao alen = exp(β) và KTC Wald trên thang log; thang tỷ số
    orr = kq["or_moi_alen"]
    assert orr["uoc"] == pytest.approx(math.exp(THAM_CHIEU_R["b_kieu_gen_uoc"]), rel=1e-9)
    assert orr["ci_95"] == pytest.approx([math.exp(THAM_CHIEU_R["b_kieu_gen_uoc"]
                                                   + s * 1.959963984540054 * THAM_CHIEU_R["b_kieu_gen_se"])
                                          for s in (-1, 1)], rel=1e-8)
    # ước lượng thô (STROBE 16a) và tần số kiểu gen theo nhóm (STREGA 13a)
    assert kq["tho"]["or"]["uoc"] == pytest.approx(math.exp(THAM_CHIEU_R["tho_b_kieu_gen_uoc"]), rel=1e-9)
    assert sum(kq["dem_kieu_gen"]["ca"].values()) == 240 and sum(kq["dem_kieu_gen"]["chung"].values()) == 360
    # HWE chính xác, không dùng χ²: hai trị khác nhau nhưng cùng kết luận ở mẫu này
    hwe = kq["hwe_chung"]
    assert hwe["p_chinh_xac"] == pytest.approx(THAM_CHIEU_R["hwe_p"], abs=1e-9)
    assert hwe["p_chinh_xac"] != hwe["p_chi_binh_phuong"]
    assert kq["canh_bao"] == [] and "mất cân bằng liên kết" in kq["luu_y"]
    # câu phương pháp đi thẳng vào bản thảo G7 — không viết «α = …» (G7-AUTO-06)
    assert "α" not in kq["phuong_phap"] and ", hiệu chỉnh `tuoi`, `gioi`;" in kq["phuong_phap"]
    # không hiệp biến ⇒ ước lượng chính đã là ước lượng thô
    assert M.phan_tich(_mau_tham_chieu(), "nhom", "kieu_gen")["tho"] is None
    assert not any(k.startswith("tho_") for k in M.ten_khoa_doi_chieu({}))
    # SPSS chỉ chạy logistic (cộng tính + 2 bậc tự do), không chạy HWE/xu hướng/mô hình trội–lặn
    sp = set(M.khoa_spss(so))
    assert {"b_kieu_gen_uoc", "g2_b_di_hop_uoc"} <= sp
    assert not (sp & {"hwe_p", "xh_chi", "troi_b_uoc", "lan_b_uoc", "tho_b_kieu_gen_uoc"})


def test_hwe_chinh_xac_khop_cong_thuc_tren_bang_nho():
    """Trên bảng nhỏ (alen thứ yếu hiếm) kiểm định chính xác KHÁC χ² rõ rệt — đó là lý do STREGA 2009 mục 12f và
    Wigginton 2005 đòi kiểm định chính xác. Tính lại bằng tổng xác suất cấu hình, độc lập với bộ máy."""
    hang = [{"nhom": 0, "kieu_gen": g} for g in ([0] * 90 + [1] * 8 + [2] * 2)]
    hang += [{"nhom": 1, "kieu_gen": g} for g in ([0] * 45 + [1] * 4 + [2] * 1)]
    kq = M.phan_tich(hang, "nhom", "kieu_gen")
    n0, n1, n2 = 90, 8, 2
    n = n0 + n1 + n2
    n_alen = 2 * n2 + n1

    def p_cau_hinh(h: int) -> float:
        n_aa = (n_alen - h) // 2
        n_bb = n - n_aa - h
        if h < 0 or n_aa < 0 or n_bb < 0 or (n_alen - h) % 2:
            return 0.0
        return math.exp(math.lgamma(n + 1) - math.lgamma(n_aa + 1) - math.lgamma(h + 1) - math.lgamma(n_bb + 1)
                        + h * math.log(2) + math.lgamma(n_alen + 1) + math.lgamma(2 * n - n_alen + 1)
                        - math.lgamma(2 * n + 1))

    muc = p_cau_hinh(n1) * (1 + 1e-9)
    mong = sum(p for h in range(n_alen % 2, min(n_alen, 2 * n - n_alen) + 1, 2) if (p := p_cau_hinh(h)) <= muc)
    assert kq["hwe_chung"]["p_chinh_xac"] == pytest.approx(mong, abs=1e-12)
    # χ² lệch so với kiểm định chính xác khi ô đồng hợp thứ yếu chỉ 2 người (lý do STREGA 12f đòi kiểm chính xác):
    # ở bảng này χ² cho p CAO hơn ⇒ dùng χ² sẽ bỏ sót lệch Hardy–Weinberg mà kiểm định chính xác bắt được
    assert kq["hwe_chung"]["p_chi_binh_phuong"] > mong * 1.05
    assert mong < 0.05  # chốt của bộ máy đọc p CHÍNH XÁC


@pytest.mark.skipif(shutil.which("Rscript") is None, reason="cần Rscript")
def test_kiem_cheo_r_khop_so_doi_chieu(tmp_path):
    """Kịch bản R kiểm chéo của G6 (`phan_tich_thiet_ke_dac_thu.kich_ban_r`, loại di_truyen) chạy THẬT: mọi khoá đối
    chiếu khớp bộ máy Python."""
    import phan_tich_thiet_ke_dac_thu as PTD  # noqa: PLC0415

    mau = _mau_tham_chieu()
    with (tmp_path / "d.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(mau[0]))
        w.writeheader()
        w.writerows(mau)
    ts = {"nhom": "nhom", "kieu_gen": "kieu_gen", "covariates": ["tuoi", "gioi"]}
    (tmp_path / "r.R").write_text(PTD.kich_ban_r("di_truyen", ts, tmp_path / "d.csv", tmp_path / "r.txt"),
                                  encoding="utf-8", newline="\n")
    subprocess.run(["Rscript", str(tmp_path / "r.R")], capture_output=True, text=True, check=True)
    r = dict(x.split("=", 1) for x in (tmp_path / "r.txt").read_text(encoding="utf-8").split())
    py = M.so_doi_chieu(M.phan_tich(mau, "nhom", "kieu_gen", ["tuoi", "gioi"]))
    assert set(M.ten_khoa_doi_chieu(ts)) <= set(r)
    for k in M.ten_khoa_doi_chieu(ts):
        assert float(r[k]) == pytest.approx(py[k], rel=1e-5, abs=1e-8), k


@pytest.mark.skipif(shutil.which("Rscript") is None, reason="cần Rscript")
def test_ham_r_g6_khop_python(tmp_path):
    """Hàm R G6 chép vào 00_setup.R (`di_truyen_logistic`) cho OR mỗi bản sao alen, KTC, ước lượng thô, xu hướng và mô
    hình 2 bậc tự do như bộ máy."""
    mau = _mau_tham_chieu()
    with (tmp_path / "d.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(mau[0]))
        w.writeheader()
        w.writerows(mau)
    ma_r = G6.HAM_R_DI_TRUYEN + (
        f'df <- read.csv("{(tmp_path / "d.csv").as_posix()}")\n'
        'k <- suppressWarnings(di_truyen_logistic(df, "nhom", "kieu_gen", c("tuoi", "gioi")))\n'
        'cat(k$n, sprintf("%.10f", c(k$or, k$ci, k$or_tho, k$chi_xu_huong, k$lr_2df)), "\\n")\n')
    (tmp_path / "r.R").write_text(ma_r, encoding="utf-8", newline="\n")
    ra = subprocess.run(["Rscript", str(tmp_path / "r.R")], capture_output=True, text=True, check=True).stdout.split()
    py = M.phan_tich(mau, "nhom", "kieu_gen", ["tuoi", "gioi"])
    assert int(ra[0]) == py["n"]
    mong = [py["or_moi_alen"]["uoc"], *py["or_moi_alen"]["ci_95"], py["tho"]["or"]["uoc"],
            py["xu_huong"]["chi_binh_phuong"], py["mo_hinh_khac"]["kieu_gen_2df"]["lr"]]
    assert [float(x) for x in ra[1:]] == pytest.approx(mong, rel=1e-6)


def test_bo_may_tu_choi_du_lieu_sai():
    mau = _mau_tham_chieu()
    for sai, khop in (({"kieu_gen": 3}, "số bản sao alen thứ yếu 0, 1 hoặc 2"), ({"kieu_gen": "abc"}, "không phải số"),
                      ({"nhom": 2}, r"0 \(chứng\) hoặc 1 \(ca\)"), ({"tuoi": "x"}, "không phải số")):
        with pytest.raises(M.TuChoi, match=khop):
            M.phan_tich([*mau[:-1], {**mau[-1], **sai}], "nhom", "kieu_gen", ["tuoi", "gioi"])
    with pytest.raises(M.TuChoi, match="vai trùng"):
        M.phan_tich(mau, "nhom", "kieu_gen", ["kieu_gen"])
    with pytest.raises(M.TuChoi, match="khoá dành riêng"):
        M.phan_tich([{**r, "di_hop": r["gioi"]} for r in mau], "nhom", "kieu_gen", ["di_hop"])
    with pytest.raises(M.TuChoi, match="thiếu một nhóm"):
        M.phan_tich([{**r, "nhom": 1} for r in mau], "nhom", "kieu_gen")
    with pytest.raises(M.TuChoi, match="ĐƠN HÌNH"):
        M.phan_tich([{**r, "kieu_gen": 0} for r in mau], "nhom", "kieu_gen")
    with pytest.raises(M.TuChoi, match="người cho"):
        M.phan_tich(mau[:3], "nhom", "kieu_gen")


# ═══════════════════════════════════ G6
def _v(**ghi_de) -> dict:
    v = {"outcome": "nhom_ca", "exposure": "kieu_gen", "covariates": ["tuoi", "gioi"],
         "vai_tro_ma_tran": {"ket_cuc": "nhom_ca", "phoi_nhiem": "kieu_gen"},
         "all_vars": ["nhom_ca", "kieu_gen", "tuoi", "gioi", "dan_toc_kinh"], "di_truyen": True}
    v.update(ghi_de)
    return v


def test_cong_g6_nhan_ho_di_truyen_tren_dong_thi_hanh():
    v = _v(dt_kieu_gen="kieu_gen")
    s03 = G6.bat_dong_thi_hanh(G6._r03_di_truyen_with_vars(v))
    assert Q._ho_mo_hinh_script("\n".join(Q._dong_thi_hanh(s03))) == ["di_truyen"]
    assert G6.ham_r_setup(v) is G6.HAM_R_DI_TRUYEN
    assert "di_truyen" in Q._HO_DAC_THU["di_truyen"]
    # glm binomial trần trên một biến nhị phân KHÔNG được nhận là họ «di_truyen»
    assert "di_truyen" not in Q._ho_mo_hinh_script("m <- glm(y ~ x, data = df, family = binomial())")


def test_g6_ap_di_truyen_doi_mo_hinh_cong_tinh_chot_o_g1():
    meta = _meta(KB_DT)
    v = _v()
    assert G6.ap_di_truyen(v, meta) is None and v["dt_kieu_gen"] == "kieu_gen"
    vt = {k: x for k, x in _v()["vai_tro_ma_tran"].items() if k != "phoi_nhiem"}
    assert "kiểu gen" in G6.ap_di_truyen(_v(vai_tro_ma_tran=vt, exposure=None), meta)
    assert "KHÔNG có trong từ điển G5" in G6.ap_di_truyen(_v(all_vars=["nhom_ca"]), meta)
    # G1 chưa chốt mô hình CỘNG TÍNH ⇒ G6 không được tự chọn sau khi thấy bảng kiểu gen (STREGA 12a; Sasieni 1997)
    bt0 = dict(meta["gate_params"]["G1"][BT.KHOA_G1])
    bt0["mo_hinh_di_truyen"] = "Chọn mô hình hợp dữ liệu nhất sau khi xem bảng kiểu gen"
    lly = G6.ap_di_truyen(_v(), {"gate_params": {"G1": {"bien_the_thiet_ke": bt0}}})
    assert lly and "CỘNG TÍNH" in lly
    assert "CỘNG TÍNH" in (G6.ap_di_truyen(_v(), {"gate_params": {"G1": {}}}) or "")


def _kiem_gd(dt: dict) -> dict:
    return {x["kiem"]: x for x in GD._di_truyen(dt)}


def test_gia_dinh_hwe_cong_tinh_o_kieu_gen_va_nguoi_moi_tham_so():
    k = _kiem_gd(M.phan_tich(_mau_tham_chieu(), "nhom", "kieu_gen", ["tuoi", "gioi"]))
    assert k["hardy_weinberg"]["ket_qua"] == "dat" and "p = 0,1983" in k["hardy_weinberg"]["gia_tri"]
    assert k["mo_hinh_di_truyen"]["ket_qua"] == "dat"
    assert k["o_kieu_gen"]["ket_qua"] == "dat" and k["nguoi_moi_tham_so"]["ket_qua"] == "thong_tin"
    # HWE lệch mạnh ở nhóm chứng ⇒ vi phạm (lỗi định kiểu gen hoặc phân tầng — STREGA 12f)
    hang = [{"nhom": 0, "kieu_gen": g} for g in ([0] * 55 + [1] * 5 + [2] * 40)]
    hang += [{"nhom": 1, "kieu_gen": g} for g in ([0] * 30 + [1] * 10 + [2] * 10)]
    k2 = _kiem_gd(M.phan_tich(hang, "nhom", "kieu_gen"))
    assert k2["hardy_weinberg"]["ket_qua"] == "vi_pham"
    # ô kiểu gen × nhóm dưới 5 người ⇒ cảnh báo thông tin (KTC mô hình lặn rộng)
    hiem = [{"nhom": 0, "kieu_gen": g} for g in ([0] * 180 + [1] * 18 + [2] * 2)]
    hiem += [{"nhom": 1, "kieu_gen": g} for g in ([0] * 120 + [1] * 18 + [2] * 2)]
    assert _kiem_gd(M.phan_tich(hiem, "nhom", "kieu_gen"))["o_kieu_gen"]["ket_qua"] == "thong_tin"
    assert _kiem_gd({})["hardy_weinberg"]["ket_qua"] == "chua_do"


# ═══════════════════════════════════ hợp đồng SAP
def test_sap4_bien_the_chi_ra_ho_di_truyen_va_menh_de_phu_co_neo():
    sap4 = BT.BIEN_THE[DT]["phuong_phap_sap4"]
    assert HD.ho_mo_hinh(sap4) == {"di_truyen"}
    assert HD.phuong_phap_ngoai_pham_vi(sap4) == []
    # mệnh đề phân tích phụ viết trong câu §4 phải có mục đặc tả neo đúng mệnh đề (chay_sap_g6.kiem_phu_sap)
    menh_de = [m for _s, m in HD.menh_de_phan_tich_phu("### §4 Phương pháp\n" + sap4 + "\n")]
    assert menh_de and any("ước lượng thô" in m for m in menh_de)
    neo = {x["id"]: x.get("sap_neo") for x in KB_DT["ho_so_tron_vong"]["g6"]}
    assert neo["PP_tho"] in sap4
    for m in menh_de:
        assert any(n and n.casefold() in m.casefold() for n in neo.values()), m


# ═══════════════════════════════════ G7
def test_g7_khoi_ket_qua_tan_so_kieu_gen_hwe_va_mo_hinh_bo_sung():
    import run_g7_auto as G7  # noqa: PLC0415

    kq = M.phan_tich(_mau_tham_chieu(), "nhom", "kieu_gen", ["tuoi", "gioi"])
    ra = "\n".join(G7._khoi_di_truyen_g6(kq, "sap.R", ""))
    assert "600 người có kiểu gen đọc được (240 ca, 360 chứng), 4 tham số hồi quy" in ra
    assert "| Dị hợp (1 bản sao alen thứ yếu) | 54 | 68 |" in ra and "Tần số alen thứ yếu" in ra
    assert "Hardy–Weinberg ở nhóm CHỨNG (kiểm định chính xác" in ra
    assert "Cochran–Armitage" in ra and "mô hình trội" in ra and "mô hình lặn" in ra
    assert "α" not in ra.replace("α của", "")
    # STROBE 2007 mục 16a: biến đã hiệu chỉnh nêu ở dòng ước lượng chính, ước lượng thô đặt cạnh
    assert "hiệu chỉnh theo `tuoi`, `gioi`" in ra and "Ước lượng thô (chỉ kiểu gen" in ra
    ra0 = "\n".join(G7._khoi_di_truyen_g6(M.phan_tich(_mau_tham_chieu(), "nhom", "kieu_gen"), "s.R", ""))
    assert "Ước lượng thô" not in ra0 and "không hiệp biến" in ra0


def test_g7_khoi_di_truyen_strega_va_gioi_han_mot_bien_the():
    import run_g7_auto as G7  # noqa: PLC0415

    kh = G7._khoi_di_truyen_g7(_meta(KB_DT))
    pp, bl = "\n".join(kh["phuong_phap_3"]), "\n".join(kh["ban_luan_han_che"])
    assert "STREGA 2009 mục 8b" in pp and "mục 12f" in pp and "mục 12g" in pp
    assert "dữ liệu cá nhân nhạy cảm" in pp
    assert "mất cân bằng liên kết" in bl and "phân tầng quần thể" in bl
    # STROBE 2007 mục 19: hạn chế phải kèm CHIỀU của sai lệch
    assert "về phía giá trị không" in bl or "ước lượng thấp" in bl
    # biến thể khác ⇒ rỗng
    khac = G7._khoi_di_truyen_g7({"gate_params": {"G1": {"design": "case_control", BT.KHOA_G1: {"ma": "ecological"}}}})
    assert khac == {"phuong_phap_3": [], "ban_luan_han_che": [], "ket_qua": []}


# ═══════════════════════════════════ kịch bản giả lập & sổ phạm vi
def test_bo_sinh_kieu_gen_tim_lai_ty_so_chenh():
    """Bộ sinh của giả lập trọn vòng (`gia_lap_tron_vong._sinh_di_truyen` qua khai `bien_the.di_truyen`) rút kiểu gen
    theo tần số khác nhau giữa hai nhóm; ước lượng lại trên 20 000 người phải tìm lại OR mỗi bản sao alen đã khai."""
    import gia_lap_tron_vong as GL  # noqa: PLC0415

    bt = dict(KB_DT["bien_the"]["di_truyen"])
    rows = [{"nhom_ca": "1" if i % 3 == 0 else "0"} for i in range(20000)]
    GL._sinh_di_truyen(rows, bt, random.Random(2026))
    assert {r["kieu_gen"] for r in rows} <= {0, 1, 2}
    assert {r["dan_toc_kinh"] for r in rows} == {0, 1}
    hang = [{"nhom": int(r["nhom_ca"]), "kieu_gen": r["kieu_gen"]} for r in rows]
    uoc = M.phan_tich(hang, "nhom", "kieu_gen")["or_moi_alen"]["uoc"]
    assert uoc == pytest.approx(float(bt["or_moi_alen"]), rel=0.20)
    # dân tộc rút ĐỘC LẬP với nhóm ⇒ tỷ lệ người Kinh hai nhóm xấp xỉ nhau
    ca = [r for r in rows if r["nhom_ca"] == "1"]
    ch = [r for r in rows if r["nhom_ca"] == "0"]
    p_ca = sum(r["dan_toc_kinh"] for r in ca) / len(ca)
    p_ch = sum(r["dan_toc_kinh"] for r in ch) / len(ch)
    assert p_ca == pytest.approx(p_ch, abs=0.03) and p_ca == pytest.approx(float(bt["ty_le_kinh"]), abs=0.03)


def test_kich_ban_ke_thua_benh_chung_khong_doi_goc():
    goc = _goc()
    assert KB_DT["nen_g0_tu"] == "benh_chung" and KB_DT["id_test"] == "case_control_di_truyen"
    assert "di truyền" in KB_DT["tieu_de"].lower()
    assert KB_DT["thiet_ke"] == KB_DT["pi"]["G1"]["design"] == "case_control"
    assert KB_DT["pi"]["G1"][BT.KHOA_G1]["ma"] == DT
    assert goc["thiet_ke"] == goc["pi"]["G1"]["design"] == "case_control" and BT.KHOA_G1 not in goc["pi"]["G1"]
    assert "confirmed_n" not in goc["pi"]["G3"] or goc["pi"]["G3"]["confirmed_n"] != 960
    assert {b[0] for b in goc["bien_so"]["bo_bien"]}.isdisjoint({"kieu_gen", "dan_toc_kinh"})
    hs = KB_DT["ho_so_tron_vong"]
    assert hs["g6"][0]["tham_so"]["loai_dac_thu"] == "di_truyen"
    # thu MỚI từ người tham gia ⇒ G2 tuyển mới tiến cứu + ICF (nhất quán xuyên cổng TK-02)
    assert hs["G2"]["recruitment_mode"] == "PROSPECTIVE_NEW_PARTICIPANTS"
    g1 = KB_DT["pi"]["G1"]
    assert "Thu mới" in g1["data_collection_method"] and "lấy 2 mL máu" in g1["data_collection_method"]
    # sổ rủi ro phủ khâu phân tích và khâu sai lệch (G1-AUTO-08)
    import so_rui_ro as RR  # noqa: PLC0415

    assert RR.khau_g1_con_thieu(g1["risk_register"]) == []
    # STROBE 2007 mục 12d: ghép theo TẦN SUẤT ⇒ hiệu chỉnh biến ghép, không phân tích theo cặp
    assert "hiệu chỉnh theo các biến ghép" in "\n".join(str(x) for x in hs["tra_loi_G4"])
    dg = hs["dien_giai"]
    # STROBE 2007 mục 19 (hướng sai lệch) ở mục 4; mục 5 không được khuyến cáo xét nghiệm gen khi chưa có bằng chứng
    assert "Hướng của sai lệch" in dg["muc_4"] and "về phía giá trị không" in dg["muc_4"]
    assert "chưa đủ để khuyến cáo xét nghiệm kiểu gen" in dg["muc_5"]


def test_so_do_luong_va_nhieu_g10():
    import ve_bieu_do as VB  # noqa: PLC0415

    hop = VB.MAU_SO_DO_LUONG["di_truyen"]
    assert VB.MAU_SO_DO_LUONG_HOI_CUU["di_truyen"] is VB.MAU_SO_DO_LUONG_BIEN_THE["di_truyen"] is hop
    assert any("kiểu gen" in h[0].lower() for h in hop)  # STREGA 13a: số người định kiểu gen thành công
    meta = {"gate_params": {"G1": {"design": "case_control", BT.KHOA_G1: {"ma": DT}}}}
    assert "logistic cộng tính" in BT.nhieu_g10(meta)
    assert BT.tuong_tac_sap7(meta).startswith("Không áp dụng — ")


def test_so_pham_vi_do_di_truyen_tron_vong():
    x = {r["ma"]: r for r in PV.do(BASE)["loai"]}[DT]
    assert x["trang_thai"] == PV.TRON_VONG, x["ly_do"]
    assert x["kich_ban_dat"] == ["case_control_di_truyen"]


# ═══════════════════════════════════ chốt bổ sung sau kiểm đột biến (17/12/2026)
def _hwe_doc_lap(n_aa: int, n_ab: int, n_bb: int) -> float:
    """p hai phía của kiểm định chính xác Hardy–Weinberg tính ĐỘC LẬP: liệt kê mọi số dị hợp có thể với số alen cố
    định, xác suất theo công thức đóng (Wigginton 2005, công thức 1), cộng các cấu hình có xác suất ≤ cấu hình quan
    sát."""
    n, n_b = n_aa + n_ab + n_bb, n_ab + 2 * n_bb
    n_a = 2 * n - n_b

    def lp(h: int) -> float:
        aa, bb = (n_a - h) // 2, (n_b - h) // 2
        return (math.lgamma(n + 1) - math.lgamma(aa + 1) - math.lgamma(h + 1) - math.lgamma(bb + 1) + h * math.log(2)
                + math.lgamma(n_a + 1) + math.lgamma(n_b + 1) - math.lgamma(2 * n + 1))

    ds = {h: math.exp(lp(h)) for h in range(n_b % 2, min(n_a, n_b) + 1, 2)}
    return sum(v for v in ds.values() if v <= ds[n_ab] * (1 + 1e-9))


def test_hwe_doi_xung_hai_alen_va_bang_khong_hop_le():
    # alen «thứ yếu» theo cột có thể là alen PHỔ BIẾN (bảng 3/10/40): p không đổi khi đảo hai đồng hợp
    for bang in ((3, 10, 40), (40, 10, 3), (90, 8, 2), (2, 8, 90), (0, 0, 7)):
        assert M.hwe_chinh_xac(*bang)["p_chinh_xac"] == pytest.approx(_hwe_doc_lap(*bang), rel=1e-9), bang
    # bảng không thể có (đếm âm) ⇒ từ chối, không trả p
    with pytest.raises(M.TuChoi, match="không nhất quán"):
        M.hwe_chinh_xac(-1, 3, 0)


def test_xu_huong_mot_kieu_gen_khong_ra_chi_binh_phuong():
    kq = M.xu_huong_armitage({"ca": {"0": 5, "1": 0, "2": 0}, "chung": {"0": 7, "1": 0, "2": 0}})
    assert kq["var_0"] == 0 and kq["chi_binh_phuong"] is None and kq["p"] is None


def test_logistic_tach_hoan_toan_va_khong_hoi_tu(monkeypatch):
    hang = [{"nhom": 0, "kieu_gen": 0}] * 40 + [{"nhom": 1, "kieu_gen": g} for g in [1] * 25 + [2] * 5]
    with pytest.raises(M.TuChoi, match="hệ số phân kỳ"):
        M.phan_tich(hang, "nhom", "kieu_gen")
    np_ = pytest.importorskip("numpy")

    class _Np:
        """numpy thật, trừ `linalg.solve` trả bước hằng 10⁻³: hệ số trôi chậm (không phân kỳ) nhưng không hội tụ."""

        def __getattr__(self, k):
            return getattr(np_, k)

        class linalg:  # noqa: N801 — bắt chước không gian tên numpy.linalg
            LinAlgError = np_.linalg.LinAlgError
            inv = staticmethod(np_.linalg.inv)
            matrix_rank = staticmethod(np_.linalg.matrix_rank)

            @staticmethod
            def solve(a, b):
                return np_.full(a.shape[0], 1e-3)

    X = np_.column_stack([np_.ones(6), np_.array([0, 1, 2, 0, 1, 2], float)])
    monkeypatch.setattr(M, "_np", lambda: _Np())
    with pytest.raises(M.TuChoi, match="không hội tụ"):
        M.khop_logistic(X, np_.array([0, 1, 1, 0, 0, 1], float))


def test_wright_va_so_chung_lam_tron_len():
    q = CM.tan_so_kieu_gen_chung(0.2, 0.1)  # F ≠ 0: q₂ = f² + F·f(1 − f), q₁ = 2f(1 − f)(1 − F)
    assert q == pytest.approx((0.8 ** 2 + 0.016, 2 * 0.2 * 0.8 * 0.9, 0.2 ** 2 + 0.016)) and sum(q) == pytest.approx(1)
    kq = CM.co_mau_di_truyen(0.068, 1.74, 2.5, 0.0, 0.05, 0.90)
    assert (kq["n_ca"], kq["n_chung"]) == (297, 743)  # 2,5 × 297 = 742,5 ⇒ làm tròn LÊN


def test_khai_bien_the_chuan_va_muc_phoi_nhiem():
    bt = BT.BIEN_THE[DT]
    assert [c[0] for c in bt["chuan_bao_cao"]] == ["STREGA 2009"]
    assert bt["muc_tai_phoi_nhiem"] == ("chon_gen_bien_the", "dinh_kieu_gen")
    import tieu_chi_chuan_de_cuong as TCC  # noqa: PLC0415

    # 17/12/2026: Bảng 1 đã đối chiếu ở bản Eur J Epidemiol (PMC2764094) ⇒ STREGA CHẶN, không còn «chỉ cảnh báo»
    assert "STREGA 2009" in TCC.NGUON_CHUAN_THEM and "STREGA 2009" not in TCC.CHUAN_CHUA_DOI_CHIEU_GOC
    assert {m.ma for m in TCC.danh_sach_muc_them("STREGA 2009")} == {
        "3", "6a", "7b", "8b", "9b", "11", "12a", "12f", "12g", "12h", "12i", "12j", "13a", "14a", "15", "16d", "17b",
        "17c"}
    assert all(m.chan for m in TCC.danh_sach_muc_them("STREGA 2009"))
    # α/lực của G3 (chủ) trùng khai ở G1, nếu không G3-AUTO-04 REVIEW và bộ tính tính lại theo lực mặc định
    ts = KB_DT["pi"]["G1"]["bien_the_thiet_ke"]["co_mau"]["tham_so"]
    assert (KB_DT["pi"]["G3"]["alpha"], KB_DT["pi"]["G3"]["power"]) == (ts["alpha"], ts["luc"]) == (0.05, 0.90)


def test_ho_di_truyen_khong_nhan_di_truyen_tran_va_o_trong():
    assert HD._co_di_truyen("Phân tích nghiên cứu liên quan di truyền theo mô hình cộng tính")
    assert HD._co_di_truyen("genetic association study")
    assert not HD._co_di_truyen("bệnh di truyền, tư vấn di truyền")
    assert not HD._co_di_truyen("[liên quan di truyền — mô tả]")


def test_ten_thiet_ke_k17_k18_va_buoc_dinh_kieu_gen():
    import re  # noqa: PLC0415

    import kiem_chuan_de_cuong_theo_muc as K  # noqa: PLC0415
    import tieu_chi_ban_thao as TCB  # noqa: PLC0415
    import ve_bieu_do as VB  # noqa: PLC0415

    m4 = {y.ten: y.mau for y in K._STROBE_TIEU_CHI[("4", "chung")][3]}
    # chuỗi KHÔNG chứa «bệnh–chứng»/«case–control» (nhánh khác của cùng mẫu) — chốt đúng nhánh tên biến thể
    assert re.search(m4["tên thiết kế"], "Thiết kế: nghiên cứu liên quan di truyền một biến thể định trước", re.I)
    assert re.search(TCB.THIET_KE_QS, "Nghiên cứu liên quan di truyền một biến thể tại một bệnh viện", re.I)
    buoc = [b[0] for b in VB.MAU_SO_DO_LUONG_BIEN_THE["di_truyen"]]
    assert buoc.count("Lấy mẫu sinh học và định kiểu gen") == 2 and buoc.count("Không có kết quả kiểu gen") == 2
