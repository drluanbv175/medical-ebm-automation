"""Bản đồ chứng cứ của tổng quan phạm vi (11/12/2026, YC-06 — biến thể scoping_review đi trọn vòng G0→G10).

Giá trị kỳ vọng tính TAY (KTC điểm số Wilson: Wilson 1927, doi:10.1080/01621459.1927.10502953; 3/10 ⇒ 0,1078–0,6032 —
bảng tra quen thuộc) và đối chiếu statsmodels `proportion_confint(method="wilson")` (cài đặt độc lập); kiểm chéo R chạy
THẬT kịch bản `kich_ban_r` khi máy có Rscript. Phần nối dây G3/G4 kiểm hành vi «không tính cỡ mẫu» theo sổ biến thể
(PRISMA-ScR 2018, Tricco — PMID 30178033: tổng quan phạm vi không gộp hiệu ứng ⇒ không có ước lượng cần lực).
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import bien_the_thiet_ke as BTTK  # noqa: E402
import gia_dinh_mo_hinh as GD  # noqa: E402
import gia_lap_bien_the_kho as KHO  # noqa: E402
import gia_lap_tron_vong as GL  # noqa: E402
import hop_dong_sap as HDS  # noqa: E402
import mo_hinh_ban_do as MBD  # noqa: E402
import phan_tich_thiet_ke_dac_thu as P  # noqa: E402
import run_g3_auto as G3  # noqa: E402
import run_g6_auto as G6  # noqa: E402
import ve_bieu_do as VB  # noqa: E402


def _hang(cap):
    """cap = [(loai, dinh_nghia), …] ⇒ bảng nguồn hư cấu; None ⇒ ô trống."""
    return [{"study_id": f"NG{i:02d}", "loai": a, "dn": b} for i, (a, b) in enumerate(cap, 1)]


# ── KTC Wilson ───────────────────────────────────────────────────────────────────────────────────────────────────────
def test_wilson_khop_tinh_tay_va_cat_bien():
    lo, hi = MBD.wilson(3, 10)
    assert abs(lo - 0.10779) < 1e-4 and abs(hi - 0.60322) < 1e-4
    # k = 0 và k = n: cận dưới/ trên cắt đúng 0 và 1 (không âm, không vượt 1)
    assert MBD.wilson(0, 7)[0] == 0.0 and MBD.wilson(7, 7)[1] == 1.0
    lo0, hi0 = MBD.wilson(0, 7)
    assert abs(hi0 - MBD.Z ** 2 / (7 + MBD.Z ** 2)) < 1e-12  # k = 0: cận trên = z²/(n + z²)


def test_wilson_khop_statsmodels():
    sp = pytest.importorskip("statsmodels.stats.proportion")
    for k, n in ((1, 42), (10, 42), (17, 42), (42, 42), (5, 9)):
        a, b = sp.proportion_confint(k, n, alpha=0.05, method="wilson")
        lo, hi = MBD.wilson(k, n)
        assert abs(lo - a) < 1e-9 and abs(hi - b) < 1e-9, (k, n)


# ── Đếm nhóm, bảng chéo, ô trống ─────────────────────────────────────────────────────────────────────────────────────
def test_phan_tich_dem_nhom_bo_thieu_va_phan_xu_hoa():
    h = _hang([(1, 1), (1, 2), (2, 1), (2, 2), (None, 1), (3, 3)])
    kq = MBD.phan_tich(h, "loai", nhan={"1": "RCT", "2": "Quan sát"})
    assert kq["n_nguon"] == 5 and kq["n_thieu"] == 1 and kq["so_nhom"] == 3
    assert [(g["ma"], g["nhan"], g["n"]) for g in kq["nhom"]] == [(1, "RCT", 2), (2, "Quan sát", 2), (3, "3", 1)]
    assert abs(kq["nhom"][0]["ty_le"] - 0.4) < 1e-12 and abs(kq["nhom"][0]["pct"] - 40.0) < 1e-12
    # hoà số nguồn ⇒ nhóm có mã NHỎ hơn (tất định, không phụ thuộc thứ tự dòng)
    assert kq["nhom_nhieu_nhat"]["ma"] == 1
    assert kq["nhom_nhieu_nhat"] == MBD.phan_tich(list(reversed(h)), "loai")["nhom_nhieu_nhat"] | {"nhan": "RCT"}


def test_bang_cheo_o_trong_la_khoang_trong_tren_luoi_nhom_da_gap():
    h = _hang([(1, 1), (1, 1), (1, 2), (2, 2), (2, None), (3, 1)])
    ch = MBD.phan_tich(h, "loai", "dn")["bang_cheo"]
    # nguồn thiếu mã chéo bị loại khỏi bảng chéo (5 nguồn đủ hai mã)
    assert ch["n"] == 5 and ch["hang"] == [1, 2, 3] and ch["cot"] == [1, 2]
    assert ch["o"] == [[2, 1], [0, 1], [1, 0]]
    assert ch["so_o"] == 6 and ch["so_o_trong"] == 2
    assert [(o["hang"], o["cot"]) for o in ch["o_trong"]] == [(2, 1), (3, 2)]


@pytest.mark.parametrize("hang, kw, cum", [
    ([{"loai": "RCT"}], {"cot": "loai"}, "không phải mã số nguyên"),
    ([{"loai": 1.5}], {"cot": "loai"}, "không nguyên"),
    ([{"loai": None}], {"cot": "loai"}, "không nguồn nào"),
    ([{"loai": 1}], {"cot": ""}, "thiếu --cot"),
    ([{"loai": 1}], {"cot": "loai", "cot_cheo": "loai"}, "trùng biến chính"),
    ([{"loai": i} for i in range(MBD.NHOM_TOI_DA + 1)], {"cot": "loai"}, "nhóm (>"),
    ([{"loai": 1, "dn": None}], {"cot": "loai", "cot_cheo": "dn"}, "đủ «loai» và «dn»"),
])
def test_tu_choi_du_lieu_khong_lap_ban_do_duoc(hang, kw, cum):
    with pytest.raises(MBD.TuChoi, match=re.escape(cum)):
        MBD.phan_tich(hang, **kw)


# ── Kiểm chéo: khoá đối chiếu thống nhất Python · R · SPSS; R chạy thật ───────────────────────────────────────────────
TS = {"cot": "loai", "cot_cheo": "dn"}
H_CHEO = _hang([(1, 1), (1, 1), (1, 3), (2, 2), (2, 4), (2, 2), (3, 1), (3, 3), (4, 4), (1, None)])


def test_khoa_doi_chieu_python_r_spss():
    kq = P.tinh("ban_do", H_CHEO, dict(TS))
    so = MBD.so_doi_chieu(kq)
    assert P.cac_so_doi_chieu("ban_do", kq) == so
    # khoá cố định R ghi + khoá theo nhóm/ô: ô 0 nguồn KHÔNG có khoá (SPSS AGGREGATE không sinh ô 0)
    assert set(MBD.ten_khoa_doi_chieu(TS)) <= set(so)
    assert "o_1_2" not in so and so["o_1_1"] == 2 and so["so_o_trong"] == 16 - 7
    assert set(MBD.khoa_spss(so)) == {k for k in so if k.startswith(("n_", "o_"))}
    assert "n_cheo" in MBD.khoa_spss(so) and "wl_1" not in MBD.khoa_spss(so)
    spss = MBD.kich_ban_spss(TS, "/tmp/ra.csv")
    assert spss[-1].endswith("/KEEP=khoa n.") and any("CROSSTABS" in d for d in spss)


@pytest.mark.skipif(shutil.which("Rscript") is None, reason="máy không có Rscript")
def test_r_dem_doc_lap_khop_python(tmp_path):
    csv = tmp_path / "nguon.csv"
    csv.write_text("study_id,loai,dn\n" + "".join(
        f"{r['study_id']},{'' if r['loai'] is None else r['loai']},{'' if r['dn'] is None else r['dn']}\n"
        for r in H_CHEO), encoding="utf-8", newline="\n")
    dau = (f'df <- read.csv("{csv.as_posix()}")\n'
           'ghi <- function(k, v) cat(k, "=", format(v, digits = 17), "\\n")\n')
    (tmp_path / "bd.R").write_text(dau + MBD.kich_ban_r(TS), encoding="utf-8", newline="\n")
    ra = subprocess.run(["Rscript", str(tmp_path / "bd.R")], capture_output=True, text=True, timeout=120, check=True)
    r = {d.split("=")[0].strip(): float(d.split("=")[1]) for d in ra.stdout.splitlines()
         if re.match(r"^[a-z0-9_]+ = ", d)}
    so = MBD.so_doi_chieu(P.tinh("ban_do", H_CHEO, dict(TS)))
    assert set(r) == set(so)
    for k, v in so.items():
        assert abs(r[k] - v) <= 1e-9 * max(1.0, abs(v)), (k, r[k], v)


# ── Nối dây G4 · G6 ──────────────────────────────────────────────────────────────────────────────────────────────────
def test_hop_dong_sap_ho_ban_do_doc_quyen_va_khong_bat_nham():
    sap4 = BTTK.BIEN_THE["scoping_review"]["phuong_phap_sap4"]
    assert HDS.ho_mo_hinh(sap4) == {"ban_do"}
    assert "ban_do" not in HDS.ho_mo_hinh("[CẦN: bản đồ chứng cứ] Hồi quy logistic đa biến")
    assert "ban_do" not in HDS.ho_mo_hinh("Phân tích gộp tác động ngẫu nhiên (REML), Hartung-Knapp")


def test_g6_nhan_ho_script_ban_do():
    import g6_quality_gate as G6Q  # noqa: PLC0415

    assert G6Q._ho_mo_hinh_script("kq <- ban_do_chung_cu(df, 'loai_nguon', 'dinh_nghia_ket_cuc')") == ["ban_do"]
    assert "ban_do" in G6.HAM_R_BAN_DO and "ban_do_chung_cu <- function" in G6.HAM_R_BAN_DO


def test_g6_ap_ban_do_theo_vai_ma_tran_va_dung_khi_thieu():
    v = {"vai_tro_ma_tran": {"ket_cuc": "loai_nguon", "phan_tang": ["dinh_nghia_ket_cuc"]},
         "all_vars": ["study_id", "loai_nguon", "dinh_nghia_ket_cuc"]}
    assert G6.ap_ban_do(v) is None
    assert (v["bd_cot"], v["bd_cot_cheo"], v["covariates"]) == ("loai_nguon", "dinh_nghia_ket_cuc", [])
    assert "G6 không đoán theo tên biến" in G6.ap_ban_do({"vai_tro_ma_tran": {}, "all_vars": ["loai_nguon"]})
    vang = {"vai_tro_ma_tran": {"ket_cuc": "loai_nguon", "phan_tang": ["khu_vuc"]}, "all_vars": ["loai_nguon"]}
    assert "KHÔNG có trong từ điển G5: khu_vuc" in G6.ap_ban_do(vang)


def test_gia_dinh_ban_do_mo_ta_khong_kiem_dinh():
    kq = P.tinh("ban_do", H_CHEO, dict(TS))
    kiem = {k["kiem"]: k["ket_qua"] for k in GD._dac_thu("ban_do", kq, {})}
    assert kiem == {"mo_ta": "dat", "day_du_ma": "dat", "o_trong": "thong_tin"}
    # nguồn thiếu mã biến chính ⇒ báo mẫu số thật (thông tin), không im lặng «đạt»
    thieu = P.tinh("ban_do", H_CHEO + _hang([(None, 2)]), dict(TS))
    assert {k["kiem"]: k["ket_qua"] for k in GD._dac_thu("ban_do", thieu, {})}["day_du_ma"] == "thong_tin"
    dat, loi = GD.phan_quyet(GD._dac_thu("ban_do", kq, {}), None)
    assert dat and not loi


def test_hai_hinh_ban_do_ve_duoc_va_so_tren_hinh_trung_ket_qua(tmp_path):
    pytest.importorskip("matplotlib")
    import bieu_do_ban_do as BBD  # noqa: PLC0415

    for k in ("ban_do_nhom", "ban_do_cheo"):
        assert VB.HINH[k][0] == "bieu_do_ban_do.py"
    kq = P.tinh("ban_do", H_CHEO, dict(TS))
    a = BBD.ve_nhom(kq, tmp_path / "nhom", "vi")
    b = BBD.ve_cheo(kq, tmp_path / "cheo", "en")
    assert (tmp_path / "nhom.png").exists() and (tmp_path / "cheo.png").exists()
    assert [g["n"] for g in a["nhom"]] == [g["n"] for g in kq["nhom"]] and a["n_nguon"] == kq["n_nguon"]
    assert b["o"] == kq["bang_cheo"]["o"] and b["so_o_trong"] == kq["bang_cheo"]["so_o_trong"]
    with pytest.raises(BBD.LoiBieuDo):
        BBD.ve_cheo(P.tinh("ban_do", H_CHEO, {"cot": "loai"}), tmp_path / "x", "vi")


def test_g7_khoi_ban_do_chi_chep_so_nguyen_van_cua_g6():
    import run_g7_auto as G7  # noqa: PLC0415

    kq = P.tinh("ban_do", H_CHEO, dict(TS), {"loai": {"1": "Thử nghiệm ngẫu nhiên", "2": "Quan sát"}})
    khoi = "\n".join(G7._khoi_ban_do_g6(kq, "G6_ket_qua.json", ""))
    assert G7.kiem_so_trich_g6(khoi, json.dumps(kq, ensure_ascii=False)) == []
    assert "Thử nghiệm ngẫu nhiên × " in khoi and "khoảng trống chứng cứ" in khoi
    # một số làm tròn lại (không có nguyên văn trong tóm tắt) bị bắt
    assert G7.kiem_so_trich_g6(khoi + " tỷ lệ 0,33", json.dumps(kq, ensure_ascii=False))


# ── Không tính cỡ mẫu theo sổ biến thể (G3 → G4) ─────────────────────────────────────────────────────────────────────
def _meta(ma):
    return {"gate_params": {"G1": {BTTK.KHOA_G1: {"ma": ma}}}}


def test_ly_do_khong_co_mau_chi_cho_tong_quan_pham_vi():
    ly_do = BTTK.ly_do_khong_co_mau(_meta("scoping_review"))
    assert ly_do and "không gộp" in ly_do
    for ma in ("umbrella_review", "network_meta_analysis", "mendelian_randomization"):
        assert BTTK.ly_do_khong_co_mau(_meta(ma)) is None, ma
    assert BTTK.ly_do_khong_co_mau({}) is None and BTTK.ly_do_khong_co_mau(None) is None


def _a4(ly_do):
    return G3.generate_artifact(
        "ZZ", "Chủ đề", "sr_ma", "Tổng quan phạm vi", 0.05, 0.8, None, None, 0, 0, 0, 0.0,
        "không áp dụng", [], [], None, "2026-12-11", ly_do_khong_co_mau=ly_do)


def test_a4_khong_xin_effect_size_khi_bien_the_khong_co_mau():
    ly_do = BTTK.ly_do_khong_co_mau(_meta("scoping_review"))
    a4 = _a4(ly_do)
    assert ly_do.startswith("Không tính cỡ mẫu") and ly_do in a4
    assert "[CẦN EFFECT SIZE" not in a4 and "Khung RIS" not in a4
    assert a4.count("[CẦN BÁC SĨ]") >= 1
    loi, _canh = G3.guardrail_check(a4, 0, None, khong_co_mau=True)
    assert not loi, loi
    # không khai biến thể ⇒ A4 sr_ma thường vẫn đòi effect size/RIS như trước (không nới)
    assert "Không tính cỡ mẫu" not in _a4(None)


def test_g4_sap_in_ly_do_thay_cho_n():
    import run_g4_auto as G4  # noqa: PLC0415

    src = (ROOT / "tools" / "run_g4_auto.py").read_text(encoding="utf-8")
    dong = next(d for d in src.splitlines() if d.strip().startswith("if not g3 or (n_adjusted <= 0"))
    assert "_ly_do_kcm" in dong  # dòng THI HÀNH của điều kiện DỪNG, không phải bình luận
    assert "sr_ma" in G4.N_NOT_APPLICABLE_DESIGNS


# ── Bộ giả lập trọn vòng ─────────────────────────────────────────────────────────────────────────────────────────────
def test_sinh_nguon_tat_dinh_va_o_xac_suat_0_luon_trong():
    spec = KHO.kich_ban_kho()["tong_quan_pham_vi"]["bien_the"]["pham_vi"]
    a, b = GL._sinh_pham_vi(spec), GL._sinh_pham_vi(spec)
    assert a == b and len(a) == spec["so_nguon"] == 42
    assert all(spec["nam_tu"] <= r["nam_cong_bo"] <= spec["nam_den"] for r in a)
    assert all(r["study_id"].startswith("NG") for r in a)
    for r in a:  # xác suất 0 trong bảng có điều kiện ⇒ ô đó không bao giờ có nguồn
        assert spec["dinh_nghia_theo_loai"][str(r["loai_nguon"])][str(r["dinh_nghia_ket_cuc"])] > 0
    ch = MBD.phan_tich(a, "loai_nguon", "dinh_nghia_ket_cuc")["bang_cheo"]
    assert ch["so_o_trong"] >= 1


def test_kich_ban_tong_quan_pham_vi_khai_dung_bien_the():
    kb = KHO.kich_ban_kho()["tong_quan_pham_vi"]
    g = kb["pi"]
    assert g["G1"]["bien_the_thiet_ke"]["ma"] == "scoping_review"
    assert g["G0"]["khung_cau_hoi"] == "pcc" and g["G0"]["bo_ket_cuc_cot_loi"]["ket_qua"] == "khong_ap_dung"
    assert "confirmed_n" not in g["G3"] and g["G3"]["powered_for_outcome"] == g["G1"]["primary_outcome"]["name"]
    # nhãn nhóm không chứa chữ số (G7 tự kiểm chép số nguyên văn — nhãn có số sẽ bị coi là số bịa)
    for nhan in (KHO.LOAI_NGUON, KHO.DINH_NGHIA_KET_CUC, KHO.KHU_VUC):
        assert not re.search(r"\d", "".join(x.split(",", 1)[1] for x in nhan.split("|")))


# ── Đề cương nộp, K17/K9, hội đồng, hợp đồng SAP, K18 (lượt trọn vòng 5) ─────────────────────────────────────────────
def _nc_pham_vi(bien_the="scoping_review"):
    import khung_bieu_bang as KBB  # noqa: PLC0415

    def _muc(chuoi):
        return [(a.strip(), b.strip()) for a, b in (x.split(",", 1) for x in chuoi.split("|"))]

    bien = {"loai_nguon": KBB.Bien("loai_nguon", "Loại nguồn bằng chứng", "danh_dinh", _muc(KHO.LOAI_NGUON)),
            "dinh_nghia_ket_cuc": KBB.Bien("dinh_nghia_ket_cuc", "Cách định nghĩa nhập viện vì suy tim", "danh_dinh",
                                           _muc(KHO.DINH_NGHIA_KET_CUC)),
            "khu_vuc": KBB.Bien("khu_vuc", "Khu vực tiến hành", "danh_dinh", _muc(KHO.KHU_VUC)),
            "nguon_tai_tro": KBB.Bien("nguon_tai_tro", "Nguồn tài trợ của nguồn", "danh_dinh", _muc(KHO.TAI_TRO))}
    ma_tran = [{"muc_tieu": mt, "khai_niem": kn, "vai_tro": vt, "bien": b, "kieu": "danh_dinh"}
               for mt, kn, vt, b in (("1", "Loại nguồn bằng chứng", "ket_cuc_chinh", "loai_nguon"),
                                     ("1", "Cách định nghĩa nhập viện vì suy tim", "phan_tang", "dinh_nghia_ket_cuc"),
                                     ("2", "Khu vực tiến hành", "mo_ta", "khu_vuc"),
                                     ("1", "Nguồn tài trợ của nguồn", "mo_ta", "nguon_tai_tro"))]
    pt = [{"id": "MT1_chinh", "vai": "chinh", "mo_ta": "Bản đồ chứng cứ",
           "tham_so": {"loai_dac_thu": "ban_do", "cot": "loai_nguon", "cot_cheo": "dinh_nghia_ket_cuc"}},
          {"id": "MT2_khu_vuc", "vai": "phu", "mo_ta": "Số nguồn theo khu vực",
           "tham_so": {"loai_dac_thu": "ban_do", "cot": "khu_vuc"}},
          {"id": "DN_bo_xam", "vai": "do_nhay", "mo_ta": "Bản đồ chỉ trên nguồn đã đăng tạp chí có bình duyệt"}]
    return KBB.NguCanh("sr_ma", ["Lập bản đồ cách định nghĩa nhập viện vì suy tim theo loại nguồn",
                                 "Mô tả khu vực tiến hành của các nguồn"], bien, ma_tran, pt, None,
                       bien_the=bien_the)


def _chuong_pham_vi(bien_the="scoping_review"):
    import khung_bieu_bang as KBB  # noqa: PLC0415

    dong, loi = KBB.ve_chuong(KBB.dung_khung(_nc_pham_vi(bien_the)), 5, None, False)
    assert not loi, loi
    return "\n".join(dong)


def test_chuong_du_kien_ban_do_khong_co_khung_gop_va_dat_k9():
    import khung_bieu_bang as KBB  # noqa: PLC0415

    md = _chuong_pham_vi()
    for cum in ("Sơ đồ tìm kiếm và lựa chọn nguồn bằng chứng (theo PRISMA-ScR)",
                "Đặc điểm của từng nguồn bằng chứng được đưa vào tổng quan", "Bản đồ chứng cứ:",
                "Kết quả phân tích độ nhạy của bản đồ chứng cứ", "Nguồn tài trợ của nguồn"):
        assert cum in md, cum
    for cam in ("Forest", "GRADE", "RoB 2", "Funnel", "Hiệu ứng tương đối"):
        assert cam not in md, cam
    assert KBB.kiem_bieu_bang(md, "sr_ma", 2, bien_the="scoping_review") == []
    # cùng chương với bộ bắt buộc của mã chuỗi sr_ma ⇒ đòi forest plot — bộ riêng của biến thể là thay thế thật
    assert any("orest" in x for x in KBB.kiem_bieu_bang(md, "sr_ma", 2))  # thông điệp in mẫu «[Ff]orest»
    # tổng quan gộp (không biến thể) giữ nguyên khung gộp
    md_gop = _chuong_pham_vi("")
    assert "Forest plot" in md_gop and "Bản đồ chứng cứ:" not in md_gop


def _kq_k17(md, bien_the):
    import kiem_chuan_de_cuong_theo_muc as KCM  # noqa: PLC0415

    return {(r.chuan, r.ma): r for r in KCM.doi_chieu(md, "systematic_review", bien_the=bien_the)["ket_qua"]}


def test_k17_prisma_scr_17_18_21_dat_tren_chuong_du_kien_ban_do():
    kq = _kq_k17(_chuong_pham_vi(), "scoping_review")
    for ma in ("17", "18", "21"):
        assert kq[("PRISMA-ScR 2018", ma)].trang_thai == "dat", (ma, kq[("PRISMA-ScR 2018", ma)].thieu)


def test_k17_muc_gop_prisma_p_khong_ap_dung_chi_voi_tong_quan_pham_vi():
    md = "# 4. ĐỐI TƯỢNG VÀ PHƯƠNG PHÁP NGHIÊN CỨU\n\n## 4.10. Xử lý và phân tích số liệu\n\n- Thước đo: số nguồn.\n"
    kq = _kq_k17(md, "scoping_review")
    for ma in ("14", "15a", "15b", "15c", "16", "17"):
        r = kq[("PRISMA-P 2015", ma)]
        assert r.trang_thai == "khong_ap_dung" and "scoping_review" in r.ly_do, ma
    # mục khác của PRISMA-P vẫn chấm (không nới): 15d và 12 thiếu trên văn bản rỗng
    assert kq[("PRISMA-P 2015", "15d")].trang_thai == "thieu"
    assert kq[("PRISMA-P 2015", "12")].trang_thai == "thieu"
    # tổng quan ô và tổng quan gộp: 15b vẫn bắt buộc
    for bt in ("umbrella_review", None):
        assert _kq_k17(md, bt)[("PRISMA-P 2015", "15b")].trang_thai == "thieu", bt


def _n_gia(meta, thiet_ke="sr_ma"):
    import types  # noqa: PLC0415

    return types.SimpleNamespace(meta=meta, thiet_ke=thiet_ke, g3cp={},
                                 td=types.SimpleNamespace(thay=lambda s: s, so=lambda _p: None))


def test_de_cuong_chuan_bao_cao_va_muc_bien_the_dung_cho():
    import sinh_de_cuong_nop_hoi_dong as SD  # noqa: PLC0415

    k = {"ma": "scoping_review", "khung_pcc": "Dân số (Population) là A; khái niệm (Concept) là B; bối cảnh là C",
         "bieu_mau_trich": "Biểu mẫu gồm các biến cần trích xuất; liên hệ tác giả để xác nhận dữ liệu"}
    n = _n_gia({"gate_params": {"G1": {BTTK.KHOA_G1: k}}})
    assert SD.chuan_bao_cao_ket_qua(n, "PRISMA 2020") == "PRISMA-ScR 2018"
    assert SD.chuan_bao_cao_ket_qua(_n_gia(_meta("umbrella_review")), "PRISMA 2020") == "PRISMA 2020"
    assert SD.chuan_bao_cao_ket_qua(_n_gia({}), "PRISMA 2020") == "PRISMA 2020"
    cau_hoi = SD.dong_muc_bien_the(n, "muc_tai_cau_hoi", gach_dau=False)
    assert len(cau_hoi) == 1 and cau_hoi[0].startswith("Khung câu hỏi Population–Concept–Context (PCC): Dân số")
    cong_cu = SD.dong_muc_bien_the(n, "muc_tai_cong_cu")
    assert len(cong_cu) == 1 and cong_cu[0].startswith("- Biểu mẫu lập bản đồ dữ liệu (data charting)")
    # khối 4.1 không chép lại hai mục đã in ở chỗ khác
    bt = BTTK.BIEN_THE["scoping_review"]
    assert set(bt["muc_tai_cau_hoi"]) | set(bt["muc_tai_cong_cu"]) <= {kh for kh, _ in bt["muc"]}
    # 16/12/2026: phép đo đổi từ khớp chuỗi nguồn sang HÀNH VI — điều kiện bỏ qua 4.1 nay đọc chung một tập nhóm đặt
    # chỗ (`NHOM_NGOAI_4_1`); khối 4.1 thật không còn hai nhãn đã in ở 2.2 và mục công cụ
    assert {"muc_tai_cau_hoi", "muc_tai_cong_cu"} <= set(SD.NHOM_NGOAI_4_1)
    khoi41 = "\n".join(SD.khoi_bien_the_thiet_ke(n))
    assert "Chuẩn báo cáo riêng của thiết kế: PRISMA-ScR" in khoi41, khoi41  # khối 4.1 của biến thể có in
    assert "Khung câu hỏi Population" not in khoi41 and "Biểu mẫu lập bản đồ" not in khoi41, khoi41


def test_hoi_dong_nhiem_vu_gop_khong_ap_dung_cho_bien_the_khong_gop(tmp_path):
    import hoi_dong_cong as HDC  # noqa: PLC0415

    nv = {"ma": "G5-T2", "dieu_kien": "tổng quan hệ thống có gộp định lượng"}
    for ma, ky_vong in (("scoping_review", False), ("umbrella_review", True)):
        d = tmp_path / ma
        d.mkdir()
        (d / "study_meta.json").write_text(json.dumps(_meta(ma)), encoding="utf-8", newline="\n")
        assert HDC._ap_dung(nv, "sr_ma", out_dir=d) is ky_vong, ma
    assert HDC._ap_dung(nv, "sr_ma") is True  # không đọc được sổ biến thể ⇒ như trước
    assert HDC._ap_dung(nv, "rct", out_dir=tmp_path / "scoping_review") is False


def test_hop_dong_sap_bo_muc_khong_ap_dung_giu_muc_that():
    sap = ("### §7 PHÂN NHÓM\n- **Nhóm nhỏ tiền định:** Không áp dụng — tổng quan phạm vi mô tả, không phân nhóm\n"
           "### §8 ĐA SO SÁNH\n")
    assert HDS.muc_sap_bat_buoc(sap) == []
    that = sap.replace("Không áp dụng — tổng quan phạm vi mô tả, không phân nhóm", "theo khu vực tiến hành")
    assert HDS.muc_sap_bat_buoc(that) == [("§7", "- **Nhóm nhỏ tiền định:** theo khu vực tiến hành")]


def test_k18_ban_thao_tong_quan_pham_vi_cham_prisma_scr_thay_prisma_2020():
    import tieu_chi_ban_thao as TB  # noqa: PLC0415

    md = "# Tổng quan phạm vi\n\n## Phương pháp\n\nTổng quan phạm vi theo PRISMA-ScR.\n"
    ten = {c for c, _ in TB.chuan_ap_dung_ban_thao("systematic_review", md, bien_the="scoping_review")}
    assert "PRISMA-ScR 2018" in ten and "PRISMA 2020" not in ten
    ten_o = {c for c, _ in TB.chuan_ap_dung_ban_thao("systematic_review", md, bien_the="umbrella_review")}
    assert "PRISMA 2020" not in ten_o or "PRIOR 2022" in ten_o  # tổng quan ô theo bộ thay riêng của nó
    assert "PRISMA 2020" in {c for c, _ in TB.chuan_ap_dung_ban_thao("systematic_review", md)}


def test_sinh_nguon_co_nguon_tai_tro_prisma_scr_27():
    spec = KHO.kich_ban_kho()["tong_quan_pham_vi"]["bien_the"]["pham_vi"]
    a = GL._sinh_pham_vi(spec)
    assert {r["nguon_tai_tro"] for r in a} <= {1, 2, 3, 4} and len({r["nguon_tai_tro"] for r in a}) >= 2
    kb = KHO.kich_ban_kho()["tong_quan_pham_vi"]
    assert any(b[0] == "nguon_tai_tro" for b in kb["bien_so"]["bo_bien"])
    assert any(d[3] == "nguon_tai_tro" for d in kb["bien_so"]["ma_tran"])


# ── chuẩn báo cáo của biến thể THAY chuẩn chính (PRISMA-ScR thay PRISMA 2020) ở K20, G7 và K18 ────────────────────────
def test_k20_tn_kh_01_doi_ten_chuan_theo_bien_the():
    import tam_nguyen_tac_de_cuong as TN  # noqa: PLC0415

    gp = {"G1": {BTTK.KHOA_G1: {"ma": "scoping_review"}}}
    assert TN.chuan_thay_theo_bien_the(gp) == {"PRISMA": "PRISMA-ScR"}
    assert TN.chuan_thay_theo_bien_the({"G1": {BTTK.KHOA_G1: {"ma": "umbrella_review"}}}) == {}
    assert TN.chuan_thay_theo_bien_the({}) == {}
    src = (ROOT / "tools" / "tam_nguyen_tac_de_cuong.py").read_text(encoding="utf-8")
    assert 'can = [thay.get(c, c) for c in cb["chinh"]]' in src


def test_g7_chuan_bai_bao_va_bang_kiem_chinh_theo_bien_the():
    import run_g7_auto as G7  # noqa: PLC0415

    assert G7.chuan_bai_bao_bien_the_g7("sr_ma", "scoping_review") == "PRISMA-ScR 2018"
    assert G7.chuan_bai_bao_bien_the_g7("sr_ma", "umbrella_review") == ""
    assert G7.chuan_bai_bao_bien_the_g7("sr_ma", None) == ""
    k18, muc, nhan, tong = G7.bang_kiem_chinh_g7("sr_ma", "scoping_review", [("1", "Tiêu đề", True)], "PRISMA 2020", 27)
    assert k18 == "PRISMA-ScR 2018" and tong == len(muc) == 23 and "PRISMA-ScR" in nhan
    # không biến thể ⇒ giữ nguyên bảng kiểm của mã chuỗi
    assert G7.bang_kiem_chinh_g7("sr_ma", None, [("1", "x", True)], "PRISMA 2020", 27)[1:] == (
        [("1", "x", True)], "PRISMA 2020", 27)


def test_k18_prisma_scr_du_22_muc_theo_so_thu_tu_cua_chuan():
    import tieu_chi_ban_thao as TB  # noqa: PLC0415

    ma = [m.ma for m in TB.danh_sach_muc_ban_thao("PRISMA-ScR 2018", "systematic_review", "scoping_review")]
    # PRISMA-ScR 2018 (Tricco, PMID 30178033): 22 mục, mục 5 tách 5a/5b; bỏ 13, 15, 16, 22, 23 của PRISMA
    assert ma == ["1", "2", "3", "4", "5a", "5b", "6", "7", "8", "9", "10", "11", "12", "14", "17", "18", "19", "20",
                  "21", "24", "25", "26", "27"]
    assert len({m.split("a")[0].split("b")[0] for m in ma}) == 22


def test_g7_ket_qua_ban_do_dem_tai_tro_tu_bang_g6_khong_suy():
    import run_g7_auto as G7  # noqa: PLC0415

    bd = {"dong": [{"gia_tri": {"tt": "Công nghiệp"}}, {"gia_tri": {"tt": "Nhà nước"}},
                   {"gia_tri": {"tt": "Công nghiệp"}}, {"gia_tri": {"tt": ""}}]}
    md = "\n".join(G7._ket_qua_ban_do_g7(bd, {"tt": "Nguồn tài trợ của nguồn"}))
    assert "Công nghiệp 2; Nhà nước 1 trên 3 nguồn" in md and "Số nguồn qua từng bước" in md
    assert "Kết quả lập bản đồ theo câu hỏi và mục tiêu" in md
    khong_cot = "\n".join(G7._ket_qua_ban_do_g7(bd, {"tt": "Khu vực"}))
    assert "[CẦN" in khong_cot and "PRISMA-ScR mục 27" in khong_cot


def test_g7_cau_gia_thuyet_bien_the_mo_ta(tmp_path):
    import run_g7_auto as G7  # noqa: PLC0415

    for ma, ky_vong in (("scoping_review", "Tổng quan phạm vi (scoping review) là thiết kế mô tả"),
                        ("umbrella_review", None)):
        d = tmp_path / ma
        d.mkdir()
        (d / "study_meta.json").write_text(json.dumps(_meta(ma)), encoding="utf-8", newline="\n")
        cau = G7._cau_gia_thuyet_g7(d)
        assert (cau is None) if ky_vong is None else cau.startswith(ky_vong), (ma, cau)
        assert (G7._ly_do_kcm_g7(d) is None) is (ky_vong is None)


def test_moc_dang_ky_tong_quan_truoc_sang_loc_nguon(tmp_path):
    import quyet_dinh_da_chot as QD  # noqa: PLC0415

    for ma_tk, moc in (("sr_ma", "trước khi bắt đầu sàng lọc nguồn"),
                       ("rct", "trước khi tuyển người tham gia đầu tiên")):
        meta = {"design_code": ma_tk, "gate_params": {"G1": {"design": ma_tk}, "G2": {
            "registration_required": True, "registration_registry": "Open Science Framework"}}}
        gt = QD.rut(tmp_path, "ZZ", meta)["registration_plan"][0]
        assert moc in gt and "Open Science Framework" in gt, (ma_tk, gt)


def test_danh_muc_hinh_ban_do_khong_doi_forest_rob():
    dm = VB.DANH_MUC["ban_do"]
    assert dm["bat_buoc"] == ["so_do_luong", "ban_do_nhom"] and "ban_do_cheo" in dm["khi_phu_hop"]
    assert not {"forest", "rob"} & set(dm["bat_buoc"]) and "PMID 30178033" in dm["chuan"]
    assert BTTK.BIEN_THE["scoping_review"]["thiet_ke_hinh"] == "ban_do"


def test_chuan_bao_cao_de_tai_bien_the_thay_chuan_chinh_mot_nguon():
    import skill_standards as SK  # noqa: PLC0415

    g1 = {BTTK.KHOA_G1: {"ma": "scoping_review"}}
    cb = SK.chuan_bao_cao_de_tai("sr_ma", g1)
    assert cb["primary"] == cb["chuoi"] == "PRISMA-ScR 2018" and cb["chinh"] == ["PRISMA-ScR"]
    assert SK.chuan_chinh_theo_bien_the("sr_ma", g1) == "PRISMA-ScR 2018"
    # tổng quan ô (chuẩn biến thể CỘNG/riêng nhưng không nằm trong bảng thay) và không biến thể: giữ PRISMA 2020
    assert SK.chuan_bao_cao_de_tai("sr_ma", {BTTK.KHOA_G1: {"ma": "umbrella_review"}})["primary"] == "PRISMA 2020"
    assert SK.chuan_bao_cao_de_tai("sr_ma", {})["primary"] == "PRISMA 2020"
    assert SK.chuan_chinh_theo_bien_the("rct", g1) == ""  # chuẩn thay chỉ áp khi mã chuỗi có chuẩn bị thay
    assert BTTK.nhan_thiet_ke(_meta("scoping_review")) == "Tổng quan phạm vi (Scoping review)"


def test_g1_auto_03_doi_chuan_cua_bien_the():
    src = (ROOT / "tools" / "g1_quality_gate.py").read_text(encoding="utf-8")
    dong = [d.strip() for d in src.splitlines() if "chuan_chinh_theo_bien_the(" in d and not d.strip().startswith("#")]
    assert dong and "expected_tokens = (_chuan_bt,)" in src


def test_g8_bang_kiem_bien_the_cham_bang_k18():
    import run_g8_auto as G8  # noqa: PLC0415

    md = ("# Tổng quan phạm vi\n\n## IV. BÀN LUẬN\n\nVề câu hỏi của tổng quan, bản đồ chứng cứ cho thấy định nghĩa "
          "thay đổi theo loại nguồn.\n")
    g = {"G1": {"design": {"reporting_standard": "PRISMA-ScR 2018"}}}
    ten, muc, dau = G8._bang_kiem_bien_the_g8("sr_ma", g, md)
    assert ten == "PRISMA-ScR 2018" and len(muc) == 23 and set(dau) == {m[1] for m in muc}
    assert dau["24"] == "☑" and dau["10"] == "☐"  # mục 10 (biểu mẫu lập bản đồ) chưa có trên bản thảo
    assert G8._bang_kiem_bien_the_g8("sr_ma", {"G1": {"design": {"reporting_standard": "PRISMA 2020"}}}, md) is None
    r = G8.build_reporting_checklist("sr_ma", g, manuscript_text=md)
    assert r["standard_name"] == "PRISMA-ScR 2018" and r["total"] == 23


def test_g10_noi_dung_khoa_ten_chinh_thuc_va_muc_tieu_g1():
    import run_g10_assemble as G10  # noqa: PLC0415

    cps = {"G0": {"topic": "Chủ đề tìm y văn cũ"}, "G1": {"design": {"primary": "Tổng quan phạm vi (Scoping review)"}}}
    meta = {"title": "Tên chính thức", "gate_params": {"G1": {"objectives": ["Mục tiêu A", "Mục tiêu B"]}}}
    md = G10.build_final_technical_completion(cps, meta)
    assert "| Tên đề tài | Tên chính thức |" in md and "Chủ đề tìm y văn cũ" not in md
    assert "| Mục tiêu | Mục tiêu A; Mục tiêu B |" in md
    md2 = G10.build_final_technical_completion(cps, {**meta, "aim": "Mục tiêu chung"})
    assert "| Mục tiêu | Mục tiêu chung |" in md2


def test_mau_so_do_luong_ban_do_don_vi_nguon_bang_chung():
    mau = VB.MAU_SO_DO_LUONG["ban_do"]
    assert mau[-1] == ("Nguồn bằng chứng đưa vào tổng quan", "chinh", "", "")
    assert [m[1] for m in mau] == [m[1] for m in VB.MAU_SO_DO_LUONG["sr_ma"]]  # cùng các bước PRISMA
    assert "Sai khái niệm" in mau[-2][3] and "Nghiên cứu đưa vào" not in " ".join(m[0] for m in mau)


def test_g2_co_mau_khong_ap_dung_theo_so_bien_the():
    src = (ROOT / "tools" / "run_g2_auto.py").read_text(encoding="utf-8")
    dong = [d.strip() for d in src.splitlines() if not d.strip().startswith("#")]
    assert "_ly_kcm = BTTK.ly_do_khong_co_mau(meta)" in dong
    assert "if _ly_kcm and not (n_adjusted and n_adjusted > 0):" in dong
    assert 'n_display = n_display_inline = "Không áp dụng — " + _ly_kcm.split("—", 1)[-1].strip()' in src
    assert BTTK.ly_do_khong_co_mau(_meta("scoping_review")).startswith("Không tính cỡ mẫu —")
    assert BTTK.ly_do_khong_co_mau(_meta("umbrella_review")) is None


def test_k18_prisma_scr_19_chi_do_khi_co_danh_gia_phe_binh():
    import tieu_chi_ban_thao as TB  # noqa: PLC0415

    def _r19(md):
        kq = TB.doi_chieu_ban_thao(md, "systematic_review", bien_the="scoping_review")["ket_qua"]
        return next(r for r in kq if r.chuan == "PRISMA-ScR 2018" and r.ma == "19")

    pp = "## II. PHƯƠNG PHÁP\n\nHai người đánh giá phê bình từng nguồn bằng công cụ JBI.\n\n## III. KẾT QUẢ\n\n"
    assert _r19(pp + "Kết quả đánh giá phê bình của từng nguồn trình bày ở Bảng 3.\n").trang_thai == "dat"
    assert _r19(pp + "Bảng 1 trình bày đặc điểm chung.\n").trang_thai == "thieu"  # có đánh giá mà không báo kết quả
    khong = "## II. PHƯƠNG PHÁP\n\nTổng quan không đánh giá phê bình từng nguồn.\n\n## III. KẾT QUẢ\n\nBảng 1.\n"
    assert _r19(khong).trang_thai == "khong_ap_dung"


def test_g10_ma_tran_doc_phoi_nhiem_da_chot_g1():
    import run_g10_assemble as G10  # noqa: PLC0415

    ei = {"description": "Không áp dụng — tổng quan phạm vi (khái niệm: cách định nghĩa nhập viện vì suy tim)"}
    md = G10.build_traceability_matrix({}, {"aim": "A", "exposure_intervention": ei})
    assert "phơi nhiễm/yếu tố chính: Không áp dụng — tổng quan phạm vi" in md
    assert "phơi nhiễm/yếu tố chính: [CẦN" in G10.build_traceability_matrix({}, {"aim": "A"})
