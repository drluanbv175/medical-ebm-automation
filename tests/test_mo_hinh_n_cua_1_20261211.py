"""Loạt thử nghiệm N-of-1 (11/12/2026, YC-06 — biến thể n_of_1 đi trọn vòng G0→G10).

Giá trị kỳ vọng tính TAY trên bảng 3 người × 3 chu kỳ (trung bình, độ lệch chuẩn, phương sai trong người gộp, ψ² theo
mô men) và đối chiếu scipy `ttest_1samp` / `t.interval` (cài đặt độc lập) cho phép thử t gộp và KTC từng người. Mô hình
hai tầng của hiệu trong chu kỳ theo Jiang 2025 (PMID 40690192); kết quả từng người + gộp theo CENT 2015 mục 17a (Vohra
2015, PMID 25976398). Kiểm chéo R chạy THẬT kịch bản `kich_ban_r` khi máy có Rscript.
"""
from __future__ import annotations

import math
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
import khung_bieu_bang as KBB  # noqa: E402
import kiem_gia_lap_16 as K16  # noqa: E402
import mo_hinh_n_cua_1 as MN1  # noqa: E402
import phan_tich_thiet_ke_dac_thu as P  # noqa: E402
import run_g6_auto as G6  # noqa: E402
import ve_bieu_do as VB  # noqa: E402

COT = ["d1", "d2", "d3"]
TS = {"cot_chu_ky": COT, "nhan_nguoi": "ma"}


def _hang(ds):
    """ds = [[d1, d2, d3], …] ⇒ bảng người hư cấu; None ⇒ ô trống (chu kỳ không hoàn thành)."""
    return [{"ma": f"BN{i:02d}", **dict(zip(COT, d))} for i, d in enumerate(ds, 1)]


H3 = _hang([[-2, -6, -4], [-8, -10, -12], [1, 3, 5]])


# ── Từng người · gộp · thành phần phương sai ─────────────────────────────────────────────────────────────────────────
def test_tung_nguoi_khop_tinh_tay_va_scipy():
    stats = pytest.importorskip("scipy.stats")
    kq = MN1.phan_tich(H3, COT, "ma")
    tn = kq["tung_nguoi"]
    assert [p["tb"] for p in tn] == [-4.0, -10.0, 3.0] and all(abs(p["sd"] - 2.0) < 1e-12 for p in tn)
    for p in tn:  # KTC t với k − 1 = 2 bậc tự do
        a, b = stats.t.interval(0.95, 2, loc=p["tb"], scale=2.0 / math.sqrt(3))
        assert abs(p["ci_95"][0] - a) < 1e-9 and abs(p["ci_95"][1] - b) < 1e-9
    # −4 ± 4,3027·2/√3 = [−8,968; 0,968] chứa 0 · −10 ± 4,968 dưới 0 · 3 ± 4,968 chứa 0
    assert [p["ket_luan"] for p in tn] == ["chua_0", "duoi_0", "chua_0"]
    assert kq["phan_loai"] == {"duoi_0": 1, "tren_0": 0, "chua_0": 2, "mot_chu_ky": 0}
    assert [p["nguoi"] for p in tn] == ["BN01", "BN02", "BN03"]


def test_gop_t_mot_mau_khop_scipy_va_thanh_phan_phuong_sai_tinh_tay():
    stats = pytest.importorskip("scipy.stats")
    kq = MN1.phan_tich(H3, COT)
    g, ps = kq["gop"], kq["phuong_sai"]
    x = [-4.0, -10.0, 3.0]
    t = stats.ttest_1samp(x, 0.0)
    assert abs(g["tb"] + 11 / 3) < 1e-12 and g["df"] == 2
    assert abs(g["t"] - t.statistic) < 1e-9 and abs(g["p"] - t.pvalue) < 1e-9
    a, b = stats.t.interval(0.95, 2, loc=sum(x) / 3, scale=stats.sem(x))
    assert abs(g["ci_95"][0] - a) < 1e-9 and abs(g["ci_95"][1] - b) < 1e-9
    # var(x̄_i) = 127/3 = 42,333…; s_w² = (2·4 + 2·4 + 2·4)/6 = 4; ψ² = 42,333 − 4·(1/3) = 41; σ = √(4/2)
    assert abs(g["sd_giua"] ** 2 - 127 / 3) < 1e-9
    assert abs(ps["sw2"] - 4.0) < 1e-12 and abs(ps["psi2"] - 41.0) < 1e-9
    assert abs(ps["sigma"] - math.sqrt(2.0)) < 1e-12 and abs(ps["k_dieu_hoa"] - 3.0) < 1e-12


def test_chu_ky_thieu_mot_chu_ky_khong_ktc_va_dong_trong_bi_dem():
    h = H3 + _hang([[2, None, None], [None, None, None]])
    kq = MN1.phan_tich(h, COT)
    assert kq["n_nguoi"] == 4 and kq["n_khong_co_chu_ky"] == 1 and kq["n_dong"] == 5
    assert kq["phan_bo_so_chu_ky"] == {"1": 1, "3": 3}
    p4 = kq["tung_nguoi"][-1]
    assert p4["k"] == 1 and p4["ci_95"] is None and p4["ket_luan"] == "mot_chu_ky" and p4["dong"] == 4
    # s_w² chỉ từ người ≥ 2 chu kỳ; ψ² trừ s_w²·trung bình(1/k) trên MỌI người có chu kỳ (k = 3, 3, 3, 1)
    ps = kq["phuong_sai"]
    x = [-4.0, -10.0, 3.0, 2.0]
    tb = sum(x) / 4
    var = sum((v - tb) ** 2 for v in x) / 3
    assert abs(ps["sw2"] - 4.0) < 1e-12
    assert abs(ps["psi2"] - max(0.0, var - 4.0 * (1 / 3 * 3 + 1) / 4)) < 1e-9


def test_psi2_cat_o_0_khi_bien_thien_giua_nguoi_nho_hon_sai_so_trong_nguoi():
    kq = MN1.phan_tich(_hang([[-10, 0, 10], [-9, 1, 11], [-11, -1, 9]]), COT)
    assert kq["phuong_sai"]["psi2"] == 0.0 and kq["phuong_sai"]["psi"] == 0.0


@pytest.mark.parametrize("hang,cot,cum", [
    (H3, ["d1"], "cần ≥ 2 cột chu kỳ"),
    (H3, ["d1", "d1"], "khai trùng"),
    (H3, [f"c{i}" for i in range(31)], "> 30"),
    (_hang([[-2, "abc", -4], [-8, -10, -12]]), COT, "không phải số"),
    (_hang([[-2, -6, -4], [None, None, None]]), COT, "cần ≥ 2 để gộp"),
    (_hang([[-2, -6, -4], [-4, -4, -4]]), COT, "không có biến thiên"),
])
def test_tu_choi_du_lieu_khong_phan_tich_duoc(hang, cot, cum):
    with pytest.raises(MN1.TuChoi, match=re.escape(cum)):
        MN1.phan_tich(hang, cot)


# ── Khoá đối chiếu Python · R · SPSS ─────────────────────────────────────────────────────────────────────────────────
def test_khoa_doi_chieu_python_r_spss():
    kq = P.tinh("n_cua_1", H3, dict(TS))
    so = MN1.so_doi_chieu(kq)
    assert P.cac_so_doi_chieu("n_cua_1", kq) == so
    assert set(MN1.ten_khoa_doi_chieu(TS)) <= set(so)
    assert {"tb_1", "cl_1", "ch_1", "tb_3", "psi2"} <= set(so) and so["n_nguoi"] == 3
    assert "psi2" not in MN1.khoa_spss(so) and set(MN1.khoa_spss(so)) == set(so) - {"psi2"}
    spss = MN1.kich_ban_spss(TS, "/tmp/ra.csv")
    assert any("AGGREGATE" in d for d in spss) and any("VARSTOCASES" in d for d in spss)
    assert spss[-1].rstrip(".").endswith("/KEEP=khoa gia_tri")


@pytest.mark.skipif(shutil.which("Rscript") is None, reason="máy không có Rscript")
def test_r_doc_lap_khop_python(tmp_path):
    h = H3 + _hang([[2, None, None], [0.5, -1.5, None]])
    csv = tmp_path / "nguoi.csv"
    csv.write_text("ma,d1,d2,d3\n" + "".join(
        f"{r['ma']}," + ",".join("" if r[c] is None else str(r[c]) for c in COT) + "\n" for r in h),
        encoding="utf-8", newline="\n")
    dau = (f'df <- read.csv("{csv.as_posix()}")\n'
           'ghi <- function(k, v) cat(k, "=", format(v, digits = 17), "\\n")\n')
    (tmp_path / "n1.R").write_text(dau + MN1.kich_ban_r(TS), encoding="utf-8", newline="\n")
    ra = subprocess.run(["Rscript", str(tmp_path / "n1.R")], capture_output=True, text=True, timeout=120, check=True)
    r = {d.split("=")[0].strip(): float(d.split("=")[1]) for d in ra.stdout.splitlines()
         if re.match(r"^[a-z0-9_]+ = [-+0-9.eE]+\s*$", d)}  # bỏ dòng in của t.test («t = …, df = …»)
    so = MN1.so_doi_chieu(P.tinh("n_cua_1", h, dict(TS)))
    assert set(r) == set(so)
    for k, v in so.items():
        assert abs(r[k] - v) <= 1e-9 * max(1.0, abs(v)), (k, r[k], v)


# ── Nối dây G4 · G6 ──────────────────────────────────────────────────────────────────────────────────────────────────
def test_hop_dong_sap_ho_n_cua_1_doc_quyen_va_khong_bat_nham():
    sap4 = BTTK.BIEN_THE["n_of_1"]["phuong_phap_sap4"]
    assert HDS.ho_mo_hinh(sap4) == {"n_cua_1"}
    for chu in ("độ nhạy", "Cox", "hazard", "logistic", "hỗn hợp", "ghép cặp"):
        assert chu.casefold() not in sap4.casefold(), chu
    assert "n_cua_1" not in HDS.ho_mo_hinh("Thử nghiệm ngẫu nhiên bắt chéo; hồi quy tuyến tính nửa hiệu số")
    assert "n_cua_1" not in HDS.ho_mo_hinh("[CẦN: N-of-1] Hồi quy logistic đa biến")


def test_g6_nhan_ho_script_n_cua_1():
    import g6_quality_gate as G6Q  # noqa: PLC0415

    assert G6Q._ho_mo_hinh_script("kq <- loat_n_cua_1(df, cot_chu_ky = c('hieu_ck1', 'hieu_ck2'))") == ["n_cua_1"]
    assert "loat_n_cua_1 <- function" in G6.HAM_R_N_CUA_1


def test_g6_ap_n_cua_1_theo_vai_ma_tran_va_dung_khi_thieu():
    v = {"vai_tro_ma_tran": {"ket_cuc": "hieu_ck3", "lan_do": {"hieu_ck3": ["hieu_ck1", "hieu_ck2"]}},
         "all_vars": ["record_id", "hieu_ck1", "hieu_ck2", "hieu_ck3"]}
    assert G6.ap_n_cua_1(v) is None
    assert v["n1_cot"] == ["hieu_ck1", "hieu_ck2", "hieu_ck3"] and v["n1_nhan"] == "record_id"
    assert v["covariates"] == []
    assert "G6 không đoán theo tên biến" in G6.ap_n_cua_1({"vai_tro_ma_tran": {"ket_cuc": "hieu_ck3"},
                                                          "all_vars": ["hieu_ck3"]})
    vang = {"vai_tro_ma_tran": {"ket_cuc": "hieu_ck3", "lan_do": {"hieu_ck3": ["hieu_ck9"]}},
            "all_vars": ["hieu_ck3"]}
    assert "KHÔNG có trong từ điển G5: hieu_ck9" in G6.ap_n_cua_1(vang)


def test_gia_dinh_n_cua_1_chuan_tb_nguoi_va_mot_chu_ky():
    kq = P.tinh("n_cua_1", H3, dict(TS))
    kiem = {k["kiem"]: k["ket_qua"] for k in GD._dac_thu("n_cua_1", kq, {})}
    assert kiem == {"chuan_tb_nguoi": "dat", "so_chu_ky": "dat", "mang_sang": "thong_tin"}
    lech = dict(kq, shapiro={"W": 0.7, "p": 0.001})
    assert {k["kiem"]: k["ket_qua"] for k in GD._dac_thu("n_cua_1", lech, {})}["chuan_tb_nguoi"] == "vi_pham"
    dat, _loi = GD.phan_quyet(GD._dac_thu("n_cua_1", lech, {}), None)
    assert not dat  # vi phạm không có cách xử lý ⇒ chặn, không tự đổi phép kiểm
    hai = P.tinh("n_cua_1", _hang([[-2, -6, -4], [-8, None, None]]), dict(TS))
    k2 = {k["kiem"]: k["ket_qua"] for k in GD._dac_thu("n_cua_1", hai, {})}
    assert k2["chuan_tb_nguoi"] == "chua_do" and k2["so_chu_ky"] == "thong_tin"


def test_hinh_rung_ve_duoc_va_so_tren_hinh_trung_ket_qua(tmp_path):
    pytest.importorskip("matplotlib")
    import bieu_do_n_cua_1 as BN1  # noqa: PLC0415

    assert VB.HINH["n_cua_1_forest"][0] == "bieu_do_n_cua_1.py"
    kq = P.tinh("n_cua_1", H3 + _hang([[2, None, None]]), dict(TS))
    a = BN1.ve_rung(kq, tmp_path / "rung", "vi")
    BN1.ve_rung(kq, tmp_path / "rung_en", "en")
    assert (tmp_path / "rung.png").exists() and (tmp_path / "rung.json").exists()
    assert [p["tb"] for p in a["tung_nguoi"]] == [p["tb"] for p in kq["tung_nguoi"]]
    assert a["gop"]["ci_95"] == kq["gop"]["ci_95"] and a["tung_nguoi"][-1]["ci_95"] is None
    with pytest.raises(BN1.LoiBieuDo):
        BN1.ve_rung({"tung_nguoi": kq["tung_nguoi"][:1], "gop": kq["gop"]}, tmp_path / "x", "vi")


def test_danh_muc_hinh_va_so_do_luong_mot_truc_theo_chu_ky():
    dm = VB.DANH_MUC["n_cua_1"]
    assert dm["bat_buoc"] == ["so_do_luong", "n_cua_1_forest"] and "CENT 2015" in dm["chuan"]
    mau = VB.MAU_SO_DO_LUONG_BIEN_THE["n_of_1"]
    assert all(not h[2] for h in mau)  # một trục: mọi người nhận cả hai điều trị
    assert mau[-1][0].startswith("Đưa vào phân tích") and mau[-1][1] == "chinh"
    # hộp «Loại khỏi phân tích» do bộ giả lập/người điền theo dữ liệu (n trong dữ liệu − n phân tích)
    assert any("loại khỏi phân tích" in h[0].casefold() for h in mau if h[1] == "loai")
    meta = {"gate_params": {"G1": {"bien_the_thiet_ke": {"ma": "n_of_1"}}}}
    assert BTTK.thiet_ke_hinh(meta) == "n_cua_1" and BTTK.mau_so_do_luong(meta) == "n_of_1"
    assert BTTK.nhan_thiet_ke(meta).startswith("Loạt thử nghiệm N-of-1")


# ── Kịch bản trọn vòng ───────────────────────────────────────────────────────────────────────────────────────────────
def test_sinh_n_cua_1_tat_dinh_dung_mo_hinh_va_thieu_dung_so():
    import random  # noqa: PLC0415

    spec = KHO.kich_ban_kho()["rct_n_cua_1"]["bien_the"]["n_cua_1"]
    a, b = [{} for _ in range(400)], [{} for _ in range(400)]
    GL._sinh_n_cua_1(a, spec, random.Random(7))
    GL._sinh_n_cua_1(b, spec, random.Random(7))
    assert a == b
    assert sum(1 for r in a if any(r[c] is None for c in spec["cot_a"] + spec["cot_b"])) == spec["thieu"]
    # lỡ hẹn đo: cờ «đo đủ» của chu kỳ = 0 và CẢ HAI lần đo trống; chu kỳ khác cờ = 1 và đủ hai lần đo (logic nhánh
    # của từ điển chỉ hỏi lần đo khi cờ = 1 ⇒ G5 không coi ô trống là thiếu trường bắt buộc)
    for r in a:
        for cd, ca, cb in zip(spec["cot_do_du"], spec["cot_a"], spec["cot_b"]):
            assert (r[cd] == 0) == (r[ca] is None) == (r[cb] is None)
    assert sum(r[c] == 0 for r in a for c in spec["cot_do_du"]) == spec["thieu"]
    assert all(r[c] is None for r in a for c in spec["calc"])
    d = [[r[cb] - r[ca] for ca, cb in zip(spec["cot_a"], spec["cot_b"])] for r in a
         if all(r[c] is not None for c in spec["cot_a"] + spec["cot_b"])]
    kq = MN1.phan_tich([dict(zip(COT, x)) for x in d], COT)
    # 398 người: hiệu gộp gần T = −4 (SE ≈ √(ψ² + 2σ²/3)/√398 ≈ 0,4), σ̂ gần 8
    assert abs(kq["gop"]["tb"] - spec["hieu_ung"]) < 1.5
    assert abs(kq["phuong_sai"]["sigma"] - spec["sd_trong"]) < 1.0


def test_kich_ban_n_cua_1_khai_dung_bien_the_va_vao_ci():
    kb = KHO.kich_ban_kho()["rct_n_cua_1"]
    g1 = kb["pi"]["G1"]
    assert g1["bien_the_thiet_ke"]["ma"] == "n_of_1"
    assert set(dict(BTTK.BIEN_THE["n_of_1"]["muc"])) <= set(g1["bien_the_thiet_ke"])
    ts = g1["bien_the_thiet_ke"]["co_mau"]["tham_so"]
    assert (ts["sd_trong"], ts["sd_tuong_tac"], ts["so_chu_ky"], ts["hieu_ung"]) == (8, 4, 3, 4)
    # G6: cột chu kỳ đúng thứ tự vai lan_do → ket_cuc_chinh của ma trận
    mt = kb["bien_so"]["ma_tran"]
    kc = next(d[3] for d in mt if d[2] == "ket_cuc_chinh")
    lan = [d[3] for d in mt if d[2] == "lan_do"]
    chinh = next(a for a in kb["ho_so_tron_vong"]["g6"] if a["id"] == "MT1_chinh")
    assert chinh["tham_so"]["cot_chu_ky"] == [*lan, kc]
    meta = kb["bien_so"]["meta_bien"]
    n1 = kb["bien_the"]["n_cua_1"]
    for c, a, b in zip(n1["cot_do_du"], n1["cot_a"], n1["cot_b"]):
        assert meta[a]["nhanh"] == meta[b]["nhanh"] == f"[{c}] = '1'"
    assert K16.KICH_BAN["rct_n_cua_1"] == "rct_n_cua_1"
    ci = (ROOT / ".github/workflows/gia-lap-16.yml").read_text(encoding="utf-8")
    assert "kb: rct_n_cua_1," in ci


def test_khung_bieu_bang_n_cua_1_tung_nguoi_gop_va_rung():
    """Chương dự kiến kết quả của loạt N-of-1: bảng từng người (CENT 17a), bảng gộp + thành phần phương sai, hình
    rừng — không rơi về khuôn RCT song song (n/N theo nhóm) hay khuôn mô tả."""
    ma_tran = [{"muc_tieu": "1", "khai_niem": "hiệu huyết áp", "vai_tro": vai, "bien": b, "kieu": "lien_tuc"}
               for vai, b in (("lan_do", "hieu_ck1"), ("lan_do", "hieu_ck2"), ("ket_cuc_chinh", "hieu_ck3"))]
    ngc = KBB.NguCanh("rct", ["Ước lượng hiệu huyết áp từng người"], {}, ma_tran, [], bien_the="n_of_1")
    kh = KBB._khung_muc_tieu(ngc, 1, "Ước lượng hiệu huyết áp từng người")
    assert [k.loai for k in kh] == ["bang", "bang", "bieu_do"]
    assert "3 chu kỳ" in kh[0].ten and kh[0].cot[0].startswith("Người tham gia")
    assert "k − 1 bậc tự do" in kh[0].cot[-1]
    assert kh[1].dong[0][0].startswith("Hiệu trung bình quần thể") and any("ψ" in d[0] for d in kh[1].dong)
    assert kh[2].dac_ta["kieu"] == "forest" and kh[2].dac_ta["nhan"][-1] == "Gộp" and kh[2].dac_ta["ref"] == 0.0
    # K9 của đề cương nộp: không hàng/nhãn giữ chỗ «…» (bảng liệt kê đúng đơn vị — mỗi hàng một người)
    assert all(d[0] != "…" for d in kh[0].dong) and "…" not in kh[2].dac_ta["nhan"]
    # bảng đặc điểm nền và bảng tác hại của loạt N-of-1: không có nhóm phân bổ; tác hại theo TỪNG điều kiện (CENT 19)
    nen = KBB._bang_dac_diem(ngc)
    assert not any("Nhóm" in c for c in nen.cot) and "N-of-1" in nen.ten
    tac_hai = KBB._khung_an_toan(ngc)
    assert tac_hai and "từng điều kiện" in tac_hai[0].ten and tac_hai[0].cot[1:] == [
        "Điều kiện can thiệp: n (%)", "Điều kiện chứng: n (%)"]
    # biến thể khác cùng mã chuỗi rct không nhận khuôn này
    ngc2 = KBB.NguCanh("rct", ["Ước lượng hiệu huyết áp"], {}, ma_tran, [], bien_the="")
    assert not any("từng người" in k.ten for k in KBB._khung_muc_tieu(ngc2, 1, "Ước lượng hiệu huyết áp"))


# ── Đề cương nộp và SAP G4 của loạt N-of-1 ──────────────────────────────────────────────────────────────────────────
def test_lam_sach_doi_cong_giua_hai_tu_nhung_giu_bieu_thuc_toan():
    """«+» giữa hai từ ⇒ «và»; công thức phương sai của cỡ mẫu («ψ² + 2σ²/k», «τ_i + ε_ij») giữ nguyên dấu cộng."""
    import sinh_de_cuong_nop_hoi_dong as SDC  # noqa: PLC0415

    assert "ψ² + 2σ²/k" in SDC.lam_sach("phương sai ψ² + 2σ²/k = 58,67")
    assert "τ_i + ε_ij" in SDC.lam_sach("hiệu bằng τ_i + ε_ij")
    assert SDC.lam_sach("SPSS + R") == "SPSS và R"
    assert "Complete case và MI" in SDC.lam_sach("Complete case + MI")


def test_gia_dinh_co_mau_n_cua_1_in_tham_so_g3_va_can_cu():
    """Đoạn cỡ mẫu của loạt N-of-1 nêu σ, ψ, hiệu cần phát hiện, số chu kỳ và căn cứ (SPENT 2019 mục 14)."""
    from types import SimpleNamespace  # noqa: PLC0415

    import sinh_de_cuong_nop_hoi_dong as SDC  # noqa: PLC0415

    bt = {"ma": "n_of_1", "co_mau": {"nguon": "Jiang 2025 (PMID 40690192)",
                                     "tham_so": {"sd_trong": 8, "sd_tuong_tac": 4, "so_chu_ky": 3, "hieu_ung": 4}}}
    n = SimpleNamespace(meta={"gate_params": {"G1": {"bien_the_thiet_ke": bt}}}, td=SimpleNamespace(thay=str))
    cau = SDC._gia_dinh_n_cua_1(n, bt)
    assert len(cau) == 1 and "σ = 8" in cau[0] and "ψ = 4" in cau[0] and "3 chu kỳ" in cau[0]
    assert "căn cứ: Jiang 2025 (PMID 40690192)" in cau[0]
    assert SDC._gia_dinh_n_cua_1(n, dict(bt, ma="crossover")) == []


def test_sap_g4_quan_the_phan_tich_chinh_cua_n_cua_1():
    """Quần thể phân tích chính của loạt N-of-1 lấy từ biến thể (chính sách điều trị, theo thứ tự đã phân bổ) —
    không dùng khuôn «ITT theo nhóm được phân bổ» của RCT song song; biến thể không khai ⇒ chuỗi rỗng."""
    import run_g4_auto as R4  # noqa: PLC0415

    meta = {"gate_params": {"G1": {"bien_the_thiet_ke": {"ma": "n_of_1"}}}}
    cau = R4._quan_the_phan_tich_bien_the(meta)
    assert "thứ tự đã được phân bổ ngẫu nhiên trong từng chu kỳ" in cau and "chính sách điều trị" in cau
    assert "nhóm được phân bổ" not in cau
    assert R4._quan_the_phan_tich_bien_the({"gate_params": {"G1": {}}}) == ""


# ── Bản thảo G7 theo CENT 2015 (11/12/2026, lượt trọn vòng 7–8) ───────────────────────────────────────────────────────
def test_theo_chu_ky_va_tuong_quan_trong_nguoi_tinh_tay():
    """CENT 2015 mục 17a.1 (kết quả từng giai đoạn) và 18 (tương quan trong người): hiệu B − A từng chu kỳ trên người
    CÓ trong ước lượng; tương quan = ψ² / (ψ² + s_w²) của mô hình hai tầng."""
    kq = MN1.phan_tich(H3, COT, "ma")
    tck = kq["theo_chu_ky"]
    assert [(c["chu_ky"], c["cot"], c["n"]) for c in tck] == [(1, "d1", 3), (2, "d2", 3), (3, "d3", 3)]
    # d1 = [−2, −8, 1] ⇒ tb −3, s² = (1 + 25 + 16)/2 = 21 · d2 = [−6, −10, 3] ⇒ s² = 133/3 · d3 = [−4, −12, 5] ⇒ 217/3
    assert abs(tck[0]["tb"] + 3.0) < 1e-12 and abs(tck[0]["sd"] ** 2 - 21.0) < 1e-9
    assert abs(tck[1]["tb"] + 13 / 3) < 1e-12 and abs(tck[1]["sd"] ** 2 - 133 / 3) < 1e-9
    assert abs(tck[2]["tb"] + 11 / 3) < 1e-12 and abs(tck[2]["sd"] ** 2 - 217 / 3) < 1e-9
    assert abs(kq["phuong_sai"]["tuong_quan_trong_nguoi"] - 41 / 45) < 1e-12  # ψ² = 41, s_w² = 4
    # người một chu kỳ vẫn trong ước lượng ⇒ đếm ở chu kỳ 1; dòng không chu kỳ nào ⇒ không đếm ở đâu
    kq2 = MN1.phan_tich(H3 + _hang([[2, None, None], [None, None, None]]), COT)
    assert [c["n"] for c in kq2["theo_chu_ky"]] == [4, 3, 3] and abs(kq2["theo_chu_ky"][0]["tb"] + 7 / 4) < 1e-12


def test_tuong_quan_trong_nguoi_bang_0_khi_psi2_cat_o_0():
    kq = MN1.phan_tich(_hang([[1, -1, 1], [-1, 1, -1], [1, -1, 1]]), COT)
    assert kq["phuong_sai"]["psi2"] == 0.0 and kq["phuong_sai"]["tuong_quan_trong_nguoi"] == 0.0


def test_so_do_luong_n1_tach_ngung_theo_chu_ky_va_g7_nhan_theo_vi_tri():
    """CENT 2015 mục 13c «… with reasons, and period in which this occurred»: hai hộp ngừng (chu kỳ đầu tiên / các chu
    kỳ sau) đều có lý do; G7 nhận hộp theo VỊ TRÍ của mẫu, sổ khác mẫu ⇒ None (không đọc nhầm hộp)."""
    import run_g7_auto as G7  # noqa: PLC0415

    mau = VB.MAU_SO_DO_LUONG_BIEN_THE["n_of_1"]
    loai = [h for h in mau if h[1] == "loai"]
    assert [h[0].split(" (")[0] for h in loai][2:4] == [
        "Ngừng trong chu kỳ đầu tiên", "Ngừng ở các chu kỳ sau, trước khi hoàn thành mọi chu kỳ đã định"]
    assert all("Mất liên lạc" in h[3] and "Biến cố bất lợi" in h[3] for h in loai[2:4])
    assert [h[0] for h in mau if h[1] == "chinh"][2:5] == [
        "Bắt đầu chu kỳ đầu tiên", "Hoàn thành chu kỳ đầu tiên", "Hoàn thành mọi chu kỳ đã định"]
    # bộ giả lập điền hộp ngừng ở các chu kỳ sau theo tỷ lệ riêng (không rơi về mặc định 0,2 của hộp lạ)
    assert dict(GL.TronVong._TY_LE_LOAI_LUONG)["ngừng ở các chu kỳ sau"] == 0.04
    hop = [{"buoc": h[0], "loai": h[1], "n": i} for i, h in enumerate(mau)]
    m = G7._hop_luong_n1_g7(hop)
    assert m is not None and m["ngung_1"]["buoc"].startswith("Ngừng trong chu kỳ đầu tiên")
    assert m["ngung_sau"]["buoc"].startswith("Ngừng ở các chu kỳ sau") and m["phan_tich"] is hop[-1]
    assert m["xong_ck1"]["buoc"] == "Hoàn thành chu kỳ đầu tiên" and m["loai_pt"]["buoc"].startswith("Loại khỏi")
    assert G7._hop_luong_n1_g7([h for h in hop if not h["buoc"].startswith("Ngừng ở")]) is None  # sổ cũ một hộp ngừng
    doi = [dict(h, buoc="Ngừng (mất theo dõi)") if h["buoc"].startswith("Ngừng trong") else h for h in hop]
    assert G7._hop_luong_n1_g7(doi) is None


_MD_N1 = ("# Huyết áp: loạt thử nghiệm N-of-1\n\n## KẾT QUẢ\n\n40 người được ghi danh vào loạt thử nghiệm N-of-1 và "
          "được phân bổ ngẫu nhiên thứ tự can thiệp; 38 người nhận can thiệp; 33 người được phân tích kết cục chính."
          "\n\n*Bảng 1. Đặc điểm nền của người tham gia loạt thử nghiệm N-of-1*\n\n| Đặc điểm | Toàn bộ |\n|---|---|\n"
          "| Tuổi | 58 |\n")


def _consort_n1(md, bien_the):
    import tieu_chi_ban_thao as TBT  # noqa: PLC0415

    return {r.ma: (r.trang_thai, r.thieu) for r in TBT.doi_chieu_ban_thao(md, "rct", bien_the=bien_the)["ket_qua"]
            if r.chuan == "CONSORT 2025" and r.ma in ("22a", "25")}


def test_consort_22a_25_theo_don_vi_cent_chi_khi_khai_n_of_1():
    """CENT 2015 thay «for each group» bằng «for series» (13a.2) và mục 15 không có nhóm ⇒ 22a/25 chấm theo cả loạt; RCT
    song song (không khai biến thể) vẫn đòi «theo từng nhóm»; câu chung «mọi người tham gia» không làm 25 đạt giả."""
    assert _consort_n1(_MD_N1, "n_of_1") == {  # bảng nền của đồ gá chỉ có nhân khẩu ⇒ mục 25 mới đạt một phần
        "22a": ("dat", []), "25": ("canh_bao", ["mới báo cáo một phần: bảng đặc điểm nền mới có biến nhân khẩu, "
                                                "chưa có đặc điểm lâm sàng nào"])}
    assert _consort_n1(_MD_N1, None) == {"22a": ("thieu", ["theo từng nhóm"]), "25": ("thieu", ["theo nhóm"])}
    md = _MD_N1.replace("được ghi danh vào loạt thử nghiệm N-of-1 và ", "").replace(
        "người tham gia loạt thử nghiệm N-of-1*", "mọi người tham gia*")
    kq = _consort_n1(md, "n_of_1")
    assert kq["22a"][0] == "thieu" and kq["25"] == ("thieu", ["của người tham gia cả loạt"])


def _tom_n1(kq, loc=""):
    return {"loai_dac_thu": "n_cua_1", "dac_thu": kq, "dac_ta_phan_tich": {"loc": loc},
            "thieu_theo_bien": {"d2": 1}, "n_loai_thieu": 1}


def test_g7_khoi_g6_n_cua_1_chep_dung_so_va_bo_ve_tuong_quan_khi_vang():
    import json  # noqa: PLC0415

    import run_g7_auto as G7  # noqa: PLC0415

    kq = MN1.phan_tich(H3, COT, "ma")
    tom = _tom_n1(kq)
    ra = "\n".join(G7._khoi_n_cua_1_g6(kq, "G6_x.json", " — phân tích chính", tom))
    assert "Hiệu trung bình quần thể (t một mẫu trên trung bình từng người) — phân tích chính" in ra
    assert "| 1 | `d1` | 3 | -3.0 |" in ra and "| `BN02` | 3 | -10.0 |" in ra and "| chứa 0 |" in ra
    assert f"tương quan giữa hiệu của hai chu kỳ trong cùng một người = {41 / 45!r}" in ra
    assert "`d2` thiếu ở 1 người; 1 người thiếu bị loại" in ra
    assert G7.kiem_so_trich_g6(ra, json.dumps(tom, ensure_ascii=False)) == []  # mọi số có nguyên văn trong tóm tắt G6
    cu = json.loads(json.dumps(kq))
    del cu["phuong_sai"]["tuong_quan_trong_nguoi"], cu["theo_chu_ky"]  # tóm tắt G6 sinh trước 11/12/2026
    ra_cu = "\n".join(G7._khoi_n_cua_1_g6(cu, "G6_x.json", "", None))
    assert "tương quan giữa hiệu" not in ra_cu and "G6 không ghi" not in ra_cu and "| Chu kỳ |" not in ra_cu


def test_g7_nhan_phan_tich_chinh_n_cua_1_khi_cung_cot_va_loc():
    import run_g7_auto as G7  # noqa: PLC0415

    dac_ta = {"loai_dac_thu": "n_cua_1", "cot_chu_ky": COT}
    kq = MN1.phan_tich(H3, COT, "ma")
    assert G7._phan_tich_chinh_g6(_tom_n1(kq), dac_ta) == "n_cua_1"
    assert G7._phan_tich_chinh_g6(_tom_n1(MN1.phan_tich(H3, COT[:2], "ma")), dac_ta) is None  # hai chu kỳ đầu
    assert G7._phan_tich_chinh_g6(_tom_n1(kq, loc="tuan_thu == 1"), dac_ta) is None  # lượt theo đề cương
    assert G7._phan_tich_chinh_g6(_tom_n1(kq), dict(dac_ta, cot_chu_ky=COT[::-1])) is None  # thứ tự khác


def test_g7_quan_the_loc_chi_lay_do_nhay_da_chay_dang_bien_bang_1(tmp_path):
    import json  # noqa: PLC0415

    import run_g7_auto as G7  # noqa: PLC0415

    (tmp_path / "G6_SAP_ket_qua.json").write_text(json.dumps({"dac_ta": {"tep": "G6_DAC_TA_SAP.json"}, "phan_tich": [
        {"id": "S1", "vai": "do_nhay", "trang_thai": "DA_CHAY", "uoc_luong": {"n_total": 30}},
        {"id": "S2", "vai": "do_nhay", "trang_thai": "DA_CHAY", "uoc_luong": {"n_total": 28}},
        {"id": "S3", "vai": "do_nhay", "trang_thai": "LOI", "uoc_luong": {"n_total": 27}},
        {"id": "P1", "vai": "chinh", "trang_thai": "DA_CHAY", "uoc_luong": {"n_total": 33}}]}),
        encoding="utf-8", newline="\n")
    (tmp_path / "G6_DAC_TA_SAP.json").write_text(json.dumps({"phan_tich": [
        {"id": "S1", "tham_so": {"loc": "tuan_thu == 1"}}, {"id": "S2", "tham_so": {"loc": "tuoi > 60"}},
        {"id": "S3", "tham_so": {"loc": "tuan_thu == 1"}}, {"id": "P1", "tham_so": {"loc": "tuan_thu == 1"}}]}),
        encoding="utf-8", newline="\n")
    rv = [{"variable": "tuan_thu", "label": "Tuân thủ đề cương ở mọi giai đoạn"}]
    assert G7._quan_the_loc_n1_g7(tmp_path, rv) == [("S1", "tuan_thu", "Tuân thủ đề cương ở mọi giai đoạn", 30)]
    assert G7._quan_the_loc_n1_g7(tmp_path / "khong_co", rv) == []


@pytest.mark.parametrize("vao,ra", [
    ("Hạ huyết áp buổi tối: loạt thử nghiệm N-of-1 ngẫu nhiên", "Hạ huyết áp buổi tối"),
    ("Hạ áp: thử nghiệm ngẫu nhiên bắt chéo", "Hạ áp"),
    ("Đái tháo đường: kiểm soát đường huyết", "Đái tháo đường: kiểm soát đường huyết"),
    ("Tăng huyết áp", "Tăng huyết áp"), (": thử nghiệm", ": thử nghiệm"), (None, "")])
def test_g7_chu_de_lam_sang_bo_duoi_thiet_ke(vao, ra):
    import run_g7_auto as G7  # noqa: PLC0415

    assert G7._chu_de_lam_sang_g7(vao) == ra


def test_g7_ten_bang1_theo_bien_the(tmp_path):
    import json  # noqa: PLC0415

    import run_g7_auto as G7  # noqa: PLC0415

    assert G7._ten_bang1_bien_the_g7(tmp_path) is None
    (tmp_path / "study_meta.json").write_text(json.dumps(
        {"gate_params": {"G1": {"bien_the_thiet_ke": {"ma": "n_of_1"}}}}), encoding="utf-8", newline="\n")
    assert G7._ten_bang1_bien_the_g7(tmp_path) == "Đặc điểm nền của người tham gia loạt thử nghiệm N-of-1"


def test_bang1_n_cua_1_cung_quan_the_voi_phan_tich(monkeypatch):
    """Lượt trọn vòng 7: Bảng 1 N = 35 cạnh «Phân tích: N = 33» — người thiếu hiệu ở một chu kỳ phải ra khỏi Bảng 1 như
    ra khỏi phân tích chính (complete case trên MỌI cột chu kỳ)."""
    pd = pytest.importorskip("pandas")
    df = pd.DataFrame({"ma": list("abcde"), "tuoi": [50, 61, 72, 83, 44],
                       "d1": [1, 2, 3, 4, 5], "d2": [1, "", 3, 4, 5], "d3": [1, 2, 3, None, 5]})
    monkeypatch.setattr(P, "_doc_df_khoa", lambda study, can, loc=None: (df.copy(), None, {}))
    monkeypatch.setattr(P, "_nhan_lua_chon", lambda study, toi_thieu=3: {})
    t1 = P.bang1_dac_thu("X", "n_cua_1", {"cot_chu_ky": COT, "nhan_nguoi": "ma", "vars": ["tuoi"]})
    assert t1["n_per_group"] == {"Toàn bộ": 3}


def test_g7_khoi_n_cua_1_phuong_phap_tu_khoi_bien_the_va_o_can_khi_vang_so_lieu(tmp_path):
    """Lượt trọn vòng 8: `randomization_type` (đặc tả PI) chỉ được khai ở G10 — dòng «Thứ tự can thiệp và kiểu
    ngẫu nhiên hoá» lấy khối biến thể G1 (không thành ô [CẦN] rồi bị lấp bằng câu G1 không nêu ràng buộc, CONSORT
    17b); có khai thì nối thêm. Chưa có sổ sàng lọc / tóm tắt G6 ⇒ ô [CẦN] đúng nhãn, không bịa số."""
    import run_g7_auto as G7  # noqa: PLC0415

    bt = {"ma": "n_of_1", "so_chu_ky": "3 chu kỳ", "thu_tu_ngau_nhien": "Ngẫu nhiên theo khối cỡ 2 trong chu kỳ",
          "rua_thai": "Không rửa thải riêng", "ket_cuc_lap": "Huyết áp đo bằng máy đã kiểm định",
          "mo_hinh": "Hiệu B − A từng người; gộp t một mẫu. Kế hoạch báo cáo: bảng từng người"}
    meta = {"gate_params": {"G1": {"bien_the_thiet_ke": bt}}}
    ra = G7._khoi_n_cua_1_g7(tmp_path, "X", meta, {}, None)
    p3 = "\n".join(ra["phuong_phap_3"])
    assert "*Thứ tự can thiệp và kiểu ngẫu nhiên hoá:* ngẫu nhiên theo khối cỡ 2 trong chu kỳ.  " in p3
    assert "CENT 2015; Vohra 2015, PMID 25976398" in p3 and "[CẦN" not in p3
    pp = "\n".join(ra["phuong_phap"])
    assert "Senn 2019, PMID 28882093" in pp and "Kế hoạch báo cáo" not in pp
    ra2 = G7._khoi_n_cua_1_g7(tmp_path, "X", dict(meta, randomization_type="không phân tầng (SPIRIT 21b)"), {}, None)
    assert ("kiểu ngẫu nhiên hoá:* ngẫu nhiên theo khối cỡ 2 trong chu kỳ; không phân tầng.  "
            in "\n".join(ra2["phuong_phap_3"]))
    kq = "\n".join(ra["ket_qua"])
    assert kq.startswith("**Loạt thử nghiệm N-of-1 (CENT 2015):**") and kq.count("[CẦN") == 2
    assert "*Số người và chu kỳ của loạt:* [CẦN" in kq and "*Số giai đoạn và thử nghiệm được phân tích:* [CẦN" in kq
    assert G7._khoi_n_cua_1_g7(tmp_path, "X", {"gate_params": {"G1": {"bien_the_thiet_ke": {"ma": "crossover"}}}},
                               {}, None) == {"phuong_phap_3": [], "phuong_phap": [], "ket_qua": []}


def test_cent_2a2_nhan_ly_do_dung_truoc_ket_luan_chon_n_of_1():
    """Lượt trọn vòng 9: lý do thật (câu G1 `design_rationale` «… cho từng người: bệnh mạn ổn định … nên chọn loạt thử
    nghiệm N-of-1») không khớp CENT 2015 mục 2a.2 — bản thảo chỉ «đạt» nhờ câu MỤC TIÊU, báo cáo tổng hợp thì thiếu.
    Câu chỉ tả thiết kế, hay lý do đặt ngoài chương thiết kế/đặt vấn đề, vẫn thiếu."""
    import tieu_chi_ban_thao as TBT  # noqa: PLC0415

    def muc(md):
        return next((r.trang_thai, r.thieu) for r in TBT.doi_chieu_ban_thao(md, "rct", bien_the="n_of_1")["ket_qua"]
                    if r.chuan == "CENT 2015" and r.ma == "2a.2")

    ly = ("Câu hỏi là giờ uống nào tốt hơn cho TỪNG người: bệnh mạn ổn định, tác dụng hồi phục sau khi đổi lại, "
          "nên chọn loạt thử nghiệm N-of-1.")
    dau = "# Huyết áp: loạt thử nghiệm N-of-1\n\n## PHƯƠNG PHÁP\n\n"
    assert muc(dau + f"*Thiết kế thử nghiệm:* {ly}\n") == ("dat", [])
    assert muc(dau + "*Thiết kế thử nghiệm:* Loạt thử nghiệm N-of-1 gồm 3 chu kỳ, nên dùng máy đo tự động.\n") == (
        "thieu", ["lý do dùng N-of-1"])
    assert muc(dau + f"x\n\n## KẾT QUẢ\n\n{ly}\n") == ("thieu", ["lý do dùng N-of-1"])
