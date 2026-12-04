"""G3 đọc bộ tính của biến thể thiết kế G1 (04/12/2026).

Vì sao có tệp này: kịch bản trọn vòng `rct_buoc_thang` (24 phòng khám × 4 bước) cho thấy G3 KHÔNG đọc
`gate_params.G1.bien_the_thiet_ke` — stepped-wedge bị tính như RCT cụm song song (hệ số thiết kế 3,45 ⇒ N tối thiểu
1.484) thay vì 960 người phân tích được của Hussey & Hughes 2007 (PMID 16829207); cổng G3 cũng không có phép nào bắt
được; đề cương nộp hội đồng in «công thức so sánh hai tỷ lệ … 594 người mỗi nhóm». Mỗi ca dưới đây khoá một mắt xích:
bộ tính → G3 → cổng G3 → đề cương; số in theo văn bản tiếng Việt (dấu phẩy thập phân).
"""

from __future__ import annotations

import copy
import sys
from pathlib import Path
from types import SimpleNamespace

TOOLS = Path(__file__).resolve().parents[1] / "tools"
sys.path.insert(0, str(TOOLS))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import bien_the_thiet_ke as BTTK  # noqa: E402
import co_mau_bien_the as CMB  # noqa: E402
import g3_quality_gate as G3Q  # noqa: E402
import run_g3_auto as G3  # noqa: E402
import sinh_de_cuong_nop_hoi_dong as SDC  # noqa: E402

TS_SW = {"so_buoc": 4, "n_moi_cum_ky": 8, "icc": 0.05, "sd": 0.497, "hieu_ung": 0.15, "so_cum": 24, "alpha": 0.05,
         "luc": 0.80}


def _meta(ma: str = "stepped_wedge", tham_so=None) -> dict:
    return {"gate_params": {"G1": {BTTK.KHOA_G1: {"ma": ma, "co_mau": {"tham_so": dict(tham_so or TS_SW)}}}}}


# ─────────────────────────────────────────────────────────────────────────────────────────────── bộ tính
def test_n_toi_thieu_buoc_thang_bo_so_cum_khai_va_tim_so_cum_nho_nhat():
    kq = CMB.n_toi_thieu("stepped_wedge", TS_SW)
    assert (kq["n"], kq["so_cum"], kq["so_nhom"], kq["loi"], kq["chua_do"]) == (960, 24, 2, [], False)
    assert "16829207" in kq["nguon"]
    assert "82,5%" in kq["mo_ta"] and "82.5" not in kq["mo_ta"]
    # so_cum khai = 4 (quá ít) KHÔNG được dùng — bộ tính tự tìm số cụm nhỏ nhất đạt lực
    assert CMB.n_toi_thieu("stepped_wedge", {**TS_SW, "so_cum": 4})["n"] == 960


def test_n_toi_thieu_do_nhay_theo_luc_va_he_so_hieu_ung():
    assert CMB.n_toi_thieu("stepped_wedge", TS_SW, luc=0.9)["n"] == 1280
    assert CMB.n_toi_thieu("stepped_wedge", TS_SW, luc=0.7)["n"] == 800
    assert CMB.n_toi_thieu("stepped_wedge", TS_SW, he_so=0.8)["n"] == 1440
    assert CMB.n_toi_thieu("stepped_wedge", TS_SW, he_so=1.2)["n"] == 640


def test_n_toi_thieu_mot_nhanh_va_mendelian_va_bien_the_khong_bo_tinh():
    simon = CMB.n_toi_thieu("single_arm", {"p0": 0.1, "p1": 0.3, "alpha": 0.05, "beta": 0.2}, luc=0.8)
    assert (simon["n"], simon["so_nhom"]) == (29, 1)
    mr = CMB.n_toi_thieu("mendelian_randomization", {"r2_xz": 0.02, "beta_yx": 0.1, "n": 10})
    assert mr["n"] > 10 and mr["so_cum"] is None  # n khai bị bỏ, bộ tính tự tính
    assert "." in mr["mo_ta"]  # ≥ 5 chữ số ⇒ nhóm nghìn kiểu K11
    assert CMB.n_toi_thieu("mendelian_randomization", {"ket_cuc": "nhi_phan"})["chua_do"] is True
    assert CMB.n_toi_thieu("interrupted_time_series", {})["chua_do"] is True


def test_dinh_dang_so_tieng_viet():
    assert CMB._vn(82.54, 1) == "82,5"
    assert CMB._pt(0.825) == "82,5%"
    assert (CMB._nghin(9999), CMB._nghin(38852)) == ("9999", "38.852")
    assert CMB._vs(0.025) == "0,025"


# ─────────────────────────────────────────────────────────────────────────────────────── cầu bộ tính → G3
def test_co_mau_cho_g3_chi_ap_khi_bien_the_co_bo_tinh_va_tham_so():
    assert BTTK.co_mau_cho_g3({}) is None
    assert BTTK.co_mau_cho_g3(_meta("interrupted_time_series")) is None
    khong_ts = {"gate_params": {"G1": {BTTK.KHOA_G1: {"ma": "stepped_wedge", "co_mau": {}}}}}
    assert BTTK.co_mau_cho_g3(khong_ts) is None
    assert BTTK.co_mau_cho_g3(_meta())["n"] == 960


def test_kiem_bo_tinh_nhan_so_co_dau_cham_ngan_nghin():
    """«38.852 người» (nhóm nghìn K11) khai ở G1 phải khớp bộ tính ra 38852 — trước 04/12 so nguyên chuỗi nên mô tả
    tiếng Việt chuẩn của chính bộ tính lại bị báo «không khớp»."""
    ts = {"r2_xz": 0.02, "beta_yx": 0.1, "n": 38852}
    cm = {"phuong_phap": "Brion", "nguon": "PMID 24159078", "tham_so": ts, "ket_qua": "38.852 người; lực 80,0%"}
    assert BTTK._kiem_bo_tinh("mendelian_randomization", cm) == []
    assert BTTK._kiem_bo_tinh("mendelian_randomization", {**cm, "ket_qua": "38.000 người"})  # số khác vẫn bị bắt
    # không nhầm dấu thập phân/chuỗi 4 chữ số sau dấu chấm thành nhóm nghìn
    assert BTTK._kiem_bo_tinh("mendelian_randomization", {**cm, "ket_qua": "3.8852 người"})
    sw = {"tham_so": dict(TS_SW, so_cum=32, luc=0.9), "ket_qua": "32 cụm × 4 bước (5 giai đoạn), 1.280 người"}
    assert BTTK._kiem_bo_tinh("stepped_wedge", sw) == []
    assert BTTK._kiem_bo_tinh("stepped_wedge", {**sw, "ket_qua": "24 cụm × 4 bước, 1.280 người"})


def test_ap_co_mau_bien_the_thay_n_cua_ma_chuoi():
    kq = G3.ap_co_mau_bien_the(_meta(), "rct", 0.05, 0.80, 0.20, 1484)
    assert (kq["n_total"], kq["n_per_group"], kq["n_adjusted"], kq["n_clusters"]) == (960, 480, 1200, 24)
    assert "16829207" in kq["formula"] and "1484" in kq["formula"] and "KHÔNG dùng" in kq["formula"]
    assert kq["ket_qua"]["n_adjusted_chuoi"] == 1484
    assert G3.ap_co_mau_bien_the({}, "rct", 0.05, 0.80, 0.20, 1484) is None


def test_bang_do_nhay_bien_the_o_giua_bang_n_chinh():
    rows, mults = G3.bang_do_nhay_bien_the(_meta(), 0.80, 0.05)
    assert mults == [0.80, 1.00, 1.20]
    bang = dict(rows)
    assert bang[0.8] == [1440, 960, 640] and bang[0.9][1] == 1280 and bang[0.7][1] == 800


# ────────────────────────────────────────────────────────────────────────────────────────── cổng G3
def _cp(**kw) -> dict:
    cp = {"n_total": 960, "n_adjusted": 1200, "bien_the_co_mau": {"ma": "stepped_wedge", "n": 960, "loi": []}}
    cp.update(kw)
    return cp


def _kiem(meta, cp, n_total=960, n_adjusted=1200, dropout=0.20, alpha=0.05, power=0.80):
    return G3Q.kiem_bien_the_co_mau(meta, cp, n_total, n_adjusted, dropout, alpha, power)


def test_cong_dat_khi_n_khop_tinh_lai_song():
    van_de, bang_chung, ap = _kiem(_meta(), _cp())
    assert van_de is None and ap is True and "khớp tính lại sống" in bang_chung


def test_cong_khong_bien_the_khong_bao_gi():
    assert _kiem({}, {}) == (None, "", False)


def test_cong_checkpoint_con_bien_the_ma_meta_da_bo():
    van_de, _, ap = _kiem({}, _cp())
    assert "không còn khai biến thể" in van_de and ap is False


def test_cong_bo_tinh_bao_loi():
    van_de, _, ap = _kiem(_meta(tham_so={**TS_SW, "icc": 1.5}), _cp())
    assert "báo lỗi" in van_de and ap is False


def test_cong_alpha_luc_lech_giua_g1_va_g3():
    van_de, _, _ = _kiem(_meta(tham_so={**TS_SW, "alpha": 0.025}), _cp())
    assert "alpha khai ở G1" in van_de
    van_de, _, _ = _kiem(_meta(), _cp(), power=0.90, n_total=1280, n_adjusted=1600)
    assert "lực khai ở G1" in van_de


def test_cong_checkpoint_con_n_ma_chuoi():
    cp = _cp()
    del cp["bien_the_co_mau"]
    van_de, _, ap = _kiem(_meta(), cp, n_total=1187, n_adjusted=1484)
    assert "còn N của công thức mã chuỗi" in van_de and ap is False


def test_cong_n_lech_bo_tinh():
    van_de, _, ap = _kiem(_meta(), _cp(), n_total=900, n_adjusted=1125)
    assert "≠ bộ tính biến thể" in van_de and ap is False
    van_de, _, _ = _kiem(_meta(), _cp(), n_adjusted=1199)  # chỉ lệch phần bù bỏ cuộc
    assert van_de and "1199" in van_de


def test_cong_g3_auto_04_ha_review_va_g3_auto_12_khong_doi_he_so_thiet_ke(tmp_path):
    """Nối dây ở evaluate_g3_quality: vấn đề biến thể hạ G3-AUTO-04 về REVIEW; N theo bộ tính thì G3-AUTO-12 KHÔNG
    đòi hệ số thiết kế của RCT cụm song song, nhưng VẪN đòi hiệu chỉnh mẫu nhỏ khi < 40 cụm."""
    import test_g3_quality_gate as TG  # noqa: PLC0415

    meta = TG._full_meta(icc=0.05, cluster_size=40, icc_source="PMID: 30560792 — ICC 0,05", n_clusters=24,
                         equal_cluster_sizes=True, effect_size=1.3125, effect_type="RR")
    meta["gate_params"]["G1"][BTTK.KHOA_G1] = copy.deepcopy(BTTK.khoi(_meta()))
    cp = TG._checkpoint(icc=0.05, cluster_size=40, n_clusters=24, n_total=960, n_per_group=480, n_adjusted=1200,
                        design_effect=None, n_total_truoc_de=None, effect_type="RR", effect_val=1.3125,
                        bien_the_co_mau={"ma": "stepped_wedge", "n": 960, "loi": []})
    art = TG._artifact(n_total=960, n_adjusted=1200, base_cell=1200)
    bao_cao = TG._evaluate(tmp_path, checkpoint=cp, meta=meta, artifact=art)
    r04, r12 = TG._row(bao_cao, "G3-AUTO-04"), TG._row(bao_cao, "G3-AUTO-12")
    assert "khớp tính lại sống" in r04["evidence"]
    assert "hệ số thiết kế" not in r12["evidence"].replace("hiệu chỉnh mẫu nhỏ", "")
    assert "hiệu chỉnh mẫu nhỏ" in r12["evidence"]  # 24 < 40 và chưa khai small_sample_correction
    meta["gate_params"]["G3"]["small_sample_correction"] = "sandwich CR1 + t(G − 1)"
    r12 = TG._row(TG._evaluate(tmp_path, checkpoint=cp, meta=meta, artifact=art), "G3-AUTO-12")
    assert "hiệu chỉnh mẫu nhỏ" not in r12["evidence"]

    cp_cu = {k: v for k, v in cp.items() if k != "bien_the_co_mau"}
    r04 = TG._row(TG._evaluate(tmp_path, checkpoint=cp_cu, meta=meta, artifact=art), "G3-AUTO-04")
    assert r04["status"] != "PASS" and "còn N của công thức mã chuỗi" in r04["evidence"]


# ─────────────────────────────────────────────────────────────────────────────────────── đề cương nộp
def test_de_cuong_noi_dung_phuong_phap_cua_bien_the():
    bt = G3.ap_co_mau_bien_the(_meta(), "rct", 0.05, 0.80, 0.20, 1484)["ket_qua"]
    md = {"16829207": {"status": "resolved"}}
    n = SimpleNamespace(
        g3cp={"effect_type": "RR", "p0": 0.48, "effect_val": 1.3125, "n_total": 960, "n_per_group": 480,
              "n_adjusted": 1200, "dropout": 0.2, "confirmed_n": 1200, "design_effect": None,
              "bien_the_co_mau": bt},
        g3={"effect_source": "", "p0_source": ""}, g1={}, thiet_ke="rct", td=SDC.TrichDan(md, ["16829207"]),
        s=lambda *a: "")
    van = " ".join(SDC.doan_co_mau(n))
    assert "dành riêng cho thử nghiệm ngẫu nhiên theo cụm bậc thang" in van
    assert "[1]" in van and "PMID" not in van  # PMID đổi thành số trích dẫn
    assert "so sánh hai tỷ lệ" not in van and "mỗi nhóm" not in van
    assert "960 người" in van and "1.200 người" in van and "82,5%" in van


# ──────────────────────────────────────────────────────────────────────────── chạy thật run_g3_auto
def test_run_g3_auto_that_tinh_n_theo_bo_tinh_bien_the():
    """Pipeline thật: G0–G1 đã chốt + khối biến thể stepped-wedge ⇒ checkpoint/A4 theo Hussey & Hughes, không còn hệ
    số thiết kế của RCT cụm song song; cổng G3 xác nhận N khớp tính lại sống (G3-AUTO-04)."""
    import json  # noqa: PLC0415
    import subprocess  # noqa: PLC0415

    import test_g3_quality_gate as TG  # noqa: PLC0415

    study = "TEST-G3-BIEN-THE-BUOC-THANG-20261204"
    study_dir = TG.REPO_ROOT / "exports" / study
    TG._rmtree_retry(study_dir)
    try:
        TG._seed_g0_g1(study_dir, "rct")
        p_meta = study_dir / "study_meta.json"
        meta = json.loads(p_meta.read_text(encoding="utf-8"))
        meta.setdefault("gate_params", {}).setdefault("G1", {})[BTTK.KHOA_G1] = copy.deepcopy(BTTK.khoi(_meta()))
        p_meta.write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
        kq = subprocess.run(
            [TG.PYTHON, str(TOOLS / "run_g3_auto.py"), "--study", study, "--effect-size", "1.3125",
             "--effect-type", "RR", "--p0", "0.48", "--icc", "0.05", "--cluster-size", "50"],
            cwd=TG.REPO_ROOT, capture_output=True, text=True, timeout=120)
        # mã 3 = hợp đồng G3 chặn (khối biến thể thử chưa đủ mục G1) — con số vẫn tính và ghi; ở đây chỉ kiểm N
        assert kq.returncode in (0, 3) and "G3 TÍNH XONG" in kq.stdout, kq.stdout + kq.stderr
        cp = json.loads((study_dir / "G3_checkpoint.json").read_text(encoding="utf-8"))
        assert (cp["n_total"], cp["n_per_group"], cp["n_adjusted"], cp["n_clusters"]) == (960, 480, 1200, 24)
        assert cp.get("design_effect") is None and cp["bien_the_co_mau"]["ma"] == "stepped_wedge"
        assert "16829207" in cp["formula_used"]
        a4 = (study_dir / f"G3_A4_SAMPLE_SIZE_{study}.md").read_text(encoding="utf-8")
        assert "stepped_wedge" in a4 and "82,5%" in a4
        bao_cao = json.loads((study_dir / "G3_QUALITY_REPORT.json").read_text(encoding="utf-8"))
        r04 = next(r for r in bao_cao["automatic_criteria"] if r["id"] == "G3-AUTO-04")
        assert "khớp tính lại sống" in r04["evidence"], r04
    finally:
        TG._rmtree_retry(study_dir)


# ────────────────────────────────────────────────────────────────────────── dữ liệu mô phỏng bậc thang
def test_sinh_buoc_thang_dung_lich_bac_thang():
    """Mọi cụm là chứng ở giai đoạn 0, can thiệp ở giai đoạn cuối; một khi chuyển thì không quay lại; mỗi bước nhận
    đúng so_cum / so_buoc cụm — dữ liệu sai lịch sẽ làm phân tích G6 của kịch bản đo một thiết kế khác."""
    import random  # noqa: PLC0415

    import gia_lap_tron_vong as GL  # noqa: PLC0415

    bt = {"cot_cum": "cum", "cot_giai_doan": "gd", "so_cum": 8, "so_buoc": 4, "sd_cum": 0.3, "xu_huong": 0.04}
    rows = [{"kc": 0, "nhom": 0} for _ in range(8 * 5 * 6)]
    GL._sinh_buoc_thang(rows, bt, "kc", "nhom", 0.48, 1.3125, random.Random(7))
    lich: dict = {}
    for r in rows:
        lich.setdefault(r["cum"], {})[r["gd"]] = r["nhom"]
    assert sorted(lich) == list(range(1, 9))
    buoc = []
    for k, theo_gd in lich.items():
        x = [theo_gd[j] for j in range(5)]
        assert x[0] == 0 and x[-1] == 1 and x == sorted(x), (k, x)
        buoc.append(x.index(1))
    assert sorted(buoc) == [1, 1, 2, 2, 3, 3, 4, 4]
    assert {r["kc"] for r in rows} == {0, 1}
