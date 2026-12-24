"""Trọn vòng RCT kết cục ĐẾM phân tích bằng hồi quy nhị thức âm (06/12/2026 — phần B M4 của
`audit/DANH-GIA-CONG-G6-PHAN-TICH-THONG-KE_20261205.md`, bác sĩ duyệt phương án (b)).

Kiểm các khoảng hở đã vá tại nguồn:
- G3: bộ tính cỡ mẫu nhị thức âm (Zhu & Lakkis 2014, PMID 24038204) — tái hiện TRỌN 96 ô Bảng 1 của bài (k × IRR × r0
  × ba phương pháp phương sai dưới H0, lực 80%, μt = 0,75), N là số NHỎ NHẤT đạt lực (kiểm bằng Φ trực tiếp), hệ số
  nhân hiệu ứng của bảng độ nhạy trên thang log;
- biến thể `count_outcome` của `bien_the_thiet_ke` + hợp đồng SAP nhận họ «nhi_thuc_am», không mẫu ngoài phạm vi;
- bộ sinh `_sinh_nhi_thuc_am` sinh đúng mô hình NB2 (tỷ suất, phương sai μ + kμ²) và bộ máy G6 kéo IRR về giá trị sinh;
- run_g6_auto: `ap_nhi_thuc_am` lấy thời gian theo dõi theo vai ma trận (dừng khi thiếu), khuôn R glm.nb, bản đồ khuôn;
- Bảng 1 của phân tích nhị thức âm chỉ gồm biến NỀN thống kê viên khai (`vars`) — không thời gian theo dõi/biến cố sau
  phân bổ;
- kịch bản `rct_nhi_thuc_am` (G3 bù 5% mất hẳn ⇒ 708) không làm đổi bản gốc `rct_nhi_phan`.
Mọi số liệu là mô phỏng. Cần bác sĩ kiểm chứng.
"""

from __future__ import annotations

import math
import random
import re
import sys
from pathlib import Path

import pytest

GOC = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(GOC / "tools"))

import bien_the_thiet_ke as BT  # noqa: E402
import co_mau_bien_the as C  # noqa: E402
import hop_dong_sap as HD  # noqa: E402

# ───────────────────── Zhu & Lakkis 2014, Bảng 1 (N mỗi nhóm; lực 80%, α hai phía 0,05, μt = 0,75, 1:1) ─────────────
#: {k: {IRR: [(M1, M2, M3) cho r0 = 0,8 · 1,0 · 1,2 · 1,4]}} — chép từ toàn văn Stat Med 2014;33(3):376-387.
BANG_1 = {0.4: {0.85: [(1255, 1316, 1311), (1051, 1101, 1097), (916, 957, 954), (819, 854, 851)],
                1.15: [(1635, 1574, 1570), (1372, 1324, 1320), (1197, 1157, 1154), (1072, 1037, 1035)]},
          0.7: {0.85: [(1433, 1494, 1490), (1230, 1279, 1275), (1094, 1135, 1132), (997, 1033, 1030)],
                1.15: [(1876, 1815, 1811), (1613, 1565, 1561), (1438, 1398, 1395), (1313, 1278, 1276)]},
          1.0: {0.85: [(1611, 1673, 1668), (1408, 1457, 1453), (1273, 1313, 1310), (1176, 1211, 1208)],
                1.15: [(2117, 2056, 2052), (1855, 1806, 1802), (1679, 1639, 1636), (1554, 1520, 1517)]},
          1.5: {0.85: [(1909, 1970, 1965), (1705, 1754, 1750), (1570, 1611, 1607), (1473, 1508, 1505)],
                1.15: [(2519, 2458, 2454), (2256, 2208, 2204), (2081, 2041, 2038), (1956, 1921, 1919)]}}
O_BANG_1 = [(k, irr, r0, pp, bo[pp - 1]) for k, d in BANG_1.items() for irr, hang in d.items()
            for r0, bo in zip((0.8, 1.0, 1.2, 1.4), hang) for pp in (1, 2, 3)]
KICH_BAN = {"r0": 0.10, "irr": 0.80, "k": 1.0, "mu_t": 170, "alpha": 0.05, "luc": 0.80}


def test_bang_1_du_96_o():
    assert len(O_BANG_1) == 96


@pytest.mark.parametrize("k,irr,r0,pp,mong", O_BANG_1)
def test_tai_hien_bang_1_zhu_lakkis(k, irr, r0, pp, mong):
    """Mỗi ô Bảng 1 của bài = n₀ (N mỗi nhóm) của bộ tính với đúng phương pháp phương sai dưới H0."""
    kq = C.co_mau_nhi_thuc_am(r0, irr, k, 0.75, phuong_phap=pp)
    assert kq["n0"] == mong and kq["n1"] == mong and kq["n"] == 2 * mong


@pytest.mark.parametrize("k,irr,r0,pp,mong", O_BANG_1[::7])
def test_n_bang_1_la_so_nho_nhat_dat_luc(k, irr, r0, pp, mong):
    """Lực (nghịch đảo đúng công thức) ≥ 80% ở n₀ của bài và < 80% ở n₀ − 1 — kiểm bằng Φ trực tiếp."""
    assert C.luc_nhi_thuc_am(2 * mong, r0, irr, k, 0.75, phuong_phap=pp) >= 0.80
    assert C.luc_nhi_thuc_am(2 * (mong - 1), r0, irr, k, 0.75, phuong_phap=pp) < 0.80


def test_luc_doc_lap_bang_phi():
    """Lực tính lại ĐỘC LẬP từ V₀/V₁ của bài: Φ([√n₀·|log IRR| − z₀,₉₇₅√V₀]/√V₁), phương pháp 3 (tỷ suất gộp)."""
    from statistics import NormalDist  # noqa: PLC0415

    nd = NormalDist()
    r0, irr, k, mu = 0.10, 0.80, 1.0, 170.0
    r1, rg = r0 * irr, r0 * (1 + irr) / 2
    v0 = (1 / mu) * (2 / rg) + 2 * k
    v1 = (1 / mu) * (1 / r0 + 1 / r1) + 2 * k
    for n in (300, 672, 1000):
        mong = nd.cdf((math.sqrt(n / 2) * abs(math.log(irr)) - nd.inv_cdf(0.975) * math.sqrt(v0)) / math.sqrt(v1))
        assert C.luc_nhi_thuc_am(n, r0, irr, k, mu) == pytest.approx(mong, rel=1e-12)


def test_co_mau_kich_ban_672_nho_nhat_dat_luc():
    """Kịch bản trọn vòng: r0 0,10 liều bỏ lỡ/ngày, IRR 0,80, k 1,0, μt 170 ngày ⇒ 672 người (336 mỗi nhóm); 670 người
    chỉ đạt lực dưới 80%."""
    kq = C.co_mau_nhi_thuc_am(0.10, 0.80, 1.0, 170)
    assert (kq["n"], kq["n0"], kq["n1"]) == (672, 336, 336)
    assert 0.80 <= kq["luc"] < 0.801
    assert C.luc_nhi_thuc_am(670, 0.10, 0.80, 1.0, 170) < 0.80
    assert kq["bien_co_ky_vong"] == pytest.approx((336 * 0.10 + 336 * 0.08) * 170)


def test_k_bang_0_la_poisson_va_k_lon_can_nhieu_nguoi_hon():
    p = C.co_mau_nhi_thuc_am(0.10, 0.80, 0.0, 170)["n"]
    assert p < C.co_mau_nhi_thuc_am(0.10, 0.80, 0.5, 170)["n"] < C.co_mau_nhi_thuc_am(0.10, 0.80, 1.0, 170)["n"]


@pytest.mark.parametrize("kw,chu", [({"irr": 1.0}, "irr"), ({"r0": 0}, "r0"), ({"k": -0.1}, "k"),
                                    ({"mu_t": 0}, "mu_t"), ({"phuong_phap": 4}, "phuong_phap")])
def test_bo_tinh_tu_choi_tham_so_sai(kw, chu):
    ts = {"r0": 0.10, "irr": 0.80, "k": 1.0, "mu_t": 170.0} | kw
    with pytest.raises(ValueError, match=chu):
        C.co_mau_nhi_thuc_am(**ts)


def test_tinh_count_outcome_va_bao_thieu_luc_khi_n_khai_nho():
    kq = C.tinh("count_outcome", KICH_BAN)
    assert kq["loi"] == [] and kq["ket_qua"]["n"] == 672
    assert "Zhu & Lakkis 2014" in kq["mo_ta"] and "672 người" in kq["mo_ta"] and "phương pháp 3" in kq["mo_ta"]
    assert kq["can_co"] == ["672 người"]
    thieu = C.tinh("count_outcome", {**KICH_BAN, "n": 600})
    assert thieu["loi"] and "672" in thieu["loi"][0] and "600" in thieu["loi"][0]
    du = C.tinh("count_outcome", {**KICH_BAN, "n": 672})
    assert du["loi"] == [] and du["ket_qua"]["n"] == 672 and du["ket_qua"]["luc"] >= 0.80


def test_tinh_nhan_r1_thay_irr():
    kq = C.tinh("count_outcome", {k: v for k, v in KICH_BAN.items() if k != "irr"} | {"r1": 0.08})
    assert kq["loi"] == [] and kq["ket_qua"]["n"] == 672


@pytest.mark.parametrize("bo", ["r0", "irr", "k", "mu_t"])
def test_tinh_thieu_tham_so_bao_loi(bo):
    kq = C.tinh("count_outcome", {k: v for k, v in KICH_BAN.items() if k != bo})
    assert kq["ket_qua"] is None and any(f"«{bo}»" in x for x in kq["loi"])


@pytest.mark.parametrize("pp", [0, 4, 2.5, "ba"])
def test_tinh_phuong_phap_la_bao_loi(pp):
    kq = C.tinh("count_outcome", {**KICH_BAN, "phuong_phap": pp})
    assert kq["ket_qua"] is None and any("phuong_phap" in x for x in kq["loi"])


def test_tinh_bo_tinh_khong_chay_bao_loi_khong_nem():
    kq = C.tinh("count_outcome", {**KICH_BAN, "irr": 1.0})
    assert kq["ket_qua"] is None and "bộ tính không chạy được" in kq["loi"][0]


def test_n_toi_thieu_nhan_he_so_tren_thang_log():
    """Bảng độ nhạy G3: hệ số 0,8 làm hiệu ứng NHỎ đi (IRR 0,80 → 0,80^0,8 ≈ 0,837, gần 1 hơn) ⇒ cần NHIỀU người hơn —
    nhân thẳng IRR × 0,8 = 0,64 sẽ thành hiệu ứng LỚN hơn (sai chiều)."""
    goc = C.n_toi_thieu("count_outcome", {**KICH_BAN, "n": 672})
    nho = C.n_toi_thieu("count_outcome", {**KICH_BAN, "n": 672}, he_so=0.8)
    assert goc["n"] == 672 and goc["loi"] == []
    mong = C.co_mau_nhi_thuc_am(0.10, 0.80 ** 0.8, 1.0, 170)["n"]
    assert nho["n"] == mong > 672
    r1 = C.n_toi_thieu("count_outcome", {k: v for k, v in KICH_BAN.items() if k != "irr"} | {"r1": 0.08}, he_so=0.8)
    assert r1["n"] == mong


def test_dang_ky_bo_tinh():
    assert "count_outcome" in C.BIEN_THE_CO_BO_TINH
    assert "24038204" in C.NGUON_BO_TINH["count_outcome"]


def test_cli_nhi_thuc_am(capsys):
    assert C.main(["nhi-thuc-am", "--r0", "0.10", "--irr", "0.80", "--k", "1.0", "--mu-t", "170"]) == 0
    assert "672" in capsys.readouterr().out


# ───────────────────────────── biến thể + hợp đồng SAP ─────────────────────────────
def test_bien_the_count_outcome():
    bt = BT.BIEN_THE["count_outcome"]
    assert bt["ma_chuoi"] == ("rct",) and bt["co_mau"] == "rieng" and bt["thiet_ke_hinh"] == "nhi_thuc_am"
    assert {k for k, _n in bt["muc"]} == {"ket_cuc_dem", "thoi_gian_theo_doi", "phan_tan", "so_khong"}
    assert {x[2] for x in bt["nguon_co_mau"]} == {"24038204"}
    assert {x[2] for x in bt["nguon_phuong_phap"]} == {"17230434", "18591336", "7501743"}
    for bd in ("count_outcome", "negative_binomial", "nhi_thuc_am", "ket_cuc_dem"):
        assert BT.BI_DANH[bd] == "count_outcome"


def test_cau_sap4_cua_bien_the_vao_dung_ho_nhi_thuc_am():
    """§4 của biến thể: hợp đồng SAP nhận họ «nhi_thuc_am» (độc quyền), không mẫu ngoài phạm vi — câu nhắc Poisson là
    phép kiểm giả định, không phải quy tắc «chọn Poisson/nhị thức âm theo quá phân tán»."""
    sap4 = BT.BIEN_THE["count_outcome"]["phuong_phap_sap4"]
    assert HD._co_nhi_thuc_am(sap4)
    assert HD.ho_mo_hinh(sap4) == {"nhi_thuc_am"}
    assert HD.phuong_phap_ngoai_pham_vi(sap4) == []
    assert not HD._co_do_lap(sap4) and not HD._co_diem_xu_huong(sap4) and not HD._co_canh_tranh(sap4)


# ───────────────────────────── bộ sinh dữ liệu ─────────────────────────────
NB = {"ket_cuc": "y", "thoi_gian": "t", "hoan_thanh": "du", "r0": 0.10, "irr": 0.80, "k": 1.0, "toi_da": 182,
      "bo_cuoc": 0.10, "bo_cuoc_som": 14}


def _sinh(n: int, hat: int, **sua):
    import gia_lap_tron_vong as GT  # noqa: PLC0415

    rng = random.Random(hat)
    rows = [{"tuoi": 60} for _ in range(n)]
    GT._sinh_nhi_thuc_am(rows, {**NB, **sua}, "nhom", rng)
    return rows


def test_bo_sinh_ty_suat_phuong_sai_va_rang_buoc():
    """Tỷ suất (tổng biến cố/tổng thời gian) ≈ r0 và r0·IRR; ở người theo dõi đủ, Var(Y) ≈ μ + kμ² (NB2); nhóm 1:1;
    đúng round(bo_cuoc·n) người ngừng sớm trong [bo_cuoc_som, toi_da); 0 ≤ y ≤ t ≤ toi_da."""
    rows = _sinh(20_000, 3)
    assert sum(r["nhom"] for r in rows) == 10_000
    assert sum(1 - r["du"] for r in rows) == 2000
    assert all(14 <= r["t"] < 182 for r in rows if not r["du"]) and all(r["t"] == 182 for r in rows if r["du"])
    assert all(0 <= r["y"] <= r["t"] for r in rows) and all(isinstance(r["y"], int) for r in rows)
    for g, r_ in ((0, 0.10), (1, 0.08)):
        x = [r for r in rows if r["nhom"] == g]
        assert sum(r["y"] for r in x) / sum(r["t"] for r in x) == pytest.approx(r_, rel=0.05)
        du = [r["y"] for r in x if r["du"]]
        mu = r_ * 182
        tb = sum(du) / len(du)
        ps = sum((v - tb) ** 2 for v in du) / (len(du) - 1)
        assert tb == pytest.approx(mu, rel=0.05)
        assert ps == pytest.approx(mu + 1.0 * mu ** 2, rel=0.12)


def test_bo_sinh_k_0_la_poisson():
    rows = _sinh(20_000, 5, k=0.0, bo_cuoc=0.0)
    for g, r_ in ((0, 0.10), (1, 0.08)):
        y = [r["y"] for r in rows if r["nhom"] == g]
        tb = sum(y) / len(y)
        ps = sum((v - tb) ** 2 for v in y) / (len(y) - 1)
        assert ps == pytest.approx(r_ * 182, rel=0.08)


def test_bo_sinh_tat_dinh_theo_hat():
    assert _sinh(500, 11) == _sinh(500, 11)
    assert _sinh(500, 11) != _sinh(500, 12)


def test_bo_may_g6_keo_irr_ve_gia_tri_sinh():
    """Bộ máy G6 (`mo_hinh_nhi_thuc_am.phan_tich`, offset log thời gian) trên dữ liệu của bộ sinh: KTC 95% của IRR chứa
    0,80; θ ≈ 1/k; kiểm định tỷ số hợp lý bác Poisson."""
    pytest.importorskip("numpy")
    pytest.importorskip("scipy")
    import mo_hinh_nhi_thuc_am as MNB  # noqa: PLC0415

    rows = _sinh(4000, 7)
    kq = MNB.phan_tich(rows, "y", "nhom", None, "t")
    lo, hi = kq["irr"]["ci_95"]
    assert lo <= 0.80 <= hi
    assert kq["theta"]["uoc"] == pytest.approx(1.0, rel=0.15)
    assert kq["qua_phan_tan"]["p"] < 0.001
    assert set(kq["ty_suat_tho"]) == {"0", "1"} or set(kq["ty_suat_tho"]) == {0, 1}


# ───────────────────────────── khoá diễn giải G6.5 + kịch bản kho ─────────────────────────────
def test_khoa_nb_irr_trong_thuoc_do():
    import gia_lap_tron_vong as GT  # noqa: PLC0415

    assert "nb_irr" in GT.TronVong.THUOC_DO


def test_kich_ban_kho_dang_ky_nhi_thuc_am_khong_lam_ban_goc():
    import gia_lap_bien_the_kho as K  # noqa: PLC0415
    import gia_lap_dinh_ky as GL  # noqa: PLC0415

    kb = K.kich_ban_kho()["rct_nhi_thuc_am"]
    assert kb["id_test"] == "rct_nhi_thuc_am" and kb["goc"] == "rct_nhi_phan" and kb["nen_g0_tu"] == "rct_nhi_phan"
    g1 = kb["pi"]["G1"]["bien_the_thiet_ke"]
    assert g1["ma"] == "count_outcome"
    kq = C.tinh("count_outcome", g1["co_mau"]["tham_so"])
    assert kq["loi"] == [] and kq["ket_qua"]["n"] == g1["co_mau"]["tham_so"]["n"] == 672
    # bù 5% người mất hẳn (không số liệu): ⌈672 / 0,95⌉ — người bỏ cuộc giữa chừng đã nằm trong μt (offset)
    assert kb["pi"]["G3"]["confirmed_n"] == math.ceil(672 / 0.95) == 708
    # tên kết cục nêu cả KHÁI NIỆM (tuân thủ dùng thuốc — truy vấn G0 kế thừa phủ) lẫn CÁCH ĐO (số liều bỏ lỡ)
    assert "tuân thủ dùng thuốc" in kb["pi"]["G0"]["primary_outcome"]
    assert kb["pi"]["G1"]["primary_outcome"]["type"] == "đếm"
    chinh = next(a for a in kb["ho_so_tron_vong"]["g6"] if a["vai"] == "chinh")
    assert chinh["tham_so"]["loai_dac_thu"] == "nhi_thuc_am"
    assert chinh["tham_so"]["thoi_gian_phoi_nhiem"] == "so_ngay_theo_doi"
    vai = {d[3]: d[2] for d in kb["bien_so"]["ma_tran"]}
    assert vai["so_lieu_bo_lo"] == "ket_cuc_chinh" and vai["so_ngay_theo_doi"] == "thoi_gian"
    goc = GL.KICH_BAN["rct_nhi_phan"]
    assert "bien_the_thiet_ke" not in goc["pi"]["G1"]
    assert not any((a.get("tham_so") or {}).get("loai_dac_thu") for a in goc["ho_so_tron_vong"]["g6"])


def test_moc_danh_gia_ket_cuc_chinh_dat_spirit_16_tren_cau_de_cuong():
    """SPIRIT 2025 mục 16 (K17 đề cương nộp) đòi THỜI ĐIỂM đánh giá kết cục chính. Bộ sinh đề cương viết «đánh giá
    <mốc>» (thêm «tại» khi mốc không mở đầu bằng giới từ) — mốc mở đầu «Cộng dồn từ…» thành «đánh giá tại cộng dồn…»,
    không có thời điểm nào K17 nhận ra (lượt trọn vòng 4, 06/12/2026)."""
    import gia_lap_bien_the_kho as K  # noqa: PLC0415
    import kiem_chuan_de_cuong_theo_muc as KC  # noqa: PLC0415
    import sinh_de_cuong_nop_hoi_dong as SD  # noqa: PLC0415
    import tieu_chi_chuan_de_cuong as TC  # noqa: PLC0415

    kb = K.kich_ban_kho()["rct_nhi_thuc_am"]
    moc = kb["pi"]["G1"]["primary_outcome"]["timepoint"]
    assert moc == kb["pi"]["G0"]["primary_outcome_timepoint"]
    yt = next(y for y in TC._SPIRIT["16"][3] if y.ten == "thời điểm đánh giá")

    def cau(m):  # cùng phép ghép của sinh_de_cuong_nop_hoi_dong (mục «Biến số và chỉ số nghiên cứu»)
        tg = SD._thuong(m)
        return "đánh giá " + (tg if re.match(r"(?:tại|trong|sau|vào|lúc|khi|ở)\b", tg) else f"tại {tg}")

    assert re.search(yt.mau, cau(moc), KC._C)
    assert not re.search(yt.mau, cau("Cộng dồn từ ngẫu nhiên hoá đến 182 ngày"), KC._C)


def test_g0_08_truy_van_ke_thua_phu_khai_niem_ket_cuc():
    """G0-AUTO-08: khái niệm O rút từ tên kết cục có ít nhất một thuật ngữ nằm trong truy vấn kế thừa — tên chỉ ghi cách
    đo («Số liều thuốc hạ áp bỏ lỡ») chỉ rút được «antihypertensive agents», vắng trong truy vấn."""
    pytest.importorskip("defusedxml")
    import g0_quality_gate as G0Q  # noqa: PLC0415
    import gia_lap_bien_the_kho as K  # noqa: PLC0415
    import run_g0_auto as RG0  # noqa: PLC0415

    kb = K.kich_ban_kho()["rct_nhi_thuc_am"]
    q = kb["query_en"]
    td = dict(RG0.VI_EN_TERMS)
    tn = G0Q._thuat_ngu_phu(kb["pi"]["G0"]["primary_outcome"], td)
    assert any(G0Q._co_trong_truy_van(t, q) for t in tn)
    assert not any(G0Q._co_trong_truy_van(t, q) for t in G0Q._thuat_ngu_phu("Số liều thuốc hạ áp bỏ lỡ", td))


# ───────────────────────────────── run_g6_auto: nhánh nhị thức âm (điều kiện DỪNG + khuôn R) ────────────────────────
SAP_OFFSET = "## §4 Phân tích chính\nHồi quy nhị thức âm, offset log thời gian theo dõi.\n## §5 Hiệp biến\n"


def _v_nb(**them):
    v = {"outcome": "y", "exposure": "nhom", "covariates": ["tuoi", "gioi"],
         "all_vars": ["y", "nhom", "tuoi", "gioi", "t"], "lua_chon_bien": {"nhom": "0, Chứng | 1, Can thiệp"},
         "vai_tro_ma_tran": {"thoi_gian": "t"}}
    v.update(them)
    return v


def test_ap_nhi_thuc_am_lay_thoi_gian_theo_vai_ma_tran():
    import run_g6_auto as RG6  # noqa: PLC0415

    v = _v_nb()
    assert RG6.ap_nhi_thuc_am(v, SAP_OFFSET) is None
    assert v["nb_thoi_gian"] == "t" and "offset log(`t`)" in v["detection_log"][-1]
    v2 = _v_nb(vai_tro_ma_tran={})
    assert RG6.ap_nhi_thuc_am(v2, "## §4 Phân tích chính\nHồi quy nhị thức âm.\n") is None
    assert v2["nb_thoi_gian"] is None and "không offset" in v2["detection_log"][-1]


@pytest.mark.parametrize("sua,sap,chu", [
    ({"exposure": None}, SAP_OFFSET, "biến nhóm"),
    ({"outcome": None}, SAP_OFFSET, "kết cục chính"),
    ({"vai_tro_ma_tran": {}}, SAP_OFFSET, "vai «thoi_gian»"),
    ({"all_vars": ["y", "nhom", "tuoi", "gioi"]}, SAP_OFFSET, "KHÔNG có trong từ điển G5: t"),
    ({"lua_chon_bien": {"nhom": "1, Can thiệp | 2, Chứng"}}, SAP_OFFSET, "mã 1, 2"),
])
def test_ap_nhi_thuc_am_dung_khi_sai(sua, sap, chu):
    import run_g6_auto as RG6  # noqa: PLC0415

    v = _v_nb(**sua)
    ly_do = RG6.ap_nhi_thuc_am(v, sap)
    assert ly_do and chu in ly_do and "nb_thoi_gian" not in v


def test_khuon_r_nhi_thuc_am_dong_thi_hanh_glm_nb_va_cong_g6_nhan_ho():
    """Dòng ◆ của 03_analysis.R là `MASS::glm.nb(` có offset log thời gian; sau khi bỏ dấu # của dòng ◆, cổng G6 nhận họ
    «nhi_thuc_am» và KHÔNG có glm Poisson (mẫu «chọn Poisson/nhị thức âm theo quá phân tán» ngoài phạm vi)."""
    import g6_quality_gate as G6Q  # noqa: PLC0415
    import run_g6_auto as RG6  # noqa: PLC0415

    r = RG6._r03_nhi_thuc_am_with_vars(_v_nb(nb_thoi_gian="t"))
    assert r.count("# ◆ MÔ HÌNH CHÍNH") == 1
    assert "MASS::glm.nb(y ~ nhom + tuoi + gioi + offset(log(t)), data = d)" in r
    thi_hanh = RG6.bat_dong_thi_hanh(r)
    ho = G6Q._ho_mo_hinh_script(thi_hanh)
    assert ho[0] == "nhi_thuc_am" and "poisson" not in ho
    assert "poisson" not in r.lower().replace("so với poisson", "")
    khong_offset = RG6._r03_nhi_thuc_am_with_vars(_v_nb(nb_thoi_gian=None))
    assert "offset" not in khong_offset and "glm.nb(y ~ nhom + tuoi + gioi, data = d)" in khong_offset


def test_ban_do_khuon_r_chon_nhi_thuc_am_truoc_nhanh_rr():
    import run_g6_auto as RG6  # noqa: PLC0415

    v = _v_nb(nhi_thuc_am=True, nb_thoi_gian="t")
    r = RG6.R_ANALYSIS_MAP_FUNC("rct", v, 708, 0.05, 0.8, 0.8, "RR")
    assert "MASS::glm.nb(" in r and "poisson" not in RG6.bat_dong_thi_hanh(r)
    khong = RG6.R_ANALYSIS_MAP_FUNC("rct", _v_nb(), 708, 0.05, 0.8, 0.8, "RR")
    assert "glm.nb" not in khong


# ───────────────────────────────── Bảng 1 của phân tích nhị thức âm (CONSORT: chỉ đặc điểm nền) ─────────────────────
def test_bang_1_nhi_thuc_am_chi_gom_bien_nen_khai():
    """Thống kê viên khai `vars` (vai hiep_bien) ⇒ Bảng 1 chỉ gồm đúng các biến đó — mặc định mọi cột từng đưa thời gian
    theo dõi, cờ hoàn thành và biến cố bất lợi (đo SAU phân bổ) vào bảng đặc điểm nền."""
    pd = pytest.importorskip("pandas")
    import phan_tich_thiet_ke_dac_thu as PTD  # noqa: PLC0415

    df = pd.DataFrame({"y": [1, 0, 3, 2], "nhom": [0, 1, 0, 1], "tuoi": [60, 70, 65, 72], "gioi": [1, 2, 1, 2],
                       "t": [182, 90, 182, 182], "du": [1, 0, 1, 1], "bat_loi": [0, 1, 0, 0]})
    ts = {"outcome": "y", "nhom": "nhom", "thoi_gian_phoi_nhiem": "t", "vars": ["tuoi", "gioi"]}
    assert "vars" in PTD.LOAI_TUY_CHON["nhi_thuc_am"] and "vars" in PTD.THAM_SO_KHONG_PHAI_COT
    assert PTD._bien_bang1(df, "nhi_thuc_am", ts, "nhom") == ["tuoi", "gioi"]
    mac_dinh = PTD._bien_bang1(df, "nhi_thuc_am", {k: v for k, v in ts.items() if k != "vars"}, "nhom")
    assert "t" in mac_dinh and "y" not in mac_dinh  # hành vi cũ khi không khai — lý do phải khai vars


def test_kiem_dac_ta_chap_nhan_vars_cho_nhi_thuc_am(tmp_path):
    """chay_sap_g6 `kiem_dac_ta`: «vars» là tham số hợp lệ của phân tích nhị thức âm (trọn vòng lượt 2 từng DỪNG: «tham
    số không áp dụng cho phân tích nhi_thuc_am: vars»); tham số lạ (outcome_type) vẫn bị báo."""
    import chay_sap_g6 as CS6  # noqa: PLC0415

    sap = tmp_path / "SAP.md"
    sap.write_text("## §4 Phân tích chính\nHồi quy nhị thức âm.\n", encoding="utf-8", newline="\n")

    def loi(**them):
        ts = {"loai_dac_thu": "nhi_thuc_am", "outcome": "y", "nhom": "nhom", "covariates": ["tuoi"],
              "thoi_gian_phoi_nhiem": "t", "vars": ["tuoi", "gioi"], **them}
        dt = {"nguon_sap": sap.name, "sha256_sap": CS6.sha256_tep(sap),
              "phan_tich": [{"id": "MT1_chinh", "vai": "chinh", "sap_muc": "§4", "mo_ta": "chính", "tham_so": ts}]}
        return [x for x in CS6.kiem_dac_ta(tmp_path, dt)["loi"] if "không áp dụng" in x]

    assert loi() == []
    assert any("outcome_type" in x for x in loi(outcome_type="count"))


# ─────────── nhóm con: hiệp biến hằng định sau lọc (lượt trọn vòng 3, 06/12/2026) ───────────
def test_hiep_bien_hang_sau_loc_chi_loai_khi_co_loc():
    """Nhóm con «gioi == 1» làm cột giới hằng định ⇒ loại khỏi mô hình nhóm con (cùng thông lệ run_stats_analysis);
    không lọc ⇒ không loại gì (ma trận suy biến của lượt chính vẫn báo lỗi như cũ — không che lỗi đặc tả)."""
    import phan_tich_thiet_ke_dac_thu as P  # noqa: PLC0415

    hang = [{"gioi": 1, "tuoi": 60 + i, "x": None if i % 2 else 3} for i in range(6)]
    ts = {"loc": "gioi == 1", "covariates": ["tuoi", "gioi", "x"]}
    assert P.hiep_bien_hang_sau_loc(hang, ts) == ["gioi", "x"]
    assert P.hiep_bien_hang_sau_loc(hang, {**ts, "loc": ""}) == []
    assert P.hiep_bien_hang_sau_loc(hang, {**ts, "loc": None}) == []


def test_nhom_con_nhi_thuc_am_suy_bien_khi_giu_hiep_bien_hang():
    """Lý do của bản vá: giữ «gioi» hằng trong nhóm con ⇒ ma trận suy biến (TuChoi); bỏ nó ⇒ ước lượng được."""
    pytest.importorskip("numpy")
    import phan_tich_thiet_ke_dac_thu as P  # noqa: PLC0415

    rows = [dict(r, gioi=1) for r in _sinh(600, 21)]
    ts = {"outcome": "y", "nhom": "nhom", "covariates": ["tuoi_bt", "gioi"], "thoi_gian_phoi_nhiem": "t",
          "loc": "gioi == 1"}
    for i, r in enumerate(rows):
        r["tuoi_bt"] = 50 + i % 30
    with pytest.raises(P.TuChoi, match="suy biến"):
        P.tinh("nhi_thuc_am", rows, ts)
    bo = P.hiep_bien_hang_sau_loc(rows, ts)
    assert bo == ["gioi"]
    kq = P.tinh("nhi_thuc_am", rows, {**ts, "covariates": [c for c in ts["covariates"] if c not in bo]})
    assert kq["irr"]["uoc"] > 0


# ─────────── G6.5: họ thước đo theo biến thể + nhãn KTC so với MCID (lượt trọn vòng 3) ───────────
NGUON_MCID = ("MCID do chủ nhiệm ấn định: tỷ số tỷ suất liều bỏ lỡ 0,80 (giảm 20%); nền tỷ suất theo Vrijens 2008 "
              "(PMID 18480115)")


def _de_tai_g3(tmp_path: Path, bien_the: str = "count_outcome", nguon: str = NGUON_MCID) -> Path:
    import json  # noqa: PLC0415

    g1 = {"bien_the_thiet_ke": {"ma": bien_the}} if bien_the else {}
    (tmp_path / "study_meta.json").write_text(json.dumps(
        {"gate_params": {"G1": g1, "G3": {"effect_source": nguon}}}, ensure_ascii=False), encoding="utf-8",
        newline="\n")
    (tmp_path / "G3_checkpoint.json").write_text(json.dumps({"effect_val": 0.8, "effect_type": "RR"}),
                                                 encoding="utf-8", newline="\n")
    return tmp_path


def _bang_chinh(thuoc_do: str, nhan: str) -> list:
    import dien_giai_ket_qua as DG  # noqa: PLC0415

    return [list(DG.COT_BANG_CHINH),
            ["Số liều bỏ lỡ", thuoc_do, "0,85", "0,73–0,99", "0,037", f"KTC 95% so với MCID 0,80: {nhan}", "G6"]]


VAN_MCID = "KTC 95% đặt cạnh MCID 0,80 (Vrijens 2008, PMID 18480115): chồng lấn."


def test_g65_ket_cuc_dem_nhan_dong_ty_so_ty_suat(tmp_path):
    """Biến thể count_outcome: G3 khoá MCID thang RR, dòng chính là tỷ số tỷ suất (IRR) — cùng thang tỷ số log."""
    import dien_giai_ket_qua as DG  # noqa: PLC0415

    out = _de_tai_g3(tmp_path)
    assert DG.kiem_y_nghia_lam_sang(out, VAN_MCID, _bang_chinh("Tỷ số tỷ suất (IRR, nhị thức âm)", "chồng lấn"),
                                    "rct") == []
    loi = DG.kiem_y_nghia_lam_sang(out, VAN_MCID, _bang_chinh("Tỷ số tỷ suất (IRR, nhị thức âm)", "vượt hẳn"), "rct")
    assert len(loi) == 1 and "«chồng lấn»" in loi[0]


def test_g65_khong_bien_the_van_doi_dong_rr(tmp_path):
    """Không khai biến thể ⇒ họ RR mặc định (không nới cho mọi đề tài): dòng IRR không được nhận thay RR."""
    import dien_giai_ket_qua as DG  # noqa: PLC0415

    out = _de_tai_g3(tmp_path, bien_the="")
    bang = _bang_chinh("Tỷ số tỷ suất (IRR, nhị thức âm)", "chồng lấn")
    loi = DG.kiem_y_nghia_lam_sang(out, VAN_MCID, bang, "rct")
    assert any("không có dòng thước đo cùng thang" in x for x in loi)
    assert DG.HO_THUOC_DO_BIEN_THE["count_outcome"]["RR"].search("incidence rate ratio")
    assert not DG.HO_THUOC_DO_BIEN_THE["count_outcome"]["RR"].search("tỷ số nguy cơ")


@pytest.mark.parametrize("ktc,mong", [((0.7302, 0.9902), "chồng lấn"), ((0.5, 0.7), "vượt hẳn"),
                                      ((0.9, 1.1), "dưới ngưỡng")])
def test_nhan_mcid_cua_kich_ban_cung_bo_phan_loai_g65(tmp_path, ktc, mong):
    """Lời văn kịch bản lấy nhãn từ KẾT QUẢ (số đã làm tròn như in ở bảng), không viết cứng — đổi hạt giống vẫn đúng."""
    import gia_lap_tron_vong as GT  # noqa: PLC0415

    tv = object.__new__(GT.TronVong)
    tv.out = _de_tai_g3(tmp_path)
    assert tv._nhan_mcid(0.85, list(ktc), 2) == mong


def test_nhan_mcid_none_khi_g3_khong_khoa_mcid_hoac_thieu_so(tmp_path):
    import gia_lap_tron_vong as GT  # noqa: PLC0415

    tv = object.__new__(GT.TronVong)
    tv.out = _de_tai_g3(tmp_path, nguon="PMID 24038204 (Zhu & Lakkis 2014)")
    assert tv._nhan_mcid(0.85, [0.73, 0.99], 2) is None
    tv.out = _de_tai_g3(tmp_path)
    assert tv._nhan_mcid(None, [0.73, 0.99], 2) is None and tv._nhan_mcid(0.85, [0.73], 2) is None


def test_loi_van_kich_ban_so_dem_va_so_ngay_theo_k11(tmp_path):
    """Lời văn G6.5/bàn luận G7 của kịch bản: số biến cố và tổng ngày theo dõi theo K11 (từ 10.000 nhóm nghìn) — tổng
    ngày cỡ 60.000 từng in «61964» và bản thảo + báo cáo tổng hợp trượt K11 (lượt trọn vòng 5, 06/12/2026)."""
    import json  # noqa: PLC0415

    import gia_lap_tron_vong as GT  # noqa: PLC0415

    (tmp_path / "G6_analysis_summary.json").write_text(json.dumps({
        "n_total": 708, "loai_dac_thu": "nhi_thuc_am",
        "dac_thu": {"n": 708, "ty_suat_tho": {"0": {"bien_co": 6078, "thoi_gian": 61131.0, "ty_suat": 0.0994},
                                              "1": {"bien_co": 12345, "thoi_gian": 61964.0, "ty_suat": 0.0856}}}}),
        encoding="utf-8", newline="\n")
    tv = object.__new__(GT.TronVong)
    tv.out, tv.kb, tv.study = tmp_path, {}, "GIA-LAP"
    gt = tv._gia_tri_ket_qua()
    assert (gt["nb_ngay0"], gt["nb_ngay1"]) == ("61.131", "61.964")
    assert (gt["nb_bien_co0"], gt["nb_bien_co1"]) == ("6078", "12.345")  # dưới 10.000 không nhóm (K11)
    assert gt["nb_ty_suat1"] == "0,0856"


# ─────────── G7: khối kết quả nhị thức âm của bản thảo (lượt trọn vòng 3) ───────────
def _tom_tat_nb(covariates=("tuoi",)) -> dict:
    pytest.importorskip("numpy")
    import phan_tich_thiet_ke_dac_thu as P  # noqa: PLC0415

    rows = _sinh(800, 31)
    for i, r in enumerate(rows):
        r["tuoi"] = 50 + i % 25
    kq = P.tinh("nhi_thuc_am", rows, {"outcome": "y", "nhom": "nhom", "covariates": list(covariates),
                                       "thoi_gian_phoi_nhiem": "t"})
    return {"loai_dac_thu": "nhi_thuc_am", "dac_thu": kq, "n_total": kq["n"],
            "dac_ta_phan_tich": {"loai_dac_thu": "nhi_thuc_am", "outcome": "y", "nhom": "nhom",
                                 "thoi_gian_phoi_nhiem": "t", "covariates": list(covariates)}}


def test_khoi_g7_nhi_thuc_am_chep_nguyen_van_consort_va_qua_tu_kiem():
    """CONSORT: từng nhóm có số biến cố · tổng thời gian · tỷ suất thô; ước lượng chính = IRR + KTC 95% gắn nhãn
    phân tích chính; θ, kiểm định quá phân tán, số không quan sát/kỳ vọng — mọi số nguyên văn G6
    (`kiem_so_trich_g6`)."""
    import json  # noqa: PLC0415

    import run_g7_auto as G7  # noqa: PLC0415

    tt = _tom_tat_nb()
    kq = tt["dac_thu"]
    van = "\n".join(G7._khoi_dac_thu_g6("nhi_thuc_am", kq, "G6_analysis_summary.json", chinh="nhi_thuc_am"))
    irr = kq["irr"]
    assert (f"Ước lượng chính — phân tích chính theo SAP: tỷ số tỷ suất (IRR) của nhóm `nhom` (nhóm 1 so với nhóm 0) "
            f"= {G7._so_g6(irr['uoc'])} (95% CI {G7._ci_g6(irr['ci_95'])})") in van
    for g in ("0", "1"):
        v = kq["ty_suat_tho"][g]
        assert (f"| Nhóm {g} (n = {kq['n_nhom'][g]}) | {G7._so_g6(v['bien_co'])} | {G7._so_g6(v['thoi_gian'])} | "
                f"{G7._so_g6(v['ty_suat'])} |") in van
    assert f"(θ) = {G7._so_g6(kq['theta']['uoc'])}" in van and "`tuoi` (hiệp biến hiệu chỉnh)" in van
    assert f"quan sát {kq['so_0']['quan_sat']}, kỳ vọng theo mô hình là" in van
    assert G7.kiem_so_trich_g6(van, json.dumps(tt, ensure_ascii=False)) == []
    # hệ số phân tán không được viết «α = …»: G7-AUTO-06 coi mọi «α = số» là mức ý nghĩa và đối chiếu với SAP §12
    assert f"hệ số phân tán (bằng 1/θ) = {G7._so_g6(kq['alpha'])}" in van
    assert not re.search(r"(?:α|\balpha)\s*=\s*\d", van)
    # số in kiểu Việt: số kỳ vọng không bị bộ đổi số coi là số hiệu tham chiếu («mô hình <số>»)
    dong_0 = next(x for x in G7.hien_so_g6(van.split("\n")) if x.startswith("Số người không có biến cố"))
    assert repr(kq["so_0"]["ky_vong"]) not in dong_0


def test_khoi_g7_nhi_thuc_am_khong_nhan_chinh_khi_khac_luot():
    import run_g7_auto as G7  # noqa: PLC0415

    tt = _tom_tat_nb(covariates=())
    van = "\n".join(G7._khoi_dac_thu_g6("nhi_thuc_am", tt["dac_thu"], "x.json", chinh=None))
    assert "Ước lượng chính: tỷ số tỷ suất" in van and "phân tích chính theo SAP" not in van
    assert "Mô hình hiệu chỉnh theo" not in van


def test_phan_tich_chinh_g6_nhi_thuc_am_doi_bien_thoi_gian_va_hiep_bien():
    import run_g7_auto as G7  # noqa: PLC0415

    tt = _tom_tat_nb()
    dac_ta = {"loai_dac_thu": "nhi_thuc_am", "outcome": "y", "nhom": "nhom", "thoi_gian_phoi_nhiem": "t",
              "covariates": ["tuoi"]}
    assert G7._phan_tich_chinh_g6(tt, dac_ta) == "nhi_thuc_am"
    assert G7._phan_tich_chinh_g6(tt, {**dac_ta, "covariates": []}) is None  # lượt độ nhạy thô §9
    assert G7._phan_tich_chinh_g6(tt, {**dac_ta, "thoi_gian_phoi_nhiem": "khac"}) is None
    assert G7._phan_tich_chinh_g6(tt, {**dac_ta, "outcome": "khac"}) is None
    assert G7._phan_tich_chinh_g6(tt, {**dac_ta, "nhom": "khac"}) is None


# ─────────── hình G6: danh mục riêng + forest IRR + phân bố số biến cố (lượt trọn vòng 3) ───────────
def test_moi_bien_the_co_danh_muc_hinh_va_mau_so_do_luong():
    """Biến thể khai `thiet_ke_hinh` mà danh mục không có ⇒ G6 bỏ qua kiểm hình VÀ không tạo mẫu sơ đồ luồng (lượt 3
    của count_outcome: không có sơ đồ CONSORT) — mọi biến thể phải có đủ cả hai."""
    import ve_bieu_do as VB  # noqa: PLC0415

    for ma, v in BT.BIEN_THE.items():
        th = v.get("thiet_ke_hinh")
        if not th:
            continue
        for tk in (th["theo_ma_chuoi"].values() if isinstance(th, dict) else [th]):
            assert tk in VB.DANH_MUC, (ma, tk)
            assert tk in VB.MAU_SO_DO_LUONG, (ma, tk)
    assert VB.DANH_MUC["nhi_thuc_am"]["bat_buoc"] == ["so_do_luong", "phan_bo"]


def test_forest_irr_truc_rieng_tho_va_hieu_chinh():
    import hinh_g6 as HG6  # noqa: PLC0415

    chi_muc = {"phan_tich": [
        {"id": "MT1", "vai": "chinh", "mo_ta": "NB chính", "uoc_luong": {"nhi_thuc_am": {
            "irr": 0.85, "ci_95": [0.73, 0.99], "p": 0.037, "hiep_bien": ["tuoi", "gioi"]}}},
        {"id": "DN", "vai": "do_nhay", "mo_ta": "NB thô", "uoc_luong": {"nhi_thuc_am": {
            "irr": 0.86, "ci_95": [0.74, 1.0], "p": 0.05, "hiep_bien": []}}}]}
    b = HG6._bang_tho_hieu_chinh(chi_muc)
    assert [r["mo_hinh"] for r in b["IRR"]] == ["Hiệu chỉnh (nhị thức âm)", "Thô (nhị thức âm)"]
    assert b["RR"] == [] and b["OR"] == []


def test_hinh_phan_bo_nhi_thuc_am_cung_quan_the_lua_chinh(tmp_path):
    import json  # noqa: PLC0415

    import hinh_g6 as HG6  # noqa: PLC0415
    pd = pytest.importorskip("pandas")

    rows = _sinh(400, 41)
    for r in rows[:5]:
        r["t"] = None  # thiếu thời gian phơi nhiễm ⇒ ra khỏi quần thể như lượt G6
    df = pd.DataFrame(rows)
    ts = {"loai_dac_thu": "nhi_thuc_am", "outcome": "y", "nhom": "nhom", "covariates": [],
          "thoi_gian_phoi_nhiem": "t"}
    thu_muc = tmp_path / "bieu-bang"
    thu_muc.mkdir()

    def nap(s, c, loc):
        return df[list(dict.fromkeys(c))]

    ra = HG6.hinh_cua_phan_tich("X", {"id": "MT1", "vai": "chinh", "tham_so": ts}, thu_muc, nap)
    so_0 = sum(1 for r in rows[5:] if r["y"] == 0)
    assert [h["loai"] for h in ra] == ["phan-bo"] and f"n = 395; {so_0} người không có biến cố nào" in ra[0]["mo_ta"]
    js = json.loads((thu_muc / "g6-mt1-phan-bo.json").read_text(encoding="utf-8"))
    assert js["loai"] == "phan_bo"
    assert HG6.hinh_cua_phan_tich("X", {"id": "DN", "vai": "do_nhay", "tham_so": ts}, thu_muc, nap) == []


def test_chi_muc_g6_mang_hiep_bien_va_forest_irr_doc_dung_chuoi():
    """Chuỗi thật: tóm tắt G6 ⇒ chỉ mục (`chay_sap_g6._tom_tat_uoc_luong`) mang tập hiệp biến của lượt ⇒ forest IRR tách
    lượt chính (hiệu chỉnh) khỏi lượt độ nhạy thô — cùng số IRR/KTC của G6."""
    import chay_sap_g6 as CS  # noqa: PLC0415
    import hinh_g6 as HG6  # noqa: PLC0415

    chinh, tho = _tom_tat_nb(), _tom_tat_nb(covariates=())
    u_c, u_t = CS._tom_tat_uoc_luong(chinh)["nhi_thuc_am"], CS._tom_tat_uoc_luong(tho)["nhi_thuc_am"]
    assert u_c["hiep_bien"] == ["tuoi"] and u_t["hiep_bien"] == []
    b = HG6._bang_tho_hieu_chinh({"phan_tich": [
        {"id": "MT1", "vai": "chinh", "mo_ta": "chính", "uoc_luong": {"nhi_thuc_am": u_c}},
        {"id": "DN", "vai": "do_nhay", "mo_ta": "thô", "uoc_luong": {"nhi_thuc_am": u_t}}]})["IRR"]
    assert [r["mo_hinh"] for r in b] == ["Hiệu chỉnh (nhị thức âm)", "Thô (nhị thức âm)"]
    assert b[0]["uoc_luong"] == str(chinh["dac_thu"]["irr"]["uoc"])
    assert [b[0]["duoi"], b[0]["tren"]] == [str(x) for x in chinh["dac_thu"]["irr"]["ci_95"]]
