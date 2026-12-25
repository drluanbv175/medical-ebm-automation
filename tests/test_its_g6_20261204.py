# -*- coding: utf-8 -*-
"""Chuỗi thời gian ngắt quãng ở G6 (04/12/2026): loại phân tích `chuoi_thoi_gian` của phan_tich_thiet_ke_dac_thu.

Hồi quy phân đoạn REML-AR(1)-Satterthwaite bằng ĐÚNG hàm của bộ tính cỡ mẫu G3 (`hoi_quy_phan_doan`); kiểm chéo R
(nlme::gls corAR1 REML + emmeans Satterthwaite) và SPSS (MIXED /REPEATED AR1 REML) — đo 04/12/2026: Python ≡ SPSS tới
1e-7 cả bậc tự do; R lệch bậc tự do ≈0,3% (Hessian số apVar) ⇒ dung sai riêng. Nối: chay_sap_g6 (tham số, chỉ mục),
họ mô hình «its» độc quyền (hợp đồng SAP + cổng G6), hình G6, khối kết quả G7.
Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import json
import random
import statistics
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
for _p in (ROOT / "tools", ROOT / "tests"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import bieu_do_bao_cao as BB  # noqa: E402
import chay_sap_g6 as CS  # noqa: E402
import g6_quality_gate as G6Q  # noqa: E402
import hoi_quy_phan_doan as H  # noqa: E402
import hop_dong_sap as HD  # noqa: E402
import phan_tich_thiet_ke_dac_thu as P  # noqa: E402
import run_g7_auto as G7  # noqa: E402
from test_co_mau_its_20261204 import CHUOI_NGAN, CHUOI_R, R_DOC, R_MUC, R_PHI  # noqa: E402

L = "chuoi_thoi_gian"
TS = {"outcome": "ty_le", "thoi_diem": "thang", "sau_can_thiep": "sau"}


def _hang(chuoi=CHUOI_R, n_truoc=12, buoc=3, xao=True):
    h = [{"thang": buoc * i, "sau": int(i > n_truoc), "ty_le": v} for i, v in enumerate(chuoi, 1)]
    if xao:
        random.Random(7).shuffle(h)
    return h


# ─────────────────────────────── tính toán ───────────────────────────────
def test_tinh_sap_xep_theo_thoi_diem_va_khop_ham_g3():
    kq = P.tinh(L, _hang(), TS)
    goc = H.hoi_quy_phan_doan(CHUOI_R, 12)
    for k in ("muc", "doc", "doc_truoc", "doc_sau"):
        assert kq[k]["uoc"] == pytest.approx(goc[k]["uoc"], rel=1e-12), k
    assert kq["muc"]["uoc"] == pytest.approx(R_MUC[0], rel=1e-6)
    assert kq["doc"]["se"] == pytest.approx(R_DOC[1], rel=1e-6)
    assert kq["rho"] == pytest.approx(R_PHI, abs=1e-6)
    assert (kq["n"], kq["n_truoc"], kq["n_sau"]) == (24, 12, 12)
    assert (kq["khoang_cach"], kq["thoi_diem_dau"], kq["thoi_diem_can_thiep"], kq["thoi_diem_cuoi"]) == (3, 3, 39, 72)
    assert kq["doc_sau"]["uoc"] == pytest.approx(kq["doc_truoc"]["uoc"] + kq["doc"]["uoc"], rel=1e-9)
    assert "34454418" in " ".join(kq["nguon"]) and "27283160" in " ".join(kq["nguon"])
    for g, doan in (("truoc", CHUOI_R[:12]), ("sau", CHUOI_R[12:])):    # mức nền để đặt mức thay đổi vào (25/12/2026)
        assert (kq[f"tb_{g}"], kq[f"sd_{g}"]) == pytest.approx((statistics.fmean(doan), statistics.stdev(doan)))


@pytest.mark.parametrize("sua, mau", [
    (lambda h: h.append({"thang": 3, "sau": 0, "ty_le": 1.0}), "cùng thời điểm"),
    (lambda h: h[0].update(thang=1000), "không cách đều"),
    (lambda h: next(r for r in h if r["thang"] == 30).update(sau=1), "liền mạch"),
    (lambda h: h[0].update(sau=2), "phải là 0"),
    (lambda h: h[0].update(ty_le="cao"), "phải là số"),
])
def test_tu_choi_du_lieu_khong_hop_le(sua, mau):
    h = _hang(xao=False)
    sua(h)
    with pytest.raises(P.TuChoi, match=mau):
        P.tinh(L, h, TS)


def test_duoi_ba_diem_moi_giai_doan_bi_tu_choi_epoc():
    with pytest.raises(P.TuChoi, match="EPOC"):
        P.tinh(L, _hang(CHUOI_R[:14], n_truoc=12), TS)


def test_chuoi_ngan_san_df_va_canh_bao():
    kq = P.tinh(L, _hang(CHUOI_NGAN, n_truoc=3), TS)
    assert kq["muc"]["df"] == 2.0 and kq["muc"]["df_tho"] < 2
    assert "muc" in kq["san_df"] and any("dưới 2" in c for c in kq["canh_bao"])
    assert any("< 12" in c for c in kq["canh_bao"])
    py = P.cac_so_doi_chieu(L, kq)
    # R/SPSS không áp sàn Turner ⇒ đối chiếu bậc tự do CHƯA chặn
    assert py["df_muc"] == kq["muc"]["df_tho"] < 2
    md = P.md_ket_qua("x", "G6", L, kq, None)
    assert "(sàn; Satterthwaite" in md and "Thay đổi mức ngay sau can thiệp" in md and "Cảnh báo" in md


def test_dai_luong_doi_chieu_du_muoi_khoa():
    py = P.cac_so_doi_chieu(L, P.tinh(L, _hang(), TS))
    assert set(py) == {"rho", *(f"{k}_{x}" for k in ("muc", "doc", "doc_truoc") for x in ("uoc", "se")),
                       "df_muc", "df_doc", "df_doc_truoc"}


def test_dung_sai_rieng_cua_r_cho_bac_tu_do():
    py = P.cac_so_doi_chieu(L, P.tinh(L, _hang(), TS))
    r = dict(py, df_muc=R_MUC[2], df_doc=R_DOC[2])  # bậc tự do emmeans (Hessian số) — lệch ≈0,3%
    assert P.so_khop(py, r)["trang_thai"] == "LECH"
    assert P.so_khop(py, r, dung_sai=P.DUNG_SAI_R[L])["trang_thai"] == "KHOP"
    # ước lượng/sai số chuẩn vẫn so chặt 1e-6 dù có dung sai riêng
    assert P.so_khop(py, dict(r, muc_se=py["muc_se"] * 1.001), dung_sai=P.DUNG_SAI_R[L])["trang_thai"] == "LECH"


# OXML thu gọn — đúng cấu trúc SPSS 31 xuất qua OMS ngày 04/12/2026 (chuỗi tham chiếu)
OXML = """<?xml version="1.0" encoding="UTF-8"?>
<outputTree xmlns="http://www.ibm.com/software/analytics/spss/xml/oms"><command command="Mixed">
<pivotTable subType="Parameter Estimates" text="Estimates of Fixed Effects"><dimension axis="row" text="Parameter">
<category text="Intercept"><dimension axis="column" text="Statistics"><category text="Estimate"><cell number="9.6568"/>
</category><category text="Std. Error"><cell number="0.9046"/></category><category text="df"><cell number="2.7558"/>
</category></dimension></category>
<category text="its_t"><dimension axis="column" text="Statistics"><category text="Estimate">
<cell number="0.13742661484428"/></category><category text="Std. Error"><cell number="0.12152871133363"/></category>
<category text="df"><cell number="3.1459878801133"/></category><category text="t"><cell number="1.13"/></category>
</dimension></category>
<category text="its_x"><dimension axis="column" text="Statistics"><category text="Estimate">
<cell number="0.68374348322775"/></category><category text="Std. Error"><cell number="1.1543900610222"/></category>
<category text="df"><cell number="4.8799404154008"/></category></dimension></category>
<category text="its_tx"><dimension axis="column" text="Statistics"><category text="Estimate">
<cell number="0.21970775197714"/></category><category text="Std. Error"><cell number="0.17663284924057"/></category>
<category text="df"><cell number="2.3925666884903"/></category></dimension></category>
</dimension></pivotTable>
<pivotTable subType="Covariance Parameter Estimates"><dimension axis="row" text="Parameter">
<group text="Repeated Measures"><category text="AR1 diagonal"><dimension axis="column" text="Statistics">
<category text="Estimate"><cell number="1.6080298822363"/></category></dimension></category>
<category text="AR1 rho"><dimension axis="column" text="Statistics"><category text="Estimate">
<cell number="0.19689411755572"/></category></dimension></category></group></dimension></pivotTable>
</command></outputTree>"""


def test_doc_oxml_spss_va_khop_python_ca_bac_tu_do(tmp_path):
    p = tmp_path / "kq.xml"
    p.write_text(OXML, encoding="utf-8", newline="\n")
    sp = P._doc_kq_spss(p, L)
    assert sp["muc_uoc"] == 0.68374348322775 and sp["doc_uoc"] == 0.21970775197714
    assert sp["doc_truoc_se"] == 0.12152871133363 and sp["rho"] == 0.19689411755572
    py = P.cac_so_doi_chieu(L, P.tinh(L, _hang(), TS))
    assert P.so_khop(py, sp, P.dai_luong_spss(L, py)) == {"trang_thai": "KHOP", "lech": [], "so_dai_luong": 10}
    # thiếu hàng ⇒ không có khoá (không gán 0) ⇒ LECH «thiếu»
    p.write_text(OXML.replace('text="its_tx"', 'text="khac"'), encoding="utf-8", newline="\n")
    kq = P.so_khop(py, P._doc_kq_spss(p, L))
    assert kq["trang_thai"] == "LECH" and "doc_uoc: thiếu" in kq["lech"]


def test_cu_phap_r_va_spss_dung_mo_hinh(tmp_path):
    r = P.kich_ban_r(L, TS, tmp_path / "d.csv", tmp_path / "r.txt")
    for x in ("corAR1(form = ~ its_t)", 'method = "REML"', 'mode = "satterthwaite"', 'order(df[["thang"]])',
              'ghi("df_doc_truoc"'):
        assert x in r, x
    sps = P.kich_ban_spss(L, TS, tmp_path / "d.csv", tmp_path / "kq.xml")
    for x in ("SET OLANG=ENGLISH.", "SORT CASES BY thang (A).", "COVTYPE(AR1)", "/METHOD=REML", "FORMAT=OXML",
              "COMPUTE its_tx = (its_t - (its_n0 + 1)) * its_x."):
        assert x in sps, x


def _co_r_nlme() -> bool:
    try:
        import cau_noi_r as CR

        rs = CR.tim_r()
        return subprocess.run([str(rs), "-e", "library(nlme); library(emmeans)"], capture_output=True,
                              timeout=120).returncode == 0
    except Exception:  # noqa: BLE001
        return False


def _co_spss() -> bool:
    try:
        import cau_noi_spss as S

        return bool(S.tim_spss())
    except Exception:  # noqa: BLE001
        return False


@pytest.mark.skipif(not _co_r_nlme(), reason="máy không có R + nlme + emmeans")
def test_kiem_cheo_r_song_khop(tmp_path):
    h = _hang()
    py = P.cac_so_doi_chieu(L, P.tinh(L, h, TS))
    kc = P.kiem_cheo(L, TS, h, tmp_path, "G6", py)
    assert kc["phan_mem"]["r"]["trang_thai"] == "KHOP", kc["phan_mem"]["r"]
    assert (tmp_path / "r" / "G6_chuoi_thoi_gian.R").is_file()
    if _co_spss():
        assert kc["phan_mem"]["spss"]["trang_thai"] == "KHOP", kc["phan_mem"]["spss"]
        assert "<ket_qua.xml>" in (tmp_path / "spss" / "G6_chuoi_thoi_gian.sps").read_text(encoding="utf-8")


# ─────────────────────────────── nối vào chay_sap_g6 ───────────────────────────────
def test_chay_sap_g6_nhan_loai_va_tham_so(tmp_path):
    assert set(CS.DAC_THU) == set(P.LOAI)
    assert CS.THAM_SO["thoi_diem"][0] == "--thoi-diem" and CS.THAM_SO["sau_can_thiep"][0] == "--sau-can-thiep"
    dt = {"phan_tich": [{"id": "G6_01", "vai": "chinh", "sap_muc": "§4", "mo_ta": "ITS",
                         "tham_so": {"loai_dac_thu": L, "outcome": "ty_le", "thoi_diem": "thang"}}]}
    loi = CS.kiem_dac_ta(tmp_path, dt).get("loi") or []
    assert any("thiếu tham số: sau_can_thiep" in x for x in loi), loi
    dt["phan_tich"][0]["tham_so"]["sau_can_thiep"] = "sau"
    assert not [x for x in CS.kiem_dac_ta(tmp_path, dt).get("loi") or [] if x.startswith("G6_01")]
    ds = CS.doi_so_run_stats(dt["phan_tich"][0])
    assert ds[ds.index("--loai") + 1] == L and ds[ds.index("--sau-can-thiep") + 1] == "sau"


def test_chi_muc_g6_doc_nhanh_its():
    kq = P.tinh(L, _hang(), TS)
    u = CS._tom_tat_uoc_luong({"n_total": 24, "loai_dac_thu": L, "dac_thu": kq})
    assert u["chuoi_thoi_gian"]["muc"]["uoc_luong"] == kq["muc"]["uoc"]
    s = CS.dinh_dang_uoc_luong(u)
    assert s.startswith("Thay đổi mức 0,68") and "thay đổi độ dốc 0,22" in s and "12 + 12 điểm" in s


# ─────────────────────────────── họ mô hình: hợp đồng SAP + cổng G6 ───────────────────────────────
SAP4_ITS = ("Hồi quy phân đoạn (segmented regression) của chuỗi thời gian ngắt quãng, ước lượng bằng REML với sai số "
            "AR(1), bậc tự do Satterthwaite; mô hình tuyến tính tổng quát.")


def test_ho_its_doc_quyen_trong_hop_dong_sap():
    assert HD.ho_mo_hinh(SAP4_ITS) == {"its"}
    assert HD.ho_mo_hinh("Phân tích gộp hiệu ứng ngẫu nhiên REML") == {"meta"}  # họ cũ không đổi


def test_cong_g6_doi_chieu_its():
    tom = {"loai_dac_thu": L, "dac_thu": P.tinh(L, _hang(), TS)}
    assert G6Q.ho_mo_hinh_tom_tat(tom) == {"its"}
    dat, _ = G6Q.doi_chieu_hop_dong_da_chay({"phan_tich_chinh": {"ho_mo_hinh": ["its"]}}, tom)
    assert dat is True
    dat, ct = G6Q.doi_chieu_hop_dong_da_chay({"phan_tich_chinh": {"ho_mo_hinh": ["linear"]}}, tom)
    assert dat is False and "its" in ct
    # script: gls corAR1 là họ its; OLS lm() không thuộc SAP ITS (họ độc quyền)
    assert G6Q._ho_mo_hinh_script("f <- gls(y ~ t, correlation = corAR1(form = ~ t))")[0] == "its"
    assert G6Q._ho_mo_hinh_script("f <- lm(y ~ t)")[0] not in HD.ho_mo_hinh(SAP4_ITS)


# ─────────────────────────────── hình G6 + khối G7 ───────────────────────────────
def test_hinh_chuoi_thoi_gian_khop_va_phan_thuc(tmp_path):
    kq = H.hoi_quy_phan_doan(CHUOI_R, 12)
    b0, b1, b2, b3 = kq["he_so"]
    h = BB.ve_chuoi_thoi_gian([3 * i for i in range(1, 25)], CHUOI_R, 12, kq["he_so"], tmp_path / "its", "y", "t")
    assert (tmp_path / "its.png").is_file()
    assert h["phan_thuc"][-1] == pytest.approx(b0 + b1 * 24)
    assert h["khop"][12] - h["phan_thuc"][12] == pytest.approx(b2)  # điểm sau đầu tiên: đúng β2
    assert h["khop"][-1] - h["phan_thuc"][-1] == pytest.approx(b2 + b3 * 11)
    assert h["moc_can_thiep"] == 37.5


def test_khoi_g7_chep_nguyen_van_so_g6():
    kq = P.tinh(L, _hang(), TS)
    ra = G7._khoi_dac_thu_g6(L, kq, "G6_analysis_summary.json")
    vb = "\n".join(ra)
    assert "Thay đổi mức ngay sau can thiệp" in vb and repr(kq["muc"]["uoc"]) in vb
    assert G7.kiem_so_trich_g6(vb, json.dumps({"dac_thu": kq}, ensure_ascii=False)) == []


def test_cli_tu_choi_khi_thieu_tham_so(capsys):
    assert P.main(["--study", "khong-co", "--loai", L, "--outcome", "y", "--thoi-diem", "t"]) == 2
    assert "thiếu tham số: sau_can_thiep" in capsys.readouterr().out


def test_kiem_cheo_noi_dung_sai_r_ngoai_tuyen(tmp_path, monkeypatch):
    """Không cần R: lượt Rscript giả ghi đúng số Python, chỉ bậc tự do lệch 0,3% như emmeans thật ⇒ KHOP chỉ khi
    kiem_cheo truyền DUNG_SAI_R; SPSS vắng ⇒ KHONG_DO_DUOC (không bao giờ đọc thành «khớp»)."""
    import cau_noi_r as CR
    import cau_noi_spss as S

    h = _hang()
    py = P.cac_so_doi_chieu(L, P.tinh(L, h, TS))

    def r_gia(cmd, **kw):
        lech = {k: (v * 1.003 if k.startswith("df_") else v) for k, v in py.items()}
        (Path(kw["cwd"]) / "r_kq.txt").write_text("".join(f"{k}={v!r}\n" for k, v in lech.items()), encoding="utf-8",
                                               newline="\n")
        return subprocess.CompletedProcess(cmd, 0, "", "")

    def khong_spss():
        raise S.KhongDoDuoc("không có SPSS (giả lập)")

    monkeypatch.setattr(CR, "tim_r", lambda: Path("Rscript"))
    monkeypatch.setattr(P.subprocess, "run", r_gia)
    monkeypatch.setattr(S, "tim_spss", khong_spss)
    kc = P.kiem_cheo(L, TS, h, tmp_path, "G6", py)
    assert kc["phan_mem"]["r"]["trang_thai"] == "KHOP", kc["phan_mem"]["r"]
    assert kc["phan_mem"]["spss"]["trang_thai"] == "KHONG_DO_DUOC" and kc["trang_thai"] == "KHONG_DO_DUOC"
