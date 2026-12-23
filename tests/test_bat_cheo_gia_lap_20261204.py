"""Kịch bản trọn vòng RCT BẮT CHÉO 2 × 2 (04/12/2026): bộ sinh dữ liệu, thước đo «md_hieu_chinh», độ khớp kịch bản.

Vì sao có tệp này: kịch bản `rct_bat_cheo` (gia_lap_bien_the_kho) là kịch bản trọn vòng đầu tiên cho thử nghiệm bắt
chéo. Nếu bộ sinh `_sinh_bat_cheo` sinh sai mô hình (vd hiệu ứng điều kiện không đổi chiều theo trình tự, hiệu ứng
người tách theo giai đoạn) thì G6 vẫn chạy ra một số β — nhưng số đó không còn là hiệu ứng điều trị τ mà bộ tính
Julious 2004 (PMID 15195324) đã dùng để tính cỡ mẫu, và mọi chốt sau G6 đo trên dữ liệu sai mô hình. Các ca dưới đây
khoá: (1) phân tích Hills–Armitage (hồi quy nửa hiệu số theo trình tự) khôi phục đúng τ và hiệu ứng giai đoạn π; (2)
biến thiên trong người của nửa hiệu số đúng σw/√2 (giả định của bộ tính); (3) cột calc để trống cho G6; (4) thước đo
«md_hieu_chinh» chỉ đọc hệ số β của mô hình TUYẾN TÍNH; (5) tham số kịch bản khớp nhau giữa G1, G3 và bộ sinh.
"""

from __future__ import annotations

import json
import random
import re
import statistics
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import bien_the_thiet_ke as BTTK  # noqa: E402
import gia_lap_bien_the_kho as BTK  # noqa: E402
import gia_lap_tron_vong as TV  # noqa: E402
import kiem_de_cuong_nop_hoi_dong as KDC  # noqa: E402
import run_g3_auto as G3  # noqa: E402

KB = BTK.kich_ban_kho()["rct_bat_cheo"]
BC = KB["bien_the"]["bat_cheo"]


def _sinh(n: int, hat: int = 20261204) -> list:
    rows = [{} for _ in range(n)]
    TV._sinh_bat_cheo(rows, BC, "trinh_tu", random.Random(hat))
    return rows


def _nua_hieu(rows: list, k: str) -> tuple:
    c1, c2 = BC["cot"][k]
    d = {t: [(r[c1] - r[c2]) / 2 for r in rows if r["trinh_tu"] == t] for t in (0, 1)}
    return d[0], d[1]


@pytest.fixture(scope="module")
def lon() -> list:
    return _sinh(4000)


@pytest.mark.parametrize("k", ["ha_ttr", "ha_tt"])
def test_hills_armitage_khoi_phuc_hieu_ung_dieu_tri(lon, k):
    """β của trình tự trong hồi quy nửa hiệu số = hiệu trung bình nửa hiệu số giữa hai trình tự = τ (tối − sáng)."""
    d0, d1 = _nua_hieu(lon, k)
    beta = statistics.fmean(d1) - statistics.fmean(d0)
    tau = float(BC["hieu_ung"][k])
    # SE ≈ (σw/√2)·√(1/2000 + 1/2000): 0,18 (tâm trương) · 0,27 (tâm thu) ⇒ ngưỡng ≈ 3,5 SE
    assert abs(beta - tau) < (0.65 if k == "ha_ttr" else 0.95), (k, beta, tau)


@pytest.mark.parametrize("k", ["ha_ttr", "ha_tt"])
def test_hieu_ung_giai_doan_tach_khoi_dieu_tri(lon, k):
    """Trung bình (gđ 2 − gđ 1) gộp hai trình tự = π: hiệu ứng điều trị triệt tiêu vì hai trình tự cân bằng."""
    c1, c2 = BC["cot"][k]
    pi = statistics.fmean(r[c2] - r[c1] for r in lon)
    assert abs(pi - float(BC["giai_doan"][k])) < 0.5, (k, pi)


@pytest.mark.parametrize("k", ["ha_ttr", "ha_tt"])
def test_bien_thien_trong_nguoi_dung_gia_dinh_julious(lon, k):
    """SD nửa hiệu số trong mỗi trình tự = σw/√2 — hiệu ứng người (σb) triệt tiêu trong hiệu hai giai đoạn. Đột biến
    tách hiệu ứng người theo từng giai đoạn làm SD tăng lên √((2σw² + 2σb²)/4)."""
    d0, d1 = _nua_hieu(lon, k)
    mong = float(BC["sd_trong"][k]) / 2 ** 0.5
    for d in (d0, d1):
        assert abs(statistics.stdev(d) - mong) < 0.45, (k, statistics.stdev(d), mong)


def test_hieu_ung_nguoi_co_that_va_tuong_quan_giua_hai_chi_so(lon):
    """Mỗi người mang một hiệu ứng riêng (σb) — tương quan hai giai đoạn của cùng chỉ số dương rõ; tâm thu và tâm
    trương cùng người tương quan (cùng nhân tố chung)."""
    def r(x, y):
        return statistics.correlation(x, y)

    t1 = [x["ha_ttr_gd1"] for x in lon]
    assert r(t1, [x["ha_ttr_gd2"] for x in lon]) > 0.25
    assert r(t1, [x["ha_tt_gd1"] for x in lon]) > 0.15


def test_trinh_tu_can_bang_cot_calc_trong_bien_co_nhi_phan():
    for n in (74, 75):
        rows = _sinh(n, hat=7)
        assert sum(r["trinh_tu"] for r in rows) == n // 2
    rows = _sinh(400, hat=11)
    for r in rows:
        for k, cot in BC["cot"].items():
            lo, hi = BC["khoang"][k]
            assert all(isinstance(r[c], int) and lo <= r[c] <= hi for c in cot)
        assert all(r[c] is None for c in BC["calc"])  # nửa hiệu số tính SAU khoá ở G6 (bien_phai_sinh)
        assert all(r[c] in (0, 1) for c in BC["bien_co"])
    for cot, p in BC["bien_co"].items():
        assert abs(statistics.fmean(r[cot] for r in rows) - p) < 0.06


def test_cung_hat_cung_du_lieu():
    assert _sinh(50, hat=3) == _sinh(50, hat=3)


def test_ap_bien_the_goi_bo_sinh_bat_cheo():
    """Đường thật của trọn vòng: `_ap_bien_the` đọc khối «bat_cheo» của kịch bản và gọi bộ sinh — thiếu nhánh này thì
    cột giai đoạn giữ dữ liệu sinh chung (không có hiệu ứng điều kiện đổi chiều theo trình tự)."""
    rows = [{} for _ in range(40)]
    TV._ap_bien_the(rows, KB["bien_the"], None, "trinh_tu", KB["pi"]["G3"], random.Random(5))
    assert sum(r["trinh_tu"] for r in rows) == 20
    assert all(isinstance(r[c], int) for r in rows for cot in BC["cot"].values() for c in cot)
    assert all(r[c] is None for r in rows for c in BC["calc"])


# ── thước đo «md_hieu_chinh»
def _tom(tmp_path: Path, mv: dict) -> SimpleNamespace:
    (tmp_path / "G6_analysis_summary.json").write_text(
        json.dumps({"dac_ta_phan_tich": {"group": "trinh_tu"}, "multivariate": mv}), encoding="utf-8", newline="\n")
    return SimpleNamespace(out=tmp_path, kb=KB, _chinh_gan_da_tri=lambda: False)


def test_md_hieu_chinh_doc_beta_cua_bien_nhom_mo_hinh_tuyen_tinh(tmp_path):
    assert "md_hieu_chinh" in TV.TronVong.THUOC_DO
    kq = [{"variable": "tuoi", "beta": 0.1, "CI_95": [0.0, 0.2], "p": 0.04},
          {"variable": "trinh_tu", "beta": -4.27, "CI_95": [-6.1, -2.4], "p": 0.0001}]
    u = TV.TronVong._uoc_luong(_tom(tmp_path, {"model": "linear", "results": kq}), "md_hieu_chinh", "G6")
    assert u == {"uoc": -4.27, "ci": [-6.1, -2.4], "p": 0.0001, "nguon": "G6_table4_multivariate.txt", "so_le": 2}


@pytest.mark.parametrize("mv", [
    {"model": "logistic", "results": [{"variable": "trinh_tu", "beta": -4.0, "OR_adj": 0.5, "CI_95": [0.3, 0.8]}]},
    {"results": [{"variable": "trinh_tu", "beta": -4.0, "CI_95": [-6, -2]}]},  # không khai mô hình ⇒ không đoán
    {"model": "linear", "results": [{"variable": "trinh_tu", "beta": -4.0, "CI_95": [-6, None]}]},
    {"model": "linear", "results": [{"variable": "tuoi", "beta": 0.1, "CI_95": [0, 0.2]}]},
])
def test_md_hieu_chinh_khong_xanh_gia(tmp_path, mv):
    """Logistic (β là log-odds), không khai mô hình, KTC thiếu, hay không có biến nhóm ⇒ không có thước đo."""
    assert not TV.TronVong._uoc_luong(_tom(tmp_path, mv), "md_hieu_chinh", "G6")


# ── độ khớp của kịch bản
def test_kich_ban_khop_giua_g1_g3_va_bo_sinh():
    g1 = KB["pi"]["G1"]["bien_the_thiet_ke"]
    g3 = KB["pi"]["G3"]
    ts = g1["co_mau"]["tham_so"]
    assert g1["ma"] == "crossover" and KB["thiet_ke"] == "rct"
    assert ts["sd_trong"] == g3["sd"] == BC["sd_trong"]["ha_ttr"]
    assert ts["hieu_ung"] == g3["effect_size"] == abs(BC["hieu_ung"]["ha_ttr"])
    meta = {"gate_params": {"G1": {BTTK.KHOA_G1: g1}}}
    kq = G3.ap_co_mau_bien_the(meta, "rct", g3["alpha"], g3["power"], g3["dropout"], 100)["ket_qua"]
    assert kq["n"] == BTK.BAT_CHEO["n_phan_tich"] == 66
    assert -(-kq["n"] // (1 - g3["dropout"])) == g3["confirmed_n"] == BTK.BAT_CHEO["n_tuyen"]


def test_kich_ban_khong_kich_hoat_phan_tich_ton_hai_theo_trinh_tu():
    """Biến cố bất lợi khai THEO ĐIỀU KIỆN (tối/sáng): `_dac_ta_rct` không dựng thêm phân tích tổn hại «theo nhóm» —
    với bắt chéo, nhóm là trình tự, so sánh tổn hại theo trình tự sai đơn vị phân tích. 05/12/2026: hai biến mang vai
    «ton_hai» của ma trận (trước là «mo_ta» + tên lệch danh sách cứng); chặn nhờ phân tích §15 dạng tỷ lệ đã có."""
    ten = {b[0] if isinstance(b, (list, tuple)) else b.get("ten") for b in KB["bien_so"]["bo_bien"]}
    assert set(BC["bien_co"]) <= ten
    assert {d[3] for d in KB["bien_so"]["ma_tran"] if d[2] == "ton_hai"} == set(BC["bien_co"])

    class _O:
        thiet_ke, kb = "rct", KB
        _DUOI_TON_HAI = TV.TronVong._DUOI_TON_HAI
        _ten_ton_hai = TV.TronVong._ten_ton_hai
        _bien_ton_hai = TV.TronVong._bien_ton_hai
        _dac_ta_rct = TV.TronVong._dac_ta_rct

    ts = {"outcome": "nua_hieu_gd", "group": "trinh_tu"}
    ds = [{"id": "MT1_chinh", "vai": "chinh", "tham_so": ts},
          *[dict(pt) for pt in KB["ho_so_tron_vong"]["g6"] if pt.get("sap_muc") == "§15"]]
    _O()._dac_ta_rct(ts, ds)
    assert [pt["id"] for pt in ds if pt.get("sap_muc") == "§15"] == ["TH_dieu_kien"]


def test_ma_tran_co_dinh_nghia_thay_the_cung_khai_niem():
    """SAP §9 đòi định nghĩa thay thế của kết cục chính — thiếu thì sinh mục làm tay. Kịch bản khai nửa hiệu số tâm
    thu (cùng khái niệm huyết áp) với căn cứ."""
    # dòng ma trận: (mục tiêu, khái niệm, vai trò, biến, kiểu, mã, cách đo/căn cứ, neo SAP)
    mt = {d[2]: d for d in KB["bien_so"]["ma_tran"]}
    chinh, thay = mt["ket_cuc_chinh"], mt["dinh_nghia_thay_the"]
    assert thay[1] == chinh[1]  # cùng khái niệm ⇒ SAP §9 nhận là định nghĩa thay thế của kết cục chính
    assert "PMID" in thay[6]
    assert {chinh[3], thay[3]} == set(BC["calc"])  # cả hai là nửa hiệu số tính sau khoá


def test_bang_chung_nen_moi_menh_de_co_so_lieu_tu_co_trich_dan():
    """K10 của đề cương nộp tách câu ở «;» ngoài ngoặc và đòi MỖI mệnh đề mang số liệu kiểu kết quả có trích dẫn — lời
    khai bằng chứng nền của kịch bản phải tự đạt (lượt trọn vòng 04/12/2026 từng trượt vì chỉ mệnh đề đầu có PMID)."""
    es = KB["pi"]["G1"]["evidence_summary"]
    so_lieu = [m for m in KDC._menh_de(es) if KDC._SO_KET_QUA_RE.search(m)]
    assert any("RR 0,89" in m for m in so_lieu)  # mệnh đề ước lượng Cochrane được K10 nhận là số liệu kết quả
    assert all("PMID 38353289" in m for m in so_lieu), so_lieu


# ── tác hại theo TỪNG điều kiện (CONSORT 2025 mục 27, 29; CONSORT bắt chéo 2019, PMID 31366597). Lượt trọn vòng
#    04/12/2026: G6 không có phân tích tổn hại nào cho bắt chéo ⇒ bản thảo §4b chỉ là ô chờ, Bàn luận thiếu câu cân đối
#    lợi ích–tác hại (K18 CONSORT 2025 mục 29 trượt); SAP §15 chép câu «theo nhóm được phân bổ; hiệu số nguy cơ» của RCT
#    song song — sai đơn vị với bắt chéo (mỗi người nhận cả hai điều kiện).
def _th_dac_ta() -> list:
    return [a for a in KB["ho_so_tron_vong"]["g6"] if a.get("sap_muc") == "§15"]


def test_dac_ta_g6_co_ty_le_ton_hai_theo_tung_dieu_kien():
    import run_g7_auto as G7  # noqa: PLC0415

    th = _th_dac_ta()
    assert len(th) == 1, th
    assert th[0]["vai"] == "phu" and th[0]["sap_neo"] == "Cách phân tích tổn hại" and G7._la_ton_hai(th[0])
    assert th[0]["tham_so"] == {"ty_le": list(BC["bien_co"])}  # tỷ lệ từng điều kiện — không so theo trình tự


def _tra_loi_g4(khoa: str) -> str:
    """Câu trả lời ĐẦU TIÊN khớp — đúng thứ tự `TronVong.g4`: hồ sơ kịch bản trước, câu chung của RCT sau."""
    tl = [*KB["ho_so_tron_vong"]["tra_loi_G4"], *TV.TRA_LOI_G4_RCT]
    return next(v for m, v in tl if re.search(m, khoa))


def test_sap_15_theo_dieu_kien_thang_cau_rct_song_song():
    cach = _tra_loi_g4("cach phan tich ton hai")
    assert "từng điều kiện" in cach.casefold() and "wilson" in cach.casefold()
    assert "nhóm được phân bổ" not in cach and "hiệu số nguy cơ" not in cach
    dinh_nghia = _tra_loi_g4("dinh nghia ton hai (harms)")
    assert "chóng mặt" in dinh_nghia and "180/110" not in dinh_nghia  # biến cố của thuốc hạ áp, không của tin nhắn


@pytest.fixture
def th_g6(tmp_path):
    """Thư mục đề tài giả có đặc tả G6 + tóm tắt và bảng 1b do CHÍNH run_stats_analysis sinh (7/66 và 5/66)."""
    import chay_sap_g6 as CS6  # noqa: PLC0415
    import pandas as pd  # noqa: PLC0415
    import run_stats_analysis as RSA  # noqa: PLC0415

    toi, sang = BC["bien_co"]
    df = pd.DataFrame({toi: [1] * 7 + [0] * 59, sang: [1] * 5 + [0] * 61})
    ds = [RSA.ty_le_wilson_cum(df, c) for c in (toi, sang)]
    ghi = {CS6.TEP_DAC_TA: json.dumps({"phan_tich": _th_dac_ta()}, ensure_ascii=False),
           "G6_TH_dieu_kien_analysis_summary.json": json.dumps({"ty_le": ds}, ensure_ascii=False),
           "G6_TH_dieu_kien_table1b_proportions.txt": RSA.format_ty_le_text(ds)}
    for ten, van in ghi.items():
        (tmp_path / ten).write_text(van, encoding="utf-8", newline="\n")
    o = object.__new__(TV.TronVong)
    o.out, o.kb, o.thiet_ke = tmp_path, KB, "rct"
    return o


def test_uoc_luong_ty_le_chep_dung_bang_1b(th_g6):
    """Dòng tác hại của bảng G6.5: % + KTC Wilson của đúng cột, nguồn là bảng 1b — dien_giai_ket_qua đối chiếu từng số
    với tệp nguồn, nên số phải truy được về bảng in phần trăm của G6."""
    import dien_giai_ket_qua as DG  # noqa: PLC0415

    u = th_g6._uoc_luong(f"ty_le:{list(BC['bien_co'])[0]}", "G6_TH_dieu_kien")
    assert u["nguon"] == "G6_TH_dieu_kien_table1b_proportions.txt" and u["p"] is None and u["so_le"] == 1
    assert u["uoc"] == pytest.approx(100 * 7 / 66, abs=0.01) and u["ci"][0] < u["uoc"] < u["ci"][1]
    van = (th_g6.out / u["nguon"]).read_text(encoding="utf-8")
    for x in (u["uoc"], *u["ci"]):
        assert DG._co_trong_nguon(float(th_g6._so_vn(x, 1).replace(",", ".")), 1, van), x
    assert th_g6._uoc_luong("ty_le:khong_co_cot", "G6_TH_dieu_kien") is None


def test_cau_ton_hai_theo_dieu_kien_dat_consort_29(th_g6):
    import tieu_chi_ban_thao as TCB  # noqa: PLC0415

    cau = th_g6._cau_ton_hai()
    assert "biến cố bất lợi khi uống thuốc buổi tối là 10,6% (KTC 95%" in cau
    assert "biến cố bất lợi khi uống thuốc buổi sáng là 7,6% (KTC 95%" in cau
    assert "(tổn hại)" not in cau and "nhóm can thiệp" not in cau
    can_doi = next(y for y in TCB._CONSORT["29"][2] if y.ten == "cân đối lợi ích và tác hại")
    assert re.search(can_doi.mau, cau)
    # câu nối vào mục 2 (ý nghĩa lâm sàng) của bản diễn giải — dùng chung cho G6.5 và Bàn luận G7
    van = th_g6._muc_dien_giai({"muc_2": "Hiệu {x} mmHg."}, 2, {"x": "−4,3", "cau_ton_hai": cau})
    assert van == f"Hiệu −4,3 mmHg. {cau}"


def test_khong_co_phan_tich_ton_hai_thi_khong_noi_tac_hai(th_g6):
    (th_g6.out / "G6_TH_dieu_kien_analysis_summary.json").unlink()
    assert th_g6._cau_ton_hai() == ""
