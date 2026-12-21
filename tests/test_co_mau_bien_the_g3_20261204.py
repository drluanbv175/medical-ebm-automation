"""G3 đọc bộ tính của biến thể thiết kế G1 (04/12/2026).

Vì sao có tệp này: kịch bản trọn vòng `rct_buoc_thang` (24 phòng khám × 4 bước) cho thấy G3 KHÔNG đọc
`gate_params.G1.bien_the_thiet_ke` — stepped-wedge bị tính như RCT cụm song song (hệ số thiết kế 3,45 ⇒ N tối thiểu
1.484) thay vì 960 người phân tích được của Hussey & Hughes 2007 (PMID 16829207); cổng G3 cũng không có phép nào bắt
được; đề cương nộp hội đồng in «công thức so sánh hai tỷ lệ … 594 người mỗi nhóm». Mỗi ca dưới đây khoá một mắt xích:
bộ tính → G3 → cổng G3 → đề cương; số in theo văn bản tiếng Việt (dấu phẩy thập phân).
"""

from __future__ import annotations

import copy
import re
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

from tests.de_tai_tam import ten_tam  # noqa: E402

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
    # 11/12/2026 (YC-06): n_of_1 có bộ tính ⇒ ví dụ «biến thể không bộ tính» là tổng quan phạm vi (không có cỡ mẫu)
    assert CMB.n_toi_thieu("scoping_review", {})["chua_do"] is True  # ITS có bộ tính từ 04/12/2026


def test_dinh_dang_so_tieng_viet():
    assert CMB._vn(82.54, 1) == "82,5"
    assert CMB._pt(0.825) == "82,5%"
    assert (CMB._nghin(9999), CMB._nghin(38852)) == ("9999", "38.852")
    assert CMB._vs(0.025) == "0,025"


# ─────────────────────────────────────────────────────────────────────────────────────── cầu bộ tính → G3
def test_co_mau_cho_g3_chi_ap_khi_bien_the_co_bo_tinh_va_tham_so():
    assert BTTK.co_mau_cho_g3({}) is None
    assert BTTK.co_mau_cho_g3(_meta("scoping_review")) is None  # biến thể không bộ tính (n_of_1 có từ 11/12/2026)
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
        s=lambda *a: "", meta=_meta())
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

    study = ten_tam("TEST-G3-BIEN-THE-BUOC-THANG-20261204")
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



# ──────────────────────────────────────────────── đề cương nộp nhận biết biến thể (04/12/2026, CONSORT-SW)
def _n_de_cuong(meta=None, thiet_ke="rct", g3=None, g3cp=None, td=None):
    """Nguồn tối thiểu cho các hàm chương phương pháp (không đọc exports)."""
    return SimpleNamespace(meta=meta if meta is not None else {}, thiet_ke=thiet_ke, g1={}, g3=dict(g3 or {}),
                           g3cp=dict(g3cp or {}), td=td or SDC.TrichDan({}, []), s=lambda *a: "")


def _meta_sw_day_du() -> dict:
    meta = _meta()
    meta["gate_params"]["G1"][BTTK.KHOA_G1].update({
        "ly_do": "Mọi phòng khám đều nhận chương trình nhưng nhân lực chỉ đủ triển khai dần",
        "so_cum": "24 phòng khám, không chọn mẫu cụm",
        "lich_chuyen": "4 trình tự, 6 phòng khám mỗi trình tự, mỗi giai đoạn 6 tháng",
        "tuong_quan": "ICC 0,05 (Adams 2004, PMID 15485730)",
        "mo_hinh": "Poisson hiệu chỉnh giai đoạn"})
    return meta


def test_so_do_bac_thang_hinh_bac_thang_va_chia_cum():
    bang = SDC.so_do_bac_thang(24, 4)
    hang = [x for x in bang if x[:3] in ("| 1", "| 2", "| 3", "| 4")]
    assert len(hang) == 4
    for i, h in enumerate(hang):  # trình tự i+1: i+1 giai đoạn chứng rồi can thiệp tới hết
        o = [x.strip() for x in h.strip("|").split("|")][1:]
        assert o == ["Chứng"] * (i + 1) + ["Can thiệp"] * (4 - i), (i, o)
    assert any("Sơ đồ thiết kế bậc thang: 4 trình tự × 5 giai đoạn, 24 cụm" in x for x in bang)
    chia = [x.split("(")[1].split(" ")[0] for x in SDC.so_do_bac_thang(10, 4) if x[:3] in ("| 1", "| 2", "| 3",
                                                                                          "| 4")]
    assert chia == ["3", "3", "2", "2"]  # phần dư dồn cho các trình tự đầu, tổng đúng số cụm
    assert SDC.so_do_bac_thang(None, 4) == [] and SDC.so_do_bac_thang(3, 4) == [] and SDC.so_do_bac_thang(8, 0) == []


def test_ten_thiet_ke_theo_bien_the_va_thu_nghiem_cum():
    assert SDC.ten_thiet_ke(_n_de_cuong(_meta())) == BTTK.BIEN_THE["stepped_wedge"]["ten"]
    # biến thể không chạy trên mã chuỗi của đề tài ⇒ không nhận
    assert "bậc thang" not in SDC.ten_thiet_ke(_n_de_cuong(_meta(), thiet_ke="cohort"))
    cum = _n_de_cuong(g3={"icc": 0.05, "cluster_size": 20})
    assert SDC.ten_thiet_ke(cum) == "thử nghiệm lâm sàng ngẫu nhiên có đối chứng theo cụm, song song hai nhánh"
    assert SDC.ten_thiet_ke(_n_de_cuong()) == SDC._TEN_THIET_KE["rct"]


def test_cau_phan_bo_dung_don_vi_ngau_nhien():
    assert "không được phân bổ ngẫu nhiên từng người" in SDC.cau_phan_bo(_n_de_cuong(_meta()))
    assert "Đơn vị ngẫu nhiên hoá là cụm" in SDC.cau_phan_bo(_n_de_cuong(g3={"icc": 0.05, "cluster_size": 20}))
    assert "phân bổ ngẫu nhiên vào hai nhóm" in SDC.cau_phan_bo(_n_de_cuong())


def test_khoi_bien_the_in_ly_do_muc_chuan_so_do_va_bo_icc_khi_g3_da_in():
    td = SDC.TrichDan({"30413417": {"status": "resolved"}, "15485730": {"status": "resolved"}},
                      ["30413417", "15485730"])
    van = "\n".join(SDC.khoi_bien_the_thiet_ke(_n_de_cuong(_meta_sw_day_du(), td=td)))
    assert "- Lý do chọn thử nghiệm ngẫu nhiên theo cụm bậc thang" in van
    assert "- Số cụm và cách chọn cụm: 24 phòng khám" in van
    # chuẩn riêng mang số trích dẫn của PMID đã kiểm (số thứ tự theo lần dẫn đầu: ICC [1] in trước, chuẩn [2])
    assert "CONSORT-SW 2018 [2]" in van and "[1]" in van
    assert "Sơ đồ thiết kế bậc thang" in van
    assert "- Mô hình phân tích: Poisson" in van  # nhãn sổ cắt phần lời dặn sau «:»
    assert "kèm nguồn" not in van and "PMID" not in van
    assert "Hệ số tương quan nội cụm (ICC) và tự tương quan cụm theo thời gian dùng khi tính cỡ mẫu: ICC" in van
    # G3 đã tính bằng bộ tính biến thể ⇒ ICC in ở đoạn cỡ mẫu, không chép ở 4.1
    da = _n_de_cuong(_meta_sw_day_du(), g3cp={"bien_the_co_mau": {"n": 960}}, td=td)
    assert "tương quan nội cụm" not in "\n".join(SDC.khoi_bien_the_thiet_ke(da))
    assert SDC.khoi_bien_the_thiet_ke(_n_de_cuong()) == []


def test_muc_phan_tich_bien_the_in_mot_lan_o_phan_phan_tich():
    """Khối biến thể in ở 4.1 thì bản chép §18 của SAP ở phần phân tích chỉ giữ phần phân tích (mô hình, đánh giá sai
    lệch) — trước đây mỗi mục thiết kế xuất hiện hai lần trong cùng đề cương."""
    meta = _meta_sw_day_du()
    sap = "\n".join(BTTK.muc_sap(meta))
    n = _n_de_cuong(meta)
    n.sap_text = sap
    van41 = "\n".join(SDC.khoi_bien_the_thiet_ke(n))
    assert "- Số cụm và cách chọn cụm: 24 phòng khám" in van41
    assert "Mô hình phân tích" not in van41  # thuộc phần phân tích khi SAP có §18
    muc18 = SDC.muc_sap(sap)[18]
    con = SDC.loc_muc_18_da_in(n, muc18)
    nhan = [nh for nh, _ in con]
    assert any(x.startswith("Mô hình phân tích") for x in nhan), nhan
    assert not any(x.startswith(("Biến thể", "Vì sao biến thể", "Số cụm", "Lịch chuyển", "Chuẩn báo cáo"))
                   for x in nhan), nhan
    assert any(x.startswith("Cỡ mẫu theo thiết kế biến thể") for x in nhan)  # G3 chưa dùng bộ tính ⇒ giữ
    n.g3cp = {"bien_the_co_mau": {"n": 960}}
    assert not any(nh.startswith(("Cỡ mẫu theo thiết kế", "Bộ tính của hệ"))
                   for nh, _ in SDC.loc_muc_18_da_in(n, muc18))
    pt = "\n".join(SDC.phan_tich(n))
    assert "Mô hình phân tích" in pt and "Số cụm và cách chọn cụm" not in pt
    # dòng con «•» theo số phận dòng cha
    assert SDC.loc_muc_18_da_in(n, [("Biến thể", "x"), ("•", "con bỏ"), ("Mô hình phân tích", "y"),
                                    ("•", "con giữ")]) == [("Mô hình phân tích", "y"), ("•", "con giữ")]
    # không khai biến thể ⇒ giữ nguyên; không có §18 ⇒ 4.1 in cả mô hình
    assert SDC.loc_muc_18_da_in(_n_de_cuong(), muc18) == list(muc18)
    assert "- Mô hình phân tích: Poisson" in "\n".join(SDC.khoi_bien_the_thiet_ke(_n_de_cuong(meta)))


def test_muc_45_bac_thang_goi_dieu_kien_va_spirit_nhan_ten_do():
    """Bậc thang không có NHÓM: 4.5 ghi «điều kiện can thiệp/chứng», kể cả nhãn lý do chọn; SPIRIT 2025 9b/15a nhận
    tên đó là tên đúng của nhóm so sánh (CONSORT-SW 5) — vẫn đòi đủ hai điều kiện, không nhận một mình «điều kiện»."""
    import tieu_chi_chuan_de_cuong as TC  # noqa: PLC0415

    o = {"comparator_rationale": "Là thực hành hiện tại của phòng khám", "concomitant_care": "Như nhau"}
    n = _n_de_cuong(_meta_sw_day_du())
    n.g1 = {"intervention_or_exposure": "Tin nhắn mỗi ngày", "comparator": "Chăm sóc thường quy"}
    n.s = lambda *k: o.get(k[-1], "")
    ten, dong = SDC.khoi_can_thiep_rct(n)
    van = "\n".join(dong)
    assert ten == "Can thiệp và điều kiện chứng"
    assert "- Điều kiện can thiệp: Tin nhắn" in van and "- Điều kiện chứng: Chăm sóc" in van
    assert "- Lý do chọn điều kiện chứng: Là thực hành" in van and "nhóm" not in van.lower()
    n.meta = {}
    ten, dong = SDC.khoi_can_thiep_rct(n)
    assert ten == "Can thiệp và nhóm chứng" and "- Lý do chọn nhóm chứng:" in "\n".join(dong)
    yt = {y.ten: y.mau for y in TC._SPIRIT["15a"][3]}
    assert re.search(yt["nhóm can thiệp"], "- Điều kiện can thiệp: tin nhắn", re.I)
    assert re.search(yt["nhóm chứng"], "- Điều kiện chứng: chăm sóc", re.I)
    assert not re.search(yt["nhóm can thiệp"], "- Điều kiện chứng: chăm sóc", re.I)
    assert re.search(TC._SPIRIT["9b"][3][0].mau, "- Lý do chọn điều kiện chứng: như trên", re.I)


def test_nguon_bac_thang_khong_phai_thang_do():
    """«Lịch chuyển bậc thang» là nguồn hồ sơ, không phải thang đo — G10 tự điền công cụ đo là phiếu trích hồ sơ."""
    import quyet_dinh_da_chot as QDC  # noqa: PLC0415

    assert not QDC.nguon_la_thang_do("lịch chuyển bậc thang đã ngẫu nhiên hoá")
    assert not QDC.nguon_la_thang_do("đo huyết áp chuẩn hoá")
    for c in ("thang điểm PHQ-9", "bộ câu hỏi SF-36", "phỏng vấn trực tiếp", "thang đo hài lòng"):
        assert QDC.nguon_la_thang_do(c), c


def test_tai_lieu_nop_khong_doi_de_cum_song_song_khi_g3_dung_bo_tinh_bien_the(tmp_path):
    """G3 tính bằng bộ tính bậc thang ⇒ tài liệu nộp bàn về ICC (CONSORT-SW 7a) không phải ghi DE của RCT cụm song
    song; G3 không dùng bộ tính biến thể ⇒ vẫn đòi DE hiện hành."""
    import json  # noqa: PLC0415

    import nhat_quan_xuyen_cong as NQ  # noqa: PLC0415

    meta = {"gate_params": {"G3": {"icc": 0.05, "cluster_size": 8, "confirmed_n": 1200}}}
    (tmp_path / "DE_CUONG_NOP_HOI_DONG_ZZ.md").write_text(
        "Cỡ mẫu 1.200 người. Giả định hệ số tương quan nội cụm (ICC) bằng 0,05.\n", encoding="utf-8",
        newline="\n")
    cp = tmp_path / "G3_checkpoint.json"
    cp.write_text(json.dumps({"n_adjusted": 1200, "bien_the_co_mau": {"n": 960, "loi": []}}), encoding="utf-8",
                  newline="\n")
    assert NQ._truc_tai_lieu_nop(tmp_path, "ZZ", meta)["muc"] == NQ.MUC_KHOP
    cp.write_text(json.dumps({"n_adjusted": 1200}), encoding="utf-8", newline="\n")
    k = NQ._truc_tai_lieu_nop(tmp_path, "ZZ", meta)
    assert k["muc"] == NQ.MUC_LECH_MEM and "DE hiện hành" in k["ghi_chu"]


def test_doan_co_mau_bien_the_in_gia_dinh_tuong_quan_noi_cum():
    bt = G3.ap_co_mau_bien_the(_meta(), "rct", 0.05, 0.80, 0.20, 1484)["ket_qua"]
    cp = {"effect_type": "RR", "n_adjusted": 1200, "dropout": 0.2, "confirmed_n": 1200, "bien_the_co_mau": bt}
    td = SDC.TrichDan({"16829207": {"status": "resolved"}, "15485730": {"status": "resolved"}},
                      ["16829207", "15485730"])
    van = " ".join(SDC.doan_co_mau(_n_de_cuong(_meta_sw_day_du(), g3cp=cp, td=td)))
    assert "Giả định về tương quan kết cục giữa người tham gia cùng cụm: ICC 0,05" in van
    # không khai `tuong_quan` ⇒ ICC của tham_so bộ tính
    van2 = " ".join(SDC.doan_co_mau(_n_de_cuong(_meta(), g3cp=cp, td=td)))
    assert "Giả định hệ số tương quan nội cụm (ICC) bằng 0,05" in van2
