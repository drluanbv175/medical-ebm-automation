"""24/12/2026 — N chia ra các nhóm đúng như bộ tính đã tính, ở mọi hồ sơ của đề tài.

Đọc hồ sơ cỡ mẫu của 60 bài thử thì thấy: «784 người (262 ca, mỗi ca 2 chứng)» trong khi 262 × 3 = 786; «hai nhóm
bằng nhau» ở bài tính với 30% phơi nhiễm; «960 người mỗi nhóm (N tổng = 960)» ở bài 320 ca và 640 chứng; sơ đồ dự kiến
của thử nghiệm 218 người vẽ hai ô 87 + 87; nghiên cứu ca bắt chéo đếm 894 cửa sổ thời gian thành 894 người ở cả hồ sơ
nộp Hội đồng Đạo đức. Mọi cổng đều cho qua. Cách chia nay do MỘT nơi khai (`co_mau_bien_the.cach_chia`) và mọi hồ sơ
cùng đọc."""
import json
import math
import re
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

GOC = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(GOC / "tools"))
sys.path.insert(0, str(GOC / "tests"))

import bien_the_thiet_ke as BTTK  # noqa: E402
import co_mau_bien_the as CMB  # noqa: E402
import g3_quality_gate as GQ3  # noqa: E402
import run_g3_auto as G3  # noqa: E402
import run_g5_auto as G5  # noqa: E402
import run_g7_auto as G7  # noqa: E402
import run_g10_assemble as G10  # noqa: E402
import sinh_de_cuong_nop_hoi_dong as SDC  # noqa: E402
from _chuoi_da_chot import dung_g0_g1_da_chot  # noqa: E402

DEU = {"kieu": "deu", "so_nhom": 2}
BON = {"kieu": "deu", "so_nhom": 4}
TRINH_TU = {"kieu": "trinh_tu", "so_nhom": 2}
LECH = {"kieu": "lech", "ty_le": 0.3}
GHEP = {"kieu": "bo_ghep", "so_chung": 2}
CA_CHUNG = {"kieu": "ca_chung", "so_chung": 2.0}
NHAN = {"nguoi": "người bệnh", "dong": "cửa sổ thời gian", "ca": "cửa sổ nguy cơ", "chung": "cửa sổ đối chứng"}
TU = {"kieu": "tu_doi_chung", "so_chung": 2, "nhan": NHAN}
KHONG = {"kieu": "khong_chia"}


# ─────────────────────────────────────────────────────────────── bù mất theo dõi rồi chia tròn nhóm
@pytest.mark.parametrize("truoc,bo,chia,sau", [
    (744, 0.05, GHEP, 786), (548, 0.05, DEU, 578), (174, 0.2, DEU, 218), (608, 0.1, BON, 676), (283, 0.05, TU, 298),
    (5653, 0.1, LECH, 6282), (200, 0.2, DEU, 250), (100, None, DEU, 100), (66, 0.1, TRINH_TU, 74),
])
def test_n_sau_du_phong_chia_het_cho_so_nguoi_cua_mot_bo(truoc, bo, chia, sau):
    boi = CMB.boi_so(chia)
    n = CMB.n_sau_du_phong(truoc, bo, boi)
    assert n == sau and n % boi == 0
    # vẫn là số NHỎ NHẤT đủ bù và chia hết: bớt một bộ là thiếu
    assert (n - boi) * (1 - (bo or 0)) < truoc <= n * (1 - (bo or 0)) + 1e-6


@pytest.mark.parametrize("chia,n,so", [
    (DEU, 218, [109, 109]), (BON, 676, [169] * 4), (TRINH_TU, 74, [37, 37]), (LECH, 6282, [1885, 4397]),
    (GHEP, 786, [262, 524]), (CA_CHUNG, 960, [320, 640]), (DEU, 7, [4, 3]),
])
def test_so_tung_nhom_cong_lai_dung_bang_tong(chia, n, so):
    assert CMB.so_tung_nhom(chia, n) == so and sum(so) == n


def test_thiet_ke_khong_chia_nhom_thi_khong_bia_so_moi_nhom():
    for chia in (KHONG, TU, {"kieu": "buoc_thang"}):
        assert CMB.so_tung_nhom(chia, 100) is None and CMB.boi_so(chia) == 1
    # hai nhóm lệch ngay trong kế hoạch: không có MỘT con số «mỗi nhóm»
    assert CMB.n_moi_nhom(LECH, 6282) is None and CMB.n_moi_nhom(CA_CHUNG, 960) is None
    assert CMB.n_moi_nhom(DEU, 218) == 109 and CMB.n_moi_nhom(GHEP, 744) == 248


# ─────────────────────────────────────────────────────────────── ai quyết cách chia
@pytest.mark.parametrize("ma,tham_so,can", [
    ("propensity_weighting", {"ty_le_dieu_tri": 0.3}, LECH), ("propensity_weighting", {"ty_le_dieu_tri": 0.5}, DEU),
    ("competing_risks", {"ty_le_nhom": 0.3}, LECH),
    # 26/12/2026: ca–thuần tập đo phơi nhiễm ở tiểu thuần tập và mọi ca ở ngoài, tỷ lệ phơi nhiễm của hai phần khác nhau
    ("case_cohort", {"ty_le_nhom": 0.3}, KHONG),
    ("count_outcome", {"ty_le_phan_bo": 1}, DEU), ("factorial_rct", {}, BON), ("crossover", {}, TRINH_TU),
    ("stepped_wedge", {}, {"kieu": "buoc_thang"}), ("genetic_association", {"ty_le_chung": 2}, CA_CHUNG),
    ("single_arm", {}, KHONG), ("n_of_1", {}, KHONG), ("ecological", {}, KHONG),
    ("target_trial_emulation", {"ty_le_dieu_tri": 0.3}, LECH),  # kế thừa bộ tính của gốc
])
def test_bo_tinh_khai_dung_cach_no_chia_n(ma, tham_so, can):
    assert CMB.phan_bo(ma, tham_so) == can


def test_thu_tu_quyet_bo_tinh_roi_ghep_cap_roi_mot_nhom():
    bt = {"n": 5653, "phan_bo": LECH}
    assert CMB.cach_chia(bt, {"so_chung": 2}) == LECH
    assert CMB.cach_chia({"n": 100}, None) == KHONG  # khối biến thể cũ chưa khai cách chia: chỉ nói tổng, không đoán
    assert CMB.cach_chia({"n": 100, "loi": ["hỏng"], "phan_bo": LECH}, {"so_chung": 2}) == GHEP
    assert CMB.cach_chia(None, {"so_chung_moi_ca": 2, "tu_doi_chung": NHAN}) == TU
    assert CMB.cach_chia(None, None, mot_nhom=True) == KHONG and CMB.cach_chia() == DEU


@pytest.mark.parametrize("ma", sorted(CMB.MA_MOT_NHOM))
def test_checkpoint_cu_cua_thiet_ke_mot_nhom_khong_bi_doan_thanh_hai_nhom(ma):
    assert CMB.chia_cua_checkpoint({"design_code": ma, "n_total": 400, "n_per_group": 200}) == KHONG
    assert CMB.chia_cua_checkpoint({"design_code": "cohort", "n_total": 400, "n_per_group": 200}) == DEU
    # checkpoint mới khai thẳng thì đọc đúng lời khai
    assert CMB.chia_cua_checkpoint({"design_code": ma, "chia_nhom": GHEP}) == GHEP


@pytest.mark.parametrize("chia,ma,n,cau", [
    (GHEP, "case_control", 786, "262 ca, mỗi ca 2 chứng"), (CA_CHUNG, "case_control", 960, "320 ca và 640 chứng"),
    (LECH, "cohort", 6282, "tính với 30% thuộc nhóm phơi nhiễm, khoảng 1885 người"),
    (BON, "rct", 676, "chia đều 169 mỗi nhóm, bốn nhóm"), (TRINH_TU, "rct", 74, "chia đều 37 mỗi trình tự"),
    (TU, "case_control", 298, "mỗi người một cửa sổ nguy cơ và 2 cửa sổ đối chứng, tổng 894 cửa sổ thời gian"),
    (KHONG, "cohort", 188, ""),
])
def test_cau_ke_cach_chia(chia, ma, n, cau):
    assert CMB.cau_chia(chia, n, ma) == cau


# ─────────────────────────────────────────────────────────────── cổng G3
def test_cong_g3_bat_n_khong_chia_het():
    cp = {"chia_nhom": GHEP, "confirmed_n": 800}
    ra = GQ3.n_khong_chia_het(cp, 744, 784)
    assert len(ra) == 2 and "n_adjusted=784 không chia hết cho 3 (số người của một bộ ghép)" in ra[0]
    assert "confirmed_n=800" in ra[1]
    assert GQ3.n_khong_chia_het({"chia_nhom": GHEP, "confirmed_n": 786}, 744, 786) == []
    # hai nhóm chênh một người vẫn phân bổ được: không xét N do người chốt
    assert GQ3.n_khong_chia_het({"chia_nhom": DEU, "confirmed_n": 219}, 174, 218) == []
    assert GQ3.n_khong_chia_het({"chia_nhom": DEU}, 235, 236) == ["n_total=235 không chia hết cho 2 (số nhóm)"]
    # số đã chốt trước ngày có luật thì không hạ cấp
    assert GQ3.n_khong_chia_het({"confirmed_n": 784}, 744, 784) == []


# ─────────────────────────────────────────────────────────────── hồ sơ cỡ mẫu A4 (chạy G3 thật)
def _chay_g3(tmp_path, monkeypatch, ma, g3, *them, g1=None):
    import contextlib
    import io

    import cong_song as CS

    st = f"THU-CHIA-{ma}"
    monkeypatch.setattr(G3, "BASE", tmp_path)
    d = tmp_path / "exports" / st
    dung_g0_g1_da_chot(d, st, thiet_ke=ma, mau_hieu_qua=[], chot_g1=True)
    meta = json.loads((d / "study_meta.json").read_text(encoding="utf-8"))
    meta["gate_params"].setdefault("G3", {}).update(g3)
    meta["gate_params"]["G1"].update(g1 or {})
    (d / "study_meta.json").write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8", newline="\n")
    CS.xoa_dem()
    monkeypatch.setattr(sys, "argv", ["run_g3_auto.py", "--study", st, *them])
    with contextlib.redirect_stdout(io.StringIO()):
        G3.main()
    return ((d / f"G3_A4_SAMPLE_SIZE_{st}.md").read_text(encoding="utf-8"),
            json.loads((d / "G3_checkpoint.json").read_text(encoding="utf-8")))


def test_nguon_cua_tung_tham_so_hien_o_ho_so_co_mau(tmp_path, monkeypatch):
    """Nguồn của p0, ICC đã khai ở study_meta mà bản cũ vẫn in «[CẦN XÁC NHẬN]» hay không in dòng nào."""
    van, cp = _chay_g3(tmp_path, monkeypatch, "rct",
                       {"p0_source": "Số liệu phòng khám 2025 (thử)", "icc_source": "Khảo sát cụm 2024 (thử)"},
                       "--effect-size", "1.46", "--effect-type", "RR", "--p0", "0.48", "--icc", "0.05",
                       "--cluster-size", "8", "--dropout", "0.2")
    assert "| Tỷ lệ kết cục ở nhóm chứng (p0) | 0,48 | Số liệu phòng khám 2025 (thử) |" in van
    assert "| Tương quan nội cụm (ICC) | 0,050 | Khảo sát cụm 2024 (thử) |" in van
    # 172 × 1,35 ⇒ 233, lẻ một người ⇒ 234 = 117 × 2; bù 20% ⇒ 294 = 147 × 2
    assert (cp["n_total"], cp["n_adjusted"], cp["chia_nhom"]) == (234, 294, DEU)
    assert "Làm tròn 233 lên 234 cho chia đều 2 nhóm" in cp["formula_used"] and "(chia đều 147 mỗi nhóm" in van


def test_do_lech_chuan_co_nguon_thi_in_nguon_khong_co_thi_xin(tmp_path, monkeypatch):
    lenh = ("--effect-size", "5", "--effect-type", "MD", "--sd", "12", "--dropout", "0.1")
    co, _ = _chay_g3(tmp_path / "a", monkeypatch, "rct", {"sd_source": "Thử nghiệm trước (thử)"}, *lenh)
    assert "| Độ lệch chuẩn (SD) kết cục | 12,00 | Thử nghiệm trước (thử) |" in co
    khong, _ = _chay_g3(tmp_path / "b", monkeypatch, "rct", {}, *lenh)
    assert re.search(r"\| Độ lệch chuẩn \(SD\) kết cục \| 12,00 \| \[CẦN XÁC NHẬN", khong)


def test_sai_so_bien_dung_d_cua_de_tai_va_tru_phan_khong_tra_loi(tmp_path, monkeypatch):
    """Bản cũ viết cứng «chặt hơn ±5%» dù đề tài đặt ±7%, và tính trên N danh nghĩa."""
    van, cp = _chay_g3(tmp_path, monkeypatch, "cross_sectional", {"confirmed_n": 260, "confirmed_n_method": "thử"},
                       "--effect-size", "0.5", "--effect-type", "PREVALENCE", "--precision", "0.07",
                       "--dropout", "0.15")
    assert "±7%" in van and "±5%" not in van
    n_pt = math.floor(260 * 0.85 + 1e-9)
    moe = 1.959964 * math.sqrt(0.25 / n_pt) * 100
    assert f"Với {n_pt} người phân tích được" in van and f"khoảng ±{moe:.1f}".replace(".", ",") in van
    assert cp["chia_nhom"] == KHONG and "mỗi nhóm" not in van.split("## PHẦN 4")[0].split("## PHẦN 1")[1]


@pytest.mark.parametrize("x,chu", [(0.29, "29%"), (0.352, "35,2%"), (0.05, "5%"), (0.125, "12,5%"), (0.57, "57%")])
def test_phan_tram_khong_cat_cut(x, chu):
    assert CMB.phan_tram(x) == chu


# ─────────────────────────────────────────────────────────────── câu công thức cho người đọc
@pytest.mark.parametrize("vao,co,khong", [
    ("Non-inferiority two-proportion (one-sided, Wald): p_test=0.85, p_control=0.85, margin=0.10, "
     "chiều kết cục=higher_better, zα(một phía)=1.96.", "biên không kém hơn 0,10", "p_test"),
    ("Two-proportion (rct, RR=1,46 → tỷ lệ kết cục can thiệp≈0,70 vs chứng=0,48)",
     "RR = 1,46; tỷ lệ kết cục khoảng 0,70 ở nhóm can thiệp và 0,48 ở nhóm chứng", "Two-proportion"),
    ("Cỡ mẫu ước lượng một tỷ lệ", "công thức ước lượng một tỷ lệ", "Cỡ mẫu"),
    ("Ca bắt chéo, mỗi ca tự đối chứng", "công thức cho thiết kế ca bắt chéo, mỗi ca tự đối chứng", "Ca bắt chéo"),
])
def test_cau_cong_thuc_khong_con_chu_cua_may(vao, co, khong):
    ra = CMB.cong_thuc_viet(vao)
    assert co in ra and khong not in ra and "_better" not in ra


# ─────────────────────────────────────────────────────────────── sơ đồ dự kiến ở hồ sơ dữ liệu G5
def _so_do(ma, n, truoc, chia, **k):
    return G5.build_strobe_flowchart("THU", ma, n, truoc, 0, chia=chia, **k)


@pytest.mark.parametrize("ma,chia,truoc,n,hai", [
    ("rct", DEU, 174, 218, (109, 109)), ("rct", TRINH_TU, 66, 74, (37, 37)), ("cohort", LECH, 5653, 6282, (1885, 4397)),
    ("case_control", GHEP, 744, 786, (262, 524)), ("case_control", CA_CHUNG, 960, 960, (320, 640)),
])
def test_hai_o_cua_so_do_cong_lai_dung_bang_so_tuyen_vao(ma, chia, truoc, n, hai):
    van = _so_do(ma, n, truoc, chia, bo_cuoc=0.05 if n > truoc else None)
    so = tuple(int(x) for x in re.findall(r"N ≈ (\d+)", van))
    assert so == hai and sum(so) == n
    assert ("đã gồm 5% dự phòng" if n > truoc else "không cộng dự phòng") in van and "20%" not in van


def test_ca_va_chung_khong_mang_nhan_co_hay_khong_phoi_nhiem():
    van = _so_do("case_control", 786, 744, GHEP)
    assert "CA BỆNH" in van and "NHÓM CHỨNG" in van and "CÓ PHƠI" not in van
    assert "CÓ PHƠI" in _so_do("cohort", 6282, 5653, LECH)


@pytest.mark.parametrize("ma,chia,n,cau_co_mau,co", [
    ("rct", BON, 676, None, ("CHIA ĐỀU 4 NHÓM", "mỗi nhóm N ≈ 169")),
    ("rct", KHONG, 35, None, ("KHÔNG CHIA RA NHÓM SO SÁNH", "N = 35")),
    ("rct", {"kieu": "buoc_thang"}, 1200, ("tuyển", "người"),
     ("BỐC THĂM BƯỚC CHUYỂN CỦA TỪNG CỤM", "N = 1200 người")),
    ("cohort", KHONG, 188, ("tuyển", "ca"), ("KHÔNG CHIA RA NHÓM SO SÁNH", "N = 188 ca")),
    ("case_control", TU, 298, ("tuyển", "người bệnh"),
     ("MỖI NGƯỜI LÀ ĐỐI CHỨNG CỦA CHÍNH MÌNH", "N = 298 người bệnh", "tổng 894 cửa sổ thời gian")),
])
def test_thiet_ke_khong_co_hai_nhom_thi_so_do_khong_ve_hai_o(ma, chia, n, cau_co_mau, co):
    van = _so_do(ma, n, n, chia, cau_co_mau=cau_co_mau)
    for x in co:
        assert x in van, (x, van)
    assert not re.search(r"N ≈ \d+.*N ≈ \d+", van) and "PHƠI NHIỄM" not in van.replace("TRA PHƠI NHIỄM", "")


@pytest.mark.parametrize("ma", ["diagnostic", "prediction", "sr_ma"])
def test_so_chi_biet_khi_co_du_lieu_thi_de_trong(ma):
    """Số xét nghiệm dương tính, cỡ tập đánh giá, số bản ghi sàng lọc từng bị điền bằng phép chia đôi N."""
    van = _so_do(ma, 800, 640, KHONG)
    khoi = van.split("▼", 4)[-1]
    assert "N ≈" not in van and "400" not in van and "320" not in van
    if ma == "sr_ma":
        assert "800 người, cộng dồn qua các nghiên cứu; không phải số bản ghi" in van and "N = 800" not in van
    else:
        assert "[CẦN]" in khoi


def test_so_do_g5_doc_dung_checkpoint_va_so_bien_the(tmp_path, monkeypatch):
    monkeypatch.setattr(G5, "BASE", tmp_path)
    d = tmp_path / "exports" / "THU"
    d.mkdir(parents=True)
    (d / "study_meta.json").write_text(json.dumps(
        {"gate_params": {"G1": {"design": "case_control", BTTK.KHOA_G1: {"ma": "case_crossover"}}}}), encoding="utf-8",
        newline="\n")
    ra = G5._chia_nhom_cho_so_do("THU", "case_control", {"chia_nhom": TU, "dropout": 0.05, "n_total": 283})
    assert ra["chia"] == TU and ra["bo_cuoc"] == 0.05 and ra["cau_co_mau"] == ("tuyển", "người bệnh")
    assert ra["theo_bien_the"] is False
    bt = {"bien_the_co_mau": {"n": 290, "don_vi": "khu_vuc"}}
    ra = G5._chia_nhom_cho_so_do("THU", "cross_sectional", bt)
    assert ra["cau_co_mau"][1] == "khu vực" and ra["theo_bien_the"] is True


# ─────────────────────────────────────────────────────────────── đề cương nộp hội đồng và gói G10
class _TrichDan:
    """Sổ trích dẫn tối giản: PMID nào cũng thành số thứ tự."""

    def thay(self, s):
        return re.sub(r"\([^()]*PMID \d+\)", "[1]", s)

    def nguon(self, s):
        m = re.match(r"PMID:?\s*\d+\s*(?:\(([^)]*)\))?\s*[—–-]?\s*(.*)", str(s or ""))
        return (f"{m[1]} [2]", m[2]) if m else ("", str(s or ""))


def _nguon_dc(g3, cp):
    return SimpleNamespace(thiet_ke="case_control", g3=g3, g3cp=cp, td=_TrichDan())


CP_GHEP = {"design_code": "case_control", "chia_nhom": GHEP, "n_total": 744, "n_per_group": 248, "n_adjusted": 786,
           "p0": 0.15, "effect_val": 1.84, "ghep_ca_the": {"so_chung_moi_ca": 2, "phi": 0.2}}


def _doan_ghep(cp, phi_source):
    return SDC._co_mau_ghep_ca_the(_nguon_dc({"phi_source": phi_source}, cp), cp, "0,05", "80%", lambda: "", lambda: "")


def test_de_cuong_cua_bai_ghep_cap_neu_dung_phuong_phap_va_phi():
    ra = _doan_ghep(CP_GHEP, "Giả định φ = 0,2 (tương quan vừa) — chưa có số liệu tại cơ sở")
    assert "công thức cho nghiên cứu bệnh–chứng ghép cặp cá thể [1]" in ra and "so sánh hai tỷ lệ" not in ra
    assert "2 chứng cho mỗi ca" in ra and ra.count("φ = 0,2") == 1
    assert "Giá trị φ là giả định: tương quan vừa; chưa có số liệu tại cơ sở." in ra
    assert "Cỡ mẫu tính được là 744 người (248 ca, mỗi ca 2 chứng)." in ra and "mỗi nhóm" not in ra
    co_nguon = _doan_ghep(CP_GHEP, "PMID 12345678 (Nghiên cứu trước 2020) — đo ở người cao tuổi")
    assert "φ = 0,2 theo Nghiên cứu trước 2020 [2]" in co_nguon and "Cơ sở của φ: đo ở người cao tuổi." in co_nguon
    assert "giả định: đo" not in co_nguon


def test_de_cuong_cua_bai_ca_bat_cheo_dem_nguoi_khong_dem_cua_so():
    cp = {**CP_GHEP, "chia_nhom": TU, "n_total": 283, "n_per_group": 283,
          "ghep_ca_the": {"so_chung_moi_ca": 2, "phi": 0.3, "tu_doi_chung": NHAN}}
    ra = _doan_ghep(cp, "")
    assert "nghiên cứu ca bắt chéo, coi mỗi người bệnh là một bộ ghép" in ra
    assert "2 cửa sổ đối chứng cho mỗi cửa sổ nguy cơ" in ra and "tỷ lệ phơi nhiễm ở các cửa sổ đối chứng là 15%" in ra
    assert "283 người (mỗi người một cửa sổ nguy cơ và 2 cửa sổ đối chứng, tổng 849 cửa sổ thời gian)" in ra


@pytest.mark.parametrize("ma,chia,tong,cau", [
    ("rct", DEU, 174, "87 người mỗi nhóm (tổng 174 người)."),
    ("cohort", LECH, 5653, "tính với 30% thuộc nhóm phơi nhiễm"),
    ("cohort", KHONG, 188, "Cỡ mẫu tính được là 188 người."), ("rct", BON, 608, "152 mỗi nhóm, bốn nhóm"),
])
def test_cau_co_mau_tinh_duoc_cua_de_cuong(ma, chia, tong, cau):
    n = SimpleNamespace(thiet_ke=ma)
    ra = SDC._co_mau_tinh_duoc(n, {"chia_nhom": chia, "n_total": tong})
    assert cau in ra and ("mỗi nhóm" in ra) == (chia["kieu"] == "deu")


@pytest.mark.parametrize("chia,ma,co,khong", [
    (DEU, "rct", "**174** (mỗi nhóm: 87)", "ca,"),
    (GHEP, "case_control", "**744** (248 ca, mỗi ca 2 chứng)", "mỗi nhóm"),
    (LECH, "cohort", "**5653** (tính với 30% thuộc nhóm phơi nhiễm", "mỗi nhóm"), (KHONG, "cohort", "**188**.", "("),
])
def test_goi_g10_ke_cach_chia_dung_nhu_bo_tinh(chia, ma, co, khong):
    tong = int(re.search(r"\d+", co)[0])
    cps = {"G0": {"design_code": ma}, "G1": {"design_code": ma},
           "G3": {"design_code": ma, "chia_nhom": chia, "n_total": tong, "n_per_group": CMB.n_moi_nhom(chia, tong),
                  "n_adjusted": tong, "alpha": 0.05, "power": 0.8, "dropout": 0.352, "formula_used": "thử"}}
    dong = next(x for x in G10.sec_comau(cps, {}).splitlines() if "tối thiểu tính được" in x)
    assert co in dong and khong not in dong.replace(co, "")
    assert "35,2%" in G10.sec_comau(cps, {})


# ─────────────────────────────────────────────────────────────── bản thảo G7
def test_g7_nhan_n_sau_bu_da_lam_tron_theo_bo_ghep(tmp_path):
    """Ghép 1:5: 156 người bù 5% là 164,2, làm tròn tới 168 = 28 bộ × 6. Tính ngược ra 7,1% thì không phải 5%, nhưng đó
    là do làm tròn, không phải tỷ lệ khai sai."""
    cp = {"design_code": "case_control", "chia_nhom": {"kieu": "bo_ghep", "so_chung": 5}}
    (tmp_path / "G3_checkpoint.json").write_text(json.dumps(cp), encoding="utf-8", newline="\n")
    assert G7.boi_so_bu_g3(tmp_path) == 6 and G7.boi_so_bu_g3(tmp_path / "khong-co") == 2
    assert "5%" in G7.chu_bu_that_lac_g7(156, 168, 0.05, 6)
    assert "5%" not in G7.chu_bu_that_lac_g7(156, 190, 0.05, 6)


def test_bo_tinh_khong_theo_luc_noi_dung_dieu_do_o_nguon(tmp_path):
    """G3 bỏ dòng lực theo sổ `BO_TINH_KHONG_THEO_LUC`; G7 bỏ theo câu công thức. Hai nơi phải cùng một kết luận."""
    for ma in CMB.BO_TINH_KHONG_THEO_LUC:
        assert ma in CMB.SO_NHOM and not CMB.theo_luc(ma)
    for ma in ("mendelian_randomization", "ecological", "single_arm", "n_of_1", "propensity_weighting"):
        assert CMB.theo_luc(ma)


def test_so_bien_the_ca_bat_cheo_khai_don_vi_that():
    meta = {"gate_params": {"G1": {"design": "case_control", BTTK.KHOA_G1: {"ma": "case_crossover"}}}}
    assert BTTK.tu_doi_chung(meta) == NHAN and BTTK.cau_co_mau(meta)[1] == "người bệnh"
    thuong = {"gate_params": {"G1": {"design": "case_control"}}}
    assert BTTK.tu_doi_chung(thuong) is None and BTTK.cau_co_mau(thuong) == ("tuyển", "người tham gia", None)
