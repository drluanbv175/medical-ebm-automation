"""Phân tích gộp mạng lưới tần suất (11/12/2026, YC-06 — biến thể network_meta_analysis đi trọn vòng G0→G10).

Giá trị kỳ vọng tính TAY: (1) tam giác A–B–C một nghiên cứu mỗi cạnh, cùng sai số chuẩn 1 — nghiệm đóng của bình phương
tối thiểu (XᵀX)⁻¹ = ⅓[[2, 1], [1, 2]], Q = (y_BA + y_CB − y_CA)²/3 (vòng không nhất quán), τ² = 0, tách nút trực tiếp
so với gián tiếp; (2) mạng hình sao (không vòng) hai nghiên cứu mỗi cạnh — NMA tần suất trùng gộp từng cặp, τ² mô men
chung = DerSimonian–Laird mở rộng (Q − df)/Σ_d(S1_d − S2_d/S1_d). Mô hình theo Rücker 2012 (PMID 26053424); tách Q theo
thiết kế Higgins 2012 (PMID 26062084); tách nút Dias 2010 (PMID 20213715); P-score Rücker và Schwarzer 2015 (PMID
26227148). Kiểm chéo R chạy THẬT kịch bản base R `kich_ban_r` khi máy có Rscript.
"""
from __future__ import annotations

import json
import math
import re
import shutil
import subprocess
import sys
from pathlib import Path
from statistics import NormalDist

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import bien_the_thiet_ke as BTTK  # noqa: E402
import bieu_do_gop_mang_luoi as BNM  # noqa: E402
import gia_dinh_mo_hinh as GD  # noqa: E402
import gia_lap_bien_the_kho as KHO  # noqa: E402
import gia_lap_tron_vong as GL  # noqa: E402
import hop_dong_sap as HDS  # noqa: E402
import kiem_gia_lap_16 as K16  # noqa: E402
import mo_hinh_gop_mang_luoi as NMA  # noqa: E402
import phan_tich_thiet_ke_dac_thu as P  # noqa: E402
import run_g6_auto as G6  # noqa: E402
import ve_bieu_do as VB  # noqa: E402

TS = {"nhan_nghien_cuu": "nc", "can_thiep_1": "t1", "can_thiep_2": "t2", "hieu_ung": "te", "sai_so": "se",
      "can_thiep_tham_chieu": "A", "huong_tot": "nho_tot"}
PHI = NormalDist().cdf


def _hang(ds):
    """ds = [(t1, t2, te, se), …] ⇒ bảng nghiên cứu hư cấu (te = t1 − t2 trên thang cộng được)."""
    return [{"nc": f"NC{i:02d}", "t1": a, "t2": b, "te": te, "se": se} for i, (a, b, te, se) in enumerate(ds, 1)]


TAM_GIAC = _hang([("B", "A", 1.0, 1.0), ("C", "A", 2.0, 1.0), ("C", "B", 0.5, 1.0)])
SAO = _hang([("B", "A", 0.0, 1.0), ("B", "A", 2.0, 1.0), ("C", "A", 1.0, 1.0), ("C", "A", 3.0, 1.0)])


def _cap(kq, khoi, a, b):
    return next(r for r in kq[khoi] if r["can_thiep"] == a and r["doi_chung"] == b)


def test_tam_giac_nghiem_dong_q_vong_va_tau2_0():
    kq = NMA.phan_tich(TAM_GIAC, TS)
    assert kq["can_thiep"] == ["A", "B", "C"] and kq["n_nghien_cuu"] == 3 and kq["n_thiet_ke"] == 3
    ba, ca, cb = (_cap(kq, "co_dinh", *x) for x in (("B", "A"), ("C", "A"), ("C", "B")))
    # d̂ = ⅓[[2, 1], [1, 2]]·Xᵀy, Xᵀy = (1 − 0,5; 2 + 0,5) ⇒ d̂_B = 3,5/3, d̂_C = 5,5/3
    assert abs(ba["te"] - 3.5 / 3) < 1e-12 and abs(ca["te"] - 5.5 / 3) < 1e-12 and abs(cb["te"] - 2 / 3) < 1e-12
    assert all(abs(r["se"] - math.sqrt(2 / 3)) < 1e-12 for r in (ba, ca, cb))
    z = NormalDist().inv_cdf(0.975)
    assert abs(ba["ci_95"][0] - (3.5 / 3 - z * math.sqrt(2 / 3))) < 1e-12
    kd = kq["khong_dong_nhat"]
    assert abs(kd["Q"] - 0.25 / 3) < 1e-12 and kd["df"] == 1 and kd["tau2"] == 0.0 and kd["I2"] == 0.0
    # τ² = 0 ⇒ hiệu ứng ngẫu nhiên trùng hiệu ứng cố định
    assert all(abs(x["te"] - y["te"]) < 1e-12 for x, y in zip(kq["co_dinh"], kq["ngau_nhien"]))
    knq = kq["khong_nhat_quan"]  # một nghiên cứu mỗi thiết kế ⇒ toàn bộ Q là giữa thiết kế
    assert knq["Q_trong"] == 0.0 and knq["df_trong"] == 0 and abs(knq["Q_giua"] - 0.25 / 3) < 1e-12
    assert knq["df_giua"] == 1


def test_tam_giac_tach_nut_truc_tiep_so_voi_gian_tiep():
    """Thiết kế «A vs B» (chiều A − B): trực tiếp −1 (se 1); gián tiếp (C − B) − (C − A) = 0,5 − 2 = −1,5 (se √2)."""
    kq = NMA.phan_tich(TAM_GIAC, TS)
    tn = {t["so_sanh"]: t for t in kq["khong_nhat_quan"]["tach_nut"]}
    assert set(tn) == {"A vs B", "A vs C", "B vs C"}
    ab = tn["A vs B"]
    assert abs(ab["truc_tiep"] + 1.0) < 1e-12 and abs(ab["gian_tiep"] + 1.5) < 1e-12
    assert abs(ab["se_gian_tiep"] - math.sqrt(2)) < 1e-12 and abs(ab["hieu"] - 0.5) < 1e-12
    assert abs(ab["se_hieu"] - math.sqrt(3)) < 1e-12 and abs(ab["p"] - 2 * (1 - PHI(0.5 / math.sqrt(3)))) < 1e-12


def test_p_score_tinh_tay_va_dao_khi_lon_tot():
    kq = NMA.phan_tich(TAM_GIAC, TS)
    se = math.sqrt(2 / 3)
    # nhỏ hơn tốt: P_A = trung bình Φ((d_B − d_A)/se), Φ((d_C − d_A)/se)
    pa = (PHI((3.5 / 3) / se) + PHI((5.5 / 3) / se)) / 2
    pc = (PHI(-(5.5 / 3) / se) + PHI(-(2 / 3) / se)) / 2
    assert abs(kq["p_score"]["A"] - pa) < 1e-12 and abs(kq["p_score"]["C"] - pc) < 1e-12
    assert kq["xep_hang"] == ["A", "B", "C"] and abs(sum(kq["p_score"].values()) - 1.5) < 1e-12
    lon = NMA.phan_tich(TAM_GIAC, dict(TS, huong_tot="lon_tot"))
    assert lon["xep_hang"] == ["C", "B", "A"] and abs(lon["p_score"]["A"] - (1 - pa)) < 1e-12


def test_sao_khong_vong_tau2_dersimonian_laird_mo_rong():
    """Hai nghiên cứu mỗi cạnh: Q_AB = Q_AC = 2, df = 4 − 2, Σ_d(S1 − S2/S1) = 1 + 1 ⇒ τ² = (4 − 2)/2 = 1;
    trọng số ngẫu nhiên 1/(1 + 1) ⇒ d_B = 1, d_C = 2, se = 1. Không vòng ⇒ không tách nút, Q giữa thiết kế = 0
    với 0 bậc tự do."""
    kq = NMA.phan_tich(SAO, TS)
    kd = kq["khong_dong_nhat"]
    assert abs(kd["Q"] - 4.0) < 1e-12 and kd["df"] == 2 and abs(kd["tau2"] - 1.0) < 1e-12 and kd["tau"] == 1.0
    assert abs(kd["I2"] - 0.5) < 1e-12
    ba, ca = _cap(kq, "ngau_nhien", "B", "A"), _cap(kq, "ngau_nhien", "C", "A")
    assert abs(ba["te"] - 1.0) < 1e-12 and abs(ca["te"] - 2.0) < 1e-12
    assert abs(ba["se"] - 1.0) < 1e-12 and abs(ca["se"] - 1.0) < 1e-12
    assert abs(_cap(kq, "co_dinh", "B", "A")["se"] - math.sqrt(0.5)) < 1e-12
    knq = kq["khong_nhat_quan"]
    assert knq["tach_nut"] == [] and abs(knq["Q_trong"] - 4.0) < 1e-12 and knq["df_giua"] == 0
    assert knq["Q_giua"] == 0.0 and knq["p_giua"] is None  # Q giữa = Q − Q trong = 4 − 4 (không vòng)
    assert [(x["thiet_ke"], x["n_nghien_cuu"], x["te"]) for x in kq["truc_tiep_thiet_ke"]] == [
        ("A vs B", 2, -1.0), ("A vs C", 2, -2.0)]


def test_q_giua_thiet_ke_la_q_tru_q_trong_thiet_ke_khi_ca_hai_duong():
    """Tách Q của mô hình cố định (Higgins 2012, PMID 26062084): Q = Q trong thiết kế + Q giữa thiết kế. Tam giác có
    thêm một nghiên cứu ở cạnh B–A: hai nghiên cứu B–A (1 và 3, se 1) ⇒ Q trong = (1 − 2)² + (3 − 2)² = 2 với 1 bậc
    tự do; Q giữa phải là phần CÒN LẠI (dương, nhỏ hơn Q) — không phải toàn bộ Q. Phép thử Python thuần: CI không có
    Rscript nên kiểm chéo R bị bỏ qua, chốt này không được dựa vào nó."""
    kq = NMA.phan_tich(_hang([("B", "A", 1.0, 1.0), ("B", "A", 3.0, 1.0), ("C", "A", 2.0, 1.0),
                              ("C", "B", 0.5, 1.0)]), TS)
    q, knq = kq["khong_dong_nhat"]["Q"], kq["khong_nhat_quan"]
    assert abs(knq["Q_trong"] - 2.0) < 1e-12 and knq["df_trong"] == 1 and knq["df_giua"] == 1
    assert 0.0 < knq["Q_giua"] < q and abs(knq["Q_giua"] - (q - 2.0)) < 1e-12


def test_tham_chieu_khac_chi_doi_dau_va_hieu_so():
    kq = NMA.phan_tich(TAM_GIAC, dict(TS, can_thiep_tham_chieu="C"))
    assert kq["can_thiep"][0] == "C" and kq["tham_chieu"] == "C"
    ac = _cap(kq, "co_dinh", "A", "C")
    assert abs(ac["te"] + 5.5 / 3) < 1e-12 and abs(ac["se"] - math.sqrt(2 / 3)) < 1e-12


@pytest.mark.parametrize("hang,ts,chu", [
    (_hang([("B", "A", 1, 1), ("B", "A", 2, 1)]), TS, "dưới 3 can thiệp"),
    (_hang([("B", "A", 1, 1), ("D", "C", 2, 1), ("C", "A", 1, 1)])[:2], TS, "không liên thông"),
    ([{"nc": "X", "t1": "B", "t2": "A", "te": 1, "se": 1}, {"nc": "X", "t1": "C", "t2": "A", "te": 1, "se": 1},
      {"nc": "Y", "t1": "C", "t2": "B", "te": 1, "se": 1}], TS, "nhiều dòng"),
    (_hang([("B", "A", 1, 0), ("C", "A", 1, 1), ("C", "B", 1, 1)]), TS, "sai số chuẩn phải dương"),
    (_hang([("B", "B", 1, 1), ("C", "A", 1, 1), ("C", "B", 1, 1)]), TS, "chính nó"),
    (_hang([("B", "A", "abc", 1), ("C", "A", 1, 1), ("C", "B", 1, 1)]), TS, "không phải số"),
    (TAM_GIAC, dict(TS, can_thiep_tham_chieu="Z"), "tham chiếu"),
    (TAM_GIAC, dict(TS, huong_tot="tang"), "hướng"),
    (TAM_GIAC, dict(TS, sai_so=""), "thiếu cột"),
])
def test_tu_choi_khong_doan(hang, ts, chu):
    with pytest.raises(NMA.TuChoi, match=chu):
        NMA.phan_tich(hang, ts)


def test_dong_trong_bi_bo_qua_va_khoa_doi_chieu():
    kq = NMA.phan_tich(TAM_GIAC + [{"nc": "", "t1": "", "t2": "", "te": "", "se": ""}], TS)
    so = NMA.so_doi_chieu(kq)
    assert kq["n_nghien_cuu"] == 3 and set(NMA.ten_khoa_doi_chieu(TS)) <= set(so)
    assert {"te_1", "se_1", "te_2", "se_2", "tt_1", "tt_2", "tt_3"} <= set(so) and so["n_nghien_cuu"] == 3
    assert abs(so["tt_1"] + 1.0) < 1e-12  # thiết kế «A vs B» chiều A − B


#: tên can thiệp CÓ DẤU như đề tài thật (lượt trọn vòng 3: R hỏng sắp xếp thiết kế khi tên có «Giả dược»)
CO_DAU = _hang([("SGLT2i", "Giả dược", -0.4, 0.1), ("GLP-1 RA", "Giả dược", -0.1, 0.12),
                ("DPP-4i", "Giả dược", 0.0, 0.1),
                ("SGLT2i", "DPP-4i", -0.3, 0.2), ("GLP-1 RA", "DPP-4i", -0.2, 0.25), ("SGLT2i", "GLP-1 RA", -0.2, 0.2),
                ("SGLT2i", "Giả dược", -0.3, 0.15)])


@pytest.mark.skipif(shutil.which("Rscript") is None, reason="máy không có Rscript")
@pytest.mark.parametrize("hang,ts", [(TAM_GIAC, TS), (SAO, TS), (_hang([
    ("B", "A", 0.3, 0.2), ("B", "A", 0.9, 0.3), ("C", "A", 1.1, 0.25), ("C", "B", 0.2, 0.4), ("D", "C", -0.4, 0.3),
    ("D", "A", 0.5, 0.35), ("D", "B", 0.1, 0.5), ("C", "A", 0.4, 0.2)]), TS),
    (CO_DAU, {**TS, "can_thiep_tham_chieu": "Giả dược"})])
def test_r_doc_lap_khop_python(tmp_path, hang, ts):
    csv = tmp_path / "nc.csv"
    csv.write_text("nc,t1,t2,te,se\n" + "".join(f"{r['nc']},{r['t1']},{r['t2']},{r['te']},{r['se']}\n" for r in hang),
                   encoding="utf-8", newline="\n")
    dau = (f'df <- read.csv("{csv.as_posix()}", stringsAsFactors = FALSE)\n'
           'ghi <- function(k, v) cat(k, "=", format(v, digits = 17), "\\n")\n')
    (tmp_path / "nma.R").write_text(dau + NMA.kich_ban_r(ts), encoding="utf-8", newline="\n")
    ra = subprocess.run(["Rscript", str(tmp_path / "nma.R")], capture_output=True, text=True, timeout=120, check=True)
    r = {d.split("=")[0].strip(): float(d.split("=")[1]) for d in ra.stdout.splitlines()
         if re.match(r"^[A-Za-z0-9_]+ = [-+0-9.eE]+\s*$", d)}
    so = NMA.so_doi_chieu(NMA.phan_tich(hang, ts))
    assert set(r) == set(so)
    for k, v in so.items():
        assert abs(r[k] - v) <= 1e-9 * max(1.0, abs(v)), (k, r[k], v)


# ── Thang log: trình bày exp(hiệu ứng) — mọi phép tính vẫn trên thang log ─────────────────────────────────────────────
def test_thang_log_them_exp_dung_ktc_va_tu_choi_thang_la():
    kq_c = NMA.phan_tich(TAM_GIAC, TS)
    kq_l = NMA.phan_tich(TAM_GIAC, {**TS, "thang_hieu_ung": "log"})
    assert kq_c["thang"] == "cong" and kq_l["thang"] == "log"
    assert all("exp" not in r for r in kq_c["ngau_nhien"])
    for rc, rl in zip(kq_c["ngau_nhien"], kq_l["ngau_nhien"]):
        assert rc["te"] == rl["te"] and rc["ci_95"] == rl["ci_95"]  # thang không đổi phép tính
        assert rl["exp"] == [math.exp(rl["te"]), math.exp(rl["ci_95"][0]), math.exp(rl["ci_95"][1])]
    with pytest.raises(NMA.TuChoi, match="thang hiệu ứng"):
        NMA.phan_tich(TAM_GIAC, {**TS, "thang_hieu_ung": "ti_so"})


# ── Hình: sơ đồ mạng lưới + rừng so với tham chiếu (PRISMA-NMA mục S3 · 21) ───────────────────────────────────────────
def test_hinh_mang_luoi_va_rung_ghi_so_lieu_dung(tmp_path):
    hang = TAM_GIAC + [{**r, "nc": "S" + r["nc"]} for r in SAO]  # mã nghiên cứu phải duy nhất
    kq = NMA.phan_tich(hang, {**TS, "thang_hieu_ung": "log"})
    ml = BNM.ve_mang_luoi(kq, tmp_path / "ml", "vi")
    assert (tmp_path / "ml.png").is_file() and (tmp_path / "ml.json").is_file()
    assert ml["loai"] == "nma_mang_luoi" and ml["so_nghien_cuu"] == 7
    ru = BNM.ve_rung(kq, tmp_path / "ru", "vi")
    assert ru["loai"] == "nma_forest" and ru["thang"] == "log" and ru["tham_chieu"] == "A"
    # chỉ so sánh VỚI tham chiếu, sắp theo P-score giảm dần; hiển thị = exp(log)
    assert [r["can_thiep"] for r in ru["so_voi_tham_chieu"]] in (["B", "C"], ["C", "B"])
    ps = [r["p_score"] for r in ru["so_voi_tham_chieu"]]
    assert ps == sorted(ps, reverse=True)
    for r in ru["so_voi_tham_chieu"]:
        assert r["hien_thi"] == [math.exp(r["te"]), math.exp(r["ci_95"][0]), math.exp(r["ci_95"][1])]
    ru_c = BNM.ve_rung(NMA.phan_tich(TAM_GIAC, TS), tmp_path / "ru_c", "en")
    assert ru_c["thang"] == "cong" and all(r["hien_thi"][0] == r["te"] for r in ru_c["so_voi_tham_chieu"])
    with pytest.raises(BNM.LoiBieuDo):
        BNM.ve_rung({"tham_chieu": "A", "p_score": {}, "ngau_nhien": []}, tmp_path / "x", "vi")


def test_danh_muc_hinh_gop_mang_luoi_theo_prisma_nma():
    dm = VB.DANH_MUC["gop_mang_luoi"]
    assert dm["bat_buoc"] == ["so_do_luong", "nma_mang_luoi", "nma_forest", "rob"] and "PRISMA-NMA" in dm["chuan"]
    meta = {"gate_params": {"G1": {"bien_the_thiet_ke": {"ma": "network_meta_analysis"}}}}
    assert BTTK.thiet_ke_hinh(meta) == "gop_mang_luoi"
    assert "mạng lưới" in BTTK.nhan_thiet_ke(meta)


# ── Kịch bản trọn vòng ───────────────────────────────────────────────────────────────────────────────────────────────
def test_sinh_gop_mang_luoi_tat_dinh_dung_mang_va_hoi_tu_hieu_ung_that():
    spec = KHO.kich_ban_kho()["tong_quan_gop_mang_luoi"]["bien_the"]["gop_mang_luoi"]
    a, b = GL._sinh_gop_mang_luoi(spec), GL._sinh_gop_mang_luoi(spec)
    assert a == b and len(a) == sum(x[2] for x in spec["so_sanh"])
    canh = {}
    for r in a:
        canh[(r["can_thiep_1"], r["can_thiep_2"])] = canh.get((r["can_thiep_1"], r["can_thiep_2"]), 0) + 1
        assert spec["n_tu"] <= r["n_ngau_nhien"] <= spec["n_den"] and r["rob2_tong"] in (1, 2, 3)
        # se = √(4/E), E = n × tỷ lệ năm × năm theo dõi (giả định khai trong docstring bộ sinh)
        e = r["n_ngau_nhien"] * spec["ty_le_bien_co_nam"] * r["theo_doi_nam"]
        assert abs(r["se_log_hr"] - math.sqrt(4 / e)) < 1e-4
    assert canh == {(x[0], x[1]): x[2] for x in spec["so_sanh"]}
    assert len({r["study_id"] for r in a}) == len(a) and len({r["ma_dang_ky"] for r in a}) == len(a)
    ts = {"nhan_nghien_cuu": "study_id", "can_thiep_1": "can_thiep_1", "can_thiep_2": "can_thiep_2",
          "hieu_ung": "log_hr", "sai_so": "se_log_hr", "can_thiep_tham_chieu": spec["tham_chieu"],
          "huong_tot": "nho_tot", "thang_hieu_ung": "log"}
    kq = NMA.phan_tich(a, ts)
    that = spec["log_hr_that"]
    for r in kq["ngau_nhien"]:
        if r["doi_chung"] == spec["tham_chieu"]:  # KTC 95% chứa hiệu ứng thật của kịch bản
            assert r["ci_95"][0] <= that[r["can_thiep"]] <= r["ci_95"][1], r
    assert max(kq["p_score"], key=kq["p_score"].get) == "SGLT2i"


def test_kich_ban_gop_mang_luoi_khai_dung_bien_the_va_vao_ci():
    kb = KHO.kich_ban_kho()["tong_quan_gop_mang_luoi"]
    assert kb["id_test"] == "sr_ma_gop_mang_luoi"
    g1 = kb["pi"]["G1"]
    assert g1["bien_the_thiet_ke"]["ma"] == "network_meta_analysis"
    assert set(dict(BTTK.BIEN_THE["network_meta_analysis"]["muc"])) <= set(g1["bien_the_thiet_ke"])
    chinh = next(a for a in kb["ho_so_tron_vong"]["g6"] if a["id"] == "MT1_chinh")
    assert chinh["tham_so"] == KHO.TS_GOP_MANG_LUOI
    # mọi cột bộ máy đọc đều có trong bộ biến của kịch bản
    bien = {b[0] for b in kb["bien_so"]["bo_bien"]}
    assert {chinh["tham_so"][k] for k in NMA.COT} <= bien
    assert K16.KICH_BAN["sr_ma_gop_mang_luoi"] == "tong_quan_gop_mang_luoi"
    ci = (ROOT / ".github/workflows/gia-lap-16.yml").read_text(encoding="utf-8")
    assert "kb: sr_ma_gop_mang_luoi," in ci


# ── Nối dây G4 · G6 ──────────────────────────────────────────────────────────────────────────────────────────────────
def test_hop_dong_sap_ho_gop_mang_luoi_doc_quyen_va_nhieu_nhanh_ngoai_pham_vi():
    sap4 = BTTK.BIEN_THE["network_meta_analysis"]["phuong_phap_sap4"]
    assert HDS.ho_mo_hinh(sap4) == {"gop_mang_luoi"} and HDS.phuong_phap_ngoai_pham_vi(sap4) == []
    # «phân tích gộp» trần là gộp cặp đôi — không bắt nhầm sang mạng lưới
    assert "gop_mang_luoi" not in HDS.ho_mo_hinh("Phân tích gộp hiệu ứng ngẫu nhiên REML; Hartung–Knapp")
    assert "gop_mang_luoi" not in HDS.ho_mo_hinh("[CẦN: gộp mạng lưới] Phân tích gộp hiệu ứng ngẫu nhiên")
    assert [x["ma"] for x in HDS.phuong_phap_ngoai_pham_vi("Network meta-analysis including multi-arm trials")] == [
        "gop_mang_luoi_nhieu_nhanh"]


def test_g6_nhan_ho_script_gop_mang_luoi_truoc_meta():
    import g6_quality_gate as G6Q  # noqa: PLC0415

    sc = 'kq <- gop_mang_luoi(d, "study_id", "can_thiep_1", "can_thiep_2", "log_hr", "se_log_hr")'
    assert G6Q._ho_mo_hinh_script(sc) == ["gop_mang_luoi"]
    assert "gop_mang_luoi <- function" in G6.HAM_R_GOP_MANG_LUOI


def test_g6_ap_gop_mang_luoi_theo_vai_ma_tran_va_dung_khi_thieu():
    vt = {"ket_cuc": "log_hr", "sai_so_ket_cuc": "se_log_hr", "phoi_nhiem": ["can_thiep_1", "can_thiep_2"]}
    tat = ["study_id", "log_hr", "se_log_hr", "can_thiep_1", "can_thiep_2"]
    v = {"vai_tro_ma_tran": dict(vt), "all_vars": tat}
    assert G6.ap_gop_mang_luoi(v) is None
    assert (v["nm_hieu_ung"], v["nm_sai_so"], v["nm_can_thiep_1"], v["nm_can_thiep_2"], v["nm_nhan"]) == (
        "log_hr", "se_log_hr", "can_thiep_1", "can_thiep_2", "study_id")
    assert v["covariates"] == []
    thieu = G6.ap_gop_mang_luoi({"vai_tro_ma_tran": {**vt, "phoi_nhiem": ["can_thiep_1"]}, "all_vars": tat})
    assert "đang thiếu can_thiep_2" in thieu and "không đoán theo tên biến" in thieu
    vang = G6.ap_gop_mang_luoi({"vai_tro_ma_tran": vt, "all_vars": tat[:-1]})
    assert "KHÔNG có trong từ điển G5: can_thiep_2" in vang


def test_gia_dinh_gop_mang_luoi_nhat_quan_tach_nut_va_bac_cau():
    kq = NMA.phan_tich(TAM_GIAC, TS)
    kiem = {k["kiem"]: k["ket_qua"] for k in GD._dac_thu("gop_mang_luoi", kq, {})}
    # Q giữa thiết kế p ≈ 0,77 và tách nút p ≈ 0,77 ⇒ đạt; bắc cầu không kiểm định bằng thống kê
    assert kiem == {"nhat_quan": "dat", "tach_nut": "dat", "khong_dong_nhat": "dat", "bac_cau": "thong_tin"}
    # vòng lệch: B ≈ A, C ≈ A nhưng C − B ≈ 1 (bốn thử nghiệm mỗi cạnh để τ² không nuốt hết lệch của vòng — với một
    # thử nghiệm mỗi cạnh τ² mô men hấp thụ không nhất quán và tách nút mất công suất)
    lech = NMA.phan_tich(_hang([(a, b, c + d, 0.1) for a, b, c in (("B", "A", 0.0), ("C", "A", 0.0), ("C", "B", 1.0))
                                for d in (0.0, 0.01, 0.02, 0.03)]), TS)
    k2 = {k["kiem"]: k["ket_qua"] for k in GD._dac_thu("gop_mang_luoi", lech, {})}
    assert k2["nhat_quan"] == "vi_pham" and k2["tach_nut"] == "vi_pham"
    k3 = {k["kiem"]: k["ket_qua"] for k in GD._dac_thu("gop_mang_luoi", NMA.phan_tich(SAO, TS), {})}
    assert k3["nhat_quan"] == "chua_do" and k3["tach_nut"] == "chua_do"  # mạng hình sao: không vòng


def test_g6_dac_thu_goi_dung_bo_may_va_trinh_bay_ty_so_khi_thang_log():
    ts = {**TS, "thang_hieu_ung": "log"}
    kq = P.tinh("gop_mang_luoi", TAM_GIAC, dict(ts))
    assert kq == NMA.phan_tich(TAM_GIAC, ts)
    assert P.cac_so_doi_chieu("gop_mang_luoi", kq) == NMA.so_doi_chieu(kq)
    md = "\n".join(P.md_gop_mang_luoi(kq, lambda x, n=3: f"{x:.{n}f}"))
    assert "Tỷ số, ngẫu nhiên (KTC 95%)" in md and "cột «Tỷ số» là exp(hiệu ứng ngẫu nhiên)" in md
    b = next(r for r in kq["ngau_nhien"] if r["can_thiep"] == "B" and r["doi_chung"] == "A")
    assert f"{b['exp'][0]:.3f} ({b['exp'][1]:.3f} đến {b['exp'][2]:.3f})" in md
    md_c = "\n".join(P.md_gop_mang_luoi(P.tinh("gop_mang_luoi", TAM_GIAC, dict(TS)), lambda x, n=3: f"{x:.{n}f}"))
    assert "Tỷ số" not in md_c
    assert "thang_hieu_ung" in P.LOAI_TUY_CHON["gop_mang_luoi"] and "thang_hieu_ung" in P.THAM_SO_KHONG_PHAI_COT


def test_dac_ta_g6_nhan_ten_can_thiep_tham_chieu_la_gia_tri_co_dau():
    """Lượt giả lập 11/12/2026: «can_thiep_tham_chieu» từng mang kiểu «s» (tên cột) ⇒ «Giả dược» bị từ chối, G6
    không chạy. Tên can thiệp là GIÁ TRỊ trong dữ liệu — có dấu, khoảng trắng, gạch nối; chỉ chặn nháy/gạch ngược (giá
    trị chép vào kịch bản kiểm chéo R/SPSS dạng chuỗi trích dẫn) và chuỗi dạng cờ dòng lệnh."""
    import chay_sap_g6 as CS  # noqa: PLC0415

    kieu = CS.THAM_SO["can_thiep_tham_chieu"][1]
    for ok in ("Giả dược", "GLP-1 RA", "DPP-4i"):
        assert CS._kiem_gia_tri("can_thiep_tham_chieu", kieu, ok) == [], ok
    for xau in ('Giả "dược"', "a'b", "a\\b", "--i-confirm", "", "x" * 81, "a\nb"):
        assert CS._kiem_gia_tri("can_thiep_tham_chieu", kieu, xau), xau
    assert CS._kiem_gia_tri("huong_tot", CS.THAM_SO["huong_tot"][1], "nho_tot") == []
    assert CS._kiem_gia_tri("huong_tot", CS.THAM_SO["huong_tot"][1], "tang")
    assert CS._kiem_gia_tri("thang_hieu_ung", CS.THAM_SO["thang_hieu_ung"][1], "log") == []
    assert CS._kiem_gia_tri("thang_hieu_ung", CS.THAM_SO["thang_hieu_ung"][1], "ti_so")
    assert CS.doi_so_run_stats({"tham_so": {"can_thiep_tham_chieu": "Giả dược"}}) == [
        "--can-thiep-tham-chieu", "Giả dược"]


def test_dac_ta_g6_nhan_moi_tham_so_cua_bo_may_dac_thu():
    """Lượt giả lập 6 (11/12/2026): bốn cột từng nhánh đã có ở bộ máy (`LOAI_TUY_CHON`) và CLI nhưng thiếu ở bảng
    `chay_sap_g6.THAM_SO` ⇒ đặc tả G6 bị từ chối «tham số không hỗ trợ», G6 không chạy, G6.5 sập. Mọi tham số bắt buộc
    và tuỳ chọn của MỌI loại đặc thù phải khai được trong đặc tả G6 và chuyển thành cờ dòng lệnh."""
    import chay_sap_g6 as CS  # noqa: PLC0415

    for loai, cot in list(P.LOAI.items()) + list(P.LOAI_TUY_CHON.items()):
        thieu = [k for k in cot if k not in CS.THAM_SO]
        assert not thieu, f"{loai}: {thieu}"
    ds = CS.doi_so_run_stats({"tham_so": {k: KHO.TS_GOP_MANG_LUOI[k] for k in NMA.COT_NHANH}})
    assert ds == ["--so-nguoi-1", "n_nhanh_1", "--so-nguoi-2", "n_nhanh_2", "--bien-co-1", "bien_co_1",
                  "--bien-co-2", "bien_co_2"]


# ── Đề cương nộp, G7 và vai tác giả của gộp mạng lưới (lượt trọn vòng 3–4) ──────────────────────────────
def test_sap_gop_mang_luoi_dat_tieu_chi_prisma_nma_14_s1_s2_16():
    """Câu SAP §5 của biến thể phải tự thoả các yếu tố PRISMA-NMA 14 (nhiều nhánh, cấu trúc phương sai, độ phù hợp mô
    hình), S1 (hình học, sai lệch liên quan mạng lưới, số thử nghiệm theo so sánh), S2 (đánh giá + xử lý không nhất
    quán), 16 (mạng lưới thay thế) — lượt 3 thiếu cả bốn mục ở đề cương nộp."""
    import tieu_chi_chuan_de_cuong as TCC

    van = "\n".join(BTTK.BIEN_THE["network_meta_analysis"]["sap_g4"]["tong_hop_sr"])
    for muc in ("14", "S1", "S2", "16"):
        for y in TCC._PRISMA_NMA[muc][3]:
            if y.khi:  # phân phối tiên nghiệm — chỉ khi Bayes
                continue
            assert re.search(y.mau, van, re.I | re.M), (muc, y.ten)
    assert BTTK.BIEN_THE["network_meta_analysis"]["muc_tieu_chuan_chon"] == ("mang_luoi",)
    # nhãn đậm chứa «phân tích» ở §5 là MỘT phân tích hợp đồng SAP bắt G6 phủ (lượt 4: «Phân tích bổ sung» ⇒ G6 chờ
    # làm tay); câu nhắc lại các mạng lưới của §9 không được mang nhãn đó
    nhan = [m.group(1) for d in BTTK.BIEN_THE["network_meta_analysis"]["sap_g4"]["tong_hop_sr"]
            for m in [re.match(r"- \*\*(.+?)\*\*", d)] if m]
    assert nhan and not [x for x in nhan if HDS._NHAN_PHAN_TICH.search(x)]


def test_khung_ket_qua_gop_mang_luoi_theo_prisma_nma_va_ve_duoc_do_thi(tmp_path):
    import khung_bieu_bang as KBB

    ngc = KBB.NguCanh("sr_ma", ["So sánh ba nhóm thuốc"], {}, [], [], None, False, [],
                      bien_the="network_meta_analysis")
    kh = KBB._khung_muc_tieu(ngc, 1, "So sánh ba nhóm thuốc")
    ten = " | ".join(k.ten for k in kh)
    assert "Đồ thị mạng lưới" in ten and "Bảng đấu cặp" in ten and "không nhất quán" in ten
    assert "Funnel" not in ten and "GRADE" not in ten  # khung gộp cặp đôi không được dùng
    rung = next(k for k in kh if k.dac_ta.get("kieu") == "forest")
    assert rung.dac_ta["ref"] == 1.0 and rung.dac_ta["log"] is True
    do_thi = next(k for k in kh if k.dac_ta.get("kieu") == "mang_luoi")
    assert KBB.ve_hinh(do_thi, tmp_path / "mang.png").is_file()
    ngc_cap = KBB.NguCanh("sr_ma", ["Gộp"], {}, [], [], None, False, [])
    assert "Funnel" in " | ".join(k.ten for k in KBB._khung_muc_tieu(ngc_cap, 1, "Gộp"))


def test_do_luong_nhu_nhau_khong_in_cau_nhom_nguoi_cho_tong_quan():
    import types

    import sinh_de_cuong_nop_hoi_dong as SDC

    mt = [{"vai_tro": "phoi_nhiem", "khai_niem": "Can thiệp nhánh 1"}]
    tq = types.SimpleNamespace(g1={}, thiet_ke="sr_ma", meta={}, ma_tran=mt)
    assert not any("Đo lường như nhau" in d for d in SDC.do_luong_nhu_nhau(tq))
    cn = types.SimpleNamespace(g1={}, thiet_ke="cross_sectional", meta={}, ma_tran=mt)
    assert any("Đo lường như nhau giữa các nhóm so sánh" in d for d in SDC.do_luong_nhu_nhau(cn))


def test_nhan_vai_sai_so_ket_cuc_khong_mang_chu_cua_mr():
    import run_g4_auto as G4

    nhan = dict(G4._NHAN_VAI_TRO_CAU_TRUC)
    assert "SNP" not in nhan["sai_so_ket_cuc"] and "kết cục" in nhan["sai_so_ket_cuc"]


def test_kich_ban_do_nhay_thu_hai_khac_dong_khuon_va_co_phan_tich_g6():
    kb = KHO.kich_ban_kho()["tong_quan_gop_mang_luoi"]
    hs = kb["ho_so_tron_vong"]
    kb_pi = dict(hs["tra_loi_G4"])[r"kich ban cu the"]
    assert kb_pi not in BTTK.BIEN_THE["network_meta_analysis"]["sap_g4"]["do_nhay_sr"]
    dn = [x for x in hs["g6"] if x["vai"] == "do_nhay"]
    assert {x["sap_neo"] for x in dn} == {kb_pi, *BTTK.BIEN_THE["network_meta_analysis"]["sap_g4"]["do_nhay_sr"]}
    g1 = kb["pi"]["G1"]
    assert all(x.get("chieu") for x in g1["bias_controls"]) and len(g1["bias_controls"]) == 4
    # biện pháp hứa phân tích độ nhạy phải nêu ĐÚNG điều §9 làm để thống kê viên nối được (DC-SAI-LECH SL-05)
    hua = [re.search(r"phân tích độ nhạy\s+([^;.]+)", x["bien_phap"]) for x in g1["bias_controls"]]
    neo_rob = [x["sap_neo"].casefold() for x in dn if "nguy cơ sai lệch" in x["sap_neo"]]
    assert neo_rob and [m.group(1).casefold() for m in hua if m] == neo_rob
    assert len([b for b in g1["study_schema_timeline"].split("→") if len(b.split()) >= 5]) == 8


def test_g7_muc_do_tin_cay_cinema_cho_mang_luoi():
    import run_g7_auto as G7

    g7 = {"grade_certainty": "cao", "grade_rationale": "chấm theo sáu miền CINeMA"}
    nma = {"gate_params": {"G1": {BTTK.KHOA_G1: {"ma": "network_meta_analysis"}}}}
    cn = G7._muc_chac_chan_tong_quan_g7(g7, "Nhập viện vì suy tim", nma)
    assert "CINeMA" in cn[0] and "độ tin cậy của chứng cứ cho so sánh chính: cao" in cn[1]
    cap = G7._muc_chac_chan_tong_quan_g7(g7, "Nhập viện vì suy tim", {})
    assert "GRADE" in cap[0] and "mức chắc chắn cao" in cap[1]
    o = G7._muc_chac_chan_tong_quan_g7({}, "Nhập viện vì suy tim", nma)
    assert "sáu miền" in o[1]


def test_vai_tac_gia_cham_cinema_tung_so_sanh_va_so_sanh_chinh(tmp_path):
    import types

    tep = tmp_path / GL.TEP_TRICH_XUAT_SR
    tep.parent.mkdir(parents=True)
    tep.write_text("study,rob2_tong\n" + "".join(f"T{i},{1 if i else 3}\n" for i in range(8)), encoding="utf-8",
                   newline="\n")
    tv = types.SimpleNamespace(out=tmp_path, MUC_GRADE_THU_TU=GL.TronVong.MUC_GRADE_THU_TU)
    dt = {"tham_chieu": "P", "khong_dong_nhat": {"I2": 0.1},
          "khong_nhat_quan": {"p_giua": 0.7, "tach_nut": [{"so_sanh": "B vs P", "p": 0.01}]},
          "canh": {"A vs P": 5, "B vs P": 2, "A vs B": 1},
          "ngau_nhien": [{"can_thiep": "A", "doi_chung": "P", "exp": [0.7, 0.6, 0.8]},
                         {"can_thiep": "B", "doi_chung": "P", "exp": [0.9, 0.8, 1.05]}]}
    muc, ly = GL.TronVong._xep_cinema_tac_gia(tv, dt)
    assert muc == "cao" and "so sánh chính là A so với P" in ly  # A: nhiều thử nghiệm trực tiếp nhất, không hạ bậc
    assert "B so với P: thấp" in ly  # KTC chứa 1 + tách nút p < 0,05 ⇒ hạ hai bậc
    # vai tác giả nhận ra kết quả G6 của gộp mạng lưới và chuyển sang CINeMA (không dùng luật GRADE gộp cặp đôi)
    (tmp_path / "G6_analysis_summary.json").write_text(json.dumps({"dac_thu": dt}), encoding="utf-8", newline="\n")
    tv._xep_cinema_tac_gia = lambda d: GL.TronVong._xep_cinema_tac_gia(tv, d)
    assert GL.TronVong._xep_grade_tac_gia(tv) == (muc, ly)


def test_han_che_suy_rong_cua_tong_quan_theo_khung_cham_bien_the():
    """Câu «Phạm vi suy rộng» của đề cương tổng quan: gộp mạng lưới nói CINeMA, tổng quan phạm vi không hứa mức áp dụng,
    gộp cặp đôi giữ GRADE (lượt trọn vòng 3 in câu GRADE cho đề cương gộp mạng lưới)."""
    import types

    import sinh_de_cuong_nop_hoi_dong as SDC

    def _cau(ma):
        meta = {"gate_params": {"G1": {BTTK.KHOA_G1: {"ma": ma}}}} if ma else {}
        n = types.SimpleNamespace(meta=meta, g1={}, thiet_ke="sr_ma", s=lambda *a: None,
                                  td=types.SimpleNamespace(thay=lambda x: x))
        return next(d for d in SDC.han_che_suy_rong(n) if d.startswith("- Phạm vi suy rộng"))

    assert "CINeMA" in _cau("network_meta_analysis") and "GRADE" not in _cau("network_meta_analysis")
    assert "không dùng làm căn cứ áp dụng" in _cau("scoping_review")
    assert "GRADE" in _cau("")


def test_nhan_cau_hoi_g4_khong_neu_bayes_nhu_lua_chon():
    """K17 PRISMA-NMA 14/16 xét điều kiện «Bayes» trên cả đề cương — nhãn câu hỏi in kèm lời khai không được tự nêu
    «Bayes» (lượt 4: đề cương tần suất bị đòi phân phối tiên nghiệm vì nhãn «tần suất hay Bayes»)."""
    import tieu_chi_chuan_de_cuong as TCC

    nhan = " ".join(str(v) for k, v in BTTK.BIEN_THE["network_meta_analysis"]["muc"])
    assert not re.search(TCC.BAYES, nhan)


# ── 11/12/2026 (lượt trọn vòng 5): G7 trình bày kết quả mạng lưới — K18 PRISMA 2020 mục 19–22 và PRISMA-NMA 3, S3–S5,
# 21, 23, 25 thiếu vì G7 không đọc tóm tắt «gop_mang_luoi» ─────────────────────────────────────────────────────────────
TS_NHANH = dict(TS, so_nguoi_1="n1", so_nguoi_2="n2", bien_co_1="e1", bien_co_2="e2")


def _hang_nhanh(ds):
    """ds = [(t1, t2, te, se, n1, n2, e1, e2), …] — thêm số người/biến cố từng nhánh (chỉ trình bày)."""
    return [{"nc": f"NC{i:02d}", "t1": a, "t2": b, "te": te, "se": se, "n1": n1, "n2": n2, "e1": e1, "e2": e2}
            for i, (a, b, te, se, n1, n2, e1, e2) in enumerate(ds, 1)]


TAM_GIAC_NHANH = _hang_nhanh([("B", "A", 1.0, 1.0, 100, 101, 10, 20), ("C", "A", 2.0, 1.0, 50, 50, 5, 9),
                              ("C", "B", 0.5, 1.0, 30, 31, 3, 4)])


def test_cot_tung_nhanh_chi_trinh_bay_khong_doi_mo_hinh():
    co, khong = NMA.phan_tich(TAM_GIAC_NHANH, TS_NHANH), NMA.phan_tich(TAM_GIAC, TS)
    assert co["ngau_nhien"] == khong["ngau_nhien"] and co["khong_nhat_quan"] == khong["khong_nhat_quan"]
    assert co["n_nguoi"] == 100 + 101 + 50 + 50 + 30 + 31
    # theo so sánh trực tiếp (khoá sắp như `canh`) và theo can thiệp (cộng đúng nhánh của can thiệp đó)
    assert co["nguoi_theo_canh"] == {"A vs B": 201, "A vs C": 100, "B vs C": 61}
    assert co["nguoi_theo_can_thiep"] == {"A": 101 + 50, "B": 100 + 31, "C": 50 + 30}
    t = co["tung_nghien_cuu"][0]
    assert (t["nghien_cuu"], t["can_thiep"], t["doi_chung"], t["so_nguoi_1"], t["bien_co_2"]) == ("NC01", "B", "A",
                                                                                                    100, 20)
    z = NormalDist().inv_cdf(0.975)
    assert t["ci_95"] == pytest.approx([1.0 - z, 1.0 + z]) and "exp" not in t
    # không khai cột từng nhánh ⇒ vẫn có ước lượng từng nghiên cứu, không có số người
    assert "n_nguoi" not in khong and len(khong["tung_nghien_cuu"]) == 3 and "so_nguoi_1" not in \
        khong["tung_nghien_cuu"][0]
    log = NMA.phan_tich(TAM_GIAC_NHANH, dict(TS_NHANH, thang_hieu_ung="log"))["tung_nghien_cuu"][0]
    assert log["exp"] == pytest.approx([math.exp(1.0), math.exp(1.0 - z), math.exp(1.0 + z)])


@pytest.mark.parametrize("hang, ts, chu", [
    (TAM_GIAC_NHANH, dict(TS_NHANH, bien_co_2=""), "khai đủ bốn"),
    ([dict(TAM_GIAC_NHANH[0], e1=500), *TAM_GIAC_NHANH[1:]], TS_NHANH, "vượt số người"),
    ([dict(TAM_GIAC_NHANH[0], n1=10.5), *TAM_GIAC_NHANH[1:]], TS_NHANH, "số nguyên không âm"),
    ([dict(TAM_GIAC_NHANH[0], n2=-3), *TAM_GIAC_NHANH[1:]], TS_NHANH, "số nguyên không âm"),
])
def test_cot_tung_nhanh_tu_choi_khong_doan(hang, ts, chu):
    with pytest.raises(NMA.TuChoi, match=chu):
        NMA.phan_tich(hang, ts)


def test_kich_ban_co_so_nguoi_bien_co_tung_nhanh_va_nguon_trich_xuat_kep():
    kb = KHO.kich_ban_kho()["tong_quan_gop_mang_luoi"]
    a = GL._sinh_gop_mang_luoi(kb["bien_the"]["gop_mang_luoi"])
    for r in a:
        assert r["n_nhanh_1"] + r["n_nhanh_2"] == r["n_ngau_nhien"] and r["n_nhanh_1"] - r["n_nhanh_2"] in (0, 1)
        assert 0 <= r["bien_co_1"] <= r["n_nhanh_1"] and 0 <= r["bien_co_2"] <= r["n_nhanh_2"]
        # biến cố chia theo HR quan sát: nhánh có log HR âm có ít biến cố hơn (giả định thời gian theo dõi bằng nhau)
        if abs(r["log_hr"]) > 0.2:
            assert (r["bien_co_1"] < r["bien_co_2"]) == (r["log_hr"] < 0), r
    bo = {b[0] for b in kb["bien_so"]["bo_bien"]}
    assert {"n_nhanh_1", "n_nhanh_2", "bien_co_1", "bien_co_2"} <= bo
    assert {KHO.TS_GOP_MANG_LUOI[k] for k in NMA.COT_NHANH} <= bo
    assert set(NMA.COT_NHANH) <= set(P.LOAI_TUY_CHON["gop_mang_luoi"])
    # PRISMA 2020 mục 9: nguồn của biến phơi nhiễm (in ở §3 Phương pháp) nói số người trích và độc lập
    nguon = {d[3]: d[6] for d in kb["bien_so"]["ma_tran"]}
    assert all("hai người trích xuất độc lập" in nguon[c] for c in ("can_thiep_1", "can_thiep_2"))


def _kq_kich_ban():
    kb = KHO.kich_ban_kho()["tong_quan_gop_mang_luoi"]
    return NMA.phan_tich(GL._sinh_gop_mang_luoi(kb["bien_the"]["gop_mang_luoi"]), KHO.TS_GOP_MANG_LUOI)


def test_g7_khoi_gop_mang_luoi_du_muc_prisma_va_chi_chep_so_g6():
    import run_g7_auto as G7

    kq = _kq_kich_ban()
    tom = {"loai_dac_thu": "gop_mang_luoi", "dac_thu": kq}
    b = G7._khoi_dac_thu_g6("gop_mang_luoi", kq, "G6_analysis_summary.json", chinh="gop_mang_luoi", tom=tom)
    t = "\n".join(b)
    assert G7.kiem_so_trich_g6(t, json.dumps(tom, ensure_ascii=False)) == []
    assert "— phân tích chính theo SAP" in t
    # S3 đồ thị mạng lưới · S4 số thử nghiệm/người theo so sánh + khoảng trống · 21 bảng đấu cặp + khoảng tin cậy
    assert re.search(r"Đồ thị mạng lưới[^.]{0,120}trình bày", t)
    assert re.search(r"số thử nghiệm và số người theo từng so sánh", t)
    assert "Không có khoảng trống chứng cứ trực tiếp" in t
    assert "bảng đấu cặp" in t and "khoảng tin cậy" in t
    # PRISMA 2020 mục 19: từng thử nghiệm — tỷ số, KTC, biến cố/số người từng nhánh
    t0 = kq["tung_nghien_cuu"][0]
    assert f"| {t0['bien_co_1']}/{t0['so_nguoi_1']} | {t0['bien_co_2']}/{t0['so_nguoi_2']} |" in t
    # S5 không nhất quán · 20c khảo sát nguyên nhân · mục 21 sai lệch công bố theo ngưỡng SAP (dưới mười)
    assert re.search(r"Kết quả đánh giá không nhất quán: Q giữa thiết kế", t) and "Tách nút" in t
    assert "phân nhóm hay hồi quy gộp mạng lưới" in t
    assert re.search(r"Egger không áp dụng[^.\n]{0,80}\d", t) and "dưới ngưỡng mười" in t
    assert f"tổng {kq['n_nguoi']}" not in t and f"{kq['n_nguoi']} người được phân bổ" in t
    # §5 độ nhạy: dạng gọn «mạng lưới thay thế» (PRISMA-NMA 23, PRISMA 2020 mục 20d)
    g = "\n".join(G7._khoi_dac_thu_g6("gop_mang_luoi", kq, "G6_DN.json", chinh="gop_mang_luoi", tom=tom,
                                      nhan=G7.NHAN_UOC_LUONG_DO_NHAY))
    assert g.startswith("Kết quả mạng lưới thay thế của phân tích độ nhạy này:") and "bảng đấu cặp" not in g
    assert "ước lượng của phân tích độ nhạy này" in g and "phân tích chính theo SAP" not in g
    assert G7.kiem_so_trich_g6(g, json.dumps(tom, ensure_ascii=False)) == []


def test_g7_khoang_trong_chung_cu_khi_cap_khong_co_canh_va_phieu_khi_du_thu_nghiem():
    import run_g7_auto as G7

    sao = NMA.phan_tich(SAO, TS)  # B–A, C–A: cặp B–C chỉ có ước lượng gián tiếp
    t = "\n".join(G7._khoi_gop_mang_luoi_g6(sao, "x.json", ""))
    assert "Khoảng trống chứng cứ trực tiếp (chỉ có ước lượng gián tiếp qua mạng lưới): B vs C" in t
    nhieu = dict(sao, canh={"A vs B": G7._NGUONG_PHEU_NMA, "A vs C": 2})
    t2 = "\n".join(G7._khoi_gop_mang_luoi_g6(nhieu, "x.json", ""))
    assert "Egger không áp dụng" not in t2 and "CẦN THỐNG KÊ VIÊN" in t2


def test_g7_phan_tich_chinh_gop_mang_luoi_theo_cot_tham_chieu_va_loc():
    import run_g7_auto as G7

    dac_ta = dict(KHO.TS_GOP_MANG_LUOI)
    tt = {"loai_dac_thu": "gop_mang_luoi", "dac_ta_phan_tich": dict(dac_ta)}
    assert G7._phan_tich_chinh_g6(tt, dac_ta) == "gop_mang_luoi"
    assert G7._phan_tich_chinh_g6(dict(tt, dac_ta_phan_tich=dict(dac_ta, loc="rob2_tong != 3")), dac_ta) is None
    assert G7._phan_tich_chinh_g6(dict(tt, dac_ta_phan_tich=dict(dac_ta, can_thiep_tham_chieu="SGLT2i")),
                                  dac_ta) is None
    assert G7._phan_tich_chinh_g6(dict(tt, dac_ta_phan_tich=dict(dac_ta, hieu_ung="log_or")), dac_ta) is None


def test_g7_tom_tat_a7_doc_so_thu_nghiem_va_nguoi_cua_mang_luoi(tmp_path, monkeypatch):
    import run_g7_auto as G7

    (tmp_path / "study_meta.json").write_text(json.dumps({"gate_params": {}}), encoding="utf-8", newline="\n")
    dt = {"n_nghien_cuu": 24, "n_nguoi": 121650}
    monkeypatch.setattr(G7, "doc_tom_tat_g6_hop_le",
                        lambda _d: {"hop_le": True, "tom_tat": {"loai_dac_thu": "gop_mang_luoi", "dac_thu": dt}})
    tom = "\n".join(G7.khoi_chuan_bao_cao_g7(tmp_path, "ZZ", "sr_ma")["tom_tat"])
    assert re.search(r"\*\*Included studies:\*\* 24 nghiên cứu, 121\.650 người tham gia", tom)


def test_g7_ly_do_thiet_ke_mang_luoi_o_gioi_thieu(tmp_path):
    import run_g7_auto as G7

    ly_do = ("Chọn phân tích gộp mạng lưới vì câu hỏi cần so sánh đồng thời ba nhóm thuốc trong khi phần lớn các cặp "
             "chưa có so sánh trực tiếp")
    meta = {"gate_params": {"G1": {BTTK.KHOA_G1: {"ma": "network_meta_analysis"}, "design_rationale": ly_do}}}
    gt = "\n".join(G7._khoi_tong_quan_bien_the_g7(tmp_path, meta, {})["gioi_thieu"])
    assert "Lý do chọn thiết kế: " + ly_do in gt
    trong = {"gate_params": {"G1": {BTTK.KHOA_G1: {"ma": "network_meta_analysis"}}}}
    assert "CẦN" in "\n".join(G7._khoi_tong_quan_bien_the_g7(tmp_path, trong, {})["gioi_thieu"])
    # biến thể không khai cờ ⇒ không thêm dòng
    o = {"gate_params": {"G1": {BTTK.KHOA_G1: {"ma": "umbrella_review"}, "design_rationale": ly_do}}}
    assert ly_do not in "\n".join(G7._khoi_tong_quan_bien_the_g7(tmp_path, o, {})["gioi_thieu"])


def test_cinema_xet_nguy_co_sai_lech_cua_tung_so_sanh(tmp_path):
    """25/12/2026 (đọc bài gộp mạng lưới như phản biện): hai trong sáu thử nghiệm so GLP-1 RA với giả dược có RoB 2
    nguy cơ cao mà vai tác giả chấm «cao (không hạ bậc)» vì xét tỷ lệ của cả mạng lưới (4/24)."""
    import types

    tep = tmp_path / GL.TEP_TRICH_XUAT_SR
    tep.parent.mkdir(parents=True)
    cap = [("A", "P", 1)] * 7 + [("B", "P", 3)] * 2 + [("P", "B", 1)] * 4 + [("A", "B", 1)] * 3
    tep.write_text("study,can_thiep_1,can_thiep_2,rob2_tong\n" + "".join(
        f"T{i},{a},{b},{r}\n" for i, (a, b, r) in enumerate(cap)), encoding="utf-8", newline="\n")
    tv = types.SimpleNamespace(out=tmp_path, MUC_GRADE_THU_TU=GL.TronVong.MUC_GRADE_THU_TU)
    dt = {"tham_chieu": "P", "khong_dong_nhat": {"I2": 0.1}, "khong_nhat_quan": {"p_giua": 0.7},
          "canh": {"A vs P": 7, "B vs P": 6, "A vs B": 3},
          "ngau_nhien": [{"can_thiep": "A", "doi_chung": "P", "exp": [0.7, 0.6, 0.8]},
                         {"can_thiep": "B", "doi_chung": "P", "exp": [0.9, 0.8, 0.95]}]}
    muc, ly = GL.TronVong._xep_cinema_tac_gia(tv, dt)
    assert muc == "cao" and "A so với P: cao (không hạ bậc)" in ly
    assert "B so với P: trung bình (sai lệch trong nghiên cứu — 2/6 thử nghiệm so trực tiếp" in ly


def test_i2_mang_luoi_in_phan_tram():
    """25/12/2026: bản thảo in «I² = 0,185 (tỷ lệ, không phải phần trăm)» trong khi Tóm tắt viết 18,5%."""
    import run_g7_auto as G7

    kd = {"Q": 25.8, "df": 21, "p": 0.216, "tau2": 0.005, "tau": 0.07, "I2": 0.185}
    dong = "\n".join(G7._khoi_gop_mang_luoi_g6({"tham_chieu": "P", "khong_dong_nhat": kd}, "G6_analysis_summary.json",
                                               "", gon=True))
    assert "I² = 18,5%" in G7.hien_so_g6(dong) and "không phải phần trăm" not in dong


@pytest.mark.parametrize("giu", ["RoB 2 hai người", "HbA1c dưới 7%", "McNemar bắt cặp", "SMS nhắc", "A so với B",
                                 "T-score", "ĐN2", "PubMed và Embase", "Charlson (điểm)", "Cox có trọng số",
                                 "Helicobacter pylori", "Việt Nam"])
def test_mot_ham_ha_chu_dau_cho_moi_noi(giu):
    """25/12/2026: năm trong sáu hàm hạ chữ in «hbA1c», «roB 2»; nay cả sáu gọi `quyet_dinh_da_chot.ha_chu_dau`."""
    import ban_nop_g7 as BN
    import hop_dong_sap as HD
    import khung_bieu_bang as KBB
    import quyet_dinh_da_chot as QD
    import run_g2_auto as G2
    import run_g7_auto as G7
    import sinh_de_cuong_nop_hoi_dong as SDC

    for ham in (QD.ha_chu_dau, G7._ha_chu_dau, G2._chu_thuong_dau, SDC._nhan_giua_cau, SDC._thuong, HD._ha_chu_dau,
                BN._ha_dau, G7._ha_dau, KBB._thuong_dau):
        assert ham(giu) == giu, ham
        assert ham("Can thiệp chính") == "can thiệp chính" and ham("Ở nhóm nữ") == "ở nhóm nữ" and ham("") == ""


def test_loi_cam_on_theo_thiet_ke():
    """Thiết kế không có người bệnh tham gia thì vai tác giả không cảm ơn người bệnh."""
    import types

    def cau(ma, thiet_ke):
        tv = types.SimpleNamespace(thiet_ke=thiet_ke, _mien_dong_thuan=lambda: False,
                                   _meta=lambda: {"gate_params": {"G1": {"bien_the_thiet_ke": {"ma": ma}}}})
        return "".join(v for _m, v in GL.TronVong._loi_cam_on_theo_thiet_ke(tv))

    assert "thư viện" in cau("network_meta_analysis", "sr_ma") and cau("", "rct") == ""
    can = {"consensus_delphi": "chuyên gia", "mendelian_randomization": "bộ gen", "ecological": "địa bàn"}
    for ma, chu in can.items():
        assert chu in cau(ma, "cross_sectional"), ma


def test_ha_dau_giu_tu_viet_tat_co_chu_hoa_ben_trong():
    import run_g7_auto as G7

    assert G7._ha_dau("RoB 2 hai người độc lập") == "RoB 2 hai người độc lập"
    assert G7._ha_dau("PubMed và Embase") == "PubMed và Embase"
    assert G7._ha_dau("Hai người độc lập") == "hai người độc lập"
    assert G7._ha_dau("SGLT2i") == "SGLT2i" and G7._ha_dau("") == ""


def test_de_cuong_khung_forest_va_ban_luan_gia_dinh_nhat_quan():
    import khung_bieu_bang as KBB

    ngc = KBB.NguCanh("sr_ma", ["So sánh ba nhóm thuốc"], {}, [], [], None, False, [],
                      bien_the="network_meta_analysis")
    rung = next(k for k in KBB._khung_muc_tieu(ngc, 1, "So sánh ba nhóm thuốc") if k.dac_ta.get("kieu") == "forest")
    # K9 đề cương nộp nhận biểu đồ bắt buộc của PRISMA 2020 qua mẫu «[Ff]orest» (`khung_bieu_bang` bảng K9)
    assert re.search(r"[Ff]orest", rung.ten), rung.ten
    kb = KHO.kich_ban_kho()["tong_quan_gop_mang_luoi"]
    assert "giả định nhất quán chỉ kiểm được ở các vòng khép kín" in json.dumps(kb, ensure_ascii=False)


# ── Lượt trọn vòng 7 (11/12/2026): tên thước đo, hình G6 nạp cột từng nhánh, K18 PRISMA 2020 mục 20b/21 ───────────
def test_ten_hieu_ung_chi_trinh_bay_va_phai_khop_thang():
    """SAP khai tên thước đo (HR/OR/RR trên thang log, MD/SMD/RD trên thang cộng) — bộ máy chỉ chép ra để G7 viết «HR
    gộp»; lệch thang ⇒ TỪ CHỐI (không đoán); không khai ⇒ None, số liệu không đổi."""
    import chay_sap_g6 as CS  # noqa: PLC0415

    goc = NMA.phan_tich(TAM_GIAC, dict(TS, thang_hieu_ung="log"))
    co = NMA.phan_tich(TAM_GIAC, dict(TS, thang_hieu_ung="log", ten_hieu_ung="OR"))
    assert goc["ten_hieu_ung"] is None and co["ten_hieu_ung"] == "OR"
    assert co["ngau_nhien"] == goc["ngau_nhien"] and co["khong_dong_nhat"] == goc["khong_dong_nhat"]
    assert NMA.phan_tich(TAM_GIAC, dict(TS, ten_hieu_ung="MD"))["ten_hieu_ung"] == "MD"
    for thang, ten in (("log", "MD"), ("cong", "HR"), ("log", "hr")):
        with pytest.raises(NMA.TuChoi, match="không khớp thang"):
            NMA.phan_tich(TAM_GIAC, dict(TS, thang_hieu_ung=thang, ten_hieu_ung=ten))
    kieu = CS.THAM_SO["ten_hieu_ung"][1]
    assert CS._kiem_gia_tri("ten_hieu_ung", kieu, "HR") == [] and CS._kiem_gia_tri("ten_hieu_ung", kieu, "hr")
    assert "ten_hieu_ung" in P.THAM_SO_KHONG_PHAI_COT and KHO.TS_GOP_MANG_LUOI["ten_hieu_ung"] == "HR"


def _k18_ket_qua(khoi: str) -> dict:
    import run_g7_auto as G7  # noqa: PLC0415
    import tieu_chi_ban_thao as TB  # noqa: PLC0415

    md = "# Tiêu đề\n\n## KẾT QUẢ\n\n" + khoi.replace(G7.NHAN_DOI_CHIEU_G6, "") + "\n"
    r = TB.doi_chieu_ban_thao(md, "sr_ma", co_so_lieu=True, bien_the="network_meta_analysis")
    return {(k.chuan, k.ma): k.trang_thai for k in r["ket_qua"]}


def test_g7_khoi_mang_luoi_dat_prisma_20b_21_bang_chinh_bo_cham_k18():
    """Lượt 7: khối G7 in «tỷ số (exp của thang log)» (không «HR gộp») ⇒ PRISMA 2020 20b thiếu «ước lượng gộp»; câu
    Egger đặt số thử nghiệm quá 80 ký tự sau «Egger» ⇒ mục 21 thiếu nhận định. Chấm bằng CHÍNH bộ K18, không bằng mẫu
    tự viết (test cũ dùng «Egger không áp dụng…» nên không bắt được)."""
    import run_g7_auto as G7  # noqa: PLC0415

    kq = _kq_kich_ban()
    tom = {"loai_dac_thu": "gop_mang_luoi", "dac_thu": kq}
    t = "\n".join(G7._khoi_dac_thu_g6("gop_mang_luoi", kq, "G6.json", chinh="gop_mang_luoi", tom=tom))
    kq_ = _k18_ket_qua(t)
    assert all(kq_[("PRISMA 2020", m)] == "dat" for m in ("19", "20b", "21")), kq_
    assert "HR gộp (95% CI)" in t
    # bảng TỪNG thử nghiệm không phải ước lượng gộp ⇒ không mang chữ «gộp»
    assert "| Thử nghiệm (nhánh 1 so với nhánh 2) | HR | 95% CI |" in t
    # không khai tên thước đo ⇒ nhãn chung, không tự gán HR
    t2 = "\n".join(G7._khoi_gop_mang_luoi_g6(dict(kq, ten_hieu_ung=None), "G6.json", ""))
    assert "HR" not in t2 and "tỷ số gộp (exp của thang log)" in t2
    # tên thước đo lệch thang (G6 bị sửa tay) ⇒ G7 không tin
    assert "HR gộp" not in "\n".join(G7._khoi_gop_mang_luoi_g6(dict(kq, thang="cong"), "G6.json", ""))
    # chú thích bảng tách nút có nguồn G6 ⇒ bước đối chiếu gỡ nhãn, không thành «chưa có thông tin»
    assert re.search(r"\*Tách nút \(kết quả G6\):[^\n]*\* \[CẦN KẾT QUẢ THẬT — đối chiếu G6\]", t)


def test_hinh_g6_mang_luoi_nap_ca_cot_tung_nhanh(tmp_path):
    """Lượt 7: hình G6 chỉ nạp năm cột bắt buộc trong khi đặc tả khai bốn cột từng nhánh ⇒ bộ máy thấy «None» và từ
    chối, hình mạng lưới + rừng LỖI (giả lập dừng «hình G6 lỗi»)."""
    import hinh_g6 as HG  # noqa: PLC0415
    import pandas as pd  # noqa: PLC0415

    kb = KHO.kich_ban_kho()["tong_quan_gop_mang_luoi"]
    df = pd.DataFrame(GL._sinh_gop_mang_luoi(kb["bien_the"]["gop_mang_luoi"]))
    pt = [{"id": "MT1_chinh", "vai": "chinh", "mo_ta": "Gộp mạng lưới", "tham_so": dict(KHO.TS_GOP_MANG_LUOI)}]
    kq = HG.sinh("x", tmp_path, pt, None, "sr_ma", nap=lambda s, c, loc: df[[x for x in c if x in df]].copy())
    loi = [h for h in kq["hinh"] if h.get("trang_thai") == "LOI" and h.get("id") == "MT1_chinh"]
    assert not loi, loi
    goc = [Path(h.get("tep", "")).stem for h in kq["hinh"] if h.get("trang_thai") == "DA_VE"]
    assert all(any(g.endswith(d) for g in goc) for d in ("nma-mang-luoi", "nma-forest")), goc
